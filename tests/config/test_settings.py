import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from config.settings import (
    ExperimentSettings, load_settings, save_settings,
    get_settings, start_hot_reload, stop_hot_reload,
    DEFAULT_SETTINGS_PATH,
)


class TestExperimentSettings:
    def test_default_values(self):
        s = ExperimentSettings()
        assert s.tick_duration_seconds > 0
        assert s.starting_credits == 20.0
        assert s.max_ticks == 0
        assert s.event_batch_size == 100

    def test_to_dict_round_trip(self):
        s1 = ExperimentSettings(tick_duration_seconds=5.0, starting_credits=50.0)
        d = s1.to_dict()
        s2 = ExperimentSettings.from_dict(d)
        assert s2.tick_duration_seconds == 5.0
        assert s2.starting_credits == 50.0
        assert s2.max_ticks == 0

    def test_from_dict_drops_unknown_keys(self, caplog):
        s = ExperimentSettings.from_dict({"tick_duration_seconds": 3.0, "unknown_key": "val"})
        assert s.tick_duration_seconds == 3.0
        assert not hasattr(s, "unknown_key")

    def test_from_dict_empty_dict_returns_defaults(self):
        s = ExperimentSettings.from_dict({})
        assert isinstance(s, ExperimentSettings)
        assert s.tick_duration_seconds > 0


class TestLoadSettings:
    def test_load_from_nonexistent_file_creates_default(self, temp_dir):
        path = temp_dir / "settings.json"
        s = load_settings(path)
        assert isinstance(s, ExperimentSettings)
        assert path.exists()

    def test_load_from_valid_file(self, temp_dir):
        path = temp_dir / "settings.json"
        data = {"tick_duration_seconds": 3.0, "starting_credits": 99.0}
        path.write_text(json.dumps(data), encoding="utf-8")
        s = load_settings(path)
        assert s.tick_duration_seconds == 3.0
        assert s.starting_credits == 99.0

    def test_load_from_malformed_json_falls_back(self, temp_dir, caplog):
        path = temp_dir / "settings.json"
        path.write_text("not valid json", encoding="utf-8")
        s = load_settings(path)
        assert isinstance(s, ExperimentSettings)

    def test_load_from_empty_object_uses_defaults(self, temp_dir):
        path = temp_dir / "settings.json"
        path.write_text("{}", encoding="utf-8")
        s = load_settings(path)
        assert s.tick_duration_seconds > 0


class TestSaveSettings:
    def test_save_and_reload(self, temp_dir):
        path = temp_dir / "settings.json"
        original = ExperimentSettings(tick_duration_seconds=7.5)
        save_settings(original, path)
        assert path.exists()
        loaded = load_settings(path)
        assert loaded.tick_duration_seconds == 7.5

    def test_save_creates_parent_dir(self, temp_dir):
        path = temp_dir / "sub" / "nested" / "settings.json"
        save_settings(ExperimentSettings(), path)
        assert path.exists()

    def test_atomic_write_pattern(self, temp_dir):
        path = temp_dir / "settings.json"
        save_settings(ExperimentSettings(), path)
        tmp_files = list(temp_dir.glob("*.tmp"))
        assert len(tmp_files) == 0


class TestSettingsSingleton:
    def test_get_settings_returns_instance(self):
        s = get_settings()
        assert isinstance(s, ExperimentSettings)

    @pytest.mark.asyncio
    async def test_hot_reload_lifecycle(self):
        start_hot_reload(poll_seconds=0.5)
        assert get_settings() is not None
        stop_hot_reload()

    def test_stop_without_start_does_not_crash(self):
        stop_hot_reload()
