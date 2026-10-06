"""W8 JOB 1 measurement: per-frame off-axis for CS_03_Dawn, from the W7 PIE receipt.

Reads _staging/w7_pie/result_L_HomeDawn.json, keeps only frames where the view target WAS the
cine actor, and computes the angle between the camera's real forward vector and the real
camera->antagonist bearing. Same _look_at sign convention as author_cutscenes.py:652 -- yaw 0
looks down +X, +90 down +Y, positive pitch looks UP.

The cone check is occlusion-blind by construction (a bearing is a FIELD, not a SCREEN), so this
script ALSO reports each frame's PNG path. Whether the frame actually shows him is a claim about
pixels and is settled by opening them, not here.

Writes _staging/w8_cs03_offaxis.json
"""
import json
import math
import os
import sys

HALF_FOV_H = 37.5


def off_axis(cam_loc, cam_rot, tgt):
    """(off_axis_deg, bearing_deg, dist_cm) for one frame."""
    dx = tgt[0] - cam_loc[0]
    dy = tgt[1] - cam_loc[1]
    dz = tgt[2] - cam_loc[2]
    horiz = math.hypot(dx, dy)
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    bearing = math.degrees(math.atan2(dy, dx))
    cam_yaw = cam_rot[1]
    # Both angles are a bearing in the horizontal plane, so the horizontal miss is the
    # difference in yaw. Reported with the sign of the bearing minus the camera's yaw.
    yaw_err = bearing - cam_yaw
    while yaw_err > 180.0:
        yaw_err -= 360.0
    while yaw_err < -180.0:
        yaw_err += 360.0
    off = abs(yaw_err)
    pitch = math.degrees(math.atan2(dz, horiz)) if horiz > 1e-6 else None
    return off, yaw_err, bearing, dist, pitch


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "w7_pie", "result_L_HomeDawn.json")
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "w8_cs03_offaxis.json")

    with open(src, "r", encoding="utf-8") as fh:
        doc = json.load(fh)

    frames = [s for s in doc["samples"] if s.get("view_target_is_cine") is True]
    rows = []
    for s in frames:
        off, err, bearing, dist, pitch = off_axis(
            s["cine_loc"], s["cine_rot"], s["threat_loc"])
        rows.append({
            "n": s["n"],
            "t": s["t"],
            "shot": s.get("shot"),
            "shot_exists": bool(s.get("shot")) and os.path.exists(s["shot"]),
            "cam_loc": s["cine_loc"],
            "cam_yaw": s["cine_rot"][1],
            "cam_pitch": s["cine_rot"][0],
            "threat_loc": s["threat_loc"],
            "bearing_deg": round(bearing, 2),
            "off_axis_deg": round(off, 2),
            "off_axis_signed_deg": round(err, 2),
            "dist_cm": round(dist, 1),
            "bearing_pitch_deg": None if pitch is None else round(pitch, 2),
            "inside_half_fov": off <= HALF_FOV_H,
        })

    offs = [r["off_axis_deg"] for r in rows]
    yaws = [r["cam_yaw"] for r in rows]
    out = {
        "source_receipt": src,
        "cutscene": doc.get("cutscene_expected"),
        "map": doc.get("map_wanted"),
        "map_assert": doc.get("map_assert"),
        "half_fov_h_deg": HALF_FOV_H,
        "cine_frames": len(rows),
        "off_axis_worst_deg": max(offs) if offs else None,
        "off_axis_min_deg": min(offs) if offs else None,
        "inside_half_fov_count": sum(1 for r in rows if r["inside_half_fov"]),
        "under_10deg_count": sum(1 for r in rows if r["off_axis_deg"] <= 10.0),
        "cam_yaw_first": yaws[0] if yaws else None,
        "cam_yaw_last": yaws[-1] if yaws else None,
        "cam_yaw_span_deg": round(max(yaws) - min(yaws), 2) if yaws else None,
        "cam_yaw_distinct": len(set(yaws)),
        "per_frame": rows,
    }
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)

    print("CS_03_Dawn off-axis, from %s" % src)
    print("  cine frames        : %d" % out["cine_frames"])
    print("  cam yaw            : %.2f -> %.2f (span %.2f, %d distinct)"
          % (out["cam_yaw_first"], out["cam_yaw_last"],
             out["cam_yaw_span_deg"], out["cam_yaw_distinct"]))
    print("  off-axis worst     : %.2f deg   (target < 10)" % out["off_axis_worst_deg"])
    print("  off-axis min       : %.2f deg" % out["off_axis_min_deg"])
    print("  inside 37.5 halfFOV: %d/%d" % (out["inside_half_fov_count"], out["cine_frames"]))
    print("  <= 10 deg          : %d/%d" % (out["under_10deg_count"], out["cine_frames"]))
    print("")
    print("  n    t      cam_yaw  bearing  off_axis  dist_cm  shot")
    for r in rows:
        print("  %-4d %-6.2f %8.2f %8.2f %9.2f %8.1f  %s"
              % (r["n"], r["t"], r["cam_yaw"], r["bearing_deg"],
                 r["off_axis_deg"], r["dist_cm"],
                 "ok" if r["shot_exists"] else "MISSING"))
    print("")
    print("wrote %s" % dst)


if __name__ == "__main__":
    main()
