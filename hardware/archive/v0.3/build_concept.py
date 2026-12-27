import sys,importlib,pickle,time
m=importlib.import_module(sys.argv[1]);from sdf import mesh
o={}
for n,(f,mt,bb,h) in m.PARTS.items():
    t=time.time()
    try: v,fc=mesh(f,bb,h)
    except Exception as e: print("ERROR",n,e);continue
    e=[n2 for n2,(a,b,c) in enumerate(((v[:,0].min(),bb[0],bb[1]),(v[:,1].min(),bb[2],bb[3]),(v[:,2].min(),bb[4],bb[5]))) if a<b+h*.5 or v[:,n2].max()>c-h*.5]
    o[n]=(v,fc,mt);print(n,len(fc),round(time.time()-t,1),"TOUCHES BOUNDS %s"%e if e else "")
pickle.dump((o,dict(HA=getattr(m,"HA",0),HT=getattr(m,"HT",0),FACE=getattr(m,"FACE",(0,-36,0)))),open(sys.argv[1]+".pkl","wb"))
