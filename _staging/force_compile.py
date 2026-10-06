import unreal
say = lambda m: unreal.log("[COMPILE] " + str(m))
mats = ["/Game/Art/AC_Concrete002/M_Concrete002_Ground",
        "/Game/Art/LevelMats/M_Home_Walls",
        "/Game/Art/Park/M_Park_Bark"]
for p in mats:
    m = unreal.load_asset(p)
    say("loaded %s -> %s" % (p, "OK" if m else "None"))
    if m:
        try:
            unreal.MaterialEditingLibrary.recompile_material(m)
            say("  recompile_material(%s) called" % p)
        except Exception as exc:
            say("  recompile raised %s" % exc)
        # Recompiling forces the shader compile and therefore the error text.
        try:
            unreal.MaterialEditingLibrary.update_material_instance(m)
        except Exception:
            pass
say("DONE")