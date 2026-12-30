// Nimmt eine Szene aus dem echten Spiel Bild für Bild auf und schreibt MP4 und eine Bildfolge. Braucht ffmpeg im Pfad.
// node tools/pruefung/clip.mjs <ueberlauf|flucht|unfall> <ordner> [bilder pro sekunde] [breite] [höhe]
import { createRequire } from 'node:module'; import { mkdirSync, rmSync } from 'node:fs'; import { execFileSync } from 'node:child_process'; import { join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , name = 'unfall', out = '.', FPS = '20', W = '960', H = '540'] = process.argv, fps = +FPS, url = process.env.URL ?? 'http://localhost:5173/', tmp = join(out, `_${name}`);
// Fahrer der Aufnahme: folgt der Wegführung wie die Lenkhilfe, mit festem Tempo und Versatz
const auto = (g, v, off) => { const io = g.ctl.input.bind(g.ctl); g.ctl.input = (seat, dt) => { const x = io(seat, dt); if (seat === 0) { const w = g.s.view, sp = w.truck.speed, soll = v(w); x.steer = Math.max(-1, Math.min(1, g.assist(w) * 1.7 + off(w))); x.gas = sp < soll ? 1 : 0; x.brake = sp > soll + 1.5 ? 0.7 : 0; } return x; }; };
const SCENES = {
  ueberlauf: { test: 'hof', sec: 9, set: `const w = g.s.world, b = w.byId.get('A2s'); b.state = 'built'; b.sync(w.w); const x = 16.2, z = -8.6; w.players[0].body.setTranslation({ x, y: w.map.height(x, z) + 0.7, z }, true); g.ctl.yaw = Math.atan2(x - 12.2, z + 15.2) - 0.28; g.ctl.pitch = -0.02; w.openVault('main'); setInterval(() => (g.hud.tipT = 0), 5);`, skip: 2.2 },
  flucht: { test: 'ziel', sec: 7.3, set: `auto(g, () => 11, () => 0);`, skip: 0.9 },
  unfall: { test: 'bruecke30', sec: 6.5, set: `auto(g, () => 17, () => (window.zeit > 0.4 && window.zeit < 1.5 ? 0.9 : 0));`, skip: 0.6 },
};
const S = SCENES[name]; if (!S) throw new Error('Szene unbekannt'); mkdirSync(tmp, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await (await b.newContext({ viewport: { width: +W, height: +H } })).newPage(); p.on('pageerror', (e) => console.log('FEHLER', e.message));
await p.goto(`${url}?q=1&test=${S.test}`); await p.waitForFunction(() => document.documentElement.dataset.bereit === '1', null, { timeout: 60000 });
await p.evaluate(([set, auto, skip]) => { const g = window.spiel; cancelAnimationFrame(g.raf); const draw = g.stage.draw.bind(g.stage); let n = performance.now(); g.last = n; window.zeit = 0; new Function('g', 'auto', set)(g, new Function('return ' + auto)()); window.weiter = (k) => { for (let i = 0; i < k; i++) { n += 1000 / 60; window.zeit += 1 / 60; g.stage.draw = i === k - 1 ? draw : () => {}; g.frame(n); } }; window.weiter(Math.round(skip * 60)); }, [S.set, auto.toString(), S.skip]);
const N = Math.round(S.sec * fps), t0 = Date.now(); for (let i = 0; i < N; i++) { await p.evaluate((k) => window.weiter(k), Math.round(60 / fps)); await p.screenshot({ path: join(tmp, `${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 90 }); }
await b.close(); const ff = (...a) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...a]);
ff('-framerate', String(fps), '-i', join(tmp, '%04d.jpg'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '25', '-preset', 'slow', '-movflags', '+faststart', join(out, `${name}.mp4`)); if (!process.env.BEHALTEN) rmSync(tmp, { recursive: true }); console.log(name, N, 'Bilder,', ((Date.now() - t0) / 1000).toFixed(0), 's');
