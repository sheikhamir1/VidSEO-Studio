import axios from 'axios';

/**
 * Single axios instance for the whole application.
 *
 * Development: VITE_API_BASE_URL (default `/api/v1`, proxied by Vite).
 * Production:  `/api/v1`, proxied by Nginx - never a hardcoded localhost URL.
 */
const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const apiClient = axios.create({
  baseURL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60_000,
});

/**
 * Local-first auth: if the user has set a backend APP_PASSWORD, send it as a
 * Bearer token on every request. The password is stored in localStorage (the
 * Settings page lets the user enter it). When no password is configured, no
 * header is sent and the backend allows the request (first-run mode).
 */
const STORAGE_KEY = 'vidseo-app-password';
const AUTH_REQUIRED_KEY = 'vidseo-auth-required';

apiClient.interceptors.request.use((config) => {
  const password = localStorage.getItem(STORAGE_KEY);
  if (password) {
    config.headers.Authorization = `Bearer ${password}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Stored password is wrong or missing - clear it and flag that auth is needed.
      localStorage.removeItem(STORAGE_KEY);
      localStorage.setItem(AUTH_REQUIRED_KEY, 'true');
    }
    return Promise.reject(error);
  },
);

/**
 * Store the backend APP_PASSWORD in localStorage so it is sent with every
 * request. Call this from the Settings page after the user sets/confirms the
 * password.
 */
export function setAppPassword(password) {
  localStorage.setItem(STORAGE_KEY, password);
}

/**
 * Clear the stored APP_PASSWORD (e.g. on logout or password change).
 */
export function clearAppPassword() {
  localStorage.removeItem(STORAGE_KEY);
}

/**
 * Read the currently stored APP_PASSWORD, if any.
 */
export function getStoredAppPassword() {
  return localStorage.getItem(STORAGE_KEY);
}

/**
 * Whether a 401 response was received and the stored password is known to be wrong/missing.
 */
export function isAuthRequired() {
  return localStorage.getItem(AUTH_REQUIRED_KEY) === 'true';
}

/**
 * Clear the auth-required flag (e.g. after the user opens Settings to fix it).
 */
export function clearAuthRequired() {
  localStorage.removeItem(AUTH_REQUIRED_KEY);
}

// Unwrap the standard envelope: { data, message, error }.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(error),
);

export function unwrap(response) {
  return response?.data?.data ?? null;
}

export function unwrapMessage(response) {
  return response?.data?.message ?? '';
}

/** Absolute URL of a path relative to the API base (used by SSE). */
export function apiUrl(path) {
  const normalized = path.startsWith('/') ? path : `/${path}`;
  if (/^https?:\/\//i.test(baseURL)) {
    return `${baseURL.replace(/\/$/, '')}${normalized}`;
  }
  return `${baseURL.replace(/\/$/, '')}${normalized}`;
}
