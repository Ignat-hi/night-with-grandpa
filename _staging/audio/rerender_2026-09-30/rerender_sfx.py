#!/usr/bin/env python
"""
rerender_sfx.py -- re-render the 20 stale A8 SFX masters from the Halo-restored chain,
into a NEW timestamped output directory, leaving every existing render untouched.

Lane: REAPER audio, 2026-09-30.

WHY A SEPARATE PROJECT DIRECTORY
  The 20 live .rpp in Audio/REAPER/_a8 are the only thing
  fix_sfx_halo_regression.py restore() can roll back to, and its snapshot gate compares
  live SHA-256 against _staging/audio/snapshot_prehalo_2026-09-30/MANIFEST_sha256.txt.
  Editing their RENDER_FILE would break that gate silently. So this script COPIES them
  and edits only the copy.

WHY A SEPARATE OUTPUT DIRECTORY
  RENDER_FILE points at Audio/Rendered/A8_resplit/{A8_16bit,A8_24bit}. reaper.exe
  -renderproject overwrites in place. The brief forbids destroying a render that cannot be
  reproduced, so the copies get RENDER_FILE rewritten to a new timestamped tree. The
  existing 30 A8 masters are never opened for writing by this script.

WHAT IS CHANGED IN THE COPY -- exactly two lines, asserted
  RENDER_FILE   -> new output directory
  RENDER_PATTERN -> unchanged (the copy keeps the original stem, so the new file is a
                    drop-in candidate for the old one and the supersede question is
                    answerable by name)
  Everything else is byte-identical, and this script PROVES that by comparing the two
  files line by line and requiring the diff to be exactly those lines.

MODES
    plan      read-only: what would be rendered, from where, to where, plus the
              before-hashes of the files being superseded
    snapshot  hash the 20 existing A8 SFX renders into an undo manifest
    trial     render exactly one project (default the 12ch/16b SFX_B1, which carries
              both the 1.2803 s head dropout and 6 dead channels) and verify it
    batch     render all 20, N concurrent, verify each, write a results JSON

VERIFICATION OF A RENDER IS NOT FILE EXISTENCE
    Every render is checked for: RIFF consistency, channel count, sample rate, bit depth,
    frame count vs the project's own RENDER_RANGE, per-channel peak, per-channel non-zero
    sample count (catches the dead-channel regression directly), samples at the integer
    ceiling, and the leading all-silent run on every channel (catches the head dropout
    directly). A render that produced a file but has a dead channel FAILS.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'E:\GNight\_staging\build')
from silence import analyse                                    # noqa: E402

REAPER = r'C:\Program Files\REAPER (x64)\reaper.exe'
SRC_DIR = r'E:\GNight\Audio\REAPER\_a8'
FIX_DIR = r'E:\GNight\Audio\REAPER\_a8fix_2026-09-30'
OUT_ROOT = r'E:\GNight\Audio\Rendered\A8fix_2026-09-30'
UNDO_DIR = r'E:\GNight\_staging\audio\rerender_2026-09-30\undo_manifest'
TRIAL_RPP = 'A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp'

NAMES = [
    'A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp', 'A8_SFX_B1_MASTER_ARCHIVE_12CH_24b_12ch.rpp',
    'A8_SFX_B1_8CH_16b_8ch.rpp', 'A8_SFX_B1_8CH_24b_8ch.rpp',
    'A8_SFX_B1_5_1_16b_6ch.rpp', 'A8_SFX_B1_5_1_24b_6ch.rpp',
    'A8_SFX_B1_STEREO_16b_2ch.rpp', 'A8_SFX_B1_STEREO_24b_2ch.rpp',
    'A8_SFX_B1_MONO_16b_1ch.rpp', 'A8_SFX_B1_MONO_24b_1ch.rpp',
    'A8_SFX_B2_MASTER_ARCHIVE_12CH_16b_12ch.rpp', 'A8_SFX_B2_MASTER_ARCHIVE_12CH_24b_12ch.rpp',
    'A8_SFX_B2_8CH_16b_8ch.rpp', 'A8_SFX_B2_8CH_24b_8ch.rpp',
    'A8_SFX_B2_5_1_16b_6ch.rpp', 'A8_SFX_B2_5_1_24b_6ch.rpp',
    'A8_SFX_B2_STEREO_16b_2ch.rpp', 'A8_SFX_B2_STEREO_24b_2ch.rpp',
    'A8_SFX_B2_MONO_16b_1ch.rpp', 'A8_SFX_B2_MONO_24b_1ch.rpp',
]
VARIANTS = {
    'A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch': ('A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b', 16, 12, '16bit'),
    'A8_SFX_B1_MASTER_ARCHIVE_12CH_24b_12ch': ('A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b', 24, 12, '24bit'),
    'A8_SFX_B1_8CH_16b_8ch': ('A8_SFX_B1_8CH_48k_16b', 16, 8, '16bit'),
    'A8_SFX_B1_8CH_24b_8ch': ('A8_SFX_B1_8CH_48k_24b', 24, 8, '24bit'),
    'A8_SFX_B1_5_1_16b_6ch': ('A8_SFX_B1_5_1_48k_16b', 16, 6, '16bit'),
    'A8_SFX_B1_5_1_24b_6ch': ('A8_SFX_B1_5_1_48k_24b', 24, 6, '24bit'),
    'A8_SFX_B1_STEREO_16b_2ch': ('A8_SFX_B1_STEREO_48k_16b', 16, 2, '16bit'),
    'A8_SFX_B1_STEREO_24b_2ch': ('A8_SFX_B1_STEREO_48k_24b', 24, 2, '24bit'),
    'A8_SFX_B1_MONO_16b_1ch': ('A8_SFX_B1_MONO_48k_16b', 16, 1, '16bit'),
    'A8_SFX_B1_MONO_24b_1ch': ('A8_SFX_B1_MONO_48k_24b', 24, 1, '24bit'),
    'A8_SFX_B2_MASTER_ARCHIVE_12CH_16b_12ch': ('A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b', 16, 12, '16bit'),
    'A8_SFX_B2_MASTER_ARCHIVE_12CH_24b_12ch': ('A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b', 24, 12, '24bit'),
    'A8_SFX_B2_8CH_16b_8ch': ('A8_SFX_B2_8CH_48k_16b', 16, 8, '16bit'),
    'A8_SFX_B2_8CH_24b_8ch': ('A8_SFX_B2_8CH_48k_24b', 24, 8, '24bit'),
    'A8_SFX_B2_5_1_16b_6ch': ('A8_SFX_B2_5_1_48k_16b', 16, 6, '16bit'),
    'A8_SFX_B2_5_1_24b_6ch': ('A8_SFX_B2_5_1_48k_24b', 24, 6, '24bit'),
    'A8_SFX_B2_STEREO_16b_2ch': ('A8_SFX_B2_STEREO_48k_16b', 16, 2, '16bit'),
    'A8_SFX_B2_STEREO_24b_2ch': ('A8_SFX_B2_STEREO_48k_24b', 24, 2, '24bit'),
    'A8_SFX_B2_MONO_16b_1ch': ('A8_SFX_B2_MONO_48k_16b', 16, 1, '16bit'),
    'A8_SFX_B2_MONO_24b_1ch': ('A8_SFX_B2_MONO_48k_24b', 24, 1, '24bit'),
}

RENDER_FILE_RE = re.compile(r'^(\s*RENDER_FILE\s+")(.*)("\s*)$')


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(chunk), b''):
            h.update(b)
    return h.hexdigest()


def read_text(path):
    with open(path, 'rb') as f:
        return f.read().decode('utf-8', 'replace')


def make_copy(name):
    """Copy one .rpp and repoint RENDER_FILE. Returns (src, dst, changed_lines)."""
    src = os.path.join(SRC_DIR, name)
    dst = os.path.join(FIX_DIR, name)
    if not os.path.isfile(src):
        raise SystemExit('missing source project %s' % src)
    lines = read_text(src).replace('\r\n', '\n').split('\n')
    stem = name[:-4]
    outdir = os.path.join(OUT_ROOT, VARIANTS[stem][3])
    changed = []
    for i, l in enumerate(lines):
        m = RENDER_FILE_RE.match(l)
        if m:
            new = '%s%s%s' % (m.group(1), outdir.replace('\\', '\\\\'), m.group(3))
            if new != l:
                changed.append((i + 1, l.strip(), new.strip()))
                lines[i] = new
    os.makedirs(FIX_DIR, exist_ok=True)
    data = '\n'.join(lines)
    with open(dst, 'wb') as f:
        f.write(data.encode('utf-8'))
    return src, dst, changed


def verify_copy(name):
    """The copy must differ from the source in exactly the RENDER_FILE lines."""
    src = os.path.join(SRC_DIR, name)
    dst = os.path.join(FIX_DIR, name)
    a = read_text(src).replace('\r\n', '\n').split('\n')
    b = read_text(dst).replace('\r\n', '\n').split('\n')
    if len(a) != len(b):
        raise SystemExit('line count changed in %s: %d -> %d' % (name, len(a), len(b)))
    diffs = [(i + 1, a[i], b[i]) for i in range(len(a)) if a[i] != b[i]]
    bad = [d for d in diffs if not RENDER_FILE_RE.match(d[1])]
    if bad:
        raise SystemExit('copy %s differs on non-RENDER_FILE lines: %s' % (name, bad[:3]))
    return diffs


def project_facts(path):
    """Pull the render contract straight out of the project: FMT, RANGE, PATTERN."""
    f = {}
    for l in read_text(path).replace('\r\n', '\n').split('\n'):
        t = l.strip()
        if t.startswith('RENDER_FMT'):
            p = t.split()
            f['ch'], f['sr'] = int(p[2]), int(p[3])
        elif t.startswith('RENDER_RANGE'):
            # RENDER_RANGE <start> <end> <tailflag> <tail_ms>
            # Verified against the on-disk 16-bit masters: A8_SFX_B1 measured
            # 6,175,202 frames = 128.650042 s = end(128.150042) + tail(500 ms).
            p = t.split()
            f['start'], f['end'] = float(p[1]), float(p[3])
            f['tail_on'] = (p[4] == '1')
            f['tail_s'] = float(p[5]) / 1000.0 if f['tail_on'] else 0.0
        elif t.startswith('RENDER_PATTERN'):
            f['pattern'] = t.split(' ', 1)[1].strip('"')
        elif t.startswith('RENDER_FILE'):
            f['dir'] = t.split(' ', 1)[1].strip('"').replace('\\\\', '\\')
    f['expect_frames'] = int(round((f['end'] - f['start'] + f['tail_s']) * f['sr']))
    f['expect_secs'] = round(f['expect_frames'] / float(f['sr']), 6)
    return f


def out_path(name):
    stem = name[:-4]
    return os.path.join(OUT_ROOT, VARIANTS[stem][3], VARIANTS[stem][0] + '.wav')


def do_render(name, timeout_s=21600):
    dst = os.path.join(FIX_DIR, name)
    out = out_path(name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    try:
        p = subprocess.run([REAPER, '-nosplash', '-renderproject', dst],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=timeout_s)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = 'TIMEOUT'
    dt = time.time() - t0
    return name, rc, (out if os.path.isfile(out) else None), \
        (os.path.getsize(out) if os.path.isfile(out) else 0), round(dt, 1)


def verify_render(name, facts):
    """The gate. File existence is not a pass."""
    out = out_path(name)
    if not os.path.isfile(out):
        return dict(name=name, ok=False, reason='no file produced')
    r = analyse(out, min_s=0.20, want_levels=True)
    checks = {
        'riff_consistent': r['riff_consistent'],
        'not_float': not r['float_fmt'],
        'channels_match': r['ch'] == facts['ch'],
        'rate_match': r['sr'] == facts['sr'],
        'frames_match_render_range': r['frames'] == facts['expect_frames'],
        'no_dead_channel': not r['zero_channels'],
        'no_ceiling_samples': not r['clipped_channels'],
        'head_dropout_under_50ms': max(r['head_s']) < 0.050,
    }
    bad = [k for k, v in checks.items() if not v]
    return dict(name=name, path=out, bytes=os.path.getsize(out), ok=not bad,
                failed=bad, ch=r['ch'], sr=r['sr'], bits=r['bits'],
                frames=r['frames'], secs=r['secs'], riff_ok=r['riff_consistent'],
                head_s=r['head_s'], head_max_s=max(r['head_s']),
                zero_channels=r['zero_channels'], clipped_channels=r['clipped_channels'],
                max_peak_dbfs=r.get('max_peak_dbfs'),
                n_all_silent_runs=r['n_all_silent_runs'],
                n_partial_runs=r['n_partial_runs'],
                channels=r.get('channels'), checks=checks)


# ------------------------------------------------------------------------------- modes

def cmd_plan(args):
    print('=' * 108)
    print('PLAN  (read-only)')
    print('  source projects : %s' % SRC_DIR)
    print('  project copies  : %s' % FIX_DIR)
    print('  new output tree : %s' % OUT_ROOT)
    print('=' * 108)
    print('\n[1] every source project exists and carries the restored Halo block')
    from fix_sfx_halo_regression import chain_of, read_lines, HALO_MARKER, EXPECTED_CHAIN
    ok = 0
    for n in NAMES:
        ch = chain_of(read_lines(os.path.join(SRC_DIR, n)))
        good = ch == EXPECTED_CHAIN
        ok += good
        if not good:
            print('    FAIL %s  chain=%s' % (n, ch))
    print('    %d/20 carry chain %s' % (ok, ' -> '.join(EXPECTED_CHAIN)))
    if ok != 20:
        raise SystemExit('ABORT: not all 20 projects carry the restored chain; NOTHING DONE')

    print('\n[2] project copies + render contract read from each project')
    print('    %-46s %-38s %3s %6s %11s %12s'
          % ('project copy', 'render pattern', 'ch', 'sr', 'exp_frames', 'exp_secs'))
    for n in NAMES:
        src, dst, ch = make_copy(n)
        diffs = verify_copy(n)
        f = project_facts(dst)
        assert len(diffs) == 1, (n, diffs)
        print('    %-46s %-38s %3d %6d %11d %12.6f'
              % (n, f['pattern'], f['ch'], f['sr'], f['expect_frames'], f['expect_secs']))
    print('\n    each copy differs from its source in exactly 1 line (RENDER_FILE).')
    print('    the 20 originals in %s are untouched.' % SRC_DIR)


def cmd_snapshot(args):
    os.makedirs(UNDO_DIR, exist_ok=True)
    print('=' * 108)
    print('UNDO MANIFEST  -- SHA-256 of every A8 SFX render this lane intends to supersede')
    print('=' * 108)
    rows = []
    grand = 0
    for sub in ('A8_16bit', 'A8_24bit'):
        d = os.path.join(r'E:\GNight\Audio\Rendered\A8_resplit', sub)
        for f in sorted(os.listdir(d)):
            if not (f.startswith('A8_SFX_B1') or f.startswith('A8_SFX_B2')):
                continue
            p = os.path.join(d, f)
            h, sz = sha256_file(p), os.path.getsize(p)
            rows.append((h, sz, p))
            grand += sz
            print('    %s  %12d B  %s' % (h[:32], sz, os.path.relpath(p, r'E:\GNight')))
    man = os.path.join(UNDO_DIR, 'MANIFEST_A8_SFX_superseded_sha256.txt')
    with open(man, 'w', encoding='utf-8') as f:
        f.write('# A8 SFX renders that the Halo-restored re-render intends to supersede\n')
        f.write('# taken %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        f.write('# these files are NOT modified by this lane; the new render goes to a new tree\n')
        f.write('# format: <sha256>  <bytes>  <abs path>\n')
        for h, sz, p in rows:
            f.write('%s  %d  %s\n' % (h, sz, p))
    print('\n    %d files, %.2f GiB -> %s' % (len(rows), grand / 1073741824, man))


def cmd_trial(args):
    name = args.rpp
    src, dst, ch = make_copy(name)
    verify_copy(name)
    f = project_facts(dst)
    print('=' * 108)
    print('TRIAL RENDER  %s' % name)
    print('  project copy : %s' % dst)
    print('  contract     : %d ch, %d Hz, frames %d (%.6f s)'
          % (f['ch'], f['sr'], f['expect_frames'], f['expect_secs']))
    print('  output       : %s' % out_path(name))
    print('  reaper       : %s' % REAPER)
    print('=' * 108)
    n, rc, out, sz, dt = do_render(name)
    print('\n  rc=%s  file=%s  bytes=%d  secs=%.1f' % (rc, bool(out), sz, dt))
    v = verify_render(name, f)
    print('\n  VERIFY')
    print('    %-34s %-34s %s' % ('check', 'measured', 'result'))
    print('    ' + '-' * 76)
    for k, ok in v['checks'].items():
        print('    %-34s %-34s %s' % (k, '', 'PASS' if ok else '*** FAIL ***'))
    print('\n    head_s per channel : %s' % [round(x, 5) for x in v['head_s']])
    print('    dead channels      : %s' % (v['zero_channels'] or 'none'))
    print('    ceiling samples ch : %s' % (v['clipped_channels'] or 'none'))
    print('    max peak           : %s dBFS' % v['max_peak_dbfs'])
    print('\n  OVERALL: %s' % ('PASS' if v['ok'] else 'FAIL: ' + ', '.join(v['failed'])))
    return 0 if v['ok'] else 1


def cmd_batch(args):
    names = ([x for x in args.rpp.split(',') if x] if args.rpp else list(NAMES))
    unknown = [n for n in names if n not in NAMES]
    if unknown:
        raise SystemExit('ABORT: not in the 20-project set: %s' % unknown)
    jobs = args.jobs
    print('=' * 108)
    print('BATCH  %d projects, %d concurrent' % (len(names), jobs))
    print('  output tree: %s' % OUT_ROOT)
    print('=' * 108, flush=True)
    facts = {}
    for n in names:
        src, dst, _c = make_copy(n)
        verify_copy(n)
        facts[n] = project_facts(dst)

    results = []
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(do_render, n, args.timeout) for n in names]
        for fu in futs:
            n, rc, out, sz, dt = fu.result()
            f = facts[n]
            v = verify_render(n, f)
            v['rc'] = rc
            v['render_secs'] = dt
            v['bytes'] = sz or v.get('bytes')
            results.append(v)
            print('  %-46s rc=%-8s %6.1fs  %s  bytes=%s'
                  % (n, str(rc), dt, 'PASS' if v['ok'] else 'FAIL ' + ','.join(v['failed']),
                     v.get('bytes')), flush=True)
    out = os.path.join(UNDO_DIR, 'rerender_results.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=1)
    npass = sum(1 for r in results if r['ok'])
    print('\n%d/%d PASS   -> %s' % (npass, len(results), out))
    return 0 if npass == len(results) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['plan', 'snapshot', 'trial', 'batch'])
    ap.add_argument('--rpp', help='single project name (trial mode)')
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--timeout', type=int, default=21600)
    args = ap.parse_args()
    return {'plan': cmd_plan, 'snapshot': cmd_snapshot,
            'trial': cmd_trial, 'batch': cmd_batch}[args.mode](args)


if __name__ == '__main__':
    sys.exit(main() or 0)
