# Packages

Every package is pinned to an exact version. The versions are ones the team already runs in production
in another service, so nothing here is new to its deployments. All come from PyPI (https://pypi.org),
installed by exact name.

A package enters only after the security check of rule 9 (source, known vulnerabilities, install
scripts, typosquatting). The developer does not approve their own additions: the tester re-checks this list.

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
(`pip install --require-hashes -r requirements.lock`). No front-end libraries are used at all.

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
| File kept | `axe.min.js` from that package, unchanged |
| sha256 of the file and the licence | in `tests/test_no_private_data.py` (`VENDORED`), which fails when a byte differs. A missing file fails the test; it is never skipped. |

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
| Playwright for Node | 1.63.0 (pinned in `tests/test_browser.py`) | Drives the browsers in the browser tests. | npm `playwright` (github.com/microsoft/playwright) |
| Chromium (Playwright's build) | build 1243, the one that Playwright 1.63.0 installs | First engine of the browser tests. | Playwright's own download host, by `npx playwright install chromium` |
| WebKit (Playwright's build) | build 2359, the one that Playwright 1.63.0 installs | Second engine of the browser tests: WebKit is the engine of every browser on an iPhone, and the office was first tried by its operator on one (rule 14). Approved by the operator and installed by the manager on 2026-12-29. | Playwright's own download host, by `npx playwright install webkit` |

Both browsers are tools on the test machine. Nothing of them is in this repository, in the service's
requirements or on the server. Playwright's WebKit is a build of the WebKit engine for Linux; it is
not Safari and not iOS, so it is evidence about the engine, not about a particular phone.

## On GitHub's machines (`docs/parallel-tests.md`)

There Playwright is not installed by a package manager: its two npm packages are
downloaded and compared with `tests/browser/playwright.sha512`, whose values equal the registry's own, and they have no
install scripts. Playwright then downloads the browsers itself, by build number and not by hash, and installs the system
libraries and letters they need from Ubuntu's own packages.

The workflow (`.github/workflows/tests.yml`) uses four actions. All are GitHub's own, pinned to the full commit id of the version. None of them is given a secret.

| Action | Version | Why it is needed |
|---|---|---|
| `actions/checkout` | 7.0.1 | Takes the commit from the repository. |
| `actions/setup-python` | 7.1.0 | Installs the Python the tests run on. |
| `actions/upload-artifact` | 7.0.2 | Hands each job's results to the last one. |
| `actions/download-artifact` | 8.0.2 | Collects them there. |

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
