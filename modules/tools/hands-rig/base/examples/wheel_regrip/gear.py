import sys,os,json,numpy as np
sys.path.insert(0,os.path.expanduser('~/.claude/skills/hands-rig/scripts')); import hand_kit as h
from concurrent.futures import ProcessPoolExecutor as P
B=np.array([.33,-.12,-.27])   # шар рычага от центра руля: вправо, вперёд, вверх
nz=lambda v:np.array(v,float)/np.linalg.norm(v)
def one(a):
    n,F,T=a; c=h.demo('gear'); F=nz(F); T=nz(np.array(T)-F*np.dot(T,F)); c.update(T=T.tolist(),F=F.tolist(),D=np.cross(F,T).tolist(),shoulder=(np.array([.19,-.50,.17])-B).tolist(),elbow_hint=(np.array([.40,-.36,-.16])-B).tolist())
    r=h.solve(c); json.dump(r,open(f'{sys.argv[1]}/gear_{n}.json','w')); return n,r['angles'],{k:r['report'].get(k) for k in ('from_ct','thumb_effort','wrist')},r['warn']
if __name__=='__main__':
    V=[('a',[.2,.94,-.28],[-.94,.2,-.28]),('b',[.05,.88,-.47],[-.95,.05,-.2]),('c',[.25,.80,-.55],[-.90,.2,-.1]),('d',[-.1,.85,-.5],[-.9,-.1,.25])]
    with P(4) as p:
        for x in p.map(one,V): print(*x,sep='\n   ')
