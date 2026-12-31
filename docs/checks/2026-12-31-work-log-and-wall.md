# Release: who works now comes from the work log, and everybody on the CEO's screen

- Kind: version
- Tests: run 52891419470 on a57e78c

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | a57e78c | pass with lows | 2026-12-31 |
| code-reviewers | a57e78c | pass | 2026-12-31 |
| usability-tester | a57e78c | pass with findings | 2026-12-31 |
| mobile-tester | a57e78c | pass with lows | 2026-12-31 |
| performance-tester | a57e78c | pass | 2026-12-31 |
| accessibility-and-privacy | a57e78c | pass with lows | 2026-12-31 |
| translator | a57e78c | pass with lows | 2026-12-31 |
| security-defender | a57e78c | pass | 2026-12-31 |
| penetration-tester | a57e78c | pass | 2026-12-31 |
| vulnerability-researcher | a57e78c | pass | 2026-12-31 |
| documentation-writer | a57e78c | pass with lows | 2026-12-31 |
| legal-advisor | a57e78c | pass | 2026-12-31 |

**On Android:** run 52891419525 on a57e78c, green, 17 of 17 (the emulator check, on the released code). It is needed, and it is the whole Android check a version needs. The gate does not ask for it yet, so the manager looks.

**What is new, since b0de7db**

*Who works now* (`FEATURE_WORK_LOG`, on; `WORK_LOG_OPEN_MINUTES`, 60)

1. **The board reads the work log.** Where the board has a folder `runs`, a run with a start and no end is somebody at work, on that task, since then. What an agent's own file says is typed by hand
   and easily forgotten. `blocked`, `meeting` and `off` stay as typed, and so does everybody without a line in the log. Without the folder nothing changes.
2. **A difference is said in `/api/board`, under `problems`, and in the server's log.** No page says it yet. Where the file and the log differ, the log is shown. A run without an end counts for an hour; after that the page says
   "Started 10:05, end not recorded".
3. **A role that a switch keeps off stays off,** also with an open run, and that is one problem and not two.
4. **The log cannot take the board away.** It is read beside the board, which waits a second for it at most. When it is slow or fails, the last one that was read is used, and that is said in the same two places.
5. **`/api/board`** has a new list, `runs`: the runs of the last two days that have no end, at most 100, with who, which task, what about, and since when. Empty when
   `FEATURE_WORK_LOG` is off. When `FEATURE_TASKS` is off it has neither the task nor the words, and an agent takes only its state from the log.
6. **From Drive** it needs one more request in each reading, two at most, with the same right to read only, and only when the folder is there.

*The office*

7. **Everybody on the CEO's screen, page by page** (office spec 16.14): "All employees · 45" leads to them, in the order of the list, those who are off too. Buttons on the screen turn the pages, and so do
   Page Down and Page Up. No role is cut there: it takes two lines where it has no room beside the state. What is shown is read aloud. The operator asked for it (2026-12-30).
8. **No furniture is built again** when somebody starts or stops working, however many departments there are. While many people walk, or are late or stuck, fewer are drawn whole.
9. **The person just visited keeps the bubble** after the card is closed, and nobody else's "!" stands under it.
10. **In a low window with large text** the filter that has the focus is whole.
11. **A first visit on a slow network:** the office's scripts are fetched together with the page, the largest one last.
12. A size that the browser tells one frame later is no longer reported as a fault of the page.
13. **From the plan to a person there is no flight any more:** the last picture stays until the new one is drawn and then fades, in less than a fifth of a second. A flight showed the sky or the ground
    outside the walls on the way. With motion stopped it is a plain cut. A short way at eye level is still a glide.

*Documents*

14. The README's pictures without tables, so that a phone shows them. A lesson: the comparison with another project runs only in a clean clone.

**What changed in the rules:** nothing in `team/rules.md`. `team/board-format.md` says how the service reads the folder `runs`, and that the state that is shown is information, never proof that
somebody works. The gate asks for the same roles about the two new files, `app/runs.py` and `app/logreader.py`, as about the other files that read the board.

No package and no served library changed. One line of the workflow of the full run did: a part may take 120 minutes instead of 75, because GitHub needed 42 only to install a browser in run 52884063067; a stopped part still never counts as passed.

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | All of it and all the rules; the full run and the Android run on this commit. Do the new tests fail when the fault is put back? |
| code-reviewers | `app/runs.py`, `app/logreader.py`, `app/store.py`, `app/drive.py`, `app/folder.py`; `office.js` and `office-wall.js`; what the joining added |
| usability-tester | Points 2, 7, 9 and 13: does somebody who does not know the log understand what is shown, and find everybody on the screen? |
| mobile-tester | Points 7, 9, 10 and 13, upright and sideways, by touch, in WebKit too |
| performance-tester | Points 4, 6, 8 and 11: a slow or missing log; 60 people who walk; the first visit |
| accessibility-and-privacy | Points 5, 7, 10 and 13: pages by keyboard and read aloud, stopped motion; what the runs say about a person |
| translator | The new texts in both languages, drawn ones too, and the order of the numbers in "1–6 of 45" |
| security-defender | Points 1 to 6, the gate's lists; what the log may and may not decide |
| penetration-tester | Point 1 and point 5: names, times, sizes and odd content of the files in `runs`; many files; a run that claims to be somebody else |
| vulnerability-researcher | That no package and no served library changed; threads and memory of point 4 |
| documentation-writer | README (settings, `/api/board`, "Roll back"), `docs/work-log.md`, `team/board-format.md`, office spec 16.14 |
| legal-advisor | What is shown about a worker, and the words for it; that the log is information and no evidence |

**The complete runs on GitHub.** To be filled: the run named under "Tests", and the runs before it that failed, with the reason.

- 52877998040 on 61830bc, an early run: 26 cases of four tests failed, all in `tests/test_language_browser.py` and all for one cause. The Hebrew sentence about the keys now names "Page Down" and "Page Up", and the test allowed
  only the names of three other keys. The page was right. The two names count now, only whole, in one place for the browser tests and the light ones, and a light test asks every Hebrew text the same. Everything
  else in the run passed.
- 52884063067 on 0d3de4f, an early run too: 16 of its 17 parts had passed when this was written, among them all that failed before; the last one was cancelled by the manager for the run on a57e78c, after 42 minutes of installing its browser, and proves nothing.

**Found on 0d3de4f by the reviewers, and corrected.** Nobody blocked it.

- With `FEATURE_TASKS` off, the list `runs` did not say what a run is about, but the agent's own entry still had its task and words. It takes only its state from the log now.
- The folder `runs` was not among the tests that run on Windows and on a Mac. It is now.
- Accessibility: on the CEO's screen a range such as "13–18" stood as "18–13" in Hebrew in WebKit, the engine of every browser on an iPhone. Text on a canvas does not follow the marks there that were used to keep the
  numbers apart; it has others now, and names on tags too. And going back before the first page was not said aloud; "The overview" is said now.
- Performance: with 60 people who are late and free the scene came to 30,416 triangles, above its limit of 30,000. At most 23 people are drawn whole now, and one fewer for every six who are late or stuck.
- Performance: the fade kept its picture in memory; WebKit held 220 MB after a hundred quick visits. It is given back at once.
- Performance: fetching the largest script early took the line from what the first picture needs. It is still asked for with the page, but waits its turn.
- `docs/work-log.md` says that the log is made for AI agents and not for following people at work, and that the files in `runs` stay on the board until somebody removes them.
- QA: the pictures of the office were taken with the tests' own team, without the two roles that are off; the CEO's screen said 38 employees there and 40 on the live demo. `tests/browser/pictures.py` takes the demo board
  itself now, and all 22 pictures are taken again. The README's text for the picture of the CEO's room names the button to all employees.
- Documents: where a difference is said, when a run is seen, what the service reads from a folder, and the keys for the screen's pages.

**Tests by the one who joined it,** on this machine and not the complete set: the tests without a browser, of everything that was joined, but for the searches through the history. The test that holds the order of the switch
and the log was seen to fail when the order was turned round. The search for private words, and the comparison with the other project, run by hand on a57e78c: nothing found, in the files and in the 238 commits; 4 passed.

**On a real Windows and a real Mac:** the board in a folder, with the folder `runs`: run 52891419640 on a57e78c, green on both.

**Not checked**

- a real screen reader
- a real iPhone
- high contrast on a real Windows computer
- a private board, from inside, and with it the folder `runs` of a real board
- a real Android phone. On an emulator it was checked: see above
- the two hooks of the work log, in a real session. They are switched off and installed nowhere

The first four are covered by the operator's standing decision of 2026-12-30, 15:21, for this project; the Android phone by the decision of 2026-12-31, 01:22. The hooks are in the released
version already, by the operator's decision of 2026-12-31, 01:23, and this version changes nothing in them, so there is nothing new to decide. Whatever else was not checked waits for the operator (rule 16).

**To look at on the private board after the release:** does "working" follow the log within a few seconds once the log is on the board, and are there differences in `/api/board`, under `problems`, and in the server's log, that are none?

**The way back.** `FEATURE_WORK_LOG=off`: the agents' own files count again, and the folder `runs` is not read. Points 7 and 8 belong to `FEATURE_NEW_LOOK`, which with `FEATURE_CLEAR_VIEW` and `FEATURE_TALL_SHEETS` off gives the
screen from before the new look. The rest goes back with a rollback to b0de7db.

**The operator's decisions that this release rests on**

- The public demo has no accessibility statement and no contact yet (S1), and no privacy page (S2): decided on 2026-12-30 at 07:54 and 09:17 for the demo until 2027-01-10.
- On Android a green run of the emulator check on the released code is enough (2026-12-31, 01:22).
- Everybody on the CEO's screen (2026-12-30).

**Decided by the team**

- The log is shown where it and an agent's file differ, because the file is typed by hand. The difference is said in `/api/board`, under `problems`, and in the server's log.
- An hour until a run without an end no longer counts, as a setting from 10 to 480 minutes.

**Known, and left for the next version**

- On the page itself nothing says that an agent's file and the log differ, or that the log could not be read.
- In WebKit the CEO's screen can show the page before for a second or more after a press on "more"; the filters did so in the version before. A finger just under the buttons walks the visitor up to the screen. The usability tester calls the first one medium, not holding the release. Decided by the manager: this version goes up, because the live one shows the same fault in the filters and an empty office besides, and the correction follows as a small fix of its own.
- On the CEO's screen the last of the counts is left out without a word when it does not fit: in Hebrew "2 off" is missing, in English in wide letters. The version before has the same fault. First for the next one.
- In a low window sideways the CEO's screen says "1–2 of 45" while more people are seen on its second part. Very long made-up names of roles are cut there.
- With more than 10,000 files in a local folder `runs`, which of them are read is left to the disk (`docs/work-log.md`).
- The gate does not ask for the Android run by itself, and counts a corrected older check file as a second one for the release.
- A slow mirror for the browser's system packages can still make a part of the full run take much longer.
- The accessibility statement, the contact and the privacy page of the public demo, by 2027-01-10.
