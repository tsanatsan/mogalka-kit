# -*- coding: utf-8 -*-
"""python chk.py ствол...   руки по всему прогону run.json (сначала show.sh ствол json): рука в руку, рука в ствол (сетка gun, только пока детали на месте), запястье, скорость"""
import sys,os,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../scripts',H]; import hand_kit as h
TH=np.linspace(0,1,7); W=os.environ['WORK']+'/g/'
def caps(f):
    P={k:np.array(v) for k,v in f.items() if k!='wrist'}; A,B,r,nm=[],[],[],[]
    for n in h.ALL:
        q=h.RAD[n]
        for i in range(3): A.append(P[f'{n}{i}']);B.append(P[f'{n}{i+1}']);r.append((q[i]+q[i+1])/2);nm.append(n)
        if n!='thumb': A.append(P['hand']*.65+P[n+'0']*.35);B.append(P[n+'0']);r.append(.0125);nm.append('ладонь')
    w,e=P['hand'],P['fore']; A.append(e+(w-e)*.15);B.append(w);r.append(.032);nm.append('предплечье'); A,B=np.array(A),np.array(B); return A[:,None]+(B-A)[:,None]*TH[:,None],np.array(r),nm
def loc(p,T): T=np.array(T); return (p-T[0])@T[1:].T@np.array([[1,0,0],[0,0,1],[0,-1,0]]).astype(float)   # строки T: оси x, вверх, назад
def sdf(p,g): n=np.array(g['g'].shape)-1; q=(p-g['lo'])/g['h']; c=np.clip(np.round(q).astype(int),0,n); return g['g'][c[:,0],c[:,1],c[:,2]]+np.linalg.norm(q-np.clip(q,0,n),axis=1)*g['h']
soft={'ладонь':3.,'предплечье':4.}; out={}
for gun in sys.argv[1:]:
    D=json.load(open(W+gun+('/run1.json' if os.environ.get('ONE') else '/run.json'))); G=dict(np.load(W+gun+('/f_frame.npz' if os.path.exists(W+gun+'/f_frame.npz') else '/f_gun.npz'))); R={k:[] for k in('рука в руку','левая в ствол','правая в ствол')}
    for f in D:
        C={s:caps(f[s]) for s in 'LR'}; p,q=C['L'][0],C['R'][0]; d=(np.linalg.norm(p[:,None,:,None]-q[None,:,None],axis=-1).min((2,3))-C['L'][1][:,None]-C['R'][1][None])*1000; s0=np.array([[soft.get(a,0) for a in C['L'][2]]]).T+np.array([[soft.get(a,0) for a in C['R'][2]]]); d=d+s0; k=np.unravel_index(d.argmin(),d.shape); R['рука в руку'].append((d[k],C['L'][2][k[0]]+'-'+C['R'][2][k[1]]))
        for s,n in(('L','левая в ствол'),('R','правая в ствол')): p,r,nm=C[s]; v=loc(p.reshape(-1,3),f['gun']); d=(sdf(v,G).reshape(p.shape[:2]).min(1)-r)*1000+np.array([soft.get(a,0) for a in nm]); j=d.argmin(); R[n].append((d[j],nm[j]))
    print('==',gun); t=np.array([f['t'] for f in D])
    for n,v in R.items():
        a=np.array([x[0] for x in v]); bad=a<-4; i=0; seg=[]
        while i<len(a):
            if bad[i]:
                j=i
                while j+1<len(a) and bad[j+1]: j+=1
                k=i+int(a[i:j+1].argmin()); seg.append('%.2f–%.2f: %.0f %s'%(t[i],t[j],a[k],v[k][1])); i=j
            i+=1
        print(n,'худшее %.1f мм, плохих кадров %d из %d'%(a.min(),bad.sum(),len(a)),'|',' ; '.join(seg[:9]))
    f=D[0]; z=lambda s,i:loc(np.array([f[s]['thumb%d'%i]]),f['gun'])[0]*1000; a,b=z('L',3),z('R',3); os.environ.get('ONE') or print('большие в хвате: левый ниже правого на %.0f мм, впереди на %.0f мм'%(b[2]-a[2],a[1]-b[1]),'' if a[2]<b[2]-5 and a[1]>b[1] else '  ПЛОХО: левый должен быть ниже и впереди')
    for s in 'LR': w=np.array([f[s]['wrist'] for f in D]); p=np.array([f[s]['hand'] for f in D]); v=np.linalg.norm(np.diff(p,axis=0),axis=1)*60; print(s,'запястье до %.0f° (%.2f с), скорость до %.1f м/с (%.2f с)'%(w.max(),t[w.argmax()],v.max(),t[v.argmax()]))
