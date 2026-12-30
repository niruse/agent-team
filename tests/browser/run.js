// Drives the page in headless Chromium for tests/test_browser.py.
// usage: node run.js <base url> <steps as JSON>     -> prints {"snaps": {...}, "console": [...], "failed": [...]}
const path = process.env.PLAYWRIGHT_PATH || 'playwright';
const engine = require(path)[process.env.ENGINE || 'chromium'];       // chromium, or webkit (the iPhone's engine) when it is installed

async function snapshot(page, requests) {
  return await page.evaluate((apiCalls) => {
    const q = (s) => document.querySelector(s);
    const visible = (el) => !!el && !el.hidden && el.getClientRects().length > 0;
    const style = (s, prop) => { const el = q(s); return el ? getComputedStyle(el)[prop] : null; };
    return {
      title: document.title,
      apiCalls,
      banners: [...document.querySelectorAll('.banner')].filter(visible).map((b) => b.dataset.banner),
      toggle: q('#refresh-toggle') ? { visible: visible(q('#refresh-toggle')), pressed: q('#refresh-toggle').getAttribute('aria-pressed'), text: q('#refresh-toggle').textContent } : null,
      refreshNow: visible(q('#refresh-now')),
      refreshState: visible(q('#refresh-state')) ? q('#refresh-state').textContent : '',
      summary: visible(q('.summary')) ? q('.summary').textContent : '',
      live: q('#live').textContent,
      agents: [...document.querySelectorAll('#agents-list > li')].map((li) => li.dataset.id),
      agentsShown: [...document.querySelectorAll('#agents-list > li')].filter(visible).map((li) => li.dataset.id),
      idleMore: visible(q('#idle-more')) ? q('#idle-more').textContent : '', focusedAgent: document.activeElement.closest('#agents-list > li') ? document.activeElement.dataset.id : null,
      tasksTop: q('#h-tasks') ? q('#h-tasks').getBoundingClientRect().top + window.scrollY : null, sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      tasks: [...document.querySelectorAll('#tasks-list > li')].map((li) => ({
        id: li.dataset.id, overdue: li.dataset.overdue, status: li.dataset.status, hidden: li.hidden,
        late: visible(li.querySelector('.badge--late')) ? li.querySelector('.badge--late').textContent : '',
        badge: visible(li.querySelector('.badge--state')) ? li.querySelector('.badge--state').textContent : '',
        statusText: visible(li.querySelector('.fact--status dd')) ? li.querySelector('.fact--status dd').textContent : '',
        fault: visible(li.querySelector('.card__fault')) ? li.querySelector('.card__fault').textContent : '',
        focused: document.activeElement === li,
      })),
      doneMore: visible(q('#done-more')) ? q('#done-more').textContent : '',
      css: {
        bodyBackground: style('body', 'backgroundColor'),
        cardRadius: style('.card', 'borderTopLeftRadius'),
        cardBorders: [style('.card', 'borderInlineStartWidth'), style('.card', 'borderInlineEndWidth')],
        lateCardBackground: style('.card[data-overdue="true"]', 'backgroundColor'),
        lateBadgeBackground: style('.card[data-overdue="true"] .badge--late', 'backgroundColor'),
        srOnlyWidth: style('#live', 'width'),
        direction: style('body', 'direction'),
      },
      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      headerTop: q('main').getBoundingClientRect().top,
    };
  }, requests.count);
}

(async () => {
  const base = process.argv[2];
  const steps = JSON.parse(process.argv[3]);
  const browser = await engine.launch();
  const [width, height] = (process.env.VIEWPORT || '390x844').split('x').map(Number);   // for screenshots
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: process.env.SCHEME || 'light', locale: 'he-IL' });
  const page = await context.newPage();
  const out = { snaps: {}, console: [], failed: [] };
  const requests = { count: 0 };
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') out.console.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', (e) => out.console.push('pageerror: ' + e.message));
  page.on('requestfailed', (r) => out.failed.push(r.url()));
  page.on('request', (r) => { if (new URL(r.url()).pathname === '/api/board') requests.count += 1; });
  await page.addInitScript(() => document.addEventListener('securitypolicyviolation', (e) => console.error('CSP violation: ' + e.violatedDirective)));
  if (process.env.LETTERS) {       // the page in other letters than this machine's, for example wider ones: a visitor may have any
    await page.addInitScript((name) => {
      const put = () => { const root = document.documentElement; if (root && !root.style.getPropertyValue('--font')) { root.style.setProperty('--font', '"' + name + '"'); } return Boolean(root); };
      if (!put()) { new MutationObserver((_, watch) => { if (put()) { watch.disconnect(); } }).observe(document, { childList: true }); }
    }, process.env.LETTERS);
  }
  for (const step of steps) {
    if (step.goto !== undefined) { await page.goto(base + step.goto, { waitUntil: 'load' }); await page.waitForTimeout(300); }
    if (step.control) { const r = await context.request.get(base + '/__control?do=' + step.control); if (!r.ok()) throw new Error('control ' + step.control); }
    if (step.waitPoll) { await page.waitForResponse((r) => new URL(r.url()).pathname === '/api/board', { timeout: 30000 }); await page.waitForTimeout(300); }
    if (step.click) { await page.click(step.click); await page.waitForTimeout(200); }
    if (step.wait) { await page.waitForTimeout(step.wait); }
    if (step.fontSize) { await page.evaluate((size) => { document.documentElement.style.fontSize = size; }, step.fontSize); await page.waitForTimeout(200); }
    if (step.probe) { out.probes = (out.probes || []).concat([await page.evaluate(step.probe)]); }
    if (step.shot) { await page.screenshot({ path: step.shot, fullPage: true }); }
    if (step.snap) { out.snaps[step.snap] = await snapshot(page, requests); }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
