import requests
from datetime import datetime
import time

BASE_URL = "http://localhost:8484"
JOBS_ENDPOINT = f"{BASE_URL}/jobs"
TIMEOUT = 30

def test_post_jobs_with_valid_batch_process():
    payload = {
        "jobs": [
            {
                "id": "test-job-001",
                "title": "Build a React Dashboard",
                "description": "Need a frontend developer to build an analytics dashboard.",
                "publishedDateTime": "2026-03-14T10:00:00Z",
                "budget": { "type": "FIXED", "amount": 500, "minHourly": None, "maxHourly": None },
                "experienceLevel": "Intermediate",
                "proposalCount": 5,
                "skills": ["React", "JavaScript", "CSS"],
                "url": "https://www.upwork.com/jobs/test-001",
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
    
    try:
        response = requests.post(JOBS_ENDPOINT, json=payload, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request to POST /jobs failed: {e}"
    
    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}, body: {response.text}"
    
    try:
        data = response.json()
    except Exception as e:
        assert False, f"Response is not valid JSON: {e}"

    # Validate required response keys
    assert "new_matches" in data, "Response missing 'new_matches'"
    assert isinstance(data["new_matches"], list), "'new_matches' should be a list"
    assert "filtered_out" in data, "Response missing 'filtered_out'"
    assert isinstance(data["filtered_out"], int), "'filtered_out' should be an int"
    assert "duplicates_skipped" in data, "Response missing 'duplicates_skipped'"
    assert isinstance(data["duplicates_skipped"], int), "'duplicates_skipped' should be an int"
    assert "processed_at" in data, "Response missing 'processed_at'"
    assert isinstance(data["processed_at"], str), "'processed_at' should be a string"

    # Confirm processed_at is valid ISO datetime string
    try:
        # Parse processed_at as datetime
        datetime.fromisoformat(data["processed_at"].replace("Z", "+00:00"))
    except Exception:
        assert False, "'processed_at' is not a valid ISO datetime string"

    # Validate contents of one new_match (if any)
    if data["new_matches"]:
        match = data["new_matches"][0]
        assert "id" in match, "new_matches item missing 'id'"
        assert match["id"] == "test-job-001", f"Unexpected match id: {match['id']}"
        assert "score" in match, "new_matches item missing 'score'"
        assert isinstance(match["score"], (int, float)), "'score' should be number"
        assert "notification_sent" in match, "new_matches item missing 'notification_sent'"
        assert isinstance(match["notification_sent"], bool), "'notification_sent' should be boolean"

test_post_jobs_with_valid_batch_process()