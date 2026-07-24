import uuid
import pytest
from world.territory import Territory, TerritoryLaw, TerritoryManager
from config.constants import BorderPolicy


class TestTerritoryLaw:
    def test_create_law(self):
        law = TerritoryLaw(title="No hoarding", rule_text="No agent shall hoard credits beyond 100.")
        assert law.is_active()
        assert law.status == "ACTIVE"
        assert isinstance(law.law_id, str)

    def test_repeal_law(self):
        law = TerritoryLaw(title="Test law")
        law.repeal()
        assert not law.is_active()
        assert law.status == "REPEALED"

    def test_to_dict_round_trip(self):
        law = TerritoryLaw(title="Test", rule_text="Rule", vote_count=5)
        d = law.to_dict()
        restored = TerritoryLaw.from_dict(d)
        assert restored.title == "Test"
        assert restored.rule_text == "Rule"
        assert restored.vote_count == 5

    def test_from_dict_ignores_extra_keys(self):
        d = {"law_id": str(uuid.uuid4()), "title": "Test", "unknown": "val"}
        law = TerritoryLaw.from_dict(d)
        assert law.title == "Test"


class TestTerritory:
    def test_create_territory(self):
        t = Territory(name="Alpha", host="server-1", cpu_limit=80.0, agent_capacity=20)
        assert t.name == "Alpha"
        assert t.host == "server-1"
        assert t.get_population_count() == 0
        assert t.border_policy == BorderPolicy.OPEN
        assert t.health == 1.0

    def test_add_agent_within_capacity(self):
        t = Territory(agent_capacity=2)
        assert t.add_agent("agent-1") is True
        assert t.add_agent("agent-2") is True
        assert t.get_population_count() == 2

    def test_add_agent_at_capacity(self):
        t = Territory(agent_capacity=1)
        t.add_agent("agent-1")
        assert t.add_agent("agent-2") is False
        assert t.get_population_count() == 1

    def test_add_agent_duplicate_noop(self):
        t = Territory(agent_capacity=5)
        t.add_agent("agent-1")
        t.add_agent("agent-1")
        assert t.get_population_count() == 1

    def test_remove_agent(self):
        t = Territory(agent_capacity=5)
        t.add_agent("agent-1")
        t.add_agent("agent-2")
        t.remove_agent("agent-1")
        assert t.get_population_count() == 1
        assert "agent-1" not in t.population

    def test_remove_nonexistent_agent(self):
        t = Territory()
        t.remove_agent("nobody")  # should not raise

    def test_credit_pool(self):
        t = Territory(starting_credits=500.0)
        assert t.credit_pool == 500.0
        t.credit_pool = 200.0
        assert t.credit_pool == 200.0
        t.credit_pool = -50.0
        assert t.credit_pool == 0.0

    def test_border_policy_setter(self):
        t = Territory()
        t.border_policy = BorderPolicy.RESTRICTED
        assert t.border_policy == BorderPolicy.RESTRICTED

    def test_resource_usage(self):
        t = Territory(agent_capacity=10)
        t.add_agent("agent-1")
        t.add_agent("agent-2")
        usage = t.resource_usage
        assert usage["population"] == 2
        assert usage["capacity"] == 10
        assert usage["population_pct"] == 20.0

    def test_calculate_overpopulation_pressure(self):
        t = Territory(agent_capacity=10)
        assert t.calculate_overpopulation_pressure() == 0.0
        t.add_agent("a1")
        assert t.calculate_overpopulation_pressure() == 0.1
        for i in range(2, 11):
            t.add_agent(f"a{i}")
        assert t.calculate_overpopulation_pressure() == 1.0
        t._population.append("a_extra")
        assert t.calculate_overpopulation_pressure() > 1.0

    def test_get_resource_availability(self):
        t = Territory(agent_capacity=10)
        avail = t.get_resource_availability()
        assert "cpu" in avail
        assert "ram" in avail
        assert "capacity" in avail
        assert "credits" in avail

    def test_add_law(self):
        t = Territory()
        law = TerritoryLaw(title="Law 1")
        t.add_law(law)
        assert len(t.get_active_laws()) == 1

    def test_add_duplicate_law_noop(self):
        t = Territory()
        law = TerritoryLaw(title="Law 1")
        t.add_law(law)
        t.add_law(law)
        assert len(t.get_active_laws()) == 1

    def test_repeal_law(self):
        t = Territory()
        law = TerritoryLaw(title="Law 1")
        t.add_law(law)
        assert t.repeal_law(law.law_id) is True
        assert len(t.get_active_laws()) == 0
        assert t.repeal_law("nonexistent") is False

    def test_is_law_violated(self):
        t = Territory()
        # rule_text with "no <keyword>" — the heuristic extracts the word after "no"
        law = TerritoryLaw(title="No hoarding", rule_text="No hoard")
        t.add_law(law)
        assert t.is_law_violated("I will hoard all the credits") is not None
        assert t.is_law_violated("I will share resources") is None

    def test_tick_increments_age(self):
        t = Territory()
        old_age = t.age
        t.tick()
        assert t.age == old_age + 1

    def test_tick_applies_maintenance(self):
        t = Territory(starting_credits=100.0)
        t.tick()
        assert t.credit_pool < 100.0

    def test_tick_updates_health(self):
        t = Territory(starting_credits=100.0)
        t.tick()
        assert 0 <= t.health <= 1.0

    def test_to_dict_round_trip(self):
        t = Territory(name="Alpha", host="server-1", agent_capacity=10)
        t.add_agent("agent-1")
        t.add_law(TerritoryLaw(title="Law 1"))
        d = t.to_dict()
        restored = Territory.from_dict(d)
        assert restored.name == "Alpha"
        assert restored.host == "server-1"
        assert restored.get_population_count() == 1
        assert len(restored.laws) == 1

    def test_get_state_snapshot(self):
        t = Territory(name="Beta")
        snap = t.get_state_snapshot()
        assert snap["name"] == "Beta"
        assert "snapshot_at" in snap
        assert "resource_usage" in snap


class TestTerritoryManager:
    def test_create_territory(self):
        tm = TerritoryManager()
        t = tm.create_territory(name="Alpha", host="host-1")
        assert t.name == "Alpha"
        assert t.territory_id in tm._territories

    def test_get_territory(self):
        tm = TerritoryManager()
        t = tm.create_territory(name="Alpha")
        assert tm.get_territory(t.territory_id) is t
        assert tm.get_territory("nonexistent") is None

    def test_get_all_territories(self):
        tm = TerritoryManager()
        tm.create_territory(name="A")
        tm.create_territory(name="B")
        assert len(tm.get_all_territories()) == 2

    def test_register_territory(self):
        tm = TerritoryManager()
        t = Territory(name="Custom")
        tm.register_territory(t)
        assert tm.get_territory(t.territory_id) is t

    def test_get_least_populated(self):
        tm = TerritoryManager()
        t1 = tm.create_territory(name="Full", config={"agent_capacity": 10})
        t2 = tm.create_territory(name="Empty", config={"agent_capacity": 10})
        t1.add_agent("a1")
        assert tm.get_least_populated().name == "Empty"

    def test_get_least_populated_empty(self):
        tm = TerritoryManager()
        assert tm.get_least_populated() is None

    def test_get_open_territories(self):
        tm = TerritoryManager()
        t1 = tm.create_territory(name="Open")
        t2 = tm.create_territory(name="Closed")
        t2.border_policy = BorderPolicy.CLOSED
        open_territories = tm.get_open_territories()
        assert t1 in open_territories
        assert t2 not in open_territories

    def test_tick_all(self):
        tm = TerritoryManager()
        t = tm.create_territory(name="A")
        old_age = t.age
        tm.tick_all()
        assert t.age == old_age + 1

    def test_get_network_map(self):
        tm = TerritoryManager()
        tm.create_territory(name="Alpha")
        tm.create_territory(name="Beta")
        net = tm.get_network_map()
        assert len(net["nodes"]) == 2
        assert net["edges"] == []
