# Release: the toolbox, the waiting time for new versions, and who decides

- Kind: version
- Tests: run 52770205053 on 4f7dec1

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | 2f8303d | pass with lows | 2026-12-30 |
| code-reviewers | 2f8303d | pass with lows | 2026-12-30 |
| usability-tester | 2f8303d | pass with lows | 2026-12-30 |
| mobile-tester | 2f8303d | pass with lows | 2026-12-30 |
| performance-tester | 2f8303d | pass with lows | 2026-12-30 |
| accessibility-and-privacy | 4f7dec1 | pass with lows | 2026-12-30 |
| translator | 2f8303d | pass with lows | 2026-12-30 |
| security-defender | 2f8303d | pass with lows | 2026-12-30 |
| penetration-tester | 2f8303d | pass with lows | 2026-12-30 |
| vulnerability-researcher | 2f8303d | pass with lows | 2026-12-30 |
| documentation-writer | 4f7dec1 | pass with lows | 2026-12-30 |
| legal-advisor | 4f7dec1 | pass with lows | 2026-12-30 |

All twelve gave a verdict. After 2f8303d only text changed (README and this file), read again by the three roles on 4f7dec1.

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
tests that compare requests fail.

**The complete runs on GitHub:** 52760843998 on 2f8303d and 52770205053 on 4f7dec1, both green at the first attempt, 18 of 18 jobs.
On 2f8303d: 2186 tests, 915 light and 1268 browser tests passed; the 3 that need something private were run apart.

**Not checked**

- a real screen reader
- a real iPhone
- Android: neither a real phone nor an emulator
- high contrast on a real Windows computer
- a private board, from inside

The operator decided on 2026-12-30 at 15:21, as a standing decision: a version of this project may be released without a check
on a real iPhone, with a real screen reader, in real Windows high contrast, and of a private board from inside; the operator
checks on a phone after the release. It covers only these four, until the operator says otherwise. Anything else that was
not checked still waits for the operator (rule 16). On Android the operator decided at 16:10: versions may be released
without it until the team's own check on an Android emulator is ready. If the operator does not accept the terms of the
emulator, the operator is asked again about Android.

**The operator's decisions that this release rests on**

- The public demo has no accessibility statement and no contact yet (S1), and no privacy page (S2): decided on 2026-12-30 at
  07:54 and 09:17 for the demo until 2027-01-10. They cover this release too, up to that date.
- Three additions to what the team always asks about or relies on, on 2026-12-30: legal commitments (15:21); giving access or making
  something private public (15:25); and a row of the permit list counts only after it is confirmed in the operator's own chat (15:25).

- Rules changed in this version, each with the operator's yes on 2026-12-30: rule 22, an outside tool is off by default (07:54); a new
  version waits, 7 days by default, only the operator lowers it (09:27); the two ways of running a project and what always
  waits (09:42); and the exception for an urgent security fix inside rule 9 (17:18).

**Still open from the last release**

- The gate counts a corrected older check file as a second one for the release and stops.
- The search for a free place for a tag (`placeBubbles` in `app/static/office.js`) goes over a grid for each tag that
  would lie under a button, in every frame that is drawn.
- The accessibility statement, the contact and the privacy page of the public demo, by 2027-01-10.

**Corrected after the first reading (02e49cf).** Six roles read it and passed it with lows; what they found and what is
corrected since:

- `tools/lock.py` took a hash from the index without looking at it, took OSV's error for a clean answer, let in a version with
  another advisory, and allowed an exception where an older version was free of the fault as well.
- `tools/toolbox.py` read what stands on a card as its own options, and a yes was good for any task.
- Rows in comments and blocks of code counted in both tables, and an urgent row could have a date that does not exist.
- The gate asked nobody when only the toolbox, the packages document or the rules changed. The vulnerability researcher is
  asked now, in a small fix too.
- Words: the licences of served packages, what private data is, the rejected tools, the refusals past the proxy.

**Blocked and corrected (2f8303d).** The accessibility and privacy reviewer blocked it: the README said that a visitor's address
is logged once per client per minute, but each count writes its own line, and this version adds a third count. The README
says so now, and that the bare page for somebody who comes past the proxy or by a strange host name has no menu. Only text
changed.
