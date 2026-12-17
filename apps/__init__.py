"""
apps/__init__.py — Root package for all SPSEMS Django applications.

This package is the namespace under which every domain and core Django app
lives (e.g. ``apps.core``, ``apps.accounts``, ``apps.institutions``).
It contains no application logic of its own; its sole purpose is to mark
``apps/`` as a Python package so that setuptools and Django's app registry
can discover sub-packages via the ``apps*`` include in ``pyproject.toml``.
"""
