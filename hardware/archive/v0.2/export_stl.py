from body import *
import trimesh,os,shutil
D="stl_export";shutil.rmtree(D,ignore_errors=True);os.makedirs(D)
R=lambda p,ax,d:p.rotate((0,0,0),ax,d)
orient={"04_hood":((1,0,0),180),"06_head_frame":((1,0,0),-90),"07_head_yoke":((1,0,0),90),"08_side_slider":((1,0,0),-90),"09_top_clip":((1,0,0),-90),"10_wheel_rim":((0,1,0),-90),"11_tire_TPU":((0,1,0),-90)}
T=0
for n,(p,q) in PARTS.items():
    if n in orient: p=R(p,*orient[n])
    b=p.val().BoundingBox();p=p.translate((-b.xmin,-b.ymin,-b.zmin));f=f"{D}/{n}_x{q}.stl";cq.exporters.export(p,f,tolerance=.03,angularTolerance=.12)
    m=trimesh.load(f);lo=m.triangles_center[:,2]<.02;nz=m.face_normals[:,2];sup=(nz<-.75)&(m.triangles_center[:,2]>.3);T+=q*m.volume/1000
    print(n,m.extents.round(1),"watertight",m.is_watertight,"bodies",len(m.split()),"bed contact",round(m.area_faces[lo].sum()),"steep overhang mm2",round(m.area_faces[sup].sum()))
print("total cm3",round(T),"TPU",round(2*tire.val().Volume()/1000))
a=cq.Assembly()
A=lambda p:p.translate((WX,YA,ZA))
for n,p in(("front_tub",tub),("battery_door",battery_door),("main_plate",main_plate),("hood",hood),("neck",neck),("head_frame",place_head(head_frame)),("head_yoke",place_head(head_yoke)),("side_slider",place_head(side_slider())),("top_clip_right",place_head(top_clip())),("top_clip_left",place_head(top_clip(0,-1))),("rim_right",A(rim)),("rim_left",A(rim).mirror("YZ")),("tire_right",A(tire)),("tire_left",A(tire).mirror("YZ"))): a.add(p,name=n)
a.export(f"{D}/assembly.step");shutil.copy("robot.png",f"{D}/assembly.png")
