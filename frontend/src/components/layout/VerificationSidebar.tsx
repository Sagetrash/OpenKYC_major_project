import { Check } from 'lucide-react';
import type { SessionDetail, StepId } from '../../types';
import { cn } from '../ui';
import { STEPS } from './steps';
import { SessionPanel } from './SessionPanel';

export interface VerificationSidebarProps {
  currentStep: StepId | null;
  detail: SessionDetail | null;
}

export function VerificationSidebar({ currentStep, detail }: VerificationSidebarProps) {
  const currentIndex = currentStep ? STEPS.findIndex((s) => s.id === currentStep) : -1;
  return (
    <div className="space-y-6">
      <nav aria-label="Verification progress">
        <ol>
          {STEPS.map((step, i) => {
            const complete = currentStep === 'result' ? i < currentIndex : i < currentIndex;
            const current = i === currentIndex;
            const last = i === STEPS.length - 1;
            return (
              <li key={step.id} className="relative flex gap-3 pb-6 last:pb-0" aria-current={current ? 'step' : undefined}>
                {!last && (
                  <span
                    aria-hidden
                    className={cn('absolute left-[15px] top-8 bottom-0 w-px', complete ? 'bg-success/50' : 'bg-line')}
                  />
                )}
                <span
                  className={cn(
                    'relative z-10 flex size-8 shrink-0 items-center justify-center rounded-full border transition-colors',
                    complete && 'border-success/40 bg-success-soft text-emerald-300',
                    current && 'border-accent bg-accent-soft text-indigo-200 ring-4 ring-accent/15',
                    !complete && !current && 'border-line bg-surface text-ink-faint',
                  )}
                >
                  {complete ? <Check aria-hidden className="size-4" /> : <step.Icon aria-hidden className="size-4" />}
                </span>
                <div className="min-w-0 pt-0.5">
                  <p className={cn('text-sm font-medium', current ? 'text-ink' : complete ? 'text-ink-muted' : 'text-ink-faint')}>
                    {step.label}
                    <span className="sr-only">{complete ? ' (complete)' : current ? ' (current)' : ' (upcoming)'}</span>
                  </p>
                  <p className="text-xs text-ink-faint">{step.description}</p>
                </div>
              </li>
            );
          })}
        </ol>
      </nav>
      <SessionPanel detail={detail} />
    </div>
  );
}

/** Compact horizontal progress for small screens. */
export function CompactProgress({ currentStep }: { currentStep: StepId | null }) {
  const idx = currentStep ? STEPS.findIndex((s) => s.id === currentStep) : -1;
  const label = idx >= 0 ? STEPS[idx].label : 'Getting started';
  return (
    <div className="lg:hidden" aria-label="Verification progress">
      <div className="mb-2 flex items-center justify-between text-xs">
        <span className="font-medium text-ink">{label}</span>
        <span className="tabular text-ink-faint">{idx >= 0 ? `Step ${idx + 1} of ${STEPS.length}` : ''}</span>
      </div>
      <div className="flex gap-1.5">
        {STEPS.map((s, i) => (
          <span
            key={s.id}
            className={cn('h-1 flex-1 rounded-full', i < idx ? 'bg-success' : i === idx ? 'bg-accent' : 'bg-line')}
          />
        ))}
      </div>
    </div>
  );
}
