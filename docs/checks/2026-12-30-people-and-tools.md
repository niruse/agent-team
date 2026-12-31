# Release: the people of the office, a board in a folder, a work log, checks on Android, and work side by side

- Kind: version
- Tests: run 52860486533 on f135468

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | f135468 | pass with lows | 2026-12-31 |
| code-reviewers | f135468 | pass | 2026-12-31 |
| usability-tester | f135468 | pass with lows | 2026-12-31 |
| mobile-tester | f135468 | pass with lows | 2026-12-31 |
| performance-tester | f135468 | pass with lows | 2026-12-31 |
| accessibility-and-privacy | f135468 | pass with lows | 2026-12-31 |
| translator | f135468 | pass with lows | 2026-12-31 |
| security-defender | f135468 | pass with lows | 2026-12-31 |
| penetration-tester | f135468 | pass with lows | 2026-12-31 |
| vulnerability-researcher | f135468 | pass | 2026-12-31 |
| documentation-writer | f135468 | pass with lows | 2026-12-31 |
| legal-advisor | f135468 | pass with lows | 2026-12-31 |

**On Android:** run 52860491090 on f135468, green, 17 of 17 (`.github/workflows/android.yml`; the journeys run in the look that both sites have). From this version on it is needed, on the released code, and it is the
whole Android check a version needs. The gate does not ask for it yet, so the manager looks. An earlier one, 52831946111 on efad905, was green, 17 of 17.

**What is new, since b3e5eb5**

*On the two sites*

1. **The people of the new look** (office spec 16.5 and 16.8): softer faces that follow the person's state, hair and shoulders. Somebody looks the same at the desk and
   on the CEO's screen. At eye level the outer walls are high and have windows. A visit ends beside the person, not behind the monitor.
2. **The CEO's screen:** it counts people, never departments; cuts a word that is longer than its line; and says also in large text when nobody is at work.
   When somebody starts or stops working, only the screen's colour changes and the furniture is not built again.
3. **What the reviews of the last release left:** the list's filter works without 3D; moving the joysticks ends where there is no room for them;
   the buttons after the phone is turned; the quick button keeps its word until it was pressed once; two people fit in the list on small phones; a date in another year says
   its year when it is more than half a year away; the number of notices lies on no letter; the word "Demo" gives way while a joystick is carried; two message pages say what to do next.
4. **`render.yaml` says what is live:** `FEATURE_NEW_LOOK` is on for both sites.
5. **A new role on the demo board,** `parallel-coordinator`, shown as "Off" (point 9).
6. **The rate limit** empties a full table without holding the server.

*For whoever uses this repository*

7. **A board in a folder on one's own computer** (`BOARD_SOURCE=folder`, `BOARD_PATH`), with a sample board in `samples/board` and `tools/board_file.py`, which replaces
   a file in one step. Without `ALLOWED_HOSTS` such a board answers only to this computer's own names. Neither site uses it.
8. **The work log** (`tools/worklog.py`, `docs/work-log.md`): one line for every run of every worker, read from the AI tool's own record. Two hooks can remind; nothing here
   installs them. The sites neither read nor show it.
9. **Work side by side** (`PARALLEL_WORK`, `PARALLEL_BRANCHES`): a role that plans the branches, and a skill. It is off by default, because each branch more uses more of the
   operator's allowance at once and a small project gains nothing; an unknown value counts as off and is said in the log. `render.yaml` has it on for the private site. While it
   is off, the board shows the role as "Off", and names a problem when its file says that it is at work.
10. **Permissions** (`team/permissions.md`, `tools/permissions.py`): the forms, and a tool that answers whether one may be used now. **It answers "ask" to everything:**
    `IN_FORCE` is off, and only a later change of its own switches it on. So no permission counts yet.
11. **Checks on Android** (`docs/android.md`): 17 journeys in a real Chrome on an emulator, on GitHub's free machines, only for a branch named `test/android...`. The operator accepted
    Google's terms for this use on 2026-12-30. The network of the phone is cut before Chrome starts, and that is proved.
12. **Three small runs of the tests** on GitHub: `test/light-...` and `test/part-...` for work in progress, and `test/folder...`, the board in a folder on a real Windows and a real
    Mac. They never count in a release. The full run does not start for these three and for `test/android...`.
13. **A threat checklist** (`team/threat-checklist.md`), answered before something new is built and before its first release.

**What changed in the rules**

- **A release needs a full run that passed on GitHub** (decided by the operator on 2026-12-30 at 20:19, as long as it is free). Without one the gate stops and says what to do.
- **"Not checked, accepted" never counts for the security defender** when a file changed that says what the team may do or that stops a release.
- The gate asks for the security defender about more files: decisions, runbook, the manager's role, the permissions, the work log's tool, and what decides which tests there are
  (`tools/parts.py`, `tests/conftest.py`, `pytest.ini`). It asks for the vulnerability researcher about the files that bring in Android and the browsers for the tests.
  One test names every entry, so that none is lost in a merge.
- The permissions stand in a file of their own, which binds like the rules. The other rules about permissions became stricter; "stop" without a number now also ends the loosened
  protective settings and the standing decision about checks.
- That standing decision holds for this project only. Android is no longer in it: it ended with run 52813415834 on 47c862b, on 2026-12-30 at 21:08.
- After a summary of a long session, and before a second try of anything that acts outside, the manager looks first (runbook, step 10).
- An urgent security fix while GitHub does not answer: first back to the last good version, then wait (runbook, step 10).
- An urgent version of a package is refused when one that has waited long enough is free of the fault too. A document that could hide a row is refused.

**This release is still judged by the gate that is on `main`.** The hook takes the checker from there, and it does not stop for a missing run yet. So the manager looks at the line
"Tests" by hand, this one time.

No package of the service and no served library changed. New on GitHub's machines, only for the Android checks: two files of Google (`docs/packages.md`).

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | All of it and all the rules. The full run and the Android run on this commit. Do the new tests fail when the fault is put back? |
| code-reviewers | `office-look.js`, `office-wall.js` and `office.js`; `app/folder.py`; the three new tools; what the merges added |
| usability-tester | Points 1 to 3: finding somebody and visiting them; the filter without 3D |
| mobile-tester | Points 1 and 3, upright and sideways, by touch; what the Android journeys do and do not say |
| performance-tester | The time of a frame with the new figures and walls; what happens when somebody starts or stops working; the full table of the rate limit |
| accessibility-and-privacy | Points 1 to 3; the new role on the list page; what the work log and a board in a folder keep |
| translator | The changed texts in `app/strings.py`, both languages; the name of the new role |
| security-defender | The rules, the gate, points 7, 8, 10, 11 and 12; what waits for the operator |
| penetration-tester | Point 7: names, links, sizes and odd content of the files, and who may ask for the page; point 8: what a brief can put on the board |
| vulnerability-researcher | Points 11 and 12, the package tools, the toolbox |
| documentation-writer | README, `team/permissions.md`, the runbook, `docs/android.md`, `docs/work-log.md`, `docs/parallel-tests.md`, office spec 16 |
| legal-advisor | Google's terms and what is written about them; permissions for legal commitments; the new texts |

**The complete runs on GitHub.** To be filled: the run named under "Tests", and the runs before it that failed, with the reason.

- 52822841059 on 30ee6cf, an earlier state of this version: one test failed, in both languages and both engines. It counted the people in the office's list and did not know the
  new role: like the role that waits for a computer, the coordinator is off while `PARALLEL_WORK` is off, and the list leaves out who is off until it is asked for.
  The page was right. The test now says by name who is missing, and looks at the list with the switch on too.

- 52831898183 on efad905, a later state: two tests failed, in three parts. In the letters of GitHub's machine the English hint on how to walk took two lines on a phone, in both engines: a fault of
  the page, and the sentence is shorter now. And once WebKit reported a request for the board that it had cut off itself, because the page was being left. Nobody sees that, and the tests
  now leave out exactly this one sentence, only while a page is left. A test of the folder was also skipped, which the last job does not allow; it is no longer asked where it does not apply.

- 52847474194 on a187414: three tests failed, in both engines, all in English and in the wider letters of GitHub's machine. In a low window the list did not show two people whole; at 320 x 568 its filters
  took more than one line; at 667 x 331 the person of an open card did not keep the bubble. The page was corrected
  and no limit of the tests was raised: the filters stand closer together, the bubble moves aside and its words get smaller only at the last. One part was cancelled after 37 minutes, with nothing found wrong in it, because a later commit was pushed to the same branch; it was slow before that: the system packages of
  its browser alone had taken 16. A part may take 75 now.

**Found by the mobile tester in WebKit, on the live version too, and corrected:** after the phone was turned the office stayed empty until the next look at the board, some seconds later.
It is drawn again at once now, also when somebody comes back from another app. A test turns the window and waits for the picture; on a real iPhone it has not been seen.

**The board in a folder on Windows and on a Mac:** run 52833219430 on a69efd9, third attempt (the first two found no free Mac). Windows: 82 passed, 88 skipped, nearly all of them the same tests
once more in a way of opening files that Windows does not have. Mac: 167 passed, 2 skipped, which count open files where the system shows them. After it, two files changed in how a
number is recognised (`app/folder.py`, `tools/board_file.py`): only plain digits count.

**Blocked and corrected (8bc36de).** The accessibility and privacy reviewer blocked it: on phones with large text the filters of the list were cut at the edge. They take a second or third line now, and none is
ever cut, on no phone and at no text size. A test measures it.

**Tests by the one who merged,** on this machine and not the complete set: the tests without a browser of the parts that
were joined, not all of them again after the last merge. The new tests of the gate's lists, of the
package documents and of the two ways to replace a file ran with them; those of the package documents were seen to fail on the old code. The search for private words, and the comparison with the
other project, run by hand on f135468: nothing found, in the files and in the 198 commits; 4 passed.

**Not checked**

- a real screen reader
- a real iPhone
- high contrast on a real Windows computer
- a private board, from inside
- a real Android phone. On an emulator it was checked: see above
- the two hooks of the work log, in a real session. They are switched off and installed nowhere

The first four are covered by the operator's standing decision of 2026-12-30, 15:21, for this project; the Android phone by the decision of 2026-12-31, 01:22; the two hooks by the one of 01:23,
for this version. Nothing in this list waits. Whatever else was not checked would wait for the operator (rule 16).

**The way back.** `FEATURE_NEW_LOOK`, `FEATURE_CLEAR_VIEW` and `FEATURE_TALL_SHEETS` all off give the screen from before the new look. The people, the walls and the CEO's screen of points 1 and 2
belong to `FEATURE_NEW_LOOK` and go off with it. Back to the new look as it was on b3e5eb5: a rollback. `PARALLEL_WORK` off switches the new role off.

**The operator's decisions that this release rests on**

- The public demo has no accessibility statement and no contact yet (S1), and no privacy page (S2): decided on 2026-12-30 at 07:54 and 09:17 for the demo until 2027-01-10.
- Google's terms for the emulator and for Chrome, only for checking this project's website (17:23), what the phone sends while it starts (17:36), and the emulator's question for updates (18:45).
- An urgent security fix before the waiting time is over (17:18). Everything is a setting, `ask` by default (18:15). A release needs a full run (20:19).
- A role that is responsible for work side by side, in this repository, with a switch (19:29).
- On Android a green run of the emulator check on the released code is enough for every version of this project, without a real Android phone, until the operator says otherwise (2026-12-31, 01:22).
- The two hooks of the work log go up with this version switched off and not tried in a real session. They are installed nowhere; installing them is a separate question to the operator (2026-12-31, 01:23).

**Decided by the team**

- `PARALLEL_WORK` is off by default and on for the private site. At most 4 branches at once, as a setting.
- 31 pictures of the old office that no text shows left `docs/screens`. They stay in the history.
- The work log's tool replaces files with code of its own, because its hooks run it alone; a test holds it and `tools/board_file.py` together.

**Known, and left for the next version**

- The gate does not ask for the Android run by itself.
- Everybody on the CEO's screen, page by page.
- On a slow network a first visit to the office takes longer than before the new look, because its files load one after another.
- The gate counts a corrected older check file as a second one for the release and stops.
- The accessibility statement, the contact and the privacy page of the public demo, by 2027-01-10.
