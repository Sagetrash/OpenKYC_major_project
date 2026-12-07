import React from 'react';
import { ShieldCheck } from 'lucide-react';
import { cn } from './ui/cn';

export type OrbState = 'idle' | 'speaking' | 'listening' | 'thinking';

/** Restrained circular agent avatar; soft rings animate only while speaking / listening. */
export const CallOrb: React.FC<{ state: OrbState }> = ({ state }) => {
  const live = state === 'listening' || state === 'speaking';
  const ring = state === 'listening' ? 'border-success/40' : 'border-accent/40';
  const edge =
    state === 'listening' ? 'border-success/60' : state === 'speaking' ? 'border-accent/60' : 'border-line';
  return (
    <div className="relative flex size-32 items-center justify-center" aria-hidden>
      {live && (
        <>
          <span className={cn('absolute size-20 rounded-full border animate-pulse-ring', ring)} style={{ scale: '1.5' }} />
          <span
            className={cn('absolute size-20 rounded-full border animate-pulse-ring', ring)}
            style={{ scale: '1.5', animationDelay: '0.9s' }}
          />
        </>
      )}
      <div
        className={cn(
          'relative flex size-20 items-center justify-center rounded-full border bg-surface-2 transition-colors duration-300',
          edge,
          state === 'thinking' && 'animate-pulse',
        )}
      >
        <ShieldCheck
          className={cn(
            'size-8 transition-colors',
            state === 'listening' ? 'text-success' : live ? 'text-indigo-300' : 'text-ink-muted',
          )}
        />
      </div>
    </div>
  );
};
