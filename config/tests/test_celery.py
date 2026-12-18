"""
config/tests/test_celery.py — Unit tests for the Celery configuration.

Verifies that the six isolated queues and the reliability/reliability-related
settings defined in ``config/settings/base.py`` remain as specified. These
tests import settings modules directly and never contact a broker: the test
settings module forces eager mode with an in-memory broker.

BA rules covered: queue isolation (critical/default/notifications/files/
reports/ml) and task reliability guarantees (late acks, reject-on-worker-lost,
time limits).
"""

import types

import pytest


@pytest.fixture(scope="module")
def base() -> types.ModuleType:
    """
    Provide the base settings module for direct attribute assertions.

    Returns:
        The imported ``config.settings.base`` module.
    """
    import config.settings.base as base

    return base


class TestCeleryQueues:
    """Tests for the six isolated task queues."""

    def test_celery_queues_configured(self, base: types.ModuleType) -> None:
        """
        CELERY_TASK_QUEUES must contain exactly the six named queues and the
        default queue must be "default".

        Purpose:
            Guards queue isolation — new queues must be a deliberate change,
            and no queue may be dropped silently (BA rule: queue topology).

        Args:
            base: the base settings module fixture.

        Raises:
            AssertionError: if the queue set differs or the default queue is
                not "default".
        """
        queue_names = {queue.name for queue in base.CELERY_TASK_QUEUES}
        expected_names = {
            "critical",
            "default",
            "notifications",
            "files",
            "reports",
            "ml",
        }

        assert queue_names == expected_names, (
            f"Queue set mismatch. Expected exactly {sorted(expected_names)}, "
            f"got: {sorted(queue_names)}"
        )
        assert base.CELERY_TASK_DEFAULT_QUEUE == "default", (
            "CELERY_TASK_DEFAULT_QUEUE must be 'default'."
        )


class TestCeleryReliabilitySettings:
    """Tests for Celery delivery- and execution-reliability settings."""

    def test_celery_reliability_settings(self, base: types.ModuleType) -> None:
        """
        Reliability settings must keep their specified values.

        Purpose:
            Ensures tasks are acknowledged only after completion, are
            requeued when a worker dies, impose hard/soft time limits, and
            skip result storage entirely (BA rule: task reliability policy).

        Args:
            base: the base settings module fixture.

        Raises:
            AssertionError: if any of the reliability settings deviates.
        """
        # Late acks + reject-on-worker-lost give at-least-once execution.
        assert base.CELERY_TASK_ACKS_LATE is True, (
            "CELERY_TASK_ACKS_LATE must be True."
        )
        assert base.CELERY_TASK_REJECT_ON_WORKER_LOST is True, (
            "CELERY_TASK_REJECT_ON_WORKER_LOST must be True."
        )

        # Results are unused; nothing must persist them anywhere.
        assert base.CELERY_TASK_IGNORE_RESULT is True, (
            "CELERY_TASK_IGNORE_RESULT must be True."
        )
        assert base.CELERY_RESULT_BACKEND is None, (
            "CELERY_RESULT_BACKEND must be None."
        )

        # Hard and soft limits bound runaway tasks (5 min hard, 4.5 min soft).
        assert base.CELERY_TASK_TIME_LIMIT == 300, (
            "CELERY_TASK_TIME_LIMIT must be 300."
        )
        assert base.CELERY_TASK_SOFT_TIME_LIMIT == 270, (
            "CELERY_TASK_SOFT_TIME_LIMIT must be 270."
        )
