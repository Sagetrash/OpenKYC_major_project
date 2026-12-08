import React, { useId } from 'react';

/** Oval face guide with dimmed surround and corner brackets, sized to its 4:3 parent. */
export const FaceGuide: React.FC = () => {
  const id = useId();
  const b = 'absolute size-6 border-white/70';
  return (
    <>
      <svg className="pointer-events-none absolute inset-0 h-full w-full" viewBox="0 0 400 300" preserveAspectRatio="xMidYMid slice" aria-hidden>
        <defs>
          <mask id={id}>
            <rect width="400" height="300" fill="white" />
            <ellipse cx="200" cy="148" rx="82" ry="108" fill="black" />
          </mask>
        </defs>
        <rect width="400" height="300" fill="rgb(7 11 20 / 0.6)" mask={`url(#${id})`} />
        <ellipse cx="200" cy="148" rx="82" ry="108" fill="none" stroke="rgb(230 234 242 / 0.8)" strokeWidth="1.5" strokeDasharray="5 5" />
      </svg>
      <span className={`${b} left-3 top-3 rounded-tl-md border-l-2 border-t-2`} />
      <span className={`${b} right-3 top-3 rounded-tr-md border-r-2 border-t-2`} />
      <span className={`${b} bottom-3 left-3 rounded-bl-md border-b-2 border-l-2`} />
      <span className={`${b} bottom-3 right-3 rounded-br-md border-b-2 border-r-2`} />
    </>
  );
};
