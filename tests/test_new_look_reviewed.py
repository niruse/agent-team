"""What the code review of the new look found (2026-12-30): who starts to work builds no furniture again, and the CEO's screen
cuts one long word, counts people and not departments, and says that nobody is at work in large text too. Node only, no browser."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs node")


def node(code: str, *files: str):
    ran = subprocess.run(["node", "--input-type=module", "-e", code, *((STATIC / name).as_uri() for name in files)], capture_output=True, text=True, timeout=120)
    assert ran.returncode == 0, ran.stderr[-1500:]
    return json.loads(ran.stdout)


FURNITURE = """
const THREE = await import(process.argv[1]), { makeLook } = await import(process.argv[2]);
const names = [], number = (name) => { if (!names.includes(name)) { names.push(name); } return names.indexOf(name) + 1; };
const colors = new Proxy({}, { get: (_, name) => ({ three: new THREE.Color(number(name), 0, 0), css: "#FFFFFF22" }) });
const ctx = new Proxy({}, { get: (_, key) => (/^create/.test(String(key)) ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
const box = (x0, x1, y0, y1, z0, z1) => new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
const plan = (work, vp) => ({ vp: { dept: 0, lit: vp }, zones: [{ cell: [0, 0] }], desks: [...Array(8).keys()].map((k) => ({ x: 2 + 2 * (k % 4), desk: k < 4 ? 10.15 : 10.85, seat: k < 4 ? 9.45 : 11.55, row: k < 4 ? 0 : 1, dept: 0, lit: work(k) })) });
const plans = [plan(() => false, false), plan((k) => k % 3 === 0, true), plan(() => true, false)];
const out = {};
for (const dark of [true, false]) {
  const make = () => makeLook(THREE, colors, { box, dark: () => dark, width: 36, depth: 24, canvasTexture: () => ({ texture: new THREE.Texture(), ctx }) });
  const read = (meshes) => { const bright = meshes[1].geometry.attributes.color.array, light = dark ? meshes[4].geometry.attributes.position.array : [], on = number("o-screen");
    let screens = 0, pools = 0;
    for (let i = 0; i < bright.length; i += 18) { screens += bright[i] === on ? 1 : 0; }
    for (let i = 0; i < light.length; i += 18) { const xs = [...light.slice(i, i + 18)].filter((_, n) => n % 3 === 0); pools += Math.max(...xs) > Math.min(...xs) ? 1 : 0; }
    return { screens, pools, all: [...bright, ...light].join() }; };
  const look = make(), meshes = look.furniture(plans[0]), shapes = meshes.map((mesh) => mesh.geometry.uuid).join();
  out[dark] = [...plans, plans[0]].map((one) => {
    look.relight(one); const now = read(meshes), fresh = read(make().furniture(one));
    return { screens: now.screens, pools: now.pools, same: now.all === fresh.all, kept: meshes.map((mesh) => mesh.geometry.uuid).join() === shapes };
  });
}
console.log(JSON.stringify(out));
"""


def test_who_starts_to_work_lights_a_screen_and_builds_nothing():
    seen = node(FURNITURE, "vendor/three.module.min.js", "office-look.js")
    lamps = 11                                      # ten lamps and the light behind the CEO's screen
    for dark in ("true", "false"):
        assert [one["screens"] for one in seen[dark]] == [0, 4, 8, 0]
        assert [one["pools"] for one in seen[dark]] == ([lamps, lamps + 4, lamps + 8, lamps] if dark == "true" else [0] * 4)
        assert all(one["same"] and one["kept"] for one in seen[dark])


WALL = """
import fs from "node:fs";
const { drawWall } = await import(process.argv[1]), source = fs.readFileSync(new URL(process.argv[2]), "utf8");
const from = source.indexOf("  function wrap(ctx, text, width, most = 2) {"), to = source.indexOf("\\n  }\\n", from) + 5;
let px = 10;
const measure = (_, text) => [...text].length * px * 0.52, wrap = new Function("measure", source.slice(from, to) + "; return wrap;")(measure);
const words = { office_wall_more: "and {n} more", wall_free: "Free {n}", wall_nobody: "Nobody is working" }, t = (id) => words[id] || id, fill = (text, key, value) => text.replace("{" + key + "}", value);
const draw = (people, filter, scale, rtl) => {
  const texts = [], ctx = new Proxy({ canvas: { width: 2048, height: 683 } }, { get: (at, key) => (key in at ? at[key] : () => {}), set: () => true });
  drawWall(ctx, { people, tasks: [], filter, now: 0, rtl, colors: new Proxy({}, { get: () => ({ css: "#000" }) }), look: {}, looksOf: () => ({ skin: "a", hair: "b", head: "short" }), moodOf: () => "calm", scale, highlight: "",
    say: { t, fill, countText: (id, n) => fill(t(id), "n", n), count: (id, n) => n + " " + id, lateText: () => "late", stateWord: (p) => p.state, clock: () => "14:20", number: String, time: Date.parse, finish: () => "" },
    pen: { setFont: (_, weight, size) => { px = size; }, measure, wrap, drawLine: (_, text, x, y) => texts.push([text, x / 341.33, y / 341.33, measure(null, text) / 341.33]) } });
  return texts; };
const some = (n, state, more) => [...Array(n).keys()].map((i) => ({ id: state + i, name: "Role " + i, state, late: -1, lateTasks: [], dept: "D", doing: "x", task: null, spot: i, ...more(i) }));
const both = (people, filter, scale = 1) => [false, true].map((rtl) => draw(people, filter, scale, rtl));
console.log(JSON.stringify({
  long: both(some(8, "working", () => ({ name: "Accessibilityandcompatibilityspecialistofeverything", doing: "Donaudampfschifffahrtsgesellschaftskapitaensmuetzenabzeichenverleihung" })), "all"),
  free: both(some(60, "idle", (i) => ({ dept: "Department number " + i % 12 })), "all"),
  short: [2, 3, 5].map((each) => both(some(13 * each, "idle", (i) => ({ dept: "Division " + "ABCDEFGHIJKLM"[i % 13] })), "all")),
  resting: both(some(90, "idle", (i) => ({ dept: "D" + i % 3, name: i % 2 ? "Tester" : "Mobile tester" })), "resting"),
  nobody: [1, 1.3, 1.5, 2].map((scale) => both(some(8, "idle", () => ({})), "all", scale)),
}));
"""


@pytest.fixture(scope="module")
def wall():
    return node(WALL, "office-wall.js", "office.js")


def test_one_very_long_word_is_cut_inside_its_card(wall):
    for rtl, texts in enumerate(wall["long"]):
        cut = [one for one in texts if one[0].endswith("…") and one[0][:4] in ("Acce", "Dona")]
        assert len(cut) >= 8
        for text, x, _, wide in cut:
            assert len(text) > 3 and wide <= 2.75 and (x - wide >= 0 if rtl else x + wide <= 6), text


def test_and_more_under_free_counts_people(wall):
    for texts in wall["free"]:
        written = sum(int(one[0].split()[-1]) for one in texts if one[0].startswith("Department number"))
        left = [int(one[0].split()[1]) for one in texts if re.fullmatch(r"and \d+ more", one[0])]
        assert len(left) == 1 and written > 0 and written + left[0] == 60


def test_the_last_line_of_the_free_departments_is_filled_as_far_as_it_goes(wall):
    """It held only "and 8 more", with room for three departments (the pictures of 2026-12-31). One department more would not have fitted."""
    end, between = 5.94, 0.2                       # where the second part ends, and what a department takes beside its words
    for sizes in wall["short"]:
        for rtl, texts in enumerate(sizes):
            _, x, y, wide = next(one for one in texts if re.fullmatch(r"and \d+ more", one[0]))
            groups = [one for one in texts if one[0].startswith("Division")]
            assert len({round(one[2], 3) for one in groups}) >= 2 and any(abs(one[2] - y) < 0.01 for one in groups), groups
            start = 6 - x if rtl else x
            assert start + wide <= end + 0.01 and start + groups[0][3] + between + wide > end - 0.03, (start, wide, groups[0][3])


def test_two_roles_with_one_name_are_both_counted(wall):
    for texts in wall["resting"]:
        said = " ".join(one[0] for one in texts)
        assert int(re.search(r"and (\d+) more", said)[1]) + len(re.findall("[Tt]ester", said)) == 90


def test_that_nobody_is_at_work_is_said_in_large_text_too_and_lies_on_nothing(wall):
    for sizes in wall["nobody"]:
        for texts in sizes:
            said = [one for one in texts if one[0] == "Nobody is working"]
            assert len(said) == 1
            under = [one for one in texts if one[0].startswith("Free ")]
            assert under and all(abs(one[2] - said[0][2]) > 0.15 or abs(one[1] - said[0][1]) > 0.5 for one in under)
