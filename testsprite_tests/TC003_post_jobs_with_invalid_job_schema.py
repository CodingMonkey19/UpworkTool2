import requests

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_post_jobs_with_invalid_job_schema():
    url = f"{BASE_URL}/jobs"
    headers = {
        "Content-Type": "application/json"
    }
    # jobs array with invalid job objects (missing required fields or wrong types)
    invalid_jobs_payloads = [
        # Missing 'id'
        {
            "title": "Software Developer",
            "description": "Develop cool software",
            "skills": ["python", "flask"],
            "budget": {"type": "fixed", "amount": 5000},
            "client": {
                "paymentVerified": True,
                "totalFeedback": 100,
                "totalSpent": 50000,
                "totalHires": 10,
                "totalReviews": 15,
                "location": "USA"
            },
            "proposalCount": 5,
            "experienceLevel": "intermediate"
        },
        # 'skills' is not array
        {
            "id": "job-123",
            "title": "Frontend Developer",
            "description": "Build UI",
            "skills": "javascript",  # invalid type
            "budget": {"type": "hourly", "minHourly": 20, "maxHourly": 40},
            "client": {
                "paymentVerified": False,
                "totalFeedback": 50,
                "totalSpent": 25000,
                "totalHires": 5,
                "totalReviews": 10,
                "location": "Canada"
            },
            "proposalCount": 3,
            "experienceLevel": "beginner"
        },
        # Missing 'budget'
        {
            "id": "job-124",
            "title": "Data Scientist",
            "description": "Analyze data",
            "skills": ["python", "data analysis"],
            "client": {
                "paymentVerified": True,
                "totalFeedback": 200,
                "totalSpent": 70000,
                "totalHires": 20,
                "totalReviews": 25,
                "location": "UK"
            },
            "proposalCount": 8,
            "experienceLevel": "expert"
        }
    ]

    for invalid_job in invalid_jobs_payloads:
        response = None
        try:
            response = requests.post(url, json={"jobs": [invalid_job]}, headers=headers, timeout=TIMEOUT)
            assert response.status_code == 422, f"Expected status code 422, got {response.status_code}. Response text: {response.text}"
            data = response.json()
            assert isinstance(data, dict), f"Response body is not a JSON object: {response.text}"
            # The error message should be 'schema validation failed'
            msg = data.get("error") or data.get("message") or data.get("detail") or data.get("error_message")
            assert msg and "schema validation failed" in msg.lower(), f"Expected error message containing 'schema validation failed', got: {data}"
        except requests.RequestException as e:
            assert False, f"Request failed: {e}"

test_post_jobs_with_invalid_job_schema()