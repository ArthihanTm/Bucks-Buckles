import type { MapId, UpgradeId, VehicleId } from '../config';
import type { Q4, V3 } from '../core/math';
import type { Bucket } from './ledger';
import type { PieceDef } from './maps/types';

export type Phase = 'prep' | 'flow' | 'decide' | 'board' | 'drive' | 'end' | 'home';
export type Tool = 'rinne' | 'wand' | 'schaufel' | 'zaehne';
export const TOOLS: Tool[] = ['rinne', 'wand', 'schaufel', 'zaehne'];
export interface Input {
  mx: number; mz: number; yaw: number; pitch: number;
  use: boolean; kelle: boolean; jump: boolean; hold: boolean;
  gas: number; brake: number; steer: number; hand: boolean; horn: boolean; suck: boolean; aim: number; brace: number;
}
export const idle = (): Input => ({ mx: 0, mz: 0, yaw: 0, pitch: 0, use: false, kelle: false, jump: false, hold: false, gas: 0, brake: 0, steer: 0, hand: false, horn: false, suck: false, aim: 0, brace: 0 });
export type Cmd =
  | { t: 'interact' } | { t: 'toss' } | { t: 'tool'; d: number } | { t: 'rotate' } | { t: 'undo' } | { t: 'reset' }
  | { t: 'flee' } | { t: 'bonus' } | { t: 'upright' } | { t: 'vote'; what: 'driver' | 'swap'; who: string } | { t: 'mark'; road: string | null }
  | { t: 'leave' } | { t: 'retry' } | { t: 'temper'; v: number } | { t: 'pull'; what: string };
export type EventKind = string;
export interface Ev { k: EventKind; p?: V3; v?: number; s?: string; who?: string; n?: number }

export interface PlayerView {
  id: string; name: string; temper: number; p: V3; yaw: number; v: V3; mode: 'foot' | 'surf' | 'slide' | 'seat'; seat: number; ground: boolean;
  tool: Tool; use: number; kelle: boolean; sealing: string; ghost: PieceDef | null; target: string; prompt: { id: string; text: string } | null;
  suck: number; brace: number; aim: number; on: boolean;
}
export interface CarView { id: string; kind: VehicleId; asset?: string; p: V3; q: Q4; v: V3; speed: number; steer: number; comp: number[]; spin: number[]; slip: number[]; brake: boolean; horn: boolean; rev: boolean; siren?: boolean }
export interface PileView { id: number; value: number; p: V3; age: number; pulled: boolean }
export interface View {
  t: number; map: MapId; phase: Phase; pt: number; seed: number; run: string;
  money: Record<Bucket, number>; released: number; cap: { nominal: number; max: number; strap: number };
  inflow: number; stop: number; bonus: boolean; bonusLeft: number; vaultOpen: number; vault2Open: number;
  route: 'A' | 'B'; boards: number; slots: Record<string, [state: number, prog: number, bend: number, hold: number]>; free: PieceDef[];
  sources: Record<string, number>; gold: number[]; coin: V3 | null; coinState: 'none' | 'air' | 'roll' | 'hit' | 'miss'; coinHits: number;
  players: PlayerView[]; truck: CarView; police: CarView[]; cars: CarView[]; piles: PileView[];
  cargo: { sx: number; sz: number; edge: number; h: string }; upgrades: UpgradeId[]; vehicle: VehicleId;
  /** pace: Tempo in m/s, mit dem die nächsten Kurven die Ladung noch halten */
  nav: { block: number; p: V3; d: number; turn: number; road: string; goal: number; pace: number } | null; block: number; arrest: number; chase: { d: number; a: number }[]; sign: number;
  /** umgefahrene Leitkegel, Nummern aus der Karte */
  down: number[];
  votes: { flee: string[]; bonus: string[]; driver: Record<string, string> }; driver: string; result: Result | null; mark: string | null; vans: CarView | null;
}
export interface Result { kind: 'paid' | 'busted' | 'empty' | 'quit'; loaded: number; thrown: number; back: number; paid: number; worst: number; worstBy: string; seconds: number; hits: number; run: string; clean: boolean; map: MapId; bonus: boolean }
