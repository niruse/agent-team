# Release: the accessibility menu, view buttons, and the review fixes

- Kind: version

| Role | Commit | Verdict | Date |
|---|---|---|---|

The table is empty until the roles have checked the candidate. All twelve give a verdict; none is skipped.

**Tests so far, by the developer.** The complete run on the candidate is the tester's, in a fresh clone; its result
belongs here when it is there.

| Commit | What ran | Chromium | WebKit |
|---|---|---|---|
| 4f70a75 | the tests of the menu, and axe-core | 204 passed | |
| 4f70a75 | every browser test | | 552 passed, 10 failed |
| 7dbfea0 | the older browser tests | 358 passed | |
| f659d6f, the first candidate | the new tests of that round, and the older ones about the same parts | 171 passed | 171 passed |
| 6439097, on its files just before they were committed | the new tests of the last round, and the older ones about the buttons, the notices, the menu, the joysticks and the journeys | 196 passed | 196 passed |

The ten failures had two causes. Eight: the test at 400% zoom looked before WebKit had scrolled; it waits now, and
still fails when the scrolling is switched off. Two: a test did not expect the new note about a department without a
sign. All ten passed in both engines after the corrections.

The office's script changed after each of these rows but the last, so only the last one is about the app of this
candidate. The tests of the last row and the tests that need no browser ran with the packages of `requirements-dev.lock`,
on Python 3.13.18.

**The complete run on GitHub** (run 52710285333 on 5f3e756, 2026-12-30, 13 minutes; docs/parallel-tests.md). The tests
without a browser passed. Of 601 browser tests in each engine 594 passed and 7 failed, the same ones in Chromium and in
WebKit. The letters of GitHub's machines are wider (DejaVu Sans) than those of the machine the tests were written on
(Inter); with DejaVu Sans the same numbers came out here. The app did not change for them:

- 5 in each engine, at 400% zoom in English: "CEO room" stood below the edge of the window. The buttons scroll there, and
  it is reached. The tests asked for it to be in the window without scrolling; now they ask that every button is reached.
  On 7690cfd, where it could not be reached, they fail.
- 1 in each engine: a bubble was 312 wide where a test allowed 300. Nothing is cut: it is as wide as its longest line and
  its edges. The test now measures that line itself. It fails when the bubble is 10 wider.
- 1 in each engine: on a phone the tasks began 10 px later than a test allowed. The test now compares with the list when
  everybody is shown. It fails when 12 people who are free are listed instead of 3.

These tests now run twice, in the machine's own letters and in DejaVu Sans. The other browser tests ran on GitHub's
machines too. Three tests need something private (`LOCAL_ONLY` in `tools/parts.py`) and are run where the project is
worked on, as are the tests without a browser.

**A correction to the last release's file** (`2026-12-30-names-and-accessibility.md`; written here because the gate
allows one changed check file in a release). In that release's run the 31 tests of `tests/test_names_browser.py` ran in
Chromium only: the list of files that run in both engines did not have the new file. They were then run in WebKit on
the released code: 31 passed. Every file named `test_*browser.py` now runs in both.

**The operator's decisions**

- The public demo is released without an accessibility statement and without a contact (S1 of
  `team/checklists/accessibility-and-privacy.md`). Both are to be completed by 2027-01-10 (2026-12-30, 07:54).
- The public demo is released without a privacy page (S2). What is stored and logged is described in the README, under
  "What is stored in the browser" and "Logs". The page is to be completed by 2027-01-10 (2026-12-30, 09:17).

**Not checked**

- a real screen reader
- a real phone
- high contrast on a real Windows computer

**Blocked and corrected.** The accessibility reviewer blocked 0ec25dd (M9): choosing "Large cursor" made the browser fetch
its picture, which no other browser did, so the choice could be seen from outside. Every page with the menu now fetches it
for everybody. The older test counted no request for a static file and never chose that option; now the requests are
counted at the server, for every option and on every kind of page.

**For the next version**

- The gate prints `FEATURE_A` for `FEATURE_A11Y_MENU`: the name of a flag stops at a digit. Only the message is wrong.
- The gate should also watch `tests/browser/vendor/*` as a dependency; today it watches `app/static/vendor/*` only.
- Requests that are refused early (no proxy secret, a strange host, a method other than GET and HEAD, a long query) are not
  counted in the rate limit.
- The gate counts a corrected older check file as a second one for the release and stops.
- The search for a free place for a tag (`placeBubbles` in `app/static/office.js`) goes over a grid for each tag that
  would lie under a button, in every frame that is drawn.
