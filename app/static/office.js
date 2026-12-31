// The 3D office (docs/office-spec.md). Read-only: it shows the same /api/board data as the list page.
// All text comes from the strings table on <body data-strings> and goes in with textContent or onto
// a canvas. The 3D library is loaded from this server only (static/vendor), never from elsewhere.

const body = document.body;
const $ = (selector, root) => (root || document).querySelector(selector);
const show = (node, on) => { if (node && node.hidden === Boolean(on)) { node.hidden = !on; } };

// With a clear view (section 22) one menu takes the place of the rows of buttons, and clear-view.js has the rule for
// what may lie on the picture. Without it, null.
const clearRule = body.classList.contains("clear-view") ? window.officeClear : null;
// Without that file nothing of the office can work: the same words and the same way on as without 3D, instead of "Loading…" for good.
if (body.classList.contains("clear-view") && !clearRule) {
  $("#skeleton").replaceChildren(); show($("#skeleton"), false); show($("#no-3d"), true); show($("#menu-open"), false);
  let words = "";
  try { words = JSON.parse(body.getAttribute("data-strings")).live_no_3d; } catch (error) { /* the words are on the page */ }
  window.setTimeout(() => { $("#live").textContent = words; }, 60);
  throw new Error("office: clear-view.js did not load");
}
let noticed = { count: 0, alert: "" }, noticesChanged = () => {};

// A fault in this script is shown as one and written to the console with its details.
function scriptFault(where, error) {
  console.error("office: " + where, error);
  turn("script", true);
  summarise();
}
// The notices are one compact line (the bold first words of each); the full text opens on demand,
// so a notice never covers the scene it is about (review O5).
function summarise() {
  const box = $("#notices");
  if (!box) { return; }
  const open = [...box.querySelectorAll(".banner")].filter((banner) => !banner.hidden);
  const line = box.querySelector("summary");
  // Review U5: one notice is shown in its own words; several as a count and the first one's own words.
  const say = (banner, part) => ((part && banner.querySelector(part)) || banner).textContent.replace(/\s+/g, " ").trim();
  let count = "{n}";
  try { count = t("notices_count"); } catch (error) { /* a fault before the strings were read */ }
  // One notice: its short label, whole. The two that share one general label say their own words instead.
  const generic = (banner) => ["problems", "faults", "a11y"].includes(banner.getAttribute("data-banner")) || !banner.querySelector(".banner__label");
  const short = (banner) => (generic(banner) ? say(banner, ".banner__rest") : say(banner, ".banner__label").replace(/:$/, ""));
  if (clearRule) {       // the notices stand in the menu; its button has their number, and what cannot wait is said on the picture
    const alert = ["offline", "auth", "script", "a11y", "stale"].map((name) => open.find((banner) => banner.getAttribute("data-banner") === name)).find(Boolean);
    const now = { count: open.length, alert: alert ? short(alert).replace(/\.$/, "") : "" }, same = now.count === noticed.count && now.alert === noticed.alert;
    show(box, open.length); noticed = now;
    open.forEach((banner) => setAttr(banner, "data-alert", banner === alert ? noticed.alert : null));       // it stays readable while the others wait behind their number
    setText($("#notices-open"), open.length === 1 ? t("notices_one") : count.replace("{n}", String(open.length)));
    if (!same) { noticesChanged(); }
    return;
  }
  const text = open.length > 1 ? count.replace("{n}", String(open.length)) + " · " + short(open[0])       // the first one says why (the translator, 2026-12-29)
    : (open.length ? short(open[0]) : "");
  if (line.textContent !== text) { line.textContent = text; }
  show(box, open.length);
}
// What a screen reader is told. Everything that happens in one refresh is one message: two messages set one
// after the other would be read as the last one only.
const news = [];
// While a sheet is open the rest of the page is out of a screen reader's reach, #live too: so every sheet has a
// place of its own for the same words.
function speak(text) {
  const open = document.querySelector("dialog[open]:not([data-beside]) .sheet__live");
  [$("#live"), open].filter(Boolean).forEach((node) => {
    if (node.textContent !== text) { node.textContent = text; return; }
    node.textContent = ""; window.setTimeout(() => { node.textContent = text; }, 60);       // the same words again are news again
  });
}
let telling = null;
function tell(text) {
  if (!text || news.includes(text)) { return; }
  news.push(text);
  if (telling === null) { telling = window.setTimeout(() => { telling = null; speak(news.splice(0).join(". ")); }, 60); }
}
// Connection lost, access ended, a fault in the page: said once when the banner appears, and once when it goes.
const NEWS = { offline: "", auth: "", a11y: "", script: "live_fixed" };       // what is said when it goes; when it appears, its own words
function turn(name, on) {
  const banner = $('[data-banner="' + name + '"]');
  if (!banner || banner.hidden === !on) { return; }
  show(banner, on);
  if (!(name in NEWS)) { return; }
  if (on) { tell(banner.textContent.trim().replace(/\.$/, "")); } else if (NEWS[name]) { tell(t(NEWS[name])); }
}
document.addEventListener("a11y:failed", (event) => { event.preventDefault(); turn("a11y", event.detail); summarise(); });       // (a11y.js)
// (A browser says "ResizeObserver loop …" when a size is told one frame later. Nothing is broken, so nobody is told so.)
window.addEventListener("error", (event) => { if (!/^ResizeObserver loop/.test(event.message || "")) { scriptFault("uncaught error", event.error || event.message); } });
window.addEventListener("unhandledrejection", (event) => scriptFault("unhandled rejection", event.reason));

let S = {}, board = null;
try {
  S = JSON.parse(body.getAttribute("data-strings") || "{}");
  board = JSON.parse(body.getAttribute("data-board") || "null");
} catch (error) {
  scriptFault("the page data could not be read", error);
}

// ---- text helpers (the same rules as the list page, docs/design.md section 12) ------------------
const t = (id) => (Object.prototype.hasOwnProperty.call(S, id) ? S[id] : id);
const fill = (template, key, value) => template.split("{" + key + "}").join(String(value));
function around(template, key) {
  const at = template.indexOf("{" + key + "}");
  return at < 0 ? [template, ""] : [template.slice(0, at), template.slice(at + key.length + 2)];
}
function labelRest(text) {
  const at = text.indexOf(":");
  return at < 0 ? ["", text] : [text.slice(0, at + 1), text.slice(at + 1)];
}
const setText = (node, text) => { if (node && node.textContent !== text) { node.textContent = text; } };
function setAttr(node, name, value) {
  if (!node) { return; }
  if (value === null || value === undefined) { node.removeAttribute(name); }
  else if (node.getAttribute(name) !== String(value)) { node.setAttribute(name, String(value)); }
}
// The language of a text that people wrote, by the majority of its letters (as strings.py does).
function tongue(text) {
  const hebrew = (String(text || "").match(/[\u0590-\u05FF]/g) || []).length, latin = (String(text || "").match(/[A-Za-z\u00C0-\u024F]/g) || []).length;
  return hebrew + latin ? (hebrew >= latin ? "he" : "en") : "";
}
function setSaid(node, text) {       // its direction by the same majority; its language only when it is not the page's own
  const code = tongue(text);
  setText(node, text);
  setAttr(node, "dir", code ? (code === "he" ? "rtl" : "ltr") : "auto");
  setAttr(node, "lang", code && code !== document.documentElement.lang ? code : null);
}
const said = (tag, text) => { const node = el(tag); setSaid(node, text); return node; };
function el(tag, className, attrs, ...children) {
  const node = document.createElement(tag);
  if (className) { node.className = className; }
  Object.entries(attrs || {}).forEach(([name, value]) => node.setAttribute(name, value));
  children.forEach((child) => node.appendChild(typeof child === "string" ? document.createTextNode(child) : child));
  return node;
}
const parse = (iso) => (typeof iso === "string" ? Date.parse(iso) : NaN);
let receivedAt = performance.now();
const now = () => parse(board.generated_at) + (performance.now() - receivedAt);
const partsFormat = new Intl.DateTimeFormat("en-GB", {       // digits only: how a date is written is in the strings
  timeZone: "Asia/Jerusalem", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
});
const numberFormat = new Intl.NumberFormat("en-GB");
// The page's direction. What is drawn on a canvas follows it like the page itself: a line starts at
// the right in Hebrew and at the left in English. A text from the board keeps its own direction.
const RTL = document.documentElement.dir === "rtl";
function directionOf(text) {       // by the majority of its letters; a text with none follows the page
  const code = tongue(text);
  return code ? (code === "he" ? "rtl" : "ltr") : (RTL ? "rtl" : "ltr");
}
// The shorter way from one direction to another, -180 to 180 degrees, however many times somebody has turned round. (It was
// written with `%`, which keeps the minus sign: after a few turns to the left nobody was in front any more.)
const turnOf = (angle) => Math.atan2(Math.sin(angle), Math.cos(angle));
const isolated = (text) => (directionOf(text) === "rtl" ? "\u2067" : "\u2066") + text + "\u2069";       // a name inside a sentence of the page keeps its own direction
// The same for a text that is drawn: WebKit does not follow those signs on a canvas ("13–18" came out as "18–13" in Hebrew), but it does follow these.
const drawnApart = (text) => (directionOf(text) === "rtl" ? "\u202B" : "\u202A") + text + "\u202C";
function parts(ms) {
  const out = {};
  partsFormat.formatToParts(new Date(ms)).forEach((part) => { out[part.type] = part.value; });
  return out;
}
function day(name, p) {       // a date the way the page's language writes it (date_short, date_full, months)
  const values = { dd: p.day, d: Number(p.day), mm: p.month, yyyy: p.year, month: t("months").split(" ")[Number(p.month) - 1] };
  return Object.entries(values).reduce((text, [key, value]) => fill(text, key, value), name);
}
const YEAR_AWAY = 183 * 86400000;       // a date in another year says which year only when it is further away than this (as in app/view.py)
function clock(ms, nowMs) {
  if (isNaN(ms)) { return ""; }
  const p = parts(ms), n = parts(nowMs), text = p.hour + ":" + p.minute;
  return (p.day === n.day && p.month === n.month && p.year === n.year) ? text : day(t(p.year === n.year || Math.abs(ms - nowMs) <= YEAR_AWAY ? "date_short" : "date_full"), p) + " " + text;
}
function absolute(ms) {
  if (isNaN(ms)) { return ""; }
  const p = parts(ms);
  return day(t("date_full"), p) + " " + p.hour + ":" + p.minute;
}
function rel(ms, nowMs) {
  if (isNaN(ms)) { return t("rel_unknown"); }
  const seconds = (nowMs - ms) / 1000;
  if (seconds < -60) { return t("rel_unknown"); }
  const minutes = Math.floor(Math.max(0, seconds) / 60);
  if (minutes < 1) { return t("rel_now"); }
  if (minutes === 1) { return t("rel_min_one"); }
  if (minutes < 60) { return fill(t("rel_min"), "n", minutes); }
  if (minutes < 120) { return t("rel_hour_one"); }
  if (minutes < 180) { return t("rel_hour_two"); }
  const hours = Math.floor(minutes / 60);
  if (hours < 24) { return fill(t("rel_hours"), "n", hours); }
  if (hours < 48) { return t("rel_yesterday"); }
  return hours < 72 ? t("rel_day_two") : fill(t("rel_days"), "n", Math.floor(hours / 24));
}
function dur(minutes) {
  if (typeof minutes !== "number" || !isFinite(minutes)) { return t("value_missing"); }
  if (minutes === 1) { return t("dur_min_one"); }
  if (minutes < 120) { return fill(t("dur_min"), "n", minutes); }
  const hours = Math.floor(minutes / 60);
  if (hours >= 48) { return hours < 72 ? t("dur_day_two") : fill(t("dur_days"), "n", Math.floor(hours / 24)); }
  return hours === 2 ? t("dur_hour_two") : fill(t("dur_hours"), "n", hours);
}
const countText = (name, n) => (n === 1 ? t(name + "_one") : fill(t(name), "n", n));
const returnsText = (n) => (n < 3 ? t(["returns_none", "returns_one", "returns_two"][n]) : fill(t("returns_many"), "n", numberFormat.format(n)));
const lateText = (minutes) => (minutes >= 1 ? fill(t("task_late"), "dur", dur(minutes)) : t("task_late_soon"));
// For what is kept by an id or a name from the board: a plain `{}` already has something under "constructor" and its like.
const byName = () => Object.create(null);
const byCode = (a, b) => (a < b ? -1 : (a > b ? 1 : 0));

// ---- what the data says (spec section 1.2) ------------------------------------------------------
// Lateness by the server's rule, on the page's clock, exactly as on the list page.
function timedTasks(nowMs) {
  if (!board.features.tasks) { return []; }
  return (board.tasks || []).map((task) => {
    const deadline = parse(task.deadline);
    let overdue = false, late = 0;
    if (!task.invalid && !isNaN(deadline) && task.status !== "done" && nowMs > deadline) {
      overdue = true; late = Math.floor((nowMs - deadline) / 60000);
    }
    return { ...task, overdue, late_min: late };
  });
}
const QUIET_MS = 30 * 60 * 1000;
const TROUBLE = ["working", "meeting", "idle", "off"];
function derive(nowMs) {
  const tasks = timedTasks(nowMs);
  const agents = (board.agents || []).slice();
  const spots = byName();
  agents.map((a) => a.id).sort(byCode).forEach((id, index) => { if (!(id in spots)) { spots[id] = index; } });
  const people = agents.map((a) => {
    const own = tasks.filter((task) => task.overdue && task.owner === a.id && !a.invalid);
    const late = own.length ? Math.max(...own.map((task) => task.late_min)) : -1;
    const state = a.invalid ? null : (a.state || null);
    const order = late >= 0 ? 0 : (state === "blocked" ? 1 : (a.invalid ? 2 : 3 + (TROUBLE.includes(state) ? TROUBLE.indexOf(state) : 1.5)));
    return { ...a, state, late, lateTasks: own, spot: spots[a.id], order, name: a.role || a.id };
  });
  people.sort((a, b) => a.order - b.order || (a.order === 0 ? b.late - a.late : 0) || byCode(a.id, b.id));       // by id and not by name, so the order is the same in every language
  return { tasks, people };
}

// ---- the floor plan (spec section 2), in metres; x east, z south ----------------------------------
const CELLS = [[1, 0], [0, 0], [2, 0], [1, 1], [0, 1], [2, 1], [1, 2], [0, 2], [2, 2]];
const DOORS = { ceo: 4, meeting: 15, break: 26 };
const EYE = 1.6;
const START = { x: 15, y: EYE, z: 23, yaw: 0, pitch: -8 * Math.PI / 180 };
const CEO_SPOT = { x: 4, y: EYE, z: 4.6, yaw: 0, pitch: 4 * Math.PI / 180 };
const EXIT = { x: 15, z: 23.8 };
let newWall = null;      // the CEO's screen of the new look (office-wall.js)
let built = null;       // the plan of the new look (office-look.js, PLAN) once it is loaded; without it, the plan written here
const NORTH = Math.PI, SOUTH = 0;          // a figure's yaw: 0 faces south (+z), PI faces north
const MAX_FIGURES = 40, MAX_NEW = 60, MOST_WHOLE = 23, RINGS = 6, MOST_WALKING = 12, MOST_OVER = 4;       // the new look's lighter figures (section 16.5) allow 60, of whom 23 at most are drawn whole
const CROWD = 7;       // from this many people on, a room's sign speaks for those whose name tags do not fit
// Where people stand in the two shared rooms: a person's place is its spot number, so it does not move
// when others come and go. The break corner keeps a free way 1.7 m wide from its door to the counter.
const SPOTS = {
  break: Array.from({ length: 40 }, (_, n) => ({ x: [22.6, 23.45, 24.3, 25.15, 26.85, 27.7, 28.55, 29.4][n % 8], z: 1.6 + 0.9 * Math.floor(n / 8), face: SOUTH })),
  meeting: Array.from({ length: 36 }, (_, n) => ({ x: 9.5 + (n % 12), z: 1.6 + 1.2 * Math.floor(n / 12), face: NORTH })),
};

function seatOf(cell, k) {
  const X = cell[0] * 10, Z = 8 + cell[1] * 5, col = k % 4, row = Math.floor(k / 4), x = X + 2 + 2 * col;
  return row === 0
    ? { x, desk: Z + 2.15, seat: Z + 1.45, approach: Z + 0.9, anchor: Z, face: SOUTH, row }
    : { x, desk: Z + 2.85, seat: Z + 3.55, approach: Z + 4.1, anchor: Z + 5, face: NORTH, row };
}
let chairOf = byName();       // who has which chair in the meeting hall of the new look
// Where everybody is: zones, desks, and one place per agent that is in the office.
function layout(people) {
  const readable = people.filter((p) => !p.invalid);
  const none = t("office_dept_none");
  // by the department's key, which is the same in every language: so are the blocks, their order and the colours
  const deptOf = (p) => p.dept_key || "";
  const names = [...new Set(readable.map(deptOf))].sort((a, b) => (a === "") - (b === "") || byCode(a, b));
  const called = (key) => {       // people of one department may have written it differently: its sign says it as most of them did
    const count = byName();
    readable.forEach((p) => { if (deptOf(p) === key && p.dept) { count[p.dept] = (count[p.dept] || 0) + 1; } });
    return Object.keys(count).sort((a, b) => count[b] - count[a] || byCode(a, b))[0] || none;
  };
  const zones = [], desks = [], deskOf = byName(), deptIndex = byName(), homeless = new Set();
  const vp = built ? readable.find((p) => p.id === "manager") : null, inDept = (name) => readable.filter((p) => deptOf(p) === name && p !== vp).sort((a, b) => byCode(a.id, b.id));
  names.forEach((name, index) => { deptIndex[name] = index % 9; });
  let free = 0;
  // More than nine blocks are needed: the smallest departments, of four at most, share a block two by two (section 16.12).
  const partner = byName();
  if (built) {
    const blocks = names.reduce((sum, name) => sum + Math.ceil(inDept(name).length / 8), 0);
    const small = names.filter((name) => inDept(name).length && inDept(name).length <= 4).sort((a, b) => inDept(a).length - inDept(b).length || byCode(a, b));
    for (let over = blocks - CELLS.length; over > 0 && small.length > 1; over--) { const [a, b] = small.splice(0, 2).sort(byCode); partner[a] = b; partner[b] = ""; }
  }
  const put = (p, cell, k) => { const desk = { ...seatOf(cell, k), id: p.id, dept: deptIndex[deptOf(p)], lit: p.state === "working" }; desks.push(desk); deskOf[p.id] = desk; };
  names.forEach((name) => {
    const members = inDept(name);
    if (partner[name] === "") { return; }       // it was given its half with the other
    if (partner[name]) {
      const cell = CELLS[free];
      if (!cell) { members.concat(inDept(partner[name])).forEach((p) => homeless.add(p.id)); return; }
      free += 1;
      [name, partner[name]].forEach((one, half) => { zones.push({ cell, name: called(one), key: one, half }); inDept(one).forEach((p, index) => put(p, cell, half * 4 + index)); });
      return;
    }
    const need = Math.ceil(members.length / 8), mine = [];
    for (let i = 0; i < need && free < CELLS.length; i++) { mine.push(CELLS[free]); zones.push({ cell: CELLS[free], name: called(name), key: name }); free += 1; }
    members.forEach((p, index) => {
      const cell = mine[Math.floor(index / 8)];
      if (!cell) { homeless.add(p.id); return; }
      put(p, cell, index % 8);
    });
  });
  // The nine blocks are full: whoever needs a desk now sits at any free one, or at the desk of somebody who is away from it.
  const taken = new Set(desks.map((desk) => desk.x + "," + desk.seat));
  const spare = zones.flatMap((zone) => [0, 1, 2, 3, 4, 5, 6, 7].map((k) => seatOf(zone.cell, k))).filter((seat) => !taken.has(seat.x + "," + seat.seat));
  // In the new look the free desk is theirs in every state, in the order of their names: who starts or stops working moves no furniture.
  if (built) { people.filter((p) => homeless.has(p.id)).sort((a, b) => byCode(a.id, b.id)).slice(0, spare.length).forEach((p) => { deskOf[p.id] = { ...spare.shift(), id: p.id, dept: deptIndex[deptOf(p)] || 0, lit: p.state === "working" }; desks.push(deskOf[p.id]); }); }
  const away = people.filter((p) => deskOf[p.id] && ["idle", "meeting", "off"].includes(p.state)).reverse();
  people.filter((p) => homeless.has(p.id) && !deskOf[p.id] && !["idle", "meeting", "off"].includes(p.state)).forEach((p) => {
    const lit = p.state === "working";
    if (spare.length) { deskOf[p.id] = { ...spare.shift(), id: p.id, dept: deptIndex[deptOf(p)] || 0, lit }; desks.push(deskOf[p.id]); return; }
    const lender = away.shift();
    if (lender) { deskOf[p.id] = Object.assign(deskOf[lender.id], { id: p.id, lit }); delete deskOf[lender.id]; }
  });
  const places = byName();
  let waiting = 0, shown = 0;
  const own = (desk, sitting) => ({
    kind: sitting ? "seat" : "approach", x: desk.x, z: sitting ? desk.seat : desk.approach, face: desk.face, sit: sitting,
    via: { x: desk.x, z: desk.approach }, anchor: { x: desk.x, z: desk.anchor },
  });
  const room = (kind, x, z, face) => ({ kind, x, z, face, sit: false, via: { x: DOORS[kind], z: 5.5 }, anchor: { x: DOORS[kind], z: 8 } });
  // People are in trouble order, so when the cap bites the ones left out are those on a break.
  const present = people.filter((p) => !p.invalid && p.state !== "off");
  const drawn = present.filter((p) => (["idle", "meeting"].includes(p.state) || !p.state || deskOf[p.id] || p === vp) && (shown += 1) <= (built ? MAX_NEW : MAX_FIGURES));
  // each to the spot of its own number; whoever has no such spot takes the first that nobody has
  const spotOf = byName();
  if (built) {
    const resting = drawn.filter((p) => p.state === "idle"), used = new Set(resting.map((p) => p.spot).filter((n) => n < built.breakRoom));
    resting.forEach((p) => {
      let n = p.spot;
      if (n >= built.breakRoom) { for (n = 0; used.has(n) && n < built.breakRoom; n++) { /* the first place that nobody has */ } used.add(n); }
      if (n < built.breakRoom) { spotOf[p.id] = built.break(n); }
    });
    // In a meeting people sit together, table by table; whoever sits already stays there when others come and go.
    const meeting = drawn.filter((p) => p.state === "meeting").sort((a, b) => a.spot - b.spot), kept = byName();
    meeting.forEach((p) => { if (p.id in chairOf) { kept[p.id] = chairOf[p.id]; } });
    const sat = new Set(Object.values(kept));
    meeting.forEach((p) => { if (!(p.id in kept)) { let n = 0; while (sat.has(n)) { n += 1; } sat.add(n); kept[p.id] = n; } if (kept[p.id] < built.meetingRoom) { spotOf[p.id] = built.meeting(kept[p.id]); } });
    chairOf = kept;
  }
  if (!built) [["idle", "break"], ["meeting", "meeting"]].forEach(([state, kind]) => {
    const here = drawn.filter((p) => p.state === state), used = new Set();
    here.forEach((p) => { if (p.spot < SPOTS[kind].length) { used.add(p.spot); spotOf[p.id] = SPOTS[kind][p.spot]; } });
    here.forEach((p) => {
      if (spotOf[p.id]) { return; }
      const n = SPOTS[kind].findIndex((_, index) => !used.has(index));
      if (n >= 0) { used.add(n); spotOf[p.id] = SPOTS[kind][n]; }
    });
  });
  drawn.forEach((p) => {
    const desk = deskOf[p.id], spot = spotOf[p.id];
    if (p === vp && !["idle", "meeting"].includes(p.state)) { places[p.id] = built.vp(p.state === "working"); }
    else if (p.state === "working") { places[p.id] = own(desk, true); }
    else if (p.state === "blocked") { places[p.id] = own(desk, false); }
    else if (spot && built) { places[p.id] = spot; }
    else if (spot) { places[p.id] = room(p.state === "idle" ? "break" : "meeting", spot.x, spot.z, spot.face); }
    else if (!p.state && (waiting < 8 || !desk)) {
      const x = 12.2 + 0.8 * waiting; waiting += 1;
      places[p.id] = { kind: "entrance", x, z: 22.4, face: NORTH, sit: false, via: { x, z: 22.4 }, anchor: { x, z: 23 } };
    } else if (desk) { places[p.id] = own(desk, false); }
  });
  const left = present.filter((p) => !places[p.id]), count = (state) => present.filter((p) => p.state === state).length;
  const look = byName();       // what each agent wears: its department's colour and emblem, and a jacket for a manager
  readable.forEach((p) => { look[p.id] = { dept: deptIndex[deptOf(p)], manager: p.rank === "manager" }; });
  // `rooms`: everyone the board says is there, the ones beyond the cap included
  Object.values(places).forEach((place) => { if (!place.steps) { place.steps = [place.via]; } else { place.via = place.steps[place.steps.length - 1]; } });
  const unsigned = names.filter((name) => name && inDept(name).length && !zones.some((zone) => zone.key === name)).map(called);       // beyond the nine blocks
  return { zones, desks, places, look, unsigned, vp: built ? { dept: vp ? deptIndex[deptOf(vp)] : 0, lit: Boolean(vp) && vp.state === "working" } : null, notShown: left.length, notShownFree: left.length > 0 && left.every((p) => p.state === "idle"), rooms: { break: count("idle"), meeting: count("meeting") } };
}
// Straight segments on the aisles only (spec section 3): from a corner that knows its aisle anchor.
function route(from, to) {
  const points = [];
  const add = (x, z, anchor, out = []) => {       // `out`: the way back from there to its anchor
    const last = points[points.length - 1];
    if (!last || Math.abs(last.x - x) > 1e-6 || Math.abs(last.z - z) > 1e-6) { points.push({ x, z, anchor: anchor || { x, z }, out }); }
  };
  const a = from.anchor, b = to.anchor;
  add(a.x, a.z);
  if (Math.abs(a.z - b.z) > 1e-6) {
    const spine = [10, 20].reduce((best, x) => (Math.abs(a.x - x) + Math.abs(b.x - x) < Math.abs(a.x - best) + Math.abs(b.x - best) ? x : best), 10);
    add(spine, a.z); add(spine, b.z);
  }
  add(b.x, b.z);
  const steps = to.steps || [to.via];
  steps.forEach((step, i) => add(step.x, step.z, b, steps.slice(0, i).reverse()));
  if (!to.sit) { add(to.x, to.z, b, steps.slice().reverse()); }
  return points;
}

// ---- overlays that do not need the 3D library: polling, banners, panel, card -------------------------
const PAUSE_KEY = "board-refresh-paused";
const MAX_INTERVAL_MS = 5 * 60 * 1000;
// What the accessibility menu and the device ask for, worked out in one place (a11y-first.js; docs/office-spec.md, section 20.6).
// Where that file did not load, the office stands all the same, by what the device asks for.
const asks = (query) => window.matchMedia(query).matches, plainWays = () => ({ text: 100, contrast: "", dark: asks("(prefers-color-scheme: dark)"), still: asks("(prefers-reduced-motion: reduce)"), device: {} });
const ways = () => (window.officeA11y ? window.officeA11y.holds() : plainWays());
const still = () => ways().still;
let features = board ? board.features : {};
// The CEO's screen and the list show everybody, or a part (new look, section 16.14). Kept in the address, so that it can be
// shared, and on the device; the address wins.
const SHOW_KEY = "office-show", showParts = { all: "", late: "late", working: "working", resting: "resting" };
let showing = "all", listPart = null;       // `listPart`: who belongs to each choice, from office-wall.js; the list needs it also where there is no 3D
if (features.new_look) {
  let kept = new URLSearchParams(window.location.search).get("show");
  // (a filter that came in the address, from somebody who shared it, stays when the language is changed: kept in this tab for that one loading)
  try { const now = window.sessionStorage.getItem(SHOW_KEY); window.sessionStorage.removeItem(SHOW_KEY); kept = kept === null ? now : kept; } catch (error) { /* then the device's own */ }
  if (kept === null) { try { kept = window.localStorage.getItem(SHOW_KEY); } catch (error) { kept = null; } }
  document.addEventListener("click", (event) => { if (event.target.closest && event.target.closest(".lang__option")) { try { window.sessionStorage.setItem(SHOW_KEY, showing); } catch (error) { /* it starts from the device's own */ } } });
  if (kept && Object.hasOwn(showParts, kept)) { showing = kept; }
}
function setShow(part) {
  showing = Object.hasOwn(showParts, part) ? part : "all";
  const address = new URL(window.location.href);
  if (showing === "all") { address.searchParams.delete("show"); } else { address.searchParams.set("show", showing); }
  history.replaceState(null, "", address.pathname + address.search + address.hash);
  try { if (showing === "all") { window.localStorage.removeItem(SHOW_KEY); } else { window.localStorage.setItem(SHOW_KEY, showing); } } catch (error) { /* it holds for this page */ }
  render();
}
let baseInterval = board ? Math.max(5, Number(board.refresh_seconds) || 10) * 1000 : 10000;
let interval = baseInterval, paused = false, stopped = false, slowed = false, busy = false, timer = null;
let faultSeen = false, goodAnswer = false, shownState = null, showOff = false;
let world = null;                 // the 3D scene, once it is up
let model = { tasks: [], people: [] }, plan = { zones: [], desks: [], places: byName(), look: byName(), unsigned: [], notShown: 0 };
const MOVE_KEY = "office-move", DRAG_KEY = "office-drag";
const drag = { invert: false };       // the "invert drag" setting
try { drag.invert = window.localStorage.getItem(DRAG_KEY) === "invert"; } catch (error) { drag.invert = false; }
const stick = { x: 0, y: 0, on: false };      // the walking joystick's push, -1..1 each way; `on` when the visitor chose joysticks
const look = { x: 0, y: 0 };                  // the looking joystick's push
let asked = false;                            // whether the way of moving was ever chosen on this device
try { const kept = window.localStorage.getItem(MOVE_KEY); stick.on = kept === "stick"; asked = kept === "stick" || kept === "tap"; } catch (error) { stick.on = false; }
// What the visitor set for the picture itself (section 22.3), kept in this browser only.
const DISPLAY_KEY = "office-display", PLACE_KEY = "office-place";
let display = null, hidden = false;       // `hidden`: "Hide everything" holds now; it is never kept
try { display = clearRule && clearRule.clean(JSON.parse(window.localStorage.getItem(DISPLAY_KEY) || "{}")); } catch (error) { display = clearRule && clearRule.clean({}); }
function keepDisplay() { try { window.localStorage.setItem(DISPLAY_KEY, JSON.stringify(display)); } catch (error) { /* it holds for this page */ } }
let openedFrom = null;            // what to give the focus back to when a sheet closes
try { paused = window.localStorage.getItem(PAUSE_KEY) === "1"; } catch (error) { paused = false; }

const panel = $("#panel"), card = $("#card"), settings = $("#settings") || $("#menu"), canvas = $("#scene"), ceoButton = $("#ceo-go");
const viewButton = $("#view-toggle"), moveButton = $("#move-open") || $("#menu-open"), notices = $("#notices");
const home = clearRule ? moveButton : ceoButton;       // where the focus goes when nothing else is there to take it
const person = (id) => model.people.find((p) => p.id === id);
const stateWord = (p) => (p.state ? t("state_" + p.state) : t("value_missing"));

function setBanner(name, on, text) {
  const banner = $('[data-banner="' + name + '"]');
  if (!banner) { return; }
  if (text !== undefined) {
    const split = labelRest(text);
    setText($(".banner__label", banner), split[0]); setText($(".banner__rest", banner), split[1]);
  }
  turn(name, Boolean(on));
  summarise();
}
function badgesFor(p, late, state) {
  setText(late, p.late >= 0 ? lateText(p.late) : ""); show(late, p.late >= 0);
  const kind = p.invalid ? "invalid" : (p.state === "blocked" ? "blocked" : "");
  setAttr(state, "data-kind", kind);
  setText(state, p.invalid ? t("chip_invalid") : (kind ? t("state_blocked") : "")); show(state, kind);
}
function taskOf(p) { return p.task ? model.tasks.find((task) => task.id === p.task && !task.invalid) : null; }

// On a phone the list ends in a strip that stays in place. It says how many rows are below it (review Y1).
let footFor = "", footHigh = 0;
function countBelow() {
  const strip = $(".sheet__rest", panel);
  if (!strip) { return; }
  const edge = strip.getBoundingClientRect().top, hidden = [...panel.querySelectorAll(".row")].filter((row) => row.getBoundingClientRect().bottom > edge + 1).length;
  // The foot stays as high as its longest words made it (large text: two lines), so that nothing jumps when they go.
  const words = panel.open && hidden && strip.getBoundingClientRect().height > 0 ? countText("panel_below", hidden) : "", size = panel.clientWidth + "/" + ways().text;
  if (footFor !== size) { footFor = size; footHigh = 0; strip.style.removeProperty("min-block-size"); }
  setText(strip, words);
  if (words && strip.offsetHeight > footHigh) { footHigh = strip.offsetHeight; strip.style.setProperty("min-block-size", footHigh + "px"); }
}
panel.addEventListener("scroll", countBelow, { passive: true });
window.addEventListener("resize", countBelow);
function drawPanel(nowMs) {
  const list = $("#panel-rows");
  const part = listPart ? listPart[showing] : () => true;
  document.querySelectorAll('input[name="show"]').forEach((input) => { input.checked = input.value === showing; });
  const off = showing === "resting" ? [] : model.people.filter((p) => p.state === "off" && part(p));
  const rows = model.people.filter((p) => part(p) && (showOff || p.state !== "off" || showing === "resting"));
  const existing = byName();
  [...list.children].forEach((row) => { existing[row.getAttribute("data-id")] = row; });
  Object.keys(existing).forEach((id) => { if (!rows.some((p) => p.id === id)) { existing[id].remove(); delete existing[id]; } });
  let cursor = list.firstElementChild;
  rows.forEach((p) => {
    let row = existing[p.id];
    if (!row) {
      row = el("li", "row", { "data-id": p.id },
        el("a", "row__link", { href: "#a-" + encodeURIComponent(p.id) }, el("bdi")),
        el("span", "badges", {}, el("span", "badge badge--late"), el("span", "badge badge--state", { "data-kind": "" })),
        el("p", "row__meta"));
    }
    setSaid($("bdi", row), p.name);
    setAttr(row, "data-off", p.state === "off" ? "true" : null);
    badgesFor(p, $(".badge--late", row), $(".badge--state", row));
    const meta = [], task = taskOf(p);
    if (!p.invalid) {
      if (p.state !== "blocked") { meta.push([stateWord(p)]); }
      if (p.computer) { meta.push([t("computer_" + p.computer)]); }
      if (p.task) { meta.push([...around(t("agent_task"), "id"), p.task]); }
      if (task && !isNaN(parse(task.deadline))) { meta.push([t("label_deadline") + " ", "", "", clock(parse(task.deadline), nowMs)]); }
    }
    const line = $(".row__meta", row), text = JSON.stringify(meta);
    if (line.getAttribute("data-text") !== text) {
      line.setAttribute("data-text", text); line.replaceChildren();
      meta.forEach(([pre, post, id, time]) => {
        const span = el("span", "", {}, pre);
        if (id) { span.appendChild(el("bdi", "", { dir: "ltr" }, id)); }
        if (time) { span.appendChild(el("time", "", { dir: "ltr" }, time)); }
        if (post) { span.appendChild(document.createTextNode(post)); }
        line.appendChild(span);
      });
    }
    show(line, meta.length);
    if (row === cursor) { cursor = cursor.nextElementSibling; } else { list.insertBefore(row, cursor); }
  });
  const more = $("#panel-more");
  setText(more, off.length && !showOff ? countText("office_more_off", off.length) : ""); show(more, off.length && !showOff);
  const note = $(".panel__note");
  const notes = [plan.notShown ? countText(plan.notShownFree ? "office_more_break" : "office_not_shown", plan.notShown) : "", plan.unsigned.length ? fill(t(plan.unsigned.length === 1 ? "office_no_sign_one" : "office_no_sign"), "names", plan.unsigned.map(isolated).join(", ")) : ""].filter(Boolean);
  setText(note, notes.join(" · ")); show(note, notes.length);
  show($("#panel-empty"), !model.people.length);
}

// When a task that is not done is expected to be finished (section 16.14): what its owner says now; when nobody has said,
// the start and the estimate; "" when neither is still ahead.
function finishText(task, nowMs) {
  if (task.status === "done") { return ""; }
  const said = parse(task.expected), at = isNaN(said) ? parse(task.started) + (task.estimate_min || NaN) * 60000 : said;
  return at > nowMs ? fill(t("wall_finish"), "time", clock(at, nowMs)) : "";
}
function drawCard(nowMs) {
  const id = card.getAttribute("data-id"), p = id ? person(id) : null;
  if (!card.open || !p) { return; }
  setSaid($("#card-h bdi"), p.name);
  badgesFor(p, $(".badge--late", card), $(".badge--state", card));
  const doing = p.invalid || p.state === "off" ? "" : (p.doing || "");
  setSaid($(".card__doing bdi", card), doing); show($(".card__doing", card), doing);
  const meta = $(".card__meta", card), updated = parse(p.updated);
  const bits = p.invalid ? [] : [p.state === "blocked" ? "" : stateWord(p), p.computer ? t("computer_" + p.computer) : "", t(p.rank === "manager" ? "rank_manager" : "rank_worker"), p.dept || "", rel(updated, nowMs),
    (p.state === "working" && !isNaN(updated) && nowMs - updated > QUIET_MS) ? t("agent_quiet") : ""].filter(Boolean);
  if (meta.getAttribute("data-text") !== bits.join("|")) {
    meta.setAttribute("data-text", bits.join("|"));
    meta.replaceChildren(...bits.map((bit) => el("span", "", {}, said("bdi", bit))));
  }
  show(meta, bits.length);
  // tasks: the current one first, then the agent's other late ones, three at most
  const current = taskOf(p), lines = [];
  if (!p.invalid) {
    if (current) { lines.push(current); }
    p.lateTasks.forEach((task) => { if (task !== current && lines.length < 3) { lines.push(task); } });
  }
  if (features.new_look) { lines.forEach((task, i) => { lines[i] = { ...task, finish: finishText(task, nowMs) || (task.overdue ? t("wall_finish_unknown") : "") }; }); }
  const tasks = $(".card__tasks", card), key = JSON.stringify(lines.map((task) => [task.id, task.title, task.deadline, task.overdue, task.late_min, task.finish]));
  if (tasks.getAttribute("data-text") !== key) {
    tasks.setAttribute("data-text", key);
    tasks.replaceChildren(...lines.map((task) => {
      const item = el("li", "", {}, el("span", "", {}, el("bdi", "", { dir: "ltr" }, task.id), " ", said("span", task.title || "")));
      const deadline = parse(task.deadline);
      if (!isNaN(deadline)) { item.appendChild(el("span", "", {}, t("label_deadline") + " ", el("time", "", { dir: "ltr", datetime: task.deadline }, clock(deadline, nowMs)))); }
      if (task.finish) { item.appendChild(el("span", "", {}, task.finish)); }
      if (task.overdue) { item.appendChild(document.createTextNode(" ")); item.appendChild(el("span", "badge badge--late", {}, lateText(task.late_min))); }
      return item;
    }));
  }
  show(tasks, lines.length); show($("#card-tasks-h"), lines.length);
  // the three numbers; a missing one is left out
  const facts = [], number = (value) => typeof value === "number" && isFinite(value);
  if (!p.invalid) {
    if (number(p.tokens)) { facts.push(["tokens", t("label_tokens"), numberFormat.format(p.tokens), true]); }
    if (number(p.actions)) { facts.push(["actions", t("label_actions"), numberFormat.format(p.actions), true]); }
    if (number(p.returns)) { facts.push(["returns", t("label_returns"), returnsText(p.returns), false]); }
  }
  const dl = $(".facts", card), factsKey = JSON.stringify(facts);
  if (dl.getAttribute("data-text") !== factsKey) {
    dl.setAttribute("data-text", factsKey);
    dl.replaceChildren(...facts.map(([name, label, value, ltr]) => el("div", "fact fact--" + name, {}, el("dt", "", {}, label),
      el("dd", "", {}, ltr ? el("bdi", "", { dir: "ltr" }, value) : value))));
  }
  show(dl, facts.length);
  const lessons = p.invalid ? [] : (p.lessons || []), ul = $(".card__lessons", card), lessonsKey = JSON.stringify(lessons);
  if (ul.getAttribute("data-text") !== lessonsKey) {
    ul.setAttribute("data-text", lessonsKey);
    ul.replaceChildren(...lessons.map((lesson) => el("li", "", {}, said("bdi", lesson))));       // the line and its dot stay at the page's side
  }
  show(ul, lessons.length); show($("#card-lessons-h"), lessons.length);
  const fields = (!p.invalid && Array.isArray(p.faults)) ? p.faults.map((name) => (t("field_" + name) === "field_" + name ? name : t("field_" + name))).join(", ") : "";
  const fault = around(t("card_fault"), "fields");
  setText($(".card__fault .pre", card), fault[0]); setText($(".card__fault bdi", card), fields);
  setText($(".card__fault .post", card), fault[1]); show($(".card__fault", card), fields);
}

// One short sentence for screen readers, only when something changed since the last draw.
function announce(stale) {
  const next = { status: byName(), late: byName(), agent: byName(), stale }, changes = [];
  model.tasks.forEach((task) => {
    if (task.invalid) { return; }
    next.status[task.id] = task.status || ""; next.late[task.id] = task.overdue;
    if (!shownState || !(task.id in shownState.status)) { return; }
    if (task.status && shownState.status[task.id] !== task.status) { changes.push(fill(fill(t("live_task_status"), "id", task.id), "status", t("status_" + task.status))); }
    if (task.overdue && !shownState.late[task.id]) { changes.push(fill(t("live_task_late"), "id", task.id)); }
  });
  model.people.forEach((p) => {
    if (p.invalid) { return; }
    next.agent[p.id] = p.state || "";
    if (shownState && p.id in shownState.agent && shownState.agent[p.id] !== (p.state || "") && p.state) {
      changes.push(fill(fill(t("live_agent_state"), "role", p.name), "state", t("state_" + p.state)));
    }
  });
  if (shownState && shownState.stale !== stale) { changes.push(stale ? t("live_stale") : t("live_fresh")); }
  shownState = next;
  if (!changes.length) { return; }
  let text = changes.slice(0, 2).join(". ");
  if (changes.length > 2) { text += ". " + countText("live_more", changes.length - 2); }
  tell(text);
}

function drawPage() {
  const nowMs = now();
  model = derive(nowMs);
  plan = layout(model.people);
  const snapshot = parse(board.snapshot_at), stale = Boolean(board.stale);
  const updated = $("#updated"), staleClock = stale && !isNaN(snapshot);
  const template = around(staleClock ? t("updated_stale") : t("updated_at"), staleClock ? "time" : "rel");
  // nothing read yet: a sentence of its own, "updated" and "at an unknown time" do not join in every language
  const unknown = !staleClock && rel(snapshot, nowMs) === t("rel_unknown");
  setText($(".pre", updated), unknown ? "" : template[0]); setText($(".post", updated), unknown ? "" : template[1]);
  setText($("time", updated), unknown ? t("updated_unknown") : (staleClock ? clock(snapshot, nowMs) : rel(snapshot, nowMs)));
  setAttr($("time", updated), "datetime", board.snapshot_at || ""); setAttr($("time", updated), "title", absolute(snapshot));
  const polling = features.auto_refresh && !paused && !stopped;
  setText($("#refresh-state"), polling ? (slowed ? t("refresh_slow") : "") : t("refresh_off"));
  show($("#refresh-state"), !polling || slowed);
  const toggle = $("#refresh-toggle");
  if (toggle) {
    show(toggle, features.auto_refresh && !stopped);
    setText(toggle, paused ? t("refresh_resume") : t("refresh_pause")); setAttr(toggle, "aria-pressed", paused ? "true" : "false");
  }
  show($("#refresh-now"), !polling);
  const staleBanner = $('[data-banner="stale"]');
  const staleText = labelRest(isNaN(snapshot) ? t("banner_stale_never") : t("banner_stale")), rest = around(staleText[1], "time");
  setText($(".banner__label", staleBanner), staleText[0]); setText($(".pre", staleBanner), rest[0]);
  setText($(".post", staleBanner), rest[1]); setText($("time", staleBanner), clock(snapshot, nowMs)); show(staleBanner, stale);
  setBanner("demo", board.mode === "demo", t("banner_demo")); show($("#demo-sign"), board.mode === "demo");
  const items = model.people.concat(model.tasks);
  const unreadable = items.filter((item) => item.invalid).length;
  const faulty = items.filter((item) => !item.invalid && item.faults && item.faults.length).length;
  setBanner("problems", unreadable > 0, unreadable ? countText("banner_problems", unreadable) : undefined);
  setBanner("faults", faulty > 0, faulty ? countText("banner_faults", faulty) : undefined);
  show($("#no-agents"), !model.people.length);
  summarise();
  const late = model.tasks.filter((task) => task.overdue).length;
  const title = (late ? fill(t("title_late_prefix"), "n", late) + " " : "") + t("office_title");
  if (document.title !== title) { document.title = title; }
  drawPanel(nowMs); drawCard(nowMs); countBelow();
  if (world) { world.sync(); }
  announce(stale);
}
function render() {
  const clear = goodAnswer;
  goodAnswer = false;
  if (clear) { faultSeen = false; }
  try { drawPage(); } catch (error) { faultSeen = true; scriptFault("the office could not be shown", error); }
  if (clear && !faultSeen) { turn("script", false); }
}

function load() {
  if (busy) { return Promise.resolve(); }
  busy = true;
  // The page says which language it is in, and the sample board and the messages follow it.
  return fetch("/api/board?lang=" + encodeURIComponent(document.documentElement.lang), { credentials: "same-origin", cache: "no-store", headers: { Accept: "application/json" } })
    .then((response) => {
      if (response.status === 401 || response.status === 403) { stopped = true; setBanner("offline", false); setBanner("auth", true); return undefined; }
      if (response.status === 429) { slowed = true; interval = Math.min(interval * 2, MAX_INTERVAL_MS); return undefined; }
      if (!response.ok) { setBanner("offline", true); return undefined; }
      return response.text().then((text) => {
        let data;
        try { data = JSON.parse(text); } catch (error) { faultSeen = true; scriptFault("the server's answer was not JSON", error); return; }
        if (!data || !data.features || !Array.isArray(data.agents) || !Array.isArray(data.tasks)) { faultSeen = true; scriptFault("the server's answer was not a board", data); return; }
        if (["agents", "tasks", "auto_refresh", "office", "new_look", "a11y_menu", "view_buttons", "clear_view", "tall_sheets"].some((name) => Boolean(data.features[name]) !== Boolean(features[name]))) { window.location.reload(); return; }
        board = data; receivedAt = performance.now(); slowed = false; goodAnswer = true;
        // the connection is back only when a good answer came, and the data is up to date only when it is not old
        if (!data.stale && !$('[data-banner="offline"]').hidden) { tell(t("live_fresh")); }
        interval = baseInterval = Math.max(5, Number(data.refresh_seconds) || baseInterval / 1000) * 1000;
        setBanner("offline", false);
      });
    }, () => { setBanner("offline", true); })
    .then(() => { busy = false; render(); }, (error) => { busy = false; scriptFault("refresh failed", error); render(); });
}
function schedule() { window.clearTimeout(timer); timer = window.setTimeout(tick, interval); }
function tick() {
  const polling = features.auto_refresh && !paused && !stopped;
  if (polling && !document.hidden) { load().then(schedule); } else { render(); schedule(); }
}

// ---- the sheets: only one is ever open; closing gives the focus back and clears the address ----------
const SHEETS = [panel, card, settings, $("#a11y")].filter(Boolean);
if ($("#a11y") && window.officeA11y) { window.officeA11y.open = (from) => openSheet($("#a11y"), from); }
// A sheet rises under the finger that opened it. It takes no press until it is up, that finger has
// lifted and 0.6 s have passed: a press counts only if the finger went down after that moment.
// (Review X1: a second tap where the button was chose the row that had come up under it.)
const QUIET = 600;
let sheetReady = 0, sheetOpened = 0, lastDown = 0, lastKey = 0;
// While a sheet takes no press its rows and buttons are dimmed (review Y2), and brighten when it does.
function wake() {
  if (performance.now() < sheetReady) { window.setTimeout(wake, sheetReady - performance.now() + 20); return; }
  SHEETS.forEach((sheet) => sheet.classList.remove("sheet--quiet"));
}
document.addEventListener("pointerdown", () => { lastDown = performance.now(); }, true);
document.addEventListener("pointerup", () => { if (sheetReady > performance.now()) { sheetReady = performance.now() + QUIET; } }, true);       // the quiet time starts when the finger lifts
document.addEventListener("keydown", () => { lastKey = performance.now(); }, true);
document.addEventListener("click", (event) => {
  const sheet = event.target.closest ? event.target.closest(".sheet") : null;
  if (!sheet || !sheet.open) { return; }
  const byKey = performance.now() - lastKey < 300 && lastKey > lastDown;
  if (!byKey && lastDown < sheetReady) { event.preventDefault(); event.stopPropagation(); }
}, true);
const beside = (sheet) => sheet.hasAttribute("data-beside");       // the menu standing open in a wide window lies on nothing and stays (section 22.3)
const over = (sheet) => sheet.open && !beside(sheet);
function closeSheets() { SHEETS.forEach((sheet) => { if (over(sheet)) { sheet.close(); } }); }
function openSheet(sheet, from) {
  SHEETS.forEach((other) => { if (other !== sheet && over(other)) { other.setAttribute("data-quiet", "1"); other.close(); } });
  openedFrom = from || openedFrom || canvas;
  if (!sheet.open) { sheet.showModal(); sheetOpened = performance.now(); sheetReady = sheetOpened + QUIET; sheet.classList.add("sheet--quiet"); window.setTimeout(wake, QUIET + 20); }
  $("h2", sheet).focus();
  countBelow();
  if (built && world) { world.refit(); }
  if (clearRule && world) { world.wake(); }       // names step out from under the sheet at once
}
function openCard(id, from) {
  if (!person(id)) { return; }
  card.setAttribute("data-id", id);
  openSheet(card, from);
  if (window.location.hash !== "#a-" + encodeURIComponent(id)) { history.replaceState(null, "", "#a-" + encodeURIComponent(id)); }
  drawCard(now());
  if (world) { world.besideCard(id); }       // (last: how far depends on how high the filled card is)
}
card.addEventListener("close", () => { if (world && !card.open) { world.cardClosed(); } });
SHEETS.forEach((sheet) => {
  sheet.addEventListener("close", () => {
    setText($(".sheet__live", sheet), "");       // what was news then is not news when the sheet opens again (accessibility review, F3)
    if (sheet.getAttribute("data-quiet")) { sheet.removeAttribute("data-quiet"); return; }   // the other sheet is taking over
    if (window.location.hash) { history.replaceState(null, "", window.location.pathname + window.location.search); }
    const back = openedFrom && !openedFrom.hidden ? openedFrom : home;
    openedFrom = null;
    if (back && back.focus) { back.focus({ preventScroll: true }); }
    if (built && world) { world.refit(); }
    if (clearRule && world) { world.wake(); }
  });
  // A tap outside closes the sheet, but only a tap that began on it while it was open: the click that
  // a touch sends after the tap that opened the sheet began before it, and must not close it again.
  const outside = (event) => {
    const box = sheet.getBoundingClientRect();
    return event.target === sheet && (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom);
  };
  // ... and a slow second tap on the button that opened it is not one either: on a phone held sideways the
  // button stays in view beside the sheet (the first mobile review, M5).
  const again = (event) => {
    if (performance.now() - sheetOpened > 1500 || !openedFrom || openedFrom === canvas) { return false; }
    const box = openedFrom.getBoundingClientRect();
    return event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
  };
  let pressedOutside = false;
  sheet.addEventListener("pointerdown", (event) => { pressedOutside = outside(event); });
  sheet.addEventListener("close", () => { pressedOutside = false; });
  sheet.addEventListener("click", (event) => {
    if (event.target.closest("[data-close]")) { sheet.close(); return; }
    const began = pressedOutside; pressedOutside = false;
    if (began && outside(event) && !again(event)) { sheet.close(); }
  });
});
function followAddress() {
  const match = /^#a-(.+)$/.exec(window.location.hash);
  if (!match) { return; }
  let id;
  try { id = decodeURIComponent(match[1]); } catch (error) { return; }
  const p = person(id);
  if (!p) { return; }
  const from = panel.open ? home : (document.activeElement === canvas ? canvas : openedFrom);
  if (world && plan.places[id]) { world.visit(id); }
  openCard(id, from || home);
}
window.addEventListener("hashchange", followAddress);
$("#panel-more").addEventListener("click", () => { showOff = true; render(); });
const toggleButton = $("#refresh-toggle");
if (toggleButton) {
  toggleButton.addEventListener("click", () => {
    paused = !paused;
    try { window.localStorage.setItem(PAUSE_KEY, paused ? "1" : "0"); } catch (error) { /* private mode: not remembered */ }
    render();
    if (!paused) { tick(); }
  });
}
$("#refresh-now").addEventListener("click", () => { if (stopped) { window.location.reload(); } else { load().then(schedule); } });
document.addEventListener("visibilitychange", () => {
  if (document.hidden) { return; }
  if (world) { world.settle(); }
  if (features.auto_refresh && !paused && !stopped) { tick(); }
});
// How the visitor moves on a touch screen: tap to walk and drag to look, or two joysticks, one that
// walks and one that turns the view (the operator's phone, 2026-12-29). Chosen in the settings sheet
// or, the first time at eye level on a touch screen, in a one-line question; remembered on the device.
const stickPad = $("#stick"), lookPad = $("#look-stick"), moveAsk = $("#move-ask");
function makeStick(pad, push, glyph) {
  const ctx = pad.getContext("2d");
  let pointer = null, until = 0;
  // With a clear view a joystick at rest is a ring and its mark, and the office is seen through it. Its lines are double, light
  // beside dark, so that they stand out from any floor. Touched, it is what it always was.
  if (clearRule) { const fine = Math.min(window.devicePixelRatio || 1, 3); pad.width = pad.height = 132 * fine; ctx.scale(fine, fine); }
  const drawAtRest = () => {
    const style = getComputedStyle(body), tone = (name) => style.getPropertyValue(name).trim(), plain = Boolean(ways().contrast);
    ctx.clearRect(0, 0, 132, 132);
    ctx.beginPath(); ctx.arc(66, 66, 62, 0, Math.PI * 2);
    const ground = Math.max(clearRule.FILL[display.strength], steady() ? (plain ? 1 : 0.5) : 0);
    if (ground) { ctx.fillStyle = tone("--surface"); ctx.globalAlpha = ground; ctx.fill(); ctx.globalAlpha = 1; }
    ctx.lineCap = ctx.lineJoin = "round";
    (plain ? [[4, "--line"]] : [[6, "--stick-dark"], [2.5, "--stick-light"]]).forEach(([width, name]) => {
      ctx.lineWidth = width; ctx.strokeStyle = ctx.fillStyle = tone(name);
      ctx.beginPath(); ctx.arc(66, 66, 62, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath();
      if (glyph === "walk") {
        [[0, -1], [0, 1], [-1, 0], [1, 0]].forEach(([dx, dy]) => { ctx.moveTo(66 + dx * 17 + dy * 6, 66 + dy * 17 + dx * 6); ctx.lineTo(66 + dx * 24, 66 + dy * 24); ctx.lineTo(66 + dx * 17 - dy * 6, 66 + dy * 17 - dx * 6); });
        ctx.stroke();
      } else {
        ctx.ellipse(66, 66, 18, 10, 0, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.arc(66, 66, 3, 0, Math.PI * 2); ctx.stroke(); ctx.fill();
      }
    });
  };
  const drawIt = () => {
    if (clearRule && pointer === null && !push.x && !push.y && performance.now() >= until) { drawAtRest(); return; }
    const style = getComputedStyle(document.documentElement), tone = (name) => style.getPropertyValue(name).trim();
    ctx.clearRect(0, 0, 132, 132);
    ctx.beginPath(); ctx.arc(66, 66, 60, 0, Math.PI * 2);
    ctx.fillStyle = tone("--surface"); ctx.globalAlpha = 0.85; ctx.fill(); ctx.globalAlpha = 1;
    ctx.lineWidth = 2; ctx.strokeStyle = tone("--line"); ctx.stroke();
    ctx.beginPath(); ctx.arc(66 + push.x * 36, 66 + push.y * 36, 24, 0, Math.PI * 2);
    ctx.fillStyle = tone("--accent"); ctx.fill();
    // what it does, drawn on the knob: four arrows for walking, an eye for looking
    const x = 66 + push.x * 36, y = 66 + push.y * 36;
    ctx.fillStyle = ctx.strokeStyle = tone("--surface"); ctx.lineWidth = 2.5;
    if (glyph === "walk") {
      for (const [dx, dy] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) {
        ctx.beginPath(); ctx.moveTo(x + dx * 17, y + dy * 17); ctx.lineTo(x + dx * 8 + dy * 6, y + dy * 8 + dx * 6); ctx.lineTo(x + dx * 8 - dy * 6, y + dy * 8 - dx * 6); ctx.closePath(); ctx.fill();
      }
    } else {
      ctx.beginPath(); ctx.ellipse(x, y, 15, 9, 0, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
    }
  };
  const set = (event) => {
    const box = pad.getBoundingClientRect();
    const reach = 36 * box.width / 132;       // (the joystick is smaller on a phone held sideways)
    let x = (event.clientX - (box.left + box.width / 2)) / reach, y = (event.clientY - (box.top + box.height / 2)) / reach;
    const length = Math.hypot(x, y);
    if (length > 1) { x /= length; y /= length; }
    push.x = x; push.y = y; drawIt();
    if (world) { world.wake(); }
  };
  // The whole pad takes the finger, the word under the stick included (a thumb rests low). On an
  // iPhone a press held on text starts a selection and the system's menu, and the browser can cancel
  // the pointer in mid-hold (the operator's phone, 2026-12-29: the stick did not move). So nothing
  // here is left to the browser: the default of every start is prevented, the finger is followed by
  // touch events as well as pointer events, and whichever of them ends last puts the stick to rest.
  const area = pad.parentElement;
  let finger = null;
  const rest = () => {
    const held = pointer !== null || finger !== null;
    pointer = null; finger = null; push.x = push.y = 0;
    if (clearRule && held && !still()) { until = performance.now() + clearRule.STEP_BACK.joystick * 1000; window.setTimeout(drawIt, clearRule.STEP_BACK.joystick * 1000 + 10); } else { until = 0; }
    drawIt();
  };
  // The end of a touch may never be reported (a call, a notification, the page going to the
  // background in mid-hold). A stick must not stay pushed then: a finger that is no longer among the
  // touches on the screen is let go at the next touch anywhere, and a new first finger takes over.
  document.addEventListener("touchstart", (event) => {
    if (finger !== null && ![...event.touches].some((touch) => touch.identifier === finger && !touchOf(event))) { rest(); }
  }, { capture: true, passive: true });
  area.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    if (event.isPrimary) { finger = null; }
    pointer = event.pointerId;
    try { area.setPointerCapture(event.pointerId); } catch (error) { /* the push still follows while the finger is on the pad */ }
    set(event);
  });
  area.addEventListener("pointermove", (event) => { if (event.pointerId === pointer) { event.preventDefault(); set(event); } });
  const lifted = (event) => { if (event.pointerId !== pointer) { return; } if (finger === null) { rest(); } else { pointer = null; } };
  area.addEventListener("pointerup", lifted); area.addEventListener("pointercancel", lifted);
  const touchOf = (event) => [...event.changedTouches].find((touch) => touch.identifier === finger);
  area.addEventListener("touchstart", (event) => {
    event.preventDefault();
    if (finger === null) { finger = event.changedTouches[0].identifier; set(event.changedTouches[0]); }
  }, { passive: false });
  area.addEventListener("touchmove", (event) => { event.preventDefault(); const touch = touchOf(event); if (touch) { set(touch); } }, { passive: false });
  const touchOver = (event) => { if (touchOf(event)) { rest(); } };
  area.addEventListener("touchend", touchOver); area.addEventListener("touchcancel", touchOver);
  return { draw: drawIt, rest };
}
// Whoever needs a steady picture gets joysticks that are easy to see, and nothing that comes and goes.
const steady = () => ways().still || Boolean(ways().contrast) || ways().text >= 130 || lastKey > lastDown;
const walkStick = makeStick(stickPad, stick, "walk"), lookStick = makeStick(lookPad, look, "look");
// Whoever is away from the page is not holding a stick.
const letGo = () => { walkStick.rest(); lookStick.rest(); };
window.addEventListener("blur", letGo);
window.addEventListener("pagehide", letGo);
document.addEventListener("visibilitychange", () => { if (document.hidden) { letGo(); } });
// Nothing on the scene is text to select or a picture to save: no selection, no long-press menu.
[canvas, stickPad.closest(".pads"), $(".hud--top"), $(".hud--bottom")].forEach((part) => {
  part.addEventListener("selectstart", (event) => event.preventDefault());
  part.addEventListener("contextmenu", (event) => event.preventDefault());
});
// The joysticks stand in one flow with the buttons. Where the window has no room for all of it, the joysticks are the
// ones that wait, and a tap walks meanwhile: they never lie on a button or on a notice (accessibility review, F2).
// The buttons for zooming, moving the plan and turning are in the same flow: where there is little room they stand in
// one line, and in a window too low even for that they wait too (the keys and a tap do the same).
const viewBox = $("#view-buttons"), viewInMenu = $("#menu-turn");       // the second: the same buttons in the menu, while the first wait for want of room
const quickButton = $("#quick"), alertButton = $("#alert"), CONTROLS = { a11y: "#a11y-open", menu: "#menu-open", alert: "#alert", quick: "#quick", walk: "#stick", look: "#look-stick" };
let viewNow = null;       // what the rule said last
// Every control on the picture with its place. `seen`: only what is not hidden under an open sheet.
function controlBoxes(seen) {
  const parts = Object.entries(CONTROLS).map(([name, place]) => [name, $(place)]).concat(viewBox ? [...viewBox.querySelectorAll("[data-view]")].map((one) => ["view-" + one.getAttribute("data-view"), one]) : []);
  return parts.filter(([, part]) => part && part.getClientRects().length && (!seen || getComputedStyle(part).visibility !== "hidden")).map(([name, part]) => {
    const box = part.getBoundingClientRect();
    return { name, left: box.left, right: box.right, top: box.top, bottom: box.bottom };
  });
}
// The picture's own window: the page's, less the menu that stands beside it.
// (as long as the scene is not shown its canvas has no size; the menu may already stand beside it)
const stageWide = () => $("#stage").clientWidth || window.innerWidth, stageHigh = () => $("#stage").clientHeight || window.innerHeight;
const stageBox = () => $("#stage").getBoundingClientRect();
const onStage = (box) => { const stage = stageBox(); return box && { ...box, left: box.left - stage.left, right: box.right - stage.left }; };
// The rule of section 22: how much may lie on the picture, for this window, this text size and this way of moving.
// It is asked when one of those changes, never when its own answer moves something, so it cannot run in circles.
function clearView() {
  const room = $(".huds"), dock = $(".dock"), pads = stickPad.closest(".pads"), before = pads.hidden, had = document.activeElement;
  const mode = world ? world.viewMode() : "eye", sticks = stick.on && Boolean(world), buttons = Boolean(world) && !(sticks && (mode === "eye" || placing.open));       // (both joysticks are there while they are being moved)
  setAttr(dock, "data-mode", mode); setAttr(viewBox, "data-mode", mode);
  const at = (step) => {
    setAttr(room, "data-level", step);       // (not "data-step": the accessibility menu's buttons have that)
    dock.style.setProperty("--stick", clearRule.stickAt(step, clearRule.SIZES[display.size]) + "px");
    show(quickButton, Boolean(world) && step < 5); show(pads, sticks && step < clearRule.LAST); show(viewBox, buttons && step < clearRule.LAST);
    setAttr(viewBox, "data-line", step >= 2 ? "" : null);
    show(alertButton, false); placeSticks();
    return controlBoxes().map((box) => onStage({ ...box, moved: Boolean(movedTo(box.name)) }));
  };
  const alertAt = () => {
    if (!noticed.alert) { return null; }
    setText($("span", alertButton), "!"); setText($(".hud__word", alertButton), noticed.alert); setAttr(alertButton, "aria-label", noticed.alert); show(alertButton, true);
    return onStage(controlBoxes().find((box) => box.name === "alert"));
  };
  const stage = stageBox();
  setAttr(body, "data-hand", display.hand);
  // The quick button has its word on an upright phone, and in a low window until it was pressed once: its sign alone was taken for
  // "sign in" (M4). There a joystick may be one size smaller for it, once, never the button itself be gone.
  const wordless = () => { quickButton.removeAttribute("data-word"); return clearRule.choose(stage.width, stage.height, at, alertAt); };
  const upright = stage.height > stage.width && stage.width < clearRule.WIDE, wordy = upright || (stage.height < clearRule.LOW && !display.quick);
  viewNow = wordless();
  if (wordy && viewNow.step > 0 && viewNow.step < 5) {
    const plain = viewNow;
    quickButton.setAttribute("data-word", ""); viewNow = clearRule.choose(stage.width, stage.height, at, alertAt);
    if (upright ? viewNow.step >= 5 : viewNow.step > plain.step + 1 || viewNow.step >= 5 || (plain.alert === "box" && viewNow.alert !== "box")) { viewNow = wordless(); }
  }
  if (hidden) { show(pads, false); show(viewBox, false); }       // tapping, dragging and the keys go on
  show(alertButton, viewNow.alert === "box");
  if (!pads.hidden) { placeSticks(); } else { placeDemo(); }       // (now that it is known whether the alert is there)
  const waiting = stick.on && Boolean(world) && viewNow.step === clearRule.LAST;       // chosen, and there is no room for them: said where they are chosen, and once aloud
  if (waiting && $("#no-stick-room").hidden) { tell(t("stick_no_room")); }
  show($("#no-stick-room"), waiting);
  if (viewInMenu) { show(viewInMenu, Boolean(world) && viewNow.step === clearRule.LAST); }
  [$("#set-size"), $("#set-strength")].forEach((part) => show(part, stick.on));       // they are about the joysticks
  show($("#set-place"), stick.on && !waiting);
  const carries = viewNow.alert === "menu", count = $(".menu__count"), named = noticed.count ? t(noticed.count === 1 ? "menu_one" : "menu_n").replace("{n}", String(noticed.count)) : t("menu");
  setText(count, carries ? "!" : String(noticed.count)); show(count, carries || noticed.count);
  setAttr(moveButton, "data-alert", carries ? "" : null); setAttr(moveButton, "aria-label", hidden && !carries ? t("show_controls") : carries ? t("menu_alert").replace("{alert}", noticed.alert) : named);
  if (had && had !== body && [quickButton, alertButton, ...(viewBox ? viewBox.children : [])].includes(had) && !had.getClientRects().length) { moveButton.focus({ preventScroll: true }); }
  if (pads.hidden && !before) { letGo(); }
  if (!pads.hidden) { walkStick.draw(); lookStick.draw(); }
  if (world) { world.replan(); }
  if (world) { world.wake(); }
  if (placing.open && waiting) { placing.close(); }       // (the window has become too low for them: there is nothing left to move)
  if (placing.open) { stickMoved(true); }       // (the phone was turned meanwhile: another place)
}
// ---- the joysticks where the visitor wants them (22.4). A tap or a drag moves one only while #placing is open. ----
const placing = $("#placing"), PADS = { walk: stickPad.closest(".pad"), look: lookPad.closest(".pad") };
const turned = () => { const stage = stageBox(); return stage.height > stage.width ? "upright" : "sideways"; };
const movedTo = (name) => display && display.place[turned()] && display.place[turned()][name];
let ways2go = {};       // for each joystick: the way it can go, in px of the window
function placeSticks(mover) {       // `mover`: the one in somebody's hand; it gives way to the other, never the other to it
  const stage = stageBox(), edge = clearRule.PLACE.edge, names = Object.keys(PADS).sort((a, b) => (a === mover) - (b === mover));
  names.forEach((name) => PADS[name].style.removeProperty("translate"));
  const shown = names.filter((name) => PADS[name].getClientRects().length), home = {};
  shown.forEach((name) => { home[name] = PADS[name].getBoundingClientRect(); });
  ways2go = {};
  const others = controlBoxes().filter((box) => !(box.name in PADS)).concat(placing.open ? [$(".placing__bar").getBoundingClientRect()] : []), done = {};
  shown.forEach((name) => {
    const size = home[name].width, room = { left: stage.left + edge, right: stage.right - edge, top: edge, bottom: home[name].bottom }, to = movedTo(name);
    ways2go[name] = { left: room.left, top: room.top, across: Math.max(1, room.right - size - room.left), up: Math.max(1, room.bottom - size - room.top) };
    done[name] = home[name];
    if (!to) { return; }
    const other = shown.find((one) => one !== name), taken = others.concat(other && (done[other] || !movedTo(other)) ? [done[other] || home[other]] : []);
    const at = clearRule.nearest(room.left + to[0] * ways2go[name].across, room.top + (1 - to[1]) * ways2go[name].up, size, room, taken);
    if (at) { PADS[name].style.setProperty("translate", (at.left - home[name].left) + "px " + (at.top - home[name].top) + "px"); done[name] = PADS[name].getBoundingClientRect(); }
  });
  if (placing.open) { shown.forEach((name) => { const handle = $('[data-stick="' + name + '"]', placing); handle.style.setProperty("translate", done[name].left + "px " + done[name].top + "px"); handle.style.setProperty("--stick", done[name].width + "px"); }); }
  placeDemo();
}
// The word "Demo" beside whatever stands in its place, measured, for the letters may be wide: to a side, else over it, else not at all.
function placeDemo() {
  const word = $("#demo-sign"), stage = stageBox(), gap = clearRule.PLACE.gap;
  ["translate", "visibility"].forEach((name) => word.style.removeProperty(name));
  if (!word.getClientRects().length) { return; }
  const at = word.getBoundingClientRect(), others = controlBoxes(), on = (x, y) => (box) => at.left + x < box.right + gap && at.right + x > box.left - gap && at.top + y < box.bottom + gap && at.bottom + y > box.top - gap;
  const under = others.filter(on(0, 0)), sides = under.flatMap((box) => [box.right + gap - at.left, box.left - gap - at.right]).sort((a, b) => Math.abs(a) - Math.abs(b));
  const to = [[0, 0], ...sides.map((x) => [x, 0]), [0, Math.min(...under.map((box) => box.top)) - gap - at.bottom]].find(([x, y]) => at.left + x >= stage.left && at.right + x <= stage.right && at.top + y >= 0 && !others.some(on(x, y)));
  if (to) { word.style.setProperty("translate", to[0] + "px " + to[1] + "px"); } else { word.style.setProperty("visibility", "hidden"); }
}
// Where a joystick is now, as it is kept: how far from the left edge and from the bottom, each a share of its way.
function shareOf(name) {
  const box = PADS[name].getBoundingClientRect(), way = ways2go[name], share = (part) => Math.round(Math.max(0, Math.min(1, part)) * 1e4) / 1e4;
  return [share((box.left - way.left) / way.across), share(1 - (box.top - way.top) / way.up)];
}
// To this corner of the window (px), or the nearest free place. What is kept is where it came to stand, not what was wished.
function moveStick(name, left, top) {
  const way = ways2go[name], here = turned(), kept = display.place[here] || (display.place[here] = {}), part = (one) => Math.max(0, Math.min(1, one));
  if (!way) { return; }
  kept[name] = [part((left - way.left) / way.across), part(1 - (top - way.top) / way.up)];
  placeSticks(name); kept[name] = shareOf(name);
}
function stickMoved(quiet, name, sideways) {       // `sideways`: an arrow key moved it to a side, so that is what is said
  const [low, high] = ["lower", "higher"].map((way) => $('[data-place="' + way + '"]', placing)), shares = Object.keys(ways2go).map(shareOf);
  setAttr(low, "aria-disabled", String(shares.every((share) => share[1] <= 0.001)));
  if (!quiet) { keepDisplay(); }
  if (!quiet && shares.length) { setText($(".sheet__live", placing), t(sideways ? "place_side" : "place_height").replace("{n}", String(Math.round((name ? shareOf(name) : shares[0])[sideways ? 0 : 1] * 100)))); }
  setAttr(high, "aria-disabled", String(shares.every((share) => share[1] >= 0.999)));
  if (world) { world.wake(); }
}
function startPlacing() {
  letGo(); closeSheets(); placing.showModal(); clearView(); stickMoved(true); $("#placing-h").focus();
}
if (clearRule) {
  $("#place-sticks").addEventListener("click", startPlacing);
  placing.addEventListener("close", () => {
    setText($(".sheet__live", placing), ""); clearView();
  });
  let held = null;
  placing.addEventListener("close", () => { held = null; });
  placing.addEventListener("pointerdown", (event) => {
    if (held || event.button || !event.isPrimary || event.target.closest(".placing__bar")) { return; }
    const name = event.target.getAttribute("data-stick"), box = name && PADS[name].getBoundingClientRect();
    held = { name, id: event.pointerId, x: event.clientX, y: event.clientY, dx: name ? event.clientX - box.left : 0, dy: name ? event.clientY - box.top : 0 };
    if (name) { try { event.target.setPointerCapture(event.pointerId); } catch (error) { /* the finger is already gone */ } }
  });
  placing.addEventListener("pointermove", (event) => {
    if (held && held.name && event.pointerId === held.id) { moveStick(held.name, event.clientX - held.dx, event.clientY - held.dy); if (world) { world.wake(); } }
  });
  placing.addEventListener("pointerup", (event) => {
    if (!held || event.pointerId !== held.id) { return; }
    // A press on a free place brings a joystick there: the same as dragging, without a drag. In the left half that of the left
    // side, in the right half the other: "the nearer one" crossed to the other thumb (usability, N7).
    if (!held.name && Object.keys(ways2go).length && Math.hypot(event.clientX - held.x, event.clientY - held.y) < 12) {
      const stage = stageBox(), both = Object.keys(ways2go).map((one) => [one, PADS[one].getBoundingClientRect()]).sort(([, a], [, b]) => a.left - b.left);
      const [name, box] = both[event.clientX < (stage.left + stage.right) / 2 ? 0 : both.length - 1], size = box.width;
      moveStick(name, event.clientX - size / 2, event.clientY - size / 2);
    }
    const moved = held.name; held = null; stickMoved(false, moved);
  });
  placing.addEventListener("pointercancel", () => { if (held) { held = null; stickMoved(); } });
  placing.addEventListener("keydown", (event) => {
    const name = event.target.getAttribute("data-stick"), by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
    if (!name || !by) { return; }
    const box = PADS[name].getBoundingClientRect(), far = clearRule.PLACE.key;
    event.preventDefault(); moveStick(name, box.left + by[0] * far, box.top + by[1] * far); stickMoved(false, name, by[0] !== 0);
  });
  placing.addEventListener("click", (event) => {
    const button = event.target.closest("[data-place]"), what = button && button.getAttribute("data-place");
    if (!button || button.getAttribute("aria-disabled") === "true") { return; }
    if (what === "done") { placing.close(); return; }
    if (what === "bottom") { delete display.place[turned()]; placeSticks(); }
    else { Object.keys(ways2go).forEach((name) => { const box = PADS[name].getBoundingClientRect(); moveStick(name, box.left, box.top + (what === "higher" ? -1 : 1) * clearRule.PLACE.press * ways2go[name].up); }); }
    stickMoved();
  });
}
// ---- what the visitor sets, and the menu beside the picture ----
function setDisplay() { Object.keys(display).forEach((name) => settings.querySelectorAll('input[type="radio"][name="' + name + '"]').forEach((input) => { input.checked = input.value === display[name]; })); }
function hideAll(on) {
  if (hidden === on) { return; }
  hidden = on;
  if (on) { closeSheets(); }
  setAttr(body, "data-hidden", on ? "" : null); fitMenu(); clearView();
  if (on) { moveButton.focus({ preventScroll: true }); }
  else if (world) { window.requestAnimationFrame(() => { if (world) { world.wake(); } }); }       // (once more when the page has its new layout: in WebKit the names came back only with the next movement)
}
// In a wide window the menu may stand open: not over the picture but beside it, and the scene is drawn in what is left.
const wideEnough = () => window.innerWidth >= clearRule.BESIDE.width && window.innerHeight >= clearRule.BESIDE.height;
function fitMenu() {
  const wanted = wideEnough() && display.beside && !hidden, stands = settings.open && beside(settings);
  setAttr(moveButton, "aria-expanded", wideEnough() ? String(wanted) : null); setAttr(moveButton, "aria-haspopup", wideEnough() ? null : "dialog");
  if (wanted === stands || (wanted && settings.open)) { return; }
  // (`open` is set by hand: show() would take the focus)
  if (wanted) { setAttr(settings, "data-beside", ""); settings.setAttribute("open", ""); } else { settings.removeAttribute("open"); setAttr(settings, "data-beside", null); }
  window.dispatchEvent(new Event("resize")); clearView();       // the scene has another size now
}
function standOpen(on) { display.beside = on; keepDisplay(); fitMenu(); (on ? $("#menu-h") : moveButton).focus({ preventScroll: true }); }
function openNotices(on) { setAttr($("#notices"), "data-open", on ? "" : null); setAttr($("#notices-open"), "aria-expanded", String(on)); }
function openMenu(from) {
  openNotices(from === alertButton);       // (whoever pressed the alert came to read it)
  if (hidden) { hideAll(false); if (from === moveButton) { return; } }
  hintDone();
  if (!wideEnough()) { openSheet(settings, from); } else { standOpen(from === alertButton || !(settings.open && beside(settings))); }
  settings.scrollTop = 0;       // always from its top: "!" opened it where it was last read, and the message was out of sight (usability, N1)
}
// Whoever comes in for the first time on a touch screen is told once how to walk, until the first walk or the menu.
const hint = $("#walk-hint");
function walkHint(atEyeLevel) {
  const before = hint.hidden;
  show(hint, atEyeLevel && touchScreen && !asked && !display.walked && !stick.on && !hidden);
  if (before && !hint.hidden && world) { world.wake(); }       // the names of this frame were placed before it was there
}
function hintDone() { if (hint.hidden) { return; } display.walked = true; keepDisplay(); show(hint, false); }
// While the visitor walks the quick button steps back (section 22.5). Not for whoever needs a steady picture, and not while it has the focus.
let walkingFor = 0, stayUntilStill = false, returned = false;
let quickByKey = false;       // whoever came to the quick button by keyboard still sees it; a finger leaves the focus on it too, and that is no reason to stay
if (clearRule) { quickButton.addEventListener("focus", () => { quickByKey = document.documentElement.getAttribute("data-by") !== "finger"; }); document.addEventListener("keydown", () => { quickByKey = document.activeElement === quickButton; }); }
function stepBack(on) { setAttr(body, "data-walking", on ? "" : null); }
function walks(on, dt) {
  if (!on) { walkingFor = 0; stayUntilStill = false; stepBack(false); return; }
  walkingFor += dt;
  stepBack(walkingFor >= clearRule.STEP_BACK.after && !stayUntilStill && !steady() && !(quickByKey && document.activeElement === quickButton));
}
function fitSticks() {
  if (clearRule) { clearView(); return; }
  const pads = stickPad.closest(".pads"), room = $(".huds");
  const before = pads.hidden, over = () => $(".dock").getBoundingClientRect().bottom > room.getBoundingClientRect().bottom + 1;
  const at = room.scrollTop; setAttr(room, "data-scroll", null);
  show(pads, stick.on && Boolean(world));
  const mode = world ? world.viewMode() : "";
  if (viewBox) { setAttr(viewBox, "data-mode", mode); setAttr(viewBox, "data-line", null); show(viewBox, Boolean(world) && !(stick.on && mode === "eye")); }
  if (viewBox && !viewBox.hidden && over()) { setAttr(viewBox, "data-line", ""); }
  if (!pads.hidden && over()) { show(pads, false); if (viewBox && mode === "eye") { show(viewBox, true); } }
  if (viewBox && !viewBox.hidden && over()) { show(viewBox, false); }
  // In a window too low for all that (400% zoom, or a notice open with large text) the buttons scroll. Looked at last, and always.
  if (room.scrollHeight > room.clientHeight + 1) { setAttr(room, "data-scroll", ""); room.scrollTop = at; }
  if (pads.hidden && !before) { letGo(); }
  if (world) { world.wake(); }       // the labels keep clear of where the buttons are now
}
// The buttons on the scene grow with the text, as long as the scene keeps 40% of the height free of them.
function fitButtons() {
  if (clearRule) { return; }
  const room = $(".huds"), sizes = window.officeA11y ? window.officeA11y.sizes : [100], wanted = ways().text;
  room.style.removeProperty("--hud"); setAttr(room, "data-tight", null);
  // (the notices somebody has opened are not counted: they lie on the scene until they are closed, and would make themselves smaller)
  const opened = () => ($("#notices").open ? $("#banners").offsetHeight : 0);
  const fits = () => $(".hud--top").offsetHeight - opened() + $(".hud--bottom").offsetHeight <= 0.6 * window.innerHeight;
  for (let i = sizes.indexOf(wanted); i > 0; i--) {
    room.style.setProperty("--hud", String(sizes[i] / wanted));
    if (fits()) { return; }
    room.style.setProperty("--hud", String(sizes[i - 1] / wanted));
  }
  if (ways().spacing && !fits()) { setAttr(room, "data-tight", ""); }       // on the smallest screens the spacing gives way too, on the scene only
}
const sticksShown = () => stick.on && !stickPad.closest(".pads").hidden;
const rows = new ResizeObserver(() => { window.requestAnimationFrame(() => { fitButtons(); fitSticks(); }); });
if (!clearRule) { [".hud--top", ".hud--bottom"].forEach((row) => rows.observe($(row))); }       // (in the next frame: what it changes may change the row again)
// (A phone's browser moves its bar while the visitor walks: a new height counts when it has stood still for 0.3 s.)
let widthBefore = window.innerWidth, settling = null;
window.addEventListener("resize", () => {
  window.clearTimeout(settling);
  if (clearRule && window.innerWidth === widthBefore) { settling = window.setTimeout(fitSticks, 300); return; }
  widthBefore = window.innerWidth; fitButtons(); fitSticks();
});
fitButtons();
if (clearRule) {
  noticesChanged = clearView; setDisplay(); fitMenu(); clearView();
  window.addEventListener("resize", fitMenu);
  if (document.fonts && document.fonts.addEventListener) { document.fonts.addEventListener("loadingdone", clearView); }       // letters that came late are wider or narrower
  settings.addEventListener("change", (event) => {
    if (event.target.type !== "radio" || !(event.target.name in clearRule.clean({}))) { return; }
    display[event.target.name] = event.target.value;
    if (event.target.name === "hand") { Object.values(display.place).forEach((at) => { [at.walk, at.look] = [at.look, at.walk]; ["walk", "look"].forEach((name) => { if (!at[name]) { delete at[name]; } }); }); }       // the joysticks change places
    keepDisplay(); clearView();
  });
  $("#display-reset").addEventListener("click", () => {
    display = clearRule.clean({ beside: display.beside, walked: display.walked, quick: display.quick });
    try { [DISPLAY_KEY, MOVE_KEY, DRAG_KEY].forEach((key) => window.localStorage.removeItem(key)); } catch (error) { /* nothing was kept */ }
    keepDisplay(); setDisplay(); drag.invert = false; $("#drag-invert").checked = false; setMove("tap", false); fitMenu(); tell(t("display_was_reset"));
  });
  $("#notices-open").addEventListener("click", () => openNotices(!$("#notices").hasAttribute("data-open")));
  // Beside a wide picture the menu is no dialog, so nobody else closes it by Escape. Only from inside it, or from its button.
  document.addEventListener("keydown", (event) => { if (event.key === "Escape" && !hidden && settings.open && beside(settings) && (settings.contains(document.activeElement) || document.activeElement === moveButton)) { standOpen(false); } });
  $("#hide-all").addEventListener("click", () => hideAll(true));
  $("[data-fold]", settings).addEventListener("click", () => standOpen(false));
  // Any key brings everything back; the key that would press the button does only that.
  document.addEventListener("keydown", (event) => { if (!hidden) { return; } hideAll(false); if (event.key === "Enter" || event.key === " ") { event.preventDefault(); event.stopPropagation(); } }, true);
  // A touch at the top of the screen, or on the quick button's place, brings back what stepped back, and does nothing else there.
  document.addEventListener("pointerdown", (event) => {
    returned = body.hasAttribute("data-walking") && event.clientY < hudTop.getBoundingClientRect().bottom;
    if (returned) { stayUntilStill = true; stepBack(false); }
  }, true);
  document.addEventListener("click", (event) => { if (returned && event.target.closest && event.target.closest("#quick")) { event.preventDefault(); event.stopPropagation(); } returned = false; }, true);
  let steadyBefore = steady();
  ["keydown", "pointerdown"].forEach((kind) => document.addEventListener(kind, () => { if (steady() !== steadyBefore) { steadyBefore = steady(); walkStick.draw(); lookStick.draw(); } }));
}
function setMove(mode, remember) {
  stick.on = mode === "stick"; stick.x = stick.y = look.x = look.y = 0;
  document.querySelectorAll('input[name="move"]').forEach((input) => { input.checked = input.value === (stick.on ? "stick" : "tap"); });
  if (remember) { asked = true; show(moveAsk, false); }       // first, so that the room for the joysticks is measured without the question
  fitSticks();
  setText($("#move-now"), stick.on ? t("move_stick") : t("move_tap"));
  if (stick.on) { walkStick.draw(); lookStick.draw(); }
  if (world) { world.stop(); }
  if (remember) {
    try { window.localStorage.setItem(MOVE_KEY, stick.on ? "stick" : "tap"); } catch (error) { /* not remembered */ }
  }
}
// The question is put once: on a touch screen, the first time the visitor stands at eye level, and
// only while no choice is remembered. It is one line above the bottom buttons, not a sheet.
const touchScreen = window.matchMedia("(pointer: coarse)").matches || navigator.maxTouchPoints > 0;
function askHowToMove(atEyeLevel) { show(moveAsk, touchScreen && !asked && atEyeLevel && Boolean(world)); }
if (moveAsk) { moveAsk.addEventListener("click", (event) => { const choice = event.target.closest("[data-move]"); if (choice) { setMove(choice.getAttribute("data-move"), true); } }); }
$("#move-setting").addEventListener("change", (event) => { if (event.target.name === "move") { setMove(event.target.value, true); } });
const dragBox = $("#drag-invert");
dragBox.checked = drag.invert;
dragBox.addEventListener("change", () => {
  drag.invert = dragBox.checked;
  try { if (drag.invert) { window.localStorage.setItem(DRAG_KEY, "invert"); } else { window.localStorage.removeItem(DRAG_KEY); } } catch (error) { /* not remembered */ }
});

const hudTop = $(".hud--top"), hudBottom = $(".hud--bottom");
// A press on a control must act, once. Right after a quick drag on the scene a touch screen can
// swallow the click of the next tap (the browser takes the tap as "stop the fling"): the finger goes
// down and up on the button and nothing happens. So a finger that goes down and up on the same
// control, without moving, is a press: if the browser's own click has not come 150 ms later, it is
// sent here, and a late one for the same press is dropped.
const CONTROL = "button, a[href], summary, input, label";
let pressing = null, repaired = null, sceneDown = 0;
document.addEventListener("pointerdown", (event) => {
  const control = event.pointerType === "touch" && event.target.closest ? event.target.closest(CONTROL) : null;
  pressing = control ? { id: event.pointerId, control, x: event.clientX, y: event.clientY } : null;
  sceneDown = event.target === canvas ? performance.now() : 0;
}, true);
document.addEventListener("pointerup", (event) => {
  const press = pressing; pressing = null;
  if (!press || press.id !== event.pointerId || Math.hypot(event.clientX - press.x, event.clientY - press.y) > 12) { return; }
  if (!event.target.closest || event.target.closest(CONTROL) !== press.control) { return; }
  press.timer = window.setTimeout(() => {
    repaired = { control: press.control, at: performance.now() };
    press.control.click();
  }, 150);
  press.clicked = () => window.clearTimeout(press.timer);
  pressing = null; lastTouchPress = press;
}, true);
let lastTouchPress = null;
document.addEventListener("click", (event) => {
  // A tap on the scene can open a sheet under the finger; the click the touch sends afterwards then
  // lands on whatever part of that sheet is there (its close button, a row). A click belongs to
  // the scene when the finger went down on the scene: it never presses anything else.
  if (event.isTrusted && sceneDown && performance.now() - sceneDown < 1500 && event.target !== canvas) { sceneDown = 0; event.preventDefault(); event.stopPropagation(); return; }
  const control = event.target.closest ? event.target.closest(CONTROL) : null;
  if (event.isTrusted && lastTouchPress && control === lastTouchPress.control) { lastTouchPress.clicked(); lastTouchPress = null; }       // the browser's own click came: nothing to repair
  if (event.isTrusted && repaired && control === repaired.control && performance.now() - repaired.at < 700) { event.preventDefault(); event.stopPropagation(); repaired = null; }
}, true);
// A press acts once. A second click that a touch screen may send for the same press (within 0.4 s)
// would toggle straight back: out of the room again, or up again.
let lastPress = 0;
const once = (act) => (event) => { if ((lastPress && event.timeStamp - lastPress < 400) || (world && world.gliding())) { return; } lastPress = event.timeStamp; act(event); };
moveButton.addEventListener("click", () => { if (clearRule) { openMenu(moveButton); } else { openSheet(settings, moveButton); } });
const changeView = once(() => { if (world) { closeSheets(); if (world.above()) { world.enter(); } else { world.toOverview(false); } } });
viewButton.addEventListener("click", changeView);
if (quickButton) { quickButton.addEventListener("click", changeView); quickButton.addEventListener("click", () => { if (!display.quick && window.innerHeight < clearRule.LOW) { display.quick = true; keepDisplay(); clearView(); } }); alertButton.addEventListener("click", () => openMenu(alertButton)); }
if ($("#menu-a11y")) { $("#menu-a11y").addEventListener("click", () => $("#a11y-open").click()); }       // (as its own button does: the menu gives way to it)
ceoButton.addEventListener("click", once(() => {
  if (world && world.inCeoRoom()) { closeSheets(); world.leaveCeoRoom(); return; }
  if (clearRule && built) { closeSheets(); }       // (the menu that the button stands in)
  if (world) { world.goToCeoRoom(); }
  if (!built) { openSheet(panel, home); }       // (the screen of the new look says what the list says; the list has a button of its own there)
}));
const everyoneButton = $("#everyone");
if (everyoneButton) { everyoneButton.addEventListener("click", () => openSheet(panel, clearRule ? home : everyoneButton)); }
if ($("#show")) { $("#show").addEventListener("change", (event) => setShow(event.target.value));
  // (WebKit brings the small circle into sight, not the words round it: in a low window with large text they were under the foot)
  $("#show").addEventListener("focusin", (event) => event.target.closest("label").scrollIntoView({ block: "nearest", inline: "nearest" })); }

document.addEventListener("a11y:change", () => {
  fitButtons(); fitSticks(); countBelow();
  if (stick.on) { walkStick.draw(); lookStick.draw(); }
  if (world) { world.restyle(); }
});
if (viewBox) { viewBox.addEventListener("click", (event) => { const button = event.target.closest("[data-view]"); if (button && world && button.getAttribute("aria-disabled") !== "true") { world.press(button.getAttribute("data-view")); } }); }
if (viewInMenu) { viewInMenu.addEventListener("click", (event) => { const button = event.target.closest("[data-turn]"); if (button && world && button.getAttribute("aria-disabled") !== "true") { world.press(button.getAttribute("data-turn")); } }); }

// ---- the scene ------------------------------------------------------------------------------------
function no3d(why, error) {
  if (error) { console.error("office: " + why, error); }
  show($("#skeleton"), false); $("#skeleton").replaceChildren();       // (its words too: without office.css "hidden" may not be enough)
  if (S.live_no_3d) { tell(S.live_no_3d); }
  show(canvas, false); show($("#no-3d"), true); show(ceoButton, false);
  show(viewButton, false); show(moveButton, Boolean(clearRule)); ["#menu-move", "#menu-names", "#menu-show", "#display-reset"].forEach((part) => show($(part), false)); show(stickPad.closest(".pads"), false); show(viewBox, false); show(moveAsk, false);
  world = null;
  if (clearRule) { clearView(); }
}

// At eye level the view looks a little down; on an upright window, which shows far more above the walls than it needs, further.
const eyePitch = (upright) => (built && upright ? -15 * Math.PI / 180 : START.pitch);

function buildWorld(THREE, newLook) {       // `newLook`: the module office-look.js when the new look is switched on, otherwise null
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: window.devicePixelRatio < 2, powerPreference: "low-power" });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  // How many pixels of the picture stand for one of the page. The canvas always has as many as the screen, three at most, and whoever stands
  // still sees all of them. Only where the way is really slow is the picture smaller while the view moves (`paint`).
  const PIXELS = 4.5e6;       // of the whole picture, above two for one: a large screen would need too much memory
  const fullRatio = (width, height) => { const own = Math.min(window.devicePixelRatio || 1, 3); return own <= 2 ? own : Math.max(2, Math.min(own, Math.sqrt(PIXELS / (width * height)))); };
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 80);
  camera.rotation.order = "YXZ";
  const visitor = { ...START };       // replaced by the view from above as soon as the figures are in place
  const keys = new Set();
  let colors = {}, statics = null, furniture = null, wall = null, labels = [];
  let figures = new Map(), figureMaterial = null, geometries = null;
  let freshFrames = 0;       // how many pictures more follow a resting one (`invalidate`)
  let frame = 0, lastTime = 0, firstFrame = true, glide = null, glideEnded = -1e6, walkTo = null, remembered = null;
  let guest = null;       // whom the visitor was just taken to, and where from: named before anybody else while standing there
  let lost = false, restored = 0;
  let viewWidth = 1, keyboardFocus = false, focusId = null, lastInfo = { triangles: 0, calls: 0, ms: 0 };
  let fontName = "";       // read once, and again after a choice in the menu (restyle)
  const TEXT_FONT = () => (fontName = fontName || getComputedStyle(document.documentElement).getPropertyValue("--font").trim() || "sans-serif");

  // Everything written on a canvas follows the menu too: its size, the font and its weight, and the space between
  // letters and words. `scale`: how much larger; from 130% on the pictures themselves are larger, not stretched.
  const scale = () => ways().text / 100, sharp = () => (scale() >= 1.3 || (window.devicePixelRatio || 1) > 2 ? 2 : 1);
  const SPACES = "letterSpacing" in CanvasRenderingContext2D.prototype;
  function setFont(ctx, weight, px) {
    const wide = ways().spacing;
    ctx.font = (weight < 600 && ways().font ? 500 : weight) + " " + px + "px " + TEXT_FONT();
    if (SPACES) { ctx.letterSpacing = wide ? px * 0.12 + "px" : "0px"; ctx.wordSpacing = wide ? px * 0.16 + "px" : "0px"; }
  }
  // Where the canvas cannot space a text (older Safari), the words at least stand further apart.
  const spaced = (text) => (ways().spacing && !SPACES ? text.replace(/ /g, " \u2009\u200A") : text);
  const measure = (ctx, text) => ctx.measureText(spaced(text)).width;
  // How thick an outline is, in the page's pixels: what can be pressed stands out when the menu says so.
  const edge = (usual) => (ways().links ? 3 : (ways().contrast ? 2 : usual));
  const edgeTone = (usual) => (ways().links ? colors.accent.css : usual);

  // Colours come from the page's own tokens, as sRGB, so the canvas matches the page.
  function readColors() {
    const style = getComputedStyle(body);
    ["bg", "surface", "text", "muted", "hair", "line", "accent", "late", "block", "block-bg", "jacket", "emblem",
      "scene-floor", "scene-wall", "scene-desk", "scene-chair",
      "dept-0", "dept-1", "dept-2", "dept-3", "dept-4", "dept-5", "dept-6", "dept-7", "dept-8"].concat(newLook ? newLook.COLORS.concat(newWall.WALL_COLORS) : []).forEach((name) => {
      const css = style.getPropertyValue("--" + name).trim() || "#888888";
      colors[name] = { css, three: new THREE.Color().setStyle(css.slice(0, 7)) };       // (a token with an opacity: its colour alone)
    });
  }

  // Several simple shapes as one mesh, each with its own flat colour (no add-on is used for this).
  function merged(pieces) {
    const position = [], normal = [], color = [];
    pieces.forEach(([geometry, tint]) => {
      const flat = geometry.index ? geometry.toNonIndexed() : geometry;
      position.push(...flat.attributes.position.array); normal.push(...flat.attributes.normal.array);
      for (let i = 0; i < flat.attributes.position.count; i++) { color.push(tint.r, tint.g, tint.b); }
      if (flat !== geometry) { flat.dispose(); }
      geometry.dispose();
    });
    const out = new THREE.BufferGeometry();
    out.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    out.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    out.setAttribute("color", new THREE.Float32BufferAttribute(color, 3));
    return out;
  }
  const box = (x0, x1, y0, y1, z0, z1) => new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);

  // Walls with their door gaps; the same rectangles are what the visitor cannot walk through.
  const WALLS = [
    [0, 30, -0.1, 0.1], [-0.1, 0.1, 0, 24], [29.9, 30.1, 0, 24], [0, 14.2, 23.9, 24.1], [15.8, 30, 23.9, 24.1],
    [0, 3.2, 5.9, 6.1], [4.8, 14.2, 5.9, 6.1], [15.8, 25.2, 5.9, 6.1], [26.8, 30, 5.9, 6.1], [7.9, 8.1, 0, 6], [21.9, 22.1, 0, 6],
  ];
  const FIXED = [[3.3, 4.7, 2.2, 2.9], [22.5, 29.5, 0.2, 0.8]];     // the CEO desk and the counter
  let solids = [], rounds = [], drawnStatic = [];       // what stops the visitor: rectangles, and circles (x, z, radius)

  function canvasTexture(width, height) {
    const picture = document.createElement("canvas");
    picture.width = width; picture.height = height;
    const texture = new THREE.CanvasTexture(picture);
    texture.colorSpace = THREE.SRGBColorSpace; texture.generateMipmaps = false;
    texture.minFilter = THREE.LinearFilter; texture.magFilter = THREE.LinearFilter;
    return { picture, texture, ctx: picture.getContext("2d") };
  }
  const ROOM_WIDTH = built ? built.width : 30, ROOM_DEPTH = 24, EAST = ROOM_WIDTH - 0.3;       // EAST: how far a visitor can stand
  let look3d = null, crowdOfParts = null;       // the new look, and its figures by part
  // `start`: where a line of the page starts, its right edge in Hebrew, its left in English. `whole`: the text this is one line of; its direction is that of all its lines.
  function drawLine(ctx, text, start, y, whole) {
    ctx.direction = directionOf(whole || text);
    ctx.textAlign = RTL ? "right" : "left";
    ctx.fillText(spaced(text), start, y);
  }
  // A room's or a department's name on an upright sign that always faces the visitor, so it reads
  // from eye height and from above alike.
  // `area`: the floor of its room or department (x0, x1, z0, z1); `over`: where it stands over a room seen from above, not at its door.
  function sign(name, x, z, room, goal, area, over) {
    const people = room ? plan.rooms[room] : 0, text = people ? fill(fill(t("office_room_count"), "room", name), "n", people) : name;
    const { texture, ctx } = canvasTexture(512, 128);
    ctx.beginPath(); ctx.roundRect(5, 5, 502, 118, look3d ? look3d.signs.corner : 14);       // a border wide enough to stay whole when the sign is 18 px high
    ctx.fillStyle = (look3d ? colors[look3d.signs.back] : colors.surface).css; ctx.fill();
    if (!look3d || ways().links) { ctx.lineWidth = Math.max(9, edge(0) * 16 / 3 / scale() * 1.4); ctx.strokeStyle = edgeTone(colors.line.css); ctx.stroke(); }
    ctx.fillStyle = (look3d ? colors[look3d.signs.ink] : colors.text).css; setFont(ctx, 600, 60); ctx.textBaseline = "middle"; ctx.textAlign = "center";
    ctx.direction = directionOf(text);
    ctx.fillText(spaced(text), 256, 68, 472);
    const mesh = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, depthTest: false }));
    mesh.center.set(0.5, 0); mesh.scale.set(2.6, 0.65, 1); mesh.position.set(x, 1.3, z); mesh.home = mesh.position.clone(); mesh.over = clearRule && over ? new THREE.Vector3(over.x, 1.3, over.z) : null; mesh.area = area || null; mesh.renderOrder = 5; mesh.text = text; mesh.named = name; mesh.room = room || ""; mesh.goal = goal;       // 1.3: just over the walls (1.2 m), not in the air above them
    scene.add(mesh); labels.push(mesh);
  }
  function disposeMesh(mesh) {
    scene.remove(mesh);
    if (mesh.geometry) { mesh.geometry.dispose(); }
    if (mesh.material) { if (mesh.material.map) { mesh.material.map.dispose(); } mesh.material.dispose(); }
  }

  const made = { scene: 0, words: 0, furniture: 0 };       // how often the whole scene and the furniture were built, and how often only its words were written again (for the tests)
  function buildStatics() {
    made.scene += 1;
    if (statics) { statics.forEach(disposeMesh); }
    scene.background = colors.bg.three;
    if (look3d) { statics = look3d.ground(); drawnStatic = []; statics.forEach((item) => scene.add(item)); return; }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 24).rotateX(-Math.PI / 2).translate(15, 0, 12),
      new THREE.MeshBasicMaterial({ color: colors["scene-floor"].three }));
    const wallTone = colors["scene-wall"].three, deskTone = colors["scene-desk"].three;
    const pieces = WALLS.map(([x0, x1, z0, z1]) => [box(x0, x1, 0, 1.2, z0, z1), wallTone]);
    pieces.push([box(0, 8, 1.2, 2.6, -0.1, 0.1), wallTone]);                          // the screen wall's upper part
    pieces.push([box(3.3, 4.7, 0, 0.75, 2.2, 2.9), deskTone]);                        // CEO desk
    pieces.push([box(22.5, 29.5, 0, 0.9, 0.2, 0.8), deskTone]);                       // counter
    pieces.push([box(11, 19, 0.5, 1.15, 0.1, 0.14), colors.line.three]);              // the hall's plain board
    drawnStatic = pieces.map(([geometry]) => { geometry.computeBoundingBox(); const b = geometry.boundingBox; return b.min.y < 1 ? [b.min.x, b.max.x, b.min.z, b.max.z] : null; }).filter(Boolean);
    const shell = new THREE.Mesh(merged(pieces), new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true }));
    const hemisphere = new THREE.HemisphereLight(0xffffff, 0xcfcfcf, 2.3);
    const sun = new THREE.DirectionalLight(0xffffff, 0.8);
    sun.position.set(8, 20, 14);
    statics = [floor, shell, hemisphere, sun];
    statics.forEach((item) => scene.add(item));
  }

  // Desks, monitors, chairs and dividers: one instanced mesh (one draw call) each, rebuilt when the desks change.
  function furnitureMeshes() {       // today's look
    const n = Math.max(1, plan.desks.length), dummy = new THREE.Object3D();
    const lambert = () => new THREE.MeshLambertMaterial({ flatShading: true });
    const make = (geometry, count) => { const mesh = new THREE.InstancedMesh(geometry, lambert(), count); mesh.count = 0; return mesh; };
    const tops = make(new THREE.BoxGeometry(1.4, 0.05, 0.7), n), legs = make(new THREE.BoxGeometry(1.3, 0.72, 0.05), n);
    const monitors = make(new THREE.BoxGeometry(0.5, 0.32, 0.04), n), seats = make(new THREE.BoxGeometry(0.45, 0.06, 0.45), n);
    const backs = make(new THREE.BoxGeometry(0.45, 0.45, 0.05), n), dividers = make(new THREE.BoxGeometry(0.1, 0.9, 2.6), Math.max(1, plan.zones.length * 2));
    const put = (mesh, index, x, y, z, tint) => {
      dummy.position.set(x, y, z); dummy.updateMatrix(); mesh.setMatrixAt(index, dummy.matrix); mesh.setColorAt(index, tint); mesh.count = index + 1;
    };
    plan.desks.forEach((desk, i) => {
      const away = desk.row === 0 ? -1 : 1;       // from the desk toward the chair
      put(tops, i, desk.x, 0.75, desk.desk, colors["scene-desk"].three);
      put(legs, i, desk.x, 0.36, desk.desk - away * 0.3, colors["scene-desk"].three);
      put(monitors, i, desk.x, 0.94, desk.desk - away * 0.15, desk.lit ? colors.accent.three : colors.line.three);
      put(seats, i, desk.x, 0.44, desk.seat, colors["scene-chair"].three);
      put(backs, i, desk.x, 0.665, desk.seat + away * 0.2, colors["scene-chair"].three);
    });
    plan.zones.forEach((zone, i) => {
      const X = zone.cell[0] * 10, Z = 8 + zone.cell[1] * 5;
      put(dividers, i * 2, X + 1, 0.45, Z + 2.5, colors["scene-wall"].three); put(dividers, i * 2 + 1, X + 9, 0.45, Z + 2.5, colors["scene-wall"].three);
    });
    const meshes = [tops, legs, monitors, seats, backs, dividers];
    meshes.forEach((mesh) => { mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) { mesh.instanceColor.needsUpdate = true; } });
    return meshes;
  }
  let furnitureKey = "", litKey = "", signsKey = "";
  // In the new look the furniture is large, so who is at work and how many are in a room build none of it again: they light a
  // screen, and write the signs.
  function buildFurniture() {
    const work = JSON.stringify([plan.desks.map((d) => d.lit), plan.vp && plan.vp.lit]), count = JSON.stringify(plan.rooms);
    const key = JSON.stringify([plan.desks.map((d) => [look3d ? d.dept : d.id, d.x, d.seat]), plan.zones, plan.vp && plan.vp.dept, look3d ? "" : [work, count]]);
    if (key === furnitureKey) {
      if (look3d && work !== litKey) { look3d.relight(plan); }
      if (look3d && count !== signsKey) { hangSigns(); }
      litKey = work; signsKey = count;
      return;
    }
    litKey = work; signsKey = count;
    furnitureKey = key; made.furniture += 1;
    if (furniture) { furniture.forEach(disposeMesh); }
    if (look3d) { furniture = look3d.furniture(plan); } else { furniture = furnitureMeshes(); }
    furniture.forEach((mesh) => scene.add(mesh));
    // What stops the visitor is exactly what is drawn: each desk, each chair, each divider. (It used
    // to be one box over a department's whole block, 8 m by 2.6 m, however few desks stood in it:
    // open floor that could not be walked on. Found on the operator's phone, 2026-12-29.)
    reach = null;
    if (look3d) {
      solids = furniture[0].rects; rounds = furniture[0].rounds;
      hangSigns();
      return;
    }
    solids = WALLS.concat(FIXED); rounds = [];
    plan.desks.forEach((desk) => {
      const away = desk.row === 0 ? -1 : 1, back = desk.seat + away * 0.225;
      solids.push([desk.x - 0.7, desk.x + 0.7, desk.desk - 0.35, desk.desk + 0.35]);
      solids.push([desk.x - 0.225, desk.x + 0.225, Math.min(desk.seat - away * 0.225, back), Math.max(desk.seat - away * 0.225, back)]);
    });
    plan.zones.forEach((zone) => {
      const X = zone.cell[0] * 10, Z = 8 + zone.cell[1] * 5;
      solids.push([X + 0.95, X + 1.05, Z + 1.2, Z + 3.8], [X + 8.95, X + 9.05, Z + 1.2, Z + 3.8]);
    });
    hangSigns();
  }
  const areaOf = (zone) => [zone.cell[0] * 10, zone.cell[0] * 10 + 10, 8 + zone.cell[1] * 5, 13 + zone.cell[1] * 5];
  function hangSigns() {
    labels.forEach(disposeMesh); labels = [];
    if (look3d) {
      plan.zones.forEach((zone) => sign(zone.name, zone.cell[0] * 10 + 5, 8 + zone.cell[1] * 5 + (zone.half === undefined ? 2.5 : 1.9 + 1.2 * zone.half), "", null, areaOf(zone)));
      built.signs.forEach((one) => sign(t(one.text), one.x, one.z, one.room, one.goal, one.area, one.over));
      return;
    }
    plan.zones.forEach((zone) => sign(zone.name, zone.cell[0] * 10 + 5, 8 + zone.cell[1] * 5 + 2.5, "", null, areaOf(zone)));
    sign(t("office_ceo_go"), DOORS.ceo, 6);
    Object.keys(SPOTS).forEach((room) => sign(t("office_room_" + room), DOORS[room], 6, room));
  }

  // The CEO room's screen wall: one picture, redrawn only when what it shows changes.
  let wallKey = "", wallFrom = -1;       // `wallFrom`: with "All", the first person of the page of everybody; -1: the overview
  // With larger text there are fewer and larger tiles; the list beside the wall has everybody.
  const wallGrid = () => (scale() > 1 ? { cols: 5, rows: 4, k: 1.45 } : { cols: 7, rows: 6, k: 1 });
  // What the new wall needs from here: the words, and the ways to write on a canvas.
  function wallWords(nowMs) {
    return {
      say: { t, fill, countText, lateText, stateWord, number: (n) => numberFormat.format(n), range: (a, b, n) => rangeText(a, b, n), time: parse, clock: (iso) => clock(parse(iso), nowMs), finish: (task) => finishText(task, nowMs), count: (name, n) => (n === 1 && t(name + "_one") !== name + "_one" ? t(name + "_one") : fill(t(name), "n", numberFormat.format(n))) },
      pen: { setFont, measure, wrap, drawLine: (ctx, text, start, y, whole) => { wall.words.push([text, start, y, measure(ctx, text)]); drawLine(ctx, text, start, y, whole); } },       // (the words are kept for the tests: a picture cannot be read)
    };
  }
  const rangeText = (a, b, n, key = "wall_range") => fill(fill(t(key), "range", "\u200E" + (a === b ? numberFormat.format(a) : numberFormat.format(a) + "–" + numberFormat.format(b)) + "\u200E"), "n", numberFormat.format(n));
  // Both parts of the screen are before the visitor in a wide window, the first part in any other (as in screenPose). In a low window
  // there is more to see beside it: a column of the second part belongs to the page when all of it is in the picture and under no control.
  const wholeScreen = () => (canvas.clientWidth || stageWide()) >= 900 && (canvas.clientHeight || stageHigh()) >= 460;
  let besideKey = "", besideNow = 0;
  function besides() {
    const most = newWall.sideColumns(scale());
    if (wholeScreen()) { return most; }
    if (SHEETS.some(over) || arriving) { return besideNow; }       // (the page stays what it was while a sheet is open)
    const box = canvas.getBoundingClientRect(), W = box.width, H = box.height, controls = controlBoxes(true), key = JSON.stringify([W, H, scale(), controls]);
    if (key === besideKey || !W || !H) { return besideNow; }
    besideKey = key; besideNow = 0;
    if (H >= 460) { return 0; }
    const { pose } = screenPose(), probe = camera.clone();
    probe.clearViewOffset(); probe.fov = eyeLens(); probe.aspect = W / H; probe.updateProjectionMatrix(); probe.position.set(pose.x, pose.y, pose.z); probe.rotation.set(pose.pitch, pose.yaw, 0); probe.updateMatrixWorld(); probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
    const at = (u, v) => { const p = new THREE.Vector3(RTL ? 7 - u : 1 + u, 2.45 - v, SCREEN_Z).project(probe); return { x: (p.x + 1) / 2 * W, y: (1 - p.y) / 2 * H }; };
    for (let i = 0; i < most; i++) {
      const { u0, u1, v0, v1 } = newWall.sideColumn(scale(), i), spots = [at(u0, v0), at(u1, v0), at(u0, v1), at(u1, v1)], xs = spots.map((p) => p.x), ys = spots.map((p) => p.y);
      const left = Math.min(...xs), right = Math.max(...xs), top = Math.min(...ys), bottom = Math.max(...ys);
      if (left < 0 || right > W || top < 0 || bottom > H || controls.some((r) => r.left - box.left < right && r.right - box.left > left && r.top - box.top < bottom && r.bottom - box.top > top)) { break; }
      besideNow = i + 1;
    }
    return besideNow;
  }
  function turnScreen(to) {
    wallFrom = to; drawScreen(); invalidate();
    if (to >= 0) { const many = model.people.length; tell(rangeText(to + 1, Math.min(many, to + newWall.perPage({ scale: scale(), beside: besides() })), many, "wall_range_said")); } else { tell(t("wall_overview_said")); }
  }
  function drawScreen() {
    if (!wall) {
      // A screen with three pixels for one shows the whole of it 2,300 pixels wide, more than the usual picture has.
      // (by the longer side of the screen, not of the window: a phone may be turned later)
      const wide = Math.max(window.screen.width, window.screen.height, canvas.clientWidth || stageWide()) * pixelRatio > 2400 ? Math.min(3072, renderer.capabilities.maxTextureSize) : 2048;
      const made = canvasTexture(wide, Math.round(wide / 3));
      made.texture.generateMipmaps = true; made.texture.minFilter = THREE.LinearMipmapLinearFilter; made.texture.anisotropy = 4;
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(6, 2), new THREE.MeshBasicMaterial({ map: made.texture }));
      mesh.position.set(4, 1.45, SCREEN_Z);
      scene.add(mesh); wall = { ...made, mesh, hits: [], drawn: 0 };
    }
    const nowMs = now(), minute = (iso) => (parse(iso) > nowMs ? 1 : 0);       // only what changes a word on it draws it again
    const beside = besides(), many = newWall.perPage({ scale: scale(), beside });
    if (wallFrom >= model.people.length) { wallFrom = Math.max(-1, Math.floor((model.people.length - 1) / many) * many); }       // somebody left: the last page there is
    const key = JSON.stringify([showing, showing === "all" && [wallFrom, beside], ways(), model.people.map((p) => [p.id, p.name, p.state, p.late, p.dept, p.doing, p.task]), model.tasks.map((task) => [task.id, task.title, task.status, task.deadline, task.expected, minute(task.expected), minute(task.deadline), finishText(task, nowMs), task.owner_name])]) + colors.bg.css;
    if (key === wallKey) { return; }
    wallKey = key; wall.drawn += 1; wall.people = model.people.length; wall.names = model.people.map((p) => p.name); wall.besides = 0; wall.words = [];
    wall.hits = newWall.drawWall(wall.ctx, { people: model.people, tasks: model.tasks, filter: showing, from: wallFrom, along: beside, now: nowMs, rtl: RTL, colors, look: plan.look, looksOf: newLook.looksOf, moodOf: newLook.moodOf, scale: scale(), highlight: ways().links ? "accent" : "", ...wallWords(nowMs) });
    wall.texture.needsUpdate = true;
    invalidate();
  }
  const SCREEN_Z = 0.16, BELOW = 0.2;       // metres
  // What of the screen a finger is on: the thing drawn there, and how far away it is.
  function onScreen(ray) {
    if (!wall || !wall.hits || visitor.z < SCREEN_Z) { return null; }
    const spot = ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -SCREEN_Z), new THREE.Vector3());
    if (!spot || spot.x < 1 || spot.x > 7 || spot.y < 0.45 - BELOW || spot.y > 2.45) { return null; }
    // A finger a little beside a filter or a button of the screen means it, also below the screen's edge: there it walked into the wall.
    const u = RTL ? 7 - spot.x : spot.x - 1, v = 2.45 - spot.y, metre = (canvas.clientHeight || stageHigh()) / (spot.distanceTo(camera.position) * 2 * Math.tan(camera.fov * Math.PI / 360));
    const inside = (hit, spare) => u >= hit.u - spare && u <= hit.u + hit.w + spare && v >= hit.v - spare && v <= hit.v + hit.h + spare;
    const hit = wall.hits.slice().reverse().find((one) => inside(one, 0)) || wall.hits.find((one) => (one.kind === "filter" || one.kind === "page") && inside(one, 12 / metre));
    if (!hit && spot.y < 0.45) { return null; }
    return { hit: hit || null, at: spot.distanceTo(camera.position) };
  }
  function pressScreen(hit) {
    if (!hit) { return; }
    if (hit.kind === "person") { openCard(hit.id, canvas); return; }
    if (hit.kind === "page") { turnScreen(hit.to); return; }
    if (hit.kind === "filter") { wallFrom = -1; setShow(hit.filter); drawScreen(); invalidate(); return; }
    if (hit.kind === "free") { setShow("resting"); }
    openSheet(panel, clearRule ? canvas : everyoneButton || canvas);
  }
  function drawWall() {
    if (newWall) { drawScreen(); return; }
    // 42 tiles; with more people the last one says how many there are besides
    const { cols, rows, k } = wallGrid(), most = cols * rows;
    const everyone = model.people.filter((p) => !p.invalid), shown = everyone.slice(0, everyone.length > most ? most - 1 : most), rest = everyone.length - shown.length;
    const key = JSON.stringify([rest, shown.map((p) => [p.name, p.state, p.late, p.late >= 0 ? lateText(p.late) : ""])]) + colors.bg.css;
    if (!wall) {
      const made = canvasTexture(2048, 614);
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(6, 1.8), new THREE.MeshBasicMaterial({ map: made.texture }));
      mesh.position.set(4, 1.5, 0.16);
      scene.add(mesh); wall = { ...made, mesh };
    }
    if (key === wallKey) { return; }
    wallKey = key; wall.people = shown.length; wall.names = shown.map((p) => p.name); wall.besides = rest;
    const ctx = wall.ctx, W = 2048 / cols, H = 614 / rows;
    ctx.fillStyle = colors.surface.css; ctx.fillRect(0, 0, 2048, 614);
    const placeOf = (i) => { const x = RTL ? 2048 - (i % cols + 1) * W : (i % cols) * W; return { x, start: RTL ? x + W - 28 : x + 28, y: Math.floor(i / cols) * H }; };
    if (rest) {
      const { start, y } = placeOf(most - 1);
      ctx.fillStyle = colors.text.css; ctx.textBaseline = "middle"; setFont(ctx, 700, 34 * k);
      drawLine(ctx, countText("office_wall_more", rest), start, y + H / 2);
    }
    shown.forEach((p, i) => {
      const { x, start, y } = placeOf(i), late = p.late >= 0, blocked = p.state === "blocked";
      ctx.fillStyle = late ? colors.late.css : (blocked ? colors["block-bg"].css : colors.surface.css);
      ctx.fillRect(x + 14, y + 6, W - 28, H - 12);       // 8 cm between tiles, so a screen edge can fall between two of them (review U4)
      ctx.strokeStyle = ways().contrast && late ? colors.late.css : (ways().contrast && blocked ? colors.block.css : edgeTone(colors.hair.css)); ctx.lineWidth = ways().contrast || ways().links ? 6 : 2; ctx.strokeRect(x + 14, y + 6, W - 28, H - 12);
      ctx.fillStyle = late ? colors.surface.css : (blocked ? colors.block.css : colors.text.css);
      // a name stays inside its tile: smaller when it is too wide, and then on two lines
      ctx.textBaseline = "middle"; setFont(ctx, 700, 34 * k);
      if (measure(ctx, p.name) > W - 48) { setFont(ctx, 700, 27 * k); }
      const lines = wrap(ctx, p.name, W - 48), one = lines.length < 2;
      lines.forEach((line, n) => drawLine(ctx, line, start, y + (one ? 36 : 23 + n * 27) * k, p.name));
      const second = late ? lateText(p.late) : stateWord(p), usual = (one ? 26 : 23) * k;
      setFont(ctx, 400, usual);
      if (measure(ctx, second) > W - 48) { setFont(ctx, 400, Math.floor(usual * (W - 48) / measure(ctx, second))); }
      drawLine(ctx, second, start, y + (one ? 72 : 78) * k);
    });
    wall.texture.needsUpdate = true;
  }

  // ---- figures (spec section 4) ----
  // Clothes: a department is a top colour plus an emblem shape on the chest (never colour alone);
  // a manager wears a dark open jacket with lapels over the department-coloured shirt.
  const emblems = () => [
    () => [new THREE.CircleGeometry(0.045, 12)],                                         // disc
    () => [new THREE.PlaneGeometry(0.08, 0.08)],                                         // square
    () => [new THREE.CircleGeometry(0.055, 3)],                                          // triangle
    () => [new THREE.CircleGeometry(0.055, 4)],                                          // diamond
    () => [new THREE.PlaneGeometry(0.12, 0.035)],                                        // bar across
    () => [new THREE.PlaneGeometry(0.035, 0.12)],                                        // bar down
    () => [new THREE.PlaneGeometry(0.11, 0.03), new THREE.PlaneGeometry(0.03, 0.11)],    // cross
    () => [new THREE.CircleGeometry(0.025, 8).translate(-0.035, 0, 0), new THREE.CircleGeometry(0.025, 8).translate(0.035, 0, 0)],   // two dots
    () => [new THREE.RingGeometry(0.028, 0.05, 12)],                                     // ring
  ];
  const ARM_X = built ? 0.238 : 0.23, LEG_X = built ? 0.09 : 0.085, ARM_Y = built ? 1.25 : 1.33;
  function buildGeometries() {
    if (geometries) { [...geometries.bodies.values(), ...geometries.wholes.values(), ...geometries.arms.values(), geometries.leg, geometries.sitting].forEach((g) => g.dispose()); }
    const skin = colors.muted.three;
    const limb = (radius, length, tint) => merged([[new THREE.CylinderGeometry(radius, radius, length, 8).translate(0, -length / 2, 0), tint]]);
    const thigh = (x) => new THREE.CylinderGeometry(0.07, 0.07, 0.42, 8).rotateX(Math.PI / 2).translate(x, 0.5, 0.21);
    const shin = (x) => new THREE.CylinderGeometry(0.07, 0.07, 0.45, 8).translate(x, 0.275, 0.42);
    geometries = {
      bodies: new Map(), wholes: new Map(), arms: new Map(), limb, leg: limb(0.07, 0.8, skin),
      sitting: merged([[thigh(0.085), skin], [thigh(-0.085), skin], [shin(0.085), skin], [shin(-0.085), skin]]),
    };
    if (figureMaterial) { figureMaterial.dispose(); }
    figureMaterial = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
  }
  // `whole`: with the arms and legs of somebody who stands still, in one piece: one draw call instead of
  // five, and most of a large team stands still.
  function bodyGeometry(hair, look, whole) {
    const key = [hair, look.dept, look.manager].join("/"), made = whole ? geometries.wholes : geometries.bodies;
    if (made.has(key)) { return made.get(key); }
    const skin = colors.muted.three, dark = colors.text.three, top = colors["dept-" + look.dept].three, jacket = colors.jacket.three;
    const cap = () => new THREE.SphereGeometry(0.15, 8, 4, 0, Math.PI * 2, 0, Math.PI / 2);
    const hairs = [
      [cap().translate(0, 1.52, 0)],                                                                  // short
      [cap().translate(0, 1.52, 0), new THREE.BoxGeometry(0.26, 0.2, 0.06).translate(0, 1.45, -0.13)],   // with a back
      [cap().rotateZ(0.3).translate(0, 1.52, 0)],                                                     // with a side part
      [],                                                                                             // none
    ][hair];
    const pieces = [
      [new THREE.CylinderGeometry(0.17, 0.17, 0.55, 8).rotateY(Math.PI / 8).translate(0, 1.075, 0), top],   // a flat face to the front
      [new THREE.IcosahedronGeometry(0.14, 1).translate(0, 1.52, 0), skin],
      [new THREE.BoxGeometry(0.03, 0.03, 0.03).translate(0.05, 1.54, 0.135), dark],
      [new THREE.BoxGeometry(0.03, 0.03, 0.03).translate(-0.05, 1.54, 0.135), dark],
      ...hairs.map((piece) => [piece, dark]),
      ...emblems()[look.dept]().map((piece) => [piece.translate(0, 1.17, 0.1605), colors.emblem.three]),
    ];
    if (look.manager) {
      const gap = 70 * Math.PI / 180;       // the jacket is open at the front, so the shirt and its emblem show
      pieces.push([new THREE.CylinderGeometry(0.2, 0.2, 0.58, 10, 1, true, gap / 2, Math.PI * 2 - gap).translate(0, 1.075, 0), jacket]);
      pieces.push([new THREE.BoxGeometry(0.06, 0.3, 0.03).rotateZ(-0.3).translate(0.105, 1.2, 0.172), jacket]);    // lapels
      pieces.push([new THREE.BoxGeometry(0.06, 0.3, 0.03).rotateZ(0.3).translate(-0.105, 1.2, 0.172), jacket]);
      pieces.push([new THREE.BoxGeometry(0.44, 0.04, 0.3).translate(0, 1.355, -0.01), jacket]);                   // square shoulders
    }
    if (whole) {
      const limb = (radius, length, x, y) => new THREE.CylinderGeometry(radius, radius, length, 8).translate(x, y - length / 2, 0);
      [ARM_X, -ARM_X].forEach((x) => pieces.push([limb(look.manager ? 0.058 : 0.05, 0.5, x, 1.33), look.manager ? jacket : top]));
      [LEG_X, -LEG_X].forEach((x) => pieces.push([limb(0.07, 0.8, x, 0.8), skin]));
    }
    made.set(key, merged(pieces));
    return made.get(key);
  }
  function armGeometry(look) {
    const key = look.manager ? "jacket" : "dept-" + look.dept;
    if (!geometries.arms.has(key)) { geometries.arms.set(key, geometries.limb(look.manager ? 0.058 : 0.05, 0.5, colors[key].three)); }
    return geometries.arms.get(key);
  }

  function makeFigure(p, place, at) {
    // in the new look the parts are only places to draw at: look3d.people draws them, all figures together
    const group = new THREE.Group(), part = (geometry) => (look3d ? new THREE.Object3D() : new THREE.Mesh(geometry, figureMaterial));
    const upper = new THREE.Group(), head = new THREE.Object3D(), look = plan.look[p.id] || { dept: 0, manager: false };
    const bodyMesh = part(bodyGeometry(p.spot % 4, look));
    const armL = part(armGeometry(look)), armR = part(armGeometry(look)), legL = part(geometries.leg), legR = part(geometries.leg), sitting = part(geometries.sitting);
    armL.position.set(ARM_X, ARM_Y, 0); armR.position.set(-ARM_X, ARM_Y, 0);
    legL.position.set(LEG_X, 0.8, 0); legR.position.set(-LEG_X, 0.8, 0);
    const whole = part(bodyGeometry(p.spot % 4, look, true));
    upper.add(bodyMesh, armL, armR, head); group.add(upper, legL, legR, sitting, whole);
    scene.add(group);
    const figure = {
      id: p.id, spot: p.spot, group, upper, head, whole, bodyMesh, armL, armR, legL, legR, sitting, place, target: place, look: JSON.stringify([p.spot % 4, look]),
      x: at ? at.x : place.x, z: at ? at.z : place.z, yaw: place.face, sit: !at && place.sit ? 1 : 0,
      phase: "still", path: [], corner: null, clock: 0, walked: 0, leaving: false, bubble: null, tag: null, rect: null, text: "", tagText: "",
    };
    if (at) { figure.yaw = NORTH; figure.corner = { x: at.x, z: at.z, anchor: { x: 15, z: 23 } }; }
    pose(figure);
    return figure;
  }
  function dress(figure, p) {       // the rank or department changed: new clothes, same figure
    const look = plan.look[p.id] || { dept: 0, manager: false }, key = JSON.stringify([p.spot % 4, look]);
    if (figure.look === key) { return; }
    figure.look = key;
    if (look3d) { return; }
    figure.bodyMesh.geometry = bodyGeometry(p.spot % 4, look); figure.whole.geometry = bodyGeometry(p.spot % 4, look, true);
    figure.armL.geometry = figure.armR.geometry = armGeometry(look);
  }
  function dropWords(figure) {
    [figure.bubble, figure.tag, figure.mark, figure.lead].forEach((sprite) => { if (sprite) { scene.remove(sprite.sprite); sprite.texture.dispose(); sprite.sprite.material.dispose(); } });
    figure.bubble = figure.tag = figure.mark = figure.lead = figure.rect = null; figure.text = figure.tagText = ""; figure.bubbleShown = figure.tagShown = figure.markShown = false;
  }
  function removeFigure(figure) {
    scene.remove(figure.group); dropWords(figure);
    figures.delete(figure.id);
  }
  function pose(figure) {
    const s = figure.sit, walking = figure.phase === "walk";
    const swing = walking ? Math.sin(figure.walked / 0.8 * Math.PI * 2) : 0;
    figure.group.position.set(figure.x, walking ? Math.abs(swing) * 0.02 : 0, figure.z);
    figure.group.rotation.y = figure.yaw;
    figure.upper.position.y = -0.33 * s;
    figure.head.rotation.y = figure.phase === "still" ? figure.gaze || 0 : 0;       // whoever is visited looks up at the visitor
    const forward = -s * Math.PI / 3;
    figure.armL.rotation.x = forward + swing * 25 * Math.PI / 180; figure.armR.rotation.x = forward - swing * 25 * Math.PI / 180;
    figure.cup = Boolean(built) && figure.phase === "still" && figure.place.kind === "break";
    if (figure.cup) { figure.armR.rotation.x = -70 * Math.PI / 180; }
    figure.legL.rotation.x = -swing * 30 * Math.PI / 180; figure.legR.rotation.x = swing * 30 * Math.PI / 180;
    const still = !look3d && figure.phase === "still" && s === 0;
    figure.whole.visible = still; figure.upper.visible = !still;
    figure.legL.visible = figure.legR.visible = !still && s < 0.5; figure.sitting.visible = s >= 0.5;   // swapped at the midpoint
  }
  function snap(figure) {
    const place = figure.target;
    if (figure.leaving) { removeFigure(figure); return; }
    figure.place = place; figure.x = place.x; figure.z = place.z; figure.yaw = place.face; figure.sit = place.sit ? 1 : 0;
    figure.phase = "still"; figure.path = []; figure.corner = null; figure.clock = 0;
    pose(figure);
  }
  const samePlace = (a, b) => a.kind === b.kind && Math.abs(a.x - b.x) < 1e-6 && Math.abs(a.z - b.z) < 1e-6;
  function send(figure, place, leaving) {
    if (!leaving && samePlace(figure.target, place) && !figure.leaving) { return; }       // the same object stays: a new one would send somebody who is on the way there back to the aisle at every refresh
    figure.target = place; figure.leaving = Boolean(leaving);
    if (still()) { snap(figure); return; }
    if (figure.phase === "still") { depart(figure); }       // otherwise it finishes its phase or segment first
    invalidate();
  }
  function depart(figure) {
    figure.clock = 0; figure.walkClock = 0;
    if (figure.sit > 0) { figure.phase = "up"; return; }
    const from = figure.corner || { x: figure.x, z: figure.z, anchor: figure.place.anchor };
    const start = { anchor: from.anchor };
    const goal = figure.leaving ? { anchor: { x: 15, z: 23 }, via: EXIT, x: EXIT.x, z: EXIT.z, sit: false } : figure.target;
    // first out of the room or from the desk the way that led in, then along the aisles
    const out = figure.corner ? figure.corner.out || [] : (figure.place.steps || []).slice().reverse();
    figure.path = out.map((step, i) => ({ x: step.x, z: step.z, anchor: from.anchor, out: out.slice(i + 1) })).concat(route(start, goal))
      .filter((point, index) => index > 0 || Math.hypot(point.x - figure.x, point.z - figure.z) > 1e-3);
    figure.goal = goal; figure.phase = "walk";
  }
  function stepFigure(figure, dt) {
    if (figure.phase === "still") { return false; }
    figure.clock += dt;
    if (figure.phase === "up") {
      const k = Math.min(1, figure.clock / 0.4), place = figure.place;
      figure.sit = 1 - k; figure.z = place.z + (place.via.z - place.z) * k; figure.x = place.x + (place.via.x - place.x) * k;
      if (k >= 1) { figure.corner = { x: place.via.x, z: place.via.z, anchor: place.anchor, out: (place.steps || []).slice(0, -1).reverse() }; depart(figure); }
    } else if (figure.phase === "walk") {
      figure.walkClock = (figure.walkClock || 0) + dt; figure.walked += dt;
      if (figure.walkClock > 60) { snap(figure); return false; }
      let left = 1.8 * dt;
      while (left > 0 && figure.path.length) {
        const next = figure.path[0], dx = next.x - figure.x, dz = next.z - figure.z, distance = Math.hypot(dx, dz);
        if (distance > 1e-6) {
          const want = Math.atan2(dx, dz);
          const diff = turnOf(want - figure.yaw);
          figure.yaw += diff * Math.min(1, dt / 0.15);          // turns to face its way within about 0.15 s
        }
        if (distance <= left) {
          figure.x = next.x; figure.z = next.z; left -= distance; figure.corner = figure.path.shift();
          // new data arrived while walking: finish this segment, then take a new route from this corner
          if (figure.path.length && figure.goal !== (figure.leaving ? figure.goal : figure.target)) { depart(figure); }
        } else { figure.x += dx / distance * left; figure.z += dz / distance * left; left = 0; }
      }
      if (!figure.path.length) {
        if (figure.leaving) { removeFigure(figure); return false; }
        if (figure.goal !== figure.target) { depart(figure); pose(figure); return true; }
        figure.place = figure.target; figure.clock = 0;
        figure.phase = figure.place.sit ? "down" : "turn";
      }
    } else if (figure.phase === "down") {
      const k = Math.min(1, figure.clock / 0.4), place = figure.place;
      figure.yaw = place.face; figure.sit = k; figure.z = place.via.z + (place.z - place.via.z) * k; figure.x = place.via.x + (place.x - place.via.x) * k;
      if (k >= 1) { arrive(figure); }
    } else if (figure.phase === "turn") {
      const k = Math.min(1, figure.clock / 0.15);
      const diff = turnOf(figure.place.face - figure.yaw);
      figure.yaw += diff * k;
      if (k >= 1) { arrive(figure); }
    }
    pose(figure);
    return figures.has(figure.id) && figure.phase !== "still";
  }
  function arrive(figure) {
    figure.phase = "still"; figure.corner = null; figure.yaw = figure.place.face; figure.sit = figure.place.sit ? 1 : 0;
    if (!samePlace(figure.place, figure.target) || figure.leaving) { depart(figure); }
  }

  // ---- bubbles ----
  function wrap(ctx, text, width, most = 2) {
    const words = text.split(/\s+/).filter(Boolean), lines = [];
    let line = "";
    for (const word of words) {
      const tryLine = line ? line + " " + word : word;
      if (measure(ctx, tryLine) <= width || !line) { line = tryLine; continue; }
      lines.push(line); line = word;
      if (lines.length === most) { break; }
    }
    if (lines.length < most && line) { lines.push(line); line = ""; }
    const cut = lines.length === most && (line || words.join(" ").length > lines.join(" ").length);
    if (cut) {
      let last = lines[most - 1];
      while (last && measure(ctx, last + "…") > width) { last = last.slice(0, -1); }
      lines[most - 1] = last.trimEnd() + "…";
    }
    return lines.slice(0, most);
  }
  function bubbleText(p) {
    const late = p.late >= 0, blocked = p.state === "blocked";
    const strip = late ? lateText(p.late) : (blocked ? t("state_blocked") : "");
    const second = (late && blocked) ? t("state_blocked") : (p.doing || stateWord(p));
    return { name: p.name, second, strip, late };
  }
  const BUBBLE = 236;       // the bubble's picture is this high: room for a third line of what somebody is doing
  // `room`: how wide its text may be, of the 464 there are; a sentence that is longer ends in "…" (the card has it whole).
  // `figure.brief`: over a low picture only the name (and how late) fits above the face (wayClear).
  function drawBubble(figure, p, highlighted, room = 464) {
    const text = bubbleText(p);
    if (figure.brief) { text.second = ""; }
    const key = JSON.stringify([text, highlighted, colors.bg.css, room]);
    if (!figure.bubble) {
      const made = canvasTexture(512 * sharp(), BUBBLE * sharp()); made.ctx.scale(sharp(), sharp());
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: made.texture, transparent: true, depthWrite: false }));
      sprite.center.set(0.5, 0); sprite.renderOrder = 2;
      sprite.visible = false; scene.add(sprite); figure.bubble = { ...made, sprite };       // (seen only once it is placed: a new one stands at the corner of the plan)
    }
    if (figure.text === key) { return; }
    figure.text = key;
    const ctx = figure.bubble.ctx, line = highlighted ? (ways().links ? 16 : 8) : Math.max(look3d ? 5 : 2, edge(0) * 4 / scale()), top = text.strip ? 44 : 0;
    // The bubble is as large as its text (the operator's phone, 2026-12-29: a wide, half-empty box):
    // measured first, drawn against the edge where a line starts, and only that part is shown.
    setFont(ctx, 400, 28);
    const lines = wrap(ctx, text.second, room, scale() >= 1.5 ? 3 : 2);
    let widest = Math.max(0, ...lines.map((piece) => measure(ctx, piece)));
    let name = 36; setFont(ctx, 600, name);
    if (measure(ctx, text.name) > room) { name = Math.max(24, Math.floor(name * room / measure(ctx, text.name))); setFont(ctx, 600, name); }
    widest = Math.max(widest, Math.min(464, measure(ctx, text.name)));
    if (text.strip) { setFont(ctx, 700, 28); widest = Math.max(widest, measure(ctx, text.strip)); }
    const w = Math.round(Math.min(512, Math.max(170, widest + 48)));
    const h = Math.min(BUBBLE, text.strip ? top + (lines.length ? 70 + (lines.length - 1) * 34 + 26 : 60) : (lines.length ? 88 + (lines.length - 1) * 40 + 30 : 68));
    const x0 = RTL ? 512 - w : 0, start = RTL ? 490 : 22;
    figure.bubble.w = w; figure.bubble.h = h;
    figure.bubble.texture.repeat.set(w / 512, h / BUBBLE); figure.bubble.texture.offset.set(x0 / 512, 1 - h / BUBBLE);
    ctx.clearRect(0, 0, 512, BUBBLE);
    ctx.beginPath(); ctx.roundRect(x0 + line / 2 + 1, line / 2 + 1, w - 2 - line, h - 2 - line, 16);
    ctx.fillStyle = colors.surface.css; ctx.fill();
    ctx.save(); ctx.clip();
    if (text.strip) {
      ctx.fillStyle = text.late ? colors.late.css : colors["block-bg"].css; ctx.fillRect(x0, 0, w, 46);
      ctx.fillStyle = text.late ? colors.surface.css : colors.block.css; setFont(ctx, 700, 28); ctx.textBaseline = "middle";
      drawLine(ctx, text.strip, start, 24);
    }
    ctx.restore();
    ctx.lineWidth = line; ctx.strokeStyle = highlighted ? colors.accent.css : edgeTone((look3d ? colors.text : colors.line).css); ctx.stroke();
    ctx.fillStyle = colors.text.css; ctx.textBaseline = "middle";
    setFont(ctx, 600, name); drawLine(ctx, text.name, start, top + (text.strip ? 30 : 38));
    setFont(ctx, 400, 28);
    lines.forEach((piece, i) => drawLine(ctx, piece, start, top + (text.strip ? 70 : 88) + i * (text.strip ? 34 : 40), text.second));
    figure.bubble.texture.needsUpdate = true;
  }
  // A short name tag for a figure that is too far for its bubble: the role, and for a late or blocked
  // agent the word for it, on that colour. It keeps the same size on the screen at any distance.
  function drawTag(figure, p) {
    const late = p.late >= 0, blocked = p.state === "blocked";
    const text = drawnApart(p.name) + (late ? " · " + t("tag_late") : (blocked ? " · " + t("state_blocked") : ""));
    const key = text + colors.bg.css;       // (a choice in the menu makes every figure and its tag anew)
    if (figure.tag && figure.tagText === key) { return; }
    // One line, squeezed a little when the name is long; with larger or spaced text two lines, the word for late or stuck whole.
    const word = late ? t("tag_late") : (blocked ? t("state_blocked") : ""), probe = figure.tag ? figure.tag.ctx : document.createElement("canvas").getContext("2d");
    setFont(probe, 600, 34);
    const roomy = scale() > 1 || ways().spacing, fitsOne = !roomy || measure(probe, text) <= 348;
    const lines = fitsOne ? [text] : (word ? [wrap(probe, p.name, 348, 1)[0], word] : wrap(probe, p.name, 348)), tall = lines.length > 1 ? 114 : 72;
    if (figure.tag && figure.tag.tall !== tall) { disposeMesh(figure.tag.sprite); figure.tag = null; figure.tagText = ""; }
    if (!figure.tag) {
      const made = canvasTexture(384 * sharp(), tall * sharp()); made.ctx.scale(sharp(), sharp());
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: made.texture, transparent: true, depthTest: false, depthWrite: false, sizeAttenuation: false }));
      sprite.center.set(0.5, 0); sprite.renderOrder = 3;
      sprite.visible = false; scene.add(sprite); figure.tag = { ...made, sprite, width: 384, tall };
    }
    figure.tagText = key;
    const ctx = figure.tag.ctx;
    setFont(ctx, 600, 34);
    const width = Math.min(384, Math.ceil(Math.max(...lines.map((line) => measure(ctx, line)))) + 36), thick = edge(0) ? edge(0) * 3 / scale() : (look3d ? 6 : 2);
    figure.tag.width = width;
    ctx.clearRect(0, 0, 384, tall);
    ctx.beginPath(); ctx.roundRect((384 - width) / 2 + 2 + thick / 2, 6 + (thick > 2 ? thick / 2 - 4 : 0), width - 4 - thick, tall - 12 - (thick > 2 ? thick - 8 : 0), 12);
    ctx.fillStyle = late ? colors.late.css : (blocked ? colors["block-bg"].css : colors.surface.css); ctx.fill();
    ctx.lineWidth = thick; ctx.strokeStyle = ways().links ? colors.accent.css : (ways().contrast && blocked && !late ? colors.block.css : (look3d && !late && !blocked ? colors.text : colors.line).css); ctx.stroke();
    ctx.fillStyle = late ? colors.surface.css : (blocked ? colors.block.css : colors.text.css);
    setFont(ctx, 600, 34); ctx.textBaseline = "middle"; ctx.textAlign = "center";
    lines.forEach((line, i) => {
      ctx.direction = word && (fitsOne || i) ? (RTL ? "rtl" : "ltr") : directionOf(p.name);
      ctx.fillText(spaced(line), 192, lines.length > 1 ? 36 + i * 42 : 38, 360);
    });
    figure.tag.texture.needsUpdate = true;
  }
  // Every figure in view gets a label: a full bubble for the six nearest within 9 m, a name tag for
  // the rest. A label is moved in from a screen edge it would cross, and up over one it would cover.
  const FULL_NEAR = 9, FULL_MOST = 6, TAG_PX = 24, SIGN_MOST = 30;
  // In metres: 2 x 0.75 for the widest text, less for less; close up it is drawn smaller so it fits a narrow screen.
  // The bubble of the person ahead, or of the open card, is written at 13 px or larger: as much of the sentence as then has room.
  const READ = 13;
  function readable(depth, widthOfView) {
    if (scale() >= 1.5) { return { unit: 0, room: 464 }; }       // (large text: a name tag takes its place where it would be squeezed)
    const metre = (canvas.clientWidth || stageWide()) / (depth * widthOfView), least = READ * scale() / 28 / metre, unit = Math.max(least, Math.min(2 * scale() / 512, 1.2 * least));       // metres for one of the picture's 512 steps; from close by no larger than it needs, or it has no room over the head
    return { unit, room: Math.max(220, Math.min(464, Math.floor((0.8 * depth * widthOfView / unit - 48) / 16) * 16)) };
  }
  function bubbleSize(figure, depth, widthOfView, first) {
    if (first && clearRule && scale() < 1.5) { const { unit } = readable(depth, widthOfView); return [unit * figure.bubble.w, unit * figure.bubble.h]; }
    const natural = 2 * scale() * figure.bubble.w / 512, fits = Math.min(1, Math.max(0.3, depth * widthOfView * 0.8 / (2 * natural)));
    return [natural * fits, 0.75 * scale() * figure.bubble.h / 192 * fits];
  }
  // A bubble squeezed into a narrow window is worth less than a name tag once its name is written smaller than the tag's.
  const bubbleReadable = (figure, widePx) => 36 * widePx / figure.bubble.w >= 11 * scale();
  // ---- names with a clear view (section 22.7) ----
  // How many names and signs may be shown now, and how much of the picture they may take together (as parts of the whole).
  function namesFor(kind) { return hidden ? { kind, names: 0, signs: 0, space: 0, none: true } : clearRule.room(kind, above(), display.names, figures.size); }
  // Somebody late or stuck for whom there is no room for a name keeps a small mark over the head: a sign on its colour, never the colour alone.
  function drawMark(figure, p) {
    const late = p.late >= 0, key = [late, colors.bg.css, colors.late.css].join();
    if (figure.mark && figure.markKey === key) { return; }
    if (!figure.mark) {
      const made = canvasTexture(64, 64), sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: made.texture, transparent: true, depthTest: false, depthWrite: false, sizeAttenuation: false }));
      sprite.center.set(0.5, 0); sprite.renderOrder = 3; sprite.visible = false; scene.add(sprite); figure.mark = { ...made, sprite };
    }
    figure.markKey = key;
    const ctx = figure.mark.ctx;
    ctx.clearRect(0, 0, 64, 64); ctx.beginPath(); ctx.roundRect(3, 3, 58, 58, 14);
    ctx.fillStyle = late ? colors.late.css : colors["block-bg"].css; ctx.fill(); ctx.lineWidth = 5; ctx.strokeStyle = (late ? colors.surface : colors.block).css; ctx.stroke();
    ctx.fillStyle = (late ? colors.surface : colors.block).css; setFont(ctx, 700, 46); ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("!", 32, 35);
    figure.mark.texture.needsUpdate = true;
  }
  // A thin line from the tag of somebody late or stuck to the person, when the tag had to go further than its own height.
  function drawLead(one, tag, { W, H, viewHeight, right, up }) {
    const { figure, at, depth, base, face } = one, x = Math.max(tag.x - tag.w, Math.min(tag.x + tag.w, face.x)), y = Math.max(tag.y - tag.h, Math.min(tag.y + tag.h, face.y));
    const dx = (face.x - x) * W / 2, dy = (face.y - y) * H / 2, long = Math.hypot(dx, dy);
    if (Math.hypot((at.x - x) * W / 2, (at.y - y) * H / 2) <= tag.h * H) { return; }
    if (!figure.lead) {
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ depthTest: false, depthWrite: false, sizeAttenuation: false }));
      sprite.renderOrder = 2; scene.add(sprite); figure.lead = { sprite, texture: { dispose() {} } };
    }
    const sprite = figure.lead.sprite, mx = (x + face.x) / 2, my = (y + face.y) / 2;
    sprite.material.color.copy(colors[one.late >= 0 ? "late" : "block"].three); sprite.material.rotation = Math.atan2(dy, dx);
    sprite.scale.set(long / W * viewWidth, 2.5 / H * viewHeight, 1);
    sprite.position.copy(base).addScaledVector(right, (mx - at.x) * depth * viewWidth / 2).addScaledVector(up, (my - at.y) * depth * viewHeight / 2);
    sprite.visible = true;
  }
  // The order: the person ahead, the late ones with the latest first, the stuck ones, and the rest with the nearest first. A name
  // stands over its own person, or in the nearest free place not far from there, never on a control, on another name or on a face.
  function placeNames(all, placed, sheetBoxes, most, { W, H, F, viewHeight, topLimit, bottomLimit, right, up }) {
    if (most.none) { return; }       // "Hide everything"
    const seen = all.map(({ figure, distance }) => {
      const p = person(figure.id), sit = figure.sit;
      if (!p || p.state === "off") { return null; }
      const base = new THREE.Vector3(figure.x, 1.85 - 0.3 * sit, figure.z), depth = -base.clone().applyMatrix4(camera.matrixWorldInverse).z;
      if (depth < 0.3) { return null; }
      const at = base.clone().project(camera), face = new THREE.Vector3(figure.x, 1.52 - 0.33 * sit, figure.z).project(camera);
      return { figure, p, distance, base, depth, at, late: p.late >= 0 ? p.late : -1, stuck: p.state === "blocked", face: { x: face.x, y: face.y, halfWidth: 0.34 / (depth * viewWidth), halfHeight: 0.34 / (depth * viewHeight) },
        there: Math.abs(at.x) <= 1.05 && at.y <= 1.15 && face.y >= -1.05 };
    }).filter(Boolean);
    // Ahead: whose card is open, whom the visitor came to, whom the keyboard is on; at eye level otherwise the one nearest to the middle.
    const wanted = carded || (guest && guest.id) || focusId, middle = above() ? [] : seen.filter((one) => one.there && Math.abs(one.at.x) <= 1).sort((a, b) => Math.abs(a.at.x) - Math.abs(b.at.x));
    const ahead = seen.find((one) => one.figure.id === wanted && one.there) || middle[0] || null;
    const rank = (one) => (one === ahead ? 0 : (one.late >= 0 ? 1 : (one.stuck ? 2 : 3)));
    // On a phone the whole plan has no room for the names of a crowd: its room's sign counts them.
    const small = built && W < 700 && viewMode() === "whole", crowded = ({ figure }) => small && figure.phase === "still" && (plan.rooms[figure.place.kind] || 0) >= CROWD;
    // Who can be seen: some of the figure is in the picture and not under an open sheet. Nobody else has a name or a mark: pushed into what is left
    // of the picture it stood far from its place, among people it has nothing to do with. It comes back when the sheet closes.
    const inSight = (one) => {
      const top = one.at, low = new THREE.Vector3(one.figure.x, 0, one.figure.z).project(camera), half = 0.2 / (one.depth * viewWidth) * 2;       // (shoulders are 0.4 m wide)
      const box = { left: Math.max(-1, Math.min(top.x, low.x) - half), right: Math.min(1, Math.max(top.x, low.x) + half), top: Math.min(1, top.y), bottom: Math.max(-1, low.y) };
      return box.left < box.right && box.bottom < box.top && !sheetBoxes.some((r) => r.x - r.halfWidth <= box.left && r.x + r.halfWidth >= box.right && r.y + r.halfHeight >= box.top && r.y - r.halfHeight <= box.bottom);
    };
    const row = seen.filter((one) => one.there && (one === ahead || inSight(one))).sort((a, b) => rank(a) - rank(b) || (rank(a) === 1 ? b.late - a.late : a.distance - b.distance));
    // Whose bubble stays, whoever is far behind: the person of the open card, and once it is closed the one the visitor was brought to.
    const held = above() ? null : carded || (guest && guest.id);
    const hits = (list, x, y, w, h) => list.some((r) => Math.abs(r.x - x) < r.halfWidth + w && Math.abs(r.y - y) < r.halfHeight + h);
    // The nearest free place to (x, y), at most `far` px from it; null when there is none.
    const free = (x, y, w, h, far, faces) => {
      const open = (cx, cy) => cy + h <= topLimit + 1e-3 && cy - h >= bottomLimit - 1e-3 && !hits(placed, cx, cy, w, h) && !hits(faces, cx, cy, w, h);
      if (open(x, y)) { return { x, y }; }
      const step = far > 100 ? 16 : 6, reach = Math.ceil(far / step);
      let best = null, least = far * far + 1;
      for (let ring = 1; ring <= reach && ring * ring * step * step < least; ring++) {       // outwards: the first ones found are the nearest
        for (let i = -ring; i <= ring; i++) {
          for (let j = -ring; j <= ring; j += Math.abs(i) === ring ? 1 : 2 * ring) {
            const away = (i * i + j * j) * step * step;
            if (away >= least) { continue; }
            const cx = x + i * step * 2 / W, cy = y + j * step * 2 / H;
            if (Math.abs(cx) + w <= 0.99 && open(cx, cy)) { best = { x: cx, y: cy }; least = away; }
          }
        }
      }
      return best;
    };
    const put = (one, sprite, x, y, w, h) => {
      placed.push({ x, y, halfWidth: w, halfHeight: h, page: false });       // (every box that names are tried against has the same fields: with one more in some Chromium read these lists four times slower)
      sprite.position.copy(one.base).addScaledVector(right, (x - one.at.x) * one.depth * viewWidth / 2).addScaledVector(up, (y - h - one.at.y) * one.depth * viewHeight / 2);
      sprite.visible = true; one.figure.rect = { x, y, halfWidth: w, halfHeight: h };
    };
    const side = (x, w) => Math.max(-0.98 + w, Math.min(0.98 - w, x));
    // Whoever is late or stuck is covered by nobody's tag: from above the whole figure, at eye level the face, however far (M1).
    // Only the person of an open card keeps a bubble over the head in front of somebody far behind: a small tag beside it read as another's.
    const FAR_BEHIND = 3;       // metres
    const inNeed = seen.filter((one) => one.late >= 0 || one.stuck).map((one) => {
      if (!above()) { return { id: one.figure.id, depth: one.depth, ...one.face }; }
      const down = 0.33 * one.figure.sit, high = new THREE.Vector3(one.figure.x, 1.75 - down, one.figure.z).project(camera), low = new THREE.Vector3(one.figure.x, 0.2, one.figure.z).project(camera);
      return { id: one.figure.id, x: (high.x + low.x) / 2, y: (high.y + low.y) / 2, halfWidth: 0.38 / (one.depth * viewWidth) * 2, halfHeight: Math.abs(high.y - low.y) / 2 };
    });
    let bubbles = 0, neck = null, guarded = null;       // (from the middle of that face up to the bubble: nobody else's "!" stands in there)
    row.forEach((one) => {
      const { figure, p, at, depth } = one, first = one === ahead, must = first || one.late >= 0 || one.stuck, far = clearRule.MOVE[must ? "must" : "name"] * F;
      if (!must && (one.distance < 1.2 || crowded(one) || !most.others)) { return; }
      figure.ahead = first;
      const kept = neck ? [neck, guarded] : [];       // the visited face, and up to its bubble
      const others = inNeed.filter((other) => other.id !== figure.id && !(held === figure.id && other.depth > depth + FAR_BEHIND)), faces = seen.filter((other) => other === one || other.depth < one.depth + 0.1).map((other) => other.face).concat(others, kept);
      const room = (w, h) => first || (most.names > 0 && most.space >= w * h);
      const count = (w, h) => { most.names -= 1; most.space -= w * h; };
      // a full bubble for whoever is near; in a low window only for the person ahead
      if (one.distance >= 1.2 && one.distance <= FULL_NEAR && bubbles < (most.kind === "low" ? 1 : (F >= 1.5 ? 3 : FULL_MOST)) && (first || most.kind !== "low")) {
        // (the person of an open card: where the whole bubble has no place, for the buttons or the picture's edge, the one with the name alone)
        // Asked once, when the picture has come to rest; it holds until the card is closed or the phone is turned.
        const mine = held === figure.id, tries = mine && !figure.brief && !sliding && !glide ? [[false, 0], [true, 0], [true, "fit"]] : [[Boolean(figure.brief), figure.narrow || 0]];
        // How far to the sides it is free at this height, round the head: beside the buttons the bubble moves aside, and at the last its words are smaller.
        // (a face beside this one counts too: the bubble was refused for a neighbour's hair, with free wall on the other side.)
        const span = (h) => [placed, faces].flatMap((list) => list.filter((r) => r !== one.face && Math.abs(r.y - at.y - h) < r.halfHeight + h)).reduce(([from, to], r) => (r.x < at.x ? [Math.max(from, r.x + r.halfWidth), to] : [from, Math.min(to, r.x - r.halfWidth)]), [-0.98, 0.98]);
        let units = 1, high = 0;
        for (const [brief, narrow] of tries) {
          figure.brief = brief; figure.narrow = narrow === "fit" ? Math.floor((span(high)[1] - span(high)[0]) / 2 / units) - 52 : narrow;
          if (narrow === "fit" && figure.narrow < 120) { figure.narrow = 0; }
          drawBubble(figure, p, figure.id === focusId, figure.narrow || (first ? readable(depth, viewWidth).room : 464));
          const [wide, tall] = bubbleSize(figure, depth, viewWidth, first), w = wide / (depth * viewWidth), h = tall / (depth * viewHeight), [from, to] = mine ? span(h) : [-1, 1];
          const x = to - from >= 2 * w ? Math.max(from + w, Math.min(to - w, side(at.x, w))) : side(at.x, w);
          units = w / figure.bubble.w; high = h;
          if (room(w, h) && Math.abs(x - at.x) < w && bubbleReadable(figure, w * W) && at.y + 2 * h <= topLimit && !hits(placed, x, at.y + h, w, h) && !hits(faces, x, at.y + h, w, h)) {
            bubbles += 1; count(w, h); figure.bubble.sprite.scale.set(wide, tall, 1); put(one, figure.bubble.sprite, x, at.y + h, w, h); figure.bubbleShown = true;
            if (mine) { neck = { x: one.face.x, y: (one.face.y + at.y) / 2, halfWidth: one.face.halfWidth, halfHeight: Math.max(0, at.y - one.face.y) / 2 }; guarded = one.face; }
            return;
          }
        }
      }
      drawTag(figure, p);
      const w = TAG_PX * F * figure.tag.width / 72 / W, h = TAG_PX * F * figure.tag.tall / 72 / H, x = side(at.x, w), y = Math.max(bottomLimit + h, Math.min(topLimit - h, at.y + h));
      const spot = room(w, h) ? free(x, y, w, h, far, faces) || (first ? free(x, y, w, h, Math.max(W, H), faces) || free(x, y, w, h, Math.max(W, H), []) : null) : null;
      if (spot) {
        count(w, h); figure.tag.sprite.scale.set(TAG_PX * F * 384 / 72 / W * viewWidth, h * viewHeight, 1); put(one, figure.tag.sprite, spot.x, spot.y, w, h); figure.tagShown = true;
        if (one.late >= 0 || one.stuck) { drawLead(one, { ...spot, w, h }, { W, H, viewHeight, right, up }); }
        return;
      }
      if (one.late < 0 && !one.stuck) { return; }
      drawMark(figure, p);
      const mw = 24 * F / W, mh = 24 * F / H, my = Math.max(bottomLimit + mh, Math.min(topLimit - mh, at.y + mh)), mx = side(at.x, mw);
      // Whoever is late or stuck and can be seen never goes without a mark, nor does it stand on another's name or mark: the nearest free place, however
      // far, with a line; where all of them are on somebody's face, on one of those, but never on the visited one.
      const mark = free(mx, my, mw, mh, far, others.concat(kept)) || free(mx, my, mw, mh, Math.max(W, H), others.concat(kept)) || free(mx, my, mw, mh, Math.max(W, H), kept);
      if (mark) { drawLead(one, { ...mark, w: mw, h: mh }, { W, H, viewHeight, right, up }); figure.mark.sprite.scale.set(24 * F / W * viewWidth, 24 * F / H * viewHeight, 1); put(one, figure.mark.sprite, mark.x, mark.y, mw, mh); figure.markShown = true; }
    });
  }
  const homeOf = (label) => (above() && label.over ? label.over : label.home);
  function placeBubbles() {
    camera.updateMatrixWorld();
    const W = canvas.clientWidth || stageWide(), H = canvas.clientHeight || stageHigh();
    const viewHeight = 2 * Math.tan(camera.fov * Math.PI / 360), F = scale(), mostFull = F >= 1.5 ? 3 : FULL_MOST;
    // labels and signs stay clear of the page's own rows of buttons, top and bottom
    const box = canvas.getBoundingClientRect(), bare = carded !== null && cardAt() === "below";       // (the rows are not there while a card from the bottom is open: section 21.6)
    const bandTop = bare ? 2 : hudTop.getBoundingClientRect().bottom - box.top, bandBottom = box.bottom - (bare ? card : hudBottom).getBoundingClientRect().top;
    const topLimit = clearRule ? 1 - 4 / H : 1 - 2 * (Math.max(0, bandTop) + 6) / H, bottomLimit = clearRule ? -1 + 4 / H : -1 + 2 * (Math.max(0, bandBottom) + 6) / H;
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion), up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion);
    const all = [...figures.values()].map((figure) => ({ figure, distance: Math.hypot(figure.x - visitor.x, figure.z - visitor.z, visitor.y - EYE) }))
      .sort((a, b) => a.distance - b.distance);
    focusId = keyboardFocus ? facing() : null;
    // signs keep a readable size: on the screen never smaller than 18 px high and never larger than 30
    labels.forEach((label) => {
      const depth = -homeOf(label).clone().applyMatrix4(camera.matrixWorldInverse).z;
      const pixelsPerMetre = H / (Math.max(0.5, depth) * viewHeight), size = Math.max(18 * F, Math.min(SIGN_MOST * F, 0.65 * pixelsPerMetre)) / (0.65 * pixelsPerMetre);
      label.scale.set(2.6 * size, 0.65 * size, 1);
    });
    const placed = [], sheetBoxes = [];
    // With a clear view there are no rows: names and signs stay clear of each control where it really is, and of an open sheet.
    const pageBox = (keep) => { placed.push({ x: ((keep.left + keep.right) / 2 - box.left) / W * 2 - 1, y: 1 - ((keep.top + keep.bottom) / 2 - box.top) / H * 2, halfWidth: (keep.right - keep.left + 4) / W, halfHeight: (keep.bottom - keep.top + 4) / H, page: true }); };
    if (clearRule) { controlBoxes(true).forEach(pageBox); if (!hint.hidden && getComputedStyle(hint).visibility !== "hidden") { pageBox(hint.getBoundingClientRect()); } if ($("#demo-sign").checkVisibility({ visibilityProperty: true })) { pageBox($("#demo-sign").getBoundingClientRect()); } if (placing.open) { pageBox($(".placing__bar").getBoundingClientRect()); } SHEETS.filter(over).forEach((sheet) => { pageBox(sheet.getBoundingClientRect()); sheetBoxes.push(placed[placed.length - 1]); }); }
    if (!clearRule && viewBox && !viewBox.hidden && !bare) {       // the view buttons are the page's: nothing is written under them
      const keep = viewBox.getBoundingClientRect();
      placed.push({ x: (keep.left + keep.width / 2 - box.left) / W * 2 - 1, y: 1 - (keep.top + keep.height / 2 - box.top) / H * 2, halfWidth: (keep.width + 8) / W, halfHeight: (keep.height + 8) / H, page: true });
    }
    if (built && !clearRule) {       // nothing that is read lies under a joystick or a sheet either (section 16.14)
      [stickPad, lookPad, ...SHEETS].filter((part) => part.getClientRects().length && getComputedStyle(part).visibility !== "hidden").forEach((part) => {
        const keep = part.getBoundingClientRect();
        placed.push({ x: (keep.left + keep.width / 2 - box.left) / W * 2 - 1, y: 1 - (keep.top + keep.height / 2 - box.top) / H * 2, halfWidth: keep.width / W, halfHeight: keep.height / H, page: true });
      });
    }
    let fullCount = 0;
    // A crowded room (spec section 19). Somebody there who is neither late nor blocked is named only where the
    // name fits beside its own figure; the room's sign says how many are there. The order of placing: the
    // person the visitor came to and the one the keyboard is on, everybody who must have a label together
    // with whoever is close, the crowded rooms' signs, and then the rest, the nearest first.
    if (guest && !glide && Math.hypot(visitor.x - guest.x, visitor.z - guest.z) > 0.6) { leaveGuest(); }
    const optional = ({ figure }) => {
      const p = person(figure.id), kind = figure.phase === "still" ? figure.place.kind : "";
      return Boolean(p) && p.late < 0 && p.state !== "blocked" && (F >= 1.15 || (plan.rooms[kind] || 0) >= CROWD) && figure.id !== focusId && figure.id !== carded && !(guest && guest.id === figure.id);
    };
    const first = ({ figure }) => (figure.id === focusId || figure.id === carded || (guest && guest.id === figure.id) ? 0 : 1);
    const musts = all.filter((item) => !optional(item) || item.distance < 5).sort((a, b) => first(a) - first(b));
    const name = (item) => {
      const figure = item.figure, p = person(figure.id), fits24 = optional(item);
      if (fits24 && built && W < 700 && viewMode() === "whole") { return; }       // on a phone the whole plan has no room for the names of a crowd: its sign counts them (B2)
      if (!p || p.state === "off" || item.distance < 1.2) { return; }       // closer than that a label would fill the screen
      const base = new THREE.Vector3(figure.x, 1.85 - 0.3 * figure.sit, figure.z);
      const depth = -base.clone().applyMatrix4(camera.matrixWorldInverse).z;
      if (depth < 0.3) { return; }                                           // behind the visitor
      const at = base.clone().project(camera);
      if (Math.abs(at.x) > 1.15 || Math.abs(at.y) > 1.15) { return; }       // well outside the view
      // a full bubble only for a near figure, and only where it has room: a nearer figure's label is never covered by it
      let full = item.distance <= FULL_NEAR && fullCount < mostFull, halfWidth = 0, halfHeight = 0, sprite, wide = 0, tall = 0;
      const clampX = (half) => Math.max(-0.98 + half, Math.min(0.98 - half, at.x));
      const covers = (cx, cy) => placed.some((r) => Math.abs(r.x - cx) < r.halfWidth + halfWidth && Math.abs(r.y - cy) < r.halfHeight + halfHeight);
      if (full) {
        drawBubble(figure, p, figure.id === focusId);
        [wide, tall] = bubbleSize(figure, depth, viewWidth);
        halfWidth = wide / (depth * viewWidth); halfHeight = tall / (depth * viewHeight);
        full = at.y + 2 * halfHeight <= topLimit && !covers(clampX(halfWidth), at.y + halfHeight);
      }
      if (full) {
        fullCount += 1;
        sprite = figure.bubble.sprite; sprite.scale.set(wide, tall, 1);
      } else {
        drawTag(figure, p);
        const widthPx = TAG_PX * F * 384 / 72, shownPx = TAG_PX * F * figure.tag.width / 72, highPx = TAG_PX * F * figure.tag.tall / 72;
        sprite = figure.tag.sprite; sprite.scale.set(widthPx / W * viewWidth, highPx / H * viewHeight, 1);
        halfWidth = shownPx / W; halfHeight = highPx / H;
      }
      let x = clampX(halfWidth), y = Math.min(topLimit - halfHeight, at.y + halfHeight);
      for (let tries = 0; tries < 12; tries++) {
        const under = placed.find((r) => Math.abs(r.x - x) < r.halfWidth + halfWidth && Math.abs(r.y - y) < r.halfHeight + halfHeight);
        if (!under) { break; }
        y = under.y + under.halfHeight + halfHeight + 0.006;                 // stack it above the one it would cover
      }
      if (y + halfHeight > topLimit + 0.001) {                                           // no room above: go below the lowest one in the way
        y = Math.min(topLimit - halfHeight, at.y + halfHeight);
        for (let tries = 0; tries < 12; tries++) {
          const over = placed.find((r) => Math.abs(r.x - x) < r.halfWidth + halfWidth && Math.abs(r.y - y) < r.halfHeight + halfHeight);
          if (!over) { break; }
          y = over.y - over.halfHeight - halfHeight - 0.006;
        }
      }
      if (fits24 && !full && (Math.abs(y - Math.min(topLimit - halfHeight, at.y + halfHeight)) * H / 2 > 24 * F
        || placed.some((r) => Math.abs(r.x - x) < r.halfWidth + halfWidth && Math.abs(r.y - y) < r.halfHeight + halfHeight))) { return; }
      // Never under the page's own buttons, not even by half (review E7): the nearest free place, or no label at all.
      const clear = (cx, cy) => cy + halfHeight <= topLimit + 0.001 && cy - halfHeight >= bottomLimit - 0.001 && !placed.some((r) => r.page && Math.abs(r.x - cx) < r.halfWidth + halfWidth && Math.abs(r.y - cy) < r.halfHeight + halfHeight);
      if (!clear(x, y)) {
        const must = p.late >= 0 || p.state === "blocked";
        let best = null, over = null;
        for (let cy = topLimit - halfHeight; cy - halfHeight >= bottomLimit; cy -= 0.04) {
          for (let cx = -0.98 + halfWidth; cx <= 0.98 - halfWidth; cx += 0.04) {
            const far = Math.hypot((cx - at.x) * W, (cy - at.y) * H);
            if (!clear(cx, cy)) { continue; }
            if (!covers(cx, cy)) { if (!best || far < best.far) { best = { cx, cy, far }; } } else if (!over || far < over.far) { over = { cx, cy, far }; }
          }
        }
        if (must) { best = best || over; }       // late and stuck keep theirs wherever there is room between the buttons, over another label if need be
        if (!best || (!must && best.far > 240 * F)) { return; }
        x = best.cx; y = best.cy;
      }
      placed.push({ x, y, halfWidth, halfHeight, full });
      sprite.position.copy(base).addScaledVector(right, (x - at.x) * depth * viewWidth / 2).addScaledVector(up, (y - halfHeight - at.y) * depth * viewHeight / 2);
      sprite.visible = true;
      figure.rect = { x, y, halfWidth, halfHeight }; figure.bubbleShown = full; figure.tagShown = !full;
    };
    all.forEach(({ figure }) => {
      if (figure.bubble) { figure.bubble.sprite.visible = false; }
      if (figure.tag) { figure.tag.sprite.visible = false; }
      if (figure.mark) { figure.mark.sprite.visible = false; }
      if (figure.lead) { figure.lead.sprite.visible = false; }
      figure.rect = null; figure.bubbleShown = false; figure.tagShown = false; figure.markShown = false; figure.ahead = false;
    });
    const limits = clearRule ? namesFor(clearRule.kind(W, H)) : null;
    if (clearRule) { placeNames(all, placed, sheetBoxes, limits, { W, H, F, viewHeight, topLimit, bottomLimit, right, up }); } else {
      musts.forEach((item) => {
        name(item);
        if (above() || !guest || guest.id !== item.figure.id) { return; }       // whom the visitor came to: nobody's label lies over them, or a tap on the head opened the card of somebody far behind
        const { x, z, sit } = item.figure, top = new THREE.Vector3(x, 1.72 - 0.33 * sit, z).project(camera), low = new THREE.Vector3(x, 0.95 - 0.33 * sit, z), depth = -low.clone().applyMatrix4(camera.matrixWorldInverse).z;
        low.project(camera);
        if (depth > 0.5) { placed.push({ x: low.x, y: (low.y + top.y) / 2, halfWidth: 0.28 / (depth * viewWidth) * 2, halfHeight: Math.abs(top.y - low.y) / 2, page: false }); }
      });
    }
    // A sign gives way. It is shown whole or not at all: moved in from a screen edge it would cross,
    // moved clear of a label or a nearer sign it would cover, and hidden where its
    // place is outside the view, or where there is no free room for it.
    // At eye level it also gives way to the people themselves: a sign never hides somebody's head (review Z6).
    // From above, on a small plan, it gives way to whoever is late or stuck: under a sign they could be neither seen nor tapped.
    const heads = above() && !clearRule ? [] : all.map(({ figure }) => {
      const p = person(figure.id), high = above();
      if (high && (!p || (p.late < 0 && p.state !== "blocked"))) { return null; }
      const low = new THREE.Vector3(figure.x, high ? 0.3 : 1.15 - 0.33 * figure.sit, figure.z), depth = -low.clone().applyMatrix4(camera.matrixWorldInverse).z;
      if (!p || p.state === "off" || depth < 0.5) { return null; }
      const bottom = low.project(camera), top = new THREE.Vector3(figure.x, 1.75 - 0.33 * figure.sit, figure.z).project(camera);
      return Math.abs(bottom.x) > 1.1 ? null : { x: bottom.x, y: (bottom.y + top.y) / 2, halfWidth: 0.3 / (depth * viewWidth) * 2, halfHeight: Math.abs(top.y - bottom.y) / 2 };
    }).filter(Boolean);
    const bodies = clearRule && above() ? all.filter(({ figure }) => person(figure.id)).map(({ figure }) => {
      const high = new THREE.Vector3(figure.x, 1.75 - 0.33 * figure.sit, figure.z).project(camera), low = new THREE.Vector3(figure.x, 0.4, figure.z).project(camera), side = new THREE.Vector3(figure.x, 1, figure.z).applyMatrix4(camera.matrixWorldInverse).z;
      return { x: (high.x + low.x) / 2, y: (high.y + low.y) / 2, halfWidth: 0.28 / (-side * viewWidth) * 2, halfHeight: Math.abs(high.y - low.y) / 2 };
    }) : [];
    // From above a sign stands over its own room or department, or it waits.
    const astray = (label, x, y) => {
      if (!clearRule || !above() || !label.area) { return false; }
      const [x0, x1, z0, z1] = label.area, floor = [[x0, z0], [x1, z0], [x0, z1], [x1, z1]].map(([fx, fz]) => new THREE.Vector3(fx, 0, fz).project(camera));
      return x < Math.min(...floor.map((v) => v.x)) || x > Math.max(...floor.map((v) => v.x)) || y < Math.min(...floor.map((v) => v.y)) || y > Math.max(...floor.map((v) => v.y));
    };
    const crowdSign = (label) => (plan.rooms[label.room] || 0) >= CROWD;
    const putSigns = (chosen, most) => labels.filter(chosen).map((label) => ({ label, depth: -homeOf(label).clone().applyMatrix4(camera.matrixWorldInverse).z }))
      .sort((one, two) => one.depth - two.depth).forEach(({ label, depth }) => {
        label.visible = false; label.position.copy(homeOf(label)); label.rect = null;
        label.material.depthTest = !above();       // from above a sign shows over the walls; at eye level a wall hides it
        if (depth < 0.5) { return; }
        if (limits && limits.signs <= 0) { return; }
        const at = homeOf(label).clone().project(camera);
        const halfWidth = label.scale.x / (depth * viewWidth), halfHeight = label.scale.y / (depth * viewHeight);
        if (Math.abs(at.x) > 1 || at.y > 1 || at.y < -1 || halfWidth > 0.9) { return; }
        const x = Math.max(-0.98 + halfWidth, Math.min(0.98 - halfWidth, at.x)), first = at.y + halfHeight;
        const start = Math.min(first, topLimit - halfHeight);
        const hit = (y) => placed.concat(heads).find((r) => Math.abs(r.x - x) < r.halfWidth + halfWidth + 0.004 && Math.abs(r.y - y) < r.halfHeight + halfHeight + 0.004);
        const seek = (step) => {       // step up (1) or down (-1) past whatever is in the way; null when the screen runs out
          let y = start;
          for (let tries = 0; tries < most; tries++) {
            const over = hit(y);
            if (!over) { return y + halfHeight <= topLimit + 0.001 && y - halfHeight >= bottomLimit ? y : null; }
            y = over.y + step * (over.halfHeight + halfHeight + 0.008);
          }
          return null;
        };
        // From above a sign goes under the name tag it would cover; at eye level it goes up, clear of the figures.
        let y = above() ? (seek(-1) ?? seek(1)) : (seek(1) ?? seek(-1));
        if (clearRule) {       // it stands at its place or a step beside it, or it waits: no towers, nothing beside the plan; and at eye level never lower, where a wall would cut it
          y = (above() ? [seek(-1), seek(1)] : [seek(1)]).filter((one) => one !== null && Math.abs(one - first) * H / 2 <= clearRule.MOVE.sign * F).sort((a, b) => Math.abs(a - first) - Math.abs(b - first))[0] ?? null;
          if (above()) {       // on nobody, if there is such a place that near
            const onSomebody = (cy) => bodies.some((r) => Math.abs(r.x - x) < r.halfWidth + halfWidth && Math.abs(r.y - cy) < r.halfHeight + halfHeight), most = clearRule.MOVE.sign * F * 2 / H;
            if (y === null || onSomebody(y)) { for (let off = 4 * 2 / H; off <= most; off += 4 * 2 / H) { const better = [first - off, first + off].find((cy) => cy + halfHeight <= topLimit && cy - halfHeight >= bottomLimit && !hit(cy) && !onSomebody(cy)); if (better !== undefined) { y = better; break; } } }
          }
        }
        if (y !== null && astray(label, x, y)) { return; }
        if (limits && y !== null && limits.space < halfWidth * halfHeight) { return; }
        if (y === null || (F > 1 && Math.abs(y - start) * H / 2 > 60 * F)) { return; }       // large text: a sign far from its place would name the wrong one
        label.position.addScaledVector(right, (x - at.x) * depth * viewWidth / 2).addScaledVector(up, (y - first) * depth * viewHeight / 2);
        label.visible = true; label.rect = { x, y, halfWidth, halfHeight };
        placed.push(label.rect);
        if (limits) { limits.signs -= 1; limits.space -= halfWidth * halfHeight; }
      });
    putSigns(crowdSign, 40);
    if (!clearRule) { all.filter((item) => !musts.includes(item)).forEach(name); }
    putSigns((label) => !crowdSign(label), 8);
  }

  // ---- the visitor (spec section 5) ----
  function blocked(x, z, room) {       // `room`: extra clearance, for planning a way that does not graze a corner
    const r = 0.3 + (room || 0);
    return solids.some(([x0, x1, z0, z1]) => x > x0 - r && x < x1 + r && z > z0 - r && z < z1 + r) || rounds.some(([cx, cz, radius]) => Math.hypot(x - cx, z - cz) < radius + r);
  }
  function moveVisitor(dx, dz) {
    const nx = Math.min(EAST, Math.max(0.3, visitor.x + dx));
    const straight = Math.min(23.7, Math.max(0.3, visitor.z + dz));
    if (!blocked(nx, straight)) { visitor.x = nx; visitor.z = straight; return; }       // the step itself is free: take it whole (a way past a corner is)
    // otherwise each direction on its own, so the visitor slides along what is in the way
    if (!blocked(nx, visitor.z)) { visitor.x = nx; }
    const nz = Math.min(23.7, Math.max(0.3, visitor.z + dz));
    if (!blocked(visitor.x, nz)) { visitor.z = nz; }
  }
  // A jump sets the position directly; it is not a step and collision does not touch it.
  function jump(to, done, framed) {       // `framed`: which framed view this is ("above", "ceo"), so that it can be framed again
    walkTo = null; frameOf = framed ? { name: framed, pose: { x: to.x, y: to.y, z: to.z, yaw: to.yaw, pitch: to.pitch } } : null;
    if (still()) { Object.assign(visitor, to); glide = null; if (done) { done(); } invalidate(); return; }
    glide = { from: { ...visitor }, to, clock: 0, done }; invalidate();
  }
  // To a person from the plan, or from far away: no flight, which showed the empty sky or the ground outside the walls on the way. What was
  // seen last stays as a still picture over the scene until the new view is drawn, and then fades. With motion stopped it is a plain cut.
  const FADE = 180, FAR_WAY = 8;       // milliseconds; metres at eye level
  let veil = null, arrived = false;
  // (Without a size it gives its memory back at once: WebKit kept 220 MB after a hundred quick visits.)
  function lift(picture = veil) { if (picture) { picture.width = picture.height = 0; picture.remove(); if (veil === picture) { veil = null; } } }
  function fadeTo(to) {
    lift();
    if (!still() && !firstFrame && !lost) {
      try {
        const box = canvas.getBoundingClientRect(), picture = document.createElement("canvas");
        picture.width = canvas.width; picture.height = canvas.height; picture.className = "veil"; picture.setAttribute("aria-hidden", "true");
        renderer.render(scene, camera); picture.getContext("2d").drawImage(canvas, 0, 0);       // (in one go: afterwards the browser may have emptied it)
        ["left", "top", "width", "height"].forEach((name) => picture.style.setProperty(name, box[name] + "px"));
        canvas.after(picture); veil = picture;
      } catch (error) { lift(); }       // then it is a plain cut
    }
    walkTo = null; frameOf = null; glide = null; Object.assign(visitor, to);
    glideEnded = performance.now(); arrived = true;
    invalidate();
  }
  function fadeVeil() {       // the new view is drawn, also after the card changed the size of the picture
    if (!veil || veil.fading) { return; }
    // Three pictures of its own size, counted here: whether anything else still moves is no matter. (It waited for all to be at rest, and lay
    // over the new view for as long as somebody walked or a key was held.)
    if (veil.size !== sizeSet) { veil.size = sizeSet; veil.drawn = 0; }
    veil.drawn += 1;
    if (veil.drawn < 3) { return; }
    const picture = veil; picture.fading = true;
    if (!picture.animate) { lift(); return; }
    picture.animate([{ opacity: 1 }, { opacity: 0 }], { duration: FADE, fill: "forwards" }).onfinish = () => lift(picture);
  }
  function facing() {       // the figure closest to the centre of the view, within 6 m and 15 degrees
    let best = null, bestAngle = 15 * Math.PI / 180;
    figures.forEach((figure) => {
      const dx = figure.x - visitor.x, dz = figure.z - visitor.z, distance = Math.hypot(dx, dz);
      if (distance > 6 || distance < 0.2) { return; }
      const bearing = Math.atan2(-dx, -dz);
      const angle = Math.abs(turnOf(bearing - visitor.yaw));
      if (angle < bestAngle) { bestAngle = angle; best = figure.id; }
    });
    return best;
  }
  function updateCamera() {
    camera.position.set(visitor.x, visitor.y, visitor.z);
    camera.rotation.set(visitor.pitch, visitor.yaw, 0);
    if (look3d) { setLens(); look3d.raise(visitor.y - EYE); }
    pushPicture();
  }
  // The new look sees the plan from above through a longer lens; on the way down it opens to the one at eye level.
  const eyeLens = () => (camera.aspect < 1 ? 75 : 60);
  function lensFrom(height) { const ground = eyeLens(); return look3d ? ground + (look3d.above(camera.aspect < 1).fov - ground) * Math.min(1, Math.max(0, (height - EYE) / 6)) : ground; }
  function setLens() {
    const fov = lensFrom(visitor.y);
    if (Math.abs(fov - camera.fov) < 1e-6) { return; }
    camera.fov = fov; camera.updateProjectionMatrix(); viewWidth = 2 * Math.tan(fov * Math.PI / 360) * camera.aspect;
  }
  // ---- the person beside the card (section 21.6): the finished picture is slid, the camera is not turned ----
  const tallSheets = Boolean($("[data-tall]", card)), SLIDE = 0.25, CLEAR = 8;
  let slide = { x: 0, y: 0 }, sliding = null, carded = null, cardedFor = "";       // how far the picture is pushed to the side and up, in pixels; whose card is open
  const cardAt = () => (!tallSheets ? "" : (window.innerHeight < 460 ? "beside" : (window.innerWidth < 900 ? "below" : "")));
  function pushPicture() {
    const view = camera.view, W = canvas.clientWidth || stageWide(), H = canvas.clientHeight || stageHigh();
    if (!slide.x && !slide.y) { if (view && view.enabled) { camera.clearViewOffset(); } return; }
    if (!view || !view.enabled || view.offsetX !== slide.x || view.offsetY !== slide.y || view.fullWidth !== W || view.fullHeight !== H) { camera.setViewOffset(W, H, slide.x, slide.y, W, H); }
  }
  function slideTo(to, time) {
    if (still() || !time) { slide = to; sliding = null; } else if (to.x !== slide.x || to.y !== slide.y || sliding) { sliding = { from: slide, to, clock: 0, time }; }
    invalidate();
  }
  // How far the picture has to go so that this person and the label over the head are clear of the open card, seen from
  // where the visitor is or is on the way to. Up until the feet are clear, or only until the label is at the top; never down.
  function wayClear(id) {
    const figure = figures.get(id), p = person(id), where = cardAt(), none = { x: 0, y: 0 };
    if (!figure || !p || !where) { return none; }
    const at = glide ? glide.to : visitor, probe = camera.clone(), area = canvas.getBoundingClientRect(), W = area.width, H = area.height, sheet = card.getBoundingClientRect();
    probe.clearViewOffset(); probe.fov = lensFrom(at.y); probe.position.set(at.x, at.y, at.z); probe.rotation.set(at.pitch, at.yaw, 0); probe.updateProjectionMatrix(); probe.updateMatrixWorld();
    probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
    const spot = (y) => { const v = new THREE.Vector3(figure.x, y, figure.z), depth = -v.clone().applyMatrix4(probe.matrixWorldInverse).z; v.project(probe); return { x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, depth }; };
    const crown = spot(1.85 - 0.3 * figure.sit), feet = spot(0), away = Math.hypot(figure.x - at.x, figure.z - at.z, at.y - EYE);
    if (crown.depth < 0.3) { return none; }
    const tallOfView = 2 * Math.tan(probe.fov * Math.PI / 360), metre = H / (crown.depth * tallOfView);
    let half = 0.3 * metre, high = 0, words = 0.2 * metre;       // `words`: half of what stands at the top, the head or the label over it
    const near = away >= 1.2 && away <= FULL_NEAR;
    const measured = (brief) => {
      figure.brief = brief; figure.narrow = 0;
      drawBubble(figure, p, figure.id === focusId, clearRule ? readable(crown.depth, tallOfView * probe.aspect).room : 464);
      return bubbleSize(figure, crown.depth, tallOfView * probe.aspect, true);
    };
    let [wide, tall] = near ? measured(false) : [0, 0];
    // The face comes before the sentence: where both do not fit over a card from the bottom, the bubble is its name line.
    // (the label stays under the buttons at the top where it is wide enough to meet them: large text, or a small phone)
    const roofOver = (half) => Math.max(CLEAR, ...(clearRule ? controlBoxes(true).map(onStage).filter((box) => box.top < H / 3 && box.right + 4 > crown.x - half && box.left - 4 < crown.x + half).map((box) => box.bottom - area.top + 6) : []));
    if (near && clearRule && where === "below" && crown.y - tall * metre - roofOver(wide * metre / 2) < spot(1.38 - 0.33 * figure.sit).y - (sheet.top - area.top - 2)) { [wide, tall] = measured(true); }
    if (near && (!clearRule || bubbleReadable(figure, wide * metre))) {
      half = Math.max(half, wide * metre / 2); words = Math.max(words, wide * metre / 2); high = tall * metre;
    } else if (away > FULL_NEAR || clearRule) {       // (with a clear view the person of the card has a name however near)
      drawTag(figure, p);
      half = Math.max(half, TAG_PX * scale() * figure.tag.width / 72 / 2); words = Math.max(words, TAG_PX * scale() * figure.tag.width / 72 / 2); high = TAG_PX * scale() * figure.tag.tall / 72;
    }
    const reach = (wanted, most) => Math.max(0, Math.min(wanted, most));
    if (where === "below") {
      return { x: 0, y: reach((feet.depth < 0.1 ? Infinity : feet.y) - (sheet.top - area.top - CLEAR), crown.y - high - roofOver(words)) };
    }
    if (sheet.left - area.left > 1) { return { x: reach(crown.x + half - (sheet.left - area.left - CLEAR), crown.x - half - CLEAR), y: 0 }; }
    const back = reach(sheet.right - area.left + CLEAR - (crown.x - half), W - CLEAR - (crown.x + half));
    return { x: back ? -back : 0, y: 0 };
  }
  const shapeOfView = () => [window.innerWidth, window.innerHeight > window.innerWidth, scale()].join();
  function clearCard(id, time) { figures.forEach((figure) => { figure.brief = false; figure.narrow = 0; }); carded = id; cardedFor = shapeOfView(); slideTo(wayClear(id), time); }
  // The phone was turned or the text size changed. (Not when only the browser's bar came or went.)
  function clearAgain() { if (carded !== null && card.open && cardedFor !== shapeOfView()) { clearCard(carded, 0); } }
  function toScreen(x, y, z) {
    const v = new THREE.Vector3(x, y, z).project(camera), box = canvas.getBoundingClientRect();
    return { x: box.left + (v.x + 1) / 2 * box.width, y: box.top + (1 - v.y) / 2 * box.height, behind: v.z > 1 };
  }
  // How far along a ray somebody's body is met: the head, the trunk with the arms, and the legs, as they are drawn
  // and turned; Infinity when the ray passes them by. (It was one box 0.8 m wide, and in the break corner people
  // stand 0.85 m apart: a tap often opened the neighbour's card.)
  function bodyHit(figure, ray) {
    const turn = new THREE.Matrix4().makeRotationY(figure.yaw).setPosition(figure.x, 0, figure.z).invert(), local = ray.clone().applyMatrix4(turn);
    const down = 0.33 * figure.sit, sits = figure.sit >= 0.5, meet = new THREE.Vector3();
    const boxes = [[0.28, 0.8 - down, 1.37 - down, -0.2, 0.2], sits ? [0.16, 0, 0.6, -0.1, 0.5] : [0.16, 0, 0.8, -0.1, 0.1]];
    if (sits) { boxes.push([0.28, 0.7, 1.02, 0, 0.45]); }       // the arms, forward on the keyboard
    let nearest = Infinity;
    const met = (point) => { if (point) { nearest = Math.min(nearest, point.distanceTo(local.origin)); } };
    met(local.intersectSphere(new THREE.Sphere(new THREE.Vector3(0, 1.52 - down, 0), 0.17), meet));
    boxes.forEach(([half, y0, y1, z0, z1]) => met(local.intersectBox(new THREE.Box3(new THREE.Vector3(-half, y0, z0), new THREE.Vector3(half, y1, z1)), meet)));
    return nearest;
  }
  // What is under a finger: what is seen there. In this order:
  // 1. what is drawn over everything: a name tag, and from above a sign;
  // 2. the nearest of the people, bubbles and signs that the ray really meets (somebody the visitor was just
  //    taken to comes before a sign, so a tap on them never walks away);
  // 3. nothing was met: the person whose place is within a finger's width, so somebody alone or far away is easy to press.
  function under(clientX, clientY) {
    const box = canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2((clientX - box.left) / box.width * 2 - 1, -((clientY - box.top) / box.height * 2 - 1));
    const caster = new THREE.Raycaster();
    caster.setFromCamera(ndc, camera);
    const ray = caster.ray, most = above() ? 200 : 14;
    const on = (rect) => Boolean(rect) && Math.abs(ndc.x - rect.x) <= rect.halfWidth && Math.abs(ndc.y - rect.y) <= rect.halfHeight;
    const every = [...figures.values()].map((figure) => ({ figure, away: Math.hypot(figure.x - visitor.x, figure.z - visitor.z, visitor.y - EYE) }))
      .sort((a, b) => a.away - b.away), near = every.filter(({ away }) => away <= most);
    const signs = labels.filter((label) => label.visible && on(label.rect));
    let reached = null;
    if (above()) {       // seen from up there people are small: a press within reach of somebody late or stuck is theirs, unless somebody else is nearer to it (M1)
      reached = near.map(({ figure }) => { const middle = toScreen(figure.x, figure.sit >= 0.5 ? 0.75 : 0.9, figure.z), p = person(figure.id); return { id: figure.id, away: Math.hypot(middle.x - clientX, middle.y - clientY), need: Boolean(p) && (p.late >= 0 || p.state === "blocked") }; }).sort((a, b) => a.away - b.away)[0];
      if (reached && reached.need && reached.away <= 14) { return { id: reached.id, ray }; }
    }
    const tag = every.find(({ figure }) => (figure.tagShown || figure.markShown) && on(figure.rect));
    if (tag) { return { id: tag.figure.id, ray }; }
    if (above()) {       // a figure is itself wherever it is touched, seated or standing, also where a sign's edge lies on it (it led to the desk instead)
      const body = near.map(({ figure }) => ({ id: figure.id, at: bodyHit(figure, ray) })).filter((one) => one.at < Infinity).sort((a, b) => a.at - b.at)[0];
      if (body) { return { id: body.id, ray }; }
      if (signs.length) { return reached && reached.away <= 6 ? { id: reached.id, ray } : { sign: signs[0], ray }; }       // (and so close to one that a finger means them: there they are a few px wide)
    }
    const reach = (mesh) => mesh.position.distanceTo(camera.position), met = [], screen = newWall && !above() ? onScreen(ray) : null;
    near.forEach(({ figure }) => {
      const body = bodyHit(figure, ray), isGuest = Boolean(guest) && guest.id === figure.id;
      if (body < Infinity) { met.push({ id: figure.id, at: body, isGuest }); }
      if (figure.bubbleShown && on(figure.rect)) { met.push({ id: figure.id, at: reach(figure.bubble.sprite), isGuest }); }
    });
    met.sort((a, b) => a.at - b.at);
    const sign = signs.sort((a, b) => reach(a) - reach(b))[0];
    if (screen && (!met.length || screen.at < met[0].at) && (!sign || screen.at < reach(sign))) { return { screen, ray }; }
    if (met.length && (!sign || met[0].isGuest || met[0].at <= reach(sign))) { return { id: met[0].id, ray }; }
    if (sign) { return { sign, ray }; }
    let closest = null, least = Infinity;
    near.forEach(({ figure }) => {
      const middle = toScreen(figure.x, figure.sit >= 0.5 ? 0.75 : 0.9, figure.z);
      const inBox = ray.intersectsBox(new THREE.Box3(new THREE.Vector3(figure.x - 0.4, 0, figure.z - 0.4), new THREE.Vector3(figure.x + 0.4, 1.9, figure.z + 0.4)));
      const away = Math.hypot(middle.x - clientX, middle.y - clientY);
      if (!middle.behind && away < least && (inBox || away <= (above() ? 12 : 22))) { closest = figure.id; least = away; }
    });
    return { id: closest, ray };
  }
  function tap(clientX, clientY) {
    const found = under(clientX, clientY);
    if (found.id) { openCard(found.id, canvas); return; }
    if (found.screen) { pressScreen(found.screen.hit); return; }
    // A tap on a sign goes to what it names: into the room (its sign hangs at its door), or to the department's desks.
    if (found.sign) {
      const named = found.sign, spot = named.goal || { x: named.home.x, z: Math.abs(named.home.z - 6) < 0.01 ? 3.8 : named.home.z };
      if (above()) { toFloor(spot.x, spot.z); return; }
      const way = findWay(visitor, spot);
      if (way.length) { walkTo = { ...way[0], rest: way.slice(1), stuck: 0 }; if (still()) { for (let i = 0; i < 1200 && walkTo; i++) { walkStep(0.05); } walkTo = null; } invalidate(); }
      return;
    }
    if (above()) {                  // from above, a tap on the floor goes down to that spot
      const spot = found.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
      if (spot && spot.x > -1 && spot.x < ROOM_WIDTH + 1 && spot.z > -1 && spot.z < 25) { toFloor(spot.x, spot.z); }
      return;
    }
    if (sticksShown()) { return; }       // with the joysticks there, a tap on the floor does not walk
    const point = found.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
    if (!point) { return; }
    // The walk goes round walls, desks and dividers and through the doors (the operator's phone,
    // 2026-12-29: a straight line stopped at the first wall, so a room could not be walked into).
    const way = findWay(visitor, { x: Math.min(EAST, Math.max(0.3, point.x)), z: Math.min(23.7, Math.max(0.3, point.z)) });
    if (!way.length) { return; }
    walkTo = { ...way[0], rest: way.slice(1), stuck: 0 };
    if (still()) {      // an instant cut, to the nearest free point on the way
      for (let i = 0; i < 1200 && walkTo; i++) { walkStep(0.05); }
      walkTo = null;
    }
    invalidate();
  }
  // The way from one spot to another: the shortest path over a grid of 0.4 m squares that are free
  // to stand on, then straightened wherever a straight walk is free. A spot that is not free (inside
  // a desk, behind a wall's edge) is replaced by the nearest free square.
  const CELL = 0.4, COLS = Math.round(ROOM_WIDTH / CELL), ROWS = 60;
  const middle = (cell) => ({ x: (cell % COLS + 0.5) * CELL, z: (Math.floor(cell / COLS) + 0.5) * CELL });
  const cellOf = (x, z) => Math.min(ROWS - 1, Math.max(0, Math.floor(z / CELL))) * COLS + Math.min(COLS - 1, Math.max(0, Math.floor(x / CELL)));
  const standable = (cell) => { const m = middle(cell); return m.x >= 0.3 && m.x <= EAST && m.z >= 0.3 && m.z <= 23.7 && !blocked(m.x, m.z, 0.04); };
  function clearLine(a, b) {
    const length = Math.hypot(b.x - a.x, b.z - a.z), steps = Math.max(1, Math.ceil(length / 0.12));
    for (let i = 1; i <= steps; i++) { if (blocked(a.x + (b.x - a.x) * i / steps, a.z + (b.z - a.z) * i / steps, 0.04)) { return false; } }
    return true;
  }
  function spread(first, wanted) {       // breadth first from one square: over free squares, or over any square to the nearest free one
    const from = new Int32Array(COLS * ROWS).fill(-1), queue = [first];
    from[first] = first;
    for (let head = 0; head < queue.length; head++) {
      const cell = queue[head], col = cell % COLS, row = Math.floor(cell / COLS);
      if (wanted(cell)) { return { from, found: cell }; }
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const c = col + dc, r = row + dr, next = r * COLS + c;
        if (c < 0 || c >= COLS || r < 0 || r >= ROWS || from[next] >= 0) { continue; }
        if (wanted === standable) { from[next] = cell; queue.push(next); continue; }
        if (!standable(next) || (dc && dr && (!standable(row * COLS + c) || !standable(r * COLS + col)))) { continue; }       // no cutting a corner
        from[next] = cell; queue.push(next);
      }
    }
    return { from, found: -1 };
  }
  function findWay(start, goal) {
    if (clearLine(start, goal) && !blocked(goal.x, goal.z)) { return [goal]; }
    const first = spread(cellOf(start.x, start.z), standable).found, last = spread(cellOf(goal.x, goal.z), standable).found;
    if (first < 0 || last < 0) { return []; }
    const search = spread(first, (cell) => cell === last);
    if (search.found < 0) { return []; }
    const cells = [];
    for (let cell = last; cell !== first; cell = search.from[cell]) { cells.push(cell); }
    const points = cells.reverse().map(middle);
    if (!blocked(goal.x, goal.z) && points.length && clearLine(points[points.length - 1], goal)) { points.push(goal); }
    const way = [];
    let here = { x: start.x, z: start.z }, i = 0;
    while (i < points.length) {       // walk straight to the furthest point that can be seen from here
      let far = i;
      for (let k = points.length - 1; k > i; k--) { if (clearLine(here, points[k])) { far = k; break; } }
      way.push(points[far]); here = points[far]; i = far + 1;
    }
    return way;
  }
  // Where the visitor is put down by a jump: the wanted spot when it is free and has a way to the
  // entrance, otherwise the nearest square that is and does (review Z2: a jump to an employee could
  // end inside a chair, and no direction led out). `from`: a person not to stand on top of.
  let reach = null;       // every square that can be walked to from the entrance; worked out again when the furniture changes
  function landing(x, z, from) {
    // Not on top of anybody, and for a visit with nobody standing between, so that the person visited is the one
    // seen and tapped. In a full break corner such a spot is small: it is looked for every 10 cm, 0.35 m clear of
    // everybody on the line of sight. Where there is none, a step closer to the person is better than somebody in front;
    // and where that is not free either, the spot with the most room on the line.
    const others = Object.entries(plan.places).filter(([, place]) => place !== from).map(([, place]) => place);
    const free = (m) => others.every((o) => Math.hypot(m.x - o.x, m.z - o.z) >= (from ? 0.5 : 0.6));
    const room = (m) => (from ? others.reduce((least, o) => {       // m between the line of sight and whoever stands nearest to it, at most 0.35
      const dx = from.x - m.x, dz = from.z - m.z, along = ((o.x - m.x) * dx + (o.z - m.z) * dz) / (dx * dx + dz * dz);
      return along <= 0 || along >= 1 ? least : Math.min(least, Math.hypot(m.x + along * dx - o.x, m.z + along * dz - o.z));
    }, 0.35) : 0.35);
    const clear = (m) => room(m) >= 0.35;
    const want = { x: Math.min(EAST, Math.max(0.3, x)), z: Math.min(23.7, Math.max(0.3, z)) };
    if (!reach) { reach = spread(cellOf(START.x, START.z), () => false).from; }
    const near = (m) => Boolean(from) && Math.hypot(m.x - from.x, m.z - from.z) < 1.4;
    if (!blocked(want.x, want.z, 0.04) && reach[cellOf(want.x, want.z)] >= 0 && !near(want) && free(want) && clear(want)) { return want; }
    let best = null, least = Infinity;
    if (from) {       // 2 m away or more when such a spot exists, so the whole person is in view
      for (let i = -40; i <= 40; i++) {
        for (let k = -40; k <= 40; k++) {
          const m = { x: from.x + i / 10, z: from.z + k / 10 }, apart = Math.hypot(i, k);
          let away = Math.hypot(m.x - want.x, m.z - want.z) + (apart < 14 ? 20 : (apart < 20 ? 10 : 0));
          if (away >= least || apart < 10 || m.x < 0.3 || m.x > EAST || m.z < 0.3 || m.z > 23.7 || reach[cellOf(m.x, m.z)] < 0 || !free(m)) { continue; }
          away += (0.35 - room(m)) * 1000;
          if (away < least && !blocked(m.x, m.z, 0.04)) { least = away; best = m; }
        }
      }
      if (best) { return best; }
    }
    for (let cell = 0; cell < COLS * ROWS; cell++) {
      if (reach[cell] < 0) { continue; }
      const m = middle(cell), away = Math.hypot(m.x - want.x, m.z - want.z) + (free(m) ? 0 : 200) + (clear(m) ? 0 : 100);
      if (away < least && !near(m)) { least = away; best = m; }
    }
    return best || { x: START.x, z: START.z };
  }
  // Beside a desk (the usability review of 2026-12-30: from the front there was the back of a monitor, and a small head over it).
  // Where one can stand, near enough for the face, on the side toward which the person looks, with nobody and no monitor on the
  // line. Whoever sits there turns the head to the visitor. null: no such spot, and the visit is made as anywhere else.
  function beside(place) {
    const others = Object.values(plan.places).filter((one) => one !== place), screens = plan.desks.filter((desk) => Math.hypot(desk.x - place.x, desk.desk - place.z) < 4);
    if (!reach) { reach = spread(cellOf(START.x, START.z), () => false).from; }
    const gap = (m, o) => { const dx = place.x - m.x, dz = place.z - m.z, along = ((o.x - m.x) * dx + (o.z - m.z) * dz) / (dx * dx + dz * dz); return along <= 0 || along >= 1 ? 9 : Math.hypot(m.x + along * dx - o.x, m.z + along * dz - o.z); };
    let best = null, least = Infinity;
    for (let i = -24; i <= 24; i++) {
      for (let k = -24; k <= 24; k++) {
        const m = { x: place.x + i / 10, z: place.z + k / 10 }, away = Math.hypot(i, k) / 10, aside = Math.abs(turnOf(Math.atan2(i, k) - place.face));
        if (away < 1.2 || away > 2.4 || aside > 1.75 || m.x < 0.3 || m.x > EAST || m.z < 0.3 || m.z > 23.7) { continue; }
        const cost = Math.abs(away - 1.6) * 1.5 + Math.abs(aside - 1) + (i < 0 ? 0.01 : 0);
        if (cost >= least || blocked(m.x, m.z, 0.04) || reach[cellOf(m.x, m.z)] < 0) { continue; }
        if (others.some((o) => Math.hypot(m.x - o.x, m.z - o.z) < 0.5 || gap(m, o) < 0.35) || screens.some((desk) => gap(m, { x: desk.x, z: desk.desk }) < 0.3)) { continue; }
        least = cost; best = m;
      }
    }
    return best;
  }
  function leaveGuest() {
    const figure = guest && figures.get(guest.id);
    guest = null;
    if (figure && figure.id !== carded) { figure.brief = false; figure.narrow = 0; }
    if (figure && figure.gaze) { figure.gaze = 0; pose(figure); }
  }
  // Arrived: when somebody is near but outside the view, the view turns to the nearest one (review B1: a walk to a desk could
  // end with the back to whoever sits there).
  function faceSomebody() {
    if (!built) { return; }
    const near = [...figures.values()].map((f) => ({ f, d: Math.hypot(f.x - visitor.x, f.z - visitor.z) })).filter(({ d }) => d > 0.5 && d < 4.5).sort((a, b) => a.d - b.d);
    const off = ({ f }) => Math.abs(turnOf(Math.atan2(-(f.x - visitor.x), -(f.z - visitor.z)) - visitor.yaw));
    const half = Math.atan(Math.tan(eyeLens() * Math.PI / 360) * camera.aspect) * 0.8;
    if (!near.length || near.some((one) => off(one) < half)) { return; }
    const { f } = near[0], to = { ...visitor, yaw: Math.atan2(-(f.x - visitor.x), -(f.z - visitor.z)) };
    if (still()) { Object.assign(visitor, to); } else { glide = { from: { ...visitor }, to, clock: 0, time: 0.4, small: true }; }
  }
  function walkStep(dt) {
    const dx = walkTo.x - visitor.x, dz = walkTo.z - visitor.z, distance = Math.hypot(dx, dz), step = Math.min(distance, 3 * dt);
    if (distance < 0.05) { walkTo = walkTo.rest.length ? { ...walkTo.rest[0], rest: walkTo.rest.slice(1), stuck: 0 } : null; if (!walkTo) { faceSomebody(); } return; }
    const before = { x: visitor.x, z: visitor.z };
    if (distance > 0.8) {       // look where the walk is going, at most 140 degrees a second
      const turn = turnOf(Math.atan2(-dx, -dz) - visitor.yaw), most = 140 * Math.PI / 180 * dt;
      visitor.yaw += Math.max(-most, Math.min(most, turn));
    }
    moveVisitor(dx / distance * step, dz / distance * step);
    walkTo.stuck = Math.hypot(visitor.x - before.x, visitor.z - before.z) < step * 0.2 ? walkTo.stuck + dt : 0;
    if (walkTo.stuck > 1) { walkTo = null; }
  }
  let pointer = null;
  // Dragging (the operator's report from a real phone, 2026-12-29). At eye level the view turns
  // toward the drag: drag left and the visitor looks left. From above the plan is held like a map:
  // it moves with the finger, and two fingers (or the wheel) zoom. One setting, "invert drag",
  // remembered on the device, flips both. Mouse and finger behave the same way.
  const touches = new Map();
  let apartBefore = 0;
  const fingersApart = () => { const [a, b] = [...touches.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const lookDown = (v) => Math.max(0.2, Math.sin(-v.pitch));
  function groundCentre(v) {       // the spot on the floor in the middle of the view from above
    const reach = v.y / Math.tan(Math.max(0.2, -v.pitch));
    return { x: v.x - Math.sin(v.yaw) * reach, z: v.z - Math.cos(v.yaw) * reach, reach };
  }
  function panned(v, dx, dy) {     // where the visitor is when the plan has moved by (dx, dy) pixels on the screen
    const H = canvas.clientHeight || stageHigh();
    const metres = (v.y / lookDown(v)) * 2 * Math.tan(camera.fov * Math.PI / 360) / H;
    const sin = Math.sin(v.yaw), cos = Math.cos(v.yaw), centre = groundCentre(v);
    const mx = -cos * dx * metres - sin * dy * metres / lookDown(v), mz = sin * dx * metres - cos * dy * metres / lookDown(v);
    const x = Math.min(ROOM_WIDTH, Math.max(0, centre.x + mx)), z = Math.min(24, Math.max(0, centre.z + mz));       // the plan never leaves the view
    return { ...v, x: v.x + x - centre.x, z: v.z + z - centre.z };
  }
  const panAbove = (dx, dy) => { Object.assign(visitor, panned(visitor, dx, dy)); glide = null; invalidate(); };
  // From the whole plan in view down to a quarter of that distance.
  function zoomLimits(v) { const far = wholePose(), whole = far.y / Math.sin(-far.pitch); return { whole, least: Math.max(whole / 4, 3.2 / lookDown(v)) }; }
  function zoomed(v, factor) {    // factor above 1 moves away, below 1 moves closer, the middle of the view stays put
    const centre = groundCentre(v), { whole, least } = zoomLimits(v);
    const y = Math.min(whole, Math.max(least, v.y / lookDown(v) * factor)) * lookDown(v), reach = y / Math.tan(Math.max(0.2, -v.pitch));
    return { ...v, y, x: centre.x + Math.sin(v.yaw) * reach, z: centre.z + Math.cos(v.yaw) * reach };
  }
  const zoomAbove = (factor) => { Object.assign(visitor, zoomed(visitor, factor)); glide = null; invalidate(); };
  // The whole plan's place for this size of the view, worked out once for each size.
  let wholeFor = "", wholeAt = null;
  function wholePose() { const size = [camera.aspect, canvas.clientHeight || stageHigh(), aroundPlan()].join("/"); if (!wholeAt || wholeFor !== size) { wholeFor = size; wholeAt = overviewPose(); } return wholeAt; }

  // ---- one press, one step (section 20.7): the buttons in the corner, and the same by keys ----
  const RAD = Math.PI / 180, PITCH = [-35 * RAD, 20 * RAD];
  let arriving = false;       // on the way to the CEO's screen: the controls are already those of eye level, so the view is framed clear of them
  const viewMode = () => { if (arriving) { return "eye"; } if (!above()) { return "eye"; } const v = glide ? glide.to : visitor; return v.y <= EYE + 0.5 ? "eye" : (v.y / lookDown(v) < zoomLimits(v).whole * 0.985 ? "zoomed" : "whole"); };
  function stepTo(v, way) {       // where one press leads from `v`
    const W = canvas.clientWidth || stageWide(), H = canvas.clientHeight || stageHigh(), turn = { left: 1, right: -1 }[way] || 0, tilt = { up: 1, down: -1 }[way] || 0;
    if (v.y > EYE + 0.5) {
      if (way === "in") { return zoomed(v, 1 / 1.4); }
      if (way === "out") { const to = zoomed(v, 1.4); return to.y / lookDown(to) >= zoomLimits(v).whole * 0.985 ? { ...v, ...wholePose() } : to; }
      return panned(v, turn * W / 3, tilt * H / 3);
    }
    return { ...v, yaw: v.yaw + turn * 30 * RAD, pitch: Math.min(PITCH[1], Math.max(PITCH[0], v.pitch + tilt * 10 * RAD)) };
  }
  const far = (a, b) => Math.max(Math.abs(a.x - b.x), Math.abs(a.y - b.y), Math.abs(a.z - b.z), Math.abs(a.yaw - b.yaw) * 5, Math.abs(a.pitch - b.pitch) * 5) > 0.05;
  function press(way) {
    const from = glide ? glide.to : visitor, to = stepTo(from, way);       // a press during a step adds the next one
    walkTo = null;
    if (!far(from, to)) { return; }
    if (still()) { Object.assign(visitor, to); glide = null; } else { glide = { from: { ...visitor }, to, clock: 0, time: 0.2, small: true, done: glide && glide.done }; }
    invalidate();
  }
  // What each button does now, and which of them can do no more.
  let viewShown = "";
  function drawView() {
    if (!viewBox) { return; }
    const mode = viewMode(), v = glide ? glide.to : visitor;
    if (mode !== viewShown || viewBox.getAttribute("data-mode") !== mode) {       // (the phone was turned: the buttons were set out for the view before it was framed again)
      viewShown = mode;
      const had = viewBox.contains(document.activeElement) ? document.activeElement : null;
      viewBox.querySelectorAll("[data-view]").forEach((button) => {
        const way = button.getAttribute("data-view"), zoom = way === "in" || way === "out";
        show(button, zoom ? mode !== "eye" : mode !== "whole");
        if (!zoom) { setAttr(button, "aria-label", t(mode === "eye" ? { left: "view_turn_left", right: "view_turn_right", up: "view_look_up", down: "view_look_down" }[way] : "view_plan_" + way)); }
      });
      fitSticks();
      if (had && had.hidden) { const next = viewBox.querySelector('[data-view="in"]:not([hidden]), [data-view="up"]:not([hidden])'); if (next) { next.focus(); } }
    }
    viewBox.querySelectorAll("[data-view]:not([hidden])").forEach((button) => setAttr(button, "aria-disabled", String(!far(v, stepTo(v, button.getAttribute("data-view"))))));
    if (viewInMenu && !viewInMenu.hidden) {       // the same, in words
      viewBox.querySelectorAll("[data-view]").forEach((one) => {
        const button = $('[data-turn="' + one.getAttribute("data-view") + '"]', viewInMenu);
        show(button, !one.hidden); setText(button, one.getAttribute("aria-label") || ""); setAttr(button, "aria-disabled", one.getAttribute("aria-disabled") || "false");
      });
    }
  }
  // The browser's own answer to a finger on the scene (an iPhone's magnifier, a late click) is not
  // wanted. Taps and drags here are pointer events, which this does not stop.
  canvas.addEventListener("touchstart", (event) => { if (event.cancelable) { event.preventDefault(); } }, { passive: false });       // (a touch on the very edge belongs to the browser)
  canvas.addEventListener("pointerdown", (event) => {
    keyboardFocus = false;
    if (event.isPrimary) { touches.clear(); }       // a first finger: whatever was not reported as lifted is gone
    touches.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (touches.size === 1) {
      pointer = { id: event.pointerId, x: event.clientX, y: event.clientY, lastX: event.clientX, lastY: event.clientY, dragged: false };
    } else {
      if (pointer) { pointer.dragged = true; }       // two fingers are never a tap
      apartBefore = fingersApart();
    }
    try { canvas.setPointerCapture(event.pointerId); } catch (error) { /* the drag still works while the finger stays on the scene */ }
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!touches.has(event.pointerId)) { return; }
    touches.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (touches.size >= 2) {
      const apart = fingersApart();
      if (above() && apartBefore > 10 && apart > 10) { zoomAbove(apartBefore / apart); }
      apartBefore = apart;
      if (pointer && event.pointerId === pointer.id) { pointer.lastX = event.clientX; pointer.lastY = event.clientY; }
      return;
    }
    if (!pointer || event.pointerId !== pointer.id) { return; }
    if (!pointer.dragged && Math.hypot(event.clientX - pointer.x, event.clientY - pointer.y) > 8) { pointer.dragged = true; }
    if (pointer.dragged) {
      const way = drag.invert ? -1 : 1, dx = way * (event.clientX - pointer.lastX), dy = way * (event.clientY - pointer.lastY);
      if (above()) {
        panAbove(dx, dy);
      } else {
        visitor.yaw -= dx * 0.25 * Math.PI / 180;
        visitor.pitch = Math.min(20 * Math.PI / 180, Math.max(-35 * Math.PI / 180, visitor.pitch - dy * 0.2 * Math.PI / 180));
        walkTo = null; invalidate();
      }
    }
    pointer.lastX = event.clientX; pointer.lastY = event.clientY;
  });
  canvas.addEventListener("wheel", (event) => { if (above()) { event.preventDefault(); zoomAbove(Math.exp(Math.max(-300, Math.min(300, event.deltaY)) * 0.003)); } }, { passive: false });
  const endPointer = (event) => {
    touches.delete(event.pointerId);
    if (!pointer || event.pointerId !== pointer.id) { return; }
    const wasTap = !pointer.dragged && event.type === "pointerup";
    pointer = null;
    if (wasTap) { try { tap(event.clientX, event.clientY); } catch (error) { scriptFault("a tap failed", error); } }
  };
  canvas.addEventListener("pointerup", endPointer); canvas.addEventListener("pointercancel", endPointer);
  canvas.addEventListener("lostpointercapture", (event) => { touches.delete(event.pointerId); if (pointer && pointer.id === event.pointerId) { pointer = null; } });
  const MOVE_KEYS = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "KeyW", "KeyA", "KeyS", "KeyD"];
  canvas.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey) { return; }       // the browser's own keys: Alt and an arrow goes back (accessibility review)
    keyboardFocus = true;
    const way = event.shiftKey ? { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right" }[event.code] : null;
    const zoom = above() ? { "+": "in", "=": "in", "-": "out", "\u2212": "out" }[event.key] : null;
    if (way || zoom) { event.preventDefault(); press(way || zoom); return; }
    if (["PageDown", "PageUp"].includes(event.code) && wall && newWall && (inCeoRoom() || (frameOf && frameOf.name === "ceo" && unmoved()))) {       // the screen's pages; on the way in too: the view already goes there
      const hit = wall.hits.find((one) => one.kind === "page" && (event.code === "PageUp" ? one.id === "back" : one.id !== "back"));
      event.preventDefault(); if (hit) { turnScreen(hit.to); } return;
    }
    if (MOVE_KEYS.includes(event.code)) { keys.add(event.code); walkTo = null; event.preventDefault(); invalidate(); }
    if (event.code === "Enter" || event.code === "Space") {
      event.preventDefault();
      const id = facing();
      if (id) { openCard(id, canvas); }
    }
    invalidate();
  });
  canvas.addEventListener("keyup", (event) => { keys.delete(event.code); });
  canvas.addEventListener("blur", () => { keys.clear(); keyboardFocus = false; invalidate(); });

  // ---- frames: drawn only when something changes ----
  // WebKit may go on showing the picture before the last one until another is drawn, for seconds: the empty office after the phone was turned,
  // the old page of the CEO's screen, the blurred picture after a movement. So there is one rule and one place for it: whatever asks for a
  // picture, two more follow the one at which everything has come to rest.
  function next() { if (!frame && !document.hidden && !lost) { frame = window.requestAnimationFrame(draw); } }
  function invalidate() { freshFrames = 2; next(); }
  // Another size empties the canvas, and WebKit does not show the first picture that is drawn on the new one: after the phone was
  // turned the office stayed empty until the next look at the board (the mobile tester, 2026-12-30; like Z3 at the opening). So the
  // size is set only when it is another one, and then more than one frame is drawn, and one more a little later for a phone that is slow to turn.
  let sizeSet = "", laterFrame = null;
  function drawAfresh() {
    invalidate();
    window.clearTimeout(laterFrame); laterFrame = window.setTimeout(() => { resize(); invalidate(); }, 250);
  }
  function resize() {
    const width = canvas.clientWidth || stageWide(), height = canvas.clientHeight || stageHigh();
    pixelRatio = fullRatio(width, height);
    const size = [width, height, pixelRatio].join();
    if (size !== sizeSet) { sizeSet = size; renderer.setPixelRatio(pixelRatio); renderer.setSize(width, height, false); drawAfresh(); }
    camera.aspect = width / height; camera.fov = eyeLens(); camera.updateProjectionMatrix();
    viewWidth = 2 * Math.tan(camera.fov * Math.PI / 360) * camera.aspect;       // how wide the view is, per metre of distance
    if (look3d) { setLens(); }
    if (newWall && wall) { drawScreen(); }       // (a page of everybody is as long as what is before the visitor)
  }
  // ---- how sharp: all of the screen's pixels at rest, fewer only while the view moves and only where that is really slow ----
  // A smaller picture is drawn beside and then put on the whole canvas, its edges smoothed. The canvas itself keeps its size: another size
  // empties it, and WebKit shows it empty for a moment. Slowness is what the middle one of many pictures says while the view moves. An average
  // of 60 was asked before, which a few long stops, the first second of the page or a steady 30 a second made "slow", and nothing raised it
  // again: the office stayed blurred for good on a quick phone (the operator's, 2026-12-31).
  const SLOW = 42, QUICK = 36, STOP = 250, OPENING = 3000, JUDGED = 30, LOWER = [2, 1.5, 1];       // milliseconds for a picture (a single longer gap is no drawing: a rebuild, a tab behind), after the opening; how many are looked at together; pixels for one
  const pace = { level: 0, times: [], good: 0, patience: 3, tried: 0, stopped: false };       // `patience`: so many quick rounds before it is sharper again; doubled when that was too much
  let small = null, seenFrom = "", drawnRatio = 0, openedAt = 0;
  const levels = () => [pixelRatio, ...LOWER.filter((ratio) => ratio < pixelRatio - 0.01)];
  function judge(milliseconds) {
    pace.times.push(milliseconds);
    if (pace.times.length < JUDGED) { return; }
    const usual = pace.times.sort((a, b) => a - b)[JUDGED / 2]; pace.times = [];       // the middle one: a single long stop says nothing
    if (pace.tried) { pace.tried -= 1; }
    if (usual > SLOW) {
      if (pace.tried) { pace.patience = Math.min(48, pace.patience * 2); pace.tried = 0; }
      pace.level = Math.min(levels().length - 1, pace.level + 1); pace.good = 0;
    } else if (usual <= QUICK && pace.level) {
      pace.good += 1;
      if (pace.good >= pace.patience) { pace.level -= 1; pace.good = 0; pace.tried = 3; }
    }
  }
  function smaller(ratio) {
    const width = Math.max(1, Math.round((canvas.clientWidth || stageWide()) * ratio)), height = Math.max(1, Math.round((canvas.clientHeight || stageHigh()) * ratio));
    if (small && small.target.width === width && small.target.height === height) { return small; }
    if (small) { small.target.setSize(width, height); return small; }
    const target = new THREE.WebGLRenderTarget(width, height, { samples: 4, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    target.texture.internalFormat = "RGBA8"; target.texture.colorSpace = THREE.SRGBColorSpace; target.isXRRenderTarget = true;       // the colours are written as on the canvas, so that nothing changes its tone
    const over = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.RawShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { map: { value: target.texture } },
      vertexShader: "attribute vec3 position; varying vec2 at; void main() { at = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }",
      fragmentShader: "precision mediump float; uniform sampler2D map; varying vec2 at; void main() { gl_FragColor = vec4(texture2D(map, at).rgb, 1.0); }" }));
    over.frustumCulled = false;
    const whole = new THREE.Scene(); whole.add(over);
    small = { target, whole, eye: new THREE.Camera() };
    return small;
  }
  // Returns whether the picture is the full one.
  function paint(travelling) {
    pace.level = Math.min(pace.level, levels().length - 1);
    const ratio = travelling ? levels()[pace.level] : pixelRatio;
    drawnRatio = ratio;
    if (ratio === pixelRatio) { renderer.render(scene, camera); lastInfo = { triangles: renderer.info.render.triangles, calls: renderer.info.render.calls }; return true; }
    const { target, whole, eye } = smaller(ratio);
    renderer.setRenderTarget(target); renderer.render(scene, camera); lastInfo = { triangles: renderer.info.render.triangles, calls: renderer.info.render.calls };
    renderer.setRenderTarget(null); renderer.render(whole, eye);
    return false;
  }
  function step(dt) {
    let moving = false;
    if (sliding) {
      sliding.clock += dt;
      const k = Math.min(1, sliding.clock / sliding.time), a = sliding.from, b = sliding.to;
      slide = k < 1 ? { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k } : b;
      if (k >= 1) { sliding = null; }
      moving = true;
    }
    if (glide) {
      glide.clock += dt;
      const k = Math.min(1, glide.clock / (glide.time || 0.6)), a = glide.from, b = glide.to;
      const turn = turnOf(b.yaw - a.yaw);
      visitor.x = a.x + (b.x - a.x) * k; visitor.y = a.y + (b.y - a.y) * k; visitor.z = a.z + (b.z - a.z) * k;
      visitor.yaw = a.yaw + turn * k; visitor.pitch = a.pitch + (b.pitch - a.pitch) * k;
      if (k >= 1) { const { done, small } = glide; glide = null; if (!small) { glideEnded = performance.now(); } if (done) { done(); } }
      moving = true;
    } else {
      const ahead = (keys.has("ArrowUp") || keys.has("KeyW") ? 1 : 0) - (keys.has("ArrowDown") || keys.has("KeyS") ? 1 : 0) - (stick.on ? stick.y : 0);
      const side = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") ? 1 : 0) + (stick.on ? stick.x : 0);
      const turn = (keys.has("ArrowLeft") ? 1 : 0) - (keys.has("ArrowRight") ? 1 : 0);
      if (above() && (ahead || side || turn)) { Object.assign(visitor, START, { pitch: eyePitch(camera.aspect < 1) }); }       // the first step walks in at the entrance
      if (turn) { visitor.yaw += turn * Math.PI / 2 * dt; moving = true; }
      if (ahead || side) {
        const sin = Math.sin(visitor.yaw), cos = Math.cos(visitor.yaw);
        moveVisitor((-sin * ahead + cos * side) * 3 * dt, (-cos * ahead - sin * side) * 3 * dt); moving = true;
      }
      if (walkTo) { walkStep(dt); moving = moving || Boolean(walkTo) || Boolean(glide); }
      if (stick.on && (look.x || look.y)) {       // the looking joystick: right turns right, up looks up; from above it moves over the plan
        if (above()) { panAbove(-look.x * 320 * dt, -look.y * 320 * dt); } else {
          visitor.yaw -= look.x * Math.PI / 2 * dt;
          visitor.pitch = Math.min(20 * Math.PI / 180, Math.max(-35 * Math.PI / 180, visitor.pitch - look.y * 40 * Math.PI / 180 * dt));
        }
        moving = true;
      }
      if (stick.on && (stick.x || stick.y)) { moving = true; }
    }
    figures.forEach((figure) => { if (stepFigure(figure, dt)) { moving = true; } });
    return moving;
  }
  // Who is drawn whole and who simply (section 16.5): whoever moves, the person visited and the one whose card is open, then
  // the nearest in view within 8 m (9 for whoever already is, so that nobody flickers at the border), 23 at most.
  const WHOLE_NEAR = 8, WHOLE_LEAVE = 9, spotAt = new THREE.Vector3();
  function chooseWhole() {
    const open = card.open ? card.getAttribute("data-id") : "", all = [...figures.values()].map((figure) => ({ figure, away: Math.hypot(figure.x - visitor.x, visitor.y - EYE, figure.z - visitor.z) })).sort((a, b) => a.away - b.away);
    const chosen = new Set(all.filter(({ figure }) => figure.id === open || (guest && guest.id === figure.id)).map(({ figure }) => figure));
    // Whoever walks out is still there while others walk in: each one who walks leaves one whole figure fewer.
    const going = all.filter(({ figure }) => figure.leaving);
    going.slice(Math.max(0, MAX_NEW + MOST_OVER - (figures.size - going.length))).forEach(({ figure }) => snap(figure));       // in a full office only the nearest few are seen walking out
    const walking = all.filter(({ figure }) => figure.phase !== "still" && figures.has(figure.id)), rings = all.filter(({ figure }) => { const p = person(figure.id); return p && (p.late >= 0 || p.state === "blocked"); }).length;
    const most = Math.max(MOST_WALKING, MOST_WHOLE - walking.length - Math.floor(rings / RINGS));       // the rings of so many who are late or stuck cost what makes one figure whole
    walking.forEach(({ figure }) => { if (chosen.size < most) { chosen.add(figure); } else if (!chosen.has(figure)) { snap(figure); } });
    all.forEach(({ figure, away }) => {
      if (chosen.size >= most || !figures.has(figure.id) || away > (figure.whole3d ? WHOLE_LEAVE : WHOLE_NEAR)) { return; }
      const seen = spotAt.set(figure.x, 1, figure.z).project(camera);
      if (seen.z < 1 && Math.abs(seen.x) < 1.2 && Math.abs(seen.y) < 1.6) { chosen.add(figure); }
    });
    figures.forEach((figure) => {
      const p = person(figure.id);
      figure.whole3d = chosen.has(figure); figure.mood = p && newLook ? newLook.moodOf(p) : "";
      figure.ring = p && (figure.tagShown || figure.bubbleShown || figure.markShown) ? (p.late >= 0 ? "late" : (p.state === "blocked" ? "block" : "")) : "";       // the ring is never there without the words
    });
  }
  function draw(time) {
    frame = 0;
    if (!world) { return; }       // given up on in the meantime (no3d): nothing is drawn beside its words
    try {
      const gap = time - lastTime, stopped = gap >= STOP && !pace.stopped, known = lastTime > 0 && !stopped && time - openedAt > OPENING, dt = Math.min(0.1, lastTime ? (time - lastTime) / 1000 : 0.016);
      if (lastTime) { pace.stopped = gap >= STOP; }       // (one long gap is a stop; one after another they are how slow it is)
      if (firstFrame) { openedAt = time; }
      lastTime = time;
      const started = performance.now();
      const moving = step(dt);
      updateCamera(); placeBubbles();
      if (crowdOfParts) { chooseWhole(); crowdOfParts.write(figures); }
      if (wall && !newWall) { wall.mesh.visible = !above() && Math.hypot(visitor.x - 4, visitor.z) < 7; }       // from further away its tiles are unreadable specks
      setText(ceoButton, inCeoRoom() ? t("office_ceo_back") : t("office_ceo_go"));
      setText(viewButton, above() ? t("office_view_walk") : t("office_view_over"));
      if (clearRule) {
        const words = viewButton.textContent;
        setAttr(quickButton, "data-now", above() ? "enter" : "over"); setAttr(quickButton, "aria-label", words);
        if ($(".hud__word", quickButton).textContent !== words) { setText($(".hud__word", quickButton), words); clearView(); }       // (other words, another size: the rule is asked again)
      } else if (everyoneButton && built) { show(viewButton, !inCeoRoom()); show(everyoneButton, inCeoRoom()); }
      if (clearRule) {
        const walking = !above() && (Boolean(walkTo) || (stick.on && Boolean(stick.x || stick.y)));
        walks(walking, dt); walkHint(!above() && !inCeoRoom());       // (it would lie on the CEO's wall, on whoever is late; it is said on the first way out)
        if (walking) { hintDone(); }
      }
      askHowToMove(!above() && !(built && inCeoRoom()));       // (in front of the new screen there is something to read first)
      drawView();
      // The view itself moves, not only somebody in it: whoever stands and watches sees all of it sharp.
      const from_ = [visitor.x, visitor.y, visitor.z, visitor.yaw, visitor.pitch, slide.x, slide.y].join(), travelling = from_ !== seenFrom && !firstFrame; seenFrom = from_;
      paint(travelling); lastInfo.ms = performance.now() - started;
      if (firstFrame) {
        firstFrame = false; show($("#skeleton"), false); show(canvas, true); resize(); renderer.render(scene, camera);
        // The labels above were placed while the scene was still hidden and had no size, and WebKit may
        // not show a picture drawn in the moment its canvas appears: the office stayed empty until the next
        // poll (review Z3, seen at an iPhone's pixel density). So it is drawn again:
        // in the next frame, a little later, and once the page has loaded and its fonts are ready.
        // (whoever stands before the CEO's screen from the start is placed by what the picture and the controls leave: only now they have a size)
        const again = () => { resize(); if (newWall && unmoved() && frameOf.name === "ceo") { ceoView(true); } invalidate(); };
        again();
        window.requestAnimationFrame(again); window.setTimeout(again, 250); window.setTimeout(again, 1000);
        if (document.readyState !== "complete") { window.addEventListener("load", again, { once: true }); }
        if (document.fonts && document.fonts.ready) { document.fonts.ready.then(again, again); }
      }
      if (travelling && known) { judge(gap); }
      if (moving || travelling) { invalidate(); } else { lastTime = 0; if (freshFrames) { freshFrames -= 1; next(); } }       // (the first one after the last movement is the full one)
      fadeVeil();
    } catch (error) { lift(); scriptFault("a frame failed", error); }
  }
  const inCeoRoom = () => !above() && visitor.x < 7.9 && visitor.z < 5.9;
  const above = () => visitor.y > EYE + 0.5;       // looking at the office from above, not walking in it

  // The opening view (review O1): from above and at an angle, placed so that everybody who is in the
  // office is inside the view with room for their labels, on an upright phone as on a wide screen.
  // It looks along the floor's long side on an upright screen and along its short side otherwise.
  // What stands in the lower corners when the whole plan is seen: the joystick's size, whether the buttons are there, and the hand.
  const aroundPlan = () => (clearRule ? JSON.stringify([stick.on && viewNow && viewNow.step < clearRule.LAST ? clearRule.stickAt(viewNow.step, clearRule.SIZES[display.size]) : 0, Boolean(viewBox) && !(viewNow && viewNow.step === clearRule.LAST), display.hand]) : String(stick.on));
  let plannedFor = "";
  function overviewPose() {
    const x0 = 0, x1 = ROOM_WIDTH, z0 = 0, z1 = 24;       // the whole plan, so the visitor sees the office and not only where people are (review U6)
    const corners = [];
    [x0, x1].forEach((x) => [z0, z1].forEach((z) => [0, 2.6].forEach((y) => corners.push(new THREE.Vector3(x, y, z)))));
    const centre = new THREE.Vector3((x0 + x1) / 2, 0.8, (z0 + z1) / 2), W = canvas.clientWidth || stageWide(), H = canvas.clientHeight || stageHigh();
    const upright = camera.aspect < 1, lens = look3d ? look3d.above(upright) : null, usual = lens ? lens.pitch : (upright ? -64 : -52) * Math.PI / 180;       // steeper on an upright screen, to fill its height
    const probe = camera.clone(); probe.clearViewOffset();
    if (lens) { probe.fov = lens.fov; probe.updateProjectionMatrix(); }
    // With one menu there are no rows of buttons to keep clear of, and the plan stands straight: turned, it left wide margins and
    // was a third smaller (16.8). A window that is not low may be looked into more steeply, where that makes the plan larger.
    const free = Boolean(clearRule), low = free && !upright && H < clearRule.LOW, wide = free && !upright && !low, band = free && upright;
    const [stickSize, buttons, hand] = free ? JSON.parse(aroundPlan()) : [0, false, "right"], foot = Math.max(60, stickSize ? stickSize + 16 : 0);
    const roof = low ? 0.84 : (free ? 1 - 2 * (upright ? 96 : 84) / H : (upright ? 0.8 : 0.74)), ground = low ? -0.94 : (band ? 2 * (foot + 4) / H - 1 : (wide ? 2 * 24 / H - 1 : (upright ? -0.78 : -0.8)));
    const yaws = low || wide ? [0] : lens ? lens.yaws : (upright ? [Math.PI / 2, 0] : [0, Math.PI / 2]);       // PI/2: from the east side, looking west
    const pitches = wide ? [-45, -52, -60].map((one) => one * Math.PI / 180) : [usual];
    // Nothing of the plan under what stands in the lower corners: a joystick on the side of the hand that walks, the buttons on the other.
    const walk = stickSize ? { high: stickSize + 14, broad: stickSize + 14 } : null, view = buttons ? { high: 58, broad: 106 } : null, [atLeft, atRight] = hand === "left" ? [view, walk] : [walk, view];
    const px = (v) => ({ x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H });
    const cornersFree = () => [[x0, atLeft], [x1, atRight]].every(([x, thing]) => {
      if (!thing) { return true; }
      const at = px(new THREE.Vector3(x, 0, z1).project(probe));
      return at.y < H - thing.high || (x === x0 ? at.x >= thing.broad : at.x <= W - thing.broad);
    });
    const area = () => { const [a, b, c, d] = [[x0, z0], [x1, z0], [x1, z1], [x0, z1]].map(([x, z]) => px(new THREE.Vector3(x, 0, z).project(probe))); return Math.abs((a.x * b.y - b.x * a.y) + (b.x * c.y - c.x * b.y) + (c.x * d.y - d.x * c.y) + (d.x * a.y - a.x * d.y)) / 2; };
    let best = null;
    // (`nearer`: how far in front of the plan's middle the camera looks, which lifts the plan on the screen; `aside`: how far beside it)
    pitches.forEach((pitch) => (band ? [0, 1, 2, 3, 4, 5, 6] : (wide ? [-2, 0, 2] : [0])).forEach((nearer) => (low ? [0, -1, 1, -2, 2, -3, 3] : [0]).forEach((aside) => yaws.forEach((yaw) => {
      const middle = centre.clone().add(new THREE.Vector3(Math.sin(yaw) * nearer + aside, 0, Math.cos(yaw) * nearer));
      const forward = new THREE.Vector3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));
      const stand = (distance) => {
        probe.position.copy(middle).addScaledVector(forward, -distance); probe.rotation.set(pitch, yaw, 0); probe.updateMatrixWorld();
        probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
      };
      let near = 3, far = 120;
      for (let i = 0; i < 24; i++) {
        const distance = (near + far) / 2;
        stand(distance);
        const fits = corners.every((corner) => { const v = corner.clone().project(probe); return Math.abs(v.x) < 0.97 && v.y < roof && v.y > ground && v.z < 1; }) && (!(low || wide) || cornersFree());
        if (fits) { far = distance; } else { near = distance; }
      }
      stand(far);
      const size = low || wide ? area() : 0;
      if (!best || (low || wide ? size > best.size * 1.02 : far < best.distance - 0.5)) { best = { distance: far, size, x: probe.position.x, y: probe.position.y, z: probe.position.z, yaw, pitch }; }
    }))));
    return { x: best.x, y: Math.max(best.y, EYE + 1), z: best.z, yaw: best.yaw, pitch: best.pitch };
  }
  function toOverview(instant) {
    const pose = overviewPose();
    jump(pose, null, "above");
    if (instant) { Object.assign(visitor, pose); glide = null; invalidate(); }
  }
  // The size of the view changed: a phone was turned, or its browser's bars came or went. A view that was framed
  // for the old size and not moved since is framed again, and so is any view from above when the phone is turned
  // (the first mobile review, M4: the plan and the CEO wall stayed framed for the other way of holding it).
  let frameOf = null, uprightBefore = window.innerHeight > window.innerWidth;
  const unmoved = () => Boolean(frameOf) && !walkTo && ["x", "y", "z", "yaw", "pitch"].every((name) => {
    const off = (glide ? glide.to : visitor)[name] - frameOf.pose[name];
    return Math.abs(name === "yaw" ? Math.sin(off / 2) : off) < 1e-3;       // (a whole turn is the same direction)
  });
  function reframe() {
    const upright = window.innerHeight > window.innerWidth, turned = upright !== uprightBefore;
    uprightBefore = upright;
    if (!startedAbove) { return; }
    const same = unmoved();
    if (same && frameOf.name === "ceo") { ceoView(true); } else if ((same && frameOf.name === "above") || (turned && above())) { toOverview(true); }
  }
  // Going down from above: to the nearest spot that can be stood on (review X2), facing into the
  // office: toward the three nearest people, or the middle of the plan when nobody is there (X4).
  function toFloor(x, z) {
    const spot = landing(x, z);
    const near = [...figures.values()].map((f) => ({ x: f.x, z: f.z, d: Math.hypot(f.x - spot.x, f.z - spot.z) })).filter((f) => f.d > 1).sort((a, b) => a.d - b.d).slice(0, 3);
    const toward = near.length ? { x: near.reduce((sum, f) => sum + f.x, 0) / near.length, z: near.reduce((sum, f) => sum + f.z, 0) / near.length } : { x: 15, z: 12 };
    jump({ x: spot.x, y: EYE, z: spot.z, yaw: Math.atan2(-(toward.x - spot.x), -(toward.z - spot.z)), pitch: eyePitch(camera.aspect < 1) });
  }

  // ---- keeping the scene in step with the data ----
  let shownAs = "";       // everything of the board that the scene shows, as it was at the last look
  function sync() {
    const now_ = JSON.stringify([plan.places, plan.rooms, plan.notShown, model.people.map((p) => [p.id, p.name, p.state, p.late, p.doing, p.task, p.dept, p.dept_key, p.rank, p.computer, p.invalid])]), same = now_ === shownAs && !firstSync;
    shownAs = now_;
    buildFurniture(); drawWall();
    const wanted = plan.places;
    figures.forEach((figure) => {
      if (!wanted[figure.id]) { if (firstSync || document.hidden) { removeFigure(figure); } else { send(figure, figure.target, true); } }
    });
    model.people.forEach((p) => {
      const place = wanted[p.id];
      if (!place) { return; }
      const figure = figures.get(p.id);
      if (!figure) {
        // on the first load everybody is already in place; later, a newcomer walks in from the door
        const walksIn = !firstSync && !still() && !document.hidden;
        const made = makeFigure(p, place, walksIn ? EXIT : null);
        figures.set(p.id, made);
        if (walksIn) { made.place = { ...place, kind: "door", sit: false, anchor: { x: 15, z: 23 }, via: EXIT }; made.target = made.place; send(made, place, false); }
      } else { dress(figure, p); send(figure, place, false); }
    });
    if (firstSync && !startedAbove) { startedAbove = true; resize(); const spot = whereLeft(); if (spot && spot.wall) { ceoView(true); } else if (spot) { Object.assign(visitor, spot); } else { toOverview(true); } }
    firstSync = false;
    if (same) { next(); } else { invalidate(); }       // (a look at the board that brings nothing new is one picture; pictures that still have to follow another one are neither taken away nor added)
  }
  let startedAbove = false;
  // The language is changed by loading the page again: whoever walks about stays where they are (usability review). Kept in this
  // tab for that one loading only, and only a spot where one can stand counts.
  function whereLeft() {
    let spot = null;
    try { spot = JSON.parse(window.sessionStorage.getItem(PLACE_KEY)); window.sessionStorage.removeItem(PLACE_KEY); } catch (error) { return null; }
    const good = spot && ["x", "z", "yaw", "pitch"].every((name) => Number.isFinite(spot[name])) && Math.abs(spot.pitch) <= 1 && spot.x >= 0.3 && spot.x <= EAST && spot.z >= 0.3 && spot.z <= 23.7 && !blocked(spot.x, spot.z);
    if (good && spot.wall === true && !newWall && !blocked(8 - spot.x, spot.z)) { return { x: 8 - spot.x, y: EYE, z: spot.z, yaw: -spot.yaw, pitch: spot.pitch }; }       // today's wall is the mirror image in the other language
    return good ? { x: spot.x, y: EYE, z: spot.z, yaw: spot.yaw, pitch: spot.pitch, ...(spot.wall === true && newWall ? { wall: true } : {}) } : null;
  }
  document.addEventListener("click", (event) => {
    if (above() || !event.target.closest || !event.target.closest(".lang__option")) { return; }
    const wall = inCeoRoom() && Math.cos(visitor.yaw) > 0.8;       // before the CEO's screen: it is written from the other end in the other language, so whoever reads it is placed before it again (usability, N2)
    try { window.sessionStorage.setItem(PLACE_KEY, JSON.stringify({ x: visitor.x, z: visitor.z, yaw: visitor.yaw, pitch: visitor.pitch, wall })); } catch (error) { /* then the page opens from above, as always */ }
  });
  let firstSync = true;
  function settle() { figures.forEach((figure) => { if (figure.phase !== "still" || figure.leaving) { snap(figure); } }); invalidate(); }
  function buildPeople() {
    if (crowdOfParts) { crowdOfParts.meshes.forEach(disposeMesh); }
    crowdOfParts = look3d ? look3d.people(MAX_NEW * 2, MOST_WHOLE * 2) : null;       // twice the cap: those walking out are still there while others walk in
    if (crowdOfParts) { crowdOfParts.meshes.forEach((mesh) => scene.add(mesh)); }
  }
  function recolor() { readColors(); buildStatics(); furnitureKey = ""; wallKey = ""; buildGeometries(); buildPeople(); [...figures.values()].forEach(removeFigure); firstSync = true; sync(); }

  // Every sign, name and bubble, and the CEO's wall, written again: the walls, the furniture and the people stay as they are.
  function rewrite() { made.words += 1; figures.forEach(dropWords); hangSigns(); wallKey = ""; drawWall(); invalidate(); }

  // A choice in the menu, or something the device asks for, changed. Only what it touches is done again: a colour builds the
  // whole scene (about 0.1 s on a phone), the text, its letters and spacing and the marked links write its words, stopping the
  // motion ends what moves, and the large cursor is no matter of the scene (the performance test of 2026-12-30).
  const tones = () => JSON.stringify([ways().contrast, ways().dark, ways().device.contrast]), letters = () => JSON.stringify([ways().text, ways().spacing, ways().font, ways().links]);
  let inTones = "", inLetters = "";
  function restyle() {
    try {
      const repaint = tones() !== inTones, write = letters() !== inLetters;
      inTones = tones(); inLetters = letters();
      if (still() && sliding) { slide = sliding.to; sliding = null; }
      if (still()) { settle(); if (glide) { const { to, done } = glide; Object.assign(visitor, to); glide = null; if (done) { done(); } } }
      if (!repaint && !write) { next(); return; }       // (what ended a movement has asked for its pictures itself, in `settle`)
      fontName = "";
      const framed = unmoved() && frameOf.name === "ceo";
      if (repaint) { recolor(); } else { rewrite(); }
      if (framed) { ceoView(true); }
      clearAgain();
    } catch (error) { scriptFault("the colours could not be changed", error); }
  }
  readColors();
  if (newLook) {
    look3d = newLook.makeLook(THREE, colors, { box, canvasTexture, EMBLEMS: emblems(), dark: () => ways().dark, width: ROOM_WIDTH, depth: ROOM_DEPTH });
    camera.far = 200;
  }
  inTones = tones(); inLetters = letters();
  buildStatics(); buildGeometries(); buildPeople(); resize(); updateCamera();
  window.addEventListener("resize", () => { resize(); reframe(); clearAgain(); invalidate(); });
  // Coming back from another app or by the browser's way back: what was on the canvas may be gone. And a phone may say that it was
  // turned before the page has its new size.
  window.addEventListener("pageshow", () => { resize(); drawAfresh(); });
  window.addEventListener("orientationchange", drawAfresh);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { resize(); drawAfresh(); } });
  let lostTimer = null;
  // A phone drops the 3D context when the tab goes to the background. Coming back, the scene is
  // rebuilt in place; if the context does not return within 3 s the page says so and links to the list.
  canvas.addEventListener("webglcontextlost", (event) => {
    event.preventDefault(); lost = true; lift();
    lostTimer = window.setTimeout(() => { if (lost) { no3d("the 3D context was lost and did not come back"); } }, 3000);
  });
  canvas.addEventListener("webglcontextrestored", () => {
    window.clearTimeout(lostTimer); lost = false; restored += 1; sizeSet = "";
    // the library forgets everything it had uploaded and uploads it again on the next frame
    try { resize(); invalidate(); } catch (error) { scriptFault("the scene could not be drawn again", error); }
  });

  // Is the whole figure (its body box) inside the view?
  function bodyInView(figure) {
    camera.updateMatrixWorld();
    const points = [];
    [-0.3, 0.3].forEach((dx) => [0, 1.7 - 0.33 * figure.sit].forEach((y) => points.push(new THREE.Vector3(figure.x + dx, y, figure.z))));
    return points.every((point) => { const v = point.project(camera); return v.z < 1 && Math.abs(v.x) <= 1 && Math.abs(v.y) <= 1; });
  }
  // Where the visitor stands in the CEO room to read the screen wall, for this size of screen. `instant`: without the glide.
  // The new look: square to the screen, where its first part (on a wide window all of it) is whole and as large as can be in what
  // the buttons, the joysticks and an open sheet leave free. How large it is there comes back, in pixels for a metre.
  function screenPose() {
    const area = canvas.getBoundingClientRect(), W = area.width, H = area.height, spare = 4, whole = W >= 900 && H >= 460;
    const seen = (part) => part && part.getClientRects().length && getComputedStyle(part).visibility !== "hidden" ? part.getBoundingClientRect() : null;
    const top = hudTop.getBoundingClientRect().bottom - area.top + spare, low = hudBottom.getBoundingClientRect().top - area.top - spare, sheet = SHEETS.map((one) => (over(one) ? seen(one) : null)).find(Boolean);
    let left = spare, right = W - spare, bottom = low;
    if (sheet) { if (sheet.width >= W - 1) { bottom = Math.min(bottom, sheet.top - area.top - spare); } else if (sheet.left <= area.left + 1) { left = sheet.right - area.left + spare; } else { right = sheet.left - area.left - spare; } }
    const low1 = [clearRule && movedTo("walk") ? null : stickPad, clearRule && movedTo("look") ? null : lookPad, viewBox].map(seen).filter(Boolean).map((r) => ({ left: r.left - area.left, right: r.right - area.left, top: r.top - area.top }));
    const clear = [{ left, right, top, bottom: Math.min(bottom, ...low1.map((r) => r.top - spare)) }, { left: Math.max(left, ...low1.filter((r) => r.right < W / 2).map((r) => r.right + spare)), right: Math.min(right, ...low1.filter((r) => r.left > W / 2).map((r) => r.left - spare)), top, bottom }];
    const x0 = whole || !RTL ? 0.92 : 3.8, x1 = whole || RTL ? 7.08 : 4.2, tall = Math.tan(eyeLens() * Math.PI / 360), wide = tall * W / H;
    let best = null;
    clear.forEach((free) => {
      const nl = free.left / W * 2 - 1, nr = free.right / W * 2 - 1, nt = 1 - free.top / H * 2, nb = 1 - free.bottom / H * 2;
      if (nr <= nl || nt <= nb) { return; }
      for (let degrees = -35; degrees <= 20; degrees += 0.5) {
        const pitch = degrees * Math.PI / 180, sin = Math.sin(pitch), cos = Math.cos(pitch);
        for (let z = 0.9; z <= 5.6; z += 0.05) {
          const away = z - SCREEN_Z, over = 2.53 - EYE, under = 0.37 - EYE, d1 = away * cos + over * sin, d2 = away * cos + under * sin;
          if (d1 < 0.2 || d2 < 0.2 || (over * cos - away * sin) / (d1 * tall) > nt || (under * cos - away * sin) / (d2 * tall) < nb) { continue; }
          const from = Math.max(x1 - nr * d1 * wide, x1 - nr * d2 * wide), to = Math.min(x0 - nl * d1 * wide, x0 - nl * d2 * wide);
          if (from > to || to < 0.8 || from > 7.2) { continue; }
          const metre = H / (2 * tall * away * cos), x = Math.min(7.2, Math.max(0.8, Math.min(to, Math.max(from, 4))));
          if ((!best || metre > best.metre + 0.5) && !blocked(x, z)) { best = { metre, x, z, pitch }; }
          break;       // further away is only smaller
        }
      }
    });
    return best ? { metre: best.metre, pose: { x: best.x, y: EYE, z: best.z, yaw: 0, pitch: best.pitch } } : { metre: 0, pose: { x: RTL ? 5.4 : 2.6, y: EYE, z: 3.4, yaw: 0, pitch: 0 } };
  }
  // The sheet opened or closed, or the joysticks came or went: a visitor who has not moved since arriving is placed again.
  function refit() {
    if (!newWall || !frameOf || frameOf.name !== "ceo" || !unmoved()) { return; }
    const { metre, pose } = screenPose();
    if (metre < 90 && SHEETS.some(over)) { return; }
    // Nothing to do when it is the same place; and a move of the page's own never holds up the next press, as a journey does
    // (after the list was closed "Back to the office" did nothing for a second).
    if (["x", "y", "z", "yaw", "pitch"].every((name) => Math.abs(pose[name] - visitor[name]) < 1e-3)) { return; }
    jump(pose, null, "ceo");
    if (glide) { glide.small = true; }
  }
  function ceoView(instant) {
    if (newWall) {
      arriving = true; askHowToMove(false); drawView();
      const { pose } = screenPose();
      arriving = false;
      jump(pose, null, "ceo");
      if (instant) { Object.assign(visitor, pose); glide = null; invalidate(); }
      return;
    }
    // Review O4: with the sheet open the wall's first tiles (top right: the late and blocked ones)
    // must be readable. Bottom sheet: stand close to that corner and look so its rows sit in the
    // band above the sheet. Side column: turn until the whole wall is clear of the column.
    const bottomSheet = window.innerWidth < 900 && window.innerHeight >= 460;
    const probe = camera.clone(); probe.clearViewOffset(); probe.fov = eyeLens(); probe.updateProjectionMatrix();       // not the lens of the view the visitor comes from
    // Worked out for a page that reads from the right: the first tiles at the wall's east end, the side
    // column in the west. The room is the same on both sides of its middle (x = 4), and the wall is
    // drawn from the other end in English, so there the visitor stands and looks the mirror image.
    const facing = (pose) => {
      const to = RTL ? pose : { ...pose, x: 8 - pose.x, yaw: -pose.yaw };
      jump(to, null, "ceo");
      if (instant) { Object.assign(visitor, to); glide = null; invalidate(); }
    };
    if (bottomSheet) {
      // Review U4: no tile is cut by a screen edge. Stand in front of the first two tiles of each
      // row and as far back as keeps exactly those two, whole, inside the width of the screen.
      const { cols } = wallGrid(), tile = 6 / cols, near = { x: 7 - (cols > 5 ? tile : tile / 2), y: EYE, z: 3.6, yaw: 0, pitch: -9 * Math.PI / 180 };
      const H = canvas.clientHeight || stageHigh(), clear = hudTop.getBoundingClientRect().bottom - canvas.getBoundingClientRect().top + 8;
      // ... and look up just enough for the first row of tiles to sit below the top row of buttons (review Y1)
      for (let degrees = -9; degrees <= 20; degrees++) {
        near.pitch = degrees * Math.PI / 180;
        let close = 1.2, far = 5.6;
        for (let i = 0; i < 20; i++) {
          near.z = (close + far) / 2;
          probe.position.set(near.x, EYE, near.z); probe.rotation.set(near.pitch, 0, 0); probe.updateMatrixWorld(); probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
          const edge = Math.max(new THREE.Vector3(7 - 0.04, 2.4, 0.16).project(probe).x, new THREE.Vector3(7 - 0.04, 1.2, 0.16).project(probe).x);
          if (edge > 0.985) { close = near.z; } else { far = near.z; }
        }
        probe.position.set(near.x, EYE, near.z); probe.rotation.set(near.pitch, 0, 0); probe.updateMatrixWorld(); probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
        if ((1 - new THREE.Vector3(near.x, 2.4, 0.16).project(probe).y) / 2 * H >= clear) { break; }
      }
      facing(near); return;
    }
    const pose = { x: 4.4, y: EYE, z: 5.5, yaw: 0, pitch: 3 * Math.PI / 180 };
    const column = (window.innerHeight < 460 ? 320 : 380) + 16, width = canvas.clientWidth || stageWide();
    for (let yaw = 0; yaw < 0.7; yaw += 0.01) {       // turning left moves the wall to the right, clear of the column
      probe.position.set(pose.x, EYE, pose.z); probe.rotation.set(pose.pitch, yaw, 0); probe.updateMatrixWorld(); probe.matrixWorldInverse.copy(probe.matrixWorld).invert();
      const west = new THREE.Vector3(1, 1.5, 0.16).project(probe);
      pose.yaw = yaw;
      if ((west.x + 1) / 2 * width >= column) { break; }
    }
    facing(pose);
  }
  const api = {
    besideCard(id) { clearCard(id, arrived ? 0 : (glide ? glide.time || 0.6 : SLIDE)); arrived = false; },       // on the way to somebody the slide is a part of that movement
    cardClosed() { figures.forEach((figure) => { figure.brief = false; figure.narrow = 0; }); carded = null; slideTo({ x: 0, y: 0 }, SLIDE); },
    replan() {       // the buttons or joysticks came, went or changed sides: the whole plan stands clear of them
      const now = aroundPlan();
      if (now === plannedFor) { return; }
      plannedFor = now;
      if (startedAbove && unmoved() && frameOf.name === "above") { toOverview(true); }
    },
    recolor() {       // the stylesheets came late: other colours and letters, and another size of the scene, so a view that nobody has moved is framed again
      inTones = ""; resize(); restyle();
      if (frameOf && unmoved()) { if (frameOf.name === "above") { toOverview(true); } else { ceoView(true); } }
    },
    sync, settle, restyle, refit, press, viewMode, inCeoRoom, wake: invalidate, stop() { walkTo = null; },
    goToCeoRoom() {
      if (!inCeoRoom()) { remembered = unmoved() && frameOf.name === "above" ? { whole: true } : { ...visitor }; }
      ceoView();
    },
    leaveCeoRoom() { if (remembered && !remembered.whole) { jump(remembered); } else { toOverview(); } remembered = null; },
    gliding: () => Boolean(glide && !glide.small) || performance.now() - glideEnded < 450, above, toOverview, enter() { jump({ ...START, pitch: eyePitch(camera.aspect < 1) }); },       // at the entrance, facing into the office
    visit(id) {
      const place = plan.places[id];
      if (!place) { return; }
      const side = look3d && plan.desks.concat(plan.vp ? [built.desk] : []).some((desk) => Math.hypot(desk.x - place.x, desk.desk - place.z) < 1.6) ? beside(place) : null;
      const { x, z } = side || landing(place.x + Math.sin(place.face) * 2.5, place.z + Math.cos(place.face) * 2.5, place);
      arrived = false;
      const go = above() || Math.hypot(x - visitor.x, z - visitor.z) > FAR_WAY ? fadeTo : jump;
      leaveGuest(); guest = { id, x, z };
      if (side) {       // the face, the hands and what they do in the picture, with room above for the words
        const figure = figures.get(id), most = 70 * Math.PI / 180, chest = place.sit ? 1.15 : 1.4;
        if (figure) { figure.gaze = Math.max(-most, Math.min(most, turnOf(Math.atan2(x - place.x, z - place.z) - place.face))); pose(figure); }
        go({ x, y: EYE, z, yaw: Math.atan2(x - place.x, z - place.z), pitch: -Math.atan2(EYE - chest, Math.hypot(x - place.x, z - place.z)) });
        return;
      }
      // closer than that the view looks further down, so that the feet are still in it
      const feet = Math.atan2(EYE, Math.max(0.5, Math.hypot(x - place.x, z - place.z) - 0.2)), half = (camera.aspect < 1 ? 75 : 60) * Math.PI / 360;
      go({ x, y: EYE, z, yaw: Math.atan2(x - place.x, z - place.z), pitch: Math.max(-30 * Math.PI / 180, Math.min(-10 * Math.PI / 180, half * 0.8 - feet)) });
    },
  };
  // For page tests only (spec section 8): where everyone is, without looking at pixels. It changes nothing.
  window.__office = {
    figures: () => [...figures.values()].map((f) => ({ id: f.id, look: JSON.parse(f.look)[1], place: f.leaving ? "leaving" : f.target.kind, at: f.place.kind, x: f.x, z: f.z, phase: f.phase,
      sitting: f.sit >= 0.5, whole: Boolean(f.whole3d), ring: f.ring || "", cup: Boolean(f.cup), box: f.bubble && f.bubbleShown ? { w: f.bubble.w, h: f.bubble.h } : null, at2: (() => { const v = toScreen(f.x, 1.85 - 0.3 * f.sit, f.z); return { x: v.x, y: v.y }; })(), looks: f.yaw + f.head.rotation.y, facing: f.yaw, bubble: Boolean(f.bubbleShown), tag: Boolean(f.tagShown), rect: f.rect, inView: bodyInView(f),
      text: person(f.id) ? bubbleText(person(f.id)) : null })),
    signs: () => labels.map((label) => {
      camera.updateMatrixWorld();
      const v = label.position.clone().project(camera), depth = -label.position.clone().applyMatrix4(camera.matrixWorldInverse).z;
      const px = label.scale.y * (canvas.clientHeight || stageHigh()) / (Math.max(0.5, depth) * 2 * Math.tan(camera.fov * Math.PI / 360));
      return { x: v.x, y: v.y, px, text: label.text, name: label.named, room: label.room, rect: label.visible ? label.rect : null, shown: label.visible && depth > 0 && Math.abs(v.x) < 1 && Math.abs(v.y) < 1 };
    }),
    planCorners: () => { updateCamera(); camera.updateMatrixWorld(); return [[0, 0], [ROOM_WIDTH, 0], [0, 24], [ROOM_WIDTH, 24]].map(([x, z]) => { const v = new THREE.Vector3(x, 0, z).project(camera); return { x: v.x, y: v.y }; }); },
    // Where the screen wall's first tile and its far corners are on the screen, in pixels, counted from
    // the side where the page starts reading being on the right: in English x is measured from the
    // other side of the screen and of the wall, so the same numbers mean the same thing in both.
    wall: () => {
      const spot = (x, y) => { const at = toScreen(RTL ? x : 8 - x, y, 0.16); return RTL ? at : { ...at, x: window.innerWidth - at.x }; };
      const edges = [2.4, 1.5].map((y) => ({ second: spot(7 - 12 / 7 + 0.041, y).x, third: spot(7 - 12 / 7 - 0.041, y).x, east: spot(7 - 0.041, y).x }));
      const tile = spot(7 - 6 / 14, 2.4 - 0.9 / 6), west = spot(1, 1.5), east = spot(7, 1.5), height = Math.abs(spot(7, 2.4).y - spot(7, 2.4 - 1.8 / 6).y);
      return { people: wall ? wall.people : 0, names: wall ? wall.names : [], besides: wall ? wall.besides : 0, tile, west, east, tileHeight: height, edges, shown: Boolean(wall && wall.mesh.visible) };
    },
    floorTone: () => (look3d ? ["o-floor", "o-wall-top", "o-desk"] : ["scene-floor", "scene-wall", "scene-desk"]).map((name) => colors[name].css),
    look: () => (look3d ? "new" : "today"),
    visitor: () => ({ ...visitor, inCeoRoom: inCeoRoom(), above: above() }),
    way: (x, z) => findWay(visitor, { x, z }),
    // For the tests: what is drawn, read back from the meshes themselves, against what stops the
    // visitor. Every point of a grid over the plan must be free to stand on exactly when nothing
    // drawn is within the visitor's radius of it.
    walkCheck: (step) => {
      const drawn = drawnStatic.slice(), circles = [], at = new THREE.Vector3(), matrix = new THREE.Matrix4();
      (furniture || []).forEach((mesh) => {
        if (mesh.rects) { drawn.push(...mesh.rects); circles.push(...(mesh.rounds || [])); return; }       // the new look: one mesh, which knows what it holds
        mesh.geometry.computeBoundingBox(); const b = mesh.geometry.boundingBox;
        for (let i = 0; i < mesh.count; i++) { mesh.getMatrixAt(i, matrix); at.setFromMatrixPosition(matrix); drawn.push([at.x + b.min.x, at.x + b.max.x, at.z + b.min.z, at.z + b.max.z]); }
      });
      const within = (x, z, grow) => drawn.some(([x0, x1, z0, z1]) => x > x0 - grow && x < x1 + grow && z > z0 - grow && z < z1 + grow) || circles.some(([cx, cz, radius]) => Math.hypot(x - cx, z - cz) < radius + grow);
      const out = { points: 0, blockedWithNothingDrawn: [], freeInsideSomethingDrawn: [], drawn: drawn.length };
      for (let x = 0.35; x <= ROOM_WIDTH - 0.35; x += step) {
        for (let z = 0.35; z <= 23.65; z += step) {
          out.points += 1;
          const stopped = blocked(x, z);
          if (stopped && !within(x, z, 0.3 + 0.02)) { out.blockedWithNothingDrawn.push([Math.round(x * 100) / 100, Math.round(z * 100) / 100]); }
          if (!stopped && within(x, z, 0.3 - 0.06)) { out.freeInsideSomethingDrawn.push([Math.round(x * 100) / 100, Math.round(z * 100) / 100]); }
        }
      }
      return out;
    },
    // The strips between the screen wall's columns of tiles, read back from its picture: which of them hold anything.
    wallGaps: () => [1, 2, 3, 4, 5, 6].filter((n) => {
      const data = wall.ctx.getImageData(Math.round(n * 2048 / 7) - 8, 0, 16, 614).data, first = data.slice(0, 3).join();
      for (let i = 0; i < data.length; i += 4) { if (data.slice(i, i + 3).join() !== first) { return true; } }
      return false;
    }),
    stopped: (x, z, room) => blocked(x, z, room),
    screen_: () => (wall && wall.hits ? { drawn: wall.drawn, wide: wall.picture.width, showing, from: wallFrom, everybody: model.people.map((p) => p.id), words: wall.words, hits: wall.hits.map((hit) => { const at = (u, v) => toScreen(RTL ? 7 - u : 1 + u, 2.45 - v, SCREEN_Z), a = at(hit.u, hit.v), b = at(hit.u + hit.w, hit.v + hit.h); return { kind: hit.kind, id: hit.id || hit.filter || "", to: hit.to, left: Math.min(a.x, b.x), right: Math.max(a.x, b.x), top: a.y, bottom: b.y }; }),
      corners: [[0, 0], [3.2, 0], [0, 2], [3.2, 2], [6, 0], [6, 2]].map(([u, v]) => toScreen(RTL ? 7 - u : 1 + u, 2.45 - v, SCREEN_Z)) } : null),
    texts: () => ({ scale: scale(), tags: [...figures.values()].filter((f) => f.tagShown).map((f) => ({ id: f.id, px: f.tag.sprite.scale.y / viewWidth * camera.aspect * (canvas.clientHeight || stageHigh()), lines: f.tag.tall > 72 ? 2 : 1 })), font: TEXT_FONT(), colors: Object.fromEntries(Object.entries(colors).map(([name, tone]) => [name, tone.css])) }),
    viewMode: () => viewMode(),
    under: (x, y) => { updateCamera(); camera.updateMatrixWorld(); const found = under(x, y); return found.id || (found.sign ? "a sign" : ""); },       // whose a press there would be
    lookAgain: () => sync(),       // one look at the board, for the tests
    made: () => ({ ...made }),
    stray: () => [...figures.values()].filter((f) => !f.rect && [f.bubble, f.tag, f.mark].some((one) => one && one.sprite.visible)
      || (f.tagShown && Math.hypot(f.tag.sprite.position.x - f.x, f.tag.sprite.position.z - f.z) > 12)).map((f) => f.id),       // names that are drawn and have no place, or stand far from their person
    // Everything the check of section 22.9 asks for: what the rule said, and what is on the screen where, in pixels.
    view: () => {
      if (!clearRule) { return null; }
      const area = canvas.getBoundingClientRect(), W = area.width, H = area.height, seen = [...figures.values()].filter((f) => person(f.id) && person(f.id).state !== "off");
      const pixels = (r) => ({ left: area.left + (r.x - r.halfWidth + 1) / 2 * W, right: area.left + (r.x + r.halfWidth + 1) / 2 * W, top: area.top + (1 - r.y - r.halfHeight) / 2 * H, bottom: area.top + (1 - r.y + r.halfHeight) / 2 * H });
      updateCamera(); camera.updateMatrixWorld();
      const body_ = (f, low, high, half) => {
        const down = 0.33 * f.sit, middle = new THREE.Vector3(f.x, (low + high) / 2 - down, f.z), depth = -middle.clone().applyMatrix4(camera.matrixWorldInverse).z, a = toScreen(f.x, high - down, f.z), b = toScreen(f.x, low - down, f.z), wide = half * H / (Math.max(0.1, depth) * 2 * Math.tan(camera.fov * Math.PI / 360));
        return { left: a.x - wide, right: a.x + wide, top: a.y, bottom: b.y, depth };
      };
      return { ...viewNow, kind: clearRule.kind(W, H), hidden, display: { ...display }, area: { left: area.left, width: W, height: H }, above: above(), controls: controlBoxes(true),
        names: seen.filter((f) => f.rect).map((f) => ({ id: f.id, mark: Boolean(f.markShown), full: Boolean(f.bubbleShown), lead: Boolean(f.lead && f.lead.sprite.visible), letters: f.bubbleShown ? 28 * f.rect.halfWidth * W / f.bubble.w : null, ...pixels(f.rect) })), signs: labels.filter((label) => label.visible && label.rect).map((label) => ({ id: label.named, place: toScreen(homeOf(label).x, homeOf(label).y, homeOf(label).z), area: label.area && [[0, 2], [1, 2], [0, 3], [1, 3]].map(([a, b]) => { const v = toScreen(label.area[a], 0, label.area[b]); return [v.x, v.y]; }), ...pixels(label.rect) })),
        people: seen.map((f) => ({ id: f.id, ahead: Boolean(f.ahead), late: person(f.id).late >= 0, stuck: person(f.id).state === "blocked", face: body_(f, 1.38, 1.69, 0.13), chest: body_(f, 0.85, 1.35, 0.2) })) };
    },
    slide: () => ({ ...slide, sliding: Boolean(sliding), person: carded, fov: camera.fov }),
    put: (x, z, yaw, pitch = -0.12) => { Object.assign(visitor, { x, y: EYE, z, yaw, pitch }); glide = null; walkTo = null; invalidate(); },       // for a picture from a place of one's own
    turnTo: (yaw) => { visitor.yaw = yaw; invalidate(); },
    stats: () => ({ ...lastInfo, pixelRatio: drawnRatio, full: pixelRatio, level: pace.level, lost, restored, mode: stick.on ? "stick" : "tap", push: [stick.x, stick.y], invert: drag.invert, walking: Boolean(walkTo), figures: figures.size, desks: plan.desks.length, zones: plan.zones.map((zone) => zone.name), notShown: plan.notShown, rooms: plan.rooms, drawing: Boolean(frame) }),
    screen: (id) => { const f = figures.get(id); updateCamera(); camera.updateMatrixWorld(); return f ? toScreen(f.x, f.sit >= 0.5 ? 0.9 : 1.0, f.z) : null; },
    point: (x, y, z) => { updateCamera(); camera.updateMatrixWorld(); return toScreen(x, y, z); },
    floor: (x, z) => { updateCamera(); camera.updateMatrixWorld(); return toScreen(x, 0, z); },
    focused: () => focusId,
    // The colour on the screen at places in the room, without the labels over them: the commonest of the 9 x 9 pixels there.
    points: (places) => { updateCamera(); camera.updateMatrixWorld(); return places.map(([x, y, z]) => toScreen(x, y, z)); },
    tonesAt(places) {
      const sprites = labels.concat(...[...figures.values()].map((f) => [f.bubble && f.bubble.sprite, f.tag && f.tag.sprite, f.mark && f.mark.sprite, f.lead && f.lead.sprite].filter(Boolean)));
      updateCamera(); camera.updateMatrixWorld(); sprites.forEach((sprite) => { sprite.visible = false; });
      renderer.render(scene, camera);
      const gl = renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, side = (reach) => 2 * reach + 1;
      const found = places.map(([x, y, z, reach = 4]) => {       // `reach`: pixels to each side of the place
        const at = new THREE.Vector3(x, y, z).project(camera), seen = {}, wide = side(reach), data = new Uint8Array(4 * wide * wide);
        gl.readPixels(Math.round((at.x + 1) / 2 * w) - reach, Math.round((at.y + 1) / 2 * h) - reach, wide, wide, gl.RGBA, gl.UNSIGNED_BYTE, data);
        for (let i = 0; i < data.length; i += 4) { const key = [data[i], data[i + 1], data[i + 2]].join(); seen[key] = (seen[key] || 0) + 1; }
        return Object.entries(seen).sort((a, b) => b[1] - a[1])[0][0].split(",").map(Number);
      });
      invalidate();
      return found;
    },
    pixels() {       // draws one frame and reads it back: how many different colours are on the canvas
      updateCamera(); renderer.render(scene, camera);
      const gl = renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, data = new Uint8Array(w * h * 4), seen = new Set();
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, data);
      for (let i = 0; i < data.length; i += 4 * 97) { seen.add(data[i] << 16 | data[i + 1] << 8 | data[i + 2]); }
      const at = (px, py) => { const i = (Math.floor(py * (h - 1)) * w + Math.floor(px * (w - 1))) * 4; return [data[i], data[i + 1], data[i + 2]]; };
      return { colours: seen.size, top: at(0.5, 0.98), bottom: at(0.5, 0.03), middle: at(0.5, 0.5), width: w, height: h };
    },
    frameTime(frames) {       // average time of that many full frames, drawn back to back
      const started = performance.now();
      for (let i = 0; i < frames; i++) { step(0.016); updateCamera(); placeBubbles(); if (crowdOfParts) { chooseWhole(); crowdOfParts.write(figures); } renderer.render(scene, camera); }
      renderer.getContext().finish();
      return (performance.now() - started) / frames;
    },
  };
  return api;
}

// The colours, the letters and the sizes of the scene are the stylesheets'. WebKit runs this script before they are there: the whole
// office was built in the grey that stands for a missing colour, and stayed so. So the scene waits for them, but not for ever.
const STYLE_WAIT = 3000;       // milliseconds
const styleLinks = [...document.querySelectorAll('link[rel="stylesheet"]')], hasRules = (link) => { try { return Boolean(link.sheet && link.sheet.cssRules.length); } catch (error) { return false; } };       // (one that failed has an empty sheet)
const coloured = () => Boolean(getComputedStyle(body).getPropertyValue("--scene-floor").trim() && getComputedStyle(document.documentElement).getPropertyValue("--font").trim() && getComputedStyle(document.documentElement).getPropertyValue("--s4").trim());       // (--s4: of board.css alone; the readable letters give a --font without it)
const styled = () => coloured() && styleLinks.every(hasRules);
function stylesThere() {       // true: they are; false: not yet, after STYLE_WAIT or a failure
  return new Promise((done) => {
    if (styled()) { done(true); return; }
    let failed = styleLinks.some((link) => link.sheet && !hasRules(link));       // (one that failed before this script listened has an empty sheet)
    styleLinks.forEach((link) => link.addEventListener("error", () => { failed = true; }, { once: true }));
    const until = performance.now() + (coloured() ? STYLE_WAIT / 6 : STYLE_WAIT), look = window.setInterval(() => { if (styled() || failed || performance.now() > until) { window.clearInterval(look); done(styled()); } }, 50);
  });
}
// What is read from the stylesheets is read again.
function styleAgain() {
  if (clearRule) { clearView(); }
  fitButtons(); fitSticks(); countBelow();
  if (world) { world.recolor(); }
}
// The ones that are missing are asked for once more. When they come, now or late, the scene is painted again; when they do not, the page says so.
function awaitStyles() {
  const missing = styleLinks.filter((link) => !hasRules(link));
  const came = () => { styleAgain(); window.requestAnimationFrame(styleAgain); };       // (and once more with its new layout)
  missing.forEach((link) => {
    const again = link.cloneNode();
    [link, again].forEach((one) => one.addEventListener("load", came, { once: true }));
    again.addEventListener("error", () => { 
      if (hasRules(link)) { return; }
      if (!coloured()) { no3d("the colours of the scene did not load", again.href); } else if (/\/a11y\.css$/.test(again.href)) { console.error("office: a stylesheet did not load", again.href); } else { scriptFault("a stylesheet did not load", again.href); }       // (a11y.js speaks for its own)
     }, { once: true });
    link.after(again);
  });
}
async function start() {
  if (!board || !board.features) { no3d("the page data is missing"); return; }
  render();                      // the sheets and banners work even if the scene never comes up
  schedule();
  setMove(stick.on ? "stick" : "tap", false);
  const early = styled(), styles = stylesThere();
  // The filter of the list comes with the CEO's screen, and works without a scene too. Where its file does not come there is no filter.
  const screenFile = features.new_look ? import("./office-wall.js").then((file) => { listPart = file.chosen; render(); return file; })
    .catch((error) => { showing = "all"; show($("#show"), false); render(); scriptFault("the new look did not load", error); return null; }) : null;
  let THREE;
  try { THREE = await import("./vendor/three.module.min.js"); } catch (error) { no3d("the 3D library did not load", error); followAddress(); return; }
  try {
    const probe = document.createElement("canvas");
    if (!(window.WebGLRenderingContext && (probe.getContext("webgl2") || probe.getContext("webgl")))) { no3d("WebGL is not available"); followAddress(); return; }
    let newLook = null;
    if (features.new_look) {       // its own file, so without the flag nothing of it is even loaded
      try { newWall = await screenFile; if (newWall) { newLook = await import("./office-look.js"); } else { body.classList.remove("look-new"); } } catch (error) { newWall = null; scriptFault("the new look did not load", error); body.classList.remove("look-new"); }
    }
    if (newLook) { built = newLook.PLAN; plan = layout(model.people); }       // its rooms are not where they were
    const complete = await styles;
    if (!early && complete) { styleAgain(); }       // (the buttons were measured before)
    world = buildWorld(THREE, newLook);
    if (!complete) { awaitStyles(); }
  } catch (error) {
    if (/webgl|context/i.test(String(error && error.message))) { no3d("the 3D context could not be created", error); } else { scriptFault("the scene could not be built", error); no3d("the scene could not be built"); }
    followAddress(); return;
  }
  try { world.sync(); } catch (error) { scriptFault("the scene could not be filled", error); }
  setMove(stick.on ? "stick" : "tap", false);
  followAddress();
}
start();
