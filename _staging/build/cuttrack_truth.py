# Is a camera cut TRACK actually present in the three Sequencer assets?
#
# This is the pivot of the view-target spec, and two project documents disagree:
# run_level_pie.ps1's header says "cut_tracks=1 counted_cuts=1 bound=1 per asset",
# while AGENTS.md 4 records the RESOLVED verdict "tracks=1 cut_tracks=0
# event_tracks=1" and explains the conflict: a byte scan finds the STRINGS
# MovieSceneCameraCutTrack / CameraCutSection in the package NAME TABLE, which
# keeps every name ever referenced, and that was the phantom "bound=1".
#
# So this loads each asset and enumerates the LOADED track list. A loaded track
# list cannot contain a name that is only in the name table.
import json
import unreal

OUT = r"E:\GNight\_staging\cuttrack_truth.json"
ASSETS = [
    "/Game/GrandpaNight/Cutscenes/CS_01_Gate",
    "/Game/GrandpaNight/Cutscenes/CS_02_Chase",
    "/Game/GrandpaNight/Cutscenes/CS_03_Dawn",
]

report = {}
try:
    for path in ASSETS:
        seq = unreal.load_asset(path)
        if seq is None:
            report[path] = {"error": "load_asset returned None"}
            unreal.log("[CUTTRACK] {} LOAD FAILED".format(path))
            continue

        # The compiled track list: this is the authority, not the name table.
        # The accessor is get_tracks() - measured on this build; get_master_tracks()
        # and the `tracks` editor property both do not exist.
        master = seq.get_tracks()
        rows = []
        cut_sections = 0
        for t in master:
            cls = t.get_class().get_name()
            n_sections = len(t.get_sections())
            rows.append({"class": cls, "sections": n_sections})
            if "CameraCut" in cls:
                cut_sections += n_sections

        # What a byte scan of the same package reports, for the contrast.
        import os
        p = unreal.SystemLibrary.get_system_path(seq)
        raw = b""
        if p and os.path.exists(p):
            with open(p, "rb") as fh:
                raw = fh.read()

        def count(needle):
            return raw.count(needle)

        report[path] = {
            "loaded_track_count": len(master),
            "loaded_tracks": rows,
            "loaded_camera_cut_sections": cut_sections,
            "nametable_strings": {
                "MovieSceneCameraCutTrack": count(b"MovieSceneCameraCutTrack"),
                "CameraCutSection": count(b"CameraCutSection"),
                "MovieSceneCameraCutSection": count(b"MovieSceneCameraCutSection"),
            },
            "package_bytes": len(raw),
        }
        unreal.log("[CUTTRACK] {} tracks={} cut_sections={} nametable={}".format(
            path, len(master), cut_sections, report[path]["nametable_strings"]))

    report["verdict"] = "OK"
except Exception as exc:
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    unreal.log_error("[CUTTRACK] FATAL {}".format(report["error"]))
    raise
finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)