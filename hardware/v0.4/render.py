import bpy,pickle,sys,math,numpy as np
from mathutils import Vector,Matrix
A=dict(a.split("=") for a in sys.argv[1:]);o,meta=pickle.load(open(A["m"]+".pkl","rb"))
COLOR={"blue":(.012,.10,.62),"orange":(.85,.13,.012),"green":(.02,.32,.20),"red":(.62,.015,.02),"cream":(.80,.62,.42)}[A.get("color","blue")]
GLOW={"blue":(.12,.75,1),"orange":(.25,.85,1),"green":(.4,1,.7),"red":(1,.55,.2),"cream":(1,.62,.25)}[A.get("color","blue")]
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def mat(n,c,r,met=0,coat=0,em=None,s=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=next(k for k in m.node_tree.nodes if k.type=="BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value=(*c,1);b.inputs["Roughness"].default_value=r;b.inputs["Metallic"].default_value=met
    b.inputs["Coat Weight"].default_value=coat;b.inputs["Coat Roughness"].default_value=.06
    if em: b.inputs["Emission Color"].default_value=(*em,1);b.inputs["Emission Strength"].default_value=s
    return m
M={"dark":mat("dark",(.022,.024,.03),.42),"black":mat("black",(.008,.008,.01),.22,0,.6),"accent":mat("accent",COLOR,.28,.15,1),"white":mat("white",(.80,.81,.83),.3,0,.7),
"toy":mat("toy",(.9,.32,.02),.35,0,.6),"metal":mat("metal",(.42,.44,.48),.26,1),"rubber":mat("rubber",(.016,.016,.017),.78),"glass":mat("glass",(.002,.003,.006),.05,0,1),"glow":mat("glow",GLOW,.4,0,0,GLOW,1.5),"face":mat("face",(.3,.9,1),.4,0,0,(.25,.85,1) if A.get("color")!="cream" else (1,.85,.6),1.7)}
root=bpy.data.objects.new("root",None);sc.collection.objects.link(root)
for n,(v,f,mt) in o.items():
    me=bpy.data.meshes.new(n);me.from_pydata((v*.01).tolist(),[],f[:,::1].tolist());me.update()
    me.polygons.foreach_set("use_smooth",[True]*len(me.polygons));me.materials.append(M[mt])
    ob=bpy.data.objects.new(n,me);sc.collection.objects.link(ob);ob.parent=root
    import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if A.get("smooth")=="0": me.set_sharp_from_angle(angle=math.radians(32)); continue
    md=ob.modifiers.new("s","SMOOTH");md.iterations=int(A.get('smooth','3'));md.factor=.5
# face
HA=meta["HA"];th=math.radians(-meta["HT"]);T=Matrix.Translation(Vector(HA)*.01)@Matrix.Rotation(math.radians(meta["YAW"]),4,"Z")@Matrix.Rotation(th,4,"X")
def poly(pts,y=meta["FY"]*.01):
    me=bpy.data.meshes.new("y");me.from_pydata([(x*.01,y,z*.01) for x,z in pts],[],[list(range(len(pts)))]);me.materials.append(M["face"]);ob=bpy.data.objects.new("y",me);sc.collection.objects.link(ob);ob.matrix_world=T;ob.parent=root
def eye(cx,cz,a,b,n=3.2): return [(cx+a*math.copysign(abs(math.cos(t))**(2/n),math.cos(t)),cz+b*math.copysign(abs(math.sin(t))**(2/n),math.sin(t))) for t in np.linspace(0,2*math.pi,72,endpoint=False)]
for s in(1,-1): poly(eye(s*30,5,11.5,15.5))
t=np.linspace(math.pi*1.18,math.pi*1.82,30);poly([(13*math.cos(k),-13+11*math.sin(k)) for k in t]+[(9.8*math.cos(k),-12.6+7.6*math.sin(k)) for k in t[::-1]])
root.rotation_euler=(0,0,math.radians(float(A.get("spin","0"))));root.location.z=-meta["FLOOR"]*.01
# floor and lights
floor=A.get("floor","light")
pr=[(-14,0),(7,0)]+[(7+4*math.sin(t),4-4*math.cos(t)) for t in np.linspace(.1,math.pi/2,16)]+[(11,16)]
vv=[(x,y,z) for y,z in pr for x in(-30,30)];ff=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pr)-1)]
me=bpy.data.meshes.new("backdrop");me.from_pydata(vv,[],ff);me.polygons.foreach_set("use_smooth",[True]*len(ff));pl=bpy.data.objects.new("backdrop",me);sc.collection.objects.link(pl)
BACKDROP={"light":(.70,.71,.73),"dark":(.035,.04,.055),"warm":(.72,.60,.48)}[floor];me.materials.append(mat("z",BACKDROP,.6))
w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True;bg=next(k for k in w.node_tree.nodes if k.type=="BACKGROUND");bg.inputs[0].default_value=(.75,.8,.9,1) if floor!="dark" else (.08,.1,.14,1);bg.inputs[1].default_value=.55
def area(loc,e,sz,c=(1,1,1),target=(0,0,1.1)):
    l=bpy.data.lights.new("a","AREA");l.energy=e;l.size=sz;l.color=c;ob=bpy.data.objects.new("a",l);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
k=1.25 if floor!="dark" else 1.2
area((-3.5,-4.5,6),420*k,2.6,(1,.96,.9));area((5,-2.5,3.2),170*k,3.5,(.85,.92,1));area((2.5,4.5,4.5),420*k,1.8,(.9,.95,1));area((-4.5,3,2),160*k,1.5)
cam=bpy.data.cameras.new("c");co=bpy.data.objects.new("c",cam);sc.collection.objects.link(co);sc.camera=co
az,el,dist=float(A.get("az","-32")),float(A.get("el","14")),float(A.get("d","9.5"));h=Vector((0,0,float(A.get("hz","1.22"))))
co.location=h+Vector((dist*math.sin(math.radians(az))*math.cos(math.radians(el)),-dist*math.cos(math.radians(az))*math.cos(math.radians(el)),dist*math.sin(math.radians(el))))
co.rotation_euler=(h-co.location).to_track_quat("-Z","Y").to_euler();cam.lens=float(A.get("lens","85"));cam.dof.use_dof=False
r=sc.render;r.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=int(A.get("s","48"));sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;r.resolution_x,r.resolution_y=int(A.get("w","900")),int(A.get("h","900"));sc.view_settings.view_transform="AgX"
sc.view_settings.look="AgX - Medium High Contrast";r.image_settings.file_format="PNG";r.filepath=A["o"];r.threads_mode="AUTO"
bpy.ops.render.render(write_still=True)
