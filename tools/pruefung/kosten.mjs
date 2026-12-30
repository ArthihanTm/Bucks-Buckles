// Was kostet ein Bild, und welche Werkstoffart wie viel? Zeichnet eine Szene mehrfach und schaltet je Lauf eine Art auf den Grundton.
// node tools/pruefung/kosten.mjs <szene[&anfrage]> [q] [nur] ; mit NUR=1 bloss das ganze Bild. Zeiten gelten für den Rechner ohne Grafikkarte.
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright'), [, , s = 'haupt', q = '1'] = process.argv, url = process.env.URL ?? 'http://localhost:5173/';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: +(process.env.W ?? 960), height: +(process.env.H ?? 540) } }); p.on('pageerror', (e) => console.log('FEHLER', e.message));
await p.goto(`${url}tools/viewer/scene.html?q=${q}&s=${s}`); await p.waitForFunction(() => document.title === 'fertig', null, { timeout: 120000 });
const r = await p.evaluate(async (nur) => {
  const { st } = window.szene, gl = st.gl.getContext(), px = new Uint8Array(4), mal = (n = 5) => { const t = []; for (let i = 0; i < n; i++) { const a = performance.now(); st.draw(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); t.push(performance.now() - a); } return Math.round(t.sort((x, y) => x - y)[n >> 1]); };
  mal(2); const out = { bild: mal(7) }; if (nur) return out;
  const sh = st.gl.shadowMap; sh.autoUpdate = false; out.ohneSchatten = mal(); sh.autoUpdate = true; let boden = null; st.land.root.traverse((o) => { if (o.renderOrder === 5) boden = o; }); if (boden) { boden.visible = false; out.ohneBoden = mal(); boden.visible = true; }
  const t = window.szene.tafel; if (!t) return out;
  const d = t.image.data, w = t.image.width, alt = d.slice(); for (const k of [...new Set(Array.from({ length: w }, (_, i) => Math.round(alt[(5 * w + i) * 4 + 2])))].sort((x, y) => x - y)) { if (!k) continue; for (let i = 0; i < w; i++) if (Math.round(alt[(5 * w + i) * 4 + 2]) === k) d[(5 * w + i) * 4 + 2] = 0; t.needsUpdate = true; out[`ohne ${k}`] = mal(); d.set(alt); t.needsUpdate = true; }
  return out;
}, !!process.env.NUR); console.log(s, JSON.stringify(r)); await b.close();
