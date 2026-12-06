// Run from the repository root with Playwright CLI run-code --filename=tests/attendee_reading.browser.js.
// Serves the actual attendee HTML through local request fixtures. No API or microphone.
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
      await route.fulfill({json: {available: [{code: 'en', name: 'English', native_name: 'English'},
        {code: 'zh', name: 'Chinese', native_name: '中文'}], active_targets: ['en', 'zh'], selected_targets: ['en', 'zh'], supported_targets: ['en', 'zh']}});
    } else if (path === '/api/status') {
      await route.fulfill({json: {church: {name: 'Starkville Korean Church'}}});
    } else {
      await route.fulfill({status: 204});
    }
  });
  await page.addInitScript(() => {
    window.__streams = [];
    window.EventSource = class {
      constructor() { window.__streams.push(this); }
      close() {}
    };
    window.WebSocket = class {
      static OPEN = 1;
      constructor() { this.readyState = 3; }
      close() {}
      send() {}
    };
    window.__emitCaption = message => {
      const stream = window.__streams.findLast(item => item.onmessage);
      stream.onmessage({data: JSON.stringify(message)});
    };
  });
  const results = [];
  for (const width of [360, 390, 1280]) {
    await page.context().clearCookies();
    await page.setViewportSize({width, height: 844});
    await page.goto('http://127.0.0.1:8097/live?lang=en');
    await page.waitForFunction(() => window.__streams.some(stream => stream.onmessage));
    if (await page.locator('#controls').count() !== 0) throw new Error('Removed slider row still present');
    if (!await page.locator('#tap-hint').isVisible()) throw new Error('Tip banner should be visible before dismissal');
    if (width <= 440) {
      const layout = await page.evaluate(() => {
        const brand = document.querySelector('.header-content').getBoundingClientRect();
        const status = document.querySelector('.header-status').getBoundingClientRect();
        const controls = document.querySelector('.header-controls').getBoundingClientRect();
        return {brandTop: brand.top, statusTop: status.top, controlsTop: controls.top, brandBottom: brand.bottom};
      });
      if (Math.abs(layout.brandTop - layout.statusTop) > 12 || layout.controlsTop < layout.brandBottom - 2) {
        throw new Error(`Expected mobile status on row 1 and controls on row 2: ${JSON.stringify(layout)}`);
      }
    }
    await page.evaluate(() => {
      for (const [source, target] of [
        ['네. 그 시간이 지나고', 'But yes. After that time'],
        ['나면 아 내가 아픔으로 인해서 나의 생명 하나도 내가', 'passes, I realized that because of my illness my life itself is not something I can'],
        ['유지할 수 없구나', 'maintain on my own.'],
      ]) window.__emitCaption({kind: 'commit', source, target});
    });
    if (await page.locator('.history-inner .line').count() !== 1) throw new Error('Hesitation was split into separate paragraphs');
    const text = await page.locator('.line-target').textContent();
    if (!text.includes('After that time passes,') || !text.endsWith('I can maintain on my own.')) throw new Error(text);
    await page.evaluate(() => {
      for (let i = 0; i < 28; i++) window.__emitCaption({kind: 'commit', source: '원문을 눌러 확인할 수 있습니다.',
        target: `${i + 1}. We should be thankful for our illnesses and for what we do not have. After that time passes, we realize how fragile we are.`});
    });
    // Bulk fixtures animate every paragraph at once; measure the stable reading position.
    await page.waitForFunction(() => document.getAnimations().every(animation => animation.playState !== 'running'));
    await page.locator('#history').evaluate(element => { element.scrollTop = 200; });
    await page.locator('#latest-btn').waitFor({state: 'visible'});
    const placement = await page.evaluate(() => {
      const button = document.getElementById('latest-btn');
      return {background: getComputedStyle(button).backgroundColor,
        bottom: button.getBoundingClientRect().bottom,
        rowHeight: document.getElementById('latest-controls').getBoundingClientRect().height,
        historyBottom: document.getElementById('history').getBoundingClientRect().bottom};
    });
    if (placement.background !== 'rgba(250, 248, 245, 0.82)' || placement.rowHeight !== 0 || placement.bottom > placement.historyBottom) {
      throw new Error(`Expected translucent floating Latest without a separate row: ${JSON.stringify(placement)}`);
    }
    await page.evaluate(() => {
      const top = document.getElementById('history').getBoundingClientRect().top;
      window.__anchor = Array.from(document.querySelectorAll('.history-inner .line')).find(element => element.getBoundingClientRect().bottom > top);
      window.__anchorTop = window.__anchor.getBoundingClientRect().top;
      for (let i = 0; i < 35; i++) window.__emitCaption({kind: 'commit', source: '새 원문입니다.', target: `New complete caption ${i}.`});
      window.__emitCaption({kind: 'update', target: 'A live translation is still arriving while the attendee reads an earlier paragraph. '.repeat(3)});
    });
    await page.waitForFunction(() => window.__anchor.isConnected && Math.abs(window.__anchor.getBoundingClientRect().top - window.__anchorTop) < 1);
    await page.evaluate(() => {
      window.__anchor.click();
    });
    for (let i = 0; i < 4; i++) {
      await page.locator('#font-inc').click();
    }
    const fontSizeAfterInc = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--fs').trim());
    if (fontSizeAfterInc !== '28px') throw new Error(`Expected 28px after 4 clicks on A+, got ${fontSizeAfterInc}`);
    await page.waitForFunction(() => Math.abs(window.__anchor.getBoundingClientRect().top - window.__anchorTop) < 1);
    await page.locator('#font-dec').click();
    const fontSizeAfterDec = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--fs').trim());
    if (fontSizeAfterDec !== '26px') throw new Error(`Expected 26px after A-, got ${fontSizeAfterDec}`);
    await page.locator('#tap-hint-close').click();
    await page.locator('#tap-hint').waitFor({state: 'hidden'});
    const cookieVal = await page.evaluate(() => document.cookie);
    if (!cookieVal.includes('skc_tap_hint_dismissed=1')) throw new Error(`Expected dismissal cookie, got: ${cookieVal}`);
    await page.waitForFunction(() => Math.abs(window.__anchor.getBoundingClientRect().top - window.__anchorTop) < 1);
    if (!await page.locator('#latest-btn').isVisible()) throw new Error('Reading mode was lost');
    await page.locator('#latest-btn').focus();
    await page.keyboard.press('Enter');
    await page.locator('#latest-btn').waitFor({state: 'hidden'});
    await page.waitForFunction(() => {
      const element = document.getElementById('history');
      return element.scrollHeight - element.clientHeight - element.scrollTop < 2;
    });
    if (await page.locator('.history-inner .line').count() > 25) throw new Error('History not trimmed on return');
    await page.selectOption('#target-lang-select', 'zh');
    if (await page.locator('.history-inner .line').count()) throw new Error('Language switch retained old paragraphs');
    await page.evaluate(() => {
      window.__emitCaption({kind: 'commit', target: '欢迎', source: '환영'});
      window.__emitCaption({kind: 'commit', target: '来到教会。', source: '합니다.'});
    });
    if (await page.locator('.line-target').textContent() !== '欢迎来到教会。') throw new Error('CJK spacing changed');
    await page.evaluate(() => {
      window.__emitCaption({kind: 'commit', target: 'Unfinished', source: '미완성'});
      window.__emitCaption({kind: 'paused'});
      window.__emitCaption({kind: 'resumed'});
      window.__emitCaption({kind: 'commit', target: 'fresh paragraph', source: '새 단락'});
    });
    if (await page.locator('.history-inner .line').count() !== 3) throw new Error('Pause joined unrelated text');
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    if (overflow) throw new Error(`Horizontal overflow at ${width}`);
    await page.reload();
    await page.waitForFunction(() => window.__streams.some(stream => stream.onmessage));
    if (await page.locator('#tap-hint').isVisible()) throw new Error('Tip banner reappeared after reload despite dismissal cookie');
    await page.context().clearCookies();
    await page.reload();
    await page.waitForFunction(() => window.__streams.some(stream => stream.onmessage));
    if (!await page.locator('#tap-hint').isVisible()) throw new Error('Tip banner did not reappear after cookies were cleared');
    results.push({width, sentenceGrouping: true, heldThroughHistoryTrimmingAndResize: true, headerFontControls: true, dismissibleTipCookie: true, keyboardLatest: true, languageReset: true});
  }
  if (errors.length) throw new Error(errors.join('\n'));
  return {results, pageErrors: errors};
}
