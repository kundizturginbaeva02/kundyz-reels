// @ts-nocheck
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Audio, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig, Img, interpolate} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {EffectComposer} from '@react-three/postprocessing';
import {useThree} from '@react-three/fiber';
import * as T from 'three';
import {TTFLoader} from './TTFLoader.js';
import {Font} from 'three/examples/jsm/loaders/FontLoader.js';
import {TextGeometry} from 'three/examples/jsm/geometries/TextGeometry.js';
import {MAKE, CUT, FPS, S} from './scenes';
import {micHead, book, coinGeo, soft} from './props';
import {GOLD, mat} from './figure';
import {Cinema} from './post';

// ө, ә, ғ, қ, ң, ұ: әріп ішіндегі сызықтар жоғалмасын. Контур бағытымен толтыру (nonzero)
T.ShapePath.prototype.toShapes = function () {
  const c = this.subPaths.map((p) => { const raw = p.getPoints(7), u = raw.filter((q, i) => q.distanceTo(raw[(i + raw.length - 1) % raw.length]) > 1e-5), pts = u.filter((q, i) => { const a = u[(i + u.length - 1) % u.length], b = u[(i + 1) % u.length]; return Math.abs((q.x - a.x) * (b.y - q.y) - (q.y - a.y) * (b.x - q.x)) > 1e-3 * q.distanceTo(a) * q.distanceTo(b); }); return {p, pts, a: T.ShapeUtils.area(pts)}; }).filter((x) => Math.abs(x.a) > 1e-6).sort((x, y) => Math.abs(y.a) - Math.abs(x.a));
  if (!c.length) return []; const sg = Math.sign(c[0].a), inside = (q, poly) => { let r = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) if ((poly[i].y > q.y) !== (poly[j].y > q.y) && q.x < ((poly[j].x - poly[i].x) * (q.y - poly[i].y)) / (poly[j].y - poly[i].y) + poly[i].x) r = !r; return r; };
  const solid = c.filter((x) => Math.sign(x.a) === sg).map((x) => { const s = new T.Shape(x.pts); return {...x, s}; });
  for (const h of c.filter((x) => Math.sign(x.a) !== sg)) { const own = solid.filter((x) => inside(h.pts[0], x.pts)).pop(); if (own) { const q = new T.Path(h.pts); own.s.holes.push(q); } }
  return solid.map((x) => x.s);
};
const BF = CUT.slice(1, 9).map((t) => Math.round(t * FPS));
const KIND = ['mic', 'book', 'coin', 'coin', 'mic', 'mic', 'coin', 'mic'];
const envFor = (gl: T.WebGLRenderer) => {
  const s = new T.Scene(); s.background = new T.Color(0x07080c);
  for (const [x, y, z, w, h, c, i] of [[0, 6, 2, 6, 2, 0xffe0a8, 9], [-6, 1, 3, 1, 6, 0xffc873, 6], [6, 1, 3, 1, 6, 0x86aaff, 5], [0, 1, 8, 3, 3, 0xffffff, 1.6], [0, 2, -7, 4, 1, 0xffb060, 3]]) { const m = new T.Mesh(new T.BoxGeometry(w, h, 0.3), new T.MeshBasicMaterial({color: new T.Color(c).multiplyScalar(i)})); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); }
  return new T.PMREMGenerator(gl).fromScene(s, 0.03).texture;
};
const ease = (x: number) => Math.pow(Math.min(1, Math.max(0, x)), 2.4);

const World: React.FC = () => {
  const frame = useCurrentFrame(); const {gl, scene, camera} = useThree();
  const env = useMemo(() => envFor(gl), [gl]); const fx = useMemo(() => new Cinema(), []);
  const cache = useMemo(() => new Map<number, S>(), []);
  const portals = useMemo(() => {
    const g: Record<string, T.Group> = {}; g.mic = micHead(true); g.mic.scale.setScalar(2.6);
    const b = new T.Group(), bb = book(1, 2.6, 0.9, 3.6, true); bb.rotation.x = Math.PI / 2; b.add(bb); g.book = b;
    const c = new T.Group(); c.add(new T.Mesh(coinGeo(1.35), mat(0xf2b23c, 0.85, 0.28, {side: T.DoubleSide, emissive: 0x5a3000, emissiveIntensity: 0.8}))); g.coin = c; return g;
  }, []);
  let si = BF.findIndex((b) => frame < b); if (si < 0) si = 8;
  if (!cache.has(si)) cache.set(si, MAKE[si]()); const s = cache.get(si)!;
  const abs = frame / FPS, out = s.update(abs - CUT[si], abs), c = out.cam, cam = camera as T.PerspectiveCamera;
  // тірі қол камерасы: ешқашан тоқтамайды
  cam.position.set(c[0] + 0.018 * Math.sin(abs * 1.7), c[1] + 0.014 * Math.sin(abs * 2.3 + 1), c[2]); cam.near = 0.03; cam.far = 60; cam.fov = out.fov ?? 38; cam.up.set(0.012 * Math.sin(abs * 1.3), 1, 0);
  cam.lookAt(c[3], c[4], c[5]);
  // басы мәтіннің астында тұруы үшін кадрды төмен ығыстырамыз
  cam.setViewOffset(1080, 1920, 0, -70, 1080, 1920); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  scene.background = new T.Color(s.bg); scene.fog = new T.FogExp2(s.bg, s.fogD); scene.environment = env; scene.environmentIntensity = s.envI;
  let zoom = 0, active: string | null = null;
  BF.forEach((b, i) => { const k = frame - b; if (k < -11 || k > 8) return; active = KIND[i]; const g = portals[KIND[i]], z = k <= 0 ? -11 * ease(-k / 11) - 0.0 : 2.4 * k; // k=0: камера заттың ішінде
    const side = k < 0 ? ease(-k / 11) * (i % 2 ? 1 : -1) : 0; const p = new T.Vector3(side * 1.6, side * 0.9 - (k < 0 ? 0 : 0), z).applyMatrix4(cam.matrixWorld); g.position.copy(p); g.quaternion.copy(cam.quaternion).multiply(new T.Quaternion().setFromEuler(new T.Euler(0.5 * Math.min(0, k) / 11, (k / 11) * Math.PI * (KIND[i] === 'book' ? 1 : 1), 0)));
    zoom = Math.max(zoom, 0.42 * Math.exp(-((k / 3) ** 2))); });
  for (const k of Object.keys(portals)) portals[k].visible = k === active;
  const u = fx.uniforms; u.get('focus')!.value = out.focus; u.get('aper')!.value = out.aper; u.get('zoom')!.value = zoom > 0.02 ? zoom : 0; u.get('time')!.value = (frame % 97) * 0.13; u.get('fade')!.value = interpolate(frame, [0, 4, 624, 629], [0.35, 1, 1, 0.75], {extrapolateRight: 'clamp'});
  return <><primitive key={si} object={s.root} /><primitive object={portals.mic} /><primitive object={portals.book} /><primitive object={portals.coin} />
    <EffectComposer multisampling={4} enableNormalPass={false}><primitive object={fx} dispose={null} /></EffectComposer></>;
};

// 3D мәтін: [сахна, жолдар, басталуы, соңы, y, ең үлкен биіктік, толық алтын ба]
type Line = {l: string; at: number};
const TXT: {w: Line[]; end: number; gold?: boolean; max: number; y: number; cx?: number; maxW?: number}[] = [
  {w: [{l: 'Сенің сөзің', at: -0.14}, {l: 'неге өтпейді?', at: -0.08}], end: 2.3, max: 0.52, y: 2.66},
  {w: [{l: 'Сөзің өтсін', at: 2.62}, {l: 'десең…', at: 2.72}], end: 4.32, max: 0.52, y: 2.66},
  {w: [{l: 'БІЛІГІҢ', at: 5.04}], end: 6.13, gold: true, max: 0.95, y: 2.6},
  {w: [{l: 'БАЙЛЫҒЫҢ', at: 6.78}], end: 8.13, gold: true, max: 0.95, y: 2.6},
  {w: [{l: 'Қалғанның сөзі', at: 8.52}, {l: 'өтуі қиын', at: 8.66}], end: 10.52, max: 0.52, y: 2.66},
  {w: [{l: 'Қазір көбісі', at: 10.84}, {l: 'сондай', at: 10.98}], end: 12.82, max: 0.52, y: 2.66},
  {w: [{l: 'Бай сөйлесе –', at: 13.1}, {l: 'мақұл', at: 13.62}], end: 14.62, max: 0.52, y: 2.66},
  {w: [{l: 'Кедей сөйлесе –', at: 14.94}, {l: 'ақылшы көп', at: 16.28}], end: 16.84, max: 0.52, y: 2.66},
  {w: [{l: 'Сен сөзді', at: 17.1}, {l: 'тыңдайсың ба,', at: 17.3}, {l: 'әлде адамды ма?', at: 17.55}], end: 22, max: 0.42, y: 2.66},
  {w: [{l: 'Пікіріңді жаз', at: 18.8}], end: 22, max: 0.36, y: -1.52, cx: -0.34, maxW: 2.55},
];
const Words: React.FC<{font: Font; emoji: T.Texture}> = ({font, emoji}) => {
  const frame = useCurrentFrame(), t = frame / FPS; const {gl, scene, camera} = useThree(); const env = useMemo(() => envFor(gl), [gl]);
  const all = useMemo(() => TXT.map((b) => {
    const mk = (l: string, s: number) => { const g = new TextGeometry(l, {font, size: s, depth: s * 0.3, curveSegments: 8, bevelEnabled: true, bevelSize: s * 0.03, bevelThickness: s * 0.06, bevelSegments: 3}); g.computeBoundingBox(); return g; };
    const q = b.w.map((w) => mk(w.l, 1)), W = Math.max(...q.map((g) => g.boundingBox!.max.x - g.boundingBox!.min.x)), s = Math.min(b.max, (b.maxW ?? 3.28) / W);
    return b.w.map((w, i) => { const g = mk(w.l, s), bb = g.boundingBox!; g.translate(-(bb.max.x + bb.min.x) / 2, -s / 2, -s * 0.15); const m = new T.Mesh(g, b.gold ? [mat(0xffa716, 1, 0.3, {emissive: 0xc07000, emissiveIntensity: 0.55}), mat(0xd98f1c, 1, 0.28)] : [new T.MeshBasicMaterial({color: 0xffffff, toneMapped: false}), mat(0xf5b53a, 1, 0.25, {emissive: 0x4a2a00})]); const o = new T.Group(); o.add(m); o.userData = {x: b.cx ?? -0.15, y: b.y - s * 0.72 - i * s * 1.42, s}; return o; });
  }), [font]);
  const emo = useMemo(() => new T.Mesh(new T.PlaneGeometry(0.5, 0.5), new T.MeshBasicMaterial({map: emoji, transparent: true, toneMapped: false})), [emoji]);
  const light = useMemo(() => { const l = new T.DirectionalLight(0xffe6b8, 2.4); l.position.set(1, 2.5, 5); return l; }, []);
  const cam = camera as T.PerspectiveCamera; cam.position.set(0, 0, 10); cam.fov = 40; cam.near = 0.1; cam.far = 90; cam.updateProjectionMatrix(); scene.environment = env;
  all.forEach((ls, i) => ls.forEach((o, j) => {
    const b = TXT[i], a = (t - b.w[j].at) / 0.42, e = (b.end - t) / 0.2; o.visible = a > 0 && e > 0; if (!o.visible) return;
    const q = 1 - Math.pow(1 - Math.min(1, a), 4), x = Math.pow(1 - Math.min(1, e), 2), {x: X, y: Y} = o.userData;
    o.position.set(X + (1 - q) * (j % 2 ? 3 : -3), Y + (1 - q) * 1.5 + 0.018 * Math.sin(t * 2 + j), -26 * (1 - q) + 0.12 * Math.min(1, Math.max(0, a - 1))); o.rotation.set((1 - q) * 1.2 - x * 1.1, (1 - q) * (j % 2 ? 3.1 : -3.1) + 0.045 * Math.sin(t * 1.8 + i), 0);
    o.scale.setScalar(Math.max(0.001, 1 - x));
  }));
  const ea = (t - 18.95) / 0.35; emo.visible = ea > 0; const eq = Math.min(1, ea), pop = 1 + 0.5 * Math.sin(eq * Math.PI) * (1 - eq); emo.scale.setScalar(Math.max(0.001, eq * pop)); emo.position.set(1.27, -1.76 + 0.07 * Math.sin(t * 7), 0.1);
  return <><primitive object={light} />{all.flat().map((o, i) => <primitive key={i} object={o} />)}<primitive object={emo} /></>;
};
export const Reel: React.FC<{text?: boolean}> = () => {
  const {width, height} = useVideoConfig(); const frame = useCurrentFrame(); const [font, setFont] = useState<Font | null>(null); const [emoji, setEmoji] = useState<T.Texture | null>(null); const [h] = useState(() => delayRender('font'));
  useEffect(() => { new TTFLoader().load(staticFile('Montserrat-ExtraBold.ttf'), (j: any) => setFont(new Font(j))); new T.TextureLoader().load(staticFile('emoji.png'), (x) => { x.colorSpace = T.SRGBColorSpace; setEmoji(x); }); }, []);
  useEffect(() => { if (font && emoji) continueRender(h); }, [font, emoji, h]);
  return <AbsoluteFill style={{background: '#000'}}>
    <ThreeCanvas width={width} height={height} shadows={{type: T.PCFShadowMap}} dpr={1} gl={{antialias: false, toneMapping: T.NoToneMapping}} camera={{fov: 38, near: 0.03, far: 60}}><World /></ThreeCanvas>
    <AbsoluteFill style={{opacity: interpolate(frame, [558, 572], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), background: 'linear-gradient(transparent 62%, rgba(0,0,0,.72) 74%, rgba(0,0,0,.6) 100%)'}} />
    <AbsoluteFill>{font && emoji ? <ThreeCanvas width={width} height={height} dpr={1} gl={{alpha: true, antialias: true}}><Words font={font} emoji={emoji} /></ThreeCanvas> : null}</AbsoluteFill>
    <Audio src={staticFile('mix.wav')} />
  </AbsoluteFill>;
};
