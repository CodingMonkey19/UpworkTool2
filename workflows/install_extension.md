# Install Chrome Extension

## Steps

1. Open Chrome and navigate to `chrome://extensions`
2. Enable **Developer Mode** (toggle in top-right)
3. Click **Load unpacked**
4. Select the `extension/` folder from this repo
5. Pin the extension icon in the toolbar (click puzzle piece icon → pin)

## Verify

1. Navigate to any Upwork job search page
2. Open DevTools Console (F12) — look for `[UWMonitor] Interceptor loaded on...`
3. Click the extension popup icon — status dot should show green if the Python server is running

## Troubleshooting

- **Content script not loading**: Check `chrome://extensions` for errors. Ensure manifest.json is valid JSON.
- **CORS errors in console**: Make sure the Python server is running on `localhost:8484`. The server allows CORS from chrome-extension origins.
- **Popup shows "offline"**: Start the Python server: `python tools/local_server.py`
- **No jobs captured**: Make sure you're on `upwork.com/nx/search/jobs/*` or `upwork.com/jobs/*` pages. The interceptor only activates on these URL patterns.
