"""Tests for job_ledger.py — deduplication and lifecycle state management."""

import sys
import json
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import pytest
import job_ledger


@pytest.fixture(autouse=True)
def isolate_ledger(tmp_path):
    """Redirect the ledger to a temp directory for every test."""
    ledger_file = tmp_path / "job_ledger.json"
    with patch.object(job_ledger, "LEDGER_PATH", ledger_file):
        yield ledger_file


@pytest.fixture
def sample_job():
    return {
        "id": "job_100",
        "title": "Python Developer",
        "description": "Build an API",
        "budget": {"type": "FIXED", "amount": 3000},
        "client": {"totalSpent": 20000, "paymentVerified": True},
    }


@pytest.fixture
def sample_job_b():
    return {
        "id": "job_200",
        "title": "React Developer",
        "description": "Build a frontend",
        "budget": {"type": "HOURLY", "minHourly": 40, "maxHourly": 80},
        "client": {"totalSpent": 5000, "paymentVerified": True},
    }


class TestIsNew:
    def test_unknown_job_is_new(self):
        assert job_ledger.is_new("nonexistent") is True

    def test_recorded_job_is_not_new(self, sample_job):
        job_ledger.record(sample_job, status="new")
        assert job_ledger.is_new("job_100") is False


class TestRecord:
    def test_record_creates_entry(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new", score=0.85)
        data = json.loads(isolate_ledger.read_text())
        assert "job_100" in data
        assert data["job_100"]["status"] == "new"
        assert data["job_100"]["score"] == 0.85
        assert "recorded_at" in data["job_100"]

    def test_record_duplicate_skipped(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new", score=0.85)
        job_ledger.record(sample_job, status="notified", score=0.99)
        data = json.loads(isolate_ledger.read_text())
        # Should keep original, not overwrite
        assert data["job_100"]["status"] == "new"
        assert data["job_100"]["score"] == 0.85

    def test_record_invalid_status_raises(self, sample_job):
        with pytest.raises(ValueError, match="Invalid status"):
            job_ledger.record(sample_job, status="invalid_status")

    def test_record_no_score(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new")
        data = json.loads(isolate_ledger.read_text())
        assert data["job_100"]["score"] is None


class TestUpdateStatus:
    def test_update_status(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new")
        job_ledger.update_status("job_100", "notified")
        data = json.loads(isolate_ledger.read_text())
        assert data["job_100"]["status"] == "notified"

    def test_update_status_unknown_job(self):
        with pytest.raises(KeyError, match="not found"):
            job_ledger.update_status("nonexistent", "notified")

    def test_update_status_invalid(self, sample_job):
        job_ledger.record(sample_job, status="new")
        with pytest.raises(ValueError, match="Invalid status"):
            job_ledger.update_status("job_100", "bogus")


class TestUpdateAiAnalysis:
    def test_attach_ai_analysis(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new")
        analysis = {"opportunity_summary": "Great job", "urgency_level": "High"}
        job_ledger.update_ai_analysis("job_100", analysis)
        data = json.loads(isolate_ledger.read_text())
        assert data["job_100"]["ai_analysis"]["urgency_level"] == "High"

    def test_attach_ai_analysis_unknown_job(self):
        with pytest.raises(KeyError, match="not found"):
            job_ledger.update_ai_analysis("nonexistent", {})


class TestGetRecentMatches:
    def test_returns_scored_jobs(self, sample_job, sample_job_b):
        job_ledger.record(sample_job, status="new", score=0.85)
        job_ledger.record(sample_job_b, status="new", score=0.65)
        matches = job_ledger.get_recent_matches(limit=10)
        assert len(matches) == 2
        assert all(m["score"] is not None for m in matches)

    def test_excludes_unscored_jobs(self, sample_job, sample_job_b):
        job_ledger.record(sample_job, status="new", score=0.85)
        job_ledger.record(sample_job_b, status="new", score=None)
        matches = job_ledger.get_recent_matches(limit=10)
        assert len(matches) == 1

    def test_respects_limit(self, sample_job, sample_job_b):
        job_ledger.record(sample_job, status="new", score=0.85)
        job_ledger.record(sample_job_b, status="new", score=0.65)
        matches = job_ledger.get_recent_matches(limit=1)
        assert len(matches) == 1

    def test_empty_ledger(self):
        matches = job_ledger.get_recent_matches()
        assert matches == []


class TestGetStatsToday:
    def test_counts_today(self, sample_job, sample_job_b):
        job_ledger.record(sample_job, status="new", score=0.85)
        job_ledger.record(sample_job_b, status="new", score=None)
        stats = job_ledger.get_stats_today()
        assert stats["jobs_today"] == 2
        assert stats["matches_today"] == 1

    def test_empty_ledger(self):
        stats = job_ledger.get_stats_today()
        assert stats["jobs_today"] == 0
        assert stats["matches_today"] == 0


class TestPurgeExpired:
    def test_purge_removes_old(self, sample_job, isolate_ledger):
        job_ledger.record(sample_job, status="new")
        # Manually backdate the entry
        data = json.loads(isolate_ledger.read_text())
        data["job_100"]["recorded_at"] = "2020-01-01T00:00:00+00:00"
        isolate_ledger.write_text(json.dumps(data))
        removed = job_ledger.purge_expired(days=30)
        assert removed == 1
        assert job_ledger.is_new("job_100") is True

    def test_purge_keeps_recent(self, sample_job):
        job_ledger.record(sample_job, status="new")
        removed = job_ledger.purge_expired(days=30)
        assert removed == 0
        assert job_ledger.is_new("job_100") is False

    def test_purge_empty_ledger(self):
        removed = job_ledger.purge_expired(days=30)
        assert removed == 0
