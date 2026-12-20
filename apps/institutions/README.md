# apps/institutions/

## Purpose

Owns the three-level tenancy hierarchy (decisions-log row 2): `Institution` (tenant root, plain `BaseModel`), and the tenant-scoped `Faculty` and `Department` models. This app is the sole provider of the concrete models behind the `SPSEMS_INSTITUTION_MODEL` and `SPSEMS_DEPARTMENT_MODEL` settings strings that `apps.core` resolves by string only. It also registers all three models with the Django admin for platform-operator administration.

---

## Endpoints

None. Persistence and admin only; the first institution API endpoints arrive in Phase 33 and later phases.

---

## Related screens

Institution Onboarding (platform-admin provisioning), Faculties & Departments management screens (Institution Admin). Both consume data originating from these models; endpoint mappings are documented from Phase 33 onward.

---

## Others

### Model inventory

| Model | Base | Key rules |
|---|---|---|
| `Institution` | `BaseModel` | unique lowercase `slug`; unique immutable `code` (`^[A-Z0-9]{2,16}$`); status `pending`/`active`/`suspended`; configurable `faculty_label` |
| `Faculty` | `TenantModel` | unique `(institution, code)` and `(institution, name)`; `code` regex `^[A-Z0-9]{1,10}$`; `is_default` marks the hidden default tier (uniqueness deferred to Phase 37) |
| `Department` | `TenantModel` | protected FK to `Faculty`; unique `(institution, code)`; save rejects a faculty belonging to another institution |

### Admin

`admin.py` registers all three models with search/filter columns; tenant-scoped models are listed through unscoped base-manager querysets because the admin is an internal platform-operations tool.

### Settings consumed

Resolved via `apps.get_model` by `apps.core` only — never imported from core directly (decisions-log row 10).
