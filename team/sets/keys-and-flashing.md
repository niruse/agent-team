# Keys held and flashing

**Applies when** a key or a button does something, or a large part of the picture changes from light to dark.

- **Builds:** `frontend-developer`, `game-developer`, `video-maker`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `game-tester`, `qa-tester`, `usability-tester`
- **Reads:** `sound-designer`, `ui-ux-designer`
- **Words:** `keydown`, `keyup`, `event.repeat`, `accesskey`, `tabindex`, `setInterval`
- **See also:** `controls-and-touch`, 7: a second press is harmless

## Questions

1. **Does nothing flash more than three times in a second, also when a key or two are held down?** *Why:* it can be dangerous, and
   a held key repeats about thirty times in a second. *How:* hold each one that changes the picture and count the flashes as A20
   says. *From:* checklist A20.
2. **Does a held key or button do only what holding is meant to do, and does it stop when it is let go or the page loses the
   focus?** *Why:* every check pressed a key once. *How:* hold it for two seconds, let go, then hold it and leave the page:
   nothing goes on. *From:* skill `pictures-that-move`, 3.
3. **Is everything reached and used by keyboard?** *Why:* some people have no other way. *How:* Tab forward and back through every
   page and open window; Enter, Space, Escape. *From:* checklist A1.
4. **Is the focus always seen, and never trapped or under a bar?** *Why:* whoever cannot see where they are cannot go on. *How:*
   look at the screen at each stop, with long lists. *From:* checklist A2.
5. **Are the browser's and the screen reader's own keys left alone?** *Why:* a page that takes them away takes away the way out.
   *How:* try them with every window open, and while typing in a field. *From:* checklist A1.

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`, `app/static/sheets.js`
- **Browser:** `tests/test_a11y_browser.py -k 'held_key_turns or own_keys_are_left_alone or gives_the_focus_back'`
- **Browser:** `tests/test_office_browser.py -k 'keyboard_alone or two_taps_on_the_view'`
- **Browser:** `tests/test_sheets_browser.py -k 'keyboard_alone'`
