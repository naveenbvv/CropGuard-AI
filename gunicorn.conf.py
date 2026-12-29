"""Gunicorn production configuration for Railway / Docker / Render."""

import os

raw_port = (os.environ.get("PORT") or "7860").strip()
port = raw_port if raw_port.isdigit() else "7860"
bind = f"0.0.0.0:{port}"
workers = 1
threads = 4
timeout = 120
