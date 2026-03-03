/// <reference types="vite/client" />
import axios, { type AxiosRequestConfig, type AxiosError } from 'axios';
import { addFailedEndpoint, removeFailedEndpoint } from './api-status';
import { getApiBaseUrl } from './api-config';

const API_BASE_URL = getApiBaseUrl();

// ── Cold-start detection ───────────────────────────────────────────────────
// These status codes + network errors are the signature of a Cloud Run cold start.
// 4xx and 500 are NOT cold-start — they indicate real client/server errors.
const COLD_START_CODES = new Set([502, 503, 504]);

function isColdStartError(error: AxiosError): boolean {
  if (!error.response) return true; // Network error / timeout → likely cold start
  return COLD_START_CODES.has(error.response.status);
}

// ── Retry with exponential backoff ─────────────────────────────────────────
const MAX_RETRIES = 3;
const BASE_DELAY_MS = 2000; // 2s, 4s, 8s

function retryDelay(attempt: number): number {
  const exponential = BASE_DELAY_MS * Math.pow(2, attempt);
  const jitter = exponential * 0.2 * Math.random(); // 0-20% jitter
  return exponential + jitter;
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ── Axios instance ─────────────────────────────────────────────────────────
const axiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000, // 45s — gives Cloud Run cold starts more headroom
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - attach auth token
axiosInstance.interceptors.request.use(
  async (config) => {
    const { auth } = await import('@/config/firebase');
    const token = await auth.currentUser?.getIdToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor — retry cold-start errors, then track failures
axiosInstance.interceptors.response.use(
  (response) => {
    // Endpoint succeeded — remove from failed list if previously tracked
    const url = response.config.url || '';
    const method = response.config.method || 'GET';
    removeFailedEndpoint(url, method);
    return response.data;
  },
  async (error: AxiosError) => {
    const config = error.config;
    if (!config) return Promise.reject(error.response?.data || error);

    const url = config.url || '';
    const method = config.method || 'GET';
    const status = error.response?.status;

    // Track retry state on the config object
    const retryState = (config as any).__retryCount ?? 0;

    // Only retry cold-start signatures (502, 503, 504, network errors)
    // Never retry 4xx (client errors) or 500 (genuine server bugs)
    if (isColdStartError(error) && retryState < MAX_RETRIES) {
      (config as any).__retryCount = retryState + 1;
      const delay = retryDelay(retryState);
      await sleep(delay);
      return axiosInstance.request(config);
    }

    // All retries exhausted (or non-retryable error) — NOW record the failure
    const isServiceDown = !status || status >= 500;
    if (url) {
      if (isServiceDown) {
        addFailedEndpoint(url, method, status);
      } else {
        removeFailedEndpoint(url, method);
      }
    }

    return Promise.reject(error.response?.data || error);
  }
);

// Re-export with corrected types since the response interceptor unwraps response.data
interface TypedApiClient {
  get<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>;
  post<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>;
  put<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>;
  patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>;
  delete<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>;
}

export const apiClient = axiosInstance as unknown as TypedApiClient;
