"""Tests for filter_jobs.py — hard filter pass for the WAT pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import pytest
from filter_jobs import filter_jobs, _job_passes_profile


@pytest.fixture
def base_job():
    return {
        "id": "job_1",
        "title": "Senior Python Developer for API project",
        "description": "We need a Python developer with Flask experience.",
        "budget": {"type": "FIXED", "amount": 3000},
        "experienceLevel": "Expert",
        "proposalCount": 10,
        "skills": ["Python", "Flask"],
        "client": {
            "totalSpent": 20000,
            "totalFeedback": 4.8,
            "paymentVerified": True,
            "location": {"country": "United States", "city": "NYC"},
        },
    }


@pytest.fixture
def base_profile():
    return {
        "id": "p1",
        "name": "Python Backend",
        "enabled": True,
        "keywords": {"include": ["python", "flask"], "exclude": ["wordpress"]},
        "budget": {"min_fixed": 500, "max_fixed": 50000},
        "experience_levels": ["Expert", "Intermediate"],
        "location": {"whitelist": ["United States", "Canada"], "blacklist": []},
        "max_proposals": 50,
        "require_payment_verified": True,
    }


class TestBudgetFilter:
    def test_fixed_budget_below_floor_rejected(self, base_job, base_profile):
        base_job["budget"] = {"type": "FIXED", "amount": 100}
        base_profile["budget"]["min_fixed"] = 500
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "min_fixed" in reason

    def test_fixed_budget_above_max_rejected(self, base_job, base_profile):
        base_job["budget"] = {"type": "FIXED", "amount": 100000}
        base_profile["budget"]["max_fixed"] = 50000
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "max_fixed" in reason

    def test_fixed_budget_in_range_passes(self, base_job, base_profile):
        base_job["budget"] = {"type": "FIXED", "amount": 3000}
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True

    def test_hourly_below_min_rejected(self, base_job, base_profile):
        base_job["budget"] = {"type": "HOURLY", "minHourly": 10, "maxHourly": 20}
        base_profile["budget"] = {"min_hourly": 30}
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "min_hourly" in reason

    def test_no_budget_config_passes(self, base_job, base_profile):
        base_profile["budget"] = {}
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestKeywordFilter:
    def test_excluded_keyword_in_title_rejected(self, base_job, base_profile):
        base_job["title"] = "WordPress site redesign with Python"
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "excluded keyword" in reason.lower()

    def test_excluded_keyword_in_description_rejected(self, base_job, base_profile):
        base_job["description"] = "Must know WordPress and PHP"
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "excluded keyword" in reason.lower()

    def test_excluded_keyword_case_insensitive(self, base_job, base_profile):
        base_job["title"] = "WORDPRESS developer needed"
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is False

    def test_no_excluded_keywords_passes(self, base_job, base_profile):
        base_profile["keywords"]["exclude"] = []
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestExperienceLevelFilter:
    def test_wrong_level_rejected(self, base_job, base_profile):
        base_job["experienceLevel"] = "Entry"
        base_profile["experience_levels"] = ["Expert", "Intermediate"]
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "experience level" in reason.lower()

    def test_matching_level_passes(self, base_job, base_profile):
        base_job["experienceLevel"] = "Expert"
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True

    def test_empty_levels_accepts_all(self, base_job, base_profile):
        base_profile["experience_levels"] = []
        base_job["experienceLevel"] = "Entry"
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestProposalCountFilter:
    def test_over_max_proposals_rejected(self, base_job, base_profile):
        base_job["proposalCount"] = 60
        base_profile["max_proposals"] = 50
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "max_proposals" in reason

    def test_under_max_proposals_passes(self, base_job, base_profile):
        base_job["proposalCount"] = 10
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True

    def test_no_max_proposals_passes(self, base_job, base_profile):
        base_job["proposalCount"] = 999
        base_profile["max_proposals"] = None
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestLocationFilter:
    def test_not_in_whitelist_rejected(self, base_job, base_profile):
        base_job["client"]["location"]["country"] = "India"
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "whitelist" in reason.lower()

    def test_in_blacklist_rejected(self, base_job, base_profile):
        base_profile["location"] = {"whitelist": [], "blacklist": ["India"]}
        base_job["client"]["location"]["country"] = "India"
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "blacklist" in reason.lower()

    def test_in_whitelist_passes(self, base_job, base_profile):
        base_job["client"]["location"]["country"] = "United States"
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True

    def test_empty_whitelist_accepts_all(self, base_job, base_profile):
        base_profile["location"]["whitelist"] = []
        base_job["client"]["location"]["country"] = "Japan"
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestPaymentVerifiedFilter:
    def test_unverified_rejected(self, base_job, base_profile):
        base_job["client"]["paymentVerified"] = False
        base_profile["require_payment_verified"] = True
        ok, reason = _job_passes_profile(base_job, base_profile)
        assert ok is False
        assert "payment" in reason.lower()

    def test_verified_passes(self, base_job, base_profile):
        base_job["client"]["paymentVerified"] = True
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True

    def test_not_required_passes(self, base_job, base_profile):
        base_job["client"]["paymentVerified"] = False
        base_profile["require_payment_verified"] = False
        ok, _ = _job_passes_profile(base_job, base_profile)
        assert ok is True


class TestFilterJobsBatch:
    def test_job_passes_at_least_one_profile(self, base_job, base_profile):
        strict = dict(base_profile, name="Strict", experience_levels=["Entry"])
        result = filter_jobs([base_job], [strict, base_profile])
        assert len(result) == 1
        assert result[0]["matched_profile"]["name"] == "Python Backend"

    def test_job_fails_all_profiles(self, base_job, base_profile):
        base_job["experienceLevel"] = "Entry"
        base_profile["experience_levels"] = ["Expert"]
        result = filter_jobs([base_job], [base_profile])
        assert len(result) == 0

    def test_empty_jobs_list(self, base_profile):
        result = filter_jobs([], [base_profile])
        assert result == []

    def test_multiple_jobs_filtered(self, base_job, base_profile):
        good_job = dict(base_job, id="good")
        bad_job = dict(base_job, id="bad", experienceLevel="Entry")
        result = filter_jobs([good_job, bad_job], [base_profile])
        assert len(result) == 1
        assert result[0]["job"]["id"] == "good"
