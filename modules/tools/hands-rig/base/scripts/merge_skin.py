"""Сращивает перчатку и манжету в одну кожу без валика и разглаживает основание большого пальца.
blender -b --python merge_skin.py -- вход.npz выход.npz"""
import bpy,bmesh,sys,numpy as np
A=sys.argv[sys.argv.index('--')+1:]; Z=dict(np.load(A[0])); D=bpy.data; [D.objects.remove(o) for o in list(D.objects)]
L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(P-Z['W'])@L.T; vs,fs,c=[],[],0
for k in('glove','cuff'): v,f=loc(Z[k+'_v'].astype(float)),Z[k+'_f']; vs.append(v); fs+=[tuple(int(i)+c for i in q) for q in f]; c+=len(v)
me=D.meshes.new('m'); me.from_pydata((np.concatenate(vs)*100).tolist(),[],fs); o=D.objects.new('m',me); bpy.context.scene.collection.objects.link(o); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0); bm.to_mesh(me); bm.free()
m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=.085; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); P=np.array([p.co[:] for p in e.vertices])/100; T=np.array([t.vertices[:] for t in e.loop_triangles]); E=np.array([x.vertices[:] for x in e.edges]); dg=np.bincount(E.ravel(),minlength=len(P))[:,None]
st=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); cm=loc(Z['bh'])[[str(b) for b in Z['bn']].index('thumb0')]; hd=loc(Z['bh'])[[str(b) for b in Z['bn']].index('thumb1')]
def seg(P,a,b): ab=b-a; h=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-a-h[:,None]*ab,axis=1)
w=np.maximum(st((.034-seg(P,cm,hd))/.014),.85*st((P[:,1]+.030)/.012)*st((.030-P[:,1])/.016))                                          # где гладим: основание большого и стык с манжетой
def lap(Q): a=np.zeros_like(Q); np.add.at(a,E[:,0],Q[E[:,1]]); np.add.at(a,E[:,1],Q[E[:,0]]); return a/dg-Q
P0=P.copy()
for i in range(160): P=P+.6*lap(P)*w[:,None]; P=P-.61*lap(P)*w[:,None]*(i<150)                                                         # гладит складки, объём не съедает
print('СРОСЛОСЬ вершин',len(P),'граней',len(T),'сдвиг до %.1f мм'%(np.linalg.norm(P-P0,axis=1).max()*1000))
Z['glove_v']=(P@L+Z['W']).astype(np.float32); Z['glove_f']=T.astype(np.int32); Z.pop('cuff_v'); Z.pop('cuff_f'); np.savez_compressed(A[1],**Z)
