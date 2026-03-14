# Feature Specification: Upwork Job Monitoring & AI Proposal Intelligence

**Feature Branch**: `001-upwork-job-monitor`
**Created**: 2026-03-14
**Status**: Draft
**Input**: User description: "Real-time Upwork job monitoring tool with AI-powered proposal generation using a hybrid Chrome Extension + Python pipeline architecture"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Real-Time Job Capture and Deduplication (Priority: P1)

As a freelancer browsing Upwork, I want new job postings to be automatically captured from my authenticated session so that I never miss a relevant opportunity while I'm logged in.

The system passively monitors my active Upwork browsing session and extracts structured job data (title, description, budget, client history, proposal count) as I browse job search pages and individual job listings. Jobs are deduplicated at two levels: once in the browser to prevent redundant processing, and once server-side to maintain an authoritative record.

**Why this priority**: Without data capture, nothing else works. This is the foundational data pipeline that feeds every downstream feature. Even as a standalone MVP, automatic capture and dedup eliminates the manual effort of tracking which jobs have already been seen.

**Independent Test**: Can be fully tested by browsing Upwork job search pages and verifying that job data appears in the local pipeline. Delivers immediate value by eliminating manual job tracking.

**Acceptance Scenarios**:

1. **Given** the freelancer is logged into Upwork and browsing job search results, **When** the page loads job listings, **Then** structured job data (title, description, budget, client info) is captured and forwarded to the local pipeline within 5 seconds.
2. **Given** a job has already been captured in a previous browsing cycle, **When** the same job appears again, **Then** the system suppresses the duplicate at the browser level and does not re-process it.
3. **Given** the local pipeline is not running, **When** the browser captures new jobs, **Then** the browser retains the data and retries delivery when the pipeline becomes available, or logs an error visible to the user.
4. **Given** the freelancer navigates to an individual job detail page, **When** the page loads, **Then** enriched job data (full description, client spend history, hire rate, payment verification) is captured.

---

### User Story 2 - Configurable Job Filtering and Relevance Scoring (Priority: P2)

As a freelancer, I want incoming jobs to be automatically filtered against my target niche criteria and scored for relevance so that I only see opportunities worth my time.

The freelancer configures search profiles defining keywords, budget floors, excluded terms, experience level preferences, location whitelists, and maximum proposal count thresholds. Each captured job passes through hard filters (immediate accept/reject) and then a relevance scoring algorithm that weights title matches higher than description matches and factors in client quality signals (spend history, feedback rating, payment verification).

**Why this priority**: Raw job capture without filtering creates noise. Filtering and scoring transform the data stream into actionable intelligence, surfacing only the 10-20% of jobs that match the freelancer's niche.

**Independent Test**: Can be tested by sending sample job data through the pipeline with different filter profiles, verifying that non-matching jobs are rejected, and matching jobs receive meaningful relevance scores.

**Acceptance Scenarios**:

1. **Given** a search profile with a minimum budget of $500, **When** a job with a budget of $200 arrives, **Then** the job is rejected and not surfaced to the freelancer.
2. **Given** a search profile with excluded keyword "Wordpress", **When** a job titled "Wordpress site redesign" arrives, **Then** the job is rejected.
3. **Given** two matching jobs where Job A has the target keyword in the title and Job B has it only in the description, **When** both are scored, **Then** Job A receives a higher relevance score than Job B.
4. **Given** a client with $100K+ total spend, 4.8+ feedback rating, and verified payment, **When** their job is scored, **Then** client quality signals boost the overall relevance score.
5. **Given** a job with 20+ proposals already submitted, **When** the freelancer's profile sets a max proposal threshold of 15, **Then** the job is filtered out.

---

### User Story 3 - Desktop Notifications for Matched Jobs (Priority: P3)

As a freelancer, I want to receive instant desktop notifications when a high-relevance job is detected so that I can review and apply quickly before competition increases.

When a job passes filtering and scores above the relevance threshold, the system immediately sends a desktop notification containing the job title, budget, client quality summary, and relevance score. The notification links directly to the job on Upwork.

**Why this priority**: Time-to-apply is critical on Upwork. Desktop notifications close the gap between job capture and freelancer awareness, enabling faster responses especially for high-value opportunities.

**Independent Test**: Can be tested by triggering a high-scoring job through the pipeline and verifying that a desktop notification appears with correct job details and a clickable link.

**Acceptance Scenarios**:

1. **Given** a job scores above the relevance threshold, **When** the scoring pipeline completes, **Then** a desktop notification appears within 3 seconds containing the job title, budget range, and relevance score.
2. **Given** a desktop notification is displayed, **When** the freelancer clicks it, **Then** the Upwork job listing opens in the default browser.
3. **Given** a job scores below the relevance threshold, **When** the scoring pipeline completes, **Then** no desktop notification is sent for that job.

---

### User Story 4 - AI-Powered Job Analysis and Proposal Drafting (Priority: P4)

As a freelancer, I want an AI assistant to analyze matched jobs and draft personalized proposals so that I can apply faster with higher-quality submissions.

For jobs scoring above the relevance threshold, the system sends job details and client data along with the freelancer's profile (skills, portfolio, tone preferences) to an AI service. The AI returns a structured analysis including: opportunity summary, likely client pain points, urgency assessment, a personalized proposal hook, strategic talking points, anticipated objections with rebuttals, and a full 3-paragraph proposal draft tailored to the specific job.

Only the top N matches per cycle receive AI analysis (default: 3) to manage costs. AI results are cached to avoid re-analyzing the same job.

**Why this priority**: AI analysis transforms raw job data into competitive intelligence. Personalized proposals significantly outperform generic templates on Upwork, but writing them manually is time-consuming. This feature multiplies the freelancer's effective application rate.

**Independent Test**: Can be tested by feeding sample matched jobs through the AI pipeline and validating that the output contains all required analysis fields, references specific job details, and produces proposals that avoid generic language.

**Acceptance Scenarios**:

1. **Given** a matched job with complete data (title, description, budget, client history), **When** the AI analysis runs, **Then** the output includes all required fields: opportunity summary, pain points (3), client priority, urgency level, proposal hook, talking points (3), objections with rebuttals (2), and a full proposal draft.
2. **Given** a proposal draft is generated, **When** the freelancer reviews it, **Then** the draft references specific details from the job posting (not generic filler) and avoids generic greetings like "Dear Hiring Manager".
3. **Given** the AI service returns malformed output, **When** the system detects the error, **Then** it retries up to 3 times before marking the analysis as failed and notifying the freelancer.
4. **Given** 10 jobs pass filtering in a single cycle, **When** the AI pipeline runs, **Then** only the top 3 (by relevance score) receive AI analysis to manage costs.
5. **Given** a job has already been analyzed by the AI, **When** the same job is encountered again, **Then** the cached analysis is returned without making a new AI request.

---

### User Story 5 - Multi-Channel Notifications (Priority: P5)

As a freelancer, I want to receive job match alerts via Telegram and/or email in addition to desktop notifications so that I stay informed even when away from my computer.

The system supports configurable notification channels. Telegram alerts include a formatted intelligence card with job metadata, client summary, AI insights, and a direct link. Email alerts provide the same information in a rich HTML format. Each channel can be independently enabled or disabled.

**Why this priority**: Desktop notifications only work when the freelancer is at their computer. Telegram and email extend reach to mobile devices, ensuring no high-value opportunity is missed regardless of the freelancer's location.

**Independent Test**: Can be tested by triggering a matched job and verifying that notifications arrive on configured Telegram and email channels with correct formatting and content.

**Acceptance Scenarios**:

1. **Given** Telegram notifications are configured with a valid bot token and chat ID, **When** a high-relevance job is matched, **Then** a formatted message appears in the configured Telegram chat within 10 seconds.
2. **Given** email notifications are configured, **When** a high-relevance job is matched, **Then** an email arrives containing job details, client intelligence, and AI analysis (if available).
3. **Given** a notification channel is disabled in configuration, **When** a job is matched, **Then** no notification is sent through that disabled channel.

---

### User Story 6 - Job Lifecycle Tracking and Export (Priority: P6)

As a freelancer, I want to track the status of every captured job through its lifecycle (new, notified, opened, applied, archived) and export my pipeline to a cloud spreadsheet so that I can measure my application funnel and track outcomes.

The system maintains a ledger of all captured jobs with status transitions. The freelancer can update job statuses (e.g., mark as "applied" or "archived"). Job data and AI analysis can be exported to a cloud spreadsheet for long-term tracking, funnel analysis, and reporting.

**Why this priority**: Tracking application outcomes enables the freelancer to refine their targeting strategy over time, identify which job types yield the best results, and maintain a professional record of their prospecting activity.

**Independent Test**: Can be tested by processing several jobs through the pipeline, updating their statuses, and exporting to a spreadsheet. Verify that all status transitions are recorded and export data is complete and accurate.

**Acceptance Scenarios**:

1. **Given** a job enters the pipeline, **When** it is first recorded, **Then** its status is set to "new" with a timestamp.
2. **Given** a job has been notified to the freelancer, **When** the notification is sent, **Then** the ledger updates the job status to "notified".
3. **Given** the freelancer marks a job as "applied", **When** the status update is processed, **Then** the ledger records the transition with a timestamp.
4. **Given** an export is triggered, **When** job data is written to the cloud spreadsheet, **Then** it includes job metadata, relevance score, AI analysis summary, current status, and all status transition timestamps.
5. **Given** jobs older than 30 days with status "archived", **When** a cleanup runs, **Then** those jobs are purged from the active ledger.

---

### User Story 7 - In-Browser Dashboard (Priority: P7)

As a freelancer, I want to view my matched jobs, AI analyses, and proposal drafts in a dashboard within the browser extension so that I have a single interface for reviewing opportunities and preparing applications.

The dashboard presents matched jobs with metadata headers, client intelligence cards, AI insight panels, and a proposal studio where the freelancer can review and refine AI-generated proposals before submitting them on Upwork. The dashboard polls the pipeline for the latest matches and displays real-time status information (jobs scanned today, matches found, last scan time).

**Why this priority**: While notifications push information to the freelancer, the dashboard provides a pull-based interface for reviewing the full pipeline state, comparing opportunities, and refining proposals before submission.

**Independent Test**: Can be tested by processing several jobs through the pipeline with AI analysis, then opening the dashboard and verifying that all matched jobs appear with their full intelligence cards and proposal drafts.

**Acceptance Scenarios**:

1. **Given** the pipeline has processed 5 matched jobs with AI analysis, **When** the freelancer opens the dashboard, **Then** all 5 jobs appear with their metadata, relevance scores, and AI analysis.
2. **Given** a matched job has an AI-generated proposal, **When** the freelancer views the proposal in the dashboard, **Then** the full proposal draft is displayed and editable.
3. **Given** the dashboard is open, **When** a new match is processed by the pipeline, **Then** the dashboard updates to show the new match within 30 seconds.
4. **Given** the dashboard is open, **When** the freelancer views the status bar, **Then** it displays the count of jobs scanned today, matches found today, and the timestamp of the last scan.

---

### Edge Cases

- What happens when the freelancer's Upwork session expires or they log out mid-monitoring? The system MUST detect the loss of authenticated context and pause data capture, notifying the user to re-authenticate.
- What happens when the local pipeline server is unreachable? The browser-side component MUST queue captured jobs locally and retry delivery, or clearly indicate the disconnection to the user.
- What happens when the AI service is unavailable or rate-limited? The system MUST process jobs through filtering and scoring normally, skip AI analysis gracefully, and retry AI analysis when the service recovers.
- What happens when a job posting is removed from Upwork after capture? The system MUST retain the captured data in the ledger and mark the job as "expired" if a subsequent check reveals removal.
- What happens when the freelancer has no search profiles configured? The system MUST reject all incoming jobs and prompt the user to configure at least one search profile.
- What happens when two browser tabs are open on Upwork simultaneously? The system MUST deduplicate jobs across tabs to prevent double-processing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST capture structured job data (title, description, budget, client info, proposal count, job type, experience level) from the freelancer's authenticated Upwork browsing session without requiring separate credentials or API keys.
- **FR-002**: System MUST deduplicate captured jobs at two levels: once in the browser (to prevent redundant network calls) and once server-side (as the authoritative dedup layer with persistent state).
- **FR-003**: System MUST support configurable search profiles defining: target keywords, budget floor, excluded terms, experience level filter, client location whitelist, and maximum proposal count threshold.
- **FR-004**: System MUST support a freelancer profile containing: skills, portfolio links, past project descriptions, and tone/style preferences for AI-generated content.
- **FR-005**: System MUST filter incoming jobs against active search profiles using hard-reject rules (budget below floor, excluded keywords present, wrong experience level, over proposal threshold).
- **FR-006**: System MUST score filtered jobs for relevance using a weighted algorithm that prioritizes title keyword matches over description matches and incorporates client quality signals (total spend, feedback rating, payment verification, hire history).
- **FR-007**: System MUST send desktop notifications for jobs scoring above the configurable relevance threshold, including job title, budget, client summary, and a direct link to the Upwork listing.
- **FR-008**: System MUST send the top N matched jobs per processing cycle (configurable, default 3) to an AI service for structured analysis including: opportunity summary, pain points, urgency assessment, proposal hook, talking points, objections with rebuttals, and a full proposal draft.
- **FR-009**: System MUST validate AI output against a defined schema and retry up to 3 times on malformed responses before marking the analysis as failed.
- **FR-010**: System MUST cache AI analysis results to prevent redundant analysis of previously processed jobs.
- **FR-011**: System MUST support Telegram notifications with formatted intelligence cards containing job metadata, client summary, and AI insights.
- **FR-012**: System MUST support email notifications with HTML-formatted job intelligence.
- **FR-013**: System MUST maintain a job ledger tracking each job's lifecycle status: new, notified, opened, applied, archived, expired.
- **FR-014**: System MUST support exporting job data, scores, AI analyses, and status history to a cloud spreadsheet.
- **FR-015**: System MUST provide an in-browser dashboard showing matched jobs with metadata, client intelligence, AI analysis, and editable proposal drafts.
- **FR-016**: System MUST display real-time pipeline status (jobs scanned today, matches found today, last scan timestamp) in both the browser popup and dashboard.
- **FR-017**: System MUST automatically refresh job data on a configurable interval (default: 30 seconds) while the freelancer has an active Upwork session.
- **FR-018**: System MUST NEVER automatically submit proposals or applications on behalf of the freelancer. All proposals are drafts requiring manual submission.
- **FR-019**: System MUST purge expired job records from the active ledger after a configurable retention period (default: 30 days).
- **FR-020**: System MUST validate all configuration files (search profiles, freelancer profile) against defined schemas before processing begins.

### Key Entities

- **Job Posting**: A captured Upwork job opportunity. Attributes: unique identifier, title, description, budget (fixed or hourly range), job type (fixed/hourly), experience level, category, skills required, proposal count, posting date, client reference, lifecycle status, timestamps for each status transition.
- **Client**: The entity who posted a job. Attributes: total amount spent on Upwork, feedback rating, hire count, hire rate, location, payment verification status, member since date, number of open jobs.
- **Search Profile**: A named set of filter criteria defining the freelancer's target niche. Attributes: profile name, target keywords, budget floor, excluded terms, experience level filter, location whitelist, max proposal count, active/inactive flag.
- **Freelancer Profile**: The freelancer's identity context used for AI prompt construction. Attributes: name, skills list, portfolio project descriptions, tone preferences (professional/casual/technical), hourly rate range, specialization summary.
- **AI Analysis**: The structured AI output for a matched job. Attributes: opportunity summary, likely pain points, client priority, urgency level, proposal hook, talking points, objections with rebuttals, full proposal draft, analysis timestamp, model used.
- **Job Ledger Entry**: A record tracking a job through its lifecycle. Attributes: job reference, current status, score, AI analysis reference (if any), notification channels used, status transition history with timestamps, export status.

## Assumptions

- The freelancer has an active Upwork account and browses job search pages in Chrome as part of their regular workflow.
- The freelancer's computer is running the local pipeline whenever they want to receive notifications and AI analysis.
- AI analysis uses the Anthropic Claude API; the freelancer provides their own API key.
- Notification channels (Telegram, email) are optional and independently configurable; desktop notifications are the default channel.
- The cloud spreadsheet export targets Google Sheets; the freelancer provides their own credentials.
- The system operates entirely on the freelancer's local machine; no external servers are involved in data capture or processing.
- Job data captured from the freelancer's own authenticated session constitutes reading their own data, not scraping or unauthorized access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Freelancer is notified of a new matching job within 60 seconds of it appearing in their Upwork search results.
- **SC-002**: At least 80% of filtered-out jobs are genuinely irrelevant to the freelancer's configured niche (measured by freelancer review of a sample of 50 rejected jobs).
- **SC-003**: AI-generated proposals reference at least 2 specific details from the job posting (not generic filler), verified by freelancer review.
- **SC-004**: Duplicate jobs are detected and suppressed with 100% accuracy (zero duplicate notifications for the same job).
- **SC-005**: The system processes a batch of 20 captured jobs (filter + score + notify) in under 5 seconds, excluding AI analysis time.
- **SC-006**: AI analysis and proposal generation completes within 30 seconds per job.
- **SC-007**: The freelancer can go from notification to reviewing a ready-to-customize proposal in under 2 minutes.
- **SC-008**: Notification delivery succeeds on all configured channels (desktop, Telegram, email) for 99% of matched jobs.
- **SC-009**: The freelancer's application rate increases by at least 2x compared to manual job searching (measured over a 2-week period).
- **SC-010**: The in-browser dashboard displays up-to-date match data within 30 seconds of pipeline processing completion.
