import * as T from 'three';
import {Effect, EffectAttribute} from 'postprocessing';
// Фокус (тереңдік бұлдырлығы) + ұшқан сәттегі motion blur + киноға ұқсас түс
const frag = `
uniform float focus,aper,zoom,time,fade;uniform vec2 dir;
float vz(float d){return -getViewZ(d);}
float coc(float z){return clamp(abs(z-focus)/max(z,.05)*aper,0.,26.);}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void mainImage(const in vec4 ic,const in vec2 uv,const in float depth,out vec4 oc){
  vec3 col=ic.rgb;
  float zc=vz(depth),cc=coc(zc);
  float n=fract(sin(dot(uv*resolution,vec2(12.9898,78.233)))*43758.5453);
  if(zoom>.002||length(dir)>.0005){
    vec3 a=vec3(0.);for(int i=0;i<12;i++){float k=(float(i)+n)/12.-.5;vec2 p=uv+(uv-.5)*k*zoom+dir*k;a+=min(texture2D(inputBuffer,p).rgb,vec3(6.));}col=a/12.;
  }else{
    vec3 a=min(col,vec3(8.));float w=1.;
    for(int i=0;i<26;i++){float fi=float(i)+.5;float r=sqrt(fi/26.)*26.;float t=fi*2.39996+n*.9;vec2 p=uv+vec2(cos(t),sin(t))*r*texelSize;
      float z=vz(readDepth(p));float c=coc(z);if(z>zc)c=min(c,cc*1.5);float k=smoothstep(r-3.,r+1.5,c);a+=min(texture2D(inputBuffer,p).rgb,vec3(8.))*k;w+=k;}
    col=a/w;
  }
  vec2 q=uv-.5;col*=1.-dot(q,q)*.95;
  col=aces(col*1.12);col=mix(vec3(dot(col,vec3(.299,.587,.114))),col,1.1);
  col+=(fract(n*91.7+time*7.31)-.5)*.012;
  oc=vec4(max(col,0.)*fade,1.);
}`;
export class Cinema extends Effect {
  constructor() { super('Cinema', frag, {attributes: EffectAttribute.DEPTH | EffectAttribute.CONVOLUTION, uniforms: new Map<string, T.Uniform>([['focus', new T.Uniform(4)], ['aper', new T.Uniform(20)], ['zoom', new T.Uniform(0)], ['dir', new T.Uniform(new T.Vector2())], ['time', new T.Uniform(0)], ['fade', new T.Uniform(1)]])}); }
}
