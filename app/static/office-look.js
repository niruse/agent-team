// The new look of the 3D office (docs/office-spec.md, section 16), used by office.js when the flag
// FEATURE_NEW_LOOK is on. This file only makes what is seen: colours, materials, light, the two
// pictures and the figures' parts. Where things are, who is where and what stops the visitor stay in
// office.js, the same for both looks. The plan of the rooms (16.12) is here too, since only this look has it.
// Built in the steps of section 16.9; all three steps are here.
export const COLORS = ["o-floor", "o-plank", "o-wall", "o-wall-top", "o-frame", "o-glass", "o-window", "o-desk", "o-leg", "o-wood", "o-monitor", "o-screen", "o-screen-off",
  "o-key", "o-trousers", "o-shoe", "o-leaf", "o-pot", "o-shade", "o-pool", "o-shadow", "o-sky", "o-ground", "o-sun", "o-sign", "o-sign-text"];

// ---- the plan of the rooms (16.12), in metres; x east, z south ----
const TURN = Math.PI / 4, facing = (from, to) => Math.atan2(to.x - from.x, to.z - from.z);       // a figure's yaw: 0 looks south
const round = (centre, radius, angle) => ({ x: centre.x + Math.sin(angle) * radius, z: centre.z + Math.cos(angle) * radius });       // angle 0: due south of the centre
// Round a table on an eight-point ring, by the shorter way.
function ring(centre, radius, from, to) {
  const steps = ((to - from) % 8 + 8) % 8, way = steps <= 4 ? 1 : -1, points = [];
  for (let i = 0; i <= (way > 0 ? steps : 8 - steps); i++) { points.push(round(centre, radius, (from + way * i) * TURN)); }
  return points;
}
const TABLES = [16, 21.5, 27].map((x) => ({ x, z: 3 })), STOOLS = [5.5, 13, 20.5].map((z) => ({ x: 33.6, z }));
// The groups who stand over coffee: the middle (x, z), the turn, how many, and the turning point (x, z) of the way there. Nobody
// stands nearer than 0.85 to anybody. The first eleven groups, 36 people, keep 1.4 from each other; the others fill the gaps.
const GROUPS = [
  [34.84, 7.34, 3.86, 4, 34.6, 8.5], [32.85, 22.96, 5.14, 3, 32.1, 22.45], [32.9, 3.79, 2.21, 2, 32.6, 3.55], [34.9, 2.11, 0.89, 4, 32.1, 2.15], [34.61, 11.26, 1.85, 3, 33.6, 11.5],
  [33.12, 17.02, 4.82, 3, 32.6, 16.35], [32.49, 18.93, 0.18, 2, 32.1, 18.95], [32.85, 9.34, 2.38, 4, 32.1, 9.35], [35.11, 21.64, 0.52, 3, 34.1, 22.8], [34.74, 18.92, 5.95, 4, 34.1, 17.85],
  [34.54, 14.85, 1.38, 4, 34.1, 14.3], [34.78, 3.93, 5.66, 3, 35.1, 3.1], [34.74, 9.51, 5.46, 4, 33.1, 9.35], [34.15, 22.73, 0.37, 2, 33.1, 22.8], [34.8, 16.95, 2.24, 3, 33.6, 17.85],
  [32.84, 2.1, 5.52, 4, 32.1, 2.1], [32.82, 10.95, 1.82, 2, 32.6, 10.55], [32.78, 7.5, 1.44, 3, 32.1, 7.4], [32.97, 15.41, 5.59, 3, 32.6, 15.35]];
const STANDING = GROUPS.flatMap(([x, z, turn, size, byX, byZ]) => [...Array(size).keys()].map((k) => ({ centre: { x, z }, size, angle: turn + k * 2 * Math.PI / size, by: { x: byX, z: byZ } })));
const APART = { 2: 0.44, 3: 0.5, 4: 0.62 };       // from the middle of a group to its people
const VP = { x: 10.5, desk: 2.4, seat: 1.7, row: 0 };
export const PLAN = {
  width: 36, depth: 24,
  // solid walls, and the two glass ones toward the open floor: x0, x1, z0, z1
  walls: [[0, 36, -0.1, 0.1], [-0.1, 0.1, 0, 24], [35.9, 36.1, 0, 24], [0, 14.2, 23.9, 24.1], [15.8, 36, 23.9, 24.1], [0, 3.2, 5.9, 6.1], [4.8, 8, 5.9, 6.1],
    [7.9, 8.1, 0, 6], [12.9, 13.1, 0, 6], [29.9, 30.1, 0, 7.2], [29.9, 30.1, 8.8, 17.2], [29.9, 30.1, 18.8, 24]],
  glass: [[8.1, 9.7], [11.3, 12.9], [13.1, 20.7], [22.3, 29.9]],
  // a room's sign, where it hangs, and where a tap on it leads
  signs: [{ text: "office_ceo_go", x: 4, z: 6, goal: { x: 4, z: 3.8 }, area: [0, 8, 0, 6], over: { x: 3.4, z: 3.2 } }, { text: "office_room_vp", x: 10.5, z: 6, goal: { x: 10.5, z: 4.8 }, area: [8, 13, 0, 6], over: { x: 11.6, z: 3.2 } },
    { text: "office_room_meeting", x: 21.5, z: 6, room: "meeting", goal: { x: 21.5, z: 5.4 }, area: [13, 30, 0, 6], over: { x: 18.75, z: 3 } }, { text: "office_room_break", x: 30, z: 13, room: "break", goal: { x: 31, z: 13 }, area: [30, 36, 0, 24], over: { x: 31.6, z: 11.8 } }],
  desk: VP,
  // The VP, the agent whose id is `manager`, has a room and not a desk in the department.
  vp(sitting) {
    const steps = [{ x: 10.5, z: 5.5 }, { x: 12.2, z: 4.8 }, { x: 12.2, z: 1.15 }];
    if (sitting) { steps.push({ x: 10.5, z: 1.15 }); }
    return { kind: sitting ? "seat" : "approach", x: 10.5, z: sitting ? VP.seat : 1.15, face: 0, sit: sitting, steps, anchor: { x: 10.5, z: 8 } };
  },
  // 24 chairs at three round tables; whoever comes after them stands along the north wall.
  meetingRoom: 40,
  meeting(n) {
    const anchor = { x: 21.5, z: 8 }, door = { x: 21.5, z: 5.5 };
    if (n >= 24) { const x = 14 + n - 24; return { kind: "meeting", x, z: 0.8, face: 0, sit: false, steps: [door, { x: 18.75, z: 5.5 }, { x: 18.75, z: 0.8 }], anchor }; }
    const table = TABLES[Math.floor(n / 8)], k = n % 8, seat = round(table, 1.45, k * TURN);
    return { kind: "meeting", ...seat, face: facing(seat, table), sit: true, steps: [door, { x: table.x, z: 5.5 }, ...ring(table, 2.05, 0, k)], anchor };
  },
  // Twelve stools at three tables, then nineteen small groups who face each other.
  breakRoom: 72,
  break(n) {
    const lane = 31;
    if (n < 12) {
      const table = STOOLS[Math.floor(n / 4)], k = [4, 2, 0, 6][n % 4], seat = round(table, 0.85, k * TURN), north = table.z <= 13;       // north, east, south, west
      return { kind: "break", ...seat, face: facing(seat, table), sit: true, steps: [{ x: lane, z: table.z }, { x: 32.2, z: table.z }, ...ring(table, 1.4, 6, k)], anchor: { x: lane, z: north ? 8 : 18 } };
    }
    const { centre, size, angle, by } = STANDING[n - 12], spot = round(centre, APART[size], angle);
    return { kind: "break", ...spot, face: facing(spot, centre), sit: false, steps: [{ x: lane, z: by.z }, by, centre], anchor: { x: lane, z: by.z <= 13 ? 8 : 18 } };
  },
};
// Plants, each with a floor lamp beside it (plant x, z, lamp x, z).
const GREEN = [[0.6, 23.4, 1.05, 23.4], [29.4, 23.4, 28.95, 23.4], [35.4, 23.4, 35.4, 22.95], [0.6, 5.4, 0.6, 4.95], [7.4, 0.6, 7.4, 1.05], [8.6, 0.6, 9.05, 0.6], [13.6, 5.4, 13.6, 4.95],
  [29.4, 5.4, 29.4, 4.95], [7.6, 6.6, 7.15, 6.6], [13, 6.6, 13.45, 6.6]];
const WINDOWS = [2, 4, 10.5, 15.5, 20.5].flatMap((z) => [["west", 0.11, z], ["east", 35.89, z]]).concat([5, 10, 20, 25, 33].map((x) => ["south", x, 23.89]));
const UP = 0.99;       // a face that looks up

// How somebody looks, from the number of their spot, for the room and for the CEO's screen alike: the names of two colours and
// of a head. It means nothing. Eleven in a row, a number that shares no factor with the colours, and one of them is bald.
const HEADS = ["short", "long", "parted", "curly", "bun", "short", "parted", "long", "short", "bald", "bun"];
export const looksOf = (spot) => ({ skin: "skin-" + spot % 5, hair: "hairc-" + spot * 7 % 6, head: HEADS[spot % HEADS.length] });
// The mouth follows the state, and says nothing that the words do not: a smile only when all is well.
export const moodOf = (p) => (p.late >= 0 || p.state === "blocked" ? "worried" : (p.state === "working" ? "calm" : "smile"));

export function makeLook(THREE, colors, tools) {
  const { box, canvasTexture, EMBLEMS, dark } = tools;
  const lambert = (more) => new THREE.MeshLambertMaterial({ flatShading: true, ...more });

  // Many shapes in one mesh. A piece: a shape, its colour, and the colour of the faces that look up when that differs.
  function merge(pieces) {
    const position = [], normal = [], color = [];
    pieces.forEach(([shape, tint, top]) => {
      const flat = shape.index ? shape.toNonIndexed() : shape, normals = flat.attributes.normal;
      position.push(...flat.attributes.position.array); normal.push(...normals.array);
      for (let i = 0; i < normals.count; i++) { const c = top && normals.getY(i) > UP ? top : tint; color.push(c.r, c.g, c.b); }
      if (flat !== shape) { flat.dispose(); }
      shape.dispose();
    });
    const out = new THREE.BufferGeometry();
    out.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    out.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    out.setAttribute("color", new THREE.Float32BufferAttribute(color, 3));
    return out;
  }

  // ---- light (16.4) ----
  // Sky light to direct light 2 : 1 by day and 3 : 1 in the evening. The light is warm, but a warm light alone
  // turns every colour orange. So it is balanced: what looks up (the floor, the desks) comes out at exactly the
  // colour of its token, and the warmth is seen on the sides, where the light of the floor comes back up.
  const HEIGHT = 50 * Math.PI / 180, RGB = ["r", "g", "b"];
  function balance() {
    const ratio = dark() ? 3 : 2, high = dark() ? 1 : Math.sin(HEIGHT);       // how much of the sun an upward face gets
    const sky = colors["o-sky"].three, earth = colors["o-ground"].three, sun = colors["o-sun"].three;
    const light = { sky: {}, earth: {}, sun: {} };
    RGB.forEach((c) => {
      const gain = 1 / (sky[c] + sun[c] * high / ratio);       // (1: the full colour; the library's own unit is pi)
      light.sky[c] = sky[c] * gain; light.earth[c] = earth[c] * gain; light.sun[c] = sun[c] * gain / ratio;
    });
    return light;
  }
  const tinted = ({ r, g, b }) => new THREE.Color(r, g, b);
  function lights() {
    const light = balance(), sun = new THREE.DirectionalLight(tinted(light.sun), Math.PI), flat = Math.cos(HEIGHT) * Math.SQRT1_2;
    if (dark()) { sun.position.set(0, 1, 0); } else { sun.position.set(-flat, Math.sin(HEIGHT), flat); }       // from the south-west
    return [new THREE.HemisphereLight(tinted(light.sky), tinted(light.earth), Math.PI), sun];
  }
  // An upright face gets only half of the sky's light, and in the evening nothing else. So walls are painted
  // lighter by what the light takes, less a little: the pale walls of the spec come out, and still have a shaded side.
  function wallPaint() {
    const wall = colors["o-wall"].three, light = balance(), part = (c) => (light.sky[c] + light.earth[c]) / 2 + (dark() ? 0 : light.sun[c] * Math.cos(HEIGHT) * Math.SQRT1_2);
    return { r: 0.9 * wall.r / part("r"), g: 0.9 * wall.g / part("g"), b: 0.9 * wall.b / part("b") };
  }

  // ---- the two pictures (16.4) ----
  function planks() {
    const { picture, texture, ctx } = canvasTexture(256, 256), board = 256 / 10;       // 2 m of floor: ten boards of 0.2 m
    ctx.fillStyle = colors["o-floor"].css; ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = colors["o-plank"].css;
    for (let row = 0; row < 10; row++) {
      ctx.fillRect(0, Math.round(row * board), 256, 2);
      ctx.fillRect((row * 97) % 256, Math.round(row * board), 2, Math.ceil(board));       // the ends of the boards, staggered
    }
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping; texture.repeat.set(tools.width / 2, tools.depth / 2);
    texture.generateMipmaps = true; texture.minFilter = THREE.LinearMipmapLinearFilter; texture.anisotropy = 4;
    return { picture, texture };
  }
  function fade(name) {
    const { texture, ctx } = canvasTexture(64, 64), css = colors[name].css, ring = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    ring.addColorStop(0, css); ring.addColorStop(0.45, css); ring.addColorStop(1, css.slice(0, 7) + "00");
    ctx.fillStyle = ring; ctx.fillRect(0, 0, 64, 64);
    return texture;
  }
  // Soft shadows: flat squares just over the floor, all in one draw call.
  function shadows(most) {
    const mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: fade("o-shadow"), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }), Math.max(1, most));
    mesh.frustumCulled = false; mesh.count = 0; mesh.renderOrder = 1;
    return mesh;
  }
  // Pools of lamp light on the floor, each ending at the walls of its room, and the soft light behind the CEO's screen: one mesh.
  const ROOMS = [[0, 8, 0, 6], [8, 13, 0, 6], [13, 30, 0, 6], [0, 30, 6, 24], [30, 36, 0, 24]];
  function pool(places) {
    const position = [], uv = [], corner = (x, y, z, u, v) => { position.push(x, y, z); uv.push(u, v); };
    const four = (a, b, c, d) => [a, b, c, a, c, d].forEach((point) => corner(...point));
    places.forEach(([x, z, size]) => {
      const [left, right, north, south] = ROOMS.find(([x0, x1, z0, z1]) => x >= x0 && x <= x1 && z >= z0 && z <= z1) || ROOMS[3], half = size / 2;
      const x0 = Math.max(left, x - half), x1 = Math.min(right, x + half), z0 = Math.max(north, z - half), z1 = Math.min(south, z + half), at = (px, pz) => [px, 0.012, pz, (px - x + half) / size, (pz - z + half) / size];
      four(at(x0, z0), at(x0, z1), at(x1, z1), at(x1, z0));
    });
    four([0.3, 0, 0.11, 0, 0], [7.7, 0, 0.11, 1, 0], [7.7, 2.6, 0.11, 1, 0.85], [0.3, 2.6, 0.11, 0, 0.85]);
    const shape = new THREE.BufferGeometry();
    shape.setAttribute("position", new THREE.Float32BufferAttribute(position, 3)); shape.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    const mesh = new THREE.Mesh(shape, new THREE.MeshBasicMaterial({ map: fade("o-pool"), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }));
    mesh.renderOrder = 1;
    return mesh;
  }
  const dummy = new THREE.Object3D();
  function lay(mesh, x, z, width, depth) {
    dummy.position.set(x, 0.01, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(width, 1, depth); dummy.updateMatrix();
    mesh.setMatrixAt(mesh.count, dummy.matrix); mesh.count += 1;
  }

  // The outer walls are as high as a room's when somebody stands inside, with windows all along; from above they are waist-high,
  // so that the plan is seen. In between they grow. One mesh for the walls and one for the panes, besides the low walls.
  const HIGH = 3;
  let upper = [];
  function outer() {
    const { width, depth } = tools, paint = wallPaint(), cap = colors["o-wall-top"].three, frame = colors["o-wood"].three, solid = [], panes = [];
    // Only what is seen from inside: faces that look into the room, and the dark edge on top.
    const run = (from, to, at, along, inward) => {       // `along`: the wall runs in x; `inward`: 1 or -1, where the room is
      const turn = along ? (inward > 0 ? 0 : Math.PI) : inward * Math.PI / 2;
      const face = (list, a, b, y0, y1, out, tint) => { const mid = (a + b) / 2, off = at + inward * out; list.push([new THREE.PlaneGeometry(b - a, y1 - y0).rotateY(turn).translate(along ? mid : off, (y0 + y1) / 2, along ? off : mid), tint]); };
      const count = Math.max(1, Math.round((to - from) / 4)), step = (to - from) / count;
      face(solid, from, to, 1.2, 1.45, 0.1, paint); face(solid, from, to, 2.6, HIGH, 0.1, paint); face(solid, from, to, 1.41, 1.46, 0.12, cap);
      solid.push([new THREE.PlaneGeometry(along ? to - from : 0.2, along ? 0.2 : to - from).rotateX(-Math.PI / 2).translate(along ? (from + to) / 2 : at, HIGH, along ? at : (from + to) / 2), cap]);
      for (let i = 0; i <= count; i++) { const mid = from + i * step; face(solid, Math.max(from, mid - 0.45), Math.min(to, mid + 0.45), 1.45, 2.6, 0.1, paint); }
      for (let i = 0; i < count; i++) {
        const mid = from + (i + 0.5) * step, half = step / 2 - 0.45;
        face(panes, mid - half, mid + half, 1.45, 2.6, 0, colors["o-window"].three); face(solid, mid - 0.025, mid + 0.025, 1.45, 2.6, 0.03, frame);
      }
    };
    run(8, width, 0, true, 1); run(0, 14.2, depth, true, -1); run(15.8, width, depth, true, -1); run(0, depth, 0, false, 1); run(0, depth, width, false, -1);
    solid.push([box(14.2, 15.8, 2.3, HIGH, depth - 0.1, depth + 0.1), paint, cap], [box(0, 8, 2.6, HIGH, -0.1, 0.1), paint, cap]);
    upper = [new THREE.Mesh(merge(solid), lambert({ vertexColors: true })), new THREE.Mesh(merge(panes), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }))];
    upper.forEach((mesh) => { mesh.geometry.translate(0, -1.2, 0); mesh.position.y = 1.2; });
    return upper;
  }
  function raise(over) {       // `over`: how far the eye is above somebody who stands
    const part = Math.min(1, Math.max(0, 1 - over / 5));
    upper.forEach((mesh) => { mesh.visible = part > 0; mesh.scale.y = Math.max(0.001, part); });
  }

  function ground() {
    const { width, depth } = tools;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(width, depth).rotateX(-Math.PI / 2).translate(width / 2, 0, depth / 2), new THREE.MeshLambertMaterial({ map: planks().texture }));
    return [floor, ...outer(), ...lights()];
  }

  // Everything that stands and does not move (16.3). What is solid is drawn, and what is drawn is solid: `rects` and
  // `rounds` of the first mesh are what the visitor walks round.
  function furniture(plan) {
    const c = (name) => colors[name].three, opaque = [], screens = [], glowing = [], panes = [], rects = [], rounds = [], under = [], pools = [], before = [];
    const add = (x0, x1, y0, y1, z0, z1, tint, top) => { opaque.push([box(x0, x1, y0, y1, z0, z1), c(tint), top && c(top)]); };
    const solid = (x0, x1, z0, z1) => rects.push([x0, x1, z0, z1]);
    // a round thing with a top and no bottom
    const post = (sides, over, below, height, x, y, z, tint, open) => {
      opaque.push([new THREE.CylinderGeometry(over, below, height, sides, 1, true).translate(x, y + height / 2, z), c(tint)]);
      if (!open) { opaque.push([new THREE.CircleGeometry(over, sides).rotateX(-Math.PI / 2).rotateY(Math.PI / 2).translate(x, y + height, z), c(tint)]); }
    };
    // a shape made at the origin, looking south, put in its place and turned
    const put = (shape, x, z, yaw, tint) => { opaque.push([shape.rotateY(yaw).translate(x, 0, z), c(tint)]); };
    const quad = (list, width, height, x, y, z, yaw, tint) => { list.push([new THREE.PlaneGeometry(width, height).rotateY(yaw).translate(x, y, z), c(tint)]); };
    const chair = (x, z, yaw, tint, back = 0.4) => {       // `yaw`: where whoever sits on it looks
      put(box(-0.225, 0.225, 0.41, 0.47, -0.225, 0.225), x, z, yaw, tint); put(box(-0.21, 0.21, 0.5, 0.5 + back, -0.225, -0.175), x, z, yaw, tint);
      post(6, 0.03, 0.03, 0.37, x, 0.04, z, "o-leg", true); post(6, 0.22, 0.25, 0.04, x, 0, z, "o-leg");
      under.push([x, z, 0.7, 0.7]);
    };
    const monitor = (x, z, yaw, high = 0.77) => {       // `yaw`: where its screen looks; whether it is lit is for `relight`
      put(box(-0.25, 0.25, high + 0.06, high + 0.38, -0.03, 0), x, z, yaw, "o-monitor"); put(box(-0.04, 0.04, high, high + 0.08, -0.05, -0.02), x, z, yaw, "o-monitor");
      quad(screens, 0.46, 0.28, x + Math.sin(yaw) * 0.004, high + 0.22, z + Math.cos(yaw) * 0.004, yaw, "o-screen-off");
      before.push([x + Math.sin(yaw) * 0.8, z + Math.cos(yaw) * 0.8, 1.6]);
    };
    const keyboard = (x, z, yaw, high = 0.77) => put(box(-0.2, 0.2, high, high + 0.015, -0.065, 0.065), x, z, yaw, "o-key");
    const table = (x, z, radius, sides) => { post(sides, radius, radius, 0.05, x, 0.71, z, "o-desk"); post(8, 0.05, 0.05, 0.68, x, 0.03, z, "o-leg", true); post(8, radius * 0.4, radius * 0.45, 0.03, x, 0, z, "o-leg"); rounds.push([x, z, radius]); under.push([x, z, radius * 2.4, radius * 2.4]); };

    // walls, with their pale faces and dark caps, and the glass ones: a sill, posts, a rail and panes
    const paint = wallPaint(), cap = c("o-wall-top"), wall = (x0, x1, y1, z0, z1, y0 = 0) => opaque.push([box(x0, x1, y0, y1, z0, z1), paint, cap]);
    PLAN.walls.forEach(([x0, x1, z0, z1]) => { wall(x0, x1, 1.2, z0, z1); solid(x0, x1, z0, z1); });
    wall(0, 8, 2.6, -0.1, 0.1, 1.2);                                    // the screen wall's upper part, and the screen's frame
    add(0.92, 7.08, 2.45, 2.53, 0.1, 0.18, "o-wood"); add(0.92, 7.08, 0.37, 0.45, 0.1, 0.18, "o-wood"); add(0.92, 1, 0.45, 2.45, 0.1, 0.18, "o-wood"); add(7, 7.08, 0.45, 2.45, 0.1, 0.18, "o-wood");
    PLAN.glass.forEach(([x0, x1]) => {
      wall(x0, x1, 0.25, 5.9, 6.1); solid(x0, x1, 5.9, 6.1); add(x0, x1, 1.15, 1.2, 5.975, 6.025, "o-frame");
      const bays = Math.ceil((x1 - x0) / 2), bay = (x1 - x0) / bays;
      for (let i = 0; i <= bays; i++) { const x = Math.min(x1 - 0.025, Math.max(x0 + 0.025, x0 + i * bay)); add(x - 0.025, x + 0.025, 0.25, 1.15, 5.975, 6.025, "o-frame"); }
      for (let i = 0; i < bays; i++) { quad(panes, bay, 0.9, x0 + (i + 0.5) * bay, 0.7, 6, 0, "o-glass"); }
    });
    WINDOWS.forEach(([side, x, z]) => {
      const yaw = { west: Math.PI / 2, east: -Math.PI / 2, south: Math.PI }[side], deep = side === "south" ? [0.65, 0.05] : [0.05, 0.65];
      quad(glowing, 1.2, 0.6, x, 0.8, z, yaw, "o-window"); add(x - deep[0], x + deep[0], 0.46, 0.5, z - deep[1], z + deep[1], "o-wall-top");
    });
    // doors, folded right back against the wall inside the room: nothing stands in a gap
    const leaf = (x0, x1, z0, z1, hx, hz) => { add(x0, x1, 0, 1.15, z0, z1, "o-wood"); add(hx - 0.03, hx + 0.03, 0.55, 0.6, hz - 0.03, hz + 0.03, "o-leg"); };
    [3.2, 9.7, 20.7].forEach((x) => leaf(x - 0.8, x, 5.84, 5.89, x - 0.7, 5.82));
    [7.2, 17.2].forEach((z) => leaf(30.11, 30.16, z - 0.8, z, 30.18, z - 0.7));
    leaf(13.4, 14.2, 23.84, 23.89, 13.5, 23.82); leaf(15.8, 16.6, 23.84, 23.89, 16.5, 23.82);

    // the CEO room: the desk against the east wall, out of the way of the screen; a bookcase
    add(6.5, 7.25, 0.7, 0.75, 3.2, 4.8, "o-wood"); add(6.55, 7.2, 0, 0.7, 3.25, 3.65, "o-wood"); add(6.55, 7.2, 0, 0.7, 4.35, 4.75, "o-wood"); solid(6.5, 7.25, 3.2, 4.8);
    monitor(6.75, 4, Math.PI / 2, 0.75); keyboard(7.05, 4, Math.PI / 2, 0.75); chair(7.6, 4, -Math.PI / 2, "o-monitor", 0.6); solid(7.375, 7.825, 3.775, 4.225); under.push([6.875, 4, 1.2, 2]);
    add(0.1, 0.45, 0, 1.6, 1.5, 3.5, "o-wood"); solid(0.1, 0.45, 1.5, 3.5);
    [["dept-0", 0.2], ["dept-2", 0.7], ["dept-3", 1.2]].forEach(([tint, y]) => add(0.45, 0.46, y, y + 0.28, 1.6, 3.4, tint));
    // the VP room
    const vp = plan.vp || { dept: 0 };
    add(9.7, 11.3, 0.7, 0.75, 2.025, 2.775, "o-wood"); add(9.75, 10.15, 0, 0.7, 2.075, 2.725, "o-wood"); add(10.85, 11.25, 0, 0.7, 2.075, 2.725, "o-wood"); solid(9.7, 11.3, 2.025, 2.775);
    monitor(10.5, 2.55, Math.PI, 0.75); keyboard(10.5, 2.25, 0, 0.75); chair(10.5, 1.7, 0, "o-monitor", 0.6); solid(10.275, 10.725, 1.475, 1.925); under.push([10.5, 2.4, 2, 1.2]);
    [9.9, 11.1].forEach((x) => { chair(x, 3.55, Math.PI, "dept-" + vp.dept); solid(x - 0.225, x + 0.225, 3.325, 3.775); });
    // the meeting hall
    add(17.5, 25.5, 0.5, 1.15, 0.1, 0.14, "o-monitor");
    TABLES.forEach((centre) => {
      table(centre.x, centre.z, 0.9, 16);
      for (let k = 0; k < 8; k++) { const at = round(centre, 1.45, k * TURN); chair(at.x, at.z, facing(at, centre), "o-leg"); rounds.push([at.x, at.z, 0.27]); }
    });
    // the break corner
    add(30.6, 35.4, 0, 0.87, 0.2, 0.8, "o-wood"); add(30.55, 35.45, 0.87, 0.9, 0.17, 0.83, "o-desk"); solid(30.6, 35.4, 0.2, 0.8); under.push([33, 0.6, 5, 1.2]);
    add(31.85, 32.15, 0.9, 1.3, 0.3, 0.6, "o-monitor"); add(31.95, 32.05, 1.1, 1.18, 0.6, 0.68, "o-monitor"); add(31.88, 32.12, 0.9, 0.93, 0.6, 0.74, "o-monitor");
    [32.4, 32.55, 32.7].forEach((x) => post(6, 0.04, 0.03, 0.09, x, 0.9, 0.5, "o-key"));
    STOOLS.forEach((centre) => {
      table(centre.x, centre.z, 0.4, 16);
      for (let k = 0; k < 8; k += 2) { const at = round(centre, 0.85, k * TURN); post(8, 0.17, 0.17, 0.05, at.x, 0.43, at.z, "o-desk"); post(6, 0.03, 0.05, 0.43, at.x, 0, at.z, "o-leg", true); rounds.push([at.x, at.z, 0.2]); under.push([at.x, at.z, 0.6, 0.6]); }
    });
    // desks, their chairs in the colour of the department, and the dividers of each block
    plan.desks.forEach((desk, n) => {
      const away = desk.row === 0 ? -1 : 1, x = desk.x, z = desk.desk, look = desk.row === 0 ? 0 : Math.PI, back = desk.seat + away * 0.225, small = x + 0.52;
      add(x - 0.7, x + 0.7, 0.73, 0.77, z - 0.35, z + 0.35, "o-desk"); [-0.66, 0.66].forEach((side) => add(x + side - 0.02, x + side + 0.02, 0, 0.73, z - 0.3, z + 0.3, "o-leg"));
      monitor(x, z - away * 0.15, look + Math.PI); keyboard(x, z + away * 0.14, look); chair(x, desk.seat, look, "dept-" + desk.dept);
      if (n % 3 === 0) { post(6, 0.04, 0.035, 0.07, small, 0.77, z, "o-key"); } else if (n % 3 === 1) {
        [0, 0.05].forEach((move) => opaque.push([new THREE.PlaneGeometry(0.21, 0.29).rotateX(-Math.PI / 2).rotateY(0.2 + move * 5).translate(small - move, 0.775 + move / 20, z + move), c("o-key")]));
      } else { post(6, 0.05, 0.04, 0.08, small, 0.77, z, "o-pot"); opaque.push([new THREE.OctahedronGeometry(0.09).translate(small, 0.92, z), c("o-leaf")]); }
      solid(x - 0.7, x + 0.7, z - 0.35, z + 0.35); solid(x - 0.225, x + 0.225, Math.min(desk.seat - away * 0.225, back), Math.max(desk.seat - away * 0.225, back)); under.push([x, z, 1.7, 1]);
    });
    plan.zones.forEach((zone) => {
      const X = zone.cell[0] * 10, Z = 8 + zone.cell[1] * 5;
      if (zone.half === 1) { return; }       // two small departments in one block have its dividers once
      [X + 1, X + 9].forEach((x) => { wall(x - 0.05, x + 0.05, 0.9, Z + 1.2, Z + 3.8); solid(x - 0.05, x + 0.05, Z + 1.2, Z + 3.8); });
    });
    [1.4, 6.4].forEach((x) => { add(x - 0.6, x + 0.6, 0, 0.8, 6.225, 6.675, "o-wood"); add(x - 0.62, x + 0.62, 0.8, 0.83, 6.21, 6.69, "o-desk"); solid(x - 0.6, x + 0.6, 6.1, 6.675); under.push([x, 6.45, 1.5, 0.7]); });
    GREEN.forEach(([x, z, lx, lz]) => {
      post(6, 0.22, 0.16, 0.35, x, 0, z, "o-pot");
      [[0.28, 0, 0.55, 0], [0.24, 0.07, 0.82, 0.05], [0.2, -0.05, 1.03, -0.04]].forEach(([radius, dx, y, dz]) => opaque.push([new THREE.IcosahedronGeometry(radius, 0).translate(x + dx, y, z + dz), c("o-leaf")]));
      post(6, 0.13, 0.15, 0.03, lx, 0, lz, "o-leg"); post(4, 0.02, 0.02, 1.45, lx, 0.03, lz, "o-leg", true);
      glowing.push([new THREE.CylinderGeometry(0.11, 0.17, 0.25, 8, 1, true).translate(lx, 1.5, lz), c("o-shade")]);
      rounds.push([(x + lx) / 2, (z + lz) / 2, 0.45]); under.push([x, z, 0.8, 0.8]); pools.push([lx, lz, 5]);
    });

    const flat = (list, more) => new THREE.Mesh(merge(list), new THREE.MeshBasicMaterial({ vertexColors: true, ...more }));
    const standing = new THREE.Mesh(merge(opaque), lambert({ vertexColors: true })), bright = flat([...screens, ...glowing], { side: THREE.DoubleSide }), shade = shadows(under.length);
    const glass = flat(panes, { transparent: true, opacity: 0.25, side: THREE.DoubleSide, depthWrite: false });
    under.forEach(([x, z, width, depth]) => lay(shade, x, z, width, depth));
    glass.renderOrder = 2; standing.rects = rects; standing.rounds = rounds; [bright, shade, glass].forEach((mesh) => { mesh.rects = []; });
    const meshes = [standing, bright, shade, glass];
    if (dark() && !colors["o-pool"].css.endsWith("00")) {       // evening: warm light on the floor under every lamp and before every screen at work
      const light = pool([...before, ...pools]); light.rects = []; meshes.push(light);
      light.geometry.computeBoundingSphere(); lit = { bright, light, spread: light.geometry.attributes.position.array.slice() };
    } else { lit = { bright }; }
    relight(plan);
    return meshes;
  }
  // Who is at work changes all day, the furniture does not. So the screens' colours and their light on the floor are written
  // into what is drawn already, and nothing is built again. The screens come first in both meshes, six corners each, in the
  // order of `furniture`: the CEO's, the VP's, the desks'.
  let lit = null;
  function relight(plan) {
    const tint = lit.bright.geometry.attributes.color, light = lit.light && lit.light.geometry.attributes.position, on = colors["o-screen"].three, off = colors["o-screen-off"].three;
    [false, Boolean(plan.vp && plan.vp.lit), ...plan.desks.map((desk) => desk.lit)].forEach((work, n) => {
      for (let i = n * 6; i < n * 6 + 6; i++) {
        const c = work ? on : off, from = (work ? i : n * 6) * 3;       // (no light: all six corners in one point)
        tint.setXYZ(i, c.r, c.g, c.b);
        if (light) { light.setXYZ(i, lit.spread[from], lit.spread[from + 1], lit.spread[from + 2]); }
      }
    });
    tint.needsUpdate = true; if (light) { light.needsUpdate = true; }
  }

  // ---- figures, by part (16.5, 16.7): one instanced mesh for each kind of part, however many people there are. Whoever is
  // near is drawn whole, everybody else with fewer sides in the same place, pose and colours. ----
  function people(most, near) {
    const WHITE = new THREE.Color(1, 1, 1), fixed = (name) => colors[name].three;
    const tube = (radius, sides, from, to, { x = 0, z = 0, top = false, low = false, tint = WHITE } = {}) => {       // upright, open at both ends unless asked
      const pieces = [[new THREE.CylinderGeometry(radius, radius, from - to, sides, 1, true).rotateY(Math.PI / sides).translate(x, (from + to) / 2, z), tint]];
      if (top) { pieces.push([new THREE.CircleGeometry(radius, sides).rotateZ(Math.PI / 2 + Math.PI / sides).rotateX(-Math.PI / 2).translate(x, from, z), tint]); }
      if (low) { pieces.push([new THREE.CircleGeometry(radius, sides).rotateZ(Math.PI / 2 + Math.PI / sides).rotateX(Math.PI / 2).translate(x, to, z), tint]); }
      return pieces;
    };
    // Only the faces of a shape that can be seen: `hidden` says which are not, by the middle and the direction of each.
    const without = (shape, hidden) => {
      const flat = shape.index ? shape.toNonIndexed() : shape, at = flat.attributes.position, up = flat.attributes.normal, position = [], normal = [];
      for (let i = 0; i < at.count; i += 3) {
        const middle = (axis) => (at[axis](i) + at[axis](i + 1) + at[axis](i + 2)) / 3, lowest = Math.min(at.getY(i), at.getY(i + 1), at.getY(i + 2));
        if (hidden({ y: lowest, x: middle("getX"), z: middle("getZ"), up: up.getY(i), front: up.getZ(i) })) { continue; }
        for (let k = i; k < i + 3; k++) { position.push(at.getX(k), at.getY(k), at.getZ(k)); normal.push(up.getX(k), up.getY(k), up.getZ(k)); }
      }
      const out = new THREE.BufferGeometry();
      out.setAttribute("position", new THREE.Float32BufferAttribute(position, 3)); out.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
      return out;
    };
    const HEAD = 1.54, open = 70 * Math.PI / 180;
    // Near, the hair is the head's own faces, lifted: they follow the skull, and end in an uneven line. `line`: from which height
    // on (1: the crown) a face is hair, by where it looks; `lift`: how far it stands off. What is hair is no skin, so nothing shows through.
    const ball = (picked, lift) => {
      const shape = new THREE.IcosahedronGeometry(1, 1), at = shape.attributes.position, position = [], normal = [];
      for (let i = 0; i < at.count; i += 3) {
        const middle = (axis) => (at[axis](i) + at[axis](i + 1) + at[axis](i + 2)) / 3;
        if (!picked(middle("getX"), middle("getY"), middle("getZ"))) { continue; }
        for (let k = i; k < i + 3; k++) {
          const x = at.getX(k), y = at.getY(k), z = at.getZ(k), far = 0.17 * lift(x, y, z);
          position.push(x * far, HEAD + y * far, z * far); normal.push(x, y, z);
        }
      }
      const out = new THREE.BufferGeometry();
      out.setAttribute("position", new THREE.Float32BufferAttribute(position, 3)); out.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
      return out;
    };
    const line = (z) => 0.32 + (z > 0 ? 0.42 : 0.85) * z, soft = (x, y) => 1.05 + 0.09 * Math.max(0, y);
    const STYLES = {
      short: [(x, y, z) => y > line(z), soft],
      long: [(x, y, z) => y > line(z) - (z < 0.35 && Math.abs(x) > 0.5 ? 0.7 : 0), soft],
      parted: [(x, y, z) => y > line(z) + 0.35 * x * (z > 0 ? 1 : 0), (x, y) => 1.05 + Math.max(0, 0.1 * y - 0.09 * x)],
      curly: [(x, y, z) => y > line(z) - 0.05, (x, y, z) => 1.2 + 0.06 * Math.sin(9 * x + 5 * z + 7 * y)],
      bun: [(x, y, z) => y > line(z) + 0.05, () => 1.05],
      bald: [() => false, soft],
    };
    const TILT = 0.35, cap = (radius, sides, rows, parted = 0) => new THREE.SphereGeometry(radius, sides, rows, 0, Math.PI * 2, 0, Math.PI / 2).rotateZ(parted).rotateX(-TILT).translate(0, HEAD, 0);
    const back = () => without(new THREE.CylinderGeometry(0.15, 0.13, 0.26, 6, 1, true, Math.PI * 0.62, Math.PI * 0.76).translate(0, HEAD - 0.11, -0.02), () => false);
    const knot = (detail) => new THREE.IcosahedronGeometry(0.07, detail).translate(0, HEAD + 0.13, -0.15);
    const MORE = { long: back, bun: () => knot(0) };       // what a style has besides the skull's own hair
    const near3 = (style) => [[ball(...STYLES[style]), WHITE], ...(MORE[style] ? [[MORE[style](), WHITE]] : [])];
    const far3 = (style) => [[cap(style === "curly" ? 0.215 : 0.2, 8, 2, style === "parted" ? 0.3 : 0), WHITE], ...(MORE[style] ? [[MORE[style](), WHITE]] : [])];
    const shoe = (x, y, z) => [without(new THREE.BoxGeometry(0.1, 0.07, 0.2).translate(x, y + 0.035, z + 0.04), (face) => face.up < -0.9), fixed("o-shoe")];
    const leg = (sides) => [...tube(0.075, sides, 0, -0.8, { top: true, tint: fixed("o-trousers") }), shoe(0, -0.8, 0)];
    const lap = (sides) => [0.09, -0.09].flatMap((x) => {
      const thigh = tube(0.075, sides, 0.42, 0, { top: true, tint: fixed("o-trousers") });
      thigh.forEach(([shape]) => shape.rotateX(Math.PI / 2).translate(x, 0.5, 0));
      return [...thigh, ...tube(0.07, sides, 0.5, 0, { x, z: 0.4, tint: fixed("o-trousers") }), shoe(x, 0, 0.4)];
    });
    const jacket = (sides) => [[new THREE.CylinderGeometry(0.225, 0.225, 0.56, sides, 1, true, open / 2, Math.PI * 2 - open).translate(0, 1.05, 0), WHITE],
      [without(new THREE.BoxGeometry(0.48, 0.05, 0.3).translate(0, 1.33, -0.01), (face) => face.up < -0.9), WHITE]];
    const lapel = (side) => [without(new THREE.BoxGeometry(0.06, 0.3, 0.03).rotateZ(-0.3 * side).translate(0.115 * side, 1.17, 0.19), (face) => face.front < -0.9), fixed("emblem")];
    // Eyes: upright ovals that lie on the face, with a small light in them.
    const eye = (side) => [[new THREE.CircleGeometry(0.017, 7).scale(1, 1.3, 1), "o-monitor", 0], [new THREE.CircleGeometry(0.0055, 4).translate(0.005, 0.008, 0), "emblem", 0.0015]]
      .map(([shape, tint, off]) => [shape.translate(0, 0, 0.164 + off).rotateY(0.36 * side).translate(0, HEAD + 0.008, 0), fixed(tint)]);
    // A mouth of two thin strokes that lie on the face: they rise a little to the sides, lie level, or fall.
    const mouth = (rise) => [1, -1].map((side) => [new THREE.PlaneGeometry(0.032, 0.0085).rotateZ(rise * side).rotateY(0.2 * side).translate(0.0145 * side, HEAD - 0.068, 0.1555), fixed("o-monitor")]);
    // The trunk is a little wider than deep and slopes to the neck; an arm begins inside it and ends in a rounded shoulder.
    const wide = (pieces) => pieces.map(([shape, tint]) => [shape.scale(1.1, 1, 1), tint]);
    const trunk = (sides) => wide([...tube(0.19, sides, 1.27, 0.8), [new THREE.CylinderGeometry(0.06, 0.19, 0.075, sides, 1, true).rotateY(Math.PI / sides).translate(0, 1.3075, 0), WHITE]]);
    const arm = (sides) => [...tube(0.055, sides, 0, -0.43), [new THREE.ConeGeometry(0.055, 0.03, sides, 1, true).rotateY(Math.PI / sides).translate(0, 0.015, 0), WHITE]];
    const neck = (sides) => tube(0.065, sides, 1.42, 1.31);
    const covered = (face) => face.y > HEAD + 0.06 + face.z * Math.tan(TILT);       // the part of a head that is under the hair, whatever its shape
    const shapes = {
      face: [...eye(1), ...eye(-1)], smile: mouth(0.3), calm: mouth(0), worried: mouth(-0.22),
      torso: trunk(8), jacket: jacket(8), lapels: [lapel(1), lapel(-1)],
      arm: arm(6), hand: tube(0.052, 6, -0.43, -0.52, { low: true }), leg: leg(6), lap: lap(6),
      // the same with fewer sides, for whoever is far away: no eyes and mouth, no emblem, no lapels
      farHead: [[without(new THREE.SphereGeometry(0.17, 6, 4).translate(0, HEAD, 0), covered), WHITE], ...neck(4)], farBald: [[new THREE.SphereGeometry(0.17, 6, 4).translate(0, HEAD, 0), WHITE], ...neck(4)],
      farTorso: trunk(6), farJacket: jacket(6), farArm: arm(4), farHand: tube(0.052, 4, -0.43, -0.52, { low: true }), farLeg: leg(4), farLap: lap(4),
      cup: tube(0.04, 6, 0.045, -0.045, { top: true }),
    };
    Object.keys(STYLES).forEach((style) => {
      const [picked] = STYLES[style];
      shapes["head-" + style] = [[ball((x, y, z) => !picked(x, y, z), () => 1), WHITE], ...neck(6)];
      if (style !== "bald") { shapes["hair-" + style] = near3(style); shapes["farHair-" + style] = far3(style); }
    });
    EMBLEMS.forEach((emblem, n) => { shapes["emblem" + n] = emblem().map((piece) => [piece.translate(0, 1.15, 0.179), WHITE]); });
    const twice = ["arm", "hand", "leg", "farArm", "farHand", "farLeg"], parts = {};
    Object.entries(shapes).forEach(([name, pieces]) => {
      const mesh = new THREE.InstancedMesh(merge(pieces), lambert({ vertexColors: true, side: /hair|jacket/i.test(name) ? THREE.DoubleSide : THREE.FrontSide }), (/^far|cup/.test(name) ? most : near) * (twice.includes(name) ? 2 : 1));
      mesh.name = name; mesh.frustumCulled = false; mesh.count = 0; mesh.setColorAt(0, WHITE); parts[name] = mesh;
    });
    const shade = shadows(most), rings = new THREE.InstancedMesh(new THREE.RingGeometry(0.42, 0.55, 12).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), most);
    rings.frustumCulled = false; rings.count = 0; rings.setColorAt(0, WHITE);
    const drawn = [...Object.values(parts), shade, rings], spot = new THREE.Object3D(), hold = new THREE.Vector3();
    const put = (name, holder, tint) => { const mesh = parts[name]; mesh.setMatrixAt(mesh.count, holder.matrixWorld); mesh.setColorAt(mesh.count, tint ? colors[tint].three : WHITE); mesh.count += 1; };
    return {
      meshes: drawn,
      // `figure.whole3d`: near enough for the whole figure; `figure.ring`: "late", "block" or ""; `figure.cup`: holds a cup (office.js decides all three)
      write(figures) {
        drawn.forEach((mesh) => { mesh.count = 0; });
        figures.forEach((figure) => {
          const [, { dept, manager }] = JSON.parse(figure.look), far = !figure.whole3d, name = (one) => (far ? "far" + one[0].toUpperCase() + one.slice(1) : one);
          const { skin, hair, head } = looksOf(figure.spot), hairy = head !== "bald", shirt = "dept-" + dept, sleeve = manager ? "jacket" : shirt;
          figure.group.updateMatrixWorld(true);
          put(far ? (hairy ? "farHead" : "farBald") : "head-" + head, figure.head, skin); put(name("torso"), figure.upper, shirt);
          if (hairy) { put(name("hair-" + head), figure.head, hair); }
          if (manager) { put(name("jacket"), figure.upper, "jacket"); }
          if (!far) { put("face", figure.head); put(figure.mood || "calm", figure.head); put("emblem" + dept, figure.upper, "emblem"); if (manager) { put("lapels", figure.upper); } }
          [figure.armL, figure.armR].forEach((arm) => { put(name("arm"), arm, sleeve); put(name("hand"), arm, skin); });
          if (figure.sitting.visible) { put(name("lap"), figure.group); } else { put(name("leg"), figure.legL); put(name("leg"), figure.legR); }
          if (figure.cup) {       // upright, whatever the arm does
            hold.set(0, -0.5, 0.055).applyMatrix4(figure.armR.matrixWorld); spot.position.copy(hold); spot.updateMatrixWorld(); put("cup", spot, "o-key");
          }
          if (figure.ring) {
            spot.position.set(figure.x, 0.015, figure.z); spot.updateMatrixWorld();
            rings.setMatrixAt(rings.count, spot.matrixWorld); rings.setColorAt(rings.count, colors[figure.ring].three); rings.count += 1;
          } else { lay(shade, figure.x, figure.z, 0.7, 0.7); }
        });
        drawn.forEach((mesh) => { mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) { mesh.instanceColor.needsUpdate = true; } });
      },
    };
  }

  return {
    ground, raise, furniture, relight, people,
    signs: { back: "o-sign", ink: "o-sign-text", corner: 18 },
    // The view from above (16.8): a longer lens from further away, a lower angle, and on a wide screen turned 20 degrees off the plan's axis.
    above: (upright) => ({ fov: 30, pitch: (upright ? -58 : -45) * Math.PI / 180, yaws: upright ? [Math.PI / 2, 0] : [-20 * Math.PI / 180] }),
  };
}
