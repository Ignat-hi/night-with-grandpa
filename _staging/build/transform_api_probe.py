import unreal

info = {}
try:
    q = unreal.Quat(0.0, 0.0, 0.0, 1.0)
    v = unreal.Vector(1.0, 2.0, 3.0)
    s = unreal.Vector(1.0, 1.0, 0.5)

    info["doc"] = str(unreal.Transform.__doc__)[:600]

    for name, fn in [
        ("kw_rotation_only", lambda: unreal.Transform(rotation=q)),
        ("kw_rotation_scale", lambda: unreal.Transform(rotation=q, scale3d=s)),
        ("kw_rotation_translation", lambda: unreal.Transform(rotation=q, translation=v)),
        ("kw_all_three", lambda: unreal.Transform(rotation=q, translation=v, scale3d=s)),
        ("positional_rts", lambda: unreal.Transform(q, v, s)),
        ("positional_rst", lambda: unreal.Transform(q, s, v)),
    ]:
        try:
            t = fn()
            info[name] = "OK  loc={} scale={}".format(
                [round(x, 3) for x in (t.translation.x, t.translation.y, t.translation.z)],
                [round(x, 3) for x in (t.scale3d.x, t.scale3d.y, t.scale3d.z)])
        except Exception as exc:
            info[name] = "FAIL {}".format(exc)

    # Does mutating a transform returned by a getter persist?
    t0 = unreal.Transform(rotation=q, scale3d=s)
    t0.translation = v
    info["mutate_then_read"] = [round(x, 3) for x in (t0.translation.x, t0.translation.y, t0.translation.z)]
    info["mutate_scale_kept"] = [round(x, 3) for x in (t0.scale3d.x, t0.scale3d.y, t0.scale3d.z)]
except Exception as exc:
    info["fatal"] = "{}: {}".format(type(exc).__name__, exc)

with open(r"E:\GNight\_staging\transform_api_probe.json", "w", encoding="utf-8") as fh:
    import json
    json.dump(info, fh, indent=2)
unreal.log("[TXPROBE] done")