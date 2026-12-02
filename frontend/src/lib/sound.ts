"use client";

let audioCtx: AudioContext | null = null;

function getCtx(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctx) return null;
  if (!audioCtx) audioCtx = new Ctx();
  if (audioCtx.state === "suspended") {
    audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

function playTone(
  freq: number,
  duration: number,
  type: OscillatorType = "sine",
  gainLevel = 0.06,
  delay = 0
): void {
  const ctx = getCtx();
  if (!ctx) return;
  const now = ctx.currentTime + delay;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(gainLevel, now + 0.015);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration + 0.02);
}

export const soundFx = {
  pop(enabled: boolean) {
    if (!enabled) return;
    playTone(540, 0.09, "triangle", 0.07);
  },
  diceTick(enabled: boolean, stepIdx = 0) {
    if (!enabled) return;
    playTone(360 + (stepIdx % 5) * 45, 0.05, "square", 0.025);
  },
  sleep(enabled: boolean) {
    if (!enabled) return;
    playTone(330, 0.14, "sine", 0.05, 0);
    playTone(240, 0.2, "sine", 0.04, 0.09);
  },
  wake(enabled: boolean) {
    if (!enabled) return;
    playTone(392, 0.1, "triangle", 0.06, 0);
    playTone(587, 0.14, "triangle", 0.06, 0.07);
  },
  win(enabled: boolean) {
    if (!enabled) return;
    playTone(523.25, 0.12, "triangle", 0.07, 0);
    playTone(659.25, 0.12, "triangle", 0.07, 0.08);
    playTone(783.99, 0.22, "triangle", 0.08, 0.16);
  },
  miss(enabled: boolean) {
    if (!enabled) return;
    playTone(280, 0.14, "sawtooth", 0.03, 0);
    playTone(220, 0.18, "sawtooth", 0.025, 0.1);
  },
};
