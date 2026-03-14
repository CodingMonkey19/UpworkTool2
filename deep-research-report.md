# Plan for an Upwork Job-Monitoring Tool and Proposal Intelligence System

## Context and non-negotiable constraints

A “new job monitor” for Upwork lives or dies on two tensions: (a) speed (how early you see a good posting) and (b) compliance (how safely you access Upwork data without triggering warnings, rate-limits, or account restrictions). Upwork’s guidance explicitly warns that bots/scrapers/crawlers (including browser extensions and third-party services) that automatically send requests more frequently than a human could—especially “job alert or watcher tools” that scrape or continuously run searches—can lead to warnings or limitations, and that even when you have API access, scraping public or private data is off-limits. citeturn1view0

From an engineering standpoint, that means the “fastest possible” design must come from the fastest *approved* channel first, then add incremental speed and intelligence while staying within API rules (rate limits, caching limits, and permission scope). citeturn1view0turn2view0turn30view0

A compliant plan also needs to respect Upwork’s API governance: API keys are reviewed, you must meet account criteria, and you must agree to use a “reasonable request volume” (Upwork’s help center mentions a daily allowed limit of 40K requests). citeturn30view0

## Data acquisition options on Upwork

The monitoring layer should be built as a tiered system: “official first,” then “API-powered filtering,” and only then optional enhancements.

Upwork already provides saved searches (including alerts) and an “Instant Job Alerts” feature (notably tied to Freelancer Plus and based on prior proposals, so it may not cover brand-new niches immediately). Upwork specifically recommends using the Upwork mobile app and enabling notifications for the fastest delivery of instant alerts. citeturn1view2turn1view4

For custom matching beyond what Upwork’s built-in alerts provide, the most supportable approach is their GraphQL API. The documentation identifies the GraphQL endpoint (`https://api.upwork.com/graphql`) and provides job search queries, including `marketplaceJobPostingsSearch` (authenticated search) and `publicMarketplaceJobPostingsSearch` (public marketplace postings). citeturn1view1turn5view0turn5view1turn14view0

Important constraints and implications from the official schema:

- Sorting by recency is explicitly supported (e.g., sort field `RECENCY` = newest first). citeturn7view2turn12view0  
- Query-side filters exist for keywords, skills, job type, experience level, budget and hourly rate ranges, client hires range, verified payment-only, proposal count range, and location. citeturn8view1turn7view1turn9view1  
- “RSS integration intended format” and “saved searches feed” are marked “No longer supported” in the GraphQL search type enums, which suggests an RSS-based approach should not be treated as a stable foundation. citeturn7view2

Where you’ll get different “client insight” depth:

- Public search results expose a public job object with fields like title, description, published timestamps, hourly budget min/max, and a limited “visible client information” object (hires, posted jobs, review counts, feedback counts, and a financial privacy flag). citeturn14view1turn16view0  
- Authenticated marketplace search results include richer client info such as total lifetime spend, payment verification status, client location details, total reviews, and average feedback score. citeturn24view3turn12view0turn10view1

A practical consequence: to meet your requirement set (rating, hire history, total spending, client location), you should design around authenticated marketplace search where possible, and gracefully degrade to public fields where that’s all your API permissions allow. citeturn24view3turn12view0turn16view0

## Architecture optimized for low latency

You have three viable architectural patterns. The right choice depends on whether you need notifications while the browser is closed and how aggressively you want “instant” behavior.

### Browser extension–only watcher

This is the simplest “personal tool” build: a browser extension triggers periodic polling, stores dedup state locally, and pushes notifications to your desktop.

Key constraints if you target modern Chrome extension architecture (Manifest V3):

- Background pages are replaced by a service worker, which does *not* run continuously; timers can be cut off when the worker terminates, so periodic work should use alarms rather than long-running intervals. citeturn25search0turn25search2  
- The alarms API schedules periodic execution, but it will not wake a sleeping device; missed alarms fire upon wake. That affects “instant” guarantees. citeturn25search2  
- You can use the browser notifications API (e.g., `chrome.notifications`) to show actionable system notifications. citeturn25search1turn25search10

This design can feel “instant” when you are actively on your laptop with the browser open, but it is inherently less reliable for “always-on” monitoring (sleep/hibernation, browser shutdown). citeturn25search2turn25search0

### Server-assisted watcher with push to devices

A small backend service runs the monitoring loop 24/7, deduplicates centrally, enriches jobs, performs AI analysis, and then pushes notifications to channels you choose (web app, email, mobile push, Slack/Telegram, etc.). This pattern is how you get closest to “see jobs as early as possible” in practice—because it is not coupled to your laptop being awake.

For web-based push, standards-based push messaging exists: the Push API lets web apps receive server-pushed messages whether or not the app is in the foreground (user opt-in required). citeturn25search28turn25search12turn25search9

The tradeoff is that you must store Upwork OAuth tokens or refresh tokens server-side (higher security burden), and you still must comply with Upwork’s volume rules and “no scraping” policy. citeturn1view0turn30view0turn29view4

### Event-driven via Upwork GraphQL subscriptions

Upwork’s GraphQL documentation describes a subscription feature that pushes events to a client webhook, including “Job postings (JP) NEW” (new marketplace job posting created). It also states subscriptions are only available to clients and require Upwork team review and approval before becoming active. citeturn31view0turn31view2

This is an ideal “speed” mechanism when you qualify (client context + approved subscription) because it avoids frequent polling. For a freelancer-only personal tool, you should not rely on this as the primary mechanism, but you can design it as an optional “turbo mode” when permissions allow. citeturn31view0

## Matching, scoring, and deduplication

This layer determines whether you get value or noise. The plan should combine “filtering at the source” (API filters) with “local scoring” (your own relevance ranking).

### Mapping your filter requirements to Upwork API filters

A “Target Niche” should be represented as a saved configuration object that maps to Upwork’s filter inputs:

- Include keywords: `searchExpression_eq` (supports partial Lucene syntax) or a structured `searchTerm_eq` with combinations of AND/OR/exact terms. citeturn8view0turn7view0  
- Excluded terms: `searchTerm_eq.excludeTerms_any` (schema explicitly supports exclude terms). citeturn8view0turn7view0  
- Budget range: `budgetRange_eq` (and hourly range via `hourlyRate_eq` on marketplace search). citeturn8view1turn9view1  
- Client country/location: `locations_any` (country or city). citeturn8view1turn9view1  
- Job type: `jobType_eq` (e.g., “HOURLY” vs “FIXED”). citeturn8view1turn9view1  
- Experience level: `experienceLevel_eq` / contractor tier fields. citeturn8view1turn9view0  
- Client quality gates: `verifiedPaymentOnly_eq`, `clientHiresRange_eq`, and `proposalRange_eq` (avoid posts already flooded with proposals). citeturn8view1turn9view0turn9view1  
- Freshness: public search supports `daysPosted_eq` (“posted within last N days”). citeturn9view0

### Deduplication strategy

To prevent duplicate alerts, treat the posting identifier as the primary key:

- Use job posting `id` as canonical dedup key; store it along with `publishedDateTime` / `createdDateTime`. citeturn14view1turn24view3turn12view0  
- Track update signals: marketplace results include `renewedDateTime` for postings; you can decide whether “renewed” should re-alert (often “no,” unless your rule is set to re-alert on renewal). citeturn24view3  
- Maintain an “alert ledger” with states like: `new → notified → opened → applied → archived`.  

To align with Upwork’s caching limit guidance (no caching API responses for more than 24 hours), store only what you need for dedup and auditing long-term (IDs, timestamps, match scores), and purge full job text snapshots periodically. citeturn2view0

### Relevance scoring for fast triage

Because speed matters, the UI should show *ranked* matches, not only filtered matches. A recommended scoring model:

- Keyword match strength (title weighted higher than description).  
- “Opportunity quality” features: verified payment, reasonable budget/rate, low proposal count, and client history signals. citeturn8view1turn12view0turn9view1  
- “Fit” features: experience level match and required skills overlap. citeturn14view2turn24view3

This scoring runs locally (or on your server) and does not require extra API calls beyond what you already fetch for the job card.

## Data enrichment and client profile extraction

Your dashboard/job card requires both job fields and client fields. The API schema suggests a two-step approach that balances speed and request volume:

### Step one: fast “new jobs” scan

Poll a “top N newest” query sorted by recency:

- For public mode: `publicMarketplaceJobPostingsSearch` returning job fields like `title`, `description`, `publishedDateTime`, contract type, hourly min/max, and a limited client object. citeturn5view0turn14view1turn16view0  
- For richer mode: `marketplaceJobPostingsSearch` (or `marketplaceJobPostings`) sorted by `RECENCY`, returning search results that already include `client` info like total spent, location, and average feedback. citeturn5view1turn24view3turn12view0

### Step two: selective “details fetch” for matched jobs only

Once a posting passes your filter + relevance threshold, enrich it:

- Use `marketplaceJobPosting(id: ID!)` to get the linked job entity and related structures (content, annotations, etc.). citeturn5view2  
- Use `marketplaceJobPostingsContents(ids: [ID!]!)` to batch-fetch title/description/publishedDateTime for multiple jobs efficiently when needed. citeturn5view3  
- For client/company identity, use the `company(id: ID!)` query (permission: “Common Entities - Read-Only Access”) to retrieve public company information including `name` and `description` when the client is represented by a company record ID. citeturn33view0turn21view0

### What you can realistically display per matched job

Below is what is directly supported by the schema you can plan around, and what may be “best effort”:

- Job title, job description, time posted/published, hourly budget min/max, engagement type, experience tier, applicant counts: available in public job objects and marketplace search result objects. citeturn14view1turn24view3  
- Client rating and review counts: authenticated marketplace client info includes `totalFeedback` (average feedback score) and `totalReviews` (review count); public client objects include review and feedback counts but appear more limited. citeturn12view0turn16view0  
- Client location and payment verification: marketplace client info includes a location object and verification status; company/public company info can include country/state/city/timezone and verification-related fields. citeturn12view0turn22view1  
- Client spending: `totalSpent` exists in marketplace client info. citeturn12view0  
- Past reviews text: not clearly exposed as a public per-review feed in the schema sections surfaced above; plan the UI to show aggregate signals and “last contract title/platform” (if present) rather than promising full review text unless you verify a supported endpoint. citeturn12view0

For job URL construction, Upwork job pages frequently embed an identifier prefixed with `~` in the URL path (visible in public Upwork job pages), and the API schema includes a `ciphertext` field expressly described as an encrypted identifier. A robust plan is: treat URL rendering as a template derived from (a) observed job URL patterns and (b) the `ciphertext`/ID returned by Upwork, and keep it configurable in case Upwork changes formats. citeturn26search12turn14view1turn24view0

## AI analysis and proposal generation spec

This is the “win rate” engine. The key is to generate *actionable* outputs in a consistent format so you can respond immediately, while keeping the human in control.

### Inputs the AI layer should consume

At minimum:

- Job: title, full description, contract type, budget/rate, experience tier, posted time, required skills, screening questions (if available). citeturn14view1turn24view3turn22view0  
- Client: total spent, total hires, total feedback score, total reviews, payment verification, location, enterprise flag, proposal count. citeturn12view0turn9view0turn24view3  
- Your profile bundle (user-provided): niche statement, strongest proof points, portfolio links, preferred engagement terms, and “proposal style” preferences (short vs detailed, consultative vs direct).

### Output schema designed for a notification panel

The AI output should be structured (think JSON under the hood) but rendered as a compact “job intel card.” Recommended fields:

- Opportunity summary (1–2 sentences)  
- Likely pain points (ranked)  
- What the client likely cares about most (ranked, evidence-based)  
- Urgency level (Low/Medium/High) + why  
- Likely “ideal freelancer profile” (e.g., specialist vs generalist, seniority, domain experience)  
- Proposal hook (1–2 lines)  
- Proposal draft (tight, skimmable, with 2–4 bullets maximum)  
- Suggested talking points mapped to the job text  
- Likely objections + responses (short)  
- Confidence + missing info questions to ask the client

### Grounding proposal suggestions in Upwork guidance

Upwork’s own guidance on submitting proposals emphasizes a cover letter that describes what you can do for the client, asks clarifying questions, and proposes next steps (like a chat). It also highlights the importance of answering screening questions and showing relevant work samples. citeturn32search0

Upwork coaching content also reinforces that the opening should quickly communicate interest in the client’s success, and that screening questions often reveal what matters most—so answering them well is central. citeturn32search8turn32search5

Additionally, Upwork materials describe a “winning proposal” structure where the first paragraphs create a personalized connection and show project understanding—exactly the shape your AI “hook + first paragraph” generator should produce. citeturn32search3

Finally, Upwork itself now offers in-product AI assistance (“Get tips” in the proposal flow, and Uma for Freelancer Plus); your AI layer should be positioned as automation that prepares drafts and insights, not something that auto-submits or spams clients. citeturn32search0turn32search25

## UX for fast scanning in notifications and a dashboard

The UI should answer, in under 3 seconds: “Is this worth applying to now, and what should I say?”

### Notification payload

Use a two-tier notification:

- Tier 1 (Immediate): Title + 1-line reason it matched + 2–3 key stats (budget, client score/spend, proposals).  
- Tier 2 (Expanded on click): opens a side panel/dashboard view with the full intel card and proposal draft.

If built as a Chrome extension, system notifications can be implemented via the notifications API (requires the `notifications` permission) and scheduled background checks should use alarms in MV3 rather than long-running timers. citeturn25search1turn25search2turn25search0

image_group{"layout":"carousel","aspect_ratio":"16:9","query":["browser extension side panel UI","chrome extension notification UI example","dashboard card layout UI"],"num_per_query":1}

### Dashboard layout

A high-speed dashboard should look like a triage queue:

- Left column: “New matches” sorted by *recency* and *score* (toggle).  
- Center: selected job details + client snapshot.  
- Right: AI insights + proposal draft + “copy sections” buttons.

Key actions per job card:

- Open job on Upwork (new tab)  
- Copy hook / copy full proposal  
- Mark “Applied” (removes from “New”)  
- Snooze (e.g., 3 hours)  
- “Negative feedback” (teaches the matcher)

### Data presentation rules

To keep it scannable:

- Always show posted time, budget/rate, contract type, experience tier, proposal count, and client verification/spend (when available). citeturn14view1turn24view3turn12view0  
- Use consistent placeholders: “Not available via API” for client name/reviews when not returned under your permission scope. citeturn12view0turn16view0turn33view0  
- Keep the AI summary and hook above the fold; proposal draft collapsible.

## Security, compliance, and rollout plan

### API key, authentication, and permissions

You should plan the product lifecycle around getting approved API access:

- Upwork reviews new API key requests and lists specific profile criteria. citeturn29view0turn30view0  
- Upwork’s “How to request an API key” article adds additional constraints: verified payment method, identity verification, restrictions around branding usage, and notes that commercial API use requires prior permission (and that Upwork does not provide a sandbox/testing environment). citeturn30view0  
- The GraphQL docs and OAuth flow sections provide the token endpoint and show `expires_in` values (e.g., 86400 seconds), which implies you should implement token refresh handling rather than assuming a token never expires. citeturn29view4turn29view1

### Rate limits and data retention

Upwork’s API help center states rate limits (e.g., 10 requests/second per IP) and a prohibition on caching API responses for more than 24 hours. Your monitoring engine must therefore:

- Batch requests where possible (e.g., fetch IDs then batch content fetch). citeturn2view0turn5view3  
- Avoid “poll storms” by using adaptive polling intervals and “only enrich after match.” citeturn2view0turn8view1  
- Purge stored job text snapshots regularly; keep only minimal hashed artifacts for dedup. citeturn2view0

### Automation safety boundaries

Given Upwork’s explicit warnings about automation tools, the product should enforce guardrails:

- Never auto-apply or auto-send proposals; only draft and assist. (Spamming and unsolicited automation are specifically called out as problematic behaviors in Upwork’s automation policy guidance.) citeturn1view0turn32search0  
- Allow the user to configure a maximum polling frequency and enforce it internally. citeturn1view0turn2view0turn30view0  
- Log every API request and show a “request budget meter” so you always know how close you are to limits. citeturn2view0turn30view0

### Build phases that match your priority on speed

MVP (fastest path to value):
- Authenticated search + dedup + desktop notifications + a minimal dashboard.  
- AI: summary + hook + short proposal draft.  
- Polling tuned conservatively; focus on precision over volume. citeturn8view1turn25search0turn25search1

V1 (proposal intelligence for conversion):
- Client/company enrichment via `company()` query for name/description when available. citeturn33view0turn21view0  
- “Objections & rebuttals,” “questions to ask,” and “talking points” modules aligned with Upwork coaching guidance. citeturn32search8turn32search3turn32search0

V2 (maximum speed within approved channels):
- Server-assisted monitoring + multi-channel push (web push/mobile) so alerts keep flowing when your laptop sleeps. citeturn25search28turn25search12turn25search2  
- Optional Upwork GraphQL subscriptions for job postings (JP NEW) when you qualify as a client and have an approved subscription + webhook. citeturn31view0turn31view2

Used well, this plan gives you a “first-alert + first-draft” workflow: you see the posting early, you immediately understand the client profile and opportunity quality, and you can paste a persuasive, job-specific proposal draft that you then customize and send—with speed, but without stepping over Upwork’s automation boundaries. citeturn1view0turn32search0turn12view0