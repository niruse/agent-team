// What every sheet shows about itself, on every page (docs/office-spec.md, section 21): whether there is more below or
// above, and which of its two heights it has. It watches the sheets and is called by nobody: whoever opens or fills one
// needs to know nothing of this. How it looks is in sheets.css; its texts are in the page.
(function () {
  "use strict";
  var root = document.documentElement, byKey = false, measured = new WeakMap();
  var fromBottom = window.matchMedia("(max-width: 899px) and (min-height: 460px)");
  function set(node, name, value) { if (node.getAttribute(name) !== value) { node.setAttribute(name, value); } }
  function size(sheet, name, pixels) { var value = Math.ceil(pixels) + "px"; if (sheet.style.getPropertyValue(name) !== value) { sheet.style.setProperty(name, value); } }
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
      if (head.offsetHeight > 0.4 * sheet.clientHeight) { set(sheet, "data-loose", ""); }
    }
    size(sheet, "--sheet-head", (sheet.hasAttribute("data-loose") ? sheet.querySelector(".sheet__buttons") : head).offsetHeight + (sheet.hasAttribute("data-loose") ? 8 : 0)); size(sheet, "--sheet-rest", rest.offsetHeight);
    if (!button) { return; }
    // The button says what it will do. When all of the content fits in the lower height there is nothing for it to do.
    var tall = sheet.getAttribute("data-size") === "tall";
    var half = tall ? parseFloat(getComputedStyle(sheet).getPropertyValue("--half")) / 100 * window.innerHeight : view;
    var fits = sheet.scrollHeight <= half + 2, down = tall && !fits;
    set(button, "aria-disabled", String(fits));
    set(button, "aria-label", button.getAttribute(down ? "data-smaller" : "data-taller"));
    if (button.textContent !== (down ? "↓" : "↑")) { button.textContent = down ? "↓" : "↑"; }
  }
  // Every opening starts at the lower height; with text this large, at the higher one (as in sheets.css, which has it from the first
  // moment). Not the card: it opens low at every size, so that its person stays in sight.
  function opened(sheet) {
    if (!sheet.open) { ["data-size", "data-more", "data-loose", "data-by"].forEach(function (name) { sheet.removeAttribute(name); }); measured.delete(sheet); return; }
    set(sheet, "data-by", byKey ? "key" : "");
    if (sheet.querySelector("[data-tall]")) { set(sheet, "data-size", sheet.id !== "card" && Number(root.getAttribute("data-text")) >= 150 ? "tall" : "half"); }
    draw(sheet);
  }
  document.addEventListener("keydown", function () { byKey = true; }, true);
  document.addEventListener("pointerdown", function () { byKey = false; }, true);
  document.addEventListener("click", function (event) {
    var button = event.target.closest ? event.target.closest("[data-tall]") : null;
    if (!button || button.getAttribute("aria-disabled") === "true" || !fromBottom.matches) { return; }
    var sheet = button.closest(".sheet");
    set(sheet, "data-size", sheet.getAttribute("data-size") === "tall" ? "half" : "tall");
    draw(sheet);
  });
  Array.prototype.forEach.call(document.querySelectorAll(".sheet"), function (sheet) {
    var sizes = new ResizeObserver(function () { draw(sheet); });       // the sheet itself, and each part of it: new data makes a part longer
    sizes.observe(sheet); Array.prototype.forEach.call(sheet.children, function (part) { sizes.observe(part); });
    sheet.addEventListener("scroll", function () { draw(sheet); }, { passive: true });
    new MutationObserver(function () { opened(sheet); }).observe(sheet, { attributes: true, attributeFilter: ["open"] });
    if (sheet.open) { opened(sheet); }
  });
}());
