#!/usr/bin/env python
"""
gapscan.py -- locate contiguous runs of EXACT digital silence inside a WAV, anywhere.

Lane: REAPER audio, 2026-09-30.

WHY THIS EXISTS SEPARATELY FROM wavprobe.py
  wavprobe reports only the LEADING zero run, so it answers "does the file start with a
  dropout". The brief for this lane describes a "head dropout", but a head dropout of the
  claimed magnitude is absent from every WAV on disk, so the defect being described may
  not be at the head at all. This scan walks the whole file and reports every
  all-channel-silent run of at least MIN_S seconds, plus every run where only SOME
  channels are silent, because that partial shape is how a bad region boundary on a
  multitrack source shows up.

DEFINITIONS
  all-silent  frame: EVERY channel's integer sample is exactly 0.
  partial     frame: SOME but not all channels are exactly 0.
  A quiet passage is neither: reverb tails and fades-in sit well above integer 0.

  Runs are detected vectorised (boolean run-length via np.diff on the pad), then
  stitched across chunk seams, so a 1 GiB file costs one streaming pass.

USAGE
    python gapscan.py <dir-or-file> [...]      # default MIN_S = 0.20
"""

import os
import struct
import sys

import numpy as np

CHUNK = 64 << 20
MIN_S = 0.20


def read_header(path):
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[0:4] != b'RIFF' or head[8:12] != b'WAVE':
            raise ValueError('not RIFF/WAVE')
        fmt = data_off = data_sz = None
        i = 12
        while True:
            f.seek(i)
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            cid, csz = hdr[0:4], struct.unpack('<I', hdr[4:8])[0]
            if cid == b'fmt ':
                body = f.read(csz)
                _tag, ch, sr, _br, ba, bp = struct.unpack('<HHIIHH', body[0:16])
                if bp == 0 and len(body) >= 40:
                    bp = struct.unpack('<H', body[34:36])[0]
                fmt = dict(ch=ch, sr=sr, bits=bp, ba=ba or ch * bp // 8)
            elif cid == b'data':
                data_off, data_sz = i + 8, csz
                break
            i += 8 + csz + (csz & 1)
    if fmt is None or data_off is None:
        raise ValueError('missing fmt or data chunk')
    return fmt, data_off, data_sz


def decode(buf, bits, ch):
    per = bits // 8
    buf = buf[:(len(buf) // (per * ch)) * (per * ch)]
    if bits == 16:
        return np.frombuffer(buf, dtype='<i2').astype(np.int32).reshape(-1, ch)
    if bits == 24:
        b = np.frombuffer(buf, dtype=np.uint8).reshape(-1, ch, 3)
        v = (b[:, :, 0].astype(np.int32)
             | (b[:, :, 1].astype(np.int32) << 8)
             | (b[:, :, 2].astype(np.int32) << 16))
        return np.where(v & 0x800000, v - 0x1000000, v)
    if bits == 32:
        return np.frombuffer(buf, dtype='<i4').astype(np.int32).reshape(-1, ch)
    if bits == 8:
        return (np.frombuffer(buf, dtype=np.uint8).astype(np.int32) - 128).reshape(-1, ch)
    raise ValueError('unsupported bit depth %d' % bits)


def runs_of(mask, base):
    """Yield (start_abs, length) for each True run in a 1-D boolean array."""
    if mask.size == 0:
        return []
    m = np.concatenate(([False], mask, [False]))
    d = np.diff(m.astype(np.int8))
    starts = np.nonzero(d == 1)[0]
    ends = np.nonzero(d == -1)[0]
    return [(int(base + s), int(e - s)) for s, e in zip(starts, ends)]


def scan(path, min_s=MIN_S):
    fmt, off, sz = read_header(path)
    ch, sr, bits = fmt['ch'], fmt['sr'], fmt['bits']
    min_frames = max(1, int(min_s * sr))

    all_runs, part_runs = [], []
    base = 0
    carry_a = np.zeros(0, dtype=bool)     # all-silent mask carry (unused, kept simple)
    open_a = None                          # (start, last_end) for a run spanning chunks
    open_p = None                          # (start, last_end, zeromask_bytes)
    tail_a = np.zeros((0,), dtype=bool)
    tail_p = np.zeros((0,), dtype=bool)

    with open(path, 'rb') as f:
        f.seek(off)
        remaining = sz
        while remaining > 0:
            buf = f.read(min(CHUNK, remaining))
            if not buf:
                break
            remaining -= len(buf)
            a = decode(buf, bits, ch)
            if a.size == 0:
                continue
            z = (a == 0)
            ma = z.all(axis=1)
            mp = z.any(axis=1) & ~ma
            if tail_a.size:
                ma = np.concatenate([tail_a, ma])
                mp = np.concatenate([tail_p, mp])
            # vectorised runs within the (possibly stitched) mask
            for s, ln in runs_of(ma, base - tail_a.size):
                if ln >= min_frames:
                    if open_a and open_a[1] == s:
                        open_a = (open_a[0], s + ln)
                    else:
                        if open_a and open_a[1] - open_a[0] >= min_frames:
                            all_runs.append(tuple(open_a))
                        open_a = (s, s + ln)
            for s, ln in runs_of(mp, base - tail_p.size):
                if ln >= min_frames:
                    if open_p and open_p[1] == s:
                        open_p = (open_p[0], s + ln, open_p[2])
                    else:
                        if open_p and open_p[1] - open_p[0] >= min_frames:
                            part_runs.append(tuple(open_p))
                        seg = a[s + tail_a.size:s + tail_a.size + 1]
                        zc = tuple(np.nonzero((seg == 0).all(axis=0))[0] + 1) if seg.size \
                            else tuple(range(1, ch + 1))
                        open_p = (s, s + ln, zc)
            if open_a and open_a[1] - open_a[0] >= min_frames and ma.size:
                open_a = (open_a[0], open_a[1])
            if open_a and not ma[-1] and open_a[1] == base - tail_a.size + ma.size:
                pass
            base += a.shape[0]
            # carry at most min_frames of a still-open run across the seam
            tail_a = ma[-min_frames:] if ma.size else np.zeros(0, dtype=bool)
            tail_p = mp[-min_frames:] if mp.size else np.zeros(0, dtype=bool)

    if open_a and open_a[1] - open_a[0] >= min_frames:
        all_runs.append(tuple(open_a))
    if open_p and open_p[1] - open_p[0] >= min_frames:
        part_runs.append(tuple(open_p))

    # coalesce adjacent records produced by chunk stitching
    def coalesce(rs):
        rs = sorted(rs)
        out = []
        for r in rs:
            if out and r[0] <= out[-1][1]:
                out[-1] = (out[-1][0], max(out[-1][1], r[1]))
            else:
                out.append(list(r) if False else (r[0], r[1]))
                out[-1] = (r[0], r[1])
        return out

    return dict(path=path, ch=ch, sr=sr, bits=bits,
                frames=sz // (bits // 8 * ch),
                all_zero=coalesce(all_runs), part_zero=coalesce(part_runs))


def main():
    targets = []
    for a in sys.argv[1:]:
        if os.path.isdir(a):
            for dp, _dn, fn in os.walk(a):
                targets += [os.path.join(dp, f) for f in sorted(fn)
                            if f.lower().endswith('.wav')]
        else:
            targets.append(a)
    if not targets:
        print('no input')
        return 1
    print('%-46s %3s %5s %11s  %s' % ('file', 'ch', 'bits', 'frames',
                                     'silent/partial runs >= %.2f s' % MIN_S))
    print('-' * 130)
    total = 0
    for p in targets:
        try:
            r = scan(p)
        except Exception as e:
            print('%-46s ERROR %s: %s' % (os.path.basename(p), type(e).__name__, e))
            continue
        lines = []
        for st, ln in r['all_zero']:
            lines.append('ALL-SILENT  t=%9.4f s  len=%8.4f s' % (st / r['sr'], ln / r['sr']))
        for st, ln in r['part_zero']:
            lines.append('PARTIAL     t=%9.4f s  len=%8.4f s' % (st / r['sr'], ln / r['sr']))
        if lines:
            total += len(lines)
            print('%-46s %3d %5d %11d  %d run(s)'
                  % (os.path.basename(p), r['ch'], r['bits'], r['frames'], len(lines)))
            for x in lines[:8]:
                print('      %s' % x)
            if len(lines) > 8:
                print('      ... %d more' % (len(lines) - 8))
    print('\ntotal runs reported: %d' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
