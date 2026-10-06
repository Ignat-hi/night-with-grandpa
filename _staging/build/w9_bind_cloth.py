# W9 JOB 2: bind CA_GN_Cloak to GN_Grandpa section 2 using the three-write recipe.
#
# Reads a BEFORE census, runs the binder, then an AFTER census, and prints every line
# prefixed [W9CLOTH] so the run_pyscript log can be grepped for exactly this tag.
#
# The section index is NOT taken on faith from the brief: it is discovered by matching the
# material name GN_Cloth against the mesh's own sections, and the discovered value is
# printed. A wrong section index writes a valid-looking garment onto the wrong geometry.

import unreal

TAG = "[W9CLOTH]"


def p(msg):
    unreal.log("{} {}".format(TAG, msg))


def material_names_of(mesh):
    """Material slot name per section, in section order."""
    out = []
    try:
        slots = mesh.get_editor_property("materials")
    except Exception:
        return out
    for s in slots:
        try:
            mat = s.get_editor_property("material_interface")
        except Exception:
            mat = None
        out.append(mat.get_name() if mat else "<none>")
    return out


def find_cloth_section(mesh, wanted="GN_Cloth"):
    names = material_names_of(mesh)
    p("materials_per_section={}".format(names))
    for i, n in enumerate(names):
        if wanted in n:
            return i
    return -1


def census(mesh, lod, section, label):
    """Everything measurable about the binding, from the engine's own accessors."""
    d = {"label": label}
    try:
        arr = mesh.get_editor_property("mesh_clothing_assets")
        d["clothing_array_len"] = len(arr)
        d["clothing_array"] = [a.get_name() if a else None for a in arr]
    except Exception as e:
        d["clothing_array_err"] = str(e)
    # GetSectionClothingAsset is not a reflected getter, so this is answered by the
# library's own census, which calls the engine function directly.
    try:
        res = unreal.GNClothAuthorLibrary.census_cloth_binding(
            mesh.get_path_name(), LOD, section)
        d["census_passed"] = res.get_editor_property("passed")
        d["census_failures"] = res.get_editor_property("failures")
        stages = []
        for s in res.get_editor_property("stages"):
            stages.append({
                "name": s.get_editor_property("stage"),
                "passed": s.get_editor_property("passed"),
                "detail": s.get_editor_property("notes"),
            })
        d["census_stages"] = stages
    except Exception as e:
        d["census_err"] = str(e)
    p("CENSUS {} = {}".format(label, d))
    return d


MESH = "/Game/GN_Character/GN_Grandpa_v43"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
LOD = 0

mesh = unreal.load_asset(MESH)
cloth = unreal.load_asset(CLOTH)
p("mesh_loaded={} cloth_loaded={}".format(bool(mesh), bool(cloth)))
if not mesh or not cloth:
    p("FATAL load failed")
    raise SystemExit(1)

sec = find_cloth_section(mesh)
p("discovered_cloth_section_index={}".format(sec))
if sec < 0:
    p("FATAL no section carries GN_Cloth")
    raise SystemExit(1)

census(mesh, LOD, sec, "BEFORE")

p("--- calling BindClothAssetToSection ---")
# The UFUNCTION has a `FString& Failures` out-param, so Python returns a TUPLE
# (Result, Failures) rather than the struct alone.
ret = unreal.GNClothAuthorLibrary.bind_cloth_asset_to_section(
    CLOTH,
    MESH,
    LOD,
    sec,
    LOD,
)
if isinstance(ret, tuple):
    res, out_failures = ret[0], ret[1]
    p("out_param_failures={}".format(out_failures))
else:
    res = ret
    p("returned a bare struct (no out-param tuple)")
p("bind b_passed={}".format(res.get_editor_property("passed")))
p("bind failures={}".format(res.get_editor_property("failures")))
for s in res.get_editor_property("stages"):
    nums = {}
    try:
        n = s.get_editor_property("numbers")
        for k in n.keys():
            nums[str(k)] = n[k]
    except Exception:
        pass
    p("  stage {:<20} passed={} detail={} numbers={}".format(
        s.get_editor_property("stage"), s.get_editor_property("passed"),
        s.get_editor_property("notes"), nums))

after = census(mesh, LOD, sec, "AFTER")
p("W9CLOTH_DONE passed={}".format(res.get_editor_property("passed")))


