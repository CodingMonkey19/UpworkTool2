import requests

BASE_URL = "http://localhost:8484"
TIMEOUT = 30

def test_patch_job_status_for_nonexistent_job():
    job_id = "nonexistent-job-xyz-999"
    url = f"{BASE_URL}/jobs/{job_id}/status"
    payload = {"status": "applied"}
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.patch(url, json=payload, headers=headers, timeout=TIMEOUT)
        assert response.status_code == 404, f"Expected status 404 but got {response.status_code}"
        json_resp = response.json()
        assert "error" in json_resp or "message" in json_resp, "Expected error message in response"
        err_msg = json_resp.get("error", "") or json_resp.get("message", "")
        assert "not found" in err_msg.lower(), f"Expected 'not found' in error message but got: {err_msg}"
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

test_patch_job_status_for_nonexistent_job()