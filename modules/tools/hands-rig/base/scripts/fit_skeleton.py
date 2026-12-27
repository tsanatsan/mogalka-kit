"""Переставляет большой палец (и мизинец) сетки на анатомичные места: палец переезжает целиком, кожа между ним и ладонью тянется плавно.
python fit_skeleton.py вход.npz выход.npz [картинка]   Числа по костям MyoSuite и руке Meta, см. references/anatomy.md"""
import sys,numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
S=1.06; BASE=np.array((25.5,33.5,-14.))*S; MC=43.*S; PINKY=np.array((0,0,-4.5))*S; INDEX=np.array((0,0,-1.5))*S; FLAT=-18.5; GLOVE=1.2     # основание большого, длина первой пястной, спуск мизинца и указательного к ладони (дуга костяшек), дно ладони
Z=dict(np.load(sys.argv[1])); L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(np.asarray(P,float)-Z['W'])@L.T*1000; un=lambda p:p/1000@L+Z['W']; bn=[str(b) for b in Z['bn']]; ix={b:i for i,b in enumerate(bn)}; bh,bt=loc(Z['bh']),loc(Z['bt'])
p=loc(Z['glove_v']); F=Z['glove_f']; n=len(p); st=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def seg(P,a,b): ab=b-a; k=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-a-k[:,None]*ab,axis=1),k
d0,k0=seg(p,bh[ix['thumb0']],bt[ix['thumb0']]); dt=np.min([seg(p,bh[ix[f'thumb{i}']],bt[ix[f'thumb{i}']])[0] for i in(1,2)],0); df={f:np.min([seg(p,bh[ix[f+str(i)]],bt[ix[f+str(i)]])[0] for i in range(3)],0) for f in('index','middle','ring','pinky')}; dn=np.min(list(df.values()),0)
a0,b0=bh[ix['thumb0']].copy(),bt[ix['thumb0']].copy(); u=(b0-a0)/np.linalg.norm(b0-a0); b1=BASE+u*MC; mv=b1-b0; print('большой переезжает на',mv.round(1),'мм')
fing=(dn<np.minimum(d0,dt)); C=np.full((n,3),np.nan); C[(p[:,1]<3)]=0; C[(p[:,0]<2)&(p[:,1]<82)]=0
for f,m in(('index',INDEX),('middle',0*INDEX),('ring',0*INDEX),('pinky',PINKY)): C[fing&(df[f]<=dn+1e-6)&(p[:,1]>bh[ix[f+'0']][1]+27)]=m
C[(dt<np.minimum(dn,d0+1e-6))&(dt<22)]=mv
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); A.data[:]=1; M=sp.diags(1/np.asarray(A.sum(1)).ravel())@A; Q=sp.identity(n)-M; Q=(Q@Q).tocsr(); fr=np.isnan(C[:,0]); U=np.nan_to_num(C); print('свободных вершин',fr.sum())
U[fr]=spsolve(Q[fr][:,fr].tocsc(),-(Q[fr][:,~fr]@U[~fr])).reshape(-1,3)
tr=cKDTree(p)
for k in list(Z):                                                                        # накладки, строчка едут с кожей под ними
    if (k.startswith('p_') or k in('guard_v','pad_v')) and k.endswith('_v'): v=loc(Z[k]); m=U[tr.query(v,8)[1]].mean(1); m=m if not k.startswith('p_') else np.tile(m.mean(0),(len(v),1)); Z[k]=un(v+m).astype(np.float32)
if 'stitch' in Z:
    s=Z['stitch'].astype(float); m=U[tr.query(loc(s[:,:3]))[1]]; s[:,:3]=un(loc(s[:,:3])+m); Z['stitch']=s.astype(np.float32)
p=p+U
def smooth(p,w,k):
    for i in range(k): p=p+.6*(M@p-p)*w[:,None]; p=p-.62*(M@p-p)*w[:,None]
    return p
g=st((14-np.abs(seg(p,BASE,b1)[0]-14))/14)*st((70-np.linalg.norm(p-BASE,axis=1))/25)*st((p[:,1]-0)/6)*(~(dt<18)); p=smooth(p,g,150)
c=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); N=np.zeros_like(p); [np.add.at(N,F[:,i],c) for i in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); N=N if (N*(p-p.mean(0))).sum()>0 else -N
pal=st((-N[:,2]-.1)/.5)*st((p[:,1]-14)/14)*st((92-p[:,1])/12)*st((p[:,0]+36)/14)*st((36-p[:,0])/12)*(~(dt<18))
x=np.maximum(p[:,2]-FLAT,0); p[:,2]-=pal*x*.9; p=smooth(p,np.maximum(pal,.0),25)       # ямы посередине ладони нет, только мягкий прогиб
# мякоть: полная подушка большого вдоль первой пястной, у мизинца спуск к запястью и к середине пологий, без уступа
def nrm(p): c=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); N=np.zeros_like(p); [np.add.at(N,F[:,i],c) for i in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); return N if (N*(p-p.mean(0))).sum()>0 else -N
# форма ладони и краёв: открытая рука Meta (MIT), растянутая тонкой пластиной по нашим суставам
import os; from scipy.interpolate import RBFInterpolator
P=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/palm_shape.npz')); GL=1.06; a_,b_=[],[]; hv=lambda k:bh[ix[k]].copy()
def mark(s,q,fs,fq,r=12.,g=GLOVE):                                                       # сустав и четыре точки кожи вокруг него: толщина не плывёт, перчатка толще кожи
    a_.append(s); b_.append(q)
    for k in(0,2):
        for m in(-1,1): a_.append(s+m*r*fs[k]); b_.append(q+m*(r*GL+g)*fq[k])
def frame(x): x=x/np.linalg.norm(x); d=np.array((0,0,1.))-x*x[2]; d/=np.linalg.norm(d); return np.stack([np.cross(x,d),x,d])
I=np.eye(3); mark(np.zeros(3),np.zeros(3),I,I); mark(np.array((0,-25.,0)),np.array((0,-26.5,0)),I,I)
for f in('index','middle','ring','pinky'):
    q0=hv(f+'0')+(PINKY if f=='pinky' else INDEX if f=='index' else 0); q1=bt[ix[f+'0']]+(PINKY if f=='pinky' else INDEX if f=='index' else 0); J=P['j_'+f]; mark(J[1],q0,I,I); mark(J[2],q1,frame(J[2]-J[1]),frame(q1-q0),8.)
J=P['j_thumb']; q=[BASE,b1,bt[ix['thumb1']]+mv]; mark(J[0],q[0],frame(J[1]-J[0]),frame(q[1]-q[0])); mark(J[1],q[1],frame(J[1]-J[0]),frame(q[1]-q[0]),10.); mark(J[2],q[2],frame(J[2]-J[1]),frame(q[2]-q[1]),8.)
V,T_=P['v'].astype(float),P['f']
for _ in range(2):                                                                       # дробим и сглаживаем (по Лупу, упрощённо)
    ee=np.sort(np.concatenate([T_[:,[0,1]],T_[:,[1,2]],T_[:,[2,0]]]),1); uq,iv=np.unique(ee,axis=0,return_inverse=True); iv=iv.ravel(); m=len(T_); nv=len(V); ab,bc,ca=iv[:m]+nv,iv[m:2*m]+nv,iv[2*m:]+nv; V=np.concatenate([V,V[uq].mean(1)]); T_=np.concatenate([np.stack([T_[:,0],ab,ca],1),np.stack([T_[:,1],bc,ab],1),np.stack([T_[:,2],ca,bc],1),np.stack([ab,bc,ca],1)])
    ee=np.concatenate([T_[:,[0,1]],T_[:,[1,2]],T_[:,[2,0]]]); Am=sp.coo_matrix((np.ones(len(ee)*2),(np.r_[ee[:,0],ee[:,1]],np.r_[ee[:,1],ee[:,0]])),(len(V),)*2).tocsr(); Am.data[:]=1; Mm=sp.diags(1/np.asarray(Am.sum(1)).ravel())@Am
    for _ in range(3): V=V+.5*(Mm@V-V); V=V-.52*(Mm@V-V)
V=RBFInterpolator(np.array(a_),np.array(b_),kernel='thin_plate_spline',smoothing=2.)(V)
tv=cKDTree(V); t_,f_=p[:,0],p[:,1]
low_=lambda p:st((-nrm(p)[:,2]+.6)/.6)*st((p[:,1]-3)/8)*st((106-p[:,1])/10)*tw(p)
def tw(p): d1,k1=seg(p,b1,bt[ix['thumb1']]+mv); return np.where(d1<24,st((.55-k1)/.5),1)
co=(p[:,2]<-9)&(p[:,0]>-31)&(p[:,0]<30)&(p[:,1]>17)&(p[:,1]<91)&(~(dt<20)); La=(sp.identity(n)-M).tocsr(); p[co]=spsolve(La[co][:,co].tocsc(),-(La[co][:,~co]@p[~co])).reshape(-1,3)     # середина ладони заново, ровной плёнкой: старые бугры и складки долой, иначе сминаются в ямки
for r_ in range(14):
    N=nrm(p); w=st((-N[:,2]+.45)/.6)*st((p[:,1]-np.interp(p[:,0],(-30,-12,12,30),(16,6,6,12)))/np.interp(p[:,0],(-30,-12,12,30),(34,18,18,26)))*st((100-p[:,1]-5*(np.abs(p[:,0]+5)/30)**2)/26)*tw(p)
    d,k=tv.query(p,6); g=1/(d+.3)**2; q=(V[k]*g[...,None]).sum(1)/g.sum(1)[:,None]; m=q-p; a=st((-N[:,2]-.45)/.35)[:,None]; dr=N*(1-a)+np.array((0,0,-1.))*a; dr/=np.linalg.norm(dr,axis=1,keepdims=True); m=dr*((m*N).sum(1)/np.maximum((dr*N).sum(1),.4))[:,None]; l=np.linalg.norm(m,axis=1,keepdims=True); m*=np.minimum(1,3/np.maximum(l,1e-6)); p=smooth(p+.6*w[:,None]*m,w,4)
print('до формы осталось, мм: середина %.2f, 95%% %.2f'%tuple(np.percentile(tv.query(p[w>.9])[0],[50,95]))); N=nrm(p); y=p[:,1]; pd=-19.-1.6*np.exp(-((y-89)/9)**2)-4.*np.exp(-((p[:,0]+31)/12)**2-((y-34)/20)**2); ok=st((-N[:,2]-.2)/.5)*st((y-14)/12)*st((103-y)/9)*st((p[:,0]+45)/12)*st((34-p[:,0])/10)*(~(dt<18)); x=np.maximum(p[:,2]-pd,0); p[:,2]-=ok*x*.9     # валик под пальцами и подушка мизинца в перчатке не тоньше этого
p=smooth(p,np.clip(low_(p)*1.3,0,1),110)
# смятые места (грани смотрят вразнобой с кожей вокруг) натягиваем заново гладкой заплаткой
for r_ in range(6):
    c=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); c/=np.maximum(np.linalg.norm(c,axis=1,keepdims=True),1e-9); V_=np.zeros_like(p); [np.add.at(V_,F[:,i],c) for i in range(3)]
    for _ in range(10): V_=V_+M@V_; V_/=np.maximum(np.linalg.norm(V_,axis=1,keepdims=True),1e-9)
    bad=((c*V_[F].mean(1)).sum(1)<.45)&(np.abs(p[F][:,:,1].mean(1)-43)<52); print('смятых граней',bad.sum())
    if not bad.any(): break
    m=np.zeros(n); m[F[bad].ravel()]=1
    for _ in range(7+3*r_): m=np.maximum(m,(M@m>0)*1.)
    m=(m>0)&(p[:,1]>-12); p[m]=spsolve(Q[m][:,m].tocsc(),-(Q[m][:,~m]@p[~m])).reshape(-1,3)
# складка большого на раскрытой ладони: лёгкая линия от середины запястья, при сгибе её углубляет build_rig (CREASE там же)
CR=np.array([(4,-2),(0,10),(-1,24),(2,38),(7,52),(15,66),(25,78),(34,88)],float); fi=np.linspace(-2,88,200); C_=np.stack([np.interp(fi,CR[:,1],CR[:,0]),fi],1)
for _ in range(60): C_[1:-1]=(C_[:-2]+C_[2:]+2*C_[1:-1])/4
N=nrm(p); dc,ic=cKDTree(C_).query(p[:,:2]); fc=C_[ic,1]; p=p-N*(1.2*np.exp(-(dc/3.)**2)*st((-N[:,2]-.1)/.5)*st((fc-6)/16)*st((86-fc)/12)*(~(dt<18)))[:,None]
i=lambda k:ix[k]; bh[i('thumb0')]=BASE; bt[i('thumb0')]=b1
for k in('thumb1','thumb2'): bh[i(k)]+=mv; bt[i(k)]+=mv
for q in range(3): bh[i(f'pinky{q}')]+=PINKY; bt[i(f'pinky{q}')]+=PINKY; bh[i(f'index{q}')]+=INDEX; bt[i(f'index{q}')]+=INDEX
Z['bh'],Z['bt'],Z['glove_v']=un(bh),un(bt),un(p).astype(np.float32); np.savez_compressed(sys.argv[2],**Z)
print('низ ладони'); T=range(-41,50,7); print('     ',*['%4d'%t for t in T])
for f in range(4,108,8): print('%4d '%f,*['%4.0f'%q[:,2].min() if len(q:=p[(abs(p[:,0]-t)<2)&(abs(p[:,1]-f)<2)]) else '   .' for t in T])
