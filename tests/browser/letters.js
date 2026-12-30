// The page in other letters than this machine's, for example wider ones: a visitor may have any (LETTERS="DejaVu Sans").
// A browser says nothing when it does not have them and takes others, and then the test looks at the wrong thing: that is an error here.
module.exports = async (page) => {
  const name = process.env.LETTERS;
  if (!name) { return; }
  const there = await page.evaluate((name) => {
    const ctx = document.createElement('canvas').getContext('2d'), wide = (font) => { ctx.font = '100px ' + font; return ctx.measureText('mmmiiiWWW').width; };
    return wide('"' + name + '", monospace') === wide('"' + name + '", serif') && wide('monospace') !== wide('serif');
  }, name);
  if (!there) { throw new Error('the letters "' + name + '" are not on this machine, or cannot be told from others: this test needs them'); }
  await page.addInitScript((name) => {
    const put = () => { const root = document.documentElement; if (root && !root.style.getPropertyValue('--font')) { root.style.setProperty('--font', '"' + name + '"'); } return Boolean(root); };
    if (!put()) { new MutationObserver((_, watch) => { if (put()) { watch.disconnect(); } }).observe(document, { childList: true }); }
  }, name);
};
