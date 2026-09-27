# -*- coding: utf-8 -*-
"""
render_foliage.py -- OFFLINE VISUAL GATE for the park placement plan.

Additive: it IMPORTS the shared rasteriser
    E:/GNight/_staging/preview/tool_obj_raster.py
and does not modify it, so the other agents sharing that file are unaffected.
Palettes are pulled out of the generators the same way the shared tool does it
(slice the PALETTE dict out of the source text and exec it in a private
namespace, so a shared generator is never imported and its main() never runs).

Run:  python E:/GNight/_staging/foliage/render_foliage.py
Out:  E:/GNight/_staging/preview/foliage_park_plan.png
      E:/GNight/_staging/preview/foliage_promenade.png
      E:/GNight/_staging/preview/foliage_lampfit.png

UNITS.  Every gap prop and park prop is CENTIMETRE-authored and goes in at
actor scale 1, so its OBJ numbers ARE its UE centimetres.  SM_ParkWall,
SM_Gazebo and SM_Carousel are METRE-authored (gen_props.py) and are drawn at
x100 for context, which is the scale they already carry in the level.
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREVIEW = r"E:\GNight\_staging\preview"
GEO_OUT = r"E:\GNight\_staging\geo\out"
GEO = r"E:\GNight\_staging\geo"
sys.path.insert(0, PREVIEW)

import tool_obj_raster as R          # noqa: E402  (shared, read-only)

OUT_W, OUT_H = 1800, 1400
SS = 2


# --------------------------------------------------------------------------
# palettes -- registered into the shared module's dicts at runtime
# --------------------------------------------------------------------------
def register_palettes():
    for gen in (r"E:\GNight\_staging\geo\gen_gap_props.py",
                r"E:\GNight\_staging\geo\gen_park_props.py"):
        try:
            R.load_gap_palette(gen)
        except SystemExit as exc:
            print("  palette: %s -> %s" % (os.path.basename(gen), exc))
    R.ALBEDO.setdefault("Prop", (0.34, 0.33, 0.30))
    R.ALBEDO.setdefault("Bark", (0.62, 0.60, 0.56))
    R.ALBEDO.setdefault("BarkDark", (0.26, 0.25, 0.24))
    R.ALBEDO.setdefault("Leaf", (0.20, 0.30, 0.14))
    R.ALBEDO.setdefault("LeafPale", (0.42, 0.48, 0.24))
    R.ALBEDO.setdefault("Water", (0.10, 0.15, 0.19))
    return sorted({k for k in R.ALBEDO})


# --------------------------------------------------------------------------
# build the world: (tris M,3,3) float, (cols M,3), emis, tint
# --------------------------------------------------------------------------
def collect(plan):
    """Every placement this plan actually SPAWNS, as placed geometry, in UE cm.

    Check-only landmarks are skipped here: they already exist in the level and
    are drawn by context() from their own metre-authored folder."""
    tri_list, col_list, em_list, ti_list = [], [], [], []
    for p in plan["placements"]:
        if p.get("check_only"):
            continue
        t, c, zn = R.load_obj(os.path.join(GEO_OUT, p["asset"] + ".obj"))
        a = math.radians(p["yaw"])
        ca, sa = math.cos(a), math.sin(a)
        M = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])
        s = float(p.get("scale", 1.0))
        t = (t @ M.T) * s + np.array([p["x"], p["y"], p["z"]], float)
        tri_list.append(t)
        col_list.append(c)
        em_list.append(np.array([R.EMISSIVE.get(n, (0.0,))[0] for n in zn], float))
        ti_list.append(np.array([R.EMISSIVE.get(n, (0.0, (1, 1, 1)))[1] for n in zn], float))
    return (np.concatenate(tri_list), np.concatenate(col_list),
            np.concatenate(em_list), np.concatenate(ti_list))


def context(plan):
    """The metre-authored landmarks already in the level, at x100."""
    P = plan["park"]
    tri_list, col_list, em_list, ti_list = [], [], [], []

    def put(mesh, x, y, z, yaw, scale=100.0):
        t, c, zn = R.load_obj(mesh)
        a = math.radians(yaw)
        ca, sa = math.cos(a), math.sin(a)
        M = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])
        t = (t @ M.T) * scale + np.array([x, y, z], float)
        tri_list.append(t)
        col_list.append(c)
        em_list.append(np.zeros(len(t)))
        ti_list.append(np.ones((len(t), 3)))

    wall = os.path.join(GEO, "SM_ParkWall.obj")
    # 17 perimeter segments: 5 north, 4 south with a 500 cm gate gap at x=0,
    # 4 east, 4 west.  The wall LINES are the authoritative coordinates.
    xs_s = [655.0, 1465.0, -655.0, -1465.0]          # south, gap 500 at x=0
    for cx in xs_s:
        put(wall, cx, P["y_south"], 0.0, 0.0)
    for k in range(5):
        put(wall, (k - 2) * 810.0, P["y_north"], 0.0, 0.0)
    # East/west runs: 3 segments tile the 26.5 m depth without spiking past the
    # north and south walls.  (4 x 810 = 32.4 m overshot both corners by ~3 m
    # on the first render and made the plan unreadable at the edges.)
    for k in range(3):
        yy = -1035.0 + k * 810.0
        put(wall, P["x_wall"], yy, 0.0, 90.0)
        put(wall, -P["x_wall"], yy, 0.0, 90.0)
    # Landmarks, read from the plan so the render and the validator can never
    # disagree.  Positions are UNVERIFIED after 26.09 and carried as a risk.
    for p in plan["placements"]:
        if p.get("check_only"):
            put(os.path.join(GEO, p["asset"] + ".obj"), p["x"], p["y"], p["z"], p["yaw"])
    return (np.concatenate(tri_list), np.concatenate(col_list),
            np.concatenate(em_list), np.concatenate(ti_list))


# --------------------------------------------------------------------------
# top-down ortho overlay helpers
# --------------------------------------------------------------------------
class PlanCam:
    """world (x, y) -> pixel, for a top-down ortho camera looking down -Z.

    r = +X (screen right), u = +Y (screen up), so north is up."""

    def __init__(self, cx, cy, W, H, ortho_cm):
        self.cx, self.cy = cx, cy
        self.W, self.H = W, H
        self.scale = H / float(ortho_cm)

    def px(self, x, y):
        return (self.W * 0.5 + (x - self.cx) * self.scale,
                self.H * 0.5 - (y - self.cy) * self.scale)

    def line(self, img, x0, y0, x1, y1, col, w=1):
        ax, ay = self.px(x0, y0)
        bx, by = self.px(x1, y1)
        n = int(max(abs(bx - ax), abs(by - ay))) + 1
        xs = np.linspace(ax, bx, n)
        ys = np.linspace(ay, by, n)
        r = int(w)
        H, W = img.shape[:2]
        for oy in range(-r, r + 1):
            for ox in range(-r, r + 1):
                xi = np.clip((xs + ox).astype(int), 0, W - 1)
                yi = np.clip((ys + oy).astype(int), 0, H - 1)
                img[yi, xi] = col

    def rect(self, img, x0, y0, x1, y1, col, w=1):
        self.line(img, x0, y0, x1, y0, col, w)
        self.line(img, x1, y0, x1, y1, col, w)
        self.line(img, x1, y1, x0, y1, col, w)
        self.line(img, x0, y1, x0, y0, col, w)

    def disc(self, img, x, y, r_cm, col):
        ax, ay = self.px(x, y)
        rp = r_cm * self.scale
        H, W = img.shape[:2]
        xi = np.clip(np.arange(int(ax - rp), int(ax + rp) + 1), 0, W - 1)
        yi = np.clip(np.arange(int(ay - rp), int(ay + rp) + 1), 0, H - 1)
        XX, YY = np.meshgrid(xi, yi)
        m = ((XX - ax) ** 2 + (YY - ay) ** 2) <= rp * rp
        img[yi[0]:yi[-1] + 1, xi[0]:xi[-1] + 1][m] = col

    def cross(self, img, x, y, r_cm, col):
        self.line(img, x - r_cm, y, x + r_cm, y, col, 0)
        self.line(img, x, y - r_cm, x, y + r_cm, col, 0)


def to8(img):
    return np.clip(img * 255.0, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------
def view_plan(plan):
    P = plan["park"]
    W, H = OUT_W * SS, OUT_H * SS
    tri, col, em, ti = collect(plan)
    ctri, ccol, cem, cti = context(plan)
    tri = np.concatenate([tri, ctri])
    col = np.concatenate([col, ccol])
    em = np.concatenate([em, cem])
    ti = np.concatenate([ti, cti])

    cx, cy = 0.0, (P["y_south"] + P["y_north"]) * 0.5
    eye = np.array([cx, cy, 4000.0])
    look = np.array([cx, cy, 0.0])
    ortho = 3200.0
    img = R.render(tri, col, eye, look, ortho, 0.0, W, H,
                   light=(0.35, -0.25, 0.90), up=(0.0, 1.0, 0.0),
                   twosided=True, exposure=1.30, emis=em, ETINT=ti)

    cam = PlanCam(cx, cy, W, H, ortho)
    # 1 m grid
    for k in range(-20, 21):
        cam.line(img, k * 100.0, P["y_south"] - 300, k * 100.0, P["y_north"] + 300,
                 (0.14, 0.17, 0.22), 0)
    for k in range(-16, 20):
        cam.line(img, P["x_wall"] - 500, k * 100.0, P["x_wall"] + 500, k * 100.0,
                 (0.14, 0.17, 0.22), 0)
    # 5 m grid
    for k in range(-4, 5):
        cam.line(img, k * 500.0, P["y_south"] - 300, k * 500.0, P["y_north"] + 300,
                 (0.26, 0.33, 0.42), 0)
    for k in range(-3, 4):
        cam.line(img, P["x_wall"] - 500, k * 500.0, P["x_wall"] + 500, k * 500.0,
                 (0.26, 0.33, 0.42), 0)
    # paths
    pr = plan["park"]["promenade"]
    cp = plan["park"]["cross_path"]
    cam.rect(img, -pr["half_width"], pr["y"][0], pr["half_width"], pr["y"][1],
             (0.85, 0.72, 0.42), 1)
    cam.rect(img, cp["x"][0], cp["y"][0], cp["x"][1], cp["y"][1],
             (0.85, 0.72, 0.42), 1)
    # 11 light positions
    for p in plan["placements"]:
        if "emitter_x" not in p:
            continue
        cam.disc(img, p["emitter_x"], p["emitter_y"], 60.0, (1.0, 0.62, 0.20))
        cam.cross(img, p["emitter_x"], p["emitter_y"], 130.0, (1.0, 0.90, 0.70))
    # gate gap
    cam.line(img, -250.0, P["y_south"], 250.0, P["y_south"], (0.20, 1.0, 0.45), 2)
    R.write_png(os.path.join(PREVIEW, "foliage_park_plan.png"),
                to8(R.downsample(img, SS)))
    return W // SS, H // SS


def view_promenade(plan):
    """Eye level, 140 cm, on the promenade at the gate, looking north."""
    tri, col, em, ti = collect(plan)
    ctri, ccol, cem, cti = context(plan)
    tri = np.concatenate([tri, ctri])
    col = np.concatenate([col, ccol])
    em = np.concatenate([em, cem])
    ti = np.concatenate([ti, cti])

    W, H = 1400 * SS, 1000 * SS
    eye = np.array([0.0, -1050.0, 140.0])
    look = np.array([0.0, 900.0, 260.0])
    img = R.render(tri, col, eye, look, 0.0, 72.0, W, H,
                   light=(0.30, -0.20, 0.92), twosided=True,
                   exposure=1.45, emis=em, ETINT=ti, ground_z=0.0)
    R.write_png(os.path.join(PREVIEW, "foliage_promenade.png"),
                to8(R.downsample(img, SS)))
    return W // SS, H // SS


def view_lampfit(plan):
    """Close on one lamp to prove the emitter sits INSIDE the shade.

    Subject is SM_ParkGlobeLamp, not SM_ParkLampPost, and the reason is a
    property of the fixture rather than of the plan: the lamp post's bell is a
    down-opening cone with a rain hood hung BELOW the rim, so from any low angle
    -- which is the only angle a 140 cm eye has -- the hood hides the opal and
    the bulb.  Two camera attempts rendered a correctly-seated emitter as a dark
    hood before this was understood.  The globe lamp's opal sphere is 52 cm
    across and exposed on every side, so it shows the bulb unambiguously.

    The lamp post's emitter is proved NUMERICALLY instead, in
    build_park_plan.probe_emitters(): emitter centroid (68.0, 0.0, 400.0) read
    out of the mesh's own 'Lamp' zone, inside an 'Opal' zone spanning z
    373.9..404.1."""
    target = None
    for p in plan["placements"]:
        if p["label"] == "Lamp_Grove_E":
            target = p
    tri, col, em, ti = collect(plan)
    ctri, ccol, cem, cti = context(plan)
    tri = np.concatenate([tri, ctri])
    col = np.concatenate([col, ccol])
    em = np.concatenate([em, cem])
    ti = np.concatenate([ti, cti])

    W, H = 1200 * SS, 1000 * SS
    bx, by, bz = target["emitter_x"], target["emitter_y"], target["emitter_z"]
    eye = np.array([bx - 450.0, by + 60.0, 200.0])
    look = np.array([bx, by, 240.0])
    img = R.render(tri, col, eye, look, 0.0, 44.0, W, H,
                   light=(0.35, -0.25, 0.90), twosided=True,
                   exposure=1.55, emis=em, ETINT=ti, ground_z=None)
    R.write_png(os.path.join(PREVIEW, "foliage_lampfit.png"),
                to8(R.downsample(img, SS)))
    return W // SS, H // SS


def main():
    zones = register_palettes()
    print("palette zones registered: %d" % len(zones))
    with open(os.path.join(HERE, "park_plan.json")) as fh:
        plan = json.load(fh)
    for name, fn in (("foliage_park_plan", view_plan),
                     ("foliage_promenade", view_promenade),
                     ("foliage_lampfit", view_lampfit)):
        w, h = fn(plan)
        print("  %-22s %d x %d" % (name, w, h))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
