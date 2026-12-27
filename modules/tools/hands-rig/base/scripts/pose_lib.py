# -*- coding: utf-8 -*-
"""Позы пальцев, которые подходят к ЛЮБОЙ собранной руке (hand.glb): раскрытая ладонь, расслабленная, хват другого предмета.
python pose_lib.py выход.json имя=поза.json ...   Каждая поза: поворот звена в осях кисти (M) и место костяшки. В Godot: ArmRig.load_poses(), ArmRig.over."""
import sys,os,json,numpy as np
K=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,K); import hand_kit as h
nz=lambda v:v/np.linalg.norm(v)
Z=np.load(K+'/../assets/arm_neutral.npz'); BN=[str(x) for x in Z['bn']]; L0=np.stack([Z['Tv'],Z['Fv'],Z['Dv']]); loc=lambda P:(np.asarray(P,float)-Z['W'])@L0.T; bh,bt=loc(Z['bh']),loc(Z['bt'])
def rest(n):   # то же, что rest_frames в build_rig.py
    i=lambda b:BN.index(b); p=np.stack([bh[i(f'{n}{k}')] for k in range(3)]+[bt[i(f'{n}2')]]); o=[]
    for k in range(3):
        x=nz(p[k+1]-p[k])
        if n=='thumb': d=np.array([.6,0,.8])
        else: ax=nz(np.array([1,h.FAN[n],0])); d=np.cross(x,ax); d=d if d[2]>0 else -d
        d=nz(d-x*(d@x)); o.append(np.stack([x,d,np.cross(x,d)],1))
    return o
R0={n:rest(n) for n in h.ALL}
def pack(frames,points): return {f'{n}{k}':dict(M=(np.array(frames[n][k])@R0[n][k].T).round(6).tolist(),p=np.array(points[n][k]).round(6).tolist()) for n in h.ALL for k in range(3)}
def angles(A,cup=0.):   # A: углы пальцев; у большого пять чисел
    h.CUP.update(ring=.43*cup,pinky=cup); P,F={},{}
    for n in h.FN: a=A[n]; P[n],F[n]=h.finger(n,a[:3],a[3] if len(a)>3 else 0.)
    P['thumb'],F['thumb']=h.thumb(A['thumb']); return pack(F,P)
def solved(J,phase=None):   # посчитанный хват; phase=(палец, номер фазы нажатия)
    F,P=dict(J['frames']),dict(J['local'])
    if phase: k=J['keys'][phase[0]][phase[1]]; F[phase[0]]=k['frames']; W,HM=np.array(J['W']),np.array(J['HM']); P[phase[0]]=((np.array(k['points'])-W)@HM.T).tolist()
    o=pack(F,P); o['_hand']=dict(W=np.round(J['W'],6).tolist(),HM=np.round(J['HM'],6).tolist()); return o
BASIC=dict(
 open=dict(index=(6,16,8,4),middle=(4,18,10,0),ring=(6,20,10,-3),pinky=(8,20,10,-7),thumb=(48,16,30,6,8)),        # раскрыта: отпускает предмет и летит
 relax=dict(index=(22,34,16,2),middle=(28,38,18,0),ring=(32,40,20,-1),pinky=(34,38,20,-3),thumb=(34,26,38,14,16)))    # расслаблена
if __name__=='__main__':
    o={k:angles(v) for k,v in BASIC.items()}
    for a in sys.argv[2:]: k,f=a.split('='); J=json.load(open(f)); o[k]=solved(J); [o.update({f'{k}:{n}{i}':solved(J,(n,i))}) for n,v in J.get('keys',{}).items() for i in range(len(v))]
    json.dump(o,open(sys.argv[1],'w')); print('ПОЗЫ',list(o))
