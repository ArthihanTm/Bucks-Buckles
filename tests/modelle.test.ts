import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { MODELS, parseModels } from '../src/render/models';
import { MAPS } from '../src/sim/maps';
import type { MapDef } from '../src/sim/maps/types';

const root = new URL('../', import.meta.url), read = (p: string) => readFileSync(new URL(p, root));
for (const f of ['crew', 'cars', 'welt', 'stadt']) { const b = read(`public/models/${f}.bbm`); Object.assign(MODELS, parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer) ?? {}); }

describe('Modelle', () => {
  it('jedes im Renderer fest benannte Modell liegt in den Dateien', () => {
    const used = new Map<string, string>(); for (const f of readdirSync(new URL('src/render/', root))) if (f.endsWith('.ts')) for (const m of read(`src/render/${f}`).toString().matchAll(/\b(?:make|solid|coinMesh|put)\((?:quality \? )?'([a-z_0-9]+)'/g)) used.set(m[1], f);
    expect(used.size).toBeGreaterThan(20); expect([...used].filter(([n]) => !MODELS[n])).toEqual([]);
  });
  it('jede Requisite und jedes Hindernis der Karten hat ein Modell', () => {
    for (const m of Object.values(MAPS) as MapDef[]) { const a = new Set([...m.props.map((p) => p.asset), ...m.obstacles.flatMap((o) => (o.asset && !o.hidden ? [o.asset] : []))]); expect([...a].filter((n) => !MODELS[n]), m.id).toEqual([]); }
  });
});
