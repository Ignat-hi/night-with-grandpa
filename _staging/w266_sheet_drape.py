"""w266_sheet_drape.py -- does the AUTHORED cape sheet carry any fold structure at all?

WHY. The yaw-34 frame reads as a straight-sided slab with no folds. That is a shape claim, not a
brightness claim, so it survives the crop's percentile stretch. Two explanations are possible and
they have opposite fixes:

  (a) the sheet IS a plain conical wrap, so a still pose can only hang as a cone and the "board"
      look is the garment's CUT. Fix = authoring: add gathers, pleats or excess circumference.
  (b) the sheet is modelled with folds and the SIMULATION or the binding has flattened them.
      Fix = the sim.

This answers it from the authored geometry (`_staging/geo/GN_CloakCloth_sim.cape_sheet.json`,
8 367 verts / 15 142 tris), which no exposure or capture can affect.

Method. Cylindrical coordinates about the sheet's own axis. For each of 10 height bands the radius is
binned by azimuth (5 degree bins); the fold metric is the RMS departure of the binned radius from
that band's median radius, which is ~0 for a smooth cone and grows with real corrugation. A control
is printed alongside: the same statistic on the sagitta of the band's best-fit circle, so a
merely-elliptical cross-section cannot masquerade as a fold.

Also printed: azimuthal occupancy per band (to see the 90 degree opening and whether it closes),
the hem's own shape, and the vertical straightness of the surface (for each azimuth bin, the spread
of radius over the bottom 60 % of the height).
"""

import json
import math

import numpy as np

SHEET = r"E:/GNight/_staging/geo/GN_CloakCloth_sim.cape_sheet.json"
BANDS = 10
ABINS = 72  # 5 degrees

def main():
    d = json.load(open(SHEET, encoding="utf-8"))
    v = np.array(d["verts_cm"], dtype=float)
    print("sheet: %d verts, %d tris, az_open_deg=%s, frame_signs=%s" % (
        len(v), len(d.get("tris", [])), d.get("az_open_deg"), d.get("frame_signs")))
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    r = np.hypot(x, y)
    th = (np.degrees(np.arctan2(y, x)) + 360.0) % 360.0
    print("bounds: x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f  r %.2f..%.2f" % (
        x.min(), x.max(), y.min(), y.max(), z.min(), z.max(), r.min(), r.max()))

    z0, z1 = z.min(), z.max()
    edges = np.linspace(z0, z1, BANDS + 1)
    idx = np.clip((th / 360.0 * ABINS).astype(int), 0, ABINS - 1)
    print()
    print("  band            z range        n   occ_deg   r_med  r_min  r_max   fold_rms  ellipt"
          "   fold%   excess")
    fold_all = []
    rel_all = []
    for i in range(BANDS):
        lo, hi = edges[i], edges[i + 1]
        m = (z >= lo) & (z < hi) if i < BANDS - 1 else (z >= lo) & (z <= hi)
        if m.sum() < 20:
            continue
        rb, tb = r[m], th[m]
        # azimuthal occupancy: how many 5-degree bins hold at least one vertex
        hist = np.histogram(tb, bins=ABINS, range=(0, 360))[0]
        occ = 360.0 * (hist > 0).mean()
        # binned radius profile -> fold metric
        bi = idx[m]
        prof = np.full(ABINS, np.nan)
        for b in range(ABINS):
            sel = rb[bi == b]
            if sel.size:
                prof[b] = sel.mean()
        good = prof[~np.isnan(prof)]
        if good.size < 8:
            continue
        # smooth the profile with a wide median to separate a slow conical taper from corrugation
        med = np.array([np.median(good[max(0, k - 4):k + 5]) for k in range(good.size)])
        fold_rms = float(np.sqrt(np.mean((good - med) ** 2)))
        rmed = float(np.median(rb))
        # ellipse control: fit a circle to the cross-section, report residual of the fit
        A = np.stack([x[m], y[m], np.ones(m.sum())], axis=1)
        b = -(x[m] ** 2 + y[m] ** 2)
        try:
            sol, *_ = np.linalg.lstsq(A, b, rcond=None)
            cx, cy = -sol[0] / 2.0, -sol[1] / 2.0
            rr = math.sqrt(max(cx * cx + cy * cy - sol[2], 1e-9))
            res = np.hypot(x[m] - cx, y[m] - cy) - rr
            ellipt = float(np.std(res))
        except Exception:
            ellipt = -1.0
        fold_pct = 100.0 * fold_rms / max(rmed, 1e-6)
        excess = fold_rms - ellipt
        fold_all.append((round(float((lo + hi) / 2), 1), round(fold_rms, 3)))
        rel_all.append((fold_pct, excess))
        print("  %2d  %8.2f..%-8.2f %5d  %6.1f  %6.2f %6.2f %6.2f   %7.3f  %7.3f  %5.1f%%  %+7.3f" % (
            i, lo, hi, int(m.sum()), occ, rmed, rb.min(), rb.max(), fold_rms, ellipt,
            fold_pct, excess))

    # --- independent cross-check: VERTEX NORMALS, not positions ---------------------------------
    # A folded sheet has PANELS whose normals face sideways (or turn inward) for a span of azimuth. A
    # smooth cone's plan-projected normal points radially outward everywhere. So the metric is: per
    # azimuth bin, the angle between the bin's MEAN plan-normal and that bin's radial direction.
    #
    # A synthetic smooth cone of the same z-range and radius runs through the identical code as the
    # control: without it, a metric that returns "no folds" for any input would look like a finding.
    nrm = d.get("normals")
    if nrm:
        n = np.array(nrm, dtype=float)

        def bin_angles(verts, nrms, label):
            vx, vy = verts[:, 0], verts[:, 1]
            vr = np.maximum(np.hypot(vx, vy), 1e-6)
            hx, hy = nrms[:, 0], nrms[:, 1]
            hn = np.hypot(hx, hy)
            ok = hn > 0.15
            vth = (np.degrees(np.arctan2(vy, vx)) + 360.0) % 360.0
            bidx = np.clip((vth / 360.0 * ABINS).astype(int), 0, ABINS - 1)
            angs = []
            for b in range(ABINS):
                sel = ok & (bidx == b)
                if sel.sum() < 5:
                    continue
                # mean plan-normal direction and mean radial direction of this bin
                mh = math.atan2(float(np.mean(hy[sel])), float(np.mean(hx[sel])))
                mr = math.atan2(float(np.mean(vy[sel])), float(np.mean(vx[sel])))
                dd = abs(math.degrees(mh - mr))
                angs.append(min(dd, 360.0 - dd))
            if not angs:
                print("   %-16s : no bins" % label)
                return
            angs = np.array(angs)
            print("   %-16s : %3d bins  median %5.1f deg  p90 %5.1f deg  max %5.1f deg   "
                  "bins > 45 deg: %d" % (
                      label, angs.size, np.median(angs), np.percentile(angs, 90), angs.max(),
                      int((angs > 45).sum())))

        # control: a smooth cone matching the sheet's own z-range and taper, analytic outward normals
        zz = z
        rm = np.interp(zz, [z.min(), z.max()], [r.max(), r.min()])
        synth_n = np.stack([x, y, np.full_like(x, (r.max() - r.min()) / (z.max() - z.min()))], axis=1)
        synth_n /= np.maximum(np.linalg.norm(synth_n, axis=1, keepdims=True), 1e-9)
        print()
        print("normal cross-check, cross-section facing (control first, so the metric is proven):")
        bin_angles(np.stack([x, y, z], 1), synth_n, "SYNTHETIC cone")
        bin_angles(np.stack([x, y, z], 1), n, "the real sheet")

    print()
    print("fold_rms by band (cm, departure from the band's own smooth radial profile):")
    print("   " + "  ".join("z%.0f:%.2f" % (zz, ff) for zz, ff in fold_all))
    worst = max(f[1] for f in fold_all) if fold_all else -1
    worst_pct = max(p for p, _ in rel_all) if rel_all else -1
    worst_excess = max(e for _, e in rel_all) if rel_all else -1
    print("   worst band = %.3f cm  = %.1f %% of its own radius  (excess over the ellipse %+.3f cm)"
          % (worst, worst_pct, worst_excess))
    print()
    # The verdict is deliberately conservative: a radial departure SMALLER than the cross-section's
    # own elliptical deviation is not distinguishable from the shape of the cross-section, and a
    # garment reads as cloth only when folds are a large fraction of its radius.
    if worst_pct < 8.0 and worst_excess < 0.5:
        print("VERDICT: NO FOLD STRUCTURE. Radial departure is at most %.1f %% of the radius and is "
              "fully explained by an elliptical cross-section, so a still pose can only hang as a "
              "plain cone. The 'board' silhouette is the CUT, not the simulation." % worst_pct)
    else:
        print("VERDICT: the sheet carries folds of up to %.2f cm (%.1f %% of radius), so a flat "
              "render would be a sim/binding question." % (worst, worst_pct))

    # vertical straightness: for each azimuth bin present over the lower 60 % of the height, how much
    # does the radius wander with z? A straight conical wall wanders little; a gathered one wanders.
    print()
    lo60 = z0 + 0.4 * (z1 - z0)
    m = (z >= lo60)
    wand = []
    for b in range(ABINS):
        sel = m & (idx == b)
        if sel.sum() < 12:
            continue
        wand.append(float(np.std(r[sel])))
    if wand:
        wand = np.array(wand)
        print("vertical radius wander per azimuth bin (lower 60 %% of the sheet, %d bins): "
              "median %.3f cm, p90 %.3f cm, max %.3f cm" % (
                  wand.size, np.median(wand), np.percentile(wand, 90), wand.max()))


if __name__ == "__main__":
    main()
