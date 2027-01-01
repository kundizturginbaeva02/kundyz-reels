// Адам пішінді 3D фигурка: буындары бар, сөйлейді, жүреді, қолын қимылдатады.
import * as T from 'three';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const cache = new Map<string, T.MeshStandardMaterial>();
export const mat = (color: number | string, metalness = 0, roughness = 0.5, extra: any = {}) => {
  const k = JSON.stringify([color, metalness, roughness, extra]);
  if (!cache.has(k)) cache.set(k, new T.MeshStandardMaterial({color, metalness, roughness, ...extra}));
  return cache.get(k)!;
};
export const GOLD = () => mat(0xf2b23c, 1, 0.24);
const sph = (r: number, sx = 1, sy = 1, sz = 1, w = 32, h = 24) => new T.SphereGeometry(r, w, h).scale(sx, sy, sz);
const add = (p: T.Object3D, g: T.BufferGeometry, m: T.Material, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => {
  const o = new T.Mesh(g, m);
  o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.castShadow = o.receiveShadow = true; p.add(o); return o;
};
const limb = (r1: number, r2: number, len: number) => {
  // жоғарысы r1, төмені r2, төмен қарай созылған жұмсақ түтік
  const pts: T.Vector2[] = [];
  for (let i = 0; i <= 8; i++) { const a = (i / 8) * Math.PI / 2; pts.push(new T.Vector2(Math.sin(a) * r2, -len - Math.cos(a) * r2)); }
  for (let i = 0; i <= 8; i++) { const a = (i / 8) * Math.PI / 2; pts.push(new T.Vector2(Math.cos(a) * r1, Math.sin(a) * r1)); }
  return new T.LatheGeometry(pts, 24);
};

export type Look = {
  skin?: number; hair?: number; style?: 'short' | 'slick' | 'long' | 'bun' | 'bald' | 'cap'; beard?: boolean;
  top?: number; kind?: 'sweater' | 'suit' | 'shirt'; pants?: number; shoe?: number; brow?: 'sad' | 'proud' | 'calm' | 'angry'; old?: boolean; tie?: number;
};
export type Arm = {x?: number; y?: number; z?: number; e?: number; ez?: number};
export type Pose = {
  lean?: number; turn?: number; bend?: number; head?: [number, number, number]; L?: Arm; R?: Arm;
  legL?: [number, number]; legR?: [number, number]; mouth?: number; smile?: number; blink?: number; drop?: number; breath?: number;
};

export class Figure {
  root = new T.Group(); hips = new T.Group(); chest = new T.Group(); headG = new T.Group();
  arm: Record<'L' | 'R', {s: T.Group; e: T.Group; hand: T.Group; finger: T.Mesh}> = {} as any;
  leg: Record<'L' | 'R', {h: T.Group; k: T.Group}> = {} as any;
  mouth!: T.Mesh; grin!: T.Mesh; lids: T.Mesh[] = []; eyes: T.Object3D[] = [];
  constructor(l: Look = {}) {
    const skin = mat(l.skin ?? 0xd99a6c, 0, 0.52), hair = mat(l.hair ?? 0x1a1310, 0, 0.62), top = mat(l.top ?? 0x8a8d93, 0, l.kind === 'suit' ? 0.5 : 0.82);
    const pants = mat(l.pants ?? 0x23262e, 0, 0.7), shoe = mat(l.shoe ?? 0x120e0c, 0.1, 0.28), white = mat(0xf6f3ec, 0, 0.6);
    const suit = l.kind === 'suit';
    this.root.add(this.hips); this.hips.position.y = 0.62; this.hips.add(this.chest);
    add(this.hips, sph(0.175, 1, 0.72, 0.78), pants, 0, 0.0, 0);
    // кеуде
    const prof: [number, number][] = suit
      ? [[0.0, -0.1], [0.2, -0.1], [0.215, -0.04], [0.19, 0.12], [0.205, 0.26], [0.235, 0.36], [0.225, 0.42], [0.16, 0.48], [0.085, 0.51], [0, 0.52]]
      : [[0.0, -0.06], [0.175, -0.06], [0.2, -0.02], [0.192, 0.1], [0.2, 0.24], [0.218, 0.34], [0.205, 0.41], [0.14, 0.47], [0.085, 0.5], [0, 0.51]];
    const curve = new T.SplineCurve(prof.map(([x, y]) => new T.Vector2(Math.max(x, 0.0001), y)));
    add(this.chest, new T.LatheGeometry(curve.getPoints(40), 40).scale(1, 1, 0.76), top);
    if (suit) {
      const front = (pts: [number, number][], m: T.Material, lift: number, d = 0.012) => {
        const s = new T.Shape(pts.map(([x, y]) => new T.Vector2(x, y))), g = new T.ExtrudeGeometry(s, {depth: d, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelSegments: 2, curveSegments: 6});
        const p = g.attributes.position as T.BufferAttribute;
        const R = (y: number) => { let a = prof[1]; for (let i = 1; i < prof.length - 1; i++) { const b = prof[i], c = prof[i + 1]; if (y >= b[1] && y <= c[1]) return b[0] + (c[0] - b[0]) * ((y - b[1]) / (c[1] - b[1] || 1)); } return a[0]; };
        for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), r = R(y); p.setZ(i, Math.sqrt(Math.max(0.0001, r * r - x * x)) * 0.76 + lift + p.getZ(i)); }
        g.computeVertexNormals(); add(this.chest, g, m);
      };
      const sub = (a: [number, number][], n = 5) => { const o: [number, number][] = []; a.forEach((p, i) => { const q = a[(i + 1) % a.length]; for (let k = 0; k < n; k++) o.push([p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n]); }); return o; };
      front(sub([[-0.075, 0.46], [0, 0.12], [0.075, 0.46]]), white, -0.002);
      front(sub([[-0.02, 0.44], [-0.03, 0.22], [0, 0.17], [0.03, 0.22], [0.02, 0.44]]), l.tie ? mat(l.tie, 0.2, 0.4) : GOLD(), 0.012);
      const lap = mat(new T.Color(l.top ?? 0x17181d).multiplyScalar(1.7).getHex(), 0.1, 0.3);
      for (const s of [-1, 1]) front(sub(([[0.07, 0.46], [0.125, 0.38], [0.1, 0.35], [0.11, 0.33], [0.004, 0.1]] as [number, number][]).map(([x, y]) => [x * s, y] as [number, number])), lap, 0.006);
      add(this.chest, sph(0.014), GOLD(), 0.012, 0.06, 0.158); add(this.chest, sph(0.014), GOLD(), 0.012, -0.0, 0.166);
      front([[0.12, 0.315], [0.165, 0.315], [0.16, 0.345], [0.14, 0.335], [0.125, 0.35]], white, 0.006);
      add(this.chest, new T.TorusGeometry(0.078, 0.022, 12, 32), white, 0, 0.495, 0.004, Math.PI / 2 - 0.15);
    } else {
      add(this.chest, new T.TorusGeometry(0.082, l.kind === 'shirt' ? 0.018 : 0.026, 12, 32), top, 0, 0.49, 0.004, Math.PI / 2 - 0.12);
      if (l.kind === 'shirt') { for (let i = 0; i < 4; i++) add(this.chest, sph(0.01), GOLD(), 0, 0.4 - i * 0.09, 0.158 - i * 0.004); for (const s of [-1, 1]) add(this.chest, new T.BoxGeometry(0.075, 0.03, 0.014), top, s * 0.045, 0.475, 0.082, -0.35, s * 0.35, s * -0.55); add(this.chest, new T.TorusGeometry(0.168, 0.018, 10, 40).scale(1, 0.78, 1), mat(0x2a1a12, 0.1, 0.35), 0, -0.045, 0, Math.PI / 2); }
      else add(this.chest, new T.TorusGeometry(0.186, 0.022, 10, 40).scale(1, 0.78, 1), top, 0, -0.045, 0, Math.PI / 2);
    }
    add(this.chest, new T.CylinderGeometry(0.06, 0.07, 0.12, 24), skin, 0, 0.53, 0.004);
    // бас
    const H = this.headG; H.position.set(0, 0.57, 0.006); this.chest.add(H);
    const C = 0.215;
    const hg = sph(0.225, 0.95, 1.06, 0.95, 64, 48), hp = hg.attributes.position as T.BufferAttribute;
    for (let i = 0; i < hp.count; i++) { const y = hp.getY(i) / 0.238, k = y < 0 ? 1 + 0.1 * Math.sin(Math.min(1, -y) * Math.PI) : 1; hp.setX(i, hp.getX(i) * k); hp.setZ(i, hp.getZ(i) * (1 + (k - 1) * 0.55)); }
    hg.computeVertexNormals(); add(H, hg, skin, 0, C, 0);
    for (const s of [-1, 1]) add(H, sph(0.045, 0.5, 1, 0.75), skin, s * 0.214, C - 0.015, -0.005);
    add(H, sph(0.03, 0.85, 0.9, 1), skin, 0, C - 0.035, 0.222);
    const black = mat(0x0d0a0a, 0.1, 0.12), glint = new T.MeshBasicMaterial({color: 0xffffff});
    for (const s of [-1, 1]) {
      const e = new T.Group(); e.position.set(s * 0.078, C + 0.022, 0.196); e.rotation.set(-0.06, s * 0.36, 0); H.add(e); this.eyes.push(e);
      add(e, sph(0.027, 0.82, 1.2, 0.5), black); const g = add(e, sph(0.0075), glint, 0.007, 0.013, 0.0125); g.castShadow = false;
      const brow = add(H, new T.CapsuleGeometry(0.0105, 0.06, 6, 12), l.old ? mat(0xb9b4ad, 0, 0.6) : hair, s * 0.08, C + 0.084, 0.2, 0, s * 0.36, Math.PI / 2);
      brow.rotation.z += s * ({sad: -0.34, proud: -0.1, calm: -0.06, angry: 0.36}[l.brow ?? 'calm']);
    }
    this.mouth = add(H, sph(0.04, 1, 0.5, 0.35), mat(0x5a1c18, 0, 0.5), 0, C - 0.105, 0.19); this.mouth.castShadow = false;
    this.grin = add(H, new T.TorusGeometry(0.046, 0.0085, 10, 28, 2.3).rotateZ(Math.PI + (Math.PI - 2.3) / 2), mat(0x4a1512, 0, 0.5), 0, C - 0.08, l.beard ? 0.224 : 0.21); this.grin.rotation.x = 0.3; this.grin.castShadow = false;
    // шаш
    const hm = l.old ? mat(0xb9b4ad, 0, 0.6) : hair, st = l.style ?? 'short';
    const cap = (r: number, th: number, tilt: number, sy = 1.06) => add(H, new T.SphereGeometry(r, 40, 20, 0, Math.PI * 2, 0, th).scale(0.97, sy, 0.99), hm, 0, C + 0.004, -0.008, tilt);
    if (st !== 'bald') {
      cap(0.24, st === 'short' ? 1.42 : 1.5, st === 'short' ? -0.42 : -0.46);
      if (st === 'short') for (let i = 0; i < 6; i++) { const a = -0.72 + i * 0.28; add(H, sph(0.075, 1.15, 0.55, 1.05), hm, Math.sin(a) * 0.15, C + 0.168 - Math.abs(a) * 0.025, Math.cos(a) * 0.135, 0.75, a, -0.35); }
      if (st === 'slick') { add(H, sph(0.165, 1.12, 0.46, 1.12), hm, 0.02, C + 0.178, 0.035, -0.22, 0, -0.1); add(H, sph(0.1, 1.5, 0.5, 0.75), hm, 0.03, C + 0.185, 0.135, 0.15, 0, -0.16); }
      if (st === 'long' || st === 'bun') {
        for (const s of [-1, 1]) add(H, sph(0.13, 0.9, 0.62, 1.15), hm, s * 0.085, C + 0.15, 0.075, 0.35, s * 0.3, s * -0.5);
        if (st === 'long') { add(H, sph(0.2, 1.05, 1.5, 0.62), hm, 0, C - 0.14, -0.12); for (const s of [-1, 1]) add(H, new T.CapsuleGeometry(0.05, 0.3, 8, 16), hm, s * 0.2, C - 0.13, 0.015, 0.08, 0, s * 0.08); }
        else add(H, sph(0.1), hm, 0, C + 0.2, -0.17);
      }
      if (st === 'cap') { const cm = mat(l.top ?? 0x335577, 0, 0.7); add(H, new T.SphereGeometry(0.252, 36, 18, 0, 6.3, 0, 1.4), cm, 0, C + 0.02, -0.01, -0.28); add(H, new T.CylinderGeometry(0.15, 0.15, 0.02, 32).scale(1, 1, 0.9), cm, 0, C + 0.1, 0.19, 0.14); }
    } else if (l.old) for (const s of [-1, 1]) add(H, sph(0.08, 0.5, 1, 1.1), hm, s * 0.2, C + 0.01, -0.06);
    if (l.beard) {
      const b = new T.SphereGeometry(1, 48, 20, 0, Math.PI, 0, 1), bp = b.attributes.position as T.BufferAttribute, bu = b.attributes.uv as T.BufferAttribute;
      for (let i = 0; i < bp.count; i++) { const ph = bu.getX(i) * Math.PI, v = 1 - bu.getY(i), th0 = 2.16 - 0.62 * Math.pow(Math.abs(Math.cos(ph)), 2.2), th = th0 + v * (2.85 - th0), r = 0.243; const k = 1 + 0.1 * Math.sin(Math.min(1, Math.max(0, -Math.cos(th))) * Math.PI); bp.setXYZ(i, -r * 0.95 * k * Math.cos(ph) * Math.sin(th), r * 1.04 * Math.cos(th), r * 0.96 * (1 + (k - 1) * 0.55) * Math.sin(ph) * Math.sin(th)); }
      b.computeVertexNormals(); add(H, b, hm, 0, C - 0.002, 0.004);
      add(H, sph(0.08, 1, 0.5, 0.6), hm, 0, C - 0.205, 0.14); for (const s of [-1, 1]) add(H, new T.CapsuleGeometry(0.013, 0.05, 6, 12), hm, s * 0.03, C - 0.07, 0.222, 0, s * 0.2, Math.PI / 2 + s * 0.22);
      this.mouth.position.z += 0.022; this.mouth.scale.multiplyScalar(0.9);
    }
    // қолдар
    for (const side of ['L', 'R'] as const) {
      const s = side === 'L' ? 1 : -1, S = new T.Group(); S.position.set(s * 0.218, 0.395, 0); S.rotation.order = 'YXZ'; this.chest.add(S);
      add(S, limb(0.07, 0.056, 0.2), top); const E = new T.Group(); E.position.y = -0.21; S.add(E); add(E, limb(0.057, 0.045, 0.16), top);
      add(E, new T.TorusGeometry(0.043, 0.014, 10, 24), suit ? white : top, 0, -0.185, 0, Math.PI / 2);
      const h = new T.Group(); h.position.y = -0.235; E.add(h); add(h, sph(0.052, 0.72, 1.05, 1), skin); add(h, new T.CapsuleGeometry(0.016, 0.035, 6, 12), skin, s * -0.012, 0.0, 0.05, -0.6, 0, 0);
      for (let i = 0; i < 3; i++) add(h, new T.CapsuleGeometry(0.015, 0.035, 6, 10), skin, 0, -0.05, -0.026 + i * 0.026);
      const f = add(h, new T.CapsuleGeometry(0.0155, 0.085, 6, 12), skin, 0, -0.085, 0.026); f.visible = false;
      this.arm[side] = {s: S, e: E, hand: h, finger: f};
      const L = new T.Group(); L.position.set(s * 0.09, -0.01, 0); this.hips.add(L); add(L, limb(0.088, 0.07, 0.27), pants);
      const K = new T.Group(); K.position.y = -0.28; L.add(K); add(K, limb(0.07, 0.058, 0.23), pants);
      add(K, sph(0.075, 0.82, 0.62, 1.55), shoe, 0, -0.285, 0.045); add(K, new T.BoxGeometry(0.11, 0.02, 0.2), shoe, 0, -0.322, 0.045);
      this.leg[side] = {h: L, k: K};
    }
  }
  pose(p: Pose) {
    this.hips.position.y = 0.62 - (p.drop ?? 0); this.hips.rotation.set(0, p.turn ?? 0, p.lean ?? 0);
    this.chest.rotation.x = p.bend ?? 0; const b = 1 + 0.012 * (p.breath ?? 0); this.chest.scale.set(b, 1, b);
    this.headG.rotation.set(...(p.head ?? [0, 0, 0]));
    for (const side of ['L', 'R'] as const) {
      const s = side === 'L' ? 1 : -1, a = p[side] ?? {}, A = this.arm[side];
      A.s.rotation.set(a.x ?? 0, (a.y ?? 0) * -s, (a.z ?? 0.12) * s); A.e.rotation.set(a.e ?? -0.18, 0, (a.ez ?? 0) * -s);
      const q = (side === 'L' ? p.legL : p.legR) ?? [0, 0]; this.leg[side].h.rotation.x = q[0]; this.leg[side].k.rotation.x = q[1];
    }
    const m = Math.max(0, p.mouth ?? 0); this.mouth.scale.set(1 - m * 0.15 + (p.smile ?? 0) * 0.35, 0.28 + m * 1.5, 1);
    const gr = (p.smile ?? 0) > 0.3 && m < 0.22; this.grin.visible = gr; this.mouth.visible = !gr;
    for (const e of this.eyes) e.scale.y = 1 - 0.92 * (p.blink ?? 0);
    return this.root;
  }
  point(side: 'L' | 'R') { this.arm[side].finger.visible = true; return this; }
}
export const walk = (ph: number, amp = 0.5): Pose => {
  const s = Math.sin(ph), c = Math.cos(ph);
  return {legL: [-s * amp, Math.max(0, c) * amp * 1.5], legR: [s * amp, Math.max(0, -c) * amp * 1.5], L: {x: s * amp * 0.8, e: -0.35}, R: {x: -s * amp * 0.8, e: -0.35}, drop: 0.018 + 0.018 * Math.cos(2 * ph), lean: 0.025 * s};
};
export const merged = (gs: T.BufferGeometry[]) => mergeGeometries(gs.map((g) => { const n = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(n.attributes)) if (!['position', 'normal', 'uv'].includes(k)) n.deleteAttribute(k); return n; }))!;
