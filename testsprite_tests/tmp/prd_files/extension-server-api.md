# Contract: Extension ↔ Python Server API

**Date**: 2026-03-14
**Parties**: Chrome Extension (client) ↔ Python Flask Server (server)
**Base URL**: `http://localhost:8484`

## POST /jobs

Submit a batch of captured jobs from the extension to the pipeline.

### Request

```json
{
  "jobs": [
    {
      "id": "~01abcdef1234567890",
      "ciphertext": "~01abcdef1234567890",
      "title": "Senior Python Developer for Data Pipeline",
      "description": "We need an experienced Python developer to build...",
      "budget": {
        "type": "fixed",
        "amount": 5000,
        "currency": "USD"
      },
      "job_type": "fixed",
      "experience_level": "expert",
      "category": "Web Development",
      "subcategory": "Backend Development",
      "skills": ["Python", "Flask", "PostgreSQL", "Docker"],
      "proposal_count": 8,
      "posting_date": "2026-03-14T08:30:00Z",
      "client": {
        "total_spent": 150000,
        "total_feedback": 4.9,
        "hire_count": 45,
        "hire_rate": 0.78,
        "location": "United States",
        "payment_verified": true,
        "member_since": "2019-03-15",
        "open_jobs": 3
      },
      "source": "graphql"
    }
  ]
}
```

### Response (200 OK)

```json
{
  "new_matches": [
    {
      "id": "~01abcdef1234567890",
      "score": 0.87,
      "notification_sent": true
    }
  ],
  "filtered_out": 2,
  "duplicates_skipped": 5,
  "processed_at": "2026-03-14T10:30:05Z"
}
```

### Error Responses

- **400 Bad Request**: Invalid JSON or missing required fields
  ```json
  { "error": "Validation failed", "details": ["jobs[0].id is required"] }
  ```
- **503 Service Unavailable**: Server is starting up or shutting down
  ```json
  { "error": "Server not ready" }
  ```

---

## GET /status

Poll pipeline health and statistics.

### Response (200 OK)

```json
{
  "status": "running",
  "jobs_today": 142,
  "matches_today": 7,
  "ai_analyses_today": 5,
  "last_scan": "2026-03-14T10:30:05Z",
  "active_profiles": 2,
  "ledger_size": 342
}
```

---

## GET /matches

Fetch recent matched jobs with AI analysis for dashboard display.

### Query Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| limit | integer | 20 | Max number of matches to return |
| since | ISO 8601 | none | Only return matches after this timestamp |
| status | string | none | Filter by ledger status (e.g., "notified", "opened") |

### Response (200 OK)

```json
{
  "matches": [
    {
      "job": {
        "id": "~01abcdef1234567890",
        "title": "Senior Python Developer for Data Pipeline",
        "budget": { "type": "fixed", "amount": 5000, "currency": "USD" },
        "job_type": "fixed",
        "experience_level": "expert",
        "skills": ["Python", "Flask", "PostgreSQL"],
        "proposal_count": 8,
        "posting_date": "2026-03-14T08:30:00Z",
        "url": "https://www.upwork.com/jobs/~01abcdef1234567890",
        "client": {
          "total_spent": 150000,
          "total_feedback": 4.9,
          "location": "United States",
          "payment_verified": true
        }
      },
      "score": 0.87,
      "status": "notified",
      "ai_analysis": {
        "opportunity_summary": "High-value data pipeline project from...",
        "likely_pain_points": ["...", "...", "..."],
        "client_cares_most_about": "Reliability and scalability",
        "urgency_level": "High",
        "proposal_hook": "I noticed you need...",
        "suggested_talking_points": ["...", "...", "..."],
        "likely_objections": [
          { "objection": "...", "rebuttal": "..." },
          { "objection": "...", "rebuttal": "..." }
        ],
        "proposal_draft": "Full 3-paragraph proposal text..."
      },
      "matched_at": "2026-03-14T10:30:05Z"
    }
  ],
  "total": 7
}
```

**Note**: `ai_analysis` is `null` if the job has not been analyzed (below threshold or AI unavailable).

---

## PATCH /jobs/{job_id}/status

Update a job's lifecycle status.

### Request

```json
{
  "status": "applied"
}
```

### Response (200 OK)

```json
{
  "job_id": "~01abcdef1234567890",
  "previous_status": "opened",
  "new_status": "applied",
  "updated_at": "2026-03-14T11:00:00Z"
}
```

### Error Responses

- **404 Not Found**: Job ID not in ledger
- **400 Bad Request**: Invalid status value

---

## CORS Configuration

The Flask server MUST set the following headers for all responses:

```
Access-Control-Allow-Origin: chrome-extension://<extension-id>
Access-Control-Allow-Methods: GET, POST, PATCH, OPTIONS
Access-Control-Allow-Headers: Content-Type
```

For development, `Access-Control-Allow-Origin: *` is acceptable since the server is localhost-only.
