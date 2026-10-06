import io, re

src = io.open(r"E:\GNight\_staging\build\capture_eyes_gate.py", encoding="utf-8").read()

# 1. park only - the decisive test is about the park's ground
src = src.replace(
  'RUN_LEVELS = ("L_TowerNight", "L_HomeDawn", "L_ParkNight", "L_FactoryNight")',
  'RUN_LEVELS = ("L_ParkNight",)', 1)

# 2. distinct artifact prefix so the committed BASELINE is not overwritten
src = src.replace('SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")',
                  'SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")\nSLUG_PREFIX = "metalswap_"', 1)

# 3. inject the material swap immediately after the level is loaded and settled.
#    Hook point: the load at 1792 is followed by a settle and an actor roster.
anchor = '''    yield from wait_seconds(1.0, " level-settle")
    actors = level_actors()'''
hook = '''    yield from wait_seconds(1.0, " level-settle")
    actors = level_actors()

    # ---- GROUND MATERIAL DECISIVE TEST (injected 2026-10-01) --------------------
    # The carried state names this test as decisive and it has never been run:
    #   "visible 10 m tile grid on ground - H1 non-seamless texture vs
    #    H2 VSM/Lumen artifact, UNRESOLVED, decisive test = swap ground slot to
    #    M_MetalPlates006 and re-render same camera"
    # Same camera, same 6-frame settle, same cvar neutralisation. The ONLY
    # difference between this render set and the committed baseline is the ground
    # material, which is what makes the comparison worth anything.
    #
    # NOTHING IS SAVED. This is an in-memory override on editor objects; the
    # process exits without a level save, so L_ParkNight on disk is untouched and
    # the baseline stays authoritative. The before/after materials are printed and
    # recorded so a reviewer can see the swap actually happened rather than
    # assuming the two sets differ for some other reason.
    GROUND_MESH_HINTS = ("ground", "floor", "asphalt", "paving")
    TEST_MAT = "/Game/Art/AC_MetalPlates006/M_MetalPlates006"
    _test_mat = unreal.load_asset(TEST_MAT)
    RESULT["ground_swap"] = {"target": TEST_MAT, "loaded": _test_mat is not None,
                             "actors": []}
    if _test_mat is None:
        say("GROUND SWAP: %s did not load - the two render sets would be identical"
            % TEST_MAT)
    else:
        for _a in actors:
            try:
                _lbl = _a.get_name()
                _mesh = None
                for _p in ("static_mesh_component", "mesh"):
                    try:
                        _c = _a.get_editor_property(_p)
                    except Exception:
                        _c = None
                    if _c is None:
                        continue
                    try:
                        _mesh = _c.get_editor_property("static_mesh")
                    except Exception:
                        _mesh = None
                    if _mesh is not None:
                        break
                if _mesh is None:
                    continue
                _mn = _mesh.get_name().lower()
                if not any(h in _mn or h in _lbl.lower() for h in GROUND_MESH_HINTS):
                    continue
                _comp = _a.get_editor_property("static_mesh_component")
                _mats = list(_comp.get_editor_property("static_materials"))
                _before = [m.material_slot_name for m in _mats]
                _was = [m.material_interface for m in _mats]
                for _i, _m in enumerate(_mats):
                    _comp.set_material(_i, _test_mat)
                _comp.modify()
                _a.modify()
                RESULT["ground_swap"]["actors"].append(
                    {"label": _lbl, "mesh": _mesh.get_name(),
                     "slots": len(_mats), "before": [str(w) for w in _was],
                     "after": [str(_comp.get_material(i)) for i in range(len(_mats))]})
            except Exception as exc:
                RESULT["ground_swap"]["actors"].append(
                    {"error": "%s: %s" % (type(exc).__name__, exc)})
        _n = len(RESULT["ground_swap"]["actors"])
        say("GROUND SWAP: %d ground actor(s) re-slotted to %s (levels are NOT saved)"
            % (_n, TEST_MAT))
        for _r in RESULT["ground_swap"]["actors"]:
            say("   %s  mesh=%s  before=%s  after=%s"
                % (_r.get("label"), _r.get("mesh"), _r.get("before"), _r.get("after")))'''
assert anchor in src
src = src.replace(anchor, hook, 1)

io.open(r"E:\GNight\_staging\build\capture_ground_swap.py", "w",
        encoding="utf-8", newline="").write(src)
print("wrote capture_ground_swap.py (park only, in-memory ground swap, no save)")