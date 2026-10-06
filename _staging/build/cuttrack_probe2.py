import unreal, json
seq = unreal.load_asset("/Game/GrandpaNight/Cutscenes/CS_01_Gate")
names = [n for n in dir(seq) if "track" in n.lower()]
out = {"dir_track_members": names, "class": seq.get_class().get_name()}
try:
    t = seq.get_editor_property("tracks")
    out["tracks_via_editor_property"] = len(t)
    out["track_classes"] = [x.get_class().get_name() for x in t]
    for x in t:
        try:
            out.setdefault("sections", {})[x.get_class().get_name()] = len(x.get_sections())
        except Exception as e:
            out.setdefault("sections_error", []).append(str(e))
except Exception as e:
    out["editor_property_error"] = "{}: {}".format(type(e).__name__, e)
with open(r"E:\GNight\_staging\cuttrack_probe2.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)
unreal.log("[CUTTRACK2] {}".format(out))
