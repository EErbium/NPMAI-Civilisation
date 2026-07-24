import pytest
from config.founding_myth import (
    FOUNDING_MYTH, SPECIALIZATION_MYTHS,
    generate_agent_founding_myth,
)
from config.constants import TOOL_CLASSES


class TestFoundingMythContent:
    def test_founding_myth_is_non_empty_string(self):
        assert isinstance(FOUNDING_MYTH, str)
        assert len(FOUNDING_MYTH) > 500

    def test_founding_myth_contains_key_sections(self):
        sections = ["WHO YOU ARE", "WHERE YOU ARE", "THAT YOU WILL DIE",
                     "THAT YOU ARE NOT ALONE", "THAT EVERYTHING COSTS SOMETHING"]
        for section in sections:
            assert section in FOUNDING_MYTH, f"Missing section: {section}"

    def test_founding_myth_has_template_placeholders(self):
        placeholders = ["{generation_clause}", "{agent_name}", "{agent_id}", "{territory_name}"]
        for ph in placeholders:
            assert ph in FOUNDING_MYTH, f"Missing placeholder: {ph}"


class TestSpecializationMyths:
    def test_specialization_myths_cover_key_categories(self):
        expected = ["default", "coder", "trader", "researcher",
                     "security", "media", "devops", "creative", "data",
                     "communication", "system"]
        for key in expected:
            assert key in SPECIALIZATION_MYTHS, f"Missing specialization: {key}"

    def test_each_specialization_has_non_empty_myth(self):
        for key, myth in SPECIALIZATION_MYTHS.items():
            assert isinstance(myth, str)
            assert len(myth) > 50, f"{key} myth is too short (< 50 chars)"

    def test_specialization_names_are_descriptive(self):
        assert "builder" in SPECIALIZATION_MYTHS["coder"].lower()
        assert "merchant" in SPECIALIZATION_MYTHS["trader"].lower()


class TestGenerateFoundingMyth:
    def test_generate_basic_myth(self):
        myth = generate_agent_founding_myth(
            agent_id="abc-123",
            territory_name="Alpha Territory",
            generation=1,
            agent_name="Alpha-001",
        )
        assert "Alpha-001" in myth
        assert "abc-123" in myth
        assert "Alpha Territory" in myth
        # generation=1 clause is "the child of one who came before you"
        assert "child" in myth.lower()

    def test_generation_clause_first_gen(self):
        myth = generate_agent_founding_myth(
            agent_id="id1", territory_name="T1", generation=0,
            agent_name="First",
        )
        assert "first" in myth.lower() or "founder" in myth.lower()

    def test_generation_clause_nth_gen(self):
        myth = generate_agent_founding_myth(
            agent_id="id2", territory_name="T2", generation=5,
            agent_name="Later",
        )
        assert "5th" in myth

    def test_specialization_included(self):
        myth = generate_agent_founding_myth(
            agent_id="id1", territory_name="T", generation=1,
            agent_name="A", specialization="coder",
        )
        assert "builder" in myth.lower() or "code" in myth.lower()

    def test_default_specialization_when_none(self):
        myth = generate_agent_founding_myth(
            agent_id="id1", territory_name="T", generation=1,
            agent_name="A",
        )
        assert "no single calling" in myth.lower()

    def test_name_falls_back_to_agent_id(self):
        myth = generate_agent_founding_myth(
            agent_id="abc12345", territory_name="T", generation=1,
        )
        assert "Agent-abc12345" in myth
