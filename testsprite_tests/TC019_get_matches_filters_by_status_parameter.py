import requests
import uuid

BASE_URL = "http://localhost:8484"
TIMEOUT = 30


def test_get_matches_filters_by_status_notified():
    # Prepare a unique job with status 'notified'
    job_id = f"test-job-{uuid.uuid4()}"
    job_payload = {
        "jobs": [
            {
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
                    "location": {"country": "United States", "city": "New York"},
                },
            }
        ]
    }

    try:
        # POST the job
        post_resp = requests.post(
            f"{BASE_URL}/jobs",
            json=job_payload,
            timeout=TIMEOUT,
        )
        assert post_resp.status_code == 200, f"POST /jobs failed: {post_resp.text}"
        post_data = post_resp.json()
        assert "new_matches" in post_data, "POST /jobs missing new_matches"

        # PATCH the job status to "notified"
        patch_resp = requests.patch(
            f"{BASE_URL}/jobs/{job_id}/status",
            json={"status": "notified"},
            timeout=TIMEOUT,
        )
        assert patch_resp.status_code == 200, f"PATCH status failed: {patch_resp.text}"
        patch_data = patch_resp.json()
        assert patch_data.get("job_id") == job_id
        assert patch_data.get("new_status") == "notified"

        # GET /matches?status=notified
        get_resp = requests.get(
            f"{BASE_URL}/matches",
            params={"status": "notified"},
            timeout=TIMEOUT,
        )
        assert get_resp.status_code == 200, f"GET /matches failed: {get_resp.text}"
        get_data = get_resp.json()
        assert "matches" in get_data, "Response missing matches array"
        matches = get_data["matches"]

        # All matches must have status 'notified'
        for match in matches:
            status = match.get("status")
            assert status == "notified", f"Unexpected status {status} found in match {match.get('job', {}).get('id')}"

        # Optional: Check that if matches exist, our job is present
        if matches:
            assert any(match.get("job", {}).get("id") == job_id for match in matches), "Test job with status 'notified' not found"

    finally:
        # Cleanup: delete job by patching status to 'archived' if supported or ignore
        # No DELETE endpoint documented, so attempt to patch to archived if possible
        try:
            requests.patch(
                f"{BASE_URL}/jobs/{job_id}/status",
                json={"status": "archived"},
                timeout=TIMEOUT,
            )
        except Exception:
            pass


test_get_matches_filters_by_status_notified()