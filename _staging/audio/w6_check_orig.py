import os, sys, json, glob
sys.path.insert(0, r"_staging\audio")
import verify_content as V
SFX=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\SFX") if n.endswith(".uasset"))
MUS=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\Music") if n.endswith(".uasset"))
rows=[]
for i,b in enumerate(SFX+MUS,1):
    src=os.path.join(r"Audio\Generated",b+".wav")
    if not os.path.isfile(src): src=os.path.join(r"Audio\Music",b+".wav")
    if not os.path.isfile(src): rows.append({"asset":b,"verdict":"NOSRC","why":"no original"}); continue
    r=V.check(src); r["asset"]=b; r["kind"]="SFX" if b in SFX else "MUS"; r["path"]=src
    rows.append(r)
    print("  [orig] %2d/61 %-22s %s tp=%7s clipped=%s"%(i,b,r["verdict"],r.get("tp_dbtp"),r.get("clipped")),flush=True)
json.dump({"orig":rows},open(r"_staging\audio\w6_original_content.json","w",encoding="utf-8"),indent=1)
np_=sum(1 for r in rows if r["verdict"]=="PASS")
print("\n=== ORIGINAL (currently shipped) ===")
print("PASS %d/61"%np_)
over=[r for r in rows if "OVER_CEILING" in r.get("why","")]
clip=[r for r in rows if "NOT_CLIPPED" in r.get("why","")]
print("OVER_CEILING (-4 dBTP breached): %d"%len(over))
for r in over: print("   %-22s tp=%.2f dBTP"%(r["asset"],r["tp_dbtp"]))
print("CLIPPED: %d"%len(clip))
for r in clip: print("   %-22s clipped=%d"%(r["asset"],r["clipped"]))
