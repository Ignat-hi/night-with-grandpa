"""w204_clothapi.py -- what can be READ out of CA_GN_Cloak, and what the wrappers really are.

WHY THIS RUN EXISTS. The distance-scale sweep (w203) closed one branch and left one open:

    md 1.0 / 0.5 / 0.2 / 0.0 all render the same exploded sheet

`SetClothMaxDistanceScale(0)` clamps every simulated vertex to its skinned position, so if that
clamp were operative at all, 0.0 would look like the sim-off control. It does not. So the sheet is
not "travelling further than its max distance allows" -- the constraint-distance lever is dead, and
the number the next lever needs is not in the component.

Two readings are still free, and both are read-only:
  * the CLOTH ASSET's own geometry and LOD structure (`CA_GN_Cloak`), i.e. whether a rest mesh is
    even present, how many LODs it has, and whether any bounds are exposed;
  * the three `ChaosClothAssetSKMClothingAsset` wrappers' REAL reflected property names, which the
    last two runs guessed at and got nothing back from -- `get_editor_property` on an invented name
    raises, and the earlier probe swallowed the raise, so "props={}" was an empty guess and not a
    measurement. Enumerate with `dir()` this time.

No PIE, no mutation: this only introspects. Writes _staging/w204_clothapi.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w204_clothapi.json"
MESH_PATH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
CLOTH_PATH = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w204] " + str(m))


def save():
    S["phase"] = "done"
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def names_of(obj, prefixes=None):
    try:
        out = sorted(n for n in dir(obj) if not n.startswith("_"))
    except Exception as e:
        return ["<dir failed: %s>" % str(e)[:80]]
    if prefixes:
        out = [n for n in out if any(p in n.lower() for p in prefixes)]
    return out


def describe(obj, label, prefixes=None, limit=160):
    rec = {"class": None, "names": []}
    try:
        rec["class"] = obj.get_class().get_name()
    except Exception:
        pass
    rec["names"] = names_of(obj, prefixes)[:limit]
    S[label] = rec
    L("%s class=%s names(%d): %s" % (label, rec["class"], len(rec["names"]),
                                     ",".join(rec["names"])[:1200]))
    return rec


cloth = unreal.load_asset(CLOTH_PATH)
S["cloth_loaded"] = cloth is not None
if cloth is None:
    S["errors"].append("could not load " + CLOTH_PATH)
    save()
    raise SystemExit

describe(cloth, "cloth_asset",
         prefixes=("mesh", "collection", "lod", "bound", "vertex", "sim", "cloth", "skeletal",
                   "asset", "num", "get_"), limit=200)

# every reflected property name that is readable, tried one at a time so the error text survives
GUESS = ("skeletal_mesh", "reference_skeletal_mesh", "simulation_mesh", "physics_asset",
         "cloth_collection", "lod_count", "num_lods", "imported_bounds", "bounds",
         "cloth_asset_soft_object_path", "target_skeletal_mesh")
S["cloth_props"] = {}
for p in GUESS:
    try:
        v = cloth.get_editor_property(p)
        if hasattr(v, "get_name"):
            v = v.get_name()
        S["cloth_props"][p] = {"ok": True, "value": str(v)[:300]}
    except Exception as e:
        S["cloth_props"][p] = {"ok": False, "err": str(e)[:200]}

# the wrappers, this time enumerated instead of guessed
mesh = unreal.load_asset(MESH_PATH)
S["mesh_loaded"] = mesh is not None
if mesh is not None:
    describe(mesh, "skm", prefixes=("cloth", "section", "lod", "sk_"), limit=200)
    try:
        ws = mesh.get_editor_property("mesh_clothing_assets")
        S["wrapper_count"] = len(ws) if ws else 0
        S["wrappers"] = []
        for i, w in enumerate(ws or []):
            rec = {"index": i}
            try:
                rec["class"] = w.get_class().get_name()
            except Exception:
                pass
            rec["names"] = names_of(w)[:200]
            rec["props"] = {}
            for p in ("cloth_asset", "asset_name", "source_section", "lod_index",
                      "simulation_blend_weight", "b_use_simulation", "influence_method",
                      "influence_max_distance"):
                try:
                    v = w.get_editor_property(p)
                    rec["props"][p] = {"ok": True,
                                       "value": (v.get_name() if hasattr(v, "get_name")
                                                 else str(v)[:200])}
                except Exception as e:
                    rec["props"][p] = {"ok": False, "err": str(e)[:120]}
            S["wrappers"].append(rec)
            L("wrapper[%d] class=%s" % (i, rec.get("class")))
    except Exception as e:
        S["errors"].append("wrappers: " + str(e)[:200])

    # which asset is bound to which (lod, section) -- try both spellings the build might use
    section_map = {}
    for meth in ("get_section_clothing_asset", "get_section_cloth_asset"):
        f = getattr(mesh, meth, None)
        if f is None:
            section_map["_missing_" + meth] = True
            continue
        for lod in range(2):
            for sec in range(4):
                try:
                    a = f(lod, sec)
                except Exception as e:
                    section_map["_err_%s_%d_%d" % (meth, lod, sec)] = str(e)[:90]
                    continue
                if a is not None:
                    section_map["L%dS%d" % (lod, sec)] = a.get_name()
    S["section_map"] = section_map

save()
L("DONE errors=%d" % len(S["errors"]))
