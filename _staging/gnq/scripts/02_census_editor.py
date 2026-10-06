# Full actor census of the CURRENT editor world, classified by CLASS NAME.
#
# WHY A HAND-ROLLED CENSUS INSTEAD OF SceneTools.find_actors: find_actors(name=...)
# filters on the LABEL (its own schema says "actors whose label contains this
# string"), so it reported "PlayerStart count0" for Tower - a level that
# demonstrably has two. Counting by class over every actor cannot have that failure
# mode, and it also gives the "must be alive" counts the brief requires in one pass.

import unreal

with open(r"E:\GNight\_staging\gnq\target.txt", "r", encoding="utf-8") as f:
    target = f.read().strip()

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_editor_world()
if w is None:
    emit("EDITOR WORLD = None")
else:
    emit("MAP = %s" % w.get_name())

    actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
    emit("TOTAL_ACTORS = %d" % len(actors))

    counts = {}
    for a in actors:
        n = a.get_class().get_name()
        counts[n] = counts.get(n, 0) + 1

    emit("--- class counts ---")
    for n in sorted(counts):
        emit("  %-40s %d" % (n, counts[n]))

    # The four the brief requires printed as counts in every map.
    for key in ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat_C",
                "PlayerStart", "WorldSettings"):
        emit("MUSTALIVE %-22s = %d" % (key, counts.get(key, 0)))

    emit("--- PlayerStart actors (by CLASS, not label) ---")
    for a in actors:
        if a.get_class().get_name() == "PlayerStart":
            loc = a.get_actor_location()
            emit("  %-24s loc=(%.1f, %.1f, %.1f) label=%s"
                 % (a.get_name(), loc.x, loc.y, loc.z, a.get_actor_label()))

    emit("--- per-level GameMode override on WorldSettings ---")
    for a in actors:
        if a.get_class().get_name() == "WorldSettings":
            try:
                gm = a.get_editor_property("default_game_mode")
                emit("  WorldSettings.default_game_mode = %s"
                     % (gm.get_name() if gm else "<None>"))
            except Exception as e:
                emit("  WorldSettings.default_game_mode ERROR: %s" % e)

    emit("--- BP_Threat instances ---")
    for a in actors:
        if a.get_class().get_name().startswith("BP_Threat"):
            loc = a.get_actor_location()
            emit("  %-24s loc=(%.1f, %.1f, %.1f)" % (a.get_name(), loc.x, loc.y, loc.z))