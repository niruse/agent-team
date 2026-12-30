# Packages

Every package is pinned to an exact version. The Python packages come from PyPI (https://pypi.org),
installed by exact name. Two files of other projects are kept in the repository itself: three.js, which
the browser gets for the office page, and axe-core, which only the tests use; both are described below.

A package enters only after the security check of rule 9 (source, known vulnerabilities, install
scripts, typosquatting). The developer does not approve their own additions: the tester re-checks this list.

## Python

**3.13.18**, set as `PYTHON_VERSION` for both services in `render.yaml`. The tests run on the same version. It is
raised with the packages, by hand, and never left on a version that has a newer security release.

## Runtime (`requirements.txt`)

| Package | Version | Why it is needed | Source |
|---|---|---|---|
| fastapi | 0.168.1 | The web framework: routes, middleware, JSON responses. | PyPI `fastapi` (github.com/fastapi/fastapi) |
| uvicorn | 0.58.0 | The ASGI server Render starts. | PyPI `uvicorn` (github.com/encode/uvicorn) |
| Jinja2 | 3.1.6 | Renders the page; autoescape keeps Drive text from becoming HTML. | PyPI `Jinja2` (github.com/pallets/jinja) |
| google-auth | 2.63.7 | Signs in to Google as the service account (read-only metadata scope). | PyPI `google-auth` (github.com/googleapis/google-cloud-python, folder `packages/google-auth`) |
| requests | 2.34.2 | The HTTP transport google-auth uses for the Drive `files.list` calls. | PyPI `requests` (github.com/psf/requests) |

These five pull in 21 more packages (starlette, pydantic, pydantic-core, cryptography, cffi, urllib3,
h11, anyio, certifi, idna, charset-normalizer, click, MarkupSafe, pyasn1, pyasn1-modules, pycparser,
opentelemetry-api, typing-extensions, typing-inspection, annotated-types, annotated-doc). All 26 are
pinned, with the sha256 of every file, in `requirements.lock`, which is what the build installs
(`pip install --require-hashes -r requirements.lock`). None of them reaches the browser; what does is below.

## The waiting time

A version is not used until it has been out for a while, because a harmful release is often found in its first days. How long
is the setting `PACKAGE_WAIT_DAYS`, a whole number of days from 0 to 90, **7 by default** (decided by the operator on
2026-12-30). `tools/lock.py` and `tools/toolbox.py` both follow it. **The team may raise the number; only the operator lowers it.**
Below 7 both print a warning. The third line of each lock file says how many days everything in it had been out, and a
test fails when that is less than 7.

- `tools/lock.py` takes the newest version that is old enough, and says which one it held back, until when, and what it
  took instead. The age is that of the newest file of the release on PyPI, by PyPI's own clock; when this computer's
  clock is more than a day away from it, the tool stops.
- What is locked stays locked, with the same hashes. A file that was added to it later is left out until it is old enough.
  The tool stops rather than go below a locked version, when a locked file is gone from PyPI, and when only a
  pre-release is left; a version named in one of the two short files is taken as named.
- Only ready-made packages (wheels) are looked at: a source package would run its own code to say what it needs.
- A version that is named in one of the two short files and is too new stops it: no older one is taken in silence.
- Every run also asks OSV (osv.dev) about everything it would lock, and stops when a version is listed as malicious
  (`MAL-...`), however long it has been out.
- **Held back now:** `annotated-types` stays at 0.8.0 (2026-07-23). 0.9.0 was published on 2026-12-28 and waits until
  2027-01-04. `anyio` stays at 4.16.0; 4.17.0 waits until 2027-01-05.

**An urgent security fix** may be used sooner, one version of one package at a time:
`python tools/lock.py --urgent some-package==1.2.3 GHSA-xxxx-xxxx-xxxx`.

- It is an exception inside rule 9: the vulnerability researcher confirms it, and it is named in the report to the operator.
- The tool asks OSV (osv.dev), at every run until the waiting time is over. The number has to be listed for the version
  that was locked before, which the row keeps under "Instead of", and not for the new one. When OSV lists anything else
  for the new one that the old one does not have, or lists it as malicious, the tool stops. Without a clear answer it stops too.
- When a version that has been out long enough is free of the advisory as well, there is no exception: that one is taken, or
  named, when one of the two short files names a version. When the tool cannot find that out, it stops.
- Such a run asks more questions, and may take half a minute.
- It is printed each time and written in the table below. A row that cannot be read stops the tool: it stands in the table and has
  both versions, the advisory number and a real date. A row in a block of code does not count, and a document with HTML, a comment or
  an indented block of code is refused, because those can hide a row.
- For a tool of `team/toolbox.md` the row is written by hand, with the tool's id. That command works offline, so there only
  the researcher confirms the number.
- There is no switch that turns the waiting off for everything, other than the number itself.

## Used before the waiting time was over

Only security fixes, each with its advisory. An empty table means none.

| Package | Version | Instead of | Advisory | Written on |
|---|---|---|---|---|

## Vendored for the browser (`app/static/vendor/`)

One library is served to the browser, by this service only, for the `/office` page. It is not
installed by any package manager: one file was taken out of the published package and committed.

| | |
|---|---|
| Package | `three` (three.js), version **0.170.0**, licence MIT (`app/static/vendor/LICENSE.three.txt`) |
| Why | Draws the 3D office with WebGL. Only the core is used: no add-ons, loaders, controls or fonts. |
| Source | The npm registry, https://registry.npmjs.org/three/-/three-0.170.0.tgz (repository: github.com/mrdoob/three.js) |
| File kept | `build/three.module.min.js` from that package, unchanged, as `app/static/vendor/three.module.min.js` (691,648 bytes) |
| sha256 of the file | `08fd7545d13d2c7fb65ab691530a802dafefd638596501854f267d0fb13c39e7` (checked by `tests/test_office.py`) |
| sha256 of the licence | `4c40a1ef62450b857c3b2aaf294936304cd552d965fbcd9d32d4c5bcf4ba4454` |

Why 0.170.0 and not the newest: from 0.171 the module build is split into two files; 0.170.0 is the
last release whose `three.module.min.js` is one self-contained file, which is what the spec asks for.

Checks done by the developer (2026-12-29), to be repeated by the reviewer:
- Integrity: the downloaded package's sha512 was computed locally and equals the `dist.integrity`
  value the registry publishes for 0.170.0.
- Name and maintainers: the exact name `three`; the registry lists its maintainers as the project's
  own two (`mrdoob`, `mugen87`), and the repository is the project's.
- Known vulnerabilities: the registry's advisory query for `three` 0.170.0 returned none.
- Install scripts: none are run, because nothing is installed; the package's scripts are build and
  test commands only and it has no dependencies.
- The file has no `import` of anything else, and the page's CSP (`script-src 'self'`) would block
  any load from another host.
- Not done: reading the library's source.

## Vendored for the tests (`tests/browser/vendor/`)

| | |
|---|---|
| Package | `axe-core`, version **4.14.1**, licence MPL-2.0 (`tests/browser/vendor/LICENSE.axe.txt`) |
| Why | Finds accessibility faults a machine can find, on every page and state, in every test run (`tests/test_axe_browser.py`). It is never served: nothing in `app/` knows it. |
| Source | The npm registry, https://registry.npmjs.org/axe-core/-/axe-core-4.14.1.tgz (repository: github.com/dequelabs/axe-core) |
| Files kept | `axe.min.js`, `LICENSE` (as `LICENSE.axe.txt`) and `LICENSE-3RD-PARTY.txt` (as `LICENSE-3RD-PARTY.axe.txt`: the licences of what is built into the file), unchanged |
| sha256 of the three files | in `tests/test_no_private_data.py` (`VENDORED`), which fails when a byte differs. A missing file fails the test; it is never skipped. |

## Drawn for this project

The accessibility button's icon (`app/templates/a11y_button.html`, inline SVG) and the large cursor
(`app/static/cursor.png`) were drawn here; nothing was copied for them.

## Development only (`requirements-dev.txt`)

| Package | Version | Why it is needed | Source |
|---|---|---|---|
| pytest | 9.2.0 | Runs the automated tests. | PyPI `pytest` (github.com/pytest-dev/pytest) |
| httpx | 0.29.0 | Needed by Starlette's `TestClient`, which the tests use to call the app in memory. | PyPI `httpx` (github.com/encode/httpx) |

The browser tests do not add a Python package: they call the `playwright` package for Node that is
already on the machine (`tests/browser/run.js`), and are skipped where it is missing.

### Test-only browsers (never shipped, not a dependency of the service)

| Tool | Version | Why it is needed | Source |
|---|---|---|---|
| Playwright for Node | 1.63.0 (pinned in `tests/test_browser.py`) | Drives the browsers in the browser tests. | npm `playwright` (github.com/microsoft/playwright), licence Apache-2.0 |
| Chromium (Playwright's build) | build 1243, the one that Playwright 1.63.0 installs | First engine of the browser tests. | Playwright's own download host, by `npx playwright install chromium` |
| WebKit (Playwright's build) | build 2359, the one that Playwright 1.63.0 installs | Second engine of the browser tests: WebKit is the engine of every browser on an iPhone, and the office was first tried by its operator on one (rule 14). Approved by the operator and installed by the manager on 2026-12-29. | Playwright's own download host, by `npx playwright install webkit` |

The machine that runs the tests today does not have all of this as it was published. Marker files there say that its
provider modified, for use on that machine only: `chrome-headless-shell` and the full Chromium's `chrome`, each with its
`libvk_swiftshader.so`; `libswscale` or the program that contains it, in Playwright's `ffmpeg` folder; and, in the
`playwright-core` package, `index.js`, `coreBundle.js` and `utilsBundle.js` (the copy that belongs to Playwright for Python also has a
modified `node`; the tests do not use that copy). WebKit's folder has no such marker. So a result there is evidence about
those builds; `npx playwright install chromium` on another machine gives the published one.

Both browsers are tools on the test machine. Nothing of them is in this repository, in the service's
requirements or on the server. Playwright's WebKit is a build of the WebKit engine for Linux; it is
not Safari and not iOS, so it is evidence about the engine, not about a particular phone.

## On GitHub's machines (`docs/parallel-tests.md`)

There Playwright is not installed by a package manager: its two npm packages are
downloaded and compared with `tests/browser/playwright.sha512`, whose values equal the registry's own, and they have no
install scripts. Playwright then downloads the browsers itself, by build number and not by hash, and installs the system
libraries and letters they need from Ubuntu's own packages. Python is fixed by its version, not by hash:
`actions/setup-python` takes it from GitHub's own builds.

The workflow (`.github/workflows/tests.yml`) uses four actions. All are GitHub's own, pinned to the full commit id of the version. None of them is given a secret of ours; they get GitHub's own token for the job, which may only read this public repository.

| Action | Version | Licence | Why it is needed |
|---|---|---|---|
| `actions/checkout` | 7.0.1 | MIT | Takes the commit from the repository. |
| `actions/setup-python` | 7.1.0 | MIT | Installs the Python the tests run on. |
| `actions/upload-artifact` | 7.0.2 | MIT | Hands each job's results to the last one. |
| `actions/download-artifact` | 8.0.2 | MIT | Collects them there. |

## The Android emulator (`docs/android.md`), only when asked for

Two files that GitHub's machine downloads for a run and that are deleted with it. The operator accepted the terms on 2026-12-30, for this
use only; the vulnerability researcher's check (rule 9) is in `team/toolbox.md`, under `android-emulator`. Their names and checksums stand in `tests/android/machine.env` only.

| What | Published | Source | Licence |
|---|---|---|---|
| Android Emulator 37.3.10, the stable release | 2026-11-19 | Google, https://dl.google.com/android/repository/ | Android SDK licence (`android-sdk-license`) |
| Android 16 with the Play mark, revision 7, with Google Chrome in it | 2025-08-05 | the same | the same; Chrome and Google's apps have Google's own terms |

- Every download is compared with our size and SHA-256. Those are of the files of the first run, after they had been compared with the size and the
  SHA-1 in Google's own index, the only checksum it gives. `terms.py` still compares the index with the two SHA-1.
- No outside action and no `sdkmanager`: that would install the newest version, whatever it is, and accept licences by a switch.
- `adb` is on GitHub's machine already. The code that speaks to it and to Chrome is ours and uses the standard library only.
- The index has no dates; the vulnerability researcher found the two above. Both had been out for longer than `PACKAGE_WAIT_DAYS`.

## Checks done by the developer (2026-12-29), to be repeated by the reviewer

- Names: each name was copied from an already reviewed pinned list, not typed from memory (typosquatting).
- Known vulnerabilities: `pip-audit -r requirements-dev.txt` (pip-audit installed in a throwaway
  virtualenv outside the project) answered "No known vulnerabilities found" for the pinned set and
  everything it pulls in.
- Pinning: every direct and indirect package is pinned with hashes in `requirements.lock` and
  `requirements-dev.lock` (generated by `tools/lock.py`; see README, "Update the packages"). An install
  from the lock into an empty virtualenv with `--require-hashes` succeeded.
- Not done by the developer: reading the source or the install scripts of the packages. The reviewer
  found that every runtime package installs from a wheel, so no install script runs.

Note: Starlette's `TestClient` prints a deprecation notice about `httpx` (it suggests `httpx2`). It is
silenced in `pytest.ini`; switching packages would be a new package and needs its own check.
