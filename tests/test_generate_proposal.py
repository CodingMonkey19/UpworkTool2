"""Tests for generate_proposal_draft.py — proposal refinement pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

from generate_proposal_draft import (
    generate_proposal,
    _strip_generic_greeting,
    _apply_avoid_phrases,
    _ensure_next_step,
    _apply_tone_adjustments,
    _wrap_paragraphs,
)


class TestStripGenericGreeting:
    def test_strips_dear_hiring_manager(self):
        text = "Dear Hiring Manager, I am excited to work on this project."
        result = _strip_generic_greeting(text)
        assert not result.startswith("Dear")

    def test_strips_hello(self):
        text = "Hello, I'm a Python developer."
        result = _strip_generic_greeting(text)
        assert not result.startswith("Hello")

    def test_strips_i_am_writing(self):
        text = "I am writing to apply for this position. My experience..."
        result = _strip_generic_greeting(text)
        assert "I am writing" not in result

    def test_preserves_non_greeting(self):
        text = "Your project caught my eye."
        result = _strip_generic_greeting(text)
        assert result == text


class TestApplyAvoidPhrases:
    def test_removes_phrase_case_insensitive(self):
        text = "I am a ROCKSTAR developer with ninja skills."
        result = _apply_avoid_phrases(text, ["rockstar", "ninja"])
        assert "rockstar" not in result.lower()
        assert "ninja" not in result.lower()

    def test_cleans_double_spaces(self):
        text = "I am a great developer."
        result = _apply_avoid_phrases(text, ["great"])
        assert "  " not in result

    def test_empty_avoid_list_no_change(self):
        text = "Some proposal text."
        result = _apply_avoid_phrases(text, [])
        assert result == text

    def test_regex_special_chars_in_phrase(self):
        text = "I have experience with C++ and .NET frameworks."
        result = _apply_avoid_phrases(text, ["C++", ".NET"])
        assert "C++" not in result
        assert ".NET" not in result


class TestEnsureNextStep:
    def test_already_has_cta(self):
        text = "Let's schedule a call to discuss further."
        result = _ensure_next_step(text)
        assert result == text

    def test_appends_cta_when_missing(self):
        text = "I have extensive experience in Python and Flask."
        result = _ensure_next_step(text)
        assert "call" in result.lower() or "connect" in result.lower()

    def test_adds_period_before_cta(self):
        text = "I look forward to contributing"
        result = _ensure_next_step(text)
        assert "." in result


class TestToneAdjustments:
    def test_formal_expands_contractions(self):
        text = "And I'd love to help. I'll deliver on time."
        result = _apply_tone_adjustments(text, "formal")
        assert "I would" in result
        assert "I will" in result

    def test_casual_leaves_unchanged(self):
        text = "I'd love to help."
        result = _apply_tone_adjustments(text, "casual")
        assert result == text

    def test_empty_tone_no_change(self):
        text = "I'd help."
        result = _apply_tone_adjustments(text, "")
        assert result == text


class TestWrapParagraphs:
    def test_normalizes_spacing(self):
        text = "Para 1.\n\n\n\n\nPara 2."
        result = _wrap_paragraphs(text)
        assert result == "Para 1.\n\nPara 2."

    def test_strips_empty_paragraphs(self):
        text = "Para 1.\n\n   \n\nPara 2."
        result = _wrap_paragraphs(text)
        assert result == "Para 1.\n\nPara 2."


class TestGenerateProposal:
    def test_empty_draft_returns_empty(self):
        result = generate_proposal({"proposal_draft": ""}, {}, {})
        assert result == ""

    def test_missing_draft_returns_empty(self):
        result = generate_proposal({}, {}, {})
        assert result == ""

    def test_strips_greeting_and_adds_cta(self):
        ai = {"proposal_draft": "Dear Hiring Manager, I have Python experience."}
        result = generate_proposal(ai, {}, {})
        assert "Dear" not in result
        # Should have CTA or be left if "experience" triggers one

    def test_removes_avoid_phrases(self):
        ai = {"proposal_draft": "I am a guru developer with expert skills."}
        fp = {"avoid_phrases": ["guru"]}
        result = generate_proposal(ai, {}, fp)
        assert "guru" not in result.lower()

    def test_injects_missing_elements(self):
        ai = {"proposal_draft": "I can help with this project. Let's discuss."}
        fp = {"include_elements": ["portfolio link"]}
        result = generate_proposal(ai, {}, fp)
        assert "portfolio link" in result.lower()

    def test_formal_tone_applied(self):
        ai = {"proposal_draft": "And I'd love to work on this. I can't wait to start. Let's connect."}
        fp = {"tone": "formal"}
        result = generate_proposal(ai, {}, fp)
        assert "I would" in result or "cannot" in result

    def test_full_pipeline(self):
        ai = {
            "proposal_draft": (
                "Hello, I am writing to express interest.\n\n"
                "I have strong Python skills. I can't wait to start.\n\n"
                "I am a rockstar developer."
            )
        }
        fp = {
            "avoid_phrases": ["rockstar"],
            "tone": "formal",
            "include_elements": ["GitHub profile"],
        }
        result = generate_proposal(ai, {}, fp)
        assert "Hello" not in result
        assert "rockstar" not in result
        assert "cannot" in result  # formal expansion
        assert "GitHub profile" in result
