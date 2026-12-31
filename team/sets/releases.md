# Releases

**Applies when** a version goes out, or the way it is built, checked, deployed, watched or brought back changes.

- **Builds:** `cloud-specialist`, `devops`, `infrastructure-specialist`, `manager`, `parallel-coordinator`, `release-manager`, `sysadmin`
- **Checks:** `code-reviewers`, `documentation-writer`, `game-tester`, `incident-responder`, `mobile-tester`, `monitoring-specialist`, `performance-tester`, `qa-tester`, `security-defender`, `usability-tester`
- **Reads:** `finance-officer`, `marketing`, `product-manager`, `support`, `video-maker`
- **Words:** none
- **See also:** `packages-and-outside-code`: what a release takes in from others

## Questions

1. **Did every required role check exactly this commit?** *Why:* an approval of an older one says nothing about what came after.
   *How:* compare the commit in each verdict. *From:* `team/runbook.md`, "Who checks before it ships".
2. **Is everything that was not checked written down and settled?** *Why:* it was a footnote once, and the release went out.
   *How:* read every report for "not checked" and "not run". *From:* rule 16.
3. **Is there one action that brings the last version back, and was it tried?** *Why:* a way back that was never walked may be
   closed. *How:* do it in a test environment. *From:* rule 6.
4. **Was it looked at on data shaped like real data, not only on the sample?** *Why:* the sample has no gaps. *How:* one language,
   missing fields, long texts, more people. *From:* rule 19.
5. **After the release: was the first visit looked at several times, and is it no heavier or slower than before?** *Why:* a fault
   that shows once in seven first loads is a fault. *How:* a new browser each time, in the iPhone's engine too; count requests,
   bytes and the time to the first picture on a slow network. *From:* `team/runbook.md`, "After each release".
6. **Is what was measured the candidate?** *Why:* a port can belong to somebody else's server. *How:* the file the server gives is
   the one in your clone. *From:* new here.

## In this repository

- **Files:** `tools/release_check.py`, `tools/parts.py`, `tools/chosen_tests.py`, `tools/hooks/*`, `.github/workflows/*`, `render.yaml`, `docs/checks/*`
- **Light:** `tests/test_release_check.py -k 'in_order or the_table_is or role_of_the_gate or a_run_of'`
- **Light:** `tests/test_deploy.py`
- **Here too:** nothing is pushed to a branch whose run is still needed, because a newer push ends the older run (`docs/parallel-tests.md`)
