"""6-digit OTP generation, SMTP email delivery, and verification."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import re
import secrets
import smtplib
from typing import Tuple

from src.database import OTPCode, db, get_system_smtp_config, utcnow


def _send_otp_email(to_email: str, subject: str, body: str) -> Tuple[bool, str]:
    host, port, user, password = get_system_smtp_config()
    clean_pw = (password or "").replace(" ", "").strip()
    if not (host and user and clean_pw):
        return False, "SMTP not configured"
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to_email
        msg.set_content(body)
        if int(port) == 465:
            with smtplib.SMTP_SSL(host, int(port), timeout=8) as server:
                server.login(user, clean_pw)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, int(port), timeout=8) as server:
                server.starttls()
                server.login(user, clean_pw)
                server.send_message(msg)
        return True, f"OTP sent to {to_email}."
    except Exception as exc:
        return False, f"SMTP error: {exc}"


def send_test_smtp_email(to_email: str) -> Tuple[bool, str]:
    """Send a test email using the saved Admin SMTP configuration."""
    return _send_otp_email(
        to_email=to_email.strip(),
        subject="CropGuard AI — SMTP Email Test",
        body="Your CropGuard AI Gmail/SMTP OTP email delivery is configured and working properly.",
    )


def create_and_send_otp(email: str, purpose: str) -> Tuple[str, bool, str]:
    """
    Generate a 6-digit OTP valid for 10 minutes and send via SMTP if configured.
    Returns (code, sent_via_email, status_message).
    """
    clean_email = email.strip().lower()
    OTPCode.query.filter_by(email=clean_email, purpose=purpose, used=False).update({"used": True})

    code = f"{secrets.randbelow(900000) + 100000}"
    expires = utcnow() + timedelta(minutes=10)
    record = OTPCode(email=clean_email, purpose=purpose, code=code, expires_at=expires, used=False)
    db.session.add(record)
    db.session.commit()

    action_label = "account registration" if purpose == "register" else "Farmer ID / password recovery"
    body = (
        f"Hello,\n\nYour CropGuard AI 6-digit OTP for {action_label} is: {code}\n"
        f"This code is valid for 10 minutes.\n\n"
        f"If you did not request this, you can safely ignore this email."
    )
    sent, status_msg = _send_otp_email(
        to_email=clean_email,
        subject="CropGuard AI — Your 6-Digit Verification OTP",
        body=body,
    )
    if sent:
        return code, True, status_msg
    if status_msg == "SMTP not configured":
        return code, False, "Instant verification code generated (SMTP not configured)."
    return code, False, f"Email delivery fallback ({status_msg})."


def verify_otp_code(email: str, purpose: str, submitted_code: str) -> Tuple[bool, str]:
    """Validate a submitted 6-digit OTP and mark it used if valid."""
    clean_email = email.strip().lower()
    clean_code = re.sub(r"\D", "", submitted_code or "")
    if len(clean_code) != 6:
        return False, "Please enter the full 6-digit OTP."

    record = (
        OTPCode.query.filter_by(email=clean_email, purpose=purpose, used=False)
        .order_by(OTPCode.created_at.desc())
        .first()
    )
    if record is None:
        return False, "No active OTP found. Click Resend OTP to get a new code."

    now = datetime.now(timezone.utc)
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)

    if now > exp:
        record.used = True
        db.session.commit()
        return False, "OTP has expired (10 min limit). Click Resend OTP for a new code."

    if record.code != clean_code:
        return False, "Incorrect OTP. Please double-check your email and try again."

    record.used = True
    db.session.commit()
    return True, "OTP verified."
