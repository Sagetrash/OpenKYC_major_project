import type { HTMLAttributes } from 'react';
import { cn } from './cn';

export type Tone = 'neutral' | 'accent' | 'success' | 'warning' | 'danger';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
  dot?: boolean;
}

const tones: Record<Tone, { box: string; dot: string }> = {
  neutral: { box: 'bg-surface-2 text-ink-muted border-line', dot: 'bg-ink-faint' },
  accent: { box: 'bg-accent-soft text-accent-fg border-accent/30', dot: 'bg-accent' },
  success: { box: 'bg-success-soft text-success-fg border-success/30', dot: 'bg-success' },
  warning: { box: 'bg-warning-soft text-warning-fg border-warning/30', dot: 'bg-warning' },
  danger: { box: 'bg-danger-soft text-danger-fg border-danger/30', dot: 'bg-danger' },
};

export function Badge({ tone = 'neutral', dot, className, children, ...rest }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap',
        tones[tone].box,
        className,
      )}
      {...rest}
    >
      {dot && <span aria-hidden className={cn('size-1.5 rounded-full', tones[tone].dot)} />}
      {children}
    </span>
  );
}
