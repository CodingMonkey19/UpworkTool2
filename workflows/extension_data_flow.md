# Extension Data Flow

## Primary Flow (GraphQL Interception)

```
Browser (Upwork page)
  │
  ├─ interceptor.js hooks window.fetch()
  │   └─ Detects marketplaceJobPostingsSearch GraphQL responses
  │       └─ extractJobsFromGraphQL() → normalizeJob()
  │           └─ IndexedDB dedup (JobDB.is_known)
  │               └─ bridge.postJobs(newJobs) → POST /jobs
  │
  └─ Python Server (localhost:8484)
      ├─ validate (schema_validator)
      ├─ dedup (job_ledger.is_new)
      ├─ filter (filter_jobs vs search profiles)
      ├─ score (score_jobs: keyword + skill + client + budget + proposals)
      ├─ AI analysis (top N via Claude API, cached)
      ├─ notify (desktop + telegram + email)
      └─ respond with { new_matches, duplicates_skipped }
```

## Fallback Flow (DOM Parsing)

```
service-worker.js (30s alarm)
  └─ TRIGGER_SCAN message → active Upwork tabs
      └─ interceptor.js parseDOMJobs()
          └─ Same pipeline as above
```

## Dashboard / Popup Flow

```
popup.js / dashboard.js
  └─ chrome.runtime.sendMessage → service-worker.js
      ├─ GET /status → { jobs_today, matches_today, last_scan }
      └─ GET /matches → { matches: [{ job, score, ai_analysis, status }] }
```

## Status Update Flow

```
Dashboard "Mark as Applied" button
  └─ PATCH /jobs/{id}/status → local_server.py
      └─ job_ledger.update_status()
```
