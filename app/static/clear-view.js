// What may lie on the picture of the office, and how much of it (docs/office-spec.md, section 22). Every number of the rule
// is here and nowhere else. It knows nothing of the page: office.js tells it where the controls are at each step, and puts
// the answer into effect. No screen is a special case; the rule goes down the steps and stops at the first that fits.
(function (root) {
  "use strict";
  var LOW = 460, WIDE = 900;                                       // px: lower is "low"; otherwise narrower than this is "narrow"
  var BUDGET = { low: 0.12, narrow: 0.16, wide: 0.10 };            // the share of the picture that controls may cover
  var WORDS = { width: 600, height: LOW };                         // from this size the buttons have their words
  var MIDDLE = { low: { left: 0.2, right: 0.8, top: 0.22, bottom: 1 }, other: { left: 0, right: 1, top: 0.12, bottom: 0.75 } };      // no control here
  var STICK = [124, 104, 96, 88];                                  // px, from the wish down
  var NAMES = { low: 4, narrow: 6, wide: 12 }, NAMES_ABOVE = { low: 8, narrow: 12, wide: Infinity };
  var SIGNS = { low: 2, narrow: 4, wide: Infinity };               // at eye level
  var NAME_SHARE = 0.10;                                           // names and signs together, at eye level
  var MOVE = { name: 24, must: 96, sign: 32 };                     // px a name or a sign may move to find a free place; `must`: the person ahead, late and stuck people
  var STEP_BACK = { after: 0.4, joystick: 0.3 };                    // s: of walking until the quick button goes; until a joystick that was let go is see-through again
  var BESIDE = { width: 1200, height: 600 };                       // px: from this size the menu may stand open beside the picture
  // What a visitor may set, the first value of each being the one to start with.
  var SETS = { hand: ["right", "left"], size: ["medium", "small", "large"], strength: ["outline", "half", "full"], names: ["auto", "all", "few", "trouble"] };
  var SIZES = { small: 96, medium: 124, large: 144 }, FILL = { outline: 0, half: 0.5, full: 1 };       // px; how much of the ground is seen behind a joystick at rest
  var LAST = 6, NEVER_GO = ["a11y", "menu"];

  function kind(width, height) { return height < LOW ? "low" : (width < WIDE ? "narrow" : "wide"); }
  // The part of the picture under these boxes. What lies under two of them counts once; what is outside the window does not count.
  function share(boxes, width, height) {
    var inside = boxes.map(function (box) { return { left: Math.max(0, box.left), right: Math.min(width, box.right), top: Math.max(0, box.top), bottom: Math.min(height, box.bottom) }; })
      .filter(function (box) { return box.right > box.left && box.bottom > box.top; });
    var edges = inside.reduce(function (all, box) { return all.concat(box.left, box.right); }, []).sort(function (a, b) { return a - b; }), area = 0;
    for (var i = 1; i < edges.length; i++) {
      var from = edges[i - 1], to = edges[i], reached = -Infinity;
      if (to === from) { continue; }
      inside.filter(function (box) { return box.left <= from && box.right >= to; }).sort(function (a, b) { return a.top - b.top; }).forEach(function (box) {
        area += (to - from) * Math.max(0, box.bottom - Math.max(box.top, reached)); reached = Math.max(reached, box.bottom);
      });
    }
    return area / (width * height);
  }
  function inMiddle(box, width, height) {
    var middle = height < LOW ? MIDDLE.low : MIDDLE.other;
    return box.left < middle.right * width - 0.5 && box.right > middle.left * width + 0.5 && box.top < middle.bottom * height - 0.5 && box.bottom > middle.top * height + 0.5;
  }
  // The accessibility button and the menu's never go, so they are not asked where they lie: in a very low window they reach into the middle.
  function holds(boxes, width, height) {
    return share(boxes, width, height) <= BUDGET[kind(width, height)] && !boxes.some(function (box) { return NEVER_GO.indexOf(box.name) < 0 && inMiddle(box, width, height); });
  }
  // What was kept, whatever it is: only a known name with a known value counts.
  function clean(kept) {
    var out = {}, from = kept && typeof kept === "object" ? kept : {};
    Object.keys(SETS).forEach(function (name) { out[name] = SETS[name].indexOf(from[name]) >= 0 ? from[name] : SETS[name][0]; });
    out.beside = from.beside !== false; out.walked = from.walked === true; out.quick = from.quick === true;       // whether the quick button was pressed once in a low window
    return out;
  }
  // How many names and signs, and how much of the picture for both together, for the setting "Names". `people`: how many there are.
  function room(where, above, names, people) {
    var most = { kind: where, names: (above ? NAMES_ABOVE : NAMES)[where], signs: above ? Infinity : SIGNS[where], space: above ? Infinity : NAME_SHARE, others: names !== "trouble" };
    if (names === "all") { most.names = most.signs = most.space = Infinity; }
    if (names === "few") { most.names = Math.ceil(Math.min(most.names, people) / 2); most.signs = most.signs === Infinity ? most.signs : Math.ceil(most.signs / 2); }
    return most;
  }
  function stickAt(step, wish) { return step < 2 ? wish : Math.min(wish, STICK[Math.min(step, STICK.length) - 1]); }
  // `at(step)`: the boxes of the controls at that step, without the alert. `alert(step)`: the alert's own box there, or null.
  function choose(width, height, at, alert) {
    var step = width >= WORDS.width && height >= WORDS.height ? 0 : 1, boxes = at(step);
    while (step < LAST && !holds(boxes, width, height)) { step += 1; boxes = at(step); }
    // An alert makes nothing smaller: it has a box of its own where there is room, and otherwise the menu's button carries it.
    var box = alert(step), fits = Boolean(box) && holds(boxes.concat(box), width, height);
    return { step: step, budget: BUDGET[kind(width, height)], share: share(fits ? boxes.concat(box) : boxes, width, height), alert: box ? (fits ? "box" : "menu") : "" };
  }
  root.officeClear = { LOW: LOW, WIDE: WIDE, BUDGET: BUDGET, MOVE: MOVE, LAST: LAST, STEP_BACK: STEP_BACK, BESIDE: BESIDE, SIZES: SIZES, FILL: FILL,
    kind: kind, share: share, inMiddle: inMiddle, clean: clean, room: room, stickAt: stickAt, choose: choose };
}(typeof window === "undefined" ? globalThis : window));
