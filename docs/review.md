# Review T-004: board viewer against the mandatory rules

Reviewer: tester (did not write the code). Reviewed: commit `d0770dc` on `main`, 2026-12-29.

**Verdict: does NOT pass.** Six rules are answered "no", and three defects can break the page for
the owner or mislead him about a task's state (D1, D2, D3).

Everything below was run, not read off the code, unless it is listed under "Not checked".

## The thirteen rules

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 1 | Every feature has an on/off switch | yes | Real servers started with `FEATURE_AGENTS=off`, `FEATURE_TASKS=off`, `FEATURE_AUTO_REFRESH=off` and both sections off; in Chromium that part was gone, the rest worked, `/healthz` and static files answered 200. A bad flag value (`banana`) fell back to on and was logged. |
| 2 | No code without automated tests that pass | **no** | `pytest -q` passed (170) at 07:03 and failed five minutes later: 3 failed, 167 passed, with no code change (D1). `board.js` (424 lines) and `board.css` have no behavioural test: a syntax error in the script, or an empty stylesheet, leaves the suite green (D6). |
| 3 | A change does not break what already works | yes | First commit; there was nothing earlier to break. |
| 4 | Reviewed by someone who did not write it | yes | This review. |
| 5 | No error is swallowed silently | **no** | Server side is good (every failure path I forced was logged with enough detail, tracebacks stay in the log). The page script is not: `board.js:390` turns any exception, including a malformed answer, into "no connection to the server" and records nothing (D9). |
| 6 | Roll back in one action, documented | yes | README "Roll back": host rollback, a flag, `BOARD_SOURCE=demo`, `git revert`. The host's rollback button itself was not exercised. |
| 7 | No secrets in code | yes | Scan of every tracked file and of `git log --all -p`: no keys, tokens or ids. `render.yaml` uses `sync: false` for all four secrets. The token never reached the server log in a real sign-in. |
| 8 | All outside input is validated | **no** | One description holding a lone surrogate escape answers 500 on the page and on the API (D2). A harmless fault in one field hides a task's lateness (D3). Everything else I threw at it was handled. |
| 9 | Packages: security check and pinned version | **no** | The 7 direct packages are pinned and clean. The 21 packages they pull in are not pinned and there are no hashes, so a later build can install versions nobody checked (D5). |
| 10 | Documentation updated in the same change | **no** | README claims that are not true: lockout length, "plain-text error for anything else", what the privacy test scans. `docs/packages.md` has two more (D8). |
| 11 | Runs in the cloud, no local computer | yes | Nothing in the code or the blueprint needs a local machine. Not deployed, so this is from reading and from running the documented start command. |
| 12 | Translations / one strings module | yes | One language. All text is in `app/strings.py`; the suite caught a Hebrew string I put in the script. |
| 13 | Public repository: nothing private | **no** | No ids, addresses, phone numbers, personal names or other host names in any tracked file or in history; one commit, neutral noreply author and committer; `docs/brief.md` ignored and in no commit. But `app/security.py` carries helper code that was not written for this repository (D4), and the automatic scan misses most of what the rule lists (D7). |

Extra requirements:

- Replaceable source: yes. A third source plugged in through `sources.register` with no other change. With `BOARD_SOURCE=demo` neither `app.drive` nor any `google.*` module was loaded (checked in `sys.modules`).
- Nothing Render-specific in `app/`: yes.
- Two services in `render.yaml`: yes. I could not make the demo show real data: with `BOARD_SOURCE=demo` and a key, a folder id and a token all set, the key and folder were dropped; odd spellings, a look-alike letter, `demo;drive` and an unknown name all ended in demo data. The only way is to change `BOARD_SOURCE` itself, and no test guards that line (D6).

## Defects

### High

**D1. Three tests fail depending on the time of day.**
Reproduce: `.venv/bin/python -m pytest -q` at any time after about 07:07 on 2026-12-29 (Israel time).
Expected: 170 passed. Got: `3 failed, 167 passed` (`test_app.py::test_page_in_demo_mode_says_so`,
`test_page.py::test_demo_banner_and_summary`, `test_page.py::test_sorting_agents_and_tasks`).
Cause: `tests/conftest.py:15,52` fix the store's clock at 07:00, while `DemoSource` (`app/sources.py:49`)
builds its deadlines from the real clock; once the real time passes the fixed one, the demo task is
no longer overdue. The suite can never pass again as written.

**D2. One bad character in one description takes the whole board down.**
Reproduce: a record whose description is `{"role":"r","dept":"d","state":"working","doing":"\ud83d"}`
(half of an emoji written as a JSON escape, which is what a cut-off text looks like).
Expected: that card marked invalid, the rest shown. Got: `GET /` and `GET /api/board` answer 500
(`UnicodeEncodeError: surrogates not allowed`) for as long as the record stays that way; no stale
fallback applies. Files: `app/board.py:30` (`CONTROL_RE` does not cover U+D800..U+DFFF), failing at
`app/main.py:124` and `:129`.

**D3. A late task with one faulty field is shown as not late.**
Reproduce: a task 90 minutes past its deadline whose `doing` is 201 characters long, or whose
`updated` is not a date. Expected: still marked late; the fault noted. Got: the API says
`overdue: true, late_min: 90, invalid: true`; the page shows the card as "unreadable" with no status,
no deadline and no late line, moves it to the bottom, and leaves it out of the late count in the
summary and the tab title and out of the open count. A text that was merely shortened (`text_cut`)
is treated like a file that cannot be read at all. Files: `app/board.py:73,190`, `app/view.py:127,134,180`,
`app/static/board.js:203,321`.

### Medium

**D4. Code not written for this repository.** About 32 lines of helper code in `app/security.py`
were taken from elsewhere instead of being written here. They hold no private data, but the rule
as given forbids copied material. Decide: rewrite, or accept on record.

**D5. Indirect dependencies are not pinned.** `pip freeze` in the project virtualenv lists 21
packages that no file pins (starlette, pydantic, pydantic_core, cryptography, cffi, urllib3, h11,
anyio, certifi, opentelemetry-api and others). Expected: a full lock, ideally with hashes.
Files: `requirements.txt`, `requirements-dev.txt`.

**D6. The tests miss whole areas.** On scratch copies I broke 41 things; the suite noticed 29.
Not noticed: the script made a syntax error; overdue never shown after a refresh; polling with auto
refresh off; a 401 ignored; the stylesheet emptied; the demo service in `render.yaml` switched to
`drive`; `--no-access-log` removed (the token would be logged); a version unpinned in
`requirements.txt`; the token comparison made non constant-time (`test_token_comparison_is_constant_time_and_strict`
passes with `==`); a wrong default in the README.

**D7. The rule 13 scan is weaker than the rule.** `tests/test_no_private_data.py:17` only sees an id
that follows the word `id`, `folders/` or `/d/`: a bare id in a table cell passed. It has no check
for personal names or other host names (a made-up name and an `onrender.com` host passed), skips
images, and for history checks only authors and the brief's path, not content.

**D8. Documentation claims that are not true.**
- `README.md:82`: "ten wrong tries lock that client out for up to 15 minutes". Measured: 90 seconds, then one try every 90 seconds (`app/security.py:37`).
- `README.md:30`: "Anything else answers with a short plain-text error". `GET /api/board/` and `GET /static` answer 307, and without `ALLOWED_HOSTS` the `Location` is built from the request's `Host` header (`Host: evil.example` gave `Location: http://evil.example/api/board`). Fix with `redirect_slashes=False` (`app/main.py:43`).
- `README.md:218`: the privacy test "scans every file git would publish" (see D7).
- `docs/packages.md:20`: "Nothing else is installed" (21 more are). `docs/packages.md:17`: the google-auth source link is not the one PyPI gives.

**D9. Lateness stands still when the page is not polling.** With refresh paused (and likewise with
`FEATURE_AUTO_REFRESH=off` or the server unreachable) a deadline passed while the page was open:
80 seconds later the card still was not late and the title still said one late task, while the
"updated a minute ago" line kept moving. On resume it turned late at once. `overdue` is only ever
taken from the server (`app/static/board.js:203`). In the same script, `board.js:390` hides every
exception behind the "no connection" banner with nothing written to the console.

### Low

- **D10.** After a correct token the redirect target is the raw path: `/%2F%2Fevil.example?token=<right token>` answers `Location: ///evil.example`. Needs the right token, so only a crafted link sent to the owner would use it. `app/main.py:63`.
- **D11.** The lockout is per client address, and without a working `CLIENT_IP_HEADER` every visitor shares the proxy's address: 11 wrong tokens from anyone then block the owner's sign-in (a cookie that already exists keeps working), and all visitors share one rate limit. With the header set, an attacker's wrong tries did not block another address. Whether the host really sends the header named in `render.yaml` could not be checked here.
- **D12.** When the limiter is full (20,000 keys) the oldest key is dropped and comes back with a full allowance, so a throttled client is forgiven once enough other addresses appear. Memory itself stays bounded (200,000 keys kept 20,000, about 7 MB). `app/security.py:96`.
- **D13.** Every request over the limit writes a warning line; a flood fills the log. `app/main.py:90`.
- **D14.** `U+061C`, `U+2028`, `U+2029` and `U+FEFF` are not removed by `CONTROL_RE` (`app/board.py:30`); the other direction marks are.
- **D15.** A task with no `deadline` is accepted without a problem entry and can never be late (`app/board.py:162`).
- **D16.** Page details: "late by 0 minutes" in the first minute; after a 401 the pause button is still shown though polling has stopped; during 429 back-off the page gives no sign; at 200% text the late mark is squeezed; `HEAD /` answers 405.
- **D17.** The demo's task names follow the real board's first tasks closely. Nothing private, but the README says the sample data is made up.

## What worked (seen in Chromium 159, phone 390x844 and desktop 1280x800, light and dark)

Right-to-left layout; no horizontal scroll at 320px, with 200% text, or with long hostile strings;
hostile HTML and script in every text field shown as text through both the server render and the
script refresh; no console errors and no CSP violations in normal use; stale banner with the
snapshot time and recovery; server stopped while the page was open (banner, data kept, recovery);
401 after the token was changed (banner, polling stops); 429 (gaps of 5, 10, 20 seconds); empty
board; live region announces a status change, a newly late task, stale and recovery; focus ring
visible on all three focusable elements, skip link first; reduced motion removes the transition.
Token gate: cookie is `__Host-`, HttpOnly, Secure, SameSite=Lax, 30 days, invisible to script, and
the address is clean after sign-in. Oversized headers, 3,000 headers, two `Host` headers, invalid
bytes in the path, path traversal under `/static` and a spoofed address header (when none is
configured) were all refused or ignored.

Packages: `pip-audit` (throwaway virtualenv) on the pinned files and on the installed set: no known
vulnerabilities. All seven direct packages exist on PyPI under these exact names, are not yanked,
and every runtime package installs from a wheel, so no install script runs.

## Not checked

- Anything against real Google Drive: there is no service account key here. Paging, shared drives,
  what Drive returns for a replaced or trashed folder, and real error answers are covered only by fakes.
- A real deployment: the blueprint, the free plan's sleep, the host's rollback button, and whether
  the host passes the client address header the blueprint names.
- Screen readers (only the live region's text and attributes were read), real phones, Safari and Firefox.
- Colour contrast was not measured again; the spec's numbers were taken as given.
- The source code of the packages and of the 21 indirect ones was not read; dev-only packages were not checked for install scripts.
- Timing of the token comparison was not measured; the code uses `hmac.compare_digest`.

---

# Second review (T-007): commit `f7c815d` on top of `d0770dc`

Reviewer: tester. 2026-12-29. The first review above is kept as history.

**Verdict: does NOT pass, on one rule.** Rule 13 is still answered "no": the first commit, which is
part of this repository's history, still holds the copied helper code (S1). Everything
that made the first review fail on behaviour is fixed, and I confirmed each fix with my own
reproductions. S1 is closed by one action that is the manager's to take (publish a single squashed
commit instead of the two); after that, and with nothing else changed, my answer would be "pass"
with the medium and low items below left open.

## The thirteen rules

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 1 | Every feature has an on/off switch | yes | Unchanged flags; the browser test and my run with auto refresh off made 0 polls. The new parts (done cap, fault lines) are display rules of the tasks section, not separate features. |
| 2 | No code without automated tests that pass | yes | 263 passed, 2 skipped plain; 265 with the two switches and a deny list. My own clock patch (whole process, not the repo's `BOARD_TEST_NOW`) at eight moments, including 23:59:40, 00:00:20, both daylight-saving nights and 2031: all green. Script and stylesheet now fail real assertions when broken (S5 lists what is still unguarded). |
| 3 | A change does not break what already works | yes | All first-review checks that passed still pass; one regression found (S2). |
| 4 | Reviewed by someone who did not write it | yes | This review. |
| 5 | No error is swallowed silently | yes | A malformed answer now shows the "fault in the page" banner and writes `board: ...` with the stack to the console; a parser failure on one record is logged with a traceback and contained. |
| 6 | Roll back in one action, documented | yes | README unchanged in this respect. |
| 7 | No secrets in code | yes | Own scan of files and of every added line in history: nothing. |
| 8 | All outside input is validated | yes | My first-review hostile set, the lone surrogate included: page and API answer 200, nothing is interpreted as HTML, all direction and control characters I listed are stripped. |
| 9 | Packages: security check and pinned version | yes | 26 runtime and 33 dev packages pinned with hashes. An empty virtualenv installed from `requirements.lock` with `--require-hashes`, the installed set equals the lock, the app ran from it, a tampered hash was refused by pip, and `pip-audit --require-hashes` on both locks found nothing. See S8. |
| 10 | Documentation updated in the same change | yes | The claims I had marked false are corrected and measured again (15-minute lockout for a short token, none for 32+ characters, no redirects, HEAD answered, what the scan covers). I re-checked the changed parts of the README, not every unchanged line. |
| 11 | Runs in the cloud | yes | As before; not deployed. |
| 12 | One strings module | yes | New strings are in `app/strings.py`; the suite catches a missing one. |
| 13 | Public repository: nothing private | **no** | Files: clean (own scan for ids, addresses, phone numbers, names, hosts; images hold only image data). History: no private data, neutral author on both commits, the brief in no commit. But commit `d0770dc` still contains the copied code (S1). |

## First-review defects, re-tested with my own reproductions

| Defect | Now |
|---|---|
| D1 time-dependent tests | Fixed. One clock (`app/clock.py`, the only `datetime.now` in `app/`). |
| D2 lone surrogate takes the board down | Fixed. Shown as a replacement mark, field named as faulty. |
| D3 late task with a faulty field shown as not late | Fixed. With a 201-character `doing` and with a bad `updated`: still late, first, counted in the summary and the title, with a line naming the field. Unreadable records (`invalid`) are separate and last. |
| D4 copied code | Fixed in the files: no shared block; the remaining identical lines are single API constants and idioms. Not fixed in history (S1). |
| D5 indirect packages unpinned | Fixed. |
| D6 tests miss whole areas | Mostly fixed: of 59 new breakages 52 were noticed (S5). An emptied stylesheet fails six tests on assertions (computed colours, radius, the C1/C2 checks), not on a runner error. |
| D7 weak privacy scan | Fixed for bare ids, other hosts, addresses, phone numbers, deny-listed words, image metadata, history. |
| D8 false documentation claims | Fixed. |
| D9 lateness stands still; script errors hidden | Fixed. Paused, a deadline passed: the card turned late within the same minute with 0 polls, title and summary followed, the live region announced it. |
| D10 redirect built from the path | Fixed (`/` or `/api/board` only). |
| D11 lockout | Fixed for a token of 32+ characters (never locked). A shorter token: locked 900 s for that address only. One shared rate limit without the address header remains, as declared, with a warning at start. |
| D12 full limiter forgives | Fixed: a throttled client stayed throttled after 1,000 other clients; 200,000 keys kept 20,000. |
| D13 log flood | Fixed: one line per client per window. |
| D14 direction characters | Fixed. |
| D15 no deadline | Fixed: reported as a faulty field. |
| D16 page details | Fixed: "late by less than a minute", pause hidden after 401, a notice during 429, `HEAD` answered. |
| D17 demo data | Fixed: an invented bakery shop. |

## Defects found in this round

### Medium

**S1. The copied code is still in history.** The first commit's `app/security.py` still holds the
helper code from D4. Publishing both commits publishes it. Expected: history free of it. Fix: publish one squashed commit (the repository has
never been pushed). `tests/test_original_code.py` reads only the working tree, so it cannot see this.

**S2. Regression: the page scrolls sideways with enlarged text.** Reproduce: a board with a late
task, text at 200% (`document.documentElement.style.fontSize = '200%'`). At 390px wide the page is
22px too wide; at 320px, 92px. The first commit gave 0 in the same test, and `docs/design.md` still
promises it. Cause: `.badges { flex: none }` with `.badge { white-space: nowrap }`
(`app/static/board.css:135-136`); the late badge cannot wrap or shrink. At 100% text there is no
overflow at 320px.

### Low

- **S3.** The "fault in the page" banner never goes away: after one malformed answer, later good answers redraw the board correctly but the banner stays until a reload (`app/static/board.js`, `scriptFault`).
- **S4.** New strings against the design rules: `banner_faults` says the same thing twice ("שדות לא תקינים: ... יש שדה לא תקין", rule 2), and repeats what each card's fault line already says; `refresh_slow` states a cause the page does not know (a 429 means this visitor is over the limit, not that the server is busy, rule 13); `card_fault` shows raw field names in English (`doing`, `updated`), acceptable for a technical owner but not a plain label (rule 4). `banner_script` and `task_late_soon` are fine.
- **S5.** Still unguarded by tests: the dark colour scheme removed, the focus outline removed, the `[hidden]` rule removed, an animation added to badges, an unreadable task counted as late (`app/board.py:269`), a home-directory path in a file. A changed hash in a lock is not seen by the tests either (pip refuses it at install).
- **S6.** When the limiter table is full, every new address shares one counter, so someone with 20,000 addresses can use up that shared allowance for all newcomers for a minute. Known clients are not affected.
- **S7.** A short token's lockout applies to everyone behind the same address, for 15 minutes; the README says so. A long token avoids it.
- **S8.** The browser tests use the `playwright` package for Node "already on the machine": no version is pinned or checked anywhere, and without it they are skipped unless `REQUIRE_BROWSER_TESTS=1` is set.

## The eighteen design rules, on my own screenshots

Taken at 390x844 and 1280x800, light and dark, for a healthy board and for a board with late,
blocked, late-and-blocked, unreadable and late-with-a-faulty-field items; measured in the page as well as looked at.

| # | Rule | Meets it? | What I saw |
|---|---|---|---|
| 1 | No coloured side stripe | yes | Every card, late ones included, has four equal 1px borders. |
| 2 | No needless helper text | mostly | Footer, hint, counts, "auto refreshing" are gone. `banner_faults` repeats itself (S4). |
| 3 | No dialog in a dialog | yes | No dialogs. |
| 4 | Plain labels | yes | See S4 for the field names. |
| 5 | No welcome banner, stat cards, invented numbers | yes | |
| 6 | Badges only for exceptions | yes | Healthy board: 0 badges, 0 banners, no summary line, in all four views. Mixed board: badges only on late, blocked and unreadable items. |
| 7 | No layout shift on load | yes | `main` starts at the same pixel with and without the script (105 and 253 in the two boards). |
| 8 | Whole row opens the item | not applicable | Cards open nothing. |
| 9 | Three products studied | not checked | A process rule; nothing to see on the page. |
| 10 | One skeleton | yes | None needed; first data is in the HTML. |
| 11 | No gradients, glow, pulsing dots, emoji icons | yes | 0 background images, 0 shadows, 0 animations. |
| 12 | No border inside a border | yes | None found inside cards or banners. |
| 13 | No fake photos or invented numbers | yes | Demo data is labelled. |
| 14 | Colour only for exception or state | yes | Tint and solid badge on late cards only; muted text for done and off. |
| 15 | Controls next to what they change | yes | |
| 16 | Long lists capped | yes | 8 finished: 5 shown, "3 more"; a press shows all, focus moves to the first new card with a visible outline when done by keyboard, and the choice survives a refresh. |
| 17 | Filters in the URL | yes | None exist. |
| 18 | Nothing moves on hover | yes | No `:hover` rule. |

The three screenshots the developer had not opened (`phone-dark.png`, `desktop-light.png`,
`healthy-no-badges.png`) show what their names say: invented demo data, right-to-left, no stripe,
no badge on the healthy board.

## Not checked

- Real Google Drive, a real deployment, the host's rollback button, and whether the host delivers the client address header: as in the first review.
- Screen readers, real phones, Safari and Firefox. Colour contrast was not measured again.
- Text inside the screenshots was read by eye, not searched by a tool.
- Design rule 9, and the source of rules 11 to 18, which the designer marked as unverified.
- The README was not re-read line by line beyond the parts that changed.

---

# Third review (T-009): the single commit `e70ce62`, before publication

Reviewer: tester. 2026-12-29. The two reviews above are kept as history.

**Verdict: does NOT pass as committed, on one rule; the code itself passes.** Rule 13 is answered
"no" for one reason, and it was in my own text: the first two reviews, as stored in the commit, said
more than a public file should about where the copied helper code had come from. I have reworded
those passages in this file (T1). The commit must be made
again with this version, and the old one pruned, before anything is pushed. With that done, and
nothing else changed, the answer is "pass".

## Rule 13, checked in every object

All 59 objects in `.git` (49 files, 9 trees, 1 commit, one pack, no loose objects) were written out
and searched, together with everything else under `.git`.

- Copied code: none. No three-line run of code and no block is shared with the other project; what
  remains identical is single lines of public API constants, header names and imports. The old
  commits are not in the object store (`git cat-file` cannot find them).
- Private data: none. No storage ids, personal names, place names, project names or home-directory
  paths. Addresses: only noreply and `example.com` ones. Hosts: only public services and test
  names. Phone numbers and long tokens: only the scanner's own test samples.
- Images: all six hold image data only (`IHDR`, `IDAT`, `IEND`), no text chunks, nothing after the end.
- Author and committer: both the neutral noreply identity. The commit carries an SSH signature from
  the build environment's key; it contains a public key and no name or address (T3).
- No reflog entries, stashes, notes, hooks, remotes or extra refs. `ORIG_HEAD` names an object that
  no longer exists (T3).

## The thirteen rules

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 1 | On/off switches | yes | Unchanged since the second review; browser tests cover auto refresh off. |
| 2 | Tests that pass | yes | 279 passed with every check required and my own deny list; 270 passed, 3 skipped at three more faked moments with my own clock patch. |
| 3 | Nothing broken | yes | My first-review attack scripts give the same results as in the second review. |
| 4 | Independent review | yes | This review. |
| 5 | No swallowed errors | yes | Script faults go to the console and to a banner that now clears. |
| 6 | Roll back in one action | yes | Unchanged. |
| 7 | No secrets in code | yes | See the object scan. |
| 8 | Outside input validated | yes | Hostile set: 200 on page and API, nothing interpreted, no direction characters left. |
| 9 | Packages checked and pinned | yes | Locks unchanged and audited in the second review; the Node `playwright` version is now fixed at 1.63.0 and checked by the tests. |
| 10 | Documentation in the same change | yes | S6 and S7 are stated in the README as known limits. |
| 11 | Runs in the cloud | yes | Not deployed. |
| 12 | One strings module | yes | The new `field_*` labels are there. |
| 13 | Nothing private in a public repository | **no** | Only T1: the review text in the commit. Everything else is clean. |

## Second-review items

| Item | Now |
|---|---|
| S1 copied code in history | Fixed: one commit, old objects gone. |
| S2 sideways scroll at 200% text | Fixed: 0px at 320, 390 and 1280 wide, on a board with late, blocked and long-text cards; nothing clipped. |
| S3 script-fault banner never clears | Fixed: gone after the next good answer, for a malformed answer and for one that is not JSON. |
| S4 wording | See below. |
| S5 unguarded cases | Not re-run as mutations in this round; the developer's claim stands unverified. |
| S6, S7 | Unchanged, documented as known limits. |
| S8 Node playwright unpinned | Fixed. |

The three reworded strings, against design rules 2 and 4 and for Hebrew:
- `banner_faults` "שים לב: שדה לא תקין ב-5 קבצים." Says it once. Good.
- `card_fault` with Hebrew labels, for example "שדה לא תקין: תיאור העבודה". Plain labels, good. With two fields it still says "שדה" in the singular ("שדה לא תקין: הערכה, זמן העדכון"); "שדות לא תקינים" would be right (T2).
- `refresh_slow` "יותר מדי בקשות מכאן, הרענון מואט". Accurate now. "מכאן" is slightly unusual; "נשלחו יותר מדי בקשות, הרענון מואט" reads more naturally (T2).

The six screenshots in `docs/screens/` each match the current page and their names: invented demo
data, no stripe, no badge on the healthy board, and the late card with two faulty fields named in Hebrew.

## Findings in this round

### Medium

**T1. The stored reviews said too much about the origin of the copied code.** In commit `e70ce62`,
`docs/review.md` gave details of the copied helper code and its source that do not belong in a
public file. Fixed in this working copy by rewording D4, S1 and two table rows. To finish: commit this file as part of one new commit, then
remove the old commit from the object store before any push. `tests/test_original_code.py:75` repeats
some of those details; a neutral wording there would be better.

### Low

- **T2.** The two wording points above.
- **T3.** Housekeeping before the push: delete `.git/ORIG_HEAD` (not sent by a push, but it is stale), and decide whether a commit signed by the build environment's key under a neutral author is wanted; the hosting site will probably show it as unverified.

## Not checked

- Real Google Drive, a real deployment, the client address header on the host: as before.
- Screen readers, real phones, other browsers, colour contrast.
- The S5 guards (no new mutation run), and the README line by line.
- Text inside the screenshots was read by eye only.

---

# Fourth review (T-012): the 3D office and the `team/` folder

Reviewer: tester. 2026-12-29. Commits `6470d03` and `23151e8` on top of `48310e6`. Spec: `docs/office-spec.md`.

**Verdict: does NOT pass.** The office works and four of the operator's five requirements are met,
but the first one, seeing where each employee is while walking around, is not met on a phone (O1),
and what the scene does show is hard to read on any screen (O2 to O5). The mandatory rules are all
answered "yes"; the private-data scan was weakened and needs repair before it is relied on (O6).

Run on my own twelve-agent board (five departments; working, idle, meeting, blocked, off, an unknown
state and an unreadable record), at 390x844 with touch and at 1280x800, light and dark, in headless
Chromium with software rendering.

## The operator's five requirements

| # | Requirement | Met? | What I saw |
|---|---|---|---|
| 1 | Walks around as the CEO and sees where each employee is | **phone: no; desktop: partly** | Walking works (tap, click, keys, joystick). From the start position on a phone, of 10 figures 3 are inside the view: one at the left edge with its bubble cut, two 21 m away and a few pixels tall with no bubble; half the screen is empty floor. After walking 5 m forward, 2 are in view. On desktop 8 of 10 are in view, but who is who cannot be read beyond a few metres. Everyone can be found through the list in the CEO room, which jumps to the person. |
| 2 | Not working: on a break or in a meeting, shown somewhere. Working: gets up and sits at the computer | yes | Idle figures stand in the break corner, meeting ones in the hall, a blocked one beside its chair, an unknown state at the entrance. Changing one agent from idle to working: it walked from the break corner to its desk in about 4 seconds and sat down (phases walk, down, still), and the live region said so. |
| 3 | A CEO room that opens all employees, with what they do, tokens, actions, returns and lessons | yes | The button moves into the room and opens the list of all 11 listed employees in trouble order, the inactive one behind "one more". A row opens the card: the work sentence, state, rank, department, tasks, tokens 1,200,507, actions 318, "returned 2 times", and the lessons. Missing numbers are left out; an unreadable record shows its badge only. See O4 for the wall. |
| 4 | Movement is a setting, tap or joystick, remembered | yes | Default tap to walk. Choosing the joystick shows it, it is still chosen after a reload, pushing it up for 1.5 s walked 4.8 m, and a floor tap then does nothing, as specified. A finger drag turns the view. See O8 for where the setting is. |
| 5 | Manager and worker differ by clothing; departments differ too | yes | A manager wears a dark jacket over the department's top; a worker wears the top alone. Five departments had five top colours and an emblem, and each has its own zone. The card states the rank in words. |

## The thirteen rules

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 1 | On/off switch | yes | `FEATURE_OFFICE=off` (or agents off): `/office` answers 404 and the list page has no link. |
| 2 | Tests that pass | yes | 345 passed with every check required and my own deny list. |
| 3 | Nothing broken | yes | The list page and API behave as in the third review; the new fields are additive. |
| 4 | Independent review | yes | This review. |
| 5 | No swallowed errors | yes | With WebGL unavailable the page says so and links to the list; no console errors or CSP violations in normal use. |
| 6 | Roll back in one action | yes | The flag. |
| 7 | No secrets in code | yes | Object scan, below. |
| 8 | Outside input validated | yes | Wrong types and hostile text in `rank`, `tokens`, `actions`, `returns`, `lessons`: blanked or cut and named as faulty; nothing interpreted as HTML; `/office` is behind the token gate (401). See O7. |
| 9 | Packages checked and pinned | yes | The vendored library is byte for byte the file `build/three.module.min.js` in the registry's `three` 0.170.0 package (I downloaded it; the package's checksum matches the registry's, the file's sha256 matches the pin, the licence file is identical). Changing one byte, or appending one, fails the pin test. |
| 10 | Documentation in the same change | yes | README, packages and spec were updated; I did not re-read the README line by line. |
| 11 | Runs in the cloud | yes | Nothing local. Not deployed by me. |
| 12 | One strings module | yes | The suite's string checks pass with the new strings. |
| 13 | Nothing private in a public repository | yes | All 154 objects in the object store, reachable or not, searched with my own patterns: only the scanner's own samples. Images hold image data only. Both new commits have the neutral author and committer. See O6 and O9. |

## Defects

### High

**O1. On a phone the office does not show where people are.** Reproduce: open `/office` at 390x844.
Expected: the team visible from where the visitor starts. Got: see requirement 1. Causes that add up:
the start point looks north along the centre aisle with a narrow upright view, so the desk zones are
outside it on both sides; walls and desk blocks hide seated figures; bubbles exist only for the 12
nearest within 16 m. `app/static/office.js` (start position, field of view), spec section 5.

### Medium

- **O2. Bubbles are unreadable or cut.** At 9 m a bubble's second line is a few pixels high; bubbles are cropped by the left and right edges on phone and desktop; two figures 1 m apart in the break corner have bubbles on top of each other.
- **O3. Floor labels cannot be read from eye height** unless the visitor stands next to them; from the start they are a flat smear.
- **O4. The CEO wall is mostly hidden on a phone.** With the sheet open, one tile is readable; the first tiles, which are the late ones, are cut off or under the banners. On desktop the sheet covers the last tile of the first row.
- **O5. Banners stay on top of the scene.** With two notices, a third of the phone's upper half is covered, including bubbles and the wall. The spec allows a banner only when something is wrong, but it should not hide the thing it is about.
- **O6. The private-data scan is weaker than before.** Shown on scratch copies, all passing the suite: (a) an address, a storage-style id, a phone number and another service's host name appended to `app/static/vendor/LICENSE.three.txt`, which is excluded from the scan and not pinned by hash; (b) a deny-listed word in an image when it stands in a run shorter than six characters, is split by a zero byte, is written as UTF-16, or is in Hebrew; (c) a PNG with an unknown chunk type or with bytes after its end. A three-letter name is exactly the kind of word (b) now misses. Fix: pin the licence file by hash too, and allow only the image chunk types a screenshot needs, with nothing after the end, so there is no place for text at all. `tests/test_no_private_data.py`.

### Low

- **O7.** `returns` has no upper limit: 1,000,000,000,000 is accepted and shown.
- **O8.** The movement setting is inside the "all employees" sheet, reachable only through the CEO room button; nothing on the scene says where it is (design rule 15).
- **O9.** `docs/office-spec.md` section 11 says the owner has another, private walk-through and lists what was disliked in it. Nothing is copied and nothing identifies it, but a public file does not need to mention it.
- **O10.** In the dark scheme the floor, walls and desks are almost the same tone, so the room is harder to read than in light.

## Design rules on the overlays

Met: no stripe, no dialog on a dialog (one open at a time), plain labels, badges only for late,
blocked and unreadable, the whole row is one link with visible focus, the card lives in the address
(`#a-…`), inactive employees behind "show more", no hover rules, one primary action, nothing nested
in borders. Keyboard: the scene, the list link and the button are reached in that order with a
visible outline; arrows walk; Esc closes a sheet and returns focus to the button. Not met in spirit:
rule 15 (O8) and the banners (O5).

## The developer's untested list

- **Finger drag:** tested here; it turns the view by the specified amount.
- **Context-loss recovery:** matters. Phones drop the 3D context when a tab is put in the background; without recovery the owner returns to a blank office. Test it before release.
- **Pixel-ratio step-down:** matters for phones, and can only be judged on a real one.
- **Mid-walk re-route:** matters somewhat; agents change state often, and a figure in the wrong place misleads. The 45-second limit puts it right in the end.
- **The 45-second walk limit:** matters least.

## Not checked

- A real phone or a real graphics card: frame rate, the performance budget, heat and battery. Everything here ran in headless Chromium with software rendering.
- Context loss, pixel-ratio step-down, mid-walk re-route, the 45-second limit.
- A phone on its side, more than 40 agents, zero agents, a stale or offline board inside the office.
- Screen readers; colour contrast of the nine department colours; the dark scheme beyond one desktop view.
- The `team/` folder: `rules.md` has the thirteen rules with a check and a checker each, `design-rules.md` the eighteen, there are 28 role files, and nothing private is in any of them. The role files' content was not reviewed one by one.
- The README line by line; real Google Drive; a real deployment.

---

# Fifth review (T-015): the 3D office after the fix round

Reviewer: tester. 2026-12-29. Commits `c11ab30` and `ceb316f` on top of `23151e8`.

**Verdict: FAIL, on one defect.** All ten findings of the fourth review are fixed, and the operator's
five requirements now hold on a phone as well. What blocks is U1: on a touch screen, tapping a figure
does not open its card. That is the main way to open a card on a phone, and I did not test it in the
fourth review, so I cannot say whether it is new. The fix is small; everything else found is low.

Same method as before: my own twelve-agent board, 390x844 with touch and 1280x800, light and dark,
headless Chromium with software rendering.

## The fourth review's findings

| Finding | Now | What I saw |
|---|---|---|
| O1 phone start shows nobody | Fixed | The page opens from above: 10 of 10 figures are in view on phone and desktop, each with a name tag, late ones in red. "כניסה למשרד" goes down to the entrance at eye level. |
| O2 bubbles unreadable or cut | Fixed | Far figures have a fixed-size name tag, the nearest have the full bubble, a label that would cross an edge is moved in. See U3. |
| O3 floor labels unreadable | Fixed | Upright signs, readable from above and at eye level. See U3. |
| O4 CEO wall hidden on a phone | Fixed | The late tiles sit above the sheet and are readable. See U4. |
| O5 banners over the scene | Fixed | One line at the top, 46px high, opening on demand. See U5. |
| O6 weakened privacy scan | Fixed | All 13 of my earlier bypasses are now refused. See U2 for three new ones. |
| O7 no upper limit | Fixed | 10^12 tokens, 10^7 actions, 10^4 returns are accepted; one more of each is blanked and named as faulty. |
| O8 movement setting hidden | Fixed | A button on the scene shows the current choice and opens its own small sheet. |
| O9 mention of another walk-through | Fixed | Section 11 of the spec is now general lessons only. |
| O10 dark tones | Fixed | Floor, walls and desks are clearly apart in the dark scheme. |

## The operator's five requirements

| # | Requirement | Met? | What I saw |
|---|---|---|---|
| 1 | Walks around as the CEO and sees where each employee is | yes | From above everyone is in view and named. At eye level on a phone, standing at the entrance and turning a full circle, all 10 figures came into view with a label. Walking works by tap (from above a tap on the floor goes down to that spot), by keys (the first step enters at the entrance), by mouse and by joystick. |
| 2 | Break, meeting, and sitting down to work | yes | Unchanged: an agent switched from idle to working walked to its desk and sat within about 5 seconds. |
| 3 | The CEO room with all employees and their numbers | yes | The list and the card are as before; one sheet open at a time. On a phone the card is reached from the list, not by tapping the figure (U1). |
| 4 | Movement setting, remembered | yes | Joystick chosen, kept after a reload, shown on the button; pushing it walked 4.9 m in 1.5 s. |
| 5 | Clothing by rank and department | yes | Unchanged. |

## Defects

### Blocking

**U1. On a touch screen a tap on a figure does not open its card.** Reproduce: open `/office` on a
touch device (or a browser emulating touch), tap a figure, from above or 2.5 m away at eye level.
Expected: its card opens (spec section 5). Got: nothing visible. The event trace shows why: the card
is opened on `pointerup`, and the `click` that a touch sends right after lands outside the new sheet,
which counts as "tap outside" and closes it at once (`showModal`, then `click` on the dialog, then
`close`). With a mouse the same click opens the card and it stays. Files: `app/static/office.js`,
the pointer handler near line 1185 and the sheet's click handler near line 487. The browser tests
do not tap a figure with touch.

### Low

- **U2. Three gaps in the private-data scan**, each passing the suite on a scratch copy: a home-directory path in a text file (the guard that the third review asked for was removed in this round); a deny-listed word used as a folder name (only the file's own name is checked); an address and a phone number in a new file ending in `.lock` (every `.lock` file is skipped, not only the two real ones). Two more attempts also passed and are not reasonable to expect a scan to catch: an address written as pixel values of a valid image, and a word split by an invisible character.
- **U3. Labels at eye level still collide.** A department sign near the visitor is drawn very large and its outline crosses the top of the screen; one sign covers another ("אבטחה" over "אולם ישיבות"); small label fragments remain at the left and right edges.
- **U4. On the phone CEO wall the third tile of each row is cut by the left edge.** The late tiles are whole and the full list is right below, so this does not block.
- **U5. The notices line repeats itself:** two notices read "שים לב · שים לב", which says nothing until opened.
- **U6. The opening view frames the people, not the room.** With figures on one side (the developer's `office-start-ten-phone.png`) the plan is cut at the left edge and the top third and a bottom strip are empty. Every figure is still in view and named, so this does not block.

## Regressions checked

The list page and the API under my hostile-input set, the token gate and its attacks, rate limiting,
`FEATURE_OFFICE` and `FEATURE_AGENTS` off (404, no link), `/office` behind the token (401): all as
before. 387 tests passed with every check required and my own deny list. No console errors or CSP
violations. Keyboard order: scene, notices, movement, list link, view, CEO room, each with a visible outline.

Tested this time and working: **context loss**. Dropping the 3D context and restoring it rebuilt the
scene with all figures and kept the visitor's position; left lost for more than 3 seconds, the page
showed the plain line with the link to the list.

## Rule 13

All 217 objects in the object store, reachable or not, searched again: only the scanner's own
samples and this project's own demo address. Images hold image data only. The four commits ahead of
the published branch have the neutral author and committer. No stashes, nothing unreachable.

## Not checked

- A real phone or graphics card: frame rate, the performance budget, pixel-ratio step-down. U1 was reproduced with emulated touch in Chromium, not on a real device.
- Mid-walk re-route and the 45-second walk limit.
- A phone on its side, more than 40 agents, zero agents, a stale or offline board inside the office.
- Screen readers; contrast of the department colours and of the name tags.
- The README line by line; real Google Drive; a real deployment.

---

# Sixth review (T-017): the 3D office after the second fix round

Reviewer: tester. 2026-12-29. Commit `d62cc61`.

**Verdict: PASS WITH LOWS.** U1, which blocked, is fixed, and so are U2 to U6. Nothing found in this
round blocks; three low items are listed below.

Same method: my own twelve-agent board, 390x844 with emulated touch and 1280x800, light and dark,
headless Chromium with software rendering.

## The fifth review's findings

| Finding | Now | What I saw |
|---|---|---|
| U1 a tap on a figure does not open its card | Fixed | With touch, from above (three different figures) and at eye level 2.5 m away: the card opens, shows the right person, sets the address, and stays open through a data refresh. A tap outside the sheet closes it; so does the close button. A tap on empty floor afterwards walks there and opens nothing. A mouse click still opens and closes as before. |
| U2 three gaps in the privacy scan | Fixed | A home-directory path in a text file, a deny-listed word as a folder name, and an address in a new `.lock` file are all refused. New attempts also refused: a home path that exists only in history, a deny-listed word only in a commit message, a Windows-style home path, a deny-listed folder name in another letter case two levels down, an address in a file named like a lock file. See V1. |
| U3 labels collide at eye level | Fixed | Signs stack one above the other and stay inside the screen on phone and desktop; no oversized outline, no fragments at the edges. |
| U4 third wall tile cut on a phone | Fixed | Two whole tiles a row above the sheet; the third is out of view entirely. |
| U5 the notices line repeated itself | Fixed | It reads "2 הודעות · קובץ אחד בלוח לא קריא." and opens by touch. |
| U6 opening view frames people, not the room | Fixed | The whole plan is inside the view on phone and desktop, in my board and in the developer's ten-agent screenshot. See V2. |

Every sheet by touch: the movement setting opens, takes a choice and stays open until closed; the
"all employees" sheet opens from the CEO room button; a row opens the card and it stays; a tap
outside closes each one. Never more than one sheet open.

## Regressions

- Full suite with every check required and my own deny list: 401 passed.
- `FEATURE_OFFICE` or agents off: `/office` answers 404 and the list page has no link. Behind the token: 401. The list page and API under my hostile-input set, the redirect, lockout and limiter attacks: as before. No console errors or CSP violations.
- The changed test, which now reads a pixel in the middle of the opening view: still a meaningful "the canvas is not blank" check. In the view from above the top and bottom edges are both the page background by design (246, 243, 236 in light), so the old top-against-bottom comparison could no longer tell a drawn scene from an empty one; the middle is the floor (255, 253, 248), and a canvas that drew nothing would have the background there too and fail. It is a single point, though (V3).

## Rule 13 and the object store

255 objects, all reachable from the branch (the count of all objects equals the count reachable);
nothing unreachable, nothing dangling, no stash. Every object searched again with my own patterns:
only the scanner's own samples and this project's own demo address. Images hold image data only.
All commits have the neutral author and committer.

## Lows

- **V1.** Two ways past the scan remain, both passing the suite on a scratch copy: a deny-listed word in the name of a file that was added and removed again, so it exists only in history (file names in history are not searched); and a home path written with a tilde and a user name.
- **V2.** On an upright phone the plan is narrow, so about a quarter of the screen above it and a strip below stay empty. Everything is in view and named.
- **V3.** The "not blank" test reads one point. Asserting the number of different colours as well would make it harder to pass by accident.

## Not checked

- A real phone or graphics card: frame rate, the performance budget, pixel-ratio step-down. Touch was emulated in Chromium.
- Mid-walk re-route and the 45-second walk limit.
- A phone on its side, more than 40 agents, zero agents, a stale or offline board inside the office.
- Screen readers; contrast of the department colours and name tags.
- Context loss was not repeated in this round (it worked in the fifth).
- The README line by line; real Google Drive; a real deployment.

---

# Seventh review (T-020): the phone fix after the operator used a real iPhone

Reviewer: tester, also acting as usability tester. 2026-12-29. Commit `87a2401` on top of `5d8f8e9`.

**Verdict for Chromium: FAIL.** One usability defect blocks (X1: a second tap on the CEO room button
lands on the list that has just risen under the finger, opens somebody's card and takes the visitor
out of the room), and two of the new rules are answered "no": rule 14 (no WebKit here, so the
iPhone's engine was not tested at all) and rule 17 (most of the new tests do not fail on the old
code for the reason they were written). Everything else the operator reported behaves correctly
in Chromium with emulated touch.

**Why three reviews passed something that failed on a real phone.** My part in it: I tested touch
in one engine, emulated; I measured the drag direction and compared it with the spec, which said the
scene follows the finger, instead of asking whether a person would call that inverted; and I only
ever sent single, clean taps, never a tap straight after a drag or two taps in a row. A pass from
me was a pass for Chromium's emulation and for the spec, and I did not say that loudly enough.

Method: raw touch events (finger down, moves, up, with real timing) at 390x844, light and dark,
on my own twelve-agent board; headless Chromium with software rendering.

## The ten journeys, walked by touch

| # | Journey | Tap mode | Joystick mode | Notes |
|---|---|---|---|---|
| 1 | Arriving | yes | yes | 10 of 10 figures in view and named, light and dark. |
| 2 | Looking around from above | yes | yes | Finger moved 80 right and 60 up: the plan moved 76 and 57 with it. Two fingers apart and together: the plan grew from 1.57 to 3.98 and shrank to 1.38. Dragged hard, the plan stayed in view. A tap on a figure opened its card; the close button closed it. See X2. |
| 3 | Entering at eye level | yes | yes | The view button lands at the entrance facing in. The question "איך לזוז?" is asked once, sits above the bottom buttons, and does not return after an answer or a reload. |
| 4 | Walking to a desk | partly | yes | Walked by tapping the floor and by tapping room signs; no sample of the walk was inside a wall or a desk. Not walked exactly as written: I did not tap beside a desk with its employee coming into view. |
| 5 | Opening a figure's card | yes | yes | Opens, stays through a refresh, closes by the button and by a tap outside. |
| 6 | Going to the CEO room | yes, with X1 | yes, with X1 | One tap works from the entrance, from beside a desk, 150 ms after closing a card and straight after a quick drag. Closing the list leaves the visitor in the room; the same button returns to where the visitor stood. A tap on the room's sign walked in through the door in 8 seconds. |
| 7 | The list | yes | yes | Trouble first; the first wall tiles are above the sheet. |
| 8 | A card from the list | yes | yes | Lands 2.5 m in front of the employee with the card open; the button then leads back to the room and the list. |
| 9 | Changing how to move | yes | yes | Both joysticks work: looking right for a second turned 102 degrees, up for half a second 25 degrees; walking forward for 1.5 s covered 4.8 m, relative to the view; eight more seconds of pushing slid along walls and ended on free floor. From above the looking stick moved the plan. Not tried: both sticks at once. |
| 10 | Back to the list page | yes | yes | |

## Drag direction, in numbers

- Eye level, finger 100 px to the left: the view turned 25.0 degrees to the left (a point straight ahead moved 253 px to the right on the screen). Finger 80 px down: the view tipped 14.4 degrees down.
- With "להפוך את כיוון הגרירה" on: the same drag turned 25.0 degrees the other way. The choice is remembered; turned off, it is off after a reload.
- From above: the plan follows the finger (above); with the setting on it moves against it.
- A mouse drag behaves like a finger: 100 px left, 25 degrees left.

## Path finding

Sixteen start and target pairs across the entrance, the three rooms, the far corners, both sides of
the room wall and spots inside desk blocks. For the eleven where I could stand at the start, every
path ended on the target and no leg crossed a wall, a desk block, the CEO desk or the counter; rooms
were entered through their door gaps. Two targets inside a desk block were replaced by free spots
0.7 and 1.7 m away. Of the other five starts, four were spots that cannot be stood on (see X2) and
one tap hit a figure and opened its card instead.

## Defects

### Blocking

**X1. Two taps on the CEO room button end somewhere else.** Reproduce at 390x844 with touch, from the
opening view: tap "חדר המנכ״ל", and tap the same place again between about 0.45 and 1 second later
(tried at 450, 700 and 1000 ms). Expected: the visitor is in the CEO room with the list. Got, all
three times: the second tap landed on the sheet that had risen over the button, chose the row under
the finger, opened that employee's card and moved the visitor to them, out of the room. The 0.4
second guard covers only a faster double tap (two taps 120 ms apart acted once, correctly). A person
who is not sure the first tap worked does exactly this, and the operator's report was that he could
not get into the room. Fix idea: a sheet takes no taps for a moment after it opens, or does not put
rows where the button was. `app/static/office.js`, the sheet opening and the row links.

### Medium

- **X2. From above, a tap on a desk area does nothing.** Four of four spots inside a desk block, the CEO desk or the counter: no walk, no descent, no message. On a phone the desk blocks are a large part of the plan, so a tap "on a department" often does nothing. The spec says such a spot is replaced by the nearest free one; that happens for walking at eye level, not for going down from above.
- **X3. Rule 17 is not shown for most of the new tests.** With the app code of `5d8f8e9` and the tests of this commit, I ran eight tests (thirteen cases). Eleven failed, but ten of those by a time-out waiting for something that did not exist yet (the movement question, the invert setting), before reaching what they assert. One failed by its real assertion (`test_two_clicks_for_one_press…`). Both cases of `test_the_ceo_room_button_pressed_by_touch…` passed on the old code, so that test does not reproduce what the operator saw. What does follow: in Chromium a plain touch press of that button already worked before this fix, so the cause of the failure on the iPhone is not established, and the fix for it is unproven until it is tried there.
- **X4. Landing after going down from above faces the way the plan was seen from,** which on an upright phone is a blank outer wall: after tapping the middle aisle, nobody was in view. The visitor has to turn round before seeing anyone.

### Low

- **X5.** The two joysticks look the same and carry no word or mark; the walking one is on the right and the looking one on the left, the reverse of what most phone games do. They are 132 px, clear of the bottom buttons by 12 px and of each other.
- **X6.** A finger that slides off a button does not press it (correct), and one tap sends exactly one click. Two taps on the view button 600 ms apart go down and straight back up; harmless, but the guard is shorter than the glide it protects.
- **X7.** The mouse wheel zooms from above only a little (1.72 to 1.92) and does nothing at eye level; the page does not scroll.

## The seventeen rules

Rules 1 to 13: yes, as in the sixth review. The full suite with every check required and my own deny
list: 433 passed. Flags, token gate and list page unchanged. All 320 objects are reachable, nothing
unreachable, no stash; every object searched again: only the scanner's own samples, this project's
demo address and a comment naming the hosting network. Authors and committers are neutral.

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 14 | Two browser engines, one of them WebKit | **no** | Only Chromium exists here. The tests accept `ENGINE=webkit`, but nothing was run in it, and the raw-touch steps are not ported to it. |
| 15 | Journeys written in advance and walked by touch by a test | yes | Ten journeys in section 15 of the spec, ten `test_journey_*` tests, all passing; I walked them myself as above, journey 4 only partly. |
| 16 | "Not checked" on anything the user touches blocks | **not met** | See the list below; it needs the operator's decision. |
| 17 | Every reported defect becomes a test that fails on the old code | **no** | X3. |

`team/`: `rules.md` has seventeen rules, each with a check and a checker; there are 29 role files,
the new one being the usability tester; the README's counts match. Nothing private in any of them.

## Not checked, and the user touches it (rule 16)

1. **Everything on WebKit or a real iPhone.** Drag direction, presses straight after a drag, the CEO room button, the two joysticks, pinch, the question at first entry: all confirmed in Chromium's touch emulation only.
2. **The browser's own bars and gestures on a phone:** whether the bottom buttons and the joysticks sit clear of the bottom toolbar and the home indicator, whether a pinch or a double tap zooms the page instead of the plan, whether the page bounces when dragged.
3. **Both joysticks at the same time**, with two thumbs.
4. **Journey 4 as written:** tapping beside a desk and seeing its employee come into view.
5. **A phone on its side**, and screens narrower than 390 px.
6. **Frame rate, heat and battery** on a real phone; the pixel-ratio step-down.
7. **Coming back from the background** on a real phone (the context-loss path was last tested in the fifth review, in Chromium).
8. **Screen readers**, and colour contrast of name tags and joysticks.

Also not checked, not touched by the user: the README line by line; real Google Drive; a real deployment.

---

# Eighth review (T-021): the phone fix in two engines

Reviewer: tester, also acting as usability tester. 2026-12-29. Commit `d79f348` on top of `87a2401`.

**Verdict. Chromium: PASS WITH LOWS. WebKit (Playwright's build 2359, iPhone 13 profile): PASS WITH
LOWS, for everything that is a tap; drags and pinches there were sent as events made by the page,
not by a finger, so what the browser itself does during a real drag is still unverified.** X1 to X7
are fixed in both engines. The lows and the rule 16 list are below. None of this is a real iPhone.

Method: the full suite in both engines; my own runs on a twelve-agent board with the iPhone 13
profile (390x664, the height a phone browser leaves between its bars) in WebKit and in Chromium;
taps are real touch taps in both engines.

## The suite

539 passed with every check required and my own deny list, every browser test once in Chromium and
once in WebKit, in one run of 23 minutes 34 seconds while my own browser runs were going on beside it.

## The seventh review's findings, in both engines

| Finding | Chromium | WebKit | What I saw |
|---|---|---|---|
| X1 two taps on the CEO room button | Fixed | Fixed | Second tap after 450, 700 and 1000 ms, three taps 300 ms and 500 ms apart, and taps 150 then 700 ms apart: every time the visitor is in the room with the list open and no card. One tap sends exactly one click. |
| X2 a tap on a desk from above does nothing | Fixed | Fixed | Four spots inside a desk block, the CEO desk and the counter: each goes down to free floor beside it, 0.9 to 1.4 m away. |
| X3 rule 17 | Fixed, with notes | same tests | See "Rule 17" below. |
| X4 landing faces a blank wall | Fixed | Fixed | After going down onto the middle aisle, 3 of 10 figures are in view. |
| X5 joysticks unlabelled, sides reversed | Fixed | Fixed | Walking on the left with its word and a four-way mark, looking on the right with its word and an eye; 35 px above the bottom buttons. |
| X6 the view button's guard | Fixed | Fixed | See Y4 for one difference between the engines. |
| X7 weak wheel zoom | Fixed | Fixed | See Y3. |

## As a person: the quiet time and the empty strip

- **The 0.6 seconds.** A row tapped 250 or 450 ms after the list opened is ignored; at 650 ms and later it opens the card. Reading the first name takes longer than that, so the list did not feel dead to me. The ignored tap gives no sign that it was ignored.
- **The empty strip.** At 390x664 the list shows three rows and then a blank strip the height of the button, and nothing says that eight more rows follow (Y1). It does not look broken, but it does look like the end of the list.

## The ten journeys in WebKit, by touch

All ten were walked in tap mode, and journey 9 and the CEO room again in joystick mode. Every number
matched Chromium: the plan follows the finger (75 and 57 px for 80 and 60), a pinch grows and shrinks
the plan (1.55 to 3.94 to 1.42), at eye level 100 px left turns 25.0 degrees left and 80 px down
tips 14.4 degrees down, the invert setting flips both and is remembered, a tap on a figure opens its
card from above and at eye level, the CEO room button works from the entrance, from beside a desk,
150 ms after closing a card and straight after a quick drag, a row takes the visitor 2.5 m in front
of the employee, and the list link leaves for the list page. Both joysticks work, also together:
walking forward while looking right moved 3.2 m and turned 111 degrees in 1.5 seconds.

Differences from Chromium:

- Looking right with the stick for one second turned 86 degrees in WebKit and 105 in Chromium (the hold is timed by the test, not by the page; the spec says 90 a second).
- Y4 below.
- WebKit's console shows one "refused to apply a stylesheet" line each time a screenshot is taken. It comes from the test tool, not the page: there were none after loading or after a data refresh, and one after a single screenshot.

Journey 4 was again walked by floor taps and sign taps, not exactly as written.

## Real fingers in WebKit: the developer's claim

Confirmed. Playwright's touch screen has one method in both engines, a tap. Chromium also accepts
touch points through its own protocol, which is how a real drag is sent there; in WebKit that door
does not exist ("only available in Chromium"), and a mouse drag arrives as a mouse, not a finger.
So in WebKit a drag or a pinch can only be pointer events dispatched inside the page. They reach the
page's handlers, which is why the numbers match, but they do not pass through the browser. Left
unverified by that, in WebKit: whether the browser scrolls, bounces or zooms the page during a real
drag or pinch; whether it cancels the page's pointer stream when it decides a gesture is its own;
and what it does with the tap that follows a real drag.

## Rule 17

With the app code of `5d8f8e9` and this commit's tests, in Chromium: 18 cases failed and 6 passed.

- 16 of the 18 fail by their own assertion: the drag direction by touch, the two taps on the CEO room button (three timings), a press straight after a quick drag (three buttons), two clicks for one press, the walk into the CEO room, labels clear of the page's buttons (two sizes), the bubble's size, and a tap on a desk from above (four spots).
- 2 fail because the looking joystick does not exist in the old page. Acceptable: its absence was the report.
- Passing on the old code: the drag direction by mouse (it was already right; only the finger was reversed): acceptable. One of the five desk spots: acceptable, the other four fail. Two taps on the view button, two timings: acceptable as a guard, it was a low. The CEO room button pressed once by touch, from above and at eye level: acceptable only as a guard, and it should be named as one. It still means what the seventh review said: a single press already worked in Chromium, so what stopped it on the operator's phone is not known, and only that phone can show whether it is fixed.

Answer: yes, with that one reservation.

## Rules 9 and 13 to 17

| # | Rule | Answer | Evidence |
|---|---|---|---|
| 9 | The new engine | yes | `docs/packages.md` records WebKit as Playwright's build 2359 for Playwright 1.63.0, its source, why it is needed and who approved it, and says it is not a phone's browser. The installed Playwright lists exactly that build. Nothing of it is in `app/`, the requirements, the locks or the blueprint. See Y5. |
| 13 | Nothing private | yes | 358 objects, all reachable, nothing unreachable or dangling, no stash. Every object searched: only the scanner's samples, the demo address and a tool path. Neutral author and committer on every commit. |
| 14 | Two engines, one of them WebKit | yes | The suite above. WebKit here is the Linux build, not a phone. |
| 15 | Journeys written and walked by touch | yes | Ten journeys, ten tests in each engine, and my own walk in each engine. |
| 16 | "Not checked" on what the user touches | for the operator | The list below. |
| 17 | Reported defects become tests that fail on the old code | yes | Above. |

## Lows

- **Y1.** At a phone browser's real height the list shows three rows and a blank strip, with no hint that it scrolls; and the first row of wall tiles is partly under the two buttons at the top.
- **Y2.** A tap ignored during the quiet time gives no sign.
- **Y3.** The wheel now zooms from above up to about thirty times: one more notch after 6.9 jumps to 51.7, where one figure is in view. Zooming all the way out ends a little smaller than the opening view (1.54 against 1.72); going down and up again restores it.
- **Y4.** Two taps on the view button 600 ms apart: WebKit stays at eye level, Chromium goes back up. The second tap falls right at the end of the move, and the two engines land on different sides of it.
- **Y5.** `docs/packages.md` gives WebKit's build number but not Chromium's (1243).

## Not checked, and the user touches it (rule 16)

1. **A real iPhone.** Everything above is Playwright's WebKit for Linux with a phone profile.
2. **Real finger drags and pinches in WebKit:** the browser's own part in them, as described above. This is the area the operator's first complaint was about.
3. **The single press of the CEO room button on the operator's phone:** the cause of the original failure was never reproduced in any engine here.
4. **The browser's bars, the home indicator and the notch:** whether the bottom buttons and joysticks sit clear of them, and what happens when the bars hide and show while dragging.
5. **Both joysticks with two real thumbs** (done here with made events only).
6. **Journey 4 exactly as written.**
7. **A phone on its side**, and screens narrower than 390 px.
8. **Frame rate, heat and battery**; coming back from the background on a real phone.
9. **Screen readers**; contrast of name tags and joystick marks.

Also not checked, not touched by the user: the README line by line; real Google Drive; a real deployment.

# Ninth review (T-026): the iPhone hold, the blocked floor, and the five lows

- Date: 2026-12-29. Reviewer: `tester`. Commits `29abc3a`, `a1a756b`, `e378bab`, `90ad552`, against the live `c955fb5`.
- Engines: Chromium build 1243 and WebKit build 2359 (Playwright 1.63.0), iPhone 13 profile. No real phone.

## Verdict

- **Chromium: PASS WITH LOWS, and two mediums (Z1, Z2).**
- **WebKit: PASS WITH LOWS, and the same two mediums.** The opening picture (Z3) is not settled.

Neither medium holds the release: Z2 is much worse in the live version, and Z1 was seen only with made events. Both should be the next fix. The rule 16 list at the end is for the operator to accept.

## The suite

On `90ad552`, both engines, every check required: **608 passed, 2 failed** in 32:14. My own browser scripts were loading the machine at the time. There has been no fully green full run on this commit. The two failures, run again alone:

- the looking joystick (Chromium, -1.2 against a limit of -1.224): passed 4 of 4. A timing limit missed under load.
- the page over time (Chromium): failed 1 of 4, then passed 2 of 2. In the full run the error was "socket hang up" on the test's own control request, not on the page; the error of the second failure was not kept. A flaky test (Z4).

## A. The held joystick

- By reading and by computed style: the scene, both sticks and their words, the buttons, the notices line and the question are not selectable in either engine. Names, signs and bubbles are drawn, not text. What a finger can still select on the scene: the text of an opened notice, in WebKit. Text in the card can still be selected, as it should.
- The touch listeners are not passive, and the first touch is really prevented in both engines. A real Chromium touch starting on the word moved the visitor 2.2 m; after a real cancel it stood still.
- The stick rests after a lift, a cancel, and a second finger with either lifting first. It does not rest when no end arrives: Z1.
- The scene itself has no touch-start prevention, so the phone's magnifier may still appear there. This cannot be checked here.

## B. The blocked floor

- Reproduced on `c955fb5` (4 employees, Chromium): the stick reached 7 of 12 places and stopped on open floor, at the edge of an invisible box around each department.
- Fixed, against my own map drawn from the spec. By the stick alone: Chromium 12/12, 22/22 and 21/21 places with 4, 12 and 28 employees; WebKit 12/12 with 4. In 45 random pushes on each board nothing stopped at open floor, and no sampled position was inside anything drawn. WebKit with 12 and 28 was not walked by me; the suite covers it.
- Standing people can be walked through; the spec says so.

## Defects

**Medium**

- **Z1. A stick can stay pushed.** `app/static/office.js`, `makeStick` and the `visibilitychange` listener. If the end of a touch never arrives (for example the page is hidden during a hold), the visitor walks on alone at about 3 m a second. A new press and lift does not free it, because the old finger is still remembered; a reload or a change of movement mode does. The live version recovered at the next press, so this is a step back. Both engines, made events; whether a real phone loses the end is unknown. Reproduce: send `touchstart`, `pointerdown` and a move to the stick, send no end, then press and lift again. Fix: rest both sticks when the page is hidden, on `pagehide` and on `blur`, and let a new first touch take over.
- **Z2. Visiting an employee can leave the visitor stuck.** `visit()` lands 2.5 m in front without asking whether the spot is free. In a department of five or more, a second-row chair stands there, and none of eight directions moves. 28 employees, Chromium at a steady 60 frames: 3 of 4 employees tried. Free with 4 and 12. Live, with 4 employees: 3 of 3 stuck, which may be part of the operator's "I cannot walk". The CEO room button gets out. Slow frames hide it. Fix: land on the nearest free spot, with a test over every employee at steady frames.

**Not settled**

- **Z3. WebKit's opening view may be empty for some seconds.** Untouched, screenshots show only the buttons until about 8 seconds after opening; one more drawn frame fills it. The live version does exactly the same, so it is not new. It may be the screenshot tool. The operator can tell in one look: is the office there as soon as the page opens? Drawing a second frame after the first would be a cheap safeguard.

**Low**

- **Z4.** The page-over-time test is flaky (above). Possibly the control request reuses a connection the server closes after five idle seconds; not proven.
- **Z5.** Section 16 of `docs/office-spec.md` does not say clearly that it is not built. It says "is built in three steps" and "this section holds". One line at its top is enough: planned, not built.
- **Z6.** At the entrance the lower "הנהלה" sign hides the people standing in the meeting hall, and their names float above it.

## The five lows of the eighth review

All fixed, in both engines. Y1: the list says how many are below, and the tiles start under the buttons. Y2: the sheet is dimmed while it takes no press. Y3: the zoom is 4.0 times and returns to the opening size. Y4: second taps at 450, 600 and 800 ms stay at eye level. Y5: Chromium 1243 is recorded. The lower signs are readable and clear of the buttons (18 to 30 px).

**Correction to the eighth review:** the "about thirty times" in Y3 was an error of my measure, which projected the plan's corners and exaggerates close up. The low itself was real, the number was not.

## Regressions

The ten journeys pass as before (4 again not exactly as written). Second taps at 450, 700 and 1000 ms and triple taps on the CEO room button end in the room with the list, both engines.

## Rule 17

The new office browser tests on the code of `c955fb5`: 35 failed, 35 passed. The hold on the stick, the operator's blocked spot (by stick and by tap) and Y1 to Y4 all fail there. "What stops the visitor is what is drawn" fails only because the old page lacks the test handle; acceptable, since the operator's spot fails by its own assertion. The passing cases are places that were already reachable, and guards. Z1 and Z2 have no test yet.

## Documents and private data

31 role files, matching the counts and lists. The expert advisor only advises and does not replace a reviewer; reverse engineering is limited to owned or permitted things; the architect's wider role and the models table contradict none of the 17 rules. 82 objects in the four commits: nothing private. The repository has nothing unreachable, no stash, and neutral names on every commit.

## Not checked, and the user touches it (rule 16)

1. **A real iPhone**: a long press on both sticks, selection, the magnifier on the scene, and Z3.
2. **Whether a real phone loses the end of a touch** (Z1): a call, a notification or the home gesture during a hold.
3. **Real finger drags and pinches in WebKit.**
4. **The single press of the CEO room button on the operator's phone.**
5. **The browser's bars, the home indicator and the notch.**
6. **Both joysticks with two real thumbs.**
7. **Journey 4 exactly as written.**
8. **A phone on its side**, and screens narrower than 390 px.
9. **Frame rate, heat and battery**, and coming back from the background.
10. **Screen readers**, and contrast.

# Tenth review (T-035): phone fixes, two languages, the whole team in the office

- Date: 2026-12-29. Reviewer: `tester`. Everything between the live `90ad552` and `6c85fef`, and the text-only commit after it (`network-specialist.md`).
- Engines: Chromium build 1243 and WebKit build 2359 (Playwright 1.63.0), phone size, emulated touch. No real phone.

## Verdict

- **`main`, Chromium: FAIL. WebKit: FAIL.** One defect holds it in both engines, A1. Everything else passes, with lows.
- **`37c929b` alone (the phone fixes): can go out, PASS WITH LOWS in both engines** on what was checked, once its own browser tests have run on that commit: neither a full run nor the ten journeys were done on it by itself here.

## The suite

The developer's full run on `6c85fef`, both engines: 907 passed, 0 failed, 2 skipped (reported by the manager; not repeated). The two skipped comparisons with the other project were run here and pass. In this review's copy the "nothing unreachable" test fails because of one leftover object, an earlier draft of the office spec with nothing private in it. The original folder has none.

## Defects

**High**

- **A1. A tap on a person opens somebody else's card, or walks away.** Eye level, demo board, 36 people: visit each from the list, close the card, tap the middle of that person's body. **18 of 36 fail, the same 18 in both engines.**
  - 16 of the 24 people in the break corner open a neighbour's card. `figureAt` in `office.js` tests a box 0.8 m wide around everybody and takes the nearest; people stand 0.85 m apart, so the ray passes through the empty edge of a nearer person's box.
  - The VP and the blocked employee open nothing and the visitor walks off. `tap()` gives the tap to a sign before a body, also when the sign stands behind that person (for the VP, "Meeting hall · 3").
  - This breaks journey 5 and section 19 ("a figure without a name can be tapped and opens its card"). The box rule is older: with the same 36 people the live version also fails 18 of 36. The live demo has 4 people, where all 4 are right, so visitors would meet this first in this release. The VP and the blocked employee are right in `37c929b` and wrong only here.
  - Fix: a box as wide as the body, or the figure's own shape; and a sign takes a tap at eye level only when no figure is in front of it. The test: tap every person of the demo board after visiting them.

**Low**

- **A2.** A stick still stays pushed if only the touch's end is lost while the pointer's end arrives; the next touch frees it. Made events, both engines. Much better than before.
- **A3.** After visiting three people in crowded or narrow places (`architect`, `code-reviewers`, `infrastructure-specialist`) the visitor stands 1.5 to 1.7 m away and the person's feet are below the view or behind the buttons. The face and the name are visible.
- **A4.** `docs/office-spec.md`: journey 1 still promises "everyone in view with a name tag". Section 19 changes that, but does not list section 15 among the sections it overrides.
- **A5.** README: the browser test files listed leave out `tests/test_language_browser.py`, and the layout says the drivers "drive Chromium" and leaves out `lang.js`.
- **A6.** The "nothing unreachable" test fails in any folder where a file was staged and then changed. That is not a rewrite of history.

## The ninth review's findings

- **Z1 fixed**, both engines: hidden in mid-hold, cancelled, second finger in either order. See A2 for what is left.
- **Z2 fixed**: visiting each of the 36 employees leaves a way to walk in both engines, none stuck.
- **Z3 fixed, and it was real for this engine**: WebKit shows the office 0.3 seconds after it is ready, 3 loads of 3; the live version still shows an empty scene after 2.2 seconds, 3 of 3.
- **Z5 fixed**: section 16 opens with "Planned, not built". **Z6 fixed**: the sign at the entrance no longer covers the people in the hall.

## Languages

- First visit in English on the list, the office and the sign-in page, in a browser that prefers Hebrew. The switch, a reload, a refresh of the data and another page in a new tab all keep the choice. Both engines.
- No text in the other language anywhere, in the page, its labels, the signs or the bubbles, except the key name "Enter". Both demo boards are whole. The keys of the two languages are the same.
- Layout mirrored, the CEO wall included. No sideways scroll and no cut button at 390x844, 320x568, 844x390 and 1280x800.
- `/lang`: two values only, anything else is 400; it returns only to `/` or `/office`, whatever `next` holds (16 hostile and odd requests tried); the cookie is HttpOnly, SameSite=Lax, and Secure over HTTPS; with the flag off it is 404 and the cookie is ignored. It works without signing in and opens nothing.

## The crowd

- 24 on a break: nobody closer than 0.85 m, no two labels overlapping, the way to the counter 1.7 m wide, a tap on the room's sign walks in. From above 3 or 4 of the 24 have names and the sign gives the number. Everybody working, late, blocked or in a meeting has a name whenever in view.
- The list (36 rows, at least 44 px high) and the CEO wall are usable on a phone, and names stay inside their tiles.
- 45 people in 12 departments: 40 drawn, the 5 left out are on a break and are counted, all 45 in the list, "and 4 more" on the wall, everybody who works is drawn. 112 draw calls at most.

## The ten journeys

English in WebKit (dark), Hebrew in Chromium (light). All pass except 5 (A1). Journey 4 was walked with one tap on the floor beside the desk; the employee was not in view on arrival, so its last sentence was not confirmed here.

## `team/`, the README and private data

36 role files, 36 links and 36 names in both lists, and the same 36 on the demo board. Eighteen rules everywhere. Rule 18, the permit wording and the new roles agree with each other. The network specialist's new lines agree with the rules: a block is fixed narrowly, a protection is not turned off, and another site's check is not got around. The 267 objects between the two versions and the commit messages: nothing private.

## Not checked, and the user touches it (rule 16)

1. **A real iPhone**: holding both sticks, selection, the magnifier, the opening picture.
2. **Whether a real phone loses the end of a touch** (A2).
3. **Real finger drags and pinches in WebKit.**
4. **The single press of the CEO room button on the operator's phone.**
5. **The browser's bars, the home indicator and the notch.**
6. **Both joysticks with two real thumbs.**
7. **Journey 4 exactly as written.**
8. **Tapping people from above in the crowd**, one by one.
9. **A phone on its side and 320 px**: looked at, not walked.
10. **Frame rate, heat and battery with 36 people**, and coming back from the background.
11. **Screen readers in both languages**, and contrast.
12. **The Hebrew and English wording**, by somebody who reads both every day.

# Eleventh review (T-036): the tap fix, `d760e95`

- Date: 2026-12-29. Reviewer: `tester`. The one commit after `a8a5970`, against the tenth review.
- Engines: Chromium build 1243 and WebKit build 2359 (Playwright 1.63.0), iPhone 13 profile, the browser's own taps. No real phone.

## Verdict

- **Chromium: PASS WITH LOWS.**
- **WebKit: PASS WITH LOWS.**

A1 is fixed, and `main` can go out once the operator accepts the rule 16 list. The developer's full run on this commit: 933 passed, 0 failed, 2 skipped (reported by the manager, not repeated); the two skipped comparisons were run here and pass.

## A1: fixed

| Check | Chromium | WebKit |
|---|---|---|
| Visit each of the 36, tap the middle of the body (it was 18 of 36) | 36 of 36 | 36 of 36 |
| The same on the head, and on the legs | 36 and 36 | 36 and 36 |
| Tap a sign at eye level: walks to it, opens no card | 4 of 4 | 4 of 4 |
| Tap each of the 12 signs from above: lands there | 12 of 12 | 12 of 12 |
| Tap open floor, at eye level and from above | walks or goes down | walks or goes down |
| Somebody alone, 12 m away: on them, 15 px to each side | opens the card | opens the card |
| The same, 60 px to the side | walks | walks |

Where a label or a sign lies over the floor, the tap goes to it: what is seen is what is pressed.

## The lows of the tenth review

- **A3 fixed**: all 36 are in view from head to feet after a visit, named, 1.4 to 2.9 m away.
- **A4 and A5 fixed.** A2 and A6 are unchanged, and still low.

## Journeys 4 and 5

- **5 passes** in both engines: the card opens and stays, closes by its button, opens again, and closes by a tap outside.
- **4**: walking to a desk works. When the visitor heads for the employee they are named on arrival in 10 of 12 walks. In the other two the way led round something, the view stayed turned to the last step, and the employee was outside it (**B1**).

## Lows

- **B1.** After a walk that ends beside a desk the view keeps the direction of the last step, so the employee can be out of view until the visitor looks round. Not new. Journey 4 promises otherwise: turn the view to the nearest person at the desk on arrival, or say in the journey that the visitor looks round.
- **B2.** From above, on a phone, most of the crowd cannot be pressed one by one: name tags cover them, and the tap opens the tag's person. Of all 36, 24 opened their own card in Chromium (Hebrew) and 12 in WebKit (English, longer names); in every other case the finger was on somebody's tag or on a sign. This follows section 19. Zooming in or the list reaches everybody.

## Rule 17

The new tests on the app code of `a8a5970`. As written most would fail there only because the old page lacks the new test handle `point`, so that one read-only line was added to it first. Then:

- the tap on everybody just visited (Chromium, phone, head and chest) and the real touch in the crowd (WebKit, both languages) fail by their own assertion, with the wrong people's cards;
- the narrow places (Chromium, both sizes) fail by their own assertion, on the architect;
- "somebody alone" passes on the old code: a guard for what must not break, as its name says.

The other variants of these tests were not run on the old code.

## Documents and private data

The spec's rule for a tap matches the code. The tenth review is in the commit exactly as written. The 11 objects of the commit and its message: nothing private. The repository has nothing unreachable.

## Changes to the rule 16 list

- **Item 7, journey 4: checked**, with B1.
- **Item 8, tapping from above in the crowd: checked**, with B2.
- **Item 1, a real iPhone: add** pressing people in the break corner with a real finger.
- The rest is unchanged.
