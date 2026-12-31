// Who on the team does a word lead to? The rule of the search for people, for the list page and for the office
// (docs/search.md). app/search.py is the same rule for the page without script; tests/search_cases.json is the one
// table that tests both. A change here is a change there. Nothing here is sent or kept anywhere.
//   peopleSearch.find(text, agents, tasks, known) -> null when there is no word to search for, else the people found,
//   the best first: [{ at: the place in `agents`, by: [{ kind, text }] }]. `known` is the page's data-search.
(function () {
  "use strict";
  var MAX_LENGTH = 50, MAX_WORDS = 8, FORGIVEN_FROM = 5, SHORT = 3, STEM = 3;       // (letters; why, is in search.py)
  var ENDINGS = [["ies", "y"], ["es", ""], ["s", ""], ["ing", ""], ["\u05d9\u05de", ""], ["\u05d5\u05ea", ""], ["\u05d5\u05ea", "\u05d4"]];       // the simple forms of a word, and what is left without them
  var ROUNDS = ["as it is", "its forms", "forgiving"];       // the next one only when nobody at all is found in the one before
  var KINDS = ["name", "word", "dept", "state", "doing", "task"];       // where a word is looked for, the best place first
  var QUOTES = /["'`\u00b4\u2018-\u201f\u2032\u2033\u05f3\u05f4]/g;       // quotation marks, geresh and gershayim: left out, not a border
  var FINALS = { "\u05da": "\u05db", "\u05dd": "\u05de", "\u05df": "\u05e0", "\u05e3": "\u05e4", "\u05e5": "\u05e6" };       // a final letter is the same letter
  var kept = new Map();       // the words of the texts seen so far: the same ones come back with every key

  // The words of a text without case, vowel points, accents and quotation marks.
  function words(text) {
    var found = kept.get(text);
    if (!found) {
      found = text.replace(QUOTES, "").normalize("NFKD").toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "")
        .replace(/[\u05da\u05dd\u05df\u05e3\u05e5]/g, function (letter) { return FINALS[letter]; }).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
      if (kept.size > 4000) { kept.clear(); }
      kept.set(text, found);
    }
    return found;
  }
  function own(table, key) { return Object.prototype.hasOwnProperty.call(table, key) ? table[key] : null; }

  // [kind, text] of everything that somebody can be found by, the best kind first.
  function texts(agent, titles, known) {
    var role = own(known.roles, agent.id) || { names: [], words: [] }, also = agent.also || {}, out = [];
    function add(kind, list) { list.forEach(function (text) { if (text) { out.push([kind, text]); } }); }
    add("name", [agent.role, agent.id].concat(role.names, also.role || []));
    if (agent.invalid) { return out; }       // nothing of the file is shown, so nothing of it is searched
    var key = agent.dept_key || "", space = key.indexOf(" ");
    add("word", role.words);
    add("dept", [agent.dept].concat(space < 0 ? [] : own(known.depts, key.slice(space + 1)) || [], also.dept || []));
    add("state", own(known.states, agent.state) || []);
    add("doing", [agent.state === "off" ? "" : agent.doing]);
    add("task", [titles.get(agent.task)]);
    return out;
  }
  // One letter wrong, missing or too many, or two neighbours that changed places.
  function oneOff(a, b) {
    var from = 0, endA = a.length, endB = b.length;
    while (from < endA && from < endB && a[from] === b[from]) { from += 1; }
    while (endA > from && endB > from && a[endA - 1] === b[endB - 1]) { endA -= 1; endB -= 1; }
    var restA = endA - from, restB = endB - from;
    return (restA <= 1 && restB <= 1) || (restA === 2 && restB === 2 && a[from] === b[from + 1] && a[from + 1] === b[from]);
  }
  // `whole`, or its beginning, is the word with one letter wrong. A number is right or it is another number.
  function nearly(word, whole) {
    var a = Array.from(word), b = Array.from(whole);
    if (a.length < FORGIVEN_FROM || /\p{N}/u.test(word)) { return false; }
    return [a.length - 1, a.length, a.length + 1].some(function (size) { return size <= b.length && oneOff(a, b.slice(0, size)); });
  }
  // The word without a plural or an "ing": "backups" is also "backup".
  function forms(word) {
    var size = Array.from(word).length;
    return ENDINGS.filter(function (one) { return word.endsWith(one[0]) && size - one[0].length >= STEM; }).map(function (one) { return word.slice(0, -one[0].length) + one[1]; });
  }
  function before(a, b) { return a[0] - b[0] || a[1] - b[1] || a[2] - b[2]; }
  // The best place of one word: [for a short word 1 inside another one and else 0, its kind, 0 at the beginning of a word and 1 in one, the text], or null.
  function place(word, all, how) {
    var best = null, short = Array.from(word).length <= SHORT;
    all.forEach(function (one) {
      var kind = KINDS.indexOf(one[0]), at = one[2].map(function (part) { return part.indexOf(word); });
      var inside = at.indexOf(0) >= 0 ? 0 : 1, here = [short ? inside : 0, kind, inside, one[1]];
      if (at.some(function (n) { return n >= 0; }) && (!best || before(here, best) < 0)) { best = here; }
    });
    function first(fits) {
      var one = all.filter(function (other) { return other[2].some(fits); })[0];
      return one ? [0, KINDS.indexOf(one[0]), 1, one[1]] : null;
    }
    if (!best && how !== ROUNDS[0]) { var others = forms(word); best = first(function (part) { return others.some(function (form) { return part.startsWith(form); }); }); }
    if (!best && how === "forgiving") { best = first(function (part) { return nearly(word, part); }); }
    return best;
  }

  function find(text, agents, tasks, known) {
    function short(one) { return Array.from(one).slice(0, MAX_LENGTH).join(""); }
    var wanted = Array.from(new Set(words(short(text)))).slice(0, MAX_WORDS).map(short), titles = new Map();
    if (!wanted.length) { return null; }
    if (wanted.some(function (word) { return Array.from(word).length > 1; })) { wanted = wanted.filter(function (word) { return Array.from(word).length > 1; }); }       // the "T" of "T-002" says nothing: it stands in nearly every word
    tasks.forEach(function (task) { if (!task.invalid && !titles.has(task.id)) { titles.set(task.id, (task.id + " " + (task.title || "")).trim()); } });
    var people = agents.map(function (agent) { return texts(agent, titles, known).map(function (one) { return [one[0], one[1], words(one[1])]; }); });
    function round(how) {
      var found = [];
      people.forEach(function (all, at) {
        var places = wanted.map(function (word) { return place(word, all, how); }), by = [];
        if (places.indexOf(null) >= 0) { return; }
        places.forEach(function (one) {
          var kind = KINDS[one[1]];
          if (one[1] && !by.some(function (other) { return other.kind === kind && other.text === one[3]; })) { by.push({ kind: kind, text: one[3] }); }
        });
        found.push({ order: [0, 1, 2].map(function (part) { return Math.max.apply(null, places.map(function (one) { return one[part]; })); }), at: at, by: by });
      });
      return found.sort(function (a, b) { return before(a.order, b.order) || a.at - b.at; }).map(function (one) { return { at: one.at, by: one.by }; });
    }
    // A form of the word, and then a wrong letter, count only when nobody at all is found without: otherwise "store" would also bring the storage.
    return ROUNDS.reduce(function (found, how) { return found.length ? found : round(how); }, []);
  }

  window.peopleSearch = { find: find, words: words, MAX_LENGTH: MAX_LENGTH, MAX_WORDS: MAX_WORDS };
})();
