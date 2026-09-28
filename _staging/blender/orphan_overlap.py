# orphan_overlap.py -- why the sheet vertex counts do not sum to the mesh total.
#
# usage: blender --background --factory-startup --python orphan_overlap.py
#
# The split verifier failed one arithmetic check: cloak(10330) + hood(6372) =
# 16702, but 16715 - 16(orphan) = 16699. The three extra vertices mean the
# orphan is NOT fully detached -- some of its vertices are shared, by INDEX,
# with the cloak. That matters: it means the orphan is partly welded into the
# cloak, so deleting the orphan's FACES is safe while deleting its vertices
# would have opened holes in the cloak. This script measures exactly how many.

import bpy

bpy.ops.wm.open_mainfile(filepath=r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend")
src = bpy.data.objects["GN_Cloth_Source"]
me = src.data
faces = [tuple(pp.vertices) for pp in me.polygons]


def efi(fs):
    m = {}
    for i, vs in enumerate(fs):
        n = len(vs)
        for k in range(n):
            a, b = vs[k], vs[(k + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(i)
    return m


e = efi(faces)
adj = {}
for k, fl in e.items():
    if len(fl) == 2 and fl[0] != fl[1]:
        adj.setdefault(fl[0], []).append(fl[1])
        adj.setdefault(fl[1], []).append(fl[0])
seen = set()
comps = []
for i in range(len(faces)):
    if i in seen:
        continue
    st, c = [i], []
    seen.add(i)
    while st:
        u = st.pop()
        c.append(u)
        for v in adj.get(u, ()):
            if v not in seen:
                seen.add(v)
                st.append(v)
    comps.append(c)
comps.sort(key=len, reverse=True)

sets = []
for c in comps:
    s = set()
    for i in c:
        s.update(faces[i])
    sets.append(s)
names = ["CLOAK", "HOOD", "ORPHAN"]

print("## total mesh vertices  = %d" % len(me.vertices))
print("## total cloth faces    = %d" % len(faces))
for n, s in zip(names, sets):
    print("## %-7s used verts = %d" % (n, len(s)))
print("## sum of sheet used-verts = %d  (mesh has %d, difference %d)"
      % (sum(len(s) for s in sets), len(me.vertices),
         sum(len(s) for s in sets) - len(me.vertices)))
print("")
for i in range(3):
    for j in range(i + 1, 3):
        ov = sets[i] & sets[j]
        print("## OVERLAP %s ^ %s = %d verts %s"
              % (names[i], names[j], len(ov), sorted(ov) if len(ov) <= 20 else ""))
        for v in sorted(ov):
            c = me.vertices[v].co
            print("##    v%-6d co=(%.4f,%.4f,%.4f)" % (v, c.x, c.y, c.z))

orph_faces = [faces[i] for i in comps[2]]
print("")
print("## orphan faces = %d" % len(orph_faces))
shared = sorted(sets[2] & sets[0])
for v in shared:
    no = sum(1 for f in orph_faces if v in f)
    nc = sum(1 for i in comps[0] for f in [faces[i]] if v in f)
    print("## shared v%-6d used by %d orphan face(s) and %d cloak face(s)"
          % (v, no, nc))
print("")
print("## -> the split keeps %d unique verts (cloak %d + hood %d);"
      % (len(sets[0]) + len(sets[1]), len(sets[0]), len(sets[1])))
print("##    the orphan contributed %d vertices that no other sheet used"
      % len(sets[2] - sets[0] - sets[1]))
