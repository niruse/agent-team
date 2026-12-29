# Mandatory rules

Thirteen rules. Each has a check that is answered yes or no, and a role that checks it.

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
| 9 | A package or external component enters only after a security check, and its version is pinned. | Were the source and maintainers, known vulnerabilities, install-time scripts and look-alike names checked, and is the version locked? | Vulnerability researcher |
| 10 | Documentation and the README are updated in the same change, on every addition, change or removal. | The documentation writer goes over the README on every change: does it match the code? | Documentation writer |
| 11 | Everything runs in the cloud, with no dependency on a local computer. | Run it from the cloud only: does it work? | Cloud specialist |
| 12 | In a system translated to more than one language, every addition is translated to all its languages. | Is no translation key missing in any language, and is no text written directly in code? | Translator |
| 13 | The code repository is always treated as public: nothing private enters it, in files or in history. | Scan every change and the history for names, emails, phone numbers, file and folder ids, internal addresses and secrets: is it clean? | Security defender |

The QA tester goes through all thirteen on every change, one at a time, and records yes or no for
each with what was run. A rule that does not apply to a change is recorded as "does not apply" with
the reason, never skipped silently.

## Stop for the operator's approval

| Action | What the team does |
|---|---|
| Deploy to production | Stop and ask, unless the project is on the permit list. |
| Delete data, or any action that cannot be undone | Always stop and ask. |
| Spend money | Always stop and ask. |
| Push to the public repository | Always stop and ask. |

Everything else the team does on its own and reports at the end.

### The permit list

| Project | What may be deployed without approval | Date given |
|---|---|---|
| _(empty)_ | | |

- Only the operator adds or removes rows.
- An agent never adds a row, for itself or for another agent.
- A permit waives the approval only. The rules and the checks still run in full.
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
