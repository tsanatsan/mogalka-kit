"""Живая ладонь: подушечки у большого пальца, у мизинца и под пальцами, углубление в середине, складки. python sculpt_palm.py вход.npz выход.npz (после fit_wrist.py)"""
import sys,numpy as np
from scipy.sparse import coo_matrix,diags
Z=dict(np.load(sys.argv[1])); L=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); p=(Z['glove_v'].astype(float)-Z['W'])@L.T*1000; F=Z['glove_f']; st=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); n=len(p)
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); M=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); M=diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M
def smooth(p,w,k):
    for i in range(k): p=p+.6*(M@p-p)*w[:,None]; p=p-.62*(M@p-p)*w[:,None]
    return p
p=smooth(p,st((p[:,1]+4)/6)*st((46-p[:,1])/10),120)                                      # рябь от ужатого запястья
def normals(p): c=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); N=np.zeros_like(p); [np.add.at(N,F[:,i],c) for i in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
N=normals(p); N=N if (N*(p-p.mean(0))).sum()>0 else -N; pal=st((-N[:,2]-.05)/.5)*st((p[:,1]-2)/10)*st((112-p[:,1])/10)
g=lambda t,f,a,b,an=0:np.exp(-(((p[:,0]-t)*np.cos(an)+(p[:,1]-f)*np.sin(an))/a)**2-((-(p[:,0]-t)*np.sin(an)+(p[:,1]-f)*np.cos(an))/b)**2)
h=6.5*g(-31,42,12,27,.08)+3.5*g(27,40,12,24,-.45)-4.5*g(-3,60,12,21,-.15)                 # у мизинца, у большого, впадина (мм наружу)
for t,f in((22,93),(2,95),(-17,91),(-35,82)): h+=4.2*g(t,f,7.5,8)                        # подушечки под пальцами
def crease(P,depth,w=1.7):
    P=np.array(P,float); d=np.full(n,9e9)
    for a,b in zip(P[:-1],P[1:]): ab=b-a; k=np.clip((p[:,:2]-a)@ab/(ab@ab),0,1); d=np.minimum(d,np.linalg.norm(p[:,:2]-a-k[:,None]*ab,axis=1))
    return -depth*np.exp(-(d/w)**2)
h+=crease([(30,82),(17,74),(8,60),(3,42),(1,22)],1.3)+crease([(30,83),(12,76),(-10,66),(-26,58)],.8)+crease([(9,97),(-2,86),(-18,79),(-42,74)],1.1)   # складки: большого пальца, средняя, дальняя
p=p+N*(h*pal)[:,None]; p=smooth(p,pal,3); Z['glove_v']=(p/1000@L+Z['W']).astype(np.float32); np.savez_compressed(sys.argv[2],**Z)
print('низ ладони d, мм:'); T=range(-45,36,10)
for f in range(15,106,10): print('%4d '%f,*['%4.0f'%q[:,2].min() if len(q:=p[(abs(p[:,0]-t)<3)&(abs(p[:,1]-f)<3)]) else '   .' for t in T])
