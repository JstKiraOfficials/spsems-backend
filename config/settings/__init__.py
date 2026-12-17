"""
config/settings/__init__.py — Settings package marker.

Do not import anything here. Settings modules are selected by setting the
``DJANGO_SETTINGS_MODULE`` environment variable to one of:

    config.settings.local       — local development (default via manage.py)
    config.settings.test        — automated test suite
    config.settings.staging     — staging environment
    config.settings.production  — production environment

Each module imports ``config.settings.base`` and overrides as needed.
"""
