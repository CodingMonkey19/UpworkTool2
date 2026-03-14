import requests
import uuid

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_full_pipeline_lifecycle_e2e():
    job_id = "e2e-lifecycle-001"
    job_payload = {
        "id": job_id,
        "title": "Build a React Dashboard",
        "description": "Need a frontend developer.",
        "budget": {"type": "FIXED", "amount": 500},
        "experienceLevel": "Intermediate",
        "proposalCount": 5,
        "skills": ["React", "JavaScript"],
        "client": {
            "totalSpent": 10000,
            "totalFeedback": 4.8,
            "totalReviews": 25,
            "totalHires": 30,
            "paymentVerified": True,
            "location": {"country": "United States", "city": "New York"}
        }
    }

    # Step 1: POST /jobs with the job batch
    try:
        resp_post = requests.post(
            f"{BASE_URL}/jobs",
            json={"jobs": [job_payload]},
            timeout=TIMEOUT
        )
        resp_post.raise_for_status()
        data_post = resp_post.json()
        assert resp_post.status_code == 200, f"Expected 200 but got {resp_post.status_code}"
        assert "new_matches" in data_post, "Response missing 'new_matches'"
        assert any(m.get("id") == job_id for m in data_post["new_matches"]), "Job ID not in new_matches"
        assert "processed_at" in data_post and isinstance(data_post["processed_at"], str), "Missing or invalid processed_at"

        # Step 2: GET /matches to confirm job appears
        resp_get_matches = requests.get(f"{BASE_URL}/matches", timeout=TIMEOUT)
        resp_get_matches.raise_for_status()
        data_matches = resp_get_matches.json()
        assert resp_get_matches.status_code == 200, f"Expected 200 but got {resp_get_matches.status_code}"
        assert "matches" in data_matches, "Response missing 'matches' key"
        matches = data_matches["matches"]
        assert any(m.get("job", {}).get("id") == job_id for m in matches), "Job ID not found in matches"

        # Step 3: PATCH /jobs/{job_id}/status with {"status": "applied"}
        patch_payload = {"status": "applied"}
        resp_patch = requests.patch(
            f"{BASE_URL}/jobs/{job_id}/status",
            json=patch_payload,
            timeout=TIMEOUT
        )
        resp_patch.raise_for_status()
        data_patch = resp_patch.json()
        assert resp_patch.status_code == 200, f"Expected 200 but got {resp_patch.status_code}"
        assert data_patch.get("job_id") == job_id, "Returned job_id does not match"
        assert data_patch.get("new_status") == "applied", "Status not updated to applied"
        assert "updated_at" in data_patch and isinstance(data_patch["updated_at"], str), "updated_at missing or invalid"

        # Step 4: GET /matches?status=applied to confirm update
        resp_get_applied = requests.get(
            f"{BASE_URL}/matches",
            params={"status": "applied"},
            timeout=TIMEOUT
        )
        resp_get_applied.raise_for_status()
        data_applied = resp_get_applied.json()
        assert resp_get_applied.status_code == 200, f"Expected 200 but got {resp_get_applied.status_code}"
        assert "matches" in data_applied, "Response missing 'matches'"
        applied_matches = data_applied["matches"]
        job_in_applied = next((m for m in applied_matches if m.get("job", {}).get("id") == job_id), None)
        assert job_in_applied is not None, "Job ID not found in matches with status applied"
        assert job_in_applied.get("status") == "applied", "Job status is not 'applied'"

        # Step 5: GET /status to verify jobs_today count >= 1
        resp_status = requests.get(f"{BASE_URL}/status", timeout=TIMEOUT)
        resp_status.raise_for_status()
        data_status = resp_status.json()
        assert resp_status.status_code == 200, f"Expected 200 but got {resp_status.status_code}"
        assert data_status.get("status") == "running", "Pipeline status is not 'running'"
        assert isinstance(data_status.get("jobs_today"), int), "jobs_today is not an integer"
        assert data_status["jobs_today"] >= 1, "jobs_today count is less than 1"
    finally:
        # Cleanup: PATCH job status to 'archived' or delete if such operation existed (not specified)
        # Since no delete endpoint specified, we at least reset status to 'archived' to mark done for cleanup
        try:
            requests.patch(
                f"{BASE_URL}/jobs/{job_id}/status",
                json={"status": "archived"},
                timeout=TIMEOUT
            )
        except Exception:
            pass

test_full_pipeline_lifecycle_e2e()