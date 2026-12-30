"""The heads of the new look (docs/office-spec.md, section 16.5), measured on the shapes themselves: node only, no browser."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"
MEASURE = """
const THREE = await import(process.argv[1]), { makeLook } = await import(process.argv[2]);
const colors = new Proxy({}, { get: () => ({ three: new THREE.Color(1, 1, 1), css: "#ffffff" }) });
const ink = new Proxy({}, { get: (_, key) => (key === "createRadialGradient" || key === "createLinearGradient" ? () => ({ addColorStop() {} }) : () => {}), set: () => true });
const parts = {};
makeLook(THREE, colors, { EMBLEMS: [], dark: () => false, canvasTexture: () => ({ texture: new THREE.Texture(), ctx: ink }) }).people(4, 4).meshes.forEach((mesh) => { if (mesh.name) { parts[mesh.name] = new THREE.Mesh(mesh.geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); } });
const HEAD = 1.54, ray = new THREE.Raycaster(), from = new THREE.Vector3(), way = new THREE.Vector3();
const hit = (name) => { const [first] = ray.intersectObject(parts[name]); return first ? first.distance : null; };
const out = { through: {}, holes: {}, eyes: {} };
for (const [head, hairs] of [["head", ["hair0", "hair1", "hair2"]], ["farHead", ["farHair0", "farHair1", "farHair2"]]]) {
  for (const hair of hairs) {
    let through = 0, holes = 0;
    for (let turn = 0; turn < 72; turn++) {
      for (let up = -40; up <= 88; up += 4) {
        const yaw = (turn + 0.37) * Math.PI / 36, lift = up * Math.PI / 180;
        way.set(Math.sin(yaw) * Math.cos(lift), Math.sin(lift), Math.cos(yaw) * Math.cos(lift));
        from.set(0, HEAD, 0).addScaledVector(way, 2); ray.set(from, way.clone().negate()); ray.far = 1.99;
        const skin = hit(head), over = hit(hair);
        if (skin === null && over === null) { holes++; }
        if (skin !== null && over !== null && skin < over) { through++; }
      }
    }
    out.through[hair] = through; out.holes[hair] = holes;
  }
}
for (const hair of ["hair0", "hair1", "hair2"]) {
  for (const x of [-0.06, 0.06]) {
    parts.face.geometry.computeBoundingBox();
    const box = parts.face.geometry.boundingBox;
    const free = [box.max.y - 0.033, box.max.y - 0.002].every((y) => { ray.set(from.set(x, y, 2), way.set(0, 0, -1)); ray.far = 1.95; const eye = hit("face"), over = hit(hair); return eye !== null && (over === null || eye < over); });
    ray.set(from.set(x, box.max.y - 0.017, 2), way.set(0, 0, -1)); ray.far = 1.95;
    out.eyes[hair + x] = { free, stands: hit("head") - hit("face") };
  }
}
out.mouth = [-0.032, -0.017, 0.017, 0.032].map((x) => { ray.set(from.set(x, HEAD - 0.068 + (Math.abs(x) - 0.017) * 0.25, 2), way.set(0, 0, -1)); ray.far = 1.95; const line = hit("face"); return line === null ? null : hit("head") - line; });
out.neck = ["head", "bald", "farHead", "farBald"].map((name) => { ray.set(from.set(0.005, 1.35, 2), way.set(0, 0, -1)); ray.far = 2; const front = hit(name); return front === null ? null : 2 - front; });
// The corners seen at each end of a tube: its sides and its lid have the same ones, and the lid its middle as well.
const corners = (name, end) => { const at = parts[name].geometry.attributes.position, ys = [...Array(at.count).keys()].map((i) => at.getY(i)), y = Math[end](...ys);
  return new Set(ys.flatMap((one, i) => (Math.abs(one - y) < 1e-4 ? [[at.getX(i), at.getZ(i)].map((n) => Math.round(n * 1e4) + 0).join()] : []))).size; };
out.lids = [["arm", "max"], ["farArm", "max"], ["torso", "max"], ["farTorso", "max"], ["hand", "min"], ["farHand", "min"], ["cup", "max"]].map(([name, end]) => corners(name, end));
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_no_skin_shows_through_the_hair_and_the_eyes_sit_in_the_face():
    files = [(STATIC / name).as_uri() for name in ("vendor/three.module.min.js", "office-look.js")]
    ran = subprocess.run(["node", "--input-type=module", "-e", MEASURE, *files], capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0, ran.stderr[-1500:]
    seen = json.loads(ran.stdout)
    assert set(seen["through"].values()) == {0}, seen["through"]
    assert set(seen["holes"].values()) == {0}, seen["holes"]
    assert all(depth is not None and 0.001 < depth < 0.01 for depth in seen["mouth"]), seen["mouth"]
    assert all(depth is not None and 0.04 < depth < 0.08 for depth in seen["neck"]), seen["neck"]          # slimmer than the head, and there in every shape
    assert seen["lids"] == [7, 5, 9, 7, 7, 5, 7], seen["lids"]          # a lid turned against its tube left slits at the shoulders
    assert all(eye["free"] and 0.002 < eye["stands"] < 0.02 for eye in seen["eyes"].values()), seen["eyes"]
