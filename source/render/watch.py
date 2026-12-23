"""TIERCE Fraction 40: parametric watch. 1 BU = 1 mm. +Z = towards the viewer, +Y = 12 o'clock, +X = crown."""
import bpy, bmesh, math, random, sys, os, json
import numpy as np
from mathutils import Vector, Matrix
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity as aff

HERE=os.path.dirname(os.path.abspath(__file__))
FONT=os.path.join(HERE,'fonts/')
pi=math.pi; rad=math.radians

# ------------------------------------------------------------------ scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

GROUPS={}
def group(name):
    if name not in GROUPS:
        e=bpy.data.objects.new('G_'+name,None); bpy.context.scene.collection.objects.link(e); GROUPS[name]=e
    return GROUPS[name]
def link(ob,g):
    bpy.context.scene.collection.objects.link(ob); ob.parent=group(g); return ob

# ------------------------------------------------------------------ mesh helpers
def finish(me,angle=32):
    me.shade_smooth(); me.set_sharp_from_angle(angle=rad(angle)); return me
def mesh_obj(name,verts,faces,mat,g,angle=32,fmat=None,mats=None,bevel=0,seg=2):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts],[],faces); me.validate()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    for m in (mats or [mat]): me.materials.append(m)
    if fmat is not None:
        for p,i in zip(me.polygons,fmat): p.material_index=i
    ob=bpy.data.objects.new(name,me); link(ob,g)
    if bevel:
        b=ob.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=rad(28); b.harden_normals=False
        dg=bpy.context.evaluated_depsgraph_get(); me2=bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data=me2; me=me2
    finish(ob.data,angle); return ob

def polys(p):
    if p.is_empty: return []
    return [p] if p.geom_type=='Polygon' else [q for q in p.geoms if q.geom_type=='Polygon']
def plate(name,poly,z0,z1,bev,mat,g,bres=2,angle=32,mtx=None,simp=0.004):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    h=(z1-z0)/2; bev=min(bev,h*0.98); cu.extrude=max(h-bev,0); cu.bevel_depth=bev; cu.bevel_resolution=bres; cu.offset=-bev
    for p in polys(poly):
        p=p.simplify(simp)
        for ring in [p.exterior]+list(p.interiors):
            c=list(ring.coords)[:-1]
            if len(c)<3: continue
            sp=cu.splines.new('POLY'); sp.points.add(len(c)-1); sp.use_cyclic_u=True
            for i,(x,y) in enumerate(c): sp.points[i].co=(x,y,0,1)
    tmp=bpy.data.objects.new(name+'_c',cu); bpy.context.scene.collection.objects.link(tmp)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); me.transform(Matrix.Translation((0,0,(z0+z1)/2)))
    if mtx is not None: me.transform(mtx)
    me.materials.clear(); me.materials.append(mat); finish(me,angle)
    return link(bpy.data.objects.new(name,me),g)

def lathe(name,prof,mat,g,seg=256,closed=True,mtx=None,angle=30,mats=None,pmat=None):
    n=len(prof); V=[];F=[];M=[]
    for i in range(seg):
        a=2*pi*i/seg; c,s=math.cos(a),math.sin(a)
        for r,z in prof: V.append((r*c,r*s,z))
    m=n if closed else n-1
    for i in range(seg):
        j=(i+1)%seg
        for k in range(m):
            l=(k+1)%n; q=[i*n+k,j*n+k,j*n+l,i*n+l]
            if prof[k][0]<1e-6: q=[i*n+k,j*n+l,i*n+l]
            elif prof[l][0]<1e-6: q=[i*n+k,j*n+k,i*n+l]
            F.append(q); M.append(pmat[k] if pmat else 0)
    if mtx is not None: V=[tuple(mtx@Vector(v)) for v in V]
    ob=mesh_obj(name,V,F,mat,g,angle,fmat=M,mats=mats)
    bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(ob.data); bm.free(); finish(ob.data,angle)
    return ob

def polar_radius(poly,N,phase=0):
    """star-shaped outline -> radius for N angles"""
    out=[]
    for i in range(N):
        a=2*pi*i/N+phase; L=LineString([(0,0),(80*math.cos(a),80*math.sin(a))]).intersection(poly.exterior)
        pts=[L] if L.geom_type=='Point' else [q for q in L.geoms]
        out.append(max(math.hypot(q.coords[0][0],q.coords[0][1]) for q in pts))
    return np.array(out)
def loft(name,stations,g,mats,smat,N,closed=True,angle=30,bevel=0,phase=0):
    """stations: [(R[N] or r, zfun(x,y) or z)], smat[k]: material index between k and k+1"""
    V=[];n=len(stations)
    for i in range(N):
        a=2*pi*i/N+phase; c,s=math.cos(a),math.sin(a)
        for R,z in stations:
            r=R[i] if hasattr(R,'__len__') else R; x,y=r*c,r*s
            V.append((x,y,z(x,y) if callable(z) else z))
    F=[];M=[]
    for i in range(N):
        j=(i+1)%N
        for k in range(n if closed else n-1):
            l=(k+1)%n; F.append([i*n+k,j*n+k,j*n+l,i*n+l]); M.append(smat[k])
    return mesh_obj(name,V,F,None,g,angle,fmat=M,mats=mats,bevel=bevel)

def text(name,body,size,loc,mat,g,font='ss4-text-500.ttf',track=1.0,h=0.012,align='CENTER',rot=0):
    cu=bpy.data.curves.new(name,'FONT'); cu.font=bpy.data.fonts.load(FONT+font,check_existing=True); cu.body=body; cu.size=size
    cu.align_x=align; cu.align_y='CENTER'; cu.space_character=track; cu.extrude=h; cu.resolution_u=4
    tmp=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(tmp)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    me.transform(Matrix.Translation(loc)@Matrix.Rotation(rot,4,'Z')); me.materials.clear(); me.materials.append(mat)
    return link(bpy.data.objects.new(name,me),g)

def smooth(pts,it=4):
    p=[np.array(q,float) for q in pts]
    for _ in range(it):
        q=[p[0]]
        for a,b in zip(p[:-1],p[1:]): q+=[a*.75+b*.25,a*.25+b*.75]
        p=q+[p[-1]]
    return [tuple(q) for q in p]
def circ(x,y,r,n=48): return Point(x,y).buffer(r,quad_segs=n)
def sector(r0,r1,a0,a1,n=80):
    A=np.linspace(rad(a0),rad(a1),n)
    return Polygon([(r1*math.cos(a),r1*math.sin(a)) for a in A]+[(r0*math.cos(a),r0*math.sin(a)) for a in A[::-1]])
def bar(x0,y0,x1,y1,w): return LineString([(x0,y0),(x1,y1)]).buffer(w/2,cap_style=2)

# ------------------------------------------------------------------ materials
class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=s.t.nodes.get('Principled BSDF')
        if s.p is None:
            s.p=s.t.nodes.new('ShaderNodeBsdfPrincipled'); o=s.t.nodes.new('ShaderNodeOutputMaterial'); s.t.links.new(s.p.outputs[0],o.inputs[0])
        s.o=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0]
    def n(s,typ,**kw):
        x=s.t.nodes.new('ShaderNode'+typ)
        for k,v in kw.items(): setattr(x,k,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def math(s,op,a,b=None,c=None):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l(v,x.inputs[i])
        return x.outputs[0]
    def set(s,**kw):
        for k,v in kw.items():
            k=k.replace('_',' ')
            inp=s.p.inputs[k]; inp.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and inp.type=='RGBA' else v
        return s
    def coord(s): return s.n('TexCoord').outputs['Object']
    def xyz(s,v=None):
        x=s.n('SeparateXYZ'); s.l(v or s.coord(),x.inputs[0]); return x.outputs[0],x.outputs[1],x.outputs[2]
    def comb(s,a,b,c=0):
        x=s.n('CombineXYZ')
        for i,v in enumerate((a,b,c)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: s.l(v,x.inputs[i])
        return x.outputs[0]
    def noise(s,vec,scale=1,detail=3,rough=.6):
        x=s.n('TexNoise'); s.l(vec,x.inputs['Vector']); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=detail; x.inputs['Roughness'].default_value=rough
        return x.outputs[0]
    def bump(s,h,dist=1,strength=1,normal=None):
        b=s.n('Bump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist; s.l(h,b.inputs['Height'])
        if normal: s.l(normal,b.inputs['Normal'])
        return b.outputs[0]
    def ramp(s,v,lo,hi):
        x=s.n('MapRange'); s.l(v,x.inputs[0]); x.inputs[3].default_value=lo; x.inputs[4].default_value=hi; return x.outputs[0]

def metal(name,col,rough=.2,brush=None,bs=.02,aniso=0,center=(0,0),rvar=.12):
    t=NT(name).set(Base_Color=col,Metallic=1.0,Roughness=rough)
    if brush:
        x,y,z=t.xyz()
        if brush=='circ':
            x=t.math('SUBTRACT',x,center[0]); y=t.math('SUBTRACT',y,center[1])
            r=t.math('SQRT',t.math('ADD',t.math('MULTIPLY',x,x),t.math('MULTIPLY',y,y))); a=t.math('ARCTAN2',y,x)
            v=t.comb(t.math('MULTIPLY',a,1.2),t.math('MULTIPLY',r,16),t.math('MULTIPLY',z,16))
        elif brush=='sun':
            x=t.math('SUBTRACT',x,center[0]); y=t.math('SUBTRACT',y,center[1]); a=t.math('ARCTAN2',y,x)
            v=t.comb(t.math('MULTIPLY',a,60),0,0)
        elif brush=='x': v=t.comb(t.math('MULTIPLY',x,.35),t.math('MULTIPLY',y,16),t.math('MULTIPLY',z,16))
        elif brush=='y': v=t.comb(t.math('MULTIPLY',x,16),t.math('MULTIPLY',y,.35),0)
        elif brush=='side':
            a=t.math('ARCTAN2',y,x); v=t.comb(t.math('MULTIPLY',a,6),t.math('MULTIPLY',z,18),0)
        n=t.noise(v,1,4,.65); t.l(t.bump(n,bs,1),t.p.inputs['Normal']); t.l(t.ramp(n,max(rough-rvar,.05),rough+rvar),t.p.inputs['Roughness'])
        if aniso and brush=='circ':
            tn=t.n('Tangent'); tn.direction_type='RADIAL'; tn.axis='Z'; t.l(tn.outputs[0],t.p.inputs['Tangent']); t.set(Anisotropic=aniso)
    return t.m

def paint(name,col,rough=.4,coat=0,metallic=0,spec=.5):
    t=NT(name).set(Base_Color=col,Roughness=rough,Metallic=metallic,Coat_Weight=coat); t.p.inputs['Coat Roughness'].default_value=.06
    return t.m

def geneva(name,col,angle=0,w=2.3,rough=.24,amp=.16):
    t=NT(name).set(Base_Color=col,Metallic=1.0,Roughness=rough); x,y,z=t.xyz()
    u=t.math('ADD',t.math('MULTIPLY',x,math.cos(angle)),t.math('MULTIPLY',y,math.sin(angle)))
    v=t.math('ADD',t.math('MULTIPLY',x,-math.sin(angle)),t.math('MULTIPLY',y,math.cos(angle)))
    f=t.math('FRACT',t.math('ADD',t.math('DIVIDE',u,w),100.25)); d=t.math('SUBTRACT',f,.35)
    h=t.math('MULTIPLY',t.math('MULTIPLY',d,d),amp*w)
    # arc-shaped tool marks inside each stripe
    arc=t.math('ADD',v,t.math('MULTIPLY',t.math('MULTIPLY',d,d),1.6)); n=t.noise(t.comb(t.math('MULTIPLY',arc,15),t.math('MULTIPLY',u,.6),0),1,3,.6)
    h2=t.math('ADD',h,t.math('MULTIPLY',n,.012)); t.l(t.bump(h2,1,1),t.p.inputs['Normal'])
    return t.m

def perlage(name,col,rough=.26):
    p=os.path.join(HERE,'tex/perlage.png')
    if not os.path.exists(p):
        import cv2
        S=2560; R=16.0; ppm=S/(2*R); im=np.full((S,S),.5,np.float32); rs=np.random.RandomState(4); st=.98; rr=.86
        prof=cv2.GaussianBlur(rs.rand(1,200).astype(np.float32),(0,0),1.1).ravel(); prof=(prof-prof.min())/(prof.max()-prof.min())
        rows=int(2*R/(st*.86))+2
        for j in range(rows):
            for i in range(int(2*R/st)+2):
                cx=(i*st+(j%2)*st/2)*ppm; cy=j*st*.86*ppm; x0,x1=int(cx-rr*ppm),int(cx+rr*ppm)+1; y0,y1=int(cy-rr*ppm),int(cy+rr*ppm)+1
                x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,S),min(y1,S)
                if x1<=x0 or y1<=y0: continue
                yy,xx=np.mgrid[y0:y1,x0:x1]; d=np.hypot(xx-cx,yy-cy)/(rr*ppm); m=d<1
                h=prof[np.clip((d*60).astype(int)+rs.randint(0,120),0,199)]*.55+.45*(1-d); im[y0:y1,x0:x1][m]=h[m]
        cv2.imwrite(p,(np.clip(im,0,1)*65535).astype(np.uint16))
    t=NT(name).set(Base_Color=col,Metallic=1.0,Roughness=rough); img=t.n('TexImage'); img.image=bpy.data.images.load(p,check_existing=True); img.image.colorspace_settings.name='Non-Color'
    x,y,z=t.xyz(); t.l(t.comb(t.math('ADD',t.math('DIVIDE',x,32),.5),t.math('ADD',t.math('DIVIDE',y,32),.5)),img.inputs[0])
    t.l(t.bump(img.outputs[0],.016,1),t.p.inputs['Normal']); return t.m

def glass(name,tint=(1,1,1),ior=1.62):
    t=NT(name); nt=t.t; nt.nodes.remove(t.p)
    g=t.n('BsdfGlass'); g.inputs['Color'].default_value=(*tint,1); g.inputs['Roughness'].default_value=0; g.inputs['IOR'].default_value=ior
    tr=t.n('BsdfTransparent'); tr.inputs[0].default_value=(.985,.99,.992,1); lp=t.n('LightPath'); mx=t.n('MixShader')
    f=t.math('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']); f=t.math('MAXIMUM',f,lp.outputs['Is Glossy Ray'])
    t.l(f,mx.inputs[0]); t.l(g.outputs[0],mx.inputs[1]); t.l(tr.outputs[0],mx.inputs[2]); t.l(mx.outputs[0],t.o.inputs[0]); return t.m
def thin_glass(name,refl=1.0,tint=(.985,.99,.992)):
    """clean product-shot sapphire: transparent + fresnel reflection, no refraction noise"""
    t=NT(name); t.t.nodes.remove(t.p); tr=t.n('BsdfTransparent'); tr.inputs[0].default_value=(*tint,1); gl=t.n('BsdfGlossy'); gl.inputs['Roughness'].default_value=.0; gl.inputs['Color'].default_value=(.96,.98,1,1)
    fr=t.n('Fresnel'); fr.inputs[0].default_value=1.5; rv=t.n('Value'); rv.name='REFL'; rv.outputs[0].default_value=refl; lp=t.n('LightPath'); mx=t.n('MixShader')
    geo=t.n('NewGeometry'); f=t.math('MULTIPLY',fr.outputs[0],rv.outputs[0]); f=t.math('MULTIPLY',f,lp.outputs['Is Camera Ray']); f=t.math('MULTIPLY',f,t.math('SUBTRACT',1,geo.outputs['Backfacing']))
    t.l(f,mx.inputs[0]); t.l(tr.outputs[0],mx.inputs[1]); t.l(gl.outputs[0],mx.inputs[2]); t.l(mx.outputs[0],t.o.inputs[0]); return t.m

def leather(name,col,rough=.54,scale=2.2,depth=.105,coat=.05):
    t=NT(name).set(Base_Color=col,Roughness=rough,Coat_Weight=coat); t.p.inputs['Coat Roughness'].default_value=.35; t.p.inputs['Specular IOR Level'].default_value=.32
    c=t.coord(); vo=t.n('TexVoronoi'); vo.feature='F1'; vo.inputs['Scale'].default_value=scale; vo.inputs['Randomness'].default_value=1
    wn=t.n('TexNoise'); wn.inputs['Scale'].default_value=.9; t.l(c,wn.inputs['Vector']); mv=t.n('VectorMath',operation='MULTIPLY_ADD'); t.l(wn.outputs[1],mv.inputs[0]); mv.inputs[1].default_value=(.8,.8,.8); t.l(c,mv.inputs[2]); t.l(mv.outputs[0],vo.inputs['Vector'])
    vo2=t.n('TexVoronoi'); vo2.feature='F1'; vo2.inputs['Scale'].default_value=scale*2.7; t.l(mv.outputs[0],vo2.inputs['Vector'])
    d=t.math('POWER',vo.outputs['Distance'],2.0); d2=t.math('POWER',vo2.outputs['Distance'],2.0); h=t.math('SUBTRACT',1,t.math('ADD',t.math('MULTIPLY',d,1.0),t.math('MULTIPLY',d2,.35)))
    fine=t.noise(c,14,3,.6); h=t.math('ADD',h,t.math('MULTIPLY',fine,.10)); t.l(t.bump(h,depth,1),t.p.inputs['Normal'])
    t.l(t.ramp(vo.outputs['Distance'],rough-.08,rough+.18),t.p.inputs['Roughness']); return t.m

VARIANTS={
 'steel': dict(case=(.80,.79,.775),dial=(.77,.765,.745),dial_metal=.68,track=(.84,.835,.815),ink=(.02,.02,.022),index=(.085,.083,.082),strap=(.012,.012,.013),lining=(.52,.41,.30),thread=(.13,.13,.128),accent=(.42,.012,.02),flange=(.80,.795,.77),fmark=(.03,.03,.03)),
 'graphite': dict(case=(.17,.168,.168),dial=(.055,.056,.06),dial_metal=.75,track=(.045,.046,.05),ink=(.82,.81,.78),index=(.88,.87,.85),strap=(.085,.083,.08),lining=(.10,.095,.09),thread=(.22,.215,.21),accent=(.55,.02,.025),flange=(.05,.05,.053),fmark=(.8,.79,.76)),
 'bordeaux': dict(case=(.80,.79,.775),dial=(.13,.006,.012),dial_metal=.7,track=(.10,.005,.010),ink=(.86,.82,.76),index=(.88,.86,.83),strap=(.052,.006,.009),lining=(.50,.39,.28),thread=(.13,.02,.025),accent=(.86,.82,.76),flange=(.09,.005,.01),fmark=(.85,.8,.74)),
}

def materials(v):
    V=VARIANTS[v]; c=V['case']; dark=v=='graphite'; M={}
    k=.05 if dark else 0
    M['brY']=metal('brY',c,.27+k,'y',.015,rvar=.10); M['brX']=metal('brX',c,.27+k,'x',.013,rvar=.10); M['brS']=metal('brS',c,.27+k,'side',.013,rvar=.10); M['brC']=metal('brC',c,.25+k,'circ',.008,aniso=.6,rvar=.07)
    M['pol']=metal('pol',tuple(min(1,x*1.08) for x in c),.10+k); M['sand']=metal('sand',tuple(x*.8 for x in c),.42)
    M['steel']=metal('steel',(.80,.79,.775),.07); M['steelbr']=metal('steelbr',(.80,.79,.775),.24,'circ',.007,rvar=.07)
    M['dialring']=paint('dialring',V['dial'],.30,metallic=V['dial_metal']); M['dialmat']=None
    t=NT('dialcenter').set(Base_Color=V['dial'],Roughness=.42,Metallic=V['dial_metal']*.8); t.l(t.bump(t.noise(t.coord(),26,2,.6),.012,1),t.p.inputs['Normal']); M['dialmat']=t.m
    M['track']=paint('track',V['track'],.48,metallic=.15); M['ink']=paint('ink',V['ink'],.45); M['flange']=paint('flange',V['flange'],.34,metallic=.35); M['fmark']=paint('fmark',V['fmark'],.4)
    M['index']=metal('index',V['index'],.10); M['accent']=paint('accent',V['accent'],.22,coat=.6); M['white']=paint('white',(.86,.86,.84),.5)
    M['hand2']=metal('hand2',tuple(min(1,x*1.5) for x in V['index']),.26)
    M['gold']=metal('gold',(.88,.62,.30),.20,'circ',.012); M['goldp']=metal('goldp',(.90,.64,.32),.10); M['rose']=metal('rose',(.86,.60,.36),.16)
    M['geneva']=geneva('geneva',(.76,.755,.745),rad(-18)); M['perl']=perlage('perl',(.70,.695,.68)); M['blue']=metal('blue',(.045,.13,.62),.16)
    M['ruby']=NT('ruby').set(Base_Color=(.62,.012,.06),Roughness=.06,Coat_Weight=1.0,Transmission_Weight=.35,Emission_Color=(.5,.0,.04),Emission_Strength=.10).m
    M['dark']=paint('dark',(.02,.02,.02),.5); M['sunray']=metal('sunray',(.80,.79,.775),.22,'sun',.02,center=(-7.4,4.6)); M['glass']=thin_glass('glass',.30); M['glassedge']=glass('glassedge',(.80,.90,.92),1.5)
    M['leather']=leather('leather',V['strap']); M['lining']=leather('lining',V['lining'],.62,2.6,.05,0); M['thread']=paint('thread',V['thread'],.7); M['edge']=paint('edge',tuple(x*.7 for x in V['strap']),.42,coat=.3)
    return M

# ------------------------------------------------------------------ parts
B=(0,-7.4); E=(6.6,-10.3); F=(9.4,-4.0); T=(8.7,3.6); BAR=(-6.9,4.5); CW=(1.55,9.35)

def screw(name,x,y,ztop,r,mat,g,slot=0,th=.55,shank=1.8,cs=True):
    head=circ(0,0,r,24); s=aff.rotate(box(-r*2,-r*.13,r*2,r*.13),slot,origin=(0,0)); mt=Matrix.Translation((x,y,0))
    plate(name+'t',head.difference(s),ztop-r*.34,ztop,r*.09,mat,g,mtx=mt); plate(name+'b',circ(0,0,r,24),ztop-th,ztop-r*.33,.02,mat,g,mtx=mt)
    lathe(name+'s',[(0,ztop-th),(r*.55,ztop-th),(r*.55,ztop-th-shank),(r*.4,ztop-th-shank-.1),(0,ztop-th-shank-.1)],mat,g,24,False,mtx=mt)
def gear(name,c,r,teeth,z0,z1,mat,g,spokes=4,hub=.9,rim=.55,depth=None,rot=0,pinion=None,M=None,sw=.42,club=False):
    d=depth or 2.1*r/teeth*1.1; pts=[]
    for i in range(teeth):
        a=2*pi*i/teeth; p=2*pi/teeth
        if club: prof=[(0,r-d),(.18,r-d*.95),(.46,r),(.60,r-.02),(.62,r-d*.45),(.70,r-d)]
        else: prof=[(0,r-d),(.20,r-d),(.34,r-d*.35),(.43,r),(.57,r),(.66,r-d*.35),(.80,r-d)]
        pts+=[(q*math.cos(a+f*p),q*math.sin(a+f*p)) for f,q in prof]
    P=Polygon(pts).buffer(0); ri=r-d-rim
    if spokes and ri>hub+.3:
        hole=circ(0,0,ri).difference(circ(0,0,hub))
        for i in range(spokes): hole=hole.difference(aff.rotate(box(0,-sw/2,r,sw/2),360*i/spokes,origin=(0,0)))
        hole=hole.buffer(-.12).buffer(.12); P=P.difference(hole)
    P=P.difference(circ(0,0,.16,8)); mt=Matrix.Translation((c[0],c[1],0))@Matrix.Rotation(rot,4,'Z')
    ob=plate(name,P,z0,z1,.035,mat,g,bres=1)
    ob.location=(c[0],c[1],0); ob.rotation_euler=(0,0,rot)
    if pinion:
        n,pr,pz0,pz1=pinion; pp=[]
        for i in range(n):
            a=2*pi*i/n; p=2*pi/n; pp+=[(q*math.cos(a+f*p),q*math.sin(a+f*p)) for f,q in[(0,pr*.68),(.25,pr*.72),(.36,pr),(.64,pr),(.75,pr*.72)]]
        po=plate(name+'_p',Polygon(pp).buffer(0),pz0,pz1,.02,M['steel'],g,bres=1); po.parent=ob; po.location=(0,0,0)
        ax=lathe(name+'_ax',[(0,pz0-.5),(.12,pz0-.5),(.2,pz0-.1),(.2,pz1+.1),(.12,pz1+.5),(0,pz1+.5)],M['steel'],g,16,False); ax.parent=ob
    return ob
def jewel(name,x,y,z,M,g,r=.62,chaton=True):
    mt=Matrix.Translation((x,y,z))
    lathe(name,[(.10,-.12),(.16,-.02),(r*.55,.03),(r*.9,.05),(r,.0),(r,-.4),(.10,-.4)],M['ruby'],g,40,True,mtx=mt)
    if chaton: lathe(name+'c',[(r,.02),(r+.06,.07),(r+.26,.07),(r+.31,.02),(r+.31,-.4),(r,-.4)],M['goldp'],g,48,True,mtx=mt)
def triple(name,x,y,h,mat,g,z,dz,w=None,gap=None,slant=11,rot=0,roof=False):
    w=w or h*.15; gap=gap or h*.32; ps=[]
    for i in(-1,0,1):
        p=Polygon([(-w*.5,h/2),(w*.5,h/2),(w*.28,-h/2),(-w*.28,-h/2)]); p=aff.skew(p,xs=slant,origin=(0,0)); ps.append(aff.translate(p,i*gap,0))
    P=aff.translate(aff.rotate(unary_union(ps),rot,origin=(0,0)),x,y); return plate(name,P,z,z+dz,min(dz*.45,w*.22),mat,g,bres=2)

def baton(name,r0,r1,w,h,ang,mat,g,z=0):
    """applied index with a polished roof"""
    l=r1-r0; V=[(-w/2,r0,0),(w/2,r0,0),(w/2,r1,0),(-w/2,r1,0),(-w/2,r0,h*.55),(w/2,r0,h*.55),(w/2,r1,h*.55),(-w/2,r1,h*.55),(0,r0+w*.42,h),(0,r1-w*.42,h)]
    Fc=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,8),(5,6,9,8),(6,7,9),(7,4,8,9),(3,2,1,0)]
    R=Matrix.Rotation(-ang,4,'Z'); V=[tuple(R@Vector((x,y,zz+z))) for x,y,zz in V]; return mesh_obj(name,V,Fc,mat,g,20,bevel=.025,seg=1)
def hand(name,prof,h,z,mats,g,hubr,hubh,th=.16):
    """prof: [(y,halfwidth)]; roof cross-section, one side brushed, one polished"""
    V=[];Fc=[];M=[]; wm=max(w for _,w in prof)
    for y,w in prof: V+=[(-w,y,0),(-w,y,th),(0,y,th+h*min(1,w/wm*1.1)),(w,y,th),(w,y,0)]
    n=len(prof)
    for i in range(n-1):
        a,b=i*5,(i+1)*5
        for k in range(5):
            l=(k+1)%5; Fc.append((a+k,a+l,b+l,b+k)); M.append(0 if k!=2 else 1)
    Fc+=[(4,3,2,1,0),tuple(range((n-1)*5,(n-1)*5+5))]; M+=[0,0]
    ob=mesh_obj(name,V,Fc,None,g,18,fmat=M,mats=mats); lathe(name+'hub',[(.0,0),(hubr,0),(hubr,hubh*.8),(hubr-.12,hubh),(0,hubh)],mats[0],g,48,False).parent=ob
    ob.location=(0,0,z); return ob

def build(v='steel',time=(10,8,37)):
    GROUPS.clear(); random.seed(3); M=materials(v); N=720
    # ---- case middle
    a=21.0; n=2.75; th=np.linspace(0,2*pi,720,endpoint=False)
    cush=Polygon([(a*np.sign(np.cos(t))*abs(np.cos(t))**(2/n),a*np.sign(np.sin(t))*abs(np.sin(t))**(2/n)) for t in th])
    lug=Polygon([(-15.4,10),(15.4,10),(12.6,24.2),(-12.6,24.2)]); lugs=unary_union([lug,aff.scale(lug,1,-1,origin=(0,0))])
    out=unary_union([cush,lugs]); out=out.buffer(14,quad_segs=48).buffer(-14,quad_segs=48).buffer(-1.1,quad_segs=24).buffer(1.1,quad_segs=24)
    R0=polar_radius(out,N); Ri=polar_radius(out.buffer(-1.25,quad_segs=24),N); Rb=polar_radius(out.buffer(-.7,quad_segs=24),N)
    drop=lambda y:.044*max(0,abs(y)-12.6)**2
    ztop=lambda x,y:1.0-drop(y); zch=lambda x,y:-.35-drop(y)*.98; zb1=lambda x,y:-7.6-.010*max(0,abs(y)-12)**2; zb0=lambda x,y:-8.3-.010*max(0,abs(y)-12)**2
    st=[(16.15,-6.6),(16.15,.6),(16.4,1.0)]
    for f in (.0,.12,.25,.4,.55,.7,.85,1.0): st.append((18.2+(Ri-18.2)*f,ztop))
    st+=[(R0,zch),(R0,zb1),(Rb,zb0)]
    for f in (.75,.5,.25): st.append((17.5+(Rb-17.5)*f,zb0))
    st+=[(17.5,-8.3),(15.2,-8.3),(15.2,-6.6)]
    sm=[2,2,0]+[0]*7+[1,3,1]+[3]*3+[3,2,2]+[2]
    loft('case',st,'case',[M['brY'],M['pol'],M['sand'],M['brS']],sm[:len(st)],N,bevel=.05)
    lathe('caseback',[(13.9,-8.2),(14.1,-9.0),(17.0,-9.0),(17.6,-8.4),(17.6,-8.2)],M['brC'],'case',256); lathe('backglass',[(0,-8.75),(13.9,-8.75),(13.9,-8.35),(0,-8.35)],M['glass'],'case',128,False)
    # crown
    tox=Matrix.Rotation(pi/2,4,'Y'); fl=[]
    for i in range(36*4):
        t=2*pi*i/(36*4); r=3.35+(.0 if i%4 in(0,1) else -.24); fl.append((r*math.cos(t),r*math.sin(t)))
    CZ=-3.4; mt=Matrix.Translation((0,0,CZ))@tox
    plate('crown',Polygon(fl).buffer(.03),21.9,25.0,.28,M['pol'],'case',mtx=mt,bres=3); lathe('crowncap',[(0,25.42),(1.6,25.38),(2.5,25.2),(2.75,24.9),(0,24.9)],M['brC'],'case',96,False,mtx=mt)
    lathe('crowntube',[(0,20.0),(2.3,20.0),(2.3,21.95),(0,21.95)],M['pol'],'case',64,False,mtx=mt)
    tr=triple('crownmark',0,0,1.9,M['dark'],'case',25.36,.06); tr.data.transform(mt@Matrix.Rotation(pi/2,4,'Z'))
    strap(M)
    # ---- bezel: twelve facets, round opening
    def dod(ap,soft): 
        R=ap/math.cos(rad(15)); p=Polygon([(R*math.cos(rad(15+30*i)),R*math.sin(rad(15+30*i))) for i in range(12)]); return polar_radius(p.buffer(-soft,quad_segs=16).buffer(soft,quad_segs=16),N)
    o0=dod(20.15,.5); o1=dod(19.1,.4)
    loft('bezel',[(16.75,.9),(16.75,2.95),(16.98,3.18),(o1,2.98),(o0,1.9),(o0,1.06),(16.75,.9)][:-1],'bezel',[M['brC'],M['pol'],M['brS']],[1,1,0,1,2,1],N,bevel=.05)
    for i in range(6):
        an=rad(45+60*i); x,y=18.12*math.cos(an),18.12*math.sin(an); screw(f'bs{i}',x,y,3.22,.92,M['pol'],'screws',slot=math.degrees(an)+90,th=.8,shank=2.6)
        lathe(f'cs{i}',[(.94,3.15),(1.12,3.17),(1.12,3.0),(.94,3.0)],M['pol'],'bezel',40,mtx=Matrix.Translation((x,y,0)))
    # ---- crystal
    lathe('crystal',[(0,4.05),(6,4.0),(11,3.88),(16.0,3.56)],M['glass'],'crystal',256,False); lathe('crystal_b',[(0,2.45),(6,2.42),(11,2.32),(16.0,2.02)],M['glass'],'crystal',256,False)
    lathe('crystal_e',[(16.0,3.56),(16.12,3.5),(16.6,3.02),(16.6,1.95),(16.4,1.85),(16.0,2.02)],M['glassedge'],'crystal',256,True)
    # ---- flange
    lathe('flange',[(15.05,.12),(15.05,.3),(16.35,1.72),(16.62,1.75),(16.62,.12)],M['flange'],'flange',256,angle=25); Vq=[];Fq=[]
    for i in range(60):
        an=-2*pi*i/60; big=i%5==0; w=.17 if big else .075; u0,u1=(.12,.9) if big else (.42,.9)
        for (u,s) in((u0,-1),(u0,1),(u1,1),(u1,-1)):
            r=15.05+1.3*u; z=.3+1.42*u+.012; x,y=s*w,r; Vq.append((x*math.cos(an)-y*math.sin(an),x*math.sin(an)+y*math.cos(an),z))
        Fq.append(tuple(range(4*i,4*i+4)))
    mesh_obj('fmarks',Vq,Fq,M['fmark'],'flange')
    # ---- dial
    ap=circ(*B,4.75,64); disc=circ(0,0,8.7,96)
    plate('dialcenter',disc.difference(ap).difference(circ(0,0,.75)),-.5,0,.02,M['dialmat'],'dial')
    plate('dialtrack',circ(0,0,16.3,128).difference(circ(0,0,13.35,128)).difference(ap),-.5,.02,.02,M['track'],'dial')
    NP=720; V=[];Fc=[]; rs=np.linspace(8.72,13.33,10); apb=ap.buffer(.02)
    for i in range(NP):
        t=2*pi*i/NP; f=(i%12)/12; tri=1-abs(2*f-1)
        for r in rs: V.append((r*math.sin(t),r*math.cos(t),-.02-.155*(r/13)*(1-tri)))
    for i in range(NP):
        for k in range(9):
            j=(i+1)%NP; q=[i*10+k,j*10+k,j*10+k+1,i*10+k+1]; c=np.mean([V[w] for w in q],axis=0)
            if not apb.contains(Point(c[0],c[1])): Fc.append(tuple(q))
    mesh_obj('pleats',V,Fc,M['dialring'],'dial',4)
    for rr in(8.71,13.34): plate(f'dring{rr}',circ(0,0,rr+.055,160).difference(circ(0,0,rr-.055,160)).difference(ap.buffer(.2)),-.1,.035,.02,M['index'],'dial',bres=1,simp=.001)
    lathe('apring',[(4.62,-.55),(4.62,-.12),(4.86,.14),(5.12,.14),(5.18,.0),(5.18,-.55)],M['index'],'dial',192,mtx=Matrix.Translation((*B,0)))
    for h in range(12):
        if h in(0,6): continue
        baton(f'ix{h}',9.75,13.0,.78,.55,2*pi*h/12,M['index'],'dial',.0)
    triple('ix12',0,11.4,3.5,M['index'],'dial',0,.5,w=.74,gap=1.12)
    mk=[]
    for i in range(60):
        big=i%5==0; mk.append(aff.rotate(box(-.085 if big else -.04,13.85,.085 if big else .04,14.95 if big else 14.6),-6*i,origin=(0,0)))
    plate('minutes',unary_union(mk),.015,.035,.004,M['ink'],'dial',bres=0); text('logo','TIERCE',1.72,(0,5.75,.004),M['ink'],'dial',track=1.32)
    # ---- hands
    hh,mm,ss=time; HM=[M['index'],M['hand2']]
    H=hand('hour',[(-2.4,.34),(0,.62),(7.0,.80),(8.9,.05)],.26,.55,HM,'hour',1.15,.42); H.rotation_euler=(0,0,-2*pi*((hh%12)+mm/60)/12)
    Mi=hand('minute',[(-2.8,.30),(0,.52),(11.2,.62),(13.6,.04)],.24,1.02,HM,'minute',.95,.40); Mi.rotation_euler=(0,0,-2*pi*(mm+ss/60)/60)
    Se=hand('second',[(-4.6,.24),(-3.0,.20),(0,.15),(14.4,.045)],.05,1.46,[M['accent'],M['accent']],'second',.62,.30,th=.09); Se.rotation_euler=(0,0,-2*pi*ss/60)
    lathe('sring',[(.42,-.02),(.42,.13),(.78,.13),(.78,-.02)],M['accent'],'second',40,mtx=Matrix.Translation((0,-4.9,0))).parent=Se
    # ---- movement holder
    lathe('holder',[(15.35,-1.0),(15.35,-.72),(16.0,-.72),(16.0,-5.6),(15.5,-5.6),(15.5,-1.0)],M['pol'],'holder',256)
    movement(M)
    return M

def movement(M):
    disc=circ(0,0,15.1,128); BO=circ(*B,5.7,64)
    CP=smooth([(6.6,17),(5.2,12.6),(5.6,8.2),(4.4,3.9),(.6,.9),(-3.6,-1.6),(-9.5,-1.7),(-17,-2.6)]); cut=LineString(CP).buffer(.27,quad_segs=16)
    base=Polygon(CP+[(-17,17)])
    barrel_b=disc.intersection(base).difference(cut).difference(BO)
    lowleft=Polygon([(-16,-1.8),(-3.0,-.8),(-3,-8),(-1,-16),(-16,-16)])
    train_b=disc.difference(base).difference(cut).difference(BO).difference(lowleft)
    soft=lambda p,r=.5:p.buffer(-r,quad_segs=12).buffer(r,quad_segs=12)
    wins=[]
    for (c,r0,r1,bars) in((F,1.25,2.95,(20,140,260)),(T,1.3,3.1,(75,195,315))):
        w=circ(*c,r1,40).difference(circ(*c,r0,40))
        for an in bars: w=w.difference(aff.translate(aff.rotate(box(0,-.55,6,.55),an,origin=(0,0)),*c))
        wins.append(soft(w,.18))
    train_b=train_b.difference(unary_union(wins)); sink=circ(*BAR,5.05,64); barrel_b=soft(barrel_b)
    train_b=soft(train_b,.35)
    plate('barrel_bridge',barrel_b,-2.3,-1.25,.13,M['geneva'],'bridges',bres=3); plate('train_bridge',train_b,-2.3,-1.25,.13,M['geneva'],'bridges',bres=3)
    for i,(x,y,s) in enumerate([(-12.6,-3.4,1),(-3.0,13.0,40),(-13.0,5.9,80),(12.7,7.0,15),(13.6,-2.2,60),(3.3,-13.6,110),(6.8,12.0,20)]):
        if circ(x,y,.9).within(unary_union([barrel_b,train_b])): screw(f'ms{i}',x,y,-.98,.95,M['blue'],'bridges',slot=s*3,shank=2.2)
    for i,(c) in enumerate((F,T,(10.3,-9.0))): jewel(f'jb{i}',c[0],c[1],-1.24,M,'bridges')
    jewel('jbE',E[0],E[1],-1.24,M,'bridges',r=.5)
    g=text('eng','TIERCE  T.216',1.02,(10.0,8.6,-1.248),M['dark'],'bridges',track=1.12,rot=rad(-52),h=.008)
    text('eng2','31 RUBIS',.8,(-9.6,11.0,-1.248),M['dark'],'bridges',track=1.1,rot=rad(41),h=.008)
    # ratchet, crown wheel, click
    gear('ratchet',BAR,4.75,56,-1.2,-.78,M['sunray'],'winding',spokes=0); screw('rs',*BAR,-.42,1.75,M['blue'],'winding',slot=25,th=.5)
    gear('crownwheel',CW,3.35,40,-1.2,-.80,M['steelbr'],'winding',spokes=0); screw('cs',*CW,-.5,1.25,M['blue'],'winding',slot=100,th=.4)
    lathe('rring',[(3.0,-.79),(3.05,-.74),(3.25,-.74),(3.3,-.79)],M['steel'],'winding',96,mtx=Matrix.Translation((*BAR,0)))
    clk=unary_union([bar(-1.7,13.1,-3.4,9.4,.55),circ(-1.7,13.1,.7)]).buffer(.15).buffer(-.15); plate('click',clk,-1.2,-.85,.05,M['steel'],'winding'); 
    # balance cock
    ck=unary_union([circ(*B,1.75),circ(-10.4,-9.6,2.1),Polygon([(-10.9,-7.55),(-6.5,-7.4),(-1.0,-6.0),(-.6,-8.8),(-5.5,-10.0),(-9.7,-11.6)])]).buffer(3,quad_segs=24).buffer(-3,quad_segs=24).intersection(circ(0,0,14.9)).buffer(-1.0,quad_segs=24).buffer(1.0,quad_segs=24)
    plate('cock',ck,-1.55,-.72,.12,M['brX'],'cock',bres=3); screw('cks',-10.6,-9.7,-.42,1.0,M['blue'],'cock',slot=60,shank=3.6); jewel('jB',*B,-.71,M,'cock',r=.72)
    triple('cockmark',-5.6,-8.4,1.5,M['dark'],'cock',-.725,.012,rot=-6)
    plate('regul',unary_union([sector(1.75,2.15,40,200),bar(1.5,1.3,2.7,2.5,.28)]),-.95,-.78,.03,M['steel'],'cock',mtx=Matrix.Translation((*B,0)))
    # balance (own object: rotates)
    rimP=circ(0,0,4.32,64).difference(circ(0,0,3.82,64)); arms=unary_union([aff.rotate(box(-.26,0,.26,4.0),120*i,origin=(0,0)) for i in range(3)]+[circ(0,0,.75)]).buffer(.35).buffer(-.35)
    bal=plate('balance',unary_union([rimP,arms]).difference(circ(0,0,.14)),-2.75,-1.95,.05,M['goldp'],'balance'); bal.location=(*B,0)
    for i in range(12):
        an=2*pi*(i+.5)/12; x=lathe(f'bw{i}',[(0,0),(.24,0),(.24,.42),(.16,.48),(0,.48)],M['goldp'],'balance',20,False,mtx=Matrix.Rotation(an,4,'Z')@Matrix.Translation((4.28,0,-2.35))@Matrix.Rotation(pi/2,4,'Y')); x.parent=bal
    Vh=[];Fh=[];K=1500; turns=11
    for i in range(K+1):
        f=i/K; t=2*pi*turns*f; r=.72+2.35*f
        for (dr,dz) in((-.028,0),(.028,0),(.028,.17),(-.028,.17)): Vh.append(((r+dr)*math.cos(t),(r+dr)*math.sin(t),-1.86+dz))
    for i in range(K):
        a,b=i*4,(i+1)*4; Fh+=[(a+k,a+(k+1)%4,b+(k+1)%4,b+k) for k in range(4)]
    hs=mesh_obj('hairspring',Vh,Fh,M['blue'],'balance',40); hs.location=(*B,0); hs['spring']=1
    ax=lathe('bstaff',[(0,-3.6),(.12,-3.6),(.28,-3.2),(.28,-2.9),(.85,-2.9),(.85,-2.75),(.4,-2.7),(.4,-1.7),(.14,-1.4),(.14,-.9),(0,-.9)],M['steel'],'balance',32,False); ax.parent=bal
    # train
    gear('center',(0,0),4.7,70,-3.15,-2.85,M['gold'],'train',spokes=5,hub=1.0,M=M,pinion=(12,.9,-3.9,-3.1)); gear('third',T,3.75,60,-3.75,-3.45,M['gold'],'train',spokes=5,hub=.9,M=M,pinion=(10,.7,-3.4,-2.5),rot=.3)
    gear('fourth',F,3.45,54,-2.95,-2.65,M['gold'],'train',spokes=5,hub=.85,M=M,pinion=(8,.62,-3.9,-3.0),rot=.1); gear('escape',E,2.45,15,-3.7,-3.45,M['steel'],'train',spokes=4,hub=.6,rim=.3,depth=.7,club=True,M=M,pinion=(7,.5,-3.3,-2.4),sw=.3)
    br=gear('barrel',BAR,6.0,84,-3.1,-2.75,M['gold'],'train',spokes=0); lathe('drum',[(0,-2.62),(4.9,-2.62),(5.2,-2.72),(5.2,-4.5),(0,-4.5)],M['gold'],'train',160,False).parent=br
    lathe('arbor',[(0,-2.2),(1.0,-2.2),(1.0,-2.7),(0,-2.7)],M['steel'],'train',48,False).parent=br
    pl=unary_union([bar(1.0,-9.2,4.4,-8.9,.42),bar(3.3,-7.6,4.2,-10.6,.5),circ(3.5,-9.0,.6),bar(4.1,-10.5,4.9,-10.9,.4),bar(3.2,-7.8,4.2,-7.4,.4)]).buffer(.15).buffer(-.15); plate('pallet',pl,-3.72,-3.45,.04,M['steel'],'plate')
    # main plate
    low=circ(0,0,15.2,128); holes=unary_union([circ(x,y,.45,10) for x,y in((-13,-6.6),(12.6,8.0),(2.6,13.8),(-6.0,-12.6))]); plate('mainplate',low.difference(holes),-5.65,-4.95,.10,M['perl'],'plate')
    up=low.difference(unary_union([circ(*BAR,6.35,64),circ(*B,5.0,64),circ(*T,4.0,48),circ(*F,3.7,48),circ(*E,2.8,48),circ(0,0,5.0,64)])); plate('mainplate_up',soft(up,.3),-4.97,-4.05,.10,M['perl'],'plate')
    for i,(x,y) in enumerate((F,T,E,(0,0),(3.5,-9.0))): jewel(f'jp{i}',x,y,-4.93,M,'plate',r=.55)
    jewel('jpB',*B,-4.93,M,'plate',r=.7)
    # rotor
    w=unary_union([sector(12.2,14.7,-180,0,120),sector(3.2,12.6,-180,0,120).difference(unary_union([sector(4.6,11.3,a0,a1,40).buffer(-.25).buffer(.25) for a0,a1 in((-172,-128),(-122,-94),(-86,-58),(-52,-8))])),circ(0,0,3.6)])
    rt=plate('rotor',w.difference(circ(0,0,1.0)),-6.95,-6.35,.10,M['steelbr'],'rotor',bres=3); plate('rotor_rim',sector(12.0,14.75,-179.5,-.5,160),-7.4,-6.2,.16,M['gold'],'rotor',bres=3).parent=rt
    lathe('rot_b',[(1.0,-6.3),(2.6,-6.3),(2.6,-6.2),(1.0,-6.2)],M['steel'],'rotor',64).parent=rt; screw('rot_s',0,0,-6.0,1.3,M['blue'],'rotor',slot=30)
    for i in range(9):
        t=2*pi*i/9; o=lathe(f'ball{i}',[(.42*math.sin(k*pi/8),.42*math.cos(k*pi/8)) for k in range(9)],M['steel'],'rotor',16,False,mtx=Matrix.Translation((3.05*math.cos(t),3.05*math.sin(t),-6.3))); o.parent=rt
    t3=triple('rotmark',0,0,1.5,M['dark'],'rotor',-6.215,.03); t3.data.transform(Matrix.Translation((0,-13.4,0))); t3.parent=rt; rt.rotation_euler=(0,0,rad(24))

def strap(M):
    from mathutils.geometry import interpolate_bezier as bz
    def path(pts,n=60):
        out=[]
        for (p0,h0,h1,p1) in pts: out+=[tuple(q) for q in bz(Vector(p0),Vector(h0),Vector(h1),Vector(p1),n)][:-1]
        return out+[pts[-1][3]]
    up=path([((22.6,-5.9),(26.6,-6.6),(30.6,-13.0),(31.2,-24.0)),((31.2,-24.0),(31.9,-39),(24,-49.2),(10,-52.2)),((10,-52.2),(4,-53.4),(-2,-53.6),(-9,-52.4))])
    lo=path([((-22.6,-5.9),(-26.6,-6.6),(-30.6,-13.0),(-31.2,-24.0)),((-31.2,-24.0),(-31.9,-40),(-25,-51.6),(-10,-55.0)),((-10,-55.0),(-3,-56.4),(5,-56.6),(17,-53.6))])
    def piece(name,P,sgn,taper_end,w0=22.6,w1=18.4,t0=3.5,t1=2.0,tip=False):
        P=np.array(P); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; nrm=np.stack([-d[:,1],d[:,0]],1)*-sgn  # outward
        s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); L=s[-1]; f=s/L
        w=w0+(w1-w0)*np.clip(f/.75,0,1); t=t0+(t1-t0)*np.clip(f/.45,0,1)**.7
        if tip: w=np.where(s>L-7,np.sqrt(np.clip(1-((s-(L-7))/7.05)**2,.0015,1))*w1,w)
        V=[];Fo=[];M2=[]; K=28
        for i in range(len(P)):
            hw=w[i]/2; T=t[i]
            for k in range(K):   # outer surface, slightly padded
                u=-1+2*k/(K-1); pad=T*.5+ .5*(t[i]-t1)/(t0-t1)*(1-u*u)**1.0*.9; edge=min(1,(1-abs(u))*hw/.7); o=pad*(.55+.45*math.sqrt(max(0,1-(1-edge)**2)))
                V.append((u*hw,P[i,0]+nrm[i,0]*o,P[i,1]+nrm[i,1]*o))
            for k in range(K):
                u=1-2*k/(K-1); edge=min(1,(1-abs(u))*hw/.5); o=-T*.5*(.55+.45*math.sqrt(max(0,1-(1-edge)**2)))
                V.append((u*hw*.985,P[i,0]+nrm[i,0]*o,P[i,1]+nrm[i,1]*o))
        n=2*K
        for i in range(len(P)-1):
            for k in range(n):
                l=(k+1)%n; Fo.append((i*n+k,i*n+l,(i+1)*n+l,(i+1)*n+k)); M2.append(0 if 1<=k<K-2 else (1 if K<=k<n-1 else 2))
        Fo+=[tuple(range(n)),tuple((len(P)-1)*n+k for k in range(n))[::-1]]; M2+=[2,2]
        mesh_obj(name,V,Fo,None,'case',50,fmat=M2,mats=[M['leather'],M['lining'],M['edge']])
        # stitching
        Vs=[];Fs=[]; pitch=3.0; ln=2.1; q=[]
        for side in(-1,1):
            x=4.5
            while x<L-(8 if tip else 9): q.append((x,side)); x+=pitch
        def at(x,side,o):
            i=np.interp(x,s,np.arange(len(s))); p=np.array([np.interp(x,s,P[:,0]),np.interp(x,s,P[:,1])]); nn=np.array([np.interp(x,s,nrm[:,0]),np.interp(x,s,nrm[:,1])]); hw=np.interp(x,s,w)/2-1.7; tt=np.interp(x,s,t); u=hw/(hw+1.7)
            pad=tt*.5+.45*(tt-t1)/(t0-t1)*(1-u*u); p=p+nn*(pad+o); return Vector((side*hw,p[0],p[1])),Vector((0,nn[0],nn[1]))
        def inn(x,side):
            p=np.array([np.interp(x,s,P[:,0]),np.interp(x,s,P[:,1])]); nn=np.array([np.interp(x,s,nrm[:,0]),np.interp(x,s,nrm[:,1])]); hw=np.interp(x,s,w)/2-1.7; tt=np.interp(x,s,t); p=p-nn*(tt*.5); return Vector((side*hw,p[0],p[1])),Vector((0,-nn[0],-nn[1]))
        for x,side in q:
            for fn in((lambda xx:at(xx,side,0)),(lambda xx:inn(xx,side))):
                rows=[]
                for j in range(7):
                    g=j/6; c,nv=fn(x+ln*g); rr=.20*math.sqrt(max(.04,1-(2*g-1)**4)); c=c-nv*(.10*(2*g-1)**4)
                    rows.append([c+Vector((1,0,0))*rr*math.cos(a)+nv*rr*.8*math.sin(a) for a in np.linspace(0,2*pi,8,endpoint=False)])
                b0=len(Vs); Vs+= [tuple(v) for r in rows for v in r]
                for j in range(6):
                    for k in range(8): l=(k+1)%8; Fs.append((b0+j*8+k,b0+j*8+l,b0+(j+1)*8+l,b0+(j+1)*8+k))
        mesh_obj(name+'_st',Vs,Fs,M['thread'],'case',60)
        return P,nrm,s,w
    piece('strapU',up,-1,False); P,nrm,s,w=piece('strapL',lo,1,True,tip=True)
    # keepers
    def loopband(name,yc,zc,ang,width,hw,hh,mat,th=1.0):
        o=box(-hw,-hh,hw,hh).buffer(.9,quad_segs=8); i=box(-hw+th*.0,-hh,hw,hh).buffer(.9-th*.95 if th<.9 else .02); ring=o.difference(box(-hw+.1,-hh+.1,hw-.1,hh-.1).buffer(.15))
        mt=Matrix.Translation((0,yc,zc))@Matrix.Rotation(ang,4,'X')@Matrix.Rotation(pi/2,4,'X'); plate(name,ring,-width/2,width/2,.25,mat,'case',mtx=mt)
    loopband('keep1',2.6,-55.2,rad(0),4.6,10.0,2.6,M['leather']); loopband('keep2',12.6,-53.3,rad(-13),4.2,10.0,2.6,M['leather'])
    # buckle
    bk=box(-11.6,-4.2,11.6,4.2).buffer(1.0).difference(box(-9.7,-2.9,9.7,2.9).buffer(.4)); mt=Matrix.Translation((0,-8.6,-54.6))@Matrix.Rotation(rad(6),4,'X'); plate('buckle',bk,-1.0,1.0,.45,M['pol'],'case',mtx=mt,bres=3)
    plate('tongue',box(-1.0,-6.2,1.0,4.6).buffer(.2),-.45,.45,.3,M['pol'],'case',mtx=Matrix.Translation((0,-8.0,-57.2))@Matrix.Rotation(rad(6),4,'X'))
