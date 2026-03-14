"""Intel card rendering for the WAT pipeline.

Produces plain-text and HTML representations of a job + AI analysis,
used by notification tools and the extension dashboard.
"""

import html as _html
from datetime import datetime


# ---------------------------------------------------------------------------
# Shared formatting helpers
# ---------------------------------------------------------------------------

def _fmt_budget(budget: dict) -> str:
    if not budget:
        return "N/A"
    btype = budget.get("type", "")
    if btype == "FIXED":
        amt = budget.get("amount")
        return f"${amt:,.0f} (fixed)" if amt else "Fixed (amount TBD)"
    elif btype == "HOURLY":
        lo = budget.get("minHourly")
        hi = budget.get("maxHourly")
        if lo and hi:
            return f"${lo:.0f}–${hi:.0f}/hr"
        elif lo:
            return f"from ${lo:.0f}/hr"
        elif hi:
            return f"up to ${hi:.0f}/hr"
        return "Hourly (rate TBD)"
    return "N/A"


def _fmt_client_location(client: dict) -> str:
    location = (client or {}).get("location") or {}
    parts = [p for p in [location.get("city"), location.get("country")] if p]
    return ", ".join(parts) if parts else "Unknown"


def _fmt_stars(feedback: float | None, reviews: int | None) -> str:
    if feedback is None:
        return "No rating"
    stars = f"{feedback:.1f}/5"
    if reviews:
        stars += f" ({reviews} reviews)"
    return stars


def _urgency_emoji(level: str) -> str:
    return {"Low": "🟢", "Medium": "🟡", "High": "🟠", "Critical": "🔴"}.get(level, "⚪")


def _e(text: str) -> str:
    """HTML-escape a string."""
    return _html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Plain-text renderer
# ---------------------------------------------------------------------------

def render_text(job: dict, ai_analysis: dict) -> str:
    """Render a plain-text intel card for a job + AI analysis.

    Args:
        job: Job object matching JOB_OBJECT_SCHEMA.
        ai_analysis: Validated dict matching AI_OUTPUT_SCHEMA.

    Returns:
        Multi-line plain text string.
    """
    sep = "=" * 60
    thin = "-" * 60

    client = job.get("client") or {}
    skills = job.get("skills") or []
    url = job.get("url") or job.get("ciphertext") or "N/A"
    urgency = ai_analysis.get("urgency_level", "N/A")

    lines = [
        sep,
        f"  WAT INTEL CARD",
        f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        sep,
        "",
        "[ METADATA ]",
        thin,
        f"Title    : {job.get('title', 'Untitled')}",
        f"Budget   : {_fmt_budget(job.get('budget'))}",
        f"Exp Level: {job.get('experienceLevel') or 'Not specified'}",
        f"Proposals: {job.get('proposalCount') if job.get('proposalCount') is not None else 'Unknown'}",
        f"Skills   : {', '.join(skills) if skills else 'Not listed'}",
        f"URL      : {url}",
        "",
        "[ CLIENT INTELLIGENCE ]",
        thin,
        f"Location    : {_fmt_client_location(client)}",
        f"Total Spent : ${client.get('totalSpent', 0):,.0f}" if client.get('totalSpent') is not None else "Total Spent : Unknown",
        f"Feedback    : {_fmt_stars(client.get('totalFeedback'), client.get('totalReviews'))}",
        f"Total Hires : {client.get('totalHires') if client.get('totalHires') is not None else 'Unknown'}",
        f"Payment     : {'Verified' if client.get('paymentVerified') else 'Not verified' if client.get('paymentVerified') is False else 'Unknown'}",
        "",
        "[ AI INSIGHT ]",
        thin,
        f"Urgency: {_urgency_emoji(urgency)} {urgency}",
        "",
        "Summary:",
        f"  {ai_analysis.get('opportunity_summary', '')}",
        "",
        "Client cares most about:",
        f"  {ai_analysis.get('client_cares_most_about', '')}",
        "",
        "Likely pain points:",
    ]

    for i, point in enumerate(ai_analysis.get("likely_pain_points", []), 1):
        lines.append(f"  {i}. {point}")

    lines += [
        "",
        f"Ideal freelancer: {ai_analysis.get('ideal_freelancer_type', '')}",
        "",
        "[ PROPOSAL STUDIO ]",
        thin,
        "Hook:",
        f"  {ai_analysis.get('proposal_hook', '')}",
        "",
        "Talking points:",
    ]

    for i, tp in enumerate(ai_analysis.get("suggested_talking_points", []), 1):
        lines.append(f"  {i}. {tp}")

    lines += ["", "Likely objections:"]
    for i, obj in enumerate(ai_analysis.get("likely_objections", []), 1):
        lines.append(f"  {i}. {obj}")

    lines += [
        "",
        "Proposal draft:",
        thin,
    ]
    draft = ai_analysis.get("proposal_draft", "")
    for para in draft.split("\n\n"):
        lines.append(para.strip())
        lines.append("")

    lines.append(sep)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# HTML renderer
# ---------------------------------------------------------------------------

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>WAT Intel Card — {title}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
          background: #0f172a; color: #e2e8f0; margin: 0; padding: 16px; }}
  .card {{ max-width: 800px; margin: 0 auto; background: #1e293b;
           border-radius: 12px; overflow: hidden; box-shadow: 0 4px 24px rgba(0,0,0,.4); }}
  .card-header {{ background: #0ea5e9; padding: 16px 20px; }}
  .card-header h1 {{ margin: 0; font-size: 1.1rem; color: #fff; font-weight: 700; }}
  .card-header .meta {{ font-size: 0.75rem; color: #bae6fd; margin-top: 4px; }}
  .section {{ padding: 16px 20px; border-bottom: 1px solid #334155; }}
  .section:last-child {{ border-bottom: none; }}
  .section-title {{ font-size: 0.65rem; font-weight: 700; letter-spacing: .1em;
                    text-transform: uppercase; color: #94a3b8; margin: 0 0 10px; }}
  .kv-grid {{ display: grid; grid-template-columns: 140px 1fr; gap: 4px 12px; font-size: 0.85rem; }}
  .kv-label {{ color: #94a3b8; }}
  .kv-value {{ color: #e2e8f0; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px;
            font-size: 0.7rem; font-weight: 700; }}
  .badge-low {{ background: #166534; color: #bbf7d0; }}
  .badge-medium {{ background: #854d0e; color: #fef08a; }}
  .badge-high {{ background: #9a3412; color: #fed7aa; }}
  .badge-critical {{ background: #7f1d1d; color: #fecaca; }}
  .summary {{ font-size: 0.9rem; line-height: 1.6; color: #cbd5e1; margin-bottom: 10px; }}
  .list {{ margin: 0; padding-left: 18px; font-size: 0.85rem; color: #cbd5e1; line-height: 1.7; }}
  .hook {{ background: #0f172a; border-left: 3px solid #0ea5e9;
           padding: 10px 14px; border-radius: 4px; font-style: italic;
           font-size: 0.9rem; color: #e2e8f0; margin-bottom: 12px; }}
  .proposal {{ background: #0f172a; border-radius: 8px; padding: 14px 16px;
               font-size: 0.85rem; line-height: 1.7; color: #cbd5e1;
               white-space: pre-wrap; word-wrap: break-word; }}
  .objection {{ background: #1e3a5f; border-radius: 6px; padding: 8px 12px;
                margin-bottom: 6px; font-size: 0.82rem; color: #bfdbfe; line-height: 1.5; }}
  .skills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .skill-tag {{ background: #1e3a5f; color: #93c5fd; padding: 2px 8px;
                border-radius: 4px; font-size: 0.75rem; }}
  .url {{ font-size: 0.78rem; color: #38bdf8; word-break: break-all; }}
</style>
</head>
<body>
<div class="card">

  <!-- Header -->
  <div class="card-header">
    <h1>{title}</h1>
    <div class="meta">WAT Intel Card &nbsp;·&nbsp; {generated}</div>
  </div>

  <!-- Metadata -->
  <div class="section">
    <div class="section-title">Metadata</div>
    <div class="kv-grid">
      <span class="kv-label">Budget</span>      <span class="kv-value">{budget}</span>
      <span class="kv-label">Experience</span>  <span class="kv-value">{exp_level}</span>
      <span class="kv-label">Proposals</span>   <span class="kv-value">{proposals}</span>
      <span class="kv-label">URL</span>
      <span class="kv-value"><a href="{url_raw}" class="url" target="_blank">{url}</a></span>
    </div>
    {skills_html}
  </div>

  <!-- Client Intelligence -->
  <div class="section">
    <div class="section-title">Client Intelligence</div>
    <div class="kv-grid">
      <span class="kv-label">Location</span>     <span class="kv-value">{client_location}</span>
      <span class="kv-label">Total Spent</span>  <span class="kv-value">{client_spent}</span>
      <span class="kv-label">Feedback</span>     <span class="kv-value">{client_feedback}</span>
      <span class="kv-label">Total Hires</span>  <span class="kv-value">{client_hires}</span>
      <span class="kv-label">Payment</span>      <span class="kv-value">{client_payment}</span>
    </div>
  </div>

  <!-- AI Insight -->
  <div class="section">
    <div class="section-title">AI Insight &nbsp; <span class="badge {urgency_class}">{urgency}</span></div>
    <p class="summary">{opportunity_summary}</p>
    <div class="kv-grid" style="margin-bottom:10px;">
      <span class="kv-label">Client wants</span>
      <span class="kv-value">{client_cares}</span>
      <span class="kv-label">Ideal hire</span>
      <span class="kv-value">{ideal_freelancer}</span>
    </div>
    <div class="section-title" style="margin-top:10px;">Pain Points</div>
    <ul class="list">{pain_points_html}</ul>
  </div>

  <!-- Proposal Studio -->
  <div class="section">
    <div class="section-title">Proposal Studio</div>
    <div class="hook">{proposal_hook}</div>
    <div class="section-title">Talking Points</div>
    <ul class="list">{talking_points_html}</ul>
    <div class="section-title" style="margin-top:10px;">Likely Objections</div>
    {objections_html}
  </div>

  <!-- Proposal Draft -->
  <div class="section">
    <div class="section-title">Proposal Draft</div>
    <div class="proposal">{proposal_draft}</div>
  </div>

</div>
</body>
</html>"""


def render_html(job: dict, ai_analysis: dict) -> str:
    """Render an HTML intel card for a job + AI analysis.

    Args:
        job: Job object matching JOB_OBJECT_SCHEMA.
        ai_analysis: Validated dict matching AI_OUTPUT_SCHEMA.

    Returns:
        HTML string.
    """
    client = job.get("client") or {}
    skills = job.get("skills") or []
    url_raw = job.get("url") or job.get("ciphertext") or "#"
    urgency = ai_analysis.get("urgency_level", "Low")

    urgency_class_map = {
        "Low": "badge-low",
        "Medium": "badge-medium",
        "High": "badge-high",
        "Critical": "badge-critical",
    }

    # Skills tags
    if skills:
        tags = "".join(f'<span class="skill-tag">{_e(s)}</span>' for s in skills)
        skills_html = f'<div class="skills" style="margin-top:10px;">{tags}</div>'
    else:
        skills_html = ""

    # Pain points
    pain_points_html = "".join(
        f"<li>{_e(p)}</li>" for p in ai_analysis.get("likely_pain_points", [])
    )

    # Talking points
    talking_points_html = "".join(
        f"<li>{_e(tp)}</li>" for tp in ai_analysis.get("suggested_talking_points", [])
    )

    # Objections
    objections_html = "".join(
        f'<div class="objection">{_e(obj)}</div>'
        for obj in ai_analysis.get("likely_objections", [])
    )

    # Client fields
    spent = client.get("totalSpent")
    client_spent = f"${spent:,.0f}" if spent is not None else "Unknown"
    hires = client.get("totalHires")
    client_hires = str(hires) if hires is not None else "Unknown"
    verified = client.get("paymentVerified")
    if verified is True:
        client_payment = "Verified"
    elif verified is False:
        client_payment = "Not verified"
    else:
        client_payment = "Unknown"

    return _HTML_TEMPLATE.format(
        title=_e(job.get("title", "Untitled")),
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
        budget=_e(_fmt_budget(job.get("budget"))),
        exp_level=_e(job.get("experienceLevel") or "Not specified"),
        proposals=job.get("proposalCount") if job.get("proposalCount") is not None else "Unknown",
        url_raw=_e(url_raw),
        url=_e(url_raw),
        skills_html=skills_html,
        client_location=_e(_fmt_client_location(client)),
        client_spent=_e(client_spent),
        client_feedback=_e(_fmt_stars(client.get("totalFeedback"), client.get("totalReviews"))),
        client_hires=_e(client_hires),
        client_payment=_e(client_payment),
        urgency=_e(urgency),
        urgency_class=urgency_class_map.get(urgency, "badge-low"),
        opportunity_summary=_e(ai_analysis.get("opportunity_summary", "")),
        client_cares=_e(ai_analysis.get("client_cares_most_about", "")),
        ideal_freelancer=_e(ai_analysis.get("ideal_freelancer_type", "")),
        pain_points_html=pain_points_html,
        proposal_hook=_e(ai_analysis.get("proposal_hook", "")),
        talking_points_html=talking_points_html,
        objections_html=objections_html,
        proposal_draft=_e(ai_analysis.get("proposal_draft", "")),
    )
