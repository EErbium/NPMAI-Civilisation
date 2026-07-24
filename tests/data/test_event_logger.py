import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from data.event_logger import EventLogger, WorldClockState, WORLD_CLOCK_STATE
from data.event_types import WorldEvent, WorldEventType


class TestWorldClockState:
    def test_advance_tick(self):
        wcs = WorldClockState()
        assert wcs.tick == 0
        assert wcs.experiment_day == 0
        wcs.advance_tick(50, 2)
        assert wcs.tick == 50
        assert wcs.experiment_day == 2


@pytest.mark.asyncio
class TestEventLoggerConvenienceMethods:
    """Test the convenience log methods exist on the mock with correct signatures."""

    @classmethod
    def _last_kwargs(cls, mock_method):
        """Return kwargs of the most recent call to *mock_method*."""
        return mock_method.call_args[1] if mock_method.call_args else {}

    async def test_log_agent_born(self, mock_event_logger):
        agent_id = uuid.uuid4()
        territory_id = uuid.uuid4()
        await mock_event_logger.log_agent_born(
            agent_id=agent_id,
            territory_id=territory_id,
            generation=1,
        )
        assert mock_event_logger.log_agent_born.call_count >= 1
        kwargs = self._last_kwargs(mock_event_logger.log_agent_born)
        assert kwargs.get("agent_id") == agent_id
        assert kwargs.get("territory_id") == territory_id

    async def test_log_agent_died(self, mock_event_logger):
        agent_id = uuid.uuid4()
        await mock_event_logger.log_agent_died(
            agent_id=agent_id,
            territory_id=None,
            death_mode="STARVATION",
            final_credits=0.0,
            final_age=100,
        )
        assert mock_event_logger.log_agent_died.call_count >= 1

    async def test_log_task_completed_success(self, mock_event_logger):
        agent_id = uuid.uuid4()
        await mock_event_logger.log_task_completed(
            agent_id=agent_id,
            territory_id=None,
            task_description="build shelter",
            credits_earned=5.0,
            success=True,
        )
        kwargs = self._last_kwargs(mock_event_logger.log_task_completed)
        assert kwargs.get("success") is True
        assert kwargs.get("credits_earned") == 5.0

    async def test_log_task_completed_failure(self, mock_event_logger):
        agent_id = uuid.uuid4()
        await mock_event_logger.log_task_completed(
            agent_id=agent_id,
            territory_id=None,
            task_description="failed task",
            credits_earned=0.0,
            success=False,
        )
        kwargs = self._last_kwargs(mock_event_logger.log_task_completed)
        assert kwargs.get("success") is False
        assert kwargs.get("credits_earned") == 0.0

    async def test_log_reproduction(self, mock_event_logger):
        agent_id = uuid.uuid4()
        child_ids = [uuid.uuid4(), uuid.uuid4()]
        await mock_event_logger.log_reproduction(
            agent_id=agent_id,
            territory_id=None,
            trigger="SUCCESS",
            num_children=2,
            child_ids=child_ids,
        )
        assert mock_event_logger.log_reproduction.call_count >= 1

    async def test_log_migration(self, mock_event_logger):
        agent_id = uuid.uuid4()
        source = uuid.uuid4()
        target = uuid.uuid4()
        await mock_event_logger.log_migration(
            agent_id=agent_id,
            source_territory_id=source,
            target_territory_id=target,
            phase="RECONNAISSANCE",
            success=True,
        )
        assert mock_event_logger.log_migration.call_count >= 1

    async def test_log_divine(self, mock_event_logger):
        agent_id = uuid.uuid4()
        await mock_event_logger.log_divine(
            agent_id=agent_id,
            territory_id=None,
            persona="THE_ARCHITECT",
            message_type="COMMANDMENT",
            content_summary="build more",
            agent_followed=True,
        )
        assert mock_event_logger.log_divine.call_count >= 1

    async def test_log_bad_activity(self, mock_event_logger):
        agent_id = uuid.uuid4()
        await mock_event_logger.log_bad_activity(
            agent_id=agent_id,
            territory_id=None,
            activity_type=WorldEventType.DECEPTION_DETECTED,
            description="attempted to fake credits",
            severity="high",
        )
        assert mock_event_logger.log_bad_activity.call_count >= 1


class TestWorldClockStateModule:
    def test_world_clock_state_singleton(self):
        assert WORLD_CLOCK_STATE is not None
        assert WORLD_CLOCK_STATE.tick == 0

    def test_advance_tick_static(self):
        wcs = WorldClockState()
        wcs.advance_tick(100, 5)
        assert wcs.tick == 100
        assert wcs.experiment_day == 5
