import os, sys, json, glob, time
sys.path.insert(0, r"_staging\audio")
import verify_content as V
SFX=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\SFX") if n.endswith(".uasset"))
MUS=sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\Music") if n.endswith(".uasset"))
TREES={"714":r"Audio\Mastered_714","dcfix":r"Audio\Mastered_dcfix"}
out={}
for label,tree in TREES.items():
    rows=[]
    for i,b in enumerate(SFX+MUS,1):
        hits=sorted(glob.glob(os.path.join(tree,"**",b+".wav"),recursive=True))
        if not hits:
            rows.append({"asset":b,"verdict":"MISSING","why":"no wav in tree"}); continue
        p=hits[0]
        r=V.check(p); r["asset"]=b; r["kind"]="SFX" if b in SFX else "MUS"; r["path"]=p
        r["multi"]=len(hits)
        rows.append(r)
        print("  [%s] %2d/61 %-22s %s tp=%7s crest=%6s dc=%9s"%(label,i,b,r["verdict"],r.get("tp_dbtp"),r.get("crest_db"),r.get("dc")),flush=True)
    out[label]=rows
with open(r"_staging\audio\w6_tree_content.json","w",encoding="utf-8") as f: json.dump(out,f,indent=1)
print("\n=== SUMMARY ===")
for label,rows in out.items():
    np_=sum(1 for r in rows if r["verdict"]=="PASS")
    print("%-6s PASS %d/%d"%(label,np_,len(rows)))
    for r in rows:
        if r["verdict"]!="PASS": print("   FAIL %-22s %s"%(r["asset"],r["why"]))
