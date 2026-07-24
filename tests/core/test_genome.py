"""Tests for core/genome.py — the heritable substrate of AgentCell."""

import pytest

from core.genome import (
    PromptDNA, CapabilityChromosome, ParameterGenes,
    Genome, GenomeFactory,
)
from config.constants import (
    ReproductionTrigger, TOOL_CLASSES, MUTATION_RATES,
    WORLD_CONSTANTS,
)


# Number of tool bits = len(TOOL_CLASSES)
NUM_BITS = len(TOOL_CLASSES)


class TestPromptDNA:
    def test_create_prompt_dna(self):
        dna = PromptDNA(
            exons=["be cooperative", "be cautious"],
            introns=["latent memory fragment"],
        )
        assert "be cooperative" in dna.exons
        assert len(dna.introns) == 1
        assert dna.mutation_history == []

    def test_compiled_prompt(self):
        dna = PromptDNA(exons=["be cooperative", "be cautious"])
        prompt = dna.compiled_prompt()
        assert "be cooperative" in prompt
        assert "be cautious" in prompt

    def test_record_mutation(self):
        dna = PromptDNA(exons=["original trait"])
        dna.record_mutation("change", "new trait emerged", 1)
        assert len(dna.mutation_history) == 1
        assert dna.mutation_history[0]["change_type"] == "change"

    def test_express_intron(self):
        dna = PromptDNA(exons=["old"], introns=["new insight"])
        result = dna.express_intron("new insight", 1)
        assert result is True
        assert "new insight" in dna.exons
        assert "new insight" not in dna.introns

    def test_silence_exon(self):
        dna = PromptDNA(exons=["to be silenced", "keep me"])
        result = dna.silence_exon("to be silenced", 1)
        assert result is True
        assert "to be silenced" not in dna.exons
        assert "to be silenced" in dna.introns

    def test_to_dict_round_trip(self):
        dna = PromptDNA(exons=["a", "b"], introns=["c"])
        d = dna.to_dict()
        restored = PromptDNA.from_dict(d)
        assert restored.exons == ["a", "b"]
        assert restored.introns == ["c"]

    def test_from_dict_empty(self):
        restored = PromptDNA.from_dict({})
        assert restored.exons == []
        assert restored.introns == []


class TestCapabilityChromosome:
    def test_create_chromosome(self):
        chrom = CapabilityChromosome(bits="1" * NUM_BITS)
        assert chrom.bits == "1" * NUM_BITS
        assert chrom.count_active() == NUM_BITS

    def test_get_active_tools(self):
        bits = "1" * 50 + "0" * (NUM_BITS - 50)
        chrom = CapabilityChromosome(bits=bits)
        tools = chrom.get_active_tools()
        assert len(tools) == 50
        assert tools[0] == TOOL_CLASSES[0]
        assert tools[-1] == TOOL_CLASSES[49]

    def test_zero_active_tools(self):
        chrom = CapabilityChromosome(bits="0" * NUM_BITS)
        assert chrom.count_active() == 0

    def test_is_viable(self):
        chrom = CapabilityChromosome(bits="1" * NUM_BITS)
        assert chrom.is_viable() is True

    def test_is_not_viable(self):
        chrom = CapabilityChromosome(bits="0" * NUM_BITS)
        assert chrom.is_viable() is False

    def test_set_tool_bit(self):
        chrom = CapabilityChromosome(bits="0" * NUM_BITS)
        chrom.set_tool_bit(TOOL_CLASSES[0], True)
        assert chrom.get_tool_bit(TOOL_CLASSES[0]) is True

    def test_to_dict_round_trip(self):
        chrom = CapabilityChromosome(bits="1010" + "0" * (NUM_BITS - 4))
        d = chrom.to_dict()
        restored = CapabilityChromosome.from_dict(d)
        assert restored.bits == chrom.bits

    def test_from_dict_invalid_length_raises(self):
        d = {"bits": "1" * 50}
        with pytest.raises(ValueError):
            CapabilityChromosome.from_dict(d)

    def test_active_indices(self):
        chrom = CapabilityChromosome(bits="1" + "0" * (NUM_BITS - 1))
        assert chrom.active_indices() == [0]


class TestParameterGenes:
    def test_create_parameter_genes(self):
        pg = ParameterGenes(
            temperature=0.7,
            retry_limit=3,
            risk_tolerance=0.3,
            cooperation_bias=0.7,
        )
        assert pg.temperature == 0.7
        assert pg.retry_limit == 3
        assert pg.risk_tolerance == 0.3
        assert pg.cooperation_bias == 0.7

    def test_default_values(self):
        pg = ParameterGenes()
        assert pg.temperature == 0.7
        assert pg.retry_limit == 8
        assert pg.risk_tolerance == 0.5
        assert pg.creativity_score == 0.5
        assert pg.memory_importance_threshold == 0.3

    def test_clamping(self):
        pg = ParameterGenes(temperature=2.0, retry_limit=100, risk_tolerance=-0.5)
        assert pg.temperature <= 1.0
        assert pg.temperature >= 0.1
        assert pg.retry_limit <= 15
        assert pg.retry_limit >= 3
        assert pg.risk_tolerance >= 0.0

    def test_to_dict_round_trip(self):
        pg = ParameterGenes(temperature=0.9, retry_limit=12)
        d = pg.to_dict()
        restored = ParameterGenes.from_dict(d)
        assert restored.temperature == 0.9
        assert restored.retry_limit == 12

    def test_from_dict_partial(self):
        restored = ParameterGenes.from_dict({"temperature": 0.5})
        assert restored.temperature == 0.5
        # Other fields should have defaults
        assert restored.retry_limit == 8


class TestGenome:
    def test_create_genome(self):
        genome = Genome(
            prompt_dna=PromptDNA(exons=["be cooperative"]),
            capability_chromosome=CapabilityChromosome(bits="1" * NUM_BITS),
            parameter_genes=ParameterGenes(temperature=0.7),
        )
        assert genome.prompt_dna.compiled_prompt() is not None
        assert genome.capability_chromosome.count_active() == NUM_BITS
        assert genome.specialization is not None

    def test_infer_specialization(self):
        # All bits in first decile -> "developer" specialization
        bits = "1" * 10 + "0" * (NUM_BITS - 10)
        genome = Genome(
            prompt_dna=PromptDNA(),
            capability_chromosome=CapabilityChromosome(bits=bits),
            parameter_genes=ParameterGenes(),
        )
        spec = genome.infer_specialization()
        assert isinstance(spec, str)

    def test_to_dict_round_trip(self):
        genome = Genome(
            prompt_dna=PromptDNA(exons=["trait"]),
            capability_chromosome=CapabilityChromosome(bits="1" * NUM_BITS),
            parameter_genes=ParameterGenes(temperature=0.7),
        )
        d = genome.to_dict()
        restored = Genome.from_dict(d)
        assert restored.capability_chromosome.count_active() == NUM_BITS
        assert restored.parameter_genes.temperature == 0.7

    def test_generation_default(self):
        genome = Genome(
            prompt_dna=PromptDNA(),
            capability_chromosome=CapabilityChromosome(),
            parameter_genes=ParameterGenes(),
        )
        assert genome.generation == 0


class TestGenomeFactory:
    def test_create_genesis_genome(self):
        genome = GenomeFactory.create_genesis_genome()
        assert isinstance(genome, Genome)
        assert genome.capability_chromosome.count_active() >= WORLD_CONSTANTS["starting_capability_bits"]

    def test_genesis_genome_has_valid_specialization(self):
        genome = GenomeFactory.create_genesis_genome()
        assert genome.specialization is not None

    def test_create_child_genome(self):
        parent = GenomeFactory.create_genesis_genome()
        child = GenomeFactory.create_child_genome(
            parent, trigger=ReproductionTrigger.SUCCESS,
        )
        assert isinstance(child, Genome)
        assert child.capability_chromosome.count_active() >= MUTATION_RATES["min_tools_after_mutation"]

    def test_create_child_genome_same_lineage(self):
        parent = GenomeFactory.create_genesis_genome()
        child = GenomeFactory.create_child_genome(
            parent, trigger=ReproductionTrigger.SUCCESS,
        )
        assert child.prompt_dna is not parent.prompt_dna

    def test_create_child_genome_with_partner(self):
        parent = GenomeFactory.create_genesis_genome()
        partner = GenomeFactory.create_genesis_genome()
        child = GenomeFactory.create_child_genome(
            parent, trigger=ReproductionTrigger.SUCCESS, partner=partner,
        )
        assert child.generation == 1
