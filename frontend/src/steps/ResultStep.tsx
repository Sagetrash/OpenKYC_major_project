import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2, ChevronDown, Download, RotateCcw } from 'lucide-react';
import { AuditTimeline } from '../components/AuditTimeline';
import { DecisionHero } from '../components/result/DecisionHero';
import { ScoreBreakdownCard } from '../components/result/ScoreBreakdownCard';
import { Alert, Button, Card, CardBody, CardHeader, SectionTitle, Spinner } from '../components/ui';
import { finalizeSession, getBreakdown } from '../lib/sessionApi';
import type { Decision, SessionDetail } from '../types';

interface ResultStepProps {
  sessionId: string | null;
  onReset: () => void;
}

const isPositive = (r: string) => /matches|passed|within|read with|scored/i.test(r) && !/not|does not|low/i.test(r);

const Header = () => <SectionTitle eyebrow="Step 5 of 5" title="Verification result" />;

export const ResultStep: React.FC<ResultStepProps> = ({ sessionId, onReset }) => {
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showAudit, setShowAudit] = useState(false);
  const startedFor = useRef<string | null>(null);

  const run = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      setSession(await finalizeSession(id));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to finalize verification');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!sessionId || startedFor.current === sessionId) return;
    startedFor.current = sessionId;
    void run(sessionId);
  }, [sessionId, run]);

  const download = () => {
    if (!session) return;
    const blob = new Blob([JSON.stringify(session, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `openkyc-report-${session.id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!sessionId) {
    return (
      <div className="w-full animate-fade-up space-y-6">
        <Header />
        <Alert tone="warning" title="No verification session found" action={<Button size="sm" onClick={onReset}>Start new verification</Button>}>
          Please start a new verification.
        </Alert>
      </div>
    );
  }

  if (error) {
    return (
      <div className="w-full animate-fade-up space-y-6">
        <Header />
        <Alert
          tone="danger"
          title="Could not complete verification"
          action={
            <div className="flex gap-2">
              <Button size="sm" onClick={() => void run(sessionId)}>Retry</Button>
              <Button size="sm" variant="secondary" onClick={onReset}>Start over</Button>
            </div>
          }
        >
          {error}
        </Alert>
      </div>
    );
  }

  if (loading || !session) {
    return (
      <div className="w-full animate-fade-up space-y-6">
        <Header />
        <Card className="p-6" aria-busy="true">
          <div className="flex items-center gap-3">
            <Spinner className="size-5 text-accent" label="Running decision engine" />
            <div>
              <p className="text-sm font-medium text-ink">Running decision engine…</p>
              <p className="text-xs text-ink-muted">Combining document, face, voice and call signals</p>
            </div>
          </div>
          <div className="mt-6 space-y-3">
            <div className="shimmer h-3 w-full rounded bg-surface-2" />
            <div className="shimmer h-3 w-5/6 rounded bg-surface-2" />
            <div className="shimmer h-3 w-2/3 rounded bg-surface-2" />
          </div>
        </Card>
      </div>
    );
  }

  const decision: Decision = session.decision ?? 'rejected';
  const bd = getBreakdown(session);
  const score = session.final_score ?? 0;
  const reasons = session.decision_reasons ?? [];

  return (
    <div className="w-full animate-fade-up space-y-6">
      <Header />
      <DecisionHero session={session} decision={decision} score={score} />

      {bd && <ScoreBreakdownCard breakdown={bd} finalScore={score} />}

      {reasons.length > 0 && (
        <Card>
          <CardHeader title="Why this decision" />
          <CardBody>
            <ul className="space-y-2.5">
              {reasons.map((r) => (
                <li key={r} className="flex items-start gap-2.5 text-sm text-ink-muted">
                  {isPositive(r)
                    ? <CheckCircle2 aria-hidden className="mt-0.5 size-4 shrink-0 text-success" />
                    : <AlertTriangle aria-hidden className="mt-0.5 size-4 shrink-0 text-warning" />}
                  {r}
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      )}

      <Card>
        <button
          type="button"
          onClick={() => setShowAudit((v) => !v)}
          className="flex w-full cursor-pointer items-center justify-between px-5 py-4 text-left"
          aria-expanded={showAudit}
          aria-controls="audit-trail"
        >
          <span className="text-sm font-semibold text-ink">
            Audit trail <span className="tabular ml-1 font-normal text-ink-faint">{session.events.length} events</span>
          </span>
          <ChevronDown aria-hidden className={`size-4 text-ink-muted transition-transform ${showAudit ? 'rotate-180' : ''}`} />
        </button>
        {showAudit && (
          <div id="audit-trail" className="border-t border-line px-5 py-5">
            <AuditTimeline events={session.events} />
          </div>
        )}
      </Card>

      <Alert tone="info">
        Identity details and the voiceprint were erased from the server after this decision. Only scores and the audit trail are retained.
      </Alert>

      <div className="flex flex-wrap justify-end gap-3">
        <Button variant="secondary" onClick={download} icon={<Download aria-hidden className="size-4" />}>
          Download report (JSON)
        </Button>
        <Button onClick={onReset} icon={<RotateCcw aria-hidden className="size-4" />}>
          Start new verification
        </Button>
      </div>
    </div>
  );
};
