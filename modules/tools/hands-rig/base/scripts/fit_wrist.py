"""Сажает ремешок и манжету на сустав запястья и убирает валик: python fit_wrist.py вход.npz выход.npz (после merge_skin.py)"""
import sys,numpy as np
from scipy.spatial import cKDTree
Z=dict(np.load(sys.argv[1])); L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(P.astype(float)-Z['W'])@L.T*1000; back=lambda p:(p/1000@L+Z['W']).astype(np.float32)
st=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); UP,LO,HI,LIFT=16.,-14.,32.,.6                 # насколько поднять ремешок; участок, который ужимается
K=['glove','strap','tab','loop']; P={k:loc(Z[k+'_v']) for k in K}
for p in P.values(): p[:,1]+=UP*(1-st((p[:,1]-LO)/(HI-LO)))
pol=lambda p:(np.arctan2(p[:,2],p[:,0]),np.hypot(p[:,0],p[:,2])); key=lambda a,f:np.c_[np.cos(a)*30,np.sin(a)*30,f]
def skin(p):                                                                             # радиус кожи под углом a на высоте f
    q=p[p[:,1]<50]; a,r=pol(q); T=cKDTree(key(a,q[:,1]))
    def f(a,y): d,i=T.query(key(a,y),12); w=1/(d+.3); return (r[i]*w).sum(1)/w.sum(1)
    return f
def outer(p):                                                                            # гладкая наружная оболочка: складки и изнанка манжеты не считаются
    A_=np.linspace(-np.pi,np.pi,73)[:-1]; Y=np.arange(-26,14,2.); q=p[(p[:,1]>-34)&(p[:,1]<20)]; a,r=pol(q); G=np.zeros((len(A_),len(Y)))
    for i,x in enumerate(A_):
        da=np.abs((a-x+np.pi)%(2*np.pi)-np.pi)<.09
        for j,y in enumerate(Y): s=r[da&(np.abs(q[:,1]-y)<2.5)]; G[i,j]=np.percentile(s,92) if len(s) else np.nan
    c=np.nanmean(G,0); G=np.where(np.isnan(G),c,G)
    for _ in range(3): G=(np.roll(G,1,0)+2*G+np.roll(G,-1,0))/4; e=np.pad(G,((0,0),(1,1)),'edge'); G=(e[:,:-2]+2*G+e[:,2:])/4
    def f(a,y):
        u=((a+np.pi)/(2*np.pi)*len(A_))%len(A_); v=np.clip((y-Y[0])/2,0,len(Y)-1.001); i=u.astype(int)%len(A_); j=v.astype(int); du,dv=u-np.floor(u),v-j; n=(i+1)%len(A_); return (G[i,j]*(1-dv)+G[i,j+1]*dv)*(1-du)+(G[n,j]*(1-dv)+G[n,j+1]*dv)*du
    return f
R0=skin(P['glove']); O0=outer(P['glove'])
g=P['glove']; m=(g[:,1]>-34)&(g[:,1]<34); a,r=pol(g[m]); y=g[m][:,1]; lo,hi=-8.,30.
def sm(a,y0): return np.mean([R0(a+da,np.full(len(a),y0)) for da in np.linspace(-.25,.25,9)],0)
r0,r1,s1=sm(a,-12.),R0(a,np.full(len(a),hi)),(R0(a,np.full(len(a),hi+4))-R0(a,np.full(len(a),hi-1)))/5; r0=np.minimum(r0,r1+4); h=np.clip((y-lo)/(hi-lo),0,1); q=(2*h**3-3*h*h+1)*r0+(3*h*h-2*h**3)*r1+(h**3-h*h)*(hi-lo)*np.clip(s1,-.2,1.2)
u=st((y+30)/14)*st((33-y)/5); rn=r+(q-r)*u; g[m]=np.c_[np.cos(a)*rn,y,np.sin(a)*rn]; O1=outer(g)            # лента идёт за кожей целиком, форма ленты прежняя
for k in K[1:]: a,r=pol(P[k]); n=r+O1(a,P[k][:,1])-O0(a,P[k][:,1])+LIFT; P[k]=np.c_[np.cos(a)*n,P[k][:,1],np.sin(a)*n]
for k in K: Z[k+'_v']=back(P[k])
for y in range(-30,50,10):
    q=g[abs(g[:,1]-y)<1.5]
    if len(q): print('f=%d ширина %.0f толщина %.0f'%(y,np.ptp(q[:,0]),np.ptp(q[:,2])),end='; ')
print('\nремешок f %.0f..%.0f, манжета до %.0f'%(P['strap'][:,1].min(),P['strap'][:,1].max(),g[:,1].min())); np.savez_compressed(sys.argv[2],**Z)
