import React from 'react';
import { ConfidenceDial } from './ConfidenceDial';
import type { VectorBreakdown } from '../lib/sessionApi';

interface Props {
  label: string;
  data: VectorBreakdown | undefined;
  rawLabel: string;
}

export const ScoreCard: React.FC<Props> = ({ label, data, rawLabel }) => {
  const done = data != null && data.score !== null;
  return (
    <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-4 flex flex-col items-center text-center">
      <p className="text-slate-300 text-sm font-medium mb-3">{label}</p>
      {done ? (
        <>
          <ConfidenceDial score={data.score ?? 0} size={72} />
          <p className="text-xs text-slate-400 mt-3">
            {rawLabel}: <span className="text-slate-200">{data.raw !== null ? data.raw.toFixed(2) : '-'}</span>
          </p>
          <p className="text-xs text-slate-500">Weight {Math.round(data.effective_weight * 100)}%</p>
        </>
      ) : (
        <>
          <div className="w-[72px] h-[72px] rounded-full border-4 border-dashed border-slate-700 flex items-center justify-center text-slate-600 text-xl">
            -
          </div>
          <p className="text-xs text-slate-500 mt-3">Not completed</p>
        </>
      )}
    </div>
  );
};
