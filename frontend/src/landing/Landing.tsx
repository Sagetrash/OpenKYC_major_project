import { useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { ArrowRight, Cpu, CreditCard, Camera, ChevronDown, FileText, Mic, ScanFace, Trash2, Volume2 } from 'lucide-react';
import { Alert, Button, Card, SectionTitle } from '../components/ui';

export interface LandingProps {
  onStart: () => void;
  starting: boolean;
  error: string | null;
  onRetry: () => void;
}

const needs = [
  { Icon: CreditCard, title: 'Government ID', text: 'Passport, national ID or licence' },
  { Icon: Camera, title: 'Camera', text: 'For a quick selfie' },
  { Icon: Mic, title: 'Microphone', text: 'For voice and the AI call' },
  { Icon: Volume2, title: 'Quiet place', text: 'Minimal background noise' },
];

const trust = [
  { Icon: Cpu, text: 'Audio is encoded on your device, then sent to our server' },
  { Icon: ScanFace, text: 'Face and voice matching and speech-to-text run on our server' },
  { Icon: FileText, text: 'Document text is read by Google Gemini' },
  { Icon: Trash2, text: 'Personal data is erased after the decision' },
];

const how = [
  ['Document', 'Upload your ID; fields and portrait are extracted.'],
  ['Selfie', 'Your face is matched against the ID portrait.'],
  ['Voice', 'A short sample creates a temporary voiceprint.'],
  ['AI call', 'A brief conversation confirms your details and voice.'],
  ['Decision', 'All signals are combined into a transparent score.'],
];

export function Landing({ onStart, starting, error, onRetry }: LandingProps) {
  const [showHow, setShowHow] = useState(false);
  return (
    <div className="mx-auto max-w-3xl animate-fade-up py-4 sm:py-10">
      <SectionTitle
        as="h1"
        eyebrow="Secure identity verification"
        title={<span className="text-4xl leading-tight sm:text-5xl">Verify your identity in about three minutes</span>}
        description="Confirm who you are with your ID, your face and your voice. Biometric checks run on our server and your personal data is erased once a decision is made."
        className="[&_p:last-child]:max-w-xl [&_p:last-child]:text-base"
      />

      {error && (
        <Alert
          tone="danger"
          title="Verification server unavailable"
          className="mt-8"
          action={<Button size="sm" variant="secondary" onClick={onRetry}>Retry</Button>}
        >
          {error}
        </Alert>
      )}

      <div className="mt-8 flex flex-wrap items-center gap-3">
        <Button size="lg" onClick={onStart} loading={starting} disabled={!!error} iconRight={<ArrowRight aria-hidden className="size-4" />}>
          Start verification
        </Button>
        <Button
          size="lg"
          variant="ghost"
          onClick={() => setShowHow((v) => !v)}
          aria-expanded={showHow}
          aria-controls="how-it-works"
          iconRight={<ChevronDown aria-hidden className={`size-4 transition-transform ${showHow ? 'rotate-180' : ''}`} />}
        >
          How it works
        </Button>
      </div>

      <AnimatePresence initial={false}>
        {showHow && (
          <motion.div
            id="how-it-works"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <ol className="mt-6 space-y-3 rounded-xl border border-line bg-surface p-5">
              {how.map(([t, d], i) => (
                <li key={t} className="flex gap-3 text-sm">
                  <span className="tabular flex size-6 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-medium text-indigo-300">
                    {i + 1}
                  </span>
                  <p className="text-ink-muted">
                    <span className="font-medium text-ink">{t}.</span> {d}
                  </p>
                </li>
              ))}
            </ol>
          </motion.div>
        )}
      </AnimatePresence>

      <section className="mt-12" aria-labelledby="needs-heading">
        <h2 id="needs-heading" className="mb-3 text-xs font-medium uppercase tracking-[0.14em] text-ink-faint">
          What you&apos;ll need
        </h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {needs.map(({ Icon, title, text }) => (
            <Card key={title} className="p-4">
              <Icon aria-hidden className="size-5 text-indigo-300" />
              <p className="mt-3 text-sm font-medium">{title}</p>
              <p className="mt-0.5 text-xs text-ink-muted">{text}</p>
            </Card>
          ))}
        </div>
      </section>

      <ul className="mt-8 grid gap-3 border-t border-line pt-6 sm:grid-cols-2">
        {trust.map(({ Icon, text }) => (
          <li key={text} className="flex items-start gap-2.5 text-xs text-ink-muted">
            <Icon aria-hidden className="mt-0.5 size-4 shrink-0 text-ink-faint" />
            {text}
          </li>
        ))}
      </ul>
    </div>
  );
}
