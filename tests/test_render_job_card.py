"""Tests for render_job_card.py — plain-text and HTML rendering."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

from render_job_card import render_text, render_html, _fmt_budget, _fmt_client_location, _fmt_stars


class TestFmtBudget:
    def test_fixed_with_amount(self):
        assert "$1,000" in _fmt_budget({"type": "FIXED", "amount": 1000})

    def test_fixed_no_amount(self):
        assert "TBD" in _fmt_budget({"type": "FIXED"})

    def test_hourly_range(self):
        result = _fmt_budget({"type": "HOURLY", "minHourly": 30, "maxHourly": 60})
        assert "$30" in result and "$60" in result

    def test_hourly_min_only(self):
        result = _fmt_budget({"type": "HOURLY", "minHourly": 25})
        assert "$25" in result

    def test_no_budget(self):
        assert _fmt_budget(None) == "N/A"
        assert _fmt_budget({}) == "N/A"


class TestFmtClientLocation:
    def test_city_and_country(self):
        client = {"location": {"city": "London", "country": "UK"}}
        assert _fmt_client_location(client) == "London, UK"

    def test_country_only(self):
        client = {"location": {"country": "US"}}
        assert _fmt_client_location(client) == "US"

    def test_no_location(self):
        assert _fmt_client_location({}) == "Unknown"
        assert _fmt_client_location(None) == "Unknown"


class TestFmtStars:
    def test_with_feedback_and_reviews(self):
        result = _fmt_stars(4.8, 20)
        assert "4.8" in result and "20" in result

    def test_with_feedback_no_reviews(self):
        result = _fmt_stars(4.5, None)
        assert "4.5" in result

    def test_no_feedback(self):
        assert _fmt_stars(None, None) == "No rating"


class TestRenderText:
    def _make_job(self):
        return {
            "title": "Python Developer",
            "budget": {"type": "FIXED", "amount": 2000},
            "experienceLevel": "Intermediate",
            "proposalCount": 5,
            "skills": ["Python", "Flask"],
            "url": "https://upwork.com/jobs/123",
            "client": {
                "totalSpent": 10000,
                "totalFeedback": 4.5,
                "totalReviews": 15,
                "totalHires": 10,
                "paymentVerified": True,
                "location": {"city": "NYC", "country": "US"},
            },
        }

    def _make_ai(self):
        return {
            "opportunity_summary": "Great opportunity for a Python expert.",
            "likely_pain_points": ["Tight deadline", "Complex API"],
            "client_cares_most_about": "Reliable delivery",
            "urgency_level": "High",
            "ideal_freelancer_type": "Senior Python dev",
            "proposal_hook": "I solved this exact problem before.",
            "suggested_talking_points": ["Ask about timeline"],
            "likely_objections": ["Budget too low. Rebuttal: Value."],
            "proposal_draft": "I can help.\n\nHere is my plan.",
        }

    def test_contains_title(self):
        text = render_text(self._make_job(), self._make_ai())
        assert "Python Developer" in text

    def test_contains_budget(self):
        text = render_text(self._make_job(), self._make_ai())
        assert "$2,000" in text

    def test_contains_client_info(self):
        text = render_text(self._make_job(), self._make_ai())
        assert "$10,000" in text
        assert "Verified" in text

    def test_contains_ai_summary(self):
        text = render_text(self._make_job(), self._make_ai())
        assert "Great opportunity" in text

    def test_contains_proposal_draft(self):
        text = render_text(self._make_job(), self._make_ai())
        assert "I can help" in text

    def test_missing_client_data(self):
        job = {"title": "Test", "client": {}}
        ai = self._make_ai()
        text = render_text(job, ai)
        assert "Unknown" in text


class TestRenderHtml:
    def _make_job(self):
        return {
            "title": "React Developer",
            "budget": {"type": "HOURLY", "minHourly": 40, "maxHourly": 80},
            "experienceLevel": "Expert",
            "proposalCount": 3,
            "skills": ["React", "TypeScript"],
            "url": "https://upwork.com/jobs/456",
            "client": {
                "totalSpent": 50000,
                "totalFeedback": 4.9,
                "totalReviews": 30,
                "totalHires": 25,
                "paymentVerified": True,
            },
        }

    def _make_ai(self):
        return {
            "opportunity_summary": "Exciting React project.",
            "likely_pain_points": ["Legacy codebase"],
            "client_cares_most_about": "Clean code",
            "urgency_level": "Medium",
            "ideal_freelancer_type": "React specialist",
            "proposal_hook": "I refactored a similar app.",
            "suggested_talking_points": ["Architecture plan"],
            "likely_objections": ["Timeline concern. Rebuttal: Fast."],
            "proposal_draft": "Here is my approach.",
        }

    def test_is_valid_html(self):
        html = render_html(self._make_job(), self._make_ai())
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html

    def test_html_escapes_title(self):
        job = self._make_job()
        job["title"] = "Test <script>alert('xss')</script>"
        html = render_html(job, self._make_ai())
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_contains_skills(self):
        html = render_html(self._make_job(), self._make_ai())
        assert "React" in html
        assert "TypeScript" in html

    def test_contains_urgency_badge(self):
        html = render_html(self._make_job(), self._make_ai())
        assert "badge-medium" in html
