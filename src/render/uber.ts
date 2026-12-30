import * as THREE from 'three';
import raw from './materials.json';

interface Def { c1: string; c2?: string; scale?: number; stretch?: number[]; lo?: number; hi?: number; rough: number; metal?: number; bump?: number[]; sheen?: number; glow?: number;
  /** Maserung: Stärke und Dichte je Meter, folgt der Streckung */ grain?: [number, number]; /** Abrieb an runden Kanten, 0 bis 1 */ wear?: number;
  /** Mauer: Anteil abgeplatzter Putz (1 = ganz Ziegel) und Regenspuren, nur mit `wall` */ brick?: number; streak?: number }
const base = raw as unknown as Record<string, Def>;
/** Fellfarben der vier Temperamente, dazu die Handschuhe des Prokuristen */
const extra: Record<string, Def> = {
  fur1: { ...base.fur, c1: '#B9774A', c2: '#A3643B' }, furl1: { ...base.furl, c1: '#F1CDA9', c2: '#E6BA92' },
  fur2: { ...base.fur, c1: '#7C7472', c2: '#69615F' }, furl2: { ...base.furl, c1: '#CFC4BA', c2: '#BFB2A6' },
  fur3: { ...base.fur, c1: '#5A3A34', c2: '#4A2E2A' }, furl3: { ...base.furl, c1: '#CFA283', c2: '#BF9072' },
  dust: { c1: '#E9D9C8', c2: '#D6C0AE', scale: 2, rough: 1 }, spray: { c1: '#DFF3F0', c2: '#B7DFDC', scale: 2, rough: 0.4 },
  grass: { c1: '#548F47', c2: '#86B259', scale: 0.12, lo: 0.3, hi: 0.72, rough: 0.95 }, flower: { c1: '#F6E3DA', c2: '#E98A78', scale: 0.6, lo: 0.5, hi: 0.55, rough: 0.9 },
  gold: { ...base.gold, c1: '#FFC02A', c2: '#FFAA14', metal: 0.78, rough: 0.2, glow: 0.13 }, goldfill: { ...base.goldfill, c1: '#EE970E', c2: '#DE8408', metal: 0.6, rough: 0.34, glow: 0.07 },
  track: { c1: '#C79B82', c2: '#AD8069', scale: 1.1, rough: 0.96, bump: [7, 0.7], grain: [0.3, 14] },
  ghost: { c1: '#FFF6E2', rough: 0.6, glow: 0.35 }, ghostred: { c1: '#F0533F', rough: 0.6, glow: 0.3 },
};
const all: Record<string, Def> = { ...base, ...extra };
export const MAT: Record<string, number> = Object.fromEntries(Object.keys(all).map((k, i) => [k, i]));
export const BASE_COUNT = Object.keys(base).length;

const c = new THREE.Color();
function table() {
  const names = Object.keys(all), w = names.length, h = 6, d = new Float32Array(w * h * 4);
  names.forEach((n, i) => {
    const m = all[n], s = m.scale ?? 3, st = m.stretch ?? [1, 1, 1];
    const put = (row: number, v: number[]) => d.set(v, (row * w + i) * 4);
    c.set(m.c1); put(0, [c.r, c.g, c.b, m.rough]); c.set(m.c2 ?? m.c1); put(1, [c.r, c.g, c.b, m.metal ?? 0]);
    put(2, [s * st[0], s * st[2], s * st[1], m.lo ?? 0.36]); // Blender: z hoch, hier: y hoch
    put(3, [m.hi ?? 0.66, m.bump?.[0] ?? 0, m.bump?.[1] ?? 0, m.sheen ?? 0]); put(4, [m.glow ?? 0, m.grain?.[0] ?? 0, m.grain?.[1] ?? 0, m.wear ?? 0]); put(5, [m.brick ?? 0, m.streak ?? 0, 0, 0]);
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
export interface UberOpts { terrain?: boolean; sway?: boolean; /** wird durchsichtig, sobald es zwischen Kamera und Wagen steht (gilt für alles mit sway). «ende»: nur im ruhenden Schlussbild */ see?: boolean | 'ende'; vary?: boolean; fine?: boolean; ghost?: boolean; double?: boolean; coin?: boolean; wall?: boolean }
const cache = new Map<string, THREE.MeshStandardMaterial>();
/** Ein Material für alles: Farbe, Struktur und Glanz kommen je Eckpunkt aus der Materialtabelle. */
export function uber(o: UberOpts = {}): THREE.MeshStandardMaterial {
  const key = JSON.stringify(o), hit = cache.get(key); if (hit) return hit;
  U.uMat.value ??= table();
  const m = new THREE.MeshStandardMaterial({ side: o.double ? THREE.DoubleSide : THREE.FrontSide, transparent: !!o.ghost, opacity: o.ghost ? 0.62 : 1, depthWrite: !o.ghost });
  m.defines = { ...m.defines, ...(o.fine ? { FINE: '' } : {}), ...(o.terrain ? { TERRAIN: '' } : {}), ...(o.sway ? { SWAY: '' } : {}), ...(o.sway || o.see ? { SEE: o.see === 'ende' ? '1.' : '0.' } : {}), ...(o.vary ? { VARY: '' } : {}), ...(o.coin ? { COIN: '' } : {}), ...(o.wall ? { WALL: '' } : {}) };
  m.customProgramCacheKey = () => key;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    // streifendes Licht am Hang: mehr Abstand zur Schattenkarte, sonst grieselt die Böschung
    if (o.terrain) s.vertexShader = s.vertexShader.replace('#include <shadowmap_vertex>', THREE.ShaderChunk.shadowmap_vertex.replace('shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias', 'shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias * (1. + 9. * (1. - clamp(dot(shadowWorldNormal, uSun), 0., 1.)))'));
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
attribute vec2 am; varying float vAo; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; varying float vTint; uniform float uTime; uniform vec3 uSun;
#ifdef COIN
attribute vec2 inst;
#endif
#ifdef TERRAIN
attribute vec4 tw; varying vec4 vTw; varying vec3 vWn;
#endif`).replace('#include <begin_vertex>', `#include <begin_vertex>
vTint = .5; vAo = am.x / 255.; vMi = int(am.y + .5); vOp = position;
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
varying float vAo; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; varying float vTint; uniform sampler2D uMat; uniform float uTime; uniform vec3 uHaze, uHaze2, uHazeK, uSun; uniform vec4 uFocus;
#ifdef TERRAIN
varying vec4 vTw; varying vec3 vWn;
#endif
${NOISE}
vec3 bumpN(vec3 p, vec3 n, vec2 d, float fd){ vec3 sx = dFdx(p), sy = dFdy(p); vec3 r1 = cross(sy, n), r2 = cross(n, sx); float det = dot(sx, r1) * fd; vec3 g = sign(det) * (d.x*r1 + d.y*r2); return normalize(abs(det)*n - g); }
float gPx, gCu;
void surf(int i, vec3 q, out vec3 col, out float ro, out float me, out vec3 bmp, out float gl){
 vec4 a = texelFetch(uMat, ivec2(i,0),0), b = texelFetch(uMat, ivec2(i,1),0), k = texelFetch(uMat, ivec2(i,2),0), e = texelFetch(uMat, ivec2(i,3),0);
 float ks = gPx*max(k.x, max(k.y, k.z)), lf = smoothstep(.45, 1.5, ks), t = lf > .996 ? .5 : mix(smoothstep(k.w, e.x, fbmN(q*k.xyz, ks)), .5, lf); col = mix(a.rgb, b.rgb, t); ro = a.a; me = b.a; bmp = e.yzw; vec4 x = texelFetch(uMat, ivec2(i,4),0); gl = x.x;
 if (x.y > 0.) { float f = 1. - smoothstep(.12, .45, gPx*x.z); if (f > .01) { vec3 dq = q*k.xyz/max(k.x, max(k.y, k.z))*x.z; col *= 1. + (vn(dq)*.62 + vn(dq*2.1+5.)*.38 - .5) * 2. * x.y * f; } }
 if (x.w > 0. && gCu > 4.2 && gPx < .06) { float wn = vn(q*21.)*.6 + vn(q*47.)*.4, w = smoothstep(7., 20., gCu * (.35 + wn*1.3)) * x.w * (1. - smoothstep(.02, .06, gPx)); col = mix(col, col*.45 + vec3(.40,.36,.31), w); ro = mix(ro, .8, w); }
#ifdef WALL
 vec4 y = texelFetch(uMat, ivec2(i,5),0);
 if (y.x > 0.) { // abgeplatzter Putz: darunter Ziegel im Läuferverband
  float n = 1., th = mix(.80, .30, y.x); if (y.x < .99) { n = fbmN(q*.36 + 17., gPx*.36); if (abs(n - th) < .1) n += (vn(q*3.1)-.5)*.10; } float ex = y.x > .99 ? 1. : smoothstep(th, th+.012, n), ff = 1. - smoothstep(.03, .14, gPx);
  if (ex > .0) { vec2 bq = vec2((q.x+q.z)/.62, q.y/.27); bq.x += .5*mod(floor(bq.y), 2.); vec2 id = floor(bq), g = abs(fract(bq)-.5)*vec2(.62,.27); float j = max(smoothstep(.31-.034, .31-.016, g.x), smoothstep(.135-.034, .135-.016, g.y)); vec3 bc = y.x > .99 ? col : vec3(.50,.20,.145);
   bc *= mix(1., mix(.74, 1.20, h13(vec3(id, 4.))), ff); bc = mix(bc, vec3(.60,.50,.43), j*.62*ff); col = mix(col, bc, ex); }
  col *= 1. - .42 * smoothstep(th-.045, th, n) * (1. - ex) * step(y.x, .98); }
 if (y.y > 0.) { float s = vn(vec3(q.x*2.6, q.y*.22, q.z*2.6)+5.)*.62; s += s < .16 ? .19 : oct(vec3(q.x*7.5, q.y*.5, q.z*7.5), gPx*7.5)*.38; col *= 1. - y.y*.52*smoothstep(.54,.86,s); col *= mix(1., .80, y.y*smoothstep(1.5,.0,q.y)); }
#endif
}
#ifdef TERRAIN
// Felslagen: Kissen mit versetzten Fugen. x Höhe, y Fuge, z Ton
vec3 strata(vec3 p, vec3 n){ float y = p.y*.72 + (vn(p*.10+3.)-.5)*3.4 + (vn(p*.42)-.5)*.8, b = floor(y), f = y - b, u = (abs(n.x) > abs(n.z) ? p.z : p.x)*(.15 + .12*h13(vec3(b,8.,3.))) + h13(vec3(b,1.,2.))*9. + (vn(p*.35+9.)-.5)*1.1, c = floor(u), g = u - c;
 float e = 1. - pow(abs(2.*f-1.), 2.6), s = 1. - pow(abs(2.*g-1.), 14.); return vec3(smoothstep(0., .8, e) * mix(.62, 1., s), smoothstep(0., .5, e) * mix(.7, 1., smoothstep(0., .6, s)), h13(vec3(b,c,5.))); }
float gRock; vec3 gStr;
#endif`)
      .replace('#include <color_fragment>', `
vec3 sCol, sBmp; float sRo, sMe, sGl; gPx = length(fwidth(vWp)); gCu = length(fwidth(normalize(vNormal))) / max(gPx, 1e-4);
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
 #define LAYER(I,W) if (W > .003) { surf(I, vOp, c2, r2, m2, b2, g2); sCol = mix(sCol, c2, W); sRo = mix(sRo, r2, W); sBmp = mix(sBmp, b2, step(.5, W)); }
 if (wc < .997) { LAYER(M_PAVE, pv)
 if (pv > .02) { vec2 gq = vWp.xz/vec2(1.9,1.25); gq.x += step(.5, fract(gq.y*.5))*.5; vec2 gi = floor(gq), gf = abs(fract(gq)-.5)*vec2(1.9,1.25); float pf = 1. - smoothstep(.02,.16, gPx); float jl = max(smoothstep(.905,.94,gf.x), smoothstep(.58,.615,gf.y)); sCol *= 1. + pv*pf*((h13(vec3(gi,3.))-.5)*.13 - jl*.30); }
 LAYER(M_SOIL, so) LAYER(M_BED, be) }
 float gw = (1. - pv) * (1. - so) * (1. - be) * (1. - wc);
 if (gw > .01) { // Wiese: Halme im Nahbereich, Klee und trockene Flecken in der Fläche
  float big = vn(vWp*.055+11.), clo = smoothstep(.52,.66, vn(vWp*.33+4.) + n2*.25); sCol = mix(sCol, sCol*vec3(1.17,1.08,.80), smoothstep(.45,.72,big)*.55*gw); sCol = mix(sCol, sCol*vec3(.74,.90,.86), clo*.5*gw);
  float ff = 1. - smoothstep(.035,.16, gPx); if (ff > .01) { vec3 w = vWp + (vn(vWp*1.7)-.5)*.4; float nf = 1. - smoothstep(.02,.07, gPx), bl = vn(w*7.5)*.42 + (nf > 0. ? mix(.5, vn(w*19.+3.), nf) : .5)*.58; sCol *= mix(vec3(1.), mix(vec3(.72,.80,.86), vec3(1.22,1.17,.96), smoothstep(.22,.78, bl)), .85*ff*gw); } }
 LAYER(M_CLIFF, wc)
 gRock = wc; if (wc > .003) { gStr = strata(vWp, vWn); float far = smoothstep(.10,.55, gPx); sCol *= mix(1., mix(mix(.56, 1., gStr.y) * mix(.84, 1.14, gStr.z) * (gPx < .05 ? mix(1., mix(.93, 1.07, vn(vWp*vec3(.6,9.,.6))), 1. - smoothstep(.015,.05, gPx)) : 1.), .93, far), wc); }
 sCol *= 1. + n2*.10; }
#endif
#ifdef VARY
sCol *= mix(vec3(.88,.94,1.02), vec3(1.12,1.06,.92), vTint);
#endif
diffuseColor.rgb = sCol;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = sRo;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = sMe;')
      .replace('#include <normal_fragment_maps>', `
if (sBmp.y > 0.) { vec3 q = vOp*sBmp.x; vec3 fw3 = fwidth(q); float fw = max(fw3.x, max(fw3.y, fw3.z)), fade = 1. - smoothstep(.05, .24, fw);
 if (fade > .01) { float h = (vn(q)*.7 + vn(q*2.3+4.)*.3) * sBmp.y * .55 / sBmp.x * fade; normal = bumpN(-vViewPosition, normal, vec2(dFdx(h), dFdy(h)), faceDirection); } }
#ifdef TERRAIN
if (gRock > .02) { float h = gStr.x * .30 * gRock * (1. - smoothstep(.012,.06, gPx)); vec2 d = vec2(dFdx(h), dFdy(h)); float dl = length(d) / max(gPx, 1e-4); normal = bumpN(-vViewPosition, normal, d * min(1., 1.1/max(dl, 1e-4)), faceDirection); }
#endif`)
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance = sCol * sGl;')
      .replace('#include <aomap_fragment>', `
{ float ao = vAo; vec3 ac = mix(vec3(ao), vec3(1.), sCol*(1.-ao)*.55); reflectedLight.indirectDiffuse *= ac; reflectedLight.directDiffuse *= mix(vec3(1.), ac, .45);
 float so = clamp(pow(saturate(dot(geometryNormal, geometryViewDir)) + ao, exp2(-16.*sRo - 1.)) - 1. + ao, 0., 1.); reflectedLight.indirectSpecular *= so; reflectedLight.directSpecular *= mix(1., ao, .5);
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
