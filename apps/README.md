# apps/

## Purpose

Root package for all SPSEMS Django domain and core applications. Each sub-package is a self-contained Django app responsible for a specific business domain (e.g. `accounts`, `institutions`, `projects`). This folder owns no application logic itself; it is a namespace container.

---

## Endpoints

None at the container level. Every HTTP endpoint is owned by a sub-app and documented in that app's `README.md`.

---

## Related screens

All Next.js web and Flutter mobile screens are served indirectly through the sub-apps contained here. See individual app `README.md` files for screen mappings.

---

## Others

### App isolation rules

All apps must not import directly from sibling apps at module level; see the isolation rules below. Only `apps/core` currently exists; each remaining app arrives in its listed phase.
2. Each app owns its own models, migrations, serializers, views, services, selectors, and tests. Cross-app queries go through public service or selector functions only.
3. Every app directory must contain a `README.md` following the four-section standard defined in `docs/documentation-standard.md`.

### Planned apps (added in later phases)

| App | Phase | Description |
|-----|-------|-------------|
| `apps/core` | Phase 06 | Base models, tenant context, shared utilities, API foundations, storage, health |
| `apps/institutions` | Phase 09 | Institution, Faculty, Department models (concrete tenant hierarchy) |
| `apps/accounts` | Phase 10 | User model and role assignments |
| `apps/notifications` | Phase 53 | In-app and email notifications |
| `apps/projects` | Phase 46 | Project lifecycle and proposals |
| `apps/demo` | Phase 49 | Development-only seed data (excluded in production) |
