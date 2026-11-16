"""Build w264 from w261: hold the pose until the capture lands, and add per-case distance.

TWO INSTRUMENT DEFECTS, both measured from w261's own frames rather than guessed.

1. THREE OF FOUR FRAMES HAD NO SUBJECT IN THEM. w261's report claimed loc_err_cm 0.0 for all four
   cases, and the montage (_staging/w263_montage.png) shows the truth: yaw 34 framed the whole
   figure, yaw 0 put it half off the left edge, and yaw 90 plus the blend-0 control did not contain
   it at all. hold() does run every tick, so the placement was not abandoned -- but the high-res
   screenshot renders and writes on its own schedule, and the harness moved on after a fixed frame
   count. w74 already learned this ("silently drops overlapping requests; wait for the FILE, not for
   a frame count") and w261 applied only half of it. The fix is an `await` step: after requesting a
   capture, keep holding the same pose until the PNG exists and has real bytes, then advance.

2. NO CLOSE-UP HAS EVER WORKED, because every attempt moved the camera and the capture ignored it
   (Saved/shots/grandpa_v43_face_90.png is empty gravel). The subject can instead be placed at any
   distance along the camera's own forward, so distance becomes a per-case parameter and the camera
   still never moves. The key light is scaled per case with w74's own calibration (I = 0.044 * d^2)
   so a 120 cm face shot is exposed like a 330 cm full-figure shot instead of 7.5x brighter.

Six cases: full figure at the known-good yaw, a side and a back view, a 120 cm face, a 175 cm
shoulder band, and the blend-0 control at 330 cm. Everything else is inherited unchanged.
"""

import ast

SRC = r"E:/GNight/_staging/w261_cloth_mat2.py"
DST = r"E:/GNight/_staging/w264_cloth_views.py"

src = open(SRC, encoding="utf-8").read()
if "\nimport os\n" not in src:
    # w261 does not import os; the await step needs it to see the file land.
    src = src.replace("\nimport json\n", "\nimport json\nimport os\n", 1)
    assert "\nimport os\n" in src, "could not add the os import"


def sub(text, old, new):
    n = text.count(old)
    assert n == 1, "expected 1 occurrence, found %d for %r" % (n, old[:70])
    return text.replace(old, new)


src = sub(src, 'REPORT = r"E:/GNight/_staging/w261_cloth_mat2.json"',
          'REPORT = r"E:/GNight/_staging/w264_cloth_views.json"')
src = sub(src, 'png = "%s/w261_%s.png" % (OUT, tag)', 'png = "%s/w264_%s.png" % (OUT, tag)')
src = sub(src, 'unreal.log("[w261] " + str(m))', 'unreal.log("[w264] " + str(m))')

# ---- per-case distance ---------------------------------------------------------------------------
src = sub(src, "DIST = 330.0          # camera-to-subject, cm. A 190 cm figure fills the frame at this range.",
          "DIST = 330.0          # camera-to-subject, cm. A 190 cm figure fills the frame at this range.\n"
          "DIST_BY_TAG = {}       # filled below, per case")

OLD_CASES = """# Blend 1 (simulation) is the judged case; blend 0 (pure skinning) is the control, because the
# material has to look like cloth on the authored sheet too, not only on the simulated one.
CASES = [
    ("c_front", "front", 1.0),
    ("c_34", "34", 1.0),
    ("c_side", "side", 1.0),
    ("c_skin", "front", 0.0),
]"""

NEW_CASES = """# Blend 1 (simulation) is the judged case; blend 0 (pure skinning) is the control.
# yaw 34 is the only angle that framed the whole figure in w261, so the close-ups reuse it and only
# the distance changes. The camera is still never moved -- the SUBJECT moves, in front of it.
CASES = [
    ("v_full34", "34", 1.0),
    ("v_full90", "side", 1.0),
    ("v_back", "back", 1.0),
    ("v_face", "34", 1.0),
    ("v_shoulders", "34", 1.0),
    ("v_skin34", "34", 0.0),
]

DIST_BY_TAG = {
    "v_full34": 330.0,
    "v_full90": 330.0,
    "v_back": 330.0,
    "v_face": 120.0,
    "v_shoulders": 175.0,
    "v_skin34": 330.0,
}

# w74's own exposure calibration: intensity that keeps the subject on the same midtone at any range.
LIGHT_K = 0.044"""
src = sub(src, OLD_CASES, NEW_CASES)

# ---- place() honours the per-case distance -------------------------------------------------------
src = sub(src, "    o = unreal.Vector(cl.x + hx * DIST, cl.y + hy * DIST, base.z)",
          '    d = float(_st.get("dist", DIST))\n'
          "    o = unreal.Vector(cl.x + hx * d, cl.y + hy * d, base.z)")

# ---- keep the light component so its intensity can follow the distance ----------------------------
src = sub(src, '                lights[0].set_intensity(4800.0)\n'
               '                S["light"] = "pawn spot set to 4800 (w74 calibration 0.044*d^2 at 330 cm)"',
          '                lights[0].set_intensity(4800.0)\n'
          '                _st["light"] = lights[0]\n'
          '                S["light"] = "pawn spot scaled per case: I = 0.044 * d^2 (w74 calibration)"')

# ---- set the distance and the matching light intensity at placement ------------------------------
src = sub(src, '            _st["rec"]["place"] = place(side)',
          '            _st["dist"] = DIST_BY_TAG.get(tag, DIST)\n'
          '            _st["rec"]["dist_cm"] = _st["dist"]\n'
          '            lgt = _st.get("light")\n'
          '            if lgt is not None:\n'
          '                try:\n'
          '                    lgt.set_intensity(LIGHT_K * _st["dist"] * _st["dist"])\n'
          '                    _st["rec"]["light_intensity"] = round(LIGHT_K * _st["dist"] * _st["dist"], 1)\n'
          '                except Exception as e:\n'
          '                    S["errors"].append("light %s: %s" % (tag, str(e)[:120]))\n'
          '            _st["rec"]["place"] = place(side)')

# ---- wait for the FILE, holding the pose ---------------------------------------------------------
OLD_TAIL = """            _st["step"] = "gap"
            _st["n"] = 0
            save()
            return

    if _st["phase"] == "flush":"""

NEW_TAIL = """            _st["step"] = "await"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "await":
            # Hold this pose until the capture is on disk. The screenshot renders and writes on its
            # own schedule; advancing on a frame count is what produced three subject-free frames in
            # w261 while the readback reported loc_err_cm 0.0 for all four.
            _st["n"] += 1
            pend = _st["rec"].get("png")
            ok = False
            if pend and os.path.exists(pend):
                try:
                    ok = os.path.getsize(pend) > 10000
                except Exception:
                    ok = False
            if ok or _st["n"] > 600:
                _st["rec"]["await_frames"] = _st["n"]
                _st["rec"]["landed"] = bool(ok)
                if not ok:
                    S["errors"].append("shot %s never landed" % _st["rec"].get("tag"))
                _st["step"] = "gap"
                _st["n"] = 0
                save()
                return
            save()
            return

    if _st["phase"] == "flush":"""
src = sub(src, OLD_TAIL, NEW_TAIL)

HEAD = '''"""w264_cloth_views.py -- the cloak from six angles, with the pose held until each capture lands.

Built from w261 by textual substitution. Two instrument defects are fixed, each measured from w261's
frames rather than guessed:

1. THREE OF FOUR FRAMES CONTAINED NO SUBJECT. The report said loc_err_cm 0.0 for every case; the
   montage (_staging/w263_montage.png) shows yaw 34 framed the figure, yaw 0 clipped it at the left
   edge, and yaw 90 plus the blend-0 control did not contain it at all. hold() does run every tick,
   so the pose was not abandoned -- but the high-res screenshot renders and writes on its own
   schedule and the harness advanced on a frame count. w74 already learned this and w261 applied only
   half of it. There is now an `await` step that keeps holding the pose until the PNG exists with
   real bytes.

2. CLOSE-UPS HAVE NEVER WORKED because every earlier attempt moved the CAMERA, which the capture
   ignores (Saved/shots/grandpa_v43_face_90.png is empty gravel). The subject is now placed at a
   per-case distance along the camera's own forward, so the camera still never moves, and the key
   light is scaled with w74's calibration (I = 0.044 * d^2) so a 120 cm face shot is exposed like a
   330 cm full-figure shot.

Six cases: full figure at the angle that worked, a side view, a back view, a 120 cm face, a 175 cm
shoulder band, and the blend-0 control. Writes _staging/w264_cloth_views.json and
Saved/shots/w264_v_*.png.
"""

'''

src = HEAD + src[src.index("import json"):]
ast.parse(src)
open(DST, "w", encoding="utf-8").write(src)
print("wrote %s (%d bytes, syntax ok)" % (DST, len(src)))
for probe in ("DIST_BY_TAG", '"v_face": 120.0', '"await"', "await_frames", "LIGHT_K",
              "w264_%s.png", "_st[\"dist\"] = DIST_BY_TAG"):
    print("  %-26s %s" % (probe, probe in src))
