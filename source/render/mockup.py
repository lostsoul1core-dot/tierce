"""device mockups for the portfolio.  python3 mockup.py laptop|phones shot.png [shot2.png shot3.png] out.png [scale=1] [spp=64]
Bodies are rendered in the studio of the watch, screenshots are warped onto the screens afterwards, so the text stays sharp."""
from studio import *
import cv2
from shapely.geometry import box
A=[a for a in sys.argv[1:] if '=' not in a]; K=dict(a.split('=') for a in sys.argv[1:] if '=' in a); SCL=float(K.get('scale',1)); SPP=int(K.get('spp',64))
PAPER=np.array((0xF3,0xF1,0xEC)[::-1],np.float32)/255
def rr(w,h,r,cx=0,cy=0): return box(cx-w/2+r,cy-h/2+r,cx+w/2-r,cy+h/2-r).buffer(r,quad_segs=24)
def screen_mat(name,img):
    N=NT(name); N.t.nodes.remove(N.p); em=N.n('Emission'); t=N.n('TexImage'); t.image=bpy.data.images.load(img); tc=N.n('TexCoord'); N.l(tc.outputs['UV'],t.inputs[0]); N.l(t.outputs[0],em.inputs[0]); em.inputs[1].default_value=.55; N.l(em.outputs[0],N.o.inputs[0]); return N.m
def quad(name,w,h,z,cx,cy,m,g):
    me=bpy.data.meshes.new(name); me.from_pydata([(cx-w/2,cy-h/2,z),(cx+w/2,cy-h/2,z),(cx+w/2,cy+h/2,z),(cx-w/2,cy+h/2,z)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); 
    for l,c in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): l.uv=c
    me.materials.append(m); ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); ob.parent=GROUPS[g]; ob.visible_camera=False; return ob
def empty(g): group(g); GROUPS[g].parent=ROOT; return GROUPS[g]
def laptop(img,U=.25):
    al=metal('alu',(.42,.42,.43),.34); al2=metal('alu2',(.36,.36,.37),.30); blk=paint('blk',(.008,.008,.009),.12,coat=.6); key=paint('key',(.013,.013,.014),.5); well=paint('well',(.03,.03,.032),.6); pad=metal('pad',(.40,.40,.41),.42)
    b=empty('base'); W,D,T=304,212,10.5
    plate('body',rr(W,D,11),-T,0,1.6,al,'base',bres=4); plate('well',rr(272,104,3),-.35,.06,.1,well,'base'); plate('padp',rr(124,78,5),-.3,.10,.12,pad,'base'); 
    bpy.data.objects['well'].location=(0,34,0); bpy.data.objects['padp'].location=(0,-62,0)
    y=34+104/2-7
    for r,(n,hh) in enumerate(((14,8),(14,16.4),(14,16.4),(13,16.4),(12,16.4),(10,16.4))):
        wt=[1]*n
        if r==1: wt[-1]=1.6
        if r==2: wt[0]=1.6
        if r==3: wt[0]=1.85; wt[-1]=1.85
        if r==4: wt[0]=2.4; wt[-1]=2.4
        if r==5: wt[3]=1.25; wt[4]=5.2; wt[5]=1.25
        s=(268-1.8*(n-1))/sum(wt); x=-134; y-=hh/2 if r==0 else 0
        for i,w in enumerate(wt): o=plate(f'k{r}_{i}',rr(w*s,hh-1.8,1.6),0,1.0,.22,key,'base',bres=1); bpy.data.objects[f'k{r}_{i}'].location=(x+w*s/2,y,0); x+=w*s+1.8
        y-=(hh/2+16.4/2) if r==0 else 16.4
    l=empty('lid'); H=204; plate('lidb',rr(W,H,11,0,H/2),-5.2,0,1.3,al2,'lid',bres=4); plate('glassb',rr(W-3,H-3,9.6,0,H/2),-.4,.12,.1,blk,'lid')
    sw,sh=291,291*10/16; scr=quad('scr',sw,sh,.2,0,8+sh/2,screen_mat('scr',img),'lid')
    l.location=(0,D/2-3,1.5); l.rotation_euler[0]=math.radians(109)
    plate('hinge',rr(236,5,2.4),-3.2,2.2,.8,blk,'base'); bpy.data.objects['hinge'].location=(0,D/2-2.5,-.2)
    ROOT.scale=(U,U,U); return [('scr',(sw,sh),(0,8+sh/2),4.0)]
def phone(tag,img,loc,yaw,lean,U=.4):
    fr=metal('fr'+tag,(.30,.30,.31),.22); blk=paint('b'+tag,(.006,.006,.007),.08,coat=.8); W,H,T=73,152,8.2; g='ph'+tag; e=empty(g)
    plate('fb'+tag,rr(W,H,12.5,0,H/2),-T,0,1.5,fr,g,bres=4); plate('gl'+tag,rr(W-1.6,H-1.6,11.7,0,H/2),-.3,.14,.12,blk,g)
    sw=W-6.4; sh=sw*844/390; quad('scr'+tag,sw,sh,.2,0,H/2,screen_mat('s'+tag,img),g)
    e.matrix_local=Matrix.Translation(loc)@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90-lean),4,'X'); ROOT.scale=(U,U,U); return ('scr'+tag,(sw,sh),(0,H/2),8.6)
def build_scene(kind,imgs):
    reset(); global ROOT; rig(); import studio; globals()['ROOT']=studio.ROOT; studio_light(.86)
    if kind=='laptop':
        s=laptop(imgs[0]); studio.ROOT.rotation_euler[2]=math.radians(-17); camera((1.5,3,18),0,13,121,16/10,focal=110); fz=-10.5*.25-.55
        return s,fz
    s=[phone('a',imgs[0],(-92,14,0),17,0),phone('b',imgs[1],(0,-26,0),0,0),phone('c',imgs[2],(92,14,0),-17,0)]; camera((0,0,31),0,5,140,16/10,focal=120); return s,-.02
kind=A[0]; out=A[-1]; shots=A[1:-1]; W,H=int(2400*SCL),int(1500*SCL)
scr,fz=build_scene(kind,shots); sc=bpy.context.scene; FL=floor(fz); bpy.context.view_layer.update()
def corners():
    r=[]
    for n,(w,h),(cx,cy),rad in scr:
        o=bpy.data.objects[n]; r.append([w2c(sc,sc.camera,o.matrix_world@Vector((cx+a*w/2,cy+b*h/2,.2))) for a,b in ((-1,1),(1,1),(1,-1),(-1,-1))])
    return r
setup_render(W,H,SPP,.02); FL.hide_render=True; border(); render('/tmp/mk_b.png')
FL.hide_render=False; sc.render.use_border=False; sc.render.resolution_x,sc.render.resolution_y=W//3,H//3; sc.cycles.samples=32
for o in bpy.data.objects:
    if o.type=='MESH' and o.parent is not None: o.visible_camera=False
render('/tmp/mk_s.png')
im=cv2.imread('/tmp/mk_b.png',-1).astype(np.float32)/65535; sh=cv2.imread('/tmp/mk_s.png',-1).astype(np.float32)/65535; a=im[...,3:4]
s=cv2.resize(cv2.GaussianBlur(sh[...,3],(0,0),2.2),(W,H),interpolation=cv2.INTER_CUBIC); s=np.clip(s-.02,0,1)*.62
vx,uy=np.meshgrid(np.linspace(0,1,W),np.linspace(0,1,H)); f=np.clip(np.minimum(np.minimum(vx,1-vx)/.16,(1-uy)/.14),0,1); s=(s*(f*f*(3-2*f)))[...,None].astype(np.float32)
bg=PAPER*(1-s)+np.array((.12,.11,.10),np.float32)*s; res=im[...,:3]*a+bg*(1-a)
SS=2
for (n,(w,h),c,rad),cr,shot in zip(scr,corners(),shots):
    src=cv2.imread(shot).astype(np.float32)/255; sh_,sw_=src.shape[:2]; m=np.zeros((sh_,sw_),np.float32); r=int(rad/w*sw_); cv2.rectangle(m,(r,0),(sw_-r-1,sh_-1),1,-1); cv2.rectangle(m,(0,r),(sw_-1,sh_-r-1),1,-1)
    for x,y in ((r,r),(sw_-r-1,r),(r,sh_-r-1),(sw_-r-1,sh_-r-1)): cv2.circle(m,(x,y),r,1,-1)
    dst=np.float32([(p.x*W*SS,(1-p.y)*H*SS) for p in cr]); M=cv2.getPerspectiveTransform(np.float32([(0,0),(sw_,0),(sw_,sh_),(0,sh_)]),dst)
    im2=cv2.resize(cv2.warpPerspective(src,M,(W*SS,H*SS),flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR),(W,H),interpolation=cv2.INTER_AREA); m2=cv2.resize(cv2.warpPerspective(m,M,(W*SS,H*SS)),(W,H),interpolation=cv2.INTER_AREA)[...,None]
    res=res*(1-m2)+im2*m2*.985
cv2.imwrite(out,(np.clip(res,0,1)*255+.5).astype(np.uint8)); print('OK',out)
