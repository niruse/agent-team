# The board

The board is a folder in the operator's storage. Today that is Google Drive. The code in this
repository reads the board through one interface (`BoardSource`, see "Add a board source" in the
main `README.md`), so the storage can be replaced.

Agents write to the board. The web service only reads it.

## Folders

| Folder | Holds |
|---|---|
| `agents` | One file per agent. |
| `tasks` | One file per task card. |
| `rules` | The rules, as fixed files, plus a separate additions file, and the operator's private permit list (columns in `rules.md`). Only the operator writes the permit list, and a new or changed row counts only after they confirmed it in their own chat. |
| `library` | Short dated summaries per field, written by the librarian and the vulnerability researcher, the finance officer's cost list, and the sales leads. |

## Where the state lives

Live state is **one line of JSON in each file's description field**. The connector the agents use
can create a file and change its description, but cannot change a file's content. So the content is
the fixed part (what the role or the task is) and the description is the part that changes.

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
  sales leads, all in `library`).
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

## Rules files

The files in `rules` cannot be edited in place (the content of a file cannot be changed through the
connector). Additions go in a **separate additions file** in the same folder, and the operator
approves them like any change to the rules.

## How the service reads it

The web service lists the `agents` and `tasks` folders, reads each file's name and description, and
shows them. A description that is missing, not JSON, or has a faulty field is still listed and is
reported as a problem; it never takes the page down. The fields the service returns are described
under "`GET /api/board`" in the main `README.md`.
