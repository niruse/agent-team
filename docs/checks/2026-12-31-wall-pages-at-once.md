# Release: the CEO's screen shows a pressed page at once

- Kind: fix
- Reason: in WebKit the screen showed the page or the filter from before the press for one to four seconds, so somebody could press again and pass over a page
- Tests: run 52894986077 on 932a496

| Role | Commit | Verdict | Date |
|---|---|---|---|
| accessibility-and-privacy | 932a496 | pass with lows | 2026-12-31 |
| qa-tester | 932a496 | pass | 2026-12-31 |
| mobile-tester | 932a496 | pass | 2026-12-31 |

**What changed**

1. Every new drawing of the CEO's screen is followed by two more frames, in the one place that draws it: pages, filters and new data.
2. The buttons on the screen take a finger up to 12 px outside, below the screen's edge too. A finger just under them walked the visitor up to the screen before.

**Found by** the mobile tester and the usability tester on a57e78c. The filters had the same fault in the version before.

**On Android:** run 52894985904 on 932a496, green

**By hand:** the search for private words (nothing found) and the comparison with the other project (4 passed), on the joined commit.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).

**To look at on a real iPhone:** the CEO's room, "All employees", then "more" a few times: does each page come at once?
