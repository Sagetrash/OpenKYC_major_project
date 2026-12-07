import React from 'react';
import { Badge } from './ui';
import type { VectorBreakdown } from '../lib/sessionApi';
import { fillClass, scoreTone } from './result/tone';

interface Props {
  label: string;
  data: VectorBreakdown | undefined;
  approve?: number;
  review?: number;
}

/** One row of the score breakdown: raw value, normalized score bar, weight and contribution. */
export const ScoreCard: React.FC<Props> = ({ label, data, approve, review }) => {
  const done = data != null && data.score !== null;
  const score = done ? data.score ?? 0 : 0;
  const tone = scoreTone(score, approve, review);
  return (
    <li className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 py-3 sm:grid-cols-[8rem_5rem_1fr_3.5rem_4rem]">
      <span className="text-sm font-medium text-ink">{label}</span>
      <span className="tabular col-start-2 row-start-1 text-right font-mono text-xs text-ink-muted sm:col-start-auto sm:row-start-auto">
        {done ? (data.raw !== null ? data.raw.toFixed(2) : '-') : <span className="font-sans text-ink-faint">Not completed</span>}
      </span>
      <div
        role="progressbar"
        aria-label={`${label} score`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(score)}
        className="col-span-2 h-1.5 overflow-hidden rounded-full bg-surface-2 sm:col-span-1"
      >
        {done && <div className={`h-full rounded-full transition-[width] duration-700 ease-out ${fillClass[tone]}`} style={{ width: `${Math.min(100, score)}%` }} />}
      </div>
      <span className="hidden sm:block">
        <Badge tone="neutral" className={done ? '' : 'opacity-50'}>
          {done ? `${Math.round(data.effective_weight * 100)}%` : '0%'}
        </Badge>
      </span>
      <span className="tabular hidden text-right font-mono text-sm text-ink sm:block">
        {done ? `+${data.contribution.toFixed(1)}` : <span className="text-ink-faint">-</span>}
      </span>
    </li>
  );
};
