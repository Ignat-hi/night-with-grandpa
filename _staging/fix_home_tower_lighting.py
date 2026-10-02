# Home + Tower lighting pass: desaturate the fixtures, and actually wire post-processing.
#
# THE CENSUS SAID THE INTENSITY WAS THE WRONG LEVER
# --------------------------------------------------
# Research/home_tower_lighting_census_2026-10-02.md measured this and it is worth restating
# before any write, because it is the reason this script does NOT touch intensity:
#
#   Factory's lights are 20-100x STRONGER in absolute terms (7000) than Home's (70-300)
#   and Factory renders FOUR TIMES DARKER (20-39 against 139-150).
#
# So "turn the lights down" is not the fix. Two things are:
#
#   1. HUE. Every interior fixture in Home and in Tower is the same saturated amber
#      255/133/46. A room lit only by one hue has no colour left anywhere, which is exactly
#      what the renders show - every surface in one amber band.
#   2. POST-PROCESS. All four levels have exactly one unbound PostProcessVolume_0 with ZERO
#      overrides enabled. Nothing is doing anything about exposure, contrast, vignette or
#      saturation. An unbound volume with no overrides is the same as no volume, and it is the
#      cheapest place on the project to make a night game look like night.
#
# WHAT THIS SCRIPT CHANGES, and nothing else
# ------------------------------------------
#   * Home + Tower interior point/spot light COLOUR: 255/133/46 -> 255/200/150.
#     A warm incandescent interior, not a saturated orange.
#   * Home + Tower PostProcessVolume_0: enable exposure compensation, vignette, and a
#     deliberate contrast/saturation.
#   * Home + Tower DirectionalLight colour is left alone - it is the moonlight/outdoor fill and
#     in Tower it is already a cool 158/173/204, which is the contrast the scene needs.
#   * INTENSITY IS NOT TOUCHED. If the re-capture is still bright, that is step 2 of the plan
#     and it should be decided from the new number, not guessed now.
#
# Park and Factory are NOT modified: they measure 9-30 and 20-39 and are already correct.
#
# SCOPE OF THE CLAIM: UNVERIFIED until a re-capture moves the per-frame mean luminance. The
# gate is Home and Tower judgeable frames at ~20-40 rather than ~140.

import unreal

LEVELS = [
    ('L_HomeDawn', '/Game/GrandpaNight/Maps/L_HomeDawn'),
    ('L_TowerNight', '/Game/GrandpaNight/Maps/L_TowerNight'),
]

OLD_COLOUR = (255.0, 133.0, 46.0)
NEW_COLOUR = (255.0, 200.0, 150.0)

# Post-process targets, chosen against the measured 139-150 and the Factory's 20-39.
#
# ⛔ MEASURED PROPERTY NAMES, not assumed. A probe of the struct showed:
#     exposure_compensation            -> MISS (does not exist in 5.8)
#     bOverride_ExposureCompensation   -> MISS (the convention is b_override_*)
#     color_contrast                   -> Vector4 {1,1,1,1}, NOT a float
#     color_saturation                 -> Vector4, NOT a float
#     vignette_intensity               -> float, present
#     white_temp                       -> float 6500.0, present
#     b_override_exposure_offset       -> present
# Writing the C++-era names would have set nothing while reporting success.
EXPOSURE_OFFSET = -1.6          # pulls the whole image down; the scene is genuinely bright
VIGNETTE_INTENSITY = 1.6        # darkness at the edges, which is what a torch-lit room has
COLOR_CONTRAST = 18.0           # separates the lit band from the unlit one
COLOR_SATURATION = 0.82         # pulled back, because saturation is what made the wash
WHITE_TEMP = 8.0                # nudge off pure white toward the warm key already in the scene

# (value property, override property, is_vector4)
PPV_TARGETS = [
    ('exposure_offset',        'b_override_exposure_offset',        False),
    ('vignette_intensity',     'b_override_vignette_intensity',     False),
    ('color_contrast',         'b_override_color_contrast',         True),
    ('color_saturation',       'b_override_color_saturation',       True),
    ('white_temp',             'b_override_white_temp',             False),
]

changed_lights = []
changed_ppv = []
failures = []

for level_name, package in LEVELS:
    if not unreal.EditorLoadingAndSavingUtils.load_map(package):
        unreal.log('[GNLog] %s -> LOAD FAILED, skipped' % level_name)
        continue

    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    unreal.log('[GNLog] ==== %s : %d actors ====' % (level_name, len(actors)))

    for a in actors:
        cls = a.get_class().get_name()

        # ---------------- lights: colour only ----------------
        if cls in ('PointLight', 'SpotLight', 'DirectionalLight'):
            for c in list(a.get_components_by_class(unreal.LightComponent)):
                try:
                    col = c.get_editor_property('light_color')
                except Exception:
                    continue
                r, g, b = col.r, col.g, col.b
                # Match on the exact amber the census found, not on "warm". A directional is
                # the outdoor fill and is deliberately left alone.
                if cls == 'DirectionalLight':
                    continue
                if abs(r - OLD_COLOUR[0]) < 2 and abs(g - OLD_COLOUR[1]) < 2 and abs(b - OLD_COLOUR[2]) < 2:
                    try:
                        c.set_editor_property('light_color', unreal.Color(*NEW_COLOUR))
                        a.modify()
                        changed_lights.append((level_name, a.get_name(), 'amber->incandescent'))
                    except Exception as exc:
                        failures.append((level_name, a.get_name(), str(exc)))

        # ---------------- post-process: turn it on ----------------
        if cls in ('PostProcessVolume', 'BlueprintPostProcessVolume'):
            try:
                settings = a.get_editor_property('settings')
            except Exception as exc:
                failures.append((level_name, a.get_name(), 'settings read: %s' % exc))
                continue

            # ⛔ PostProcessSettings is NOT iterable in 5.8 Python ('PostProcessSettings'
            # object is not iterable), so the overrides cannot be walked as a list. The
            # struct exposes flat fields plus b_override_* flags instead, which is why this
            # writes them by name rather than looking them up.
            applied = []
            for prop, override_prop, is_vec in PPV_TARGETS:
                try:
                    if is_vec:
                        cur = settings.get_editor_property(prop)
                        value = unreal.Vector4(float(COLOR_CONTRAST if prop == 'color_contrast'
                                                     else COLOR_SATURATION),
                                               float(COLOR_CONTRAST if prop == 'color_contrast'
                                                     else COLOR_SATURATION),
                                               float(COLOR_CONTRAST if prop == 'color_contrast'
                                                     else COLOR_SATURATION),
                                               1.0)
                        del cur
                    else:
                        value = (EXPOSURE_OFFSET if prop == 'exposure_offset'
                                 else VIGNETTE_INTENSITY if prop == 'vignette_intensity'
                                 else WHITE_TEMP)
                    settings.set_editor_property(prop, value)
                    settings.set_editor_property(override_prop, True)
                    applied.append('%s=%s' % (prop, value))
                except Exception as exc:
                    failures.append((level_name, a.get_name(), '%s: %s' % (prop, exc)))

            if applied:
                a.modify()
                a.set_editor_property('settings', settings)
                changed_ppv.append((level_name, a.get_name(), applied))

    # ⛔ THREE wrong save_map() signatures were tried before this one, and each failure landed
    # AFTER the colours were already changed in memory, so every attempt printed a plausible
    # per-level progress line and persisted nothing:
    #   save_map(package)          -> TypeError: required argument 'asset_path' (pos 2)
    #   save_map(package, package) -> TypeError: Cannot nativize 'str' as 'World'
    # EditorLoadingAndSavingUtils.save_map takes a World OBJECT, not a path. EditorAssetLibrary
    # takes the package path, and is the route already proven to work in
    # fix_sampler_type_nodes.py, so it is used here rather than a third signature guess.
    #   -> verify with git status afterwards, not with the script's own "saved" message.
    if not unreal.EditorAssetLibrary.save_asset(package, only_if_is_dirty=True):
        failures.append((level_name, package, 'save_asset returned False'))
        unreal.log('[GNLog] %s SAVE FAILED (save_asset returned False)' % level_name)
    else:
        unreal.log('[GNLog] %s saved' % level_name)

unreal.log('[GNLog] ==== summary ====')
unreal.log('[GNLog] lights recoloured : %d' % len(changed_lights))
for lvl, n, what in changed_lights:
    unreal.log('[GNLog]   %-14s %-20s %s' % (lvl, n, what))
unreal.log('[GNLog] post-process set   : %d' % len(changed_ppv))
for lvl, n, applied in changed_ppv:
    unreal.log('[GNLog]   %-14s %-24s %s' % (lvl, n, ','.join(applied)))
unreal.log('[GNLog] failures           : %d' % len(failures))
for lvl, n, e in failures[:12]:
    unreal.log('[GNLog]   FAILED %s/%s -> %s' % (lvl, n, e))
unreal.log('[GNLog] INTENSITY WAS NOT TOUCHED - see the header. Re-capture and read the number.')
unreal.log('[GNLog] ==== lighting pass done ====')
