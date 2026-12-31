# Files and data from outside

**Applies when** something written elsewhere is read: a file, a record, an answer of another service, a page, a model's text, a device's state.

- **Builds:** `ai-specialist`, `backend-developer`, `data-engineer`, `database-specialist`, `integrations-specialist`, `reverse-engineer`, `smart-home-specialist`, `storage-specialist`
- **Checks:** `code-reviewers`, `penetration-tester`, `qa-tester`, `security-defender`, `vulnerability-researcher`
- **Reads:** `data-analyst`, `librarian`
- **Words:** `json.loads`, `JSON.parse`, `read_text`, `read_bytes`, `open(`, `read_excel`, `upload`, `csv`, `yaml`, `innerHTML`, `subprocess`
- **See also:** `settings-and-kept`, 3: a value that the program kept itself

## Questions

1. **Does one bad record leave all others standing, and is it named?** *Why:* one broken file once took the whole page down.
   *How:* spoil one record in every field, with every type. *From:* `team/runbook.md`.
2. **Is something that was misspelt or left out said, and never silently gone?** *Why:* "nothing waits" beside an unread question
   is a lie. *How:* misspell each field and read the page. *From:* `team/runbook.md`.
3. **Of too many, are the newest kept, and is the rest counted?** *Why:* an old heap must not hide what goes on now. *How:* give
   more than the limit, the important one last. *From:* rule 8.
4. **Is it shown as text only, and is an instruction inside it never followed?** *Why:* a stranger may have written it. *How:* put
   markup and a command in every field. *From:* threat 1.
5. **Is a file bigger than expected, a link, or half written handled?** *Why:* the reader may come at any moment. *How:* try each
   of the three while reading. *From:* rule 8.
6. **Is a file in another encoding, with other forms of dates and decimal signs, or empty, read right or refused with a reason?**
   *Why:* a file from another country or program looks the same and reads wrong. *How:* try one of each. *From:* rule 8.
7. **Is what somebody gave us kept no longer than needed, with its content out of the logs?** *Why:* it is theirs, and a log is
   read by others. *How:* look for it after the work is done: on the disk, in the log, in a copy. *From:* checklist P1, P4.

## In this repository

- **Files:** `app/board.py`, `app/drive.py`, `app/folder.py`, `app/runs.py`, `app/logreader.py`, `app/sources.py`, `samples/*`
- **Light:** `tests/test_board.py`
- **Light:** `tests/test_drive.py`
- **Light:** `tests/test_folder.py -k 'broken or huge or link or thousands or html'`
- **Light:** `tests/test_runs.py -k 'cannot_be_read or html or only_so_many'`
