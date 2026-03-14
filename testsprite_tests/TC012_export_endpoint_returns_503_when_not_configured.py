import requests

def test_export_endpoint_returns_either_200_or_503():
    base_url = "http://localhost:8484"
    url = f"{base_url}/export"
    headers = {"Content-Type": "application/json"}
    timeout = 30

    try:
        response = requests.post(url, headers=headers, timeout=timeout)
    except requests.RequestException as e:
        assert False, f"Request to {url} failed: {e}"

    assert response.status_code in (200, 503), f"Expected status 200 or 503 but got {response.status_code}"

    try:
        json_resp = response.json()
    except ValueError:
        assert False, f"Response is not valid JSON: {response.text}"

    if response.status_code == 200:
        # Expect keys "exported" and "errors" both integers
        assert "exported" in json_resp, "Response JSON missing 'exported' key"
        assert "errors" in json_resp, "Response JSON missing 'errors' key"
        assert isinstance(json_resp["exported"], int), "'exported' should be int"
        assert isinstance(json_resp["errors"], int), "'errors' should be int"
    elif response.status_code == 503:
        # Expect error message containing "not configured"
        error_msg = None
        if isinstance(json_resp, dict):
            # Check common keys for error messages
            for key in ("error", "message", "detail"):
                if key in json_resp:
                    error_msg = str(json_resp[key])
                    break
            # fallback: check any string value
            if error_msg is None:
                for val in json_resp.values():
                    if isinstance(val, str):
                        error_msg = val
                        break
        if not error_msg:
            error_msg = ""
        assert "not configured" in error_msg.lower(), f"Error message does not indicate not configured: {error_msg}"

test_export_endpoint_returns_either_200_or_503()