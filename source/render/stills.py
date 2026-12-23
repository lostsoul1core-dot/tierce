"""macro stills and packshots.  python3 stills.py <names...> [scale=.3] [spp=64]"""
from studio import *
import cv2
A=[a for a in sys.argv[1:] if '=' not in a]; K=dict(a.split('=') for a in sys.argv[1:] if '=' in a); SCL=float(K.get('scale',1)); SPP=int(K.get('spp',72)); OUT=os.path.join(HERE,'out','stills'); os.makedirs(OUT,exist_ok=True)
def hide(*gs):
    for o in bpy.data.objects:
        p=o
        while p.parent and p.parent.name!='ROOT': p=p.parent
        if p.name in ['G_'+g for g in gs]: o.hide_render=True
def dark_light():
    world((.05,.05,.055),(.012,.012,.013),(.0,.0,.0),.6)
    panel('dA',ring(-42,430,250),(0,0,0),260,150,5.0,.2,(1,.96,.90)); panel('dB',ring(-105,420,120),(0,0,0),90,420,4.5,.4,(1,.98,.95)); panel('dC',ring(70,430,170),(0,0,0),70,360,3.6,.3,(.90,.95,1))
    panel('dR',ring(21,430,-190),(0,0,0),215,380,1.2,.0,(1,.97,.93),power=1.1); panel('dR2',ring(-8,430,-300),(0,0,0),170,130,.35,.02,(.9,.95,1))
    area('dK',ring(-20,380,420),(0,0,0),160,60,.9e6,(1,.95,.88)); area('dT',(0,160,420),(0,0,0),320,60,.9e6,(.92,.96,1))
def out(name,w,h,bgc=None,alpha=False,thr=.025,b=False):
    w,h=int(w*SCL),int(h*SCL); setup_render(w,h,SPP,thr); 
    if b: border()
    else: bpy.context.scene.render.use_border=False
    p=f'/tmp/st_{name}.png'; render(p); return p
def flat(p,name,bg):
    im=cv2.imread(p,-1).astype(np.float32)/65535; a=im[...,3:4]; b=np.array(bg[::-1],np.float32)/255; cv2.imwrite(f'{OUT}/{name}.png',(np.clip(im[...,:3]*a+b*(1-a),0,1)*255+.5).astype(np.uint8))
PAPER=(0xF3,0xF1,0xEC); INK=(0x0C,0x0C,0x0D)
def movement_scene():
    reset(); M=build('steel'); rig(); dark_light(); explode(0,False); hide('crystal','screws','bezel','flange','second','minute','hour','dial','case','rotor','holder'); return M
def cam_mech(): pose(0); return camera((-9.2,0,-2.2),-24,27,41,16/9,focal=90,dof=(95,7))
def pack(v,front=False,w=1300,h=1460):
    """packshot with real transparency: beauty + contact shadow in the alpha channel"""
    reset(); build(v); rig(); studio_light(); explode(0); pose(0 if front else 24)
    if front: h=1700; pose(9); camera((3,0,-1),0,5,68,w/h)
    else: camera((9,0,-2),0,7,80,w/h)
    FL=floor(-34)
    FL.location.z=-33.55; sc=bpy.context.scene; W,H=int(w*SCL),int(h*SCL); setup_render(W,H,SPP,.03); FL.hide_render=True; border(); render('/tmp/pk_b.png')
    FL.hide_render=False; sc.render.use_border=False; sc.render.resolution_x,sc.render.resolution_y=W//3,H//3; sc.cycles.samples=24
    ms=[o for o in bpy.data.objects if o.type=='MESH' and o.parent is not None]
    for o in ms: o.visible_camera=False
    render('/tmp/pk_s.png')
    im=cv2.imread('/tmp/pk_b.png',-1).astype(np.float32)/65535; sh=cv2.imread('/tmp/pk_s.png',-1).astype(np.float32)/65535; a=im[...,3].copy()
    nl,lab,st,_=cv2.connectedComponentsWithStats((a>.004).astype(np.uint8)); a[np.isin(lab,np.where(st[:,4]<40)[0])]=0
    s=cv2.resize(cv2.GaussianBlur(sh[...,3],(0,0),2.2),(W,H),interpolation=cv2.INTER_CUBIC); s=np.clip(s-.02,0,1)*.66
    vx,uy=np.meshgrid(np.linspace(0,1,W),np.linspace(0,1,H)); f=np.clip(np.minimum(np.minimum(vx,1-vx)/.26,np.minimum(uy,1-uy)/.16),0,1); s*=(f*f*(3-2*f)).astype(np.float32)
    A=a+s*(1-a); rgb=(im[...,:3]*a[...,None]+np.array((.10,.11,.12),np.float32)*(s*(1-a))[...,None])/np.maximum(A,1e-4)[...,None]
    cv2.imwrite(f"{OUT}/{'front' if front else 'watch'}-{v}.png",(np.clip(np.dstack([rgb,A]),0,1)*255+.5).astype(np.uint8))
BEAT=48
def beat_pose(k):
    ph=2*math.pi*k/BEAT; b=bpy.data.objects['balance']; hs=bpy.data.objects['hairspring']; e=bpy.data.objects['escape']; pal=bpy.data.objects['pallet']
    if 'z0' not in b: b['z0']=b.rotation_euler[2]; e['z0']=e.rotation_euler[2]; hs['mesh0']=1; hs.data['co']=0; beat_pose.co=np.array([v.co[:] for v in hs.data.vertices])
    A=math.radians(235)*math.sin(ph); b.rotation_euler[2]=b['z0']+A
    co=beat_pose.co.copy(); r=np.hypot(co[:,0],co[:,1]); t=np.arctan2(co[:,1],co[:,0]); f=np.clip((3.07-r)/2.35,0,1); t2=t+A*f; rr=r*(1-.035*math.sin(ph)*np.sin(f*math.pi)); co[:,0]=rr*np.cos(t2); co[:,1]=rr*np.sin(t2); hs.data.vertices.foreach_set('co',co.ravel()); hs.data.update()
    # two impulses per oscillation: half a tooth each, right after the balance passes its centre
    step=lambda x:ease(np.clip(x/.09,0,1)); u=k/BEAT; adv=.5*step(u-.0)+.5*step(u-.5); e.rotation_euler[2]=e['z0']-adv*2*math.pi/15
    a=math.radians(7)*(1-2*step(u-.0)+2*step(u-.5)); pv=Vector((3.5,-9.0,0)); pal.matrix_local=Matrix.Translation(pv)@Matrix.Rotation(a,4,'Z')@Matrix.Translation(-pv)
if __name__=='__main__':
    for v in VARIANTS:
        if 'watch-'+v in A: pack(v)
        if 'front-'+v in A: pack(v,True)
    if 'mech' in A:
        movement_scene(); cam_mech(); flat(out('mech',2560,1440),'mech',INK)
    if 'beat' in A:
        movement_scene(); cam_mech(); sc=bpy.context.scene; bpy.context.view_layer.update(); W,H=int(2560*SCL),int(1440*SCL); setup_render(W,H,SPP,.03)
        pts=[w2c(sc,sc.camera,GROUPS['balance'].matrix_world@Vector((B[0]+5.0*math.cos(t),B[1]+5.0*math.sin(t),-2.3))) for t in np.linspace(0,6.28,40)]+[w2c(sc,sc.camera,GROUPS['train'].matrix_world@Vector((E[0]+2.6*math.cos(t),E[1]+2.6*math.sin(t),-3.5))) for t in np.linspace(0,6.28,20)]
        x0,x1=min(p.x for p in pts),max(p.x for p in pts); y0,y1=min(p.y for p in pts),max(p.y for p in pts); r=sc.render; r.use_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0,x1,y0,y1
        px0,px1=int(round(x0*W)),int(round(x1*W)); py0,py1=int(round((1-y1)*H)),int(round((1-y0)*H)); os.makedirs(OUT+'/beat',exist_ok=True); json.dump(dict(count=BEAT,x=px0/W,y=py0/H,w=(px1-px0)/W,h=(py1-py0)/H,px=[px1-px0,py1-py0]),open(OUT+'/beat/meta.json','w'))
        for k in ([int(K['only'])] if 'only' in K else range(BEAT)):
            if os.path.exists(f'{OUT}/beat/{k:02d}.png') and 'only' not in K: continue
            beat_pose(k); render('/tmp/bt.png'); flat('/tmp/bt.png','beat_full',INK); im=cv2.imread(OUT+'/beat_full.png'); cv2.imwrite(f'{OUT}/beat/{k:02d}.png',im[py0:py1,px0:px1])
    if 'dialm' in A:
        reset(); build('steel'); rig(); studio_light(); explode(0); pose(0); hide('crystal'); camera((3.2,0,2.4),-46,30,24,3/2,focal=100,dof=(63,6.5)); flat(out('dialm',2100,1400),'dialm',PAPER)
    if 'crown' in A:
        reset(); build('steel'); rig(); studio_light(); explode(0); pose(0); camera((19.5,0,3.5),58,20,27,4/5,focal=100,dof=(74,9)); flat(out('crown',1440,1800),'crown',(0xE8,0xE5,0xDE))
    if 'strap' in A:
        reset(); build('steel'); rig(); studio_light(); explode(0); pose(0); camera((-7.5,10.5,25.5),38,34,58,16/9,focal=100,dof=(152,9)); flat(out('strap',2400,1350),'strap',PAPER)
    if 'back' in A:
        reset(); build('steel'); rig(); studio_light(); explode(0); pose(180); hide('crystal'); camera((0,0,0),0,8,60,1,focal=110); flat(out('back',1500,1500),'back',PAPER)
