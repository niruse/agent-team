---
name: planning-something-new
description: Use it when something new is to be planned (a website, an app, a game, a service) or a change touches the structure of what exists. Who is called to the meeting, in which order each hands over what, when it ends, and what comes out.
---

# Planning something new

A meeting here is not a live talk. Each person writes in turn, one run each, and reads what was written before. With a
board, the notes are kept as `team/board-format.md` says ("Meetings"); without one, as files in one folder.

## When

- **Yes:** a new project; a change of storage, sign-in, hosting, an outside service or personal data; the operator asks.
- **No:** a text, a fix, one feature. In doubt no, until a builder meets a question that changes the structure.
  *Why:* a meeting costs about ten runs.

## The five stages

1. **The need.** The `manager` opens it, with a card and a deadline. The `product-manager` writes who it is for, what is
   in and out, what "done" means, and the open questions.
2. **The musts, side by side.** `security-defender`: what to protect, and from what. `accessibility-and-privacy`: what
   must hold, and which personal data is really needed. `ui-ux-designer`: the user's journey and the main screens.
   Specialists: the limits of their field.
   *Why before the skeleton:* what is there from the start does not have to be added later.
3. **The skeleton.** The `architect` writes the recommendation, with an answer to every must.
4. **The holes, side by side.** `expert-advisor`: what breaks, what is missing. `qa-tester`: can "done" be tested? Those
   who wrote the musts: was each one met? After two rounds the `manager` settles.
5. **Decide and divide.** Decisions with their reason and what was not chosen; then the spec; then cards, each with an
   owner, a reviewer, an estimate and a deadline.

No code is written before the end.

## Who

Always: manager, product manager, architect, security defender, expert advisor, QA tester. With screens: designer,
accessibility and privacy. By field: game designer, database, integrations, infrastructure, storage. Personal data or
terms: legal advisor. Money: finance officer. At most 8; the architect asks others and names them.

## A note

- **It begins with the result,** in one or two sentences, with the worst thing found among them. That line is all many
  people read, and nobody else shortens it.
- **Only what you did or know.** No answer in somebody else's name.
- **A question names who can answer it.** It is open until an answer names it.

## The operator

They ask and add, to one or to all. Their words are kept as written. What they add goes into
the spec, and they are told where. A report begins with what was decided, then what waits for them, then the rest.

Five choices are their settings (`team/board-format.md`, "Settings"). Without a setting, the first value counts:

| Setting | Values |
|---|---|
| `AFTER_MEETING` | `approve first`: they approve the plan before building. `build`: building starts, and they are told |
| `DISAGREEMENT` | `think together`: say why, offer another way, and work it out with them. `say once`: say it once, then do it |
| `WHEN_AWAY` | `wait`: what depends on their answer waits. `go on`: the people at the table settle it, with the reason, marked "assumed by the team" |
| `OPEN_MEETINGS` | `by itself`: big work gets a meeting, and they are told. `when asked`: only then |
| `HOURLY_CHECK` | `off`, or `on`: look every hour for what they wrote; it uses their allowance |

- **The last word is theirs,** also after thinking together. Meanwhile only what depends on it waits, and `go on` does
  not settle a disagreement with them.
- **What was assumed is shown to them first,** and they can turn it round. A personal fact is never assumed: it is left
  out, and the note says so.
- **Not among these:** what `team/rules.md` says always waits for them, such as money, deleting, secrets, private data,
  contacting people, giving access, legal commitments, and weakening a check. `go on` never applies to it, and `build`
  permits neither pushing nor deploying.

## The end

It ends when all four are true; otherwise it is "stopped", with the reason:

- Every must has an answer.
- Every question is answered, or is a card with an owner.
- Everything the operator added has a place in the spec.
- Every card has an owner, a reviewer, an estimate and a deadline.

What comes out: the spec, `docs/architecture.md` in the project, the decisions, the cards. *Check:* somebody who was not
at the table reads the spec (`team/skills/before-you-build/SKILL.md`). If they would build something else, it is not finished.
