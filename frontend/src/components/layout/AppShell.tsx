import { useState } from 'react';
import type { ReactNode } from 'react';
import { Check, Copy, PanelRight } from 'lucide-react';
import { Badge, Button, cn } from '../ui';
import { ThemeToggle } from './ThemeToggle';

export interface AppShellProps {
  sessionId: string | null;
  /** Which top-level view is active (drives the nav and hides verification-only chrome). */
  view?: 'verify' | 'admin';
  inspectorOpen: boolean;
  onToggleInspector: () => void;
  /** Left column (sidebar). When omitted the main content is centered full-width. */
  sidebar?: ReactNode;
  /** Shown above the main content, e.g. compact progress. */
  mobileProgress?: ReactNode;
  children: ReactNode;
}

export function AppShell({ sessionId, view = 'verify', inspectorOpen, onToggleInspector, sidebar, mobileProgress, children }: AppShellProps) {
  const [copied, setCopied] = useState(false);

  const copy = () => {
    if (!sessionId) return;
    void navigator.clipboard?.writeText(sessionId).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    });
  };

  return (
    <div className="min-h-screen bg-canvas bg-canvas-grid text-ink">
      <header className="sticky top-0 z-40 border-b border-line bg-canvas/80 backdrop-blur-md">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="size-7" />
            <span className="text-sm font-semibold tracking-tight">OpenKYC</span>
            <span className="hidden h-4 w-px bg-line sm:block" />
            <span className="hidden text-xs text-ink-faint sm:block">Identity Verification</span>
          </div>
          <nav aria-label="Primary" className="flex rounded-lg border border-line bg-surface p-0.5 text-xs font-medium">
            {([['verify', 'Verify', '#/'], ['admin', 'Dashboard', '#/admin']] as const).map(([id, label, href]) => (
              <a
                key={id}
                href={href}
                aria-current={view === id ? 'page' : undefined}
                className={cn(
                  'rounded-md px-3 py-1 transition-colors',
                  view === id ? 'bg-surface-2 text-ink' : 'text-ink-muted hover:text-ink',
                )}
              >
                {label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-2 sm:gap-3">
            <Badge tone="warning" dot className="hidden sm:inline-flex">Demo environment</Badge>
            {view === 'verify' && sessionId && (
              <button
                type="button"
                onClick={copy}
                title="Copy session ID"
                aria-label={copied ? 'Session ID copied' : `Copy session ID ${sessionId}`}
                className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-md border border-line bg-surface px-2 font-mono text-xs text-ink-muted transition-colors hover:text-ink"
              >
                {sessionId.slice(0, 8)}
                {copied ? <Check aria-hidden className="size-3 text-success-fg" /> : <Copy aria-hidden className="size-3" />}
              </button>
            )}
            <ThemeToggle />
            {view === 'verify' && (
            <Button
              size="sm"
              variant="secondary"
              icon={<PanelRight aria-hidden className="size-3.5" />}
              onClick={onToggleInspector}
              aria-expanded={inspectorOpen}
              aria-haspopup="dialog"
            >
              Inspector
            </Button>
            )}
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:py-10">
        {sidebar && view === 'verify' ? (
          <div className="grid gap-8 lg:grid-cols-[300px_minmax(0,1fr)]">
            <aside className="hidden lg:block">
              <div className="sticky top-24">{sidebar}</div>
            </aside>
            <main className="min-w-0">
              {mobileProgress && <div className="mb-6">{mobileProgress}</div>}
              <div className="mx-auto max-w-3xl">{children}</div>
            </main>
          </div>
        ) : (
          <main>{children}</main>
        )}
      </div>
    </div>
  );
}
