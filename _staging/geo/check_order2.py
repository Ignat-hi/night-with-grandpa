import json, re
lines = open(r"E:/GNight/_staging/geo/GN_CloakCloth_sim.fbx", encoding="utf-8", errors="replace").read().splitlines()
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
_, tv = node("Vertices")
V=[tuple(float(x)*100.0 for x in tv[i*3:i*3+3]) for i in range(len(tv)//3)]  # metres -> cm
side=json.load(open(r"E:/GNight/_staging/geo/GN_CloakCloth_sim.pin.json",encoding="utf-8"))
vc=side["vertex_colours"]; n=min(len(V),len(vc)); tol=1e-3
def bad(a,b): return abs(a-b)>tol
dis=[i for i in range(n) if bad(vc[i]["p_m"][0]*100,V[i][0]) or bad(vc[i]["p_m"][1]*100,V[i][1]) or bad(vc[i]["p_m"][2]*100,V[i][2])]
print("after x100: DISAGREE %d of %d   (C++ reported 4449 of 4586)" % (len(dis), n))
axis_x=sum(1 for i in range(n) if bad(vc[i]["p_m"][0]*100,V[i][0]))
axis_y=sum(1 for i in range(n) if bad(vc[i]["p_m"][1]*100,V[i][1]))
axis_z=sum(1 for i in range(n) if bad(vc[i]["p_m"][2]*100,V[i][2]))
print("  per-axis: x=%d y=%d z=%d" % (axis_x,axis_y,axis_z))
negx=sum(1 for i in range(n) if abs(vc[i]["p_m"][0]*100+V[i][0])<=tol)
print("  match if fbx.x NEGATED: %d of %d" % (negx,n))
print("first 4 rows:")
for i in range(4):
    print("  pos %d v=%-5d sidecar=(%9.4f,%9.4f,%9.4f) fbx*100=(%9.4f,%9.4f,%9.4f)" % (
      i,vc[i]["v"],vc[i]["p_m"][0]*100,vc[i]["p_m"][1]*100,vc[i]["p_m"][2]*100,V[i][0],V[i][1],V[i][2]))
print("counts.verts_authored=%d verts_used=%d ; sidecar len=%d ; fbx len=%d" % (
  side["counts"]["verts_authored"], side["counts"]["verts_used"], len(vc), len(V)))
