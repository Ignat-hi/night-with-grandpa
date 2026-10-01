#!/usr/bin/env python
"""
wavprobe.py -- read-only measurement of WAV files. Never writes, never renders.

Lane: REAPER audio, 2026-09-30. Re-render of the A8 SFX masters.

WHAT IT MEASURES, PER FILE
  * container: channel count, sample rate, bit depth, frames, duration, data chunk size
  * per channel: peak (dBFS), RMS (dBFS), non-zero sample count, clipped sample count
  * head dropout: the leading run of EXACT digital silence, in seconds, per channel, and
    whether every channel shares the same value (a shared value points at a single
    upstream cause -- a source region or a region boundary -- rather than a plugin)

WHY "EXACT digital silence" AND NOT "QUIET"
  A dropout is a hard-zero run, not a low-level one. Thresholding at some -80 dBFS
  floor would also catch reverb tails and a fade-in, and would produce three
  different numbers per file and call them one defect. The probe therefore reports
  the first index where |sample| > 0, per channel, and requires the raw integer to
  be non-zero. That is the only definition under which "1.2803 s" is a fact.

NOISE FLOOR / DENORMAL
  A render that passes through a float->int boundary can emit a very small non-zero
  integer. The probe reports `head_exact_s` (hard zero) AND `head_floor_s` (first
  sample above -96 dBFS) so the two definitions can be compared rather than argued
  about.

USAGE
    python wavprobe.py head  <glob-or-dir> [...]      # cheap: first 32 MiB only
    python wavprobe.py full  <dir> [--json out.json]   # whole file, per-channel
"""

import json
import os
import struct
import sys

import numpy as np

HEAD_BYTES = 32 << 20          # 32 MiB is far more than a 1.3 s dropout needs
CHUNK = 64 << 20               # 64 MiB whole-file working chunk
FS_FULL = float(1 << 23)       # 24-bit full scale
FLOOR_DBFS = -96.0             # "above the noise floor" threshold for head_floor_s


# ----------------------------------------------------------------------------- header

def read_header(path):
    """Parse RIFF/WAVE. Returns a dict, or raises ValueError."""
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[0:4] != b'RIFF' or head[8:12] != b'WAVE':
            raise ValueError('not RIFF/WAVE')
        riff_sz = struct.unpack('<I', head[4:8])[0]
        size_on_disk = os.path.getsize(path)

        fmt = None
        data_off = data_sz = None
        i = 12
        while True:
            # Seek, do not stream. A streamed walk desynchronises the moment a chunk
            # body is read (fmt), because the logical offset `i` advances while the
            # file pointer does not. That bug reports "no data chunk" on every WAV
            # carrying a bext or LIST chunk -- which is every REAPER render here.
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
                fmt = dict(tag=tag, ch=ch, sr=sr, block_align=ba, bits=bp)
            elif cid == b'data':
                data_off, data_sz = i + 8, csz
            i += 8 + csz + (csz & 1)
        if fmt is None:
            raise ValueError('no fmt chunk')
        if data_off is None:
            raise ValueError('no data chunk')

    if fmt['block_align'] == 0:
        fmt['block_align'] = fmt['ch'] * fmt['bits'] // 8
    frames = data_sz // fmt['block_align']
    return dict(
        path=path, bytes=size_on_disk, riff_declared=riff_sz + 8,
        riff_consistent=(riff_sz + 8 == size_on_disk),
        data_off=data_off, data_sz=data_sz,
        ch=fmt['ch'], sr=fmt['sr'], bits=fmt['bits'],
        block_align=fmt['block_align'],
        frames=frames, secs=frames / float(fmt['sr']),
        float_fmt=(fmt['tag'] == 3),
    )


# ------------------------------------------------------------------------- sample read

def _decode(buf, bits, ch):
    """Raw interleaved bytes -> (frames, ch) int32 array, sign-extended."""
    per = bits // 8
    usable = (len(buf) // (per * ch)) * (per * ch)
    buf = buf[:usable]
    if bits == 16:
        a = np.frombuffer(buf, dtype='<i2').astype(np.int32)
        return a.reshape(-1, ch), 32768.0
    if bits == 24:
        b = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 3 * ch).reshape(-1, ch, 3)
        v = (b[:, :, 0].astype(np.int32)
             | (b[:, :, 1].astype(np.int32) << 8)
             | (b[:, :, 2].astype(np.int32) << 16))
        v = np.where(v & 0x800000, v - 0x1000000, v)
        return v, FS_FULL
    if bits == 32:
        a = np.frombuffer(buf, dtype='<i4').astype(np.int32)
        return a.reshape(-1, ch), 2147483648.0
    if bits == 8:
        a = np.frombuffer(buf, dtype=np.uint8).astype(np.int32) - 128
        return a.reshape(-1, ch), 128.0
    raise ValueError('unsupported bit depth %d' % bits)


def _dbfs(x, fs):
    return 20.0 * np.log10(np.maximum(np.abs(x), 1e-30) / fs)


# ------------------------------------------------------------------- head-only probing

def probe_head(path, hdr=None):
    """Cheap: read the first HEAD_BYTES and locate the leading hard-silence run."""
    h = hdr or read_header(path)
    want = min(HEAD_BYTES, h['data_sz'])
    with open(path, 'rb') as f:
        f.seek(h['data_off'])
        buf = f.read(want)
    a, fs = _decode(buf, h['bits'], h['ch'])

    n = a.shape[0]
    thr = fs * (10.0 ** (FLOOR_DBFS / 20.0))
    out = []
    for c in range(h['ch']):
        col = a[:, c]
        nz = np.nonzero(col)[0]
        nzf = np.nonzero(np.abs(col) > thr)[0]
        out.append(dict(
            ch=c + 1,
            head_exact_frames=int(nz[0]) if nz.size else n,
            head_floor_frames=int(nzf[0]) if nzf.size else n,
        ))
    for r in out:
        r['head_exact_s'] = round(r['head_exact_frames'] / h['sr'], 6)
        r['head_floor_s'] = round(r['head_floor_frames'] / h['sr'], 6)
    return dict(header=h, head=out,
                head_exact_s_all=max(r['head_exact_s'] for r in out),
                head_floor_s_all=max(r['head_floor_s'] for r in out))


# -------------------------------------------------------------------- full-file probing

def probe_full(path):
    h = read_header(path)
    per_ch = dict(peak_db=[None] * h['ch'], rms_db=[None] * h['ch'],
                  nonzero=[0] * h['ch'], clipped=[0] * h['ch'],
                  dc=[None] * h['ch'])
    sq = np.zeros(h['ch'], dtype=np.float64)
    sm = np.zeros(h['ch'], dtype=np.float64)
    nseen = 0
    clip_thr = None

    with open(path, 'rb') as f:
        f.seek(h['data_off'])
        remaining = h['data_sz']
        while remaining > 0:
            buf = f.read(min(CHUNK, remaining))
            if not buf:
                break
            remaining -= len(buf)
            a, fs = _decode(buf, h['bits'], h['ch'])
            if a.size == 0:
                continue
            if clip_thr is None:
                clip_thr = int(fs) - 1 if h['bits'] == 16 else int(fs) - 1
            for c in range(h['ch']):
                col = a[:, c]
                p = int(np.abs(col).max()) if col.size else 0
                if p > 0:
                    cur = per_ch['peak_db'][c]
                    dv = 20.0 * np.log10(p / fs)
                    per_ch['peak_db'][c] = dv if cur is None else max(cur, dv)
                per_ch['nonzero'][c] += int(np.count_nonzero(col))
                per_ch['clipped'][c] += int(np.count_nonzero(np.abs(col) >= clip_thr))
                fcol = col.astype(np.float64) / fs
                sq[c] += float(np.dot(fcol, fcol))
                sm[c] += float(fcol.sum())
            nseen += a.shape[0]

    for c in range(h['ch']):
        if nseen and sq[c] > 0:
            per_ch['rms_db'][c] = round(10.0 * np.log10(sq[c] / nseen), 2)
        else:
            per_ch['rms_db'][c] = None
        if per_ch['peak_db'][c] is not None:
            per_ch['peak_db'][c] = round(per_ch['peak_db'][c], 2)
        if nseen:
            per_ch['dc'][c] = round(sm[c] / nseen, 8)
    per_ch['zero_channels'] = [c + 1 for c in range(h['ch'])
                               if per_ch['nonzero'][c] == 0]
    per_ch['clipped_channels'] = [c + 1 for c in range(h['ch'])
                                  if per_ch['clipped'][c] > 0]
    return dict(header=h, channels=per_ch, head=probe_head(path, h)['head'])


# ---------------------------------------------------------------------------- helpers

def wavs(args):
    out = []
    for a in args:
        if os.path.isdir(a):
            for dirpath, _dn, fn in os.walk(a):
                for f in sorted(fn):
                    if f.lower().endswith('.wav'):
                        out.append(os.path.join(dirpath, f))
        else:
            out.append(a)
    return out


def cmd_head(paths):
    rows = []
    for p in paths:
        try:
            r = probe_head(p)
            h = r['header']
            rows.append(dict(
                file=os.path.basename(p), dir=os.path.relpath(os.path.dirname(p), ROOT),
                ch=h['ch'], sr=h['sr'], bits=h['bits'], secs=round(h['secs'], 3),
                riff_ok=h['riff_consistent'],
                head_exact_s=r['head_exact_s_all'], head_floor_s=r['head_floor_s_all'],
                uniform=len({x['head_exact_s'] for x in r['head']}) == 1,
                per_ch=[x['head_exact_s'] for x in r['head']]))
        except Exception as e:
            rows.append(dict(file=os.path.basename(p), error='%s: %s' % (type(e).__name__, e)))
    print('%-40s %-3s %-6s %-4s %9s %11s %11s %s'
          % ('file', 'ch', 'sr', 'bits', 'secs', 'head_exact_s', 'head_floor_s', 'uni'))
    print('-' * 118)
    for r in rows:
        if 'error' in r:
            print('%-40s ERROR %s' % (r['file'], r['error']))
            continue
        print('%-40s %-3d %-6d %-4d %9.3f %11.6f %11.6f %s'
              % (r['file'], r['ch'], r['sr'], r['bits'], r['secs'],
                 r['head_exact_s'], r['head_floor_s'], 'Y' if r['uniform'] else 'n'))
    return rows


ROOT = r'E:\GNight'


def cmd_full(args):
    target = args[0]
    as_json = None
    if '--json' in args:
        i = args.index('--json')
        as_json = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    files = wavs(args or [target])
    results = []
    hdr = ('%-42s %-3s %-6s %-5s %10s %10s %-9s %-9s %-11s %s'
           % ('file', 'ch', 'sr', 'bits', 'secs', 'peak_dB', 'zero_ch', 'clip_ch',
              'head_exact_s', 'head_per_ch'))
    print(hdr)
    print('-' * len(hdr))
    for p in files:
        try:
            r = probe_full(p)
        except Exception as e:
            print('%-42s ERROR %s: %s' % (os.path.basename(p), type(e).__name__, e))
            results.append(dict(file=p, error=str(e)))
            continue
        h = r['header']
        c = r['channels']
        pk = max([v for v in c['peak_db'] if v is not None], default=None)
        he = max(x['head_exact_s'] for x in r['head'])
        results.append(dict(file=p, **{k: h[k] for k in
                                       ('ch', 'sr', 'bits', 'frames', 'secs', 'riff_consistent')},
                            channels=c, head=r['head'],
                            head_exact_s_all=he))
        print('%-42s %-3d %-6d %-5d %10.3f %10s %-9s %-9s %-11.6f %s'
              % (os.path.basename(p), h['ch'], h['sr'], h['bits'], h['secs'],
                 'SILENT' if pk is None else '%.2f' % pk,
                 ','.join(map(str, c['zero_channels'])) or '-',
                 ','.join(map(str, c['clipped_channels'])) or '-',
                 he,
                 'UNIFORM' if len({x['head_exact_s'] for x in r['head']}) == 1
                 else 'varies'))
    if as_json:
        with open(as_json, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=1)
        print('\nwrote %s' % as_json)
    return results


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    mode, args = sys.argv[1], sys.argv[2:]
    if mode == 'head':
        cmd_head(wavs(args))
    elif mode == 'full':
        cmd_full(args)
    else:
        print('unknown mode %r' % mode)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
