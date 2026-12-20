# Dockerfile — two-stage production image for spsems-backend.
#
# Stage 1 (builder): install the pinned dependency set (all prebuilt wheels,
# no OS toolchain) into a virtualenv, then discard the builder filesystem.
# Stage 2 (runtime): slim runtime with the venv and application source,
# a non-root user "app" (uid 10001), collected static files, and gunicorn.
#
# Build-time env vars below are dummy values used only to run collectstatic;
# real secrets are injected at runtime via the environment, never baked in.

# ---------------------------------------------------------------------------
# Stage 1 — builder
# ---------------------------------------------------------------------------
# Digest-pinned base: the mutable 3.12-slim tag drifts and can re-introduce
# fixed OS CVEs between builds; this index digest pins the 2026-12-19 tag.
FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS builder

# All pinned dependencies ship prebuilt manylinux wheels (psycopg[binary]
# bundles libpq; Pillow/argon2-cffi ship wheels), so no apt toolchain is
# needed. Longer pip retries tolerate transient registry DNS hiccups.
ENV PIP_RETRIES=10 \
    PIP_DEFAULT_TIMEOUT=120

# Isolated virtualenv keeps the runtime copy deterministic.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build

# Install the project package (deps are ==-pinned in pyproject.toml).
COPY pyproject.toml README.md manage.py ./
COPY apps ./apps
COPY config ./config
RUN pip install --no-cache-dir .

# ---------------------------------------------------------------------------
# Stage 2 — runtime
# ---------------------------------------------------------------------------
# Same digest pin as the builder stage (see the comment above).
FROM python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS runtime

# Runtime OS deps: none — every dependency is wheel-bundled and no runtime
# tool needs curl (service healthchecks run in their own images).
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH"

# Non-root application user with a fixed uid (never run as root).
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app

WORKDIR /app

# Copy the built virtualenv from the builder stage.
COPY --from=builder /opt/venv /opt/venv

# Copy application source (respects .dockerignore).
COPY . /app

# Collect static files at build time using dummy env vars — no real secrets.
# Static output directory is prepared root-side, then handed to the app user.
RUN mkdir -p /app/staticfiles \
    && DJANGO_SETTINGS_MODULE=config.settings.production \
       DJANGO_SECRET_KEY=build-time-dummy-secret-key-not-real-0123456789 \
       DJANGO_ALLOWED_HOSTS=localhost \
       DATABASE_URL=postgres://u:p@localhost:5432/db \
       REDIS_CACHE_URL=redis://localhost:6379/0 \
       REDIS_QUEUE_URL=redis://localhost:6380/0 \
       python manage.py collectstatic --noinput \
    && chown -R app:app /app/staticfiles

USER app

EXPOSE 8000

# Gunicorn entry point; worker/thread counts are runtime-tunable env vars.
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS:-2} --threads ${GUNICORN_THREADS:-4} --timeout 30"]
