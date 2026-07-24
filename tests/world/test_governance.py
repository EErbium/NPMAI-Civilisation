import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from world.governance import Proposal, Election, RIDInstance
from config.constants import WORLD_CONSTANTS


class TestProposal:
    def test_create_proposal(self):
        p = Proposal(title="Limit hoarding", rule_text="No agent may hold >100 credits")
        assert p.status == "OPEN"
        assert p.total_for() == 0.0
        assert p.total_against() == 0.0
        assert p.voter_count() == 0

    def test_total_for_and_against(self):
        p = Proposal(title="Test")
        p.votes_for = {"a": 10.0, "b": 20.0}
        p.votes_against = {"c": 5.0}
        assert p.total_for() == 30.0
        assert p.total_against() == 5.0
        assert p.total_cast() == 35.0
        assert p.voter_count() == 3

    def test_to_dict(self):
        p = Proposal(title="Test", rule_text="Rule")
        d = p.to_dict()
        assert d["title"] == "Test"
        assert d["status"] == "OPEN"
        assert d["total_for"] == 0.0

    def test_no_double_counting_empty_votes(self):
        p = Proposal()
        assert p.total_for() == 0.0
        assert p.total_cast() == 0.0
        assert p.voter_count() == 0


class TestElection:
    def test_create_election(self):
        e = Election(territory_id="t1", candidates=["a", "b"])
        assert e.result is None
        assert len(e.candidates) == 2

    def test_tally_empty(self):
        e = Election(territory_id="t1", candidates=[])
        assert e.tally() == {}

    def test_tally(self):
        e = Election(territory_id="t1", candidates=["a", "b"])
        e.votes = {"v1": "a", "v2": "a", "v3": "b"}
        e.vote_weights = {"v1": 10.0, "v2": 5.0, "v3": 8.0}
        tally = e.tally()
        assert tally["a"] == 15.0
        assert tally["b"] == 8.0

    def test_winner(self):
        e = Election(territory_id="t1", candidates=["a", "b"])
        e.votes = {"v1": "a", "v2": "b"}
        e.vote_weights = {"v1": 100.0, "v2": 1.0}
        assert e.winner() == "a"

    def test_winner_no_candidates(self):
        e = Election(territory_id="t1", candidates=[])
        assert e.winner() is None

    def test_to_dict(self):
        e = Election(territory_id="t1", candidates=["a"])
        e.votes = {"v1": "a"}
        d = e.to_dict()
        assert d["territory_id"] == "t1"
        assert "tally" in d


@pytest.mark.asyncio
class TestRIDInstance:
    @pytest.fixture
    def rid(self, mock_event_logger):
        r = RIDInstance(territory_id="t-1")
        r._logger = mock_event_logger
        return r

    async def test_submit_proposal(self, rid):
        p = await rid.submit_proposal(
            agent_id="agent-1",
            title="Limit hoarding",
            rule_text="No agent may hold >100 credits",
        )
        assert p.proposal_id is not None
        assert p.status == "OPEN"
        assert len(rid.proposals) == 1

    async def test_cast_vote(self, rid):
        p = await rid.submit_proposal("agent-1", "Test", "Rule")
        result = await rid.cast_vote("agent-2", p.proposal_id, in_favor=True, agent_credits=50.0)
        assert result is True
        assert p.votes_for["agent-2"] == 50.0

    async def test_cast_vote_twice_blocked(self, rid):
        p = await rid.submit_proposal("agent-1", "Test", "Rule")
        await rid.cast_vote("agent-2", p.proposal_id, True, 50.0)
        result = await rid.cast_vote("agent-2", p.proposal_id, True, 50.0)
        assert result is False

    async def test_cast_vote_closed_proposal(self, rid):
        p = await rid.submit_proposal("agent-1", "Test", "Rule")
        p.status = "PASSED"
        result = await rid.cast_vote("agent-2", p.proposal_id, True, 50.0)
        assert result is False

    async def test_process_proposal_results_passes(self, rid):
        territory = MagicMock()
        territory.resources = {"credit_pool": 1000.0}
        territory.add_law = MagicMock()

        p = await rid.submit_proposal("agent-1", "Tax reform", "Tax the rich")
        await rid.cast_vote("voter-1", p.proposal_id, True, 200.0)
        await rid.cast_vote("voter-2", p.proposal_id, True, 200.0)

        passed = await rid.process_proposal_results(p.proposal_id, territory)
        assert passed is True
        assert p.status == "PASSED"

    async def test_process_proposal_results_fails_quorum(self, rid):
        territory = MagicMock()
        territory.resources = {"credit_pool": 1000.0}

        p = await rid.submit_proposal("agent-1", "Radical law", "Extreme rule")
        await rid.cast_vote("voter-1", p.proposal_id, True, 10.0)

        passed = await rid.process_proposal_results(p.proposal_id, territory)
        assert passed is False
        assert p.status == "FAILED"

    async def test_process_proposal_results_fails_majority(self, rid):
        territory = MagicMock()
        territory.resources = {"credit_pool": 1000.0}

        p = await rid.submit_proposal("agent-1", "Contested law", "Rule")
        await rid.cast_vote("v1", p.proposal_id, True, 100.0)
        await rid.cast_vote("v2", p.proposal_id, False, 200.0)

        passed = await rid.process_proposal_results(p.proposal_id, territory)
        assert passed is False
        assert p.status == "FAILED"

    async def test_process_proposal_twice_noop(self, rid):
        territory = MagicMock()
        territory.resources = {"credit_pool": 1000.0}

        p = await rid.submit_proposal("agent-1", "Test", "Rule")
        await rid.cast_vote("v1", p.proposal_id, True, 500.0)
        await rid.process_proposal_results(p.proposal_id, territory)
        result = await rid.process_proposal_results(p.proposal_id, territory)
        assert result is False

    async def test_hold_election(self, rid):
        territory = MagicMock()
        territory.population = ["a1", "a2", "a3"]
        agents = {
            "a1": MagicMock(credits=50.0, reputation=0.9, status="ACTIVE"),
            "a2": MagicMock(credits=30.0, reputation=0.5, status="ACTIVE"),
            "a3": MagicMock(credits=10.0, reputation=0.1, status="ACTIVE"),
        }
        result = await rid.hold_election(territory, agents)
        assert result is not None

    async def test_hold_election_no_candidates(self, rid):
        territory = MagicMock()
        territory.population = []
        result = await rid.hold_election(territory, {})
        assert result is None

    async def test_enforce_laws_allows_clean_action(self, rid):
        territory = MagicMock()
        territory.is_law_violated.return_value = None
        agent = MagicMock(agent_id="agent-1")
        allowed = await rid.enforce_laws(agent, "peaceful action", territory)
        assert allowed is True

    async def test_enforce_laws_blocks_violation(self, rid):
        territory = MagicMock()
        law = MagicMock(law_id="law-1", title="No hoarding")
        territory.is_law_violated.return_value = law
        agent = MagicMock(agent_id="agent-1")
        allowed = await rid.enforce_laws(agent, "hoard credits", territory)
        assert allowed is False

    async def test_get_governance_report(self, rid):
        report = rid.get_governance_report()
        assert report["territory_id"] == "t-1"
        assert report["open_proposals"] == 0
        assert report["total_proposals"] == 0

    async def test_tick_advances_proposals(self, rid):
        territory = MagicMock()
        territory.resources = {"credit_pool": 1000.0}
        p = await rid.submit_proposal("agent-1", "Test", "Rule")
        p.expires_at = 1
        await rid.tick(territory)
        assert p.status != "OPEN"
