import requests

BASE_URL = "http://127.0.0.1:8484"
TIMEOUT = 30

def test_post_jobs_missing_jobs_array():
    url = f"{BASE_URL}/jobs"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {}  # Missing 'jobs' array

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 400, f"Expected 400 status code but got {response.status_code}"
    try:
        json_resp = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"

    if isinstance(json_resp, dict):
        error_message = json_resp.get("error") or json_resp.get("message") or json_resp.get("detail") or None
        assert error_message == "Request body must be JSON with a 'jobs' array", f"Expected error message 'Request body must be JSON with a 'jobs' array' but got {error_message}"
    else:
        assert response.text.strip() == "Request body must be JSON with a 'jobs' array", f"Expected error message 'Request body must be JSON with a 'jobs' array' but got {response.text.strip()}"


test_post_jobs_missing_jobs_array()
