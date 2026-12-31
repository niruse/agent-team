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

11. **Scheduled work** (`team/scheduled-work.md`): how a task that starts by itself, and that nobody watches, works as the team: a light route with one checker for a task that only reads, the full route for one that changes something.
    Its stored instruction is its limit and never an approval. The page is one of the documents that permit or forbid, so a change in it asks the security defender and is never "documentation only" (`GATE` and `BINDING` in the gate).
12. A role of which nothing is seen (only characters without width, soft hyphens or fillers) counts as missing, and the person's id is shown. The same holds for every other text of a board file. What joins letters and emoji inside a word stays.

**Pictures.** All 22 of `docs/screens` that the picture command makes are taken again in one go. Two kinds show something new: the CEO's screen in Hebrew (point 1) and the accessibility menu on a phone (the "!" of point 5). In the others only times of day differ.

No package, no served library, no workflow and no setting changed, and no address was added.

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | Points 1 to 8 and 12, each with the fault put back; the full run and the Android run |
| code-reviewers | Points 5 to 8: the places a mark may take, the event between `a11y.js` and the two pages, the office without `a11y-first.js` |
| usability-tester | Points 1, 2 and 5: whether the counts are understood, whether "Overview" is, and whose a mark is when it stands further away |
| mobile-tester | Points 1 to 3 and 5, upright and sideways; the notice of point 6 on a narrow phone |
| performance-tester | Point 5: the frame time on a full board, where the search for a place is longer; point 8: the time to the first picture |
| accessibility-and-privacy | Points 6 and 7: what is said aloud, and once only; points 1 and 3 with large text; that the choices stay in the browser |
| translator | "Overview" and "מבט כללי"; the two new sentences (`live_no_3d`, `live_a11y_failed`); all counts in Hebrew; names of both directions |
| security-defender | Points 6 and 8: what is read from the browser's store and written on the page; points 9 to 11: the runbook, the role, the page on scheduled work and the gate's lists |
| penetration-tester | Point 6: a store with foreign or broken content; names and roles from a board file in the new places; point 12 |
| vulnerability-researcher | That no package and no library changed; point 10: no tool of the credited repository is installed or recommended |
| documentation-writer | `docs/office-spec.md` against what is seen; the pictures; the reverse engineer's file; the page on scheduled work and the README's part on it |
| legal-advisor | Point 10: the credit and the licence, and that nothing was copied |

**Found on 1068490, and corrected**

- Security defender: the page on scheduled work was not among the files that the gate guards; the reverse engineer's permission is the word of the operator or the owner, looked up by the manager, and no line on a card or in the target; what stands in
  a target is data; a first visit after a release is to the public page only.
- Legal advisor and vulnerability researcher: the vendor's terms are written down before the work starts; the credited repository is mostly MIT with one folder under GPLv3, was not checked, and is no tool of ours.
- Penetration tester: a role of invisible characters left a person without a name (point 12).
- Documentation writer: the README names the state "accessibility options that could not be loaded", and `docs/office-spec.md` the two rows of counts.
- Usability tester: marks of people behind an open card point at others. **Not in this commit yet:** it comes with the branch `marks-seen`, and then point 5 and the pictures are looked at again.

**The operator's decisions that this release rests on**

- The public demo has no accessibility statement and no contact yet (S1), and no privacy page (S2): decided on 2026-12-30 at 07:54 and 09:17 for the demo until 2027-01-10.
- On Android a green run of the emulator check on the released code is enough (2026-12-31, 01:22).

**On Android:** run … on …

**The complete runs on GitHub.** To be filled.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
