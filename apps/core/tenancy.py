"""
apps/core/tenancy.py — Tenant context management via context variables.

Provides the process-/task-local tenant context that the abstract tenant
models and (from Phase 07) the base API views rely on for row scoping.

Contract:
    - ``activate`` / ``deactivate`` set or clear the current institution.
    - ``use_institution`` is a nesting-safe context manager restoring the
      exact previous institution id on exit, including on exceptions.
    - ``cross_tenant`` is the single sanctioned bypass hatch: it requires a
      non-empty human-readable reason, emits a WARNING audit event naming the
      caller, and restores the previous cross-tenant state on exit.
    - ``TenantContextMissing`` / ``TenantMismatch`` are the errors raised by
      the scoped manager and models when isolation invariants are violated.

No database access and no domain-app imports occur in this module.
"""

import contextvars
import inspect
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

logger = logging.getLogger(__name__)


class TenantContextMissing(RuntimeError):
    """Raised when tenant-scoped work runs without an active institution."""

    def __init__(self, message: str = "Tenant context is missing.") -> None:
        """
        Initialise the error.

        Args:
            message: human-readable explanation shown in logs and tracebacks.
        """
        super().__init__(message)


class TenantMismatch(RuntimeError):
    """Raised when an object belongs to a different institution than the context."""

    def __init__(self, message: str = "Object institution does not match the context.") -> None:
        """
        Initialise the error.

        Args:
            message: human-readable explanation shown in logs and tracebacks.
        """
        super().__init__(message)


# Context-local state. ContextVars isolate values per request/task/pytest test
# without thread-unsafe module globals.
_institution_id: contextvars.ContextVar[UUID | None] = contextvars.ContextVar(
    "spsems_institution_id", default=None
)
# Depth counter (rather than a boolean) so nested cross_tenant blocks restore
# the exact prior state on exit.
_cross_tenant_depth: contextvars.ContextVar[int] = contextvars.ContextVar(
    "spsems_cross_tenant_depth", default=0
)


def activate(institution_id: UUID) -> None:
    """
    Make ``institution_id`` the active tenant for this context.

    Args:
        institution_id: institution UUID to scope subsequent work to.

    Returns:
        None; state is stored in a context variable.
    """
    _institution_id.set(institution_id)


def deactivate() -> None:
    """
    Clear the tenant context entirely for this context.

    Resets both the active institution and any cross-tenant depth so a
    subsequent context activation cannot inherit a stale bypass state. The
    root autouse test fixture calls this after every test.

    Returns:
        None.
    """
    # Fully reset both context vars (not merely set defaults) so repeated
    # deactivate() calls remain idempotent within one context.
    _institution_id.set(None)
    _cross_tenant_depth.set(0)


def current_institution_id() -> UUID | None:
    """
    Return the active institution id, or ``None`` when no context is set.

    Returns:
        The active institution UUID, or None.
    """
    return _institution_id.get()


def is_cross_tenant() -> bool:
    """
    Report whether a cross-tenant bypass is currently active.

    Returns:
        True when at least one ``cross_tenant`` block is open.
    """
    return _cross_tenant_depth.get() > 0


@contextmanager
def use_institution(institution_id: UUID) -> Iterator[None]:
    """
    Temporarily scope work to ``institution_id`` with nesting-safe restore.

    Purpose:
        Wraps a block of work in an explicit tenant context; the exact
        previous institution id (including None) is restored on exit even
        when the block raises.

    Args:
        institution_id: institution UUID to activate inside the block.

    Yields:
        None; the block executes between enter and restore.

    Raises:
        Propagates any exception raised inside the block after restoring.
    """
    # Token-based reset preserves arbitrary nesting levels exactly.
    token = _institution_id.set(institution_id)
    try:
        yield
    finally:
        _institution_id.reset(token)


@contextmanager
def cross_tenant(reason: str) -> Iterator[None]:
    """
    Temporarily allow cross-tenant access with an auditable reason.

    Purpose:
        Single sanctioned bypass for administrative or platform flows. A
        non-empty reason is mandatory, and a WARNING audit event naming the
        caller is logged before the bypass opens.

    Args:
        reason: short human-readable justification; must not be blank.

    Yields:
        None; the block executes while cross-tenant access is permitted.

    Raises:
        ValueError: if ``reason`` is empty or whitespace-only.
        Propagates any exception raised inside the block after restoring.
    """
    # Security check: a bypass without a stated reason is a programming error.
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("cross_tenant requires a non-empty reason.")

    # Derive the caller's qualified name by skipping contextlib and this
    # module's own frames so the user function name reaches the audit log.
    # inspect.stack()[1] inside @contextmanager points at contextlib.__enter__,
    # not the caller; walk past every frame owned by contextlib and tenancy.
    caller = "<unknown>"
    for frame_info in inspect.stack():
        module_name = frame_info.frame.f_globals.get("__name__", "")
        if module_name not in ("contextlib", __name__):
            caller = f"{module_name}.{frame_info.function}"
            break

    # Audit event consumed by the structured JSON logger; reason text is the
    # operator-supplied justification string and nothing else.
    logger.warning("cross_tenant_access reason=%s caller=%s", reason.strip(), caller)

    token = _cross_tenant_depth.set(_cross_tenant_depth.get() + 1)
    try:
        yield
    finally:
        _cross_tenant_depth.reset(token)
