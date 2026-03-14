"""Tests for build_ai_prompt.py — prompt construction."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

from build_ai_prompt import build_prompt, _format_budget, _format_client


class TestFormatBudget:
    def test_fixed_with_amount(self):
        result = _format_budget({"type": "FIXED", "amount": 2500})
        assert "$2,500" in result

    def test_fixed_no_amount(self):
        result = _format_budget({"type": "FIXED"})
        assert "not specified" in result.lower()

    def test_hourly_range(self):
        result = _format_budget({"type": "HOURLY", "minHourly": 30, "maxHourly": 60})
        assert "$30" in result and "$60" in result

    def test_empty_budget(self):
        assert _format_budget(None) == "Not specified"
        assert _format_budget({}) == "Not specified"


class TestFormatClient:
    def test_full_client(self):
        client = {
            "totalSpent": 50000,
            "totalFeedback": 4.9,
            "totalReviews": 30,
            "totalHires": 25,
            "paymentVerified": True,
            "location": {"city": "NYC", "country": "US"},
        }
        result = _format_client(client)
        assert "$50,000" in result
        assert "4.9" in result
        assert "yes" in result.lower()
        assert "NYC" in result

    def test_empty_client(self):
        result = _format_client({})
        assert "No client" in result

    def test_none_client(self):
        result = _format_client(None)
        assert "No client" in result


class TestBuildPrompt:
    def _make_job(self):
        return {
            "title": "Python Flask API Developer",
            "description": "Build a REST API using Python and Flask.",
            "budget": {"type": "FIXED", "amount": 5000},
            "skills": ["Python", "Flask"],
            "proposalCount": 5,
            "experienceLevel": "Intermediate",
            "client": {"totalSpent": 10000, "paymentVerified": True},
        }

    def _make_profile(self):
        return {
            "name": "Test Dev",
            "niche_statement": "Backend Python specialist",
            "skills": ["Python", "Flask", "PostgreSQL"],
            "proof_points": ["Built 50+ APIs"],
            "tone": "professional",
            "avoid_phrases": ["guru", "ninja"],
            "include_elements": ["portfolio link"],
        }

    def test_returns_tuple(self):
        system, user = build_prompt(self._make_job(), self._make_profile())
        assert isinstance(system, str)
        assert isinstance(user, str)

    def test_system_prompt_has_schema(self):
        system, _ = build_prompt(self._make_job(), self._make_profile())
        assert "opportunity_summary" in system
        assert "proposal_draft" in system

    def test_user_prompt_has_job_details(self):
        _, user = build_prompt(self._make_job(), self._make_profile())
        assert "Python Flask API Developer" in user
        assert "Build a REST API" in user

    def test_user_prompt_has_freelancer_profile(self):
        _, user = build_prompt(self._make_job(), self._make_profile())
        assert "Test Dev" in user
        assert "Backend Python specialist" in user
        assert "guru" in user  # avoid_phrases listed

    def test_empty_freelancer_profile(self):
        _, user = build_prompt(self._make_job(), {})
        assert "Not provided" in user

    def test_system_prompt_has_few_shot_examples(self):
        system, _ = build_prompt(self._make_job(), self._make_profile())
        assert "PostgreSQL data" in system  # from example 1
        assert "report generation" in system  # from example 2

    def test_missing_job_fields_handled(self):
        job = {"title": "Minimal Job"}
        _, user = build_prompt(job, {})
        assert "Minimal Job" in user
        assert "Unknown" in user or "Not specified" in user
