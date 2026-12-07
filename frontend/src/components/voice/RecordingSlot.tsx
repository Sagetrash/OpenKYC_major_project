import { useEffect, useState, type RefObject } from 'react';
import { Mic, RefreshCw, Square } from 'lucide-react';
import { Badge, Button, Card, CardBody } from '../ui';
import { cn } from '../ui/cn';

interface RecordingSlotProps {
  title: string;
  hint: string;
  isRecording: boolean;
  url: string | null;
  disabled?: boolean;
  canvasRef: RefObject<HTMLCanvasElement | null>;
  onRecord: () => void;
  onStop: () => void;
}

const fmt = (ms: number) => {
  const s = Math.floor(ms / 1000);
  const tenths = Math.floor((ms % 1000) / 100);
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}.${tenths}`;
};

export function RecordingSlot({
  title,
  hint,
  isRecording,
  url,
  disabled,
  canvasRef,
  onRecord,
  onStop,
}: RecordingSlotProps) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    if (!isRecording) return;
    const t0 = Date.now();
    const id = window.setInterval(() => setElapsed(Date.now() - t0), 100);
    return () => window.clearInterval(id);
  }, [isRecording]);

  const handleRecord = () => {
    setElapsed(0);
    onRecord();
  };

  return (
    <Card className={cn('transition-colors', isRecording && 'border-danger/40')}>
      <CardBody className="space-y-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-ink">{title}</h3>
            <p className="mt-0.5 text-xs text-ink-muted">{hint}</p>
          </div>
          {isRecording ? (
            <Badge tone="danger">
              <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-danger" />
              Recording
            </Badge>
          ) : url ? (
            <Badge tone="success" dot>
              Recorded
            </Badge>
          ) : (
            <Badge tone="neutral" dot>
              Not recorded
            </Badge>
          )}
        </div>

        <div className="relative h-16 overflow-hidden rounded-lg border border-line bg-surface-2">
          <canvas
            ref={canvasRef}
            width={480}
            height={64}
            className={cn('h-full w-full', !isRecording && 'invisible')}
          />
          {!isRecording && (
            <div aria-hidden className="absolute inset-x-4 top-1/2 h-px bg-line" />
          )}
        </div>

        <div className="flex items-center justify-between">
          <span className={cn('font-mono text-sm tabular', isRecording ? 'text-ink' : 'text-ink-faint')}>
            {fmt(elapsed)}
          </span>
          {isRecording ? (
            <Button variant="danger" size="sm" icon={<Square className="size-3.5" />} onClick={onStop}>
              Stop
            </Button>
          ) : url ? (
            <Button
              variant="secondary"
              size="sm"
              icon={<RefreshCw className="size-3.5" />}
              onClick={handleRecord}
              disabled={disabled}
            >
              Re-record
            </Button>
          ) : (
            <Button size="sm" icon={<Mic className="size-3.5" />} onClick={handleRecord} disabled={disabled}>
              Record
            </Button>
          )}
        </div>

        {url && !isRecording && <audio controls src={url} className="h-9 w-full" />}
      </CardBody>
    </Card>
  );
}
