import requests

def test_post_jobs_with_missing_server_configuration():
    base_url = "http://localhost:8484"
    url = f"{base_url}/jobs"
    payload = {
        "jobs": [{
            "id": "config-test-unique-789",
            "title": "Python Backend Developer Needed",
            "description": "Looking for an experienced Python developer.",
            "budget": {"type": "FIXED", "amount": 1000},
            "experienceLevel": "Expert",
            "proposalCount": 3,
            "skills": ["Python", "Flask", "REST API"],
            "client": {
                "totalSpent": 50000, 
                "totalFeedback": 4.9,
                "totalReviews": 100, 
                "totalHires": 80,
                "paymentVerified": True,
                "location": {"country": "United States", "city": "San Francisco"}
            }
        }]
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        assert response.status_code == 200, f"Expected status 200 but got {response.status_code}"
        resp_json = response.json()
        assert isinstance(resp_json, dict), "Response is not a JSON object"
        assert "new_matches" in resp_json and isinstance(resp_json["new_matches"], list), "'new_matches' missing or not a list"
        assert "filtered_out" in resp_json and isinstance(resp_json["filtered_out"], int) and resp_json["filtered_out"] >= 0, "'filtered_out' missing or invalid"
        assert "duplicates_skipped" in resp_json and isinstance(resp_json["duplicates_skipped"], int) and resp_json["duplicates_skipped"] >= 0, "'duplicates_skipped' missing or invalid"
        assert "processed_at" in resp_json and isinstance(resp_json["processed_at"], str) and resp_json["processed_at"], "'processed_at' missing or invalid"
    except requests.exceptions.RequestException as e:
        assert False, f"Request failed: {e}"

test_post_jobs_with_missing_server_configuration()