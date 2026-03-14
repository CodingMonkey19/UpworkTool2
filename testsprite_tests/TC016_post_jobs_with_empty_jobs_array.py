import requests

BASE_URL = "http://localhost:8484"

def test_post_jobs_with_empty_jobs_array():
    url = f"{BASE_URL}/jobs"
    headers = {"Content-Type": "application/json"}
    payload = {"jobs": []}

    response = requests.post(url, json=payload, headers=headers, timeout=30)
    assert response.status_code == 200, f"Unexpected status code: {response.status_code}"
    data = response.json()
    assert "new_matches" in data, "Missing 'new_matches' in response"
    assert isinstance(data["new_matches"], list), "'new_matches' is not a list"
    assert data["new_matches"] == [], "'new_matches' is not an empty list"
    assert "duplicates_skipped" in data, "Missing 'duplicates_skipped' in response"
    assert data["duplicates_skipped"] == 0, "'duplicates_skipped' is not 0"
    # Ensure 'filtered_out' and 'processed_at' NOT present in response per spec
    assert "filtered_out" not in data, "'filtered_out' should not be present in response"
    assert "processed_at" not in data, "'processed_at' should not be present in response"

test_post_jobs_with_empty_jobs_array()