# Sharpness and drawn pictures

**Applies when** something is drawn by the program (a canvas, 3D, a chart, a map), or the quality of a picture changes while it is shown.

- **Builds:** `brand-designer`, `frontend-developer`, `game-developer`, `video-maker`
- **Checks:** `code-reviewers`, `game-tester`, `mobile-tester`, `performance-tester`, `qa-tester`, `usability-tester`
- **Words:** `devicePixelRatio`, `setPixelRatio`, `fillText`, `drawImage`, `canvas`, `requestAnimationFrame`, `getContext`, `texture`

## Questions

1. **Does a picture at rest have every pixel of the screen?** *Why:* an emulated phone can look good while a real one is blurred.
   *How:* three pixels for one, in the iPhone's engine; count what was drawn, half a second after a movement. *From:* skill
   `pictures-that-move`, 1.
2. **Does lowered quality come back by itself?** *Why:* a few slow pictures at the start must not blur the page for good. *How:*
   make it slow, then quick again, and look once more. *From:* skill `pictures-that-move`, 1.
3. **Is the picture on the screen the newest one?** *Why:* the page's own state can say "all is well" beside an old picture.
   *How:* look at the screen itself soon after the last change, in every engine, also after another app was in front. *From:*
   lesson 2026-12-31 Frontend, "For the third time".
4. **Is the first picture right when each file comes late?** *Why:* a script that reads colours before the stylesheet is there
   takes the wrong ones. *How:* hold back one file at a time. *From:* skill `tests-that-hold-anywhere`, 10.
5. **Is there a plain page with the same facts when nothing can be drawn?** *Why:* not every device has 3D, and a screen reader
   sees no canvas. *How:* switch WebGL off and compare field by field. *From:* checklist A13.

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`, `app/static/vendor/*`
- **Browser:** `tests/test_new_look_review_browser.py -k 'resting_picture or seen_sharp or comes_late or coming_back'`
- **Browser:** `tests/test_office_browser.py -k 'context_is_lost or without_webgl'`
