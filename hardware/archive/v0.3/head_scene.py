import pickle,numpy as np,sys
from sdf import *
K=pickle.load(open("head.pkl","rb"));exploded=len(sys.argv)>1
def place(n,dx=0,dy=0,dz=0,ay=False):
    t=K[n].copy();v=t.vertices.copy();f=t.faces
    if ay: v[:,0]*=-1;f=f[:,::-1]
    return v+np.array([dx,dy,dz+110]),f
e=exploded
o={"front":(*place("front_bezel",0,-34*e),"black"),"rear":(*place("rear_shell",0,34*e),"white"),"kr":(*place("ear",85.1+22*e,6+34*e),"accent"),"kl":(*place("ear",-85.1-22*e,6+34*e,0,True),"accent"),"hr":(*place("light_ring",98.3+36*e,6+34*e),"glow"),"hl":(*place("light_ring",-98.3-36*e,6+34*e,0,True),"glow")}
v,f=mesh(lambda p:box(p.t(0,-3.3,110),76.4,5.45,36.4,5),(-80,80,-12,6,70,150),.8);o["phone"]=(v,f,"glass")
pickle.dump((o,dict(HA=(0,36,110),HT=0,FACE=(0,0,0))),open("head_scene.pkl","wb"))
