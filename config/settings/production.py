"""
config/settings/production.py — Production environment settings for spsems-backend.

Imports all shared settings from ``config.settings.base`` and applies full
security hardening: HTTPS enforcement, 1-year HSTS, secure cookies, and
strict security headers.

DEBUG is always False. All traffic is redirected to HTTPS.

Security note: SECURE_HSTS_PRELOAD is intentionally set to False. The domain
must be manually submitted to the HSTS preload list once it has proven stable
with a 1-year max-age.
"""

from .base import *  # noqa: F401, F403 — intentional star import for settings
from .base import env

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------

DEBUG = False

# ---------------------------------------------------------------------------
# HTTPS / SSL
# ---------------------------------------------------------------------------

# Redirect all HTTP requests to HTTPS at the Django layer.
SECURE_SSL_REDIRECT = True

# Trust the X-Forwarded-Proto header set by the load balancer / proxy.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# ---------------------------------------------------------------------------
# HSTS — 1-year max-age for production.
# ---------------------------------------------------------------------------

# 31 536 000 seconds = 365 days. Browsers will refuse HTTP connections for
# this duration after first seeing this header.
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# Set to True only after confirming HSTS with a short max-age works correctly,
# and manually submitting to hstspreload.org.
SECURE_HSTS_PRELOAD = False

# ---------------------------------------------------------------------------
# Cookie security
# ---------------------------------------------------------------------------

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# ---------------------------------------------------------------------------
# Additional security headers
# ---------------------------------------------------------------------------

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# ---------------------------------------------------------------------------
# CSRF trusted origins
# ---------------------------------------------------------------------------

# Must include the production API domain and the web client origin.
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# Suppress exactly one advisory deployment check: security.W021 asks for
# SECURE_HSTS_PRELOAD = True, which is deliberately not enabled (see
# docs/decisions-log.md, decision 26). CI runs `check --deploy` with
# --fail-level WARNING, so the accepted exception is silenced here rather
# than weakening the gate. Nothing else is suppressed.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
