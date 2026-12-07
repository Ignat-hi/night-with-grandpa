import json
d = json.load(open(r"E:\GNight\_staging\w17_census_parse.json", encoding="utf-8"))
print("label         loc                              rot(p,y,r) placed        size_cm                      z-range")
for m in d["lamps"]:
    zr = "%.0f..%.0f" % (m["aabb_min"][2], m["aabb_max"][2])
    print("%-13s %-31s %-27s %-27s %s" % (m["label"], str(m["loc"]), str(m["rot"]), str(m["size_cm"]), zr))
print()
print("--- decode: authored yaw 37*i went in as PITCH (unreal.Rotator is roll,pitch,yaw) ---")
import math
def ue_norm(a):
    a = a % 360.0
    return a - 360.0 if a > 180.0 else a
for i in range(1, 12):
    y = (37.0 * i) % 360
    p = ue_norm(y)
    # what art_pass_park_v2.py:1695 produced: Rotator(pitch=yaw_intended, yaw=pitch_intended=0, roll=roll_intended=0)
    print("  AAA_Lamp_%02d  intended_yaw=%6.1f  ->  roll=%d pitch=%+7.1f yaw=%d" % (i, y, 0, p, 0))
print()
print("--- giants (the AABB poisoners) ---")
for g in d["giants"]:
    if g["label"].startswith("AAA_DeadTrunk"):
        print("  %-18s size=%-26s loc=%-22s rot=%s" % (g["label"], g["size_cm"], g["loc"], g["rot"]))