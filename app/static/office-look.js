// The new look of the 3D office (docs/office-spec.md, section 16), used by office.js when the flag
// FEATURE_NEW_LOOK is on. This file only makes what is seen: colours, materials, light, the two
// pictures and the figures' parts. Where things are, who is where and what stops the visitor stay in
// office.js, the same for both looks. Built in the steps of section 16.9; so far step 1.
export const COLORS = ["o-floor", "o-plank", "o-wall", "o-wall-top", "o-desk", "o-leg", "o-wood", "o-screen", "o-screen-off", "o-shadow",
  "o-sky", "o-ground", "o-sun", "o-sign", "o-sign-text"];
const UP = 0.99;       // a face that looks up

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
  function fade() {
    const { texture, ctx } = canvasTexture(64, 64), css = colors["o-shadow"].css, ring = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    ring.addColorStop(0, css); ring.addColorStop(0.45, css); ring.addColorStop(1, css.slice(0, 7) + "00");
    ctx.fillStyle = ring; ctx.fillRect(0, 0, 64, 64);
    return texture;
  }
  // Soft shadows: flat squares just over the floor, all in one draw call.
  function shadows(most) {
    const mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: fade(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }), Math.max(1, most));
    mesh.frustumCulled = false; mesh.count = 0; mesh.renderOrder = 1;
    return mesh;
  }
  const dummy = new THREE.Object3D();
  function lay(mesh, x, z, width, depth) {
    dummy.position.set(x, 0.01, z); dummy.rotation.set(0, 0, 0); dummy.scale.set(width, 1, depth); dummy.updateMatrix();
    mesh.setMatrixAt(mesh.count, dummy.matrix); mesh.count += 1;
  }

  function ground() {
    const { width, depth } = tools;
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(width, depth).rotateX(-Math.PI / 2).translate(width / 2, 0, depth / 2), new THREE.MeshLambertMaterial({ map: planks().texture }));
    return [floor, ...lights()];
  }

  // Everything that stands and does not move, in one mesh. `rects`: what the visitor walks round, for the tests.
  function furniture(plan, walls) {
    const c = (name) => colors[name].three, pieces = [], rects = [], under = [];
    const add = (x0, x1, y0, y1, z0, z1, tint, top) => { pieces.push([box(x0, x1, y0, y1, z0, z1), tint, top]); if (y0 < 1) { rects.push([x0, x1, z0, z1]); } };
    const paint = wallPaint(), cap = c("o-wall-top");
    walls.forEach(([x0, x1, z0, z1]) => add(x0, x1, 0, 1.2, z0, z1, paint, cap));
    add(0, 8, 1.2, 2.6, -0.1, 0.1, paint, cap);                                    // the screen wall's upper part
    add(3.3, 4.7, 0, 0.75, 2.2, 2.9, c("o-wood")); under.push([4, 2.55, 1.9, 1.2]);       // the CEO desk
    add(22.5, 29.5, 0, 0.9, 0.2, 0.8, c("o-wood"), c("o-desk")); under.push([26, 0.6, 7.6, 1.2]);       // the counter
    add(11, 19, 0.5, 1.15, 0.1, 0.14, c("o-leg"));                                  // the hall's plain board
    plan.desks.forEach((desk) => {
      const away = desk.row === 0 ? -1 : 1, x = desk.x, z = desk.desk, legs = z - away * 0.3, screen = z - away * 0.15, back = desk.seat + away * 0.2;
      add(x - 0.7, x + 0.7, 0.725, 0.775, z - 0.35, z + 0.35, c("o-desk"));
      add(x - 0.65, x + 0.65, 0, 0.72, legs - 0.025, legs + 0.025, c("o-leg"));
      add(x - 0.25, x + 0.25, 0.78, 1.1, screen - 0.02, screen + 0.02, c(desk.lit ? "o-screen" : "o-screen-off"));
      add(x - 0.225, x + 0.225, 0.41, 0.47, desk.seat - 0.225, desk.seat + 0.225, c("o-leg"));
      add(x - 0.225, x + 0.225, 0.44, 0.89, back - 0.025, back + 0.025, c("o-leg"));
      under.push([x, z, 1.7, 1], [x, desk.seat, 0.7, 0.7]);
    });
    plan.zones.forEach((zone) => {
      const X = zone.cell[0] * 10, Z = 8 + zone.cell[1] * 5;
      [X + 1, X + 9].forEach((x) => add(x - 0.05, x + 0.05, 0, 0.9, Z + 1.2, Z + 3.8, paint, cap));
    });
    const solid = new THREE.Mesh(merge(pieces), lambert({ vertexColors: true })), shade = shadows(under.length);
    under.forEach(([x, z, width, depth]) => lay(shade, x, z, width, depth));
    solid.rects = rects; shade.rects = [];
    return [solid, shade];
  }

  // ---- figures, by part (16.7): one instanced mesh for each kind of part, however many people there are ----
  function people(most) {
    const cap = () => new THREE.SphereGeometry(0.15, 8, 4, 0, Math.PI * 2, 0, Math.PI / 2), plain = (pieces) => merge(pieces.map((piece) => [piece, WHITE]));
    const WHITE = new THREE.Color(1, 1, 1), limb = (radius, length) => new THREE.CylinderGeometry(radius, radius, length, 8).translate(0, -length / 2, 0);
    const thigh = (x) => new THREE.CylinderGeometry(0.07, 0.07, 0.42, 8).rotateX(Math.PI / 2).translate(x, 0.5, 0.21);
    const shin = (x) => new THREE.CylinderGeometry(0.07, 0.07, 0.45, 8).translate(x, 0.275, 0.42), open = 70 * Math.PI / 180;
    const eye = (x) => new THREE.BoxGeometry(0.03, 0.03, 0.03).translate(x, 1.54, 0.135), lapel = (side) => new THREE.BoxGeometry(0.06, 0.3, 0.03).rotateZ(-0.3 * side).translate(0.105 * side, 1.2, 0.172);
    const shapes = {
      head: [new THREE.IcosahedronGeometry(0.14, 1).translate(0, 1.52, 0)],
      eyes: [eye(0.05), eye(-0.05)],
      hair0: [cap().translate(0, 1.52, 0)],
      hair1: [cap().translate(0, 1.52, 0), new THREE.BoxGeometry(0.26, 0.2, 0.06).translate(0, 1.45, -0.13)],
      hair2: [cap().rotateZ(0.3).translate(0, 1.52, 0)],
      torso: [new THREE.CylinderGeometry(0.17, 0.17, 0.55, 8).rotateY(Math.PI / 8).translate(0, 1.075, 0)],
      jacket: [new THREE.CylinderGeometry(0.2, 0.2, 0.58, 10, 1, true, open / 2, Math.PI * 2 - open).translate(0, 1.075, 0), lapel(1), lapel(-1), new THREE.BoxGeometry(0.44, 0.04, 0.3).translate(0, 1.355, -0.01)],
      arm: [limb(0.05, 0.5)], sleeve: [limb(0.058, 0.5)], leg: [limb(0.07, 0.8)], sitting: [thigh(0.085), thigh(-0.085), shin(0.085), shin(-0.085)],
    };
    EMBLEMS.forEach((emblem, n) => { shapes["emblem" + n] = emblem().map((piece) => piece.translate(0, 1.17, 0.1605)); });
    const twice = ["arm", "sleeve", "leg"], parts = {};
    Object.entries(shapes).forEach(([name, pieces]) => {
      const mesh = new THREE.InstancedMesh(plain(pieces), lambert(), most * (twice.includes(name) ? 2 : 1));
      mesh.frustumCulled = false; mesh.count = 0; mesh.setColorAt(0, WHITE); parts[name] = mesh;
    });
    const shade = shadows(most);
    const put = (name, holder, tint) => { const mesh = parts[name]; mesh.setMatrixAt(mesh.count, holder.matrixWorld); mesh.setColorAt(mesh.count, colors[tint].three); mesh.count += 1; };
    return {
      meshes: [...Object.values(parts), shade],
      write(figures) {
        Object.values(parts).forEach((mesh) => { mesh.count = 0; }); shade.count = 0;
        figures.forEach((figure) => {
          const [hair, { dept, manager }] = JSON.parse(figure.look), shirt = "dept-" + dept, arm = manager ? "sleeve" : "arm", sleeve = manager ? "jacket" : shirt;
          figure.group.updateMatrixWorld(true);
          put("head", figure.upper, "muted"); put("eyes", figure.upper, "text"); put("torso", figure.upper, shirt); put("emblem" + dept, figure.upper, "emblem");
          if (hair < 3) { put("hair" + hair, figure.upper, "text"); }
          if (manager) { put("jacket", figure.upper, "jacket"); }
          put(arm, figure.armL, sleeve); put(arm, figure.armR, sleeve);
          if (figure.sitting.visible) { put("sitting", figure.group, "muted"); } else { put("leg", figure.legL, "muted"); put("leg", figure.legR, "muted"); }
          lay(shade, figure.x, figure.z, 0.7, 0.7);
        });
        [...Object.values(parts), shade].forEach((mesh) => { mesh.instanceMatrix.needsUpdate = true; if (mesh.instanceColor) { mesh.instanceColor.needsUpdate = true; } });
      },
    };
  }

  return {
    ground, furniture, people,
    signs: { back: "o-sign", ink: "o-sign-text", corner: 18 },
    // The view from above (16.8): a longer lens from further away, a lower angle, and on a wide screen turned 20 degrees off the plan's axis.
    above: (upright) => ({ fov: 30, pitch: (upright ? -58 : -45) * Math.PI / 180, yaws: upright ? [Math.PI / 2, 0] : [-20 * Math.PI / 180] }),
  };
}
