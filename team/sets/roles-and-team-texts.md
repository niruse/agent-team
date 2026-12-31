# Roles and team texts

**Applies when** a role, a rule, a skill, a set, a checklist, a brief or another text that an agent works by is added or changed.

- **Builds:** `ai-specialist`, `documentation-writer`, `expert-advisor`, `hr-manager`, `librarian`, `manager`, `parallel-coordinator`, `prompt-writer`
- **Checks:** `code-reviewers`, `qa-tester`, `security-defender`
- **Reads:** `architect`, `community-manager`, `finance-officer`, `legal-advisor`, `product-manager`, `requirements-interviewer`, `trainer`
- **Words:** none
- **See also:** `privacy-in-texts`, 5: no private word in it

## Questions

1. **Does it permit nothing new, and loosen no check?** *Why:* every agent reads these texts as orders. *How:* read the change as
   somebody who wants to get around it. *From:* `team/rules.md`, "Only the operator changes the rules".
2. **Does it stand in one place, with pointers from the others?** *Why:* of two copies one is soon wrong. *How:* search for the
   same sentence elsewhere. *From:* `team/README.md`, "does not repeat them".
3. **Is it short enough to be read, with a reason and a way to check each line?** *Why:* a page nobody reads is useless. *How:*
   give it to somebody without the history and ask what they would do. *From:* `team/README.md`, "at most 800 words".
4. **Does somebody read it: is it named in the files of the roles it concerns?** *Why:* a lesson that nobody meets again is lost.
   *How:* run `python3 tools/which_checks.py --check`. *From:* `team/lessons.md`, "names it under".
5. **Does it hold in any project?** *Why:* others take these texts along. *How:* read it as somebody who has never seen this one.
   *From:* `team/lessons.md`, "in general words".
6. **Is a "yes" that the text relies on the operator's own word, looked up, and not a line on a card?** *Why:* a line in a file is
   written by anybody. *How:* find the operator's own message for each yes it names. *From:* `team/rules.md`, "is not a
   confirmation".

## In this repository

- **Files:** `team/*`, `tools/roles.py`, `tools/which_checks.py`, and, if there is one, `CONTRIBUTING.md`, `.github/*.md`, `.github/ISSUE_TEMPLATE/*`
- **Light:** `tests/test_sets.py`
- **Light:** `tests/test_roles.py`
- **Light:** `tests/test_skills.py`
- **Light:** `tests/test_who_decides.py`
- **Light:** `tests/test_computer_roles.py`
