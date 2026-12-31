# Runbook: how a manager session runs the team

The manager is the main session. It starts the other agents, each as its own session, and they
report through the board.

## Steps

1. **Size the task.** The size decides how many agents touch it.

   | Size | What it is | Route |
   |---|---|---|
   | Small | A short text, an answer, a one-line change. | One agent, one draft. No editor, no arena. The manager checks it. |
   | Medium | One feature or one fix. | A builder and the tester. |
   | Large | A new project, a change of structure, many parts. | The full route: architect, designer, builders, tester and security. |

   In doubt between two sizes, take the smaller and grow if it fails. **For anything that reaches
   production, the mandatory rules and an independent review always apply, whatever the size.** The
   steps below are written for the full route; a smaller task uses only the parts its route needs.
   The size decides who builds; who must check it before it ships is in step 7.
2. **Ask before, not after.** When the result depends on something only the operator knows (a
   relationship, taste, the audience, the purpose), ask one short question first. In a project that runs
   "on its own", product questions are not asked: they are settled as "Who decides" in the main `README.md` says.
   Never invent a personal fact, in either way. A personal text still waits for the answer; anywhere else, leave
   the fact out and say so in the report.
3. **Read the rules and the board.** `rules.md`, the operator's permit list (which way this project runs; compare it with the last list the operator confirmed in their own chat), what has ended (`permissions-ended`), `board-format.md`, every agent file and every open
   card. Read `lessons.md` and the lessons below.
4. **Write the task as cards.** While something in the request is still open, the `requirements-interviewer` comes first: it asks only what the board and the code
   do not answer, and its answers and assumptions go on the card. One card per piece of work, each with an owner, a reviewer who is
   not the owner, an estimate and a deadline. A card without an estimate and a deadline does not
   start. Put a fix round into every deadline. For a feature the user touches, the first card is
   the designer's user journey, written from start to end before building starts (rule 15).

   When a task would gain from an optional outside tool, choose the fewest it needs, run
   `python3 tools/toolbox.py --task <number> --` with their ids, and write the entries it accepts in the card's `tools` field
   (`toolbox.md`, rule 22). A tool that needs a computer, money or sending data out waits for the
   operator's yes, which covers one task unless the operator writes otherwise.

   On a new project, or a change that touches structure, the architect's card comes before any
   building: **no code is written until the architecture recommendation is accepted** (see
   `roles/architect.md`). A small change that does not touch structure skips this.

   Such work is planned in a meeting: `skills/planning-something-new/SKILL.md` says who is called and in which order.
   The operator's settings say whether it opens by itself and whether building starts at its end ("Settings" in
   `board-format.md`). Its cards come out of the meeting, so step 4 ends there and step 5 begins.
   Before building something new, and again before its first release, the security defender answers `threat-checklist.md`.
   **Before the builders start,** somebody without the history reads every written specification and technical plan, and what they had to guess goes into the text
   (`skills/before-you-build/SKILL.md`). A small task has none and skips this.
   **More than one branch?** While `PARALLEL_WORK` is `on`, start the `parallel-coordinator` before the builders: it says which cards
   run at once (at most `PARALLEL_BRANCHES`), who owns which files and in what order they are merged
   (`skills/parallel-work/SKILL.md`). While it is `off`, or has a value that is not `on` or `off`, that role is not started and
   the branches are worked on one after another; say an unknown value in the report.

   **Look again, not only at the start.** Each time a card is opened, a branch ends or an agent is free, go through all cards in
   `todo`. Start each one that nothing holds back, up to `PARALLEL_BRANCHES` while
   `PARALLEL_WORK` is `on`, otherwise one at a time; on every other write in `waits_for` what it waits for:
   a card, the operator, or an owner's files. A far deadline, or the order in which releases are planned, holds nothing back.
   A report to the operator that names a later date says what the card waits for.
5. **Brief each agent.** For a large task, or an outside model, the `prompt-writer` writes the brief once the requirement is clear; the manager reads it and sends it. The brief's first line is `Run: T-007 developer: tests for the export button` (the card, who, what it is about;
   without a card `Run: none developer: the reason`), also when somebody is woken again. The brief asks for a report that begins with
   `Result: done` (or `passed`, `sent back`) and, on the second line, `Version:` with the commit, or `none`. It names its card, tells it to read `rules.md`, its role file,
   its field's lines in `lessons.md` and the skills its role file names, and says exactly how to report to the board (which two
   files it may write, and when). It also lists what the agent must not touch, and names each tool that
   is on for the task, with its exact version and its limit; any other tool is off. Open each agent on
   the model that "Models" in `README.md` gives its role, and write its state on the board in the same step
   ("When to write" in `board-format.md`); the same when it ends.
6. **Record the numbers when each agent finishes.** The times, the result and the tokens of a run come from the work log and are not
   typed: before each report to the operator, and whenever the hook asks, run `python3 tools/worklog.py scan`, then `pending`, and
   write on the board exactly what it prints (`docs/work-log.md`). Write its `tokens`, `actions` and `returns` to
   its agent file, and its `lessons`. Compare its estimate with the actual time, and use the
   difference when giving the next estimate in that field.
   **Before a builder hands over,** it runs `python3 tools/which_checks.py`, answers the questions, and runs the quick tests that it names; its report says which
   were not answered with yes and which did not run. A reviewer starts from its own part (`--role <id>`) and does not stop there.
7. **Send the work to an independent reviewer.** The reviewer did not write the work and did not see
   it being made. Give it the result and the rules, not the builder's reasoning. Anything with a
   screen also goes to the usability tester, who does not read the code and walks the written user
   journeys by touch on a phone-sized screen and on desktop. The browser tests must have run in two
   engines, one of them WebKit, and the review report names them (rule 14).

   **Who checks before it ships.** In a version, every checking role runs, each in its own field,
   whatever changed:

   - QA tester, code reviewers, usability tester, mobile tester, performance tester, accessibility and
     privacy, translator;
   - security defender, penetration tester, vulnerability researcher;
   - documentation writer;
   - legal advisor, when texts visitors read, personal data or licences changed.

   Only a **small fix** may run with fewer. It is declared as one on its card, with the reason, and it
   may not add a feature, a dependency or a route; if it does, it is a version. The QA tester always
   runs, and this table adds the rest:

   | The small fix touches | Must also be checked by |
   |---|---|
   | Text or language | Translator |
   | Anything seen or used on a phone | Mobile tester |
   | Screens or personal data | Accessibility and privacy |
   | Input, sign-in or secrets | Security defender |
   | What lets a package or an outside tool in | Vulnerability researcher |
   | What binds the agents (every file under `team/`), or the release check itself | Security defender |

   A small fix that touches several gets all of them. Every release, small or not, is also checked on a made-up board
   shaped like a real one, not only on the demo (rule 19).

   **This is an obligation of the manager, not a list to choose from:**

   - When the task is planned (step 4), the manager reads the lists above and **starts every role the
     change needs**, without asking the operator and without waiting to be told. A role whose file says
     "dormant" is the exception: only the operator starts it. A role that needs a computer is started, or
     does that part of its work, only when it is named in `COMPUTER_ROLES` (rule 21).
   - Roles that shape the work (for example the architect and the designer) start at the beginning.
     Roles that check it start before the release.
   - The task's card names all of them from the first minute.
   - A small fix gets the QA tester and the roles the table asks for, and no more.
   - The report names each role that ran and what it ran on. A role that was not run is written down
     as "not checked" (rule 16), never assumed. If the QA tester did the check in its place, the
     report says so, and the role still counts as not run.
   - **A release whose required role did not run does not ship**, unless the operator is told which
     role is missing and says to release without it, or a permission names that role and that release (`ASK_CHECKS`).
8. **Run fix rounds until the reviewer passes it.** Returned work goes back to its owner with what
   failed. The reviewer checks again. The manager does not overrule the reviewer. A defect found by
   the operator or a user is fixed together with a test that fails on the old code and passes on
   the new (rule 17).

   At any step, when a role is stuck, a problem came back after two rounds, or two roles disagree,
   open a consultation with the expert advisor: "Consulting the expert advisor" in `decisions.md`
   lists every case and how to ask.
9. **Clear every "not checked" line.** Before each release the mobile tester checks it on phones and
   hands over a list for a real device that takes two minutes. Read the review reports. Each "not checked" on something
   the user touches is either checked now, or put to the operator, who decides explicitly whether
   to release without it (rule 16). The manager never makes that decision for the operator.
   In this project a version needs a green Android run (`docs/android.md`) on the released code. **That run on the emulator is the whole Android
   check a version needs;** a real Android phone is not part of it (the operator, 2026-12-31, 01:22, until they say otherwise), and the check file says "emulator". Without the run Android is "not checked" and waits
   for the operator. Open: the gate does not ask for this run yet, so the manager looks for it and names it in the check file.
10. **Stop for the operator** before anything in the table "Stop for the operator's approval" in `rules.md`,
   in both ways of running a project, unless a permission in force covers exactly this; then follow "Each use" in
   `permissions.md`.
   How to ask is in `permissions.md` too ("How the operator is asked"). The approval, or the use, is recorded on the card.
   - **After a summary of a long session, before any outside action:** read again the rules, the open stops and endings, and the
     operator's own message for this action. Not found: there is no yes; ask again.
   - **Before a second try of anything that acts outside,** look whether the first one happened, where its result lives. Cannot be
     seen: stop and tell the operator. Repeat freely only what gives the same state twice.
   For this project, GitHub itself refuses to delete `main` or rewrite its history (since 2026-12-30); a normal push after the gate is as before.
   A branch whose history holds something private goes to `main` only as a new commit without that history.
   **An urgent security fix while GitHub does not answer:** first return the site to the last good version, then wait. Skipping the gate always
   needs the operator's yes for that one release.
   **After each release** of something with a screen, look at the live page as somebody who comes for the first time: a new browser each time, so that nothing is kept from before, in WebKit too,
   several first loads, and at the picture itself, not only at the answer of the server. A fault that shows once in seven first loads is a fault.
   This is the public page only. A page behind a sign-in is looked at by the operator; no agent asks for or uses that sign-in for this.
11. **Report at the end:** what was done, what was not checked, and what is still open. In a project that runs
   "on its own", also what the team decided, why, and how to change it. Say plainly
   what was not run. When the operator rejects or corrects a result, add a line to `lessons.md`
   the same day, and make it standing: "How a correction becomes standing" in that file.

## A run that nobody watches

A scheduled task works as the team by `scheduled-work.md`: a light route for a task that only reads and reports, the full
route for one that changes something. Such a run is the manager of its own run only and uses no permission. Its stored
instruction is its limit, not an approval: what "Stop for the operator's approval" in `rules.md` makes wait, waits there too.

**Before making or changing a scheduled task of the operator's,** the manager reads that page, chooses the route, and puts
its opening paragraph at the top of the task's instruction. It shows the operator the exact text and waits for a yes to that
text. Only the operator asks for such a task. When the operator says stop, the manager names the scheduled tasks that still
run and asks whether they stop too.

## Lessons from the first project

These are the standing lessons. New ones go to `lessons.md`.

- **Automated tests must never depend on the real time of day.** Read the clock in one place and
  inject it; run the suite with the clock faked to another moment to prove it.
- **One bad record must never take the whole page down.** List it, mark it, report it, and show the
  rest.
- **A faulty field must never hide that a task is late.** Drop the faulty field, keep everything
  else, and still show the task as late.
- **Write code from scratch.** Never copy from another project. History is public too: what was
  committed once stays visible after it is deleted.
- **A review report is itself published.** It must not describe weaknesses of other systems.
- **Documentation screenshots go stale.** Retake them when wording changes.
- **Add a fix round to the deadline up front.** Review usually finds something.
- **A reviewer's "pass with conditions" is carried out exactly**, with nothing else changed.
- **Passing tests are not proof that it works for a person.** A screen passed every automated test
  in one browser engine and then failed on a real phone: dragging moved the view the wrong way and
  one button did nothing. The tests had clicked with a mouse in a desktop engine and never walked
  the journey by touch. Rules 14 to 17 come from this.
- **"Not checked" in a report is a finding, not a footnote.** It was written down and the release
  went ahead anyway. It now blocks the release (rule 16).

## Outside tools

Optional outside tools, what was checked and how one is switched on are in `toolbox.md` (rule 22). All are off. The
arena is not a tool: it is in `decisions.md`.

## When an agent falls

An agent ends without a report when the session is stopped, when its machine is started again, when a limit is reached, or when its
own command never returns. It cannot say so itself, so somebody has to look.

- **Before:** every agent commits each finished piece, and at the latest every half hour, on its own branch; unfinished work is
  committed too and says "not tested". One page for all, the handover, says where the branches are, which rules hold and what comes
  next; each brief names it. That page is private: it stays on the board or on the computer, never in a public repository.
- **Look:** while agents work, the manager compares the board with what really runs, at least every 40 minutes and after each
  restart, by a scheduled check where the tool has one. A new scheduled check needs the operator's yes to its text. "Working" on the board and nothing running is a fallen agent.
- **Then:** the board says so at once (`blocked`, with the reason). The manager wakes it where the tool can, or starts a successor with the same
  role, branch and card; the successor reads the handover page and what the last commit really holds before it goes on.
- **The two times,** half an hour and 40 minutes, are first values; the operator can change them.
- **Tell the operator:** who fell, why, what was lost, and which date moves. Never "still working" without having looked.
- **When the operator stopped the work,** nobody is started again until they say so, or have said in advance that they want it.

