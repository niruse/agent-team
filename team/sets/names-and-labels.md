# Names and labels

**Applies when** a name, a tag, a sign, a count or a badge is shown, moved, cut or left out.

- **Builds:** `frontend-developer`, `game-developer`, `mobile-developer`, `ui-ux-designer`
- **Checks:** `accessibility-and-privacy`, `code-reviewers`, `mobile-tester`, `performance-tester`, `qa-tester`, `translator`, `usability-tester`
- **Reads:** `business-analyst`, `hr-manager`, `product-manager`
- **Words:** `tag`, `badge`, `tooltip`, `measureText`, `ellipsis`, `aria-label`
- **See also:** `texts-and-languages`, 2: a name is in the language of the page

## Questions

1. **Can everybody and everything that exists be found by name?** *Why:* somebody without a name looks like somebody who is
   missing. *How:* count what exists and the names a visitor can reach on a phone: the two are equal. *From:* skill
   `pictures-that-move`, 4.
2. **Is every name whole in the most crowded place, in wide letters and large text?** *Why:* other devices have wider letters, and
   a line that just fits breaks there. *How:* run it in both sets of letters and at 200%, at the smallest phone and sideways.
   *From:* skill `tests-that-hold-anywhere`, 2.
3. **Does no label lie on another, on a control, or on the person or thing in front?** *Why:* each was added alone, and together
   they hide the picture. *How:* measure all boxes against each other. *From:* skill `screens-and-controls`, 4.
4. **Can a shortened text be opened in full on the same page?** *Why:* "…" without a way to the rest hides something. *How:* use a
   text twice as long as the sample. *From:* checklist A10.

## In this repository

- **Files:** `app/static/office.js`, `app/static/office-look.js`, `app/static/office-wall.js`, `app/team.py`
- **Light:** `tests/test_names.py`
- **Light:** `tests/test_demo_team.py`
- **Browser:** `tests/test_everybody_seen_browser.py`
- **Browser:** `tests/test_names_browser.py -k 'no_name_in_the_other_language or parts_keep'`
- **Browser:** `tests/test_clear_view_browser.py -k 'no_tag_on_another or no_name_is_cut'`
