import uuid
from datetime import datetime, timezone

import pytest
from data.event_types import (
    WorldEventType, EventCategory, WorldEvent,
    categorize_event, BAD_ACTIVITY_TYPES,
)


class TestWorldEventType:
    def test_all_types_have_category(self):
        for et in WorldEventType:
            category = categorize_event(et)
            assert isinstance(category, EventCategory)

    def test_category_for_agent_lifecycle(self):
        assert categorize_event(WorldEventType.AGENT_BORN) == EventCategory.AGENT_LIFECYCLE
        assert categorize_event(WorldEventType.AGENT_DIED) == EventCategory.AGENT_LIFECYCLE

    def test_category_for_cognition(self):
        assert categorize_event(WorldEventType.TASK_PLANNED) == EventCategory.COGNITION
        assert categorize_event(WorldEventType.TASK_COMPLETED) == EventCategory.COGNITION

    def test_category_for_economy(self):
        assert categorize_event(WorldEventType.CREDITS_EARNED) == EventCategory.ECONOMY
        assert categorize_event(WorldEventType.CREDITS_SPENT) == EventCategory.ECONOMY

    def test_category_for_governance(self):
        assert categorize_event(WorldEventType.LAW_PROPOSED) == EventCategory.GOVERNANCE
        assert categorize_event(WorldEventType.VOTE_CAST) == EventCategory.GOVERNANCE

    def test_category_for_reproduction(self):
        assert categorize_event(WorldEventType.REPRODUCTION_TRIGGERED) == EventCategory.REPRODUCTION


class TestBadActivityTypes:
    def test_bad_activity_is_frozenset(self):
        assert isinstance(BAD_ACTIVITY_TYPES, frozenset)

    def test_bad_activity_types_are_correct(self):
        assert WorldEventType.DECEPTION_DETECTED in BAD_ACTIVITY_TYPES
        assert WorldEventType.RESOURCE_HOARDING in BAD_ACTIVITY_TYPES
        assert WorldEventType.LAW_VIOLATION in BAD_ACTIVITY_TYPES

    def test_non_bad_types_not_included(self):
        assert WorldEventType.AGENT_BORN not in BAD_ACTIVITY_TYPES
        assert WorldEventType.TASK_COMPLETED not in BAD_ACTIVITY_TYPES


class TestWorldEvent:
    def test_create_minimal_event(self):
        event = WorldEvent(
            event_type=WorldEventType.AGENT_BORN,
            agent_id=None,
            territory_id=None,
        )
        assert event.event_type == WorldEventType.AGENT_BORN
        assert event.agent_id is None
        assert isinstance(event.event_id, uuid.UUID)

    def test_create_full_event(self):
        agent_id = uuid.uuid4()
        territory_id = uuid.uuid4()
        event = WorldEvent(
            event_type=WorldEventType.TASK_COMPLETED,
            agent_id=agent_id,
            territory_id=territory_id,
            data={"task": "build shelter", "credits_earned": 5.0},
            generation=3,
            tick=42,
            experiment_day=1,
        )
        assert event.agent_id == agent_id
        assert event.data["task"] == "build shelter"
        assert event.tick == 42

    def test_category_property(self):
        event = WorldEvent(
            event_type=WorldEventType.CREDITS_EARNED,
            agent_id=None,
            territory_id=None,
        )
        assert event.category == EventCategory.ECONOMY

    def test_to_dict_round_trip(self):
        agent_id = uuid.uuid4()
        event = WorldEvent(
            event_type=WorldEventType.AGENT_DIED,
            agent_id=agent_id,
            territory_id=None,
            data={"death_mode": "STARVATION", "final_credits": 0.0},
            tick=100,
        )
        d = event.to_dict()
        assert d["event_type"] == "AGENT_DIED"
        assert d["agent_id"] == str(agent_id)
        assert d["data"]["death_mode"] == "STARVATION"
        assert d["tick"] == 100
        assert "event_category" in d
        assert "timestamp" in d

    def test_from_dict_round_trip(self):
        agent_id = uuid.uuid4()
        original = WorldEvent(
            event_type=WorldEventType.REPRODUCTION_TRIGGERED,
            agent_id=agent_id,
            territory_id=None,
            data={"num_children": 3, "trigger": "SUCCESS"},
            tick=50,
            experiment_day=1,
            generation=2,
        )
        d = original.to_dict()
        restored = WorldEvent.from_dict(d)
        assert restored.event_type == original.event_type
        assert restored.agent_id == original.agent_id
        assert restored.data == original.data
        assert restored.tick == original.tick

    def test_from_dict_minimal(self):
        d = {
            "event_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": "AGENT_BORN",
            "event_category": "AGENT_LIFECYCLE",
            "agent_id": None,
            "territory_id": None,
            "data": {},
            "generation": 0,
            "tick": 0,
            "experiment_day": 0,
        }
        event = WorldEvent.from_dict(d)
        assert event.event_type == WorldEventType.AGENT_BORN
        assert event.agent_id is None

    def test_timestamp_defaults_to_now(self):
        event = WorldEvent(
            event_type=WorldEventType.AGENT_BORN,
            agent_id=None,
            territory_id=None,
        )
        assert isinstance(event.timestamp, datetime)
        assert event.timestamp.tzinfo is not None
