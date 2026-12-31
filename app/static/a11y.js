// The accessibility menu (docs/office-spec.md, section 20): its button and its sheet, on every page. What the choices
// do is in the styles and in office.js; what holds now is worked out in a11y-first.js. Its texts are in the page.
(function () {
  "use strict";
  // What the visitor chose is shown by two files. Where one of them did not load, whoever has chosen something is told, on the page and aloud;
  // whoever has not misses nothing. (The office and the list put it among their notices: they answer the event. It goes when the file comes after all.)
  var note = document.querySelector('[data-banner="a11y"]');
  function chosenBefore() {
    try {
      var kept = JSON.parse(window.localStorage.getItem("office-a11y") || "{}") || {};
      return kept.text > 100 || Boolean(kept.contrast) || Object.keys(kept).some(function (name) { return kept[name] === true; });
    } catch (error) { return false; }
  }
  function works() {
    return Boolean(window.officeA11y) && Array.prototype.some.call(document.querySelectorAll('link[rel="stylesheet"][href$="/a11y.css"]'), function (link) {
      try { return Boolean(link.sheet && link.sheet.cssRules.length); } catch (error) { return false; }
    });
  }
  function check() {
    var failed = chosenBefore() && !works();
    if (!note || note.hidden === !failed) { return; }
    if (document.dispatchEvent(new CustomEvent("a11y:failed", { cancelable: true, detail: failed }))) { note.hidden = !failed; }
  }
  function begin() { check(); document.addEventListener("load", function () { window.setTimeout(check, 0); }, true); }       // (a file that the office asks for once more)
  if (document.readyState === "complete") { begin(); } else { window.addEventListener("load", begin); }
  var ways = window.officeA11y, button = document.getElementById("a11y-open"), sheet = document.getElementById("a11y");
  if (!ways || !button || !sheet || !sheet.showModal) { return; }
  var said = document.getElementById("a11y-said"), number = document.getElementById("a11y-size-now"), from = null, pressedOutside = false;
  function all(selector) { return Array.prototype.slice.call(sheet.querySelectorAll(selector)); }
  function size(step) { return ways.sizes[ways.sizes.indexOf(ways.holds().text) + step]; }
  function draw() {
    var now = ways.holds();
    number.textContent = now.text + "%";
    all("[data-step]").forEach(function (one) { one.setAttribute("aria-disabled", String(!size(Number(one.getAttribute("data-step"))))); });
    all("[data-option]").forEach(function (one) {
      var name = one.getAttribute("data-option"), value = one.getAttribute("data-value"), device = Boolean(now.device[name]);
      var on = value === null ? now[name] : (device ? now.contrast === value : (ways.choice(name) || "") === value);
      one.setAttribute("aria-pressed", String(on)); one.setAttribute("aria-disabled", String(device));
      if (device) { one.setAttribute("aria-describedby", "a11y-why-" + name); } else { one.removeAttribute("aria-describedby"); }
    });
    all("[data-device]").forEach(function (one) { one.hidden = !now.device[one.getAttribute("data-device")]; });
  }
  // What was pressed stays where it was on the screen, although everything above it may have grown.
  function change(pressed, act, words) {
    var before = pressed.getBoundingClientRect().top;
    act(); draw();
    sheet.scrollTop += pressed.getBoundingClientRect().top - before;
    said.textContent = ""; said.textContent = words;
  }
  sheet.addEventListener("click", function (event) {
    var pressed = event.target.closest("button");
    if (!pressed) { return; }
    if (pressed.hasAttribute("data-close")) { if (!ways.open) { sheet.close(); } return; }       // (in the office its own sheets' rule closes it)
    if (pressed.getAttribute("aria-disabled") === "true") { return; }
    var name = pressed.getAttribute("data-option"), value = pressed.getAttribute("data-value"), step = pressed.getAttribute("data-step");
    if (step) {
      var next = size(Number(step));
      change(pressed, function () { ways.choose("text", next); }, sheet.getAttribute("data-size-now").replace("{n}", String(next)));
    } else if (name && value !== null) {
      change(pressed, function () { ways.choose(name, value); }, pressed.getAttribute("data-says"));
    } else if (name) {
      var on = !ways.choice(name);
      change(pressed, function () { ways.choose(name, on); }, sheet.getAttribute(on ? "data-on" : "data-off").replace("{name}", pressed.textContent.trim()));
    } else if (pressed.hasAttribute("data-reset")) {
      change(pressed, function () { ways.reset(); }, sheet.getAttribute("data-reset"));
    }
  });
  function open(by) {
    from = by; said.textContent = ""; draw();
    if (ways.open) { ways.open(by); return; }
    if (!sheet.open) { sheet.showModal(); }
    sheet.querySelector("h2").focus();
  }
  function outside(event) {
    var box = sheet.getBoundingClientRect();
    return event.target === sheet && (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom);
  }
  sheet.addEventListener("pointerdown", function (event) { pressedOutside = outside(event); });
  sheet.addEventListener("click", function (event) { if (!ways.open && pressedOutside && outside(event)) { sheet.close(); } pressedOutside = false; });
  sheet.addEventListener("close", function () { if (!ways.open && from) { from.focus({ preventScroll: true }); from = null; } });
  button.addEventListener("click", function () { open(button); });
  document.addEventListener("keydown", function (event) {
    if (!event.altKey || event.ctrlKey || event.metaKey || event.code !== "KeyA" || sheet.open) { return; }
    var at = document.activeElement;
    if (at && (at.isContentEditable || /^(TEXTAREA|SELECT)$/.test(at.tagName) || (at.tagName === "INPUT" && !/^(checkbox|radio)$/.test(at.type)))) { return; }
    event.preventDefault();
    open(at && at !== document.body && !at.closest("dialog") ? at : button);
  });
  document.addEventListener("a11y:change", draw);
  draw(); button.hidden = false;
}());
