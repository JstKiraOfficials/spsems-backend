# apps/institutions/tests/

## Purpose

Database-backed tests proving the concrete tenant hierarchy honours the Phase 06 isolation contracts, plus the factories that build consistent Institution/Faculty/Department rows for every later domain suite.

---

## Endpoints

None. Tests only.

---

## Related screens

None. Tests assert persistence-layer behaviour backing the Institution Onboarding and Faculties & Departments screens.

---

## Others

### Test and factory inventory

| Module | What it covers |
|---|---|
| `factories.py` | `InstitutionFactory`, `FacultyFactory`, `DepartmentFactory` on the shared tenant-aware factory base from `apps.core.tests.factories` |
| `test_models.py` | Fail-closed manager scoping, audited cross-tenant visibility, save-time `TenantMismatch` guards, department/faculty institution consistency, institution code immutability and identifier validation |

Shared fixtures (`institution`, `other_institution`, `faculty`, `department`, `other_department`, `in_tenant`) live in the repository-root `conftest.py`.
