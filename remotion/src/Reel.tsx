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

// Жазу: кіші ақ жол + ірі алтын негізгі сөз. Әріптер бір-бірлеп ұшып келеді, жарқыл жүріп өтеді, астын алтын сызық сызады.
type Line = {l: string; at: number; g?: boolean; h: number};
const TXT: {w: Line[]; end: number; y?: number; cx?: number; maxW?: number}[] = [
  {w: [{l: 'Сенің сөзің', at: -0.6, h: 0.31}, {l: 'неге өтпейді?', at: -0.5, g: true, h: 0.56}], end: 2.3},
  {w: [{l: 'Сөзің өтсін', at: 2.62, g: true, h: 0.56}, {l: 'десең…', at: 2.95, h: 0.4}], end: 4.32},
  {w: [{l: 'БІЛІГІҢ', at: 5.04, g: true, h: 0.95}], end: 6.13},
  {w: [{l: 'БАЙЛЫҒЫҢ', at: 6.78, g: true, h: 0.95}], end: 8.13},
  {w: [{l: 'Қалғанның сөзі', at: 8.52, h: 0.31}, {l: 'өтуі қиын', at: 8.9, g: true, h: 0.6}], end: 10.52},
  {w: [{l: 'Қазір көбісі', at: 10.84, h: 0.31}, {l: 'сондай', at: 11.2, g: true, h: 0.68}], end: 12.82},
  {w: [{l: 'Бай сөйлесе –', at: 13.1, h: 0.31}, {l: 'мақұл', at: 13.62, g: true, h: 0.76}], end: 14.62},
  {w: [{l: 'Кедей сөйлесе –', at: 14.94, h: 0.31}, {l: 'ақылшы көп', at: 16.26, g: true, h: 0.56}], end: 16.84},
  {w: [{l: 'Сен сөзді', at: 17.1, h: 0.34}, {l: 'тыңдайсың ба,', at: 17.3, h: 0.36}, {l: 'әлде адамды ма?', at: 17.7, g: true, h: 0.5}], end: 22},
  {w: [{l: 'Пікіріңді жаз', at: 18.8, h: 0.34}], end: 22, y: -1.5, cx: -0.34, maxW: 2.5},
];
const faceMat = (gold: boolean) => new T.ShaderMaterial({transparent: true, uniforms: {s: {value: 1}, sh: {value: -9}, y0: {value: 0}},
  vertexShader: 'varying vec3 w;varying float ly;void main(){ly=position.y;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
  fragmentShader: `uniform float s,sh;varying vec3 w;varying float ly;void main(){float v=clamp(ly/s,-.05,.75)/.75;
    ${gold ? 'vec3 c=mix(vec3(.93,.47,.03),vec3(1.,.74,.14),smoothstep(0.,.48,v));c=mix(c,vec3(1.,.95,.66),smoothstep(.5,1.,v));c*=1.-.16*exp(-pow((v-.5)/.035,2.));' : 'vec3 c=mix(vec3(.86,.88,.95),vec3(1.),smoothstep(0.,.6,v));'}
    float d=w.x+w.y*.45-sh;c+=vec3(1.,.95,.8)*(.75*exp(-d*d*60.)+.25*exp(-d*d*9.));gl_FragColor=vec4(min(c,1.),1.);}`});
const Words: React.FC<{font: Font; emoji: T.Texture}> = ({font, emoji}) => {
  const frame = useCurrentFrame(), t = frame / FPS; const {gl, scene, camera} = useThree(); const env = useMemo(() => envFor(gl), [gl]);
  const all = useMemo(() => { const D = (font as any).data, adv = (c: string) => (D.glyphs[c] ?? D.glyphs['?']).ha / D.resolution;
    return TXT.map((b) => { let y = b.y ?? 2.54; return b.w.map((w, wi) => {
      const ch = [...w.l], W = ch.reduce((n, c) => n + adv(c), 0), s = Math.min(w.h, (b.maxW ?? 3.26) / W), o = new T.Group(), face = faceMat(!!w.g); face.uniforms.s.value = s; let x = -W * s / 2; const L: {m: T.Group; x: number}[] = [];
      for (const c of ch) { const a = adv(c) * s; if (c !== ' ') { const g = new TextGeometry(c, {font, size: s, depth: s * 0.3, curveSegments: 8, bevelEnabled: true, bevelSize: s * 0.034, bevelThickness: s * 0.07, bevelSegments: 4}); g.translate(-a / 2, 0, -s * 0.15); const m = new T.Group(); m.add(new T.Mesh(g, [face, w.g ? mat(0xb5650a, 1, 0.22, {emissive: 0x3a1a00}) : mat(0xffb52e, 1, 0.22, {emissive: 0x6a3c00})])); o.add(m); L.push({m, x: x + a / 2}); } x += a; }
      y -= s * (/[йё]/.test(w.l) || /[А-ЯӘҒҚҢӨҰҮҺІ]/.test(w.l) || wi === 0 ? (wi && /[йё]/.test(w.l) ? 0.86 : 0.76) : 0.72) + (wi ? 0.03 : 0); const ud = {x: b.cx ?? -0.15, y, s, L, face, W: W * s, line: null as T.Mesh | null}; y -= s * 0.22 + (w.g ? 0.2 : 0.1);
      o.userData = ud; return o; }); });
  }, [font]);
  // әр топтағы соңғы алтын жолдың асты
  const lines = useMemo(() => all.map((ls, i) => { const j = TXT[i].w.map((w) => !!w.g).lastIndexOf(true), k = j < 0 ? 0 : j, u = ls[k].userData; const m = new T.Mesh(new T.PlaneGeometry(1, 1, 60, 1), new T.ShaderMaterial({transparent: true, depthWrite: false, uniforms: {p: {value: 0}}, vertexShader: 'varying vec2 u;void main(){u=uv;vec3 q=position;q.y=q.y*(.25+.75*sin(uv.x*3.14159))+.9*sin(uv.x*3.14159)-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.);}', fragmentShader: 'uniform float p;varying vec2 u;void main(){if(u.x>p)discard;vec3 c=mix(vec3(1.,.6,.08),vec3(1.,.93,.62),exp(-pow((u.x-p)/.16,2.))+.35*u.y);gl_FragColor=vec4(c,1.);}'})); m.scale.set(Math.min(3.1, u.W * 0.96), 0.055, 1); m.position.set(u.x, u.y - u.s * 0.34, 0.05); return {m, at: TXT[i].w[k].at + 0.3, i}; }), [all]);
  const emo = useMemo(() => new T.Mesh(new T.PlaneGeometry(0.5, 0.5), new T.MeshBasicMaterial({map: emoji, transparent: true, toneMapped: false})), [emoji]);
  const light = useMemo(() => { const l = new T.DirectionalLight(0xffe6b8, 2.4); l.position.set(1, 2.5, 5); return l; }, []);
  const cam = camera as T.PerspectiveCamera; cam.position.set(0, 0, 10); cam.fov = 40; cam.near = 0.1; cam.far = 90; cam.updateProjectionMatrix(); scene.environment = env;
  all.forEach((ls, i) => ls.forEach((o, j) => {
    const b = TXT[i], a = t - b.w[j].at, e = (b.end - t) / 0.2; o.visible = a > 0 && e > 0; if (!o.visible) return;
    const x = Math.pow(1 - Math.min(1, e), 2), u = o.userData, n = u.L.length;
    o.position.set(u.x, u.y + 0.012 * Math.sin(t * 2 + j), 0); o.rotation.set(-x * 1.1, 0.04 * Math.sin(t * 1.8 + i), 0); o.scale.setScalar(Math.max(0.001, 1 - x));
    u.L.forEach((c: any, k: number) => { const q0 = Math.min(1, Math.max(0, (a - 0.2 * k / n) / 0.3)), q = 1 - Math.pow(1 - q0, 3), r = 1 - q, bump = Math.sin(q0 * Math.PI) * 0.16 * (b.w[j].g ? 1 : 0.5); c.m.visible = q0 > 0; c.m.position.set(c.x + r * (c.x * 1.6), -r * 0.5, -16 * r); c.m.rotation.set(r * 1.4, -r * 2.6, r * 0.3); c.m.scale.setScalar(1 + bump); });
    u.face.uniforms.sh.value = -2.6 + ((Math.max(0, a - 0.45) % 2.4) / 0.75) * 5.2;
  }));
  for (const l of lines) { const a = (t - l.at) / 0.35, e = (TXT[l.i].end - t) / 0.2; l.m.visible = a > 0 && e > 0; (l.m.material as T.ShaderMaterial).uniforms.p.value = (1 - Math.pow(1 - Math.min(1, Math.max(0, a)), 3)) * Math.min(1, Math.max(0, e)); }
  const ea = (t - 19.05) / 0.35; emo.visible = ea > 0; const eq = Math.min(1, ea), pop = 1 + 0.5 * Math.sin(eq * Math.PI) * (1 - eq); emo.scale.setScalar(Math.max(0.001, eq * pop)); emo.position.set(1.2, -1.66 + 0.07 * Math.sin(t * 7), 0.1);
  return <><primitive object={light} />{all.flat().map((o, i) => <primitive key={i} object={o} />)}{lines.map((l) => <primitive key={'l' + l.i} object={l.m} />)}<primitive object={emo} /></>;
};
export const Reel: React.FC<{layer?: 'all' | 'world' | 'text'}> = ({layer = 'all'}) => {
  const {width, height} = useVideoConfig(); const frame = useCurrentFrame(); const [font, setFont] = useState<Font | null>(null); const [emoji, setEmoji] = useState<T.Texture | null>(null); const [h] = useState(() => delayRender('font'));
  useEffect(() => { new TTFLoader().load(staticFile('Montserrat-ExtraBold.ttf'), (j: any) => setFont(new Font(j))); new T.TextureLoader().load(staticFile('emoji.png'), (x) => { x.colorSpace = T.SRGBColorSpace; setEmoji(x); }); }, []);
  useEffect(() => { if (font && emoji) continueRender(h); }, [font, emoji, h]);
  return <AbsoluteFill style={{background: layer === 'text' ? 'transparent' : '#000'}}>
    {layer === 'text' ? null : <ThreeCanvas width={width} height={height} shadows={{type: T.PCFShadowMap}} dpr={1} gl={{antialias: false, toneMapping: T.NoToneMapping}} camera={{fov: 38, near: 0.03, far: 60}}><World /></ThreeCanvas>}
    {layer === 'world' ? null : <>
    <AbsoluteFill style={{opacity: interpolate(frame, [558, 572], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), background: 'linear-gradient(transparent 62%, rgba(0,0,0,.72) 74%, rgba(0,0,0,.6) 100%)'}} />
    <AbsoluteFill style={{filter: 'drop-shadow(0 0 16px rgba(255,160,30,.38)) drop-shadow(0 7px 10px rgba(0,0,0,.65))'}}>{font && emoji ? <ThreeCanvas width={width} height={height} dpr={1} gl={{alpha: true, antialias: true}}><Words font={font} emoji={emoji} /></ThreeCanvas> : null}</AbsoluteFill>
    </>}
    <Audio src={staticFile('mix.wav')} />
  </AbsoluteFill>;
};
