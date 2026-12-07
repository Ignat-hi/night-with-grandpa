"""w111_fix_mat.py -- make the cloak, the face card and the body draw from both sides.

THE MEASUREMENT THIS ACTS ON, from _staging/w110_probe.json (read off the assets, not inferred):

    GN_Cloth  two_sided = False   blend = BLEND_OPAQUE   shading = MSM_CLOTH
    GN_Face   two_sided = False   blend = BLEND_OPAQUE   shading = MSM_DEFAULT_LIT
    GN_Metal  two_sided = False   blend = BLEND_OPAQUE   shading = MSM_DEFAULT_LIT

All three are open surfaces:

  * the cloak is a single-thickness sheet (GN_Cloth, 16 727 verts, X -0.344..0.369, Z 0.127..1.896 in
    the source file), i.e. a garment with an INSIDE;
  * the face is a card (GN_Face, 1 774 verts, 0.167 x 0.224 m, on the -Y side of the head);
  * the body is 54 islands of plates, rods and shells (measured in Blender), so its pieces are
    overwhelmingly not closed volumes either.

With `TwoSided = False` every triangle whose winding faces away from the camera is discarded. On a
closed mesh that is invisible. On these three it is not: a cloak seen from behind -- or seen from any
angle that exposes its inner lining -- disappears and shows the metal body inside it, and a face card
seen from the wrong side disappears entirely. That is the "rods, planks and shards" render, and it is
also why the face looked absent or misplaced: the card was culled, and what remained visible near the
head was the hood's inside.

WHAT THIS DOES NOT CLAIM. Two-sided rendering fixes culling, not geometry. The mesh may still be drawn
larger than its own skeleton (component bounds were never read back: the run that would have done it
died in the same crash), and that is measured separately. This run changes ONE property on THREE
materials, saves them, and reads the value back off the saved assets so the change is a measurement
rather than a call that returned.

Runs at top level, not from a tick callback, because mutating a UMaterial triggers a shader compile
and doing that from inside a Slate post-tick callback crashed the editor in w110.

Writes _staging/w111_fix_mat.json, phase = done when the three readbacks are recorded.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w111_fix_mat.json"

TARGETS = ["/Game/GN_Character/GN_Cloth",
           "/Game/GN_Character/GN_Face",
           "/Game/GN_Character/GN_Metal"]

R = {"phase": "run", "errors": [], "materials": [], "saved": 0}


def L(m):
    unreal.log("[W111] " + str(m))


for path in TARGETS:
    info = {"path": path}
    try:
        m = unreal.EditorAssetLibrary.load_asset(path)
        if m is None:
            info["loaded"] = False
            R["errors"].append("not found: " + path)
            R["materials"].append(info)
            continue
        info["loaded"] = True
        info["class"] = m.get_class().get_name()
        try:
            info["two_sided_before"] = str(m.get_editor_property("two_sided"))
        except Exception as e:
            info["two_sided_before"] = "err " + str(e)[:100]
        try:
            m.set_editor_property("two_sided", True)
        except Exception as e:
            info["set_error"] = str(e)[:200]
        try:
            info["two_sided_set"] = str(m.get_editor_property("two_sided"))
        except Exception as e:
            info["two_sided_set"] = "err " + str(e)[:100]
        try:
            m.modify()
        except Exception:
            pass
        try:
            info["save_returned"] = bool(unreal.EditorAssetLibrary.save_loaded_asset(m))
        except Exception as e:
            info["save_returned"] = "err " + str(e)[:150]
        try:
            m2 = unreal.EditorAssetLibrary.load_asset(path)
            info["two_sided_on_disk"] = str(m2.get_editor_property("two_sided"))
            info["class_on_disk"] = m2.get_class().get_name()
        except Exception as e:
            info["two_sided_on_disk"] = "err " + str(e)[:150]
        if info.get("two_sided_on_disk") == "True":
            R["saved"] += 1
        L("%s before=%s set=%s disk=%s" % (path, info.get("two_sided_before"),
                                          info.get("two_sided_set"),
                                          info.get("two_sided_on_disk")))
    except Exception:
        import traceback
        info["fatal"] = traceback.format_exc()[-400:]
        R["errors"].append("fatal: " + path)
    R["materials"].append(info)

R["phase"] = "done" if R["saved"] == len(TARGETS) else "failed"
L("saved %d of %d" % (R["saved"], len(TARGETS)))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W111] write failed " + traceback.format_exc()[-300:])
