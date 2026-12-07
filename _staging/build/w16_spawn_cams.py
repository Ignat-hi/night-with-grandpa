import unreal
CAND = {"A": (1300.0, 120.0, 415.0), "C": (1550.0, 60.0, 470.0), "G": (1550.0, 250.0, 470.0)}
try:
    w = unreal.EditorLevelLibrary.get_editor_world()
    unreal.log("[W16SPAWN] editor world = %s" % w.get_name())
    if w.get_name() != "L_HomeDawn":
        raise RuntimeError("wrong editor world %s" % w.get_name())
    for lab, p in CAND.items():
        a = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(p[0], p[1], p[2]), unreal.Rotator(0, 0, 0))
        a.set_editor_property("tags", [unreal.Name("W16_" + lab)])
        a.set_actor_label("W16Cam_" + lab)
        unreal.log("[W16SPAWN] %s -> %s tags=%s" % (lab, a.get_name(), a.get_editor_property("tags")))
    unreal.log("[W16SPAWN] DONE")
except Exception as e:
    import traceback
    unreal.log("[W16SPAWN] FAILED %s: %s" % (type(e).__name__, e))
    unreal.log(traceback.format_exc())
