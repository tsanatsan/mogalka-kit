"""Расклеивает пальцы до живой перепонки (около середины первой фаланги). python split_fingers.py вход.npz выход.npz (после merge_skin.py, до fit_wrist.py)"""
import sys,numpy as np
from scipy.spatial import cKDTree
H,GAP,WEB=.7,1.7,21.                                                                     # шаг сетки, щель между пальцами, глубина перепонки от костяшки, мм
Z=dict(np.load(sys.argv[1])); L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(P.astype(float)-Z['W'])@L.T*1000; p=loc(Z['glove_v']); F=Z['glove_f']; bn=[str(b) for b in Z['bn']]; bh,bt=loc(Z['bh']),loc(Z['bt'])
c=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); N=np.zeros_like(p); [np.add.at(N,F[:,i],c) for i in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); q=p[F]; vol=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum(); N=N*np.sign(vol)
lo,hi=p.min(0)-3,p.max(0)+3; ax=[np.arange(lo[i],hi[i],H) for i in range(3)]; sh=tuple(len(a) for a in ax); G=np.full(sh,9.,np.float32); T=cKDTree(p)
def seg(P,a,b): ab=b-a; k=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-a-k[:,None]*ab,axis=1)
FN=['index','middle','ring','pinky']; KN={n:bh[bn.index(n+'0')] for n in FN}
for i,x in enumerate(ax[0]):
    P=np.stack(np.meshgrid([x],ax[1],ax[2],indexing='ij'),-1).reshape(-1,3); d,j=T.query(P,6,workers=4); w=1/(d+.05)**2; s=(np.einsum('ikj,ikj->ik',P[:,None]-p[j],N[j])*w).sum(1)/w.sum(1); s=np.where(d[:,0]>2.5,np.sign(np.einsum('ij,ij->i',P-p[j[:,0]],N[j[:,0]]))*d[:,0],s)
    m=np.nonzero((P[:,1]>100)&(s<4))[0]
    if len(m):
        D=np.stack([np.min([seg(P[m],bh[bn.index(n+str(k))],bt[bn.index(n+str(k))]) for k in range(3)],0)-Z['frad'][a][0]*1000 for a,n in enumerate(FN)],1)
        for a in range(3):
            near=np.minimum(D[:,a],D[:,a+1])<=D.min(1)+.01; web=(KN[FN[a]][1]+KN[FN[a+1]][1])/2+WEB-.25*(P[m][:,2]+4); cut=np.maximum(np.abs(D[:,a]-D[:,a+1])/2-GAP/2,web-P[m][:,1]); s[m]=np.where(near,np.maximum(s[m],-cut),s[m])
    G[i]=s.reshape(sh[1:])
# поверхность по сетке (surface nets)
I=G<0; idx=-np.ones(tuple(n-1 for n in sh),int); cs=[(a,b,c) for a in(0,1) for b in(0,1) for c in(0,1)]; sl=lambda o:tuple(slice(o[k],sh[k]-1+o[k]) for k in range(3)); cnt=sum(I[sl(o)].astype(int) for o in cs); act=(cnt>0)&(cnt<8); C=np.argwhere(act); idx[act]=np.arange(len(C)); S=np.zeros((len(C),3)); n_=np.zeros(len(C))
for a in cs:
    for k in range(3):
        if a[k]: continue
        b=list(a); b[k]=1; ga,gb=G[tuple((C+a).T)],G[tuple((C+b).T)]; m=(ga<0)!=(gb<0); t=np.where(m,ga/np.where(m,ga-gb,1),0); v=np.array(a,float)+t[:,None]*np.eye(3)[k]; S+=v*m[:,None]; n_+=m
V=(C+S/n_[:,None])*H+lo; tri=[]
for k in range(3):
    u,w=(k+1)%3,(k+2)%3; e=np.eye(3,dtype=int); A0=I[tuple(slice(0,sh[q]-1) if q==k else slice(1,sh[q]-1) for q in range(3))]; A1=I[tuple(slice(1,sh[q]) if q==k else slice(1,sh[q]-1) for q in range(3))]; off=np.array([0 if q==k else 1 for q in range(3)])
    for fl,mm in((0,A0&~A1),(1,~A0&A1)):
        o=np.argwhere(mm)+off; qd=[idx[tuple((o-x).T)] for x in(0*e[0],e[u],e[u]+e[w],e[w])]; qd=qd[::-1] if fl else qd; tri+=[np.stack([qd[0],qd[1],qd[2]],1),np.stack([qd[0],qd[2],qd[3]],1)]
T_=np.concatenate(tri); 
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
e=np.concatenate([T_[:,[0,1]],T_[:,[1,2]],T_[:,[2,0]]]); n=len(V); M=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); k,lab=connected_components(M); big=np.bincount(lab).argmax(); keep=lab==big; r=np.cumsum(keep)-1; T_=r[T_[keep[T_].all(1)]]; V=V[keep]; M=M[keep][:,keep]; M=sp.diags(1/np.asarray(M.sum(1)).ravel())@M
for i in range(12): V=V+.6*(M@V-V); V=V-.62*(M@V-V)
q=V[T_]; vol=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum(); T_=T_ if vol*np.linalg.det(L)>0 else T_[:,::-1]
print('кусков было',k,'вершин',len(V),'граней',len(T_),'объём %.1f см3'%(abs(vol)/6000)); Z['glove_v']=(V/1000@L+Z['W']).astype(np.float32); Z['glove_f']=T_.astype(np.int32); np.savez_compressed(sys.argv[2],**Z)
