# CENSUS, READ-ONLY: which art textures are still at a stub size?
#
# WHY
# ---
# M_Home_Walls reads as heavy blue speckle rather than plaster, and the probe found why:
#
#   T_PaintedPlaster017_NormalDX   size 32x32   compression_settings 1 (TC_NORMALMAP)
#
# A 32x32 NORMAL map stretched across a whole wall is the defect. At that size the map has
# almost no spatial detail, so per-texel normal variation becomes large blocks of noise, and
# DXT5 normal compression on top of it produces exactly this speckle. It was invisible while
# the frame was blown out at mean luminance 139.
#
# This is NOT a new class. Research/texture_32px_rootcause_2026-10-01.md fixed 15 textures found
# at 32x32 (commit e2dde89) - and T_PaintedPlaster017_NormalDX was not among them. So the class
# was closed by FIXING ITS MEMBERS, not by fixing its cause, and it still has members.
#
# This census is the closing move: every art texture, with its real on-disk dimensions compared
# against the source PNG, so "which ones are still stubs" is a list and not a suspicion.
#
# WHY THE SOURCE PNG IS COMPARED RATHER THAN TRUSTING THE IMPORT
# ------------------------------------------------------------
# The 15 earlier textures were fixed by re-importing with replace_existing_settings=True, which
# cleared a stored size cap. A cap can come back. Reading the texture's own size against the
# source file on disk catches a stub whether the cause was the cap, the source, or a later edit -
# and it catches the case where the source PNG ITSELF is small, which re-importing cannot fix.
#
# READ-ONLY. It writes nothing.

import unreal
import os
import re

CONTENT_ROOT = unreal.Paths.project_content_dir()
ART_ROOT = os.path.join(CONTENT_ROOT, 'Art')

DATA = re.compile(r'(normal|_nrm|rough|metal|ambientocclusion|_ao|_orm|displacement|_disp|'
                  r'_height|mask|cavity|_curv)', re.IGNORECASE)
COLOUR = re.compile(r'(basecolor|_base_color|albedo|diffuse|emissive|_color|_col\b)', re.IGNORECASE)

rows = []

for dirpath, _dn, fns in os.walk(ART_ROOT):
    for fn in fns:
        if not fn.lower().endswith('.uasset'):
            continue
        base = fn[:-len('.uasset')]
        if not base.startswith('T_'):
            continue
        full = os.path.join(dirpath, fn)
        rel = os.path.relpath(full, CONTENT_ROOT).replace('\\', '/')
        pkg = '/Game/' + rel.rsplit('.', 1)[0]

        tex = unreal.load_asset(pkg)
        if tex is None or not isinstance(tex, unreal.Texture2D):
            continue

        try:
            w = tex.blueprint_get_size_x()
            h = tex.blueprint_get_size_y()
        except Exception:
            continue

        comp = str(tex.get_editor_property('compression_settings'))
        mip = str(tex.get_editor_property('mip_gen_settings'))
        srgb = bool(tex.get_editor_property('srgb'))

        # The source PNG next to it, if the import folder kept one.
        src = None
        for cand in (os.path.join(dirpath, base + '.png'),
                     os.path.join(os.path.dirname(dirpath), base + '.png')):
            if os.path.exists(cand):
                src = cand
                break
        src_size = None
        if src:
            try:
                with open(src, 'rb') as fh:
                    head = fh.read(32)
                if head[:8] == b'\x89PNG\r\n\x1a\n':
                    src_size = (int.from_bytes(head[16:20], 'big'),
                                int.from_bytes(head[20:24], 'big'))
            except Exception:
                pass

        kind = 'DATA' if DATA.search(base) else ('colour' if COLOUR.search(base) else 'other')
        rows.append({'name': base, 'pkg': pkg, 'w': w, 'h': h,
                     'comp': comp, 'mip': mip, 'srgb': srgb,
                     'kind': kind, 'src': src_size,
                     'src_path': src})

small = [r for r in rows if min(r['w'], r['h']) <= 64]
normal_small = [r for r in small if 'NORMAL' in r['kind'] or 'NORMAL' in r['comp']]

unreal.log('[GNLog] ==== texture size census (READ ONLY) ====')
unreal.log('[GNLog] art textures examined : %d' % len(rows))
unreal.log('[GNLog] at <= 64 px          : %d' % len(small))
unreal.log('[GNLog] ...of those, NORMAL   : %d' % len(normal_small))
unreal.log('[GNLog] --- every small one, with its source PNG if one was kept ---')
for r in sorted(small, key=lambda x: (x['kind'], x['name'])):
    src = ('%dx%d' % r['src']) if r['src'] else 'no source PNG found'
    cap = ''
    if r['src'] and (r['w'], r['h']) != r['src']:
        cap = '   <-- STUBBED, source is %s' % src
    unreal.log('[GNLog]   %-42s %5dx%-5d srgb=%-5s %-6s src=%s%s' % (
        r['name'], r['w'], r['h'], r['srgb'], r['kind'], src, cap))

unreal.log('[GNLog] --- summary by size ---')
buckets = {}
for r in rows:
    k = 'LE64' if min(r['w'], r['h']) <= 64 else (
         'LE256' if min(r['w'], r['h']) <= 256 else (
         'LE512' if min(r['w'], r['h']) <= 512 else 'GT512'))
    buckets[k] = buckets.get(k, 0) + 1
for k in sorted(buckets):
    unreal.log('[GNLog]   %-6s %d' % (k, buckets[k]))
unreal.log('[GNLog] ==== census done ====')