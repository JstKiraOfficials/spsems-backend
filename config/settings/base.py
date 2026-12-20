"""
config/settings/base.py — Shared Django settings for spsems-backend.

All environment-specific settings modules (local, test, staging, production)
import this module and override only the values they need to change.

Environment variables are read via ``django-environ``. A ``.env`` file is
loaded only when it exists on disk; production deployments inject variables
directly into the process environment (not via a ``.env`` file).

Security note: ``SECRET_KEY`` has no hardcoded fallback here. If the env var
is absent the process will raise an ``ImproperlyConfigured`` exception at
startup — this is intentional.
"""

from pathlib import Path

import environ
from kombu import Queue as KombuQueue

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

# BASE_DIR points to the repository root (two levels above this file).
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ---------------------------------------------------------------------------
# django-environ setup
# ---------------------------------------------------------------------------

env = environ.Env()

# Load .env only when it exists (local development convenience). Production
# and staging must supply env vars via the process environment.
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    env.read_env(str(_env_file))

# ---------------------------------------------------------------------------
# Core Django settings
# ---------------------------------------------------------------------------

# SECRET_KEY must be provided via DJANGO_SECRET_KEY; no default is supplied
# so a missing value raises an error immediately at startup.
SECRET_KEY = env("DJANGO_SECRET_KEY")

# DEBUG defaults to False; local.py overrides to True.
DEBUG = env.bool("DJANGO_DEBUG", default=False)

# ALLOWED_HOSTS defaults to empty (deny all) in base; local.py and deploy
# environments override via DJANGO_ALLOWED_HOSTS.
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])

# ---------------------------------------------------------------------------
# Application definition
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    # Django built-ins
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "corsheaders",
    # SPSEMS core app: abstract tenant-aware base models (Phase 06+).
    "apps.core",
    # Institutions app: concrete tenant hierarchy (Phase 09).
    "apps.institutions",
]

MIDDLEWARE = [
    # RequestIDMiddleware must be first so the correlation ID is available to
    # all downstream middleware, views, and log records.
    "apps.core.middleware.RequestIDMiddleware",
    # SecurityMiddleware second so it can apply security headers and HTTPS
    # redirects before any other middleware runs.
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise serves static files directly from the WSGI layer; must come
    # immediately after SecurityMiddleware.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # CORS headers must be before SessionMiddleware / CommonMiddleware so that
    # preflight responses are returned without hitting session machinery.
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # TenantContextMiddleware clears tenant state before/after every request;
    # actual activation happens in CoreViewMixin after authentication.
    "apps.core.middleware.TenantContextMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

# DATABASE_URL must be provided by the deployment environment.
# Format: postgres://USER:PASSWORD@HOST:PORT/NAME
DATABASES = {
    "default": env.db("DATABASE_URL"),
}

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

# REDIS_CACHE_URL must be provided by the deployment environment.
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("REDIS_CACHE_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}

# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

# Argon2 is the primary hasher (memory-hard, resistant to GPU attacks).
# PBKDF2 variants are kept as fallbacks for existing hashes.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        # 10 characters minimum (BA rule: password policy).
        "OPTIONS": {"min_length": 10},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Lagos"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise compressed manifest storage fingerprints filenames for
# long-lived caching and serves pre-compressed (gzip/brotli) variants.
STORAGES = {
    "default": {
        # Private S3-compatible storage for user uploads (Phase 08).
        "BACKEND": "apps.core.storage.PrivateStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# ---------------------------------------------------------------------------
# S3-compatible object storage (MinIO locally, AWS S3 or Supabase Storage in
# production). All buckets are private; presigned URLs are used for access.
# ---------------------------------------------------------------------------

# S3 endpoint — empty in production (uses AWS SDK default); points at MinIO
# for local development and staging.
AWS_S3_ENDPOINT_URL = env("STORAGE_ENDPOINT_URL", default="")
AWS_ACCESS_KEY_ID = env("STORAGE_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = env("STORAGE_SECRET_ACCESS_KEY", default="")
AWS_STORAGE_BUCKET_NAME = env("STORAGE_PRIVATE_BUCKET", default="spsems-private")
AWS_S3_REGION_NAME = env("STORAGE_REGION", default="us-east-1")
# SigV4 is required for presigned URLs with custom endpoints such as MinIO.
AWS_S3_SIGNATURE_VERSION = "s3v4"
# Path-style addressing is required for MinIO; AWS S3 also supports it.
AWS_S3_ADDRESSING_STYLE = "path"

# ---------------------------------------------------------------------------
# Tenant model references (string-only; see docs/decisions-log.md, row 10)
# ---------------------------------------------------------------------------

# apps.core must never import domain apps; it reaches the tenant models only
# through these swappable-style settings strings. The institutions app that
# satisfies them is introduced in Phase 09.
SPSEMS_INSTITUTION_MODEL = "institutions.Institution"
SPSEMS_DEPARTMENT_MODEL = "institutions.Department"

# ---------------------------------------------------------------------------
# Admin
# ---------------------------------------------------------------------------

# Non-default admin URL path to reduce scanner discovery.
# DJANGO_ADMIN_URL must include a trailing slash (e.g. "ops-admin/").
ADMIN_URL = env("DJANGO_ADMIN_URL", default="ops-admin/")

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

# Empty by default; populated in local.py and deployment environments via
# the CORS_ALLOWED_ORIGINS env var.
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------

REST_FRAMEWORK = {
    # drf-spectacular provides schema generation (Phase 13).
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # Standard error envelope: code, message, details, request_id.
    "EXCEPTION_HANDLER": "apps.core.api.exceptions.exception_handler",
    # Deny-by-default: every view must explicitly declare its permissions.
    "DEFAULT_PERMISSION_CLASSES": ["apps.core.api.permissions.DenyAll"],
    # No authentication configured globally; each view/app adds its own.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    # Cursor pagination mirrors docker-compose service ordering for stability.
    "DEFAULT_PAGINATION_CLASS": "apps.core.api.pagination.DefaultCursorPagination",
    "PAGE_SIZE": 20,
    # DjangoFilterBackend as the project-wide default filter backend.
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    # JSON-only in base; local.py adds BrowsableAPIRenderer for development.
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
    ],
}

# ---------------------------------------------------------------------------
# Structured logging (python-json-logger)
# ---------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        # Inject request_id into every log record from the context variable.
        "request_id": {
            "()": "apps.core.logging.RequestIDFilter",
        },
    },
    "formatters": {
        "json": {
            # python-json-logger 4.x exposes the formatter as
            # pythonjsonlogger.json.JsonFormatter (the legacy
            # pythonjsonlogger.jsonlogger path still works but is deprecated).
            "()": "pythonjsonlogger.json.JsonFormatter",
            "fmt": "%(asctime)s %(name)s %(levelname)s %(request_id)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            # Every line emitted to this handler carries the request_id field.
            "filters": ["request_id"],
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------------

# Broker: dedicated non-evicting Redis (redis-queue). AOF persistence is
# enabled on that instance so queued tasks survive a broker restart.
CELERY_BROKER_URL = env("REDIS_QUEUE_URL")

# Six isolated queues so slow work (files, reports, ml) never delays
# time-sensitive work (critical, notifications) or general traffic.
CELERY_TASK_QUEUES = (
    KombuQueue("critical"),
    KombuQueue("default"),
    KombuQueue("notifications"),
    KombuQueue("files"),
    KombuQueue("reports"),
    KombuQueue("ml"),
)

# Tasks that do not name a queue land on "default".
CELERY_TASK_DEFAULT_QUEUE = "default"

# Reliability: ack only after completion; a worker crash requeues the task.
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True

# Fair dispatch: one task in flight per worker process at a time.
CELERY_WORKER_PREFETCH_MULTIPLIER = 1

# Hard/soft execution limits (seconds) guarding runaway tasks.
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 270

# Results are unused; do not spend broker/backend round-trips storing them.
CELERY_TASK_IGNORE_RESULT = True
CELERY_RESULT_BACKEND = None

# Serialization locked to JSON — pickle is disabled by design.
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# Schedule tasks using the same timezone as the Django project.
CELERY_TIMEZONE = TIME_ZONE
