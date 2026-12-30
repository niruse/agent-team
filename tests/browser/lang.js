// Drives any page of the service for tests/test_language_browser.py: which language it is in, what
// text a person sees, where things sit, and the language switch by mouse, by touch and by keyboard.
// Environment: VIEWPORT, SCHEME, TOUCH=1, ENGINE (chromium or webkit). The browser itself prefers
// Hebrew (locale he-IL), so a page that guessed from it would be seen.
const path = process.env.PLAYWRIGHT_PATH || 'playwright';
const engine = require(path)[process.env.ENGINE || 'chromium'];

const snapshot = (page) => page.evaluate(() => {
  const all = (s) => [...document.querySelectorAll(s)];
  const box = (el) => { const { left, right, top, bottom } = el.getBoundingClientRect(); return { left, right, top, bottom }; };
  const visible = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  const words = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const el = node.parentElement;
    if (node.textContent.trim() && visible(el) && !el.closest('.lang, script, noscript')) { words.push(node.textContent.trim()); }
  }
  all('[aria-label]').forEach((el) => { if (visible(el)) { words.push(el.getAttribute('aria-label')); } });
  all('[title]').forEach((el) => { if (visible(el)) { words.push(el.getAttribute('title')); } });
  const office = window.__office || null, doc = document.documentElement, first = document.querySelector('.card__title, .row__link');
  return {
    lang: doc.lang, dir: doc.dir, direction: getComputedStyle(document.body).direction, path: location.pathname + location.search, title: document.title, words,
    canvasWords: office ? [...office.signs().map((s) => s.text), ...office.figures().flatMap((f) => (f.text ? [f.text.name, f.text.second, f.text.strip] : []))].filter(Boolean) : [],
    options: all('.lang__option').map((el) => ({ text: el.textContent, lang: el.lang, current: el.getAttribute('aria-current'), box: box(el), visible: visible(el),
      onTop: (() => { const b = box(el), at = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2); return at === el; })() })),
    focus: document.activeElement ? { lang: document.activeElement.lang, classes: document.activeElement.className, outline: getComputedStyle(document.activeElement).outlineStyle } : null,
    overflow: doc.scrollWidth - doc.clientWidth, width: innerWidth, height: innerHeight,
    first: first ? box(first) : null,
    sheet: document.querySelector('dialog[open]:not([data-beside])') ? box(document.querySelector('dialog[open]:not([data-beside])')) : null,
    // (the number of notices is a badge on the corner of its button, not a part of its words; the way to the list is seen only with the focus)
    buttons: all('.hud .btn').filter((el) => visible(el) && !el.matches('.to-list:not(:focus)')).map((el) => {
      const count = el.querySelector('.menu__count'), shown = count && count.style.display;
      if (count) { count.style.display = 'none'; }
      const cut = el.scrollWidth > el.clientWidth + 1;
      if (count) { count.style.display = shown; }
      return { text: el.textContent.trim(), cut, box: box(el) };
    }),
    pads: all('.pad').filter(visible).map(box),
    wall: office ? office.wall() : null, visitor: office ? office.visitor() : null, bubbles: office ? office.figures().filter((f) => f.box).length : 0,
  };
});

(async () => {
  const base = process.argv[2], steps = JSON.parse(process.argv[3]);
  const [width, height] = (process.env.VIEWPORT || '390x844').split('x').map(Number);
  const browser = await engine.launch();
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: process.env.SCHEME || 'light', locale: 'he-IL', hasTouch: process.env.TOUCH === '1' });
  const page = await context.newPage();
  const out = { snaps: {}, console: [], polls: [], cookies: [] };
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/ReadPixels|Failed to load resource/.test(m.text())) { out.console.push(m.type() + ': ' + m.text()); } });
  page.on('pageerror', (e) => out.console.push('pageerror: ' + e.message));
  page.on('request', (r) => { const url = new URL(r.url()); if (url.pathname === '/api/board') { out.polls.push(url.search); } });
  const settle = async () => {
    await page.waitForLoadState('load');
    if (await page.$('#scene')) { await page.waitForFunction(() => window.__office && !document.querySelector('#scene').hidden, null, { timeout: 60000 }); }
    await page.waitForTimeout(300);
  };
  // What stands in the office's menu is reached as a visitor reaches it: the menu first, then down to it.
  const reach = async (selector) => {
    const it = page.locator(selector).first();
    if (!(await it.isVisible()) && await page.locator('#menu-open').isVisible()) { const b = await page.locator('#menu-open').boundingBox(); await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await page.waitForTimeout(800); }
    await it.scrollIntoViewIfNeeded(); await page.waitForTimeout(100);
  };
  const middle = async (selector) => { await reach(selector); const b = await page.locator(selector).first().boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  for (const step of steps) {
    if (step.goto !== undefined) { await page.goto(base + step.goto); await settle(); }
    if (step.reach) { await reach(step.reach); }
    if (step.reload) { await page.reload(); await settle(); }
    if (step.back) { await page.goBack(); await settle(); }
    if (step.mouse) { await page.mouse.click(...await middle(step.mouse)); await page.waitForTimeout(600); await settle(); }
    if (step.touch) { await page.touchscreen.tap(...await middle(step.touch)); await page.waitForTimeout(900); await settle(); }
    if (step.keyboard) {          // from the top of the page with Tab alone until the option has the focus, then Enter
      await page.evaluate(() => { if (document.activeElement) { document.activeElement.blur(); } });
      const tab = (process.env.ENGINE === 'webkit') ? 'Alt+Tab' : 'Tab';       // WebKit walks the links with Alt+Tab unless a setting says otherwise
      let reached = false;
      for (let i = 0; i < 40 && !reached; i++) { await page.keyboard.press(tab); reached = await page.evaluate((lang) => document.activeElement.matches('.lang__option') && document.activeElement.lang === lang, step.keyboard); }
      if (!reached) { throw new Error('the switch was not reached by keyboard'); }
      out.snaps[step.keyboard + '-focused'] = await snapshot(page);
      await page.keyboard.press('Enter'); await page.waitForTimeout(600); await settle();
    }
    if (step.poll) { await page.waitForResponse((r) => new URL(r.url()).pathname === '/api/board', { timeout: 30000 }); await page.waitForTimeout(300); }
    if (step.fontSize) { await page.evaluate((size) => { document.documentElement.style.fontSize = size; }, step.fontSize); await page.waitForTimeout(300); }
    if (step.wait) { await page.waitForTimeout(step.wait); }
    if (step.shot) { await page.screenshot({ path: step.shot, fullPage: Boolean(step.full) }); }
    if (step.snap) { out.snaps[step.snap] = await snapshot(page); }
  }
  out.cookies = (await context.cookies()).map((c) => ({ name: c.name, value: c.value, httpOnly: c.httpOnly }));
  await browser.close();
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
