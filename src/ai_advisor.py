"""AI Agronomist integration using Google Gemini (default) or OpenAI-compatible APIs."""

from __future__ import annotations

import base64
from io import BytesIO
import json
import re
from typing import Any, Dict, List, Optional

from PIL import Image

from config import DEFAULT_GEMINI_API_KEY, GEMINI_MODELS, OPENAI_DEFAULT_MODEL
from src.recommendations import KNOWLEDGE_BASE


SUPPORTED_CLASS_SUMMARY = [
    f"{key} => {v['crop']} - {v['disease']}" for key, v in KNOWLEDGE_BASE.items()
]


def resolve_api_key(user_key: str = "", provider: str = "gemini") -> str:
    """Use the user's saved key if present, otherwise fall back to .env GEMINI_API_KEY."""
    clean = (user_key or "").strip()
    if clean:
        return clean
    if provider == "gemini":
        return DEFAULT_GEMINI_API_KEY
    return ""


def _extract_json_block(text: str) -> Dict[str, Any]:
    """Safely parse JSON from model output even if wrapped in markdown fences."""
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fenced:
        cleaned = fenced.group(1)
    else:
        brace = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace:
            cleaned = brace.group(1)
    return json.loads(cleaned)


def _call_gemini(
    api_key: str,
    prompt: str,
    pil_image: Optional[Image.Image] = None,
    fast_only: bool = False,
) -> str:
    from google import genai

    client = genai.Client(api_key=api_key, http_options={"timeout": 12000})
    contents: List[Any] = [prompt]
    if pil_image is not None:
        # Downscale very large phone/camera images before sending to Gemini Vision for fast 1-2s latency
        img_copy = pil_image.copy()
        img_copy.thumbnail((768, 768))
        contents.append(img_copy)

    models_to_try = [GEMINI_MODELS[0]] if fast_only else GEMINI_MODELS
    last_err: Exception | None = None
    for model_name in models_to_try:
        try:
            resp = client.models.generate_content(model=model_name, contents=contents)
            if resp and resp.text:
                return resp.text.strip()
        except Exception as exc:
            last_err = exc
            if "API_KEY_INVALID" in str(exc) or "API key not valid" in str(exc):
                break
            continue
    raise RuntimeError(f"Gemini request failed: {last_err}")


def _call_openai(
    api_key: str,
    prompt: str,
    pil_image: Optional[Image.Image] = None,
) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
    if pil_image is not None:
        buf = BytesIO()
        pil_image.convert("RGB").save(buf, format="JPEG", quality=88)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        })

    resp = client.chat.completions.create(
        model=OPENAI_DEFAULT_MODEL,
        messages=[{"role": "user", "content": content}],
        temperature=0.2,
    )
    return (resp.choices[0].message.content or "").strip()


def _language_instruction(language: str) -> str:
    if language == "Kannada + English":
        return (
            "Respond bilingually in clear **English** followed by **Kannada (ಕನ್ನಡ)** "
            "so the user can read both easily."
        )
    return f"Respond clearly in {language}."


def generate_ai_leaf_assessment(
    pil_image: Image.Image,
    cnn_top3: List[Dict[str, Any]],
    crop_hint: str,
    language: str,
    api_key: str,
    provider: str = "gemini",
    farm_location: str = "",
) -> Dict[str, Any]:
    """
    Use Vision + Text AI to inspect real-world photos alongside the local CNN candidates:
    - Verifies whether the leaf matches one of the 14 supported crops / 38 classes
    - Explains visual evidence, disease name, medicine options, and clear next steps
    """
    resolved_key = resolve_api_key(api_key, provider)
    if not resolved_key:
        return {"available": False, "reason": "AI assistant is not configured by administrator."}

    top_str = ", ".join(
        f"{item['crop']} - {item['disease']} ({item['confidence']}%)" for item in cnn_top3
    )
    allowed_list = "; ".join(SUPPORTED_CLASS_SUMMARY)
    location_note = f"User location: {farm_location}." if farm_location else ""
    hint_note = f"User selected crop filter: {crop_hint}." if crop_hint else "No crop filter selected."
    lang_instr = _language_instruction(language)

    prompt = (
        f"You are an expert agricultural plant pathologist inspecting a real leaf photograph.\n"
        f"First, identify the EXACT plant species and leaf condition visually from the photo itself "
        f"(do NOT blindly copy the local CNN guess if the leaf shape/tree/color clearly belongs to another crop).\n"
        f"Valid class keys ONLY (pick exact `matched_class_key` from this list, or 'UNSUPPORTED' if the leaf is not one of these 14 crops):\n"
        f"{allowed_list}\n\n"
        f"Local CNN top-3 guesses (may be confused by outdoor backgrounds): {top_str}.\n"
        f"{hint_note} {location_note}\n"
        f"Language instruction: {lang_instr}\n\n"
        f"Respond using STRICT JSON only with these exact keys:\n"
        f"{{\n"
        f'  "is_supported_leaf": true or false,\n'
        f'  "matched_class_key": "exact key from the valid list above (e.g. apple_apple_scab, tomato_early_blight) or UNSUPPORTED",\n'
        f'  "suggested_crop": "crop name from supported list or Unknown",\n'
        f'  "suggested_disease": "disease name or Healthy or Uncertain",\n'
        f'  "visual_assessment": "2-3 concise sentences explaining the actual leaf shape and visible spots/lesions",\n'
        f'  "medicine_guidance": "clear non-dosage guidance on active fungicide/bactericide/pest control categories or state none if healthy/viral",\n'
        f'  "further_steps": ["step 1", "step 2", "step 3", "step 4"],\n'
        f'  "urgency": "Low" | "Moderate" | "High"\n'
        f"}}"
    )

    try:
        if provider == "openai":
            raw = _call_openai(resolved_key, prompt, pil_image=pil_image)
        else:
            raw = _call_gemini(resolved_key, prompt, pil_image=pil_image, fast_only=True)
        parsed = _extract_json_block(raw)
        key = str(parsed.get("matched_class_key", "")).strip()
        if key not in KNOWLEDGE_BASE:
            key = ""
        parsed["matched_class_key"] = key
        parsed["available"] = True
        parsed["provider"] = provider
        return parsed
    except Exception as exc:
        return {"available": False, "reason": str(exc)}


def chat_with_agronomist(
    scan_summary: Dict[str, Any],
    chat_history: List[Dict[str, str]],
    user_question: str,
    language: str,
    api_key: str,
    provider: str = "gemini",
) -> str:
    """Answer follow-up farmer/user questions grounded in the leaf scan diagnosis."""
    resolved_key = resolve_api_key(api_key, provider)
    if not resolved_key:
        raise RuntimeError("AI assistant is currently unavailable. Please contact the administrator.")

    history_text = "\n".join(
        f"{m['role'].upper()}: {m['message']}" for m in chat_history[-8:]
    )
    lang_instr = _language_instruction(language)
    prompt = (
        f"You are CropGuard AI Agronomist. Answer clearly, practically, and safely. {lang_instr}\n"
        f"Detected Crop: {scan_summary.get('crop_name')}\n"
        f"Detected Condition: {scan_summary.get('disease_name')} "
        f"(Confidence: {scan_summary.get('confidence')}%)\n"
        f"Symptoms: {scan_summary.get('symptoms')}\n"
        f"Recommended Medicines/Categories: {'; '.join(scan_summary.get('pesticide_suggestions', []))}\n"
        f"Safety rule: Never invent exact chemical dosage rates; remind the user to follow the registered product label and verify with a local agricultural officer.\n\n"
        f"Recent conversation:\n{history_text}\n\n"
        f"USER QUESTION: {user_question}\n"
        f"Provide a helpful, structured, farmer-friendly answer."
    )

    if provider == "openai":
        return _call_openai(resolved_key, prompt)
    return _call_gemini(resolved_key, prompt)


def chat_general_agronomist(
    chat_history: List[Dict[str, str]],
    user_question: str,
    language: str,
    api_key: str,
    provider: str = "gemini",
    farm_location: str = "",
) -> str:
    """General-purpose AI Chatbot supporting the 14 crops with clean offline KB fallback."""
    resolved_key = resolve_api_key(api_key, provider)
    if not resolved_key:
        raise RuntimeError("AI Chatbot is currently disabled by administrator.")

    history_text = "\n".join(
        f"{m['role'].upper()}: {m['message']}" for m in chat_history[-10:]
    )
    lang_instr = _language_instruction(language)
    loc_text = f"User farm location: {farm_location}." if farm_location else ""
    supported_crops_text = ", ".join(sorted({v["crop"] for v in KNOWLEDGE_BASE.values()}))

    prompt = (
        f"You are CropGuard AI Agronomist Chatbot helping farmers and gardeners. {lang_instr}\n"
        f"Supported crops in this platform: {supported_crops_text} (38 leaf conditions).\n"
        f"{loc_text}\n"
        f"Safety rule: Never invent exact chemical dosage rates; advise following registered product labels and consulting local agricultural officers for severe cases.\n\n"
        f"Conversation so far:\n{history_text}\n\n"
        f"USER: {user_question}\n"
        f"Give a concise, easy-to-follow answer."
    )

    try:
        if provider == "openai":
            return _call_openai(resolved_key, prompt)
        return _call_gemini(resolved_key, prompt)
    except Exception:
        # Instant helpful offline fallback matched against the 38-class Knowledge Base
        q_low = user_question.lower()
        matches = []
        for entry in KNOWLEDGE_BASE.values():
            if entry["crop"].lower().split("(")[0].strip() in q_low or entry["disease"].lower() in q_low:
                if not entry["is_healthy"]:
                    matches.append(entry)
        if matches:
            top = matches[0]
            return (
                f"**{top['crop']} — {top['disease']} (Offline Advisory Mode)**\n"
                f"• **Symptoms:** {top['symptoms']}\n"
                f"• **Immediate Care:** {top['treatment_guidance'][0]}\n"
                f"• **Medicines:** {top['pesticide_suggestions'][0]}\n"
                f"• **Prevention:** {top['preventive_measures'][0]}"
            )
        return (
            "Live AI is temporarily unreachable (check internet connection). "
            "You can still scan any leaf photo on the **Leaf Scanner**, check **Crop Library** for all 38 diseases & medicines, "
            "or call **Kisan Call Center 1800-180-1551**."
        )


def test_ai_connection(api_key: str, provider: str = "gemini") -> tuple[bool, str]:
    """Verify whether the provided API key works."""
    resolved = resolve_api_key(api_key, provider)
    if not resolved:
        return False, "No API key provided."
    try:
        if provider == "openai":
            out = _call_openai(resolved, "Reply with OK only.")
        else:
            out = _call_gemini(resolved, "Reply with OK only.")
        return True, f"Connected successfully ({out[:40]})."
    except Exception as exc:
        return False, str(exc)
