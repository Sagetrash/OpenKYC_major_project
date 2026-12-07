import { useEffect, useRef } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { X } from 'lucide-react';
import { AuditTimeline } from '../components/AuditTimeline';
import { ScoreBreakdownCard } from '../components/result/ScoreBreakdownCard';
import { Alert, Badge, Card, CardBody, CardHeader, Spinner } from '../components/ui';
import { getBreakdown } from '../lib/sessionApi';
import type { SessionDetail } from '../types';
import { useAdminQuery } from './useAdminQuery';
import { DECISION_LABEL, DECISION_TONE, absoluteTime, fixed, titleCase } from './format';

function Body({ id }: { id: string }) {
  const { data, error, loading } = useAdminQuery<SessionDetail>(`/api/v1/sessions/${encodeURIComponent(id)}`, 0);
  if (loading) {
    return <div className="flex justify-center py-16"><Spinner className="size-5" /></div>;
  }
  if (error || !data) {
    return <Alert tone="danger" title="Could not load session">{error?.message ?? 'Unknown error'}</Alert>;
  }
  const breakdown = getBreakdown(data);
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3">
        <Badge tone={DECISION_TONE[data.status]} dot>{DECISION_LABEL[data.status]}</Badge>
        <span className="tabular font-mono text-sm text-ink">
          {data.final_score !== null ? `${data.final_score.toFixed(1)} / 100` : 'Not scored'}
        </span>
        <span className="text-xs text-ink-faint">{absoluteTime(data.created_at)}</span>
      </div>
      <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line text-xs">
        {[
          ['Document', data.document_type ? `${titleCase(data.document_type)}${data.issuing_country ? ` · ${data.issuing_country}` : ''}` : '-'],
          ['OCR confidence', fixed(data.document_confidence)],
          ['Face similarity', fixed(data.face_similarity)],
          ['Voice similarity', fixed(data.voice_similarity)],
          ['Call score', fixed(data.call_score, 0)],
          ['Liveness', data.liveness_passed === null ? 'Not run' : data.liveness_passed ? 'Passed' : 'Failed'],
        ].map(([k, v]) => (
          <div key={k} className="bg-surface px-3 py-2">
            <dt className="text-ink-faint">{k}</dt>
            <dd className="tabular mt-0.5 font-mono text-ink">{v}</dd>
          </div>
        ))}
      </dl>
      {breakdown && data.final_score !== null && <ScoreBreakdownCard breakdown={breakdown} finalScore={data.final_score} />}
      {data.decision_reasons && data.decision_reasons.length > 0 && (
        <Card>
          <CardHeader title="Reasons" />
          <CardBody>
            <ul className="list-disc space-y-1.5 pl-4 text-sm text-ink-muted marker:text-ink-faint">
              {data.decision_reasons.map((r) => <li key={r}>{r}</li>)}
            </ul>
          </CardBody>
        </Card>
      )}
      <Card>
        <CardHeader title="Audit trail" description={`${data.events.length} events`} />
        <CardBody>
          {data.events.length ? <AuditTimeline events={data.events} /> : <p className="text-sm text-ink-faint">No events recorded.</p>}
        </CardBody>
      </Card>
    </div>
  );
}

export function SessionDrawer({ sessionId, onClose }: { sessionId: string | null; onClose: () => void }) {
  const reduce = useReducedMotion();
  const closeRef = useRef<HTMLButtonElement>(null);
  const open = sessionId !== null;

  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      prev?.focus?.();
    };
  }, [open, onClose]);

  const dur = reduce ? 0 : 0.2;
  return (
    <AnimatePresence>
      {sessionId && (
        <div className="fixed inset-0 z-50">
          <motion.div
            className="absolute inset-0 bg-black/50"
            onClick={onClose}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: dur }}
          />
          <motion.aside
            role="dialog"
            aria-modal="true"
            aria-label="Session detail"
            className="absolute inset-y-0 right-0 flex w-full max-w-xl flex-col border-l border-line bg-surface shadow-2xl"
            initial={{ x: reduce ? 0 : '100%', opacity: reduce ? 0 : 1 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: reduce ? 0 : '100%', opacity: reduce ? 0 : 1 }}
            transition={{ duration: dur + 0.05, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
              <div className="min-w-0">
                <h2 className="text-sm font-semibold">Session detail</h2>
                <p className="truncate font-mono text-[11px] text-ink-faint">{sessionId}</p>
              </div>
              <button
                ref={closeRef}
                type="button"
                onClick={onClose}
                aria-label="Close session detail"
                className="inline-flex size-8 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface-2 hover:text-ink"
              >
                <X aria-hidden className="size-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-5">
              <Body key={sessionId} id={sessionId} />
            </div>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>
  );
}
