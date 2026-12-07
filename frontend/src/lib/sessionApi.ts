import { apiFetch } from './api';
import type { SessionDetail } from '../types';

export type VectorKey = 'document' | 'face' | 'liveness' | 'voice' | 'call';

export interface VectorBreakdown {
  raw: number | null;
  score: number | null;
  weight: number;
  effective_weight: number;
  contribution: number;
}

export interface ScoreBreakdown {
  document: VectorBreakdown;
  face: VectorBreakdown;
  liveness: VectorBreakdown;
  voice: VectorBreakdown;
  call: VectorBreakdown;
  thresholds: Record<string, number>;
  bands: { approved: number; manual_review: number };
}

export const finalizeSession = (sessionId: string): Promise<SessionDetail> =>
  apiFetch<SessionDetail>(`/api/v1/sessions/${encodeURIComponent(sessionId)}/finalize`, { method: 'POST' });

export const getBreakdown = (s: SessionDetail): ScoreBreakdown | null =>
  (s.score_breakdown as unknown as ScoreBreakdown | null) ?? null;
