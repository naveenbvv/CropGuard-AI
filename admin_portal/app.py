"""CropGuard AI — Standalone Admin Portal (runs independently on port 5001, connects to shared cropguard.db)."""

from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path
from typing import Optional

from flask import (
    Flask,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from sqlalchemy import func

# Ensure parent project root is importable when running `python admin_portal/app.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import (
    ADMIN_DEFAULT_EMAIL,
    DATABASE_URI,
    DEFAULT_GEMINI_API_KEY,
    DEFAULT_WEATHER_API_KEY,
    GRADCAM_DIR,
    METRICS_PATH,
    SECRET_KEY,
    UPLOAD_DIR,
)
from src.ai_advisor import test_ai_connection
from src.otp_service import send_test_smtp_email
from src.database import (
    AIConversation,
    AdminAccount,
    DiseaseAdvisory,
    ScanHistory,
    SystemSettings,
    User,
    db,
    get_system_ai_config,
    get_system_weather_api_key,
    init_database,
    utcnow,
)
from src.weather import get_spray_weather_advisory

admin_app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
)
admin_app.config["SECRET_KEY"] = f"{SECRET_KEY}-admin-portal"
admin_app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
admin_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
admin_app.config["SESSION_COOKIE_NAME"] = "cropguard_admin_session"

init_database(admin_app)

admin_login_manager = LoginManager()
admin_login_manager.login_view = "admin_login"
admin_login_manager.login_message = "Administrator sign-in required."
admin_login_manager.login_message_category = "warning"
admin_login_manager.init_app(admin_app)


@admin_login_manager.user_loader
def load_admin(admin_id: str) -> Optional[AdminAccount]:
    if admin_id.startswith("admin:"):
        raw_id = admin_id.split(":", 1)[1]
        if raw_id.isdigit():
            return db.session.get(AdminAccount, int(raw_id))
    return None


@admin_app.context_processor
def inject_admin_globals():
    _prov, key, enabled = get_system_ai_config()
    return {
        "portal_title": "CropGuard Admin Console",
        "system_gemini_ready": bool(enabled and key),
    }


@admin_app.route("/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        admin = AdminAccount.query.filter_by(email=email).first()
        if admin is None or not admin.check_password(password):
            flash("Invalid administrator credentials.", "error")
            return render_template("admin_login.html", default_email=ADMIN_DEFAULT_EMAIL), 401

        admin.last_login_at = utcnow()
        db.session.commit()
        login_user(admin)
        return redirect(url_for("dashboard"))

    return render_template("admin_login.html", default_email=ADMIN_DEFAULT_EMAIL)


@admin_app.route("/logout", methods=["POST", "GET"])
@login_required
def admin_logout():
    logout_user()
    flash("Signed out of Admin Console.", "success")
    return redirect(url_for("admin_login"))


@admin_app.route("/media/<kind>/<path:filename>")
@login_required
def media_file(kind: str, filename: str):
    """Serve user uploaded leaf photos or Grad-CAM overlays safely to the Admin Console."""
    safe_name = Path(filename).name
    if kind == "uploads":
        return send_from_directory(UPLOAD_DIR, safe_name)
    if kind == "gradcam":
        return send_from_directory(GRADCAM_DIR, safe_name)
    abort(404)


@admin_app.route("/", methods=["GET"])
@login_required
def dashboard():
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active_account=True).count()
    total_scans = ScanHistory.query.count()
    healthy_scans = ScanHistory.query.filter_by(is_healthy=True).count()
    diseased_scans = ScanHistory.query.filter_by(is_healthy=False).count()
    low_conf_scans = ScanHistory.query.filter_by(low_confidence=True).count()
    flagged_scans = ScanHistory.query.filter_by(flagged_by_admin=True).count()
    total_chats = AIConversation.query.count()
    total_advisories = DiseaseAdvisory.query.count()

    avg_conf_val = db.session.query(func.avg(ScanHistory.confidence)).scalar()
    avg_confidence = round(float(avg_conf_val), 2) if avg_conf_val is not None else 0.0

    top_diseases = (
        db.session.query(
            ScanHistory.crop_name,
            ScanHistory.disease_name,
            func.count(ScanHistory.id).label("cnt"),
        )
        .group_by(ScanHistory.crop_name, ScanHistory.disease_name)
        .order_by(func.count(ScanHistory.id).desc())
        .limit(8)
        .all()
    )

    recent_scans = ScanHistory.query.order_by(ScanHistory.created_at.desc()).limit(8).all()
    recent_users = User.query.order_by(User.created_at.desc()).limit(6).all()

    model_metrics = None
    if METRICS_PATH.exists():
        model_metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    return render_template(
        "admin_dashboard.html",
        stats={
            "total_users": total_users,
            "active_users": active_users,
            "total_scans": total_scans,
            "healthy_scans": healthy_scans,
            "diseased_scans": diseased_scans,
            "low_conf_scans": low_conf_scans,
            "flagged_scans": flagged_scans,
            "total_chats": total_chats,
            "total_advisories": total_advisories,
            "avg_confidence": avg_confidence,
        },
        top_diseases=top_diseases,
        recent_scans=recent_scans,
        recent_users=recent_users,
        model_metrics=model_metrics,
    )


# ---------------------------------------------------------------------------
# User Management
# ---------------------------------------------------------------------------
@admin_app.route("/users", methods=["GET"])
@login_required
def users():
    q = request.args.get("q", "").strip().lower()
    query = User.query
    if q:
        query = query.filter(
            (func.lower(User.full_name).contains(q))
            | (func.lower(User.email).contains(q))
            | (func.lower(User.farm_location).contains(q))
        )
    user_list = query.order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", users=user_list, q=q)


@admin_app.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_user(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    user.is_active_account = not user.is_active_account
    db.session.commit()
    state = "activated" if user.is_active_account else "suspended"
    flash(f"User {user.email} has been {state}.", "success")
    return redirect(url_for("users"))


@admin_app.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
def delete_user(user_id: int):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    email = user.email
    db.session.delete(user)
    db.session.commit()
    flash(f"Deleted user {email} and all associated scan/chat data.", "success")
    return redirect(url_for("users"))


# ---------------------------------------------------------------------------
# Scan Tracking & CSV Export
# ---------------------------------------------------------------------------
@admin_app.route("/scans", methods=["GET"])
@login_required
def scans():
    crop_q = request.args.get("crop", "").strip()
    filter_q = request.args.get("filter", "").strip()

    query = ScanHistory.query
    if crop_q:
        query = query.filter(ScanHistory.crop_name == crop_q)
    if filter_q == "low_conf":
        query = query.filter(ScanHistory.low_confidence.is_(True))
    elif filter_q == "flagged":
        query = query.filter(ScanHistory.flagged_by_admin.is_(True))
    elif filter_q == "diseased":
        query = query.filter(ScanHistory.is_healthy.is_(False))

    scan_list = query.order_by(ScanHistory.created_at.desc()).all()
    crops = [
        r[0] for r in db.session.query(DiseaseAdvisory.crop).distinct().order_by(DiseaseAdvisory.crop).all()
    ]
    return render_template(
        "admin_scans.html",
        scans=scan_list,
        crops=crops,
        crop_q=crop_q,
        filter_q=filter_q,
    )


@admin_app.route("/scans/<int:scan_id>/flag", methods=["POST"])
@login_required
def toggle_flag_scan(scan_id: int):
    scan = db.session.get(ScanHistory, scan_id)
    if scan is None:
        abort(404)
    scan.flagged_by_admin = not scan.flagged_by_admin
    db.session.commit()
    flash(f"Scan #{scan.id} review flag updated.", "success")
    return redirect(url_for("scans"))


@admin_app.route("/scans/<int:scan_id>/delete", methods=["POST"])
@login_required
def delete_scan(scan_id: int):
    scan = db.session.get(ScanHistory, scan_id)
    if scan is None:
        abort(404)
    db.session.delete(scan)
    db.session.commit()
    flash(f"Scan #{scan_id} removed.", "success")
    return redirect(url_for("scans"))


@admin_app.route("/scans/export", methods=["GET"])
@login_required
def export_scans_csv():
    rows = ScanHistory.query.order_by(ScanHistory.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Scan ID", "User Email", "User Name", "Crop", "Disease", "Confidence (%)",
        "Healthy", "Low Confidence", "Flagged", "Crop Filter", "Notes", "Timestamp",
    ])
    for s in rows:
        writer.writerow([
            s.id,
            s.user.email if s.user else "",
            s.user.full_name if s.user else "",
            s.crop_name,
            s.disease_name,
            s.confidence,
            s.is_healthy,
            s.low_confidence,
            s.flagged_by_admin,
            s.selected_crop_hint,
            s.user_notes,
            s.created_at.isoformat(),
        ])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=cropguard_scans_export.csv"},
    )


# ---------------------------------------------------------------------------
# Disease Advisory & Medicine Knowledge Base Management
# ---------------------------------------------------------------------------
@admin_app.route("/advisories", methods=["GET"])
@login_required
def advisories():
    q = request.args.get("q", "").strip().lower()
    rows = DiseaseAdvisory.query.order_by(DiseaseAdvisory.crop, DiseaseAdvisory.disease).all()
    if q:
        rows = [
            r for r in rows
            if q in r.crop.lower() or q in r.disease.lower() or q in r.symptoms.lower()
        ]
    return render_template("admin_advisories.html", advisories=rows, q=q)


@admin_app.route("/advisories/<int:adv_id>/edit", methods=["GET", "POST"])
@login_required
def edit_advisory(adv_id: int):
    adv = db.session.get(DiseaseAdvisory, adv_id)
    if adv is None:
        abort(404)

    if request.method == "POST":
        adv.pathogen_type = request.form.get("pathogen_type", adv.pathogen_type).strip()
        adv.symptoms = request.form.get("symptoms", adv.symptoms).strip()

        def split_lines(field_name: str) -> list[str]:
            raw = request.form.get(field_name, "")
            return [line.strip() for line in raw.splitlines() if line.strip()]

        adv.treatment_guidance_json = json.dumps(split_lines("treatment_guidance"))
        adv.preventive_measures_json = json.dumps(split_lines("preventive_measures"))
        adv.pesticide_suggestions_json = json.dumps(split_lines("pesticide_suggestions"))
        db.session.commit()
        flash(f"Updated advisory & medicine guidance for {adv.crop} — {adv.disease}.", "success")
        return redirect(url_for("advisories"))

    return render_template("admin_advisory_edit.html", adv=adv, data=adv.to_dict())


# ---------------------------------------------------------------------------
# AI Chat Logs & Admin Settings
# ---------------------------------------------------------------------------
@admin_app.route("/chats", methods=["GET"])
@login_required
def chats():
    logs = AIConversation.query.order_by(AIConversation.created_at.desc()).limit(100).all()
    return render_template("admin_chats.html", logs=logs)


@admin_app.route("/admin-settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    sys_cfg = SystemSettings.query.first()
    if sys_cfg is None:
        sys_cfg = SystemSettings(
            ai_provider="gemini",
            ai_api_key=DEFAULT_GEMINI_API_KEY,
            weather_api_key=DEFAULT_WEATHER_API_KEY,
            enable_ai_assistant=True,
        )
        db.session.add(sys_cfg)
        db.session.commit()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "ai_config":
            provider = request.form.get("ai_provider", "gemini").strip().lower()
            if provider in ("gemini", "openai"):
                sys_cfg.ai_provider = provider
            sys_cfg.enable_ai_assistant = bool(request.form.get("enable_ai_assistant"))
            new_key = request.form.get("ai_api_key", "").strip()
            if request.form.get("clear_api_key"):
                sys_cfg.ai_api_key = ""
            elif new_key and not current_user.check_password(new_key):
                sys_cfg.ai_api_key = new_key

            new_weather_key = request.form.get("weather_api_key", "").strip()
            if request.form.get("clear_weather_key"):
                sys_cfg.weather_api_key = ""
            elif new_weather_key:
                sys_cfg.weather_api_key = new_weather_key

            sys_cfg.smtp_host = request.form.get("smtp_host", "").strip()
            try:
                sys_cfg.smtp_port = int(request.form.get("smtp_port", 587) or 587)
            except ValueError:
                sys_cfg.smtp_port = 587
            sys_cfg.smtp_user = request.form.get("smtp_user", "").strip()
            new_smtp_pw = request.form.get("smtp_password", "").replace(" ", "").strip()
            if new_smtp_pw:
                sys_cfg.smtp_password = new_smtp_pw

            db.session.commit()
            flash("System AI, Weather API, and SMTP OTP settings updated.", "success")
        elif action == "password":
            curr = request.form.get("current_password", "")
            nxt = request.form.get("new_password", "")
            if not current_user.check_password(curr):
                flash("Current password incorrect.", "error")
            elif len(nxt) < 6:
                flash("Password must be at least 6 characters.", "error")
            else:
                current_user.set_password(nxt)
                db.session.commit()
                flash("Admin password updated.", "success")
        elif action == "add_admin":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            full_name = request.form.get("full_name", "").strip()
            pw = request.form.get("password", "")
            if not username or not email or not full_name or len(pw) < 6:
                flash("Provide valid username, email, full name, and 6+ char password.", "error")
            elif AdminAccount.query.filter((AdminAccount.email == email) | (AdminAccount.username == username)).first():
                flash("An admin with that email or username already exists.", "error")
            else:
                new_admin = AdminAccount(username=username, email=email, full_name=full_name)
                new_admin.set_password(pw)
                db.session.add(new_admin)
                db.session.commit()
                flash(f"Added administrator {email}.", "success")
        return redirect(url_for("admin_settings"))

    admins = AdminAccount.query.order_by(AdminAccount.created_at.asc()).all()
    _prov, resolved_key, _enabled = get_system_ai_config()
    masked_key = f"••••••{resolved_key[-4:]}" if len(resolved_key) >= 4 else ""
    w_key = get_system_weather_api_key()
    masked_w_key = f"••••••{w_key[-4:]}" if len(w_key) >= 4 else ""
    return render_template(
        "admin_settings.html",
        admins=admins,
        sys_cfg=sys_cfg,
        masked_key=masked_key,
        has_key=bool(resolved_key),
        masked_w_key=masked_w_key,
        has_weather_key=bool(w_key),
    )


@admin_app.route("/admin-settings/test-ai", methods=["POST"])
@login_required
def test_ai_config():
    provider, key, _enabled = get_system_ai_config()
    ok, msg = test_ai_connection(key, provider)
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)


@admin_app.route("/admin-settings/test-weather", methods=["POST"])
@login_required
def test_weather_config():
    w = get_spray_weather_advisory("Kolar, Karnataka")
    if w.get("available"):
        return jsonify({
            "ok": True,
            "message": f"{w['source']}: {w['location']} — {w['condition']} ({w['temp_c']}°C, {w['rain_status_text']})",
        }), 200
    return jsonify({"ok": False, "message": w.get("reason", "Weather test failed")}), 400


@admin_app.route("/admin-settings/test-smtp", methods=["POST"])
@login_required
def test_smtp_config():
    data = request.get_json(silent=True) or {}
    target_email = (data.get("email") or current_user.email or "").strip()
    ok, msg = send_test_smtp_email(target_email)
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)


if __name__ == "__main__":
    admin_app.run(host="127.0.0.1", port=5001, debug=False)
