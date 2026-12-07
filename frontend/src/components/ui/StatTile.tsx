import type { ReactNode } from 'react';
import { cn } from './cn';
import type { Tone } from './Badge';

export interface StatTileProps {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  tone?: Tone;
  className?: string;
}

const valueTone: Record<Tone, string> = {
  neutral: 'text-ink',
  accent: 'text-indigo-300',
  success: 'text-emerald-300',
  warning: 'text-amber-300',
  danger: 'text-rose-300',
};

export function StatTile({ label, value, hint, tone = 'neutral', className }: StatTileProps) {
  return (
    <div className={cn('rounded-lg border border-line bg-surface-2/60 px-4 py-3', className)}>
      <p className="text-[11px] font-medium uppercase tracking-wider text-ink-faint">{label}</p>
      <p className={cn('tabular mt-1 text-2xl font-semibold leading-none', valueTone[tone])}>{value}</p>
      {hint && <p className="mt-1.5 text-xs text-ink-muted">{hint}</p>}
    </div>
  );
}
