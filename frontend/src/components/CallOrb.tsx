import React from 'react';

export type OrbState = 'idle' | 'speaking' | 'listening' | 'thinking';

export const CallOrb: React.FC<{ state: OrbState }> = ({ state }) => {
  const ring = state === 'listening' ? 'border-emerald-400/50' : 'border-indigo-400/50';
  const core =
    state === 'listening'
      ? 'from-emerald-400 to-teal-600 shadow-[0_0_60px_rgba(16,185,129,0.5)]'
      : 'from-indigo-400 to-violet-600 shadow-[0_0_60px_rgba(99,102,241,0.5)]';
  return (
    <div className="relative w-40 h-40 flex items-center justify-center">
      {(state === 'listening' || state === 'speaking') && (
        <>
          <span className={`absolute inset-0 rounded-full border-2 ${ring} animate-ping`} />
          <span
            className={`absolute inset-3 rounded-full border ${ring} animate-ping`}
            style={{ animationDelay: '0.4s' }}
          />
        </>
      )}
      <div
        className={`w-28 h-28 rounded-full bg-gradient-to-br ${core} ${
          state === 'speaking' ? 'animate-pulse scale-110' : state === 'thinking' ? 'animate-pulse' : ''
        } transition-transform duration-300`}
      />
    </div>
  );
};
