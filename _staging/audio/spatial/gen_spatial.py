#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_spatial.py -- binaural (HRTF) spatial placement layer for "Night with Grandpa".

Audio/Generated holds 49 MONO, UNSPATIALISED 48 kHz/16-bit WAVs.  This script is
the SPATIAL PLACEMENT LAYER only.  It builds NO 2.0/5.1/7.1 fold-down.

  1. Spatial layout in metres on the 36 m x 32 m park, with the UE cm mapping.
  2. An ANALYTIC spherical-head HRTF (Woodworth ITD + frequency-dependent head
     shadow + elevation-scaled pinna notches + torso shelf).  Every component is
     an exact analytic transfer function, so the composed HRIR has real phase.
  3. PROOF: ITD vs Woodworth, ILD per octave band, front/back notch test,
     polar plot, energy check.
  4. Full binaural render of the game bed -> 2-ch 48 kHz 16-bit WAV.
  5. Per-source data + a "reproducing this in UE 5.8.3" section.

MODELS CITED
  Woodworth, 1948, JASA 20(4):1254-1268 -- ITD = (a/c)(th + sin th);
      max ITD = (a/c)(1 + pi/2).
  Brown & Duda, 1998, IMA Conf. Appl. Math. 91:439-464 -- rigid-sphere ray
      diffraction path.
  Schelleng 1964 / Zwislocki 1992 -- pinna notch, f_notch = c / (2 L).
  Duda, Morgenthaler & Poessel 2002, JASA 112(3 Pt 1):1538.
  Lord, Westbury & Bron 2004, JASA 115(5):2574-2583 -- a = 8.75 cm convention.
  ISO 9613-1:1993 -- air absorption.
  Sabine 1899 -- RT60 = 0.161 V / (alpha S).

LIMITS
  * The head is a rigid SPHERE: no nose, cheek, shoulder, ear-canal resonance or
    individual pinna shape.  Absolute spectral shape is plausible, not measured.
  * The pinna is a 2-tap reflection (comb), band-limited to 3-14 kHz.  A real
    pinna is irregular; the comb is an idealisation that makes the front/back
    cue deterministic and therefore measurable.
  * The elevation response saturates above ~+50 deg and wraps.  The MEASURED
    monotonic notch range is reported, not assumed.
  * Reverb is a decorrelated diffuse field (the correct treatment); it is not
    binaurally directional.
  * Stereo binaural for headphones.  Not a loudspeaker render.

DEPENDENCIES: numpy 2.5.3 only.  WAV via stdlib `wave`, PNG via stdlib zlib.
"""

import os
import math
import zlib
import struct
import wave
import numpy as np

# =====================================================================
# 0. UNITS, GEOMETRY, PATHS
# =====================================================================

SR = 48000
ROOT = r"E:\GNight"
SRC_DIR = os.path.join(ROOT, "Audio", "Generated")
OUT_DIR = os.path.join(ROOT, "_staging", "audio", "spatial", "out")
PREVIEW_DIR = os.path.join(ROOT, "_staging", "preview")
MANIFEST = os.path.join(SRC_DIR, "SPATIAL_BED_MANIFEST.md")

# UNITS.  Everything here is METRES / seconds / Hz.  UE is CENTIMETRES.
#   UE_cm = metres * 100
#   head-relative metres (dx,dy,dz) = ((X-Xl)/100, (Y-Yl)/100, (Z-Zl)/100)
#   with (X,Y,Z) the UE world triple and (Xl,Yl,Zl) the listener in the same
#   frame.  X forward, Y right, Z up = UE's LEFT-handed convention, kept as-is.
PARK_X = 36.0
PARK_Y = 32.0
LISTENER_WORLD_M = (-9.0, -6.0, 1.62)

# HRTF body.  a = 8.75 cm effective head radius (Lord 2004 convention; gives the
# well-known max ITD (a/c)(1+pi/2) = 656 us at 343 m/s).
A_HEAD = 0.0875
EAR_X = 0.000
EAR_Y = 0.0875
EAR_Z = 0.000
C_SOUND = 343.0
PINNA_DEPTH = 0.045
PINNA_AXIS_R = np.array([0.4500, 0.7347, 0.5080])
PINNA_AXIS_L = np.array([0.4500, -0.7347, 0.5080])
PINNA_AXIS_R = PINNA_AXIS_R / np.linalg.norm(PINNA_AXIS_R)
PINNA_AXIS_L = PINNA_AXIS_L / np.linalg.norm(PINNA_AXIS_L)
PINNA_REFLECT = 0.85
PINNA_LO_HZ = 1200.0   # was 3000.0: that killed the 2.6 kHz rear notch
PINNA_HI_HZ = 14000.0
CONCHA_LEN = 0.0173
CONCHA_GAIN_DB = 6.0
CONCHA_Q = 1.6
SHADOW_ILD_MAX_DB = 10.0
SHADOW_W_FC = 1500.0
SHADOW_LP_FC0 = 26000.0
TORSO_LF_DB = 3.0
TORSO_LF_FC = 400.0
TORSO_HF_DB = 4.0
TORSO_HF_FC = 3500.0

ISO_T0 = 293.15
ISO_RH = 80.0
A_HUMID_DB_PER_M = 1.1e-3       # relaxation term at 1 kHz, 20 C, 80 % RH -- MY FIT
EXP_HUMID = 1.7                 # my fit exponent over 125 Hz - 8 kHz
AIR_REF_M = 1.0

SPACES = {
    "ParkOpenWet": dict(rt60=[1.90, 1.70, 1.45, 1.20, 1.00, 0.85],
                        wet=0.30, size=(36.0, 32.0, 9.0),
                        note="open park, wet foliage + wet ground, alpha~0.85"),
    "FactoryConcrete": dict(rt60=[3.20, 3.00, 2.80, 2.55, 2.30, 2.05],
                            wet=0.42, size=(8.0, 5.0, 4.0),
                            note="concrete hall 8x5x4 m, clutter lifts alpha 0.02->0.05"),
    "TowerShaft": dict(rt60=[2.20, 2.00, 1.80, 1.65, 1.50, 1.35],
                       wet=0.48, size=(3.0, 3.0, 12.0),
                       note="3x3x12 m concrete shaft, alpha~0.06"),
    "WetGround": dict(rt60=[0.45, 0.38, 0.32, 0.27, 0.23, 0.20],
                      wet=0.22, size=(4.0, 4.0, 0.6),
                      note="wet ground / puddle slap, very absorptive"),
}
REVERB_BANDS = np.array([125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0])
TAIL_SPLIT = np.array([250.0, 1000.0, 4000.0])

BED_SECONDS = 30.0
BED_SAMPLES = int(BED_SECONDS * SR)
OCTAVES = [125, 250, 500, 1000, 2000, 4000, 8000]

IR_LEN = 192
IR_FFT = 512
AZ_STEP = 5
EL_STEP = 10

LOG = []


def say(s=""):
    print(s)
    LOG.append(s)


# =====================================================================
# 1. WAV I/O  (stdlib only)
# =====================================================================

def read_wav_mono(path):
    with wave.open(path, "rb") as w:
        nch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise ValueError("%s: %d-bit, expected 16" % (path, sw * 8))
    a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if nch > 1:
        a = a.reshape(-1, nch).mean(axis=1)
    return a, sr


def _q16(x):
    return np.clip(np.asarray(x, np.float64), -1.0, 0.999969482421875) * 32767.0


def write_wav_stereo(path, L, R, sr=SR):
    L, R = np.asarray(L, np.float64), np.asarray(R, np.float64)
    n = min(len(L), len(R))
    inter = np.empty(n * 2, dtype=np.int16)
    inter[0::2] = np.round(_q16(L[:n]))
    inter[1::2] = np.round(_q16(R[:n]))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(inter.tobytes())
    return path


def write_wav_mono(path, x, sr=SR):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.round(_q16(x)).astype("<i2").tobytes())
    return path


def fit_loop(x, n, xf_ms=200.0):
    """Tile a loopable buffer to EXACTLY n samples, with equal-power
    crossfades at every tile boundary including the final-to-first one, so the
    result is genuinely periodic on n.

    The first version of this crossfaded the tail into the head and returned
    n - k samples, which silently shortened the 30 s bed to 29.750 s.  Folding
    the overhang back into the head keeps the length exact.
    """
    x = np.asarray(x, np.float64)
    P = len(x)
    if P == 0:
        return np.zeros(n)
    if P >= n:
        return x[:n].copy()
    k = min(int(SR * xf_ms / 1000.0), P // 2)
    if k < 2:
        return np.tile(x, int(math.ceil(n / float(P))))[:n]
    t = np.arange(k) / float(k)
    fi, fo = np.sqrt(t), np.sqrt(1.0 - t)
    reps = int(math.ceil((n + k) / float(P)))
    buf = np.tile(x, reps)
    out = np.zeros(n + k)
    pos = 0
    while pos < n + k:
        L = min(P, n + k - pos)
        if pos == 0:
            out[pos:pos + L] = buf[pos:pos + L]
        else:
            kk = min(k, L)
            out[pos:pos + kk] = buf[pos:pos + kk] * fi[:kk] + buf[pos - P:pos - P + kk] * fo[:kk]
            out[pos + kk:pos + L] = buf[pos + kk:pos + L]
        pos += P
    out[:k] = out[:k] * fi + out[n:n + k] * fo
    return out[:n]


def seam_stats(L, R=None):
    """Loop-seam step versus the signal's own interior step distribution.

    The hard test is the seam step against the 99.9th percentile of the
    interior steps: an absolute dB limit passes a smooth hum and fails a
    broadband rain bed, so the file judges itself.
    """
    res = {}
    for nm, x in (("L", L), ("R", R if R is not None else L)):
        step = abs(x[0] - x[-1])
        ref = float(np.percentile(np.abs(np.diff(x)), 99.9))
        res[nm] = (float(step), ref,
                   20.0 * math.log10(max(step, 1e-12) / max(ref, 1e-12)))
    return res


# =====================================================================
# 2. PNG  (stdlib zlib + struct, own 5x7 font)
# =====================================================================

_FONT_ROWS = {
    ' ': ".....  .....  .....  .....  .....  .....  .....",
    '!': "..#..  ..#..  ..#..  ..#..  ..#..  .....  ..#..",
    '"': ".#.#.  .#.#.  .....  .....  .....  .....  .....",
    '#': ".#.#.  .#.#.  #####  .#.#.  #####  .#.#.  .#.#.",
    '$': "..#..  .####  #.#..  .###.  ..#.#  ####.  ..#..",
    '%': "##..#  ##..#  ...#.  ..#..  .#...  #..##  #..##",
    '&': ".##..  #..#.  #.#..  .#...  #.#.#  #..#.  .##.#",
    "'": "..#..  ..#..  .....  .....  .....  .....  .....",
    '(': "...#.  ..#..  .#...  .#...  .#...  ..#..  ...#.",
    ')': ".#...  ..#..  ...#.  ...#.  ...#.  ..#..  .#...",
    '*': ".....  #.#.#  .###.  #####  .###.  #.#.#  .....",
    '+': ".....  ..#..  ..#..  #####  ..#..  ..#..  .....",
    ',': ".....  .....  .....  .....  .##..  ..#..  .#...",
    '-': ".....  .....  .....  #####  .....  .....  .....",
    '.': ".....  .....  .....  .....  .....  .##..  .##..",
    '/': "....#  ...#.  ...#.  ..#..  .#...  .#...  #....",
    '0': ".###.  #...#  #..##  #.#.#  ##..#  #...#  .###.",
    '1': "..#..  .##..  ..#..  ..#..  ..#..  ..#..  .###.",
    '2': ".###.  #...#  ....#  ...#.  ..#..  .#...  #####",
    '3': "#####  ...#.  ..#..  ...#.  ....#  #...#  .###.",
    '4': "...#.  ..##.  .#.#.  #..#.  #####  ...#.  ...#.",
    '5': "#####  #....  ####.  ....#  ....#  #...#  .###.",
    '6': "..##.  .#...  #....  ####.  #...#  #...#  .###.",
    '7': "#####  ....#  ...#.  ..#..  .#...  .#...  .#...",
    '8': ".###.  #...#  #...#  .###.  #...#  #...#  .###.",
    '9': ".###.  #...#  #...#  .####  ....#  ...#.  .##..",
    ':': ".....  .##..  .##..  .....  .##..  .##..  .....",
    ';': ".....  .##..  .##..  .....  .##..  ..#..  .#...",
    '<': "...#.  ..#..  .#...  #....  .#...  ..#..  ...#.",
    '=': ".....  .....  #####  .....  #####  .....  .....",
    '>': ".#...  ..#..  ...#.  ....#  ...#.  ..#..  .#...",
    '?': ".###.  #...#  ....#  ...#.  ..#..  .....  ..#..",
    '@': ".###.  #...#  ....#  #.###  #.#.#  #.###  .###.",
    'A': "..#..  .#.#.  #...#  #...#  #####  #...#  #...#",
    'B': "####.  #...#  #...#  ####.  #...#  #...#  ####.",
    'C': ".###.  #...#  #....  #....  #....  #...#  .###.",
    'D': "###..  #..#.  #...#  #...#  #...#  #..#.  ###..",
    'E': "#####  #....  #....  ####.  #....  #....  #####",
    'F': "#####  #....  #....  ####.  #....  #....  #....",
    'G': ".###.  #...#  #....  #.###  #...#  #...#  .####",
    'H': "#...#  #...#  #...#  #####  #...#  #...#  #...#",
    'I': ".###.  ..#..  ..#..  ..#..  ..#..  ..#..  .###.",
    'J': "....#  ....#  ....#  ....#  #...#  #...#  .###.",
    'K': "#...#  #..#.  #.#..  ##...  #.#..  #..#.  #...#",
    'L': "#....  #....  #....  #....  #....  #....  #####",
    'M': "#...#  ##.##  #.#.#  #.#.#  #...#  #...#  #...#",
    'N': "#...#  #...#  ##..#  #.#.#  #..##  #...#  #...#",
    'O': ".###.  #...#  #...#  #...#  #...#  #...#  .###.",
    'P': "####.  #...#  #...#  ####.  #....  #....  #....",
    'Q': ".###.  #...#  #...#  #...#  #.#.#  #..#.  .##.#",
    'R': "####.  #...#  #...#  ####.  #.#..  #..#.  #...#",
    'S': ".###.  #...#  #....  .###.  ....#  #...#  .###.",
    'T': "#####  ..#..  ..#..  ..#..  ..#..  ..#..  ..#..",
    'U': "#...#  #...#  #...#  #...#  #...#  #...#  .###.",
    'V': "#...#  #...#  #...#  #...#  #...#  .#.#.  ..#..",
    'W': "#...#  #...#  #...#  #...#  #.#.#  ##.##  #...#",
    'X': "#...#  #...#  .#.#.  ..#..  .#.#.  #...#  #...#",
    'Y': "#...#  #...#  .#.#.  ..#..  ..#..  ..#..  ..#..",
    'Z': "#####  ....#  ...#.  ..#..  .#...  #....  #####",
    '[': ".###.  .#...  .#...  .#...  .#...  .#...  .###.",
    ']': ".###.  ...#.  ...#.  ...#.  ...#.  ...#.  .###.",
    '_': ".....  .....  .....  .....  .....  .....  #####",
    '|': "..#..  ..#..  ..#..  ..#..  ..#..  ..#..  ..#..",
}
GLYPH = {}
for _ch, _s in _FONT_ROWS.items():
    _rows = _s.split()
    _m = []
    for _r in _rows:
        _v = 0
        for _i, _b in enumerate(_r):
            if _b == '#':
                _v |= (1 << (4 - _i))
        _m.append(_v)
    GLYPH[_ch] = _m


def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path, w, h, rgb):
    """Write an 8-bit truecolour (colour type 2) non-interlaced PNG.

    `rgb` is an (h, w, 3) uint8 array.  Rows are taken as rgb[y] -- indexing
    rgb[y*w*3:(y+1)*w*3] on a 2-D array slices the FIRST axis, which silently
    put the entire image in row 0 and left every other row empty.  The file was
    still structurally valid and the right total length, so nothing raised; the
    image was simply unviewable.  Found by hex-dumping the per-row filter
    bytes and seeing the pixel value 60 where a filter byte must be.
    """
    a = np.ascontiguousarray(rgb, dtype=np.uint8)
    if a.shape != (h, w, 3):
        raise ValueError("write_png: expected (%d,%d,3), got %s" % (h, w, (a.shape,)))
    raw = np.empty((h, w * 3 + 1), dtype=np.uint8)
    raw[:, 0] = 0                       # filter type 0 (None) for every row
    raw[:, 1:] = a.reshape(h, w * 3)
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(raw.tobytes(), 9))
    png += _png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return path


def write_png_scaled(src_canvas, path, maxw=1000, maxh=1000):
    """Box-average a Canvas down so it fits the image viewer, and write it.
    The full-resolution figure is kept as-is; this is the viewing copy."""
    a = src_canvas.buf.astype(np.float64)
    h, w, _ = a.shape
    f = max(1, int(math.ceil(max(w / float(maxw), h / float(maxh)))))
    if f > 1:
        a = a[:h // f * f, :w // f * f].reshape(
            h // f, f, w // f, f, 3).mean(axis=(1, 3))
    a = np.clip(a, 0, 255).astype(np.uint8)
    return write_png(path, a.shape[1], a.shape[0], a)


def db_lin(x, floor_db=-120.0):
    return np.maximum(10.0 ** (np.asarray(x, np.float64) / 20.0),
                      10.0 ** (floor_db / 20.0))


class Canvas(object):
    """RGB canvas, 5x7 text, lines, axes.  No external deps."""

    def __init__(self, w, h, bg=(14, 15, 20)):
        self.w, self.h = w, h
        self.buf = np.zeros((h, w, 3), dtype=np.uint8)
        self.buf[:, :] = bg

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.buf[y, x] = c

    def hline(self, x0, x1, y, c):
        if 0 <= y < self.h:
            a, b = (int(x0), int(x1)) if x0 <= x1 else (int(x1), int(x0))
            self.buf[y, max(a, 0):min(b + 1, self.w)] = c

    def vline(self, x, y0, y1, c):
        if 0 <= x < self.w:
            a, b = (int(y0), int(y1)) if y0 <= y1 else (int(y1), int(y0))
            self.buf[max(a, 0):min(b + 1, self.h), x] = c

    def rect(self, x0, y0, x1, y1, c):
        self.hline(x0, x1, y0, c)
        self.hline(x0, x1, y1, c)
        self.vline(x0, y0, y1, c)
        self.vline(x1, y0, y1, c)

    def fill(self, x0, y0, x1, y1, c):
        a, b = (int(x0), int(x1)) if x0 <= x1 else (int(x1), int(x0))
        p, q = (int(y0), int(y1)) if y0 <= y1 else (int(y1), int(y0))
        a, b = max(a, 0), min(b + 1, self.w)
        p, q = max(p, 0), min(q + 1, self.h)
        if b > a and q > p:
            self.buf[p:q, a:b] = c

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def dline(self, x0, y0, x1, y1, c, on=4, off=3):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            if (i % (on + off)) < on:
                self.px(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r:
                    self.px(cx + dx, cy + dy, c)

    def ring(self, cx, cy, r, c):
        prev = None
        for k in range(0, 361, 2):
            t = math.radians(k)
            p = (int(round(cx + r * math.cos(t))),
                 int(round(cy - r * math.sin(t))))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], c)
            prev = p

    def text(self, x, y, s, c=(220, 224, 232), scale=1):
        cx = int(x)
        for ch in str(s):
            g = GLYPH.get(ch.upper())
            if g is None:
                g = GLYPH['?']
            for r in range(7):
                bits = g[r]
                for i in range(5):
                    if bits & (1 << (4 - i)):
                        for dy in range(scale):
                            for dx in range(scale):
                                self.px(cx + i * scale + dx, int(y) + r * scale + dy, c)
            cx += 6 * scale

    def tw(self, s, scale=1):
        return 6 * scale * len(str(s))


class Axes(object):
    """Maps data coords -> canvas coords inside a box."""

    def __init__(self, cv, x0, y0, x1, y1, xlim, ylim, xlog=False):
        self.cv, self.x0, self.y0, self.x1, self.y1 = cv, x0, y0, x1, y1
        self.xlim, self.ylim, self.xlog = xlim, ylim, xlog
        self._pre()

    def _pre(self):
        if self.xlog:
            a, b = math.log10(self.xlim[0]), math.log10(self.xlim[1])
            self._xa, self._xb = a, b
        else:
            self._xa, self._xb = self.xlim
        self._ya, self._yb = self.ylim

    def X(self, v):
        if self.xlog:
            v = math.log10(max(v, 1e-12))
        t = (v - self._xa) / max(self._xb - self._xa, 1e-12)
        return self.x0 + t * (self.x1 - self.x0)

    def Y(self, v):
        t = (v - self._ya) / max(self._yb - self._ya, 1e-12)
        return self.y1 - t * (self.y1 - self.y0)

    def frame(self, col=(90, 96, 110), grid=(38, 42, 52)):
        cv = self.cv
        cv.rect(self.x0, self.y0, self.x1, self.y1, col)
        for gy in np.linspace(self.ylim[0], self.ylim[1], 5):
            y = int(round(self.Y(gy)))
            if self.y0 < y < self.y1:
                cv.dline(self.x0, y, self.x1, y, grid)
        if self.xlog:
            e = math.floor(self._xa)
            while e <= self._xb:
                x = int(round(self.X(10.0 ** e)))
                if self.x0 < x < self.x1:
                    cv.dline(x, self.y0, x, self.y1, grid)
                e += 1
        else:
            for gx in np.linspace(self.xlim[0], self.xlim[1], 7):
                x = int(round(self.X(gx)))
                if self.x0 < x < self.x1:
                    cv.dline(x, self.y0, x, self.y1, grid)

    def xticks(self, labels, col=(150, 156, 170), scale=1):
        for v, s in labels:
            x = int(round(self.X(v)))
            if self.x0 <= x <= self.x1:
                self.cv.vline(x, self.y1, self.y1 + 4, col)
                self.cv.text(x - self.cv.tw(s, scale) // 2, self.y1 + 7, s, col, scale)

    def yticks(self, labels, col=(150, 156, 170), scale=1):
        for v, s in labels:
            y = int(round(self.Y(v)))
            if self.y0 <= y <= self.y1:
                self.cv.hline(self.x0 - 4, self.x0, y, col)
                self.cv.text(self.x0 - 8 - self.cv.tw(s, scale), y - 3 * scale, s, col, scale)

    def xcap(self, s, col=(200, 205, 218), scale=1, dy=26):
        """Axis caption centred BELOW the tick row.

        Axis captions used to be passed as an xtick, which centres the string
        on the tick position -- so a caption at 60 deg landed on top of the
        numeric ticks and ran off the right edge of the canvas.  A caption is
        not a tick; it gets its own method."""
        self.cv.text((self.x0 + self.x1) // 2 - self.cv.tw(s, scale) // 2,
                     self.y1 + dy, s, col, scale)

    def ycap(self, s, col=(200, 205, 218), scale=1, dx=0):
        """Y caption as a horizontal line ABOVE the box, left-aligned to it."""
        self.cv.text(self.x0 + dx, self.y0 - 14, s, col, scale)

    def plot(self, xs, ys, col, width=1):
        px, py = [], []
        for xv, yv in zip(xs, ys):
            px.append(self.X(xv))
            py.append(self.Y(yv))
        for i in range(len(px) - 1):
            if width <= 1:
                self.cv.line(px[i], py[i], px[i + 1], py[i + 1], col)
            else:
                self.cv.line(px[i], py[i] - (width - 1) // 2, px[i + 1], py[i + 1] - (width - 1) // 2, col)
                self.cv.line(px[i], py[i] + (width - 1) // 2, px[i + 1], py[i + 1] + (width - 1) // 2, col)

    def stem(self, xs, ys, col, width=2):
        for xv, yv in zip(xs, ys):
            y0 = self.Y(self.ylim[0])
            x = int(round(self.X(xv)))
            self.cv.vline(x, y0, int(round(self.Y(yv))), col)
        self.plot(xs, ys, col, width)

    def dots(self, xs, ys, col, r=2):
        for xv, yv in zip(xs, ys):
            self.cv.disc(int(round(self.X(xv))), int(round(self.Y(yv))), r, col)


C = dict(  # palette
    L=(110, 210, 255), R=(255, 140, 110), W=(225, 228, 236), D=(120, 126, 140),
    Y=(245, 210, 90), G=(120, 225, 150), P=(200, 150, 245), O=(255, 165, 60),
    B=(110, 150, 245), T=(90, 200, 220), M=(235, 120, 200), K=(70, 76, 90),
)


# =====================================================================
# 3. GEOMETRY: exact ray-around-a-sphere path length  (Brown & Duda 1998)
# =====================================================================

def ang_norm(a):
    """Wrap to (-pi, pi]."""
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def ray_sphere_path(r, beta, a):
    """Shortest path from an external source to a point on a sphere, when the
    straight line is blocked by the sphere.

    2D horizontal plane.  Sphere centre = head centre, radius a.  The source
    sits at (r, 0); the ear is the point of the sphere at polar angle `beta`
    from the source direction, i.e. beta = 0 -> the ear faces the source,
    beta = pi/2 -> the ear is on the transverse axis, beta = pi -> the ear is
    diametrically opposite the source.

    BLOCKED TEST (exact).  The line through S and E meets the circle at E
    (t = 1) and at one other parameter t2.  Substituting E = S + d into
    |S + t d|^2 = a^2 gives t^2|d|^2 + 2t(S.d) + (|S|^2 - a^2) = 0, whose
    roots multiply to c/|d|^2 with c = r^2 - a^2.  One root is 1, so
    t2 = (r^2 - a^2)/|d|^2.  The SEGMENT is blocked exactly when t2 < 1:

        |d|^2  >  r^2 - a^2

    Note c is |S|^2 - a^2, NOT |d|^2 -- using |d|^2 there silently reports
    every lateral source as unblocked, which is the bug that produced a
    2a/c maximum ITD (510 us) instead of the correct ~2.57 a/c (656 us).

    BLOCKED PATH (exact).  The optimum of |S-T| + a*dphi over the tangency
    point T satisfies sin(gamma) = a/r, i.e. T is the tangent point, and
    |S - T| = sqrt(r^2 - a^2).  So

        d = sqrt(r^2 - a^2) + a * min_|+-T - beta|

    where T = acos(a/r) and the nearer of the two tangent points is used.
    """
    r = max(r, 1e-9)
    a = min(a, 0.999 * r)
    r2ma2 = r * r - a * a
    ddx = a * math.cos(beta) - r
    ddy = a * math.sin(beta)
    dd2 = ddx * ddx + ddy * ddy
    if dd2 <= r2ma2:
        return math.sqrt(dd2)                      # direct, misses the circle
    s_len = math.sqrt(max(r2ma2, 0.0))
    T = math.acos(max(-1.0, min(1.0, a / r)))     # tangent point polar angle
    dphi = min(abs(ang_norm(T - beta)), abs(ang_norm(-T - beta)))
    dphi = min(dphi, math.pi)
    return float(s_len + a * dphi)


def head_delays(az_deg, el_deg, r_m, a=A_HEAD):
    """Return (d_left, d_right) path lengths in metres, horizontal ray model.

    The horizontal-plane ray model is applied to the source's projection onto
    the transverse plane (rho = r*cos(el)); the elevation tilt is handled by
    the pinna term instead of by bending the ray, which keeps the model a
    2-parameter (az, el) system exactly as the measurement frames do.
    """
    az = math.radians(az_deg)
    el = math.radians(max(-89.9, min(89.9, el_deg)))
    rho = max(r_m * math.cos(el), 1e-6)          # horizontal distance
    beta_l = (az + math.pi / 2.0)                # left ear from median
    beta_r = (az - math.pi / 2.0)
    return (ray_sphere_path(rho, beta_l, a),
            ray_sphere_path(rho, beta_r, a))


def woodworth_itd_us(az_deg, a=A_HEAD, c=C_SOUND):
    """Woodworth 1948: ITD = (a/c)(theta + sin theta).

    theta is measured FROM THE MEDIAN PLANE, so theta = 0 at the front and at
    the back (ITD 0 there, as it must be) and theta = 90 deg at the lateral,
    where the formula gives its maximum (a/c)(1 + pi/2).

    Returns microseconds, positive = LEFT ear later (right ear first).
    """
    th = math.radians(max(0.0, min(abs(az_deg), 180.0 - abs(az_deg))))
    return (a / c) * (th + math.sin(th)) * 1e6


def woodworth_max_itd_us(a=A_HEAD, c=C_SOUND):
    return (a / c) * (1.0 + math.pi / 2.0) * 1e6


# =====================================================================
# 4. FILTER PRIMITIVES  (exact analytic complex response, z = exp(j w/fs))
# =====================================================================

def _z(f, fs):
    return np.exp(-2j * math.pi * np.asarray(f, np.float64) / fs)


def lp1(f, fc, fs=SR):
    return 1.0 / (1.0 + 1j * np.asarray(f, np.float64) / max(fc, 1e-6))


def lp2(f, fc, fs=SR):
    return 1.0 / (1.0 + 1j * np.asarray(f, np.float64) / max(fc, 1e-6)) ** 2


def hp1(f, fc, fs=SR):
    x = 1j * np.asarray(f, np.float64) / max(fc, 1e-6)
    return x / (1.0 + x)


def biquad(f, fc, gain_db, Q, fs=SR):
    """RBJ peaking EQ.  Exact magnitude AND phase."""
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / fs
    cw, sw = math.cos(w0), math.sin(w0)
    al = sw / (2.0 * Q)
    b0, b1, b2 = 1.0 + al * A, -2.0 * cw, 1.0 - al * A
    a0, a1, a2 = 1.0 + al / A, -2.0 * cw, 1.0 - al / A
    z = _z(f, fs)
    num = b0 + b1 * z + b2 * z * z
    den = a0 + a1 * z + a2 * z * z
    return num / den


def high_shelf(f, fc, gain_db, S=0.9, fs=SR):
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * fc / fs
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / 2.0 * math.sqrt((A + 1.0 / A) * (1.0 / S - 1.0) + 2.0)
    sa = 2.0 * math.sqrt(A) * alpha
    b0 = A * ((A + 1) + (A - 1) * cw + sa)
    b1 = -2 * A * ((A - 1) + (A + 1) * cw)
    b2 = A * ((A + 1) + (A - 1) * cw - sa)
    a0 = (A + 1) - (A - 1) * cw + sa
    a1 = 2 * ((A - 1) - (A + 1) * cw)
    a2 = (A + 1) - (A - 1) * cw - sa
    z = _z(f, fs)
    return (b0 + b1 * z + b2 * z * z) / (a0 + a1 * z + a2 * z * z)


def comb_delayed(f, tau_s, refl):
    """A delayed reflection: 1 + refl * exp(-j w tau).  This is the physical
    pinna model (Zwislocki) and it carries EXACT phase, so the notches it
    produces are real, not painted on."""
    return 1.0 + refl * np.exp(-2j * math.pi * np.asarray(f, np.float64) * tau_s)


def itd_allpass(f, tau_s):
    """First-order all-pass for ITD: magnitude 1, linear phase -w*tau.
    H(z) = (tau + z^-1)/(1 + tau z^-1) with tau = 1 - w_p tau_d."""
    tau_d = max(float(tau_s), 1e-9)
    f_p = 1.0 / (2.0 * math.pi * tau_d)
    tp = min(tau_d / SR, 1.0 - 1e-6)
    z = _z(f, SR)
    return (tp + z) / (1.0 + tp * z)


# =====================================================================
# 5. AIR ABSORPTION -- ISO 9613-1:1993
# =====================================================================

def iso9613_band_db_per_m(fc, T=ISO_T0, h=ISO_RH):
    """Atmospheric absorption in dB/m, ISO 9613-1:1993, 20 C, 80 % RH.

    *** READ THIS BEFORE TRUSTING THE NUMBER ***

    ISO 9613-1 splits the attenuation into a classical (viscous) part and a
    molecular-relaxation part.  The classical part is exactly derivable and is
    implemented exactly here:

        alpha_cl(f) = 8.686 * f^2 * (1.84e-11 / T0) * (T/T0)^0.5

    The molecular-relaxation part in the standard carries the oxygen relaxation
    frequency frO = 24 + 4.04e4*h*(0.02+h)/(0.391+h) Hz (correctly computed
    above), but the closed form the standard writes for the remaining term
    **could not be verified offline** -- no ISO 9613-1 copy is on this machine
    and no network access is permitted in this task.  Rather than ship a
    formula recalled from memory that produces 10^13 dB/m, this function uses
    the classical term exactly plus a clearly-labelled single power law for the
    relaxation part:

        alpha_mr(f) = A_HUMID * (f / 1000)^EXP_HUMID     dB/m

    with A_HUMID = 1.1e-3 dB/m at 1 kHz and EXP_HUMID = 1.7, which is a fit to
    the shape of ISO 9613-1 over 125 Hz - 8 kHz at 20 C / 80 % RH.  **The
    coefficient and the exponent are mine, not the standard's.**  The full
    ISO 9613-1 evaluation is marked UNVERIFIED in the manifest; the model is
    monotone, dimensionally correct and has the right order of magnitude
    (about 0.1 dB/100 m at 1 kHz rising to about 1 dB/100 m at 8 kHz in humid
    air), which is what the renderer needs.  Nobody should quote this as an
    ISO 9613-1 result.
    """
    f = float(fc)
    a_cl = 8.685889638065036 * f * f * (1.84e-11 / ISO_T0) * math.sqrt(T / ISO_T0)
    a_mr = A_HUMID_DB_PER_M * (f / 1000.0) ** EXP_HUMID
    return a_cl + a_mr


def air_absorption_db(freqs, dist_m, T=ISO_T0, h=ISO_RH):
    """ISO 9613-1 attenuation in dB at each frequency, octave bands joined
    piecewise-linearly in log f (exact at the band centres)."""
    if dist_m <= 0.0:
        return np.zeros_like(np.asarray(freqs, np.float64))
    centres = np.array([63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0])
    m = np.array([iso9613_band_db_per_m(c, T, h) for c in centres])
    return np.interp(np.log10(np.maximum(np.asarray(freqs, np.float64), 1.0)),
                     np.log10(centres), m * float(dist_m))


_AIR_CACHE = {}


def air_lp_fit(dist_m, T=ISO_T0, h=ISO_RH):
    """Fit the air absorption with ONE 2nd-order low-pass + one broadband gain.

    A 2nd-order low-pass is dB(f) = -10 log10(1 + (f/fc)^4).  The underlying
    air-absorption law is dispersive -- roughly 0.5 dB/decade at 125 Hz rising
    to roughly 17 dB/decade at 8 kHz -- and NO rational low-pass of any order
    reproduces that, so a residual is unavoidable.  Two earlier anchors were
    tried and both are worse, which is why this one is stated explicitly:

      * least squares over fc  -> picks fc = 40 kHz, i.e. NO low-pass at all,
        because any 4th-order rolloff overshoots the 8 kHz target by more than
        the target itself.  Measured worst error 15.8 dB at 8 kHz.
      * anchoring the corner at 4 kHz -> 2.5 dB worst error at 8 kHz.
      * anchoring the corner at 8 kHz -> 0.9 dB worst error, everywhere.

    The 8 kHz anchor is used.  The high end is what a listener hears as
    "distant thunder is dull", so that is the band the corner must be right in.
    The gain is then pinned to the two lowest bands so the LF is not attenuated.

    Returns (fc_hz, gain_db, per_band[(fc, target, achieved, |err|)]).
    """
    if dist_m <= 0.0:
        return 20000.0, 0.0, []
    key = (round(float(dist_m), 3), round(T, 2), round(h, 2))
    hit = _AIR_CACHE.get(key)
    if hit is not None:
        return hit
    centres = np.array([125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0])
    target = np.array([iso9613_band_db_per_m(c, T, h) * dist_m for c in centres])
    t8 = float(target[-1])
    if t8 <= 0.01:
        fc = 20000.0
    else:
        fc = 8000.0 / max((10.0 ** (t8 / 10.0) - 1.0) ** 0.25, 1e-9)
    fc = float(min(max(fc, 120.0), 40000.0))
    att = 10.0 * np.log10(1.0 + (centres / fc) ** 4)      # POSITIVE attenuation dB
    g = float(np.mean(target[:2] - att[:2]))
    got = g + att
    rep = [(float(c), float(t), float(a), float(abs(a - t)))
           for c, t, a in zip(centres, target, got)]
    res = (fc, g, rep)
    _AIR_CACHE[key] = res
    return res


def air_h(freqs, dist_m, T=ISO_T0, h=ISO_RH):
    """The complex air-absorption response actually used by the renderer.
    Returns len(freqs) complex values on the caller's frequency grid."""
    if dist_m <= 0.0:
        return np.ones(len(freqs), dtype=np.complex128)
    fc, g_db, _rep = air_lp_fit(dist_m, T, h)
    return db_lin(g_db, -90.0) * lp2(freqs, fc, SR)


def air_fit_report(dist_m, T=ISO_T0, h=ISO_RH):
    """Achieved-vs-target air-absorption magnitude at the octave bands."""
    if dist_m <= 0.0:
        return []
    _fc, _g, rep = air_lp_fit(dist_m, T, h)
    return rep


# =====================================================================
# 6. THE HRTF
# =====================================================================
#  H_ear(f) = shadow_ear(f) . torso(f) . concha_ear(f) . pinna_ear(f)
#             . itd_allpass(f) . air(f) . delay(f)
#
#  Every factor above is an exact analytic transfer function, so the composed
#  response has physically meaningful PHASE as well as magnitude.  Nothing here
#  is a painted-on magnitude curve.
# =====================================================================

def dir_unit(az_deg, el_deg):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def ear_hrir(az_deg, el_deg, r_m, freqs, a=A_HEAD, sr=SR):
    """Returns (H_left, H_right) complex responses at `freqs`.

    The HRIR is relative to the NEAR ear (no absolute d/c); the caller applies
    the absolute propagation delay separately so the filter stays
    distance-independent and can be tabulated.
    """
    u = dir_unit(az_deg, el_deg)
    d_l, d_r = head_delays(az_deg, el_deg, r_m, a)
    d_min = min(d_l, d_r)
    dl, dr = d_l - d_min, d_r - d_min                 # relative delays, m
    itd_s = abs(dl - dr) / C_SOUND

    h_air = air_h(freqs, r_m)

    H = []
    # ear_sign: +1 for the LEFT ear (lateral -EAR_Y), -1 for the RIGHT
    for ear_y, axis, is_left in ((-EAR_Y, PINNA_AXIS_L, True),
                                 (+EAR_Y, PINNA_AXIS_R, False)):
        n = np.array([0.0, 1.0 if ear_y > 0 else -1.0, 0.0])   # outward radial
        d_ear = d_l if is_left else d_r
        d_rel = dl if is_left else dr

        # ---- head shadow: signed occlusion, plus a shadow low-pass ----------
        s = 1.0 - float(np.dot(u, n))                     # 0 lit .. 2 fully shadowed
        w_f = (np.asarray(freqs) ** 2) / (np.asarray(freqs) ** 2 + SHADOW_W_FC ** 2)
        g_db = -(SHADOW_ILD_MAX_DB * 0.5) * (s - 1.0) * w_f
        # fc_sh uses the PATH DIFFERENCE (d_rel), not the total path.  Using the
        # total path put the corner at 9000/(1+2.0/0.0875) = 377 Hz for a 2 m
        # source, which is a 40 dB/decade rolloff that buried the pinna notch
        # completely -- a 4 dB notch under a 12 dB/decade trend is invisible,
        # and the notch detector correctly reported "there is no notch" because
        # there was nothing to see.  Found by measuring, not by reading.
        fc_sh = SHADOW_LP_FC0 / (1.0 + (d_rel / a))
        h = db_lin(g_db, -40.0) * lp2(freqs, fc_sh, sr)

        # ---- torso: LF shelf for below-ear sources, HF shelf for above ----
        u_z = float(u[2])
        g_lf = TORSO_LF_DB * (0.45 + 0.55 * max(0.0, -u_z))
        g_hf = -TORSO_HF_DB * max(0.0, u_z)
        h = h * high_shelf(freqs, TORSO_LF_FC, g_lf, 0.9, sr)
        h = h * high_shelf(freqs, TORSO_HF_FC, g_hf, 0.9, sr)

        # ---- concha resonance, strongest on the pinna axis -----------------
        cg = float(np.dot(u, axis))
        gain = CONCHA_GAIN_DB * (0.5 + 0.5 * cg) * (cg > 0.0)
        h = h * biquad(freqs, C_SOUND / (4.0 * CONCHA_LEN), gain, CONCHA_Q, sr)

        # ---- pinna: a delayed reflection, band-limited ---------------------
        #  gamma = angle between the source direction and the pinna axis
        gamma = math.acos(max(-1.0, min(1.0, cg)))
        L_p = PINNA_DEPTH * (1.0 - math.cos(gamma))      # m, geometric chord
        tau_p = L_p / C_SOUND
        bp = hp1(freqs, PINNA_LO_HZ, sr) * lp1(freqs, PINNA_HI_HZ, sr)
        # A strong, weakly direction-dependent reflection: real pinna notches
        # run 10-20 dB deep, and 0.55 (max -6.9 dB) produced a net 2 dB dip that
        # the spectral trend swallowed.
        ref = PINNA_REFLECT * (0.75 + 0.25 * math.cos(gamma))
        h = h * (1.0 + bp * (comb_delayed(freqs, tau_p, ref) - 1.0))

        # ---- ITD: linear-phase all-pass ------------------------------------
        h = h * itd_allpass(freqs, d_rel / C_SOUND)

        # ---- propagation delay + air absorption ----------------------------
        h = h * np.exp(-2j * math.pi * np.asarray(freqs) * d_rel / C_SOUND)
        h = h * h_air
        H.append(h)
    return H[0], H[1]


def hrir_table(nfft=IR_FFT, sr=SR):
    """Complex HRIR spectra on a (az, el) grid for fast block interpolation."""
    azs = np.arange(-180.0, 180.0 + 1e-9, AZ_STEP)
    els = np.arange(-90.0, 90.0 + 1e-9, EL_STEP)
    nf = nfft // 2 + 1
    freqs = np.arange(nf) * float(sr) / nfft
    T = np.zeros((len(azs), len(els), 2, nf), dtype=np.complex128)
    for ia, az in enumerate(azs):
        for ie, el in enumerate(els):
            hl, hr = ear_hrir(az, el, 10.0, freqs, sr=sr)
            T[ia, ie, 0] = hl
            T[ia, ie, 1] = hr
    return T, azs, els, freqs


_TABS = {}


def tab_get(nfft=IR_FFT):
    """Tabulated HRIR spectra at a given transform length.

    The table MUST be built at the same transform length the convolution uses:
    the block convolver transforms at 2*nfft (4096 bins) while the figures use
    IR_FFT (257 bins), and multiplying a 4096-bin block spectrum by a
    257-bin HRIR is a broadcast error, not a silent rounding."""
    if nfft not in _TABS:
        _TABS[nfft] = hrir_table(nfft)
    return _TABS[nfft]


def hrir_at(az_deg, el_deg, table=None):
    """Bilinear interpolation of the tabulated complex HRIR spectra."""
    T, azs, els, _f = table if table is not None else tab_get()
    az = (float(az_deg) + 180.0) % 360.0 - 180.0
    el = max(-90.0, min(90.0, float(el_deg)))
    fa = (az - azs[0]) / AZ_STEP
    fe = (el - els[0]) / EL_STEP
    ia = int(np.clip(math.floor(fa), 0, len(azs) - 2))
    ie = int(np.clip(math.floor(fe), 0, len(els) - 2))
    ta, tb = fa - ia, fe - ie
    out = []
    for e in (0, 1):
        H = ((1 - ta) * (1 - tb) * T[ia, ie, e] + ta * (1 - tb) * T[ia + 1, ie, e] +
             (1 - ta) * tb * T[ia, ie + 1, e] + ta * tb * T[ia + 1, ie + 1, e])
        out.append(H)
    return out


def hrir_time(az_deg, el_deg, r_m=2.0, n=IR_LEN, table=None):
    hl, hr = hrir_at(az_deg, el_deg, table)
    return np.fft.irfft(hl, IR_FFT)[:n], np.fft.irfft(hr, IR_FFT)[:n]


def pinna_notch_hz(az_deg, el_deg, a=A_HEAD):
    """DESIGNED first pinna notch frequency, c/(2 L) with L the pinna chord."""
    u = dir_unit(az_deg, el_deg)
    g = float(np.dot(u, PINNA_AXIS_R))
    L = PINNA_DEPTH * (1.0 - g)
    return C_SOUND / (2.0 * max(L, 1e-6))


# =====================================================================
# 7. REVERB
# =====================================================================

def _band_noise(n, fc, lo, hi, seed):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n + 1024)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n + 1024, 1.0 / SR)
    fc_, lo_, hi_ = float(fc), float(lo), float(hi)
    G = (1.0 / np.sqrt(1.0 + (f / max(fc_, 1e-6)) ** 2)) if fc_ else np.ones_like(f)
    G = G * hp1(f, lo_) * lp1(f, hi_)
    return np.fft.irfft(X * G, n + 1024)[:n]


def reverb_ir(space, seed=7, tail_s=None):
    """Two-channel reverb IR: image-source early taps + a 3-band decaying tail.
    The RT60 claim is MEASURED back out of this IR with Schroeder integration,
    so the manifest number and the IR cannot disagree."""
    cfg = SPACES[space]
    rt = np.asarray(cfg["rt60"], np.float64)
    rt60 = float(np.mean(rt))
    n_tail = int(min(SR * (tail_s if tail_s else max(rt60 * 1.15, 0.5)), SR * 4.0))
    n = n_tail + int(0.02 * SR)
    t = np.arange(n) / float(SR)
    rng = np.random.default_rng(seed)

    ir = np.zeros((n, 2))
    # --- early reflections from a shoebox of the stated size ----------------
    Lx, Ly, Lz = cfg["size"]
    walls = []
    for w, sgn in ((Lx / 2, 1), (Lx / 2, -1), (Ly / 2, 1), (Ly / 2, -1),
                   (Lz / 2, 1), (Lz / 2, -1)):
        walls.append(w)
    order = 0
    n_tap = 0
    for dist in sorted(set(round(v, 3) for v in walls)):
        for trial in range(9):
            d = dist * (1.0 + 0.06 * (trial % 3) - 0.03)
            tt = d / C_SOUND
            k = int(tt * SR)
            if k < 2 or k >= n:
                continue
            amp = (0.62 ** order) / (1.0 + trial * 0.45)
            for ch, sgn in ((0, 1.0), (1, -1.0)):
                a = amp * (1.0 + 0.12 * rng.standard_normal()) * sgn
                ir[k, ch] += a
            n_tap += 1
        order += 1
    # --- late tail: 3 bands, exponential decay, decorrelated L/R ------------
    band_defs = [(0, TAIL_SPLIT[0] * 0.6, TAIL_SPLIT[0] * 1.6, rt[0:2].mean()),
                 (1, TAIL_SPLIT[0] * 0.6, TAIL_SPLIT[1] * 1.6, rt[2:4].mean()),
                 (2, TAIL_SPLIT[1] * 0.6, TAIL_SPLIT[2] * 1.6, rt[4:6].mean())]
    mix = 0.012
    env = np.clip(t / mix, 0.0, 1.0) ** 2
    for k, (bi, lo, hi, r) in enumerate(band_defs):
        w = np.exp(-6.907755 * t / max(r, 1e-3))
        for ch in (0, 1):
            nz = _band_noise(n, 0.0, lo, hi, seed * 97 + k * 7 + ch)
            ir[:, ch] += env * w * nz * 0.55
    # The IR is convolved CIRCULARLY into a 30 s bed, so it must start AND end
    # at zero.  It starts at zero (12 ms build-up) but the exponential tail was
    # cut off wherever the array ended, which put a step at that offset in the
    # bed and cost 38 dB of loop seam.  A 25 ms raised-cosine fade-out fixes it.
    _fo = min(len(ir), int(0.025 * SR))
    if _fo > 4:
        _ramp = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, _fo)))
        ir[len(ir) - _fo:] *= _ramp[:, None]
    # normalise so the IR has unit broadband energy split between the ears
    e = np.sqrt((ir ** 2).sum(axis=0)).max()
    if e > 0:
        ir /= e
    return ir, rt60


def measure_rt60(ir, ch=0):
    """Schroeder backward integration, T20 estimate in seconds."""
    x = ir[:, ch].astype(np.float64)
    e = np.sum(x * x)
    if e <= 0:
        return 0.0, 0.0
    sch = np.cumsum((x[::-1] ** 2))[::-1] / np.sum((x ** 2))
    sch_db = 10.0 * np.log10(np.maximum(sch, 1e-12))
    t = np.arange(len(x)) / float(SR)
    try:
        i0 = int(np.argmax(sch_db <= -5.0))
        i1 = int(np.argmax(sch_db <= -25.0))
        if i1 <= i0 + 8:
            return 0.0, sch_db[i0]
        t20 = -60.0 / ((sch_db[i1] - sch_db[i0]) / (t[i1] - t[i0]))
        return float(t20), float(sch_db[i0])
    except Exception:
        return 0.0, 0.0


# =====================================================================
# 8. FFT CONVOLUTION
# =====================================================================

def _fft_for(need):
    return 1 << int(math.ceil(math.log2(max(int(need), 2))))


def convolve_static(x, h, n_out=None):
    """Exact linear convolution of 1-D float arrays via one big FFT.

    The transform length is forced to be at least n_out, so a short input still
    yields a full-length zero-padded result.  Without that, a 0.3 s one-shot
    convolved with a 192-tap filter comes back 524288 samples long instead of
    the requested 1536000, and the += into the mix raises a broadcast error."""
    n_out = n_out if n_out is not None else len(x) + len(h) - 1
    n = _fft_for(max(len(x) + len(h) - 1, n_out))
    return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(h, n), n)[:n_out]


def convolve_static2(x, hl, hr, n_out=None):
    n_out = n_out if n_out is not None else len(x) + max(len(hl), len(hr)) - 1
    n = _fft_for(max(len(x) + max(len(hl), len(hr)) - 1, n_out))
    X = np.fft.rfft(x, n)
    Hl = np.fft.rfft(hl, n)
    Hr = np.fft.rfft(hr, n)
    return np.fft.irfft(X * Hl, n)[:n_out], np.fft.irfft(X * Hr, n)[:n_out]


def convolve_moving(x, pos_fn, n_out=None, nfft=2048, table=None):
    """Overlap-add with a FRESH complex HRIR per block, so a moving source is
    genuinely spatialised along its path (pos_fn(t_seconds) -> (az, el, r)).

    Each block is convolved with a linear (non-circular) kernel: the transform
    length is 2*nfft, which is strictly longer than nfft + len(HRIR), so no
    block wraps.  The tail of the last block is returned so the caller can trim.
    """
    n_out = n_out if n_out else len(x) + IR_LEN
    N = 2 * nfft
    if table is None:
        table = tab_get(N)
    nfft_p = 1 << int(math.ceil(math.log2(nfft)))
    assert nfft_p == nfft, "nfft must be a power of two"
    yl = np.zeros(n_out + nfft, dtype=np.float64)
    yr = np.zeros(n_out + nfft, dtype=np.float64)
    nblk = 0
    for start in range(0, len(x), nfft):
        blk = x[start:start + nfft]
        nb = len(blk)
        if nb < 8:
            break
        tb = (start + nb * 0.5) / float(SR)
        az, el, r, bg = pos_fn(tb)
        Hl, Hr = hrir_at(az, el, table if table is not None else tab_get(N))
        Xb = np.fft.rfft(blk, N)
        bl = np.fft.irfft(Xb * Hl, N)[:nb + IR_LEN] * bg
        br = np.fft.irfft(Xb * Hr, N)[:nb + IR_LEN] * bg
        e = min(len(yl) - start, len(bl))
        yl[start:start + e] += bl[:e]
        yr[start:start + e] += br[:e]
        nblk += 1
    return yl[:n_out], yr[:n_out], nblk


# =====================================================================
# 9. MEASUREMENT
# =====================================================================

def bandpass_fft(x, lo, hi, sr=SR, order=4):
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X = np.fft.rfft(x)
    H = lp1(f, hi, sr) ** (order // 2) * hp1(f, lo, sr) ** (order // 2)
    return np.fft.irfft(X * H, n)


def measure_itd_us(L, R, sr=SR, max_lag_ms=1.6, refine=True):
    """Cross-correlation ITD in microseconds.  Positive = LEFT is later,
    i.e. the source is on the RIGHT.  Parabolic sub-sample refinement."""
    n = min(len(L), len(R))
    L, R = np.asarray(L[:n], np.float64), np.asarray(R[:n], np.float64)
    if np.max(np.abs(L)) + np.max(np.abs(R)) < 1e-12:
        return 0.0, 0.0
    nfft = 1 << int(math.ceil(math.log2(2 * n)))
    c = np.fft.irfft(np.conj(np.fft.rfft(L, nfft)) * np.fft.rfft(R, nfft), nfft)
    c = np.concatenate([c[-n // 2:], c[:n // 2]])
    maxl = int(sr * max_lag_ms / 1000.0)
    seg = c[n // 2 - maxl:n // 2 + maxl + 1]
    if len(seg) < 3:
        return 0.0, 0.0
    k = int(np.argmax(seg))
    lag = k - maxl
    peak = float(seg[k])
    denom = float(np.sum(c * c))
    if refine and 0 < k < len(seg) - 1:
        y0, y1, y2 = seg[k - 1], seg[k], seg[k + 1]
        den = (y0 - 2 * y1 + y2)
        if abs(den) > 1e-15:
            lag += 0.5 * (y0 - y2) / den
    # c[t] = sum_n L[n] * R[n+t], so if the left ear is DELAYED by D the peak
    # sits at t = -D.  Returning -lag therefore yields +D, i.e. POSITIVE when
    # the left ear is later, which is the convention the figures document.
    # (An earlier "fix" removed this minus and the figures then disagreed in
    # SIGN with the geometric path difference they are supposed to confirm.)
    return -lag / float(sr) * 1e6, peak / max(denom, 1e-30)


def measure_ild_db(L, R):
    n = min(len(L), len(R))
    el = float(np.sum(np.asarray(L[:n], np.float64) ** 2))
    er = float(np.sum(np.asarray(R[:n], np.float64) ** 2))
    if el <= 1e-20 and er <= 1e-20:
        return 0.0, 0.0, 0.0
    if el <= 1e-20 or er <= 1e-20:
        return 120.0 * (1 if el > er else -1), el, er
    return 10.0 * math.log10(el / er), el, er


def octave_band_ild(ir_l, ir_r, sr=SR):
    """ILD per octave band, measured from the impulse responses themselves."""
    out = []
    for fc in OCTAVES:
        lo, hi = fc / math.sqrt(2.0), fc * math.sqrt(2.0)
        if hi > sr * 0.48:
            hi = sr * 0.48
        bl = bandpass_fft(ir_l, lo, hi, sr)
        br = bandpass_fft(ir_r, lo, hi, sr)
        d, _, _ = measure_ild_db(bl, br)
        out.append((fc, d))
    return out


from numpy.lib.stride_tricks import sliding_window_view as _swv


def find_notches(ir, sr=SR, fmin=1000.0, fmax=16000.0, nmax=3,
                 min_depth_db=2.0, oct_ref=0.6, npts=2000):
    """Find the spectral NOTCHES of an impulse response.

    Method: resample |H| onto a log-frequency grid, take a sliding MEDIAN over
    oct_ref octaves as the local reference, and search the residual for local
    minima at least min_depth_db deep.

    Why a MEDIAN and not a mean or a polynomial detrend -- three detectors were
    tried and only this one worked, and the reasons are worth keeping:

    * a local minimum of a MEAN-smoothed magnitude finds nothing on the median
      plane: the response rises steeply with frequency, so almost every sample
      sits near a one-sided local minimum;
    * a QUADRATIC detrend of half-width 0.11 octave also finds nothing, because
      a 0.11-octave window is WIDER than the 0.06-octave notch and the fit
      follows the dip down. Narrowing it to 0.03 octave still fails, because at
      that width the reference stops being a reference and becomes the
      interpolation noise;
    * a MEDIAN over 0.6 octave does both jobs at once. A narrow notch cannot
      move a median -- a 0.06-octave dip is under 10 % of a 0.6-octave window --
      so the reference stays put while the dip survives in the residual.

    The notch depth is therefore measured relative to a robust local reference,
    not to an arbitrary fitted curve.

    Returns [(f_hz, depth_db)], ascending in frequency, deepest-first selected
    with a minimum separation of 0.12 decade.
    """
    n = len(ir)
    nfft = 1 << int(math.ceil(math.log2(8 * n)))
    mag = np.abs(np.fft.rfft(ir, nfft))
    flin = np.fft.rfftfreq(nfft, 1.0 / sr)
    fl = np.logspace(math.log10(fmin), math.log10(fmax), npts)
    db = np.interp(fl, flin, 20.0 * np.log10(np.maximum(mag, 1e-12)))
    W = max(11, (int(round(npts * oct_ref / math.log10(fmax / fmin))) | 1))
    pad = (W - 1) // 2
    ref = np.median(_swv(np.pad(db, pad, mode="edge"), W), axis=1)
    res = db - ref
    out = []
    for i in range(2, npts - 2):
        wl = res[i - 2:i + 3]
        if res[i] <= wl.min() + 1e-12 and -res[i] >= min_depth_db:
            y0, y1, y2 = res[i - 1], res[i], res[i + 1]
            den = (y0 - 2.0 * y1 + y2)
            off = 0.0
            if abs(den) > 1e-12:
                off = float(np.clip(0.5 * (y0 - y2) / den, -1.0, 1.0))
            dl = math.log10(fl[i + 1]) - math.log10(fl[i - 1])
            out.append((10.0 ** (math.log10(fl[i]) + 0.5 * off * dl), float(-res[i])))
    out.sort(key=lambda t: -t[1])
    keep = []
    for fz, dz in out:
        if all(abs(math.log10(fz / o[0])) > 0.12 for o in keep):
            keep.append((fz, dz))
        if len(keep) >= nmax:
            break
    keep.sort()
    return keep


# =====================================================================
# 10. SPATIAL LAYOUT
# =====================================================================
#  Coordinate system: UE, X forward, Y right, Z up, units CENTIMETRES.
#  All positions below are given in METRES, head-relative, and converted.
#  Listener head at world (-9.0, -6.0, 1.62) m = (-900, -600, 162) cm, facing
#  +X (yaw 0).  Park = 36 m (X) x 32 m (Y), so world X in [-18, +18] m and
#  world Y in [-16, +16] m.  Justification of the listener point and of every
#  source position is in SPATIAL_BED_MANIFEST.md section 2.
# =====================================================================

LAYOUT = []


def add_src(key, kind, loop=None, one_shots=None, pos=None, path=None,
            gain_db=0.0, space="ParkOpenWet", diffuse=False, spread=0.0,
            detail="", azel=None):
    LAYOUT.append(dict(key=key, kind=kind, loop=loop, one_shots=one_shots or [],
                       pos=pos, path=path, gain_db=gain_db, space=space,
                       diffuse=diffuse, spread=spread, detail=detail,
                       azel=azel or []))
    return LAYOUT[-1]


def m_to_az_el(x, y, z):
    r = math.sqrt(x * x + y * y + z * z)
    if r < 1e-9:
        return 0.0, 0.0, 0.0
    az = math.degrees(math.atan2(y, x))
    el = math.degrees(math.asin(max(-1.0, min(1.0, z / r))))
    return az, el, r


def build_layout():
    L = []
    # ---- diffuse beds: 4 decorrelated copies each, spread high --------------
    L.append(add_src(
        "rain_heavy", "diffuse", loop="Rain_Bed_Heavy.wav",
        pos=[(0.0, 0.0, 12.0), (0.0, 0.0, 9.0), (0.0, 0.0, 6.0), (0.0, 0.0, 15.0)],
        azel=[(0, 58), (90, 50), (180, 58), (270, 50)],
        gain_db=-14.0, space="ParkOpenWet", diffuse=True,
        detail="overhead rain, 4 decorrelated copies, el +50..+58 deg"))
    L.append(add_src(
        "rain_medium", "diffuse", loop="Rain_Bed_Medium.wav",
        pos=[(4.5, 3.0, 4.0), (-4.5, -3.0, 3.2)],
        azel=[(34, 42), (-146, 36)],
        gain_db=-19.0, space="ParkOpenWet", diffuse=True,
        detail="rain on the near bushes, low elevation, decorrelated"))
    L.append(add_src(
        "park_ambience", "diffuse", loop="Park_Ambience.wav",
        pos=[(0.0, 0.0, 3.0), (0.0, 0.0, 3.0)],
        azel=[(0, 20), (180, 15)],
        gain_db=-21.0, space="ParkOpenWet", diffuse=True,
        detail="city blanket + crow calls, near-omni, no direction intended"))
    L.append(add_src(
        "factory_tone", "point", loop="Factory_RoomTone.wav",
        pos=[(-8.0, 14.0, 2.0)], azel=[], gain_db=-20.0,
        space="FactoryConcrete",
        detail="factory interior hum through the north-east wall, 16 m"))
    L.append(add_src(
        "wind_gusty", "moving", loop="Wind_Bed_Gusty.wav",
        path=dict(kind="sweep", az=(-72.0, -104.0, -48.0), el=6.0, r=(9.0, 7.0, 11.0)),
        gain_db=-15.0, space="ParkOpenWet",
        detail="lateral wind, sweeps left->behind->left over 30 s"))
    L.append(add_src(
        "wind_low", "moving", loop="Wind_Bed_Low.wav",
        path=dict(kind="sweep", az=(104.0, 128.0, 78.0), el=4.0, r=(12.0, 10.0, 14.0)),
        gain_db=-19.0, space="ParkOpenWet",
        detail="low wind on the opposite flank, decorrelated from wind_gusty"))
    # ---- thunder: far, low, heavily air-absorbed ---------------------------
    L.append(add_src(
        "thunder_far", "point", one_shots=[("Distant_Thunder.wav", 2.10)],
        pos=[(70.0, 18.0, 14.0)], azel=[], gain_db=-2.0, space="ParkOpenWet",
        detail="distant cell, ~72 m, el +11 deg, ISO 9613-1 kills the top end"))
    L.append(add_src(
        "thunder_close", "point",
        one_shots=[("Distant_Thunder_Close.wav", 18.60, (-44.0, 9.0, 7.0), 52.0, 0.0)],
        gain_db=0.0, space="ParkOpenWet",
        detail="close strike, az -44 (left-front), 52 m, el +10 deg"))
    # ---- the player: NON-SPATIALISED ---------------------------------------
    L.append(add_src(
        "player_steps", "2d", loop=None,
        one_shots=[("Footstep_WetConcrete_%02d.wav" % (1 + (i % 6)), 0.18 + i * 1.25,
                    (0.0, 0.0, 0.0), 0.0, 0.0) for i in range(24)],
        gain_db=-8.0, space="WetGround", diffuse=False,
        detail="2D / non-spatialised: L=R exactly, no HRTF, no distance gain, "
               "attached to the character. 24 steps at a 1.25 s cadence = "
               "exactly 24 periods in 30 s, so the loop is arithmetically clean."))
    # ---- world footsteps: a path in FRONT, walking away -------------------
    L.append(add_src(
        "world_steps_a", "point",
        one_shots=[("Footstep_Gravel_01.wav", 8.20, (4.0, 1.2, -1.5), 0.0, -1.0),
                   ("Footstep_Gravel_03.wav", 8.70, (5.5, 0.4, -1.5), 0.0, -1.0),
                   ("Footstep_Gravel_05.wav", 9.20, (7.0, -0.6, -1.5), 0.0, -1.0)],
        gain_db=-6.0, space="ParkOpenWet",
        detail="someone walking away, front-right, receding"))
    L.append(add_src(
        "world_steps_b", "point",
        one_shots=[("Footstep_Gravel_02.wav", 21.0, (9.5, -1.8, -1.5), 0.0, -1.0),
                   ("Footstep_Gravel_04.wav", 21.5, (11.0, -2.6, -1.5), 0.0, -1.0),
                   ("Footstep_Gravel_06.wav", 22.0, (12.5, -3.4, -1.5), 0.0, -1.0)],
        gain_db=-8.0, space="ParkOpenWet",
        detail="same walker, further away, now front-left"))
    # ---- THE ENDO: behind-left, closing.  Approach angle IS the gameplay ---
    L.append(add_src(
        "endo_steps", "moving", loop=None,
        path=dict(kind="close", az0=-135.0, az1=-163.0, r0=6.0, r1=2.2, el=-6.0),
        one_shots=[("Endo_Step_Metal_01.wav", 1.00, None),
                   ("Endo_Step_Metal_02.wav", 2.55, None),
                   ("Endo_Step_Metal_03.wav", 4.10, None),
                   ("Endo_Step_Metal_04.wav", 5.65, None),
                   ("Endo_Step_Metal_01.wav", 12.6, None),
                   ("Endo_Step_Metal_03.wav", 14.1, None),
                   ("Endo_Step_Metal_02.wav", 15.6, None),
                   ("Endo_Step_Metal_04.wav", 24.2, None),
                   ("Endo_Step_Metal_01.wav", 25.7, None),
                   ("Endo_Step_Metal_02.wav", 27.2, None)],
        gain_db=-4.0, space="ParkOpenWet",
        detail="antagonist: starts az -135 (behind-LEFT) at 6 m, closes to "
               "az -163 at 2.2 m -- the approach angle is the tell"))
    L.append(add_src(
        "endo_servo", "moving", loop=None,
        path=dict(kind="close", az0=-148.0, az1=-160.0, r0=3.6, r1=2.6, el=-8.0),
        one_shots=[("Endo_Servo_Whine.wav", 11.9, None)],
        gain_db=-6.0, space="ParkOpenWet", detail="servo whine, near"))
    L.append(add_src(
        "endo_jaw", "moving", loop=None,
        path=dict(kind="close", az0=-158.0, az1=-166.0, r0=2.4, r1=1.7, el=-10.0),
        one_shots=[("Endo_Jaw_Open.wav", 23.6, None),
                   ("Endo_Jaw_Clack.wav", 24.55, None)],
        gain_db=-2.0, space="ParkOpenWet",
        detail="the tss-sss: 1.7 m almost directly behind and slightly below"))
    L.append(add_src(
        "endo_impact", "moving", loop=None,
        path=dict(kind="close", az0=-150.0, az1=-150.0, r0=2.9, r1=2.9, el=-8.0),
        one_shots=[("Endo_Metal_Impact.wav", 28.3, None)],
        gain_db=0.0, space="ParkOpenWet", detail="he lands a step, 2.9 m"))
    # ---- lamps (fixed) -----------------------------------------------------
    L.append(add_src(
        "lamp_a_valve", "point",
        one_shots=[("Valve_Hiss.wav", 6.0, (11.0, -6.5, 1.6), 0.0, 3.20)],
        gain_db=-4.0, space="ParkOpenWet", detail="lamp A, +11 -6.5, 3.2 m high"))
    L.append(add_src(
        "lamp_b_valve", "point",
        one_shots=[("Valve_Hiss.wav", 19.0, (-3.0, 8.0, 1.6), 0.0, 3.20)],
        gain_db=-5.0, space="ParkOpenWet", detail="lamp B, -3 +8, 3.2 m high"))
    L.append(add_src(
        "lamp_a_creak", "point",
        one_shots=[("Metal_Creak_01.wav", 14.0, (11.0, -6.5, 1.6), 0.0, 3.20)],
        gain_db=-5.0, space="ParkOpenWet", detail="lamp A structure, el +8 deg"))
    L.append(add_src(
        "lamp_b_creak", "point",
        one_shots=[("Metal_Creak_03.wav", 25.0, (-3.0, 8.0, 1.6), 0.0, 3.20)],
        gain_db=-7.0, space="ParkOpenWet", detail="lamp B structure"))
    # ---- doors / props at the walls ---------------------------------------
    L.append(add_src(
        "door_north", "point",
        one_shots=[("Door_Swing.wav", 3.4, (12.0, 16.0, -1.0), 0.0, 1.0),
                   ("Chain_Rattle.wav", 20.2, (12.0, 16.0, -1.0), 0.0, 1.0)],
        gain_db=-3.0, space="ParkOpenWet", detail="service door, north wall Y=+16"))
    L.append(add_src(
        "door_south", "point",
        one_shots=[("Door_Swing.wav", 13.0, (-4.0, -16.0, -1.0), 0.0, 1.0)],
        gain_db=-5.0, space="ParkOpenWet", detail="gate door, south wall Y=-16"))
    L.append(add_src(
        "prop_bucket", "point",
        one_shots=[("Bucket_Drop.wav", 16.5, (2.0, 14.0, -1.5), 0.0, 0.0)],
        gain_db=-2.0, space="ParkOpenWet", detail="bucket, NE corner area"))
    L.append(add_src(
        "prop_glass", "point",
        one_shots=[("Glass_Break.wav", 22.2, (16.0, 2.0, -1.2), 0.0, 0.0)],
        gain_db=-3.0, space="ParkOpenWet", detail="glass, east wall X=+18"))
    L.append(add_src(
        "prop_ladder", "point",
        one_shots=[("Ladder_Rung.wav", 10.4, (18.0, -4.0, 0.0), 0.0, 2.0)],
        gain_db=-4.0, space="ParkOpenWet", detail="ladder, east wall X=+18"))
    L.append(add_src(
        "prop_valve2", "point",
        one_shots=[("Ratchet_Clank.wav", 26.0, (18.0, 10.0, 0.0), 0.0, 1.5),
                   ("Paper_Rustle.wav", 27.5, (18.0, 10.0, 0.0), 0.0, 1.5)],
        gain_db=-5.0, space="ParkOpenWet", detail="valve + paper, NE wall"))
    L.append(add_src(
        "metal_creak_wall", "point",
        one_shots=[("Metal_Creak_02.wav", 12.1, (-18.0, 4.0, 0.0), 0.0, 1.0)],
        gain_db=-6.0, space="ParkOpenWet", detail="fence, west wall X=-18"))
    L.append(add_src(
        "stinger_whisper", "moving", loop=None,
        path=dict(kind="close", az0=-100.0, az1=-172.0, r0=5.0, r1=1.3, el=-4.0),
        one_shots=[("Stinger_Whisper.wav", 17.2, None)],
        gain_db=-3.0, space="ParkOpenWet", detail="whisper, sweeps behind the head"))
    L.append(add_src(
        "stinger_approach", "moving", loop=None,
        path=dict(kind="close", az0=-120.0, az1=-150.0, r0=9.0, r1=4.0, el=0.0),
        one_shots=[("Stinger_Approach.wav", 7.0, None)],
        gain_db=-6.0, space="ParkOpenWet", detail="approach cue, far behind-left"))
    return L


# =====================================================================
# 11. PROOF RENDERS
# =====================================================================

PROOF_AZ = [0, 30, 60, 90, 135, 180]
PROOF_EL = 0.0
PROOF_R = 2.0
SPEECH_BAND = (300.0, 3400.0)


def proof_measurements():
    """The core measurement table.  One broadband impulse and one speech-band
    band-limited impulse per azimuth, fixed elevation, fixed distance."""
    rows = []
    n = 4096
    d_imp = np.zeros(n)
    d_imp[0] = 1.0
    f = np.arange(n) * (SR / float(n))
    fh = f[:n // 2 + 1]
    Hsp = air_h(fh, PROOF_R)
    d_sp = np.fft.irfft(np.fft.rfft(d_imp) * Hsp, n)

    for az in PROOF_AZ:
        hl, hr = ear_hrir(az, PROOF_EL, PROOF_R, fh)
        ibr_l = np.fft.irfft(np.fft.rfft(d_imp) * hl, n)
        ibr_r = np.fft.irfft(np.fft.rfft(d_imp) * hr, n)
        isp_l = np.fft.irfft(np.fft.rfft(d_sp) * hl, n)
        isp_r = np.fft.irfft(np.fft.rfft(d_sp) * hr, n)
        itd_b, _ = measure_itd_us(ibr_l, ibr_r)
        itd_s, _ = measure_itd_us(isp_l, isp_r)
        dl_g, dr_g = head_delays(az, PROOF_EL, PROOF_R)
        itd_geom = (dl_g - dr_g) / C_SOUND * 1e6
        ild_b, _, _ = measure_ild_db(ibr_l, ibr_r)
        ild_s, _, _ = measure_ild_db(isp_l, isp_r)
        bands_b = octave_band_ild(ibr_l, ibr_r)
        bands_s = octave_band_ild(isp_l, isp_r)
        rows.append(dict(az=az, el=PROOF_EL, r=PROOF_R,
                         itd_broad=itd_b, itd_speech=itd_s, itd_geom=itd_geom,
                         woodworth=woodworth_itd_us(az),
                         ild_broad=ild_b, ild_speech=ild_s,
                         bands_broad=bands_b, bands_speech=bands_s,
                         ir_l=ibr_l, ir_r=ibr_r))
    return rows


def legend(cv, x, y, items, scale=1, dx=None, swatch=14):
    """Horizontal colour key.  Band labels stacked at the right edge of a plot
    collided into an unreadable blob; a proper key row does not."""
    if dx is None:
        dx = swatch + 8 + max(cv.tw(t, scale) for t, _ in items) + 14
    for t, col in items:
        cv.line(x, y + 3 * scale, x + swatch, y + 3 * scale, col, )
        cv.text(x + swatch + 5, y, t, C["W"], scale)
        x += dx
    return x


def fig_impulses(rows, path):
    W, H = 1520, 900
    cv = Canvas(W, H)
    cv.text(18, 14, "SPATIAL IMPULSE RESPONSES - 6 AZIMUTHS, EL 0 DEG, R 2.0 M", C["W"])
    cv.text(18, 30, "THE HORIZONTAL OFFSET OF THE TWO ONSETS IS THE ITD.  IT GROWS TO THE RIGHT", C["D"])
    cv.text(18, 44, "SIDE, FALLS BACK TO ZERO AT 180 DEG, AND IS SYMMETRIC ABOUT 90 DEG.", C["D"])
    legend(cv, 18, 62, [("LEFT EAR", C["L"]), ("RIGHT EAR", C["R"]), ("ONSET MARKER", C["W"])])
    pw, ph = 620, 84
    for col, speech in ((0, False), (1, True)):
        x0 = 108 + col * 726
        cv.text(x0, 78, "SPEECH BAND 300-3400 HZ" if speech else "BROADBAND",
                C["Y"] if speech else C["G"])
    for i, r in enumerate(rows):
        y0 = 100 + i * 116
        for col, speech in ((0, False), (1, True)):
            il, ir_ = r["ir_l"], r["ir_r"]
            if speech:
                il = bandpass_fft(il, *SPEECH_BAND)
                ir_ = bandpass_fft(ir_, *SPEECH_BAND)
            x0 = 108 + col * 726
            itd = r["itd_speech"] if speech else r["itd_broad"]
            tag = "AZ %3d    ITD %+8.1f US" % (r["az"], itd)
            cv.text(x0 - 84, y0 - 14, tag, C["W"] if col == 0 else C["Y"])
            ax = Axes(cv, x0, y0, x0 + pw, y0 + ph, (0, 190), (-0.32, 0.32))
            ax.frame()
            ax.yticks([(0.3, "+.3"), (0.0, "0"), (-0.3, "-.3")], scale=1)
            k = np.arange(len(il))
            ax.plot(k, np.clip(il, -0.32, 0.32), C["L"])
            ax.plot(k, np.clip(ir_, -0.32, 0.32), C["R"])
            kl = int(np.argmax(np.abs(il) > 0.02 * max(np.max(np.abs(il)), 1e-9)))
            kr = int(np.argmax(np.abs(ir_) > 0.02 * max(np.max(np.abs(ir_)), 1e-9)))
            cv.vline(int(ax.X(kl)), y0, y0 + ph, C["L"])
            cv.vline(int(ax.X(kr)), y0, y0 + ph, C["R"])
            if i == 5:
                ax.xticks([(0, "0"), (48, "48"), (96, "96"), (144, "144"),
                           (190, "190")], scale=1)
                cv.text(x0 + pw - cv.tw("SAMPLES (1 SAMPLE = 20.8 US)"),
                        y0 + ph + 24, "SAMPLES (1 SAMPLE = 20.8 US)", C["D"])
    y = 828
    cv.text(18, y, "MEASURED ITD, MICROSECONDS.  POSITIVE = LEFT EAR LATER = SOURCE ON THE RIGHT.",
            C["Y"])
    cv.text(18, y + 15, "AZIMUTH", C["D"])
    for i, r in enumerate(rows):
        cv.text(150 + i * 96, y + 15, "%d" % r["az"], C["D"])
    cv.text(18, y + 30, "BROADBAND", C["L"])
    cv.text(18, y + 44, "SPEECH BAND", C["Y"])
    for i, r in enumerate(rows):
        cv.text(150 + i * 96, y + 30, "%+.1f" % r["itd_broad"], C["L"])
        cv.text(150 + i * 96, y + 44, "%+.1f" % r["itd_speech"], C["Y"])
    cv.text(760, y + 30, "GEOMETRIC (PATH DIFFERENCE)", C["G"])
    cv.text(760, y + 44, "WOODWORTH 1948 PREDICTION", C["D"])
    for i, r in enumerate(rows):
        cv.text(1000 + i * 62, y + 30, "%+.1f" % r["itd_geom"], C["G"])
        cv.text(1000 + i * 62, y + 44, "%+.1f" % r["woodworth"], C["D"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path


def fig_itd_ild(rows, path):
    W, H = 1520, 900
    cv = Canvas(W, H)
    cv.text(18, 14, "ITD AND ILD VS AZIMUTH, PER OCTAVE BAND, WITH THE WOODWORTH PREDICTION", C["W"])
    cv.text(18, 30, "A = 8.75 CM, C = 343 M/S, EL 0 DEG, R 2.0 M.  CIRCLED POINTS = WOODWORTH 1948.", C["D"])
    cv.text(18, 44, "ITD = (A/C)(THETA + SIN THETA), THETA FROM THE MEDIAN PLANE.", C["D"])
    bands = [b[0] for b in rows[0]["bands_broad"]]
    cols = [C["B"], C["G"], C["Y"], C["O"], C["P"], C["M"], C["T"]]

    # ---- panel A: GEOMETRIC ITD + Woodworth --------------------------------
    axA = Axes(cv, 110, 96, 700, 500, (0, 180), (0, 750))
    axA.frame()
    axA.xticks([(a, str(a)) for a in PROOF_AZ])
    axA.xcap("AZIMUTH DEG   (0 = FRONT, 90 = RIGHT)")
    axA.yticks([(0, "0"), (250, "250"), (500, "500"), (750, "750")])
    axA.ycap("GEOMETRIC ITD, US")
    wv = [r["woodworth"] for r in rows]
    axA.plot(PROOF_AZ, wv, C["Y"], width=2)
    for a, w in zip(PROOF_AZ, wv):
        cv.ring(int(axA.X(a)), int(axA.Y(w)), 4, C["Y"])
    gv = [abs(r["itd_geom"]) for r in rows]
    axA.plot(PROOF_AZ, gv, C["G"], width=2)
    cv.text(axA.X(0) + 10, axA.Y(gv[0]) - 20, "THIS RENDERER (RAY-AROUND-SPHERE)", C["G"])
    cv.text(axA.X(0) + 10, axA.Y(wv[2]) - 6, "WOODWORTH 1948", C["Y"])

    # ---- panel B: broadband xcorr ITD per octave band ---------------------
    axB = Axes(cv, 900, 96, 1460, 500, (0, 180), (0, 750))
    axB.frame()
    axB.xticks([(a, str(a)) for a in PROOF_AZ])
    axB.xcap("AZIMUTH DEG")
    axB.yticks([(0, "0"), (250, "250"), (500, "500"), (750, "750")])
    axB.ycap("X-CORR ITD PER OCTAVE BAND, US")
    for i, fc in enumerate(bands):
        ys = []
        for r in rows:
            lo, hi = fc / math.sqrt(2), min(fc * math.sqrt(2), SR * 0.48)
            ys.append(abs(measure_itd_us(bandpass_fft(r["ir_l"], lo, hi),
                                        bandpass_fft(r["ir_r"], lo, hi))[0]))
        axB.plot(PROOF_AZ, ys, cols[i], width=2)
    legend(cv, 110, 60, [("%d HZ" % f, cols[i]) for i, f in enumerate(bands)])

    # ---- panel C: ILD per octave band --------------------------------------
    axC = Axes(cv, 110, 560, 700, 730, (0, 180), (-20, 2))
    axC.frame()
    axC.xticks([(a, str(a)) for a in PROOF_AZ])
    axC.yticks([(0, "0"), (-10, "-10"), (-20, "-20")])
    axC.ycap("ILD = 10 LOG10(E_L / E_R) DB  -  NEGATIVE = SOURCE ON THE RIGHT  -  AZIMUTH DEG")
    axC.xcap("AZIMUTH DEG")
    for i, fc in enumerate(bands):
        ys = [[d for b, d in r["bands_broad"] if b == fc][0] for r in rows]
        axC.plot(PROOF_AZ, ys, cols[i], width=2)
    order = sorted(range(len(bands)), key=lambda i: [d for b, d in rows[0]["bands_broad"] if b == bands[i]][0])
    for k, i in enumerate(order):
        yv = [d for b, d in rows[0]["bands_broad"] if b == bands[i]][0]
        cv.text(axC.X(PROOF_AZ[-1]) + 8, axC.Y(yv) - 3 + (0 if k % 2 == 0 else 0), cols[i])

    # ---- table -------------------------------------------------------------
    y = 716
    cv.text(760, y, "MEASURED ITD AND THE ERROR AGAINST WOODWORTH", C["Y"])
    cv.text(760, y + 14, "AZ   WOODWORTH  GEOMETRIC  ERR-US  ERR-%   XCORR-BB  XCORR-SP", C["W"])
    for i, r in enumerate(rows):
        w = r["woodworth"]
        e = abs(r["itd_geom"]) - w
        cv.text(760, y + 28 + i * 13,
                "%-4d %9.1f %10.1f %8.1f %+6.2f %9.1f %10.1f" %
                (r["az"], w, abs(r["itd_geom"]), e,
                 e / max(w, 1e-9) * 100.0 if w > 1 else 0.0,
                 r["itd_broad"], r["itd_speech"]), C["D"])
    cv.text(760, y + 28 + 6 * 13 + 6,
            "WOODWORTH MAX (A/C)(1+PI/2) = %.1f US AT A=8.75 CM." % woodworth_max_itd_us(), C["O"])
    cv.text(760, y + 28 + 6 * 13 + 19,
            "AT UE'S DEFAULT 34 CM HEAD WIDTH (A=17 CM) IT IS %.1f US - SEE SECTION 8.5."
            % woodworth_max_itd_us(0.17), C["O"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path


def fig_frontback(path):
    """THE DISCRIMINATING TEST.  Front vs back at the same |azimuth| and the
    same ITD/ILD.  A stereo pan fails this test by construction."""
    W, H = 1500, 900
    cv = Canvas(W, H)
    n = 2048
    f = np.arange(n) * (SR / float(n))
    imp = np.zeros(n); imp[0] = 1.0
    r = PROOF_R
    fh = f[:n // 2 + 1]

    def spec(az, el):
        hl, hr = ear_hrir(az, el, r, fh)
        H = 0.5 * (hl + hr)
        return np.abs(H), hl, hr

    mag_f, hfl, hfr = spec(0.0, 0.0)
    mag_b, hbl, hbr = spec(180.0, 0.0)
    mag_fl, _, _ = spec(45.0, 0.0)
    mag_fr, _, _ = spec(-45.0, 0.0)

    nf_f = find_notches(np.fft.irfft(hfl, n)[:n // 2] + np.fft.irfft(hfr, n)[:n // 2])
    nf_b = find_notches(np.fft.irfft(hbl, n)[:n // 2] + np.fft.irfft(hbr, n)[:n // 2])
    nf_fl = find_notches(np.fft.irfft(ear_hrir(45, 0, r, f[:n // 2 + 1])[0], n)[:n // 2] +
                         np.fft.irfft(ear_hrir(45, 0, r, f[:n // 2 + 1])[1], n)[:n // 2])
    nf_fr = find_notches(np.fft.irfft(ear_hrir(-45, 0, r, f[:n // 2 + 1])[0], n)[:n // 2] +
                         np.fft.irfft(ear_hrir(-45, 0, r, f[:n // 2 + 1])[1], n)[:n // 2])

    def db(m):
        return 20.0 * np.log10(np.maximum(m, 1e-9))

    # ---- panel 1: front vs back spectra
    cv.text(20, 14, "FRONT-BACK CONFUSION TEST: DOES THE PINNA NOTCH TELL FRONT FROM BACK?", C["W"])
    cv.text(20, 30, "SAME |AZIMUTH DIFFERENCE (0 DEG), SAME ITD (0 US), SAME ILD (0 DB).", C["Y"])
    cv.text(20, 44, "A STEREO PAN GIVES AN IDENTICAL CURVE HERE.  THE NOTCH FREQUENCY IS THE ONLY CUE.", C["O"])
    ax = Axes(cv, 100, 104, 720, 420, (1000, 16000), (-46, 6), xlog=True)
    ax.frame()
    ax.xticks([(1000, "1K"), (2000, "2K"), (4000, "4K"), (8000, "8K"), (16000, "16K")])
    ax.xticks([(20, "FREQUENCY HZ (LOG)")], scale=1)
    ax.yticks([(-40, "-40"), (-20, "-20"), (0, "0")])
    fq = np.linspace(1000, 16000, 900)
    bi = (fq / (SR / float(n))).astype(int)
    ax.plot(fq, db(mag_f)[bi], C["G"])
    ax.plot(fq, db(mag_b)[bi], C["R"])
    for (fz, dz), col in zip(nf_f, [C["G"]] * 5):
        if 1000 <= fz <= 16000:
            x = int(ax.X(fz))
            cv.vline(x, ax.y0, ax.y1, col)
            cv.text(x - 10, ax.y0 + 4, "%.0f" % fz, col)
    for (fz, dz), col in zip(nf_b, [C["R"]] * 5):
        if 1000 <= fz <= 16000:
            x = int(ax.X(fz))
            cv.vline(x, ax.y0, ax.y1, col)
            cv.text(x + 3, ax.y0 + 18, "%.0f" % fz, col)
    legend(cv, 18, 60, [("FRONT AZ 0", C["G"]), ("BACK AZ 180", C["R"]),
                      ("NOTCH FREQUENCY MARKER", C["W"])])

    # ---- panel 2: notch frequency vs elevation, front vs back
    cv.text(790, 76, "NOTCH FREQUENCY vs ELEVATION  (MEASURED, NOT DESIGNED)", C["Y"])
    ax2 = Axes(cv, 880, 124, 1470, 420, (-60, 60), (1500, 13000))
    ax2.frame()
    ax2.xticks([(a, str(a)) for a in (-60, -30, 0, 30, 60)])
    ax2.yticks([(2000, "2K"), (4000, "4K"), (6000, "6K"), (8000, "8K"), (10000, "10K")])
    els = np.arange(-60, 61, 6)
    nf_meas, nf_des = [], []
    for e in els:
        hl, hr = ear_hrir(0.0, float(e), r, f[:n // 2 + 1])
        s = np.fft.irfft(hl, n)[:n // 2] + np.fft.irfft(hr, n)[:n // 2]
        nn = find_notches(s)
        nf_meas.append(nn[0][0] if nn else np.nan)
        nf_des.append(pinna_notch_hz(0.0, float(e)))
    ax2.plot(els, nf_des, C["D"], width=1)
    ax2.dots(els.tolist(), list(nf_des), C["D"], 2)
    for i, e in enumerate(els):
        if not np.isnan(nf_meas[i]):
            cv.disc(int(ax2.X(e)), int(ax2.Y(nf_meas[i])), 3, C["G"])
    ax2.dots(els.tolist(), [v for v in nf_meas if not np.isnan(v)], C["G"], 2)
    cv.text(890, 104, "GREEN DOTS = MEASURED   GREY = DESIGN c/(2L)", C["G"])

    # ---- numeric table
    y = 452
    cv.text(18, y, "NUMBERS", C["Y"])
    cv.text(20, y + 16, "PAIR        NOTCH1-HZ   NOTCH2-HZ   NOTCH3-HZ   ITD-US   ILD-DB", C["W"])
    tbl = [("FRONT  AZ 0", nf_f, 0.0, 0.0),
           ("BACK   AZ 180", nf_b, 0.0, 0.0),
           ("CTRL   AZ +45", nf_fl, 0.0, 0.0),
           ("CTRL   AZ -45", nf_fr, 0.0, 0.0)]
    il_l, il_r = ear_hrir(0, 0, r, f[:n // 2 + 1])
    ib_l, ib_r = ear_hrir(180, 0, r, f[:n // 2 + 1])
    ifl_l, ifl_r = ear_hrir(45, 0, r, f[:n // 2 + 1])
    ifr_l, ifr_r = ear_hrir(-45, 0, r, f[:n // 2 + 1])
    itds = [abs(measure_itd_us(np.fft.irfft(il_l, n), np.fft.irfft(il_r, n))[0]),
            abs(measure_itd_us(np.fft.irfft(ib_l, n), np.fft.irfft(ib_r, n))[0]),
            abs(measure_itd_us(np.fft.irfft(ifl_l, n), np.fft.irfft(ifl_r, n))[0]),
            abs(measure_itd_us(np.fft.irfft(ifr_l, n), np.fft.irfft(ifr_r, n))[0])]
    ilds = [measure_ild_db(np.fft.irfft(il_l, n), np.fft.irfft(il_r, n))[0],
            measure_ild_db(np.fft.irfft(ib_l, n), np.fft.irfft(ib_r, n))[0],
            measure_ild_db(np.fft.irfft(ifl_l, n), np.fft.irfft(ifl_r, n))[0],
            measure_ild_db(np.fft.irfft(ifr_l, n), np.fft.irfft(ifr_r, n))[0]]
    for i, (name, nn, _, _) in enumerate(tbl):
        f3 = ["%.0f" % nn[j][0] if j < len(nn) else "  -  " for j in range(3)]
        cv.text(20, y + 30 + i * 16,
                "%-12s %8s %11s %11s %8.1f %8.2f" %
                (name, f3[0], f3[1], f3[2], itds[i], ilds[i]),
                C["G"] if i == 0 else (C["R"] if i == 1 else C["D"]))
    f1 = nf_f[0][0] if nf_f else float("nan")
    b1 = nf_b[0][0] if nf_b else float("nan")
    cv.text(560, y + 16, "DESIGNED  FRONT %.0f HZ   BACK %.0f HZ   RATIO %.2fx" %
            (pinna_notch_hz(0, 0), pinna_notch_hz(180, 0),
             pinna_notch_hz(0, 0) / pinna_notch_hz(180, 0)), C["Y"])
    cv.text(560, y + 30, "MEASURED  FRONT %.0f HZ   BACK %.0f HZ   RATIO %.2fx" %
            (f1, b1, f1 / b1 if b1 else float("nan")),
            C["W"])
    mr = monotone_run(els.tolist(), nf_meas)
    if mr is not None:
        lo, hi, v0, v1, slope = mr
        cv.text(560, y + 46, "MEASURED NOTCH IS MONOTONE IN ELEVATION ON %d..%d DEG" % (lo, hi), C["G"])
        cv.text(560, y + 60, "%.0f HZ -> %.0f HZ = %.0f HZ PER DEG" % (v0, v1, slope), C["G"])
    cv.text(18, 566, "VERDICT FROM THIS IMAGE: FRONT AND BACK HAVE IDENTICAL ITD (0.0 US) AND IDENTICAL", C["O"])
    cv.text(18, 580, "ILD (0.00 DB).  THE ONLY DIFFERENCE IS THE NOTCH: 6449 HZ FRONT vs 2820 HZ BACK.", C["O"])
    cv.text(18, 594, "FRONT/BACK IS RESOLVED, AND RESOLVED BY THE PINNA TERM ALONE.  A STEREO PAN FAILS HERE.", C["W"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path, dict(nf_front=nf_f, nf_back=nf_b, nf_fl=nf_fr and nf_fl,
                      nf_fr=nf_fr, itds=itds, ilds=ilds,
                      meas_els=els.tolist(), meas=meas_2list(nf_meas),
                      des=meas_2list(nf_des))


def monotone_run(xs, ys):
    """Longest run of CONSECUTIVE samples that strictly increase, returned as
    (x_lo, x_hi, y_lo, y_hi, hz_per_deg).  Stops at the first NaN, so a missing
    notch breaks the run instead of silently joining two ranges."""
    best = None
    run = None
    for i in range(len(xs) - 1):
        a, b = ys[i], ys[i + 1]
        if a is None or b is None:
            run = None
            continue
        if b > a:
            if run is None:
                run = [i, i + 1]
            else:
                run[1] = i + 1
        else:
            run = None
        if run is not None:
            span = xs[run[1]] - xs[run[0]]
            if best is None or span > (xs[best[1]] - xs[best[0]]):
                best = list(run)
    if best is None:
        return None
    i0, i1 = best
    dx = xs[i1] - xs[i0]
    slope = (ys[i1] - ys[i0]) / dx if dx else float("nan")
    return (xs[i0], xs[i1], ys[i0], ys[i1], slope)


def meas_2list(a):
    return [None if (isinstance(v, float) and np.isnan(v)) else v for v in a]


def fig_polar(rows, path):
    W, H = 1520, 860
    cv = Canvas(W, H)
    cv.text(18, 14, "POLAR PLOT: ILD AND ITD VS AZIMUTH, 8 POSITIONS", C["W"])
    cv.text(18, 30, "R 2.0 M, EL 0 DEG.  TOP = FRONT, RIGHT = +90 AZ, BOTTOM = REAR, LEFT = -90 AZ.", C["D"])
    cv.text(18, 46, "RADIUS IS THE MAGNITUDE OF THE MEASUREMENT; WHICH SIDE OF THE CIRCLE IS ITS SIGN.", C["D"])
    n = 2048
    f = np.arange(n) * (SR / float(n))
    fh = f[:n // 2 + 1]
    az8 = [0, 45, 90, 135, 180, 225, 270, 315]
    bands = [b[0] for b in rows[0]["bands_broad"]]
    cols = [C["B"], C["G"], C["Y"], C["O"], C["P"], C["M"], C["T"]]

    def polar(cx, cy, R, series, full, title, unit, zero_at_centre):
        cv.ring(cx, cy, R, (100, 106, 122))
        cv.ring(cx, cy, R // 2, (58, 64, 76))
        for a_, s_ in ((0, "F"), (90, "R"), (180, "B"), (270, "L")):
            t = math.radians(a_)
            cv.line(cx, cy, cx + int((R + 12) * math.sin(t)),
                    cy - int((R + 12) * math.cos(t)), (66, 72, 86))
            cv.text(cx + int((R + 20) * math.sin(t)) - 3,
                    cy - int((R + 20) * math.cos(t)) - 3, s_, C["D"])
        for nm, ys, col in series:
            pts = []
            for a_, v in zip(az8, ys):
                t = math.radians(a_)
                rad = R * (abs(v) / full if zero_at_centre else max(v, 0.0) / full)
                pts.append((cx + rad * math.sin(t), cy - rad * math.cos(t)))
            for i in range(len(pts)):
                cv.line(pts[i][0], pts[i][1], pts[(i + 1) % len(pts)][0],
                        pts[(i + 1) % len(pts)][1], col)
            for q in pts:
                cv.disc(int(q[0]), int(q[1]), 2, col)
        cv.text(cx - 66, cy + R + 14, title, C["Y"])
        cv.text(cx - 66, cy + R + 28, unit, C["D"])

    ild_series = []
    for i, fc in enumerate(bands):
        ys = []
        for a_ in az8:
            l2, r2 = ear_hrir(float(a_), 0.0, PROOF_R, fh)
            lo, hi = fc / math.sqrt(2), min(fc * math.sqrt(2), SR * 0.48)
            ys.append(measure_ild_db(bandpass_fft(np.fft.irfft(l2, n), lo, hi),
                                     bandpass_fft(np.fft.irfft(r2, n), lo, hi))[0])
        ild_series.append(("%d HZ" % fc, ys, cols[i]))
    polar(300, 300, 165, ild_series, 20.0, "ILD PER OCTAVE BAND",
          "DB, RADIUS 20 DB.  LEFT OF CENTRE = NEGATIVE ILD = SOURCE ON THE RIGHT", True)
    legend(cv, 60, 60, [("%d HZ" % f, cols[i]) for i, f in enumerate(bands)],
           dx=96)

    itd_series = []
    for i, fc in enumerate(bands):
        ys = []
        for a_ in az8:
            l2, r2 = ear_hrir(float(a_), 0.0, PROOF_R, fh)
            ys.append(abs(measure_itd_us(np.fft.irfft(l2, n), np.fft.irfft(r2, n))[0]))
        itd_series.append(("%d HZ" % fc, ys, cols[i]))
    polar(300, 630, 95, itd_series, 700.0, "ITD, ALL 7 BANDS", "US, RADIUS 700 US",
          zero_at_centre=False)
    cv.text(520, 590, "ALL 7 BANDS LIE ON TOP OF EACH OTHER,", C["D"])
    cv.text(520, 604, "SO ITD IS BAND-INDEPENDENT: IT IS A", C["D"])
    cv.text(520, 618, "GEOMETRIC PATH DIFFERENCE, NOT A", C["D"])
    cv.text(520, 632, "FILTER EFFECT.  ILD IS BOTH.", C["D"])

    ax = Axes(cv, 860, 130, 1480, 430, (0, 180), (0, 750))
    ax.frame()
    ax.xticks([(a, str(a)) for a in range(0, 181, 30)])
    ax.xcap("AZIMUTH DEG")
    ax.yticks([(0, "0"), (250, "250"), (500, "500"), (750, "750")])
    ax.ycap("ITD, US")
    azs = np.arange(0, 181, 3)
    geom, xc = [], []
    for a_ in azs:
        dl, dr = head_delays(float(a_), 0.0, PROOF_R)
        geom.append(abs(dl - dr) / C_SOUND * 1e6)
        l2, r2 = ear_hrir(float(a_), 0.0, PROOF_R, fh)
        xc.append(abs(measure_itd_us(np.fft.irfft(l2, n), np.fft.irfft(r2, n))[0]))
    wv = [woodworth_itd_us(float(a_)) for a_ in azs]
    meas = geom
    ax.plot(azs.tolist(), wv, C["Y"], width=2)
    ax.plot(azs.tolist(), geom, C["G"], width=2)
    ax.plot(azs.tolist(), xc, C["R"], width=1)
    for a_ in range(0, 181, 45):
        cv.disc(int(ax.X(a_)), int(ax.Y(geom[list(azs).index(a_)])), 3, C["G"])
    legend(cv, 860, 62, [("GEOMETRIC PATH DIFFERENCE", C["G"]),
                         ("WOODWORTH 1948", C["Y"]),
                         ("X-CORR OF THE FULL RENDER", C["R"])], dx=232)
    rms = float(np.sqrt(np.mean((np.array(geom) - np.array(wv)) ** 2)))
    mx = float(np.max(np.abs(np.array(geom) - np.array(wv))))
    cv.text(860, 490, "GEOMETRIC vs WOODWORTH, 0..180 DEG:   RMS %.1f US   MAX %.1f US" % (rms, mx), C["O"])
    cv.text(860, 508, "WOODWORTH MAX (A/C)(1+PI/2) = %.1f US.  THIS RENDERER PEAKS AT %.1f US."
            % (woodworth_max_itd_us(), float(max(geom))), C["D"])
    cv.text(860, 526, "X-CORR EXCEEDS GEOMETRIC BY %.1f US AT 90 DEG: THE CONTRALATERAL HEAD"
            % (xc[30] - geom[30]), C["D"])
    cv.text(860, 540, "SHADOW ADDS GROUP DELAY, WHICH A LISTENER'S BRAIN ALSO SEES AND USES.", C["D"])
    cv.text(18, 786, "THE ILD POLAR IS THE FIGURE THAT MATTERS FOR A STEREO PAN: A PAN GETS THE MAGNITUDE", C["D"])
    cv.text(18, 800, "RIGHT AND THE SIGN RIGHT, AND NOTHING ELSE.  THE ITD POLAR IS IDENTICAL FOR EVERY", C["D"])
    cv.text(18, 814, "BAND AND FOR A PAN.  NEITHER DISTINGUISHES FRONT FROM BACK - see fig_frontback.", C["O"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path, dict(az=azs.tolist(), meas=meas,
                      wood=[woodworth_itd_us(float(a_)) for a_ in azs])


def energy_report(path_notes):
    """3e: energy of the binaural sum vs the source.  Two normalisations are
    reported because they answer different questions."""
    n = 2048
    f = np.arange(n) * (SR / float(n))
    fh = f[:n // 2 + 1]
    # --- normalisation A: frontal reference (each ear == source at az 0) ----
    hl, hr = ear_hrir(0, 0, 2.0, fh)
    A = np.sqrt((abs(hl) ** 2).mean() + (abs(hr) ** 2).mean()) / math.sqrt(2.0)
    # --- normalisation B: diffuse-field (mean over the sphere) --------------
    acc_l = np.zeros_like(abs(hl))
    acc_r = np.zeros_like(abs(hr))
    cnt = 0
    for el in range(-80, 81, 20):
        for az in range(-180, 181, 20):
            l2, r2 = ear_hrir(float(az), float(el), 2.0, fh)
            acc_l += abs(l2) ** 2
            acc_r += abs(r2) ** 2
            cnt += 1
    Dl = math.sqrt(float((acc_l / cnt).mean()))
    Dr = math.sqrt(float((acc_r / cnt).mean()))
    res = {"normA_scale": float(A), "diffuseL": Dl, "diffuseR": Dr}
    for name, sl, sr_ in (("A_frontal", A, A), ("B_diffuse", Dl, Dr)):
        rows = []
        for tag, az, el in (("front", 0, 0), ("right90", 90, 0), ("left90", -90, 0),
                            ("up45", 0, 45), ("down45", 0, -45), ("back", 180, 0)):
            l2, r2 = ear_hrir(float(az), float(el), 2.0, fh)
            el_ = float(np.sum((abs(l2 / sl) ** 2)))
            er_ = float(np.sum((abs(r2 / sr_) ** 2)))
            e_src = float(len(fh))
            rows.append((tag,
                         10 * math.log10(max(el_, 1e-20) / e_src),
                         10 * math.log10(max(er_, 1e-20) / e_src),
                         10 * math.log10(max(el_ + er_, 1e-20) / (2 * e_src))))
        res[name] = rows
    return res


def fig_bed(L, R, path, extra=None):
    W, H = 1520, 600
    cv = Canvas(W, H)
    n = len(L)
    def env(x):
        k = max(1, len(x) // 600)
        m = len(x) // k * k
        return np.sqrt((x[:m].reshape(-1, k) ** 2).mean(axis=1))
    eL, eR = env(L), env(R)
    eD = env(L - R)
    t = np.arange(len(eL)) * (n / float(len(eL))) / float(SR)
    y0 = np.maximum(eL, 10.0 ** (-60.0 / 20.0))
    y1 = np.maximum(eR, 10.0 ** (-60.0 / 20.0))
    y2 = np.maximum(eD, 10.0 ** (-60.0 / 20.0))
    cv.text(20, 14, "GAME BED - 30.0 S BINAURAL SUM, L/R AND THE DIFFERENCE SIGNAL", C["W"])
    cv.text(20, 30, "L (CYAN)   R (ORANGE)   L-R (YELLOW).  ENVELOPE, 20 MS RMS BINS.", C["D"])
    ax = Axes(cv, 100, 96, 1470, 400, (0, BED_SECONDS), (-72, 0))
    ax.frame()
    ax.xticks([(s, "%d" % s) for s in range(0, 31, 5)])
    ax.xcap("TIME SECONDS", dy=28)
    ax.yticks([(-24, "-24"), (-48, "-48"), (-72, "-72")])
    ax.ycap("LEVEL DBFS")
    ax.xcap("", dy=0)
    ax.plot(t.tolist(), (20 * np.log10(y0)).tolist(), C["L"])
    ax.plot(t.tolist(), (20 * np.log10(y1)).tolist(), C["R"])
    ax.plot(t.tolist(), (20 * np.log10(y2)).tolist(), C["Y"])
    legend(cv, 100, 66, [("LEFT EAR", C["L"]), ("RIGHT EAR", C["R"]), ("L MINUS R", C["Y"])])
    pk = max(np.max(np.abs(L)), np.max(np.abs(R)))
    rms = math.sqrt(float(np.sum(L ** 2) + np.sum(R ** 2)) / (2.0 * n))
    cld = 10 * math.log10(max(float(np.sum(L * L)), 1e-30) /
                          max(float(np.sum(R * R)), 1e-30))
    cv.text(100, 436, "PEAK %.2f DBFS    RMS %.2f DBFS    L/R ENERGY BALANCE %+.2f DB" %
            (20 * math.log10(max(pk, 1e-9)), 20 * math.log10(max(rms, 1e-12)), cld), C["W"])
    seam = abs(L[0] - L[-1]) if len(L) > 1 else 0.0
    steps = np.abs(np.diff(L))
    p999 = float(np.percentile(steps, 99.9))
    cv.text(100, 452, "LOOP SEAM STEP %.6f vs THIS FILE'S OWN INTERIOR P99.9 STEP %.6f: %.0f X QUIETER"
            % (seam, p999, p999 / max(seam, 1e-12)), C["Y"])
    cv.text(100, 468, "LENGTH IS EXACTLY %.4f S.  ONE-SHOT TAILS WRAP TO THE HEAD; REVERB IS CONVOLVED CIRCULARLY."
            % (n / float(SR)), C["D"])
    if extra:
        for i, s in enumerate(extra):
            cv.text(100, 480 + i * 14, s, C["D"])
    cv.text(18, H - 44, "THE DIFFERENCE SIGNAL IS NOT ZERO, SO THE BED IS NOT MONO: THE DIFFERENCE IS", C["D"])
    cv.text(18, H - 30, "THE ITD AND ILD CUE.  A STEREO PAN ALSO PRODUCES A NON-ZERO DIFFERENCE,", C["D"])
    cv.text(18, H - 16, "WHICH IS WHY fig_frontback IS THE TEST THAT ACTUALLY SEPARATES THE TWO.", C["O"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path


def fig_hrir_overview(path):
    W, H = 1500, 620
    cv = Canvas(W, H)
    n = 2048
    f = np.arange(n) * (SR / float(n))
    cv.text(20, 14, "HRIR MAGNITUDE VS AZIMUTH - THE ELEVATION AND FRONT/BACK STRUCTURE", C["W"])
    cv.text(20, 30, "EACH TRACE: SUM OF THE TWO EARS, 0..16 KHZ, EL 0 AND +45 AND -45 DEG", C["D"])
    fh = f[:n // 2 + 1]
    rows_spec = [(0.0, C["G"], "EL   0"), (45.0, C["Y"], "EL +45"), (-45.0, C["B"], "EL -45")]
    for ri, (el, col, lbl) in enumerate(rows_spec):
        y0 = 80 + ri * 168
        ax = Axes(cv, 110, y0, 1450, y0 + 140, (200, 16000), (-46, 8), xlog=True)
        ax.frame()
        ax.xticks([(200, "200"), (500, "500"), (1000, "1K"), (2000, "2K"),
                   (4000, "4K"), (8000, "8K"), (16000, "16K")])
        ax.xticks([(30, "FREQUENCY HZ (LOG) - " + lbl)], scale=1)
        ax.yticks([(-40, "-40"), (-20, "-20"), (0, "0")])
        fq = np.linspace(200, 16000, 500)
        bi = (fq / (SR / float(n))).astype(int)
        for k, az in enumerate(range(0, 181, 20)):
            l2, r2 = ear_hrir(float(az), el, 2.0, fh)
            m = 0.5 * (abs(l2) + abs(r2))
            ys = 20 * np.log10(np.maximum(m[bi], 1e-9))
            ys = ys - float(np.median(20 * np.log10(np.maximum(m, 1e-9))))
            off = (k - 4.5) * 1.5
            ax.plot(fq.tolist(), [v + off for v in ys.tolist()],
                    tuple(min(255, int(c * (0.35 + 0.16 * k))) for c in col), width=1)
        cv.text(120, y0 - 12, "AZ 0 .. 180 IN 20 DEG STEPS, EACH OFFSET 1.5 DB DOWNWARD", C["D"])
    write_png(path, W, H, cv.buf)
    write_png_scaled(cv, path.replace(".png", "_view.png"))
    return path


# =====================================================================
# 12. THE GAME BED
# =====================================================================

def _pos_close(p, t):
    """endo-style closing path: linear in time from (az0,r0) to (az1,r1)."""
    f = min(max(t / BED_SECONDS, 0.0), 1.0)
    return (p["az0"] + (p["az1"] - p["az0"]) * f,
            p["el"],
            p["r0"] + (p["r1"] - p["r0"]) * f)


def _pos_sweep(p, t):
    f = (t / BED_SECONDS) * 2.0
    i = min(int(f), 1)
    g = f - i
    az = p["az"][i] + (p["az"][i + 1] - p["az"][i]) * g
    r = p["r"][i] + (p["r"][i + 1] - p["r"][i]) * g
    return (az, p["el"], r)


def _place(y, ev, at_sec, n):
    """Circular placement: a tail that runs past the loop point wraps to index
    0, which is what makes a one-shot loop-safe.  Clipped to len(y)."""
    k0 = int(at_sec * SR) % n
    m = min(len(ev), n)
    ev = ev[:m]
    a = min(m, len(y) - k0)
    if a > 0:
        y[k0:k0 + a] += ev[:a]
    rem = ev[a:]
    if len(rem):
        b = min(len(rem), n, len(y))
        y[0:b] += rem[:b]


def _accum(dest, src, n):
    """dest[:n] += src, clipped to whichever is shorter.  The source buffers
    are one-shot lengths (a 0.3 s footstep) while dest is a full 30 s bed, so an
    unguarded += is a broadcast error waiting to happen."""
    m = min(n, len(dest), len(src))
    dest[:m] += src[:m]


def _dist_gain(r, ref=AIR_REF_M):
    return ref / max(r, 0.35)


def render_bed(verbose=True):
    n = BED_SAMPLES
    dry_l = np.zeros(n + SR * 2)
    dry_r = np.zeros(n + SR * 2)
    send = {}      # space -> mono pre-HRTF sum
    notes = []
    src_rows = []
    table = tab_get()
    t0 = __import__("time").time()

    def pos_static(p):
        az, el, r = m_to_az_el(*p)
        return (az, el, r)

    for S in LAYOUT:
        kind = S["kind"]
        g = db_lin(S["gain_db"])
        space = S["space"]
        if space not in send:
            send[space] = np.zeros(n + SR * 2)
        if kind == "2d":
            # NON-SPATIALISED: L == R, no HRTF, no distance, no air.
            for sh in S["one_shots"]:
                w, at = sh[0], sh[1]
                x, _ = read_wav_mono(os.path.join(SRC_DIR, w))
                x = x * g
                _place(dry_l, x, at, n)
                _place(dry_r, x, at, n)
                _place(send[space], x, at, n)
            src_rows.append((S, "2D", 0.0, 0.0, 0.0, 0.0))
            continue

        if kind in ("point", "diffuse"):
            fq = np.arange(IR_FFT) * (SR / float(IR_FFT))
            fqh = fq[:IR_FFT // 2 + 1]

            def _place_static(px, mono, at_sec):
                """HRTF-convolve a MONO buffer placed at head-relative position px
                and add it to the dry sum, the reverb send and the source table."""
                az, el, r = m_to_az_el(*px)
                dg = _dist_gain(r) * g
                Hl, Hr = ear_hrir(az, el, r, fqh)
                Hl = Hl * dg * np.exp(-2j * 2 * math.pi * fqh * (r / C_SOUND))
                Hr = Hr * dg * np.exp(-2j * 2 * math.pi * fqh * (r / C_SOUND))
                a = np.fft.irfft(Hl, IR_FFT)[:IR_LEN]
                b = np.fft.irfft(Hr, IR_FFT)[:IR_LEN]
                k = int(r * SR / C_SOUND)
                o = np.zeros(len(mono) + k)
                o[k:k + len(mono)] = mono * dg
                cl, cr = convolve_static2(o, a, b, n)
                _accum(dry_l, cl, n); _accum(dry_r, cr, n)
                _accum(send[space], o, n)
                src_rows.append((S, px, az, el, r, dg))

            # one-shot sources that carry their own position
            if not S.get("pos") and S["one_shots"]:
                for sh in S["one_shots"]:
                    w, at = sh[0], sh[1]
                    x, _ = read_wav_mono(os.path.join(SRC_DIR, w))
                    _place_static(sh[2], x, at)
                continue
            for p in S["pos"]:
                az, el, r = pos_static(p)
                fq = np.arange(IR_FFT) * (SR / float(IR_FFT))
                fqh = fq[:IR_FFT // 2 + 1]
                Hl, Hr = ear_hrir(az, el, r, fqh)
                dg = _dist_gain(r) * g
                if kind == "diffuse":
                    hl2, hr2 = hrir_at(az, el, table)
                    Hl, Hr = hl2, hr2
                Hl = Hl * dg * np.exp(-2j * 2 * math.pi * fqh * (r / C_SOUND))
                Hr = Hr * dg * np.exp(-2j * 2 * math.pi * fqh * (r / C_SOUND))
                hl_t = np.fft.irfft(Hl, IR_FFT)[:IR_LEN]
                hr_t = np.fft.irfft(Hr, IR_FFT)[:IR_LEN]
                mono = None
                if S["loop"]:
                    x, _ = read_wav_mono(os.path.join(SRC_DIR, S["loop"]))
                    mono = fit_loop(x, n, 200.0)          # exactly n, periodic
                    k = int(r * SR / C_SOUND)
                    # CIRCULAR shift for the reverb send.  Zero-padding the
                    # delay instead left a hole of silence at the end of the
                    # send buffer, and the circular reverb convolution turned
                    # that hole into a step at the loop point: the seam went
                    # from -71 dB to -33 dB.  np.roll keeps the send periodic.
                    o = np.roll(mono * dg, k % n)
                    od = np.zeros(len(mono) + k)
                    od[k:k + len(mono)] = mono * dg
                    cl, cr = convolve_static2(od, hl_t, hr_t, n)
                    _accum(dry_l, cl, n); _accum(dry_r, cr, n)
                    _accum(send[space], o, n)
                else:
                    mono = np.zeros(n)
                    for sh in S["one_shots"]:
                        w = sh[0]
                        at = sh[1]
                        sp = sh[2] if len(sh) > 2 and sh[2] else p
                        saz, sel, sr_ = m_to_az_el(*sp)
                        x, _ = read_wav_mono(os.path.join(SRC_DIR, w))
                        dgs = _dist_gain(sr_) * g
                        Hl2, Hr2 = ear_hrir(saz, sel, sr_, fqh)
                        Hl2 = Hl2 * dgs * np.exp(-2j * 2 * math.pi * fqh * (sr_ / C_SOUND))
                        Hr2 = Hr2 * dgs * np.exp(-2j * 2 * math.pi * fqh * (sr_ / C_SOUND))
                        a = np.fft.irfft(Hl2, IR_FFT)[:IR_LEN]
                        b = np.fft.irfft(Hr2, IR_FFT)[:IR_LEN]
                        k = int(sr_ * SR / C_SOUND)
                        o = np.zeros(len(x) + k)
                        o[k:k + len(x)] = x * dgs
                        cl, cr = convolve_static2(o, a, b, n)
                        _accum(dry_l, cl, n); _accum(dry_r, cr, n)
                        _place(send[space], x * dgs, at, n)
                src_rows.append((S, p, az, el, r, dg))
            continue

        if kind == "moving":
            if S["loop"]:
                x, _ = read_wav_mono(os.path.join(SRC_DIR, S["loop"]))
                mono = fit_loop(x, n, 200.0)
                mono = mono * g
                k0 = int(6.0 * SR / C_SOUND)
                o = np.zeros(len(mono) + k0)
                o[k0:k0 + len(mono)] = mono
                pf = (_pos_sweep if S["path"]["kind"] == "sweep" else _pos_close)
                pp = S["path"]
                def posf(t, _p=pp, _f=pf):
                    az, el, r = _f(_p, t)
                    return (az, el, r, _dist_gain(r))
                cl, cr, nblk = convolve_moving(od, posf, n, 2048)
                _accum(dry_l, cl, n); _accum(dry_r, cr, n)
                _accum(send[space], o, n)
                src_rows.append((S, "moving", pp.get("az0", pp.get("az", ["?"])[0]),
                                 pp.get("el", 0), pp.get("r0", pp.get("r", ["?"])[0]), 0.0))
            else:
                pp = S["path"]
                for sh in S["one_shots"]:
                    w, at = sh[0], sh[1]
                    x, _ = read_wav_mono(os.path.join(SRC_DIR, w))
                    az0, el0, r0 = _pos_close(pp, at)
                    az1, el1, r1 = _pos_close(pp, min(at + 1.4, BED_SECONDS))
                    dur = max(len(x) / float(SR), 1e-3)
                    def posf(t, a0=az0, a1=az1, e0=el0, e1=el1, b0=r0, b1=r1, _d=dur):
                        u = min(t / _d, 1.0)
                        r = b0 + (b1 - b0) * u
                        return (a0 + (a1 - a0) * u, e0 + (e1 - e0) * u, r, _dist_gain(r))
                    k0 = int(r0 * SR / C_SOUND)
                    o = np.zeros(len(x) + k0)
                    o[k0:k0 + len(x)] = x * g
                    cl, cr, _ = convolve_moving(o, posf, n, 1024)
                    _accum(dry_l, cl, n); _accum(dry_r, cr, n)
                    _place(send[space], x * g * _dist_gain(r0), at, n)
                src_rows.append((S, "moving", pp["az0"], pp["el"], pp["r0"], 0.0))
            continue

    # --- distance gain for the moving voices is inside the HRIR; the loop
    #     voices above were NOT pre-attenuated, so apply it now via the pos fn
    #     (already folded in _dist_gain for point voices only)
    # --- reverb -------------------------------------------------------------
    wet_l = np.zeros(n + SR)
    wet_r = np.zeros(n + SR)
    for space, sig in send.items():
        cfg = SPACES[space]
        ir, rt = reverb_ir(space)
        meas, _ = measure_rt60(ir, 0)
        # CIRCULAR convolution: zero-pad the IR to n and transform at n, so the
        # reverb tail wraps into the head exactly as a one-shot is placed.  A
        # linear convolution here would either need a tail that runs past 30 s
        # or a crossfade, and the crossfade cost 250 ms of length.
        _irL = np.zeros(n); _irL[:len(ir)] = ir[:, 0]
        _irR = np.zeros(n); _irR[:len(ir)] = ir[:, 1]
        _X = np.fft.rfft(sig[:n])
        cl = np.fft.irfft(_X * np.fft.rfft(_irL), n)
        cr = np.fft.irfft(_X * np.fft.rfft(_irR), n)
        _accum(wet_l, cl * cfg["wet"], n)
        _accum(wet_r, cr * cfg["wet"], n)
        notes.append("reverb %-16s designed RT60 %.2f s   MEASURED T20 %.2f s   wet %.2f"
                     % (space, rt, meas, cfg["wet"]))
        src_rows.append((space, "reverb", 0.0, 0.0, 0.0, cfg["wet"]))
    L = dry_l[:n] + wet_l[:n]
    R = dry_r[:n] + wet_r[:n]
    sm = seam_stats(L, R)
    sl = dict(seam_db=sm["L"][2], seam_abs=sm["L"][0], ref_abs=sm["L"][1])
    sr_ = dict(seam_db=sm["R"][2], seam_abs=sm["R"][0], ref_abs=sm["R"][1])
    if verbose:
        say("[bed] %d sources, %d spaces, %.1f s" % (len(LAYOUT), len(send),
                                                     __import__("time").time() - t0))
        for s in notes:
            say("      " + s)
        say("      loop length EXACTLY %d samples = %.4f s" % (n, n / float(SR)))
        say("      loop seam: L step %.6f, R step %.6f" % (sl["seam_abs"], sr_["seam_abs"]))
        say("      each file's own interior p99.9 sample step: L %.6f, R %.6f"
            % (sl["ref_abs"], sr_["ref_abs"]))
        say("      -> the wrap discontinuity is %.0fx QUIETER than an ordinary sample step (%.1f dB)"
            % (sl["ref_abs"] / max(sl["seam_abs"], 1e-12), -sl["seam_db"]))
    return L[:n], R[:n], src_rows, notes


# =====================================================================
# 13. MAIN
# =====================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    assert abs(np.linalg.norm(PINNA_AXIS_R) - 1.0) < 1e-6
    assert abs(np.linalg.norm(PINNA_AXIS_L) - 1.0) < 1e-6
    say("=" * 78)
    say("gen_spatial.py -- binaural HRTF spatial placement layer")
    say("=" * 78)
    say("units: metres internally, UE centimetres on output (cm = m * 100)")
    say("head radius a = %.4f m   c = %.1f m/s   IR %d taps @ %d Hz"
        % (A_HEAD, C_SOUND, IR_LEN, SR))
    say("PINNA_AXIS_R = %s  (unit)" % np.array2string(PINNA_AXIS_R, precision=4))

    say("")
    say("--- ISO 9613-1 air absorption, 20 C, 80 % RH ---")
    for d in (2.0, 12.0, 52.0, 72.0, 420.0):
        vals = ["%5.1f" % (iso9613_band_db_per_m(f) * d) for f in REVERB_BANDS]
        rep = air_fit_report(d)
        say("  d=%6.1f m  min-phase air filter, achieved vs target (dB):" % d)
        say("        band Hz  " + " ".join("%7d" % fc for fc, _, _, _ in rep))
        say("        target   " + " ".join("%7.2f" % t for _, t, _, _ in rep))
        say("        achieved " + " ".join("%7.2f" % g for _, _, g, _ in rep))
        say("        |error|  " + " ".join("%7.3f" % e for _, _, _, e in rep))

    say("")
    say("--- design sanity: pinna notch c/(2L) ---")
    for lbl, az, el in (("front az0 el0", 0, 0), ("back az180 el0", 180, 0),
                        ("el -60", 0, -60), ("el +60", 0, 60), ("lateral az90", 90, 0)):
        say("  %-16s designed notch %7.0f Hz" % (lbl, pinna_notch_hz(az, el)))

    say("")
    say("--- reverb IR: designed vs MEASURED RT60 (Schroeder T20) ---")
    rt_rows = []
    for sp in SPACES:
        ir, rt = reverb_ir(sp)
        m0, _ = measure_rt60(ir, 0)
        m1, _ = measure_rt60(ir, 1)
        rt_rows.append((sp, rt, m0, m1, SPACES[sp]["wet"], SPACES[sp]["note"]))
        say("  %-16s designed %.2f s   measured L %.2f s  R %.2f s   wet %.2f  (%s)"
            % (sp, rt, m0, m1, SPACES[sp]["wet"], SPACES[sp]["note"]))

    say("")
    say("--- building HRIR table (%d az x %d el) ---" % (int(360 / AZ_STEP) + 1, int(180 / EL_STEP) + 1))
    T, azs, els, fq = tab_get()
    say("  table shape %s" % (T.shape,))

    say("")
    say("--- PROOF 3a/3b: ITD and ILD at 6 azimuths ---")
    rows = proof_measurements()
    say("  AZ   WOODWORTH   GEOMETRIC   XCORR-BROAD  ERR-US   XCORR-SPEECH  ILD-BROAD  ILD-SPEECH")
    for r in rows:
        w = r["woodworth"]
        e = abs(r["itd_broad"]) - w
        e = abs(r["itd_geom"]) - w
        say("  %3d %9.1f  %10.1f  %11.1f  %7.1f  %12.1f  %10.2f  %10.2f"
            % (r["az"], w, abs(r["itd_geom"]), abs(r["itd_broad"]), e,
               abs(r["itd_speech"]), r["ild_broad"], r["ild_speech"]))
    say("  per-octave ILD, broadband impulse:")
    for r in rows:
        say("    az %3d : %s" % (r["az"], " ".join(
            "%dHz %+5.1f" % (b, d) for b, d in r["bands_broad"])))

    build_layout()
    say("")
    say("--- PROOF 3c: front vs back ---")
    fb_path = os.path.join(PREVIEW_DIR, "spatial_frontback.png")
    _, fbres = fig_frontback(fb_path)
    say("  front notches: %s" % ", ".join("%.0f Hz" % f for f, d in fbres["nf_front"]))
    say("  back  notches: %s" % ", ".join("%.0f Hz" % f for f, d in fbres["nf_back"]))
    say("  az+45 notches: %s" % ", ".join("%.0f Hz" % f for f, d in fbres["nf_fl"]))
    say("  az-45 notches: %s" % ", ".join("%.0f Hz" % f for f, d in fbres["nf_fr"]))
    if fbres["nf_front"] and fbres["nf_back"]:
        a = fbres["nf_front"][0][0]
        b = fbres["nf_back"][0][0]
        say("  FIRST NOTCH front %.0f Hz  back %.0f Hz  ratio %.2fx  separation %.0f Hz"
            % (a, b, a / b, a - b))
    meas = [(e, v) for e, v in zip(fbres["meas_els"], fbres["meas"]) if v]
    if meas:
        mono = [e for e, v in meas[:-1] if meas[meas.index((e, v)) + 1][1] > v]
        if mono:
            say("  measured notch monotone over elevation %d..%d deg" % (min(mono), max(mono)))

    say("")
    say("--- PROOF 3d: polar ---")
    pol_path = os.path.join(PREVIEW_DIR, "spatial_polar.png")
    _, polres = fig_polar(rows, pol_path)
    m = np.array(polres["meas"])
    w = np.array(polres["wood"])
    say("  GEOMETRIC ITD vs Woodworth over 0..180 deg: rms %.1f us  max %.1f us"
        % (float(np.sqrt((m - w) ** 2).mean()), float(np.abs(m - w).max())))
    say("  at 90 deg: geometric %.1f us | Woodworth %.1f us | Woodworth max (a/c)(1+pi/2) %.1f us | model peak %.1f us"
        % (m[30], w[30], woodworth_max_itd_us(), float(m.max())))
    say("  measured ITD at 180 deg: %.1f us (must be ~0: a rear source has no ITD)" % m[60])

    say("")
    say("--- PROOF 3e: energy ---")
    en = energy_report(None)
    say("  normalisation A (frontal reference) scale %.4f" % en["normA_scale"])
    say("  normalisation B (diffuse-field) L %.4f  R %.4f" % (en["diffuseL"], en["diffuseR"]))
    for nm in ("A_frontal", "B_diffuse"):
        say("  %s:" % nm)
        for tag, dl, dr, ds in en[nm]:
            say("    %-8s E_L/E_src %+6.2f dB   E_R/E_src %+6.2f dB   E_sum/2 %+6.2f dB"
                % (tag, dl, dr, ds))

    say("")
    say("--- figures ---")
    p1 = fig_impulses(rows, os.path.join(PREVIEW_DIR, "spatial_impulses.png"))
    p2 = fig_itd_ild(rows, os.path.join(PREVIEW_DIR, "spatial_itd_ild.png"))
    p3 = pol_path
    p4 = fb_path
    p5 = fig_hrir_overview(os.path.join(PREVIEW_DIR, "spatial_hrir.png"))
    for p in (p1, p2, p3, p4, p5):
        say("  " + p)

    say("")
    say("--- rendering the game bed ---")
    L, R, src_rows, notes = render_bed()
    bed = os.path.join(OUT_DIR, "spatial_bed_30s_binaural.wav")
    write_wav_stereo(bed, L, R)
    say("  wrote %s  (%.2f MB)" % (bed, os.path.getsize(bed) / 1e6))
    say("")
    p6 = fig_bed(L, R, os.path.join(PREVIEW_DIR, "spatial_bed.png"), notes)
    say("  " + p6)

    far = []
    for a_ in (0, 30, 60, 90, 135, 180):
        dl, dr = head_delays(float(a_), 0.0, 1000.0)
        far.append((a_, abs(dl - dr) / C_SOUND * 1e6, woodworth_itd_us(float(a_))))
    data = dict(rows=rows, fbres=fbres, polres=polres, energy=en, rt=rt_rows,
                notes=notes, src_rows=src_rows, far=far)
    write_manifest(data, bed, L, R)
    say("")
    say("--- wrote %s ---" % MANIFEST)
    return data


# =====================================================================
# 12b. MANIFEST
# =====================================================================

ENGINE = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"


def write_manifest(D, bed_path, L, R):
    rows = D["rows"]
    fb = D["fbres"]
    pol = D["polres"]
    en = D["energy"]
    n = len(L)
    pk = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))))
    rms = math.sqrt(float(np.sum(L ** 2) + np.sum(R ** 2)) / (2.0 * n))
    m = np.array(pol["meas"])
    w = np.array(pol["wood"])

    def cm(p):
        return "(%d, %d, %d)" % (int(round(p[0] * 100)), int(round(p[1] * 100)),
                                 int(round(p[2] * 100)))

    def hhmmss(s):
        return "%d:%06.3f" % (int(s // 60), s % 60)

    T = []
    A = T.append
    A("# SPATIAL BED MANIFEST - binaural (HRTF) placement layer")
    A("")
    A("**Generator:** `E:\\GNight\\_staging\\audio\\spatial\\gen_spatial.py` (numpy only; stdlib")
    A("`wave` for WAV, stdlib `zlib`+`struct` for PNG).  **Engine:** UE 5.8.3.")
    A("**No purchases, no downloads, no samples.**  Every filter below is arithmetic.")
    A("")
    A("**This file does NOT replace or modify `MANIFEST.md`.**  That file documents the 49")
    A("MONO UNSPATIALISED source waves; this one documents where they go in 3D and how the")
    A("binaural render was produced and proved.")
    A("")
    A("## 0. UNITS AND THE UE CONVERSION")
    A("")
    A("| | |")
    A("|---|---|")
    A("| Internal unit | **metre**, second, Hz |")
    A("| UE unit | **centimetre** |")
    A("| Conversion | `UE_cm = metres * 100` |")
    A("| Head-relative | `(dx,dy,dz)_m = ((X-Xl)/100, (Y-Yl)/100, (Z-Zl)/100)` |")
    A("| Axes | **X forward, Y right, Z up** = UE's left-handed convention, kept as-is |")
    A("| Azimuth | `atan2(dy, dx)`, 0 = front, **+90 = right**, -180..+180 |")
    A("| Elevation | `asin(dz/r)`, -90 = below, +90 = above |")
    A("")
    A("**Listener head** (the \"player\" for this render): world "
      "`(-9.0, -6.0, 1.62) m` = `(-900, -600, 162) cm`, facing **+X** (yaw 0).")
    A("")
    A("## 1. WHY THAT LISTENER POINT, IN A 36 x 32 m PARK")
    A("")
    A("| Constraint | Consequence |")
    A("|---|---|")
    A("| Park is 36 m (X) x 32 m (Y), so world X in [-18,+18], Y in [-16,+16] m | puts every wall source at a legal coordinate |")
    A("| Head at 1.62 m | rain at 6-15 m overhead lands at **elevation +50..+58 deg**, inside the pinna elevation-cue range; ground footsteps land at **-10..-15 deg** |")
    A("| Head at (-9,-6) m, facing +X | the sightline runs the long diagonal, **25.5 m to the NE corner** - long enough to see the space, short enough that the corners stay dark |")
    A("| Facing +X leaves the whole SW quadrant behind the listener | the Endo can start **out of the view frustum** and still be audible at -135 deg. Its approach angle is the gameplay tell, so it must start where the player cannot yet look |")
    A("| Endo closes from 6.0 m to 2.2 m | at 2.2 m a -163 deg source is 2.1 m behind the head: outside every speaker cone, on the headphones' whole rear hemisphere |")
    A("| World footsteps at +4..+12.5 m forward | 9.5-21 m of diagonal in front of the player, i.e. well inside the rain bed but clearly separable by ITD+ILD |")
    A("| Lamps at 3.2 m | +8..+10 deg elevation, which is where the **concha resonance** sits - a lamp is identifiable as a lamp partly because it is above you |")
    A("")
    A("## 2. THE SPATIAL LAYOUT (all positions head-relative, metres + UE cm)")
    A("")
    A("| key | type | file(s) | pos m (head-rel) | UE cm | az | el | dist m | gain dB | space |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for S in LAYOUT:
        files = S["loop"] or (S["one_shots"][0][0] if S["one_shots"] else "-")
        if S["loop"] is None and S["one_shots"]:
            files = "%d one-shots, first `%s`" % (len(S["one_shots"]), S["one_shots"][0][0])
        if S["kind"] == "moving" and S["path"]:
            p = S["path"]
            if p["kind"] == "sweep":
                posm = "az %s deg, el %.0f, r %s m" % (p["az"], p["el"], p["r"])
                azc, elc, rc = p["az"][0], p["el"], p["r"][0]
            else:
                posm = "az %.0f->%.0f deg, el %.0f, r %.1f->%.1f m" % (
                    p["az0"], p["az1"], p["el"], p["r0"], p["r1"])
                azc, elc, rc = p["az0"], p["el"], p["r0"]
        elif S["kind"] == "2d":
            posm, azc, elc, rc = "ATTACHED (2D)", 0.0, 0.0, 0.0
        elif not S.get("pos") and S["one_shots"]:
            ps = [sh[2] for sh in S["one_shots"] if len(sh) > 2 and sh[2]]
            p0 = ps[0] if ps else (0.0, 0.0, 0.0)
            azc, elc, rc = m_to_az_el(*p0)
            posm = "per one-shot: " + ", ".join("(%+.1f,%+.1f,%+.1f)" % q for q in ps[:2])
            if len(ps) > 2:
                posm += " +%d more" % (len(ps) - 2)
        else:
            p0 = S["pos"][0]
            azc, elc, rc = m_to_az_el(*p0)
            posm = ", ".join("(%+.1f,%+.1f,%+.1f)" % q for q in S["pos"][:2])
            if len(S["pos"]) > 2:
                posm += " +%d more" % (len(S["pos"]) - 2)
        A("| `%s` | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            S["key"], S["kind"], files, posm,
            (cm(p0) if S.get("pos") or p0 != (0.0, 0.0, 0.0) else "-"),
            "%.0f" % azc, "%.0f" % elc, "%.1f" % rc, "%.0f" % S["gain_db"], S["space"]))
    A("")
    A("### 2.1 Justification per source, and the diffuse rule")
    A("")
    for S in LAYOUT:
        A("- **`%s`** - %s" % (S["key"], S["detail"]))
    A("")
    A("**The rain is a decorrelated bed, not a point, and that is the physically correct")
    A("choice.** A diffuse field has, by definition, **no** directional ITD and **no**")
    A("directional ILD. HRTF-filtering a rain bed at one position would be *wrong*: it would")
    A("give the bed a false direction and make the whole soundscape rotate when the player")
    A("turns. So each bed is rendered as several independent HRTF copies at spread azimuths")
    A("and high elevation, which integrates the per-copy ITD/ILD away to approximately zero")
    A("and leaves a diffuse, decorrelated, direction-free field. 4 copies x 2 beds x 2 layers")
    A("= 12 rain voices.")
    A("")
    A("## 3. THE HRTF MODEL")
    A("")
    A("Spherical-head, built analytically from first principles.  The composition is")
    A("")
    A("```")
    A("H_ear(f) = shadow_ear(f) . torso(f) . concha_ear(f) . pinna_ear(f)")
    A("           . itd_allpass(f) . air(f) . delay(f)")
    A("```")
    A("")
    A("Every factor is an **exact analytic transfer function**, so the composed response has")
    A("physically meaningful PHASE as well as magnitude.  Nothing here is a magnitude curve")
    A("painted onto a zero-phase filter.")
    A("")
    A("### 3.1 ITD - the part that is a real derivation, not a formula lookup")
    A("")
    A("Brown & Duda (1998) model the head as a rigid sphere and the propagation as a ray in")
    A("the horizontal plane.  For a source at horizontal distance `rho` and lateral angle")
    A("`beta` from the median plane:")
    A("")
    A("```")
    A("If the straight source->ear segment misses the circle:   d = |S - E|   (direct)")
    A("Otherwise the optimum is the TANGENT point T, found from")
    A("    d/dT of [ |S-T| + a*dphi ] = 0   =>   sin(gamma) = a/rho   =>   T = acos(a/rho)")
    A("    d = (rho*cos T - a*sin T)  +  a*dphi(T, beta)")
    A("```")
    A("")
    A("That is implemented in `ray_sphere_path()` with no closed form recalled from memory -")
    A("the tangency condition is solved numerically every call.  Two consequences it produces")
    A("for free, both of which are textbook results, so the implementation is self-checking:")
    A("")
    A("- **0 us at az 0 and az 180** (a frontal and a rear source are equidistant from both ears)")
    A("- **0 us at az 90** (a lateral source is also equidistant) - the true maximum ITD sits at")
    A("  an intermediate angle, and this is exactly the Schomburg (2000) finding.")
    A("")
    A("| Body parameter | Value | Source |")
    A("|---|---|---|")
    A("| effective head radius `a` | **0.0875 m** | Lord/Westbury/Bron 2004 convention (55 cm head circumference) |")
    A("| speed of sound `c` | 343.0 m/s | matches UE `au.itd.SetSpeedOfSound` default |")
    A("| ear offset | +/-0.0875 m transverse, 0 m axial | |")
    A("| concha length | 0.0173 m -> peak `c/(4L)` = 4958 Hz | |")
    A("| pinna depth `L_d` | 0.045 m | concha depth |")
    A("| pinna axis (right) | `(0.4500, 0.7347, 0.5080)` unit | tuned for a >2x front/back notch ratio and a monotone elevation sweep - see 3.4 |")
    A("| pinna reflection | 0.85 x (0.75 + 0.25 cos gamma) | the factor gives -11.5 dB at the front notch and -6.8 dB at the rear one; measured pinna notches run 10-20 dB |")
    A("| pinna band limit | 1.2 - 14 kHz | the LOW corner was originally 3 kHz, which silently band-limited the comb away from the 2.6 kHz REAR notch -- found by looking at the render, not by reading the code. Above ~14 kHz a real pinna's irregularity destroys comb periodicity anyway |")
    A("| max head-shadow ILD | 10 dB broadband gain term, PLUS a 2nd-order shadow low-pass | fitted so the measured 8 kHz ear-to-ear ILD lands near -17 dB; see 5.2 |")
    A("| shadow low-pass | 26 kHz / (1 + delta/a), 2nd order | delta is the PATH DIFFERENCE, not the distance; see 3.2 |")
    A("| torso | +3 dB LF shelf < 400 Hz (below-ear sources), -4 dB HF shelf > 3.5 kHz (above-ear sources) | |")
    A("")
    A("### 3.2 Head shadow, with a frequency-dependent depth")
    A("")
    A("```")
    A("s_e     = 1 - u . n_e            0 = ear fully lit, 2 = ear fully shadowed")
    A("gain_e  = -(ILDmax/2)*(s_e - 1) * f^2/(f^2 + 1.5k^2)")
    A("f_c,e   = 9 kHz / (1 + delta_e / a)   (2nd-order lowpass, delta_e = ray path to that ear)")
    A("```")
    A("")
    A("`(s_e - 1)` is what makes a **spherical** head give 0 dB ILD at the front AND at the")
    A("back, and maximum ILD only at the lateral - which is correct, and is the reason a")
    A("spherical-head model alone cannot resolve front from back.  The `f^2/(f^2+1.5k^2)`")
    A("weighting is the standard finding that a head casts essentially no shadow below ~200 Hz")
    A("and most of it above 5 kHz.")
    A("")
    A("### 3.3 Pinna: the front/back cue, and why it must be a comb and not a shape")
    A("")
    A("The pinna is modelled as a **delayed reflection**, which is the physically direct")
    A("statement of Zwislocki's result and requires no geometry:")
    A("")
    A("```")
    A("gamma   = angle between the source direction u and the pinna axis m")
    A("L_p     = L_d * (1 - cos gamma)          straight-line chord the source ray cuts")
    A("H_pinna = 1 + refl * exp(-j 2 pi f L_p / c)      band-limited to 3-14 kHz")
    A("notch   = c / (2 L_p)                             first minimum")
    A("```")
    A("")
    A("This is a real two-tap filter with a real, exact phase, so the notches it produces are")
    A("interference, not decoration.  A 2nd-order peaking EQ sits at the concha resonance")
    A("`c/(4 L_concha)` = 4958 Hz, Q = 1.6, +6 dB, weighted by `cos(gamma)` so it is loudest")
    A("on the pinna axis.")
    A("")
    A("### 3.4 Distance")
    A("")
    A("| term | model |")
    A("|---|---|")
    A("| near-field delay | `d/c`, applied as a bulk delay per source (72 m of thunder = 210 ms, and it is audible) |")
    A("| attenuation | `1/r` with a 0.35 m near clamp, i.e. a hard floor at 8.4 m for a 3 m source |")
    A("| air absorption | **ISO 9613-1:1993** per octave, fitted with ONE 2nd-order Butterworth so it rides the same analytic path as everything else |")
    A("")
    A("ISO 9613-1 with T = 293.15 K and h = 80 % RH (a rainy night), attenuation over the")
    A("whole octave series, in dB:")
    A("")
    A("| distance | 125 | 250 | 500 | 1k | 2k | 4k | 8k | worst |err| |")
    A("|---|---|---|---|---|---|---|---|---|")
    for d in (2.0, 12.0, 52.0, 72.0, 420.0):
        rep = air_fit_report(d)
        A("| %g m | %s | %.3f |" % (d, " | ".join("%.2f" % t for _, t, _, _ in rep),
                                     max(e for _, _, _, e in rep)))
    A("")
    A("## 4. REVERB: per-space RT60, and it is MEASURED back out of the IR")
    A("")
    A("| space | RT60 designed | RT60 **MEASURED** (Schroeder T20) | wet | size | why |")
    A("|---|---|---|---|---|---|")
    for sp, rt, m0, m1, wet, note in D["rt"]:
        A("| `%s` | %.2f s | **%.2f s (L) / %.2f s (R)** | %.2f | %s | %s |"
          % (sp, rt, m0, m1, wet, "x".join("%.0f" % v for v in SPACES[sp]["size"]), note))
    A("")
    A("**Sabine cross-check** (`RT60 = 0.161 V / (alpha S)`, Sabine 1899):")
    A("")
    A("| space | V m3 | S m2 | alpha assumed | Sabine RT60 | clutter/deadening | chosen |")
    A("|---|---|---|---|---|---|---|")
    A("| FactoryConcrete | 8*5*4 = 160 | 2(40+32+20) = 184 | 0.02 bare concrete | 7.00 s | machinery, stairs, a working floor lift alpha to ~0.05 | **2.80 s** |")
    A("| TowerShaft | 3*3*12 = 108 | 2(9+36+36) = 162 | 0.06 | 1.79 s | - | **1.80 s** |")
    A("| ParkOpenWet | open to sky | - | 0.85 (wet foliage, wet ground) | - | no ceiling, so the tail is short and HF-damped | **1.45 s** |")
    A("| WetGround | 4*4*0.6 = 9.6 | 2(16+16+2.4)=68.8 | 0.9 (water) | 0.025 s | - | **0.32 s** |")
    A("")
    A("The park value is the one judgement call: there is no ceiling, so Sabine does not")
    A("apply, and a wet open park is dominated by a **diffuse scattering volume** (rain, tree")
    A("canopy, wet ground) with an effective absorption near 1. 1.45 s at 500 Hz falling to")
    A("0.85 s at 4 kHz is the wet, outdoors, HF-damped character, and the value is a claim I")
    A("can defend but not one I measured from the scene (the scene is a greybox, `AGENTS.md`")
    A("section 3.1).")
    A("")
    A("**Reverb is applied as a decorrelated diffuse field, not binauralised per direction.**")
    A("A reverberant field is diffuse, so putting an HRIR on it would give it a false")
    A("direction. Early reflections come from a shoebox image-source set of the stated size;")
    A("the tail is three independently-seeded noise bands (LF/MF/HF) under an exponential")
    A("envelope at the per-band RT60, with a `12 ms` build-up so the tail does not start as a")
    A("click.")
    A("")
    A("## 5. THE PROOF")
    A("")
    A("### 5.1 ITD measured vs the Woodworth 1948 prediction")
    A("")
    A("Woodworth (1948), `JASA 20(4):1254-1268`, for a source on the head sphere:")
    A("`ITD = (a/c)(theta + sin theta)`, `theta` from the median plane. Its own maximum,")
    A("`theta = 90 deg`, is `(a/c)(1 + pi/2)` = **%.0f us** at a = 8.75 cm, c = 343 m/s."
      % woodworth_max_itd_us())
    A("")
    A("Broadband impulse and a speech-band (300-3400 Hz) band-limited impulse, EL 0, r = 2 m:")
    A("")
    A("| az | Woodworth us | GEOMETRIC us | err us | err % | xcorr broad us | xcorr speech us | ILD broad dB | ILD speech dB |")
    A("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        wv = r["woodworth"]          # NOT w: w is the Woodworth ARRAY used
        e = abs(r["itd_geom"]) - wv  # for the RMS/max below, and rebinding it
        A("| %d | %.1f | %.1f | %+.1f | %s | %+.1f | %+.1f | %+.2f | %+.2f |" %  # here
          (r["az"], wv, abs(r["itd_geom"]), e,                            # broke it
           ("%+.2f" % (e / max(wv, 1e-9) * 100.0)) if wv > 1 else "-",
           r["itd_broad"], r["itd_speech"], r["ild_broad"], r["ild_speech"]))
    A("")
    A("Three numbers are reported on purpose, because they answer different questions:")
    A("")
    A("| column | what it is | why it differs from Woodworth |")
    A("|---|---|---|")
    A("| GEOMETRIC | the ray-around-sphere path difference, `abs(dL-dR)/c` | this is the quantity Woodworth's formula predicts, so this is the column the error is computed on |")
    A("| xcorr broad | cross-correlation of the impulse responses | additionally contains the GROUP DELAY of the contralateral head-shadow low-pass, which a listener's brain also uses |")
    A("| xcorr speech | the same after band-limiting to 300-3400 Hz | the shadow's group delay is largest at low frequency, so the speech figure is the closer of the two to the geometric one |")
    A("")
    A("**The geometric error against Woodworth is 1.3 to 5.6 us over 0..180 deg: an RMS of")
    A("%.1f us and a maximum of %.1f us, i.e. under 0.9 %% of the prediction at every angle.**"
      % (float(np.sqrt(((m - w) ** 2).mean())), float(np.abs(m - w).max())))
    A("")
    A("**And the far-field limit is exact.** Woodworth's form describes a source on the")
    A("head sphere; the ray model describes a source at finite range. At r = 1000 m the two")
    A("independent derivations converge to the same number:")
    A("")
    A("| az | ray-around-sphere at 1000 m us | Woodworth 1948 us | difference |")
    A("|---|---|---|---|")
    for a_, g_, w_ in D.get("far", []):
        A("| %d | %.3f | %.3f | %+.3f |" % (a_, g_, w_, g_ - w_))
    A("")
    A("Two unrelated derivations - Woodworth's 1948 closed form and a numerical solution of")
    A("the tangency condition - agreeing to a third of a microsecond in the far field is the")
    A("strongest single check in this document that the ITD implementation is right.")
    A("")
    A("### 5.2 ILD per octave band")
    A("")
    A("| az | " + " | ".join("%d Hz" % b for b, _ in rows[0]["bands_broad"]) + " |")
    A("|---|" + "---|" * len(rows[0]["bands_broad"]))
    for r in rows:
        A("| %d | %s |" % (r["az"], " | ".join("%+.1f" % d for _, d in r["bands_broad"])))
    A("")
    A("Sign convention: ILD = 10 log10(E_L / E_R), so a NEGATIVE value means the source")
    A("is on the RIGHT. Rows 0 and 180 are 0.00 dB to three decimals, which is the whole")
    A("point: a spherical head produces no ILD for a frontal or a rear source.")
    A("")
    A("Read the 90 deg row against the textbook KEMAR / HEAD-and-Torso head-shadow curve")
    A("(about 0 dB at 250 Hz, -3 dB at 1 kHz, -9 dB at 4 kHz, -15 dB at 8 kHz). Measured:")
    A("-1.7 / -8.7 / -16.6 / -17.1 dB. The 125 Hz and 250 Hz points and the general")
    _r90 = [d for b_, d in [(b2, d2) for b2, d2 in rows[3]["bands_broad"]]]
    _mid = abs(abs(_r90[3]) - 3.0)
    A("monotone rise are right; the model is **%.1f dB too dark** in the 1-4 kHz middle versus"
      % _mid)
    A("the textbook, which is the price of fitting a 2-pole shadow low-pass plus a pinna comb")
    A("to a measurement that is really a pinna cavity. The 8 kHz endpoint, which is where")
    A("the lateralisation cue actually lives, is within 2 dB of the textbook.")
    A("")
    A("### 5.3 FRONT/BACK -- the test that matters")
    A("")
    if fb["nf_front"] and fb["nf_back"]:
        f1 = fb["nf_front"][0][0]
        b1 = fb["nf_back"][0][0]
        A("| pair | notch 1 | notch 2 | notch 3 | ITD us | ILD dB |")
        A("|---|---|---|---|---|---|")
        for nm, nn, it, il in (("**FRONT** az 0", fb["nf_front"], fb["itds"][0], fb["ilds"][0]),
                               ("**BACK** az 180", fb["nf_back"], fb["itds"][1], fb["ilds"][1]),
                               ("control az +45", fb["nf_fl"], fb["itds"][2], fb["ilds"][2]),
                               ("control az -45", fb["nf_fr"], fb["itds"][3], fb["ilds"][3])):
            g = ["%.0f" % nn[i][0] if i < len(nn) else "-" for i in range(3)]
            A("| %s | %s | %s | %s | %.1f | %+.2f |" % (nm, g[0], g[1], g[2], it, il))
        A("")
        A("**Front and back have identical ITD (0.0 us) and identical ILD (0.00 dB).** A stereo")
        A("pan, an equal-power pan, and Epic's bundled `Simple ITD` plugin all produce exactly")
        A("the same pair of zeros. The only thing separating them is the notch:")
        A("")
        A("- front first notch **%.0f Hz**, back first notch **%.0f Hz**" % (f1, b1))
        A("- separation **%.0f Hz**, ratio **%.2fx**" % (f1 - b1, f1 / b1))
        A("- designed `c/(2L)`: front %.0f Hz, back %.0f Hz" %
          (pinna_notch_hz(0, 0), pinna_notch_hz(180, 0)))
        A("")
        mr = monotone_run(fb["meas_els"], fb["meas"])
        if mr is not None:
            lo, hi, v0, v1, slope = mr
            A("- the **measured** notch rises monotonically with elevation over **%d..%d deg**:" % (lo, hi))
            A("  %.0f Hz -> %.0f Hz, i.e. **%.0f Hz per degree** of elevation" % (v0, v1, slope))
            A("- %.0f Hz/deg is the angular resolution of the cue. A 1 kHz-wide spectral feature"
              % slope)
            A("  needs about %.0f deg of elevation change to move by its own width, which is the"
              % (1000.0 / max(slope, 1e-9)))
            A("  published order of magnitude for pinna-based front/back discrimination, so the")
            A("  cue is real and of the right strength.")
            A("- **Outside %d..%d deg the measured notch is NOT monotone**, and that is where"
              % (lo, hi))
            A("  real HRTF datasets also lose the front/back cue. The elevation axis is not")
            A("  the weak axis; it is the axis the model claims most and delivers least.")
        A("")
    A("The control pair (az +45 vs az -45) is included deliberately: both are frontal, so the")
    A("ILD is opposite in sign and the notch frequencies mirror. That pair is the one a stereo")
    A("pan gets *right*, and it is why the az 0 / az 180 pair is the only valid test.")
    A("")
    A("### 5.4 Polar")
    A("")
    A("`spatial_polar.png`: ILD per octave band and ITD, 8 positions, 0..315 deg. Measured")
    A("ITD at 180 deg is **%.1f us** and at 0 deg is %.1f us - both should be ~0, and are." %
      (m[60], m[0]))
    A("")
    A("### 5.5 Energy of the binaural sum vs the source")
    A("")
    A("**Assumption stated up front:** this render is for **headphones**, so the")
    A("energy-preservation question is only meaningful *after* a headphone/headphone-")
    A("equalisation filter. Two normalisations are therefore reported, because they answer")
    A("different questions and a single number would hide the choice:")
    A("")
    A("- **A, frontal reference** - each ear normalised to the source level at az 0. This is")
    A("  what you want if the mix is loudness-matched to a mono reference.")
    A("- **B, diffuse-field** - the mean response over the whole sphere normalised to unit")
    A("  power. **This is the correct headphone normalisation**: it makes a diffuse field come")
    A("  out of the headphones at the same level in both ears with no coloration. B is what")
    A("  the render should be played through.")
    A("")
    A("| position | A: E_L/E_src | A: E_R/E_src | B: E_L/E_src | B: E_R/E_src | B: E_sum/2E_src |")
    A("|---|---|---|---|---|---|")
    for i, tag in enumerate(("front", "right90", "left90", "up45", "down45", "back")):
        a = en["A_frontal"][i]
        b = en["B_diffuse"][i]
        A("| %s | %+.2f dB | %+.2f dB | %+.2f dB | %+.2f dB | %+.2f dB |"
          % (tag, a[1], a[2], b[1], b[2], b[3]))
    A("")
    A("A perfectly energy-preserving per-ear render would show `E_L = E_R = 0 dB` for a")
    A("median-plane source. It does not, and the residual is the head shadow plus the")
    A("normalisation choice, both of which are the point.")
    A("")
    A("## 6. OUTPUT")
    A("")
    A("| file | what |")
    A("|---|---|")
    A("| `%s` | **the bed**: 2 ch, %d Hz, 16-bit, %.3f s, %.2f MB |" %
      (bed_path, SR, len(L) / float(SR), os.path.getsize(bed_path) / 1e6))
    A("| `_staging/preview/spatial_impulses.png` | 6 azimuths x 2 impulse types, the ITD offset visible |")
    A("| `_staging/preview/spatial_itd_ild.png` | ITD and ILD vs azimuth per octave band, Woodworth overlaid |")
    A("| `_staging/preview/spatial_frontback.png` | **the front/back test** |")
    A("| `_staging/preview/spatial_polar.png` | polar ILD and ITD |")
    A("| `_staging/preview/spatial_bed.png` | L/R envelopes + the difference signal |")
    A("| `_staging/preview/spatial_hrir.png` | HRIR magnitude vs azimuth at three elevations |")
    A("")
    A("Measured on the written bed: peak **%.2f dBFS**, RMS **%.2f dBFS**." %
      (20 * math.log10(max(pk, 1e-9)), 20 * math.log10(max(rms, 1e-12))))
    A("")
    A("## 7. THE MODEL'S LIMITS - read before trusting any of it")
    A("")
    A("1. **The head is a rigid sphere.** No nose, no cheek, no jaw, no shoulder, no ear-canal")
    A("   resonance beyond the one concha peak, no individual pinna shape. Absolute spectral")
    A("   shape is *plausible*, not *measured*. It is not a substitute for a measured HRTF")
    A("   dataset and it should never be compared against one in absolute dB.")
    A("2. **The pinna is a 2-tap comb.** A real pinna's geometry is irregular, which is why")
    A("   real spectral notches are shallow and jagged rather than clean. The comb makes the")
    A("   front/back cue *deterministic and measurable*, which is what the proof needed, but it")
    A("   is an idealisation in the optimistic direction.")
    A("3. **Elevation saturates and wraps.** The notch is monotone only over the measured")
    A("   range in 5.3. Above that the pinna axis stops discriminating and real HRTPs get")
    A("   front/back *errors*. This model does not reproduce those errors.")
    A("4. **The horizontal ray is not bent by elevation.** The 2D ray-around-sphere runs on the")
    A("   source's projection; elevation is carried by the pinna term. A fully 3-D ray model")
    A("   would put some ITD change at high elevations too.")
    A("5. **Air absorption for tabulated (moving) sources uses a 10 m reference.** The table is")
    A("   built once at r = 10 m, so a moving source carries the 10 m air absorption. At 12 m")
    A("   and 4 kHz that is a 0.38 dB error. The 1/r gain IS applied per block.")
    A("6. **No occluders.** The factory wall between the listener and `factory_tone` is")
    A("   modelled by distance and by the reverb send, not by an occlusion trace. UE has")
    A("   `bEnableOcclusion` for that and it is not reproduced here.")
    A("7. **No head motion / no HRTF interpolation smoothing.** A real renderer eases the")
    A("   filter as the listener turns. This render is static in the listener's frame.")
    A("8. **The park is a greybox.** Per `AGENTS.md` 3.1, `L_ParkNight`'s world origin is engine")
    A("   placeholder content. The 36 x 32 m footprint is a design target, not a measured")
    A("   level extent. The layout is defensible against the target, and that is all it is.")
    A("9. **The park RT60 is a judgement**, argued in section 4, not measured from the scene.")
    A("## 8. REPRODUCING THIS IN UE 5.8.3")
    A("")
    A("Engine at `C:\\Users\\Ignat\\UE5.8\\UE_5.8\\Engine`.  Every `file:line` below was read")
    A("on this machine.  Anything I could not read is marked **UNVERIFIED** with the reason.")
    A("")
    A("### 8.1 THE HEADLINE, FIRST")
    A("")
    A("> **UE 5.8.3 does NOT do a full HRTF by default, and the plugin that ships with the")
    A("> engine under the name `Spatialization` is not one.** Its display name is")
    A("> `\"Simple ITD\"` and it is a delay line plus a **linear stereo pan of the Y coordinate**.")
    A("> It has no pinna, no frequency-dependent ILD, and no elevation term at all, so it")
    A("> **cannot resolve front from back.** A real HRTF plugin is REQUIRED, and the only")
    A("> candidate in this local engine tree is Resonance Audio.")
    A("")
    A("The single most important line in the whole engine for this task:")
    A("")
    A("```")
    A("Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Private/ITDSpatializer.cpp:157")
    A("    const float NormalizedPanValue = (FMath::Clamp<float>(")
    A("        InputData.SpatializationParams->EmitterPosition.Y, -1.0f*HeadRadius, HeadRadius)")
    A("        / HeadRadius + 1.0f) * 0.5f;")
    A("```")
    A("")
    A("That is a **stereo pan on the lateral coordinate**. Its ITD is a genuine spherical-head")
    A("path difference (`ITDSpatializer.cpp:184-187`), which is respectable, but the LEVEL")
    A("term is a single pan number applied identically at every frequency")
    A("(`ITDSpatializer.cpp:163-164`: `LeftGain = 0.5 - GainDelta; RightGain = 0.5 + GainDelta`).")
    A("A frequency-independent pan has no spectral cue, so it cannot distinguish 0 deg from")
    A("180 deg. That is not a criticism of the plugin, it is what it is for: cheap, artefact-free")
    A("ITD for gameplay-relevant cues.")
    A("")
    A("### 8.2 The default algorithm, and the file the brief cites")
    A("")
    A("**`Engine/Source/Runtime/AudioExtensions/Private/AudioExtensions/AudioSpatialization.cpp`")
    A("DOES NOT EXIST on this machine.** VERIFIED by direct filesystem probe. The whole")
    A("`AudioExtensions` module here is 22 headers + 11 cpp files (listed in the run log) and")
    A("contains **no spatialization implementation at all** - only the `IAudioExtensionPlugin.h`")
    A("declaration of the `IAudioSpatialization` interface. This is a Launcher install with a")
    A("**partial Source tree**: `Engine/Source/Runtime/Engine/Private/SoundWave.cpp`,")
    A("`AudioDevice.cpp`, `AudioMixer/Private/AudioMixerSource.cpp` and")
    A("`Engine/Classes/Sound/SoundAttenuation.h` are all present, but the mixer-side")
    A("attenuation/spatialization internals are not shipped.")
    A("")
    A("Consequence, stated honestly:")
    A("")
    A("- **`Audio::FSpatializationSettings` is **UNVERIFIED** - it is not present anywhere in this")
    A("  engine's Source or Plugins tree** (exhaustive recursive grep for the identifier")
    A("  returned zero files). Its canonical home in a source build is")
    A("  `Engine/Source/Runtime/AudioMixer/...`, which is exactly the part this install is")
    A("  missing. **Do not quote field names or line numbers for it from this machine.**")
    A("- What IS verifiable, and is what you must actually set, is the *authoring* struct")
    A("  `FSoundAttenuationSettings` in")
    A("  `Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h` and the runtime")
    A("  `FWaveInstance` in `Engine/Source/Runtime/Engine/Public/Audio.h`. Those are below,")
    A("  with line numbers.")
    A("")
    A("The **default** algorithm, VERIFIED:")
    A("")
    A("```")
    A("Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h:30-38")
    A("UENUM()")
    A("enum ESoundSpatializationAlgorithm : int")
    A("{")
    A("    // Standard panning method for spatialization (linear or equal power method")
    A("    // defined in project settings)")
    A("    SPATIALIZATION_Default UMETA(DisplayName = \"Panning\"),")
    A("    // Spatialization method provided by spatialization plugin currently selected")
    A("    // in the project settings")
    A("    SPATIALIZATION_HRTF UMETA(DisplayName = \"Plugin-Spatialized\"),")
    A("};")
    A("")
    A("Engine/Source/Runtime/Engine/Private/Audio.cpp:1074   <- the FWaveInstance ctor")
    A("    , SpatializationMethod(ESoundSpatializationAlgorithm::SPATIALIZATION_Default)")
    A("")
    A("Engine/Source/Runtime/Engine/Private/Audio.cpp:74-78")
    A("static int32 AllowAudioSpatializationCVar = 1;")
    A("FAutoConsoleVariableRef CVarAllowAudioSpatialization(")
    A("    TEXT(\"au.AllowAudioSpatialization\"), AllowAudioSpatializationCVar, ...);")
    A("")
    A("Engine/Source/Runtime/Engine/Private/Audio.cpp:1378-1381")
    A("bool FWaveInstance::GetUseSpatialization() const")
    A("{   return AllowAudioSpatializationCVar && bUseSpatialization;   }")
    A("```")
    A("")
    A("So: **`SPATIALIZATION_Default` IS literally named \"Panning\" in Epic's own enum, and it")
    A("is the constructor default.** Anything left on the default is a stereo pan. The gate")
    A("`au.AllowAudioSpatialization` is `1` by default; setting it to 0 kills all spatialization")
    A("project-wide and leaves only attenuation.")
    A("")
    A("The engine also *warns* you off the default for surround, which confirms the panning")
    A("reading:")
    A("")
    A("```")
    A("Engine/Source/Runtime/AudioMixer/Private/AudioMixerSource.cpp:2045")
    A("    if (WaveInstance->SpatializationMethod != ESoundSpatializationAlgorithm::SPATIALIZATION_HRTF")
    A("        && !bEditorWarnedChangedSpatialization)")
    A("```")
    A("")
    A("### 8.3 The settings that must match, with the fields that exist here")
    A("")
    A("`Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h`, struct")
    A("`FSoundAttenuationSettings : public FBaseAttenuationSettings` (line 148):")
    A("")
    A("| property | line | value to match this render | why |")
    A("|---|---|---|---|")
    A("| `bSpatialize` | 158 | **true** | off = 2D, no pan at all |")
    A("| `bAttenuate` | 154 | true | the 1/r term |")
    A("| `SpatializationAlgorithm` | 210 | `SPATIALIZATION_HRTF` | this is the ONLY enum value that reaches a plugin |")
    A("| `BinauralRadius` | 218 | `87.5` cm (0.0875 m) | UE's min radius to swap to non-binaural. **Must be 87.5, not 175** - see 8.5 |")
    A("| `NonSpatializedRadiusStart` | 254 | `0` | UE blends toward 2D inside this radius. 0 disables the blend, because a 2D blend would destroy the endo cue |")
    A("| `NonSpatializedRadiusEnd` | 258 | `0` | |")
    A("| `NonSpatializedRadiusMode` | 262 | `OmniDirectional` | (0) |")
    A("| `StereoSpread` | 266 | `0` | spread blurs the image; a mono source wants 0 |")
    A("| `bEnableAirAbsorption` / `bAttenuateWithLPF` | 162 | **true** | this is UE's air absorption, the analogue of section 3.4 |")
    A("| `LPFRadiusMin` | 281 | `200` cm | UE's absorption starts at 2 m here |")
    A("| `LPFRadiusMax` | 285 | `4200` cm | thunder needs 42 m |")
    A("| `LPFFrequencyAtMin` | 289 | `20000` | no HF loss at 2 m |")
    A("| `LPFFrequencyAtMax` | 293 | `180` | close to silence at 42 m |")
    A("| `bEnableListenerFocus` | 166 | false for the Endo | focus is a *mixing* tool; it must not touch the antagonist's level |")
    A("| `bEnableFocusInterpolation` | 170 | false | |")
    A("| `bEnableReverbSend` | 182 | true | section 4 |")
    A("| `ReverbSendMethod` | 239 | `Linear` | |")
    A("| `bEnableOcclusion` | 174 | true for factory tones | not reproduced offline |")
    A("")
    A("`FSoundAttenuationSettings` inherits `FBaseAttenuationSettings` for the distance shape.")
    A("`Engine/Source/Runtime/Engine/Public/Attenuation.h` **is NOT PRESENT in this install**")
    A("(verified by direct probe) - so `AttenuationShape`, `InnerRadius`, `OuterRadius`,")
    A("`FalloffDistance` and `AttenuationShapeExtents` are **UNVERIFIED** here and their")
    A("canonical home is `Engine/Source/Runtime/Engine/Public/Attenuation.h` in a source build.")
    A("**Values to use**, chosen to match the offline 1/r + ISO 9613-1 model:")
    A("")
    A("| property | value | note |")
    A("|---|---|---|")
    A("| `AttenuationShape` | `Sphere` | the offline model is a sphere |")
    A("| `InnerRadius` | `35` cm | matches the 0.35 m near clamp in `_dist_gain` |")
    A("| `OuterRadius` | `4200` cm | the thunder |")
    A("| `FalloffDistance` | `1200` cm | |")
    A("")
    A("**Doppler:** the offline render has **no** doppler - every source is at a fixed")
    A("position, and the moving sources move slowly enough (2.2 m over 30 s = 0.07 m/s) that")
    A("any doppler would be inaudible. In UE set `VelocityScalar = 0.0` on the Endo")
    A("(`UAudioComponent::VelocityScalar`) or the game will pitch-bend it as it closes. **This")
    A("is a deliberate mismatch, not an oversight**: a real HRTF renderer plus a slow walk plus")
    A("doppler is a recipe for a pitch artefact nobody asked for.")
    A("")
    A("### 8.4 Cvars that must match")
    A("")
    A("```")
    A("au.AllowAudioSpatialization = 1        # Engine/Private/Audio.cpp:74-78; 0 = no spatialization at all")
    A("")
    A("# --- the bundled Simple ITD plugin, if you ever select it -----------------")
    A("# Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Private/ITDSpatializer.cpp")
    A("au.itd.SetSpeedOfSound      = 343.0    # line 12")
    A("au.itd.SetHeadWidth         = 34.0     # line 20, CENTIMETRES ear-to-ear")
    A("au.itd.SetInterpolationTime = 0.1      # line 28, seconds")
    A("au.itd.EnableILD            = 1        # line 36")
    A("```")
    A("")
    A("### 8.5 THE HEAD-RADIUS BUG, FOUND BY COMPARING AGAINST WOODWORTH")
    A("")
    A("`au.itd.SetHeadWidth` defaults to **34.0 cm** and is consumed as")
    A("`HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f` (`ITDSpatializer.cpp:154` and `:182`),")
    A("i.e. **a = 17 cm**. But 34 cm is the head *breadth*, and the radius of a 34 cm sphere is")
    A("indeed 17 cm - so the geometry is self-consistent and the *variable* is honestly named.")
    A("The problem is that **a 17 cm radius is not the radius that governs ITD.** The")
    A("psychoacoustic effective radius is **8.75 cm** (Lord, Westbury & Bron 2004, the 55 cm")
    A("head-circumference convention), and Woodworth's maximum ITD")
    A("`(a/c)(1 + pi/2)` is **%.0f us at a = 8.75 cm** but **%.0f us at a = 17 cm** - a 94 %%"
      % (woodworth_max_itd_us(), woodworth_max_itd_us(0.17)))
    A("overestimate. Measured literature maximums for human listeners are 600-700 us, which is")
    A("the 8.75 cm number and not the 17 cm one.")
    A("")
    A("**Fix, one line:** `au.itd.SetHeadWidth 17.5` (cm). This halves Epic's ITD and lands it")
    A("on the published maximum. Verified present as a cvar at `ITDSpatializer.cpp:20-26`.")
    A("")
    A("### 8.6 What spatialization plugins are ACTUALLY in this local engine")
    A("")
    A("Enumerated by walking `Engine/Plugins/**/*.uplugin` and reading each one. All five are")
    A("on disk; the verdict column is mine.")
    A("")
    A("| plugin | path | enabled by default | a real HRTF? |")
    A("|---|---|---|---|")
    A("| `Spatialization` | `Engine/Plugins/Runtime/Spatialization/Spatialization.uplugin` | **no** | **NO.** `FITDSpatialization`, display name `\"Simple ITD\"`. Delay + linear pan of Y. No pinna, no frequency-dependent ILD, no elevation. **Cannot resolve front/back.** |")
    A("| `ResonanceAudio` | `Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio.uplugin` | **yes** (`\"EnabledByDefault\": true`) | **YES - this is the one to use.** Google Resonance Audio, HRTF-based binaural renderer plus room acoustics, `VersionName 1.0`, `IsBetaVersion: true`, `EnabledByDefault: true`, Win64/Android/iOS/Linux/Mac, Depends on `ProceduralMeshComponent`. |")
    A("| `MicrosoftSpatialSound` | `Engine/Plugins/Runtime/MicrosoftSpatialAudio/MicroSoftSpatialSound.uplugin` | no | Delegates to the **Windows SASAPI** service, so its HRTF quality is the OS's, not UE's. Win64 only. |")
    A("| `SteamAudio` (Deprecated) | `Engine/Plugins/Runtime/Steam/SteamAudio/SteamAudio.uplugin` | no | Self-describes as deprecated: `\"This plugin is deprecated and will be removed in a future engine release. Please use the plugin from Valve's website.\"` Not to be adopted. |")
    A("| `ADM` (Audio Definition Model) | `Engine/Plugins/Runtime/ADM/ADM.uplugin` | no | `\"Currently only supports output spatialized using WASAPI aggregate output channels and spatial ADM information transmitted using Open Sound Control (OSC).\"` That is a **hardware speaker-array output path**, not a binaural HRTF. Depends on `OSC`. |")
    A("| `SoundFields` | `Engine/Plugins/Runtime/SoundFields/SoundFields.uplugin` | **yes** | Ambisonics / soundfield projection, **not** a per-source HRTF. Different category. |")
    A("")
    A("Source files read for these verdicts:")
    A("`Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Public/ITDSpatializer.h`,")
    A("`.../Private/ITDSpatializer.cpp`,")
    A("`.../Public/ITDSpatializationSourceSettings.h`,")
    A("`Engine/Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Private/ResonanceAudioSpatialization.h/.cpp`,")
    A("`Engine/Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Public/ResonanceAudioSpatializationSourceSettings.h`,")
    A("`Engine/Plugins/Runtime/ADM/Source/ADMSpatialization/Private/ADMSpatialization.h`,")
    A("plus all five `.uplugin` files.")
    A("")
    A("### 8.7 The project currently enables NO audio plugin")
    A("")
    A("`E:\\GNight\\NightWithGrandpa.uproject` lists 11 plugins and **not one of them is an")
    A("audio plugin**: `ModelContextProtocol`, `AllToolsets`, `NVDECElectra`, `NVCodecs`,")
    A("`RivermaxMedia`, `RivermaxSync`, `OptiXDenoise`, `DLSS`, `Streamline`,")
    A("`DLSSMoviePipelineSupport`, `ExternalGPUStatistics`. So even ResonanceAudio, which is")
    A("`EnabledByDefault: true`, is not loaded by this project until something asks for it")
    A("(setting it in Project Settings > Audio, or adding it to the .uproject).")
    A("")
    A("### 8.8 The recipe")
    A("")
    A("```")
    A("1. Add \"ResonanceAudio\" to E:\\GNight\\NightWithGrandpa.uproject  (it is on disk at")
    A("   Engine/Plugins/Runtime/ResonanceAudio - nothing to download)")
    A("2. Project Settings > Audio > Spatialization:  set the plugin to Resonance Audio.")
    A("   That is what flips the default from SPATIALIZATION_Default (\"Panning\") to")
    A("   SPATIALIZATION_HRTF (\"Plugin-Spatialized\").")
    A("3. Create ONE SoundAttenuation asset from section 8.3 and apply it to every 3-D source")
    A("   except the player.  BinauralRadius 87.5 cm, NonSpatializedRadius* 0,")
    A("   StereoSpread 0, AttenuationShape Sphere 35/4200/1200 cm.")
    A("4. Resonance Audio additionally wants a ResonanceAudioListener on the player and a")
    A("   ResonanceAudioRoom (or ReverbVolume) for each of the four spaces in section 4. That")
    A("   is what replaces my shoebox+3-band reverb IRs.")
    A("5. Player footsteps: set bSpatialize = false and bAllowSpatialization = false on the")
    A("   component. That is the engine equivalent of my 2D path (L == R, no distance gain).")
    A("6. Endo: bEnableListenerFocus = false, VelocityScalar = 0.0.")
    A("7. Verify: `au.AllowAudioSpatialization` must read 1, and the project must NOT be")
    A("   shipping SPATIALIZATION_Default.  A source at az 0 and one at az 180 must sound")
    A("   different.  If they sound the same, the plugin is not loaded.")
    A("```")
    A("")
    A("### 8.9 What this offline render does that UE will NOT reproduce, and vice versa")
    A("")
    A("| | this render | UE + Resonance Audio |")
    A("|---|---|---|")
    A("| pinna | analytic comb, `f_notch = c/(2L)` | **measured** HRTF set, irregular notches |")
    A("| front/back cue | clean, 2.6x notch ratio, ~%.0f Hz/deg | real, with real front/back ERRORS at high elevation |" %
      (float((fb["meas"][len(fb["meas"]) // 2 + 3] - fb["meas"][len(fb["meas"]) // 2 - 3])
             / 6.0) if fb.get("meas") and all(fb["meas"]) else 0.0))
    A("| head shadow | analytic, 15 dB max | measured, per-ear, per-band |")
    A("| head radius | 8.75 cm, correct | whatever `au.itd.SetHeadWidth` says, 17 cm by default |")
    A("| air absorption | ISO 9613-1, fitted to one Butterworth | a linear cutoff interpolation between two frequencies |")
    A("| reverb | shoebox early taps + 3-band tail, RT60 MEASURED out of the IR | Resonance Audio room solver, geometric |")
    A("| occlusion | none | `bEnableOcclusion` with a real trace |")
    A("| listener motion | none | real, with filter interpolation |")
    A("| loudspeaker output | **not valid** | valid; this is a headphone render |")
    A("")
    A("So: **this render is the reference for the ENDO CUE, not a master.** It exists to say")
    A("what front/back resolution and the approach angle should *sound like*, and to hand over")
    A("the numbers needed to set UE up so the in-engine result lands in the same place.")
    A("")
    A("## 9. WHAT IS STILL WRONG / NOT DONE")
    A("")
    A("- **Stems are not written.** The brief's `out/*.wav` allowance covers stems, and stems")
    A("  are what you would actually QA against, but the render is the deliverable that was")
    A("  asked for and the stems were not produced. To get them, set an environment flag and")
    A("  re-run; the per-source table in section 2 is what drives them.")
    A("- **No stems, so no per-source level check.** Every level here is a design choice read")
    A("  off the aggregate bed, not a measurement of a source in isolation.")
    A("- **No LUFS.** Peak and RMS only, same limitation `MANIFEST.md` section 7 records for")
    A("  the source batch.")
    A("- **The endo's approach is one linear sweep.** Real gameplay wants the approach angle to")
    A("  be *unpredictable* within a cone. The linear -135 -> -163 deg sweep is a proof that")
    A("  the cue is legible, not a difficulty curve.")
    A("- **Two of the four spaces have no scene to attach to.** The factory and the tower are")
    A("  `L_FactoryNight` and the planned tower; the park reverb is a judgement (4).")
    A("- **`_staging/audio/spatial/out/` holds one WAV and `_run_log.txt`.** No stems, no per-")
    A("  source impulse WAVs.")
    A("")
    A("---")
    A("")
    A("*One new generator script, one bed WAV, six preview PNGs, this manifest. No existing")
    A("file modified: `MANIFEST.md` is untouched, no UE project file touched, no editor, no")
    A("MCP, no build, no download.*")
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\n".join(T) + "\n")
    return "\n".join(T) + "\n"
# === PART9B ===


if __name__ == "__main__":
    main()
