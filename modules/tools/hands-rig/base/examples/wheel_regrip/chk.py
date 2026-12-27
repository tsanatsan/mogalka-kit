"""проверка перехвата числами: руки друг в друга, рука в обод и спицы, запястье, длины костей, скольжение по ободу. Все кадры сразу."""
import sys,json,os,numpy as np
sys.path.insert(0,os.path.expanduser('~/.claude/skills/hands-rig/scripts')); import hand_kit as h
D=json.load(open(sys.argv[1])); N=len(D); a=h.rad(25); n=np.array([0,-np.cos(a),np.sin(a)]); up=np.array([0,np.sin(a),np.cos(a)]); X=np.array([1.,0,0]); TH=np.linspace(0,1,9)
def caps(s):
    P={k:np.array([f[s][k] for f in D]) for k in D[0][s] if k!='wrist'}; A,B,r,nm=[],[],[],[]
    def add(a,b,q,m): A.append(a);B.append(b);r.append(q);nm.append(m)
    for f in h.ALL:
        q=h.RAD[f]
        for i in range(3): add(P[f'{f}{i}'],P[f'{f}{i+1}'],(q[i]+q[i+1])/2,f)
        if f!='thumb': add(P['hand']*.65+P[f+'0']*.35,P[f+'0'],.0125,'palm')
    w,e,s_=P['hand'],P['fore'],P['upper']; add(e+(w-e)*.15,w,.034,'fore'); add(s_+(e-s_)*.3,e,.045,'upper')
    A,B=np.stack(A,1),np.stack(B,1); return A[:,:,None]+(B-A)[:,:,None]*TH[:,None],np.array(r),nm,P
C={s:caps(s) for s in 'LR'}; 
def taper(s):   # предплечье к запястью тоньше: 31 мм у запястья, 41 у локтя
    r=np.repeat(C[s][1][:,None],len(TH),1); r[C[s][2].index('fore')]=.041-.010*TH; return r
RT={s:taper(s) for s in 'LR'}; HH=np.zeros(N); WHO=[]
for i in range(N):   # рука-рука
    p,q=C['L'][0][i],C['R'][0][i]; d=(np.linalg.norm(p[:,None,:,None]-q[None,:,None,:],axis=-1)-RT['L'][:,None,:,None]-RT['R'][None,:,None,:]).min((2,3)); k=np.unravel_index(d.argmin(),d.shape); HH[i]=d[k]*1000; WHO.append(C['L'][2][k[0]]+'-'+C['R'][2][k[1]])
A_=np.array([f['a'] for f in D]); on=np.array([f['on'] for f in D]); u=np.array([f['u'] for f in D]); G={}
for s in 'LR':
    p,r,nm,P=C[s]; y=p@n; v=p-y[...,None]*n; t=(np.hypot(np.linalg.norm(v,axis=-1)-.185,y)-.0155).min(2)-r; b=np.radians(A_[:,None]+np.array([-32,212])); d=-X*np.cos(b)[...,None]+up*np.sin(b)[...,None]; a0=np.concatenate([d*.05-n*.02,np.broadcast_to(-n*.045,(N,1,3))],1); a1=np.concatenate([d*.178-n*.004,np.broadcast_to(-n*.008,(N,1,3))],1); ab=a1-a0
    w=p[:,:,:,None]-a0[:,None,None]; k=np.clip((w*ab[:,None,None]).sum(-1)/(ab**2).sum(-1)[:,None,None],0,1); q=(np.linalg.norm(w-k[...,None]*ab[:,None,None],axis=-1)-np.array([.011,.011,.055])).min((2,3))-r; G[s]=(t[:,:-1].min(1)*1000,q[:,:-1].min(1)*1000,[nm[j] for j in t[:,:-1].argmin(1)])
W={s:np.array([f[s]['wrist'] for f in D]) for s in 'LR'}
def w(t,v,m=None): m=np.ones(N,bool) if m is None else m; i=np.nonzero(m)[0][v[m].argmin()]; return f'{t} {v[i]:.1f} мм ({i/60:.2f} с, руль {A_[i]:.0f}, u {u[i][0]:.0f}/{u[i][1]:.0f})'
print(w('РУКА В РУКУ',HH),WHO[int(HH.argmin())],'| кадров глубже 3 мм:',int((HH<-3).sum()))
for j,s in enumerate('LR'):
    o=on[:,j]; print(s,w('летит-обод',G[s][0],~o),'|',w('держит-обод',G[s][0],o),'|',w('спицы',G[s][1])); print('  запястье держит до %.0f (95%%: %.0f), летит до %.0f'%(W[s][o].max(),np.percentile(W[s][o],95),W[s][~o].max()),'| кости: разброс длин %.4f мм'%max(np.ptp(np.linalg.norm(C[s][3][x]-C[s][3][y],axis=1))*1000 for x,y in(('upper','fore'),('fore','hand'),('index0','index1'),('thumb1','thumb2'))))
    sg=1 if s=='L' else -1; g=u[:,j]-sg*A_; k=o[1:]&o[:-1]; print('  скольжение вдоль обода у держащей: %.3f мм за кадр'%(np.abs(np.diff(g))[k].max()*np.pi/180*185))
if len(sys.argv)>2:
    for i in range(0,N,int(sys.argv[2])): print('%.2f руль %4.0f u %4.0f %4.0f'%(i/60,A_[i],*u[i]),''.join('X' if x else '.' for x in on[i]),'зап %2.0f %2.0f'%(W['L'][i],W['R'][i]),'руки %.0f %s'%(HH[i],WHO[i]),'обод %.0f %.0f'%(G['L'][0][i],G['R'][0][i]))
if len(sys.argv)>3:   # где летящая рука задевает обод
    for j,s in enumerate('LR'):
        q=[i for i in range(N) if not on[i,j] and G[s][0][i]<-4]; print(s,' '.join(f'{i}:{G[s][0][i]:.0f}{G[s][2][i][:2]}({u[i][j]:.0f})' for i in q))
for s in 'LR':
    e=C[s][3]['fore'];w=C[s][3]['hand'];o=C[s][3]['upper']; z=(e[:,2]-o[:,2])*100; m=(e[:,2]-(w[:,2]+o[:,2])/2)*100; print(s,'локоть выше плеча: до %.0f см (95%%: %.0f), выше середины плечо-кисть до %.0f см'%(z.max(),np.percentile(z,95),m.max()))
D_=np.array([((HH<-3)*(-HH-3)).sum(),sum(((G[s][0]<-6)*(-G[s][0]-6)).sum() for s in 'LR'),sum(((G[s][1]<-2)*(-G[s][1]-2)).sum() for s in 'LR')]); EL=max(np.percentile((C[s][3]['fore'][:,2]-C[s][3]['upper'][:,2])*100,99) for s in 'LR'); print('ИТОГ',*D_.round(0),round(EL,1))
