import requests

BASE_URL = "http://localhost:8484"

def test_get_matches_with_corrupted_ledger():
    url = f"{BASE_URL}/matches"
    try:
        response = requests.get(url, timeout=30)
        assert response.status_code == 200, f"Expected status 200 but got {response.status_code}"
        data = response.json()
        assert isinstance(data, dict), "Response JSON is not an object"
        assert "matches" in data, "'matches' key is missing in response"
        assert "total" in data, "'total' key is missing in response"
        assert isinstance(data["matches"], list), "'matches' is not a list"
        assert isinstance(data["total"], int), "'total' is not an integer"
        assert data["total"] >= 0, "'total' is negative"
    except requests.RequestException as e:
        assert False, f"Request to /matches failed: {e}"
    except ValueError:
        assert False, "Response is not valid JSON"

test_get_matches_with_corrupted_ledger()