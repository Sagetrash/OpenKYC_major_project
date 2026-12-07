import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, Keyboard, Mic, Phone, RefreshCw, ShieldCheck, SkipForward, Volume2, X } from 'lucide-react';
import type { ExtractedDocumentData } from '../types';
import { ConfidenceDial } from '../components/ConfidenceDial';
import { CallOrb, type OrbState } from '../components/CallOrb';
import { blobTo16kWav } from '../lib/audio';
import { createSilenceDetector, type SilenceDetector } from '../lib/vad';
import {
  completeCall,
  startCall,
  submitAnswer,
  type CallAnswerResponse,
  type CallCompleteResponse,
  type CallStartResponse,
} from '../lib/callApi';
import { cancelSpeech, speak } from '../lib/speech';
import { Alert, Badge, Button, Card, CardBody, SectionTitle, Spinner } from '../components/ui';
import { cn } from '../components/ui/cn';
import { LevelMeter } from '../components/call/LevelMeter';
import { CallClock } from '../components/call/CallClock';

interface CallStepProps {
  sessionId: string | null;
  docData: ExtractedDocumentData | null;
  onComplete: () => void;
}

type Phase = 'intro' | 'connecting' | 'call' | 'completing' | 'summary';
type CallState = 'speaking' | 'listening' | 'submitting';

const MAX_LISTEN_MS = 15000;
const MIN_AUDIO_BYTES = 16000 * 2; // ~1 s of 16 kHz 16-bit mono PCM

export const CallStep: React.FC<CallStepProps> = ({ sessionId, docData, onComplete }) => {
  const [phase, setPhase] = useState<Phase>('intro');
  const [call, setCall] = useState<CallStartResponse | null>(null);
  const [index, setIndex] = useState(0);
  const [callState, setCallState] = useState<CallState>('speaking');
  const [typed, setTyped] = useState('');
  const [results, setResults] = useState<Record<string, CallAnswerResponse>>({});
  const [summary, setSummary] = useState<CallCompleteResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [typing, setTyping] = useState(false);
  const [level, setLevel] = useState(0);
  const [lastHeard, setLastHeard] = useState<string | null>(null);
  const vadRef = useRef<SilenceDetector | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number>(0);
  const typedRef = useRef('');
  const finishingRef = useRef(false);
  const runIdRef = useRef(0);
  const mountedRef = useRef(true);

  const stopCapture = useCallback(() => {
    window.clearTimeout(timerRef.current);
    vadRef.current?.stop();
    vadRef.current = null;
    setLevel(0);
  }, []);

  const releaseMic = useCallback(() => {
    const r = recorderRef.current;
    if (r && r.state !== 'inactive') {
      r.onstop = null;
      try {
        r.stop();
      } catch {
        /* already stopped */
      }
    }
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    recorderRef.current = null;
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      // eslint-disable-next-line react-hooks/exhaustive-deps -- intentional: bump run id to cancel in-flight flow
      runIdRef.current++;
      stopCapture();
      releaseMic();
      cancelSpeech();
    };
  }, [stopCapture, releaseMic]);

  /** Stop the recorder and resolve with the captured blob. */
  const stopRecorder = (): Promise<Blob | null> =>
    new Promise((resolve) => {
      const rec = recorderRef.current;
      if (!rec || rec.state === 'inactive') {
        resolve(chunksRef.current.length ? new Blob(chunksRef.current) : null);
        return;
      }
      rec.onstop = () => resolve(new Blob(chunksRef.current, { type: rec.mimeType || 'audio/webm' }));
      rec.stop();
    });

  const finishAnswer = useCallback(
    async (q: CallStartResponse['questions'][number], skipped: boolean) => {
      if (finishingRef.current || !sessionId) return;
      finishingRef.current = true;
      const myRun = runIdRef.current;
      stopCapture();
      cancelSpeech();
      setCallState('submitting');
      try {
        const blob = await stopRecorder();
        let wav: Blob | null = null;
        if (blob && blob.size > 0 && !skipped) {
          try {
            const w = await blobTo16kWav(blob);
            if (w.size >= MIN_AUDIO_BYTES) wav = w;
          } catch {
            wav = null;
          }
        }
        // Whisper on the server transcribes `wav`.
        const typedText = skipped ? '' : typedRef.current.trim();
        const res = await submitAnswer(sessionId, q.id, skipped ? null : wav, typedText);
        if (!mountedRef.current || myRun !== runIdRef.current) return;
        setResults((prev) => ({ ...prev, [q.id]: res }));
        setLastHeard(skipped ? null : res.heard);
        setTyping(false);
        setTyped('');
        typedRef.current = '';
        finishingRef.current = false;
        setIndex((i) => i + 1);
      } catch (err) {
        finishingRef.current = false;
        if (mountedRef.current) {
          setError(err instanceof Error ? err.message : 'Could not submit answer.');
          setCallState('listening');
        }
      }
    },
    [sessionId, stopCapture],
  );

  const beginListening = useCallback(
    async (q: CallStartResponse['questions'][number]) => {
      const stream = streamRef.current;
      if (!stream) return;
      chunksRef.current = [];
      typedRef.current = '';
      finishingRef.current = false;
      try {
        const rec = new MediaRecorder(stream);
        rec.ondataavailable = (e) => {
          if (e.data.size > 0) chunksRef.current.push(e.data);
        };
        recorderRef.current = rec;
        rec.start();
      } catch {
        recorderRef.current = null;
      }
      try {
        vadRef.current = createSilenceDetector(stream, {
          onSilence: () => {
            if (!typedRef.current) void finishAnswer(q, false);
          },
          onLevel: setLevel,
        });
      } catch {
        vadRef.current = null;
      }
      setCallState('listening');
      timerRef.current = window.setTimeout(() => {
        if (!typedRef.current) void finishAnswer(q, false);
      }, MAX_LISTEN_MS);
    },
    [finishAnswer],
  );

  const askQuestion = useCallback(
    async (i: number, withGreeting: boolean) => {
      if (!call) return;
      const q = call.questions[i];
      const myRun = ++runIdRef.current;
      stopCapture();
      setCallState('speaking');
      setError(null);
      const text = withGreeting ? `${call.greeting} ${q.text}` : q.text;
      await speak(text);
      if (!mountedRef.current || myRun !== runIdRef.current) return;
      await beginListening(q);
    },
    [call, beginListening, stopCapture],
  );

  // Drive the question sequence.
  useEffect(() => {
    if (phase !== 'call' || !call) return;
    if (index >= call.questions.length) {
      void (async () => {
        setPhase('completing');
        releaseMic();
        try {
          const s = await completeCall(sessionId as string);
          if (!mountedRef.current) return;
          setSummary(s);
          setPhase('summary');
        } catch (err) {
          if (!mountedRef.current) return;
          setError(err instanceof Error ? err.message : 'Could not complete the call.');
          setPhase('summary');
        }
      })();
      return;
    }
    void askQuestion(index, index === 0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, call, index]);

  const handleStart = async () => {
    if (!sessionId) return;
    setError(null);
    setPhase('connecting');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
    } catch {
      setError('Microphone unavailable — please allow mic permission and try again.');
      setPhase('intro');
      return;
    }
    try {
      const data = await startCall(sessionId);
      setCall(data);
      setIndex(0);
      setResults({});
      setPhase('call');
    } catch (err) {
      releaseMic();
      setError(err instanceof Error ? err.message : 'Could not start the call.');
      setPhase('intro');
    }
  };

  const header = (
    <SectionTitle
      eyebrow="Step 4 of 5"
      title="AI verification call"
      description="Answer three short questions about your document, out loud."
    />
  );

  if (!sessionId || !docData) {
    return (
      <div className="w-full space-y-6">
        {header}
        <Alert tone="warning">
          Please complete the document step first. The call uses details from your document.
        </Alert>
      </div>
    );
  }

  if (phase === 'intro' || phase === 'connecting') {
    return (
      <div className="w-full space-y-6">
        {header}
        <Card>
          <CardBody className="space-y-5">
            <div className="flex items-center gap-3">
              <div className="flex size-11 items-center justify-center rounded-full border border-line bg-surface-2">
                <ShieldCheck className="size-5 text-indigo-300" />
              </div>
              <div>
                <p className="text-sm font-semibold text-ink">Verification agent</p>
                <p className="text-xs text-ink-muted">Automated compliance call</p>
              </div>
            </div>
            <ul className="space-y-3 border-t border-line pt-4 text-sm text-ink-muted">
              <li className="flex gap-3">
                <Mic className="mt-0.5 size-4 shrink-0 text-ink-faint" />
                A microphone is required; allow access when asked.
              </li>
              <li className="flex gap-3">
                <Volume2 className="mt-0.5 size-4 shrink-0 text-ink-faint" />
                Turn your speaker on so you can hear the questions.
              </li>
              <li className="flex gap-3">
                <Check className="mt-0.5 size-4 shrink-0 text-ink-faint" />
                Answers are transcribed on the server by open-source Whisper and sent automatically when you pause.
              </li>
            </ul>
          </CardBody>
        </Card>
        {error && <Alert tone="danger">{error}</Alert>}
        <div className="flex justify-end border-t border-line pt-5">
          <Button
            size="lg"
            onClick={handleStart}
            loading={phase === 'connecting'}
            icon={<Phone className="size-4" />}
          >
            {phase === 'connecting' ? 'Connecting…' : 'Start verification call'}
          </Button>
        </div>
      </div>
    );
  }

  if (phase === 'completing') {
    return (
      <div className="w-full space-y-6">
        {header}
        <Card>
          <CardBody className="flex items-center justify-center gap-3 py-12 text-sm text-ink-muted">
            <Spinner className="size-5 text-accent" /> Wrapping up the call…
          </CardBody>
        </Card>
      </div>
    );
  }

  if (phase === 'summary') {
    return (
      <div className="w-full space-y-6">
        <SectionTitle eyebrow="Step 4 of 5" title="Call complete" description="Summary of your verification call." />
        {error && <Alert tone="danger">{error}</Alert>}
        {summary && (
          <Card>
            <CardBody className="space-y-6">
              <div className="flex flex-col items-center gap-6 sm:flex-row">
                <ConfidenceDial score={summary.call_score} size={120} />
                <dl className="grid flex-1 grid-cols-2 gap-4 self-stretch sm:self-center">
                  <div>
                    <dt className="text-xs text-ink-muted">Answers correct</dt>
                    <dd className="mt-1 font-mono text-2xl font-semibold text-ink tabular">
                      {summary.correct} of {summary.total}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-ink-muted">Avg. voice similarity</dt>
                    <dd className="mt-1 font-mono text-2xl font-semibold text-ink tabular">
                      {summary.call_voice_similarity !== null
                        ? `${(summary.call_voice_similarity * 100).toFixed(0)}%`
                        : '—'}
                    </dd>
                  </div>
                </dl>
              </div>
              <ul className="divide-y divide-line border-t border-line">
                {summary.questions.map((q) => (
                  <li key={q.id} className="flex items-center gap-3 py-3">
                    <span
                      className={cn(
                        'flex size-6 shrink-0 items-center justify-center rounded-full',
                        q.correct ? 'bg-success-soft text-emerald-300' : 'bg-danger-soft text-rose-300',
                      )}
                    >
                      {q.correct ? <Check className="size-3.5" /> : <X className="size-3.5" />}
                    </span>
                    <span className="flex-1 text-sm text-ink">{q.text}</span>
                    {q.voice_similarity !== null && (
                      <span className="font-mono text-xs text-ink-muted tabular">
                        {(q.voice_similarity * 100).toFixed(0)}% voice
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </CardBody>
          </Card>
        )}
        <div className="flex justify-end border-t border-line pt-5">
          <Button onClick={onComplete} iconRight={<ArrowRight className="size-4" />}>
            View decision
          </Button>
        </div>
      </div>
    );
  }

  // in call
  const total = call?.questions.length ?? 0;
  const q = call?.questions[Math.min(index, total - 1)];
  const orb: OrbState = callState === 'speaking' ? 'speaking' : callState === 'listening' ? 'listening' : 'thinking';
  const status =
    callState === 'speaking'
      ? 'Agent is speaking…'
      : callState === 'listening'
        ? 'Listening — speak now, then pause'
        : 'Transcribing and checking your answer…';
  const qNum = Math.min(index + 1, total);

  return (
    <div className="w-full space-y-6">
      {header}
      <Card className="overflow-hidden">
        <div className="flex items-center justify-between gap-4 border-b border-line bg-surface-2/50 px-5 py-3">
          <div className="flex items-center gap-3">
            <Badge tone="danger">
              <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-danger" />
              Live
            </Badge>
            <CallClock />
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-ink-muted">
              Question <span className="font-mono tabular text-ink">{qNum}</span> of{' '}
              <span className="font-mono tabular">{total}</span>
            </span>
            <div className="flex gap-1" aria-hidden>
              {Array.from({ length: total }, (_, i) => (
                <span
                  key={i}
                  className={cn('h-1 w-6 rounded-full transition-colors', i < qNum ? 'bg-accent' : 'bg-line')}
                />
              ))}
            </div>
          </div>
        </div>

        <CardBody className="flex flex-col items-center gap-5 px-6 py-8">
          <CallOrb state={orb} />
          <div className="text-center">
            <p className="text-sm font-medium text-ink">Verification agent</p>
            <p className="mt-0.5 text-xs text-ink-muted" aria-live="polite">
              {status}
            </p>
          </div>
          {q && (
            <p className="max-w-2xl text-center text-xl font-medium leading-snug text-ink md:text-2xl">{q.text}</p>
          )}

          <div className="w-full max-w-xl space-y-3 rounded-lg border border-line bg-surface-2/60 p-4">
            <p className="text-center text-xs text-ink-muted">
              {callState === 'listening' ? 'Speak your answer' : callState === 'submitting' ? 'Transcribing…' : 'Waiting for the question to finish'}
            </p>
            <LevelMeter level={level} active={callState === 'listening'} />
            {typing && callState === 'listening' && (
              <input
                autoFocus
                value={typed}
                onChange={(e) => {
                  setTyped(e.target.value);
                  typedRef.current = e.target.value;
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && q) void finishAnswer(q, false);
                }}
                placeholder="Type your answer"
                className="h-10 w-full rounded-lg border border-line bg-surface px-3 text-sm text-ink placeholder:text-ink-faint focus:border-accent focus:outline-none"
              />
            )}
          </div>

          {lastHeard && callState !== 'submitting' && (
            <p className="text-xs text-ink-muted">
              Last answer heard as: <span className="text-ink">&ldquo;{lastHeard}&rdquo;</span>
            </p>
          )}

          {callState === 'listening' && !typing && (
            <Button variant="ghost" size="sm" icon={<Keyboard className="size-3.5" />} onClick={() => setTyping(true)}>
              Type the answer instead
            </Button>
          )}

          {error && <Alert tone="danger" className="w-full max-w-xl">{error}</Alert>}
        </CardBody>

        <div className="flex items-center justify-center gap-2 border-t border-line bg-surface-2/50 px-5 py-4">
          <Button onClick={() => q && void finishAnswer(q, false)} disabled={callState !== 'listening'}>
            Done answering
          </Button>
          <Button
            variant="secondary"
            icon={<RefreshCw className="size-4" />}
            onClick={() => void askQuestion(index, false)}
            disabled={callState === 'submitting'}
          >
            Repeat
          </Button>
          <Button
            variant="ghost"
            icon={<SkipForward className="size-4" />}
            onClick={() => q && void finishAnswer(q, true)}
            disabled={callState === 'submitting'}
          >
            Skip
          </Button>
        </div>
      </Card>

      {call && Object.keys(results).length > 0 && (
        <div className="flex flex-wrap gap-2">
          {call.questions.map((cq, i) => {
            const r = results[cq.id];
            if (!r) return null;
            return (
              <Badge key={cq.id} tone={r.correct ? 'success' : 'danger'}>
                {r.correct ? <Check className="size-3" /> : <X className="size-3" />} Q{i + 1}
                {r.voice_similarity !== null && (
                  <span className="font-mono tabular">· voice {(r.voice_similarity * 100).toFixed(0)}%</span>
                )}
              </Badge>
            );
          })}
        </div>
      )}
    </div>
  );
};
