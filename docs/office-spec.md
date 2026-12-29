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
- **Trouble order** (used by the wall and the panel): late (largest `late_min` first), `blocked`, unreadable, `working`, `meeting`, `idle`, `off`; ties by `role`, then `id`.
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
| Break corner | `x 22..30`, `z 0..6` | Door centre `(26, 6)`. Counter box `x 22.5..29.5`, `z 0.2..0.8`, height 0.9. 35 standing spots facing south: `x = 23 + i` (i 0..6), `z = 1.6 + 0.9k` (k 0..4); spot number = `7k + i`. |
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
- Hebrew: `ctx.direction = "rtl"` and `ctx.textAlign = "right"`, drawn from the right padding. A line whose first letter is Latin is drawn with `direction = "ltr"`, still right aligned. Task ids are not put in the bubble.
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
  <div class="sheet__head"><h2 id="panel-h" tabindex="-1">כל העובדים</h2><button class="btn" data-close>סגירה</button></div>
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
- Choosing a row sets the address to `/office#a-{id}`. On that address (also when the page is opened with it): the panel closes, the view jumps to stand 2.5 m in front of the agent's place facing it (0.6 s glide), and the agent's card opens. For an `off` or unreadable agent the view does not move.
- `off` agents are not listed until `#panel-more` is pressed (`office_more_off`).
- `.panel__note` shows `office_not_shown` only when the cap in section 9 left agents out of the scene.

## 7. The employee card

`<dialog id="card" aria-labelledby="card-h">`, same sheet as the panel, same close rules. Only one of the two dialogs is ever open; neither opens on top of the other.

Order, top to bottom:

1. Head: `<h2 id="card-h" tabindex="-1">` the role; the badges (late, blocked, unreadable); the close button `card_close`.
2. The `doing` sentence in full (`dir="auto"`), omitted when empty.
3. The meta line: "עובד · דרג עובד · בנייה · לפני 2 דקות" (state word, the rank in words: `rank_manager` or `rank_worker`, department, relative update time; `agent_quiet` when it applies).
4. `<h3>` `h_tasks` ("משימות") and a list: the agent's current task first, then its other late tasks, at most 3 lines. Each line: `<bdi dir="ltr">T-003</bdi>` title · "דדליין" clock time · the late badge when that task is overdue. Omitted when there is nothing to list.
5. `<dl class="facts">`, three facts. A fact whose value is `null` or absent is left out; if all three are, the `dl` is left out.

   | `dt` | `dd` |
   |---|---|
   | `label_tokens` "טוקנים" | the number grouped as `Intl.NumberFormat("he-IL")` does, inside `<bdi dir="ltr">`: `200,507` |
   | `label_actions` "פעולות" | the number, same format: `18` |
   | `label_returns` "החזרות" | 0: `returns_none` "לא הוחזר"; 1: `returns_one` "הוחזר פעם אחת"; else `returns_many` "הוחזר {n} פעמים" |

6. `<h3>` `h_lessons` ("לשיפור") and a `<ul>` of the lessons, each `dir="auto"`. Omitted when `lessons` is empty.
7. `card_fault` line, as on the list page, when the record has faulty fields.

An unreadable agent's card has only the head with its badge.

**Opening and closing.**
- Opens from: a tap or click on a figure or bubble; Enter or Space on the canvas; a row of the panel; the address `#a-{id}`. Each sets the address to `#a-{id}`.
- Closes with: the close button, Esc, a tap or click outside the sheet. Closing clears the `#…` from the address with `history.replaceState`.
- Focus: on open, to the dialog's heading. On close, back to what opened it: the canvas, or the `#ceo-go` button if it was opened from the panel.
- The card's content is updated in place on every refresh while it is open; it does not close when the agent's state changes.

## 8. States of the page

| State | What is shown |
|---|---|
| Loading the 3D | The link and the button are in the HTML from the server. In the canvas's box, one skeleton: the upper 45% `--bg`, the lower 55% `--surface` (a horizon, the shape of the scene to come) with the plain text `office_loading`. The canvas is `hidden` until its first frame is drawn, then the two are swapped once. |
| WebGL missing, the library fails to load, the context cannot be created, or a lost context is not restored within 3 s | The skeleton is replaced by one line, `office_no_3d`, followed by the link `nav_list` to `/`. The `#ceo-go` button is hidden. No automatic redirect. The same line and link are in a `<noscript>`. |
| The script throws, at start or inside a frame | The banner `banner_script`, and the details go to `console.error`. Never a frozen or blank canvas with no message. |
| Stale, demo, offline, no permission, too many requests, unreadable or faulty records | The same banners, strings and rules as `docs/design.md` section 8, in a `#banners` block at the top. The scene keeps the last data; nothing is dimmed. |
| Refresh paused or off | As on the list page. Figures stay where they are. |
| `FEATURE_OFFICE` off, or `FEATURE_AGENTS` off | `/office` answers 404 with `error_not_found`, and the list page has no link to it. |
| `FEATURE_TASKS` off | The office works without deadlines, late strips or task lines. |
| Zero agents | The rooms and aisles are drawn, no desks; the line `empty_agents` at the top. The panel shows the same line. |
| More agents than the cap | See section 9. |

Links between the two pages: the list page's header gets the link `nav_office` to `/office` when `features.office` is true; the office has `nav_list` to `/`. The list page is the accessible equivalent and says everything the office does.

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
| Pixel ratio | `min(devicePixelRatio, 2)`; if the average frame over 60 frames is slower than 33 ms, drop to 1.5, then to 1 |
| Antialiasing | on only when `devicePixelRatio < 2` |
| Rendering | only when something changes (the view moves, a figure walks or changes pose, data or colours change). A still scene draws no frames. Nothing is drawn while `document.hidden`. |
| Geometry | desks, monitors, chairs and dividers as instanced meshes (one draw call each); walls merged into one mesh; all figures share their geometries and one material |
| Textures | only canvas pictures made by the script: bubbles 512 x 192, floor labels 512 x 128, screen wall 2048 x 614; no mipmaps, linear filter; no image files |
| Library | one file, loaded only on `/office` |

**Hard cap.** At most 40 figures are in the scene. If there are more agents that are not `off`, the first 40 in trouble order are shown and the rest appear in the panel only, with the note `office_not_shown`. At most 9 zones: a department that gets no cell is not in the scene, and its agents count toward the same note. 28 agents in 9 departments fit without either rule applying.

## 10. New strings

| id | Hebrew |
|---|---|
| `office_title` | המשרד |
| `nav_office` | המשרד בתלת ממד |
| `nav_list` | תצוגת רשימה |
| `office_keys` | חצים: הליכה וסיבוב. Enter: כרטיס העובד שמולך. |
| `office_ceo_go` | חדר המנכ״ל |
| `office_ceo_back` | חזרה למשרד |
| `office_everyone` | כל העובדים |
| `office_more_off` | עוד {n} לא פעילים |
| `office_more_off_one` | עוד אחד לא פעיל |
| `office_not_shown` | {n} עובדים לא מוצגים במשרד |
| `office_not_shown_one` | עובד אחד לא מוצג במשרד |
| `office_room_meeting` | אולם ישיבות |
| `office_room_break` | פינת קפה |
| `office_dept_none` | ללא מחלקה |
| `office_loading` | טוען את המשרד… |
| `office_no_3d` | אי אפשר להציג כאן את המשרד בתלת ממד. |
| `state_meeting` | בישיבה |
| `card_close` | סגירה |
| `label_tokens` | טוקנים |
| `label_actions` | פעולות |
| `label_returns` | החזרות |
| `returns_none` | לא הוחזר |
| `returns_one` | הוחזר פעם אחת |
| `returns_many` | הוחזר {n} פעמים |
| `h_lessons` | לשיפור |
| `live_agent_state` | {role}: {state} |
| `field_tokens` | טוקנים |
| `field_actions` | פעולות |
| `field_returns` | החזרות |
| `field_lessons` | לשיפור |
| `field_rank` | דרג |
| `rank_manager` | דרג מנהל |
| `rank_worker` | דרג עובד |
| `move_setting` | תנועה |
| `move_tap` | נגיעה במקום |
| `move_stick` | ג'ויסטיקים |
| `move_ask` | איך לזוז? |
| `stick_walk` | ג'ויסטיק הליכה |
| `stick_look` | ג'ויסטיק מבט |
| `stick_walk_word` | הליכה |
| `stick_look_word` | מבט |
| `drag_invert` | להפוך את כיוון הגרירה |
| `tag_late` | באיחור |
| `notices_count` | {n} הודעות |
| `panel_below` | עוד {n} בהמשך הרשימה ↓ |
| `office_view_over` | מבט מלמעלה |
| `office_view_walk` | כניסה למשרד |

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
- **The movement setting is on the scene** (O8): a button at the top shows the current choice ("תנועה: נגיעה במקום") and opens a small sheet with the two options. It is no longer inside the "all employees" sheet.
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
- **The notices line:** one notice shows its short label whole ("מצב הדגמה"); when the row has no room for it, it takes a row of its own. The two notices that share the label "שים לב" show their own words.
- **The screen wall** is drawn only within 7 m of it at eye level; from further away its tiles are unreadable specks.

### User journeys

Each is walked end to end by touch at 390x844 by one test (`test_journey_*` in `tests/test_office_browser.py`).

1. **Arriving.** The page opens on the whole office from above, everyone in view with a name tag.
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
