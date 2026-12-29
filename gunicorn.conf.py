"""Gunicorn production configuration for Railway / Docker / Render."""

import os

port = (os.environ.get("PORT") or "7860").strip()
bind = f"0.0.0.0:{port}"
workers = 1
threads = 4
timeout = 120
