# Decisions

**Status: the arena described here is planned and not built yet.** Until it exists, the manager
writes down each decision with the options it weighed and the reason, and anything hard to undo goes
to the operator.

## What counts as a decision

A **decision** is anything that has more than one reasonable way and is hard to undo. Examples:
which technology to use, how the data is structured, whether to add a feature.

**Execution** is what follows from a decision already made: writing the code, fixing a bug, naming a
variable.

- The manager classifies.
- When in doubt, it is a decision and goes to the arena.
- Carrying out a decision already made does **not** go back to the arena. It is checked by review
  and security, like every change. For anything with a screen, review includes the usability
  tester's walk through the user journeys and browser tests in two engines (rules 14 and 15).
- The arena cannot bypass a rule in `rules.md`. A winning solution that breaks a rule is stopped by
  veto like any other.

## The arena

Based on the open Arena skill: https://github.com/Jakeschincariol/arena-skill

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

For now every competitor and every judge is the same model; they differ by their cards. Each role in
the arena is defined separately, so that any of them can later be replaced by another vendor's
model.

## After the arena

- The manager records the question, the winner and the reason on the board.
- A large feature proposed by the business analyst goes to the arena and then to the operator for
  approval; the arena's answer is a recommendation, not an approval.
- The Arena skill is an external component. It must pass rule 9 before it is used (see
  `runbook.md`).

## Decisions recorded

Decisions the operator made about how the team works. Newest last.

| Decision | Outcome | Reason |
|---|---|---|
| Add a trial page that the operator checks personally before every release. | **Not adopted.** | The operator declined: checking stays with the team. The gap that prompted the idea is closed inside the team instead, by rules 14 to 17 and the usability tester. |
