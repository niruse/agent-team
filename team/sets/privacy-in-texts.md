# Privacy in texts

**Applies when** a sentence says what is kept, sent or logged, or something about a person is written anywhere, a commit message included.

- **Builds:** `backend-developer`, `community-manager`, `content-writer`, `data-analyst`, `data-engineer`, `documentation-writer`, `frontend-developer`, `librarian`, `monitoring-specialist`, `prompt-writer`, `sales`, `support`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `legal-advisor`, `qa-tester`, `security-defender`
- **Reads:** `advertising-specialist`, `business-analyst`, `finance-officer`, `manager`, `marketing`, `trainer`
- **Words:** `cookie`, `Set-Cookie`, `analytics`, `privacy`, `sendBeacon`

## Questions

1. **Was what each sentence about data claims tried first, and the sentence written afterwards?** *Why:* from memory one describes
   the plan. *How:* look at what the server receives, the log says and the browser keeps. *From:* skill `privacy-in-texts`, 1.
2. **Does "never", "nothing" or "only" have a test behind it?** *Why:* one exception makes the sentence untrue. *How:* name the
   test, or name the exception. *From:* skill `privacy-in-texts`, 4.
3. **Does it say what was wrong with the thing, and nothing about the person who met it?** *Why:* a remark about a body or a
   family is private, also without a name. *How:* read every reason, in files and in commits. *From:* skill `privacy-in-texts`, 9.
4. **Is nobody quoted word for word?** *Why:* a quote can be found again, and a test branch is public too. *How:* search the
   change for quotation marks. *From:* skill `privacy-in-texts`, 10.
5. **Is no name, address, key or host in the change or its history?** *Why:* what was committed once stays visible after it is
   deleted. *How:* run the scan with the private list, on the exact commit. *From:* rule 13.

## In this repository

- **Files:** `*.md`, `LICENSE`
- **Light:** `tests/test_no_private_data.py`
- **Light:** `tests/test_search.py -k is_not_logged`
- **Browser:** `tests/test_a11y_browser.py -k 'causes_no_request or asks_for_the_same or carries_no_choice'`
