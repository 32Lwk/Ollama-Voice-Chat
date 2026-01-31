/**
 * VAD Bridge: Web VAD + 16kHz resampling before sending to server.
 * Uses @ricky0123/vad-web which outputs Float32Array at 16kHz.
 */
const TARGET_SAMPLE_RATE = 16000;

/**
 * Resample Float32Array from sourceRate to targetRate using linear interpolation.
 */
function resample(audio, sourceRate, targetRate) {
  if (sourceRate === targetRate) return audio;
  const ratio = sourceRate / targetRate;
  const newLength = Math.floor(audio.length / ratio);
  const result = new Float32Array(newLength);
  for (let i = 0; i < newLength; i++) {
    const srcIdx = i * ratio;
    const idx0 = Math.floor(srcIdx);
    const idx1 = Math.min(idx0 + 1, audio.length - 1);
    const frac = srcIdx - idx0;
    result[i] = audio[idx0] * (1 - frac) + audio[idx1] * frac;
  }
  return result;
}

/**
 * Float32Array to Int16 bytes (for sending to server).
 */
function float32ToInt16Bytes(float32Array) {
  const int16 = new Int16Array(float32Array.length);
  for (let i = 0; i < float32Array.length; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]));
    int16[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  return new Uint8Array(int16.buffer);
}

/**
 * Create MicVAD with onSpeechEnd that resamples and sends audio.
 * @param {Function} onSpeechEndCallback - receives Int16 bytes
 * @param {Function} onSpeechStartCallback - optional, for interrupt (barge-in)
 */
async function createVAD(onSpeechEndCallback, onSpeechStartCallback) {
  if (typeof vad === 'undefined') {
    throw new Error('vad (from @ricky0123/vad-web) not loaded');
  }
  const myVAD = await vad.MicVAD.new({
    onSpeechStart: onSpeechStartCallback || (() => {}),
    onSpeechEnd: async (audio) => {
      const sampleRate = 16000;
      const resampled = resample(audio, sampleRate, TARGET_SAMPLE_RATE);
      const bytes = float32ToInt16Bytes(resampled);
      await onSpeechEndCallback(bytes);
    },
    onVADMisfire: () => {},
  });
  return myVAD;
}

window.VADBridge = { createVAD, resample, float32ToInt16Bytes };
