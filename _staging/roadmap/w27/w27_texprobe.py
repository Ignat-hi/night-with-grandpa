# -*- coding: utf-8 -*-
"""
w27_texprobe.py -- export /Game/Art/AC_Concrete002/T_Concrete002_Color to PNG so the
pixels the ENGINE holds can be looked at with native Read.

WHY: after the floor flip (roll -90 -> +90, w27_floor_fix.py) the Factory floor renders
red-lit concrete WITH a tiled diagonal "Preview" watermark.  The import source PNG
(_staging/acg/Concrete002_1K-JPG_pot/Concrete002_1K-JPG_Color.png) was viewed and is
clean, and its md5 equals the FileMD5 recorded in the uasset's AssetImportData.  That
only proves the metadata matches; it does not prove the bytes inside the uasset are the
clean concrete.  This probe asks the editor for the texture's real dimensions/settings
and exports the texture to disk (read-only on the project: nothing is saved).

Marker : [w27] W27TEXPROBE DONE   (ok=1 only when the export landed)

Run:
  pwsh -NoProfile -File _staging/roadmap/w27/run_w27_nullrhi.ps1 `
    -Script _staging/roadmap/w27/w27_texprobe.py `
    -Marker "[w27] W27TEXPROBE DONE" `
    -Json _staging/roadmap/w27/w27_texprobe_result.json `
    -Log _staging/roadmap/w27/w27_texprobe.log -TimeoutSeconds 600
"""

import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "w27_texprobe_result.json")
DONE_MARKER = "[w27] W27TEXPROBE DONE"
PREFIX = "[w27] W27TEXPROBE "

ASSETS = [
    ("/Game/Art/AC_Concrete002/T_Concrete002_Color", "T_Concrete002_Color"),
    ("/Game/Art/AC_Concrete002/T_Concrete002_Rough", "T_Concrete002_Rough"),
    ("/Engine/EditorMaterials/PreviewShadowIndicator", "PreviewShadowIndicator"),
]

R = {
    "probe_version": "w27-texprobe-1",
    "editor_pid": os.getpid(),
    "started_utc": None,
    "finished_utc": None,
    "engine_version": None,
    "assets": {},
    "errors": [],
    "verdict": "FAIL",
    "ok": 0,
}


def iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    line = PREFIX + str(msg)
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def emit_done(ok, extra=""):
    line = "%s ok=%d%s" % (DONE_MARKER, int(ok), (" " + extra) if extra else "")
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def write_json(path, obj):
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=2, sort_keys=True)
            fh.write("\n")
    except Exception as exc:
        say("write_json failed: %r" % (exc,))


def _plain(v):
    try:
        if isinstance(v, (bool, int, float, str)) or v is None:
            return v
        return str(v)
    except Exception:
        return "<unreadable>"


def describe(tex):
    d = {}
    for name in ("blueprint_get_size_x", "blueprint_get_size_y"):
        try:
            d[name] = int(getattr(tex, name)())
        except Exception as exc:
            d[name] = "ERR:%r" % (exc,)
    for prop in ("srgb", "compression_settings", "lod_group", "never_stream",
                 "virtual_texture_streaming", "filter", "mip_gen_settings",
                 "address_x", "address_y", "compression_quality", "lod_bias",
                 "max_texture_size", "source_color_settings_id",
                 "asset_import_data"):
        try:
            v = tex.get_editor_property(prop)
            if prop == "asset_import_data":
                try:
                    d["import_source"] = _plain(v.get_first_filename())
                    d["import_md5"] = _plain(v.get_imported_asset_name()) if hasattr(v, "get_imported_asset_name") else None
                    d["import_json"] = str(v.get_editor_property("imported_asset"))[:400] if False else None
                    continue
                except Exception as exc:
                    d["import_source"] = "ERR:%r" % (exc,)
                    continue
            d[prop] = _plain(v)
        except Exception as exc:
            d[prop] = "ERR:%s" % (str(exc)[:120],)
    return d


def export_png(tex, out_path):
    res = {"out": out_path, "export_ok": False, "exists": False, "size": 0, "err": None}
    try:
        if os.path.exists(out_path):
            os.remove(out_path)
    except Exception:
        pass
    try:
        task = unreal.AssetExportTask()
        task.set_editor_property("object", tex)
        task.set_editor_property("filename", out_path)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_identical", True)
        task.set_editor_property("prompt", False)
        try:
            task.set_editor_property("exporter", unreal.TextureExporterPNG())
        except Exception as exc:
            res["exporter_err"] = str(exc)[:200]
        ok = unreal.Exporter.run_asset_export_task(task)
        res["export_ok"] = bool(ok)
    except Exception:
        res["err"] = traceback.format_exc()[-800:]
    try:
        res["exists"] = os.path.exists(out_path)
        if res["exists"]:
            res["size"] = os.path.getsize(out_path)
    except Exception:
        pass
    return res


def run():
    R["started_utc"] = iso()
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception:
        pass
    say("engine=%s pid=%s" % (R["engine_version"], R["editor_pid"]))

    all_ok = True
    for path, short in ASSETS:
        rec = {"path": path, "loaded": False}
        try:
            tex = unreal.load_asset(path)
        except Exception:
            tex = None
        if tex is None:
            rec["load_error"] = "load_asset returned None"
            R["errors"].append("load failed: " + path)
            all_ok = False
            R["assets"][short] = rec
            continue
        rec["loaded"] = True
        rec["class"] = str(tex.get_class().get_name())
        rec["describe"] = describe(tex)
        out_png = os.path.join(HERE, "w27_texprobe_%s.png" % short)
        rec["export"] = export_png(tex, out_png)
        say("%s loaded=%s size=%sx%s export=%s exists=%s bytes=%s" % (
            short, rec["loaded"], rec["describe"].get("blueprint_get_size_x"),
            rec["describe"].get("blueprint_get_size_y"),
            rec["export"].get("export_ok"), rec["export"].get("exists"),
            rec["export"].get("size")))
        if not (rec["export"].get("exists") and rec["export"].get("size", 0) > 1000):
            all_ok = False
            R["errors"].append("export did not land for " + short)
        R["assets"][short] = rec

    R["finished_utc"] = iso()
    R["ok"] = 1 if all_ok and not R["errors"] else 0
    R["verdict"] = "PASS" if R["ok"] else "FAIL"
    write_json(OUT_JSON, R)
    say("VERDICT %s ok=%d errors=%d" % (R["verdict"], R["ok"], len(R["errors"])))
    emit_done(R["ok"], "json=%s verdict=%s" % (OUT_JSON, R["verdict"]))


def main():
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
        try:
            R["errors"].append("fatal: " + short)
            R["fatal_traceback"] = tb
            R["finished_utc"] = iso()
            R["verdict"] = "FAIL"
            R["ok"] = 0
            write_json(OUT_JSON, R)
        except Exception:
            pass
        try:
            unreal.log_error("[w27] W27TEXPROBE FATAL\n" + tb)
        except Exception:
            pass
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)


try:
    main()
except Exception:
    pass
