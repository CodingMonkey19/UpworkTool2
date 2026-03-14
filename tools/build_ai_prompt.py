"""Prompt construction for WAT AI analysis.

Assembles structured LLM prompts from job data and freelancer profile.
Enforces JSON-only output matching AI_OUTPUT_SCHEMA.
"""

import json


def _format_budget(budget: dict) -> str:
    if not budget:
        return "Not specified"
    btype = budget.get("type", "")
    if btype == "FIXED":
        amount = budget.get("amount")
        return f"Fixed: ${amount:,.0f}" if amount else "Fixed: amount not specified"
    elif btype == "HOURLY":
        lo = budget.get("minHourly")
        hi = budget.get("maxHourly")
        if lo and hi:
            return f"Hourly: ${lo:.0f}–${hi:.0f}/hr"
        elif lo:
            return f"Hourly: from ${lo:.0f}/hr"
        elif hi:
            return f"Hourly: up to ${hi:.0f}/hr"
        return "Hourly: rate not specified"
    return "Not specified"


def _format_client(client: dict) -> str:
    if not client:
        return "No client data available."
    parts = []
    spent = client.get("totalSpent")
    if spent is not None:
        parts.append(f"Total spent: ${spent:,.0f}")
    feedback = client.get("totalFeedback")
    reviews = client.get("totalReviews")
    if feedback is not None:
        stars = f"{feedback:.1f}/5"
        if reviews:
            stars += f" ({reviews} reviews)"
        parts.append(f"Feedback: {stars}")
    hires = client.get("totalHires")
    if hires is not None:
        parts.append(f"Total hires: {hires}")
    verified = client.get("paymentVerified")
    if verified is not None:
        parts.append(f"Payment verified: {'yes' if verified else 'no'}")
    location = client.get("location", {})
    country = location.get("country") if location else None
    city = location.get("city") if location else None
    loc_parts = [p for p in [city, country] if p]
    if loc_parts:
        parts.append(f"Location: {', '.join(loc_parts)}")
    return "; ".join(parts) if parts else "No client details available."


# ---------------------------------------------------------------------------
# Few-shot examples embedded in the system prompt for reliable JSON output
# ---------------------------------------------------------------------------

_FEW_SHOT_EXAMPLES = """
### Example 1 — Fixed-price SaaS data migration

INPUT (condensed):
Title: "Migrate PostgreSQL data to new schema"
Description: "We have 3M records in a legacy Postgres DB that need migrating to our new normalized schema. Must be zero-downtime. Deadline in 2 weeks."
Budget: Fixed $2,500 | Skills: PostgreSQL, Python, ETL | Proposals: 12
Client: $48k spent, 4.9/5 stars, 31 hires, payment verified, USA

OUTPUT:
```json
{
  "opportunity_summary": "A US SaaS company needs a zero-downtime migration of 3M PostgreSQL records to a normalized schema within two weeks. The tight deadline and strict uptime requirement signal an experienced data engineer is needed quickly.",
  "likely_pain_points": [
    "Fear of data loss or corruption during migration",
    "Zero-downtime constraint adds significant complexity",
    "Two-week deadline creates delivery pressure"
  ],
  "client_cares_most_about": "Risk-free, zero-downtime delivery within the two-week deadline",
  "urgency_level": "High",
  "ideal_freelancer_type": "Senior data engineer with proven PostgreSQL migration and ETL experience",
  "proposal_hook": "I've executed zero-downtime Postgres migrations on datasets exceeding 10M rows — here's exactly how I'd de-risk yours.",
  "suggested_talking_points": [
    "Walk them through your rollback strategy in case of mid-migration issues",
    "Ask whether they need a dry-run in staging before touching production",
    "Clarify if any FK relationships or triggers complicate the schema normalization"
  ],
  "likely_objections": [
    "Objection: 'We've had bad experiences with freelancers missing deadlines.' Rebuttal: Share a concrete past migration timeline with milestones and offer daily Slack check-ins.",
    "Objection: 'How do we know our data is safe?' Rebuttal: Propose a pre-migration full backup plus a row-count/checksum verification step post-migration."
  ],
  "proposal_draft": "Your migration challenge is one I've solved before — moving millions of rows to a new schema without a moment of downtime. My approach starts with a staging rehearsal: I replicate production data, run the full migration script, and validate checksums before we ever touch live systems.\\n\\nFor the production cutover, I use a dual-write pattern that keeps the old and new schemas in sync during the transition window, so we can roll back instantly if anything unexpected surfaces. I've used this on a 12M-row SaaS database with zero incidents.\\n\\nI'd love to jump on a 20-minute call to walk you through the plan. Can you share the current schema ERD so I can scope the normalization work accurately?"
}
```

### Example 2 — Hourly automation consulting

INPUT (condensed):
Title: "Automate our weekly report generation (Python/Zapier)"
Description: "We spend 4 hours every Monday manually pulling data from Google Sheets, Airtable, and Slack and compiling a PDF report for leadership. We want this automated."
Budget: Hourly $40–$80/hr | Skills: Python, Zapier, Google Sheets API | Proposals: 5
Client: $3k spent, 4.7/5 stars, 6 hires, payment verified, UK

OUTPUT:
```json
{
  "opportunity_summary": "A UK-based team wastes 4 hours every Monday on manual data aggregation across Google Sheets, Airtable, and Slack for a leadership PDF report. Automating this is a well-scoped, high-ROI project for an automation specialist.",
  "likely_pain_points": [
    "4 hours of Monday time blocked for a repetitive, low-value task",
    "Manual process is error-prone — one wrong cell poisons the leadership report",
    "No documentation of the current process makes automation harder to scope"
  ],
  "client_cares_most_about": "Getting their Monday mornings back with a reliable, hands-off report pipeline",
  "urgency_level": "Medium",
  "ideal_freelancer_type": "Python automation specialist with experience integrating Google Sheets, Airtable, and Slack APIs",
  "proposal_hook": "I automated an almost identical Monday reporting pipeline for a fintech team — cut their prep time from 3 hours to 8 minutes.",
  "suggested_talking_points": [
    "Ask for a sample of the current PDF report to understand the exact output format expected",
    "Clarify whether Zapier is a hard requirement or if a Python script on a cloud scheduler (e.g., GitHub Actions) would be acceptable — often more reliable",
    "Propose a phased delivery: data extraction first, then formatting, then scheduling"
  ],
  "likely_objections": [
    "Objection: 'We're not technical — how do we maintain this?' Rebuttal: Offer Loom walkthroughs and a simple config file so non-engineers can update data sources.",
    "Objection: 'Our data sources change sometimes.' Rebuttal: Design with a modular adapter pattern so swapping a source takes minutes, not a rewrite."
  ],
  "proposal_draft": "Four hours every Monday on a report that should run itself — I've seen this exact pain point before, and it's very fixable. I recently built a near-identical pipeline for a fintech team pulling from Sheets, HubSpot, and Intercom into a styled PDF, reducing their prep from 3 hours to a single click.\\n\\nMy plan: a Python script that authenticates to each source, normalises the data into a shared schema, renders a PDF via a template (matching your current format), and triggers via a Monday 6am cron — Zapier or a lightweight cloud scheduler, whichever your team prefers to own.\\n\\nBefore I quote hours, could you share a sample of the current report and a quick description of what data comes from each source? That'll let me scope it precisely rather than padding for unknowns."
}
```
"""


def build_prompt(job: dict, freelancer_profile: dict) -> tuple[str, str]:
    """Build system and user prompts for job analysis.

    Args:
        job: Job object matching JOB_OBJECT_SCHEMA.
        freelancer_profile: Profile dict from load_freelancer_profile().

    Returns:
        (system_prompt, user_prompt) tuple of strings.
    """
    schema_json = json.dumps(
        {
            "opportunity_summary": "2-sentence executive summary of the opportunity",
            "likely_pain_points": ["pain point 1", "pain point 2", "pain point 3"],
            "client_cares_most_about": "primary value driver for this client",
            "urgency_level": "Low | Medium | High | Critical",
            "ideal_freelancer_type": "description of the ideal freelancer for this job",
            "proposal_hook": "1-sentence personalized opening line for the proposal",
            "suggested_talking_points": ["point 1", "point 2", "point 3"],
            "likely_objections": [
                "Objection: '...'. Rebuttal: ...",
                "Objection: '...'. Rebuttal: ...",
            ],
            "proposal_draft": "Full 3-paragraph proposal personalized to this job",
        },
        indent=2,
    )

    system_prompt = f"""You are an expert Upwork proposal strategist and job analyst.
Your task is to analyse an Upwork job posting and produce a structured intelligence report
that helps a freelancer decide whether to bid and craft a winning proposal.

## Output format (STRICT)
You MUST respond with ONLY a valid JSON object — no markdown fences, no prose, no commentary.
The JSON must exactly match this schema:

{schema_json}

### Field constraints
- opportunity_summary: exactly 2 sentences
- likely_pain_points: 3 items (business problems inferred from the posting)
- urgency_level: one of "Low", "Medium", "High", "Critical"
- suggested_talking_points: 3 strategic questions or suggestions for the proposal
- likely_objections: exactly 2 items, each formatted as "Objection: '<objection>'. Rebuttal: <rebuttal>"
- proposal_draft: exactly 3 paragraphs; no generic greetings ("Dear hiring manager", "I am writing to…");
  reference specific details from the job; end with a clear next step

## Calibration examples
Study these examples to understand the expected quality and format:
{_FEW_SHOT_EXAMPLES}
"""

    # Build freelancer profile section
    fp = freelancer_profile or {}
    profile_lines = []
    if fp.get("name"):
        profile_lines.append(f"Name: {fp['name']}")
    if fp.get("niche_statement"):
        profile_lines.append(f"Niche: {fp['niche_statement']}")
    if fp.get("skills"):
        profile_lines.append(f"Skills: {', '.join(fp['skills'])}")
    if fp.get("proof_points"):
        profile_lines.append("Proof points:")
        for pp in fp["proof_points"]:
            profile_lines.append(f"  - {pp}")
    if fp.get("portfolio_links"):
        profile_lines.append(f"Portfolio: {', '.join(fp['portfolio_links'])}")
    if fp.get("preferred_engagement"):
        profile_lines.append(f"Preferred engagement: {fp['preferred_engagement']}")
    if fp.get("proposal_style"):
        profile_lines.append(f"Proposal style: {fp['proposal_style']}")
    if fp.get("tone"):
        profile_lines.append(f"Tone: {fp['tone']}")
    if fp.get("avoid_phrases"):
        profile_lines.append(
            f"AVOID these phrases: {', '.join(fp['avoid_phrases'])}"
        )
    if fp.get("include_elements"):
        profile_lines.append(
            f"ALWAYS include: {', '.join(fp['include_elements'])}"
        )
    profile_section = "\n".join(profile_lines) if profile_lines else "Not provided."

    # Build job section
    skills = job.get("skills", [])
    skills_str = ", ".join(skills) if skills else "Not specified"
    exp_level = job.get("experienceLevel") or "Not specified"
    proposals = job.get("proposalCount")
    proposals_str = str(proposals) if proposals is not None else "Unknown"
    url = job.get("url") or job.get("ciphertext") or "N/A"

    user_prompt = f"""Analyse the following Upwork job and produce the JSON intelligence report.

## JOB POSTING
Title: {job.get('title', 'Untitled')}
URL: {url}
Experience level: {exp_level}
Current proposals: {proposals_str}
Budget: {_format_budget(job.get('budget', {}))}
Skills required: {skills_str}

### Description
{job.get('description', 'No description provided.')}

## CLIENT INTELLIGENCE
{_format_client(job.get('client', {}))}

## FREELANCER PROFILE (use this to personalise the proposal_draft and proposal_hook)
{profile_section}

## Instructions
- Infer pain points from the job description and client history, not just surface keywords
- The proposal_draft must sound like it was written by the freelancer above — match their tone and style
- Do NOT use any avoid_phrases listed in the profile
- Urgency: if proposalCount > 20, bump urgency up one level; if client has never hired before, note higher risk
- Respond with ONLY the JSON object. No other text.
"""

    return system_prompt, user_prompt
