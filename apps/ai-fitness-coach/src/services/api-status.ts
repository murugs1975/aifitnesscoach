import { useSyncExternalStore } from 'react';

export interface FailedEndpoint {
  /** HTTP method (GET, POST, etc.) */
  method: string;
  /** Request path (e.g. /admin/analytics/overview) */
  path: string;
  /** HTTP status code if the server responded, undefined if network error */
  status?: number;
  /** When the failure was recorded */
  timestamp: number;
  /** True if error signature matches a Cloud Run cold start (502/503/504/network) */
  possibleColdStart: boolean;
}

// ── Internal state ──────────────────────────────────────────────────────────
const failedEndpoints = new Map<string, FailedEndpoint>();
const listeners = new Set<() => void>();
const EMPTY: FailedEndpoint[] = [];
let snapshot: FailedEndpoint[] = EMPTY;

// Auto-expire failures after 2 minutes (service will be warm by then)
const AUTO_EXPIRE_MS = 2 * 60 * 1000;
let expiryTimer: ReturnType<typeof setInterval> | null = null;

function startExpiryTimer() {
  if (expiryTimer) return;
  expiryTimer = setInterval(() => {
    const now = Date.now();
    let changed = false;
    for (const [key, ep] of failedEndpoints) {
      if (now - ep.timestamp > AUTO_EXPIRE_MS) {
        failedEndpoints.delete(key);
        changed = true;
      }
    }
    if (changed) emitChange();
    if (failedEndpoints.size === 0) stopExpiryTimer();
  }, 15_000); // Check every 15s
}

function stopExpiryTimer() {
  if (expiryTimer) {
    clearInterval(expiryTimer);
    expiryTimer = null;
  }
}

// Cold-start error signatures: 502, 503, 504, or no status (network error/timeout)
const COLD_START_CODES = new Set([502, 503, 504]);

function isColdStartSignature(status?: number): boolean {
  if (!status) return true; // network error / timeout
  return COLD_START_CODES.has(status);
}

function rebuildSnapshot() {
  snapshot = failedEndpoints.size === 0 ? EMPTY : Array.from(failedEndpoints.values());
}

function emitChange() {
  rebuildSnapshot();
  listeners.forEach((l) => l());
}

// ── Public API ──────────────────────────────────────────────────────────────

/** Record a failed endpoint. Called automatically by the axios response interceptor. */
export function addFailedEndpoint(path: string, method: string, status?: number) {
  const key = `${method.toUpperCase()} ${path}`;
  failedEndpoints.set(key, {
    method: method.toUpperCase(),
    path,
    status,
    timestamp: Date.now(),
    possibleColdStart: isColdStartSignature(status),
  });
  emitChange();
  startExpiryTimer();
}

/** Remove an endpoint from the failed list (it succeeded). Called automatically by the axios response interceptor. */
export function removeFailedEndpoint(path: string, method: string) {
  const key = `${method.toUpperCase()} ${path}`;
  if (failedEndpoints.delete(key)) {
    emitChange();
    if (failedEndpoints.size === 0) stopExpiryTimer();
  }
}

/** Clear all tracked failures (e.g. when user clicks Retry). */
export function clearFailedEndpoints() {
  if (failedEndpoints.size > 0) {
    failedEndpoints.clear();
    emitChange();
    stopExpiryTimer();
  }
}

// ── React hook ──────────────────────────────────────────────────────────────
function getSnapshot() {
  return snapshot;
}

function subscribe(callback: () => void) {
  listeners.add(callback);
  return () => listeners.delete(callback);
}

export function useApiStatus() {
  const endpoints = useSyncExternalStore(subscribe, getSnapshot, getSnapshot);

  const coldStartCount = endpoints.filter((ep) => ep.possibleColdStart).length;
  const genuineErrorCount = endpoints.length - coldStartCount;

  return {
    failedEndpoints: endpoints,
    hasFailures: endpoints.length > 0,
    coldStartCount,
    genuineErrorCount,
    /** @deprecated Use hasFailures instead */
    isApiDown: endpoints.length > 0,
  };
}
