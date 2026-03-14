import requests
import uuid
import time

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_patch_job_status_update_lifecycle():
    headers = {"Content-Type": "application/json"}
    # Sample job data to create a job for testing
    job_id = str(uuid.uuid4())
    job_payload = {
        "jobs": [
            {
                "id": job_id,
                "title": "Test Job for Status Patch",
                "description": "A job created for testing PATCH status lifecycle.",
                "skills": ["python", "api", "testing"],
                "budget": {"type": "FIXED", "amount": 500},
                "client": {
                    "paymentVerified": True,
                    "totalFeedback": 10,
                    "totalSpent": 1000,
                    "totalHires": 5,
                    "totalReviews": 3,
                    "location": {"country": "USA"}
                },
                "proposalCount": 0,
                "experienceLevel": "intermediate"
            }
        ]
    }

    # Valid statuses to test lifecycle updates
    valid_statuses = ["new", "notified", "opened", "applied", "archived"]

    try:
        # Create the job first using POST /jobs
        create_resp = requests.post(
            f"{BASE_URL}/jobs",
            json=job_payload,
            headers=headers,
            timeout=TIMEOUT
        )
        assert create_resp.status_code == 200, f"Job creation failed: {create_resp.text}"
        create_resp_json = create_resp.json()
        # Verify the job appears in new_matches
        assert "new_matches" in create_resp_json
        assert any(match.get("id") == job_id for match in create_resp_json["new_matches"])

        previous_status = None
        for idx, status in enumerate(valid_statuses):
            patch_resp = requests.patch(
                f"{BASE_URL}/jobs/{job_id}/status",
                json={"status": status},
                headers=headers,
                timeout=TIMEOUT
            )
            assert patch_resp.status_code == 200, f"PATCH status {status} failed: {patch_resp.text}"
            patch_json = patch_resp.json()
            # Validate response fields
            assert patch_json.get("job_id") == job_id, "Response job_id mismatch"
            assert patch_json.get("new_status") == status, "Response new_status mismatch"
            assert "previous_status" in patch_json, "Missing previous_status in response"
            assert "updated_at" in patch_json, "Missing updated_at timestamp in response"
            # The previous_status returned for the first update might be None or empty or "new" depending on implementation
            if previous_status is not None:
                assert patch_json["previous_status"] == previous_status, "Incorrect previous_status returned"
            previous_status = status
            # Sleep a tiny bit to ensure updated_at timestamp differs
            time.sleep(0.1)

    finally:
        # Cleanup: Delete the created job to avoid clutter
        # If DELETE endpoint existed, it would be called here, but since not described in PRD,
        # alternatively try to archive the job if needed.
        # No DELETE endpoint specified; skipping explicit cleanup.
        pass

test_patch_job_status_update_lifecycle()
