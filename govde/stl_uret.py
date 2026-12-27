from govde import *
import trimesh,os,shutil
D="Ev_robotu_v0.2_STL";shutil.rmtree(D,ignore_errors=True);os.makedirs(D)
R=lambda p,ax,d:p.rotate((0,0,0),ax,d)
yon={"04_kaput":((1,0,0),180),"06_bas_cercevesi":((1,0,0),-90),"07_bas_catali":((1,0,0),90),"08_yan_kizak":((1,0,0),-90),"09_ust_tirnak":((1,0,0),-90),"10_jant":((0,1,0),-90),"11_lastik_TPU":((0,1,0),-90)}
T=0
for n,(p,q) in PARCA.items():
    if n in yon: p=R(p,*yon[n])
    b=p.val().BoundingBox();p=p.translate((-b.xmin,-b.ymin,-b.zmin));f=f"{D}/{n}_x{q}.stl";cq.exporters.export(p,f,tolerance=.03,angularTolerance=.12)
    m=trimesh.load(f);lo=m.triangles_center[:,2]<.02;nz=m.face_normals[:,2];sup=(nz<-.75)&(m.triangles_center[:,2]>.3);T+=q*m.volume/1000
    print(n,m.extents.round(1),"kapali",m.is_watertight,"govde",len(m.split()),"tabla",round(m.area_faces[lo].sum()),"dik cikinti mm2",round(m.area_faces[sup].sum()))
print("toplam cm3",round(T),"TPU",round(2*lastik.val().Volume()/1000))
a=cq.Assembly()
A=lambda p:p.translate((WX,YA,ZA))
for n,p in(("tekne",tekne),("batarya_kapagi",bk),("plaka",plaka),("kaput",kaput),("boyun",boyun),("cerceve",yer(cerceve)),("catal",yer(catal)),("kizak",yer(kizak())),("tirnak_sag",yer(tirnak())),("tirnak_sol",yer(tirnak(0,-1))),("jant_sag",A(jant)),("jant_sol",A(jant).mirror("YZ")),("lastik_sag",A(lastik)),("lastik_sol",A(lastik).mirror("YZ"))): a.add(p,name=n)
a.export(f"{D}/montaj.step");shutil.copy("robot.png",f"{D}/montaj_resmi.png")

open(f"{D}/OKU.txt","w").write("""Ev robotu govde v0.2 - PROTOTIP (basilip denenmedi). Birim mm. x1/x2 = adet.
ILK BASKI: 06 cerceve, 08 yan kizak, 09 ust tirnak x2. Telefon kilifiyla denenir. Digerleri motor, servo ve teker elde olculdukten sonra.
Malzeme: PETG, 0,2 katman, 4 duvar, %25 doluluk. 10 jant %40. 11 lastik TPU 95A, %15-20.
STL'ler baski yonunde. Destek: 01, 04, 05, 06, 07, 11 icin gerekebilir.
Telefon: boy 150-158, en 70-78, kalinlik en cok 13. Ust kenar onden bakinca solda.
Batarya agzi 110 x 38; paket en cok 106 x 35 x 27.
Arka doner teker montaj yuksekligi 54 (kisaysa 12 numarali 2 mm plakalardan ekleyin).
""")
shutil.make_archive(D,"zip",".",D)
