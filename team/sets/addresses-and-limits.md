# Server addresses and limits

**Applies when** an address, a sign-in, a header, a limit, a network or a server is added or changed.

**Every "How" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on real data: that waits for the operator.**

- **Builds:** `backend-developer`, `cloud-specialist`, `devops`, `infrastructure-specialist`, `integrations-specialist`, `network-specialist`, `sysadmin`
- **Checks:** `code-reviewers`, `incident-responder`, `monitoring-specialist`, `penetration-tester`, `performance-tester`, `qa-tester`, `security-defender`
- **Reads:** `architect`, `mobile-developer`
- **Words:** `api_route`, `rate_limit`, `Cache-Control`, `Content-Security-Policy`, `redirect`, `status_code`, `Authorization`, `fetch(`

## Questions

1. **Does the new address have the same sign-in, limits, headers and host check as the others?** *Why:* the one that was forgotten
   is the way in. *How:* ask it without access, with wrong access, too often and from another host. *From:* threat 14.
2. **Is a wrong method, a wrong path and an overlong question answered shortly, without details?** *Why:* an error text tells an
   attacker how it is built. *How:* ask for each and read the whole answer. *From:* rule 8.
3. **Does an outside service that is slow or gone leave the page standing?** *Why:* waiting for it is an outage too. *How:* make
   it slow, then dead, then broken. *From:* threat 11.
4. **Is every failure in the log once, with no secret and no flood?** *Why:* a log nobody can read hides the one line that
   matters. *How:* repeat the fault a hundred times and read the log. *From:* checklist P4.
5. **Is one visitor unable to use up what belongs to the others?** *Why:* a limit that all share locks everybody out. *How:* flood
   from one address and visit from another. *From:* `README.md`, "VIEW_TOKEN".
6. **Is the dearest request, with the longest input, measured and inside its limit?** *Why:* a few of them hold up everybody.
   *How:* measure the processor time of the worst text that is let through. *From:* rule 8.
7. **If a call gives no answer, do we look before trying again?** *Why:* the first one may have worked. *How:* cut the connection
   after sending. *From:* threat 11.

## In this repository

- **Files:** `app/main.py`, `app/security.py`, `app/store.py`, `app/search.py`, `app/view.py`, `app/static/search.js`, `Dockerfile`
- **Light:** `tests/test_search.py -k 'more_than_eight_words or counts_for_the_rate_limit'`
- **Light:** `tests/test_app.py -k 'token or rate or limiter or headers or unknown_paths or overlong'`
- **Light:** `tests/test_front.py -k 'closed or proxy or strange_host'`
