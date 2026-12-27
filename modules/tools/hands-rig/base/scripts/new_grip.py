# -*- coding: utf-8 -*-
"""Одна команда: предмет -> готовая папка для игры (hand.glb, pose.json, arm_rig.gd).
python new_grip.py ИМЯ папка   ИМЯ из library.py (bike, w_sport, ar_r, ...), из hand_kit.demo (wheel, pistol, bottle, ...) или путь к своему .json с описанием предмета"""
import sys,os,json,shutil,subprocess
K=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,K); import hand_kit as h, library
B=os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender')
def main(k,out):
    os.makedirs(out,exist_ok=True); cfg=json.load(open(k)) if k.endswith('.json') else library.C.get(k) or h.demo(k)
    r=h.solve(cfg); r['deco']=cfg.get('deco',[]); R=r['report']; json.dump(r,open(out+'/pose.json','w'))
    print('ПОЗА: запястье %.0f°, усилие большого %.1f (норма до 4)'%(R['wrist_deg'],R['thumb_effort'])); print('ЗАМЕЧАНИЯ:',r['warn'] or 'нет')
    p=subprocess.run([B,'-b','--python',K+'/build_rig.py','--',out+'/pose.json',out],env=dict(os.environ,VIEWS=os.environ.get('VIEWS','none')),capture_output=True,text=True); T=p.stdout+p.stderr
    for l in T.splitlines():
        if any(w in l for w in('СЕТКА','РУКА В','НОРМАЛИ','Error')): print(l)
    if not os.path.exists(out+'/hand.glb') or 'Traceback' in T: print(T[-1500:]); sys.exit('рука не собралась')
    shutil.copy(K+'/arm_rig.gd',out+'/arm_rig.gd'); print('ГОТОВО:',out)
if __name__=='__main__':
    if len(sys.argv)<3: sys.exit(__doc__)
    main(sys.argv[1],sys.argv[2])
