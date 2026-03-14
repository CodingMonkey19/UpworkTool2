"""Google Sheets export tool for the WAT pipeline.

Appends job match rows to a configured Google Sheet.
Uses GOOGLE_SHEETS_ID from env and authenticates via credentials.json / token.json.
Skips gracefully if not configured or credentials are missing.
Initializes sheet headers on first run.
"""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from tools.load_config import get_env

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.json"

SHEET_HEADERS = [
    "timestamp",
    "job_id",
    "title",
    "budget_type",
    "budget_amount",
    "score",
    "urgency",
    "proposal_hook",
    "url",
    "status",
    "client_country",
    "client_spent",
    "client_feedback",
    "experience_level",
    "proposals",
]

_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _is_configured() -> bool:
    sheets_id = get_env("GOOGLE_SHEETS_ID")
    return bool(sheets_id and CREDENTIALS_PATH.exists())


def _get_credentials():
    """Load or refresh Google OAuth2 credentials."""
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), _SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), _SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())

    return creds


def _get_sheet_service():
    """Build and return the Sheets API service."""
    from googleapiclient.discovery import build
    creds = _get_credentials()
    return build("sheets", "v4", credentials=creds)


def _get_budget_str(job: dict) -> tuple[str, str]:
    """Return (budget_type, budget_amount_str)."""
    budget = job.get("budget") or {}
    btype = budget.get("type", "")
    if btype == "FIXED":
        amount = budget.get("amount")
        return "FIXED", str(amount) if amount is not None else ""
    elif btype == "HOURLY":
        lo = budget.get("minHourly")
        hi = budget.get("maxHourly")
        if lo is not None and hi is not None:
            return "HOURLY", f"{lo}-{hi}/hr"
        if lo is not None:
            return "HOURLY", f"{lo}+/hr"
        return "HOURLY", ""
    return btype, ""


def _ensure_headers(service, spreadsheet_id: str) -> None:
    """Write header row if sheet is empty."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range="Sheet1!A1:A1")
        .execute()
    )
    values = result.get("values", [])
    if not values:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range="Sheet1!A1",
            valueInputOption="RAW",
            body={"values": [SHEET_HEADERS]},
        ).execute()
        logger.info("Initialized Google Sheet headers")


def export_job(job: dict, ai_analysis: dict | None = None, score: float = 0.0) -> bool:
    """Append a job match row to the configured Google Sheet.

    Args:
        job: Job object dict.
        ai_analysis: Optional AI analysis dict from analyze_job_ai.py.
        score: Relevance score 0.0–1.0 from score_jobs.py.

    Returns:
        True if row was appended, False if skipped or failed.
    """
    if not _is_configured():
        logger.debug("Sheets export skipped: GOOGLE_SHEETS_ID not configured or credentials.json missing")
        return False

    try:
        from googleapiclient.errors import HttpError
    except ImportError:
        logger.warning("google-api-python-client not installed — Sheets export disabled")
        return False

    sheets_id = get_env("GOOGLE_SHEETS_ID")

    client = job.get("client") or {}
    loc = client.get("location") or {}
    budget_type, budget_amount = _get_budget_str(job)

    urgency = ""
    proposal_hook = ""
    if ai_analysis:
        urgency = ai_analysis.get("urgency_level", "")
        proposal_hook = ai_analysis.get("proposal_hook", "")

    row = [
        datetime.now(timezone.utc).isoformat(),
        job.get("id", ""),
        job.get("title", ""),
        budget_type,
        budget_amount,
        f"{score:.3f}",
        urgency,
        proposal_hook[:500] if proposal_hook else "",
        job.get("url", "") or "",
        "new",
        loc.get("country") or "",
        str(client.get("totalSpent") or ""),
        str(client.get("totalFeedback") or ""),
        job.get("experienceLevel") or "",
        str(job.get("proposalCount") if job.get("proposalCount") is not None else ""),
    ]

    try:
        service = _get_sheet_service()
        _ensure_headers(service, sheets_id)
        service.spreadsheets().values().append(
            spreadsheetId=sheets_id,
            range="Sheet1!A1",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": [row]},
        ).execute()
        logger.info("Exported job %s to Google Sheets", job.get("id"))
        return True
    except Exception as exc:
        logger.error("Google Sheets export failed for job %s: %s", job.get("id"), exc)
        return False
