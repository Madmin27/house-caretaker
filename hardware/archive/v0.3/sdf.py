import numpy as np
from skimage.measure import marching_cubes
f32=np.float32
def L(*a): 
    s=0
    for k in a: s=s+k*k
    return np.sqrt(s)
class P:  # point field
    def __init__(s,x,y,z): s.x,s.y,s.z=x,y,z
    def t(s,a,b,c): return P(s.x-a,s.y-b,s.z-c)
    def ab(s): return P(np.abs(s.x),s.y,s.z)
    def rx(s,d): c,n=np.cos(np.radians(d)),np.sin(np.radians(d)); return P(s.x,c*s.y+n*s.z,-n*s.y+c*s.z)
    def ry(s,d): c,n=np.cos(np.radians(d)),np.sin(np.radians(d)); return P(c*s.x-n*s.z,s.y,n*s.x+c*s.z)
    def rz(s,d): c,n=np.cos(np.radians(d)),np.sin(np.radians(d)); return P(c*s.x+n*s.y,-n*s.x+c*s.y,s.z)
def box(p,a,b,c,r=0):
    x,y,z=np.abs(p.x)-a+r,np.abs(p.y)-b+r,np.abs(p.z)-c+r
    return L(np.maximum(x,0),np.maximum(y,0),np.maximum(z,0))+np.minimum(np.maximum(x,np.maximum(y,z)),0)-r
def sph(p,r): return L(p.x,p.y,p.z)-r
def ell(p,a,b,c): 
    k=L(p.x/a,p.y/b,p.z/c); m=L(p.x/a**2,p.y/b**2,p.z/c**2); return k*(k-1)/np.maximum(m,1e-6)
def cap(p,A,B,r0,r1=None):
    r1=r0 if r1 is None else r1
    d=[b-a for a,b in zip(A,B)];q=p.t(*A);h=np.clip((q.x*d[0]+q.y*d[1]+q.z*d[2])/sum(k*k for k in d),0,1)
    return L(q.x-h*d[0],q.y-h*d[1],q.z-h*d[2])-(r0+(r1-r0)*h)
def cx(p,R,h,r=0):  # cylinder along x
    a,b=L(p.y,p.z)-R+r,np.abs(p.x)-h+r
    return np.minimum(np.maximum(a,b),0)+L(np.maximum(a,0),np.maximum(b,0))-r
def cy(p,R,h,r=0): return cx(P(p.y,p.x,p.z),R,h,r)
def cz(p,R,h,r=0): return cx(P(p.z,p.y,p.x),R,h,r)
def tx(p,R,r): return L(L(p.y,p.z)-R,p.x)-r
def U(*a):
    m=a[0]
    for k in a[1:]: m=np.minimum(m,k)
    return m
def su(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*h*k/6
def ss(a,b,k): return -su(-a,b,k)       # a - b
def si(a,b,k): return -su(-a,-b,k)
def mesh(f,bb,h):
    g=[np.arange(bb[2*i],bb[2*i+1]+h,h,dtype=f32) for i in range(3)]
    n=len(g[0]);D=np.empty([len(k) for k in g],f32);s=24
    for i in range(0,n,s):
        X,Y,Z=np.meshgrid(g[0][i:i+s],g[1],g[2],indexing="ij");D[i:i+s]=f(P(X,Y,Z))
    if D.min()>0: raise ValueError("empty field")
    D=np.pad(D,1,constant_values=5.)
    v,t,nr,_=marching_cubes(D,0,spacing=(h,h,h),gradient_direction="ascent");return v+np.array([k[0] for k in g])-h,t
