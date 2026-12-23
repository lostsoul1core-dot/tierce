"""front and side elevation of the same model as a hairline SVG (units: mm)"""
import os,math,numpy as np
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from shapely import affinity as aff
B=(0,-7.4)
def path(c,close=True): return 'M'+'L'.join(f'{x:.2f} {-y:.2f}' for x,y in c)+('Z' if close else '')
def ring(p,cls='',tol=.02): return f'<path class="{cls}" pathLength="1" d="{path(list(p.simplify(tol).exterior.coords)[:-1])}"/>'
a=21;n=2.75;th=np.linspace(0,2*np.pi,360,endpoint=False)
cush=Polygon([(a*np.sign(np.cos(t))*abs(np.cos(t))**(2/n),a*np.sign(np.sin(t))*abs(np.sin(t))**(2/n)) for t in th]); lug=Polygon([(-15.4,10),(15.4,10),(12.6,24.2),(-12.6,24.2)])
case=unary_union([cush,lug,aff.scale(lug,1,-1,origin=(0,0))]).buffer(14,quad_segs=48).buffer(-14,quad_segs=48).buffer(-1.1,quad_segs=24).buffer(1.1,quad_segs=24)
dod=lambda ap:Polygon([(ap/math.cos(math.radians(15))*math.cos(math.radians(15+30*i)),ap/math.cos(math.radians(15))*math.sin(math.radians(15+30*i))) for i in range(12)])
o=[]
strapT=Polygon([(-11.3,23.4),(11.3,23.4),(10.9,31.5),(-10.9,31.5)]); 
for s in(1,-1):
    p=aff.scale(strapT,1,s,origin=(0,0)); o.append(ring(p,'l'))
o+=[ring(case,'m'),ring(dod(20.15),'m'),ring(dod(19.1),'l')]
c=lambda x,y,r,k='l':f'<circle class="{k}" pathLength="1" cx="{x:.2f}" cy="{-y:.2f}" r="{r:.2f}"/>'
ln=lambda x0,y0,x1,y1,k='l':f'<path class="{k}" pathLength="1" d="M{x0:.2f} {-y0:.2f}L{x1:.2f} {-y1:.2f}"/>'
o+=[c(0,0,16.75,'m'),c(0,0,15.05),c(0,0,13.35),c(0,0,8.7),c(*B,4.9,'m'),c(*B,4.3),c(*B,1.7)]
for i in range(6):
    t=math.radians(45+60*i); x,y=18.12*math.cos(t),18.12*math.sin(t); o.append(c(x,y,.92)); dx,dy=.9*-math.sin(t),.9*math.cos(t); o.append(ln(x-dx,y-dy,x+dx,y+dy))
pl=''.join(f'M{8.85*math.sin(math.radians(6*i)):.2f} {-8.85*math.cos(math.radians(6*i)):.2f}L{13.2*math.sin(math.radians(6*i)):.2f} {-13.2*math.cos(math.radians(6*i)):.2f}' for i in range(60) if abs(6*i-180)>30)
o.append(f'<path class="h" d="{pl}"/>')
for x0,x1 in((20.4,21.95),(21.9,25.0)): 
    r=2.3 if x0<21 else 3.35; o.append(ring(box(x0,-r,x1,r),'m'))
ax=lambda x0,y0,x1,y1:f'<path class="x" d="M{x0} {-y0}L{x1} {-y1}"/>'
o+=[ax(-24,0,29,0),ax(0,34.5,0,-34.5)]
def dimh(x0,x1,y,ref,txt): return f'<path class="d" d="M{x0} {-ref}V{-y-1.2 if y>ref else -y+1.2}M{x1} {-ref}V{-y-1.2 if y>ref else -y+1.2}M{x0} {-y}H{x1}M{x0-.7} {-y+.7}l1.4 -1.4M{x1-.7} {-y+.7}l1.4 -1.4"/><text x="{(x0+x1)/2}" y="{-y-1.3}" text-anchor="middle">{txt}</text>'
def dimv(y0,y1,x,ref,txt): return f'<path class="d" d="M{ref} {-y0}H{x-1.2 if x<ref else x+1.2}M{ref} {-y1}H{x-1.2 if x<ref else x+1.2}M{x} {-y0}V{-y1}M{x-.7} {-y0+.7}l1.4 -1.4M{x-.7} {-y1+.7}l1.4 -1.4"/><text transform="translate({x-1.2} {-(y0+y1)/2}) rotate(-90)" text-anchor="middle">{txt}</text>'
front=''.join(o)+dimh(-20.15,20.15,-39,-20,'40')+dimv(-24.2,24.2,-30,-12.6,'48')
# side elevation: z -> x
s=[]; Z=lambda pts,k='m':f'<path class="{k}" pathLength="1" d="{path(pts)}"/>'
drop=lambda y:.044*max(0,abs(y)-12.6)**2
top=[(1.0-drop(y),y) for y in np.linspace(24.1,-24.1,49)]; bot=[(-8.3-.010*max(0,abs(y)-12)**2,y) for y in np.linspace(-24.1,24.1,49)]
s.append(Z(top+bot)); s.append(f'<path class="l" pathLength="1" d="{path([(-.35-drop(y)*.98,y) for y in np.linspace(24.0,-24.0,49)],False)}"/>')
s+=[Z([(1.06,-20.8),(1.9,-20.8),(2.98,-19.7),(3.18,-17),(3.18,17),(2.98,19.7),(1.9,20.8),(1.06,20.8)]),Z([(3.18,-16.6),(3.56,-16),(4.05,-6),(4.05,6),(3.56,16),(3.18,16.6)],'l'),Z([(-8.3,-17.6),(-9.0,-17),(-9.0,17),(-8.3,17.6)],'l')]
s.append(f'<circle class="m" pathLength="1" cx="-3.4" cy="0" r="3.35"/><circle class="l" pathLength="1" cx="-3.4" cy="0" r="2.5"/>')
for sg in(1,-1): s.append(f'<path class="l" pathLength="1" d="{path([(-4.1,sg*23.6),(-5.6,sg*28),(-9,sg*31.5)],False)}"/><path class="l" pathLength="1" d="{path([(-7.7,sg*23.6),(-9.2,sg*27),(-12.4,sg*30.2)],False)}"/>')
side=''.join(s)+f'<path class="x" d="M-14 0H8"/>'+dimh(-9.0,4.05,-39,-18,'13')
out=f'''<svg viewBox="-36 -36.5 88 79.5" role="img" aria-label="Чертёж: диаметр 40 мм, между ушками 48 мм, толщина 13 мм"><style>.specs__drawing path,.specs__drawing circle{{fill:none;stroke:#161514;stroke-linejoin:round;vector-effect:non-scaling-stroke}}.specs__drawing .m{{stroke-width:1.25}}.specs__drawing .l{{stroke-width:.75}}.specs__drawing .h{{stroke-width:.5;opacity:.55}}.specs__drawing .x{{stroke-width:.6;stroke-dasharray:9 3 2 3;opacity:.45}}.specs__drawing .d{{stroke:#8E1220;stroke-width:.75}}.specs__drawing text{{font:2.5px var(--mono);fill:#8E1220}}</style><g>{front}</g><g transform="translate(42 0)">{side}</g></svg>'''
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../src/data/drawing.svg'),'w').write(out); print(len(out)//1024,'KB')
