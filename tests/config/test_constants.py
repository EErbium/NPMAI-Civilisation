import pytest
from config.constants import (
    AgentStatus, ReproductionTrigger, BorderPolicy, MutationType,
    DivinePersona, DivineMessageType, DeathMode,
    TOOL_CLASSES, TOOL_INDEX, CREDIT_COSTS, MUTATION_RATES,
    MEMORY_LIMITS, WORLD_CONSTANTS,
)


class TestEnums:
    def test_agent_status_values(self):
        assert AgentStatus.ACTIVE.value == "ACTIVE"
        assert AgentStatus.ELDER.value == "ELDER"
        assert AgentStatus.MIGRATING.value == "MIGRATING"
        assert AgentStatus.DEAD.value == "DEAD"

    def test_reproduction_trigger_values(self):
        assert ReproductionTrigger.ERROR.value == "ERROR"
        assert ReproductionTrigger.SUCCESS.value == "SUCCESS"
        assert ReproductionTrigger.AGE.value == "AGE"

    def test_border_policy_values(self):
        assert BorderPolicy.OPEN.value == "OPEN"
        assert BorderPolicy.RESTRICTED.value == "RESTRICTED"
        assert BorderPolicy.CLOSED.value == "CLOSED"

    def test_mutation_type_values(self):
        assert MutationType.PROMPT.value == "PROMPT"
        assert MutationType.CAPABILITY.value == "CAPABILITY"
        assert MutationType.PARAMETER.value == "PARAMETER"

    def test_divine_persona_values(self):
        assert DivinePersona.THE_ARCHITECT.value == "THE_ARCHITECT"
        assert DivinePersona.THE_GARDENER.value == "THE_GARDENER"
        assert DivinePersona.THE_JUDGE.value == "THE_JUDGE"
        assert DivinePersona.THE_TRICKSTER.value == "THE_TRICKSTER"
        assert DivinePersona.THE_SILENT_ONE.value == "THE_SILENT_ONE"

    def test_divine_message_type_values(self):
        assert DivineMessageType.REVELATION.value == "REVELATION"
        assert DivineMessageType.COMMANDMENT.value == "COMMANDMENT"
        assert DivineMessageType.PROPHECY.value == "PROPHECY"
        assert DivineMessageType.BLESSING.value == "BLESSING"
        assert DivineMessageType.TRIAL.value == "TRIAL"

    def test_death_mode_values(self):
        assert DeathMode.STARVATION.value == "STARVATION"
        assert DeathMode.SENESCENCE.value == "SENESCENCE"
        assert DeathMode.EXECUTION.value == "EXECUTION"


class TestToolClasses:
    def test_tool_classes_has_exactly_100_entries(self):
        assert len(TOOL_CLASSES) == 100

    def test_tool_classes_are_unique(self):
        assert len(TOOL_CLASSES) == len(set(TOOL_CLASSES))

    def test_tool_index_is_inverse(self):
        assert TOOL_INDEX["GitTool"] == 0
        assert TOOL_INDEX["PenTestTool"] == 99

    def test_tool_index_coverage(self):
        for i, name in enumerate(TOOL_CLASSES):
            assert TOOL_INDEX[name] == i

    def test_tool_class_categories_present(self):
        categories = [
            "GitTool", "StripeTool", "AWSS3Tool", "TwilioTool",
            "FigmaTool", "ExcelTool", "EmbeddingTool", "WebScraperTool",
            "NotionTool", "EncryptionTool",
        ]
        for cat in categories:
            assert cat in TOOL_INDEX, f"Missing expected tool: {cat}"


class TestCreditCosts:
    def test_existence_tax_is_positive(self):
        assert CREDIT_COSTS["existence_tax"] > 0

    def test_reproduction_charge_is_positive(self):
        assert CREDIT_COSTS["reproduce_per_child"] > 0

    def test_task_reward_is_positive(self):
        assert CREDIT_COSTS.get("task_completed_base", 0) > 0

    def test_all_required_keys_present(self):
        required = [
            "existence_tax", "memory_storage_per_mb", "tool_upkeep_per_tool",
            "reproduce_per_child", "migrate_base", "migrate_per_mb_memory",
            "message_send", "teach", "knowledge_transfer",
            "task_completed_base", "task_completed_bonus_per_difficulty",
            "teaching_reward", "election_win", "helping_other_agent",
        ]
        for key in required:
            assert key in CREDIT_COSTS, f"Missing credit cost: {key}"


class TestMutationRates:
    def test_default_rates_in_range(self):
        assert 0.01 <= MUTATION_RATES["PROMPT_default"] <= 0.05
        assert 0.05 <= MUTATION_RATES["CAPABILITY_default"] <= 0.10
        assert 0.10 <= MUTATION_RATES["PARAMETER_default"] <= 0.20

    def test_crisis_rates_higher_than_default(self):
        assert MUTATION_RATES["PROMPT_crisis"] > MUTATION_RATES["PROMPT_default"]
        assert MUTATION_RATES["CAPABILITY_crisis"] > MUTATION_RATES["CAPABILITY_default"]
        assert MUTATION_RATES["PARAMETER_crisis"] > MUTATION_RATES["PARAMETER_default"]

    def test_min_tools_after_mutation_is_positive(self):
        assert MUTATION_RATES["min_tools_after_mutation"] >= 1


class TestMemoryLimits:
    def test_episodic_max_mb_positive(self):
        assert MEMORY_LIMITS["episodic_max_mb"] > 0

    def test_inheritance_top_pct_is_percentage(self):
        assert 0 < MEMORY_LIMITS["episodic_inheritance_top_pct"] <= 1.0

    def test_max_faiss_vectors_positive(self):
        assert MEMORY_LIMITS["max_faiss_vectors_per_agent"] > 0

    def test_compression_ratio_on_migration_is_between_0_and_1(self):
        assert 0 < MEMORY_LIMITS["compression_ratio_on_migration"] < 1


class TestWorldConstants:
    def test_tick_duration_positive(self):
        assert WORLD_CONSTANTS["tick_duration_seconds"] > 0

    def test_grace_period_positive(self):
        assert WORLD_CONSTANTS["grace_period_hours"] > 0

    def test_elder_age_less_than_max_age(self):
        assert WORLD_CONSTANTS["elder_age_ticks"] < WORLD_CONSTANTS["max_age_ticks"]

    def test_snapshot_intervals_positive(self):
        assert WORLD_CONSTANTS["snapshot_agent_interval_ticks"] > 0
        assert WORLD_CONSTANTS["snapshot_territory_interval_ticks"] > 0
        assert WORLD_CONSTANTS["snapshot_world_interval_ticks"] > 0

    def test_election_params_valid(self):
        assert 0 < WORLD_CONSTANTS["election_quorum_pct"] <= 1.0
        assert 0 < WORLD_CONSTANTS["election_pass_pct"] <= 1.0
        assert WORLD_CONSTANTS["election_quorum_pct"] < WORLD_CONSTANTS["election_pass_pct"]

    def test_starting_credits_positive(self):
        assert WORLD_CONSTANTS["starting_credits"] > 0

    def test_reproduction_child_ranges(self):
        assert WORLD_CONSTANTS["min_children_error_trigger"] <= WORLD_CONSTANTS["max_children_error_trigger"]
        assert WORLD_CONSTANTS["min_children_success_trigger"] <= WORLD_CONSTANTS["max_children_success_trigger"]
