import bpy,sys,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
a,b=sys.argv[-2:]; Z=np.load(a)
def ob(n,v,f):
    me=bpy.data.meshes.new(n); me.from_pydata((v*100).tolist(),[],f.tolist()); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); m=bmesh.new(); m.from_mesh(me); bmesh.ops.recalc_face_normals(m,faces=m.faces); m.to_mesh(me); m.free(); return o
g=ob('g',Z['g'],Z['gf']); cs=[ob('c%d'%i,Z[f'v{i}'],Z[f'f{i}']) for i in range(3)]; trees=[BVHTree.FromPolygons([v.co[:] for v in c.data.vertices],[p.vertices[:] for p in c.data.polygons]) for c in cs]
for c in cs: m=g.modifiers.new('b','BOOLEAN'); m.operation='DIFFERENCE'; m.solver='EXACT'; m.object=c
e=g.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m=bmesh.new(); m.from_mesh(e); bmesh.ops.triangulate(m,faces=m.faces); bmesh.ops.remove_doubles(m,verts=m.verts,dist=.001)
z=[v for v in m.verts if 8<v.co.y<15 and min((t.find_nearest(v.co,.3)[3] or 9) for t in trees)<.15]; print('СГЛАДИТЬ',len(z),'из',len(m.verts))
z=np.array([v.index for v in z]) if m.verts.index_update() is None else 0
E=np.array([(x.verts[0].index,x.verts[1].index) for x in m.edges]); V=np.array([v.co[:] for v in m.verts]); F=np.array([[v.index for v in f.verts] for f in m.faces]); dg=np.maximum(np.bincount(E.ravel(),minlength=len(V)),1)[:,None]; w=np.zeros((len(V),1)); w[z]=1
for _ in range(3): x=np.zeros_like(w); np.add.at(x,E[:,0],w[E[:,1]]); np.add.at(x,E[:,1],w[E[:,0]]); w=np.maximum(w,.8*x/dg)
for i in range(24): x=np.zeros_like(V); np.add.at(x,E[:,0],V[E[:,1]]); np.add.at(x,E[:,1],V[E[:,0]]); V+=(x/dg-V)*w*(.6 if i%2==0 else -.5)
np.savez(b,v=V/100,f=F)
