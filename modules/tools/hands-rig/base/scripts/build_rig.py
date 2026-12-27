"""Сетка руки + скелет + веса в Blender, поза из hand_kit.py, выгрузка .glb и снимки.
blender -b --python build_rig.py -- поза.json папка_вывода [снимок=1] [вторая_рука.glb для снимка]
Сетка: assets/arm_neutral.npz (рука в перчатке, лепка вокруг костей, поза покоя). Правая рука зеркалится сама."""
import bpy,bmesh,sys,os,json,math,numpy as np
from mathutils import Matrix,Vector as V
A=sys.argv[sys.argv.index('--')+1:]; J=json.load(open(A[0])); OUT=A[1]; SHOT=len(A)<3 or A[2]!='0'; SECOND=A[3] if len(A)>3 else None; os.makedirs(OUT,exist_ok=True); D=bpy.data
for o in list(D.objects): D.objects.remove(o)
COL=bpy.context.scene.collection; Z=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/arm_neutral.npz')); BN=[str(x) for x in Z['bn']]; ix={b:i for i,b in enumerate(BN)}; FNG=['index','middle','ring','pinky','thumb']
nz=lambda v:v/np.linalg.norm(v); st=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); L0=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(np.asarray(P,float)-Z['W'])@L0.T
BN.append('strap'); ix['strap']=len(BN)-1; bh,bt=np.r_[loc(Z['bh']),np.zeros((1,3))],np.r_[loc(Z['bt']),[[0,.02,0]]];   # ремешок: своя кость, жёсткий
cmc=loc(Z['cmc']); E=bh[1]; AD=nz(E); W,HM=np.array(J['W']),np.array(J['HM']); w2=lambda P:W+np.asarray(P)@HM
def segd(P,a,b): ab=b-a; h=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-a-h[:,None]*ab,axis=1)
CREASE=np.array([(4,-2),(0,10),(-1,24),(2,38),(7,52),(15,66),(25,78),(34,88)])/1000.   # складка большого на ладони (к большому, вдоль): всё, что по сторону большого, это его подушка (фото живой руки: около половины ширины ладони)
_f=np.linspace(-.002,.088,200); _c=np.stack([np.interp(_f,CREASE[:,1],CREASE[:,0]),_f],1)
for _ in range(60): _c[1:-1]=(_c[:-2]+_c[2:]+2*_c[1:-1])/4
CREASE=_c
def thenar(P):
    """подушка большого едет вместе с первой пястной: от складки посередине ладони нарастает до полной, к запястью затухает"""
    x=P[:,0]-np.interp(P[:,1],CREASE[:,1],CREASE[:,0]); return st(x/THEN[0])*st((.004-P[:,2])/.016)*st((P[:,1]-.014)/THEN[1])*st((.092-P[:,1])/.012)
FOLD=[float(v) for v in os.environ.get('FOLD','.0,.0040,.0008,.0085').split(',')]      # складка в покое, добавка при сгибе; валик в покое, добавка, м
THEN=[float(v) for v in os.environ.get('THEN','.018,.038').split(',')]
def weights(P,kind):
    """сустав гнётся плавно на ширине пальца, соседние пальцы друг друга не тянут, жёсткие накладки целиком на одной кости"""
    w=np.zeros((len(P),len(BN)))
    if kind.startswith('p_'): w[:,ix[kind[2:]]]=1; return w
    if kind in('guard','pad'): w[:,ix['hand']]=1; return w
    up=st(((P-E)@AD)/.075+.5); fo=st((P@AD+.014)/.028)                              # сгиб кожи по центру сустава
    if kind in('arm','sleeve'): w[:,0]=up; w[:,1]=(1-up)*fo; w[:,2]=(1-up)*(1-fo); return w
    w[:,1]=fo; w[:,2]=1-fo
    if kind in('strap','tab','loop'): w[:]=0; w[:,ix['strap']]=1; return w                 # ремешок не тянется: целиком на своей кости
    B=lambda n,i:(bh[ix[f'{n}{i}']],bt[ix[f'{n}{i}']]); DS=np.stack([np.min([segd(P,*B(n,i))-(Z['frad'][k][i]+Z['frad'][k][i+1])/2 for i in range(3)],0) for k,n in enumerate(FNG)],1)
    for k,n in enumerate(FNG):
        own=st((np.min(np.delete(DS,k,1),1)-DS[:,k])/.0015+.5); c=[]; r=Z['frad'][k]
        for i in range(3):
            a,b=B(n,i); x=nz(b-a); y=nz(a-(B(n,i-1)[0] if i else (cmc[k] if k<4 else a-x))); c.append(st(((P-a)@nz(x+y))/(.016 if i else .022)+.5))
        if n=='thumb': a,b=B(n,0); c[0]=st(((P-a)@((b-a)/.049))/.030)
        s=[segd(P,*B(n,i)) for i in range(3)]; g=st(-(np.min(s,0)-r[:3].mean()*1.35)/.004+.5)*own; q2=c[2]*st((s[1]-s[2])/.010+.5); q1=np.maximum(c[1]*st((s[0]-np.minimum(s[1],s[2]))/.010+.5),q2); q0=np.maximum(c[0],q1)*g; q1,q2=q1*g,q2*g
        if n=='thumb' and kind=='glove': q0=np.maximum(q0,thenar(P)*own)
        h=w[:,2].copy(); w[:,ix[n+'0']]=h*(q0-q1); w[:,ix[n+'1']]=h*(q1-q2); w[:,ix[n+'2']]=h*q2; w[:,2]=h*(1-q0)
    return np.maximum(w,0)
def soft(w,f,n=5):
    e=np.array([(q[i],q[(i+1)%3]) for q in f for i in range(3)]); w=w/w.sum(1,keepdims=True); dg=np.maximum(np.bincount(e.ravel(),minlength=len(w)),1)[:,None]
    for _ in range(n): a=np.zeros_like(w); np.add.at(a,e[:,0],w[e[:,1]]); np.add.at(a,e[:,1],w[e[:,0]]); w=.4*w+.6*a/dg
    return w
def mat(n,c,r): m=D.materials.new(n); m.use_nodes=True; b=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return m
M=dict(glove=mat('glove',(.03,.09,.42),.85),facet=mat('glove_facet',(.042,.125,.47),.85),plate=mat('plate',(.10,.10,.12),.55),strap=mat('strap',(.02,.02,.025),.8),skin=mat('skin',(.62,.30,.14),.6),jersey=mat('jersey',(.05,.06,.08),.9),prop=mat('prop',(.18,.18,.19),.5)); MO=list(M)
def low(n,t):
    v,f=Z[n+'_v'],Z[n+'_f']
    if not t or len(f)<=t: return v,f
    me=D.meshes.new('t'); me.from_pydata(v.tolist(),[],f.tolist()); o=D.objects.new('t',me); COL.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=t/len(f); m.use_collapse_triangulate=True; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v=np.array([p.co[:] for p in e.vertices]); f=np.array([tuple(p.vertices) for p in e.polygons]); D.objects.remove(o); return v,f
# ---- скелет в позе покоя, сразу на месте кисти
ad=D.armatures.new('Rig'); rig=D.objects.new('Rig'+J['side'],ad); COL.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT'); par={'fore':'upper','hand':'fore','strap':'fore'}
for i,b in enumerate(BN): e=ad.edit_bones.new(b); e.head,e.tail=w2(bh[i]).tolist(),w2(bt[i]).tolist()
for b in BN[1:]: ad.edit_bones[b].parent=ad.edit_bones[par.get(b) or ('hand' if b[-1]=='0' else b[:-1]+str(int(b[-1])-1))]
bpy.ops.object.mode_set(mode='OBJECT')
TEND=[float(x) for x in os.environ.get('TEND','.0135,.004').split(',')]      # сухожилия у запястья: толщина с кожей, натяг наружу, м
HIDE=float(os.environ.get('HIDE','1.')); KNUCK=float(os.environ.get('KNUCK','.0025'))      # насколько прячется основание большого под ладонью; насколько выпирает согнутый средний сустав, м
STRAP=float(os.environ.get('STRAP','.008'))      # ремешок сдвинут к предплечью: вместе с краем манжеты: между ним и основанием большого видно запястье
def build(name,parts):
    vs,fs,mi,ws,c=[],[],[],[],0
    for k,m,t in parts: v,f=low(k,t); v=loc(v); v=v-np.array([0,1,0])*(STRAP if k in('strap','tab','loop') else STRAP*st((-.002-v[:,1:2])/.014) if k=='glove' else 0); w=weights(v,k); w=soft(w,f) if k=='glove' else w; vs.append(v); ws.append(w); fs+=[tuple(int(i)+c for i in q) for q in f]; mi+=[MO.index(m)]*len(f); c+=len(v)
    X=w2(np.concatenate(vs)); wt=np.concatenate(ws); wt[wt<.02]=0; np.put_along_axis(wt,np.argsort(-wt,1)[:,4:],0,1); wt[wt.sum(1)<1e-6,ix['hand']]=1; wt/=wt.sum(1,keepdims=True); me=D.meshes.new(name); me.from_pydata(X.tolist(),[],fs); [me.materials.append(M[m]) for m in MO]; me.polygons.foreach_set('material_index',mi)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=D.objects.new(name,me); COL.objects.link(o); o.parent=rig
    for i,b in enumerate(BN):
        g=o.vertex_groups.new(name=b)
        for j in np.nonzero(wt[:,i])[0]: g.add([int(j)],float(wt[j,i]),'REPLACE')
    me.polygons.foreach_set('use_smooth',[MO[i] in('glove','strap') for i in mi]); o.modifiers.new('Armature','ARMATURE').object=rig; return o
glove=build('Glove',[('glove','glove',int(os.environ.get('GTRI','18000'))),('guard','plate',620),('pad','plate',150)]+[(k[:-2],'plate',140) for k in Z.files if k.startswith('p_') and k.endswith('_v')]); build('Strap',[('strap','strap',900),('tab','plate',150),('loop','strap',120)]) if os.environ.get('GEAR','1')!='0' else None; build('Forearm',[('arm','skin',0),('sleeve','jersey',0)])
# ---- поза: каждая кость ставится жёстко, длины не меняются
def rest_frames(n):
    p=np.stack([bh[ix[f'{n}{i}']] for i in range(3)]+[bt[ix[f'{n}2']]]); o=[]
    for i in range(3):
        x=nz(p[i+1]-p[i])
        if n=='thumb': d=np.array([.6,0,.8])
        else: ax=nz(np.array([1,dict(index=-.05,middle=0,ring=.04,pinky=.09)[n],0])); d=np.cross(x,ax); d=d if d[2]>0 else -d
        d=nz(d-x*(d@x)); o.append(np.stack([x,d,np.cross(x,d)],1))
    return o
def put(b,R,head):                                           # R в мире, head в мире
    pb=rig.pose.bones[b]; pb.matrix=Matrix.Translation(V(np.asarray(head).tolist()))@(Matrix(R.tolist())@rig.data.bones[b].matrix_local.to_3x3()).to_4x4(); bpy.context.view_layer.update()
def turn(a,b): return np.array(V(a.tolist()).rotation_difference(V(b.tolist())).to_matrix())
bpy.context.view_layer.update(); S,Ew=np.array(J['shoulder']),np.array(J['elbow']); put('upper',turn(w2(bt[0])-w2(bh[0]),Ew-S),S); put('fore',turn(w2(bt[1])-w2(bh[1]),W-Ew),Ew); put('hand',np.eye(3),W); put('strap',np.array(Matrix(turn(w2(bt[1])-w2(bh[1]),W-Ew).tolist()).to_quaternion().slerp(Matrix.Identity(3).to_quaternion(),.5).to_matrix()),W)   # поворот ровно на половину сгиба
def pose_finger(n,pts,fr):
    for i,R0 in enumerate(rest_frames(n)): put(f'{n}{i}',HM.T@(np.array(fr[i])@R0.T)@HM,pts[i])
for n in FNG: pose_finger(n,J['points'][n],J['frames'][n])
err=max(np.linalg.norm(np.array(rig.pose.bones[f'{n}{i}'].head[:])-np.array(J['points'][n][i])) for n in FNG for i in range(3)); print('СКЕЛЕТ суставы мимо расчёта, мм: %.3f'%(err*1000))
# ---- мякоть: где ладонь прижата, кожа ложится по предмету (форма «press», действует поверх скелета, уходит в .glb)
def sd(P,shapes=None):
    d=np.full(len(P),9.)
    for s in (J['shapes'] if shapes is None else shapes):
        if s['type']=='capsule': a,b=np.array(s['a']),np.array(s['b']); q=segd(P,a,b)-s['r']
        elif s['type']=='sphere': q=np.linalg.norm(P-np.array(s['c']),axis=1)-s['r']
        elif s['type']=='torus': n=nz(np.array(s['n'])); v=P-np.array(s['c']); y=v@n; q=np.hypot(np.linalg.norm(v-y[:,None]*n,axis=1)-s['R'],y)-s['r']
        else: v=np.abs((P-np.array(s['c']))@np.array([nz(np.array(x)) for x in s['axes']]).T)-np.array(s['half'])+s.get('round',0); q=np.linalg.norm(np.maximum(v,0),axis=1)+np.minimum(v.max(1),0)-s.get('round',0)
        d=np.minimum(d,q)
    return d
FILL=float(os.environ.get('FILL','.002'))      # насколько мягко сливаются кости и мышцы под кожей, м
SOFT=int(os.environ.get('SOFT','300'))
BUMP=[float(x) for x in os.environ.get('BUMP','.0025,.0012,42,.008').split(',')]      # основание первой пястной: высота бугорка, впадинка за ним на запястье, м; на сколько градусов от бокового края кисти повёрнут к ТЫЛУ (со стороны ладони кость закрыта мышцей и не видна); где на кости, м
CUTB=float(os.environ.get('CUTB','.0015')); WAIST=[float(x) for x in os.environ.get('WAIST','.02,.11').split(',')]; BASE=float(os.environ.get('BASE','.0148')); EDGE=[float(x) for x in os.environ.get('EDGE','.0110,.003,.006').split(',')]; THR=float(os.environ.get('THR','.0114')); BEL=[float(x) for x in os.environ.get('BEL','.0130,.004').split(',')]
def flatten(o,lim=float(os.environ.get('LIM','.03'))):
    sh=J['shapes'][:len(J['shapes'])-J.get('moving',0)]; bpy.context.view_layer.update(); me=o.data; R=np.array([v.co[:] for v in me.vertices]); w=np.zeros((len(R),len(BN)))
    for v in me.vertices:
        for g in v.groups: w[v.index,g.group]=g.weight
    X=np.array([np.array(rig.matrix_world@rig.pose.bones[b].matrix@rig.data.bones[b].matrix_local.inverted()) for b in BN]); A=np.einsum('vb,bij->vij',w,X); P=np.einsum('vij,vj->vi',A[:,:3,:3],R)+A[:,:3,3]; q=(P-W)@HM.T; cu=J.get('cup',{}); an=np.radians(np.interp(-q[:,0],(-.0015,.0185,.0365),(0,cu.get('ring',0),cu.get('pinky',0)))); y,z=q[:,1]-.032,q[:,2]-.003; hw=w[:,ix['hand']]*(y>0)      # прогиб ладони: тыл и щитки опускаются вместе с пястными костями
    Q=P+(np.stack([0*y,y*np.cos(an)+z*np.sin(an)-y,z*np.cos(an)-y*np.sin(an)-z],1)*hw[:,None])@HM
    for _ in range(6):
        d=sd(Q,sh); i=np.nonzero(d<.0001)[0]
        if not len(i): break
        g=np.stack([sd(Q[i]+e,sh)-sd(Q[i]-e,sh) for e in np.eye(3)*2e-4],1); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); Q[i]+=g*(.00015-d[i])[:,None]
    # натянутая кожа: у основания большого и в перепонке сетка стягивается как плёнка, но не глубже костей
    gi=np.array(sorted({v for p in me.polygons if p.material_index==MO.index('glove') for v in p.vertices})); inn=np.zeros(len(R),bool); inn[gi]=1; ed=np.array([e.vertices[:] for e in me.edges]); ed=ed[inn[ed[:,0]]&inn[ed[:,1]]]; dg=np.maximum(np.bincount(ed.ravel(),minlength=len(R)),1)[:,None]
    th,im=np.array(J['points']['thumb']),np.array(J['points']['index'][0]); bone=[(th[0],th[1],BASE,THR),(th[1],th[2],THR,.0116),(W+np.array([.0125,.033,.002])@HM,im,.0085,.0112),(W+np.array([.0025,.036,.004])@HM,np.array(J['points']['middle'][0]),.0095,.0112)]
    # мышцы: брюшко толстеет, когда большой палец или мизинец его укорачивает (объём прежний), и поднимает кожу изнутри
    T0=np.array([.6,0,.8]); lo=lambda *p:W+np.array(p)@HM; dv=lambda n,i:np.array(J['frames'][n][i])[:,1]@HM; mus=[]
    def belly(a,b,a0,b0,r0,r1,r2,out):
        k=float(np.clip(np.sqrt(np.linalg.norm(b0-a0)/max(np.linalg.norm(b-a),1e-6)),.85,1.3)); m=(a+b)/2+out; mus.extend([(a,m,r0,r1*k),(m,b,r1*k,r2)]); return k
    k1=belly(lo(.010,.026,-.014),th[1]-dv('thumb',0)*.008,np.array([.010,.026,-.014]),bh[ix['thumb1']]-nz(T0)*.008,.008,BEL[0],.0100,-(HM[2]*.5+dv('thumb',0)*.5)*BEL[1])                       # возвышение большого пальца
    k2=belly(lo(-.024,.014,-.010),np.array(J['points']['pinky'][0])-HM[2]*.007,np.array([-.024,.014,-.010]),bh[ix['pinky0']]-np.array([0,0,.007]),.008,.0135,.0085,-HM[2]*.004)              # возвышение мизинца
    k3=belly((th[0]+th[1])/2,im,(bh[ix['thumb0']]+bh[ix['thumb1']])/2,bh[ix['index0']],.007,.0085,.006,HM[2]*.001)                                                                     # тыльная между большим и указательным
    fl=float(np.clip(1-np.linalg.norm(th[1]-W-np.array([.0556,.0686,-.0277])@HM)/.045,0,1)); mus[-2]=mus[-2][:2]+tuple(x*(.55+.45*fl) for x in mus[-2][2:]); mus[-1]=mus[-1][:2]+tuple(x*(.55+.45*fl) for x in mus[-1][2:])                     # большой ушёл под ладонь: мышца распластана
    # край мякоти: натянут от сустава большого до сустава запястья
    ex=th[1]-W; ex/=np.linalg.norm(ex); eu=-HM[2]*.75+HM[0]*.65; eu-=ex*(eu@ex); eu/=np.linalg.norm(eu); wb=lo(.013,-.001,-.007)+eu*EDGE[1]; we=th[0]*.12+th[1]*.88+eu*.001; wm=wb*.5+we*.5+eu*EDGE[2]
    mus.extend([(wb,wm,EDGE[0],EDGE[0]*.95),(wm,we,EDGE[0]*.95,.0095)])
    # сухожилия длинной отводящей и короткого разгибателя: мост от запястья к пястной большого, натягивается, когда палец уходит под ладонь
    under=float(max(np.clip((J['angles']['thumb'][1]-15)/45,0,1),np.clip((J['angles']['thumb'][2]-16)/32,0,1))); xa=th[1]-th[0]; oa=lo(.0205,-.010,-.003); oc=th[0]*.45+th[1]*.55+dv('thumb',0)*.0015; ob=oa*.5+oc*.5+nz(HM[0]*.8+HM[2]*.2)*TEND[1]*under; tr=TEND[0]*(.8+.2*under)
    mus.extend([(oa,ob,tr,tr),(ob,oc,tr,tr*.95)])
    global MUS; MUS=list(mus)
    print('МЫШЦЫ толще в покое в %.2f / %.2f / %.2f раза'%(k1,k2,k3)); bone=bone[:4]+mus
    cut=lambda x,a,b:np.clip((b-x)/(b-a),0,1)**2*(3-2*np.clip((b-x)/(b-a),0,1)); web=(th[1]*.6+im*.4); tight=np.maximum(cut(segd(Q,th[0],th[1]),.021,.034),cut(segd(Q,th[1],web),.018,.032))*inn; near=np.max([cut(segd(Q,a_,b_),max(r0,r1)*.9,max(r0,r1)+.004) for a_,b_,r0,r1 in mus],0)*inn*(1-tight); Q0=Q.copy()
    tight*=1-cut(segd(Q,th[1]*.55+th[2]*.45,th[2]),.0125,.026)                             # плёнка перепонки не стягивает саму фалангу
    ib=W+np.array([.0125,.033,.002])@HM; mid=(th[0]+th[1])/2; soft_=np.max([cut(segd(Q,a_,b_),x,y) for a_,b_,x,y in((mid,im,.012,.034),(ib,im,.012,.030),(web,im,.014,.034),(mid,ib,.012,.030))],0)*inn; hp=np.array(sorted({v for p in me.polygons if MO[p.material_index]=='plate' for v in p.vertices})); hp=hp[w[hp,ix['hand']]>.99]; kp=__import__('mathutils').kdtree.KDTree(len(hp)); [kp.insert(V(Q[v].tolist()),int(v)) for v in hp]; kp.balance(); free=np.ones(len(Q))
    for v in gi: free[v]=1-float(cut(np.array(kp.find(V(Q[v].tolist()))[2]),.005,.014))                                      # под жёсткими щитками кожа не проседает
    soft_*=free; tight=tight*(.15+.85*free)
    for it in range(110):
        if it==70: bone=[(a_,b_,r0*q_,r1*q_) for (a_,b_,r0,r1),q_ in zip(bone[:4],(1.,1.,.86,.86))]+[(a_,b_,r0*.9,r1*.9) for a_,b_,r0,r1 in mus]; tight=np.maximum(tight,.8*soft_)      # последний проход: кожа перекатывается через ребро кости мягко
        a=np.zeros_like(Q); np.add.at(a,ed[:,0],Q[ed[:,1]]); np.add.at(a,ed[:,1],Q[ed[:,0]]); Q=Q+(a/dg-Q)*(.5*tight+.12*near)[:,None]
        # кости и мышцы: одна мягкая масса (гладкое объединение), впадины между ними заполнены, стыков не видно
        ac=np.nonzero((tight+near)>0)[0]; X_=Q[ac]; dd_=[];nn_=[]
        for a_,b_,r0,r1 in bone:
            ab=b_-a_; h=np.clip((X_-a_)@ab/(ab@ab),0,1); v=X_-a_-h[:,None]*ab; l=np.linalg.norm(v,axis=1); dd_.append(l-r0-(r1-r0)*h); nn_.append(v/np.maximum(l,1e-6)[:,None])
        G_=[(i_,) for i_ in range(4)]+[(i_,i_+1) for i_ in range(4,len(bone),2)]; D_=[];N_=[]
        for g_ in G_:
            c_=np.stack([dd_[i_] for i_ in g_]); b_i=c_.argmin(0); n_=np.stack([nn_[i_] for i_ in g_]); e_=np.exp(-(c_-c_.min(0))/.002); e_/=e_.sum(0); D_.append(c_.min(0)); N_.append((n_*e_[...,None]).sum(0))
        D_,N_=np.stack(D_),np.stack(N_); mn=D_.min(0); e_=np.exp(-(D_-mn)/FILL); tot=e_.sum(0); f_=mn-FILL*np.log(tot); g=(N_*(e_/tot)[...,None]).sum(0); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),.35); Q[ac]=X_+g*(np.maximum(-f_,0)*.6)[:,None]
        d=sd(Q,sh); j_=np.nonzero((d<.0001)&((tight+near)>0))[0]
        if len(j_): g=np.stack([sd(Q[j_]+e,sh)-sd(Q[j_]-e,sh) for e in np.eye(3)*2e-4],1); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); Q[j_]+=g*(.00015-d[j_])[:,None]
    # впадины у большого затягиваются как натянутая плёнка: кожа идёт только НАРУЖУ от своей формы (внутрь не больше CUTB), поэтому палец не худеет
    ts=[(th[0]*.75+W*.25,th[1]),(mus[0][0],mus[0][1]),(mus[1][0],mus[1][1]),(mid,ib),(web,ib),(wb,wm),(wm,we),(oa,ob),(ob,oc)]; zone=np.max([cut(segd(Q,a_,b_),.016,.034) for a_,b_ in ts],0)*inn*free*cut((Q-W)@HM[2],-.002,.010); zone*=(1-cut((Q-W)@HM[1],-.006,.004))*(1-cut(segd(Q,th[1]*.45+th[2]*.55,th[2]),.012,.026))
    ez_=ed[(zone[ed[:,0]]>0)|(zone[ed[:,1]]>0)]; zi=np.nonzero(zone>0)[0]; fn=np.zeros_like(Q)
    for p in me.polygons:
        c_=Q[list(p.vertices)]; n_=np.cross(c_[1]-c_[0],c_[2]-c_[0]) if len(c_)==3 else np.cross(c_[2]-c_[0],c_[3]-c_[1])
        for v in p.vertices: fn[v]+=n_
    for _ in range(6): a=np.zeros_like(fn); np.add.at(a,ed[:,0],fn[ed[:,1]]); np.add.at(a,ed[:,1],fn[ed[:,0]]); fn=fn+a/dg
    fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); Qr=Q.copy(); girth=lambda Z:float(np.mean(segd(Z[ring_],th[0],th[1]))*1000); hh=((Q0-th[0])@(th[1]-th[0]))/((th[1]-th[0])@(th[1]-th[0])); ring_=np.nonzero((segd(Q0,th[0],th[1])<.022)&(hh>.35)&(hh<.95)&inn)[0]
    for it in range(SOFT):
        a=np.stack([np.bincount(ez_[:,0],Q[ez_[:,1],c_],len(Q))+np.bincount(ez_[:,1],Q[ez_[:,0],c_],len(Q)) for c_ in range(3)],1); Q[zi]+=(a[zi]/dg[zi]-Q[zi])*(.5*zone[zi])[:,None]
        o_=((Q[zi]-Qr[zi])*fn[zi]).sum(1); Q[zi]+=fn[zi]*np.maximum(-CUTB-o_,0)[:,None]
        if it%5 and it<SOFT-5: continue
        d=sd(Q[zi],sh); k_=np.nonzero(d<.0001)[0]; j_=zi[k_]
        if len(j_): g=np.stack([sd(Q[j_]+e,sh)-sd(Q[j_]-e,sh) for e in np.eye(3)*2e-4],1); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); Q[j_]+=g*(.00015-d[k_])[:,None]
    # лёгкая талия: между суставами палец чуть уже, у суставов прежний; сторону, лежащую на предмете, не трогаем
    air=np.clip(sd(Q,sh)/.003,0,1)*inn
    for i_,amp in((0,WAIST[0]),(1,WAIST[1])):
        a_,b_=th[i_],th[i_+1]; ab=b_-a_; h=(Q-a_)@ab/(ab@ab); v=Q-a_-h[:,None]*ab; l=np.linalg.norm(v,axis=1); k=np.sin(np.pi*np.clip((h-.12)/.80,0,1))**2*cut(l,.018,.027)*air
        if i_==0: u_=a_+ab*.5-(ib+im)/2; u_-=ab*(u_@ab)/(ab@ab); u_/=np.linalg.norm(u_); k*=np.clip((v@u_)/np.maximum(l,1e-6)+.15,0,1)               # пястная: только наружный край, мякоть ладони полная
        Q-=v*(amp*k)[:,None]
    # складочка у запястья при сильном сгибе: дополнительно разглаживаем полосу перед ремешком со стороны большого
    ud=nz(HM[0]*.9-HM[2]*.45); f_=(Q-W)@HM[1]; pq=(Q-W)-f_[:,None]*HM[1]; pn=pq/np.maximum(np.linalg.norm(pq,axis=1),1e-6)[:,None]; z3=cut(f_,.024,.036)*(1-cut(f_,-.016,-.006))*cut(np.degrees(np.arccos(np.clip(pn@ud,-1,1))),70,110)*air*free
    for it in range(60):
        a=np.stack([np.bincount(ed[:,0],Q[ed[:,1],c_],len(Q))+np.bincount(ed[:,1],Q[ed[:,0],c_],len(Q)) for c_ in range(3)],1); Q=Q+(a/dg-Q)*((.5 if it%2==0 else -.45)*z3)[:,None]
    # основание первой пястной (сустав с костью-трапецией): бугорок сидит на самой кости и ходит вместе с ней; за ним, уже на запястье, край заходит внутрь
    ab=nz(th[1]-th[0]); pr=lambda x:nz(x-ab*(x@ab)); dr=np.radians(BUMP[2]); ud=nz(HM[0]*np.cos(dr)+HM[2]*np.sin(dr)); u_=pr(ud)
    v=Q-th[0]; h=v@ab; r_=v-h[:,None]*ab; l=np.maximum(np.linalg.norm(r_,axis=1),1e-6); n_=r_/l[:,None]; ang=np.degrees(np.arccos(np.clip(n_@u_,-1,1))); f_=(Q-W)@HM[1]; keep=1-cut(f_,-.004,.003); ok_=air*free*keep*cut(l,.026,.036)
    b_=np.exp(-((h-BUMP[3])/np.where(h>BUMP[3],.0135,.0105))**2)*cut(ang,25,80)*ok_
    pq=(Q-W)-f_[:,None]*HM[1]; pl_=np.maximum(np.linalg.norm(pq,axis=1),1e-6); pn=pq/pl_[:,None]; q_=np.exp(-((f_-.0045)/.0075)**2)*cut(np.degrees(np.arccos(np.clip(pn@ud,-1,1))),25,75)*air*free*keep
    s_=max(np.clip((J['angles']['thumb'][1]-15)/45,0,1),np.clip((J['angles']['thumb'][2]-16)/32,0,1)); hid=1-HIDE*s_*s_*(3-2*s_); b_=b_*hid; q_=q_*np.clip((hid-.25)/.75,0,1)     # палец ушёл под ладонь: основание огибает кисть, прячется вглубь, шишки почти нет
    kn=np.clip((J['angles']['thumb'][3]-4)/22,0,1); e1,e2=nz(th[1]-th[0]),nz(th[2]-th[1]); kd=nz(nz(e1-e2+1e-9)*.6+dv('thumb',0)*.8); v1=Q-th[1]; l1=np.maximum(np.linalg.norm(v1,axis=1),1e-6); k_=np.exp(-(((v1@nz(e1+e2))/.010)**2))*cut(np.degrees(np.arccos(np.clip(v1@kd/l1,-1,1))),25,80)*cut(l1,.022,.030)*air      # зато следующий сустав согнут и выпирает наружу
    Q+=n_*(BUMP[0]*b_)[:,None]-pn*(BUMP[1]*q_)[:,None]+kd*(KNUCK*kn*k_)[:,None]; bl=(th[0]+ab*BUMP[3]+u_*.016-W)@HM.T*1000
    print('БУГОРОК основания большого: центр в осях кисти (к большому, вдоль, наружу) %.1f %.1f %.1f мм, высота до %.1f, впадинка до %.1f мм'%(*bl,BUMP[0]*b_.max()*1000,BUMP[1]*q_.max()*1000))
    z2=np.max([cut(segd(Q,a_,b_),.024,.040) for a_,b_ in((W*.7+th[0]*.3,th[0]),(th[0],th[1]),(mid,im))],0)*air*free         # мелкие складочки: короткое сглаживание без усадки
    for it in range(24):
        a=np.stack([np.bincount(ed[:,0],Q[ed[:,1],c_],len(Q))+np.bincount(ed[:,1],Q[ed[:,0],c_],len(Q)) for c_ in range(3)],1); Q=Q+(a/dg-Q)*((.5 if it%2==0 else -.47)*z2)[:,None]
    # лишние рёбра и вмятины на ладони и у основания большого: впадины заполняются, гребни чуть опускаются; крупная форма и складка (рисуется ниже) остаются
    IRON=[float(x) for x in os.environ.get('IRON','130,.006,.003,3').split(',')]; rl=(R-W)@HM.T; f0=rl[:,1]
    zi_=np.maximum(np.clip((.004-rl[:,2])/.010,0,1)*st((.088-f0)/.014),np.max([cut(segd(Q,a_,b_),.022,.036) for a_,b_ in((th[0],th[1]),(mid,im))],0))*st((f0+.004)/.012)*inn*free*(1-cut(segd(Q,th[1]*.35+th[2]*.65,th[2]),.012,.024))
    zi_*=np.clip((sd(Q,sh)-.0015)/.0065,0,1)*(1-.75*cut(segd(Q,th[1],im),.012,.026)) if sh else 1.      # у самого предмета и в перепонке кожа уже прижата: там не утюжим, иначе она комкается
    adj=lambda X:np.stack([np.bincount(ed[:,0],X[ed[:,1],c_],len(X))+np.bincount(ed[:,1],X[ed[:,0],c_],len(X)) for c_ in range(3)],1)/dg
    for rnd in range(int(IRON[3])):
        S_=Q.copy()
        for it in range(int(IRON[0])): S_+=(adj(S_)-S_)*(.6*(zi_>0)*np.minimum(1,zi_*2))[:,None]
        nn=np.zeros_like(Q)
        for p in me.polygons:
            c_=S_[list(p.vertices)]; n_=np.cross(c_[1]-c_[0],c_[2]-c_[0]) if len(c_)==3 else np.cross(c_[2]-c_[0],c_[3]-c_[1])
            for v in p.vertices: nn[v]+=n_
        nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12); h_=((S_-Q)*nn).sum(1)
        big=h_.copy()
        for it in range(40): big=big+.6*((np.bincount(ed[:,0],big[ed[:,1]],len(big))+np.bincount(ed[:,1],big[ed[:,0]],len(big)))/dg[:,0]-big)      # общая усадка: её возвращаем, чтобы подушка не худела
        Q+=nn*(np.clip(h_-np.minimum(big,0),-IRON[2],IRON[1])*zi_)[:,None]
        d=sd(Q,sh); j_=np.nonzero((d<.0001)&(zi_>0))[0]
        if len(j_): g=np.stack([sd(Q[j_]+e,sh)-sd(Q[j_]-e,sh) for e in np.eye(3)*2e-4],1); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); Q[j_]+=g*(.00015-d[j_])[:,None]
    for it in range(10): Q+=(adj(Q)-Q)*((.5 if it%2==0 else -.47)*zi_)[:,None]
    # подушка большого: чем дальше он зашёл поперёк ладони, тем толще валик и глубже складка по его границе (мясо не исчезает, а собирается)
    rl=(R-W)@HM.T; q_t=J['angles']['thumb']; opp=float(np.clip((q_t[1]-12+.5*max(0,24-q_t[0]))/45,0,1))**1.6; xc=rl[:,0]-np.interp(rl[:,1],CREASE[:,1],CREASE[:,0]); face=np.clip((.002-rl[:,2])/.014,0,1)*inn*free*st((rl[:,1]-.004)/.016)*st((.090-rl[:,1])/.016)
    nq=np.zeros_like(Q)
    for p in me.polygons:
        c_=Q[list(p.vertices)]; n_=np.cross(c_[1]-c_[0],c_[2]-c_[0]) if len(c_)==3 else np.cross(c_[2]-c_[0],c_[3]-c_[1])
        for v in p.vertices: nq[v]+=n_
    for _ in range(8): a=np.zeros_like(nq); np.add.at(a,ed[:,0],nq[ed[:,1]]); np.add.at(a,ed[:,1],nq[ed[:,0]]); nq=nq+a/dg
    nq/=np.maximum(np.linalg.norm(nq,axis=1,keepdims=True),1e-12); fo_=[v_*(.5 if sh else 1.) for v_ in FOLD]; gr=(fo_[0]+fo_[1]*opp)*np.exp(-(xc/.0045)**2); bl_=(fo_[2]+fo_[3]*opp)*np.exp(-((xc-.015)/np.where(xc>.015,.014,.0095))**2)*st((rl[:,1]-.006)/.022)*np.clip(sd(Q,sh)/.008,0,1)
    Q+=nq*((bl_-gr)*face)[:,None]
    for it in range(6): a=np.stack([np.bincount(ed[:,0],Q[ed[:,1],c_],len(Q))+np.bincount(ed[:,1],Q[ed[:,0],c_],len(Q)) for c_ in range(3)],1); Q=Q+(a/dg-Q)*((.5 if it%2==0 else -.47)*(face>0)*(np.abs(xc)<.03))[:,None]
    for it in range(12):                                                                 # последнее прижатие: после всех сглаживаний кожа снова снаружи предмета, сдвиг растекается на соседей
        d=sd(Q,sh); j_=np.nonzero((d<.0001)&inn)[0]
        if not len(j_): break
        g=np.stack([sd(Q[j_]+e,sh)-sd(Q[j_]-e,sh) for e in np.eye(3)*2e-4],1); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); Q[j_]+=g*(.00015-d[j_])[:,None]
    def flesh(Z,i):
        a_,b_=th[i],th[i+1]; h=((Q0-a_)@(b_-a_))/((b_-a_)@(b_-a_)); return ' '.join('%.1f'%(1000*np.mean(segd(Z[q_],a_,b_))) if len(q_) else '-' for q_ in[np.nonzero((segd(Q0,a_,b_)<.020)&(h>x_)&(h<=x_+.2)&inn)[0] for x_ in(0,.2,.4,.6,.8)])
    print('ТОЛЩИНА фаланги большого между суставами, мм: до [%s] стало [%s]'%(flesh(Q0,1),flesh(Q,1)))
    pf=lambda Z:' '.join('%.1f'%(1000*np.mean(segd(Z[b_],th[0],th[1]))) if len(b_) else '-' for b_ in[np.nonzero((segd(Q0,th[0],th[1])<.024)&(hh>x_)&(hh<=x_+.15)&inn)[0] for x_ in(.05,.2,.35,.5,.65,.8)])
    print('ТОЛЩИНА от запястья к суставу, мм: до [%s] стало [%s]'%(pf(Q0),pf(Q)))
    print('КОЖА над костью большого: до мышц %.1f, с мышцами %.1f, в конце %.1f мм; тоньше всего %.1f; впадина заполнена до %.1f мм'%(girth(Q0),girth(Qr),girth(Q),segd(Q[ring_],th[0],th[1]).min()*1000,max(((Q[zi]-Qr[zi])*fn[zi]).sum(1).max(),0)*1000))
    pl=[(x.name,{v for p in me.polygons if MO[p.material_index]=='plate' for v in p.vertices}) for x in[o]][0][1]; mv=Q-Q0; tb=[k for k in ('thumb0','thumb1') if k in ix]
    for b in tb:                                                                         # накладка едет вместе с кожей под ней, целиком
        q=np.array([v for v in pl if w[v,ix[b]]>.99],int)
        if len(q): c_=Q0[q].mean(0); nb=gi[np.argsort(np.linalg.norm(Q0[gi]-c_,axis=1))[:14]]; i_=int(b[-1]); a_,ab=th[i_],th[i_+1]-th[i_]; n_=c_-a_-ab*((c_-a_)@ab/(ab@ab)); n_/=np.linalg.norm(n_); Q[q]+=n_*(mv[nb].mean(0)@n_)      # только от кости или к кости: вбок накладка не скользит
    pa=np.array(sorted(pl)); pa=pa[(w[pa,ix['hand']]>.99)&(((Q[pa]-W)@HM.T)[:,1]>.078)]; kd=__import__('mathutils').kdtree.KDTree(len(pa)); [kd.insert(V(Q[v].tolist()),int(v)) for v in pa]; kd.balance()     # под жёсткими щитками кожа поджата и не просвечивает
    for v in gi:
        if ((Q[v]-W)@HM.T)[2]>-.004: dd=kd.find(V(Q[v].tolist()))[2]; Q[v]-=HM[2]*.0018*float(cut(np.array(dd),.004,.009))
    print('КОЖА натянута: сдвиг до %.1f мм'%(np.linalg.norm(mv,axis=1).max()*1000))
    m=Q-P; n=np.linalg.norm(m,axis=1,keepdims=True); m*=np.minimum(1,lim/np.maximum(n,1e-9)); o.shape_key_add(name='Basis'); k=o.shape_key_add(name='press'); k.value=1; k.data.foreach_set('co',(R+np.linalg.solve(A[:,:3,:3],m[...,None])[...,0]).ravel()); print('МЯКОТЬ сдвинуто вершин %d, самый большой сдвиг %.1f мм'%((n>1e-5).sum(),n.max()*1000))
flatten(glove)
def even(v,g,f,size):
    """ровная крупная сетка: точки через равное расстояние size (м), вокруг каждой свой участок, грани соединяют соседние участки. Без длинных клиньев, которые даёт DECIMATE"""
    ed=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); ue,inv=np.unique(ed,axis=0,return_inverse=True); inv=inv.ravel(); n=len(v); nf=len(f); m0,m1,m2=n+inv[:nf],n+inv[nf:2*nf],n+inv[2*nf:]      # каждая грань делится на 4: участкам нужен запас точек
    v=np.concatenate([v,v[ue].mean(1)]); g=np.concatenate([g,g[ue].mean(1)]); f=np.concatenate([np.stack(q_,1) for q_ in((f[:,0],m0,m2),(m0,f[:,1],m1),(m2,m1,f[:,2]),(m0,m1,m2))]); n=len(v)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); vn=np.zeros((n,3)); ar=np.zeros(n); fa=np.linalg.norm(fn,axis=1)
    for i in range(3): np.add.at(vn,f[:,i],fn); np.add.at(ar,f[:,i],fa)
    vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-15); rs=np.random.RandomState(3); r_=size*.80; grid={}; seeds=[]; cell=np.floor(v/r_).astype(int); rr=(r_*(1-.55*st((g[:,1]-.75)/.2)))**2 if g.shape[1]>len(BN) and g[:,ix['strap']].max()<.5 else np.full(n,r_*r_);      # край манжеты тонкий: там точки чаще, иначе кромка рваная
    near=[(a_,b_,c_) for a_ in(-1,0,1) for b_ in(-1,0,1) for c_ in(-1,0,1)]
    for i in rs.permutation(n):
        c=tuple(cell[i]); ok=True
        for h in near:
            for j in grid.get((c[0]+h[0],c[1]+h[1],c[2]+h[2]),()):
                if ((v[i]-v[j])**2).sum()<rr[i] and vn[i]@vn[j]>.2: ok=False; break
            if not ok: break
        if ok: grid.setdefault(c,[]).append(i); seeds.append(i)
    seeds=np.array(seeds); e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); el=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)
    for k in range(9):
        d=np.full(n,9.); lab=np.full(n,-1); d[seeds]=0; lab[seeds]=np.arange(len(seeds))
        for _ in range(60):
            c=d[e[:,0]]+el; z=np.nonzero(c<d[e[:,1]]-1e-12)[0]
            if not len(z): break
            z=z[np.argsort(-c[z],kind='stable')]; d[e[z,1]]=c[z]; lab[e[z,1]]=lab[e[z,0]]
        if k==8: break
        w_=ar*(lab>=0); s_=np.bincount(lab[lab>=0],w_[lab>=0],len(seeds)); cn=np.stack([np.bincount(lab[lab>=0],(w_*v[:,i])[lab>=0],len(seeds)) for i in range(3)],1)/s_[:,None]; q=((v-cn[lab])**2).sum(1); o_=np.lexsort((q,lab)); o_=o_[lab[o_]>=0]; seeds=o_[np.unique(lab[o_],return_index=True)[1]]
    t=lab[f]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0])&(t.min(1)>=0)]; _,i=np.unique(np.sort(t,1),axis=0,return_index=True); t=t[i]
    for k in range(3):                                                               # щели там, где участки сошлись: край обходится по кругу и закрывается веером
        de=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); _,iv,c=np.unique(np.sort(de,1),axis=0,return_inverse=True,return_counts=True); bd=de[c[iv.ravel()]==1]; nx={}; [nx.setdefault(int(b_),[]).append(int(a_)) for a_,b_ in bd]; add=[]
        while nx:
            a_=next(iter(nx)); lp=[a_]
            while lp[-1] in nx and len(lp)<12:
                q_=nx[lp[-1]].pop(); nx[lp[-1]] or nx.pop(lp[-1])
                if q_ in lp: lp=lp[lp.index(q_):]; add+=[(lp[0],lp[j],lp[j+1]) for j in range(1,len(lp)-1)]; break
                lp.append(q_)
        if not add: break
        t=np.concatenate([t,np.array(add)]); _,i=np.unique(np.sort(t,1),axis=0,return_index=True); t=t[np.sort(i)]
    _,c=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0,return_counts=True); L_=np.linalg.norm(v[seeds][t]-v[seeds][t[:,[1,2,0]]],axis=2)
    if (c==1).any(): u1,c1=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0,return_counts=True); z=v[seeds][u1[c1==1]].mean(1); print('   ЩЕЛИ у',{BN[i]:int(k) for i,k in zip(*np.unique(g[seeds][u1[c1==1]].mean(1)[:,:len(BN)].argmax(1),return_counts=True))},'длина мм',(np.linalg.norm(v[seeds][u1[c1==1]][:,0]-v[seeds][u1[c1==1]][:,1],axis=1)*1000).round(1))
    print('   РОВНЫЕ ГРАНИ',len(t),'дыр/лишних рёбер',int((c==1).sum()),int((c>2).sum()),'ребро мм 5/50/95%%: %s'%(np.percentile(L_,(5,50,95))*1000).round(1),'вытянутость 95%% %.1f'%np.percentile(L_.max(1)/L_.min(1),95)); return v[seeds],g[seeds],t
def facet(o,name,parts):
    """второй вид той же детали: крупные грани, как на предплечье. Огранка строится в позе хвата этого предмета (грани на раскрытой ладони в хвате резали бы ручку),
    поза покоя и веса едут вместе с вершинами как веса групп. parts: материал -> размер грани, м"""
    bpy.context.view_layer.update(); me=o.data; n=len(me.vertices); B0=np.zeros(n*3); me.vertices.foreach_get('co',B0); B0=B0.reshape(-1,3); T=np.array([p.vertices for p in me.polygons]); mi=np.array([p.material_index for p in me.polygons]); w=np.zeros((n,len(BN)))
    for v in me.vertices:
        for g in v.groups: w[v.index,g.group]=g.weight
    w/=w.sum(1,keepdims=True); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); PO=np.zeros(n*3); e.vertices.foreach_get('co',PO); PO=PO.reshape(-1,3); lo,hi=B0.min(0)-.001,B0.max(0)+.001; G=np.concatenate([w,(B0-lo)/(hi-lo)],1); ng=G.shape[1]
    bones=np.array([np.array(rig.pose.bones[b].matrix@rig.data.bones[b].matrix_local.inverted()) for b in BN]); sh=J['shapes'][:len(J['shapes'])-J.get('moving',0)]; VS,PS,FS,MI,WS,c=[],[],[],[],[],0
    for m in sorted(set(mi)):
        F=T[mi==m]; u=np.unique(F); r=np.zeros(n,int); r[u]=np.arange(len(u)); f=r[F]; v,gw=PO[u],G[u]; t=parts.get(MO[m],0)
        if t:
            v,gw,f=even(v,gw,f,t)
            if MO[m]=='glove' and RELIEF:                                            # рельеф: вершины чуть выступают и западают, грани разворачиваются к свету по-разному. Цвет у всех один, разницу даёт свет
                fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); vn=np.zeros_like(v); [np.add.at(vn,f[:,i],fn) for i in range(3)]; vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-15); pv=PO[np.unique(T[mi==MO.index('plate')])]; dp=np.array([np.sqrt(((pv-k)**2).sum(1).min()) for k in v]); v=v+vn*(RELIEF*np.random.RandomState(11).uniform(-1,1,len(v))*st((dp-.002)/.004)*st((sd(v)-.0005)/.004)*(1-st((gw[:,1]-.80)/.15))*(1-.6*st(gw[:,[k for k,b in enumerate(BN) if b[-1:].isdigit()]].sum(1))))[:,None]      # на пальцах рельеф ниже: они тонкие, грани и так повёрнуты
            
            BA=np.array([(1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6),(1,0,0),(0,1,0),(0,0,1)]); v0=v.copy()
            for _ in range(40):                                                      # грань не режет предмет: точки грани, что ушли внутрь, выталкивают её вершины
                S_=np.einsum('kj,fjc->fkc',BA,v[f]).reshape(-1,3); dd=sd(S_,sh); i=np.nonzero(dd<.0001)[0]
                if not len(i): break
                gr=np.stack([(sd(S_[i]+h_,sh)-sd(S_[i]-h_,sh))/2e-4 for h_ in np.eye(3)*1e-4],1); mvv=np.zeros_like(v); cn=np.zeros(len(v)); push=gr*(np.minimum(.0002-dd[i],.002))[:,None]
                for k_ in range(3): b_=BA[i%len(BA),k_]; np.add.at(mvv,f[i//len(BA),k_],push*b_[:,None]); np.add.at(cn,f[i//len(BA),k_],b_)
                v=v+mvv/np.maximum(cn,1e-9)[:,None]
            print('   огранка',MO[m],len(f),'вытолкнуто до %.1f мм'%(np.linalg.norm(v-v0,axis=1).max()*1000))
        VS.append(lo+gw[:,-3:]*(hi-lo)); PS.append(v); FS+=[tuple(int(j)+c for j in q) for q in f]; MI+=[int(m)]*len(f); WS.append(gw[:,:-3]); c+=len(v)
    X=np.concatenate(VS); XP=np.concatenate(PS); W_=np.concatenate(WS); np.put_along_axis(W_,np.argsort(-W_,1)[:,4:],0,1); W_/=W_.sum(1,keepdims=True); A=np.einsum('vb,bij->vij',W_,bones); XR=np.linalg.solve(A[:,:3,:3],(XP-A[:,:3,3])[...,None])[...,0]
    q=D.meshes.new(name); q.from_pydata(X.tolist(),[],FS); [q.materials.append(M[k]) for k in MO]; q.polygons.foreach_set('material_index',[MO.index('facet') if k==MO.index('glove') else k for k in MI]); q.polygons.foreach_set('use_smooth',[False]*len(FS)); x=D.objects.new(name,q); COL.objects.link(x); x.parent=rig
    for i,b in enumerate(BN):
        g=x.vertex_groups.new(name=b); [g.add([int(j)],float(W_[j,i]),'REPLACE') for j in np.nonzero(W_[:,i])[0]]
    x.shape_key_add(name='Basis'); k=x.shape_key_add(name='press'); k.value=1; k.data.foreach_set('co',XR.ravel())
    nn=np.array([p.normal[:] for p in q.polygons])@HM.T; nn=nn@nz(np.array([.45,.35,.82])); rn=np.full(len(FS),-1.); rs=np.random.RandomState(7); eg={}
    for i,t_ in enumerate(FS):
        for a_ in range(3): eg.setdefault(tuple(sorted((t_[a_],t_[(a_+1)%3]))),[]).append(i)
    nb=[set() for _ in FS]; [nb[i].update(z) for z in eg.values() for i in z]
    for i in rs.permutation(len(FS)):                                                # тон соседних граней заметно разный: из 5 случайных берётся самый непохожий на соседей
        z=[rn[j] for j in nb[i] if rn[j]>=0]; k_=rs.rand(5); rn[i]=k_[int(np.argmax([min([abs(q_-y_) for y_ in z] or [1]) for q_ in k_]))]
    u_=np.clip(.5+.15*(nn-np.median(nn))+TONE*(rn-.5),0,1)[:,None]; u_=np.where(np.array(MI)[:,None]==MO.index('glove'),u_,.45+.55*u_); tone=np.array(DARK)*(1-u_)+u_; tone=tone if TONE else tone*0+1; at=q.color_attributes.new('Col','FLOAT_COLOR','CORNER'); at.data.foreach_set('color',np.c_[np.repeat(tone,3,0),np.ones(len(FS)*3)].ravel().astype('f4')); q.color_attributes.active_color=at      # у каждой грани чуть свой тон: иначе на тёмной ткани граней не видно
    x.modifiers.new('Armature','ARMATURE').object=rig; print('ГРАНИ',name,len(FS)); return x
FACET=float(os.environ.get('FACET','.0085'))      # размер грани на гранёной перчатке, м; 0 = не делать
RELIEF=float(os.environ.get('RELIEF','.0013'))      # высота рельефа граней, м
TONE=float(os.environ.get('TONE','0')); DARK=[float(x) for x in os.environ.get('DARK','.12,.16,.30').split(',')]      # разброс тона граней; самая тёмная грань (множитель цвета): уходит в глубокий синий, а не просто темнее
if FACET: facet(glove,'FacetGlove',dict(glove=FACET)); [facet(o,'FacetStrap',dict(strap=.0055)) for o in list(rig.children) if o.name=='Strap']
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in [rig]+list(rig.children)]
def key(f):
    for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'; pb.keyframe_insert('rotation_quaternion',frame=f); pb.keyframe_insert('location',frame=f)
key(0); NK=max([len(v) for v in J['keys'].values()] or [1])                       # кадр 0 хват, дальше через 10 кадров фазы нажатия
for k in range(1,NK):
    for n,v in J['keys'].items(): pose_finger(n,v[min(k,len(v)-1)]['points'],v[min(k,len(v)-1)]['frames'])
    key(k*10)
s=bpy.context.scene; s.render.fps=24; s.frame_start,s.frame_end=0,max(1,(NK-1)*10); s.frame_set(0)
rig.animation_data.action.name='grip'; bpy.ops.export_scene.gltf(filepath=OUT+'/hand.glb',use_selection=True,export_animations=True,export_vertex_color='ACTIVE',export_yup=True)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fix_normals; print('НОРМАЛИ мякоти поправлены:',fix_normals.fix(OUT+'/hand.glb'))
# ---- честная проверка сеткой: насколько вершины предмета внутри перчатки и растяжение рёбер
def prop(s):
    bm=bmesh.new()
    if s['type']=='capsule': a,b=V(s['a']),V(s['b']); bmesh.ops.create_cone(bm,cap_ends=True,segments=28,radius1=s['r'],radius2=s['r'],depth=(b-a).length); X=Matrix.Translation((a+b)/2)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4()
    elif s['type']=='sphere': bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=s['r']); X=Matrix.Translation(V(s['c']))
    elif s['type']=='box': bmesh.ops.create_cube(bm,size=2); [setattr(v,'co',V([c*h for c,h in zip(v.co,s['half'])])) for v in bm.verts]; bmesh.ops.bevel(bm,geom=bm.edges[:],offset=max(s.get('round',.001),.001),segments=5,profile=.5,affect='EDGES'); X=Matrix.Translation(V(s['c']))@Matrix(s['axes']).transposed().to_4x4()
    else:
        N,Q=160,16; g=[[bm.verts.new(((s['R']+s['r']*math.cos(q/Q*math.tau))*math.cos(a/N*math.tau),(s['R']+s['r']*math.cos(q/Q*math.tau))*math.sin(a/N*math.tau),s['r']*math.sin(q/Q*math.tau))) for q in range(Q)] for a in range(N)]; [bm.faces.new((g[a][q],g[(a+1)%N][q],g[(a+1)%N][(q+1)%Q],g[a][(q+1)%Q])) for a in range(N) for q in range(Q)]; X=Matrix.Translation(V(s['c']))@V(s['n']).to_track_quat('Z','Y').to_matrix().to_4x4()
    bm.transform(X); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=D.meshes.new('prop'); bm.to_mesh(me); bm.free(); me.materials.append(M['prop']); o=D.objects.new('prop',me); COL.objects.link(o); return o
[prop(s) for s in J['shapes']+J.get('deco',[]) if not s.get('hide')]
[p.data.polygons.foreach_set('use_smooth',[True]*len(p.data.polygons)) for p in D.objects if p.name.startswith('prop') and len(p.data.polygons)>2000]
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); dg=bpy.context.evaluated_depsgraph_get(); g=glove.evaluated_get(dg).to_mesh(); P=np.array([v.co[:] for v in g.vertices]); P0=np.array([v.co[:] for v in glove.data.vertices]); ed=np.array([e.vertices[:] for e in glove.data.edges])
l0=np.linalg.norm(P0[ed[:,0]]-P0[ed[:,1]],axis=1); l1=np.linalg.norm(P[ed[:,0]]-P[ed[:,1]],axis=1); ok=l0>.0008; d=sd(P)*1000; print('СЕТКА глубже всего внутри предмета %.1f мм, вершин глубже 1 мм: %d из %d'%(-d.min(),(d<-1).sum(),len(P)),' растяжение рёбер 1/50/99%%: %s'%np.round(np.percentile(l1[ok]/l0[ok],(1,50,99)),2))
if SECOND:                                                                               # вторая рука и честная проверка: перчатка в перчатке
    old=set(D.objects); bpy.ops.import_scene.gltf(filepath=SECOND); new=[o for o in D.objects if o not in old and o.type=='MESH']
    for o in new:
        if o.data.shape_keys: [setattr(k,'value',1.) for k in o.data.shape_keys.key_blocks[1:]]
    from mathutils.bvhtree import BVHTree; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); worst=0; cnt=0
    big=max((o for o in new if o.find_armature()),key=lambda o:len(o.data.vertices)); e=big.evaluated_get(dg); m2=e.to_mesh(); m2.transform(e.matrix_world); b=bmesh.new(); b.from_mesh(m2); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); bmesh.ops.recalc_face_normals(b,faces=b.faces); tr=BVHTree.FromBMesh(b)
    for q in P[::2]:
        h=tr.find_nearest(V(q.tolist()),.012)
        if h[0] is not None and (V(q.tolist())-h[0]).dot(h[1])<0: worst=max(worst,h[3]); cnt+=h[3]>.002
    print('РУКА В РУКЕ до %.1f мм, вершин глубже 2 мм: %d из %d'%(worst*1000,cnt,len(P)//2))
if SHOT:
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.use_denoising=True; w=D.worlds.new('w'); s.world=w; w.use_nodes=True; next(q for q in w.node_tree.nodes if q.type=='BACKGROUND').inputs[1].default_value=.7; s.view_settings.view_transform='Standard'; s.render.resolution_x,s.render.resolution_y=800,640; c=np.array(J['points']['middle'][0])
    for e_,q_ in((9,(.4,-.5,.8)),(5,(-.6,.2,.3)),(4,(.1,.5,-.5))):
        l=D.lights.new('l','AREA'); l.energy=e_; l.size=.7; o=D.objects.new('l',l); COL.objects.link(o); o.location=(c+np.array(q_)).tolist(); o.rotation_euler=(V(c.tolist())-o.location).to_track_quat('-Z','Y').to_euler()
    sx=1 if J['side']=='R' else -1; ONLY=os.environ.get('VIEWS','').split(','); ren=bpy.ops.render.render; go=lambda **k:ren(**k) if ONLY==[''] or os.path.basename(s.render.filepath)[:-4] in ONLY else None
    for k,off in dict(player=(-.16*sx,-.34,.24),palm=(-.36*sx,.10,.04),back=(.36*sx,.08,.10),under=(-.16*sx,.22,-.28)).items():
        cam=D.cameras.new('c'); cam.lens=52; cam.clip_start=.01; o=D.objects.new('c',cam); COL.objects.link(o); o.location=(c+np.array(off)).tolist(); o.rotation_euler=(V(c.tolist())-o.location).to_track_quat('-Z','Y').to_euler(); s.camera=o; s.render.filepath=f'{OUT}/{k}.png'; go(write_still=True)
    th=np.array(J['points']['thumb']); wc=th[0]*.45+th[1]*.55                             # крупно: перепонка и основание большого пальца, с двух сторон
    for k,off in dict(web1=HM[0]*.17-HM[2]*.06-HM[1]*.05,web2=HM[0]*.12+HM[2]*.14).items():
        cam=D.cameras.new('c'); cam.lens=50; cam.clip_start=.01; o=D.objects.new('c',cam); COL.objects.link(o); o.location=(wc+off).tolist(); o.rotation_euler=(V(wc.tolist())-o.location).to_track_quat('-Z','Y').to_euler(); s.camera=o; s.render.filepath=f'{OUT}/{k}.png'; go(write_still=True)
    if SECOND: cam=D.cameras.new('c'); cam.lens=34; o=D.objects.new('c',cam); COL.objects.link(o); m=np.mean([np.array(q['c']) if q['type']=='torus' else c for q in J['shapes'][:1]],0); o.location=(m+np.array([0,-.50,.34])).tolist(); o.rotation_euler=(V((m+np.array([0,0,-.02])).tolist())-o.location).to_track_quat('-Z','Y').to_euler(); s.camera=o; s.render.filepath=OUT+'/both.png'; go(write_still=True)
