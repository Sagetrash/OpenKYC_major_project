import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Alert, Badge, Button, Card, CardHeader, cn } from '../components/ui';
import { PAGE_SIZE } from '../lib/adminApi';
import type { AdminSessionList, AdminSessionRow, StatusFilter } from '../lib/adminApi';
import { DECISION_LABEL, DECISION_TONE, absoluteTime, fixed, relativeTime, titleCase } from './format';

const FILTERS: { id: StatusFilter; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'approved', label: 'Approved' },
  { id: 'manual_review', label: 'Manual review' },
  { id: 'rejected', label: 'Rejected' },
  { id: 'in_progress', label: 'In progress' },
];

const HEADERS = ['Created', 'Session', 'Document', 'Face', 'Voice', 'Call', 'Trust score', 'Decision'];

interface Props {
  list: AdminSessionList | undefined;
  loading: boolean;
  error: Error | undefined;
  filter: StatusFilter;
  offset: number;
  onFilter: (f: StatusFilter) => void;
  onOffset: (o: number) => void;
  onRetry: () => void;
  onSelect: (id: string) => void;
}

const Cell = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <td className={cn('px-4 py-3 align-middle', className)}>{children}</td>
);

function Row({ r, onSelect }: { r: AdminSessionRow; onSelect: (id: string) => void }) {
  const doc = r.document_type ? `${titleCase(r.document_type)}${r.issuing_country ? ` · ${r.issuing_country}` : ''}` : '-';
  return (
    <tr
      tabIndex={0}
      onClick={() => onSelect(r.id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect(r.id);
        }
      }}
      className="cursor-pointer border-t border-line transition-colors hover:bg-surface-2/60 focus-visible:bg-surface-2/60"
      aria-label={`Open session ${r.id.slice(0, 8)}`}
    >
      <Cell className="whitespace-nowrap text-ink-muted">
        <time dateTime={r.created_at} title={absoluteTime(r.created_at)}>{relativeTime(r.created_at)}</time>
      </Cell>
      <Cell className="font-mono text-xs text-ink">{r.id.slice(0, 8)}</Cell>
      <Cell className="whitespace-nowrap text-ink-muted">{doc}</Cell>
      <Cell className="tabular font-mono text-xs text-ink-muted">{fixed(r.face_similarity)}</Cell>
      <Cell className="tabular font-mono text-xs text-ink-muted">{fixed(r.voice_similarity)}</Cell>
      <Cell className="tabular font-mono text-xs text-ink-muted">{fixed(r.call_score, 0)}</Cell>
      <Cell className="tabular font-mono text-xs text-ink">{fixed(r.final_score, 1)}</Cell>
      <Cell>
        <Badge tone={DECISION_TONE[r.status]} dot>{DECISION_LABEL[r.status]}</Badge>
      </Cell>
    </tr>
  );
}

export function SessionsTable({ list, loading, error, filter, offset, onFilter, onOffset, onRetry, onSelect }: Props) {
  const total = list?.total ?? 0;
  const from = total === 0 ? 0 : offset + 1;
  const to = Math.min(offset + PAGE_SIZE, total);

  return (
    <Card>
      <CardHeader
        title="Recent sessions"
        description="Newest first. Select a row for the full decision record."
        action={
          <div role="group" aria-label="Filter by status" className="flex flex-wrap justify-end gap-1">
            {FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                aria-pressed={filter === f.id}
                onClick={() => onFilter(f.id)}
                className={cn(
                  'cursor-pointer rounded-md border px-2.5 py-1 text-xs font-medium transition-colors',
                  filter === f.id ? 'border-accent/40 bg-accent-soft text-indigo-300' : 'border-line text-ink-muted hover:text-ink',
                )}
              >
                {f.label}
              </button>
            ))}
          </div>
        }
      />
      {error ? (
        <div className="p-5">
          <Alert tone="danger" title="Could not load sessions" action={<Button size="sm" variant="secondary" onClick={onRetry}>Retry</Button>}>
            {error.message}
          </Alert>
        </div>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead>
                <tr className="text-[11px] font-medium uppercase tracking-wider text-ink-faint">
                  {HEADERS.map((h) => (
                    <th key={h} scope="col" className="px-4 py-2.5 font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {loading
                  ? Array.from({ length: 6 }, (_, i) => (
                      <tr key={i} className="border-t border-line" aria-hidden>
                        {HEADERS.map((h) => (
                          <td key={h} className="px-4 py-3.5"><div className="shimmer h-3.5 w-full max-w-24 rounded opacity-30" /></td>
                        ))}
                      </tr>
                    ))
                  : list?.items.map((r) => <Row key={r.id} r={r} onSelect={onSelect} />)}
              </tbody>
            </table>
            {!loading && list?.items.length === 0 && (
              <p className="border-t border-line px-4 py-12 text-center text-sm text-ink-faint">
                {filter === 'all' ? 'No sessions yet. Completed verifications will appear here.' : 'No sessions match this filter.'}
              </p>
            )}
          </div>
          <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-3">
            <p className="tabular text-xs text-ink-muted" aria-live="polite">
              {loading ? 'Loading…' : `${from}-${to} of ${total}`}
            </p>
            <div className="flex gap-2">
              <Button size="sm" variant="secondary" icon={<ChevronLeft aria-hidden className="size-3.5" />} disabled={offset === 0 || loading} onClick={() => onOffset(Math.max(0, offset - PAGE_SIZE))}>
                Previous
              </Button>
              <Button size="sm" variant="secondary" iconRight={<ChevronRight aria-hidden className="size-3.5" />} disabled={loading || offset + PAGE_SIZE >= total} onClick={() => onOffset(offset + PAGE_SIZE)}>
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </Card>
  );
}
