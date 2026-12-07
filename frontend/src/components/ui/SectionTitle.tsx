import type { ReactNode } from 'react';
import { cn } from './cn';

export interface SectionTitleProps {
  eyebrow?: string;
  title: ReactNode;
  description?: ReactNode;
  as?: 'h1' | 'h2' | 'h3';
  className?: string;
}

export function SectionTitle({ eyebrow, title, description, as: Tag = 'h2', className }: SectionTitleProps) {
  return (
    <div className={cn('space-y-1.5', className)}>
      {eyebrow && <p className="text-xs font-medium uppercase tracking-[0.14em] text-indigo-300">{eyebrow}</p>}
      <Tag className="text-2xl font-semibold tracking-tight text-ink">{title}</Tag>
      {description && <p className="text-sm leading-relaxed text-ink-muted">{description}</p>}
    </div>
  );
}
