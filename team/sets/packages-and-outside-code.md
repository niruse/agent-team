# Packages and outside code

**Applies when** a package, a library, a copied file, a workflow action or an outside tool is added, changed or fetched.

- **Builds:** `ai-specialist`, `backend-developer`, `devops`, `frontend-developer`, `integrations-specialist`
- **Checks:** `code-reviewers`, `qa-tester`, `security-defender`, `vulnerability-researcher`
- **Reads:** `architect`, `legal-advisor`
- **Words:** `pip install`, `npm install`, `uses:`, `curl`, `wget`, `<script src`, `https://`, `http://`, `import(`

## Questions

1. **Is every new or changed package, copied file and workflow action pinned by its hash or full commit?** *Why:* other people's
   code runs with our rights, and a name can get new content. *How:* find its line in the lock file or the workflow. *From:* rule
   9; threat 15.
2. **Did each new version wait `PACKAGE_WAIT_DAYS`, or is its advisory written down and confirmed?** *Why:* a bad version is
   usually found in its first days. *How:* compare its date with today. *From:* rule 9.
3. **Was the advisory list asked today about every pinned version, and does the report say so?** *Why:* a version that was good
   last month has a known hole today. *How:* ask it, and write the day into the report. *From:*
   `team/roles/vulnerability-researcher.md`, "affected by a new vulnerability".
4. **Is nothing fetched from an address that was not there before?** *Why:* a new address is a new party that is trusted. *How:*
   compare the hosts that the build and the tests reach with the last release. *From:* new here.
5. **Does it run no script when it is installed, and is its name not a look-alike?** *Why:* both are how bad packages get in.
   *How:* read what the install does; compare the name letter by letter. *From:* rule 9.
6. **May we use it under its licence, and is the credit that it asks for there?** *Why:* a credit that is owed is never saved on.
   *How:* read the licence; find the credit in the repository. *From:* skill `before-you-build`.

## In this repository

- **Files:** `requirements*`, `tools/lock.py`, `tools/package_wait.py`, `tools/toolbox.py`, `team/toolbox.md`, `docs/packages.md`, `app/static/vendor/*`, `tests/browser/vendor/*`, `tests/browser/playwright.sha512`, `tests/android/machine.env`, `tests/android/emulator.sh`, `tests/android/terms.py`, `.github/workflows/*`
- **Light:** `tests/test_package_wait.py -k lock`
- **Light:** `tests/test_toolbox.py`
- **Light:** `tests/test_no_private_data.py -k 'lock_files or vendored'`
