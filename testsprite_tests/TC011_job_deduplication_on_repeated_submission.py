import requests
import uuid

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_tc011_job_deduplication_on_repeated_submission():
    job_id = "dedup-test-001"
    job_payload = {
        "jobs": [
            {
                "id": job_id,
                "title": "Build a React Dashboard",
                "description": "Need a frontend developer.",
                "budget": {"type": "FIXED", "amount": 500, "minHourly": None, "maxHourly": None},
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

    # First submission
    try:
        response1 = requests.post(f"{BASE_URL}/jobs", json=job_payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"First request failed: {e}"
    assert response1.status_code == 200, f"Expected 200 OK but got {response1.status_code}"
    res1_json = response1.json()
    assert isinstance(res1_json.get("new_matches"), list), "new_matches should be a list"
    assert any(match.get("id") == job_id for match in res1_json.get("new_matches", [])), "Job id not in new_matches"
    assert isinstance(res1_json.get("duplicates_skipped"), int), "duplicates_skipped should be int"
    assert isinstance(res1_json.get("processed_at"), str) and len(res1_json.get("processed_at")) > 0, "processed_at missing or invalid"

    # Second submission: same job again
    try:
        response2 = requests.post(f"{BASE_URL}/jobs", json=job_payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Second request failed: {e}"
    assert response2.status_code == 200, f"Expected 200 OK but got {response2.status_code}"
    res2_json = response2.json()
    duplicates_skipped = res2_json.get("duplicates_skipped")
    new_matches = res2_json.get("new_matches")
    assert isinstance(duplicates_skipped, int), "duplicates_skipped should be int"
    assert duplicates_skipped >= 1, f"Expected duplicates_skipped >= 1 but got {duplicates_skipped}"
    assert isinstance(new_matches, list), "new_matches should be a list"
    assert len(new_matches) == 0, f"Expected empty new_matches list but got {new_matches}"

test_tc011_job_deduplication_on_repeated_submission()