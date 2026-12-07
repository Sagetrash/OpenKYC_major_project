import { cn } from '../ui/cn';

const SEGMENTS = 24;

export function LevelMeter({ level, active }: { level: number; active: boolean }) {
  const lit = active ? Math.round(Math.sqrt(Math.max(0, Math.min(1, level))) * SEGMENTS) : 0;
  return (
    <div className="flex h-8 items-end gap-[3px]" role="meter" aria-label="Microphone level" aria-valuemin={0} aria-valuemax={1} aria-valuenow={level}>
      {Array.from({ length: SEGMENTS }, (_, i) => (
        <span
          key={i}
          className={cn(
            'flex-1 rounded-sm transition-colors duration-75',
            i < lit ? 'bg-success' : 'bg-surface-2',
          )}
          style={{ height: `${30 + (Math.sin(i * 0.9) + 1) * 35}%` }}
        />
      ))}
    </div>
  );
}
