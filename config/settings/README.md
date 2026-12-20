# config/settings/

## Purpose

Split Django settings package for `spsems-backend`. Each module targets a specific runtime environment. `base.py` defines all shared settings; environment-specific modules import it and override only the values that differ.

---

## Endpoints

None. Settings files do not define endpoints.

---

## Related screens

None.

---

## Others

### Module inventory

| Module | `DJANGO_SETTINGS_MODULE` value | Usage |
|--------|-------------------------------|-------|
| `base.py` | (not used directly) | Shared settings imported by all environments |
| `local.py` | `config.settings.local` | Local developer machine; DEBUG on, console email |
| `test.py` | `config.settings.test` | Automated test suite; fast hasher, in-memory email |
| `staging.py` | `config.settings.staging` | Staging environment; SSL enforced, reduced HSTS |
| `production.py` | `config.settings.production` | Production; full security headers, HSTS preload off |

### Environment variables

All runtime values are injected via environment variables read by `django-environ`. See `.env.example` at the repository root for the full list of required variables.

### Celery settings

| Setting | Value | Purpose |
|---|---|---|
| `CELERY_BROKER_URL` | from `REDIS_QUEUE_URL` | Dedicated non-evicting queue Redis (AOF persistence) |
| `CELERY_TASK_QUEUES` | `critical`, `default`, `notifications`, `files`, `reports`, `ml` | Six isolated queues; slow work never blocks time-sensitive work |
| `CELERY_TASK_DEFAULT_QUEUE` | `default` | Queue used when a task does not specify one |
| `CELERY_TASK_ACKS_LATE` | `True` | Acknowledge only after the task finishes |
| `CELERY_TASK_REJECT_ON_WORKER_LOST` | `True` | Requeue the task if the worker process dies |
| `CELERY_WORKER_PREFETCH_MULTIPLIER` | `1` | One task in flight per worker process |
| `CELERY_TASK_TIME_LIMIT` / `CELERY_TASK_SOFT_TIME_LIMIT` | `300` / `270` | Hard / soft execution limits in seconds |
| `CELERY_TASK_IGNORE_RESULT` / `CELERY_RESULT_BACKEND` | `True` / `None` | Results are unused; nothing is stored |
| `CELERY_ACCEPT_CONTENT` / serializers | JSON only | Pickle remains disabled by design |
| `CELERY_TIMEZONE` | `TIME_ZONE` (`Africa/Lagos`) | Scheduled tasks use the project timezone |

The test settings module (`test.py`) forces `CELERY_TASK_ALWAYS_EAGER = True`, `CELERY_TASK_EAGER_PROPAGATES = True`, and an in-memory broker (`memory://`) so the suite never needs Redis.

### Installed apps

`apps.core` (Phase 06 abstract bases, tenancy, API foundations, storage, health) and `apps.institutions` (Phase 09 concrete tenant hierarchy) are enabled in `base.py`; later phases append their domain apps here. Domain apps never import each other directly — cross-app model references flow through the `SPSEMS_*_MODEL` settings strings.

### Security notes

- `SECRET_KEY` has no hardcoded fallback in `base.py` or any production-facing module. The process must supply it via `DJANGO_SECRET_KEY`.
- `DEBUG` defaults to `False` in `base.py`; `local.py` overrides it to `True`.
- Password hashing uses Argon2 as the primary hasher; the test module substitutes `MD5PasswordHasher` for speed.
- `SECURE_HSTS_PRELOAD` is intentionally `False` in staging and production. HSTS is enforced (1-year max-age in production), but preload-list submission is a separate manual step (see `docs/decisions-log.md`, decision 26). Because CI gates deployment checks at `--fail-level WARNING`, production settings silence exactly this one advisory (`security.W021`) via `SILENCED_SYSTEM_CHECKS`; no other check is suppressed.
- `DEFAULT_PERMISSION_CLASSES = [DenyAll]` — the entire API is closed by default; every view must declare its own permission classes explicitly (Phase 07).
- `RequestIDMiddleware` is first in `MIDDLEWARE`; `TenantContextMiddleware` runs immediately after `AuthenticationMiddleware` (Phase 07).
- `STORAGES["default"]` is `apps.core.storage.PrivateStorage`; all uploaded objects are private with presigned URL access only (Phase 08). Storage credentials come from `STORAGE_*` env vars — never hardcoded.
