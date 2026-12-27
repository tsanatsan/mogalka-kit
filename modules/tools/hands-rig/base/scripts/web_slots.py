"""Щели между пальцами глубже: тело выреза. python slots.py arm_neutral.npz slots.npz"""
import sys,numpy as np
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
H,GAP,WEB=.6,1.5,(9.5,8.5,6.5)
Z=np.load(sys.argv[1]); L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(P.astype(float)-Z['W'])@L.T*1000
p=loc(Z['glove_v']); bn=[str(b) for b in Z['bn']]; bh,bt=loc(Z['bh']),loc(Z['bt']); FN=['index','middle','ring','pinky']; KN=[bh[bn.index(n+'0')] for n in FN]
def seg(P,a,b): ab=b-a; k=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-a-k[:,None]*ab,axis=1)
q=p[(p[:,1]>84)&(p[:,1]<142)&(p[:,0]<42)]; lo,hi=q.min(0)-3,q.max(0)+3; hi[1]=146; ax=[np.arange(lo[i],hi[i],H) for i in range(3)]; P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3); T=cKDTree(p[::3])
D=np.stack([np.min([seg(P,bh[bn.index(n+str(k))],bt[bn.index(n+str(k))]) for k in range(3)],0)-Z['frad'][a][0]*1000 for a,n in enumerate(FN)],1); out={}
for a in range(3):
    web=(KN[a][1]+KN[a+1][1])/2+WEB[a]-.4*(P[:,2]+4); top=(KN[a][1]+KN[a+1][1])/2+38; c=np.maximum.reduce([np.abs(D[:,a]-D[:,a+1])/2-GAP/2,web-P[:,1],P[:,1]-top]); o=np.delete(D,[a,a+1],1).min(1); c=np.maximum(c,np.minimum(D[:,a],D[:,a+1])-o)
    m=np.nonzero(c<3)[0]; far=np.full(len(P),9.); far[m]=T.query(P[m],workers=4)[0]; mid=np.minimum(D[:,a],D[:,a+1])<3; c=np.maximum(c,np.where(mid,-9,far-2.5)); G=c.reshape([len(x) for x in ax]); G[[0,-1]]=9; G[:,[0,-1]]=9; G[:,:,[0,-1]]=9
    v,f,_,_=marching_cubes(G,0.); out[f'v{a}']=(v*H+lo)/1000; out[f'f{a}']=f; print(FN[a],len(v),'f',(v[:,1].min()*H+lo[1]).round(),(v[:,1].max()*H+lo[1]).round(),'d',(v[:,2].min()*H+lo[2]).round(),(v[:,2].max()*H+lo[2]).round())
np.savez(sys.argv[2],L=L,W=Z['W'],g=p/1000,gf=Z['glove_f'],**out)
