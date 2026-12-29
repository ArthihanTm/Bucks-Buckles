// Ganze Flucht über echte WebSockets in Echtzeit, Eingaben gehen durch die Leitung. npx tsx tools/pruefung/leitung.ts <clients> [ms je Richtung]
import { mkdtempSync, rmSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
import { WebSocket } from 'ws';
import { Files } from '../../server/disk'; import { serve } from '../../server/serve';
import { NetSession } from '../../src/net/client'; import { BUCKETS } from '../../src/sim/ledger'; import { idle } from '../../src/sim/types';
import { drive } from '../../tests/bot';
const N = +(process.argv[2] ?? 2), late = +(process.argv[3] ?? 0), dir = mkdtempSync(join(tmpdir(), 'bb-')), s = await serve({ port: 0, host: '127.0.0.1', disk: new Files(dir) }), url = `ws://127.0.0.1:${s.port}/ws`; let bytes = 0, packs = 0;
const mk = (u: string) => { const w = new WebSocket(u), o = { onopen: null as null | (() => void), onmessage: null as null | ((e: unknown) => void), onclose: null as null | ((e: unknown) => void), onerror: null, get readyState() { return w.readyState; }, send: (d: string) => void setTimeout(() => w.readyState === 1 && w.send(d), late), close: () => w.close() }; w.on('open', () => o.onopen?.()); w.on('message', (d) => { const data = String(d); bytes += data.length; packs++; setTimeout(() => o.onmessage?.({ data }), late); }); w.on('close', (code) => o.onclose?.({ code })); w.on('error', () => {}); return o as never; };
const c: NetSession[] = []; for (let i = 0; i < N; i++) c.push(await new NetSession(url, { code: c[0]?.code ?? null, name: `Biber ${i + 1}`, temper: i, key: '' }, mk).open());
const room = s.rooms.open.get(c[0].code)!, w = room.world; w.led.release(17880); w.led.move('flow', 'loose', 17880); w.phase = 'decide'; await new Promise((r) => setTimeout(r, 300)); c.forEach((x) => x.command({ t: 'flee' }));
let uneven = 0, checks = 0, ms = 0, n = 0; const step = room.world.step.bind(w); w.step = () => { const t = performance.now(); step(); ms += performance.now() - t; n++; };
const t0 = performance.now(), sent = { ...idle() }; bytes = packs = 0; while (w.phase !== 'end' && performance.now() - t0 < 110000) {
  const p = w.player(c[0].me)!, keep = { ...p.input }; if (w.phase === 'drive') { drive(w, 12, c[0].me); Object.assign(sent, p.input); p.input = keep; } c.forEach((x, i) => { x.input(i ? { ...idle(), suck: true, brace: 1 } : sent); x.update(); });
  if (Math.random() < 0.1) { checks++; const v = c.map((x) => x.newest).filter((v) => v.phase === 'drive'); for (const x of v) if (BUCKETS.reduce((a, k) => a + x.money[k], 0) !== x.released) uneven++; } await new Promise((r) => setTimeout(r, 8)); }
const sec = (performance.now() - t0) / 1000; await new Promise((r) => setTimeout(r, 400 + late * 2));
console.log(`${N} Clients, ${late * 2} ms Umlauf dazu: ${w.result?.kind} ${w.result?.paid} $ in ${w.result?.seconds} s | gesehen ${c.map((x) => x.newest.result?.paid).join('/')} | Kasse ${c.map((x) => x.career?.balance).join('/')} | Bilanzfehler ${uneven} von ${checks} | ${(bytes / sec / N / 1024).toFixed(0)} KB/s und ${(packs / sec / N).toFixed(0)} Pakete/s je Client | Schritt ${(ms / n).toFixed(2)} ms | Puffer ${c.map((x) => (x.delay * 1000).toFixed(0)).join('/')} ms`);
c.forEach((x) => x.dispose()); await s.stop(); rmSync(dir, { recursive: true, force: true }); process.exit(0);
