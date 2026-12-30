# Who checked each release

One small file per release, added in the release itself: `docs/checks/<date>-<name>.md`. Before a push to
`main`, `tools/release_check.py` reads it and stops when a role that has to check the release is missing.
Which roles those are is in `team/runbook.md`, step 7.

```
# Release: names in two languages

- Kind: fix
- Reason: names stayed in Hebrew on the English page

| Role | Commit | Verdict | Date |
|---|---|---|---|
| qa-tester | 1a2b3c4 | pass | 2026-12-30 |
| translator | 1a2b3c4 | pass with lows | 2026-12-30 |
| mobile-tester | - | not checked, accepted by the operator | 2026-12-30 |
```

- **Kind:** `version`, which is also what a file without this line is, or `fix`, with its reason. A fix that adds a
  feature flag, a route or a dependency is treated as a version.
- **Tests** (a line `- Tests: run 12345678901 on 1a2b3c4` under Kind and Reason): the full run on GitHub that passed. It is needed: the gate asks GitHub
  whether it really ran this code, and stops without it ([how](../parallel-tests.md)).
- **Commit:** the one the role really checked. When something that role answers for changed after it, the role
  checks again.
- **Verdict:** `pass`, `pass with lows` or `pass with findings`, word for word, or `not checked, accepted by the operator`.
  Anything else stops the release; what there is to add goes under the table. The operator says that, nobody else. When a
  permission covers it (`ASK_CHECKS` or `ASK_NOT_CHECKED`, `team/permissions.md`), these words are written only after its use is recorded on the
  board, and this public file gives only its number: `not checked, accepted by the operator (P-014)`.
