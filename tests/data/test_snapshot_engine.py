import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from data.snapshot_engine import SnapshotEngine


class TestSnapshotCadence:
    def setup_method(self):
        self.engine = SnapshotEngine()
        self.engine._agent_interval = 100
        self.engine._territory_interval = 100
        self.engine._world_interval = 1000

    def test_should_snapshot_agent_on_interval(self):
        assert self.engine.should_snapshot_agent(0) is True
        assert self.engine.should_snapshot_agent(100) is True
        assert self.engine.should_snapshot_agent(50) is False

    def test_should_snapshot_territory_on_interval(self):
        assert self.engine.should_snapshot_territory(100) is True
        assert self.engine.should_snapshot_territory(99) is False

    def test_should_snapshot_world_on_interval(self):
        assert self.engine.should_snapshot_world(0) is True
        assert self.engine.should_snapshot_world(1000) is True
        assert self.engine.should_snapshot_world(500) is False

    def test_zero_interval_disables(self):
        self.engine._agent_interval = 0
        assert self.engine.should_snapshot_agent(0) is False


@pytest.mark.asyncio
class TestSnapshotAgent:
    async def test_take_agent_snapshot(self, mock_supabase):
        engine = SnapshotEngine()
        engine._agent_interval = 100

        agent = MagicMock()
        agent.agent_id = uuid.uuid4()
        agent.name = "TestAgent"
        agent.generation = 1
        agent.territory_id = uuid.uuid4()
        agent.status = "ACTIVE"
        agent.credits = 50.0
        agent.age = 10
        agent.health = 1.0
        agent.reputation = 0.8
        agent.divine_favor = 0.0

        snapshot_id = await engine.take_agent_snapshot(agent, tick=100, force=True)
        assert snapshot_id is not None
        assert isinstance(snapshot_id, uuid.UUID)

        rows = mock_supabase._tables.get("agent_states", [])
        assert len(rows) == 1
        assert rows[0]["agent_id"] == str(agent.agent_id)

    async def test_take_agent_snapshot_noop_outside_cadence(self, mock_supabase):
        engine = SnapshotEngine()
        engine._agent_interval = 100
        result = await engine.take_agent_snapshot(MagicMock(), tick=50, force=False)
        assert result is None


@pytest.mark.asyncio
class TestSnapshotTerritory:
    async def test_take_territory_snapshot(self, mock_supabase):
        engine = SnapshotEngine()
        engine._territory_interval = 100

        territory = MagicMock()
        territory.territory_id = uuid.uuid4()
        territory.name = "Alpha"
        territory.host = "localhost"
        territory.resources = {"credit_pool": 200.0}
        territory.population = ["agent-1", "agent-2"]

        snapshot_id = await engine.take_territory_snapshot(territory, tick=100, force=True)
        assert snapshot_id is not None

        rows = mock_supabase._tables.get("territory_states", [])
        assert len(rows) == 1


@pytest.mark.asyncio
class TestSnapshotWorld:
    async def test_take_world_snapshot(self, mock_supabase):
        engine = SnapshotEngine()
        engine._world_interval = 1000

        controller = MagicMock()
        controller.total_agents = 10
        controller.total_territories = 3
        controller.total_credits_in_circulation = 500.0
        controller.experiment_day = 2

        result = await engine.take_world_snapshot(controller, tick=1000, force=True)
        assert result is not None
        assert result["tick"] == 1000

    async def test_take_world_snapshot_noop(self, mock_supabase):
        engine = SnapshotEngine()
        engine._world_interval = 1000
        result = await engine.take_world_snapshot(MagicMock(), tick=500, force=False)
        assert result is None


class TestDiffSnapshots:
    def test_diff_snapshots_finds_changes(self):
        snap1 = {"state": {"credits": 50.0, "status": "ACTIVE", "name": "A"}}
        snap2 = {"state": {"credits": 30.0, "status": "ACTIVE", "name": "B"}}
        diff = SnapshotEngine.diff_snapshots(snap1, snap2)
        assert "credits" in diff
        assert "name" in diff
        assert "status" not in diff
        assert diff["credits"]["before"] == 50.0
        assert diff["credits"]["after"] == 30.0

    def test_diff_snapshots_empty_states(self):
        diff = SnapshotEngine.diff_snapshots({}, {})
        assert diff == {}

    def test_diff_snapshots_missing_keys(self):
        snap1 = {"state": {"credits": 50.0}}
        snap2 = {"state": {}}
        diff = SnapshotEngine.diff_snapshots(snap1, snap2)
        assert "credits" in diff
        assert diff["credits"]["before"] == 50.0
        assert diff["credits"]["after"] is None
