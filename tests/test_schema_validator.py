"""Tests for schema_validator.py — validates job objects, AI output, search profiles, and batches."""

import sys
from pathlib import Path

# Ensure tools/ is importable
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import pytest
from jsonschema import ValidationError
from schema_validator import (
    validate_job_object,
    validate_ai_output,
    validate_search_profile,
    validate_job_batch,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def valid_job():
    """Minimal valid job object (only required fields + common optionals)."""
    return {
        "id": "job_100",
        "title": "Python Developer Needed",
        "description": "Build an API using Flask.",
        "publishedDateTime": "2026-03-14T10:00:00Z",
        "budget": {
            "type": "FIXED",
            "amount": 3000,
            "minHourly": None,
            "maxHourly": None,
        },
        "experienceLevel": "Expert",
        "proposalCount": 10,
        "skills": ["Python", "Flask"],
        "url": "https://www.upwork.com/jobs/~abc",
        "ciphertext": "~abc",
        "client": {
            "totalSpent": 20000,
            "totalFeedback": 4.5,
            "totalReviews": 15,
            "totalHires": 12,
            "paymentVerified": True,
            "location": {"country": "United States", "city": "New York"},
        },
    }


@pytest.fixture
def valid_ai_output():
    return {
        "opportunity_summary": "Client needs a Flask API built for their SaaS.",
        "likely_pain_points": ["Tight deadline", "Complex integrations"],
        "client_cares_most_about": "Reliability and clean code",
        "urgency_level": "High",
        "ideal_freelancer_type": "Full-stack Python developer",
        "proposal_hook": "I have built 12 Flask APIs for SaaS products.",
        "suggested_talking_points": ["Past Flask experience", "AWS deployment expertise"],
        "likely_objections": ["Timeline concerns", "Budget flexibility"],
        "proposal_draft": "Dear Client, I am excited about this opportunity...",
    }


@pytest.fixture
def valid_search_profile():
    return {
        "id": "profile_1",
        "name": "Python Backend",
        "enabled": True,
        "keywords": {
            "include": ["python", "flask", "django"],
            "exclude": ["wordpress"],
        },
        "budget": {
            "min_fixed": 500,
            "max_fixed": 50000,
            "min_hourly": 30,
            "max_hourly": 150,
        },
        "experience_levels": ["Expert", "Intermediate"],
        "location": {
            "whitelist": ["United States", "Canada", "United Kingdom"],
            "blacklist": [],
        },
        "max_proposals": 50,
        "require_payment_verified": True,
    }


# ---------------------------------------------------------------------------
# Job object validation
# ---------------------------------------------------------------------------

class TestValidateJobObject:
    def test_valid_job_passes(self, valid_job):
        """A fully-populated job should pass without raising."""
        validate_job_object(valid_job)  # should not raise

    def test_minimal_job_passes(self):
        """A job with only required fields (id, title) should pass."""
        validate_job_object({"id": "x", "title": "y"})

    def test_missing_id_raises(self, valid_job):
        del valid_job["id"]
        with pytest.raises(ValidationError, match="'id' is a required property"):
            validate_job_object(valid_job)

    def test_missing_title_raises(self, valid_job):
        del valid_job["title"]
        with pytest.raises(ValidationError, match="'title' is a required property"):
            validate_job_object(valid_job)

    def test_wrong_id_type_raises(self, valid_job):
        valid_job["id"] = 12345  # should be string
        with pytest.raises(ValidationError):
            validate_job_object(valid_job)

    def test_wrong_budget_type_enum(self, valid_job):
        valid_job["budget"]["type"] = "PER_WORD"  # not in enum
        with pytest.raises(ValidationError):
            validate_job_object(valid_job)

    def test_nullable_fields_accept_none(self, valid_job):
        """Fields typed as ['type', 'null'] should accept None."""
        valid_job["experienceLevel"] = None
        valid_job["proposalCount"] = None
        valid_job["url"] = None
        valid_job["ciphertext"] = None
        validate_job_object(valid_job)  # should not raise

    def test_skills_must_be_array_of_strings(self, valid_job):
        valid_job["skills"] = "Python"  # not an array
        with pytest.raises(ValidationError):
            validate_job_object(valid_job)

    def test_skills_items_must_be_strings(self, valid_job):
        valid_job["skills"] = [1, 2, 3]  # items not strings
        with pytest.raises(ValidationError):
            validate_job_object(valid_job)


# ---------------------------------------------------------------------------
# AI output validation
# ---------------------------------------------------------------------------

class TestValidateAiOutput:
    def test_valid_output_passes(self, valid_ai_output):
        validate_ai_output(valid_ai_output)  # should not raise

    def test_missing_opportunity_summary_raises(self, valid_ai_output):
        del valid_ai_output["opportunity_summary"]
        with pytest.raises(ValidationError, match="'opportunity_summary' is a required property"):
            validate_ai_output(valid_ai_output)

    def test_missing_proposal_draft_raises(self, valid_ai_output):
        del valid_ai_output["proposal_draft"]
        with pytest.raises(ValidationError, match="'proposal_draft' is a required property"):
            validate_ai_output(valid_ai_output)

    def test_missing_urgency_level_raises(self, valid_ai_output):
        del valid_ai_output["urgency_level"]
        with pytest.raises(ValidationError, match="'urgency_level' is a required property"):
            validate_ai_output(valid_ai_output)

    def test_invalid_urgency_enum(self, valid_ai_output):
        valid_ai_output["urgency_level"] = "Extreme"  # not in enum
        with pytest.raises(ValidationError):
            validate_ai_output(valid_ai_output)

    def test_pain_points_empty_array_raises(self, valid_ai_output):
        valid_ai_output["likely_pain_points"] = []  # minItems: 1
        with pytest.raises(ValidationError):
            validate_ai_output(valid_ai_output)

    def test_pain_points_too_many_raises(self, valid_ai_output):
        valid_ai_output["likely_pain_points"] = ["a", "b", "c", "d", "e", "f"]  # maxItems: 5
        with pytest.raises(ValidationError):
            validate_ai_output(valid_ai_output)

    def test_all_required_fields_present(self, valid_ai_output):
        """Removing any single required field should cause a failure."""
        required = [
            "opportunity_summary",
            "likely_pain_points",
            "client_cares_most_about",
            "urgency_level",
            "ideal_freelancer_type",
            "proposal_hook",
            "suggested_talking_points",
            "likely_objections",
            "proposal_draft",
        ]
        for field in required:
            broken = dict(valid_ai_output)
            del broken[field]
            with pytest.raises(ValidationError):
                validate_ai_output(broken)


# ---------------------------------------------------------------------------
# Search profile validation
# ---------------------------------------------------------------------------

class TestValidateSearchProfile:
    def test_valid_profile_passes(self, valid_search_profile):
        validate_search_profile(valid_search_profile)  # should not raise

    def test_minimal_profile_passes(self):
        validate_search_profile({"id": "p1", "name": "Test"})

    def test_missing_id_raises(self, valid_search_profile):
        del valid_search_profile["id"]
        with pytest.raises(ValidationError, match="'id' is a required property"):
            validate_search_profile(valid_search_profile)

    def test_missing_name_raises(self, valid_search_profile):
        del valid_search_profile["name"]
        with pytest.raises(ValidationError, match="'name' is a required property"):
            validate_search_profile(valid_search_profile)


# ---------------------------------------------------------------------------
# Batch validation
# ---------------------------------------------------------------------------

class TestValidateJobBatch:
    def test_valid_batch_passes(self, valid_job):
        validate_job_batch([valid_job])  # should not raise

    def test_empty_batch_passes(self):
        validate_job_batch([])  # should not raise

    def test_non_list_raises(self):
        with pytest.raises(ValidationError, match="Expected a list"):
            validate_job_batch({"jobs": []})

    def test_batch_with_one_invalid_raises(self, valid_job):
        bad_job = {"description": "no id or title"}
        with pytest.raises(ValidationError, match="Batch validation failed"):
            validate_job_batch([valid_job, bad_job])

    def test_batch_all_invalid(self):
        with pytest.raises(ValidationError, match="Batch validation failed"):
            validate_job_batch([{"x": 1}, {"y": 2}])

    def test_batch_all_valid(self, valid_job):
        job2 = dict(valid_job, id="job_200", title="Another job")
        validate_job_batch([valid_job, job2])  # should not raise

    def test_batch_error_message_includes_index(self, valid_job):
        bad_job = {"description": "missing required"}
        with pytest.raises(ValidationError) as exc_info:
            validate_job_batch([valid_job, bad_job])
        assert "Job [1]" in str(exc_info.value.message)
