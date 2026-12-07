import { cn } from './cn';
import type { Tone } from './Badge';

export interface ProgressBarProps {
  value: number;
  max?: number;
  tone?: Tone;
  label?: string;
  className?: string;
}

const fills: Record<Tone, string> = {
  neutral: 'bg-ink-muted',
  accent: 'bg-accent',
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
};

export function ProgressBar({ value, max = 100, tone = 'accent', label, className }: ProgressBarProps) {
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={Math.round(value)}
      className={cn('h-1.5 w-full overflow-hidden rounded-full bg-surface-2', className)}
    >
      <div className={cn('h-full rounded-full transition-[width] duration-500 ease-out', fills[tone])} style={{ width: `${pct}%` }} />
    </div>
  );
}
