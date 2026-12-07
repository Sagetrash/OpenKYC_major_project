import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AlertCircle, Check, Mic, Phone, RefreshCw, SkipForward, X } from 'lucide-react';
import type { ExtractedDocumentData } from '../types';
import { ConfidenceDial } from '../components/ConfidenceDial';
import { CallOrb, type OrbState } from '../components/CallOrb';
import { blobTo16kWav } from '../lib/audio';
import {
  completeCall,
  startCall,
  submitAnswer,
  type CallAnswerResponse,
  type CallCompleteResponse,
  type CallStartResponse,
} from '../lib/callApi';
import {
  cancelSpeech,
  getSpeechRecognitionCtor,
  readTranscript,
  speak,
  speechRecognitionSupported,
  type SpeechRecognitionLike,
} from '../lib/speech';

interface CallStepProps {
  sessionId: string | null;
  docData: ExtractedDocumentData | null;
  onComplete: () => void;
}

type Phase = 'intro' | 'connecting' | 'call' | 'completing' | 'summary';
type CallState = 'speaking' | 'listening' | 'submitting';

const MAX_LISTEN_MS = 12000;
const MIN_AUDIO_BYTES = 16000 * 2; // ~1 s of 16 kHz 16-bit mono PCM

export const CallStep: React.FC<CallStepProps> = ({ sessionId, docData, onComplete }) => {
  const [phase, setPhase] = useState<Phase>('intro');
  const [call, setCall] = useState<CallStartResponse | null>(null);
  const [index, setIndex] = useState(0);
  const [callState, setCallState] = useState<CallState>('speaking');
  const [transcript, setTranscript] = useState('');
  const [typed, setTyped] = useState('');
  const [results, setResults] = useState<Record<string, CallAnswerResponse>>({});
  const [summary, setSummary] = useState<CallCompleteResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const sttSupported = speechRecognitionSupported();
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const recogRef = useRef<SpeechRecognitionLike | null>(null);
  const timerRef = useRef<number>(0);
  const transcriptRef = useRef('');
  const typedRef = useRef('');
  const finishingRef = useRef(false);
  const runIdRef = useRef(0);
  const mountedRef = useRef(true);

  const stopCapture = useCallback(() => {
    window.clearTimeout(timerRef.current);
    const rec = recogRef.current;
    recogRef.current = null;
    if (rec) {
      rec.onresult = null;
      rec.onend = null;
      rec.onerror = null;
      try {
        rec.abort();
      } catch {
        /* already stopped */
      }
    }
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
        const text = skipped ? '' : (typedRef.current || transcriptRef.current).trim();
        const res = await submitAnswer(sessionId, q.id, text, wav);
        if (!mountedRef.current || myRun !== runIdRef.current) return;
        setResults((prev) => ({ ...prev, [q.id]: res }));
        setTranscript('');
        setTyped('');
        transcriptRef.current = '';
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
      transcriptRef.current = '';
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
      const Ctor = getSpeechRecognitionCtor();
      if (Ctor) {
        const recog = new Ctor();
        recog.lang = 'en-IN';
        recog.continuous = false;
        recog.interimResults = true;
        recog.onresult = (e) => {
          const { text, isFinal } = readTranscript(e);
          transcriptRef.current = text;
          setTranscript(text);
          if (isFinal) window.setTimeout(() => void finishAnswer(q, false), 600);
        };
        recog.onerror = () => {
          /* onend follows; user can still use Done */
        };
        recog.onend = () => {
          if (recogRef.current === recog && transcriptRef.current) void finishAnswer(q, false);
        };
        recogRef.current = recog;
        try {
          recog.start();
        } catch {
          recogRef.current = null;
        }
      }
      setCallState('listening');
      timerRef.current = window.setTimeout(() => void finishAnswer(q, false), MAX_LISTEN_MS);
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

  const shell = 'flex flex-col items-center w-full max-w-2xl mx-auto py-8 px-6 bg-slate-800/50 border border-indigo-500/30 rounded-3xl';

  if (!sessionId || !docData) {
    return (
      <div className={shell}>
        <AlertCircle className="w-10 h-10 text-amber-400 mb-3" />
        <h2 className="text-2xl font-bold text-white mb-2">AI Verification Call</h2>
        <p className="text-slate-400 text-center">
          Please complete the document step first — the call uses details from your document.
        </p>
      </div>
    );
  }

  if (phase === 'intro' || phase === 'connecting') {
    return (
      <div className={shell}>
        <div className="w-20 h-20 bg-slate-800 rounded-full flex items-center justify-center mb-5 shadow-[0_0_30px_rgba(99,102,241,0.2)]">
          <Phone className="w-10 h-10 text-indigo-400" />
        </div>
        <h2 className="text-2xl font-bold text-white mb-2">AI Verification Call</h2>
        <p className="text-slate-400 text-center mb-6 max-w-md">
          An AI compliance officer will ask you 3 short questions about your document. Answer out loud — your
          voice is checked against your earlier voice sample.
        </p>
        <ul className="w-full text-sm text-slate-300 space-y-2 mb-6 bg-slate-900/60 border border-slate-700 rounded-2xl p-4">
          <li className="flex gap-2"><Mic className="w-4 h-4 mt-0.5 text-indigo-400 shrink-0" /> A microphone is required; allow access when asked.</li>
          <li className="flex gap-2"><Phone className="w-4 h-4 mt-0.5 text-indigo-400 shrink-0" /> Turn your speaker on so you can hear the questions.</li>
          {!sttSupported && (
            <li className="flex gap-2"><AlertCircle className="w-4 h-4 mt-0.5 text-amber-400 shrink-0" /> Your browser has no speech recognition, so you will type your answers while your voice is still recorded.</li>
          )}
        </ul>
        {error && (
          <div className="flex items-center gap-2 text-red-400 bg-red-400/10 p-3 rounded-lg mb-4 w-full">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        )}
        <button
          onClick={handleStart}
          disabled={phase === 'connecting'}
          className="w-full py-3.5 bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-800 disabled:text-slate-500 text-white rounded-xl font-semibold transition-colors"
        >
          {phase === 'connecting' ? 'Connecting…' : 'Start verification call'}
        </button>
      </div>
    );
  }

  if (phase === 'completing') {
    return (
      <div className={shell}>
        <div className="w-10 h-10 border-4 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin mb-4" />
        <p className="text-slate-300">Wrapping up the call…</p>
      </div>
    );
  }

  if (phase === 'summary') {
    return (
      <div className={shell}>
        <h2 className="text-2xl font-bold text-white mb-4">Call complete</h2>
        {error && (
          <div className="flex items-center gap-2 text-red-400 bg-red-400/10 p-3 rounded-lg mb-4 w-full">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        )}
        {summary && (
          <>
            <ConfidenceDial score={summary.call_score} size={120} />
            <p className="text-slate-400 text-sm mt-2 mb-4">
              {summary.correct} of {summary.total} answers correct
              {summary.call_voice_similarity !== null &&
                ` · voice similarity ${(summary.call_voice_similarity * 100).toFixed(0)}%`}
            </p>
            <ul className="w-full space-y-2 mb-6">
              {summary.questions.map((q) => (
                <li key={q.id} className="flex items-center gap-3 p-3 bg-slate-900/60 border border-slate-700 rounded-xl">
                  {q.correct ? (
                    <Check className="w-5 h-5 text-emerald-400 shrink-0" />
                  ) : (
                    <X className="w-5 h-5 text-red-400 shrink-0" />
                  )}
                  <span className="flex-1 text-sm text-slate-200">{q.text}</span>
                  {q.voice_similarity !== null && (
                    <span className="text-xs text-slate-400">{(q.voice_similarity * 100).toFixed(0)}% voice</span>
                  )}
                </li>
              ))}
            </ul>
          </>
        )}
        <button
          onClick={onComplete}
          className="w-full py-3.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-bold transition-colors"
        >
          View verification result
        </button>
      </div>
    );
  }

  // in call
  const total = call?.questions.length ?? 0;
  const q = call?.questions[Math.min(index, total - 1)];
  const orb: OrbState = callState === 'speaking' ? 'speaking' : callState === 'listening' ? 'listening' : 'thinking';
  const status =
    callState === 'speaking' ? 'Agent is speaking…' : callState === 'listening' ? 'Listening — speak now' : 'Checking your answer…';

  return (
    <div className={shell}>
      <p className="text-xs font-semibold text-indigo-300 uppercase tracking-wide mb-2">
        Question {Math.min(index + 1, total)} of {total}
      </p>
      <CallOrb state={orb} />
      <p className="text-sm text-slate-400 mt-2 mb-4">{status}</p>
      {q && <p className="text-xl font-medium text-white text-center mb-4">{q.text}</p>}

      <div className="w-full min-h-[64px] p-4 mb-3 bg-slate-900/60 border border-slate-700 rounded-2xl text-slate-300 text-center italic">
        {transcript || (callState === 'listening' ? (sttSupported ? 'Waiting for your voice…' : '') : '')}
      </div>

      {!sttSupported && callState === 'listening' && (
        <input
          value={typed}
          onChange={(e) => {
            setTyped(e.target.value);
            typedRef.current = e.target.value;
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && q) void finishAnswer(q, false);
          }}
          placeholder="Type your answer"
          className="w-full mb-3 px-4 py-3 bg-slate-900 border border-slate-700 rounded-xl text-white focus:outline-none focus:border-indigo-500"
        />
      )}

      {error && (
        <div className="flex items-center gap-2 text-red-400 bg-red-400/10 p-3 rounded-lg mb-3 w-full">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <p className="text-sm">{error}</p>
        </div>
      )}

      <div className="flex gap-2 w-full mb-4">
        <button
          onClick={() => q && void finishAnswer(q, false)}
          disabled={callState !== 'listening'}
          className="flex-1 py-3 bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-800 disabled:text-slate-500 text-white rounded-xl font-semibold transition-colors"
        >
          Done answering
        </button>
        <button
          onClick={() => void askQuestion(index, false)}
          disabled={callState === 'submitting'}
          className="px-4 py-3 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-white rounded-xl font-semibold flex items-center gap-1"
        >
          <RefreshCw className="w-4 h-4" /> Repeat
        </button>
        <button
          onClick={() => q && void finishAnswer(q, true)}
          disabled={callState === 'submitting'}
          className="px-4 py-3 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-white rounded-xl font-semibold flex items-center gap-1"
        >
          <SkipForward className="w-4 h-4" /> Skip
        </button>
      </div>

      <div className="flex flex-wrap gap-2 justify-center">
        {call?.questions.map((cq, i) => {
          const r = results[cq.id];
          if (!r) return null;
          return (
            <span
              key={cq.id}
              className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold ${
                r.correct ? 'bg-emerald-500/20 text-emerald-300' : 'bg-red-500/20 text-red-300'
              }`}
            >
              {r.correct ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />} Q{i + 1}
              {r.voice_similarity !== null && ` · voice ${(r.voice_similarity * 100).toFixed(0)}%`}
            </span>
          );
        })}
      </div>
    </div>
  );
};
