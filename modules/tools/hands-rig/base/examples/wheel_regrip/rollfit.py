import sys,json,copy,numpy as np
sys.path.insert(0,'~/.claude/skills/hands-rig/scripts'); import hand_kit as h
exec(open('map.py').read().split('def ev')[0].split("import hand_kit as h")[1]); h.CUP.update(J['cup']); r0=np.array([-.185,0,0.]); roll=float(sys.argv[1]); Q=R(up,h.rad(roll))
H=h.Hand(r0+Q@(W-r0),HM@Q.T,J['shapes']); o=copy.deepcopy(J); A={}
for f in h.FN: A[f]=h.close(H,f,dia=31.); p,fr=h.finger(f,A[f]); o['local'][f]=p.tolist(); o['frames'][f]=[m.tolist() for m in fr]
pt={f:np.array(o['local'][f]) for f in h.FN}; q,g,x=h.fit_thumb(H,pt,like=J['angles']['thumb']); p,fr=h.thumb(q); o['local']['thumb']=p.tolist(); o['frames']['thumb']=[m.tolist() for m in fr]
print(roll,A,'большой',np.round(q,1),'зазоры',np.round(g,1)); json.dump(o,open(f'w/roll{int(roll)}.json','w'))
