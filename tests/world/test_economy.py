import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from world.economy import EconomyEngine, CreditTransaction, _make_tx
from config.constants import CREDIT_COSTS


class TestCreditTransaction:
    def test_create_transaction(self):
        tx = CreditTransaction(
            tx_id="tx-1", timestamp=1000,
            from_agent="agent-1", to_agent="system",
            amount=-0.5, reason="tax", tick=10,
        )
        assert tx.from_agent == "agent-1"
        assert tx.amount == -0.5
        assert tx.tick == 10

    def test_transaction_is_frozen(self):
        tx = CreditTransaction(
            tx_id="tx-1", timestamp=1000,
            from_agent="a", to_agent="b",
            amount=5.0, reason="reward", tick=1,
        )
        with pytest.raises(Exception):
            tx.amount = 10.0

    def test_to_dict(self):
        tx = CreditTransaction(
            tx_id="tx-1", timestamp=1000,
            from_agent="a", to_agent="b",
            amount=5.0, reason="reward", tick=1,
        )
        d = tx.to_dict()
        assert d["amount"] == 5.0
        assert d["from_agent"] == "a"

    def test_make_tx(self):
        tx = _make_tx("a", "b", 10.0, "test", 1)
        assert isinstance(tx.tx_id, str)
        assert tx.amount == 10.0
        assert tx.reason == "test"


class TestEconomyEngine:
    @pytest.fixture
    def engine(self, mock_event_logger):
        eng = EconomyEngine()
        eng._logger = mock_event_logger
        return eng

    def _make_agent(self, agent_id="agent-1", credits=50.0, status="ACTIVE",
                    episodic_size=0, tool_count=0):
        agent = MagicMock()
        agent.agent_id = agent_id
        agent.credits = credits
        agent.status = status
        memory = MagicMock()
        memory.episodic = list(range(episodic_size))
        agent.memory = memory
        agent.active_tools = list(range(tool_count))
        agent.territory_id = "territory-1"
        return agent

    async def test_process_tick_deducts_existence_tax(self, engine):
        agent = self._make_agent(credits=50.0)
        agents = {"agent-1": agent}
        await engine.process_tick(agents, {})
        assert agent.credits < 50.0

    async def test_process_tick_elder_pays_half_tax(self, engine):
        agent = self._make_agent(credits=50.0, status="ELDER")
        elder_agent = self._make_agent(credits=50.0, status="ACTIVE")
        await engine.process_tick({"elder": agent, "active": elder_agent}, {})
        elder_spent = 50.0 - agent.credits
        active_spent = 50.0 - elder_agent.credits
        assert elder_spent < active_spent

    async def test_process_tick_skips_dead_agents(self, engine):
        agent = self._make_agent(credits=50.0, status="DEAD")
        await engine.process_tick({"agent-1": agent}, {})
        assert agent.credits == 50.0

    async def test_process_tick_deducts_memory_cost(self, engine):
        agent = self._make_agent(credits=50.0, episodic_size=10)
        await engine.process_tick({"agent-1": agent}, {})
        assert agent.credits < 50.0

    async def test_process_tick_deducts_tool_cost(self, engine):
        agent = self._make_agent(credits=50.0, tool_count=5)
        await engine.process_tick({"agent-1": agent}, {})
        assert agent.credits < 50.0

    async def test_process_tick_flags_starvation_risk(self, engine):
        agent = self._make_agent(credits=0.0)
        await engine.process_tick({"agent-1": agent}, {})
        assert agent.credits <= 0

    async def test_reward_task_completion_success(self, engine):
        agent = self._make_agent(credits=10.0)
        reward = await engine.reward_task_completion(agent, task_complexity=5.0, success=True)
        assert reward > 0
        assert agent.credits == 10.0 + reward

    async def test_reward_task_completion_failure(self, engine):
        agent = self._make_agent(credits=10.0)
        reward = await engine.reward_task_completion(agent, task_complexity=5.0, success=False)
        assert reward == 0.0
        assert agent.credits == 10.0

    async def test_reward_with_territory_bonus(self, engine):
        agent = self._make_agent(credits=10.0)
        territory = MagicMock()
        territory.get_resource_availability.return_value = {"credits": 0.2}
        reward = await engine.reward_task_completion(agent, 5.0, True, territory)
        bonus_reward = await engine.reward_task_completion(
            self._make_agent(credits=10.0, agent_id="agent-2"),
            5.0, True,
        )
        assert reward > bonus_reward

    async def test_charge_reproduction_sufficient_credits(self, engine):
        agent = self._make_agent(credits=50.0)
        result = await engine.charge_reproduction(agent, num_children=2)
        assert result is True
        assert agent.credits < 50.0

    async def test_charge_reproduction_insufficient_credits(self, engine):
        agent = self._make_agent(credits=1.0)
        result = await engine.charge_reproduction(agent, num_children=2)
        assert result is False
        assert agent.credits == 1.0

    async def test_charge_migration_sufficient(self, engine):
        agent = self._make_agent(credits=50.0)
        result = await engine.charge_migration(agent, package_size_mb=2.0)
        assert result is True
        assert agent.credits < 50.0

    async def test_charge_migration_insufficient(self, engine):
        agent = self._make_agent(credits=1.0)
        result = await engine.charge_migration(agent, package_size_mb=10.0)
        assert result is False

    async def test_process_death_transfer(self, engine):
        agent = self._make_agent(credits=30.0)
        territory = MagicMock()
        territory.resources = {"credit_pool": 100.0}
        territory.territory_id = "territory-1"
        returned = await engine.process_death_transfer(agent, territory)
        assert returned == 30.0
        assert territory.resources["credit_pool"] == 130.0

    async def test_process_death_transfer_zero_credits(self, engine):
        agent = self._make_agent(credits=0.0)
        territory = MagicMock()
        returned = await engine.process_death_transfer(agent, territory)
        assert returned == 0.0

    async def test_process_teaching_sufficient(self, engine):
        teacher = self._make_agent(credits=10.0)
        student = self._make_agent(credits=5.0, agent_id="student-1")
        result = await engine.process_teaching(teacher, student)
        assert result is True

    async def test_process_teaching_insufficient(self, engine):
        teacher = self._make_agent(credits=0.5)
        student = self._make_agent(credits=5.0, agent_id="student-1")
        result = await engine.process_teaching(teacher, student)
        assert result is False

    def test_calculate_gini_coefficient_equality(self, engine):
        agents = {
            "a": self._make_agent(credits=100.0, agent_id="a"),
            "b": self._make_agent(credits=100.0, agent_id="b"),
        }
        gini = engine.calculate_gini_coefficient(agents)
        assert gini == 0.0

    def test_calculate_gini_coefficient_inequality(self, engine):
        agents = {
            "a": self._make_agent(credits=1000.0, agent_id="a"),
            "b": self._make_agent(credits=1.0, agent_id="b"),
        }
        gini = engine.calculate_gini_coefficient(agents)
        assert 0 < gini < 1.0

    def test_calculate_gini_coefficient_single_agent(self, engine):
        agents = {"a": self._make_agent(credits=100.0, agent_id="a")}
        assert engine.calculate_gini_coefficient(agents) == 0.0

    def test_calculate_gini_coefficient_excludes_dead(self, engine):
        agents = {
            "a": self._make_agent(credits=100.0, agent_id="a"),
            "b": self._make_agent(credits=50.0, agent_id="b", status="DEAD"),
        }
        gini = engine.calculate_gini_coefficient(agents)
        assert gini == 0.0

    def test_get_economic_report(self, engine):
        agents = {
            "a": self._make_agent(credits=100.0, agent_id="a"),
            "b": self._make_agent(credits=50.0, agent_id="b"),
        }
        territories = {
            "t1": MagicMock(credit_pool=200.0),
        }
        report = engine.get_economic_report(agents, territories)
        assert report["total_credits_in_system"] == 350.0
        assert report["alive_agent_count"] == 2
        assert report["richest_agent"]["agent_id"] == "a"
        assert report["poorest_alive_agent"]["agent_id"] == "b"
        assert report["average_credits"] == 75.0
        assert 0 <= report["gini_coefficient"] <= 1.0
