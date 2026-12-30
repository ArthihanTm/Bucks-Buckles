import { DT, LOAD, SURFACES, VEHICLES, type SurfaceId, type VehicleId, type VehicleSpec } from '../config';
import { add, axis, clamp, cross, dot, fwd, len, mul, norm, qmul, rot, sub, v3, xyz, yawQ, type Q4, type V3 } from '../core/math';
import { GROUPS, RAPIER } from './phys';

export interface DriveInput { throttle: number; brake: number; steer: number; hand: boolean }
export interface Wheel { x: number; z: number; front: boolean; comp: number; contact: boolean; spin: number; slip: number; surface: SurfaceId; load: number }

/** Karosserie als Starrkörper, vier Federbeine als Strahlen. Lenkung, Reifen und Bremse rechnen in m/s². */
export class Vehicle {
  body: RAPIER.RigidBody;
  spec: VehicleSpec;
  colliders: RAPIER.Collider[] = [];
  private flap: RAPIER.Collider | null = null;
  wheels: Wheel[] = [];
  steer = 0;
  /** Lastanteil = Bordwert / Nennkapazität */
  r = 0;
  /** Schwerpunkt der Schüttung, -1 bis 1 */
  loadX = 0; loadZ = 0;
  speed = 0; // vorwärts, m/s
  accLocal: V3 = [0, 0, 0];
  vel: V3 = [0, 0, 0]; ang: V3 = [0, 0, 0];
  preVel: V3 = [0, 0, 0]; preAng: V3 = [0, 0, 0];
  airTime = 0; fallSpeed = 0; landed = 0;
  grounded = 0;
  reverse = false; brakeReleased = true;
  safe: { p: V3; yaw: number } = { p: [0, 0, 0], yaw: 0 };
  private safeT = 0;
  private k: number; private c: number; private rest: number;

  constructor(private world: RAPIER.World, readonly kind: VehicleId, pos: V3, yaw: number, rimExtra = 0, readonly npc = false) {
    const s = (this.spec = VEHICLES[kind]);
    const q = yawQ(yaw);
    this.body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(...pos).setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] })
      .setAdditionalMassProperties(s.mass, { x: 0, y: s.comY, z: 0.1 }, { x: s.mass * 1.15, y: s.mass * 1.55, z: s.mass * 0.62 }, { x: 0, y: 0, z: 0, w: 1 })
      .setAngularDamping(0.7).setLinearDamping(0.04).setCanSleep(false).setCcdEnabled(!npc));
    const add_ = (d: RAPIER.ColliderDesc, groups: number, events = true) => {
      d.setDensity(0).setCollisionGroups(groups).setFriction(0.32).setRestitution(0.12);
      if (events) d.setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS);
      const c = world.createCollider(d, this.body);
      this.colliders.push(c);
      return c;
    };
    const [hx, hy, hz] = s.half, grp = npc ? GROUPS.npc : GROUPS.vehicle;
    add_(RAPIER.ColliderDesc.roundCuboid(hx - 0.16, hy - 0.16, hz - 0.16, 0.16).setTranslation(0, s.bodyY, 0), grp);
    // Achsen und Räder: niedrige Stümpfe, Steine und Bänke rutschen nicht unter dem Wagen durch. Der Boden zählt hier nicht.
    add_(RAPIER.ColliderDesc.cuboid(hx - 0.14, 0.17, hz - 0.12).setTranslation(0, 0.44, 0), npc ? GROUPS.axleNpc : GROUPS.axle);
    // Kabine beziehungsweise Aufbau
    if (kind === 'pickup') add_(RAPIER.ColliderDesc.roundCuboid(0.86, 0.7, 0.62, 0.12).setTranslation(0, 2.0, -0.72), grp);
    else if (kind === 'van') { add_(RAPIER.ColliderDesc.roundCuboid(0.9, 0.85, 0.95, 0.12).setTranslation(0, 2.35, -1.35), grp); add_(RAPIER.ColliderDesc.roundCuboid(0.95, 0.12, 1.3, 0.12).setTranslation(0, 3.05, 1.05), grp); }
    else add_(RAPIER.ColliderDesc.roundCuboid(0.62, 0.32, 0.8, 0.12).setTranslation(0, 1.55, 0.05), grp);
    if (s.bed.x) {
      const b = s.bed, rim = b.rim + rimExtra, h = (rim - b.floor) / 2, y = (rim + b.floor) / 2, zc = (b.z0 + b.z1) / 2, zl = (b.z1 - b.z0) / 2;
      const w = (x: number, yy: number, z: number, a: number, bb: number, c: number) => add_(RAPIER.ColliderDesc.cuboid(a, bb, c).setTranslation(x, yy, z).setFriction(0.5), GROUPS.bed, false);
      w(-b.x - 0.05, y, zc, 0.06, h, zl); w(b.x + 0.05, (b.low + b.floor) / 2, zc, 0.06, (b.low - b.floor) / 2, zl);
      if (rim > b.low) this.flap = w(b.x + 0.05, (rim + b.low) / 2, zc, 0.06, (rim - b.low) / 2, zl);
      w(0, y, b.z1 + 0.05, b.x, h, 0.06); w(0, y + 0.25, b.z0 - 0.05, b.x, h + 0.25, 0.06); w(0, b.floor - 0.05, zc, b.x, 0.06, zl);
    }
    for (const front of [true, false]) for (const sx of [-1, 1])
      this.wheels.push({ x: (sx * s.track) / 2, z: ((front ? -1 : 1) * s.wheelBase) / 2, front, comp: 0, contact: false, spin: 0, slip: 0, surface: 'road', load: 0 });
    const w0 = 2 * Math.PI * s.springHz;
    this.k = (s.mass / 4) * w0 * w0;
    this.c = 2 * s.damping * (s.mass / 4) * w0;
    this.rest = 1.0 + 9.81 / (w0 * w0);
    this.safe = { p: [...pos], yaw };
  }

  /** Ladeklappe zur Rinne hin: unten beim Beladen, oben während der Fahrt */
  set open(on: boolean) { if (this.flap && this.flap.isEnabled() === on) this.flap.setEnabled(!on); }
  get pos(): V3 { return v3(this.body.translation()); }
  get quat(): Q4 { const q = this.body.rotation(); return [q.x, q.y, q.z, q.w]; }
  get yaw() { const f = rot(this.quat, [0, 0, -1]); return Math.atan2(-f[0], -f[2]); }
  get up() { return rot(this.quat, [0, 1, 0]); }
  toWorld(p: V3): V3 { return add(this.pos, rot(this.quat, p)); }
  toLocal(p: V3): V3 { const q = this.quat; return rot([-q[0], -q[1], -q[2], q[3]], sub(p, this.pos)); }
  velAt(p: V3, pre = false): V3 {
    const c = v3(this.body.worldCom());
    return add(pre ? this.preVel : this.vel, cross(pre ? this.preAng : this.ang, sub(p, c)));
  }

  /** Vor world.step(). surfaceOf liefert den Untergrund zu einem Collider. */
  step(inp: DriveInput, surfaceOf: (h: number, x: number, z: number) => SurfaceId, parked = false) {
    const s = this.spec, b = this.body, q = this.quat, p = this.pos;
    const vNow = v3(b.linvel());
    this.accLocal = rot([-q[0], -q[1], -q[2], q[3]], mul(sub(vNow, this.vel), 1 / DT));
    this.vel = vNow; this.ang = v3(b.angvel());
    this.preVel = this.vel; this.preAng = this.ang;
    const f = rot(q, [0, 0, -1]), up = rot(q, [0, 1, 0]);
    this.speed = dot(this.vel, f);
    const v = this.speed;

    // Gang: bis zum Stillstand bremsen, Rückwärts erst nach erneutem Druck
    let throttle = clamp(inp.throttle, 0, 1), brake = clamp(inp.brake, 0, 1);
    if (brake < 0.05) this.brakeReleased = true;
    if (brake > 0.05 && this.brakeReleased && Math.abs(v) < 0.6) { this.reverse = true; this.brakeReleased = false; }
    else if (brake > 0.05 && v > 0.6) { this.brakeReleased = false; this.reverse = false; }
    if (throttle > 0.05) this.reverse = false;
    let drive = 0, stop = 0;
    if (throttle > 0) {
      if (v < -0.5) stop = s.brake;
      else drive = throttle * s.accel * Math.max(0, 1 - Math.pow(Math.max(0, v) / s.vmax, 2.2));
    }
    if (brake > 0) {
      if (this.reverse) drive = -brake * s.accel * 0.62 * Math.max(0, 1 + v / 7);
      else stop = Math.max(stop, brake * s.brake);
    }
    if (parked) { drive = 0; stop = s.brake; }
    else if (!throttle && !brake) stop = Math.max(stop, 0.9 + Math.abs(v) * 0.03);
    drive /= 1 + LOAD.accel * this.r;
    stop /= 1 + LOAD.brake * this.r;

    // Lenkung: der Einschlag folgt aus der erlaubten Querbeschleunigung
    const vv = Math.max(Math.abs(v), 3);
    const lim = Math.min(s.steerMax, Math.atan((s.wheelBase * s.latMax * 1.12) / (vv * vv)));
    const target = clamp(inp.steer, -1, 1) * lim;
    const rate = (Math.sign(target) !== Math.sign(this.steer) ? 5.2 : 3.1) * DT;
    this.steer += clamp(target - this.steer, -rate, rate);

    const share = s.mass / 4;
    let contacts = 0;
    const F: [V3, V3][] = [];
    for (const w of this.wheels) {
      const top: V3 = add(p, rot(q, [w.x, 1.0 + 0.35, w.z]));
      const hit = this.world.castRayAndGetNormal(new RAPIER.Ray(xyz(top), xyz(mul(up, -1))), this.rest + 0.35 + 0.1, true, undefined, GROUPS.rayGround, undefined, b);
      const prev = w.comp;
      if (!hit || up[1] < 0.15) { w.contact = false; w.comp *= 0.8; w.load = 0; w.slip *= 0.9; w.spin += (v / s.wheelR) * DT; continue; }
      const dist = hit.timeOfImpact - 0.35;
      const comp = clamp(this.rest - dist, 0, 0.55);
      w.contact = true; contacts++;
            const cv = prev > 0 || comp > 0 ? (comp - prev) / DT : 0;
      let N = this.k * comp + this.c * clamp(cv, -3, 4);
      if (comp > 0.42) N += (comp - 0.42) * this.k * 6;
      N = Math.max(0, N);
      w.comp = comp; w.load = N;
      const n = v3(hit.normal);
      const cp = add(top, mul(up, -hit.timeOfImpact));
      w.surface = surfaceOf(hit.collider.handle, cp[0], cp[2]);
      const vc = this.velAt(cp);
      const dirQ = w.front ? qmul(q, axis([0, 1, 0], -this.steer)) : q;
      let fd = rot(dirQ, [0, 0, -1]); fd = norm(sub(fd, mul(n, dot(fd, n))));
      const sd = cross(fd, n);
      const vl = dot(vc, sd), vf = dot(vc, fd);
      const grip = SURFACES[w.surface].grip / (1 + LOAD.grip * this.r);
      const cap = Math.min(N, share * 9.81 * 1.7) * 1.02 * grip;
      let lat = -(vl * share * 0.82) / DT * 0.5;
      const rearHand = inp.hand && !w.front && !parked;
      const latCap = rearHand ? cap * 0.42 : cap;
      const sliding = Math.abs(lat) > latCap;
      if (sliding) lat = Math.sign(lat) * latCap * 0.92;
      let lon = drive * share;
      const st = Math.max(stop, rearHand ? 6.5 : 0);
      if (st > 0) lon -= Math.sign(vf) * Math.min(st * share, (Math.abs(vf) * share) / DT * 0.5);
      const lonCap = cap * 1.25;
      lon = clamp(lon, -lonCap, lonCap);
      w.slip = clamp(Math.max(sliding ? Math.abs(vl) / 4 : 0, rearHand && Math.abs(vf) > 2 ? 0.7 : 0), 0, 1);
      if (!rearHand) w.spin += (vf / s.wheelR) * DT;
      F.push([mul(n, N), cp]);
      // Reifenkräfte etwas oberhalb der Strasse angreifen lassen: wankt sichtbar, kippt nicht bei jeder Lenkbewegung
      const at = add(cp, mul(up, s.comY * 0.45));
      F.push([add(mul(sd, lat), mul(fd, lon)), at]);
    }
    for (const [force, at] of F) b.applyImpulseAtPoint(xyz(mul(force, DT)), xyz(at), true);
    // Gewicht der Beute: drückt das Heck, ohne die Beschleunigungsformel zu verändern
    if (this.r > 0) {
      const at = add(p, rot(q, [this.loadX * s.bed.x * 0.55, s.comY + 0.2, (s.bed.z0 + s.bed.z1) / 2 + this.loadZ * 0.3]));
      b.applyImpulseAtPoint({ x: 0, y: -s.mass * 9.81 * 0.3 * Math.min(this.r, 1.3) * DT, z: 0 }, xyz(at), true);
    }
    this.landed = 0;
    if (contacts === 0) { this.airTime += DT; this.fallSpeed = Math.max(this.fallSpeed, -this.vel[1]); }
    else { if (this.airTime > 0.22) this.landed = this.fallSpeed; this.airTime = 0; this.fallSpeed = 0; }
    this.grounded = contacts;
    if (contacts === 4 && up[1] > 0.93 && Math.abs(v) > 2.5 && Math.abs(v) < 22) {
      this.safeT += DT;
      if (this.safeT > 0.5) { this.safeT = 0; this.safe = { p: add(p, [0, 0.1, 0]), yaw: this.yaw }; }
    }
  }

  get flipped() { return this.up[1] < -0.15; }
  get stuck() { return this.up[1] < 0.55; }
  place(p: V3, yaw: number) {
    const q = yawQ(yaw);
    this.body.setTranslation(xyz(p), true); this.body.setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }, true);
    this.body.setLinvel({ x: 0, y: 0, z: 0 }, true); this.body.setAngvel({ x: 0, y: 0, z: 0 }, true);
    this.vel = this.ang = this.preVel = this.preAng = [0, 0, 0]; this.steer = 0; this.airTime = 0; this.fallSpeed = 0;
  }
  dispose() { this.world.removeRigidBody(this.body); }
  toJSON() {
    const q = this.quat;
    return { kind: this.kind, p: this.pos, q, v: v3(this.body.linvel()), w: v3(this.body.angvel()), steer: this.steer, safe: this.safe, r: this.r, rev: this.reverse };
  }
  restore(j: ReturnType<Vehicle['toJSON']>) {
    this.body.setTranslation(xyz(j.p), true); this.body.setRotation({ x: j.q[0], y: j.q[1], z: j.q[2], w: j.q[3] }, true);
    this.body.setLinvel(xyz(j.v), true); this.body.setAngvel(xyz(j.w), true);
    this.vel = j.v; this.ang = j.w; this.steer = j.steer; this.safe = j.safe; this.r = j.r; this.reverse = j.rev;
  }
  horizontalSpeed() { return Math.hypot(this.vel[0], this.vel[2]); }
  forward(): V3 { return fwd(this.yaw); }
  accel() { return len(this.accLocal); }
}
