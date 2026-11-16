"""w259_fix_cloth_orm.py -- wire GN_Cloth's ORM channels the way the texture was authored.

THE DEFECT, measured. T_GNCloth_ORM.png (the corrected 2k map, verified by _staging/author_orm.py)
carries the UE packing R = AmbientOcclusion 1.00, G = Roughness 0.85, B = Metallic 0.00 -- the script
that authored it says so in its own comment, and the pixel means confirm it. The material wires

    metallic  <- ComponentMask(G)      -> 0.85
    roughness <- ComponentMask(B)      -> 0.00

so the cloak is rendered as METAL 0.85 at ROUGHNESS 0.00: chrome foil. That is exactly what the frame
of record shows (Saved/shots/w228_b_front.png: pale, hard-edged, high-specular sheet that reflects
the gravel and the sky), and it is why a genuinely near-black albedo reads as a white surface.

It also explains the history. The ORM map was once a placeholder RGB(255,0,155), which against these
swapped masks gave metallic 0.00 / roughness 0.61 -- dull but at least a dielectric. The "fix the
white cloak" commit replaced the texture and measured the pixels, and never re-read the material, so
it moved the surface from dull plastic to foil and the appearance never became cloth.

WHAT THIS CHANGES, and nothing else: two ComponentMask channel flags on one material.
    metallic  <- B   (0.00)
    roughness <- G   (0.85)

GN_Metal carries the same wiring but is deliberately NOT touched: its two channels measure 0.30 and
0.39, so the swap costs it 0.09 in each direction and no artefact has been reported or measured on
it. Changing a surface nobody has complained about, on a suspicion rather than a measurement, is how
this project has broken working things before.

Every mutation is preceded by an assertion that the node it is about to edit is the ComponentMask it
expects, and the whole graph is re-read afterwards, so a silent no-op is visible rather than assumed.

Run: UnrealEditor.exe <project> -ExecutePythonScript="E:/GNight/_staging/w259_fix_cloth_orm.py"
Writes _staging/w259_fix_cloth_orm.json
"""

import json

import unreal

OUT = r"E:/GNight/_staging/w259_fix_cloth_orm.json"
PATH = "/Game/GN_Character/GN_Cloth.GN_Cloth"

R = {"path": PATH, "before": {}, "after": {}, "changes": [], "errors": [], "saved": None}

mel = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty


def read(node):
    if node is None:
        return None
    d = {"class": node.get_class().get_name()}
    for k in ("r", "g", "b", "a"):
        try:
            d[k] = bool(node.get_editor_property(k))
        except Exception:
            pass
    try:
        t = node.get_editor_property("texture")
        if t:
            d["texture"] = t.get_name()
    except Exception:
        pass
    return d


def snapshot(mat):
    return {
        "metallic": read(mel.get_material_property_input_node(mat, MP.MP_METALLIC)),
        "roughness": read(mel.get_material_property_input_node(mat, MP.MP_ROUGHNESS)),
    }


mat = unreal.load_asset(PATH)
if mat is None:
    R["errors"].append("load_asset returned None for " + PATH)
else:
    R["before"] = snapshot(mat)

    # --- assertions: only touch the node we looked up, and only if it is the shape we expect -----
    met_node = mel.get_material_property_input_node(mat, MP.MP_METALLIC)
    rou_node = mel.get_material_property_input_node(mat, MP.MP_ROUGHNESS)

    def is_mask(n):
        return n is not None and n.get_class().get_name() == "MaterialExpressionComponentMask"

    if not is_mask(met_node):
        R["errors"].append("metallic input is not a ComponentMask -- refusing to edit")
    if not is_mask(rou_node):
        R["errors"].append("roughness input is not a ComponentMask -- refusing to edit")
    if met_node is rou_node:
        R["errors"].append("metallic and roughness share one mask -- refusing to edit")

    if not R["errors"]:
        # The defect as measured: metallic reads G, roughness reads B.
        cur_m = read(met_node)
        cur_r = read(rou_node)
        if not (cur_m.get("g") and not cur_m.get("b")):
            R["errors"].append("metallic mask is not G-only as measured (was %s)" % cur_m)
        if not (cur_r.get("b") and not cur_r.get("g")):
            R["errors"].append("roughness mask is not B-only as measured (was %s)" % cur_r)

    if not R["errors"]:
        met_node.set_editor_property("g", False)
        met_node.set_editor_property("b", True)
        R["changes"].append("metallic mask   G -> B  (roughness channel -> metallic channel, 0.00)")
        rou_node.set_editor_property("b", False)
        rou_node.set_editor_property("g", True)
        R["changes"].append("roughness mask  B -> G  (metallic channel -> roughness channel, 0.85)")

        try:
            mel.recompile_material(mat)
            R["changes"].append("recompiled")
        except Exception as e:
            R["errors"].append("recompile: " + str(e)[:160])

        R["after"] = snapshot(mat)

        # --- the readback is the gate: the edit counts only if the graph now says B / G ----------
        a = R["after"]
        if not (a.get("metallic") and a["metallic"].get("b") and not a["metallic"].get("g")):
            R["errors"].append("READBACK FAILED: metallic does not read B (%s)" % a.get("metallic"))
        if not (a.get("roughness") and a["roughness"].get("g") and not a["roughness"].get("b")):
            R["errors"].append("READBACK FAILED: roughness does not read G (%s)" % a.get("roughness"))

        if not R["errors"]:
            try:
                R["saved"] = bool(unreal.EditorAssetLibrary.save_asset(PATH))
            except Exception as e:
                R["errors"].append("save_asset: " + str(e)[:160])
            if not R["saved"]:
                R["errors"].append("save_asset returned False -- the edit is in memory only")

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))

print("=" * 78)
print("w259 fix GN_Cloth ORM wiring")
print("path: " + PATH)
print("before: metallic %s   roughness %s" % (R["before"].get("metallic"), R["before"].get("roughness")))
for c in R["changes"]:
    print("  " + c)
print("after : metallic %s   roughness %s" % (R["after"].get("metallic"), R["after"].get("roughness")))
print("saved : %s" % R["saved"])
if R["errors"]:
    for e in R["errors"]:
        print("  ERR " + e)
    print("VERDICT: NOT APPLIED")
else:
    print("VERDICT: metallic reads B (0.00), roughness reads G (0.85) -- cloth is a dielectric again")
print("WROTE " + OUT)
print("=" * 78)

try:
    unreal.SystemLibrary.quit_editor()
except Exception as e:
    print("quit_editor unavailable: %s" % e)
