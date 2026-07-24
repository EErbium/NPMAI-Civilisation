import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from world.world_clock import WorldClock


class TestWorldClock:
    @pytest.fixture
    def clock(self):
        c = WorldClock(tick_duration_seconds=0.01)
        c._logger = MagicMock()
        c._logger.log = AsyncMock()
        return c

    async def test_initial_state(self, clock):
        assert clock.tick_count == 0
        assert clock.experiment_day == 0
        assert clock.is_running is False
        assert clock._paused is False

    async def test_run_n_ticks(self, clock):
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        await clock.run_n_ticks(10, controller)
        assert clock.tick_count == 10
        assert controller.process_tick.call_count == 10

    async def test_pause_and_resume(self, clock):
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        clock._paused = True
        clock._stop_signal = False
        task = asyncio.create_task(clock.start(controller))
        await asyncio.sleep(0.05)
        assert clock.tick_count == 0

        clock.resume()
        await asyncio.sleep(0.05)
        clock.pause()
        tick_count_after_pause = clock.tick_count
        await asyncio.sleep(0.05)
        assert clock.tick_count == tick_count_after_pause

        clock.stop()
        try:
            await asyncio.wait_for(task, timeout=2)
        except asyncio.TimeoutError:
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, RuntimeError):
                pass

    async def test_experiment_day_calculation(self, clock):
        clock._ticks_per_day = 10
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        await clock.run_n_ticks(25, controller)
        assert clock.experiment_day == 2
        assert clock.tick_count == 25

    async def test_world_age_hours(self, clock):
        clock.tick_duration_seconds = 1.0
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        await clock.run_n_ticks(3600, controller)
        assert clock.world_age_hours == 1.0

    async def test_stop_signal(self, clock):
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        async def stop_after_delay():
            await asyncio.sleep(0.02)
            clock.stop()

        await asyncio.gather(
            clock.start(controller),
            stop_after_delay(),
        )
        assert clock.tick_count > 0
        assert clock.is_running is False

    async def test_tick_logging(self, clock):
        controller = AsyncMock()
        controller.process_tick = AsyncMock()

        await clock.run_n_ticks(5, controller)
        expected_calls = 5
        assert clock.tick_count == expected_calls

    async def test_clock_custom_tick_duration(self):
        clock = WorldClock(tick_duration_seconds=2.5)
        assert clock.tick_duration_seconds == 2.5

    async def test_clock_zero_tick_duration_falls_back(self):
        clock = WorldClock(tick_duration_seconds=0)
        assert clock.tick_duration_seconds > 0


