import { Badge } from '../ui';
import { cn } from '../ui/cn';

interface SimilarityMeterProps {
  similarity: number;
  match: boolean;
  threshold?: number;
}

export function SimilarityMeter({ similarity, match, threshold = 0.65 }: SimilarityMeterProps) {
  const pct = Math.max(0, Math.min(1, similarity)) * 100;
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-baseline gap-2">
          <span className="font-mono text-3xl font-semibold text-ink tabular">{similarity.toFixed(3)}</span>
          <span className="text-xs text-ink-muted">raw cosine</span>
        </div>
        <Badge tone={match ? 'success' : 'danger'} dot>
          {match ? 'Match' : 'No match'}
        </Badge>
      </div>

      <div className="pt-6">
        <div className="relative h-2 rounded-full bg-surface-2">
          <div
            className={cn(
              'h-full rounded-full transition-[width] duration-700 ease-out',
              match ? 'bg-success' : 'bg-danger',
            )}
            style={{ width: `${pct}%` }}
          />
          <div
            className="absolute -top-1.5 h-5 w-px bg-ink"
            style={{ left: `${threshold * 100}%` }}
            aria-hidden
          />
          <span
            className="absolute -top-8 -translate-x-1/2 whitespace-nowrap text-[11px] font-medium text-ink-muted"
            style={{ left: `${threshold * 100}%` }}
          >
            Threshold <span className="font-mono tabular">{threshold.toFixed(2)}</span>
          </span>
        </div>
        <div className="mt-1.5 flex justify-between font-mono text-[10px] text-ink-faint tabular">
          <span>0</span>
          <span>1</span>
        </div>
      </div>

      <p className="text-xs text-ink-muted">Cosine similarity of 192-d ECAPA-TDNN speaker embeddings</p>
    </div>
  );
}
