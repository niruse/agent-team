# Release: every count on the CEO's screen, and pages that count what is seen

- Kind: fix
- Reason: the CEO's screen left out the last count without a word (in Hebrew "2 off"), and sideways a page said fewer people than were seen
- Tests:

| Role | Commit | Verdict | Date |
|---|---|---|---|

**What changed**

1. Every count is on the CEO's screen: in one row, a little smaller, and in two rows when that is not enough. Before, the last one was left out without a word.
2. On the first page of everybody the button that leads back says "Overview" ("לסקירה") and not "Previous".
3. On a phone held sideways a page counts every column that is wholly seen, so "1–2 of 45" no longer stands beside more people than that.
4. A name with letters of the other direction keeps its parts in the right order, also when it is drawn in WebKit.
5. Rules and lessons: after each release the live page is looked at as a first visit, in WebKit too (runbook, step 10); a script that reads colours waits for its stylesheet; nothing is pushed to a test branch
   while its run is needed; the pictures of a README are taken in one go.
6. The five Hebrew pictures in which the CEO's screen is seen are taken again; the English ones did not change.

No package, no served library and no workflow changed. No feature and no address was added.

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | Points 1 to 4, each with the fault put back; the full run and the Android run |
| translator | "Overview" and "לסקירה"; the counts in Hebrew, all of them; names of both directions, in WebKit |
| mobile-tester | Points 1 to 3, upright and sideways |
| accessibility-and-privacy | Points 1 and 3 with large text; what is said aloud when a page turns |
| security-defender | Point 5: the runbook |

**On Android:** run … on …

**The complete runs on GitHub.** To be filled.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
