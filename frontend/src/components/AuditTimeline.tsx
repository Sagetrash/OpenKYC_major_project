import React from 'react';
import type { AuditEvent } from '../types';

const pretty = (t: string) => t.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());

const chip = (v: unknown): string => {
  if (typeof v === 'number') return Number.isInteger(v) ? String(v) : v.toFixed(2);
  if (v === null || v === undefined) return '-';
  if (typeof v === 'object') return JSON.stringify(v);
  return String(v);
};

export const AuditTimeline: React.FC<{ events: AuditEvent[] }> = ({ events }) => (
  <ol className="relative ml-1.5 space-y-5 border-l border-line">
    {events.map((e) => (
      <li key={e.id} className="relative pl-5">
        <span aria-hidden className="absolute -left-[4.5px] top-1.5 size-2 rounded-full bg-accent ring-4 ring-surface" />
        <div className="flex items-baseline justify-between gap-3">
          <span className="text-sm font-medium text-ink">{pretty(e.event_type)}</span>
          <time className="tabular shrink-0 font-mono text-xs text-ink-faint">{new Date(e.created_at).toLocaleTimeString()}</time>
        </div>
        {e.detail && Object.keys(e.detail).length > 0 && (
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {Object.entries(e.detail).map(([k, v]) => (
              <span key={k} className="max-w-full truncate rounded-md border border-line bg-surface-2 px-1.5 py-0.5 font-mono text-[11px] text-ink-muted">
                <span className="text-ink-faint">{k}</span> {chip(v)}
              </span>
            ))}
          </div>
        )}
      </li>
    ))}
  </ol>
);
