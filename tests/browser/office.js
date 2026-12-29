// Drives the 3D office in headless Chromium for tests/test_office_browser.py.
// usage: node office.js <base url> <steps as JSON>   -> prints {"snaps": {...}, "console": [...], "failed": [...]}
// Environment: VIEWPORT=390x844, SCHEME=light|dark, REDUCED=1 (prefers-reduced-motion), NOWEBGL=1, TOUCH=1.
const path = process.env.PLAYWRIGHT_PATH || 'playwright';
const { chromium } = require(path);

async function snapshot(page, requests) {
  return await page.evaluate((apiCalls) => {
    const q = (s, root) => (root || document).querySelector(s);
    const all = (s, root) => [...(root || document).querySelectorAll(s)];
    const visible = (el) => !!el && !el.hidden && el.getClientRects().length > 0;
    const text = (el) => (visible(el) ? el.textContent.trim() : '');
    if (!q('#scene')) { return { title: document.title, path: location.pathname }; }       // not the office page
    const office = window.__office || null;
    const card = q('#card'), panel = q('#panel'), active = document.activeElement;
    const facts = {};
    all('.fact', card).forEach((f) => { facts[f.className.split('--')[1]] = q('dd', f).textContent; });
    return {
      title: document.title, hash: location.hash, apiCalls,
      figures: office ? office.figures() : null,
      visitor: office ? office.visitor() : null,
      stats: office ? office.stats() : null,
      focused: office ? office.focused() : null,
      pixels: office ? office.pixels() : null,
      canvas: visible(q('#scene')), skeleton: visible(q('#skeleton')), no3d: text(q('#no-3d')),
      no3dLink: q('#no-3d a').getAttribute('href'),
      ceo: visible(q('#ceo-go')) ? q('#ceo-go').textContent : null,
      navList: q('#nav-list').getAttribute('href'),
      stick: visible(q('#stick')),
      signs: office ? office.signs() : null, planCorners: office ? office.planCorners() : null, wall: office ? office.wall() : null, tones: office ? office.floorTone() : null,
      notices: { visible: visible(q('#notices')), open: q('#notices').open, summary: q('#notices summary').textContent, height: q('#notices').getBoundingClientRect().height,
        full: q('#notices').open ? all('#banners .banner').filter(visible).map((b) => b.textContent) : [] },
      viewButton: text(q('#view-toggle')), moveButton: text(q('#move-open')), settings: q('#settings').open,
      panelBox: panel.open ? (({ left, right, top, bottom }) => ({ left, right, top, bottom }))(panel.getBoundingClientRect()) : null,
      screen: { width: innerWidth, height: innerHeight },
      move: (q('input[name="move"]:checked') || {}).value,
      banners: all('.banner').filter(visible).map((b) => b.dataset.banner || b.id),
      live: q('#live').textContent,
      focus: active ? (active.id || active.tagName.toLowerCase() + (active.className ? '.' + active.className.split(' ')[0] : '')) : null,
      focusRow: active && active.closest('.row') ? active.closest('.row').dataset.id : null,
      panel: panel.open ? {
        rows: all('.row', panel).map((r) => ({ id: r.dataset.id, name: q('.row__link', r).textContent, href: q('.row__link', r).getAttribute('href'),
          badges: all('.badge', r).filter(visible).map((b) => b.textContent), meta: text(q('.row__meta', r)) })),
        more: text(q('#panel-more')), note: text(q('.panel__note')), updated: text(q('#updated')), toggle: text(q('#refresh-toggle')),
      } : null,
      card: card.open ? {
        id: card.getAttribute('data-id'), name: q('#card-h').textContent, badges: all('.sheet__head .badge', card).filter(visible).map((b) => b.textContent),
        doing: text(q('.card__doing', card)), meta: all('.card__meta span', card).map((s) => s.textContent), facts,
        tasks: all('.card__tasks li', card).map((li) => li.textContent), lessons: all('.card__lessons li', card).map((li) => li.textContent),
        fault: text(q('.card__fault', card)),
      } : null,
      overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    };
  }, requests.count);
}

(async () => {
  const base = process.argv[2];
  const steps = JSON.parse(process.argv[3]);
  const browser = await chromium.launch();
  const [width, height] = (process.env.VIEWPORT || '390x844').split('x').map(Number);
  const context = await browser.newContext({
    viewport: { width, height }, colorScheme: process.env.SCHEME || 'light', locale: 'he-IL',
    reducedMotion: process.env.REDUCED === '1' ? 'reduce' : 'no-preference', hasTouch: process.env.TOUCH === '1',
  });
  const page = await context.newPage();
  const out = { snaps: {}, console: [], failed: [] };
  const requests = { count: 0 };
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') out.console.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', (e) => out.console.push('pageerror: ' + e.message));
  page.on('requestfailed', (r) => out.failed.push(r.url()));
  page.on('request', (r) => { if (new URL(r.url()).pathname === '/api/board') requests.count += 1; });
  await page.addInitScript(() => document.addEventListener('securitypolicyviolation', (e) => console.error('CSP violation: ' + e.violatedDirective)));
  if (process.env.NOWEBGL === '1') {
    await page.addInitScript(() => {
      const real = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); };
    });
  }
  const ready = () => page.waitForFunction(() => window.__office || !document.querySelector('#no-3d') || !document.querySelector('#no-3d').hidden, null, { timeout: 20000 });
  const still = (timeout) => page.waitForFunction(() => window.__office.figures().every((f) => f.phase === 'still') && !window.__office.stats().drawing, null, { timeout: timeout || 40000, polling: 200 });
  for (const step of steps) {
    if (step.goto !== undefined) { await page.goto(base + step.goto, { waitUntil: 'load' }); await ready(); await page.waitForTimeout(500); }
    if (step.control) { const r = await context.request.get(base + '/__control?do=' + step.control); if (!r.ok()) throw new Error('control ' + step.control); }
    if (step.waitPoll) { await page.waitForResponse((r) => new URL(r.url()).pathname === '/api/board', { timeout: 30000 }); await page.waitForTimeout(300); }
    if (step.click) { await page.click(step.click); await page.waitForTimeout(250); }
    if (step.press) { for (const key of [].concat(step.press)) { await page.keyboard.press(key); await page.waitForTimeout(120); } }
    if (step.hold) { await page.keyboard.down(step.hold[0]); await page.waitForTimeout(step.hold[1]); await page.keyboard.up(step.hold[0]); await page.waitForTimeout(150); }
    if (step.focus) { await page.focus(step.focus); }
    if (step.tapFigure) { const at = await page.evaluate((id) => window.__office.screen(id), step.tapFigure); await page.mouse.click(at.x, at.y); await page.waitForTimeout(300); }
    if (step.touchFigure) { const at = await page.evaluate((id) => window.__office.screen(id), step.touchFigure); await page.touchscreen.tap(at.x, at.y); await page.waitForTimeout(500); }
    if (step.touch) { await page.touchscreen.tap(step.touch[0], step.touch[1]); await page.waitForTimeout(400); }
    if (step.touchEl) { const box = await page.locator(step.touchEl).boundingBox(); await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2); await page.waitForTimeout(500); }
    if (step.tapFloor) { const at = await page.evaluate(([x, z]) => window.__office.floor(x, z), step.tapFloor); await page.mouse.click(at.x, at.y); await page.waitForTimeout(100); }
    if (step.dragEl) {       // press on the middle of an element, push by (dx, dy), hold, release
      const [selector, dx, dy, hold] = step.dragEl; const box = await page.locator(selector).boundingBox();
      const x = box.x + box.width / 2, y = box.y + box.height / 2;
      await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + dx, y + dy, { steps: 5 }); await page.waitForTimeout(hold); await page.mouse.up(); await page.waitForTimeout(200);
    }
    if (step.clickAt) { await page.mouse.click(step.clickAt[0], step.clickAt[1]); await page.waitForTimeout(250); }
    if (step.drag) { const [x0, y0, x1, y1] = step.drag; await page.mouse.move(x0, y0); await page.mouse.down(); await page.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, { steps: 4 }); await page.mouse.move(x1, y1, { steps: 4 }); if (!step.keep) { await page.mouse.up(); } await page.waitForTimeout(step.wait || 150); if (step.keep) { await page.waitForTimeout(step.keep); await page.mouse.up(); } }
    if (step.loseContext !== undefined) {       // drop the 3D context as a phone does in the background; bring it back after that many ms (false: never)
      await page.evaluate((back) => {
        const canvas = document.querySelector('#scene'), gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
        const ext = gl.getExtension('WEBGL_lose_context');
        ext.loseContext();
        if (back !== false) { setTimeout(() => ext.restoreContext(), back); }
      }, step.loseContext);
    }
    if (step.wait && !step.drag) { await page.waitForTimeout(step.wait); }
    if (step.waitStill) { await still(step.waitStill === true ? 0 : step.waitStill); }
    if (step.frameTime) { out.frameTime = await page.evaluate((n) => window.__office.frameTime(n), step.frameTime); }
    if (step.shot) { await page.screenshot({ path: step.shot }); }
    if (step.snap) { out.snaps[step.snap] = await snapshot(page, requests); }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
