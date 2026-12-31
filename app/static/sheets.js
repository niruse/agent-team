// What every sheet shows about itself, on every page (docs/office-spec.md, section 21): whether there is more below or
// above, and which of its two heights it has. It watches the sheets and is called by nobody: whoever opens or fills one
// needs to know nothing of this. How it looks is in sheets.css; its texts are in the page.
(function () {
  "use strict";
  var root = document.documentElement, byKey = false, measured = new WeakMap();
  var fromBottom = window.matchMedia("(max-width: 899px) and (min-height: 460px)");
  function set(node, name, value) { if (node.getAttribute(name) !== value) { node.setAttribute(name, value); } }
  function size(sheet, name, pixels) { var value = Math.ceil(pixels) + "px"; if (sheet.style.getPropertyValue(name) !== value) { sheet.style.setProperty(name, value); } }
  // A title whose longest word does not fit beside the buttons takes the lines under them: a word is broken only when a whole line is too short for it.
  function underneath(title) {
    title.removeAttribute("data-under"); title.setAttribute("data-measure", "");
    var word = title.getBoundingClientRect().width;
    title.removeAttribute("data-measure");
    if (word > title.clientWidth - parseFloat(getComputedStyle(title, "::before").inlineSize)) { set(title, "data-under", ""); }
  }
  // How high a sheet may be at each of its two heights, before its content is asked.
  function bound(sheet, tall) {
    var style = getComputedStyle(sheet);
    return tall ? window.innerHeight - (parseFloat(style.getPropertyValue("--strip")) || 56) : parseFloat(style.getPropertyValue("--half")) / 100 * window.innerHeight;
  }
  function draw(sheet) {
    if (!sheet.open) { return; }
    var head = sheet.querySelector(".sheet__head"), rest = sheet.querySelector(".sheet__rest"), button = sheet.querySelector("[data-tall]"), view = sheet.clientHeight;
    var more = [];
    if (sheet.scrollHeight - view - sheet.scrollTop > 2) { more.push("below"); }
    if (sheet.scrollTop > 2) { more.push("above"); }
    set(sheet, "data-more", more.join(" "));
    // A head that would leave too little of the sheet to read does not stick.
    // Its buttons do, on their own, in the same corner (sheets.css). It is measured whole, and only when something that decides about it changed
    // (not when the sheet's own height did: the answer changes that, and it would be asked for ever).
    var now = [sheet.clientWidth, window.innerHeight, sheet.getAttribute("data-size"), root.getAttribute("data-text"), root.hasAttribute("data-spacing"), head.textContent].join("|");
    if (measured.get(sheet) !== now) {
      measured.set(sheet, now); sheet.removeAttribute("data-loose");
      underneath(head.querySelector("h2"));
      if (head.offsetHeight > 0.4 * sheet.clientHeight) { set(sheet, "data-loose", ""); }
    }
    size(sheet, "--sheet-head", (sheet.hasAttribute("data-loose") ? sheet.querySelector(".sheet__buttons") : head).offsetHeight + (sheet.hasAttribute("data-loose") ? 8 : 0)); size(sheet, "--sheet-rest", rest.offsetHeight);
    if (!button || (drag && drag.moves)) { return; }       // (under a finger the height is neither of the two)
    // The button says what it will do. When all of the content fits in the lower height there is nothing for it to do.
    var tall = sheet.getAttribute("data-size") === "tall";
    var half = tall ? bound(sheet, false) : view;
    var fits = sheet.scrollHeight <= half + 2, down = tall && !fits;
    set(button, "aria-disabled", String(fits));
    set(button, "aria-label", button.getAttribute(down ? "data-smaller" : "data-taller"));
    if (button.textContent !== (down ? "↓" : "↑")) { button.textContent = down ? "↓" : "↑"; }
  }
  // Every opening starts at the lower height; with text this large, at the higher one (as in sheets.css, which has it from the first
  // moment). Not the card: it opens low at every size, so that its person stays in sight.
  function opened(sheet) {
    letGo(sheet); if (drag && drag.sheet === sheet) { drag = null; }
    if (!sheet.open) { ["data-size", "data-more", "data-loose", "data-by"].forEach(function (name) { sheet.removeAttribute(name); }); measured.delete(sheet); return; }
    set(sheet, "data-by", byKey ? "key" : "");
    if (sheet.querySelector("[data-tall]")) { set(sheet, "data-size", sheet.id !== "card" && Number(root.getAttribute("data-text")) >= 150 ? "tall" : "half"); }
    draw(sheet);
  }
  // The page says by what it was last used: the focus that comes back from a sheet closed by a finger has no ring (usability, N6).
  document.addEventListener("keydown", function () { byKey = true; root.removeAttribute("data-by"); }, true);
  // A key that is held down repeats about 30 times a second, and each repeat was a step: the view turned 900 degrees and flashed 12 times in a second
  // (WCAG 2.3.1). Whatever changes the picture in steps takes a repeat only 400 ms after the last step; separate presses all count.
  var STEP = 400, stepped = -1e6;
  document.addEventListener("keydown", function (event) {
    var at = event.target, scene = at.id === "scene", arrow = /^Arrow/.test(event.key);
    var step = (event.key === "Enter" && at.closest && at.closest("button, summary, #scene")) || (arrow && (at.type === "radio" || (scene && event.shiftKey))) || (scene && /^(PageUp|PageDown|[ +=\u2212-])$/.test(event.key));
    if (!step) { return; }
    if (event.repeat && performance.now() - stepped < STEP) { event.preventDefault(); event.stopImmediatePropagation(); return; }
    stepped = performance.now();
  }, true);
  document.addEventListener("pointerdown", function () { byKey = false; set(root, "data-by", "finger"); }, true);
  document.addEventListener("click", function (event) {
    var button = event.target.closest ? event.target.closest("[data-tall]") : null;
    if (!button || button.getAttribute("aria-disabled") === "true" || !fromBottom.matches) { return; }
    var sheet = button.closest(".sheet");
    set(sheet, "data-size", sheet.getAttribute("data-size") === "tall" ? "half" : "tall");
    draw(sheet);
  });
  // ---- by finger or mouse on the head (21.5). Only the head moves a sheet; the content only scrolls. One drag moves one step.
  var START = 8, PULL = 24, FLICK = 0.5, SETTLE = 200, drag = null;       // px, px, px per ms, ms (as in sheets.css)
  var asksStill = window.matchMedia("(prefers-reduced-motion: reduce)");
  function letGo(sheet) {
    window.clearTimeout(sheet.settling); sheet.settling = 0; sheet.removeAttribute("data-drag");
    ["max-block-size", "min-block-size", "translate"].forEach(function (name) { sheet.style.removeProperty(name); });
  }
  // `up`: how far the finger is above the place where the drag began. Between the two heights the sheet follows; past them it gives a little, or goes down.
  function follow(up) {
    var style = drag.sheet.style, high = drag.high, lowest = drag.shrinks ? drag.half : high, highest = drag.grows ? drag.tall : high;
    var now = Math.max(lowest, Math.min(highest, high + up)), pulled = drag.grows ? 0 : Math.max(0, Math.min(PULL, up));
    style.setProperty("max-block-size", now + pulled + "px");
    style.setProperty("min-block-size", pulled ? now + pulled + "px" : "0px");
    style.setProperty("translate", "0 " + (drag.shrinks ? 0 : Math.max(0, -up)) + "px");
  }
  function settle(up, speed) {
    var sheet = drag.sheet, high = drag.high, size = sheet.getAttribute("data-size"), closes = false;
    var flick = Math.abs(speed) > FLICK ? (speed > 0 ? 1 : -1) : 0;
    // far enough, or a flick the same way; a flick the other way takes it back
    function passed(way, part) { return way * up > 0 && (flick ? flick === way : way * up > part); }
    if (drag.grows && passed(1, (drag.tall - high) / 3)) { size = "tall"; }
    else if (drag.shrinks && passed(-1, (high - drag.half) / 3)) { size = "half"; }
    else if (!drag.shrinks && passed(-1, 0.3 * high)) { closes = true; }
    drag = null;
    if (root.hasAttribute("data-still") || asksStill.matches) { letGo(sheet); if (closes) { sheet.close(); return; } set(sheet, "data-size", size); draw(sheet); return; }
    sheet.removeAttribute("data-drag"); sheet.style.removeProperty("max-block-size");
    if (sheet.style.getPropertyValue("min-block-size") !== "0px") { sheet.style.setProperty("min-block-size", high + "px"); }
    sheet.style.setProperty("translate", closes ? "0 100%" : "0 0px");
    set(sheet, "data-size", size); draw(sheet);
    sheet.settling = window.setTimeout(function () { letGo(sheet); if (closes) { sheet.close(); } }, SETTLE);
  }
  function giveBack() { if (!drag) { return; } if (drag.moves) { settle(0, 0); } else { drag = null; } }
  document.addEventListener("pointerdown", function (event) {
    if (drag) { giveBack(); return; }       // a second finger: the page may be zoomed with two, and the sheet goes back
    var head = event.target.closest ? event.target.closest(".sheet__head") : null, sheet = head && head.closest(".sheet");
    if (!sheet || !fromBottom.matches || event.button || !event.isPrimary || event.target.closest("button") || !sheet.querySelector("[data-tall]")) { return; }
    // Not in the quiet time after opening, not while it still settles, and not by a title that scrolls with the content.
    if (sheet.classList.contains("sheet--quiet") || sheet.settling || sheet.hasAttribute("data-loose")) { return; }
    drag = { sheet: sheet, head: head, id: event.pointerId, from: event.clientY, moves: false, trail: [] };
  });
  // a mouse that pulls neither selects words nor picks them up (WebKit took the pull for a drag of selected text)
  // A second click in a row is no pull: it selects the word, as everywhere.
  document.addEventListener("mousedown", function (event) { if (!drag) { return; } if (event.detail > 1) { giveBack(); } else { event.preventDefault(); } });
  document.addEventListener("pointermove", function (event) {
    if (!drag || event.pointerId !== drag.id) { return; }
    var up = drag.from - event.clientY, sheet = drag.sheet;
    if (!drag.moves) {
      if (Math.abs(up) < START) { return; }
      drag.moves = true; drag.from -= up > 0 ? START : -START; up = drag.from - event.clientY;
      drag.high = sheet.offsetHeight;
      var whole = sheet.scrollHeight + drag.high - sheet.clientHeight;
      drag.half = Math.min(whole, bound(sheet, false)); drag.tall = Math.min(whole, bound(sheet, true));
      drag.shrinks = sheet.getAttribute("data-size") === "tall" && drag.high - drag.half > 2;
      drag.grows = !drag.shrinks && drag.tall - drag.high > 2;
      set(sheet, "data-drag", "");
      try { drag.head.setPointerCapture(drag.id); } catch (error) { /* the finger is already gone */ }
    }
    drag.trail.push([event.timeStamp, event.clientY]);
    follow(up);
  });
  document.addEventListener("pointerup", function (event) {
    if (!drag || event.pointerId !== drag.id) { return; }
    if (!drag.moves) { drag = null; return; }
    var recent = drag.trail.filter(function (one) { return event.timeStamp - one[0] <= 100; })[0];       // (a finger that rested before it lifted has no speed)
    settle(drag.from - event.clientY, recent ? (recent[1] - event.clientY) / Math.max(1, event.timeStamp - recent[0]) : 0);
  });
  document.addEventListener("pointercancel", function (event) { if (drag && event.pointerId === drag.id) { giveBack(); } });
  window.addEventListener("resize", giveBack);
  Array.prototype.forEach.call(document.querySelectorAll(".sheet"), function (sheet) {
    var sizes = new ResizeObserver(function () { draw(sheet); });       // the sheet itself, and each part of it: new data makes a part longer
    sizes.observe(sheet); Array.prototype.forEach.call(sheet.children, function (part) { sizes.observe(part); });
    sheet.addEventListener("scroll", function () { draw(sheet); }, { passive: true });
    new MutationObserver(function () { opened(sheet); }).observe(sheet, { attributes: true, attributeFilter: ["open"] });
    if (sheet.open) { opened(sheet); }
  });
}());
