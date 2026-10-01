#!/usr/bin/env python
"""
verify_final.py -- the authoritative verification pass for the Halo-restored SFX re-render.

Lane: REAPER audio, 2026-09-30.

WHY THIS EXISTS SEPARATELY FROM rerender_sfx.py's inline gate
  The first gate demanded ZERO samples at the integer ceiling. That is wrong for this
  project and it failed two correct renders. Measured, on the A6 REFERENCE masters (which
  carry the working Halo chain and are known-good):

      A6 SFX_B1 12ch 24-bit : 11,658 samples at |v| >= full-scale - 1
      NEW    SFX_B1 12ch 24-bit : 11,653

  Gullfoss Master is a brickwall limiter. Sitting on the ceiling for 0.08% of frames is
  what the intended chain does. The correct criterion is therefore not "zero ceiling
  samples" but "reproduces the known-good A6 reference". This file encodes that.

WHAT IS CHECKED, PER RENDER
  container   RIFF size self-consistent, integer (not float) PCM, channel count, sample
              rate, bit depth, frame count == the project's own RENDER_RANGE contract
  integrity   no channel is bit-exact digital silence for the whole file
  dropout     leading all-silent run per channel, must be under 50 ms
  vs A6 ref   per-channel peak within tolerance; total ceiling samples within tolerance
  tolerance   peak: <= 1 LSB OR <= 0.05 dB.  ceiling: within max(64, 2% of reference).
              A deterministic re-render of the same project is not required to be
              bit-identical across sessions (dither/denormal), and one LSB on one 24-bit
              channel was measured; anything larger would be a real change.

ALSO CHECKED IN THE SAME PASS
  the 44 voice lines: PCM16 / mono / 48000 Hz, untouched.

USAGE
    python verify_final.py            # prints the table, writes verify_final.json
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence import read_header, decode, CHUNK              # noqa: E402

NEW_ROOT = r'E:\GNight\Audio\Rendered\A8fix_2026-09-30'
REF_ROOT_16 = r'E:\GNight\Audio\Rendered\A6_16bit'
REF_ROOT_24 = r'E:\GNight\Audio\Rendered\A6_24bit'
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify_final.json')
VOICE_DIR = r'E:\GNight\Audio\Voice'
VOICE_SHA_BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  'voice_sha256_baseline.txt')

# project copy -> (new stem, reference stem, channel count, bit depth, expected frames)
VARIANTS = [
    ('A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp', 'A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b', 'GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b', 12, 16, 6175202),
    ('A8_SFX_B1_MASTER_ARCHIVE_12CH_24b_12ch.rpp', 'A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b', 'GN_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b', 12, 24, 6175202),
    ('A8_SFX_B1_8CH_16b_8ch.rpp', 'A8_SFX_B1_8CH_48k_16b', 'GN_SFX_B1_8CH_48k_16b', 8, 16, 6175202),
    ('A8_SFX_B1_8CH_24b_8ch.rpp', 'A8_SFX_B1_8CH_48k_24b', 'GN_SFX_B1_8CH_48k_24b', 8, 24, 6175202),
    ('A8_SFX_B1_5_1_16b_6ch.rpp', 'A8_SFX_B1_5_1_48k_16b', 'GN_SFX_B1_5_1_48k_16b', 6, 16, 6175202),
    ('A8_SFX_B1_5_1_24b_6ch.rpp', 'A8_SFX_B1_5_1_48k_24b', 'GN_SFX_B1_5_1_48k_24b', 6, 24, 6175202),
    ('A8_SFX_B1_STEREO_16b_2ch.rpp', 'A8_SFX_B1_STEREO_48k_16b', 'GN_SFX_B1_STEREO_48k_16b', 2, 16, 6175202),
    ('A8_SFX_B1_STEREO_24b_2ch.rpp', 'A8_SFX_B1_STEREO_48k_24b', 'GN_SFX_B1_STEREO_48k_24b', 2, 24, 6175202),
    ('A8_SFX_B1_MONO_16b_1ch.rpp', 'A8_SFX_B1_MONO_48k_16b', 'GN_SFX_B1_MONO_48k_16b', 1, 16, 6175202),
    ('A8_SFX_B1_MONO_24b_1ch.rpp', 'A8_SFX_B1_MONO_48k_24b', 'GN_SFX_B1_MONO_48k_24b', 1, 24, 6175202),
    ('A8_SFX_B2_MASTER_ARCHIVE_12CH_16b_12ch.rpp', 'A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b', 'GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b', 12, 16, 4079400),
    ('A8_SFX_B2_MASTER_ARCHIVE_12CH_24b_12ch.rpp', 'A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b', 'GN_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b', 12, 24, 4079400),
    ('A8_SFX_B2_8CH_16b_8ch.rpp', 'A8_SFX_B2_8CH_48k_16b', 'GN_SFX_B2_8CH_48k_16b', 8, 16, 4079400),
    ('A8_SFX_B2_8CH_24b_8ch.rpp', 'A8_SFX_B2_8CH_48k_24b', 'GN_SFX_B2_8CH_48k_24b', 8, 24, 4079400),
    ('A8_SFX_B2_5_1_16b_6ch.rpp', 'A8_SFX_B2_5_1_48k_16b', 'GN_SFX_B2_5_1_48k_16b', 6, 16, 4079400),
    ('A8_SFX_B2_5_1_24b_6ch.rpp', 'A8_SFX_B2_5_1_48k_24b', 'GN_SFX_B2_5_1_48k_24b', 6, 24, 4079400),
    ('A8_SFX_B2_STEREO_16b_2ch.rpp', 'A8_SFX_B2_STEREO_48k_16b', 'GN_SFX_B2_STEREO_48k_16b', 2, 16, 4079400),
    ('A8_SFX_B2_STEREO_24b_2ch.rpp', 'A8_SFX_B2_STEREO_48k_24b', 'GN_SFX_B2_STEREO_48k_24b', 2, 24, 4079400),
    ('A8_SFX_B2_MONO_16b_1ch.rpp', 'A8_SFX_B2_MONO_48k_16b', 'GN_SFX_B2_MONO_48k_16b', 1, 16, 4079400),
    ('A8_SFX_B2_MONO_24b_1ch.rpp', 'A8_SFX_B2_MONO_48k_24b', 'GN_SFX_B2_MONO_48k_24b', 1, 24, 4079400),
]
FS = {8: 128.0, 16: 32768.0, 24: 8388608.0, 32: 2147483648.0}
PEAK_TOL_LSB = 1
PEAK_TOL_DB = 0.05
CEIL_TOL_ABS = 64
CEIL_TOL_REL = 0.02
HEAD_LIMIT_S = 0.050
FRAME_REF_TOL = 16          # A6 renders "entire project", A8 uses range+500ms tail: 2 frames.


def measure(path, want_head=True):
    """One streaming pass: per-channel peak, ceiling count, nonzero count, head silence."""
    fmt, off, sz, riff_ok = read_header(path)
    ch, sr, bits = fmt['ch'], fmt['sr'], fmt['bits']
    ba = fmt['ba']
    fs = FS[bits]
    frames = sz // ba
    peak = np.zeros(ch, dtype=np.int64)
    ceil = np.zeros(ch, dtype=np.int64)
    nz = np.zeros(ch, dtype=np.int64)
    head = np.full(ch, frames, dtype=np.int64)
    allsil = np.empty(frames, dtype=bool)
    seen = 0
    f = open(path, 'rb')
    try:
        f.seek(off)
        rem = sz
        while rem > 0 and seen < frames:
            buf = f.read(min(CHUNK, rem))
            if not buf:
                break
            rem -= len(buf)
            a, _ = decode(buf, bits, ch)
            n = min(a.shape[0], frames - seen)
            if n <= 0:
                break
            a = a[:n]
            z = (a == 0)
            allsil[seen:seen + n] = z.all(axis=1)
            for c in range(ch):
                col = a[:, c]
                p = int(np.abs(col).max())
                if p > peak[c]:
                    peak[c] = p
                ceil[c] += int(np.count_nonzero(np.abs(col) >= fs - 1))
                nz[c] += int(np.count_nonzero(col))
            if want_head:
                has = np.abs(a).max(axis=0) > 0
                idx = np.nonzero(has)[0]
                first = np.argmax(np.abs(a) > 0, axis=0)
                head[idx] = np.minimum(head[idx], seen + first[idx])
            seen += n
    finally:
        f.close()
    if seen < frames:
        allsil[seen:] = True
    return dict(path=path, ch=ch, sr=sr, bits=bits, frames=frames,
                secs=round(frames / float(sr), 6), riff_ok=riff_ok,
                float_fmt=(fmt['tag'] == 3), peak=peak, ceil=ceil, nz=nz,
                head_s=[round(float(head[c]) / sr, 6) for c in range(ch)],
                zero_channels=[c + 1 for c in range(ch) if nz[c] == 0],
                head_run_at_0=bool(allsil[0]) if frames else False,
                all_silent_head_frames=int(np.argmax(~allsil)) if frames and not allsil[0] else frames)


def db(x, fs):
    return None if x == 0 else round(20.0 * np.log10(x / fs), 3)


def check(new_path, ref_path, ch, bits, exp_frames):
    n = measure(new_path)
    r = measure(ref_path) if (ref_path and os.path.isfile(ref_path)) else None
    fs = FS[bits]
    out = dict(
        file=os.path.basename(new_path), path=new_path,
        ref=os.path.basename(ref_path) if ref_path else None,
        bytes=os.path.getsize(new_path),
        ch=n['ch'], sr=n['sr'], bits=n['bits'], frames=n['frames'], secs=n['secs'],
        riff_ok=n['riff_ok'], float_fmt=n['float_fmt'],
        head_max_s=max(n['head_s']), head_dropout_at_0=n['head_run_at_0'],
        zero_channels=n['zero_channels'],
        max_peak_dbfs=db(int(n['peak'].max()), fs),
        ceiling_samples_total=int(n['ceil'].sum()),
        ref_max_peak_dbfs=db(int(r['peak'].max()), fs) if r is not None else None,
        ref_ceiling_samples_total=int(r['ceil'].sum()) if r is not None else None,
        ref_zero_channels=r['zero_channels'] if r else None,
        ref_frames=r['frames'] if r else None,
    )
    checks = {}
    checks['riff_consistent'] = n['riff_ok']
    checks['integer_pcm'] = not n['float_fmt']
    checks['channels_match_project'] = n['ch'] == ch
    checks['rate_48000'] = n['sr'] == 48000
    checks['bits_match_project'] = n['bits'] == bits
    checks['frames_match_render_range'] = n['frames'] == exp_frames
    checks['no_dead_channel'] = not n['zero_channels']
    # A head dropout is a LEADING all-silent run, so it is exactly max(head_s). Testing
    # "frame 0 is zero" instead was a bug in the first version of this tool: sample 0 is
    # zero in essentially every real recording, so that term failed good renders.
    checks['no_head_dropout'] = max(n['head_s']) < HEAD_LIMIT_S
    if r is not None:
        d = n['frames'] - r['frames']
        out['frames_delta_vs_reference'] = d
        # INFORMATIONAL, not a gate. The A6 donors carry RENDER_RANGE 0 0 0 0 0 (whole
        # project); the A8 projects carry an explicit end plus a 500 ms tail. Measured
        # delta: 2 frames on B1, 24 frames on B2. That is a property of the two project
        # GENERATIONS and predates this lane. The hard frame gate is
        # frames_match_render_range above, i.e. each render against its own contract.
        out['note_frames_delta'] = ('A6 whole-project vs A8 explicit-range+500ms-tail; '
                                    'pre-existing generation difference')
        checks['ref_has_no_dead_channel'] = not r['zero_channels']
        dl = np.abs(n['peak'].astype(np.int64) - r['peak'].astype(np.int64))
        dbd = np.where(r['peak'] > 0,
                       20.0 * np.log10(np.maximum(n['peak'], 1) / np.maximum(r['peak'], 1)),
                       0.0)
        within = (dl <= PEAK_TOL_LSB) | (np.abs(dbd) <= PEAK_TOL_DB)
        checks['peak_matches_reference'] = bool(within.all())
        out['max_peak_lsb_delta'] = int(dl.max())
        out['max_peak_db_delta'] = round(float(np.abs(dbd).max()), 4)
        cn, cr = int(n['ceil'].sum()), int(r['ceil'].sum())
        checks['ceiling_within_reference'] = abs(cn - cr) <= max(CEIL_TOL_ABS, CEIL_TOL_REL * cr)
    out['checks'] = checks
    out['failed'] = [k for k, v in checks.items() if not v]
    out['ok'] = not out['failed']
    out['head_s'] = n['head_s']
    out['per_channel_peak'] = [int(x) for x in n['peak']]
    out['per_channel_ceiling'] = [int(x) for x in n['ceil']]
    if r is not None:
        out['ref_per_channel_peak'] = [int(x) for x in r['peak']]
    return out


def voice_check():
    """The 44 voice lines: PCM16 / mono / 48000, and unchanged since the last baseline."""
    import hashlib
    files = sorted(f for f in os.listdir(VOICE_DIR) if f.lower().endswith('.wav'))
    base = {}
    if os.path.isfile(VOICE_SHA_BASELINE):
        for line in open(VOICE_SHA_BASELINE, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                p = line.split()
                # the baseline is written "<sha256>  <name>  <bytes>  <mtime>"
                if len(p) >= 2:
                    base[p[1]] = p[0]
    rows, bad = [], []
    for f in files:
        p = os.path.join(VOICE_DIR, f)
        fmt, off, sz, riff_ok = read_header(p)
        h = hashlib.sha256()
        with open(p, 'rb') as fh:
            for b in iter(lambda: fh.read(1 << 20), b''):
                h.update(b)
        ok = (fmt['ch'] == 1 and fmt['sr'] == 48000 and fmt['bits'] == 16
              and not (fmt['tag'] == 3) and riff_ok)
        same = (base.get(f) == h.hexdigest()) if base else None
        r = dict(file=f, ch=fmt['ch'], sr=fmt['sr'], bits=fmt['bits'],
                 float_fmt=(fmt['tag'] == 3), riff_ok=riff_ok,
                 secs=round(fmt['ba'] and (sz // fmt['ba']) / float(fmt['sr']), 6),
                 sha256=h.hexdigest(), conforms=ok, unchanged_since_baseline=same)
        rows.append(r)
        if not ok:
            bad.append(f)
    return dict(count=len(rows), nonconforming=bad, baseline_known=bool(base),
                unchanged=sum(1 for r in rows if r['unchanged_since_baseline'] is True),
                rows=rows)


def main():
    rows = []
    print('=' * 156)
    print('HALO-RESTORED SFX RE-RENDER -- VERIFICATION')
    print('  new renders : %s' % NEW_ROOT)
    print('  reference   : Audio/Rendered/A6_{16,24}bit  (the known-good Halo chain)')
    print('=' * 156)
    hdr = ('%-44s %3s %6s %4s %9s %8s %-11s %-9s %-10s %-10s %s'
           % ('render', 'ch', 'sr', 'bit', 'secs', 'peakdB', 'head_s_max',
              'dead_ch', 'ceil_new', 'ceil_ref', 'verdict'))
    print(hdr)
    print('-' * 156)
    for rpp, new_stem, ref_stem, ch, bits, exp in VARIANTS:
        sub = '16bit' if bits == 16 else '24bit'
        newp = os.path.join(NEW_ROOT, sub, new_stem + '.wav')
        refp = os.path.join(REF_ROOT_16 if bits == 16 else REF_ROOT_24, ref_stem + '.wav')
        if not os.path.isfile(newp):
            print('%-44s %s' % (new_stem + '.wav', '*** NOT RENDERED ***'))
            rows.append(dict(file=new_stem + '.wav', ok=False, failed=['not_rendered']))
            continue
        r = check(newp, refp, ch, bits, exp)
        rows.append(r)
        print('%-44s %3d %6d %4d %9.3f %8s %11.6f %-9s %-10d %-10d %s'
              % (new_stem + '.wav', r['ch'], r['sr'], r['bits'], r['secs'],
                 r['max_peak_dbfs'], r['head_max_s'],
                 ','.join(map(str, r['zero_channels'])) or '-',
                 r['ceiling_samples_total'], r['ref_ceiling_samples_total'] or 0,
                 'PASS' if r['ok'] else 'FAIL ' + ','.join(r['failed'])))

    print('\n' + '=' * 156)
    print('VOICE LINES -- format contract: PCM16 / mono / 48 kHz, untouched by this lane')
    print('=' * 156)
    v = voice_check()
    print('  files in Audio/Voice        : %d' % v['count'])
    print('  non-conforming to contract  : %d  %s'
          % (len(v['nonconforming']), v['nonconforming'] or ''))
    fmtset = sorted({(r['ch'], r['sr'], r['bits']) for r in v['rows']})
    print('  distinct (ch, sr, bits)     : %s' % fmtset)
    print('  SHA-256 baseline recorded   : %s' % v['baseline_known'])
    print('  unchanged vs that baseline  : %d/%d' % (v['unchanged'], v['count']))
    newest = max((r['file'] for r in v['rows']), default='')
    print('  (sample) %s  %s' % (newest, [r['sha256'][:24] + '...' for r in v['rows'] if r['file'] == newest]))

    npass = sum(1 for r in rows if r.get('ok'))
    print('\n' + '=' * 156)
    print('SUMMARY: %d/%d renders PASS   |   voice %d/%d conform   |   voice %d/%d unchanged'
          % (npass, len(rows), v['count'] - len(v['nonconforming']), v['count'],
             v['unchanged'], v['count']))
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(dict(renders=rows, voice=v), f, indent=1)
    print('wrote %s' % OUT_JSON)
    return 0 if npass == len(rows) and not v['nonconforming'] else 1


if __name__ == '__main__':
    sys.exit(main())
