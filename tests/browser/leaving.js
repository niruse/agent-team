// WebKit says "... due to access control checks" about a request of the page's own that it cut off because the page was being left
// or loaded again (seen once in a run on GitHub, 2026-12-30). Nobody sees it and nothing is wrong. Exactly this one sentence, about this
// server's own board, and only between the start of the next page and its end; everything else stays a finding.
const cutOff = (text, base, leaving) => {
  const host = new URL(base).host.replace(/[.]/g, '\\.');
  return Boolean(leaving) && new RegExp('^(?:Fetch API cannot load )?(?:http:/)?/' + host + '/api/board\\?lang=(?:en|he) due to access control checks\\.$').test(text);
};
module.exports = { cutOff, watch(page, base) {
  let leaving = false;
  page.on('request', (r) => { if (r.isNavigationRequest() && r.frame() === page.mainFrame()) { leaving = true; } });
  page.on('load', () => { leaving = false; });
  return (text) => cutOff(text, base, leaving);
} };
