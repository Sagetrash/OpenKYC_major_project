// Helpers for browser speech synthesis (speechSynthesis). Speech recognition is done server-side (Whisper).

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
