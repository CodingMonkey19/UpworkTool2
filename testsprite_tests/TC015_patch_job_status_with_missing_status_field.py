import requests
import uuid

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_patch_job_status_missing_status_field():
    # Prepare valid job payload according to schema with unique id
    job_id = "missing-status-001"
    job_payload = {
        "jobs": [{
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
        }]
    }

    # Headers
    headers = {
        "Content-Type": "application/json"
    }

    # Create the job with POST /jobs
    job_created = False
    try:
        resp_post = requests.post(f"{BASE_URL}/jobs", json=job_payload, headers=headers, timeout=TIMEOUT)
        assert resp_post.status_code == 200, f"Job creation failed with status {resp_post.status_code}: {resp_post.text}"
        resp_post_json = resp_post.json()
        assert "new_matches" in resp_post_json, "new_matches not in response"
        job_created = True

        # Test PATCH with empty body {}
        patch_url = f"{BASE_URL}/jobs/{job_id}/status"
        resp_patch_empty = requests.patch(patch_url, json={}, headers=headers, timeout=TIMEOUT)
        assert resp_patch_empty.status_code == 400, f"Expected 400 for empty body but got {resp_patch_empty.status_code}"
        err_msg_empty = resp_patch_empty.json().get("error", "").lower()
        assert "status" in err_msg_empty or "request body must include status" in err_msg_empty, f"Unexpected error message: {resp_patch_empty.text}"

        # Test PATCH with body {"foo": "bar"} (missing status)
        resp_patch_foo = requests.patch(patch_url, json={"foo": "bar"}, headers=headers, timeout=TIMEOUT)
        assert resp_patch_foo.status_code == 400, f"Expected 400 for missing status field but got {resp_patch_foo.status_code}"
        err_msg_foo = resp_patch_foo.json().get("error", "").lower()
        assert "status" in err_msg_foo or "request body must include status" in err_msg_foo, f"Unexpected error message: {resp_patch_foo.text}"

    finally:
        # Clean up: delete the created job if created
        if job_created:
            try:
                requests.delete(f"{BASE_URL}/jobs/{job_id}", timeout=TIMEOUT)
            except Exception:
                pass  # Ignore cleanup errors

test_patch_job_status_missing_status_field()