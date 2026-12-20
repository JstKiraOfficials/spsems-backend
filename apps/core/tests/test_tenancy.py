"""
apps/core/tests/test_tenancy.py — Tests for the tenant context module.

Covers activation/clearing, nesting-safe restoration (including the
exception path), the mandatory cross-tenant reason with its WARNING audit
event, and import-smoke coverage for the abstract model module so the CI
coverage floor keeps measuring it (database-backed manager/model tests run
from Phase 09 once the institutions app exists).
"""

import importlib
from uuid import uuid4

import pytest

from apps.core import tenancy


class TestTenantActivation:
    """Tests for activate/deactivate/current_institution_id."""

    def test_activate_sets_and_deactivate_clears_context(self) -> None:
        """
        activate stores the institution id; deactivate clears it fully.

        Raises:
            AssertionError: if the stored or cleared values differ.
        """
        institution_id = uuid4()
        tenancy.activate(institution_id)
        assert tenancy.current_institution_id() == institution_id
        assert tenancy.is_cross_tenant() is False

        tenancy.deactivate()
        assert tenancy.current_institution_id() is None


class TestUseInstitutionNesting:
    """Tests for the nesting-safe use_institution context manager."""

    def test_nested_contexts_restore_previous_institution(self) -> None:
        """
        Exiting an inner context must restore the outer institution id.

        Raises:
            AssertionError: if restoration returns anything other than the
                exact previous id at each nesting level.
        """
        outer_id, inner_id = uuid4(), uuid4()
        tenancy.activate(outer_id)

        with tenancy.use_institution(inner_id):
            assert tenancy.current_institution_id() == inner_id
            with tenancy.use_institution(outer_id):
                assert tenancy.current_institution_id() == outer_id
            # Inner-most exit restored the inner block's id.
            assert tenancy.current_institution_id() == inner_id
        # Outer-most exit restored the pre-block id.
        assert tenancy.current_institution_id() == outer_id

    def test_context_restored_when_block_raises(self) -> None:
        """
        An exception inside the block must still restore prior state.

        Raises:
            AssertionError: if the previous institution id is not restored.
        """
        before_id, inside_id = uuid4(), uuid4()
        tenancy.activate(before_id)

        with pytest.raises(RuntimeError), tenancy.use_institution(inside_id):
            assert tenancy.current_institution_id() == inside_id
            raise RuntimeError("simulated block failure")

        assert tenancy.current_institution_id() == before_id


class TestCrossTenant:
    """Tests for the audited cross-tenant bypass."""

    def test_blank_reason_is_rejected(self) -> None:
        """
        Empty and whitespace-only reasons must raise ValueError.

        Raises:
            AssertionError: if any blank reason is accepted.
        """
        for reason in ("", "   "):
            with pytest.raises(ValueError), tenancy.cross_tenant(reason):
                pass  # pragma: no cover - unreachable by construction

    def test_cross_tenant_sets_state_and_logs_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """
        The bypass toggles state and emits the audited WARNING event.

        Purpose:
            Verifies the ``cross_tenant_access`` audit record carries the
            supplied reason and a caller name (BA rule: audited tenant
            bypass), and that state fully resets on exit.

        Args:
            caplog: pytest fixture capturing log records.

        Raises:
            AssertionError: if the event fields or state transitions differ.
        """
        with (
            caplog.at_level("WARNING", logger="apps.core.tenancy"),
            tenancy.cross_tenant("platform provisioning"),
        ):
            assert tenancy.is_cross_tenant() is True

        assert tenancy.is_cross_tenant() is False
        records = [r for r in caplog.records if "cross_tenant_access" in r.message]
        assert records, "Expected a cross_tenant_access WARNING record."
        assert "platform provisioning" in records[0].message
        assert "test_cross_tenant_sets_state_and_logs_warning" in records[0].message


class TestCoreModuleImports:
    """Import-smoke coverage keeping core modules measured by CI coverage."""

    def test_models_and_app_config_import_and_patch(self) -> None:
        """
        Abstract model module and app config must import and initialise.

        Purpose:
            Keeps ``apps.core.models`` and the django-stubs runtime patch
            executed under coverage so the CI floor measures them; also
            asserts the manager/abstract hierarchy is import-clean.

        Raises:
            AssertionError: if any expected symbol is missing after import.
        """
        models_module = importlib.import_module("apps.core.models")
        apps_module = importlib.import_module("apps.core.apps")

        config = apps_module.CoreConfig("core", apps_module)
        config.ready()

        for symbol in ("BaseModel", "TenantModel", "TenantManager", "DepartmentScopedModel"):
            assert hasattr(models_module, symbol), f"models module lost {symbol}."
