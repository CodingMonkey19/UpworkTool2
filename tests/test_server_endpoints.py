"""Tests for local_server.py — Flask endpoint integration tests."""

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
def client():
    """Flask test client."""
    from local_server import app
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


@pytest.fixture
def valid_job_payload():
    return {
        "jobs": [
            {
                "id": "test_job_001",
                "title": "Python Developer Needed",
                "description": "Build an API using Flask and Python.",
                "budget": {"type": "FIXED", "amount": 3000},
                "experienceLevel": "Expert",
                "proposalCount": 8,
                "skills": ["Python", "Flask"],
                "client": {
                    "totalSpent": 20000,
                    "totalFeedback": 4.8,
                    "totalReviews": 15,
                    "totalHires": 12,
                    "paymentVerified": True,
                    "location": {"country": "United States", "city": "NYC"},
                },
            }
        ]
    }


class TestPostJobs:
    def test_valid_batch_returns_200(self, client, valid_job_payload):
        resp = client.post("/jobs", json=valid_job_payload)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "new_matches" in data or "duplicates_skipped" in data

    def test_missing_body_returns_400(self, client):
        resp = client.post("/jobs", content_type="application/json", data="")
        assert resp.status_code == 400

    def test_missing_jobs_key_returns_400(self, client):
        resp = client.post("/jobs", json={"data": []})
        assert resp.status_code == 400

    def test_duplicate_jobs_skipped(self, client, valid_job_payload):
        # First call: new job
        resp1 = client.post("/jobs", json=valid_job_payload)
        assert resp1.status_code == 200

        # Second call: same job, should be duplicate
        resp2 = client.post("/jobs", json=valid_job_payload)
        assert resp2.status_code == 200
        data2 = resp2.get_json()
        assert data2["duplicates_skipped"] >= 1
        assert len(data2.get("new_matches", [])) == 0

    def test_invalid_schema_returns_422(self, client):
        bad_payload = {"jobs": [{"description": "no id or title"}]}
        resp = client.post("/jobs", json=bad_payload)
        assert resp.status_code == 422


class TestGetStatus:
    def test_returns_status(self, client):
        resp = client.get("/status")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "jobs_today" in data
        assert "matches_today" in data

    def test_status_after_posting(self, client, valid_job_payload):
        client.post("/jobs", json=valid_job_payload)
        resp = client.get("/status")
        data = resp.get_json()
        assert data["jobs_today"] >= 1


class TestGetMatches:
    def test_returns_matches_array(self, client):
        resp = client.get("/matches")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "matches" in data
        assert isinstance(data["matches"], list)

    def test_matches_after_posting(self, client, valid_job_payload):
        client.post("/jobs", json=valid_job_payload)
        resp = client.get("/matches")
        data = resp.get_json()
        # May or may not have matches depending on score threshold
        assert isinstance(data["matches"], list)


class TestPatchJobStatus:
    def test_update_existing_job(self, client, valid_job_payload):
        # First record a job
        client.post("/jobs", json=valid_job_payload)

        # Patch status
        resp = client.patch(
            "/jobs/test_job_001/status",
            json={"status": "opened"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["new_status"] == "opened"
        assert data["job_id"] == "test_job_001"

    def test_update_nonexistent_job(self, client):
        resp = client.patch(
            "/jobs/nonexistent_id/status",
            json={"status": "opened"},
        )
        assert resp.status_code == 404

    def test_update_invalid_status(self, client, valid_job_payload):
        client.post("/jobs", json=valid_job_payload)
        resp = client.patch(
            "/jobs/test_job_001/status",
            json={"status": "invalid_status"},
        )
        assert resp.status_code == 400

    def test_missing_status_body(self, client):
        resp = client.patch("/jobs/test_job_001/status", json={})
        assert resp.status_code == 400
