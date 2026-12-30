/* Pages, transitions and the working models. Everything here is written out in full, no libraries. */
{
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const rng = s => () => { s |= 0; s = s + 0x6d2b79f5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const gauss = r => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.28318 * r());
  const inr = n => '₹' + Math.round(n).toLocaleString('en-IN');
  const seg = (box, items, pick, start = 0) => {
    box.innerHTML = items.map((t, i) => `<button aria-pressed="${i === start}">${t}</button>`).join('');
    const set = i => { $$('button', box).forEach((b, k) => b.setAttribute('aria-pressed', k === i)); pick(i); }; $$('button', box).forEach((b, i) => b.onclick = () => set(i)); return set;
  };
  const CORAL = '#ff4f38', STEEL = '#d9d4d5', IVORY = '#f3ebe7', INK = '#24090f';

  /* ---------- pages ---------- */
  const NAME = { churn: 'Customer churn prediction', recomind: 'RecoMind AI', eeg: 'Motor-imagery EEG', car: 'Car price prediction', pipeline: 'Automated ML pipeline', iris: 'IRIS desktop assistant', shankhya: 'Shankhya' };
  const WHAT = { churn: 'Which customers will leave, and when to call them', recomind: 'Three opinions blended into one list of films', eeg: 'Reading an imagined hand movement. In progress', car: 'What a used car should sell for', pipeline: 'From rough data to a tested model', iris: 'Does things on your computer, once you allow it', shankhya: '94 calculators in one web app' };
  const NEXT = { home: 'work', work: 'churn', churn: 'recomind', recomind: 'eeg', eeg: 'car', car: 'pipeline', pipeline: 'iris', iris: 'shankhya', shankhya: 'lab', lab: 'about', about: 'contact', resume: 'contact' }, LABEL = { work: 'All the work', lab: 'Lab', about: 'About me', contact: 'Write to me' }, PIC = { work: 'recomind', about: 'desk', contact: 'letter' };
  const stages = {}, enter = {}, leave = {}, scrolls = {}; let at = null;
  $$('.stage').forEach(el => { const s = 'loop' in el.dataset ? new Spin(el) : new Stage(el); stages[s.name] = s; });
  const link = (s, input) => { let v = null; s.ondrag = by => { if (v === null || Math.abs(v - input.value) > 1.5) v = +input.value; v = clamp(v + by * (input.max - input.min), +input.min, +input.max); input.value = v; input.dispatchEvent(new Event('input')); }; };

  const swap = to => {
    if (at) { scrolls[at] = scrollY; $$(`#p-${at} .stage`).forEach(e => stages[e.dataset.scene].shut()); leave[at]?.(); }
    $$('[data-page]').forEach(p => p.hidden = p.id !== 'p-' + to); const page = $('#p-' + to); at = to;
    document.body.dataset.at = to; document.body.dataset.tone = page.dataset.tone; $$('#nav a').forEach(a => { const on = a.hash === '#' + to || (a.hash === '#work' && to in NAME); on ? a.setAttribute('aria-current', a.hash === '#' + to ? 'page' : 'true') : a.removeAttribute('aria-current'); });
    document.title = to === 'home' ? 'Namra Acharya portfolio' : `${$('h1', page).textContent}, Namra Acharya`; $('#skip').hash = to;
    const n = NEXT[to], nx = $('#next'); nx.hidden = !n; if (n) { nx.hash = n; nx.dataset.to = n; $('span', nx).textContent = NAME[n] || LABEL[n]; $('img', nx).src = `assets/media/${PIC[n] || n}.webp`; }
    scrollTo({ top: back ? scrolls[to] || 0 : 0, behavior: 'instant' }); back = false;
    $$('.stage', page).forEach(e => stages[e.dataset.scene].open()); enter[to]?.(); canvases.forEach(v => v.c.closest('main') === page && (v.fit(), v.draw(v)));
  };
  const menu = o => { const b = $('#menu'); $('#nav').classList.toggle('open', o); b.setAttribute('aria-expanded', o); b.textContent = o ? 'Close' : 'Menu'; };
  let back = false, from = null, clicked = false; document.addEventListener('click', e => { if (e.target.closest?.('a[href^="#"]')) clicked = true; });
  const go = async () => {
    const to = $('#p-' + location.hash.slice(1)) ? location.hash.slice(1) : 'home', first = !at; back = !clicked; clicked = false; if (to === at) return; menu(false);
    if (first || calm.matches || !document.startViewTransition || document.hidden) { from = null; swap(to); if (!first) $('#p-' + to).focus({ preventScroll: true }); return; }
    const was = at, a = from || $(`#p-${was} .stage`); from = null; if (a) a.style.viewTransitionName = 'object'; let b;
    const t = document.startViewTransition(async () => {
      swap(to); if (a) a.style.viewTransitionName = ''; b = a && ($(`#p-${to} .stage`) || $(`#p-${to} a[href="#${was}"] .reel`)); if (b) b.style.viewTransitionName = 'object';
      const im = $(`#p-${to} .stage img`); if (im) await Promise.race([im.decode().catch(() => {}), new Promise(r => setTimeout(r, 350))]);
    });
    t.ready.catch(() => {}); t.finished.catch(() => {}).then(() => { if (b) b.style.viewTransitionName = ''; $('#p-' + to).focus({ preventScroll: true }); });
  };
  addEventListener('hashchange', go);
  $('#menu').onclick = () => menu(!$('#nav').classList.contains('open'));
  addEventListener('keydown', e => { if (e.key === 'Escape' && $('#nav').classList.contains('open')) { menu(false); $('#menu').focus(); } });
  $('#skip').onclick = e => { e.preventDefault(); $('#p-' + at).focus(); };

  /* ---------- tiles: twelve small frames each, moved by the pointer, or by scrolling on a phone ---------- */
  const tiles = []; const FR = 12, REST = { churn: .38, recomind: .5, eeg: .1, car: .4, pipeline: .4, iris: .25, shankhya: .75 };
  $$('[data-tiles]').forEach(box => {
    box.innerHTML = box.dataset.tiles.split(' ').map(k => `<a class="tile" href="#${k}"><span class="reel" data-k="${k}"></span><b>${NAME[k]}</b><span>${WHAT[k]}</span></a>`).join('');
    $$('.reel', box).forEach(el => {
      const t = { el, rest: REST[el.dataset.k], pos: 0, goal: 0, i: -1, on: false, over: false }; t.pos = t.goal = t.rest; tiles.push(t);
      el.parentNode.addEventListener('pointermove', e => { if (e.pointerType === 'touch') return; const r = el.getBoundingClientRect(); t.over = true; t.goal = clamp((e.clientX - r.left) / r.width); });
      el.parentNode.addEventListener('pointerleave', () => { t.over = false; t.goal = t.rest; }); el.parentNode.addEventListener('click', () => from = el);
    });
  });
  $('#next').addEventListener('click', () => from = $('#next img'));
  const seen = new IntersectionObserver(es => es.forEach(e => { const t = tiles.find(t => t.el === e.target); t.on = e.isIntersecting; if (t.on && !t.el.style.backgroundImage) t.el.style.backgroundImage = `url(assets/media/t-${t.el.dataset.k}.webp)`; }), { rootMargin: '300px' }); tiles.forEach(t => seen.observe(t.el));
  const touch = matchMedia('(hover: none)');
  const tileStep = () => tiles.forEach(t => {
    if (!t.on) return; if (touch.matches && !calm.matches) { const r = t.el.getBoundingClientRect(); t.goal = clamp(1.05 - (r.top + r.height / 2) / innerHeight); }
    t.pos += (t.goal - t.pos) * .16; const i = Math.round(clamp(t.pos) * (FR - 1)); if (i !== t.i) { t.i = i; t.el.style.backgroundPosition = `${i % 4 / 3 * 100}% ${(i >> 2) / 2 * 100}%`; }
  });

  /* ---------- 2D canvases ---------- */
  const canvases = [];
  const view = (c, draw, step) => {
    const x = c.getContext('2d'), h = +c.getAttribute('height'), v = { c, x, h, w: 0, draw, step, on: false }; c.style.height = h + 'px';
    v.fit = () => { const w = c.clientWidth; if (!w) return; const d = Math.min(devicePixelRatio || 1, 2); v.w = w; c.width = w * d; c.height = h * d; x.setTransform(d, 0, 0, d, 0, 0); }; v.at = e => { const r = c.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    canvases.push(v); new ResizeObserver(() => { if (c.clientWidth && c.clientWidth !== v.w) { v.fit(); v.draw(v); } }).observe(c); new IntersectionObserver(e => v.on = e[0].isIntersecting).observe(c); return v;
  };
  const text = (x, s, a, b, col, al = 'left') => { x.font = '500 13px Archivo,sans-serif'; x.fillStyle = col; x.textAlign = al; x.fillText(s, a, b); };
  const balls = {}; const ball = (x, a, b, r, kind) => {   // the same steel and coral as the models
    const k = kind + r; if (!balls[k]) { const c = balls[k] = document.createElement('canvas'), s = r * 6; c.width = c.height = s; const g = c.getContext('2d'), q = g.createRadialGradient(s * .37, s * .3, s * .02, s * .5, s * .5, s * .5), C = { coral: ['#ffd8d0', '#ff6a55', '#f0402a', '#8e1a10'], steel: ['#ffffff', '#dcd7d8', '#8f888a', '#3a3032'], rose: ['#f7dcd6', '#c98a83', '#a3605c', '#4f2525'], wine: ['#e6a9ab', '#8d2436', '#5a0f1f', '#22050b'], pearl: ['#ffffff', '#f7efeb', '#d9cbc6', '#8b7774'], ink: ['#a79a9c', '#4b3b3e', '#241417', '#0c0506'] }[kind]; [0, .28, .62, 1].forEach((p, i) => q.addColorStop(p, C[i])); g.fillStyle = q; g.beginPath(); g.arc(s / 2, s / 2, s / 2, 0, 7); g.fill(); }
    x.drawImage(balls[k], a - r, b - r, r * 2, r * 2); };
  const settle = v => { for (let i = 0; i < 600; i++) v.step(v); v.draw(v); };

  /* ---------- home film ---------- */
  {
    const f = $('#film'), tall = innerHeight > innerWidth * 1.05, n = tall ? 'film-tall' : 'film'; f.poster = `assets/media/${n}${calm.matches ? '-end' : ''}.webp`;
    const src = () => { if (!f.src) f.src = `assets/media/${n}.mp4`; }, play = () => { src(); f.currentTime = 0; f.play().catch(() => {}); };
    enter.home = () => { if (calm.matches) return; f.ended || f.currentTime > 0 ? play() : (src(), f.play().catch(() => {})); }; leave.home = () => f.pause(); $('#again').onclick = play;
  }

  /* ---------- churn: 100 pins, the same ones as in the render ---------- */
  {
    const P = [[0.25,0],[0.369,0],[0.462,0],[0.36,0],[0.223,0],[0.565,1],[0.558,1],[0.452,0],[0.608,1],[0.107,0],[0.221,0],[0.688,1],[0.475,0],[0.297,1],[0.277,0],[0.229,1],[0.613,1],[0.513,0],[0.328,0],[0.219,0],[0.383,0],[0.105,0],[0.32,0],[0.234,0],[0.167,0],[0.451,1],[0.535,0],[0.639,1],[0.139,0],[0.256,0],[0.897,1],[0.179,0],[0.205,0],[0.659,1],[0.258,0],[0.322,0],[0.271,0],[0.064,0],[0.354,0],[0.424,0],[0.13,0],[0.667,1],[0.502,1],[0.466,1],[0.225,0],[0.52,0],[0.03,0],[0.171,0],[0.14,0],[0.394,0],[0.442,0],[0.764,1],[0.313,0],[0.512,1],[0.285,0],[0.03,0],[0.68,1],[0.433,0],[0.122,0],[0.28,0],[0.224,0],[0.07,0],[0.317,0],[0.285,0],[0.166,0],[0.03,0],[0.274,0],[0.29,0],[0.348,0],[0.196,0],[0.333,0],[0.456,0],[0.545,1],[0.125,0],[0.121,0],[0.301,0],[0.97,1],[0.776,1],[0.252,0],[0.271,0],[0.484,0],[0.178,0],[0.054,0],[0.678,1],[0.033,0],[0.482,1],[0.059,0],[0.556,0],[0.848,1],[0.184,0],[0.288,0],[0.432,1],[0.697,1],[0.278,0],[0.359,0],[0.377,1],[0.174,0],[0.642,1],[0.409,0],[0.154,0]], LEFT = P.filter(p => p[1]).length, thr = $('#thr'), S = stages.churn, svg = $('#ch-svg');
    const count = t => { const f = P.filter(p => p[0] >= t), hit = f.filter(p => p[1]).length; return [hit, f.length - hit]; }; let best = .4;
    const curve = () => {
      const N = +$('#cost').value, W = svg.clientWidth, H = 340, pts = []; if (!W) return; svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.style.height = H + 'px';
      for (let t = 5; t <= 95; t++) { const [h, l] = count(t / 100); pts.push([t / 100, (LEFT - h) * N + l]); } const top = Math.max(...pts.map(p => p[1])), low = Math.min(...pts.map(p => p[1])); const good = pts.filter(p => p[1] === low); best = good[good.length >> 1][0];
      const X = t => 8 + (t - .05) / .9 * (W - 16), Y = c => 30 + (1 - c / top) * (H - 74), now = thr.value / 100, cn = pts[thr.value - 5][1], side = X(best) > 140 && (now >= best || X(best) > W - 140);
      svg.innerHTML = `<path d="M${pts.map(p => X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L')}L${X(.95)} ${H - 36}L${X(.05)} ${H - 36}Z" fill="${STEEL}" opacity=".14"/><path d="M${pts.map(p => X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L')}" fill="none" stroke="${STEEL}" stroke-width="3" stroke-linejoin="round"/><line x1="${X(now)}" x2="${X(now)}" y1="${Y(cn)}" y2="${H - 36}" stroke="${IVORY}" stroke-width="2"/><circle cx="${X(now)}" cy="${Y(cn)}" r="6" fill="${IVORY}"/><circle cx="${X(best)}" cy="${Y(low)}" r="10" fill="${CORAL}"/><text x="${X(best) + (side ? -18 : 18)}" y="${Y(low) + 26}" text-anchor="${side ? 'end' : 'start'}" fill="${IVORY}">Cheapest: ${best.toFixed(2)}</text><text x="8" y="${H - 10}" fill="${IVORY}">Call nearly everyone</text><text x="${W - 8}" y="${H - 10}" text-anchor="end" fill="${IVORY}">Call nearly no one</text>`;
      $('#cost-o').textContent = N; $('#ch-say').innerHTML = cn === low ? `The bar is at the cheapest point, at a cost of <b>${low}</b> wasted calls.` : `At ${now.toFixed(2)} you pay <b>${cn}</b> wasted calls’ worth. At ${best.toFixed(2)} you would pay <b>${low}</b>.`;
    };
    const run = () => { const t = thr.value / 100, [h, l] = count(t); $('#thr-o').textContent = t.toFixed(2); $('#ch-a').textContent = `${h} of ${LEFT}`; $('#ch-b').textContent = l; S.to((t - .05) / .9); curve(); };
    thr.oninput = run; $('#cost').oninput = curve; link(S, thr); new ResizeObserver(curve).observe(svg);
    $('#ch-set').onclick = () => { thr.value = Math.round(best * 100); run(); $('#p-churn .hero').scrollIntoView({ behavior: calm.matches ? 'auto' : 'smooth' }); };
    enter.churn = () => { S.to(1, true); setTimeout(run, calm.matches ? 0 : 500); }; run();
  }

  /* ---------- recommender: scores blended by weight, as in hybrid.py ---------- */
  {
    const o = $('#orb'), S = stages.recomind; o.oninput = () => S.to(o.value / 100); link(S, o); enter.recomind = () => { S.to(0, true); setTimeout(o.oninput, 350); };
    const M = [['Toy Story', .82, .55, .86], ['The Matrix', .95, .42, .92], ['Spirited Away', .58, .97, .7], ['Heat', .74, .68, .5], ['Forrest Gump', .4, .3, 1], ['Blade Runner', .66, .9, .62]], ol = $('#reco'), ids = ['w0', 'w1', 'w2'];
    ol.innerHTML = M.map(m => `<li><span>${m[0]}</span><div><i></i><i></i><i></i></div></li>`).join(''); const li = $$('li', ol);
    const run = () => {
      let w = ids.map(i => +$('#' + i).value), s = w[0] + w[1] + w[2]; if (!s) { w = [1, 1, 1]; s = 3; } w = w.map(a => a / s); ids.forEach((i, k) => $(`#${i}-o`).textContent = w[k].toFixed(2));
      const sc = M.map(m => m[1] * w[0] + m[2] * w[1] + m[3] * w[2]); M.map((m, i) => i).sort((a, b) => sc[b] - sc[a]).forEach((i, k) => { li[i].style.transform = `translateY(${k * 62}px)`; $$('i', li[i]).forEach((b, q) => b.style.width = M[i][q + 1] * w[q] * 100 + '%'); });
    };
    ids.forEach(i => $('#' + i).oninput = run); run();
  }

  /* ---------- car price: linear regression by gradient descent ---------- */
  {
    const r = rng(5), C = []; for (let i = 0; i < 34; i++) { const k = r(); C.push([k, clamp(.86 - .62 * k + gauss(r) * .07, .05, .97)]); }
    let a = 0, b = .1, last = -1; const km = $('#km'), S = stages.car, L = 58, X = (v, k) => L + k * (v.w - L - 12), Y = (v, p) => 12 + (1 - p) * (v.h - 50);
    const fit = n => { while (n--) { let ga = 0, gb = 0; C.forEach(c => { const e = a * c[0] + b - c[1]; ga += e * c[0]; gb += e; }); a -= ga / C.length * .35; b -= gb / C.length * .35; } };
    const est = () => { let A = a, B = b; fit(3000); $('#car-p').textContent = inr(Math.round((a * km.value / 100 + b) * 1200) * 1000); a = A; b = B; };
    const v = view($('#car-c'), v => {
      const { x, w, h } = v; x.clearRect(0, 0, w, h); x.strokeStyle = 'rgba(243,235,231,.18)'; x.lineWidth = 1; for (let i = 0; i <= 4; i++) { const y = Y(v, i / 4); x.beginPath(); x.moveTo(L, y); x.lineTo(w, y); x.stroke(); text(x, i * 3 + ' lakh', 0, y + 4, IVORY); } text(x, '0 km', L, h - 8, IVORY); text(x, '1,50,000 km', w, h - 8, IVORY, 'right');
      x.strokeStyle = 'rgba(255,79,56,.6)'; x.lineWidth = 1.5; C.forEach(c => { x.beginPath(); x.moveTo(X(v, c[0]), Y(v, c[1])); x.lineTo(X(v, c[0]), Y(v, a * c[0] + b)); x.stroke(); });
      x.strokeStyle = IVORY; x.lineWidth = 3; x.beginPath(); x.moveTo(X(v, 0), Y(v, b)); x.lineTo(X(v, 1), Y(v, a + b)); x.stroke(); C.forEach((c, i) => ball(x, X(v, c[0]), Y(v, c[1]), i === last ? 10 : 7, i === last ? 'coral' : 'steel'));
    }, () => { fit(4); const s = `Each extra 10,000 km ${a <= 0 ? 'lowers' : 'raises'} the estimate by <b>${inr(Math.round(Math.abs(a) * 12e5 / 15 / 100) * 100)}</b>, learned from ${C.length} cars.`, el = $('#car-say'); if (el._s !== s) el.innerHTML = el._s = s; });
    v.c.onclick = e => { const p = v.at(e); C.push([clamp((p[0] - L) / (v.w - L - 12)), clamp(1 - (p[1] - 12) / (v.h - 50))]); last = C.length - 1; est(); if (calm.matches) settle(v); }; $('#car-reset').onclick = () => { a = 0; b = .1; if (calm.matches) settle(v); };
    const run = () => { $('#km-o').textContent = (km.value * 1500).toLocaleString('en-IN') + ' km'; S.to(km.value / 100); est(); }; km.oninput = run; link(S, km); enter.car = () => { S.to(0, true); setTimeout(run, 350); }; run(); v.step(); if (calm.matches) settle(v);
  }

  /* ---------- EEG ---------- */
  {
    $('[data-hold]').onclick = e => { const S = stages.eeg; S.held = !S.held; S.run(); e.currentTarget.textContent = S.held ? 'Keep turning' : 'Stop turning'; }; if (calm.matches) $('[data-hold]').textContent = 'Keep turning';
    const FS = 160, LEN = 480, CH = ['C3, left side', 'Cz, middle', 'C4, right side'], sig = CH.map(() => new Float32Array(LEN)), amp = [1, .8, 1], ph = [0, 1, 2], r = rng(8), slow = [0, 0, 0], pw = [1, 1, 1]; let mode = 1, t = 0;
    $('#mu').innerHTML = [0, 2].map(i => `<div><span>${CH[i]}</span><i></i></div>`).join(''); const bars = $$('#mu i');
    const push = n => { while (n--) { t++; for (let c = 0; c < 3; c++) { const goal = c === 1 ? .7 : (mode === 1 && c === 2) || (mode === 2 && c === 0) ? .22 : 1; amp[c] += (goal - amp[c]) * .012; ph[c] += 6.28318 * (10.2 + .5 * Math.sin(t / 300 + c)) / FS; slow[c] = slow[c] * .96 + gauss(r) * .11; sig[c].copyWithin(0, 1); sig[c][LEN - 1] = amp[c] * Math.sin(ph[c]) * (.8 + .3 * Math.sin(t / 47 + c * 2)) + slow[c] + .13 * Math.sin(t * .84 + c) + gauss(r) * .12; } } };
    const power = s => { let e = 0; for (let f = 8; f <= 12; f += .5) { let a = 0, b = 0; for (let i = 0; i < 240; i++) { const w = .5 - .5 * Math.cos(6.28318 * i / 239), q = 6.28318 * f * i / FS, z = s[LEN - 240 + i] * w; a += z * Math.cos(q); b += z * Math.sin(q); } e += a * a + b * b; } return Math.sqrt(e) / 170; };
    const v = view($('#eeg-c'), ({ x, w, h }) => {
      x.clearRect(0, 0, w, h); CH.forEach((n, c) => { const y = h * (c + .58) / 3; x.strokeStyle = c === 1 ? 'rgba(217,212,213,.55)' : CORAL; x.lineWidth = 2; x.beginPath(); for (let i = 0; i < LEN; i++) { const Y = y - sig[c][i] * h * .075; i ? x.lineTo(i / (LEN - 1) * w, Y) : x.moveTo(0, Y); } x.stroke(); text(x, n, 0, h * c / 3 + 14, IVORY); });
      [0, 2].forEach((c, i) => { pw[c] = power(sig[c]); bars[i].style.transform = `scaleX(${clamp(pw[c], .01, 1)})`; }); const l = Math.log(pw[0] / pw[2]), s = l > .45 ? 'left hand' : l < -.45 ? 'right hand' : 'rest', m = `The decoder says: <b>${s}</b>`, el = $('#eeg-say'); if (el._s !== m) el.innerHTML = el._s = m;
    }, () => push(3));
    push(900); seg($('#eeg-b'), ['Rest', 'Left hand', 'Right hand'], i => { mode = i; if (calm.matches) { push(900); v.draw(v); } }, 1);
  }

  /* ---------- pipeline: real imputing, encoding and scaling of four rows ---------- */
  {
    const S = stages.pipeline, belt = $('#belt'); belt.oninput = () => { S.speed = belt.value / 100 * 2.5; S.held = belt.value === '0'; S.run(); }; if (calm.matches) { belt.value = 0; } belt.oninput();
    const raw = [[24, 'Monthly', 70, 'Yes'], [null, 'Yearly', 55, 'No'], [61, 'Monthly', null, 'No'], [38, 'Yearly', 90, 'No']], med = k => raw.map(r => r[k]).filter(z => z != null).sort((a, b) => a - b)[1], fill = raw.map(r => r.map((c, k) => c ?? med(k)));
    const enc = fill.map(r => [r[0], +(r[1] === 'Monthly'), +(r[1] === 'Yearly'), r[2], +(r[3] === 'Yes')]), z = k => { const c = enc.map(r => r[k]), m = c.reduce((a, b) => a + b) / 4, s = Math.sqrt(c.reduce((a, b) => a + (b - m) ** 2, 0) / 4); return i => ((c[i] - m) / s).toFixed(2); }, za = z(0), zb = z(3), H1 = ['Months', 'Contract', 'Bill', 'Left'], H2 = ['Months', 'Monthly', 'Yearly', 'Bill', 'Left'];
    const T = [['Raw', H1, raw, (r, k) => raw[r][k] == null, 'Two values are missing and two columns are words. No model can use this yet.'], ['Fill gaps', H1, fill, (r, k) => raw[r][k] == null, 'Each gap takes the middle value of its column.'], ['Encode', H2, enc, (r, k) => k === 1 || k === 2 || k === 4, 'Contract splits into two 0 or 1 columns, and Left becomes 0 or 1.'], ['Scale', H2, enc.map((r, i) => [za(i), r[1], r[2], zb(i), r[4]]), (r, k) => k === 0 || k === 3, 'Months and bills now share one scale: centred on 0, with a spread of 1.']];
    seg($('#pipe-b'), T.map(s => s[0]), i => { const [, h, d, hit, say] = T[i]; $('#pipe-t').innerHTML = `<thead><tr>${h.map(t => `<th>${t}</th>`).join('')}</tr></thead><tbody>${d.map((r, a) => `<tr>${r.map((c, b) => `<td class="${hit(a, b) ? (i ? 'hit' : 'gap') : ''}">${c ?? 'None'}</td>`).join('')}</tr>`).join('')}</tbody>`; $('#pipe-say').textContent = say; }, 1)(1);
  }

  /* ---------- IRIS: scripted run, the shutter is the permission ---------- */
  {
    const R = [['Note a meeting at 5', 'write a note', 'Notes', 'Meeting today at 5 pm'], ['Start my focus music', 'open an app', 'Music', 'Playing: Focus playlist'], ['Search for MNE docs', 'search the web', 'Browser', 'MNE-Python documentation']], S = stages.iris, log = $('#iris-log'), ok = $('#iris-ok'), no = $('#iris-no'), wait = ms => new Promise(r => setTimeout(r, calm.matches ? 0 : ms));
    let job = 0, cur = 0; const line = (b, s) => { const li = document.createElement('li'), t = document.createElement('b'); t.textContent = b; li.append(t, ' ' + s); log.append(li); return li; }, ask = i => { job++; cur = i; log.innerHTML = ''; line('You', R[i][0]); line('IRIS', `May I ${R[i][1]} for that?`); ok.disabled = no.disabled = false; S.to(1); };
    ok.onclick = async () => { const me = ++job, [, , app, out] = R[cur]; ok.disabled = no.disabled = true; S.to(0); await wait(700); if (me !== job) return; line('Opened', app); await wait(350); if (me !== job) return; const li = line('Typed', ''); for (const ch of out) { if (me !== job) return; li.lastChild.data += ch; await wait(34); } await wait(500); if (me !== job) return; S.to(1); line('Done.', 'The shutter is closed again.'); };
    no.onclick = () => { job++; ok.disabled = no.disabled = true; S.to(1); line('Stopped.', 'Nothing was opened.'); }; seg($('#iris-b'), R.map(r => r[0]), ask)(0); let d = 0; S.ondrag = by => { d = clamp((S.grab !== null ? S.goal : d) + by * 1.4); S.to(d); };
    enter.iris = () => { S.to(.1, true); setTimeout(() => ask(cur), 500); };
  }

  /* ---------- Shankhya: beads by category, and one working calculator ---------- */
  {
    const K = [['Finance', 33], ['Maths', 15], ['Health', 14], ['Construction', 12], ['Science', 11], ['Dates', 5], ['Education', 4]], b = $('#bead'), S = stages.shankhya; let sum = 0; K.forEach(k => { k[2] = sum; sum += k[1]; k[3] = sum; });
    $('#cats').innerHTML = K.map(k => `<button aria-pressed="false">${k[0]} ${k[1]}</button>`).join(''); const bs = $$('#cats button');
    const run = () => { const n = +b.value, i = K.findIndex(k => n > k[2] && n <= k[3]); $('#bead-o').textContent = `${n} of 94`; bs.forEach((e, k) => e.setAttribute('aria-pressed', k === i)); S.to(n ? (n + 2) / 97 : 0); }; b.oninput = run; bs.forEach((e, i) => e.onclick = () => { b.value = K[i][3]; run(); }); link(S, b);
    enter.shankhya = () => { S.to(0, true); setTimeout(run, 350); }; run();
    const emi = () => { const [P, R, Y] = ['e0', 'e1', 'e2'].map(i => +$('#' + i).value), r = R / 1200, n = Y * 12, k = (1 + r) ** n, e = P * r * k / (k - 1); $('#emi').textContent = inr(e); $('#e0-o').textContent = inr(P); $('#e1-o').textContent = R + '%'; $('#e2-o').textContent = Y; $('#emi-p').style.width = P / (e * n) * 100 + '%'; $('#emi-say').innerHTML = `You repay ${inr(e * n)} in all. <b>${inr(e * n - P)}</b> of it is interest, the coral part of the bar.`; }; ['e0', 'e1', 'e2'].forEach(i => $('#' + i).oninput = emi); emi();
  }

  /* ---------- lab: landscape ---------- */
  { const d = $('#drag'), run = () => { Land.mu = d.value / 10; $('#drag-o').textContent = d.value < 7 ? 'Low' : d.value < 17 ? 'Medium' : 'High'; }; d.oninput = run; run(); $('#rain').onclick = () => Land.rain(); $('#clear').onclick = () => Land.clear(); enter.lab = () => Land.open($('#land'), s => $('#land-say').textContent = s || $('#land-say').textContent); leave.lab = () => Land.shut(); }

  /* ---------- lab: classifiers ---------- */
  {
    let pts = [], model = 0, cls = 0, seed = 3, W = [0, 0, 0, 0, 0, 0], tree, dirty = true, shown = 0; const phi = (a, b) => [1, a, b, a * a, a * b, b * b], sig = z => 1 / (1 + Math.exp(-z));
    const fresh = () => { const r = rng(seed++); pts = []; W = W.map(() => 0); for (let i = 0; i < 90; i++) { const c = i % 2, t = r() * Math.PI, n = () => gauss(r) * .075; pts.push(c ? [.22 - Math.cos(t) * .55 + n(), -.12 - Math.sin(t) * .55 + .28 + n(), 1] : [-.22 + Math.cos(t) * .55 + n(), .12 + Math.sin(t) * .55 - .28 + n(), 0]); } };
    const grow = (P, d) => { const n = P.length, s = P.reduce((a, p) => a + p[2], 0), leaf = { p: n ? s / n : .5 }; if (!d || n < 4 || !s || s === n) return leaf; let best = [1e9]; const gini = (k, m) => m ? m * 2 * (k / m) * (1 - k / m) : 0; for (const f of [0, 1]) { const o = [...P].sort((a, b) => a[f] - b[f]); let k = 0; for (let i = 1; i < n; i++) { k += o[i - 1][2]; const g = gini(k, i) + gini(s - k, n - i); if (g < best[0]) best = [g, f, (o[i][f] + o[i - 1][f]) / 2]; } } const [, f, t] = best; return { f, t, l: grow(P.filter(p => p[f] < t), d - 1), r: grow(P.filter(p => p[f] >= t), d - 1) }; };
    const F = [(a, b) => { const z = pts.map(p => [(p[0] - a) ** 2 + (p[1] - b) ** 2, p[2]]).sort((m, n) => m[0] - n[0]).slice(0, 7); return z.reduce((s, q) => s + q[1], 0) / (z.length || 1); }, (a, b) => sig(phi(a, b).reduce((s, q, i) => s + q * W[i], 0)), (a, b) => { let n = tree; while (n.l) n = (n.f ? b : a) < n.t ? n.l : n.r; return n.p; }];
    const K = v => Math.min(v.h * .62, v.w * .56), px = (v, p) => [v.w / 2 + p[0] * K(v), v.h / 2 - p[1] * K(v)];
    const v = view($('#cls-cv'), v => {
      const { x, w, h } = v, q = 8; if (model === 2) tree = grow(pts, 5);
      for (let i = 0; i < w; i += q) for (let j = 0; j < h; j += q) { const p = F[model]((i + q / 2 - w / 2) / K(v), (h / 2 - j - q / 2) / K(v)); x.fillStyle = `rgb(${43 + 98 * p | 0},${20 + 8 * p | 0},${26 + 16 * p | 0})`; x.fillRect(i, j, q, q); }
      pts.forEach(p => ball(x, ...px(v, p), 8, p[2] ? 'coral' : 'steel')); const ok = pts.filter(p => (F[model](p[0], p[1]) > .5) === !!p[2]).length; $('#cls-say').innerHTML = `<b>${Math.round(ok / pts.length * 100)}%</b> right on the points it learned from. ` + ['It asks the 7 nearest points to vote.', 'It learns one smooth curve, so it cannot follow every bend.', 'It cuts the board into boxes, up to 5 questions deep.'][model];
    }, () => { if (model === 1) for (let n = 0; n < 40; n++) { const g = [0, 0, 0, 0, 0, 0]; pts.forEach(p => { const f = phi(p[0], p[1]), e = sig(f.reduce((s, q, i) => s + q * W[i], 0)) - p[2]; f.forEach((q, i) => g[i] += e * q); }); let m = 0; g.forEach((q, i) => { const d = q / pts.length * 1.5; W[i] -= d; m += Math.abs(d); }); if (m > .004) dirty = true; } const skip = !dirty || (model === 1 && ++shown % 4); if (!skip) dirty = false; return skip; });
    const redo = () => { dirty = true; shown = 3; if (calm.matches) settle(v); }; v.c.onclick = e => { const p = v.at(e); pts.push([(p[0] - v.w / 2) / K(v), (v.h / 2 - p[1]) / K(v), cls]); redo(); }; $('#cls-n').onclick = () => { fresh(); redo(); }; fresh();
    seg($('#cls-m'), ['Nearest neighbours', 'Logistic curve', 'Decision tree'], i => { model = i; W = W.map(() => 0); redo(); }); seg($('#cls-c'), ['Add silver', 'Add coral'], i => cls = i);
  }

  /* ---------- lab: k-means ---------- */
  {
    const COL = ['coral', 'steel', 'wine', 'pearl', 'rose', 'ink'], LINE = [CORAL, STEEL, '#c04a5e', '#fff7f3', '#d99a92', '#a79a9c']; let P = [], K = [], T = [], n = 0, wait = 0, done = false, sd = 21;
    const near = p => K.reduce((b, k, i) => { const d = (k[0] - p[0]) ** 2 + (k[1] - p[1]) ** 2; return d < b[0] ? [d, i] : b; }, [9, 0])[1];
    const v = view($('#km-cv'), ({ x, w, h }) => { x.fillStyle = '#2b0810'; x.fillRect(0, 0, w, h); P.forEach(p => { const i = near(p); x.strokeStyle = LINE[i]; x.globalAlpha = .3; x.lineWidth = 1; x.beginPath(); x.moveTo(p[0] * w, p[1] * h); x.lineTo(K[i][0] * w, K[i][1] * h); x.stroke(); }); x.globalAlpha = 1; P.forEach(p => ball(x, p[0] * w, p[1] * h, 6, COL[near(p)])); K.forEach((k, i) => { x.fillStyle = IVORY; x.beginPath(); x.arc(k[0] * w, k[1] * h, 19, 0, 7); x.fill(); ball(x, k[0] * w, k[1] * h, 15, COL[i]); }); $('#km-say').textContent = done ? `Settled after ${n} rounds.` : `Round ${n}`; },
      () => { K.forEach((k, i) => { k[0] += (T[i][0] - k[0]) * .14; k[1] += (T[i][1] - k[1]) * .14; }); if (done || ++wait % 45) return done && wait++ > 5000; const s = K.map(() => [0, 0, 0]); P.forEach(p => { const c = s[near(p)]; c[0] += p[0]; c[1] += p[1]; c[2]++; }); let m = 0; T = s.map((c, i) => { const t = c[2] ? [c[0] / c[2], c[1] / c[2]] : T[i]; m += Math.hypot(t[0] - K[i][0], t[1] - K[i][1]); return t; }); if (m < .004) done = true; else n++; });
    const start = () => { const r = rng(sd++), c = [[.22, .28], [.7, .22], [.32, .76], [.78, .7]]; P = Array.from({ length: 180 }, (_, i) => c[i % 4].map(q => clamp(q + gauss(r) * .075, .02, .98))); K = Array.from({ length: +$('#kk').value }, () => [...P[r() * 180 | 0]]); T = K.map(k => [...k]); n = 0; done = false; wait = 0; $('#kk-o').textContent = K.length; if (calm.matches) settle(v); }; $('#kk').oninput = () => { sd--; start(); }; $('#km-go').onclick = start; start();
  }

  /* ---------- about ---------- */
  {
    const Y = [[2021, 'A diploma in computer engineering at Gujarat Technological University. Three years, three books on the desk.'], [2024, 'Diploma finished with a CGPA of 8.98. The laptop arrives with my B.Tech at Ganpat University.'], [2025.35, 'Two months at Labmentix as a web development intern, in June and July.'], [2026, 'Certificates from AWS Academy, Red Hat, IBM and Cisco, and three machine learning apps online.'], [2026.75, 'Working towards the B.Tech, CGPA 8.81 so far, and graduating in 2027. The brain-signal project is still on the bench.']], y = $('#yr'), S = stages.desk;
    const run = () => { const t = 2021 + y.value / 100 * 6; $('#yr-o').textContent = Math.floor(t + .001); $('#yr-say').textContent = Y.filter(a => a[0] <= t + .01).pop()[1]; S.to(y.value / 100); }; y.oninput = run; link(S, y); enter.about = () => { S.to(0, true); setTimeout(run, 400); }; run();
    const at = y => (y - 2021) / 6 * 100; $('#route').innerHTML = `<div class="years">${[2021, 2022, 2023, 2024, 2025, 2026].map(y => `<span>${y}</span>`).join('')}</div>` + [[2021, 2024, 'Diploma, Computer Engineering', 'Gujarat Technological University. CGPA 8.98'], [2024, 2027, 'B.Tech, Computer Science and Engineering', 'ICT, Ganpat University. CGPA 8.81 so far']].map(b => `<div class="bar" style="margin-left:${at(b[0])}%;width:${at(b[1]) - at(b[0])}%"><b>${b[2]}</b>${b[3]}</div>`).join('') + `<div class="bar w" style="margin-left:min(${at(2025.41)}%,calc(100% - 270px))"><b>Web Development Intern</b>Labmentix, June to July 2025</div>`;
    const P = { c: 'churn', r: 'recomind', p: 'car', a: 'pipeline', i: 'iris', s: 'shankhya', e: 'eeg' }, G = [['Languages', [['Python', 'crpaie'], ['TypeScript', 's']]], ['Data', [['Pandas', 'crpa'], ['NumPy', 'crae'], ['SciPy', 're'], ['Plotly', 'r']]], ['Machine learning', [['scikit-learn', 'crpae'], ['Classification', 'ce'], ['Regression', 'p'], ['Recommenders', 'r'], ['Feature engineering', 'cpae'], ['Cross-validation', 'ce'], ['Tuning', 'c'], ['Model comparison', 'a']]], ['Signals', [['MNE-Python', 'e'], ['EEG filtering', 'e'], ['Spatial patterns', 'e']]], ['Shipping', [['Streamlit', 'crp'], ['FastAPI', 'c'], ['LLM APIs', 'i'], ['Next.js', 's'], ['Automated tests', 's']]]];
    $('#chips').innerHTML = G.map(g => `<div><h3>${g[0]}</h3><div class="seg">${g[1].map(s => `<button data-k="${s[1]}" aria-pressed="false">${s[0]}</button>`).join('')}</div></div>`).join('') + '<p class="note">Also comfortable with SQL, Matplotlib, Seaborn, clustering, ensembles, Git, GitHub and Docker fundamentals.</p>';
    const pick = b => { $$('#chips button').forEach(o => o.setAttribute('aria-pressed', o === b)); $('#sk-t').textContent = b.textContent; $('#sk-p').innerHTML = [...b.dataset.k].map(k => `<li><a href="#${P[k]}"><img src="assets/media/${P[k]}.webp" alt="" loading="lazy">${NAME[P[k]]}</a></li>`).join(''); }; $$('#chips button').forEach(b => b.onclick = () => pick(b)); pick($$('#chips button')[6]);
    const C = [['AWS Academy: Machine Learning for NLP, 20 hours', '2026', 'https://www.credly.com/go/nFd7figY'], ['Red Hat System Administration II, v9.3, 40 hours', 'Apr 2026', 'https://www.credly.com/badges/f229e7a6-63f9-4b50-9af6-6e190891986a'], ['IBM: Docker Essentials', 'Apr 2026', 'https://www.credly.com/badges/8321f8ac-55e3-439b-8244-99c2b5e90e66'], ['Red Hat System Administration II, v8.2, 40 hours', 'Mar 2026', 'https://www.credly.com/badges/e6a22707-7ec0-4633-8170-3fd6a32a4ffa'], ['Simplilearn: Introduction to Data Mining', 'Jan 2026', 'assets/certificates/Introduction_to_Data_Mining.pdf'], ['Simplilearn: Artificial Intelligence Beginners Guide', 'Jan 2026', 'assets/certificates/Artificial_Intelligence_Beginners_Guide.pdf'], ['Cisco CCNA: Switching, Routing and Wireless', 'Nov 2025', 'assets/certificates/Cisco_CCNA_Switching_Routing_Wireless.pdf'], ['DataCamp: Introduction to Python', 'Feb 2025', 'assets/certificates/DataCamp_Introduction_to_Python.pdf'], ['IBM: Python 101 for Data Science', 'Feb 2025', 'https://courses.guni.skillsnetwork.site/certificates/63af7a74c9624b3cae056187858496f5'], ['IBM: Java Fundamentals', 'Nov 2024', 'https://courses.guni.skillsnetwork.site/certificates/c513d957f8a54a389d9d3c04f14f6f5d']];
    $('#certs').innerHTML = C.map(c => `<li>${c[2] ? `<a href="${c[2]}">${c[0]}</a>` : c[0]}<span>${c[1]}</span></li>`).join('');
  }

  /* ---------- contact ---------- */
  {
    const S = stages.letter, b = $('#seal'); let open = true; const set = o => { open = o; S.to(o ? 1 : 0); b.textContent = o ? 'Close the letter' : 'Open the letter'; }; b.onclick = () => set(!open); S.ondrag = by => { S.to(S.goal + by); }; enter.contact = () => { S.to(0, true); setTimeout(() => set(true), 600); };
    $('#copy').onclick = e => { const b = e.currentTarget, say = t => { b.textContent = t; setTimeout(() => b.textContent = 'Copy email', 1800); }; try { navigator.clipboard.writeText('namraaacharya@gmail.com').then(() => say('Copied'), () => say('Select it above')); } catch { say('Select it above'); } };
  }

  /* ---------- one loop for everything that moves ---------- */
  let prev = 0; const loop = now => { requestAnimationFrame(loop); const dt = Math.min(.05, (now - prev) / 1000); prev = now; Object.values(stages).forEach(s => s.step(dt)); tileStep(); Land.step(dt); if (!calm.matches) canvases.forEach(v => { if (v.on && v.w && v.step && !v.c.closest('main').hidden && v.step(v) !== true) v.draw(v); }); };
  go(); requestAnimationFrame(loop);
}
