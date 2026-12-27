# Ev robotu govde v0.2 (mm; -y on, z yukari, z=0 zemin)
import cadquery as cq, math
B=lambda x0,x1,y0,y1,z0,z1: cq.Workplane("XY").box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
CZ=lambda x,y,z0,z1,r: cq.Workplane("XY").circle(r).extrude(z1-z0).translate((x,y,z0))
CX=lambda y,z,x0,x1,r: cq.Workplane("YZ").circle(r).extrude(x1-x0).translate((x0,y,z))
def mir(f):  # +x tanimi iki tarafa
    return f.union(f.mirror("YZ"))
RW=40.; YA=-35.; ZA=40.; HW=72.; WX=75.; WW=22.; ZS=54.; TS=4.; ZT=83.; AY=20.; AZ=137.; CY=68.
def octo(hx,y0,y1,c0,c1):
    return [(-hx+c0,y0),(hx-c0,y0),(hx,y0+c0),(hx,y1-c1),(hx-c1,y1),(-hx+c1,y1),(-hx,y1-c1),(-hx,y0+c0)]
prism=lambda p,z0,z1: cq.Workplane("XY").polyline(p).close().extrude(z1-z0).translate((0,0,z0))
prof=lambda p,hx: cq.Workplane("YZ").polyline(p).close().extrude(2*hx).translate((-hx,0,0))
def loft(p,z0,q,z1): return cq.Workplane("XY",origin=(0,0,z0)).polyline(p).close().workplane(offset=z1-z0).polyline(q).close().loft(ruled=True)
# ---- 1 on tekne
o=prof([(-62,20),(-82,42),(-82,ZS),(26,ZS),(26,20)],HW).intersect(prism(octo(HW,-82,26,14,.01),0,60)).edges("|Y and <Z").chamfer(5)
i=prof([(-60.5,23),(-79,43.2),(-79,ZS+1),(23,ZS+1),(23,23)],HW-4).intersect(prism(octo(HW-4,-79,23,13,.01),0,60)).edges("|Y and <Z").chamfer(3.2)
t=o.cut(i)
POST=[(62,-60),(63,19)]
for x,y in POST: t=t.union(mir(CZ(x,y,22,ZS,4.6)).intersect(o))
sad=B(12,15,-52,-19,21,40).union(B(38,41,-52,-19,21,40)); t=t.union(mir(sad))
t=t.cut(mir(CX(YA,ZA,-1,68,12.75)))                       # motor hacmi
t=t.cut(mir(CX(YA,ZA,67,HW+1,4.2)))
for s in(-8.5,8.5): t=t.cut(mir(CX(YA+s,ZA,67,HW+1,1.7)))
for x,y in POST: t=t.cut(mir(CZ(x,y,ZS-14,ZS+1,1.25)))
t=t.cut(B(-55,55,-18.5,20,10,30))                          # batarya kapagi agzi
for x in(-60,60): t=t.union(CZ(x,1,22,34,4.5)).cut(CZ(x,1,19,32,1.25))
t=t.cut(B(-6,6,-85,-78,44,51)).cut(mir(B(14,56,-85,-78,44.5,51.5)))   # on goz + isik cizgisi
for x in(-10,10): t=t.cut(cq.Workplane("XZ").circle(.9).extrude(8).translate((x,-77,47.5)))
def egik(x0,x1,h):  # ucurum sensoru: egimli yuzeye dik
    a=math.degrees(math.atan2(20,22))
    return cq.Workplane("XY").box(x1-x0,20,h).rotate((0,0,0),(1,0,0),90-(90-a)-90+90).translate(((x0+x1)/2,-71.5,31))
n=cq.Vector(0,-22,-20).normalized()
pl=lambda x:cq.Plane(origin=(x,-72+10*-n.y*-1*-1,31-10*n.z),xDir=(1,0,0),normal=n.toTuple())
def delik(x):
    P=cq.Plane(origin=(x,-72-12*n.y,31-12*n.z),xDir=(1,0,0),normal=n.toTuple())
    return cq.Workplane(P).rect(11,6).extrude(24).union(cq.Workplane(P).pushPoints([(-10,0),(10,0)]).circle(.9).extrude(24))
t=t.cut(delik(42)).cut(delik(-42))
tekne=t
# ---- 2 batarya kapagi
bk=B(-66,66,-22,24,17.4,20).edges("|Z").chamfer(4)
for x in(-60,60): bk=bk.cut(CZ(x,1,10,30,1.7))
for x in range(-45,46,15): bk=bk.cut(B(x-2,x+2,-12,14,10,30))
# ---- 3 ana plaka
OUT=octo(HW,-82,95,14,22)
s=prism(OUT,ZS,ZS+TS)
NK=[(28,4),(28,37)]; HK=[(58,-53),(58,72)]
s=s.union(mir(B(48,51,-45,60,ZS+TS-.1,ZS+TS+4)))
for x,y in POST: s=s.cut(mir(CZ(x,y,50,70,1.7))).cut(mir(CZ(x,y,ZS+TS-1.8,70,3.2)))
for x,y in NK+HK: s=s.cut(mir(CZ(x,y,50,70,1.7)))
s=s.cut(B(-22,22,-12,0,50,70)).cut(mir(B(36,46,-14,2,50,70)))      # kablo gecisleri
for a in(45,135):
    s=s.cut(cq.Workplane("XY").pushPoints([(18,0),(-18,0)]).slot2D(13,4.4).extrude(20).rotate((0,0,0),(0,0,1),a).translate((0,CY,50)))
for x in(-14,14):
  for y in(CY-12,CY+12): s=s
plaka=s
# ---- 4 kaput
TOP=octo(58,-54,78,12,16)
h=loft(OUT,ZS+TS,TOP,ZT).cut(loft(octo(HW-3,-79,92,12.8,20.8),ZS+TS-.01,octo(55.2,-51.2,75.2,10.8,14.8),ZT-3.2))
for x,y in NK+HK: h=h.union(mir(CZ(x,y,ZS+TS,ZT-1,4.8)).intersect(loft(OUT,ZS+TS,TOP,ZT)))
for x,y in NK: h=h.cut(mir(CZ(x,y,50,100,1.25)))
for x,y in HK: h=h.cut(mir(CZ(x,y,50,ZS+TS+13,1.25)))
h=h.cut(B(-9,9,13,27,70,100))
# kaput cizgileri: V panjur ve yan solungaclar
for k in range(3):
    y=-20-10*k; w=30-7*k
    v=cq.Workplane("XY").polyline([(0,y-9),(w,y),(w,y+3.4),(0,y-5.6),(-w,y+3.4),(-w,y)]).close().extrude(30).translate((0,0,ZT-1.2)); h=h.cut(v)
for k in range(4): h=h.cut(mir(cq.Workplane("YZ").polyline([(38+k*9,64),(42+k*9,64),(47+k*9,75),(43+k*9,75)]).close().extrude(40).translate((45,0,0))))
h=h.cut(B(-20,20,86,100,62,71))                                       # arka anahtar / sarj yuvasi
for x,y in((-20,58),(20,58),(-20,72),(20,72)): h=h.cut(CZ(x,y,70,100,1.25))     # ileride kol icin 4 delik
kaput=h
# ---- 5 boyun (servo MG996R olculu)
XS=11.
wall=lambda x0,x1: cq.Workplane("YZ").polyline([(AY-14,ZT),(AY+22,ZT),(AY+22,ZT+16),(AY+14,AZ+8),(AY+9,AZ+19.5),(AY-9,AZ+19.5),(AY-14,AZ+8)]).close().extrude(x1-x0).translate((x0,0,0))
nk=B(-34,34,AY-22,AY+23,ZT,ZT+4).edges("|Z").chamfer(5).union(wall(XS-4,XS)).union(wall(-27.,-23.)).union(B(-25,XS-1,AY+11.6,AY+14.6,ZT,AZ-6))
nk=nk.cut(B(XS-5,XS+1,AY-10.3,AY+10.3,AZ-30.9,AZ+10.6))
for dy in(-5,5):
    for dz in(14.6,-34.9): nk=nk.cut(CX(AY+dy,AZ+dz,XS-5,XS+1,1.9))
nk=nk.cut(CX(AY,AZ,-30,-20,2.15)).cut(B(-9,6,13,27,ZT-1,ZT+5))
for x,y in NK: nk=nk.cut(mir(CZ(x,y,ZT-1,ZT+5,1.7)))
nk=nk.cut(B(-18,2,AY+10,AY+16,ZT+12,ZT+30))
boyun=nk
# ---- bas: yerel eksen (x, v yukari, w arkaya); mil v=38, w=26
VA,WA=38.,31.
L=lambda x0,x1,v0,v1,w0,w1: B(x0,x1,w0,w1,v0,v1)
def yer(p,th=0.): return p.translate((0,AY-WA,AZ-VA)).rotate((0,AY,AZ),(1,AY,AZ),-th)
pw=lambda pts,w0,w1: cq.Workplane("XZ").polyline(pts).close().extrude(-(w1-w0)).translate((0,w0,0))
PT=3.5; PH=73.
f=pw([(-79.5,-6),(73,-6),(73,30),(100,62),(103,97),(90,84),(72,66),(-72,66),(-90,84),(-103,97),(-100,62),(-79.5,36)],0,PT)
for x0,x1 in((-70,-54),(15,70)): f=f.union(L(x0,x1,-6,0,-17,1)).union(L(x0,x1,-6,6,-17,-13.5))
f=f.union(L(-79.5,-76.5,-6,30,-17,1))
hexo=lambda x,v,r: cq.Workplane("XZ").polygon(6,2*r).extrude(-30).translate((x,-10,v))
for x,v,r in((-55,18,9),(-55,36,7),(0,22,0),(0,52,0)):
    if r: f=f.cut(hexo(x,v,r))
f=f.cut(hexo(0,24,10)).cut(hexo(0,48,10))
for sx in(1,-1): f=f.cut(pw([(sx*81,50),(sx*93,64),(sx*95,79),(sx*82,68)],-1,PT+1))
hol=lambda x,v,r,w0=-20,w1=20: cq.Workplane("XZ").circle(r).extrude(-(w1-w0)).translate((x,w0,v))
YV=[(22,18),(22,58)]
for x,v in YV: f=f.cut(mir(hol(x,v,1.7,-1,6))).cut(mir(hol(x,v,3.2,-1,1.8)))
SX=(50,63); SV=(46,58); CXS=54.
nut=lambda x,v: cq.Workplane("XZ").polygon(6,6.6).extrude(-2.5).translate((x,-.01,v))
for x in SX: f=f.cut(hol(x,14,1.7,-1,6)).cut(nut(x,14))
for v in SV: f=f.cut(mir(hol(CXS,v,1.7,-1,6))).cut(mir(nut(CXS,v)))
cerceve=f
y=L(-33,33,12,64,PT,PT+4).edges("|Y").chamfer(5)
def kol(x0,x1):
    q=cq.Workplane("YZ").polyline([(PT+3,18),(PT+3,58),(WA+4,VA+11),(WA+4,VA-11)]).close().extrude(x1-x0).translate((x0,0,0))
    return q.union(CX(WA,VA,x0,x1,11.6))
y=y.union(kol(28,33)).union(kol(-33,-28))
y=y.cut(CX(WA,VA,-34,-27,2.15)).cut(CX(WA,VA,27,34,4.2))
for a in range(4):
    c,d=math.cos(a*math.pi/2),math.sin(a*math.pi/2)
    y=y.cut(cq.Workplane("YZ").slot2D(5,2.2,a*90).extrude(9).translate((26,WA+7.4*c,VA+7.4*d)))
for x,v in YV: y=y.cut(mir(hol(x,v,1.25,0,12)))
y=y.cut(L(-15,15,24,52,0,12)); catal=y
def kizak(dx=0):
    X=76.5+dx; q=L(X-34,X+3,6,22,PT+.2,PT+3.2).union(L(X,X+3,8,18,-17,PT+3.2)).union(L(X-3,X+3,8,18,-17,-13.5))
    for x in SX: q=q.cut(cq.Workplane("XZ").slot2D(11.4,3.4).extrude(-8).translate((x+dx-1,PT-1,14)))
    return q
def tirnak(dv=0,sx=1):
    H=PH+dv; q=L(CXS-9,CXS+9,H-36,H+3,PT+.2,PT+3.2).union(L(CXS-9,CXS+9,H,H+3,-17,PT+3.2)).union(L(CXS-9,CXS+9,H-3,H+3,-17,-13.5))
    for v in SV: q=q.cut(cq.Workplane("XZ").slot2D(11.4,3.4,90).extrude(-8).translate((CXS,PT-1,v+dv-1)))
    return q if sx>0 else q.mirror("YZ")
# ---- teker: jant (yerel: x=0 ic yuz) + TPU lastik
j=CX(0,0,0,WW,36).cut(CX(0,0,-1,WW+1,31.5)).union(CX(0,0,0,WW,13))
for a in range(5):
    sp=cq.Workplane("YZ").polyline([(10,-5),(33,-1),(33,9),(10,5)]).close().extrude(WW-3).rotate((0,0,0),(1,0,0),72*a); j=j.union(sp)
j=j.union(CX(0,0,WW/2-1.5,WW/2+1.5,36.8).cut(CX(0,0,0,WW,33)))
j=j.cut(CX(0,0,-1,10,8.2)).cut(cq.Workplane("YZ").polygon(6,12.3/math.cos(math.pi/6)).extrude(9).translate((9.9,0,0))).cut(CX(0,0,10,30,2.2)).cut(CX(0,0,20.4,30,4.6))
jant=j
l=CX(0,0,0,WW,RW).cut(CX(0,0,-1,WW+1,36.05)).cut(CX(0,0,WW/2-1.6,WW/2+1.6,36.9))
for a in range(20):
    for x0,sg in((-1,1),(WW/2,-1)):
        g=cq.Workplane("XY").polyline([(0,-1.5),(12,2.5*sg-1.5),(12,2.5*sg+1.5),(0,1.5)]).close().extrude(5).translate((x0,1.2*(1-sg),RW-1.8)).rotate((0,0,0),(1,0,0),18*a); l=l.cut(g)
lastik=l
ara=B(-20,20,CY-20,CY+20,0,2)
for a in(45,135): ara=ara.cut(cq.Workplane("XY").pushPoints([(18,0),(-18,0)]).slot2D(13,4.4).extrude(9).rotate((0,0,0),(0,0,1),a).translate((0,CY,-3)))
PARCA={"01_on_tekne":(tekne,1),"02_batarya_kapagi":(bk,1),"03_ana_plaka":(plaka,1),"04_kaput":(kaput,1),"05_boyun":(boyun,1),"06_bas_cercevesi":(cerceve,1),"07_bas_catali":(catal,1),"08_yan_kizak":(kizak(),1),"09_ust_tirnak":(tirnak(),2),"10_jant":(jant,2),"11_lastik_TPU":(lastik,2),"12_arka_teker_ara_plaka":(ara,2)}
if __name__=="__main__":
    for n,(p,q) in PARCA.items():
        v=p.val();b=p.combine().val().BoundingBox();print(n,q,[round(k,1) for k in(b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)],"kati",len(p.solids().vals()),v.isValid(),round(sum(s.Volume() for s in p.solids().vals())/1000,1))
