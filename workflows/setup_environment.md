# Setup Environment

## Objective
Set up the development environment for the Upwork Job Monitoring Tool.

## Prerequisites
- Python 3.11+ installed
- Chrome browser installed
- Git installed
- Active Upwork account (for extension to read your session)
- Anthropic API key (for AI analysis — get at https://console.anthropic.com/)

## Steps

### 1. Python Environment
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure .env
```bash
cp .env.example .env
```
Edit `.env` and fill in your credentials:
- `ANTHROPIC_API_KEY` — required for AI analysis
- `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` — optional, for Telegram alerts
- `SMTP_*` — optional, for email alerts
- `GOOGLE_SHEETS_ID` — optional, for export

### 3. Configure Search Profile
Edit `.tmp/search_profiles.json`:
- Set `keywords.include` to your target niche terms
- Set `keywords.exclude` to filter out irrelevant jobs
- Set `budget.min_hourly` or `budget.min_fixed` to your floor
- Set `location.whitelist` or `location.blacklist` as needed

### 4. Configure Freelancer Profile
Edit `.tmp/freelancer_profile.json`:
- Fill in your name, niche statement, skills
- Add proof points (past wins, metrics, testimonials)
- Add portfolio links
- Set your preferred proposal tone and style

### 5. Install Chrome Extension
1. Open Chrome → `chrome://extensions/`
2. Enable "Developer mode" (top right)
3. Click "Load unpacked"
4. Select the `extension/` directory
5. Navigate to Upwork job search to verify it loads

### 6. Start Python Server
```bash
python tools/local_server.py
```
Server runs on `localhost:8484` by default.

## Edge Cases
- If Python is not on PATH on Windows, use full path: `C:\Users\pc\AppData\Local\Programs\Python\Python312\python.exe`
- If port 8484 is taken, change `SERVER_PORT` in `.env`

## Expected Output
- Python dependencies installed
- Extension loaded in Chrome
- Server running and accepting POST /jobs requests
