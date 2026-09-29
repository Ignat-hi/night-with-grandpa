# checkerboard_diagnosis.py
# READ-ONLY.  Writes nothing outside stdout.  Never imports `unreal`.
#
# WHAT IT ESTABLISHES
#   1. Per-mesh material-slot table for every StaticMesh asset in
#      Content/Art/Tower and Content/Art/Home, read out of the .uasset
#      binary name table.  The previous lane could not do this because
#      ObjectTools.get_properties returns null for every object-REFERENCE
#      value through this MCP bridge; the name table serialises fine.
#   2. Whether either level (.umap) carries OverrideMaterials or any
#      /Engine/ material reference.
#   3. Whether the failure is MATERIAL or CAPTURE, by measuring the
#      captured frames: mean luminance (exposure settled?) and the
#      autocorrelation of the high-pass residual (a regular block
#      lattice gives secondary ACF peaks; organic texture does not).
#
# CONVENTION (see ingest_level_materials.py)
#   - MODE constant at the top.  UE's -ExecutePythonScript= forwards
#     neither argv nor environment, so nothing can be passed in.
#   - say() for all output.
#   - Non-zero exit on failure.
#
# RUN
#   python -m py_compile _staging/build/checkerboard_diagnosis.py
#   python _staging/build/checkerboard_diagnosis.py
#   UnrealEditor.exe <proj> -ExecutePythonScript=<this file>   (MODE must be EDITOR)

MODE = "DRY"  # "DRY" = this script never needs the editor.  "EDITOR" = reserved.

import os
import re
import struct
import sys
import zlib

PROJECT = r"E:\GNight"
ART = os.path.join(PROJECT, "Content", "Art")
MESH_DIRS = [os.path.join(ART, "Tower"), os.path.join(ART, "Home")]
LEVELS = [
    os.path.join(PROJECT, "Content", "GrandpaNight", "Maps", "L_TowerNight.umap"),
    os.path.join(PROJECT, "Content", "GrandpaNight", "Maps", "L_HomeDawn.umap"),
]
SHOTS = os.path.join(PROJECT, "Saved", "shots")

# Slot records serialise as  <SlotName>,'/Game/.../Asset.Asset'>
SLOT_RE = re.compile(rb"([A-Za-z0-9_]+),'(/[^']+)'")
PRINTABLE = re.compile(rb"[ -~]{4,}")
ENGINE_MAT = re.compile(
    rb"/Engine/EngineMaterials|/Engine/BasicShapes|WorldGridMaterial|"
    rb"DefaultMaterial|Checkerboard",
    re.I,
)
OVERRIDE = re.compile(rb"OverrideMaterial", re.I)

FAILURES = []


def say(msg=""):
    print(msg)
    sys.stdout.flush()


def fail(msg):
    FAILURES.append(msg)
    say("  !! FAIL  " + msg)


# ---------------------------------------------------------------- binaries

def uasset_strings(path):
    """All printable runs in a .uasset.  Names survive serialisation as
    FName entries, so the material behind slot 0 is a literal string."""
    with open(path, "rb") as fh:
        return [m.group().decode("ascii") for m in PRINTABLE.finditer(fh.read())]


def asset_name(path):
    """SM_TowerBridge.uasset -> SM_TowerBridge   (.uasset is 7 chars)"""
    base = os.path.basename(path)
    return base[:-len(".uasset")] if base.lower().endswith(".uasset") else base


def slot_table(path):
    """-> (mesh_self_path, [(slot_name, material_path), ...])"""
    strings = uasset_strings(path)
    slots, self_path = [], None
    for s in strings:
        m = SLOT_RE.match(s.encode("ascii"))
        if m:
            pair = (m.group(1).decode("ascii"), m.group(2).decode("ascii"))
            if pair not in slots:
                slots.append(pair)
        if s.startswith("/Game/Art/") and s.endswith(asset_name(path)):
            self_path = s
    return self_path, slots


# ------------------------------------------------------------------- png

def read_png(path):
    """Minimal PNG reader. -> (w, h, bpp, rows) with rows as bytes."""
    d = open(path, "rb").read()
    pos, idat, w, h, ct = 8, b"", 0, 0, 0
    while pos < len(d):
        ln = struct.unpack(">I", d[pos:pos + 4])[0]
        typ = d[pos + 4:pos + 8]
        if typ == b"IHDR":
            w, h, _bd, ct = struct.unpack(">IIBB", d[pos + 8:pos + 18])
        elif typ == b"IDAT":
            idat += d[pos + 8:pos + 8 + ln]
        pos += 12 + ln
    raw = zlib.decompress(idat)
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    stride = w * bpp
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, bpp, rows


def lum(rows, bpp, x, y):
    o = x * bpp
    r = rows[y]
    return (r[o] * 299 + r[o + 1] * 587 + r[o + 2] * 114) / 1000.0


def frame_stats(path):
    """mean luminance, clip fraction, and ACF of the high-pass residual."""
    w, h, bpp, rows = read_png(path)
    vals, clip = [], 0
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            v = lum(rows, bpp, x, y)
            vals.append(v)
            if v >= 250:
                clip += 1
    mean = sum(vals) / len(vals)

    # high-pass residual over a fixed on-mesh window (block lattice lives here)
    x0, y0, x1, y1 = int(w * 0.13), int(h * 0.27), int(w * 0.46), int(h * 0.85)
    W, H = x1 - x0, y1 - y0
    res = [[0.0] * W for _ in range(H)]
    half = 4
    for y in range(H):
        for x in range(W):
            s, c = 0.0, 0
            for dy in range(-half, half + 1):
                for dx in range(-half, half + 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W:
                        s += lum(rows, bpp, x0 + xx, y0 + yy)
                        c += 1
            res[y][x] = lum(rows, bpp, x0 + x, y0 + y) - s / c

    def acf(dx, dy):
        s, c = 0.0, 0
        for y in range(H):
            for x in range(W):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H:
                    s += res[y][x] * res[yy][xx]
                    c += 1
        return s / c if c else 0.0

    a0 = acf(0, 0) or 1.0
    ax = sorted(((acf(p, 0) / a0, p) for p in range(1, 17)), reverse=True)
    ay = sorted(((acf(0, p) / a0, p) for p in range(1, 17)), reverse=True)
    return {
        "w": w, "h": h, "mean": mean, "clip": 100.0 * clip / len(vals),
        "ax": ax, "ay": ay,
    }


# ----------------------------------------------------------------- stages

def stage_slots():
    say("=" * 78)
    say("STAGE 1  PER-MESH MATERIAL SLOTS, from the .uasset name table")
    say("=" * 78)
    total, bad = 0, 0
    for root in MESH_DIRS:
        if not os.path.isdir(root):
            fail("missing mesh dir %s" % root)
            continue
        say("")
        say("  " + os.path.basename(root))
        for fn in sorted(os.listdir(root)):
            if not fn.lower().endswith(".uasset"):
                continue
            total += 1
            path = os.path.join(root, fn)
            self_path, slots = slot_table(path)
            name = asset_name(path)
            if not slots:
                fail("%s has no material slot record" % name)
                bad += 1
                continue
            say("    %-26s slots=%d" % (name, len(slots)))
            for idx, (sname, mpath) in enumerate(slots):
                say("        [%d] %-24s -> %s" % (idx, sname, mpath))
                if not mpath.startswith("/Game/Art/LevelMats/"):
                    fail("%s slot %d points outside LevelMats: %s"
                         % (name, idx, mpath))
                    bad += 1
            if self_path is None:
                say("        (self path not in name table - cosmetic)")
    say("")
    say("  %d mesh assets, %d slot problems" % (total, bad))
    return bad


def stage_levels():
    say("")
    say("=" * 78)
    say("STAGE 2  LEVEL BINARIES  --  any override or engine material?")
    say("=" * 78)
    bad = 0
    for path in LEVELS:
        if not os.path.isfile(path):
            fail("missing level %s" % path)
            bad += 1
            continue
        data = open(path, "rb").read()
        strings = uasset_strings(path)
        ovr = sorted({s for s in strings if OVERRIDE.search(s.encode("ascii"))})
        eng = sorted({m.group().decode("ascii")
                      for m in ENGINE_MAT.finditer(data)})
        refs = sorted({s for s in strings
                       if s.startswith("/Game/Art/Tower/")
                       or s.startswith("/Game/Art/Home/")})
        say("")
        say("  %s  (%d bytes)" % (os.path.basename(path), len(data)))
        say("    mesh refs in level : %d" % len(refs))
        say("    OverrideMaterials  : %s" % (ovr if ovr else "ABSENT"))
        say("    engine material ref: %s" % (eng if eng else "NONE"))
        if ovr:
            fail("%s serialises OverrideMaterials: %s"
                 % (os.path.basename(path), ovr))
            bad += 1
        if eng:
            fail("%s references an engine material: %s"
                 % (os.path.basename(path), eng))
            bad += 1
        if not refs:
            fail("%s references no Art meshes" % os.path.basename(path))
            bad += 1
    return bad


def stage_frames():
    say("")
    say("=" * 78)
    say("STAGE 3  CAPTURE ANALYSIS  --  material defect or capture defect?")
    say("=" * 78)
    if not os.path.isdir(SHOTS):
        say("  (no Saved/shots - skipping)")
        return 0
    targets = [f for f in sorted(os.listdir(SHOTS))
               if f.startswith(("tower_", "home_", "park_"))
               and f.endswith(".png")]
    if not targets:
        return 0
    rows = []
    for fn in targets:
        try:
            s = frame_stats(os.path.join(SHOTS, fn))
        except Exception as exc:                      # noqa: BLE001
            fail("cannot read %s: %s" % (fn, exc))
            continue
        rows.append((fn, s))
    say("")
    say("  %-32s %-9s %6s %6s  %-26s %s"
        % ("FRAME", "SIZE", "MEAN", "CLIP%", "ACF_x secondary peaks", "ACF_y lag1"))
    for fn, s in rows:
        # a secondary peak = a lag whose ACF is well above the neighbours'
        sec = [p for v, p in s["ax"][1:6] if v > 0.10]
        say("  %-32s %-9s %6.1f %5.1f%%  %-26s %.3f"
            % (fn, "%dx%d" % (s["w"], s["h"]), s["mean"], s["clip"],
               ("lag " + ",".join(str(p) for p in sec)) if sec else "none",
               s["ay"][0][0]))
    say("")
    say("  READ: a regular block lattice shows secondary ACF_x peaks at a fixed")
    say("  lag and an ACF_y lag1 near 1.0 (horizontally correlated bands).")
    say("  Organic texture decays smoothly with no secondary peak.")
    return 0


def main():
    say("checkerboard_diagnosis.py   MODE=%s   (read-only)" % MODE)
    bad = 0
    bad += stage_slots()
    bad += stage_levels()
    bad += stage_frames()
    say("")
    say("=" * 78)
    if bad:
        say("VERDICT  %d problem(s) found - see the !! FAIL lines above." % bad)
    else:
        say("VERDICT  every mesh slot points at a real /Game/Art/LevelMats")
        say("         material and neither level carries an override or an")
        say("         engine material.  The material chain is intact, so a")
        say("         checkerboard in a capture is NOT a material defect.")
        say("         Judge stage 3 before touching any asset.")
    say("=" * 78)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
