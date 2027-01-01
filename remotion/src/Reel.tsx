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
const envFor = (gl: T.WebGLRenderer) => {
  const s = new T.Scene(); s.background = new T.Color(0x07080c);
  for (const [x, y, z, w, h, c, i] of [[0, 6, 2, 6, 2, 0xffe0a8, 9], [-6, 1, 3, 1, 6, 0xffc873, 6], [6, 1, 3, 1, 6, 0x86aaff, 5], [0, 1, 8, 3, 3, 0xffffff, 1.6], [0, 2, -7, 4, 1, 0xffb060, 3]]) { const m = new T.Mesh(new T.BoxGeometry(w, h, 0.3), new T.MeshBasicMaterial({color: new T.Color(c).multiplyScalar(i)})); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); }
  return new T.PMREMGenerator(gl).fromScene(s, 0.03).texture;
};

const World: React.FC<{prev?: boolean}> = ({prev}) => {
  const frame = useCurrentFrame(); const {gl, scene, camera} = useThree();
  const env = useMemo(() => envFor(gl), [gl]); const fx = useMemo(() => new Cinema(), []);
  const cache = useMemo(() => new Map<number, S>(), []);
  let si = BF.findIndex((b) => frame < b); if (si < 0) si = 8; if (prev && si > 0) si--; // prev: ауысу үшін алдыңғы сахнаның жалғасы
  if (!cache.has(si)) cache.set(si, MAKE[si]()); const s = cache.get(si)!;
  const abs = frame / FPS, out = s.update(abs - CUT[si], abs), c = out.cam, cam = camera as T.PerspectiveCamera;
  // тірі қол камерасы: ешқашан тоқтамайды
  cam.position.set(c[0] + 0.008 * Math.sin(abs * 0.9), c[1] + 0.006 * Math.sin(abs * 1.1 + 1), c[2]); cam.near = 0.03; cam.far = 60; cam.fov = out.fov ?? 38; cam.up.set(0, 1, 0);
  cam.lookAt(c[3], c[4], c[5]);
  // басы мәтіннің астында тұруы үшін кадрды төмен ығыстырамыз
  cam.setViewOffset(1080, 1920, 0, -70, 1080, 1920); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  scene.background = new T.Color(s.bg); scene.fog = new T.FogExp2(s.bg, s.fogD); scene.environment = env; scene.environmentIntensity = s.envI;
  const zoom = 0;
  const u = fx.uniforms; u.get('focus')!.value = out.focus; u.get('aper')!.value = out.aper; u.get('zoom')!.value = zoom > 0.02 ? zoom : 0; u.get('time')!.value = (frame % 97) * 0.13; u.get('fade')!.value = interpolate(frame, [0, 4, 624, 629], [0.35, 1, 1, 0.75], {extrapolateRight: 'clamp'});
  return <><primitive key={si} object={s.root} />
    <EffectComposer multisampling={4} enableNormalPass={false}><primitive object={fx} dispose={null} /></EffectComposer></>;
};

// Жазу: кіші ақ жол + ірі алтын негізгі сөз. Әріптер бір-бірлеп ұшып келеді, жарқыл жүріп өтеді, астын алтын сызық сызады.
type Line = {l: string; at: number; g?: boolean; h: number};
const TXT: {w: Line[]; end: number; y?: number; cx?: number; maxW?: number}[] = [
  {w: [{l: 'Сенің сөзің', at: -0.6, h: 0.31}, {l: 'неге өтпейді?', at: -0.5, g: true, h: 0.56}], end: 2.3},
  {w: [{l: 'Сөзің өтсін', at: 2.62, g: true, h: 0.56}, {l: 'десең…', at: 2.95, h: 0.4}], end: 4.32},
  {w: [{l: 'БИЛІГІҢ', at: 5.04, g: true, h: 0.95}], end: 6.13},
  {w: [{l: 'БАЙЛЫҒЫҢ', at: 6.78, g: true, h: 0.95}], end: 8.13},
  {w: [{l: 'Қалғанның сөзі', at: 8.52, h: 0.31}, {l: 'өтуі қиын', at: 8.9, g: true, h: 0.6}], end: 10.52},
  {w: [{l: 'Қазір көбісі', at: 10.84, h: 0.31}, {l: 'сондай', at: 11.2, g: true, h: 0.68}], end: 12.82},
  {w: [{l: 'Бай сөйлесе –', at: 13.1, h: 0.31}, {l: 'мақұл', at: 13.62, g: true, h: 0.76}], end: 14.62},
  {w: [{l: 'Кедей сөйлесе –', at: 14.94, h: 0.31}, {l: 'ақылшы көп', at: 16.26, g: true, h: 0.56}], end: 16.84},
  {w: [{l: 'Пікіріңді', at: 17.4, h: 0.4}, {l: 'жаза кет', at: 17.6, g: true, h: 0.58}], end: 22},
];
const faceMat = (gold: boolean) => new T.ShaderMaterial({transparent: true, uniforms: {s: {value: 1}, sh: {value: -9}, y0: {value: 0}},
  vertexShader: 'varying vec3 w;varying float ly;void main(){ly=position.y;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
  fragmentShader: `uniform float s,sh;varying vec3 w;varying float ly;void main(){float v=clamp(ly/s,-.05,.75)/.75;
    ${gold ? 'vec3 c=mix(vec3(.93,.47,.03),vec3(1.,.74,.14),smoothstep(0.,.48,v));c=mix(c,vec3(1.,.95,.66),smoothstep(.5,1.,v));c*=1.-.16*exp(-pow((v-.5)/.035,2.));' : 'vec3 c=mix(vec3(.86,.88,.95),vec3(1.),smoothstep(0.,.6,v));'}
    float d=w.x+w.y*.45-sh;c+=vec3(1.,.95,.8)*(.75*exp(-d*d*60.)+.25*exp(-d*d*9.));gl_FragColor=vec4(min(c,1.),1.);}`});
const Words: React.FC<{font: Font; emoji: T.Texture; only: number[]}> = ({font, emoji, only}) => {
  const frame = useCurrentFrame(), t = frame / FPS; const {gl, scene, camera} = useThree(); const env = useMemo(() => envFor(gl), [gl]);
  const all = useMemo(() => { const D = (font as any).data, adv = (c: string) => (D.glyphs[c] ?? D.glyphs['?']).ha / D.resolution;
    return TXT.map((b) => { let y = b.y ?? 2.54; return b.w.map((w, wi) => {
      const ch = [...w.l], W = ch.reduce((n, c) => n + adv(c), 0), s = Math.min(w.h, (b.maxW ?? 3.26) / W), o = new T.Group(), face = faceMat(!!w.g); face.uniforms.s.value = s; let x = -W * s / 2; const L: {m: T.Group; x: number}[] = [];
      for (const c of ch) { const a = adv(c) * s; if (c !== ' ') { const g = new TextGeometry(c, {font, size: s, depth: s * 0.3, curveSegments: 8, bevelEnabled: true, bevelSize: s * 0.034, bevelThickness: s * 0.07, bevelSegments: 4}); g.translate(-a / 2, 0, -s * 0.15); const m = new T.Group(); m.add(new T.Mesh(g, [face, w.g ? mat(0xb5650a, 1, 0.22, {emissive: 0x3a1a00}) : mat(0xffb52e, 1, 0.22, {emissive: 0x6a3c00})])); o.add(m); L.push({m, x: x + a / 2}); } x += a; }
      y -= s * (/[йё]/.test(w.l) || /[А-ЯӘҒҚҢӨҰҮҺІ]/.test(w.l) || wi === 0 ? (wi && /[йё]/.test(w.l) ? 0.86 : 0.76) : 0.72) + (wi ? 0.03 : 0); const ud = {x: b.cx ?? -0.15, y, s, L, face, W: W * s, line: null as T.Mesh | null}; y -= s * 0.22 + (w.g ? 0.2 : 0.1);
      o.userData = ud; return o; }); });
  }, [font]);
  // әр топтағы соңғы алтын жолдың асты
  const lines = useMemo(() => all.map((ls, i) => { const j = TXT[i].w.map((w) => !!w.g).lastIndexOf(true), k = j < 0 ? 0 : j, u = ls[k].userData; const m = new T.Mesh(new T.PlaneGeometry(1, 1, 60, 1), new T.ShaderMaterial({transparent: true, depthWrite: false, uniforms: {p: {value: 0}}, vertexShader: 'varying vec2 u;void main(){u=uv;vec3 q=position;q.y=q.y*(.25+.75*sin(uv.x*3.14159))+.9*sin(uv.x*3.14159)-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(q,1.);}', fragmentShader: 'uniform float p;varying vec2 u;void main(){if(u.x>p)discard;vec3 c=mix(vec3(1.,.6,.08),vec3(1.,.93,.62),exp(-pow((u.x-p)/.16,2.))+.35*u.y);gl_FragColor=vec4(c,1.);}'})); m.scale.set(Math.min(3.1, u.W * 0.96), 0.055, 1); m.position.set(u.x, u.y - u.s * 0.34, 0.05); return {m, j: k, i}; }), [all]);
  const emo = useMemo(() => new T.Mesh(new T.PlaneGeometry(0.5, 0.5), new T.MeshBasicMaterial({map: emoji, transparent: true, toneMapped: false})), [emoji]);
  const light = useMemo(() => { const l = new T.DirectionalLight(0xffe6b8, 2.4); l.position.set(1, 2.5, 5); return l; }, []);
  const cam = camera as T.PerspectiveCamera; cam.position.set(0, 0, 10); cam.fov = 40; cam.near = 0.1; cam.far = 90; cam.updateProjectionMatrix(); scene.environment = env;
  // әр жол бөлек сурет болып шығады, пайда болуын biriktir.py жасайды
  all.forEach((ls, i) => ls.forEach((o, j) => { const u = o.userData; o.visible = i === only[0] && j === only[1]; o.position.set(u.x, u.y, 0); u.L.forEach((c: any) => c.m.position.set(c.x, 0, 0)); u.face.uniforms.sh.value = -9; }));
  for (const l of lines) { l.m.visible = l.i === only[0] && l.j === only[1]; (l.m.material as T.ShaderMaterial).uniforms.p.value = 1; }
  emo.visible = only[0] === TXT.length - 1 && only[1] === 1; emo.position.set(-0.15, 0.93, 0.1);
  return <><primitive object={light} />{all.flat().map((o, i) => <primitive key={i} object={o} />)}{lines.map((l) => <primitive key={'l' + l.i} object={l.m} />)}<primitive object={emo} /></>;
};
export const Reel: React.FC<{layer?: 'world' | 'prev' | 'text'; only?: number[]}> = ({layer = 'world', only = [0, 0]}) => {
  const {width, height} = useVideoConfig(); const frame = useCurrentFrame(); const [font, setFont] = useState<Font | null>(null); const [emoji, setEmoji] = useState<T.Texture | null>(null); const [h] = useState(() => delayRender('font'));
  useEffect(() => { new TTFLoader().load(staticFile('Montserrat-ExtraBold.ttf'), (j: any) => setFont(new Font(j))); new T.TextureLoader().load(staticFile('emoji.png'), (x) => { x.colorSpace = T.SRGBColorSpace; setEmoji(x); }); }, []);
  useEffect(() => { if (font && emoji) continueRender(h); }, [font, emoji, h]);
  return <AbsoluteFill style={{background: layer === 'text' ? 'transparent' : '#000'}}>
    {layer === 'text' ? null : <ThreeCanvas width={width} height={height} shadows={{type: T.PCFShadowMap}} dpr={1} gl={{antialias: false, toneMapping: T.NoToneMapping}} camera={{fov: 38, near: 0.03, far: 60}}><World prev={layer === 'prev'} /></ThreeCanvas>}
    {layer !== 'text' ? null : <>
    <AbsoluteFill style={{filter: 'drop-shadow(0 0 16px rgba(255,160,30,.38)) drop-shadow(0 7px 10px rgba(0,0,0,.65))'}}>{font && emoji ? <ThreeCanvas width={width} height={height} dpr={1} gl={{alpha: true, antialias: true}}><Words font={font} emoji={emoji} only={only} /></ThreeCanvas> : null}</AbsoluteFill>
    </>}
    <Audio src={staticFile('mix.wav')} />
  </AbsoluteFill>;
};
