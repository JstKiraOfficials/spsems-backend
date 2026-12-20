# apps/institutions/migrations/

## Purpose

Schema history for the institutions tenant-hierarchy models. Contains `0001_initial`, creating the `Institution`, `Faculty`, and `Department` tables with their unique constraints and regex-validated columns.

---

## Endpoints

None. Migration definitions only.

---

## Related screens

None. Schema artefacts are consumed by deployments and CI's `makemigrations --check` gate, not by client screens.

---

## Others

`0001_initial.py` is generated via `python manage.py makemigrations institutions --name initial`. Later phases append further migrations; never hand-edit an applied migration.
