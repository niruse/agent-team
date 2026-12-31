// Drives the 3D office in headless Chromium for tests/test_office_browser.py.
// usage: node office.js <base url> <steps as JSON>   -> prints {"snaps": {...}, "console": [...], "failed": [...]}
// Environment: DPR=3 (a phone's pixels), VIEWPORT=390x844, SCHEME=light|dark, REDUCED=1 (prefers-reduced-motion), NOWEBGL=1, TOUCH=1.
const path = process.env.PLAYWRIGHT_PATH || 'playwright';
const engine = require(path)[process.env.ENGINE || 'chromium'];       // chromium, or webkit (the iPhone's engine) when it is installed

async function snapshot(page, requests) {
  return await page.evaluate((apiCalls) => {
    const q = (s, root) => (root || document).querySelector(s);
    const all = (s, root) => [...(root || document).querySelectorAll(s)];
    const visible = (el) => !!el && !el.hidden && el.getClientRects().length > 0;
    const text = (el) => (visible(el) ? el.textContent.trim() : '');
    if (!q('#scene')) { return { title: document.title, path: location.pathname }; }       // not the office page
    const office = window.__office || null;
    const card = q('#card'), panel = q('#panel'), active = document.activeElement;
    const facts = {}, menu = q('#menu');       // with a clear view these controls stand in the menu, open or closed
    const line = q('#notices summary');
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
      ceo: visible(q('#ceo-go')) || (menu && !q('#ceo-go').hidden) ? q('#ceo-go').textContent : null,
      navList: q('#nav-list').getAttribute('href'),
      stick: visible(q('#stick')), lookStick: visible(q('#look-stick')), padWords: all('.pad span').filter(visible).map((w) => w.textContent),
      screens: office ? Object.fromEntries(office.figures().map((f) => [f.id, office.screen(f.id)])) : null, ask: visible(q('#move-ask')),
      hud: { top: q('.hud--top').getBoundingClientRect().bottom, bottom: q('.hud--bottom').getBoundingClientRect().top },
      sticks: ['#stick', '#look-stick'].map((s) => (q(s) ? (({ left, right, top, bottom }) => ({ left, right, top, bottom }))(q(s).getBoundingClientRect()) : null)),
      buttons: all('.hud .btn').filter(visible).map((b) => (({ left, right, top, bottom }) => ({ left, right, top, bottom }))(b.getBoundingClientRect())),
      dir: document.documentElement.dir,
      signs: office ? office.signs() : null, planCorners: office && office.planCorners ? office.planCorners() : null, wall: office ? office.wall() : null, tones: office ? office.floorTone() : null,
      notices: { visible: visible(q('#notices')), open: Boolean(q('#notices').open), summary: line ? line.textContent : null, cut: line ? line.scrollWidth > line.clientWidth + 1 : false, height: q('#notices').getBoundingClientRect().height,
        full: q('#notices').open ? all('#banners .banner').filter(visible).map((b) => b.textContent) : [] },
      selection: String(window.getSelection()),
      styles: Object.fromEntries([['scene', '#scene'], ['stick', '#stick'], ['pad', '.pad'], ['word', '.pad span'], ['ceo', '#ceo-go'], ['move', '#move-open'], ['row', '#panel-h']].map(([name, sel]) => {
        const el = q(sel), cs = el ? getComputedStyle(el) : null;
        return [name, cs ? { select: cs.userSelect || cs.webkitUserSelect, touch: cs.touchAction, pointer: cs.pointerEvents } : null];
      })),
      prevented: Object.fromEntries([['scene', '#scene'], ['stick', '#stick'], ['word', '.pad span'], ['ceo', '#ceo-go']].map(([name, sel]) => {
        const el = q(sel); if (!el) { return [name, null]; }
        return [name, ['selectstart', 'contextmenu'].map((type) => { const e = new Event(type, { bubbles: true, cancelable: true }); el.dispatchEvent(e); return e.defaultPrevented; })];
      })),
      dragInvert: q('#drag-invert') ? q('#drag-invert').checked : null,
      viewButton: menu ? q('#view-toggle').textContent : text(q('#view-toggle')), moveButton: text(q('#move-open')), settings: (q('#settings') || menu).open,
      below: text(q('#panel .sheet__rest')), quiet: all('dialog[open].sheet--quiet').length > 0, rowsShown: panel.open && q('#panel .sheet__rest') ? all('.row', panel).filter((r) => r.getBoundingClientRect().bottom <= q('#panel .sheet__rest').getBoundingClientRect().top + 1 && r.getBoundingClientRect().bottom > panel.getBoundingClientRect().top).length : null,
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

// In the browser: how many colours a picture has (every seventh point, in steps of 8).
const countColours = async (picture) => {
  const image = new Image(); image.src = picture; await image.decode();
  const canvas = document.createElement('canvas'); canvas.width = image.width; canvas.height = image.height;
  const ctx = canvas.getContext('2d'); ctx.drawImage(image, 0, 0);
  const data = ctx.getImageData(0, 0, canvas.width, canvas.height).data, found = new Set();
  for (let i = 0; i < data.length; i += 28) { found.add(data[i] >> 3 << 10 | data[i + 1] >> 3 << 5 | data[i + 2] >> 3); }
  return found.size;
};

(async () => {
  const base = process.argv[2];
  const steps = JSON.parse(process.argv[3]);
  const browser = await engine.launch();
  const [width, height] = (process.env.VIEWPORT || '390x844').split('x').map(Number);
  const context = await browser.newContext({
    viewport: { width, height }, colorScheme: process.env.SCHEME || 'light', locale: 'he-IL',
    reducedMotion: process.env.REDUCED === '1' ? 'reduce' : 'no-preference', forcedColors: process.env.FORCED === '1' ? 'active' : 'none', contrast: process.env.CONTRAST || 'no-preference', hasTouch: process.env.TOUCH === '1',
    ...(process.env.SCREEN ? { screen: { width: Number(process.env.SCREEN.split('x')[0]), height: Number(process.env.SCREEN.split('x')[1]) } } : {}),       // the phone's screen, larger than the window that the browser's bars leave
    ...(process.env.DPR ? { deviceScaleFactor: Number(process.env.DPR), isMobile: true } : {}),       // DPR=3: a phone's pixel density
  });
  const page = await context.newPage();
  const out = { snaps: {}, console: [], failed: [] };
  const requests = { count: 0 };
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') out.console.push(m.type() + ': ' + m.text()); });
  const cutOff = require('./leaving.js').watch(page, process.argv[2]);
  page.on('pageerror', (e) => { if (!cutOff(e.message)) { out.console.push('pageerror: ' + e.message); } });
  page.on('requestfailed', (r) => out.failed.push(r.url()));
  page.on('request', (r) => { if (new URL(r.url()).pathname === '/api/board') requests.count += 1; });
  await page.addInitScript(() => document.addEventListener('securitypolicyviolation', (e) => console.error('CSP violation: ' + e.violatedDirective)));
  await require('./letters.js')(page);
  if (process.env.BEHIND === '1') { await page.addInitScript(() => { window.behind = true; Object.defineProperty(document, 'hidden', { get: () => window.behind, configurable: true }); }); }       // opened in a tab behind; `window.behind = false` brings it to the front
  if (process.env.HOLD) { const [name, ms] = process.env.HOLD.split(':'); await page.route('**/' + name + '*', async (route) => { await new Promise((done) => setTimeout(done, Number(ms))); await route.continue().catch(() => {}); }); }       // a file of the page that comes late
  if (process.env.BLOCK) { await page.route('**/' + process.env.BLOCK + '*', (route) => route.abort()); }       // a file of the page that does not arrive
  if (process.env.NOWEBGL === '1') {
    await page.addInitScript(() => {
      const real = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (kind, ...rest) { return /webgl/.test(kind) ? null : real.call(this, kind, ...rest); };
    });
  }
  const ready = () => page.waitForFunction(() => window.__office || !document.querySelector('#no-3d') || !document.querySelector('#no-3d').hidden, null, { timeout: 20000 });
  const still = (timeout) => page.waitForFunction(() => window.__office.figures().every((f) => f.phase === 'still') && !window.__office.stats().drawing, null, { timeout: timeout || 40000, polling: 200 });
  const openSheet = () => page.evaluate(() => { const d = document.querySelector('dialog[open]:not([data-beside])'); return d ? d.id : ''; }).catch(() => '');
  // With a clear view most controls stand in the menu: a press on one of them opens it first, as a person would. The question
  // how to move is not on the picture there, so a step that answers it has nothing to do.
  const reach = async (selector, press) => {
    const where = await page.evaluate((s) => { const menu = document.querySelector('#menu'); if (!menu) { return 'here'; } if (s.startsWith('#move-ask')) { return 'nowhere'; } const one = document.querySelector(s); return one && menu.contains(one) && !menu.open ? 'menu' : 'here'; }, selector);
    if (where === 'menu') { await press('#menu-open'); await page.waitForTimeout(750); }
    return where !== 'nowhere';
  };
  // (the older steps name the movement sheet and its button; with one menu that is the menu)
  const one = (selector) => (typeof selector === 'string' ? page.evaluate((s) => (document.querySelector('#menu') ? s.replace('#move-open', '#menu-open').replace('#settings', '#menu') : s), selector) : selector);
  const touchOn = async (selector) => { await page.locator(selector).scrollIntoViewIfNeeded({ timeout: 5000 }); const box = await page.locator(selector).boundingBox();       // (as a person scrolls to what is further down in a sheet)
    await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2); };
  for (const step of steps) {
    for (const name of ['click', 'touchEl', 'touchElIf', 'force']) { if (step[name]) { step[name] = await one(step[name]).catch(() => step[name]); } }
    const sheetBefore = step.raw ? null : await openSheet();
    if (step.goto !== undefined) { await page.goto(base + step.goto, { waitUntil: 'load' }); await ready(); await page.waitForTimeout(500); }
    if (step.control) { const r = await context.request.get(base + '/__control?do=' + step.control); if (!r.ok()) throw new Error('control ' + step.control); }
    if (step.size) { await page.setViewportSize({ width: step.size[0], height: step.size[1] }); await page.waitForTimeout(400); }       // the phone is turned
    if (step.turn) { await page.setViewportSize({ width: step.turn[0], height: step.turn[1] }); await page.waitForTimeout(150); }       // ... and looked at soon after
    if (step.waitPoll) { await page.waitForResponse((r) => new URL(r.url()).pathname === '/api/board', { timeout: 30000 }); await page.waitForTimeout(300); }
    if (step.force) { await page.click(step.force, { force: true }); await page.waitForTimeout(250); }       // also a button that says it can do no more
    if (step.click && await reach(step.click, (s) => page.click(s))) { await page.click(step.click); await page.waitForTimeout(250); }
    if (step.press) { for (const key of [].concat(step.press)) { await page.keyboard.press(key); await page.waitForTimeout(120); } }
    if (step.repeat) {          // a key that is held down: the system repeats it, here so many times; the last of several keys is the one that repeats
      const [held, times] = step.repeat, all = held.split('+');
      for (const key of all.slice(0, -1)) { await page.keyboard.down(key); }
      for (let i = 0; i < times; i++) { await page.keyboard.down(all[all.length - 1]); }
      for (const key of all.reverse()) { await page.keyboard.up(key); }
      await page.waitForTimeout(150);
    }
    if (step.hold) { await page.keyboard.down(step.hold[0]); await page.waitForTimeout(step.hold[1]); await page.keyboard.up(step.hold[0]); await page.waitForTimeout(150); }
    if (step.focus) { await page.focus(step.focus); }
    if (step.tapFigure) { const at = await page.evaluate((id) => window.__office.screen(id), step.tapFigure); await page.mouse.click(at.x, at.y); await page.waitForTimeout(300); }
    if (step.touchFigure) { const at = await page.evaluate((id) => window.__office.screen(id), step.touchFigure); await page.touchscreen.tap(at.x, at.y); await page.waitForTimeout(500); }
    if (step.touch) { await page.touchscreen.tap(step.touch[0], step.touch[1]); await page.waitForTimeout(400); }
    if (step.touchEl && await reach(step.touchEl, touchOn)) { await touchOn(step.touchEl); await page.waitForTimeout(500); }
    if (step.touchFloor) { const at = await page.evaluate(([x, z]) => window.__office.floor(x, z), step.touchFloor); out.taps = (out.taps || []).concat([[step.touchFloor, Math.round(at.x), Math.round(at.y), Boolean(at.behind)]]); await page.touchscreen.tap(at.x, at.y); await page.waitForTimeout(100); }
    if (step.tapFloor) { const at = await page.evaluate(([x, z]) => window.__office.floor(x, z), step.tapFloor); await page.mouse.click(at.x, at.y); await page.waitForTimeout(100); }
    if (step.dragEl) {       // press on the middle of an element, push by (dx, dy), hold, release
      const [selector, dx, dy, hold] = step.dragEl; const box = await page.locator(selector).boundingBox();
      const x = box.x + box.width / 2, y = box.y + box.height / 2;
      await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + dx, y + dy, { steps: 5 }); await page.waitForTimeout(hold); await page.mouse.up(); await page.waitForTimeout(200);
    }
    if (step.stickTo) {          // walk to a spot with the walking stick alone: the stick is held and steered toward the next corner of the way
      const [x, z] = step.stickTo; const box = await page.locator('#stick').boundingBox();
      const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
      await page.mouse.move(cx, cy); await page.mouse.down();
      for (let i = 0; i < 400; i++) {
        const now = await page.evaluate(([x, z]) => { const v = window.__office.visitor(), way = window.__office.way(x, z); return { v, next: way[0] || { x, z }, left: Math.hypot(v.x - x, v.z - z) }; }, [x, z]);
        if (now.left < 0.45) { break; }
        const dx = now.next.x - now.v.x, dz = now.next.z - now.v.z, length = Math.hypot(dx, dz) || 1, yaw = now.v.yaw;
        const ahead = (dx * -Math.sin(yaw) + dz * -Math.cos(yaw)) / length, side = (dx * Math.cos(yaw) + dz * -Math.sin(yaw)) / length;
        await page.mouse.move(cx + side * 36, cy - ahead * 36); await page.waitForTimeout(70);
      }
      await page.mouse.up(); await page.waitForTimeout(150);
    }
    if (step.fingerHold) {       // a finger put down at an offset from the middle of a stick, slid to another, held, then lifted or cancelled
      const { on, from, to, ms, cancel } = step.fingerHold; const box = await page.locator(on).boundingBox();
      const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
      const real = (process.env.ENGINE || 'chromium') === 'chromium';
      if (real) {
        const cdp = await context.newCDPSession(page);
        const send = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' || type === 'touchCancel' ? [] : [{ x, y, id: 0 }] });
        await send('touchStart', cx + from[0], cy + from[1]);
        for (let i = 1; i <= 6; i++) { await send('touchMove', cx + from[0] + (to[0] - from[0]) * i / 6, cy + from[1] + (to[1] - from[1]) * i / 6); await page.waitForTimeout(15); }
        await page.waitForTimeout(ms);
        await send(cancel ? 'touchCancel' : 'touchEnd');
        await cdp.detach();
      } else {
        const fire = (type, x, y) => page.evaluate(({ type, x, y }) => {
          if (type === 'pointerdown') { window.__held = document.elementFromPoint(x, y); }
          window.__held.dispatchEvent(new PointerEvent(type, { pointerId: 950, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, bubbles: true, cancelable: true, buttons: type === 'pointerdown' || type === 'pointermove' ? 1 : 0 }));
        }, { type, x, y });
        await fire('pointerdown', cx + from[0], cy + from[1]);
        for (let i = 1; i <= 6; i++) { await fire('pointermove', cx + from[0] + (to[0] - from[0]) * i / 6, cy + from[1] + (to[1] - from[1]) * i / 6); await page.waitForTimeout(15); }
        await page.waitForTimeout(ms);
        await fire(cancel ? 'pointercancel' : 'pointerup', cx + to[0], cy + to[1]);
      }
      await page.waitForTimeout(150);
    }
    if (step.pull) {       // the head of a sheet (or what `on` names) pulled up or down by `by` px in `ms`, held for `rest` ms, and let go: by a real finger (Chromium only) or by the mouse
      const { on, by, across = 0, ms = 120, rest = 0, mouse, cancel, second, probe } = step.pull, box = await page.locator(on).boundingBox(), parts = 6;
      const x = await page.evaluate(() => document.dir === 'rtl') ? box.x + box.width - 24 : box.x + 24, y = step.pull.y === undefined ? box.y + Math.min(box.height / 2, 24) : box.y + step.pull.y;       // (where the words begin: the buttons are at the other end)
      const cdp = mouse ? null : await context.newCDPSession(page), points = (dy) => [{ x: x + across * dy / by, y: y + dy, id: 0 }];
      const send = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
      if (mouse) { await page.mouse.move(x, y); await page.mouse.down(); } else { await send('touchStart', points(0)); }
      for (let i = 1; i <= parts; i++) { if (ms) { await page.waitForTimeout(ms / parts); } if (mouse) { await page.mouse.move(x + across * i / parts, y + by * i / parts); } else { await send('touchMove', points(by * i / parts)); } }
      if (second) { await send('touchStart', [...points(by), { x: x > 200 ? x - 60 : x + 60, y: y + by, id: 1 }]); }
      if (rest) { await page.waitForTimeout(rest); }
      if (probe) { out.probes = (out.probes || []).concat([await page.evaluate(probe)]); }
      if (mouse) { await page.mouse.up(); } else { await send(cancel ? 'touchCancel' : 'touchEnd', []); await cdp.detach(); }
      if (step.pull.after) { out.probes = (out.probes || []).concat([await page.evaluate(step.pull.after)]); }
      await page.waitForTimeout(400);
    }
    if (step.touchDrag || step.pinch) {
      // Chromium: real touch events through the browser's own input pipeline (its protocol), so that
      // what the browser itself does after a drag (a fling, a swallowed click) is part of the test.
      // WebKit has no such door in Playwright: there the same fingers are sent as pointer events
      // dispatched in the page, which exercise the page's handlers but not the browser's gestures.
      const real = (process.env.ENGINE || 'chromium') === 'chromium';
      const cdp = real ? await context.newCDPSession(page) : null;
      const send = real
        ? (type, points) => cdp.send('Input.dispatchTouchEvent', { type: { down: 'touchStart', move: 'touchMove', up: 'touchEnd' }[type], touchPoints: type === 'up' ? [] : points.map(([x, y], id) => ({ x, y, id })) })
        : (type, points) => page.evaluate(({ type, points }) => {
          window.__fingers = window.__fingers || {};
          points.forEach(([x, y], id) => {
            if (type === 'down') { window.__fingers[id] = document.elementFromPoint(x, y); }
            const target = window.__fingers[id];
            if (target) { target.dispatchEvent(new PointerEvent('pointer' + type, { pointerId: 900 + id, pointerType: 'touch', isPrimary: id === 0, clientX: x, clientY: y, bubbles: true, cancelable: true, buttons: type === 'up' ? 0 : 1 })); }
            if (type === 'up') { delete window.__fingers[id]; }
          });
        }, { type, points });
      const frames = 8;
      if (step.touchDrag) {
        const [x, y, dx, dy] = step.touchDrag;
        await send('down', [[x, y]]);
        for (let i = 1; i <= frames; i++) { await send('move', [[x + dx * i / frames, y + dy * i / frames]]); await page.waitForTimeout(20); }
        await send('up', [[x + dx, y + dy]]);
      } else {
        const [x, y, from, to] = step.pinch;       // two fingers on one line through (x, y), from `from` px apart to `to`
        await send('down', [[x - from / 2, y], [x + from / 2, y]]);
        for (let i = 1; i <= frames; i++) { const half = (from + (to - from) * i / frames) / 2; await send('move', [[x - half, y], [x + half, y]]); await page.waitForTimeout(20); }
        await send('up', [[x - to / 2, y], [x + to / 2, y]]);
      }
      if (cdp) { await cdp.detach(); }
      await page.waitForTimeout(200);
    }
    if (step.mouseDrag) { const [x, y, dx, dy] = step.mouseDrag; await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + dx, y + dy, { steps: 6 }); await page.mouse.up(); await page.waitForTimeout(200); }
    if (step.wheel) { await page.mouse.move(step.wheel[0], step.wheel[1]); await page.mouse.wheel(0, step.wheel[2]); await page.waitForTimeout(200); }
    // Which of these controls never come into the window, whole and free to be pressed, when somebody scrolls with a wheel or a
    // finger from the top to the end. Never by focus: a focus brings a button into view also where nobody can scroll to it.
    if (step.unreached) {
      const { within, want, by } = step.unreached, cdp = by === 'finger' ? await context.newCDPSession(page) : null;       // (WebKit has no such door: that test is not run there, and the run says so)
      {
        const look = () => page.evaluate(([within, want]) => {
          const room = document.querySelector(within), box = room.getBoundingClientRect(), all = [...room.querySelectorAll(want)].filter((e) => e.checkVisibility() && getComputedStyle(e).visibility !== 'hidden');
          const seen = all.filter((e) => { const r = e.getBoundingClientRect(), at = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1 && at && (at === e || e.contains(at) || (at.closest('label') && at.closest('label').contains(e))); });
          const name = (e) => e.id || e.value || e.textContent.trim() || e.getAttribute('aria-label');
          return { all: all.map(name), seen: seen.map(name), at: room.scrollTop, x: box.left + box.width / 2, top: Math.max(0, box.top), high: Math.min(innerHeight, box.bottom) - Math.max(0, box.top) };
        }, [within, want]);
        await page.evaluate((s) => { document.activeElement.blur(); document.querySelector(s).scrollTop = 0; }, within); await page.waitForTimeout(200);
        const found = new Set(); let now = await look(), before = -1, turns = 0;
        for (now.seen.forEach((name) => found.add(name)); now.at !== before && turns < 80; turns++) {
          before = now.at;
          const from = now.top + now.high * 0.7, by_ = Math.max(24, now.high * 0.3);
          if (by === 'wheel') { await page.mouse.move(now.x, now.top + now.high / 2); await page.mouse.wheel(0, by_); } else {
            const send = (type, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: now.x, y, id: 0 }] });
            await send('touchStart', from);
            for (let i = 1; i <= 8; i++) { await send('touchMove', from - (by_ + 16) * i / 8); await page.waitForTimeout(20); }       // (the first pixels only tell a drag from a tap)
            await page.waitForTimeout(120); await send('touchEnd');
          }
          await page.waitForTimeout(250); now = await look(); now.seen.forEach((name) => found.add(name));
        }
        out.probes = (out.probes || []).concat([{ count: now.all.length, never: now.all.filter((name) => !found.has(name)), turns }]);
        if (cdp) { await cdp.detach(); }
      }
    }
    if (step.twice) { await page.evaluate((selector) => { const b = document.querySelector(selector); b.click(); b.click(); }, step.twice); await page.waitForTimeout(250); }
    if (step.touchSign) { const at = await page.evaluate((text) => { const sign = window.__office.signs().find((s) => s.name === text && s.rect); const box = document.querySelector('#scene').getBoundingClientRect(); return sign ? { x: box.left + (sign.rect.x + 1) / 2 * box.width, y: box.top + (1 - sign.rect.y) / 2 * box.height } : null; }, step.touchSign); if (!at) { throw new Error('sign not shown: ' + step.touchSign); } await page.touchscreen.tap(at.x, at.y); await page.waitForTimeout(100); }
    if (step.during) {       // what is on this part of the screen while something happens: the script runs, pictures are taken without a pause for `ms` and five at least (a busy machine takes few), and their colours are counted afterwards
      const [x, y, width, height] = step.part, shots = [], started = Date.now();
      await page.evaluate(step.during);
      while (Date.now() - started < step.ms || shots.length < 5) { shots.push(await page.screenshot({ clip: { x, y, width, height } })); }
      const eye = await (await browser.newContext()).newPage(), found = [];
      for (const shot of shots) { found.push(await eye.evaluate(countColours, 'data:image/png;base64,' + shot.toString('base64'))); }
      await eye.context().close(); out.probes = (out.probes || []).concat([found]);
    }
    if (step.probe) { out.probes = (out.probes || []).concat([await page.evaluate(step.probe)]); }
    if (step.doubleClick) { await page.mouse.dblclick(step.doubleClick[0], step.doubleClick[1]); await page.waitForTimeout(250); }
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
    if (step.doubleTouch) {       // the same place tapped twice, `gap` ms apart: a person who is not sure the first tap worked
      const [selector, gap] = step.doubleTouch; const box = await page.locator(selector).boundingBox();
      const x = box.x + box.width / 2, y = box.y + box.height / 2;
      await page.touchscreen.tap(x, y); await page.waitForTimeout(gap); await page.touchscreen.tap(x, y); await page.waitForTimeout(300);
    }
    // (nor is a control behind an open sheet there to be pressed)
    const behind = step.touchElIf && await page.evaluate((s) => { const sheet = document.querySelector('dialog[open]:not([data-beside])'), one = document.querySelector(s); return Boolean(sheet && one && !sheet.contains(one)); }, step.touchElIf);
    if (step.touchElIf && !behind && await reach(step.touchElIf, touchOn)) {         // a control that only some versions of the page have, or that shows only sometimes
      const box = await page.locator(step.touchElIf).boundingBox().catch(() => null);
      if (box) { await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2); await page.waitForTimeout(500); }
    }
    if (step.turnTo !== undefined) { await page.evaluate((yaw) => window.__office.turnTo(yaw), step.turnTo); await page.waitForTimeout(150); }
    // a sheet that has just opened takes no press for 0.6 s: a test's next step waits as a person's would
    if (sheetBefore !== null && !step.doubleTouch) { const now = await openSheet(); if (now && now !== sheetBefore) { await page.waitForTimeout(700); } }
    if (step.waitStill) { await still(step.waitStill === true ? 0 : step.waitStill); }
    if (step.frameTime) { out.frameTime = await page.evaluate((n) => window.__office.frameTime(n), step.frameTime); }
    if (step.axe) {       // the accessibility checker, over the page as it is now: [state, rule, impact, how many, the first place]
      await page.evaluate(require('fs').readFileSync(require('path').join(__dirname, 'vendor', 'axe.min.js'), 'utf8'));
      const found = await page.evaluate(() => window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] } })
        .then((r) => ({ passes: r.passes.length, faults: r.violations.map((v) => [v.id, v.impact, v.nodes.length, v.nodes[0].target.join(' '), v.nodes[0].failureSummary.slice(0, 200)]) })));
      (out.axe = out.axe || {})[step.axe] = found;
    }
    if (step.tab) {        // the same browser, another tab: open an address there, do something, close it
      const other = await context.newPage(); await other.goto(base + step.tab[0], { waitUntil: 'load' }); await other.waitForTimeout(400);
      await other.evaluate(step.tab[1]); await other.waitForTimeout(300); await other.close();
    }
    if (step.colours) {       // how many colours are on this part of the screen, as somebody sees it (what is read back from the canvas would draw it first); `tries`: looked at again so often, 0.1 s apart, until there is a picture
      const [x, y, width, height] = step.colours;
      if (!out.eye) { Object.defineProperty(out, 'eye', { value: await (await browser.newContext()).newPage(), enumerable: false }); }
      let seen = 0;
      for (let i = 0; i < (step.tries || 1) && seen <= 12; i++) {
        if (i) { await page.waitForTimeout(100); }
        const shot = await page.screenshot({ clip: { x, y, width, height } });
        seen = await out.eye.evaluate(countColours, 'data:image/png;base64,' + shot.toString('base64'));
      }
      out.probes = (out.probes || []).concat([seen]);
    }
    if (step.digest) { const [x, y, width, height] = step.digest; out.probes = (out.probes || []).concat([require('crypto').createHash('sha256').update(await page.screenshot({ clip: { x, y, width, height } })).digest('hex')]); }       // this part of the screen as somebody sees it: is it still the same picture?
    if (step.shot) { await page.screenshot({ path: step.shot }); }
    if (step.snap) { out.snaps[step.snap] = await snapshot(page, requests); }
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
