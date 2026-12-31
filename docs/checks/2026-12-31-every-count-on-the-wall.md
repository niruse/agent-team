# Release: every count on the CEO's screen, a mark for everybody late, and words when a file does not come

- Kind: version
- Tests:

| Role | Commit | Verdict | Date |
|---|---|---|---|

**What is new, since e948a40**

*The CEO's screen*

1. Every count is there: in one row, a little smaller, and in two rows when that is not enough. Before, the last one was left out without a word (in Hebrew "2 off").
2. On the first page of everybody the button that leads back says "Overview" ("מבט כללי") and not "Previous".
3. On a phone held sideways a page counts every column that is wholly seen, so "1–2 of 45" no longer stands beside more people than that.
4. A name with letters of the other direction keeps its parts in the right order, also when it is drawn in WebKit.

*In the office*

5. **Nobody late or stuck goes without a mark,** on a full board too. The mark stands aside from the face just visited; without room there it goes further away, with a line to its person; without room there either it lies on another name.

*When a file does not come*

6. Whoever has chosen accessibility options is told, on the page and aloud, when they could not be loaded: in the office, on the list and on the error pages. Whoever has chosen nothing is told nothing.
7. Where the office cannot be shown in 3D, it is said aloud that the list has the same data, and "Loading the office…" goes.
8. The office starts without `a11y-first.js`, by what the device asks for. A missing stylesheet that has nothing to do with the scene no longer holds it back for three seconds.

*Rules and lessons*

9. After each release the live page is looked at as a first visit, in WebKit too (runbook, step 10). A script that reads colours waits for its stylesheet. Nothing is pushed to a test branch while its run is needed. The pictures of a README are taken in one go.
10. The reverse engineer first writes down whose a target is and by which permission it may be examined, and stops without one; looks which tools are there already, and installs nothing for it without a yes.
    The idea is credited in the role's file; no text and no code was copied.

**Pictures.** All 22 of `docs/screens` that the picture command makes are taken again in one go. Two kinds show something new: the CEO's screen in Hebrew (point 1) and the accessibility menu on a phone (the "!" of point 5). In the others only times of day differ.

No package, no served library, no workflow and no setting changed, and no address was added.

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | Points 1 to 8, each with the fault put back; the full run and the Android run |
| code-reviewers | Points 5 to 8: the places a mark may take, the event between `a11y.js` and the two pages, the office without `a11y-first.js` |
| usability-tester | Points 1, 2 and 5: whether the counts are understood, whether "Overview" is, and whose a mark is when it stands further away |
| mobile-tester | Points 1 to 3 and 5, upright and sideways; the notice of point 6 on a narrow phone |
| performance-tester | Point 5: the frame time on a full board, where the search for a place is longer; point 8: the time to the first picture |
| accessibility-and-privacy | Points 6 and 7: what is said aloud, and once only; points 1 and 3 with large text; that the choices stay in the browser |
| translator | "Overview" and "מבט כללי"; the two new sentences (`live_no_3d`, `live_a11y_failed`); all counts in Hebrew; names of both directions |
| security-defender | Points 6 and 8: what is read from the browser's store and written on the page; points 9 and 10: the runbook and the role |
| penetration-tester | Point 6: a store with foreign or broken content; names and roles from a board file in the new places |
| vulnerability-researcher | That no package and no library changed; point 10: no tool of the credited repository is installed or recommended |
| documentation-writer | `docs/office-spec.md` against what is seen; the pictures; the reverse engineer's file |
| legal-advisor | Point 10: the credit and the licence, and that nothing was copied |

**On Android:** run … on …

**The complete runs on GitHub.** To be filled.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
