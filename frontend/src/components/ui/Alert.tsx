import type { HTMLAttributes, ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, Info, XOctagon } from 'lucide-react';
import { cn } from './cn';

export type AlertTone = 'info' | 'success' | 'warning' | 'danger';

export interface AlertProps extends Omit<HTMLAttributes<HTMLDivElement>, 'title'> {
  tone?: AlertTone;
  title?: ReactNode;
  action?: ReactNode;
}

const styles = {
  info: { box: 'bg-accent-soft border-accent/30', icon: 'text-accent-fg', Icon: Info },
  success: { box: 'bg-success-soft border-success/30', icon: 'text-success-fg', Icon: CheckCircle2 },
  warning: { box: 'bg-warning-soft border-warning/30', icon: 'text-warning-fg', Icon: AlertTriangle },
  danger: { box: 'bg-danger-soft border-danger/30', icon: 'text-danger-fg', Icon: XOctagon },
} as const;

export function Alert({ tone = 'info', title, action, className, children, ...rest }: AlertProps) {
  const { box, icon, Icon } = styles[tone];
  return (
    <div
      role={tone === 'danger' || tone === 'warning' ? 'alert' : 'status'}
      className={cn('flex items-start gap-3 rounded-lg border px-4 py-3 text-sm', box, className)}
      {...rest}
    >
      <Icon aria-hidden className={cn('mt-0.5 size-4 shrink-0', icon)} />
      <div className="min-w-0 flex-1">
        {title && <p className="font-medium text-ink">{title}</p>}
        {children && <div className={cn('text-ink-muted', title && 'mt-0.5')}>{children}</div>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
