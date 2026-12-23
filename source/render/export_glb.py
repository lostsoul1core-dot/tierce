"""real-time version of the same watch: named materials, ambient occlusion baked into vertex colours"""
from studio import *
import studio
from mathutils.bvhtree import BVHTree
OUT=os.path.join(HERE,'out')
reset(); build('steel'); rig(); explode(0,False); studio.ROOT.matrix_world=Matrix.Identity(4); bpy.context.view_layer.update()
SKIP={'glass','glassedge'}; FLAT={'dialring','dialcenter','track','ink','fmark','flange','dark','thread'}
obs=[o for o in bpy.data.objects if o.type=='MESH']; V=[];F=[];n=0
for o in obs:
    if o.data.materials and o.data.materials[0].name in SKIP: continue
    m=o.matrix_world; V+=[m@v.co for v in o.data.vertices]; F+=[[i+n for i in p.vertices] for p in o.data.polygons]; n=len(V)
bvh=BVHTree.FromPolygons(V,F); print('bvh',n)
rs=np.random.RandomState(1); D=rs.normal(size=(20,3)); D/=np.linalg.norm(D,axis=1)[:,None]; D=[Vector(d) for d in D]; t0=time.time()
for o in obs:
    me=o.data; names=[m.name for m in me.materials]; ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); cnt=len(me.vertices); a=np.ones(cnt)
    if names and names[0] not in SKIP|FLAT:
        m=o.matrix_world; r=m.to_3x3()
        for i,v in enumerate(me.vertices):
            nn=(r@v.normal).normalized(); p=m@v.co+nn*.06; h=0;w=0
            for d in D:
                c=d.dot(nn); 
                if c<0: d=-d; c=-c
                hit=bvh.ray_cast(p,d,7.0); w+=c
                if hit[0] is not None: h+=c*(1-hit[3]/7.0)**.6
            a[i]=max(.12,1-1.05*h/max(w,1e-6))
    c=np.ones((cnt,4)); c[:,:3]=a[:,None]; ca.data.foreach_set('color',c.ravel()); me.color_attributes.active_color=ca; me.color_attributes.render_color_index=0
print('ao %.0fs'%(time.time()-t0))
for m in bpy.data.materials:
    nt=m.node_tree; nt.nodes.clear(); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(b.outputs[0],o.inputs[0])
import inspect; props=bpy.ops.export_scene.gltf.get_rna_type().properties.keys(); kw=dict(filepath=OUT+'/watch.glb',export_format='GLB',export_apply=True,export_yup=False,export_texcoords=False,export_animations=False)
if 'export_vertex_color' in props: kw['export_vertex_color']='ACTIVE'
bpy.ops.export_scene.gltf(**kw); print('GLB',os.path.getsize(OUT+'/watch.glb')//1024)
