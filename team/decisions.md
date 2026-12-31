# Decisions

**Status: the arena described here is planned and not built yet.** Until it exists, the manager
writes down each decision with the options it weighed and the reason. Who settles it, in a project that
"asks" and in one that runs "on its own", is in "Who decides" in the main `README.md`.

## What counts as a decision

A **decision** is anything that has more than one reasonable way and is hard to undo. Examples:
which technology to use, how the data is structured, whether to add a feature.

**Execution** is what follows from a decision already made: writing the code, fixing a bug, naming a
variable.

- The manager classifies.
- When in doubt, it is a decision and goes to the arena. A small task (see "Size the task" in
  `runbook.md`) does not go to the arena.
- Carrying out a decision already made does **not** go back to the arena. It is checked by review
  and security, like every change. For anything with a screen, review includes the usability
  tester's walk through the user journeys and browser tests in two engines (rules 14 and 15).
- The architect recommends the architecture; it does not decide it. A choice that is hard to undo
  goes to the arena (until it exists: see "Who decides" in the main `README.md`), and anything that costs
  money always goes to the operator. No code on a new project before the recommendation is accepted.
- The arena cannot bypass a rule in `rules.md`. A winning solution that breaks a rule is stopped by
  veto like any other.

## The arena

Based on the open Arena skill: https://github.com/Jakeschincariol/arena-skill (MIT, Jake Schincariol)

1. Every competitor gets **the same question** plus **its own strategy card**: a reasoning mode, a
   workflow and a strategy. No two cards are alike.
2. Each competitor writes a full solution.
3. The solutions meet in a **knock-out tournament**.
4. In each match, each side **attacks** the other's solution and **defends** its own.
5. A **separate judge** decides the match. It scores each solution from 0 to 10 on five things:
   correctness, completeness, specificity, robustness and clarity.
6. A solution with a **fatal flaw** cannot beat one without.
7. The last one standing wins. The manager gets the winning solution in full, with why it won.

## Size

| Arena | Competitors | Agent runs | When |
|---|---|---|---|
| Quick | 16 | 91 | The default, for every decision. |
| Full | 100 | 595 (7 rounds) | Only for a decision that is very hard to undo, such as a new project's architecture. |

The operator may ask for the full arena on any decision.

## Models

In the arena, for now, every competitor and every judge is planned to run on the same model; they
differ by their cards. Each role in the arena is defined separately, so that any of them can later
be replaced by another vendor's model. Outside the arena, the expert advisor runs on a stronger
model than the other roles: see "Models" in `README.md`.

## After the arena

- The manager records the question, the winner and the reason on the board.
- A large feature proposed by the business analyst goes to the arena and is then settled as "Who decides"
  in the main `README.md` says; the arena's answer is a recommendation, not an approval.
- The arena is planned, not built; a ready-made skill for it would be an outside tool, so it first needs its own check and
  a row in `toolbox.md` (rules 9 and 22).

## Consulting the expert advisor

The `expert-advisor` runs on a stronger model and advises in every field: product, design, code,
infrastructure, testing, security, writing, legal and the rest. **Every role may ask for a
consultation, with a reason, through the manager.**

**When:**

- A problem came back after two rounds of fixing, or its cause is still unknown.
- A choice is hard to undo, and the arena does not exist yet. Once it exists, the expert advisor may
  be one voice in it. The advice does not replace whoever settles such a choice ("Who decides" in the main `README.md`).
- A question the role responsible for it cannot settle.
- Two roles disagree. The advice does not cancel a veto.

Not for routine work: a stronger model uses more of the operator's quota.

**How:**

1. The **manager opens** the consultation, tells the expert advisor which field it is, and gives it
   the file of the role that asked, so that it answers by that role's rules.
2. The **question** carries the problem, what was tried, the evidence, and the files to read.
3. The **answer** is a recommendation, its reasons, what would prove it wrong, and how sure it is.
4. The manager **records** the question, the answer and what was done with it.
5. The **role that asked stays responsible** for the result.

It advises only. It does not do the asking role's work, approve, release, or replace a reviewer or a
real lawyer. Review, security and all the rules apply to the result as usual.

## Decisions recorded

Decisions the operator made about how the team works. Newest last.

| Decision | Outcome | Reason |
|---|---|---|
| Add a trial page that the operator checks personally before every release. | **Not adopted.** | The operator declined: checking stays with the team. The gap that prompted the idea is closed inside the team instead, by rules 14 to 17 and the usability tester. |
| How far the operator's yes to an outside tool reaches (2026-12-30). | **One task**, unless the operator writes otherwise. | A yes is given for a known use. See rule 22 and `toolbox.md`. |
| How something new is planned, and what the operator can set (2026-12-30). | A meeting with a written record: first what was decided, then what waits for the operator, then what was said. When it ends, when the team disagrees and when the operator is away are **settings**, with careful defaults. | It should be useful, not a show. What always waits for the operator is not among them. See `skills/planning-something-new/SKILL.md` and "Settings" in `board-format.md`. |
| Everything is a setting, also what always waits for the operator (2026-12-30). | Ten settings, all `ask` by default. The other value is a permission: one numbered line with a limit, a project and a last day, confirmed by the operator in their own chat. | The operator wants to be able to change everything. The security defender and the team advised leaving five on `ask` (secrets, legal commitments, weakening a check, final deletion, making public); the operator chose to have the form for them too, for one named action at a time. See `permissions.md`. |
| What may be released without a check that the team cannot make (2026-12-30). | **For this project only, the board in this repository; another project starts without it.** Four checks: a real iPhone, a real screen reader, real Windows high contrast, and a private board from the inside. Android was among them until the first accepted run of the emulator check: **that ended with run 52813415834 on 47c862b, accepted by the manager on 2026-12-30 at 21:08.** From then on a green run of that check on the released code is enough for every version, without a real Android phone, until the operator says otherwise (the operator, 2026-12-31, 01:22). The team says what to look at, and the operator checks afterwards. | A standing decision, given before there were permissions. It keeps counting beside `ASK_NOT_CHECKED` until the operator ends it; "stop" without a number ends it too. Anything else that was not checked still waits. |
| An urgent security fix before the waiting time of rule 9 is over (2026-12-30, 17:18). | **Allowed** as rule 9 says it: one version of one package, by its advisory number. | A known hole that is being used is worse than a version that is a few days old. See `docs/packages.md`. |
| A release needs a full run of the tests that passed on GitHub (2026-12-30, 20:19). | **The gate stops a release without one**, as long as such a run costs nothing. If it would cost money, the team makes the full runs itself, and the gate is changed for that. | Before, a missing run was only a note, and could be overlooked. Only the operator takes this back. See `docs/parallel-tests.md`. |
| Scheduled tasks work as the team (2026-12-31, 08:08). | **A light route** for a task that only reads and reports: the session and one checker. **The full route** for a task that changes something. A scheduled run is the manager of its own run only and uses no permission. Its stored instruction is its limit, not an approval: what always waits for the operator waits in such a run too. | The operator wants every scheduled task checked by somebody who did not do the work. The full route on a task that only reads would use several times the allowance for nothing. See `scheduled-work.md`. |
