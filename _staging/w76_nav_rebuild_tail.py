    # ---- 4. probe RIGHT AFTER the command --------------------------------
    #
    # NO POST-TICK POLLER HERE, and that is measured, not a preference:
    # `-ExecutePythonScript` together with `-unattended` makes the editor SHUT DOWN
    # as soon as the script returns -- the previous attempt registered a ticker,
    # logged "post-tick poller registered", and the log then reads
    # `LogExit: Editor shut down` at frame 4 with the poller never having run once.
    # So the bake must complete INSIDE this call. `RebuildNavigation` is the exec
    # command that calls `UNavigationSystemV1::Build()` (NavigationSystem.cpp:5659),
    # and in the editor that rebuild runs synchronously -- which the probe below
    # either confirms or refutes, and the report says which.
    attempts = []
    hits = 0
    for attempt in range(3):
        h, e = projections()
        hits = sum(1 for x in (h or []) if x["hit"]) if h else 0
        attempts.append({"attempt": attempt, "hits": hits, "error": e,
                         "at": [{"name": x["name"], "hit": x["hit"], "at": x["at"]}
                                for x in (h or [])]})
        L("probe %d after the bake command: %d of %d points on the navmesh"
          % (attempt, hits, len(TESTS)))
        if hits >= 3:
            break
        if attempt < 2:
            # The probe is the instrument, so a miss is information: ask for the
            # bake again rather than sleeping and hoping.  A sleep here would
            # BLOCK the game thread, which is the thread the generator needs.
            unreal.SystemLibrary.execute_console_command(w, "RebuildNavigation")
    R["probe_attempts"] = attempts
    R["hits_after"] = hits
    R["projections_after"] = attempts[-1]["at"]

    # ---- 5. save, whatever the probe said -------------------------------
    # A save with no tiles is still the best available state, and reporting it is
    # the point: the launcher's DISK gate is what decides whether this worked.
    routes = {}
    for label, fn in (
        ("level_editor_subsystem.save_current_level", lambda: les.save_current_level()),
        ("level_editor_subsystem.save_all_dirty_levels", lambda: les.save_all_dirty_levels()),
        ("EditorLoadingAndSavingUtils.save_map", lambda: unreal.EditorLoadingAndSavingUtils.save_map(world(), MAP)),
        ("EditorAssetLibrary.save_asset", lambda: unreal.EditorAssetLibrary.save_asset(MAP, False)),
    ):
        try:
            routes[label] = bool(fn())
        except Exception as e3:
            routes[label] = "raised %r" % (e3,)
    R["save_routes"] = routes
    L("save routes: %s" % json.dumps(routes))

    R["verdict"] = ("bake probe hits=%d of %d; save reported %s "
                    "-- the LAUNCHER checks the .umap on disk for growth"
                    % (hits, len(TESTS), any(v is True for v in routes.values())))
    L(R["verdict"])
    dump(final=True)
