/**
 * Axios instance configured with the backend API base URL.
 *
 * The base URL defaults to SAME-ORIGIN (empty string): production
 * builds serve the app through nginx, which proxies /api/ to the
 * backend — so the bundle must call relative /api paths, and no
 * absolute host may be baked in at build time (see .dockerignore).
 * Development overrides the default two ways: the compose dev server
 * passes VITE_API_URL=http://localhost:8642 as an environment
 * variable, and a local `frontend/.env` carries the same value for
 * bare `vite` runs. The JWT token is automatically attached to every
 * request via an interceptor, and 401 responses trigger logout.
 */

import axios, { type AxiosInstance } from 'axios';
import { ACCESS_TOKEN_KEY, USER_KEY } from '../utils/storage';
import i18n from '../i18n';

const API_URL = import.meta.env.VITE_API_URL ?? '';
const API_PREFIX = import.meta.env.VITE_API_PREFIX ?? '/api';

export const api: AxiosInstance = axios.create({
  baseURL: `${API_URL}${API_PREFIX}`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ── Request interceptor: attach JWT token ────
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(ACCESS_TOKEN_KEY);
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Send the UI language so backend error messages come back
    // localized (the backend carries bilingual error texts)
    config.headers['Accept-Language'] = i18n.language;
    return config;
  },
  (error) => Promise.reject(error),
);

// ── Response interceptor: handle 401 ────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid — clear it and redirect to login
      localStorage.removeItem(ACCESS_TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
      // Only redirect if we're not already on the login/register page
      if (
        !window.location.pathname.startsWith('/login') &&
        !window.location.pathname.startsWith('/register')
      ) {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  },
);
