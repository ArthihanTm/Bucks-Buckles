import * as THREE from 'three';
import { make } from './models';
import { U } from './uber';
import { Rng } from '../core/rng';

/** Himmel, Sonne, Umgebungslicht. Tiefe warme Sonne, kühle Schatten. */
export class Sky {
  dome: THREE.Mesh; sun: THREE.DirectionalLight; dir = new THREE.Vector3(0.52, 0.62, 0.58).normalize(); clouds = new THREE.Group(); hemi: THREE.HemisphereLight;
  constructor(public scene: THREE.Scene, renderer: THREE.WebGLRenderer, public shadow = 2048) {
    const mat = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, uniforms: { uSun: U.uSun, uGray: { value: 0 } }, vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); vec4 p = projectionMatrix * vec4(mat3(modelViewMatrix)*position, 1.); gl_Position = p.xyww; }',
      fragmentShader: `varying vec3 vD; uniform vec3 uSun; uniform float uGray; void main(){ vec3 d = normalize(vD); float h = d.y;
 vec3 top = vec3(.030,.330,.68), mid = vec3(.50,.79,.80), low = vec3(1.,.77,.50); vec3 c = mix(low, mid, smoothstep(-.02,.16,h)); c = mix(c, top, smoothstep(.10,.62,h));
 float s = max(0., dot(d, uSun)); c += vec3(1.,.72,.42)*(pow(s,8.)*.18 + pow(s,90.)*.7 + smoothstep(.9994,.9998,s)*12.); if (h < 0.) c = mix(low, vec3(.42,.46,.32), smoothstep(0.,-.25,h)); c = mix(c, vec3(dot(c, vec3(.3,.5,.2)))*vec3(1.,.98,1.02), uGray); gl_FragColor = vec4(c, 1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`,
    });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(700, 32, 20), mat); this.dome.frustumCulled = false; this.dome.renderOrder = 10; // zuletzt, nur wo noch nichts steht
    U.uSun.value.copy(this.dir);
    // Umgebungslicht aus demselben Himmel, damit Gold und Stahl etwas zu spiegeln haben
    const s2 = new THREE.Scene(), env = this.dome.clone(); env.material = (mat as THREE.ShaderMaterial).clone(); (env.material as THREE.ShaderMaterial).uniforms.uSun = U.uSun; (env.material as THREE.ShaderMaterial).uniforms.uGray = { value: 0.62 }; (env.material as THREE.ShaderMaterial).toneMapped = false; s2.add(env);
    const g = new THREE.Mesh(new THREE.CircleGeometry(300, 24), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.30, 0.30, 0.20) })); g.rotation.x = -Math.PI / 2; g.position.y = -3; s2.add(g);
    for (let i = 0; i < 9; i++) { const a = i * 0.7 + 0.3, b = new THREE.Mesh(new THREE.SphereGeometry(6 + (i % 3) * 5, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.14, 0.24, 0.14) })); b.position.set(Math.cos(a) * 60, 1, Math.sin(a) * 60); s2.add(b); }
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(s2, 0.02, 0.1, 1000).texture; scene.environmentIntensity = 0.56; pm.dispose();
    this.hemi = new THREE.HemisphereLight('#CFDDEA', '#C08A78', 0.42); scene.add(this.hemi);
    this.sun = new THREE.DirectionalLight('#FFD9A8', 4.6); this.sun.castShadow = true; this.sun.shadow.mapSize.set(shadow, shadow); const c = this.sun.shadow.camera; c.near = 1; c.far = 190; this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.045; this.sun.shadow.radius = 3.2; this.extent(34);
    scene.add(this.sun, this.sun.target, this.dome);
    const r = new Rng(5); for (let i = 0; i < 17; i++) { const w = make('wolke', {}, false), a = (i / 17) * 6.283 + r.range(-0.15, 0.15), d = r.range(230, 330); w.position.set(Math.cos(a) * d, r.range(48, 105), Math.sin(a) * d); w.scale.setScalar(r.range(5, 11)); w.rotation.y = -a + Math.PI / 2; this.clouds.add(w); }
    scene.add(this.clouds);
  }
  ext = 0;
  extent(e: number) { if (Math.abs(e - this.ext) < 0.5) return; this.ext = e; const c = this.sun.shadow.camera; c.left = c.bottom = -e; c.right = c.top = e; c.updateProjectionMatrix(); }
  /** Schattenausschnitt folgt dem Blick, auf ganze Texel gerundet */
  follow(at: THREE.Vector3, cam: THREE.Vector3, t: number) {
    const st = (this.ext * 2) / this.sun.shadow.mapSize.x, x = Math.round(at.x / st) * st, z = Math.round(at.z / st) * st;
    this.sun.target.position.set(x, at.y, z); this.sun.position.copy(this.sun.target.position).addScaledVector(this.dir, 90); this.sun.target.updateMatrixWorld(); this.dome.position.copy(cam); this.clouds.rotation.y = t * 0.0011;
  }
}
