# Board page design spec (T-001)

Owner: designer. Reviewer: manager. Built by: developer (T-003) with plain HTML, one CSS file, one JS file.
No inline `<script>`, `<style>` or `style=""` attributes (strict CSP): JS changes classes, `data-*` attributes, `hidden` and text only.

## 1. Direction

**A duty roster on paper, not a dashboard.** Warm paper background, ink text, one teal accent, hairlines instead of shadows, no charts, no gradients, no icons library.
Red appears in exactly one situation, a task past its deadline, so a late task is the only loud thing on the page.

## 2. Data the page needs from `GET /api/board`

The page needs the fields below. If T-002 names them differently, the developer maps them in one place in the JS; the design does not change.

- Top level: `generated_at` (ISO), `mode` (`live` | `demo`), `stale` (bool), `snapshot_at` (ISO, time of last good read, when stale), `features` (`{agents, tasks, auto_refresh}` booleans), `problems[]`.
- Agent: `id`, `role`, `dept`, `state`, `task`, `doing`, `updated`, `invalid` (bool: the record cannot be read at all), `faults` (names of faulty fields).
- Task: `id`, `title`, `status`, `owner`, `reviewer`, `estimate_min`, `deadline`, `finished`, `actual_min`, `doing`, `updated`, `overdue` (bool), `late_min`, `invalid` (bool).

"Now" for relative times is the server's `generated_at` plus the seconds elapsed since the response arrived (never the phone's clock alone).
Owner and reviewer are shown as the agent's `role` (looked up by id in `agents[]`); if not found, show the id inside `<bdi>`.

## 3. Page structure (DOM order = reading order)

```
<html lang="he" dir="rtl">
<body>
  <a class="skip" href="#main">            skip link
  <header class="top">
    <h1>                                    app_title
    <p class="top__meta">                   <span id="updated"> + <span id="refresh-state"> (hidden while polling)
    <div class="top__actions">              keeps the buttons' height before the script shows them
      <button class="btn a11y-open" id="a11y-open">           the accessibility menu, first
      <a class="btn btn--link" id="nav-office">               the office, when it is on
      <button class="btn" id="refresh-toggle" aria-pressed>   pause / resume
      <button class="btn" id="refresh-now">  only when auto refresh is off, paused or stopped
      <nav class="lang">                    the language switch
  </header>
  <div id="banners">                        <p class="banner" data-banner="script|offline|auth|stale|demo|problems|faults">
  <main id="main">
    <p class="summary">                     only when a task is late: one link with the late count
    <div id="empty-board">                  empty_board, when both lists are empty
    <section class="agents" aria-labelledby="h-agents">  <h2 id="h-agents">  <ul class="list"> <li class="card agent">
    <section class="tasks"  aria-labelledby="h-tasks">   <h2 id="h-tasks">   <ul class="list"> <li class="card task">
                                                          <button class="btn" id="done-more">
  </main>
  <p id="live" class="sr-only" role="status" aria-live="polite" aria-atomic="true">
```

There is no footer and no separate "late" section: overdue tasks are sorted first inside the one tasks list.

## 4. Layout

**Phone (base styles, designed at 360px).** One column, page padding `--s4` (16px), cards full width, gap `--s2` between cards, `--s6` between sections.
Order: header, banners, summary, agents, tasks.
Visible without scrolling at 360x640: header (title + "updated" line + pause button, about 96px), any banner, the summary line, and all four agent rows (each about 64px). The first task card starts at the fold.
If any task is overdue, the summary line (which shows nothing else, and is hidden otherwise) says so in the late color, and it is a link (`href="#h-tasks"`) so one tap jumps to the tasks, where late ones are first.

**Wide (`@media (min-width: 900px)`).** `main` becomes a grid: `grid-template-columns: 320px 1fr; gap: var(--s6)`, max width 1120px, centered. Agents column first in DOM, so it sits on the right in RTL, `position: sticky; inset-block-start: var(--s4)`. Summary spans both columns. Task cards stay one per row (a readable list, not a tile grid); their meta line fits on one row.

**Sorting (done in JS, stable).**
- Agents: `working`, `blocked`, `meeting`, `idle`, `off`; ties by the order received.
- Tasks: overdue first (largest `late_min` first), then `blocked`, `doing`, `review`, `todo`, a status that could not be read, then `done` (newest `finished` first; only the first 5 shown, see section 6); ties by `deadline` ascending, then id. Unreadable cards last in each list. A faulty field does not change a card's place.

## 5. Agent card

```
<li class="card agent" data-state="working" data-id="developer">
  <div class="card__head">
    <h3 class="card__title"><bdi>מפתח</bdi></h3>                       role
    <span class="badges"><span class="badge badge--state" data-kind="" hidden></span></span>
  </div>
  <p class="card__doing">כותב את הקריאה מהדרייב</p>                    doing (hidden when empty)
  <p class="card__meta">
    <span class="meta__state">בעבודה</span><span class="meta__rank">צוות</span><span class="meta__dept">פיתוח</span><span class="meta__task">משימה <bdi dir="ltr">T-002</bdi></span><time datetime="...">לפני 2 דקות</time><span class="meta__quiet">
  </p>
  <p class="card__fault" hidden>שדה לא תקין: <bdi>זמן העדכון</bdi></p>
</li>
```

- Line 1: role (`--fs-md`, weight 600) at inline start. A badge at inline end only when the agent is `blocked` ("תקוע") or the record is unreadable ("לא קריא"). An unreadable record of an id the team's table knows still has its name, in the page's language; any other shows its id.
- While somebody searches (`docs/search.md`): between the name and `doing` one muted line, `search_by`, when they were not found by the name.
- Line 2: `doing`, `--fs-base`, whole, on as many lines as it needs. (It was cut at two lines, and nothing on the page opened the rest.)
- Line 3 (`--fs-sm`, `--muted`): state as plain text (`working`, `meeting`, `idle`, `off`; weight 600, text colour) · "Needs a computer" (`computer_on` / `computer_off`, only for such a role) · rank (`rank_manager` / `rank_worker`) · department · task id (omitted when `task` is null) · relative `updated`. The separators are CSS `::after` content. Result: "בעבודה · צוות · פיתוח · משימה T-002 · לפני דקה".
- "More details" (`card_more`, a `<details>`): tokens, actions, returns and "To improve"; hidden when the record has none of them.
- `off`: whole card at `--muted` text colour, no doing line. `blocked`: the state word is not repeated in the meta line; `doing` shown in full, it is the reason.
- An agent whose `updated` is older than 30 minutes while `working` gets the muted suffix `agent_quiet` after the time.
- A faulty field (see section 8) is named on a last muted line, `card_fault`; the rest of the card stands.

## 6. Task card

```
<li class="card task" data-status="doing" data-overdue="true" data-id="T-002">
  <div class="card__head">
    <h3 class="card__title"><bdi dir="ltr" class="id">T-002</bdi> <span class="title__text">שרת הלוח</span></h3>
    <span class="badges">
      <span class="badge badge--late">באיחור של 12 דקות</span>            only when overdue
      <span class="badge badge--state" data-kind="" hidden></span>         blocked or unreadable
    </span>
  </div>
  <p class="card__doing">כותב בדיקות</p>
  <dl class="facts">
    <div class="fact fact--status"><dt>מצב</dt><dd>בעבודה</dd></div>      hidden when blocked (the badge says it)
    <div class="fact fact--deadline"><dt>דדליין</dt><dd><time datetime="2026-12-29T07:20:00+02:00" dir="ltr">07:20</time></dd></div>
    <div class="fact fact--owner"><dt>אחראי</dt><dd>מפתח</dd></div>
    <div class="fact fact--reviewer"><dt>בודק</dt><dd>בודק איכות</dd></div>
    <div class="fact fact--estimate"><dt>הערכה</dt><dd>30 דקות</dd></div>
    <div class="fact fact--actual"><dt>בפועל</dt><dd>22 דקות</dd></div>   only when done
  </dl>
  <p class="card__fault" hidden>שדה לא תקין: <bdi>תיאור העבודה</bdi></p>
</li>
```

- Title: id in `--font-mono`, `--fs-sm`, `--muted`, then the title in `--fs-md` weight 600. Title = record name with the id removed.
- `facts`: `display:grid; grid-template-columns: repeat(2, 1fr)` on phone; `repeat(auto-fit, minmax(110px, 1fr))` from 900px. Each `div` stacks `dt` (`--fs-xs`, `--muted`) over `dd`. A missing value shows `value_missing` (—). Status is the first fact and the deadline the second, so status sits with its date.
- Deadline: clock time `HH:mm`, 24h, timezone `Asia/Jerusalem`. If the deadline is not today (Jerusalem date), the date comes first: `30.12 07:20`.
- `done`: card text at `--muted`, shows `בפועל`; when `actual_min > estimate_min` append `task_over_estimate` in normal text colour.
- `blocked`: badge "חסומה", the status fact is hidden, `doing` is the reason and is shown in full.

**Overdue treatment** (`data-overdue="true"`). The rule is the server's: the deadline has passed and the status is not `done`. The page applies the same rule on its own clock (the server's time at the last answer plus the time passed since), so a task turns late on time even while refresh is paused, switched off or failing.
1. Card background `--late-bg`. No side stripe: every card has the same 1px border on all four sides.
2. A solid late badge (`--surface` on `--late`) in the card head: `task_late`, or `task_late_soon` in the first minute.
3. The deadline `dd` gets weight 700.
4. Sorted to the top, and counted in the summary line and in the tab title.
A faulty field never hides any of this: only a record that cannot be read at all has no lateness.

**Finished tasks** are last, newest finish first. Only the first 5 are shown; the rest are `hidden` and the button `#done-more` under the list (`tasks_more_done`, with the number hidden) shows them all, moves focus to the first newly shown card, and stays that way until the page is reloaded. The server applies the same cap in the first render. Open, late, blocked and unreadable tasks are never capped.

**Free employees** (added with the whole team on the board, T-026). With the whole team on the board about two thirds are free at once, and on a phone their cards stood between the visitor and the tasks. Only the first 3 with the state `idle` are shown; the rest are `hidden` and the button `#idle-more` under the list (`agents_more_idle`) shows them all, by the same rules as `#done-more`. Everybody working, blocked, in a meeting, off or unreadable is always shown.

## 7. Badges: for exceptions only, a word and no shape

A badge exists for exactly three reasons: late, blocked, unreadable. On a healthy board there is no badge on the page. Every state is still a Hebrew word; normal states are plain text (agent: first item of the meta line; task: the "מצב" fact).

`.badge`: `padding: 2px var(--s2); border-radius: var(--r-sm); font-size: var(--fs-sm); font-weight: 700; overflow-wrap: anywhere`. The badge row may wrap under the title (`.card__head { flex-wrap: wrap }`, `.badges { flex: 0 1 auto }`), so text at 200% never makes the page scroll sideways, at 390px or at 320px. No border (no border inside the card's border) and no shape mark.

| Badge | Text | Colours |
|---|---|---|
| `.badge--late` | `task_late` / `task_late_soon` | `--surface` on `--late` (solid, so it reads on the tinted card) |
| `.badge--state[data-kind="blocked"]` | `state_blocked` / `status_blocked` | `--block` on `--block-bg` |
| `.badge--state[data-kind="invalid"]` | `chip_invalid` | `--warn` on `--warn-bg` |

A task can carry both the late and the blocked badge; late comes first.

## 8. Every state

| State | Trigger | What the page shows |
|---|---|---|
| Empty board | `agents` and `tasks` both empty | One block in place of both sections: `empty_board` (`--fs-md`). A single empty list shows `empty_agents` / `empty_tasks` under its heading. |
| Demo mode | `mode == "demo"` | Banner `banner_demo` (warn colours). Stays for as long as demo mode lasts. |
| Stale | `stale == true` | Banner `banner_stale` with the snapshot clock time (`banner_stale_never` when nothing was ever read). Lists stay fully readable; the header line switches to `updated_stale`. |
| Server unreachable | The request fails, or the answer is an error other than 401, 403, 429 | Keep the last rendered data. Banner `banner_offline`. Polling continues; the banner is removed on the next success. Lateness keeps advancing on the page's clock. |
| No permission | HTTP 401 / 403 | `banner_auth`; polling stops; the pause button is hidden; "refresh now" reloads the page. |
| Too many requests | HTTP 429 (this visitor is over the limit) | Keep the data, double the interval until a success, and show `refresh_slow` in the header line. |
| Page fault | The script fails, or the server's answer is not a board | Banner `banner_script`, and the details go to the browser console (`console.error`). Never shown as "no connection". The banner goes away when a later good answer has been drawn without a new fault. |
| Unreadable record | `invalid == true` (no description, not JSON, not an object, too long, or a name that is not an id) | Card stays in its list, last. Title = the name inside `<bdi>`. Badge "לא קריא". No facts, no doing, no meta line. Counted in the banner `banner_problems`. |
| Faulty field | `faults` is not empty | The card is shown in full; only the faulty field is blanked (a text that was too long is shown shortened). A muted last line names the fields by their Hebrew labels (`card_fault` with `field_*`). Lateness, status, deadline and sorting are unaffected. Counted in the banner `banner_faults`. |
| Auto refresh off by flag | `features.auto_refresh == false` | No polling, no pause button. Header line shows `refresh_off`; the `refresh_now` button reloads the data once. |
| Auto refresh paused by the viewer | Pause button pressed (`aria-pressed="true"`), remembered in `localStorage` inside try/catch | Same as above but the button shows `refresh_resume`. This is the WCAG 2.2.2 pause control. |
| Section off by flag | `features.agents == false` or `features.tasks == false` | The whole `<section>` (heading included) is not rendered. The other section takes the full width (max 760px). With tasks off there is no summary line. If both are off: `empty_sections_off`. |

While the page is polling the header says nothing about it (the pause button already does). There is no loading state: the first snapshot is in the HTML.

Banners are plain `<p>` elements, full width, `padding: var(--s3) var(--s4)`, `border-radius: var(--r-md)`, `border: 1px solid currentColor`, each starting with a bold label word so it reads without colour. Order when several apply: page fault, offline/auth, stale, demo, problems, faults.

Refresh: every `refresh_seconds`; skipped while `document.hidden`, immediate on becoming visible. Update the DOM in place, keyed by `data-id` (change text and attributes of existing nodes, add or remove single `<li>`s); never replace a whole list. Relative times and lateness are re-rendered on every tick, also while paused.

## 9. Design tokens

```css
:root {
  color-scheme: light dark;
  /* type */
  --font: system-ui, -apple-system, "Segoe UI", "Noto Sans Hebrew", "Heebo", Arial, sans-serif;
  --font-mono: ui-monospace, "SF Mono", "Cascadia Mono", Consolas, monospace;
  --fs-xs: 0.75rem;   /* 12px: dt labels only */
  --fs-sm: 0.875rem;  /* 14px: meta, chips */
  --fs-base: 1rem;    /* 16px: body, doing */
  --fs-md: 1.125rem;  /* 18px: card titles */
  --fs-lg: 1.375rem;  /* 22px: h2 */
  --fs-xl: 1.625rem;  /* 26px: h1 */
  --lh: 1.5; --lh-tight: 1.25;
  /* space */
  --s1: 4px; --s2: 8px; --s3: 12px; --s4: 16px; --s5: 24px; --s6: 32px; --s7: 48px;
  /* shape */
  --r-sm: 6px; --r-md: 10px; --r-pill: 999px;
  --target: 44px;
  /* light */
  --bg: #F6F3EC; --surface: #FFFDF8; --text: #1F2421; --muted: #5A625C;
  --hair: #DDD8CC; --line: #8A9089; --accent: #1F5F5B;
  --block: #8A4B00;  --block-bg: #F8E7CC;
  --warn: #6B4A00;   --warn-bg: #FBEFC7;
  --late: #A3241B;   --late-bg: #FBE3DF;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #141816; --surface: #1D2320; --text: #E9ECE8; --muted: #A9B1AB;
    --hair: #313934; --line: #727B74; --accent: #7FD1C8;
    --block: #F0B560;  --block-bg: #3A2A0E;
    --warn: #F2CE6B;   --warn-bg: #3A300F;
    --late: #FF9A8F;   --late-bg: #44191A;
  }
}
```

Use: `body` = `--text` on `--bg`. Card = `--surface`, `border: 1px solid var(--hair)` (decorative), `border-radius: var(--r-md)`, `padding: var(--s3) var(--s4)`, no shadow. Badge and banner = `X` text on `X-bg`; the late badge is `--surface` on `--late` (7.31 light, 7.82 dark). Buttons = `--surface` background, `1px solid var(--line)`, `--text`, `min-height: var(--target)`, `min-inline-size: var(--target)`, `padding-inline: var(--s4)`, `border-radius: var(--r-sm)`. Links and focus ring = `--accent`. `h2` has a `1px solid var(--hair)` rule under it, no background. A card has the same 1px border on all four sides; no coloured side stripe anywhere.

### Contrast (WCAG 2.2 AA; ratios computed with the WCAG relative luminance formula)

| Pair (foreground on background) | Light | Dark | Needs |
|---|---|---|---|
| `--text` on `--bg` | 14.22 | 15.04 | 4.5 |
| `--text` on `--surface` | 15.50 | 13.42 | 4.5 |
| `--muted` on `--bg` | 5.68 | 8.16 | 4.5 |
| `--muted` on `--surface` | 6.19 | 7.28 | 4.5 |
| `--muted` on `--late-bg` (meta text on a late card) | 5.14 | 6.83 | 4.5 |
| `--text` on `--late-bg` | 12.87 | 12.59 | 4.5 |
| `--text` on `--warn-bg` | 13.71 | 10.95 | 4.5 |
| `--accent` on `--surface` (links, focus ring) | 7.26 | 9.03 | 4.5 / 3 |
| `--accent` on `--bg` (focus ring) | 6.66 | 10.12 | 3 |
| `--block` on `--block-bg` | 5.60 | 7.57 | 4.5 |
| `--warn` on `--warn-bg` | 7.02 | 8.58 | 4.5 |
| `--late` on `--late-bg` | 6.07 | 7.34 | 4.5 |
| `--late` on `--surface` (summary link) | 7.31 | 7.82 | 4.5 |
| `--line` on `--surface` (button border) | 3.21 | 3.65 | 3 |

Not checked and so not allowed: `--muted` on any `-bg` other than `--late-bg`; `--line` on `--bg` is 2.95 in light, so buttons always sit on `--surface` or carry a `--surface` fill (they do). `--hair` is decorative only and never the sole carrier of meaning.

## 10. Right to left

(Since 2026-12-29 the page speaks English and Hebrew and its direction follows the language: `dir="ltr"` or `dir="rtl"` on the document. What this section says holds in both, because only logical properties are used. The rules for choosing the language are in the README, "Languages"; the switch is in the header's row of buttons.)

- `<html lang="he" dir="rtl">`. Only logical properties: `margin-inline`, `padding-inline`, `border-inline-start`, `inset-inline`, `text-align: start`. No `left`/`right` anywhere in the CSS.
- Task ids, agent ids and file names: `<bdi dir="ltr">T-002</bdi>` (file names of invalid cards: plain `<bdi>`, direction auto). Without isolation the hyphen can reorder to `002-T`.
- Clock times and dates: `<time dir="ltr" datetime="ISO">07:20</time>`, with `time { unicode-bidi: isolate; }`.
- Numbers inside Hebrew sentences ("לפני 2 דקות", "30 דקות") need no wrapper. Free text from Drive (`doing`, titles, roles) goes in an element of its own whose `dir` is set by the majority of its letters, like its `lang` (`strings.said`, `setSaid` in the scripts), so an English sentence reads correctly, and so does a Hebrew one that begins with a Latin name ("PayPal נבדק."). `dir="auto"`, which goes by the first letter, only for a text with no Hebrew or Latin letter.
- All of it is inserted with `textContent`, never `innerHTML`.
- The diamond and other marks are symmetric, so nothing needs mirroring.

## 11. Accessibility

- One `h1`; each section an `h2` tied to its `<section>` with `aria-labelledby`; each card title an `h3`. Lists are real `<ul>`/`<li>`; task facts are a `<dl>`.
- **The accessibility menu** is on every page (`docs/office-spec.md`, section 20). It is an addition: this section holds with the menu untouched.
- Skip link `skip_to_content` as the first focusable element, visible on focus.
- **Live region:** the lists are not live regions. `#live` (`role="status"`, polite, atomic, visually hidden) exists in the HTML from the first render. After each refresh the JS compares the new snapshot with the previous one and writes one short sentence only if something changed: a task changed status (`live_task_status`), a task became late (`live_task_late`), data became stale or recovered (`live_stale`, `live_fresh`). Several changes in one refresh: the first two joined by a period, then `live_more`. No change: leave the region untouched. Nothing is announced on the first load.
- Focus: `:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }` on every interactive element; never `outline: none`. Sticky column must not cover focused items (`scroll-margin-block-start: var(--s6)` on cards and headings).
- Target size: buttons and the summary link at least 44x44px (`--target`), which exceeds the 24px AA minimum. Cards are not clickable.
- Motion: none by default except a 150ms background fade when a card's status changes; inside `@media (prefers-reduced-motion: reduce)` set `transition: none; animation: none; scroll-behavior: auto`.
- Text resizes to 200% and reflows at 320px with no horizontal scroll: no fixed heights on cards, `overflow-wrap: anywhere` on free text, sizes in `rem`.
- An automatic check (axe-core) runs on every page and state in both engines (`tests/test_axe_browser.py`).
- `.sr-only`: `position:absolute; inline-size:1px; block-size:1px; overflow:hidden; clip-path: inset(50%); white-space:nowrap;`.
- `<title>` = `app_title`; when any task is late, prefix `title_late_prefix` so the browser tab shows it too.

## 12. Strings (one module, `app/strings.py`; `{n}`, `{id}`, `{time}`, `{rel}`, `{dur}`, `{fields}`, `{status}` are placeholders)

| id | English | Hebrew |
|---|---|---|
| `app_title` | Team board | לוח הצוות |
| `title_late_prefix` | ({n} late) | ({n} באיחור) |
| `skip_to_content` | Skip to content | דילוג לתוכן |
| `updated_at` | Updated {rel} | עודכן {rel} |
| `updated_unknown` (nothing read yet) | Updated at an unknown time | זמן העדכון לא ידוע |
| `updated_stale` | Data from {time} | נתונים מ-{time} |
| `refresh_off` | Auto-refresh is off | רענון אוטומטי כבוי |
| `refresh_slow` | Too many requests from here, refreshing more slowly | יותר מדי בקשות מכאן, הרענון מואט |
| `refresh_pause` | Pause refresh | השהיית רענון |
| `refresh_resume` | Resume refresh | המשך רענון |
| `refresh_now` | Refresh now | רענון עכשיו |
| `h_agents` | The team | הצוות |
| `h_tasks` | Tasks | משימות |
| `summary_late` | {n} tasks late | {n} משימות באיחור |
| `summary_late_one` | 1 task late | משימה אחת באיחור |
| `state_idle` | Free | פנוי |
| `state_working` | Working | בעבודה |
| `state_blocked` | Stuck | תקוע |
| `state_off` | Off | לא פעיל |
| `status_todo` | To do | לביצוע |
| `status_doing` | In progress | בעבודה |
| `status_review` | In review | בבדיקה |
| `status_done` | Done | הושלמה |
| `status_blocked` | Blocked | חסומה |
| `chip_invalid` | Unreadable | לא קריא |
| `agent_task` | Task {id} | משימה {id} |
| `agent_quiet` | No update for a long time | אין עדכון זמן רב |
| `label_status` | Status | מצב |
| `label_owner` | Owner | אחראי |
| `label_reviewer` | Reviewer | בודק |
| `label_estimate` | Estimate | הערכה |
| `label_deadline` | Deadline | דדליין |
| `label_actual` | Actual | בפועל |
| `value_missing` | — | — |
| `dur_min_one` | 1 minute | דקה אחת |
| `dur_min` | {n} minutes | {n} דקות |
| `dur_hour_one` | 1 hour | שעה |
| `dur_hour_two` | 2 hours | שעתיים |
| `dur_hours` | {n} hours | {n} שעות |
| `task_late` | {dur} late | באיחור של {dur} |
| `task_late_soon` | Less than a minute late | באיחור של פחות מדקה |
| `agents_more_idle` | {n} more are free | עוד {n} פנויים |
| `agents_more_idle_one` | 1 more is free | עוד אחד פנוי |
| `tasks_more_done` | {n} more finished tasks | עוד {n} משימות שהושלמו |
| `tasks_more_done_one` | 1 more finished task | עוד משימה אחת שהושלמה |
| `card_fault` | Invalid field: {fields} | שדה לא תקין: {fields} |
| `field_role` | role | תפקיד |
| `field_dept` | department | מחלקה |
| `field_state` | state | מצב |
| `field_task` | task | משימה |
| `field_doing` | what it is doing | תיאור העבודה |
| `field_updated` | update time | זמן העדכון |
| `field_status` | status | מצב |
| `field_owner` | owner | אחראי |
| `field_reviewer` | reviewer | בודק |
| `field_estimate_min` | estimate | הערכה |
| `field_deadline` | deadline | דדליין |
| `field_started` | start time | זמן ההתחלה |
| `field_finished` | finish time | זמן הסיום |
| `field_actual_min` | actual time | בפועל |
| `field_id` | id | מזהה |
| `task_over_estimate` | (over the estimate) | (מעל ההערכה) |
| `rel_now` | just now | עכשיו |
| `rel_min_one` | 1 minute ago | לפני דקה |
| `rel_min` | {n} minutes ago | לפני {n} דקות |
| `rel_hour_one` | 1 hour ago | לפני שעה |
| `rel_hour_two` | 2 hours ago | לפני שעתיים |
| `rel_hours` | {n} hours ago | לפני {n} שעות |
| `rel_yesterday` | yesterday | אתמול |
| `rel_days` | {n} days ago | לפני {n} ימים |
| `rel_unknown` | at an unknown time | זמן לא ידוע |
| `empty_board` | The board is empty | הלוח ריק |
| `empty_agents` | No employees on the board. | אין עובדים בלוח. |
| `empty_tasks` | No tasks on the board. | אין משימות בלוח. |
| `empty_sections_off` | All parts of the board are switched off. | כל חלקי הלוח כבויים. |
| `banner_demo` | Demo mode: the data here is sample data only, not from the real board. | מצב הדגמה: הנתונים כאן לדוגמה בלבד, לא מהלוח האמיתי. |
| `banner_stale` | Old data: no connection to the board source. Showing the last state that was read, from {time}. | נתונים ישנים: אין חיבור למקור הלוח. מוצג המצב האחרון שנקרא, משעה {time}. |
| `banner_stale_never` | No data: no connection to the board source, and nothing has been read from it yet. | אין נתונים: אין חיבור למקור הלוח, ועדיין לא נקרא ממנו דבר. |
| `banner_offline` | No connection to the server: showing the last state that was loaded. Trying again. | אין חיבור לשרת: מוצג המצב האחרון שנטען. מנסה שוב. |
| `banner_auth` | No access: sign in the way you did the first time, or ask whoever runs this board. | אין הרשאה: היכנסו כמו בפעם הראשונה, או פנו למי שמפעיל את הלוח. |
| `banner_problems` | Note: {n} unreadable files. | לתשומת לב: {n} קבצים לא קריאים. |
| `banner_problems_one` | Note: 1 unreadable file. | לתשומת לב: קובץ אחד לא קריא. |
| `banner_faults` | Note: {n} files have an invalid field. | לתשומת לב: שדה לא תקין ב-{n} קבצים. |
| `banner_faults_one` | Note: 1 file has an invalid field. | לתשומת לב: שדה לא תקין בקובץ אחד. |
| `banner_script` | A fault in the page: the data was not shown properly. Details are in the browser console. | תקלה בדף: הנתונים לא הוצגו כמו שצריך. הפרטים במסוף הדפדפן. |
| `live_task_status` | Task {id} is now: {status} | משימה {id} עברה למצב {status} |
| `live_task_late` | Task {id} is late | משימה {id} באיחור |
| `live_stale` | The data is old, no connection to the board source | הנתונים ישנים, אין חיבור למקור הלוח |
| `live_fresh` | The connection is back, the data is up to date | החיבור חזר, הנתונים מעודכנים |
| `live_more` | and {n} more changes | ועוד {n} שינויים |
| `live_more_one` | and 1 more change | ועוד שינוי אחד |

Rules for the helpers:
- **Relative time** (`rel_*`), from seconds since the timestamp: under 60s `rel_now`; 1 min `rel_min_one`; 2 to 59 min `rel_min`; 60 to 119 min `rel_hour_one`; 120 to 179 min `rel_hour_two`; 3 to 23 h `rel_hours`; 24 to 47 h `rel_yesterday`; then `rel_days`. Missing or unparseable timestamp, or one in the future by more than a minute: `rel_unknown`. Always inside `<time datetime>` with the absolute time in the `title` attribute.
- **Duration** (`dur_*`, used by estimate, actual and late): 1 `dur_min_one`; 2 to 119 `dur_min`; from 120, whole hours rounded down: 2 `dur_hour_two`, else `dur_hours`. (60 to 119 stay in minutes: "90 דקות".) `dur_hour_one` is reserved for later use.
- **Summary line**: only the late count (`summary_late`, `summary_late_one`), as a link to the tasks; the line is hidden when no task is late.
- The banners' first words, up to the colon, are wrapped in `<strong>`.
- **Late text**: `task_late` with a duration from one minute on; `task_late_soon` in the first minute (never "0 minutes").

## 13. Not decided here

- Exact JSON field names for `stale`, `snapshot_at`, `features` and `invalid` (section 2): owned by T-002. The page needs those facts under whatever name.
- Whether the server renders the first snapshot into the HTML (then the loading state is never seen) or the page starts empty and fetches. Both work with this spec; server rendering is preferred, so the page is readable without JS.
