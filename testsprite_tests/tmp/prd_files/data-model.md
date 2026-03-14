# Data Model: Upwork Job Monitoring & AI Proposal Intelligence

**Date**: 2026-03-14
**Feature**: 001-upwork-job-monitor

## Entities

### JobPosting

Represents a captured Upwork job opportunity.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | yes | Upwork job ID (unique identifier) |
| ciphertext | string | no | Upwork URL ciphertext for constructing job URLs |
| title | string | yes | Job posting title |
| description | string | yes | Full job description text |
| budget | Budget | no | Budget details (null for hourly jobs without range) |
| job_type | enum: "fixed" \| "hourly" | yes | Payment structure |
| experience_level | enum: "entry" \| "intermediate" \| "expert" | yes | Required experience level |
| category | string | no | Upwork job category |
| subcategory | string | no | Upwork job subcategory |
| skills | string[] | yes | Required skills tags |
| proposal_count | integer | yes | Number of proposals already submitted |
| posting_date | ISO 8601 datetime | yes | When the job was posted on Upwork |
| client | Client | yes | Client who posted the job |
| captured_at | ISO 8601 datetime | yes | When the system captured this job |
| source | enum: "graphql" \| "dom_fallback" | yes | How the job data was extracted |

### Budget

Represents the budget for a job posting.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| type | enum: "fixed" \| "hourly_range" | yes | Budget structure |
| amount | number | conditional | Fixed price amount (required when type is "fixed") |
| min_hourly | number | conditional | Minimum hourly rate (required when type is "hourly_range") |
| max_hourly | number | conditional | Maximum hourly rate (required when type is "hourly_range") |
| currency | string | yes | Currency code (default: "USD") |

### Client

Represents the client who posted a job.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| total_spent | number | no | Total amount spent on Upwork (USD) |
| total_feedback | number | no | Average feedback rating (0.0 - 5.0) |
| hire_count | integer | no | Total number of hires |
| hire_rate | number | no | Percentage of jobs that result in a hire |
| location | string | no | Client's country/region |
| payment_verified | boolean | yes | Whether payment method is verified |
| member_since | ISO 8601 date | no | Account creation date |
| open_jobs | integer | no | Number of currently open job postings |

### SearchProfile

Represents a named set of filter criteria for the freelancer's target niche.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | yes | Profile name (e.g., "Python Backend", "Full Stack") |
| keywords | string[] | yes | Target keywords to match in title/description |
| budget_floor | number | no | Minimum budget (USD). Jobs below this are rejected |
| excluded_terms | string[] | no | Keywords that trigger immediate rejection |
| experience_levels | string[] | no | Acceptable experience levels. Empty = all accepted |
| location_whitelist | string[] | no | Accepted client locations. Empty = all accepted |
| max_proposals | integer | no | Maximum acceptable proposal count. Jobs above this are rejected |
| active | boolean | yes | Whether this profile is currently active |

### FreelancerProfile

Represents the freelancer's identity context for AI prompt construction.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | yes | Freelancer's display name |
| skills | string[] | yes | Core skills list |
| specialization | string | yes | 1-2 sentence specialization summary |
| portfolio_projects | PortfolioProject[] | no | Past project descriptions for AI context |
| tone | enum: "professional" \| "casual" \| "technical" | yes | Preferred proposal tone |
| hourly_rate_min | number | no | Minimum hourly rate |
| hourly_rate_max | number | no | Maximum hourly rate |

### PortfolioProject

Represents a past project for AI context.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| title | string | yes | Project name |
| description | string | yes | Brief project description |
| technologies | string[] | no | Technologies used |
| outcome | string | no | Key result or metric |

### AIAnalysis

Represents the structured AI output for a matched job.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| job_id | string | yes | Reference to the analyzed JobPosting |
| opportunity_summary | string | yes | 2-sentence executive summary |
| likely_pain_points | string[] | yes | 3 inferred client business problems |
| client_cares_most_about | string | yes | Primary value driver |
| urgency_level | enum: "Low" \| "Medium" \| "High" \| "Critical" | yes | Urgency assessment |
| ideal_freelancer_type | string | yes | Description of ideal candidate |
| proposal_hook | string | yes | 1-sentence personalized opener |
| suggested_talking_points | string[] | yes | 3 strategic questions/suggestions |
| likely_objections | Objection[] | yes | 2 anticipated objections with rebuttals |
| proposal_draft | string | yes | 3-paragraph personalized proposal |
| analyzed_at | ISO 8601 datetime | yes | When analysis was performed |
| model_used | string | yes | AI model identifier |

### Objection

Represents an anticipated client objection with rebuttal.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| objection | string | yes | The anticipated objection |
| rebuttal | string | yes | Suggested rebuttal |

### LedgerEntry

Represents a job's lifecycle tracking record.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| job_id | string | yes | Reference to the JobPosting |
| status | enum: "new" \| "notified" \| "opened" \| "applied" \| "archived" \| "expired" | yes | Current lifecycle status |
| score | number | no | Relevance score (0.0 - 1.0) |
| ai_analysis_id | string | no | Reference to AIAnalysis (if analyzed) |
| notifications_sent | string[] | no | Channels used: "desktop", "telegram", "email" |
| transitions | StatusTransition[] | yes | Status change history |
| exported | boolean | yes | Whether exported to Google Sheets |

### StatusTransition

Represents a status change in the job lifecycle.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| from_status | string | yes | Previous status (or "none" for initial) |
| to_status | string | yes | New status |
| timestamp | ISO 8601 datetime | yes | When the transition occurred |

## State Transitions

```
                    ┌──────────┐
                    │   new    │
                    └────┬─────┘
                         │ notification sent
                    ┌────▼─────┐
                    │ notified │
                    └────┬─────┘
                         │ freelancer opens job
                    ┌────▼─────┐
              ┌─────│  opened  │─────┐
              │     └──────────┘     │
              │ applies              │ skips
         ┌────▼─────┐          ┌────▼─────┐
         │ applied  │          │ archived │
         └────┬─────┘          └──────────┘
              │ done
         ┌────▼─────┐
         │ archived │
         └──────────┘

Any state → expired (if job removed from Upwork)
```

## Relationships

- **JobPosting** 1:1 **Client** — each job has exactly one client
- **JobPosting** 1:0..1 **AIAnalysis** — a job may have zero or one AI analysis
- **JobPosting** 1:1 **LedgerEntry** — each captured job has exactly one ledger entry
- **LedgerEntry** 1:N **StatusTransition** — each ledger entry tracks multiple transitions
- **SearchProfile** N:M **JobPosting** — profiles filter against all incoming jobs (no direct reference stored)
- **FreelancerProfile** 1:N **PortfolioProject** — freelancer has multiple portfolio items

## Storage Layout

```
.tmp/
├── search_profiles.json      # Array of SearchProfile objects
├── freelancer_profile.json   # Single FreelancerProfile object
├── job_ledger.json           # Object: { entries: { [job_id]: LedgerEntry }, jobs: { [job_id]: JobPosting } }
└── ai_cache/
    └── {job_id}.json         # Individual AIAnalysis objects, one per file
```
