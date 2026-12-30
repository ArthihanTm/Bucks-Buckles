import * as THREE from 'three';
import raw from './materials.json';

interface Def { c1: string; c2?: string; scale?: number; stretch?: number[]; lo?: number; hi?: number; rough: number; metal?: number; bump?: number[]; sheen?: number; glow?: number }
const base = raw as unknown as Record<string, Def>;
/** Fellfarben der vier Temperamente, dazu die Handschuhe des Prokuristen */
const extra: Record<string, Def> = {
  fur1: { ...base.fur, c1: '#B9774A', c2: '#A3643B' }, furl1: { ...base.furl, c1: '#F1CDA9', c2: '#E6BA92' },
  fur2: { ...base.fur, c1: '#7C7472', c2: '#69615F' }, furl2: { ...base.furl, c1: '#CFC4BA', c2: '#BFB2A6' },
  fur3: { ...base.fur, c1: '#5A3A34', c2: '#4A2E2A' }, furl3: { ...base.furl, c1: '#CFA283', c2: '#BF9072' },
  dust: { c1: '#E9D9C8', c2: '#D6C0AE', scale: 2, rough: 1 }, spray: { c1: '#DFF3F0', c2: '#B7DFDC', scale: 2, rough: 0.4 },
  grass: { c1: '#669B48', c2: '#9BBE5E', scale: 0.12, lo: 0.3, hi: 0.72, rough: 0.95 }, flower: { c1: '#F6E3DA', c2: '#E98A78', scale: 0.6, lo: 0.5, hi: 0.55, rough: 0.9 },
  gold: { ...base.gold, c1: '#FFC02A', c2: '#FFAA14', metal: 0.78, rough: 0.2, glow: 0.13 }, goldfill: { ...base.goldfill, c1: '#EE970E', c2: '#DE8408', metal: 0.6, rough: 0.34, glow: 0.07 },
  track: { c1: '#C79B82', c2: '#AD8069', scale: 1.1, rough: 0.96, bump: [7, 0.7] },
  ghost: { c1: '#FFF6E2', rough: 0.6, glow: 0.35 }, ghostred: { c1: '#F0533F', rough: 0.6, glow: 0.3 },
};
const all: Record<string, Def> = { ...base, ...extra };
export const MAT: Record<string, number> = Object.fromEntries(Object.keys(all).map((k, i) => [k, i]));
export const BASE_COUNT = Object.keys(base).length;

const c = new THREE.Color();
function table() {
  const names = Object.keys(all), w = names.length, h = 5, d = new Float32Array(w * h * 4);
  names.forEach((n, i) => {
    const m = all[n], s = m.scale ?? 3, st = m.stretch ?? [1, 1, 1];
    const put = (row: number, v: number[]) => d.set(v, (row * w + i) * 4);
    c.set(m.c1); put(0, [c.r, c.g, c.b, m.rough]); c.set(m.c2 ?? m.c1); put(1, [c.r, c.g, c.b, m.metal ?? 0]);
    put(2, [s * st[0], s * st[2], s * st[1], m.lo ?? 0.36]); // Blender: z hoch, hier: y hoch
    put(3, [m.hi ?? 0.66, m.bump?.[0] ?? 0, m.bump?.[1] ?? 0, m.sheen ?? 0]); put(4, [m.glow ?? 0, 0, 0, 0]);
  });
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
/** gemeinsame Werte aller Materialien */
export const U = {
  uMat: { value: null as unknown as THREE.DataTexture }, uTime: { value: 0 }, uHaze: { value: new THREE.Color('#F3D9C2') }, uHaze2: { value: new THREE.Color('#BFE6E6') }, uHazeK: { value: new THREE.Vector3(26, 0.0036, 0.72) }, uSun: { value: new THREE.Vector3(0, 1, 0) }, uFocus: { value: new THREE.Vector4(0, 0, 0, 0) },
};
const NOISE = /* glsl */`
float h13(vec3 p){ p = fract(p*.1031); p += dot(p, p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vn(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbmN(vec3 p){ float a = vn(p)*.55 + vn(p*2.03+7.1)*.28;
#ifdef FINE
 a += vn(p*4.1+3.3)*.17; return a;
#else
 return a*1.2;
#endif
}`;
export interface UberOpts { terrain?: boolean; sway?: boolean; vary?: boolean; fine?: boolean; ghost?: boolean; double?: boolean; coin?: boolean }
const cache = new Map<string, THREE.MeshStandardMaterial>();
/** Ein Material für alles: Farbe, Struktur und Glanz kommen je Eckpunkt aus der Materialtabelle. */
export function uber(o: UberOpts = {}): THREE.MeshStandardMaterial {
  const key = JSON.stringify(o), hit = cache.get(key); if (hit) return hit;
  U.uMat.value ??= table();
  const m = new THREE.MeshStandardMaterial({ side: o.double ? THREE.DoubleSide : THREE.FrontSide, transparent: !!o.ghost, opacity: o.ghost ? 0.62 : 1, depthWrite: !o.ghost });
  m.defines = { ...m.defines, ...(o.fine ? { FINE: '' } : {}), ...(o.terrain ? { TERRAIN: '' } : {}), ...(o.sway ? { SWAY: '' } : {}), ...(o.vary ? { VARY: '' } : {}), ...(o.coin ? { COIN: '' } : {}) };
  m.customProgramCacheKey = () => key;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
attribute vec2 am; varying float vAo; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; uniform float uTime;
#ifdef COIN
attribute vec2 inst;
#endif
#ifdef TERRAIN
attribute vec4 tw; varying vec4 vTw; varying vec3 vWn;
#endif`).replace('#include <begin_vertex>', `#include <begin_vertex>
vAo = am.x / 255.; vMi = int(am.y + .5); vOp = position;
#ifdef COIN
vAo *= inst.x; vOp += inst.y * 9.;
#endif
#ifdef TERRAIN
vTw = tw; vWn = normal;
#endif
#ifdef USE_INSTANCING
 #ifdef VARY
 vOp += instanceMatrix[3].xyz * 1.37;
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
varying float vAo; flat varying int vMi; varying vec3 vOp; varying vec3 vWp; uniform sampler2D uMat; uniform float uTime; uniform vec3 uHaze, uHaze2, uHazeK, uSun; uniform vec4 uFocus;
#ifdef TERRAIN
varying vec4 vTw; varying vec3 vWn;
#endif
${NOISE}
vec3 bumpN(vec3 p, vec3 n, vec2 d, float fd){ vec3 sx = dFdx(p), sy = dFdy(p); vec3 r1 = cross(sy, n), r2 = cross(n, sx); float det = dot(sx, r1) * fd; vec3 g = sign(det) * (d.x*r1 + d.y*r2); return normalize(abs(det)*n - g); }
float gPx;
void surf(int i, vec3 q, out vec3 col, out float ro, out float me, out vec3 bmp, out float gl){
 vec4 a = texelFetch(uMat, ivec2(i,0),0), b = texelFetch(uMat, ivec2(i,1),0), k = texelFetch(uMat, ivec2(i,2),0), e = texelFetch(uMat, ivec2(i,3),0);
 float t = mix(smoothstep(k.w, e.x, fbmN(q*k.xyz)), .5, smoothstep(.45, 1.5, gPx*max(k.x, max(k.y, k.z)))); col = mix(a.rgb, b.rgb, t); ro = a.a; me = b.a; bmp = e.yzw; gl = texelFetch(uMat, ivec2(i,4),0).x; }`)
      .replace('#include <color_fragment>', `
vec3 sCol, sBmp; float sRo, sMe, sGl; gPx = length(fwidth(vWp));
#ifdef SWAY
if (uFocus.w > 0.) { vec3 ab = uFocus.xyz - cameraPosition, ap = vWp - cameraPosition; float tt = dot(ap, ab) / dot(ab, ab); float dd = length(ap - ab*tt); float keep = min(max(smoothstep(1.1, 2.5, dd), smoothstep(.80, .95, tt)), smoothstep(1.3, 2.6, length(ap))); ivec2 px = ivec2(gl_FragCoord.xy) & 3; float by = float((px.x*5 + px.y*11 + px.x*px.y*3) % 16) / 16. + .03; if (keep < by) discard; }
#endif
surf(vMi, vOp, sCol, sRo, sMe, sBmp, sGl);
#ifdef TERRAIN
{ float n = fbmN(vWp*.55)-.5, n2 = vn(vWp*2.3)-.5; vec3 c2, b2; float r2, m2, g2;
 float steep = smoothstep(.70,.86, 1.-vWn.y + .62 + n*.22);
 float wc = max(steep, smoothstep(.45,.6, vTw.x + n*.4));
 #define LAYER(I,W) if (W > .003) { surf(I, vOp, c2, r2, m2, b2, g2); sCol = mix(sCol, c2, W); sRo = mix(sRo, r2, W); sBmp = mix(sBmp, b2, step(.5, W)); }
 float pv = smoothstep(.42,.58, vTw.w + n*.12); LAYER(M_PAVE, pv)
 if (pv > .02) { vec2 gq = vWp.xz/vec2(1.9,1.25); gq.x += step(.5, fract(gq.y*.5))*.5; vec2 gi = floor(gq), gf = abs(fract(gq)-.5)*vec2(1.9,1.25); float pf = 1. - smoothstep(.02,.16, gPx); float jl = max(smoothstep(.905,.94,gf.x), smoothstep(.58,.615,gf.y)); sCol *= 1. + pv*pf*((h13(vec3(gi,3.))-.5)*.13 - jl*.30); }
 LAYER(M_SOIL, smoothstep(.42,.58, vTw.y + n*.5 + n2*.15)) LAYER(M_BED, smoothstep(.42,.58, vTw.z + n*.4)) LAYER(M_CLIFF, wc)
 sCol *= 1. + n2*.10; }
#endif
diffuseColor.rgb = sCol;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = sRo;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = sMe;')
      .replace('#include <normal_fragment_maps>', `
if (sBmp.y > 0.) { vec3 q = vOp*sBmp.x; vec3 fw3 = fwidth(q); float fw = max(fw3.x, max(fw3.y, fw3.z)), fade = 1. - smoothstep(.35, 1.1, fw);
 if (fade > .01) { float h = (vn(q)*.7 + vn(q*2.3+4.)*.3) * sBmp.y * .55 / sBmp.x * fade; normal = bumpN(-vViewPosition, normal, vec2(dFdx(h), dFdy(h)), faceDirection); } }`)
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
