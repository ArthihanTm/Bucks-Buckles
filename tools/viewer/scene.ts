/** Prüfbild einer Spielszene: ?s=strom&t=0.5&yaw=&pitch=&gas=1&steer=0 */
import { initPhysics } from '../../src/sim/phys';
import { World } from '../../src/sim/world';
import { STATES } from '../../src/game/states';
import { loadModels } from '../../src/render/models';
import { Stage } from '../../src/render/stage';
import { U } from '../../src/render/uber';
const q = new URLSearchParams(location.search), n = (k: string, d = 0) => +(q.get(k) ?? d), S = STATES[q.get('s') ?? 'hof'];
await initPhysics(); await loadModels('/');
const w = new World({ map: S.map, seed: 1, upgrades: (q.get('up')?.split(',') ?? S.upgrades ?? []) as [], vehicle: (q.get('veh') ?? S.vehicle ?? 'pickup') as 'pickup', run: 't' }); for (let i = 0; i < n('p', 1); i++) w.addPlayer(i ? `p${i}` : 'ich', 'Biber', i); S.make(w);
const st = new Stage(document.getElementById('c') as HTMLCanvasElement, { quality: n('q', 1) as 1, calm: false }); let v = w.view(); st.load(w.map, v, 'ich'); for (const e of w.takeEvents()) if (n('ev')) st.handle(e, v);
const I = w.players[0].input; I.yaw = q.has('yaw') ? n('yaw') : I.yaw; I.pitch = n('pitch'); I.gas = n('gas'); I.steer = n('steer'); I.brake = n('brake'); I.mz = n('mz'); I.kelle = q.has('kelle');
for (let i = 0, N = Math.round(n('t', 0.6) * 60); i < N; i++) { w.step(); v = w.view(); for (const e of w.takeEvents()) st.handle(e, v); st.frame(v, 1 / 60, { yaw: v.players[0].mode === 'seat' ? 0 : I.yaw, pitch: I.pitch, back: q.has('back') }); }
if (q.has('cam')) { const [x, y, z, a, b, c] = q.get('cam')!.split(',').map(Number); st.rig.cam.position.set(x, y, z); st.rig.cam.lookAt(a, b, c); st.rig.cam.updateMatrixWorld(); st.land.grass?.update(st.rig.cam.position, true); st.land['lodI'] = 0; st.land['lod'](st.rig.cam.position); st.draw(); } // einmal zeichnen, damit Nah- und Fernfassungen zur neuen Kamera passen
(window as unknown as Record<string, unknown>).szene = { st, w, tafel: U.uMat.value }; // für Messungen aus der Konsole
const t0 = performance.now(); st.draw(); st.gl.getContext().finish(); console.log('STAT', JSON.stringify({ phase: v.phase, tri: st.gl.info.render.triangles, calls: st.gl.info.render.calls, ms: Math.round(performance.now() - t0), geld: v.money })); document.title = 'fertig';
