# Tests

**Applies when** an automated test is written, changed, repaired or reviewed.

- **Builds:** `backend-developer`, `data-engineer`, `frontend-developer`, `game-developer`, `mobile-developer`
- **Checks:** `code-reviewers`, `qa-tester`
- **Words:** none
- **See also:** `releases`, 2: what did not run is written down

## Questions

1. **Was the new test seen to fail on the fault?** *Why:* a test that cannot fail proves nothing. *How:* put the fault back, see
   it red, take it out. *From:* skill `tests-that-hold-anywhere`, 3.
2. **Does it ask for what matters to a visitor?** *Why:* a number that was measured once says nothing about what somebody sees.
   *How:* say in one sentence which fault it catches. *From:* skill `tests-that-hold-anywhere`, 1.
3. **Does it hold in other fonts?** *Why:* letters are wider on other machines, and a line that just fits breaks there. *How:* run
   it in this machine's fonts and in wide ones. *From:* skill `tests-that-hold-anywhere`, 2.
4. **Does it wait for a state and not for a time, on a busy machine too?** *Why:* one that passes at the second try is a finding.
   *How:* run it while the machine is loaded; name the reason for every failure. *From:* skill `tests-that-hold-anywhere`, 5 and
   6.
5. **Was no check loosened to get to green?** *Why:* the next fault goes through the hole. *How:* read the change of every older
   test: who said why? *From:* skill `tests-that-hold-anywhere`, 9.
6. **Did it run in every browser engine you support?** *Why:* a screen passed in one engine and did not work on a phone. *How:*
   name the engines in the report. *From:* rule 14.

## In this repository

- **Files:** `tests/*`, `pytest.ini`
- **Light:** `tests/test_parts.py -k parts`
- **Light:** `tests/test_review_fixes.py`
