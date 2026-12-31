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

## A light run

`.github/workflows/tests-light.yml` runs only the tests that need no browser: one machine, about a minute. It starts for a branch named
`test/light-<something>`, or `test/android<something>` (those have a run of their own in the emulator), and `tests.yml` does not start there.

- **For:** a branch that changes no page, such as documents, roles or the tools, while it is being worked on.
- **It never counts in a release.** The gate accepts a run of `tests.yml` only. Before a release the same commit, or the one it was merged
  into, is pushed to another `test/<something>` branch.
- Step 1 of "Start a run" comes first here too: the branch is just as public.

## A run of chosen files

`.github/workflows/tests-part.yml` runs up to six files of browser tests, in both engines, on four machines. For the files that were just
changed, **before** the full run: most full runs that failed did so in those. It takes as long as these files need, not as long as all.

1. Name them in the last line of the last commit; an empty commit will do, and it stays on this branch only:
   `git commit --allow-empty -m "Try the sheets" -m "Run-tests: tests/test_sheets_browser.py tests/test_clear_view_browser.py"`
2. Step 1 of "Start a run" (the private words), then push it to a branch named `test/part-<something>`.

A name that is not a file `tests/test_..._browser.py` of this repository stops the run (`tools/chosen_tests.py`). Files that both hold few
tests may leave a machine without any; that is an error and not a pass. **It never counts in a release,** like the light run.

## The folder on Windows and Mac

`.github/workflows/folder-systems.yml` runs `tests/test_folder.py` and `tests/test_folder_systems.py` on a real Windows (`windows-2025`) and a
real Mac (`macos-15`, Apple's own processor): the board in a local folder, and the service started as the README says, on a folder with sample files, a Hebrew
name, Windows line ends and, on Windows, a file that another program keeps to itself. Everything else is tested on Linux only. It starts for a branch named
`test/folder<something>`, where `tests.yml` does not, or by hand once it is on `main`. Both are standard machines, free for a public repository; the
labels that end in `-large` or `-xlarge` cost money. The packages are the locked ones, by their hashes; on Windows `pytest` would also like `colorama`, which is not in the lock and is left
out. Python is 3.13.17 there, because GitHub has 3.13.18 for Linux only. What it does not show: a user without an administrator's rights, a folder on a network or in OneDrive, a
virus scanner, PowerShell itself. Run 52833219430 (2026-12-30) was green on both. On Windows about half of the tests are skipped: they are the same ones once
more, in a way of opening files that only Linux and the Mac have. **It never counts in a release,** like the light run.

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

## What an engine cannot do

A test that one engine cannot do is not made for it at all, by `@pytest.mark.engines("chromium", why="...")`. It is
neither passed nor skipped there: the end of every run says **"not checked in webkit: ..."** with the reason, and the
review report says it too (rule 16). Today that is scrolling with a real finger, which only a real iPhone shows.

## How a run counts in a release

The check file gets one line, `- Tests: run <number> on <commit>`; the number is in the address of the run.
`tools/release_check.py` asks GitHub about it, without a key. It counts only when:

- GitHub says that the run was on exactly that commit, in this repository, by this workflow, started by a push or by hand;
- the commit is part of the release, and nothing changed after it except the check files and the review reports
  (documents and pictures count as a change, because tests read them);
- it is finished, every job passed, the last one among them, at the first attempt.

When GitHub does not answer, the release stops. Failed runs of the same commit are named in the gate's answer, and
the check file says why they failed. **Without the line, or without such a run, the release stops** (`RUN_NEEDED`; only the operator
changes it), and the gate says what to do. A release that changes documentation only needs no run.
The run is the QA tester's evidence. It takes no role's place. The gate is still a guard against forgetting, not a
security barrier.

## If GitHub's machines are no longer free

They are free for a public repository. **Nothing is switched to a paid machine or a paid plan without the operator's yes.** If a run would
cost money, the full run is made on a machine of our own. That is not built yet; this is what it takes.

- **What runs:** the same 17 parts, by `tools/parts.py`, both engines, on a fresh clone of exactly the commit, with the locked packages. The
  same check at the end (`tools/parts.py --expected ... --results ...`).
- **How long.** On GitHub the parts of the last version took 2.9 hours together (run 52770205053, 2186 tests), and those of the version with
  the new look 6.8 hours (run 52794657461, 4250 tests). An estimate from that, not measured:

  | Our machine, with nothing else on it | 2186 tests | 4250 tests |
  |---|---|---|
  | 2 cores, one part after another | 3 to 5 hours | 7 to 12 hours |
  | 8 cores, three or four parts at once | 1 to 2 hours | 2 to 4 hours |

  There is no graphics card, so each browser draws with the processor. Too many parts at once make the tests that depend on time fail:
  the right number has to be tried. Beside other work it takes several times as long.
- **What the gate would have to accept instead of GitHub's word:** the result files of all parts and the list of all tests, for this commit. It
  makes that list again itself, and stops when a test is missing, ran twice, was skipped without being allowed to, or failed. The run is started
  by the QA tester, on another machine than the one where the version was written. The result files are kept with the check file.
- **What is weaker:** GitHub's answer cannot be edited by us, a file of our own can. So this is a new form of the check: the security defender reviews
  it, and the operator says yes to it before it counts.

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
the pages get; compare that first when such a test fails only there. Some layout tests also run in DejaVu Sans, which is
wider; where it is not installed they fail and say so.

## What may appear in a run

Logs and uploaded files are public, and stay up to 90 days (the uploaded results 7). Allowed: names of tests, how each
ended, how long it took, versions, and the made-up data that the tests themselves contain. Never: a secret, the list of
private words, a real board, a name of a person or of another project, a picture of a page. That holds because the jobs
are given nothing private; do not add any. GitHub itself also shows the account that started the run. The private-data test prints what it finds, so step 1 above comes first. If
something private does get out: delete the run and the branch, and treat it as published.

## How long it takes

About 35 minutes when all goes well, with the jobs side by side; it can be almost an hour, when a machine is slow to
download its browser. One after another on a shared machine the browser tests alone took
about two and a half hours, when there were fewer of them.

The slowest part decides. Since the new look, with twice as many tests, each browser part takes about 24 to 33 minutes, set-up not counted, the light
tests about a minute, and the last job less than half a minute. Before it a part took 9 to 13.

**A part is stopped after 120 minutes.** Installing a browser takes less than a minute, but the system packages that come with it are fetched from Ubuntu's own mirror, and
three times that was very slow: 20 minutes in run 52812792636, 16 in run 52847474194 (23 MB at 25 kB a second), 42 in run 52884063067. With the 45 minutes that were allowed then, the first
was stopped before its tests were finished, so that part proved nothing. The second was cancelled after 37 minutes, by a later push to the same branch: do not push
to a test branch while its run is still needed. A stopped part is never counted as passed.

The last job prints the numbers of its own run: how many tests, how long each part took, and the slowest tests. Look there
for today's numbers, not here.
