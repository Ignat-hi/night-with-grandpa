# Follow the camera-cut question to its end, because the first probe overturned a
# project document: AGENTS.md 4 records the RESOLVED verdict "tracks=1
# cut_tracks=0 event_tracks=1 ... the loaded track list has no camera cut track at
# all", while get_tracks() returns a live MovieSceneCameraCutTrack with 1 section
# on CS_01_Gate and CS_03_Dawn. An instantiated UMovieSceneTrack carrying a section
# is not a name-table artifact.
#
# So the track EXISTS. The remaining question is whether the cut section's camera
# BINDING resolves to a real camera at runtime, because
# FCameraCutGameHandler::SetCameraCut no-ops or resets on a null camera object
# (MovieSceneCameraCutGameHandler.cpp:288-299, :402-417).
import json
import unreal

OUT = r"E:\GNight\_staging\cutbinding_truth.json"
report = {"assets": {}, "cut_sections": {}}


def prop(obj, name):
    # Never swallow: return the error text so a failed read is visible in the
    # report rather than looking like an absent property (AGENTS.md 2.5).
    try:
        return str(obj.get_editor_property(name))
    except Exception as exc:
        return "ERR {}: {}".format(type(exc).__name__, exc)


try:
    # Asset names read from DISK, not guessed and not from a registry query that
    # returned zero: /Game/GrandpaNight/Cutscenes/{CS_01_Gate, CS_02_Factory,
    # CS_03_Dawn}. An earlier probe guessed "CS_02_Chase" and load_asset returned
    # None, which reads exactly like a missing asset.
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    found = ["/Game/GrandpaNight/Cutscenes/CS_01_Gate",
             "/Game/GrandpaNight/Cutscenes/CS_02_Factory",
             "/Game/GrandpaNight/Cutscenes/CS_03_Dawn"]
    report["registry_query_count"] = len(
        reg.get_assets_by_path(unreal.Name("/Game/GrandpaNight")))
    report["levelsequence_assets"] = found
    unreal.log("[CUTBIND] assets={}".format(found))

    for path in found:
        seq = unreal.load_asset(path)
        if seq is None:
            report["assets"][path] = {"error": "load None"}
            continue

        entry = {
            "tracks": [{"class": t.get_class().get_name(), "sections": len(t.get_sections())}
                       for t in seq.get_tracks()],
        }

        try:
            entry["sequence_bindings"] = [str(b.get_name()) for b in seq.get_bindings()]
        except Exception as exc:
            entry["bindings_error"] = "{}: {}".format(type(exc).__name__, exc)

        for t in seq.get_tracks():
            if "CameraCut" not in t.get_class().get_name():
                continue
            for i, s in enumerate(t.get_sections()):
                key = "{}#cut{}".format(path, i)
                rec = {"section_class": s.get_class().get_name()}
                for p in ("camera_binding", "camera_binding_id"):
                    rec[p] = prop(s, p)
                try:
                    b = s.get_editor_property("camera_binding")
                    rec["resolved_object"] = str(b.get_object()) if b else "(no binding)"
                    rec["resolved_id"] = str(b.get_id()) if b else "(no binding)"
                except Exception as exc:
                    rec["resolve_error"] = "{}: {}".format(type(exc).__name__, exc)
                report["cut_sections"][key] = rec
                unreal.log("[CUTBIND] {} -> {}".format(key, rec))

        report["assets"][path] = entry

    report["verdict"] = "OK"
except Exception as exc:
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    unreal.log_error("[CUTBIND] FATAL {}".format(report["error"]))
    raise
finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)