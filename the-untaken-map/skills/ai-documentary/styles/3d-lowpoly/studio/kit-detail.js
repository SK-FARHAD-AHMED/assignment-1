/* 3D Low-Poly detail pack — rich low-poly sets, 1915 soldiers and effects.
   Loads after kit.js and adds PLK.detail. Everything is a pure function of time.
   Copyright (c) 2026 Pixel Lessons. See LICENSE at the plugin root. */
(function () {
  const K = window.PLK, T = K.THREE, { mat, mesh, box, cyl, rng, clamp, smooth, lerp } = K;

  // ---------- noise ----------
  function noise2(seed = 1) {
    const h = (x, y) => { let n = (x * 374761393 + y * 668265263 + seed * 982451653) | 0; n = (n ^ (n >>> 13)) * 1274126177 | 0; return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
    const v = (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), w = yf * yf * (3 - 2 * yf);
      return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), w); };
    return (x, y, oct = 4) => { let a = 0, f = 1, amp = 1, n = 0; for (let i = 0; i < oct; i++) { a += v(x * f, y * f) * amp; n += amp; f *= 2.03; amp *= .5; } return a / n; };
  }

  /** Faceted terrain. height(x, z) gives y; colour(x, z, y, slope, r) gives a hex colour per face. */
  function terrain({ w = 160, d = 120, seg = 1.2, cx = 0, cz = 0, height, colour }) {
    const g = new T.PlaneGeometry(w, d, Math.round(w / seg), Math.round(d / seg)).toNonIndexed(); g.rotateX(-Math.PI / 2);
    const p = g.attributes.position, r = rng(7), col = new Float32Array(p.count * 3), c = new T.Color();
    for (let i = 0; i < p.count; i++) { const x = p.getX(i) + cx, z = p.getZ(i) + cz; p.setXYZ(i, x, height(x, z), z); }
    for (let i = 0; i < p.count; i += 3) {
      const a = new T.Vector3().fromBufferAttribute(p, i), b = new T.Vector3().fromBufferAttribute(p, i + 1), e = new T.Vector3().fromBufferAttribute(p, i + 2);
      const n = new T.Vector3().crossVectors(b.clone().sub(a), e.clone().sub(a)).normalize();
      c.set(colour((a.x + b.x + e.x) / 3, (a.z + b.z + e.z) / 3, (a.y + b.y + e.y) / 3, 1 - Math.abs(n.y), r));
      for (let j = 0; j < 3; j++) c.toArray(col, (i + j) * 3);
    }
    g.setAttribute('color', new T.BufferAttribute(col, 3)); g.computeVertexNormals();
    const m = new T.Mesh(g, new T.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: .95 })); m.receiveShadow = true; m.castShadow = true; return m;
  }

  /** Scattered rocks on a height field. */
  function rocks(n, area, height, { seed = 3, colors = [0x8d8170, 0xa29581, 0x776c5d], size = [.25, 1.1], avoid } = {}) {
    const g = new T.Group(), r = rng(seed);
    for (let i = 0; i < n; i++) {
      const x = lerp(area[0], area[1], r()), z = lerp(area[2], area[3], r()); if (avoid && avoid(x, z)) continue;
      const s = lerp(size[0], size[1], r() * r()), m = mesh(new T.DodecahedronGeometry(s, 0), mat(colors[i % colors.length]), x, height(x, z) + s * .25, z);
      m.scale.set(1 + r() * .6, .55 + r() * .4, 1 + r() * .5); m.rotation.set(r() * 3, r() * 3, r() * 3); g.add(m);
    }
    return g;
  }

  /** Low scrub bushes: clusters of faceted balls, in dry olive and khaki tones. One merged mesh per colour keeps it fast. */
  function scrub(n, area, height, { seed = 5, colors = [0x5d6236, 0x6f6b3c, 0x4c5530, 0x7a7244], size = [.18, .55], avoid } = {}) {
    const r = rng(seed), buckets = colors.map(() => []);
    for (let i = 0; i < n; i++) {
      const x = lerp(area[0], area[1], r()), z = lerp(area[2], area[3], r()); if (avoid && avoid(x, z)) continue;
      const y = height(x, z), k = 2 + Math.floor(r() * 4), s0 = lerp(size[0], size[1], r());
      for (let j = 0; j < k; j++) {
        const s = s0 * (.55 + r() * .6), geo = new T.IcosahedronGeometry(s, 0);
        geo.scale(1.15, .8, 1.1); geo.translate(x + (r() - .5) * s0 * 1.6, y + s * .55, z + (r() - .5) * s0 * 1.6);
        buckets[Math.floor(r() * colors.length)].push(geo);
      }
    }
    const g = new T.Group();
    buckets.forEach((list, i) => { if (!list.length) return; const m = mesh(mergeGeos(list), mat(colors[i])); g.add(m); });
    return g;
  }
  function mergeGeos(list) {
    let n = 0; list.forEach(g => { g = g.index ? g.toNonIndexed() : g; n += g.attributes.position.count; });
    const pos = new Float32Array(n * 3); let o = 0;
    list.forEach(g => { const ng = g.index ? g.toNonIndexed() : g; pos.set(ng.attributes.position.array, o); o += ng.attributes.position.array.length; });
    const m = new T.BufferGeometry(); m.setAttribute('position', new T.BufferAttribute(pos, 3)); m.computeVertexNormals(); return m;
  }

  /** Faceted sea with slow waves. Call .update(t). */
  function sea({ w = 400, d = 300, y = 0, cx = 0, cz = 0, color = 0x40607a, seg = 4 } = {}) {
    const g = new T.PlaneGeometry(w, d, Math.round(w / seg), Math.round(d / seg)); g.rotateX(-Math.PI / 2);
    const base = g.attributes.position.array.slice();
    const m = new T.Mesh(g, new T.MeshStandardMaterial({ color, flatShading: true, roughness: .35, metalness: .15 })); m.position.set(cx, y, cz); m.receiveShadow = true;
    m.update = t => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = base[i * 3], z = base[i * 3 + 2];
      p.setY(i, Math.sin(x * .09 + t * .6) * .35 + Math.sin(z * .13 - t * .45 + x * .03) * .3); } p.needsUpdate = true; g.computeVertexNormals(); };
    m.update(0); return m;
  }

  /** Big soft sun disc for the sky (does not write depth, so light rays can pass). */
  function sunDisc(pos, { r = 9, color = 0xfff0c8, halo = 0xffb070 } = {}) {
    const g = new T.Group(); g.position.copy(pos);
    const mk = (rad, c, op) => { const m = new T.Mesh(new T.CircleGeometry(rad, 24), new T.MeshBasicMaterial({ color: c, transparent: true, opacity: op, fog: false, depthWrite: false })); return m; };
    g.add(mk(r * 3.2, halo, .12), mk(r * 1.8, halo, .22), mk(r, color, 1)); g.children.forEach((m, i) => m.position.z = i * .5); g.renderOrder = -1;
    g.update = cam => g.lookAt(cam.position); return g;
  }

  /** Smoke plume of faceted puffs that rise, grow and fade. Call .update(t). */
  function smoke(x, y, z, { seed = 11, puffs = 14, color = 0x8a8278, rise = .45, spread = 1.2, size = 1.4, wind = [.35, 0, .1], life = 7 } = {}) {
    const g = new T.Group(), r = rng(seed), list = [];
    for (let i = 0; i < puffs; i++) {
      const m = new T.Mesh(new T.IcosahedronGeometry(size * (.6 + r() * .6), 1), new T.MeshStandardMaterial({ color, flatShading: true, roughness: 1, transparent: true, opacity: .5, depthWrite: false }));
      m.userData = { o: r() * life, dx: (r() - .5) * spread, dz: (r() - .5) * spread, rot: r() * 3 }; list.push(m); g.add(m);
    }
    g.position.set(x, y, z);
    g.update = t => list.forEach(m => { const u = m.userData, a = ((t + u.o) % life) / life;
      m.position.set(u.dx + wind[0] * a * life, a * rise * life, u.dz + wind[2] * a * life); m.scale.setScalar(.5 + a * 1.8); m.rotation.set(u.rot + a, u.rot * 2, a * .5);
      m.material.opacity = .34 * smooth(a / .12) * (1 - smooth((a - .45) / .55)); });
    g.update(0); return g;
  }

  /** Dust kicked up by footsteps. events: [{ t, x, y, z }]. Call .update(t). */
  function dust(events, { color = 0xb59a72, seed = 13 } = {}) {
    const g = new T.Group(), r = rng(seed), list = [];
    events.forEach(e => { for (let j = 0; j < 3; j++) {
      const m = new T.Mesh(new T.IcosahedronGeometry(.13 + r() * .1, 0), new T.MeshStandardMaterial({ color, flatShading: true, roughness: 1, transparent: true, opacity: 0, depthWrite: false }));
      m.userData = { e, dx: (r() - .5) * .5, dz: (r() - .5) * .5, up: .25 + r() * .3 }; list.push(m); g.add(m); } });
    g.update = t => list.forEach(m => { const u = m.userData, a = (t - u.e.t) / .9; m.visible = a > 0 && a < 1; if (!m.visible) return;
      m.position.set(u.e.x + u.dx * a, u.e.y + .05 + u.up * smooth(a), u.e.z + u.dz * a); m.scale.setScalar(.6 + a * 2.2); m.material.opacity = .55 * (1 - a); });
    return g;
  }

  // ---------- 1915 infantryman ----------
  const KHAKI = 0xa08e62, KHAKI_D = 0x857552, PUTTEE = 0x6d5f42, LEATHER = 0x5a3e25, WEB = 0x9b8c64, BOOT = 0x2c221b, WOOD = 0x6b4426, STEEL = 0x4a4d52;

  /** Short Magazine Lee-Enfield with bayonet, ~1.55 m, along +z, grip at origin. */
  function rifle({ bayonet = true } = {}) {
    const g = new T.Group();
    const butt = box(.05, .13, .34, WOOD, 0, -.03, -.3); butt.rotation.x = .12; g.add(butt);
    g.add(box(.045, .06, .12, WOOD, 0, 0, -.08));                        // wrist
    g.add(box(.05, .07, .62, WOOD, 0, .01, .3));                         // fore-end
    g.add(box(.035, .03, .4, WOOD, 0, .055, .36));                       // hand guard
    const barrel = cyl(.012, .012, .7, STEEL, 0, .045, .5, 6); barrel.rotation.x = Math.PI / 2; g.add(barrel);
    g.add(box(.04, .1, .09, STEEL, 0, -.07, .04));                       // magazine
    const bolt = cyl(.012, .012, .09, STEEL, .05, .05, -.02, 6); bolt.rotation.z = Math.PI / 2; g.add(bolt);
    g.add(box(.012, .04, .02, STEEL, 0, .07, .84));                      // nose cap
    if (bayonet) { const b = box(.008, .03, .43, 0xb7bcc2, 0, .03, 1.07, { metalness: .6, roughness: .35 }); g.add(b);
      const tip = mesh(new T.ConeGeometry(.018, .07, 4), mat(0xb7bcc2, { metalness: .6, roughness: .35 }), 0, .03, 1.31); tip.rotation.x = Math.PI / 2; g.add(tip); }
    g.add(box(.008, .012, .7, LEATHER, 0, -.07, .25));                   // sling
    return g;
  }

  /** Gurkha rifleman, 1915 Gallipoli kit: slouch hat, khaki drill, shorts, puttees, webbing, kukri. About 1.7 m, facing +z.
      Parts on .parts: hip, thighL/R, shinL/R (knee pivots), uArmL/R, fArmL/R (elbow pivots), torso, head, rifle. */
  function gurkha({ seed = 1, skin = 0x9a6a45, moustache = true, hatTilt = 0 } = {}) {
    const r = rng(seed), g = new T.Group(), p = {};
    p.hip = new T.Group(); p.hip.position.y = .86; g.add(p.hip);
    const leg = side => {
      const th = new T.Group(); th.position.set(side * .11, 0, 0); p.hip.add(th);
      th.add(cyl(.105, .095, .28, KHAKI, 0, -.13, 0, 8));               // shorts
      th.add(cyl(.068, .062, .16, skin, 0, -.34, 0, 7));                 // bare knee
      const sh = new T.Group(); sh.position.y = -.42; th.add(sh);
      sh.add(cyl(.066, .055, .36, PUTTEE, 0, -.2, 0, 8));                // puttee
      for (let i = 0; i < 4; i++) { const b = cyl(.068 - i * .003, .064 - i * .003, .025, KHAKI_D, 0, -.06 - i * .085, 0, 8); b.rotation.z = .12 * (i % 2 ? 1 : -1); sh.add(b); }
      sh.add(box(.12, .09, .25, BOOT, 0, -.42, .05));                    // ammunition boot
      sh.add(box(.125, .03, .27, 0x1c1612, 0, -.465, .05));              // sole
      return [th, sh];
    };
    [p.thighL, p.shinL] = leg(-1); [p.thighR, p.shinR] = leg(1);
    p.torso = new T.Group(); p.hip.add(p.torso);
    p.torso.add(box(.44, .56, .26, KHAKI, 0, .3, 0));                    // drill tunic
    p.torso.add(box(.46, .13, .28, KHAKI, 0, .02, 0));                   // skirt of tunic
    [-.11, .11].forEach(x => { p.torso.add(box(.13, .12, .02, KHAKI_D, x, .42, .135)); p.torso.add(box(.13, .035, .025, KHAKI_D, x, .48, .14)); });
    p.torso.add(box(.2, .06, .26, KHAKI_D, 0, .6, -.01));                // collar
    p.torso.add(box(.47, .065, .29, WEB, 0, .08, 0));                    // web belt
    p.torso.add(box(.05, .05, .02, 0x8d7a3e, 0, .08, .15, { metalness: .5 }));   // buckle
    [-.17, -.07, .07, .17].forEach(x => p.torso.add(box(.085, .1, .07, WEB, x, .1, .16)));  // ammunition pouches
    [-1, 1].forEach(sx => { const s = box(.055, .7, .02, WEB, sx * .08, .36, .14); s.rotation.z = sx * .32; p.torso.add(s);   // braces front
      const b2 = box(.055, .6, .02, WEB, sx * .1, .36, -.14); b2.rotation.z = -sx * .2; p.torso.add(b2); });
    p.torso.add(box(.3, .26, .1, KHAKI_D, 0, .3, -.18));                 // haversack / pack
    p.torso.add(box(.3, .05, .11, WEB, 0, .45, -.18));
    const bottle = cyl(.065, .065, .17, 0x5b6447, -.25, .02, -.02, 8); p.torso.add(bottle);
    const kuk = new T.Group(); kuk.position.set(.15, .06, -.17); kuk.rotation.set(0, 0, -.5); p.torso.add(kuk);   // kukri at the back of the belt
    [[0, 0, 0], [.07, -.03, -.25], [.15, -.09, -.5]].forEach(([x, y, a]) => { const s = box(.1, .045, .06, 0x1d1915, x, y, 0); s.rotation.z = a; kuk.add(s); });
    kuk.add(box(.1, .035, .035, WOOD, -.1, .02, 0));
    p.torso.add(cyl(.06, .07, .08, skin, 0, .64, 0, 8));                  // neck
    p.head = new T.Group(); p.head.position.set(0, .78, .01); p.torso.add(p.head);
    const hd = mesh(new T.IcosahedronGeometry(.13, 1), mat(skin), 0, 0, 0); hd.scale.set(.92, 1.08, 1); p.head.add(hd);
    const ink = new T.MeshBasicMaterial({ color: 0x15100c });
    [-.045, .045].forEach(x => { const e = new T.Mesh(new T.BoxGeometry(.03, .016, .01), ink); e.position.set(x, .02, .118); p.head.add(e);
      const br = new T.Mesh(new T.BoxGeometry(.04, .01, .01), ink); br.position.set(x, .05, .118); br.rotation.z = x > 0 ? -.15 : .15; p.head.add(br); });
    p.head.add(box(.03, .04, .03, skin, 0, -.01, .13));                  // nose
    if (moustache) { const mo = new T.Mesh(new T.BoxGeometry(.075, .015, .012), ink); mo.position.set(0, -.045, .121); p.head.add(mo); }
    const hat = new T.Group(); hat.position.set(0, .085, 0); hat.rotation.set(-.08, 0, hatTilt); p.head.add(hat);
    hat.add(cyl(.27, .27, .018, 0x7a6743, 0, 0, 0, 16));                 // brim
    const crown = cyl(.12, .14, .15, 0x7a6743, 0, .08, 0, 10); crown.scale.set(1, 1, .9); hat.add(crown);
    hat.add(cyl(.142, .142, .04, 0x5f5034, 0, .03, 0, 10));              // puggaree band
    hat.add(box(.08, .03, .2, 0x6c5b3b, 0, .16, 0));                     // crown pinch
    hat.add(box(.01, .2, .01, LEATHER, .12, -.1, .03));                  // chin strap
    const arm = side => {
      const ua = new T.Group(); ua.position.set(side * .27, .52, 0); p.torso.add(ua);
      ua.add(cyl(.065, .058, .27, KHAKI, 0, -.13, 0, 7));                 // sleeve rolled to the elbow
      ua.add(cyl(.066, .066, .04, KHAKI_D, 0, -.26, 0, 7));
      const fa = new T.Group(); fa.position.y = -.28; ua.add(fa);
      fa.add(cyl(.048, .04, .24, skin, 0, -.12, 0, 7));
      fa.add(mesh(new T.IcosahedronGeometry(.052, 0), mat(skin), 0, -.27, 0));
      return [ua, fa];
    };
    [p.uArmL, p.fArmL] = arm(-1); [p.uArmR, p.fArmR] = arm(1);
    p.rifle = rifle(); p.torso.add(p.rifle);
    g.parts = p; g.seed = r(); return g;
  }

  /** Uphill charge, rifle held across the body at the port. phase = t * 10 or so. lean: forward lean in radians. */
  function charge(s, phase, { lean = .38, stride = .8 } = {}) {
    const p = s.parts, a = Math.sin(phase), b = Math.sin(phase + Math.PI);
    p.thighL.rotation.x = -a * stride - .25; p.thighR.rotation.x = -b * stride - .25;
    p.shinL.rotation.x = .25 + Math.max(0, Math.sin(phase - 1.2)) * 1.25;
    p.shinR.rotation.x = .25 + Math.max(0, Math.sin(phase - 1.2 + Math.PI)) * 1.25;
    p.hip.position.y = .82 + Math.abs(Math.cos(phase)) * .06;
    p.torso.rotation.x = lean + Math.sin(phase * 2) * .03; p.torso.rotation.y = Math.sin(phase) * .07;
    // port arms: rifle diagonal across the chest, both hands on it (arms solved with two-bone IK)
    const grip = new T.Vector3(.17, .1, .2), dir = new T.Vector3(-.55, .62, .52).normalize();
    p.rifle.position.copy(grip); p.rifle.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), dir);
    reach(p.uArmR, p.fArmR, grip.clone().add(new T.Vector3(0, -.03, 0)), new T.Vector3(1, -.6, -.6));
    reach(p.uArmL, p.fArmL, grip.clone().addScaledVector(dir, .44), new T.Vector3(-1, -.7, -.2));
    p.head.rotation.x = -lean * .7;
  }

  /** Two-bone arm IK in the parent's space. Upper and fore arm hang along -y; pole: where the elbow should point. */
  const DOWN = new T.Vector3(0, -1, 0);
  function reach(ua, fa, target, pole, a = .28, b = .3) {
    const S = ua.position, v = target.clone().sub(S), d = Math.min(v.length(), a + b - .005), dir = v.normalize();
    const alpha = Math.acos(K.clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1));
    const n = new T.Vector3().crossVectors(dir, pole).normalize();
    const u = dir.clone().applyAxisAngle(n, -alpha);
    ua.quaternion.setFromUnitVectors(DOWN, u);
    const E = S.clone().addScaledVector(u, a), f = target.clone().sub(E).normalize().applyQuaternion(ua.quaternion.clone().invert());
    fa.quaternion.setFromUnitVectors(DOWN, f);
  }

  K.detail = { noise2, terrain, rocks, scrub, sea, sunDisc, smoke, dust, rifle, gurkha, charge, reach, mergeGeos };
})();
