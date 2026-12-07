// Minimal typings + helpers for browser speech APIs (SpeechRecognition / speechSynthesis).

interface SpeechAlternativeLike {
  transcript: string;
}
interface SpeechResultLike {
  readonly isFinal: boolean;
  readonly length: number;
  [index: number]: SpeechAlternativeLike;
}
interface SpeechResultListLike {
  readonly length: number;
  [index: number]: SpeechResultLike;
}
export interface SpeechRecognitionEventLike {
  results: SpeechResultListLike;
}
export interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((e: SpeechRecognitionEventLike) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error?: string }) => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}
type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

interface SpeechWindow {
  SpeechRecognition?: SpeechRecognitionCtor;
  webkitSpeechRecognition?: SpeechRecognitionCtor;
}

export function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === 'undefined') return null;
  const w = window as unknown as SpeechWindow;
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export const speechRecognitionSupported = (): boolean => getSpeechRecognitionCtor() !== null;

/** Concatenate every result into one transcript, flagging whether the last one is final. */
export function readTranscript(e: SpeechRecognitionEventLike): { text: string; isFinal: boolean } {
  let text = '';
  let isFinal = false;
  for (let i = 0; i < e.results.length; i++) {
    const r = e.results[i];
    text += ` ${r[0]?.transcript ?? ''}`;
    isFinal = r.isFinal;
  }
  return { text: text.trim(), isFinal };
}

function pickVoice(): SpeechSynthesisVoice | undefined {
  const voices = window.speechSynthesis.getVoices();
  return (
    voices.find((v) => v.lang === 'en-IN') ??
    voices.find((v) => v.lang.startsWith('en') && /female|google|samantha|zira/i.test(v.name)) ??
    voices.find((v) => v.lang.startsWith('en'))
  );
}

/** Speak text; resolves when finished (or after a safety timeout). Resolves immediately if unsupported. */
export function speak(text: string): Promise<void> {
  return new Promise((resolve) => {
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      resolve();
      return;
    }
    const synth = window.speechSynthesis;
    synth.cancel();
    const u = new SpeechSynthesisUtterance(text);
    const v = pickVoice();
    if (v) u.voice = v;
    u.lang = v?.lang ?? 'en-US';
    u.rate = 1;
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      window.clearTimeout(timer);
      resolve();
    };
    const timer = window.setTimeout(finish, Math.max(5000, text.length * 120));
    u.onend = finish;
    u.onerror = finish;
    synth.speak(u);
  });
}

export function cancelSpeech(): void {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) window.speechSynthesis.cancel();
}
