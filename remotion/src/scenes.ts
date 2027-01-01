import * as T from 'three';
import {Figure, Look, Pose, walk, mat, GOLD} from './figure';
import {mic, coin, coinGeo, book, phone, seats, inst, setInst, cone, dust, setDust, glow, floor, curtain, rr} from './props';
import env from './env.json';
export const FPS = 30;
export const CUT = [0, 2.5, 4.5, 6.3, 8.3, 10.7, 13, 14.8, 17, 21];
const sm = (a: number, b: number, t: number) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * x * (x * (6 * x - 15) + 10); };
const voice = (t: number) => { const f = t * FPS, i = Math.floor(f), a = (env as number[])[Math.min(629, i)] ?? 0, b = (env as number[])[Math.min(629, i + 1)] ?? 0; return Math.min(1, (a + (b - a) * (f - i)) * 1.5); };
const blink = (t: number, k = 0) => { const p = (t + k) % 2.3; return p < 0.16 ? Math.sin(p / 0.16 * Math.PI) : 0; };
// жұмсақ камера жолы: [уақыт, x, y, z, нысана x, y, z]
// calm: камера жолын ортасына қарай қысқартады, қозғалыс жай болады
export const path = (K0: number[][], t: number, calm = 0.55) => {
  const c0 = K0[Math.floor(K0.length / 2)], K = K0.map((k) => k.map((v, j) => (j > 0 && j < 4 ? c0[j] + (v - c0[j]) * calm : v)));
  t = Math.min(t, K[K.length - 1][0] + 0.25);
  let i = 0; while (i < K.length - 2 && t > K[i + 1][0]) i++;
  const a = K[i], b = K[i + 1], h = b[0] - a[0], u = (t - a[0]) / h, pr = K[i - 1], nx = K[i + 2];
  return a.slice(1).map((p0, j) => { const p1 = b[j + 1], m0 = pr ? (p1 - pr[j + 1]) / (b[0] - pr[0]) : (p1 - p0) / h, m1 = nx ? (nx[j + 1] - p0) / (nx[0] - a[0]) : (p1 - p0) / h;
    return (2 * u ** 3 - 3 * u * u + 1) * p0 + (u ** 3 - 2 * u * u + u) * h * m0 + (-2 * u ** 3 + 3 * u * u) * p1 + (u ** 3 - u * u) * h * m1; });
};
export const POOR: Look = {style: 'short', top: 0x6d727c, kind: 'sweater', pants: 0x2b2f3a, shoe: 0x3a2a1e, brow: 'sad', skin: 0xcf9062};
export const RICH: Look = {style: 'slick', top: 0x17181e, kind: 'suit', pants: 0x15161b, beard: true, brow: 'proud', skin: 0xd9a074, tie: 0xd9a22e};
export const LADY: Look = {style: 'long', top: 0xf4f1ea, kind: 'shirt', pants: 0x1d2436, brow: 'calm', skin: 0xe2ab80, hair: 0x22130d};
const CROWD: Look[] = [
  {style: 'cap', top: 0x2f6f8f, skin: 0xd49a6e}, {style: 'long', top: 0xa8485a, kind: 'shirt', skin: 0xe0aa80}, {style: 'short', top: 0x4b5a3c, skin: 0xc98b5e}, {style: 'bun', top: 0x6a4f8a, old: true, skin: 0xd8a078},
  {style: 'bald', top: 0x6b5a48, kind: 'suit', old: true, skin: 0xd09468}, {style: 'long', top: 0xd08a3a, skin: 0xdca478, hair: 0x3a1d10}, {style: 'slick', top: 0x26324a, kind: 'suit', skin: 0xd59a6c, tie: 0x8a2433}, {style: 'short', top: 0x9a3b32, skin: 0xd99f74, beard: true}];
const WELL: Look[] = [
  {style: 'slick', top: 0x27314a, kind: 'suit', tie: 0xa83240, brow: 'angry', skin: 0xd59a6c}, {style: 'bun', top: 0x7a2f4a, kind: 'shirt', brow: 'angry', skin: 0xe0aa80}, {style: 'bald', top: 0x3c3f46, kind: 'suit', old: true, brow: 'angry', skin: 0xd09468, beard: true},
  {style: 'long', top: 0x2f6660, kind: 'shirt', brow: 'angry', skin: 0xdca478}, {style: 'short', top: 0x4a3326, kind: 'suit', tie: 0x3a7ac0, brow: 'angry', skin: 0xcf9062}, {style: 'slick', top: 0x5b5148, kind: 'suit', old: true, tie: 0x6b2a80, brow: 'angry', skin: 0xd59a6c}];

export type S = {bg: number; fogD: number; envI: number; root: T.Group; update: (t: number, abs: number) => {cam: number[]; focus: number; aper: number; fov?: number}};
const spot = (p: T.Object3D, c: number, i: number, pos: number[], to: number[], ang = 0.3, sh = true) => { i *= 0.42; const l = new T.SpotLight(c, i, 40, ang, 0.55, 1.6); l.position.set(pos[0], pos[1], pos[2]); l.target.position.set(to[0], to[1], to[2]); if (sh) { l.castShadow = true; l.shadow.mapSize.set(1536, 1536); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.012; l.shadow.radius = 5; l.shadow.camera.near = 1; l.shadow.camera.far = 20; } p.add(l, l.target); return l; };
const pt = (p: T.Object3D, c: number, i: number, x: number, y: number, z: number, d = 12) => { i *= 0.5; const l = new T.PointLight(c, i, d, 1.7); l.position.set(x, y, z); p.add(l); return l; };
const wrap = (v: number, a: number, b: number) => a + ((((v - a) % (b - a)) + (b - a)) % (b - a));
const air = (d: T.Points, k: string, t: number, box = [4, 3, 7]) => setDust(d, (i) => [rr(k + 'x' + i, -box[0], box[0]) * 0.6 + 0.1 * Math.sin(t + i), wrap(rr(k + 'y' + i, 0, box[1]) + t * 0.12, 0, box[1]), rr(k + 'z' + i, -2.5, box[2])]);

const s1 = (): S => {
  const r = new T.Group(); r.add(floor('wood')); const cu = curtain(14, 7, 0x4a1018); cu.position.z = -4.2; r.add(cu);
  const L = spot(r, 0xffc069, 0, [0.5, 6.2, 2.6], [0, 0.7, 0], 0.27), rim = spot(r, 0xffa040, 0, [-2.5, 4, -3.4], [0, 1.1, 0], 0.4, false), F = pt(r, 0xffd9a8, 0, -1.2, 1.7, 3);
  pt(r, 0x4058a0, 2.2, 3, 2.5, 2); const c = cone(0xffb860, 1.5, 6.2, 0.5); c.position.set(0.2, 3.1, 0.6); c.rotation.set(-0.2, 0, 0.05); r.add(c);
  const p = new Figure(POOR); r.add(p.root); const m = mic(1.1); m.position.set(-0.3, 0, 0.8); r.add(m); const d = dust(50, 0xffcf8a, 0.03, 0.55); r.add(d); const k = coin(0.06); k.visible = false;
  return {bg: 0x080608, fogD: 0.05, envI: 0.3, root: r, update: (t) => {
    const on = 0.1 + 0.9 * sm(0.05, 0.75, t); L.intensity = 130 * on; rim.intensity = 60 * on; F.intensity = 2.4 * on; (c.material as any).uniforms.o.value = 0.5 * on; (c.material as any).uniforms.t.value = t;
    const g = sm(0, 2.1, t), w = walk(t * 7.2, 0.46 * (1 - sm(1.5, 2.2, t))); p.pose({...w, head: [0.1 - 0.06 * g, 0.12 * Math.sin(t * 1.4), 0], blink: blink(t, 0.7), breath: Math.sin(t * 4)}).position.set(0.12, 0, -2.3 + 2.75 * g);
    air(d, 'a', t); k.position.set(-0.9 + t * 0.25, 1.5 - t * 0.1, 2.2 + t * 1.9); k.rotation.set(t * 3, t * 5, 0);
    const cam = path([[0, 1.9, 1.75, 6.6, 0, 1.25, 0], [0.9, 1.15, 1.5, 4.9, 0, 1.3, 0.2], [1.8, -0.75, 1.42, 3.9, 0, 1.36, 0.5], [2.5, -0.62, 1.34, 2.5, -0.05, 1.34, 0.8]], t);
    return {cam, focus: Math.hypot(cam[0], cam[2] - p.root.position.z), aper: 22};
  }};
};
const s2 = (): S => {
  const r = new T.Group(); r.add(floor('wood')); const cu = curtain(14, 7, 0x3a0d14); cu.position.z = -3.4; r.add(cu);
  spot(r, 0xffcf8c, 190, [1.3, 4.6, 3.4], [0, 1.2, 0], 0.3); spot(r, 0xff9a30, 260, [-2, 3.2, -2.6], [0, 1.3, 0], 0.4, false); pt(r, 0x5470c8, 4, -2.5, 1.6, 1.6); pt(r, 0xffb050, 2.5, 0.3, 1.1, 1.3, 4);
  const p = new Figure(POOR); r.add(p.root); const m = mic(1.02); m.position.set(0.2, 0, 0.42); r.add(m);
  const N = 46, parts = inst(new T.IcosahedronGeometry(0.008, 1), mat(0xffc24a, 0.6, 0.25, {emissive: 0xff8a10, emissiveIntensity: 0.7}), N), cs = inst(coinGeo(0.022), GOLD(), 5), d = dust(N, 0xffb040, 0.035, 0.8); r.add(parts, cs, d);
  const em = (k: string, i: number, t: number): [number, number, number, number] => { const b = rr(k + 'b' + i, 0, 0.75), a = wrap(t - b + 0.75, 0, 0.95), sp = rr(k + 's' + i, 1.5, 3.6), q = a * (1 + a * 0.9); const sx = rr(k + 'x' + i, -1, 1); return [(Math.sign(sx) * 0.16 + sx * 0.5) * q * 1.1 + 0.03 * Math.sin(a * 9 + i), 1.33 + rr(k + 'y' + i, -0.26, 0.4) * q - 0.12 * q * q, 0.25 + sp * q * 0.75, a]; };
  return {bg: 0x0a0607, fogD: 0.06, envI: 0.4, root: r, update: (t, T0) => {
    const v = voice(T0); p.pose({mouth: v, head: [-0.05 - 0.07 * v, 0.1 * Math.sin(t * 2.4), 0.05 * Math.sin(t * 1.9)], bend: 0.05 + 0.03 * Math.sin(t * 3), L: {x: -0.75 - 0.25 * Math.sin(t * 5), y: -0.15, z: 0.35, e: -1.15 + 0.3 * Math.sin(t * 5 + 1)}, R: {x: -0.6 + 0.3 * Math.sin(t * 4.3), y: -0.1, z: 0.3, e: -1.2 - 0.25 * Math.sin(t * 4.3)}, blink: blink(t, 1.5)}).position.set(0, 0, 0);
    setInst(parts, (i, o) => { const [x, y, z, a] = em('p', i, t); o.position.set(x, y, z); o.scale.setScalar(Math.min(1, a * 3) * rr('ps' + i, 0.4, 1.3) * Math.min(1, Math.max(0, (1.75 - z) * 2))); });
    setInst(cs, (i, o) => { const [x, y, z, a] = em('c', i, t); o.position.set(x * 1.3, y, z); o.rotation.set(t * 7 + i, t * 5 + i, 0); o.scale.setScalar(Math.min(1, Math.max(0.01, a * 2.2 - 0.5))); }); setDust(d, (i) => { const q = em('p', i, t); return [q[0], q[1], q[2]]; });
    const cam = path([[0, 1.0, 1.28, 2.35, 0, 1.38, 0], [1, 0.25, 1.4, 2.25, 0, 1.37, 0], [2, -0.75, 1.52, 1.75, 0, 1.4, 0.05]], t); return {cam, focus: Math.hypot(cam[0], cam[2] - 0.12), aper: 17};
  }};
};
const s3 = (): S => {
  const r = new T.Group(); r.add(floor('hall')); spot(r, 0xffcf85, 420, [2.6, 7, 4], [0.4, 0.9, 0], 0.34); spot(r, 0xff9f3a, 220, [-3, 4.5, -3.5], [0.5, 1.4, 0], 0.45, false); pt(r, 0x5a7ae0, 7, -3, 1.6, 2.5); pt(r, 0xffc070, 6, 1.8, 2.6, 2.8);
  const c = cone(0xffc46a, 1.9, 7, 0.38); c.position.set(0.9, 3.7, -0.5); c.rotation.z = -0.18; r.add(c);
  // артқы кітап сөрелері
  const sh = new T.Group(); for (let i = 0; i < 5; i++) for (let y = 0; y < 5; y++) { for (let k = 0; k < 9; k++) { const h = rr(`h${i}${y}${k}`, 0.42, 0.62), b = new T.Mesh(new T.BoxGeometry(0.11, h, 0.3), mat([0x5a1a24, 0x1b3352, 0x1f4a34, 0x5a3c16, 0x3b2350][(i + y + k * 2) % 5], 0.1, 0.55)); b.position.set(-3.4 + i * 1.5 + k * 0.13, 0.35 + y * 0.78 + h / 2 - 0.28, -3.3); b.rotation.z = k % 6 === 5 ? 0.14 : 0; sh.add(b); } const s = new T.Mesh(new T.BoxGeometry(1.5, 0.05, 0.42), mat(0x2f1c10, 0, 0.6)); s.position.set(-2.9 + i * 1.5, 0.05 + y * 0.78, -3.3); sh.add(s); } r.add(sh);
  const ST = 7, RUN = 0.36, RISE = 0.17, bs: {g: T.Group; x: number; y: number; d: number; i: number}[] = []; let n = 0;
  for (let i = 0; i < ST; i++) for (let k = 0; k <= i; k++) { const g = book(n + i, 0.98, RISE, 0.74); r.add(g); bs.push({g, x: -1.35 + i * RUN + rr('jx' + n, -0.02, 0.02) + 0.3, y: RISE * (k + 0.5), d: -0.75 + i * 0.12 + k * 0.04, i: n}); n++; }
  const fl = ([] as number[]).map((i) => { const g = book(i + 2, 0.6, 0.12, 0.44); r.add(g); return g; }); const w = new Figure(LADY); r.add(w.root); const d = dust(50, 0xffd898, 0.03, 0.55); r.add(d);
  return {bg: 0x0d0907, fogD: 0.045, envI: 0.45, root: r, update: (t) => {
    (c.material as any).uniforms.t.value = t;
    for (const b of bs) { const u = (t - b.d) / 0.5, q = Math.min(1, Math.max(0, u)), e = 1 - q * q, bo = u > 1 ? Math.exp(-(u - 1) * 7) * Math.abs(Math.sin((u - 1) * 11)) * 0.035 : 0; b.g.position.set(b.x + e * rr('fx' + b.i, -0.2, 0.2), b.y + e * 2.6 + bo, e * rr('fz' + b.i, -0.3, 0.1)); b.g.rotation.set(e * rr('ra' + b.i, -0.7, 0.7), rr('ry' + b.i, -0.09, 0.09) + e * 0.5, e * rr('rc' + b.i, -0.6, 0.6)); }
    fl.forEach((g, i) => { const a = t * rr('fv' + i, 1.1, 1.9); g.position.set([-1.25, 1.0, -0.7, 1.5, -1.5][i] * (0.55 + a * 0.16), [1.2, 0.6, 2.3, 2.2, 0.35][i] + 0.2 * Math.sin(t * 2 + i), -2 + i * 0.5 + a * 2.3); g.rotation.set(t * 2.2 + i, t * 2.8 + i * 2, 0.4); });
    // баспалдақпен көтерілу: әр қадам бір саты
    const st = Math.min(4.99, t * 2.35 + 0.4), i0 = Math.floor(st), f = st - i0, e = sm(0.1, 0.95, f), bx = -1.35 + 0.3, lead = i0 % 2 === 0;
    const swing = Math.sin(f * Math.PI), up: Pose = lead ? {legL: [-1.05 * swing * (1 - 0.3 * f) - 0.1 * (1 - e), 1.35 * swing], legR: [0.3 * swing, 0.2 * swing]} : {legR: [-1.05 * swing * (1 - 0.3 * f) - 0.1 * (1 - e), 1.35 * swing], legL: [0.3 * swing, 0.2 * swing]};
    w.pose({...up, head: [-0.12, -0.75 + 0.1 * Math.sin(t * 2), 0], bend: 0.06, L: {x: (lead ? 0.5 : -0.6) * swing, e: -0.8}, R: {x: (lead ? -0.6 : 0.5) * swing, e: -0.8}, smile: 0.5, blink: blink(t, 1.2)}).position.set(bx + (i0 + e) * RUN, (i0 + 1 + sm(0, 0.6, f)) * RISE, 0); w.root.rotation.y = 1.05;
    air(d, 'c', t); const X = w.root.position.x, Y = w.root.position.y; const cam = path([[0, -1.6, 0.55, 4.6, 0, 0, 0], [0.9, -0.55, 1.35, 4.7, 0, 0, 0], [1.8, 0.85, 2.35, 3.7, 0, 0, 0]], t); cam[3] = X * 0.6 + 0.1; cam[4] = Y + 1.16; cam[5] = 0; return {cam, focus: Math.hypot(cam[0] - X, cam[2]), aper: 20};
  }};
};
const s4 = (): S => {
  const r = new T.Group(); r.add(floor('wood')); const cu = curtain(14, 7, 0x5a3a0c); cu.position.z = -4; r.add(cu); spot(r, 0xffd083, 460, [-2.2, 7, 4], [0, 0.9, 0], 0.34); spot(r, 0xffa030, 330, [2.8, 4, -3.2], [0, 1.3, 0], 0.45, false); pt(r, 0xffc36a, 9, 2, 0.6, 2.6); pt(r, 0x6a80e0, 4, -3, 2, 2);
  const c = cone(0xffc050, 1.9, 7, 0.45); c.position.set(-0.4, 3.5, -0.3); r.add(c);
  const p = new Figure(RICH); r.add(p.root); const heap = inst(coinGeo(0.085), GOLD(), 420), fall = inst(coinGeo(0.075), GOLD(), 26); heap.receiveShadow = true; r.add(heap, fall); const big = ([] as number[]).map(() => { const k = coin(0.17); r.add(k); return k; }); const d = dust(45, 0xffc860, 0.035, 0.6); r.add(d);
  setInst(heap, (i, o) => { const a = rr('ha' + i, 0, 6.28), q = Math.sqrt(rr('hr' + i, 0, 1)) * 1.9, h = Math.max(0, 0.46 * Math.exp(-q * q * 1.3)); o.position.set(Math.cos(a) * q, h * rr('hh' + i, 0.7, 1.05) + 0.014, Math.sin(a) * q * 0.85 + 0.1); o.rotation.set(Math.PI / 2 + rr('hx' + i, -0.45, 0.45), rr('hy' + i, -0.45, 0.45), 0); });
  return {bg: 0x100a05, fogD: 0.045, envI: 0.55, root: r, update: (t) => {
    (c.material as any).uniforms.t.value = t; p.pose({head: [0.16 - 0.05 * Math.sin(t * 1.5), 0.16 * Math.sin(t * 1.2), 0.04], smile: 0.8, turn: -0.12 + 0.1 * Math.sin(t), L: {x: 0.1, z: 0.28, e: -0.5, ez: 0.7}, R: {x: -0.55 - 0.45 * sm(0.2, 1, t), z: 0.5, e: -1.25 - 0.12 * Math.sin(t * 3), ez: -0.3}, blink: blink(t, 0.9), breath: Math.sin(t * 3)}).position.set(0, 0.36, 0);
    setInst(fall, (i, o) => { o.position.set(rr('fx' + i, -1.7, 1.7), wrap(rr('fy' + i, 0, 4) - t * rr('fv' + i, 1.1, 1.7), 0, 4), rr('fz' + i, -2, 2.6)); if (Math.abs(o.position.x) < 0.36 && o.position.z > -0.2) o.position.x += 0.75 * (i % 2 ? 1 : -1); o.rotation.set(t * rr('r1' + i, 1.5, 3) + i, t * rr('r2' + i, 1, 3), 0); });
    big.forEach((k, i) => { const a = wrap(t * 1.0 + i * 0.41, 0, 2.05); k.position.set([-0.78, 0.82, -0.9, 0.95, -0.85][i] * (0.9 + a * 0.15), 2.5 - a * [0.95, 1.1, 0.75, 1.25, 0.9][i], 0.4 + a * 2.2); k.rotation.set(t * 4 + i, t * 5 + i * 2, 0); }); air(d, 'd', t);
    const cam = path([[0, 1.45, 0.3, 4.1, 0, 1.25, 0], [1, 0.25, 0.75, 4.4, 0, 1.62, 0], [2, -1.05, 1.75, 3.35, 0, 1.7, 0]], t); return {cam, focus: Math.hypot(cam[0], cam[2]), aper: 20};
  }};
};
const s5 = (): S => {
  const r = new T.Group(); r.add(floor('hall')); r.add(seats(9, 10)); const cu = curtain(16, 8, 0x26131c); cu.position.z = -3.6; r.add(cu);
  const stage = new T.Mesh(new T.BoxGeometry(9, 0.3, 4.4), mat(0x3a2a22, 0.1, 0.5)); stage.position.set(0, 0.0, -1.2); stage.receiveShadow = true; r.add(stage);
  for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const k = new T.Mesh(new T.CylinderGeometry(0.2, 0.24, 7, 24), mat(0x6a6f85, 0.1, 0.55)); k.position.set(s * 3.5, 3.5, -1 + i * 2.8); k.castShadow = true; r.add(k); const b = new T.Mesh(new T.CylinderGeometry(0.34, 0.3, 0.25, 24), mat(0x6a6f85, 0.1, 0.55)); b.position.set(s * 3.5, 0.12, -1 + i * 2.8); r.add(b); }
  const L = spot(r, 0xffc069, 300, [0, 7, 2.4], [0, 0.6, 0], 0.2), B = spot(r, 0x5f8cff, 90, [-3, 6.5, 1], [0, 0.8, 0], 0.3, false); const fill = pt(r, 0x9db4ff, 4, 0.5, 1.5, 2.6, 6); pt(r, 0x4468d8, 12, 2.5, 4, 5, 16); pt(r, 0x3a58c0, 9, -2.5, 3.5, 9, 16); const c = cone(0xffb860, 1.15, 7, 0.5); c.position.set(0, 3.55, 0.3); c.rotation.x = -0.1; r.add(c);
  const p = new Figure(POOR); r.add(p.root); const m = mic(1.2); m.position.set(-0.2, 0.15, 0.55); r.add(m); const d = dust(60, 0x8fb0ff, 0.03, 0.5); r.add(d); const pap = ([] as number[]).map((i) => { const q = new T.Mesh(new T.PlaneGeometry(0.2, 0.28, 6, 6), mat(0xe8e6df, 0, 0.8, {side: T.DoubleSide})); r.add(q); return q; });
  return {bg: 0x060912, fogD: 0.04, envI: 0.25, root: r, update: (t) => {
    const fl = t < 0.35 ? 1 : t < 0.43 ? 0.25 : t < 0.52 ? 0.8 : 1 - sm(0.52, 0.85, t); L.intensity = 130 * fl; (c.material as any).uniforms.o.value = 0.5 * fl; (c.material as any).uniforms.t.value = t; B.intensity = 25 + 130 * (1 - fl); fill.intensity = 2 + 9 * (1 - fl);
    const dn = sm(0.3, 1.3, t); p.pose({head: [0.05 + 0.5 * dn, 0.05 * Math.sin(t), 0.04 * dn], bend: 0.16 * dn, L: {x: 0.05, z: 0.08, e: -0.15}, R: {x: 0.05, z: 0.08, e: -0.15}, blink: Math.max(blink(t), 0.45 * dn), breath: Math.sin(t * 2.5)}).position.set(0.05, 0.15, 0.1);
    air(d, 'e', t, [5, 4, 11]); pap.forEach((q, i) => { q.position.set([0.6, -0.9, 0.9][i] + 0.25 * Math.sin(t * 2 + i), 2.4 - t * 0.5 - i * 0.25, 2.5 + i * 2.2 + t * 1.6); q.rotation.set(t * 2 + i, t * 1.6 + i, t); });
    const cam = path([[0, 0.45, 1.3, 2.9, 0, 1.3, 0], [0.9, 0.2, 1.7, 5.0, 0, 1.35, 0], [2.4, -0.55, 2.9, 10.2, 0, 1.75, 0]], t, 0.85); return {cam, focus: cam[2], aper: 17};
  }};
};
const s6 = (): S => {
  const r = new T.Group(); r.add(floor('wet'));
  for (let i = 0; i < 12; i++) { const s = i % 2 ? 1 : -1, h = rr('bh' + i, 5, 9), b = new T.Mesh(new T.BoxGeometry(2.6, h, 2.4), mat(0x141a28, 0.1, 0.7)); b.position.set(s * 4.6, h / 2, 3 - i * 1.5); r.add(b); const wn: T.Matrix4[] = []; for (let y = 0; y < h - 1.5; y += 0.7) for (let k = 0; k < 3; k++) if (rr(`w${i}${y}${k}`, 0, 1) > 0.5) wn.push(new T.Matrix4().makeRotationY(-s * Math.PI / 2).setPosition(s * 3.28, 1.4 + y, 3 - i * 1.5 + (k - 1) * 0.7)); const im = new T.InstancedMesh(new T.PlaneGeometry(0.32, 0.4), new T.MeshBasicMaterial({color: new T.Color(i % 3 ? 0xffb35a : 0x8fb4ff).multiplyScalar(1.2)}), wn.length); wn.forEach((q, j) => im.setMatrixAt(j, q)); im.frustumCulled = false; r.add(im); }
  for (let i = 0; i < 16; i++) { const g = glow([0xffa94d, 0x7fa8ff, 0xff6a5a][i % 3], rr('gs' + i, 0.25, 0.6), 0.75); g.position.set(rr('gx' + i, -2.6, 2.6), rr('gy' + i, 1.6, 3.4), rr('gz' + i, -12, -7)); r.add(g); }
  spot(r, 0x86aaff, 330, [2.5, 7.5, 4], [0, 0.6, -0.5], 0.5); spot(r, 0xff9f5a, 140, [-3.5, 4.5, -5], [0, 1.2, 0], 0.5, false); pt(r, 0x8fb8ff, 7, 0, 1.0, 2.4, 6); pt(r, 0x8fb8ff, 6, 0, 1.0, 0, 6); pt(r, 0x8fb8ff, 6, 0, 1.0, -2, 6);
  const P = [[-0.62, 2.35], [0.66, 2.0], [-1.25, 1.6], [1.3, 1.3], [-0.58, 0.95], [0.6, 0.55], [-1.3, 0.25], [1.3, -0.1], [-0.52, -0.6], [0.56, -0.95], [-1.2, -1.2], [1.2, -1.5], [0.02, -2.1], [-0.65, -2.3], [0.7, -2.5], [-1.8, -0.4], [1.9, 0.5], [-1.9, 1.0]];
  const fs = P.map(([x, z], i) => { const f = new Figure(CROWD[(i * 3 + (i >> 3)) % 8]); f.root.position.set(x, 0, z); f.root.scale.setScalar(rr('cs' + i, 0.9, 1.06)); f.root.rotation.y = -x * 0.3 + rr('cy' + i, -0.3, 0.3); const ph = phone(1.15); ph.position.set(0, -0.07, 0.03); ph.rotation.set(-0.35, 0, 0); f.arm.R.hand.add(ph); const g = glow(0x86b4ff, 0.34, 0.5); g.position.set(0, -0.06, 0.06); f.arm.R.hand.add(g); ph.rotation.x = 1.75; r.add(f.root); return f; });
  const ph = ([] as number[]).map((i) => { const q = phone(2); r.add(q); return q; });
  return {bg: 0x070b16, fogD: 0.07, envI: 0.35, root: r, update: (t) => {
    fs.forEach((f, i) => { const k = rr('q' + i, 0, 6), sw = Math.sin(t * 2.2 + k); f.pose({head: [0.42 + 0.05 * sw, 0.1 * Math.sin(t * 1.1 + k), 0.04 * sw], bend: 0.07, lean: 0.02 * sw, R: {x: -0.72 + 0.04 * sw, y: 0.5, z: 0.1, e: -1.35}, L: {x: -0.68, y: i % 2 ? 0.45 : 0.1, z: 0.12, e: i % 2 ? -1.3 - 0.12 * Math.sin(t * 9 + k) : -0.2}, blink: blink(t, k), breath: sw}); });
    ph.forEach((q, i) => { const a = wrap(t * 0.8 + i * 0.34, 0, 2.0); q.position.set([-0.34, 0.36, -0.42, 0.4, 0.22, -0.25][i], [1.25, 1.55, 1.75, 1.15, 1.9, 1.0][i] + 0.06 * Math.sin(t * 3 + i), -1.6 + a * 3.2); q.rotation.set(0.4 * Math.sin(t * 2 + i), t * 3 + i, 0.3 + t); });
    const cam = path([[0, 0.5, 1.95, 5.6, 0, 1.3, 1.0], [1.1, -0.12, 1.7, 4.35, 0.05, 1.3, 0.2], [2.3, 0.1, 1.5, 2.55, -0.02, 1.32, -1]], t); return {cam, focus: cam[2] - 0.9 + 0.4 * t, aper: 15};
  }};
};
const clap = (t: number, k: number, sp = 15): {c: number} => ({c: 0.5 + 0.5 * Math.sin(t * sp + k)});
const s7 = (): S => {
  const r = new T.Group(); r.add(floor('wood')); const cu = curtain(14, 7, 0x8a1c26); cu.position.z = -3.6; r.add(cu); const st = new T.Mesh(new T.CylinderGeometry(1.25, 1.35, 0.3, 64), mat(0xe2b04a, 0.9, 0.3)); st.position.y = 0.15; st.receiveShadow = true; r.add(st);
  spot(r, 0xffdc9a, 520, [1.5, 7, 4.2], [0, 1, 0], 0.36); spot(r, 0xffb040, 320, [-3, 4.5, -3], [0, 1.4, 0], 0.5, false); pt(r, 0xffcf80, 12, -2.2, 2.4, 3.2); pt(r, 0xffb050, 8, 2.2, 1.2, 1.8);
  const cs = [-1.3, 0, 1.3].map((x) => { const c = cone(0xffcc66, 1.0, 7, 0.34); c.position.set(x * 1.2, 3.6, -1.2); c.rotation.z = -x * 0.2; r.add(c); return c; });
  const p = new Figure(RICH); p.root.position.y = 0.3; r.add(p.root); const m = mic(1.16); m.position.set(0.2, 0.3, 0.42); r.add(m);
  const A: [number, number, number, number][] = [[-1.0, -0.9, 0, 0.5], [1.05, -0.9, 0, -0.5], [-1.65, -0.3, 0, 0.9], [1.7, -0.3, 0, -0.9], [-0.45, -1.6, 0.3, 0.2], [0.5, -1.6, 0.3, -0.2], [-1.4, -1.7, 0.3, 0.5], [1.45, -1.7, 0.3, -0.5], [-0.72, 2.05, -0.25, Math.PI - 0.25], [0.72, 2.0, -0.25, Math.PI + 0.25], [-1.45, 1.5, -0.1, Math.PI - 0.6], [1.5, 1.45, -0.1, Math.PI + 0.6], [0.0, 2.75, -0.42, Math.PI]];
  const fs = A.map(([x, z, y, ry], i) => { const f = new Figure({...CROWD[(i * 5 + 1) % 8], brow: 'calm'}); f.root.position.set(x, y, z); f.root.rotation.y = ry; r.add(f.root); return f; });
  const cf = inst(new T.PlaneGeometry(0.045, 0.07), mat(0xffc84a, 1, 0.22, {side: T.DoubleSide, emissive: 0x6a3c00}), 70), d = dust(45, 0xffd070, 0.04, 0.6); r.add(cf, d);
  return {bg: 0x1a0d06, fogD: 0.035, envI: 0.6, root: r, update: (t) => {
    cs.forEach((c, i) => { (c.material as any).uniforms.t.value = t * 2; c.rotation.z = (1 - i) * 0.24 + 0.03 * Math.sin(t + i * 2); });
    p.pose({mouth: 0.25 + 0.55 * Math.abs(Math.sin(t * 9)) * (0.5 + 0.5 * Math.sin(t * 3.1)), smile: 0.7, head: [-0.08, 0.2 * Math.sin(t * 1.8), 0.04], L: {x: -0.5 - 0.5 * sm(0.1, 0.9, t), z: 0.85, e: -0.75 + 0.15 * Math.sin(t * 5)}, R: {x: -0.5 - 0.5 * sm(0.1, 0.9, t), z: 0.85, e: -0.75 - 0.15 * Math.sin(t * 5)}, blink: blink(t, 1), breath: Math.sin(t * 4)});
    fs.forEach((f, i) => { const k = rr('cl' + i, 0, 6), c = clap(t, k, 11 + (i % 3)).c, fg = i >= 8 && i !== 12, hop = 0; const a = {x: fg ? -1.95 : -1.0, y: 0.1 + 0.34 * (1 - c), z: 0.12, e: fg ? -0.75 : -1.1}; f.pose({L: a, R: a, mouth: 0.35 + 0.3 * Math.sin(t * 5 + k), smile: 0.9, head: [-0.08, 0.1 * Math.sin(t * 2 + k), 0.05 * Math.sin(t * 3 + k)], drop: -hop, blink: blink(t, k)}); });
    setInst(cf, (i, o) => { o.position.set(rr('kx' + i, -2.2, 2.2) + 0.2 * Math.sin(t * 2.5 + i), wrap(rr('ky' + i, 0, 4) - t * rr('kv' + i, 0.5, 0.9), 0, 4), rr('kz' + i, -2.4, 4)); o.rotation.set(t * rr('k1' + i, 1.5, 3) + i, t * rr('k2' + i, 1.5, 3), i); }); air(d, 'g', t);
    const cam = path([[0, -1.25, 0.75, 4.9, 0, 1.25, 0], [0.9, -0.05, 1.55, 4.7, 0, 1.52, 0], [1.8, 1.0, 2.15, 3.45, 0, 1.6, 0]], t); return {cam, focus: Math.hypot(cam[0], cam[2]), aper: 20};
  }};
};
const s8 = (): S => {
  const r = new T.Group(); r.add(floor('hall')); const cu = curtain(14, 7, 0x141c34); cu.position.z = -4; r.add(cu); spot(r, 0xa9c2ff, 420, [0.6, 7, 3], [0, 0.9, 0], 0.34); spot(r, 0x4f7cff, 260, [-3, 4, -3.4], [0, 1.3, 0], 0.5, false); pt(r, 0x7f9fff, 7, 2.4, 1.8, 2.8); pt(r, 0xffb070, 2.5, -2.5, 1.4, 1.5); const c = cone(0x7fa0ff, 1.7, 7, 0.36); c.position.set(0.1, 3.5, 0); r.add(c);
  const p = new Figure(POOR); r.add(p.root); const m = mic(1.1); m.position.set(0.17, 0, 0.44); r.add(m);
  const A = [[-0.86, 0.42, 1.2], [0.95, 0.35, -1.15], [-0.98, -0.5, 0.95], [1.02, -0.55, -0.9], [-0.42, -1.05, 0.4], [0.5, -1.1, -0.45]];
  const fs = A.map(([x, z, ry], i) => { const f = new Figure(WELL[i]).point(x < 0 ? 'L' : 'R'); f.root.position.set(x, 0, z); f.root.rotation.y = ry; f.root.scale.setScalar(1.06); r.add(f.root); return f; });
  const fg = [[-0.72, 1.55, 2.7], [0.92, 1.95, -2.75]].map(([x, z, ry], i) => { const f = new Figure(WELL[4 + i]).point(x < 0 ? 'R' : 'L'); f.root.position.set(x, 0, z); f.root.rotation.y = ry; r.add(f.root); return f; }); const d = dust(110, 0xa0b8ff, 0.03, 0.5); r.add(d); const k = coin(0.05);
  return {bg: 0x080c18, fogD: 0.05, envI: 0.35, root: r, update: (t) => {
    (c.material as any).uniforms.t.value = t; const big = 0.55 + 0.45 * sm(1.25, 1.6, t);
    p.pose({head: [0.24 + 0.05 * Math.sin(t * 1.6) - 0.1 * sm(1.5, 2.1, t), 0.1 * Math.sin(t * 2.1), 0.05 * Math.sin(t * 1.7)], bend: 0.1, L: {x: -0.1, z: 0.04, e: -0.35}, R: {x: -0.1, z: 0.04, e: -0.35}, blink: Math.max(blink(t, 0.4), 0.2), breath: Math.sin(t * 2.5)}).position.set(0, 0, 0);
    const talk = (f: Figure, i: number, side: 'L' | 'R') => { const q = rr('tk' + i, 0, 6), w = Math.sin(t * (4.5 + i % 3) + q); const a = {x: -1.42 + 0.13 * w * big, y: 0.05, z: 0.1, e: -0.12 - 0.22 * (0.5 + 0.5 * w)}, o = {x: 0.1, z: 0.4, e: -1.1, ez: 1.0}; f.pose({[side]: a, [side === 'L' ? 'R' : 'L']: o, mouth: Math.max(0, 0.45 + 0.5 * Math.sin(t * (11 + i) + q)) * big, head: [0.06 + 0.06 * w, 0.06 * Math.sin(t * 2 + q), 0.07 * Math.sin(t * 4 + q)], bend: 0.1 + 0.03 * w, lean: 0.03 * Math.sin(t * 3 + q), blink: blink(t, q)}); };
    fs.forEach((f, i) => talk(f, i, A[i][0] < 0 ? 'L' : 'R')); fg.forEach((f, i) => talk(f, i + 6, i ? 'L' : 'R')); air(d, 'h', t); k.position.set(0.5, 1.1, 1 + t * 1.5); k.rotation.set(t * 5, t * 4, 0);
    const cam = path([[0, 1.55, 2.0, 4.9, 0, 1.3, 0], [1.1, 0.35, 1.62, 3.9, 0, 1.36, 0], [2.2, -0.16, 1.4, 2.0, 0, 1.37, 0.05]], t, 0.7); return {cam, focus: Math.hypot(cam[0], cam[2] - 0.1), aper: 19};
  }};
};
const s9 = (): S => {
  const r = new T.Group(); r.add(floor('wood')); const cu = curtain(14, 7, 0x2a1420); cu.position.z = -3.6; r.add(cu); spot(r, 0xffc46b, 330, [-2.2, 6.5, 3.4], [-0.55, 0.9, 0], 0.22); spot(r, 0x6f9bff, 300, [2.2, 6.5, 3.4], [0.55, 0.9, 0], 0.22); spot(r, 0xffa030, 150, [-2.6, 3.6, -2.8], [-0.5, 1.3, 0], 0.35, false); spot(r, 0x4f7cff, 190, [2.6, 3.6, -2.8], [0.5, 1.3, 0], 0.35, false); pt(r, 0xffd0a0, 2.6, 0, 1.3, 2.4, 6);
  const c1 = cone(0xffb850, 1.15, 6.5, 0.45), c2 = cone(0x6f9bff, 1.15, 6.5, 0.45); c1.position.set(-0.85, 3.25, 0); c1.rotation.z = -0.1; c2.position.set(0.85, 3.25, 0); c2.rotation.z = 0.1; r.add(c1, c2);
  const a = new Figure(RICH), b = new Figure(POOR), m = mic(1.02); m.position.set(0, 0, 0.72); r.add(a.root, b.root, m); const gd = dust(35, 0xffc860, 0.032, 0.6), bd = dust(35, 0x8fb0ff, 0.032, 0.6); r.add(gd, bd); const cs = inst(coinGeo(0.05), GOLD(), 5), bk = [book(1, 0.42, 0.09, 0.3), book(0, 0.42, 0.09, 0.3)]; r.add(cs);
  return {bg: 0x0a080e, fogD: 0.05, envI: 0.4, root: r, update: (t) => {
    for (const c of [c1, c2]) (c.material as any).uniforms.t.value = t; const q = sm(0.1, 0.9, t);
    a.pose({turn: 0.28 * (1 - q), head: [0.02, 0.3 * (1 - q) + 0.06 * Math.sin(t * 1.1), 0.05 * Math.sin(t * 0.9)], smile: 0.7, L: {x: -0.55, y: 0.75, z: 0.12, e: -1.35, ez: 0.35}, R: {x: -0.5, y: 0.75, z: 0.12, e: -1.3, ez: 0.35}, blink: blink(t, 0.4), breath: Math.sin(t * 2.4), lean: 0.015 * Math.sin(t * 1.3)}).position.set(-0.5, 0, -0.05); a.root.rotation.y = 0.12;
    b.pose({turn: -0.28 * (1 - q), head: [0.16 * (1 - sm(0.8, 1.8, t)) + 0.02, -0.3 * (1 - q) + 0.06 * Math.sin(t * 1.2 + 2), -0.04 * Math.sin(t)], L: {x: 0.02, z: 0.09, e: -0.2}, R: {x: 0.02, z: 0.09, e: -0.2}, blink: blink(t, 1.3), breath: Math.sin(t * 2.1 + 1), lean: 0.015 * Math.sin(t * 1.1 + 2)}).position.set(0.5, 0, -0.05); b.root.rotation.y = -0.12;
    m.rotation.y = 0.5 * Math.sin(t * 0.7); setDust(gd, (i) => [-0.9 + rr('gx' + i, -0.9, 0.8), wrap(rr('gy' + i, 0, 3) + t * 0.15, 0, 3), rr('gz' + i, -1.5, 3)]); setDust(bd, (i) => [0.9 + rr('bx' + i, -0.8, 0.9), wrap(rr('by' + i, 0, 3) - t * 0.15, 0, 3), rr('bz' + i, -1.5, 3)]);
    setInst(cs, (i, o) => { o.position.set(-0.95 + rr('cx' + i, -0.45, 0.3), wrap(rr('cy' + i, 0, 3) - t * 0.55, 0, 3), rr('cz' + i, -1.4, 2.4)); o.rotation.set(t * 2.5 + i, t * 3 + i, 0); }); bk.forEach((g, i) => { g.position.set(0.86 - i * 0.08, 0.55 + i * 1.5 + 0.1 * Math.sin(t * 1.3 + i), -0.6 + t * 0.95 - i * 1.5); g.rotation.set(0.5 + t * 0.8, t * 0.9 + i, 0.3); });
    const cam = path([[0, 0.75, 1.62, 5.3, 0, 1.28, 0], [1.3, 0.25, 1.5, 4.75, 0, 1.3, 0], [2.7, -0.2, 1.42, 4.3, 0, 1.3, 0], [4, -0.45, 1.36, 3.95, 0, 1.3, 0]], t); return {cam, focus: cam[2] - 0.1, aper: 15};
  }};
};
export const MAKE = [s1, s2, s3, s4, s5, s6, s7, s8, s9];
