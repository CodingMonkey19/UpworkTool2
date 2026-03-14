"""Tests for upwork_url_builder.py — URL construction."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

from upwork_url_builder import build_job_url, build_search_url


class TestBuildJobUrl:
    def test_with_job_id(self):
        url = build_job_url("~01234567890abcdef0")
        assert url == "https://www.upwork.com/jobs/~01234567890abcdef0"

    def test_with_ciphertext(self):
        url = build_job_url("~01234", ciphertext="abc-xyz-123")
        assert "abc-xyz-123" in url
        assert "~01234" not in url

    def test_url_encodes_special_chars(self):
        url = build_job_url("job with spaces")
        assert "job%20with%20spaces" in url

    def test_tilde_preserved(self):
        url = build_job_url("~abc123")
        assert "~abc123" in url


class TestBuildSearchUrl:
    def test_basic_keyword(self):
        url = build_search_url("python developer")
        assert "q=python+developer" in url
        assert "sort=recency" in url

    def test_keyword_list(self):
        url = build_search_url(["python", "flask", "api"])
        assert "q=python+flask+api" in url

    def test_empty_keyword(self):
        url = build_search_url("")
        assert "q=" in url

    def test_with_budget_filters(self):
        url = build_search_url("test", {"budget_min": 500, "budget_max": 5000})
        assert "budget_min=500" in url
        assert "budget_max=5000" in url

    def test_with_experience_levels(self):
        url = build_search_url("test", {"experience_level": [1, 3]})
        assert "experience_level=1%2C3" in url or "experience_level=1,3" in url

    def test_with_payment_verified(self):
        url = build_search_url("test", {"payment_verified": True})
        assert "payment_verified=1" in url

    def test_with_location_countries(self):
        url = build_search_url("test", {"location_countries": ["US", "UK"]})
        assert "US" in url and "UK" in url

    def test_custom_sort(self):
        url = build_search_url("test", {"sort": "relevance"})
        assert "sort=relevance" in url

    def test_pagination(self):
        url = build_search_url("test", {"page": 2, "per_page": 50})
        assert "page=2" in url
        assert "per_page=50" in url
