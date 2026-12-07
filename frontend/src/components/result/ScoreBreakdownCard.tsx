import React from 'react';
import { Card, CardBody, CardHeader } from '../ui';
import { ScoreCard } from '../ScoreCard';
import type { ScoreBreakdown, VectorBreakdown } from '../../lib/sessionApi';
import { fillClass, scoreTone } from './tone';

const ROWS: { key: 'document' | 'face' | 'liveness' | 'voice' | 'call'; label: string }[] = [
  { key: 'document', label: 'Document' },
  { key: 'face', label: 'Face match' },
  { key: 'liveness', label: 'Liveness' },
  { key: 'voice', label: 'Voice' },
  { key: 'call', label: 'AI call' },
];

export const ScoreBreakdownCard: React.FC<{ breakdown: ScoreBreakdown; finalScore: number }> = ({ breakdown, finalScore }) => {
  const approve = breakdown.bands?.approved ?? 75;
  const review = breakdown.bands?.manual_review ?? 50;
  return (
    <Card>
      <CardHeader title="Score breakdown" description="Each signal is normalised to 0-100, then weighted" />
      <CardBody>
        <div className="hidden grid-cols-[8rem_5rem_1fr_3.5rem_4rem] gap-x-4 pb-1 text-[11px] font-medium uppercase tracking-wider text-ink-faint sm:grid">
          <span>Signal</span>
          <span className="text-right">Raw</span>
          <span>Score</span>
          <span>Weight</span>
          <span className="text-right">Points</span>
        </div>
        <ul className="divide-y divide-line">
          {ROWS.map(({ key, label }) => (
            <ScoreCard key={key} label={label} data={breakdown[key]} approve={approve} review={review} />
          ))}
        </ul>

        <div className="mt-4 border-t border-line pt-4">
          <div className="mb-2 flex items-baseline justify-between text-xs">
            <span className="text-ink-muted">Contribution to final score</span>
            <span className="tabular font-mono text-ink">{finalScore.toFixed(1)} / 100</span>
          </div>
          <div className="relative pb-5">
            <div className="flex h-2 overflow-hidden rounded-full bg-surface-2">
              {ROWS.map(({ key, label }) => {
                const v: VectorBreakdown = breakdown[key];
                if (v.score === null || v.contribution <= 0) return null;
                return (
                  <div
                    key={key}
                    title={`${label}: ${v.contribution.toFixed(1)} pts`}
                    className={`h-full border-r border-surface ${fillClass[scoreTone(v.score, approve, review)]}`}
                    style={{ width: `${Math.min(100, v.contribution)}%` }}
                  />
                );
              })}
            </div>
            {[{ at: review, text: 'Review' }, { at: approve, text: 'Approve' }].map((m) => (
              <div key={m.text} className="absolute top-0" style={{ left: `${m.at}%` }}>
                <div className="-mt-0.5 h-3 w-px bg-ink-muted" />
                <span className="tabular absolute left-0 top-3.5 -translate-x-1/2 whitespace-nowrap text-[10px] text-ink-faint">
                  {m.text} {m.at}
                </span>
              </div>
            ))}
          </div>
        </div>
      </CardBody>
    </Card>
  );
};
