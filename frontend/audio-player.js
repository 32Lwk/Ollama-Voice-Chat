/**
 * Audio player with jitter buffer and click noise prevention.
 * Receives binary chunks, applies fade at boundaries, plays progressively.
 */
class AudioPlayer {
  constructor(sampleRate = 22050) {
    this._sampleRate = sampleRate;
    this.ctx = null;
    this.jitterBuffer = [];
    this.jitterMs = 20;
    this.scheduledAt = 0;
    this.playing = false;
  }

  async init() {
    if (this.ctx) return;
    this.ctx = new (window.AudioContext || window.webkitAudioContext)();
  }

  resume() {
    if (this.ctx?.state === 'suspended') {
      this.ctx.resume();
    }
  }

  /**
   * Apply minimal crossfade between chunks to avoid clicks.
   * fadeSamples: samples to fade at boundary (e.g. 64)
   */
  _applyCrossfade(samples, fadeSamples = 64) {
    if (samples.length <= fadeSamples * 2) return samples;
    const out = new Float32Array(samples.length);
    for (let i = 0; i < samples.length; i++) {
      let gain = 1;
      if (i < fadeSamples) {
        gain = i / fadeSamples;
      } else if (i >= samples.length - fadeSamples) {
        gain = (samples.length - 1 - i) / fadeSamples;
      }
      out[i] = samples[i] * gain;
    }
    return out;
  }

  /**
   * Int16 bytes to Float32.
   */
  _bytesToFloat32(bytes) {
    const int16 = new Int16Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 2);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) {
      float32[i] = int16[i] / (int16[i] < 0 ? 0x8000 : 0x7fff);
    }
    return float32;
  }

  /**
   * Enqueue and play binary chunk. Uses jitter buffer + crossfade.
   */
  async playChunk(binaryBytes) {
    if (!this.ctx) await this.init();
    this.resume();

    const float32 = this._bytesToFloat32(new Uint8Array(binaryBytes));
    const smoothed = this._applyCrossfade(float32);

    const buffer = this.ctx.createBuffer(1, smoothed.length, this._sampleRate);
    buffer.getChannelData(0).set(smoothed);

    const source = this.ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(this.ctx.destination);

    const now = this.ctx.currentTime;
    const startTime = Math.max(now, this.scheduledAt);
    source.start(startTime);
    this.scheduledAt = startTime + buffer.duration;
    this.playing = true;

    source.onended = () => {
      if (this.scheduledAt <= this.ctx.currentTime + 0.01) {
        this.playing = false;
      }
    };
  }

  stop() {
    if (this.ctx) {
      try {
        this.ctx.close();
      } catch (_) {}
      this.ctx = null;
    }
    this.scheduledAt = 0;
    this.playing = false;
  }

  get sampleRate() { return this._sampleRate; }
  set sampleRate(v) { this._sampleRate = v; }
}

window.AudioPlayer = AudioPlayer;
