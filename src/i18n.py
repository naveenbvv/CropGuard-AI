"""Bilingual English + Kannada UI strings and 14-crop labels."""

from __future__ import annotations

from typing import Dict


CROP_KANNADA: Dict[str, str] = {
    "Apple": "ಸೇಬು (Apple)",
    "Bell Pepper": "ದೊಡ್ಡ ಮೆಣಸಿನಕಾಯಿ (Bell Pepper)",
    "Blueberry": "ಬ್ಲೂಬೆರಿ (Blueberry)",
    "Cherry": "ಚೆರಿ (Cherry)",
    "Corn (Maize)": "ಮೆಕ್ಕೆಜೋಳ (Corn / Maize)",
    "Grape": "ದ್ರಾಕ್ಷಿ (Grape)",
    "Orange (Citrus)": "ಕಿತ್ತಳೆ (Orange)",
    "Peach": "ಪೀಚ್ (Peach)",
    "Potato": "ಆಲೂಗಡ್ಡೆ (Potato)",
    "Raspberry": "ರಾಸ್ಪ್‌ಬೆರಿ (Raspberry)",
    "Soybean": "ಸೋಯಾಬೀನ್ (Soybean)",
    "Squash": "ಕುಂಬಳಕಾಯಿ ಜಾತಿ (Squash)",
    "Strawberry": "ಸ್ಟ್ರಾಬೆರಿ (Strawberry)",
    "Tomato": "ಟೊಮೆಟೊ (Tomato)",
}


UI_TEXT: Dict[str, Dict[str, str]] = {
    "English": {
        "nav_scanner": "Leaf Scanner",
        "nav_chatbot": "AI Chatbot",
        "nav_history": "Scan History",
        "nav_library": "Crop Library",
        "nav_insights": "Accuracy & Guide",
        "nav_tools": "Farmer Toolkit",
        "nav_schemes": "Karnataka & Schemes",
        "nav_settings": "Settings",
        "sign_out": "Sign Out",
        "hero_eyebrow": "Leaf Disease Scanner & Agronomic Assistant",
        "hero_title": "Upload a leaf photo to detect disease, medicine, and next steps",
        "hero_desc": "Crop tightly around a single leaf and choose the crop name below for best accuracy on real camera or web photos.",
        "scan_card_title": "Upload Leaf Photo",
        "crop_filter_label": "Select Plant / Crop Type (Recommended for real photos)",
        "crop_auto": "Auto-Detect (All 14 Supported Plants)",
        "drop_title": "Drag & drop a leaf photo here, or browse files",
        "drop_hint": "JPG, PNG, BMP, WEBP • Max 10 MB",
        "analyze_btn": "Analyze Leaf & Get Medicine Advice",
        "clear_btn": "Clear",
        "supported_title": "Supported Plant Leaves (14 Crops / 38 Conditions)",
        "supported_desc": "As of now, you can upload leaf photos belonging to these 14 plants:",
        "chatbot_title": "AI Crop & Disease Chatbot",
        "chatbot_desc": "Ask any question about leaf symptoms, medicines, organic care, or crop protection.",
        "chatbot_placeholder": "Ask about a plant disease, medicine, or leaf care...",
        "send_btn": "Send",
        "insights_title": "How Accurate Is CropGuard AI?",
        "insights_subtitle": "Plain-language summary of how well the system identifies leaves and how to get the best result from phone photos.",
    },
    "Kannada": {
        "nav_scanner": "ಎಲೆ ಪರೀಕ್ಷೆ",
        "nav_chatbot": "AI ಚಾಟ್‌ಬಾಟ್",
        "nav_history": "ಹಿಂದಿನ ಪರೀಕ್ಷೆಗಳು",
        "nav_library": "ಬೆಳೆ ಮಾಹಿತಿ",
        "nav_insights": "ನಿಖರತೆ ಮತ್ತು ಮಾರ್ಗದರ್ಶಿ",
        "nav_tools": "ರೈತ ಸಲಕರಣೆಗಳು",
        "nav_schemes": "ಯೋಜನೆಗಳು ಮತ್ತು ಜಿಲ್ಲೆಗಳು",
        "nav_settings": "ಸೆಟ್ಟಿಂಗ್ಸ್",
        "sign_out": "ಲಾಗ್ ಔಟ್",
        "hero_eyebrow": "ಬೆಳೆ ಎಲೆ ರೋಗ ಪತ್ತೆ ಮತ್ತು ಕೃಷಿ ಸಲಹಾ ಸಹಾಯಕ",
        "hero_title": "ಎಲೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ — ರೋಗ, ಔಷಧಿ ಮತ್ತು ಮುಂದಿನ ಕ್ರಮ ತಿಳಿಯಿರಿ",
        "hero_desc": "ಮೊಬೈಲ್ ಅಥವಾ ವೆಬ್ ಫೋಟೋಗಳಲ್ಲಿ ಉತ್ತಮ ನಿಖರತೆಗಾಗಿ ಒಂದು ಎಲೆಯನ್ನು ಮಾತ್ರ ಕ್ರಾಪ್ ಮಾಡಿ ಮತ್ತು ಬೆಳೆ ಹೆಸರನ್ನು ಆಯ್ಕೆ ಮಾಡಿ.",
        "scan_card_title": "ಎಲೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
        "crop_filter_label": "ಬೆಳೆ / ಸಸ್ಯದ ಹೆಸರು ಆಯ್ಕೆ ಮಾಡಿ (ಉತ್ತಮ ಫಲಿತಾಂಶಕ್ಕಾಗಿ)",
        "crop_auto": "ಸ್ವಯಂ ಪತ್ತೆ (ಎಲ್ಲಾ 14 ಬೆಳೆಗಳು)",
        "drop_title": "ಎಲೆ ಫೋಟೋವನ್ನು ಇಲ್ಲಿ ಎಳೆಯಿರಿ ಅಥವಾ ಫೈಲ್ ಆಯ್ಕೆ ಮಾಡಿ",
        "drop_hint": "JPG, PNG, BMP, WEBP • ಗರಿಷ್ಠ 10 MB",
        "analyze_btn": "ಎಲೆ ಪರೀಕ್ಷಿಸಿ ಮತ್ತು ಔಷಧಿ ಸಲಹೆ ಪಡೆಯಿರಿ",
        "clear_btn": "ತೆರವುಗೊಳಿಸಿ",
        "supported_title": "ಬೆಂಬಲಿತ ಸಸ್ಯ ಎಲೆಗಳು (14 ಬೆಳೆಗಳು / 38 ಸ್ಥಿತಿಗಳು)",
        "supported_desc": "ಪ್ರಸ್ತುತ ನೀವು ಈ 14 ಬೆಳೆಗಳ ಎಲೆ ಫೋಟೋಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು:",
        "chatbot_title": "AI ಕೃಷಿ ಸಹಾಯಕ ಚಾಟ್‌ಬಾಟ್",
        "chatbot_desc": "ಎಲೆ ರೋಗ ಲಕ್ಷಣಗಳು, ಔಷಧಿ, ಸಾವಯವ ಚಿಕಿತ್ಸೆ ಅಥವಾ ಬೆಳೆ ರಕ್ಷಣೆಯ ಬಗ್ಗೆ ಏನಾದರೂ ಕೇಳಿ.",
        "chatbot_placeholder": "ರೋಗ, ಔಷಧಿ ಅಥವಾ ಬೆಳೆ ಆರೈಕೆ ಬಗ್ಗೆ ಪ್ರಶ್ನೆ ಕೇಳಿ...",
        "send_btn": "ಕಳುಹಿಸಿ",
        "insights_title": "CropGuard AI ಎಷ್ಟು ನಿಖರವಾಗಿದೆ?",
        "insights_subtitle": "ಎಲೆ ರೋಗ ಪತ್ತೆ ನಿಖರತೆ ಮತ್ತು ಮೊಬೈಲ್ ಫೋಟೋಗಳಿಂದ ಉತ್ತಮ ಫಲಿತಾಂಶ ಪಡೆಯುವ ಸರಳ ಮಾಹಿತಿ.",
    },
    "Kannada + English": {
        "nav_scanner": "Leaf Scanner (ಎಲೆ ಪರೀಕ್ಷೆ)",
        "nav_chatbot": "AI Chatbot (AI ಚಾಟ್‌ಬಾಟ್)",
        "nav_history": "Scan History (ಹಿಂದಿನ ಪರೀಕ್ಷೆಗಳು)",
        "nav_library": "Crop Library (ಬೆಳೆ ಮಾಹಿತಿ)",
        "nav_insights": "Accuracy & Guide (ನಿಖರತೆ)",
        "nav_tools": "Farmer Toolkit (ರೈತ ಸಲಕರಣೆಗಳು)",
        "nav_schemes": "Schemes & Districts (ಯೋಜನೆಗಳು)",
        "nav_settings": "Settings (ಸೆಟ್ಟಿಂಗ್ಸ್)",
        "sign_out": "Sign Out",
        "hero_eyebrow": "Crop Leaf Disease Scanner • ಬೆಳೆ ಎಲೆ ರೋಗ ಪತ್ತೆ ಸಹಾಯಕ",
        "hero_title": "Upload a leaf photo to get disease, medicine & next steps (ಎಲೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ)",
        "hero_desc": "Crop tightly around one leaf and choose the crop name below for best accuracy. (ಉತ್ತಮ ನಿಖರತೆಗಾಗಿ ಒಂದು ಎಲೆಯನ್ನು ಮಾತ್ರ ಕ್ರಾಪ್ ಮಾಡಿ ಬೆಳೆ ಆಯ್ಕೆ ಮಾಡಿ.)",
        "scan_card_title": "Upload Leaf Photo / ಎಲೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್",
        "crop_filter_label": "Select Plant Type / ಬೆಳೆ ಆಯ್ಕೆ ಮಾಡಿ",
        "crop_auto": "Auto-Detect (All 14 Plants / ಎಲ್ಲಾ 14 ಬೆಳೆಗಳು)",
        "drop_title": "Drag & drop a leaf photo, or browse files (ಫೋಟೋ ಆಯ್ಕೆ ಮಾಡಿ)",
        "drop_hint": "JPG, PNG, BMP, WEBP • Max 10 MB",
        "analyze_btn": "Analyze Leaf & Get Medicine (ಎಲೆ ಪರೀಕ್ಷಿಸಿ)",
        "clear_btn": "Clear",
        "supported_title": "Supported Plant Leaves — 14 Crops / 38 Conditions (ಬೆಂಬಲಿತ 14 ಬೆಳೆಗಳು)",
        "supported_desc": "Currently you can upload leaf photos for these 14 plants (ಪ್ರಸ್ತುತ ಈ 14 ಬೆಳೆಗಳ ಎಲೆಗಳನ್ನು ಪರೀಕ್ಷಿಸಬಹುದು):",
        "chatbot_title": "AI Agronomist Chatbot (AI ಕೃಷಿ ಚಾಟ್‌ಬಾಟ್)",
        "chatbot_desc": "Ask about leaf diseases, medicines, or next steps in English or Kannada (ಇಂಗ್ಲಿಷ್ ಅಥವಾ ಕನ್ನಡದಲ್ಲಿ ಕೇಳಿ).",
        "chatbot_placeholder": "Ask a question in English or Kannada... (ಪ್ರಶ್ನೆ ಕೇಳಿ...)",
        "send_btn": "Send / ಕಳುಹಿಸಿ",
        "insights_title": "How Accurate Is CropGuard AI? (ನಿಖರತೆ ಮತ್ತು ಮಾರ್ಗದರ್ಶಿ)",
        "insights_subtitle": "Simple guide to accuracy and getting reliable results from real phone photos (ಸರಳ ವಿವರಣೆ).",
    },
}


def get_ui_strings(preferred_language: str) -> Dict[str, str]:
    """Return UI translation dictionary for English, Kannada, or Kannada + English."""
    if preferred_language in UI_TEXT:
        return UI_TEXT[preferred_language]
    if "Kannada" in (preferred_language or ""):
        return UI_TEXT["Kannada + English"]
    return UI_TEXT["English"]


def format_crop_bilingual(crop_name: str, preferred_language: str) -> str:
    """Return bilingual crop name when Kannada mode is active."""
    if "Kannada" in (preferred_language or ""):
        return CROP_KANNADA.get(crop_name, crop_name)
    return crop_name
