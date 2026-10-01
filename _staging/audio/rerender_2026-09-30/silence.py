#!/usr/bin/env python
"""
silence.py -- authoritative digital-silence map of a WAV. Whole-file, correct by
construction: it materialises one boolean per frame (1 byte/frame, so a 29 M-frame
render costs 29 MB) and then does a single clean run-length pass over it.

Lane: REAPER audio, 2026-09-30.

WHY REWRITTEN
  An earlier chunkscan in this lane stitched runs across 64 MiB chunk seams with
  open/close bookkeeping and produced a 1.2803 s "maximal run" that contradicted the
  head probe's 29.13 s leading silence in the same file. Two answers to one question in
  one tool is a broken instrument, not a finding. This version has no seam logic at all.

WHAT IT REPORTS, PER FILE
  head_s[ch]          first non-zero sample index / sr, per channel
  all_silent runs     maximal runs where EVERY channel is exactly 0, with start and length
  partial runs        maximal runs where only SOME channels are exactly 0, with the
                      zero-channel list (this is the shape a deleted region on ONE track
                      of a multitrack source produces)
  report_silence      per-channel peak dBFS, non-zero count, clipped count
  report_empty_ch     channels that are bit-exact silence for the whole file

DEFINITION, stated once so the numbers are not ambiguous
  "silent" means the integer sample is exactly 0. Not -80 dBFS, not -96 dBFS. A reverb
  tail and a fade-in are both non-zero and are therefore NOT counted. Two definitions
  were measured side by side during this lane and they disagree by orders of magnitude,
  so the strict one is the one reported.

USAGE
    python silence.py <dir-or-file> [...] [--min-s 0.20] [--json out.json]
"""

import json
import os
import struct
import sys

import numpy as np

CHUNK = 64 << 20


def read_header(path):
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[0:4] != b'RIFF' or head[8:12] != b'WAVE':
            raise ValueError('not RIFF/WAVE')
        riff_sz = struct.unpack('<I', head[4:8])[0]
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
                tag, ch, sr, _br, ba, bp = struct.unpack('<HHIIHH', body[0:16])
                if bp == 0 and len(body) >= 40:
                    bp = struct.unpack('<H', body[34:36])[0]
                fmt = dict(tag=tag, ch=ch, sr=sr, bits=bp, ba=ba or ch * bp // 8)
            elif cid == b'data':
                data_off, data_sz = i + 8, csz
                break
            i += 8 + csz + (csz & 1)
    if fmt is None or data_off is None:
        raise ValueError('missing fmt or data chunk')
    return fmt, data_off, data_sz, riff_sz + 8 == os.path.getsize(path)


def decode(buf, bits, ch):
    per = bits // 8
    buf = buf[:(len(buf) // (per * ch)) * (per * ch)]
    if bits == 16:
        return np.frombuffer(buf, dtype='<i2').astype(np.int32).reshape(-1, ch), 32768.0
    if bits == 24:
        b = np.frombuffer(buf, dtype=np.uint8).reshape(-1, ch, 3)
        v = (b[:, :, 0].astype(np.int32)
             | (b[:, :, 1].astype(np.int32) << 8)
             | (b[:, :, 2].astype(np.int32) << 16))
        v = np.where(v & 0x800000, v - 0x1000000, v)
        return v, 8388608.0
    if bits == 32:
        return np.frombuffer(buf, dtype='<i4').astype(np.int32).reshape(-1, ch), 2147483648.0
    if bits == 8:
        return (np.frombuffer(buf, dtype=np.uint8).astype(np.int32) - 128).reshape(-1, ch), 128.0
    raise ValueError('unsupported bit depth %d' % bits)


def runs_of(mask, min_len):
    """Maximal True runs of at least min_len frames -> [(start, length), ...]."""
    if mask.size == 0:
        return []
    m = np.concatenate(([0], mask.view(np.int8), [0]))
    d = np.diff(m)
    s = np.nonzero(d == 1)[0]
    e = np.nonzero(d == -1)[0]
    keep = (e - s) >= min_len
    return [(int(a), int(b - a)) for a, b in zip(s[keep], e[keep])]


def analyse(path, min_s=0.20, want_levels=True):
    fmt, off, sz, riff_ok = read_header(path)
    ch, sr, bits = fmt['ch'], fmt['sr'], fmt['bits']
    ba = fmt['ba']
    frames = sz // ba
    fs = {16: 32768.0, 24: 8388608.0, 32: 2147483648.0, 8: 128.0}[bits]

    allmask = np.empty(frames, dtype=bool)
    partmask = np.empty(frames, dtype=bool)
    zerosum = np.zeros((frames, ch), dtype=bool) if ch <= 12 else None

    peak = np.zeros(ch, dtype=np.int64)
    nz = np.zeros(ch, dtype=np.int64)
    clip = np.zeros(ch, dtype=np.int64)
    sq = np.zeros(ch, dtype=np.float64)
    head = np.full(ch, frames, dtype=np.int64)
    seen = 0

    with open(path, 'rb') as f:
        f.seek(off)
        remaining = sz
        while remaining > 0 and seen < frames:
            buf = f.read(min(CHUNK, remaining))
            if not buf:
                break
            remaining -= len(buf)
            a, _ = decode(buf, bits, ch)
            n = a.shape[0]
            if n == 0:
                break
            a = a[:min(n, frames - seen)]
            n = a.shape[0]
            if n == 0:
                break
            z = (a == 0)
            allmask[seen:seen + n] = z.all(axis=1)
            partmask[seen:seen + n] = z.any(axis=1) & ~z.all(axis=1)
            if zerosum is not None:
                zerosum[seen:seen + n] = z
            if want_levels:
                for c in range(ch):
                    col = a[:, c]
                    p = int(np.abs(col).max())
                    if p > peak[c]:
                        peak[c] = p
                    nz[c] += int(np.count_nonzero(col))
                    clip[c] += int(np.count_nonzero(np.abs(col) >= int(fs) - 1))
                    f64 = col.astype(np.float64) / fs
                    sq[c] += float(np.dot(f64, f64))
                for c in range(ch):
                    k = int(np.count_nonzero(a[:, c][:1]))
                    del k
                first = np.argmax(np.abs(a) > 0, axis=0)
                has = np.abs(a).max(axis=0) > 0
                idx = np.nonzero(has)[0]
                head[idx] = np.minimum(head[idx], seen + first[idx])
            seen += n
    if seen < frames:
        allmask[seen:] = True
        partmask[seen:] = False
        if zerosum is not None:
            zerosum[seen:] = True

    min_frames = max(1, int(round(min_s * sr)))
    out = dict(
        path=path, ch=ch, sr=sr, bits=bits, frames=frames,
        secs=round(frames / float(sr), 6), riff_consistent=riff_ok,
        float_fmt=(fmt['tag'] == 3),
        head_s=[round(float(head[c]) / sr, 6) for c in range(ch)],
        head_uniform=len({int(head[c]) for c in range(ch)}) == 1,
        all_silent_runs=[[round(s / float(sr), 6), round(l / float(sr), 6)]
                         for s, l in runs_of(allmask, min_frames)],
        n_all_silent_runs=int(len(runs_of(allmask, min_frames))),
    )
    pr = runs_of(partmask, min_frames)
    out['n_partial_runs'] = len(pr)
    out['partial_runs'] = []
    for s, l in pr[:12]:
        zc = np.nonzero(zerosum[s:s + l].all(axis=0))[0] + 1
        out['partial_runs'].append([round(s / float(sr), 6), round(l / float(sr), 6),
                                    [int(x) for x in zc]])
    if want_levels:
        chans = []
        for c in range(ch):
            pk = 20.0 * np.log10(peak[c] / fs) if peak[c] > 0 else None
            chans.append(dict(
                ch=c + 1,
                peak_dbfs=round(pk, 2) if pk is not None else None,
                rms_dbfs=round(10.0 * np.log10(sq[c] / seen), 2) if sq[c] > 0 else None,
                nonzero=int(nz[c]), clipped=int(clip[c])))
        out['channels'] = chans
        out['zero_channels'] = [d['ch'] for d in chans if d['nonzero'] == 0]
        out['clipped_channels'] = [d['ch'] for d in chans if d['clipped'] > 0]
        out['max_peak_dbfs'] = round(max([d['peak_dbfs'] for d in chans
                                          if d['peak_dbfs'] is not None], default=0), 2)
    return out


def main():
    args = sys.argv[1:]
    min_s, as_json = 0.20, None
    if '--min-s' in args:
        i = args.index('--min-s'); min_s = float(args[i + 1])
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    if '--json' in args:
        i = args.index('--json'); as_json = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]

    targets = []
    for a in args:
        if os.path.isdir(a):
            for dp, _dn, fn in os.walk(a):
                targets += [os.path.join(dp, f) for f in sorted(fn)
                            if f.lower().endswith('.wav')]
        else:
            targets.append(a)
    if not targets:
        print('no input')
        return 1

    print('%-42s %3s %5s %11s %9s %8s %7s %7s %-6s %s'
          % ('file', 'ch', 'bits', 'frames', 'head_max', 'allsil', 'part', 'maxpk', 'zero', 'first_allsil_runs'))
    print('-' * 150)
    rows = []
    for p in targets:
        try:
            r = analyse(p, min_s)
        except Exception as e:
            print('%-42s ERROR %s: %s' % (os.path.basename(p), type(e).__name__, e))
            rows.append(dict(path=p, error=str(e)))
            continue
        rows.append(r)
        runs = ', '.join('t=%.4f/%.4f' % (a, b) for a, b in r['all_silent_runs'][:3])
        print('%-42s %3d %5d %11d %9.4f %8d %7d %7s %-6s %s'
              % (os.path.basename(p), r['ch'], r['bits'], r['frames'],
                 max(r['head_s']), r['n_all_silent_runs'], r['n_partial_runs'],
                 r.get('max_peak_dbfs', '-'),
                 ','.join(map(str, r.get('zero_channels', []))) or '-', runs))
    if as_json:
        with open(as_json, 'w', encoding='utf-8') as f:
            json.dump(rows, f, indent=1)
        print('\nwrote %s' % as_json)
    return 0


if __name__ == '__main__':
    sys.exit(main())
