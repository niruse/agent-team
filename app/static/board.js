// The board page script. It patches the server-rendered page in place on every refresh
// (docs/design.md). All text comes from the strings table the server put on <body data-strings>;
// all text goes in with textContent.
(function () {
  "use strict";

  var body = document.body;

  function $(selector, root) { return (root || document).querySelector(selector); }
  function show(node, on) { if (node && node.hidden === Boolean(on)) { node.hidden = !on; } }

  // A fault in this script is shown as a fault in this script (never as "no connection") and is
  // written to the console with its details.
  function scriptFault(where, error) {
    if (window.console && console.error) { console.error("board: " + where, error); }
    faultSeen = true;
    turn("script", true);
  }
  // What a screen reader is told. Everything that happens in one refresh is one message: two messages set one
  // after the other would be read as the last one only.
  var news = [], telling = null;
  function tell(text) {
    if (!text || news.indexOf(text) >= 0) { return; }
    news.push(text);
    if (telling === null) { telling = window.setTimeout(function () { telling = null; setText($("#live"), news.splice(0).join(". ")); }, 60); }
  }
  // Connection lost, access ended, a fault in the page: said once when the banner appears, and once when it goes.
  var NEWS = { offline: "", auth: "", a11y: "", script: "live_fixed" };       // what is said when it goes; when it appears, its own words
  function turn(name, on) {
    var banner = $('[data-banner="' + name + '"]');
    if (!banner || banner.hidden === !on) { return; }
    show(banner, on);
    if (!(name in NEWS)) { return; }
    if (on) { tell(banner.textContent.trim().replace(/\.$/, "")); } else if (NEWS[name]) { tell(t(NEWS[name])); }
  }
  document.addEventListener("a11y:failed", function (event) { event.preventDefault(); turn("a11y", event.detail); });       // (a11y.js)
  window.addEventListener("error", function (event) { scriptFault("uncaught error", event.error || event.message); });
  window.addEventListener("unhandledrejection", function (event) { scriptFault("unhandled rejection", event.reason); });

  var S, board, knownPeople;
  try {
    S = JSON.parse(body.getAttribute("data-strings") || "{}");
    board = JSON.parse(body.getAttribute("data-board") || "null");
    knownPeople = JSON.parse(body.getAttribute("data-search") || "null");
  } catch (error) {
    scriptFault("the page data could not be read", error);
    return; // the server-rendered page stays as it is
  }
  if (!board || !board.features) { scriptFault("the page data is incomplete", board); return; }

  var AGENT_ORDER = ["working", "blocked", "meeting", "idle", "off"];
  var TASK_ORDER = ["blocked", "doing", "review", "todo"];
  var QUIET_MS = 30 * 60 * 1000;
  var MAX_INTERVAL_MS = 5 * 60 * 1000;
  var DONE_SHOWN = 5, IDLE_SHOWN = 3;
  var PAUSE_KEY = "board-refresh-paused";

  var features = board.features;
  var baseInterval = Math.max(5, Number(board.refresh_seconds) || 10) * 1000;
  var interval = baseInterval;
  var receivedAt = performance.now();
  var paused = false, stopped = false, slowed = false, busy = false, timer = null;
  var showAllDone = false, showAllIdle = false, focusKey = null, faultSeen = false, goodAnswer = false;
  var field = window.peopleSearch && knownPeople ? $("#search-field") : null, found = null; // the search for people: its field, and who was found (null: nothing is searched)
  var shown = null; // what the last render showed, for the live region: {status: {id}, late: {id}, stale}
  try { paused = window.localStorage.getItem(PAUSE_KEY) === "1"; } catch (error) { paused = false; }

  // ---- small helpers ---------------------------------------------------------------------
  function t(id) { return Object.prototype.hasOwnProperty.call(S, id) ? S[id] : id; }
  function fill(template, key, value) { return template.split("{" + key + "}").join(String(value)); }
  function around(template, key) {
    var at = template.indexOf("{" + key + "}");
    return at < 0 ? [template, ""] : [template.slice(0, at), template.slice(at + key.length + 2)];
  }
  function labelRest(text) {
    var at = text.indexOf(":");
    return at < 0 ? ["", text] : [text.slice(0, at + 1), text.slice(at + 1)];
  }
  function setText(node, text) { if (node && node.textContent !== text) { node.textContent = text; } }
  function setAttr(node, name, value) {
    if (!node) { return; }
    if (value === null || value === undefined) {
      if (node.hasAttribute(name)) { node.removeAttribute(name); }
    } else if (node.getAttribute(name) !== String(value)) {
      node.setAttribute(name, String(value));
    }
  }
  // The language of a text that people wrote, by the majority of its letters (as strings.py does).
  function tongue(text) {
    var hebrew = (String(text || "").match(/[\u0590-\u05FF]/g) || []).length, latin = (String(text || "").match(/[A-Za-z\u00C0-\u024F]/g) || []).length;
    return hebrew + latin ? (hebrew >= latin ? "he" : "en") : "";
  }
  function setSaid(node, text) {       // its direction by the same majority; its language only when it is not the page's own
    var code = tongue(text);
    setText(node, text);
    setAttr(node, "dir", code ? (code === "he" ? "rtl" : "ltr") : "auto");
    setAttr(node, "lang", code && code !== document.documentElement.lang ? code : null);
  }
  function el(tag, className, attrs) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    Object.keys(attrs || {}).forEach(function (name) { node.setAttribute(name, attrs[name]); });
    for (var i = 3; i < arguments.length; i++) { node.appendChild(arguments[i]); }
    return node;
  }
  // For what is kept by an id from the board: a plain `{}` already has something under "constructor" and its like.
  function byName() { return Object.create(null); }
  var numberFormat = new Intl.NumberFormat("en-GB");       // 200,507: the same in both languages
  function parse(iso) { return typeof iso === "string" ? Date.parse(iso) : NaN; }
  // "Now" is the server's clock at the last answer plus the time that passed here since.
  function now() { return parse(board.generated_at) + (performance.now() - receivedAt); }

  var partsFormat = new Intl.DateTimeFormat("en-GB", { // digits only: how a date is written is in the strings
    timeZone: "Asia/Jerusalem", hourCycle: "h23",
    year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
  });
  function parts(ms) {
    var out = {};
    partsFormat.formatToParts(new Date(ms)).forEach(function (part) { out[part.type] = part.value; });
    return out;
  }
  function day(name, p) { // a date the way the page's language writes it (date_short, date_full, months)
    var values = { dd: p.day, d: Number(p.day), mm: p.month, yyyy: p.year, month: t("months").split(" ")[Number(p.month) - 1] };
    return Object.keys(values).reduce(function (text, key) { return fill(text, key, values[key]); }, name);
  }
  var YEAR_AWAY = 183 * 86400000; // a date in another year says which year only when it is further away than this (as in app/view.py)
  function clock(ms, nowMs) { // HH:mm in Israel time, with the date in front when it is not today
    if (isNaN(ms)) { return ""; }
    var p = parts(ms), n = parts(nowMs), text = p.hour + ":" + p.minute;
    return (p.day === n.day && p.month === n.month && p.year === n.year) ? text : day(t(p.year === n.year || Math.abs(ms - nowMs) <= YEAR_AWAY ? "date_short" : "date_full"), p) + " " + text;
  }
  function absolute(ms) {
    if (isNaN(ms)) { return ""; }
    var p = parts(ms);
    return day(t("date_full"), p) + " " + p.hour + ":" + p.minute;
  }
  function rel(ms, nowMs) {
    if (isNaN(ms)) { return t("rel_unknown"); }
    var seconds = (nowMs - ms) / 1000;
    if (seconds < -60) { return t("rel_unknown"); }
    var minutes = Math.floor(Math.max(0, seconds) / 60);
    if (minutes < 1) { return t("rel_now"); }
    if (minutes === 1) { return t("rel_min_one"); }
    if (minutes < 60) { return fill(t("rel_min"), "n", minutes); }
    if (minutes < 120) { return t("rel_hour_one"); }
    if (minutes < 180) { return t("rel_hour_two"); }
    var hours = Math.floor(minutes / 60);
    if (hours < 24) { return fill(t("rel_hours"), "n", hours); }
    if (hours < 48) { return t("rel_yesterday"); }
    return hours < 72 ? t("rel_day_two") : fill(t("rel_days"), "n", Math.floor(hours / 24));
  }
  function dur(minutes) {
    if (typeof minutes !== "number" || !isFinite(minutes)) { return t("value_missing"); }
    if (minutes === 1) { return t("dur_min_one"); }
    if (minutes < 120) { return fill(t("dur_min"), "n", minutes); }
    var hours = Math.floor(minutes / 60);
    if (hours >= 48) { return hours < 72 ? t("dur_day_two") : fill(t("dur_days"), "n", Math.floor(hours / 24)); }
    return hours === 2 ? t("dur_hour_two") : fill(t("dur_hours"), "n", hours);
  }
  function countText(name, n) { return n === 1 ? t(name + "_one") : fill(t(name), "n", n); }
  function keyed(items) { // [key, item]: the id, or id#2 for a repeated id
    var seen = byName();
    return items.map(function (item) {
      var count = seen[item.id] = (seen[item.id] || 0) + 1;
      return [count === 1 ? item.id : item.id + "#" + count, item];
    });
  }
  function rank(order, value) { var at = order.indexOf(value); return at < 0 ? order.length : at; }
  function stableSort(pairs, compare) {
    return pairs.map(function (pair, index) { return [pair, index]; })
      .sort(function (a, b) { return compare(a[0][1], b[0][1]) || a[1] - b[1]; })
      .map(function (entry) { return entry[0]; });
  }
  function compareAgents(a, b) {
    return (a.invalid ? 1 : 0) - (b.invalid ? 1 : 0) || rank(AGENT_ORDER, a.state) - rank(AGENT_ORDER, b.state);
  }

  // Lateness by the same rule as the server (overdue: the deadline has passed and the task is not
  // done), worked out on the page's clock so it keeps moving while the page is paused or offline.
  // A faulty field does not hide it; only a record that cannot be read at all has no lateness.
  function withTiming(task, nowMs) {
    var deadline = parse(task.deadline), overdue = false, late = 0;
    if (!task.invalid && !isNaN(deadline)) {
      if (task.status === "done") {
        var finished = parse(task.finished);
        if (!isNaN(finished) && finished > deadline) { late = Math.floor((finished - deadline) / 60000); }
      } else if (nowMs > deadline) {
        overdue = true; late = Math.floor((nowMs - deadline) / 60000);
      }
    }
    var copy = {};
    Object.keys(task).forEach(function (name) { copy[name] = task[name]; });
    copy.overdue = overdue; copy.late_min = late;
    return copy;
  }
  function taskGroup(task) { return task.invalid ? 3 : (task.overdue ? 0 : (task.status === "done" ? 2 : 1)); }
  function byId(a, b) { return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0); }
  function compareTasks(a, b) {
    var group = taskGroup(a) - taskGroup(b);
    if (group || a.invalid) { return group; }
    if (a.status === "done" && !a.overdue) { // finished: the newest finish first
      var fa = parse(a.finished), fb = parse(b.finished);
      fa = isNaN(fa) ? -Infinity : fa; fb = isNaN(fb) ? -Infinity : fb;
      return fa !== fb ? (fa > fb ? -1 : 1) : byId(a, b);
    }
    if (a.overdue) {
      var late = (b.late_min || 0) - (a.late_min || 0);
      if (late) { return late; }
    } else {
      var status = rank(TASK_ORDER, a.status) - rank(TASK_ORDER, b.status);
      if (status) { return status; }
    }
    var da = parse(a.deadline), db = parse(b.deadline);
    da = isNaN(da) ? Infinity : da; db = isNaN(db) ? Infinity : db;
    return da !== db ? (da < db ? -1 : 1) : byId(a, b);
  }

  // ---- cards -----------------------------------------------------------------------------
  function newBadges(withLate) {
    var badges = el("span", "badges");
    if (withLate) { badges.appendChild(el("span", "badge badge--late")); }
    badges.appendChild(el("span", "badge badge--state", { "data-kind": "" }));
    return badges;
  }
  function setBadge(card, kind, text) {
    var badge = $(".badge--state", card);
    setAttr(badge, "data-kind", kind); setText(badge, text); show(badge, kind);
  }
  function newFault() {
    return el("p", "card__fault", {}, el("span", "pre"), el("bdi"), el("span", "post"));
  }
  function setFault(card, item) {
    var fields = (!item.invalid && Array.isArray(item.faults)) ? item.faults.map(function (name) {
      return t("field_" + name) === "field_" + name ? name : t("field_" + name); // the field's label
    }).join(", ") : "";
    var text = around(t("card_fault"), "fields");
    setText($(".card__fault .pre", card), text[0]); setText($(".card__fault bdi", card), fields);
    setText($(".card__fault .post", card), text[1]); show($(".card__fault", card), fields);
  }
  function newAgent(key) {
    var card = el("li", "card agent", { "data-id": key },
      el("div", "card__head", {}, el("h3", "card__title", {}, el("bdi")), newBadges(false)),
      el("p", "card__doing", {}, el("bdi")),
      el("p", "card__meta", {},
        el("span", "meta__state"),
        el("span", "meta__computer"),
        el("span", "meta__rank"),
        el("span", "meta__dept", {}, el("bdi")),
        el("span", "meta__task", {}, el("span", "pre"), el("bdi", "", { dir: "ltr" }), el("span", "post")),
        el("time", "meta__time"),
        el("span", "meta__quiet")),
      el("details", "card__more", {}, el("summary", "", {}, document.createTextNode(t("card_more")), el("span", "sr-only", {}, document.createTextNode(": "), el("bdi", "more__who"))),
        el("dl", "numbers"), el("h4", "more__h"), el("ul", "card__lessons")),
      newFault());
    if (field) { card.insertBefore(el("p", "card__found", {}, el("span", "pre"), el("span", "found__what"), el("span", "post")), $(".card__doing", card)); }
    return card;
  }

  // ---- the search for people (docs/search.md; the rule is in search.js) ------------------------
  // What is typed stays in this page: it is not sent, not kept, and taken out of the address.
  function patchFound(card, by) {
    var line = $(".card__found", card);
    if (!line) { return; }
    var said = (by || []).map(function (one) { return one.kind === "doing" ? t("search_by_doing") : one.text; }), key = JSON.stringify(said);
    show(line, said.length);
    if (line.getAttribute("data-text") === key) { return; }
    line.setAttribute("data-text", key);
    var words = around(t("search_by"), "what"), what = $(".found__what", line);
    setText($(".pre", line), words[0]); setText($(".post", line), words[1]);
    what.replaceChildren();
    said.forEach(function (text, n) {
      var part = el("bdi"); setSaid(part, text);
      if (n) { what.appendChild(document.createTextNode(", ")); }
      what.appendChild(part);
    });
  }
  function foundText(n) { return n ? countText("search_count", n) : t("search_count_none"); }
  function startSearch() {
    var resting = null, counted = "";
    show($("#search"), true); show($("#search-box"), true);
    var address = new URL(window.location.href);
    if (address.searchParams.has("q")) {
      address.searchParams.delete("q");
      window.history.replaceState(window.history.state, "", address.pathname + address.search + address.hash);
    }
    function changed() {
      render();
      window.clearTimeout(resting);       // said once, when the typing rests
      resting = window.setTimeout(function () { if (found) { counted = foundText(found.length) + (found.length ? "" : ". " + t("search_try")); tell(counted); } }, 700);
      if (!found && counted && $("#live").textContent.indexOf(counted) >= 0) { setText($("#live"), ""); }       // a count that is no longer true is not read out later
    }
    field.addEventListener("input", changed);
    field.addEventListener("keydown", function (event) {
      if (event.isComposing) { return; }
      if (event.key === "Enter") { field.blur(); }       // the phone's keyboard goes, the list is seen
      if (event.key === "Escape" && field.value) { event.preventDefault(); field.value = ""; changed(); }       // Chromium does this by itself in a search field, WebKit does not
    });
    $("#search-clear").addEventListener("click", function () { field.value = ""; changed(); field.focus(); });
  }
  // The numbers and what to improve, as on the office's card (accessibility review, M1: the list is the office's equal).
  function returnsText(n) { return n < 3 ? t(["returns_none", "returns_one", "returns_two"][n]) : fill(t("returns_many"), "n", numberFormat.format(n)); }
  function patchMore(card, a) {
    var more = $(".card__more", card), numbers = ["tokens", "actions", "returns"].filter(function (name) { return !a.invalid && typeof a[name] === "number"; });
    var lessons = a.invalid ? [] : (a.lessons || []), key = JSON.stringify([numbers.map(function (name) { return a[name]; }), lessons]);
    setSaid($(".more__who", more), a.role || a.id);
    show(more, numbers.length || lessons.length);
    if (more.getAttribute("data-text") === key) { return; }
    more.setAttribute("data-text", key);
    $(".numbers", more).replaceChildren.apply($(".numbers", more), numbers.map(function (name) {
      var value = el("dd");
      if (name === "returns") { setText(value, returnsText(a[name])); } else { value.appendChild(el("bdi", "", { dir: "ltr" })); setText(value.firstChild, numberFormat.format(a[name])); }
      var item = el("div", "fact fact--" + name, {}, el("dt"), value);
      setText(item.firstChild, t("label_" + name));
      return item;
    }));
    show($(".numbers", more), numbers.length);
    setText($(".more__h", more), t("h_lessons")); show($(".more__h", more), lessons.length);
    $(".card__lessons", more).replaceChildren.apply($(".card__lessons", more), lessons.map(function (lesson) {
      var line = el("li", "", {}, el("bdi")); setSaid(line.firstChild, lesson); return line;
    }));
    show($(".card__lessons", more), lessons.length);
  }
  function patchAgent(card, a, nowMs, capped) {
    var invalid = Boolean(a.invalid), state = invalid ? "" : (a.state || "");
    var updated = parse(a.updated);
    var plain = state === "working" || state === "meeting" || state === "idle" || state === "off";
    setAttr(card, "data-state", state);
    show(card, !capped);
    setAttr(card, "data-invalid", invalid ? "true" : null);
    setSaid($(".card__title bdi", card), a.role || a.id);
    setBadge(card, invalid ? "invalid" : (state === "blocked" ? "blocked" : ""),
      invalid ? t("chip_invalid") : (state === "blocked" ? t("state_blocked") : ""));
    var doing = invalid || state === "off" ? "" : (a.doing || "");
    setSaid($(".card__doing bdi", card), doing); show($(".card__doing", card), doing);
    show($(".card__meta", card), !invalid);
    setText($(".meta__state", card), plain ? t("state_" + state) : ""); show($(".meta__state", card), plain);
    setText($(".meta__rank", card), t(a.rank === "manager" ? "rank_manager" : "rank_worker")); show($(".meta__rank", card), !invalid);
    patchMore(card, a);
    setText($(".meta__computer", card), a.computer ? t("computer_" + a.computer) : ""); show($(".meta__computer", card), a.computer);
    setSaid($(".meta__dept bdi", card), a.dept || ""); show($(".meta__dept", card), a.dept);
    var task = around(t("agent_task"), "id");
    setText($(".meta__task .pre", card), task[0]); setText($(".meta__task bdi", card), a.task || "");
    setText($(".meta__task .post", card), task[1]); show($(".meta__task", card), a.task);
    var time = $(".meta__time", card);
    setAttr(time, "datetime", a.updated || ""); setAttr(time, "title", absolute(updated));
    setText(time, rel(updated, nowMs));
    setText($(".meta__quiet", card), t("agent_quiet"));
    show($(".meta__quiet", card), !invalid && state === "working" && !isNaN(updated) && nowMs - updated > QUIET_MS);
    setFault(card, a);
  }
  function fact(name, value) { return el("div", "fact fact--" + name, {}, el("dt"), value); }
  function newTask(key) {
    var card = el("li", "card task", { "data-id": key },
      el("div", "card__head", {},
        el("h3", "card__title", {}, el("bdi", "id"), document.createTextNode(" "), el("span", "title__text", { dir: "auto" })),
        newBadges(true)),
      el("p", "card__doing", {}, el("bdi")),
      el("dl", "facts", {},
        fact("status", el("dd")),
        fact("deadline", el("dd", "", {}, el("time", "", { dir: "ltr" }))),
        fact("owner", el("dd", "", {}, el("bdi"))),
        fact("reviewer", el("dd", "", {}, el("bdi"))),
        fact("estimate", el("dd")),
        fact("actual", el("dd", "", {}, el("span", "actual__value"), document.createTextNode(" "), el("span", "actual__over")))),
      newFault());
    if (features.new_look) { card.insertBefore(el("p", "card__meta card__finish"), card.lastElementChild); }
    return card;
  }
  // When a task is expected to be finished, by the same rule as the server and the office's card.
  function finishText(task, nowMs) {
    if (task.invalid || task.status === "done") { return ""; }
    var said = parse(task.expected), at = isNaN(said) ? parse(task.started) + (task.estimate_min || NaN) * 60000 : said;
    return at > nowMs ? fill(t("wall_finish"), "time", clock(at, nowMs)) : (task.overdue ? t("wall_finish_unknown") : "");
  }
  function lateText(minutes) {
    return minutes >= 1 ? fill(t("task_late"), "dur", dur(minutes)) : t("task_late_soon");
  }
  function patchTask(card, task, nowMs, capped) {
    var invalid = Boolean(task.invalid), status = invalid ? "" : (task.status || "");
    var overdue = Boolean(task.overdue) && !invalid, done = status === "done";
    var plain = status === "todo" || status === "doing" || status === "review" || status === "done";
    var deadline = parse(task.deadline);
    setAttr(card, "data-status", status);
    setAttr(card, "data-overdue", overdue ? "true" : "false");
    setAttr(card, "data-invalid", invalid ? "true" : null);
    show(card, !capped);
    setText($(".card__title .id", card), task.id);
    setAttr($(".card__title .id", card), "dir", invalid ? null : "ltr");
    setSaid($(".title__text", card), task.title || "");
    setText($(".badge--late", card), overdue ? lateText(task.late_min) : ""); show($(".badge--late", card), overdue);
    setBadge(card, invalid ? "invalid" : (status === "blocked" ? "blocked" : ""),
      invalid ? t("chip_invalid") : (status === "blocked" ? t("status_blocked") : ""));
    var doing = invalid ? "" : (task.doing || "");
    setSaid($(".card__doing bdi", card), doing); show($(".card__doing", card), doing);
    show($(".facts", card), !invalid);
    setText($(".fact--status dt", card), t("label_status"));
    setText($(".fact--status dd", card), plain ? t("status_" + status) : ""); show($(".fact--status", card), plain);
    setText($(".fact--deadline dt", card), t("label_deadline"));
    var time = $(".fact--deadline time", card);
    setAttr(time, "datetime", task.deadline || ""); setAttr(time, "title", absolute(deadline));
    setText(time, clock(deadline, nowMs) || t("value_missing"));
    setText($(".fact--owner dt", card), t("label_owner"));
    setSaid($(".fact--owner bdi", card), task.owner_name || t("value_missing"));
    setText($(".fact--reviewer dt", card), t("label_reviewer"));
    setSaid($(".fact--reviewer bdi", card), task.reviewer_name || t("value_missing"));
    setText($(".fact--estimate dt", card), t("label_estimate"));
    setText($(".fact--estimate dd", card), dur(task.estimate_min));
    setText($(".fact--actual dt", card), t("label_actual"));
    setText($(".actual__value", card), dur(task.actual_min));
    setText($(".actual__over", card), t("task_over_estimate"));
    show($(".actual__over", card), done && typeof task.actual_min === "number" &&
      typeof task.estimate_min === "number" && task.actual_min > task.estimate_min);
    show($(".fact--actual", card), done);
    var finish = features.new_look ? finishText(task, nowMs) : "", line = $(".card__finish", card);
    if (line) { setText(line, finish); show(line, finish); }
    setFault(card, task);
  }

  // One list, patched in place: existing cards are updated, new ones added, missing ones removed,
  // and a card is moved only when its position changed. The list itself is never replaced.
  function patchList(list, pairs, create, patch) {
    if (!list) { return; }
    var existing = byName();
    Array.prototype.forEach.call(list.children, function (card) { existing[card.getAttribute("data-id")] = card; });
    var wanted = byName();
    pairs.forEach(function (pair) { wanted[pair[0]] = true; });
    Object.keys(existing).forEach(function (key) {
      if (!wanted[key]) { list.removeChild(existing[key]); delete existing[key]; }
    });
    var cursor = list.firstElementChild;
    pairs.forEach(function (pair, index) {
      var card = existing[pair[0]] || create(pair[0]);
      try {
        patch(card, pair[1], index);
      } catch (error) { // one card must not stop the others
        scriptFault("a card could not be shown (" + pair[0] + ")", error);
      }
      if (card === cursor) { cursor = cursor.nextElementSibling; } else { list.insertBefore(card, cursor); }
    });
  }

  // ---- the whole page --------------------------------------------------------------------
  function setBanner(name, on, text) {
    var banner = $('[data-banner="' + name + '"]');
    if (!banner) { return; }
    if (text !== undefined) {
      var split = labelRest(text);
      setText($(".banner__label", banner), split[0]);
      setText($(".banner__rest", banner), split[1]);
    }
    turn(name, Boolean(on));
  }

  // One short sentence for screen readers, only when something changed since the last render.
  function announce(tasks, stale) {
    var next = { status: byName(), late: byName(), stale: stale }, changes = [];
    tasks.forEach(function (pair) {
      var task = pair[1];
      if (task.invalid) { return; }
      next.status[task.id] = task.status || ""; next.late[task.id] = Boolean(task.overdue);
      if (!shown || !(task.id in shown.status)) { return; }
      if (task.status && shown.status[task.id] !== task.status) {
        changes.push(fill(fill(t("live_task_status"), "id", task.id), "status", t("status_" + task.status)));
      }
      if (task.overdue && !shown.late[task.id]) { changes.push(fill(t("live_task_late"), "id", task.id)); }
    });
    if (shown && shown.stale !== stale) { changes.push(stale ? t("live_stale") : t("live_fresh")); }
    shown = next;
    if (!changes.length) { return; }
    var text = changes.slice(0, 2).join(". ");
    if (changes.length > 2) { text += ". " + countText("live_more", changes.length - 2); }
    tell(text);
  }

  function draw() {
    var nowMs = now();
    var agents = features.agents ? stableSort(keyed(board.agents || []), compareAgents) : [];
    var tasks = features.tasks ? stableSort(keyed(board.tasks || []).map(function (pair) {
      return [pair[0], withTiming(pair[1], nowMs)];
    }), compareTasks) : [];
    var snapshot = parse(board.snapshot_at);
    var stale = Boolean(board.stale);

    // header
    var updated = $("#updated");
    if (updated) {
      var staleClock = stale && !isNaN(snapshot);
      var template = around(staleClock ? t("updated_stale") : t("updated_at"), staleClock ? "time" : "rel");
      var time = $("time", updated);
      // nothing read yet: a sentence of its own, "updated" and "at an unknown time" do not join in every language
      var unknown = !staleClock && rel(snapshot, nowMs) === t("rel_unknown");
      setText($(".pre", updated), unknown ? "" : template[0]); setText($(".post", updated), unknown ? "" : template[1]);
      setText(time, unknown ? t("updated_unknown") : (staleClock ? clock(snapshot, nowMs) : rel(snapshot, nowMs)));
      setAttr(time, "datetime", board.snapshot_at || ""); setAttr(time, "title", absolute(snapshot));
      setAttr(time, "dir", staleClock ? "ltr" : null);
    }
    var polling = features.auto_refresh && !paused && !stopped;
    setText($("#refresh-state"), polling ? (slowed ? t("refresh_slow") : "") : t("refresh_off"));
    show($("#refresh-state"), !polling || slowed);
    var toggle = $("#refresh-toggle");
    if (toggle) {
      show(toggle, features.auto_refresh && !stopped); // after a 401 there is nothing left to pause
      setText(toggle, paused ? t("refresh_resume") : t("refresh_pause"));
      setAttr(toggle, "aria-pressed", paused ? "true" : "false");
    }
    setText($("#refresh-now"), t("refresh_now"));
    show($("#refresh-now"), !polling);

    // banners
    var staleBanner = $('[data-banner="stale"]');
    if (staleBanner) {
      var staleText = labelRest(isNaN(snapshot) ? t("banner_stale_never") : t("banner_stale"));
      var rest = around(staleText[1], "time");
      setText($(".banner__label", staleBanner), staleText[0]);
      setText($(".pre", staleBanner), rest[0]); setText($(".post", staleBanner), rest[1]);
      setText($("time", staleBanner), clock(snapshot, nowMs));
      setAttr($("time", staleBanner), "datetime", board.snapshot_at || "");
      show(staleBanner, stale);
    }
    setBanner("demo", board.mode === "demo", t("banner_demo"));
    var items = agents.concat(tasks).map(function (pair) { return pair[1]; });
    var unreadable = items.filter(function (item) { return item.invalid; }).length;
    var faulty = items.filter(function (item) { return !item.invalid && item.faults && item.faults.length; }).length;
    setBanner("problems", unreadable > 0, unreadable ? countText("banner_problems", unreadable) : undefined);
    setBanner("faults", faulty > 0, faulty ? countText("banner_faults", faulty) : undefined);

    // the one summary: how many tasks are late; and the tab title
    var late = tasks.filter(function (pair) { return pair[1].overdue; }).length;
    setText($(".summary__late"), late ? countText("summary_late", late) : "");
    show($(".summary"), late > 0);
    var title = (late ? fill(t("title_late_prefix"), "n", late) + " " : "") + t("app_title");
    if (document.title !== title) { document.title = title; }

    // lists and empty states
    var emptyAll = features.agents && features.tasks && !agents.length && !tasks.length;
    show($("#empty-board"), emptyAll);
    show($("section.agents"), features.agents && !emptyAll);
    show($("section.tasks"), features.tasks && !emptyAll);
    show($("section.agents .empty"), !agents.length);
    show($("section.tasks .empty"), !tasks.length);
    // employees who are free, beyond the first few, stay hidden until "show more" is pressed
    var idleSeen = 0, hiddenIdle = 0, resting = byName();
    found = field ? window.peopleSearch.find(field.value, agents.map(function (pair) { return pair[1]; }), board.tasks || [], knownPeople) : null;
    var by = byName(), listed = agents;
    if (found) {       // whoever is found first, the best at the top; the others stay in the page, hidden
      listed = found.map(function (one) { by[agents[one.at][0]] = one.by; return agents[one.at]; });
      agents.forEach(function (pair) { if (!by[pair[0]]) { resting[pair[0]] = true; listed.push(pair); } });
    }
    agents.forEach(function (pair) {
      if (!found && !pair[1].invalid && pair[1].state === "idle") {
        idleSeen += 1;
        if (idleSeen > IDLE_SHOWN && !showAllIdle) { resting[pair[0]] = true; hiddenIdle += 1; }
      }
    });
    patchList($("#agents-list"), listed, newAgent, function (card, a) {
      var key = card.getAttribute("data-id");
      patchAgent(card, a, nowMs, resting[key]); patchFound(card, by[key]);
    });
    if (field) {
      setText($("#search-count"), found ? foundText(found.length) : ""); show($("#search-count"), found);
      show($("#search-try"), found && !found.length); show($("#search-all"), false); show($("#search-clear"), field.value);
      show($("#search-hint"), !field.value);       // room for whoever is found, on a phone on its side too; hidden it still describes the field
    }
    var moreIdle = $("#idle-more");
    setText(moreIdle, hiddenIdle ? countText("agents_more_idle", hiddenIdle) : ""); show(moreIdle, hiddenIdle > 0);

    // finished tasks beyond the first few stay hidden until "show more" is pressed
    var doneSeen = 0, hiddenDone = 0, capped = byName();
    tasks.forEach(function (pair) {
      if (!pair[1].invalid && pair[1].status === "done" && !pair[1].overdue) {
        doneSeen += 1;
        if (doneSeen > DONE_SHOWN && !showAllDone) { capped[pair[0]] = true; hiddenDone += 1; }
      }
    });
    patchList($("#tasks-list"), tasks, newTask, function (card, task) {
      patchTask(card, task, nowMs, capped[card.getAttribute("data-id")]);
    });
    var more = $("#done-more");
    setText(more, hiddenDone ? countText("tasks_more_done", hiddenDone) : ""); show(more, hiddenDone > 0);
    if (focusKey) {
      var target = Array.prototype.filter.call(document.querySelectorAll(focusKey[0] + " > li"), function (card) {
        return card.getAttribute("data-id") === focusKey[1];
      })[0];
      focusKey = null;
      if (target) { target.setAttribute("tabindex", "-1"); target.focus(); }
    }
    announce(tasks, stale);
  }

  function render() {
    // A fault is shown until a later good answer has been drawn without a new fault.
    var clear = goodAnswer;
    goodAnswer = false;
    if (clear) { faultSeen = false; }
    try { draw(); } catch (error) { scriptFault("the board could not be shown", error); }
    if (clear && !faultSeen) { turn("script", false); }
  }

  // ---- refresh ---------------------------------------------------------------------------
  function sameFeatures(a, b) {
    return a && b && a.agents === b.agents && a.tasks === b.tasks && a.auto_refresh === b.auto_refresh &&
      ["office", "new_look", "a11y_menu", "tall_sheets", "search"].every(function (name) { return Boolean(a[name]) === Boolean(b[name]); });
  }
  // Three different things can go wrong and they are told apart: the server cannot be reached or
  // answers with an error (offline banner, keep trying); the answer is not a board (a fault,
  // reported as one); the page fails to show it (a fault, reported by render()).
  function load() {
    if (busy) { return Promise.resolve(); }
    busy = true;
    // The page says which language it is in, and the sample board and the messages follow it.
    return fetch("/api/board?lang=" + encodeURIComponent(document.documentElement.lang), { credentials: "same-origin", cache: "no-store", headers: { Accept: "application/json" } })
      .then(function (response) {
        if (response.status === 401 || response.status === 403) {
          stopped = true; setBanner("offline", false); setBanner("auth", true);
          return;
        }
        if (response.status === 429) { // keep the data, slow down until a success
          slowed = true; interval = Math.min(interval * 2, MAX_INTERVAL_MS);
          return;
        }
        if (!response.ok) { setBanner("offline", true); return; }
        return response.text().then(function (text) {
          var data;
          try { data = JSON.parse(text); } catch (error) { scriptFault("the server's answer was not JSON", error); return; }
          if (!data || !data.features || !Array.isArray(data.agents) || !Array.isArray(data.tasks)) {
            scriptFault("the server's answer was not a board", data); return;
          }
          if (!sameFeatures(data.features, features)) { window.location.reload(); return; } // a switch was flipped
          board = data; receivedAt = performance.now();
          slowed = false; goodAnswer = true;
          // the connection is back only when a good answer came, and the data is up to date only when it is not old
          if (!data.stale && !$('[data-banner="offline"]').hidden) { tell(t("live_fresh")); }
          interval = baseInterval = Math.max(5, Number(data.refresh_seconds) || baseInterval / 1000) * 1000;
          setBanner("offline", false);
        });
      }, function () { setBanner("offline", true); }) // the request itself failed: no connection
      .then(function () { busy = false; render(); }, function (error) { busy = false; scriptFault("refresh failed", error); render(); });
  }
  function schedule() {
    window.clearTimeout(timer);
    timer = window.setTimeout(tick, interval);
  }
  function tick() {
    var polling = features.auto_refresh && !paused && !stopped;
    if (polling && !document.hidden) { load().then(schedule); } else { render(); schedule(); } // the page's clock still moves
  }

  var toggle = $("#refresh-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      paused = !paused;
      try { window.localStorage.setItem(PAUSE_KEY, paused ? "1" : "0"); } catch (error) { /* private mode: not remembered */ }
      render();
      if (!paused) { tick(); }
    });
  }
  var refreshNow = $("#refresh-now");
  if (refreshNow) {
    refreshNow.addEventListener("click", function () {
      if (stopped) { window.location.reload(); return; }
      load().then(schedule);
    });
  }
  // "Show more" under a list: everything is shown, and the keyboard goes on from the first card that was hidden.
  function whenAsked(button, list, open) {
    if (!button) { return; }
    button.addEventListener("click", function () {
      var first = Array.prototype.filter.call(document.querySelectorAll(list + " > li"), function (card) { return card.hidden; })[0];
      open(); focusKey = first ? [list, first.getAttribute("data-id")] : null;
      render();
    });
  }
  whenAsked($("#done-more"), "#tasks-list", function () { showAllDone = true; });
  whenAsked($("#idle-more"), "#agents-list", function () { showAllIdle = true; });
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && features.auto_refresh && !paused && !stopped) { tick(); }
  });

  if (field) { startSearch(); }
  render();
  schedule();
})();
