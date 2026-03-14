"""Desktop notification tool for the WAT pipeline.

Sends system desktop notifications for high-scoring jobs via plyer.
Throttles to a maximum of 5 notifications per minute to prevent spam.
Falls back gracefully if plyer is unavailable.
"""

import logging
import time
from collections import deque

logger = logging.getLogger(__name__)

# Throttle: max notifications per rolling window
_MAX_PER_MINUTE = 5
_WINDOW_SECONDS = 60
_sent_timestamps: deque = deque()

try:
    from plyer import notification as _plyer_notification
    _PLYER_AVAILABLE = True
except ImportError:
    _plyer_notification = None
    _PLYER_AVAILABLE = False
    logger.warning("plyer not available — desktop notifications disabled")


def _is_throttled() -> bool:
    """Return True if we've hit the rate limit for this rolling window."""
    now = time.monotonic()
    cutoff = now - _WINDOW_SECONDS
    while _sent_timestamps and _sent_timestamps[0] < cutoff:
        _sent_timestamps.popleft()
    return len(_sent_timestamps) >= _MAX_PER_MINUTE


def _record_send() -> None:
    _sent_timestamps.append(time.monotonic())


def _format_budget(job: dict) -> str:
    budget = job.get("budget") or {}
    btype = budget.get("type", "")
    if btype == "FIXED":
        amount = budget.get("amount")
        if amount is not None:
            return f"Fixed ${amount:,.0f}"
        return "Fixed (TBD)"
    elif btype == "HOURLY":
        lo = budget.get("minHourly")
        hi = budget.get("maxHourly")
        if lo is not None and hi is not None:
            return f"Hourly ${lo:.0f}-${hi:.0f}/hr"
        if lo is not None:
            return f"Hourly ${lo:.0f}+/hr"
        return "Hourly (TBD)"
    return "Budget TBD"


def notify(job: dict, score: float) -> bool:
    """Send a desktop notification for a matching job.

    Args:
        job: Job object dict (must have at least 'id' and 'title').
        score: Relevance score 0.0–1.0 from score_jobs.py.

    Returns:
        True if notification was sent, False if skipped (throttled/unavailable).
    """
    if not _PLYER_AVAILABLE:
        logger.debug("Desktop notify skipped: plyer unavailable (job %s)", job.get("id"))
        return False

    if _is_throttled():
        logger.warning(
            "Desktop notify throttled (%d sent in last %ds) — skipping job %s",
            len(_sent_timestamps),
            _WINDOW_SECONDS,
            job.get("id"),
        )
        return False

    title = job.get("title", "New Upwork Match")
    budget_str = _format_budget(job)
    score_pct = int(score * 100)

    # Notification title: truncate to avoid OS truncation
    notif_title = f"WAT Match [{score_pct}%]"
    notif_message = f"{title[:80]}\n{budget_str}"

    try:
        _plyer_notification.notify(
            title=notif_title,
            message=notif_message,
            app_name="Upwork WAT",
            timeout=8,
        )
        _record_send()
        logger.info("Desktop notification sent for job %s (score=%d%%)", job.get("id"), score_pct)
        return True
    except Exception as exc:
        logger.error("Desktop notification failed for job %s: %s", job.get("id"), exc)
        return False
