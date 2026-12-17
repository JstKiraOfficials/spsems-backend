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
| `config/urls.py` | Root URL configuration; mounts admin and (later) API routes |
| `config/wsgi.py` | WSGI entry point for gunicorn (defaults to `config.settings.production`) |
| `config/asgi.py` | ASGI entry point for uvicorn / Daphne (defaults to `config.settings.production`) |
