import sys,os,time,json,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from watch import *
from bpy_extras.object_utils import world_to_camera_view as w2c

ORDER=['crystal','screws','bezel','flange','second','minute','hour','dial','holder','cock','bridges','train','plate','rotor','case']
GAP={'crystal':(15,.07,.28),'screws':(11,.09,.30),'bezel':(16,.13,.34),'flange':(14,.21,.41),'second':(5.5,.25,.44),'minute':(5.5,.27,.46),'hour':(16,.29,.49),
     'dial':(19,.35,.57),'holder':(13,.41,.62),'cock':(12,.47,.69),'bridges':(14,.53,.75),'train':(15,.60,.82),'plate':(15,.66,.88),'rotor':(36,.72,.96)}
FOLLOW={'winding':('cock',-1.5),'balance':('cock',-5.0)}
SC=.77; LMAX=sum(g[0] for g in GAP.values())*SC
def ease(x):
    x=min(1,max(0,x)); return x*x*x*(x*(6*x-15)+10)
def offsets(t):
    o={};acc=0
    for k in reversed(ORDER):
        if k in GAP: g,a,b=GAP[k]; acc+=g*SC*ease((t-a)/(b-a))
        o[k]=acc
    for k,(p,d) in FOLLOW.items(): o[k]=o[p]+d*ease((t-GAP[p][1])/(GAP[p][2]-GAP[p][1]))
    return o
ROOT=None
def rig():
    global ROOT
    ROOT=bpy.data.objects.new('ROOT',None); bpy.context.scene.collection.objects.link(ROOT)
    for g in GROUPS.values(): g.parent=ROOT
def explode(t,spin=True):
    o=offsets(t); g=bpy.data.materials.get('glass')
    if g: g.node_tree.nodes['REFL'].outputs[0].default_value=.26+.75*ease((t-.06)/.24)
    for k,e in GROUPS.items(): e.location=(0,0,o.get(k,0))
    if spin:
        for n,f in (('center',.18),('third',-.35),('fourth',.55),('escape',-1.3),('barrel',.10)):
            ob=bpy.data.objects.get(n)
            if ob:
                if 'r0' not in ob: ob['r0']=ob.rotation_euler[2]
                ob.rotation_euler[2]=ob['r0']+f*ease((t-.4)/.6)*2.2
    return o
def pose_m(yaw,pitch,roll,shift,pivot):
    """portrait pose: the watch tips back, parts rise along the screen; pivot keeps the strap on the ground"""
    M_=Matrix.Rotation(math.radians(roll),4,'Y')@Matrix.Rotation(-math.radians(yaw),4,'Z')@Matrix.Rotation(math.radians(90-pitch),4,'X')
    ax=(M_@Vector((0,0,1,0))).to_3d(); ROOT.matrix_world=Matrix.Translation(-ax*shift+Vector(pivot))@M_; return ax
def pose(yaw,lift=0,shift=0,pitch=0):
    """yaw: watch turns its face to the viewer's left"""
    a=math.radians(yaw); ax=Vector((-math.sin(a),-math.cos(a),0))
    M_=Matrix.Rotation(-a,4,'Z')@Matrix.Rotation(math.radians(90-pitch),4,'X'); ROOT.matrix_world=Matrix.Translation(ax*(-shift)+Vector((0,0,lift)))@M_
    return ax
def area(name,loc,target,sx,sy,power,col=(1,1,1),cam=False,spread=180):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=power; l.color=col; l.spread=math.radians(spread)
    ob=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); ob.visible_camera=cam; return ob
def flag(name,loc,target,sx,sy,col=(.0,.0,.0)):
    me=bpy.data.meshes.new(name); me.from_pydata([(-sx/2,-sy/2,0),(sx/2,-sy/2,0),(sx/2,sy/2,0),(-sx/2,sy/2,0)],[],[(0,1,2,3)]); me.materials.append(paint(name,col,.9))
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    ob.visible_camera=False; ob.visible_diffuse=False; ob.visible_shadow=False; ob.visible_transmission=False; return ob
def world(top,hor,bot,strength=1):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); mr=nt.nodes.new('ShaderNodeMapRange'); cr=nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],mr.inputs[0]); mr.inputs[1].default_value=-1; mr.inputs[2].default_value=1; nt.links.new(mr.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
    e=cr.color_ramp.elements; e[0].position=.0; e[0].color=(*bot,1); e[1].position=1; e[1].color=(*top,1); m=e.new(.5); m.color=(*hor,1); bg.inputs[1].default_value=strength
def ring(az,r,z): a=math.radians(az); return (math.sin(a)*r,-math.cos(a)*r,z)
def panel(name,loc,target,sx,sy,lo,hi,col=(1,1,1),vert=False,power=1.0):
    """soft panel with a gradient: metal picks up a smooth falloff instead of a flat white patch"""
    N=NT(name); N.t.nodes.remove(N.p); em=N.n('Emission'); em.inputs[0].default_value=(*col,1); tc=N.n('TexCoord'); sp=N.n('SeparateXYZ'); N.l(tc.outputs['Generated'],sp.inputs[0])
    v=sp.outputs[1 if vert else 0]; o=sp.outputs[0 if vert else 1]; g=N.math('POWER',v,power); g=N.math('ADD',N.math('MULTIPLY',g,hi-lo),lo)
    e=N.math('MULTIPLY',N.math('SUBTRACT',o,.5),2); e=N.math('SUBTRACT',1,N.math('POWER',N.math('ABSOLUTE',e),6)); N.l(N.math('MULTIPLY',g,e),em.inputs[1]); N.l(em.outputs[0],N.o.inputs[0])
    me=bpy.data.meshes.new(name); me.from_pydata([(-sx/2,-sy/2,0),(sx/2,-sy/2,0),(sx/2,sy/2,0),(-sx/2,sy/2,0)],[],[(0,1,2,3)]); me.materials.append(N.m)
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); ob.visible_camera=False; ob.visible_transmission=False; ob.visible_shadow=False; return ob
def studio_light(k=1.0):
    """product cyclorama: gradient panels on the reflection side of the dial, dark gaps between them draw the edges"""
    world((.62,.63,.65),(.09,.09,.093),(.26,.255,.245),.6*k)
    panel('faceA',ring(-58,620,120),(0,0,25),300,430,4.6*k,.7*k,(1,.99,.97)); panel('faceB',ring(-108,620,90),(0,0,25),330,430,4.0*k,.5*k,(1,.995,.985))
    area('key',ring(-24,560,470),(0,0,30),300,150,3.6e6*k,(1,.985,.96)); area('top',(60,90,540),(0,0,20),560,240,4.0e6*k)
    area('stripR',ring(64,470,120),(0,0,30),60,460,2.0e6*k,(.97,.985,1)); area('back',(220,430,230),(0,0,20),300,200,2.2e6*k)
def floor(z):
    me=bpy.data.meshes.new('floor'); s=900; me.from_pydata([(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0)],[],[(0,1,2,3)]); me.materials.append(paint('floor',(.8,.79,.77),.9)); ob=bpy.data.objects.new('floor',me); bpy.context.scene.collection.objects.link(ob)
    ob.location=(0,0,z); ob.is_shadow_catcher=True; ob.visible_glossy=False; return ob
def camera(target,az,el,width,aspect,focal=125,shift=(0,0),dof=None):
    """width: visible width (mm) at the target plane"""
    sc=bpy.context.scene; cam=sc.camera
    if cam is None:
        c=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',c); sc.collection.objects.link(cam); sc.camera=cam; c.clip_start=5; c.clip_end=6000
    c=cam.data; c.sensor_width=36; c.sensor_fit='HORIZONTAL'; c.lens=focal; d=width*focal/36; a,e=math.radians(az),math.radians(el)
    v=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))); cam.location=Vector(target)+v*d; cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler(); c.shift_x,c.shift_y=shift
    if dof: c.dof.use_dof=True; c.dof.focus_distance=dof[0]; c.dof.aperture_fstop=dof[1]
    else: c.dof.use_dof=False
    bpy.context.view_layer.update(); return cam
def setup_render(w,h,spp,thr=.02,exposure=0,look=None,transparent=True,bounces=8):
    s=bpy.context.scene; r=s.render; r.engine='CYCLES'; s.cycles.device='CPU'; r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100; r.film_transparent=transparent; s.cycles.film_transparent_glass=True
    s.cycles.samples=spp; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=thr; s.cycles.adaptive_min_samples=max(12,spp//5); s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'; s.cycles.denoising_prefilter='FAST'
    s.cycles.max_bounces=min(bounces,6); s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=3; s.cycles.transmission_bounces=6; s.cycles.transparent_max_bounces=16; s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False; s.cycles.sample_clamp_indirect=4; s.cycles.blur_glossy=.6
    r.use_persistent_data=True; r.threads_mode='AUTO'; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.image_settings.compression=10
    s.view_settings.view_transform='AgX'; s.view_settings.exposure=exposure
    try: s.view_settings.look=look or 'AgX - Medium High Contrast'
    except Exception as e: print('look',e,[i.identifier for i in s.view_settings.bl_rna.properties['look'].enum_items])
def border(pad=.02):
    """restrict rendering to the projected bounding box of the watch"""
    s=bpy.context.scene; bpy.context.view_layer.update(); xs=[];ys=[]
    for o in bpy.data.objects:
        if o.type=='MESH' and o.visible_camera and o.parent is not None:
            for c in o.bound_box:
                p=w2c(s,s.camera,o.matrix_world@Vector(c)); xs.append(p.x); ys.append(p.y)
    r=s.render; r.use_border=True; r.use_crop_to_border=False; r.border_min_x=max(0,min(xs)-pad); r.border_max_x=min(1,max(xs)+pad); r.border_min_y=max(0,min(ys)-pad); r.border_max_y=min(1,max(ys)+pad)
def render(path):
    bpy.context.scene.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER %s %.1fs'%(os.path.basename(path),time.time()-t),flush=True)
def comp(src,dst,bg=(0xF3,0xF1,0xEC),q=None):
    import cv2
    im=cv2.imread(src,cv2.IMREAD_UNCHANGED).astype(np.float32)/65535; a=im[...,3]; m=((a>.02)&(a<.98)).astype(np.float32); dens=cv2.blur(m,(15,15)); aa=a.copy()
    for _ in range(2): aa=cv2.bilateralFilter(aa,9,.16,3.2)
    w=np.clip((dens-.45)/.3,0,1); a=(a*(1-w)+aa*w)[...,None]; b=np.array(bg[::-1],np.float32)/255
    out=np.clip(im[...,:3]*a+b*(1-a),0,1); cv2.imwrite(dst,(out*255+.5).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q] if q else [])
