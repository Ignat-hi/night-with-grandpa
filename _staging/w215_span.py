"""w215_span.py -- DO THE SIMULATED PARTICLES EXPLODE, OR IS THE RENDER MAPPING THE DEFECT?

WHY THIS RUN EXISTS. Nine instruments in a row have measured the ASSET and found it clean (w212:
71.25 x 47.23 x 131.29 cm rest sheet, identical render group, 0 empty skin weights, every dynamic
vertex tethered) while the picture tears into metre-scale blades (w213). Every lever around the
asset is measurably inert: ClothMaxDistanceScale (w203), ClothGeometryScale (w205), the physics
asset (w211) and -- as of w214 -- the solver, which is now proven to be written, saved and
re-read as dt=0.01667 substeps=4 with the blades unchanged.

That leaves two mechanisms and ONE number separates them:

    SIM EXPLODES       the simulated particles are metres apart
                       -> integrator, kinematic set, or the space the sheet is solved in.
    MAPPING IS WRONG   the particles stay ~131 cm and the SKM section still tears
                       -> GenerateMeshToMeshVertData (ClothAssetSKMClothingAsset.cpp:427-476),
                          which is OUR path: section 2 is 32 590 tris / ~16k verts against a
                          5 153-vertex render pattern, so the engine takes the no-matching-section
                          branch and generates a nearest-triangle mapping.

`MeasureClothSimulation` (this build) reads `GetClothSimulatedPosition_GameThread`, i.e. the buffer
the render deformer consumes, and reports its extent in COMPONENT space -- the only space where
131.29 cm means anything.

The run also spends one cheap lever that needs no rebuild: the runtime interactor
(`GetClothingSimulationInteractor()` -> SetNumSubsteps / SetNumIterations). If higher sub-steps
and iterations change the picture, the solver is under-resolved; if nothing moves, the defect is
structural and no solver setting will ever fix it.

Writes _staging/w215_span.json. Read-only with respect to assets.
"""

import json
import time

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w215_span.json"

CAM_BACK = -420.0          # pawn placed BEHIND the threat along his heading (front is -Y)
PAWN_Z = 200.0

S = {"phase": "boot", "frame": 0, "errors": [], "steps": [], "notes": []}
_st = {"phase": "boot", "n": 0, "wait": 0, "step": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "t0": None}


def L(m):
    unreal.log("[w215] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def measure(tag):
    """The decisive number. Reported verbatim into the JSON and the log."""
    try:
        text = unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000)
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    L("MEASURE %-10s %s" % (tag, text))
    return str(text)


def read_interactor():
    out = {}
    try:
        it = _st["comp"].get_clothing_simulation_interactor()
    except Exception as e:
        return {"error": str(e)[:160]}
    if it is None:
        return {"interactor": None}
    out["class"] = it.get_class().get_name()
    for attr in ("num_substeps", "num_iterations", "num_cloths",
                 "num_kinematic_particles", "num_dynamic_particles", "simulation_time"):
        for getter in ("get_" + attr, attr):
            try:
                out[attr] = getattr(it, getter)()
                break
            except Exception:
                continue
    return out


def set_interactor(substeps, iterations):
    it = None
    try:
        it = _st["comp"].get_clothing_simulation_interactor()
    except Exception as e:
        S["errors"].append("interactor get: " + str(e)[:160])
        return None
    if it is None:
        return None
    done = {}
    for name, value in (("set_num_substeps", substeps), ("set_num_iterations", iterations)):
        try:
            getattr(it, name)(int(value))
            done[name] = True
        except Exception as e:
            done[name] = str(e)[:120]
    return done


def place_camera(origin):
    _st["pawn"].set_actor_location(
        unreal.Vector(origin[0] + CAM_BACK, origin[1], PAWN_Z), False, False)
    _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-7.0, yaw=180.0))


def shot(name):
    png = "%s/w215_%s.png" % (OUT, name)
    try:
        _st["busy"] = True
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (name, str(e)[:160]))
        return None
    finally:
        _st["busy"] = False


# (tag, frames_before, action) -- action runs ONCE when the step starts.
PLAN = [
    # The baseline: whatever the simulation is doing with the shipped settings.
    ("base", 30, lambda: measure("base")),
    # Runtime solver sweep. Costs no rebuild and answers "under-resolved or structural".
    ("sub8", 90, lambda: set_interactor(8, 8)),
    ("sub16", 150, lambda: set_interactor(16, 16)),
    # Reference: the same frame with the sim off, which has been clean at every stage.
    ("off", 40, None),
]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["t0"] = time.time()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:120])
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st.update({"threat": threat, "comp": cs[0] if cs else None,
                    "pawn": unreal.GameplayStatics.get_player_pawn(world, 0),
                    "pc": unreal.GameplayStatics.get_player_controller(world, 0)})
        if None in (_st["comp"], _st["pawn"], _st["pc"]):
            S["errors"].append("missing components")
            _st["phase"] = "failed"
            save()
            return
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(7000.0)
                lights[0].set_inner_cone_angle(40.0)
                lights[0].set_outer_cone_angle(62.0)
                lights[0].set_intensity(6000.0)
        except Exception:
            pass
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 40:
            save()
            return
        S["interactor_before"] = read_interactor()
        L("interactor before = %s" % S["interactor_before"])
        _st["phase"] = "run"
        _st["step"] = 0
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "run":
        if _st["step"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, frames, action = PLAN[_st["step"]]
        place_camera(v3(_st["threat"].get_actor_location()))
        if _st["wait"] == 0:
            rec = {"tag": tag, "frames_waited": frames,
                   "elapsed_s": round(time.time() - _st["t0"], 2)}
            if tag == "off":
                applied = None
                for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
                    try:
                        _st["comp"].set_editor_property(name, True)
                        applied = name
                        break
                    except Exception:
                        continue
                rec["sim_off_applied_via"] = applied
            elif action is not None:
                rec["action"] = action()
            rec["interactor"] = read_interactor()
            rec["span"] = measure(tag)
            S["steps"].append(rec)
            save()
        _st["wait"] += 1
        if _st["wait"] < 3:
            save()
            return
        rec = S["steps"][_st["step"]]
        rec["png"] = shot(tag)
        _st["step"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        try:
            for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
                try:
                    _st["comp"].set_editor_property(name, False)
                    break
                except Exception:
                    continue
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE steps=%d errors=%d" % (len(S["steps"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
