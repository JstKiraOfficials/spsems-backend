"""
apps/institutions/__init__.py — Package marker for the institutions app.

Owns the three-level tenancy hierarchy (decisions-log row 2):
Institution → Faculty → Department. This app is the sole provider of the
models referenced by the ``SPSEMS_INSTITUTION_MODEL`` and
``SPSEMS_DEPARTMENT_MODEL`` settings strings consumed by ``apps.core``.
"""
