import { apiUrl } from './api';
import type { Decision } from '../types';

const KEY_STORAGE = 'openkyc_admin_key';

export const getAdminKey = (): string => sessionStorage.getItem(KEY_STORAGE) ?? '';
export const setAdminKey = (key: string): void => sessionStorage.setItem(KEY_STORAGE, key);
export const clearAdminKey = (): void => sessionStorage.removeItem(KEY_STORAGE);

/** Thrown on HTTP 401 so the dashboard can ask for the admin key. */
export class AdminAuthError extends Error {
  constructor() {
    super('Admin key required');
    this.name = 'AdminAuthError';
  }
}

export async function adminGet<T>(path: string): Promise<T> {
  const key = getAdminKey();
  const res = await fetch(apiUrl(path), { headers: key ? { 'X-Admin-Key': key } : undefined });
  if (res.status === 401) throw new AdminAuthError();
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as { detail?: unknown } | null;
    throw new Error(typeof body?.detail === 'string' ? body.detail : `Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export type StatusFilter = 'all' | 'approved' | 'manual_review' | 'rejected' | 'in_progress';

export interface DailyDecisions {
  date: string;
  approved: number;
  manual_review: number;
  rejected: number;
}

export interface AdminStats {
  total: number;
  by_status: Record<'in_progress' | Decision, number>;
  average_final_score: number | null;
  decisions_last_7_days: DailyDecisions[];
  average_component_scores: {
    face_similarity: number | null;
    voice_similarity: number | null;
    call_score: number | null;
    document_confidence: number | null;
  };
}

export interface AdminSessionRow {
  id: string;
  created_at: string;
  status: 'in_progress' | Decision;
  decision: Decision | null;
  final_score: number | null;
  document_type: string | null;
  issuing_country: string | null;
  face_match: boolean | null;
  voice_match: boolean | null;
  face_similarity: number | null;
  voice_similarity: number | null;
  call_score: number | null;
}

export interface AdminSessionList {
  items: AdminSessionRow[];
  total: number;
  limit: number;
  offset: number;
}

export const PAGE_SIZE = 20;

export const sessionsPath = (status: StatusFilter, offset: number): string => {
  const q = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
  if (status !== 'all') q.set('status', status);
  return `/api/v1/sessions?${q.toString()}`;
};
