import requests
import uuid

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_patch_job_status_with_invalid_status_value():
    job_id = "status-test-001"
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
                    "location": {"country": "United States", "city": "New York"}
                }
            }
        ]
    }
    headers = {"Content-Type": "application/json"}

    # Ensure cleanup by deleting the job after test if possible
    try:
        # POST the job first
        post_resp = requests.post(f"{BASE_URL}/jobs", json=job_payload, headers=headers, timeout=TIMEOUT)
        assert post_resp.status_code == 200, f"POST /jobs failed with status {post_resp.status_code}: {post_resp.text}"
        post_json = post_resp.json()
        assert "new_matches" in post_json, "Response missing 'new_matches' key from POST /jobs"
        matched_ids = [m["id"] for m in post_json["new_matches"]]
        assert job_id in matched_ids, f"Posted job id {job_id} not found in new_matches"

        # PATCH with invalid status "deleted"
        patch_payload = {"status": "deleted"}
        patch_resp = requests.patch(f"{BASE_URL}/jobs/{job_id}/status", json=patch_payload, headers=headers, timeout=TIMEOUT)
        assert patch_resp.status_code == 400, f"Expected 400 for invalid status but got {patch_resp.status_code}: {patch_resp.text}"

        patch_json = patch_resp.json()
        assert isinstance(patch_json, dict), "PATCH response is not a JSON object"
        err_msg = patch_json.get("error") or patch_json.get("message") or patch_json.get("detail") or patch_resp.text
        assert "invalid status" in err_msg.lower() or "missing status" in err_msg.lower(), f"Error message does not describe invalid status: {err_msg}"

    finally:
        # Attempt to delete the job to clean up if API supports DELETE (not specified, so try ignoring errors)
        try:
            requests.delete(f"{BASE_URL}/jobs/{job_id}", timeout=TIMEOUT)
        except Exception:
            pass

test_patch_job_status_with_invalid_status_value()