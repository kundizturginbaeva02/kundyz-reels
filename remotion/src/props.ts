import * as T from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {random} from 'remotion';
import {mat, GOLD, merged} from './figure';
export const rr = (k: string, a: number, b: number) => a + (b - a) * random(k);
const M = (p: T.Object3D, g: T.BufferGeometry, m: T.Material, x = 0, y = 0, z = 0, sh = true) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = sh; p.add(o); return o; };
const chrome = () => mat(0xd6d9e0, 1, 0.2);

export const micHead = (inside = false) => { // радиусы шамамен 0.42
  const g = new T.Group();
  const core = M(g, new T.CapsuleGeometry(0.4, 0.5, 12, 40).scale(1, 1, 0.8), inside ? mat(0x0c0a0a, 0.3, 0.5, {side: T.DoubleSide, emissive: 0x2a1604, emissiveIntensity: 0.6}) : mat(0x131316, 0.6, 0.45)); core.receiveShadow = false;
  const rings: T.BufferGeometry[] = [];
  for (let i = -5; i <= 5; i++) { const y = i * 0.118, a = Math.abs(y) > 0.25 ? Math.sqrt(Math.max(0.02, 1 - ((Math.abs(y) - 0.25) / 0.42) ** 2)) : 1; rings.push(new T.TorusGeometry(0.42 * a, 0.026, 10, 48).rotateX(Math.PI / 2).scale(1, 1, 0.82).translate(0, y, 0)); }
  M(g, merged(rings), chrome());
  const bars: T.BufferGeometry[] = [];
  for (const s of [-1, 1]) for (const x of [-0.17, 0, 0.17]) bars.push(new T.TorusGeometry(0.64, 0.03, 10, 40, 1.72).rotateZ(-0.86).scale(0.58, 1, 1).rotateY(-Math.PI / 2 * s).translate(x, 0, 0));
  M(g, merged(bars), GOLD());
  M(g, new T.TorusGeometry(0.43, 0.05, 14, 56).rotateX(Math.PI / 2).scale(1, 1, 0.82), GOLD());
  return g;
};
export const mic = (h = 1.28) => {
  const g = new T.Group(), H = micHead(); H.scale.setScalar(0.24); H.position.y = h; g.add(H);
  M(g, new T.CylinderGeometry(0.022, 0.034, 0.09, 24), chrome(), 0, h - 0.19, 0);
  M(g, new T.CylinderGeometry(0.0125, 0.0125, h - 0.2, 16), chrome(), 0, (h - 0.2) / 2, 0);
  M(g, new T.CylinderGeometry(0.024, 0.024, 0.07, 20), GOLD(), 0, h * 0.55, 0);
  M(g, new T.LatheGeometry([[0, 0], [0.19, 0], [0.19, 0.015], [0.15, 0.03], [0.04, 0.045], [0.02, 0.08], [0, 0.08]].map(([x, y]) => new T.Vector2(x + 1e-4, y)), 48), mat(0x1b1c20, 0.9, 0.3));
  return g;
};
export const coinGeo = (r = 1) => {
  const seg = 48, star = new T.Shape(); for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2, q = i % 2 ? 0.25 : 0.55; (i ? star.lineTo : star.moveTo).call(star, Math.cos(a) * q, Math.sin(a) * q); }
  const st = new T.ExtrudeGeometry(star, {depth: 0.03, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 1});
  return merged([new T.CylinderGeometry(1, 1, 0.15, seg).rotateX(Math.PI / 2), new T.TorusGeometry(0.9, 0.075, 8, seg).translate(0, 0, 0.06), new T.TorusGeometry(0.9, 0.075, 8, seg).translate(0, 0, -0.06), st.clone().translate(0, 0, 0.065), st.clone().rotateY(Math.PI).translate(0, 0, -0.065)]).scale(r, r, r);
};
export const coin = (r = 0.15) => { const g = new T.Group(); M(g, coinGeo(r), GOLD()); return g; };
const BOOKC = [0x8a2433, 0x1f4a7a, 0x2a6b47, 0x8a5a1c, 0x5a2f74, 0x146b73];
export const book = (i: number, w = 0.95, h = 0.17, d = 0.68, inside = false) => {
  const g = new T.Group(), c = mat(BOOKC[i % 6], 0.1, 0.42, inside ? {side: T.DoubleSide} : {}), t = h * 0.13;
  for (const s of [-1, 1]) M(g, new RoundedBoxGeometry(w, t, d, 3, t * 0.45), c, 0, s * (h - t) / 2, 0);
  M(g, new T.CylinderGeometry(h / 2, h / 2, d, 20, 1, false, Math.PI, Math.PI).rotateX(Math.PI / 2).scale(0.45, 1, 1), c, -w / 2 + 0.012, 0, 0);
  M(g, new T.BoxGeometry(w * 0.955, h - 2 * t, d * 0.94), mat(0xeadfc6, 0, 0.9, inside ? {side: T.DoubleSide} : {}), 0.006, 0, 0);
  const ln: T.BufferGeometry[] = []; for (let k = -2; k <= 2; k++) ln.push(new T.BoxGeometry(w * 0.958, 0.003, d * 0.943).translate(0.006, k * (h - 2 * t) / 6, 0)); M(g, merged(ln), mat(0xb8a988, 0, 0.9));
  const fr = (a: number, b: number) => [new T.BoxGeometry(a, 0.004, 0.012).translate(0, 0, b / 2), new T.BoxGeometry(a, 0.004, 0.012).translate(0, 0, -b / 2), new T.BoxGeometry(0.012, 0.004, b).translate(a / 2, 0, 0), new T.BoxGeometry(0.012, 0.004, b).translate(-a / 2, 0, 0)];
  const deco = [...fr(w * 0.78, d * 0.76), new T.CylinderGeometry(d * 0.12, d * 0.12, 0.004, 6)];
  for (const s of [-1, 1]) M(g, merged(deco.map((x) => x.clone().translate(0, s * (h / 2 + 0.001), 0))), GOLD());
  return g;
};
export const phone = (s = 1) => {
  const g = new T.Group(); M(g, new RoundedBoxGeometry(0.075, 0.15, 0.01, 4, 0.005), mat(0x6f7f9c, 0.85, 0.28));
  M(g, new T.PlaneGeometry(0.067, 0.14), new T.MeshBasicMaterial({color: new T.Color(0x9cc8ff).multiplyScalar(2.2)}), 0, 0, 0.0056, false);
  for (let i = 0; i < 4; i++) M(g, new T.PlaneGeometry(0.052, 0.024), new T.MeshBasicMaterial({color: new T.Color([0xffffff, 0x3f78e0][i % 2]).multiplyScalar(1.7)}), 0, 0.045 - i * 0.03, 0.0062, false);
  const bk = new T.Mesh(new RoundedBoxGeometry(0.026, 0.05, 0.006, 3, 0.003), mat(0x2b2d33, 0.9, 0.2)); bk.position.set(0.018, 0.043, -0.006); g.add(bk); const fl = new T.Mesh(new T.CircleGeometry(0.006, 16), new T.MeshBasicMaterial({color: new T.Color(0xffffff).multiplyScalar(3)})); fl.position.set(-0.008, 0.06, -0.0056); fl.rotation.y = Math.PI; g.add(fl);
  g.scale.setScalar(s); return g;
};
export const seats = (rows: number, cols: number) => {
  const a = merged([new RoundedBoxGeometry(0.46, 0.56, 0.1, 3, 0.04).translate(0, 0.62, 0), new RoundedBoxGeometry(0.44, 0.1, 0.4, 3, 0.04).translate(0, 0.4, -0.2), new T.BoxGeometry(0.05, 0.3, 0.36).translate(0.25, 0.42, -0.16), new T.BoxGeometry(0.05, 0.3, 0.36).translate(-0.25, 0.42, -0.16)]);
  const m = new T.InstancedMesh(a, mat(0x5a1624, 0.05, 0.6), rows * cols), o = new T.Object3D(); let k = 0;
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const x = (c - (cols - 1) / 2) * 0.56; o.position.set(x + (x > 0 ? 0.45 : -0.45), 0, 2.6 + r * 0.95); o.updateMatrix(); m.setMatrixAt(k++, o.matrix); }
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m;
};
export const inst = (g: T.BufferGeometry, m: T.Material, n: number) => { const q = new T.InstancedMesh(g, m, n); q.castShadow = true; q.frustumCulled = false; return q; };
const O = new T.Object3D();
export const setInst = (m: T.InstancedMesh, f: (i: number, o: T.Object3D) => void) => { for (let i = 0; i < m.count; i++) { O.position.set(0, 0, 0); O.rotation.set(0, 0, 0); O.scale.setScalar(1); f(i, O); O.updateMatrix(); m.setMatrixAt(i, O.matrix); } m.instanceMatrix.needsUpdate = true; };

export const cone = (color: number, r: number, h: number, op: number) => {
  const m = new T.ShaderMaterial({transparent: true, depthWrite: false, side: T.BackSide, blending: T.AdditiveBlending, uniforms: {c: {value: new T.Color(color)}, o: {value: op}, t: {value: 0}},
    vertexShader: 'varying vec3 n,v;varying vec2 u;void main(){u=uv;vec4 p=modelViewMatrix*vec4(position,1.);v=normalize(-p.xyz);n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*p;}',
    fragmentShader: 'uniform vec3 c;uniform float o,t;varying vec3 n,v;varying vec2 u;void main(){float e=pow(abs(dot(normalize(n),normalize(v))),1.6);float s=.82+.18*sin(u.x*44.+t*.9)*sin(u.x*17.-t*.6);gl_FragColor=vec4(c*e*s*o*.55*(.15+.85*u.y*u.y),1.);}'});
  const o = new T.Mesh(new T.ConeGeometry(r, h, 64, 1, true), m); o.position.y = h / 2; o.renderOrder = 5; return o;
};
let dot: T.CanvasTexture | null = null;
export const soft = () => { if (!dot) { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(0.35, '#fff8'); g.addColorStop(1, '#0000'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); dot = new T.CanvasTexture(c); } return dot; };
export const dust = (n: number, color: number, size: number, op = 1) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array(n * 3), 3)); const p = new T.Points(g, new T.PointsMaterial({map: soft(), color: new T.Color(color).multiplyScalar(2), size, transparent: true, opacity: op, depthWrite: false, blending: T.AdditiveBlending, sizeAttenuation: true})); p.frustumCulled = false; p.renderOrder = 6; return p; };
export const setDust = (p: T.Points, f: (i: number) => [number, number, number]) => { const a = p.geometry.attributes.position as T.BufferAttribute; for (let i = 0; i < a.count; i++) a.setXYZ(i, ...f(i)); a.needsUpdate = true; };
export const glow = (color: number, s: number, op: number) => { const q = new T.Sprite(new T.SpriteMaterial({map: soft(), color: new T.Color(color), transparent: true, opacity: op, blending: T.AdditiveBlending, depthWrite: false})); q.scale.setScalar(s); q.renderOrder = 7; return q; };

export const floor = (kind: 'wood' | 'wet' | 'hall') => {
  const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d')!; const r = (k: string, a: number, b: number) => rr(kind + k, a, b);
  const d = document.createElement('canvas'); d.width = d.height = 1024; const y = d.getContext('2d')!;
  if (kind === 'wet') { x.fillStyle = '#23262e'; x.fillRect(0, 0, 1024, 1024); y.fillStyle = '#888'; y.fillRect(0, 0, 1024, 1024); for (let i = 0; i < 2600; i++) { x.fillStyle = `rgba(255,255,255,${r('a' + i, 0, 0.05)})`; x.fillRect(r('x' + i, 0, 1024), r('y' + i, 0, 1024), 3, 3); } for (let i = 0; i < 26; i++) { y.fillStyle = 'rgba(20,20,20,.5)'; y.beginPath(); y.ellipse(r('px' + i, 0, 1024), r('py' + i, 0, 1024), r('pr' + i, 40, 150), r('pq' + i, 20, 70), 0, 0, 7); y.fill(); } }
  else { const b = kind === 'wood' ? [92, 58, 34] : [60, 52, 58]; for (let i = 0; i < 12; i++) { const k = r('b' + i, 0.75, 1.15); x.fillStyle = `rgb(${b.map((v) => v * k | 0)})`; x.fillRect(i * 85.34, 0, 86, 1024); const q = r('q' + i, 70, 120) | 0; y.fillStyle = `rgb(${q},${q},${q})`; y.fillRect(i * 85.34, 0, 86, 1024); for (let j = 0; j < 26; j++) { x.strokeStyle = `rgba(0,0,0,${r(i + 'g' + j, 0.03, 0.16)})`; x.beginPath(); const X = i * 85.34 + r(i + 'gx' + j, 2, 84); x.moveTo(X, 0); x.bezierCurveTo(X + r(i + 'u' + j, -8, 8), 340, X + r(i + 'v' + j, -8, 8), 680, X, 1024); x.stroke(); } x.fillStyle = '#0009'; x.fillRect(i * 85.34, 0, 2.5, 1024); x.fillRect(i * 85.34, r('s' + i, 0, 1000), 86, 2.5); } }
  const t = new T.CanvasTexture(c), u = new T.CanvasTexture(d); t.colorSpace = T.SRGBColorSpace; for (const q of [t, u]) { q.wrapS = q.wrapT = T.RepeatWrapping; q.repeat.set(10, 10); q.anisotropy = 8; }
  const m = new T.Mesh(new T.PlaneGeometry(30, 30), new T.MeshStandardMaterial({map: t, roughnessMap: u, roughness: kind === 'wet' ? 0.6 : 0.95, metalness: 0.15})); m.rotation.x = -Math.PI / 2; m.receiveShadow = true; return m;
};
export const curtain = (w: number, h: number, color: number) => { const g = new T.PlaneGeometry(w, h, 200, 1), p = g.attributes.position as T.BufferAttribute; for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, 0.14 * Math.sin(x * 9) + 0.05 * Math.sin(x * 21 + 1)); } g.computeVertexNormals(); const m = new T.Mesh(g, mat(color, 0, 0.75, {side: T.DoubleSide})); m.position.y = h / 2; m.receiveShadow = true; return m; };
