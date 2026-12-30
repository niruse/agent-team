// What the accessibility menu's choices and this device's own settings come to together (docs/office-spec.md, section
// 20.6). The one place that reads the choices or asks the system: everything else reads the attributes on <html>, or
// window.officeA11y. In the head, before the styles, so that nothing is drawn first in another size or colour.
(function () {
  "use strict";
  var KEY = "office-a11y", SIZES = [100, 115, 130, 150, 175, 200], ON = ["spacing", "font", "still", "links", "cursor"];
  var root = document.documentElement, offered = root.getAttribute("data-a11y") === "on";
  var asks = { still: "(prefers-reduced-motion: reduce)", dark: "(prefers-color-scheme: dark)", more: "(prefers-contrast: more)", forced: "(forced-colors: active)" };
  Object.keys(asks).forEach(function (name) { asks[name] = window.matchMedia(asks[name]); });
  // Only what is on the lists counts, whatever is in the storage.
  function clean(kept) {
    var out = {};
    if (!kept || typeof kept !== "object") { return out; }
    if (SIZES.indexOf(kept.text) > 0) { out.text = kept.text; }
    if (kept.contrast === "light" || kept.contrast === "dark") { out.contrast = kept.contrast; }
    ON.forEach(function (name) { if (kept[name] === true) { out[name] = true; } });
    return out;
  }
  function read() { try { return clean(JSON.parse(window.localStorage.getItem(KEY) || "{}")); } catch (error) { return {}; } }
  var chosen = offered ? read() : {}, now = null;
  function workOut() {
    var forced = asks.forced.matches, system = asks.dark.matches ? "dark" : "light";
    var contrast = forced ? system : (chosen.contrast || (asks.more.matches ? system : ""));
    return {
      text: chosen.text || 100, contrast: contrast, dark: (contrast || system) === "dark", still: Boolean(chosen.still) || asks.still.matches,
      spacing: Boolean(chosen.spacing), font: Boolean(chosen.font), links: Boolean(chosen.links), cursor: Boolean(chosen.cursor),
      device: { still: asks.still.matches, contrast: forced }
    };
  }
  function apply() {
    var next = workOut(), before = JSON.stringify(now);
    if (JSON.stringify(next) === before) { return; }
    now = next;
    var attributes = { text: next.text === 100 ? null : String(next.text), contrast: next.contrast || null };
    ON.forEach(function (name) { attributes[name] = next[name] ? "" : null; });
    Object.keys(attributes).forEach(function (name) {
      if (attributes[name] === null) { root.removeAttribute("data-" + name); } else { root.setAttribute("data-" + name, attributes[name]); }
    });
    if (before !== "null") { document.dispatchEvent(new Event("a11y:change")); }
  }
  function keep() {
    try { if (Object.keys(chosen).length) { window.localStorage.setItem(KEY, JSON.stringify(chosen)); } else { window.localStorage.removeItem(KEY); } } catch (error) { /* it holds for this page */ }
  }
  apply();
  Object.keys(asks).forEach(function (name) { asks[name].addEventListener("change", apply); });
  if (offered) { window.addEventListener("storage", function (event) { if (event.key === KEY || event.key === null) { chosen = read(); apply(); } }); }
  // A page that the browser kept and shows again as it was (the Back button) may be older than the last choice.
  window.addEventListener("pageshow", function (event) { if (event.persisted) { chosen = offered ? read() : {}; apply(); } });
  window.officeA11y = {
    sizes: SIZES,
    holds: function () { return now; },
    choice: function (name) { return chosen[name]; },
    choose: function (name, value) { var next = Object.assign({}, chosen); next[name] = value; chosen = clean(next); keep(); apply(); },
    reset: function () { chosen = {}; keep(); apply(); },
    open: null       // the office opens the menu as one of its own sheets
  };
}());
