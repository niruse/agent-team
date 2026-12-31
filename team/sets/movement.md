# Movement of a view

**Applies when** a picture, a page or a scene moves, slides, turns, scrolls by itself or changes speed.

- **Builds:** `frontend-developer`, `game-designer`, `game-developer`, `mobile-developer`, `ui-ux-designer`, `video-maker`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `game-tester`, `mobile-tester`, `performance-tester`, `qa-tester`, `usability-tester`
- **Words:** `camera`, `velocity`, `easing`, `glide`, `transition`, `animation`, `prefers-reduced-motion`

## Questions

1. **Does every movement start and stop softly?** *Why:* a view that goes to full speed in one picture and stops in one is hard to
   follow; motion that nobody asked for is what WCAG 2.3.3 is about. *How:* measure place and angle from picture to picture, and
   compare with the limit in the spec or the settings; where none is written, write one first. *From:* skill `pictures-that-move`,
   2.
2. **In a scene one moves through: is a long way, or a large turn, a fade and not a flight?** *Why:* moving and turning fast at
   once is the worst of both. *How:* go between the two places that are farthest apart. *From:* skill `pictures-that-move`, 2.
3. **Does nothing move or turn that the visitor did not ask for?** *Why:* somebody who looks around does not expect to be turned.
   *How:* leave the page alone for a minute, then with new data coming in. *From:* skill `pictures-that-move`, 2.
4. **Is "stop motion" stronger than everything, from the device and from the menu?** *Why:* for some people it is the only way to
   use the page. *How:* switch on each of the two alone and look for a picture in between. *From:* checklist A12, M7.
5. **In a scene one walks through: is what stops the visitor exactly what is drawn?** *Why:* open floor that cannot be walked on
   is a fault that every visitor meets. *How:* walk every path a visitor would take. *From:* lesson 2026-12-29 Frontend, "A 3D
   space".

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`
- **Browser:** `tests/test_new_look_review_browser.py -k 'with_motion_stopped or the_picture_is_never_empty or a_short_way_is_walked'`
- **Browser:** `tests/test_sheets_browser.py -k with_motion_stopped`
- **Browser:** `tests/test_office_browser.py -k 'reduced_motion_is_honoured or turns_toward_the_drag'`
- **By hand:** question 1, 2 and 3: no test here measures them yet
