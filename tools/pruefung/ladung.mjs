// Dieselbe Fahrt mit derselben Ladung und fester Kamera über der Ladefläche: Stand, leichte Kurve, scharfe Kurve, Vollbremsung, Unfall.
// node tools/pruefung/ladung.mjs <ordner> [kurve|bremse|unfall|leicht|laden] [bett|spiel] [bilder pro sekunde] [zeitlupe] ; URL=… für einen anderen Stand
import { createRequire } from 'node:module'; import { mkdirSync, rmSync } from 'node:fs'; import { execFileSync } from 'node:child_process'; import { join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , out = '.', name = 'kurve', cam = 'bett', FPS = '15', SLOW = '1'] = process.argv, fps = +FPS, slow = +SLOW, url = process.env.URL ?? 'http://localhost:5173/', W = +(process.env.B ?? 960), H = +(process.env.H ?? 540), tmp = join(out, `_${name}_${cam}`);
const SCENES = { // Lenkung und Pedale über der Zeit, die Spurführung hält die Strasse
  leicht: { test: 'landstrasse', sec: 4, f: (t) => ({ v: 11, off: t > 0.6 && t < 1.9 ? 0.3 : t > 1.9 && t < 2.8 ? -0.3 : 0 }) },
  kurve: { test: 'landstrasse', sec: 4.4, f: (t) => ({ v: 14, off: t > 0.6 && t < 1.8 ? -0.95 : t > 1.8 && t < 2.8 ? 0.9 : 0 }) },
  bremse: { test: 'landstrasse', sec: 3.6, f: (t) => ({ v: 15, off: 0, brake: t > 1 ? 1 : 0 }) },
  unfall: { test: 'unfall4', sec: 4.5, f: () => ({ v: 16, off: 0 }) },
  laden: { test: 'strom', sec: 5, f: () => ({ v: 0, off: 0 }) },
};
const S = SCENES[name]; if (!S) throw new Error('Szene unbekannt'); mkdirSync(tmp, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await (await b.newContext({ viewport: { width: W, height: H } })).newPage(); p.on('pageerror', (e) => console.log('FEHLER', e.message));
await p.goto(`${url}?q=${process.env.Q ?? 1}&test=${S.test}`); await p.waitForFunction(() => document.documentElement.dataset.bereit === '1', null, { timeout: 60000 });
await p.evaluate(([f, cam, laden]) => {
  const g = window.spiel; cancelAnimationFrame(g.raf); const F = new Function('return ' + f)(), io = g.ctl.input.bind(g.ctl), draw = g.stage.draw.bind(g.stage); let n = performance.now(); g.last = n; window.zeit = 0; const st = document.createElement('style'); if (cam === 'bett') { st.textContent = '#ui,.hud,#hud,main,body>div:not(:has(canvas)){visibility:hidden!important}'; document.head.append(st); }
  if (!laden) g.ctl.input = (seat, dt) => { const x = io(seat, dt); if (seat === 0) { const w = g.s.view, sp = w.truck.speed, q = F(window.zeit); x.steer = Math.max(-1, Math.min(1, q.off ? q.off : g.assist(w) * 1.7)); x.gas = q.brake ? 0 : sp < q.v ? 1 : 0; x.brake = q.brake ?? (sp > q.v + 1.5 ? 0.7 : 0); } return x; };
  const look = () => { if (cam === 'bett') { const c = g.stage.rig.cam, r = g.stage.truck.root, V = c.position.constructor; r.updateMatrixWorld(true); c.position.copy(r.localToWorld(new V(1.7, 4.6, 5.6))); c.up.set(0, 1, 0); c.fov = 42; c.updateProjectionMatrix(); c.lookAt(r.localToWorld(new V(0, 1.15, 1.2))); c.updateMatrixWorld(true); } draw(); };
  window.weiter = (k, dt) => { for (let i = 0; i < k; i++) { n += dt * 1000; window.zeit += dt; g.stage.draw = i === k - 1 ? look : () => {}; g.frame(n); } return [window.zeit.toFixed(2), g.s.view.truck.speed.toFixed(1), g.s.view.money.loose, g.stage.heap.moving ?? '-'].join(' '); }; window.weiter(12, 1 / 60);
}, [S.f.toString(), cam, name === 'laden']);
const N = Math.round(S.sec * fps * slow), step = 60 / fps / slow, log = []; let owe = 0; for (let i = 0; i < N; i++) { owe += step; const k = Math.max(1, Math.round(owe)); owe -= k; log.push(await p.evaluate(([k, d]) => window.weiter(k, d), step >= 1 ? [k, 1 / 60] : [1, step / 60])); await p.screenshot({ path: join(tmp, `${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 88 }); }
await b.close(); const ff = (...a) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...a]);
ff('-framerate', String(fps), '-i', join(tmp, '%04d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium', '-movflags', '+faststart', join(out, `${name}_${cam}.mp4`));
const every = Math.max(1, Math.floor(N / 9)); ff('-framerate', '1', '-i', join(tmp, '%04d.jpg'), '-vf', `select='not(mod(n,${every}))',scale=640:-1,tile=3x3`, '-frames:v', '1', join(out, `${name}_${cam}.jpg`)); if (!process.env.BEHALTEN) rmSync(tmp, { recursive: true }); console.log(name, N, 'Bilder |', log.filter((_, i) => i % every === 0).join(' | '));
