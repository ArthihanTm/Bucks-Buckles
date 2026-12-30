import * as THREE from 'three';
import raw from './materials.json';

/** Jede Werkstoffart hat ihre eigene Zeichnung im Shader. Ohne Art bleibt es beim ruhigen Grundton. */
const KIND = { holz: 1, lack: 2, metall: 3, fell: 4, stoff: 5, band: 6, stein: 7, gold: 8, laub: 9, gummi: 10, stroh: 11, rinde: 12, email: 13, asphalt: 14, erde: 15, piste: 16, nadel: 17 } as const;
interface Def { kind?: keyof typeof KIND; /** Farbe unter der Oberfläche: Grundierung, frisches Holz, helles Bauchfell, Bruchkante */ c3?: string; c1: string; c2?: string; scale?: number; stretch?: number[]; lo?: number; hi?: number; rough: number; metal?: number; bump?: number[]; sheen?: number; glow?: number;
  /** Maserung: Stärke und Dichte je Meter, folgt der Streckung */ grain?: [number, number]; /** Abrieb an runden Kanten, 0 bis 1 */ wear?: number;
  /** Mauer: Anteil abgeplatzter Putz (1 = ganz Ziegel) und Regenspuren, nur mit `wall` */ brick?: number; streak?: number }
const base = raw as unknown as Record<string, Def>;
/** Fellfarben der vier Temperamente, dazu die Handschuhe des Prokuristen */
const extra: Record<string, Def> = {
  fur1: { ...base.fur, c1: '#BE7C4D', c2: '#A9683D', c3: '#F6DCBC' }, furl1: { ...base.furl, c1: '#F1CDA9', c2: '#E6BA92' },
  fur2: { ...base.fur, c1: '#827A77', c2: '#6E6663', c3: '#DAD0C6' }, furl2: { ...base.furl, c1: '#CFC4BA', c2: '#BFB2A6' },
  fur3: { ...base.fur, c1: '#5F3E37', c2: '#4C302B', c3: '#D3A888' }, furl3: { ...base.furl, c1: '#CFA283', c2: '#BF9072' },
  dust: { c1: '#E9D9C8', c2: '#D6C0AE', scale: 2, rough: 1 }, spray: { c1: '#DFF3F0', c2: '#B7DFDC', scale: 2, rough: 0.4 },
  grass: { c1: '#548F47', c2: '#86B259', scale: 0.12, lo: 0.3, hi: 0.72, rough: 0.95 }, flower: { c1: '#F6E3DA', c2: '#E98A78', scale: 0.6, lo: 0.5, hi: 0.55, rough: 0.9 },
  gold: { ...base.gold, c1: '#FFC02A', c2: '#FFAE18', c3: '#D07708', metal: 0.78, rough: 0.2, glow: 0.12 }, goldfill: { ...base.goldfill, c1: '#EE970E', c2: '#DE8408', c3: '#A75606', metal: 0.6, rough: 0.34, glow: 0.06 },
  track: { kind: 'piste', c1: '#C39A80', c2: '#A97E68', c3: '#E2CBB4', rough: 0.96 },
  ghost: { c1: '#FFF6E2', rough: 0.6, glow: 0.35 }, ghostred: { c1: '#F0533F', rough: 0.6, glow: 0.3 },
};
const all: Record<string, Def> = { ...base, ...extra };
export const MAT: Record<string, number> = Object.fromEntries(Object.keys(all).map((k, i) => [k, i]));
export const BASE_COUNT = Object.keys(base).length;

const c = new THREE.Color();
function table() {
  const names = Object.keys(all), w = names.length, h = 7, d = new Float32Array(w * h * 4);
  names.forEach((n, i) => {
    const m = all[n], s = m.scale ?? 3, st = m.stretch ?? [1, 1, 1];
    const put = (row: number, v: number[]) => d.set(v, (row * w + i) * 4);
    c.set(m.c1); put(0, [c.r, c.g, c.b, m.rough]); c.set(m.c2 ?? m.c1); put(1, [c.r, c.g, c.b, m.metal ?? 0]);
    put(2, [s * st[0], s * st[2], s * st[1], m.lo ?? 0.36]); // Blender: z hoch, hier: y hoch
    put(3, [m.hi ?? 0.66, m.bump?.[0] ?? 0, m.bump?.[1] ?? 0, m.sheen ?? 0]); put(4, [m.glow ?? 0, m.grain?.[0] ?? 0, m.grain?.[1] ?? 0, m.wear ?? 0]); put(5, [m.brick ?? 0, m.streak ?? 0, m.kind ? KIND[m.kind] : 0, 0]); c.set(m.c3 ?? m.c2 ?? m.c1); put(6, [c.r, c.g, c.b, 0]);
  });
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
/** gemeinsame Werte aller Materialien */
export const U = {
  uMat: { value: null as unknown as THREE.DataTexture }, uTime: { value: 0 }, uHaze: { value: new THREE.Color('#F0DCCB') }, uHaze2: { value: new THREE.Color('#BFE6E6') }, uHazeK: { value: new THREE.Vector3(38, 0.0030, 0.68) }, uSun: { value: new THREE.Vector3(0, 1, 0) }, uFocus: { value: new THREE.Vector4(0, 0, 0, 0) },
};
const NOISE = /* glsl */`
float h13(vec3 p){ p = fract(p*.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
// Rauschen: h13 an den acht Ecken, gemeinsame Zwischenwerte nur einmal gerechnet
float vn(vec3 p){ vec3 i=floor(p), f=p-i; f*=f*(3.-2.*f); vec3 a=fract(i*.1031), b=fract((i+1.)*.1031); vec4 x=vec4(a.x,b.x,a.x,b.x), y=vec4(a.y,a.y,b.y,b.y), q=y*(y+31.32)+x*31.32, w=x+y;
 vec4 s=q+x*(2.*a.z)+a.z*31.32, t=q+x*(2.*b.z)+b.z*31.32, m=mix(fract((w+2.*s)*(a.z+s)), fract((w+2.*t)*(b.z+t)), f.z); vec2 n=mix(m.xy, m.zw, f.y); return mix(n.x, n.y, f.x); }
// px: Grösse eines Bildpunkts in p. Feine Lagen, die kleiner als ein Bildpunkt würden, laufen auf ihr Mittel aus und werden nicht gerechnet.
float oct(vec3 p, float px){ float f = 1. - smoothstep(.45, .95, px); return f > 0. ? mix(.5, vn(p), f) : .5; }
float fbmN(vec3 p, float px){ float a = vn(p)*.55 + oct(p*2.03+7.1, px*2.03)*.28;
#ifdef FINE
 a += oct(p*4.1+3.3, px*4.1)*.17; return a;
#else
 return a*1.2;
#endif
}`;
export interface UberOpts { terrain?: boolean; sway?: boolean; /** wird durchsichtig, sobald es zwischen Kamera und Wagen steht (gilt für alles mit sway). «ende»: nur im ruhenden Schlussbild */ see?: boolean | 'ende'; vary?: boolean; fine?: boolean; /** Haarrichtung für die Biber */ fell?: boolean; /** Strassen und Plätze: nur Asphalt, Erde, Piste, Lack und Stein, dafür schlank */ boden?: boolean; ghost?: boolean; double?: boolean; coin?: boolean; wall?: boolean }
const cache = new Map<string, THREE.MeshStandardMaterial>();
/** Ein Material für alles: Farbe, Struktur und Glanz kommen je Eckpunkt aus der Materialtabelle. */
export function uber(o: UberOpts = {}): THREE.MeshStandardMaterial {
  const key = JSON.stringify(o), hit = cache.get(key); if (hit) return hit;
  U.uMat.value ??= table();
  const m = new THREE.MeshStandardMaterial({ side: o.double ? THREE.DoubleSide : THREE.FrontSide, transparent: !!o.ghost, opacity: o.ghost ? 0.62 : 1, depthWrite: !o.ghost });
  m.defines = { ...m.defines, ...(o.fine ? { FINE: '' } : {}), ...(o.fell ? { FELL: '' } : {}), ...(o.terrain ? { TERRAIN: '' } : {}), ...(o.boden ? { BODEN: '' } : {}), ...(o.sway ? { SWAY: '' } : {}), ...(o.sway || o.see ? { SEE: o.see === 'ende' ? '1.' : '0.' } : {}), ...(o.vary ? { VARY: '' } : {}), ...(o.coin ? { COIN: '' } : {}), ...(o.wall ? { WALL: '' } : {}) };
  m.customProgramCacheKey = () => key;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    // streifendes Licht am Hang: mehr Abstand zur Schattenkarte, sonst grieselt die Böschung
    if (o.terrain) s.vertexShader = s.vertexShader.replace('#include <shadowmap_vertex>', THREE.ShaderChunk.shadowmap_vertex.replace('shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias', 'shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias * (1. + 9. * (1. - clamp(dot(shadowWorldNormal, uSun), 0., 1.)))'));
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
attribute vec4 am; attribute vec4 tq; varying float vAo; varying vec2 vWt; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; varying float vTint; uniform float uTime; uniform vec3 uSun;
#ifdef COIN
attribute vec2 inst;
#endif
#ifdef FELL
varying vec3 vFl;
#endif
#ifdef TERRAIN
attribute vec4 tw; varying vec4 vTw; varying vec3 vWn;
#endif`).replace('#include <begin_vertex>', `#include <begin_vertex>
vTint = .5; vAo = am.x / 255.; vMi = int(am.y + .5);
vWt = am.z < .5 ? vec2(0., .5) : vec2(am.z / 127.5 - 1., am.w / 255.); // x Abrieb (+) oder Vertiefung (-), y Ton je Bauteil
vOp = tq.w > .5 ? position : tq.xyz / 1024.; // ohne eigene Faserkoordinaten gilt die Lage im Teil
#ifdef FELL
{ vec3 fd = mix(vec3(0., -1., .22), normalize(position - vec3(0., .84, -.50)), smoothstep(.56, .74, position.y)); fd = mix(fd, vec3(0., -.35, 1.), smoothstep(.26, .40, position.z)); fd = mix(fd, vec3(sign(position.x) * .8, -.6, 0.), smoothstep(.25, .31, abs(position.x)) * smoothstep(.42, .47, position.y)); fd -= normal * dot(fd, normal); vFl = normalize(fd + 1e-4); }
#endif
#ifdef COIN
vAo *= inst.x; vOp += inst.y * 9.;
#endif
#ifdef TERRAIN
vTw = tw; vWn = normal;
#endif
#ifdef USE_INSTANCING
 #ifdef VARY
 vOp += instanceMatrix[3].xyz * 1.37; vTint = fract(sin(dot(instanceMatrix[3].xz, vec2(12.9898, 78.233))) * 43758.5453);
 #endif
 #ifdef SWAY
 { float q = instanceMatrix[3].x*.21 + instanceMatrix[3].z*.17; float a = max(0., position.y); a = a*a*.012 + a*.012; transformed.x += sin(uTime*1.7+q)*a + sin(uTime*3.9+q*3.)*a*.35; transformed.z += cos(uTime*1.3+q*1.3)*a*.7; }
 #endif
#endif`).replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
{ vec4 wq = vec4(transformed, 1.);
#ifdef USE_INSTANCING
 wq = instanceMatrix * wq;
#endif
 vWp = (modelMatrix * wq).xyz; }`);
    if (o.double) s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal); nonPerturbedNormal = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying float vAo; varying vec2 vWt; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; varying float vTint; uniform sampler2D uMat; uniform float uTime; uniform vec3 uHaze, uHaze2, uHazeK, uSun; uniform vec4 uFocus;
#ifdef FELL
varying vec3 vFl;
#endif
#ifdef TERRAIN
varying vec4 vTw; varying vec3 vWn;
#endif
${NOISE}
#ifdef TERRAIN
#define BFERN .02, .09
#else
#define BFERN .05, .24
#endif
vec3 gSx, gSy; // Ableitungen der Lage, vor jeder Verzweigung genommen: darin wären sie an Grenzen unbestimmt
vec3 bumpN(vec3 n, vec2 d, float fd){ vec3 sx = gSx, sy = gSy; vec3 r1 = cross(sy, n), r2 = cross(n, sx); float det = dot(sx, r1) * fd; vec3 g = sign(det) * (d.x*r1 + d.y*r2), e = abs(det)*n - g; float l = dot(e, e); return l > 1e-20 ? e * inversesqrt(l) : n; }
vec3 zell(vec2 p){ vec2 i = floor(p), f = p - i; float a = 9., b = 9., c = 0.; for (int y = -1; y < 2; y++) for (int x = -1; x < 2; x++) { vec2 g = vec2(x, y); vec3 h = vec3(i + g, 7.); vec2 r = g + vec2(h13(h), h13(h + 31.7)) - f; float d = dot(r, r); if (d < a) { b = a; a = d; c = h13(h + 11.3); } else b = min(b, d); } return vec3(sqrt(a), sqrt(b), c); } // nächste und zweitnächste Zelle, Los der nächsten
float gPx, gCu, gH, gTr; vec2 gW; // Bildpunkt in Metern, Krümmung, Höhe der Zeichnung in Metern, Durchlicht, Abrieb und Ton
float weg(float px, float a, float b){ return 1. - smoothstep(a, b, px); }
void surf(int i, vec3 q, out vec3 col, out float ro, out float me, out vec3 bmp, out float gl){
 vec4 a = texelFetch(uMat, ivec2(i,0),0), b = texelFetch(uMat, ivec2(i,1),0), k = texelFetch(uMat, ivec2(i,2),0), e = texelFetch(uMat, ivec2(i,3),0), x = texelFetch(uMat, ivec2(i,4),0), y = texelFetch(uMat, ivec2(i,5),0);
 vec3 c3 = texelFetch(uMat, ivec2(i,6),0).rgb; int kd = int(y.z + .5); ro = a.a; me = b.a; bmp = e.yzw; gl = x.x; float we = gW.x, to = gW.y, cv = max(we, 0.), ho = max(-we, 0.);
 float kante = cv;
#ifndef FELL
 if (gCu > 5. && gPx < .06 && kd != 8) kante = max(kante, smoothstep(9., 26., gCu) * weg(gPx, .02, .06) * (kd == 2 || kd == 13 ? .55 : 1.)); // die Biberskulptur bringt ihren Abrieb selber mit
#endif
 if (kd < 0) {
#if !defined(TERRAIN) && !defined(COIN) && !defined(BODEN)
 } else if (kd == 1) { // Holz: Jahrringe um eine Achse nahe der Faser. Jedes Brett sitzt woanders im Stamm, darum läuft die Maserung überall anders und das Stirnholz zeigt Bögen.
  float s1 = fract(to*37.7), s2 = fract(to*91.3), wo = vn(vec3(q.x*2.4, q.y*.6, q.z*2.4) + to*40.) - .5; vec2 d = vec2(q.x, q.z) - vec2((s1-.5)*.20, .05 + s2*.15) + vec2(wo*.06, (s2-.5)*.07*q.y);
  float ky = q.y*1.1 + s1*7., ki = floor(ky), kr = h13(vec3(ki, to*50., 3.)), kn = 0.; if (kr > .52) { vec2 kp = vec2(q.x - (h13(vec3(ki, s2*50., 1.))-.5)*.16, (fract(ky)-.5 - (h13(vec3(ki, s1*50., 2.))-.5)*.5)*.45); float r0 = .012 + kr*.012; kn = exp(-dot(kp,kp)/(r0*r0)); }
  float rg = (length(d) + wo*.05 + kn*.022) * 46., fr = weg(gPx*46., .22, .7), sw = fract(rg), li = smoothstep(0., .72, sw)*(1.-smoothstep(.80, 1., sw)), ff = weg(gPx*80., .3, .9), fi = ff > 0. ? mix(.5, vn(vec3(q.x*85., q.y*3.2, q.z*85.)), ff) : .5;
  col = mix(a.rgb, b.rgb, mix(.42, li*.95, fr)); col *= 1. + (fi-.5)*.42; col = mix(col, b.rgb*.42, smoothstep(.45, .95, kn)*.85); col *= .80 + .40*fract(to*7.3);
  float roh = smoothstep(.12, .55, kante*(.55 + fi*.9)); col = mix(col, c3, roh*.72); col = mix(col, col*vec3(.50,.42,.40), ho*.75); gH = (li*.0011*fr + (fi-.5)*.0013*weg(gPx*80., .10, .4)); ro += roh*.05;
#endif
#if !defined(TERRAIN) && !defined(COIN)
 } else if (kd == 2 || kd == 13) { // Lack und Email: ruhige Fläche, Schaden nur wo etwas anschlägt. Ton über der Mitte: Rost frisst sich durch, darunter: Staub und verblichener Lack.
  float g1 = vn(q*1.1 + 3.), n = kante > .04 || abs(to-.5) > .02 ? fbmN(q*11., gPx*11.) : .5; col = a.rgb * (.95 + g1*.10); float r = (to-.5)*2.; float st = max(-r, 0.) * (.55 + g1*.6);
  col = mix(col, vec3(.60,.44,.33), st*.52); ro += st*.35; float ru = r*1.05 + (n-.5)*1.15; float ran = smoothstep(.36, .41, ru), ros = smoothstep(.45, .49, ru); // erst Grundierung, dann Rost
  float ab = smoothstep(.52, .62, kante*n*1.28) * x.w; ran = max(ran, ab); ros = max(ros, smoothstep(.72, .82, kante*n*1.28) * x.w * (kd == 2 ? 1. : 0.));
  col = mix(col, c3, ran); if (ros > .01) { float rn = vn(q*34.); vec3 rc = mix(vec3(.26,.095,.045), vec3(.50,.20,.075), rn); rc = mix(rc, vec3(.13,.055,.035), smoothstep(.75, 1.3, ru)); col = mix(col, rc, ros); gH = (rn*.0016 - .0010)*ros; } gH -= ran*.0009; ro = mix(ro, .82, max(ros, ran*.6)); me *= 1. - ros;
  float kr = weg(gPx, .004, .012); if (kr > 0. && kd == 2) { float sc = smoothstep(.93, .985, vn(vec3(q.x*6.+q.y*3., q.y*140., q.z*6.+9.))) * step(.55, vn(q*2.3+20.)); col = mix(col, c3, sc*.35*kr); }
  col = mix(col, col*vec3(.50,.40,.36), ho*.85); ro += ho*.25;
#endif
#if !defined(TERRAIN) && !defined(COIN) && !defined(BODEN)
 } else if (kd == 3) { // Metall: gebürstet, in Ecken dunkel angelaufen, an Kanten blank
  float br = weg(gPx*60., .25, .9), st = br > 0. ? mix(.5, vn(vec3(q.x*70., q.y*3.2, q.z*70.)), br) : .5, fl = vn(q*2.6 + to*9.); col = mix(a.rgb, b.rgb, fl) * (.86 + .28*to); col *= 1. + (st-.5)*.26; ro += (st-.5)*.24 + (fl-.5)*.18; col = mix(col, vec3(.95,.96,.94)*max(col.r, .5)*1.2, kante*.45); ro -= kante*.10; col = mix(col, col*vec3(.40,.34,.32), ho*.9); ro += ho*.3; me *= 1. - ho*.4;
 } else if (kd == 4) { // Fell: Strähnen entlang der Haarrichtung, Bauch und Schnauze gehen mit Haarspitzen ineinander über
#ifdef FELL
  vec3 fd = normalize(vFl), p = q - fd*dot(q, fd)*.88; float pw = length(fwidth(p)), f1 = weg(pw*78., .3, 1.), f2 = weg(pw*29., .35, 1.1), n1 = f1 > 0. ? mix(.5, vn(p*78.), f1) : .5, n2 = f2 > 0. ? mix(.5, vn(p*29.+7.), f2) : .5, n3 = vn(q*5.+2.);
#else
  float f1 = 0., f2 = 0., n1 = .5, n2 = .5, n3 = .5;
#endif
  float hell = smoothstep(.40, .60, to + (n2-.5)*.22*f2 + (n1-.5)*.10*f1), str = (n1-.5)*.34*f1 + (n2-.5)*.34*f2; col = mix(mix(a.rgb, b.rgb, smoothstep(.3,.7,n3)), c3, hell); col *= 1. + str; col = mix(col, col*1.22 + .01, cv*.8); col = mix(col, col*vec3(.55,.46,.44), ho*.8);
 } else if (kd == 5) { // Stoff: Gewebe, verblichene Kanten, dunkle Falten
  float fd = weg(gPx, .0009, .0022), w = fd > 0. ? (sin(q.x*900.)*sin(q.y*900.) + sin(q.z*900.)*.5)*fd : 0., n = vn(q*7.), n2 = oct(q*38., gPx*38.); col = mix(a.rgb, b.rgb, n) * (.90 + .2*to); col *= 1. + w*.10 + (n2-.5)*.14; col = mix(col, c3, smoothstep(.25, .8, kante*(.5+n2))*.55); col = mix(col, col*vec3(.55,.45,.45), ho*.85); gH = w*.0004 + n2*.0007;
 } else if (kd == 6) { // Gurtband: Rippen quer, Webkante längs
  float fd = weg(gPx, .0018, .0050), w = sin(q.y*620.)*fd, n = oct(q*30., gPx*30.), ed = smoothstep(.72, .80, fract(abs(q.x)*26.)) * fd; col = mix(a.rgb, b.rgb, vn(vec3(q.x*9., q.y*2., q.z*9.))) * (.92 + .16*to); col *= 1. + w*.13 + (n-.5)*.16 - ed*.10; col = mix(col, c3, smoothstep(.3, .85, kante*(.5+n))*.45); col = mix(col, col*.55, ho*.7); gH = w*.0008;
#endif
#if !defined(TERRAIN) && !defined(COIN)
 } else if (kd == 7) { // Stein: Lagen im Bruch, helle Bruchkanten, dunkle Klüfte
  float wo = vn(q*1.3)*.9 + vn(q*3.1+5.)*.35, la = q.y*3.4*max(k.y, .2) + wo*1.6, fl = fract(la), bn = mix(h13(vec3(floor(la), 7., 2.)), h13(vec3(floor(la)+1., 7., 2.)), smoothstep(.86, 1., fl)); col = mix(a.rgb, b.rgb, mix(.5, smoothstep(.15, .85, bn*.65 + vn(q*2.1+9.)*.45), .85)); float sp = oct(q*26., gPx*26.); col *= (1. + (sp-.5)*.30) * (.80 + .40*to); col = mix(col, c3, smoothstep(.18, .70, kante*(.55+sp*.8))*.75); col = mix(col, col*vec3(.55,.50,.56), ho*.9); gH = (sp-.5)*.0042;
#endif
#if !defined(TERRAIN) && !defined(BODEN)
 } else if (kd == 8) { // Gold: satt und warm, Vertiefungen fast bernstein, Kanten blank gerieben, feine Kratzer vom Geldzählen
  float sc = weg(gPx, .003, .010), s1 = sc > 0. ? vn(vec3(q.x*210., q.y*26., q.z*18.))*sc : 0., n = vn(q*9.+to*30.); col = mix(a.rgb, b.rgb, n*.8); col = mix(col, c3, ho*.95); col = mix(col, vec3(1.,.83,.42), kante*.55); ro += (n-.5)*.16 + (s1-.5*sc)*.22 + ho*.25 - kante*.05; col *= .95 + .10*to;
#endif
#if !defined(TERRAIN) && !defined(COIN) && !defined(BODEN) && !defined(FELL)
 } else if (kd == 9) { // Laub: Ton je Blatt, Spitzen heller, Licht scheint durch
  float n = vn(q*1.7+3.); col = mix(a.rgb, b.rgb, smoothstep(.2,.8, 1.-to)); col = mix(col, c3, smoothstep(.62, 1., to)*.75); col *= .92 + n*.16; gTr = 1.;
 } else if (kd == 17) { // Nadeln: q.x quer zu den Nadeln, q.y vom Zweig weg, q.z je Zweig. Bündel und einzelne Nadeln, Spitzen heller
  float bu = vn(vec3(q.x*13., q.y*2.5, q.z)), nf = weg(gPx, .006, .020), nd = nf > 0. ? abs(fract(q.x*34. + vn(vec3(q.x*9., q.y*7., q.z))*1.0)-.5)*2. : .5; col = mix(a.rgb, b.rgb, smoothstep(.15,.8, 1.-to)); col = mix(col, c3, smoothstep(.55, 1., to + (bu-.5)*.30)*.75); col *= .84 + bu*.30; col *= 1. + (nd-.5)*.42*nf; gH += (nd-.5)*.0035*nf; gTr = 1.;
#endif
#if defined(BODEN)
 } else if (kd == 14) { // Asphalt, q.x quer und q.y längs zur Strasse (q.z = 1 auf Kreuzungen): Baulose, Flicken mit Teernaht, Risse, Splitt
  vec2 p = q.xy; float g1 = vn(vec3(p*.22, 2.)); col = mix(a.rgb, b.rgb, .30 + g1*.30) * (.965 + .07*h13(vec3(floor(p.y/23. + g1*.02), 4., q.z)));
  vec2 fc = vec2(p.x + 9.1, p.y)/vec2(2.7, 8.3), fi = floor(fc); if (h13(vec3(fi, 5.)) > .70) { vec2 ce = .5 + (vec2(h13(vec3(fi,6.)), h13(vec3(fi,7.)))-.5)*.30, hs = vec2(.20 + .14*h13(vec3(fi,8.)), .07 + .20*h13(vec3(fi,9.))), dd = (abs(fract(fc) - ce) - hs)*vec2(2.7, 8.3); float sd = max(dd.x, dd.y) + (vn(vec3(p*2.6, 1.))-.5)*.10; float dr = 1. - smoothstep(-.02, .02 + gPx, sd), nt = 1. - smoothstep(.035, .06 + gPx, abs(sd + .02)); col *= 1. - dr*(.10 + .10*h13(vec3(fi, 3.))); col *= 1. - nt*.30; ro -= nt*.28; gH += dr*.004; }
  if (q.z < .5) { float mn = abs(p.x + (vn(vec3(p.y*.5, 1., 1.))-.5)*.10); col *= 1. - .24*(1. - smoothstep(.012, .03 + gPx, mn)); }
  float ms = smoothstep(.50, .60, vn(vec3(p*.17, 9.))) * weg(gPx, .025, .07); if (ms > 0.) { vec2 w = (p + (vec2(vn(vec3(p*1.4, 3.)), vn(vec3(p*1.4, 8.)))-.5)*.8)*.55; vec3 v = zell(w); float cr = (1. - smoothstep(.010, .030 + gPx*.8, v.y - v.x))*ms; col *= 1. - cr*.55; gH -= cr*.006; }
  float kn = weg(gPx, .007, .022); if (kn > 0.) { vec3 v = zell(p*17.); float st = smoothstep(.42, .20, v.x), hl = step(.80, v.z); col *= 1. + (st*(v.z-.5)*.34 - (1. - st)*.07)*kn; col = mix(col, c3, hl*st*.42*kn); gH += st*.0016*kn; }
#endif
#if defined(BODEN) || defined(TERRAIN)
 } else if (kd == 15 || kd == 16) { // Erde und Piste: festgetretener Lehm, eingesunkene Steine in Nestern, Krümel. Auf der Piste laufen Rinnen und Profilabdrücke längs
  bool pi = kd == 16; vec2 p = pi ? q.xy : q.xz + q.y*.37; float g1 = vn(vec3(p*.30, 2.)), g2 = pi ? vn(vec3(p.x*3.4, p.y*.24, 6.)) : vn(vec3(p*1.7, 6.)); col = mix(a.rgb, b.rgb, clamp(g1*.60 + (g2-.5)*.62 + .10, 0., 1.));
  float kn = weg(gPx, .03, .10); if (kn > 0.) { float ne = smoothstep(.46, .62, vn(vec3(p*.33, 21.))); vec3 v = zell(p*2.3 + (vn(vec3(p*3.1, 14.))-.5)*.5); float da = step(1. - .30*ne, v.z), r0 = .10 + .26*pow(fract(v.z*37.), 2.), d = v.x + (vn(vec3(p*7., 3.))-.5)*.16, st = da*(1. - smoothstep(r0 - .06, r0, d)), sh = da*smoothstep(r0 + .14, r0, d)*(1. - st); col *= 1. - sh*.24*kn; col = mix(col, mix(b.rgb, c3, .25 + .55*fract(v.z*53.)), st*.80*kn); gH += st*.018*kn*(1. - d/r0*.7); }
  float fk = weg(gPx, .010, .030); if (fk > 0.) { vec3 v = zell(p*8.5); float st = smoothstep(.40, .24, v.x)*step(.45, v.z); col *= 1. + (st*(fract(v.z*9.)-.42)*.42 - (1. - st)*.05)*fk; gH += st*.0040*fk; }
  if (pi) { float rr = abs(abs(p.x) - .86), tr = (1. - smoothstep(.17, .24, rr))*step(q.z, .5); float br = weg(gPx, .012, .04)*smoothstep(.35, .6, vn(vec3(p*.6, 12.))); float zk = smoothstep(.30, .42, abs(fract(p.y*5.2 + rr*2.4) - .5)); col *= 1. - tr*(.06 + zk*.20*br); gH -= tr*zk*.006*br; }
#endif
#if !defined(TERRAIN) && !defined(COIN) && !defined(BODEN)
 } else if (kd == 10) { // Gummi: stumpf, Staub in den Rillen und auf der Lauffläche
  float n = fbmN(q*14., gPx*14.); col = mix(a.rgb, b.rgb, n); col = mix(col, c3, clamp(smoothstep(.35, .8, n)*.35*(.4+to) + ho*.55, 0., .8)); ro += (n-.5)*.1; gH = (n-.5)*.0012;
#endif
#if !defined(TERRAIN) && !defined(COIN) && !defined(BODEN) && !defined(FELL)
 } else if (kd == 11) { // Stroh: einzelne Halme
  float f1 = weg(gPx*60., .3, 1.), h1 = mix(.5, vn(vec3(q.x*58., q.y*4.5, q.z*58.)), f1), h2 = mix(.5, vn(vec3(q.x*24., q.y*3., q.z*24.)+8.), weg(gPx*24., .4, 1.1)); col = mix(b.rgb, a.rgb, smoothstep(.2, .8, h1*.6+h2*.5)); col = mix(col, c3, smoothstep(.70, .85, h1)*.5); col = mix(col, col*vec3(.55,.42,.36), max(ho*.9, smoothstep(.36, .2, h2)*.6)); gH = h1*.004 + h2*.006;
 } else if (kd == 12) { // Rinde: lange Platten mit dunklen Rissen
  float f1 = weg(gPx*20., .35, 1.1), wo = vn(q*3.)*.5, n = mix(.5, vn(vec3(q.x*15., q.y*2.4, q.z*15.) + wo), f1), n2 = mix(.5, vn(vec3(q.x*38., q.y*7., q.z*38.)), weg(gPx*38., .3, 1.)), ri = 1. - smoothstep(.0, .26, abs(n-.5)*2.); ri *= f1; col = mix(a.rgb, b.rgb, n2) * (.86 + .28*to); col = mix(col, col*vec3(.36,.30,.31), ri*.8); col = mix(col, c3, smoothstep(.2, .8, kante*(.6+n2*.7))*.6); col = mix(col, col*.5, ho*.8); gH = (1.-ri)*.0085 + n2*.003;
#endif
 } else { // Grundton mit ruhiger, grosser Färbung
  float ks = gPx*max(k.x, max(k.y, k.z)), lf = smoothstep(.45, 1.5, ks), t = lf > .996 ? .5 : mix(smoothstep(k.w, e.x, fbmN(q*k.xyz, ks)), .5, lf); col = mix(a.rgb, b.rgb, t); if (y.x <= 0.) col *= .76 + .48*to;
  if (x.y > 0.) { float f = 1. - smoothstep(.12, .45, gPx*x.z); if (f > .01) { vec3 dq = q*k.xyz/max(k.x, max(k.y, k.z))*x.z; col *= 1. + (vn(dq)*.62 + vn(dq*2.1+5.)*.38 - .5) * 2. * x.y * f; } }
  if (x.w > 0. && kante > .05) { float w = smoothstep(.35, .7, kante * (.3 + vn(q*21.)*1.1)) * x.w; col = mix(col, c3*.6+col*.4+.03, w); ro = mix(ro, .85, w*.7); } col = mix(col, col*vec3(.62,.55,.55), ho*.7);
 }
#ifdef WALL
 if (y.x > 0.) { // abgeplatzter Putz: darunter Ziegel im Läuferverband. Der Ton je Eckpunkt sagt, wo das Wetter angreift.
  float n = 1., th = mix(.80, .30, y.x) - (to-.5)*.5; if (y.x < .99) { n = fbmN(q*.36 + 17., gPx*.36); if (abs(n - th) < .1) n += (vn(q*3.1)-.5)*.10; } float ex = y.x > .99 ? 1. : smoothstep(th, th+.012, n), ff = 1. - smoothstep(.03, .14, gPx);
  if (ex > .0) { vec2 bq = vec2((q.x+q.z)/.62, q.y/.27); bq.x += .5*mod(floor(bq.y), 2.); vec2 id = floor(bq), g = abs(fract(bq)-.5)*vec2(.62,.27); float wi = (vn(vec3(q.x*9., q.y*9., q.z*9.))-.5)*.010, j = max(smoothstep(.31-.034, .31-.016, g.x+wi), smoothstep(.135-.034, .135-.016, g.y+wi)), bh = h13(vec3(id, 4.)); vec3 bc = y.x > .99 ? col : vec3(.50,.20,.145);
   bc *= mix(1., mix(.70, 1.22, bh), ff); bc = mix(bc, bc*vec3(.62,.50,.56), step(.90, bh)*ff); bc = mix(bc, vec3(.60,.50,.43), j*.62*ff); col = mix(col, bc, ex); gH -= j*ex*ff*.010; }
  col *= 1. - .42 * smoothstep(th-.045, th, n) * (1. - ex) * step(y.x, .98); }
 if (y.y > 0.) { float s = vn(vec3(q.x*2.6, q.y*.22, q.z*2.6)+5.)*.62; s += s < .16 ? .19 : oct(vec3(q.x*7.5, q.y*.5, q.z*7.5), gPx*7.5)*.38; col *= 1. - y.y*.44*smoothstep(.54,.86,s); col = mix(col, col*vec3(.74,.70,.66), y.y*smoothstep(1.4,.0,q.y + (vn(q*2.)-.5)*.8)); }
#endif
}
#ifdef TERRAIN
// Felslagen: Kissen mit versetzten Fugen. x Höhe, y Fuge, z Ton
vec3 strata(vec3 p, vec3 n){ float y = p.y*.72 + (vn(p*.10+3.)-.5)*3.4 + (vn(p*.42)-.5)*.8, b = floor(y), f = y - b, u = (abs(n.x) > abs(n.z) ? p.z : p.x)*(.15 + .12*h13(vec3(b,8.,3.))) + h13(vec3(b,1.,2.))*9. + (vn(p*.35+9.)-.5)*1.1, c = floor(u), g = u - c;
 float e = 1. - pow(abs(2.*f-1.), 2.6), s = 1. - pow(abs(2.*g-1.), 14.); return vec3(smoothstep(0., .8, e) * mix(.62, 1., s), smoothstep(0., .5, e) * mix(.7, 1., smoothstep(0., .6, s)), h13(vec3(b,c,5.))); }
float gRock; vec3 gStr;
#endif`)
      .replace('#include <color_fragment>', `
vec3 sCol, sBmp; float sRo, sMe, sGl; gPx = length(fwidth(vWp)); gCu = length(fwidth(normalize(vNormal))) / max(gPx, 1e-4); gH = gTr = 0.; gW = vWt;
#ifdef SEE
if (uFocus.w > SEE) { vec3 ab = uFocus.xyz - cameraPosition, ap = vWp - cameraPosition; float tt = dot(ap, ab) / dot(ab, ab); float dd = length(ap - ab*tt); float keep = min(max(smoothstep(1.1, 2.5, dd), smoothstep(.80, .95, tt)), smoothstep(1.3, 2.6, length(ap))); keep = max(keep, SEE*(2. - uFocus.w)); ivec2 px = ivec2(gl_FragCoord.xy) & 3; float by = float((px.x*5 + px.y*11 + px.x*px.y*3) % 16) / 16. + .03; if (keep < by) discard; }
#endif
#ifndef TERRAIN
surf(vMi, vOp, sCol, sRo, sMe, sBmp, sGl);
#else
{ float n = fbmN(vWp*.55, gPx*.55)-.5, n2 = vn(vWp*2.3)-.5; vec3 c2, b2; float r2, m2, g2;
 float steep = smoothstep(.70,.86, 1.-vWn.y + .62 + n*.22);
 float wc = max(steep, smoothstep(.45,.6, vTw.x + n*.4));
 float pv = smoothstep(.42,.58, vTw.w + n*.12), so = smoothstep(.42,.58, vTw.y + n*.5 + n2*.15), be = smoothstep(.42,.58, vTw.z + n*.4);
 sCol = sBmp = vec3(0.); sRo = 1.; sMe = sGl = 0.; if (max(max(wc, pv), max(so, be)) < .997) surf(vMi, vOp, sCol, sRo, sMe, sBmp, sGl); // was ganz bedeckt ist, wird nicht gerechnet
 #define LAYER(I,W) if (W > .003) { float hv = gH; gH = 0.; surf(I, vOp, c2, r2, m2, b2, g2); gH = mix(hv, gH, W); sCol = mix(sCol, c2, W); sRo = mix(sRo, r2, W); sBmp = mix(sBmp, b2, step(.5, W)); }
 if (wc < .997) { LAYER(M_PAVE, pv)
 if (pv > .02) { vec2 gq = vWp.xz/vec2(1.9,1.25); gq.x += step(.5, fract(gq.y*.5))*.5; vec2 gi = floor(gq), gf = abs(fract(gq)-.5)*vec2(1.9,1.25); float pf = 1. - smoothstep(.02,.16, gPx); float jl = max(smoothstep(.905,.94,gf.x), smoothstep(.58,.615,gf.y)); sCol *= 1. + pv*pf*((h13(vec3(gi,3.))-.5)*.13 - jl*.30); }
 LAYER(M_SOIL, so) LAYER(M_BED, be) }
 float gw = (1. - pv) * (1. - so) * (1. - be) * (1. - wc);
 if (gw > .01) { // Wiese: Halme im Nahbereich, Klee und trockene Flecken in der Fläche
  float big = vn(vWp*.055+11.), clo = smoothstep(.52,.66, vn(vWp*.33+4.) + n2*.25); sCol = mix(sCol, sCol*vec3(1.17,1.08,.80), smoothstep(.45,.72,big)*.55*gw); sCol = mix(sCol, sCol*vec3(.74,.90,.86), clo*.5*gw);
  float ff = 1. - smoothstep(.035,.16, gPx); if (ff > .01) { vec3 w = vWp + (vn(vWp*1.7)-.5)*.4; float nf = 1. - smoothstep(.02,.07, gPx), bl = vn(w*7.5)*.42 + (nf > 0. ? mix(.5, vn(w*19.+3.), nf) : .5)*.58; sCol *= mix(vec3(1.), mix(vec3(.72,.80,.86), vec3(1.22,1.17,.96), smoothstep(.22,.78, bl)), .85*ff*gw); } }
 LAYER(M_CLIFF, wc)
 gRock = wc; if (wc > .003) { gStr = strata(vWp, vWn); float far = smoothstep(.10,.55, gPx); sCol *= mix(1., mix(mix(.62 + .34*smoothstep(.34, .62, vn(vWp*.21 + 40.)), 1., gStr.y) * mix(.84, 1.14, gStr.z) * (gPx < .05 ? mix(1., mix(.93, 1.07, vn(vWp*vec3(.6,9.,.6))), 1. - smoothstep(.015,.05, gPx)) : 1.), .93, far), wc); }
 sCol *= 1. + n2*.10; }
#endif
#ifdef VARY
sCol *= mix(vec3(.88,.94,1.02), vec3(1.12,1.06,.92), vTint);
#endif
diffuseColor.rgb = sCol;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = sRo;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = sMe;')
      .replace('#include <normal_fragment_maps>', `
gSx = dFdx(-vViewPosition); gSy = dFdy(-vViewPosition); vec2 gD = vec2(dFdx(gH), dFdy(gH));
if (gH != 0.) { vec2 d = gD; normal = bumpN(normal, d * min(1., .8 * gPx / max(length(d), 1e-7)), faceDirection); }
else if (sBmp.y > 0.) { vec3 q = vOp*sBmp.x; vec3 fw3 = fwidth(q); float fw = max(fw3.x, max(fw3.y, fw3.z)), fade = 1. - smoothstep(BFERN, fw);
 if (fade > .01) { float h = (vn(q)*.7 + vn(q*2.3+4.)*.3) * sBmp.y * .55 / sBmp.x * fade; normal = bumpN(normal, vec2(dFdx(h), dFdy(h)), faceDirection); } }
#ifdef TERRAIN
float gSe = step(abs(vWn.z), abs(vWn.x)); gSe = abs(dFdx(gSe)) + abs(dFdy(gSe)); // wo die Lagen die Richtung wechseln, springt die Zeichnung: dort keine Ableitung
if (gRock > .02 && gSe < .5) { float h = gStr.x * .30 * gRock * (1. - smoothstep(.012,.06, gPx)); vec2 d = vec2(dFdx(h), dFdy(h)); float dl = length(d) / max(gPx, 1e-4); normal = bumpN(normal, d * min(1., 1.1/max(dl, 1e-4)), faceDirection); }
#endif`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = sCol * sGl;')
      .replace('#include <aomap_fragment>', `
{ float ao = vAo; vec3 ac = mix(vec3(ao), vec3(1.), sCol*(1.-ao)*.55); reflectedLight.indirectDiffuse *= ac; reflectedLight.directDiffuse *= mix(vec3(1.), ac, .45);
 float so = clamp(pow(saturate(dot(geometryNormal, geometryViewDir)) + ao, exp2(-16.*sRo - 1.)) - 1. + ao, 0., 1.); reflectedLight.indirectSpecular *= so; reflectedLight.directSpecular *= mix(1., ao, .5);
 if (gTr > 0.) { float sw = max(0., dot(normalize(vWp - cameraPosition), uSun)); reflectedLight.indirectDiffuse += sCol * vec3(1.15,1.02,.45) * (.16 + .75*sw*sw*sw) * ao * ao * gTr; }
 float rim = pow(1. - saturate(dot(geometryNormal, geometryViewDir)), 3.); reflectedLight.indirectDiffuse += rim * sBmp.z * (sCol*.6+.25) * ao * .8; }`)
      .replace('#include <tonemapping_fragment>', `
{ float dist = length(vViewPosition); float hz = (1. - exp(-max(0., dist - uHazeK.x) * uHazeK.y)) * uHazeK.z; vec3 vd = normalize(vWp - cameraPosition);
 vec3 hc = mix(uHaze, uHaze2, smoothstep(-.02, .22, vd.y)*.6) * 1.05; hc += vec3(.35,.2,.06) * pow(max(0., dot(vd, uSun)), 6.) * .6; gl_FragColor.rgb = mix(gl_FragColor.rgb, hc, hz); }
#include <tonemapping_fragment>`).replace('#include <fog_fragment>', '');
    if (o.terrain) for (const [k, v] of [['M_PAVE', 'pave'], ['M_SOIL', 'soil'], ['M_BED', 'bed'], ['M_CLIFF', 'cliff']]) s.fragmentShader = s.fragmentShader.replaceAll(k, String(MAT[v]));
  };
  cache.set(key, m); return m;
}
/** AgX mit etwas mehr Kontrast und Sättigung, entspricht der freigegebenen Ansicht */
export function installLook() {
  THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\( vec3 color \) \{ return color; \}/, `
vec3 CustomToneMapping( vec3 color ) { vec3 q = AgXToneMapping(color); q = pow(max(q, 0.), vec3(1./2.2)); q = mix(vec3(.46), q, 1.16); float l = dot(q, vec3(.2126,.7152,.0722)); q = mix(vec3(l), q, 1.20); return pow(clamp(q, 0., 1.), vec3(2.2)); }`);
}
/** Geometrie aus eigenem Code mit Material und Verdeckung versehen */
export function paint(g: THREE.BufferGeometry, mat: string | number, ao: number | ((x: number, y: number, z: number) => number) = 1) {
  const p = g.getAttribute('position'), n = p.count, a = new Uint8Array(n * 2), mi = typeof mat === 'number' ? mat : MAT[mat];
  if (mi === undefined) throw new Error(`Material ${mat} fehlt`);
  for (let i = 0; i < n; i++) { a[i * 2] = Math.round(255 * (typeof ao === 'number' ? ao : ao(p.getX(i), p.getY(i), p.getZ(i)))); a[i * 2 + 1] = mi; }
  g.setAttribute('am', new THREE.BufferAttribute(a, 2)); g.deleteAttribute('uv'); return g;
}
