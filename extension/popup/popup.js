/**
 * popup.js — Logic for Upwork Job Monitor popup
 *
 * Polls GET /status from Python server (via service worker message relay).
 * Fetches recent matches from GET /matches and renders them.
 * Exposes Clear DB and manual Refresh controls.
 */

"use strict";

const POLL_INTERVAL_MS = 10_000; // refresh UI every 10s while popup is open
const UPWORK_SEARCH_URL =
  "https://www.upwork.com/nx/search/jobs/?sort=recency";

// ── DOM refs ──────────────────────────────────────────────────────────────

const el = {
  statusDot: document.getElementById("statusDot"),
  jobsToday: document.getElementById("jobsToday"),
  matchesToday: document.getElementById("matchesToday"),
  lastScan: document.getElementById("lastScan"),
  matchList: document.getElementById("matchList"),
  emptyState: document.getElementById("emptyState"),
  btnClear: document.getElementById("btnClear"),
  btnOpenUpwork: document.getElementById("btnOpenUpwork"),
  btnRefresh: document.getElementById("btnRefresh"),
  btnDashboard: document.getElementById("btnDashboard"),
};

// ── State ─────────────────────────────────────────────────────────────────

let pollTimer = null;

// ── Init ──────────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  refreshAll();
  pollTimer = setInterval(refreshAll, POLL_INTERVAL_MS);

  el.btnRefresh.addEventListener("click", () => {
    el.btnRefresh.disabled = true;
    refreshAll().finally(() => {
      el.btnRefresh.disabled = false;
    });
  });

  el.btnClear.addEventListener("click", handleClear);
  el.btnOpenUpwork.addEventListener("click", () => {
    chrome.tabs.create({ url: UPWORK_SEARCH_URL });
  });
  el.btnDashboard.addEventListener("click", () => {
    chrome.tabs.create({ url: chrome.runtime.getURL("dashboard/dashboard.html") });
  });
});

// Clean up poll timer when popup closes
window.addEventListener("unload", () => {
  if (pollTimer) clearInterval(pollTimer);
});

// ── Data refresh ──────────────────────────────────────────────────────────

async function refreshAll() {
  await Promise.allSettled([loadStatus(), loadMatches()]);
}

async function loadStatus() {
  try {
    const result = await sendToSW({ type: "GET_STATUS" });

    if (!result.ok) {
      setOffline();
      return;
    }

    const s = result.data;
    setOnline();
    el.jobsToday.textContent = s.jobs_today ?? "0";
    el.matchesToday.textContent = s.matches_today ?? "0";
    el.lastScan.textContent = s.last_scan
      ? formatRelativeTime(s.last_scan)
      : "Never";
  } catch (_) {
    setOffline();
  }
}

async function loadMatches() {
  try {
    const result = await sendToSW({ type: "GET_MATCHES" });

    if (!result.ok || !result.data?.matches) {
      showEmpty("No matches yet.");
      return;
    }

    renderMatches(result.data.matches);
  } catch (_) {
    showEmpty("Could not load matches.");
  }
}

// ── Rendering ─────────────────────────────────────────────────────────────

function renderMatches(matches) {
  if (!matches || matches.length === 0) {
    showEmpty("No matches yet — waiting for new jobs.");
    return;
  }

  // Clear loading/empty state
  el.matchList.innerHTML = "";

  for (const match of matches.slice(0, 15)) {
    const item = buildMatchItem(match);
    el.matchList.appendChild(item);
  }
}

function buildMatchItem(match) {
  const job = match.job || {};
  const score = match.score ?? null;
  const title = job.title || "Untitled Job";
  const url = job.url || null;

  const item = document.createElement("div");
  item.className = "match-item";

  if (url) {
    item.addEventListener("click", () => chrome.tabs.create({ url }));
    item.title = "Open job in new tab";
  }

  // Score badge
  let scoreHtml = "";
  if (score !== null) {
    const pct = Math.round(score * 100);
    const cls =
      pct >= 75 ? "score-high" : pct >= 50 ? "score-medium" : "score-low";
    scoreHtml = `<span class="match-score ${cls}">${pct}%</span>`;
  }

  // Budget summary
  const budgetText = formatBudget(job.budget);

  // Skills preview (first 3)
  const skills = (job.skills || []).slice(0, 3).join(", ");

  item.innerHTML = `
    <div class="match-row">
      <span class="match-title" title="${escapeHtml(title)}">${escapeHtml(title)}</span>
      ${scoreHtml}
    </div>
    <div class="match-meta">
      ${budgetText ? escapeHtml(budgetText) + " &nbsp;·&nbsp; " : ""}${escapeHtml(skills || "No skills listed")}
    </div>
  `;

  return item;
}

function showEmpty(message) {
  el.matchList.innerHTML = "";
  const div = document.createElement("div");
  div.className = "empty";
  div.textContent = message;
  el.matchList.appendChild(div);
}

// ── Controls ──────────────────────────────────────────────────────────────

async function handleClear() {
  el.btnClear.disabled = true;
  el.btnClear.textContent = "Clearing…";

  try {
    // Ask content scripts on active Upwork tabs to clear their DB
    const tabs = await chrome.tabs.query({
      url: [
        "*://www.upwork.com/nx/search/jobs/*",
        "*://www.upwork.com/jobs/*",
        "*://www.upwork.com/nx/jobs/*",
      ],
    });

    const promises = tabs.map((tab) =>
      chrome.tabs
        .sendMessage(tab.id, { type: "CLEAR_DB" })
        .catch(() => null)
    );
    await Promise.allSettled(promises);

    // Reset match count in service worker
    await sendToSW({ type: "RESET_MATCH_COUNT" });

    showEmpty("Database cleared. Will re-process on next scan.");
  } catch (err) {
    showEmpty("Clear failed: " + err.message);
  } finally {
    el.btnClear.disabled = false;
    el.btnClear.textContent = "Clear DB";
  }
}

// ── Status helpers ────────────────────────────────────────────────────────

function setOnline() {
  el.statusDot.className = "status-dot online";
  el.statusDot.title = "Python server connected";
}

function setOffline() {
  el.statusDot.className = "status-dot offline";
  el.statusDot.title = "Python server offline";
  el.jobsToday.textContent = "—";
  el.matchesToday.textContent = "—";
  el.lastScan.textContent = "Server offline";
}

// ── Utilities ─────────────────────────────────────────────────────────────

/**
 * Sends a message to the service worker and returns the response.
 */
function sendToSW(message) {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage(message, (response) => {
      if (chrome.runtime.lastError) {
        reject(new Error(chrome.runtime.lastError.message));
      } else {
        resolve(response);
      }
    });
  });
}

function formatRelativeTime(isoString) {
  try {
    const date = new Date(isoString);
    const diffSec = Math.floor((Date.now() - date.getTime()) / 1000);
    if (diffSec < 60) return `${diffSec}s ago`;
    if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
    return `${Math.floor(diffSec / 3600)}h ago`;
  } catch (_) {
    return isoString;
  }
}

function formatBudget(budget) {
  if (!budget) return "";
  if (budget.type === "HOURLY") {
    const min = budget.minHourly;
    const max = budget.maxHourly;
    if (min && max) return `$${min}–$${max}/hr`;
    if (min) return `$${min}+/hr`;
    if (max) return `Up to $${max}/hr`;
    return "Hourly";
  }
  if (budget.amount) return `$${budget.amount.toLocaleString()} fixed`;
  return "Fixed price";
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
