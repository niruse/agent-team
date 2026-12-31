# Server addresses and limits

**Applies when** an address, a sign-in, a header, a limit, a network or a server changes.

**Every "How" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on real data: that waits for the operator.**

- **Builds:** `backend-developer`, `cloud-specialist`, `devops`, `infrastructure-specialist`, `integrations-specialist`, `network-specialist`, `sysadmin`
- **Checks:** `code-reviewers`, `incident-responder`, `monitoring-specialist`, `penetration-tester`, `performance-tester`, `qa-tester`, `security-defender`
- **Reads:** `architect`, `mobile-developer`
- **Words:** `api_route`, `rate_limit`, `Cache-Control`, `Content-Security-Policy`, `redirect`, `status_code`, `Authorization`, `fetch(`

## Questions

1. **Does the new address have the same sign-in, limits, headers and host check as the others?** *Why:* the forgotten one is the
   way in. *How:* ask without access, with wrong access, too often, from another host. *From:* threat 14.
2. **Is a wrong method, path or overlong question given a short answer, without details?** *Why:* an error text tells how it is
   built. *How:* ask for each; read the whole answer. *From:* rule 8.
3. **Does an outside service that is slow or gone leave the page standing?** *Why:* waiting is an outage. *How:* make it slow,
   dead, broken. *From:* new here.
4. **Is one visitor unable to use up what belongs to the others?** *Why:* a shared limit locks all out. *How:* flood from one
   address, visit from another. *From:* `README.md`, "CLIENT_IP_HEADER".
5. **Is the request that costs the most measured and inside its limit?** *Why:* a few hold up everybody. *How:* measure the
   processor time of the worst input let through against the written limit (none: write one first), times the requests one address
   may make a minute. Try many short words, and signs that unfold. *From:* `docs/search.md`, "counted after unfolding"; new here.
6. **Does the address show or confirm nothing that the page hides?** *Why:* an answer can tell that something exists. *How:* ask
   without the right, for what exists and what not. *From:* threat 14.
7. **Does a secret stay out of the code, the address, the page and the commit?** *Why:* others read all four. *How:* search all
   four after a sign-in. *From:* rule 7.

## In this repository

- **Files:** `app/main.py`, `app/security.py`, `app/store.py`, `app/search.py`, `app/view.py`, `app/static/search.js`, and, if there is one, `Dockerfile`
- **Light:** `tests/test_search.py -k 'more_than_eight_words or counts_for_the_rate_limit'`
- **Light:** `tests/test_app.py -k 'token or rate or limiter or headers or unknown_paths or overlong'`
- **Light:** `tests/test_front.py -k 'closed or proxy or strange_host'`
