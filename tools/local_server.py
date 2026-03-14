"""WAT Pipeline — Local Flask server.

Receives job batches from the Chrome extension, runs the full pipeline
(validate → deduplicate → filter → score → AI analysis → notify),
and exposes match/status endpoints.

Binds to 127.0.0.1 only (never 0.0.0.0) for security.
"""

import logging
import sys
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
    from analyze_job_ai import analyze_job_ai
    _AI_AVAILABLE = True
except ImportError:
    _AI_AVAILABLE = False

try:
    from notify_desktop import notify_desktop
    _NOTIFY_AVAILABLE = True
except ImportError:
    _NOTIFY_AVAILABLE = False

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
        return jsonify({"error": str(exc)}), 500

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
                notify_desktop(job, match.get("ai_analysis"))
                job_ledger.update_status(job["id"], "notified")
            except Exception as exc:
                logger.error("Notification failed for job %s: %s", job["id"], exc)

    # 9. Build response
    response_matches = []
    for match in new_matches:
        response_matches.append({
            "id": match["job"]["id"],
            "score": match["score"],
            "notification_sent": _NOTIFY_AVAILABLE,
        })

    return jsonify({
        "new_matches": response_matches,
        "duplicates_skipped": duplicates_skipped,
    })


# ---------------------------------------------------------------------------
# GET /matches
# ---------------------------------------------------------------------------

@app.route("/matches", methods=["GET"])
def get_matches():
    """Return the most recent matched jobs with AI analysis and scores."""
    try:
        matches = job_ledger.get_recent_matches(limit=20)
    except Exception as exc:
        logger.error("Failed to load matches: %s", exc)
        return jsonify({"error": "Could not load matches"}), 500
    return jsonify({"matches": matches})


# ---------------------------------------------------------------------------
# GET /status
# ---------------------------------------------------------------------------

@app.route("/status", methods=["GET"])
def get_status():
    """Return today's pipeline activity counts."""
    try:
        stats = job_ledger.get_stats_today()
    except Exception as exc:
        logger.error("Failed to load stats: %s", exc)
        return jsonify({"error": "Could not load status"}), 500
    return jsonify(stats)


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
