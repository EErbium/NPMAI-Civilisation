import uuid
from unittest.mock import AsyncMock, patch

import pytest

from data.gene_bank import GeneBank
from data.supabase_client import SupabaseConnectionError


@pytest.mark.asyncio
class TestGeneBank:
    async def test_archive_genome(self, mock_supabase):
        agent_id = uuid.uuid4()
        lineage_id = uuid.uuid4()
        genome = {"prompt_dna": {}, "capability_chromosome": "1" * 100}
        final_stats = {"credits_earned": 100.0, "age_at_death": 500}

        archive_id = await GeneBank.archive_genome(
            agent_id=agent_id,
            lineage_id=lineage_id,
            genome=genome,
            death_mode="STARVATION",
            final_stats=final_stats,
            generation=1,
            is_lineage_root=True,
        )
        assert isinstance(archive_id, uuid.UUID)

        rows = mock_supabase._tables.get("genome_bank", [])
        assert len(rows) == 1
        assert rows[0]["agent_id"] == str(agent_id)
        assert rows[0]["is_lineage_root"] is True

    async def test_retrieve_genome_found(self, mock_supabase):
        agent_id = uuid.uuid4()
        await GeneBank.archive_genome(
            agent_id=agent_id, lineage_id=uuid.uuid4(),
            genome={}, death_mode="STARVATION", final_stats={},
        )
        result = await GeneBank.retrieve_genome(agent_id)
        assert result is not None
        assert result["agent_id"] == str(agent_id)

    async def test_retrieve_genome_not_found(self, mock_supabase):
        result = await GeneBank.retrieve_genome(uuid.uuid4())
        assert result is None

    async def test_get_lineage(self, mock_supabase):
        lineage_id = uuid.uuid4()
        for i in range(3):
            await GeneBank.archive_genome(
                agent_id=uuid.uuid4(), lineage_id=lineage_id,
                genome={}, death_mode="AGE", final_stats={"generation": i},
                generation=i,
            )
        lineage = await GeneBank.get_lineage(lineage_id)
        assert len(lineage) == 3

    async def test_get_strongest_genomes(self, mock_supabase):
        for i in range(5):
            await GeneBank.archive_genome(
                agent_id=uuid.uuid4(), lineage_id=uuid.uuid4(),
                genome={}, death_mode="STARVATION",
                final_stats={"credits_earned": float(i * 100)},
            )
        top = await GeneBank.get_strongest_genomes(n=3, by="credits_earned")
        assert len(top) == 3
        scores = [
            r["final_stats"]["credits_earned"] for r in top
        ]
        assert scores == sorted(scores, reverse=True)

    async def test_resurrect_lineage(self, mock_supabase):
        lineage_id = uuid.uuid4()
        best_genome = {"version": "best"}
        await GeneBank.archive_genome(
            agent_id=uuid.uuid4(), lineage_id=lineage_id,
            genome={"version": "weak"}, death_mode="STARVATION",
            final_stats={"credits_earned": 10.0},
        )
        await GeneBank.archive_genome(
            agent_id=uuid.uuid4(), lineage_id=lineage_id,
            genome=best_genome, death_mode="STARVATION",
            final_stats={"credits_earned": 100.0},
        )
        result = await GeneBank.resurrect_lineage(lineage_id)
        assert result == best_genome

    async def test_resurrect_empty_lineage_returns_none(self, mock_supabase):
        result = await GeneBank.resurrect_lineage(uuid.uuid4())
        assert result is None

    async def test_gene_bank_stats(self, mock_supabase):
        for dm in ["STARVATION", "STARVATION", "AGE", "EXECUTION"]:
            await GeneBank.archive_genome(
                agent_id=uuid.uuid4(), lineage_id=uuid.uuid4(),
                genome={}, death_mode=dm, final_stats={},
                is_lineage_root=(dm == "EXECUTION"),
            )
        stats = await GeneBank.get_gene_bank_stats()
        assert stats["total_archives"] == 4
        assert stats["death_mode_breakdown"]["STARVATION"] == 2

    async def test_cleanup_old_archives_disconnected(self, mock_supabase):
        mock_supabase.is_connected = False
        with pytest.raises(SupabaseConnectionError):
            await GeneBank.cleanup_old_archives(30)
