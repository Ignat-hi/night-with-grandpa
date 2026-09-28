# cloth_split_verify.py -- INDEPENDENT re-measure of the split, fresh process.
#
# usage: blender --background --factory-startup --python cloth_split_verify.py
#
# Reads GN_Endo_v47_ClothSplit.blend and the two exported .obj files from disk and
# re-derives every number from scratch. It imports nothing from
# cloth_split_for_sim.py, on purpose: a check that shares code with the writer
# cannot catch the writer. (Same rule CLOTH_PREP.md:349-353 states after the
# `A + A.T` Dirichlet bug.)

import bpy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DST = os.path.join(OUT, "GN_Endo_v47_ClothSplit.blend")
SRC = r"E:\GNight\Art\WIP\GN_Endo_v46_ClothPrep.blend"
CLOAK, HOOD = "GN_Cloak_Sim", "GN_Hood_Rigid"

FAILS = []


def p(s=""):
    for ln in str(s).split("\n"):
        print("## " + ln, flush=True)


def check(label, got, want, tol=0.0):
    ok = (abs(got - want) <= tol) if isinstance(want, (int, float)) else (got == want)
    p("  [%s] %-46s got=%-14s want=%s" % ("PASS" if ok else "FAIL", label,
                                          got, want))
    if not ok:
        FAILS.append(label)
    return ok


def rule(t):
    p("")
    p("=" * 78)
    p(t)
    p("=" * 78)


def efi_of(faces):
    m = {}
    for i, vs in enumerate(faces):
        n = len(vs)
        for k in range(n):
            a, b = vs[k], vs[(k + 1) % n]
            m.setdefault((a, b) if a < b else (b, a), []).append(i)
    return m


def read_obj(path):
    v, vt, f, o, usemtl, mtllib, s = 0, 0, 0, [], 0, 0, []
    zs = []
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            t = line.split()
            if not t:
                continue
            if t[0] == "v":
                v += 1
                zs.append(float(t[3]))
            elif t[0] == "vt":
                vt += 1
            elif t[0] == "f":
                f += 1
            elif t[0] == "o":
                o.append(t[1] if len(t) > 1 else "")
            elif t[0] == "usemtl":
                usemtl += 1
            elif t[0] == "mtllib":
                mtllib += 1
            elif t[0] == "s":
                s.append(line.strip())
    return dict(v=v, vt=vt, f=f, o=o, usemtl=usemtl, mtllib=mtllib, s=s,
                zmin=min(zs), zmax=max(zs))


def topo(faces):
    e = efi_of(faces)
    V = len({v for f in faces for v in f})
    E = len(e)
    F = len(faces)
    b = sum(1 for k, fl in e.items() if len(fl) == 1)
    nm = sum(1 for k, fl in e.items() if len(fl) > 2)
    chi = V - E + F
    return dict(V=V, E=E, F=F, boundary=b, nonmanifold=nm, chi=chi,
                genus=(2.0 - b - chi) / 2.0)


rule("SOURCE .blend must be untouched by the writer")
p("  %s size=%d" % (SRC, os.path.getsize(SRC)))
check("v46 size == 10052830 (the size the recon measured)",
      os.path.getsize(SRC), 10052830)

rule("OUTPUT .blend opens and contains the two sheets")
check("v47 exists", os.path.exists(DST), True)
bpy.ops.wm.open_mainfile(filepath=DST)
p("  objects: %s" % [(o.name, o.type) for o in bpy.data.objects])
check("GN_Cloak_Sim present", CLOAK in bpy.data.objects, True)
check("GN_Hood_Rigid present", HOOD in bpy.data.objects, True)
check("GN_Cloth_Source gone (replaced by the split)",
      "GN_Cloth_Source" in bpy.data.objects, False)

rule("TOPOLOGY re-derived from the saved .blend")
for nm, want in ((CLOAK, dict(V=10330, F=19880, boundary=824, chi=-22)),
                 (HOOD, dict(V=6372, F=12744, boundary=0, chi=0))):
    ob = bpy.data.objects[nm]
    fs = [tuple(pp.vertices) for pp in ob.data.polygons]
    t = topo(fs)
    p("")
    p("  %s : V=%d E=%d F=%d boundary=%d nonmanifold=%d chi=%d genus=%.1f"
      % (nm, t["V"], t["E"], t["F"], t["boundary"], t["nonmanifold"],
         t["chi"], t["genus"]))
    for k, w in want.items():
        check("%s %s" % (nm, k), t[k], w)
    zz = [v.co.z for v in ob.data.vertices]
    p("     z=[%.6f..%.6f]" % (min(zz), max(zz)))
    if nm == CLOAK:
        check("cloak top z (shoulder ring)", round(max(zz), 4), 1.4402, 1e-4)
        check("cloak hem z", round(min(zz), 4), 0.1273, 1e-4)
        check("cloak is SIMULABLE (boundary > 0)", t["boundary"] > 0, True)
    else:
        check("hood crown z", round(max(zz), 4), 1.8956, 1e-4)
        check("hood bottom z", round(min(zz), 4), 1.4740, 1e-4)
        check("hood has NO rim (boundary == 0)", t["boundary"], 0)
        check("hood is a closed TORUS (genus == 1)", t["genus"], 1.0)
        check("hood is therefore NOT simulable",
              t["boundary"] > 0, False)

rule("SHEET DISJOINTNESS -- the whole point of the split")
a = {v.co[:] for v in bpy.data.objects[CLOAK].data.vertices}
bset = {v.co[:] for v in bpy.data.objects[HOOD].data.vertices}
inter = a & bset
check("cloak/hood share 0 vertices", len(inter), 0)
# The expected total is 16702, NOT 16715-16=16699. orphan_overlap.py measured
# that the orphan shares exactly 3 vertices BY INDEX with the cloak
# (v13, v764, v765), so only 13 of its 16 vertices are its own. Dropping the
# orphan therefore removes 13 vertices, not 16.
check("cloak+hood verts == 16702 (= 16715 - 13 orphan-only verts)",
      len(a) + len(bset), 16702)

rule("PIN GROUP re-derived from the saved .blend")
for nm, want_pinned, want_free_total in ((CLOAK, True, 10330), (HOOD, False, 6372)):
    ob = bpy.data.objects[nm]
    pg = ob.vertex_groups.get("GN_ClothPin")
    check("%s has GN_ClothPin" % nm, pg is not None, True)
    ids = {}
    for v in ob.data.vertices:
        for gd in v.groups:
            if pg and gd.group == pg.index and gd.weight > 0.0:
                ids[v.index] = round(gd.weight, 4)
    p("  %s: %d pinned / %d total" % (nm, len(ids), want_free_total))
    if want_pinned:
        check("cloak pin count", len(ids), 2757)
        ws = sorted(set(ids.values()))
        p("     distinct weights: %d values, min=%.4f max=%.4f"
          % (len(ws), min(ws), max(ws)))
        check("cloak has weight 1.0 pins", max(ws), 1.0)
        check("cloak has a graded falloff (not binary)", len(ws) > 2, True)
        zz = [ob.data.vertices[i].co.z for i in ids if ids[i] >= 1.0]
        p("     the weight-1.0 ring sits at z=[%.4f..%.4f] (shoulder/collar)"
          % (min(zz), max(zz)))
        check("weight-1.0 ring is at the shoulder ring, not the hem",
              round(min(zz), 2) >= 1.40, True)
    else:
        check("hood pin count kept verbatim", len(ids), 481)
        check("hood pins are all 1.0 (unchanged record)", sorted(set(ids.values())), [1.0])

rule("UV LAYERS carried through the split")
for nm in (CLOAK, HOOD):
    ob = bpy.data.objects[nm]
    names = [l.name for l in ob.data.uv_layers]
    p("  %s: %s active='%s'" % (nm, names, ob.data.uv_layers.active.name))
    check("%s keeps both UV layers" % nm, len(names), 2)
    check("%s active layer is the TrimChart" % nm,
          ob.data.uv_layers.active.name, "GN_Cloth_UV0_TrimChart")

rule("SKINNING carried through the split")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"]
check("armature present", len(arm), 1)
check("armature bone count == 24", len(arm[0].data.bones), 24)
for nm in (CLOAK, HOOD):
    ob = bpy.data.objects[nm]
    mods = [(m.name, m.type, m.object.name if getattr(m, "object", None) else None)
            for m in ob.modifiers]
    p("  %s modifiers: %s  parent=%s" % (nm, mods,
                                         ob.parent.name if ob.parent else None))
    check("%s has the armature modifier" % nm,
          any(t == 'ARMATURE' for _, t, _ in mods), True)
    check("%s is parented to the armature" % nm,
          ob.parent.name if ob.parent else None, "GN_Endo")
    check("%s keeps all 24 vertex groups" % nm, len(ob.vertex_groups), 24)

rule("EXPORTED .obj FILES -- re-parsed from disk")
for nm, wantv, wantf, wantz0, wantz1 in ((CLOAK, 10330, 19880, 0.127282, 1.440151),
                                          (HOOD, 6372, 12744, 1.474019, 1.895648)):
    path = os.path.join(OUT, nm + ".obj")
    check("%s.obj exists" % nm, os.path.exists(path), True)
    d = read_obj(path)
    p("  %s.obj : v=%d f=%d vt=%d o=%s usemtl=%d mtllib=%d s=%s z=[%.6f..%.6f]"
      % (nm, d["v"], d["f"], d["vt"], d["o"], d["usemtl"], d["mtllib"], d["s"],
         d["zmin"], d["zmax"]))
    check("%s.obj v" % nm, d["v"], wantv)
    check("%s.obj f" % nm, d["f"], wantf)
    check("%s.obj exactly one object group" % nm, len(d["o"]), 1)
    check("%s.obj exactly one usemtl" % nm, d["usemtl"], 1)
    check("%s.obj no mtllib" % nm, d["mtllib"], 0)
    check("%s.obj exactly one 's 1' smoothing line" % nm, d["s"], ["s 1"])
    check("%s.obj z min" % nm, round(d["zmin"], 6), wantz0, 1e-6)
    check("%s.obj z max" % nm, round(d["zmax"], 6), wantz1, 1e-6)

rule("FBX -- all 24 bone names present in each")
for nm in (CLOAK, HOOD):
    path = os.path.join(OUT, nm + ".fbx")
    check("%s.fbx exists" % nm, os.path.exists(path), True)
    raw = open(path, "rb").read()
    bn = [b.name for b in arm[0].data.bones]
    miss = [b for b in bn if raw.count(b.encode()) == 0]
    p("  %s.fbx : %d bytes, bones %d/%d, missing=%s"
      % (nm, len(raw), len(bn) - len(miss), len(bn), miss))
    check("%s.fbx carries all 24 bones" % nm, miss, [])

rule("RESULT")
if FAILS:
    p("  %d CHECK(S) FAILED:" % len(FAILS))
    for f in FAILS:
        p("    - %s" % f)
else:
    p("  ALL CHECKS PASSED")
print("## EXIT %d" % (1 if FAILS else 0), flush=True)
