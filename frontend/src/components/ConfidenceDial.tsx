import React, { useEffect, useState } from 'react';
import { cn } from './ui';
import type { Tone } from './ui';

interface ConfidenceDialProps {
  score: number;
  size?: number;
  tone?: Tone;
  label?: string;
}

const strokes: Record<Tone, string> = {
  neutral: 'text-ink-muted',
  accent: 'text-accent',
  success: 'text-success',
  warning: 'text-warning',
  danger: 'text-danger',
};

export const ConfidenceDial: React.FC<ConfidenceDialProps> = ({ score, size = 64, tone, label }) => {
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setShown(score));
    return () => cancelAnimationFrame(id);
  }, [score]);

  const clamped = Math.max(0, Math.min(100, shown));
  const strokeWidth = Math.max(3, size * 0.07);
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (clamped / 100) * circumference;
  const resolved: Tone = tone ?? (score >= 75 ? 'success' : score >= 50 ? 'warning' : 'danger');

  return (
    <div className="inline-flex flex-col items-center gap-1.5">
      <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
        <svg className="h-full w-full -rotate-90" viewBox={`0 0 ${size} ${size}`} aria-hidden>
          <circle cx={size / 2} cy={size / 2} r={radius} fill="none" strokeWidth={strokeWidth} className="stroke-line" />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="currentColor"
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className={cn(strokes[resolved], 'transition-[stroke-dashoffset] duration-1000 ease-out')}
          />
        </svg>
        <div
          className="tabular absolute inset-0 flex items-baseline justify-center font-semibold leading-none text-ink"
          style={{ fontSize: size * 0.28, paddingTop: size * 0.36 }}
          role="img"
          aria-label={`${Math.round(score)} percent`}
        >
          {Math.round(score)}
          <span className="ml-px font-medium text-ink-muted" style={{ fontSize: size * 0.16 }}>
            %
          </span>
        </div>
      </div>
      {label && <span className="text-xs text-ink-muted">{label}</span>}
    </div>
  );
};
