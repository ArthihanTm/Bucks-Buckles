import type { SurfaceId } from '../config';
import { mul, add, xyz, yawQ, type V3 } from '../core/math';
import type { MapDef, ObstacleDef, Road } from './maps/types';
import { GROUPS, RAPIER } from './phys';

const axisCells = (lo: number, hi: number, f0: number, f1: number, fine: number, coarse: number) => {
  const out: number[] = [];
  const seg = (a: number, b: number, c: number) => { const n = Math.max(1, Math.round((b - a) / c)); for (let i = 0; i < n; i++) out.push(a + ((b - a) * i) / n); };
  seg(lo, f0, coarse); seg(f0, f1, fine); seg(f1, hi, coarse); out.push(hi);
  return out;
};
export interface TerrainMesh { xs: number[]; zs: number[]; pos: Float32Array; idx: Uint32Array }
const cache = new Map<string, TerrainMesh>();
/** Gitter mit feiner Auflösung am Ladeplatz. Bild und Kollision verwenden dieselben Dreiecke. */
export function terrainMesh(m: MapDef): TerrainMesh {
  const c = cache.get(m.id); if (c) return c;
  const [x0, x1, z0, z1] = m.bounds, [fx0, fx1, fz0, fz1] = m.fine;
  const xs = axisCells(x0, x1, fx0, fx1, m.fineCell, m.cell), zs = axisCells(z0, z1, fz0, fz1, m.fineCell, m.cell);
  const nx = xs.length, nz = zs.length, pos = new Float32Array(nx * nz * 3), idx = new Uint32Array((nx - 1) * (nz - 1) * 6);
  let k = 0;
  for (const z of zs) for (const x of xs) { pos[k++] = x; pos[k++] = m.height(x, z); pos[k++] = z; }
  k = 0;
  for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = j * nx + i, b = a + 1, d = a + nx, e = d + 1;
    idx[k++] = a; idx[k++] = d; idx[k++] = b; idx[k++] = b; idx[k++] = d; idx[k++] = e;
  }
  const t = { xs, zs, pos, idx }; cache.set(m.id, t);
  return t;
}
/** Fahrbahnband. off und w erlauben schmalere Bänder für Markierungen. */
export function ribbon(r: Road, w = r.w, lift = 0, from = 0, to = r.length, off = 0) {
  const S = r.samples.filter((s) => s.s >= from - 1e-6 && s.s <= to + 1e-6), pos = new Float32Array(S.length * 6), idx = new Uint32Array((S.length - 1) * 6);
  S.forEach((s, i) => {
    const l = add(s.p, mul(s.n, off - w)), q = add(s.p, mul(s.n, off + w));
    pos.set([l[0], l[1] + lift, l[2], q[0], q[1] + lift, q[2]], i * 6);
    if (i < S.length - 1) { const a = i * 2; idx.set([a, a + 1, a + 2, a + 2, a + 1, a + 3], i * 6); }
  });
  return { pos, idx, S };
}
export interface StaticWorld {
  surfaces: Map<number, SurfaceId>;
  terrain: number;
  obstacles: Map<string, { def: ObstacleDef; col: RAPIER.Collider }[]>;
  idOf: Map<number, string>;
}
export function obstacleCollider(world: RAPIER.World, o: ObstacleDef) {
  const d = o.shape === 'cyl' ? RAPIER.ColliderDesc.cylinder(o.s[1] / 2, o.s[0]).setTranslation(o.p[0], o.p[1] + o.s[1] / 2, o.p[2])
    : RAPIER.ColliderDesc.cuboid(o.s[0], o.s[1], o.s[2]).setTranslation(...o.p);
  const q = yawQ(o.yaw ?? 0);
  return world.createCollider(d.setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }).setCollisionGroups(GROUPS.solid).setFriction(0.3).setRestitution(0.2).setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS));
}
export function buildStatic(world: RAPIER.World, m: MapDef, open: (r: Road) => boolean): StaticWorld {
  const surfaces = new Map<number, SurfaceId>(), obstacles: StaticWorld['obstacles'] = new Map(), idOf = new Map<number, string>();
  const t = terrainMesh(m);
  const tc = world.createCollider(RAPIER.ColliderDesc.trimesh(t.pos, t.idx).setFriction(0.7).setCollisionGroups(GROUPS.ground));
  for (const r of m.roads) {
    if (!open(r)) continue;
    const g = ribbon(r);
    surfaces.set(world.createCollider(RAPIER.ColliderDesc.trimesh(g.pos, g.idx).setFriction(0.6).setCollisionGroups(GROUPS.ground)).handle, r.surface);
  }
  for (const b of m.boxes ?? []) {
    const q = yawQ(b.yaw ?? 0);
    surfaces.set(world.createCollider(RAPIER.ColliderDesc.cuboid(...b.s).setTranslation(...b.p).setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }).setFriction(0.6).setCollisionGroups(GROUPS.ground)).handle, b.surface);
  }
  for (const o of m.obstacles) {
    if (o.group || o.kind === 'cone') continue;
    addObstacle(world, { surfaces, terrain: tc.handle, obstacles, idOf }, o);
  }
  // Kartenrand: hält das Fahrzeug, zählt aber nicht als Anstoss
  const [x0, x1, z0, z1] = m.bounds, e = 2;
  for (const [x, z, a, b] of [[x0 + 5, (z0 + z1) / 2, e, (z1 - z0) / 2], [x1 - 5, (z0 + z1) / 2, e, (z1 - z0) / 2], [(x0 + x1) / 2, z0 + 5, (x1 - x0) / 2, e], [(x0 + x1) / 2, z1 - 5, (x1 - x0) / 2, e]] as const)
    world.createCollider(RAPIER.ColliderDesc.cuboid(a, 60, b).setTranslation(x, 0, z).setFriction(0).setCollisionGroups(GROUPS.solid));
  return { surfaces, terrain: tc.handle, obstacles, idOf };
}
export function addObstacle(world: RAPIER.World, st: StaticWorld, o: ObstacleDef) {
  const col = obstacleCollider(world, o), l = st.obstacles.get(o.id) ?? [];
  l.push({ def: o, col }); st.obstacles.set(o.id, l); st.idOf.set(col.handle, o.id);
}
export function removeObstacle(world: RAPIER.World, st: StaticWorld, id: string) {
  for (const { col } of st.obstacles.get(id) ?? []) { st.idOf.delete(col.handle); world.removeCollider(col, false); }
  st.obstacles.delete(id);
}
export function groundAt(world: RAPIER.World, x: number, y: number, z: number, groups = GROUPS.rayGround): { y: number; n: V3; h: number } | null {
  const h = world.castRayAndGetNormal(new RAPIER.Ray(xyz([x, y, z]), { x: 0, y: -1, z: 0 }), 80, true, undefined, groups);
  return h ? { y: y - h.timeOfImpact, n: [h.normal.x, h.normal.y, h.normal.z], h: h.collider.handle } : null;
}
