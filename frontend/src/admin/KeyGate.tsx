import { useState } from 'react';
import type { FormEvent } from 'react';
import { KeyRound } from 'lucide-react';
import { Button, Card, CardBody, CardHeader } from '../components/ui';

export function KeyGate({ rejected, onSubmit }: { rejected: boolean; onSubmit: (key: string) => void }) {
  const [value, setValue] = useState('');
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (value.trim()) onSubmit(value.trim());
  };
  return (
    <Card className="mx-auto mt-10 max-w-md">
      <CardHeader title="Admin access" description="This dashboard is protected. Enter the admin key to continue." />
      <CardBody>
        <form onSubmit={submit} className="space-y-3">
          <label htmlFor="admin-key" className="block text-xs font-medium text-ink-muted">Admin key</label>
          <div className="relative">
            <KeyRound aria-hidden className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-ink-faint" />
            <input
              id="admin-key"
              type="password"
              autoComplete="off"
              autoFocus
              value={value}
              onChange={(e) => setValue(e.target.value)}
              aria-invalid={rejected || undefined}
              aria-describedby={rejected ? 'admin-key-error' : undefined}
              className="h-10 w-full rounded-lg border border-line bg-canvas pl-9 pr-3 font-mono text-sm text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
              placeholder="X-Admin-Key"
            />
          </div>
          {rejected && <p id="admin-key-error" role="alert" className="text-xs text-danger-fg">That key was not accepted.</p>}
          <Button type="submit" fullWidth disabled={!value.trim()}>Unlock dashboard</Button>
          <p className="text-[11px] text-ink-faint">Stored for this browser tab only (session storage).</p>
        </form>
      </CardBody>
    </Card>
  );
}
