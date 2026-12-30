# Release: the toolbox, the waiting time for new versions, and who decides

- Kind: version

| Role | Commit | Verdict | Date |
|---|---|---|---|

The table is empty until the roles have checked the candidate. All twelve give a verdict; none is skipped.

**What is new, since 3efafbf**

1. **The toolbox** (rule 22): `team/toolbox.md`, `tools/toolbox.py`, the field `tools` on a card. Every tool is off.
2. **The waiting time for new versions** (rule 9): `PACKAGE_WAIT_DAYS`, `tools/package_wait.py`, `tools/lock.py`, "The waiting
   time" in `docs/packages.md`. In both lock files one comment line is new; no package and no version changed.
3. **Who decides:** two ways of running a project, "asks" and "on its own", and what always waits for the operator
   (`README.md`, `team/rules.md`, `team/runbook.md` and role files).
4. **The service** (`app/main.py`, `app/security.py`), the only change in the app: what is refused early is counted in
   the rate limit too, with a count of its own for what did not come through the proxy; and two addresses in one
   address header make the visitor unknown. The pages, their texts, scripts and styles are the same as in the last release.
5. **The gate** (`tools/release_check.py`): it says the whole name of a flag that has a digit in it, and a change to other
   projects' files in the tests asks for the vulnerability researcher again. A new gate takes effect one release later.
6. **Tests:** requests are compared with their method and headers, the regular question for the board included, and a test in
   wide letters fails where those letters are not installed.
7. **Small corrections in the documents** about the large cursor and about how long a run on GitHub takes.

**What each role looks at first**

| Role | What |
|---|---|
| qa-tester | All of it, and all the rules, the new one too. Points 2, 4 and 6: do the new tests fail on the old code? |
| code-reviewers | `tools/toolbox.py`, `tools/package_wait.py`, `tools/lock.py`, `check` in `app/main.py`, the gate, `tests/browser/letters.js` |
| security-defender | Point 4: the order of the checks in `app/main.py`. The list of what always waits for the operator |
| penetration-tester | Point 4: can a visitor escape the limit, use up somebody else's count, or choose an address? |
| vulnerability-researcher | Points 1 and 2: the results in `team/toolbox.md`, the held back versions, the way for an urgent fix; both lock files |
| performance-tester | Point 4: the count now comes before the other checks of every request. Nothing in the pages changed |
| documentation-writer | README, the rules, the runbook, `team/toolbox.md`, `docs/packages.md`, `docs/parallel-tests.md`, office spec 20.3 and 20.8 |
| legal-advisor | The licences and limits in `team/toolbox.md`, `docs/packages.md`; private data in "Who decides" |
| accessibility-and-privacy | The words about the large cursor in the README and office spec 20.8, and the tests behind them. The pages did not change |
| usability-tester, mobile-tester, translator | No page and no text of the app changed since the last release: is that so on the candidate? |

**Tests so far, by the developer.** The new and changed browser tests ran in Chromium and in WebKit and passed: the requests
of the accessibility menu, and the letters. With a request added to the script that shows who chose the large cursor, the
tests that compare requests fail. The complete run on GitHub is still to come; its line "Tests" belongs under "Kind".

**Not checked**

- a real screen reader
- a real phone
- high contrast on a real Windows computer
- a private board, from inside

The operator's decision to release without these was about the last release. For this one it has to be asked again (rule 16).

**Still open from the last release**

- The gate counts a corrected older check file as a second one for the release and stops.
- The search for a free place for a tag (`placeBubbles` in `app/static/office.js`) goes over a grid for each tag that
  would lie under a button, in every frame that is drawn.
- The accessibility statement, the contact and the privacy page of the public demo, by 2027-01-10.
