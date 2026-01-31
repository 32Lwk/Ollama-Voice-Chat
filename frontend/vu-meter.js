/**
 * Audio level VU meter for microphone input.
 */
class VUMeter {
  constructor(analyserNode, canvasEl, options = {}) {
    this.analyser = analyserNode;
    this.canvas = canvasEl;
    this.ctx = canvasEl.getContext('2d');
    this.width = options.width || 120;
    this.height = options.height || 8;
    this.color = options.color || '#238636';
    this.bgColor = options.bgColor || '#21262d';
    this.raf = null;
    this.data = new Uint8Array(this.analyser.frequencyBinCount);
  }

  start() {
    this.canvas.width = this.width;
    this.canvas.height = this.height;
    const draw = () => {
      this.raf = requestAnimationFrame(draw);
      this.analyser.getByteFrequencyData(this.data);
      const avg = this.data.reduce((a, b) => a + b, 0) / this.data.length;
      const level = Math.min(1, avg / 128);
      this._draw(level);
    };
    draw();
  }

  stop() {
    if (this.raf) {
      cancelAnimationFrame(this.raf);
      this.raf = null;
    }
    this._draw(0);
  }

  _draw(level) {
    const w = this.width;
    const h = this.height;
    this.ctx.fillStyle = this.bgColor;
    this.ctx.fillRect(0, 0, w, h);
    this.ctx.fillStyle = this.color;
    this.ctx.fillRect(0, 0, w * level, h);
  }
}

window.VUMeter = VUMeter;
