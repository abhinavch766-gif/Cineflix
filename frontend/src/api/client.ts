import axios, { AxiosError } from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    "Content-Type": "application/json",
  },
});

const TOKEN_STORAGE_KEY = "cineflix_tokens";

export interface StoredTokens {
  access: string;
  refresh: string;
}

export function getStoredTokens(): StoredTokens | null {
  try {
    const raw = localStorage.getItem(TOKEN_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setStoredTokens(tokens: StoredTokens | null) {
  if (tokens) {
    localStorage.setItem(TOKEN_STORAGE_KEY, JSON.stringify(tokens));
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

api.interceptors.request.use((config) => {
  const tokens = getStoredTokens();
  if (tokens?.access) {
    config.headers.Authorization = `Bearer ${tokens.access}`;
  }
  return config;
});

let refreshingPromise: Promise<string | null> | null = null;

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as typeof error.config & { _retry?: boolean };
    if (error.response?.status === 401 && original && !original._retry) {
      const tokens = getStoredTokens();
      if (!tokens?.refresh) {
        return Promise.reject(error);
      }
      original._retry = true;
      try {
        if (!refreshingPromise) {
          refreshingPromise = axios
            .post(`${API_BASE}/auth/refresh/`, { refresh: tokens.refresh })
            .then((res) => {
              const nextTokens: StoredTokens = {
                access: res.data.access,
                refresh: res.data.refresh || tokens.refresh,
              };
              setStoredTokens(nextTokens);
              return nextTokens.access;
            })
            .catch(() => {
              setStoredTokens(null);
              return null;
            })
            .finally(() => {
              refreshingPromise = null;
            });
        }
        const newAccess = await refreshingPromise;
        if (newAccess) {
          original.headers.Authorization = `Bearer ${newAccess}`;
          return api(original);
        }
      } catch {
        setStoredTokens(null);
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(err: unknown, fallback = "Something went wrong."): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as { message?: string; detail?: string } | undefined;
    return data?.message || data?.detail || err.message || fallback;
  }
  return err instanceof Error ? err.message : fallback;
}
