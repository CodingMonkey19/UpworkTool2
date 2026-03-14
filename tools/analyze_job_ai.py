"""LLM-powered job analysis for the WAT pipeline.

Calls OpenAI API with structured prompts and validates JSON output against
AI_OUTPUT_SCHEMA. Caches results to avoid redundant API calls.
"""

import json
import logging
import time
from pathlib import Path

from openai import OpenAI, APIError, APIStatusError

from load_config import get_env
from schema_validator import validate_ai_output
from build_ai_prompt import build_prompt

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
CACHE_DIR = PROJECT_ROOT / ".tmp" / "ai_cache"

MODEL = "gpt-4o"
MAX_TOKENS = 2048
MAX_RETRIES = 3


def _get_cache_path(job_id: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{job_id}.json"


def _load_cache(job_id: str) -> dict | None:
    path = _get_cache_path(job_id)
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            logger.debug("Cache hit for job %s", job_id)
            return data
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("Cache read failed for job %s: %s", job_id, e)
    return None


def _save_cache(job_id: str, analysis: dict) -> None:
    path = _get_cache_path(job_id)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
        logger.debug("Cached analysis for job %s", job_id)
    except OSError as e:
        logger.warning("Cache write failed for job %s: %s", job_id, e)


def _extract_json(text: str) -> dict:
    """Extract JSON from LLM response text.

    Handles cases where the model wraps the JSON in markdown fences despite
    instructions not to.
    """
    text = text.strip()

    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        # Remove opening fence (```json or ```)
        lines = lines[1:]
        # Remove closing fence
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    return json.loads(text)


def analyze_job(job: dict, freelancer_profile: dict) -> dict | None:
    """Analyse a job using the OpenAI API.

    Checks the cache first. On cache miss, calls the API with up to MAX_RETRIES
    attempts on malformed JSON. Validates the result against AI_OUTPUT_SCHEMA.

    Args:
        job: Job object matching JOB_OBJECT_SCHEMA.
        freelancer_profile: Profile dict from load_freelancer_profile().

    Returns:
        Validated dict matching AI_OUTPUT_SCHEMA, or None on unrecoverable error.
    """
    job_id = job.get("id", "unknown")

    # --- Cache check ---
    cached = _load_cache(job_id)
    if cached is not None:
        return cached

    # --- Build prompts ---
    try:
        system_prompt, user_prompt = build_prompt(job, freelancer_profile)
    except Exception as e:
        logger.error("Prompt construction failed for job %s: %s", job_id, e)
        return None

    # --- API client ---
    try:
        api_key = get_env("OPENAI_API_KEY", required=True)
    except EnvironmentError as e:
        logger.error("Cannot analyse job %s: %s", job_id, e)
        return None

    client = OpenAI(api_key=api_key)

    last_error: str | None = None
    retry_suffix = ""

    for attempt in range(1, MAX_RETRIES + 1):
        messages = [{"role": "user", "content": user_prompt + retry_suffix}]

        try:
            response = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *messages,
                ],
            )
        except APIStatusError as e:
            logger.error(
                "API status error on attempt %d for job %s: %s %s",
                attempt,
                job_id,
                e.status_code,
                e.message,
            )
            # Don't retry on auth / rate-limit / quota errors — they won't self-resolve
            if e.status_code in (401, 403, 429):
                return None
            last_error = str(e)
            time.sleep(2 ** attempt)
            continue
        except APIError as e:
            logger.error(
                "API error on attempt %d for job %s: %s", attempt, job_id, e
            )
            last_error = str(e)
            time.sleep(2 ** attempt)
            continue

        raw_text = response.choices[0].message.content if response.choices else ""

        # --- Parse JSON ---
        try:
            parsed = _extract_json(raw_text)
        except json.JSONDecodeError as e:
            last_error = f"JSON parse error: {e}"
            logger.warning(
                "Attempt %d/%d — JSON parse failed for job %s: %s",
                attempt,
                MAX_RETRIES,
                job_id,
                e,
            )
            retry_suffix = (
                f"\n\n[SYSTEM: Your previous response could not be parsed as JSON. "
                f"Error: {e}. "
                f"Respond ONLY with a valid JSON object — no fences, no prose.]"
            )
            continue

        # --- Schema validation ---
        try:
            validate_ai_output(parsed)
        except Exception as e:
            last_error = f"Schema validation error: {e}"
            logger.warning(
                "Attempt %d/%d — schema validation failed for job %s: %s",
                attempt,
                MAX_RETRIES,
                job_id,
                e,
            )
            retry_suffix = (
                f"\n\n[SYSTEM: Your previous JSON failed schema validation. "
                f"Error: {e}. "
                f"Correct your output and respond ONLY with a valid JSON object.]"
            )
            continue

        # --- Success ---
        logger.info("Job %s analysed successfully (attempt %d)", job_id, attempt)
        _save_cache(job_id, parsed)
        return parsed

    logger.error(
        "All %d attempts failed for job %s. Last error: %s",
        MAX_RETRIES,
        job_id,
        last_error,
    )
    return None
