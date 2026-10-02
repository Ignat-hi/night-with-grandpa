# CENSUS, READ-ONLY: what is actually lighting Home and Tower?
#
# WHY THIS FILE
# -------------
# Measured 2026-10-02, per-frame mean Rec.601 luminance from the eyes-gate sidecars:
#
#   Park      9.13 (interior) .. 30.35 (exterior)
#   Factory  20.18 .. 39.16
#   Home    139.32 .. 149.70        <- the defect
#   Tower   136.25 .. 141.06        <- the defect
#
# frac_clipped is 0.17-1.40 %, so this is NOT clipping. Home and Tower are bright, warm and
# low-contrast: every surface compressed into one amber band, shadows filled, nothing dark left
# for Grandpa to come from. That is the defect this census is here to locate.
#
# THE ONE THING THIS MUST NOT BECOME
# ----------------------------------
# An intensity slider. Home and Tower are not "a bit too bright" - they are 4-15x the darkest
# level in a night-survival horror game, and the cause could be light intensity, exposure, a
# post-process volume, a skylight, a material emissive, or a combination. Turning a number
# down before reading the census is the move that produces a level that is merely dull instead
# of dark, and it destroys the information this pass exists to collect.
#
# So: read first. Report every light with its class, intensity, colour, and whether it is
# inside a post-process volume or a BP_ volume. The next decision follows from the table.
#
# READ-ONLY. It writes nothing.

import unreal
import json
import os

LEVELS = [
    ('L_HomeDawn', '/Game/GrandpaNight/Maps/L_HomeDawn'),
    ('L_TowerNight', '/Game/GrandpaNight/Maps/L_TowerNight'),
    ('L_FactoryNight', '/Game/GrandpaNight/Maps/L_FactoryNight'),
    ('L_ParkNight', '/Game/GrandpaNight/Maps/L_ParkNight'),
]

report = {}

for level_name, package in LEVELS:
    if not unreal.EditorLoadingAndSavingUtils.load_map(package):
        unreal.log('[GNLog] %s -> LOAD FAILED' % level_name)
        continue

    w = unreal.EditorLevelLibrary.get_editor_world()  # deprecated but present in 5.8
    actors = unreal.EditorLevelLibrary.get_all_level_actors()

    rows = []
    for a in actors:
        cls = a.get_class().get_name()
        if 'Light' not in cls and 'SkyLight' not in cls:
            continue
        loc = a.get_actor_location()
        # ⛔ 'Vector' object is not iterable in UE 5.8's Python Vector. Reading .x/.y/.z
        # explicitly. The whole census died on this one line before printing anything, which
        # is a script that fails silently from the outside: the log showed a DeprecationWarning
        # and a traceback and nothing else, so a pass/fail that only looks for the completion
        # marker would read "no lights found" rather than "the script crashed".
        row = {
            'name': a.get_name(),
            'class': cls,
            'location': [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
        }
        # ⛔ LIGHT PROPERTIES LIVE ON THE COMPONENT, NOT THE ACTOR. Reading
        # `actor.get_editor_property('intensity')` returns nothing and my try/except turned
        # that into I=n/a / rgb=? for all 55 lights across four levels - a census with no
        # measurements in it, which is worse than no census because it looks like a result.
        # This is AGENTS.md section 2.5 contract #4 and it should have been applied first.
        comps = list(a.get_components_by_class(unreal.LightComponent))
        row['components'] = [c.get_class().get_name() for c in comps]
        for c in comps:
            try:
                row['intensity'] = float(c.get_editor_property('intensity'))
            except Exception:
                pass
            try:
                c2 = c.get_editor_property('light_color')
                row['color'] = [round(c2.r, 3), round(c2.g, 3), round(c2.b, 3)]
            except Exception:
                pass
            for prop in ('temperature', 'use_temperature', 'cast_shadows',
                         'affects_world', 'intensity_units', 'source_radius',
                         'bUseInverseSquaredFalloff'):
                try:
                    v = c.get_editor_property(prop)
                    row[prop] = v if not hasattr(v, 'r') else str(v)
                except Exception:
                    pass
        # Fall back to the actor only if the component had no intensity, so the column is
        # never silently blank again.
        if 'intensity' not in row:
            for prop in ('intensity',):
                try:
                    row['intensity'] = float(a.get_editor_property(prop))
                    row['intensity_from'] = 'ACTOR (unexpected - see contract #4)'
                except Exception:
                    pass
        rows.append(row)

    # Post-process volumes and sky-atmosphere are lighting too, and are the usual reason a
    # whole level reads flat.
    ppv = []
    for a in actors:
        if a.get_class().get_name() in ('PostProcessVolume', 'BlueprintPostProcessVolume'):
            r = {'name': a.get_name(),
                 'unbound': bool(a.get_editor_property('unbound'))}
            for prop in ('settings', 'priority', 'blend_radius', 'blend_weight'):
                if prop == 'settings':
                    continue
                try:
                    r[prop] = a.get_editor_property(prop)
                except Exception:
                    pass
            try:
                s = a.get_editor_property('settings')
                subs = []
                for st in s:
                    # Keep only the overrides that are actually ON.
                    if bool(st.get_editor_property('override')):
                        entries = {}
                        for p in ('exposure_compensation', 'auto_exposure_method',
                                  'bloom_intensity', 'vignette_intensity',
                                  'color_contrast', 'color_saturation', 'white_temp',
                                  'low_pressure_shadows'):
                            try:
                                entries[p] = st.get_editor_property(p)
                            except Exception:
                                pass
                        subs.append({'name': st.get_editor_property('name'),
                                     'entries': entries})
                r['overrides'] = subs
            except Exception as exc:
                r['overrides_error'] = str(exc)
            ppv.append(r)

    report[level_name] = {'lights': rows, 'post_process': ppv,
                          'light_count': len(rows), 'ppv_count': len(ppv)}

    unreal.log('[GNLog] ==== %s : %d lights, %d post-process volumes ====' % (level_name, len(rows), len(ppv)))
    for r in sorted(rows, key=lambda x: -x.get('intensity', 0.0)):
        col = r.get('color')
        cols = ('rgb=%.2f/%.2f/%.2f' % tuple(col)) if col else 'rgb=?'
        unreal.log('[GNLog]   %-34s %-26s I=%-10s %s%s' % (
            r['name'], r['class'],
            ('%.2f' % r['intensity']) if 'intensity' in r else 'n/a',
            cols,
            ('  TEMP' if r.get('use_temperature') else '')))
    for p in ppv:
        ov = p.get('overrides') or []
        names = ','.join([o['name'] for o in ov]) or 'none'
        unreal.log('[GNLog]   PPV %-28s unbound=%s overrides=%s' % (p['name'], p['unbound'], names))
        for o in ov:
            unreal.log('[GNLog]       %-24s %s' % (o['name'], o['entries']))

out = r'E:\GNight\_staging\light_census.json'
with open(out, 'w') as fh:
    json.dump(report, fh, indent=1)
unreal.log('[GNLog] wrote %s' % out)
unreal.log('[GNLog] READ-ONLY CENSUS DONE')
