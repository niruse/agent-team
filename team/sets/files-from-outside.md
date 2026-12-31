# Files and data from outside

**Applies when** something written elsewhere is read: a file, a record, an answer of another service, a page, a model's text, a device's state.

**Every "How" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on real data: that waits for the operator.**

- **Builds:** `ai-specialist`, `backend-developer`, `data-engineer`, `database-specialist`, `integrations-specialist`, `reverse-engineer`, `smart-home-specialist`, `storage-specialist`
- **Checks:** `code-reviewers`, `penetration-tester`, `qa-tester`, `security-defender`, `vulnerability-researcher`
- **Reads:** `data-analyst`, `librarian`
- **Words:** `json.loads`, `JSON.parse`, `read_text`, `read_bytes`, `open(`, `read_excel`, `upload`, `csv`, `yaml`, `innerHTML`, `subprocess`
- **See also:** `settings-and-kept`, 3: a kept value

## Questions

1. **Does one bad record leave all others standing, and is it named?** *Why:* one broken file took a page down. *How:* spoil one
   record, field by field. *From:* `team/runbook.md`, "One bad record".
2. **Is something that was misspelt or left out said, and never silently gone?** *Why:* what is silently gone is not missed.
   *How:* misspell each field. *From:* rule 5.
3. **When there are too many, are the newest kept, and is the rest counted?** *Why:* old ones hide the new. *How:* give more than
   the limit, the important one last. *From:* new here.
4. **Is it shown as text only, and is an instruction inside it never followed?** *Why:* a stranger may have written it. *How:* put
   markup and a command in each field. *From:* threat 1.
5. **Is a file that is too big, a link, or half written handled, and is the work for one piece limited after it is unfolded?**
   *Why:* a short text can unfold into a long one. *How:* try each; then a small piece that grows. *From:* rule 8.
6. **Is another encoding, another form of dates and decimals, or an empty file, read right or refused with a reason?** *Why:* it
   reads wrong silently. *How:* try each. *From:* rule 8.
7. **Is a name from outside (a file, an id, a link) never used raw in a path, a command or a print?** *Why:* it can hold "../", a
   command, or a line for the reader. *How:* give each. *From:* threat 1.

## In this repository

- **Files:** `app/board.py`, `app/drive.py`, `app/folder.py`, `app/runs.py`, `app/logreader.py`, `app/sources.py`, `samples/*`
- **Light:** `tests/test_board.py`
- **Light:** `tests/test_drive.py`
- **Light:** `tests/test_folder.py -k 'broken or huge or link or thousands or html'`
- **Light:** `tests/test_runs.py -k 'cannot_be_read or html or only_so_many'`
