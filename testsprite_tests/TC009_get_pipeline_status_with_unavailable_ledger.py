import requests

BASE_URL = "http://localhost:8484"

def test_get_pipeline_status_with_unavailable_ledger():
    url = f"{BASE_URL}/status"
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"

    data = response.json()
    expected_keys = {"status", "jobs_today", "matches_today", "last_scan"}
    assert expected_keys.issubset(data.keys()), f"Response missing keys: {expected_keys - data.keys()}"

    assert data["status"] == "running", f"Expected status 'running', got {data['status']}"
    assert isinstance(data["jobs_today"], int), f"Expected jobs_today to be int, got {type(data['jobs_today'])}"
    assert isinstance(data["matches_today"], int), f"Expected matches_today to be int, got {type(data['matches_today'])}"
    assert data["last_scan"] is None or isinstance(data["last_scan"], str), f"Expected last_scan to be null or ISO datetime string, got {data['last_scan']}"

test_get_pipeline_status_with_unavailable_ledger()