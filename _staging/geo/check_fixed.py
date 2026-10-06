import json, re, sys
d = sys.argv[1]
lines = open(d+"/GN_CloakCloth_sim.fbx", encoding="utf-8", errors="replace").read().splitlines()
def node(name):
    hi = next(i for i,l in enumerate(lines) if l.strip().startswith(name+":"))
    m = re.search(r"\*(\d+)", lines[hi]); declared=int(m.group(1))
    toks=[]; i=hi+1
    while i < len(lines):
        s=lines[i].strip()
        if s.startswith("}"): break
        if s.startswith("a:"): s=s[2:]
        toks += [t for t in s.split(",") if t.strip()!=""]
        i+=1
    return declared, toks
for nm in ("Vertices","PolygonVertexIndex","Normals","Colors","UV","UVIndex"):
    dec,t = node(nm); print("  %-20s declared=%-6d parsed=%d" % (nm, dec, len(t)))
_, tv = node("Vertices")
V=[tuple(float(x)*100.0 for x in tv[i*3:i*3+3]) for i in range(len(tv)//3)]
side=json.load(open(d+"/GN_CloakCloth_sim.pin.json",encoding="utf-8"))
vc=side["vertex_colours"]; n=min(len(V),len(vc)); tol=1e-3
dis=[i for i in range(n) if abs(vc[i]["p_m"][0]*100-V[i][0])>tol or abs(vc[i]["p_m"][1]*100-V[i][1])>tol or abs(vc[i]["p_m"][2]*100-V[i][2])>tol]
print("POSITION DISAGREEMENTS: %d of %d" % (len(dis), n))
print("bounds cm: x[%.4f,%.4f] y[%.4f,%.4f] z[%.4f,%.4f]" % (
  min(v[0] for v in V),max(v[0] for v in V),min(v[1] for v in V),max(v[1] for v in V),min(v[2] for v in V),max(v[2] for v in V)))
bp=side["bounds_cm_predicted"]
print("sidecar bounds_cm_predicted x[%.4f,%.4f] y[%.4f,%.4f] z[%.4f,%.4f]" % (bp["x"][0],bp["x"][1],bp["y"][0],bp["y"][1],bp["z"][0],bp["z"][1]))
for ax,i in (("x",0),("y",1),("z",2)):
    lo=min(v[i] for v in V); hi=max(v[i] for v in V)
    print("  %s dev: lo %+.4f cm, hi %+.4f cm" % (ax, abs(lo-bp[ax][0]), abs(hi-bp[ax][1])))
_,tu = node("UVIndex")
ui=[int(float(x)) for x in tu]
print("UVIndex identity: %d of %d differ from own index" % (sum(1 for i,x in enumerate(ui) if x!=i), len(ui)))
