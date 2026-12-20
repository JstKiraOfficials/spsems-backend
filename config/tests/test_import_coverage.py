"""
config/tests/test_import_coverage.py — Import-smoke tests for configuration modules.

Purpose:
    Keep every split-settings environment module, the root URL module, and the
    apps namespace import-clean under the test settings, and make those
    modules count toward the CI coverage floor (``pytest --cov-fail-under``).
    Modules that are never imported during a test run are reported as 0%
    covered by the ``source`` measurement configuration, so these deliberate
    imports both guard against broken settings files and keep the reported
    coverage figure meaningful.

Boundary:
    These tests perform imports and shallow attribute assertions only; no
    database, broker, cache, or HTTP interaction occurs.
"""

import importlib
import types


class TestConfigurationModuleImports:
    """Import-smoke coverage for the configuration package."""

    def test_all_settings_environment_modules_import(self) -> None:
        """
        Every split-settings module must import without raising.

        Purpose:
            Guards against syntax or import-time errors in any environment
            settings module (BA rule: configuration integrity), and ensures
            each module contributes measured statements to coverage.

        Returns:
            None. Assertions encode the contract.

        Raises:
            AssertionError: if any expected module fails to import or lacks
                a required settings attribute.
        """
        module_names = [
            "config.settings",
            "config.settings.base",
            "config.settings.local",
            "config.settings.staging",
            "config.settings.production",
            "config.settings.test",
        ]

        for module_name in module_names:
            module = importlib.import_module(module_name)
            assert module is not None, f"{module_name} must be importable."

        # Structural spot-checks: local keeps debug-on defaults and production
        # keeps debug-off hardening, guarding accidental star-import loss.
        local = importlib.import_module("config.settings.local")
        production = importlib.import_module("config.settings.production")
        assert local.DEBUG is True, "local settings must default DEBUG to True."
        assert production.DEBUG is False, "production settings must force DEBUG off."

    def test_root_url_module_imports(self) -> None:
        """
        ``config.urls`` and the ``apps`` namespace must import cleanly.

        Purpose:
            The root URLconf is only exercised at server boot, so importing
            it here catches broken URL wiring early (for example an invalid
            admin mount path) and adds the module to coverage measurement.

        Raises:
            AssertionError: if either import returns a falsy module object.
        """
        urls_module: types.ModuleType = importlib.import_module("config.urls")
        apps_module: types.ModuleType = importlib.import_module("apps")

        assert urls_module is not None, "config.urls must be importable."
        assert apps_module is not None, "the apps namespace must be importable."
