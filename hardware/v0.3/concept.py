from sdf import *
WY,WZ,WXC=-35.,40.,88.       # front wheels
HA=(0.,20.,168.)             # head tilt pivot
HT=8.                        # head tilt, degrees
def head_local(p): return p.t(*HA).rx(-HT).t(0,-36,0)     # head frame: y=0 near the phone screen, z=0 centre
S=(80.,22.,106.);EL=(103.,-2.,86.);W=(97.,-52.,112.)   # shoulder, elbow, wrist
def chassis(p):   # dark lower chassis
    d=box(p.t(0,2,46),60,84,25,20); d=su(d,box(p.t(0,-52,40),54,28,17,14),10)
    d=ss(d,cx(p.t(0,WY,WZ),44,200)*0+np.maximum(L(p.y-WY,p.z-WZ)-45,60-np.abs(p.x)-0),6)
    d=np.maximum(d,-box(p.t(0,-86,45),42,8,5.5,5))
    for k in range(5): d=np.maximum(d,-cap(p.ab(),(61,30+k*9,40),(61,34+k*9,56),1.7))
    return d
def light_bar(p): return box(p.t(0,-80,45),40,3,3.8,3.6)
def torso_raw(p):
    d=ell(p.t(0,16,78),70,82,50); d=np.maximum(d,-(p.z-66)); d=si(d,box(p.t(0,14,90),66,74,44,26),14)
    return d
def torso(p):   # coloured upper shell
    q=p.ab();d=torso_raw(p); d=ss(d,box(p.t(0,-62,96).rx(28),30,26,22,12),5)
    d=np.maximum(d,1.1-np.abs(L(q.x-0,(p.y-30)*.8)-52))          # panel seam
    d=ss(d,np.maximum(L(p.y-WY,p.z-WZ)-52,58-q.x),6)
    d=ss(d,sph(q.t(S[0]+2,S[1],S[2]),24),4)
    return ss(d,cz(p.t(0,20,130),27,22,6),3)
def torso_inner(p): return np.maximum(torso_raw(p)+4.5,box(p.t(0,-56,90).rx(28),29,40,24,10))
def chest_light(p): 
    q=p.t(0,-52,94).rx(-30); return np.maximum(np.minimum(np.abs(L(q.x,q.z)-11.5)-1.6,L(q.x,q.z)-5),np.maximum(np.abs(torso_inner(p))-1.0,q.y-12))
def fender(p):  # wheel armour
    q=p.ab().t(WXC+1,WY,WZ);r=L(q.y,q.z);a=np.degrees(np.arctan2(q.z,-q.y))
    d=si(np.abs(r-51)-3.6,np.abs(q.x)-(17-.0006*(a-80)**2),5)
    d=si(d,-(a-14)*.7,3) if False else np.maximum(np.maximum(d,(18-a)*.8),(a-150)*.8)
    k=cap(p.ab(),(84,-2,92),(76,44,78),15,13); k=ss(k,cx(p.ab().t(WXC,WY,WZ),47.5,40),3)
    d=su(d,k,14)
    d=ss(d,np.maximum(np.abs(r-55.5)-1.6,np.abs(q.x)-4.2),1.5)
    return ss(d,sph(p.ab().t(*S),22.5),3)
def fender_light(p):
    q=p.ab().t(WXC+1,WY,WZ);r=L(q.y,q.z);a=np.degrees(np.arctan2(q.z,-q.y))
    return np.maximum(np.maximum(np.abs(r-54.2)-.8,np.abs(q.x)-3.2),np.maximum(30-a,a-88))
def tire(p):
    q=p.ab().t(WXC,WY,WZ);r=L(q.y,q.z);d=cx(q,40,13,7);d=np.maximum(d,29-r)
    a=np.arctan2(q.z,q.y);n=22;u=(a*n/(2*np.pi)+np.abs(q.x)*.045)%1
    return np.maximum(d,-np.maximum(np.maximum(np.abs(u-.5)*2*np.pi*40/n-1.5,38-r),1.2-np.abs(q.x)))
def rim(p):
    q=p.ab().t(WXC,WY,WZ);r=L(q.y,q.z);a=np.arctan2(q.z,q.y)
    d=np.maximum(cx(q,29.5,10.5,2),24.5-r); n=5;u=((a*n/(2*np.pi))%1-.5)*2*np.pi/n
    c,s=r*np.cos(u),r*np.sin(u); sp=np.maximum(np.maximum(np.abs(s)-(6.5-.12*r),np.abs(q.x-3-.12*(26-r))-3.2),r-26)
    d=su(d,sp,3); return su(d,cx(q.t(4,0,0),9.5,6.5,2.5),3)
def rim_light(p): q=p.ab().t(WXC+10,WY,WZ); return np.maximum(np.abs(L(q.y,q.z)-22.9)-1.1,np.abs(q.x)-1.2)
def rim_back(p): return cx(p.ab().t(WXC-6,WY,WZ),24,1.5)
def hub_cap(p): return cx(p.ab().t(WXC+11,WY,WZ),4.6,1.6,.8)
def caster_wheel(p): return U(cx(p.t(0,86,20),20,10,5))
def caster_fork(p): 
    d=su(cz(p.t(0,70,50),15,6,2),cap(p,(0,70,46),(0,84,30),9),6); return np.maximum(d,-cx(p.t(0,86,20),22.5,11.5,3))
def neck(p):
    d=su(cz(p.t(0,20,122),23,14,6),box(p.t(0,24,146),22,13,28,8),10)
    for k in range(3): d=np.maximum(d,-(np.maximum(np.abs(L(p.x,p.y-20)-24)-1.6,np.abs(p.z-(118+k*5.5))-1.1)))
    return d
def tilt_joint(p): return cx(p.t(*HA),14.5,32,3)
def head_raw(p): 
    q=head_local(p); d=box(q.t(0,8,0),91,20,50,20); return su(d,ell(q.t(0,22,0),62,18,38),16)
def head_shell(p):   # rear shell
    q=head_local(p); d=np.maximum(head_raw(p),-(q.y-1.5)); d=ss(d,box(q.t(0,26,-4),38,16,24,8),3)
    for k in range(4): d=np.maximum(d,-cap(q.ab(),(50+k*6,29,-12),(50+k*6,29,12),1.5))
    return ss(d,cx(q.ab().t(92,6,0),25,7),2)
def head_bezel(p): # dark visor
    q=head_local(p); d=np.maximum(head_raw(p)+1.4,q.y+.2); d=ss(d,box(q.t(0,-14,0),77.5,8,37.5,9),2)
    return ss(d,cx(q.ab().t(92,6,0),25,7),2)
def phone(p): return box(head_local(p).t(0,-4.6,0),76.8,4.2,36.6,8.5)*1
def ear_outer(p): return cx(head_local(p).ab().t(93,6,0),23.5,7.5,4)
def ear_inner(p): return cx(head_local(p).ab().t(99.5,6,0),13.5,3.2,2)
def ear_light(p): q=head_local(p).ab().t(100,6,0); return np.maximum(np.abs(L(q.y,q.z)-17)-1.5,np.abs(q.x)-1.5)
def _joints(p,EL,W):   # dark joints
    q=p.ab(); d=su(sph(q.t(*S),18.5),cap(q,(62,22,100),S,12),6); d=U(d,cap(q,S,EL,8.5)); d=U(d,cx(q.t(*EL),13,11,3))
    return U(d,cap(q,EL,W,8),sph(q.t(*W),10.5))
def mid(a,b,t): return tuple(i+(j-i)*t for i,j in zip(a,b))
def _shoulder(p,EL,W):
    q=p.ab(); d=np.maximum(np.abs(sph(q.t(S[0]+1,S[1],S[2]+1),22))-2.6,-(q.x-S[0]+ (q.z-S[2])*.9-2)); 
    return si(d,-(q.z-S[2]+13),4)
def _upper_arm(p,EL,W):
    q=p.ab(); d=cap(q,mid(S,EL,.28),mid(S,EL,.8),13.5,12); return ss(ss(d,sph(q.t(*S),20),2),cx(q.t(*EL),14.5,30),2)
def _forearm(p,EL,W):
    q=p.ab(); d=cap(q,mid(EL,W,.24),mid(EL,W,.86),17,12.5); d=ss(d,cx(q.t(*EL),15,30),2.5)
    A=mid(EL,W,.55); d=ss(d,cap(q.t(13.5,0,3),mid(EL,W,.35),mid(EL,W,.8),2.2),1.5); return ss(d,sph(q.t(*W),12.5),2)
def _forearm_light(p,EL,W): q=p.ab(); return cap(q.t(11.2,0,2.6),mid(EL,W,.38),mid(EL,W,.77),2.3)
def _elbow(p,EL,W): return U(cx(p.ab().t(EL[0]+11,EL[1],EL[2]),7,2,1))
def _hand(p,EL,W):
    q=p.ab().t(*W).rx(hand_pitch(EL,W)); d=box(q.t(0,-9,2),9,6,8,4)
    def finger(s,z0,sg):
        a=[(s,-12,z0),(s,-22,z0+sg*8),(s,-33,z0+sg*8),(s,-41,z0+sg*1.5)]
        return U(*[cap(q,a[i],a[i+1],4.4-.5*i,3.9-.5*i) for i in range(3)])
    return U(d,su(finger(-5.5,8,1),finger(5.5,8,1),1),finger(0,-3,-1))
def hand_pitch(EL,W): return 18 if W[2]<130 else -62
POSES=((112.,8.,92.),(128.,-14.,140.)),((103.,-2.,86.),(97.,-52.,112.))      # waving, reaching forward
def both_arms(f): return lambda p: np.where(p.x>0,f(p.ab(),*POSES[1]),f(p.ab(),*POSES[0]))
joints,shoulder,upper_arm,forearm,forearm_light,elbow,hand=map(both_arms,(_joints,_shoulder,_upper_arm,_forearm,_forearm_light,_elbow,_hand))
def camera_mast(p): 
    q=head_local(p); return su(cz(q.t(0,10,54),11,5,2),cz(q.t(0,10,62),5,8),4)
def camera(p): q=head_local(p).t(0,8,80).rz(14); return ss(box(q,17,14,13,8),cy(q.t(0,-14,0),10,4),1)
def camera_lens(p): q=head_local(p).t(0,8,80).rz(14); return U(cy(q.t(0,-9,0),9,3.5,1.2))
def camera_ring(p): q=head_local(p).t(0,8,80).rz(14).t(0,-13,0); return np.maximum(np.abs(L(q.x,q.z)-10.6)-1,np.abs(q.y)-2)
B1=(-125,125,-105,110)
PARTS={ # name: (function, material, bounds, resolution)
"chassis":(chassis,"dark",(-66,66,-92,92,18,75),1.),"light_bar":(light_bar,"glow",(-42,42,-86,-74,40,50),.7),"torso":(torso,"accent",(-75,75,-72,102,62,132),.9),"torso_inner":(torso_inner,"dark",(-45,45,-75,0,62,125),1.),"chest_light":(chest_light,"glow",(-20,20,-80,-20,72,118),.5),
"fender":(fender,"accent",(-112,112,-95,65,40,122),.9),"fender_light":(fender_light,"glow",(-96,96,-95,0,50,100),.6),"tire":(tire,"rubber",(-103,103,-77,7,-1,82),.7),"rim":(rim,"metal",(-103,103,-68,-2,8,72),.6),"rim_light":(rim_light,"glow",(-102,102,-62,-8,14,66),.6),"rim_back":(rim_back,"black",(-95,95,-62,-8,14,66),.9),"hub_cap":(hub_cap,"accent",(-104,104,-42,-28,33,47),.5),
"caster_wheel":(caster_wheel,"rubber",(-12,12,64,108,-1,42),.8),"caster_fork":(caster_fork,"metal",(-18,18,52,100,18,60),.8),"neck":(neck,"dark",(-30,30,-8,50,105,178),.8),"tilt_joint":(tilt_joint,"metal",(-34,34,4,36,152,184),.8),
"head_shell":(head_shell,"white",(-105,105,-30,75,105,232),.9),"head_bezel":(head_bezel,"black",(-105,105,-60,50,105,232),.8),"phone":(phone,"glass",(-80,80,-45,10,120,215),.8),"ear_outer":(ear_outer,"accent",(-103,103,-40,35,125,210),.7),"ear_inner":(ear_inner,"metal",(-105,105,-40,30,135,200),.6),"ear_light":(ear_light,"glow",(-104,104,-40,30,130,205),.6),
"joints":(joints,"dark",(-146,118,-68,45,68,158),.8),"shoulder":(shoulder,"white",(-108,108,-6,50,85,134),.8),"upper_arm":(upper_arm,"accent",(-132,120,-26,40,64,126),.8),"forearm":(forearm,"white",(-150,124,-72,30,64,160),.8),"forearm_light":(forearm_light,"glow",(-150,120,-60,25,78,150),.6),"elbow":(elbow,"metal",(-130,118,-14,20,74,104),.6),"hand":(hand,"black",(-155,118,-112,30,82,205),.6),
"camera_mast":(camera_mast,"dark",(-14,14,-10,40,210,245),.7),"camera":(camera,"white",(-26,26,-22,40,225,270),.7),"camera_lens":(camera_lens,"glass",(-14,14,-22,15,232,265),.6),"camera_ring":(camera_ring,"metal",(-16,16,-22,15,230,268),.5)}
