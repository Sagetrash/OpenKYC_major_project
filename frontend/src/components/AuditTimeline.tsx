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
  <ol className="relative border-l border-slate-700 ml-2 space-y-4">
    {events.map((e) => (
      <li key={e.id} className="ml-4">
        <span className="absolute -left-[5px] mt-1.5 w-2.5 h-2.5 rounded-full bg-indigo-500" />
        <div className="flex items-baseline gap-3">
          <span className="text-sm font-medium text-white">{pretty(e.event_type)}</span>
          <time className="text-xs text-slate-500">{new Date(e.created_at).toLocaleTimeString()}</time>
        </div>
        {e.detail && Object.keys(e.detail).length > 0 && (
          <div className="flex flex-wrap gap-1.5 mt-1.5">
            {Object.entries(e.detail).map(([k, v]) => (
              <span key={k} className="text-xs px-2 py-0.5 rounded-md bg-slate-900 border border-slate-700 text-slate-300">
                <span className="text-slate-500">{k}:</span> {chip(v)}
              </span>
            ))}
          </div>
        )}
      </li>
    ))}
  </ol>
);
