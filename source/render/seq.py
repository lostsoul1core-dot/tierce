"""python3 seq.py desk|mob [i0 i1 step]  -> resumable frame render: beauty pass + low-res contact-shadow pass, composited on the page colour"""
from studio import *
import cv2
mode=sys.argv[1]; OUT=os.path.join(HERE,'out',mode); os.makedirs(OUT,exist_ok=True)
CFG={'desk':dict(n=121,w=1920,h=1080,spp=24),'mob':dict(n=97,w=900,h=1500,spp=24)}[mode]; n,W,H=CFG['n'],CFG['w'],CFG['h']
BG=np.array((0xF3,0xF1,0xEC),np.float32)[::-1]/255
def lerp(a,b,x): return a+(b-a)*x
ANCH={'crystal':('crystal',(0,16.4,3)),'screw':('screws',(12.8,12.8,3.2)),'bezel':('bezel',(0,-19.6,2.4)),'flange':('flange',(0,16.2,1)),'hands':('minute',(5.5,4.34,.3)),'dial':('dial',(0,15.9,0)),'aperture':('dial',(0,-12.4,0)),'holder':('holder',(0,-15.9,-3)),
 'cock':('cock',(-10.4,-9.6,-.7)),'barrel':('winding',(-6.9,7.6,-.8)),'bridge':('bridges',(2.6,14.4,-1.3)),'balance':('balance',(0,-11.7,-2.3)),'train':('train',(8.7,6.9,-3.4)),'plate':('plate',(0,15.0,-4.6)),'rotor':('rotor',(5.6,-13.2,-6.8)),'case':('case',(0,23.6,-4)),'crown':('case',(25,0,-3.4)),'strap':('case',(0,-31.8,-26))}
def frame(t):
    o=explode(t); e=o['crystal']/LMAX
    if mode=='desk': pose(lerp(30,54,e),shift=e*LMAX*.42); camera((lerp(-17,8,e),0,lerp(-1,0,e)),0,7,lerp(150,216,e),W/H)
    else:
        q=ease(e*.9+.05) if False else e; pose_m(lerp(24,18,q),lerp(6,56,q),lerp(0,-9,q),LMAX*.46*q,(0,0,0)); camera((lerp(4,0,q),0,lerp(0,-3,q)),0,8,lerp(86,114,q),W/H,focal=100)
    bpy.context.view_layer.update(); return o
def anchors():
    s=bpy.context.scene; r={}
    for k,(g,p) in ANCH.items():
        q=w2c(s,s.camera,GROUPS[g].matrix_world@Vector(p)); r[k]=[round(q.x,4),round(1-q.y,4)]
    return r
def low_z():
    m=1e9
    for o in bpy.data.objects:
        if o.type=='MESH' and o.parent is not None and o.name.startswith(('strap','keep','buckle','case')):
            co=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); M4=np.array(o.matrix_world); m=min(m,float((co@M4[2,:3]+M4[2,3]).min()))
    return m
if __name__=='__main__':
    reset(); build('steel'); rig(); studio_light(); FL=floor(-34.6); setup_render(W,H,CFG['spp'],.06); sc=bpy.context.scene
    meshes=[o for o in bpy.data.objects if o.type=='MESH' and o.parent is not None]
    idx=list(range(n)); 
    if len(sys.argv)>2: a=[int(x) for x in sys.argv[2:]]; idx=list(range(a[0],a[1]+1,a[2]))
    # coarse-to-fine order: a usable sequence exists early
    order=sorted(idx,key=lambda i:min(k for k in range(8) if i%(2**(7-k))==0 or k==7)); A={}
    for i in range(n): frame(i/(n-1)); A[i]=anchors()
    json.dump(A,open(os.path.join(OUT,'anchors.json'),'w'))
    vx,uy=np.meshgrid(np.linspace(0,1,W,dtype=np.float32),np.linspace(0,1,H,dtype=np.float32)); fade=np.clip(np.minimum(np.minimum(vx,1-vx)/.10,np.minimum(uy,1-uy)/.07),0,1); fade=(fade*fade*(3-2*fade))[...,None]
    for i in order:
        dst=os.path.join(OUT,f'{i:03d}.png')
        if os.path.exists(dst): continue
        t0=time.time(); frame(i/(n-1)); r=sc.render
        FL.location.z=low_z(); bpy.context.view_layer.update()
        FL.hide_render=True; border(); r.resolution_x,r.resolution_y=W,H; sc.cycles.samples=CFG['spp']; r.filepath='/tmp/%s_b.png'%mode; bpy.ops.render.render(write_still=True); t1=time.time()
        FL.hide_render=False; r.use_border=False; r.resolution_x,r.resolution_y=W//4,H//4; sc.cycles.samples=14
        for o in meshes: o.visible_camera=False
        r.filepath='/tmp/%s_s.png'%mode; bpy.ops.render.render(write_still=True)
        for o in meshes: o.visible_camera=True
        im=cv2.imread('/tmp/%s_b.png'%mode,-1).astype(np.float32)/65535; sh=cv2.imread('/tmp/%s_s.png'%mode,-1).astype(np.float32)/65535
        a=im[...,3]; nl,lab,st,_=cv2.connectedComponentsWithStats((a>.004).astype(np.uint8)); small=np.isin(lab,np.where(st[:,4]<40)[0]); a[small]=0; im[small]=0
        m=((a>.02)&(a<.98)).astype(np.float32); dens=cv2.blur(m,(17,17)); aa=a.copy()
        for _ in range(2): aa=cv2.bilateralFilter(aa,9,.16,3.2)
        w=np.clip((dens-.45)/.3,0,1); a=(a*(1-w)+aa*w)[...,None]
        s=cv2.resize(cv2.GaussianBlur(sh[...,3],(0,0),2.2),(W,H),interpolation=cv2.INTER_CUBIC)[...,None]; s=np.clip(s-.012,0,1)*.62*fade
        bg=BG*(1-s)+np.array((.20,.21,.23),np.float32)*s; out=np.clip(im[...,:3]*a+bg*(1-a),0,1); cv2.imwrite(dst+'.tmp.png',(out*255+.5).astype(np.uint8)); os.rename(dst+'.tmp.png',dst)
        print(f'{mode} {i} beauty {t1-t0:.0f}s total {time.time()-t0:.0f}s',flush=True)
