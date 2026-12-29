import { networkInterfaces } from 'node:os';
import { join } from 'node:path';
import { Files } from './disk';
import { serve } from './serve';

const lan = process.argv.includes('--lan'), port = Number(process.env.PORT ?? 8787), host = process.env.HOST ?? (lan ? '0.0.0.0' : '127.0.0.1'), dir = process.env.DATEN ?? join(process.cwd(), 'server-data');
try {
  const s = await serve({ port, host, disk: new Files(dir), web: join(process.cwd(), 'dist') });
  console.log(`Bucks & Buckles läuft auf http://localhost:${s.port}`);
  if (lan) for (const l of Object.values(networkInterfaces())) for (const a of l ?? []) if (a.family === 'IPv4' && !a.internal) console.log(`Im selben Netz: http://${a.address}:${s.port}`);
  if (!lan) console.log('Nur auf diesem Computer erreichbar. Für andere im selben Netz: npm run server -- --lan');
  console.log(`Crew-Stände liegen in ${dir}`);
  let ending = false; for (const k of ['SIGINT', 'SIGTERM'] as const) process.on(k, () => { if (ending) return; ending = true; void s.stop().then(() => process.exit(0)); });
} catch (e) { console.error((e as NodeJS.ErrnoException).code === 'EADDRINUSE' ? `Anschluss ${port} ist belegt. Mit PORT=8788 npm run server einen anderen wählen.` : e); process.exit(1); }
