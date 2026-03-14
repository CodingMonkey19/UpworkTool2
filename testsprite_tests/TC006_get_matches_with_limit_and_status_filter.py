import requests

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_get_matches_with_limit_and_status_filter():
    # First, create a valid job with status "notified" by posting and then updating status
    job_payload = {
        "jobs": [
            {
                "id": "test-job-006",
                "title": "Build a React Dashboard",
                "description": "Need a frontend developer to build an analytics dashboard.",
                "publishedDateTime": "2026-03-14T10:00:00Z",
                "budget": { "type": "FIXED", "amount": 500, "minHourly": None, "maxHourly": None },
                "experienceLevel": "Intermediate",
                "proposalCount": 5,
                "skills": ["React", "JavaScript", "CSS"],
                "url": "https://www.upwork.com/jobs/test-006",
                "ciphertext": "abc123",
                "client": {
                    "totalSpent": 10000,
                    "totalFeedback": 4.8,
                    "totalReviews": 25,
                    "totalHires": 30,
                    "paymentVerified": True,
                    "location": { "country": "United States", "city": "New York" }
                }
            }
        ]
    }
    job_id = "test-job-006"
    try:
        # POST /jobs to ingest the job and create a match
        post_resp = requests.post(f"{BASE_URL}/jobs", json=job_payload, timeout=TIMEOUT)
        assert post_resp.status_code == 200, f"POST /jobs failed with status {post_resp.status_code}: {post_resp.text}"
        post_data = post_resp.json()
        assert "new_matches" in post_data, "Response missing 'new_matches'"
        assert any(match.get('id') == job_id for match in post_data["new_matches"]), "Newly posted job not in new_matches"

        # PATCH /jobs/{job_id}/status to set status = "notified"
        patch_payload = { "status": "notified" }
        patch_resp = requests.patch(f"{BASE_URL}/jobs/{job_id}/status", json=patch_payload, timeout=TIMEOUT)
        assert patch_resp.status_code == 200, f"PATCH /jobs/{job_id}/status failed with status {patch_resp.status_code}: {patch_resp.text}"
        patch_data = patch_resp.json()
        assert patch_data.get("job_id") == job_id, "Returned job_id mismatch"
        assert patch_data.get("new_status") == "notified", "Status not updated to notified"

        # GET /matches with limit and status query params
        params = {"limit": 5, "status": "notified"}
        get_resp = requests.get(f"{BASE_URL}/matches", params=params, timeout=TIMEOUT)
        assert get_resp.status_code == 200, f"GET /matches failed with status {get_resp.status_code}: {get_resp.text}"
        resp_data = get_resp.json()

        assert "matches" in resp_data, "Response missing 'matches'"
        assert isinstance(resp_data["matches"], list), "'matches' is not a list"
        assert "total" in resp_data, "Response missing 'total'"
        assert isinstance(resp_data["total"], int), "'total' is not an integer"

        # Assert number of matches does not exceed limit
        assert len(resp_data["matches"]) <= 5, f"Returned matches exceed limit: {len(resp_data['matches'])} > 5"

        # Assert all returned matches have status 'notified'
        for match in resp_data["matches"]:
            assert "status" in match, "Match missing 'status' field"
            assert match["status"] == "notified", f"Match with id={match.get('job', {}).get('id')} has incorrect status: {match['status']}"

            # Check job object fields exist with correct types (basic)
            job = match.get("job")
            assert isinstance(job, dict), "Match 'job' is not an object"
            assert "id" in job and isinstance(job["id"], str), "'job.id' missing or not string"
            assert "title" in job and isinstance(job["title"], str), "'job.title' missing or not string"

        # Assert total is >= number of returned matches (total count >= returned count)
        assert resp_data["total"] >= len(resp_data["matches"])

    finally:
        # Cleanup - delete the posted job (delete endpoint not specified, so try PATCH status archived if possible)
        try:
            requests.patch(f"{BASE_URL}/jobs/{job_id}/status", json={"status": "archived"}, timeout=TIMEOUT)
        except Exception:
            pass

test_get_matches_with_limit_and_status_filter()