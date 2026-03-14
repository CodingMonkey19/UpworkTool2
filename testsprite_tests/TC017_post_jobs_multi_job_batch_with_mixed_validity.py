import requests

def test_post_jobs_multi_job_batch_with_mixed_validity():
    base_url = "http://localhost:8484"
    endpoint = f"{base_url}/jobs"
    payload = {
        "jobs": [
            {
                "id": "batch-fx-zq9m7",
                "title": "Fixed Price Web App",
                "description": "Build a web application.",
                "budget": {"type": "FIXED", "amount": 500},
                "experienceLevel": "Intermediate",
                "proposalCount": 5,
                "skills": ["React"],
                "client": {
                    "totalSpent": 10000,
                    "totalFeedback": 4.8,
                    "totalReviews": 25,
                    "totalHires": 30,
                    "paymentVerified": True,
                    "location": {"country": "United States", "city": "NYC"},
                },
            },
            {
                "id": "batch-hr1-xk4p2",
                "title": "Hourly Python Developer",
                "description": "Need backend help.",
                "budget": {"type": "HOURLY", "minHourly": 30, "maxHourly": 60},
                "experienceLevel": "Expert",
                "proposalCount": 3,
                "skills": ["Python", "Flask"],
                "client": {
                    "totalSpent": 50000,
                    "totalFeedback": 4.9,
                    "totalReviews": 100,
                    "totalHires": 80,
                    "paymentVerified": True,
                    "location": {"country": "Canada", "city": "Toronto"},
                },
            },
            {
                "id": "batch-hr2-wn8j6",
                "title": "Hourly Data Analyst",
                "description": "Analytics project.",
                "budget": {"type": "HOURLY", "minHourly": 15, "maxHourly": 25},
                "experienceLevel": "Entry",
                "proposalCount": 20,
                "skills": ["SQL", "Excel"],
                "client": {
                    "totalSpent": 500,
                    "totalFeedback": 3.5,
                    "totalReviews": 5,
                    "totalHires": 3,
                    "paymentVerified": False,
                    "location": {"country": "India", "city": "Mumbai"},
                },
            },
        ]
    }
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(endpoint, json=payload, headers=headers, timeout=30)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 200, f"Expected status code 200 but got {response.status_code}"
    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"

    assert "new_matches" in data, "'new_matches' missing in response"
    assert isinstance(data["new_matches"], list), "'new_matches' is not a list"

    if "filtered_out" in data:
        filtered_out = data["filtered_out"]
        assert isinstance(filtered_out, int), "'filtered_out' is not an int"
        assert filtered_out >= 0, "'filtered_out' is negative"

    if "duplicates_skipped" in data:
        duplicates_skipped = data["duplicates_skipped"]
        assert isinstance(duplicates_skipped, int), "'duplicates_skipped' is not an int"
        assert duplicates_skipped >= 0, "'duplicates_skipped' is negative"

    # processed_at is optional based on server response shape, no assertion needed per instructions

test_post_jobs_multi_job_batch_with_mixed_validity()