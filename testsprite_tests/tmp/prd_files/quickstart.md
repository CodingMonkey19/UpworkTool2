# Quickstart: Upwork Job Monitoring & AI Proposal Intelligence

**Feature**: 001-upwork-job-monitor
**Time to first match**: ~10 minutes

## Prerequisites

- Python 3.11+ installed
- Chrome browser
- Active Upwork account
- Anthropic API key (for AI analysis — optional for basic filtering)

## Step 1: Install Python Dependencies

```bash
cd "UpWork Tracking tool"
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Step 2: Configure Environment

Copy `.env.example` to `.env` and fill in:

```env
ANTHROPIC_API_KEY=sk-ant-...       # Required for AI analysis (Phase 3+)
TELEGRAM_BOT_TOKEN=                # Optional: Telegram notifications
TELEGRAM_CHAT_ID=                  # Optional: Telegram notifications
SMTP_HOST=                         # Optional: Email notifications
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=
SMTP_TO=
SERVER_PORT=8484                   # Default port for local server
RELEVANCE_THRESHOLD=0.5            # Minimum score for notifications (0.0-1.0)
MAX_AI_PER_CYCLE=3                 # Max jobs to analyze per batch
```

## Step 3: Configure Search Profile

Edit `.tmp/search_profiles.json`:

```json
[
  {
    "name": "Python Backend",
    "keywords": ["python", "flask", "django", "fastapi", "backend"],
    "budget_floor": 500,
    "excluded_terms": ["wordpress", "shopify", "wix"],
    "experience_levels": ["intermediate", "expert"],
    "location_whitelist": [],
    "max_proposals": 15,
    "active": true
  }
]
```

## Step 4: Configure Freelancer Profile

Edit `.tmp/freelancer_profile.json`:

```json
{
  "name": "Your Name",
  "skills": ["Python", "Flask", "PostgreSQL", "Docker", "AWS"],
  "specialization": "Senior Python backend developer specializing in data pipelines and API development.",
  "portfolio_projects": [
    {
      "title": "E-commerce Data Pipeline",
      "description": "Built a real-time data pipeline processing 1M events/day",
      "technologies": ["Python", "Kafka", "PostgreSQL"],
      "outcome": "Reduced data latency from 4 hours to 30 seconds"
    }
  ],
  "tone": "professional",
  "hourly_rate_min": 50,
  "hourly_rate_max": 100
}
```

## Step 5: Start the Pipeline Server

```bash
python tools/local_server.py
```

Expected output:
```
[INFO] Loading search profiles... 1 active profile(s)
[INFO] Loading freelancer profile... OK
[INFO] Server running on http://localhost:8484
```

## Step 6: Load the Chrome Extension

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top-right)
3. Click "Load unpacked" and select the `extension/` directory
4. Pin the extension to your toolbar

## Step 7: Browse Upwork

1. Navigate to Upwork and log in
2. Go to job search: `upwork.com/nx/search/jobs/`
3. Browse as normal — the extension captures jobs automatically
4. Watch for desktop notifications when matches are found

## Verify It Works

**Check extension popup**: Click the extension icon — should show "Connected" status and job counts.

**Check server logs**: The terminal running `local_server.py` should show:
```
[INFO] POST /jobs - Received 15 jobs
[INFO] Dedup: 3 new, 12 duplicates
[INFO] Filter: 2 passed, 1 rejected
[INFO] Score: Job ~01abc scored 0.87
[INFO] Notification sent: "Senior Python Developer..."
```

**Test with curl** (while server is running):
```bash
curl http://localhost:8484/status
# Should return: {"status":"running","jobs_today":...}
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Extension shows "Disconnected" | Ensure `python tools/local_server.py` is running |
| No jobs captured | Verify you're on `upwork.com/nx/search/jobs/*` and logged in |
| No notifications | Check `.tmp/search_profiles.json` — keywords may not match current jobs |
| AI analysis fails | Verify `ANTHROPIC_API_KEY` is set in `.env` |
