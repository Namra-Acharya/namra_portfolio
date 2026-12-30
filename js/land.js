/* The lab landscape in real time: the same surface and the same rolling equations as the Blender film. */
const Land = (() => {
  const WELLS = [[1.35, -.35, 1.2, 1.3], [-2, .75, .62, .8], [-.7, -2.7, -.3, .9], [.2, 2.1, -.5, 1], [3.9, 1.8, -.45, 1.3], [-3.8, -1.5, -.35, 1.2]], BEST = [1.19, -.37], G = 6.2;
  const loss = (x, y) => WELLS.reduce((z, [a, b, d, s]) => z - d * Math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * s * s)), .045 * (x * x + y * y));
  const grad = (x, y) => { let gx = .09 * x, gy = .09 * y; for (const [a, b, d, s] of WELLS) { const k = d * Math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * s * s)) / (s * s); gx += k * (x - a); gy += k * (y - b); } return [gx, gy]; };
  let T, box, ren, steel, scene, cam, ground, ready, on = false, balls = [], mu = 1, yaw = 0, goal = 0, down = null, say = () => {}, was = '', seed = 7, dirty = true;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

  const lib = () => new Promise((ok, no) => { if (window.THREE) return ok(); const s = document.createElement('script'); s.src = 'js/vendor/three.min.js'; s.onload = ok; s.onerror = no; document.head.append(s); });
  const C = c => new T.Color(c).convertSRGBToLinear();
  const studio = sky => {   // soft boxes for the lacquer and steel to reflect
    const s = new T.Scene(), add = (c, k, w, h, p) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: C(c).multiplyScalar(k), side: 2 })); m.position.set(...p); m.lookAt(0, 0, 0); s.add(m); };
    s.add(new T.Mesh(new T.SphereGeometry(40, 32, 16), new T.MeshBasicMaterial({ color: C(sky), side: 1 })));
    add('#fff1ec', 9, 6, 6, [8, 12, 8]); add('#ffc9bb', 6, 1.6, 12, [13, -1, 4.5]); add('#ffe9e4', 3, 4, 4, [-7, -4, 12]); add('#ffffff', 5, 10, 1.4, [-3, 14, 5]);
    const p = new T.PMREMGenerator(ren), t = p.fromScene(s, .02).texture; p.dispose(); return t;
  };
  const build = async el => {
    box = el; await lib(); T = window.THREE; ren = new T.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); ren.outputEncoding = T.sRGBEncoding; ren.toneMapping = T.ACESFilmicToneMapping; ren.toneMappingExposure = .95;
    ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; ren.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); el.append(ren.domElement);
    scene = new T.Scene(); scene.background = C('#4d0a18'); scene.environment = studio('#4a1520'); steel = studio('#c4b3b2'); cam = new T.PerspectiveCamera(36, 1, .1, 60); cam.up.set(0, 0, 1);
    const sun = new T.DirectionalLight(C('#fff0ea'), 1.25); sun.position.set(6, 8, 10); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 1, far: 30 }); sun.shadow.radius = 5; sun.shadow.bias = -.0006; sun.shadow.normalBias = .03; scene.add(sun);
    const g = new T.PlaneGeometry(22, 22, 300, 300), P = g.attributes.position, N = g.attributes.normal, v = new T.Vector3();
    for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), [a, b] = grad(x, y); P.setZ(i, loss(x, y)); v.set(-a, -b, 1).normalize(); N.setXYZ(i, v.x, v.y, v.z); }
    const m = new T.MeshPhysicalMaterial({ color: C('#6d1224'), roughness: .46, clearcoat: .6, clearcoatRoughness: .12, envMapIntensity: .42 }); m.extensions = { derivatives: true };
    m.onBeforeCompile = s => {   // silver inlay every 0.12 of height
      s.vertexShader = 'varying float vH;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvH = position.z;');
      s.fragmentShader = 'varying float vH;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\nfloat q = vH / .12, w = fwidth(q); float line = (1. - smoothstep(.7, 1.7, abs(fract(q - .5) - .5) / w)) * (1. - smoothstep(.22, .6, w)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.80, .52, .45), line);');
    };
    ground = new T.Mesh(g, m); ground.receiveShadow = true; scene.add(ground);
    const ray = new T.Raycaster(), at = new T.Vector2(), hit = e => { const r = box.getBoundingClientRect(); at.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(at, cam); return ray.intersectObject(ground)[0]; };
    el.onpointerdown = e => { down = [e.clientX, e.clientY, goal, false]; el.setPointerCapture(e.pointerId); };
    el.onpointermove = e => { if (!down) return; const dx = e.clientX - down[0]; if (Math.hypot(dx, e.clientY - down[1]) > 7) down[3] = true; if (down[3]) goal = Math.max(-.7, Math.min(.7, down[2] - dx / box.clientWidth * 1.8)); };
    el.onpointerup = e => { if (down && !down[3]) { const h = hit(e); if (h) drop(h.point.x, h.point.y); } down = null; }; el.onpointercancel = () => down = null;
    new ResizeObserver(size).observe(el); size(); el.classList.add('live');
  };
  const size = () => { if (!ren || !box.clientWidth) return; const w = box.clientWidth, h = box.clientHeight; ren.setSize(w, h); cam.aspect = w / h; cam.fov = w / h < 1 ? 50 : 36; w < 860 ? cam.setViewOffset(w, h, 0, h * .17, w, h) : cam.clearViewOffset(); cam.updateProjectionMatrix(); dirty = true; };

  const geo = {}, mats = {};
  function drop(x, y, z = 2.6) {
    if (!T || Math.hypot(x, y) > 9) return; const r = [.17, .22, .27][rnd() * 3 | 0], coral = balls.length % 3 === 0;
    mats.a ||= new T.MeshPhysicalMaterial({ color: C('#e8361f'), roughness: .3, clearcoat: 1, clearcoatRoughness: .04, envMapIntensity: .8 }); mats.b ||= new T.MeshStandardMaterial({ color: C('#e9e4e5'), metalness: 1, roughness: .05, envMap: steel, envMapIntensity: 1 });
    const o = new T.Mesh(geo[r] ||= new T.SphereGeometry(r, 48, 32), coral ? mats.a : mats.b); o.castShadow = true; scene.add(o); balls.push({ o, r, m: r ** 3, p: [x, y, loss(x, y) + z], v: [0, 0, 0], air: true, still: 0 });
    if (balls.length > 60) scene.remove(balls.shift().o); dirty = true;
  }
  const n3 = new Array(3);
  function move(b, dt) {   // in the air: fall and bounce. On the ground: 5/7 of gravity along the slope, less rolling drag
    const [gx, gy] = grad(b.p[0], b.p[1]), k = 1 + gx * gx + gy * gy, s = Math.sqrt(k); n3[0] = -gx / s; n3[1] = -gy / s; n3[2] = 1 / s;
    if (b.air) {
      b.v[2] -= G * 1.5 * dt; for (let i = 0; i < 3; i++) b.p[i] += b.v[i] * dt;
      const gap = (b.p[2] - loss(b.p[0], b.p[1])) / s - b.r; if (gap > 0) return; for (let i = 0; i < 3; i++) b.p[i] -= n3[i] * gap;
      const vn = b.v[0] * n3[0] + b.v[1] * n3[1] + b.v[2] * n3[2]; if (vn < 0) { const e = vn < -.7 ? 1.32 : 1; for (let i = 0; i < 3; i++) b.v[i] -= n3[i] * vn * e; if (e === 1) b.air = false; }
      return;
    }
    let x = b.p[0] - n3[0] * b.r, y = b.p[1] - n3[1] * b.r; b.v[0] += (-G * 5 / 7 * gx / k - mu * b.v[0]) * dt; b.v[1] += (-G * 5 / 7 * gy / k - mu * b.v[1]) * dt; const dx = b.v[0] * dt, dy = b.v[1] * dt; x += dx; y += dy;
    const [hx, hy] = grad(x, y), q = Math.sqrt(1 + hx * hx + hy * hy); b.p[0] = x - hx / q * b.r; b.p[1] = y - hy / q * b.r; b.p[2] = loss(x, y) + b.r / q;
    const d = Math.hypot(dx, dy); if (d > 1e-7) b.o.quaternion.premultiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(-dy, dx, 0).divideScalar(d), d / b.r));
  }
  function bump() { for (let i = 0; i < balls.length; i++) for (let j = 0; j < i; j++) {
    const a = balls[i], b = balls[j], d = [0, 1, 2].map(k => a.p[k] - b.p[k]), l = Math.hypot(...d) || 1e-6, over = a.r + b.r - l; if (over <= 0) continue;
    const u = d.map(k => k / l), M = a.m + b.m, rel = u.reduce((s, k, i) => s + k * (a.v[i] - b.v[i]), 0);
    for (let k = 0; k < 3; k++) { a.p[k] += u[k] * over * b.m / M; b.p[k] -= u[k] * over * a.m / M; if (rel < 0) { a.v[k] -= u[k] * rel * 1.5 * b.m / M; b.v[k] += u[k] * rel * 1.5 * a.m / M; } }
  } }
  function step(dt) {
    if (!on || !ren) return; const moving = balls.some(b => b.air || Math.hypot(b.v[0], b.v[1]) > .012) || Math.abs(goal - yaw) > .001; if (!moving && !dirty) return; dirty = false;
    for (let k = 0; k < 6; k++) { balls.forEach(b => move(b, dt / 6)); bump(); } balls.forEach(b => b.o.position.set(...b.p));
    yaw += (goal - yaw) * .12; const tall = cam.aspect < 1, c = tall ? [.6, -.2, -.6] : [-.9, .35, -.6], R = tall ? 11.5 : 10.4, H = tall ? 7.6 : 5.9; cam.position.set(c[0] + R * Math.sin(yaw) , c[1] - R * Math.cos(yaw), c[2] + H); cam.lookAt(...c); ren.render(scene, cam);
    const n = balls.length, w = balls.filter(b => !b.air && Math.hypot(b.p[0] - BEST[0], b.p[1] - BEST[1]) < .85).length, s = n ? `${w} of ${n} ${n === 1 ? 'ball is' : 'balls are'} in the deepest valley.` : ''; if (s !== was) say(was = s);
  }
  return {
    async open(el, tell) { on = true; say = tell; ready ||= build(el); try { await ready; } catch (e) { tell('This browser can’t show the live 3D view, so here is a still from Blender.'); return; } dirty = true; if (!balls.length) [[3.7, -2.7], [-3, 2.2], [2.2, 3.1], [-1.2, -2.2], [-2.7, -.2]].forEach((p, i) => setTimeout(() => on && drop(...p), i * 260)); },
    shut() { on = false; }, step, drop, set mu(v) { mu = v; dirty = true; },
    rain() { for (let i = 0; i < 20; i++) setTimeout(() => on && drop(-4.4 + 9.2 * rnd(), -3 + 6.4 * rnd(), 2 + rnd() * 1.6), i * 70); },
    clear() { balls.forEach(b => scene.remove(b.o)); balls = []; dirty = true; was = ''; say('Click the landscape to drop a ball.'); }
  };
})();
