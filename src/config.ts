/** Alle Startwerte an einem Ort. Änderungen hier brauchen einen Blick auf tests/ und DESIGN.md. */
export const SIM_HZ = 60;
export const DT = 1 / SIM_HZ;
export const KMH = 3.6;

export type VehicleId = 'pickup' | 'van' | 'police' | 'car';
export type MapId = 'smalltown' | 'downtown' | 'home';
export type UpgradeId = 'buckle2' | 'mill' | 'sucker' | 'sideboards' | 'van';

export const MONEY = {
  /** Wert einer sichtbaren Münzgruppe im Strom */
  groupValue: { smalltown: 60, downtown: 80, home: 60 } as Record<MapId, number>,
  strapBase: 6000,
  strapSecond: 12000,
};

export const HEIST = {
  smalltown: { main: { value: 18000, seconds: 12, tail: 8 }, bonus: { value: 12000, seconds: 8, tail: 8 }, police: 1 },
  downtown: { main: { value: 24000, seconds: 12, tail: 8 }, bonus: { value: 16000, seconds: 8, tail: 8 }, police: 2 },
} as const;

export const UPGRADES: Record<UpgradeId, { price: number; name: string; effect: string }> = {
  buckle2: { price: 6000, name: 'Zweite Schnalle', effect: '12\u2019000 $ statt 6\u2019000 $ sind festgezurrt.' },
  mill: { price: 8000, name: 'Mühle reparieren', effect: 'Das Wasser läuft wieder, die Mühlenbrücke senkt sich. Downtown wird erreichbar.' },
  sucker: { price: 10000, name: 'Breiter Sauger', effect: 'Holt Haufen aus 5 statt 2 Metern zurück.' },
  sideboards: { price: 12000, name: 'Höhere Bordwände', effect: 'Pickup trägt 35\u2019000 $, höchstens 42\u2019000 $.' },
  van: { price: 24000, name: 'Delivery Van', effect: 'Zweites Fahrzeug: 40\u2019000 $, höchstens 48\u2019000 $. Wendig, aber kopflastig.' },
};

export interface VehicleSpec {
  nominal: number; max: number;
  mass: number; comY: number;
  accel: number; brake: number; vmax: number;
  /** maximale Querbeschleunigung, aus der die Lenkwinkel folgen (m/s²) */
  latMax: number; steerMax: number;
  wheelBase: number; track: number; wheelR: number;
  springHz: number; damping: number;
  half: [number, number, number]; bodyY: number;
  /** low: Höhe der Ladeseite, solange die Klappe unten ist */
  bed: { x: number; z0: number; z1: number; floor: number; rim: number; low: number };
}

export const VEHICLES: Record<VehicleId, VehicleSpec> = {
  pickup: {
    nominal: 25000, max: 30000, mass: 1300, comY: 0.62, accel: 6.6, brake: 10.4, vmax: 26, latMax: 8.6, steerMax: 0.58,
    wheelBase: 3.9, track: 2.3, wheelR: 0.52, springHz: 1.75, damping: 0.42, half: [1.16, 0.42, 2.72], bodyY: 0.98,
    bed: { x: 1.1, z0: 0.12, z1: 2.6, floor: 0.88, rim: 1.44, low: 1.44 },
  },
  van: {
    nominal: 40000, max: 48000, mass: 1500, comY: 0.86, accel: 5.8, brake: 9.6, vmax: 24, latMax: 7.6, steerMax: 0.72,
    wheelBase: 3.1, track: 2.1, wheelR: 0.48, springHz: 1.45, damping: 0.36, half: [1.12, 0.44, 2.5], bodyY: 0.94,
    bed: { x: 1.05, z0: -0.3, z1: 2.4, floor: 0.86, rim: 1.75, low: 1.36 },
  },
  police: {
    nominal: 1, max: 1, mass: 1100, comY: 0.5, accel: 8.0, brake: 11, vmax: 30, latMax: 9.4, steerMax: 0.62,
    wheelBase: 2.3, track: 1.8, wheelR: 0.42, springHz: 2.0, damping: 0.5, half: [0.95, 0.42, 1.75], bodyY: 0.86,
    bed: { x: 0, z0: 0, z1: 0, floor: 0, rim: 0, low: 0 },
  },
  car: {
    nominal: 1, max: 1, mass: 1000, comY: 0.5, accel: 4.5, brake: 9, vmax: 16, latMax: 8, steerMax: 0.62,
    wheelBase: 2.3, track: 1.8, wheelR: 0.42, springHz: 1.9, damping: 0.5, half: [0.92, 0.45, 1.75], bodyY: 0.88,
    bed: { x: 0, z0: 0, z1: 0, floor: 0, rim: 0, low: 0 },
  },
};
export const SIDEBOARDS = { nominal: 35000, max: 42000, rimExtra: 0.5 };

export const LOAD = { accel: 0.4, brake: 0.3, grip: 0.12 };

/** Verlustsätze in ganzen Prozent, Grenzen in km/h */
export const DAMAGE = {
  tiers: [
    { below: 10, pct: 1, name: 'Leichter Rempler' },
    { below: 25, pct: 4, name: 'Spürbarer Aufprall' },
    { below: 45, pct: 10, name: 'Schwerer Aufprall' },
    { below: Infinity, pct: 20, name: 'Volltreffer' },
  ],
  /** Büsche und Mais: so viel zählt die Aufprallgeschwindigkeit */
  soft: 0.6,
  rollover: 40,
  separation: 0.25,
  /** Meter, die das Fahrzeug vom letzten Berührpunkt weg sein muss, bevor derselbe Gegenstand erneut zählt */
  clearance: 0.7,
  accidentWindow: 3,
  curveOverflow: 2,
  landingOverflow: 5,
  landingSpeed: 5.2,
};

export const PILES = { max: 3, life: 8, armTime: 0.6, armDistance: 2.4, driveRadius: 1.0, reachBase: 2, reachWide: 5 };

export const POLICE = {
  arrestSpeed: 5 / KMH, arrestDistance: 6, arrestSeconds: 5,
  spawnDelay: 5, secondDelay: 11, respawnDistance: 95,
};

export const WALK = { speed: 5.4, accel: 38, jump: 5.2, gravity: 17, radius: 0.34, half: 0.28, reach: 2.7 };
export const BUILD = { startBoards: 6, boardLength: 2.4, digHits: 2, gnawSeconds: 0.9, loadLimit: 13, bendSeconds: 2.6, snap: 1.3 };

export const SURFACES = {
  road: { grip: 1.0 }, wood: { grip: 0.95 }, dirt: { grip: 0.86 }, grass: { grip: 0.72 }, corn: { grip: 0.62 }, concrete: { grip: 1.0 }, riverbed: { grip: 0.74 },
} as const;
export type SurfaceId = keyof typeof SURFACES;
