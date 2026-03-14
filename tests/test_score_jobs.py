"""Tests for score_jobs.py — relevance scoring for the WAT pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import pytest
from score_jobs import score_jobs, _keyword_score, _skill_score, _client_score, _budget_score, _proposal_score


@pytest.fixture
def profile():
    return {
        "id": "p1",
        "name": "Python Backend",
        "keywords": {"include": ["python", "flask", "api"], "exclude": []},
        "budget": {"min_fixed": 500, "min_hourly": 30},
    }


@pytest.fixture
def freelancer():
    return {
        "name": "Test Dev",
        "skills": ["Python", "Flask", "PostgreSQL", "Docker"],
    }


@pytest.fixture
def high_quality_job():
    return {
        "id": "hq_1",
        "title": "Senior Python Flask API Developer",
        "description": "Build a REST API using Python and Flask.",
        "budget": {"type": "FIXED", "amount": 5000},
        "skills": ["Python", "Flask", "PostgreSQL"],
        "proposalCount": 3,
        "client": {
            "totalSpent": 50000,
            "totalFeedback": 4.9,
            "totalReviews": 30,
            "totalHires": 25,
            "paymentVerified": True,
        },
    }


@pytest.fixture
def low_quality_job():
    return {
        "id": "lq_1",
        "title": "Data Entry Task",
        "description": "Enter data into spreadsheet.",
        "budget": {"type": "HOURLY", "minHourly": 5, "maxHourly": 10},
        "skills": ["Data Entry", "Excel"],
        "proposalCount": 50,
        "client": {
            "totalSpent": 50,
            "totalFeedback": 3.0,
            "totalReviews": 1,
            "totalHires": 1,
            "paymentVerified": False,
        },
    }


class TestKeywordScore:
    def test_title_match_higher_than_description(self, profile):
        title_job = {"title": "Python Flask Developer", "description": "No keywords here"}
        desc_job = {"title": "Developer Needed", "description": "Must know python and flask"}
        title_score = _keyword_score(title_job, profile)
        desc_score = _keyword_score(desc_job, profile)
        assert title_score > desc_score

    def test_no_keywords_returns_neutral(self):
        job = {"title": "Something", "description": "Anything"}
        profile = {"keywords": {"include": []}}
        assert _keyword_score(job, profile) == 0.5

    def test_no_keywords_config_returns_neutral(self):
        job = {"title": "Something"}
        profile = {}
        assert _keyword_score(job, profile) == 0.5

    def test_all_keywords_in_title_max_score(self, profile):
        job = {"title": "Python Flask API project", "description": ""}
        score = _keyword_score(job, profile)
        assert score > 0.5


class TestSkillScore:
    def test_full_overlap(self, freelancer):
        job = {"skills": ["Python", "Flask", "PostgreSQL", "Docker"]}
        score = _skill_score(job, freelancer)
        assert score == 1.0

    def test_no_overlap(self, freelancer):
        job = {"skills": ["Ruby", "Rails"]}
        score = _skill_score(job, freelancer)
        assert score == 0.0

    def test_partial_overlap(self, freelancer):
        job = {"skills": ["Python", "React"]}
        score = _skill_score(job, freelancer)
        assert 0.0 < score < 1.0

    def test_empty_job_skills_neutral(self, freelancer):
        job = {"skills": []}
        score = _skill_score(job, freelancer)
        assert score == 0.5

    def test_empty_freelancer_skills_neutral(self):
        job = {"skills": ["Python"]}
        score = _skill_score(job, {"skills": []})
        assert score == 0.5


class TestClientScore:
    def test_high_quality_client(self):
        job = {"client": {
            "paymentVerified": True,
            "totalFeedback": 4.9,
            "totalSpent": 50000,
            "totalHires": 25,
            "totalReviews": 30,
        }}
        score = _client_score(job)
        assert score > 0.7

    def test_low_quality_client(self):
        job = {"client": {
            "paymentVerified": False,
            "totalFeedback": 2.0,
            "totalSpent": 10,
            "totalHires": 0,
            "totalReviews": 1,
        }}
        score = _client_score(job)
        assert score < 0.5

    def test_no_client_data(self):
        job = {"client": {}}
        score = _client_score(job)
        # With empty client dict, paymentVerified is falsy → score=0, factors=1 → 0.0
        assert score == pytest.approx(0.0, abs=0.05)

    def test_missing_client(self):
        job = {}
        score = _client_score(job)
        # No client at all → same as empty client
        assert score == pytest.approx(0.0, abs=0.05)


class TestBudgetScore:
    def test_high_fixed_budget(self, profile):
        job = {"budget": {"type": "FIXED", "amount": 2500}}
        score = _budget_score(job, profile)
        assert score > 0.5

    def test_low_fixed_budget(self, profile):
        job = {"budget": {"type": "FIXED", "amount": 100}}
        score = _budget_score(job, profile)
        assert score < 0.5

    def test_no_budget(self, profile):
        job = {"budget": None}
        score = _budget_score(job, profile)
        assert score == pytest.approx(0.3, abs=0.1)


class TestProposalScore:
    def test_zero_proposals_perfect(self):
        job = {"proposalCount": 0}
        assert _proposal_score(job) == 1.0

    def test_many_proposals_low(self):
        job = {"proposalCount": 50}
        score = _proposal_score(job)
        assert score < 0.1

    def test_few_proposals_high(self):
        job = {"proposalCount": 3}
        score = _proposal_score(job)
        assert score > 0.7

    def test_missing_proposals_neutral(self):
        job = {}
        assert _proposal_score(job) == 0.5


class TestScoreJobs:
    def test_score_clamped_0_1(self, high_quality_job, profile, freelancer):
        items = [{"job": high_quality_job, "matched_profile": profile}]
        result = score_jobs(items, freelancer)
        assert 0.0 <= result[0]["score"] <= 1.0

    def test_sorted_descending(self, high_quality_job, low_quality_job, profile, freelancer):
        items = [
            {"job": low_quality_job, "matched_profile": profile},
            {"job": high_quality_job, "matched_profile": profile},
        ]
        result = score_jobs(items, freelancer)
        assert result[0]["score"] >= result[1]["score"]

    def test_high_quality_beats_low(self, high_quality_job, low_quality_job, profile, freelancer):
        items = [
            {"job": high_quality_job, "matched_profile": profile},
            {"job": low_quality_job, "matched_profile": profile},
        ]
        result = score_jobs(items, freelancer)
        hq_score = next(r["score"] for r in result if r["job"]["id"] == "hq_1")
        lq_score = next(r["score"] for r in result if r["job"]["id"] == "lq_1")
        assert hq_score > lq_score

    def test_score_breakdown_present(self, high_quality_job, profile, freelancer):
        items = [{"job": high_quality_job, "matched_profile": profile}]
        result = score_jobs(items, freelancer)
        breakdown = result[0]["score_breakdown"]
        assert "keyword" in breakdown
        assert "skill" in breakdown
        assert "client" in breakdown
        assert "budget" in breakdown
        assert "proposals" in breakdown

    def test_empty_input(self, freelancer):
        result = score_jobs([], freelancer)
        assert result == []
