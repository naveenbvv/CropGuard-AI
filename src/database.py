"""Shared SQLite database schema, automatic column migrations, and seeding."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from config import (
    ADMIN_DEFAULT_EMAIL,
    ADMIN_DEFAULT_PASSWORD,
    DATABASE_PATH,
    DEFAULT_GEMINI_API_KEY,
    DEFAULT_WEATHER_API_KEY,
    LOW_CONFIDENCE_THRESHOLD,
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USER,
    SMTP_PASSWORD,
)

db = SQLAlchemy()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    farmer_uid = db.Column(db.String(32), unique=True, nullable=True, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    state_name = db.Column(db.String(80), default="Karnataka")
    district_name = db.Column(db.String(80), default="")
    farm_location = db.Column(db.String(160), default="")
    preferred_language = db.Column(db.String(40), default="Kannada + English")
    is_verified = db.Column(db.Boolean, default=True, nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    settings = db.relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")
    scans = db.relationship("ScanHistory", back_populates="user", cascade="all, delete-orphan")
    chats = db.relationship("AIConversation", back_populates="user", cascade="all, delete-orphan")

    @property
    def is_active(self) -> bool:
        return bool(self.is_active_account)

    @property
    def effective_location(self) -> str:
        if self.district_name and self.state_name:
            return f"{self.district_name}, {self.state_name}, India"
        if self.farm_location:
            return self.farm_location
        if self.district_name:
            return f"{self.district_name}, India"
        return ""

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class OTPCode(db.Model):
    """6-digit one-time passcodes for registration verification and Farmer ID recovery."""

    __tablename__ = "otp_codes"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(180), nullable=False, index=True)
    purpose = db.Column(db.String(30), nullable=False)  # "register" or "recover"
    code = db.Column(db.String(10), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class UserSettings(db.Model):
    __tablename__ = "user_settings"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    default_crop_filter = db.Column(db.String(80), default="")
    confidence_threshold = db.Column(db.Float, default=LOW_CONFIDENCE_THRESHOLD, nullable=False)
    ai_provider = db.Column(db.String(30), default="gemini", nullable=False)
    ai_api_key = db.Column(db.String(256), default="")
    enable_ai_assistant = db.Column(db.Boolean, default=True, nullable=False)
    enable_gradcam = db.Column(db.Boolean, default=True, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = db.relationship("User", back_populates="settings")


class ScanHistory(db.Model):
    __tablename__ = "scan_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    image_filename = db.Column(db.String(255), nullable=False)
    gradcam_filename = db.Column(db.String(255), default="")
    source_type = db.Column(db.String(20), default="upload", nullable=False)
    selected_crop_hint = db.Column(db.String(80), default="")
    predicted_class = db.Column(db.String(160), nullable=False)
    crop_name = db.Column(db.String(80), nullable=False)
    disease_name = db.Column(db.String(160), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    is_healthy = db.Column(db.Boolean, default=False, nullable=False)
    low_confidence = db.Column(db.Boolean, default=False, nullable=False)
    top_predictions_json = db.Column(db.Text, default="[]")
    ai_summary_json = db.Column(db.Text, default="{}")
    user_notes = db.Column(db.Text, default="")
    flagged_by_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = db.relationship("User", back_populates="scans")
    chats = db.relationship("AIConversation", back_populates="scan", cascade="all, delete-orphan")


class AIConversation(db.Model):
    __tablename__ = "ai_conversations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    scan_id = db.Column(db.Integer, db.ForeignKey("scan_history.id"), nullable=True, index=True)
    role = db.Column(db.String(20), nullable=False)
    provider = db.Column(db.String(30), default="gemini")
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="chats")
    scan = db.relationship("ScanHistory", back_populates="chats")


class DiseaseAdvisory(db.Model):
    __tablename__ = "disease_advisories"

    id = db.Column(db.Integer, primary_key=True)
    class_key = db.Column(db.String(140), unique=True, nullable=False, index=True)
    crop = db.Column(db.String(80), nullable=False)
    disease = db.Column(db.String(140), nullable=False)
    pathogen_type = db.Column(db.String(140), default="None")
    is_healthy = db.Column(db.Boolean, default=False, nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    treatment_guidance_json = db.Column(db.Text, nullable=False)
    preventive_measures_json = db.Column(db.Text, nullable=False)
    pesticide_suggestions_json = db.Column(db.Text, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "key": self.class_key,
            "crop": self.crop,
            "disease": self.disease,
            "pathogen_type": self.pathogen_type,
            "is_healthy": self.is_healthy,
            "symptoms": self.symptoms,
            "treatment_guidance": json.loads(self.treatment_guidance_json),
            "preventive_measures": json.loads(self.preventive_measures_json),
            "pesticide_suggestions": json.loads(self.pesticide_suggestions_json),
        }


class SystemSettings(db.Model):
    """Global AI, Weather API, and SMTP OTP settings managed exclusively by the Admin Portal."""

    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    ai_provider = db.Column(db.String(30), default="gemini", nullable=False)
    ai_api_key = db.Column(db.String(256), default="", nullable=False)
    weather_api_key = db.Column(db.String(256), default="", nullable=False)
    enable_ai_assistant = db.Column(db.Boolean, default=True, nullable=False)
    smtp_host = db.Column(db.String(160), default="", nullable=False)
    smtp_port = db.Column(db.Integer, default=587, nullable=False)
    smtp_user = db.Column(db.String(180), default="", nullable=False)
    smtp_password = db.Column(db.String(256), default="", nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AdminAccount(UserMixin, db.Model):
    """Isolated administrator table used exclusively by the separate Admin Portal."""

    __tablename__ = "admin_accounts"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def get_id(self) -> str:
        return f"admin:{self.id}"

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


def generate_unique_farmer_uid(user_id: int) -> str:
    """Create a deterministic unique Farmer ID like CGF-2026-0001."""
    year = datetime.now(timezone.utc).year
    return f"CGF-{year}-{user_id:04d}"


def _ensure_column(table: str, column: str, ddl: str) -> None:
    cols = [row[1] for row in db.session.execute(text(f"PRAGMA table_info({table})")).fetchall()]
    if column not in cols:
        db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        db.session.commit()


def _migrate_existing_schema() -> None:
    """Safely add new columns to an existing cropguard.db without losing data."""
    _ensure_column("users", "farmer_uid", "VARCHAR(32)")
    _ensure_column("users", "state_name", "VARCHAR(80) DEFAULT 'Karnataka'")
    _ensure_column("users", "district_name", "VARCHAR(80) DEFAULT ''")
    _ensure_column("users", "is_verified", "BOOLEAN DEFAULT 1 NOT NULL")

    db.session.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_farmer_uid ON users (farmer_uid)"))
    db.session.commit()

    _ensure_column("system_settings", "weather_api_key", "VARCHAR(256) DEFAULT '' NOT NULL")
    _ensure_column("system_settings", "smtp_host", "VARCHAR(160) DEFAULT '' NOT NULL")
    _ensure_column("system_settings", "smtp_port", "INTEGER DEFAULT 587 NOT NULL")
    _ensure_column("system_settings", "smtp_user", "VARCHAR(180) DEFAULT '' NOT NULL")
    _ensure_column("system_settings", "smtp_password", "VARCHAR(256) DEFAULT '' NOT NULL")

    # Backfill farmer_uid for any existing users
    for u in User.query.filter((User.farmer_uid.is_(None)) | (User.farmer_uid == "")).all():
        u.farmer_uid = generate_unique_farmer_uid(u.id)
    db.session.commit()


def seed_advisories_if_empty() -> None:
    if DiseaseAdvisory.query.count() > 0:
        return
    from src.recommendations import KNOWLEDGE_BASE

    for key, item in KNOWLEDGE_BASE.items():
        row = DiseaseAdvisory(
            class_key=key,
            crop=item["crop"],
            disease=item["disease"],
            pathogen_type=item["pathogen_type"],
            is_healthy=item["is_healthy"],
            symptoms=item["symptoms"],
            treatment_guidance_json=json.dumps(item["treatment_guidance"]),
            preventive_measures_json=json.dumps(item["preventive_measures"]),
            pesticide_suggestions_json=json.dumps(item["pesticide_suggestions"]),
        )
        db.session.add(row)
    db.session.commit()


def seed_default_admin_if_empty() -> None:
    if AdminAccount.query.count() > 0:
        return
    admin = AdminAccount(
        username="admin",
        email=ADMIN_DEFAULT_EMAIL,
        full_name="System Administrator",
    )
    admin.set_password(ADMIN_DEFAULT_PASSWORD)
    db.session.add(admin)
    db.session.commit()


def seed_system_settings_if_empty() -> None:
    if SystemSettings.query.count() > 0:
        return
    cfg = SystemSettings(
        ai_provider="gemini",
        ai_api_key=DEFAULT_GEMINI_API_KEY,
        weather_api_key=DEFAULT_WEATHER_API_KEY,
        enable_ai_assistant=True,
        smtp_host=SMTP_HOST,
        smtp_port=SMTP_PORT,
        smtp_user=SMTP_USER,
        smtp_password=SMTP_PASSWORD,
    )
    db.session.add(cfg)
    db.session.commit()


def get_system_ai_config() -> tuple[str, str, bool]:
    try:
        cfg = SystemSettings.query.first()
        if cfg is not None:
            key = (cfg.ai_api_key or "").strip() or (
                DEFAULT_GEMINI_API_KEY if cfg.ai_provider == "gemini" else ""
            )
            return cfg.ai_provider, key, bool(cfg.enable_ai_assistant)
    except Exception:
        pass
    return "gemini", DEFAULT_GEMINI_API_KEY, True


def get_system_weather_api_key() -> str:
    try:
        cfg = SystemSettings.query.first()
        if cfg is not None and (cfg.weather_api_key or "").strip():
            return cfg.weather_api_key.strip()
    except Exception:
        pass
    return DEFAULT_WEATHER_API_KEY


def get_system_smtp_config() -> tuple[str, int, str, str]:
    try:
        cfg = SystemSettings.query.first()
        if cfg is not None and (cfg.smtp_host or "").strip():
            return cfg.smtp_host.strip(), int(cfg.smtp_port or 587), cfg.smtp_user.strip(), cfg.smtp_password
    except Exception:
        pass
    return SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD


def init_database(flask_app) -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db.init_app(flask_app)
    with flask_app.app_context():
        db.create_all()
        _migrate_existing_schema()
        seed_advisories_if_empty()
        seed_default_admin_if_empty()
        seed_system_settings_if_empty()
