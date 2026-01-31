/**
 * Filler/acknowledgment sound - plays when user stops speaking (before LLM responds).
 * Reduces perceived wait time.
 */
(function () {
  function createFillerTone(ctx, freq = 440, duration = 0.08, gain = 0.15) {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.value = freq;
    g.gain.setValueAtTime(0, ctx.currentTime);
    g.gain.linearRampToValueAtTime(gain, ctx.currentTime + 0.01);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(ctx.currentTime);
    osc.stop(ctx.currentTime + duration);
  }

  window.FillerAudio = {
    play(ctx) {
      if (!ctx) return;
      try {
        createFillerTone(ctx, 523, 0.06, 0.08); // C5, short
      } catch (_) {}
    }
  };
})();
