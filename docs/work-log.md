# The work log

One line for every run of every worker: who, on which card, from when to when, how it ended, how many tokens. The AI tool
writes its own record of every run, with the times. `tools/worklog.py` reads that record, so nobody has to remember anything
and nobody types a time. What a line holds is in `team/board-format.md`, "Runs".

## Two short habits

- Every brief, also to somebody who is woken again, begins with `Run: T-007 developer: tests for the export button`.
  Without a card: `Run: none developer: the reason`. `Run: none, the reason` works too, but then the log does not say who.
- Every report begins with `Result: done` (or `passed`, `sent back`). Its second line is `Version: 1a2b3c4`, or `Version: none`.

Without them the run is still logged, as "not said".

## The commands

| Command | What it does |
|---|---|
| `python3 tools/worklog.py scan` | Reads this session's runs and prints what is new. Running it twice changes nothing. |
| `python3 tools/worklog.py pending` | Does the same, then prints each file that the board does not have yet, with its exact content. |
| `python3 tools/worklog.py delivered FILE SUM` | You wrote that content on the board. `pending` prints this line ready to copy. |
| `python3 tools/worklog.py other-mark` | The board already has a file of that name from another session: this one takes other names. Only before anything was delivered. |
| `python3 tools/worklog.py start T-007 developer "Tests for the export button"` | For an AI tool that the log cannot read. The time is the computer's; it cannot be typed. |
| `python3 tools/worklog.py end R-20300304-7f3a-12 done --version 1a2b3c4` | Ends that run. |

**A board on Google Drive:** the tool has no access to Drive and asks for none. The manager writes what `pending` printed through its
own connection to Drive, as the description of the file.

**A board in a folder on this computer:** set `BOARD_SOURCE=folder` and `BOARD_PATH`, and the tool writes `runs/<name>.json` itself. It
writes a new file and swaps it for the old one, so that nobody reads half a file.

## The two hooks

They are a reminder that cannot be forgotten. Everything works without them, when the manager runs `scan` and `pending` before each report.

| Hook | What it does |
|---|---|
| Before a worker is started, or woken by a message | Refuses a brief without its `Run:` line, and says what the line looks like. A message to a worker who is at work passes, and so does the start of a built-in helper that only searches. |
| At the end of the manager's turn | Holds the turn while runs are not on the board, and prints what to write. Once in a turn: when the storage is down, the next try ends the turn. |

**They change your environment, so you put them in place yourself.** The text is `tools/hooks/claude-code.json`. No command of this
repository installs it, `tools/release_check.py --install-hook` neither.

1. Set `AGENT_TEAM_DIR` to the folder of a clone that stays on `main`. The hooks run that folder's `tools/worklog.py`, whatever is
   checked out there, so never check out a stranger's branch in it.
2. Add the two entries under `hooks` to your own `~/.claude/settings.json`; keep what is there already. In a cloud session with
   several repositories only this file counts, not the ones in the repositories, so the environment's setup has to write it.
3. They then work in **every** session that uses this file, also for other projects. `WORK_LOG=off` switches them off for a session.
   Removing the two entries removes them.

A missing tool, a missing Python or an error in the tool stops nothing: only a brief without its line and runs that wait are held.

## What is kept, and where

- The tool reads the record of the session it is called in: the session's own transcript and those of its workers. It uses no network.
- Of a brief it keeps the `Run:` line, of a report the `Result:` and `Version:` lines. Of `Run:`, at most 120 characters of the text.
  **What the manager writes in that line goes to the board,** so nothing private that is not needed.
- Its own copy is one file for each session in `WORK_LOG_DIR`, readable only by you, until you delete it. The file's name and the four
  characters are worked out from the session's id, which itself is not written.

## Limits

- **The form of the transcripts is not a promise of Claude Code** and can change with any version. It was read in version 2.1.358. When the tool
  does not know the form it says so and writes no line at all; then `start` and `end` by hand still work. The reader is one class
  (`ClaudeCode`); another AI tool needs one of its own.
- A message sent to a worker at work starts a new run when the worker finishes first. If it has no `Run:` line, that run says "not said".
- A run that broke off without a word, for example when the computer was switched off, stays open: its end was not recorded.
- The time is from start to end, waiting for tests included. A worker who waits for something of its own and goes on is one run.
- `Result:` is what the worker says about its own work. The reviewer's word on the same card is what counts.
- A computer that disappears takes with it the lines that were not on the board yet.
- The names of the built-in helpers that are not logged stand in the tool (`HELPERS`): `Explore`, `Plan`, `claude-code-guide`, `statusline-setup`.
