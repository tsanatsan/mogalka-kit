# -*- coding: utf-8 -*-
"""Любая готовая модель оружия (.glb) -> описание для hold.py и act.py. Руки подгоняются под неё, сама модель не меняется.
python anygun.py ствол.json     сетка расстояний, замеры, картинка сбоку с миллиметрами ($WORK/g/ИМЯ/bok.png)
ствол.json: {"name":"pistol", "glb":"путь", "forward":"-z", "up":"+y", "scale":1.0, "kind":"pistol" или "long",
 "skip":["узел",...], "trigger":[y,z], "grip":[[y,z] верх,[y,z] низ], "fore":y,  "button":[y,z] кнопка магазина слева, "nodes":{"slide":"имя узла","mag":"имя узла"}, "tune":{...}}
forward и up: куда в файле смотрят ствол и верх. trigger, grip, fore можно не писать: найдутся сами, проверь их на bok.png. Числа в мм, в осях картинки."""
import sys,os,json,struct,numpy as np
W=os.environ.get('WORK','.')
def glb(f):                                                               # узел -> треугольники в метрах, оси файла
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+n]); B=b[28+n:]; T={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}; K=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
    def acc(i):
        a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; t=np.dtype(T[a['componentType']]); k=K[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride') or t.itemsize*k; q=np.lib.stride_tricks.as_strided(np.frombuffer(B,np.uint8)[o:],(a['count'],t.itemsize*k),(st,1)); return np.ascontiguousarray(q).view(t).reshape(-1,k)
    def mat(N):
        if 'matrix' in N: return np.array(N['matrix'],float).reshape(4,4).T
        x,y,z,w=N.get('rotation',[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(N.get('scale',[1,1,1])); M=np.eye(4); M[:3,:3]=R; M[:3,3]=N.get('translation',[0,0,0]); return M
    out={}
    def walk(i,P):
        N=g['nodes'][i]; M=P@mat(N)
        if 'mesh' in N:
            V=[];F=[];c=0
            for p in g['meshes'][N['mesh']]['primitives']: v=acc(p['attributes']['POSITION']).astype(float); f=acc(p['indices']).astype(int).reshape(-1,3) if 'indices' in p else np.arange(len(v)).reshape(-1,3); V.append(v);F.append(f+c);c+=len(v)
            v=np.concatenate(V); v=v if 'skin' in N else v@M[:3,:3].T+M[:3,3]; out[N.get('name',str(i))]=(v,np.concatenate(F))      # у сетки со скелетом положение узла не считается (так в glTF)
        for c in N.get('children',[]): walk(c,M)
    for i in g['scenes'][g.get('scene',0)]['nodes']: walk(i,np.eye(4))
    return out
def ax(s): v=np.zeros(3); v['xyz'.index(s[-1])]=-1 if s[0]=='-' else 1; return v
def field(V3,F3,step):                                                    # то же, что hold.field: щели уже 12 мм закрыты
    from scipy.ndimage import distance_transform_edt as edt,label
    from scipy.spatial import cKDTree
    a,b,c=V3[F3[:,0]],V3[F3[:,1]],V3[F3[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; k=(ar/(step*.5)**2*1.5).astype(int)+1; k=np.minimum(k,400000); i=np.repeat(np.arange(len(F3)),k); r=np.random.default_rng(1).random((len(i),2)); s=r.sum(1)>1; r[s]=1-r[s]; V=a[i]+(b-a)[i]*r[:,:1]+(c-a)[i]*r[:,1:]
    lo=V.min(0)-16; n=np.ceil((V.max(0)+16-lo)/step).astype(int)+1; S=np.ones(n,bool); i=np.round((V-lo)/step).astype(int); S[i[:,0],i[:,1],i[:,2]]=False; D0=edt(S)*step; lab,_=label(D0>6.); out=lab==lab[0,0,0]; ins=edt(~out)*step>6.-step*.25; G=np.where(ins,-edt(ins)*step+step*.5,edt(~ins)*step-step*.5)
    near=np.argwhere(abs(G)<4*step); d,_=cKDTree(V).query(lo+near*step,workers=2); w=G[near[:,0],near[:,1],near[:,2]]; ok=abs(d-abs(w))<1.6*step; G[near[ok][:,0],near[ok][:,1],near[ok][:,2]]=d[ok]*np.sign(w[ok]); return lo,step,G
class Dist:
    def __init__(s,lo,h,G): s.lo,s.h,s.G=np.asarray(lo),h,G
    def __call__(s,P): i=np.round((np.asarray(P,float)-s.lo)/s.h).astype(int); c=np.clip(i,0,np.array(s.G.shape)-1); return np.where((i==c).all(-1),s.G[c[...,0],c[...,1],c[...,2]],99.)
    def side(s,y,z,sg): x=np.arange(0,60,.25)*sg; d=s(np.stack([x,0*x+y,0*x+z],1)); k=np.flatnonzero(d<=0); return float(x[k[-1]]) if len(k) else 0.   # где кончается бок в этой точке
def measure(c,V,D,parts):                                                 # спуск, ось рукояти, цевьё: всё, что не указано
    lo,hi=V.min(0),V.max(0); lg=c.get('kind')=='long'
    if 'trigger' in c: t=np.array(c['trigger'],float)
    else:
        q=[k for k in parts if 'trigger' in k.lower() and 'guard' not in k.lower()]
        if not q: sys.exit('спуск не найден: впиши "trigger":[y,z] по картинке bok.png (середина передней стороны крючка)')
        v=parts[q[0]][0]; z=v[:,2].min()+.42*np.ptp(v[:,2]); b=v[abs(v[:,2]-z)<max(1.5,.05*np.ptp(v[:,2]))]; t=np.array([(b if len(b) else v)[:,1].max(),z])
    if 'grip' in c: a,b=np.array(c['grip'],float)
    else:                                                                 # середина рукояти на нескольких высотах ниже спуска, потом прямая
        P=[]; y=np.arange(t[0]-115,t[0]-12,1.)
        for z in np.arange(t[1]-24,t[1]-72,-4.):
            d=D(np.stack([0*y,y,0*y+z],1))<=0; k=np.flatnonzero(d)
            if len(k)<12: continue
            g=np.split(k,np.flatnonzero(np.diff(k)>3)+1)[-1]              # ближний к спуску кусок, приклад дальше
            if 14<len(g)<75: P.append((y[g].mean(),z))
        if len(P)<4: sys.exit('рукоять не найдена: впиши "grip":[[y,z] верх,[y,z] низ] по картинке bok.png')
        P=np.array(P); m=np.median(np.diff(P[:,0])/np.diff(P[:,1])); m=np.polyfit(P[:,1],P[:,0],1)[0]; z1,z2=t[1]-24,P[-1,1]; y0=P[:,0].mean()-m*P[:,1].mean(); a,b=np.array([m*z1+y0,z1]),np.array([m*z2+y0,z2])
    tilt=np.degrees(np.arctan2(a[0]-b[0],a[1]-b[1])); return t,a,b,tilt
def prepare(cf):
    from PIL import Image,ImageDraw
    c=json.load(open(cf)); O=f"{W}/g/{c['name']}"; os.makedirs(O,exist_ok=True); f,u=ax(c.get('forward','-z')),ax(c.get('up','+y')); A=np.stack([np.cross(f,u),f,u]); P={k:(v@A.T*1000*c.get('scale',1.),t) for k,(v,t) in glb(os.path.expanduser(c['glb'])).items() if k not in c.get('skip',[])}
    if np.linalg.det(A)<0: sys.exit('оси forward и up не сходятся')
    V=np.concatenate([v for v,_ in P.values()]); L=np.ptp(V,axis=0); print('размер, мм: ширина %.0f, длина %.0f, высота %.0f'%tuple(L)); (90<L[1]<1400) or print('  ПЛОХО: длина не похожа на оружие, проверь scale и forward')
    F=[];n=0
    for v,t in P.values(): F.append(t+n); n+=len(v)
    F=np.concatenate(F); st=1.5 if L[1]<330 else 2.5; lo,h,G=field(V,F,st); D=Dist(lo,h,G); t=a=None
    try: t,a,b,tilt=measure(c,V,D,P)
    finally:                                                              # картинка нужна и тогда, когда замеры не нашлись
        k=1600/L[1]; vm=V.min(0)-10; im=Image.new('RGB',(int((L[1]+20)*k),int((L[2]+20)*k)),'white'); d=ImageDraw.Draw(im); px=lambda y,z:((y-vm[1])*k,im.size[1]-(z-vm[2])*k); T=V[F]; T=T[np.argsort(-T[:,:,0].mean(1))]; nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); nr=abs(nr[:,0])/np.maximum(np.linalg.norm(nr,axis=1),1e-9)
        for q,s in zip(T,nr): d.polygon([px(p[1],p[2]) for p in q],fill=(int(120+100*s),)*3)
        for s in range(int(vm[1]//20)*20,int(V[:,1].max())+20,20): d.line([*px(s,vm[2]),*px(s,vm[2]+(L[2]+20))],fill=(190,215,255) if s%100 else (60,110,220)); d.text((px(s,vm[2])[0]+2,2),str(s),fill=(60,110,220))
        for s in range(int(vm[2]//20)*20,int(V[:,2].max())+20,20): d.line([*px(vm[1],s),*px(vm[1]+L[1]+20,s)],fill=(190,215,255) if s%100 else (60,110,220)); d.text((2,px(0,s)[1]+1),str(s),fill=(60,110,220))
        if t is not None: x,y=px(*t); d.ellipse([x-7,y-7,x+7,y+7],fill='red'); d.line([*px(*a),*px(*b)],fill=(230,120,0),width=5)
        im.save(O+'/bok.png')
    z0=t[1]-35; U=np.array([np.sin(np.radians(tilt)),np.cos(np.radians(tilt))]); y0=a[0]+(z0-a[1])*np.tan(np.radians(tilt)); o=np.array([0,y0,z0])                # начало осей: ось рукояти на 35 мм ниже спуска, так заданы все хваты
    D.lo=D.lo-o; np.savez(O+'/f_gun.npz',lo=D.lo/1000,h=h/1000,g=(G/1000).astype(np.float32)); tr=t-o[1:]
    Fv=np.array([0,U[1],-U[0]]); Uv=np.array([0,*U]); s=np.arange(-45,46,.5); q=[s[D(Uv*(-6)+np.outer(s,e))<=0] for e in(np.array([1.,0,0]),Fv)]; w,dp=[float(np.ptp(x)) if len(x) else 30. for x in q]; dia=2*(w+dp)/np.pi
    y=np.arange(-70,tr[0]-14,.5); zz=tr[1]+5; k=y[D(np.stack([0*y,y,0*y+zz],1))<=0]; web=float(k.min()) if len(k) else -15.; lim=-dp/2-14.; web=max(web,lim)
    m=dict(name=c['name'],kind=c.get('kind','pistol'),tilt_grip=float(tilt),dia=round(dia,1),grip=[w,dp],trig=tr.tolist(),web=[0.,web,zz],off=o.tolist(),axes=A.tolist(),scale=c.get('scale',1.),glb=os.path.abspath(os.path.expanduser(c['glb'])),nodes=c.get('nodes',{}),tune=c.get('tune',{}))
    if 'button' in c: b=np.array(c['button'],float)-o[1:]; m['button']=[D.side(b[0],b[1],-1),*b.tolist()]
    m['left']=D.side(tr[0]+34,tr[1]+15,-1) or -w/2; m['right']=D.side(tr[0]+13,tr[1]+11,1) or w/2; m['cheek']=D.side(34,tr[1]+20,-1) or -w/2
    if m['kind']=='long':
        y=c['fore']-o[1] if 'fore' in c else min(tr[0]+235,V[:,1].max()-o[1]-90); z=np.arange(-40,160,.5); k=z[D(np.stack([0*z,0*z+y,z],1))<=0]
        if not len(k): sys.exit('цевьё не найдено: впиши "fore":y по картинке')
        g=np.split(k,np.flatnonzero(np.diff(k)>2)+1)[0]; wd=max(abs(D.side(y,g.mean(),s_)) for s_ in(-1,1)); m['fore']=[float(y),float(g[0]),float(np.ptp(g)),float(wd)]
    B={}
    for role,k in m['nodes'].items():
        v,_t=P[k]; v=v-o; np.savez(f'{O}/{role}.npz',v=v,f=_t); r=v[:,1:]@np.array([U,[U[1],-U[0]]]).T; B[role]=dict(lo=v.min(0).tolist(),hi=v.max(0).tolist(),u=[float(r[:,0].min()),float(r[:,0].max())],f=[float(np.percentile(r[:,1],2)),float(np.percentile(r[:,1],98))])
        lo_,h_,G_=field(v,_t,1.5); np.savez(f'{O}/f_{role}f.npz',lo=lo_/1000,h=h_/1000,g=(G_/1000).astype(np.float32))
    m['box']=B; json.dump(m,open(O+'/gun.json','w'),indent=1); print('рукоять: наклон %.0f°, ширина %.0f, глубина %.0f, обхват как у круга %.0f мм'%(tilt,w,dp,dia)); print('от оси рукояти до спуска %.0f мм (у обычных пистолетов 45–65)'%tr[0]); 'fore' in m and print('цевьё: %.0f мм впереди спуска, высота %.0f, полуширина %.0f'%(m['fore'][0]-tr[0],m['fore'][2],m['fore'][3])); print('СМОТРИ',O+'/bok.png')
def _under(turn):                                                          # левая под цевьём, провёрнута так, что большой лежит на боку, а не торчит вверх (как library.under)
    c,s=np.cos(np.radians(turn)),np.sin(np.radians(turn)); Y=lambda v:[float(v[0]*c-v[2]*s),float(v[1]),float(v[2]*c+v[0]*s)]; n=np.hypot(.3,.95); return dict(T=Y([-.30/n,.95/n,0]),F=Y([.95/n,.30/n,0]),D=Y([0,0,-1.]))
def load(gun):                                                            # для hold.py и act.py: META, как у стволов, описанных руками
    from types import SimpleNamespace as NS
    m=json.load(open(f'{W}/g/{gun}/gun.json')); a=np.radians(m['tilt_grip']); U=np.array([0,np.sin(a),np.cos(a)]); F=np.array([0,np.cos(a),-np.sin(a)]); X=np.array([1.,0,0]); ty,tz=m['trig']; lg=m['kind']=='long'; rot=lambda v,d:np.array([v[0]*np.cos(np.radians(d))-v[1]*np.sin(np.radians(d)),v[0]*np.sin(np.radians(d))+v[1]*np.cos(np.radians(d)),v[2]])
    R=dict(tilt=m['tilt_grip'],at=(U*4-F).tolist(),web=m['web'],thumb=(m['cheek']-11,34,tz+31),dia=m['dia'],down=(min(m['cheek'],-m['grip'][0]/2)-3,32,tz))
    if lg: R.update(shoulder=[.14,-.50,-.05],elbow=[.18,-.32,-.30],spin=35,thumb=(-m['grip'][0]/2-4,36,tz+7),down=(-m['grip'][0]/2-4,36,tz+7))
    M=dict(name=m['name'],kind=m['kind'],dia=m['dia'],trig=(ty,tz),pull=5.,trig_turn=14.,ready=(m['right']+.6,ty+14,tz+12),fits={},R=R,magaxis=U.tolist(),travel=40.,lock=36.,fields={})
    if lg: y,z,hg,wd=m['fore']; M['L']=dict(kind='under',at=(0,y,z),dia=2*(2*wd+hg)/np.pi,like=[24,44,53,22,8],shoulder=[-.20,(y-640)/1000,.0],elbow=[-.34,(y-350)/1000,-.40],**_under(25))
    else: M['L']=dict(kind='over',at=(-4,28,-27),target=(m['left']-1.,ty+36,tz+16),bend=40,snug=2)      # snug=2: только посадка, прижимает шаг LA
    if 'button' in m: M['btn']=(tuple(m['button']),[1,0,0])
    B=m['box']
    if 'mag' in B and not lg:
        g=B['mag']; b,k0,k1=g['u'][0],g['f'][0],g['f'][1]; k=(k0+k1)/2; hw=(g['hi'][0]-g['lo'][0])/2; at=U*b+F*k; M['maglen']=g['u'][1]-b
        M['fits']['L_mag']=dict(at=at,F=np.cos(.84)*F+np.sin(.84)*U,D=np.sin(.84)*F-np.cos(.84)*U,Pc=(4,44,-22),sh=['magf'],pads=dict(index=(U*(b+79)+F*k1,-F,9.),middle=(U*(b+47)+F*(k+6)+X*hw,-X,9.),thumb=(U*(b+57)+F*(k+4)-X*hw,X,9.)),ang=dict(index=[28,30,14],middle=[40,34,18],ring=[56,48,26],pinky=[62,48,26,-2]),th=(24,30,42,20,22),wf=.5,palm=3.)
        M['fits']['L_push']=dict(at=at,F=np.cos(.38)*F+np.sin(.38)*U,D=np.sin(.38)*F-np.cos(.38)*U,Pc=(2,34,-22),sh=['gun'],hands=['R_ready'],ang=dict(index=[8,18,10,5],middle=[8,20,10],ring=[12,24,12,-3],pinky=[16,24,12,-7]),th=(48,8,24,6,8),wf=.7,palm=1.5)
    if 'slide' in B and not lg:
        g=B['slide']; re,top,hw,z=g['lo'][1],g['hi'][2],(g['hi'][0]-g['lo'][0])/2,(g['lo'][2]+2*g['hi'][2])/3; F_=rot((np.cos(-.52),0,np.sin(.52)),22); D_=rot((np.sin(-.52),0,np.cos(.52)),22)
        M['fits']['L_rack']=dict(at=(-9,re+43,top+2),F=F_,D=D_,Pc=(2,64,-20),sh=['gun'],hands=['R_ready'],pads=dict(index=((hw,re+19,z),(-1,0,.12),7.),middle=((hw,re+38,z),(-1,0,.12),7.),ring=((hw,re+56,z),(-1,0,.12),8.),thumb=((-hw,re+13,z),(1,0,-.15),5.)),ang=dict(index=[60,45,22],middle=[62,48,22],ring=[64,48,22],pinky=[62,48,22,-3]),th=(30,15,30,15,20),wf=.35,mw=14.,palm=5.)
    for k,v in m['tune'].items():                                         # правки руками из ствол.json: "tune":{"R":{"roll":10},"L":{"target":[..]}}
        M[k]={**M[k],**v} if isinstance(M.get(k),dict) and isinstance(v,dict) else v
    return NS(META=M,NODES={k:{} for k in m['nodes']})
if __name__=='__main__': prepare(sys.argv[1])
