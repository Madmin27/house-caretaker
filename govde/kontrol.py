from govde import *
import numpy as np,pickle
def I(a,b): return round(sum(s.Volume() for s in a.intersect(b).solids().vals()),1)
P={k[3:]:v[0] for k,v in PARCA.items() if k[:2] in("01","02","03","04","05")}
mot=CX(YA,ZA,47,68,12.5).union(CX(YA,ZA,7.3,47,12.2)).union(CX(YA,ZA,68,70.5,3.5)).union(CX(YA,ZA,68,80.1,2))
bat=B(-53,53,-17.5,16.5,20.2,46.5); esp=B(-32,32,-34,-6,63,80); esp2=None
esp=B(-30,34,43,71,59,79); tb=B(-55,-33,40,61,59,70); dc=B(-45,-3,-38,-17,63,77)
srv=B(-16.5,XS+10.5,AY-10,AY+10,AZ-30.5,AZ+10.2).union(B(XS,XS+2.5,AY-10,AY+10,AZ-37.4,AZ+17.2)).union(CX(AY,AZ,XS+10,XS+16.9,10))
cas=CZ(0,CY,30,54,41).cut(CZ(0,CY,29,60,8)).union(CZ(0,CY,0,54,20))   # doner tekerin supurdugu hacim (ust yari)
cas=CZ(0,CY,0,50,41).union(B(-19,19,CY-19,CY+19,50,54))
tek=lambda: jant.union(lastik).translate((WX,YA,ZA))
tk=mir(CX(YA,ZA,WX,WX+WW,RW)); kap=CX(YA,ZA,72.2,WX+9.5,7.5)
tel=L(-76.4,76.4,.1,PH-.1,-11.1,-.1)
X={"motor":mir(mot),"batarya":bat,"esp":esp,"surucu":tb,"dcdc":dc,"servo":srv,"arka_teker":cas,"teker":tk}
for a,x in X.items(): print(a,{n:I(p,x) for n,p in P.items()})
ks=list(P)
for a in range(5):
    for b in range(a):
        r=I(P[ks[a]],P[ks[b]]); 
        if r: print("parca!!",ks[a],ks[b],r)
xs=list(X)
for a in range(len(xs)):
    for b in range(a):
        r=I(X[xs[a]],X[xs[b]])
        if r: print("bilesen!!",xs[a],xs[b],r)
print("iki motor arasi",2*7.3)
bas={"cerceve":cerceve,"catal":catal,"kizak":kizak(),"tirR":tirnak(),"tirL":tirnak(0,-1),"telefon":tel}
bn=list(bas)
for a in range(6):
    for b in range(a):
        r=I(bas[bn[a]],bas[bn[b]])
        if r: print("bas!!",bn[a],bn[b],r)
for d in(-3,5): print("kizak",d,I(kizak(d),cerceve),I(kizak(d),catal),"tirnak",I(tirnak(d*.8),cerceve),I(tirnak(d*.8),catal))
sab={**P,"servo":srv.cut(CX(AY,AZ,XS+10,XS+30,30)),"teker":tk}
for th in(-10,-5,0,8,15,22,30):
    r={}
    for n,p in bas.items():
        q=yer(p,th)
        for m,s in sab.items():
            v=I(q,s)
            if v: r[n+"/"+m]=v
    print("bas acisi",th,r or "temiz")
print("olumlu kontrol",I(yer(cerceve,60),kaput),I(P["on_tekne"],mir(mot).translate((3,0,0))))
rho={"on_tekne":1.27,"batarya_kapagi":1.27,"ana_plaka":1.27,"kaput":1.27,"boyun":1.27}
f=.75
M=[]
def ek(m,c,ad): M.append((m,np.array(c),ad))
for n,p in P.items(): v=p.val(); ek(v.Volume()/1000*1.27*f,v.Center().toTuple(),n)
for n in("cerceve","catal","kizak","tirR","tirL"): v=yer(bas[n]).val(); ek(v.Volume()/1000*1.27*f,v.Center().toTuple(),"bas")
ek(200,yer(tel).val().Center().toTuple(),"bas"); ek(200,(0,YA,ZA),"motor");ek(190,(0,0,33),"bat");ek(55,(0,AY,AZ-10),"servo")
ek(2*(49.8*1.27*.7+17.8*1.2+12),(0,YA,ZA),"teker");ek(90,(0,CY,28),"arka");ek(110,(0,40,68),"elektronik+kablo");ek(60,(0,10,60),"vida")
m=sum(a for a,_,_ in M);c=sum(a*b for a,b,_ in M)/m
hb=[(a,b) for a,b,n in M if n=="bas"];mh=sum(a for a,_ in hb);ch=sum(a*b for a,b in hb)/mh
WBASE=CY-YA;on=(CY-c[1])/WBASE
print("kutle",round(m),"AM",c.round(1),"on teker %",round(on*100),"on pay",round(c[1]-YA,1),"one devrilme g",round((c[1]-YA)/c[2],2),"geri",round((CY-c[1])/c[2],2))
d=(WX+WW/2)*on   # 3 nokta: AM hizasinda yari genislik
nx=np.hypot(WX+WW/2,WBASE);yan=on*(WX+WW/2)*WBASE/nx;print("yan devrilme payi",round(yan,1),"mm ->",round(yan/c[2],2),"g, statik aci",round(np.degrees(np.arctan(yan/c[2]))))
print("bas kutle",round(mh),"mile gore",(ch-np.array([0,AY,AZ])).round(1),"tork kgf.cm",round(mh/1000*np.hypot(*(ch-np.array([0,AY,AZ]))[1:])/10,2))
yuk=m/1000*on/2
for hh in(5,10,15): print("esik",hh,"mm: motor basina",round(yuk*np.sqrt(40**2-(40-hh)**2)/10,2),"kgf.cm / 6 durma; gereken surtunme",round(np.tan(np.arccos((40-hh)/40)),2),"arka 40mm teker yatay kuvvet",round(m/1000*(1-on)*np.tan(np.arccos((20-hh)/20)),2),"kgf")
print("hiz bos",round(128*np.pi*80/60),"yukte ~",round(100*np.pi*80/60),"mm/s")
for th in(-10,0,20):
    q=yer(L(-72,-70,54,55,-11,-10.9),th).val().Center();e=th-27.1
    print("bas",th,"kamera y,z",round(q.y),round(q.z),"zemini gordugu en yakin (burundan)",round(q.z/np.tan(np.radians(-e))-(q.y+82)) if e<0 else None,"mm; ust sinir",th+27.1)
G=(.16,.18,.22);O=(.96,.42,.08);K=(.09,.09,.1);Gr=(.55,.58,.62)
A=lambda p:p.translate((WX,YA,ZA))
tekR=lambda p:A(p).val();tekL=lambda p:A(p).mirror("YZ").val()
yuz=L(-73,73,1.5,PH-1.5,-11.3,-11.1)
def goz(x): return cq.Workplane("XZ").ellipse(9,14).extrude(.3).translate((x,-11.3,42))
gul=cq.Workplane("XZ").ellipse(13,7).extrude(.3).cut(L(-20,20,1,20,-5,5)).cut(cq.Workplane("XZ").ellipse(10.5,4.5).extrude(1)).translate((0,-11.3,22))
TH=8
SH=[(tekne.val(),G),(bk.val(),G),(plaka.val(),O),(kaput.val(),(.88,.89,.91)),(boyun.val(),G)]
SH+=[(yer(q,TH).val(),k) for q,k in((cerceve,O),(catal,G),(kizak(),G),(tirnak(),G),(tirnak(0,-1),G),(tel,K),(yuz,(.03,.04,.09)),(goz(-27),(.3,.95,1)),(goz(27),(.3,.95,1)),(gul,(.3,.95,1)))]
SH+=[(fn(p),k) for fn in(tekR,tekL) for p,k in((jant,O),(lastik,K))]
SH+=[(mir(mot).val(),Gr),(bat.val(),(.2,.4,.75)),(srv.val(),(.1,.1,.12)),(CX(CY+16,20,-9,9,20).val(),K),(B(-19,19,CY-19,CY+19,50,54).val(),Gr),(mir(B(15,55,-81,-79,45,51)).val(),(.3,.95,1)),(B(-5,5,-81,-79,44.5,50.5).val(),(.1,.1,.35))]
out=[]
for s,k in SH:
    v,t=s.tessellate(.12,.25);v=np.array([p.toTuple() for p in v]);out.append((v[np.array(t)],k))
pickle.dump(out,open("sahne.pkl","wb"))
