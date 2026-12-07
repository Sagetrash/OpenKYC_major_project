import React from 'react';
import { ShieldAlert, ShieldCheck, ShieldX } from 'lucide-react';
import { Card } from '../ui';
import type { Tone } from '../ui';
import { ConfidenceDial } from '../ConfidenceDial';
import type { Decision, SessionDetail } from '../../types';

const COPY: Record<Decision, { title: string; sub: string; Icon: typeof ShieldCheck; tone: Tone; circle: string; icon: string }> = {
  approved: {
    title: 'Identity verified', sub: 'All required checks passed and the combined trust score is above the approval threshold.',
    Icon: ShieldCheck, tone: 'success', circle: 'bg-success-soft ring-success/30', icon: 'text-success',
  },
  manual_review: {
    title: 'Sent for manual review', sub: 'The result is inconclusive, so a reviewer needs to confirm this verification.',
    Icon: ShieldAlert, tone: 'warning', circle: 'bg-warning-soft ring-warning/30', icon: 'text-warning',
  },
  rejected: {
    title: 'Verification rejected', sub: 'We could not confirm this identity from the evidence provided.',
    Icon: ShieldX, tone: 'danger', circle: 'bg-danger-soft ring-danger/30', icon: 'text-danger',
  },
};

export const DecisionHero: React.FC<{ session: SessionDetail; decision: Decision; score: number }> = ({ session, decision, score }) => {
  const c = COPY[decision];
  const finalized = session.finalized_at ? new Date(session.finalized_at).toLocaleString() : null;
  return (
    <Card className="p-6 sm:p-8">
      <div className="flex flex-col-reverse items-start gap-6 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex min-w-0 items-start gap-5">
          <div className={`flex size-16 shrink-0 items-center justify-center rounded-full ring-1 ${c.circle}`}>
            <c.Icon aria-hidden className={`size-8 ${c.icon}`} />
          </div>
          <div className="min-w-0">
            <h2 className="text-2xl font-semibold tracking-tight text-ink">{c.title}</h2>
            <p className="mt-1 max-w-md text-sm leading-relaxed text-ink-muted">{c.sub}</p>
            <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-faint">
              <span>Session <span className="font-mono text-ink-muted">{session.id.slice(0, 8)}</span></span>
              {finalized && <span>Finalized <span className="tabular text-ink-muted">{finalized}</span></span>}
            </p>
          </div>
        </div>
        <div className="flex shrink-0 flex-col items-center gap-2">
          <ConfidenceDial score={score} size={112} />
          <span className="text-xs font-medium text-ink-muted">Trust score</span>
        </div>
      </div>
    </Card>
  );
};
