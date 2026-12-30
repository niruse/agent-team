---
name: parallel-work
description: Use it when several pieces of work wait and could be done on branches side by side. When to split and when not, who owns which files, how the branches come together, what is tested and reviewed where, and what the manager writes down in the same step.
---

# Parallel work

Two settings, in the main `README.md` ("Settings of the team"): `PARALLEL_WORK`, `off` by default, and `PARALLEL_BRANCHES`, how many at
once, `4` by default. While the first is `off`, branches are worked on one after another and the rest of this page waits.

## When to split, and when not

- **Split** what changes different files, and what can be finished and checked alone.
- **Do not split** work on the same file, work whose shape depends on something not decided yet, or a card shorter than the merge it
  causes. *Why:* two people in one large file save an hour and lose it in the merge.
- **A specification can run beside anything;** its code may have to wait.
- *Check:* list the files of each branch, from git and, for one that has not started, as its owner expects them. A file in two lists
  has one owner, or its branches have an order.

## Rules for the branches

1. **One owner for a group of files.** Somebody else who needs a change there asks the owner.
   Files that everybody touches (the main `README.md`, the table of texts, the release check): small additions in different places,
   and nobody reorders them.
2. **Small.** A branch that lives longer than a day is merged in parts.
3. **From a named commit.** The brief says which. A branch that builds on another says so, and waits for it in the order of merging.
4. **One finding, one branch.** Before repairing something, look whether another branch did. *Why:* the same repair, written twice in
   different words, is a sure conflict.
5. **Uncommitted work is invisible.** Commit at the end of each piece.

## Coming together

- **One integration branch.** Finished branches are merged into it at least once a day, the one that others wait for first.
- **Try merges early,** in a throwaway clone. One without a conflict can still be wrong: run the tests without a browser after each.
- **What is ready goes along, what is not waits for the next version.** A version is not held for a branch that nobody waits for.

## Tests

1. **On the branch:** only the tests that the change can reach. Browser tests in both engines, on GitHub with a `test/part-<name>`
   branch, not on a machine that several agents share. *Why:* most full runs that fail do so in the files just changed.
2. **On the integration branch, once:** the full run. Not on every branch: two at once do not fit on the free machines, and both wait
   (`docs/parallel-tests.md`).
3. A branch that changes no page: `test/light-<name>`. Neither small run ever counts in a release.
4. **Three rounds, then stop.** When a branch comes back a third time with the same kind of failure, nobody patches it again: make
   it simpler, change the approach, or ask the `architect` or the `expert-advisor`.

**Nothing becomes smaller:** the released commit has a full run that passed and every required verdict (`team/runbook.md`, step 7).

## Reviews

- A role reads each branch's difference as soon as its owner says that it is finished, while others still build. The brief names the
  two commits.
- At the end it reads what the merge changed, and what was changed since, and gives its verdict **on the released commit**. An early
  reading is preparation, not a verdict.
- Who looks at the whole (usability, phones, accessibility, performance) waits for the integration branch. The measuring of speed goes
  last, on a quiet machine.

## How many at once

`PARALLEL_BRANCHES` counts branches with somebody working on them. Fewer when machines, reviewers or the operator's allowance are
what everybody waits for.

## The manager, in the same step

| When | What |
|---|---|
| A branch starts | Its card names the branch, the base commit, the files it owns and what it waits for; the agent's state is on the board |
| A branch is finished | Its last commit is on the card; the coordinator and the reviewers are told |
| A branch is merged | The card says into which commit; branches that build on it get their new base |
| The base changes | Everybody working on it is told, with the commit |

## At the end

Count what the time went to: failed runs, waiting for machines or reviews, conflicts. Change the largest first, also when that
means fewer branches.
