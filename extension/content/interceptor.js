/**
 * interceptor.js — Content script for Upwork Job Monitor
 *
 * Hooks fetch() and XMLHttpRequest to intercept Upwork's own GraphQL calls.
 * Filters for responses containing marketplaceJobPostingsSearch.
 * Extracts job arrays, deduplicates via IndexedDB, posts new jobs to Python server.
 * Falls back to DOM parsing if GraphQL interception misses jobs.
 */

(function () {
  "use strict";

  // ── GraphQL operation name we care about ──────────────────────────────────
  const TARGET_OPERATION = "marketplaceJobPostingsSearch";

  // ── Job extraction from GraphQL response ─────────────────────────────────

  /**
   * Recursively walks the GraphQL response to find the job postings array.
   * Upwork nests results under data.marketplaceJobPostingsSearch.results or
   * data.searchResults.results depending on version.
   */
  function extractJobsFromGraphQL(data) {
    try {
      // Primary path: marketplaceJobPostingsSearch
      const search =
        data?.data?.marketplaceJobPostingsSearch ||
        data?.data?.searchResults ||
        null;

      if (!search) return [];

      const results = search.results || search.edges || [];
      if (!Array.isArray(results) || results.length === 0) return [];

      return results.map(normalizeJob).filter(Boolean);
    } catch (err) {
      console.warn("[UWMonitor] extractJobsFromGraphQL error:", err);
      return [];
    }
  }

  /**
   * Normalizes a raw GraphQL job node into our canonical API contract shape.
   */
  function normalizeJob(raw) {
    try {
      const node = raw?.node || raw;
      if (!node) return null;

      const jobId = node.id || node.ciphertext || null;
      if (!jobId) return null;

      // Budget normalization
      let budget = {
        type: "FIXED",
        amount: null,
        minHourly: null,
        maxHourly: null,
      };

      const engType = node.contractorTier?.id || node.jobType || "";
      if (
        node.hourlyBudgetMin !== undefined ||
        node.hourlyBudgetMax !== undefined
      ) {
        budget = {
          type: "HOURLY",
          amount: null,
          minHourly: node.hourlyBudgetMin ?? null,
          maxHourly: node.hourlyBudgetMax ?? null,
        };
      } else if (node.amount?.amount !== undefined) {
        budget = {
          type: "FIXED",
          amount: node.amount.amount ?? null,
          minHourly: null,
          maxHourly: null,
        };
      } else if (node.budget?.type) {
        budget = {
          type: node.budget.type === "HOURLY" ? "HOURLY" : "FIXED",
          amount: node.budget.amount ?? null,
          minHourly: node.budget.minHourly ?? null,
          maxHourly: node.budget.maxHourly ?? null,
        };
      }

      // Skills
      const skills = (node.skills || node.attrs || []).map(
        (s) => s.prettyName || s.label || s.name || s
      ).filter((s) => typeof s === "string");

      // Client info
      const client = node.client || node.buyer || {};
      const location = client.location || client.country || {};

      // URL construction
      let jobUrl = null;
      const cipher = node.ciphertext || null;
      if (cipher) {
        jobUrl = `https://www.upwork.com/jobs/${cipher}`;
      } else if (node.id) {
        jobUrl = `https://www.upwork.com/jobs/~${node.id}`;
      }

      return {
        id: String(jobId),
        title: node.title || node.name || "",
        description: node.description || node.snippet || "",
        publishedDateTime:
          node.publishedDateTime ||
          node.createdOn ||
          node.publishTime ||
          new Date().toISOString(),
        budget,
        experienceLevel:
          node.experienceLevel?.label ||
          node.tierText ||
          node.experienceLevel ||
          null,
        proposalCount:
          node.proposalsTier?.label !== undefined
            ? null // tier label not a count
            : node.totalProposals ?? node.proposalCount ?? null,
        skills,
        url: jobUrl,
        ciphertext: cipher,
        client: {
          totalSpent: client.totalSpent?.amount ?? client.totalCharges ?? null,
          totalFeedback: client.feedbackRound?.score ?? client.rating ?? null,
          totalReviews:
            client.feedbackRound?.count ?? client.reviewsCount ?? null,
          totalHires: client.totalHires ?? null,
          paymentVerified: client.paymentVerificationStatus === "VERIFIED" ||
            client.isPaymentVerified ??
            null,
          location: {
            country:
              location.country ||
              (typeof location === "string" ? location : null),
            city: location.city || null,
          },
        },
      };
    } catch (err) {
      console.warn("[UWMonitor] normalizeJob error:", err, raw);
      return null;
    }
  }

  // ── Process extracted jobs through dedup + bridge ─────────────────────────

  async function processJobs(jobs) {
    if (!jobs || jobs.length === 0) return;

    try {
      await JobDB.init();
    } catch (err) {
      console.warn("[UWMonitor] IndexedDB init failed:", err);
      return;
    }

    const newJobs = [];
    for (const job of jobs) {
      try {
        const known = await JobDB.is_known(job.id);
        if (!known) {
          await JobDB.mark_seen(job.id);
          newJobs.push(job);
        }
      } catch (err) {
        console.warn("[UWMonitor] dedup check failed for", job.id, err);
      }
    }

    if (newJobs.length === 0) return;

    console.log(`[UWMonitor] ${newJobs.length} new job(s) found, posting...`);
    try {
      await Bridge.postJobs(newJobs);
    } catch (err) {
      console.warn("[UWMonitor] bridge postJobs failed:", err);
    }
  }

  // ── fetch() hook ──────────────────────────────────────────────────────────

  const originalFetch = window.fetch.bind(window);

  window.fetch = async function (input, init) {
    const url = typeof input === "string" ? input : input?.url || "";
    const body =
      typeof init?.body === "string" ? init.body : null;

    // Only intercept Upwork GraphQL endpoints
    const isGraphQL =
      url.includes("/api/graphql") ||
      url.includes("upwork.com/api/");

    if (isGraphQL && body) {
      try {
        const parsed = JSON.parse(body);
        const operationName =
          parsed.operationName ||
          (Array.isArray(parsed) && parsed[0]?.operationName);

        if (operationName === TARGET_OPERATION || isTargetQuery(body)) {
          const response = await originalFetch(input, init);

          // Session expiry detection
          if (response.status === 401 || response.status === 403) {
            console.warn("[UWMonitor] Auth error detected — session may have expired");
            try {
              chrome.runtime.sendMessage({ type: "SESSION_EXPIRED", status: response.status });
            } catch (_) {}
            return response;
          }

          // Clone so the original can still be consumed by the page
          const clone = response.clone();
          clone
            .json()
            .then((data) => {
              const jobs = extractJobsFromGraphQL(
                Array.isArray(data) ? data[0] : data
              );
              processJobs(jobs);
            })
            .catch(() => {});
          return response;
        }
      } catch (_) {
        // JSON parse failed — not a GraphQL call we care about
      }
    }

    return originalFetch(input, init);
  };

  // ── XHR hook ─────────────────────────────────────────────────────────────

  const OriginalXHR = window.XMLHttpRequest;

  window.XMLHttpRequest = function () {
    const xhr = new OriginalXHR();
    let requestBody = null;
    let requestUrl = "";

    const originalOpen = xhr.open.bind(xhr);
    xhr.open = function (method, url, ...rest) {
      requestUrl = url || "";
      return originalOpen(method, url, ...rest);
    };

    const originalSend = xhr.send.bind(xhr);
    xhr.send = function (body) {
      requestBody = body;

      const isGraphQL =
        requestUrl.includes("/api/graphql") ||
        requestUrl.includes("upwork.com/api/");

      if (isGraphQL && body) {
        xhr.addEventListener("load", function () {
          if (xhr.status !== 200) return;
          try {
            const data = JSON.parse(xhr.responseText);
            if (isTargetQuery(requestBody)) {
              const jobs = extractJobsFromGraphQL(
                Array.isArray(data) ? data[0] : data
              );
              processJobs(jobs);
            }
          } catch (_) {}
        });
      }

      return originalSend(body);
    };

    return xhr;
  };

  // Copy static properties from OriginalXHR
  Object.setPrototypeOf(window.XMLHttpRequest, OriginalXHR);
  Object.setPrototypeOf(window.XMLHttpRequest.prototype, OriginalXHR.prototype);

  // ── Helper: check if request body targets our operation ───────────────────

  function isTargetQuery(body) {
    if (!body) return false;
    return (
      body.includes(TARGET_OPERATION) ||
      body.includes("marketplaceJobPostings") ||
      body.includes("searchResults")
    );
  }

  // ── DOM Fallback: parse job cards already rendered on the page ────────────

  function parseDOMJobs() {
    const jobs = [];

    // Upwork job search result tiles have data-test="job-tile" or similar
    const tiles = document.querySelectorAll(
      '[data-test="job-tile"], [data-test="JobTile"], .job-tile, article[data-job-uid]'
    );

    tiles.forEach((tile) => {
      try {
        const jobId =
          tile.dataset.jobUid ||
          tile.dataset.jobId ||
          tile.dataset.ciphertext ||
          null;

        if (!jobId) return;

        const titleEl = tile.querySelector(
          'h2, h3, [data-test="job-title"], .job-title, a[href*="/jobs/"]'
        );
        const title = titleEl?.textContent?.trim() || "";

        const descEl = tile.querySelector(
          '[data-test="job-description"], .job-description, p'
        );
        const description = descEl?.textContent?.trim() || "";

        const budgetEl = tile.querySelector(
          '[data-test="budget"], .budget, [class*="budget"]'
        );
        const budgetText = budgetEl?.textContent?.trim() || "";

        // Crude budget parse
        let budget = { type: "FIXED", amount: null, minHourly: null, maxHourly: null };
        if (budgetText.includes("/hr") || budgetText.includes("hourly")) {
          const nums = budgetText.match(/[\d,]+\.?\d*/g) || [];
          budget = {
            type: "HOURLY",
            amount: null,
            minHourly: nums[0] ? parseFloat(nums[0].replace(",", "")) : null,
            maxHourly: nums[1] ? parseFloat(nums[1].replace(",", "")) : null,
          };
        } else {
          const nums = budgetText.match(/[\d,]+\.?\d*/g) || [];
          budget.amount = nums[0] ? parseFloat(nums[0].replace(",", "")) : null;
        }

        // Skills
        const skillEls = tile.querySelectorAll(
          '[data-test="skill"], .skill-badge, [class*="skill"]'
        );
        const skills = Array.from(skillEls).map((el) =>
          el.textContent.trim()
        ).filter(Boolean);

        // URL
        const linkEl = tile.querySelector('a[href*="/jobs/"]');
        const url = linkEl
          ? new URL(linkEl.href, window.location.href).href
          : null;

        jobs.push({
          id: jobId,
          title,
          description,
          publishedDateTime: new Date().toISOString(),
          budget,
          experienceLevel: null,
          proposalCount: null,
          skills,
          url,
          ciphertext: null,
          client: {
            totalSpent: null,
            totalFeedback: null,
            totalReviews: null,
            totalHires: null,
            paymentVerified: null,
            location: { country: null, city: null },
          },
        });
      } catch (err) {
        console.warn("[UWMonitor] DOM parse error for tile:", err);
      }
    });

    return jobs;
  }

  // ── Listen for service-worker "re-read" messages ──────────────────────────

  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === "TRIGGER_SCAN") {
      const domJobs = parseDOMJobs();
      processJobs(domJobs).then(() => {
        sendResponse({ status: "ok", found: domJobs.length });
      });
      return true; // async sendResponse
    }

    if (message.type === "CLEAR_DB") {
      JobDB.clear()
        .then(() => sendResponse({ status: "cleared" }))
        .catch((err) => sendResponse({ status: "error", error: String(err) }));
      return true;
    }
  });

  // ── Auto-scan on page load (DOM fallback) ────────────────────────────────

  function autoScan() {
    const domJobs = parseDOMJobs();
    if (domJobs.length > 0) {
      processJobs(domJobs);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", autoScan);
  } else {
    // Small delay to let React/Angular render job tiles
    setTimeout(autoScan, 1500);
  }

  // Re-scan on URL changes (SPA navigation)
  let lastUrl = location.href;
  const urlObserver = new MutationObserver(() => {
    if (location.href !== lastUrl) {
      lastUrl = location.href;
      setTimeout(autoScan, 1500);
    }
  });
  urlObserver.observe(document.body || document.documentElement, {
    childList: true,
    subtree: true,
  });

  console.log("[UWMonitor] Interceptor loaded on", location.href);
})();
