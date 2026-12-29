"""Central configuration for CropGuard AI."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "plantvillage" / "raw"
PLANTDOC_DIR = DATA_DIR / "plantdoc"
SPLIT_DATA_DIR = DATA_DIR / "plantvillage" / "splits"
DATABASE_PATH = DATA_DIR / "cropguard.db"
DATABASE_URI = f"sqlite:///{DATABASE_PATH.as_posix()}"

MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "crop_disease_cnn.pth"
CLASS_NAMES_PATH = MODELS_DIR / "class_names.json"
METRICS_PATH = MODELS_DIR / "evaluation_metrics.json"

STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = STATIC_DIR / "uploads"
GRADCAM_DIR = STATIC_DIR / "gradcam"
PLOTS_DIR = STATIC_DIR / "plots"
SAMPLES_DIR = STATIC_DIR / "samples"

# Preprocessing & Transfer Learning Hyperparameters
IMAGE_SIZE = (224, 224)
NUM_CHANNELS = 3
BATCH_SIZE = 32
EPOCHS = 10
LEARNING_RATE = 3e-4
RANDOM_SEED = 42
MODEL_ARCH = "efficientnet_b0"

# Dataset split ratios (Train / Validation / Test)
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15

# Web App & Security Settings
SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "cropguard-dev-secret-key")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "webp"}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB
LOW_CONFIDENCE_THRESHOLD = 0.55

# AI Assistant & Weather API Settings (Managed by Admin)
DEFAULT_GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
DEFAULT_WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "").strip()
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
OPENAI_DEFAULT_MODEL = "gpt-4o-mini"
SUPPORTED_LANGUAGES = ["English", "Kannada", "Kannada + English", "Hindi", "Telugu", "Tamil", "Marathi"]

# Optional SMTP Settings for OTP Emails
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()

# Separate Admin Portal Defaults (used only on initial DB seed)
ADMIN_DEFAULT_EMAIL = os.getenv("ADMIN_DEFAULT_EMAIL", "admin@cropguard.local")
ADMIN_DEFAULT_PASSWORD = os.getenv("ADMIN_DEFAULT_PASSWORD", "Admin@12345")

# Application Branding
APP_NAME = "CropGuard AI"
APP_TAGLINE = "Crop Leaf Disease Detection, Medicine & Agronomic Advisory"
DISCLAIMER_SHORT = (
    "Decision-support assistant trained on 14 crop species (38 leaf classes). "
    "Always verify severe crop issues with a qualified local agricultural officer or plant health clinic."
)
DISCLAIMER_CHEMICAL = (
    "General reference only — always verify local product approvals, pre-harvest intervals, "
    "and exact dosage instructions on the registered product label or with a qualified agronomist before spraying."
)
