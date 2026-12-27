import pickle,numpy as np,cv2
S=pickle.load(open("sahne.pkl","rb"))
def ren(S,az,el,wh=(1000,800),sc=4.2,ctr=(0,0,42),ss=2,expl=None):
    w,h=wh[0]*ss,wh[1]*ss;a,e=np.radians(az),np.radians(el)
    r=np.array([np.cos(a),np.sin(a),0]);f=np.array([-np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),-np.sin(e)]);u=np.cross(r,f)
    Z=np.full((h,w),1e9,np.float32);I=np.full((h,w,3),245,np.uint8);L=np.array([-.35,-.6,.75]);L/=np.linalg.norm(L)
    for k,(t,c) in enumerate(S):
        t=t-np.array(ctr)+(0 if expl is None else np.array(expl[k]));n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);g=l>1e-9;t,n=t[g],n[g]/l[g,None]
        g=n@f<0;t,n=t[g],n[g];s=.42+.58*np.clip(n@L,0,1)
        P=np.stack([w/2+(t@r)*sc*ss,h/2-(t@u)*sc*ss],-1);D=t@f
        for p,d,b in zip(P,D,s):
            x0,y0=np.floor(p.min(0)).astype(int);x1,y1=np.ceil(p.max(0)).astype(int)+1
            x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,w),min(y1,h)
            if x0>=x1 or y0>=y1:continue
            M=np.array([[p[1,0]-p[0,0],p[2,0]-p[0,0]],[p[1,1]-p[0,1],p[2,1]-p[0,1]]]);q=M[0,0]*M[1,1]-M[0,1]*M[1,0]
            if abs(q)<1e-9:continue
            X,Y=np.meshgrid(np.arange(x0,x1)+.5-p[0,0],np.arange(y0,y1)+.5-p[0,1])
            A=(X*M[1,1]-Y*M[0,1])/q;Bb=(Y*M[0,0]-X*M[1,0])/q;z=d[0]+A*(d[1]-d[0])+Bb*(d[2]-d[0])
            o=(A>=-1e-4)&(Bb>=-1e-4)&(A+Bb<=1.0001)&(z<Z[y0:y1,x0:x1])
            Z[y0:y1,x0:x1][o]=z[o];I[y0:y1,x0:x1][o]=np.array(c[::-1])*255*b
    return cv2.resize(I,wh,interpolation=cv2.INTER_AREA)
# sira: taban,kel,kel,kapak,yuva,kizak,tel,tekx2,motx2,svx2,bat,pcb
ex=[(0,0,-55),(0,0,-5),(0,0,-5),(0,0,25),(0,0,62),(30,0,62),(0,-60,85),(35,0,-55),(-35,0,-55),(0,0,-25),(0,0,-25),(35,0,-55),(-35,0,-55),(0,20,105),(0,0,-28)]
if __name__=="__main__":
    o=dict(ctr=(0,5,104),sc=3.05);a=ren(S,-33,16,**o);b=ren(S,142,24,**o);c=ren(S,-90,4,**o);d=ren(S,0,4,**o)
    cv2.imwrite("robot.png",np.vstack([np.hstack([a,b]),np.hstack([d,c])]))
