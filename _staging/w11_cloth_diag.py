import unreal, json

OUT = []
def p(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    unreal.log(s)

def try_get(obj, prop):
    try:
        return obj.get_editor_property(prop)
    except Exception as e:
        return "ERR:%s" % (str(e)[:90],)

def dump(obj, props, label):
    p("-- %s = %s" % (label, obj.get_name() if hasattr(obj,'get_name') else obj))
    for pr in props:
        v = try_get(obj, pr)
        p("     %-34s %s" % (pr, v))

p("=== W11 CLOTH DIAGNOSTIC START ===")

# ---- 1. what cloth assets exist -------------------------------------------------
p("[1] CLOTH ASSETS")
ca = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/CA_GN_Cloak")
p("    CA_GN_Cloak -> %s  class=%s" % (ca, ca.get_class().get_name() if ca else None))
if ca:
    dump(ca, ["skeleton", "physics_asset"], "ChaosClothAsset")

# ---- 2. the two candidate meshes: v43 (cloth-bound per brief) and GN_Grandpa (in BP_Threat)
p("")
p("[2] SKELETAL MESHES")
for path in ("/Game/GN_Character/GN_Grandpa_v43", "/Game/GN_Character/GN_Grandpa"):
    sm = unreal.EditorAssetLibrary.load_asset(path)
    if not sm:
        p("    %s -> NOT LOADED" % path)
        continue
    p("    %s -> %s class=%s" % (path, sm.get_name(), sm.get_class().get_name()))
    pa = try_get(sm, "physics_asset")
    p("       physics_asset = %s" % (pa,))
    if hasattr(pa, "get_editor_property"):
        setups = try_get(pa, "skeletal_body_setups")
        if isinstance(setups, list):
            p("       BODY COUNT = %d" % len(setups))
            for b in setups:
                bn = b.get_editor_property("bone_name") if hasattr(b,'get_editor_property') else "?"
                p("          body: %s" % (bn,))
        else:
            p("       skeletal_body_setups -> %s" % (setups,))
    else:
        p("       physics_asset is NOT an asset object (%s) -- mesh carries none" % type(pa).__name__)

# ---- 3. which skeletal meshes actually carry a clothing section -----------------
p("")
p("[3] CLOTHING SECTIONS PER MESH (runtime binding)")
for path in ("/Game/GN_Character/GN_Grandpa_v43", "/Game/GN_Character/GN_Grandpa"):
    sm = unreal.EditorAssetLibrary.load_asset(path)
    if not sm:
        continue
    n = -1
    try:
        n = len(sm.get_editor_property("mesh_clothing_assets"))
        p("    %s : mesh_clothing_assets = %d" % (path, n))
        if n:
            for i, sec in enumerate(sm.get_editor_property("mesh_clothing_assets")):
                p("        [%d] %s" % (i, sec))
    except Exception as e:
        p("    %s : mesh_clothing_assets ERR %s" % (path, str(e)[:90]))

# ---- 4. enumerate EVERY skeletal mesh in GN_Character and its cloth count -------
p("")
p("[4] CENSUS: every skeletal mesh asset -> cloth sections")
try:
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    allassets = ar.get_assets_by_path("/Game/GN_Character", recursive=True)
    for a in allassets:
        if "SkeletalMesh" not in a.asset_class_path.asset_name:
            pass
        if a.asset_class_path.asset_name not in ("SkeletalMesh",):
            continue
        o = a.get_asset()
        try:
            cnt = len(o.get_editor_property("mesh_clothing_assets"))
        except Exception:
            cnt = "?"
        p("    %-46s cloth_sections=%s" % (a.asset_name, cnt))
except Exception as e:
    p("    census ERR %s" % (str(e)[:120],))

# ---- 5. solver cvars in this build ---------------------------------------------
p("")
p("[5] CHAOS CLOTH CVARS (current values)")
for cv in ("p.ChaosClothAsset.SimulationDataCheckFinite",
           "p.ChaosClothAsset.SimulationDataResetOnNonFinite",
           "p.ChaosCloth.Solver.Iterations",
           "p.ChaosCloth.Solver.SubstepCount",
           "p.ChaosCloth.Solver.PositionIterations",
           "p.ChaosCloth.Solver.VelocityIterations",
           "p.ChaosCloth.Solver.Dt",
           "p.ChaosCloth.Solver.MaxVelocity",
           "p.ChaosCloth.Solver.CollisionMargin",
           "p.ChaosCloth.Solver.FrictionCoefficient"):
    try:
        v = unreal.SystemLibrary.get_console_variable_string_value(cv)
    except Exception as e:
        v = "ERR %s" % (str(e)[:60],)
    p("    %-52s = %s" % (cv, v))

p("=== W11 CLOTH DIAG END ===")
try:
    with open(r"E:\GNight\_staging\w11_cloth_diag.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT))
except Exception as e:
    unreal.log("WRITE FAIL %s" % e)