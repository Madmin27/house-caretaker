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

# ---------------------------------------------------------------- meshes and STL files
import manifold3d as m3, trimesh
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
def build_part(f, bb, h):
    """Mesh a part. Faces lying exactly on grid planes can give an ambiguous mesh, so shift the grid slightly and retry."""
    for k in range(6):
        e = .5 + k * .037; b = tuple(v - e * h if i % 2 == 0 else v for i, v in enumerate(bb))
        try: return build(f, b, h).simplify(.06)
        except Exception as x: print("   retry:", x)
    raise SystemExit("no valid mesh")

def export(parts, pkl):
    """parts: name -> (function, quantity, bounds, resolution, print rotation, material). *_right parts also get a mirrored *_left file."""
    import os, pickle
    os.makedirs("stl", exist_ok=True); O = {}
    for n, (f, qty, bb, h, rot, mt) in parts.items():
        print(n); m = build_part(f, bb, h); O[n] = to_trimesh(m); out = [(n, m.rotate(rot), qty)]
        if n.endswith("_right"): out.append((n.replace("_right", "_left"), m.mirror((1, 0, 0)).rotate((rot[0], -rot[1], rot[2])), qty))
        for name, k, c in out:
            t = to_trimesh(k); t.apply_translation(-t.bounds[0]); t = save(t, f"stl/{name}_x{c}.stl"); low = t.triangles_center[:, 2] < .05
            print("  ", name, "print size", t.extents.round(1), "cm3", round(t.volume / 1000, 1), "bed contact cm2", round(t.area_faces[low].sum() / 100, 1))
    pickle.dump(O, open(pkl, "wb"))
