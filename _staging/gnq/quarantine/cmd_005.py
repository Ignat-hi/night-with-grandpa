# W41 cleanup lane: unregister the STALE cmd_004 slate post-tick callback.
#
# Why: the cmd_004 rig kept its registration handle in a module global
# (unreal._W41LAMP4_HANDLES = [_h], cmd_004.py:287-297) and its harvest loop was still
# firing ~3x/s at frame 79 (log tail 17.41.38).  A live slate callback that still calls
# set_level_viewport_camera_info() owns the camera and WILL fight the MCP
# SetCameraTransform route that the eyes gate now uses.  A callback whose handle was kept
# can be unregistered from Python; one whose handle was dropped cannot (then: kill the
# editor).  This is the cheap path, and the evidence it worked is that
# [W41LAMP4] stops appearing in the log.
#
# READ-ONLY apart from releasing the callback.  Touches no asset, no level, no save.
import unreal

emit = globals().get("emit")
if emit is None:
    def emit(s):
        print(s)


def _unregister_all(attr):
    handles = getattr(unreal, attr, None)
    if not handles:
        return 0, []
    n, errs = 0, []
    for h in list(handles):
        try:
            unreal.unregister_slate_post_tick_callback(h)
            n += 1
        except Exception as exc:
            errs.append("%s: %s" % (type(exc).__name__, exc))
    try:
        setattr(unreal, attr, [])
    except Exception as exc:
        errs.append("clear %s: %s: %s" % (attr, type(exc).__name__, exc))
    return n, errs


total, all_errs = 0, []
for _attr in ("_W41LAMP4_HANDLES", "_W41LAMP3_HANDLES", "_W41LAMP_HANDLES",
              "_W41LAMP2_HANDLES"):
    n, errs = _unregister_all(_attr)
    total += n
    all_errs.extend("%s -> %s" % (_attr, e) for e in errs)

still = {a: repr(getattr(unreal, a, None)) for a in (
    "_W41LAMP4_HANDLES", "_W41LAMP3_HANDLES", "_W41LAMP_HANDLES", "_W41LAMP2_HANDLES")
    if getattr(unreal, a, None)}
emit("W41CLEANUP unregistered=%d still_live=%r errors=%r" % (total, still, all_errs))
