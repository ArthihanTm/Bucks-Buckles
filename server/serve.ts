import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer, type IncomingMessage, type Server } from 'node:http';
import { extname, join, normalize, resolve, sep } from 'node:path';
import { WebSocketServer, type WebSocket } from 'ws';
import { PROTO, type Down, type Up } from '../src/net/protocol';
import { initPhysics } from '../src/sim/phys';
import { Rooms, type Conn, type Disk, type Room } from './room';

const TYPES: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.wasm': 'application/wasm', '.txt': 'text/plain; charset=utf-8' };
export interface Running { server: Server; rooms: Rooms; port: number; stop(): Promise<void> }

/** Startet Webseite und Spielserver auf einem Anschluss. Nur für vertraute Netze gedacht, ohne TLS und ohne Konten. */
export async function serve(o: { port: number; host: string; disk: Disk; web?: string }): Promise<Running> {
  await initPhysics(); const rooms = new Rooms(o.disk), root = o.web && existsSync(o.web) ? resolve(o.web) : '', tries = new Map<string, number[]>();
  const server = createServer((q, r) => {
    if (!root || (q.method !== 'GET' && q.method !== 'HEAD')) { r.writeHead(root ? 405 : 404, { 'content-type': 'text/plain; charset=utf-8' }); return r.end(root ? 'Nicht erlaubt' : 'Spielserver läuft. Die Webseite fehlt noch: zuerst «npm run build» ausführen.'); }
    let path = ''; try { path = decodeURIComponent(new URL(q.url ?? '/', 'http://x').pathname); } catch { r.writeHead(400); return r.end(); }
    let f = normalize(join(root, path)); if (f !== root && !f.startsWith(root + sep)) { r.writeHead(403); return r.end(); } if (path.endsWith('/') || f === root) f = join(f, 'index.html');
    if (!existsSync(f) || !statSync(f).isFile()) { r.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }); return r.end('Nicht gefunden'); }
    r.writeHead(200, { 'content-type': TYPES[extname(f)] ?? 'application/octet-stream', 'x-content-type-options': 'nosniff', 'cache-control': f.includes(`${sep}assets${sep}`) ? 'public, max-age=31536000, immutable' : 'no-cache' }); if (q.method === 'HEAD') return r.end(); createReadStream(f).pipe(r);
  });
  const wss = new WebSocketServer({ noServer: true, maxPayload: 4096, perMessageDeflate: { threshold: 1024, zlibDeflateOptions: { level: 1 } } });
  // Fremde Webseiten dürfen sich nicht im Hintergrund mit dem Server verbinden
  const same = (q: IncomingMessage) => { if (!q.headers.origin) return true; try { return new URL(q.headers.origin).host === q.headers.host; } catch { return false; } };
  server.on('upgrade', (q, sock, head) => { const p = (q.url ?? '').split('?')[0]; if (!p.endsWith('/ws') || !same(q)) { sock.write('HTTP/1.1 403 Forbidden\r\n\r\n'); return sock.destroy(); } wss.handleUpgrade(q, sock, head, (ws) => wss.emit('connection', ws, q)); });
  const alive = new WeakMap<WebSocket, number>();
  wss.on('connection', (ws: WebSocket, q: IncomingMessage) => {
    const ip = q.socket.remoteAddress ?? '', conn: Conn = { send: (s) => { if (ws.readyState === 1) ws.send(s); }, close: () => ws.close(4001, 'ersetzt'), load: () => ws.bufferedAmount }; let room: Room | null = null, id = '', left = 240, at = performance.now();
    const no = (why: string) => { conn.send(JSON.stringify({ t: 'nein', why } satisfies Down)); ws.close(4000, 'nein'); }; alive.set(ws, 0); ws.on('pong', () => alive.set(ws, 0)); const wait = setTimeout(() => { if (!room) ws.close(); }, 8000);
    ws.on('message', (raw, bin) => {
      const now = performance.now(); left = Math.min(240, left + (now - at) * 0.16); at = now; if (--left < 0) return ws.close(4008, 'zu viele Nachrichten'); if (bin) return ws.close(); let m: Up; try { m = JSON.parse(String(raw)) as Up; } catch { return ws.close(); } if (!m || typeof m !== 'object') return;
      if (room) return room.handle(id, m as unknown as Record<string, unknown>); if (m.t !== 'hi') return;
      if (m.v !== PROTO) return no('Diese Seite ist älter als der Server. Bitte neu laden.');
      if (m.code !== null) { const l = (tries.get(ip) ?? []).filter((x) => now - x < 60000); if (l.length >= 12) return no('Zu viele falsche Codes. Warte eine Minute.'); const r = rooms.find(m.code); if (!r) { l.push(now); tries.set(ip, l); return no('Diesen Raum gibt es nicht. Prüfe den Code.'); } room = r; }
      else { if (rooms.open.size >= 24) return no('Der Server hat schon 24 offene Räume.'); room = rooms.make(); }
      const j = room.join(conn, { name: m.name, temper: m.temper, key: m.key, again: m.again === true }); if (typeof j === 'string') { room = null; return no(j); } id = j.id; clearTimeout(wait);
    });
    ws.on('close', () => { clearTimeout(wait); room?.leave(id, conn); room = null; }); ws.on('error', () => {});
  });
  const beat = setInterval(() => { for (const ws of wss.clients) { const n = (alive.get(ws) ?? 0) + 1; if (n > 3) { ws.terminate(); continue; } alive.set(ws, n); ws.ping(); } }, 2500);
  let t = performance.now(); const tick = setInterval(() => { const n = performance.now(), dt = (n - t) / 1000; t = n; rooms.tick(dt); }, 5);
  await new Promise<void>((ok, bad) => { server.once('error', bad); server.listen(o.port, o.host, () => ok()); }); const a = server.address();
  return { server, rooms, port: typeof a === 'object' && a ? a.port : o.port, stop: async () => { clearInterval(beat); clearInterval(tick); for (const r of rooms.open.values()) r.save(); for (const ws of wss.clients) ws.terminate(); await new Promise<void>((ok) => { wss.close(() => server.close(() => ok())); server.closeAllConnections(); }); } };
}
