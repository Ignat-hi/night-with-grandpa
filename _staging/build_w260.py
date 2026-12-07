"""Build w260_cloth_mat.py from w228_cape.py by textual substitution.

w228's capture logic is the only one in this project that produces frames of the view it claims
(w253 and w255 both moved the camera and captured something else; w74's six "landed" files include
one that is empty gravel). So it is reused verbatim and only the case table, the report path, the
log tag and the output prefix change -- each substitution is asserted to match exactly once, so a
silent no-op is impossible.
"""

import ast
import os

SRC = r"E:/GNight/_staging/w228_cape.py"
DST = r"E:/GNight/_staging/w260_cloth_mat.py"

src = open(SRC, encoding="utf-8").read()


def sub(text, old, new):
    n = text.count(old)
    assert n == 1, "expected exactly 1 occurrence, found %d for: %r" % (n, old[:60])
    return text.replace(old, new)


src = sub(src, 'REPORT = r"E:/GNight/_staging/w228_cape.json"',
          'REPORT = r"E:/GNight/_staging/w260_cloth_mat.json"')

OLD_CASES = """CASES = [
    ("a_front", "front", 0.0),
    ("a_34", "34", 0.0),
    ("a_side", "side", 0.0),
    ("b_front", "front", 1.0),
    ("b_34", "34", 1.0),
    ("b_side", "side", 1.0),
]"""

NEW_CASES = """# Blend 1 (simulation) is the judged case; blend 0 (pure skinning) is the control, because the
# material has to look like cloth on the authored sheet too, not only on the simulated one.
CASES = [
    ("c_front", "front", 1.0),
    ("c_34", "34", 1.0),
    ("c_side", "side", 1.0),
    ("c_skin", "front", 0.0),
]"""

src = sub(src, OLD_CASES, NEW_CASES)
src = sub(src, 'png = "%s/w228_%s.png" % (OUT, tag)', 'png = "%s/w260_%s.png" % (OUT, tag)')
src = sub(src, 'unreal.log("[w228] " + str(m))', 'unreal.log("[w260] " + str(m))')

HEAD = '''"""w260_cloth_mat.py -- does the cloak read as CLOTH now that GN_Cloth's ORM channels are right?

Derived from w228_cape.py by textual substitution, so the capture mechanism is the proven one and only
the case list, the report path and the output names differ. w228's mechanism is kept exactly: the
CAMERA IS NEVER MOVED. The subject is placed 330 cm along the player camera's own horizontal forward
and re-asserted every tick.

That constraint is not stylistic. Every harness in this project that moved the camera captured a frame
the camera never rendered: w253 and w255 lost whole runs to it, and w74's "6 of 6 landed" files turned
out to be frames of the wrong view (Saved/shots/grandpa_v43_face_90.png is empty gravel, not a face).

THE QUESTION THIS ANSWERS. w259 swapped two channel masks in GN_Cloth: metallic now reads the ORM's B
(0.00) and roughness its G (0.85), where before it read 0.85 metallic at 0.00 roughness -- chrome
foil. A graph readback proves the wiring; only a frame can show whether a near-black dielectric at
roughness 0.85 looks like wet cloth rather than a pale mirror.

Writes _staging/w260_cloth_mat.json and Saved/shots/w260_c_*.png.
"""

'''

i = src.index("import json")
src = HEAD + src[i:]

ast.parse(src)
open(DST, "w", encoding="utf-8").write(src)
print("wrote %s (%d bytes, syntax ok)" % (DST, len(src)))
print("  cases replaced : %s" % ("c_front" in src))
print("  prefix replaced: %s" % ("w260_%s.png" in src))
print("  camera moved?  : %s" % ("set_level_viewport_camera_info" in src))
