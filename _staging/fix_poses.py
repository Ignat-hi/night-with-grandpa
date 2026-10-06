import io
p = r"E:\GNight\_staging\build\capture_eyes_gate.py"
s = io.open(p, encoding="utf-8").read()
# _shot is (slug, x, y, z, yaw, pitch, note) - the yaw came out BEFORE pitch.
# My poses were written pitch-first, which aimed every camera at the sky/floor.
fixes = [
 ('_shot("wide_interior", -2000, 3000, 600, 8, -56,',        '_shot("wide_interior", -2000, 3000, 600, -56, -8,'),
 ('_shot("close_texture", 300, 300, 220, 14, 200,',           '_shot("close_texture", 300, 300, 220, 200, -14,'),
 ('_shot("void_check", 0, 0, 500, 18, 45,',                   '_shot("void_check", 0, 0, 500, 45, -18,'),
 ('_shot("exterior", -5000, 6000, 1400, -12, -140,',           '_shot("exterior", -5000, 6000, 1400, -50, -10,'),
 ('_shot("wide_interior", 5600, -5600, 700, 4, 135,',         '_shot("wide_interior", 5600, -5600, 700, 135, -4,'),
 ('_shot("close_texture", -3000, 3000, 260, 16, -40,',        '_shot("close_texture", -3000, 3000, 260, -45, -3,'),
 ('_shot("void_check", 0, 0, 600, 20, 45,',                   '_shot("void_check", 0, 0, 600, 45, -20,'),
 ('_shot("exterior", -9000, 9000, 1600, -14, -135,',          '_shot("exterior", -9000, 9000, 1600, -45, -7,'),
]
for a,b in fixes:
    assert a in s, "NOT FOUND: " + a
    s = s.replace(a,b,1)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("8 poses corrected to (yaw, pitch) order")