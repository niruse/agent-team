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
| the candidate | the new tests of the last round, and the older ones about the same parts | 171 passed | 171 passed |

The ten failures had two causes. Eight: the test at 400% zoom looked before WebKit had scrolled; it waits now, and
still fails when the scrolling is switched off. Two: a test did not expect the new note about a department without a
sign. All ten passed in both engines after the corrections.

The candidate has a change to the office's script after the first three rows, so they do not count for it. The tests
of the last row and the tests that need no browser ran with the packages of `requirements-dev.lock`, on Python 3.13.18.

**A correction to the last release's file** (`2026-12-30-names-and-accessibility.md`; written here because the gate
allows one changed check file in a release). In that release's run the 31 tests of `tests/test_names_browser.py` ran in
Chromium only: the list of files that run in both engines did not have the new file. They were then run in WebKit on
the released code: 31 passed. Every file named `test_*browser.py` now runs in both.

**The operator's decisions**

- The public demo is released without an accessibility statement and without a contact (S1 of
  `team/checklists/accessibility-and-privacy.md`). Both are to be completed by 2027-01-10 (2026-12-30, 07:54).

**Not checked**

- a real screen reader
- a real phone
- high contrast on a real Windows computer

**For the next version**

- The gate prints `FEATURE_A` for `FEATURE_A11Y_MENU`: the name of a flag stops at a digit. Only the message is wrong.
- The gate should also watch `tests/browser/vendor/*` as a dependency; today it watches `app/static/vendor/*` only.
- The gate counts a corrected older check file as a second one for the release and stops.
- The search for a free place for a tag (`placeBubbles` in `app/static/office.js`) goes over a grid for each tag that
  would lie under a button, in every frame that is drawn.
