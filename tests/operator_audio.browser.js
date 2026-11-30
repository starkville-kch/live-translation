// Playwright CLI run-code --filename=tests/operator_audio.browser.js, with the local UI fixture.
async (page) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/api/status', async route => {
    const response = await route.fetch();
    const data = await response.json();
    Object.assign(data, {state: 'running', service_running: true, paused: false});
    data.translation.active_targets = ['en'];
    await route.fulfill({response, json: data});
  });
  await page.addInitScript(() => {
    sessionStorage.setItem('skc_earphone_accepted', 'true');
    window.EventSource = class { close() {} };
    window.__audioSockets = [];
    window.__audioReports = [];
    window.WebSocket = class {
      static OPEN = 1;
      constructor(url) { this.url = url; this.readyState = 1; window.__audioSockets.push(this); }
      close() { this.readyState = 3; }
      send(data) { if (this.url.includes('/ws/telemetry')) window.__audioReports.push(JSON.parse(data)); }
    };
  });
  await page.goto('http://127.0.0.1:8098/admin');
  await page.waitForFunction(() => _serviceRunning);
  const button = page.locator('#btn-audio');
  await button.click();
  await page.waitForFunction(() => audioEnabled && audioWs !== null);
  await page.evaluate(() => {
    window.__oldMessage = audioWs.onmessage;
    // Emulate a burst of buffered PCM, using the real browser AudioContext.
    for (let i = 0; i < 6; i++) audioWs.onmessage({data: new Int16Array(24000).buffer});
  });
  const before = await page.evaluate(() => ({scheduled: scheduledAudio.size, delay: nextPlayAt - audioCtx.currentTime}));
  if (before.scheduled < 5 || before.delay < 4) throw new Error(`Burst not queued: ${JSON.stringify(before)}`);
  const measured = await page.evaluate(() => {
    playbackDiagnostics.report('periodic');
    return window.__audioReports.at(-1);
  });
  if (measured.received_audio_s !== 6 || measured.queue_peak_s < 5 || measured.page !== 'operator') {
    throw new Error(`Playback burst was not measured: ${JSON.stringify(measured)}`);
  }
  await button.click();
  const stopped = await page.evaluate(() => {
    window.__oldMessage({data: new Int16Array(24000).buffer});
    return {enabled: audioEnabled, scheduled: scheduledAudio.size, socket: audioWs, delay: nextPlayAt - audioCtx.currentTime};
  });
  if (stopped.enabled || stopped.scheduled || stopped.socket || stopped.delay > 0.01) {
    throw new Error(`Audio Off retained scheduled audio: ${JSON.stringify(stopped)}`);
  }
  await button.click();
  const restarted = await page.evaluate(() => {
    audioWs.onmessage({data: new Int16Array(2400).buffer});
    return {scheduled: scheduledAudio.size, delay: nextPlayAt - audioCtx.currentTime};
  });
  if (restarted.scheduled !== 1 || restarted.delay > 0.2) throw new Error(`Old queue survived restart: ${JSON.stringify(restarted)}`);
  // Delay a real two-second sampler tick, then wait for its normal 30s report.
  await page.evaluate(() => new Promise(resolve => setTimeout(() => {
    const until = performance.now() + 400;
    while (performance.now() < until) {}
    resolve();
  }, 1900)));
  await page.waitForFunction(() => window.__audioReports.some(report =>
    report.reason === 'periodic' && report.main_thread_lag_ms >= 100), {timeout: 35000});
  const periodic = await page.evaluate(() => window.__audioReports.findLast(report => report.reason === 'periodic'));
  await button.click();
  if (errors.length) throw new Error(errors.join('\n'));
  return {before, measured, stopped, restarted, periodic, pageErrors: errors};
}
