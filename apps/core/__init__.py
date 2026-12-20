"""
apps/core/__init__.py — Package marker for the SPSEMS core app.

The core app provides cross-cutting, domain-agnostic building blocks only:
tenant context management (``core.tenancy``), abstract base models
(``core.models``), and login identifier helpers (``core.identifiers``).

Boundary rule: nothing in this package may import a domain application such
as ``institutions`` or ``accounts``; tenant models are referenced exclusively
via the ``SPSEMS_INSTITUTION_MODEL`` / ``SPSEMS_DEPARTMENT_MODEL`` settings
strings.
"""
