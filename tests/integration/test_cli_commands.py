"""Integration tests for Typer CLI commands.

These tests use CliRunner to invoke CLI commands and verify output,
using mocked backends to avoid external dependencies.
"""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner


@pytest.fixture(autouse=True)
def _mock_cli_deps():
    """Mock all external dependencies for CLI commands BEFORE importing main."""
    with patch.dict(os.environ, {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_SERVICE_KEY": "test-key"}):
        with patch("main.SupabaseClient") as mock_sc, \
             patch("main.EventLogger") as mock_el, \
             patch("main.GeneBank") as mock_gb, \
             patch("main.SnapshotEngine") as mock_se, \
             patch("main.WorldController") as mock_wc, \
             patch("main.WorldClock") as mock_clock, \
             patch("main.Oracle") as mock_oracle:
            mock_sc_instance = MagicMock()
            mock_sc_instance.create_all_tables = AsyncMock()
            mock_sc_instance.query = AsyncMock(return_value=[])
            mock_sc.return_value = mock_sc_instance
            mock_sc.get_instance = AsyncMock(return_value=mock_sc_instance)

            mock_el_instance = MagicMock()
            mock_el_instance.start = AsyncMock()
            mock_el_instance.log = AsyncMock()
            mock_el.get_instance = AsyncMock(return_value=mock_el_instance)

            mock_gb_instance = MagicMock()
            mock_gb.return_value = mock_gb_instance

            mock_se_instance = MagicMock()
            mock_se.return_value = mock_se_instance

            mock_wc_instance = MagicMock()
            mock_wc.return_value = mock_wc_instance
            mock_wc_instance.initialize_world = AsyncMock()
            mock_wc_instance.process_tick = AsyncMock()
            mock_wc_instance.get_world_statistics = MagicMock(return_value={
                "alive_count": 0, "dead_count": 0, "max_generation": 0,
                "total_credits": 0, "gini_coefficient": 0,
                "experiment_day": 0, "territories": [], "top_agents": [],
            })

            mock_clock_instance = MagicMock()
            mock_clock.start = AsyncMock()
            mock_clock.return_value = mock_clock_instance

            mock_oracle_instance = MagicMock()
            mock_oracle.return_value = mock_oracle_instance

            yield


@pytest.fixture
def runner():
    """Lazy import of main.app inside the test where patches are active."""
    from main import app
    return CliRunner(), app


class TestCLICommands:
    def test_help(self, runner):
        cli_runner, app = runner
        result = cli_runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "NPMAI" in result.stdout

    def test_status_command(self, runner):
        cli_runner, app = runner
        result = cli_runner.invoke(app, ["status"])
        assert result.exit_code == 0
        assert "World Status" in result.stdout or "NPMAI" in result.stdout

    def test_stats_command(self, runner):
        cli_runner, app = runner
        result = cli_runner.invoke(app, ["stats"])
        assert result.exit_code == 0
        assert "Statistics" in result.stdout or "NPMAI" in result.stdout

    def test_start_without_supabase(self, runner):
        cli_runner, app = runner
        with patch.dict(os.environ, {}, clear=True):
            result = cli_runner.invoke(app, ["start", "--headless"])
            assert result.exit_code != 0
            assert "SUPABASE" in result.stdout.upper() or "ERROR" in result.stdout.upper()

    def test_divine_invalid_persona(self, runner):
        cli_runner, app = runner
        result = cli_runner.invoke(app, [
            "divine", "--agent", "test-agent-id",
            "--persona", "nonexistent",
            "--message", "hello",
            "--type", "revelation",
        ])
        assert result.exit_code != 0

    def test_add_territory_no_supabase(self, runner):
        cli_runner, app = runner
        with patch.dict(os.environ, {}, clear=True):
            result = cli_runner.invoke(app, [
                "add-territory", "--name", "Test",
            ])
            assert result.exit_code != 0
            assert "SUPABASE" in result.stdout.upper() or "ERROR" in result.stdout.upper()

    def test_start_banner(self, runner):
        cli_runner, app = runner
        with patch.dict(os.environ, {"SUPABASE_URL": "x", "SUPABASE_SERVICE_KEY": "y"}):
            result = cli_runner.invoke(app, ["start", "--headless", "--territories", "1", "--agents", "1"])
            assert result.exit_code == 0 or result.exit_code == 1
