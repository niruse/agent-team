# Texts and languages

**Applies when** a word that somebody reads or hears is added, changed or moved, or a page is laid out from right to left.

- **Builds:** `backend-developer`, `content-writer`, `documentation-writer`, `frontend-developer`, `mobile-developer`, `sound-designer`, `support`, `trainer`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `qa-tester`, `translator`, `usability-tester`
- **Reads:** `advertising-specialist`, `brand-designer`, `community-manager`, `marketing`, `product-manager`, `sales`, `video-maker`
- **Words:** `rtl`, `dir=`, `lang=`, `lang_strings`
- **See also:** `tests`, 8: a rule about texts stands in one place
- **Needs the code:** 1

## Questions

1. **Is every text there in every language, and none written in the code?** *Why:* nobody translates a word in the code. *How:*
   compare the languages' keys; look for literals in the code. One language only: does not apply. *From:* rule 12.
2. **After a change of language, is no word left in the other one?** *Why:* one is easily missed. *How:* switch, wait for a
   refresh, look at names, drawn texts and what is read aloud. One language only: does not apply. *From:* skill
   `screens-and-controls`, 11.
3. **Do numbers, ranges and mixed lines stand in the right order, in every engine?** *Why:* engines differ with two directions in
   one line. *How:* look at the picture, not only the words. One direction only: does not apply. *From:* lesson 2026-12-31
   Frontend, "A range of numbers".
4. **Does an error say what to do next?** *Why:* "failed" helps nobody. *How:* open each error in each language. *From:* checklist
   A15.
5. **Is each thing called by one word everywhere, and is the reader addressed in one way?** *Why:* two words look like two things.
   *How:* list the words for each thing, in each language. *From:* lesson 2026-12-31 Language, "two names".
6. **Is every count right for none, one and many, and can every label stand alone?** *Why:* half a sentence breaks above its
   value. *How:* show 0, 1, 2 and 11; read each label alone. *From:* lesson 2026-12-31 Language, "A count".
7. **Do the README and the screen say the same, with pictures that are current?** *Why:* people believe pictures. *How:* lay each
   beside the running page. *From:* rule 10; skill `readme-with-pictures`, 3.

## In this repository

- **Files:** `app/strings.py`, `app/language.py`, `app/templates/*`, `docs/*`, `README.md`
- **Light:** `tests/test_strings.py`
- **Light:** `tests/test_language.py -k 'complete or template or script or latin or error'`
- **Light:** `tests/test_readme.py`
- **Browser:** `tests/test_language_browser.py -k 'all_in_one_language or mirrored'`
- **Browser:** `tests/test_new_look_wall_browser.py -k 'left_to_right or another_direction'`
- **Browser:** `tests/test_names_browser.py -k said_in_the_singular`
