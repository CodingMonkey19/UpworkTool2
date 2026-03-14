/**
 * bridge.js — HTTP bridge to the local Python pipeline server (localhost:8484)
 *
 * API:
 *   Bridge.postJobs(jobs)  → Promise<object>  — POST /jobs
 *   Bridge.getMatches()    → Promise<object>  — GET /matches
 *   Bridge.getStatus()     → Promise<object>  — GET /status
 *
 * All methods return the parsed JSON response body on success.
 * On network failure or non-2xx response they throw with a descriptive message.
 */

const Bridge = (() => {
  "use strict";

  const BASE_URL = "http://localhost:8484";
  const TIMEOUT_MS = 8000;
  const MAX_QUEUE_SIZE = 100;

  // Retry queue for failed POST requests
  const _pendingQueue = [];

  /**
   * Flush queued job batches that failed previously.
   */
  async function _flushQueue() {
    if (_pendingQueue.length === 0) return;

    const batch = _pendingQueue.shift();
    try {
      await _doPostJobs(batch);
      console.log(`[UWMonitor Bridge] Flushed queued batch (${batch.length} jobs). ${_pendingQueue.length} remaining.`);
      // Recursively try next batch
      if (_pendingQueue.length > 0) {
        await _flushQueue();
      }
    } catch (_) {
      // Server still unreachable — put batch back at front
      _pendingQueue.unshift(batch);
    }
  }

  /**
   * Internal POST /jobs implementation.
   */
  async function _doPostJobs(jobs) {
    const response = await fetchWithTimeout(`${BASE_URL}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jobs }),
    });

    if (!response.ok) {
      const text = await response.text().catch(() => "");
      throw new Error(
        `POST /jobs failed: HTTP ${response.status} — ${text.slice(0, 200)}`
      );
    }

    return response.json();
  }

  /**
   * POST /jobs
   *
   * Sends an array of normalised job objects to the Python pipeline.
   * On failure, queues the batch for retry on next call.
   */
  async function postJobs(jobs) {
    if (!Array.isArray(jobs) || jobs.length === 0) {
      return { received: 0, new: 0 };
    }

    // Try to flush any previously queued batches first
    await _flushQueue().catch(() => {});

    try {
      return await _doPostJobs(jobs);
    } catch (err) {
      // Queue for retry
      if (_pendingQueue.length < MAX_QUEUE_SIZE) {
        _pendingQueue.push(jobs);
        console.warn(
          `[UWMonitor Bridge] Server unreachable — queued batch (${jobs.length} jobs). Queue size: ${_pendingQueue.length}`
        );
      } else {
        console.warn(
          `[UWMonitor Bridge] Queue full (${MAX_QUEUE_SIZE}) — dropping batch of ${jobs.length} jobs`
        );
      }
      throw err;
    }
  }

  /**
   * GET /matches
   *
   * Retrieves recent AI-scored matches from the Python pipeline.
   * Expected response: { "matches": [{ "job": {...}, "ai_analysis": {...}, "score": 0.85 }] }
   */
  async function getMatches() {
    const response = await fetchWithTimeout(`${BASE_URL}/matches`, {
      method: "GET",
    });

    if (!response.ok) {
      throw new Error(`GET /matches failed: HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * GET /status
   *
   * Returns pipeline health stats for display in the popup.
   * Expected response: { "jobs_today": N, "matches_today": M, "last_scan": "ISO8601" }
   */
  async function getStatus() {
    const response = await fetchWithTimeout(`${BASE_URL}/status`, {
      method: "GET",
    });

    if (!response.ok) {
      throw new Error(`GET /status failed: HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * Wraps fetch() with an AbortSignal timeout.
   * Throws a descriptive error if the server is unreachable.
   */
  async function fetchWithTimeout(url, options = {}) {
    const controller = new AbortController();
    const timerId = setTimeout(() => controller.abort(), TIMEOUT_MS);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
      });
      return response;
    } catch (err) {
      if (err.name === "AbortError") {
        throw new Error(
          `[UWMonitor Bridge] Request timed out after ${TIMEOUT_MS}ms — is the Python server running on ${BASE_URL}?`
        );
      }
      // Likely "Failed to fetch" → server not running
      throw new Error(
        `[UWMonitor Bridge] Cannot reach server at ${BASE_URL} — ${err.message}`
      );
    } finally {
      clearTimeout(timerId);
    }
  }

  return { postJobs, getMatches, getStatus };
})();
