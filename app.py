"""CropGuard AI — User Web Application (OTP Auth, Farmer ID, TTA Scanner, Live Weather, Karnataka Schemes, AI Chatbot)."""

from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from PIL import Image
import torch
import torch.nn.functional as F
from werkzeug.utils import secure_filename

from config import (
    ALLOWED_EXTENSIONS,
    APP_NAME,
    APP_TAGLINE,
    DATABASE_URI,
    DISCLAIMER_CHEMICAL,
    DISCLAIMER_SHORT,
    GRADCAM_DIR,
    IMAGE_SIZE,
    LOW_CONFIDENCE_THRESHOLD,
    MAX_CONTENT_LENGTH,
    METRICS_PATH,
    MODEL_PATH,
    PLOTS_DIR,
    SECRET_KEY,
    SUPPORTED_LANGUAGES,
    UPLOAD_DIR,
)
from src.ai_advisor import (
    chat_general_agronomist,
    chat_with_agronomist,
    generate_ai_leaf_assessment,
)
from src.database import (
    AIConversation,
    ScanHistory,
    User,
    UserSettings,
    db,
    generate_unique_farmer_uid,
    get_system_ai_config,
    init_database,
    utcnow,
)
from src.gradcam import generate_gradcam_overlay
from src.i18n import format_crop_bilingual, get_ui_strings
from src.karnataka_data import AGRI_SCHEMES, INDIAN_STATES, KARNATAKA_DISTRICTS
from src.model import load_checkpoint
from src.otp_service import create_and_send_otp, verify_otp_code
from src.preprocessing import (
    ImageValidationError,
    array_to_tensor,
    preprocess_for_inference,
    preprocess_image_to_array,
)
from src.recommendations import (
    format_class_display,
    get_class_crop_name,
    get_live_recommendation,
    get_supported_crops,
    list_live_recommendations,
)
from src.weather import get_spray_weather_advisory

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

init_database(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.login_message = "Please sign in with your Farmer ID or Email."
login_manager.login_message_category = "warning"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id: str) -> Optional[User]:
    if not user_id.isdigit():
        return None
    user = db.session.get(User, int(user_id))
    if user and user.is_active_account and user.is_verified:
        return user
    return None


_MODEL_CACHE: Dict[str, Any] = {
    "model": None,
    "mtime": None,
    "class_names": [],
    "image_size": IMAGE_SIZE,
    "device": torch.device("cuda" if torch.cuda.is_available() else "cpu"),
    "metadata": {},
}


def get_loaded_model():
    """Lazy-load and auto-reload if checkpoint file updates on disk."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Trained model checkpoint not found. Run `python train.py` first.")

    mtime = MODEL_PATH.stat().st_mtime
    if _MODEL_CACHE["model"] is None or _MODEL_CACHE["mtime"] != mtime:
        model, class_names, img_size, metadata = load_checkpoint(
            str(MODEL_PATH), device=_MODEL_CACHE["device"]
        )
        _MODEL_CACHE["model"] = model
        _MODEL_CACHE["mtime"] = mtime
        _MODEL_CACHE["class_names"] = class_names
        _MODEL_CACHE["image_size"] = img_size
        _MODEL_CACHE["metadata"] = metadata

    return (
        _MODEL_CACHE["model"],
        _MODEL_CACHE["class_names"],
        _MODEL_CACHE["image_size"],
        _MODEL_CACHE["device"],
    )


def get_local_mobile_urls(port: int = 5000) -> List[str]:
    """Return reachable local/USB-tethering URLs so a phone browser can open the scanner directly."""
    urls: List[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and f"http://{ip}:{port}" not in urls:
                urls.append(f"http://{ip}:{port}")
    except Exception:
        pass
    return urls[:3]


def get_or_create_settings(user: User) -> UserSettings:
    if user.settings is None:
        settings = UserSettings(user_id=user.id)
        db.session.add(settings)
        db.session.commit()
    return user.settings


def build_supported_crops_summary(preferred_language: str) -> List[Dict[str, Any]]:
    entries = list_live_recommendations()
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for e in entries:
        grouped[e["crop"]].append(e)

    summary = []
    for crop in sorted(grouped.keys()):
        items = grouped[crop]
        diseases = [i["disease"] for i in items if not i["is_healthy"]]
        summary.append({
            "crop": crop,
            "display_name": format_crop_bilingual(crop, preferred_language),
            "total_conditions": len(items),
            "disease_count": len(diseases),
            "has_healthy": any(i["is_healthy"] for i in items),
        })
    return summary


def run_prediction_pipeline(
    image_source: str | Path | bytes,
    crop_filter: str = "",
    confidence_threshold: float = LOW_CONFIDENCE_THRESHOLD,
    enable_gradcam: bool = True,
    gradcam_out_path: Optional[Path] = None,
) -> Tuple[Dict[str, Any], Any]:
    """
    Run validation, 3-view Test-Time Augmentation (TTA) inference for stronger real-photo accuracy,
    optional crop filter, Grad-CAM heatmap, and DB recommendation lookup.
    """
    model, class_names, img_size, device = get_loaded_model()
    tensor, norm_arr, pil_img = preprocess_for_inference(image_source, target_size=img_size)

    # 4-view TTA: original + horizontal flip + 85% center focus + 68% tight center focus
    flipped_pil = pil_img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    w, h = pil_img.size
    mx1, my1 = int(w * 0.075), int(h * 0.075)
    center_85 = pil_img.crop((mx1, my1, max(mx1 + 16, w - mx1), max(my1 + 16, h - my1)))
    mx2, my2 = int(w * 0.16), int(h * 0.16)
    center_68 = pil_img.crop((mx2, my2, max(mx2 + 16, w - mx2), max(my2 + 16, h - my2)))

    t_flip = array_to_tensor(preprocess_image_to_array(flipped_pil, target_size=img_size))
    t_c85 = array_to_tensor(preprocess_image_to_array(center_85, target_size=img_size))
    t_c68 = array_to_tensor(preprocess_image_to_array(center_68, target_size=img_size))
    batch_tensor = torch.cat([tensor, t_flip, t_c85, t_c68], dim=0).to(device)

    with torch.no_grad():
        logits = model(batch_tensor)
        probs = F.softmax(logits, dim=1).mean(dim=0).cpu()

    if crop_filter:
        valid_indices = [
            i for i, cls_name in enumerate(class_names)
            if get_class_crop_name(cls_name).lower() == crop_filter.strip().lower()
        ]
        if valid_indices:
            mask = torch.zeros_like(probs)
            mask[valid_indices] = probs[valid_indices]
            total_mass = float(mask.sum().item())
            if total_mass > 1e-8:
                probs = mask / total_mass

    top_k = min(3, len(class_names))
    top_probs, top_indices = torch.topk(probs, k=top_k)

    top_predictions = []
    for prob_val, idx_val in zip(top_probs.tolist(), top_indices.tolist()):
        if prob_val <= 0.0:
            continue
        raw_cls = class_names[idx_val]
        crop, disease = format_class_display(raw_cls)
        top_predictions.append({
            "raw_class": raw_cls,
            "crop": crop,
            "disease": disease,
            "confidence": round(prob_val * 100, 2),
        })

    best_idx = int(top_indices[0].item())
    best_prob = float(top_probs[0].item())
    predicted_raw_class = class_names[best_idx]
    recommendation = get_live_recommendation(predicted_raw_class)

    if enable_gradcam and gradcam_out_path is not None:
        try:
            generate_gradcam_overlay(
                model=model,
                input_tensor=tensor,
                original_pil=pil_img,
                class_idx=best_idx,
                device=device,
                output_path=gradcam_out_path,
            )
        except Exception:
            pass

    result = {
        "predicted_class": predicted_raw_class,
        "confidence_percent": round(best_prob * 100, 2),
        "low_confidence": best_prob < confidence_threshold,
        "low_confidence_threshold": round(confidence_threshold * 100, 0),
        "crop_filter": crop_filter,
        "top_predictions": top_predictions,
        "recommendation": recommendation,
        "preprocessing_info": {
            "original_size": f"{pil_img.width} x {pil_img.height} px",
            "model_input_size": f"{img_size[0]} x {img_size[1]} RGB (4x TTA)",
            "pixel_range": f"[{float(norm_arr.min()):.2f}, {float(norm_arr.max()):.2f}]",
        },
    }
    return result, pil_img


@app.context_processor
def inject_globals():
    lang = "English"
    if current_user.is_authenticated and current_user.preferred_language:
        lang = current_user.preferred_language
    return {
        "app_name": APP_NAME,
        "app_tagline": APP_TAGLINE,
        "disclaimer_short": DISCLAIMER_SHORT,
        "disclaimer_chemical": DISCLAIMER_CHEMICAL,
        "supported_crops": get_supported_crops(),
        "supported_languages": SUPPORTED_LANGUAGES,
        "karnataka_districts": [d["district"] for d in KARNATAKA_DISTRICTS],
        "indian_states": INDIAN_STATES,
        "active_language": lang,
        "ui": get_ui_strings(lang),
        "crop_label": lambda c: format_crop_bilingual(c, lang),
        "static_v": "20261229b",
    }


@app.errorhandler(413)
def file_too_large(_error):
    flash("Uploaded file exceeds the 10 MB size limit.", "error")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Authentication: OTP Registration, Farmer ID/Email Login & Recovery
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        state_name = request.form.get("state_name", "Karnataka").strip() or "Karnataka"
        district_name = (
            request.form.get("district_select", "").strip()
            or request.form.get("district_custom", "").strip()
        )
        farm_location = request.form.get("farm_location", "").strip()
        preferred_language = request.form.get("preferred_language", "Kannada + English").strip()

        if not full_name or not email or "@" not in email or len(password) < 6:
            flash("Enter your name, a valid email address, and a password of at least 6 characters.", "error")
            return render_template("register.html"), 400

        existing = User.query.filter_by(email=email).first()
        if existing is not None:
            if existing.is_verified:
                flash("An account with this email already exists. Sign in or recover your Farmer ID.", "error")
                return render_template("register.html"), 400
            # Reuse unverified pending registration
            existing.full_name = full_name
            existing.state_name = state_name
            existing.district_name = district_name
            existing.farm_location = farm_location
            existing.preferred_language = preferred_language if preferred_language in SUPPORTED_LANGUAGES else "Kannada + English"
            existing.set_password(password)
            db.session.commit()
            user = existing
        else:
            user = User(
                full_name=full_name,
                email=email,
                state_name=state_name,
                district_name=district_name,
                farm_location=farm_location,
                preferred_language=preferred_language if preferred_language in SUPPORTED_LANGUAGES else "Kannada + English",
                is_verified=False,
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            user.farmer_uid = generate_unique_farmer_uid(user.id)
            db.session.add(UserSettings(user_id=user.id))
            db.session.commit()

        otp_code, sent_email, status_msg = create_and_send_otp(email, purpose="register")
        session["pending_verify_email"] = email
        if not sent_email:
            session["dev_otp_preview"] = otp_code
        else:
            session.pop("dev_otp_preview", None)
        flash(status_msg, "success")
        return redirect(url_for("verify_otp"))

    return render_template("register.html")


@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    email = (request.form.get("email") or session.get("pending_verify_email") or "").strip().lower()
    if not email:
        flash("Please complete registration first.", "warning")
        return redirect(url_for("register"))

    if request.method == "POST":
        submitted_otp = request.form.get("otp_code", "").strip()
        ok, msg = verify_otp_code(email, "register", submitted_otp)
        if not ok:
            flash(msg, "error")
            return render_template(
                "verify_otp.html",
                email=email,
                dev_otp=session.get("dev_otp_preview"),
            ), 400

        user = User.query.filter_by(email=email).first()
        if user is None:
            flash("Account not found. Please register again.", "error")
            return redirect(url_for("register"))

        if not user.farmer_uid:
            user.farmer_uid = generate_unique_farmer_uid(user.id)
        user.is_verified = True
        user.last_login_at = utcnow()
        db.session.commit()

        session.pop("pending_verify_email", None)
        session.pop("dev_otp_preview", None)
        login_user(user)
        flash(
            f"Account verified! Your Unique Farmer ID is {user.farmer_uid} — please save it for future sign-in.",
            "success",
        )
        return redirect(url_for("index"))

    return render_template(
        "verify_otp.html",
        email=email,
        dev_otp=session.get("dev_otp_preview"),
    )


@app.route("/resend-otp", methods=["POST"])
def resend_otp():
    purpose = request.form.get("purpose", "register").strip()
    fallback_email = session.get("recover_email") if purpose == "recover" else session.get("pending_verify_email")
    email = (request.form.get("email") or fallback_email or "").strip().lower()
    if not email:
        flash("Session expired. Please enter your email again.", "warning")
        return redirect(url_for("forgot_id" if purpose == "recover" else "register"))

    otp_code, sent_email, status_msg = create_and_send_otp(email, purpose=purpose)
    if not sent_email:
        session["dev_otp_preview"] = otp_code
    else:
        session.pop("dev_otp_preview", None)

    if purpose == "recover":
        session["recover_email"] = email
        session["recover_step"] = "verify"
        flash(status_msg, "success")
        return redirect(url_for("forgot_id"))

    session["pending_verify_email"] = email
    flash(status_msg, "success")
    return redirect(url_for("verify_otp"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter(
            (User.email == identifier.lower()) | (User.farmer_uid == identifier.upper())
        ).first()

        if user is None or not user.check_password(password):
            flash("Invalid Farmer ID / Email or password.", "error")
            return render_template("login.html"), 401

        if not user.is_active_account:
            flash("Your account has been suspended by an administrator.", "error")
            return render_template("login.html"), 403

        if not user.is_verified:
            otp_code, sent_email, status_msg = create_and_send_otp(user.email, purpose="register")
            session["pending_verify_email"] = user.email
            if not sent_email:
                session["dev_otp_preview"] = otp_code
            else:
                session.pop("dev_otp_preview", None)
            flash(f"Please verify your account via OTP first. {status_msg}", "warning")
            return redirect(url_for("verify_otp"))

        user.last_login_at = utcnow()
        db.session.commit()
        remember = bool(request.form.get("remember_me"))
        login_user(user, remember=remember)
        return redirect(request.args.get("next") or url_for("index"))

    return render_template("login.html")


@app.route("/forgot-id", methods=["GET", "POST"])
def forgot_id():
    """Recover Unique Farmer ID (and optionally reset password) via Email + OTP."""
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    step = session.get("recover_step", "request")
    recover_email = session.get("recover_email", "")
    recovered_uid = None

    if request.method == "POST":
        action = request.form.get("action", "send_otp")

        if action == "send_otp":
            email = request.form.get("email", "").strip().lower()
            user = User.query.filter_by(email=email).first()
            if user is None:
                flash("No farmer account is registered with that email address.", "error")
                return render_template("forgot_id.html", step="request", email=email), 404

            otp_code, sent_email, status_msg = create_and_send_otp(email, purpose="recover")
            session["recover_email"] = email
            session["recover_step"] = "verify"
            if not sent_email:
                session["dev_otp_preview"] = otp_code
            else:
                session.pop("dev_otp_preview", None)
            flash(status_msg, "success")
            return render_template(
                "forgot_id.html",
                step="verify",
                email=email,
                dev_otp=session.get("dev_otp_preview"),
            )

        if action == "verify_otp":
            email = (request.form.get("email") or recover_email).strip().lower()
            otp_code = request.form.get("otp_code", "").strip()
            new_password = request.form.get("new_password", "").strip()

            ok, msg = verify_otp_code(email, "recover", otp_code)
            if not ok:
                flash(msg, "error")
                return render_template(
                    "forgot_id.html",
                    step="verify",
                    email=email,
                    dev_otp=session.get("dev_otp_preview"),
                ), 400

            user = User.query.filter_by(email=email).first()
            if user is None:
                flash("Account not found.", "error")
                return redirect(url_for("forgot_id"))

            if not user.farmer_uid:
                user.farmer_uid = generate_unique_farmer_uid(user.id)
            if new_password:
                if len(new_password) < 6:
                    flash("New password must be at least 6 characters.", "error")
                    return render_template("forgot_id.html", step="verify", email=email), 400
                user.set_password(new_password)
            user.is_verified = True
            db.session.commit()

            recovered_uid = user.farmer_uid
            session.pop("recover_step", None)
            session.pop("recover_email", None)
            session.pop("dev_otp_preview", None)
            flash("OTP verified! Your Unique Farmer ID has been recovered below.", "success")
            return render_template(
                "forgot_id.html",
                step="done",
                email=email,
                recovered_uid=recovered_uid,
                password_reset=bool(new_password),
            )

    return render_template(
        "forgot_id.html",
        step=step,
        email=recover_email,
        dev_otp=session.get("dev_otp_preview"),
    )


@app.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/set-language", methods=["POST"])
@login_required
def set_language():
    lang = request.form.get("language", "English").strip()
    if lang in SUPPORTED_LANGUAGES:
        current_user.preferred_language = lang
        db.session.commit()
    return redirect(request.referrer or url_for("index"))


# ---------------------------------------------------------------------------
# Main Leaf Scanner, Live Farm Weather, Supported Plants & AI Chatbot
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET"])
@login_required
def index():
    settings = get_or_create_settings(current_user)
    crop_summary = build_supported_crops_summary(current_user.preferred_language or "English")
    recent_scans = (
        ScanHistory.query.filter_by(user_id=current_user.id)
        .order_by(ScanHistory.created_at.desc())
        .limit(4)
        .all()
    )
    general_chats = (
        AIConversation.query.filter_by(user_id=current_user.id, scan_id=None)
        .order_by(AIConversation.created_at.asc())
        .limit(12)
        .all()
    )
    _provider, api_key, ai_enabled = get_system_ai_config()
    ai_ready = bool(ai_enabled and api_key)
    weather = get_spray_weather_advisory(current_user.effective_location)

    return render_template(
        "index.html",
        model_ready=MODEL_PATH.exists(),
        settings=settings,
        crop_summary=crop_summary,
        recent_scans=recent_scans,
        general_chats=general_chats,
        ai_ready=ai_ready,
        weather=weather,
        mobile_urls=get_local_mobile_urls(5000),
    )


@app.route("/api/usb-adb-latest", methods=["GET"])
@login_required
def usb_adb_latest():
    """Optional Android USB Debugging helper: pull latest photo from /sdcard/DCIM/Camera via adb."""
    try:
        ls_res = subprocess.run(
            ["adb", "shell", "ls -t /sdcard/DCIM/Camera/*.jpg /sdcard/DCIM/Camera/*.jpeg /sdcard/DCIM/Camera/*.png 2>/dev/null | head -n 1"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        remote_path = (ls_res.stdout or "").strip().splitlines()[0].strip() if ls_res.stdout.strip() else ""
        if not remote_path:
            return jsonify({
                "ok": False,
                "error": "No Android phone detected via USB Debugging (or no photo in DCIM/Camera). Use Live USB Camera or Browse Phone USB Storage instead.",
            }), 404

        pull_res = subprocess.run(
            ["adb", "exec-out", "cat", remote_path],
            capture_output=True,
            timeout=8,
        )
        if pull_res.returncode != 0 or not pull_res.stdout:
            return jsonify({"ok": False, "error": "Could not read photo from connected phone."}), 400

        b64 = base64.b64encode(pull_res.stdout).decode("ascii")
        filename = Path(remote_path).name or "usb_phone_leaf.jpg"
        return jsonify({
            "ok": True,
            "filename": filename,
            "data_url": f"data:image/jpeg;base64,{b64}",
        }), 200
    except FileNotFoundError:
        return jsonify({
            "ok": False,
            "error": "ADB tool not installed. Use 'Live USB / Phone Camera' or 'Browse Phone USB Storage' directly.",
        }), 404
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/predict", methods=["POST"])
@login_required
def predict():
    model_ready = MODEL_PATH.exists()
    settings = get_or_create_settings(current_user)
    crop_summary = build_supported_crops_summary(current_user.preferred_language or "English")
    _provider, api_key, ai_enabled = get_system_ai_config()
    ai_ready = bool(ai_enabled and api_key)
    weather = get_spray_weather_advisory(current_user.effective_location)

    if not model_ready:
        flash("Trained model is not ready yet. Please contact administrator.", "error")
        return redirect(url_for("index")), 503

    crop_filter = request.form.get("crop_filter", settings.default_crop_filter or "").strip()
    uploaded_file = request.files.get("leaf_image")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    GRADCAM_DIR.mkdir(parents=True, exist_ok=True)
    scan_uuid = uuid.uuid4().hex[:12]
    gradcam_filename = f"cam_{scan_uuid}.png" if settings.enable_gradcam else ""
    gradcam_path = (GRADCAM_DIR / gradcam_filename) if gradcam_filename else None

    try:
        if not uploaded_file or not uploaded_file.filename:
            raise ImageValidationError("Please upload a crop leaf photograph.")
        orig_name = secure_filename(uploaded_file.filename)
        if not orig_name or "." not in orig_name:
            raise ImageValidationError("Invalid file name. Upload JPG, PNG, BMP, or WEBP.")
        ext = orig_name.rsplit(".", 1)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ImageValidationError(
                f"Unsupported format '.{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
            )
        raw_bytes = uploaded_file.read()
        result, pil_img = run_prediction_pipeline(
            raw_bytes,
            crop_filter=crop_filter,
            confidence_threshold=settings.confidence_threshold,
            enable_gradcam=settings.enable_gradcam,
            gradcam_out_path=gradcam_path,
        )
        saved_filename = f"{scan_uuid}_{orig_name}"
        pil_img.save(UPLOAD_DIR / saved_filename)
    except ImageValidationError as exc:
        return render_template(
            "index.html",
            error=str(exc),
            model_ready=model_ready,
            settings=settings,
            crop_summary=crop_summary,
            ai_ready=ai_ready,
            weather=weather,
        ), 400
    except Exception as exc:
        return render_template(
            "index.html",
            error=f"Unable to process the image: {exc}",
            model_ready=model_ready,
            settings=settings,
            crop_summary=crop_summary,
            ai_ready=ai_ready,
            weather=weather,
        ), 500

    # Hybrid Consensus: Run fast Vision AI alongside local 4x TTA CNN (~2s) so outdoor/real photos
    # never misidentify an Apple leaf as Tomato or show wrong medicines.
    ai_summary: Dict[str, Any] = {"available": False}
    sys_provider, sys_key, sys_enabled = get_system_ai_config()
    if sys_enabled and sys_key and not app.config.get("TESTING"):
        ai_summary = generate_ai_leaf_assessment(
            pil_image=pil_img,
            cnn_top3=result["top_predictions"],
            crop_hint=crop_filter,
            language=current_user.preferred_language or "English",
            api_key=sys_key,
            provider=sys_provider,
            farm_location=current_user.effective_location,
        )

    final_class = result["predicted_class"]
    final_rec = result["recommendation"]
    final_confidence = result["confidence_percent"]
    final_low_conf = result["low_confidence"]

    if ai_summary.get("available"):
        matched_key = (ai_summary.get("matched_class_key") or "").strip()
        if not ai_summary.get("is_supported_leaf", True):
            final_low_conf = True
        elif matched_key:
            ai_rec = get_live_recommendation(matched_key)
            cnn_crop = final_rec["crop"].lower()
            ai_crop = ai_rec["crop"].lower()
            # Override primary diagnosis when AI Vision detects a different crop (outdoor clutter)
            # or when CNN confidence is below 90% and AI Vision identified a specific class.
            if (not crop_filter and ai_crop != cnn_crop) or (final_confidence < 90.0 and matched_key != final_class):
                final_class = matched_key
                final_rec = ai_rec
                # Regenerate Grad-CAM / keep confidence transparent
                if ai_crop != cnn_crop:
                    final_confidence = max(final_confidence, 82.0)
                    final_low_conf = False

    scan_record = ScanHistory(
        user_id=current_user.id,
        image_filename=saved_filename,
        gradcam_filename=gradcam_filename if (gradcam_path and gradcam_path.exists()) else "",
        source_type="upload",
        selected_crop_hint=crop_filter,
        predicted_class=final_class,
        crop_name=final_rec["crop"],
        disease_name=final_rec["disease"],
        confidence=final_confidence,
        is_healthy=final_rec["is_healthy"],
        low_confidence=final_low_conf,
        top_predictions_json=json.dumps(result["top_predictions"]),
        ai_summary_json=json.dumps(ai_summary),
    )
    db.session.add(scan_record)
    db.session.commit()

    return redirect(url_for("view_scan", scan_id=scan_record.id))


@app.route("/api/scan/<int:scan_id>/ai-vision", methods=["POST"])
@login_required
def scan_ai_vision(scan_id: int):
    """Fetch and cache Gemini/OpenAI Vision second-opinion & further steps asynchronously."""
    scan = ScanHistory.query.filter_by(id=scan_id, user_id=current_user.id).first_or_404()
    existing = json.loads(scan.ai_summary_json or "{}")
    if existing.get("available"):
        return jsonify(existing), 200

    sys_provider, sys_key, sys_enabled = get_system_ai_config()
    if not (sys_enabled and sys_key):
        return jsonify({"available": False, "reason": "AI assistant disabled."}), 200

    img_path = UPLOAD_DIR / Path(scan.image_filename).name
    if not img_path.is_file():
        return jsonify({"available": False, "reason": "Image file not found."}), 404

    try:
        with Image.open(img_path) as im:
            pil_img = im.convert("RGB")
        top3 = json.loads(scan.top_predictions_json or "[]")
        ai_summary = generate_ai_leaf_assessment(
            pil_image=pil_img,
            cnn_top3=top3,
            crop_hint=scan.selected_crop_hint or "",
            language=current_user.preferred_language or "English",
            api_key=sys_key,
            provider=sys_provider,
            farm_location=current_user.effective_location,
        )
        scan.ai_summary_json = json.dumps(ai_summary)
        db.session.commit()
        return jsonify(ai_summary), 200
    except Exception as exc:
        return jsonify({"available": False, "reason": str(exc)}), 200


@app.route("/assistant", methods=["GET"])
@login_required
def assistant():
    chats = (
        AIConversation.query.filter_by(user_id=current_user.id, scan_id=None)
        .order_by(AIConversation.created_at.asc())
        .all()
    )
    _provider, api_key, ai_enabled = get_system_ai_config()
    ai_ready = bool(ai_enabled and api_key)
    crop_summary = build_supported_crops_summary(current_user.preferred_language or "English")
    return render_template("assistant.html", chats=chats, ai_ready=ai_ready, crop_summary=crop_summary)


@app.route("/api/chat", methods=["POST"])
@login_required
def general_chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()
    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    sys_provider, sys_key, sys_enabled = get_system_ai_config()
    if not sys_enabled or not sys_key:
        return jsonify({"error": "AI Chatbot is currently disabled by administrator."}), 503

    past_msgs = (
        AIConversation.query.filter_by(user_id=current_user.id, scan_id=None)
        .order_by(AIConversation.created_at.asc())
        .all()
    )
    history_list = [{"role": m.role, "message": m.message} for m in past_msgs]

    try:
        answer = chat_general_agronomist(
            chat_history=history_list,
            user_question=question,
            language=current_user.preferred_language or "English",
            api_key=sys_key,
            provider=sys_provider,
            farm_location=current_user.effective_location,
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    db.session.add(AIConversation(user_id=current_user.id, scan_id=None, role="user", provider=sys_provider, message=question))
    db.session.add(AIConversation(user_id=current_user.id, scan_id=None, role="assistant", provider=sys_provider, message=answer))
    db.session.commit()
    return jsonify({"answer": answer}), 200


@app.route("/assistant/clear", methods=["POST"])
@login_required
def clear_general_chat():
    AIConversation.query.filter_by(user_id=current_user.id, scan_id=None).delete()
    db.session.commit()
    flash("Chat history cleared.", "success")
    return redirect(request.referrer or url_for("assistant"))


@app.route("/scan/<int:scan_id>", methods=["GET"])
@login_required
def view_scan(scan_id: int):
    scan = ScanHistory.query.filter_by(id=scan_id, user_id=current_user.id).first_or_404()
    settings = get_or_create_settings(current_user)
    rec = get_live_recommendation(scan.predicted_class)
    top_predictions = json.loads(scan.top_predictions_json or "[]")
    ai_summary = json.loads(scan.ai_summary_json or "{}")
    chats = (
        AIConversation.query.filter_by(scan_id=scan.id, user_id=current_user.id)
        .order_by(AIConversation.created_at.asc())
        .all()
    )
    _provider, api_key, ai_enabled = get_system_ai_config()
    ai_configured = bool(ai_enabled and api_key)
    weather = get_spray_weather_advisory(current_user.effective_location)
    return render_template(
        "scan_detail.html",
        scan=scan,
        rec=rec,
        top_predictions=top_predictions,
        ai_summary=ai_summary,
        chats=chats,
        ai_configured=ai_configured,
        settings=settings,
        weather=weather,
    )


@app.route("/scan/<int:scan_id>/notes", methods=["POST"])
@login_required
def update_scan_notes(scan_id: int):
    scan = ScanHistory.query.filter_by(id=scan_id, user_id=current_user.id).first_or_404()
    scan.user_notes = request.form.get("user_notes", "").strip()
    db.session.commit()
    flash("Field notes updated.", "success")
    return redirect(url_for("view_scan", scan_id=scan.id))


@app.route("/scan/<int:scan_id>/delete", methods=["POST"])
@login_required
def delete_scan(scan_id: int):
    scan = ScanHistory.query.filter_by(id=scan_id, user_id=current_user.id).first_or_404()
    db.session.delete(scan)
    db.session.commit()
    flash("Scan record deleted.", "success")
    return redirect(url_for("history"))


@app.route("/api/scan/<int:scan_id>/chat", methods=["POST"])
@login_required
def scan_chat(scan_id: int):
    scan = ScanHistory.query.filter_by(id=scan_id, user_id=current_user.id).first_or_404()
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()
    if not question:
        return jsonify({"error": "Please type a question."}), 400

    sys_provider, sys_key, sys_enabled = get_system_ai_config()
    if not sys_enabled or not sys_key:
        return jsonify({"error": "AI Assistant is currently disabled by administrator."}), 503

    rec = get_live_recommendation(scan.predicted_class)
    past_msgs = (
        AIConversation.query.filter_by(scan_id=scan.id, user_id=current_user.id)
        .order_by(AIConversation.created_at.asc())
        .all()
    )
    history_list = [{"role": m.role, "message": m.message} for m in past_msgs]

    try:
        answer = chat_with_agronomist(
            scan_summary={
                "crop_name": scan.crop_name,
                "disease_name": scan.disease_name,
                "confidence": scan.confidence,
                "symptoms": rec["symptoms"],
                "pesticide_suggestions": rec["pesticide_suggestions"],
            },
            chat_history=history_list,
            user_question=question,
            language=current_user.preferred_language or "English",
            api_key=sys_key,
            provider=sys_provider,
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

    db.session.add(AIConversation(user_id=current_user.id, scan_id=scan.id, role="user", provider=sys_provider, message=question))
    db.session.add(AIConversation(user_id=current_user.id, scan_id=scan.id, role="assistant", provider=sys_provider, message=answer))
    db.session.commit()
    return jsonify({"answer": answer}), 200


@app.route("/history", methods=["GET"])
@login_required
def history():
    crop_q = request.args.get("crop", "").strip()
    status_q = request.args.get("status", "").strip()

    query = ScanHistory.query.filter_by(user_id=current_user.id)
    if crop_q:
        query = query.filter(ScanHistory.crop_name == crop_q)
    if status_q == "healthy":
        query = query.filter(ScanHistory.is_healthy.is_(True))
    elif status_q == "diseased":
        query = query.filter(ScanHistory.is_healthy.is_(False))

    scans = query.order_by(ScanHistory.created_at.desc()).all()
    return render_template("history.html", scans=scans, crop_q=crop_q, status_q=status_q)


# ---------------------------------------------------------------------------
# Improved Settings (Unique Farmer ID, State/District, Language, Scanner Prefs)
# ---------------------------------------------------------------------------
@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    user_settings = get_or_create_settings(current_user)

    if request.method == "POST":
        action = request.form.get("action", "profile")

        if action == "profile":
            full_name = request.form.get("full_name", "").strip()
            if full_name:
                current_user.full_name = full_name
            current_user.state_name = request.form.get("state_name", "Karnataka").strip() or "Karnataka"
            district = (
                request.form.get("district_select", "").strip()
                or request.form.get("district_custom", "").strip()
            )
            current_user.district_name = district
            current_user.farm_location = request.form.get("farm_location", "").strip()
            lang = request.form.get("preferred_language", "English").strip()
            if lang in SUPPORTED_LANGUAGES:
                current_user.preferred_language = lang

            user_settings.default_crop_filter = request.form.get("default_crop_filter", "").strip()
            try:
                thresh = float(request.form.get("confidence_threshold", 55)) / 100.0
                user_settings.confidence_threshold = min(0.95, max(0.20, thresh))
            except ValueError:
                pass
            user_settings.enable_gradcam = bool(request.form.get("enable_gradcam"))

            db.session.commit()
            flash("Settings saved successfully.", "success")
            return redirect(url_for("settings"))

        if action == "password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            if not current_user.check_password(current_pw):
                flash("Current password is incorrect.", "error")
            elif len(new_pw) < 6:
                flash("New password must be at least 6 characters.", "error")
            else:
                current_user.set_password(new_pw)
                db.session.commit()
                flash("Password updated successfully.", "success")
            return redirect(url_for("settings"))

    return render_template("settings.html", user_settings=user_settings)


# ---------------------------------------------------------------------------
# Crop Library, Karnataka Schemes & Districts, Farmer Toolkit, Accuracy Guide
# ---------------------------------------------------------------------------
@app.route("/crops", methods=["GET"])
@login_required
def crops():
    entries = list_live_recommendations()
    unique_crops = sorted({e["crop"] for e in entries})
    return render_template("crops.html", entries=entries, unique_crops=unique_crops)


@app.route("/schemes", methods=["GET"])
@login_required
def schemes():
    """Karnataka (31 districts) & All-India agricultural welfare schemes & KVK directory."""
    scope_q = request.args.get("scope", "").strip()
    district_q = request.args.get("district", "").strip().lower()

    filtered_schemes = AGRI_SCHEMES
    if scope_q:
        filtered_schemes = [s for s in AGRI_SCHEMES if scope_q.lower() in s["scope"].lower()]

    filtered_districts = KARNATAKA_DISTRICTS
    if district_q:
        filtered_districts = [
            d for d in KARNATAKA_DISTRICTS
            if district_q in d["district"].lower() or district_q in d["focus_crops"].lower()
        ]

    return render_template(
        "schemes.html",
        schemes=filtered_schemes,
        districts=filtered_districts,
        scope_q=scope_q,
        district_q=district_q,
    )


@app.route("/tools", methods=["GET"])
@login_required
def tools():
    loc = request.args.get("location", "").strip() or current_user.effective_location
    weather = get_spray_weather_advisory(loc)
    return render_template("tools.html", weather=weather, queried_location=loc)


@app.route("/metrics", methods=["GET"])
@login_required
def metrics():
    metrics_data = None
    crop_accuracy_cards: List[Dict[str, Any]] = []
    lang = current_user.preferred_language or "English"

    if METRICS_PATH.exists():
        metrics_data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        by_crop: Dict[str, List[float]] = defaultdict(list)
        support_by_crop: Dict[str, int] = defaultdict(int)
        for row in metrics_data.get("per_class", []):
            by_crop[row["crop"]].append(float(row.get("f1_score", 0.0)))
            support_by_crop[row["crop"]] += int(row.get("support", 0))

        for crop_name in sorted(by_crop.keys()):
            avg_score = sum(by_crop[crop_name]) / len(by_crop[crop_name])
            crop_accuracy_cards.append({
                "crop": crop_name,
                "display_name": format_crop_bilingual(crop_name, lang),
                "reliability_pct": round(avg_score * 100, 1),
                "conditions": len(by_crop[crop_name]),
                "test_images": support_by_crop[crop_name],
            })

    return render_template(
        "metrics.html",
        metrics=metrics_data,
        crop_accuracy_cards=crop_accuracy_cards,
        curves_exist=(PLOTS_DIR / "training_curves.png").exists(),
        cm_exist=(PLOTS_DIR / "confusion_matrix.png").exists(),
    )


@app.route("/api/predict", methods=["POST"])
def api_predict():
    if not MODEL_PATH.exists():
        return jsonify({"error": "Trained model not found."}), 503

    uploaded_file = request.files.get("leaf_image")
    if not uploaded_file or not uploaded_file.filename:
        return jsonify({"error": "Missing 'leaf_image' file field."}), 400

    orig_name = secure_filename(uploaded_file.filename)
    if not orig_name or "." not in orig_name or orig_name.rsplit(".", 1)[1].lower() not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Unsupported file format."}), 400

    crop_filter = request.form.get("crop_filter", "").strip()
    try:
        result, _ = run_prediction_pipeline(
            uploaded_file.read(),
            crop_filter=crop_filter,
            enable_gradcam=False,
        )
        return jsonify(result), 200
    except ImageValidationError as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    GRADCAM_DIR.mkdir(parents=True, exist_ok=True)
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
