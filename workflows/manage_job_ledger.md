# Manage Job Ledger

## Location

`.tmp/job_ledger.json` — flat JSON file keyed by job ID.

## Status Lifecycle

```
new → notified → opened → applied → archived
```

Any state can also transition to `expired` (if job removed from Upwork).

## Update Status

### Via Dashboard
Click "Mark as Opened", "Mark as Applied", or "Archive" on any match card.

### Via curl

```bash
curl -X PATCH http://localhost:8484/jobs/JOB_ID/status \
  -H "Content-Type: application/json" \
  -d '{"status": "applied"}'
```

## View Matches

```bash
# Recent matches with AI analysis
curl http://localhost:8484/matches

# Pipeline stats
curl http://localhost:8484/status
```

## Auto-Purge

On server startup, entries older than 30 days are automatically purged. This keeps the ledger file manageable.

## Manual Reset

To clear all job data and start fresh:

```bash
# Delete the ledger file
rm .tmp/job_ledger.json

# Clear browser-side dedup (via popup "Clear DB" button or restart extension)
```

## Export to Google Sheets

```bash
curl -X POST http://localhost:8484/export
```

Requires `GOOGLE_SHEETS_ID` in `.env` and `credentials.json` in project root. See [Google Sheets setup](https://docs.gspread.org/en/latest/oauth2.html).

## Backup

The ledger is a single JSON file. Back it up by copying `.tmp/job_ledger.json` periodically.
