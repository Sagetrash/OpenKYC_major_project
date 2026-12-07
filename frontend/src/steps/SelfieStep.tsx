import React, { useState, useRef, useEffect } from 'react';
import type { FaceVerifyResponse } from '../types';
import { apiUrl } from '../lib/api';
import { ArrowRight, Camera, RefreshCw, ScanFace } from 'lucide-react';
import { Alert, Badge, Button, Card, CardBody, SectionTitle } from '../components/ui';
import { FaceGuide } from '../components/selfie/FaceGuide';
import { SimilarityMeter } from '../components/selfie/SimilarityMeter';

interface SelfieStepProps {
  idFile: File | null;
  /** Base64 JPEG of the portrait cropped from the ID (shown in the comparison). */
  portrait?: string | null;
  sessionId: string | null;
  onComplete: (score: number) => void;
}

export const SelfieStep: React.FC<SelfieStepProps> = ({ idFile, portrait, sessionId, onComplete }) => {
  const [isCameraOn, setIsCameraOn] = useState(false);
  const [selfieFile, setSelfieFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [isVerifying, setIsVerifying] = useState(false);
  const [result, setResult] = useState<FaceVerifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [idUrl, setIdUrl] = useState<string | null>(null);

  // Object URL of the ID image for the side-by-side comparison
  useEffect(() => {
    if (!idFile) return;
    const url = URL.createObjectURL(idFile);
    const raf = requestAnimationFrame(() => setIdUrl(url));
    return () => {
      cancelAnimationFrame(raf);
      URL.revokeObjectURL(url);
    };
  }, [idFile]);

  // Stop camera tracks on unmount
  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  // Attach stream once the <video> element has rendered
  useEffect(() => {
    if (isCameraOn && videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(() => {});
    }
  }, [isCameraOn]);
  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setIsCameraOn(false);
  };

  // --- wiring: live camera stream from the person's device ---
  const startCamera = async () => {
    setError(null);
    setResult(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user' },
        audio: false,
      });
      streamRef.current = stream;
      setIsCameraOn(true);
    } catch {
      setError('Camera unavailable — please allow camera permission and try again.');
    }
  };

  // --- wiring: grab one frame from the live stream ---
  const captureFrame = () => {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0) {
      setError('Camera not ready yet — wait a second and retry.');
      return;
    }
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d')?.drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setError('Capture failed — please retry.');
          return;
        }
        const file = new File([blob], 'selfie.jpg', { type: 'image/jpeg' });
        setSelfieFile(file);
        setPreview(URL.createObjectURL(blob));
        stopCamera();
      },
      'image/jpeg',
      0.92,
    );
  };

  const retake = () => {
    setSelfieFile(null);
    setPreview(null);
    setResult(null);
    setError(null);
    startCamera();
  };

  // --- wiring: POST id_file + selfie_file, must match face.py param names ---
  const handleVerify = async () => {
    if (!idFile) {
      setError('ID file missing — go back to step 1.');
      return;
    }
    if (!selfieFile) return;
    setIsVerifying(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('id_file', idFile);
      fd.append('selfie_file', selfieFile);
      if (sessionId) fd.append('session_id', sessionId);
      const res = await fetch(apiUrl('/api/v1/face/verify'), { method: 'POST', body: fd });
      if (!res.ok) {
        const errData = await res.json().catch(() => null);
        throw new Error(errData?.detail || 'Verification failed.');
      }
      const data: FaceVerifyResponse = await res.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error');
    } finally {
      setIsVerifying(false);
    }
  };

  if (!idFile) {
    return (
      <div className="w-full">
        <Alert tone="warning">ID file missing — please complete step 1 first.</Alert>
      </div>
    );
  }

  const score = result ? result.similarity * 100 : 0;

  return (
    <div className="w-full space-y-6">
      <SectionTitle
        eyebrow="Step 2 of 5"
        title="Selfie verification"
        description="Take a live selfie. We compare it against the portrait on your ID."
      />

      <Card>
        <CardBody className="p-5">
          {result ? (
            <div className="grid gap-6 md:grid-cols-2">
              <div className="grid grid-cols-2 gap-3">
                <figure className="space-y-2">
                  <div className="aspect-[3/4] overflow-hidden rounded-xl border border-line bg-canvas">
                    {portrait ? (
                      <img src={`data:image/jpeg;base64,${portrait}`} alt="Portrait from ID" className="h-full w-full object-cover" />
                    ) : (
                      idUrl && <img src={idUrl} alt="ID document" className="h-full w-full object-cover" />
                    )}
                  </div>
                  <figcaption className="text-center text-xs text-ink-muted">ID portrait</figcaption>
                </figure>
                <figure className="space-y-2">
                  <div className="aspect-[3/4] overflow-hidden rounded-xl border border-line bg-canvas">
                    {preview && <img src={preview} alt="Live selfie" className="h-full w-full -scale-x-100 object-cover" />}
                  </div>
                  <figcaption className="text-center text-xs text-ink-muted">Live selfie</figcaption>
                </figure>
              </div>
              <div className="flex flex-col justify-center">
                <SimilarityMeter similarity={result.similarity} match={result.match} />
                {result.error && (
                  <Alert tone="warning" className="mt-4">
                    {result.error}
                  </Alert>
                )}
              </div>
            </div>
          ) : (
            <div className="relative mx-auto aspect-[4/3] w-full max-w-2xl overflow-hidden rounded-2xl border border-line bg-canvas">
              {preview ? (
                <img src={preview} alt="Captured selfie" className="h-full w-full -scale-x-100 object-cover" />
              ) : isCameraOn ? (
                <video ref={videoRef} autoPlay playsInline muted className="h-full w-full -scale-x-100 object-cover" />
              ) : (
                <div className="flex h-full flex-col items-center justify-center gap-2 text-ink-faint">
                  <ScanFace className="size-10" />
                  <span className="text-sm">Camera off</span>
                </div>
              )}
              {isCameraOn && !preview && (
                <>
                  <FaceGuide />
                  <Badge tone="success" dot className="absolute right-4 top-4 bg-canvas/70 backdrop-blur">
                    Camera on
                  </Badge>
                  <p className="absolute inset-x-0 bottom-4 text-center text-xs text-ink/80">Centre your face in the oval</p>
                </>
              )}
              {isVerifying && (
                <div className="absolute inset-0 flex items-center justify-center gap-2 bg-canvas/75 text-sm text-ink-muted backdrop-blur-sm">
                  <span className="size-4 animate-spin rounded-full border-2 border-accent/30 border-t-accent" />
                  Comparing faces…
                </div>
              )}
            </div>
          )}
        </CardBody>
      </Card>

      {error && <Alert tone="danger">{error}</Alert>}

      <div className="flex items-center justify-between gap-3">
        <div>
          {(preview || result) && (
            <Button variant="secondary" icon={<RefreshCw className="size-4" />} onClick={retake} disabled={isVerifying}>
              Retake
            </Button>
          )}
        </div>
        {result ? (
          <Button iconRight={<ArrowRight className="size-4" />} onClick={() => onComplete(score)} disabled={!result.match}>
            Continue to voice
          </Button>
        ) : preview ? (
          <Button onClick={handleVerify} loading={isVerifying} disabled={!selfieFile}>
            {isVerifying ? 'Verifying' : 'Verify face'}
          </Button>
        ) : isCameraOn ? (
          <Button size="lg" icon={<Camera className="size-4" />} onClick={captureFrame}>
            Capture selfie
          </Button>
        ) : (
          <Button icon={<Camera className="size-4" />} onClick={startCamera}>
            Start camera
          </Button>
        )}
      </div>
    </div>
  );
};
