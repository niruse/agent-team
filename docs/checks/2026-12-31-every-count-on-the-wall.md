# Release: every count on the CEO's screen, a mark for everybody late, and words when a file does not come

- Kind: version
- Tests: run 52925765482 on 1efd382

| Role | Commit | Verdict | Date |
|---|---|---|---|
| legal-advisor | 1efd382 | pass | 2026-12-31 |
| documentation-writer | 1efd382 | pass with lows | 2026-12-31 |
| vulnerability-researcher | 1efd382 | pass | 2026-12-31 |
| security-defender | 1efd382 | pass with lows | 2026-12-31 |
| usability-tester | 1efd382 | pass with lows | 2026-12-31 |
| penetration-tester | 1efd382 | pass with lows | 2026-12-31 |
| code-reviewers | 1efd382 | pass with lows | 2026-12-31 |
| translator | 1efd382 | pass | 2026-12-31 |
| performance-tester | 1efd382 | pass | 2026-12-31 |
| accessibility-and-privacy | 1efd382 | pass with lows | 2026-12-31 |
| mobile-tester | 1efd382 | pass | 2026-12-31 |
| qa-tester | 1efd382 | pass with lows | 2026-12-31 |

**What is new, since e948a40**

*The CEO's screen*

1. Every count is there: in one row, a little smaller, and in two rows when that is not enough. Before, the last one was left out without a word (in Hebrew "2 off").
2. On the first page of everybody the button that leads back says "Overview" ("מבט כללי") and not "Previous".
3. On a phone held sideways a page counts every column that is wholly seen, so "1–2 of 45" no longer stands beside more people than that.
   With the counts in two rows the filters of the pages are lower, so that the rows of names stay high enough to press. "And n more" stands whole and on nothing, and everybody who is free is counted, at every text size.
4. A name with letters of the other direction keeps its parts in the right order, also when it is drawn in WebKit.

*In the office*

5. **Nobody late or stuck who can be seen goes without a mark,** on a full board too. It stands at the nearest free place, however far, with a line to its person: never on another person's name or mark, never on the visited face or between it and its bubble.
   **Whoever is under an open sheet, or outside the picture, has none**; it comes back when the sheet closes. Where a crowd leaves no other place, a mark may stand on the face of somebody else. In a window so small that no place at all is free there is none.
   A press on a mark or a name opens its own card, however far away its person is.

*When a file does not come*

6. Whoever has chosen accessibility options is told, on the page and aloud, when they could not be loaded: in the office, on the list and on the error pages. Whoever has chosen nothing is told nothing.
7. Where the office cannot be shown in 3D, it is said aloud that the list has the same data, and "Loading the office…" goes.
8. The office starts without `a11y-first.js`, by what the device asks for. A missing stylesheet that has nothing to do with the scene no longer holds it back for three seconds, nor does one that failed early.
   Without `clear-view.js`, or without `board.css`, there are words and the link to the list, and not "Loading the office…" for good.

*Rules and lessons*

9. After each release the live page is looked at as a first visit, in WebKit too (runbook, step 10). A script that reads colours waits for its stylesheet. Nothing is pushed to a test branch while its run is needed. The pictures of a README are taken in one go.
10. The reverse engineer first writes down whose a target is and by which permission it may be examined, and stops without one; looks which tools are there already, and installs nothing for it without a yes.
    The idea is credited in the role's file; no text and no code was copied.

11. **Scheduled work** (`team/scheduled-work.md`): how a task that starts by itself, and that nobody watches, works as the team: a light route with one checker for a task that only reads, the full route for one that changes something.
    Its stored instruction is its limit and never an approval; what always waits for the operator waits there too, also with `Route: off`. The page is one of the documents that permit or forbid, so a change in it asks the security defender and is never "documentation only" (`GATE` and `BINDING` in the gate).
12. A role of which nothing is seen (only characters without width, soft hyphens or fillers) counts as missing, and the person's id is shown. The same holds for every other text of a board file. What joins letters and emoji inside a word stays.

**Pictures.** All 22 of `docs/screens` that the picture command makes are taken again in one go. Something new shows on the CEO's screen in Hebrew (point 1; the red card leaves out its last line, so that "and 1 more" stands free) and in English
(one free department more by name). In the others only times of day, and small spots of the drawing, differ.

No package, no served library, no workflow and no setting changed, and no address was added.

**What each role looks at first.** All twelve look again, only at the difference from 1068490: `git diff 1068490 <this commit>`.

| Role | What |
|---|---|
| qa-tester | Points 1 to 8 and 12, each with the fault put back; the full run and the Android run |
| code-reviewers | Points 5 to 8: who counts as seen, the places a mark may take, the event between `a11y.js` and the two pages, the office without `a11y-first.js` |
| usability-tester | Points 1, 2 and 5: whether the counts are understood, whether "Overview" is, and whose a mark is when it stands further away |
| mobile-tester | Points 1 to 3 and 5, upright and sideways; the notice of point 6 on a narrow phone |
| performance-tester | Point 5: the frame time on a full board, and whether names are placed as fast as on e948a40; point 8: the time to the first picture |
| accessibility-and-privacy | Points 6 and 7: what is said aloud, and once only; points 1 and 3 with large text; that the choices stay in the browser |
| translator | "Overview" and "מבט כללי"; the two new sentences (`live_no_3d`, `live_a11y_failed`); all counts in Hebrew; names of both directions |
| security-defender | Points 6 and 8: what is read from the browser's store and written on the page; points 9 to 11: the runbook, the role, the page on scheduled work and the gate's lists |
| penetration-tester | Point 6: a store with foreign or broken content; names and roles from a board file in the new places; point 12 |
| vulnerability-researcher | That no package and no library changed; point 10: no tool of the credited repository is installed or recommended |
| documentation-writer | `docs/office-spec.md` against what is seen; the pictures; the reverse engineer's file; the page on scheduled work and the README's part on it |
| legal-advisor | Point 10: the credit and the licence, and that nothing was copied |

**Found on 1068490, and what became of it.** Eleven roles passed it with lows or one medium finding, and one blocked it. Those verdicts are for that commit; the table above is for this one.

| Role | What it found | Now |
|---|---|---|
| accessibility-and-privacy | **Block:** on the CEO's screen with text of 150% and more, "and 3 more" ran off the edge and read "and 3 m" (live has it too) | Corrected: "and n more" is given its room first, and one department fewer is named where it has none. Tested for every filter, at 100, 150 and 200%, in both languages and both sets of letters |
| accessibility-and-privacy | Without `board.css`: "Loading…" for good when the readable letters are chosen, and an empty "!" button without a name | The first is corrected. Of the button only the sign is gone: an empty frame without a name is still seen without `board.css` (left, see "Known") |
| usability-tester | **Medium:** marks of people behind an open card stood in the narrow picture beside it, on others' names and on each other | Corrected: point 5 |
| usability-tester | Another person's name tag between the visited head and its bubble; in Hebrew "and 3 more" almost on the line above it | Corrected |
| qa-tester | Marks on one another with 60 people late; the overlap checker reported marks on names; in Hebrew "and 31 more" on the line above it | Corrected: no mark is put on another any more, and the checker was not loosened |
| qa-tester | With 60 late on a phone the visited person has a small tag, while somebody else has the large bubble (live too) | Left, see "Known" |
| code-reviewers | A strip of the scene beside "cannot be shown" in a tab opened behind; a stylesheet that failed early cost three seconds; without `clear-view.js` the office never came | Corrected |
| mobile-tester | A mark of somebody more than 14 m away opened another card or none; rows of names 19 px high at 320x568 | Corrected: every name and mark is found; 24 px and more |
| performance-tester | Names were placed up to four times more slowly in crowded views, because of one more field in a list | Corrected: the field is gone. To be measured again |
| penetration-tester | A role of invisible characters left a person without a name | Corrected: point 12 |
| security-defender | The page on scheduled work was not guarded by the gate; whose word a permission is; text in a target; which page is looked at after a release | Corrected: points 9 to 11 |
| vulnerability-researcher | The credited repository was named without a word that nobody checked it | Corrected |
| legal-advisor | The line on S1 and S2; the vendor's terms before the work starts; the credit more exactly | Corrected |
| translator | On the error page the notice touched the message; in WebKit Page Down did nothing on the way into the CEO's room | Corrected |
| documentation-writer | `docs/office-spec.md` contradicted itself about marks, and gave the counts one row; the README did not name the new state; a mark over the accessibility sheet where nobody is | Corrected |

Found while joining, in the new pictures: on the CEO's screen the last line of the free departments held only "and 8 more", with room for three departments. It came with the correction of the block, and is corrected with a test.

**The operator's decisions that this release rests on**

- The public demo has no accessibility statement and no contact yet (S1), and no privacy page (S2): decided on 2026-12-30 at 07:54 and 09:17 for the demo until 2027-01-10.
- On Android a green run of the emulator check on the released code is enough (2026-12-31, 01:22).

**On Android:** run 52925765472 on 1efd382: green at the second attempt, 17 of 17. At the first attempt one journey of 17 failed: after coming back from another app one press on "Enter the office" did nothing for 30 seconds.
**The cause is not known.** The journey could not say whether the touch reached the page. The same journey passed on the six versions before, and nothing in this version touches that button or the way back from another app. To find out it was run three
times more, on 1efd382 with a record of what reaches the page (0c1bb7e, runs 52927990754, 52927990750, 52927990685): 17 of 17 each time; and once more on 1efd382 itself, at the first attempt: run 52930395082, 17 of 17. So it is an open finding, not a corrected one: the record goes into the journey with the next version.

**The complete runs on GitHub.** The run on 1068490 (52917562074) was cancelled before it ended, so it counts for nothing. The run on this version: 52925765482 on 1efd382, 18 of 18 jobs, at the first attempt.

**Known, and left for the next version**

- With text at 130% and more the CEO's screen can cut how late somebody is in the middle of a number ("11…"). Found by the QA tester, live too, medium; first for the next version. In wide letters "Nothing is late or stuck" is cut as well.
- One touch after coming back from another app was not taken on Android, once in six runs on this code; see above.
- Without `board.css` two buttons stay beside the words that the office cannot be shown: an empty one and "Enter the office", which does nothing.
- The gate asks nobody when only the file of a role or a skill changes, but for the manager's. Found by the security defender, older than this version, first for the next one.
- On a first visit sideways the hint on how to walk takes the bubble's place after the card is closed.
- In WebKit the picture is empty for a moment on the way into the CEO's room with 150% text (live too).
- With 60 people all late the search for free places costs up to twice as much in the worst views.
- A task's title made only of characters that draw nothing looks empty; its number is shown.
- With 60 people late on a phone the visited person has only a small tag, while somebody else has the large bubble.
- Where many marks crowd at one edge, one mark with a number would be calmer (the usability tester's proposal).
- With dark contrast chosen and both `board.css` and `office.css` missing, the contrast of the link to the list is too low (seen again on 1efd382).
- On a slow network the menu's button is seen for some seconds before it works.
- On the page itself nothing says that an agent's file and the work log differ, or that the log could not be read.
- The gate does not ask for the Android run by itself, and counts a corrected older check file as a second one for the release.
- The accessibility statement, the contact and the privacy page of the public demo, by 2027-01-10.

**By hand:** the search for private words (nothing found) and the comparison with the other project (4 passed), on 1efd382.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
