import React from 'react';
import { UploadCloud, Sun, Maximize, ScanLine } from 'lucide-react';
import { cn } from '../ui';

interface DropZoneProps {
  dragOver: boolean;
  onBrowse: () => void;
  onDragOver: (e: React.DragEvent) => void;
  onDragLeave: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent) => void;
}

const tips = [
  { icon: ScanLine, text: 'Flat surface' },
  { icon: Maximize, text: 'All four corners visible' },
  { icon: Sun, text: 'No glare' },
];

export const DropZone: React.FC<DropZoneProps> = ({ dragOver, onBrowse, onDragOver, onDragLeave, onDrop }) => (
  <div className="space-y-4">
    <div
      role="button"
      tabIndex={0}
      onClick={onBrowse}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onBrowse();
        }
      }}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      className={cn(
        'flex min-h-72 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors',
        dragOver ? 'border-accent bg-accent-soft' : 'border-line bg-surface-2/40 hover:border-ink-faint hover:bg-surface-2/70',
      )}
    >
      <div
        className={cn(
          'mb-4 flex size-12 items-center justify-center rounded-xl border',
          dragOver ? 'border-accent/40 bg-accent-soft text-indigo-300' : 'border-line bg-surface text-ink-muted',
        )}
      >
        <UploadCloud className="size-6" />
      </div>
      <p className="text-base font-medium text-ink">
        Drag your ID here or <span className="text-indigo-300 underline underline-offset-4">browse</span>
      </p>
      <p className="mt-1.5 text-sm text-ink-muted">JPG, PNG or WebP image. Passport, national ID or driver's licence.</p>
      <p className="mt-1 text-xs text-ink-faint">Up to 10 MB</p>
    </div>
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
      <span className="text-xs font-medium uppercase tracking-[0.14em] text-ink-faint">Tips</span>
      {tips.map(({ icon: Icon, text }) => (
        <span key={text} className="inline-flex items-center gap-1.5 text-xs text-ink-muted">
          <Icon className="size-3.5 text-ink-faint" />
          {text}
        </span>
      ))}
    </div>
  </div>
);
