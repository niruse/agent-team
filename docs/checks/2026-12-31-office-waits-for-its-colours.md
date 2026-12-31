# Release: the office waits for its colours

- Kind: fix
- Reason: in WebKit the whole office was grey until the page was loaded again, when the stylesheet came after the script; seen on the live demo, once in seven first loads
- Tests: run 52904242883 on 40204a3

| Role | Commit | Verdict | Date |
|---|---|---|---|
| accessibility-and-privacy | 40204a3 | pass with lows | 2026-12-31 |
| qa-tester | 40204a3 | pass with lows | 2026-12-31 |
| mobile-tester | 40204a3 | pass | 2026-12-31 |

**What changed.** The scene starts when every stylesheet is there and the colours and letters can be read, or after three seconds. What is missing then is asked for once more, and the scene is painted and measured again when it comes. When the colours never come, the line that the office cannot be shown in 3D stands there, with the link to the list.

**Where the fault came from.** The script took a grey for every colour that it could not read, and nothing read them again. With `office.css` held back for 1.5 seconds the versions before (b0de7db, 45c99d4) are grey every time in WebKit, and right in Chromium.

**On Android:** run 52904242744 on 40204a3, green

**Known, and left for the next version**

- Between three seconds and the arrival of a very late stylesheet the office can still be seen in grey; after that it is right.
- With `board.css` missing, "cannot be shown in 3D" and "Loading the office…" stand one under the other. With any one stylesheet missing the office starts about three seconds later.
- When the colours never come, or `a11y.css` does not, only the general sentence about a fault is said aloud.
- Not from this fix, and live already: on a full board some late people near the one just visited have no mark after the card is closed.

**By hand:** the search for private words (nothing found) and the comparison with the other project (4 passed), on 40204a3.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
