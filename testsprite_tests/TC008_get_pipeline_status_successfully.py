import requests
from datetime import datetime

BASE_URL = "http://127.0.0.1:8484"
TIMEOUT = 30

def test_get_pipeline_status_successfully():
    url = f"{BASE_URL}/status"
    try:
        response = requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"

    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"

    # Validate presence and types of required fields
    assert "status" in data, "'status' field missing in response"
    assert data["status"] == "running", f"Expected status 'running', got {data['status']}"

    assert "jobs_today" in data, "'jobs_today' field missing in response"
    assert isinstance(data["jobs_today"], int), f"'jobs_today' should be int, got {type(data['jobs_today'])}"

    assert "matches_today" in data, "'matches_today' field missing in response"
    assert isinstance(data["matches_today"], int), f"'matches_today' should be int, got {type(data['matches_today'])}"

    assert "last_scan" in data, "'last_scan' field missing in response"
    last_scan = data["last_scan"]
    # last_scan can be string (ISO datetime) or null
    if last_scan is not None:
        assert isinstance(last_scan, str), f"'last_scan' should be string or null, got {type(last_scan)}"
        # Validate ISO datetime format
        try:
            datetime.fromisoformat(last_scan.replace('Z', '+00:00'))
        except ValueError:
            assert False, "'last_scan' is not a valid ISO datetime string"

test_get_pipeline_status_successfully()