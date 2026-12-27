"""Показ руки изнутри и в движении: кости и мышцы из расчёта, схема, не медицинский снимок.
blender -b --python show_inside.py -- поза.json папка режим [кадры.json] ; режимы: glove, xray, muscle, cut"""
import sys,os
a=sys.argv[sys.argv.index('--')+1:]; MODE=a[2]; FR=a[3] if len(a)>3 else None; SEC=os.environ.get('SECOND2'); sys.argv=sys.argv[:sys.argv.index('--')+1]+[a[0],a[1],'0']; here=os.path.dirname(os.path.abspath(__file__)); __file__=os.path.join(here,'build_rig.py'); exec(compile(open(__file__).read(),__file__,'exec'))
from mathutils import Vector as V
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=int(os.environ.get('SAMP','14')); s.cycles.use_denoising=True; s.cycles.transparent_max_bounces=24; s.render.resolution_x,s.render.resolution_y=[int(x) for x in os.environ.get('RES','640x520').split('x')]; s.view_settings.view_transform='Standard'
wd=D.worlds.new('w2'); s.world=wd; wd.use_nodes=True; bg=next(q for q in wd.node_tree.nodes if q.type=='BACKGROUND'); X=MODE=='xray'; bg.inputs[0].default_value=(.004,.008,.014,1) if X else (.035,.035,.04,1); bg.inputs[1].default_value=1 if X else 1.6
def glow(n,c,edge,base,tr):
    """рентген: края ярче середины, как у настоящей кости, где стенка идёт вдоль луча"""
    m=D.materials.new(n); m.use_nodes=True; t=m.node_tree; [t.nodes.remove(q) for q in list(t.nodes)]; N=t.nodes.new; o=N('ShaderNodeOutputMaterial'); mx=N('ShaderNodeAddShader'); e=N('ShaderNodeEmission'); p=N('ShaderNodeBsdfTransparent'); lw=N('ShaderNodeLayerWeight'); r=N('ShaderNodeMapRange'); lw.inputs[0].default_value=.35; r.inputs[3].default_value=base; r.inputs[4].default_value=edge; e.inputs[0].default_value=(*c,1); p.inputs[0].default_value=(tr,tr,tr,1); t.links.new(lw.outputs['Facing'],r.inputs[0]); t.links.new(r.outputs[0],e.inputs[1]); t.links.new(e.outputs[0],mx.inputs[0]); t.links.new(p.outputs[0],mx.inputs[1]); t.links.new(mx.outputs[0],o.inputs[0]); return m
def clear_mat(n,c,al): m=mat(n,c,.6); next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Alpha'].default_value=al; return m
BONE=glow('xb',(.62,.82,1.),.55,.20,.80) if X else mat('bone2',(.80,.72,.55),.5); MUSC=mat('musc',(.50,.05,.045),.45); FLESH=mat('flesh',(.75,.32,.25),.7); SKINX=glow('xs',(.20,.42,.75),.16,.012,.97)
def lathe(p,q,prof,m,name='in'):
    p,q=np.array(p,float),np.array(q,float); x=q-p; L=np.linalg.norm(x); x/=L; u=np.cross(x,[.3,.5,.8]); u/=np.linalg.norm(u); v=np.cross(x,u); n=20; ts=[t for t,_ in prof]; vs=[(p+x*L*t+(u*np.cos(k/n*math.tau)+v*np.sin(k/n*math.tau))*r).tolist() for t,r in prof for k in range(n)]; f=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(prof)-1) for k in range(n)]+[tuple(range(n))[::-1],tuple((len(prof)-1)*n+k for k in range(n))]
    me=D.meshes.new(name); me.from_pydata(vs,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); me.materials.append(m); o=D.objects.new(name,me); COL.objects.link(o); return o
def bone_prof(rb,rs,rh): return [(0.0,rb*.45),(.03,rb*.85),(.09,rb),(.20,(rb+rs)/2),(.35,rs),(.6,rs),(.78,(rs+rh)/2),(.90,rh),(.97,rh*.85),(1.,rh*.4)]
def insides():
    [D.objects.remove(o) for o in list(D.objects) if o.name.startswith('in')]; lo=lambda *p:(W+np.array(p)/1000@HM); P=J['points']; o=[]
    B0=dict(index=(12.5,34,2),middle=(2.5,37,3.5),ring=(-8,35,2.5),pinky=(-18,31,0))
    for n in FNG:
        p=[np.array(x) for x in P[n]]; k=1. if n!='pinky' else .85
        for i in range(3):
            g=.0011; x=nz(p[i+1]-p[i]); e=p[i+1]-x*(g if i<2 else .0045); b=p[i]+x*g
            r=((.0066,.0043,.0062) if i==0 else (.0062,.0040,.0050) if i==1 else (.0055,.0033,.0042)) if n=='thumb' else ((.0062,.0038,.0050) if i==0 else (.0052,.0031,.0041) if i==1 else (.0043,.0023,.0030)); o.append(lathe(b,e,bone_prof(*[q*k for q in r]),BONE))
        if n!='thumb': b=lo(*B0[n]); x=nz(p[0]-b); o.append(lathe(b,p[0]-x*.001,bone_prof(.0062*k,.0038*k,.0068*k),BONE))
    for c,r in(((13,12,-3),(6,8,5.5)),((-1,13,1),(6.5,6,6)),((-12,12,0),(6,6.5,5.5)),((-17,14,-7),(4,4.5,4)),((19,19,-7),(5.5,6,5.5)),((11,25,0),(4.8,5,5)),((1,26,1),(6,8,6)),((-12,23,-1),(6.5,6,6))):
        q=D.meshes.new('in'); b_=bmesh.new(); bmesh.ops.create_uvsphere(b_,u_segments=16,v_segments=10,radius=1); [setattr(v,'co',V((W+(np.array(c)+np.array(v.co)*np.array(r))/1000@HM).tolist())) for v in b_.verts]; b_.to_mesh(q); q.polygons.foreach_set('use_smooth',[True]*len(q.polygons)); q.materials.append(BONE); w_=D.objects.new('in',q); COL.objects.link(w_); o.append(w_)
    El=np.array(J['elbow']); ax=nz(El-W); t_=nz(HM[0]-ax*(HM[0]@ax))
    o.append(lathe(W+ax*.004+t_*.009,El+t_*.012,[(0,.006),(.02,.0125),(.07,.011),(.16,.0068),(.5,.0064),(.9,.0075),(1,.009)],BONE)); o.append(lathe(W+ax*.007-t_*.016,El-t_*.012,[(0,.004),(.02,.0072),(.06,.0065),(.15,.0050),(.5,.0055),(.9,.0085),(1,.010)],BONE))
    if MODE in('muscle','cut'):
        for i in range(0,len(MUS),2):
            (p,m,r0,r1),(_,q,_,r2)=MUS[i],MUS[i+1]; r0,r1,r2=[z*(.62 if i==4 else .86) for z in(r0,r1,r2)]; pts=[(1-t)**2*p+2*t*(1-t)*(2*m-(p+q)/2)+t*t*q for t in np.linspace(0,1,15)]; n=18; vs=[]; 
            for j,t in enumerate(np.linspace(0,1,15)):
                x=nz(pts[min(j+1,14)]-pts[max(j-1,0)]); u=nz(np.cross(x,[.3,.5,.8])); v=np.cross(x,u); r=(np.interp(t,(0,.08,.5,.92,1),(r0*.25,r0*.6,r1*.93,r2*.6,r2*.25)))*(.5+.5*np.sin(np.pi*np.clip(t,.12,.88))); vs+=[(pts[j]+(u*np.cos(k/n*math.tau)+v*np.sin(k/n*math.tau))*r).tolist() for k in range(n)]
            f=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(14) for k in range(n)]+[tuple(range(n))[::-1],tuple(14*n+k for k in range(n))]; q_=D.meshes.new('inM'); q_.from_pydata(vs,[],f); q_.polygons.foreach_set('use_smooth',[True]*len(f)); q_.materials.append(MUSC); w_=D.objects.new('inM',q_); COL.objects.link(w_); o.append(w_)
    return o
props=[o for o in D.objects if o.name.startswith('prop')]; strap=[o for o in rig.children if o.name.startswith('Strap')]; fore=[o for o in rig.children if o.name.startswith('Forearm')]
if X:
    for o in [glove]+fore: [o.data.materials.__setitem__(i,SKINX) for i in range(len(o.data.materials))]
    for i,mn in enumerate(MO):
        if mn in('plate','strap'): glove.data.materials[i]=glow('xp',(.3,.5,.8),.10,.02,.95)
    for o in strap: [o.data.materials.__setitem__(i,glow('xst',(.3,.5,.8),.14,.03,.93)) for i in range(len(o.data.materials))]
    for o in props: [o.data.materials.__setitem__(i,glow('xpr',(.55,.70,.85),.22,.07,.86)) for i in range(len(o.data.materials))]
elif MODE=='muscle':
    for i,mn in enumerate(MO): glove.data.materials[i]=clear_mat('g%d'%i,(.05,.14,.55),.20 if mn=='glove' else 0.)
    for o in strap: o.hide_render=True
    for o in fore: [o.data.materials.__setitem__(i,clear_mat('f',(.7,.4,.25),.18)) for i in range(len(o.data.materials))]
elif MODE=='cut':
    for o in fore+strap+props: o.hide_render=True
# ---- камера и свет
c=np.array(J['points']['middle'][0]); cm=[float(x) for x in os.environ.get('CAM','-.36,.10,.04').split(',')]; sx=1 if J['side']=='R' else -1; at=np.array([float(x) for x in os.environ.get('AT','0,0,0').split(',')]); at[0]*=sx; aim=c+at; cam=D.cameras.new('c'); cam.lens=float(os.environ.get('LENS','50')); cam.clip_start=.01; co=D.objects.new('c',cam); COL.objects.link(co); co.location=(aim+np.array([cm[0]*sx,cm[1],cm[2]])).tolist(); co.rotation_euler=(V(aim.tolist())-co.location).to_track_quat('-Z','Y').to_euler(); s.camera=co
if not X:
    for e_,q_ in((9,(.4,-.5,.8)),(6,(-.6,.2,.3)),(4,(.1,.5,-.5))): l=D.lights.new('l','AREA'); l.energy=e_; l.size=.7; o=D.objects.new('l',l); COL.objects.link(o); o.location=(c+np.array(q_)*[sx,1,1]).tolist(); o.rotation_euler=(V(c.tolist())-o.location).to_track_quat('-Z','Y').to_euler()
if SEC:
    old=set(D.objects); bpy.ops.import_scene.gltf(filepath=SEC)
    for o in set(D.objects)-old:
        if o.type=='MESH' and o.data.shape_keys: [setattr(k,'value',1.) for k in o.data.shape_keys.key_blocks[1:]]
def shoot(p): s.render.filepath=p; bpy.ops.render.render(write_still=True)
if MODE=='cut':                                                                          # поперечный разрез ладони
    ob=insides(); bpy.context.view_layer.update(); f0=float(os.environ.get('CUT','.052')); n=V(HM[1].tolist())
    for lay,(o,m) in enumerate([(glove,FLESH)]+[(q,MUSC if q.name.startswith('inM') else BONE) for q in ob]):
        dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=D.meshes.new_from_object(e); me.transform(e.matrix_world); b=bmesh.new(); b.from_mesh(me); me.materials.append(m); k=len(me.materials)-1
        if o is glove: bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index!=MO.index('glove')],context='FACES')
        r=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=V((W+HM[1]*f0).tolist()),plane_no=n,clear_outer=True); ed=[x for x in r['geom_cut'] if isinstance(x,bmesh.types.BMEdge)]
        if ed: fc=bmesh.ops.holes_fill(b,edges=ed,sides=0)['faces']; [setattr(f,'material_index',k) or setattr(f,'smooth',False) for f in fc]
        lift=0 if o is glove else (.0003 if m is MUSC else .0006); [setattr(v,'co',v.co+n*lift) for v in b.verts]; b.to_mesh(me); b.free(); q=D.objects.new('cut',me); COL.objects.link(q); o.hide_render=True
    shoot(a[1]+'/cut.png')
elif not FR:
    if MODE!='glove': insides()
    shoot(a[1]+'/'+MODE+'.png')
else:
    import time
    rig.animation_data_clear(); L=json.load(open(FR)); os.makedirs(a[1]+'/f',exist_ok=True); t0=time.time()
    for i,q in enumerate(L):
        for key_ in('points','frames','cup'): J[key_]=q[key_]
        for n in FNG: pose_finger(n,J['points'][n],J['frames'][n])
        for o_,sh_ in zip(props[-1:],[q.get('trig')]):
            if sh_: o_.location=sh_
        if q.get('cam'): co.location=(aim+np.array(q['cam'])).tolist(); co.rotation_euler=(V(aim.tolist())-co.location).to_track_quat('-Z','Y').to_euler()
        glove.shape_key_clear(); flatten(glove)
        if MODE!='glove': insides()
        shoot('%s/f/%03d.png'%(a[1],i))
    print('КАДРЫ',len(L),'за %.0f с'%(time.time()-t0))
