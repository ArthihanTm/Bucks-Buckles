/** Prüfansicht für Modelle: ?m=pickup,van&d=8&h=3&a=0.6  oder ?m=biber */
import * as THREE from 'three';
import { Beaver, type Emote } from '../../src/render/beaver';
import { loadModels, make } from '../../src/render/models';
import { Sky } from '../../src/render/sky';
import { installLook, paint, uber } from '../../src/render/uber';
installLook();
const q = new URLSearchParams(location.search), r = new THREE.WebGLRenderer({ antialias: true }); r.setSize(innerWidth, innerHeight); r.toneMapping = THREE.CustomToneMapping; r.toneMappingExposure = +(q.get('e') ?? 1); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; document.body.append(r.domElement);
const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(+(q.get('fov') ?? 35), innerWidth / innerHeight, 0.1, 900);
await loadModels('/'); const sky = new Sky(sc, r); sky.extent(12);
const gr = new THREE.CircleGeometry(60, 48); gr.rotateX(-Math.PI / 2); const g = new THREE.Mesh(paint(gr, q.get('g') ?? 'road'), uber({ fine: true })); g.receiveShadow = true; sc.add(g);
const names = (q.get('m') ?? 'biber').split(','), gap = +(q.get('gap') ?? 3), bs: Beaver[] = [];
names.forEach((n, i) => { const x = (i - (names.length - 1) / 2) * gap; if (n.startsWith('biber')) { const b = new Beaver(+(n[5] ?? i % 4)); b.root.position.x = x; bs.push(b); b.root.userData.x = x; sc.add(b.root); } else { const o = make(n, { fine: true }); o.position.x = x; o.rotation.y = +(q.get('ry') ?? 0); sc.add(o); } });
const a = +(q.get('a') ?? 0.6), d = +(q.get('d') ?? 6), h = +(q.get('h') ?? 1.6), ty = +(q.get('ty') ?? 0.7); cam.position.set(Math.sin(a) * d, h, Math.cos(a) * d); cam.lookAt(0, ty, 0);
const mode = (q.get('mode') ?? 'foot') as 'foot', yaw = +(q.get('yaw') ?? Math.PI), sp = +(q.get('sp') ?? 0), em = q.get('em') as Emote | null, T = +(q.get('t') ?? 1);
for (const b of bs) { let k = 0; const n = Math.round(T * 60); if (em) b.play(em); for (; k < n; k++) b.update({ p: new THREE.Vector3(b.root.userData.x, mode === ('hang' as 'foot') ? 2.6 : 0, 0), yaw, v: new THREE.Vector3(-Math.sin(yaw) * sp, 0, -Math.cos(yaw) * sp), mode, ground: true, dt: 1 / 60, plan: +(q.get('plan') ?? 0), kelle: q.has('kelle'), seal: q.has('seal'), gx: +(q.get('gx') ?? 0), gz: +(q.get('gz') ?? 0), steer: +(q.get('steer') ?? 0), suck: +(q.get('suck') ?? 0), aim: 1, tool: (q.get('tool') ?? 'rinne') as 'rinne', use: +(q.get('use') ?? 0), gnaw: q.has('gnaw'), mark: +(q.get('mark') ?? 0), look: q.has('look') ? cam.position : null }); }
sky.follow(new THREE.Vector3(), cam.position, 0); r.render(sc, cam); document.title = 'fertig';
