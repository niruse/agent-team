# The search for people

People on the team are found by name and by key words. On the list page this is built. In the office it is not yet: the last part says
what it needs.

## The rule

One rule, written twice: `app/search.py` (the page without script, `/?q=...`) and `app/static/search.js` (every page with script).
`tests/search_cases.json` is the one table of cases for both. Change the table first, then both files.

- **Where it looks,** the best place first: name (also the role's id), key word, department, state, what they are doing now, the title and number of
  their current task. Names, departments, states and key words are searched in English and Hebrew, whatever the page's language. What a person
  wrote (doing, task) is searched as it is written.
- **What is the same:** upper and lower case; with and without vowel points and accents; with and without quotation marks, geresh and gershayim;
  a Hebrew letter and its final form.
- Part of a word counts, but a word of up to 3 letters at the beginning of a word goes before everything where it stands in the middle ("AI" is the AI
  specialist and not the trainer). Of a text with longer words, a single letter is left out (the T of "T-002"). Of several words all have to match, each anywhere.
- **One letter wrong,** missing, too many, or two that changed places: forgiven in a word of 5 letters or more without a digit, and only when nobody
  at all is found without. Otherwise "store" would also bring the storage.
- **Forms:** when nobody is found, a plural and an "-ing" are taken off ("licences", "חוזים"), and only then is a letter forgiven.
- **Order:** by the worst place among the words, then the beginning of a word before its middle, then the order of the list.
- **The reason** ("Found by: backup") is shown for each word that was not found in the name.
- Only what the page shows is searched, and the board's own words for a role or a department where the page shows them in another language (the
  field `also`): not what somebody who is off was doing, and of an unreadable file nothing but its name.
- 50 letters at most; of them each word once, and 8 words at most. The words are counted after unfolding, because one sign can stand for a
  whole sentence. A text with no letter or digit searches nothing.

The key words stand in `WORDS` in `app/team.py`, beside the role's line in `ROLES`: what a visitor would type, not what the role calls itself.
A test fails for a role without them in either language. The translator chose them by about 400 words that people really type
(`tests/search_words.json`): at least 98% of these have to find somebody, and that number only ever goes up. A word that somebody looked for in vain is added there and to `WORDS`.

## What the office needs (not built)

`page_context` in `app/main.py` already gives `office.html` what it needs, and the strings `search_*` are in the office's table.

1. **Load it:** in `office.html`, when `features.search`: `search.js` with `defer` before `office.js`, and `data-search="{{ search_json }}"` on `<body>`.
   Add `"search"` to the list of features in `office.js` that reload the page when a switch changes.
2. **Ask it:** `peopleSearch.find(text, board.agents, board.tasks, known)`. `null`: nothing is searched, show the list as always. Otherwise the people
   found, the best first: `at` is the place in the list you gave, `by` the reasons (`kind`, `text`; for `kind` "doing" say `search_by_doing`).
   Do not write a second rule in `office.js`.
3. **"List view" in the menu:** the field at the top of the sheet, and it stays there while the list scrolls. The list under it filters while typing: label, hint, X,
   count, "nothing found" and the reason as on the list page (`startSearch` and `patchFound` in `board.js`). It searches everybody, whichever
   filter of the list is chosen, and says so when a filter was on; clearing brings the filter back.
4. **A press on somebody found** closes the list, takes the visitor to the person and opens the card, in the way a press on a line of the list does today.
   Somebody who is off has no figure: only the card opens. The movement follows the visitor's choice of less motion.
5. **The CEO's screen:** the wall is a drawn picture and cannot hold a field. A button beside its filters opens the same sheet with the cursor in the field.
   The wall itself does not filter by the text.
6. **Keys:** while the field has the focus, the letters and arrows that walk and turn do nothing in the scene. Escape first clears the field, then closes the sheet.
7. **A phone:** the letters of the field are at least 16 px, or the iPhone enlarges the page. With the keyboard open the first two people found stay in sight,
   also with the phone on its side.
8. **Nothing is sent or kept:** no request with the text, not in the address and not in the browser's storage.
9. **Tests, in both engines:** type, press, arrive and see the card; somebody who is off; the keys; the X; the count that is said; both languages and `LETTERS="DejaVu Sans"`;
   `FEATURE_SEARCH=off` leaves nothing. The rule itself is tested already.
