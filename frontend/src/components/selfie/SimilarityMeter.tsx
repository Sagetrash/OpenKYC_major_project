import React from 'react';
import { Badge } from '../ui';

interface SimilarityMeterProps {
  similarity: number;
  match: boolean | null;
  threshold?: number;
}

export const SimilarityMeter: React.FC<SimilarityMeterProps> = ({ similarity, match, threshold = 0.3 }) => {
  const pct = (v: number) => `${Math.max(0, Math.min(1, v)) * 100}%`;
  const tone = match ? 'success' : 'danger';
  return (
    <div>
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex items-baseline gap-2">
          <span className="tabular font-mono text-2xl font-semibold text-ink">{similarity.toFixed(3)}</span>
          <span className="text-xs text-ink-muted">cosine similarity</span>
        </div>
        <Badge tone={tone} dot>
          {match ? 'Match' : 'No match'}
        </Badge>
      </div>
      <div className="relative pb-6 pt-1">
        <div
          role="meter"
          aria-label="Cosine similarity"
          aria-valuemin={0}
          aria-valuemax={1}
          aria-valuenow={similarity}
          className="h-2 w-full overflow-hidden rounded-full bg-surface-2"
        >
          <div
            className={`h-full rounded-full transition-[width] duration-700 ease-out ${match ? 'bg-success' : 'bg-danger'}`}
            style={{ width: pct(similarity) }}
          />
        </div>
        <div className="absolute top-0 h-4 w-px bg-ink" style={{ left: pct(threshold) }}>
          <span className="absolute left-1/2 top-5 -translate-x-1/2 whitespace-nowrap text-[11px] text-ink-muted">
            Threshold <span className="font-mono">{threshold.toFixed(2)}</span>
          </span>
        </div>
        <span className="absolute bottom-0 left-0 font-mono text-[11px] text-ink-faint">0</span>
        <span className="absolute bottom-0 right-0 font-mono text-[11px] text-ink-faint">1</span>
      </div>
      <p className="text-xs text-ink-faint">Cosine similarity of 128-d SFace embeddings</p>
    </div>
  );
};
