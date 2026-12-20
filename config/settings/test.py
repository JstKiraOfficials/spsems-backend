"""
config/settings/test.py — Test-suite settings for spsems-backend.

Imports all shared settings from ``config.settings.base`` and overrides
values to make the test suite fast, deterministic, and free of external
service dependencies:

- Required env vars are defaulted via ``os.environ.setdefault`` before the
  base module is imported, so the test suite runs without a ``.env`` file.
- Password hashing uses MD5PasswordHasher (fast; not secure — test use only).
- Email uses the in-memory backend so sent messages are captured by tests.
- Cache uses a dummy backend so tests do not require a live Redis server.
  Set REDIS_CACHE_URL in the test environment to use a real Redis instead.
"""

import os

# ---------------------------------------------------------------------------
# Inject required env vars before base settings are imported.
# These are dummy values — not real secrets.
# ---------------------------------------------------------------------------

# A fixed dummy secret key for the test run.
os.environ.setdefault(
    "DJANGO_SECRET_KEY",
    "test-only-not-a-real-secret-key-spsems-backend-12345",
)

# SQLite in-memory database for fast isolated test runs.
os.environ.setdefault(
    "DATABASE_URL",
    "sqlite://:memory:",
)

# Dummy Redis URL; overridden to a real URL in environments that need it.
os.environ.setdefault(
    "REDIS_CACHE_URL",
    "redis://localhost:6379/1",
)

# Dummy queue-broker URL; overridden to a real URL in environments that need
# it. Tests never contact the broker (eager mode below).
os.environ.setdefault(
    "REDIS_QUEUE_URL",
    "redis://localhost:6380/0",
)

# Storage env vars — point at a fake endpoint so moto/mocking works without
# any real credentials or network calls.
os.environ.setdefault("STORAGE_ENDPOINT_URL", "http://localhost:9000")
os.environ.setdefault("STORAGE_ACCESS_KEY_ID", "test-access-key")
os.environ.setdefault("STORAGE_SECRET_ACCESS_KEY", "test-secret-key")
os.environ.setdefault("STORAGE_PRIVATE_BUCKET", "spsems-private")
os.environ.setdefault("STORAGE_REGION", "us-east-1")

# ---------------------------------------------------------------------------
# Import base settings (must come after os.environ.setdefault calls above).
# ---------------------------------------------------------------------------

from .base import *  # noqa: F401, F403 — intentional star import for settings

# ---------------------------------------------------------------------------
# Fast password hashing (test-only; never use in production).
# ---------------------------------------------------------------------------

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# ---------------------------------------------------------------------------
# Email — capture sent messages in memory for assertion in tests.
# ---------------------------------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# ---------------------------------------------------------------------------
# Cache — use a dummy backend so tests do not require Redis.
# To run tests against real Redis, set REDIS_CACHE_URL in the environment.
# ---------------------------------------------------------------------------

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.dummy.DummyCache",
    }
}

# ---------------------------------------------------------------------------
# Celery — execute tasks synchronously inside the test process.
# ---------------------------------------------------------------------------

# Never require a live broker or worker for the suite to pass.
CELERY_TASK_ALWAYS_EAGER = True
# Surface task failures as test failures instead of swallowing them.
CELERY_TASK_EAGER_PROPAGATES = True
# In-process broker for any Celery machinery that still needs a URL.
CELERY_BROKER_URL = "memory://"
