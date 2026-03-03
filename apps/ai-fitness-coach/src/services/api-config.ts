const DEFAULT_API_BASE_URL = '/api';

const LOCAL_HOSTNAMES = new Set([
  'localhost',
  '127.0.0.1',
  '0.0.0.0',
]);

function isAbsoluteUrl(value: string): boolean {
  return value.startsWith('http://') || value.startsWith('https://');
}

function normalizeApiBasePath(value: string): string {
  if (!value) return DEFAULT_API_BASE_URL;
  if (value.startsWith('/')) return value.replace(/\/$/, '') || DEFAULT_API_BASE_URL;
  return `/${value.replace(/^\/+/, '').replace(/\/$/, '')}`;
}

export function getApiBaseUrl(): string {
  const configured = (import.meta.env.VITE_API_BASE_URL || '').trim();
  const candidate = configured || DEFAULT_API_BASE_URL;

  if (typeof window === 'undefined') {
    return candidate;
  }

  // Prevent local browser CORS failures when VITE_API_BASE_URL points to prod.
  if (LOCAL_HOSTNAMES.has(window.location.hostname) && isAbsoluteUrl(candidate)) {
    return DEFAULT_API_BASE_URL;
  }

  return isAbsoluteUrl(candidate) ? candidate.replace(/\/$/, '') : normalizeApiBasePath(candidate);
}

export function getWebSocketBaseUrl(): string {
  const httpBase = getApiBaseUrl();

  if (isAbsoluteUrl(httpBase)) {
    return httpBase.replace(/^http/, 'ws').replace(/\/api\/?$/, '').replace(/\/$/, '');
  }

  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}`;
}
