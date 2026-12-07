import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { Check, Copy, X } from 'lucide-react';
import { apiFetch, apiUrl } from '../../lib/api';
import type { SessionDetail } from '../../types';
import { Badge, Button, cn } from '../ui';

type Tab = 'session' | 'audit' | 'system';
const TABS: { id: Tab; label: string }[] = [
  { id: 'session', label: 'Session' },
  { id: 'audit', label: 'Audit trail' },
  { id: 'system', label: 'System' },
];

export interface InspectorDrawerProps {
  open: boolean;
  onClose: () => void;
  sessionId: string | null;
  detail: SessionDetail | null;
}

function CopyButton({ text }: { text: string }) {
  const [done, setDone] = useState(false);
  return (
    <Button
      size="sm"
      variant="secondary"
      icon={done ? <Check className="size-3.5 text-emerald-300" /> : <Copy className="size-3.5" />}
      onClick={() => {
        void navigator.clipboard?.writeText(text).then(() => {
          setDone(true);
          window.setTimeout(() => setDone(false), 1500);
        });
      }}
    >
      {done ? 'Copied' : 'Copy JSON'}
    </Button>
  );
}

function Empty({ children }: { children: string }) {
  return <p className="py-10 text-center text-sm text-ink-faint">{children}</p>;
}

function AuditTab({ detail }: { detail: SessionDetail | null }) {
  if (!detail) return <Empty>No session data yet.</Empty>;
  if (detail.events.length === 0) return <Empty>No events recorded yet.</Empty>;
  return (
    <ol className="space-y-3">
      {detail.events.map((ev) => (
        <li key={ev.id} className="rounded-lg border border-line bg-surface-2/50 p-3">
          <div className="flex items-center justify-between gap-2">
            <Badge tone="accent" className="font-mono">{ev.event_type}</Badge>
            <time className="tabular font-mono text-[11px] text-ink-faint" dateTime={ev.created_at}>
              {new Date(ev.created_at).toLocaleTimeString()}
            </time>
          </div>
          {ev.detail && Object.keys(ev.detail).length > 0 && (
            <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
              {Object.entries(ev.detail).map(([k, v]) => (
                <div key={k} className="contents">
                  <dt className="text-ink-faint">{k}</dt>
                  <dd className="break-all font-mono text-ink-muted">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
                </div>
              ))}
            </dl>
          )}
        </li>
      ))}
    </ol>
  );
}

interface Health {
  ok: boolean;
  latency: number | null;
  body: string;
}

function SystemTab() {
  const [health, setHealth] = useState<Health | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const t0 = performance.now();
    apiFetch<unknown>('/health')
      .then((body) => {
        if (!cancelled) setHealth({ ok: true, latency: Math.round(performance.now() - t0), body: JSON.stringify(body) });
      })
      .catch((err: unknown) => {
        if (!cancelled) setHealth({ ok: false, latency: null, body: err instanceof Error ? err.message : 'Unreachable' });
      });
    return () => {
      cancelled = true;
    };
  }, [nonce]);

  const base = apiUrl('');
  const rows: { k: string; v: ReactNode }[] = [
    {
      k: 'Backend health',
      v: health ? (
        <Badge tone={health.ok ? 'success' : 'danger'} dot>{health.ok ? 'Healthy' : 'Unreachable'}</Badge>
      ) : (
        <span className="text-ink-faint">Checking…</span>
      ),
    },
    { k: 'Latency', v: health?.latency != null ? `${health.latency} ms` : '—' },
    { k: 'Health response', v: <span className="break-all">{health?.body ?? '—'}</span> },
    { k: 'API base URL', v: base || 'same origin (proxy)' },
    { k: 'Build mode', v: import.meta.env.MODE },
  ];
  return (
    <div className="space-y-4">
      <dl className="divide-y divide-line rounded-lg border border-line">
        {rows.map(({ k, v }) => (
          <div key={k} className="flex items-start justify-between gap-4 px-3 py-2.5 text-xs">
            <dt className="text-ink-muted">{k}</dt>
            <dd className="tabular text-right font-mono text-ink">{v}</dd>
          </div>
        ))}
      </dl>
      <Button size="sm" variant="secondary" onClick={() => setNonce((n) => n + 1)}>Re-check</Button>
    </div>
  );
}

export function InspectorDrawer({ open, onClose, sessionId, detail }: InspectorDrawerProps) {
  const [tab, setTab] = useState<Tab>('session');
  const reduce = useReducedMotion();
  const closeRef = useRef<HTMLButtonElement>(null);
  const returnTo = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    returnTo.current = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    const prev = returnTo.current;
    return () => {
      window.removeEventListener('keydown', onKey);
      prev?.focus?.();
    };
  }, [open, onClose]);

  const json = JSON.stringify(detail, null, 2);
  const dur = reduce ? 0 : 0.2;

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50">
          <motion.div
            className="absolute inset-0 bg-black/50"
            onClick={onClose}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: dur }}
          />
          <motion.aside
            role="dialog"
            aria-modal="true"
            aria-label="Inspector"
            className="absolute inset-y-0 right-0 flex w-full max-w-lg flex-col border-l border-line bg-surface shadow-2xl"
            initial={{ x: reduce ? 0 : '100%', opacity: reduce ? 0 : 1 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: reduce ? 0 : '100%', opacity: reduce ? 0 : 1 }}
            transition={{ duration: dur + 0.05, ease: [0.22, 1, 0.36, 1] }}
          >
            <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
              <div>
                <h2 className="text-sm font-semibold">Inspector</h2>
                <p className="font-mono text-[11px] text-ink-faint">{sessionId ?? 'no session'}</p>
              </div>
              <button
                ref={closeRef}
                type="button"
                onClick={onClose}
                aria-label="Close inspector"
                className="inline-flex size-8 cursor-pointer items-center justify-center rounded-md text-ink-muted hover:bg-surface-2 hover:text-ink"
              >
                <X aria-hidden className="size-4" />
              </button>
            </div>
            <div role="tablist" aria-label="Inspector sections" className="flex gap-1 border-b border-line px-3 pt-2">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  id={`insp-tab-${t.id}`}
                  aria-selected={tab === t.id}
                  aria-controls="insp-panel"
                  onClick={() => setTab(t.id)}
                  className={cn(
                    '-mb-px cursor-pointer border-b-2 px-3 py-2 text-xs font-medium transition-colors',
                    tab === t.id ? 'border-accent text-ink' : 'border-transparent text-ink-muted hover:text-ink',
                  )}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <div id="insp-panel" role="tabpanel" aria-labelledby={`insp-tab-${tab}`} className="flex-1 overflow-y-auto p-5">
              {tab === 'session' &&
                (detail ? (
                  <div className="space-y-3">
                    <div className="flex justify-end">
                      <CopyButton text={json} />
                    </div>
                    <pre className="overflow-x-auto rounded-lg border border-line bg-canvas p-4 font-mono text-[11px] leading-relaxed text-ink-muted">
                      {json}
                    </pre>
                  </div>
                ) : (
                  <Empty>No session data yet.</Empty>
                ))}
              {tab === 'audit' && <AuditTab detail={detail} />}
              {tab === 'system' && <SystemTab />}
            </div>
          </motion.aside>
        </div>
      )}
    </AnimatePresence>
  );
}
