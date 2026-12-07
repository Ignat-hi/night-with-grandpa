"""w186_sheet_diff.py -- is the re-extracted cloth sheet the same SURFACE as the old one?

The extraction ran against the promoted FBX and the file hash changed, which is not the same thing as
the geometry changing. A repair that deletes 16 vertices and adds 386 can renumber everything the
extractor walks, so the byte hash can move while the surface stays identical. Two different claims,
and only one of them requires re-authoring the cloth asset:

  * same surface, different order  -> the existing CA_GN_Cloak still describes this garment;
  * different surface              -> the cloth asset has to be re-authored.

So compare the multiset of vertex positions (to 1e-4 cm) and the multiset of triangles expressed as
sorted position triples, which are invariant to renumbering, and report both the raw order-sensitive
comparison and the invariant one.

Run: python _staging/w186_sheet_diff.py
"""

import json

NEW = r"E:/GNight/_staging/geo/GN_CloakCloth_sim.cape_sheet.json"
OLD = r"E:/GNight/_staging/geo/GN_CloakCloth_sim.cape_sheet.json.w185prev"
OUT = r"E:/GNight/_staging/w186_sheet_diff.json"


def load(p):
    with open(p, "r") as f:
        return json.load(f)


def q(v, nd=4):
    return (round(float(v[0]), nd), round(float(v[1]), nd), round(float(v[2]), nd))


def main():
    a, b = load(NEW), load(OLD)
    R = {"new_keys": sorted(a.keys()), "old_keys": sorted(b.keys())}

    for key in ("verts_cm", "verts", "positions", "pos"):
        if key in a and key in b:
            R["vertex_key"] = key
            break
    vk = R.get("vertex_key")
    va, vb = a[vk], b[vk]
    R["counts"] = {"new": len(va), "old": len(vb)}
    print("[w186] vertex arrays: new=%d old=%d (key=%s)" % (len(va), len(vb), vk))

    sa = sorted(q(v) for v in va)
    sb = sorted(q(v) for v in vb)
    R["same_order"] = [q(v) for v in va] == [q(v) for v in vb]
    R["same_multiset"] = sa == sb
    print("[w186] same vertex order: %s   same vertex multiset: %s" % (R["same_order"], R["same_multiset"]))
    if sa != sb:
        only_a = [v for v in sa if v not in sb]
        only_b = [v for v in sb if v not in sa]
        R["verts_only_new"] = len(only_a)
        R["verts_only_old"] = len(only_b)
        R["sample_only_new"] = only_a[:6]
        R["sample_only_old"] = only_b[:6]
        print("[w186] vertices only in new: %d   only in old: %d" % (len(only_a), len(only_b)))
        for v in only_a[:6]:
            print("[w186]   new-only %s" % (v,))
        for v in only_b[:6]:
            print("[w186]   old-only %s" % (v,))

    # triangles, renumbered to position tuples
    tk = None
    for key in ("tris", "triangles", "faces", "indices"):
        if key in a and key in b:
            tk = key
            break
    R["triangle_key"] = tk
    if tk:
        ta, tb = a[tk], b[tk]
        R["tri_counts"] = {"new": len(ta), "old": len(tb)}
        print("[w186] triangle arrays: new=%d old=%d" % (len(ta), len(tb)))
        ta_set = sorted(tuple(sorted(q(va[i]) for i in t)) for t in ta)
        tb_set = sorted(tuple(sorted(q(vb[i]) for i in t)) for t in tb)
        R["same_triangle_multiset"] = ta_set == tb_set
        print("[w186] same triangle multiset (position-based): %s" % R["same_triangle_multiset"])
        if ta_set != tb_set:
            onlya = [t for t in ta_set if t not in tb_set]
            onlyb = [t for t in tb_set if t not in ta_set]
            R["tris_only_new"] = len(onlya)
            R["tris_only_old"] = len(onlyb)
            R["sample_tri_only_new"] = onlya[:4]
            R["sample_tri_only_old"] = onlyb[:4]
            print("[w186] triangles only in new: %d   only in old: %d" % (len(onlya), len(onlyb)))
            for t in onlya[:3]:
                print("[w186]   new-only tri %s" % (t,))
            for t in onlyb[:3]:
                print("[w186]   old-only tri %s" % (t,))

    # anything else that must match: component ids, normals count, unroll axis
    for key in a:
        if key in ("verts_cm", "verts", "positions", "pos", "tris", "triangles", "faces", "indices"):
            continue
        if key in b:
            same = a[key] == b[key]
            print("[w186] field %-24s same=%s" % (key, same))
            R.setdefault("other_fields", {})[key] = same

    verdict = "IDENTICAL" if R.get("same_multiset") and R.get("same_triangle_multiset") else "DIFFERENT"
    R["verdict"] = verdict
    print("[w186] VERDICT: %s" % verdict)
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1, default=str)
    print("[w186] wrote " + OUT)


main()
