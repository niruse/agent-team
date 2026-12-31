# Settings and what is kept

**Applies when** a number, a limit, a switch or a choice is added, or something is stored in the browser, in a file or in a database.

- **Builds:** `backend-developer`, `cloud-specialist`, `database-specialist`, `devops`, `frontend-developer`, `game-developer`, `mobile-developer`, `storage-specialist`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `qa-tester`, `security-defender`
- **Reads:** `architect`, `data-analyst`, `finance-officer`, `product-manager`, `requirements-interviewer`
- **Words:** `localStorage`, `sessionStorage`, `IndexedDB`, `environ`, `FEATURE_`, `getenv`, `type="checkbox"`, `role="switch"`, `setting`

## Questions

1. **Can it be switched off, and does everything else still work then?** *Why:* the way back has to be one action. *How:* switch
   it off and use the rest. *From:* rule 1.
2. **Is every number that somebody may want to change a setting with a default and a range, in one place?** *Why:* the first
   number is a guess. *How:* change it there and nowhere else; then try a value that is not one. *From:* skill
   `screens-and-controls`, 13.
3. **Is an old, broken or blocked kept value harmless?** *Why:* what was kept last year is outside input too. *How:* put nonsense
   in the store, then block the store. *From:* rule 8.
4. **Does one press undo the choice, and does the choice outlive a reload?** *Why:* a setting nobody can undo is a trap. *How:*
   choose, reload, reset. *From:* checklist M8.
5. **Can nobody outside see what was chosen?** *Why:* a choice can say something about a person's body. *How:* compare the
   requests with and without it, at the server. *From:* skill `privacy-in-texts`, 6.
6. **Can stored data be brought back from a copy?** *Why:* a copy that was never read back may be empty. *How:* restore one into a
   test environment. *From:* rule 6.
7. **Does the version before this one still read what this one stores?** *Why:* a rollback meets the new data. *How:* run the last
   version on the new data. *From:* rule 6.
8. **Does a new default leave those who use it already as they were?** *Why:* nobody expects an update to change what they had
   chosen, or never chose. *How:* update from the last version with settings untouched, and with each one set. *From:* rule 3.

## In this repository

- **Files:** `app/config.py`, `render.yaml`, `.env.example`
- **Light:** `tests/test_config.py`
- **Light:** `tests/test_readme.py`
- **Light:** `tests/test_app.py -k feature`
- **Browser:** `tests/test_a11y_browser.py -k 'undone_by_reset or blocked_storage or takes_the_latest'`
- **Browser:** `tests/test_clear_view_browser.py -k 'journey_making_it_mine or a_switch_is_turned_off'`
