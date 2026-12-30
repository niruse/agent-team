"""How the people of the new look look (docs/office-spec.md, section 16.5): node only, no browser."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs node")

SETUP = """
const THREE = await import(process.argv[1]), { makeLook, looksOf, moodOf } = await import(process.argv[2]), { drawWall } = await import(process.argv[3]);
// every colour is another one, so that what is drawn says which name it was asked by
const names = [], number = (name) => { if (!names.includes(name)) { names.push(name); } return names.indexOf(name) + 1; };
const colors = new Proxy({}, { get: (_, name) => ({ three: new THREE.Color(number(name), 0, 0), css: "css:" + name }) });
const nothing = () => new Proxy({}, { get: (_, key) => (/^create/.test(String(key)) ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
"""
ROOM = SETUP + """
const people = makeLook(THREE, colors, { EMBLEMS: [() => [new THREE.PlaneGeometry(1, 1)]], dark: () => false, canvasTexture: () => ({ texture: new THREE.Texture(), ctx: nothing() }) }).people(4, 4);
const part = () => new THREE.Object3D(), out = [];
for (let spot = 0; spot < 80; spot++) {
  for (const whole3d of [true, false]) {
    const group = part(), upper = part(), head = part(), sitting = part(); sitting.visible = false; upper.add(head); group.add(upper);
    people.write([{ spot, look: JSON.stringify([0, { dept: 0, manager: false }]), group, upper, head, armL: part(), armR: part(), legL: part(), legR: part(), sitting, whole3d, mood: "calm", x: 0, z: 0 }]);
    const drawn = people.meshes.filter((mesh) => mesh.count && mesh.name && /head|bald|hair/i.test(mesh.name));
    out.push({ spot, whole3d, parts: Object.fromEntries(drawn.map((mesh) => [mesh.name, names[mesh.instanceColor.array[0] - 1]])) });
  }
}
// the same people on the CEO's screen, one at a time
const wall = (p) => { const used = new Set(), ctx = new Proxy({ canvas: { width: 1200, height: 400 } }, { get: (at, key) => (key in at ? at[key] : () => {}), set: (_, key, value) => { if (/Style$/.test(key)) { used.add(value); } return true; } });
  drawWall(ctx, { people: [p], tasks: [], filter: "all", now: 0, rtl: false, colors, look: {}, looksOf, moodOf, scale: 1, highlight: "", say: { t: (id) => id, fill: (text) => text, countText: (id) => id, count: (id, n) => id + n, lateText: () => "late", stateWord: () => "word", clock: () => "clock", number: String },
    pen: { setFont() {}, measure: () => 10, wrap: (_, text) => [text], drawLine() {} } });
  return [...used].filter((one) => /skin|hairc/.test(one)).map((one) => one.slice(4)).sort(); };
const screen = [...Array(80).keys()].map((spot) => wall({ id: "a", name: "A", state: "working", late: -1, lateTasks: [], spot, doing: "x" }));
console.log(JSON.stringify({ out, screen, looks: [...Array(80).keys()].map(looksOf), moods: [["working", -1], ["idle", -1], ["meeting", -1], ["blocked", -1], ["working", 3], ["idle", 3]].map(([state, late]) => moodOf({ state, late })) }));
"""


def test_whoever_is_on_the_ceos_screen_looks_as_in_the_room():
    """The usability review of 2026-12-30: the backend developer was blond on the screen and bald at the desk."""
    ran = subprocess.run(["node", "--input-type=module", "-e", ROOM, *((STATIC / name).as_uri() for name in ("vendor/three.module.min.js", "office-look.js", "office-wall.js"))], capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0, ran.stderr[-1500:]
    seen = json.loads(ran.stdout)
    for spot, looks in enumerate(seen["looks"]):
        bald = looks["head"] == "bald"
        near, far = (next(one["parts"] for one in seen["out"] if one["spot"] == spot and one["whole3d"] is whole) for whole in (True, False))
        assert near == {f"head-{looks['head']}": looks["skin"], **({} if bald else {f"hair-{looks['head']}": looks["hair"]})}, spot
        assert far == {"farBald" if bald else "farHead": looks["skin"], **({} if bald else {f"farHair-{looks['head']}": looks["hair"]})}, spot
        assert seen["screen"][spot] == sorted([looks["skin"]] + ([] if bald else [looks["hair"]])), spot
    heads = [looks["head"] for looks in seen["looks"]]
    assert heads[:36].count("bald") <= 4 and len(set(heads[:36])) == 6                     # of 36 people; it was one in four
    assert seen["moods"] == ["calm", "smile", "smile", "worried", "worried", "worried"]     # a smile only when all is well
