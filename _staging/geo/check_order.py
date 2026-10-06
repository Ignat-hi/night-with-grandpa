import json, re
lines = open(r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx", encoding="utf-8", errors="replace").read().splitlines()
def node(name):
    hi = next(i for i,l in enumerate(lines) if l.strip().startswith(name+":"))
    m = re.search(r"\*(\d+)", lines[hi]); declared = int(m.group(1))
    toks=[]; i=hi+1
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("}"): break
        if s.startswith("a:"): s = s[2:]
        toks += [t for t in s.split(",") if t.strip()!=""]
        i += 1
    return declared, toks
dec, toks = node("Vertices")
print("Vertices declared=%d tokens=%d verts=%d" % (dec, len(toks), len(toks)/3))
V = [tuple(float(x) for x in toks[i*3:i*3+3]) for i in range(len(toks)//3)]
side = json.load(open(r"E:/GNight/_staging/geo/GN_CloakCloth_sim.pin.json", encoding="utf-8"))
vc = side["vertex_colours"]; n=min(len(V),len(vc)); tol=1e-3
dis=[i for i in range(n) if (abs(vc[i]["p_m"][0]*100-V[i][0])>tol or abs(vc[i]["p_m"][1]*100-V[i][1])>tol or abs(vc[i]["p_m"][2]*100-V[i][2])>tol)]
print("DISAGREE: %d of %d   (C++ said 4449 of 4586)" % (len(dis), n))
print("first 3:")
for i in dis[:3]:
    print("  pos %4d v=%4d sidecar*100=(%9.4f,%9.4f,%9.4f) fbx=(%9.4f,%9.4f,%9.4f)" % (
        i, vc[i]["v"], vc[i]["p_m"][0]*100, vc[i]["p_m"][1]*100, vc[i]["p_m"][2]*100, V[i][0],V[i][1],V[i][2]))
for off in range(-2,3):
    good=sum(1 for i in range(max(0,-off),min(n,n-off))
             if abs(vc[i]["p_m"][0]*100-V[i+off][0])<=tol and abs(vc[i]["p_m"][1]*100-V[i+off][1])<=tol and abs(vc[i]["p_m"][2]*100-V[i+off][2])<=tol)
    print("  offset %+d -> %d/%d" % (off,good,n))
print("fbx bounds cm: x[%.4f,%.4f] y[%.4f,%.4f] z[%.4f,%.4f]" % (
  min(v[0] for v in V),max(v[0] for v in V),min(v[1] for v in V),max(v[1] for v in V),min(v[2] for v in V),max(v[2] for v in V)))
print("sidecar bounds_cm_predicted:", side["bounds_cm_predicted"])
print("first 6 sidecar v values:", [vc[i]["v"] for i in range(6)])
print("last 3 sidecar v values:", [vc[i]["v"] for i in range(len(vc)-3,len(vc))])
