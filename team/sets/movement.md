# Movement of a view

**Applies when** a picture, a page or a scene moves, slides, turns, scrolls by itself or changes speed.

- **Builds:** `frontend-developer`, `game-designer`, `game-developer`, `mobile-developer`, `ui-ux-designer`, `video-maker`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `game-tester`, `mobile-tester`, `performance-tester`, `qa-tester`, `usability-tester`
- **Words:** `camera`, `velocity`, `easing`, `glide`, `transition`, `animation`, `prefers-reduced-motion`
- **See also:** `sharpness`, 3: the new view is there at once; `keys-and-flashing`, 2

## Questions

1. **Does every movement start and stop softly?** *Why:* full speed within one picture is hard to follow (WCAG 2.3.3). *How:*
   measure place and angle from picture to picture, with a clock of your own, against the written limit; none: write one first.
   *From:* skill `pictures-that-move`, 2.
2. **In a scene one moves through: is a long way, or a large turn, a fade and not a flight?** *Why:* moving and turning fast at
   once is the worst. *How:* go between the two farthest places. *From:* skill `pictures-that-move`, 2.
3. **Does nothing move or turn unasked, and can what moves or refreshes by itself be paused?** *Why:* nobody expects to be turned.
   *How:* leave the page alone a minute, also with new data; find the pause by keyboard. *From:* skill `pictures-that-move`, 2;
   checklist A12.
4. **Is "stop motion" stronger than everything, from the device and from the menu?** *Why:* some need it. *How:* switch on each
   alone, also in mid-movement; look for a picture in between. *From:* checklist A12, M7.
5. **In a scene one walks through: is what stops the visitor exactly what is drawn?** *Why:* blocked open floor is a fault. *How:*
   walk every path. *From:* lesson 2026-12-29 Frontend, "A 3D space".
6. **Is the calm setting still quick enough to use?** *Why:* too slow is not used. *How:* time the way across the largest space
   and the finger's travel for a quarter turn, also at 10 pictures a second. *From:* new here.
7. **Does a held movement end when the finger is lifted or the page loses it?** *Why:* a call comes in, and the view goes on.
   *How:* hold and leave the page; hold and cancel the touch. *From:* `docs/office-spec.md`, "A stick never stays pushed".

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`
- **Browser:** `tests/test_new_look_review_browser.py -k 'with_motion_stopped or the_picture_is_never_empty or a_short_way_is_walked'`
- **Browser:** `tests/test_sheets_browser.py -k with_motion_stopped`
- **Browser:** `tests/test_office_browser.py -k 'reduced_motion_is_honoured or turns_toward_the_drag or leaves_the_page_in_mid_hold'`
- **By hand:** questions 1, 2, 3 and 6: no test measures them yet
