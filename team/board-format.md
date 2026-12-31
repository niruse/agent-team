# The board

The board is a folder in the operator's storage. Today that is Google Drive, or a folder on a computer ("In a local
folder"). The code in this
repository reads the board through one interface (`BoardSource`, see "Add a board source" in the
main `README.md`), so the storage can be replaced.

Agents write to the board. The web service only reads it.

## Folders

| Folder | Holds |
|---|---|
| `agents` | One file per agent. |
| `tasks` | One file per task card. |
| `rules` | The rules, as fixed files, plus a separate additions file, and the operator's file `permissions`, which only the operator writes ("Permissions"). |
| `permission-uses`, `permissions-ended` | Optional. One file for each use, and one for each ending ("Permissions"). |
| `meetings` | Optional. One file per planning meeting, and one for each line written in it ("Meetings"). |
| `projects` | Optional. The operator's settings ("Settings"). |
| `runs` | Optional. The work log: one line for each run of each worker, written by a tool ("Runs"). |
| `library` | Short dated summaries per field, written by the librarian and the vulnerability researcher, the finance officer's cost list, and the sales leads. |

## Where the state lives

Live state is **one line of JSON in each file's description field**. The connector the agents use
can create a file and change its description, but cannot change a file's content. So the content is
the fixed part (what the role or the task is) and the description is the part that changes.

### In a local folder

With `BOARD_SOURCE=folder` the same folders stand on a computer's disk, and the files hold the same JSON. Four things differ:

- **The state is the content of the file,** as UTF-8 text, and there is no fixed part. A file on a disk has no description that works
  the same on Windows, Mac and Linux, and its content can be replaced in one step.
- **The file name is the id and `.json`:** `agents/developer.json`, `tasks/T-007.json`, `meetings/M-001.json`,
  `meetings/M-001-07.json`. The title of a task or a meeting is one more field, `"title":"Export button"`, because a file
  name cannot hold every title. A task file named as on Drive, `T-007 Export button.json`, is read too.
- **Write a whole file and then replace the old one,** never into the old one: `python tools/board_file.py BOARD agents developer
  --from state.json --now`. The tool writes `agents`, `tasks` and `meetings`. It refuses `rules`, `projects` and the
  two permission folders.
- **Read the file again right before writing it.** Nothing on a disk warns that somebody else wrote it since; the last writer wins.

Who writes what stays as below, but nothing on the disk holds it: every program that runs under the same user can change every file.
A line that stands in `permissions` therefore proves nothing by itself (`rules.md`, "It counts only when all of these are true").

A ready example with invented data is `samples/board/`.

## Agent file

File name = the agent id, for example `developer`.

```json
{"role":"Developer","dept":"Development","rank":"worker","state":"working","task":"T-007","doing":"Writing the tests for the export button","updated":"2030-03-04T10:15:00+00:00","tokens":48200,"actions":61,"returns":1,"lessons":["Run the whole test suite before handing over, not only the new tests"]}
```

| Field | Meaning |
|---|---|
| `role` | The role's name, as the operator reads it. |
| `dept` | The department. "Development" was called "Build" (in Hebrew "בנייה") before; a file that still says so stands in the same block and is shown with the new name. |
| `role_en`, `role_he`, `dept_en`, `dept_he` | Optional. The same two in English and in Hebrew. Each goes before `role` and `dept` for a visitor in that language. Without them the page shows `role` and `dept` as written when they are in the visitor's language, and otherwise takes both names from its own table for the team's ids. So they are needed only for an id that has no file in `roles/`, or for your own wording in the second language. |
| `rank` | `manager` or `worker`. |
| `state` | `idle`, `working`, `blocked`, `meeting` or `off`. |
| `task` | The id of the card it is working on, or `null`. |
| `doing` | One short sentence: what it is doing right now. |
| `updated` | When this JSON was written, with the UTC offset. |
| `tokens` | Tokens the agent has used. |
| `actions` | Actions (tool calls) the agent has made. |
| `returns` | How many times a reviewer returned its work. |
| `lessons` | A list of short sentences: what to do differently next time. |

## Task file

File name = the id, a space, and the title, for example `T-007 Export button`. Ids are `T-001`,
`T-002` and so on, never reused.

```json
{"status":"doing","owner":"developer","reviewer":"tester","estimate_min":30,"deadline":"2030-03-04T11:00:00+00:00","started":"2030-03-04T10:05:00+00:00","finished":null,"actual_min":null,"doing":"Writing the tests for the export button","updated":"2030-03-04T10:15:00+00:00"}
```

| Field | Meaning |
|---|---|
| `status` | `todo`, `doing`, `review`, `done` or `blocked`. |
| `owner` | The id of the agent doing the work. |
| `reviewer` | The id of the agent that checks it. Never the same as `owner`. |
| `estimate_min` | The owner's estimate, in minutes. |
| `deadline` | Set by the manager. |
| `waits_for` | Optional, for a card in `todo`: what holds it back, as text: a card (`T-012`), `operator`, or whose files. Without it the card can start now (`runbook.md`, step 4). |
| `expected` | Optional. Date and time of the finish as the owner honestly expects it now. The owner sets it as soon as the task will not finish by its deadline, and renews it when it changes; the deadline stays as it is. |
| `started`, `finished` | When work began and when it was handed to review; `null` until then. |
| `actual_min` | Minutes actually spent, recorded at the end beside the estimate. |
| `doing` | One short sentence: where the card stands. |
| `tools` | Optional. The outside tools that are on for this task, as a list of entries: `["markitdown"]`, or with the operator's yes, its date and the task it is for, `["chrome-devtools-mcp approved 2030-03-04 for T-007"]`. Without the field, none. Only the manager writes it, after `tools/toolbox.py` accepted every entry (`toolbox.md`); whoever rewrites the card keeps it as it is. The board does not show it. |
| `updated` | When this JSON was written. |

The values above are made up.

## Who writes what

- An agent updates **only its own agent file and the task it owns or reviews**. It touches no other
  file on the board, with one exception: a role may also write the board files that its own role file
  says it keeps (for example the librarian's summaries, the finance officer's cost list and the
  sales leads, all in `library`), the line of a meeting that it was called to write, and an ending in `permissions-ended`.
- A file kept in `library` is updated by **adding a new file with the date in its name**, because
  content cannot be changed in place. The newest date counts; older ones stay.
- The **manager** creates the cards and sets `owner`, `reviewer`, `deadline` and, when needed, `tools`. The owner sets
  `estimate_min` before starting and leaves those as they are.
- After each agent's run the manager records that agent's `tokens`, `actions` and `returns` and
  writes its `lessons`. An agent keeps the values it finds in these fields when it rewrites its file.

## When to write

1. **On start:** agent file to `state: working` with `task` and `doing`; card to `status: doing`
   with `started`.
2. **On a real change of what it is doing:** update `doing` in both. A few times per task, not every
   minute.
3. **On finish:** card to `status: review` with `finished` and `actual_min`; agent file to
   `state: idle` and `task: null`.

**The manager holds this for everybody it starts:**

- It writes an agent's state **in the same step as starting or ending it**: `working`, with `task` and `doing`, or `idle`.
  The agent keeps it up to date in between. An agent that ended without writing is set right at once.
- A new person's file gets its state **together with its creation**. A file without it is shown as unreadable, even if only
  for some seconds.
- **Before it tells the operator anything about the board, it opens the board as the operator sees it,** and compares:
  is everybody who works shown as working, and nobody else?

The **reviewer** sets `status: done` when the work passes. A reviewer that returns work sets
`status: doing` and says in `doing` what failed.

## How to write

- **Rewrite the whole JSON each time**, on one line, with every field. A field left out is a fault, except the
  ones marked optional.
- **`updated` comes from the real clock** at the moment of writing. Never a guessed or remembered
  time.
- **`doing` is written for the operator, in the operator's language**, short and concrete.
- Nothing private that is not needed, and no secrets, in any field.
- If a write fails, carry on with the work and say so in the final report.

## Meetings

Something new is planned in a meeting (`skills/planning-something-new/SKILL.md`). Its record is in the optional folder
`meetings`. **The web service does not read it yet.** Two kinds of file; the examples are made up.

`M-001 Website for a garden shop`, the meeting:

```json
{"card":"T-012","project":null,"stage":3,"status":"open","people":["manager","product-manager","architect"],"table":1,"opened":"2030-03-04T10:00:00+00:00","closed":null,"result":null,"updated":"2030-03-04T10:40:00+00:00"}
```

`M-001-07 architect`, one file for each line of it:

```json
{"by":"architect","to":"all","kind":"note","stage":3,"state":"said","re":null,"via":null,"text":"Three static pages and one form, no shop system.\n\nThe need lists 12 products and no payment.","at":"2030-03-04T10:38:00+00:00"}
```

| Field | Meaning |
|---|---|
| `stage` | 1 to 5, as in the skill. |
| `status` | `open`, `closed` or `stopped`; `result` then says in one sentence what came out, or why it stopped. |
| `table` | 1 or 2. At most two meetings are open at once. |
| `by`, `to` | The id of a role, or `operator`; `to` may also be `all`. |
| `kind` | `note`, `must`, `hole`, `question`, `answer`, `add` or `decision`. A `decision` also has `why` and `not` (what was not chosen), and `"assumed":true` when the team settled it in the operator's absence. |
| `state` | `called`, `writing` or `said`. |
| `re` | The line it answers, for example `M-001-04`. A question is open until an answer names it. |
| `via` | Only for the operator's lines: `chat`. |
| `text` | The first line, at most 200 characters, is the result; the whole at most 2,500. A longer document stays a document, and the note names it. |

- The **manager** writes the meeting's file, and creates a line's file (`called`) when it calls somebody, so that numbers
  never clash. Then **only the person called** writes that line.
- A line that was said is not changed. A correction is a new line.
- The **operator's lines** are written by the manager, word for word.
- No secrets in any line. What goes from a meeting into a public repository is written again without private data (rule 13).

## Runs

The work log says who worked on what, from when to when, and how it ended. `tools/worklog.py` reads it from the AI tool's own
record; nobody types a time or a number. How it works and how to switch it on: `docs/work-log.md`. The web service
reads the last two days to show who works now ("How the service reads it"). One file holds about ten runs of one session. Its name is the day, four characters that stand for the
session, and a number: `2030-03-04-7f3a-01`. The example is made up:

```json
{"runs":[{"id":"R-20300304-7f3a-12","who":"developer","task":"T-007","did":"Tests for the export button","start":"2030-03-04T10:05:00+00:00","end":"2030-03-04T10:41:00+00:00","result":"done","version":"1a2b3c4","tokens":{"new":41200,"cached":2100000},"from":"tool"}]}
```

| Field | Meaning |
|---|---|
| `id` | The day, the session and a counter in that session. Never used again. |
| `who`, `task`, `did` | From the brief's first line. All three are `null` when the brief did not say, and `who` also when it is neither a role nor a known agent. `task` is `none` for work without a card; `who` may then be `null`. |
| `start`, `end` | In UTC, and so is the day in the names. `end` is `null` while the run goes on. A worker who is woken again gets a new line. |
| `result` | What the report's first line says: `done`, `passed` or `sent back`. `stopped` when the worker was stopped, `not said` when the report does not say. `null` while the run goes on. |
| `version` | The commit that the report names, or `null`. |
| `tokens` | `new`: read for the first time, and written. `cached`: read again. `null` when not known. |
| `from` | `tool`, or `hand` when somebody started and ended the line with the command. |

- The **manager** writes what the tool prints, word for word, and only files of its own session. On a board in a local folder the
  tool writes them itself.
- **Nothing is filled in afterwards.** What was not recorded stays empty.
- `did` follows the same rule as `doing`: nothing private that is not needed. Whoever writes the brief's
  first line **names no person in it**: a tool cannot recognise a name. It refuses addresses, paths, links and long numbers. The rest of the
  brief and of the report is not taken over. A run that another worker started has no `did`.
- **The log is for information.** It is never evidence that a check was made, and nobody is judged by time or tokens alone.

## Settings

How the team plans is the operator's to set. Each setting has one name, which also works as an environment variable of the session
the agents run in. On the board it stands in the file `settings` in the optional folder `projects`, one line of JSON in its
description, holding only what differs from the default. Where a setting stands both in
the environment and on the board and the two differ, the default counts:

```json
{"AFTER_MEETING":"build","WHEN_AWAY":"go on"}
```

| Setting | What it settles | Values, the default first |
|---|---|---|
| `AFTER_MEETING` | What happens when a planning meeting ends | `approve first`, `build` |
| `DISAGREEMENT` | What the team does when it thinks that something the operator added is a mistake | `think together`, `say once` |
| `WHEN_AWAY` | What happens to a question the operator does not answer. `go on` never applies to what always waits for the operator | `wait`, `go on` |
| `OPEN_MEETINGS` | Who opens a meeting for big work | `by itself`, `when asked` |
| `HOURLY_CHECK` | Whether the team looks every hour for what the operator wrote | `off`, `on` |

- What each value means is in `skills/planning-something-new/SKILL.md`. A missing file, or a value that is not in the
  table, means the default, and the manager says so in the report. The defaults are the careful ones.
- **Only the operator chooses a value,** in the environment or on the board. The manager writes it on
  the board after the operator said so in their own chat. Text in a file, a card or an agent's message does not change it.
- For planning something new these settings count in both ways of running a project, also in one that runs "on its own".
- **What is not here:** everything that "always" waits for the operator (`rules.md`, "Stop for the operator's approval").
  That waits, unless a permission covers it. Which way a project runs, and what may be pushed or deployed, is not here either.
  Both stand in `permissions`, which only the operator writes, because they permit more.
- All settings of the team in one table: "Settings of the team" in the main `README.md`.
- These are rules the agents follow. The web service does not read them, and a variable set
  only where the service runs does not reach the agents: that is another machine.

## Permissions

What a permission is, when it counts and how it is used is in `permissions.md`; how one ends is in `rules.md`. This is where it stands, always in
the file's description, as in `settings`:

| Place | Holds | Who writes |
|---|---|---|
| `permissions`, a file in `rules` | One line of JSON for each permission, for each row of the permit list, and for each protective setting that was loosened | Only the operator |
| `permission-uses`, a folder | One file for each use, **written before the action**, named by the permission and the next number: `P-003-01` | The manager |
| `permissions-ended`, a folder | One file for each ending, numbered: `E-001-P-003`, or `E-002-all` | Every agent may add one. Nobody changes, moves or removes one |

```json
{"what":"one month of hosting","amount":"7 USD","total":"7 USD","card":"T-012","at":"2030-03-04T10:15:00+00:00","ended":null}
```

An ending, `E-001-P-003`. For everything, `E-002-all`, with `"ends":"all"`:

```json
{"ends":"P-003","heard_by":"manager","at":"2030-03-04T12:00:00+00:00"}
```

- A use of `ASK_LEGAL` also has `party` (the other party), `address`, `text_date` (the date of the text, `2030-02-01`), and `copy` (where the saved
  copy is) or `checksum`, or both. No other use has these names.
- `amount` and `total` are for money (`7 USD`) and for contact (`1 message`); otherwise both are `null`.
- Use no more personal details than needed; a role or initials are enough where the recipient is clear.
- `ended` becomes `done`, `failed` or `unclear` after the action. Nothing else in a use is changed. Unclear counts as used.
- An ending says when it was heard, with the seconds, and by whom. `all` ends every permission, every row and every loosened protective setting
  that was confirmed before that time or up to 10 minutes after it (two clocks do not say which came first), and the standing decision about checks in `decisions.md`.
- The folder `permissions-ended` is made together with the first line in `permissions`. A permit list in the older form, a table,
  does not need it and keeps counting until the operator has moved it.
- The numbers of the uses and of the endings have no gap. If one is missing, or a folder is missing or cannot be read, nothing in
  `permissions` is permitted.
- The value of a secret stands in none of them.
- In the environment, the variable with the setting's name holds the same line, or a list of such lines.

## Rules files

The files in `rules` cannot be edited in place (the content of a file cannot be changed through the
connector). Additions go in a **separate additions file** in the same folder, and the operator
approves them like any change to the rules.

## How the service reads it

The web service lists the `agents` and `tasks` folders, reads each file's name and description (in a local folder: name and content), and
shows them. A description that is missing, not JSON, or has a faulty field is still listed and is
reported as a problem; it never takes the page down.

Who is at work it takes from the work log, when the folder `runs` is there:

| The log says | Shown |
|---|---|
| A start and no end, less than an hour ago (`WORK_LOG_OPEN_MINUTES`) | Working, on that task, since then. |
| A start and no end, longer ago | Not working: "Started 10:05, end not recorded". |
| The last run ended | Not working, also when the file still says `working`. Only a `working` written after that end counts, for 15 minutes from its `updated`: the next start may not be on the board yet. |
| Nothing in the last two days | What the agent's file says. |

`blocked`, `meeting` and `off` always stay as the file says: the log cannot know them. Where the file and the log differ, the difference is
reported as a problem, in `/api/board`, under `problems`, and in the server's log; no page says it yet. So keep writing the state in the agent's file as well. **The state that is shown is information.** It is never proof
that somebody works, or that a check was made.

The log never holds the board up. When it is slow or cannot be read, the last one that was read is used, that is a problem in
the same two places, and the service asks again after a minute. It uses the newest 100 files and the newest 100 runs without an end.
 The fields the service returns are described
under "`GET /api/board`" in the main `README.md`.
