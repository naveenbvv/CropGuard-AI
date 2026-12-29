"""Combined production WSGI entry point for cloud deployment.

Serves the Farmer User App at `/` and the isolated Standalone Admin Portal
at `/admin-portal`, while keeping both Flask applications completely separate.
"""

from __future__ import annotations

from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.middleware.proxy_fix import ProxyFix

from admin_portal.app import admin_app
from app import app as user_app
from config import GRADCAM_DIR, UPLOAD_DIR

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
GRADCAM_DIR.mkdir(parents=True, exist_ok=True)

_combined_wsgi = DispatcherMiddleware(
    user_app,
    {
        "/admin-portal": admin_app,
    },
)

application = ProxyFix(_combined_wsgi, x_for=1, x_proto=1, x_host=1, x_prefix=1)
