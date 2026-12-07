"""Build w261 from w260 by textual substitution.

Two instrument defects in w260 are fixed here, both measured from its own report and frames:

1. THE FIRST SIMULATED FRAME WAS A TRANSIENT. c_front (blend 1) shows a closed white column with no
   face, while c_34 and c_side (also blend 1) show the face and the open front. Placement teleports
   the actor for every case, and WAIT_FRAMES = 12 is not enough for the sheet to settle after that,
   so the first capture is mid-collapse. WAIT_FRAMES 12 -> 60 and GAP_FRAMES 8 -> 12.

2. THE KEY LIGHT WAS OVER-DRIVEN. w228 raised the pawn spotlight to 12 000 cd, which at the 3.36 m
   subject distance is roughly 1 000 lux -- overcast-daylight illuminance in a night park. The ground
   reads p50 78 with 5 % above 120, and after w259 made the cloth a dielectric the cape reads p50 130,
   i.e. BRIGHTER than the gravel under a light 3.3 m nearer. w74's own calibration is I ~= 0.044 * d^2,
   which at 330 cm is 4 790 cd, so 12 000 was 2.5x that. Set to 4 800.

Everything else -- the case list, the camera discipline (the camera is never moved), the blend
readback, the placement error readback -- is inherited unchanged, because it works.
"""

import ast

SRC = r"E:/GNight/_staging/w260_cloth_mat.py"
DST = r"E:/GNight/_staging/w261_cloth_mat2.py"

src = open(SRC, encoding="utf-8").read()


def sub(text, old, new):
    n = text.count(old)
    assert n == 1, "expected 1 occurrence, found %d for %r" % (n, old[:70])
    return text.replace(old, new)


src = sub(src, 'REPORT = r"E:/GNight/_staging/w260_cloth_mat.json"',
          'REPORT = r"E:/GNight/_staging/w261_cloth_mat2.json"')
src = sub(src, "WAIT_FRAMES = 12", "WAIT_FRAMES = 60")
src = sub(src, "GAP_FRAMES = 8", "GAP_FRAMES = 12")
src = sub(src, "lights[0].set_intensity(12000.0)", "lights[0].set_intensity(4800.0)")
src = sub(src, 'S["light"] = "pawn spot raised to 12000"',
          'S["light"] = "pawn spot set to 4800 (w74 calibration 0.044*d^2 at 330 cm)"')
src = sub(src, 'png = "%s/w260_%s.png" % (OUT, tag)', 'png = "%s/w261_%s.png" % (OUT, tag)')
src = sub(src, 'unreal.log("[w260] " + str(m))', 'unreal.log("[w261] " + str(m))')

HEAD = '''"""w261_cloth_mat2.py -- the cloak under calibrated light, with each placement allowed to settle.

w260 answered one thing and exposed two instrument defects, both fixed here and both measured from its
own report rather than guessed:

  * c_front (blend 1) is a closed white column with no face; c_34 and c_side (also blend 1, 20+ frames
    later) show the face and the open front. Placement teleports the actor for every case and 12
    frames is not long enough for the sheet to settle, so WAIT_FRAMES is now 60 and GAP_FRAMES 12.
  * w228 lit the subject with 12 000 cd at 3.36 m, about 1 000 lux in a night park. The ground then
    reads p50 78 and, once w259 made the cloth a dielectric, the cape reads p50 130 -- brighter than
    gravel under a light 3.3 m nearer. 12 000 was 2.5x w74's own calibration of I ~= 0.044 * d^2, so
    the key light is 4 800 cd here.

The camera is still never moved (that is what makes the capture follow the view), the blend readback
and the placement readback are unchanged, and the case list is the same four. The question is the one
a graph readback cannot answer: with metallic reading the ORM's B (0.00) and roughness its G (0.85),
does the cloak read as cloth or as a pale sheet?

Writes _staging/w261_cloth_mat2.json and Saved/shots/w261_c_*.png.
"""

'''

src = HEAD + src[src.index("import json"):]
ast.parse(src)
open(DST, "w", encoding="utf-8").write(src)
print("wrote %s (%d bytes, syntax ok)" % (DST, len(src)))
for probe in ("WAIT_FRAMES = 60", "GAP_FRAMES = 12", "set_intensity(4800.0)",
              "w261_c_sentinel" if False else "w261_%s.png"):
    print("  %-22s %s" % (probe, probe in src))
