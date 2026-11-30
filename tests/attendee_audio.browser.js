// Actual attendee audio controls and shared timing sampler, without the paid API.
async (page) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/live') {
      await route.fulfill({path: 'app/templates/attendee.html', contentType: 'text/html; charset=utf-8'});
    } else if (path === '/static/js/playback_diagnostics.js') {
      await route.fulfill({path: 'app/static/js/playback_diagnostics.js', contentType: 'text/javascript'});
    } else if (path === '/api/languages') {
      await route.fulfill({json: {available: [{code: 'en', name: 'English', native_name: 'English'}], active_targets: ['en'], selected_targets: ['en'], supported_targets: ['en']}});
    } else if (path === '/api/status') {
      await route.fulfill({json: {church: {name: 'Starkville Korean Church'}}});
    } else {
      await route.fulfill({status: 204});
    }
  });
  await page.addInitScript(() => {
    window.__reports = [];
    window.EventSource = class { close() {} };
    window.WebSocket = class {
      static OPEN = 1;
      constructor(url) { this.url = url; this.readyState = 1; }
      close() { this.readyState = 3; }
      send(data) { window.__reports.push(JSON.parse(data)); }
    };
  });
  await page.goto('http://127.0.0.1:8097/live?lang=en');
  await page.locator('#audio-btn').click();
  await page.locator('#modal-ok').click();
  await page.waitForFunction(() => audioEnabled && audioWs !== null);
  const measured = await page.evaluate(() => {
    audioWs.onopen();
    for (let i = 0; i < 6; i++) audioWs.onmessage({data: new Int16Array(24000).buffer});
    playbackDiagnostics.report('periodic');
    return window.__reports.at(-1);
  });
  if (measured.page !== 'attendee' || measured.received_audio_s !== 6 || measured.queue_peak_s < 5) {
    throw new Error(`Attendee backlog not measured: ${JSON.stringify(measured)}`);
  }
  await page.locator('#audio-btn').click();
  const stopped = await page.evaluate(() => ({enabled: audioEnabled, scheduled: scheduledAudio.size,
    sampler: playbackDiagnostics.timer, socket: audioWs}));
  if (stopped.enabled || stopped.scheduled || stopped.sampler !== null || stopped.socket !== null) {
    throw new Error(`Attendee Audio Off failed: ${JSON.stringify(stopped)}`);
  }
  if (errors.length) throw new Error(errors.join('\n'));
  return {measured, stopped, pageErrors: errors};
}
