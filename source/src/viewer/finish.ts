import * as THREE from 'three';
import type { VariantId } from '../data/watch';

/**
 * Metal, leather and guilloché finishes for the live model.
 * The height functions repeat the Blender node graphs in watch space (1 unit = 1 mm),
 * so brushing stays crisp at any zoom and needs no textures.
 */
const NOISE = /* glsl */ `
float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return n2(p)*.55+n2(p*2.1)*.3+n2(p*4.3)*.15;}
float vor(vec2 p){vec2 i=floor(p),f=fract(p);float d=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=vec2(h2(i+g),h2(i+g+17.));d=min(d,length(g+o-f));}return min(d,1.);}`;

const HEIGHT = {
  geneva: 'float u=p.x*.951-p.y*.309;float f=fract(u/2.3+100.25)-.35;return f*f*.37;',
  circ: 'float R=length(p.xy);return fb(vec2(atan(p.y,p.x)*1.2,R*13.))*.006;',
  x: 'return fb(vec2(p.x*.35,p.y*12.+p.z*12.))*.008;',
  y: 'return fb(vec2(p.y*.35,p.x*12.+p.z*7.))*.008;',
  side: 'return fb(vec2(atan(p.y,p.x)*2.,p.z*13.))*.005;',
  leather: 'vec2 k=vec2(p.x,atan(p.y,-(p.z+27.))*31.);k+=n2(k*.9)*.8;float d=vor(k*2.2),e=vor(k*5.9);return (1.-d*d-.35*e*e)*.07;',
  perl: 'vec2 c=vec2(.98,.84);float row=floor(p.y/c.y);float ox=mod(row,2.)*.5;float col=floor(p.x/c.x-ox+.5);vec2 o=vec2((col+ox)*c.x,(row+.5)*c.y);float d=length(p.xy-o);return (n2(vec2(d*22.,row+col*7.))*.5+.5*(1.-d))*.010;',
} as const;

function engrave(m: THREE.MeshPhysicalMaterial, kind: keyof typeof HEIGHT): THREE.MeshPhysicalMaterial {
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vMm;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMm=position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vMm;${NOISE}\nfloat heightMm(vec3 p){${HEIGHT[kind]}}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 sx=dFdx(-vViewPosition), sy=dFdy(-vViewPosition), px=dFdx(vMm), py=dFdy(vMm);
  float fade=1.-smoothstep(.10,.34,max(length(px),length(py)));
  float h0=heightMm(vMm), dx=(heightMm(vMm+px)-h0)*fade, dy=(heightMm(vMm+py)-h0)*fade;
  vec3 r1=cross(sy,normal), r2=cross(normal,sx); float det=dot(sx,r1)*faceDirection;
  normal=normalize(abs(det)*normal-sign(det)*(dx*r1+dy*r2)); }`);
  };
  m.customProgramCacheKey = () => kind;
  return m;
}

type RGB = [number, number, number];
interface Look { case: RGB; dial: RGB; dialMetal: number; track: RGB; ink: RGB; index: RGB; strap: RGB; lining: RGB; thread: RGB; accent: RGB; flange: RGB; mark: RGB }
const LOOKS: Record<VariantId, Look> = {
  steel: { case: [.8, .79, .775], dial: [.77, .765, .745], dialMetal: .68, track: [.84, .835, .815], ink: [.02, .02, .022], index: [.085, .083, .082], strap: [.012, .012, .013], lining: [.52, .41, .3], thread: [.13, .13, .128], accent: [.42, .012, .02], flange: [.8, .795, .77], mark: [.03, .03, .03] },
  graphite: { case: [.17, .168, .168], dial: [.055, .056, .06], dialMetal: .75, track: [.045, .046, .05], ink: [.82, .81, .78], index: [.88, .87, .85], strap: [.085, .083, .08], lining: [.1, .095, .09], thread: [.22, .215, .21], accent: [.55, .02, .025], flange: [.05, .05, .053], mark: [.8, .79, .76] },
  bordeaux: { case: [.8, .79, .775], dial: [.13, .006, .012], dialMetal: .7, track: [.1, .005, .01], ink: [.86, .82, .76], index: [.88, .86, .83], strap: [.052, .006, .009], lining: [.5, .39, .28], thread: [.13, .02, .025], accent: [.86, .82, .76], flange: [.09, .005, .01], mark: [.85, .8, .74] },
};

export class Finish {
  readonly materials: Record<string, THREE.MeshPhysicalMaterial>;

  constructor() {
    const pbr = (metalness: number, roughness: number, rgb: RGB = [1, 1, 1], more: THREE.MeshPhysicalMaterialParameters = {}): THREE.MeshPhysicalMaterial =>
      new THREE.MeshPhysicalMaterial({ metalness, roughness, color: new THREE.Color().setRGB(...rgb), vertexColors: true, ...more });
    const steel: RGB = [.8, .79, .775];
    this.materials = {
      brY: engrave(pbr(1, .27), 'y'), brX: engrave(pbr(1, .27), 'x'), brS: engrave(pbr(1, .27), 'side'), brC: engrave(pbr(1, .25), 'circ'), pol: pbr(1, .1), sand: pbr(1, .42),
      steel: pbr(1, .08, steel), steelbr: engrave(pbr(1, .24, steel), 'circ'), sunray: pbr(1, .22, steel),
      dialring: pbr(.68, .3, [1, 1, 1], { side: THREE.DoubleSide }), dialcenter: pbr(.54, .42), track: pbr(.15, .48), ink: pbr(0, .45), flange: pbr(.35, .34), fmark: pbr(0, .4, [1, 1, 1], { side: THREE.DoubleSide }),
      index: pbr(1, .12), hand2: pbr(1, .26), accent: pbr(0, .22, [1, 1, 1], { clearcoat: .6 }),
      gold: pbr(1, .2, [.88, .62, .3]), goldp: pbr(1, .1, [.9, .64, .32]), geneva: engrave(pbr(1, .24, [.76, .755, .745]), 'geneva'), perl: engrave(pbr(1, .26, [.7, .695, .68]), 'perl'),
      blue: pbr(1, .16, [.045, .13, .62]), ruby: pbr(0, .06, [.62, .012, .06], { clearcoat: 1 }), dark: pbr(0, .5, [.02, .02, .02]), white: pbr(0, .5, [.86, .86, .84]), rose: pbr(1, .16, [.86, .6, .36]),
      leather: engrave(pbr(0, .56, [1, 1, 1], { specularIntensity: .6 }), 'leather'), lining: pbr(0, .62), thread: pbr(0, .7), edge: pbr(0, .42),
      glass: pbr(0, 0, [1, 1, 1], { transparent: true, opacity: .035, depthWrite: false, specularIntensity: .5 }), glassedge: pbr(0, .02, [.8, .9, .92], { transparent: true, opacity: .22, depthWrite: false }),
    };
  }

  apply(id: VariantId): void {
    const l = LOOKS[id], m = this.materials, k = id === 'graphite' ? .05 : 0;
    const paint = (rgb: RGB, ...names: string[]): void => names.forEach((n) => m[n]?.color.setRGB(...rgb));
    paint(l.case, 'brY', 'brX', 'brS', 'brC');
    paint(l.case.map((v) => Math.min(1, v * 1.08)) as RGB, 'pol');
    paint(l.case.map((v) => v * .8) as RGB, 'sand');
    paint(l.dial, 'dialring', 'dialcenter'); paint(l.track, 'track'); paint(l.ink, 'ink'); paint(l.flange, 'flange'); paint(l.mark, 'fmark');
    paint(l.index, 'index'); paint(l.index.map((v) => Math.min(1, v * 1.5)) as RGB, 'hand2'); paint(l.accent, 'accent');
    paint(l.strap, 'leather'); paint(l.strap.map((v) => v * .7) as RGB, 'edge'); paint(l.lining, 'lining'); paint(l.thread, 'thread');
    if (m.dialring && m.dialcenter) { m.dialring.metalness = l.dialMetal; m.dialcenter.metalness = l.dialMetal * .8; }
    ([['brY', .27], ['brX', .27], ['brS', .27], ['brC', .25], ['pol', .1]] as const).forEach(([n, r]) => { const mat = m[n]; if (mat) mat.roughness = r + k; });
  }
}
