"""Email notification tool for the WAT pipeline.

Sends HTML-formatted email notifications for matched jobs via SMTP.
Uses SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_TO from environment.
Skips silently if SMTP is not configured.
"""

import html as _html
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from load_config import get_env

logger = logging.getLogger(__name__)


def _is_configured() -> bool:
    """Return True if the minimum SMTP settings are present."""
    host = get_env("SMTP_HOST")
    to_addr = get_env("SMTP_TO")
    return bool(host and to_addr)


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
            return f"Hourly ${lo:.0f}&ndash;${hi:.0f}/hr"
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
        parts.append(f"{feedback:.1f} stars ({reviews} reviews)")
    verified = client.get("paymentVerified")
    if verified is True:
        parts.append("Payment verified")
    elif verified is False:
        parts.append("Payment unverified")
    loc = client.get("location") or {}
    country = loc.get("country")
    if country:
        parts.append(country)
    return " | ".join(parts) if parts else "Unknown client"


def _build_html(job: dict, ai_analysis: dict | None) -> str:
    """Build an HTML email body with a simple table layout."""
    title = job.get("title", "Untitled Job")
    budget_str = _format_budget(job)
    client_str = _format_client(job)
    url = job.get("url") or ""
    exp = job.get("experienceLevel") or "Not specified"
    proposals = job.get("proposalCount")
    proposals_str = str(proposals) if proposals is not None else "N/A"
    skills = job.get("skills") or []

    rows = [
        ("Budget", budget_str),
        ("Experience Level", exp),
        ("Proposals", proposals_str),
        ("Client", client_str),
    ]

    if skills:
        rows.append(("Skills", ", ".join(skills[:10])))

    def _e(text):
        return _html.escape(str(text), quote=True)

    table_rows = ""
    for label, value in rows:
        table_rows += (
            f'<tr><td style="padding:6px 12px;font-weight:bold;'
            f'vertical-align:top;white-space:nowrap;">{_e(label)}</td>'
            f'<td style="padding:6px 12px;">{_e(value)}</td></tr>\n'
        )

    ai_section = ""
    if ai_analysis:
        summary = ai_analysis.get("opportunity_summary", "")
        hook = ai_analysis.get("proposal_hook", "")
        urgency = ai_analysis.get("urgency_level", "")
        ai_parts = []
        if summary:
            ai_parts.append(f"<p><strong>AI Summary:</strong> {_e(summary)}</p>")
        if urgency:
            ai_parts.append(f"<p><strong>Urgency:</strong> {_e(urgency)}</p>")
        if hook:
            ai_parts.append(f"<p><strong>Proposal Hook:</strong> <em>{_e(hook)}</em></p>")
        if ai_parts:
            ai_section = (
                '<hr style="margin:16px 0;">'
                + "\n".join(ai_parts)
            )

    link_section = ""
    if url:
        link_section = (
            f'<p style="margin-top:16px;">'
            f'<a href="{url}" style="color:#14a800;font-weight:bold;">View Job on Upwork</a>'
            f'</p>'
        )

    html = f"""\
<div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
  <h2 style="color:#14a800;margin-bottom:4px;">New Upwork Match</h2>
  <h3 style="margin-top:0;">{_e(title)}</h3>
  <table style="border-collapse:collapse;width:100%;border:1px solid #ddd;">
    {table_rows}
  </table>
  {ai_section}
  {link_section}
</div>
"""
    return html


def send_email(job: dict, ai_analysis: dict | None = None) -> bool:
    """Send an HTML-formatted email notification for a matching job.

    Args:
        job: Job object dict.
        ai_analysis: Optional AI analysis dict from analyze_job_ai.py output.

    Returns:
        True if email was sent, False if skipped or failed.
    """
    if not _is_configured():
        logger.debug("Email notify skipped: SMTP_HOST or SMTP_TO not configured")
        return False

    smtp_host = get_env("SMTP_HOST")
    smtp_port = int(get_env("SMTP_PORT", "587"))
    smtp_user = get_env("SMTP_USER", "")
    smtp_pass = get_env("SMTP_PASS", "")
    smtp_to = get_env("SMTP_TO")

    from_addr = smtp_user if smtp_user else f"wat-pipeline@{smtp_host}"

    title = job.get("title", "New Upwork Match")
    subject = f"WAT Match: {title[:80]}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = smtp_to

    html_body = _build_html(job, ai_analysis)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=15)
            server.ehlo()
            if smtp_port != 25:
                server.starttls()
                server.ehlo()
        with server:
            if smtp_user and smtp_pass:
                server.login(smtp_user, smtp_pass)
            server.sendmail(from_addr, [smtp_to], msg.as_string())

        logger.info("Email notification sent for job %s to %s", job.get("id"), smtp_to)
        return True
    except Exception as exc:
        logger.error("Email notification failed for job %s: %s", job.get("id"), exc)
        return False
