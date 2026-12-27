import pickle,numpy as np,sys
from sdf import *
K=pickle.load(open("kafa.pkl","rb"));acik=len(sys.argv)>1
def al(n,dx=0,dy=0,dz=0,ay=False):
    t=K[n].copy();v=t.vertices.copy();f=t.faces
    if ay: v[:,0]*=-1;f=f[:,::-1]
    return v+np.array([dx,dy,dz+110]),f
e=acik
o={"on":(*al("on_cerceve",0,-34*e),"siyah"),"arka":(*al("arka_kabuk",0,34*e),"beyaz"),"kr":(*al("kulak",85.1+22*e,6+34*e),"renk"),"kl":(*al("kulak",-85.1-22*e,6+34*e,0,True),"renk"),"hr":(*al("isik_halkasi",98.3+36*e,6+34*e),"isik"),"hl":(*al("isik_halkasi",-98.3-36*e,6+34*e,0,True),"isik")}
v,f=mesh(lambda p:box(p.t(0,-3.3,110),76.4,5.45,36.4,5),(-80,80,-12,6,70,150),.8);o["tel"]=(v,f,"cam")
pickle.dump((o,dict(HA=(0,36,110),HT=0,YUZ=(0,0,0))),open("kafar.pkl","wb"))
