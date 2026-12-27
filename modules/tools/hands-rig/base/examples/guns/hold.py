# -*- coding: utf-8 -*-
"""python hold.py ствол шаг...   хваты для ствола по его точной форме -> $WORK/g/ствол/p_ИМЯ.json; числа берутся из META в файле ствола
grid: сетки расстояний; R: правая на рукояти (палец на спуске, вдоль рамки); L: левая на цевье или поверх правой; остальное: fit-позы из META['fits']"""
import sys,os,json,copy,importlib,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../scripts',H]; import hand_kit as h, anygun
from scipy.optimize import least_squares
gun=sys.argv[1]; g=anygun.load(gun) if os.path.exists(os.environ['WORK']+f'/g/{gun}/gun.json') else importlib.import_module(gun); M=g.META; O=os.environ['WORK']+'/g/'+gun; nz=h.nz; X,Y,Z=np.eye(3); L=lambda v:[float(x) for x in v]; J=lambda n:json.load(open(f'{O}/p_{n}.json')); mm=lambda v:np.asarray(v,float)/1000
def rot(ax,a): ax=nz(ax);c,s=np.cos(a),np.sin(a);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)*c+s*K+(1-c)*np.outer(ax,ax)
rv=lambda v:np.eye(3) if np.linalg.norm(v)<1e-9 else rot(v,np.linalg.norm(v))
def save(n,r): json.dump(r,open(f'{O}/p_{n}.json','w')); q=r['report']; print(n,'|',{k:q.get(k) for k in('cost','wrist_flex_side','thumb_effort','palm_mm','palm_now','heel_was','heel_now','bend','gaps_mm','miss') if q.get(k) is not None},r.get('warn') or '',flush=True)
def field(name,nodes,step):                                              # щели уже 12 мм закрыты: палец туда всё равно не войдёт
    from scipy.ndimage import distance_transform_edt as edt,label
    V=[];
    for n in nodes:
        N=g.NODES[n]
        for p in N['parts']:
            z=np.load(f'{O}/{p}.npz'); v=z['v']; f=z['f']; a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; k=np.minimum((ar/(step*.5)**2*1.5).astype(int)+1,4000); i=np.repeat(np.arange(len(f)),k); r=np.random.default_rng(1).random((len(i),2)); s=r.sum(1)>1; r[s]=1-r[s]; q=a[i]+(b-a)[i]*r[:,:1]+(c-a)[i]*r[:,1:]
            for o in N.get('copies',[(0,0,0)]): V.append(q+np.array(o))
    V=np.concatenate(V); lo=V.min(0)-16; n=np.ceil((V.max(0)+16-lo)/step).astype(int)+1; S=np.ones(n,bool); i=np.round((V-lo)/step).astype(int); S[i[:,0],i[:,1],i[:,2]]=False; D0=edt(S)*step; lab,_=label(D0>6.); out=lab==lab[0,0,0]; inside=edt(~out)*step>6.-step*.25            # inside: туда шарик радиусом 6 мм не проходит
    G=np.where(inside,-edt(inside)*step+step*.5,edt(~inside)*step-step*.5)
    from scipy.spatial import cKDTree
    near=np.argwhere(abs(G)<4*step); d,_=cKDTree(V).query(lo+near*step,workers=-1); w=G[near[:,0],near[:,1],near[:,2]]; ok=abs(d-abs(w))<1.6*step; G[near[ok][:,0],near[ok][:,1],near[ok][:,2]]=d[ok]*np.sign(w[ok]); np.savez(f'{O}/f_{name}.npz',lo=lo/1000,h=step/1000,g=(G/1000).astype(np.float32)); print('СЕТКА',name,G.shape)
def body(name='gun',**k): return dict(type='grid',file=f'{O}/f_{name}.npz',dia=M.get('dia',45.),**k)
def full(base,Hd,ang,th,report,warn=()):
    o=copy.deepcopy(base) if base else dict(cup=dict(h.CUP),shapes=[],deco=[],local={},points={},frames={},angles={}); o.update(W=Hd.W.tolist(),HM=Hd.HM.tolist(),keys={},warn=list(warn),report=report,cup=dict(h.CUP))
    for n in h.FN: p,fr=h.finger(n,ang[n][:3],ang[n][3] if len(ang[n])>3 else 0.); o['local'][n],o['points'][n],o['frames'][n],o['angles'][n]=p.tolist(),(Hd.W+p@Hd.HM).tolist(),[m.tolist() for m in fr],np.round(ang[n],1).tolist()
    p,fr=h.thumb(th); o['local']['thumb'],o['points']['thumb'],o['frames']['thumb'],o['angles']['thumb']=p.tolist(),(Hd.W+p@Hd.HM).tolist(),[m.tolist() for m in fr],np.round(th,1).tolist(); return o
def fit(side,at,F,D,Pc,sh,pads,ang0,q0,wf=.6,mw=9.,slack=0.,cup=(2.,4.),palm=0.,arm=0.,seeds=((0,0,0,0,0,0),),lim=None):
    """кисть и пальцы сразу. at (мм): куда приходит точка ладони Pc (мм в осях кисти); F вдоль пальцев, D наружу из тыла; pads: палец -> (точка мм, куда давит, допуск мм)"""
    h.CUP.update(index=0.,middle=0.,ring=cup[0],pinky=cup[1]); F=nz(F); D=nz(np.array(D,float)-F*(np.array(D,float)@F)); T=np.cross(F,D)*(1 if side=='L' else -1); HM0=np.stack([T,F,D]); W0=mm(at)-mm(Pc)@HM0; ns=[n for n in pads if n!='thumb']; best=None; pads={n:(mm(p[0]),nz(p[1]),p[2]) for n,p in pads.items()}; ang0={n:(list(v)+[0.])[:4] for n,v in ang0.items()}
    free=[n for n in h.FN if n not in pads]
    def unpack(x):
        HM=HM0@rv(np.radians(x[3:6])).T; Hd=h.Hand(W0+x[:3]/1000,HM,sh); A={n:list(v) for n,v in ang0.items()}; i=6
        for n in h.FN: A[n]=list(x[i:i+4]); i+=4
        return Hd,A,x[i:i+5]
    def res(x):
        Hd,A,q=unpack(x); o=[*(x[:3]/mw*wf),*(x[3:6]/12*wf)]; P={n:h.finger(n,A[n][:3],A[n][3]) for n in h.FN}; P['thumb']=h.thumb(q)
        for n,(T_,N,tol) in pads.items(): p,fr=P[n]; r=h.RAD[n]; k=.25 if n!='thumb' else .35; w=Hd.W+(p[2]*k+p[3]*(1-k))@Hd.HM; v=w+N*(r[2]*k+r[3]*(1-k))-T_; d=v@N; o+=[d*2500,*((v-N*d)*1000/tol)]; o.append(1.5*(1-max(-1,-(fr[2][:,1]@Hd.HM)@N)))
        for n in h.ALL:
            p=P[n][0]; r=h.RAD[n]; o+=[min(0,Hd.gap(p[i],p[i+1],r[i],r[i+1],n=6)*1000-.2+slack)*1.2 for i in range(3)]
            if n!='thumb': o+=[h.hinge(A[n][i],*h.LIM[n][i])*.5 for i in range(3)]+[(A[n][2]-.55*A[n][1])/22]
        for n in h.FN: k=28 if n in pads else 11; o+=[(A[n][i]-ang0[n][i])/k for i in range(3)]+[(A[n][3]-ang0[n][3])/6]
        if arm: q_=Hd.W-np.linspace(.01,.20,9)[:,None]*(nz(Hd.HM[1])*.94+mm((-1,0,0) if side=='L' else (1,0,0))*1000*.0); o+=list(np.minimum(0,(h.sdf(q_,sh)-np.linspace(.027,.034,9))*1000)*arm)
        for a,b in zip(h.FN[:-1],h.FN[1:]):
            for i in(1,2): D_,_=h.segdist(P[a][0][i],P[a][0][i+1],P[b][0][i],P[b][0][i+1]); o.append(min(0,D_.min()*1000-15.5)*.5)
        o+=list((Hd.W+mm(Pc)@Hd.HM-mm(at))*1000/palm) if palm else []; o.append(np.sqrt(h.strain(q))); g_=h.sdf(Hd.W+h.PALM@Hd.HM,sh)*1000; o.append(min(0,g_.min()+3)*1.)
        if 'thumb' not in pads: o+=list((np.asarray(q)-q0)/12)
        for i in(1,2):
            for n in('index','middle'): D_,_=h.segdist(P['thumb'][0][i],P['thumb'][0][i+1],P[n][0][1],P[n][0][3]); o.append(min(0,D_.min()*1000-18)*.6)
        return np.array(o)
    for s_ in seeds:
        x0=np.array([*s_,*sum([ang0[n] for n in h.FN],[]),*q0],float); sc=np.r_[[4]*3,[6]*3,[10]*(len(x0)-6)]; r=least_squares(lambda z:res(x0+(z-10)*sc),np.full(len(x0),10.),max_nfev=35,diff_step=1e-3); r.x=x0+(r.x-10)*sc; best=r if best is None or r.cost<best.cost else best
    Hd,A,q=unpack(best.x); rep=dict(cost=round(float(best.cost),1),hand=np.round(best.x[:6],1).tolist(),thumb_effort=round(float(h.strain(q)),1),palm_mm=round(float(h.sdf(Hd.W+h.PALM@Hd.HM,sh).min()*1000),1),miss={},gaps_mm={})
    for n,(T_,N,tol) in pads.items(): p,_=h.finger(n,A[n][:3],A[n][3]) if n!='thumb' else h.thumb(q); r=h.RAD[n]; k=.25 if n!='thumb' else .35; v=Hd.W+(p[2]*k+p[3]*(1-k))@Hd.HM+N*(r[2]*k+r[3]*(1-k))-T_; rep['miss'][n]=(round(float(v@N*1000),1),round(float(np.linalg.norm(v-N*(v@N))*1000),1))
    for n in h.ALL: p=(h.finger(n,A[n][:3],A[n][3]) if n!='thumb' else h.thumb(q))[0]; r=h.RAD[n]; rep['gaps_mm'][n]=[round(Hd.gap(p[i],p[i+1],r[i],r[i+1])*1000,1) for i in range(3)]
    return full(None,Hd,A,q,rep)
def shapes(names,hands=()):
    o=[body(n) if isinstance(n,str) else n for n in names]
    for n in hands: o+=h.as_shapes(J(n))
    return o
def trig(): t=M['trig']; return dict(type='capsule',a=L(mm((0,t[0]-3.4,t[1]+9))),b=L(mm((0,t[0]-3.4,t[1]-9))),r=.0034)
def _snug(v):                                                               # один вариант левой и его оценка: меньше лучше
    d,b,t=v; r=h.snug(J('L0'),shapes(['gun']),h.as_shapes(J('R')),mm(d),turn=t,bend_max=b); q=r['report']; a,c=np.array(r['points']['thumb'])[3]*1000,np.array(J('R')['points']['thumb'])[3]*1000
    g=min(min(x) for x in q['gaps_mm'].values()); return q['thumb_effort']+max(0,q['bend']-36)*.35+q['palm_now']*.35+max(0,-g-1)*3+max(0,a[2]-c[2]+7)*.6+max(0,c[1]+25-a[1])*.2,r
if __name__=='__main__':
    for st in sys.argv[2:]:
        if st=='grid':
            for n,(nodes,step) in M['fields'].items(): field(n,nodes,step)
        elif st=='R':
            r_=M['R']; a=h.rad(r_['tilt']); U=np.array([0,np.sin(a),np.cos(a)]); F=np.array([0,np.cos(a),-np.sin(a)]); t=M['trig']; pull=M.get('pull',3.5); Q_=rot(U,h.rad(r_.get('spin',0))); F_,X_=Q_@F,Q_@X      # spin: кисть обёрнута вокруг рукояти назад, предплечье идёт прямее (длинное оружие)
            cfg=dict(side='R',solid=1,shapes=[body('gun'),trig()],grip_mm=r_.get('dia',46),at=L(mm(r_['at'])),T=L(U),F=L(F_),D=L(X_),shoulder=r_.get('shoulder',[.12,-.60,.0]),elbow_hint=r_.get('elbow',[.13,-.32,-.45]),roll=r_.get('roll',14),yaw=r_.get('yaw',22),slide=r_.get('slide',4),web=L(mm(r_['web'])),flesh=3,thumb=dict(target=L(mm(r_['ttarget'])),normal=[1,0,-.1]) if 'ttarget' in r_ else dict(free=L(mm(r_['thumb']))),press=dict(index=dict(ignore=1,path=[[L(mm((0,t[0]-pull*i/2,t[1]-1))),[0,-1,0]] for i in range(3)])))
            r=h.solve(cfg); save('R',r); f=M['ready']; Hd=h.Hand(r['W'],r['HM'],shapes(['gun'])); q,miss,gp=h.press(Hd,'index',L(mm(f)),[-1,0,0],0); o=copy.deepcopy(r); p,fr=h.finger('index',q[:3],q[3]); o['local']['index']=p.tolist(); o['frames']['index']=[m.tolist() for m in fr]; o['points']['index']=(Hd.W+p@Hd.HM).tolist(); o['keys']={}; o['angles']['index']=np.round(q,1).tolist(); o['warn']=['мимо %.1f, зазор %.1f'%(miss,gp)]; save('R_ready',o)
            if 'btn' in M:
                T0=mm(M['btn'][0]); Hd=h.Hand(r['W'],r['HM'],shapes(['gun'])); pt={n:np.array(r['local'][n]) for n in h.FN}; o=copy.deepcopy(r); best=None; C=mm(r_['at'])
                for a in M.get('btn_turn',(0,8,16)):                         # рукоять проворачивается в кисти, чтобы большой дотянулся
                    Q=rot(U,-h.rad(a)); Hd=h.Hand(C+Q@(np.array(r['W'])-C),np.array(r['HM'])@Q.T,shapes(['gun'])); q,gp,x=h.fit_thumb(Hd,pt,T0,M['btn'][1]); p,_=h.thumb(q); e=np.linalg.norm(Hd.W+(p[3]+nz(np.array(M['btn'][1],float)@Hd.HM.T)*h.RAD['thumb'][3])@Hd.HM-T0)*1000; c=e*1.5+a*.12+max(0,-min(gp))*4
                    if best is None or c<best[0]: best=(c,a,e,Hd,q,gp)
                _,a,e,Hd,q,gp=best; A={n:(list(r['angles'][n])+[0.])[:4] for n in h.FN}; A['index']=[9.4,4,4,3.4]
                if a: A.update({n:h.close(Hd,n,dia=48.)+[0.] for n in('middle','ring','pinky')})
                save('R_btn',full(r,Hd,A,q,dict(turn=a,miss=round(e,1),gaps_mm=dict(thumb=np.round(gp,1).tolist()),thumb_effort=round(float(h.strain(q)),1))))
        elif st=='RT':                                                       # поднять правый большой, кисть не трогая: он лежит НАД левым
            for n in('R','R_ready'):
                r=J(n); Hd=h.Hand(np.array(r['W']),np.array(r['HM']),shapes(['gun'])); pt={k:np.array(r['local'][k]) for k in h.FN}; q,gp,x=h.fit_thumb(Hd,pt,mm(M['R']['up']),[1,0,-.1]); p,fr=h.thumb(q); r['local']['thumb']=p.tolist(); r['points']['thumb']=(Hd.W+p@Hd.HM).tolist(); r['frames']['thumb']=[m.tolist() for m in fr]; r['angles']['thumb']=np.round(q,1).tolist(); r['report']['thumb_effort']=round(float(h.strain(q)),2); r['report']['gaps_mm']['thumb']=np.round(gp,1).tolist(); save(n,r)
        elif st=='RM':                                                       # средний правой: close() мог упереться в скобу и оставить его прямым; кладём поверх ручки рядом с безымянным
            from scipy.optimize import least_squares as ls
            r=J('R'); Hd=h.Hand(np.array(r['W']),np.array(r['HM']),shapes(['gun'])); a0=(list(r['angles']['ring'])+[0.])[:4]; ir=np.array(r['local']['index']); rr=np.array(r['local']['ring']); rd=h.RAD['middle']
            def cost(x):
                p,_=h.finger('middle',x[:3],x[3]); g_=np.array([Hd.gap(p[i],p[i+1],rd[i],rd[i+1]) for i in range(3)])*1000; o=[min(0,v-.2)*2. for v in g_]+[max(0,g_[2]-.4)*.5,max(0,g_[1]-6)*.2,(x[2]-.55*x[1])/25,x[3]/6]+[(x[i]-a0[i])/18 for i in range(3)]
                for q_,rn in((ir,'index'),(rr,'ring')):
                    for i in(1,2):
                        for j in(0,1,2): D_,_=h.segdist(p[i],p[i+1],q_[j],q_[j+1]); o.append(min(0,D_.min()*1000-16)*.8)
                return np.array(o+[h.hinge(x[i],*h.LIM['middle'][i]) for i in range(3)])
            b=min((ls(lambda z:cost(z*10),np.array(v,float)/10,diff_step=1e-2) for v in(a0,[a0[0]+12,a0[1],a0[2],0],[45,60,35,0],[25,85,45,0],[10,95,50,0])),key=lambda q:q.cost); x=b.x*10; p,fr=h.finger('middle',x[:3],x[3]); gp=[round(Hd.gap(p[i],p[i+1],rd[i],rd[i+1])*1000,1) for i in range(3)]; print('средний',np.round(r['angles']['middle']),'->',np.round(x),gp,'кончик',np.round((Hd.W+p[3]@Hd.HM)*1000))
            for n in('R','R_ready','R_btn'):
                if not os.path.exists(f'{O}/p_{n}.json') or (n=='R_btn' and J(n)['report'].get('turn')): continue
                q=J(n); W_,M_=np.array(q['W']),np.array(q['HM']); q['local']['middle']=p.tolist(); q['points']['middle']=(W_+p@M_).tolist(); q['frames']['middle']=[m.tolist() for m in fr]; q['angles']['middle']=np.round(x,1).tolist(); json.dump(q,open(f'{O}/p_{n}.json','w'))
        elif st=='R1':                                                       # одна рука: большой прижат вниз на щёчку, там, где в двуручном хвате лежала левая ладонь
            r=J('R'); Hd=h.Hand(np.array(r['W']),np.array(r['HM']),shapes(['gun'])); pt={k:np.array(r['local'][k]) for k in h.FN}; h.FREEW=3e4; q,gp,x=h.fit_thumb(Hd,pt,free=L(mm(M['R'].get('down',(-16,32,34))))); h.FREEW=4e3; p,fr=h.thumb(q); r['local']['thumb']=p.tolist(); r['points']['thumb']=(Hd.W+p@Hd.HM).tolist(); r['frames']['thumb']=[m.tolist() for m in fr]; r['angles']['thumb']=np.round(q,1).tolist(); r['report']['thumb_effort']=round(float(h.strain(q)),2); r['report']['gaps_mm']['thumb']=np.round(gp,1).tolist(); print('большой',np.round(np.array(r['points']['thumb'])*1000).astype(int).tolist(),'до соседей %.1f'%x); save('R1',r)
        elif st=='LA':                                                       # левая поверх правой для любой модели: несколько мест для большого и пределов запястья, берём самое удобное
            from concurrent.futures import ProcessPoolExecutor as Pool
            l=M['L']; T0=np.array(l['target'],float); b_=l.get('bend',40); V=[(T0+np.array(d,float),b,t) for d,b,t in(((0,0,0),b_-4,1.5),((0,-9,0),b_-4,1.5),((0,-6,-6),b_+3,1.),((0,5,-3),b_+3,1.))]
            with Pool(int(os.environ.get('J','2'))) as p: Q=list(p.map(_snug,V))
            for (d,b,t),(c_,r) in zip(V,Q): print('  большой',np.round(d).astype(int).tolist(),'запястье до',b,'-> оценка %.1f'%c_,{k:r['report'][k] for k in('thumb_effort','palm_now','bend')})
            save('L',min(Q,key=lambda q:q[0])[1])
        elif st=='L':
            l=M['L']
            if l['kind']=='over':                                            # поверх правой; кисть на 45–50° вниз: левый большой ниже правого и впереди, вдоль рамки
                a=h.rad(l.get('fall',48)); F=[.10,np.cos(a),-np.sin(a)]; D=nz(np.cross([0,np.sin(a),np.cos(a)],F)); r=h.solve(dict(side='L',shapes=shapes(['gun'],['R']),grip_mm=62,at=L(mm(l['at'])),T=L(np.cross(F,D)),F=F,D=L(D),shoulder=[-.16,-.52,.0],elbow_hint=[-.36,-.25,-.38],roll=l.get('roll',10),yaw=0,slide=0,flesh=2.5,thumb=dict(target=L(mm(l['target'])),normal=[1,0,-.15]) if 'target' in l else dict(free=L(mm(l['thumb'])))))
                if l.get('snug',1): save('L0',r)
                if l.get('snug',1)==1: r=h.snug(r,shapes(['gun']),h.as_shapes(J('R')),mm(l['target']),turn=1.5,bend_max=l.get('bend',36))   # основание ладони к рукояти
            elif l['kind']=='under':                                         # под цевьём: ладонь снизу, пальцы справа, большой слева
                r=h.solve(dict(side='L',shapes=shapes(['gun']),grip_mm=l.get('dia',52),at=L(mm(l['at'])),T=[0,1,0] if 'T' not in l else l['T'],F=l.get('F',[1,0,0]),D=l.get('D',[0,0,-1]),shoulder=l.get('shoulder',[-.30,-.16,.02]),elbow_hint=l.get('elbow',[-.26,.10,-.42]),roll=l.get('roll',20),yaw=l.get('yaw',(6,14,22)),slide=l.get('slide',(0,5,10)),flesh=2.5,thumb=dict(like=l['like']) if 'like' in l else dict(free=L(mm(l['thumb'])))))
            save('L',r)
        else:
            c=M['fits'][st]; hs=shapes([],c.get('hands',())); mp=c.get('map')          # map: рука стоит на откинутой детали, переводим её в оси этой детали
            if mp: hs=[dict(o,a=L(mp(np.array(o['a'])*1000)/1000),b=L(mp(np.array(o['b'])*1000)/1000)) if 'b' in o else o for o in hs]
            save(st,fit(c.get('side','L'),c['at'],c['F'],c['D'],c['Pc'],shapes(c['sh'])+hs,c.get('pads',{}),c['ang'],c['th'],**{k:c[k] for k in('wf','mw','slack','cup','seeds','palm','arm') if k in c}))
