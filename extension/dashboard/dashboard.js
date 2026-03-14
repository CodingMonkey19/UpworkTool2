/**
 * dashboard.js — Full-page dashboard for Upwork Job Monitor
 *
 * Polls GET /matches and GET /status from localhost:8484 every 30 seconds.
 * Renders match cards with metadata, client intelligence, AI insights,
 * and an editable proposal studio. Supports status updates via PATCH.
 */

"use strict";

const API_BASE = "http://localhost:8484";
const POLL_INTERVAL_MS = 30_000;

// ── DOM refs ──────────────────────────────────────────────────────────────

const dom = {
  jobsToday: document.getElementById("jobsToday"),
  matchesToday: document.getElementById("matchesToday"),
  lastScan: document.getElementById("lastScan"),
  statusDot: document.getElementById("statusDot"),
  matchContainer: document.getElementById("matchContainer"),
  emptyState: document.getElementById("emptyState"),
};

// ── State ─────────────────────────────────────────────────────────────────

let pollTimer = null;
let isOnline = false;

// ── Init ──────────────────────────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  refreshAll();
  pollTimer = setInterval(refreshAll, POLL_INTERVAL_MS);
});

// Clean up poll timer when page closes
window.addEventListener("unload", () => {
  if (pollTimer) clearInterval(pollTimer);
});

// ── Data refresh ──────────────────────────────────────────────────────────

async function refreshAll() {
  await Promise.allSettled([loadStatus(), loadMatches()]);
}

async function loadStatus() {
  try {
    const resp = await fetch(API_BASE + "/status", { signal: AbortSignal.timeout(5000) });
    if (!resp.ok) throw new Error("Status endpoint returned " + resp.status);
    const data = await resp.json();

    setOnline();
    dom.jobsToday.textContent = data.jobs_today ?? "0";
    dom.matchesToday.textContent = data.matches_today ?? "0";
    dom.lastScan.textContent = data.last_scan
      ? formatRelativeTime(data.last_scan)
      : "Never";
  } catch (_) {
    setOffline();
  }
}

async function loadMatches() {
  try {
    const resp = await fetch(API_BASE + "/matches", { signal: AbortSignal.timeout(5000) });
    if (!resp.ok) throw new Error("Matches endpoint returned " + resp.status);
    const data = await resp.json();

    if (!data.matches || data.matches.length === 0) {
      showEmpty("No matches yet — waiting for new jobs.");
      return;
    }
    renderMatches(data.matches);
  } catch (_) {
    if (!isOnline) {
      showEmpty("Server offline — cannot load matches.");
    } else {
      showEmpty("Could not load matches.");
    }
  }
}

// ── Rendering ─────────────────────────────────────────────────────────────

function renderMatches(matches) {
  dom.matchContainer.innerHTML = "";

  for (const match of matches) {
    const card = buildMatchCard(match);
    dom.matchContainer.appendChild(card);
  }
}

function buildMatchCard(match) {
  const job = match.job || {};
  const ai = match.ai_analysis || match.analysis || {};
  const client = job.client || {};
  const score = match.score ?? null;
  const title = job.title || "Untitled Job";
  const jobId = job.id || match.id || null;
  const status = match.status || job.status || "new";

  const card = document.createElement("div");
  card.className = "match-card";
  card.dataset.id = jobId || "";

  // ── Card header ──
  const header = document.createElement("div");
  header.className = "card-header";

  const h2 = document.createElement("h2");
  h2.textContent = title;
  header.appendChild(h2);

  if (score !== null) {
    const scoreBadge = document.createElement("span");
    scoreBadge.className = "card-score";
    scoreBadge.textContent = Math.round(score * 100) + "%";
    header.appendChild(scoreBadge);
  }

  const statusBadge = document.createElement("span");
  statusBadge.className = "card-status " + getStatusClass(status);
  statusBadge.textContent = status;
  header.appendChild(statusBadge);

  card.appendChild(header);

  // ── Metadata section ──
  const metaSection = createSection("Job Details");
  const metaGrid = document.createElement("div");
  metaGrid.className = "kv-grid";

  addKV(metaGrid, "Title", title);
  addKV(metaGrid, "Budget", formatBudget(job.budget));
  addKV(metaGrid, "Experience", job.experience_level || job.experienceLevel || "Not specified");
  addKV(metaGrid, "Proposals", job.proposals != null ? String(job.proposals) : "—");

  if (job.url) {
    const urlVal = document.createElement("div");
    urlVal.className = "kv-value";
    const link = document.createElement("a");
    link.href = job.url;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = job.url;
    urlVal.appendChild(link);

    const urlLabel = document.createElement("div");
    urlLabel.className = "kv-label";
    urlLabel.textContent = "URL";
    metaGrid.appendChild(urlLabel);
    metaGrid.appendChild(urlVal);
  }

  metaSection.appendChild(metaGrid);

  // Skills tags
  const skills = job.skills || [];
  if (skills.length > 0) {
    const skillsRow = document.createElement("div");
    skillsRow.className = "skills-row";
    for (const skill of skills) {
      const tag = document.createElement("span");
      tag.className = "skill-tag";
      tag.textContent = skill;
      skillsRow.appendChild(tag);
    }
    metaSection.appendChild(skillsRow);
  }

  card.appendChild(metaSection);

  // ── Client Intelligence section ──
  const clientSection = createSection("Client Intelligence");
  const clientGrid = document.createElement("div");
  clientGrid.className = "kv-grid";

  addKV(clientGrid, "Location", client.location || client.country || "—");
  addKV(clientGrid, "Total Spent", client.total_spent || client.totalSpent || "—");
  addKV(clientGrid, "Feedback", client.feedback_score || client.feedbackScore || client.rating || "—");
  addKV(clientGrid, "Hires", client.total_hires || client.totalHires || client.hires || "—");
  addKV(clientGrid, "Payment", client.payment_verified || client.paymentVerified ? "Verified" : (client.payment_method || "—"));

  clientSection.appendChild(clientGrid);
  card.appendChild(clientSection);

  // ── AI Insights section ──
  const aiSection = createSection("AI Insights");

  // Urgency badge
  const urgency = ai.urgency || ai.urgency_level || null;
  if (urgency) {
    const badge = document.createElement("span");
    badge.className = "badge " + getUrgencyClass(urgency);
    badge.textContent = "Urgency: " + urgency;
    aiSection.appendChild(badge);
    aiSection.appendChild(document.createElement("br"));
    aiSection.appendChild(document.createElement("br"));
  }

  // Summary
  const summary = ai.summary || ai.job_summary || null;
  if (summary) {
    const summaryP = document.createElement("div");
    summaryP.className = "summary-text";
    summaryP.textContent = summary;
    aiSection.appendChild(summaryP);
  }

  // Pain points
  const painPoints = ai.pain_points || ai.painPoints || [];
  if (painPoints.length > 0) {
    const ppLabel = document.createElement("div");
    ppLabel.className = "section-label";
    ppLabel.textContent = "Pain Points";
    ppLabel.style.marginTop = "8px";
    aiSection.appendChild(ppLabel);

    const ppList = document.createElement("ul");
    ppList.className = "list";
    for (const pp of painPoints) {
      const li = document.createElement("li");
      li.textContent = pp;
      ppList.appendChild(li);
    }
    aiSection.appendChild(ppList);
  }

  // Ideal freelancer
  const ideal = ai.ideal_freelancer || ai.idealFreelancer || null;
  if (ideal) {
    const idealLabel = document.createElement("div");
    idealLabel.className = "section-label";
    idealLabel.textContent = "Ideal Freelancer";
    idealLabel.style.marginTop = "8px";
    aiSection.appendChild(idealLabel);

    const idealP = document.createElement("div");
    idealP.className = "summary-text";
    idealP.textContent = ideal;
    aiSection.appendChild(idealP);
  }

  card.appendChild(aiSection);

  // ── Proposal Studio section ──
  const proposalSection = createSection("Proposal Studio");

  // Hook
  const hook = ai.hook || ai.opening_hook || null;
  if (hook) {
    const hookLabel = document.createElement("div");
    hookLabel.className = "section-label";
    hookLabel.textContent = "Opening Hook";
    proposalSection.appendChild(hookLabel);

    const hookBox = document.createElement("div");
    hookBox.className = "hook-box";
    hookBox.textContent = hook;
    proposalSection.appendChild(hookBox);
  }

  // Talking points
  const talkingPoints = ai.talking_points || ai.talkingPoints || [];
  if (talkingPoints.length > 0) {
    const tpLabel = document.createElement("div");
    tpLabel.className = "section-label";
    tpLabel.textContent = "Talking Points";
    proposalSection.appendChild(tpLabel);

    const tpList = document.createElement("ul");
    tpList.className = "list";
    for (const tp of talkingPoints) {
      const li = document.createElement("li");
      li.textContent = tp;
      tpList.appendChild(li);
    }
    proposalSection.appendChild(tpList);
  }

  // Objections
  const objections = ai.objections || ai.anticipated_objections || [];
  if (objections.length > 0) {
    const objLabel = document.createElement("div");
    objLabel.className = "section-label";
    objLabel.textContent = "Anticipated Objections";
    objLabel.style.marginTop = "12px";
    proposalSection.appendChild(objLabel);

    for (const obj of objections) {
      const objBox = document.createElement("div");
      objBox.className = "objection-box";
      if (typeof obj === "string") {
        objBox.textContent = obj;
      } else if (obj.objection && obj.response) {
        const strong = document.createElement("strong");
        strong.textContent = obj.objection;
        objBox.appendChild(strong);
        objBox.appendChild(document.createElement("br"));
        objBox.appendChild(document.createTextNode(obj.response));
      } else {
        objBox.textContent = JSON.stringify(obj);
      }
      proposalSection.appendChild(objBox);
    }
  }

  // Editable proposal draft
  const draftLabel = document.createElement("div");
  draftLabel.className = "section-label";
  draftLabel.style.marginTop = "12px";
  draftLabel.textContent = "Proposal Draft";
  proposalSection.appendChild(draftLabel);

  const proposalDraft = ai.proposal_draft || ai.proposalDraft || ai.draft || "";
  const textarea = document.createElement("textarea");
  textarea.className = "proposal-textarea";
  textarea.placeholder = "Write or edit your proposal here...";
  textarea.value = proposalDraft;
  proposalSection.appendChild(textarea);

  // Copy button
  const copyBtn = document.createElement("button");
  copyBtn.className = "copy-btn";
  copyBtn.textContent = "Copy Proposal";
  copyBtn.addEventListener("click", () => {
    const text = textarea.value;
    if (!text.trim()) return;
    navigator.clipboard.writeText(text).then(() => {
      copyBtn.textContent = "Copied!";
      setTimeout(() => { copyBtn.textContent = "Copy Proposal"; }, 2000);
    }).catch(() => {
      // Fallback for older browsers
      textarea.select();
      document.execCommand("copy");
      copyBtn.textContent = "Copied!";
      setTimeout(() => { copyBtn.textContent = "Copy Proposal"; }, 2000);
    });
  });
  proposalSection.appendChild(copyBtn);

  card.appendChild(proposalSection);

  // ── Action buttons ──
  const actions = document.createElement("div");
  actions.className = "card-actions";

  const btnOpened = createActionButton("Mark as Opened", "opened", jobId, statusBadge, status);
  const btnApplied = createActionButton("Mark as Applied", "applied", jobId, statusBadge, status);
  const btnArchived = createActionButton("Archive", "archived", jobId, statusBadge, status);

  actions.appendChild(btnOpened);
  actions.appendChild(btnApplied);
  actions.appendChild(btnArchived);

  card.appendChild(actions);

  return card;
}

// ── Section builder ───────────────────────────────────────────────────────

function createSection(label) {
  const section = document.createElement("div");
  section.className = "card-section";

  const labelEl = document.createElement("div");
  labelEl.className = "section-label";
  labelEl.textContent = label;
  section.appendChild(labelEl);

  return section;
}

// ── KV pair helper ────────────────────────────────────────────────────────

function addKV(grid, label, value) {
  const labelEl = document.createElement("div");
  labelEl.className = "kv-label";
  labelEl.textContent = label;

  const valueEl = document.createElement("div");
  valueEl.className = "kv-value";
  valueEl.textContent = value || "—";

  grid.appendChild(labelEl);
  grid.appendChild(valueEl);
}

// ── Action button builder ─────────────────────────────────────────────────

function createActionButton(text, targetStatus, jobId, statusBadge, currentStatus) {
  const btn = document.createElement("button");
  btn.className = "action-btn";
  if (currentStatus === targetStatus) {
    btn.classList.add("active");
  }
  btn.textContent = text;

  btn.addEventListener("click", async () => {
    if (!jobId) return;

    btn.disabled = true;
    btn.textContent = "Updating...";

    try {
      const resp = await fetch(API_BASE + "/jobs/" + encodeURIComponent(jobId) + "/status", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: targetStatus }),
      });

      if (resp.ok) {
        // Look up the live DOM card to avoid stale closure references
        // (renderMatches rebuilds the DOM on each poll cycle)
        const liveCard = dom.matchContainer.querySelector(`.match-card[data-id="${jobId}"]`);
        const liveBadge = liveCard ? liveCard.querySelector(".card-status") : statusBadge;

        // Update the status badge
        liveBadge.className = "card-status " + getStatusClass(targetStatus);
        liveBadge.textContent = targetStatus;

        // Update active state on sibling buttons
        const liveActions = liveCard ? liveCard.querySelector(".card-actions") : btn.parentElement;
        const siblings = liveActions.querySelectorAll(".action-btn");
        siblings.forEach((s) => s.classList.remove("active"));
        // Find the matching button in the live DOM
        siblings.forEach((s) => {
          if (s.textContent === text || s === btn) s.classList.add("active");
        });
      }
    } catch (err) {
      // Silently fail — the button will reset
    } finally {
      btn.disabled = false;
      btn.textContent = text;
    }
  });

  return btn;
}

// ── Status helpers ────────────────────────────────────────────────────────

function setOnline() {
  isOnline = true;
  dom.statusDot.className = "status-dot online";
  dom.statusDot.title = "Server connected";
}

function setOffline() {
  isOnline = false;
  dom.statusDot.className = "status-dot";
  dom.statusDot.title = "Server offline";
  dom.jobsToday.textContent = "—";
  dom.matchesToday.textContent = "—";
  dom.lastScan.textContent = "Offline";
}

function showEmpty(message) {
  dom.matchContainer.innerHTML = "";
  const div = document.createElement("div");
  div.className = "empty-state";
  div.textContent = message;
  dom.matchContainer.appendChild(div);
}

// ── Formatting helpers ────────────────────────────────────────────────────

function getStatusClass(status) {
  const s = (status || "new").toLowerCase();
  if (s === "new") return "status-new";
  if (s === "notified") return "status-notified";
  if (s === "opened") return "status-opened";
  if (s === "applied") return "status-applied";
  if (s === "archived") return "status-archived";
  return "status-new";
}

function getUrgencyClass(urgency) {
  const u = (urgency || "").toLowerCase();
  if (u === "low") return "badge-low";
  if (u === "medium") return "badge-medium";
  if (u === "high") return "badge-high";
  if (u === "critical") return "badge-critical";
  return "badge-medium";
}

function formatBudget(budget) {
  if (!budget) return "Not specified";
  if (budget.type === "HOURLY" || budget.type === "hourly") {
    const min = budget.minHourly || budget.min_hourly;
    const max = budget.maxHourly || budget.max_hourly;
    if (min && max) return "$" + min + "–$" + max + "/hr";
    if (min) return "$" + min + "+/hr";
    if (max) return "Up to $" + max + "/hr";
    return "Hourly";
  }
  if (budget.amount) return "$" + Number(budget.amount).toLocaleString() + " fixed";
  return "Fixed price";
}

function formatRelativeTime(isoString) {
  try {
    const date = new Date(isoString);
    const diffSec = Math.floor((Date.now() - date.getTime()) / 1000);
    if (diffSec < 0) return "just now";
    if (diffSec < 60) return diffSec + "s ago";
    if (diffSec < 3600) return Math.floor(diffSec / 60) + "m ago";
    if (diffSec < 86400) return Math.floor(diffSec / 3600) + "h ago";
    return Math.floor(diffSec / 86400) + "d ago";
  } catch (_) {
    return isoString;
  }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
