/**
 * API helper. In dev, VITE_API_BASE_URL is empty and Vite proxies /api to :8000.
 * In production set VITE_API_BASE_URL to the deployed backend origin,
 * e.g. https://<user>-openkyc.hf.space
 */
const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');

export const apiUrl = (path: string): string => `${API_BASE}${path}`;

/** fetch wrapper that throws an Error with the backend's `detail` message on non-2xx. */
export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), init);
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = body?.detail;
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export async function createSession(): Promise<string> {
  const data = await apiFetch<{ session_id: string }>('/api/v1/sessions', { method: 'POST' });
  return data.session_id;
}
