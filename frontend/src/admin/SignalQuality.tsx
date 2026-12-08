import { Card, CardBody, CardHeader } from '../components/ui';
import type { AdminStats } from '../lib/adminApi';
import { fixed } from './format';

interface Row {
  label: string;
  value: number | null;
  max: number;
  display: string;
  marker?: number;
}

export function SignalQuality({ scores }: { scores: AdminStats['average_component_scores'] | undefined }) {
  const rows: Row[] = [
    { label: 'Face similarity', value: scores?.face_similarity ?? null, max: 1, display: fixed(scores?.face_similarity), marker: 0.3 },
    { label: 'Voice similarity', value: scores?.voice_similarity ?? null, max: 1, display: fixed(scores?.voice_similarity), marker: 0.65 },
    { label: 'AI call score', value: scores?.call_score ?? null, max: 100, display: `${fixed(scores?.call_score, 1)} / 100` },
    { label: 'OCR confidence', value: scores?.document_confidence ?? null, max: 1, display: fixed(scores?.document_confidence) },
  ];
  return (
    <Card>
      <CardHeader title="Average signal quality" description="Mean across finalized sessions. Tick marks show the match threshold." />
      <CardBody>
        <ul className="space-y-5">
          {rows.map((r) => {
            const w = r.value === null ? 0 : Math.max(0, Math.min(100, (r.value / r.max) * 100));
            return (
              <li key={r.label}>
                <div className="mb-1.5 flex items-baseline justify-between text-xs">
                  <span className="text-ink-muted">{r.label}</span>
                  <span className="tabular font-mono text-ink">{r.value === null ? '-' : r.display}</span>
                </div>
                <div
                  role="progressbar"
                  aria-label={r.label}
                  aria-valuemin={0}
                  aria-valuemax={r.max}
                  aria-valuenow={r.value ?? undefined}
                  className="relative h-2 rounded-full bg-surface-2"
                >
                  <div className="h-full rounded-full bg-accent transition-[width] duration-500" style={{ width: `${w}%` }} />
                  {r.marker !== undefined && (
                    <div
                      title={`Threshold ${r.marker.toFixed(2)}`}
                      className="absolute -top-1 h-4 w-0.5 bg-ink-muted"
                      style={{ left: `${(r.marker / r.max) * 100}%` }}
                    />
                  )}
                </div>
                {r.marker !== undefined && (
                  <p className="tabular mt-1 text-[10px] text-ink-faint" style={{ paddingLeft: `calc(${(r.marker / r.max) * 100}% - 1rem)` }}>
                    threshold {r.marker.toFixed(2)}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      </CardBody>
    </Card>
  );
}
