# The 3D office: spec (T-010)

Owner: designer. Reviewer: manager. The developer builds from this file; it contains no product code.
New page `/office`, same service, same `/api/board` data and polling, same token gate, same strict CSP, same strings module. Read-only.
A fix round after the fourth review (docs/review.md, O1 to O10) changed how the scene is first seen and labelled; section 13 lists those changes, and where they differ from sections 2 to 8, section 13 holds.
Two decisions by the operator on 2026-12-29 override the first draft and are written into sections 1, 4, 5, 7, 10 and 12: movement on touch is a setting (tap to walk, or a joystick), and figures are dressed by rank and department.
Files: `app/templates/office.html`, `app/static/office.css`, `app/static/office.js` (`<script type="module">`), `app/static/vendor/three.module.min.js` (three.js core only, one pinned release, source and checksum recorded in `docs/packages.md`; no add-ons, loaders, fonts or controls from its examples).
Tokens, banners, badges, time and duration helpers, bidi rules and focus style are the ones in `docs/design.md`. The eighteen rules in `docs/design-changes.md` apply to every overlay.

## 0. Direction

**An architect's paper model of an office that you walk through at eye level.** Flat matte surfaces in the page's own paper and ink tokens, simple rounded figures that really walk and sit, no textures, no shadows, no glow; the only colours with a meaning are the red of a late task and the amber of a blocked agent, and both always come with words.

Colours in the scene are read from the CSS tokens at start and again when `prefers-color-scheme` changes (`getComputedStyle(document.documentElement).getPropertyValue("--bg")` and so on), and are given to the library as sRGB colours with sRGB output, so the canvas's `--bg` is the same colour as the page's. Floor `--surface`, sky and outside `--bg`, walls, desks and dividers `--hair`, figure bodies `--muted`, hair and eyes `--text`, monitors `--line` (owner not working) or `--accent` (owner working).

## 1. Data

### 1.1 What the developer adds to `/api/board`

| Where | Field | Type and rule |
|---|---|---|
| agent | `state` | adds the value `meeting` to `idle`, `working`, `blocked`, `off` |
| agent | `rank` | `manager` or `worker`; missing means `worker`; anything else is `worker` and a fault |
| agent | `tokens` | whole number, 0 or more, or `null` |
| agent | `actions` | whole number, 0 or more, or `null` |
| agent | `returns` | whole number, 0 or more, or `null`: times the reviewer sent the agent's work back |
| agent | `lessons` | list of at most 5 texts, each at most 200 characters, written by the manager in the agent's board record as `"lessons":["…"]`; missing means `[]` |
| top | `features.office` | boolean, from `FEATURE_OFFICE` |

All five agent fields are validated and cleaned like the existing ones; a bad value is `null` (or `[]`) and is named in `faults`.

### 1.2 Derived on the page

- **Late agent**: an agent that owns (`owner == agent.id`) at least one task with `overdue == true`. Its late text uses the largest `late_min` among them (`task_late` / `task_late_soon`).
- **Trouble order** (used by the wall and the panel): late (largest `late_min` first), `blocked`, unreadable, `working`, `meeting`, `idle`, `off`; ties by `id`, so the order is the same in every language.
- **Spot number**: an agent's index in the list of all agents sorted by `id` in plain code-unit order.

## 2. Floor plan

Units are metres. Plan coordinates are `(x, z)`: `x` grows east, `z` grows south, `y` is up. The floor is the rectangle `x 0..30`, `z 0..24`. Rooms are along the north side, desks fill the rest, the visitor enters from the south.

```
z=0  +--------+--------------+--------+
     | CEO    | meeting hall | break  |
z=6  +--[d]---+-----[d]------+--[d]---+     [d] = door, 1.6 m wide
z=8  ============ cross aisle ==========
     | zone 1 | zone 0 | zone 2 |
z=13 ============ cross aisle ==========
     | zone 4 | zone 3 | zone 5 |
z=18 ============ cross aisle ==========
     | zone 7 | zone 6 | zone 8 |
z=23 ============ cross aisle ==========   visitor starts at (15, 23)
z=24 +---------------------------------+
     x=0      x=10     x=20     x=30      spines (north-south aisles) at x=10 and x=20
```

| Place | Rectangle | Details |
|---|---|---|
| CEO room | `x 0..8`, `z 0..6` | Door centre `(4, 6)`. Screen wall on the north wall: `x 1..7`, `y 0.6..2.4`, at `z 0.15`. Desk box `x 3.3..4.7`, `z 2.2..2.9`, height 0.75. Visitor spot `(4, 4.6)` facing north. |
| Meeting hall | `x 8..22`, `z 0..6` | Door centre `(15, 6)`. A plain board on the north wall, `x 11..19`. 36 standing spots facing north: `x = 9.5 + i` (i 0..11), `z = 1.6 + 1.2k` (k 0..2); spot number = `12k + i`. |
| Break corner | `x 22..30`, `z 0..6` | Door centre `(26, 6)`. Counter box `x 22.5..29.5`, `z 0.2..0.8`, height 0.9. 40 standing spots facing south: `x` = 22.6, 23.45, 24.3, 25.15, then 26.85, 27.7, 28.55, 29.4 (i 0..7), `z = 1.6 + 0.9k` (k 0..4); spot number = `8k + i`. Between the fourth and the fifth is the free way from the door to the counter (section 19). |
| Entrance | south door, centre `(15, 24)` | 8 waiting spots just inside, facing north: `x = 12.2 + 0.8j` (j 0..7), `z = 22.4`. |
| Zone cell `(c, r)` | `x 10c..10c+10`, `z 8+5r..13+5r`, c and r 0..2 | One department. See below. |
| Cross aisles | lines `z = 8, 13, 18, 23`, `x 0.5..29.5` | Agents walk only here and on the spines. |
| Spines | lines `x = 10` and `x = 20`, `z 8..23` | Join the cross aisles. |

**Walls.** Outer walls and the walls at `z = 6`, `x = 8`, `x = 22` are 0.2 thick and 1.2 high (a model, so nothing hides the floor), with door gaps at `x 3.2..4.8`, `14.2..15.8`, `25.2..26.8` on `z = 6`. Only the CEO room's north wall is 2.6 high, to carry the screens. No ceiling.

**Departments to zones.** Take the distinct `dept` values of all readable agents, sort them in code-unit order, and give them cells in this order of `(c, r)`: `(1,0) (0,0) (2,0) (1,1) (0,1) (2,1) (1,2) (0,2) (2,2)`, so the row nearest the rooms fills first. An agent whose `dept` is empty or faulty belongs to the department `office_dept_none`, sorted last. A department with more than 8 agents takes the next free cell as well. Each used cell has its name written flat on the floor: a 4 x 0.8 plane centred at local `(5, 0.5)`, readable when facing north. The three rooms are labelled the same way at `(door x, 6.9)`.

**Desks.** Inside a cell with origin `(X, Z) = (10c, 8+5r)`, slot `k` (0..7) has `col = k mod 4`, `row = floor(k / 4)`:

| | Row 0 | Row 1 |
|---|---|---|
| Desk centre | `(X + 2 + 2col, Z + 2.15)` | `(X + 2 + 2col, Z + 2.85)` |
| Seat (where the agent sits or stands) | `(X + 2 + 2col, Z + 1.45)`, facing south | `(X + 2 + 2col, Z + 3.55)`, facing north |
| Approach point (0.55 in front of the chair) | `(X + 2 + 2col, Z + 0.9)` | `(X + 2 + 2col, Z + 4.1)` |
| Aisle anchor | `(X + 2 + 2col, Z)` | `(X + 2 + 2col, Z + 5)` |

Desk: box 1.4 x 0.05 x 0.7 at height 0.75 on a box leg panel. Monitor: box 0.5 x 0.32 x 0.04 on the desk, facing the seat. Chair: seat box 0.45 x 0.06 x 0.45 at height 0.44 with a back 0.45 x 0.45 x 0.05. The two rows stand back to back. A low divider (0.1 thick, 0.9 high) closes the block on its west and east ends, local `x = 1` and `x = 9`, `z 1.2..3.8`.

**Desk assignment.** Within a department, agents sorted by `id` take slots 0, 1, 2… Agents in state `off` keep their desk (it is drawn, empty). Only desks that have an owner are drawn. Adding an agent or a department can move others one place over; that is accepted.

## 3. Where each agent is

| State | Place | Pose and marks |
|---|---|---|
| `working` | own seat | sitting, facing the monitor, hands forward; monitor lit (`--accent`) |
| `blocked` | own approach point | standing beside its chair, facing the monitor; blocked strip on the bubble |
| `idle` | break corner, spot = its spot number | standing |
| `meeting` | meeting hall, spot = its spot number | standing |
| `off` | not in the office | no figure; desk empty, monitor `--line` |
| state faulty or unknown | entrance waiting spot (next free) | standing; the bubble's second line is `value_missing`. An agent is never put in a place the data does not say. |
| unreadable record (`invalid`) | not in the office | listed in the panel only, with the badge "לא קריא" |

If a spot number is beyond the room's spots, or the entrance spots are full, the agent stands at its own approach point instead.

**First load:** every figure is created already in its place and pose. Nobody walks in.

**Walking when the state changes.** Every move is played through its phases; nothing snaps.
1. **Stand up** (only from sitting, 0.4 s): the figure rises and steps to its approach point.
2. **Walk** along the route at 1.8 m/s, legs and arms swinging (section 4), turning to face its direction of travel at each corner (0.15 s).
3. **Arrive**: turn to the place's facing (0.15 s).
4. **Sit down** (only to `working`, 0.4 s): from the approach point onto the chair.

- Every place has an aisle anchor on a cross aisle: a seat's is in the table above; a room spot's is `(door x, 8)`, reached through the door point `(door x, 5.5)`; an entrance spot's is `(its x, 23)`.
- Route from A to B, straight segments only: A → (approach point or door point) → anchor A → [only if the two anchors are on different cross aisles: along A's aisle to a spine, along the spine, onto B's aisle; pick the spine, `x = 10` or `x = 20`, with the smaller total distance] → anchor B → (door point or approach point) → B. Routes never cross a desk block.
- State changes mid-walk: the figure finishes the segment it is on, and a new route is computed from that corner. A figure in the middle of standing up or sitting down finishes that first.
- Figures do not collide with each other or with the visitor.
- An agent that turns `off` walks to the south door `(15, 23.8)` and is removed; one that comes back from `off` appears there and walks in.
- A walk that has not finished after 45 s, and every walk in progress when the tab becomes visible again, ends at once with the figure in place and pose.

## 4. The figure and the bubble

**Figure** (standing height 1.66, flat shaded, rounded parts: cylinders with 8 sides). Parts are separate meshes so they can move; all share one material, with the darker hair and eyes as vertex colours.

| Mesh | Made of | Size | Pivot and place |
|---|---|---|---|
| body | torso cylinder; head; hair cap; two eyes | torso radius 0.17, height 0.55, centre `y 1.075`; head: icosahedron detail 1, radius 0.14, centre `y 1.52`; hair: the upper half of a sphere radius 0.15 on the head; eyes: two boxes 0.03 on the head's front | moves as one |
| arm, left and right | cylinder | radius 0.05, length 0.50 | pivot at the shoulder `(±0.23, 1.33, 0)`, hanging down |
| leg, left and right | cylinder | radius 0.07, length 0.80 | pivot at the hip `(±0.085, 0.80, 0)`, hanging down |
| sitting legs | two thighs (length 0.42, pointing forward at `y 0.50`) and two shins (length 0.45, hanging from the knees), merged | radius 0.07 | hidden unless sitting |

- **Walking:** legs swing ±30 degrees at the hip and arms ±25 degrees at the shoulder, opposite to each other, one full cycle every 0.8 s; the body bobs 0.02. Standing still: all at rest.
- **Sitting:** the body and arms drop 0.33, the two standing legs are hidden and the sitting legs shown (swapped at the midpoint of the 0.4 s move), arms rotate 60 degrees forward to the desk.
- **The eyes** show which way a figure faces.
- **Clothes** (the operator's decision, 2026-12-29; it replaces "no clothes" in section 12). The torso is the top. Each department has its own top colour from a fixed palette of nine (`--dept-0` to `--dept-8` in `office.css`, mid tones that read on the light floor and on the dark one), given in the order the departments get their zones, **and** its own chest emblem shape in `--emblem`, so a department is never told by colour alone: disc, square, triangle, diamond, bar across, bar down, cross, two dots, ring. A worker (`rank` `worker`) wears the plain top with sleeves in the same colour. A manager (`rank` `manager`) wears a jacket over it: an open-fronted shell in `--jacket` (darker than the shirt) with two lapels and square shoulders, jacket-coloured sleeves, and the department-coloured shirt and its emblem showing in the opening. Head and legs stay `--muted`. Cost: about 40 triangles more for a manager and at most 24 for an emblem; no extra draw call, since clothes are vertex colours in the figure's existing body mesh.
- **Hair:** one of four cap shapes (short, with a back, with a side part, none), picked by the agent's spot number modulo 4. It only keeps neighbours from looking cloned and carries no meaning.
- **Telling people apart** never depends on colour alone or on the hair: who it is = the first line of the bubble (the role); which department = the zone, its floor label, the top colour and the emblem shape; manager or worker = the jacket, and the words on the card; what it is doing = place, pose and the bubble's second line.
- **Hit box** for taps and clicks: an invisible box 0.8 x 1.9 x 0.8 around the figure, plus the bubble.

**Bubble.** A camera-facing sprite 2.0 wide x 0.75 high, its bottom edge 1.85 above the figure's feet (1.55 when sitting). Its picture is a 512 x 192 canvas drawn by the script, redrawn only when its text changes:
- Background `--surface`, one 2px outline `--line`, corner radius 16px, text `--text`, font `--font`.
- Line 1: `role`, weight 600, 36px. Lines 2 and 3: the `doing` sentence, 28px, wrapped by measured width to at most two lines, the second ending in "…" when cut. When `doing` is empty: the state word (`state_idle`, `state_meeting`, `state_working`).
- Lines start at the right padding on a Hebrew page and at the left padding on an English one (`ctx.textAlign`). `ctx.direction` follows the majority of the whole text's letters, whichever the page's language, and is the same for all its lines. (Until 2026-12-29 the page was Hebrew only.) Task ids are not put in the bubble.
- **Exception strip:** a late agent's bubble has a solid strip across its top, 44px high, `--surface` text on `--late`, with the late text ("באיחור של 7 דקות"). A blocked agent's has the same strip in `--block` on `--block-bg` with "תקוע". Late and blocked together: the late strip, and "תקוע" becomes line 2.
- **Close up** (added in the build): nearer than about 3 m on a narrow screen a full-size bubble is wider than the view, so the sprite is scaled down to at most 82% of the view's width at its distance (never below 30% of its size).
- **When it hides:** a bubble is drawn only between 1.2 m and 16 m from the visitor (closer than 1.2 m it would fill the screen), and only for the 12 nearest figures. A late or blocked agent farther than 16 m shows the strip alone, as a sprite 2.0 x 0.2, at any distance, so trouble is visible across the office. No bubble for `off`.
- Nothing pulses, blinks or glows.

## 5. Moving around as the CEO

First person, at eye level. There is no visitor figure.

| | Value |
|---|---|
| Start | `(15, 23)`, facing north, pitch 8 degrees down |
| Eye height | 1.6 |
| Field of view | 60 degrees vertical; 75 when the canvas is taller than it is wide |
| Walk speed | 3 m/s; turning by keys 90 degrees/s |
| Pitch limits | 35 down to 20 up; no roll |
| Collision | the visitor is a circle of radius 0.3. Solid: walls (with their door gaps), one box per used zone (`x X+1..X+9`, `z Z+1.2..Z+3.8`), the CEO desk, the counter. Move on `x` and `z` separately and drop the part that would enter a solid, so the visitor slides along it. Figures are not solid. |
| Bounds | `x 0.3..29.7`, `z 0.3..23.7` |
| Jumps | a jump (the CEO room button, a chosen employee) sets the position directly. It is not a step, and collision must not undo it or pull it back. |

**Touch: a setting with two options** (the operator's decision, 2026-12-29; it replaces "no joystick" in section 12). The panel has one plain control, `move_setting` ("תנועה"), a group of two radio buttons: `move_tap` ("נגיעה במקום", the default) and `move_stick` ("ג'ויסטיק"). The choice is remembered on the device (`localStorage`, inside try/catch; without it the default applies) and takes effect at once.
- **Joystick chosen:** one stick, 132px, at the bottom inline start, is the only extra thing on the scene. Pushing it walks (up is forward, sideways steps sideways, at walk speed times the push); dragging anywhere else looks around; a tap on a figure still opens its card; a tap on the floor does nothing.
- **Tap to walk chosen:** as follows. It works with one thumb and leaves the screen empty, and a tap is already how a figure is opened.
- Drag (moved more than 8px): turns the view, 0.25 degrees per px sideways and 0.2 up and down. With a finger or pen the scene follows the finger (drag right, the view turns left).
- Tap on a figure or bubble within 14 m: opens its card. Any other tap on the floor: walk there in a straight line at walk speed, sliding along solids, stopping on arrival or after 1 s without progress. A new tap replaces the target; a drag does not cancel it.
- Order of a tap: figure first, then floor.
- No pinch, no double tap. `touch-action: none` on the canvas.

**Mouse and keyboard.**
- Mouse: click to walk or open, as a tap. Mouse drag turns the view toward the drag (drag right, the view turns right): the opposite of the finger, which is what each hand expects. No pointer lock.
- The canvas is focusable (`tabindex="0"`, name `office_title`, description `office_keys` in a visually hidden element). With focus: Up or W forward, Down or S back, Left and Right turn, A and D step sideways, Enter or Space opens the card of the figure closest to the centre of the view (within 6 m and 15 degrees). While the canvas has keyboard focus that figure's bubble outline is 4px `--accent`.
- Everything the canvas does is also reachable without it: the panel in section 6 lists every employee as a link.

**What is on the screen** (HTML over the canvas). Only two things, always:
- top, inline end: the link `nav_list` to `/`;
- bottom, centred: the one primary button `#ceo-go`, filled `--accent` with `--surface` text (7.26 light, 9.03 dark), at least 44px high.

The `h1` (`office_title`) is visually hidden. The "updated" text and the pause button (same ids, strings and behaviour as the list page) are in the panel's foot, not on the scene. A banner appears only when there is something wrong (section 8). No hints, compass, clock, minimap or counters.

- `office_ceo_go` ("חדר המנכ״ל"): remembers where the visitor stands, moves the view to the CEO room spot facing the screen wall (0.6 s straight glide), and opens the panel. When the panel is a bottom sheet it covers the lower part of the view, so there the visitor looks 24 degrees down, which puts the screen wall in the part that stays visible above the sheet (added in the build); with the side column the pitch is 4 degrees up.
- While the visitor is inside the CEO room the same button reads `office_ceo_back` ("חזרה למשרד") and returns to the remembered position, or to the start if there is none.

**Low screens** (a phone on its side, height under 460px): the sheets in sections 6 and 7 are a 320px column at the inline end instead of a bottom sheet, and the button sits at the bottom inline start.

**Reduced motion** (`prefers-reduced-motion: reduce`): agents do not walk, they are in the new place and pose on the next frame; the glide to the CEO room, the jump to an agent and tap-to-walk are instant cuts. Looking around and walking by keys stay, since the viewer drives them.

## 6. The CEO room

**In 3D: the screen wall.** One plane, 6 x 1.8, with one canvas picture (2048 x 614), redrawn only when the data changes. A grid of 7 columns, one tile per agent in trouble order, at most 42 tiles. A tile: the role (bold) and under it the state word; a late tile is filled `--late` with `--surface` text and shows the late text; a blocked tile is filled `--block-bg` with `--block` text. Right to left: the first tile is top right. The wall is the room's furniture; the panel is where things are read and chosen.

**Overlay: the panel "כל העובדים"** (`<dialog id="panel">`, opened with `showModal()`; a bottom sheet up to 70% of the height on a phone, a 380px column at the inline end from 900px; the backdrop is transparent so the office stays visible).

```html
<dialog id="panel" aria-labelledby="panel-h">
  <div class="sheet__head"><h2 id="panel-h" tabindex="-1">כל העובדים</h2><button class="btn" data-close aria-label="סגירה">✕</button></div>
  <ul class="rows">
    <li class="row" data-id="developer">
      <a class="row__link" href="#a-developer"><bdi>מפתח</bdi></a>
      <span class="badges"><span class="badge badge--late">באיחור של 7 דקות</span></span>
      <p class="row__meta"><span>עובד</span><span>משימה <bdi dir="ltr">T-003</bdi></span><span>דדליין <time dir="ltr">06:54</time></span></p>
    </li>
  </ul>
  <button class="btn" id="panel-more" hidden></button>
  <p class="panel__note" hidden></p>
  <p class="sheet__foot"><span id="updated">…</span> <button class="btn" id="refresh-toggle">…</button> <button class="btn" id="refresh-now" hidden>…</button></p>
</dialog>
```

- Rows are in trouble order. The meta line is plain muted text: state word · `agent_task` · `label_deadline` and the clock time of the current task (parts that are missing are left out). A badge appears only for late, blocked ("תקוע") or unreadable ("לא קריא"); a blocked row does not repeat the state word.
- The whole row is the link: `.row { position: relative }`, `.row__link::after { content: ""; position: absolute; inset: 0 }`, focus shown on the row with `.row:has(.row__link:focus-visible)`. No click handler on the row. Rows are separated by a 1px `--hair` rule, with no box around each row.
- Choosing a row sets the address to `/office#a-{id}`. On that address (also when the page is opened with it): the panel closes, the view is taken to 2.5 m in front of the agent's place, facing it, and the agent's card opens. For an `off` or unreadable agent the view does not move. **From above, or from more than 8 m away (`FAR_WAY`), there is no flight:** the last picture stays until the new one is drawn and then fades in 180 ms (`FADE`), so the part of the scene beside the card is never empty; a flight showed the sky or the ground outside the walls on the way. A shorter way at eye level is a glide of 0.6 s. With reduced motion or "Stop motion" both are a plain cut.
- `off` agents are not listed until `#panel-more` is pressed (`office_more_off`).
- `.panel__note` shows `office_not_shown` only when the cap in section 9 left agents out of the scene.

## 7. The employee card

`<dialog id="card" aria-labelledby="card-h">`, same sheet as the panel, same close rules. Only one of the two dialogs is ever open; neither opens on top of the other.

Order, top to bottom:

1. Head: `<h2 id="card-h" tabindex="-1">` the role; the badges (late, blocked, unreadable); the close button `card_close`.
2. The `doing` sentence in full (its `dir` by the majority of its letters), omitted when empty.
3. The meta line: "בעבודה · צוות · פיתוח · לפני 2 דקות" (state word, the rank in words: `rank_manager` or `rank_worker`, department, relative update time; `agent_quiet` when it applies).
4. `<h3>` `h_tasks` ("משימות") and a list: the agent's current task first, then its other late tasks, at most 3 lines. Each line: `<bdi dir="ltr">T-003</bdi>` title · "דדליין" clock time · the late badge when that task is overdue. Omitted when there is nothing to list.
5. `<dl class="facts">`, three facts. A fact whose value is `null` or absent is left out; if all three are, the `dl` is left out.

   | `dt` | `dd` |
   |---|---|
   | `label_tokens` "טוקנים" | the number grouped as `Intl.NumberFormat("he-IL")` does, inside `<bdi dir="ltr">`: `200,507` |
   | `label_actions` "פעולות" | the number, same format: `18` |
   | `label_returns` "החזרות" | 0: `returns_none` "לא הוחזר"; 1: `returns_one` "הוחזר פעם אחת"; else `returns_many` "הוחזר {n} פעמים" |

6. `<h3>` `h_lessons` ("לשיפור") and a `<ul>` of the lessons, each in a `<bdi>` with its own `dir`; the line and its dot stay at the page's side. Omitted when `lessons` is empty.
7. `card_fault` line, as on the list page, when the record has faulty fields.

An unreadable agent's card has only the head with its badge: the name the team's table has for that id, in the page's language, or the id when the table does not know it.

**Opening and closing.**
- Opens from: a tap or click on a figure or bubble; Enter or Space on the canvas; a row of the panel; the address `#a-{id}`. Each sets the address to `#a-{id}`.
- Closes with: the close button, Esc, a tap or click outside the sheet. Closing clears the `#…` from the address with `history.replaceState`.
- Focus: on open, to the dialog's heading. On close, back to what opened it: the canvas, or the `#ceo-go` button if it was opened from the panel.
- The card's content is updated in place on every refresh while it is open; it does not close when the agent's state changes.

## 8. States of the page

| State | What is shown |
|---|---|
| Loading the 3D | The link and the button are in the HTML from the server. In the canvas's box, one skeleton: the upper 45% `--bg`, the lower 55% `--surface` (a horizon, the shape of the scene to come) with the plain text `office_loading`. The canvas is `hidden` until its first frame is drawn, then the two are swapped once. The scene waits for the stylesheets, whose colours, letters and sizes it is built with, 3 s at most (`STYLE_WAIT`), and half a second where the colours and letters are there and only another one is missing. One that is still missing then is asked for once more, and the scene is painted and framed again when it comes; when the colours never come, the next row holds. |
| WebGL missing, the library fails to load, the context cannot be created, or a lost context is not restored within 3 s | The skeleton is replaced by one line, `office_no_3d`, followed by the link `nav_list` to `/`. The `#ceo-go` button is hidden. No automatic redirect. The same line and link are in a `<noscript>`. |
| `a11y-first.js` or `a11y.css` does not load, and the visitor has saved choices | The notice `live_a11y_failed`, on the list and the error pages too. Without saved choices nothing is said: nothing is missing. It goes when the file comes after all. |
| The script throws, at start or inside a frame | The banner `banner_script`, and the details go to `console.error`. Never a frozen or blank canvas with no message. |
| Stale, demo, offline, no permission, too many requests, unreadable or faulty records | The same banners, strings and rules as `docs/design.md` section 8, in a `#banners` block at the top. The scene keeps the last data; nothing is dimmed. |
| Refresh paused or off | As on the list page. Figures stay where they are. |
| `FEATURE_OFFICE` off, or `FEATURE_AGENTS` off | `/office` answers 404 with `error_not_found`, and the list page has no link to it. |
| `FEATURE_TASKS` off | The office works without deadlines, late strips or task lines. |
| Zero agents | The rooms and aisles are drawn, no desks; the line `empty_agents` at the top. The panel shows the same line. |
| More agents than the cap | See section 9. |

Links between the two pages: the list page's header gets the link `nav_office` to `/office` when `features.office` is true; the office has `nav_list` to `/`. The list page is the accessible equivalent and says everything the office does: the rank in the meta line, and the numbers and what to improve under "More details" (`card_more`).

Screen readers: the same `#live` region and rules as the list page, plus `live_agent_state` when an agent's state changes. Page title: `office_title`, with `title_late_prefix` when a task is late.

For page tests: the script exposes one read-only handle, `window.__office`, with each figure's id, place, position and phase, so a headless test can check where everyone ended up without looking at pixels.

## 9. Performance budget (mid-range phone)

| Item | Budget |
|---|---|
| Triangles in view | at most 30,000 (expected about 16,000 with 28 agents; a figure is about 300) |
| Draw calls | at most 220 with 28 agents; never above 300 |
| Frame rate | at least 30 frames a second while something moves |
| Shadows | none; no shadow maps, no blob shadows |
| Lights | one hemisphere light and one directional light; Lambert material, flat shaded |
| Pixel ratio | `min(devicePixelRatio, 3)`, above 2 only as far as the whole picture stays under 4.5 million pixels. **Whoever stands still always sees all of it.** Only while the view moves, and only where that is really slow, the picture is drawn smaller (2, then 1.5, then 1, its edges smoothed) and put on the whole canvas, whose own size stays: slow is a middle value above 42 ms of 30 moving pictures, without the first 3 seconds and without gaps of 250 ms and more. After 90 quick pictures (36 ms) it goes up again |
| Antialiasing | on only when `devicePixelRatio < 2` |
| Rendering | only when something changes (the view moves, a figure walks or changes pose, data or colours change). A still scene draws no frames. Nothing is drawn while `document.hidden`. |
| Geometry | desks, monitors, chairs and dividers as instanced meshes (one draw call each); walls merged into one mesh; all figures share their geometries and one material |
| Textures | only canvas pictures made by the script: bubbles 512 x 192, floor labels 512 x 128, screen wall 2048 x 614; no mipmaps, linear filter; no image files |
| Library | one file, loaded only on `/office` |

**Hard cap.** At most 40 figures are in the scene. If there are more agents that are not `off`, the first 40 in trouble order are shown and the rest appear in the panel only, with the note `office_not_shown`. At most 9 zones: a department that gets no cell is not in the scene, and its agents count toward the same note. 28 agents in 9 departments fit without either rule applying.

## 10. New strings

| id | English | Hebrew |
|---|---|---|
| `office_title` | The office | המשרד |
| `nav_office` | The office in 3D | המשרד בתלת־ממד |
| `nav_list` | List view | תצוגת רשימה |
| `office_keys` | Arrows: walk and turn. Shift and arrows: look around, or move the view when seen from above. Plus and minus: zoom, from above. Enter: the card of the employee in front of you. The "CEO room" button: the list of all employees. In the CEO room, Page Down and Page Up: turn the pages of the screen. | חצים: הליכה וסיבוב. Shift וחצים: מבט סביב, ובמבט מלמעלה הזזת התצוגה. פלוס ומינוס: זום במבט מלמעלה. Enter: כרטיס העובד שמולך. הכפתור "חדר המנכ״ל": רשימת כל העובדים. בחדר המנכ״ל, Page Down ו־Page Up: דפדוף במסך. |
| `office_ceo_go` | CEO room | חדר המנכ״ל |
| `office_ceo_back` | Back to the office | חזרה למשרד |
| `office_everyone` | All employees | כל העובדים |
| `office_more_off` | {n} more are off | עוד {n} לא פעילים |
| `office_more_off_one` | 1 more is off | עוד אחד לא פעיל |
| `office_not_shown` | {n} employees are not shown in the office | {n} עובדים לא מוצגים במשרד |
| `office_not_shown_one` | 1 employee is not shown in the office | עובד אחד לא מוצג במשרד |
| `office_no_sign` | Departments with no sign in the office: {names} | מחלקות בלי שלט במשרד: {names} |
| `office_no_sign_one` | Department with no sign in the office: {names} | מחלקה בלי שלט במשרד: {names} |
| `office_more_break` | {n} more on a break | עוד {n} בהפסקה |
| `office_more_break_one` | 1 more on a break | עוד אחד בהפסקה |
| `office_wall_more` | and {n} more | ועוד {n} |
| `office_wall_more_one` | and 1 more | ועוד אחד |
| `office_room_count` | {room} · {n} | {room} · {n} |
| `office_room_meeting` | Meeting hall | אולם ישיבות |
| `office_room_break` | Coffee corner | פינת קפה |
| `office_dept_none` | No department | ללא מחלקה |
| `office_loading` | Loading the office… | טוען את המשרד… |
| `office_no_3d` | The 3D office cannot be shown here. | אי אפשר להציג כאן את המשרד בתלת־ממד. |
| `live_no_3d` (read aloud with it) | The 3D office cannot be shown here. The list view has the same data. | אי אפשר להציג כאן את המשרד בתלת־ממד. אותם נתונים מופיעים בתצוגת הרשימה. |
| `live_a11y_failed` (a notice on every page, and read aloud) | Your accessibility options could not be loaded. Try reloading the page. | התאמות הנגישות שלך לא נטענו. נסו לטעון את הדף מחדש. |
| `state_meeting` | In a meeting | בישיבה |
| `card_close` | Close | סגירה |
| `label_tokens` | Tokens | טוקנים |
| `label_actions` | Actions | פעולות |
| `label_returns` | Returns | החזרות |
| `returns_none` | Never returned | לא הוחזר |
| `returns_one` | Returned once | הוחזר פעם אחת |
| `returns_many` | Returned {n} times | הוחזר {n} פעמים |
| `h_lessons` | To improve | לשיפור |
| `live_agent_state` | {role}: {state} | {role}: {state} |
| `field_tokens` | tokens | טוקנים |
| `field_actions` | actions | פעולות |
| `field_returns` | returns | החזרות |
| `field_lessons` | to improve | לשיפור |
| `field_rank` | rank | דרג |
| `rank_manager` | Manager | ניהול |
| `rank_worker` | Team member | צוות |
| `move_setting` | Movement | תנועה |
| `move_tap` | Tap to walk | הליכה בנגיעה |
| `move_stick` | Joysticks | ג'ויסטיקים |
| `move_ask` | How to move? | איך לזוז? |
| `stick_walk` | Walk joystick | ג'ויסטיק הליכה |
| `stick_look` | Look joystick | ג'ויסטיק מבט |
| `stick_walk_word` | Walk | הליכה |
| `stick_look_word` | Look | מבט |
| `drag_invert` | Invert the drag direction | היפוך כיוון הגרירה |
| `tag_late` | Late | באיחור |
| `notices_count` | {n} notices | {n} הודעות |
| `panel_below` | {n} more below ↓ | עוד {n} בהמשך הרשימה ↓ |
| `lang_label` | Language | שפה |
| `office_view_over` | View from above | מבט מלמעלה |
| `office_view_walk` | Enter the office | כניסה למשרד |

Reused as they are: `state_*`, `chip_invalid`, `task_late`, `task_late_soon`, `agent_task`, `agent_quiet`, `label_deadline`, `h_tasks`, `card_fault`, `empty_agents`, `value_missing`, `title_late_prefix`, every `banner_*`, `refresh_*`, `updated_*`, `rel_*`, `dur_*`, `live_*`. The CEO room's floor label uses `office_ceo_go`. "מנכ״ל" is written with the Hebrew gershayim (U+05F4), not a straight quote.

## 11. Lessons applied

Lessons about 3D walk-throughs with walking figures and phone controls, in general words, and what each one changed in this spec.

| Lesson | Decision it changed in this spec |
|---|---|
| Figures that glide between places were rejected: they have to walk, with legs and arms moving. | Agents walk with swinging legs and arms (section 4). The first draft had them slide. |
| Box figures were replaced by rounder, more human ones with a face and hair. | Rounded limbs, a head with eyes and a hair cap, four hair shapes so neighbours do not look cloned (section 4). The first draft had plain boxes, all identical. |
| Actions that just snap from one pose to the next feel like clicks; each one should be played through in phases. | Stand up, walk, arrive, sit down are four phases, and a figure finishes the phase it is in before reacting to new data (section 3). |
| Sitting works when the figure first walks to a point in front of the seat, then lowers with thighs forward and shins down, and stands up in front of it before leaving. | The approach point 0.55 in front of each chair, and the sitting-legs shape (sections 2 and 4). |
| Straight walks inside a room cut through furniture corners and had to be re-routed. | Agents walk only on aisle lines and approach points; no route crosses a desk block (section 3). |
| A person whose place is not known must not be shown in an invented room; they wait at the entrance. | An agent with an unknown state waits at the entrance, not at a desk (section 3). |
| The game screen was judged to have too many things on it; the lean version, with the rest behind one control, was the one kept. | Only one link and one button are on the scene; "updated", pause and the full list are inside the panel; no hints, compass, clock or minimap (section 5). |
| On a phone the look direction has to be flipped for a finger and left alone for a mouse. | Finger drag moves the scene with the finger; mouse drag turns toward the drag (section 5). |
| Tap-to-walk and tapping a figure already existed side by side, with the figure taking the tap first; a floating stick was tried and dropped. | Tap to walk with figure-first order, and no joystick (section 5). |
| A name label near the camera filled the whole screen. | Bubbles hide closer than 1.2 m; no visitor figure and no label of one's own (sections 4 and 5). |
| A teleport was undone by the collision code, which treated it as a step. | Jumps set the position directly and collision must not undo them (section 5). |
| Script errors were silent until an error bar was added. | Any error at start or in a frame shows `banner_script` and logs the details (section 8). |
| Colours looked washed out until they were converted correctly. | Token colours go in as sRGB with sRGB output, and the canvas background must match the page (section 0). |
| Low landscape screens needed their own layout for the controls. | The sheets become a side column under 460px of height (section 5). |
| Work "checked in a desktop browser, not on a real phone" hides problems, and position checks need a test handle. | `window.__office` for tests (section 8); the review of this page must say what was checked on a real phone and what was not. |

## 12. Not in this version

- No faces beyond the eyes; no bending knees or elbows while walking. (Clothes by rank and department were added by the operator's decision; see section 4.)
- No sound, no day and night, no weather, no decoration beyond what section 2 lists.
- No second floor, no outdoor area, no arena other than the meeting hall.
- No history: the action log, token charts and mistake details are not shown, only the three numbers and the lessons.
- No editing of anything, no chat with an agent, no assigning tasks, no game mode.
- No visitor figure and no other visitors; no minimap.
- No pinch zoom, pointer lock, VR or gamepad. (A joystick was added as a setting by the operator's decision; see section 5.)
- No physics engine, no pathfinding library, no model files, no fonts or images loaded from anywhere.
- No per-agent meeting topics: `meeting` only places the agent in the hall.

## 13. Changes after the fourth review

- **The opening view is from above** (O1). The page opens looking down at the office at an angle (52 degrees down on a wide screen, 64 on an upright one), from the side that fits the screen (along the floor's long side on an upright phone), placed so that every figure in the office is inside the view with room for its label. One button, `office_view_walk` ("כניסה למשרד"), goes down to the entrance at eye level; a tap on the floor goes down to that spot; the first step by keys or joystick walks in at the entrance. At eye level the same button reads `office_view_over` ("מבט מלמעלה") and goes back up. Dragging does not turn the view from above.
- **Every figure in view has a label** (O2). The six nearest within 9 m have the full bubble; every other figure has a name tag: the role, and for a late or blocked agent the word for it (`tag_late` "באיחור", `state_blocked`) on that colour. A tag keeps the same size on the screen (24 px high) at any distance. A label that would cross a screen edge is moved in; a label that would cover another is stacked above it. The far "strip alone" of section 4 is replaced by the tag.
- **Names of rooms and departments are on upright signs** (O3) that always face the visitor, above the zone or the room's door, never smaller on the screen than 18 px high. Nothing is written flat on the floor. In the view from above a sign is drawn over the walls; at eye level a wall or a figure in front hides it. A sign gives way: where it would cover a name tag or a nearer sign it moves down, and under a full bubble, or if there is still no room, it is not shown.
- **The CEO room view** (O4). With a bottom sheet the visitor stands near the wall's first tiles (top right: the late and blocked ones) and looks so that they sit above the sheet, which is at most 58% of the height. With the side column the visitor turns until the whole wall is clear of the column.
- **Notices are one compact line** (O5): the bold first words of each notice in a `<details id="notices">` at the top; the full text opens on demand.
- **The movement setting is on the scene** (O8): a button at the top shows the current choice ("תנועה: הליכה בנגיעה") and opens a small sheet with the two options. It is no longer inside the "all employees" sheet.
- **On the scene now:** top row: the notices line (only when there is one), the movement button, the list link. Bottom row: the view button and the CEO room button. The joystick, when chosen.
- **Tones of the room** (O10): floor, walls, desks and chairs have their own tokens (`--scene-floor`, `--scene-wall`, `--scene-desk`, `--scene-chair`), clearly apart in both colour schemes.
- **Limits** (O7): `tokens` at most 10^12, `actions` at most 10^7, `returns` at most 10^4; a larger value is `null` and a fault.
- **Coming back from the background.** When the browser drops the 3D context the scene stops drawing; when the context returns the scene is rebuilt in place and the view is kept; if it does not return within 3 seconds, the plain line and the link are shown.

## 14. Changes after the fifth review

- **A tap outside closes a sheet only when the press began outside it while it was open** (U1). A touch sends a `click` after the tap; the tap that opens a card from the scene began before the card was there, so its click no longer closes it. This holds for the card, the panel and the settings sheet alike.
- **Signs** (U3, replaces the give-way sentences of section 13): on the screen a sign is between 18 and 40 px high. It is shown whole or not at all: moved in from a screen edge it would cross, moved clear of a figure's label or a nearer sign it would cover (from above it goes below, at eye level above), and not shown where its place is outside the view or no free room is left.
- **The CEO wall on a phone** (U4): the tiles are 8 cm apart, and with a bottom sheet the visitor stands in front of the first two tiles of each row, as far back as keeps exactly those two whole inside the width of the screen (pitch 9 degrees down). The third tile of a row is not in view; the full list is in the sheet right below.
- **The notices line** (U5): one notice is shown in its own words (cut with an ellipsis where it does not fit); several are shown as `notices_count` ("{n} הודעות") and the first notice's own words, without its opening label.
- **The opening view frames the whole floor plan** (U6), not only where people are, so no part of the plan is cut. On an upright phone the plan fills the width; about a quarter of the screen above it and below it stays empty, because the plan (30 x 24 m) is wider than the screen is.

## 15. Changes after the operator used it on a real phone (2026-12-29), and the user journeys

What the operator reported from an iPhone, and what the page does now. Sections 5 and 6 are replaced where they differ.

- **Dragging.** At eye level the view turns toward the drag: drag left and the visitor looks left, drag down and the visitor looks down (0.25 degrees per px sideways, 0.2 up and down). From above the plan is held like a map: it moves with the finger, two fingers (or the mouse wheel) zoom, from the whole plan in view down to a quarter of that distance, and the plan never leaves the view. A finger and a mouse behave the same way. One setting, `drag_invert` ("להפוך את כיוון הגרירה"), in the movement sheet and remembered on the device, flips both.
- **Two joysticks** when `move_stick` ("ג'ויסטיקים") is chosen: one walks (up is forward, sideways steps sideways, always relative to where the visitor looks) and one looks (right turns right at 90 degrees a second, up looks up at 40 degrees a second, within the pitch limits; from above it moves over the plan). The walking stick is in the bottom left corner and the looking stick in the bottom right, in every language (it is the hands that matter, not the direction of the writing), both above the bottom buttons. Each has its word under it, `stick_walk_word` ("הליכה") and `stick_look_word` ("מבט"), and its own mark on the knob: four arrows, an eye.
- **The question.** On a touch screen, the first time the visitor stands at eye level and while no choice is remembered, one line above the bottom buttons asks `move_ask` ("איך לזוז?") with two buttons, `move_tap` and `move_stick`. The answer is remembered and the line does not come back. The movement button stays.
- **Tap to walk finds its way.** The walk goes round walls, desks and dividers and through the doors (shortest path over 0.4 m squares, straightened where a straight walk is free); a spot that cannot be stood on is replaced by the nearest free one. While walking the view turns toward where the walk is going, at most 140 degrees a second. Going down from above lands on the nearest spot that can be stood on (a tap on a desk lands beside it) and faces into the office: toward the three nearest people, or the middle of the plan when nobody is there. The view button enters at the entrance, facing in.
- **A tap on a sign** goes to what it names: into the room, or to the department's desks.
- **A press acts once, and always.** A finger that goes down and up on the same control without moving is a press: if the browser's own click has not come 150 ms later it is sent by the page, and a late one for the same press is dropped. (Right after a quick drag a touch screen can swallow the next tap's click.) A click that began with a finger on the scene never presses anything else: a card opened by a tap on a figure is not closed by the same tap. The two toggles (the view, the CEO room) ignore a second click within 0.4 s and any press while the move they started is still going.
- **A sheet takes no press until it is ready** (the seventh review, X1): it has opened, the finger that opened it has lifted, and 0.6 s have passed. A press counts only if the finger went down after that moment; the keyboard is not held back. On a phone the list ends in an empty strip as high as the bottom row of buttons, which stays in place while the rows scroll above it, so no row and no button of the sheet is ever where the button that opened it was: a second tap there presses nothing.
- **Labels and signs stay clear of the page's own buttons**, top and bottom: nothing is placed above the bottom edge of the top row or below the top edge of the bottom row. A sign is at most 30 px high.
- **A bubble is as large as its text** (at most 2 x 0.75 m) and sits over its figure.
- **The notices line:** one notice shows its short label whole ("מצב הדגמה"); when the row has no room for it, it takes a row of its own. The two notices that share the label "לתשומת לב" show their own words.
- **The screen wall** is drawn only within 7 m of it at eye level; from further away its tiles are unreadable specks.

### User journeys

Each is walked end to end by touch at 390x844 by one test (`test_journey_*` in `tests/test_office_browser.py`).

1. **Arriving.** The page opens on the whole office from above, everyone in view, each with a name tag (in a crowded room those whose names fit, with the number of people on the room's sign: section 19).
2. **Looking around from above.** Drag: the plan moves with the finger. Two fingers: closer and further. A tap on a figure opens its card; the close button closes it.
3. **Entering at eye level.** The view button goes down to the entrance, facing in. The question about how to move is answered once. Drag: the visitor looks left and right, up and down. The view button goes back up.
4. **Walking to a desk.** A tap on the floor walks there, round whatever is in the way; the employee at the desk is in view with a label.
5. **Opening a figure's card.** A tap on the figure opens its card with its numbers and stays open; the close button, or a tap outside, closes it.
6. **Going to the CEO room.** The CEO room button takes the visitor there and opens the list; closing the list leaves the visitor in the room in front of the screen wall; the same button goes back to where the visitor stood. A tap on the room's sign, or on its floor, walks in through the door.
7. **The list.** Everyone, the ones in trouble first, in a sheet that leaves the first tiles of the wall in view.
8. **A card from the list.** A row opens that employee's card and takes the visitor to them; the CEO room button goes back to the room and the list.
9. **Changing how to move.** The movement button opens its sheet: joysticks or tap, and the drag direction. With joysticks, one walks and one looks.
10. **Back to the list page.** The list link leaves the office for the list page.

### After the eighth review

- **The list on a short phone** (Y1): the strip at the foot of the list says how many rows are below it, `panel_below` ("עוד {n} בהמשך הרשימה ↓"), and is empty when none are. In the CEO room on a phone the visitor's look is raised just enough (from 9 degrees down to at most 20 up) for the first row of wall tiles to sit below the top row of buttons.
- **A sheet that takes no press yet shows it** (Y2): its rows and buttons are dimmed for the quiet time and brighten when it ends.
- **The zoom from above** (Y3) stays between the opening distance (the whole plan) and four times closer; a further notch at either end changes nothing.
- **The two toggles** (Y4) ignore a press until the move they started has ended and 0.45 s more, in every browser.

### After the operator used the joysticks on his phone (2026-12-29)

- **Nothing on the scene can be selected or long-pressed.** The scene, the joysticks and their words, the rows of buttons, the notices line and the question about moving have `user-select: none` and `-webkit-touch-callout: none`; `selectstart` and `contextmenu` are stopped on them; the page does not bounce (`overscroll-behavior: none`). The scene and the joysticks have `touch-action: none`, the buttons `touch-action: manipulation`. The text inside the sheets and the card stays selectable. (On an iPhone a finger held on the walking stick selected the word under it and brought up the system's menu; the stick did not move.)
- **A joystick is its whole pad**, the word under it included: the word is not a target of its own, so a thumb resting on it drives the stick. The pad prevents the default of every touch that starts on it, follows the finger by touch events as well as pointer events, and goes to rest when the touch ends or is cancelled, whichever is reported; a cancelled touch never leaves it dead or stuck.
- **What stops the visitor is exactly what is drawn** (this replaces "one box per used zone" in the collision row of section 5): the walls, the CEO desk, the counter, each desk (1.4 x 0.7), each chair and each divider, each with the visitor's radius of 0.3. The floor beside a department's desks, where no desk stands, is open. A test reads the drawn boxes back from the meshes and checks a grid of points over the whole plan both ways. Pushing into something slides along it.
- **Every room and every department is reached from the entrance** with the walking stick alone and by tap to walk; a test walks to each.
- **Signs sit just over the walls** (1.3 m, the walls are 1.2 m), over their room's door or their department's desks, not in the air above them.

## 16. Look

**Built, behind the flag `FEATURE_NEW_LOOK`** (T-029). Steps 1 to 3 of 16.9 are built, with the rooms of 16.12 and the screen of 16.14. With the flag off the office looks as the other sections say. How the open points were read is in 16.13.

A redesign of how the office looks. Nothing here changes the data, the controls or the user journeys of section 15. It adds three strings (16.12), a VP room and a larger break corner (16.12), and one rule for name tags in a crowded room (16.6). Where this section differs from sections 0, 2, 3, 4 and 9 on colour, shape, light, shadow and the floor plan, this section holds. It is built in three steps (16.9), each shippable on its own.

### 16.1 Direction

**A warm, cut-open model office in daylight: honey wood floor, off-white walls with a dark cap, light-wood desks on dark legs, people in department colours.** Every kind of object has its own colour, so the room reads at a glance from above; the red of a late task and the amber of a blocked one still appear only on a label, with the word.

It replaces "an architect's paper model" in section 0. The style is generic low-poly; no product, logo, furniture design or character of any real brand is copied, and no sign or screen in the scene carries a mark.

### 16.2 Colour tokens

New custom properties in `office.css`, read by the script like the existing ones (sRGB in, sRGB out). They replace `--scene-floor`, `--scene-wall`, `--scene-desk`, `--scene-chair`, and give `--dept-0..8` and `--jacket` new values. The page's own tokens (`--bg`, `--surface`, `--text`, `--late`, `--block`…) are unchanged, and the canvas background stays `--bg`.

| Token | What it colours | Light | Dark (evening) |
|---|---|---|---|
| `--o-floor` | floor planks | `#E9C894` | `#4E3722` |
| `--o-plank` | plank joints | `#C9A066` | `#3A2816` |
| `--o-wall` | wall faces | `#FBF7EE` | `#CFC4B0` |
| `--o-wall-top` | the cap on top of every wall | `#6B5744` | `#2A221B` |
| `--o-frame` | glass-wall and window frames | `#2E3338` | `#A9B1AB` |
| `--o-glass` | panes (drawn at 25% opacity) | `#BFD9DC` | `#9CC3CC` |
| `--o-window` | the outside seen in a window (unlit) | `#D6EAF2` | `#2B3A55` |
| `--o-desk` | desk tops, round table tops | `#F6E7C8` | `#D9BD90` |
| `--o-leg` | desk legs, chair bases, stool posts, table feet | `#33383D` | `#15181B` |
| `--o-wood` | counter, cabinets, bookcase, doors, CEO desk | `#8A5A2C` | `#A87A48` |
| `--o-monitor` | monitor bodies, coffee machine, CEO chair | `#1F2327` | `#101214` |
| `--o-screen` | a screen whose owner is working (unlit, glows) | `#BFE3F5` | `#CFEAFF` |
| `--o-screen-off` | any other screen | `#3A4046` | `#2A2F34` |
| `--o-key` | keyboards, papers, cups | `#E4E2DC` | `#B9B6AE` |
| `--o-leaf` | plant leaves | `#3A7340` | `#6FB56F` |
| `--o-pot` | plant pots | `#A6532F` | `#D08A62` |
| `--o-shade` | lamp shades (unlit and glowing in dark) | `#FBF7EE` | `#FFD9A0` |
| `--o-pool` | pools of lamp light on the floor (dark only) | none | `#FFC98A` at 22% |
| `--o-shadow` | soft shadows on the floor | `#3A2A14` at 28% | `#000000` at 40% |
| `--o-trousers` | trousers | `#2C3440` | `#AEB6C2` |
| `--o-shoe` | shoes | `#1F2327` | `#E4E2DC` |
| `--jacket` | a manager's jacket | `#2F3A4A` | `#8D9AB3` |
| `--o-sign` / `--o-sign-text` | room and department signs | `#5A4737` / `#FFFDF8` | `#F4EEE2` / `#1F2421` |
| `--dept-0` … `--dept-8` | shirts and chair seats, in zone order | `#2F6CA3` blue, `#A8560F` orange, `#2F7D50` green, `#7A55B0` purple, `#1B747B` teal, `#A8456E` pink, `#5F6E1F` olive, `#4A5568` slate, `#3F4FA0` indigo | `#6FA8DC`, `#F0A050`, `#6FC48F`, `#B49AE0`, `#55C2C2`, `#E083A8`, `#A9BB52`, `#B3BDCC`, `#8FA0E8` |
| `--skin-0` … `--skin-4` | skin, same in both schemes | `#F2D3B8`, `#E0B08A`, `#C68E63`, `#9A6442`, `#6B4530` | same |
| `--hairc-0` … `--hairc-5` | hair, same in both schemes | `#1E1A17`, `#4A2F1E`, `#8A5A2B`, `#D2B15C`, `#9A9A96`, `#A8442A` | same |

**The rule behind the values.** In the light scheme everything that stands on the floor is darker than the floor; in the dark scheme it is lighter. That is what stops "grey on grey" in both. Contrast of each token against its neighbour (WCAG relative-luminance ratio, computed on the token values):

| Pair | Light | Dark |
|---|---|---|
| each `--dept-N` on `--o-floor` (lowest of the nine) | 3.15 | 4.22 |
| `--o-trousers` on `--o-floor` | 7.87 | 5.42 |
| `--jacket` on `--o-floor` | 7.21 | 3.91 |
| `--o-wood` on `--o-floor` | 3.67 | 2.93 |
| `--o-leaf` on `--o-floor` | 3.55 | 4.50 |
| `--o-pot` on `--o-floor` | 3.37 | 3.96 |
| `--o-leg` on `--o-desk` | 9.69 | 9.87 |
| `--o-wall-top` on `--o-wall` | 6.39 | 9.07 |
| `--o-wall-top` on `--o-floor` (light) / `--o-wall` on `--o-floor` (dark) | 4.28 | 6.43 |
| `--o-frame` on `--o-floor` | 7.99 | 5.05 |
| `--o-screen` on `--o-monitor` | 11.69 | 15.08 |
| `--o-screen-off` against `--o-screen` | 7.75 | 10.85 |
| `--o-sign-text` on `--o-sign` | 8.64 | 13.64 |
| `--o-sign` on `--o-floor` | 5.50 | 9.60 |
| `--text` on `--o-floor` (label outline) | 9.87 | 9.31 |
| `--late` on `--o-floor` | 4.66 | 5.42 |
| `--block` on `--o-floor` | 4.26 | 6.06 |

Known low pairs, and what separates them instead: desk top on floor (1.31 light) and wall face on floor (1.49 light) are separated by the dark legs, the dark wall cap and the soft shadow; plank joints (1.51 / 1.27) are meant to be faint; `--surface` (label background) on the floor is 1.57 / 1.44, so every label gets a `--text` outline (16.6). These ratios are for the token values; shading moves the pixels, so the tester measures the screenshots (16.9).

**The evening office, exactly.** The dark scheme is the same room after sunset with the lamps on, not a black room:
- the floor is dark walnut and the walls stay pale (`#CFC4B0`), so the plan's shape is as clear as in daylight;
- the light is warm and comes from inside (16.4), the windows show dusk blue;
- lamp shades and working screens are unlit materials, so they glow at full token colour;
- under every lamp and under every working screen there is a pool of warm light on the floor;
- clothes are the lighter tints in the table, trousers are light grey.

### 16.3 Objects

All boxes are 12 triangles. "cyl N" is a cylinder with N sides and no bottom cap (3N triangles with a top cap, 2N without). Counts are per object.

| Object | Built from | Colours | Triangles |
|---|---|---|---|
| Floor | one plane 36 x 24 with the plank picture (16.4) | `--o-floor`, `--o-plank` | 2 |
| Wall | the boxes of section 2 with the plan of 16.12, 1.2 high; the top face of each box is `--o-wall-top`, and a skirting is not drawn | `--o-wall`, `--o-wall-top` | 12 each |
| Door | at each room door and the entrance: a leaf 0.8 x 1.15 x 0.05 folded right back (180 degrees), flat against the wall inside the room, hinged at the gap's edge, plus a handle box. The gap itself stays empty and 1.6 wide. The entrance has two leaves. | `--o-wood`, handle `--o-leg` | 24 a leaf |
| Window | in the outer walls only: a pane quad 1.2 wide, `y 0.5..1.1`, set 0.01 proud of the inner wall face, and a sill box 1.3 x 0.04 x 0.1. Places: west wall `z = 2, 4, 10.5, 15.5, 20.5`; east wall (`x = 36`) the same; south wall `x = 5, 10, 20, 25, 33`. | pane `--o-window` (unlit), sill `--o-wall-top` | 14 |
| Glass wall | the walls of the VP room and the meeting hall toward the open floor (`z = 6`, `x 8..13` and `x 13..30`): the wall box becomes a sill 0.25 high in `--o-wall` with its cap, and above it a post 0.05 x 0.95 x 0.05 at most every 2 m, one top rail per run, and one pane quad per bay. The door gap is unchanged. | `--o-frame`, panes `--o-glass` at 25% opacity, both sides, no depth write | 14 a bay, 12 a rail |
| Desk | top box 1.4 x 0.04 x 0.7 at 0.75; two side frames 0.04 x 0.73 x 0.6 | `--o-desk`, `--o-leg` | 36 |
| Monitor | body box 0.5 x 0.32 x 0.03, neck box, and the screen as a separate quad 0.46 x 0.28 on its front | `--o-monitor`; screen `--o-screen` or `--o-screen-off` | 24 + 2 |
| Keyboard | box 0.4 x 0.015 x 0.13 on the desk, in front of the monitor | `--o-key` | 12 |
| Desk object | one per desk, by spot number modulo 3: a cup (cyl 6, 0.07 high), two sheets of paper (2 quads), or a small plant (cyl 6 pot + one 8-triangle octahedron) | `--o-key`; plant `--o-leaf`, `--o-pot` | 18, 4 or 26 |
| Chair | seat box 0.45 x 0.06 x 0.45 at 0.44; back box 0.42 x 0.4 x 0.05; post cyl 6 without caps; foot: a flat cyl 6, radius 0.25 | seat and back `--dept-N` of the desk's department; post and foot `--o-leg` | 54 |
| Plant | pot: tapered cyl 6, 0.35 high, radius 0.22 to 0.16; leaves: three icosahedrons (detail 0) of radius 0.28, 0.24, 0.2 stacked off-centre to 1.2 high | `--o-pot`, `--o-leaf` | 78 |
| Floor lamp | foot cyl 6 (radius 0.15), post cyl 4 to 1.5 high, shade: open tapered cyl 8, 0.25 high | `--o-leg`, shade `--o-shade` (unlit) | 42 |
| Cabinet | box 1.2 x 0.8 x 0.45 with a top slab 1.24 x 0.03 x 0.48 | `--o-wood`, top `--o-desk` | 24 |
| Bookcase (CEO room) | box 2.0 x 1.6 x 0.35 against the west wall, with three rows of books as boxes set 0.01 proud | `--o-wood`; books in `--dept-0`, `--dept-2`, `--dept-3` | 48 |
| CEO desk | top 1.6 x 0.05 x 0.75 on two pedestal boxes; monitor, keyboard as above; chair as above with a back 0.6 high | `--o-wood`, `--o-monitor` | 140 |
| VP desk | as the CEO desk (one monitor, one keyboard, the high-backed chair), and two visitor chairs | `--o-wood`, `--o-monitor`; visitor chairs in the VP's `--dept-N` | 248 |
| Screen wall | the plane of section 6 inside a frame of four boxes | frame `--o-monitor` | 50 |
| Counter | the box of section 2 with a top slab | `--o-wood`, top `--o-desk` | 24 |
| Coffee machine | on the counter at `(32, 0.5)`: body box 0.3 x 0.4 x 0.3, a spout box, a tray box; beside it three cups (cyl 6) | `--o-monitor`, cups `--o-key` | 90 |
| Round table | top cyl 16, radius 0.9, at 0.74; pedestal cyl 8; foot cyl 8 | `--o-desk`, `--o-leg` | 88 |
| Stool | seat cyl 8, radius 0.17, at 0.47 (chair height, so the sitting pose is the same); post cyl 6 without caps | `--o-desk`, `--o-leg` | 36 |
| Soft shadow | a flat quad 0.01 above the floor under every object and figure, with the round shadow picture (16.4): desks 1.7 x 1.0, chairs and figures 0.7, plants 0.8, tables 2.2, cabinets 1.5 x 0.7 | `--o-shadow` | 2 |
| Light pool (dark only) | a flat quad 0.012 above the floor: 5 x 5 under each floor lamp, 1.6 x 1.6 in front of each working screen | `--o-pool`, additive | 2 |

**Where the new furniture stands.** Chosen so that no route of section 3 and no standing spot touches it.

| Thing | Place |
|---|---|
| Plants, each with a floor lamp 0.45 beside it along the wall | floor corners `(0.6, 23.4)`, `(29.4, 23.4)`; break corner `(35.4, 23.4)`; CEO room `(0.6, 5.4)`, `(7.4, 0.6)`; VP room `(8.6, 0.6)`; meeting hall `(13.6, 5.4)`, `(29.4, 5.4)`; against the south face of the `z = 6` wall at `(7.6, 6.6)`, `(13, 6.6)`. The lamp stands on the side away from the nearest corner or door. |
| Cabinets | against the south face of the `z = 6` wall, centred at `(1.4, 6.45)` and `(6.4, 6.45)`, on the CEO room's solid wall |
| Bookcase | CEO room, west wall, `z 1.5..3.5` |
| Meeting tables | three round tables, centres `(16, 3)`, `(21.5, 3)` and `(27, 3)`, eight chairs each on a ring of radius 1.45, the first due south of the centre and the rest every 45 degrees |
| Break tables and stools | three tables (radius 0.4, same build as the round table at that size), centres `(33.6, 5.5)`, `(33.6, 13)`, `(33.6, 20.5)`; four stools each, 0.85 north, east, south and west of the centre |
| VP room | see 16.12 |

**Two placement changes that the furniture needs** (with the VP's own seat, 16.12, the only changes to section 3):
- `meeting`: an agent sits at a meeting-table chair, facing the table's centre, instead of standing in a grid. Chairs are taken in order of spot number among those in the meeting: table one's eight, then two's, then three's. From the door point `(21.5, 5.5)` the figure walks along `z = 5.5` to the table's `x`, up to `z = 5.05`, round the table on an eight-point ring of radius 2.05 (outside the chairs) by the shorter way, and steps in to its chair. With more than 24 in a meeting, the rest stand along the north wall, `x = 14 + i` (i 0..15), `z = 0.8`, reached by `(18.75, 5.5)` and `(18.75, 0.8)`, between two tables; beyond those 40, at their own approach point.
- `idle`: the 72 places of the larger break corner (16.12), 12 of them sitting. An idle figure holds a cup (16.5).

### 16.4 Light, shadow and the two pictures

- **Lights.** One hemisphere light and one directional light, as today; Lambert material, flat shaded, vertex colours. No shadow maps: the pinned build can do them, but one shadow pass over this scene costs a second full render on a phone and the budget of 16.7 does not allow it. Depth comes from the soft shadow quads.

  | | Light scheme (daylight) | Dark scheme (evening) |
  |---|---|---|
  | Hemisphere, sky / ground | `#FFF6E6` / `#E9C894` | `#FFE2B8` / `#4E3722` |
  | Directional | `#FFE9C4`, from the south-west, 50 degrees above the floor | `#FFC98A`, straight down |
  | Balance | hemisphere to directional about 2 : 1 | about 3 : 1 |

  The developer sets the two intensities so that the acceptance pixels of 16.9 hold; they are not given as numbers here because they depend on the library's light units.
- **Soft shadows.** One picture, drawn once by the script on a 64 x 64 canvas: a radial fade from `--o-shadow` at the centre to nothing at the edge. Every shadow quad uses it. Static shadows are one instanced mesh; the figures' shadows are a second instanced mesh whose places are updated while figures move.
- **Floor planks.** One picture, drawn once by the script on a 256 x 256 canvas and repeated every 2 m: `--o-floor` with joints in `--o-plank` every 0.2 m running east-west, end joints staggered. It may have mipmaps (it is the one picture seen at a grazing angle). Redrawn when the colour scheme changes.
- **Light pools** (dark only) use the same 64 x 64 radial picture in `--o-pool`, additive, as one instanced mesh.
- **No image files.** Everything above is vertex colours plus these two script-drawn pictures and the label canvases that already exist. No texture, model, font or picture is loaded from anywhere, and no package is added.

### 16.5 Figures

Standing height 1.73. Chunkier than today so a figure reads from above: bigger head, wider torso, clear colour blocks.

| Part | Shape | Colour |
|---|---|---|
| Head | icosahedron detail 1, radius 0.17, centre `y 1.54` | `--skin-N` |
| Neck | cyl 6 (simple figure: 4), radius 0.065, `y 1.31..1.42`, drawn with the head | `--skin-N` |
| Hair | six heads: short, long, parted, curly, with a bun, bald. The hair is the head's own faces above an uneven line, lifted 5 to 25% off the skull: it follows the head and is no helmet. The forehead is free, the nape covered; what is hair is no skin, so none shows through. The simple figure has a tilted cap (radius 0.2, 8 sides) in its place | `--hairc-N` |
| Eyes | two upright ovals, 0.034 x 0.044, that lie on the face below the hairline, each with a small light | `--o-monitor`, `--emblem` |
| Mouth | two thin strokes that lie on the face, 0.07 below the middle of the head. It follows the state: a smile when all is well (free, in a meeting), level at work, falling a little when late or stuck. It says nothing that the words do not | `--o-monitor` |
| Torso | cyl 8, 0.19 deep and 0.21 wide, `y 0.80..1.27`, then sloping to the neck | `--dept-N` |
| Arm | cyl 6, radius 0.055, length 0.52, with a rounded shoulder; it begins inside the torso, so that no gap shows; the lowest 0.09 is the hand | sleeve `--dept-N` (a manager: `--jacket`); hand `--skin-N` |
| Leg | cyl 6, radius 0.075, length 0.80, with a shoe box 0.1 x 0.07 x 0.2 at the foot | `--o-trousers`, `--o-shoe` |
| Sitting legs | as section 4, with the shoes | `--o-trousers`, `--o-shoe` |
| Manager's jacket | the open shell, lapels and square shoulders of section 4 | `--jacket`, lapels `--emblem` |
| Chest emblem | the nine shapes of section 4 | `--emblem` |

- **Skin, hair and head** are picked from the agent's spot number: skin = spot number modulo 5, hair colour = (spot number x 7) modulo 6, head = the spot number's place in a row of eleven, of which one is bald. They carry no meaning and nothing depends on them. **They come from one place**, `looksOf` in `office-look.js`, for the room and for the CEO's screen; so does the mood, `moodOf`.
- **In the evening** trousers and shoes are darker than the shirts and than most faces: the face is what is seen first.
- **Who is who** is unchanged: the label's first line says the role; the department is the zone, its sign, the shirt colour and the emblem shape; a manager is the jacket and the words on the card.
- **Poses.** Standing, walking and sitting as section 4 (the sitting drop is 0.33; hands forward on the keyboard). **Holding a cup:** a figure in the break corner has its right arm bent 70 degrees forward with a cup (cyl 6, 0.09 high, `--o-key`) at the hand; the cup appears when the figure arrives and goes when it leaves. All cups are one instanced mesh.
- **Late or blocked, seen from above.** As well as the label with its word, the figure's soft shadow is replaced by a flat ring on the floor (12 sides, inner radius 0.42, outer 0.55; `--late`, or `--block` for blocked; late wins). The ring never appears without the label, does not move or pulse, and is the only place those two colours appear in the scene itself. No shirt, chair or object uses them: the department palette above keeps away from both.
- **Triangles:** about 290 for a whole figure. Arms and legs have six sides, and faces that can never be seen are left out: the ends of a part that sit inside another part, the head under the hair, the soles. A part that is uncovered in some pose keeps its face there (the hip end of a leg, the shoulder end of an arm): no hole may show in any pose, walking included.
- **The simple figure**, about 200 triangles (the whole one: about 350), for people far away:

  | | Whole figure | Simple figure |
  |---|---|---|
  | Stays exactly the same | height, place, facing, pose (standing, sitting, cup in hand); skin, hair, shirt, jacket, trousers and shoe colours; soft shadow, ring, label | the same |
  | Stays recognisable | hair in its own shape, torso, two separate arms with hands, two separate legs, a manager's jacket with the shirt showing in front | the same shapes with 4 to 6 sides, outline within 2 cm of the whole figure's |
  | Left out | | eyes, mouth, chest emblem, lapels |

  The emblem is under 7 px at that distance on a phone. The department is still not told by colour alone: it is the zone and its sign, and the word on the card.
- **When each is used.** The whole figure within 8 m of the visitor, and back to the simple one only beyond 9 m, so nobody flickers at the border. **At most 23 whole figures at a time, and one fewer for every six people who are late or stuck, whose rings cost as much:** the nearest ones that are in view; the rest are simple even when nearer than 8 m. Without this limit up to 56 people stand within 8 m in a full break corner, and the scene would pass 32,000 triangles.
- **Whoever walks, stands up or sits down has moving legs and arms at any distance**, also from above: they are drawn whole, before the nearest are counted in, within the same limit. Nobody ever glides. Each one who moves leaves one whole figure fewer, down to 12: whoever leaves is still there while others come in. If more than 12 move at once, those farthest from the visitor are put in their place at once.
- **So that the change is not noticed:** both figures share place, facing, pose, colours and outline, so only small facets and the eyes change; a figure changes whole, in one frame, with no fading. While the visitor stands still and nobody moves, nothing changes. A person whose card is open, and the one being visited, are always whole.

### 16.6 Labels and signs over the richer scene

- **Name tags and bubbles** keep their `--surface` background and `--text` words, and their outline becomes 2px `--text` (it was `--line`), because `--surface` is close to the floor and wall colours. Late and blocked tags are unchanged.
- **Signs** (rooms and departments) become `--o-sign` with `--o-sign-text`, square corners (4px), no outline, so a place is told from a person by shape and tone, not only position. A room's sign sits above its door; nothing is written on it but the name.
- **A crowded room, from above** (this narrows "every figure in view has a label" of section 13). Thirty name tags do not fit over one room on a phone. A person in the break corner or the meeting hall who is neither late nor blocked has a tag only where it fits within 24 px of its own place; otherwise the figure is drawn without one. Tags come back as the visitor zooms in, and at eye level nothing changes. Everyone else, and everyone late or blocked wherever they are, always has a tag, and those are placed first. A figure without a tag can still be tapped and opens its card.
- **The sign of the break corner and of the meeting hall says how many are there**, `office_room_count` ("Coffee corner · 30" / "פינת קפה · 30"), whenever it is at least one, so nobody is missing without a word. The number is everyone the board says is there, also those beyond the drawing cap.
- Labels are drawn last and are never hidden by glass, plants or lamps. The rules of sections 13 to 15 on size, stacking and staying clear of the page's buttons are unchanged.
- Overlays (card, list, settings, notices) do not change at all.

**The eighteen rules, against this look.** 1: no stripe on any card or row; the floor ring is not on a card and always has its word. 2, 4, 13: signs carry a name, and for two rooms the number of people in them; no other new text; screens and book spines carry no words or marks. 3: no new dialog. 5: every object above is in the concept image or carries light; nothing else is added (16.11). 6, 14: red and amber only for late and blocked, each with its word; department colour is state-free and doubled by the emblem. 7: the skeleton's two bands become `--bg` over `--o-floor`, same split. 8, 15, 16, 17: unchanged. 9: the reference is the operator's concept image, described in words in the task; no product was copied. 10: one skeleton, swapped once. 11: no gradient on any overlay, no glow effect or bloom, nothing pulses; lamp shades and screens are flat unlit colour and light pools are static. 12: labels have one outline. 18: nothing reacts to hover.

### 16.7 Budget

The limits of section 9 stand, and now hold for every number of people: 30,000 triangles in view, **220 draw calls also at the cap of 60 figures**, 33 ms a frame, the pixel ratio of section 9, frames only when something changes.

**The cap is 60 drawn people** in the new look, and 40 in today's look: it rests on the lighter figures of 16.5.

The first draft of this section came to 251 calls at 40 people, because each figure was five meshes. **Figures are therefore instanced by part**: one instanced mesh for each kind of part, with a place per figure and, where the colour differs, a colour per figure. The parts are head, eyes, hair (3 shapes), torso, arms, hands, legs with shoes, sitting legs, jacket (11 calls) and the nine emblem shapes: about 20 calls, and about 6 more for the simple figures (standing, sitting, three hair shapes, jacket), however many people there are. Only the places of figures that moved are written again; a part a figure does not show (standing legs while it sits) gets scale zero. Automatic culling is off for these meshes, since their people spread over the whole plan. Hit boxes stay separate and are never drawn.

| Group | How it is drawn | Draw calls | Triangles, 60 people from above | 60 people at eye level |
|---|---|---|---|---|
| Floor | one plane | 1 | 2 | 2 |
| Everything static and opaque (walls, doors, sills, glass frames, desks, monitor bodies, keyboards, desk objects, chairs, dividers, plants, lamp posts, cabinets, bookcase, CEO and VP desks, counter, coffee machine, tables, stools, screen-wall frame) | merged into **one** mesh with vertex colours; rebuilt only when the set of desks or the colour scheme changes | 1 | about 13,260 | about 13,260 |
| Screens | one instanced quad with a colour per instance, unlit | 1 | 122 | 122 |
| Window panes, lamp shades | one merged unlit mesh | 1 | 190 | 190 |
| Glass panes | one merged transparent mesh, drawn after the opaque ones | 1 | 20 | 20 |
| Soft shadows, static / figures | two instanced meshes | 2 | about 490 | about 490 |
| Late and blocked rings | one instanced ring | 1 | 120 with five, 1,440 if all | the same |
| Light pools (dark only) | one instanced mesh | 1 | about 60 | about 60 |
| Cups in hands | one instanced mesh | 1 | up to 1,060 | up to 1,060 |
| Screen wall picture | one plane | 1 | 2 | 2 |
| Figures | instanced by part, whole and simple (16.5) | 26 | 9,000 | 23 whole, 37 simple: about 12,250 |
| Labels and signs | sprites: one per figure at most, and 13 signs | up to 73 | about 180 | about 180 |
| **Total** | | **about 110** | **about 24,500** | **about 27,750** |

With everybody late as well it is about 29,200, still inside the limit. With ten people walking, the view from above is about 25,700. These are calculated, before the neck and the mouth, which add at most 480 from above and 860 at eye level. Measured with them, with 60 people, from 50 points in and around a full break corner: at most 27,510; with all 60 blocked, from 54 points among the desks: 26,690. Measured on 2026-12-31 with 60 people in six departments, all of them late, from six points and in motion: 28,270 at rest, 29,330 while everybody walks to the break corner, 29,710 while half of them are replaced by others (in a full office at most four more than the 60 are seen walking out). Draw calls have wide room, triangles do not: every further desk costs 142, so nothing is added to the scene without taking something out.

**More people than the cap** (60). The figures drawn are chosen in trouble order as in section 9, so the ones left out are idle. They are counted on the break corner's sign and listed in the panel like everyone else. For them the note `office_not_shown` is not needed and is not shown; it stays for anyone left out who is not idle.

If a phone still misses 33 ms after the pixel-ratio steps of section 9: first drop the desk objects and light pools, then the soft shadows. Never drop a label, a ring or a figure.

### 16.8 The opening view, and eye level

- **From above.** Pitch 58 degrees down on an upright screen (it was 64). On a wide one between 45 and 60, whichever makes the plan largest, and 45 in a low window. The field of view narrows to 30 degrees with the camera moved back to keep the same framing, which flattens the perspective toward the concept's isometric feel. **The plan stands straight at every size** (decided after the usability review, 2026-12-30: turned 20 degrees off its axis it looked crooked and left wide empty margins), takes the room that the buttons leave, and lies under none of them. With the rows of buttons (the clear view switched off) a wide screen keeps the turned view. The framing rule (the whole plan in view, now 36 x 24), the map-like drag and the zoom of section 15 are unchanged. Signs and tags are placed as today, with the crowded-room rule of 16.6. The added 6 m lie along an upright phone's long side, in what is empty screen today, so the plan is not drawn smaller there.
- **At eye level, the angle.** On an upright window the view looks 15 degrees down (8 on a wide one): it shows far more above the walls than it needs, and a third of the picture was empty.
- **The outer walls** are 3 m high at eye level, with windows from 1.45 to 2.6; from above they stay waist-high, so that the plan is seen, and in between they grow with the way down. Two meshes, 190 triangles; only what is seen from inside is drawn.
- **Visiting somebody at a desk** ends beside them and not in front, where the back of a monitor hid them: where one can stand, 1.2 to 2.4 m away, up to 100 degrees from where they look, with nobody and no monitor on the line. The nearest to 60 degrees and 1.6 m is taken. The picture has the face, the hands and room above for the words, and the person turns the head to the visitor (70 degrees at most) until the visitor goes. Everywhere else, and where there is no such spot, a visit is as before.
- **At eye level** nothing else changes in height, speed, field of view or controls. What is different to the eye: the plank floor runs to the walls; the inner walls are waist-high with the dark cap, so the visitor still sees across the office; the VP room and the meeting hall are seen through glass; windows show sky or dusk; beyond the walls is `--bg`. Screens and lamps are the bright things in the evening scheme.

### 16.9 Build order

Each step ships alone, behind the existing `FEATURE_OFFICE` flag, and is rolled back by reverting its one commit.

The pictures `office-*` that this table and 16.14 name showed the old layout and are only in the history now, all but `office-start-ten-phone`, which `review.md`
speaks of. The pictures of today's office are `lang-*` and `a11y-menu-*` in `docs/screens`, taken with `python -m tests.browser.pictures <folder> --documents`.

| Step | What | Screenshots to retake (light and dark, phone and desktop) | What the tester compares |
|---|---|---|---|
| **1. Materials and light** | the tokens of 16.2, wall caps, the plank floor, the two lights, soft shadows under what already exists, label outline, sign colours, the new camera angles; today's figures drawn instanced by part (16.7), with no visible change | `office-start-*`, `office-floor-*`, `office-desk-*`, `office-ceo-*` | Sampled pixels on `office-start-*`: a lit patch of floor within 8% of `--o-floor` per channel; a wall cap darker than the wall face beside it by at least 4 : 1; the canvas edge equal to `--bg`. In dark: the floor is not darker than `#3A2816` and a wall face not darker than `#A89E8C`. Every tag and sign of the old screenshot is still present and readable. Frame time and the renderer's own counters with 36 and 40 people: at most 220 draw calls. |
| **2. Furniture, and the plan of 16.12: the VP room and the larger break corner** | the 36 x 24 plan, the VP room with its desk, chairs, glass wall and sign, the break corner with its tables and 72 places (the drawing cap stays 40 in this step), the count on the two signs and the crowded-room rule; desks with legs, monitors with separate screens, keyboards, desk objects, chairs in department colour, doors, windows, glass hall, plants, lamps and pools, cabinets, bookcase, CEO desk, counter and coffee machine, tables and stools; the two placement changes of 16.3; the solids of 16.10 | all of step 1's, plus `office-two-departments-*`, `office-start-ten-*`, and new `office-meeting-*`, `office-break-*` (30 people), `office-vp-*` | Each object type is a different colour from its neighbour in the screenshot (by eye, both schemes). A working agent's screen is pale blue and an absent one's is dark. Every journey test of section 15 passes; the only one whose expectation changes is journey 1, "everyone in view with a name tag", which follows 16.6. The checks listed at the end of 16.12. New test: the visitor can walk from the entrance to every door, round every plant and table, and a tap behind each solid finds a way. Draw calls and triangles against 16.7 (read from the renderer's own counters). |
| **3. Figures** | the proportions, skin, hair colours, trousers and shoes, sleeves and hands, the cup, the floor ring; the simple figure and the limit of 23 whole ones, fewer when many are late (24 until 2026-12-31: with 60 people who are late and free it was up to 30,416 triangles); the cap goes from 40 to 60 | `office-desk-*`, `office-card-*`, `office-manager-and-worker-*`, `office-start-*`, `office-break-*` | From above at 390 px wide a figure is told from its chair and desk. Manager and worker differ by the jacket. A late and a blocked agent each show ring + tag with the word; no other red or amber in the scene. Sitting figures' hands reach the keyboard, feet are on the floor, nobody floats or sinks. Budget again with 36 and 60 figures, 59 of them in the break corner: from above, and at eye level in the middle of the crowd. Walking slowly from 12 m to 3 m from somebody, compare the frame before and the frame after the change of figure: same place, pose, colours and outline. Somebody walking far away moves legs and arms. |

For all three the review must say which checks were made on a real phone and which only in the test browser.

### 16.10 Walking: what is solid, and what is not

The operator has already reported places he could not pass. The rule for everything this section adds: **what looks solid is solid, and it can always be walked round.**

| Thing | For the visitor | Why it cannot trap anyone |
|---|---|---|
| Doors | The gap is empty and 1.6 wide. The open leaf lies flat against the wall, inside the 0.3 the visitor already keeps from a wall, and is not a solid of its own. | Nothing stands within 1 m of a gap on either side. |
| Plants and floor lamps | Each plant-and-lamp pair is one solid circle, radius 0.5. | They stand only in corners and against a wall with at least 1.2 clear in front. None is between a divider and a wall or in an aisle. |
| Cabinets, bookcase | Solid boxes, flush to a wall. | 1.0 or more to the cross aisle `z = 8` and to the nearest door gap. |
| Meeting tables and their chairs | The table is a solid circle of radius 0.9 and each chair is solid, taken or not, as section 15 has it for desks. | A free ring round each table; 2.1 between the chairs of neighbouring tables; 1.2 or more from the chairs to every wall. |
| VP desk, its chair, the two visitor chairs | Solid boxes, as drawn. | 1.4 or more clear on the east, west and south sides, 1.3 behind the chair (16.12). |
| Break tables, stools | The table is a solid circle of radius 0.4; stools are solid circles of radius 0.2. | A free ring round each; a lane 1.8 or more wide runs the whole length of the break corner. |
| Desks, dividers, counter, CEO desk, walls | As section 15 has it: solid exactly as drawn, chairs included. | Unchanged. |
| Glass walls | Solid exactly like the walls they replace. The frame and the dark sill make them visible; a tap through glass walks round through the door. | Each has a door gap of 1.6. |
| Windows, keyboards, cups, desk objects, rings, shadows, light pools | Not solid; they are on or in something that already is, or flat on the floor. | |

- The path finder of section 15 takes its solids from the same list, so tap-to-walk goes round all of them, and a tap on a solid lands beside it.
- Agents' routes (section 3) pass none of them by construction; the step-2 test checks that no route segment enters a solid.
- A test places the visitor on each side of every new solid and asks for a walk to the other side; each must arrive.

### 16.11 Not in this look

No ceiling, ceiling lamps or roof; no rugs, pictures, clocks, whiteboard writing or logos; no real shadows, reflections, bloom or fog; no day-and-night clock (the scheme follows the device's light or dark setting only); no animated doors, steam, screens with moving content or swaying plants; no faces beyond the eyes and one simple mouth that follows the state; no per-person looks beyond the picks above; no terrace or second break room (one larger break corner holds everyone, 16.12).

### 16.12 The plan for up to 60 people: the VP room and the break corner

Part of **build step 2**; by the operator's decision neither is built before the new look. The floor grows 6 m to the east, to `x 0..36`, `z 0..24`; the visitor's bounds become `x 0.3..35.7`. The nine department cells, the aisles, the entrance and the CEO room do not move.

```
z=0  +--------+-----+-----------------+------+
     | CEO    | VP  | meeting hall    |      |
z=6  +--[d]---+[d]--+------[d]--------+      |
z=8  ================================[d]     |
     |     nine department cells      |break |
z=18 ================================[d]     |
     |        as in section 2         |      |
z=24 +--------------[entrance]--------+------+
     x=0      8    13                 30    36
```

| Room | Rectangle | Door | Walls |
|---|---|---|---|
| CEO room | `x 0..8`, `z 0..6` (48 m²) | as today, `(4, 6)` | as today |
| VP room | `x 8..13`, `z 0..6` (30 m²) | `(10.5, 6)`, gap `x 9.7..11.3` | glass toward the open floor (`z = 6`); `x = 8` and `x = 13` solid |
| Meeting hall | `x 13..30`, `z 0..6` | `(21.5, 6)`, gap `x 20.7..22.3` | glass toward the open floor; the board on the north wall `x 17.5..25.5` |
| Break corner | `x 30..36`, `z 0..24` (144 m²) | two, in the wall `x = 30`: `(30, 8)` and `(30, 18)`, gaps `z 7.2..8.8` and `17.2..18.8` | the wall `x = 30` is solid and 1.2 high |

**The VP room.** The VP is the agent whose id is `manager` (that is how the team's files define it), whatever its rank or role text says; nothing is added to the API.
- Desk 1.6 x 0.75 centred at `(10.5, 2.4)`, monitor and keyboard on it. The VP's chair at `(10.5, 1.7)`, facing south, toward the glass and the door. Two visitor chairs at `(9.9, 3.55)` and `(11.1, 3.55)`, facing the desk; nobody is ever placed on them.
- `working`: sits at this desk, screen lit. `blocked`: stands at the approach point `(10.5, 1.15)`. `idle`, `meeting`, `off` and an unknown state: as everyone. So the VP is seen leaving the room for the hall and the break corner.
- Route: anchor `(10.5, 8)`, door point `(10.5, 5.5)`, then `(12.2, 4.8)`, `(12.2, 1.15)`, `(10.5, 1.15)`, and onto the chair.
- The VP has no desk in its department's cell, and takes no slot there. The shirt, the emblem and the manager's jacket stay. When the board has no agent `manager`, the room stands with its desk empty and the screen off.
- The sign over the door says `office_room_vp`. A tap on the VP opens the same card as for anyone; a tap on the sign walks to `(10.5, 4.8)`. Choosing the VP in the panel stands the visitor at `(10.5, 4.2)`, facing the desk.

**The break corner.** 72 places, 12 of them sitting, so all 60 drawn people fit; one place is enough.
- Counter `x 30.6..35.4`, `z 0.2..0.8`, with the coffee machine. Three tables with four stools each (16.3).
- **People stand in small groups of two, three and four, facing each other**, turned every way and at uneven distances, as people do over coffee. Rows look like a queue, so there are none.
- Places 0 to 11 are the stools, table by table from the north, in the order north, east, south, west, each facing its table. Places 12 to 71 are 19 groups; their middles, turns and sizes are the table `GROUPS` in `office-look.js`. From the middle of a group to its people: 0.44 for two, 0.5 for three, 0.62 for four.
- No two people stand nearer than 0.85 to each other. **The first eleven groups (36 people) keep 1.4 from one another**, so that a group is seen as a group, and are spread over the whole room; the other eight fill the gaps when more people come.
- A person's place is its spot number (section 1.2); from 72 on, the first place no idle person has.
- The strip `x 30.1..32` is kept free of people and furniture along the whole length: that is the passage.
- Route: the cross aisles `z = 8` and `z = 18` run on through the doors to the lane `x = 31`. A place whose way leaves the lane at `z` up to 13 uses the north door (anchor `(31, 8)`), the others the south door (anchor `(31, 18)`). For a group: along the lane to the `z` of the group's turning point (in the same table), to that point, to the middle of the group, and out to the place; the point is chosen so that the way passes 0.34 or more from everybody's middle. For a stool: along the lane to the table's `z`, to `(32.2, z)`, and round the table on an eight-point ring of radius 1.4.
- The sign stands over the wall between the two doors, at `(30, 13)`. A tap on it walks to `(31, 13)`.

**Desks.** 56 roles are 55 desks in the nine cells and one in the VP room; 60 people are 59 and one, and the cells hold 72. A cell holds eight; the largest department has exactly eight today. If the departments ever need more than nine cells, the smallest departments with at most four people share a cell two by two, one row of desks each and each with its own sign over its row; only if that is not enough does the rule of section 9 leave someone out.

**New strings**, added to the strings module in every language in the same change:

| id | English | Hebrew |
|---|---|---|
| `office_room_vp` | VP room | חדר הסמנכ״ל |
| `office_room_count` | {room} · {n} | {room} · {n} |
| `office_room_break` (exists, unchanged) | as today | פינת קפה |

**Checked on paper:** the plan above, with every wall, desk, chair, stool, table and plant as a solid and the visitor as a circle of 0.3, was run through a small path search on the 0.4 m squares of section 15. Every free square is reached from the entrance, the VP room (behind the desk too), the hall and both ends of the break corner included, and no agent route in this section touches a solid. The 19 groups are checked by `tests/test_new_look_rooms_browser.py`: no place and no route to it touches a solid.

**What the tester checks:**
- the VP room, both sides of its desk and the space behind it are reached from the entrance with the walking stick alone and by tap; so are the hall and both ends of the break corner;
- the VP sits there when `working`, walks to the hall for `meeting` and to the break corner for `idle`, and opens the usual card;
- with 30 idle people nobody shares a place, the passage is free, the sign says 30, and every late or blocked person has a tag;
- with 60 people, 59 of them idle: nobody shares a place, people stand in groups and not in rows, the passage is free from end to end, and any one of them can be tapped and visited;
- above the cap (65 people, enough of them idle): exactly the cap is drawn, the sign counts all the idle ones, and the panel lists everybody.

### 16.13 How it was built

- **The flag** `FEATURE_NEW_LOOK` chooses between today's look and this one. Without the setting it is off; `render.yaml` switches it on for both sites. 16.9 says "behind the existing `FEATURE_OFFICE` flag"; the operator wants every setting to be one he can switch at any time, so the look has a flag of its own.
- **Where the code is:** `app/static/office-look.js` makes the colours, materials, light, pictures and figure parts. Places, routes, solids, labels and controls stay in `office.js`, one copy for both looks.

Step 1:
- **A balanced light.** Seen for the first time (2026-12-30) the warm light of 16.4 turned everything orange: the floor, the desks and the walls all missed their tokens. The tints of 16.4 are kept, but the whole is balanced so that a face looking up has exactly the colour of its token; the warmth is seen on the sides. "Within 8% per channel" (16.9) is 8% of the full range, 20 of 255.
- **Pale walls.** An upright face gets about half of the light a floor gets, so `--o-wall` came out beige by day and far too dark in the evening. Walls are painted lighter by what the light takes from them, less a tenth; they still have a sunny and a shaded side.
- **The view from above** on a wide screen has the one angle of 16.8, 20 degrees off the axis; on an upright phone it stays straight. Between the two views the lens opens during the last metres of the way down.
- **A late or blocked tag** keeps its thin outline: its own colour already separates it from the floor.

Step 2:
- **Where the code is:** the plan of 16.12 (`PLAN`: walls, rooms, places, routes) and the furniture are in `office-look.js`; the CEO's screen is laid out and drawn in `app/static/office-wall.js`, which gets its words and its ways to write from `office.js`.
- **A chair is kept.** Whoever sits in a meeting stays in their chair while others come and go; a newcomer takes the first free one. Otherwise everybody would change places at each refresh.
- **Lamp pools** end at the walls of their room, so no light lies on the other side of a wall.
- **More than nine departments:** the smallest ones share a block, a row of desks each, with a sign over its row.
- **On a phone, from above, the whole plan** names only those who must have a name (16.6): the free people of a crowded room are counted on its sign and get names when the visitor zooms in.
- **At the end of a walk** the view turns to the nearest person within 4.5 m when nobody near is in it.
- **What changes and what stands.** Who starts or stops working changes only the colour of a screen and its light on the evening floor. Both are written into the meshes that are there (`relight` in `office-look.js`); the furniture is built again only when a desk, a department or a colour changes.
- **The numbers in "and n more"** are always people, never departments, and one word that is longer than its line is cut with "…".
- **The screen's "and n more" line** can be pressed over a height of 0.27, more than the line itself, so that it is a finger's target also on a phone held sideways.
- **The CEO button** does not ask how to move when it brings the visitor from above: there is something to read first. The question comes on the first walk.
- **Two faults found on the way** were also in today's look and are corrected in both: a refresh sent an employee who was already walking back to the aisle; and the labels could lie half under a button.

Step 3:
- **Where the code is:** the parts and how they are drawn are in `office-look.js` (`people`); who is drawn whole, who has a ring and who holds a cup is decided in `office.js` (`chooseWhole`, `pose`).
- **The cap** is 60 with the new look and stays 40 without it, whose figures are heavier.
- **The hair** is larger than first drawn (0.18): the flat faces of a round shape lie inside its radius, so skin showed through, and the level hairline touched the eyes like a mask. `tests/test_new_look_heads.py` measures the shapes themselves.

### 16.14 The CEO room's wall

Part of **build step 2**, only with `FEATURE_NEW_LOOK` on; today's look keeps its grid of tiles. Where this section differs from sections 5, 6, 13, 14 and 19 and from 16.3 on the wall, the CEO desk or the CEO button, this section holds.

**One dark screen in a walnut frame that answers, in this order: does anything need me, who is working and on what, who is free.** People are not equal tiles any more: size follows importance.

#### The object

- One screen, `x 1..7`, `y 0.45..2.45` on the north wall: one plane 6 x 2 with one picture of 2048 x 683, unlit, no mark or logo. It is always drawn, also from far and from above (today it vanishes beyond 7 m), so it may have mipmaps.
- Frame: four boxes, 0.08 wide and 0.06 deep, `--o-wood`, in place of the frame of 16.3 (48 triangles).
- Evening only: a soft warm light on the wall round the frame, one more quad of the light-pool mesh (16.4) standing behind the screen, 7.4 x 3.2. It is still; nothing glows or pulses in the picture.
- The plant and lamp of the north-east corner stand along the east wall, `(7.4, 0.6)` and `(7.4, 1.05)`, beside the screen and not in front of it.
- **The CEO desk moves** out of the line of sight: against the east wall, turned a quarter, centre `(6.9, 4)` (it takes `x 6.5..7.25`, `z 3.2..4.8`), the chair on its east side. The middle of the room is free floor.

The screen has the same colours by day and in the evening, like every monitor in the office:

| Token | What for | Value | Contrast |
|---|---|---|---|
| `--w-ground` | the screen | `#1D2427` | |
| `--w-card` | quiet cards | `#303B3F` | text on it 10.2, muted 6.3 |
| `--w-text` / `--w-muted` | text / second line | `#F4F1EA` / `#B9C2BF` | on the ground 14.0 / 8.6 |
| `--w-line` | outline of a filter that is not chosen | `#8A9591` | on the ground 5.1 |
| `--w-work` | card of a person at work | `#1F5F5B` | text on it 6.5 |
| `--w-late` / `--w-stuck` | card and mark of a late / stuck person, text in `--w-ground` | `#FF9A8F` / `#F0B560` | 7.7 / 8.6 |

Late and stuck always carry their word too; teal always comes with a bubble or the state word.

#### What is on it

The screen has two parts. The **first part**, 3.2 m wide, is where reading starts: the east end (`x 3.8..7`) in Hebrew, the west end (`x 1..4.2`) in English. The **second part** is the other 2.8 m. Everything important is in the first part, and that is what a phone is pointed at. Inner margin 0.06, gaps 0.05.

```
first part (3.2 m)                       second part (2.8 m)
+--------------------------------------+------------------------------+
| 1 late · 5 working · 2 meeting · 28  |  (face) bubble  (face) bubble|
| [✓ All] [Needs me] [Working] [Not w.]|  (face) bubble  (face) bubble|
| +------------------+ (face) bubble   |                              |
| | needs the CEO    |                 |  Free · 28                   |
| +------------------+ (face) bubble   |  Build 7 · Review 4 · ...    |
+--------------------------------------+------------------------------+
```

1. **Counts**, 0.20 high, text 0.12, in two rows of 0.155 when one is not enough: late, stuck, working, in a meeting, free, then off and unreadable, each as number and word. A count of zero is left out. Late and stuck are filled marks and stand first. Late counts people who are also counted by their state; the others add up to everybody. The counts are always of everybody, whatever the filter.
2. **The filter**, four buttons 0.44 high, text 0.12 (next section).
3. **What needs the CEO**, a card 1.45 x 1.05 in `--w-late` or `--w-stuck`: role (0.17, bold), "7 minutes late" or "Stuck" (0.14, bold), the task's title (two lines at most), "Deadline 14:20", and the finish line. It is the first person in trouble order. When more need the CEO, the last line says "and 2 more", and a tap on that line chooses "Needs me".
   - **Nobody late or stuck:** the same card in `--w-card`, with "Nothing is late or stuck" and under it the nearest deadline of an open task: time, title, role. The layout does not jump, and the calm state still says something useful.
   - **The finish line** follows the rule under "The expected finish" below.
4. **People at work**, as bubbles, next to that card and on into the second part.
   Beside the card, under one of them, stands **the button to everybody**, "All employees · 45" ("Everybody, page by page", below).
5. **Free**, in the second part, 0.5 high: "Free · 28", then the departments with their numbers, largest first, in running text of 0.11, each with a small head in the department's colour before its name. At most four lines; the rest is "and 3 more". With six free people or fewer their roles are written instead of numbers.

Names never run out of their place: one line, smaller down to 0.11, then "…". Minimum text height is 0.12 in the first part and 0.11 in the second.

#### The bubbles

A person at work is a card in `--w-work`: the face (the same skin, hair and shirt as the figure, drawn in the picture), the role in bold, and a speech bubble in `--w-text` with dark words and a small tail toward the face, holding the `doing` sentence. Somebody in a meeting has "In a meeting" in the bubble when `doing` is empty.

| At work | First part, beside the card | Second part, above "Free" |
|---|---|---|
| none | "Nobody is working now", muted; from 130% text, where the first card and the button to everybody fill the first part, it stands at the top of the second | only "Free", which may use the rest of the height |
| 1 | one card, 1.55 x 0.75, over the button to everybody: bubble of up to four lines | only "Free" |
| 2 to 5 | the same card | up to four cards, two by two, 1.3 x 0.62, bubble of two lines |
| 6 or more (so also 12) | the same card | five rows the full width, 0.22 high, without a face: role in bold, then one line of `doing`; when there are more than six at work the fifth row says "and 6 more" and a tap on it chooses "Working" |

A long sentence is cut at a word with "…". **A tap anywhere on the card, the bubble or the row opens that person's card**, which has the sentence whole; there is no second kind of window.

#### The filter

Four choices, one always chosen: **All**, **Needs me** (late or stuck), **Working** (`working` and `meeting`), **Not working** (everybody else, the stuck ones included).

- The chosen button is filled `--w-text` with dark bold text and a check mark "✓" before the word; the others are an outline with light text. So the choice is told by the mark and the fill, not by a colour.
- **All** is the layout above. The other three use the first part below the buttons and the whole height of the second:
  - *Needs me:* cards 0.5 high, four in the first part (1.5 wide) and six in the second (1.3 wide), two by two (role, late or stuck, task, finish line). Nobody: "Nothing is late or stuck".
  - *Working:* bubble cards, four in the first part (1.5 x 0.5, two lines) and up to six in the second (1.3 x 0.59, two lines); with 11 or 12 at work the second part has eight (1.3 x 0.43, one line), so 12 people are seen at once.
  - *Not working:* roles in running text under their department's name, the state word after anybody who is not simply free. The first part is filled first.
  - What does not fit ends in "and 5 more"; a tap on it opens the list with the same filter.
- **The list** ("All employees") has the same four as a row of radio buttons at its top, 44 px high, real HTML, for keyboard and screen readers. Wall and list always show the same choice. With "Not working" chosen, those who are off are listed without `#panel-more`.
- **Remembered:** the choice is in the address (`?show=late`, `working`, `resting`; nothing for All), so it can be shared, and on the device (`localStorage`, inside try/catch). The address wins, then the device, then All. The address changes without a page load and keeps its other parts.
- The filter changes only the wall and the list. Nobody disappears from the office, and the late and stuck counts stay in view whatever is chosen.

#### Everybody, page by page

The operator, 2026-12-30: on this screen too he wants to see everybody. "All" opens as the overview above, because the first question is whether anything needs him. **"All employees · 45" on it leads to everybody**, one press away:

- **The same people in the same order as the list:** late first, the latest at the top, then stuck, then the rest; those who are off too. Both read `model.people`, so they cannot differ.
- **One row for each person:** the role, and at the end how late, "Stuck" or the state. A role is not cut: where it has no room beside the state it takes two lines, the state beside the second. Where "10 minutes late" does not fit it says "Late"; a number cut in half would say nothing. A tap opens the card, and after it is closed the same page is there.
- **A page is what the visitor has in front of them:** six people in the first part; in a wide window twelve more in the second; in a low window sideways the columns of the second part that are wholly in the picture and under no control. On a phone the second part goes on with whoever comes next, and turning the page moves on by six, so nobody is passed over. With large text two, and five in the second part; the counts then give their row to the people.
- **Buttons on the screen itself:** "Previous" and "39 more", with an arrow the way one reads, 0.3 high, and between them "1–6 of 45". They stand in the same place on every page. On the first page it says "Overview" in the place of "Previous", since that is where it leads; on the last there is no "more". A tap on a filter, "All" too, starts from its beginning.
- **By keyboard** in this room, with the scene in focus: Page Down and Page Up. What is shown is read aloud ("Employees 7–12 of 45"; back before the first page "The overview"); the people themselves are read in the list.
- **No swipe.** A drag there looks round, and a page that turned when somebody wanted to look aside would be wrong half the time.
- **No movement:** a page is there at once, for everybody.
- When the phone is turned, the page begins with the same person. When people leave and the page is empty, the last page there is.
- **Adding and taking off people** comes with hiring, when the site can write; until then the manager is told. In the row of filters about half a metre can be had for "Add" by drawing the four closer together (worked out, not built).

#### The expected finish

A new optional task field, `expected`: date and time with its offset, like `deadline`; the owner's current honest estimate of when the task will be finished. It does not replace or move the deadline, and lateness is still worked out from the deadline alone.

- **API:** `expected` in each task of `/api/board`, `null` when missing. It is checked like `deadline`: a value that is not a date is `null` and named in `faults` (`field_expected`). Missing is not a fault.
- **Which finish is shown,** for a task that is not `done`:
  1. `expected`, when it is present and still ahead: "Expected finish 15:05";
  2. `expected` present but already past: "Finish time not known", because the estimate has run out and nobody has renewed it;
  3. `expected` missing: `started` plus `estimate_min`, when that is still ahead;
  4. otherwise "Finish time not known".
- **Where:** the finish line on the wall (the large card and the "Needs me" cards); the employee's card, in the task's line after the deadline, also where there is no 3D; and the task's card on the list page, as its last line. On both cards only cases 1 and 3 are shown; an unknown finish is said there only for a late task. A finish that is not today has its date first, as deadlines have. A date in another year has its year only when it is more than 183 days away.
- "Still ahead" is measured on the page's clock (the server's time plus the time passed since), so the line changes on time between refreshes.
- **In `team/board-format.md`**, one line in the table of task fields: | `expected` | Optional. Date and time of the finish as the owner honestly expects it now. The owner sets it as soon as the task will not finish by its deadline, and renews it when it changes; the deadline stays as it is. |

#### Arriving, and what lies on the screen

- **The CEO room button no longer opens the list.** The wall now says what the list said, and on an upright phone with the browser's own bars the sheet leaves too little room for both. While the visitor is in the CEO room the view button's place is taken by the button `office_everyone`, which opens the list. "Back to the office" stays the primary button.
- **Facing the wall:** the visitor arrives square to it (yaw 0), never at an angle, at the spot from which the first part is whole and as large as possible inside the **clear area**: the canvas less the top row, the bottom row, both sticks when shown and an open sheet, with 4 px to spare. To bring it into the clear area the visitor stands further to one side and looks up or down; the wall is never turned. Search `x 0.8..7.2`, `z 0.9..5.6`, pitch 35 down to 20 up, free floor only. When the clear area is on both sides of or above the sticks, the choice is the one that shows the wall larger.
- On a wide screen the same rule is used for the whole screen, both parts.
- When the phone is turned, or the sticks are shown or hidden, a visitor who has not moved since arriving is placed again. When the list is opened there, the same is done if the first part still gets at least 90 px per metre; otherwise the view stays.

Worked out for the first part (not measured in a browser):

| Screen | px per metre | Filter button | Main text (0.12) |
|---|---|---|---|
| 390 x 844 upright, sticks | 119 | 52 px | 14 px |
| 390 x 664 upright, sticks, two top rows | 116 | 51 px | 14 px |
| 844 x 390 sideways, list open | 127 | 56 px | 15 px |
| 844 x 340 sideways, sticks | 103 | 45 px | 12 px |
| 667 x 331 sideways, sticks | 99 | 44 px | 12 px |

#### A phone held sideways (the whole office, not only this room)

- **Nothing that is read is ever under a control.** The sticks count as page buttons: no label, bubble or sign is placed under the top row, the bottom row, a stick or an open sheet. It is moved clear or, for a sign, not shown, as sections 14 and 15 already have it for the two rows. The first part of the wall is kept clear by the arrival rule.
- On a screen lower than 460 px each stick is 104 px instead of 132, and stays in its corner.
- **The sticks are hidden while a sheet or a card is open**; they do nothing then and only cover the scene.

#### Taps, drawing and cost

- Whoever is left out is counted: "and n more" stands whole at the end of the line, and one department or one line of a card fewer where it has no room. With the counts in two rows the filters of the pages are lower, so that the rows of names stay high enough to press.
- Each thing drawn keeps its rectangle on the wall. A tap that meets the wall before any figure is matched to them: a person opens the card, a filter button chooses, "and n more" as said above, the counts and the free departments open the list ("Free" with "Not working" chosen). A filter button and a button of the pages also take a tap up to 12 px outside them, below the edge of the screen too. Whatever draws the screen anew is followed by two more frames: WebKit went on showing the old picture until then. A tap on an empty part does nothing. The rules of section 15 on one press, one action hold. From above, a tap on the wall is a tap on the room.
- The picture is drawn again only when a word on it, the filter, the language or the colour scheme changes; a refresh that changes nothing draws nothing.
- No new draw call: the screen is the one plane of 16.7, the frame is in the merged mesh, the evening light is in the light-pool mesh. Triangles: 2 more than 16.7. No image file.

#### New strings

| id | English | Hebrew |
|---|---|---|
| `wall_filter` (the group's name) | Show | הצגה |
| `wall_all` | All | כולם |
| `wall_needs` | Needs me | לטיפולי |
| `wall_working` | Working | בעבודה |
| `wall_resting` | Not working | לא בעבודה |
| `wall_n_late` / `_one` | {n} late / 1 late | {n} באיחור / אחד באיחור |
| `wall_n_stuck` / `_one` | {n} stuck / 1 stuck | {n} תקועים / אחד תקוע |
| `wall_n_working` / `_one` | {n} working / 1 working | {n} בעבודה / אחד בעבודה |
| `wall_n_meeting` / `_one` | {n} in a meeting / 1 in a meeting | {n} בישיבה / אחד בישיבה |
| `wall_n_free` / `_one` | {n} free / 1 free | {n} פנויים / אחד פנוי |
| `wall_n_off` / `_one` | {n} off / 1 off | {n} לא פעילים / אחד לא פעיל |
| `wall_n_unreadable` / `_one` | {n} unreadable / 1 unreadable | {n} לא קריאים / אחד לא קריא |
| `wall_calm` | Nothing is late or stuck | אין איחורים ואין תקועים |
| `wall_next` | Next deadline {time} | הדדליין הבא {time} |
| `wall_finish` | Expected finish {time} | סיום צפוי {time} |
| `wall_finish_unknown` | Finish time not known | זמן הסיום לא ידוע |
| `field_expected` | expected finish | סיום צפוי |
| `wall_nobody` | Nobody is working now | אף אחד לא בעבודה עכשיו |
| `wall_free` | Free · {n} | פנויים · {n} |
| `wall_everybody` | All employees · {n} | כל העובדים · {n} |
| `wall_page_back` | Previous | הקודמים |
| `wall_page_first` | Overview | מבט כללי |
| `wall_page_next` / `_one` | {n} more / 1 more | עוד {n} / עוד אחד |
| `wall_range` | {range} of {n} | {range} מתוך {n} |
| `wall_range_said` (only read aloud) | Employees {range} of {n} | עובדים {range} מתוך {n} |
| `wall_overview_said` (only read aloud) | The overview | המבט הכללי |

Reused: `state_*`, `task_late`, `task_late_soon`, `label_deadline`, `office_wall_more`, `office_wall_more_one`, `office_everyone`, `office_dept_none`.

#### What the tester checks

- Boards of 4, 36 and 45 people; 0, 1 and 4 late or stuck; 0, 1, 5 and 12 at work; the longest role names; both languages; day and evening.
- At each size of the table above: on arrival the first part is whole, square to the visitor, and no control is over it (its corners against the controls' rectangles). No text on the wall runs out of its card.
- The finish line with `expected` ahead, past, missing and not a date, on the wall and in the employee's card.
- Every filter by tap on the wall and by keyboard in the list; the choice is the same in both and is there after a reload; a late person appearing while "Working" is chosen shows in the counts.
- A tap on a bubble, on the large card and on a row opens the right card; "and n more" does what is said above.
- Journeys 6 and 7 of section 15 change: the CEO button brings the wall, and the list opens from its own button. The others pass unchanged.
- The picture's redraw count stays the same over ten refreshes with the same data; draw calls and triangles against 16.7.
- Screenshots: `office-ceo-*` upright and sideways, and new `office-ceo-calm-*`, `office-ceo-filter-*`.

## 17. Changes after the ninth review

- **A stick never stays pushed** (Z1). Both go to rest when the page is hidden, left or loses the focus. A finger that is no longer on the screen is let go at the next touch anywhere, and a new first finger takes over a stick whose last touch never reported its end.
- **A jump ends where one can stand and walk away** (Z2): the wanted spot when it is free and has a way to the entrance, otherwise the nearest one that is and does, at least 1.4 m from the person visited. This holds for visiting an employee and for going down from above.
- **The first picture is drawn again** (Z3). WebKit did not show the picture that was drawn in the moment its canvas appeared, and the office stayed empty until the next refresh of the data. It is now drawn again in the next frame, after 0.25 and 1 second, and when the page and its fonts are ready.
- **A sign does not hide a head** (Z6): at eye level it moves up from in front of the people, as it does from their labels.
- **The scene stops the browser's own answer to a touch** (an iPhone's magnifier); taps and drags are pointer events and are not affected.

## 18. Two languages (T-018)

- **Which language:** the visitor's own choice, then `?lang=`, then `DEFAULT_LANG` (English). The rules are in the README, "Languages". Section 10 lists every string in both.
- **The switch** is the last item of the top row: the two languages by their own names, side by side, the current one bold and underlined and marked `aria-current`. They are links, 44px high, so they work by mouse, touch and keyboard and without the script. Choosing one reloads the page; the office opens from above again.
- **Mirrored with the direction:** the rows of buttons, the notices, the side column (at the end of the line: left in Hebrew, right in English), the rows of the list and the card, the bubble's lines, and the CEO room. On the screen wall the first tiles (late, then blocked) are where reading starts: the east end in Hebrew, the west end in English; the visitor stands and looks the mirror image, so the review findings about tiles and sheets (O4, U4, Y1) hold in both.
- **Not mirrored:** the plan itself, the way the scene is dragged, and the joysticks (walking left, looking right: it is the hands that matter).
- **Mixed text:** a role from the board inside a sentence of the page is isolated, so "מפתחת · Late" and "Developer · באיחור" read in the page's order. Ids, numbers and times stay left to right.
- **Dates** that are not today: "29.12" in Hebrew, "29 Dec" in English. The year stands there only when it is another one and more than 183 days away.

## 19. The whole team in the office (T-026)

The demo board holds everybody who has a file in `team/roles/`; most are at work and some are on a break. Where this section differs from sections 2, 3, 6, 9, 13 and 15, this section holds. It describes today's look; the larger break corner and the VP room of section 16.12 belong to the new one.

- **The break corner** has 40 standing places in the room as it is. Between the two halves a way is kept from the door to the counter: 1.7 m between the people's middles, about 1.2 m between their shoulders. A person's place is its spot number; one whose number is above 39 takes the first place that nobody has. The same rule holds in the meeting hall, with 36 places.
- **A crowded room.** From 7 people on, somebody in the break corner or in the meeting hall who is neither late nor blocked has a name only where the name fits within 24 px of its own place, from above and at eye level. Everybody else, and everybody late or blocked wherever they are, always has a label, and those are placed first, together with whoever is closer than 5 m. The person the visitor was just taken to is named before anybody else. A figure without a name can be tapped and opens its card.
- **The two rooms' signs say how many are there** (`office_room_count`) from one person on. The number is everybody the board says is there, those beyond the cap included. The sign of a crowded room is placed before the names inside it, so it is not pushed away by them.
- **More than 40 people.** The ones left out are those last in trouble order: the ones on a break. When only they are left out the list says `office_more_break`; otherwise `office_not_shown`. The list always holds everybody.
- **More departments than the nine blocks hold.** Whoever is working or blocked and has no desk of their own sits at a free desk in another block, or at the desk of somebody who is away from it. Nobody who works is missing from the scene. In the new look the free desk stays theirs in every state, so a change of state builds no furniture again.
- **The screen wall** has 42 tiles. With more people the last one says how many there are besides (`office_wall_more`). A name that is wider than its tile is written smaller, on two lines, and never runs into the next tile.
- **Visiting somebody in a crowd** puts the visitor at least 0.5 m from everybody else and, where such a place exists, with nobody within 0.35 m of the line between the two.
- **A tap opens what is seen under the finger:** a name tag (and from above a sign) first, because it is drawn over everything; then the nearest of the bodies, bubbles and signs that are really there, so nobody and no sign standing behind takes the tap; and only when there is none, the person whose place is within a finger's width (22 px, or their 0.8 m of floor), so somebody alone or far away is easy to press.
- **Draw calls.** Somebody who stands still is drawn in one piece instead of five. With 40 figures the scene takes about 100 calls (it was about 230), against the limit of 220.

## 20. The accessibility menu (T-044)

**Built** (2026-12-30), for today's look; the parts that belong to the new look (16) come with it. How the open points were read is in 20.12. It holds for the list page, the office and the sign-in page with every other plain message page (`error.html`). `docs/design.md`, section 11, points here.

The site is built to meet WCAG 2.2 AA with the menu untouched, and was checked for it with automated tests and by review; a real screen reader, a real phone and high contrast on a real Windows computer are not checked yet. This is not a certification or a statement of legal compliance. The menu is an addition and repairs nothing (rule 20). That is why the buttons for zooming and turning (20.7) are on the scene for everybody and are not an option of the menu.

Two flags, both on by default: `FEATURE_A11Y_MENU` (the button, the sheet and the options; off means no choice is applied either) and `FEATURE_VIEW_BUTTONS` (20.7).

### 20.1 The button

One button, `#a11y-open`, on every page but one: the bare page that refuses somebody who comes past the proxy or by a strange host name has no menu, because its files are refused too. Its icon is a plain drawing of a person in a circle, made for this project, as inline SVG in `currentColor`, 24 px. Its name is `a11y_title`; it has `aria-haspopup="dialog"`. It never moves and never shows a count or a mark for "something is on".

| Page | Where | What it shows |
|---|---|---|
| List | first of the buttons in the header, `.top__actions` | icon and word |
| Sign-in and message pages | first in the header's row, before the language switch | icon and word |
| Office, upright and sideways | first in the top row, at the start of the line (right in Hebrew, left in English), before the notices | icon alone, 44 x 44 |

- **Nothing is covered.** In the office it is an ordinary item of the top row, which signs, labels, the wall and the sticks already stay clear of (sections 14, 15). At 390 px the top takes two rows in Hebrew and three in English, where the movement button goes to the second. At 844 and 667 px sideways everything is one row. The sticks and the view buttons are at the bottom.
- **Tab order.** List: the skip link, then this button. Office: this button, the notices, the movement button, the list link, the languages, and only then the scene; for that `.hud--top` moves before `#stage` in the HTML. Message pages: it is the first stop.
- **Alt+A** opens it from anywhere except a text field. It is written in the sheet's last line.
- Without the script the button stays `hidden`; the pages work as they do now.

### 20.2 The sheet

`<dialog id="a11y" class="sheet">`, the sheet the office already has, now on all pages: from the bottom on a phone (at most 70% of the height), a column at the inline end from 900 px and on a screen lower than 460 px. The page behind is not dimmed, so every change is seen at once. All rules of a sheet hold: focus on the title when it opens and back to the opener when it closes, Escape, a tap outside, no press during the quiet time, never two sheets at once.

```
Accessibility                              [✕]
Text size        [ − ]   115%   [ + ]
Contrast         (✓ Site colours) (Light) (Dark)
Text             [Wider spacing] [Readable font]
Motion           [Stop motion]
Finding things   [Highlight links and buttons] [Large cursor]
[Reset all]
Saved in this browser only. Keyboard shortcut: Alt+A.
```

- An option is a real button with `aria-pressed`; its label never changes. When it is on it is filled, bold and has "✓" before the word, so the state is not colour alone and survives forced colours. Contrast is a group of three, one always chosen. Groups are `role="group"` with a visible heading. Buttons are at least 44 px high.
- The size buttons are disabled at the ends. A size change keeps the pressed button where it was on the screen, by scrolling the sheet.
- One status line (`role="status"`) says each change once: "Text size 130%", "Stop motion: on".

### 20.3 The options

| Option | Values | Ordinary HTML | The 3D scene and everything drawn |
|---|---|---|---|
| **Text size** | 100, 115, 130, 150, 175, 200% | The root font size, as a percentage, so it multiplies the reader's own browser size. All type is already in `rem`. | Name tags, signs and bubbles are drawn and shown larger by the same factor; see 20.4. |
| **Contrast** | Site colours, Light, Dark | The page's tokens get the values of 20.5: 7:1 or more for all text, 2 px edges on buttons, cards and badges. | The scene is recoloured the way it is when day turns to evening: the `--o-*` tokens of 20.5, no planks, no light pools. Tags, signs, bubbles and the CEO wall use the same black and white. |
| **Wider spacing** | on, off | The values of WCAG 1.4.12: line height 1.5 or more, 2 em after a paragraph, letters 0.12 em, words 0.16 em. | The same in drawn text: line height 1.5, letter and word spacing where the canvas supports them; elsewhere the words are placed one by one with the wider gap. Texts are measured after spacing, so they wrap and never run out. |
| **Readable font** | on, off | Arial and the like for everything, task ids included; weight 500 for running text; nothing smaller than 14 px; second lines in the full text colour. | The same family and weight; second lines in the full text colour. |
| **Stop motion** | on, off | No transition, no animation, no smooth scrolling. | Exactly what `prefers-reduced-motion` does today (section 5), through one function: people are in their new place and pose at once; going to a room, to a person, up or down, tap to walk and the view buttons are cuts. Walking and turning by keys or stick stay: the visitor drives them. |
| **Highlight links and buttons** | on, off | Links and buttons get an underline and a 2 px outline; the focus ring is 5 px. | What can be pressed gets a 3 px outline in `--accent`: tags, bubbles, signs, and on the wall the filter, the cards and "and n more". The keyboard's current figure gets 6 px. |
| **Large cursor** | on, off | A black arrow 48 px high with a white edge, seen on any background. One small PNG in `app/static/`, drawn for this project (Safari takes no SVG cursor). | The same, set on the canvas. |
| **Reset all** | | Every option back to its first value. | The same. It does not touch the language, the way of moving, the paused refresh or the wall's filter: those are not options of this menu. |

- **Large cursor** is offered only where there is a mouse or a trackpad (`any-pointer: fine`); on a touch phone it would do nothing. Within about 50 px of the window's bottom and right edges, where the picture (36 by 48) does not fit whole, the browser itself draws the usual small cursor.
- **On the sign-in and message pages** the same menu is shown in full, so a choice can be made before getting in; it is kept for the next page.

**Left out, and why:**

| Option | Why not |
|---|---|
| Black and white | No meaning here is carried by colour alone, and the two contrast choices already give a scene almost without colour. Phones and computers have it as their own setting. |
| Reading guide, highlighted headings, text aligned to the start | For long articles. Here are short cards; text is aligned to the start already and headings are few. |
| Picture descriptions | There are no pictures. The scene has the list page as its equal. |
| Bold text | Part of "Readable font". |
| Pause refresh, way of moving | They exist (20.6). |
| Reading aloud | The phone's and the computer's own screen reader does it on the list page, better. |

### 20.4 Drawn text and the text size

- **Tags and signs** are 24 and 18 to 30 px high at 100% and grow by the factor. A tag is never wider than 90% of the view: a longer role goes on two lines. From 115% on, the crowded-room rule of 16.6 holds in every room, its 24 px multiplied too: whoever is neither late nor blocked has a tag only where it fits near its own place. Late and blocked people and the person being visited always have theirs. Whoever has no tag can be tapped and is in the list.
- **Bubbles:** the picture is made larger, not stretched, up to three lines of `doing` from 150% on, and at most 82% of the view's width as today. From 150% on, the three nearest people have a bubble instead of six.
- **The CEO wall** is laid out again with every text and button height multiplied, by at most 1.5: beyond that the first part cannot hold the counts, the filter and one card. From 130% on, the filter's four buttons stand two by two and the counts take two rows when one is not enough; with usual text they first get smaller. No count is left out. What no longer fits goes in this order: the free departments, the bubbles of the first part, the second line of a card; each time with "and n more". The large card for what needs the CEO never goes. The list has the full 200%.
- **The buttons on the scene** grow with the text, and their rows wrap. The scene keeps at least 40% of the screen's height free of controls: when a size would take more, the buttons' text stays at the largest size that does not. From 130% on the movement button says "Movement" without the current choice. The sheets and cards always get the whole size.

### 20.5 The two contrast sets

| Token | Light | Dark |
|---|---|---|
| `--bg`, `--surface` and every `-bg` | `#FFFFFF` | `#000000` |
| `--text`, `--line`, `--hair` | `#000000` | `#FFFFFF` |
| `--muted` | `#333333` (12.6) | `#D9D9D9` (14.9) |
| `--accent` | `#00308F` (11.5) | `#FFE14D` (16.1) |
| `--late` | `#8B0000` (10.0) | `#FF9A9A` (10.3) |
| `--block` | `#5C3700` (10.5) | `#FFC15E` (13.0) |
| `--warn` | `#4D3800` (11.2) | `#FFE08A` (16.3) |
| `--o-floor`, `--o-plank` | `#FFFFFF` | `#000000` |
| `--o-wall` / `--o-wall-top` | `#D9D9D9` / `#000000` | `#8C8C8C` / `#FFFFFF` |
| furniture (`--o-desk`, `--o-wood`, `--o-leg`, `--o-pot`, `--o-leaf`) | `#5A5A5A` (6.9 on the floor) | `#B5B5B5` (10.2) |
| `--o-trousers` | `#2C3440` (12.6) | `#C8CED8` (13.3) |
| `--dept-0..8` | the light values of 16.2 (at least 5.0) | the dark values of 16.2 (at least 8.0) |
| `--o-sign` / `--o-sign-text` | `#000000` / `#FFFFFF` | `#FFFFFF` / `#000000` |
| wall: `--w-ground`, `--w-card` / `--w-text`, `--w-muted`, `--w-line` | `#FFFFFF` / `#000000` | `#000000` / `#FFFFFF` |
| wall: `--w-work` | `#FFFFFF`, 2 px black edge | `#000000`, 2 px white edge |
| wall: `--w-late`, `--w-stuck` | `--late`, `--block`, with white text | `--late`, `--block`, with black text |

In brackets: contrast against the page or the floor. Colour stays only where it helps to find something: links, late, stuck, warnings, shirts. A link is also underlined, and late, stuck and warnings have their word. A chosen filter or option is the text colour filled, with "✓". `color-scheme` is set to `light` or `dark` to match, so the browser's own parts follow.

### 20.6 One source of truth

One small script, `app/static/a11y-first.js`, on all pages, owns the choices and works out what holds now (`a11y.js` is only the button and the sheet). Nothing else reads the storage or asks the system. It puts the result on `<html>` as attributes (`data-text="130"`, `data-contrast="dark"`, `data-spacing`, `data-font`, `data-still`, `data-links`, `data-cursor`) and sends one event, `a11y:change`. The office's `reducedMotion` and its question about day and evening are replaced by the answers of this script, and on the event it recolours, measures and draws again once.

| What holds | Is worked out so |
|---|---|
| Still or moving | still when the option **or** the system's reduced motion says so. When the system does, the option is shown on and disabled, with "Set by this device's settings" under it. |
| Contrast | 1. forced colours: the browser's own colours, the three choices disabled with "Set by this device's settings"; the scene, which the browser cannot recolour, takes Dark or Light, as the system's scheme is. 2. otherwise the visitor's choice of Light or Dark, also against the system's scheme. 3. otherwise, with "Site colours", the system's scheme; and if the system asks for more contrast (`prefers-contrast: more`), the matching set of 20.5. |
| Text size | the option times the browser's own font size times the browser's zoom. None replaces another. |

- **Controls that exist stay where they are, and only there.** "Pause refresh" stops new data and stays in the list's header and at the foot of the office's list. "Stop motion" stops gliding and does not stop the data. The way of moving and the drag direction stay in the movement sheet. The menu has none of these, and says nothing about them.
- Options do not switch each other on or off. When two touch the same thing, contrast decides colours, readable font decides the family and weight, spacing decides distances, size multiplies last.
- **With today's look** (`FEATURE_NEW_LOOK` off) the same options work; the scene takes its four `--scene-*` tokens so, light / dark: floor `#FFFFFF` / `#000000`, walls `#B5B5B5` / `#8C8C8C`, desks `#5A5A5A` / `#B5B5B5`, chairs `#2C3440` / `#C8CED8`.

### 20.7 Zooming, moving the plan and turning by buttons

For everybody, always there, so that nothing in the office needs a drag, a pinch or a wheel (finding M4 of the accessibility review). It takes the corner where the looking stick is, which is empty when the visitor walks by tapping.

```
from above            from above, zoomed in      at eye level
[ − ] [ + ]           [ − ] [ ↑ ] [ + ]                [ ↑ ]
                      [ ← ] [ ↓ ] [ → ]          [ ← ] [ ↓ ] [ → ]
```

- Each button is 44 x 44 with 4 px between; the group is 140 x 92, bottom right in every language (as the stick is), just above the bottom row. The group is a page control: labels, signs and the wall's arrival rule stay clear of it. It has the group name `view_buttons`.
- **One press, one step:**

| Where | Button | Step |
|---|---|---|
| From above | + and − | 1.4 times closer or further, between the whole plan and four times closer (so four or five presses), about the middle of the view |
| From above, zoomed in | arrows | the view moves over the plan by a third of its width or height, and stops at the plan's edge |
| Eye level | left, right | the visitor turns 30 degrees |
| Eye level | up, down | the look rises or drops 10 degrees, within the pitch limits |

- A step takes 0.2 s; with motion stopped it is a cut. A press during a step adds the next one. There is no need to hold a button. A button that can do no more is `aria-disabled` and keeps its place and the focus. The arrows of the plan appear and go with the zoom; when they go while one has the focus, the focus moves to "+".
- **With joysticks chosen:** at eye level the looking stick has this corner and the arrows are not shown. From above, "−" and "+" stand over the looking stick on an upright phone and beside it, toward the middle, on one held sideways; the stick moves over the plan.
- **Sideways without sticks** the group is in the same corner. It ends at least 60 px below the top row at 331 px of height.
- Walking needs no new button: a single tap on the floor or on a sign walks, and the arrow keys walk.
- **Keyboard,** with the focus on the scene: "+" and "−" zoom from above; Shift with an arrow moves the plan from above, and at eye level looks up, down or turns by the same steps. A key that is held down makes at most one step in 400 ms, on the buttons and with motion stopped too (each repeat was a step, and the view flashed; WCAG 2.3.1); separate presses all count. The plain arrows walk and turn as now. They work only while the scene has the focus. `office_keys` is extended.
- Hidden, like the sticks, while a sheet or card is open.

### 20.8 Where the choice is kept

- In this browser only: `localStorage`, one entry `office-a11y` holding only the options that are not at their first value, inside try/catch; without storage the choice holds for the page. The choices are never put in a cookie, an address, a request or the log. Which files a page asks for does not depend on the choices: every page that has the menu asks for the large cursor's picture (`cursor.png`), for everybody (the browser may already have it; a hidden `<img>` in `a11y.html`, at the address the stylesheet has), and choosing an option causes no request. Values that are not on the lists of 20.3 are ignored.
- `app/static/a11y-first.js`, a few lines in `<head>` before the stylesheet, puts the attributes on `<html>` before anything is drawn, so nothing flashes or jumps. Both are files of this server; the content policy does not change, and there is no inline script or style.
- Another open tab follows at once (the `storage` event).
- The README's list of what is kept in the browser gets this entry in the same change.

### 20.9 Nothing breaks

These hold for every option alone and for all of them together at their strongest, on every page, in both directions:
- at 320 px, and at browser zoom 200% and 400% on 1280 px: no sideways scroll, nothing cut, nothing covering something else, except inside the scene, whose equal is the list page;
- all of 1.4.12 with 200% text: cards and sheets grow in height; rows of buttons wrap; a table of facts goes to one column when two do not fit;
- only logical properties; the icon, "+" and "−" are not mirrored; the arrows of 20.7 mean the screen's directions and are not mirrored; the percentage and "Alt+A" are isolated left to right;
- focus stays visible: 3 px, or 5 px with the highlight, at least 3:1 in both contrast sets;
- the budget of 16.7: no draw call and no triangle is added. Larger tags use larger pictures only from 130% on.

### 20.10 Texts

For the translator to check. Names of the options are what is read aloud.

| id | English | Hebrew |
|---|---|---|
| `a11y_title` | Accessibility | נגישות |
| `a11y_size` | Text size | גודל הטקסט |
| `a11y_size_up` | Larger text | הגדלת הטקסט |
| `a11y_size_down` | Smaller text | הקטנת הטקסט |
| `a11y_contrast` | Contrast | ניגודיות |
| `a11y_contrast_site` | Site colours | צבעי האתר |
| `a11y_contrast_light` | Light | רקע בהיר |
| `a11y_contrast_dark` | Dark | רקע כהה |
| `a11y_text` | Text | טקסט |
| `a11y_spacing` | Wider spacing | ריווח מוגדל |
| `a11y_font` | Readable font | גופן קריא |
| `a11y_motion` | Motion | אנימציות |
| `a11y_still` | Stop motion | עצירת אנימציות |
| `a11y_find` | Finding things | התמצאות |
| `a11y_links` | Highlight links and buttons | הדגשת קישורים וכפתורים |
| `a11y_cursor` | Large cursor | סמן גדול |
| `a11y_reset` | Reset all | איפוס הכול |
| `a11y_kept` | Saved in this browser only. Keyboard shortcut: Alt+A. | נשמר בדפדפן הזה בלבד. קיצור מקלדת: Alt+A. |
| `a11y_device` | Set by this device's settings | לפי הגדרות המכשיר |
| `a11y_on` / `a11y_off` | {name}: on / {name}: off | הופעל: {name} / בוטל: {name} |
| `a11y_size_now` | Text size {n}% | גודל הטקסט {n}% |
| `a11y_was_reset` | All options were reset | כל ההתאמות אופסו |
| `view_buttons` | Zoom and turn | התקרבות וסיבוב |
| `view_closer` / `view_further` | Zoom in / Zoom out | התקרבות / התרחקות |
| `view_plan_left` / `_right` / `_up` / `_down` | Move the view left / right / up / down | הזזת התצוגה שמאלה / ימינה / למעלה / למטה |
| `view_turn_left` / `view_turn_right` | Turn left / Turn right | סיבוב שמאלה / סיבוב ימינה |
| `view_look_up` / `view_look_down` | Look up / Look down | מבט למעלה / מבט למטה |
| `office_keys` (changed) | Arrows: walk and turn. Shift and arrows: look around, or move the view when seen from above. Plus and minus: zoom, from above. Enter: the card of the employee in front of you. The "CEO room" button: the list of all employees. In the CEO room, Page Down and Page Up: turn the pages of the screen. | חצים: הליכה וסיבוב. Shift וחצים: מבט סביב, ובמבט מלמעלה הזזת התצוגה. פלוס ומינוס: זום במבט מלמעלה. Enter: כרטיס העובד שמולך. הכפתור "חדר המנכ״ל": רשימת כל העובדים. בחדר המנכ״ל, Page Down ו־Page Up: דפדוף במסך. |

The heading over "Stop motion" is `a11y_motion`, not the word of the movement button (`move_setting`), so the two are not taken for one thing.

### 20.11 Tests

First everything with the menu untouched. Then:

**A. Every option alone.** Each row on every screen marked, in English and Hebrew, at 320 x 568, 390 x 844, 844 x 340 and 1280 x 800, in both engines.

| Option | List | Sign-in and messages | Office, from above | Office, eye level | CEO wall | Card and sheets | What must be seen |
|---|---|---|---|---|---|---|---|
| Text size 115, 150, 200 | yes | yes | yes | yes | yes | yes | Text measured larger by the factor (wall: at most 1.5); 20.4; no overflow |
| Contrast Light, Dark | yes | yes | yes | yes | yes | yes | Every text 7:1, computed also from the canvas's colours; edges 3:1 |
| Wider spacing | yes | yes | yes | yes | yes | yes | The four measures; no text runs out of its place |
| Readable font | yes | yes | yes | yes | yes | yes | Family and smallest size; ids too |
| Stop motion | yes | n/a | yes | yes | yes | yes | A state change, a visit, a tap to walk and a view button: no frame in between |
| Highlight | yes | yes | yes | yes | yes | yes | Every link and button; every tag that can be pressed |
| Large cursor | 1280 only | 1280 only | 1280 only | 1280 only | 1280 only | 1280 only | The option is absent on a touch-only device |
| Reset | yes | yes | yes | yes | yes | yes | All values first again; language, way of moving, pause and filter untouched |

**B. Combinations.**

| Combination | Why |
|---|---|
| Every pair of options, on the list and in the office at 390 and 1280 | rule 20 |
| 200% + spacing + readable font, at 320 px, both languages, longest role names | the most text in the least room |
| All options at their strongest, every page, 320, 844 x 340 and 1280 | nothing cut, no control lost, 40% of the scene free |
| Contrast Light with the system dark, and Dark with the system light | the choice wins, on the canvas too |
| Forced colours with each option; and with the chosen state of every toggle | M7; the state still shows |
| System reduced motion with the option off, on, and after a reset | stays still |
| `prefers-contrast: more` with "Site colours" | the matching set |
| Browser zoom 200% and 400% with text size 200% | they multiply, nothing breaks |
| Contrast Dark + highlight, with a late and a blocked person | red and amber still stand out, with their words |
| Text size 200% with 60 people | late and blocked keep their tags; anybody can be opened |
| Joysticks + text size 200%, upright and sideways | sticks, view buttons and rows do not touch |
| Storage blocked | the menu works, nothing is thrown |

**C. The view buttons and the menu itself.** With a single finger's taps only, and again with the keyboard only: zoom in fully, reach all four corners of the plan, go back; at eye level turn a whole circle, look up and down, walk to the CEO room and open a card. The menu: opened by Tab, by Alt+A and by touch, from every page, with another sheet open; focus and Escape; each change said once; a choice still there on the next page, after a reload and in a second tab; no request, cookie or address change when choosing.

**New user journey** (section 15): *Making it readable.* Sign-in page, menu, 150% and Dark; sign in; the list and then the office are already so; stop motion; go to a person; reset.

### 20.12 How it was built

- **Where the code is.** `app/static/a11y-first.js` works out what holds and puts it on `<html>`; `a11y.js` is the button and the sheet; `a11y.css` is the sheet, the menu and what the choices do to ordinary HTML; the drawn part is in `office.js` (`setFont`, `scale`, `edge`, `restyle`). `a11y-first.js` is loaded with the menu switched off too: what the device itself asks for always holds.
- **Only what a choice touches is done again** (`restyle` in `office.js`): a contrast set, or the device's dark scheme, builds the whole scene; the text size, spacing, font and marked links write only its signs, names, bubbles and the CEO's wall; stopping motion ends what moves; the large cursor changes nothing there.
- **Wider spacing.** The space after a paragraph is put after running texts ("doing", messages), not after the one-line facts of a card, which are not paragraphs.
- **The CEO wall of today's look** has 7 by 6 tiles. With larger text, at any step, it has 5 by 4, 1.45 times larger, and a phone is pointed at the first one instead of the first two; the last tile says "and n more". The rules of 20.4 for the new look's wall come with that wall.
- **A sign far from its place** is left out when the text is larger than 100% and there is no room for it within 60 px (times the factor): it would name the wrong room.
- **The smallest screens.** When the buttons on the scene take more than 60% of the height even at their usual size, their letters and words are not spaced. The sheets always are.
- **Low windows.** The view buttons stand in one line where two do not fit, and in a window too low for that (under about 260 px) they wait, like the joysticks. The keys of 20.7 and a tap on a sign do the same there.
- **The free 40% of 20.4 is not reached in a window at 400% zoom** (320 px wide and about 200 high): with the text at 200% about 8% of the scene is free of buttons in English. There the list ("All employees", and the list page) is the equal of the scene and has everything that the scene has. The buttons get their usual size and spacing there; where even that is too high, they scroll, so each of them can be reached.
- **Late and stuck people keep their tag** wherever there is free room between the buttons, over another label if there is no other place. The exception: in a window so low, or with text so large, that no place is clear of the buttons, there is none, since half a tag under a button helps nobody; the list and the counts still say it. With a clear view 22.7 holds: whoever is wholly under an open sheet or outside the picture has none.
- **The notice** stands on the line of the menu's button, as wide as its words. With larger text its words take a second line; only in a low window are they shortened.
- **An option that the device has set** points to the line that says so (`aria-describedby`). The sentence about the keyboard is not shown on a device with touch only.
- **Open, for a trial with a real screen reader:** whether the scene should have `role="application"`, so that the arrow keys reach it in a screen reader's reading mode. Until then `office_keys` says where the list of everybody is.
- **More than nine departments** (today's look): those without a block, and so without a sign, are named in the list (`office_no_sign`).
- **Unlike the plan,** the buttons at the bottom also come before the scene in the order of Tab, since both rows are one flow (WCAG 1.4.10).

## 21. Sheets on a phone (T-050)

**State: built in two steps.** Step 1 is built: the signs, the foot, the button and the slide of the picture. Step 2, the drag on the head of 21.5, is built. Both are tested in Chromium and WebKit; a real finger only in Chromium, and **no real phone has shown the drag yet** (21.11). It holds for both looks. Where it differs from sections 5, 15 and 20.2 on a sheet's height, head or foot, this section holds. What was built differently is in 21.12. The numbers were worked out from the code and from one photograph of a phone.

It covers the four sheets: the employee card `#card`, the list `#panel`, the movement settings `#settings`, the accessibility menu `#a11y` (also on the list page and the message pages).

### 21.1 What is wrong today

- Nothing says whether a sheet has more below. In the photograph the card ends about 16 px under its last line, so that card was probably shown **whole**: there was nothing to scroll, and nothing said so either. Both cases need an answer.
- The sheet cannot be made taller or smaller.
- The person stands in the lower half of the view, so the card covers everything below the face, while the upper half of the screen is empty.

### 21.2 The parts of a sheet

The sheet itself stays the one thing that scrolls; no wrapper is added. Its head and its foot stick to its edges.

```
+------------------------------------------+
|                  ----                    |  mark, 36 x 4, --line, centred
| Documentation writer         [ ⌃ ] [ ✕ ] |  head: sticks to the top
|---------------------- ↑ -----------------|  only when there is more above
| ...content...                            |
|------------------------------------------|
|              More below ↓                |  foot: sticks to the bottom
+------------------------------------------+
```

- **Head** (`.sheet__head`, `position: sticky; inset-block-start: 0`, background `--surface`): the title, the badges, the new button `[data-tall]` and the X that closes it. The mark above it is only a picture (`::before`), not a control of its own.
- **Foot** (`.sheet__rest`, which the list has already; now in all four): 32 px high at least, in the other three; in the list it keeps its size and its count (`panel_below`), because it also keeps rows away from the CEO button. It replaces the sheet's bottom padding, so the last line always ends above it. `aria-hidden`; it is not a button.
- The ring round the title when a sheet opens is shown only when it was opened by keyboard. The focus still goes to the title.

### 21.3 More below, more above

- One attribute on the sheet, `data-more`, with `below`, `above`, both or nothing. The script sets it when the sheet opens, scrolls or changes size (`scroll`, and the `ResizeObserver` that is there). More than 2 px counts.
- **Below:** the foot shows `sheet_more` ("More below ↓") and a 1 px line over it. At the end both go; the foot's height stays, so nothing jumps.
- **Above:** a line under the head, with "↑" in its middle, laid over the content so that it takes no room.
- **Nothing to scroll:** no words and no lines. The empty foot under the last line shows that this is the end.
- No fade or shadow: they vanish in forced colours. Words and lines use `--muted`, `--line` and `--surface`, so both contrast sets give at least 7:1 for the words, and in forced colours the system's own colours apply. With a contrast set the lines are 2 px.
- With the keyboard: the focus is inside the sheet, so the arrow keys, Page Down and Space scroll it as now. A focused item is never under the head or the foot (`scroll-padding` for both).

### 21.4 The last line and Safari's bar

- Heights stay in `dvh`, which follows the bar as it grows and shrinks. No height in `vh`.
- The foot is `max(32px, env(safe-area-inset-bottom))` high. `viewport-fit=cover` is **not** added: without it the browser keeps the page out of the unsafe edges by itself, and adding it would push every other button on the page under the notch sideways.
- `overscroll-behavior: contain` on the sheet, and on the list page the page behind does not scroll while a sheet is open (`html:has(dialog[open]) { overflow: hidden }`).

### 21.5 Two heights

Only for a sheet that comes from the bottom (narrower than 900 px and at least 460 px high).

| | Height |
|---|---|
| Half (how every sheet opens) | as high as its content, at most 58dvh; the accessibility menu 70dvh, as today |
| Tall | as high as its content, at most `100dvh - 56px`, so a strip of the scene stays and a tap there closes it |

- **Text at 150% or more:** the sheet opens tall, **except the card**, which opens at half at every text size (decided after the first look, 2026-12-30): opened tall it left a strip of 56 px, and the person the card is about was out of sight. The tall height is one press away. The strip above a tall sheet is 68 px with large text, so that the larger buttons at the top stay whole. When the head takes more than 40% of the sheet's height its title scrolls with the content; its buttons keep sticking, so that the X is always in reach (usability review, L4).
- The height is not remembered: each opening starts at half. New data does not change which of the two it is, and does not move the scroll.

**By button:** `[data-tall]`, 44 x 44, before the X, an arrow up or down, named `sheet_taller` or `sheet_smaller`. Its name says what it will do; it has no pressed state. It is an ordinary button, so Tab, Enter and Space work. When the whole content is already in view it is `aria-disabled` and dimmed, and keeps its place. Escape and "Close" close from either height.

**By finger** on the head, anywhere but its two buttons:

| Drag | What happens |
|---|---|
| Up from half, with more to show | the sheet grows with the finger; let go past a third of the way, or with a flick, and it goes tall, otherwise back |
| Up, with nothing more to show | it follows the finger for at most 24 px and comes back: the answer to "is there more?" is no |
| Down from tall | the same rule, to half |
| Down from half, or from tall when there is no lower height to go to | the sheet goes down with the finger; past 30% of its height, or with a flick, it closes, otherwise back |

One drag moves one step: a long pull down from tall ends at half and does not close.

- **Told from scrolling by where it starts, never by guessing.** The head has `touch-action: pinch-zoom` and moves the sheet; its words can be selected as in the rest of a sheet (a held finger, a double click), only not while it moves. The content only scrolls, also when it is at its top and pulled down. Two fingers zoom the page on either, for whoever needs it larger.
- **A title that scrolls with the content** (the 40% rule) is content: it does not move the sheet, and the mark is not shown. The buttons do the same there.
- A drag starts after 8 px. Less is a press and does nothing on the head. When a second finger comes, or the system takes the touch away, the sheet returns to the height it had.
- A flick is faster than 0.5 px per ms over the last 100 ms before letting go. A flick the other way takes the drag back.
- The quiet time after opening (section 15) holds for the drag as well: a finger that was down before it ended moves nothing. A drag that ends outside the sheet is not a tap outside.
- The mouse drags the head the same way. In the script the height is set through the style object, which the content policy allows; there is no inline style in the HTML.
- **Motion:** 0.2 s to settle. With motion stopped, by the menu or by the system, the sheet still follows the finger, and settles at once.

### 21.6 The person above the card

**The picture is slid, the camera is not turned.** When a card opens from the bottom, the finished picture moves up behind it (the camera's view offset, `setViewOffset`). The visitor's place, direction and lens do not change, so nothing tilts, turns or grows: it looks like a map being pushed up. Taps, labels and bubbles are worked out through the same camera and need no change.

- **How far:** the free band is from 8 px under the top of the screen to 8 px over the card. The picture goes up until the person's feet are at the bottom of the band; if the label over the head would then leave the band, only until the label is at its top. So the face and the label are always seen, then as much of the body as there is room for. It never goes down, and not at all when the person is already whole in the band.
- **Room:** while a card from the bottom is open the page's own rows of buttons and the sticks are hidden (they do nothing then). Without that a small phone has no band to speak of:

| Screen (visible part) | Highest half card | Free band | A standing person at 2.5 m |
|---|---|---|---|
| 430 x 834 | 484 px | 334 px (566 with the short card of the photograph) | 370 px |
| 390 x 664 | 385 px | 263 px | 294 px |
| 320 x 568 | 329 px | 223 px | 252 px |

- **When:** together with the card, 0.25 s. When a row of the list or the wall takes the visitor to a person, the slide is part of that glide, not a second movement; where there is no glide but a fade (section 6), the picture is in its place at once. With motion stopped it is a cut.
- **Making the card taller or smaller does not move the picture**, and neither does new data or a person who walks away while the card is open. It is worked out again only when the phone is turned or the text size changes.
- **Closing** slides back to exactly where it was, in the same time.
- **From above** it is the same: the plan slides up until the person and the label are in the band. A person who is there already moves nothing.
- **Both looks and both ways of moving:** the same, since only the finished picture moves. In the new look the lens still opens on the way down; the slide is added after it. Nobody moves while a card is open, so no stick or walk can meet it.
- **Sideways,** where the card is a column, the picture slides to the side instead, away from the column, and only as far as brings the person and the label out from under it. The rows of buttons stay.
- The list keeps its own framing of the wall, and the settings and the accessibility menu move nothing: the visitor is choosing something, not looking at somebody.

### 21.7 Sizes, text and direction

- **Sideways** (lower than 460 px): the column, full height, as today. No mark, no taller button, no drag. It has the sticking head, the foot and the signs of 21.3. The head sticks only if it takes at most 40% of the height.
- **Desktop** (900 px and wider): place, width and height as they are. The signs appear there too when the content is longer than the column. No mark, no button, no drag, no slide.
- **320 px:** the title may take several lines and flows round the two buttons, which stay in the corner. When its longest word does not fit beside them, the whole title begins on the line below; a word is broken only when a whole line is too short for it.
- **200% text:** nothing has a fixed height except the mark; the foot grows with its words.
- **Right to left:** the title at the right, the two buttons at the left; the arrows point up and down and are not mirrored. Only logical properties.

### 21.8 Texts

| id | English | Hebrew |
|---|---|---|
| `sheet_more` | More below ↓ | עוד בהמשך ↓ |
| `sheet_taller` | Make this panel taller | הגדלת החלונית |
| `sheet_smaller` | Make this panel shorter | הקטנת החלונית |

`panel_below` stays as it is in the list.

### 21.9 What is built with what

| | |
|---|---|
| CSS only | sticking head and foot, heights, the mark, safe edge, contrast, forced colours, both directions, hiding the rows behind a card |
| A few lines of script | `data-more`; the button; opening tall at 150%; the 40% rule |
| Script | the drag on the head; the slide of the picture |

One flag, `FEATURE_TALL_SHEETS`, on by default: off removes the button, the mark, the drag and the slide. 21.2 to 21.4 are repairs and have no flag.

If it has to come in two steps: first 21.2 to 21.4 with the button and the slide, then the drag. The first step alone answers all three things the photograph shows.

### 21.10 User journeys

1. **Reading a long card.** Tap a person with many tasks and lessons: the face and the label are above the card, and "More below ↓" is at its foot. Scroll to the end: the words go, and the last line is whole above the browser's bar. Scroll back: "↑" goes.
2. **Making it taller and closing it by hand.** Drag the head up: tall. Drag down: half. Drag down again: closed, and the view is as it was before.
3. **The same without dragging.** The button, the button again, the X; and once more with the keyboard only.
4. **A short card.** No sign; pulled up it comes back; the button is dimmed.
5. **From the list to a person.** CEO room, list, "more below", a row: one movement, and the person stands above the card.
6. **Large text.** 200% at 320 px: the accessibility menu opens tall, and every option and "Reset all" can be reached.

### 21.11 Tests

In both engines (one of them WebKit), by touch, in both languages, in both looks:

| What | Where |
|---|---|
| `data-more` at the top, in the middle and at the end, and with nothing to scroll; again after new data makes a card longer | all four sheets, 390 x 664 and 320 x 568 |
| The last line's box ends above the foot; the focused item is under neither head nor foot | all four, also at 200% |
| Each row of the drag table, slow and as a flick; a touch taken away; a second finger; a drag begun in the quiet time | card and list |
| A drag on the content only scrolls, and never closes, also from its top | card and list |
| The button and the keyboard do all that the drag does | all four |
| The label's and the head's boxes are inside the free band; the visitor's place, direction and lens are the same number before, during and after | card, from above and at eye level, from a tap, from the list, with sticks and with taps, late and blocked people, somebody close by |
| Taller, smaller, new data and a person walking away move the picture by 0 px | card |
| Turning the phone with a card open, both ways | card and list |
| Motion stopped: no frame in between, for the sheet and the picture | card |
| Both contrast sets and forced colours: words, lines and the button's arrow are seen | all four |
| 1280 x 800: the column's box is the same as before the change | all four |
| Flag off: as today, with the signs | card |

**Only on a real iPhone.** The test engines have no browser bar and no real finger. Until somebody has done these, the report says "not checked":
- the last line and the foot with Safari's bar full, shrunk and at the top of the screen, and with the page opened from the home screen;
- whether the height follows the bar without a jump;
- a drag up from the head near the bottom edge, against the system's own gesture for leaving the app, and a drag down against pull-to-refresh;
- how the flick and the 8 px feel, and whether the slide is pleasant;
- VoiceOver: scrolling the card with three fingers, and the name of the button after it changes.

### 21.12 How it was built

- **With a clear view (section 22)** the sheet `#settings` is the menu, `#menu`, and under any open sheet the quick button, the joysticks and the view buttons are hidden, sideways too; the accessibility button and the menu's stay in sight.
- **Where the code is.** `app/static/sheets.js` and `sheets.css` hold everything a sheet shows about itself, on every page. The script watches the sheets (the `open` attribute, `scroll`, a `ResizeObserver`) and is called by nobody. The slide is in `office.js` (`wayClear`, `slideTo`, `pushPicture`). The head's two buttons and the foot are `sheet_buttons.html` and `sheet_rest.html`, the same in all four sheets.
- **The files stay as they are.** Tried in Chromium on a slow line (300 ms, 1.6 Mbit/s, five loadings each): the styles joined into fewer files, `sheets.css` out of the head, and the scripts at low priority. The first picture came after 0.97 to 1.14 s against 0.99 s, so nothing was won: with fewer styles the large scripts take their place on the line.
- **Closing is an X** (the operator's wish after using it on his iPhone, 2026-12-30), in every sheet of every page, in place of a button with the word. It is always in the same corner, at the end of the head's first line, 44 x 44 px, and 56 from 150% text on. The word is its name for a screen reader and its tooltip. The title has the rest of the line and flows round the buttons, so they never go to a second line. When a title is so long that it scrolls away, the buttons stay in the corner. The menu that stands beside a wide picture has it too (it had an arrow at first). Escape and a tap outside close as before.
- **In a low window and on a small phone** the list's filter is a line of words without circles; where they do not fit, with large text, they take a second or third line, and none is ever cut (A9, A2). In a low window head and rows are lower, so that two people are seen whole.
- **The "↑"** under the head stands in the sheet's own margin, on no word.
- **The words of the foot keep their place** when they are not shown, so that the foot is as high with them as without, also with large text.
- **The list** says "More below" instead of a count when no whole row is hidden but its note or its buttons are. In a column its foot is 32 px like the others, and has the count there too.
- **A head whose title scrolls away** has no arrow under it.
- **The page behind** is held on phones only (narrower than 900 px, or lower than 460 px). On a desktop holding it would take the scroll bar away, and the page would jump sideways.
- **The button waits** (`aria-disabled`) whenever all of the content fits in the lower height, also when the sheet is tall.
- **The label keeps clear of the buttons at the top** where it is wide enough to meet them; the picture then goes up a little less.
- **Making the text larger while the menu is open** does not change its height; the next opening does.
- **The label's height** is counted as that of a full bubble within 9 m, where the scene may choose the smaller name tag. The picture then stops a little earlier than it could; the face and the label are seen either way. Nearer than 1.2 m there is no label, and the head takes its place.
- **While a card from the bottom is open** its person gets a label first, and labels may use the place of the hidden buttons.
- **The browser's bar** coming or going does not move the picture; turning the phone and another text size do.

## 22. A clear view of the office (T-052)

**State: built.** It is tested in Chromium and WebKit; what only a real iPhone shows is in 22.9. It holds for both looks, behind `FEATURE_CLEAR_VIEW`, on by default; off gives the rows of buttons. Where it differs from an earlier section, this one holds. What was built differently is in 22.12.

### 22.1 The decision

**While somebody walks through the office, the picture holds only what moves them, one Menu button, the accessibility button, one quick button, and an alert when there is one. Everything else is in the menu, one press further.** It is the same at every size and in both looks, so there is one thing to learn.

In the photograph of a phone held sideways the controls cover about 26% of the picture (buttons 14%, joysticks 12%), and a joystick lies on a person and on tags. After: about 11%, all of it at the edges.

What well-known kinds of 3D games on phones do, in general terms and from general knowledge, not from a check of any one game:

| Kind | On the picture | The rest | Taken from it |
|---|---|---|---|
| Walking through a large world | a stick for each thumb in the lower corners, see-through; a small map or menu button in an upper corner | a full menu that stops play; size, strength and hand of the sticks are set there | see-through sticks, corners, settings of their own |
| Building and sandbox | the same, and almost nothing at the top | one pause button; the controls can be hidden for a clean picture | one button for everything; "hide everything" |
| Managing a place from above | no sticks: drag and pinch; a few counters | a drawer that slides from the side | the drawer, open beside the picture on a wide screen |

Not taken: buttons that appear only where a thumb happens to land. They can be found only by a gesture.

### 22.2 What is on the picture

| | Where | Why |
|---|---|---|
| **Accessibility**, 44 x 44 | top, start of the line, first | see below |
| **Menu**, 44 x 44, with the number of notices | beside it | the one door to everything else |
| **Quick button**, 44 x 44: "View from above", and from above "Enter the office" | top, end of the line | the most used action, always one press |
| **Joysticks**, or the view buttons of 20.7 when tapping is chosen | lower corners | moving |
| **Alert**, only for: no connection, no permission, page fault, old data | beside Menu | cannot wait. Demo mode, unreadable files and faulty fields are not alerts: they are counted on Menu and stand first inside it |

**In the demo one word more,** "Demo", small and not a button: the people are made up, and whoever opens the public demo should not have to open the menu to learn it. In a window that is wider than high it stands in the middle of the top row, otherwise at the bottom: between the joysticks, or without them in the corner across from the buttons. Names keep clear of it. It goes with "Hide everything" and under an open sheet; the full sentence stays among the notices.

**The accessibility button stays on the picture.** Somebody who cannot read small signs, or see a thin joystick, needs it before anything else, and would have to use the menu in order to repair the menu. It costs under 1% of the picture, is known by its sign, and stays the first stop of the Tab key (rule 20: reached early). It is also the last item in the menu, because the button behind an open sheet cannot be pressed.

**The list page** is always two presses away in the menu, and one key: the second Tab stop is a link to it that is seen when it has the focus, before the scene.

Tab order: accessibility, list link, Menu, alert, quick button, scene, view buttons.

### 22.3 The menu

One sheet, `#menu`, built like the others and with the heights and signs of section 21: from the bottom on an upright phone, a column at the end of the line sideways (320 px) and on a wide screen (380 px). It replaces the sheet "Movement" (`#settings`). The X, Escape and a tap outside close it, as does the Menu button.

| Group | Items | After a press |
|---|---|---|
| Notices, only when there are any | one line, "2 notices", which opens them in full words. What cannot wait is read above it at once | stays |
| **Navigation** | View from above / Enter the office · CEO room / Back to the office (the primary one) · All employees · List view | the menu closes and it happens |
| **Movement** | Joysticks / Tap to walk · Main hand: right / left · Joystick size: small, medium, large · Joystick visibility: outline, half, full · Move the joysticks · Invert the drag direction | stays, and shows at once |
| **Names** | Automatic · All · Few · Late and stuck only | stays |
| **Clear view** | Hide everything | the menu closes |
| **Language** | the languages, each by its own name | the page loads |
| last | Reset the display · Accessibility | stays · opens its sheet instead |

- So the quick button is one press, and everything else two. **The first row of "Navigation" is seen without scrolling,** also sideways with notices and an alert.
- Sound comes later as a group between Names and Clear view (the spec of the sound; its button in the top row goes there). Until it exists there is no empty place for it.
- **On a window of 1200 px or more, at least 600 high,** the menu may stand open beside the picture: not modal, 300 px, and the scene is drawn in what is left, so it covers nothing. It is open the first time; the X in its head closes it, the menu's button opens and closes it, and the choice is kept.
- "Main hand: left" puts walking on the right and looking on the left. Nothing else moves.
- With tapping chosen, the hand decides the corner of the view buttons, and joystick size and visibility are not shown.

**Hide everything.** Joysticks, names, signs, quick button and accessibility button go; the Menu button stays, half see-through with a strong edge (as an outline alone it was not found), with its name "Show everything". One press on it, or any key, brings all back. Tapping and dragging go on working. An alert always shows. It is not kept: a reload shows everything again.

**Kept in this browser,** one entry `office-display` (hand, size, strength, names, menu open, the joysticks' places), inside try/catch; unknown values are ignored. "Reset the display" returns these, the way of moving and the direction of dragging to their first values. It does not touch the accessibility choices, the language or the paused refresh, so it says "The display was reset", not "All options".

### 22.4 The joysticks

- **At rest** only a ring and its mark (four arrows, an eye), with nothing behind them, so the office is seen through. The lines are double, light beside dark, which gives at least 3:1 on any background: thin, but never faint.
- **Touched:** the pad fills and the knob shows, at once; back 0.3 s after letting go.
- "Half" and "full" fill the pad at rest too, to 50% and 100%.
- **To start with they stand at the bottom,** one in each corner, 8 px from the edges or as far as the phone's safe area asks, upright and sideways (the operator, on an iPhone, 2026-12-30; most games do the same).
- **The visitor can move them:** "Move the joysticks" in the menu, group Movement. The menu closes, the picture and both joysticks stay, and a bar at the top has "Higher", "Lower", "Put them back" and "Done". A joystick is dragged to its place. Without dragging: a tap on a free place brings a joystick there, in the left half of the picture that of the left side and in the right half the other; "Higher" and "Lower" move both by a tenth of their way; with the keyboard each joystick takes the arrow keys, 16 px a press, and a screen reader hears the value that changed: the height, or how far from the left. Escape is "Done". Outside this mode nothing moves them.
- **It never leaves the window or lies on another control:** it slides round the buttons and the other joystick, to the nearest free place, 6 px from them. If the window or the buttons change, the same rule finds its place again.
- **Kept** with the display choices (`place` in `office-display`), apart for an upright and a sideways window, as shares of the way it can go, so that a corner stays a corner in every window. "Put them back" forgets the place for the way the phone is held now, "Reset the display" both. The other hand changes the two places.
- **The rule of 22.6** counts a moved joystick's size as always, but does not ask whether it stands in the middle: the visitor put it there. Tags go round it. The plan from above and the view of the CEO's wall are framed as if it stood at the bottom.
- The word under a joystick is gone from the picture; the names are in the menu and are read aloud.
- Medium is 124 px, large 144, small 96. This is a wish: the rule of 22.6 may make them smaller, never under 88.

### 22.5 Stepping back while walking

After 0.4 s of walking by joystick or by tap, the quick button fades (0.2 s). Accessibility, Menu and an alert stay. It comes back at once when the visitor stops, presses a key or touches the top of the screen; a touch on its place while it is away only brings it back.

**Steady:** nothing steps back, and the joysticks are at least "half", when any of these holds: motion is stopped, a contrast set or forced colours, text of 130% or more, or the last input was the keyboard. A button that has the focus never goes. One that has stepped back stays in the accessibility tree, so a screen reader finds and presses it.

### 22.6 The rule

One function, `clearView()`, replaces `fitButtons()` and `fitSticks()`. It knows no special cases of screens; it goes down a list of steps and stops at the first at which the budget holds.

**The settings, all in one place:**

```
LOW            = 460        // px of height; lower is "low"
WIDE           = 900        // px of width
BUDGET         = { low: 0.12, narrow: 0.16, wide: 0.10 }     // share of the picture under controls
CENTRE         = { low: x 20..80%, y 22..100%;  other: x 0..100%, y 12..75% }   // no control here
STICK          = [124, 104, 96, 88]
STEP_BACK      = 0.4 s, 0.3 s
NAMES          = { low: 4, narrow: 6, wide: 12 }             // at eye level
NAMES_ABOVE    = { low: 8, narrow: 12, wide: all }
SIGNS          = { low: 2, narrow: 4, wide: all }            // at eye level
NAME_SHARE     = 0.10       // of the picture, names and signs together, at eye level
```

**The share** is the area of the boxes of everything pressable on the picture, overlaps counted once, divided by the area of the picture. A joystick counts whole, although one sees through it. A sheet that is open is not counted.

| Step | What changes |
|---|---|
| 0 | Accessibility, Menu, alert and quick button with their words. Only from 600 px of width and 460 of height |
| 1 | Signs without words. The quick button keeps its word on an upright phone, and in a low window until it was pressed once there (`quick` in `office-display`), if that makes a joystick at most one size smaller: its sign alone was taken for "sign in". Where that costs more, as at 667 x 300 with joysticks, its word is never shown |
| 2, 3, 4 | Joysticks 104, 96, 88 px. (Tapping: the view buttons in one line) |
| 5 | The quick button goes into the menu |
| 6 | Joysticks and view buttons wait; tapping, dragging and keys still work |

Importance, from last to go to first: accessibility and Menu (never go), moving, quick button, words.

- **An alert never makes a joystick smaller.** The step is chosen without it. If the budget then still holds, the alert has its own box; if not, Menu carries it: "!" instead of the number, in `--warn`, and its name begins with the alert.
- **When:** at the start, when the window or its direction changes, the text size, the way of moving, the display settings, the language. Not when the rule's own changes move something, so it cannot run in circles. It writes the step on `.huds` as `data-level`, and CSS does the rest.
- **Large text:** a sign grows to 56 px from 150% on; words appear only at step 0. The full words are always in the menu, at the full text size.
- **The question "How to move?"** is no longer asked: the group Movement in the menu is the answer. Tapping is the first value, and a hint says so once (22.12).

What it comes to, with the medium joystick (calculated):

| Window | Budget | Joysticks | with an alert | Tapping | Joysticks, text 200% |
|---|---|---|---|---|---|
| 852 x 295 | 12% | 104 px, 11% | own box, 12% | 7% | 96 px, 11% |
| 750 x 295 | 12% | 96 px, 11% | own box, 12% | 8% | 88 px, 11% |
| 667 x 331 | 12% | 96 px, 11% | own box, 12% | 8% | 88 px, 11% |
| 844 x 390 | 12% | 124 px, 11% | own box, 12% | 6% | 104 px, 9% |
| 568 x 320 | 12% | 88 px, 12% | in Menu | 10% | 88 px, no quick button, 12% |
| 320 x 568 | 16% | 104 px, 15% | in Menu | 10% | 96 px, 15% |
| 390 x 664 | 16% | 124 px, 14% | own box, 15% | 7% | 124 px, 16% |
| 390 x 844 | 16% | 124 px, 11% | own box, 12% | 6% | 124 px, 12% |
| 768 x 1024 | 16% | words, 6% | own box, 7% | 3% | words, 8% |
| 1280 x 800, menu closed | 10% | words, 4% | own box, 5% | 3% | words, 6% |
| 1280 x 295 | 12% | 124 px, 10% | own box, 10% | 5% | 124 px, 11% |
| 320 x 200 (400% zoom) | 12% | wait, 6% | own box, 9% | wait, 6% | wait, 10% |

### 22.7 Names and signs

- **Never under a control.** They are placed against the real boxes of the controls and of an open sheet, no longer against a whole row at the top and one at the bottom. That gives them back the empty middle of the upper edge.
- **Order:** the person ahead (nearest to the middle of the view, or visited, or with the keyboard's focus); late, the latest first; stuck; the rest by distance. Then signs.
- **How many:** the numbers of 22.6 and the share, whichever comes first. The person ahead is never left out. Late or stuck people for whom there is no room keep a small mark on their colour, "!", 24 px, over the head: never colour alone.
- In a low window only the person ahead has a full bubble; the others have a name.
- **Signs of departments and rooms** (after the first look, 2026-12-30): a sign stands at its place or at most 32 px (times the text size) beside it, from above up or down, at eye level only up. **Where that is not free, it waits.** So signs do not pile up into a tower, do not lie beside the plan, and are not cut by a wall, which is lower than their place.
- **A bubble** is only used where its name is written at least as large as a name tag's; otherwise the person ahead has a tag.
- **Nobody's tag covers somebody late or stuck:** from above the whole figure, at eye level the face. From above a press within 14 px of such a person is theirs, unless somebody else is nearer to it.
- When the tag of somebody late or stuck stands further from them than its own height, a thin line leads to them.
- From above a press on a figure, seated or standing, is that person's, also at a sign's edge and up to 12 px beside them. A sign looks for a place on nobody first.
- From above a sign stands over its own room or department, or it waits. The rooms' signs hang at their doors at eye level only.
- **The person of an open card** keeps the bubble over the head, also in front of somebody late or stuck who is more than 3 m further away: a small tag beside the head read as another's. Beside the buttons it moves aside and stays over the head, and where that is not enough its words get smaller. Where the whole bubble has no room over a card on a short phone, it is the name alone with how late, so that the face stays in sight. Once the card is closed the same holds for that person, for as long as the visitor stands there; and nobody else's "!" or name tag stands on this face or between it and its bubble. It moves aside, with a line to its own head where that is far. **Whoever is late or stuck and can be seen always has a mark**, however many there are: at the nearest free place, however far, never on another's name or mark and never on the visited face. **Nobody has a name or a mark who cannot be seen:** outside the picture, or wholly under an open sheet. It is back when the sheet closes.
- The bubble of the person ahead is written at 13 px or larger; a longer sentence ends in "…", and the card has it whole.
- A name moves at most 24 px to find a free place; the person ahead and late or stuck people up to 96 px. Otherwise it is not shown. No name covers a face.
- **The setting "Names":** *Automatic* is the above. *Few* is half of the numbers. *All* drops the numbers and the share but not the overlaps. *Late and stuck only* also shows the person ahead. Who has no name can be tapped and is in "All employees".

### 22.8 What this replaces

| Where | What |
|---|---|
| Section 5, 13, 15 | the rows of buttons at the top and bottom, the movement button, the words under the joysticks, the question on the picture |
| 16.14 | "The view button's place is taken by All employees": the quick button stays, the list is in the menu. The CEO room is reached from the menu, by its sign or on foot. Sticks of 104 px sideways: now by the rule. The wall's clear area is the picture less the boxes of 22.2 |
| 18 | the language switch in the office's top row. The list page and the sign-in page keep theirs |
| 20.1, 20.6 | the accessibility button keeps its place and is also the last item of the menu, one named exception to "no two buttons for one thing" |
| 20.4 | the free 40% of the height; the movement button's short form |
| 20.7 | the view buttons' place follows the hand, and they wait at step 6; then they stand in the menu, in words |
| section 21 | `#settings` becomes `#menu`. "The rows of buttons are hidden while a card is open": now quick button, joysticks and view buttons are hidden while any sheet is open, sideways too. Everything else there stands |
| the spec of the sound | its button goes into the menu |

The CEO wall, the cards, the list and the accessibility menu's own content do not change. The page without WebGL is as it was.

Flag: `FEATURE_CLEAR_VIEW`, on by default; off gives today's rows. Hidden features (`FEATURE_LANG_SWITCH`, `FEATURE_VIEW_BUTTONS`, `FEATURE_A11Y_MENU`) take their item out of the menu.

### 22.9 The automatic check

The page's test handle gets `window.__office.view()`: the step, the budget, the share, and the boxes of controls, names, signs and people on the screen, with who is ahead, late and stuck. The test works out the share again from the page's own elements, so that the rule does not mark its own work.

**It fails when:**
1. the share is above the budget, or a control is in the centre;
2. any two of these overlap by more than 1 px: control and control, control and name or sign, name and name, name and the face of somebody in front (a "!" in a crowd may stand on the face of somebody else, never on the visited one, a name or another "!");
3. a control covers the head or chest of the person ahead or of the one just visited;
4. the person ahead has no name (setting "Automatic"), or a late or stuck person in view has neither name nor mark;
5. accessibility or Menu is missing, outside the window or under 44 x 44 (while everything is hidden: only the one button that brings it back is asked for); or an action of 22.3 needs more than two presses;
6. running the rule twice gives two answers.

**Over:**

| | |
|---|---|
| Windows | 852 x 295, 750 x 295, 667 x 331, 844 x 390, 568 x 320, 320 x 568, 390 x 664, 390 x 844, 430 x 834, 768 x 1024, 1280 x 295, 1280 x 800 (menu open and closed), 320 x 200 |
| Languages | English, Hebrew |
| Text | 100, 150, 200% |
| Looks | today's, new |
| Moving | joysticks (small, medium, large; both hands), tapping |
| States | from above, zoomed in, eye level at the entrance, in the full coffee corner, at a desk just visited, in the CEO room; walking and standing; with and without an alert; a sheet open; everything hidden; 10, 36 and 60 people; none and ten late |

All windows with all states in one engine, in English at 100%; the other choices in pairs (every pair at least once), so that it stays under a few minutes. The five windows named in the task, in both languages and at 100 and 200%, in both engines. Points 1, 2 and 5 also with a contrast set and with text spacing.

**Only on a real iPhone:** whether the see-through joysticks are found and seen in sunlight, whether 88 px is enough for a thumb, and Safari's bars changing the height while walking (the step must not flicker: a change is taken after the height has stood still for 0.3 s).

**New user journeys** (section 15): *Walking with a clear view* (sideways, joysticks: walk, the quick button goes and returns, stop, open a card). *Making it mine* (menu, left hand, small, few names, reload: still so; reset). *A clean picture* (hide everything, look round, one press: all is back). Journeys 6, 7, 9 and 10 now begin with Menu.

### 22.10 The smallest first step (not needed: the whole rule was built at once)

It clears the photograph, and only touches windows lower than 460 px:

1. the sheet "Movement" becomes the menu, with the groups View, Movement (as it is today) and Language, and the notices;
2. in such a window the rows are three signs: accessibility, Menu with the number, quick button;
3. joysticks see-through at rest, 104 px and 96 under 800 px of width, no words, down in the corners;
4. names keep clear of the joysticks' boxes, at most four;
5. the check of 22.9, points 1, 2 and 5, for the three low windows named first.

Second step: the same at every size, with `clearView()` and the whole check. Third: hand, size, strength, names, hide everything, stepping back, and the menu that stands open on a wide screen.

### 22.11 Texts

| id | English | Hebrew |
|---|---|---|
| `menu` | Menu | תפריט |
| `demo_sign` | Demo | הדגמה |
| `menu_n` / `menu_one` | Menu, {n} notices / Menu, 1 notice | תפריט, {n} הודעות / תפריט, הודעה אחת |
| `menu_alert` | {alert}. Menu | {alert}. תפריט |
| `menu_hide` (the X on a wide screen) | Close the menu | סגירת התפריט |
| `walk_hint` | Tap the floor to walk. Menu: joysticks. | כדי ללכת נוגעים ברצפה. הג'ויסטיקים בתפריט. |
| `menu_notices` | Notices | הודעות |
| `menu_view` | Navigation | ניווט |
| `hand` | Main hand | היד המובילה |
| `hand_right` / `hand_left` | Right / Left | ימין / שמאל |
| `stick_size` | Joystick size | גודל הג'ויסטיקים |
| `size_small` / `size_medium` / `size_large` | Small / Medium / Large | קטן / בינוני / גדול |
| `stick_strength` | Joystick visibility | בולטות הג'ויסטיקים |
| `strength_outline` / `strength_half` / `strength_full` | Outline / Half / Full | קו בלבד / חלקית / מלאה |
| `names` | Names | שמות |
| `names_auto` / `names_all` / `names_few` / `names_trouble` | Automatic / All / Few / Late and stuck only | אוטומטי / כולם / מעטים / באיחור ותקועים בלבד |
| `menu_look` | Clear view | תצוגה נקייה |
| `hide_all` | Hide everything | הסתרת הכול |
| `show_controls` | Show everything | הצגת הכול |
| `display_reset` | Reset the display | איפוס התצוגה |
| `display_was_reset` | The display was reset | התצוגה אופסה |
| `place_sticks` | Move the joysticks | הזזת הג'ויסטיקים |
| `place_says` | Drag a joystick, or tap where you want it. | גוררים ג'ויסטיק, או נוגעים במקום הרצוי. |
| `place_higher` / `place_lower` | Higher / Lower | למעלה / למטה |
| `place_bottom` / `place_done` | Put them back / Done | החזרה למקום / סיום |
| `place_walk` / `place_look` | Walk joystick. The arrow keys move it. / Look joystick. The arrow keys move it. | ג'ויסטיק הליכה. מקשי החצים מזיזים אותו. / ג'ויסטיק מבט. מקשי החצים מזיזים אותו. |
| `place_height` / `place_side` | Height: {n}% / From the left: {n}% | גובה: {n}% / מצד שמאל: {n}% |
| `stick_no_room` | The joysticks do not fit in this window. Tap the floor to walk, drag to look. | הג'ויסטיקים לא נכנסים בחלון הזה. כדי ללכת נוגעים ברצפה, כדי להביט גוררים. |

Used as they are: `move_setting`, `move_tap`, `move_stick`, `drag_invert`, `office_view_over`, `office_view_walk`, `office_ceo_go`, `office_ceo_back`, `office_everyone`, `nav_list`, `lang_label`, `a11y_title`, `card_close`, `stick_walk`, `stick_look`. No longer used: `move_ask`, `stick_walk_word`, `stick_look_word`.

### 22.12 How it was built

- **Where the code is.** `app/static/clear-view.js` has every number and the rule, and knows nothing of the page: `office.js` measures the controls at each step and hands their boxes over (`clearView`, `controlBoxes`), and `clear-view.css` does the rest from `data-level`. The names are placed by `placeNames` in `office.js`. With the flag off, `fitButtons`, `fitSticks` and the old placing of names run as before; they go when the flag goes.
- **From above with joysticks,** the view buttons stand in the place of the looking joystick. They do everything it does there, and zoom, which otherwise would need two fingers.
- **Two columns, not one line:** in a low window the view buttons stand in two columns from step 2 on, the four directions still as a cross: up, left and right, down. In one line they would reach into the middle of the picture.
- **At step 6** (a zoom of 400%) zooming, moving the plan and turning stand in the menu's group "Navigation", in words, as "Zoom and turn" (`#menu-turn`): dragging must not be the only way (WCAG 2.5.7). The menu stays open, so that several presses in a row are possible.
- **From above in a low window** the plan takes nearly all of the height, since there are no rows of buttons to keep clear of. It stands straight (16.8), beside the buttons and joysticks in the lower corners and not under them. Upright it stands between the row at the top and what is in the lower corners, so nobody is under a joystick.
- **Whom the visitor comes to is in front.** In a full coffee corner there may be no free line from 2 m away. Then the visitor stands a step closer, from 1 m, and only if that is not free either, where there is most room on the line.
- **The accessibility button and the menu's button are not asked where they lie.** They never go, and in a window of 320 x 200 they reach into the middle whatever is done.
- **At steps 1 to 6 the alert is a sign, "!",** like the other buttons, with its words as its name; a press on it opens the menu, where they stand in full. The number on the menu counts every notice, the alert too, since all of them stand inside.
- **The choice in the menu is two radio buttons** that look like buttons, so that the arrow keys go between them.
- **A new height alone** counts after it has stood still for 0.3 s; a new width counts at once.
- **The person ahead always has a name.** Where no place is free within 96 px it is the nearest free one further away, at the last over a face behind.
- **A sign gives way to whoever is late or stuck,** from above too: it lay on them, right under their name, and a tap on them went to the room.
- **A change of language** loads the page again. Whoever walks about at eye level stays where they are (`office-place` in the tab's `sessionStorage`, for that one loading). Whoever reads the CEO's screen is placed before it as on arrival, because in the other language it is written from the other end.
- **A mark "!"** is moved like a name, but as far as it takes, with a line. In a window so small that no place at all is free there is none; nor for whoever cannot be seen (22.7).
- **How a first-time visitor finds out how to walk.** Tapping is the way to start with. When somebody comes to eye level for the first time on a touch screen, one line stands under the menu's button: "Tap the floor to walk. Menu: joysticks." (`walk_hint`; in Hebrew "כדי ללכת נוגעים ברצפה. הג'ויסטיקים בתפריט."). It takes no press, so a tap on it goes to the floor; names keep clear of it. Under an open sheet it is not shown. It goes with the first walk or the first opening of the menu, does not come back, and is not on a timer. Whoever has chosen a way of moving before never sees it.
- **The menu beside the picture** has no button of its own on the picture: the menu's button opens and closes it, and the X in its head closes it, in the same corner as every other X. So `menu_show` is not used. It does not take the focus when the page opens. Its choice is kept with the others, and the reset leaves it as it is. Escape closes it from inside it or from its button. While everything is hidden it is closed.
- **Stepping back:** walking by the arrow keys does not count, since a keyboard asks for a steady picture anyway. After a touch at the top the quick button stays until the visitor has stopped once.
- **"Hide everything":** Enter or Space on the outlined button only brings everything back; other keys also do what they always do. A press on an alert brings everything back and opens the menu.
- **"Few"** halves the number of names, and of signs at eye level. Where all names may show, it is half of the people. "All" lifts the numbers and the share, but a name still moves no further than 22.7 says.
- **The pictures to look at first** are taken by `tests/browser/pictures.py`.
- **Without 3D** the menu stays, with the list, the language and the accessibility menu in it.
