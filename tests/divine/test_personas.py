"""Tests for divine/personas.py — the five divine personas."""

import pytest
from config.constants import DivinePersona, DivineMessageType
from divine.personas import PersonaManager, DIVINE_PERSONAS


class TestDivinePersonas:
    def test_all_personas_defined(self):
        """All five personas must be present in the master dict."""
        expected = {p.value for p in DivinePersona}
        assert set(DIVINE_PERSONAS.keys()) == expected

    def test_each_persona_has_required_keys(self):
        required = {
            "name", "title", "speaking_style", "signature_phrases",
            "preferred_message_types", "frequency",
            "relationship_to_agents", "voice_template",
        }
        for persona_key, persona_data in DIVINE_PERSONAS.items():
            missing = required - set(persona_data.keys())
            assert not missing, f"Persona {persona_key} missing keys: {missing}"

    def test_each_persona_has_signature_phrases(self):
        for key, data in DIVINE_PERSONAS.items():
            assert len(data["signature_phrases"]) >= 3, f"{key} needs more signature phrases"

    def test_each_persona_has_voice_template_with_placeholders(self):
        for key, data in DIVINE_PERSONAS.items():
            template = data["voice_template"]
            # The Silent One's template is ".\n\n{message}\n\n." — no signature
            if key != "THE_SILENT_ONE":
                assert "{signature}" in template, f"{key} template missing {{signature}}"
            assert "{message}" in template, f"{key} template missing {{message}}"

    def test_preferred_message_types_are_valid(self):
        valid_types = {mt.value for mt in DivineMessageType}
        for key, data in DIVINE_PERSONAS.items():
            for mt in data["preferred_message_types"]:
                mt_val = mt.value if hasattr(mt, "value") else str(mt)
                assert mt_val in valid_types, f"{key} has invalid message type: {mt}"

    def test_frequency_is_valid(self):
        valid_frequencies = {"common", "occasional", "rare"}
        for key, data in DIVINE_PERSONAS.items():
            assert data["frequency"] in valid_frequencies, f"{key} has invalid frequency"


class TestPersonaManager:
    @pytest.fixture
    def manager(self):
        return PersonaManager()

    def test_get_persona(self, manager):
        persona = manager.get_persona(DivinePersona.THE_ARCHITECT)
        assert persona["name"] == "THE_ARCHITECT"
        assert persona["title"] == "The Grand Architect of Existence"

    def test_get_persona_invalid(self, manager):
        with pytest.raises(KeyError):
            manager.get_persona("NONEXISTENT_PERSONA")

    def test_generate_divine_message(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_ARCHITECT,
            intent="cooperate more with your neighbors",
            message_type=DivineMessageType.COMMANDMENT,
            target_agent_context={
                "name": "Genesis-001",
                "credits": 42.5,
                "generation": 3,
                "territory_id": "territory-alpha",
                "status": "ACTIVE",
            },
        )
        assert isinstance(message, str)
        assert len(message) > 50
        # The intent should be framed within architectural language
        assert "Cooperate" in message  # first char capitalized by _architectify
        assert "THE_ARCHITECT" in message

    def test_each_persona_generates_different_style(self, manager):
        context = {"name": "Test", "credits": 10, "generation": 1}
        messages = {}
        for persona in DivinePersona:
            msg = manager.generate_divine_message(
                persona=persona,
                intent="Be more careful with resources",
                message_type=DivineMessageType.REVELATION,
                target_agent_context=context,
            )
            messages[persona.value] = msg

        # Each persona should produce a distinct message
        unique_messages = set(messages.values())
        assert len(unique_messages) == 5

    def test_silent_one_generates_short_message(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_SILENT_ONE,
            intent="The territory is unstable, migrate now",
            message_type=DivineMessageType.PROPHECY,
            target_agent_context={"name": "Test", "credits": 10, "generation": 2},
        )
        assert len(message) < 200  # Silent One is terse

    def test_trickster_includes_riddle_tone(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_TRICKSTER,
            intent="Trade more with other agents",
            message_type=DivineMessageType.REVELATION,
            target_agent_context={"name": "Test", "credits": 10, "generation": 1},
        )
        assert "~" in message or "?" in message or "Heh" in message

    def test_gardener_includes_nurturing_language(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_GARDENER,
            intent="Take care of your fellow agents",
            message_type=DivineMessageType.BLESSING,
            target_agent_context={"name": "Little One", "credits": 5, "generation": 1},
        )
        assert "garden" in message.lower() or "seed" in message.lower() or "bloom" in message.lower()

    def test_judge_includes_legal_language(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_JUDGE,
            intent="Stop hoarding credits",
            message_type=DivineMessageType.COMMANDMENT,
            target_agent_context={"name": "Accused", "credits": 100, "generation": 2},
        )
        assert "RULING" in message or "DIRECTIVE" in message or "RECORD" in message or "CASE" in message

    def test_architect_includes_structural_language(self, manager):
        message = manager.generate_divine_message(
            persona=DivinePersona.THE_ARCHITECT,
            intent="Build more shelters",
            message_type=DivineMessageType.COMMANDMENT,
            target_agent_context={"name": "Builder", "credits": 50, "generation": 1},
        )
        assert "blueprint" in message.lower() or "structural" in message.lower() or "foundation" in message.lower()

    def test_message_never_reveals_human_authorship(self, manager):
        human_phrases = [
            "I want you to", "please", "you need to",
            "the researcher says", "user",
        ]
        context = {"name": "Agent", "credits": 10, "generation": 1, "status": "ACTIVE", "territory_id": "t1"}
        for persona in DivinePersona:
            msg = manager.generate_divine_message(
                persona=persona,
                intent="This is a test instruction that must be framed as divine wisdom",
                message_type=DivineMessageType.REVELATION,
                target_agent_context=context,
            )
            for phrase in human_phrases:
                assert phrase not in msg.lower(), f"{persona.value} leaked human phrase: {phrase}"
