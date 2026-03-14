"""Proposal refinement for the WAT pipeline.

Takes the AI-generated proposal_draft and applies freelancer profile preferences
to produce a polished, ready-to-send proposal string.
"""

import re
import textwrap


# ---------------------------------------------------------------------------
# Deterministic refinement helpers
# ---------------------------------------------------------------------------

_GENERIC_GREETINGS = re.compile(
    r"^\s*(dear\s+(hiring\s+manager|client|sir|madam|team)[,.]?\s*|"
    r"hello[,.]?\s*|hi[,.]?\s*|greetings[,.]?\s*|"
    r"i\s+am\s+writing\s+to[^.]*\.\s*|"
    r"i\s+would\s+like\s+to\s+apply[^.]*\.\s*)",
    re.IGNORECASE | re.MULTILINE,
)


def _strip_generic_greeting(text: str) -> str:
    return _GENERIC_GREETINGS.sub("", text, count=1).lstrip()


def _apply_avoid_phrases(text: str, avoid_phrases: list[str]) -> str:
    """Replace avoided phrases with a neutral placeholder or remove them."""
    for phrase in avoid_phrases:
        # Replace case-insensitively; leave a single space so sentences stay intact
        pattern = re.compile(re.escape(phrase), re.IGNORECASE)
        text = pattern.sub("", text)
    # Clean up double spaces left behind
    text = re.sub(r"  +", " ", text)
    return text


def _ensure_next_step(text: str) -> str:
    """Ensure the proposal ends with a clear call-to-action/next step."""
    next_step_patterns = [
        r"\b(call|chat|discuss|connect|schedule|book|reach out|let.s talk|"
        r"next step|happy to|available|reach me|message me|drop me)\b",
    ]
    for pattern in next_step_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return text

    # No next step found — append a gentle CTA
    text = text.rstrip()
    if not text.endswith("."):
        text += "."
    text += "\n\nWould love to connect for a quick call to discuss the details — let me know what works for you."
    return text


def _wrap_paragraphs(text: str, width: int = 0) -> str:
    """Normalise paragraph spacing (strip internal extra blank lines)."""
    # Split on 2+ newlines, strip each paragraph, rejoin with double newline
    paragraphs = re.split(r"\n{2,}", text.strip())
    paragraphs = [p.strip() for p in paragraphs if p.strip()]
    if width > 0:
        paragraphs = [textwrap.fill(p, width=width) for p in paragraphs]
    return "\n\n".join(paragraphs)


def _apply_tone_adjustments(text: str, tone: str) -> str:
    """Light tone adjustments — keeps changes minimal and safe."""
    tone = (tone or "").lower()
    if "formal" in tone:
        text = text.replace(" I'd ", " I would ")
        text = text.replace(" I'll ", " I will ")
        text = text.replace(" can't ", " cannot ")
        text = text.replace(" won't ", " will not ")
        text = text.replace(" it's ", " it is ")
    elif "casual" in tone or "conversational" in tone:
        # Already conversational from Claude — nothing needed
        pass
    return text


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_proposal(
    ai_analysis: dict,
    job: dict,
    freelancer_profile: dict,
) -> str:
    """Refine the AI proposal draft into a polished, ready-to-send proposal.

    Applies freelancer profile preferences deterministically:
    - Strips generic greetings
    - Removes avoided phrases
    - Ensures a clear next step / CTA is present
    - Applies tone adjustments
    - Injects include_elements if missing

    Args:
        ai_analysis: Validated dict matching AI_OUTPUT_SCHEMA.
        job: Job object matching JOB_OBJECT_SCHEMA.
        freelancer_profile: Profile dict from load_freelancer_profile().

    Returns:
        Polished proposal string ready for copy-paste.
    """
    draft = ai_analysis.get("proposal_draft", "")
    if not draft:
        return ""

    fp = freelancer_profile or {}
    avoid_phrases: list[str] = fp.get("avoid_phrases", []) or []
    include_elements: list[str] = fp.get("include_elements", []) or []
    tone: str = fp.get("tone", "")
    proposal_style: str = fp.get("proposal_style", "")

    # Step 1 — strip generic greetings
    proposal = _strip_generic_greeting(draft)

    # Step 2 — remove avoided phrases
    if avoid_phrases:
        proposal = _apply_avoid_phrases(proposal, avoid_phrases)

    # Step 3 — tone adjustments
    if tone:
        proposal = _apply_tone_adjustments(proposal, tone)

    # Step 4 — ensure a next step / CTA exists
    proposal = _ensure_next_step(proposal)

    # Step 5 — inject required include_elements that are missing
    if include_elements:
        missing = [
            elem for elem in include_elements
            if elem.lower() not in proposal.lower()
        ]
        if missing:
            # Append them as a brief addendum paragraph
            addendum = "A few additional notes: " + " | ".join(missing)
            proposal = proposal.rstrip() + "\n\n" + addendum

    # Step 6 — normalise paragraph spacing
    proposal = _wrap_paragraphs(proposal)

    return proposal
