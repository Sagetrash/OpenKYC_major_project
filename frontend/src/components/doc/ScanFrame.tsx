import React from 'react';
import { motion, useReducedMotion } from 'motion/react';
import { Spinner } from '../ui';

interface ScanFrameProps {
  src: string;
  processing?: boolean;
  /** Inset thumbnail shown bottom-left (detected portrait). */
  inset?: React.ReactNode;
}

export const ScanFrame: React.FC<ScanFrameProps> = ({ src, processing, inset }) => {
  const reduce = useReducedMotion();
  return (
    <div className="relative overflow-hidden rounded-xl border border-line bg-canvas">
      <div className="flex aspect-[1.586] items-center justify-center p-3">
        <img src={src} alt="ID document" className="max-h-full max-w-full rounded-md object-contain" />
      </div>
      {processing && (
        <>
          <div className="pointer-events-none absolute inset-0 bg-canvas/40" />
          {!reduce && (
            <motion.div
              aria-hidden
              className="pointer-events-none absolute inset-x-0 h-16 bg-gradient-to-b from-transparent to-accent/25"
              initial={{ top: '-4rem' }}
              animate={{ top: ['-4rem', '100%'] }}
              transition={{ duration: 2.2, ease: 'linear', repeat: Infinity }}
            >
              <div className="absolute inset-x-0 bottom-0 h-px bg-accent" />
            </motion.div>
          )}
          <div className="absolute inset-x-0 bottom-0 flex items-center gap-2 border-t border-line bg-surface/90 px-4 py-2.5 text-sm text-ink-muted backdrop-blur">
            <Spinner className="size-3.5 text-accent" />
            Reading document with Gemini…
          </div>
        </>
      )}
      {inset && <div className="absolute bottom-3 left-3">{inset}</div>}
    </div>
  );
};
