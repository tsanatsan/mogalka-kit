"""Хват любой формы анатомической рукой. Числа и ограничения перенесены из велосипеда (examples/bike).
Местные оси кисти: t к большому пальцу, f вдоль пальцев, d наружу из тыла; ноль в запястье; метры, градусы.
Мир = W + p @ HM, где строки HM = T, F, D. Левая рука: T x F = D, правая: T x F = -D (это проверяется).
Запуск: hand_kit.py wheel|pistol|bar [out.json]   или из своего кода: solve(cfg) -> dict"""
import numpy as np, json, sys
from scipy.optimize import minimize
K=1.06e-3; rad=np.radians; nz=lambda v:np.asarray(v,float)/np.linalg.norm(v)
FN=('index','middle','ring','pinky'); ALL=FN+('thumb',)
BONES=dict(thumb=(43.0,31.57,27.34),index=(39.78,22.38,19.66),middle=(44.63,26.33,21.35),ring=(41.37,25.65,21.25),pinky=(32.74,18.11,19.69))   # мм, с мягким кончиком
MCP=dict(index=(22,98,-.5),middle=(1.5,101,3.5),ring=(-18.5,95.5,3.5),pinky=(-36.5,87,-1)); CMC_T=np.array((25.5,33.5,-14))*K   # по костям MyoSuite; пястная большого от сустава до сустава 43
RAD=dict(index=(.0123,.0108,.0097,.0080),middle=(.0126,.0111,.0100,.0084),ring=(.0122,.0107,.0096,.0081),pinky=(.0110,.0095,.0087,.0074),thumb=(.0150,.0130,.0114,.0088))   # палец в перчатке; голая рука ~ на 1.5 мм тоньше
FAN=dict(index=-.05,middle=0,ring=.04,pinky=.09); FORE,UPPER=.262,.325
# живые пределы: сгиб - среднее по 7 работам (PMC4372184), разгибание костяшки и ход вбок (к большому, к мизинцу) - 31 человек, запястье прямо (PMC6436119)
LIM=dict(index=((-23,80),(0,104),(0,68)),middle=((-25,85),(0,107),(0,70)),ring=((-22,87),(0,107),(0,66)),pinky=((-31,86),(0,104),(0,69)))
SIDE=dict(index=(31,21),middle=(13,20),ring=(8,28),pinky=(15,48))
def side_limit(n,knuckle):
    """ход пальца вбок. При согнутой костяшке боковые связки натянуты и вбок палец почти не ходит; спад по прямой - наше допущение"""
    k=np.clip(1-max(knuckle,0)/85,.05,1); return SIDE[n][0]*k*.6,SIDE[n][1]*k*.6                       # .6: крайние углы только с усилием
# хват цилиндров 10/60/120 мм, углы сняты прямо по костям на томографе, 10 человек (Shimawaki 2019, PMC6339738)
CT_D=(10,60,120); CT=dict(index=((65.6,39.7,32.2),(105.5,48,24.2),(48.2,35.2,18.9)),middle=((75.9,46.3,22.9),(104.8,48.1,25.9),(64.8,34.5,20)),ring=((76.6,38.7,15.1),(110.5,48.7,24.7),(57.2,27.1,16.1)),pinky=((64.1,35.2,12.6),(93,32.8,15.2),(65.8,30,11.9)))
CT_SD=(11,9,12)
def natural(n,dia): return np.array([np.interp(dia,CT_D,a) for a in CT[n]])                          # как этот палец сгибают живые люди на такой толщине
def thickness(s): return s.get('dia',45.) if s['type']=='grid' else 2000*s['r'] if s['type'] in('capsule','torus','sphere') else 4000*(s['half'][0]+s['half'][1])/np.pi   # мм; у коробки по обхвату
# ---------------------------------------------------------------- предмет: список форм, отрицательное расстояние = внутри
_GR={}
def grid(f):
    if f not in _GR: z=np.load(f); _GR[f]=(z['lo'],float(z['h']),z['g'])
    return _GR[f]
def sdf(P,shapes):
    d=np.full(P.shape[:-1],9.)
    for s in shapes:
        k=s['type']
        if k=='capsule': a,b=np.array(s['a'],float),np.array(s['b'],float); ab=b-a; h=np.clip((P-a)@ab/(ab@ab),0,1); q=np.linalg.norm(P-a-h[...,None]*ab,axis=-1)-s['r']
        elif k=='torus': n=nz(s['n']); v=P-np.array(s['c'],float); y=v@n; q=np.hypot(np.linalg.norm(v-y[...,None]*n,axis=-1)-s['R'],y)-s['r']
        elif k=='box': A=np.array([nz(x) for x in s['axes']]); r=s.get('round',0); v=np.abs((P-np.array(s['c'],float))@A.T)-np.array(s['half'])+r; q=np.linalg.norm(np.maximum(v,0),axis=-1)+np.minimum(v.max(-1),0)-r
        elif k=='sphere': q=np.linalg.norm(P-np.array(s['c'],float),axis=-1)-s['r']
        elif k=='grid':                                                            # точная форма предмета: сетка расстояний из grid.py
            lo,h_,g=grid(s['file']); u=(P-np.array(s.get('off',(0,0,0)))-lo)/h_; w=np.clip(u,0,np.array(g.shape)-1.001); i=w.astype(int); f=w-i; q=0.
            for a_ in(0,1):
                for b_ in(0,1):
                    for c_ in(0,1): q=q+g[i[...,0]+a_,i[...,1]+b_,i[...,2]+c_]*(f[...,0] if a_ else 1-f[...,0])*(f[...,1] if b_ else 1-f[...,1])*(f[...,2] if c_ else 1-f[...,2])
            q=q+np.linalg.norm(u-w,axis=-1)*h_
        else: raise ValueError(k)
        d=np.minimum(d,q)
    return d
class Hand:
    def __init__(s,W,HM,shapes): s.W,s.HM,s.sh=np.array(W,float),np.array(HM,float),shapes
    def gap(s,a,b,r0,r1,shapes=None,n=9): h=np.linspace(0,1,n)[:,None]; P=a+(b-a)*h; return float((sdf(s.W+P@s.HM,s.sh if shapes is None else shapes)-(r0+(r1-r0)*h[:,0])).min())
# ---------------------------------------------------------------- кости
BASE=dict(index=(12.5,33,2),middle=(2.5,36,4),ring=(-8,34,3),pinky=(-18,30,.5)); CUP=dict(index=0.,middle=0.,ring=0.,pinky=0.)   # прогиб ладони: пястные безымянного и мизинца при хвате наклоняются к ладони
def cup(dia):
    """чем тоньше предмет, тем сильнее ладонь складывается лодочкой"""
    k=float(np.interp(dia,(10,60,120),(1,.55,0))); CUP.update(ring=6.*k,pinky=max(0.,14.*k-4.7))      # сустав мизинца уже ниже на 4.5 мм: это 4.7° прогиба
def knuckle(n):
    b,m,a=np.array(BASE[n],float),np.array(MCP[n],float),rad(CUP[n]); v=m-b; c,s=np.cos(a),np.sin(a); return (b+np.array([v[0],v[1]*c+v[2]*s,v[2]*c-v[1]*s]))*K
def finger(n,ang,spread=0.):
    """точки суставов и оси звеньев (вдоль, тыл, ось сгиба) в осях кисти"""
    ax=nz([1,FAN[n],0]); f=np.cross([0,0,1],ax); c,s_=np.cos(rad(spread)),np.sin(rad(spread)); f,ax=f*c+ax*s_,ax*c-f*s_; d=np.array([0,0,1.]); p=[knuckle(n)]; fr=[]; a=rad(CUP[n])
    for L,g in zip(BONES[n],ang): a+=rad(g); x=np.cos(a)*f-np.sin(a)*d; o=np.sin(a)*f+np.cos(a)*d; p.append(p[-1]+x*L*K); fr.append(np.stack([x,o,np.cross(x,o)],1))
    return np.stack(p),fr
CMC_GO=np.array((-2.5,0,-4.))*1e-3                                                       # седловидный сустав: основание первой пястной огибает кисть, когда большой уходит под ладонь (~1 мм на 10°, пик около 6 мм: PMC4574857; направление - наша оценка)
def cmc(ph):
    s=np.clip((ph-15)/45,0,1); return CMC_T+CMC_GO*s*s*(3-2*s)
def thumb(q):
    """q: отведение в плоскости ладони, отведение от ладони, проворот, сгиб второго, сгиб конечного"""
    th,ph,ps,g1,g2=rad(np.asarray(q,float)); T,F,D=np.eye(3); x=np.cos(ph)*(np.cos(th)*F+np.sin(th)*T)-np.sin(ph)*D; u=-np.cos(th)*T+np.sin(th)*F; v=np.cross(x,u); v=v if v@D>0 else -v; u=np.cos(ps)*u+np.sin(ps)*v; p=[cmc(float(q[1]))]; fr=[]
    for L,g in zip(BONES['thumb'],(0,g1,g2)): x,u=np.cos(g)*x+np.sin(g)*u,np.cos(g)*u-np.sin(g)*x; p.append(p[-1]+x*L*K); fr.append(np.stack([x,-u,np.cross(x,-u)],1))
    return np.stack(p),fr
SPS=np.sign((finger('index',(0,0,0),10)[0][3]-finger('index',(0,0,0),0)[0][3])[0])   # +1: положительный spread к большому пальцу
hinge=lambda x,lo,hi:max(0,lo-x)+max(0,x-hi)
th_lo=lambda ph:-10-.1*max(ph-10,0)                                                    # чем дальше большой отведён от ладони, тем глубже он заходит поперёк неё (седловидный сустав; у MyoSuite при 35° до -46°, берём осторожнее)
def strain(q):
    """усилие большого пальца: 0 в удобной середине, растёт к пределам суставов"""
    th,ph,ps,g1,g2=q; return ((th-24+.5*max(ph-30,0))/20)**2*.6+((ph-26)/30)**2*.6+((ps-(18+.8*ph))/18)**2*.5+((g1-20)/34)**2+((g2-22)/34)**2+(hinge(th,th_lo(ph),58)**2+hinge(ph,0,62)**2+hinge(ps,5,75)**2+hinge(g1,-2,52)**2+hinge(g2,0,62)**2)*.25
def nm(f,x0s,sc,n=1500):
    best=None
    for x0 in x0s:
        x0=np.array(x0,float); r=minimize(f,x0,method='Nelder-Mead',options=dict(initial_simplex=np.vstack([x0]+[x0+np.eye(len(x0))[i]*sc[i] for i in range(len(x0))]),maxiter=n,maxfev=n,xatol=1e-3,fatol=1e-6,adaptive=True)); best=r if best is None or r.fun<best.fun else best
    return best.x,best.fun
def segdist(a,b,c,d):
    h=np.linspace(0,1,9); A=a+(b-a)*h[:,None]; B=c+(d-c)*h[:,None]; return np.linalg.norm(A[:,None]-B[None],axis=-1),h
# ---------------------------------------------------------------- хват
def clear(H,n,A,B=None,C=None,m=7):
    """зазор последнего звена, мм, сразу для всех сочетаний углов (быстро: одна матрица вместо тысяч вызовов)"""
    ax=nz([1,FAN[n],0]); f=np.cross([0,0,1],ax); d=np.array([0,0,1.]); r=RAD[n]; L=np.array(BONES[n])*K; a=rad(A)+rad(CUP[n]); X=lambda g:np.cos(g)[...,None]*f-np.sin(g)[...,None]*d
    p=knuckle(n); q=p+X(a)*L[0]; k=0
    if B is not None: a=a[:,None]+rad(B)[None]; p=q[:,None]; q=p+X(a)*L[1]; k=1
    if C is not None: a=a[...,None]+rad(C); p=q[:,:,None]; q=p+X(a)*L[2]; k=2
    h=np.linspace(0,1,m); P=p[...,None,:]+(q-p)[...,None,:]*h[:,None]; return ((sdf(H.W+P@H.HM,H.sh)-(r[k]+(r[k+1]-r[k])*h)).min(-1))*1000
def close(H,n,dia=32.,fine=True):
    """перебор всех углов пальца: твёрдое внутрь не пускаем, подушечка лежит на предмете, средняя фаланга рядом, а из таких поз берём самую похожую на томографию"""
    ref=natural(n,dia); L=LIM[n]; s=3. if fine else 7.; G=[np.arange(lo,hi+.1,s) for lo,hi in L]; best=None
    for k in range(3 if fine else 1):
        g0,g1,g2=clear(H,n,G[0]),clear(H,n,G[0],G[1]),clear(H,n,G[0],G[1],G[2]); hit=lambda q:np.minimum(q-.2,0)**2*8; far=lambda q,m:np.clip(q-.2,0,m)
        z=[((G[i]-ref[i])/CT_SD[i])**2*.8 for i in range(3)]; b,c=G[1][:,None],G[2]
        e=(hit(g0)+far(g0,12)*.08+z[0])[:,None,None]+(hit(g1)+far(g1,12)*.35+far(g1,12)**2*.04+z[1])[...,None]+hit(g2)+far(g2,14)*2.5+z[2]+np.maximum(0,.3*b-c)**2*.01+np.maximum(0,c-10-1.05*b)**2*.05   # конец не сильнее среднего: иначе крючок
        i=np.unravel_index(e.argmin(),e.shape); best=[float(G[j][i[j]]) for j in range(3)]; s/=3; G=[np.clip(best[j]+np.arange(-3,4)*s,*L[j]) for j in range(3)]
    return best
PALM_MM=[(-34, 26, -22.1), (-34, 38, -22.4), (-34, 49, -20.9), (-34, 61, -19.6), (-34, 73, -19.1), (-34, 84, -19.8), (-34, 96, -18.2), (-25, 26, -22.7), (-25, 38, -23.7), (-25, 49, -22.7), (-25, 61, -20.7), (-25, 73, -19.1), (-25, 84, -19.8), (-25, 96, -19.1), (-17, 26, -24.9), (-17, 38, -25.4), (-17, 49, -23.1), (-17, 61, -19.6), (-17, 73, -18.8), (-17, 84, -19.5), (-17, 96, -19.7), (-8, 26, -26.5), (-8, 38, -26.6), (-8, 49, -23.5), (-8, 61, -18.9), (-8, 73, -18.6), (-8, 84, -19.4), (-8, 96, -19.2), (1, 26, -27.2), (1, 38, -28.4), (1, 49, -26.0), (1, 61, -20.2), (1, 73, -18.7), (1, 84, -19.5), (1, 96, -19.6), (9, 26, -30.6), (9, 38, -33.5), (9, 49, -30.9), (9, 61, -24.6), (9, 73, -18.9), (9, 84, -19.7), (9, 96, -19.3), (18, 26, -32.6), (18, 38, -36.7), (18, 49, -36.3), (18, 61, -31.9), (18, 73, -23.3), (18, 84, -19.9), (18, 96, -20.6)]   # рельеф ладони t,f,d: подушечки и впадина, снято с вылепленной сетки
def palm():
    """подушечки под нажимом сминаются: всё, что выступает глубже 19 мм, считается сжатым до 40% (наша оценка); края ладони не давят"""
    P=np.array(PALM_MM,float); P[:,2]=np.where(P[:,2]<-19,-19+(P[:,2]+19)*np.where((P[:,0]>-5)&(P[:,1]<66),.12,.4),P[:,2]); e=1-((P[:,0]+7)/37)**2-((P[:,1]-64)/42)**2; return P[e>0]*1e-3
PALM=palm(); WEB=np.array((31,74,-20))*K   # середина перепонки между большим и указательным, толщина 8.5 мм
def seat(at,T,F,D,shapes,elbow=None,roll=26.,yaw=9.,slide=8.,web=None,flesh=3.5,reach=(),fixed=None):
    """посадка кисти: сдвиги и поворот вокруг ручки так, чтобы ладонь легла, а запястье осталось прямым"""
    T,F,D=nz(T),nz(F),nz(D); at=np.array(at,float)
    def put(x):
        R,Y=rad(x[3]),rad(x[4]); f=np.cos(R)*F+np.sin(R)*D; d=np.cos(R)*D-np.sin(R)*F; HM=np.stack([np.cos(Y)*T-np.sin(Y)*f,np.cos(Y)*f+np.sin(Y)*T,d])   # ладонь накатывается на ручку: костяшки выше запястья, тыл кисти продолжает предплечье
        return Hand(at+(T*x[0]+F*x[1]+D*x[2])/1000-np.array(MCP['middle'])*K@HM,HM,shapes)
    def cost(x):
        H=put(x); g=sdf(H.W+PALM@H.HM,shapes); kn=np.array([H.gap(knuckle(n)*[1,.6,1],knuckle(n),.0125,RAD[n][0]) for n in FN]); m=np.r_[g+flesh/1000,kn+.0015]*1000                       # мякоть ладони прижимается, костяшки нет
        c=(np.minimum(m-.2,0)**2).sum()*3+(m.min()-.2)**2*2+np.sort(np.maximum(kn*1000,0))[:3].sum()*.15+((x[3]-roll)/8)**2+((x[4]-yaw)/6)**2+(x[0]/(6 if web is None else 3))**2+((x[1]-slide)/7)**2+(max(0,x[1]-slide-9)/2)**2*(len(reach)>0)+(0 if web is None else ((H.W+WEB@H.HM-np.array(web))**2).sum()*4e4)
        for n,P_ in reach:                                                                # палец ещё должен достать до кнопки: от костяшки до неё 68-84% длины пальца
            d_=np.linalg.norm(H.W+knuckle(n)@H.HM-P_)*1000; l_=sum(BONES[n])*K*1000; c+=(max(0,d_-.84*l_)/2)**2+(max(0,.68*l_-d_)/4)**2
        if elbow is not None: c+=(max(0,bend(H,elbow)-12)/5)**2
        return c
    if fixed is not None: return put(fixed),np.array(fixed,float)                          # посадка взята с удачного хвата
    x,e=nm(cost,[(0,slide,32,roll,yaw),(0,slide-8,36,roll+8,yaw),(0,slide+6,30,roll-10,yaw)],(3,5,6,8,5)); return put(x),x
bend=lambda H,elbow:float(np.degrees(np.arccos(np.clip(-nz(np.array(elbow)-H.W)@H.HM[1],-1,1))))
WRAP=float(__import__('os').environ.get('WRAP','36'))      # на сколько мм большой уходит вверх по толстому предмету, а не строго поперёк
FREEW=4e3      # насколько строго большой держится указанного места в режиме free
def fit_thumb(H,fingers,target=None,normal=None,free=None,wrap=None,like=None):
    """большой палец: подушечка на предмете или на заданной кнопке; не проходит сквозь предмет и соседние пальцы"""
    r=RAD['thumb']; fr_=lambda q:thumb(q)[1][2][:,1]
    def parts(q):
        p,_=thumb(q); g=[H.gap(p[0]*.5+p[1]*.5,p[1],(r[0]+r[1])/2,r[1])]+[H.gap(p[i],p[i+1],r[i],r[i+1]) for i in(1,2)]; o=9.
        for n in('index','middle'):
            fp,fr=fingers[n],RAD[n]
            for i in(1,2):
                for j in(0,1,2): D,h=segdist(p[i],p[i+1],fp[j],fp[j+1]); o=min(o,(D-(r[i]+(r[i+1]-r[i])*h[:,None])-(fr[j]+(fr[j+1]-fr[j])*h[None])).min())
        return p,np.array(g)*1000,o*1000
    def off(q,p):                                                                         # на сколько градусов подушечка отвёрнута от ближайшей поверхности предмета
        w=H.W+(p[2]*.35+p[3]*.65)@H.HM; e=np.eye(3)*5e-4; gr=nz(np.array([float(sdf(w+k,H.sh)-sdf(w-k,H.sh)) for k in e])); return float(np.degrees(np.arccos(np.clip(fr_(q)@(gr@H.HM.T),-1,1))))
    def cost(q):
        p,g,o=parts(q); c=(0 if target is not None or not H.sh else (max(0,off(q,p)-40)/8)**2)+strain(q)+(np.minimum(g-.2,0)**2).sum()*(6 if target is None else 25)+min(o+1.,0)**2*4                    # мягкие ткани соседей могут сжаться на 1 мм
        if like is not None:                                                             # «палец держи как там»: углы образца, под новую толщину подгоняется только касание
            return c-strain(q)*.75+(((np.asarray(q)-like)/(8,6,10,5,9))**2).sum()+min(abs(g[2]-.2),15)**2*3
        if free is not None:                                                             # просто лежит: где именно, решает удобство; подушечка повёрнута к поверхности
            x=fr_(q); m=p[2]*.35+p[3]*.65; w=H.W+m@H.HM; e=np.eye(3)*5e-4; gr=nz(np.array([float(sdf(w+k,H.sh)-sdf(w-k,H.sh)) for k in e])); return c+min(abs(g[2]-.2),15)**2*1.5+(1-(-x@(-gr@H.HM.T)))*3+((w-np.array(free))**2).sum()*FREEW
        if wrap is not None:                                                             # обхват толстого: большой идёт поперёк, лежит двумя фалангами, средний сустав согнут и торчит углом, а не дугой
            at,T_=wrap; w=H.W+(p[2]*.4+p[3]*.6)@H.HM-at; g1_=H.gap(p[1]*.6+p[2]*.4,p[2]*.6+p[1]*.4,r[1],r[1])*1000
            return c-strain(q)*.75+min(abs(g[2]-.2),15)**2*1.5+min(abs(g1_-.2),15)**2*.6+((1000*w@T_-WRAP)/6)**2+((q[3]-24)/10)**2*.9+((q[4]-40)/14)**2*.5+((q[2]-(18+.8*q[1]))/18)**2*.6
        if target is None: return c+min(abs(g[2]-.2),15)**2*.4
        n=nz((np.array(normal)@H.HM.T)); C=(np.array(target)-H.W)@H.HM.T; v=p[3]+n*r[3]-C; a=v@n; return c+a*a*6e6+((v-n*a)**2).sum()*2.5e5     # прижать точно, вдоль поверхности можно чуть съехать
    q,_=nm(cost,[(30,30,40,20,25),(10,45,55,35,30),(50,15,30,10,15),(0,30,45,25,35)]+([(15,58,62,16,34)] if wrap is not None else [])+([tuple(like)] if like is not None else []),(9,)*5); p,g,o=parts(q); fit_thumb.off=off(q,p) if H.sh else 0.; return q,g,o
def press(H,n,target,normal,ignore=0,start=None,guess=((20,40,20),(5,60,30),(45,25,12))):
    """середина подушечки пальца n на точке target; normal = куда палец давит. ignore: столько последних форм (сам спуск) не считать помехой"""
    r=RAD[n]; C=(np.array(target,float)-H.W)@H.HM.T; N=nz(np.array(normal,float)@H.HM.T); oth=H.sh[:len(H.sh)-ignore]
    def cost(x):
        p,fr=finger(n,x[:3],x[3]); m=p[2]*.45+p[3]*.55; rr=r[2]*.45+r[3]*.55; g=np.array([H.gap(p[i],p[i+1],r[i],r[i+1],oth) for i in range(3)])*1000
        return ((m+N*rr-C)**2).sum()*4e6+(np.minimum(g-.2,0)**2).sum()*6+((x[2]-.55*x[1])/25)**2*.3+(x[3]/10)**2*.4+(sum(hinge(x[i],*LIM[n][i])**2 for i in range(3))+hinge(x[3],*((-side_limit(n,x[0])[1],side_limit(n,x[0])[0]) if SPS>0 else (-side_limit(n,x[0])[0],side_limit(n,x[0])[1])))**2)*.3+(1-max(0,-fr[2][:,1]@N))*2
    x,_=nm(cost,[(*g,0) for g in guess] if start is None else [start],(8,8,8,4)); p,_=finger(n,x[:3],x[3]); m=p[2]*.45+p[3]*.55; miss=np.linalg.norm(m+N*(r[2]*.45+r[3]*.55)-C)*1000; return x,float(miss),min(H.gap(p[i],p[i+1],r[i],r[i+1],oth) for i in range(3))*1000
def two_bone(A,C,l1,l2,hint):
    d=C-A; L=np.clip(np.linalg.norm(d),abs(l1-l2)+.001,l1+l2-.0006); d=nz(d); x=(l1*l1-l2*l2+L*L)/(2*L); pole=hint-A; pole=pole-d*(pole@d); return A+d*x+nz(pole)*np.sqrt(max(l1*l1-x*x,0))
# ---------------------------------------------------------------- всё вместе
def solve(cfg):
    """cfg: side, shapes, at (точка на оси ручки под средним пальцем), T, F, D, shoulder, elbow_hint; по желанию roll, yaw, press={палец:{path:[[точка,направление],..],ignore}}, thumb={target,normal}, solid=сколько первых форм держит ладонь"""
    T,F,D=nz(cfg['T']),nz(cfg['F']),nz(cfg['D']); s=np.cross(T,F)@D; assert (s>0)==(cfg['side']=='L'),'оси кисти от другой руки: проверь T, F, D'
    sh=cfg['shapes']; body=sh[:cfg.get('solid',len(sh))]; dia=cfg.get('grip_mm') or thickness(body[0]); cup(dia if cfg.get('cup',1) else 999); S=np.array(cfg['shoulder'],float); hint=np.array(cfg['elbow_hint'],float); E=None
    aims=()
    def tries(E,only=None):
        """несколько посадок (глубже или мельче в ладони, с доворотом): берём ту, где пальцы согнуты как на томографе, а запястье прямее"""
        best=None
        for sl in np.atleast_1d(cfg.get('slide',(2,7,12) if not 55<dia<90 else (4,))):
            for yw in np.atleast_1d(cfg.get('yaw',(6,14) if not 55<dia<90 else (24,))):
                for fl in np.atleast_1d(cfg.get('flesh',(1.5,3.5) if not 55<dia<90 else (1.5,))):
                    if only is not None and (sl,yw,fl)!=only: continue
                    H,x=seat(cfg['at'],T,F,D,body,E,cfg.get('roll',26),yw,sl,cfg.get('web'),fl,aims); z=[((np.array(close(Hand(H.W,H.HM,sh),n,dia=dia,fine=False))-natural(n,dia))/CT_SD) for n in FN if n not in cfg.get('press',{})]
                    e=np.mean([(v**2).mean()+.35*np.abs(v).max()**2 for v in z])+(max(0,bend(H,E)-16)/5)**2+.02*max(0,H.gap(knuckle('middle')*[1,.6,1],knuckle('middle'),.0125,RAD['middle'][0],body)*1000-6)**2+.3*max(0,sdf(H.W+PALM@H.HM,body).min()*1000)**2
                    for n,_ in aims:                                                       # посадка, с которой палец не достаёт до кнопки, не годится
                        for C_,N_ in (cfg['press'][n]['path'][0],cfg['press'][n]['path'][-1]): _,m_,g_=press(Hand(H.W,H.HM,sh),n,C_,N_,cfg['press'][n].get('ignore',0)); e+=(max(0,m_-.3)*2)**2+(max(0,-g_-.2)*2)**2
                    if best is None or e<best[0]: best=(e,H,x,(sl,yw,fl))
        return best[1:]
    H,x=seat(cfg['at'],T,F,D,body,None,cfg.get('roll',26),fixed=cfg.get('seat')); E=two_bone(S,H.W,UPPER,FORE,hint)
    pick=None
    for _ in range(0 if cfg.get('seat') else 3): H,x,pick=tries(E,pick); E=two_bone(S,H.W,UPPER,FORE,hint)
    def off(H,E): v=nz(E-H.W)@H.HM.T; return abs(np.degrees(np.arctan2(v[2],-v[1])))>20 or abs(np.degrees(np.arctan2(v[0],-v[1])))>25
    def missed(H):
        for n,pr in cfg.get('press',{}).items():
            for C_,N_ in (pr['path'][0],pr['path'][-1]):
                _,m_,g_=press(Hand(H.W,H.HM,sh),n,C_,N_,pr.get('ignore',0))
                if m_>1 or g_<-.5: return True
        return False
    def swing(H):
        ax=nz(H.W-S); v=hint-S; v=v-ax*(v@ax); c=[]
        for g_ in range(-60,61,10): a_=rad(g_); e_=two_bone(S,H.W,UPPER,FORE,S+v*np.cos(a_)+np.cross(ax,v)*np.sin(a_)); c.append((max(0,bend(H,e_)-10)+(.12 if not cfg.get('splay') else .9)*abs(g_),g_,e_))      # splay: локти нарочно разведены (руль, велосипед), к телу их не прижимаем
        return min(c,key=lambda z:z[0])[1:]
    swung=0
    if cfg.get('seat'): swung,E=swing(H)                                                  # «держи как там»: кисть на месте, под новое плечо подбирается только локоть
    elif cfg.get('auto',1) and (off(H,E) or missed(H)):                                      # не вышло с первого раза: кисть садится с оглядкой на кнопку, локоть сам ищет место, где запястье прямее
        if missed(H): aims=[(n,np.array(pr['path'][0][0],float)-nz(pr['path'][0][1])*RAD[n][2]) for n,pr in cfg['press'].items()]
        pick=None
        for _ in range(3): swung,E=swing(H); H,x,pick=tries(E,pick)
        swung,E=swing(H)
    H=Hand(H.W,H.HM,sh); ang,pt,fr,warn={}, {}, {}, []; keys={}
    for n in FN:
        pr=cfg.get('press',{}).get(n)
        if pr:
            q=None; keys[n]=[]
            for k,(C,N) in enumerate(pr['path']):
                q,miss,g=press(H,n,C,N,pr.get('ignore',0),q); P,Fr=finger(n,q[:3],q[3]); keys[n].append(dict(ang=np.round(q,2).tolist(),points=(H.W+P@H.HM).tolist(),frames=[m.tolist() for m in Fr],miss_mm=round(miss,2),gap_mm=round(g,2)))
                if miss>1: warn.append(f'{n}: фаза {k}, подушечка мимо на {miss:.1f} мм')
                if g<-.5: warn.append(f'{n}: фаза {k}, внутри предмета на {-g:.1f} мм')
            a=keys[n][0]['ang']; ang[n]=a; pt[n],fr[n]=finger(n,a[:3],a[3])
        else:
            ang[n]=close(H,n,dia=dia); m=FN[FN.index(n)-1]
            if n!='index' and m not in keys and float(clear(H,n,*[np.array([v]) for v in ang[n]]).min())>4: ang[n]=[float(np.clip(v,*l)) for v,l in zip(ang[m],LIM[n])]; warn.append(f'{n} до предмета не достаёт: согнут как соседний')
            pt[n],fr[n]=finger(n,ang[n])
    t=dict(cfg.get('thumb',{}))
    if not t and (45 if body[0]['type']=='sphere' else 52)<dia<90: t['wrap']=(np.array(cfg['at'],float),T)      # толстое, но обхватное: большой обнимает с другой стороны
    q,g,o=fit_thumb(H,pt,t.get('target'),t.get('normal'),t.get('free'),t.get('wrap'),t.get('like')); ang['thumb']=np.round(q,1).tolist(); pt['thumb'],fr['thumb']=thumb(q)
    gaps={n:[round(H.gap(pt[n][i],pt[n][i+1],RAD[n][i],RAD[n][i+1],sh[:len(sh)-cfg.get('press',{}).get(n,{}).get('ignore',0)] if n in keys else None)*1000,1) for i in range(3)] for n in ALL}; wb=bend(H,E); reach=np.linalg.norm(H.W-S)/(UPPER+FORE); pg=float(sdf(H.W+PALM@H.HM,body).min()*1000)
    e_=nz(E-H.W)@H.HM.T; side_=float(np.degrees(np.arctan2(e_[0],-e_[1]))); flex=float(np.degrees(np.arctan2(e_[2],-e_[1])))
    if abs(flex)>20 or not -25<side_<25: warn.append(f'запястье: вверх-вниз {flex:.0f}°, вбок {side_:.0f}°: сдвинь плечо, локоть, roll или yaw')
    if reach>.97: warn.append(f'рука вытянута в струну ({reach:.2f}): плечо ближе')
    hang=[n for n in FN if n not in keys and max(gaps[n][:2])>14 and dia<45]                # держит одним кончиком: кисть съехала ради кнопки
    if len(hang)>1: warn.append('кисть съехала с ручки, держат одни кончики: придвинь кнопку или сдвинь at')
    if not t.get('target') and fit_thumb.off>45: warn.append(f'подушечка большого отвёрнута от предмета на {fit_thumb.off:.0f}°: поверни кисть вокруг предмета или смени образец')
    if o<-2: warn.append(f'большой палец в соседнем на {-o:.1f} мм')
    if strain(q)>4: warn.append(f'большому пальцу неудобно (усилие {strain(q):.1f}): двигай кнопку, а не палец')
    for n in ALL:
        if min(gaps[n])<-.5: warn.append(f'{n} внутри предмета на {-min(gaps[n]):.1f} мм')
    if not -.5-cfg.get('flesh',3.5)<pg<3: warn.append(f'ладонь от предмета на {pg:.1f} мм')
    return dict(cup={n:round(v,1) for n,v in CUP.items()},side=cfg['side'],W=H.W.tolist(),HM=H.HM.tolist(),elbow=E.tolist(),shoulder=S.tolist(),angles={k:np.round(v,1).tolist() for k,v in ang.items()},points={k:(H.W+v@H.HM).tolist() for k,v in pt.items()},frames={k:[m.tolist() for m in v] for k,v in fr.items()},local={k:v.tolist() for k,v in pt.items()},keys=keys,shapes=sh,deco=cfg.get('deco',[]),moving=max([v.get('ignore',0) for v in cfg.get('press',{}).values()] or [0]),
        report=dict(from_ct={n:np.round((np.array(ang[n][:3])-natural(n,dia))/CT_SD,1).tolist() for n in FN if n not in keys},gaps_mm=gaps,palm_mm=round(pg,1),wrist_deg=round(wb,1),wrist_flex_side=[round(flex),round(side_)],elbow_deg=round(180-float(np.degrees(np.arccos(nz(E-S)@nz(H.W-E)))),0),reach=round(float(reach),2),thumb_effort=round(float(strain(q)),2),thumb_to_fingers_mm=round(float(o),1),seat=np.round(x,1).tolist(),elbow_swung=int(swung)),warn=warn)
def snug(J,gun,other,target,elbow=(-.25,-.29,-.075),turn=1.,bend_max=38.,flesh=3.):
    """прижать ладонь второй руки к рукояти и пальцам первой: solve() касается одной точкой, основание ладони может отставать на 3-5 см. gun, other: формы предмета и первой руки; потом пальцы и большой ложатся заново"""
    from scipy.optimize import least_squares
    CUP.update(J['cup']); W0,M0=np.array(J['W']),np.array(J['HM']); S=np.array(J['shoulder'])+[0,-.05,0]; sh=gun+other; P=np.array(PALM_MM)/1000; w_=np.where(P[:,1]<.08,1.,.5); w_=w_*np.where(P[:,0]>-.02,1.3,.6)            # важнее сторона большого и основание
    def rv_(v): t=np.linalg.norm(v); k=v/max(t,1e-9); K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
    kn=[(knuckle(n)*[1,.6,1],knuckle(n),.0125,RAD[n][0]) for n in FN]
    tp=np.array(J['local']['thumb']); r_=RAD['thumb']; T_=np.array(target)                          # большой едет вместе с кистью в своей удобной позе: он не должен войти в предмет, а кончик остаётся на рамке
    def put(x): return Hand(W0+x[:3]/1000,M0@rv_(np.radians(x[3:6])).T,sh)
    def res(x):
        H=put(x); d=sdf(H.W+P@H.HM,sh)*1000; E=two_bone(S,H.W,UPPER,FORE,np.array(elbow)); g=np.array([H.gap(*k) for k in kn])*1000
        return np.r_[w_*np.sqrt(np.maximum(d,0)+.1)*.35,np.minimum(d+flesh,0)*2.,np.minimum(g+1.5,0)*2.,x[:3]/25,x[3:6]/30/turn,max(0,bend(H,E)-bend_max)/3,np.minimum([H.gap(tp[i],tp[i+1],r_[i],r_[i+1])*1000 for i in range(3)],0)*.7,(H.W+tp[3]@H.HM-T_)*1000/[5,12,2.5],(H.HM[1][2]+.55)/.10,max(0,H.HM[1][0]-.42)/.06]
    best=min((least_squares(lambda z:res(z*np.array([5,5,5,8,8,8])),np.array(s_,float)/[5,5,5,8,8,8],diff_step=1e-2,max_nfev=60) for s_ in((0,0,0,0,0,0),(0,0,0,0,0,25),(0,0,0,0,0,-25))),key=lambda r:r.cost); x=best.x*np.array([5,5,5,8,8,8]); H=put(x)
    o=dict(J); ang={n:close(H,n,dia=62.) for n in FN}; pt={n:finger(n,ang[n]) for n in FN}; tip=H.W+tp[3]@H.HM; tip[2]=T_[2]; global FREEW; k_=FREEW; FREEW=2.5e5; q,g,_=fit_thumb(H,{n:v[0] for n,v in pt.items()},free=tip); FREEW=k_; pt['thumb']=thumb(q); ang['thumb']=q; E=two_bone(S,H.W,UPPER,FORE,np.array(elbow)); d=sdf(H.W+P@H.HM,sh)*1000; d0=sdf(W0+P@M0,sh)*1000
    gaps={n:[round(H.gap(p[0][i],p[0][i+1],RAD[n][i],RAD[n][i+1])*1000,1) for i in range(3)] for n,p in pt.items()}
    o.update(W=H.W.tolist(),HM=H.HM.tolist(),elbow=E.tolist(),angles={n:np.round(v,1).tolist() for n,v in ang.items()},points={n:(H.W+p@H.HM).tolist() for n,(p,_) in pt.items()},local={n:p.tolist() for n,(p,_) in pt.items()},frames={n:[m.tolist() for m in f] for n,(_,f) in pt.items()},keys={},warn=[],report=dict(move=np.round(x,1).tolist(),palm_was=round(float(d0.mean()),1),palm_now=round(float(d.mean()),1),heel_was=round(float(d0[P[:,1]<.05].mean()),1),heel_now=round(float(d[P[:,1]<.05].mean()),1),deep=round(float(d.min()),1),bend=round(float(bend(H,E)),1),thumb_effort=round(float(strain(q)),2),gaps_mm=gaps)); return o
def as_shapes(J,skip=()):
    """уже посаженная рука как препятствие для второй: фаланги, пястные и большой палец капсулами; на снимке не рисуются (hide)"""
    o=[]; W=np.array(J['W'])
    for n in ALL:
        if n in skip: continue
        p,r=J['points'][n],RAD[n]; o+=[dict(type='capsule',a=p[i],b=p[i+1],r=(r[i]+r[i+1])/2,hide=1) for i in range(3)]
        if n!='thumb': o.append(dict(type='capsule',a=(W*.65+np.array(p[0])*.35).tolist(),b=p[0],r=.0125,hide=1))
    return o
# ---------------------------------------------------------------- тест Капанджи: куда достаёт кончик большого пальца (врачебная проверка, 10 точек)
def kapandji(k,side='R'):
    """1-2 бок указательного, 3-6 кончики пальцев, 7-9 складки мизинца, 10 дальняя складка ладони. Возвращает позу и промах, мм"""
    tip={3:'index',4:'middle',5:'ring',6:'pinky'}.get(k,'index' if k<3 else 'pinky'); cup(40 if k<5 else 10); CUP.update(ring=9.,pinky=22.) if k>5 else None; rest={n:[14+4*i,20+3*i,10.] for i,n in enumerate(FN)}
    def pose(x):
        A={n:list(v) for n,v in rest.items()}; A[tip]=list(x[5:8]); return A
    T,F,D=np.eye(3)
    def aim(P,Fr):
        """точка на коже и наружная нормаль, куда должна лечь подушечка"""
        r=RAD[tip]
        if k in(1,2): i=k-1; m=(P[i]+P[i+1])/2; o=-Fr[i][:,2]; o=o if o[0]>0 else -o; return m+o*r[i+1],o
        if k<7: m=P[2]*.35+P[3]*.65; o=-Fr[2][:,1]; return m+o*(r[2]*.35+r[3]*.65),o
        if k<10: i={7:2,8:1,9:0}[k]; o=nz(-Fr[i][:,1]-(Fr[i-1][:,1] if i else D)); return P[i]+o*r[i],o
        return np.array([-26,76,-20])*K,-D
    REF={1:(14,20,10),2:(30,35,18),3:(45,55,25),4:(50,55,28),5:(52,60,30),6:(45,55,18),7:(55,65,35),8:(62,70,40),9:(25,35,18),10:(12,20,10)}
    def cost(x):
        q=x[:5]; tp,tf=thumb(q); A=pose(x); r=RAD['thumb']; P,Fr=finger(tip,A[tip]); C,o=aim(P,Fr); m=tp[2]*.3+tp[3]*.7; rr=r[2]*.3+r[3]*.7; c=((m+(-tf[2][:,1])*rr-C)**2).sum()*4e6+strain(q)*.7+sum(hinge(q[i],*l)**2 for i,l in enumerate(((th_lo(q[1]),58),(0,55),(5,75),(-2,58),(0,70))))*.3+(1+(-tf[2][:,1])@o)*(1.5 if k>2 else .4)+(((np.array(A[tip])-REF[k])/16)**2).sum()*(2. if k==6 else .35)
        for n in FN:
            fp=finger(n,A[n])[0]; fr=RAD[n]
            for i in(1,2):
                for j in range(3): dd,h=segdist(tp[i],tp[i+1],fp[j],fp[j+1]); c+=min(0,(dd-(r[i]+(r[i+1]-r[i])*h[:,None])-(fr[j]+(fr[j+1]-fr[j])*h[None])).min()*1000+1.5)**2*.8
        for i in(1,2):                                                                    # не сквозь ладонь
            for u in(.3,.65,1.): v=tp[i]+(tp[i+1]-tp[i])*u; c+=max(0,(v[2]+r[i])*1000+(16 if -40e-3<v[0]<24e-3 and v[1]<.1 else -99))**2*.3
        a=A[tip]; return c+sum(hinge(a[i],*LIM[tip][i])**2 for i in range(3))*.3+((a[2]-.6*a[1])/14)**2*.4+((a[0]-35)/40)**2*.3
    st=[(22-5*max(0,k-3),40,50,20,25,*REF[k]),(5-3*max(0,k-3),48,60,35,20,*REF[k]),(-8,30,55,45,45,*REF[k]),(-25,50,70,35,20,*REF[k]),(-12,38,46,48,20,min(80,REF[k][0]+18),REF[k][1],REF[k][2])]; best=None
    for a in st:
        x,e=nm(cost,[a],(9,)*8,700); x,e=nm(cost,[x],(6,)*8,700)
        if best is None or e<best[1]: best=(x,e)
    x,_=nm(cost,[best[0]],(4,)*8,900); A=pose(x); s=1 if side=='L' else -1; HM=np.array([[s*1.,0,0],[0,1,0],[0,0,1]])@np.array([[1,0,0],[0,1,0],[0,0,1.]]); W=np.zeros(3)
    pt={n:finger(n,A[n])[0] for n in FN}; fr={n:finger(n,A[n])[1] for n in FN}; pt['thumb'],fr['thumb']=thumb(x[:5]); C,o=aim(pt[tip],fr[tip]); r=RAD['thumb']; m=pt['thumb'][2]*.3+pt['thumb'][3]*.7-fr['thumb'][2][:,1]*(r[2]*.3+r[3]*.7); A['thumb']=x[:5]
    return dict(cup=dict(CUP),side=side,W=W.tolist(),HM=HM.tolist(),elbow=[0,-FORE,0],shoulder=[0,-FORE-UPPER+.001,0],angles={a:np.round(b,1).tolist() for a,b in A.items()},points={a:(b@HM).tolist() for a,b in pt.items()},frames={a:[m_.tolist() for m_ in b] for a,b in fr.items()},shapes=[],keys={},warn=[],miss=float(np.linalg.norm(m-C)*1000),report=dict(from_ct={},thumb_effort=round(float(strain(x[:5])),2)))
# ---------------------------------------------------------------- примеры: мир x вправо, y вперёд, z вверх
def demo(k,other=None):
    if k=='bar': return dict(side='R',shapes=[dict(type='capsule',a=[-.02,0,0],b=[.13,0,0],r=.0158)],at=[.045,0,0],T=[-1,0,0],F=[0,1,0],D=[0,0,1],shoulder=[-.10,-.50,.16],elbow_hint=[.35,-.30,.02])
    if k in('wheel','wheel_r'):                                                          # «девять и три», обод 370 мм, наклон 25°: пятка ладони со стороны водителя, костяшки снаружи, большой палец вдоль обода
        m=-1 if k=='wheel' else 1; n=np.array([0,-np.cos(rad(25)),np.sin(rad(25))]); up=np.array([0,np.sin(rad(25)),np.cos(rad(25))]); R,r=.185,.0155; o=np.array([m,0,0.]); a=rad(21); s=nz(n*.9-o*.45); c=(o*np.cos(a)+up*np.sin(a))*R
        hub=lambda d:dict(type='capsule',a=(d*.05-n*.02).tolist(),b=(d*.178-n*.004).tolist(),r=.011)
        return dict(side='L' if m<0 else 'R',shapes=[dict(type='torus',c=[0,0,0],n=n.tolist(),R=R,r=r)],deco=[dict(type='capsule',a=(-n*.045).tolist(),b=(-n*.008).tolist(),r=.062),hub(nz(o-up*.62)),hub(nz(-o-up*.62))],at=(o*R).tolist(),T=up.tolist(),F=(-n).tolist(),D=o.tolist(),
            shoulder=[m*.19,-.50,.17],elbow_hint=[m*.48,-.29,-.29],splay=1,roll=26,thumb=dict(free=(c+s*(r+.008)).tolist()))
    if k=='pistol':                                                                      # размеры сняты с фото компактного пистолета: рукоять 30x49, наклон 18°, затвор 186x25; средний палец сразу под скобой
        u=np.array([0,np.sin(rad(18)),np.cos(rad(18))]); f=np.array([0,np.cos(rad(18)),-np.sin(rad(18))]); X=[1,0,0]; Y=[0,1,0]; Z=[0,0,1]
        return dict(side='R',solid=4,shapes=[dict(type='box',c=(u*-.012).tolist(),axes=[X,f.tolist(),u.tolist()],half=[.015,.0245,.056],round=.011),dict(type='box',c=[0,.048,.0505],axes=[X,Y,Z],half=[.011,.070,.0105],round=.003),dict(type='box',c=[0,.053,.0735],axes=[X,Y,Z],half=[.0127,.093,.0125],round=.004),dict(type='capsule',a=[0,-.012,.046],b=[0,-.034,.052],r=.0055),
            dict(type='capsule',a=[0,.026,.0165],b=[0,.078,.0165],r=.0032),dict(type='capsule',a=[0,.078,.0165],b=[0,.086,.040],r=.0032),dict(type='capsule',a=[0,.049,.043],b=[0,.052,.022],r=.0032)],
            at=(u*-.003).tolist(),T=u.tolist(),F=f.tolist(),D=X,shoulder=[.12,-.60,.0],elbow_hint=[.13,-.32,-.45],roll=14,yaw=22,slide=4,web=[.002,-.0235,.026],flesh=3,thumb=dict(free=[-.0195,.036,.052]),
            press=dict(index=dict(ignore=1,path=[[[0,.0545-.0025*i,.031],[0,-1,0]] for i in range(3)])))
    if k=='pistol2_r': C=demo('pistol'); C['thumb']=dict(free=[-.024,.026,.066]); return C             # двумя руками: правый большой выше, под ним место для левой
    if k=='pistol2_l':                                                                   # поддерживающая левая: пальцы поверх пальцев правой, указательный под скобой, большой вперёд вдоль рамки
        R=other or solve(demo('pistol2_r')); a=rad(TILT); F=[.10,np.cos(a),-np.sin(a)]; D=nz(np.cross([0,np.sin(a),np.cos(a)],F)); T=np.cross(F,D)
        return dict(side='L',shapes=R['shapes']+as_shapes(R),grip_mm=62,at=[-.004,.022,-.030],T=T.tolist(),F=F,D=D.tolist(),shoulder=[-.16,-.52,.0],elbow_hint=[-.36,-.25,-.38],roll=14,yaw=0,slide=0,flesh=2.5,thumb=dict(free=[-.0200,.078,.045]))
    d=nz([0,-.35,.94])                                                                   # ---- ниже предметы для примерки
    if k in('rod10','rod60','rod120'):                                                   # те же цилиндры, что клали в томограф
        R=int(k[3:])/2000; return dict(side='R',shapes=[dict(type='capsule',a=[-.10,0,0],b=[.12,0,0],r=R)],at=[.02,0,0],T=[-1,0,0],F=[0,1,0],D=[0,0,1],shoulder=[-.05,-.50,.18],elbow_hint=[.35,-.30,.02])
    if k=='hammer':                                                                      # молоток вертикально, боёк сверху
        return dict(side='R',shapes=[dict(type='capsule',a=[0,0,-.10],b=[0,0,.20],r=.0155)],deco=[dict(type='capsule',a=[0,-.045,.215],b=[0,.06,.215],r=.017)],at=[0,0,0],T=[0,0,1],F=[-.35,.94,0],D=[.94,.35,0],shoulder=[.16,-.50,.16],elbow_hint=[.30,-.30,-.40])
    if k=='mug':                                                                         # большая кружка: четыре пальца в ручке, большой сверху
        return dict(side='R',solid=3,shapes=[dict(type='capsule',a=[0,0,-.058],b=[0,0,.050],r=.0075),dict(type='capsule',a=[0,0,.050],b=[-.055,.027,.056],r=.0075),dict(type='capsule',a=[0,0,-.058],b=[-.055,.027,-.062],r=.0075),dict(type='capsule',a=[-.087,.043,-.040],b=[-.087,.043,.035],r=.046)],
            at=[0,0,0],T=[0,0,1],F=[-.45,.89,0],D=[.89,.45,0],shoulder=[.18,-.48,.18],elbow_hint=[.32,-.30,-.40],thumb=dict(free=[-.006,-.002,.070]))
    if k=='door':                                                                        # нажимная дверная ручка
        return dict(side='R',shapes=[dict(type='capsule',a=[-.055,0,0],b=[.065,0,0],r=.0105)],deco=[dict(type='capsule',a=[-.055,0,0],b=[-.055,.055,0],r=.0105)],at=[.008,0,0],T=[-1,0,0],F=[0,.94,-.34],D=[0,.34,.94],shoulder=[.05,-.52,.26],elbow_hint=[.32,-.30,-.10])
    if k=='gear':                                                                        # рычаг коробки: шар в ладони
        return dict(side='R',shapes=[dict(type='sphere',c=[0,0,0],r=.024)],deco=[dict(type='capsule',a=[0,.012,-.16],b=[0,0,0],r=.007)],at=[0,0,0],T=[-.94,.2,-.28],F=[.2,.94,-.28],D=np.cross([.2,.94,-.28],[-.94,.2,-.28]).tolist(),shoulder=[.02,-.50,.30],elbow_hint=[.32,-.28,-.05])
    if k=='bottle':                                                                      # бутылка 66 мм
        return dict(side='R',shapes=[dict(type='capsule',a=[0,0,-.07],b=[0,0,.05],r=.033)],deco=[dict(type='capsule',a=[0,0,.07],b=[0,0,.135],r=.013)],at=[0,0,0],T=[0,0,1],F=[-.35,.94,0],D=[.94,.35,0],shoulder=[.18,-.52,.18],elbow_hint=[.32,-.30,-.40])
    if k=='pistol_ready':                                                                # палец вытянут вдоль рамки, не на спуске
        C=demo('pistol'); C['press']=dict(index=dict(ignore=0,path=[[[.0112,.078,.043],[-1,0,0]]])); return C
TILT=28.
if __name__=='__main__' and sys.argv[1].startswith('kap'):
    r=kapandji(int(sys.argv[1][3:])); print('КАПАНДЖИ',sys.argv[1][3:],'мимо %.1f мм'%r['miss'],'усилие',r['report']['thumb_effort'],r['angles']['thumb']); json.dump(r,open(sys.argv[2],'w'))
elif __name__=='__main__':
    r=solve(demo(sys.argv[1],json.load(open(sys.argv[3])) if len(sys.argv)>3 else None)); print('углы',r['angles']); [print(' ',k,v) for k,v in r['report'].items()]; [print('  фаза',n,i,x['ang'],'мимо',x['miss_mm'],'зазор',x['gap_mm']) for n,v in r['keys'].items() for i,x in enumerate(v)]; print('ЗАМЕЧАНИЯ:',r['warn'] or 'нет')
    if len(sys.argv)>2: json.dump(r,open(sys.argv[2],'w'))
