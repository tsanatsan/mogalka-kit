"""Нормали мякоти в готовом hand.glb. Blender считает нормали формы «press» в позе покоя, где кожа смята, и в игре на перчатке видны тёмные вмятины.
Здесь они считаются по позе хвата и переводятся обратно в позу покоя. Вызывается из build_rig.py сама; отдельно: python fix_normals.py hand.glb"""
import json,struct,sys,numpy as np
CT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def trs(t,q,s):
    x,y,z,w=q; R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); M=np.eye(4); M[:3,:3]=R*np.array(s); M[:3,3]=t; return M
def fix(path):
    raw=open(path,'rb').read(); n=struct.unpack('<I',raw[12:16])[0]; j=json.loads(raw[20:20+n]); buf=bytearray(raw[28+n:])
    def view(i):   # массив поверх буфера: запись меняет файл
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; c=NC[a['type']]; dt=np.dtype(CT[a['componentType']]); st=v.get('byteStride') or dt.itemsize*c; return np.ndarray((a['count'],c),dt,buf,v.get('byteOffset',0)+a.get('byteOffset',0),(st,dt.itemsize)),a
    def raw_(vi,o,ct,c,m): v=j['bufferViews'][vi]; dt=np.dtype(CT[ct]); return np.frombuffer(bytes(buf),dt,m*c,v.get('byteOffset',0)+o).reshape(m,c)
    def read(i):   # морфы Blender пишет сжато: только изменённые точки
        a=j['accessors'][i]; c=NC[a['type']]; d=view(i)[0].astype(float) if 'bufferView' in a else np.zeros((a['count'],c))
        if 'sparse' in a: z=a['sparse']; d=d.copy(); d[raw_(z['indices']['bufferView'],z['indices'].get('byteOffset',0),z['indices']['componentType'],1,z['count']).ravel()]=raw_(z['values']['bufferView'],z['values'].get('byteOffset',0),a['componentType'],c,z['count'])
        return d
    extra=[]; size=len(buf)+(-len(buf)%4)
    unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)
    N=[dict(translation=[0,0,0],rotation=[0,0,0,1],scale=[1,1,1])|x for x in j['nodes']]; par={c:i for i,x in enumerate(N) for c in x.get('children',[])}
    for an in j.get('animations',[])[:1]:
        for ch in an['channels']:
            if ch['target']['path'] in('translation','rotation','scale'): N[ch['target']['node']][ch['target']['path']]=view(an['samplers'][ch['sampler']]['output'])[0][0].astype(float).tolist()
    def glob(i): M=np.array(N[i]['matrix'],float).reshape(4,4).T if 'matrix' in N[i] else trs(N[i]['translation'],N[i]['rotation'],N[i]['scale']); return glob(par[i])@M if i in par else M
    done=[]
    for x in N:
        if 'mesh' not in x or 'skin' not in x: continue
        sk=j['skins'][x['skin']]; ib=view(sk['inverseBindMatrices'])[0].reshape(-1,4,4).transpose(0,2,1).astype(float); JM=np.stack([glob(q)@b for q,b in zip(sk['joints'],ib)]); P=[p for p in j['meshes'][x['mesh']]['primitives'] if 'NORMAL' in (p.get('targets') or [{}])[0]]
        if not P: continue
        off=0; pos,nb,A,F,out=[],[],[],[],[]
        for p in P:
            at,tg=p['attributes'],p['targets'][0]; v=view(at['POSITION'])[0].astype(float); w=view(at['WEIGHTS_0'])[0].astype(float); w/=w.sum(1,keepdims=True); M=np.einsum('vk,vkab->vab',w,JM[view(at['JOINTS_0'])[0].astype(int)])
            d=v+read(tg['POSITION']); pos.append((v,np.einsum('vab,vb->va',M[:,:3,:3],d)+M[:,:3,3])); nb.append(view(at['NORMAL'])[0].astype(float)); A.append(M[:,:3,:3]); F.append(view(p['indices'])[0].reshape(-1,3).astype(int)+off); out.append((off,len(v),tg['NORMAL'])); off+=len(v)
        v=np.concatenate([a for a,_ in pos]); q=np.concatenate([b for _,b in pos]); nb=np.concatenate(nb); A=np.concatenate(A); F=np.concatenate(F)
        _,g=np.unique(np.c_[np.round(v*1e5),np.round(nb*50)].astype(int),axis=0,return_inverse=True); g=g.ravel()      # углы одной точки с одной нормалью сглажены вместе; грани щитков остаются острыми
        fn=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]]); s=np.zeros((g.max()+1,3))
        for c in range(3): np.add.at(s,g[F[:,c]],fn)
        want=unit(s[g]); bad=np.linalg.norm(s[g],axis=1)<1e-14; r=unit(np.linalg.solve(A,want[...,None])[...,0]); r[bad]=nb[bad]
        cur=np.concatenate([read(i) for _,_,i in out])+nb; ang=np.degrees(np.arccos(np.clip((unit(np.einsum('vab,vb->va',A,cur))*want).sum(1),-1,1)))
        for o,m,i in out:
            arr=(r-nb)[o:o+m].astype('<f4'); j['bufferViews'].append(dict(buffer=0,byteOffset=size+sum(map(len,extra)),byteLength=arr.nbytes)); extra.append(arr.tobytes())
            j['accessors'].append(dict(bufferView=len(j['bufferViews'])-1,componentType=5126,count=m,type='VEC3',min=arr.min(0).tolist(),max=arr.max(0).tolist())); new=len(j['accessors'])-1
            for p in P:
                if p['targets'][0]['NORMAL']==i: p['targets'][0]['NORMAL']=new
        done.append((x.get('name'),int((ang>30).sum()),len(ang)))
    tail=b'\0'*(-len(buf)%4)+b''.join(extra); body=bytes(buf)+tail; j['buffers'][0]['byteLength']=len(body)
    js=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    open(path,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(body))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(body),b'BIN\0')+body); return done
if __name__=='__main__':
    for p in sys.argv[1:]: print(p,'нормали были повёрнуты больше чем на 30° (сетка, сколько, всего):',fix(p))
