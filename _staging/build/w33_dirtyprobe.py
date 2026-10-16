"""W33 dirty-flag probe: which call actually flags the map package dirty."""
import sys
import unreal

MAP = "/Game/GrandpaNight/Maps/L_FactoryNight"


def out(m):
    unreal.log("[W33D] " + str(m))
    print("[W33D] " + str(m), flush=True)


unreal.EditorLoadingAndSavingUtils.load_map(MAP)
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
found = None
for a in sub.get_all_level_actors():
    try:
        if a.get_actor_label() == "AAA_Task_00":
            found = a
            break
    except Exception:
        continue
if found is None:
    raise RuntimeError("AAA_Task_00 not found")
names = [x for x in dir(found) if "irti" in x or "odif" in x or "ave" in x]
out("actor dirty-ish attrs: %s" % names)
pkg = found.get_package() if hasattr(found, "get_package") else None
out("package: %s" % (pkg.get_name() if pkg else None))
if pkg is not None:
    pnames = [x for x in dir(pkg) if "irti" in x or "ave" in x]
    out("package dirty-ish attrs: %s" % pnames)
    for attr in ("is_dirty", "IsDirty", "isDirty"):
        if hasattr(pkg, attr):
            out("%s -> %s" % (attr, getattr(pkg, attr)()))
            break
r = found.get_actor_rotation()
out("rot before: %s" % ((r.roll, r.pitch, r.yaw),))
out("DONE-NO-WRITE")
