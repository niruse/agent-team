# Sharpness and drawn pictures

**Applies when** something is drawn by the program (a canvas, 3D, a chart, a map), or the quality of a picture changes while it is shown.

- **Builds:** `brand-designer`, `frontend-developer`, `game-developer`, `video-maker`
- **Checks:** `code-reviewers`, `game-tester`, `mobile-tester`, `performance-tester`, `qa-tester`, `usability-tester`
- **Words:** `devicePixelRatio`, `setPixelRatio`, `fillText`, `drawImage`, `canvas`, `requestAnimationFrame`, `getContext`, `texture`

## Questions

1. **Does a picture at rest have every pixel of the screen?** *Why:* a real phone was blurred, an emulated one not. *How:* on a
   screen with three pixels for one, in the iPhone's engine: count what was drawn half a second after a movement; look at a piece
   at its true size. *From:* skill `pictures-that-move`, 1.
2. **Does lowered quality come back by itself?** *Why:* a slow start blurred a page for good. *How:* make it slow, then quick;
   look again. *From:* skill `pictures-that-move`, 1.
3. **Is the picture on the screen the newest one, also while a key is held or something else still moves?** *Why:* the page can
   say "all is well" beside an old picture. *How:* look at the screen itself soon after the last change, in every engine, also
   after another app was in front. *From:* lesson 2026-12-31 Frontend, "For the third time".
4. **Is the first picture right when each file comes late?** *Why:* colours read too early are wrong. *How:* hold back each file.
   *From:* skill `tests-that-hold-anywhere`, 10.
5. **Is there a plain page with the same facts when nothing can be drawn?** *Why:* a screen reader sees no canvas. *How:* switch
   3D off; compare field by field. *From:* checklist A13.
6. **Does the page draw nothing while nothing changes, and is every held picture given back?** *Why:* drawing for nobody empties
   the battery; memory that only grows closes the page. *How:* count the pictures for 24 seconds untouched; repeat an action a
   hundred times and count the canvases' memory, in the iPhone's engine too. *From:* `docs/office-spec.md`, "A still scene draws
   no frames"; new here.
7. **With the fullest data, are triangles, draw calls and memory inside the written limits?** *Why:* the sample is small. *How:*
   the most that can be there, from every side. *From:* `docs/office-spec.md`, "30,000 triangles in view".

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`, `app/static/vendor/*`
- **Browser:** `tests/test_new_look_review_browser.py -k 'resting_picture or seen_sharp or comes_late or coming_back'`
- **Browser:** `tests/test_office_browser.py -k 'context_is_lost or without_webgl or draws_and_everyone or stays_inside_its_budget'`
