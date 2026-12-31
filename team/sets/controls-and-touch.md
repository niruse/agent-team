# Controls and touch

**Applies when** a button, a gesture, a sheet, a menu or a form is added, moved or covered.

- **Builds:** `frontend-developer`, `game-designer`, `game-developer`, `mobile-developer`, `smart-home-specialist`, `ui-ux-designer`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `game-tester`, `mobile-tester`, `qa-tester`, `usability-tester`
- **Reads:** `business-analyst`
- **Words:** `pointerdown`, `pointermove`, `touchstart`, `onclick`, `<button`, `<input`, `<select`, `<form`, `type="checkbox"`, `showModal`, `<dialog`, `z-index`

## Questions

1. **Is every control whole and in reach upright, sideways, in large text and at 400% zoom?** *Why:* what fits in one state is cut
   in another. *How:* measure in each; turn the phone with a window open. *From:* skill `screens-and-controls`, 6; checklist A19.
2. **Does everything that opens close with the same X, also after scrolling?** *Why:* nobody should search for the way out. *How:*
   scroll to the end of each window and close it. *From:* skill `screens-and-controls`, 2.
3. **Does a tap open what was tapped, in the most crowded place?** *Why:* with a mouse and few people it always does. *How:* a
   real touch on each one, near its edges too. *From:* skill `screens-and-controls`, 9.
4. **Does every list reach its last line by finger, and say so when there is more?** *Why:* a list that ends neatly looks
   finished. *How:* longest and shortest content, by touch. *From:* skill `screens-and-controls`, 7 and 8.
5. **Can everything done by dragging also be done by a tap and by keyboard?** *Why:* not every hand can drag. *How:* list the
   gestures and try the other way for each. *From:* checklist A11.
6. **Did somebody walk the whole written journey by touch?** *Why:* the parts passed, and the whole did not work on a real phone.
   *How:* follow the journey in the spec from start to end. *From:* rule 15.
7. **Is a mistake in a form told beside its field, with all that was typed still there?** *Why:* nobody types it all again. *How:*
   send it with two mistakes. *From:* `team/design-rules.md`, 22.
8. **Is a second press harmless, with a sign that the first one is at work?** *Why:* people press again when nothing seems to
   happen. *How:* press twice quickly, then slowly, on a slow connection. *From:* `team/design-rules.md`, 23.

## In this repository

- **Files:** `app/static/sheets.*`, `app/static/clear-view.*`
- **Light:** `tests/test_sheets.py`
- **Light:** `tests/test_clear_view.py`
- **Browser:** `tests/test_sheets_browser.py -k 'x_of_the_accessibility_menu or with_large_text_the_menu'`
- **Browser:** `tests/test_clear_view_browser.py -k 'two_presses_away or reached_by_finger'`
- **Browser:** `tests/test_office_browser.py -k opens_their_own_cards`
