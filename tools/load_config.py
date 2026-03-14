"""Configuration loader for the WAT pipeline.

Reads search profiles, freelancer profile, and environment variables.
Single point of config access for all other tools.
"""

import json
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
TMP_DIR = PROJECT_ROOT / ".tmp"

load_dotenv(PROJECT_ROOT / ".env")


def load_search_profiles():
    """Load target niche search profile configurations."""
    path = TMP_DIR / "search_profiles.json"
    if not path.exists():
        raise FileNotFoundError(f"Search profiles not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        profiles = json.load(f)
    return [p for p in profiles if p.get("enabled", True)]


def load_freelancer_profile():
    """Load the freelancer's profile for AI prompt injection."""
    path = TMP_DIR / "freelancer_profile.json"
    if not path.exists():
        raise FileNotFoundError(f"Freelancer profile not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_env(key, default=None, required=False):
    """Get an environment variable with optional enforcement."""
    value = os.getenv(key, default)
    if required and not value:
        raise EnvironmentError(f"Required environment variable not set: {key}")
    return value


def get_server_config():
    """Get local server configuration."""
    return {
        "host": get_env("SERVER_HOST", "127.0.0.1"),
        "port": int(get_env("SERVER_PORT", "8484")),
    }


def get_pipeline_config():
    """Get pipeline behavior configuration."""
    return {
        "max_ai_analyses_per_cycle": int(get_env("MAX_AI_ANALYSES_PER_CYCLE", "3")),
        "relevance_score_threshold": float(get_env("RELEVANCE_SCORE_THRESHOLD", "0.6")),
    }
