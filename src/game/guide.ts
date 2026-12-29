import type { V3 } from '../core/math';
import type { MapDef, Road } from '../sim/maps/types';
import type { View } from '../sim/types';
import type { Act } from '../input/controls';
export interface Hint { id: string; text: string; p?: V3; act?: Act; sub?: string }
const mid = (a: V3, b: V3): V3 => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.9, (a[2] + b[2]) / 2];

/** Der eine nächste sinnvolle Handgriff. Merkt sich, was die Probe schon gezeigt hat. */
export class Guide {
  thrown = false; shaky = false; missed = false; surfed = false;
  event(k: string) { if (k === 'toss') this.thrown = true; if (k === 'wobble') this.shaky = true; if (k === 'coinmiss' || k === 'clang') this.missed = true; if (k === 'surf') this.surfed = true; if (k === 'divert') { this.missed = true; } }
  next(v: View, m: MapDef, me: string): Hint | null {
    const p = v.players.find((x) => x.id === me); if (!p) return null; const route = m.pieces.filter((x) => x.slot && x.slot.route === v.route && x.slot.needed), open = route.filter((x) => (v.slots[x.id]?.[0] ?? 1) !== 1);
    if (v.phase === 'prep') {
      if (v.coinState === 'air' || v.coinState === 'roll') return { id: 'zusehen', text: 'Sieh der Münze nach' };
      if (!this.thrown && v.coinHits === 0) return { id: 'wurf', text: 'Wirf eine Probemünze', act: 'muenze' };
      const hard = open.filter((x) => x.slot!.kind !== 'support' || this.shaky || v.coinHits > 0);
      if (hard.length) {
        const s = hard[0], cost = s.slot!.cost, dig = s.slot!.kind === 'dig';
        if (!dig && v.boards < cost) { const src = m.sources.filter((x) => (v.sources[x.id] ?? 0) < 1).sort((a, b) => d2(a.p, p.p) - d2(b.p, p.p))[0]; if (src) return { id: 'holz', text: `Holz abnagen: ${src.name}`, p: [src.p[0], src.p[1] + 1.2, src.p[2]] }; }
        const pos = mid(s.a, s.b); return { id: s.id, text: dig ? `Graben: ${s.slot!.name}` : s.slot!.kind === 'support' ? `Abstützen: ${s.slot!.name}` : `Schliessen: ${s.slot!.name}`, p: pos };
      }
      if (v.coinHits === 0) return { id: 'nochmal', text: 'Noch eine Probemünze', act: 'muenze' };
      return { id: 'tresor', text: 'Tresor öffnen', p: [m.lever.p[0], m.lever.p[1] + 1.5, m.lever.p[2]] };
    }
    if (v.phase === 'flow') {
      const br = m.pieces.find((x) => v.slots[x.id]?.[0] === 2 && !v.slots[x.id][3]); if (br) return { id: 'bruch', text: `Bruch: ${br.slot?.name ?? 'Rinne'}`, p: mid(br.a, br.b) };
      const lk = open.find((x) => x.slot!.kind !== 'support' && !v.slots[x.id][3]); if (lk) return { id: 'leck', text: `Leck: ${lk.slot!.name}`, p: mid(lk.a, lk.b) };
      const bend = m.pieces.find((x) => (v.slots[x.id]?.[2] ?? 0) > 0.25); if (bend) { const s = m.pieces.find((x) => x.id === bend.weak); return { id: 'biegt', text: 'Es biegt sich durch', p: mid(s?.a ?? bend.a, s?.b ?? bend.b) }; }
      if (v.stop < 0 && v.inflow > 0 && !this.surfed) return { id: 'surf', text: 'Auf die Schaufel: neben der Rinne springen', act: 'sprung' };
      return null;
    }
    return null;
  }
}
const d2 = (a: V3, b: V3) => (a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2;
/** Strassen, die an der nächsten Gabelung zur Wahl stehen */
export function fork(m: MapDef, v: View): { node: string; roads: Road[] } | null {
  if (!v.nav) return null; const open = m.roads.filter((r) => !r.needs || v.upgrades.includes(r.needs)); let here: Road | null = null, best = 99, idx = 0;
  for (const r of open) r.samples.forEach((s, i) => { const d = Math.hypot(s.p[0] - v.truck.p[0], s.p[2] - v.truck.p[2]) + Math.abs(s.p[1] - v.truck.p[1]); if (d < best) { best = d; here = r; idx = i; } }); if (!here) return null; const h = here as Road, s = h.samples[idx], on = s.t[0] * v.truck.v[0] + s.t[2] * v.truck.v[2] >= 0, node = on ? h.to : h.from, l = open.filter((r) => r !== h && !r.side && (r.from === node || r.to === node)); return l.length > 1 ? { node, roads: l } : null;
}
