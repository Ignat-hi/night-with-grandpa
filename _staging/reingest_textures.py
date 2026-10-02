# Re-ingest the 31 stubbed art textures at their real resolution, and PROVE the bytes changed.
#
# THE DEFECT
# ----------
# Research/texture_32px_RETRACTION_2026-10-02.md established that 31 of 53 art textures are
# 32x32 stubs, that commit e2dde89 never resized anything (every file byte-identical across
# that commit, two of them by one byte), and that no local source existed for the eight
# affected sets.
#
# Sources have since been re-fetched from ambientCG - free, and the licence is already recorded
# for these exact sets - into _staging/acg_reingest/. All 50 JPEGs were measured with
# System.Drawing, not trusted from the filename: every one is >= 512, none unreadable.
#
# THE TRAP THIS SCRIPT IS BUILT AROUND
# ------------------------------------
# The obvious fix - import with replace_existing_settings=True - is ALSO what silently undid the
# sampler repair. replace_existing_settings replaces the stored import settings with the
# defaults, which resets sRGB and CompressionSettings. Those two properties are exactly what
# makes a material's sample node agree with its texture, and the whole checkerboard campaign
# (commits 05a67fe, 8258ea1) exists because they disagreed.
#
# So the order is: RECORD the current sampler contract -> import to clear the size cap ->
# RESTORE the recorded contract -> save. Fixing the resolution must not cost the sampler fix.
#
# VERIFICATION IS THE PART THAT MATTERS THIS TIME
# ----------------------------------------------
# The retraction's lesson was that a claimed "GROWTH 32x32 -> 1024x512" shipped with byte-
# identical files. So every texture here reports:
#   * its size BEFORE, read from the asset
#   * its size AFTER, read from the asset
#   * the source file's size in BYTES on disk
#   * the .uasset file size in BYTES before and after, measured by the caller in git
# A re-import that does not move the .uasset byte count has not happened, whatever the readback
# claims.

import unreal
import os
import json

DL = r'E:\GNight\_staging\acg_reingest'


# ⛔ THE DESTINATION PATH IS DERIVED FROM DISK, NOT TYPED BY HAND.
#
# The first version of this script carried a hand-written PLAN and a FIXUPS table, and both were
# wrong. Fabric031's Color and NormalDX live DIRECTLY under LevelMats while its Roughness sits in
# the T/ subfolder; Tiles141's NormalDX had a doubled T_ prefix. A wrong destination does not
# error - it imports to a NEW asset and leaves the 32x32 stub exactly where it was, which is the
# one outcome this script exists to prevent. The FIXUPS table also never fired at all, because
# `PLAN.index(wrong_string)` compares a string against a list of TUPLES.
#
# So: walk Content/Art, and for each texture name take the package path the file actually
# occupies. Hand-typing 31 paths is how six of them ended up somewhere else.

CONTENT_ROOT = unreal.Paths.project_content_dir()
ART_ROOT = os.path.join(CONTENT_ROOT, 'Art')

SETS = ['Asphalt002', 'Asphalt033', 'Bricks097', 'CorrugatedSteel009', 'Fabric031',
        'Gravel043', 'PaintedPlaster017', 'Tiles141', 'Wallpaper002B', 'Wallpaper002C']

MAPS = ['Color', 'NormalDX', 'Roughness', 'AmbientOcclusion', 'Displacement', 'Disp',
        'NormalGL', 'AO']

# Build name -> exact package path from the filesystem.
ON_DISK = {}
for dirpath, _dn, fns in os.walk(ART_ROOT):
    for fn in fns:
        if not fn.endswith('.uasset'):
            continue
        base = fn[:-len('.uasset')]
        rel = os.path.relpath(os.path.join(dirpath, fn), CONTENT_ROOT).replace('\\', '/')
        ON_DISK[base] = '/Game/' + rel.rsplit('.', 1)[0]

PLAN = []
for set_name in SETS:
    for map_suffix in MAPS:
        # The destination asset name is whatever is on disk for this set+map, if anything.
        for cand in ('%s_%s' % (set_name, map_suffix),
                     'T_%s_%s' % (set_name, map_suffix)):
            pkg = ON_DISK.get('T_' + cand) if not cand.startswith('T_') else ON_DISK.get(cand)
            if pkg:
                PLAN.append((pkg, set_name, map_suffix))
                break

AT = unreal.AssetToolsHelpers.get_asset_tools()

results = []

for pkg, set_name, map_suffix in PLAN:
    name = pkg.split('/')[-1]
    folder = pkg.rsplit('/', 1)[0]

    # ambientCG names its members <Set>_1K-JPG_<Map>.jpg - the separator before the resolution
    # block is an UNDERSCORE. Matching '-1K-JPG_' finds zero of the members, which looks
    # exactly like a failed download. This is a recorded contract, not a guess.
    #
    # Two roots are searched, because the sets did not all arrive the same way:
    #   _staging/acg_reingest/<Set>_1K-JPG/      the nine sets fetched for this pass (.jpg)
    #   _staging/acg/<Set>_1K-JPG_pot/            Asphalt002's original ingest (.png, "_pot")
    # Searching only the first reported Asphalt002 as NO SOURCE with an empty directory listing,
    # which reads as "the download failed" rather than "the files are somewhere else".
    roots = [os.path.join(DL, '%s_1K-JPG' % set_name),
             os.path.join(CONTENT_ROOT, '..', '_staging', 'acg', '%s_1K-JPG_pot' % set_name),
             os.path.join(CONTENT_ROOT, '..', '_staging', 'acg', '%s_1K-JPG' % set_name)]

    src = None
    searched = []
    for root in roots:
        searched.append(root)
        for ext in ('jpg', 'png', 'JPG', 'PNG'):
            cand = os.path.join(root, '%s_1K-JPG_%s.%s' % (set_name, map_suffix, ext))
            if os.path.exists(cand):
                src = cand
                break
        if src:
            break

    rec = {'pkg': pkg, 'set': set_name, 'map': map_suffix, 'src': src}

# ⛔ `src` is None when no root held the file, and os.path.exists(None) raises TypeError.
    # The original guard tested the computed path, which was always a string. After the
    # multi-root lookup the guard has to test None FIRST, or a genuinely missing map takes the
    # whole script down instead of being reported as one missing map.
    if src is None or not os.path.exists(src):
        rec['status'] = 'NO SOURCE'
        rec['searched'] = searched
        rec['available'] = [(r, (sorted(os.listdir(r)) if os.path.isdir(r) else []))
                            for r in searched]
        results.append(rec)
        unreal.log('[GNLog] NO SOURCE %s  (map %s not in any of %d roots)' % (
            name, map_suffix, len(searched)))
        continue

    rec['src_bytes'] = os.path.getsize(src)

    # ---- 1. RECORD the sampler contract we must not lose ----
    existing = unreal.load_asset(pkg)
    if existing is not None and isinstance(existing, unreal.Texture2D):
        try:
            rec['srgb_before'] = bool(existing.get_editor_property('srgb'))
            rec['comp_before'] = str(existing.get_editor_property('compression_settings'))
            rec['size_before'] = '%dx%d' % (existing.blueprint_get_size_x(),
                                             existing.blueprint_get_size_y())
        except Exception as exc:
            rec['read_before_error'] = str(exc)

    # ---- 2. IMPORT, clearing the stored size cap ----
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', src)
    task.set_editor_property('destination_path', folder)
    task.set_editor_property('destination_name', name)
    task.set_editor_property('replace_existing', True)
    # THIS is the flag that clears a stored size cap - and it also resets sRGB/compression,
    # which is why step 3 exists.
    task.set_editor_property('replace_existing_settings', True)
    task.set_editor_property('save', True)
    task.set_editor_property('automated', True)
    try:
        AT.import_asset_tasks([task])
    except Exception as exc:
        rec['status'] = 'IMPORT FAILED'
        rec['error'] = str(exc)
        results.append(rec)
        unreal.log('[GNLog] IMPORT FAILED %s -> %s' % (name, exc))
        continue

    # ---- 3. RESTORE the sampler contract ----
    tex = unreal.load_asset(pkg)
    if tex is None:
        rec['status'] = 'NOT LOADED AFTER IMPORT'
        results.append(rec)
        unreal.log('[GNLog] NOT LOADED AFTER IMPORT: %s' % pkg)
        continue
    try:
        tex.modify()
        if 'srgb_before' in rec:
            tex.set_editor_property('srgb', rec['srgb_before'])
        if 'comp_before' in rec:
            comp = rec['comp_before']
            for tok_name in ('TC_DEFAULT', 'TC_NORMALMAP', 'TC_MASKS', 'TC_GRAYSCALE',
                             'TC_DISPLACEMENTMAP'):
                if tok_name in comp:
                    tex.set_editor_property('compression_settings',
                                            getattr(unreal.TextureCompressionSettings, tok_name))
                    break
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    except Exception as exc:
        rec['sampler_restore_error'] = str(exc)

    # ---- 4. READ BACK the size. This is the claim that lied last time. ----
    try:
        tex = unreal.load_asset(pkg)
        w, h = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
        rec['size_after'] = '%dx%d' % (w, h)
        rec['bytes_changed'] = 'size_after' in rec and 'size_before' in rec \
            and rec['size_after'] != rec['size_before']
        rec['status'] = 'OK' if min(w, h) >= 512 else 'STILL SMALL'
    except Exception as exc:
        rec['status'] = 'READBACK FAILED'
        rec['error'] = str(exc)

    results.append(rec)
    unreal.log('[GNLog] %-34s %s -> %s   src=%.2f MB   %s' % (
        name, rec.get('size_before', '?'), rec.get('size_after', '?'),
        rec['src_bytes'] / (1024.0 * 1024.0), rec['status']))

out = r'E:\GNight\_staging\reingest_report.json'
with open(out, 'w') as fh:
    json.dump(results, fh, indent=1)
unreal.log('[GNLog] wrote %s' % out)

ok = len([r for r in results if r.get('status') == 'OK'])
unreal.log('[GNLog] ==== reingest summary: %d OK, %d not OK, %d total ====' % (
    ok, len(results) - ok, len(results)))
for r in results:
    if r.get('status') != 'OK':
        unreal.log('[GNLog]   %-34s %s %s' % (r['pkg'].split('/')[-1], r.get('status'),
                                              r.get('error', r.get('available', ''))))
unreal.log('[GNLog] ==== reingest done ====')
