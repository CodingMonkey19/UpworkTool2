"""Tests for load_config.py — configuration loading."""

import json
import sys
import os
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import pytest
from load_config import (
    load_search_profiles,
    load_freelancer_profile,
    get_env,
    get_server_config,
    get_pipeline_config,
)


class TestGetEnv:
    def test_returns_value_from_env(self):
        with patch.dict(os.environ, {"TEST_KEY_99": "hello"}):
            assert get_env("TEST_KEY_99") == "hello"

    def test_returns_default_when_missing(self):
        assert get_env("NONEXISTENT_KEY_XYZ", default="fallback") == "fallback"

    def test_returns_none_when_missing_no_default(self):
        assert get_env("NONEXISTENT_KEY_XYZ") is None

    def test_required_raises_when_missing(self):
        with pytest.raises(EnvironmentError, match="Required environment variable"):
            get_env("NONEXISTENT_KEY_XYZ", required=True)

    def test_required_does_not_raise_when_present(self):
        with patch.dict(os.environ, {"TEST_REQUIRED": "val"}):
            assert get_env("TEST_REQUIRED", required=True) == "val"


class TestGetServerConfig:
    def test_defaults(self):
        cfg = get_server_config()
        assert cfg["host"] == "127.0.0.1"
        assert cfg["port"] == 8484

    def test_custom_port(self):
        with patch.dict(os.environ, {"SERVER_PORT": "9090"}):
            cfg = get_server_config()
            assert cfg["port"] == 9090

    def test_custom_host(self):
        with patch.dict(os.environ, {"SERVER_HOST": "0.0.0.0"}):
            cfg = get_server_config()
            assert cfg["host"] == "0.0.0.0"


class TestGetPipelineConfig:
    def test_defaults(self):
        cfg = get_pipeline_config()
        assert cfg["max_ai_analyses_per_cycle"] == 3
        assert cfg["relevance_score_threshold"] == pytest.approx(0.6)

    def test_custom_threshold(self):
        with patch.dict(os.environ, {"RELEVANCE_SCORE_THRESHOLD": "0.8"}):
            cfg = get_pipeline_config()
            assert cfg["relevance_score_threshold"] == pytest.approx(0.8)


class TestLoadSearchProfiles:
    def test_missing_file_raises(self, tmp_path):
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            with pytest.raises(FileNotFoundError):
                load_search_profiles()

    def test_loads_enabled_profiles(self, tmp_path):
        profiles = [
            {"id": "p1", "name": "Active", "enabled": True, "keywords": {"include": ["python"]}},
            {"id": "p2", "name": "Disabled", "enabled": False, "keywords": {"include": ["java"]}},
        ]
        (tmp_path / "search_profiles.json").write_text(json.dumps(profiles))
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            result = load_search_profiles()
        assert len(result) == 1
        assert result[0]["id"] == "p1"

    def test_enabled_defaults_to_true(self, tmp_path):
        profiles = [{"id": "p1", "name": "No enabled key"}]
        (tmp_path / "search_profiles.json").write_text(json.dumps(profiles))
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            result = load_search_profiles()
        assert len(result) == 1

    def test_malformed_json_raises(self, tmp_path):
        (tmp_path / "search_profiles.json").write_text("{bad json")
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            with pytest.raises(json.JSONDecodeError):
                load_search_profiles()


class TestLoadFreelancerProfile:
    def test_missing_file_raises(self, tmp_path):
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            with pytest.raises(FileNotFoundError):
                load_freelancer_profile()

    def test_loads_valid_profile(self, tmp_path):
        profile = {"name": "Dev", "skills": ["Python"]}
        (tmp_path / "freelancer_profile.json").write_text(json.dumps(profile))
        import load_config
        with patch.object(load_config, "TMP_DIR", tmp_path):
            result = load_freelancer_profile()
        assert result["name"] == "Dev"
