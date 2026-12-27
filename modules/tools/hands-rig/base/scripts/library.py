# -*- coding: utf-8 -*-
"""Готовые описания предметов: рули разного размера, рукояти со спуском, цевьё, велосипедная грипса с тормозом.
Новый предмет = новая строка в C: поменять размеры в метрах, остальное посчитает hand_kit. Мир: x вправо, y вперёд, z вверх."""
import numpy as np, hand_kit as h
nz=h.nz; rad=np.radians; L=lambda v:[float(x) for x in v]
X,Y,Z=np.eye(3)
def bike():   # грипса и рычаг тормоза велосипеда, те же размеры, что в bike.py
    P=lambda t,f:[-.1025+t,.0299+.944*f,-.0218-.330*f]; n=np.array([0,.96,.27]); a,b=P(.012,.0125),P(.062,.0188); c=np.array(P(.0510,.0177))
    return dict(side='R',solid=1,shapes=[dict(type='capsule',a=[-.085,0,0],b=[.055,0,0],r=.0158),dict(type='capsule',a=a,b=b,r=.0045)],at=[-.024,0,0],T=[-1,0,0],F=[0,1,0],D=[0,0,1],shoulder=[-.06,-.53,.05],elbow_hint=[.30,-.30,-.10],splay=1,
        press=dict(index=dict(ignore=1,path=[[L(c+n*(.0045-.0029*i)),L(-n)] for i in range(4)])))
# руль: R радиус обода, r половина толщины, tilt наклон от вертикали, clock сколько градусов выше «9 и 3», sh плечо
def wheel(side,R,r,tilt,clock,sh):   # tilt от вертикали, clock: на сколько выше «9 и 3»
    m=-1 if side=='L' else 1; n=np.array([0,-np.cos(rad(tilt)),np.sin(rad(tilt))]); up=np.array([0,np.sin(rad(tilt)),np.cos(rad(tilt))]); q=rad(clock); o=np.cos(q)*m*X+np.sin(q)*up; T=np.cos(q)*up-np.sin(q)*m*X
    a=q+rad(21*.185/R); s=nz(n*.9-(np.cos(a)*m*X+np.sin(a)*up)*.45); c=(m*X*np.cos(a)+up*np.sin(a))*R
    return dict(side=side,shapes=[dict(type='torus',c=[0,0,0],n=L(n),R=R,r=r)],deco=[dict(type='capsule',a=L(-n*.045),b=L(-n*.008),r=.055)],at=L(o*R),T=L(T),F=L(-n),D=L(o),shoulder=sh,**(dict(elbow_hint=[m*.48,-.29,-.29 if clock<20 else -.2],splay=1) if tilt<45 else dict(elbow_hint=[m*(abs(sh[0])+.08),-.28,-.40])),roll=26,thumb=dict(free=L(c+s*(r+.008))))
# рукоять со спуском: наклон, полширины, полглубины, полвысоты, скругление, что сверху, спуск (y,z), большой, плечо, локоть
def gun(tl,hw,hd,hh,rnd,top,trig,free,sh,el):   # рукоять с наклоном tl и спуск
    u=np.array([0,np.sin(rad(tl)),np.cos(rad(tl))]); f=np.array([0,np.cos(rad(tl)),-np.sin(rad(tl))]); y,z=trig
    return dict(side='R',solid=2,shapes=[dict(type='box',c=L(u*-.012),axes=[L(X),L(f),L(u)],half=[hw,hd,hh],round=rnd)]+top+[dict(type='capsule',a=[0,.026,z-.0145],b=[0,y+.026,z-.0145],r=.003),dict(type='capsule',a=[0,y,z+.012],b=[0,y+.003,z-.009],r=.0032)],
        at=L(u*-.003),T=L(u),F=L(f),D=L(X),shoulder=sh,elbow_hint=el,roll=14,yaw=22,slide=4,flesh=3,thumb=dict(free=free),press=dict(index=dict(ignore=1,path=[[[0,y+.0055-.0025*i,z],[0,-1,0]] for i in range(3)])))
box=lambda c,hf,r=.004:dict(type='box',c=c,axes=[L(X),L(Y),L(Z)],half=hf,round=r)
# левая снизу на цевье: радиус, точка, плечо
def under(R,at,sh,deco=(),el=(-.20,.05,-.40),turn=0):   # левая снизу на цевье; turn: на сколько градусов кисть провёрнута вокруг цевья так, что большой опускается (касание ладони то же)
    c,s=np.cos(np.radians(turn)),np.sin(np.radians(turn)); Y=lambda v:np.array([v[0]*c-v[2]*s,v[1],v[2]*c+v[0]*s]); T=Y(nz([-.30,.95,0])); F=Y(nz([.95,.30,0])); return dict(side='L',shapes=[dict(type='capsule',a=[0,at[1]-.12,at[2]],b=[0,at[1]+.12,at[2]],r=R)],deco=list(deco),at=at,T=L(T),F=L(F),D=L(Y(np.array([0,0,-1.]))),shoulder=sh,elbow_hint=list(el))
AR=[box([0,.045,.0650],[.014,.135,.026])]; RSH,REL=[.17,-.48,.05],[.07,-.34,-.30]   # плечи автомата: правое у приклада, левое впереди
def like(cfg,seat,thumb=None): return dict(cfg,seat=seat,**({'thumb':dict(like=thumb)} if thumb else {}))   # «держи как там»: seat берётся из report.seat удачной позы, пальцы и локоть считаются заново
PUMP=[.4,12.4,47.2,2.0,12.5]   # посадка цевья дробовика, поднята на 3 мм: цевьё автомата толще
T_FORE=[24,44,53,22,8]   # большой на боку цевья: снизу вверх, прижат подушечкой, лёгкий внешний угол у среднего сустава (сверено с фото)
PSEAT=[.4,12.4,44.2,2.0,12.5]
ARL=under(.0235,[0,.24,.060],[-.20,-.26,.03],AR,(-.36,-.05,-.36),turn=25); PMP=under(.0205,[0,.33,.040],[-.22,-.14,.02],turn=25)
REV=[-1.6,8.0,34.8,.1,39.7]   # посадка револьвера, владельцу понравилась
C={'bike':bike(),
 'w_sport':wheel('L',.160,.0170,18,0,[-.19,-.50,.17]),'w_truck':wheel('R',.225,.0140,58,0,[.19,-.42,.30]),'w_retro':wheel('L',.200,.0100,28,0,[-.19,-.50,.17]),'w_10':wheel('R',.185,.0155,25,32,[.19,-.50,.17]),
 'ar_r':like(gun(28,.0125,.0185,.050,.010,AR,(.050,.0275),[-.018,.036,.042],RSH,REL),REV),'ar_l':like(ARL,PUMP,T_FORE),
 'pump':like(PMP,PSEAT,T_FORE),
 'revolver':gun(28,.0125,.0185,.050,.010,[box([0,.055,.052],[.012,.045,.018]),dict(type='capsule',a=[0,.06,.058],b=[0,.16,.058],r=.009)],(.050,.026),[-.018,.036,.042],[.12,-.60,.0],[.13,-.32,-.45]),
 'vgrip':dict(side='L',shapes=[dict(type='capsule',a=[0,.27,-.06],b=[0,.27,.035],r=.0165),box([0,.27,.066],[.020,.14,.022])],solid=1,at=[0,.27,-.010],T=[0,0,1],F=L(nz([.45,.89,0])),D=L(np.cross(Z,nz([.45,.89,0]))),shoulder=[-.22,-.16,.04],elbow_hint=[-.36,.0,-.36])}
C['bike']['seat']=[1.6, 19.0, 44.7, 14.5, 9.6]; C['w_truck']['seat']=[-0.6, 4.1, 45.2, 31.7, 29.1]      # посадки, подобранные под новую кисть: торец ручки не режет перепонку, на грузовике безымянный лежит на ободе

