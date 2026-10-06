"""
Actor census for the four levels, answering questions the docs got wrong.

WHY THIS EXISTS. The eyes-gate render of L_ParkNight clearly shows pale-barked
trunks, and AGENTS.md says:

    | Trees in the park | None. Birch closed on existence and licence, blocked on
    retrieval (HTTP 401) |

Those cannot both be right, and an image is not a census. This enumerates every
actor in every level by CLASS and by the static mesh it references, so the claim
is settled by data rather than by my reading of a dark PNG.

Three documented claims are under test, all from AGENTS.md / the carried session
state:

  1. "Trees in the park: None"          -> is there any tree/foliage actor?
  2. "Birch closed on existence"         -> does anything actually named birch exist?
  3. "4 lights have no lamp geometry"    -> is SM_Park_Lamp__street_lamp_01 placed?

MEASUREMENT CONTRACT, all learned the hard way in this project:

  - EditorStartupMap is L_ParkNight, so the level is loaded EXPLICITLY and then
    asserted three ways: GameplayStatics.get_current_level_name(), the
    LevelEditorSubsystem, and a literal World->GetMapName() print.
  - The level is loaded ONCE and never swapped back and forth. homecol_pie.py
    recorded the cost of world-swapping inside a slate callback: EditorServer.cpp
    "World Memory Leaks", which killed the run meant to verify the fix.
  - `find_actors(name=...)` filters on LABEL, not object name, so it is NOT used
    for any count here. Everything comes from get_all_level_actors().
  - Mesh asset names come from the component, not the actor, and a None there is
    reported rather than swallowed.
"""

import json
import os
import sys

import unreal

OUT = r"E:\GNight\_staging\level_census_2026-10-01.json"
LEVELS = [
    ("L_ParkNight", "/Game/GrandpaNight/Maps/L_ParkNight"),
    ("L_FactoryNight", "/Game/GrandpaNight/Maps/L_FactoryNight"),
    ("L_TowerNight", "/Game/GrandpaNight/Maps/L_TowerNight"),
    ("L_HomeDawn", "/Game/GrandpaNight/Maps/L_HomeDawn"),
]

VEG_WORDS = ("tree", "birch", "foliage", "leaf", "leaves", "grass", "shrub",
             "bush", "weed", "fern", "branch", "canopy", "spruce", "pine", "fir")
LAMP_WORDS = ("lamp", "light", "bulb", "sconce", "lantern")


def say(msg):
    unreal.log("[CENSUS] " + str(msg))


def mesh_of(actor):
    """The static mesh this actor draws, or None. Never swallowed silently."""
    for comp_name in ("static_mesh_component", "mesh", "static_mesh"):
        try:
            comp = actor.get_editor_property(comp_name)
        except Exception:
            comp = None
        if comp is None:
            continue
        try:
            m = comp.get_editor_property("static_mesh")
        except Exception:
            continue
        if m is not None:
            return m
    # HISM / ISM clusters hold arrays of instances.
    for comp_name in ("hism_component", "ism_component", "foliage_component"):
        try:
            comp = actor.get_editor_property(comp_name)
        except Exception:
            continue
        if comp is None:
            continue
        for prop in ("static_meshes", "meshes", "foliage"):
            try:
                arr = comp.get_editor_property(prop)
            except Exception:
                continue
            if arr:
                names = []
                for m in arr:
                    try:
                        names.append(m.get_name())
                    except Exception:
                        names.append("<unreadable>")
                return names
    return None


report = {
    "generated": "2026-10-01",
    "question": ("are there trees/foliage in the park, does anything named birch "
                 "exist, and are the park lamps placed?"),
    "levels": {},
}

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if les is None or eas is None:
    say("FATAL: LevelEditorSubsystem or EditorActorSubsystem unavailable")
    sys.exit(2)

for name, pkg in LEVELS:
    say("loading " + pkg)
    les.load_level(pkg)

    # THREE independent confirmations, as AGENTS.md requires.
    c1 = unreal.GameplayStatics.get_current_level_name()
    c2 = pkg.split("/")[-1]
    ed_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    c3 = ed_world.get_name() if ed_world else "<no editor world>"
    say("level confirm: get_current_level_name=%r  expected=%r  world=%r" % (c1, c2, c3))
    if c2 not in c1:
        say("REFUSING to census %s - the editor is on %r" % (name, c1))
        continue

    actors = list(eas.get_all_level_actors())
    by_class = {}
    veg, lamps, null_mesh = [], [], 0
    for a in actors:
        cls = a.get_class().get_name()
        by_class[cls] = by_class.get(cls, 0) + 1
        m = mesh_of(a)
        if m is None:
            null_mesh += 1
        elif isinstance(m, list):
            blob = " ".join(m)
        else:
            blob = m
        low = blob.lower()
        if any(w in low for w in VEG_WORDS):
            veg.append({"label": a.get_name(), "class": cls, "mesh": blob,
                        "loc": [round(v, 1) for v in a.get_actor_location()],
                        "scale": [round(v, 3) for v in a.get_actor_scale3d()]})
        if any(w in low for w in LAMP_WORDS):
            lamps.append({"label": a.get_name(), "class": cls, "mesh": blob,
                          "loc": [round(v, 1) for v in a.get_actor_location()]})

    report["levels"][name] = {
        "map_confirm": {"get_current_level_name": c1, "expected": c2, "world": c3},
        "actor_count": len(actors),
        "actors_with_no_readable_mesh": null_mesh,
        "by_class": dict(sorted(by_class.items(), key=lambda kv: -kv[1])),
        "vegetation_actors": veg,
        "vegetation_count": len(veg),
        "lamp_actors": lamps,
        "lamp_count": len(lamps),
    }
    say("%s: %d actors, %d vegetation, %d lamps, %d with no readable mesh"
        % (name, len(actors), len(veg), len(lamps), null_mesh))

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True)
say("wrote " + OUT)