import numpy as np
import bpy, math, sys, random
from mathutils import Vector, Euler
# sala.py OUTDIR ENI SAMPLES KORINIS [t1 t2 ...]
import os
out, W, SPP, NAME = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; times=[float(x) for x in sys.argv[5:]]
TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex','')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
VIO,COR,MIN,YEL='#4B2E83','#FF6B5E','#7FE3C4','#FFD24A'
def mat(name,col,rough=.5,coat=0,trans=0,emit=0,ecol=None,bump=0,metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=lin(col); b.inputs['Roughness'].default_value=rough
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.06
    b.inputs['Transmission Weight'].default_value=trans; b.inputs['Metallic'].default_value=metal
    b.inputs['Emission Color'].default_value=lin(ecol or col); b.inputs['Emission Strength'].default_value=emit
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=4
        tc=nt.nodes.new('ShaderNodeTexCoord'); bp=nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.04
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
    return m
clay=lambda n,c:mat(n,c,.55,.0,bump=.25)
gloss=lambda n,c:mat(n,c,.25,1)
M=dict(cor=clay('cor',COR),yel=clay('yel',YEL),min=clay('min',MIN),vio=clay('vio',VIO),
 gcor=gloss('gcor',COR),gyel=gloss('gyel',YEL),gmin=gloss('gmin',MIN),gvio=gloss('gvio',VIO),
 white=clay('white','#FFF7F2'),glass=mat('glass','#9FF5DA',.05,1,trans=.55),lens=mat('lens','#1A1030',.05,1))
def finish(o,m,par=None):
    o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    if par:o.parent=par
    return o
def rbox(sx,sy,sz,r,m,loc=(0,0,0),par=None,rot=(0,0,0)):
    """rounded in the XZ plane by r, edges softened"""
    cu=bpy.data.curves.new('b','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    bv=min(.09,sy*.35,r*.6); hx,hz=sx/2-bv,sz/2-bv; r2=max(r-bv,.01)
    pts=[]
    for cx,cz,a0 in((hx-r2,hz-r2,0),(-hx+r2,hz-r2,90),(-hx+r2,-hz+r2,180),(hx-r2,-hz+r2,270)):
        for k in range(13):
            a=math.radians(a0+k*7.5); pts.append((cx+r2*math.cos(a),cz+r2*math.sin(a),0,1))
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts):p.co=q
    s.use_cyclic_u=True
    return curve(cu,sy,bv,m,loc,par,rot)
def curve(cu,sy,bv,m,loc,par,rot):
    cu.extrude=sy/2-bv; cu.bevel_depth=bv; cu.bevel_resolution=5
    t=bpy.data.objects.new('t',cu); sc.collection.objects.link(t)
    me=bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t); 
    o=bpy.data.objects.new('o',me); sc.collection.objects.link(o)
    me.transform(Euler((math.pi/2,0,0)).to_matrix().to_4x4())
    finish(o,m,par); o.location=loc; o.rotation_euler=rot
    e=o.modifiers.new('e','EDGE_SPLIT'); e.split_angle=math.radians(35)
    return o
def poly(pts,sy,bv,m,loc=(0,0,0),par=None,rot=(0,0,0),rad=.12):
    P=[Vector(p) for p in pts]; q=[]
    for i,p in enumerate(P):
        a=p+(P[i-1]-p).normalized()*rad; b=p+(P[(i+1)%len(P)]-p).normalized()*rad
        for k in range(9):
            u=k/8; q.append((1-u)**2*a+2*u*(1-u)*p+u*u*b)
    cu=bpy.data.curves.new('p','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    s=cu.splines.new('POLY'); s.points.add(len(q)-1)
    for x,y in zip(s.points,q): x.co=(y.x,y.y,0,1)
    s.use_cyclic_u=True
    return curve(cu,sy,bv,m,loc,par,rot)
def cyl(r,d,m,loc=(0,0,0),par=None,axis='y',bev=.05):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=d,vertices=72); o=bpy.context.object
    if axis=='y': o.data.transform(Euler((math.pi/2,0,0)).to_matrix().to_4x4())
    if axis=='x': o.data.transform(Euler((0,math.pi/2,0)).to_matrix().to_4x4())
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=5; b.limit_method='ANGLE'
    finish(o,m,par); o.location=loc; return o
def empty():
    e=bpy.data.objects.new('e',None); sc.collection.objects.link(e); return e
BURG='#A8662A'
CRE=mat('cre','#EFE6DA',.5,.15,bump=.2); BURM=mat('burm','#6E0F2C',.22,1,metal=.55); BURC=mat('burc',BURG,.4,.5); GOLD=mat('gold','#D9A05B',.22,.5,metal=1)
WHT=mat('wht','#FFFFFF',.35,.5); LENS=mat('ln','#120A10',.05,1); BLK=mat('blk','#0B0709',.1,1)
def nodes(m): m.use_nodes=True; m.node_tree.nodes.clear(); return m.node_tree,m.node_tree.nodes.new,m.node_tree.links.new
def glassm(name,tint='#FFF6EA',a=.30,em=.35):
    m=bpy.data.materials.new(name); nt,N,L=nodes(m)
    tr=N('ShaderNodeBsdfTransparent'); gl=N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.08
    di=N('ShaderNodeBsdfDiffuse'); di.inputs[0].default_value=lin(tint); e=N('ShaderNodeEmission'); e.inputs[0].default_value=lin(tint); e.inputs[1].default_value=em
    ad=N('ShaderNodeAddShader'); L(di.outputs[0],ad.inputs[0]); L(e.outputs[0],ad.inputs[1])
    m1=N('ShaderNodeMixShader'); m1.inputs[0].default_value=a; L(tr.outputs[0],m1.inputs[1]); L(ad.outputs[0],m1.inputs[2])
    lw=N('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.28
    m2=N('ShaderNodeMixShader'); L(lw.outputs['Fresnel'],m2.inputs[0]); L(m1.outputs[0],m2.inputs[1]); L(gl.outputs[0],m2.inputs[2]); L(m2.outputs[0],N('ShaderNodeOutputMaterial').inputs[0]); return m
GL=glassm('gl'); GB=glassm('gb','#F0C58C',.5,.25); GR=mat('rim','#FFF3E2',.2,1,emit=.9)
def rim(sx,sz,r,par,y=0,m=None,th=.018):
    cu=bpy.data.curves.new('r','CURVE'); cu.dimensions='3D'; cu.bevel_depth=th; hx,hz=sx/2,sz/2; pts=[]
    for cx,cz,a0 in((hx-r,hz-r,0),(-hx+r,hz-r,90),(-hx+r,-hz+r,180),(hx-r,-hz+r,270)):
        for k in range(11): a=math.radians(a0+k*9); pts.append((cx+r*math.cos(a),y,cz+r*math.sin(a),1))
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=True
    for p,q in zip(s.points,pts):p.co=q
    o=bpy.data.objects.new('r',cu); sc.collection.objects.link(o); cu.materials.append(m or GR); o.parent=par; return o
def imgmat(path,em=.45):
    m=bpy.data.materials.new('im'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='uvp'; nt.links.new(at.outputs['Vector'],t.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[0].default_value=0; mx.inputs[7].default_value=lin('#FFFDF8'); nt.links.new(t.outputs[0],mx.inputs[6])
    nt.links.new(mx.outputs[2],b.inputs['Base Color']); nt.links.new(mx.outputs[2],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=em; b.inputs['Roughness'].default_value=.25; b.inputs['Coat Weight'].default_value=1
    return m,mx,b
def grid(sx,sz,nx,nz,r):
    V=[];U=[]
    for j in range(nz+1):
        for i in range(nx+1):
            x,z=(i/nx-.5)*sx,(j/nz-.5)*sz; U.append((i/nx,j/nz,0)); cx,cz=sx/2-r,sz/2-r; ax,az=abs(x)-cx,abs(z)-cz
            if ax>0 and az>0:
                q=max(ax,az); L_=math.hypot(ax,az); x=math.copysign(cx+ax*q/L_,x); z=math.copysign(cz+az*q/L_,z)
            V.append((x,0,z))
    F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]
    me=bpy.data.meshes.new('g'); me.from_pydata(V,[],F); a=me.attributes.new('uvp','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',[c for u in U for c in u])
    o=bpy.data.objects.new('g',me); sc.collection.objects.link(o); return o,V,U
# ---- studio: warm grey room
wall=mat('wall','#B9AFA6',.9); flo=mat('flo','#D8D0C7',.38,.25)
def plane(pts,m,**k):
    me=bpy.data.meshes.new('p'); me.from_pydata(pts,[],[(0,1,2,3)]); me.materials.append(m); o=bpy.data.objects.new('p',me); sc.collection.objects.link(o); return o
plane([(-40,-50,0),(40,-50,0),(40,9,0),(-40,9,0)],flo); plane([(-40,9,0),(40,9,0),(40,9,40),(-40,9,40)],wall)
# ---- phone
PZ=3.3; PH=empty(); PH.location=(0,0,PZ)
rbox(2.95,.42,5.9,.52,BURM,(0,0,0),PH); rbox(2.79,.1,5.74,.45,BLK,(0,-.2,0),PH); 
for z,h in((1.35,.5),(.65,.5)): rbox(.1,.14,h,.04,BURM,(-1.49,0,z),PH)
rbox(.1,.14,.8,.04,BURM,(1.49,0,1.0),PH); rbox(.74,.05,.21,.105,BLK,(0,-.42,2.46),PH)
SW,SH=2.63,5.58; scr,VV,UU=grid(SW,SH,90,186,.38); scr.location=(0,-.27,0); scr.parent=PH
smt,smx,SB=imgmat(TX+'ui.png',0); smx.inputs[7].default_value=(.012,.007,.01,1); SB.inputs['Roughness'].default_value=.06; finish(scr,smt); UV=scr.data.attributes['uvp']
PH.rotation_euler=(0,0,math.radians(-20))
# ---- props
def camera():
    e=empty(); rbox(1.35,.62,.9,.2,CRE,(0,0,0),e); rbox(1.37,.64,.2,.08,BURC,(0,0,-.18),e)
    cyl(.36,.3,CRE,(-.32,0,.72),e); cyl(.27,.3,CRE,(.36,0,.64),e)
    for x,z,q in((-.32,.72,.36),(.36,.64,.27)):
        for k in range(5):
            a=k*2*math.pi/5+.3; cyl(q*.17,.33,BURC,(x+math.cos(a)*q*.58,0,z+math.sin(a)*q*.58),e,bev=.01)
        cyl(q*.13,.34,GOLD,(x,0,z),e,bev=.01)
    cyl(.32,.3,BURM,(.12,-.42,-.02),e); cyl(.29,.12,GOLD,(.12,-.56,-.02),e); cyl(.235,.1,LENS,(.12,-.6,-.02),e); cyl(.06,.02,WHT,(.04,-.655,.07),e,bev=.005)
    rbox(.26,.34,.17,.05,GOLD,(-.46,-.24,.27),e); return e
def play():
    e=empty(); rbox(1.45,.12,1.45,.36,GL,(0,.1,0),e); rim(1.45,1.45,.36,e,.04); cyl(.46,.24,BURM,(0,-.06,0),e,bev=.09)
    poly([(-.15,-.22),(.25,0),(-.15,.22)],.14,.05,WHT,(0,-.21,0),e); return e
bars=[]; WH=[.35,.7,1.05,.6,1.15,.8,.42]
def waves():
    e=empty(); rbox(1.7,.1,1.35,.3,GL,(0,.12,0),e); rim(1.7,1.35,.3,e,.07)
    for i,h in enumerate(WH): o=rbox(.12,.14,1,.055,GOLD if i%3==1 else BURC,((i-3)*.2,-.04,0),e); bars.append(o)
    return e
def bubble(m,s,fl):
    e=empty(); rbox(1.35*s,.36*s,.9*s,.36*s,m,(0,0,0),e); poly([(-.38*s*fl,-.36*s),(.06*s*fl,-.36*s),(-.44*s*fl,-.74*s)][::fl],.26*s,.06*s,m,(0,0,0),e,rad=.08*s); return e
def tile(s,k):
    e=empty(); rbox(s,.07,s,s*.26,GL if k%3 else GB,(0,0,0),e); rim(s,s,s*.26,e,-.03,th=.012)
    if k%3==0: poly([(-.09,-.13),(.14,0),(-.09,.13)],.04,.012,WHT,(0,-.06,0),e,rad=.03)
    if k%3==1: cyl(.09,.04,GOLD,(0,-.06,0),e,bev=.012)
    if k%3==2:
        for j,h in enumerate((.12,.24,.17)): rbox(.045,.04,h,.02,BURC,((j-1)*.08,-.06,0),e)
    return e
def arc(R,a0,a1,th,m,par,loc=(0,0,0)):
    cu=bpy.data.curves.new('a','CURVE'); cu.dimensions='3D'; cu.bevel_depth=th; cu.bevel_resolution=8; cu.use_fill_caps=True
    q=cu.splines.new('POLY'); q.points.add(48)
    for k,pt in enumerate(q.points): a=math.radians(a0+(a1-a0)*k/48); pt.co=(R*math.cos(a),0,R*math.sin(a),1)
    o=bpy.data.objects.new('a',cu); sc.collection.objects.link(o); cu.materials.append(m); o.parent=par; o.location=loc; return o
def sphere(r_,m,loc,par,sc_=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r_,segments=48,ring_count=24); o=bpy.context.object; finish(o,m,par); o.location=loc; o.scale=sc_; return o
def phones():
    e=empty(); arc(.62,-8,188,.085,CRE,e); arc(.60,35,145,.12,BURM,e)
    for q in(-1,1):
        cyl(.36,.2,CRE,(q*.66,0,-.22),e,axis='x',bev=.07); cyl(.33,.2,BURC,(q*.52,0,-.22),e,axis='x',bev=.09); cyl(.2,.05,GOLD,(q*.775,0,-.22),e,axis='x',bev=.015)
    return e
def mic():
    e=empty(); sphere(.34,GOLD,(0,0,.62),e,(1,1,1.12)); cyl(.35,.09,BURM,(0,0,.5),e,axis='z',bev=.03)
    for k in range(4): arc(.35,0,360,.012,BURC,e,(0,0,.62)).rotation_euler=(0,0,k*math.pi/4)
    cyl(.2,1.0,CRE,(0,0,-.05),e,axis='z',bev=.06); cyl(.205,.08,GOLD,(0,0,-.35),e,axis='z',bev=.02); rbox(.12,.06,.2,.05,BURM,(0,-.19,.12),e); return e
def clapper():
    e=empty(); rbox(1.45,.16,.95,.12,CRE,(0,0,-.15),e)
    for z in(-.12,-.34): rbox(1.15,.03,.05,.02,GOLD,(0,-.09,z),e)
    for zz in(.41,.63):
        g=empty(); g.parent=e; g.location=(-.68,0,zz); rbox(1.45,.18,.2,.06,BURM,(.68,0,0),g)
        for k in range(4): poly([(-.13,-.09),(.03,-.09),(.13,.09),(-.03,.09)],.02,.006,CRE,(.17+k*.34,-.1,0),g,rad=.012)
    e['arm']=g.name; return e
def folder():
    e=empty(); rbox(.6,.16,.3,.09,GOLD,(-.36,.05,.42),e); rbox(1.4,.14,.95,.14,GOLD,(0,.07,0),e); rbox(1.2,.05,.85,.06,WHT,(0,-.02,.07),e); rbox(1.42,.14,.8,.14,BURM,(0,-.11,-.09),e); cyl(.13,.04,CRE,(0,-.2,-.09),e,bev=.012); return e
def cloud():
    e=empty()
    for x_,z_,r_ in((-.42,-.06,.33),(.0,.16,.46),(.45,-.03,.36)): sphere(r_,CRE,(x_,0,z_),e,(1,.75,1))
    rbox(1.5,.5,.46,.23,CRE,(0,0,-.17),e); rbox(.13,.1,.36,.05,BURM,(0,-.42,-.12),e); poly([(-.25,.0),(.25,.0),(0,.28)],.1,.03,BURM,(0,-.42,.03),e,rad=.05); return e
BL=[1.35,1.0,1.5,1.05,1.3]; tot=sum(BL); SY,SZ=-2.5,1.15; strip=[]
def block(w,i):
    e=empty(); rbox(w,.2,.86,.17,WHT,(0,0,0),e); g,_,_=grid(w-.07,.79,12,12,.14); g.location=(0,-.115,0); g.parent=e
    m,mx,b=imgmat(TX+f'th{i}.png',.12); finish(g,m); strip.append((mx,b)); rim(w,.86,.17,e,-.1,th=.014); return e
x=-tot/2; snap=[]
for w in BL: snap.append((x+w/2,SY,SZ)); x+=w
scat=[((-1.75,-2.3,1.25),-.12,.3),((-.95,-2.7,.6),.07,.12),((.45,-2.5,1.75),.08,-.1),((.75,-2.9,.55),-.06,-.15),((2.15,-2.3,1.0),.12,-.35)]
P=[]
def orb(o,th,rx,ry,z,t0,yaw=0): P.append(dict(o=o,orb=(math.radians(th),rx,ry,z),t0=t0,rot=(0,0,yaw)))
orb(camera(),200,2.6,1.9,3.0,2.0,.45)
for i,w in enumerate(BL): p,r,yw=scat[i]; P.append(dict(o=block(w,i),rest=Vector(p),rot=(0,r,yw),t0=2.35+i*.16,snap=i))
orb(play(),318,2.5,1.9,4.75,3.25,-.35); orb(waves(),352,2.55,1.9,2.85,3.6,-.3)
orb(bubble(CRE,1,1),212,2.5,1.8,5.05,3.9,.3); orb(bubble(BURC,.72,-1),262,2.3,2.2,5.75,4.1,.1); orb(bubble(GB,.62,1),165,2.6,1.8,4.1,4.25,.3)
for k,(th,z,s) in enumerate(((180,2.1,.5),(235,3.95,.42),(300,3.7,.46),(10,4.0,.5),(335,5.75,.38),(60,3.4,.5),(120,5.4,.5),(150,2.6,.4))): orb(tile(s,k),th,2.75 if k%2 else 2.45,2.3,z,2.7+k*.23,.2*(-1)**k)
SRC=Vector((-.1,-.3,PZ))
# ---- glow billboards
def halo(col,rad):
    m=bpy.data.materials.new('h'); nt,N,L=nodes(m); tc=N('ShaderNodeTexCoord'); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0])
    mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=0; mr.inputs[2].default_value=1; mr.inputs[3].default_value=1; mr.inputs[4].default_value=0; L(ln.outputs['Value'],mr.inputs[0])
    pw=N('ShaderNodeMath'); pw.operation='POWER'; pw.inputs[1].default_value=3.2; L(mr.outputs[0],pw.inputs[0])
    st=N('ShaderNodeMath'); st.operation='MULTIPLY'; L(pw.outputs[0],st.inputs[0]); em=N('ShaderNodeEmission'); em.inputs[0].default_value=lin(col); L(st.outputs[0],em.inputs[1])
    ad=N('ShaderNodeAddShader'); L(N('ShaderNodeBsdfTransparent').outputs[0],ad.inputs[0]); L(em.outputs[0],ad.inputs[1]); L(ad.outputs[0],N('ShaderNodeOutputMaterial').inputs[0])
    o=plane([(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],m); o.visible_shadow=False; o.scale=rad if isinstance(rad,tuple) else (rad,)*3; return o,st
bok=[]
for x_,y_,z_,r_,a_ in((-1.75,-.9,2.3,.62,5),(1.95,-.7,4.0,.55,5),(1.9,1.5,.75,.5,4),(2.9,3,1.0,.42,3),(-.5,-.6,5.6,.6,4),(-2.7,2.5,4.4,.35,2),(2.8,2,5.6,.3,2),(1.2,-1.4,1.5,.4,3.5)):
    o,st=halo('#FFB45E',r_); o.location=(x_,y_,z_); bok.append((st,a_,r_))
sh,sst=halo('#FFC98A',(5.2,1,1.5)); sh.location=(0,SY+.35,SZ)
# ---- light: sun through blinds + soft fill
def area(loc,size,pw,col,tgt=(0,0,3)):
    l=bpy.data.lights.new('a','AREA'); l.energy=pw; l.size=size; l.color=col; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return l
sd=Vector((.62,.62,-.50)).normalized(); sl=bpy.data.lights.new('s','SUN'); sl.energy=5.6; sl.angle=.012; sl.color=(1,.90,.78); so=bpy.data.objects.new('s',sl); sc.collection.objects.link(so); so.rotation_euler=sd.to_track_quat('-Z','Y').to_euler()
gq=sd.to_track_quat('-Z','Y'); C0=Vector((0,0,2.5))-sd*26
def slat(u0,u1,v0,v1): 
    o=plane([C0+gq@Vector(p) for p in((u0,v0,0),(u1,v0,0),(u1,v1,0),(u0,v1,0))],BLK); o.visible_camera=False; o.visible_glossy=False; o.visible_diffuse=False
for i in range(9): slat(-30,30,-7.0+i*.72,-6.72+i*.72)      # blinds -> floor stripes
slat(-30,-6.2,-30,30); slat(3.4,4.6,-1,30); slat(8,30,-30,30); slat(-30,30,6.2,30)
area((-8,-10,9),7,520,(1,.93,.85)); area((8,-8,6),7,300,(.95,.95,1)); area((-3,5,7),3,260,(1,.8,.6)); warm=area((0,-3.4,1.2),2,0,(1,.75,.45),(0,0,.8))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.92,.94,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.38
# ---- static camera
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
D=30; pitch=math.radians(6); aim=Vector((0,0,2.45)); cam.location=aim+Vector((0,-D*math.cos(pitch),D*math.sin(pitch))); cam.rotation_euler=(math.pi/2-pitch,0,0)
cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.lens=36*D/14.4; cd.dof.use_dof=True; cd.dof.focus_distance=D-1.4; cd.dof.aperture_fstop=.42

def cl(x):return max(0,min(1,x))
def ss(x):x=cl(x);return x*x*(3-2*x)
def spring(u): return 0 if u<=0 else 1-math.exp(-5.2*u)*math.cos(9.5*u)
IN,LOOP,FPS=1.5,3.0,30; WL=2*math.pi/LOOP          # кіру 1.5 с, сосын 3 с шексіз айналым
def ph(t): return ((t-IN)%LOOP)/LOOP if t>=IN else 0
# ---------- жаңа заттар
def link():
    e=empty()
    for q in(-1,1):
        r=rim(.95,.5,.24,e,0,GOLD if q<0 else BURM,.09); r.location=(q*.33,0,0); r.rotation_euler=(.5*q,0,0)
    return e
def star(m=None):
    e=empty(); pts=[]
    for k in range(8): a=k*math.pi/4+math.pi/2; q=.62 if k%2==0 else .19; pts.append((q*math.cos(a),q*math.sin(a)))
    poly(pts,.26,.06,m or GOLD,(0,0,0),e,rad=.04); return e
def clip(i,w=1.5):
    e=empty(); rbox(w,.16,.95,.17,WHT,(0,0,0),e); g,_,_=grid(w-.08,.87,12,12,.14); g.location=(0,-.095,0); g.parent=e; m,_,_=imgmat(TX+f'th{i}.png',.12); finish(g,m); return e
def coin():
    e=empty(); cyl(.62,.18,GOLD,(0,0,0),e,bev=.05); r=arc(.5,0,360,.03,BURC,e,(0,-.1,0))
    for x_,z_,w_,h_ in((0,.27,.52,.09),(0,.1,.52,.09),(0,-.12,.1,.44)): rbox(w_,.07,h_,.03,BURM,(x_,-.11,z_),e)
    return e
def bars_up():
    e=empty(); n=[]
    for k,h in enumerate((.9,1.5,2.2,3.0)):
        o=rbox(.62,.5,h,.14,(CRE,BURC,GOLD,BURM)[k],(0,0,h/2),None); g=empty(); o.parent=g; g.parent=e; g.location=((k-1.5)*.8,0,-1.5); n.append(g)
    return e,n
def arrow_up():
    e=empty(); poly([(-.13,-.7),(.13,-.7),(.13,.1),(.42,.1),(0,.62),(-.42,.1),(-.13,.1)],.24,.06,GOLD,(0,0,0),e,rad=.05); return e
def check():
    e=empty(); cyl(1.0,.3,CRE,(0,0,0),e,bev=.1); arc(.98,0,360,.05,GOLD,e,(0,-.12,0))
    poly([(-.55,.02),(-.36,.2),(-.12,-.05),(.38,.47),(.56,.28),(-.12,-.42)],.2,.05,BURM,(0,-.22,0),e,rad=.05); return e
def question():
    e=empty(); arc(.52,-90,180,.17,BURM,e,(0,0,.62)); sphere(.17,BURM,(0,0,.1),e)
    cyl(.17,.34,BURM,(0,0,-.06),e,axis='z',bev=.05); sphere(.2,GOLD,(0,0,-.62),e); sphere(.17,BURM,(-.52,0,.62),e); return e
def outline(pts,n,sig,sy,bv,m,loc,par):
    """тұйық сызықты тегістеп, көлемге айналдырады (үшкір ұшы болмайды)"""
    p=np.array(pts); d=np.r_[0,np.cumsum(np.hypot(*(np.roll(p,-1,0)-p).T))]; u=np.linspace(0,d[-1],n,endpoint=False)
    q=np.c_[np.interp(u,d,np.r_[p[:,0],p[0,0]]),np.interp(u,d,np.r_[p[:,1],p[0,1]])]
    k=np.arange(-4*sig,4*sig+1); w=np.exp(-k*k/(2*sig*sig)); w/=w.sum(); q=sum(a*np.roll(q,int(b),0) for a,b in zip(w,k))
    cu=bpy.data.curves.new('o','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; s=cu.splines.new('POLY'); s.points.add(n-1)
    for a,b in zip(s.points,q): a.co=(b[0],b[1],0,1)
    s.use_cyclic_u=True; return curve(cu,sy,bv,m,loc,par,(0,0,0))
def heart():
    e=empty(); pts=[]
    for k in range(400): a=k*2*math.pi/400; pts.append((.055*16*math.sin(a)**3,.055*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))))
    outline(pts,110,2,.5,.12,BURM,(0,0,0),e); sphere(.09,WHT,(-.48,-.3,.36),e,(1.5,.4,1)); return e
def clock():
    e=empty(); cyl(1.0,.34,BURM,(0,0,0),e,bev=.1); cyl(.84,.1,CRE,(0,-.16,0),e,bev=.02)
    for k in range(12): a=k*math.pi/6; rbox(.05,.03,.14 if k%3 else .2,.015,BURC,(.7*math.sin(a),-.22,.7*math.cos(a)),e,(0,a,0))
    h=[]
    for l,w_ in((.42,.09),(.62,.06)): g=empty(); g.parent=e; g.location=(0,-.25,0); rbox(w_,.05,l,.025,BURM if l<.5 else GOLD,(0,0,l/2-.05),g); h.append(g)
    cyl(.07,.1,GOLD,(0,-.27,0),e,bev=.02)
    for q in(-1,1): sphere(.26,GOLD,(q*.62,0,.95),e,(1,1,.75))
    return e,h
def gift():
    e=empty(); rbox(1.7,1.3,1.2,.1,BURM,(0,0,-.2),e); rbox(.26,1.34,1.22,.04,GOLD,(0,0,-.2),e)
    g=empty(); g.parent=e; g.location=(0,0,.52); rbox(1.86,1.46,.34,.09,CRE,(0,0,0),g); rbox(.28,1.5,.36,.04,GOLD,(0,0,0),g)
    for q in(-1,1): r=arc(.27,0,360,.075,GOLD,g,(q*.27,0,.36)); r.scale=(1.15,1,.75)
    sphere(.12,GOLD,(0,-.03,.26),g); return e,g
def target():
    e=empty()
    for k,(r_,m) in enumerate(((1.15,BURM),(.87,CRE),(.59,BURM),(.31,GOLD))): cyl(r_,.2,m,(0,-.05*k,0),e,bev=.05)
    d=empty(); cyl(.045,1.5,CRE,(0,-1.0,0),d,bev=.01)
    for a in(0,math.pi/2): o=poly([(-.2,-.02),(.2,-.02),(.26,.3),(-.26,.3)],.03,.008,GOLD,(0,-1.6,0),d,rad=.03); o.rotation_euler=(math.pi/2,a,0)
    return e,d
def lock():
    e=empty(); g=empty(); g.parent=e; g.location=(0,0,.45); arc(.46,0,180,.13,GOLD,g,(0,0,.35))
    for q in(-1,1): cyl(.13,.5,GOLD,(q*.46,0,.12),g,axis='z',bev=.02)
    rbox(1.5,.5,1.2,.24,BURM,(0,0,-.2),e); cyl(.17,.06,GOLD,(0,-.27,-.1),e,bev=.02); rbox(.12,.06,.34,.04,GOLD,(0,-.27,-.34),e); return e,g
def megaphone():
    e=empty(); bpy.ops.mesh.primitive_cone_add(radius1=.82,radius2=.24,depth=1.4,vertices=72); o=bpy.context.object; o.data.transform(Euler((0,-math.pi/2,0)).to_matrix().to_4x4()); b_=o.modifiers.new('b','BEVEL'); b_.width=.05; b_.segments=4; b_.limit_method='ANGLE'; finish(o,CRE,e); o.location=(.35,0,.1)
    cyl(.86,.14,BURM,(1.04,0,.1),e,axis='x',bev=.05); cyl(.6,.05,GOLD,(1.1,0,.1),e,axis='x',bev=.02); cyl(.3,.42,BURM,(-.5,0,.1),e,axis='x',bev=.08); rbox(.24,.24,.7,.1,GOLD,(-.2,0,-.5),e,(0,.25,0)); return e
def bulb():
    e=empty(); sphere(.78,glassm('gy','#FFD79A',.55,.5),(0,0,.3),e,(1,1,1.05)); arc(.2,-40,220,.045,GOLD,e,(0,0,.3))
    for q in(-1,1): cyl(.035,.5,GOLD,(q*.15,0,-.02),e,axis='z',bev=.005)
    for k in range(3): cyl(.36-.03*k,.15,BURM if k%2 else GOLD,(0,0,-.52-.16*k),e,axis='z',bev=.05)
    return e
def rocket():
    e=empty(); sphere(.52,CRE,(0,0,.2),e,(1,1,2.15)); sphere(.36,BURM,(0,0,1.05),e,(1,1,1.1)); cyl(.24,.1,GOLD,(0,-.5,.42),e,bev=.03); cyl(.17,.1,LENS,(0,-.53,.42),e,bev=.02)
    for q in(-1,1): poly([(q*.35,-.15),(q*.95,-.85),(q*.95,-1.15),(q*.3,-.8)][::q],.16,.05,BURM,(0,0,0),e,rad=.08)
    cyl(.3,.24,GOLD,(0,0,-.95),e,axis='z',bev=.06); return e
def person(m,m2=None):
    e=empty(); sphere(.4,CRE,(0,0,.6),e); a=[(.78*math.cos(k*math.pi/40),1.05*math.sin(k*math.pi/40)) for k in range(41)]
    outline(a,110,2,.7,.14,m,(0,0,-.95),e); return e
def bag():
    e=empty(); poly([(-.72,.55),(.72,.55),(.88,-.85),(-.88,-.85)],.62,.1,BURM,(0,0,0),e,rad=.12); arc(.34,0,180,.055,GOLD,e,(0,-.36,.45)); poly([(.16*math.cos(k*math.pi/4)*(1.9 if k%2==0 else .75),.16*math.sin(k*math.pi/4)*(1.9 if k%2==0 else .75)) for k in range(8)],.06,.02,GOLD,(0,-.36,-.2),e,rad=.02); return e
def laptop():
    e=empty(); rbox(3.4,.16,2.2,.16,BURM,(0,.55,.75),e); g,_,_=grid(3.16,1.96,20,14,.1); g.location=(0,.45,.75); g.parent=e; m,_,_=imgmat(TX+'th1.png',.35); finish(g,m)
    o=rbox(3.6,.16,2.0,.16,CRE,(0,-.35,-.42),e); o.rotation_euler=(math.pi/2,0,0); return e
# ---------- сахнаға қою
H=[]
def hero(o,t0,pos,s=1,yaw=0,f=None,sway=.2):
    q=empty(); o.parent=q; H.append((q,o,t0,Vector(pos),s,yaw,f,sway)); return o
def tiles(n=5,r=1): 
    for k in range(n): hero(tile(.5,k),.35+.09*k,((-3,2.95,-2.7,2.8,.25)[k],.9,(5.7,5.4,1.9,2.2,6.6)[k]),r,.2)
EXTRA=[]   # қосымша қозғалыс: f(t)
PHON=[None] # телефон: (масштаб, z, бұрылу, экран қосулы ма)
def rise(k,n,x_,a=1): 
    """төменнен жоғары ұшып, қайта пайда болады"""
    def f(t,o):
        p=(ph(t)-k/n)%1 if t>=IN else 0; m=ss(p/.55); return Vector((-x_*m,1.6*m,3.0*m)),(1-.96*ss((p-.3)/.22))*ss((1-p)/.18) if p>0 else 1
    return f
def scene(n):
    if n=='telefon': PHON[0]=(1.12,3.55,-20,1); tiles(5,1.05)
    elif n=='telefon_tolyq': PHON[0]=(1,3.3,-20,1); EXTRA.append('orbit')
    elif n=='ekran': PHON[0]=(1.3,4.1,-9,0)
    elif n=='montazh':
        c=clapper(); hero(c,.12,(-1.5,-.2,4.9),1.75,.25); arm=bpy.data.objects[c['arm']]
        EXTRA.append(lambda t:setattr(arm.rotation_euler,'y',-.55*(1-ss((t-.75)/.1)) if t<IN else -.55*math.sin(math.pi*cl((ph(t)-.35)/.3))**2))
        hero(play(),.3,(1.85,-.2,5.1),1.4,-.25)
        for k in range(4): hero(clip(k),.42+k*.09,((k-1.5)*1.68,-1.4,2.8),1.08)
        hero(waves(),.7,(0,-1.7,1.35),1.0)
    elif n=='kamera': hero(camera(),.12,(-.1,-.4,3.6),2.6,.4); hero(play(),.45,(2.4,-.6,5.7),1.05,-.25); hero(bubble(CRE,1,1),.6,(-2.4,-.4,5.9),.95,.25); tiles(4)
    elif n=='papka': hero(folder(),.12,(0,-.3,3.7),2.6,.2); tiles(5,1.15)
    elif n=='koshiru':
        hero(folder(),.12,(0,-.2,3.9),2.1,.2,lambda t,o:(Vector((-1.75,.3,.9))*ss((t-.75)/.6),1))
        hero(folder(),.75,(1.75,-.8,2.9),1.8,-.2); tiles(5)
        g=hero(star(),.95,(.1,-1.6,5.4),.9)
    elif n=='bult':
        hero(cloud(),.12,(0,.2,5.0),2.5,0,None,.12)
        for k,x_ in enumerate((-2.1,0,2.1)): hero(clip(k),.35+k*.12,(x_,-1.4,1.7),1.1,-.12*x_,rise(k,3,x_),.08)
    elif n=='silteme': hero(link(),.12,(0,-.6,3.8),3.3,.25); hero(cloud(),.4,(-2.3,.3,6.0),1.0,.2); hero(folder(),.55,(2.35,.1,5.9),1.05,-.25); tiles(4)
    elif n=='kadrlar':
        for k in range(5): hero(clip(k),.12+k*.11,(((k%2)-.5)*2.9,-.3-.25*k,6.0-k*1.05),1.6,.18-.36*(k%2))
        hero(waves(),.75,(2.9,.5,4.0),.8,-.3)
    elif n=='habar':
        hero(bubble(CRE,1.6,1),.12,(-1.1,-.4,5.4),1.45,.15); hero(bubble(BURM,1.6,-1),.4,(1.15,-.7,3.6),1.45,-.15); hero(bubble(CRE,1.3,1),.68,(-1.4,-1.0,2.0),1.2,.15)
        for o,x_ in(((H[0][1]),0),((H[1][1]),1)):
            for k in range(3): d=sphere(.13,GOLD if x_ else BURC,((k-1)*.42,-.36,0),o); d['k']=k
        dots=[x for x in bpy.data.objects if 'k' in x.keys()]; EXTRA.append(lambda t:[setattr(d.location,'z',.13*max(0,math.sin(2*WL*t-d['k']*.7))) for d in dots])
    elif n=='dybys': hero(mic(),.12,(-1.4,-.6,3.6),2.5,.2); hero(phones(),.3,(1.6,-.2,5.1),2.0,-.35); hero(waves(),.5,(1.5,-1.0,2.3),1.35,-.15); tiles(4)
    elif n=='juldyz': hero(star(),.12,(0,-.4,4.2),3.0,.1,None,.35); hero(star(BURM),.4,(-2.3,.2,5.9),1.1); hero(star(CRE),.52,(2.3,.1,5.6),1.25); hero(star(CRE),.64,(-2.1,-.6,2.2),.9); hero(star(BURM),.76,(2.2,-.8,2.0),1.0)
    elif n=='osu':
        e,n_=bars_up(); hero(e,.05,(-.2,-.3,2.6),1.5,.18,None,.08); hero(arrow_up(),.95,(2.4,-.6,6.1),1.25,-.2,lambda t,o:(Vector((0,0,.35*math.sin(WL*t)**2)),1)); hero(coin(),.8,(-2.4,-.6,5.4),1.0,.3)
        EXTRA.append(lambda t:[setattr(g.scale,'z',max(.01,spring((t-.2-.14*k)/.7)*(1+.03*math.sin(WL*t+k)))) for k,g in enumerate(n_)])
    elif n=='aqsha':
        for k,(x_,z_,s_) in enumerate(((0,4.2,2.2),(-2.3,5.7,1.1),(2.3,5.9,1.2),(-2.2,2.4,1.25),(2.2,2.3,1.05))):
            o=coin(); hero(o,.12+.13*k,(x_,-.4-.1*k,z_),s_,0,None,.45)
    elif n=='belgi': hero(check(),.12,(0,-.4,4.1),2.05,.1); tiles(5); hero(star(),.7,(2.3,-.8,5.9),.9)
    elif n=='suraq': hero(question(),.12,(-.1,-.4,3.9),2.5,.1,None,.3); hero(bubble(CRE,1,1),.45,(-2.5,0,5.8),1.0,.25); hero(bubble(GB,1,-1),.6,(2.5,-.2,5.3),1.0,-.25); tiles(4)
    elif n=='jurek':
        hero(heart(),.12,(0,-.4,4.2),2.0,.1,lambda t,o:(Vector((0,0,0)),1+.07*math.sin(2*WL*t)**8+.05*math.sin(2*WL*t+.9)**8))
        for k,(x_,z_) in enumerate(((-2.4,2.0),(2.4,2.3),(-1.9,1.5),(2.0,1.4))): hero(heart(),.45+.1*k,(x_,.2-.8*(k%2),z_),.45,0,rise(k,4,x_*.1))
    elif n=='saat': e,h_=clock(); hero(e,.12,(0,-.4,4.0),2.1,.12,None,.12); EXTRA.append(lambda t:[setattr(h_[1].rotation_euler,'y',WL*t),setattr(h_[0].rotation_euler,'y',.9)]); tiles(5)
    elif n=='syilyq':
        e,g=gift(); hero(e,.12,(0,-.3,2.5),1.75,.35,None,.08); EXTRA.append(lambda t:[setattr(g.location,'z',.52+.55*ss((t-.8)/.4)+.06*math.sin(WL*t)),setattr(g.rotation_euler,'y',.22*ss((t-.8)/.4))])
        for k,(x_,z_,o) in enumerate(((-1.7,5.6,heart()),(0,6.4,star()),(1.8,5.5,coin()))): hero(o,.95+.05*k,(x_,-.3,z_),.8 if k!=1 else 1.2,0,None,.4)
    elif n=='nysana': e,d=target(); hero(e,.12,(0,.2,4.1),2.0,.32,None,.06); hero(d,.5,(.0,-.35,4.1),1.6,.5,lambda t,o:(Vector((1.6,-3.4,.4))*(1-ss((t-.6)/.28)),1),.03); hero(coin(),.75,(-2.5,-.4,6.2),.85,.3); hero(person(GOLD),.85,(2.6,-.6,1.9),.9)
    elif n=='qulyp': e,g=lock(); hero(e,.12,(0,-.4,3.7),2.2,.15); EXTRA.append(lambda t:[setattr(g.location,'z',.45+.32*ss((t-.8)/.3)),setattr(g.rotation_euler,'z',-.6*ss((t-1.0)/.4))]); tiles(5); hero(star(),.9,(2.3,-.8,6.0),.95)
    elif n=='megafon':
        hero(megaphone(),.12,(-.7,-.3,3.9),1.9,-.35)
        for k,(x_,z_,o) in enumerate(((2.3,5.7,bubble(CRE,1,-1)),(2.7,3.9,heart()),(2.1,2.3,star()))): hero(o,.5+.13*k,(x_,-.7,z_),(1.05,.6,1.0)[k],-.2)
    elif n=='ideya': hero(bulb(),.12,(0,-.4,4.0),2.1,.1); hl,hs_=halo('#FFB85A',(3.6,1,3.6)); hl.location=(0,.8,4.6); EXTRA.append(lambda t:setattr(hs_.inputs[1],'default_value',(1.6+.3*math.sin(WL*t))*ss((t-.7)/.25))); hero(star(),.7,(-2.4,-.3,6.0),.85); hero(star(CRE),.8,(2.4,-.3,5.7),.95)
    elif n=='zymyran':
        r=rocket(); r.rotation_euler=(0,.32,0); hero(r,.1,(.1,-.4,4.1),1.95,0,lambda t,o:(Vector((-1.2,0,-4.5))*(1-ss((t-.1)/.8))+Vector((0,0,.18*math.sin(WL*t))),1),.12)
        fl,fs=halo('#FF9A3C',(.9,1,1.7)); fl.location=(-.75,-.5,1.6); fl.rotation_euler=(0,.32,0); EXTRA.append(lambda t:setattr(fs.inputs[1],'default_value',7*ss((t-.6)/.3)*(1+.25*math.sin(5*WL*t)))); tiles(5); hero(star(),.7,(-2.4,-.3,5.9),.9)
    elif n=='klient':
        for k,(x_,y_,z_,s_,m) in enumerate(((0,-.9,3.4,2.2,BURM),(-2.2,.2,3.9,1.65,BURC),(2.2,.2,3.9,1.65,GOLD))): hero(person(m),.12+.16*k,(x_,y_,z_),s_)
        hero(heart(),.65,(1.5,-1.3,6.0),.55,-.1); hero(bubble(CRE,1,1),.75,(-1.7,-.8,6.3),.9,.2)
    elif n=='sebet': hero(bag(),.12,(0,-.4,3.6),2.2,.2); hero(coin(),.5,(-2.4,-.4,5.7),1.0); hero(heart(),.62,(2.4,-.4,5.9),.62); tiles(4)
    elif n=='noutbuk': hero(laptop(),.12,(0,-.3,3.4),1.5,.15,None,.1); hero(play(),.6,(2.4,-.9,6.0),1.0,-.2); hero(star(),.7,(-2.4,-.8,6.1),1.0)
    else: sys.exit('белгісіз көрініс '+n)
scene(NAME)
OFF=Vector((0,6,-30))
bpy.context.view_layer.update()
def full(t):
    for i,p in enumerate(P):
        o=p['o']
        if 'orbit' not in EXTRA or t<.35+.07*i: o.location=OFF; o.scale=(1e-4,)*3; continue
        k=spring((t-.35-.07*i)/.7); rx,ry,rz=p['rot']; out_=cl((t-.35-.07*i)/.4); u=1-(1-out_)**2.2
        if 'orb' in p: th,ax,ay,z=p['orb']; a=th+.13*math.sin(WL*t); rest=Vector((ax*math.cos(a),ay*math.sin(a)-.2,z+.08*math.sin(WL*t+i))); rz+=.25*math.sin(WL*t+i)
        else: rest=p['rest'].copy(); rest.z+=.05*math.sin(WL*t+i)
        o.location=SRC.lerp(rest,u)+Vector((0,-1.2*math.sin(math.pi*out_),0)); o.scale=(max(k,1e-4),)*3; o.rotation_euler=(rx,ry+.04*math.sin(WL*t+i),rz)
    if PHON[0]:
        s,z0,yaw,lit=PHON[0]; k=spring((t-.05)/.75); PH.scale=(max(s*k,1e-4),)*3; PH.location=(0,-.2,z0+.05*math.sin(WL*t)); PH.rotation_euler=(0,0,math.radians(yaw)+.05*math.sin(WL*t)+(1-cl(k))*1.2)
        on=ss((t-.45)/.35)*lit; smx.inputs[0].default_value=1-on; SB.inputs['Emission Strength'].default_value=.62*on
        amp=(1.0*math.exp(-max(t-.6,0)*3.2)*ss((t-.4)/.2)+.05*ss((t-.4)/.4))*lit
        co=[];uv=[]
        for (x,_,z),(u,v,_) in zip(VV,UU):
            r=math.hypot(x,z); ed=ss((SW/2-abs(x))/.3)*ss((SH/2-abs(z))/.3); p_=r*4.6-4*WL*t; k2=amp*ed*math.exp(-r*.18); h=math.sin(p_)*k2; co+=[x,-.09*h-.10*k2-.004,z]; du=.05*math.cos(p_)*k2/(r+.3); uv+=[u+du*x/SW*2.6,v+du*z/SH*2.6,0]
        scr.data.vertices.foreach_set('co',co); UV.data.foreach_set('vector',uv); scr.data.update()
    else: PH.location=OFF; PH.scale=(1e-4,)*3
    for i,(q,o,t0,pos,s,yaw,f,sway) in enumerate(H):
        k=spring((t-t0)/.75)
        if t<=t0: q.location=OFF; q.scale=(1e-4,)*3; continue
        d,m=f(t,o) if f else (Vector((0,0,0)),1)
        q.location=pos+d+Vector((0,0,.09*math.sin(WL*t+i*1.7)-1.2*(1-cl(k)))); q.scale=(max(s*k*m,1e-4),)*3; q.rotation_euler=(0,.05*math.sin(WL*t+i),yaw+sway*math.sin(WL*t+i*1.3)+(1-cl(k))*1.4)
    for x in EXTRA:
        if callable(x): x(t)
    for i,b in enumerate(bars): b.scale.z=WH[i%7]*(.72+.28*math.sin(2*WL*t+i*1.3))
    for mx,b in strip: mx.inputs[0].default_value=0
    for i,(st,a,r) in enumerate(bok): st.inputs[1].default_value=1.7*a*ss((t-.2)/.8)*(.8+.2*math.sin(WL*t+i*2))
    sst.inputs[1].default_value=0; warm.energy=0
c=sc.cycles; sc.render.engine='CYCLES'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=3; c.transparent_max_bounces=16; c.caustics_refractive=False; c.caustics_reflective=False
sc.render.use_persistent_data=True; sc.render.resolution_x=W; sc.render.resolution_y=W*16//9; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.12; sc.render.image_settings.file_format='PNG'
import time as T, json
from bpy_extras.object_utils import world_to_camera_view as wcv
F=[int(round(t*FPS)) for t in times] or list(range(int((IN+LOOP)*FPS))); track={}
for i in F:
    a=T.time(); t=i/FPS; full(t); sc.render.filepath=f'{out}/{NAME}_{i:04d}.png'
    if NAME=='ekran':
        bpy.context.view_layer.update(); M_=scr.matrix_world; track[i]=[[round(v,5) for v in wcv(sc,cam,M_@Vector((sx*SW/2,0,sz*SH/2)))[:2]] for sx,sz in((-1,1),(1,1),(1,-1),(-1,-1))]
    bpy.ops.render.render(write_still=True); print('FRAME',NAME,i,round(T.time()-a,1),flush=True)
if track: json.dump(track,open(f'{out}/ekran.json','w'))
