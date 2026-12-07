import { useState } from 'react';
import { Card, CardBody, CardHeader } from '../components/ui';
import type { DailyDecisions } from '../lib/adminApi';

const W = 640;
const H = 240;
const PAD = { top: 12, right: 8, bottom: 28, left: 32 };
const SERIES = [
  { key: 'approved', label: 'Approved', fill: 'fill-success', swatch: 'bg-success' },
  { key: 'manual_review', label: 'Manual review', fill: 'fill-warning', swatch: 'bg-warning' },
  { key: 'rejected', label: 'Rejected', fill: 'fill-danger', swatch: 'bg-danger' },
] as const;

// Round up to a multiple of 4 so the four gridline intervals are whole numbers.
const niceMax = (n: number): number => Math.max(4, Math.ceil(n / 4) * 4);

const dayLabel = (iso: string): string =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('en', { weekday: 'short', day: 'numeric' });

export function DecisionsChart({ days }: { days: DailyDecisions[] | undefined }) {
  const [hover, setHover] = useState<number | null>(null);
  const data = days ?? [];
  const totals = data.map((d) => d.approved + d.manual_review + d.rejected);
  const max = niceMax(Math.max(0, ...totals));
  const innerW = W - PAD.left - PAD.right;
  const innerH = H - PAD.top - PAD.bottom;
  const slot = data.length ? innerW / data.length : innerW;
  const barW = Math.min(44, slot * 0.6);
  const y = (v: number) => PAD.top + innerH - (v / max) * innerH;
  const ticks = [0, 1, 2, 3, 4].map((i) => (max / 4) * i);
  const summary = `Stacked bar chart of decisions per day over the last 7 days. ${data
    .map((d) => `${d.date}: ${d.approved} approved, ${d.manual_review} manual review, ${d.rejected} rejected`)
    .join('; ')}.`;
  const hd = hover !== null ? data[hover] : null;

  return (
    <Card>
      <CardHeader
        title="Decisions, last 7 days"
        description="Finalized sessions per day (UTC), by outcome"
        action={
          <ul className="flex flex-wrap justify-end gap-x-3 gap-y-1 text-[11px] text-ink-muted">
            {SERIES.map((s) => (
              <li key={s.key} className="flex items-center gap-1.5">
                <span aria-hidden className={`size-2 rounded-sm ${s.swatch}`} />
                {s.label}
              </li>
            ))}
          </ul>
        }
      />
      <CardBody>
        {data.length === 0 ? (
          <div className="shimmer h-60 rounded-lg opacity-30" />
        ) : (
          <div className="relative" onMouseLeave={() => setHover(null)}>
            <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary} className="h-auto w-full">
              {ticks.map((t) => (
                <g key={t}>
                  <line x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} className="stroke-line" strokeWidth={1} />
                  <text x={PAD.left - 6} y={y(t) + 3} textAnchor="end" className="tabular fill-ink-faint font-mono" fontSize={10}>
                    {t}
                  </text>
                </g>
              ))}
              {data.map((d, i) => {
                const x = PAD.left + slot * i + (slot - barW) / 2;
                let acc = 0;
                return (
                  <g key={d.date} onMouseEnter={() => setHover(i)}>
                    <rect x={PAD.left + slot * i} y={PAD.top} width={slot} height={innerH} fill="transparent" />
                    {hover === i && <rect x={PAD.left + slot * i} y={PAD.top} width={slot} height={innerH} className="fill-surface-2" opacity={0.6} />}
                    {SERIES.map((s) => {
                      const v = d[s.key];
                      if (!v) return null;
                      const top = y(acc + v);
                      const h = y(acc) - top;
                      acc += v;
                      return <rect key={s.key} x={x} y={top} width={barW} height={h} rx={2} className={s.fill} stroke="var(--color-surface)" strokeWidth={1} />;
                    })}
                    <text x={x + barW / 2} y={H - 8} textAnchor="middle" className="fill-ink-muted" fontSize={10}>
                      {dayLabel(d.date)}
                    </text>
                  </g>
                );
              })}
            </svg>
            {hd && hover !== null && (
              <div
                className="pointer-events-none absolute top-2 z-10 -translate-x-1/2 rounded-md border border-line bg-surface-2 px-2.5 py-1.5 text-xs shadow-lg"
                style={{ left: `${((PAD.left + slot * (hover + 0.5)) / W) * 100}%` }}
              >
                <p className="mb-1 font-medium text-ink">{dayLabel(hd.date)}</p>
                {SERIES.map((s) => (
                  <p key={s.key} className="flex items-center justify-between gap-4 text-ink-muted">
                    <span className="flex items-center gap-1.5">
                      <span aria-hidden className={`size-2 rounded-sm ${s.swatch}`} />
                      {s.label}
                    </span>
                    <span className="tabular font-mono text-ink">{hd[s.key]}</span>
                  </p>
                ))}
              </div>
            )}
          </div>
        )}
        <table className="sr-only">
          <caption>Decisions per day, last 7 days</caption>
          <thead>
            <tr><th>Date</th><th>Approved</th><th>Manual review</th><th>Rejected</th></tr>
          </thead>
          <tbody>
            {data.map((d) => (
              <tr key={d.date}><td>{d.date}</td><td>{d.approved}</td><td>{d.manual_review}</td><td>{d.rejected}</td></tr>
            ))}
          </tbody>
        </table>
      </CardBody>
    </Card>
  );
}
