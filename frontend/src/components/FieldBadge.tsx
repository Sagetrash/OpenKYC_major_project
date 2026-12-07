import React from 'react';
import { Check } from 'lucide-react';
import { cn } from './ui';

interface FieldBadgeProps {
  label: string;
  value: string | null;
  icon?: React.ReactNode;
}

export const FieldBadge: React.FC<FieldBadgeProps> = ({ label, value, icon }) => {
  const present = value !== null && value !== '';
  return (
    <div className="flex items-center gap-3 py-2.5">
      {icon && <span className="shrink-0 text-ink-faint [&>svg]:size-4">{icon}</span>}
      <span className="w-32 shrink-0 text-sm text-ink-muted">{label}</span>
      <span className={cn('min-w-0 flex-1 truncate text-sm', present ? 'font-mono text-ink' : 'text-ink-faint')}>
        {present ? value : 'Not found'}
      </span>
      {present && <Check aria-label="Field detected" className="size-4 shrink-0 text-success" />}
    </div>
  );
};
