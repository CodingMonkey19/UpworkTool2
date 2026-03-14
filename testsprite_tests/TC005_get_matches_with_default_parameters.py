import requests
import uuid

BASE_URL = "http://localhost:8484"

def test_get_matches_with_default_parameters():
    unique_job_id = f"test-job-{uuid.uuid4()}"
    job_payload = {
        "jobs": [
            {
                "id": unique_job_id,
                "title": "Build a React Dashboard",
                "description": "Need a frontend developer to build an analytics dashboard.",
                "budget": {"type": "FIXED", "amount": 500},
                "experienceLevel": "Intermediate",
                "proposalCount": 5,
                "skills": ["React", "JavaScript", "CSS"],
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
    created_job_id = None
    try:
        post_resp = requests.post(
            f"{BASE_URL}/jobs",
            json=job_payload,
            headers=headers,
            timeout=30
        )
        assert post_resp.status_code == 200, f"POST /jobs failed with status {post_resp.status_code}"
        post_json = post_resp.json()
        assert "new_matches" in post_json, "Response missing 'new_matches'"
        assert isinstance(post_json["new_matches"], list), "'new_matches' is not a list"
        assert len(post_json["new_matches"]) > 0, "No new matches returned"
        created_job_id = post_json["new_matches"][0]["id"]
        
        get_resp = requests.get(f"{BASE_URL}/matches", timeout=30)
        assert get_resp.status_code == 200, f"GET /matches failed with status {get_resp.status_code}"
        get_json = get_resp.json()
        assert "matches" in get_json, "Response missing 'matches'"
        assert "total" in get_json, "Response missing 'total'"
        assert isinstance(get_json["matches"], list), "'matches' is not a list"
        assert isinstance(get_json["total"], int), "'total' is not an integer"
        matches = get_json["matches"]
        matching_matches = [m for m in matches if m.get("job") and m["job"].get("id") == created_job_id]
        assert matching_matches, f"No match found for created job id {created_job_id}"
        match = matching_matches[0]
        job = match["job"]
        assert isinstance(job.get("id"), str) and job["id"] == created_job_id
        assert isinstance(job.get("title"), str)
        if "description" in job:
            assert isinstance(job["description"], str)
        if "budget" in job:
            b = job["budget"]
            assert isinstance(b, dict)
            assert b.get("type") in ["FIXED", "HOURLY"]
            assert (isinstance(b.get("amount"), (int, float)) or b.get("amount") is None)
            assert ("minHourly" not in b or isinstance(b.get("minHourly"), (int, float)) or b.get("minHourly") is None)
            assert ("maxHourly" not in b or isinstance(b.get("maxHourly"), (int, float)) or b.get("maxHourly") is None)
        if "experienceLevel" in job:
            assert (isinstance(job["experienceLevel"], str) or job["experienceLevel"] is None)
        if "proposalCount" in job:
            assert isinstance(job["proposalCount"], int)
        if "skills" in job:
            assert isinstance(job["skills"], list)
            for skill in job["skills"]:
                assert isinstance(skill, str)
        if "url" in job:
            assert (isinstance(job["url"], str) or job["url"] is None)
        if "ciphertext" in job:
            assert (isinstance(job["ciphertext"], str) or job["ciphertext"] is None)
        if "client" in job:
            cl = job["client"]
            assert isinstance(cl, dict)
            if "totalSpent" in cl:
                assert (isinstance(cl["totalSpent"], (int, float)) or cl["totalSpent"] is None)
            if "totalFeedback" in cl:
                assert (isinstance(cl["totalFeedback"], (int, float)) or cl["totalFeedback"] is None)
            if "totalReviews" in cl:
                assert (isinstance(cl["totalReviews"], int) or cl["totalReviews"] is None)
            if "totalHires" in cl:
                assert (isinstance(cl["totalHires"], int) or cl["totalHires"] is None)
            if "paymentVerified" in cl:
                assert (isinstance(cl["paymentVerified"], bool) or cl["paymentVerified"] is None)
            if "location" in cl:
                loc = cl["location"]
                assert isinstance(loc, dict)
                if "country" in loc:
                    assert (isinstance(loc["country"], str) or loc["country"] is None)
                if "city" in loc:
                    assert (isinstance(loc["city"], str) or loc["city"] is None)
        assert "ai_analysis" in match
        assert "score" in match and (isinstance(match["score"], (int, float)) or match["score"] is None)
        assert "status" in match and isinstance(match["status"], str)
        assert get_json["total"] >= len(get_json["matches"])
    finally:
        if created_job_id:
            try:
                requests.delete(f"{BASE_URL}/jobs/{created_job_id}", timeout=30)
            except Exception:
                pass

test_get_matches_with_default_parameters()
