# Release: names in the page's language, and the accessibility blockers

- Kind: fix
- Reason: employees' names in the wrong language on a real board, and the accessibility veto H1–H3; no flag, route or dependency

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | 926351b | pass with lows | 2026-12-30 |
| translator | 926351b | pass with lows | 2026-12-30 |
| mobile-tester | 926351b | pass with lows | 2026-12-30 |
| accessibility-and-privacy | 926351b | pass with findings | 2026-12-29 |
| security-defender | 926351b | pass with lows | 2026-12-29 |

After 926351b only pictures in `docs/screens/` and this file were added.

**Tests on 926351b,** in a fresh clone, in Chromium and WebKit: 1066 passed, 2 skipped. The two skipped tests
compare this code with another project, which is not part of this repository.

**Correction, after the release (2026-12-30).** In that run the 31 tests of `tests/test_names_browser.py` ran in
Chromium only: the list of files that run in both engines did not have the new file. They were then run in WebKit on
the released code: 31 passed. Every file named `test_*browser.py` now runs in both.

**The operator's decisions**

- The list page does not show rank, tokens, actions, returns and "To improve", which the office does (M1 of the
  accessibility review). This release goes out without them, and only this one (rule 16; 2026-12-29, 23:04). They
  are completed in the version with the new look.
- The accessibility menu of this app comes in the version with the new look (rule 20; 2026-12-29, 22:40).

**Not checked**

- a real phone (the operator checks three things on a phone after the release)
- a real screen reader
- high contrast on a real Windows computer
- zoom in WebKit
