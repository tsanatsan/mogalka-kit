# -*- coding: utf-8 -*-
"""python act.py ствол   META -> $WORK/g/ствол/act.json (дорожки действий) и poses.json (позы рук)"""
import sys,os,json,importlib,glob,subprocess,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../../scripts',H]; gun=sys.argv[1]; g=__import__('anygun').load(gun) if os.path.exists(os.environ['WORK']+f'/g/{gun}/gun.json') else importlib.import_module(gun); M=g.META; O=os.environ['WORK']+'/g/'+gun; u=np.array(M.get('magaxis',(0,0,1)),float); r=lambda v:[round(float(x),2) for x in v]
def along(d,extra=(0,0,0),rot=(0,0,0)): return r(np.r_[-u*d+np.array(extra),rot])
WORKP=[15,-75,35,20,9,-24]; RACKP=[32,-48,-3,10,34,5]; Z=[0,0,0]
def pistol(M):
    tr,lk=M['travel'],M['lock']; w=M.get('work',WORKP); rk=M.get('rackpos',RACKP); s=lambda d:[0,-d,0]; tl=M.get('trig_turn',0); tp=[0,-M.get('pull',3.5),0] if not tl else [0,0,0,-tl,0,0]; ham=M.get('hammer'); hs=[0,0,0,ham or 0,0,0]
    def fire(last): 
        N={'slide':[[.045,Z],[.075,s(tr),'l'],[.082,s(tr)],[.10 if last else .13,s(lk if last else 0),'l']],'trigger':[[0,Z],[.04,tp],[.13,tp],[.20,Z]]}
        if 'tsafe' in g.NODES: N['tsafe']=[[0,Z],[.02,[0,0,0,-7,0,0]],[.15,[0,0,0,-7,0,0]],[.20,Z]]
        if ham: N['hammer']=[[.035,Z],[.045,hs,'l'],[.06,hs],[.075,[0,0,0,-4,0,0]],[.12,Z]]
        if 'barrel' in g.NODES and M.get('tilt'): N['barrel']=[[.047,Z],[.056,[0,-3,-M['tilt'],0,0,0]],[.115,[0,-3,-M['tilt'],0,0,0]],[.128,Z]] if not last else [[.047,Z],[.056,[0,-3,-M['tilt'],0,0,0]]]
        a=dict(len=.22,nodes=N,ev=[[.045,'shot'],[.062,'eject']],R=[[0,'gun','R'],[.04,'gun','R',Z,'R:index2'],[.13,'gun','R',Z,'R:index2'],[.20,'gun','R']])
        if last: a['set']={'slide':s(lk),'slidestop':[0,0,M.get('stopup',2.2)],**({'barrel':[0,-3,-M['tilt'],0,0,0]} if M.get('tilt') else {})}; N['slidestop']=[[.07,Z],[.09,[0,0,M.get('stopup',2.2)]]]; a['vis']={'round':[[0,0],[1,0]]}
        return a
    def reload(empty):
        L=M.get('maglen',122); t1=1.36; push='L_push'; ws=[0,-0,0]
        P=dict(mag=[[0,'gun',Z],[.27,'gun',Z],[.272,'fall',Z],[.52,'fall',Z],[.521,'hip:L_mag',Z],[.60,'hip:L_mag',Z],[.95,'gun',along(L+50,(-14,-8,0),(-7,0,-5))],[1.04,'gun',along(L)],[1.22,'gun',Z,'a'],[1.4,'gun',Z]])
        N={'slide':[[0,s(lk if empty else 0)],[t1,s(lk if empty else 0)]],'catch':[[.23,Z],[.27,M.get('btnpush',[2,0,0])],[.36,M.get('btnpush',[2,0,0])],[.42,Z]],'trigger':[[0,Z]]}
        G=[[.02,Z],[.26,w],[1.20,w],[1.23,[w[0],w[1],w[2]+14,w[3]+4,w[4],w[5]]],[1.32,w]]
        Lh=[[0,'gun','L'],[.03,'gun','L'],[.13,'gun','L',[-55,-12,-30,0,10,0],'open'],[.50,'hip:L_mag','L_mag',Z,'open','s',(-30,0,0)],[.60,'mag','L_mag'],[1.10,'mag','L_mag'],[1.20,'mag',push],[1.28,'mag',push],[1.36,'gun',push,along(20,(-50,0,0))]]
        Rh=[[0,'gun','R'],[.10,'gun','R_ready'],[.23,'gun','R_btn'],[.34,'gun','R_btn'],[.47,'gun','R_ready']]
        ev=[[.27,'магазин выпал'],[1.22,'магазин дослан']]
        if M.get('heel'):
            h=.44; sh=lambda K,c=.3:[k if k[0]<c else [round(k[0]+h,3),*k[1:]] for k in K]; t1+=h; lk0=s(lk if empty else 0)
            P['mag']=[[0,'gun',Z],[.29,'gun',Z],[.35,'gun',along(40),'d'],[.42,'gun',along(40)],[.62,'gun',along(L*.9),'a'],[.68,'gun',along(L+40,(-25,-15,0),(-8,0,-6))],[.69,'fall',Z],[.95,'fall',Z],[.951,'hip:L_mag',Z],*sh([[.60,'hip:L_mag',Z],[.95,'gun',along(L+50,(-14,-8,0),(-7,0,-5))],[1.04,'gun',along(L)],[1.22,'gun',Z,'a'],[1.4,'gun',Z]])]
            N['slide']=[[0,lk0],[t1,lk0]]; N['catch']=[[.28,Z],[.33,M.get('btnpush',[0,-4,0])],[.52,M.get('btnpush',[0,-4,0])],[.62,Z]]; G=sh(G,.5)
            Lh=[[0,'gun','L'],[.03,'gun','L'],[.12,'gun','L',[-50,-12,-30,0,10,0],'open'],[.27,'gun','L_mag',along(43,(-3,-3,0)),'open','s',(-20,0,-20)],[.37,'gun','L_mag',along(40)],[.42,'mag','L_mag'],[.68,'mag','L_mag'],[.74,'gun','L_mag',along(L+75,(-60,-30,0),(-10,0,-8)),'open'],[.94,'hip:L_mag','L_mag',Z,'open'],*sh(Lh[4:])]
            Rh=[[0,'gun','R'],[.12,'gun','R_ready']]; ev=[[.60,'магазин вынут'],[1.22+h,'магазин дослан']]
        if empty:
            t=t1; b=dict(slide=[[t+.35,s(lk)],[t+.50,s(tr),'a'],[t+.52,s(tr)],[t+.555,s(0),'a']]); N['slide']=N['slide'][:1]+b['slide']; G+=[[t+.04,w],[t+.30,rk],[t+.35,rk],[t+.50,[rk[0],rk[1]+12,rk[2]+4,rk[3]+3,rk[4],rk[5]]],[t+.56,[rk[0],rk[1]+5,rk[2],rk[3]-2.5,rk[4],rk[5]]],[t+.62,rk],[t+.92,Z]]
            Lh+=[[t+.31,'slide','L_rack',[-22,0,38,0,0,10],'open','s',(-45,-20,0)],[t+.35,'slide','L_rack'],[t+.51,'slide','L_rack'],[t+.63,'gun','L_rack',[-30,-(tr+35),34,0,12,14],'open','d'],[t+.80,'gun','L',[-50,12,-10,0,12,0],'open','s',(-50,0,0)],[t+.96,'gun','L']]
            Rh+=[[t+.80,'gun','R_ready'],[t+.95,'gun','R']]; ev+=[[t+.52,'затвор отпущен']]; n=t+1.0
            if 'slidestop' in g.NODES: N['slidestop']=[[t+.36,[0,0,M.get('stopup',2.2)]],[t+.44,Z]]
            if M.get('tilt'): N['barrel']=[[0,[0,-3,-M['tilt'],0,0,0]],[t+.535,[0,-3,-M['tilt'],0,0,0]],[t+.553,Z]]
        else: Lh+=[[t1+.19,'gun','L',[-40,8,-10,0,10,0],'open'],[t1+.34,'gun','L']]; G+=[[t1+.26,Z]]; Rh+=[[t1+.14,'gun','R_ready'],[t1+.30,'gun','R']]; n=t1+.36
        V={'round':[[0,0],[.5,1],[n,1]]} if empty else {}
        a=dict(len=n,gun=G,nodes=N,props=P,L=Lh,R=Rh,ev=ev,vis=V)
        if empty: a['set']={'slide':Z,'slidestop':Z,'barrel':Z}
        return a
    return dict(fire=fire(0),last=fire(1),reload=reload(1),tactical=reload(0)),[[.35,'fire'],[.75,'fire'],[1.15,'last'],[1.60,'reload'],[4.25+.44*M.get('heel',0),'fire']],4.9+.44*M.get('heel',0)
KIND=dict(pistol=pistol)
try: from acts2 import KIND2; KIND.update(KIND2)
except ImportError: pass
CH=[0,'chest:L','L',Z,'relax']
def one(acts):                                                          # тот же набор с одной руки: левая ждёт у груди, приходит только на перезарядку, большой правой прижат вниз
    import copy
    def f(a):
        a=copy.deepcopy(a); a['R']=[[k[0],k[1],'R1' if k[2]=='R' else k[2],*k[3:]] for k in a.get('R',[])]
        for k in a['R']:
            if len(k)>4 and k[4].startswith('R:'): k[4]='R1:'+k[4][2:]
        K=a.get('L')
        if K:
            i=0
            while K[i][2]=='L': i+=1
            j=len(K)
            while K[j-1][2]=='L': j-=1
            t0=max(0.,K[i][0]-.34); go=[[round(t0,3),*CH[1:]]]; back=[[round(max(K[-1][0],K[j-1][0]+.32),3),*CH[1:]]]
            if K[i][1]=='gun': go=[[round(max(.04,K[i][0]-.12),3),'gun','L',[-105,-20,-50,0,10,0],'open']]      # сразу к стволу: сперва вбок, чтобы не пройти сквозь правое предплечье
            if K[j-1][1]=='gun' and K[j-1][2]!='L_rack': e=K[j-1][0]; back=[[round(e+.14,3),'gun','L',[-105,-20,-50,0,10,0],'open'],[round(e+.44,3),*CH[1:]]]
            a['L']=[[0,*CH[1:]],*go,*K[i:j],*back]; a['len']=max(a['len'],back[-1][0]+.01)
            if K[i][1]=='gun':                                          # левой ещё подняться от груди: всё действие сдвинуто
                d=.16; sh=lambda T:[[round(k[0]+d,3),*k[1:]] for k in T]; a['L']=[a['L'][0],*sh(a['L'][1:])]; a['len']+=d; a['ev']=sh(a['ev'])
                for q in('gun','R'): a[q]=sh(a[q])
                for q in('nodes','props','vis'): a[q]={n:sh(v) for n,v in a.get(q,{}).items()}
            m=K[i]
            if m[1]=='gun' and len(m)<7: m[5:]=[m[5] if len(m)>5 else 's',[-30,0,-30]]
        return a
    return {k:f(v) for k,v in acts.items()}
if __name__=='__main__':
    acts,demo,n=KIND[M.get('kind','pistol')](M); C=dict(acts=acts,demo=demo,demo_len=n,props=M.get('props',['mag']),idle=M.get('idle',{}),hide=M.get('hide',[]),idleL=[0,'gun','L'],idleR=[0,'gun','R'],kick=M.get('kick',[10,26,10,.045,11,0]),eject=M.get('eject',[13,40,80,1.5,-.5,1.5]),fallv={p:r(-u*.35) for p in M.get('props',['mag'])},rest=M.get('rest',Z),cams=M.get('cams',dict(eyes=[[-45,-315,205],[-12,55,-12],50],left=[[-520,20,220],[-10,0,0],38],grip=[[-430,70,95],[-10,12,18],30],right=[[520,120,160],[0,10,-10],34])))
    json.dump(C,open(O+'/act.json','w'),ensure_ascii=False); rt=[d[0] for d in demo if d[1]=='reload'][0]; C1=dict(C,acts=one(acts),demo=[[round(d[0]+.4*(d[0]>rt),2),d[1]] for d in demo],demo_len=n+.4,idleL=CH,idleR=[0,'gun','R1'],rest=[C['rest'][0]+8,C['rest'][1]+45,C['rest'][2]+12,0,0,0],shR=[-10,50,0],kick=[C['kick'][0]*1.45,C['kick'][1]*1.15,C['kick'][2]*1.4,C['kick'][3]*1.1,C['kick'][4]*.8,(C['kick'][5] or 0)-3]); json.dump(C1,open(O+'/act1.json','w'),ensure_ascii=False); F=[f"{os.path.basename(f)[2:-5]}={f}" for f in sorted(glob.glob(O+'/p_*.json'))]; print(subprocess.run([sys.executable,H+'/../../scripts/pose_lib.py',O+'/poses.json',*F],capture_output=True,text=True).stdout[:200])
