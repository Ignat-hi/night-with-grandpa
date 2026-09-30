#!/usr/bin/env python
"""
fix_sfx_halo_regression.py -- restore the NUGEN Halo Upmix instance to the 20 A8 SFX projects.

Lane: SFX 7.1.4 regression fix. Date: 2026-09-30.
Owns: this file only, plus Research/sfx_halo_fix_2026-09-30.md.

WHAT THIS SCRIPT IS
-------------------
The A8 render pass (29.09) regenerated all 30 REAPER projects. In the 20 SFX projects that
regeneration removed a 1,029-line contiguous block from the FX chain:

    INTENSITY 2's trailer  MULTIFXLINK 0 / FLOATPOS 0 0 0 0 / FXID {...} / WAK 0 0      4 lines
    BYPASS 0 0 0                                                                      1 line
    NUGEN Halo Upmix instance:  <VST ...> + state + > + trailer                       1024 lines

Measured consequence: both A8 SFX 12-channel masters have channels 3-12 at peak exactly 0
with zero non-zero samples, while the A8 MUSIC masters, which kept the same block, fill all
12. The A6 SFX masters on disk prove the upmix used to work.

This is a RESTORATION, not a synthesis. The block is copied verbatim from the matching A6
project -- the same chain, in the same order, as one contiguous span -- which is the exact
inverse of the deletion that caused the regression. Post-condition, verified per file: the
patched A8 SFX project is line-for-line identical to its A6 counterpart except for the three
render-config lines the A8 pass legitimately changed (RENDER_FILE, RENDER_PATTERN,
RENDER_RANGE).

Two details the block restores that "Halo is missing" understates:
  * the INTENSITY 2 instance regains its FXID and trailer, so the chain goes from 3 FXIDs
    back to 5, all unique;
  * the block lands at chain position 4, after INTENSITY 2 and before the final Pro-L 2,
    which is where both the A6 projects and the A8 MUSIC projects have it.

SAFETY CONTRACT
---------------
1.  SNAPSHOT FIRST. Refuses to write unless a snapshot of all 20 targets exists on disk with a
    manifest whose SHA-256 values still match the live files. No snapshot, no write.
    Audio/REAPER/_a8 is UNTRACKED in git (measured: `git ls-files Audio/REAPER/_a8` -> 0
    files), so this snapshot is the only undo path that exists. There is no git fallback.
2.  NEVER TOUCHES A RENDER. This script opens nothing under Audio/Rendered except to read
    sizes and hashes. There is no delete, move, truncate, rename or write path to a render
    anywhere in this file.
3.  NEVER RENDERS. No REAPER launch, no subprocess, no render call. Importing this module has
    no side effects. Rendering is a separate, human-decided step and is left undone.
4.  TARGETS EXACTLY 20 FILES, ALL A8 SFX. The file list is derived from a strict regex and
    asserted to be exactly 20; every path is checked against that regex before any write.
5.  IDEMPOTENT. A target that already carries Halo is reported and skipped, not re-spliced.
6.  REVERSIBLE BY FILE COPY, not by a reverse edit. The exact restore command is printed.

MODES
-----
    python fix_sfx_halo_regression.py verify     read-only diagnosis, no writes of any kind
    python fix_sfx_halo_regression.py snapshot   copy the 20 .rpp + manifest; hash renders
    python fix_sfx_halo_regression.py apply      splice the block in (requires the snapshot)
    python fix_sfx_halo_regression.py restore    copy the snapshot back over the 20 .rpp
    python fix_sfx_halo_regression.py status     one-line state of all 20

NOT DONE HERE, ON PURPOSE
-------------------------
No render. The 20 SFX projects must be re-rendered before the audio changes, and the
per-render cost is genuinely UNVERIFIED: one measured render in this project took 7,970 s,
while _staging/build/reaper_batch_render.log records 12 renders at "0.1 min" each. Settle it
with one timed trial render before committing to a 20-render batch. That is a human decision,
not a script decision.
"""

import argparse
import difflib
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime

# --------------------------------------------------------------------------------------
# Paths and constants
# --------------------------------------------------------------------------------------

ROOT = r'E:\GNight'
A6_DIR = os.path.join(ROOT, 'Audio', 'REAPER', '_a6')
A8_DIR = os.path.join(ROOT, 'Audio', 'REAPER', '_a8')
RENDER_DIR = os.path.join(ROOT, 'Audio', 'Rendered')
RENDER_SUBDIRS = (os.path.join('A8_resplit', 'A8_16bit'), os.path.join('A8_resplit', 'A8_24bit'))
DEFAULT_SNAPSHOT = os.path.join(ROOT, '_staging', 'audio', 'snapshot_prehalo_2026-09-30')

_VARIANTS = ('5_1_16b_6ch|5_1_24b_6ch|8CH_16b_8ch|8CH_24b_8ch|'
             'MASTER_ARCHIVE_12CH_16b_12ch|MASTER_ARCHIVE_12CH_24b_12ch|'
             'MONO_16b_1ch|MONO_24b_1ch|STEREO_16b_2ch|STEREO_24b_2ch')
TARGET_RE = re.compile(r'^A8_SFX_(B1|B2)_(?:%s)\.rpp$' % _VARIANTS)
DONOR_RE = re.compile(r'^A6_SFX_(B1|B2)_(?:%s)\.rpp$' % _VARIANTS)

VST_RE = re.compile(r'^\s*<VST "VST3: ([^"]+)"')
FXID_RE = re.compile(r'^\s*FXID (\{[^}]+\})')
RENDER_KEYS = ('RENDER_FILE', 'RENDER_PATTERN', 'RENDER_RANGE')

# VST_RE captures group(1), i.e. the plugin name WITHOUT the "VST3: " prefix that appears
# inside the quoted <VST "VST3: NAME" ...> line. Every name below must match group(1) exactly,
# or the chain comparisons silently read False.
HALO_MARKER = 'NUGEN Halo Upmix (NUGEN Audio)'
EXPECTED_CHAIN = [
    'Gullfoss Master (Soundtheory)',
    'Pro-L 2 (FabFilter)',
    'INTENSITY 2 (Zynaptiq) (16ch)',
    HALO_MARKER,
    'Pro-L 2 (FabFilter)',
]

# Measured across all 60 .rpp on disk: after EOL normalisation there is exactly ONE distinct
# Halo instance block, SHA-256 below, present in all 40 projects that have it. The block is a
# verbatim copy, so the fix is a copy rather than a re-derivation.
HALO_BLOCK_SHA256 = '2ff411ceb58e7e514d64966464e5cadbba1bfc809fcb959fa657ad766fb19eb9'
HALO_BLOCK_LINES = 1024
DELETED_SPAN_LINES = 1029
EXPECTED_DELTA = 139402          # bytes, same for all 20 (LF targets)


# --------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------

def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(chunk), b''):
            h.update(block)
    return h.hexdigest()


def sha256_text(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def read_lines(path):
    """Read a .rpp as lines with CRLF normalised to LF. Never writes."""
    with open(path, 'rb') as f:
        return f.read().decode('utf-8', 'replace').replace('\r\n', '\n').split('\n')


def file_eol(path):
    with open(path, 'rb') as f:
        b = f.read(65536)
    crlf, lf = b.count(b'\r\n'), b.count(b'\n')
    if crlf and crlf == lf:
        return '\r\n'
    return '\n'


def chain_of(lines):
    return [m.group(1) for m in (VST_RE.match(l) for l in lines) if m]


def fxids_of(lines):
    out, owner = [], None
    for l in lines:
        v = VST_RE.match(l)
        if v:
            owner = v.group(1)
        m = FXID_RE.match(l)
        if m:
            out.append((m.group(1), owner))
    return out


def last_vst_index(lines):
    return max(i for i, l in enumerate(lines) if VST_RE.match(l))


def close_of(lines, vst_index):
    for j in range(vst_index + 1, len(lines)):
        if lines[j] == '      >':
            return j
    raise ValueError('no closing ">" for the <VST> at line %d' % (vst_index + 1))


def intensity_index(lines):
    for i, l in enumerate(lines):
        if VST_RE.match(l) and 'INTENSITY 2' in l:
            return i
    raise ValueError('INTENSITY 2 not found in the FX chain')


def halo_span(lines):
    """(start, end) inclusive line indices of the Halo instance: its BYPASS line through WAK."""
    for i, l in enumerate(lines):
        if VST_RE.match(l) and HALO_MARKER in l:
            start = i - 1
            if lines[start].strip() != 'BYPASS 0 0 0':
                raise ValueError('Halo at line %d is not preceded by "BYPASS 0 0 0"' % (i + 1))
            end = next(j for j in range(i + 1, len(lines)) if lines[j].strip() == 'WAK 0 0')
            return start, end
    return None


def targets():
    names = [n for n in sorted(os.listdir(A8_DIR)) if TARGET_RE.match(n)]
    if len(names) != 20:
        raise SystemExit('ABORT: expected exactly 20 A8 SFX projects in %s, found %d'
                         % (A8_DIR, len(names)))
    return names


def target_path(name):
    if not TARGET_RE.match(name):
        raise SystemExit('ABORT: %s is not an A8 SFX target; refusing to touch it' % name)
    return os.path.join(A8_DIR, name)


def donor_name(name):
    d = 'A6_' + name[3:]
    if not DONOR_RE.match(d):
        raise SystemExit('ABORT: no A6 donor maps to %s' % name)
    return d


def donor_span(a6_lines):
    """The exact deleted span: from just after INTENSITY 2 closes, up to the last <VST>."""
    return a6_lines[close_of(a6_lines, intensity_index(a6_lines)) + 1:last_vst_index(a6_lines)]


def patch_target(a8_lines, span):
    at = close_of(a8_lines, intensity_index(a8_lines)) + 1
    return a8_lines[:at] + span + a8_lines[at:]


def render_files():
    out = []
    for sub in RENDER_SUBDIRS:
        d = os.path.join(RENDER_DIR, sub)
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith('.wav'):
                    out.append(os.path.join(d, f))
    return out


def render_summary():
    rows = []
    for sub in RENDER_SUBDIRS:
        d = os.path.join(RENDER_DIR, sub)
        if not os.path.isdir(d):
            continue
        fs = [f for f in sorted(os.listdir(d)) if f.lower().endswith('.wav')]
        rows.append((sub, len(fs), sum(os.path.getsize(os.path.join(d, f)) for f in fs)))
    return rows


# --------------------------------------------------------------------------------------
# verify -- read-only
# --------------------------------------------------------------------------------------

def cmd_verify(args):
    print('=' * 104)
    print('VERIFY   %s   (read-only; this mode writes nothing)' % datetime.now().isoformat(timespec='seconds'))
    print('=' * 104)

    names = targets()
    for n in names:
        for p in (target_path(n), os.path.join(A6_DIR, donor_name(n))):
            if not os.path.isfile(p):
                raise SystemExit('ABORT: missing %s' % p)
    print('\n[1] 20 targets in %s and 20 donors in %s are all present.' % (A8_DIR, A6_DIR))

    print('\n[2] the regression, restated from the files themselves')
    print('    %-6s %8s %7s %7s   %s' % ('set', 'projects', 'w/ Halo', 'w/o', 'chain length'))
    for tag, d in (('A6', A6_DIR), ('A8', A8_DIR)):
        for grp, sel in (('SFX', lambda n: n.startswith((tag + '_SFX'))),
                         ('MUSIC', lambda n: n.startswith((tag + '_MUSIC')))):
            rows = []
            for n in sorted(os.listdir(d)):
                if n.endswith('.rpp') and sel(n):
                    rows.append((n, chain_of(read_lines(os.path.join(d, n)))))
            nh = sum(1 for _, ch in rows if HALO_MARKER in ch)
            print('    %-6s %8d %7d %7d   %s' % (
                '%s %s' % (tag, grp), len(rows), nh, len(rows) - nh,
                sorted(set(len(ch) for _, ch in rows))))

    print('\n[3] the Halo block is one verbatim copy across all 60 projects (EOL-normalised)')
    shas = {}
    for d in (A6_DIR, A8_DIR):
        for n in sorted(os.listdir(d)):
            if not n.endswith('.rpp'):
                continue
            L = read_lines(os.path.join(d, n))
            sp = halo_span(L)
            if sp:
                shas.setdefault(sha256_text('\n'.join(L[sp[0]:sp[1] + 1])), []).append(n)
    for s, v in sorted(shas.items()):
        print('    sha256 %s...  in %2d projects' % (s[:40], len(v)))
    print('    distinct blocks: %d   expected 1' % len(shas))
    if len(shas) != 1 or HALO_BLOCK_SHA256 not in shas:
        raise SystemExit('ABORT: the Halo block is not the single known-good block; refusing to continue')

    print('\n[4] what each target is missing')
    print('    %-46s %6s %6s %8s %10s' % ('project', 'chain', 'fxids', 'span ln', 'span chars'))
    tot_chars = 0
    for n in names:
        a8 = read_lines(target_path(n))
        span = donor_span(read_lines(os.path.join(A6_DIR, donor_name(n))))
        c = len('\n'.join(span))
        tot_chars += c
        print('    %-46s %6d %6d %8d %10d' % (n, len(chain_of(a8)), len(fxids_of(a8)), len(span), c))
    print('    %-46s %6s %6s %8s %10d' % ('TOTAL', '', '', '', tot_chars))

    print('\n[5] predicted before / after (no write)')
    print('    %-46s %9s %9s %9s' % ('project', 'before', 'after', 'delta'))
    tb = ta = 0
    for n in names:
        p = target_path(n)
        new = patch_target(read_lines(p), donor_span(read_lines(os.path.join(A6_DIR, donor_name(n)))))
        b, a = os.path.getsize(p), len('\n'.join(new).encode('utf-8'))
        tb += b
        ta += a
        print('    %-46s %9d %9d %9d' % (n, b, a, a - b))
    print('    %-46s %9d %9d %9d' % ('TOTAL', tb, ta, ta - tb))

    print('\n[6] renders at risk -- sizes only in this mode, nothing is opened for writing')
    grand = 0
    for sub, n, s in render_summary():
        print('    %-26s %2d files %14d B  (%.2f GiB)' % (sub, n, s, s / 1073741824))
        grand += s
    print('    TOTAL %d files, %.2f GiB.' % (sum(r[1] for r in render_summary()), grand / 1073741824))
    print('    RENDER_FILE points at these same directories, so a re-render OVERWRITES IN PLACE.')
    print('    Snapshot them before re-rendering. This script will not, by default, and never deletes one.')

    print('\n[7] snapshot state')
    rdir = os.path.join(args.snapshot, 'rpp')
    if os.path.isdir(rdir):
        got = [n for n in names if os.path.isfile(os.path.join(rdir, n))]
        print('    %d/20 present at %s' % (len(got), rdir))
    else:
        print('    ABSENT at %s  --  run "snapshot" before "apply"' % rdir)


# --------------------------------------------------------------------------------------
# snapshot
# --------------------------------------------------------------------------------------

def cmd_snapshot(args):
    snap = args.snapshot
    rdir = os.path.join(snap, 'rpp')
    os.makedirs(rdir, exist_ok=True)

    print('=' * 104)
    print('SNAPSHOT   %s' % datetime.now().isoformat(timespec='seconds'))
    print('  destination: %s' % snap)
    print('=' * 104)

    print('\n[1] copying the 20 target .rpp (byte-for-byte)')
    for n in targets():
        src, dst = target_path(n), os.path.join(rdir, n)
        shutil.copy2(src, dst)
        print('    %-46s %8d B' % (n, os.path.getsize(dst)))

    print('\n[2] manifest: SHA-256 of each copy, checked against the live original')
    rows = []
    for n in targets():
        live = sha256_file(target_path(n))
        snap_hash = sha256_file(os.path.join(rdir, n))
        if live != snap_hash:
            raise SystemExit('ABORT: snapshot hash mismatch on %s (%s vs %s)'
                             % (n, live[:16], snap_hash[:16]))
        rows.append((n, live, os.path.getsize(os.path.join(rdir, n))))
    man = os.path.join(snap, 'MANIFEST_sha256.txt')
    with open(man, 'w', encoding='utf-8') as f:
        f.write('# A8 SFX .rpp, state before Halo restoration\n')
        f.write('# taken %s\n' % datetime.now().isoformat(timespec='seconds'))
        f.write('# format: <sha256>  <bytes>  <name>\n')
        for n, s, b in rows:
            f.write('%s  %d  %s\n' % (s, b, n))
    print('    wrote %s' % man)

    print('\n[3] renders at risk: sizes%s' % (' + SHA-256' % () if args.hash_renders else ' only'))
    rman = os.path.join(snap, 'MANIFEST_renders_sha256.txt')
    grand = cnt = 0
    with open(rman, 'w', encoding='utf-8') as f:
        f.write('# renders at risk from an in-place re-render, %s\n' % datetime.now().isoformat(timespec='seconds'))
        f.write('# format: <sha256 or SKIPPED>  <bytes>  <path>\n')
        for p in render_files():
            size = os.path.getsize(p)
            h = sha256_file(p) if args.hash_renders else 'SKIPPED'
            f.write('%s  %d  %s\n' % (h, size, p))
            grand += size
            cnt += 1
            print('    %s  %14d B  %s' % (h[:16], size, os.path.relpath(p, ROOT)))
    print('    wrote %s' % rman)
    print('    %d files, %.2f GiB. This script never deletes, moves or writes a render.' % (cnt, grand / 1073741824))
    if not args.hash_renders:
        print('    NOTE: hashes skipped. Re-run with hashes before any re-render.')

    print('\n[4] git: is there a second undo path?')
    print('    `git ls-files Audio/REAPER/_a8` returns 0 files -- _a8 is UNTRACKED.')
    print('    So this snapshot is the ONLY undo path. Do not delete it.')

    print('\n[done] next: python %s apply' % os.path.basename(__file__))


# --------------------------------------------------------------------------------------
# apply
# --------------------------------------------------------------------------------------

def cmd_apply(args):
    snap = args.snapshot
    rdir = os.path.join(snap, 'rpp')
    man = os.path.join(snap, 'MANIFEST_sha256.txt')

    print('=' * 104)
    print('APPLY   %s' % datetime.now().isoformat(timespec='seconds'))
    print('=' * 104)

    # --- [0] snapshot gate -------------------------------------------------------------
    print('\n[0] SNAPSHOT GATE -- no snapshot, no write')
    if not os.path.isdir(rdir):
        raise SystemExit('ABORT: no snapshot at %s\n'
                         '        Run:  python %s snapshot\n'
                         '        NOTHING HAS BEEN WRITTEN.' % (rdir, os.path.basename(__file__)))
    if not os.path.isfile(man):
        raise SystemExit('ABORT: no manifest at %s. Run "snapshot" first. NOTHING WRITTEN.' % man)

    manifest = {}
    with open(man, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) == 3:
                manifest[parts[2]] = (parts[0], int(parts[1]))
    if len(manifest) != 20:
        raise SystemExit('ABORT: manifest lists %d files, expected 20. NOTHING WRITTEN.' % len(manifest))

    for n in targets():
        if n not in manifest:
            raise SystemExit('ABORT: %s absent from the manifest. NOTHING WRITTEN.' % n)
        live = sha256_file(target_path(n))
        if live != manifest[n][0]:
            raise SystemExit('ABORT: %s changed since the snapshot (live %s..., manifest %s...).\n'
                             '        Someone edited it, or the snapshot is stale.\n'
                             '        NOTHING HAS BEEN WRITTEN.'
                             % (n, live[:16], manifest[n][0][:16]))
    print('    snapshot     : %s' % snap)
    print('    manifest     : %d files' % len(manifest))
    print('    live files   : all 20 still match the manifest -- clear to proceed')

    # --- [1] splice --------------------------------------------------------------------
    print('\n[1] splicing the deleted span back in')
    print('    %-46s %9s %9s %9s  %s' % ('project', 'before', 'after', 'delta', 'state'))
    results, tb, ta = [], 0, 0
    for n in targets():
        p = target_path(n)
        before = os.path.getsize(p)
        a8 = read_lines(p)
        if HALO_MARKER in chain_of(a8):
            print('    %-46s %9d %9s %9s  already patched, skipped' % (n, before, '-', '-'))
            results.append((n, before, before, 0, 'skipped'))
            continue
        span = donor_span(read_lines(os.path.join(A6_DIR, donor_name(n))))
        if sum(1 for l in span if HALO_MARKER in l) != 1:
            raise SystemExit('ABORT: donor span for %s does not hold exactly one Halo instance' % n)
        new = patch_target(a8, span)
        data = '\n'.join(new).encode('utf-8')
        if file_eol(p) == '\r\n':
            data = data.replace(b'\n', b'\r\n')
        tmp = p + '.halofix.tmp'
        with open(tmp, 'wb') as f:
            f.write(data)
        os.replace(tmp, p)
        after = os.path.getsize(p)
        results.append((n, before, after, after - before, 'spliced'))
        tb += before
        ta += after
        print('    %-46s %9d %9d %9d  spliced' % (n, before, after, after - before))
    print('    %-46s %9d %9d %9d  (%d spliced)' % ('TOTAL', tb, ta, ta - tb,
                                                    sum(1 for r in results if r[4] == 'spliced')))

    # --- [2] verify the insert ---------------------------------------------------------
    print('\n[2] VERIFY -- re-reading every file from disk')
    print('    %-46s %7s %6s %5s %5s  %s' % ('project', 'bytes', 'lines', 'halo', 'fxid', 'result'))
    ok = True
    for n, before, after, delta, how in results:
        p = target_path(n)
        L = read_lines(p)
        ch = chain_of(L)
        ids = fxids_of(L)
        sp = halo_span(L)
        checks = [
            ('Halo present', HALO_MARKER in ch),
            ('chain == EXPECTED_CHAIN', ch == EXPECTED_CHAIN),
            ('Halo at index 3', HALO_MARKER in ch and ch.index(HALO_MARKER) == 3),
            ('Halo block is %d lines' % HALO_BLOCK_LINES,
             sp is not None and sp[1] - sp[0] + 1 == HALO_BLOCK_LINES),
            ('Halo block sha256 matches',
             sp is not None and sha256_text('\n'.join(L[sp[0]:sp[1] + 1])) == HALO_BLOCK_SHA256),
            ('size delta == %d B' % EXPECTED_DELTA, os.path.getsize(p) - before == EXPECTED_DELTA),
            ('5 FXIDs', len(ids) == 5),
            ('all FXIDs unique', len({g for g, _ in ids}) == len(ids)),
            ('NCHAN still 12', any('NCHAN 12' in l for l in L)),
        ]
        bad = [k for k, v in checks if not v]
        ok &= not bad
        print('    %-46s %7d %6d %5s %5d  %s' % (
            n, os.path.getsize(p), len(L),
            (sp[1] - sp[0] + 1) if sp else 0, len(ids),
            'OK' if not bad else 'FAIL: ' + '; '.join(bad)))

    # --- [3] cross-check against the donor --------------------------------------------
    print('\n[3] cross-check: each patched file vs its A6 donor, excluding the 3 render lines')
    for n, before, after, delta, how in results:
        if how == 'skipped':
            continue
        a6 = read_lines(os.path.join(A6_DIR, donor_name(n)))
        a8 = read_lines(target_path(n))
        ops = [o for o in difflib.SequenceMatcher(None, a6, a8, autojunk=False).get_opcodes() if o[0] != 'equal']
        nonrender = [(k + 1, a6[k].strip()[:70]) for o in ops for k in range(o[1], o[2])
                     if not a6[k].strip().startswith(RENDER_KEYS)]
        if nonrender:
            ok = False
            print('    %-46s NON-RENDER DIFFS: %d' % (n, len(nonrender)))
            for ln, t in nonrender[:4]:
                print('        A6:%d %s' % (ln, t))
        else:
            print('    %-46s %d render-config lines only -- identical otherwise' % (n, len(ops)))

    if not ok:
        print('\n    *** VERIFICATION FAILED. Undo with:')
        print('        python %s restore' % os.path.basename(__file__))
        raise SystemExit(1)

    # --- [4] renders untouched ---------------------------------------------------------
    print('\n[4] renders: untouched')
    rows, grand = render_summary(), 0
    for sub, n, s in rows:
        print('    %-26s %2d files %14d B' % (sub, n, s))
        grand += s
    print('    %d files, %.2f GiB, none of them opened for writing by this script.'
          % (sum(r[1] for r in rows), grand / 1073741824))
    print('    files written by this run: 20 under %s, 0 anywhere else.' % A8_DIR)

    print('\n' + '=' * 104)
    print('DONE. %d of 20 projects patched. NO RENDER WAS RUN.'
          % sum(1 for r in results if r[4] == 'spliced'))
    print('=' * 104)
    print('\nUNDO -- exact command:')
    print('    python %s restore' % os.path.basename(__file__))
    print('  (copies %s\\rpp\\*.rpp back over %s\\*.rpp)' % (snap, A8_DIR))
    print('\nTHE AUDIO HAS NOT CHANGED YET. The .rpp files now match the working A6 chain,')
    print('but the WAV files on disk are still the broken A8 renders. Remaining, by hand:')
    print('  1. Snapshot Audio\\Rendered\\A8_resplit (5.29 GiB). A re-render overwrites in place.')
    print('  2. Time ONE trial render to settle the per-render cost before committing to 20.')
    print('  3. Re-render the 20 SFX projects. The 8ch file is the engine-consumable one and')
    print('     it is affected: channels 3-8 are at digital silence today.')


# --------------------------------------------------------------------------------------
# restore
# --------------------------------------------------------------------------------------

def cmd_restore(args):
    rdir = os.path.join(args.snapshot, 'rpp')
    print('=' * 104)
    print('RESTORE   %s' % datetime.now().isoformat(timespec='seconds'))
    print('  from %s' % rdir)
    print('  to   %s' % A8_DIR)
    print('=' * 104)
    if not os.path.isdir(rdir):
        raise SystemExit('ABORT: no snapshot at %s' % rdir)
    names = targets()
    missing = [n for n in names if not os.path.isfile(os.path.join(rdir, n))]
    if missing:
        raise SystemExit('ABORT: snapshot incomplete, %d of 20 missing (e.g. %s). NOTHING WRITTEN.'
                         % (len(missing), missing[0]))
    print('    snapshot complete, 20/20')
    for n in names:
        shutil.copy2(os.path.join(rdir, n), target_path(n))
    print('    20 files restored. Live state == pre-fix state.')
    print('    The snapshot is still in place; run "snapshot" again to re-arm before a new apply.')


# --------------------------------------------------------------------------------------
# status
# --------------------------------------------------------------------------------------

def cmd_status(args):
    names = targets()
    print('%-46s %10s %6s %5s %5s  %s' % ('project', 'bytes', 'chain', 'halo', 'fxid', 'eol'))
    patched = 0
    for n in names:
        p = target_path(n)
        L = read_lines(p)
        h = HALO_MARKER in chain_of(L)
        patched += h
        print('%-46s %10d %6d %5s %5d  %s' % (
            n, os.path.getsize(p), len(chain_of(L)), 'yes' if h else 'NO',
            len(fxids_of(L)), 'CRLF' if file_eol(p) == '\r\n' else 'LF'))
    print('\npatched %d/20   unpatched %d/20' % (patched, 20 - patched))
    rdir = os.path.join(args.snapshot, 'rpp')
    if os.path.isdir(rdir):
        print('snapshot %d/20 at %s' % (sum(1 for n in names if os.path.isfile(os.path.join(rdir, n))), rdir))
    else:
        print('snapshot ABSENT at %s -- run "snapshot" before "apply"' % rdir)


# --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description='Restore the NUGEN Halo Upmix instance to the 20 A8 SFX REAPER projects.')
    ap.add_argument('mode', choices=['verify', 'snapshot', 'apply', 'restore', 'status'])
    ap.add_argument('--snapshot', default=DEFAULT_SNAPSHOT, help='snapshot directory (default: %(default)s)')
    ap.add_argument('--no-hash-renders', dest='hash_renders', action='store_false', default=True,
                    help='in "snapshot", record render sizes only; skip the 5.29 GiB of hashing')
    args = ap.parse_args()
    handlers = {'verify': cmd_verify, 'snapshot': cmd_snapshot, 'apply': cmd_apply,
                'restore': cmd_restore, 'status': cmd_status}
    try:
        handlers[args.mode](args)
    except SystemExit:
        raise
    except Exception as exc:
        print('\n*** FAILED: %s: %s' % (type(exc).__name__, exc), file=sys.stderr)
        raise SystemExit(2)


if __name__ == '__main__':
    main()
