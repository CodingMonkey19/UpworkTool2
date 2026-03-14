# Upwork Job Monitoring & AI Proposal Intelligence Tool — Implementation Plan

## Context

We're building a real-time Upwork job monitoring tool with AI-powered proposal generation. Two research documents provide the foundation:
- **deep-research-report.md**: Compliance-first approach, Upwork GraphQL schema documentation
- **Freelance Job Monitoring Tool Development.md**: Technical architecture (MV3, IndexedDB, LLM prompts, dashboard)

**Architecture decision: Hybrid approach (Option 5)**
- A **Chrome Extension** runs on your authenticated Upwork session and extracts job data directly from the pages/network requests you're already making as a logged-in user
- Extracted data feeds into a **Python WAT pipeline** for filtering, AI analysis, and notifications
- **No Upwork API key needed**. No scraping. No Cloudflare bypass. You're reading your own browser session.

The project follows the **WAT framework**: Workflows (markdown SOPs) -> Agent (Claude orchestrates) -> Tools (Python scripts execute).

---

## How the Hybrid Works

```
┌─────────────────────────────────────────────────────┐
│  CHROME EXTENSION (MV3)                             │
│                                                     │
│  Content Script (upwork.com/nx/search/jobs/*)       │
│    ├─ Intercepts GraphQL responses from Upwork's    │
│    │  own frontend (job search, job details)        │
│    ├─ Extracts structured JSON job data             │
│    └─ POSTs to local Python server                  │
│                                                     │
│  Service Worker                                     │
│    ├─ chrome.alarms (30s) triggers page refresh     │
│    ├─ IndexedDB for browser-side dedup              │
│    └─ chrome.notifications for instant alerts       │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP POST localhost:8484
                       ▼
┌─────────────────────────────────────────────────────┐
│  PYTHON WAT PIPELINE                                │
│                                                     │
│  Local HTTP Server (tools/local_server.py)          │
│    ├─ Receives job data from extension              │
│    ├─ Dedup via job_ledger.py                       │
│    ├─ Filter via filter_jobs.py                     │
│    ├─ Score via score_jobs.py                       │
│    ├─ AI analysis via analyze_job_ai.py             │
│    ├─ Notify via notify_desktop/telegram/email.py   │
│    └─ Export via export_to_sheets.py                │
└─────────────────────────────────────────────────────┘
```

**Data extraction strategy**: Intercept Upwork's own GraphQL responses via the `chrome.webRequest` API or inject a fetch/XHR interceptor in the content script. This captures the same rich JSON the Upwork frontend receives — job title, description, budget, client info (totalSpent, totalFeedback, location, hireHistory, paymentVerified) — without making any extra requests.

---

## Phase 0: Foundation

**Goal**: Project infrastructure, configs, dependencies.

### Files to Create

| File | Purpose |
|------|---------|
| `requirements.txt` | `flask`, `python-dotenv`, `anthropic`, `plyer`, `jsonschema`, `requests` |
| `.env` | AI API key, Telegram bot token, SMTP config (NO Upwork OAuth needed) |
| `.gitignore` | `.env`, `credentials.json`, `token.json`, `.tmp/`, `__pycache__/`, `node_modules/` |
| `.tmp/search_profiles.json` | Target niche configs: keywords, budget floors, excluded terms, location whitelist |
| `.tmp/freelancer_profile.json` | Skills, portfolio links, tone preferences for AI prompts |
| `tools/load_config.py` | Reads search profiles + freelancer profile + .env |
| `tools/schema_validator.py` | Validates all data schemas (job objects, AI output, profiles) |
| `workflows/setup_environment.md` | Setup SOP: Python env, Chrome extension install, .env vars |
| `workflows/configure_search_profiles.md` | How to define target niche filter configs |
| `workflows/configure_freelancer_profile.md` | How to create the freelancer context bundle |

---

## Phase 1: Chrome Extension — Data Extraction Layer

**Goal**: MV3 extension that captures job data from your authenticated Upwork session and sends it to the Python backend.

### Extension Files to Create

```
extension/
├── manifest.json              # MV3: permissions, content scripts, service worker
├── background/
│   └── service-worker.js      # chrome.alarms (30s), IndexedDB dedup, notifications
├── content/
│   └── interceptor.js         # Injected on upwork.com — intercepts GraphQL responses
├── lib/
│   ├── indexeddb.js           # IndexedDB wrapper: O(1) job ID existence check
│   └── bridge.js             # HTTP POST to localhost:8484 Python server
├── popup/
│   ├── popup.html             # Quick status view: last scan time, match count
│   └── popup.js               # Popup logic
└── icons/                     # Extension icons (16, 48, 128px)
```

### Key Implementation Details

**manifest.json permissions**:
- `"host_permissions": ["*://*.upwork.com/*"]` — content script access
- `"permissions": ["alarms", "notifications", "storage"]`
- Content script matches: `"*://www.upwork.com/nx/search/jobs/*"`, `"*://www.upwork.com/jobs/*"`

**interceptor.js** (content script):
- Hooks `fetch` and/or `XMLHttpRequest` to intercept Upwork's own GraphQL calls
- Filters for job search responses (e.g., `marketplaceJobPostingsSearch` in response body)
- Extracts job array from response JSON
- For each job: check IndexedDB (`is_known(jobId)`) → if new, POST to Python server
- Also parses the visible DOM as fallback if GraphQL interception fails

**service-worker.js**:
- Registers `chrome.alarms.create("poll", { periodInMinutes: 0.5 })` (30-second refresh)
- On alarm: sends message to active Upwork tab to trigger a page data re-read
- Manages `chrome.notifications` for instant alerts when Python server responds with a match

**IndexedDB dedup** (browser-side, fast):
- Object store `seen_jobs` with `jobId` as primary key
- `openCursor(jobId)` → O(1) existence check
- Only forward genuinely new jobs to Python server

### Workflows

| File | Purpose |
|------|---------|
| `workflows/extension_data_flow.md` | SOP: how extension captures, deduplicates, and forwards job data |
| `workflows/install_extension.md` | How to load the unpacked extension in Chrome developer mode |

### Agents to Use
- **Frontend Developer** — build the MV3 extension, content script interception, IndexedDB
- **Security Engineer** — review content script injection safety, localhost communication

### Verification
- Load extension in Chrome, navigate to Upwork job search
- Confirm: extension intercepts GraphQL responses, logs job data to console
- Confirm: new jobs POST to localhost:8484, duplicates are suppressed by IndexedDB

---

## Phase 2: Python WAT Pipeline — Filter + Score + Notify

**Goal**: Local HTTP server receives jobs from extension, filters, scores, deduplicates server-side, notifies.

### Files to Create

| File | Purpose |
|------|---------|
| `tools/local_server.py` | Flask server on port 8484: `POST /jobs` endpoint receives job data from extension |
| `tools/filter_jobs.py` | Hard filters: budget floor, experience level, excluded keywords, location, proposal count |
| `tools/score_jobs.py` | Relevance scoring: keyword match (title 2x), quality signals, fit score |
| `tools/job_ledger.py` | Server-side dedup + state: `is_new(id)`, `record()`, `update_status()`, `purge_expired()` |
| `tools/notify_desktop.py` | Cross-platform desktop notification via `plyer` |
| `tools/upwork_url_builder.py` | Construct job URLs from id/ciphertext |
| `workflows/monitor_new_jobs.md` | Main pipeline SOP: receive -> dedup -> filter -> score -> notify |
| `workflows/filter_and_score_jobs.md` | Filtering + scoring logic SOP |
| `workflows/manage_job_ledger.md` | Job lifecycle: new -> notified -> opened -> applied -> archived |

### Server Endpoint Design

```python
# POST /jobs — receives batch of jobs from extension
# Request body: { "jobs": [ { "id", "title", "description", "budget", "client": {...}, ... } ] }
# Response: { "new_matches": [ { "id", "score", "notification_sent": true } ], "duplicates_skipped": 5 }

# GET /status — extension polls for pipeline health
# Response: { "jobs_today": 142, "matches_today": 7, "last_scan": "2026-03-14T10:30:00Z" }

# GET /matches — extension fetches recent matches for popup/dashboard
# Response: { "matches": [ { job + ai_analysis + score } ] }
```

### Critical Path
`local_server.py` (receives data) -> `job_ledger.py` (dedup) -> `filter_jobs.py` -> `score_jobs.py` -> `notify_desktop.py`

### Agents to Use
- **Backend Architect** — server design, endpoint contracts, error handling
- **Rapid Prototyper** — fast MVP wiring

### Verification
- Start local server, send mock job data via curl
- Confirm: filtering works, duplicates suppressed, desktop notification fires
- Confirm: extension -> server round-trip works end-to-end

---

## Phase 3: AI Intelligence Layer

**Goal**: LLM-powered job analysis and proposal drafting for matched jobs.

### Files to Create

| File | Purpose |
|------|---------|
| `tools/build_ai_prompt.py` | Assemble prompt: job data + client data + freelancer profile -> structured prompt |
| `tools/analyze_job_ai.py` | Call Claude API, enforce JSON schema output, retry 3x on malformed |
| `tools/generate_proposal_draft.py` | Refine AI output into submission-ready proposal (Upwork best practices) |
| `tools/render_job_card.py` | Format intel card: plain text + HTML (Metadata, Client, AI Insight, Proposal) |
| `workflows/analyze_job_with_ai.md` | AI analysis SOP with strict JSON output schema |
| `workflows/generate_proposal.md` | Proposal refinement SOP (no generic greetings, job-specific references) |

### AI Output Schema
```json
{
  "opportunity_summary": "2-sentence executive summary",
  "likely_pain_points": ["3 inferred business problems"],
  "client_cares_most_about": "primary value driver",
  "urgency_level": "Low|Medium|High|Critical",
  "ideal_freelancer_type": "specialist description",
  "proposal_hook": "1-sentence personalized opener",
  "suggested_talking_points": ["3 strategic questions/suggestions"],
  "likely_objections": ["2 objections with rebuttals"],
  "proposal_draft": "3-paragraph personalized proposal"
}
```

### Integration with Server
- `local_server.py` calls AI pipeline only for jobs scoring above relevance threshold
- Max N jobs per cycle get AI analysis (default 3) to conserve API costs
- AI results cached in `.tmp/ai_cache/` and returned to extension via `GET /matches`

### Agents to Use
- **AI Engineer** — prompt architecture and output validation
- **Code Reviewer** — review LLM integration reliability

### Verification
- Feed 5 real matched jobs through the AI pipeline
- Validate JSON output against schema
- Confirm proposals are personalized, reference specific job details

---

## Phase 4: Multi-Channel Notifications + Export

**Goal**: Telegram/email alerts, Google Sheets tracking, extension dashboard.

### Files to Create

| File | Purpose |
|------|---------|
| `tools/notify_telegram.py` | Telegram Bot API notification with formatted intel card |
| `tools/notify_email.py` | SMTP/Gmail email alerts |
| `tools/export_to_sheets.py` | Google Sheets API export (per WAT: deliverables in cloud) |
| `workflows/notify_new_matches.md` | Multi-channel notification SOP (Tier 1: immediate, Tier 2: expanded) |
| `extension/dashboard/` | Full dashboard tab: Metadata Header, Client Intelligence Card, AI Insight Card, Proposal Studio |

### Agents to Use
- **Frontend Developer** — dashboard UI in extension
- **Backend Architect** — Google Sheets integration

---

## End-to-End Data Flow (Single Cycle)

```
EXTENSION SIDE:
1. chrome.alarms fires (30s)        -> Triggers content script re-read
2. interceptor.js                    -> Captures GraphQL response from Upwork
3. indexeddb.js                      -> Browser-side dedup: is_known(id)?
4. bridge.js                         -> POST new jobs to localhost:8484

PYTHON SIDE:
5. local_server.py                   -> Receives job batch
6. job_ledger.py                     -> Server-side dedup (defense in depth)
7. filter_jobs.py                    -> Hard filters (budget, keywords, location, experience)
8. score_jobs.py                     -> Relevance scoring and ranking
9. build_ai_prompt.py                -> Construct LLM prompt (top N matches only)
10. analyze_job_ai.py               -> Call Claude API, get structured JSON
11. render_job_card.py              -> Format intel card
12. notify_desktop.py               -> Desktop notification
13. notify_telegram.py              -> Telegram alert (if configured)
14. job_ledger.py                   -> Mark as "notified"
15. export_to_sheets.py             -> Append to Google Sheets

BACK TO EXTENSION:
16. Extension polls GET /matches     -> Renders dashboard with AI analysis + proposal draft
```

---

## Key Design Decisions

1. **Hybrid: Extension extracts, Python processes** — Extension reads your authenticated session (no API key); Python handles deterministic logic per WAT
2. **GraphQL interception over DOM parsing** — Captures rich structured JSON including client data; no fragile CSS selectors
3. **Dual dedup** — IndexedDB in browser (fast, prevents redundant POSTs) + JSON ledger in Python (authoritative, state tracking)
4. **LLM only for top matches** — Deterministic filter eliminates 80-90% before any AI token spent
5. **Never auto-apply** — Draft and assist only. Hard compliance boundary.
6. **No API key, no scraping** — Reading your own authenticated session data, same as a human browsing
7. **Local HTTP server over native messaging** — Simpler to debug, test with curl, inspect with browser devtools

## No Blockers

Unlike the API-key approach, this architecture has **zero external dependencies for data acquisition**. You only need:
- Chrome browser (already have it)
- Active Upwork account (already have it)
- Anthropic API key (for AI analysis — Phase 3)

---

## Multi-Agent Execution via Agent Teams

This project uses **Claude Code Agent Teams** (experimental) for parallel development. Teammates are full Claude Code sessions that communicate with each other, share a task list, and coordinate without manual copy-paste handoffs.

### Prerequisites

Enable Agent Teams in settings.json:
```json
{
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  }
}
```
Requires Claude Code v2.1.32+.

### Team Structure (4 teammates)

Each teammate owns a distinct set of files — no overlapping edits.

| Teammate | Role | Owns |
|----------|------|------|
| **Extension Dev** | Chrome MV3 extension: content script, service worker, IndexedDB, popup | `extension/**` |
| **Pipeline Dev** | Python WAT server + pipeline: Flask server, filter, score, dedup, config | `tools/**` (server + pipeline scripts) |
| **AI Engineer** | LLM prompt architecture, analysis tool, proposal generation, rendering | `tools/build_ai_prompt.py`, `tools/analyze_job_ai.py`, `tools/generate_proposal_draft.py`, `tools/render_job_card.py` |
| **Infra & QA** | Mock data, test harness, notifications, export, security audit, workflows | `.tmp/mock_responses/`, `tools/notify_*.py`, `tools/export_*.py`, `workflows/**`, `tests/` |

### How to Launch

Tell the lead (main session) to create the team:

```
Create an agent team for building the Upwork Job Monitoring Tool.

Spawn 4 teammates:
1. "Extension Dev" — builds the Chrome MV3 extension in extension/
2. "Pipeline Dev" — builds the Python Flask server and filtering pipeline in tools/
3. "AI Engineer" — builds the LLM prompt architecture and analysis tools
4. "Infra & QA" — builds mock data, notifications, workflows, and runs integration tests

Each teammate owns different files (no overlap). Use Sonnet for each teammate.
Require plan approval before they make any changes.

Here's the full architecture:
- Extension intercepts Upwork's GraphQL responses from authenticated session
- Extension POSTs new jobs to localhost:8484 Python server
- Python server filters, scores, deduplicates, runs AI analysis, notifies
- Extension polls GET /matches to render dashboard

Shared contract between Extension Dev and Pipeline Dev:
POST /jobs body: { "jobs": [{ "id", "title", "description", "budget", "client": {...} }] }
GET /matches response: { "matches": [{ job + ai_analysis + score }] }
GET /status response: { "jobs_today", "matches_today", "last_scan" }
```

### Task List (shared across team)

The lead creates these tasks. Teammates self-claim based on their domain.

**Foundation (no dependencies):**
1. Create .env template, .gitignore, requirements.txt — *Infra & QA*
2. Create search_profiles.json and freelancer_profile.json schemas — *Pipeline Dev*
3. Build load_config.py and schema_validator.py — *Pipeline Dev*

**Core Build (depends on Foundation):**
4. Build manifest.json + interceptor.js (GraphQL interception) — *Extension Dev*
5. Build service-worker.js (chrome.alarms, notifications) — *Extension Dev*
6. Build indexeddb.js (O(1) dedup) + bridge.js (HTTP POST) — *Extension Dev*
7. Build popup.html + popup.js — *Extension Dev*
8. Build local_server.py (Flask, POST /jobs, GET /matches, GET /status) — *Pipeline Dev*
9. Build filter_jobs.py (hard filters) — *Pipeline Dev*
10. Build score_jobs.py (relevance scoring) — *Pipeline Dev*
11. Build job_ledger.py (dedup + state management) — *Pipeline Dev*
12. Build mock Upwork GraphQL responses — *Infra & QA*
13. Build curl test scripts for server endpoints — *Infra & QA*

**AI Layer (depends on task 8):**
14. Build build_ai_prompt.py (prompt construction) — *AI Engineer*
15. Build analyze_job_ai.py (LLM call + JSON schema enforcement) — *AI Engineer*
16. Build generate_proposal_draft.py (proposal refinement) — *AI Engineer*
17. Build render_job_card.py (intel card formatting) — *AI Engineer*

**Notifications & Export (depends on tasks 8-11):**
18. Build notify_desktop.py — *Infra & QA*
19. Build notify_telegram.py — *Infra & QA*
20. Build notify_email.py — *Infra & QA*
21. Build export_to_sheets.py — *Infra & QA*

**Workflows (depends on respective tools):**
22. Write all workflow SOPs — *Infra & QA*

**Integration & QA (depends on all above):**
23. End-to-end integration test: extension -> server -> AI -> notification — *Infra & QA*
24. Security audit: CORS, secrets, content script safety — *Infra & QA*

### Inter-Teammate Communication

Teammates message each other directly (not through the lead):

- **Pipeline Dev → Extension Dev**: "Here's the exact POST /jobs request schema and GET /matches response format"
- **AI Engineer → Pipeline Dev**: "analyze_job_ai.py is ready — here's how to call it from local_server.py and the JSON output schema"
- **Infra & QA → All**: "Mock data is in .tmp/mock_responses/ — use these for local testing"
- **Extension Dev → Pipeline Dev**: "Here's the actual GraphQL response structure from Upwork — adjust your job object schema"

### Execution Flow

```
Lead creates team + task list
    │
    ▼
All 4 teammates start in parallel:
    ├── Extension Dev: claims tasks 4-7 (extension files)
    ├── Pipeline Dev: claims tasks 2-3, 8-11 (configs + server + pipeline)
    ├── AI Engineer: waits for task 8, then claims 14-17 (AI tools)
    └── Infra & QA: claims tasks 1, 12-13, 18-21, 22 (infra + notifications + workflows)
    │
    ▼
As teammates finish, they self-claim remaining tasks.
Task dependencies auto-resolve (e.g., task 14 unblocks when task 8 completes).
    │
    ▼
Final integration: Infra & QA runs end-to-end test (task 23) + security audit (task 24)
    │
    ▼
Lead synthesizes results, resolves any conflicts, cleans up team.
```

### Quality Gates

Use hooks to enforce quality before tasks are marked complete:

- **TaskCompleted hook**: Reject task completion if code has no error handling, if Python tools don't read config from .env, or if extension files reference hardcoded URLs
- **TeammateIdle hook**: If a teammate finishes early, redirect them to help with integration testing

### Display Mode

For best visibility, use **split panes** (requires tmux or iTerm2):
```json
{ "teammateMode": "tmux" }
```

Or use **in-process mode** (any terminal): press Shift+Down to cycle between teammates.

---

## Build Order (with Agent Teams)

```
Lead creates team + assigns 24 tasks with dependencies
    │
    ▼
┌──────────────────────────────────────────────────────────┐
│  ALL 4 TEAMMATES WORK IN PARALLEL                        │
│                                                          │
│  Extension Dev ──── tasks 4,5,6,7 ──────────────── done  │
│  Pipeline Dev ───── tasks 2,3,8,9,10,11 ────────── done  │
│  AI Engineer ────── tasks 14,15,16,17 (after 8) ── done  │
│  Infra & QA ─────── tasks 1,12,13,18-22 ────────── done  │
│                                                          │
│  Dependencies auto-resolve as tasks complete.            │
│  Teammates communicate API contracts directly.           │
└──────────────────────────────────────────────────────────┘
    │
    ▼
Infra & QA: Integration test (task 23) + Security audit (task 24)
    │
    ▼
Lead: Review, merge, clean up team
```
