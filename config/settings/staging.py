"""
config/settings/staging.py — Staging environment settings for spsems-backend.

Imports all shared settings from ``config.settings.base`` and applies
production-equivalent security hardening with a reduced HSTS max-age
(1 hour instead of 1 year) to allow recovery if a configuration mistake
is made before promoting to production.

DEBUG is always False. All traffic is redirected to HTTPS.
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
# HSTS — reduced max-age for staging to allow reverting misconfiguration.
# ---------------------------------------------------------------------------

# 1 hour; browsers will refuse HTTP connections for this duration after
# seeing this header.
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# Do NOT submit staging domains to the HSTS preload list.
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

# Must include the staging API domain and the web client origin.
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
