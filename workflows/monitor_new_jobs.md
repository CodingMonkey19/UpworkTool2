# Monitor New Jobs

## Start the Pipeline

```bash
# 1. Start the Python server
python tools/local_server.py

# 2. Load the Chrome extension (see install_extension.md)
# 3. Navigate to Upwork and browse job search pages
```

## Pipeline Flow

When you browse Upwork job pages, the system automatically:

1. **Receive** — Interceptor captures GraphQL job data from your browser
2. **Dedup (browser)** — IndexedDB filters out previously seen jobs
3. **POST /jobs** — New jobs are sent to the local Python server
4. **Validate** — Schema validation ensures data integrity
5. **Dedup (server)** — Job ledger prevents re-processing
6. **Filter** — Hard filters applied per search profile
7. **Score** — Relevance scoring (0.0–1.0) based on keywords, skills, client quality
8. **AI Analysis** — Top N matches analyzed by Claude (if ANTHROPIC_API_KEY set)
9. **Notify** — Desktop/Telegram/email alerts for high-scoring jobs

## Check Pipeline Health

```bash
# Via curl
curl http://localhost:8484/status

# Via popup: click extension icon — shows jobs today, matches, last scan
```

## Manual Scan

Refresh any Upwork job search page to trigger a new scan. The extension also auto-scans every 30 seconds via the service worker alarm.

## Troubleshooting

- **Server not responding**: Check terminal for errors. Verify port 8484 is free.
- **No jobs captured**: Ensure you're logged into Upwork and browsing search result pages.
- **Jobs captured but no matches**: Lower the `RELEVANCE_SCORE_THRESHOLD` in `.env` or broaden search profile keywords.
- **AI analysis not running**: Set `ANTHROPIC_API_KEY` in `.env`. Check server logs for API errors.
