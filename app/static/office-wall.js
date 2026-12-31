// The CEO room's screen in the new look (docs/office-spec.md, section 16.14): what needs me, who is working and on what,
// who is free. This file lays the picture out and draws it; what it says comes from office.js, its texts from the strings.
// Everything here is in metres on the screen, 6 by 2: `u` from the side where reading starts, `v` from the top.
const WIDE = 6, HIGH = 2, FIRST = 3.2, IN = 0.06, GAP = 0.05;
export const WALL_COLORS = ["w-ground", "w-card", "w-text", "w-muted", "w-line", "w-work", "w-work-edge", "w-late", "w-stuck", "w-mark-text",
  "skin-0", "skin-1", "skin-2", "skin-3", "skin-4", "hairc-0", "hairc-1", "hairc-2", "hairc-3", "hairc-4", "hairc-5"];
export const FILTERS = ["all", "late", "working", "resting"];
const NAMES = { all: "wall_all", late: "wall_needs", working: "wall_working", resting: "wall_resting" };
export const needs = (p) => p.late >= 0 || p.state === "blocked";
export const working = (p) => !p.invalid && (p.state === "working" || p.state === "meeting");
// "All" is an overview with a button to everybody, and everybody comes page by page (16.14). On a narrow window the visitor stands
// before the first part of the screen: a page is what is written there, and the second part goes on with whoever comes next.
const PAGE = { usual: { rows: 3, cols: 2, side: 6 }, large: { rows: 2, cols: 1, side: 5 } }, NEAR = 0.03, TURN = 0.3;
const pageOf = (scale) => (scale >= 1.3 ? PAGE.large : PAGE.usual);
// `beside`: how many columns of the second part are before the visitor as well, 0 to `sideColumns`.
export const sideColumns = (scale) => pageOf(scale).cols;
export const perPage = ({ scale, beside }) => { const page = pageOf(scale); return page.cols * page.rows + Math.min(beside, page.cols) * page.side; };
// Where a column of the second part is on the screen.
export const sideColumn = (scale, i) => { const { cols } = pageOf(scale), w = (WIDE - FIRST - 2 * IN - GAP * (cols - 1)) / cols, u = FIRST + IN + i * (w + GAP); return { u0: u, u1: u + w, v0: IN, v1: HIGH - IN }; };
export const chosen = { all: () => true, late: needs, working, resting: (p) => !working(p) };

// `say`: the words of office.js (t, fill, countText, lateText, stateWord, clock, number); `pen`: its ways to write on a canvas (setFont, measure, wrap, drawLine).
export function drawWall(ctx, { people, tasks, filter, from = -1, along = 0, now, rtl, colors, look, looksOf, moodOf, scale, highlight, say, pen }) {
  const S = ctx.canvas.width / WIDE, k = Math.min(1.5, scale), large = scale >= 1.3, hits = [], c = (name) => colors[name].css;
  const at = (u, w) => (rtl ? WIDE - u - w : u) * S;
  const block = (u, v, w, h, fill, edge, thick = 0.008, radius = 0.045) => {
    ctx.beginPath(); ctx.roundRect(at(u, w) + (edge ? thick * S / 2 : 0), v * S + (edge ? thick * S / 2 : 0), w * S - (edge ? thick * S : 0), h * S - (edge ? thick * S : 0), radius * S);
    if (fill) { ctx.fillStyle = c(fill); ctx.fill(); }
    if (edge) { ctx.lineWidth = thick * S; ctx.strokeStyle = edge.startsWith("#") ? edge : c(edge); ctx.stroke(); }
  };
  const press = (kind, u, v, w, h, more) => { hits.push({ kind, u, v, w, h, ...more }); if (highlight) { block(u, v, w, h, null, highlight, 0.02); } };
  // One line: smaller when it is too long, down to `least`, and then cut with "…". Returns how wide it came out.
  const line = (text, u, v, w, size, { weight = 400, tint = "w-text", least = 0.11 * k, whole } = {}) => {
    let px = size * S; pen.setFont(ctx, weight, px);
    const wide = pen.measure(ctx, text);
    if (wide > w * S) { px = Math.max(Math.min(least, size) * S, px * w * S / wide); pen.setFont(ctx, weight, px); }
    let shown = text;
    if (pen.measure(ctx, text) > w * S + 1) {
      shown = pen.wrap(ctx, text, w * S, 1)[0] || "";
      const letters = [...shown.replace(/…$/, "")];       // one word longer than the line stays whole in `wrap`: it is cut by letters
      while (letters.length && pen.measure(ctx, shown) > w * S + 1) { letters.pop(); shown = letters.join("").trimEnd() + "…"; }
    }
    ctx.fillStyle = c(tint); ctx.textBaseline = "middle";
    pen.drawLine(ctx, shown, rtl ? (WIDE - u) * S : u * S, v * S, whole || text);
    return pen.measure(ctx, shown) / S;
  };
  const lines = (text, u, v, w, size, most, step, how = {}) => {       // returns how many
    pen.setFont(ctx, how.weight || 400, size * S);
    const pieces = pen.wrap(ctx, text, w * S, Math.max(1, most));
    pieces.forEach((piece, i) => line(piece, u, v + i * step, w, size, { ...how, whole: text }));
    return pieces.length;
  };
  // the words of a text a tap can be about: the whole block is one target
  const taskOf = (p) => tasks.find((task) => task.id === p.task && !task.invalid && task.status !== "done") || null;
  const trouble = (p) => (p.late >= 0 ? p.lateTasks.slice().sort((a, b) => b.late_min - a.late_min)[0] : taskOf(p));
  const face = (p, u, v, size) => {
    const x = at(u, size) + size * S / 2, y = v * S, r = size * S;
    ctx.save(); ctx.beginPath(); ctx.roundRect(at(u, size), y, size * S, size * S, size * S * 0.2); ctx.clip();
    ctx.fillStyle = c("w-ground"); ctx.fillRect(at(u, size), y, size * S, size * S);
    ctx.fillStyle = c("dept-" + ((look[p.id] || {}).dept || 0)); ctx.beginPath(); ctx.ellipse(x, y + r * 1.05, r * 0.42, r * 0.34, 0, 0, Math.PI * 2); ctx.fill();
    // the same skin, hair, head and mood as in the room: they come from one place (office-look.js, looksOf and moodOf)
    const { skin, hair, head } = looksOf(p.spot), dot = (dx, dy, radius, tall = 1) => { ctx.beginPath(); ctx.ellipse(x + dx * r, y + dy * r, radius * r, radius * r * tall, 0, 0, Math.PI * 2); ctx.fill(); };
    if (head !== "bald") { ctx.fillStyle = c(hair); }
    if (head === "long") { ctx.beginPath(); ctx.roundRect(x - r * 0.29, y + r * 0.42, r * 0.58, r * 0.36, r * 0.08); ctx.fill(); }
    if (head === "bun") { dot(0, 0.14, 0.1); }
    if (head === "curly") { [-0.2, -0.07, 0.07, 0.2].forEach((dx) => dot(dx, 0.26 + dx * dx * 2, 0.13)); dot(-0.24, 0.42, 0.1); dot(0.24, 0.42, 0.1); }
    ctx.fillStyle = c(skin); dot(0, 0.47, 0.25, 1.06);
    if (head !== "bald") {       // the hair ends in a line over the forehead: level, or parted to one side
      ctx.save(); ctx.beginPath(); ctx.moveTo(x - r * 0.4, y + r * (head === "parted" ? 0.46 : 0.42)); ctx.quadraticCurveTo(x - r * (head === "parted" ? 0.02 : 0), y + r * (head === "parted" ? 0.38 : 0.3), x + r * (head === "parted" ? 0.12 : 0.4), y + r * (head === "parted" ? 0.24 : 0.42));
      ctx.lineTo(x + r * 0.4, y + r * (head === "parted" ? 0.42 : 0.42)); ctx.lineTo(x + r * 0.4, y); ctx.lineTo(x - r * 0.4, y); ctx.closePath(); ctx.clip();
      ctx.fillStyle = c(hair); dot(0, 0.46, 0.285, 1.06); ctx.restore();
    }
    ctx.fillStyle = "#1F2327"; [-1, 1].forEach((side) => dot(side * 0.09, 0.48, 0.028, 1.3));
    const bend = { smile: 0.05, calm: 0, worried: -0.05 }[moodOf(p)];
    ctx.strokeStyle = "#1F2327"; ctx.lineWidth = r * 0.025; ctx.lineCap = "round"; ctx.beginPath(); ctx.moveTo(x - r * 0.07, y + r * (0.59 - bend / 2)); ctx.quadraticCurveTo(x, y + r * (0.59 + bend), x + r * 0.07, y + r * (0.59 - bend / 2)); ctx.stroke();
    ctx.restore();
  };
  const doing = (p) => p.doing || say.stateWord(p);
  // Somebody at work: the face, the role, and what they are doing in a speech bubble.
  const worker = (p, u, v, w, h, most) => {
    const size = Math.min(0.12, h * 0.2) * k, high = size * 1.35, head = Math.min(0.34, h - high - 0.1);
    block(u, v, w, h, "w-work", "w-work-edge");
    line(p.name, u + 0.07, v + high * 0.72, w - 0.14, size, { weight: 700 });
    const top = v + high + 0.04, left = u + (head > 0.16 ? head + 0.17 : 0.07), wide = w - (left - u) - 0.07, tall = h - high - 0.1;
    if (head > 0.16) { face(p, u + 0.07, top + Math.max(0, (tall - head) / 2), head); }
    block(left, top, wide, tall, "w-text", null, 0, 0.04);
    if (head > 0.16) {
      const tip = at(left - 0.05, 0) + 0, base = at(left, 0), y = (top + tall / 2) * S;
      ctx.beginPath(); ctx.moveTo(base, y - 0.045 * S); ctx.lineTo(tip, y); ctx.lineTo(base, y + 0.045 * S); ctx.closePath(); ctx.fillStyle = c("w-text"); ctx.fill();
    }
    const text = h > 0.9 ? 0.15 : Math.max(0.095, Math.min(0.12, size)) * (k > 1 && size < 0.1 ? k : 1), step = text * 1.2, room = Math.max(1, Math.min(most, Math.floor((tall - 0.02) / step)));
    pen.setFont(ctx, 400, text * S);
    const pieces = pen.wrap(ctx, doing(p), (wide - 0.12) * S, room), from = top + tall / 2 - (pieces.length - 1) * step / 2;
    pieces.forEach((piece, i) => line(piece, left + 0.06, from + i * step, wide - 0.12, text, { tint: "w-ground", least: 0.09, whole: doing(p) }));
    press("person", u, v, w, h, { id: p.id });
  };
  const thin = (p, u, v, w, h) => {
    const size = Math.min(0.12 * k, h * 0.6);
    block(u, v, w, h, "w-work", "w-work-edge");
    const name = line(p.name, u + 0.07, v + h / 2, w * 0.45, size, { weight: 700 });
    line(doing(p), u + 0.07 + name + 0.09, v + h / 2, w - name - 0.23, size, { least: size });
    press("person", u, v, w, h, { id: p.id });
  };
  const more = (n, u, v, w, h, does) => { line(say.countText("office_wall_more", n), u + 0.07, v + h / 2, w - 0.14, Math.min(0.12 * k, h * 0.62), { weight: 700 }); press(does, u, v, w, h); };
  // When a task is expected to be finished, honestly (section 16.14): what the owner says; else the start and the estimate.
  const finish = (task) => say.finish(task) || say.t("wall_finish_unknown");
  const troubled = (p, u, v, w, h, count) => {       // a late or stuck person
    const late = p.late >= 0, task = trouble(p), big = h > 0.9, pad = 0.09, ink = { tint: "w-mark-text" };
    block(u, v, w, h, late ? "w-late" : "w-stuck");
    let y = v + (big ? 0.15 : 0.085) * k;
    line(p.name, u + pad, y, w - 2 * pad, (big ? 0.17 : 0.125) * k, { ...ink, weight: 700 }); y += (big ? 0.2 : 0.128) * k;
    const tight = Boolean(count) && y > v + h - 0.21 * k, half = (w - 2 * pad - 0.08) / 2;       // large text: "and n more" stands beside how late, not on it
    pen.setFont(ctx, 700, 0.11 * S);
    const how = !late ? say.t("state_blocked") : (tight && pen.measure(ctx, say.lateText(p.late)) > half * S ? say.t("tag_late") : say.lateText(p.late));       // (a number cut in half says nothing)
    line(how, u + pad, y, tight ? half : w - 2 * pad, (big ? 0.14 : 0.115) * k, { ...ink, weight: 700, ...(tight ? { least: 0.11 } : {}) }); const late_ = y; y += (big ? 0.18 : 0.124) * k;
    const last = v + h - (count ? 0.17 : 0.02) * (count ? k : 1);
    if (task) {
      const room = Math.floor((last - y - (big ? 0.27 : 0.1) * k) / (0.145 * k)) + 1;
      if (room > 0 && task.title) { y += lines(task.title, u + pad, y, w - 2 * pad, (big ? 0.12 : 0.115) * k, Math.min(big ? 2 : 1, room), 0.145 * k, ink) * (big ? 0.145 : 0.124) * k; }
      if (big && y < last - 0.04 * k) { line(say.t("label_deadline") + " " + say.clock(task.deadline), u + pad, y, w - 2 * pad, 0.12 * k, { ...ink, least: 0.09 }); y += 0.145 * k; }
      if (y < last - (count ? 0.06 : 0.03) * k) { line(finish(task), u + pad, y, w - 2 * pad, (big ? 0.12 : 0.115) * k, { ...ink, least: 0.09 }); }
    }
    press("person", u, v, w, count && !tight ? h - 0.27 * k : h, { id: p.id });       // (beside it, the other half is drawn later and wins there)
    if (count) { line(say.countText("office_wall_more", count), u + pad + (tight ? half + 0.08 : 0), tight ? late_ : v + h - 0.09 * k, tight ? half : w - 2 * pad, 0.12 * k, { ...ink, weight: 700, ...(tight ? { least: 0.08 } : {}) }); press("filter", tight ? u + pad + half : u, v + h - 0.27 * k, tight ? w - pad - half : w, 0.27 * k, { filter: "late" }); }
  };
  const calm = (u, v, w, h) => {
    block(u, v, w, h, "w-card");
    const used = lines(say.t("wall_calm"), u + 0.09, v + 0.17 * k, w - 0.18, 0.16 * k, 2, 0.19 * k, { weight: 700 });
    const open = tasks.filter((task) => !task.invalid && task.status !== "done" && !task.overdue && say.time(task.deadline) > now).sort((a, b) => say.time(a.deadline) - say.time(b.deadline))[0];
    let y = v + (0.24 + used * 0.19) * k;
    if (!open || y > v + h - 0.08 * k) { return; }       // (large text: what does not fit is not written under the screen's edge)
    line(say.fill(say.t("wall_next"), "time", say.clock(open.deadline)), u + 0.09, y, w - 0.18, 0.12 * k, { tint: "w-muted" }); y += 0.15 * k;
    if (y > v + h - 0.08 * k) { return; }
    y += lines(open.title || open.id, u + 0.09, y, w - 0.18, 0.12 * k, Math.max(1, Math.floor((v + h - y - 0.12 * k) / (0.15 * k))) > 1 ? 2 : 1, 0.15 * k) * 0.15 * k;
    if (open.owner_name && y < v + h - 0.05) { line(open.owner_name, u + 0.09, y, w - 0.18, 0.12 * k, { tint: "w-muted" }); }
  };
  const grid = (list, u, v, w, h, cols, rows, draw) => {
    const cw = (w - GAP * (cols - 1)) / cols, ch = (h - GAP * (rows - 1)) / rows;
    list.slice(0, cols * rows).forEach((one, i) => draw(one, u + (i % cols) * (cw + GAP), v + Math.floor(i / cols) * (ch + GAP), cw, ch));
  };

  ctx.fillStyle = c("w-ground"); ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  const first = FIRST - 2 * IN, second = { u: FIRST + IN, w: WIDE - FIRST - 2 * IN };
  // ---- the counts: always of everybody ----
  const of = (test) => people.filter(test).length, valid = (p) => !p.invalid;
  const paging = filter === "all" && from >= 0, brief = paging && large;       // (large text: the counts give their row to the people)
  const counts = [["late", of((p) => p.late >= 0), "w-late"], ["stuck", of((p) => p.state === "blocked"), "w-stuck"], ["working", of((p) => valid(p) && p.state === "working")], ["meeting", of((p) => valid(p) && p.state === "meeting")],
    ["free", of((p) => valid(p) && p.state === "idle")], ["off", of((p) => valid(p) && p.state === "off")], ["unreadable", of((p) => p.invalid)]].filter(([, n]) => n && !brief);
  let top = IN, size = 0.12 * k;
  const words = counts.map(([name, n]) => say.count("wall_n_" + name, n)), widths = () => { pen.setFont(ctx, 600, size * S); return words.map((text, i) => pen.measure(ctx, text) / S + (counts[i][2] ? 0.12 : 0.02)); };
  const space = 0.1, total = () => widths().reduce((a, b) => a + b, 0) + space * (words.length - 1);
  // Every count is there: smaller in one row, and when that is not enough in two (with large text at once), a little closer together.
  while (!large && total() > first && size > 0.085) { size *= 0.96; }
  const two = total() > first, step_ = two && !large ? 0.155 : 0.2 * k;
  const rows = () => widths().reduce(([n, u], w) => (u > 0 && u + w > first + 0.01 ? [n + 1, w + space] : [n, u + w + space]), [1, 0])[0];
  if (two && !large) { size = 0.11; }
  while (two && rows() > 2 && size > 0.06) { size *= 0.96; }
  let u = IN, row = 0;
  widths().forEach((w, i) => {
    if (u > IN && u + w > IN + first + 0.01) { row += 1; u = IN; }
    const v = top + row * step_, mark = counts[i][2];
    if (mark) { block(u, v + 0.01, w, step_ - 0.02 * k, mark); }
    line(words[i], u + (mark ? 0.06 : 0), v + step_ / 2, w, size, { weight: 600, tint: mark ? "w-mark-text" : "w-text", least: size });
    u += w + space;
  });
  if (!brief) { hits.push({ kind: "list", u: IN, v: top, w: first, h: step_ * (row + 1) }); top += step_ * (row + 1) + GAP; }
  // ---- the filter ----
  const high = large ? 0.34 : (paging && two ? 0.33 : 0.44), cols = large ? 2 : 4, fsize = 0.12 * k;
  pen.setFont(ctx, 700, fsize * S);
  const labels = FILTERS.map((one) => say.t(NAMES[one])), need = labels.map((text) => pen.measure(ctx, "✓ " + text) / S + 0.12), spare = first - GAP * 3 - need.reduce((a, b) => a + b, 0);
  let fu = IN;
  FILTERS.forEach((one, i) => {
    const w = cols === 2 ? (first - GAP) / 2 : (spare > 0 ? need[i] + spare / 4 : (first - GAP * 3) * need[i] / (first - GAP * 3 - spare)), x = cols === 2 ? IN + (i % 2) * (w + GAP) : fu, y = top + Math.floor(i / cols) * (high + GAP), on = one === filter;
    block(x, y, w, high, on ? "w-text" : null, on ? "w-text" : "w-line", 0.012);
    const text = (on ? "✓ " : "") + labels[i]; pen.setFont(ctx, on ? 700 : 400, fsize * S);
    const wide = Math.min(w - 0.08, pen.measure(ctx, text) / S);
    line(text, x + (w - wide) / 2, y + high / 2, w - 0.08, fsize, { weight: on ? 700 : 400, tint: on ? "w-ground" : "w-text", least: 0.09 });
    press("filter", x, y, w, high, { filter: one });
    fu += w + GAP;
  });
  top += (cols === 2 ? 2 * high + GAP : high) + GAP;
  const bottom = HIGH - IN, room = bottom - top, all = bottom - IN;
  const list = people.filter(chosen[filter] || chosen.all), busy = people.filter(working), low = people.filter(needs);

  if (filter === "late") {
    if (!low.length) { calm(IN, top, first, room); return hits; }
    const rows = large ? 1 : 2, side = large ? 2 : 3, one = low.length > 2 * rows + 2 * side ? 2 * rows + 2 * side - 1 : low.length;
    const cards = low.slice(0, one), draw = (p, x, y, w, h) => (p ? troubled(p, x, y, w, h, 0) : more(low.length - one, x, y, w, h, "list"));
    if (one < low.length) { cards.push(null); }
    grid(cards.slice(0, 2 * rows), IN, top, first, room, large ? 2 : 2, rows, draw); grid(cards.slice(2 * rows), second.u, IN, second.w, all, 2, side, draw);
    return hits;
  }
  if (filter === "working") {
    if (!busy.length) { line(say.t("wall_nobody"), IN + 0.04, top + 0.2, first - 0.1, 0.14 * k, { tint: "w-muted" }); return hits; }
    const rows = large ? 1 : 2, side = large ? 2 : (busy.length > 10 ? 4 : 3), most = 2 * rows + 2 * side, one = busy.length > most ? most - 1 : busy.length, cards = busy.slice(0, one);
    if (one < busy.length) { cards.push(null); }
    const draw = (p, x, y, w, h) => (p ? worker(p, x, y, w, h, 2) : more(busy.length - one, x, y, w, h, "list"));
    grid(cards.slice(0, 2 * rows), IN, top, first, room, 2, rows, draw); grid(cards.slice(2 * rows), second.u, IN, second.w, all, 2, side, draw);
    return hits;
  }
  // A button of the screen's own: its words, and an arrow the way one reads (or back).
  const button = (text, u, v, w, h, id, to, way = 1) => {
    let size = 0.12 * k; const tip = 0.05 * k, room = w - 0.2 - 2 * tip, x = at(u + (way > 0 ? w - 0.07 - tip : 0.07), tip) + tip * S / 2, y = (v + h / 2) * S, d = tip * S / 2 * way * (rtl ? -1 : 1);
    block(u, v, w, h, "w-card", "w-text", 0.012);
    pen.setFont(ctx, 700, size * S);
    let pieces = pen.wrap(ctx, text, room * S, 9);
    while (pieces.length > Math.max(1, Math.floor(h / (size * 1.3))) && size > 0.1) { size *= 0.95; pen.setFont(ctx, 700, size * S); pieces = pen.wrap(ctx, text, room * S, 9); }
    const wide = Math.min(room, Math.max(...pieces.map((piece) => pen.measure(ctx, piece))) / S), left = way > 0 ? u + 0.07 + (room - wide) / 2 : u + w - 0.07 - (room + wide) / 2;
    if (pieces.length > 1 && h >= pieces.length * size * 1.25) { pieces.forEach((piece, i) => line(piece.replace(/^· /, ""), left, v + h / 2 + (i - (pieces.length - 1) / 2) * size * 1.25, room, size, { weight: 700, least: 0.09, whole: text })); } else { line(text, left, v + h / 2, room, size, { weight: 700, least: 0.09 }); }
    ctx.beginPath(); ctx.moveTo(x - d, y - tip * S); ctx.lineTo(x + d, y); ctx.lineTo(x - d, y + tip * S); ctx.lineWidth = 0.022 * k * S; ctx.lineCap = ctx.lineJoin = "round"; ctx.strokeStyle = c("w-text"); ctx.stroke();
    press("page", u, v, w, h, { id, to });
  };
  // One person: the role, and at the end of the line how late, that they are stuck, or their state. These pages are there to show
  // everybody, so a role is never cut while there is a way: where it has no room beside the state it takes two lines, the first as
  // wide as the row, the second beside the state, in letters as large as they can be (down to 8 cm on the screen, which only the narrower second part needs, and there the window is wide).
  const row_ = (p, u, v, w, h) => {
    const late = p.late >= 0, stuck = p.state === "blocked", ink = { tint: late || stuck ? "w-mark-text" : "w-text" }, size = Math.min(0.12 * k, h * 0.6);
    block(u, v, w, h, late ? "w-late" : stuck ? "w-stuck" : working(p) ? "w-work" : "w-card", working(p) && !late ? "w-work-edge" : null);
    let state = late ? say.lateText(p.late) : p.invalid ? say.t("chip_invalid") : say.stateWord(p), weight = late || stuck ? 700 : 400;
    pen.setFont(ctx, weight, size * S);
    if (late && pen.measure(ctx, state) > w * 0.46 * S) { state = say.t("tag_late"); }       // how late is on the card; a cut number says nothing
    const wide = Math.min(w * 0.46, pen.measure(ctx, state) / S + 0.005), broad = (text, bold, px) => { pen.setFont(ctx, bold, px * S); return pen.measure(ctx, text) / S + 0.005; };
    if (broad(p.name, 700, size) > w - wide - 0.18) {
      const parts = p.name.split(/\s+/), all_ = w - 0.12, states = late ? [say.lateText(p.late), say.t("tag_late")] : [state];
      for (let px = Math.min(size, h * 0.42); px >= 0.08; px *= 0.96) {
        let n = parts.length;
        while (n > 0 && broad(parts.slice(0, n).join(" "), 700, px) > all_) { n -= 1; }
        const rest = parts.slice(n).join(" "), room_ = all_ - (rest ? broad(rest, 700, px) + 0.06 : 0), told = n && states.find((one) => broad(one, weight, px) <= room_);
        if (!told) { continue; }
        const up = v + h / 2 - px * 0.54, down = v + h / 2 + px * 0.54, end = broad(told, weight, px);
        line(parts.slice(0, n).join(" "), u + 0.06, up, all_, px, { ...ink, weight: 700, least: px, whole: p.name });
        if (rest) { line(rest, u + 0.06, down, all_, px, { ...ink, weight: 700, least: px, whole: p.name }); }
        line(told, u + w - 0.06 - end, down, end, px, { ...ink, weight, least: px });
        press("person", u, v, w, h, { id: p.id }); return;
      }
    }
    line(state, u + w - 0.06 - wide, v + h / 2, wide, size, { ...ink, weight, least: 0.09 });
    line(p.name, u + 0.06, v + h / 2, w - wide - 0.18, size, { ...ink, weight: 700 });
    press("person", u, v, w, h, { id: p.id });
  };
  if (paging) {
    const page = pageOf(scale), step = perPage({ scale, beside: along }), high_ = (room - TURN - GAP - NEAR * (page.rows - 1)) / page.rows, side = (all - NEAR * (page.side - 1)) / page.side, many = page.rows * page.cols;
    const put = (list, u, v, w, h) => { const cw = (w - GAP * (page.cols - 1)) / page.cols; list.forEach((p, i) => p && row_(p, u + (i % page.cols) * (cw + GAP), v + Math.floor(i / page.cols) * (h + NEAR), cw, h)); };
    put(people.slice(from, from + many), IN, top, first, high_); 
    // One column of the second part in view: it goes on downwards, so that what is seen is a page without a gap.
    const others = people.slice(from + many, from + many + page.side * page.cols), across = along > 0 && along < page.cols ? Array.from({ length: page.side * page.cols }, (_, i) => others[(i % page.cols) * page.side + Math.floor(i / page.cols)]) : others;
    put(across, second.u, IN, second.w, side);
    const last = Math.min(people.length, from + step), left = people.length - last, y = bottom - TURN, w = (first - 2 * GAP) * 0.36, range = say.range(from + 1, last, people.length);
    button(say.t(from ? "wall_page_back" : "wall_page_first"), IN, y, w, TURN, "back", from ? Math.max(0, from - step) : -1, -1);
    line(range, IN + w + GAP, y + TURN / 2, first - 2 * w - 2 * GAP, 0.12 * k, { tint: "w-muted", least: 0.09 });
    if (left) { button(say.count("wall_page_next", left), IN + first - w, y, w, TURN, "next", from + step); }
    return hits;
  }
  // roles in running text under the names of their departments
  const departments = (some) => { const by = Object.create(null); some.forEach((p) => { (by[p.dept || say.t("office_dept_none")] = by[p.dept || say.t("office_dept_none")] || []).push(p); }); return Object.entries(by).sort((a, b) => b[1].length - a[1].length); };
  if (filter === "resting") {
    const step = 0.15 * k, text = 0.12 * k, places = [];
    for (let y = top + step * 0.7; y < bottom - step * 0.3; y += step) { places.push([IN + 0.04, y, first - 0.08]); }
    for (let y = IN + step * 0.7; y < bottom - step * 0.3; y += step) { places.push([second.u, y, second.w]); }
    const written = [], solid = (text) => text.replace(/\s+/g, "").length;       // `named`: how many of a department are written by the end of a line
    departments(list).forEach(([name, some]) => {
      written.push({ text: name, bold: true });
      pen.setFont(ctx, 400, text * S);
      const entries = some.map((p) => p.name + (p.state === "idle" ? "" : " (" + (p.invalid ? say.t("chip_invalid") : say.stateWord(p)) + ")"));
      let so = 0, end = 0, named = 0;
      const ends = entries.map((text) => { end += solid(text) + 1; return end - 1; });       // (1: the comma)
      pen.wrap(ctx, entries.join(", "), (second.w) * S * 0.98, 40).forEach((piece) => {
        so += solid(piece); const all = ends.filter((one) => one <= so).length;
        written.push({ text: piece, people: all - named }); named = all;
      });
    });
    let shown = written.length > places.length ? places.length - 1 : written.length;
    if (shown < written.length && written[shown - 1].bold) { shown -= 1; }       // no department's name alone at the end
    written.slice(0, shown).forEach((one, i) => line(one.text, places[i][0], places[i][1], places[i][2], text, { weight: one.bold ? 700 : 400, tint: one.bold ? "w-text" : "w-muted", least: 0.09 }));
    if (shown < written.length) {
      const [x, y, w] = places[shown], left = list.length - written.slice(0, shown).reduce((sum, one) => sum + (one.people || 0), 0);       // counted as they are written: two roles can have one name
      line(say.countText("office_wall_more", Math.max(1, left)), x, y, w, text, { weight: 700 }); press("list", x - 0.02, y + step / 2 - 0.27 * k, w, 0.27 * k);
    }
    return hits;
  }

  // ---- all: what needs me, who is at work, who is free ----
  // Beside what needs me: whoever is at work, one of them, and the button to everybody. With large text only the button.
  const card = large ? first * 0.58 : 1.45, count = low.length - 1;
  if (low.length) { troubled(low[0], IN, top, card, room, count > 0 ? count : 0); } else { calm(IN, top, card, room); }
  const beside = { u: IN + card + GAP, w: first - card - GAP }, atWork = busy.filter((p) => p !== low[0]), near = large ? 0 : Math.min(1, atWork.length), way = large ? room : 0.34, over = room - way - GAP;
  if (!busy.length && !large) { lines(say.t("wall_nobody"), beside.u + 0.05, top + 0.2, beside.w - 0.1, 0.13 * k, 3, 0.17 * k, { tint: "w-muted" }); }
  if (near) { worker(atWork[0], beside.u, top, beside.w, over, 4); }
  if (people.length) { button(say.fill(say.t("wall_everybody"), "n", say.number(people.length)), beside.u, bottom - way, beside.w, way, "everybody", 0); }
  const rest = atWork.slice(near), free = people.filter((p) => valid(p) && p.state === "idle"), resting = departments(free);
  // with large text there is no room beside the first card: that nobody is at work stands over who is free
  const alone = !busy.length && large ? lines(say.t("wall_nobody"), second.u + 0.03, IN + 0.09 * k, second.w - 0.03, 0.13 * k, 2, 0.17 * k, { tint: "w-muted" }) * 0.17 * k + GAP : 0;
  const freeHigh = rest.length ? 0.5 * (large ? 1.2 : 1) : all - alone, upper = all - (rest.length ? freeHigh + GAP : 0);
  if (rest.length && rest.length <= 4 && !large) { grid(rest, second.u, IN, second.w, upper, 2, 2, (p, x, y, w, h) => worker(p, x, y, w, h, 2)); } else if (rest.length) {
    const rows = large ? 3 : 5, one = rest.length > rows ? rows - 1 : rest.length, thinHigh = (upper - GAP * (rows - 1)) / rows;
    rest.slice(0, one).forEach((p, i) => thin(p, second.u, IN + i * (thinHigh + GAP), second.w, thinHigh));
    if (one < rest.length) { const y = IN + one * (thinHigh + GAP); line(say.countText("office_wall_more", rest.length - one), second.u + 0.07, y + thinHigh / 2, second.w - 0.14, Math.min(0.12 * k, thinHigh * 0.62), { weight: 700 }); press("filter", second.u, y, second.w, thinHigh, { filter: "working" }); }
  }
  if (free.length) {
    const y = bottom - freeHigh, step = 0.135 * k, small = 0.11 * k;
    line(say.fill(say.t("wall_free"), "n", say.number(free.length)), second.u + 0.03, y + step * 0.5, second.w - 0.03, 0.12 * k, { weight: 700 });
    const names = free.length <= 6 ? free.map((p) => [p.name, look[p.id], 1]) : resting.map(([name, some]) => [name + " " + say.number(some.length), look[some[0].id], some.length]);
    let x = second.u + 0.03, line_ = 1; const most = Math.min(4, Math.floor(freeHigh / step) - 1);
    pen.setFont(ctx, 400, small * S);
    const sizes = names.map(([text]) => pen.measure(ctx, text) / S + 0.2);
    const people_ = (from_) => names.slice(from_).reduce((sum, one) => sum + one[2], 0), end = second.u + second.w;
    for (let i = 0; i < names.length; i++) {
      let full = x + sizes[i] > end && x > second.u + 0.1;
      if (full && line_ < most) { x = second.u + 0.03; line_ += 1; full = false; }       // (the new line is empty)
      // In the last line somebody stands only where the rest fits as well, or "and n more", whole, after them.
      pen.setFont(ctx, 400, small * S);
      const fits = x + sizes.slice(i).reduce((a, b) => a + b, 0) <= end, cy = y + step * (line_ + 0.5);
      if (line_ >= most && !fits && (i < names.length - 1 || full) && (full || x + sizes[i] + pen.measure(ctx, say.countText("office_wall_more", people_(i + 1))) / S + 0.02 > end)) { line(say.countText("office_wall_more", people_(i)), x, cy, end - x, small, { least: 0.09 }); break; }
      const mx = at(x, 0.1) + 0.05 * S; ctx.fillStyle = c("dept-" + ((names[i][1] || {}).dept || 0));
      ctx.beginPath(); ctx.arc(mx, (cy - 0.02) * S, 0.022 * S, 0, Math.PI * 2); ctx.fill(); ctx.beginPath(); ctx.ellipse(mx, (cy + 0.042) * S, 0.04 * S, 0.028 * S, 0, Math.PI, 0); ctx.fill();
      line(names[i][0], x + 0.11, cy, Math.min(sizes[i], second.u + second.w - x - 0.11), small, { tint: "w-muted" }); x += sizes[i];
    }
    hits.push({ kind: "free", u: second.u, v: y, w: second.w, h: freeHigh });
  }
  return hits;
}
