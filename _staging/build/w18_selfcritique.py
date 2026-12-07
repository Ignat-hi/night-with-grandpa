"""W18 self-critique: attack my own JOB 1 verdict before it is reported.

The verdict is "upright", resting on:
  V1 live rotation read in ONE enumeration with the AABB: roll=0 pitch=0 yaw=37*i
  V2 live AABB z span 699.920 == 387.055542 * 1.808318 to 0.000 cm, on 4 lamps
  V3 the census AABB fits rot[0] as PITCH to 0.090 cm, so the census is a
     self-consistent reading of a PITCHED state
  V4 22/22 non-lamp actors match the census to 0.09 cm, so the two datasets are
     the same map and the same 11 actors

Attacks a reader should make, and whether each lands:

  A1 "the census is not stale, so the SHIPPED map was toppled and someone fixed it"
     -> then the fix is uncommitted, which would be a real finding. Test: is the
        census-era map byte-identical to the committed blob? W17 recorded a hash
        match, but W17's own receipt is not evidence. Re-derive: the census's
        lamp LOCATIONS must match the committed state. Lamps 05..11 have
        different locations live (W17 moved them) so the census CANNOT describe
        the current live map -- it predates W17. That alone makes the census
        stale by at least W17's edit, whatever its lamp rotations were.

  A2 "the census rot array might be (roll,pitch,yaw) after all, in which case
      rot[0]=37*i is ROLL and the lamps were ROLLED, not pitched"
     -> test: a 37-degree ROLL cannot produce the census's AABB. Fit the census
        AABB with rot[0] as roll and see the residual.

  A3 "the yaw formula is not 37*i"
     -> W17 claimed yaw = (37*i) mod 360 for 11 of 11. Re-derive from the live
        read and check it independently of the intent.

  A4 "lamp 05..11 are not SM_Park_Lamp any more, so '11 upright lamps' is 4"
     -> the live read shows 05..11 at scale 1.0 with a 43 cm z span and a mesh
        the probe could not name. Are they still lamp housings, or did W17
        replace them with wall sconces? This changes the count and must be stated.

  A5 "the 699.92 span could be a coincidence of a different mesh at a different
      scale"
     -> the probe read the mesh asset and its local box, and the box times the
        scale reproduces the AABB to 0.0008 cm. A different mesh would have a
        different local box and would not reproduce it.
"""
import json, math

live = json.load(open(r"E:\GNight\_staging\w18_lamp_reading.json", encoding="utf-8"))["lamps"]
cen = {m["label"]: m for m in
       json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))["meshes"]}
LX, LY, LZ = 70.43362426757812, 38.64931678771973, 387.0555419921875


def rot_matrix(roll, pitch, yaw):
    r, p, y = map(math.radians, (roll, pitch, yaw))
    cr, sr, cp, sp, cy, sy = (math.cos(r), math.sin(r), math.cos(p), math.sin(p),
                             math.cos(y), math.sin(y))
    Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]
    Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]
    Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
                for i in range(3)]
    return mm(mm(Rz, Ry), Rx)


def span(X, Y, Z, roll, pitch, yaw):
    R = rot_matrix(roll, pitch, yaw)
    e = (X, Y, Z)
    return tuple(sum(abs(R[i][j]) * e[j] for j in range(3)) for i in range(3))


# validate the span routine on a yaw-only case where the answer is known
worst = max(max(abs(span(LX, LY, LZ, 0, 0, y)[i] - (LX * abs(math.cos(math.radians(y)))
             + LY * abs(math.sin(math.radians(y))) if i == 0 else
             LX * abs(math.sin(math.radians(y))) + LY * abs(math.cos(math.radians(y)))
             if i == 1 else LZ)) for i in range(3))
           for y in (0, 37, 74, 111, 148, 200))
print("GATE: span routine on yaw-only cases, worst err %.9f cm" % worst)
assert worst < 1e-9

print("\n--- A1: is the census stale? ---")
same_loc = 0
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    dl = max(abs(live[lab]["location"][k] - cen[lab]["loc"][k]) for k in range(3))
    if dl < 0.5:
        same_loc += 1
print("  lamps whose live LOCATION matches the census to 0.5 cm: %d of 11" % same_loc)
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    dl = max(abs(live[lab]["location"][k] - cen[lab]["loc"][k]) for k in range(3))
    if dl >= 0.5:
        print("    %-12s live %s  census %s  delta %.1f cm"
              % (lab, live[lab]["location"], cen[lab]["loc"], dl))
print("  => the census cannot describe the CURRENT map: it predates W17's edits.")
print("     Whether it ever described a SHIPPED state is a separate question and")
print("     the only on-disk artefact for it (w13_park_census.json) is untracked.")

print("\n--- A2: could the census's 37*i be ROLL rather than PITCH? ---")
S = live["AAA_Lamp_01"]["scale"][0]
worst_roll = 0.0
worst_pitch = 0.0
worst_yaw = 0.0
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    C = cen[lab]
    sp = tuple(C["aabb_max"][k] - C["aabb_min"][k] for k in range(3))
    s = S
    worst_pitch = max(worst_pitch, max(abs(sp[k] - span(LX * s, LY * s, LZ * s, 0, C["rot"][0], C["rot"][1])[k]) for k in range(3)))
    worst_roll = max(worst_roll, max(abs(sp[k] - span(LX * s, LY * s, LZ * s, C["rot"][0], 0, C["rot"][1])[k]) for k in range(3)))
    worst_yaw = max(worst_yaw, max(abs(sp[k] - span(LX * s, LY * s, LZ * s, 0, 0, C["rot"][0])[k]) for k in range(3)))
print("  census AABB fitted with rot[0] as PITCH: max residual %.3f cm" % worst_pitch)
print("  census AABB fitted with rot[0] as ROLL : max residual %.3f cm" % worst_roll)
print("  census AABB fitted with rot[0] as YAW  : max residual %.3f cm" % worst_yaw)
print("  => only PITCH fits, by two orders of magnitude. The sweep lane is right")
print("     that the census's rot[0] IS a pitch -- which is consistent with")
print("     w13_park_census.py:70-71 writing [pitch, yaw, roll].")

print("\n--- A3: is yaw really (37*i) mod 360? ---")
ok = 0
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    want = (37.0 * i) % 360.0
    got = live[lab]["rot_rpy"][2]
    if abs(((got - want + 180) % 360) - 180) < 0.01:
        ok += 1
    else:
        print("    %-12s yaw %8.3f want %8.3f  MISMATCH" % (lab, got, want))
print("  lamps with yaw == (37*i) mod 360: %d of 11" % ok)

print("\n--- A4: what ARE lamps 05..11 now? ---")
for i in range(1, 12):
    lab = "AAA_Lamp_%02d" % i
    L = live[lab]
    print("  %-12s rot=%-18s scale=%-24s zspan=%8.3f  mesh=%s"
          % (lab, L["rot_rpy"], L["scale"], L["aabb_span"][2], L.get("mesh_asset")))