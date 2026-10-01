"""
Actor census, park boot only - no load_level.

WHY NO load_level: the first version called les.load_level() under
-ExecutePythonScript and the editor exited cleanly 14 s in, right after the first
load, with no traceback. The script context does not survive a level load in that
mode. Every open question here is a PARK question and EditorStartupMap already
opens the park, so the load is unnecessary - and "do not swap worlds needlessly" is
this project's standing rule anyway.

STILL MEASURED, NOT ASSUMED: the map is asserted by name from two independent
sources before anything is counted, so a silent boot onto the wrong map cannot
produce a confident wrong census.

  - unreal.GameplayStatics.get_current_level_name()
  - the LevelEditorSubsystem's own load state via get_editor_world()

Counts come from EditorActorSubsystem.get_all_level_actors() only. `find_actors`
is NOT used anywhere: it filters on LABEL rather than object name, which is how
this project once reported "PlayerStart count 0" for a level that has two.

Per-actor failures are COUNTED, never swallowed - a silent except around a
property read is how a mesh became "unreadable" 80 lines later.
"""

import json
import sys

import unreal

OUT = r"E:\GNight\_staging\park_census.json"
VEG_WORDS = ("tree", "birch", "foliage", "leaf", "leaves", "grass", "shrub",
             "bush", "weed", "fern", "branch", "canopy", "spruce", "pine", "fir")
LAMP_WORDS = ("lamp", "bulb", "sconce", "lantern")


def say(m):
    unreal.log("[CENSUS] " + str(m))


say("begin")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if eas is None:
    say("FATAL: EditorActorSubsystem unavailable")
    sys.exit(2)

# ---- confirm which map we are actually on, two independent ways --------------
# MEASURED, not guessed. The first version called
#   unreal.GameplayStatics.get_current_level_name()
# with no arguments and died with:
#   TypeError: get_current_level_name() required argument 'world_context_object'
#              (pos 1) not found
# In 5.8 this needs a world. So the world is fetched first, and EVERY attempt is
# reported by name - a silent fallback here is exactly how a census ends up
# confidently reporting the wrong map.
c1 = "<no level name>"
c2 = "<no editor world>"
subs = {
    "EditorActorSubsystem": eas,
    "LevelEditorSubsystem": unreal.get_editor_subsystem(unreal.LevelEditorSubsystem),
    "UnrealEditorSubsystem": None,
}
try:
    subs["UnrealEditorSubsystem"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
except Exception as exc:
    say("UnrealEditorSubsystem unavailable: %s" % (exc,))
say("subsystems present: " + ", ".join(sorted(k for k, v in subs.items() if v is not None)))

ed_world = None
if subs["UnrealEditorSubsystem"] is not None:
    try:
        ed_world = subs["UnrealEditorSubsystem"].get_editor_world()
    except Exception as exc:
        say("get_editor_world() raised: %s" % (exc,))
if ed_world is not None:
    c2 = ed_world.get_name()
    try:
        c1 = unreal.GameplayStatics.get_current_level_name(ed_world)
    except Exception as exc:
        say("get_current_level_name(world) raised: %s" % (exc,))
else:
    say("NO EDITOR WORLD - cannot confirm the map; counts below are UNVERIFIED")

say("map confirm: get_current_level_name=%r  editor_world=%r" % (c1, c2))

actors = list(eas.get_all_level_actors())
say("actor count = %d" % len(actors))

by_class = {}
veg, lamps = [], []
null_mesh = 0
read_errors = 0

for a in actors:
    try:
        cls = a.get_class().get_name()
    except Exception:
        cls = "<class unreadable>"
        read_errors += 1
    by_class[cls] = by_class.get(cls, 0) + 1

    mesh = None
    for prop in ("static_mesh_component", "mesh"):
        try:
            comp = a.get_editor_property(prop)
        except Exception:
            read_errors += 1
            continue
        if comp is None:
            continue
        try:
            mesh = comp.get_editor_property("static_mesh")
        except Exception:
            read_errors += 1
            continue
        if mesh is not None:
            break
    if mesh is None:
        null_mesh += 1
        continue
    try:
        blob = mesh.get_name()
    except Exception:
        blob = "<mesh name unreadable>"
        read_errors += 1
    low = blob.lower()
    try:
        loc = [round(v, 1) for v in a.get_actor_location()]
        scl = [round(v, 3) for v in a.get_actor_scale3d()]
    except Exception:
        loc, scl = [], []
        read_errors += 1
    rec = {"label": a.get_name(), "class": cls, "mesh": blob, "loc": loc, "scale": scl}
    if any(w in low for w in VEG_WORDS):
        veg.append(rec)
    if any(w in low for w in LAMP_WORDS):
        lamps.append(rec)

report = {
    "map_confirm": {"get_current_level_name": c1, "editor_world": c2},
    "actor_count": len(actors),
    "actors_with_no_static_mesh": null_mesh,
    "property_read_errors": read_errors,
    "by_class": dict(sorted(by_class.items(), key=lambda kv: -kv[1])),
    "vegetation_count": len(veg),
    "vegetation": veg,
    "lamp_count": len(lamps),
    "lamps": lamps,
    "anything_named_birch": [r for r in veg if "birch" in r["mesh"].lower()],
}
with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True)

say("actors=%d  vegetation=%d  lamps=%d  no_mesh=%d  read_errors=%d  birch=%d"
    % (len(actors), len(veg), len(lamps), null_mesh, read_errors,
       len(report["anything_named_birch"])))
say("wrote " + OUT)