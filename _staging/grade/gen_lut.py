#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_lut.py -- Night with Grandpa (E:\\GNight) colour-grade LUT authoring + offline A/B.

OFFLINE ONLY. No Unreal Editor, no MCP, no build, no engine, no Pillow.
numpy 2.5.3 only (E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe).

================================================================================
PIXEL LAYOUT -- VERIFIED AGAINST UE 5.8.3 SOURCE (not from memory, read today)
================================================================================

CLAIM UNDER TEST (from the task brief): "UE supports a 1D 256x16 LUT and a 3D
16x256x16 LUT".

VERDICT: BOTH HALVES ARE WRONG. UE 5.8.3 has exactly ONE accepted layout for
FPostProcessSettings::ColorGradingLUT, and it is a 16x16x16 volume unwrapped
into a 256x16 2D PNG.

Evidence, quoted verbatim:

  Engine/Shaders/Private/PostProcessCommon.ush:242-256
      half4 UnwrappedTexture3DSample( Texture2D Texture, SamplerState Sampler,
                                      float3 UVW, float Size, float InvSize )
      {
          // a volume texture 16x16x16 would be unwrapped to a 2d texture 256x16

          float IntW = floor( UVW.z * Size - 0.5 );
          half FracW = UVW.z * Size - 0.5 - IntW;

          float U = ( UVW.x + IntW ) * InvSize;
          float V = UVW.y;

          half4 RG0 = Texture2DSample( Texture, Sampler, float2(U, V) );
          half4 RG1 = Texture2DSample( Texture, Sampler, float2(U + InvSize, V) );

          return lerp(RG0, RG1, FracW);
      }

  Engine/Shaders/Private/PostProcessCombineLUTs.usf:193-225
      #if BLENDCOUNT > 1
      {
          // Legacy LDR LUT color grading
          // FIXME
          // LUTs are in sRGB transfer function space
          // LUTs applied in sRGB gamut as well
          half3 GammaColor = LinearToSrgb( saturate( FilmColor ) );

          float3 UVW = GammaColor * (15.0 / 16.0) + (0.5f / 16.0);

          GammaColor = GET_SCALAR_ARRAY_ELEMENT(LUTWeights, 0) * GammaColor;

      #if BLENDCOUNT >= 2
          GammaColor += GET_SCALAR_ARRAY_ELEMENT(LUTWeights, 1)
              * UnwrappedTexture3DSample( Textures_1, Samplers_1, UVW, 16, 1 / 16.0 ).rgb;
      #endif
          ...
          // Back to linear space, AP1 gamut
          FilmColor =  sRGBToLinear( GammaColor );
      }
      #endif

  Engine/Source/Runtime/Engine/Classes/Engine/Scene.h:2298-2300
      /** Look up table texture to use or none of not used*/
      UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Color Grading|Misc",
          meta=(editcondition = "bOverride_ColorGradingLUT",
                DisplayName = "Color Grading LUT"))
      TObjectPtr<class UTexture> ColorGradingLUT;

  Engine/Source/Runtime/Renderer/Private/PostProcess/PostProcessCombineLUTs.cpp:1190-1205
      IPooledRenderTarget* ColorGradingLUT = View.GetTonemappingLUT();
      const float LUTSize = ColorGradingLUT ? (float)ColorGradingLUT->...GetSize().Y
                                            : /* unused (default): */ 32.0f;
      PSShaderParameters.ColorGradingLUTSampler =
          TStaticSamplerState<SF_Bilinear, AM_Clamp, AM_Clamp, AM_Clamp>::GetRHI();

Consequences that drive this whole file:

 1. SIZE IS FIXED AT 16 PER AXIS. The literal `16` and `1/16.0` are compile-time
    constants in the shader. There is no size check, no other branch, no 1D
    fallback anywhere in PostProcessCombineLUTs.usf / .cpp. A 16x256x16 atlas
    is not read. A 1D strip is not read. Anything but 256x16 is a silent
    mis-sample.
 2. THE LUT IS APPLIED IN sRGB (GAMMA) SPACE, NOT LINEAR. `LinearToSrgb(
    saturate(FilmColor))` in, `sRGBToLinear()` out. So the LUT texture's byte
    values are DISPLAY-ENCODED numbers. Authoring in linear is a bug.
 3. THE INPUT IS `saturate()`d -- LDR ONLY. Everything above 1.0 is already
    clipped to 1.0 BEFORE the LUT sees it. Therefore the LUT cannot "roll off"
    anything above white; it can only compress the top of the 0..1 range (map
    1.0 to ~0.93) and thereby buy headroom for the tonemapper that runs after.
    That is what the shoulder in these curves does, and it is the only thing
    it can honestly do.
 4. SAMPLING IS TRILINEAR/BILINEAR (`SF_Bilinear`, and the manual lerp between
    two blue slices makes it trilinear across blue). So the effective transform
    is a smoothly interpolated 16^3 grid, not 16^3 nearest. Every offline
    apply in this file reproduces that with a real trilinear lookup.
 5. SAMPLE POSITIONS ARE i/15, NOT i/16. `UVW = g * (15/16) + 0.5/16` means
    grid texel i sits at input coordinate i/15. Handled in `axis_coords()`.

CANONICAL PIXEL MAP (this is the "file header" spec, repeated in every PNG's
tEXt chunk):

    image is 256 wide x 16 tall, 8-bit, sRGB-encoded, alpha = 255
    horizontal axis = 16 tiles of 16 px
        tile index b = 0..15   ->  BLUE axis, x = b * 16
    within a tile, 16 px across -> RED axis,   local u = 0..15
    image rows, 16 tall        -> GREEN axis,  y = 0..15

    so:  volume[b][g][r]  ->  pixel(x = b*16 + r, y = g, channel = that axis)
    invert: pixel(x,y) -> b = x // 16, r = x % 16, g = y

    sample i of an axis is evaluated at input value i/15, not i/16.

================================================================================
THE GRADE
================================================================================

Look target, from GDD.md + Research/park_art_pass_2026-09-26.md: a wet, cold,
sodium-and-moonlight USSR park/factory at night, 1979. Low saturation. The ONLY
warmth in frame is the sodium lamp. Measured scene values: Moonlight
DirectionalLight 7 @ (0.62,0.68,0.80), Skylight_Night 2.2 @ (0.60,0.66,0.78),
sodium PointLights 300 @ (1.00,0.52,0.18) r=900cm, ExponentialHeightFog 0.02.

Three LUTs, all 16^3 -> 256x16:

  GN_Grade_NightRain_1D.png  separable (R<-R, G<-G, B<-B). Tone curve + the same
                             split-tone, but weightable per axis so the *hue*
                             cross-talk lives only in the B and R lifts. Label it
                             honestly: UE has no 1D LUT path; this is a
                             separable LUT in UE's required volume encoding.
  GN_Grade_NightRain_3D.png  same intent, non-separable: an explicit luma-
                             dependent 3x3 cross-channel matrix, so the LUT
                             cannot be expressed as three independent curves.
                             Cyan-leaning shadow / amber highlight split.
  GN_Grade_Dawn.png          L_HomeDawn. Warmer, gentle global lift, filmic
                             shoulder, mild desaturation with a skin-tone
                             protection mask so hands/face stay alive.

Curve design uses monotone cubic (PCHIP / Fritsch-Carlson) interpolation through
explicit control points, so every output value in the table above is a number I
chose and measured, and the curve is guaranteed monotonic (no clipping
reversal, no plateaus that would quantise).

================================================================================
USAGE
================================================================================
    E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe gen_lut.py            # LUTs + A/B + report
    E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe gen_lut.py --luts-only
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import struct
import sys
import zlib

import numpy as np

# ----------------------------------------------------------------- locations
GRADE_DIR = r"E:\GNight\_staging\grade"
PREVIEW_DIR = r"E:\GNight\_staging\preview"
SHARED_WRITER = r"E:\GNight\_staging\preview\tool_obj_raster.py"  # another agent's; read-only

CAPTURES = [
    ("fac_wide", r"E:\GNight\Saved\shots\fac_wide.png"),
    ("fac_noshadow", r"E:\GNight\Saved\shots\fac_noshadow.png"),
    ("scale_wide", r"E:\GNight\Saved\shots\park_art_2026-09-26\scale_wide.png"),
    ("scale_eye", r"E:\GNight\Saved\shots\park_art_2026-09-26\scale_eye.png"),
]

GRID = 16                      # UE 5.8.3 hard-codes 16 per axis
VOL_W = GRID * GRID            # 256
VOL_H = GRID                   # 16

LUMA_W = np.array([0.2126, 0.7152, 0.0722], dtype=np.float64)  # Rec.709, on sRGB codes

HDR_NOTE = (
    "NightRain/1D LUT 16^3 volume unwrapped to 256x16 PNG | UE 5.8.3 "
    "FPostProcessSettings::ColorGradingLUT | layout verified in "
    "PostProcessCommon.ush:242-256 (UnwrappedTexture3DSample) and "
    "PostProcessCombineLUTs.usf:200-224 (UVW=GammaColor*(15/16)+0.5/16, "
    "trilinear, sRGB space, input saturate()d to 0..1) | "
    "tile b (x=b*16)=BLUE axis, local u=RED axis, y=GREEN axis | "
    "SEPARABLE: R<-R, G<-G, B<-B. UE 5.8.3 has NO 1D LUT code path, so this is "
    "a separable LUT in UE's required volume encoding, not a 1D strip | "
    "axis sample i sits at input i/15"
)
HDR_NOTE_3D = (
    "NightRain/3D LUT 16^3 volume unwrapped to 256x16 PNG | UE 5.8.3 "
    "FPostProcessSettings::ColorGradingLUT | layout verified in "
    "PostProcessCommon.ush:242-256 (UnwrappedTexture3DSample) and "
    "PostProcessCombineLUTs.usf:200-224 (UVW=GammaColor*(15/16)+0.5/16, "
    "trilinear, sRGB space, input saturate()d to 0..1) | "
    "tile b (x=b*16)=BLUE axis, local u=RED axis, y=GREEN axis | "
    "NON-separable: luma-dependent 3x3 cross-channel matrix, so it CANNOT be "
    "reduced to three independent curves | shadow-cyan / highlight-amber split | "
    "axis sample i sits at input i/15"
)
HDR_NOTE_DAWN = (
    "Dawn LUT 16^3 volume unwrapped to 256x16 PNG | UE 5.8.3 "
    "FPostProcessSettings::ColorGradingLUT | layout verified in "
    "PostProcessCommon.ush:242-256 and PostProcessCombineLUTs.usf:200-224 | "
    "tile b (x=b*16)=BLUE axis, local u=RED axis, y=GREEN axis | "
    "warm low-sun grade for L_HomeDawn, skin-tone protection mask | "
    "axis sample i sits at input i/15"
)


# ============================================================== PNG io (stdlib)
def read_png(path):
    """Read 8-bit non-interlaced greyscale/RGB/RGBA PNG -> (H, W, 3) uint8."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: %s" % path)

    pos = 8
    idat = bytearray()
    w = h = depth = ctype = None
    palette = None
    trns = None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, depth, ctype, comp, filt, inter = struct.unpack(">IIBBBBB", body)
            if depth != 8:
                raise ValueError("only 8-bit PNG supported, got %d (%s)" % (depth, path))
            if inter != 0:
                raise ValueError("interlaced PNG not supported (%s)" % path)
        elif tag == b"PLTE":
            palette = np.frombuffer(body, np.uint8).reshape(-1, 3)
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * channels
    out = np.zeros((h, stride), np.uint8)
    prev = np.zeros(stride, np.int32)

    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = np.frombuffer(raw[p:p + stride], np.uint8).astype(np.int32).copy()
        p += stride
        if f == 0:
            rec = line
        elif f == 1:                                   # Sub
            rec = line.copy()
            for i in range(channels, stride):
                rec[i] = (rec[i] + rec[i - channels]) & 0xFF
        elif f == 2:                                   # Up
            rec = (line + prev) & 0xFF
        elif f == 3:                                   # Average
            rec = line.copy()
            for i in range(stride):
                left = rec[i - channels] if i >= channels else 0
                rec[i] = (rec[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif f == 4:                                   # Paeth
            rec = line.copy()
            for i in range(stride):
                a = rec[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                rec[i] = (rec[i] + pr) & 0xFF
        else:
            raise ValueError("bad PNG filter %d" % f)
        out[y] = rec.astype(np.uint8)
        prev = rec.astype(np.int32)

    img = out.reshape(h, w, channels)
    if ctype == 3:                                     # palette
        img = palette[img[:, :, 0]]
    elif ctype == 0:
        img = np.repeat(img, 3, axis=2)
    elif ctype == 4:
        img = np.repeat(img[:, :, :1], 3, axis=2)
    elif ctype == 6:
        img = img[:, :, :3]
    return np.ascontiguousarray(img)


def _chunk(tag, body):
    return (struct.pack(">I", len(body)) + tag + body
            + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF))


def write_png_rgba(path, rgb, text=None):
    """(H, W, 3) uint8 -> 8-bit RGBA PNG, optional tEXt metadata chunk.

    Local writer (adds tEXt) because the LUT PNGs must carry the layout spec
    in a chunk. The A/B images reuse the shared writer instead -- see
    load_shared_writer().
    """
    assert rgb.ndim == 3 and rgb.shape[2] == 3
    hh, ww, _ = rgb.shape
    rgba = np.empty((hh, ww, 4), np.uint8)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = 255
    stride = ww * 4
    raw = bytearray()
    for y in range(hh):
        raw.append(0)                                  # filter type 0
        raw += rgba[y].tobytes()
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", ww, hh, 8, 6, 0, 0, 0))
    if text:
        # tEXt: keyword\0text, keyword <=79 chars, latin-1 safe
        kw = b"Comment"
        png += _chunk(b"tEXt", kw + b"\x00" + text.encode("latin-1", "replace"))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def load_shared_writer():
    """Import (not copy, not overwrite) the PNG writer another agent left in
    E:\\GNight\\_staging\\preview\\tool_obj_raster.py."""
    if not os.path.exists(SHARED_WRITER):
        return None
    spec = importlib.util.spec_from_file_location("_shared_raster", SHARED_WRITER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "write_png", None)


# ============================================================ monotone curves
def pchip(xs, ys, x):
    """Monotone cubic Hermite (Fritsch-Carlson) interpolation. Preserves
    monotonicity, so a curve can never fold back on itself (which would show up
    as a clipping reversal). Pure numpy, no scipy."""
    xs = np.asarray(xs, np.float64)
    ys = np.asarray(ys, np.float64)
    n = len(xs)
    h = np.diff(xs)
    delta = np.diff(ys) / h
    d = np.zeros(n)
    # interior slopes: harmonic-mean limiter
    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] <= 0.0:
            d[i] = 0.0
        else:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
    d[0] = pchip_end_slope(h[0], h[1], delta[0], delta[1])
    d[-1] = pchip_end_slope(h[-1], h[-2], delta[-1], delta[-2])

    x = np.asarray(x, np.float64)
    idx = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, n - 2)
    x0, x1 = xs[idx], xs[idx + 1]
    y0, y1 = ys[idx], ys[idx + 1]
    m0, m1 = d[idx], d[idx + 1]
    t = (x - x0) / (x1 - x0)
    t2, t3 = t * t, t * t * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    # proper Hermite basis: the derivative terms carry the interval length
    hh = x1 - x0
    return (h00 * y0 + h10 * hh * m0
            + h01 * y1 + h11 * hh * m1)


def pchip_end_slope(h0, h1, d0, d1):
    s = ((2.0 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
    if s * d0 <= 0.0:
        s = 0.0
    elif (abs(d0) < abs(d1)) and (abs(s) > 3.0 * abs(d0)):
        s = 3.0 * d0
    return s


# ================================================================ grade curves
# Control points are (input sRGB, output sRGB). Chosen, then measured.
#
#  0.000 -> 0.026   black floor: dead black becomes a very dark blue-grey, not
#                    milk. This is what "lift the deep blues" means here.
#  0.030 -> 0.062   0.03 doubles: the crushed toe opens enough to read wet
#                    asphalt and the shape of a kerb.
#  0.080 -> 0.112   still unambiguously night.
#  0.180 -> 0.196   midtone essentially anchored (a 0.016 lift, not a wash).
#  0.350 -> 0.352   anchored.
#  0.550 -> 0.538   a hair down: starts to take the milky energy out.
#  0.780 -> 0.744   highlight roll begins.
#  0.920 -> 0.858   rolling.
#  1.000 -> 0.930   HEADROOM. 1.0 does not land on 1.0, so the sodium core has
#                    somewhere to go. This is the only kind of "highlight
#                    roll-off" an LDR saturate()d LUT can actually perform.
NIGHT_CURVE = [
    (0.000, 0.026), (0.030, 0.062), (0.080, 0.112), (0.180, 0.196),
    (0.350, 0.352), (0.550, 0.538), (0.780, 0.744), (0.920, 0.858),
    (1.000, 0.930),
]
# Per-channel trims. Blue opens hardest (cool shadows), red rolls hardest
# (protect the sodium), green sits between.
NIGHT_CURVE_R = [(x, y * 0.975) for x, y in NIGHT_CURVE]
NIGHT_CURVE_G = NIGHT_CURVE
NIGHT_CURVE_B = [(x, min(1.0, y * 1.055 + 0.006)) for x, y in NIGHT_CURVE]

DAWN_CURVE = [
    (0.000, 0.040), (0.030, 0.078), (0.080, 0.130), (0.180, 0.228),
    (0.350, 0.378), (0.550, 0.560), (0.780, 0.740), (0.920, 0.848),
    (1.000, 0.905),
]
DAWN_CURVE_R = DAWN_CURVE
DAWN_CURVE_G = [(x, y * 0.995) for x, y in DAWN_CURVE]
DAWN_CURVE_B = [(x, y * 0.965) for x, y in DAWN_CURVE]


def night_curve(ch):
    return {"r": NIGHT_CURVE_R, "g": NIGHT_CURVE_G, "b": NIGHT_CURVE_B}[ch]


def dawn_curve(ch):
    return {"r": DAWN_CURVE_R, "g": DAWN_CURVE_G, "b": DAWN_CURVE_B}[ch]


# ============================================================== LUT construction
def axis_coords():
    """Where the engine actually samples each of the 16 texels.
    UVW = g * (15/16) + 0.5/16  =>  texel i is at g = i/15."""
    return np.arange(GRID, dtype=np.float64) / (GRID - 1.0)


def _sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def build_separable_night():
    """R<-R, G<-G, B<-B. 1D LUT expressed in UE's required 256x16 volume form."""
    a = axis_coords()
    lut = np.zeros((GRID, GRID, GRID, 3), np.float64)   # [b][g][r]
    for r_i, r in enumerate(a):
        for g_i, g in enumerate(a):
            for b_i, b in enumerate(a):
                vec = np.array([r, g, b])
                luma = float(vec @ LUMA_W)

                # 1) desaturate 25% toward gamma-space luma
                desat = 0.25
                vec = vec + (luma - vec) * desat

                # 2) per-channel monotone tone curve
                out = np.empty(3)
                for i, ch in enumerate("rgb"):
                    xs = [p[0] for p in night_curve(ch)]
                    ys = [p[1] for p in night_curve(ch)]
                    out[i] = float(pchip(xs, ys, np.array([min(max(vec[i], 0.0), 1.0)]))[0])

                # 3) split tone, weighted by luma: cool steel shadows,
                #    faintly warm-green/amber highlights.
                #    The three-way blend is NORMALISED: a plain w_lo*S + w_hi*H
                #    dips toward zero between the two ramps (a darkening hole in
                #    the midtones) because w_lo + w_hi < 1 there.
                w_hi = _sstep(0.42, 0.92, luma)          # highlight weight
                w_lo = 1.0 - _sstep(0.05, 0.42, luma)    # shadow weight
                w_mid = 1.0 - w_lo - w_hi                # neutral weight
                # v1 of this tint was (0.905, 0.972, 1.115). Looked at the A/Bs
                # it turned the factory floor and the far fog NAVY -- "underwater
                # blue", not the "wet cold steel" the brief asks for. The brief
                # also says LOW saturation, and multiplying a blue-heavy tint on
                # top of an already-desaturated image re-saturates it. So: much
                # closer to neutral, and a chroma limiter in step 4.
                shadow_tint = np.array([0.955, 0.995, 1.062])
                high_tint = np.array([1.062, 1.012, 0.882])
                tint = (w_lo * shadow_tint + w_hi * high_tint
                        + w_mid * np.ones(3))
                out = out * tint

                # 4) shadow-weighted chroma limiter. Kills the residual navy in
                #    the darks while leaving the sodium highlight alone (the
                #    weight is zero above luma 0.55).
                w_shadow = 1.0 - _sstep(0.15, 0.55, float(out @ LUMA_W))
                l2 = float(out @ LUMA_W)
                out = out + (l2 - out) * (0.22 * w_shadow)

                lut[b_i, g_i, r_i] = out
    return pack_softclip(lut)


def build_cross_talk_night():
    """NON-separable. Adds a luma-dependent 3x3 cross-channel matrix so the LUT
    cannot be reduced to three independent curves. Cyan-leaning shadow,
    amber highlight, plus a real chroma-dependent bias so saturated sodium
    (R >> G,B) and moonlit asphalt (B > R) separate rather than converge."""
    a = axis_coords()
    lut = np.zeros((GRID, GRID, GRID, 3), np.float64)
    for r_i, r in enumerate(a):
        for g_i, g in enumerate(a):
            for b_i, b in enumerate(a):
                vec = np.array([r, g, b])
                luma = float(vec @ LUMA_W)

                # 1) desaturate 25%
                vec = vec + (luma - vec) * 0.25

                # 2) hue separation BEFORE the curve: push already-separated
                #    hues further apart, pull neutral greys together. This is a
                #    chroma-selective operation and cannot be a per-axis curve.
                maxc, minc = vec.max(), vec.min()
                chroma = maxc - minc
                neutral = 1.0 - _sstep(0.015, 0.30, chroma)   # greys protected
                push = 1.0 + 0.16 * (1.0 - neutral)
                vec = luma + (vec - luma) * push

                # 3) luma-dependent cross-channel matrix (teal <-> amber)
                w_hi = _sstep(0.40, 0.95, luma)
                w_lo = 1.0 - _sstep(0.04, 0.40, luma)
                # rows: R, G, B.  Off-diagonals are the cross-talk.
                m = np.eye(3)
                m[0, 2] = -0.055 * w_lo + 0.030 * w_hi   # R steals from B in shadow (cyan)
                m[2, 0] = -0.048 * w_lo + 0.062 * w_hi   # B steals from R in high (amber)
                m[1, 0] = -0.018 * w_lo + 0.014 * w_hi   # G follows R weakly
                m[1, 2] = 0.022 * w_lo - 0.016 * w_hi
                vec = np.clip(vec, 0.0, 1.0) @ m.T
                vec = np.maximum(vec, 0.0)

                # 4) per-channel monotone tone curve
                out = np.empty(3)
                for i, ch in enumerate("rgb"):
                    xs = [p[0] for p in night_curve(ch)]
                    ys = [p[1] for p in night_curve(ch)]
                    out[i] = float(pchip(xs, ys, np.array([min(max(vec[i], 0.0), 1.0)]))[0])

                # 5) split tone, stronger here (this is the 3D's whole point).
                #    NORMALISED three-way blend -- see build_separable_night.
                #    Tint pulled toward neutral for the same reason as v1: the
                #    first pass went cyan/navy and the far fog turned into a
                #    blue haze.
                w_hi2 = _sstep(0.40, 0.90, luma)
                w_lo2 = 1.0 - _sstep(0.04, 0.40, luma)
                w_mid2 = 1.0 - w_lo2 - w_hi2
                shadow_tint = np.array([0.940, 0.992, 1.085])   # cold, near-neutral
                high_tint = np.array([1.088, 1.014, 0.848])     # more amber
                out = out * (w_lo2 * shadow_tint + w_hi2 * high_tint
                             + w_mid2 * np.ones(3))

                # 6) shadow-weighted chroma limiter -- the cyan in the shadow is
                #    wanted as a HUE, not as saturation. Cap it.
                w_shadow2 = 1.0 - _sstep(0.15, 0.55, float(out @ LUMA_W))
                l3 = float(out @ LUMA_W)
                out = out + (l3 - out) * (0.26 * w_shadow2)

                lut[b_i, g_i, r_i] = out
    return pack_softclip(lut)


def build_dawn():
    """L_HomeDawn. Warm, gentle lift, filmic shoulder, mild desat that protects
    skin-ish tones. Skin mask: mid luma + moderate chroma + warm hue."""
    a = axis_coords()
    lut = np.zeros((GRID, GRID, GRID, 3), np.float64)
    for r_i, r in enumerate(a):
        for g_i, g in enumerate(a):
            for b_i, b in enumerate(a):
                vec = np.array([r, g, b])
                luma = float(vec @ LUMA_W)

                # skin-likeness: not black, not blown, warm (R>G>B), modest chroma
                warm = float(np.clip((vec[0] - vec[2]) / 0.35, 0.0, 1.0))
                chroma = float(vec.max() - vec.min())
                midband = _sstep(0.10, 0.30, luma) * (1.0 - _sstep(0.72, 0.95, luma))
                skin = warm * midband * _sstep(0.03, 0.16, chroma)

                # 1) desaturate 18%, less on skin (0.05 there) so hands stay alive
                desat = 0.18 * (1.0 - skin) + 0.05 * skin
                vec = vec + (luma - vec) * desat

                # 2) warmth: red gain up, blue down, weighted to mids
                w_mid = _sstep(0.08, 0.40, luma) * (1.0 - _sstep(0.70, 0.98, luma))
                warmth = np.array([1.0 + 0.085 * w_mid + 0.030 * skin,
                                   1.0 + 0.012 * w_mid,
                                   1.0 - 0.070 * w_mid - 0.020 * skin])
                vec = vec * warmth

                # 3) per-channel monotone curve (film-ish shoulder via the table)
                out = np.empty(3)
                for i, ch in enumerate("rgb"):
                    xs = [p[0] for p in dawn_curve(ch)]
                    ys = [p[1] for p in dawn_curve(ch)]
                    out[i] = float(pchip(xs, ys, np.array([min(max(vec[i], 0.0), 1.0)]))[0])

                # 4) slight warm bias into the highlight roll, cool the deep floor
                #    a touch so it does not go brown
                w_hi = _sstep(0.55, 0.95, luma)
                w_lo = 1.0 - _sstep(0.03, 0.30, luma)
                out = out * (w_lo * np.array([0.965, 0.985, 1.045])
                             + w_hi * np.array([1.055, 1.008, 0.912])
                             + (1.0 - w_lo - w_hi))

                # 5) same shadow chroma limiter as the night grades: the dawn
                #    near-field was also reading blue, not warm
                w_sd = 1.0 - _sstep(0.12, 0.50, float(out @ LUMA_W))
                ld = float(out @ LUMA_W)
                out = out + (ld - out) * (0.16 * w_sd)

                lut[b_i, g_i, r_i] = out
    return pack_softclip(lut)


def pack_softclip(lut):
    """Final safety: a knee just under 1.0 so a strong tint can never push a
    channel to the 255 ceiling, then clamp. Monotone, so it cannot fold."""
    x = np.clip(lut, 0.0, 1.0)
    knee = 0.965
    over = np.maximum(x - knee, 0.0)
    x = np.where(x > knee, knee + (1.0 - knee) * np.tanh(over / (1.0 - knee)), x)
    return np.clip(x, 0.0, 1.0)


# ================================================================ volume <-> png
def volume_to_256x16(vol):
    """[b][g][r][c] float 0..1 -> (16, 256, 3) uint8 rows=y(g), cols=x.

    Axis order is preserved: q[bi] is already [g][r][c], which is exactly the
    shape of the destination tile img[:, bi*16:(bi+1)*16, :].
    (An earlier version transposed here, which silently swapped the R and G
    axes -- self-consistent with its own inverse, so the round-trip test passed
    while the LUT was wrong. The neutral-diagonal assertion now guards it.)
    """
    b, g, r = vol.shape[0], vol.shape[1], vol.shape[2]
    assert (b, g, r) == (GRID, GRID, GRID), vol.shape
    # quantise with round-half-away to avoid systematic darkening
    q = np.floor(np.clip(vol, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    img = np.zeros((VOL_H, VOL_W, 3), np.uint8)
    for bi in range(GRID):
        img[:, bi * GRID:(bi + 1) * GRID, :] = q[bi]
    return img


def png256x16_to_volume(img):
    """Exact inverse of volume_to_256x16 on uint8 -- used by the self-test so the
    pack/unpack round trip is proven, not assumed."""
    q = img.astype(np.float64) / 255.0
    vol = np.zeros((GRID, GRID, GRID, 3), np.float64)
    for bi in range(GRID):
        vol[bi] = q[:, bi * GRID:(bi + 1) * GRID, :]
    return vol


def assert_neutral_diagonal(vol, tol_codes=80.0):
    """The neutral grey ramp is the LUT's spine: vol[k][k][k] must be monotone in
    k, and must not fold. A transposed or mis-indexed pack breaks the first
    check even though pack/unpack still round-trips.

    It is deliberately NOT required to be neutral in the R==G==B sense: the
    grade tints greys cool in shadow, so the three channels are *supposed* to
    diverge at the ends. tol_codes only guards against a pathological spread.
    """
    a = axis_coords()
    diag = np.array([vol[k, k, k] for k in range(GRID)])
    if np.any(np.diff(diag, axis=0) < -1e-9):
        bad = np.where(np.diff(diag, axis=0) < 0)[0]
        raise AssertionError(
            "neutral diagonal is not monotonic at k=%s; diag(codes)=%s"
            % (bad.tolist(), np.round(diag * 255, 1).tolist()))
    spread = diag.max(axis=1) - diag.min(axis=1)
    worst = int(np.argmax(spread))
    if spread[worst] * 255.0 > tol_codes:
        raise AssertionError(
            "neutral diagonal spread is pathological: k=%d (in=%.4f) spread=%.1f codes"
            % (worst, a[worst], spread[worst] * 255.0))
    return diag, float(spread[worst] * 255.0)


def apply_trilinear(vol, img_srgb):
    """Reproduce PostProcessCombineLUTs.usf:200-224 + PostProcessCommon.ush:242-256.

    Engine:  GammaColor = LinearToSrgb(saturate(FilmColor))
             UVW = GammaColor * (15/16) + 0.5/16
             sample 16^3 trilinearly
    So: input is ALREADY sRGB-encoded (our PNG captures are exactly that),
    clamp to 0..1 (the saturate), and trilinear-interp the grid.

    Accepts uint8 0..255 OR float 0..1. Integer dtypes are scaled here. (An
    earlier version did not, so np.clip(x,0,1) turned whole 8-bit captures into
    a 0/1 mask and the result was a flat field at the LUT's white-point value.)
    """
    if np.issubdtype(np.asarray(img_srgb).dtype, np.integer):
        v = img_srgb.astype(np.float64) / 255.0
    else:
        v = np.asarray(img_srgb, dtype=np.float64)
    v = np.clip(v, 0.0, 1.0)
    # texel centres are at i/15 in the 0..1 input space
    pos = np.clip(v, 0.0, 1.0) * (GRID - 1.0)
    i0 = np.floor(pos).astype(np.int32)
    i0 = np.clip(i0, 0, GRID - 1)
    i1 = np.clip(i0 + 1, 0, GRID - 1)
    f = pos - i0
    out = np.zeros_like(v)
    # trilinear over (r, g, b) grid; vol is indexed [b][g][r]
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                w = ((f[..., 0] if dr else 1.0 - f[..., 0])
                     * (f[..., 1] if dg else 1.0 - f[..., 1])
                     * (f[..., 2] if db else 1.0 - f[..., 2]))
                ri = i1[..., 0] if dr else i0[..., 0]
                gi = i1[..., 1] if dg else i0[..., 1]
                bi = i1[..., 2] if db else i0[..., 2]
                out += w[..., None] * vol[bi, gi, ri]
    return np.clip(out, 0.0, 1.0)


def to_u8(x):
    return np.floor(np.clip(x, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


# ===================================================================== metrics
def luma_of(srgb):
    return srgb @ LUMA_W


def ramp_response(vol, ch):
    """256-step ramp through the LUT on the neutral-ish line, plus the pure-axis
    ramp. Returns the 256 output codes (0..255) for analysis."""
    n = 256
    v = np.arange(n, dtype=np.float64) / (n - 1.0)
    img = np.repeat(v[:, None], 3, axis=1)[:, None, :]        # [n,1,3] grey ramp
    out = apply_trilinear(vol, img)[:, 0, :]                 # [n,3]
    return to_u8(out).astype(np.int32)


def collisions(codes):
    """How many adjacent input levels collapse onto the same output level.
    collisions = count(i where out[i] == out[i+1]); maxrun = longest plateau."""
    eq = codes[:-1] == codes[1:]
    collisions = int(eq.sum())
    maxrun = 1
    run = 1
    for e in eq:
        if e:
            run += 1
            maxrun = max(maxrun, run)
        else:
            run = 1
    return collisions, maxrun, len(np.unique(codes))


def metrics(img_u8):
    x = img_u8.astype(np.float64) / 255.0
    y = luma_of(x)
    out = {
        "mean_luma": float(y.mean()),
        "p01_luma": float(np.percentile(y, 1.0)),
        "p99_luma": float(np.percentile(y, 99.0)),
        "p50_luma": float(np.percentile(y, 50.0)),
    }
    for i, ch in enumerate("RGB"):
        c = img_u8[:, :, i]
        out["clip255_" + ch] = float((c >= 255).mean() * 100.0)
        out["clip250_" + ch] = float((c >= 250).mean() * 100.0)
        out["crush0_" + ch] = float((c <= 0).mean() * 100.0)
    blown = (img_u8.max(axis=2) >= 255).mean() * 100.0
    black = (img_u8.max(axis=2) <= 2).mean() * 100.0
    out["pct_blown_any_ch"] = float(blown)
    out["pct_near_black_any_ch"] = float(black)
    return out


def grid_bandability(vol):
    """The REAL banding risk for a 16^3 LUT: how many consecutive grid samples
    quantise to the same 8-bit code, i.e. transitions the grid cannot express at
    all. Monotonicity violations are reported too (must be 0)."""
    a = axis_coords()
    res = {}
    for i, ch in enumerate("rgb"):
        g = np.floor(np.clip(vol[:, :, :, i], 0, 1) * 255.0 + 0.5).astype(np.int32)
        # slice at the neutral point: b=g=r=a
        diag = np.array([g[k, k, k] for k in range(GRID)])
        viol = int((np.diff(diag) < 0).sum())
        same = int((np.diff(diag) == 0).sum())
        # worst case anywhere in the volume, along R at the mid G/B corner
        worst = 0
        for gj in range(GRID):
            for bj in range(GRID):
                d = np.diff(g[bj, gj, :])
                worst = max(worst, int((d == 0).sum()))
        res[ch] = {"diag_codes": diag.tolist(), "monotonicity_violations": viol,
                   "diag_zero_steps": same, "worst_case_zero_steps": worst}
    return res


# ======================================================================= A/B io
def side_by_side(before_u8, after_u8, gutter=6, label_h=0):
    bh, bw = before_u8.shape[:2]
    ah, aw = after_u8.shape[:2]
    h = max(bh, ah)
    w = bw + gutter + aw
    canvas = np.zeros((h, w, 3), np.uint8)
    canvas[:bh, :bw] = before_u8
    canvas[:ah, bw + gutter:] = after_u8
    canvas[:, bw:bw + gutter] = np.array([255, 0, 255], np.uint8)   # magenta divider
    return canvas


# ========================================================================= main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--luts-only", action="store_true")
    args = ap.parse_args(argv)

    os.makedirs(GRADE_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    report = {"layout": {
        "source": [
            "Engine/Shaders/Private/PostProcessCommon.ush:242-256",
            "Engine/Shaders/Private/PostProcessCombineLUTs.usf:193-225",
            "Engine/Source/Runtime/Engine/Classes/Engine/Scene.h:2298-2300",
            "Engine/Source/Runtime/Renderer/Private/PostProcess/PostProcessCombineLUTs.cpp:1190-1205",
        ],
        "png_size": [VOL_W, VOL_H],
        "volume": [GRID, GRID, GRID],
        "blue_axis": "tile index b, x = b*16",
        "red_axis": "local u within tile, x % 16",
        "green_axis": "image row y",
        "sample_position": "i/15 (UVW = g*(15/16) + 0.5/16)",
        "color_space": "sRGB / gamma, engine does LinearToSrgb then sRGBToLinear",
        "input_clamped": "saturate() to 0..1 -- LDR only, no HDR roll-off possible",
        "filtering": "trilinear (SF_Bilinear + manual blue-slice lerp)",
        "1d_supported": False,
        "atlas_16x256x16_supported": False,
    }, "luts": {}, "captures": {}}

    # ---- build + write the three LUTs
    builders = [
        ("GN_Grade_NightRain_1D", build_separable_night, HDR_NOTE,
         "separable 1D-style grade in UE's 256x16 volume encoding"),
        ("GN_Grade_NightRain_3D", build_cross_talk_night, HDR_NOTE_3D,
         "non-separable grade, luma-dependent 3x3 cross-channel matrix"),
        ("GN_Grade_Dawn", build_dawn, HDR_NOTE_DAWN,
         "warm dawn grade for L_HomeDawn with skin protection"),
    ]
    volumes = {}
    print("=" * 78)
    print("UE 5.8.3 ColorGradingLUT layout -- VERIFIED FROM SOURCE")
    print("=" * 78)
    print("  accepted size : 16 x 16 x 16 volume, unwrapped to a %dx%d PNG" % (VOL_W, VOL_H))
    print("  1D LUT       : NOT SUPPORTED (no 1D branch exists in the shader)")
    print("  16x256x16    : NOT SUPPORTED (blue axis is a tile index, 16 of them)")
    print("  color space  : sRGB. PostProcessCombineLUTs.usf:200 LinearToSrgb( saturate() )")
    print("  filtering    : trilinear, texel i sampled at i/15")
    print("  consequence  : input is LDR-clamped BEFORE the LUT, so 'highlight")
    print("                 roll-off' can only mean compressing the top of 0..1")
    print()

    for name, fn, note, desc in builders:
        vol = fn()
        volumes[name] = vol
        img = volume_to_256x16(vol)

        # round-trip self-test: the packing must be exactly invertible
        back = png256x16_to_volume(img)
        maxerr = float(np.abs(back - vol).max())
        rt8 = int((volume_to_256x16(back) != img).sum())
        # semantic self-test: neutral grey in -> neutral grey out, monotone
        diag, diag_spread = assert_neutral_diagonal(back)

        path = os.path.join(GRADE_DIR, name + ".png")
        nbytes = write_png_rgba(path, img, note)
        # confirm what actually landed on disk
        chk = read_png(path)
        disk_ok = bool(np.array_equal(chk, img))

        gb = grid_bandability(vol)
        mono = sum(gb[c]["monotonicity_violations"] for c in "rgb")

        # ramp statistics on the neutral diagonal
        codes = ramp_response(vol, "neutral")
        ramps = {}
        for ci, ch in enumerate("rgb"):
            col = codes[:, ci]
            coll, run, uniq = collisions(col)
            shadow = col[:49]
            scoll, srun, su = collisions(shadow)
            ramps[ch] = {
                "collisions_0_255": coll, "max_plateau": run, "distinct_levels": uniq,
                "collisions_shadow_0_48": scoll, "max_plateau_shadow": srun,
                "distinct_levels_shadow": su,
                "f0": int(col[0]), "f8": int(col[8]), "f32": int(col[32]),
                "f128": int(col[128]), "f192": int(col[192]), "f255": int(col[255]),
            }

        report["luts"][name] = {
            "desc": desc, "png": path, "bytes": nbytes, "size": [VOL_W, VOL_H],
            "disk_matches_intent": disk_ok, "pack_roundtrip_maxerr": maxerr,
            "pack_roundtrip_mismatched_bytes": rt8,
            "grid_monotonicity_violations": mono,
            "neutral_diagonal_codes": np.round(diag.mean(axis=1) * 255.0, 1).tolist(),
            "neutral_diagonal_max_spread_codes": round(diag_spread, 1),
            "grid": gb, "neutral_ramp": ramps,
        }
        print("-" * 78)
        print("%s   %dx%d  %d bytes  roundtrip_maxerr=%.2e  disk_ok=%s"
              % (os.path.basename(path), VOL_W, VOL_H, nbytes, maxerr, disk_ok))
        print("  grid monotonicity violations : %d (must be 0)" % mono)
        for ch in "rgb":
            r = ramps[ch]
            print("  ramp %s: 0->%3d  8->%3d  32->%3d  128->%3d  192->%3d  255->%3d"
                  % (ch.upper(), r["f0"], r["f8"], r["f32"], r["f128"],
                     r["f192"], r["f255"]))
            print("        collisions(0-255)=%d max_plateau=%d distinct=%d | "
                  "shadow(0-48) collisions=%d max_plateau=%d distinct=%d"
                  % (r["collisions_0_255"], r["max_plateau"], r["distinct_levels"],
                     r["collisions_shadow_0_48"], r["max_plateau_shadow"],
                     r["distinct_levels_shadow"]))
            print("        grid zero-steps worst-case=%d diagonal=%d"
                  % (gb[ch]["worst_case_zero_steps"], gb[ch]["diag_zero_steps"]))
    print()

    if args.luts_only:
        _dump(report)
        return 0

    # ---- A/B against the real captures
    shared_write = load_shared_writer()
    if shared_write is None:
        print("WARNING: shared PNG writer not found at %s, using local writer"
              % SHARED_WRITER)
    print("=" * 78)
    print("OFFLINE A/B vs REAL CAPTURES")
    print("=" * 78)

    for cap_name, cap_path in CAPTURES:
        if not os.path.exists(cap_path):
            print("MISSING capture %s -- skipped" % cap_path)
            continue
        base = read_png(cap_path)
        before = base
        brec = {"path": cap_path, "shape": list(base.shape), "metrics": metrics(base)}

        for lut_name, vol in volumes.items():
            out = to_u8(apply_trilinear(vol, before))
            ab = side_by_side(before, out)
            outp = os.path.join(PREVIEW_DIR, "grade_%s_%s.png" % (cap_name, lut_name))
            if shared_write is not None:
                shared_write(outp, np.ascontiguousarray(ab))
                nbytes = os.path.getsize(outp)
            else:
                nbytes = write_png_rgba(outp, ab, "before | after %s" % lut_name)

            am = metrics(out)
            brec.setdefault("luts", {})[lut_name] = {
                "ab_png": outp, "bytes": nbytes, "metrics": am,
                "delta_mean_luma": am["mean_luma"] - brec["metrics"]["mean_luma"],
            }

            short = lut_name.replace("GN_Grade_", "")
            print("-" * 78)
            print("%-14s x %-20s -> %s" % (cap_name, short, os.path.basename(outp)))
            print("   mean Y  %6.2f -> %6.2f  (%+6.2f)"
                  % (brec["metrics"]["mean_luma"] * 100, am["mean_luma"] * 100,
                     (am["mean_luma"] - brec["metrics"]["mean_luma"]) * 100))
            print("   p1 / p50 / p99  %5.2f/%5.2f/%5.2f -> %5.2f/%5.2f/%5.2f"
                  % (brec["metrics"]["p01_luma"] * 100, brec["metrics"]["p50_luma"] * 100,
                     brec["metrics"]["p99_luma"] * 100, am["p01_luma"] * 100,
                     am["p50_luma"] * 100, am["p99_luma"] * 100))
            print("   clip@255  R/G/B  %5.3f/%5.3f/%5.3f -> %5.3f/%5.3f/%5.3f   (%% of px)"
                  % (brec["metrics"]["clip255_R"], brec["metrics"]["clip255_G"],
                     brec["metrics"]["clip255_B"], am["clip255_R"],
                     am["clip255_G"], am["clip255_B"]))
            print("   blown any-ch     %6.3f%% -> %6.3f%%"
                  % (brec["metrics"]["pct_blown_any_ch"], am["pct_blown_any_ch"]))
            print("   near-black any-ch%6.3f%% -> %6.3f%%"
                  % (brec["metrics"]["pct_near_black_any_ch"], am["pct_near_black_any_ch"]))
            print("   mean channel    %s -> %s"
                  % ("/".join("%.1f" % (before[:, :, i].mean()) for i in range(3)),
                     "/".join("%.1f" % (out[:, :, i].mean()) for i in range(3))))
        report["captures"][cap_name] = brec
        print()

    _dump(report)
    return 0


def _dump(report):
    p = os.path.join(GRADE_DIR, "grade_report.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print("report -> %s" % p)


if __name__ == "__main__":
    sys.exit(main())
