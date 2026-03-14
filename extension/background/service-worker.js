/**
 * service-worker.js — Background service worker for Upwork Job Monitor (MV3)
 *
 * Responsibilities:
 *  - Register a 30-second polling alarm ("poll")
 *  - On each alarm, message the active Upwork tab to trigger a data re-read
 *  - Receive match notifications from Python server via bridge calls
 *  - Show chrome.notifications for new high-score matches
 */

"use strict";

const ALARM_NAME = "poll";
const POLL_INTERVAL_MINUTES = 0.5; // 30 seconds
const SERVER_BASE = "http://localhost:8484";

// ── Lifecycle: register alarm on install/startup ───────────────────────────

chrome.runtime.onInstalled.addListener(() => {
  registerAlarm();
  console.log("[UWMonitor SW] Extension installed, alarm registered.");
});

chrome.runtime.onStartup.addListener(() => {
  registerAlarm();
  console.log("[UWMonitor SW] Browser started, alarm registered.");
});

function registerAlarm() {
  chrome.alarms.get(ALARM_NAME, (existing) => {
    if (!existing) {
      chrome.alarms.create(ALARM_NAME, {
        periodInMinutes: POLL_INTERVAL_MINUTES,
      });
    }
  });
}

// ── Alarm handler ─────────────────────────────────────────────────────────

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name !== ALARM_NAME) return;
  triggerActiveTabs();
  checkForNewMatches();
});

/**
 * Finds all active Upwork tabs and sends them a TRIGGER_SCAN message
 * so interceptor.js re-runs the DOM fallback scan.
 */
async function triggerActiveTabs() {
  try {
    const tabs = await chrome.tabs.query({
      url: [
        "*://www.upwork.com/nx/search/jobs/*",
        "*://www.upwork.com/jobs/*",
        "*://www.upwork.com/nx/jobs/*",
      ],
    });

    if (tabs.length === 0) return;

    for (const tab of tabs) {
      try {
        await chrome.tabs.sendMessage(tab.id, { type: "TRIGGER_SCAN" });
      } catch (err) {
        // Tab may have navigated away — not an error
      }
    }
  } catch (err) {
    console.warn("[UWMonitor SW] triggerActiveTabs error:", err);
  }
}

// ── Match polling: check Python server for new matches ────────────────────

let lastKnownMatchCount = 0;

async function checkForNewMatches() {
  try {
    const response = await fetch(`${SERVER_BASE}/status`, {
      method: "GET",
      signal: AbortSignal.timeout(5000),
    });

    if (!response.ok) return;

    const status = await response.json();
    const matchesCount = status.matches_today ?? 0;

    if (matchesCount > lastKnownMatchCount) {
      const newCount = matchesCount - lastKnownMatchCount;
      lastKnownMatchCount = matchesCount;
      await fetchAndNotifyMatches(newCount);
    } else {
      // Sync count without notification (e.g. after clear)
      lastKnownMatchCount = matchesCount;
    }
  } catch (_) {
    // Server not running — silently ignore
  }
}

/**
 * Fetches latest matches from Python server and shows desktop notification
 * for any that scored above threshold.
 */
async function fetchAndNotifyMatches(newCount) {
  try {
    const response = await fetch(`${SERVER_BASE}/matches`, {
      method: "GET",
      signal: AbortSignal.timeout(5000),
    });

    if (!response.ok) return;

    const data = await response.json();
    const matches = data.matches || [];

    // Show notification for the newest high-score match
    if (matches.length > 0) {
      const top = matches[0]; // Server returns sorted by score desc
      const jobTitle = top.job?.title || "New Upwork Job";
      const score = top.score ? Math.round(top.score * 100) : null;
      const scoreText = score !== null ? ` (${score}% match)` : "";

      showMatchNotification(jobTitle + scoreText, top.job?.url);
    }
  } catch (_) {}
}

// ── Notifications ─────────────────────────────────────────────────────────

function showMatchNotification(title, jobUrl) {
  const notifId = `match_${Date.now()}`;

  chrome.notifications.create(notifId, {
    type: "basic",
    iconUrl: "../icons/icon48.png",
    title: "Upwork Match Found!",
    message: title,
    priority: 2,
    buttons: jobUrl ? [{ title: "View Job" }] : [],
  });

  // Store the job URL so we can open it on button click
  if (jobUrl) {
    chrome.storage.session
      .set({ [`notif_url_${notifId}`]: jobUrl })
      .catch(() => {});
  }
}

chrome.notifications.onButtonClicked.addListener((notifId, buttonIndex) => {
  if (buttonIndex === 0) {
    chrome.storage.session.get(`notif_url_${notifId}`, (result) => {
      const url = result[`notif_url_${notifId}`];
      if (url) {
        chrome.tabs.create({ url });
        chrome.storage.session.remove(`notif_url_${notifId}`);
      }
    });
  }
  chrome.notifications.clear(notifId);
});

chrome.notifications.onClicked.addListener((notifId) => {
  chrome.storage.session.remove(`notif_url_${notifId}`).catch(() => {});
  chrome.notifications.clear(notifId);
});

// ── Message handler (from popup or content scripts) ───────────────────────

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "GET_STATUS") {
    fetch(`${SERVER_BASE}/status`, {
      signal: AbortSignal.timeout(5000),
    })
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch((err) =>
        sendResponse({ ok: false, error: String(err) })
      );
    return true; // async
  }

  if (message.type === "GET_MATCHES") {
    fetch(`${SERVER_BASE}/matches`, {
      signal: AbortSignal.timeout(5000),
    })
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch((err) =>
        sendResponse({ ok: false, error: String(err) })
      );
    return true; // async
  }

  if (message.type === "RESET_MATCH_COUNT") {
    lastKnownMatchCount = 0;
    sendResponse({ ok: true });
  }

  if (message.type === "SESSION_EXPIRED") {
    chrome.notifications.create("session_expired_" + Date.now(), {
      type: "basic",
      iconUrl: "../icons/icon48.png",
      title: "Upwork Session Expired",
      message: "Your Upwork session has expired. Please log in again to continue monitoring.",
      priority: 2,
    });
    sendResponse({ ok: true });
    return;
  }

  // Default: unknown message type
  sendResponse({ ok: false, error: "Unknown message type: " + message.type });
});

console.log("[UWMonitor SW] Service worker started.");
