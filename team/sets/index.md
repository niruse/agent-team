# Sets of checks

One page for each kind of change: the questions that were learned from a mistake, each with its reason, how to check it and where it
comes from, and the tests that hold it here. A skill says how to do the work; a set says what to ask when it is done.

- **Before handing over,** the builder runs `python3 tools/which_checks.py`. It reads what changed and prints the sets, the questions,
  the quick tests to run first and who looks: one line for each question, and with `--how` also how each is checked. With `--role <id>`
  it prints one role's part.
- **Answer each question** with yes, no or "does not apply" and the reason. **Yes is always the good answer.** A question with "and"
  is a no when either part is. A "no" goes back to the work. What was not checked is written down (rule 16 of `team/rules.md`).
- **A question is turned round until yes is good.** Not "Can one visitor use up what belongs to the others?" but "Is one visitor unable
  to ...?". Not "Does a held key do more than a pressed one?" but "Does a held key do only what holding is meant to do?".
- **Every "How" is done on a copy that you started yourself, with made-up data. Never on a live site, on somebody else's service or on
  real data: that waits for the operator.** The one exception is the plain look at the public page as a visitor after a release (`team/runbook.md`, step 10): nothing is typed in, signed in, loaded or repeated there.
  The tool prints both sentences every time.
- **A test that came from outside is read before it is run.** The tool names the tests of a change; it does not know who wrote them.
- **It is a quick look and takes nobody's place:** the full run, the reviews and the rules are as before. Anything a visitor sees also
  goes through `team/checklists/accessibility-and-privacy.md`; the sets do not repeat it.
- **A new lesson becomes a question here,** or a test, or both. Taking a question out, or making it weaker, is a change to a check and
  goes the way `team/rules.md` says ("Stop for the operator's approval").
- In another project take `team/` and `tools/which_checks.py` along. The last part of each page ("In this repository": the files, the
  tests, what is done by hand) is this project's own, and is the part that another project writes anew.

A page has at most 400 words and eight questions. When it is full, a new question takes the place of the weakest one, by the same way.

- **Builds:** who makes such a change, and answers the questions before handing over. **Checks:** who answers them again for somebody
  else's change, and never for their own. **Reads:** who decides or writes about such things and should know what will be asked.
- **Words** are looked for in the changed lines of programs, styles and templates, not in documents, tests or tables of data.
- **Tables of words** of this repository, in which no word is looked for (whole names, no `*`): `app/team.py`, `app/strings.py`
- **Needs the code** names the questions whose "How" reads the code; a role that checks by using the thing is told so.
- **From** says where a question comes from: `rule 8` is in `team/rules.md`, `threat 11` in `team/threat-checklist.md`, `checklist A12` in
  `team/checklists/accessibility-and-privacy.md`, a skill in `team/skills/<name>/SKILL.md` with the number of its point, a document
  with the number of its point or with words that stand in it, and `lesson 2026-12-29 Frontend, "A 3D space"` is the one line of
  `team/lessons.md` with that day and field that has those words. `new here` means that no rule, skill or lesson of the team says it yet.
- **See also** names a question of another page that is not repeated here. **Here too** is a habit of this repository only.

The roles stand in the pages; the tables below and the line in each role's file are written by `python3 tools/which_checks.py --write`.

<!-- written by tools/which_checks.py --write -->

| Set | Applies when |
|---|---|
| [Server addresses and limits](addresses-and-limits.md) | an address, a sign-in, a header, a limit, a network or a server changes. |
| [Controls and touch](controls-and-touch.md) | a button, a gesture, a sheet, a menu or a form is added, moved or covered. |
| [Files and data from outside](files-from-outside.md) | something written elsewhere is read: a file, a record, an answer of another service, a page, a model's text, a device's state. |
| [Keys held and flashing](keys-and-flashing.md) | a key or a button does something, or a large part of the picture changes from light to dark. |
| [Movement of a view](movement.md) | a picture, a page or a scene moves, slides, turns, scrolls by itself or changes speed. |
| [Names and labels](names-and-labels.md) | a name, a tag, a sign, a count or a badge is shown, moved, cut or left out. |
| [Packages and outside code](packages-and-outside-code.md) | a package, a library, a copied file, a workflow action or an outside tool is added, changed or fetched. |
| [Privacy in texts](privacy-in-texts.md) | a sentence says what is kept, sent or logged, something about a person is written anywhere (a commit message too), or somebody's file is kept. |
| [Releases](releases.md) | a version goes out, or the way it is built, checked, deployed, watched or brought back changes. |
| [Roles and team texts](roles-and-team-texts.md) | a role, a rule, a skill, a set, a checklist, a brief or another text that an agent works by is added or changed. |
| [Settings and what is kept](settings-and-kept.md) | a number, a limit, a switch or a choice is added, or something is stored in the browser, in a file or in a database. |
| [Sharpness and drawn pictures](sharpness.md) | something is drawn by the program (a canvas, 3D, a chart, a map), or the quality of a picture changes while it is shown. |
| [Tests](tests.md) | an automated test is written, changed, repaired or reviewed. |
| [Texts and languages](texts-and-languages.md) | a word that somebody reads or hears is added, changed or moved, or a page is laid out from right to left. |

| Role | Builds with | Checks with | Reads |
|---|---|---|---|
| `accessibility-and-privacy` | – | `controls-and-touch`, `keys-and-flashing`, `movement`, `names-and-labels`, `privacy-in-texts`, `settings-and-kept`, `texts-and-languages` | – |
| `advertising-specialist` | – | – | `privacy-in-texts`, `texts-and-languages` |
| `ai-specialist` | `files-from-outside`, `packages-and-outside-code`, `roles-and-team-texts` | – | – |
| `architect` | – | – | `addresses-and-limits`, `packages-and-outside-code`, `roles-and-team-texts`, `settings-and-kept` |
| `backend-developer` | `addresses-and-limits`, `files-from-outside`, `packages-and-outside-code`, `privacy-in-texts`, `settings-and-kept`, `tests`, `texts-and-languages` | – | – |
| `brand-designer` | `sharpness` | – | `texts-and-languages` |
| `business-analyst` | – | – | `controls-and-touch`, `names-and-labels`, `privacy-in-texts` |
| `cloud-specialist` | `addresses-and-limits`, `releases`, `settings-and-kept` | – | – |
| `code-reviewers` | – | `addresses-and-limits`, `controls-and-touch`, `files-from-outside`, `keys-and-flashing`, `movement`, `names-and-labels`, `packages-and-outside-code`, `privacy-in-texts`, `releases`, `roles-and-team-texts`, `settings-and-kept`, `sharpness`, `tests`, `texts-and-languages` | – |
| `community-manager` | `privacy-in-texts` | – | `roles-and-team-texts`, `texts-and-languages` |
| `content-writer` | `privacy-in-texts`, `texts-and-languages` | – | – |
| `data-analyst` | `privacy-in-texts` | – | `files-from-outside`, `settings-and-kept` |
| `data-engineer` | `files-from-outside`, `privacy-in-texts`, `tests` | – | – |
| `database-specialist` | `files-from-outside`, `settings-and-kept` | – | – |
| `devops` | `addresses-and-limits`, `packages-and-outside-code`, `releases`, `settings-and-kept` | – | – |
| `documentation-writer` | `privacy-in-texts`, `roles-and-team-texts`, `texts-and-languages` | `releases` | – |
| `expert-advisor` | `roles-and-team-texts` | – | – |
| `finance-officer` | – | – | `privacy-in-texts`, `releases`, `roles-and-team-texts`, `settings-and-kept` |
| `frontend-developer` | `controls-and-touch`, `keys-and-flashing`, `movement`, `names-and-labels`, `packages-and-outside-code`, `privacy-in-texts`, `settings-and-kept`, `sharpness`, `tests`, `texts-and-languages` | – | – |
| `game-designer` | `controls-and-touch`, `movement` | – | – |
| `game-developer` | `controls-and-touch`, `keys-and-flashing`, `movement`, `names-and-labels`, `settings-and-kept`, `sharpness`, `tests` | – | – |
| `game-tester` | – | `controls-and-touch`, `keys-and-flashing`, `movement`, `releases`, `sharpness` | – |
| `hr-manager` | `roles-and-team-texts` | – | `names-and-labels` |
| `incident-responder` | – | `addresses-and-limits`, `releases` | – |
| `infrastructure-specialist` | `addresses-and-limits`, `releases` | – | – |
| `integrations-specialist` | `addresses-and-limits`, `files-from-outside`, `packages-and-outside-code` | – | – |
| `legal-advisor` | – | `privacy-in-texts` | `packages-and-outside-code`, `roles-and-team-texts` |
| `librarian` | `privacy-in-texts`, `roles-and-team-texts` | – | `files-from-outside` |
| `manager` | `releases`, `roles-and-team-texts` | – | `privacy-in-texts` |
| `marketing` | – | – | `privacy-in-texts`, `releases`, `texts-and-languages` |
| `mobile-developer` | `controls-and-touch`, `movement`, `names-and-labels`, `settings-and-kept`, `tests`, `texts-and-languages` | – | `addresses-and-limits` |
| `mobile-tester` | – | `controls-and-touch`, `movement`, `names-and-labels`, `releases`, `sharpness` | – |
| `monitoring-specialist` | `privacy-in-texts` | `addresses-and-limits`, `releases` | – |
| `network-specialist` | `addresses-and-limits` | – | – |
| `parallel-coordinator` | `releases`, `roles-and-team-texts` | – | – |
| `penetration-tester` | – | `addresses-and-limits`, `files-from-outside` | – |
| `performance-tester` | – | `addresses-and-limits`, `movement`, `names-and-labels`, `releases`, `sharpness` | – |
| `product-manager` | – | – | `names-and-labels`, `releases`, `roles-and-team-texts`, `settings-and-kept`, `texts-and-languages` |
| `prompt-writer` | `privacy-in-texts`, `roles-and-team-texts` | – | – |
| `qa-tester` | – | `addresses-and-limits`, `controls-and-touch`, `files-from-outside`, `keys-and-flashing`, `movement`, `names-and-labels`, `packages-and-outside-code`, `privacy-in-texts`, `releases`, `roles-and-team-texts`, `settings-and-kept`, `sharpness`, `tests`, `texts-and-languages` | – |
| `release-manager` | `releases` | – | – |
| `requirements-interviewer` | – | – | `roles-and-team-texts`, `settings-and-kept` |
| `reverse-engineer` | `files-from-outside` | – | – |
| `sales` | `privacy-in-texts` | – | `texts-and-languages` |
| `security-defender` | – | `addresses-and-limits`, `files-from-outside`, `packages-and-outside-code`, `privacy-in-texts`, `releases`, `roles-and-team-texts`, `settings-and-kept` | – |
| `smart-home-specialist` | `controls-and-touch`, `files-from-outside` | – | – |
| `sound-designer` | `texts-and-languages` | – | `keys-and-flashing` |
| `storage-specialist` | `files-from-outside`, `settings-and-kept` | – | – |
| `support` | `privacy-in-texts`, `texts-and-languages` | – | `releases` |
| `sysadmin` | `addresses-and-limits`, `releases` | – | – |
| `trainer` | `texts-and-languages` | – | `privacy-in-texts`, `roles-and-team-texts` |
| `translator` | – | `names-and-labels`, `texts-and-languages` | – |
| `ui-ux-designer` | `controls-and-touch`, `movement`, `names-and-labels` | – | `keys-and-flashing` |
| `usability-tester` | – | `controls-and-touch`, `keys-and-flashing`, `movement`, `names-and-labels`, `releases`, `sharpness`, `texts-and-languages` | – |
| `video-maker` | `keys-and-flashing`, `movement`, `sharpness` | – | `releases`, `texts-and-languages` |
| `vulnerability-researcher` | – | `files-from-outside`, `packages-and-outside-code` | – |

<!-- end -->
