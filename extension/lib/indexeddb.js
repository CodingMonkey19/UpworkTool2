/**
 * indexeddb.js — IndexedDB wrapper for O(1) job deduplication
 *
 * Object store: "seen_jobs"
 * Primary key: jobId (string)
 *
 * API:
 *   JobDB.init()              → Promise<void>   — open/upgrade DB
 *   JobDB.is_known(jobId)     → Promise<bool>   — O(1) existence check
 *   JobDB.mark_seen(jobId)    → Promise<void>   — insert record
 *   JobDB.clear()             → Promise<void>   — wipe all records
 */

const JobDB = (() => {
  "use strict";

  const DB_NAME = "upwork_monitor";
  const DB_VERSION = 1;
  const STORE_NAME = "seen_jobs";

  let _db = null;

  /**
   * Opens (and if needed upgrades) the database.
   * Safe to call multiple times — reuses existing connection.
   */
  function init() {
    if (_db) return Promise.resolve();

    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onupgradeneeded = (event) => {
        const db = event.target.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME, { keyPath: "jobId" });
        }
      };

      request.onsuccess = (event) => {
        _db = event.target.result;

        // Handle external database closure (e.g. version upgrade from another tab)
        _db.onversionchange = () => {
          _db.close();
          _db = null;
        };

        resolve();
      };

      request.onerror = () => {
        reject(new Error(`IndexedDB open failed: ${request.error?.message}`));
      };
    });
  }

  /**
   * O(1) existence check using IDBObjectStore.get() — primary key lookup.
   * Returns true if the jobId has already been seen.
   */
  function is_known(jobId) {
    return new Promise((resolve, reject) => {
      if (!_db) {
        reject(new Error("DB not initialised — call init() first"));
        return;
      }

      const tx = _db.transaction(STORE_NAME, "readonly");
      const store = tx.objectStore(STORE_NAME);
      const request = store.get(String(jobId));

      request.onsuccess = () => {
        resolve(request.result !== undefined);
      };

      request.onerror = () => {
        reject(new Error(`is_known failed: ${request.error?.message}`));
      };
    });
  }

  /**
   * Inserts a record for jobId so future is_known() calls return true.
   * Uses "put" so it's idempotent (no error if already present).
   */
  function mark_seen(jobId) {
    return new Promise((resolve, reject) => {
      if (!_db) {
        reject(new Error("DB not initialised — call init() first"));
        return;
      }

      const tx = _db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      const request = store.put({
        jobId: String(jobId),
        seenAt: Date.now(),
      });

      request.onsuccess = () => resolve();
      request.onerror = () => {
        reject(new Error(`mark_seen failed: ${request.error?.message}`));
      };
    });
  }

  /**
   * Deletes all records from the seen_jobs store.
   * Useful for manual resets from popup or service worker.
   */
  function clear() {
    return new Promise((resolve, reject) => {
      if (!_db) {
        reject(new Error("DB not initialised — call init() first"));
        return;
      }

      const tx = _db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      const request = store.clear();

      request.onsuccess = () => resolve();
      request.onerror = () => {
        reject(new Error(`clear failed: ${request.error?.message}`));
      };
    });
  }

  return { init, is_known, mark_seen, clear };
})();
