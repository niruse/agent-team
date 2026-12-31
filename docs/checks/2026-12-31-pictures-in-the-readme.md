# Release: pictures in the README, and corrected documents

- Kind: fix
- Reason: documents and pictures only; the README had no pictures of the screens, and three documents were not exact
- Tests: run 52871922858 on 80abe2c

| Role | Commit | Verdict | Date |
|---|---|---|---|
| documentation-writer | 80abe2c | pass with lows | 2026-12-31 |
| security-defender | 80abe2c | pass with lows | 2026-12-31 |
| qa-tester | 80abe2c | pass with lows | 2026-12-31 |

**What changed.** Documents, pictures and one more check in each of two tests (`tests/test_language.py`, `tests/test_permissions.py`); nothing in `app/`, no package, no workflow.

1. The README opens with pictures of the screens, on a computer and on a phone. The operator saw that they were missing (2026-12-31, 01:52).
2. The eight pictures of the list page are taken again in today's look.
3. A lesson and a skill, `readme-with-pictures`, so that the README of every project opens like that.
4. The operator's decision on Android (2026-12-31, 01:22) stands in `team/decisions.md` and the runbook, not only in the last check file.
5. The office spec says when a date shows its year; the README names the last installer of its Python; `docs/parallel-tests.md` says why each of the two slow parts really ended.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21). None of them is touched here.
