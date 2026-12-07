import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertTriangle, CheckCircle2, ChevronDown, Download, Loader2, RotateCcw, ShieldAlert, ShieldCheck, ShieldX,
} from 'lucide-react';
import { ConfidenceDial } from '../components/ConfidenceDial';
import { ScoreCard } from '../components/ScoreCard';
import { AuditTimeline } from '../components/AuditTimeline';
import { finalizeSession, getBreakdown } from '../lib/sessionApi';
import type { Decision, SessionDetail } from '../types';

interface ResultStepProps {
  sessionId: string | null;
  onReset: () => void;
}

const BANNER: Record<Decision, { label: string; sub: string; Icon: typeof ShieldCheck; text: string; border: string; glow: string; bg: string }> = {
  approved: {
    label: 'APPROVED', sub: 'Identity verified successfully', Icon: ShieldCheck,
    text: 'text-emerald-400', border: 'border-emerald-500', glow: 'shadow-[0_0_60px_rgba(16,185,129,0.35)]', bg: 'bg-emerald-500/10',
  },
  manual_review: {
    label: 'MANUAL REVIEW', sub: 'A reviewer needs to confirm this verification', Icon: ShieldAlert,
    text: 'text-amber-400', border: 'border-amber-500', glow: 'shadow-[0_0_60px_rgba(245,158,11,0.35)]', bg: 'bg-amber-500/10',
  },
  rejected: {
    label: 'REJECTED', sub: 'We could not verify this identity', Icon: ShieldX,
    text: 'text-rose-400', border: 'border-rose-500', glow: 'shadow-[0_0_60px_rgba(244,63,94,0.35)]', bg: 'bg-rose-500/10',
  },
};

const isPositive = (r: string) => /matches|passed|within|read with|scored/i.test(r) && !/not|does not|low/i.test(r);

export const ResultStep: React.FC<ResultStepProps> = ({ sessionId, onReset }) => {
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showAudit, setShowAudit] = useState(false);
  const startedFor = useRef<string | null>(null);

  const run = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      setSession(await finalizeSession(id));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to finalize verification');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!sessionId || startedFor.current === sessionId) return;
    startedFor.current = sessionId;
    void run(sessionId);
  }, [sessionId, run]);

  const download = () => {
    if (!session) return;
    const blob = new Blob([JSON.stringify(session, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `openkyc-report-${session.id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!sessionId) {
    return (
      <div className="flex flex-col items-center w-full max-w-md mx-auto text-center animate-fade-up">
        <AlertTriangle className="w-12 h-12 text-amber-400 mb-4" />
        <p className="text-slate-300 mb-6">No verification session found. Please start a new verification.</p>
        <button onClick={onReset} className="py-3 px-8 bg-indigo-600 hover:bg-indigo-500 text-white rounded-full font-medium">
          Start new verification
        </button>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center w-full max-w-md mx-auto text-center animate-fade-up">
        <ShieldX className="w-12 h-12 text-rose-400 mb-4" />
        <p className="text-white font-semibold mb-1">Could not complete verification</p>
        <p className="text-slate-400 text-sm mb-6">{error}</p>
        <div className="flex gap-3">
          <button onClick={() => void run(sessionId)} className="py-3 px-6 bg-indigo-600 hover:bg-indigo-500 text-white rounded-full font-medium">
            Retry
          </button>
          <button onClick={onReset} className="py-3 px-6 bg-slate-800 hover:bg-slate-700 text-white rounded-full font-medium border border-slate-700">
            Start over
          </button>
        </div>
      </div>
    );
  }

  if (loading || !session) {
    return (
      <div className="flex flex-col items-center w-full max-w-md mx-auto text-center animate-fade-up py-16">
        <Loader2 className="w-12 h-12 text-indigo-400 animate-spin mb-4" />
        <p className="text-white font-semibold">Running decision engine…</p>
        <p className="text-slate-400 text-sm mt-1">Combining document, face, voice and call signals</p>
      </div>
    );
  }

  const decision: Decision = session.decision ?? 'rejected';
  const b = BANNER[decision];
  const bd = getBreakdown(session);
  const score = session.final_score ?? 0;

  return (
    <div className="flex flex-col items-center w-full max-w-3xl mx-auto animate-fade-up">
      <div className={`w-full rounded-2xl border ${b.border} ${b.bg} ${b.glow} p-6 mb-6 flex items-center gap-6`}>
        <div className={`w-20 h-20 shrink-0 rounded-full bg-slate-900 border-4 ${b.border} flex items-center justify-center`}>
          <b.Icon className={`w-10 h-10 ${b.text}`} />
        </div>
        <div className="flex-1 min-w-0">
          <h2 className={`text-2xl sm:text-3xl font-extrabold ${b.text}`}>{b.label}</h2>
          <p className="text-slate-400 text-sm mt-1">{b.sub}</p>
        </div>
        <div className="flex flex-col items-center">
          <ConfidenceDial score={score} size={88} />
          <span className="text-xs text-slate-400 mt-1">Final score</span>
        </div>
      </div>

      {bd && (
        <div className="w-full grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3 mb-6">
          <ScoreCard label="Document" data={bd.document} rawLabel="Confidence" />
          <ScoreCard label="Face" data={bd.face} rawLabel="Similarity" />
          <ScoreCard label="Liveness" data={bd.liveness} rawLabel="Score" />
          <ScoreCard label="Voice" data={bd.voice} rawLabel="Similarity" />
          <ScoreCard label="AI Call" data={bd.call} rawLabel="Score" />
        </div>
      )}

      {session.decision_reasons && session.decision_reasons.length > 0 && (
        <div className="w-full bg-slate-800/80 border border-slate-700 rounded-2xl p-6 mb-6">
          <h3 className="text-lg font-bold text-white mb-4">Why this decision</h3>
          <ul className="space-y-2.5">
            {session.decision_reasons.map((r) => (
              <li key={r} className="flex items-start gap-2.5 text-sm text-slate-300">
                {isPositive(r)
                  ? <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0 text-emerald-400" />
                  : <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" />}
                {r}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="w-full bg-slate-800/80 border border-slate-700 rounded-2xl mb-6">
        <button
          onClick={() => setShowAudit((v) => !v)}
          className="w-full flex items-center justify-between p-6 text-left"
          aria-expanded={showAudit}
        >
          <span className="text-lg font-bold text-white">Audit trail ({session.events.length})</span>
          <ChevronDown className={`w-5 h-5 text-slate-400 transition-transform ${showAudit ? 'rotate-180' : ''}`} />
        </button>
        {showAudit && (
          <div className="px-6 pb-6">
            <AuditTimeline events={session.events} />
          </div>
        )}
      </div>

      <p className="text-xs text-slate-500 text-center mb-6 max-w-md">
        Identity data and voiceprint were erased from the server after this decision; only scores are retained.
        <span className="block mt-1 font-mono">Session {session.id.slice(0, 8)}</span>
      </p>

      <div className="flex flex-wrap justify-center gap-3">
        <button
          onClick={onReset}
          className="py-3 px-8 bg-indigo-600 hover:bg-indigo-500 text-white rounded-full font-medium transition-colors flex items-center gap-2"
        >
          <RotateCcw className="w-4 h-4" />
          Start new verification
        </button>
        <button
          onClick={download}
          className="py-3 px-8 bg-slate-800 hover:bg-slate-700 text-white rounded-full font-medium transition-colors flex items-center gap-2 border border-slate-700"
        >
          <Download className="w-4 h-4" />
          Download report (JSON)
        </button>
      </div>
    </div>
  );
};
