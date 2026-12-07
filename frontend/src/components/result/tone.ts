import type { Tone } from '../ui';

export const scoreTone = (score: number, approve = 75, review = 50): Tone =>
  score >= approve ? 'success' : score >= review ? 'warning' : 'danger';

export const fillClass: Record<Tone, string> = {
  neutral: 'bg-ink-muted',
  accent: 'bg-accent',
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
};
