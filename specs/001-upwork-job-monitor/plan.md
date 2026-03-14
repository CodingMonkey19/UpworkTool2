# Implementation Plan: Upwork Job Monitoring & AI Proposal Intelligence

**Branch**: `001-upwork-job-monitor` | **Date**: 2026-03-14 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-upwork-job-monitor/spec.md`

## Summary

Build a hybrid Chrome Extension + Python pipeline that passively captures Upwork job data from the freelancer's authenticated browsing session, filters and scores jobs against configurable niche criteria, generates AI-powered job analysis and proposal drafts via Claude API, and delivers multi-channel notifications. The architecture avoids API keys or scraping by intercepting the browser's own GraphQL responses, processing everything locally.

## Technical Context

**Language/Version**: Python 3.11+ (pipeline server), JavaScript ES2022 (Chrome Extension MV3)
**Primary Dependencies**: Flask (HTTP server), python-dotenv (config), anthropic (AI), plyer (desktop notifications), jsonschema (validation), requests (HTTP); Chrome Extension APIs (alarms, notifications, storage, IndexedDB)
**Storage**: IndexedDB (browser-side dedup), JSON flat files in `.tmp/` (server-side ledger, config, AI cache)
**Testing**: pytest (Python pipeline unit/integration tests), manual + curl (extension and server endpoints)
**Target Platform**: Windows 10+ desktop with Chrome browser
**Project Type**: Hybrid desktop tool — Chrome Extension (data capture) + Local Python server (processing pipeline)
**Performance Goals**: 20 jobs filtered+scored in <5 seconds; AI analysis <30 seconds per job; notification delivery <3 seconds after scoring
**Constraints**: Local-only operation, no external servers for data capture; never auto-submit proposals; max 3 AI analyses per cycle to manage API costs; 30-second polling interval
**Scale/Scope**: Single freelancer user, ~100-200 jobs captured per day, ~10-20 matches per day, ~5-10 AI analyses per day

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Code Quality | PASS | Python follows PEP 8 with type hints; JS follows standard ES module patterns; all tools are single-responsibility scripts per WAT framework |
| II. Testing Standards | PASS | pytest unit tests for filter_jobs, score_jobs, job_ledger, schema_validator; integration tests for full pipeline (mock job -> filter -> score -> notify); curl test scripts for server endpoints |
| III. UX Consistency | PASS | Extension uses consistent popup and dashboard UI patterns; notification format is uniform across desktop/Telegram/email via shared render_job_card.py; status display consistent between popup and dashboard |
| IV. Performance | PASS | Dual dedup prevents redundant processing; deterministic filters eliminate 80-90% before AI; batch processing target <5s for 20 jobs; AI caching prevents re-analysis; 30s alarm-based polling avoids busy loops |
| Additional: No overlapping deps | PASS | Python and JS stacks are fully separate; no overlapping concerns between extension and server |

No violations. Complexity Tracking section not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-upwork-job-monitor/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── extension-server-api.md
│   └── ai-output-schema.md
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
extension/
├── manifest.json
├── background/
│   └── service-worker.js
├── content/
│   └── interceptor.js
├── lib/
│   ├── indexeddb.js
│   └── bridge.js
├── popup/
│   ├── popup.html
│   └── popup.js
├── dashboard/
│   ├── dashboard.html
│   └── dashboard.js
└── icons/

tools/
├── local_server.py
├── load_config.py
├── schema_validator.py
├── filter_jobs.py
├── score_jobs.py
├── job_ledger.py
├── upwork_url_builder.py
├── build_ai_prompt.py
├── analyze_job_ai.py
├── generate_proposal_draft.py
├── render_job_card.py
├── notify_desktop.py
├── notify_telegram.py
├── notify_email.py
└── export_to_sheets.py

workflows/
├── setup_environment.md
├── configure_search_profiles.md
├── configure_freelancer_profile.md
├── extension_data_flow.md
├── install_extension.md
├── monitor_new_jobs.md
├── filter_and_score_jobs.md
├── manage_job_ledger.md
├── analyze_job_with_ai.md
├── generate_proposal.md
└── notify_new_matches.md

.tmp/
├── search_profiles.json
├── freelancer_profile.json
├── job_ledger.json
└── ai_cache/

tests/
├── test_filter_jobs.py
├── test_score_jobs.py
├── test_job_ledger.py
├── test_schema_validator.py
├── test_server_endpoints.py
└── mock_data/
    └── sample_graphql_response.json
```

**Structure Decision**: Custom hybrid structure — `extension/` for the Chrome MV3 extension, `tools/` for Python WAT pipeline scripts, `workflows/` for markdown SOPs, `.tmp/` for runtime data. This follows the WAT framework convention (Workflows + Agent + Tools) rather than a standard web app layout.
