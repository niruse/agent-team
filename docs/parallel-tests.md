# The tests on several machines

`.github/workflows/tests.yml` runs all the tests on GitHub's own machines, in 17 jobs side by side, so that a
release does not wait for one small machine. It tests and nothing more: it has no secret, may only read, and
deploys nothing.

## Start a run

1. Before anything is pushed: `tests/test_no_private_data.py` with `PRIVATE_DENY_LIST` set, on the exact commit. A
   branch is public the moment it is pushed.
2. A push needs the operator's yes or a row on the permit list, to a test branch too (`team/rules.md`). Push the commit to a branch named `test/<something>`. The run starts by itself. (By hand: Actions > Tests > Run
   workflow; that button exists once the file is on `main`.)
3. The run is good when its last job, **every test ran once**, is green.

A newer push to the same branch cancels the older run. Neither site is deployed from such a branch and no preview is
made of it: the services of `render.yaml` follow `main`, and previews are off unless the file asks for them (a test
fails when it does).

## How the tests are divided

- `light`: every test without a browser. `chromium-1-of-8` ... `webkit-8-of-8`: the browser tests of one engine.
- `tools/parts.py` deals them out. The variants of one test are spread over the parts, by hash, so the parts are
  even in number and close in time. The same commit is always divided in the same way; a new test may move others.
- Inside a job the tests run one at a time, on a machine that does nothing else.
- To run one part anywhere: `python -m pytest -p tools.parts --part webkit-3-of-8`.
- To change the number of parts, change the list in the workflow. Together at most 20: that is what a free account
  may run at once.

The last job makes its own list of all tests and compares. It fails when a test ran in no part or in two, when a part
was skipped or ran another commit, or when a test failed or was skipped. Three tests may be skipped, by exact name
(`LOCAL_ONLY` in `tools/parts.py`), because they need something private: the list of private words, and the other
project that the code is compared with. **They are run where the project is worked on, before every release.**

## How a run counts in a release

The check file gets one line, `- Tests: run <number> on <commit>`; the number is in the address of the run.
`tools/release_check.py` asks GitHub about it, without a key. It counts only when:

- GitHub says that the run was on exactly that commit, in this repository, by this workflow, started by a push or by hand;
- the commit is part of the release, and nothing changed after it except the check files and the review reports
  (documents and pictures count as a change, because tests read them);
- it is finished, every job passed, the last one among them, at the first attempt.

When GitHub does not answer, the release stops. Failed runs of the same commit are named in the gate's answer, and
the check file says why they failed. Without the line the gate only says that no run is named (`RUN_NEEDED`).
The run is the QA tester's evidence. It takes no role's place. The gate is still a guard against forgetting, not a
security barrier.

## Tests that depend on time

Nothing is tried again by itself: a test that passes at the second try is a finding. "Re-run failed jobs" is not
accepted either; start a new run. These may fail on a slow machine without a fault in the code:

| Tests | Why |
|---|---|
| `test_the_scene_stays_inside_its_budget`, `test_the_budget_holds_for_the_whole_team` | A frame must take less than 33 ms, and there is no graphics card |
| `test_the_page_over_time_in_chromium` | A task that is late 13 seconds after the start must not be late yet when the page is paused |
| `test_new_data_in_the_middle_of_a_walk_reroutes_the_figure`, `test_a_refresh_does_not_send_somebody_who_is_walking_back_to_the_aisle` | A picture of somebody in the middle of a walk |
| `test_y2_...`, `test_y4_...`, `test_m5_a_slow_second_tap_...`, `test_two_taps_...`, `test_two_clicks_...` | A second press 200 to 450 ms after the first |
| `test_journey_9_...`, `test_the_joystick_is_relative_...`, `test_the_looking_joystick_...`, `test_a_finger_held_...` | How far somebody walks or turns while a stick is held |
| `test_z3_...` | The first picture, about a second after opening |

Layout tests do not depend on time but on the **letters installed on the machine**. Each browser job prints which ones
the pages get; compare that first when such a test fails only there.

## What may appear in a run

Logs and uploaded files are public, and stay up to 90 days (the uploaded results 7). Allowed: names of tests, how each
ended, how long it took, versions, and the made-up data that the tests themselves contain. Never: a secret, the list of
private words, a real board, a name of a person or of another project, a picture of a page. That holds because the jobs
are given nothing private; do not add any. GitHub itself also shows the account that started the run. The private-data test prints what it finds, so step 1 above comes first. If
something private does get out: delete the run and the branch, and treat it as published.

## How long it takes

The first run, on commit `5f3e756` (2026-12-30, 1,860 tests), took **13 minutes** from the push to the last job:

| | All its tests, one after another | Side by side |
|---|---|---|
| Chromium, 601 tests | 75 minutes | 8 to 11 minutes in each of 8 parts |
| WebKit, 601 tests | 81 minutes | 9 to 11 minutes in each of 8 parts |
| The light tests, 658 | half a minute | the same |
| Setting up a machine | - | about 1 minute |
| The last job | - | under 1 minute |
| **Together** | **about 2 hours 40 minutes** | **13 minutes** |

The middle column is the sum of what the parts measured. On the shared machine the same tests take about as long, and
everybody else waits meanwhile. Nine parts for each engine is the most that fits in 20
jobs, so there is little more to gain.

All the tests ran, and none of those in the table of time above failed. Four tests failed, each in both engines and with the same numbers. The
most likely cause is the letters: DejaVu Sans there, which is wider, and Inter on the shared machine.
