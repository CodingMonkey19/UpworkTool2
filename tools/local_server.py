"""WAT Pipeline — Local Flask server.

Receives job batches from the Chrome extension, runs the full pipeline
(validate → deduplicate → filter → score → AI analysis → notify),
and exposes match/status endpoints.

Binds to 127.0.0.1 only (never 0.0.0.0) for security.
"""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure tools/ is on the path when run directly
sys.path.insert(0, str(Path(__file__).parent))

from flask import Flask, request, jsonify
from flask_cors import CORS
from jsonschema import ValidationError

from load_config import get_server_config, get_pipeline_config, load_search_profiles, load_freelancer_profile
from schema_validator import validate_job_batch
from filter_jobs import filter_jobs
from score_jobs import score_jobs
import job_ledger

# ---------------------------------------------------------------------------
# Optional integrations — imported conditionally so the server runs even when
# the AI Engineer / Infra & QA tools are not yet built.
# ---------------------------------------------------------------------------

try:
    from analyze_job_ai import analyze_job as analyze_job_ai
    _AI_AVAILABLE = True
except ImportError:
    _AI_AVAILABLE = False

try:
    from notify_desktop import notify as notify_desktop
    _NOTIFY_AVAILABLE = True
except ImportError:
    _NOTIFY_AVAILABLE = False

try:
    from export_to_sheets import export_job
    _EXPORT_AVAILABLE = True
except ImportError:
    _EXPORT_AVAILABLE = False

try:
    from notify_telegram import notify as notify_telegram
    _TELEGRAM_AVAILABLE = True
except ImportError:
    _TELEGRAM_AVAILABLE = False

try:
    from notify_email import send_email as notify_email
    _EMAIL_AVAILABLE = True
except ImportError:
    _EMAIL_AVAILABLE = False

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("wat.server")

# ---------------------------------------------------------------------------
# Flask app
# ---------------------------------------------------------------------------

app = Flask(__name__)

# Allow requests only from the Chrome extension origin (and localhost for dev)
CORS(app, resources={
    r"/*": {
        "origins": [
            "chrome-extension://*",
            "http://127.0.0.1:8484",
            "http://localhost:8484",
        ]
    }
})


# ---------------------------------------------------------------------------
# POST /jobs
# ---------------------------------------------------------------------------

@app.route("/jobs", methods=["POST"])
def post_jobs():
    """Receive a batch of jobs from the Chrome extension and run the pipeline."""
    payload = request.get_json(silent=True)
    if not payload or "jobs" not in payload:
        return jsonify({"error": "Request body must be JSON with a 'jobs' array"}), 400

    raw_jobs = payload["jobs"]

    # 1. Validate schema
    try:
        validate_job_batch(raw_jobs)
    except ValidationError as exc:
        logger.warning("Batch validation failed: %s", exc.message)
        return jsonify({"error": f"Schema validation failed: {exc.message}"}), 422

    # 2. Deduplicate — keep only jobs the ledger hasn't seen before
    new_jobs = [j for j in raw_jobs if job_ledger.is_new(j["id"])]
    duplicates_skipped = len(raw_jobs) - len(new_jobs)
    logger.info("Received %d jobs — %d new, %d duplicates skipped", len(raw_jobs), len(new_jobs), duplicates_skipped)

    if not new_jobs:
        return jsonify({"new_matches": [], "duplicates_skipped": duplicates_skipped})

    # 3. Load profiles + freelancer profile (reload each cycle so edits take effect live)
    try:
        profiles = load_search_profiles()
        freelancer = load_freelancer_profile()
    except FileNotFoundError as exc:
        logger.error("Config not found: %s", exc)
        return jsonify({"error": "Configuration file missing. Check server setup."}), 500

    pipeline_cfg = get_pipeline_config()
    score_threshold = pipeline_cfg["relevance_score_threshold"]
    max_ai = pipeline_cfg["max_ai_analyses_per_cycle"]

    # 4. Hard filter
    filtered = filter_jobs(new_jobs, profiles)
    logger.info("%d jobs passed hard filters", len(filtered))

    # 5. Score
    scored = score_jobs(filtered, freelancer)

    # 6. Record all scored jobs above threshold in the ledger
    new_matches = []
    for item in scored:
        job = item["job"]
        sc = item["score"]
        if sc < score_threshold:
            logger.debug("Job %s score %.3f below threshold %.2f — not recorded as match", job["id"], sc, score_threshold)
            job_ledger.record(job, status="new", score=None)
            continue
        job_ledger.record(job, status="new", score=sc)
        new_matches.append({"job": job, "score": sc})

    logger.info("%d jobs above score threshold %.2f", len(new_matches), score_threshold)

    # 7. AI analysis for top N matches
    if _AI_AVAILABLE and new_matches:
        top_n = new_matches[:max_ai]
        for match in top_n:
            job = match["job"]
            try:
                analysis = analyze_job_ai(job, freelancer)
                job_ledger.update_ai_analysis(job["id"], analysis)
                match["ai_analysis"] = analysis
                logger.info("AI analysis complete for job %s", job["id"])
            except Exception as exc:
                logger.error("AI analysis failed for job %s: %s", job["id"], exc)

    # 8. Notify for each match
    if _NOTIFY_AVAILABLE:
        for match in new_matches:
            job = match["job"]
            try:
                notify_desktop(job, match["score"])
                job_ledger.update_status(job["id"], "notified")
            except Exception as exc:
                logger.error("Notification failed for job %s: %s", job["id"], exc)

    # 8b. Telegram notification
    if _TELEGRAM_AVAILABLE:
        for match in new_matches:
            try:
                notify_telegram(match["job"], match.get("ai_analysis"))
            except Exception as exc:
                logger.error("Telegram notification failed for job %s: %s", match["job"]["id"], exc)

    # 8c. Email notification
    if _EMAIL_AVAILABLE:
        for match in new_matches:
            try:
                notify_email(match["job"], match.get("ai_analysis"))
            except Exception as exc:
                logger.error("Email notification failed for job %s: %s", match["job"]["id"], exc)

    # 9. Build response
    response_matches = []
    for match in new_matches:
        response_matches.append({
            "id": match["job"]["id"],
            "score": match["score"],
            "notification_sent": _NOTIFY_AVAILABLE,
        })

    filtered_out = len(new_jobs) - len(filtered)

    return jsonify({
        "new_matches": response_matches,
        "filtered_out": filtered_out,
        "duplicates_skipped": duplicates_skipped,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    })


# ---------------------------------------------------------------------------
# GET /matches
# ---------------------------------------------------------------------------

@app.route("/matches", methods=["GET"])
def get_matches():
    """Return the most recent matched jobs with AI analysis and scores."""
    limit = request.args.get("limit", 20, type=int)
    status_filter = request.args.get("status")
    try:
        matches = job_ledger.get_recent_matches(limit=limit)
        if status_filter:
            matches = [m for m in matches if m.get("status") == status_filter]
    except Exception as exc:
        logger.error("Failed to load matches: %s", exc)
        return jsonify({"error": "Could not load matches"}), 500
    return jsonify({"matches": matches, "total": len(matches)})


# ---------------------------------------------------------------------------
# GET /status
# ---------------------------------------------------------------------------

@app.route("/status", methods=["GET"])
def get_status():
    """Return today's pipeline activity counts."""
    try:
        stats = job_ledger.get_stats_today()
        stats["status"] = "running"
    except Exception as exc:
        logger.error("Failed to load stats: %s", exc)
        return jsonify({"error": "Could not load status"}), 500
    return jsonify(stats)


# ---------------------------------------------------------------------------
# PATCH /jobs/<job_id>/status
# ---------------------------------------------------------------------------

@app.route("/jobs/<job_id>/status", methods=["PATCH"])
def patch_job_status(job_id):
    """Update a job's lifecycle status."""
    payload = request.get_json(silent=True)
    if not payload or "status" not in payload:
        return jsonify({"error": "Request body must include 'status'"}), 400

    new_status = payload["status"]
    if new_status not in {"new", "notified", "opened", "applied", "archived"}:
        return jsonify({"error": f"Invalid status. Must be one of: new, notified, opened, applied, archived"}), 400
    try:
        old_entry = job_ledger.get_entry(job_id)
        if not old_entry:
            return jsonify({"error": f"Job '{job_id}' not found"}), 404
        previous_status = old_entry.get("status", "unknown")
        job_ledger.update_status(job_id, new_status)
        return jsonify({
            "job_id": job_id,
            "previous_status": previous_status,
            "new_status": new_status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except KeyError as exc:
        return jsonify({"error": str(exc)}), 404


# ---------------------------------------------------------------------------
# POST /export
# ---------------------------------------------------------------------------

@app.route("/export", methods=["POST"])
def post_export():
    """Export all non-archived jobs to Google Sheets."""
    if not _EXPORT_AVAILABLE:
        return jsonify({"error": "Google Sheets export not configured"}), 503

    try:
        matches = job_ledger.get_recent_matches(limit=1000)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    exported = 0
    errors = 0
    for match in matches:
        if match.get("status") == "archived":
            continue
        try:
            success = export_job(match["job"], match.get("ai_analysis"), match.get("score", 0.0))
            if success:
                exported += 1
        except Exception:
            errors += 1

    return jsonify({"exported": exported, "errors": errors})


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    server_cfg = get_server_config()
    host = server_cfg["host"]
    port = server_cfg["port"]
    logger.info("Starting WAT pipeline server on %s:%d", host, port)
    logger.info("AI analysis: %s | Desktop notifications: %s", _AI_AVAILABLE, _NOTIFY_AVAILABLE)

    # Purge old entries on startup
    removed = job_ledger.purge_expired(days=30)
    if removed:
        logger.info("Purged %d expired ledger entries", removed)

    app.run(host=host, port=port, debug=False)
