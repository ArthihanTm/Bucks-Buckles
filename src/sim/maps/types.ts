import type { MapId, SurfaceId } from '../../config';
import type { V3 } from '../../core/math';

export interface RoadDef {
  /** führt nicht zum Versteck, steht deshalb nicht zur Wahl */
  side?: boolean;
  id: string; from: string; to: string;
  /** Stützpunkte [x, z, y] */
  pts: [number, number, number][];
  w: number; surface: SurfaceId;
  /** Brücke oder Rampe: das Gelände darunter bleibt, wie es ist */
  deck?: boolean;
  /** erst nach diesem Kauf befahrbar */
  needs?: 'mill';
  /** Gewicht für die Wegwahl der Anzeige und der Streifen */
  cost?: number;
  paint?: 'centre' | 'none';
}
export interface RoadSample { p: V3; t: V3; n: V3; s: number }
export interface Road extends RoadDef { samples: RoadSample[]; length: number }

/** Ein Stück Rinne. Kollision, Bild und Probemünze benutzen dieselbe Geometrie. */
export interface PieceDef {
  id: string; a: V3; b: V3; w: number;
  /** Wandhöhe links und rechts, in Fliessrichtung gesehen */
  l: number; r: number;
  /** Prallwand am Ende */
  end?: number;
  floor?: boolean;
  mat: 'wood' | 'earth' | 'pipe' | 'concrete' | 'board';
  /** offene Stelle, die der Spieler schliesst */
  slot?: { kind: 'wall' | 'floor' | 'support' | 'dig'; cost: number; name: string; route: 'A' | 'B'; needed: boolean };
  /** wackelt schon bei der Probe und bricht unter Druck, wenn die genannte Stütze fehlt */
  weak?: string;
  /** gehört baulich zu einer anderen Stelle und entsteht mit ihr */
  link?: string;
  /** Rohrdeckel */
  roof?: boolean;
}
export interface SourceDef { id: string; p: V3; yaw: number; boards: number; name: string; kind: string; opens?: string; radius: number }
export interface ObstacleDef {
  id: string; kind: string; shape: 'box' | 'cyl'; p: V3; yaw?: number; s: V3;
  /** Kollider verschwindet, wenn diese Quelle abgebaut wurde */
  source?: string; asset?: string; scale?: number; soft?: boolean; hidden?: boolean;
  /** nur aktiv, wenn gebraucht (Sperren, Werbeschild) */
  group?: string; dynamic?: 'sign';
  /** nur solange dieser Kauf fehlt */
  unless?: 'mill';
  /** gehört zur Requisite mit dieser Nummer: sie reagiert auf den Aufprall */
  prop?: number;
}
export interface PropDef { asset: string; p: V3; yaw: number; s: number }
export interface RouteDef { cars: { path: { road: string; rev?: boolean; off?: number }[]; speed: number; asset: string; start: number;
  /** fährt erst los, wenn diese Holzquelle abgebaut ist */
  needs?: string;
  /** wartet hier, bis die Flucht beginnt */
  hold?: { road: string; s: number } }[] }
/** Bremsspur von from bis to (Meter), wandert quer vom Versatz a zum Versatz b */
export interface SkidDef { road: string; from: number; to: number; a: number; b: number }
export interface MapDef {
  id: MapId; name: string;
  bounds: [number, number, number, number];
  fine: [number, number, number, number]; fineCell: number; cell: number;
  height: (x: number, z: number) => number;
  /** Untergrund abseits der Strassen */
  ground: (x: number, z: number) => SurfaceId;
  roads: Road[];
  truck: { p: V3; yaw: number };
  spawn: V3; spawnYaw: number;
  mouths: Record<'A' | 'B', { p: V3; v: V3 }>;
  vault: { p: V3; yaw: number }; vault2: { p: V3; yaw: number };
  lever: { p: V3 }; diverter: { p: V3 };
  barrel?: V3;
  pieces: PieceDef[];
  sources: SourceDef[];
  obstacles: ObstacleDef[];
  props: PropDef[];
  gate: { p: V3; yaw: number; half: number };
  startNode: string; goalNode: string;
  police: { p: V3; yaw: number }[];
  traffic: RouteDef['cars'];
  roadblocks: { id: string; road: string; at: number; side: 1 | -1 }[];
  routeNames: { A: string; B: string };
  /** offene Erde statt Wiese, 0 bis 1 (nur Bild) */
  soil?: (x: number, z: number) => number;
  /** Bachlauf, der nach der Reparatur der Mühle Wasser führt (nur Bild) */
  water?: { pts: [number, number, number][]; y: number };
  /** Stadt: Randsteine statt Schotter */
  city?: boolean;
  /** Pflaster statt Wiese, 0 bis 1 (nur Bild) */
  pave?: (x: number, z: number) => number;
  /** Strassen, die am Ende in einem Tunnel verschwinden */
  tunnels?: string[];
  /** alte Bremsspuren (nur Bild) */
  skids?: SkidDef[];
  /** Bretter zu Beginn */
  boards?: number;
  stations?: { id: string; p: V3; yaw: number; name: string }[];
  boxes?: { id: string; p: V3; s: V3; yaw?: number; surface: SurfaceId }[];
}
