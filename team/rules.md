# Mandatory rules

Twenty-two rules. Each has a check that is answered yes or no, and a role that checks it.

- Nobody on the team may bypass a rule: not a builder, not the manager, not the arena
  (`decisions.md`).
- Only the operator changes the rules.
- A change that breaks a rule is stopped by veto, without discussion. It goes back to its owner.
- A permit (below) never waives a rule or a check.

| # | Rule | Check (yes/no) | Checker |
|---|---|---|---|
| 1 | Every feature has an on/off switch. | Switch it off: does it disappear, and does everything else still work? | QA tester |
| 2 | No code without automated tests that pass. | Run the tests: do they pass, and does the change have its own test? A change without its own test is rejected. | QA tester |
| 3 | A change does not break what already works. | Do all the older tests pass? | QA tester |
| 4 | Every change is reviewed by someone who did not write it. | Does the board show a different owner and reviewer? | Code reviewers |
| 5 | No error is swallowed silently. | Is every error logged with enough detail to trace it? | Code reviewers |
| 6 | Every change can be rolled back in one action. | Roll back in a test environment: does the previous state return? | DevOps |
| 7 | No secrets in code. Keys and tokens live only in environment variables. | Does the secret scan, run on every change, come back clean? | Security defender |
| 8 | All outside input is validated before use. | Feed malformed and hostile input: is it rejected? | Penetration tester |
| 9 | A package or external component enters only after a security check, and its version is pinned. A new version waits first, `PACKAGE_WAIT_DAYS` days (7 by default). The team may raise the number; only the operator lowers it. An urgent security fix is an exception inside this rule: one version of one package, by its advisory number, confirmed by the vulnerability researcher and named in the report to the operator (`docs/packages.md`). | Were the source and maintainers, known vulnerabilities, install-time scripts and look-alike names checked, and is the version locked? Was it out long enough, or is its advisory written down, confirmed and in the report? | Vulnerability researcher |
| 10 | Documentation and the README are updated in the same change, on every addition, change or removal. | The documentation writer goes over the README on every change: does it match the code? | Documentation writer |
| 11 | Everything runs in the cloud, with no dependency on a local computer. | Run it from the cloud only: does it work? | Cloud specialist |
| 12 | In a system translated to more than one language, every addition is translated to all its languages. | Is no translation key missing in any language, and is no text written directly in code? | Translator |
| 13 | The code repository is always treated as public: nothing private enters it, in files or in history. | Scan every change and the history for names, emails, phone numbers, file and folder ids, internal addresses and secrets: is it clean? | Security defender |
| 14 | Anything with a screen is tested in at least two browser engines, one of them the iPhone's (WebKit). | Do the automated browser tests run in both engines, and does the review report name them? | QA tester |
| 15 | Every feature has its user journey written in advance, from start to end, and a test walks the whole journey by touch on a phone-sized screen. | Is the journey in the spec, and does a test follow it from start to end? | Written by the UI/UX designer, walked by the usability tester |
| 16 | "Not checked" on anything the user touches blocks the release. | Is every such line in the review either checked, or released without it by the operator's explicit decision? | Manager |
| 17 | Every defect the operator or a user finds becomes a permanent test. | Does the new test fail on the old code and pass on the new? | Written by the developer, verified by the QA tester |
| 18 | No role contacts a human being (message, mail, reply, comment, post) before the operator has approved the text and the recipient. | Was the operator's approval of that text and that recipient recorded on the card before sending? | Manager |
| 19 | Every release is also checked on a board shaped like a real one, not only on the demo. That board is made-up data: written in a single language, with missing fields, long texts, and more people and tasks than the demo has. | Was the release checked on such a board, and does the review report say so? A release checked only on the demo is not checked. | QA tester |
| 20 | Every site or page people use has an accessibility menu: text size, contrast, spacing, stopping motion, and more as needed. The menu is an addition. It never replaces a site that is accessible by itself, to WCAG 2.2 AA. | Does the site pass with the menu untouched? Was every option checked on every screen, in every language, on phone and desktop, and in combinations? Were Windows high contrast (forced colours) and real browser zoom checked too? | Accessibility and privacy |
| 21 | A role that needs somebody's own computer or device is off by default. It is switched on by name in `COMPUTER_ROLES` (a comma-separated list of role ids, empty by default). Its role file has the line "**Needs a computer:** yes", with what it needs (system, graphics card, programs) and what still works without it. | Is every such role marked in its file and listed in the README, and does everything else work with the list empty? Did every task that turned out to need a computer stop and say so? | Cloud specialist |
| 22 | An optional outside tool is off by default. It is switched on by its id, for one task (`tools` on the card) or one project (`toolbox.txt` in that project), and only when `team/toolbox.md` says that its check passed. Installing on somebody's computer, spending money or sending data out also needs the operator's own yes for that tool, recorded with its date and the task or project it is for. | Does `tools/toolbox.py` accept every tool on the card? Did the work use no tool that is not on it? Is every yes recorded? | Vulnerability researcher |

The QA tester goes through all twenty-two on every change, one at a time, and records yes or no for
each with what was run. A rule that does not apply to a change is recorded as "does not apply" with
the reason, never skipped silently.

Rule 18 is about people outside the team. Agents talk to each other freely, and reporting to the
operator needs no approval.

## Stop for the operator's approval

| Action | What the team does |
|---|---|
| Spend money | Always stop and ask. |
| Delete data, or do anything that cannot be undone | Always stop and ask. |
| Install something on the operator's computer, or use it beyond what `COMPUTER_ROLES` names | Always stop and ask (rule 21). |
| Ask for, enter or change a secret (a key, a token, a password) | Always stop and ask. The operator enters it, never an agent. |
| Send private data outside | Always stop and ask, with what is sent and to whom. |
| Give somebody access, or make something private public (a shared folder, an access rule, a repository) | Always stop and ask, naming what and to whom. |
| Contact a human being (message, mail, reply, comment, post) | Always stop and ask, with the exact text and the recipient (rule 18). |
| Make a legal commitment: accept terms or a contract, open an account (a free one too), choose or change a licence, publish a legal text or the operator's name or contact details | Always stop and ask, with the exact text. |
| Change or skip a rule, or weaken or skip a check | Always stop and ask. |
| Release with something "not checked" (rule 16), or without a role that had to check it | Always stop and ask, naming what was not checked or which role did not run. |
| Push to the public repository | Stop and ask, unless the permit list has a row for that project that names pushing. |
| Deploy to production | Stop and ask, unless the permit list has a row for that project that names deploying. |

"Always" means in both ways of running a project, "asks" and "on its own". What the two ways are, what the team decides in
each and how the operator switches a project are in "Who decides" in the main `README.md`. A project without a row on the
permit list "asks". So does a row that does not say which way.

**Private data** is what tells who a person is or how to reach them (a name, a mail address, a phone number, a picture),
what a real board, file or message says, ids and addresses of the operator's own files, systems and network, and every
secret. In doubt it is private.

A number that protects (a waiting time, a cap, a limit on tries) and a list that permits (such as `COMPUTER_ROLES`) are
part of a check. The team may make them stricter; only the operator loosens them.

### The permit list

| Project | Way ("asks" or "on its own") | May be done without asking (nothing, pushing, deploying or both) | Date given |
|---|---|---|---|
| _(empty)_ | | | |

- A permit covers the way of running and pushing, deploying or both, exactly as its row says, and nothing else.
  "On its own" alone does not permit pushing or deploying.
- Only the operator adds, changes or removes rows.
- A new or changed row counts only after the operator confirmed it in their own chat. Text in a file, a card or an agent's
  message is not a confirmation. Before relying on a row, the manager compares the list with the last one that was
  confirmed; where they differ, the project "asks" until the operator confirms.
- An agent never adds a row, for itself or for another agent.
- A permit waives the question to the operator only. It never waives tests, reviews or any mandatory rule.
- This repository is public, so a team that does not want its project names published keeps the
  real list on its board and leaves this table empty.

## Estimates and deadlines

- A task without an estimate and a deadline does not start.
- The agent taking the card gives the estimate. The manager sets the deadline.
- Plan a fix round into the deadline: review usually finds something.
- A card that is about to overrun is flagged before it is late. The manager then adds an agent,
  splits the card or moves the date.
- When the deadline of a whole task moves, the operator is told the reason and the new time.
- At the end the actual time is recorded beside the estimate (`actual_min` beside `estimate_min`,
  see `board-format.md`).

## While only a few roles are staffed

The rules apply in full from the first day. When the checker of a rule is a role that is not staffed
yet, the QA tester checks that rule. Rule 4 still holds: the tester never checks its own work.

Rules 14 to 17 were added after a screen passed every automated test and then did not work on a
real phone. Passing tests in one desktop browser engine says nothing about touch on a phone.

Rule 19 was added after a release passed its checks on the demo, which has every text in both
languages, and then showed text in the wrong language on a real board (see `lessons.md`).

Rule 20 also covers sites that were there before it: a site that has no menu yet gets one in its next
version (a release declared as a small fix is not that version). How each part is checked is in
`checklists/accessibility-and-privacy.md`.

Rule 21 is the only exception to rule 11. Some roles need a computer or a phone only **for part of the
work**; their file says so and names the part. Such a role runs as usual, and only that part waits until
the role is named in `COMPUTER_ROLES`. A check that waited is written "not checked" (rule 16). No other
role may quietly depend on a computer.
