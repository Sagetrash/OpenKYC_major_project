/**
 * Minimal energy-based voice activity detector on a live mic stream.
 * Fires onSilence once the speaker has talked and then stayed quiet for `silenceMs`.
 * Also reports a 0..1 input level for a mic meter.
 */
export interface SilenceDetector {
  stop: () => void;
}

interface Options {
  onSilence: () => void;
  onLevel?: (level: number) => void;
  speechThreshold?: number; // RMS above this counts as speech
  silenceThreshold?: number; // RMS below this counts as silence
  minSpeechMs?: number; // speech needed before silence can end the answer
  silenceMs?: number;
}

export function createSilenceDetector(stream: MediaStream, opts: Options): SilenceDetector {
  const {
    onSilence,
    onLevel,
    speechThreshold = 0.03,
    silenceThreshold = 0.015,
    minSpeechMs = 400,
    silenceMs = 1500,
  } = opts;
  const ctx = new AudioContext();
  const source = ctx.createMediaStreamSource(stream);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  source.connect(analyser);
  const buf = new Float32Array(analyser.fftSize);

  let speechMs = 0;
  let quietMs = 0;
  let last = performance.now();
  let raf = 0;
  let fired = false;

  const tick = () => {
    const now = performance.now();
    const dt = now - last;
    last = now;
    analyser.getFloatTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
    const rms = Math.sqrt(sum / buf.length);
    onLevel?.(Math.min(1, rms / 0.15));

    if (rms > speechThreshold) {
      speechMs += dt;
      quietMs = 0;
    } else if (rms < silenceThreshold) {
      quietMs += dt;
    }
    if (!fired && speechMs >= minSpeechMs && quietMs >= silenceMs) {
      fired = true;
      onSilence();
      return;
    }
    raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);

  return {
    stop: () => {
      cancelAnimationFrame(raf);
      source.disconnect();
      void ctx.close().catch(() => {});
    },
  };
}
