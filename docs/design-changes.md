# Board page: audit against the 18 design rules, and the change list (T-005)

Owner: designer. Reviewer: manager. For the developer: section 3 is the work, in one pass.
Audited: `app/templates/board.html`, `app/static/board.css`, `app/static/board.js`, `app/strings.py` and the four screenshots in `docs/screens/`.
Nothing was edited by this task. `docs/design.md` is superseded by this file wherever the two disagree; it should be brought in line in the same change that implements section 3.

Source of the rules: rules 1 to 10 were read in full from the write-up of part 1 of the "How to unslop your UI" series. Rules 11 to 18 come from a second-hand summary of parts 2 and 3 and are **unverified against the original**; they are applied here as rules anyway.

## 1. Audit: does the current page meet the rule?

| # | Rule | Meets it? | What I saw |
|---|---|---|---|
| 1 | No coloured stripe on the side of a card or row; meaningful colour is also in words | **No** | `.card[data-overdue="true"]` sets `border-inline-start-color: var(--late)`, and every card carries a 4px transparent inline-start border to make room for it. (The words part is fine: "באיחור של 7 דקות".) |
| 2 | No needless helper text | **No** | Five texts explain the interface or repeat something: "מתעדכן אוטומטית" (the button "השהיית רענון" already says it), the footer "הדף לקריאה בלבד. הסוכנים מעדכנים את הלוח.", the empty-board hint "כשהצוות יתחיל לעבוד, המשימות יופיעו כאן.", the invalid-card sentence "התיאור של הקובץ אינו תקין, ולכן אין פרטים להציג." (repeats the chip "לא קריא" and the banner), and the counts "2 עובדים עכשיו · 3 משימות פתוחות" (restate the rows directly below). |
| 3 | A dialog never opens a dialog | Yes | There are no dialogs. |
| 4 | Plain labels, no slogans, cheering or emoji | Yes | "לוח הצוות", "הצוות", "משימות", "אחראי", "בודק", "הערכה", "דדליין", "בפועל", "השהיית רענון". No emoji. |
| 5 | Second pass: no welcome banner, stat cards or unneeded filter pills; no invented numbers | **No** | No welcome banner, stat cards or pills. But the summary counts and the footer are leftovers (see rule 2). Numbers are real; demo numbers appear only under the "מצב הדגמה" banner. |
| 6 | Badges only for exceptions | **No** | Every agent and every task has a coloured chip (עובד, פנוי, ממתינה, בעבודה, הושלמה…). 8 of 8 rows are badged, so the badge says nothing. |
| 7 | No layout shift on load | **No** (small) | The server renders the first snapshot and there are no images or web fonts, which is right. But `#refresh-toggle` is rendered `hidden` and shown by the script, and it is 44px tall next to an `h1` about 33px tall, so the header row grows and the page below moves down about 11px once the script runs. |
| 8 | The whole row opens the item, with one real link | Not applicable now | Cards open nothing, and the script attaches no click handler to any row (only to the two buttons). See 2.3 for what it will mean. |
| 9 | Study three established products first | **No** | Not done before T-001. Done now from my own knowledge of three products, not by opening them today; see 2.4. |
| 10 | One loading skeleton, shaped like the content, swapped once | Yes | There is no skeleton and none is needed: the first snapshot is in the HTML. The strings `state_loading` and `state_load_failed` are defined but used nowhere. |
| 11 | No purple gradients, glow, pulsing "live" dots, sparkle icons, emoji as icons | Yes | No gradient, shadow, animation or emoji in the CSS. The dot in the "עובד" chip is static. (The purple `--review` chip colour goes away with rule 6.) |
| 12 | No border inside a border | **No** | `.chip` has `border: 1px solid currentColor` inside the card's own border. |
| 13 | No fake photos, invented numbers or AI-sounding copy | Yes | No images. Demo data is labelled as demo. The footer sentence is the one explanatory line; it is removed under rule 2. |
| 14 | Colour and badges only for exception, state or the one primary action | **No** | Same finding as rule 6: five colour pairs (work, idle, review, done, block) are used on normal rows. |
| 15 | Controls next to what they change; groups separated by space; one primary action | Yes | The pause button sits in the header with the "עודכן" time it controls. There is no competing primary action. |
| 16 | Long lists capped with "show more" | **No** | Neither list has a cap. Not visible with 4 tasks, but finished tasks pile up for ever. |
| 17 | Filters and tabs live in the URL | Yes | There are no filters or tabs. The one in-page jump is a real anchor (`#h-tasks`). |
| 18 | Nothing moves on hover | Yes | The CSS has no `:hover` rule at all. |

Meets: 3, 4, 10, 11, 13, 15, 17, 18. Fails: 1, 2, 5, 6, 7, 9, 12, 14, 16. Not applicable now: 8.

## 2. Decisions

### 2.1 Which states become plain text and which keep a badge

State is never carried by colour alone, before or after: every state is a Hebrew word. What changes is that normal states lose the pill, the colour and the shape mark.

| Thing | State | After the change |
|---|---|---|
| Agent | `working` "עובד", `idle` "פנוי", `off` "לא פעיל" | Plain text, first item of the meta line, followed by the update time: "בעבודה · פיתוח · משימה T-002 · לפני דקה". An `off` card stays muted as a whole, as now. |
| Agent | `blocked` "תקוע" | **Badge.** The word is not repeated in the meta line. |
| Task | `todo` "ממתינה", `doing` "בעבודה", `review` "בבדיקה", `done` "הושלמה" | Plain text in a new first fact "מצב", next to the deadline fact. A `done` card stays muted as a whole, as now. |
| Task | `blocked` "חסומה" | **Badge.** The "מצב" fact is hidden so the word appears once. |
| Task | overdue | **Badge** "באיחור של 7 דקות", in addition to the plain status. A task can carry both the late and the blocked badge; late comes first. |
| Agent or task | invalid | **Badge** "לא קריא". |

So a badge exists for exactly three reasons: late, blocked, invalid. On a healthy board there is no badge on the page.

### 2.2 The overdue card without the stripe

Removed: the red inline-start bar and the round "!" mark. Kept on purpose: the red-tinted card background (`--late-bg`), the bold deadline, sorting to the top, the count in the summary and in the tab title. The tint is colour used for an exception, and the badge states it in words, which is what rules 1 and 14 ask for. The late badge is solid (`--surface` text on `--late`), so it reads on the tinted card. Contrast, computed with the WCAG formula: 7.31 light, 7.82 dark.

### 2.3 Rule 8, when a card opens an agent's record

Not built now. When it is: the card title holds the one real link, `<h3 class="card__title"><a class="card__link" href="/agents/{id}"><bdi>…</bdi></a></h3>`; `.card { position: relative }` and `.card__link::after { content: ""; position: absolute; inset: 0; }` stretch it over the card; focus is shown on the whole card with `.card:has(.card__link:focus-visible) { outline: 3px solid var(--accent); outline-offset: 2px; }`; no click handler on the `<li>`; anything inside the card that must stay selectable or clickable gets `position: relative; z-index: 1`; nothing changes size or position on hover.

### 2.4 Rule 9, three products (from knowledge, not checked live today)

How three established products build a list of work items: GitHub Issues shows a title and one muted line of metadata per row, with labels only where someone set one. Linear shows status as quiet text or a small mark per row and turns a due date red only once it has passed. Trello shows a due date plainly and colours it only when it is due soon or overdue. The common pattern, which this change list adopts: quiet rows, state as text, colour reserved for the item that is late or stuck. The team should repeat this check against the live products before the next screen is designed.

## 3. Change list (12 changes)

Each change: remove / replace with / keep on purpose. File names are relative to `app/`.

**C1. Stripe off the cards (rule 1).**
- Remove: in `.card`, `border-inline-start: 4px solid transparent`. In `.card[data-overdue="true"]`, `border-inline-start-color: var(--late)`.
- Replace with: the card has the same `1px solid var(--hair)` border on all four sides.
- Keep on purpose: `.card[data-overdue="true"] { background: var(--late-bg); }` and the bold deadline.

**C2. Chips become badges for exceptions only (rules 6, 12, 14).**
- Remove: the `chip` macro and every `.chip*` rule; `newChip()` and `setChip()` in the script; `chip_kind` and `chip_text` in `view.py`; the tokens `--work`, `--work-bg`, `--idle`, `--idle-bg`, `--review`, `--review-bg`, `--done`, `--done-bg` in both colour schemes.
- Replace with, in each card head after the `h3`:
  ```html
  <span class="badges">
    <span class="badge badge--late" hidden></span>   <!-- task cards only -->
    <span class="badge badge--state" data-kind="" hidden></span>
  </span>
  ```
  `badge--late` shows the `task_late` text when the task is overdue. `badge--state` shows `state_blocked` or `status_blocked` with `data-kind="blocked"`, or `chip_invalid` with `data-kind="invalid"`; otherwise it is hidden.
  ```css
  .badges { flex: none; display: flex; flex-wrap: wrap; gap: var(--s1); justify-content: flex-end; }
  .badge { padding: 2px var(--s2); border-radius: var(--r-sm); font-size: var(--fs-sm); font-weight: 700; white-space: nowrap; }
  .badge--late { background: var(--late); color: var(--surface); }
  .badge[data-kind="blocked"] { background: var(--block-bg); color: var(--block); }
  .badge[data-kind="invalid"] { background: var(--warn-bg); color: var(--warn); }
  ```
  No border and no shape mark on a badge: the word carries the meaning.
- Keep on purpose: the string ids `state_*`, `status_*` and `chip_invalid` (unchanged text; they are now plain text, badge text and live-region text).

**C3. Agent state as plain text (rule 6).**
- Replace with: a new first child of `.card__meta`, `<span class="meta__state"></span>`, holding `state_working`, `state_idle` or `state_off`. Hidden when the agent is `blocked` or invalid. CSS: `.meta__state { color: var(--text); font-weight: 600; }` and `.meta__state::after { content: " · "; font-weight: 400; }` (add it to the existing `.meta__dept::after, .meta__task::after` rule). On an `off` card it inherits the muted colour: `.card[data-state="off"] .meta__state { color: inherit; }`.
- Result: "בעבודה · פיתוח · משימה T-002 · לפני דקה".

**C4. Task status as plain text (rule 6).**
- Replace with: a new first fact in the `dl`, and the deadline moved up to second place, so status sits with its date:
  ```html
  <div class="fact fact--status"><dt>מצב</dt><dd>בעבודה</dd></div>
  <div class="fact fact--deadline">…</div>
  <div class="fact fact--owner">…</div> <div class="fact fact--reviewer">…</div> <div class="fact fact--estimate">…</div> <div class="fact fact--actual">…</div>
  ```
  `fact--status` is hidden when the status is `blocked` (the badge says it) and when the card is invalid.
- New string: `label_status` = "מצב".

**C5. Late line becomes the late badge (rules 1, 6).**
- Remove: `<p class="late">…</p>` in the template and in `newTask()`, and the rules `.late`, `.late__mark`, `.late__mark::before`.
- Replace with: `badge--late` from C2, filled from the same `late_text` / `task_late` ("באיחור של {dur}").

**C6. Invalid card (rules 2, 12).**
- Remove: `<p class="card__invalid">` in both card templates and in the script, the rule `.card__invalid`, and `.card[data-invalid="true"] { border-style: dashed; }`.
- Replace with: the `badge--state` "לא קריא" alone. The problems banner already says how many files are unreadable.
- Deleted string: `card_invalid`.

**C7. Header meta line (rule 2).**
- Remove: the text "מתעדכן אוטומטית" and the literal " · " before `#refresh-state` in the template.
- Replace with: `#refresh-state` is `hidden` while the page is polling and shows `refresh_off` ("רענון אוטומטי כבוי") only when it is not (flag off, paused, or stopped after 401/403). CSS: `#refresh-state::before { content: " · "; }`. In `view.py`, `refresh_text` is `refresh_off` or empty.
- Keep on purpose: "עודכן לפני 2 דקות" (it is data), and "רענון אוטומטי כבוי" (a consequence: the numbers are no longer moving).
- Deleted string: `refresh_on`.

**C8. Footer (rules 2, 5).**
- Remove: `<footer class="foot">`, the `.foot` rule, and `.foot` from the two `max-inline-size` selectors.
- Deleted string: `foot_note`.

**C9. Summary line shows only the exception (rules 2, 5).**
- Remove: `.summary__working`, `.summary__open`, both `.summary__sep` spans and `.summary__late-wrap`; the working and open counts in `view.py` and in `render()`.
- Replace with: `<p class="summary" hidden><a class="summary__late" href="#h-tasks"></a></p>`, shown only when at least one task is late. When the tasks section is switched off, the paragraph is not rendered.
- Changed strings (they now stand alone, so they need the noun): `summary_late` = "{n} משימות באיחור", `summary_late_one` = "משימה אחת באיחור".
- Deleted strings: `summary_working`, `summary_working_one`, `summary_working_none`, `summary_open`, `summary_open_one`, `summary_open_none`.
- Keep on purpose: the red, bold, underlined link with its 44px target, and the late count in the tab title.

**C10. Empty board and unused strings (rules 2, 10).**
- Remove: `<p class="empty__hint">` and the strings `empty_board_hint`, `state_loading`, `state_load_failed`.
- Keep on purpose: "הלוח ריק", "אין סוכנים בלוח.", "אין משימות בלוח.", and all five banners (each states a consequence).

**C11. No shift when the script starts (rule 7).**
- Replace with: `.top__actions { min-block-size: var(--target); }`, so the header row already has the button's height before the button is shown.
- Keep on purpose: buttons stay `hidden` until the script runs, so a page without script shows no dead button.

**C12. Cap the finished tasks (rule 16).**
- Replace with: in the task sort, finished tasks stay last but are ordered by `finished`, newest first. Only the first 5 finished tasks are shown; the rest get `hidden`. Under the list:
  ```html
  <button class="btn" id="done-more" type="button" hidden></button>
  ```
  with text `tasks_more_done` and the number of hidden tasks. A press shows them all, hides the button and moves focus to the first newly shown card (`tabindex="-1"` on it); the choice lasts until the page is reloaded and must survive refreshes. The server applies the same cap in the first render, so nothing jumps on load. CSS: `#done-more { margin-block-start: var(--s2); }`.
- New strings: `tasks_more_done` = "עוד {n} משימות שהושלמו", `tasks_more_done_one` = "עוד משימה אחת שהושלמה".
- Keep on purpose: open, late, blocked and invalid tasks are never capped; hiding live work is worse than a long list. The agents list is not capped at four agents; when the team grows it needs grouping by department, which is a separate task.

After the change: update the tests that assert chips, the summary counts and the footer; retake the four screenshots; bring `docs/design.md` sections 3, 5 to 9 and 12 in line.

## 4. Summary

**Strings.** New (3): `label_status`, `tasks_more_done`, `tasks_more_done_one`. Changed (2): `summary_late`, `summary_late_one`. Deleted (12): `refresh_on`, `foot_note`, `card_invalid`, `empty_board_hint`, `state_loading`, `state_load_failed`, `summary_working`, `summary_working_one`, `summary_working_none`, `summary_open`, `summary_open_one`, `summary_open_none`.

**Removed.** The red side bar and the transparent 4px border on every card. All status chips, their shape marks, their borders and four colour pairs. The round "!" mark. The dashed border and the sentence on invalid cards. "מתעדכן אוטומטית". The footer. The working and open counts. The empty-board hint.

**Kept on purpose.**
- The red tint, bold deadline and top position of a late card: a late task must be seen at a glance, and the badge says it in words.
- Badges for late, blocked and invalid, with words and no dependence on colour.
- The "מצב הדגמה" banner and the other four banners: each states a consequence.
- "עודכן …" and "רענון אוטומטי כבוי": the first is data, the second a consequence.
- "(מעל ההערכה)" and "אין עדכון זמן רב": exceptions stated as plain text, no badge.
- The pause button: needed for WCAG 2.2.2.
- Muted text for `off` agents and `done` tasks: the state is also written in words.
