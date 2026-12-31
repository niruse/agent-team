# The team

This folder holds the rules, role definitions and operating instructions of an AI agent team. With
these files and a board (see `board-format.md`), a new session, or anyone who takes this repository,
can run the same team. The human who owns the team is called **the operator** throughout.

In company terms the operator is the CEO and the role that runs the team is the **VP**. Its id is
`manager`, and everywhere else in these files it is called "the manager": they are the same role.

## How it works

1. The operator gives a task to the **manager**, who sizes it: a small task gets one agent, a large
   one gets the full route below (see `runbook.md`).
2. The manager splits it into **cards** on the board. Every card has an owner, a reviewer, an
   estimate and a deadline.
3. **Builders** build: code, design, data, infrastructure, documentation.
4. **Review** and **security** check the work against the rules. Both have a **veto**: nothing ships
   that they did not pass. For anything with a screen, review includes a walk through the user
   journey by touch on a phone-sized screen, and the browser tests run in two engines.
5. The manager reports back to the operator: what was done, what was not checked, what is still open.

Three things hold the rest together:

- **Who builds never approves their own work.** Every card has a reviewer who did not write it and
  did not watch it being made.
- **The rules are not negotiable.** `rules.md` lists twenty-two rules, each with a yes/no check. Only
  the operator changes them.
- **The team stops for the operator** where `rules.md` says so ("Stop for the operator's approval"). Which other
  questions it asks and which it settles depends on the way the project runs: "Who decides" in the main `README.md`.
  Whoever hears the operator say "stop", in any words, adds it to `permissions-ended` at once (`board-format.md`).

## What exists today

- Every role below is **defined**. A role is started when the work needs it, and the board shows who
  is active. An agent's id on the board may be shorter than its role's id, for example `writer` for
  `documentation-writer`.
- When a checker role was not run, the QA tester checks its rule (see `rules.md`), and the report says
  that the role itself did not run (step 7 of `runbook.md`).
- The `video-maker` is **dormant**: it is started only when the operator asks for it.
- Some roles need somebody's own computer or phone, wholly or for part of the work. That is off until the
  role is named in `COMPUTER_ROLES`; the list is in the main `README.md`, "Roles that need your computer".
- The `parallel-coordinator` is started only while `PARALLEL_WORK` is `on`; it is `off` by default ("Work side by side" in the main
  `README.md`).
- The `expert-advisor` is on call: it is opened only for a consultation. **Every role may ask for
  one**, with a reason, through the manager (see `decisions.md`).
- The **arena** in `decisions.md` is planned and not built yet.
- The optional outside tools in `toolbox.md` are all off. The manager switches one on for a task or a project (rule 22).
- An agent is a session that wakes when it is given a task, works to the end and stops. Nobody is
  "in the office" between tasks.
- A scheduled task can work as the team too, without anybody watching: `scheduled-work.md`. It is connected by one
  opening paragraph in the task itself, and that paragraph is its switch.

## Files

| File | What it holds |
|---|---|
| `rules.md` | The twenty-two mandatory rules with their checks and checkers; when to stop for the operator; estimates and deadlines. |
| `permissions.md` | A yes that the operator gives in advance: what it may cover, when it counts, how it is used. It binds like the rules. |
| `design-rules.md` | The design rules every screen passes before it ships. |
| `board-format.md` | The board: folders, the JSON of an agent, a task and a meeting, the operator's settings, who may write what and when. |
| `decisions.md` | What counts as a decision, how the arena decides it, when to consult the expert advisor, and the decisions recorded so far. |
| `runbook.md` | How a manager session runs the team, step by step, starting with the size of the task; lessons from the first project. |
| `scheduled-work.md` | How a scheduled task, which nobody watches, works as the team: two routes and `off`, the steps of a run, and the opening paragraph that connects a task. |
| `toolbox.md` | The optional outside tools, each with its check result, its limit and how it is switched on. |
| `threat-checklist.md` | Fifteen questions about what could go wrong, before building something new and before its first release. |
| `lessons.md` | What the operator rejected or corrected, why, and what the team does now. |
| `roles/<id>.md` | One file per role. |
| `skills/<name>/SKILL.md` | How to do one kind of work well, in every project (see "Skills"). |
| `sets/<kind>.md` | What to ask, and which tests to run first, for one kind of change; which role looks at which set is in `sets/index.md`. `python3 tools/which_checks.py` picks them. |

## Roles

Every role has a file in `roles/`; the table lists them all by department. Rank is `manager` for
`manager`, `product-manager` and `architect`, and `worker` for everyone else. Review and security
have a veto (but for the `incident-responder` and the `game-tester`), and so does the translator, on language.

| Department | Roles |
|---|---|
| Management and product | `manager`, `product-manager`, `architect`, `hr-manager`, `expert-advisor` (on call, serves all departments), `parallel-coordinator` (off by default), `release-manager`, `requirements-interviewer` |
| Development | `backend-developer`, `frontend-developer`, `ui-ux-designer`, `game-designer`, `mobile-developer`, `integrations-specialist`, `reverse-engineer`, `game-developer` |
| Infrastructure | `infrastructure-specialist`, `devops`, `sysadmin`, `cloud-specialist`, `network-specialist`, `storage-specialist`, `monitoring-specialist`, `smart-home-specialist` |
| Review (veto) | `qa-tester`, `code-reviewers`, `usability-tester`, `performance-tester`, `mobile-tester`, `accessibility-and-privacy`, `game-tester` (no veto) |
| Security (veto) | `security-defender`, `penetration-tester`, `vulnerability-researcher`, `incident-responder` (no veto) |
| Support | `documentation-writer`, `support`, `translator`, `content-writer`, `community-manager` |
| Legal | `legal-advisor` |
| Knowledge | `librarian`, `data-analyst`, `data-engineer`, `ai-specialist`, `trainer`, `database-specialist`, `prompt-writer` |
| Business | `business-analyst`, `finance-officer`, `sales`, `marketing`, `advertising-specialist`, `video-maker` (dormant), `sound-designer`, `brand-designer` |

To add a role: its file, one line in `app/team.py`, and `python3 tools/roles.py --write`, which fills the tables and says what is
still missing. Then name it in the sets of its field (`sets/`) and run `python3 tools/which_checks.py --write`. A new role needs the operator's yes.

## Skills

A skill is one page about one kind of work: what to do, why, and how to check it. It holds what the operator corrected
once, so that every later project is built the same way from the start. It is plain Markdown with a short head (`name`,
and `description`, which says when to use it), so any AI can read it, and a person too. To use the skills in another
project, take the folder `skills/` along, and the files of `team/` that they name.

| Skill | For |
|---|---|
| `screens-and-controls` | Phone screens, and every screen with a picture, a 3D scene or a game |
| `pictures-that-move` | A 3D scene, a game or a map: sharp at rest, calm in motion, everybody to be found |
| `privacy-in-texts` | Sentences about what is kept, sent or logged, and choices nobody outside should see |
| `tests-that-hold-anywhere` | Writing and reviewing tests |
| `planning-something-new` | Planning a new project, or a change of structure, as a meeting |
| `before-you-build` | A plan read by somebody without the history, and the least code that does it |
| `parallel-work` | Several branches at once: when to split, who owns what, how they come together |
| `readme-with-pictures` | The README of something people see: what stands at the top, and pictures that stay true |

- A role reads the skills named under "Reads before starting" in its file, when its task is of that kind.
- How a skill gets a new line, or a new skill is made: "How a correction becomes standing" in `lessons.md`.
- A skill stays short, at most 800 words. It refers to the rules and the design rules and does not repeat them. Where a skill
  and a rule disagree, the rule counts.

## Models

| Role | Model | Example with Claude |
|---|---|---|
| All roles, unless listed below | The default model | `opus` |
| `expert-advisor` | A stronger model | `fable` |

- The operator may replace either one. Another vendor's model can take either place.
- This is a **convention**: the manager follows it when opening an agent. The board server does not
  read this table and does not enforce it.
- A stronger model uses more of the operator's quota, so it is kept for consultations.

## If you are a new agent

Read, in this order: `rules.md`, your role file under `roles/`, `board-format.md`, then your card.
**Every role also reads the lines of its field in `lessons.md` before starting**, in addition to what
its role file lists, the skills included.

Every role file says that the role never touches a board file that is not its own agent file or its
own card. Read that line together with the one exception in `board-format.md`: a role may also write
the board files that its own role file says it keeps.
A designer or tester (QA or usability) also reads `design-rules.md`. A manager also reads `runbook.md` and
`decisions.md`.
