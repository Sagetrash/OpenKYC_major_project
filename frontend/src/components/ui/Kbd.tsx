import type { HTMLAttributes } from 'react';
import { cn } from './cn';

export function Kbd({ className, ...rest }: HTMLAttributes<HTMLElement>) {
  return (
    <kbd
      className={cn(
        'inline-flex h-5 min-w-5 items-center justify-center rounded border border-line bg-surface-2 px-1 font-mono text-[10px] text-ink-muted',
        className,
      )}
      {...rest}
    />
  );
}
