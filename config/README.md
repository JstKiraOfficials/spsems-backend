# config/

## Purpose

Django project configuration package for `spsems-backend`. Contains the root URL configuration, WSGI and ASGI entry points, and the split settings package. No business logic lives here.

---

## Endpoints

| Path | Description |
|------|-------------|
| `/<DJANGO_ADMIN_URL>` | Django admin site (default `ops-admin/`); path is configurable via env var to reduce scanner exposure |

All API endpoints under `/api/v1/` are added in later phases and mounted here via `include()`.

---

## Related screens

None. The Django admin is an internal operations tool, not a client-facing screen.

---

## Others

### Sub-packages

| Path | Description |
|------|-------------|
| `config/settings/` | Split settings: `base`, `local`, `test`, `staging`, `production` |
| `config/tests/` | Settings-level unit tests |

### Entry points

| File | Purpose |
|------|---------|
| `config/urls.py` | Root URL configuration; mounts admin, wires JSON handler404/handler500, and (later) API routes |
| `config/wsgi.py` | WSGI entry point for gunicorn (defaults to `config.settings.production`) |
| `config/asgi.py` | ASGI entry point for uvicorn / Daphne (defaults to `config.settings.production`) |
| `config/celery.py` | Celery app `spsems`; configured from `CELERY_*` settings with six isolated queues |

### Celery

The Celery application lives in `config/celery.py` and is exposed at package level as `config.celery_app`. Workers are started with `celery -A config worker -Q critical,default,notifications,files,reports,ml` (see the `worker` service in `docker-compose.yml`). Queue topology and reliability settings are defined in `config/settings/base.py`; the test settings force eager, in-memory execution.

### Local Docker Compose stack

`docker-compose.yml` at the repository root provides PostgreSQL 17, two isolated Redis instances (`redis-cache` with `allkeys-lru`, `redis-queue` with AOF persistence and `noeviction`), MinIO (with one-shot provisioning: a volume-ownership fix-up, then `minio-init` creating the private `spsems-private` bucket idempotently and attaching a deny-all-anonymous bucket policy), a `web` dev server, and the `worker`. See the root `README.md` for the day-to-day commands.
