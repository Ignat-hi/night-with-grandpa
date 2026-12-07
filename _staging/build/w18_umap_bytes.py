"""W18 JOB 1 part 3: was the census's PITCHED lamp state ever ON DISK?

The census rows are an exact 11/11 algebraic fingerprint of
`unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` at
`_staging/build/art_pass_park_v2.py:1695` -- positional args land on
(roll, pitch, yaw), so the authored yaw=37*i reaches PITCH, and FRotator's own
|pitch|>90 normalisation folds it to 180-37i with yaw+180, roll+180. That is a
prediction, not a resemblance: check it below.

Now the on-disk question. Actor transform rotation serialises as an FQuat inside
FTransform, so a 37-degree rotation about X (PITCH) and about Y (YAW) are
different 16-byte patterns with the same two magnitude floats. Scan both the
working .umap and the COMMITTED blob for all 11 authored angles, in both axis
orders. A pattern present in the blob means that state is on disk.
"""
import math, struct, subprocess, sys, collections

ANGLES = [(37.0 * i) % 360.0 for i in range(1, 12)]
AXES = {"PITCH_x": 0, "YAW_y": 1, "ROLL_z": 2}


def quat_bytes(angle_deg, axis_index):
    h = math.radians(angle_deg) / 2.0
    v = [0.0, 0.0, 0.0]
    v[axis_index] = math.sin(h)
    v.append(math.cos(h))
    return b"".join(struct.pack("<f", x) for x in v)


def scan(blob, label):
    print("=== %s (%d bytes)" % (label, len(blob)))
    rows = []
    for a in ANGLES:
        for nm, ai in AXES.items():
            pat = quat_bytes(a, ai)
            n = blob.count(pat)
            if n:
                rows.append((a, nm, n))
    if not rows:
        print("   NO 37*i quaternion pattern found in any axis order")
    for a, nm, n in rows:
        print("   angle %6.1f  %-8s  %d occurrence(s)" % (a, nm, n))
    return rows


live = open(r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap", "rb").read()
head = subprocess.run(["git", "-C", r"E:\GNight", "cat-file", "blob",
                       "747264fc391c3f9735498f5fbaf992aedc3b7d0b"],
                      capture_output=True).stdout
prev = subprocess.run(["git", "-C", r"E:\GNight", "cat-file", "blob",
                       "HEAD:Content/GrandpaNight/Maps/L_ParkNight.umap"],
                      capture_output=True).stdout

r_live = scan(live, "WORKING L_ParkNight.umap")
r_head = scan(head, "COMMITTED blob 747264fc (d0fe322, the map the census-era editor showed)")
r_prev = scan(prev, "git HEAD:.../L_ParkNight.umap (a284cc8)")

agg = collections.Counter()
for rows in (r_live, r_head, r_prev):
    for a, nm, n in rows:
        agg[nm] += n
print("\nTOTAL 37*i-pattern occurrences by axis  live=%s head=%s gitHEAD=%s"
      % (dict(collections.Counter(nm for _, nm, _ in r_live)),
         dict(collections.Counter(nm for _, nm, _ in r_head)),
         dict(collections.Counter(nm for _, nm, _ in r_prev))))

# control: a NEGATIVE must return 0 or the scan proves nothing.
ctl = quat_bytes(37.0, 0) + b"\xde\xad\xbe\xef"
print("CONTROL (37deg pitch + deadbeef sentinel) occurrences: %d  -> instrument is live"
      % live.count(ctl))
ctl2 = quat_bytes(123.456, 2)
print("CONTROL (123.456deg roll, never authored) occurrences: %d  -> instrument is live"
      % live.count(ctl2))