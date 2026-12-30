// Erneuert die Spielbilder für README und DESIGN.md samt Anzeige: node tools/pruefung/aufnahmen.mjs <ordner> [name …]
import { createRequire } from 'node:module'; import { mkdirSync } from 'node:fs'; import { join } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , out = 'docs/bilder', ...namen] = process.argv, url = process.env.URL ?? 'http://localhost:5173/', W = +(process.env.W ?? 1600), H = +(process.env.H ?? 900); mkdirSync(out, { recursive: true });
const gas = `const io = g.ctl.input.bind(g.ctl); g.ctl.input = (seat, dt) => { const x = io(seat, dt), w = g.s.view; if (seat === 0) { x.steer = Math.max(-1, Math.min(1, g.assist(w) * 1.7)); x.gas = w.truck.speed < V ? 1 : 0; x.brake = w.truck.speed > V + 1.5 ? 0.7 : 0; } return x; };`, fahrt = (v) => gas.replaceAll('V', String(v));
const beute = (r) => `g.goHome({ kind: 'paid', loaded: 17880, thrown: 0, back: 0, paid: 17880, worst: 0, worstBy: '', seconds: 74, hits: 0, run: 'bild', clean: true, map: 'smalltown', bonus: false, ...${JSON.stringify(r)} });`;
// Szene, Sekunden bis zum Bild, was dabei geschieht
const BILDER = {
  'smalltown-gold': ['strom4', 0.6, ''], 'downtown-gold': ['rampen', 0.6, ''], 'smalltown-fahrt': ['landstrasse', 2.2, fahrt(11)], 'downtown-fahrt': ['haupt', 1.35, fahrt(10)],
  bruecke: ['bruecke30', 1.35, fahrt(12)], 'bruecke-heute': ['bruecke30', 0.8, fahrt(12)], 'auszahlung-heute': ['ziel', 9, fahrt(11)],
  'versteck-perfekt': ['hof', 2.9, beute({})], 'versteck-dollar': ['hof', 4.0, beute({ loaded: 14000, thrown: 13999, paid: 1, worst: 9000, worstBy: 'Ein Hindernis', hits: 3, clean: false })],
};
const l = namen.length ? namen : Object.keys(BILDER), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const lauf = async () => { for (let n; (n = l.shift()); ) {
  const [test, sek, tun] = BILDER[n], p = await (await b.newContext({ viewport: { width: W, height: H } })).newPage(); p.on('pageerror', (e) => console.log(n, 'FEHLER', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log(n, 'KONSOLE', m.text().slice(0, 300)); });
  // Uhr von Anfang an in der Hand: vor «bereit» laufen die Bilder zum Laden durch, danach nur noch auf Befehl. So fällt jede Aufnahme gleich aus.
  await p.addInitScript(() => { let q = []; window.requestAnimationFrame = (f) => q.push(f); window.cancelAnimationFrame = () => {}; const los = window.los = (n) => { const l = q; q = []; for (const f of l) f(n); }, i = setInterval(() => (document.documentElement.dataset.bereit === '1' ? clearInterval(i) : los(performance.now())), 16); });
  await p.goto(`${url}?q=2&test=${test}`); await p.waitForFunction(() => document.documentElement.dataset.bereit === '1', null, { timeout: 120000, polling: 100 });
  // nur das letzte Bild wird gezeichnet
  await p.evaluate(([tun]) => { const g = window.spiel, draw = g.stage.draw.bind(g.stage); let n = performance.now(); g.last = n; Object.assign(g.store.career, { balance: 24500, earned: 40200, runs: 3 });
    window.weiter = async (fertig) => { for (let i = 0; i < 1500; i++) { const e = fertig(i / 60); n += 1000 / 60; g.stage.draw = e ? draw : () => {}; window.los(n); if (e) break; await new Promise((r) => setTimeout(r, 0)); } }; new Function('g', tun)(g); }, [tun]);
  await p.evaluate(([sek, heim]) => window.weiter((t) => (heim ? window.spiel.map === 'home' && window.spiel.stage.home?.t >= sek : t >= sek)), [sek, tun.startsWith('g.goHome')]); await p.waitForTimeout(1500); await p.evaluate(() => window.weiter((t) => t > 0.02)); await p.screenshot({ path: join(out, `${n}.jpg`), type: 'jpeg', quality: 86 }); console.log(n); await p.close();
} };
await Promise.all([lauf(), lauf()]); await b.close();
