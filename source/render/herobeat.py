"""python3 herobeat.py desk|mob : the balance keeps running inside the dial aperture on the first screen (16 feathered crops)"""
import seq as Q, stills as S
from seq import *
import studio
N=16; S.BEAT=N; reset(); build('steel'); rig(); studio_light(); setup_render(W,H,40,.03); frame(0); sc=bpy.context.scene
pts=[w2c(sc,sc.camera,GROUPS['dial'].matrix_world@Vector((B[0]+5.0*math.cos(t),B[1]+5.0*math.sin(t),0))) for t in np.linspace(0,6.28,60)]
x0,x1=min(p.x for p in pts),max(p.x for p in pts); y0,y1=min(p.y for p in pts),max(p.y for p in pts); px0,px1=int(x0*W),int(math.ceil(x1*W)); py0,py1=int((1-y1)*H),int(math.ceil((1-y0)*H)); r=sc.render; r.use_border=True
r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=(px0-6)/W,(px1+6)/W,1-(py1+6)/H,1-(py0-6)/H
D=os.path.join(HERE,'out','herobeat_'+mode); os.makedirs(D,exist_ok=True); w,h=px1-px0,py1-py0; yy,xx=np.mgrid[0:h,0:w]; d=np.hypot((xx-w/2+.5)/(w/2),(yy-h/2+.5)/(h/2)); al=np.clip((.93-d)/.10,0,1).astype(np.float32); base=None
for k in range(N):
    S.beat_pose(k); r.filepath='/tmp/hb.png'; bpy.ops.render.render(write_still=True); im=cv2.imread('/tmp/hb.png',-1).astype(np.float32)/65535; c=im[py0:py1,px0:px1,:3]; cv2.imwrite(f'{D}/{k:02d}.png',(np.dstack([np.clip(c,0,1),al])*255+.5).astype(np.uint8))
json.dump(dict(count=N,x=px0/W,y=py0/H,w=w/W,h=h/H,px=[w,h]),open(D+'/meta.json','w')); print('herobeat',mode,w,h)
