"""Job ledger — deduplication and state management for the WAT pipeline.

Persists to .tmp/job_ledger.json. Thread-safe via a module-level lock.
Statuses: new → notified → opened → applied → archived.
"""

import json
import logging
import threading
from datetime import datetime, timezone, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
LEDGER_PATH = PROJECT_ROOT / ".tmp" / "job_ledger.json"

VALID_STATUSES = {"new", "notified", "opened", "applied", "archived"}

_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load():
    """Load ledger from disk. Returns dict keyed by job id."""
    if not LEDGER_PATH.exists():
        return {}
    with open(LEDGER_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            logger.warning("Ledger file corrupted — starting fresh")
            return {}


def _save(data):
    """Persist ledger to disk atomically (write to temp then rename)."""
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = LEDGER_PATH.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    tmp_path.replace(LEDGER_PATH)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _today_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_new(job_id):
    """Return True if job_id has never been seen before."""
    with _lock:
        data = _load()
        return job_id not in data


def record(job, status="new", score=None):
    """Add a job to the ledger.

    Args:
        job: validated job dict (must have 'id').
        status: initial status string (default 'new').
        score: optional float relevance score.
    """
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Must be one of {VALID_STATUSES}")
    job_id = job["id"]
    with _lock:
        data = _load()
        if job_id in data:
            logger.debug("record() called for already-known job %s — skipping", job_id)
            return
        data[job_id] = {
            "job": job,
            "status": status,
            "score": score,
            "recorded_at": _now_iso(),
            "updated_at": _now_iso(),
            "date": _today_str(),
        }
        _save(data)
    logger.debug("Recorded job %s with status=%s score=%s", job_id, status, score)


def update_status(job_id, status):
    """Transition a job to a new status.

    Valid transitions: new→notified→opened→applied→archived.
    Any forward transition is accepted; backwards moves are also allowed
    (e.g. re-opening a notified job) to keep the system flexible.
    """
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Must be one of {VALID_STATUSES}")
    with _lock:
        data = _load()
        if job_id not in data:
            raise KeyError(f"Job '{job_id}' not found in ledger")
        data[job_id]["status"] = status
        data[job_id]["updated_at"] = _now_iso()
        _save(data)
    logger.debug("Updated job %s status → %s", job_id, status)


def update_ai_analysis(job_id, ai_analysis):
    """Attach AI analysis output to an existing ledger entry."""
    with _lock:
        data = _load()
        if job_id not in data:
            raise KeyError(f"Job '{job_id}' not found in ledger")
        data[job_id]["ai_analysis"] = ai_analysis
        data[job_id]["updated_at"] = _now_iso()
        _save(data)


def get_recent_matches(limit=20):
    """Return the most recent jobs that are matches (score present), newest first."""
    with _lock:
        data = _load()
    entries = [v for v in data.values() if v.get("score") is not None]
    entries.sort(key=lambda x: x.get("recorded_at", ""), reverse=True)
    result = []
    for entry in entries[:limit]:
        result.append({
            "job": entry["job"],
            "ai_analysis": entry.get("ai_analysis"),
            "score": entry["score"],
            "status": entry["status"],
        })
    return result


def get_stats_today():
    """Return counts for today's activity."""
    with _lock:
        data = _load()
    today = _today_str()
    today_entries = [v for v in data.values() if v.get("date") == today]
    matches_today = [v for v in today_entries if v.get("score") is not None]
    last_scan = None
    if today_entries:
        last_scan = max(v.get("recorded_at", "") for v in today_entries)
    return {
        "jobs_today": len(today_entries),
        "matches_today": len(matches_today),
        "last_scan": last_scan,
    }


def get_entry(job_id):
    """Return a ledger entry by job ID, or None if not found."""
    with _lock:
        data = _load()
        return data.get(job_id)


def purge_expired(days=30):
    """Remove ledger entries older than `days` days. Returns count removed."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    removed = 0
    with _lock:
        data = _load()
        to_delete = []
        for job_id, entry in data.items():
            recorded_str = entry.get("recorded_at", "")
            try:
                recorded_dt = datetime.fromisoformat(recorded_str)
                if recorded_dt < cutoff:
                    to_delete.append(job_id)
            except (ValueError, TypeError):
                pass
        for job_id in to_delete:
            del data[job_id]
            removed += 1
        if removed:
            _save(data)
    logger.info("Purged %d expired ledger entries (older than %d days)", removed, days)
    return removed
