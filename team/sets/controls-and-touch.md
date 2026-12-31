# Controls and touch

**Applies when** a button, a gesture, a sheet, a menu or a form is added, moved or covered.

- **Builds:** `frontend-developer`, `game-designer`, `game-developer`, `mobile-developer`, `smart-home-specialist`, `ui-ux-designer`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `game-tester`, `mobile-tester`, `qa-tester`, `usability-tester`
- **Reads:** `business-analyst`
- **Words:** `pointerdown`, `pointermove`, `touchstart`, `onclick`, `<button`, `<input`, `<select`, `<form`, `showModal`, `<dialog`, `z-index`

## Questions

1. **Is every control whole, in reach and at least 44 px for a finger, also when it is drawn inside a picture?** *Why:* one state
   fits, another is cut. *How:* smallest phone, both ways up, large text, 400% zoom; turn it with a window open. *From:* skill
   `screens-and-controls`, 2 and 6; checklist A8, A19.
2. **Does everything that opens close with the same X, also after scrolling?** *Why:* nobody searches for the way out. *How:*
   scroll to each end; close it. *From:* skill `screens-and-controls`, 2.
3. **Does a tap open what was tapped, in the most crowded place?** *Why:* a mouse always hits. *How:* touch each, near its edges.
   *From:* skill `screens-and-controls`, 9.
4. **Does every list reach its last line by finger, and say so when there is more?** *Why:* a neat end looks finished. *How:*
   longest and shortest. *From:* skill `screens-and-controls`, 7 and 8.
5. **Can everything done by dragging also be done by a tap and by keyboard?** *Why:* not every hand can. *How:* try the other way
   for each. *From:* checklist A11.
6. **Did somebody new walk the written journey by touch, and know from its word what the main button does?** *Why:* the parts
   passed, the whole not. *How:* somebody new follows the journey in the spec. *From:* rule 15; skill `screens-and-controls`, 3.
7. **In a form: is a mistake told beside its field with nothing typed lost, and is a second press harmless?** *Why:* people press
   twice. *How:* send two mistakes; press twice when it is slow. *From:* `team/design-rules.md`, 22 and 23.
8. **With the phone's keyboard open: is the field, and what the typing brings up, still in sight, and does the page stay
   unzoomed?** *Why:* it takes half the screen. *How:* take 340 px off the window upright, 200 sideways; letters at least 16 px.
   *From:* `docs/search.md`, "With the keyboard open".

## In this repository

- **Files:** `app/static/sheets.*`, `app/static/clear-view.*`
- **Light:** `tests/test_sheets.py`
- **Light:** `tests/test_clear_view.py`
- **Browser:** `tests/test_sheets_browser.py -k 'x_of_the_accessibility_menu or with_large_text_the_menu'`
- **Browser:** `tests/test_clear_view_browser.py -k 'two_presses_away or reached_by_finger'`
- **Browser:** `tests/test_office_browser.py -k opens_their_own_cards`
