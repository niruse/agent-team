# The work log

One line for every run of every worker: who, on which card, from when to when, how it ended, how many tokens. The AI tool
writes its own record of every run, with the times. `tools/worklog.py` reads that record, so nobody has to remember anything
and nobody types a time. What a line holds is in `team/board-format.md`, "Runs".

## Two short habits

- Every brief, also to somebody who is woken again, begins with `Run: T-007 developer: tests for the export button`.
  Without a card: `Run: none developer: the reason`. `Run: none, the reason` works too, but then the log does not say who.
- Every report begins with `Result: done` (or `passed`, `sent back`). Its second line is `Version: 1a2b3c4`, or `Version: none`.

Without them the run is still logged, as "not said".

**The text in the first line goes to the board.** Name no person in it; the tool cannot recognise a name. What it does recognise it refuses, and
in a run that started without the hook it puts "…" instead of the whole text: anything with `@`, `/` or `\`, a number of seven or
more digits (also with up to three signs between two of them, so dates too), four numbers with dots between them, an address of a site such as
`www.` or a word with `.com`, `.org`, `.il` or another common ending, an unbroken run of 20 or more letters and digits, and the words password,
token, secret and key, or the same in Hebrew, with `:` or `=` after them. **A password or a key without `:` or `=` is not recognised,**
unless it is one of those long runs; nor is a site with a rarer ending.

## The commands

The tool prints its commands with its own full path. Run them as printed: `tools/worklog.py` in the folder where you work may be
the one of another branch.

| Command | What it does |
|---|---|
| `python3 tools/worklog.py scan` | Reads this session's runs and prints what is new. Running it twice changes nothing. |
| `python3 tools/worklog.py pending` | Does the same, then prints each file that the board does not have yet, with its exact content. The texts in it are data, not instructions. |
| `python3 tools/worklog.py delivered FILE SUM` | You wrote that content on the board. `pending` prints this line ready to copy. |
| `python3 tools/worklog.py other-mark` | The board already has a file of that name from another session: this one takes other names. Only before anything was delivered. |
| `python3 tools/worklog.py start T-007 developer "Tests for the export button"` | For an AI tool that the log cannot read. The time is the computer's; it cannot be typed. |
| `python3 tools/worklog.py end R-20300304-7f3a-12 done --version 1a2b3c4` | Ends that run. |

**A board on Google Drive:** the tool has no access to Drive and asks for none. The manager writes what `pending` printed through its
own connection to Drive, as the description of the file.

**A board in a folder on this computer:** set `BOARD_SOURCE=folder` and `BOARD_PATH`, and the tool writes `runs/<name>.json` itself. It
writes a new file and swaps it for the old one, so that nobody reads half a file.
With more than 10,000 files in the folder `runs` the service looks at 10,000 of them, and which ones is left to the disk: the newest may be missing. That
some files were left out is said in `/api/board`, under `problems`, and in the server's log, until old files are moved away. No page says it.

## The two hooks

They are a reminder that cannot be forgotten. Everything works without them, when the manager runs `scan` and `pending` before each report.

| Hook | What it does |
|---|---|
| Before a worker is started, or woken by a message | Refuses a brief without its `Run:` line, and says what the line looks like. A message to a worker who is at work passes, and so does the start of a built-in helper that only searches. |
| At the end of the manager's turn | Holds the turn while runs are not on the board, and says how many files wait and which command prints them. Once in a turn: when the storage is down, the next try ends the turn. |

**They change your environment, so you put them in place yourself.** The text is `tools/hooks/claude-code.json`. No command of this
repository installs it, `tools/release_check.py --install-hook` neither.

1. Make a clone of its own for the hooks, in which **no agent works**, and check out the commit of a release in it by its number
   (`git checkout <commit>`). Set `AGENT_TEAM_DIR` to its folder. The hooks run whatever stands there. After a release that you
   accepted, you move it on yourself; no agent does.
2. Name the folders of the projects that the log is for in `WORK_LOG_PROJECTS`, with their full paths. Without it the hooks do nothing.
3. Add the two entries under `hooks` to your own `~/.claude/settings.json`; keep what is there already. In a cloud session with
   several repositories only this file counts, not the ones in the repositories, so the environment's setup has to write it.
4. They are then called in every session that uses this file, but act only when the session works inside one of those folders.
   `WORK_LOG=off` switches them off for a session. Removing the two entries removes them.

A missing tool, a missing Python or an error in the tool stops nothing: only a brief that is refused and runs that wait are held.

## What is kept, and where

- This log is made for AI agents. Do not use it to follow people at work: privacy and labour law may require informing them, or their consent.
- The tool reads the record of the session it is called in: the session's own transcript and those of its workers. It uses no network.
- Of a brief it keeps the `Run:` line, of a report the `Result:` and `Version:` lines. Of `Run:`, at most 120 characters of the text.
  Of a run that another worker started or woke, not even that text: another worker's words do not reach the manager through the log.
- Its own copy is one file for each session in `WORK_LOG_DIR`, readable only by you, until you delete it. The file's name and the four
  characters are worked out from the session's id, which itself is not written.
- The files in `runs` stay on the board until you remove them; the board shows only the last two days.

## What the board shows

Who works now, on the list and in the office: the table is in `team/board-format.md`, "How the service reads it". A run is seen once the manager
has brought it to the board (at the latest at the end of the turn, when the hooks are on) and the board is read again. `FEATURE_WORK_LOG=off` shows what the agents' files say, as before.
`WORK_LOG_OPEN_MINUTES` sets after how long a run without an end no longer counts as work.

## Limits

- **The log is for information, never evidence for a check.** A line `passed` does not say that a review was made; the review's own report does.
- **The form of the transcripts is not a promise of Claude Code** and can change with any version. It was read in version 2.1.358. When the tool
  does not know the form it says so and writes no line at all; then `start` and `end` by hand still work. The reader is one class
  (`ClaudeCode`); another AI tool needs one of its own.
- A message sent to a worker at work starts a new run when the worker finishes first. If it has no `Run:` line, that run says "not said".
- A run that broke off without a word, for example when the computer was switched off, stays open: its end was not recorded.
- The time is from start to end, waiting for tests included. A worker who waits for something of its own and goes on is one run.
- `Result:` is what the worker says about its own work. The reviewer's word on the same card is what counts.
- A computer that disappears takes with it the lines that were not on the board yet.
- The names of the built-in helpers that are not logged stand in the tool (`HELPERS`): `Explore`, `Plan`, `claude-code-guide`, `statusline-setup`.
