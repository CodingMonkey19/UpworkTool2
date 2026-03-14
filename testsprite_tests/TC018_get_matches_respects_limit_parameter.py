import requests

BASE_URL = "http://localhost:8484"
TIMEOUT = 30


def test_get_matches_respects_limit_parameter():
    url_matches = f"{BASE_URL}/matches"
    params = {"limit": 1}
    try:
        response = requests.get(url_matches, params=params, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as e:
        assert False, f"Request to GET /matches?limit=1 failed: {e}"

    data = response.json()
    assert "matches" in data, "Response missing 'matches' field"
    assert isinstance(data["matches"], list), "'matches' is not a list"
    assert len(data["matches"]) <= 1, f"Returned {len(data['matches'])} matches, expected at most 1"


test_get_matches_respects_limit_parameter()