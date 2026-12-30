/* A rendered Blender sequence that behaves like an object.
   You say where it should be; a spring takes it there. Turning scenes are video loops you can grab, spin and let go. */
const calm = matchMedia('(prefers-reduced-motion: reduce)');

class Stage {
  constructor(el) {
    const d = el.dataset;
    this.el = el; this.c = el.querySelector('canvas'); this.x = this.c.getContext('2d');
    this.name = d.scene; this.n = +d.n;
    this.f = []; this.pos = 0; this.vel = 0; this.goal = 0; this.last = ''; this.on = false; this.grab = null;
    el.addEventListener('pointerdown', e => { if (e.button) return; this.grab = e.clientX; el.classList.add('held'); el.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', e => { if (this.grab === null) return; const by = (e.clientX - this.grab) / el.clientWidth; this.grab = e.clientX; this.ondrag?.(by); });
    for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, () => { this.grab = null; el.classList.remove('held'); });
  }
  to(t, now) { this.goal = Math.round(Math.max(0, Math.min(1, t)) * (this.n - 1)) / (this.n - 1); if (now || calm.matches) { this.pos = this.goal; this.vel = 0; } }

  /* four frames to a file; the ones near where we are come first */
  async open() {
    this.on = true; const run = this.run = {}, per = 4, files = Math.ceil(this.n / per), here = Math.floor(this.goal * (this.n - 1) / per);
    const small = innerWidth < 700, W = Math.min(small ? 660 : 1200, Math.round(this.el.clientWidth * Math.min(devicePixelRatio || 1, 2)) || 800);
    const order = [...Array(files).keys()].sort((a, b) => Math.abs(a - here) - Math.abs(b - here));
    const get = async () => {
      while (order.length && this.run === run) {
        const k = order.shift(), img = new Image(); img.src = `assets/media/${this.name}-${k}.webp`;
        try { await img.decode(); } catch { continue; }
        const w = img.naturalWidth / 2, h = img.naturalHeight / 2, fw = Math.min(W, w), fh = Math.round(fw * h / w);
        for (let q = 0; q < per && k * per + q < this.n; q++) {
          if (small && this.n > 40 && q % 2) continue;
          const at = [q % 2 * w, (q >> 1) * h, w, h]; let b;
          try { b = await createImageBitmap(img, ...at, { resizeWidth: fw, resizeHeight: fh, resizeQuality: 'high' }); } catch { b = await createImageBitmap(img, ...at); }
          if (this.run !== run) { b.close(); return; }
          this.f[k * per + q] = b; this.last = '';
        }
      }
    };
    await Promise.all([get(), get(), get()]);
  }
  shut() { this.on = false; this.run = null; this.f.forEach(b => b && b.close()); this.f = []; this.last = ''; this.el.classList.remove('live'); }

  near(i) { for (let k = 0; k < this.n; k++) { if (this.f[i - k]) return i - k; if (this.f[i + k]) return i + k; } return -1; }
  step(dt) {
    if (!this.on) return;
    for (let k = 0; k < 4; k++) { this.vel += ((this.goal - this.pos) * 70 - this.vel * 14.5) * dt / 4; this.pos += this.vel * dt / 4; } if (Math.abs(this.goal - this.pos) < .0008 && Math.abs(this.vel) < .004) { this.pos = this.goal; this.vel = 0; }
    const m = this.n - 1, p = Math.max(0, Math.min(m, this.pos * m)), i = Math.floor(p), a = this.near(i), b = this.near(Math.min(i + 1, m)); if (a < 0) return;
    const mix = a === i && b !== a ? Math.round((p - i) * 12) / 12 : 0, key = a + ':' + b + ':' + mix; if (key === this.last) return; this.last = key;
    const A = this.f[a]; if (this.c.width !== A.width) { this.c.width = A.width; this.c.height = A.height; }
    this.x.globalAlpha = 1; this.x.drawImage(A, 0, 0); if (mix) { this.x.globalAlpha = mix; this.x.drawImage(this.f[b], 0, 0, A.width, A.height); }
    this.el.classList.add('live');
  }
}

class Spin {
  constructor(el) {
    const d = el.dataset; this.el = el; this.name = d.scene; this.speed = +d.loop; this.pos = this.start = +d.start || 0; this.vel = 0; this.hand = false; this.grab = null; this.held = calm.matches; this.on = false;
    const v = this.v = document.createElement('video'); v.muted = v.loop = v.playsInline = true; v.preload = 'auto'; v.setAttribute('aria-hidden', 'true'); el.append(v);
    v.addEventListener('loadeddata', () => { v.currentTime = this.pos * v.duration; }); v.addEventListener('seeked', () => el.classList.add('live')); v.addEventListener('playing', () => el.classList.add('live'));
    el.addEventListener('pointerdown', e => { if (e.button || !v.duration) return; if (!this.hand) this.pos = v.currentTime / v.duration; this.grab = [e.clientX, e.timeStamp]; this.hand = true; this.vel = 0; v.pause(); el.classList.add('held'); el.setPointerCapture(e.pointerId); });
    el.addEventListener('pointermove', e => { if (!this.grab) return; const by = (e.clientX - this.grab[0]) / el.clientWidth * d.grab, dt = Math.max(.008, (e.timeStamp - this.grab[1]) / 1000); this.grab = [e.clientX, e.timeStamp]; this.pos += by; this.vel = this.vel * .4 + Math.max(-1.5, Math.min(1.5, by / dt)) * .6; });
    for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, () => { this.grab = null; el.classList.remove('held'); });
  }
  base() { return this.held || !this.v.duration ? 0 : this.speed / this.v.duration; }
  async open() {   // the whole clip is held in memory, so it can be scrubbed on any host
    this.on = true; this.hand = false; this.pos = this.start;
    try { this.url ||= URL.createObjectURL(await (await fetch(`assets/media/${this.name}.mp4`)).blob()); } catch { return; }
    if (this.on) { this.v.src = this.url; this.run(); }
  }
  shut() { this.on = false; this.v.pause(); this.v.removeAttribute('src'); this.v.load(); this.el.classList.remove('live'); }
  run() { if (!this.on || this.hand) return; if (this.held || this.speed < .07) return this.v.pause(); this.v.playbackRate = Math.min(4, this.speed); this.v.play().catch(() => {}); }
  step(dt) {
    if (!this.on || !this.hand || !this.v.duration) return;
    if (!this.grab) { this.vel += (this.base() - this.vel) * (1 - Math.exp(-dt * 1.5)); this.pos += this.vel * dt; if (Math.abs(this.vel - this.base()) < .012) { this.hand = false; this.run(); return; } }
    if (!this.v.seeking) this.v.currentTime = ((this.pos % 1) + 1) % 1 * this.v.duration * .9999;
  }
}
