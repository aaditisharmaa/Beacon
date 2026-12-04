/**
 * Feature 4: Sound notifications on tone escalation
 * Uses Web Audio API to play simple beep tones
 */

const audioCtx = typeof AudioContext !== "undefined" ? new AudioContext() : null;

export function playToneSound(tone) {
  if (!audioCtx) return;

  const freq = tone === "friendly" ? 440 : tone === "nudging" ? 523 : 659; // A4, C5, E5
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();

  osc.connect(gain);
  gain.connect(audioCtx.destination);

  osc.frequency.value = freq;
  osc.type = "sine";

  gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.3);

  osc.start(audioCtx.currentTime);
  osc.stop(audioCtx.currentTime + 0.3);
}
