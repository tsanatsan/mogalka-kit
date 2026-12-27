# -*- coding: utf-8 -*-
"""python pack.py ИМЯ файл.json   посчитанные хваты -> один файл для игры (weapon_hands.gd). Если в gun.json названы slide и mag, внутрь попадёт и перезарядка."""
import sys,os,json,glob,subprocess
H=os.path.dirname(os.path.abspath(__file__)); n,out=sys.argv[1:3]; O=os.environ['WORK']+'/g/'+n; g=json.load(open(O+'/gun.json')); sys.path[:0]=[H,H+'/../../scripts']; import anygun

def arm(p,s):                                                            # плечо и локоть у длинного оружия: плечи на ширине тела, локти вниз и в стороны, запястье как можно прямее
    import numpy as np; W,F=np.array(p['W']),np.array(p['HM'])[1]; l1,l2=.325,.262; sg=-1 if s=='L' else 1; best=None
    for dy in(0,-.04,-.08,.04):
        S=np.array([-.23,-.26,-.02] if s=='L' else [.13,-.47,-.05])+[0,dy,0]; w=W-F*0; d=w-S; L=np.linalg.norm(d); d/=L
        if not .30<L<.56: continue
        x=(l1*l1-l2*l2+L*L)/(2*L); r=np.sqrt(max(l1*l1-x*x,0)); a=np.cross(d,[0,0,1.]); a/=np.linalg.norm(a); b=np.cross(a,d)
        for g in np.radians(range(0,360,5)):
            E=S+d*x+(a*np.cos(g)+b*np.sin(g))*r; f=(w-E)/l2; wr=np.degrees(np.arccos(np.clip(f@F,-1,1))); el=np.degrees(np.arccos(np.clip((S-E)@(w-E)/l1/l2,-1,1)))
            c=wr+400*max(0,(w[0]+sg*.05-E[0])*sg)+300*max(0,E[2]-S[2]+.10)+300*max(0,(E[0]-S[0])*sg-.10)+.3*max(0,95-el)+.3*max(0,el-140)+40*abs(dy)
            if best is None or c<best[0]: best=c,S,E,(el,wr)
    return best[1:]
M=anygun.load(n).META; os.path.exists(O+'/p_R_btn.json') or json.dump(json.load(open(O+'/p_R_ready.json')),open(O+'/p_R_btn.json','w'))      # кнопка не указана: большой её не жмёт, рука просто расслаблена
full={'slide','mag'}<=set(g['nodes']) and all(os.path.exists(f'{O}/p_{k}.json') for k in M['fits'])
if full: subprocess.run([sys.executable,H+'/act.py',n],check=True,capture_output=True); A,B=[json.load(open(f'{O}/{f}.json')) for f in('act','act1')]
else:
    lg=g['kind']=='long'; cams=dict(eyes=[[-45,-315,205],[-12,55,-12],50],left=[[-520,20,220],[-10,0,0],38]) if not lg else dict(eyes=[[-105,-200,290],[-60,400,70],55],left=[[-800,60,260],[-10,90,30],42])
    A=dict(acts={},props=[],idle={},hide=[],idleL=[0,'gun','L'],idleR=[0,'gun','R'],kick=[10,26,10,.045,11,0] if not lg else [3,16,4,.04,14,0],eject=[13,40,80,1.5,-.5,1.5],fallv={},rest=[0,0,0],cams=cams,demo=[],demo_len=2.); 
    if lg: 
        S0=[[-.16,-.52,0.],[.12,-.60,0.]]                 # плечи и локти из расчёта: у длинного оружия они стоят иначе, чем у пистолета
        for i,s in enumerate('LR'): p=json.load(open(f'{O}/p_{s}.json')); sh,el,wr=arm(p,s); A['sh'+s]=[round((sh[k]-S0[i][k])*1000)+(50 if s=='L' and k==1 else 0) for k in range(3)]; A['elbow'+s]=[round(float(el[k]-sh[k]),3) for k in range(3)]; print('рука',s,'локоть согнут до %.0f°, запястье %.0f°'%wr)
    B=dict(A,idleL=[0,'chest:L','L',[0,0,0],'relax'],idleR=[0,'gun','R1'],rest=[8,45,12,0,0,0],kick=[14.5,30,14,.05,8.8,-3],**({} if lg else dict(shR=[-10,50,0])))
F=[f"{k}={O}/p_{k}.json" for k in['L','R','R_ready','R_btn','R1',*M['fits']] if os.path.exists(f'{O}/p_{k}.json')]; subprocess.run([sys.executable,H+'/../../scripts/pose_lib.py',O+'/poses.json',*F],check=True,capture_output=True)
json.dump(dict(name=n,axes=g['axes'],off=g['off'],scale=g['scale'],nodes=g['nodes'],poses=json.load(open(O+'/poses.json')),act=A,act1=B),open(out,'w'),ensure_ascii=False); print('ГОТОВО',out,'действия:',list(A['acts']) or 'только хват')
