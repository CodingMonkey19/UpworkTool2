"""Telegram notification tool for the WAT pipeline.

Sends formatted job intel cards to a Telegram chat via the Bot API.
Uses TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from environment.
Skips silently if not configured. Retries once on transient network errors.
"""

import logging
import time

import requests

from load_config import get_env

logger = logging.getLogger(__name__)

_TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
_TIMEOUT = 10
_RETRY_DELAY = 2


def _is_configured() -> bool:
    token = get_env("TELEGRAM_BOT_TOKEN")
    chat_id = get_env("TELEGRAM_CHAT_ID")
    return bool(token and chat_id)


def _format_budget(job: dict) -> str:
    budget = job.get("budget") or {}
    btype = budget.get("type", "")
    if btype == "FIXED":
        amount = budget.get("amount")
        return f"Fixed ${amount:,.0f}" if amount is not None else "Fixed (TBD)"
    elif btype == "HOURLY":
        lo = budget.get("minHourly")
        hi = budget.get("maxHourly")
        if lo is not None and hi is not None:
            return f"Hourly ${lo:.0f}–${hi:.0f}/hr"
        if lo is not None:
            return f"Hourly ${lo:.0f}+/hr"
        return "Hourly (TBD)"
    return "Budget TBD"


def _format_client(job: dict) -> str:
    client = job.get("client") or {}
    parts = []
    spent = client.get("totalSpent")
    if spent is not None:
        parts.append(f"${spent:,.0f} spent")
    feedback = client.get("totalFeedback")
    reviews = client.get("totalReviews")
    if feedback is not None and reviews is not None:
        parts.append(f"{feedback:.1f}★ ({reviews} reviews)")
    verified = client.get("paymentVerified")
    if verified is True:
        parts.append("Payment verified")
    elif verified is False:
        parts.append("Payment unverified")
    loc = client.get("location") or {}
    country = loc.get("country")
    if country:
        parts.append(country)
    return " · ".join(parts) if parts else "Unknown client"


def _build_message(job: dict, ai_analysis: dict | None) -> str:
    title = job.get("title", "Untitled Job")
    budget_str = _format_budget(job)
    client_str = _format_client(job)
    proposals = job.get("proposalCount")
    exp = job.get("experienceLevel") or "Not specified"
    skills = job.get("skills") or []
    url = job.get("url") or ""

    proposals_str = str(proposals) if proposals is not None else "?"

    lines = [
        f"*New Upwork Match*",
        f"",
        f"*{_escape_md(title)}*",
        f"",
        f"*Budget:* {_escape_md(budget_str)}",
        f"*Level:* {_escape_md(exp)}",
        f"*Proposals:* {proposals_str}",
        f"*Client:* {_escape_md(client_str)}",
    ]

    if skills:
        skills_str = ", ".join(skills[:8])
        lines.append(f"*Skills:* {_escape_md(skills_str)}")

    if ai_analysis:
        summary = ai_analysis.get("opportunity_summary", "")
        hook = ai_analysis.get("proposal_hook", "")
        urgency = ai_analysis.get("urgency_level", "")
        if summary:
            lines += ["", f"*AI Summary:* {_escape_md(summary)}"]
        if urgency:
            lines.append(f"*Urgency:* {_escape_md(urgency)}")
        if hook:
            lines += ["", f"*Proposal Hook:* _{_escape_md(hook)}_"]

    if url:
        lines += ["", f"[View Job]({url})"]

    return "\n".join(lines)


def _escape_md(text: str) -> str:
    """Escape Telegram MarkdownV1 special characters."""
    for ch in ["_", "*", "`", "["]:
        text = text.replace(ch, f"\\{ch}")
    return text


def _send_request(token: str, chat_id: str, text: str) -> bool:
    url = _TELEGRAM_API.format(token=token)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }
    for attempt in range(2):
        try:
            resp = requests.post(url, json=payload, timeout=_TIMEOUT)
            if resp.ok:
                return True
            logger.warning(
                "Telegram API returned %d on attempt %d: %s",
                resp.status_code,
                attempt + 1,
                resp.text[:200],
            )
        except requests.RequestException as exc:
            logger.warning("Telegram request error on attempt %d: %s", attempt + 1, exc)
        if attempt == 0:
            time.sleep(_RETRY_DELAY)
    return False


def notify(job: dict, ai_analysis: dict | None = None) -> bool:
    """Send a formatted Telegram message for a matching job.

    Args:
        job: Job object dict.
        ai_analysis: Optional AI analysis dict (from analyze_job_ai.py output).

    Returns:
        True if message was sent, False if skipped or failed.
    """
    if not _is_configured():
        logger.debug("Telegram notify skipped: TELEGRAM_BOT_TOKEN/CHAT_ID not configured")
        return False

    token = get_env("TELEGRAM_BOT_TOKEN")
    chat_id = get_env("TELEGRAM_CHAT_ID")

    text = _build_message(job, ai_analysis)
    success = _send_request(token, chat_id, text)

    if success:
        logger.info("Telegram notification sent for job %s", job.get("id"))
    else:
        logger.error("Telegram notification failed for job %s", job.get("id"))

    return success
