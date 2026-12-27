from body import *
import numpy as np,pickle
def I(a,b): return round(sum(s.Volume() for s in a.intersect(b).solids().vals()),1)
P={k[3:]:v[0] for k,v in PARTS.items() if k[:2] in("01","02","03","04","05")}
motor=CX(YA,ZA,47,68,12.5).union(CX(YA,ZA,7.3,47,12.2)).union(CX(YA,ZA,68,70.5,3.5)).union(CX(YA,ZA,68,80.1,2))
battery=B(-53,53,-17.5,16.5,20.2,46.5); esp=B(-32,32,-34,-6,63,80); esp2=None
esp=B(-30,34,43,71,59,79); tb=B(-55,-33,40,61,59,70); dc=B(-45,-3,-38,-17,63,77)
servo=B(-16.5,XS+10.5,AY-10,AY+10,AZ-30.5,AZ+10.2).union(B(XS,XS+2.5,AY-10,AY+10,AZ-37.4,AZ+17.2)).union(CX(AY,AZ,XS+10,XS+16.9,10))
caster=CZ(0,CY,30,54,41).cut(CZ(0,CY,29,60,8)).union(CZ(0,CY,0,54,20))   # volume swept by the caster (upper half)
caster=CZ(0,CY,0,50,41).union(B(-19,19,CY-19,CY+19,50,54))
wheel=lambda: rim.union(tire).translate((WX,YA,ZA))
wheels=mir(CX(YA,ZA,WX,WX+WW,RW)); coupler=CX(YA,ZA,72.2,WX+9.5,7.5)
phone=L(-76.4,76.4,.1,PH-.1,-11.1,-.1)
X={"motor":mir(motor),"battery":battery,"esp":esp,"driver":tb,"dcdc":dc,"servo":servo,"caster":caster,"wheels":wheels}
for a,x in X.items(): print(a,{n:I(p,x) for n,p in P.items()})
ks=list(P)
for a in range(5):
    for b in range(a):
        r=I(P[ks[a]],P[ks[b]]); 
        if r: print("parts!!",ks[a],ks[b],r)
xs=list(X)
for a in range(len(xs)):
    for b in range(a):
        r=I(X[xs[a]],X[xs[b]])
        if r: print("components!!",xs[a],xs[b],r)
print("gap between motors",2*7.3)
head={"head_frame":head_frame,"head_yoke":head_yoke,"side_slider":side_slider(),"clip_r":top_clip(),"clip_l":top_clip(0,-1),"phone":phone}
bn=list(head)
for a in range(6):
    for b in range(a):
        r=I(head[bn[a]],head[bn[b]])
        if r: print("head!!",bn[a],bn[b],r)
for d in(-3,5): print("side_slider",d,I(side_slider(d),head_frame),I(side_slider(d),head_yoke),"top_clip",I(top_clip(d*.8),head_frame),I(top_clip(d*.8),head_yoke))
fixed={**P,"servo":servo.cut(CX(AY,AZ,XS+10,XS+30,30)),"wheels":wheels}
for th in(-10,-5,0,8,15,22,30):
    r={}
    for n,p in head.items():
        q=place_head(p,th)
        for m,s in fixed.items():
            v=I(q,s)
            if v: r[n+"/"+m]=v
    print("head angle",th,r or "clear")
print("positive control",I(place_head(head_frame,60),hood),I(P["front_tub"],mir(motor).translate((3,0,0))))
rho={"front_tub":1.27,"battery_door":1.27,"main_plate":1.27,"hood":1.27,"neck":1.27}
f=.75
M=[]
def add_mass(m,c,label): M.append((m,np.array(c),label))
for n,p in P.items(): v=p.val(); add_mass(v.Volume()/1000*1.27*f,v.Center().toTuple(),n)
for n in("head_frame","head_yoke","side_slider","clip_r","clip_l"): v=place_head(head[n]).val(); add_mass(v.Volume()/1000*1.27*f,v.Center().toTuple(),"head")
add_mass(200,place_head(phone).val().Center().toTuple(),"head"); add_mass(200,(0,YA,ZA),"motor");add_mass(190,(0,0,33),"bat");add_mass(55,(0,AY,AZ-10),"servo")
add_mass(2*(49.8*1.27*.7+17.8*1.2+12),(0,YA,ZA),"wheels");add_mass(90,(0,CY,28),"caster");add_mass(110,(0,40,68),"electronics+wiring");add_mass(60,(0,10,60),"screws")
m=sum(a for a,_,_ in M);c=sum(a*b for a,b,_ in M)/m
hb=[(a,b) for a,b,n in M if n=="head"];mh=sum(a for a,_ in hb);ch=sum(a*b for a,b in hb)/mh
WBASE=CY-YA;front_share=(CY-c[1])/WBASE
print("mass g",round(m),"CoG",c.round(1),"front axle %",round(front_share*100),"front margin",round(c[1]-YA,1),"forward tip g",round((c[1]-YA)/c[2],2),"backward",round((CY-c[1])/c[2],2))
d=(WX+WW/2)*front_share   # 3-point support: half width at the CoG
nx=np.hypot(WX+WW/2,WBASE);side_margin=front_share*(WX+WW/2)*WBASE/nx;print("side tip margin",round(side_margin,1),"mm ->",round(side_margin/c[2],2),"g, static angle",round(np.degrees(np.arctan(side_margin/c[2]))))
print("head mass",round(mh),"relative to pivot",(ch-np.array([0,AY,AZ])).round(1),"torque kgf.cm",round(mh/1000*np.hypot(*(ch-np.array([0,AY,AZ]))[1:])/10,2))
load=m/1000*front_share/2
for hh in(5,10,15): print("threshold",hh,"mm: per motor",round(load*np.sqrt(40**2-(40-hh)**2)/10,2),"kgf.cm of 6 stall; friction needed",round(np.tan(np.arccos((40-hh)/40)),2),"horizontal force on 40mm caster",round(m/1000*(1-front_share)*np.tan(np.arccos((20-hh)/20)),2),"kgf")
print("no-load speed",round(128*np.pi*80/60),"loaded ~",round(100*np.pi*80/60),"mm/s")
for th in(-10,0,20):
    q=place_head(L(-72,-70,54,55,-11,-10.9),th).val().Center();e=th-27.1
    print("head",th,"camera y,z",round(q.y),round(q.z),"nearest visible floor (from nose)",round(q.z/np.tan(np.radians(-e))-(q.y+82)) if e<0 else None,"mm; upper limit",th+27.1)
G=(.16,.18,.22);O=(.96,.42,.08);K=(.09,.09,.1);Gr=(.55,.58,.62)
A=lambda p:p.translate((WX,YA,ZA))
wheel_r=lambda p:A(p).val();wheel_l=lambda p:A(p).mirror("YZ").val()
screen=L(-73,73,1.5,PH-1.5,-11.3,-11.1)
def eye(x): return cq.Workplane("XZ").ellipse(9,14).extrude(.3).translate((x,-11.3,42))
smile=cq.Workplane("XZ").ellipse(13,7).extrude(.3).cut(L(-20,20,1,20,-5,5)).cut(cq.Workplane("XZ").ellipse(10.5,4.5).extrude(1)).translate((0,-11.3,22))
TH=8
SH=[(tub.val(),G),(battery_door.val(),G),(main_plate.val(),O),(hood.val(),(.88,.89,.91)),(neck.val(),G)]
SH+=[(place_head(q,TH).val(),k) for q,k in((head_frame,O),(head_yoke,G),(side_slider(),G),(top_clip(),G),(top_clip(0,-1),G),(phone,K),(screen,(.03,.04,.09)),(eye(-27),(.3,.95,1)),(eye(27),(.3,.95,1)),(smile,(.3,.95,1)))]
SH+=[(fn(p),k) for fn in(wheel_r,wheel_l) for p,k in((rim,O),(tire,K))]
SH+=[(mir(motor).val(),Gr),(battery.val(),(.2,.4,.75)),(servo.val(),(.1,.1,.12)),(CX(CY+16,20,-9,9,20).val(),K),(B(-19,19,CY-19,CY+19,50,54).val(),Gr),(mir(B(15,55,-81,-79,45,51)).val(),(.3,.95,1)),(B(-5,5,-81,-79,44.5,50.5).val(),(.1,.1,.35))]
out=[]
for s,k in SH:
    v,t=s.tessellate(.12,.25);v=np.array([p.toTuple() for p in v]);out.append((v[np.array(t)],k))
pickle.dump(out,open("scene.pkl","wb"))
