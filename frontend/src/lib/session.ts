import { useEffect, useState } from 'react';
import { apiFetch } from './api';
import type { SessionDetail } from '../types';

export interface SessionDetailState {
  detail: SessionDetail | null;
  loading: boolean;
  error: string | null;
}

/** Fetches GET /api/v1/sessions/{id}; refetches whenever `refreshKey` changes. Fails quietly. */
export function useSessionDetail(sessionId: string | null, refreshKey: number): SessionDetailState {
  const [state, setState] = useState<{ id: string | null; detail: SessionDetail | null; error: string | null }>({
    id: null,
    detail: null,
    error: null,
  });

  useEffect(() => {
    if (!sessionId) return;
    let cancelled = false;
    apiFetch<SessionDetail>(`/api/v1/sessions/${sessionId}`)
      .then((detail) => {
        if (!cancelled) setState({ id: sessionId, detail, error: null });
      })
      .catch((err: unknown) => {
        if (!cancelled)
          setState((prev) => ({
            id: sessionId,
            detail: prev.id === sessionId ? prev.detail : null,
            error: err instanceof Error ? err.message : 'Failed to load session',
          }));
      });
    return () => {
      cancelled = true;
    };
  }, [sessionId, refreshKey]);

  const current = state.id === sessionId ? state : { detail: null, error: null };
  return {
    detail: sessionId ? current.detail : null,
    error: sessionId ? current.error : null,
    loading: !!sessionId && state.id !== sessionId,
  };
}
