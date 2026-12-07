"""W18 JOB 1 part 3b: the byte scan's POSITIVE control.

w18_umap_bytes.py reported 0 hits for every 37*i quaternion in the working map,
the committed blob, and git HEAD -- but the LIVE editor reads AAA_Lamp_01 at
yaw=37, which means that rotation IS in the file. So a zero from that scan is a
broken instrument, not evidence, and the negative-only control (a deadbeef
sentinel) proved nothing.

This pass finds out how FTransform rotation is actually stored, by searching for
values the live read PROVES are present, and reports a positive control before
any absence is claimed. Counts by [System.IO.File]::ReadAllBytes equivalent --
never .Matches.
"""
import math, struct, subprocess

LIVE = r"E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap"
HEAD_BLOB = "747264fc391c3f9735498f5fbaf992aedc3b7d0b"


def git_blob(spec):
    return subprocess.run(["git", "-C", r"E:\GNight", "cat-file", "blob", spec],
                          capture_output=True).stdout


def f32(x):
    return struct.pack("<f", x)


def f64(x):
    return struct.pack("<d", x)


live = open(LIVE, "rb").read()
head = git_blob(HEAD_BLOB)
githead = git_blob("HEAD:Content/GrandpaNight/Maps/L_ParkNight.umap")

print("sizes: working=%d  blob747264fc=%d  gitHEAD=%d" % (len(live), len(head), len(githead)))
print("blob747264fc == gitHEAD bytes: %s" % (head == githead))

print("\n--- POSITIVE CONTROL: values the live read proves are present ---")
probes = [
    ("lamp_01 loc 989.949 (f32)", f32(989.949)),
    ("lamp_01 loc -989.949 (f32)", f32(-989.949)),
    ("lamp_01 scale 1.808318 (f32)", f32(1.808318)),
    ("cover loc 989.949-adjacent 570.9 (f32)", f32(570.9)),
    ("gazebo loc 0.0 -- useless, skip", None),
]
for name, pat in probes:
    if pat is None:
        continue
    print("  %-42s working=%3d  blob=%3d  gitHEAD=%3d"
          % (name, live.count(pat), head.count(pat), githead.count(pat)))

print("\n--- Is the 37-degree rotation stored as a QUAT or as a ROTATOR? ---")
h = math.radians(37.0) / 2.0
quat = f32(0.0) + f32(math.sin(h)) + f32(0.0) + f32(math.cos(h))
quat_xfirst = f32(math.sin(h)) + f32(0.0) + f32(0.0) + f32(math.cos(h))
print("  quat (x,y,z,w)=yaw37 as 4xf32  working=%d blob=%d gitHEAD=%d"
      % (live.count(quat), head.count(quat), githead.count(quat)))
print("  quat (x,y,z,w)=pitch37        working=%d blob=%d gitHEAD=%d"
      % (live.count(quat_xfirst), head.count(quat_xfirst), githead.count(quat_xfirst)))
print("  raw f32 37.0 (degs)          working=%d blob=%d gitHEAD=%d"
      % (live.count(f32(37.0)), head.count(f32(37.0)), githead.count(f32(37.0))))
print("  raw f32 0.3173046564 (=sin18.5) working=%d blob=%d gitHEAD=%d"
      % (live.count(f32(math.sin(h))), head.count(f32(math.sin(h))),
         githead.count(f32(math.sin(h)))))
print("  raw f64 37.0                 working=%d blob=%d gitHEAD=%d"
      % (live.count(f64(37.0)), head.count(f64(37.0)), githead.count(f64(37.0))))

print("\n--- CONTRAST: a rotation value that is definitely NOT in the park ---")
for deg in (12.3456, 200.0, 301.75):
    hh = math.radians(deg) / 2.0
    q = f32(0.0) + f32(math.sin(hh)) + f32(0.0) + f32(math.cos(hh))
    print("  yaw %-8.4f quat working=%d blob=%d gitHEAD=%d"
          % (deg, live.count(q), head.count(q), githead.count(q)))

print("\n--- All 11 authored angles, both axis orders, per blob ---")
ANGLES = [(37.0 * i) % 360.0 for i in range(1, 12)]
for ai, nm in ((0, "PITCH_x"), (1, "YAW_y"), (2, "ROLL_z")):
    for label, blob in (("working", live), ("blob", head), ("gitHEAD", githead)):
        hits = []
        for a in ANGLES:
            hh = math.radians(a) / 2.0
            v = [0.0, 0.0, 0.0]
            v[ai] = math.sin(hh)
            v.append(math.cos(hh))
            q = b"".join(f32(x) for x in v)
            n = blob.count(q)
            if n:
                hits.append("%.0f:%d" % (a, n))
        print("  %-8s %-8s %s" % (nm, label, " ".join(hits) if hits else "(none)"))