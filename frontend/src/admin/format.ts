const RTF = new Intl.RelativeTimeFormat('en', { numeric: 'auto' });

export function relativeTime(iso: string, now = Date.now()): string {
  const diff = (new Date(iso).getTime() - now) / 1000;
  const abs = Math.abs(diff);
  if (abs < 45) return 'just now';
  if (abs < 3600) return RTF.format(Math.round(diff / 60), 'minute');
  if (abs < 86400) return RTF.format(Math.round(diff / 3600), 'hour');
  return RTF.format(Math.round(diff / 86400), 'day');
}

export const absoluteTime = (iso: string): string => new Date(iso).toLocaleString();

export const pct = (n: number, d: number): string => (d > 0 ? `${Math.round((n / d) * 100)}%` : '-');

export const fixed = (n: number | null | undefined, digits = 2): string => (n == null ? '-' : n.toFixed(digits));

export const DECISION_LABEL = {
  approved: 'Approved',
  manual_review: 'Manual review',
  rejected: 'Rejected',
  in_progress: 'In progress',
} as const;

export const DECISION_TONE = {
  approved: 'success',
  manual_review: 'warning',
  rejected: 'danger',
  in_progress: 'neutral',
} as const;

export const titleCase = (s: string): string => s.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());
