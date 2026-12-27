# Head v0.3, real dimensions in mm. Local axes: x right, y back, z up; y=0 is the split between the halves; tilt pivot at y=36
from sdf import *
import numpy as np, manifold3d as m3, trimesh, os, sys
CPX,CPZ,YF=79.,39.,-8.8      # phone pocket half sizes, screen plane
YB=6.                        # rear support (with foam)
def outer(q): return su(box(q.t(0,8,0),91,20,50,20),ell(q.t(0,22,0),62,18,38),16)
def pocket(q,y0,y1):
    a,b=np.abs(q.x)-CPX+8,np.abs(q.z)-CPZ+8
    return np.maximum(L(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-8,np.abs(q.y-(y0+y1)/2)-(y1-y0)/2)
VX=[(s*79.1,t*38.6) for s in(1,-1) for t in(1,-1)]
def phone_cutouts(q,d):
    d=np.maximum(d,-box(q.t(-10,-.25,40),20,6.25,2.5,2))          # top edge: power button relief
    d=np.maximum(d,-box(q.t(-22,-.25,-40),36,6.25,2.5,2))         # bottom edge: volume / Bixby relief
    return np.maximum(d,-box(q.t(82,-1.4,0),6.5,7.4,15,2))       # right: USB-C plug and speaker
def front_bezel(q):
    d=np.maximum(outer(q)+.2,q.y+.15)
    d=np.maximum(d,-pocket(q,YF,20))
    g=np.clip((YF-q.y)/3.2,0,1)*3.5                              # window flared for the front camera
    a,b=np.abs(q.x)-(74+g)+8,np.abs(q.z)-(33+g)+8
    d=ss(d,L(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-8,.8)
    d=phone_cutouts(q,d)
    for x,z in VX: d=np.maximum(d,-cy(q.t(x,-3,z),1.25,3.5))
    return ss(d,cx(q.ab().t(92,6,0),25,7),2)
def rear_shell(q):
    o=outer(q); d=np.maximum(o,-(q.y-.15)); d=np.maximum(d,-pocket(q,-20,YB))
    d=ss(d,box(q.t(0,30,-23),38,20,47,8),3)                     # neck recess, open at the bottom
    d=phone_cutouts(q,d)
    k=q.ab(); lug=np.maximum(np.minimum(np.maximum(L(k.y-36,k.z)-11.6,-1e3),box(P(k.x,k.y-22,k.z),60,14,11.6+.0*k.y,1)),np.abs(k.x-30.5)-2.5)
    d=su(d,np.maximum(lug,9-k.y),2)
    d=np.maximum(d,-np.maximum(L(q.y-36,q.z)-2.15,np.abs(q.x+30.5)-4)); d=np.maximum(d,-np.maximum(L(q.y-36,q.z)-4.2,np.abs(q.x-30)-6))
    for a in range(4):
        c,s=np.cos(a*np.pi/2),np.sin(a*np.pi/2)
        d=np.maximum(d,-np.maximum(cap(P(q.x*0,q.y-36,q.z),(0,6*c,6*s),(0,8.8*c,8.8*s),1.1),np.abs(q.x-30.5)-3))
    for x,z in VX: d=np.maximum(d,-cy(q.t(x,10,z),1.7,25)); d=np.maximum(d,-cy(q.t(x,30,z),3.4,22))
    for i in range(4): d=np.maximum(d,-cap(q.ab(),(48+i*6.5,0,-13),(48+i*6.5,0,13),1.5)*1) if False else np.maximum(d,-(np.maximum(L(np.abs(q.x)-(48+i*6.5),np.maximum(np.abs(q.z)-13,0))-1.5,4-q.y)))
    d=np.maximum(d,-box(q.t(0,8,-1),12,8,10,3))                  # cable pass-through
    d=np.maximum(d,-box(q.t(62,8,-34),20,4.5,3,1.5))             # charging cable channel
    d=np.maximum(d,-box(q.t(82,6,-20),4,6.5,16,2)); d=np.maximum(d,-box(q.t(40,12,-34),4,8,3,1.5))
    d=ss(d,cx(q.ab().t(92,6,0),25,7),2)
    d=np.maximum(d,-cx(q.t(-84,3,0),3,7))                        # left ear wiring
    for s in(-7,7): d=np.maximum(d,-cz(q.t(s,10,46),.85,6))
    return d
def ear(q):   # x=0 inner face, +x outwards
    d=cx(q.t(7.5,0,0),23.5,7.5,4); d=np.maximum(d,-np.maximum(np.abs(L(q.y,q.z)-17)-2.4,11.5-q.x))   # light ring groove
    d=su(d,np.maximum(cx(q.t(12.5,0,0),13.2,4,2),-(q.x-6)),.5)
    for r,n in((0,1),(5,6),(9.5,12)):
        for i in range(n): d=np.maximum(d,-np.maximum(L(q.y-r*np.cos(i*2*np.pi/n),q.z-r*np.sin(i*2*np.pi/n))-1.1,3-q.x))
    d=np.maximum(d,-np.maximum(L(q.y,q.z)-12,np.maximum(q.x-13,1.6-q.x))*1)                          # hollow core (weight saving)
    d=np.maximum(d,-np.maximum(L(q.y-2,q.z)-6,q.x-3))
    return d
def light_ring(q): return np.maximum(np.abs(L(q.y,q.z)-17)-2.15,np.abs(q.x)-1.6)
def build(f,bb,h):
    v,t=mesh(f,bb,h);m=m3.Manifold(m3.Mesh(v.astype(np.float32),t.astype(np.uint32)))
    if m.status()!=m3.Error.NoError or m.volume()<0: m=m3.Manifold(m3.Mesh(v.astype(np.float32),t[:,::-1].astype(np.uint32)))
    if m.volume()<0: raise SystemExit("inverted mesh")
    ps=sorted(m.decompose(),key=lambda k:-k.volume());dropped=sum(k.volume() for k in ps[1:]);print("  bodies",len(ps),"dropped mm3",round(dropped,1))
    return ps[0]
def to_trimesh(m): 
    k=m.to_mesh();return trimesh.Trimesh(np.array(k.vert_properties[:,:3]),np.array(k.tri_verts),process=False)
def save(t,path):   # export, reload, and repair if STL rounding opened the mesh
    t.export(path);r=trimesh.load(path)
    if not r.is_watertight:
        import pymeshfix
        x=pymeshfix.MeshFix(np.array(r.vertices),np.array(r.faces));x.repair()
        v,f=(x.points,x.faces) if hasattr(x,"points") else (x.v,x.f)
        r=trimesh.Trimesh(v,np.array(f).reshape(-1,3));r.export(path);r=trimesh.load(path)
    assert r.is_watertight,path
    return r
if __name__=="__main__":
    h=.5;O={}
    for n,f,bb in(("front_bezel",front_bezel,(-93,93,-14,2,-52,52)),("rear_shell",rear_shell,(-93,93,-2,50,-52,52)),("ear",ear,(-6,18,-25,25,-25,25)),("light_ring",light_ring,(-3,3,-20,20,-20,20))):
        O[n]=build(f,bb,.4 if n in("ear","light_ring") else h);t=to_trimesh(O[n]);print(n,t.extents.round(1),"watertight",t.is_watertight,"cm3",round(t.volume/1000,1),"area cm2",round(t.area/100),"triangles",len(t.faces))
    K=lambda sx,sy,sz,c:m3.Manifold.cube((sx,sy,sz),True).translate(c)
    I=lambda a,b:round((a^b).volume(),1)
    for th,w,l in((9.5,71,150),(11,73,153),(13,76,156)):
        ph=m3.Manifold.batch_hull([m3.Manifold.cylinder(th,8,8,64,True).rotate((90,0,0)).translate((sx*(l/2-8),YF+th/2+.02,sz*(w/2-8))) for sx in(1,-1) for sz in(1,-1)]);print("phone",l,w,th,"front",I(O["front_bezel"],ph),"rear",I(O["rear_shell"],ph),"foam gap behind",round(YB-(YF+th),1),"side gaps",round(CPX-l/2,1),round(CPZ-w/2,1))
    print("front/rear",I(O["front_bezel"],O["rear_shell"]))
    eR=O["ear"].translate((85.1,6,0));eL=O["ear"].mirror((1,0,0)).translate((-85.1,6,0))
    print("ear",I(eR,O["rear_shell"]),I(eL,O["rear_shell"]),I(eR,O["front_bezel"]),"ring",I(O["light_ring"].translate((13.2,0,0)),O["ear"]))
    # front camera corridor: 4 mm from the phone top edge, 68.6x54.2 degree view
    x0=-73.85+4
    for zc in(8,14,20):
        A=[(x0+sx*d*np.tan(np.radians(34.3)),YF-d,zc+sz*d*np.tan(np.radians(27.1))) for d in(.02,3.6) for sx in(-1,1) for sz in(-1,1)]
        print("camera view, z",zc,"blocked mm3",I(m3.Manifold.hull_points(A),O["front_bezel"]))
    # head tilt against the neck (v0.2 section)
    AZ0=0
    nk=m3.Manifold.batch_hull([K(38,18,1,(-8,36,19)),K(38,28,1,(-8,36,8)),K(38,28,1,(-8,36,-30))])+K(38,36,24,(-8,40,-42))
    for a in(-10,0,15,30):
        r=O["rear_shell"].translate((0,-36,0)).rotate((a*-1.,0,0)).translate((0,36,0)); print("angle",a,"neck collision",I(r,nk))
    os.makedirs("stl",exist_ok=True)
    for n,rot in(("front_bezel",(-90,0,0)),("rear_shell",(90,0,0)),("ear",(0,-90,0)),("light_ring",(0,90,0))):
        t=to_trimesh(O[n].simplify(.03).rotate(rot));t.apply_translation(-t.bounds[0]);q={"ear":2,"light_ring":2}.get(n,1);t=save(t,f"stl/head_{n}_x{q}.stl")
        fz=t.face_normals[:,2];lo=t.triangles_center[:,2]<.05;print(n,"print size",t.extents.round(1),"bed contact cm2",round(t.area_faces[lo].sum()/100,1))
    import pickle;pickle.dump({n:to_trimesh(m) for n,m in O.items()},open("head.pkl","wb"))
