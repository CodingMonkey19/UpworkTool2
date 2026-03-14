# Research: Upwork Job Monitoring & AI Proposal Intelligence

**Date**: 2026-03-14
**Feature**: 001-upwork-job-monitor

## R1: GraphQL Interception Strategy

**Decision**: Intercept Upwork's own `fetch()` calls in the content script by monkey-patching `window.fetch` before Upwork's frontend code executes.

**Rationale**: Upwork's React frontend makes GraphQL POST requests to its own API. The content script can override `window.fetch` to clone and inspect responses before passing them through. This captures the same structured JSON the Upwork UI receives — including fields like `marketplaceJobPostingsSearch` with full job objects containing client data (totalSpent, totalFeedback, location, hireHistory, paymentVerified). No additional network requests are needed.

**Alternatives considered**:
- `chrome.webRequest` API: MV3 restricts blocking webRequest to enterprise policies; `declarativeNetRequest` cannot read response bodies. Not viable for response interception.
- DOM parsing with CSS selectors: Fragile, breaks on Upwork UI updates, misses rich client data not rendered in the DOM. Rejected as primary strategy but retained as fallback.
- MutationObserver on DOM: Same fragility as DOM parsing; also misses non-rendered data fields.

**Implementation note**: The fetch interceptor must be injected via a `<script>` tag from the content script (using `world: "MAIN"` in manifest.json content_scripts) to access the page's `window.fetch` in the correct JavaScript context.

## R2: IndexedDB vs chrome.storage for Browser-Side Dedup

**Decision**: Use IndexedDB with a `seen_jobs` object store keyed by job ID.

**Rationale**: IndexedDB supports O(1) key lookups via `get(jobId)` on the primary key. For dedup, we only need existence checks — no complex queries. IndexedDB handles thousands of records efficiently and persists across browser sessions. The extension checks each captured job ID against IndexedDB before forwarding to the Python server.

**Alternatives considered**:
- `chrome.storage.local`: Limited to 10MB (QUOTA_BYTES), serializes/deserializes entire objects on every access. Poor performance for high-frequency lookups across hundreds of job IDs.
- In-memory Set: Lost on service worker restart (MV3 service workers are ephemeral). Not viable for persistent dedup.

## R3: Extension-to-Server Communication

**Decision**: HTTP POST to `localhost:8484` via the standard `fetch()` API from the content script.

**Rationale**: Localhost HTTP is the simplest protocol for extension-to-server communication. It can be tested independently with curl, inspected in browser devtools Network tab, and doesn't require native messaging host setup. CORS is handled by the Flask server allowing `localhost` origins.

**Alternatives considered**:
- Chrome Native Messaging: Requires a native messaging host manifest registered in the OS, platform-specific setup, binary stdin/stdout protocol. Over-engineered for localhost communication.
- WebSocket: Adds statefulness and reconnection complexity. HTTP request/response is sufficient since the extension pushes data in discrete batches, not streaming.

## R4: Python HTTP Server Framework

**Decision**: Flask with flask development server for local-only use.

**Rationale**: Flask is minimal, well-documented, and sufficient for a single-user localhost server. The three endpoints (POST /jobs, GET /status, GET /matches) are simple request-response patterns. No need for async (the pipeline processes jobs synchronously in the request handler). Flask's built-in development server is adequate since this is a single-user local tool, not a production web service.

**Alternatives considered**:
- FastAPI: Async overhead unnecessary for single-user local tool; adds uvicorn dependency.
- Built-in `http.server`: Too low-level; no routing, no JSON parsing.
- Flask + Gunicorn: Production WSGI server unnecessary for localhost single-user.

## R5: Server-Side Job Ledger Storage

**Decision**: JSON flat file at `.tmp/job_ledger.json` with file-level locking.

**Rationale**: Single-user local tool processes jobs sequentially within the Flask request handler. A JSON file is human-readable, inspectable, and requires no database setup. The ledger stores job metadata, status, score, and timestamps. File is loaded on startup and written after each batch. Expected size: ~200 jobs/day * 30 days retention = ~6000 entries at peak, well within JSON file performance limits.

**Alternatives considered**:
- SQLite: More robust for concurrent access but unnecessary for single-threaded Flask server. Adds complexity without benefit.
- Redis: External process dependency for a local tool. Over-engineered.
- In-memory only: Lost on server restart. Not viable for persistent ledger.

## R6: AI Integration — Claude API with Structured Output

**Decision**: Use the Anthropic Python SDK (`anthropic` package) with system prompts enforcing JSON output matching a defined schema. Validate output with `jsonschema` and retry up to 3 times on malformed responses.

**Rationale**: Claude excels at structured analysis and can reliably produce JSON when given a clear schema in the system prompt. The retry mechanism handles occasional format deviations. Using `jsonschema` for validation ensures the output contract is enforced programmatically rather than relying on string parsing.

**Alternatives considered**:
- OpenAI API: User specified Claude/Anthropic in the architecture. No reason to switch.
- Local LLM (Ollama): Quality of structured analysis and proposal writing would be significantly lower with current open-source models. Not viable for production-quality proposals.

## R7: Desktop Notification Library

**Decision**: Use `plyer` for cross-platform desktop notifications.

**Rationale**: `plyer` provides a unified API for Windows (win10toast), macOS (pync), and Linux (notify-send) desktop notifications. Single import, no platform-specific code needed. Supports title, message, and timeout parameters.

**Alternatives considered**:
- `win10toast` directly: Windows-only. User is on Windows 10 but `plyer` preserves cross-platform option.
- `notify-py`: Less mature, fewer downloads, similar API surface.

## R8: Telegram Notification Delivery

**Decision**: Direct HTTP POST to Telegram Bot API (`api.telegram.org/bot<token>/sendMessage`) using the `requests` library. Format messages with Markdown parse mode.

**Rationale**: The Telegram Bot API is a simple REST endpoint. No SDK needed — a single `requests.post()` with the bot token and chat ID is sufficient. Markdown formatting enables rich display of job intelligence cards.

## R9: Google Sheets Export

**Decision**: Use `gspread` library with Google Service Account credentials stored in `.tmp/credentials.json`.

**Rationale**: `gspread` provides the simplest Python interface for Google Sheets CRUD operations. Service account auth avoids interactive OAuth flows. The freelancer creates a service account, shares the spreadsheet with it, and drops the credentials JSON file in `.tmp/`.

**Note**: `gspread` and `google-auth` should be added to `requirements.txt` as optional dependencies for the export feature.

## R10: Configuration Schema Validation

**Decision**: Use `jsonschema` to validate search_profiles.json, freelancer_profile.json, and AI output against defined JSON Schema drafts stored in the codebase.

**Rationale**: Schema validation at startup catches configuration errors before the pipeline processes any jobs. The same library validates AI output at runtime, ensuring a consistent validation approach across all data boundaries.
