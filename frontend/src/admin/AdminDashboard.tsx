import { useCallback, useState } from 'react';
import { LogOut, RefreshCw } from 'lucide-react';
import { Alert, Button, SectionTitle, StatTile } from '../components/ui';
import {
  AdminAuthError,
  clearAdminKey,
  getAdminKey,
  sessionsPath,
  setAdminKey,
} from '../lib/adminApi';
import type { AdminSessionList, AdminStats, StatusFilter } from '../lib/adminApi';
import { DecisionsChart } from './DecisionsChart';
import { KeyGate } from './KeyGate';
import { SessionDrawer } from './SessionDrawer';
import { SessionsTable } from './SessionsTable';
import { SignalQuality } from './SignalQuality';
import { pct } from './format';
import { useAdminQuery } from './useAdminQuery';

export function AdminDashboard() {
  const [nonce, setNonce] = useState(0);
  const [filter, setFilter] = useState<StatusFilter>('all');
  const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);
  const [hadKey, setHadKey] = useState(() => getAdminKey() !== '');
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  const stats = useAdminQuery<AdminStats>('/api/v1/sessions/stats', nonce);
  const list = useAdminQuery<AdminSessionList>(sessionsPath(filter, offset), nonce);
  const closeDrawer = useCallback(() => setSelected(null), []);

  const needsKey = stats.error instanceof AdminAuthError || list.error instanceof AdminAuthError;
  const [seenStats, setSeenStats] = useState<AdminStats | undefined>(undefined);
  if (stats.data && stats.data !== seenStats) {
    setSeenStats(stats.data);
    setUpdatedAt(new Date());
  }

  if (needsKey) {
    return (
      <KeyGate
        rejected={hadKey}
        onSubmit={(k) => {
          setAdminKey(k);
          setHadKey(true);
          setNonce((n) => n + 1);
        }}
      />
    );
  }

  const s = stats.data;
  const finalized = s ? s.by_status.approved + s.by_status.manual_review + s.by_status.rejected : 0;
  const hint = (n: number) => (s ? `${pct(n, finalized)} of finalized` : undefined);
  const hasKey = getAdminKey() !== '';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <SectionTitle as="h1" eyebrow="Operations" title="Verification dashboard" />
        <div className="flex items-center gap-3">
          <span className="tabular text-xs text-ink-faint" aria-live="polite">
            {updatedAt ? `Updated ${updatedAt.toLocaleTimeString()}` : ''}
          </span>
          <Button size="sm" variant="secondary" icon={<RefreshCw aria-hidden className="size-3.5" />} loading={stats.loading && !!s} onClick={() => setNonce((n) => n + 1)}>
            Refresh
          </Button>
          {hasKey && (
            <Button
              size="sm"
              variant="ghost"
              icon={<LogOut aria-hidden className="size-3.5" />}
              onClick={() => {
                clearAdminKey();
                setHadKey(false);
                setNonce((n) => n + 1);
              }}
            >
              Sign out
            </Button>
          )}
        </div>
      </div>

      {stats.error && (
        <Alert tone="danger" title="Could not load statistics" action={<Button size="sm" variant="secondary" onClick={() => setNonce((n) => n + 1)}>Retry</Button>}>
          {stats.error.message}
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <StatTile label="Total sessions" value={s?.total ?? '-'} />
        <StatTile label="Approved" tone="success" value={s?.by_status.approved ?? '-'} hint={s ? hint(s.by_status.approved) : undefined} />
        <StatTile label="Manual review" tone="warning" value={s?.by_status.manual_review ?? '-'} hint={s ? hint(s.by_status.manual_review) : undefined} />
        <StatTile label="Rejected" tone="danger" value={s?.by_status.rejected ?? '-'} hint={s ? hint(s.by_status.rejected) : undefined} />
        <StatTile label="Avg trust score" tone="accent" value={s?.average_final_score != null ? s.average_final_score.toFixed(1) : '-'} hint="out of 100" />
        <StatTile label="In progress" value={s?.by_status.in_progress ?? '-'} />
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <DecisionsChart days={s?.decisions_last_7_days} />
        <SignalQuality scores={s?.average_component_scores} />
      </div>

      <SessionsTable
        list={list.data}
        loading={list.loading}
        error={list.error}
        filter={filter}
        offset={offset}
        onFilter={(f) => {
          setFilter(f);
          setOffset(0);
        }}
        onOffset={setOffset}
        onRetry={() => setNonce((n) => n + 1)}
        onSelect={setSelected}
      />
      <SessionDrawer sessionId={selected} onClose={closeDrawer} />
    </div>
  );
}
