# Releases

**Applies when** a version goes out, or the way it is built, checked, deployed, watched or brought back changes.

- **Builds:** `cloud-specialist`, `devops`, `infrastructure-specialist`, `manager`, `parallel-coordinator`, `release-manager`, `sysadmin`
- **Checks:** `code-reviewers`, `documentation-writer`, `incident-responder`, `mobile-tester`, `monitoring-specialist`, `qa-tester`, `security-defender`, `vulnerability-researcher`
- **Reads:** `finance-officer`, `marketing`, `product-manager`, `support`, `video-maker`
- **Words:** none

## Questions

1. **Did every required role check exactly this commit?** *Why:* an approval of an older one says nothing about what came after.
   *How:* compare the commit in each verdict. *From:* `team/runbook.md`; rule 4.
2. **Is everything that was not checked written down and settled?** *Why:* it was a footnote once, and the release went out.
   *How:* read every report for "not checked" and "not run". *From:* rule 16.
3. **Is there one action that brings the last version back, and was it tried?** *Why:* a way back that was never walked may be
   closed. *How:* do it in a test environment. *From:* rule 6.
4. **Was it looked at on data shaped like real data, not only on the sample?** *Why:* the sample has no gaps. *How:* one language,
   missing fields, long texts, more people. *From:* rule 19.
5. **After the release: was the picture of a first visit looked at, several times?** *Why:* a fault that shows once in seven first
   loads is a fault. *How:* a new browser each time, in the iPhone's engine too. *From:* `team/runbook.md`.
6. **Is every new package or copied file checked and pinned?** *Why:* other people's code runs with our rights. *How:* find its
   line in the lock file, and its date. *From:* rule 9; threat 15.

## In this repository

- **Files:** `tools/release_check.py`, `tools/parts.py`, `tools/chosen_tests.py`, `tools/lock.py`, `tools/package_wait.py`, `tools/hooks/*`, `.github/workflows/*`, `render.yaml`, `requirements*`, `docs/checks/*`
- **Light:** `tests/test_release_check.py -k 'in_order or the_table_is or role_of_the_gate or a_run_of'`
- **Light:** `tests/test_deploy.py`
- **Light:** `tests/test_package_wait.py -k lock`
- **Here too:** nothing is pushed to a branch whose run is still needed, because a newer push ends the older run (`docs/parallel-tests.md`)
