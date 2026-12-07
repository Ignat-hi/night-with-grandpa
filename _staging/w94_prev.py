"""W94 prev: select the NEW mesh asset so the Content Browser preview renders,
plus a level-viewport shot at the threat. If the preview shows him, the asset
renders and the level actor placement is the defect. If not, the asset is broken.
"""
import json
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_prev.json"
OUT = r"E:/GNight/Saved/shots"
NEW_MESH = "/Game/GN_Character/GN_Grandpa_v43"
OLD_MESH = "/Game/GN_Character/GN_Grandpa"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0}

SENTINEL = r"E:/GNight/_staging/w94_prev_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94PREV] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def on_tick(delta):
    S["frame"] = S.get("frame", 0) + 1
    if _state["phase"] == "boot":
        if S["frame"] < 30:
            save()
            return
        for tag, p in (("new", NEW_MESH), ("old", OLD_MESH)):
            try:
                S["exists_%s" % tag] = unreal.EditorAssetLibrary.does_asset_exist(p)
            except Exception as e:
                S["exists_%s" % tag] = "EXC %s" % str(e)[:100]
        # select old first, then new, so the final preview is the NEW mesh
        try:
            unreal.EditorAssetLibrary.set_current_level("/Game/GrandpaNight/Maps/L_ParkNight")
        except Exception as e:
            S["errors"].append("level: " + str(e)[:150])
        try:
            unreal.EditorAssetLibrary.select_asset(OLD_MESH)
            S["selected_old"] = True
        except Exception as e:
            S["errors"].append("select old: " + str(e)[:150])
        _state["phase"] = "shotold"
        _state["settle"] = 0
        save()
        return
    if _state["phase"] == "shotold":
        _state["settle"] += 1
        if _state["settle"] == 30:
            png = os.path.join(OUT, "w94_prev_old.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shotold: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_prev_old.png")
        if _state["settle"] > 35 and os.path.exists(pending):
            S["old_bytes"] = os.path.getsize(pending)
            try:
                unreal.EditorAssetLibrary.select_asset(NEW_MESH)
                S["selected_new"] = True
            except Exception as e:
                S["errors"].append("select new: " + str(e)[:150])
            _state["phase"] = "shotnew"
            _state["settle"] = 0
        elif _state["settle"] > 1200:
            S["errors"].append("prevold shot never appeared")
            _state["phase"] = "shotnew"
            _state["settle"] = 0
            try:
                unreal.EditorAssetLibrary.select_asset(NEW_MESH)
            except Exception:
                pass
        save()
        return
    if _state["phase"] == "shotnew":
        _state["settle"] += 1
        if _state["settle"] == 30:
            png = os.path.join(OUT, "w94_prev_new.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shotnew: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_prev_new.png")
        if _state["settle"] > 35 and os.path.exists(pending):
            S["new_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 1200:
            S["errors"].append("prevnew shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94PREV] register failed: %s" % traceback.format_exc()[:400])
