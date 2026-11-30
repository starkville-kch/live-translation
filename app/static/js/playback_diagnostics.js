/** Playback timing only. Does not inspect, discard, or alter audio. */
window.PlaybackDiagnostics = class {
  /** @param {Function} readState Playback counters. @param {Function} send Send one JSON report. */
  constructor(readState, send) {
    this.readState = readState;
    this.send = send;
    this.timer = null;
    this.receivedSeconds = this.peakQueue = this.peakLag = 0;
  }
  /** Start one two-second timing sampler while listening. @returns {void} */
  start() {
    if (this.timer !== null) return;
    this.lastTick = performance.now();
    this.lastReport = this.lastTick;
    this.receivedSeconds = this.peakQueue = this.peakLag = 0;
    this.timer = setInterval(() => {
      const now = performance.now();
      this.peakLag = Math.max(this.peakLag, now - this.lastTick - 2000);
      this.lastTick = now;
      this.observe(0);
      if (now - this.lastReport >= 30000) this.report('periodic');
    }, 2000);
  }
  /** @param {number} bytes Newly scheduled PCM16 bytes at 24 kHz. @returns {void} */
  observe(bytes) {
    if (this.timer === null) return;
    this.receivedSeconds += bytes / 48000;
    this.peakQueue = Math.max(this.peakQueue, this.readState().queue_audio_s);
  }
  /** @param {string} reason Report boundary. @returns {void} */
  report(reason) {
    if (this.timer === null) return;
    const state = this.readState();
    const sent = this.send({type: 'audio_playback', reason, ...state,
      queue_peak_s: Math.max(this.peakQueue, state.queue_audio_s),
      main_thread_lag_ms: Math.max(0, this.peakLag),
      received_audio_s: this.receivedSeconds, visibility: document.visibilityState});
    if (sent) {
      this.lastReport = performance.now();
      this.receivedSeconds = this.peakQueue = this.peakLag = 0;
    }
  }
  /** Report before closing audio, then remove the sampler. @returns {void} */
  stop() {
    this.report('stop');
    if (this.timer !== null) clearInterval(this.timer);
    this.timer = null;
  }
};
