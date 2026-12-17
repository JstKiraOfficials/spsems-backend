# docs/api/

## Purpose

Holds the committed OpenAPI 3 specification (`openapi.yaml`) that serves as the authoritative API contract between `spsems-backend` and its clients: the Next.js web application and the Flutter mobile application. Client teams generate type-safe SDK bindings directly from this file. The schema is generated from live Django views in Phase 13 and re-committed on every change thereafter.

---

## Endpoints

| Path | Description |
|------|-------------|
| `/api/v1/` | Versioned REST API root; all application endpoints live under this prefix |
| `/api/schema/` | DEBUG-only schema view (added in Phase 13); returns the raw OpenAPI document and is disabled in production |

The committed `openapi.yaml` documents every endpoint under `/api/v1/` once Phase 13 is merged. Until then this folder contains this README only.

---

## Related screens

All Next.js web and Flutter mobile client screens consume endpoints documented in `openapi.yaml`. Client teams run contract-first type generation against this file on every update; a schema drift in `main` causes client CI to fail.

---

## Others

- `openapi.yaml` is added in Phase 13 (OpenAPI contract).
- Once Phase 13 is merged, CI runs `manage.py spectacular --validate` and fails the build if the committed schema is out of date with the live views.
- Do not hand-edit `openapi.yaml`; regenerate it via the Phase 13 management command and commit the result.
