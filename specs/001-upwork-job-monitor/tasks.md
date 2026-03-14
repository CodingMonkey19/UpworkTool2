# Tasks: Upwork Job Monitoring & AI Proposal Intelligence

**Input**: Design documents from `/specs/001-upwork-job-monitor/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Included per constitution principle II (Testing Standards): all features MUST include unit and/or integration tests.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, dependencies, and configuration templates

- [ ] T001 Create requirements.txt with flask, python-dotenv, anthropic, plyer, jsonschema, requests, gspread, google-auth, flask-cors, pytest in requirements.txt
- [ ] T002 [P] Create .env.example with all config keys (ANTHROPIC_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, SMTP_*, SERVER_PORT, RELEVANCE_THRESHOLD, MAX_AI_PER_CYCLE) in .env.example
- [ ] T003 [P] Create .gitignore with .env, credentials.json, token.json, .tmp/, __pycache__/, node_modules/, .venv/ in .gitignore
- [ ] T004 [P] Create directory structure: tools/, workflows/, .tmp/, .tmp/ai_cache/, extension/, extension/background/, extension/content/, extension/lib/, extension/popup/, extension/dashboard/, extension/icons/, tests/, tests/mock_data/
- [ ] T005 [P] Create sample search_profiles.json with example Python Backend profile in .tmp/search_profiles.json
- [ ] T006 [P] Create sample freelancer_profile.json with placeholder values in .tmp/freelancer_profile.json

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 Implement schema_validator.py with JSON Schema definitions for JobPosting, SearchProfile, FreelancerProfile, AIAnalysis and validate() function in tools/schema_validator.py
- [ ] T008 Implement load_config.py: load_search_profiles(), load_freelancer_profile(), load_env_config() reading from .tmp/ and .env in tools/load_config.py
- [ ] T009 [P] Implement upwork_url_builder.py: build_job_url(job_id, ciphertext) returning Upwork job URL in tools/upwork_url_builder.py
- [ ] T010 [P] Create sample_graphql_response.json with realistic mock Upwork GraphQL job data (5 jobs with full client objects) in tests/mock_data/sample_graphql_response.json
- [ ] T011 Implement job_ledger.py: JobLedger class with is_new(id), record(job, score), update_status(id, status), get_matches(limit, since, status), get_stats(), purge_expired(days), save(), load() methods using .tmp/job_ledger.json in tools/job_ledger.py
- [ ] T012 [P] Write unit tests for schema_validator.py: test valid/invalid JobPosting, SearchProfile, FreelancerProfile, AIAnalysis schemas in tests/test_schema_validator.py
- [ ] T013 [P] Write unit tests for job_ledger.py: test is_new, record, update_status, purge_expired, duplicate rejection in tests/test_job_ledger.py

**Checkpoint**: Foundation ready — config loading, schema validation, ledger, and URL builder all functional

---

## Phase 3: User Story 1 — Real-Time Job Capture and Deduplication (Priority: P1) MVP

**Goal**: Extension captures job data from authenticated Upwork session, deduplicates in browser, and forwards new jobs to local Python server

**Independent Test**: Browse Upwork job search pages and verify job data appears in local server logs and job_ledger.json

### Implementation for User Story 1

- [ ] T014 [US1] Create manifest.json with MV3 config: host_permissions for upwork.com, permissions for alarms/notifications/storage, content_scripts with world MAIN matching upwork.com/nx/search/jobs/* and upwork.com/jobs/*, service_worker registration in extension/manifest.json
- [ ] T015 [US1] Implement indexeddb.js: openDB(), isKnown(jobId), markSeen(jobId), clearOlderThan(days) using seen_jobs object store with jobId primary key in extension/lib/indexeddb.js
- [ ] T016 [US1] Implement bridge.js: postJobs(jobs) sending HTTP POST to localhost:8484/jobs, getStatus() polling GET /status, getMatches(params) fetching GET /matches, with retry logic and error handling in extension/lib/bridge.js
- [ ] T017 [US1] Implement interceptor.js: monkey-patch window.fetch to intercept Upwork GraphQL responses, extract job arrays from marketplaceJobPostingsSearch responses, check IndexedDB dedup via isKnown(), forward new jobs via bridge.postJobs(), include DOM fallback parser for job detail pages in extension/content/interceptor.js
- [ ] T018 [US1] Implement service-worker.js: register chrome.alarms at 30s interval, on alarm send message to active Upwork tab to re-read page data, handle chrome.notifications creation when server responds with matches in extension/background/service-worker.js
- [ ] T019 [US1] Implement local_server.py: Flask app on port 8484 with CORS, POST /jobs endpoint (validate input, call job_ledger.is_new, record new jobs, return new_matches/duplicates_skipped), GET /status endpoint, GET /matches endpoint, PATCH /jobs/<id>/status endpoint in tools/local_server.py
- [ ] T020 [US1] Implement popup.html and popup.js: show connection status (connected/disconnected to server), jobs scanned today, matches found today, last scan timestamp, fetched via bridge.getStatus() in extension/popup/popup.html and extension/popup/popup.js
- [ ] T021 [US1] Create extension icons (16x16, 48x48, 128x128 placeholder PNGs) in extension/icons/
- [ ] T022 [US1] Write integration test for POST /jobs endpoint: send mock job batch, verify response contains new_matches and duplicates_skipped, verify jobs recorded in ledger in tests/test_server_endpoints.py
- [ ] T023 [US1] Write workflow SOP for extension installation and data flow in workflows/install_extension.md and workflows/extension_data_flow.md

**Checkpoint**: Extension captures jobs from Upwork, deduplicates in browser, POSTs to local server. Server records in ledger. Popup shows stats.

---

## Phase 4: User Story 2 — Configurable Job Filtering and Relevance Scoring (Priority: P2)

**Goal**: Incoming jobs are automatically filtered against search profiles and scored for relevance

**Independent Test**: Send sample jobs via curl to POST /jobs, verify filtered-out count and relevance scores in response

### Implementation for User Story 2

- [ ] T024 [US2] Implement filter_jobs.py: filter_job(job, profiles) applying hard-reject rules: budget below floor, excluded keywords in title/description (case-insensitive), wrong experience level, over max_proposals, location not in whitelist. Returns (passed: bool, rejection_reason: str) in tools/filter_jobs.py
- [ ] T025 [US2] Implement score_jobs.py: score_job(job, profiles) with weighted algorithm: keyword match in title (2x weight) vs description (1x), client quality signals (total_spent > 10K bonus, feedback > 4.5 bonus, payment_verified bonus, hire_rate > 0.5 bonus). Returns float 0.0-1.0 in tools/score_jobs.py
- [ ] T026 [US2] Integrate filter_jobs and score_jobs into local_server.py POST /jobs handler: after dedup, run filter_job() on each new job, then score_job() on passing jobs, include score in response and ledger entry in tools/local_server.py
- [ ] T027 [US2] Write unit tests for filter_jobs.py: test budget floor rejection, excluded keyword rejection, experience level filter, max proposals filter, location whitelist, passing job in tests/test_filter_jobs.py
- [ ] T028 [US2] Write unit tests for score_jobs.py: test title keyword 2x boost, description keyword 1x, client quality signal boosts, normalized 0-1 range, edge cases (missing client data) in tests/test_score_jobs.py
- [ ] T029 [US2] Write workflow SOP for configuring search profiles and understanding filter/score logic in workflows/configure_search_profiles.md and workflows/filter_and_score_jobs.md

**Checkpoint**: Jobs are filtered and scored. Non-matching jobs rejected. Matching jobs have meaningful relevance scores.

---

## Phase 5: User Story 3 — Desktop Notifications for Matched Jobs (Priority: P3)

**Goal**: Instant desktop notifications when a high-relevance job is detected

**Independent Test**: Send a high-scoring job via curl, verify desktop notification appears with correct details

### Implementation for User Story 3

- [ ] T030 [US3] Implement notify_desktop.py: send_notification(job, score, url) using plyer.notification.notify() with title containing job title and score, message with budget and client summary, timeout 10s in tools/notify_desktop.py
- [ ] T031 [US3] Integrate notify_desktop into local_server.py POST /jobs handler: after scoring, if score >= RELEVANCE_THRESHOLD from config, call send_notification() and update ledger with notifications_sent in tools/local_server.py
- [ ] T032 [US3] Write workflow SOP for the main monitoring pipeline: receive -> dedup -> filter -> score -> notify in workflows/monitor_new_jobs.md

**Checkpoint**: High-relevance jobs trigger desktop notifications with job title, budget, and score. Low-scoring jobs are silent.

---

## Phase 6: User Story 4 — AI-Powered Job Analysis and Proposal Drafting (Priority: P4)

**Goal**: Top matched jobs receive AI analysis with structured intelligence and personalized proposal drafts

**Independent Test**: Feed sample jobs through AI pipeline, validate JSON output against schema, verify proposals reference specific job details

### Implementation for User Story 4

- [ ] T033 [US4] Implement build_ai_prompt.py: build_system_prompt(freelancer_profile, ai_schema) and build_user_message(job) assembling the system and user prompts per contracts/ai-output-schema.md in tools/build_ai_prompt.py
- [ ] T034 [US4] Implement analyze_job_ai.py: analyze_job(job, freelancer_profile) calling Anthropic Claude API with structured prompt, parsing JSON response, validating against AIAnalysis schema, retrying up to 3x on malformed output, caching results to .tmp/ai_cache/{job_id}.json in tools/analyze_job_ai.py
- [ ] T035 [US4] Implement generate_proposal_draft.py: refine_proposal(ai_analysis, job) post-processing the AI proposal draft — strip generic greetings, ensure job-specific references, format for Upwork submission character limits in tools/generate_proposal_draft.py
- [ ] T036 [US4] Implement render_job_card.py: render_text(job, score, ai_analysis) and render_html(job, score, ai_analysis) formatting complete intel cards with Metadata Header, Client Intelligence, AI Insights, Proposal Draft sections in tools/render_job_card.py
- [ ] T037 [US4] Integrate AI pipeline into local_server.py: after scoring, select top MAX_AI_PER_CYCLE jobs above threshold, check ai_cache first, run analyze_job for uncached, attach ai_analysis to GET /matches response in tools/local_server.py
- [ ] T038 [US4] Write workflow SOPs for AI analysis and proposal generation in workflows/analyze_job_with_ai.md and workflows/generate_proposal.md
- [ ] T039 [US4] Write workflow SOP for configuring freelancer profile in workflows/configure_freelancer_profile.md

**Checkpoint**: Top matched jobs get AI analysis. Proposals are personalized with job-specific details. Results cached and served via GET /matches.

---

## Phase 7: User Story 5 — Multi-Channel Notifications (Priority: P5)

**Goal**: Telegram and email notifications extend reach beyond desktop

**Independent Test**: Trigger a matched job, verify Telegram message and email arrive with correct formatting

### Implementation for User Story 5

- [ ] T040 [P] [US5] Implement notify_telegram.py: send_telegram(job, score, ai_analysis, url) posting formatted Markdown intel card to Telegram Bot API using requests, reading bot token and chat ID from .env in tools/notify_telegram.py
- [ ] T041 [P] [US5] Implement notify_email.py: send_email(job, score, ai_analysis, url) sending HTML-formatted intel card via SMTP, reading SMTP config from .env in tools/notify_email.py
- [ ] T042 [US5] Integrate multi-channel notifications into local_server.py: after scoring, call enabled notification channels (desktop always, telegram if configured, email if configured), update ledger notifications_sent list in tools/local_server.py
- [ ] T043 [US5] Write workflow SOP for multi-channel notification setup and tier system in workflows/notify_new_matches.md

**Checkpoint**: Matched jobs trigger notifications on all configured channels. Each channel independently toggleable.

---

## Phase 8: User Story 6 — Job Lifecycle Tracking and Export (Priority: P6)

**Goal**: Track jobs through lifecycle states and export to Google Sheets

**Independent Test**: Process jobs, update statuses via PATCH endpoint, trigger export, verify spreadsheet data

### Implementation for User Story 6

- [ ] T044 [US6] Implement export_to_sheets.py: export_matches(ledger, spreadsheet_id) using gspread with service account credentials from .tmp/credentials.json, appending rows with job metadata, score, AI summary, status, transition timestamps in tools/export_to_sheets.py
- [ ] T045 [US6] Add POST /export endpoint to local_server.py triggering export_to_sheets for all jobs with status != "archived" in tools/local_server.py
- [ ] T046 [US6] Write workflow SOP for job lifecycle management and export setup in workflows/manage_job_ledger.md

**Checkpoint**: Jobs track through new -> notified -> opened -> applied -> archived. Export populates Google Sheets with full pipeline data.

---

## Phase 9: User Story 7 — In-Browser Dashboard (Priority: P7)

**Goal**: Extension dashboard showing matched jobs with AI analysis and editable proposals

**Independent Test**: Process jobs with AI analysis, open dashboard, verify all matches display with intelligence cards and proposal studio

### Implementation for User Story 7

- [ ] T047 [US7] Implement dashboard.html: full-page layout with status bar (jobs today, matches today, last scan), match list with cards (Metadata Header, Client Intelligence, AI Insights, Proposal Studio with editable textarea) in extension/dashboard/dashboard.html
- [ ] T048 [US7] Implement dashboard.js: poll GET /matches on load and every 30s, render match cards, handle proposal editing, call PATCH /jobs/{id}/status when user marks job as opened/applied/archived in extension/dashboard/dashboard.js
- [ ] T049 [US7] Register dashboard page in manifest.json as chrome_url_overrides or add dashboard link to popup.html in extension/manifest.json and extension/popup/popup.html

**Checkpoint**: Dashboard shows all matched jobs with full intelligence cards. Proposals are editable. Status updates flow back to server.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T050 [P] Write setup environment workflow SOP with full install steps in workflows/setup_environment.md
- [ ] T051 [P] Add error handling for Upwork session expiry detection in extension/content/interceptor.js — detect auth errors in GraphQL responses, show notification to re-authenticate
- [ ] T052 [P] Add server connection retry queue in extension/lib/bridge.js — queue failed POSTs and retry when server becomes available
- [ ] T053 Run all pytest tests and verify pass: test_schema_validator, test_job_ledger, test_filter_jobs, test_score_jobs, test_server_endpoints
- [ ] T054 Manual end-to-end integration test: load extension, browse Upwork, verify capture -> dedup -> filter -> score -> notify -> AI analysis -> dashboard display

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational phase — builds extension + server skeleton
- **US2 (Phase 4)**: Depends on US1 (needs server + ledger infrastructure)
- **US3 (Phase 5)**: Depends on US2 (needs scoring to determine threshold)
- **US4 (Phase 6)**: Depends on US2 (needs scored jobs to select top N)
- **US5 (Phase 7)**: Depends on US3 (extends notification system)
- **US6 (Phase 8)**: Depends on US1 (needs ledger with status tracking)
- **US7 (Phase 9)**: Depends on US1 (needs GET /matches endpoint + data)
- **Polish (Phase 10)**: Depends on all user stories being complete

### Parallel Opportunities

- **Phase 1**: T002, T003, T004, T005, T006 can all run in parallel
- **Phase 2**: T009, T010, T012, T013 can run in parallel (after T007, T008, T011)
- **Phase 3**: T014, T015, T016 can be worked on in parallel (different files); T017 depends on T015+T016
- **Phase 4**: T024 and T025 can run in parallel; T027 and T028 can run in parallel
- **Phase 7**: T040 and T041 can run in parallel

### Within Each User Story

- Models/infrastructure before services
- Services before endpoint integration
- Core implementation before tests
- Tests before workflow docs
- Story complete before moving to next priority

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (capture + dedup + server)
4. **STOP and VALIDATE**: Test extension captures and forwards jobs correctly
5. This alone delivers value: automatic job tracking without manual effort

### Incremental Delivery

1. Setup + Foundational -> Foundation ready
2. Add US1 -> Test independently -> Extension captures jobs (MVP!)
3. Add US2 -> Test independently -> Jobs filtered and scored
4. Add US3 -> Test independently -> Desktop notifications working
5. Add US4 -> Test independently -> AI proposals generating
6. Add US5 -> Test independently -> Telegram/email alerts
7. Add US6 -> Test independently -> Lifecycle tracking + export
8. Add US7 -> Test independently -> Dashboard live
9. Each story adds value without breaking previous stories

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Constitution mandates tests for all features (Principle II)
- FR-018: NEVER auto-submit proposals — dashboard provides draft-only editing
