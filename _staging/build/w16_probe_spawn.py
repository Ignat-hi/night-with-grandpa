import unreal
out=[]
for n in dir(unreal):
    o=getattr(unreal,n,None)
    if isinstance(o,type):
        for m in dir(o):
            if 'spawn' in m.lower() and ('actor' in m.lower() or 'deferred' in m.lower()):
                out.append("%s.%s"%(n,m))
unreal.log("[W16PROBE] "+" | ".join(sorted(out)))
unreal.log("[W16PROBE] DONE")
