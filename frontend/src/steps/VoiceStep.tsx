import React, { useState, useRef, useEffect } from 'react';
import type { VoiceVerifyResponse } from '../types';
import { apiUrl } from '../lib/api';
import { blobTo16kWav } from '../lib/audio';
import { ArrowRight, Play, RotateCcw } from 'lucide-react';
import { Alert, Button, Card, CardBody, SectionTitle } from '../components/ui';
import { RecordingSlot } from '../components/voice/RecordingSlot';
import { SimilarityMeter } from '../components/voice/SimilarityMeter';

interface VoiceStepProps {
  sessionId: string | null;
  onComplete: (score: number) => void;
}

type Phase = 'enroll' | 'verify';

const ENROLL_PHRASE = 'My voice is my password, and I am verifying my identity today';

export const VoiceStep: React.FC<VoiceStepProps> = ({ sessionId, onComplete }) => {
  const [enrollUrl, setEnrollUrl] = useState<string | null>(null);
  const [verifyUrl, setVerifyUrl] = useState<string | null>(null);
  const [recording, setRecording] = useState<Phase | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [result, setResult] = useState<VoiceVerifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const enrollBlob = useRef<Blob | null>(null);
  const verifyBlob = useRef<Blob | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const rafRef = useRef<number>(0);
  const enrollCanvasRef = useRef<HTMLCanvasElement>(null);
  const verifyCanvasRef = useRef<HTMLCanvasElement>(null);
  const phaseRef = useRef<Phase>('enroll');
  // wav cache avoids re-decode on re-verify
  const enrollWav = useRef<Blob | null>(null);
  const verifyWav = useRef<Blob | null>(null);

  const stopTracks = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
  };

  useEffect(() => {
    return () => {
      cancelAnimationFrame(rafRef.current);
      stopTracks();
      audioCtxRef.current?.close().catch(() => {});
      if (enrollUrl) URL.revokeObjectURL(enrollUrl);
      if (verifyUrl) URL.revokeObjectURL(verifyUrl);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const drawWave = () => {
    const canvas = (phaseRef.current === 'enroll' ? enrollCanvasRef : verifyCanvasRef).current;
    const analyser = analyserRef.current;
    if (!canvas || !analyser) return;
    const ctx2d = canvas.getContext('2d');
    if (!ctx2d) return;
    const data = new Uint8Array(analyser.fftSize);
    const draw = () => {
      rafRef.current = requestAnimationFrame(draw);
      analyser.getByteTimeDomainData(data);
      const { width, height } = canvas;
      const css = getComputedStyle(document.documentElement);
      ctx2d.fillStyle = css.getPropertyValue('--color-surface-2').trim() || '#131c2f';
      ctx2d.fillRect(0, 0, width, height);
      ctx2d.lineWidth = 2;
      ctx2d.strokeStyle = css.getPropertyValue('--color-accent').trim() || '#6366f1';
      ctx2d.beginPath();
      const step = width / data.length;
      for (let i = 0; i < data.length; i++) {
        const y = ((data[i] - 128) / 128) * (height / 2) + height / 2;
        if (i === 0) ctx2d.moveTo(0, y);
        else ctx2d.lineTo(i * step, y);
      }
      ctx2d.stroke();
    };
    draw();
  };

  const startRecording = async (phase: Phase) => {
    setError(null);
    setResult(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      phaseRef.current = phase;
      chunksRef.current = [];
      const rec = new MediaRecorder(stream);
      recorderRef.current = rec;
      rec.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      rec.onstop = () => {
        cancelAnimationFrame(rafRef.current);
        const blob = new Blob(chunksRef.current, { type: rec.mimeType || 'audio/webm' });
        const url = URL.createObjectURL(blob);
        if (phaseRef.current === 'enroll') {
          enrollBlob.current = blob;
          enrollWav.current = null;
          setEnrollUrl((prev) => {
            if (prev) URL.revokeObjectURL(prev);
            return url;
          });
        } else {
          verifyBlob.current = blob;
          verifyWav.current = null;
          setVerifyUrl((prev) => {
            if (prev) URL.revokeObjectURL(prev);
            return url;
          });
        }
        stopTracks();
        setRecording(null);
      };
      // live waveform
      const actx = new AudioContext();
      audioCtxRef.current = actx;
      const src = actx.createMediaStreamSource(stream);
      const analyser = actx.createAnalyser();
      analyser.fftSize = 2048;
      src.connect(analyser);
      analyserRef.current = analyser;
      setRecording(phase);
      drawWave();
      rec.start();
    } catch {
      setError('Microphone unavailable — please allow mic permission and try again.');
    }
  };

  const stopRecording = () => {
    recorderRef.current?.stop();
  };

  const resetAll = () => {
    enrollBlob.current = null;
    verifyBlob.current = null;
    enrollWav.current = null;
    verifyWav.current = null;
    setEnrollUrl((p) => {
      if (p) URL.revokeObjectURL(p);
      return null;
    });
    setVerifyUrl((p) => {
      if (p) URL.revokeObjectURL(p);
      return null;
    });
    setResult(null);
    setError(null);
  };

  const handleVerify = async () => {
    if (!enrollBlob.current || !verifyBlob.current) return;
    setIsVerifying(true);
    setError(null);
    try {
      // Backend soundfile reads WAV only — convert webm in-browser, zero server deps.
      if (!enrollWav.current) enrollWav.current = await blobTo16kWav(enrollBlob.current);
      if (!verifyWav.current) verifyWav.current = await blobTo16kWav(verifyBlob.current);
      const fd = new FormData();
      fd.append('enroll_file', enrollWav.current, 'enroll.wav');
      fd.append('verify_file', verifyWav.current, 'verify.wav');
      if (sessionId) fd.append('session_id', sessionId);
      const res = await fetch(apiUrl('/api/v1/voice/verify'), { method: 'POST', body: fd });
      if (!res.ok) {
        const errData = await res.json().catch(() => null);
        throw new Error(errData?.detail || 'Verification failed.');
      }
      const data: VoiceVerifyResponse = await res.json();
      if (data.error) throw new Error(data.error);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error');
    } finally {
      setIsVerifying(false);
    }
  };

  const score = result ? Math.max(0, Math.min(1, result.similarity)) * 100 : 0;

  return (
    <div className="w-full space-y-6">
      <SectionTitle
        eyebrow="Step 3 of 5"
        title="Voice biometrics"
        description="Record the same phrase twice. The two samples are compared using speaker embeddings."
      />

      <figure className="rounded-xl border border-line border-l-2 border-l-accent bg-surface px-6 py-5">
        <figcaption className="mb-2 text-xs font-medium uppercase tracking-[0.14em] text-ink-muted">
          Please read aloud
        </figcaption>
        <blockquote className="text-xl font-medium leading-snug text-ink md:text-2xl">
          &ldquo;{ENROLL_PHRASE}&rdquo;
        </blockquote>
      </figure>

      <div className="grid gap-4 md:grid-cols-2">
        <RecordingSlot
          title="1 · Enrollment sample"
          hint="Read the phrase naturally."
          isRecording={recording === 'enroll'}
          url={enrollUrl}
          disabled={(recording !== null && recording !== 'enroll') || isVerifying}
          canvasRef={enrollCanvasRef}
          onRecord={() => startRecording('enroll')}
          onStop={stopRecording}
        />
        <RecordingSlot
          title="2 · Verification sample"
          hint="Read the same phrase again."
          isRecording={recording === 'verify'}
          url={verifyUrl}
          disabled={(recording !== null && recording !== 'verify') || isVerifying}
          canvasRef={verifyCanvasRef}
          onRecord={() => startRecording('verify')}
          onStop={stopRecording}
        />
      </div>

      {error && <Alert tone="danger">{error}</Alert>}

      {result && (
        <Card>
          <CardBody>
            <SimilarityMeter similarity={result.similarity} match={Boolean(result.match)} />
          </CardBody>
        </Card>
      )}

      <div className="flex items-center justify-between gap-3 border-t border-line pt-5">
        {!result ? (
          <>
            <Button
              variant="secondary"
              onClick={resetAll}
              disabled={isVerifying || (!enrollUrl && !verifyUrl)}
              icon={<RotateCcw className="size-4" />}
            >
              Start over
            </Button>
            <Button
              onClick={handleVerify}
              disabled={!enrollUrl || !verifyUrl || recording !== null}
              loading={isVerifying}
              icon={<Play className="size-4" />}
            >
              {isVerifying ? 'Verifying…' : 'Verify voice'}
            </Button>
          </>
        ) : (
          <>
            <Button variant="secondary" onClick={resetAll} icon={<RotateCcw className="size-4" />}>
              Record again
            </Button>
            <Button onClick={() => onComplete(score)} disabled={!result.match} iconRight={<ArrowRight className="size-4" />}>
              Continue to AI call
            </Button>
          </>
        )}
      </div>
    </div>
  );
};
