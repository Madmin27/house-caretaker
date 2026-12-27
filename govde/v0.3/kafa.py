# Kafa v0.3 - gercek olculer. Yerel eksen: x sag, y arkaya, z yukari; y=0 iki yarinin birlesimi; mil y=36
from sdf import *
import numpy as np, manifold3d as m3, trimesh, os, sys
CPX,CPZ,YF=79.,39.,-8.8      # telefon cebi yari olculeri, ekran duzlemi
YB=6.                        # arka dayama (sunger ile)
def dis(q): return su(box(q.t(0,8,0),91,20,50,20),ell(q.t(0,22,0),62,18,38),16)
def cep(q,y0,y1):
    a,b=np.abs(q.x)-CPX+8,np.abs(q.z)-CPZ+8
    return np.maximum(L(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-8,np.abs(q.y-(y0+y1)/2)-(y1-y0)/2)
VX=[(s*79.1,t*38.6) for s in(1,-1) for t in(1,-1)]
def kesikler(q,d):
    d=np.maximum(d,-box(q.t(-10,-.25,40),20,6.25,2.5,2))          # ust kenar: guc tusu boslugu
    d=np.maximum(d,-box(q.t(-22,-.25,-40),36,6.25,2.5,2))         # alt kenar: ses / Bixby
    return np.maximum(d,-box(q.t(82,-1.4,0),6.5,7.4,15,2))       # sag: USB-C fis ve hoparlor
def on(q):
    d=np.maximum(dis(q)+.2,q.y+.15)
    d=np.maximum(d,-cep(q,YF,20))
    g=np.clip((YF-q.y)/3.2,0,1)*3.5                              # kameraya dogru acilan pencere
    a,b=np.abs(q.x)-(74+g)+8,np.abs(q.z)-(33+g)+8
    d=ss(d,L(np.maximum(a,0),np.maximum(b,0))+np.minimum(np.maximum(a,b),0)-8,.8)
    d=kesikler(q,d)
    for x,z in VX: d=np.maximum(d,-cy(q.t(x,-3,z),1.25,3.5))
    return ss(d,cx(q.ab().t(92,6,0),25,7),2)
def arka(q):
    o=dis(q); d=np.maximum(o,-(q.y-.15)); d=np.maximum(d,-cep(q,-20,YB))
    d=ss(d,box(q.t(0,30,-23),38,20,47,8),3)                     # boyun yuvasi, altta acik
    d=kesikler(q,d)
    k=q.ab(); lug=np.maximum(np.minimum(np.maximum(L(k.y-36,k.z)-11.6,-1e3),box(P(k.x,k.y-22,k.z),60,14,11.6+.0*k.y,1)),np.abs(k.x-30.5)-2.5)
    d=su(d,np.maximum(lug,9-k.y),2)
    d=np.maximum(d,-np.maximum(L(q.y-36,q.z)-2.15,np.abs(q.x+30.5)-4)); d=np.maximum(d,-np.maximum(L(q.y-36,q.z)-4.2,np.abs(q.x-30)-6))
    for a in range(4):
        c,s=np.cos(a*np.pi/2),np.sin(a*np.pi/2)
        d=np.maximum(d,-np.maximum(cap(P(q.x*0,q.y-36,q.z),(0,6*c,6*s),(0,8.8*c,8.8*s),1.1),np.abs(q.x-30.5)-3))
    for x,z in VX: d=np.maximum(d,-cy(q.t(x,10,z),1.7,25)); d=np.maximum(d,-cy(q.t(x,30,z),3.4,22))
    for i in range(4): d=np.maximum(d,-cap(q.ab(),(48+i*6.5,0,-13),(48+i*6.5,0,13),1.5)*1) if False else np.maximum(d,-(np.maximum(L(np.abs(q.x)-(48+i*6.5),np.maximum(np.abs(q.z)-13,0))-1.5,4-q.y)))
    d=np.maximum(d,-box(q.t(0,8,-1),12,8,10,3))                  # kablo gecisi
    d=np.maximum(d,-box(q.t(62,8,-34),20,4.5,3,1.5))             # sarj kablosu kanali
    d=np.maximum(d,-box(q.t(82,6,-20),4,6.5,16,2)); d=np.maximum(d,-box(q.t(40,12,-34),4,8,3,1.5))
    d=ss(d,cx(q.ab().t(92,6,0),25,7),2)
    d=np.maximum(d,-cx(q.t(-84,3,0),3,7))                        # sol kulak kablosu
    for s in(-7,7): d=np.maximum(d,-cz(q.t(s,10,46),.85,6))
    return d
def kulak(q):   # x=0 ic yuz, +x disari
    d=cx(q.t(7.5,0,0),23.5,7.5,4); d=np.maximum(d,-np.maximum(np.abs(L(q.y,q.z)-17)-2.4,11.5-q.x))   # isik halkasi kanali
    d=su(d,np.maximum(cx(q.t(12.5,0,0),13.2,4,2),-(q.x-6)),.5)
    for r,n in((0,1),(5,6),(9.5,12)):
        for i in range(n): d=np.maximum(d,-np.maximum(L(q.y-r*np.cos(i*2*np.pi/n),q.z-r*np.sin(i*2*np.pi/n))-1.1,3-q.x))
    d=np.maximum(d,-np.maximum(L(q.y,q.z)-12,np.maximum(q.x-13,1.6-q.x))*1)                          # ic bosluk (hafif)
    d=np.maximum(d,-np.maximum(L(q.y-2,q.z)-6,q.x-3))
    return d
def halka(q): return np.maximum(np.abs(L(q.y,q.z)-17)-2.15,np.abs(q.x)-1.6)
def yap(f,bb,h):
    v,t=mesh(f,bb,h);m=m3.Manifold(m3.Mesh(v.astype(np.float32),t.astype(np.uint32)))
    if m.status()!=m3.Error.NoError or m.volume()<0: m=m3.Manifold(m3.Mesh(v.astype(np.float32),t[:,::-1].astype(np.uint32)))
    if m.volume()<0: raise SystemExit("ters")
    ps=sorted(m.decompose(),key=lambda k:-k.volume());at=sum(k.volume() for k in ps[1:]);print("  parca",len(ps),"atilan mm3",round(at,1))
    return ps[0]
def tm(m): 
    k=m.to_mesh();return trimesh.Trimesh(np.array(k.vert_properties[:,:3]),np.array(k.tri_verts),process=False)
if __name__=="__main__":
    h=.5;O={}
    for n,f,bb in(("on_cerceve",on,(-93,93,-14,2,-52,52)),("arka_kabuk",arka,(-93,93,-2,50,-52,52)),("kulak",kulak,(-6,18,-25,25,-25,25)),("isik_halkasi",halka,(-3,3,-20,20,-20,20))):
        O[n]=yap(f,bb,.4 if n in("kulak","isik_halkasi") else h);t=tm(O[n]);print(n,t.extents.round(1),"kapali",t.is_watertight,"cm3",round(t.volume/1000,1),"alan cm2",round(t.area/100),"ucgen",len(t.faces))
    K=lambda sx,sy,sz,c:m3.Manifold.cube((sx,sy,sz),True).translate(c)
    I=lambda a,b:round((a^b).volume(),1)
    for th,w,l in((9.5,71,150),(11,73,153),(13,76,156)):
        ph=m3.Manifold.batch_hull([m3.Manifold.cylinder(th,8,8,64,True).rotate((90,0,0)).translate((sx*(l/2-8),YF+th/2+.02,sz*(w/2-8))) for sx in(1,-1) for sz in(1,-1)]);print("telefon",l,w,th,"on",I(O["on_cerceve"],ph),"arka",I(O["arka_kabuk"],ph),"arkada sunger payi",round(YB-(YF+th),1),"yanlarda",round(CPX-l/2,1),round(CPZ-w/2,1))
    print("on/arka",I(O["on_cerceve"],O["arka_kabuk"]))
    eR=O["kulak"].translate((85.1,6,0));eL=O["kulak"].mirror((1,0,0)).translate((-85.1,6,0))
    print("kulak",I(eR,O["arka_kabuk"]),I(eL,O["arka_kabuk"]),I(eR,O["on_cerceve"]),"halka",I(O["isik_halkasi"].translate((13.2,0,0)),O["kulak"]))
    # on kamera koridoru: ekran ust kenarindan 4 mm, konik gorus 68.6x54.2
    x0=-73.85+4
    for zc in(8,14,20):
        A=[(x0+sx*d*np.tan(np.radians(34.3)),YF-d,zc+sz*d*np.tan(np.radians(27.1))) for d in(.02,3.6) for sx in(-1,1) for sz in(-1,1)]
        print("kamera gorusu, z",zc,"engel mm3",I(m3.Manifold.hull_points(A),O["on_cerceve"]))
    # boyun (v0.2 kesiti) ile bas donusu
    AZ0=0
    nk=m3.Manifold.batch_hull([K(38,18,1,(-8,36,19)),K(38,28,1,(-8,36,8)),K(38,28,1,(-8,36,-30))])+K(38,36,24,(-8,40,-42))
    for a in(-10,0,15,30):
        r=O["arka_kabuk"].translate((0,-36,0)).rotate((a*-1.,0,0)).translate((0,36,0)); print("aci",a,"boyun carpisma",I(r,nk))
    os.makedirs("stl",exist_ok=True)
    for n,rot in(("on_cerceve",(-90,0,0)),("arka_kabuk",(90,0,0)),("kulak",(0,-90,0)),("isik_halkasi",(0,90,0))):
        t=tm(O[n].simplify(.03).rotate(rot));t.apply_translation(-t.bounds[0]);q={"kulak":2,"isik_halkasi":2}.get(n,1);t.export(f"stl/kafa_{n}_x{q}.stl")
        fz=t.face_normals[:,2];lo=t.triangles_center[:,2]<.05;print(n,"baski",t.extents.round(1),"tabla cm2",round(t.area_faces[lo].sum()/100,1))
    import pickle;pickle.dump({n:tm(m) for n,m in O.items()},open("kafa.pkl","wb"))
