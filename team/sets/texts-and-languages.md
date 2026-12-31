# Texts and languages

**Applies when** a word that somebody reads or hears is added, changed or moved, or a page is laid out from right to left.

- **Builds:** `backend-developer`, `content-writer`, `documentation-writer`, `frontend-developer`, `mobile-developer`, `sound-designer`, `support`, `trainer`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `qa-tester`, `translator`, `usability-tester`
- **Reads:** `advertising-specialist`, `brand-designer`, `community-manager`, `marketing`, `product-manager`, `sales`, `video-maker`
- **Words:** `rtl`, `dir=`, `lang=`, `lang_strings`

## Questions

1. **Is every text there in every language, and none written in the code?** *Why:* a word in the code is a word nobody translates.
   *How:* compare the keys of the languages; look for literals. One language only: does not apply. *From:* rule 12.
2. **After a change of language, is no word left in the other one?** *Why:* names, drawn texts and what is read aloud are easily
   forgotten. *How:* switch, wait for a refresh, and look at all three, with data written in one language only. One language only:
   does not apply. *From:* skill `screens-and-controls`, 11.
3. **Do numbers, ranges and mixed lines stand in the right order, in every engine?** *Why:* engines differ in what they do with
   two directions in one line. *How:* look at the picture, not only at the words. One direction only: does not apply. *From:*
   lesson 2026-12-31 Frontend, "A range of numbers".
4. **Does an error say what to do next?** *Why:* "failed" alone leaves people standing. *How:* open every error in every language.
   *From:* checklist A15.
5. **Is a rule about texts written in one place, and asked by every test of that kind?** *Why:* one of two tests was changed for a
   new text, and the other failed half an hour later. *How:* when a test changes for a text, search for the others. *From:* lesson
   2026-12-31 Testing, "two names of keys".
6. **Do the README and the screen say the same, with pictures that are current?** *Why:* people believe the picture. *How:* lay
   each picture beside the running page. *From:* rule 10; skill `readme-with-pictures`, 3.

## In this repository

- **Files:** `app/strings.py`, `app/language.py`, `app/templates/*`, `docs/*`, `README.md`
- **Light:** `tests/test_strings.py`
- **Light:** `tests/test_language.py -k 'complete or template or script or latin or error'`
- **Light:** `tests/test_readme.py`
- **Browser:** `tests/test_language_browser.py -k 'all_in_one_language or mirrored'`
- **Browser:** `tests/test_new_look_wall_browser.py -k 'left_to_right or another_direction'`
