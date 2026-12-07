"""W35 anim-units probe v6: are the 4 shipped AnimSequences METRE or CM locals?

Settled so far (measured, do not re-derive):
  * `unreal.AnimationLibrary.get_bone_pose_for_frame(anim, bone, frame, flag)` works with FOUR
    args.  For every anim at frame 0 the pelvis reads t=(0,-0.950000,0), s=(1,1,1).
  * The live skeleton ref pose (positive control, read this way) is
      GN_Endo s=(100,100,100) t=(0,0,0)
      root   r=(0.707107,0,0,-0.707107)  s=1
      pelvis t=(0,-0.950000,0) s=1
      spine_01 t=-0.070000 · spine_02 t=-0.161245 · spine_03 t=-0.161245
      neck t=-0.140357 · head t=-0.100499        <- METRE locals + root scale 100
  * `AnimPose.export_text()` yields BoneNames/BoneIndices/ParentBoneIndices/LocalSpacePoses.
  * `get_anim_pose_at_frame` needs a 3rd arg: `unreal.AnimPoseEvaluationOptions()`.
  * `get_raw_track_position_data` returns 0 keys; `get_bone_track_by_name(...)` has no
    get_number_of_keys.

Frame 0 is the REST pose in all four, so it cannot answer the question.  v6 evaluates MID
frames (n//2) plus frame 0, and parses LocalSpacePoses into numbers.
"""
import io
import json
import re
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits6.json"
FOLDER = "/Game/GN_Character"
SKEL = FOLDER + "/GN_Grandpa_Skeleton"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
WATCH = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
res = {"control": {}, "anims": {}, "errors": []}
APX = unreal.AnimPoseExtensions
LIBS = unreal.AnimationLibrary
NUM = r"([-+0-9.eE]+)"


def out(m):
    unreal.log("[W45] " + str(m))
    print("[W45] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def split_top(payload):
    """Split `((a),(b,c),(d))` payload into top-level groups [(a) (b,c) (d)]."""
    groups, depth, cur = [], 0, []
    for ch in payload:
        if ch == "(":
            depth += 1
            if depth == 1:
                cur = []
                continue
        elif ch == ")":
            depth -= 1
            if depth == 0:
                groups.append("".join(cur))
                continue
        if depth >= 1:
            cur.append(ch)
    return groups


def parse_pose(txt):
    """-> ({bone: {s,q,t}}, meta). Defaults per UE export: omitted == identity/zero/one."""
    meta = {}
    if not txt:
        return {}, meta
    m = re.search(r"BoneNames=\((.*?)\)", txt)
    names = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    m = re.search(r"ParentBoneIndices=\(([^)]*)\)", txt)
    parents = [int(x) for x in m.group(1).split(",")] if m else []
    meta["names"] = names
    meta["parents"] = parents
    m = re.search(r"LocalSpacePoses=\(", txt)
    if not m or not names:
        return {}, meta
    start = m.end()
    depth, i = 1, start
    while i < len(txt) and depth:
        if txt[i] == "(":
            depth += 1
        elif txt[i] == ")":
            depth -= 1
        i += 1
    body = txt[start:i - 1]
    groups = split_top(body)
    meta["n_groups"] = len(groups)
    rows = {}
    for gi, g in enumerate(groups):
        name = names[gi] if gi < len(names) else "#%d" % gi
        e = {"s": [1.0, 1.0, 1.0], "t": [0.0, 0.0, 0.0], "q": [0.0, 0.0, 0.0, 1.0]}
        mm = re.search(r"Scale3D=\(X=" + NUM + ",Y=" + NUM + ",Z=" + NUM + r"\)", g)
        if mm:
            e["s"] = [float(mm.group(k)) for k in (1, 2, 3)]
        mm = re.search(r"Translation=\(X=" + NUM + ",Y=" + NUM + ",Z=" + NUM + r"\)", g)
        if mm:
            e["t"] = [float(mm.group(k)) for k in (1, 2, 3)]
        elif re.search(r"Translation\*=", g):
            e["t"] = "non-numeric"
        mm = re.search(r"Rotation=\(X=" + NUM + ",Y=" + NUM + ",Z=" + NUM + ",W=" + NUM + r"\)", g)
        if mm:
            e["q"] = [float(mm.group(k)) for k in (1, 2, 3, 4)]
        rows[name] = e
    return rows, meta


def watch(rows):
    o = {}
    for b in WATCH:
        r = rows.get(b)
        if r is None:
            o[b] = "absent"
            continue
        o[b] = {"s": [round(x, 4) for x in r["s"]],
                "t": [round(x, 5) for x in r["t"]] if isinstance(r["t"], list) else r["t"]}
    return o


# ---- control ---------------------------------------------------------------------------------
skel = unreal.load_asset(SKEL)
ctl = {}
try:
    pose = skel.get_reference_pose()
    txt = pose.export_text()
    rows, meta = parse_pose(txt)
    ctl = {"n_bones": meta.get("n_groups"), "rows": watch(rows)}
    ctl["pedigree_ok"] = bool(meta.get("n_groups")) == 25
except Exception as exc:  # noqa: BLE001
    note("control", "%s: %s" % (type(exc).__name__, exc))
res["control"] = ctl
out("CONTROL n_groups=%s pedigree_ok=%s" % (ctl.get("n_bones"), ctl.get("pedigree_ok")))
out("CONTROL rows=%s" % json.dumps(ctl.get("rows"), default=str))
CONTROL_OK = False
try:
    CONTROL_OK = abs(ctl["rows"]["GN_Endo"]["s"][0] - 100.0) < 1e-2 and \
        abs(ctl["rows"]["pelvis"]["t"][1] + 0.95) < 1e-4
except Exception:  # noqa: BLE001
    pass
ctl["control_ok"] = CONTROL_OK
out("CONTROL_OK=%s (instrument reproduces the KNOWN 100 + metre pelvis)" % CONTROL_OK)

# ---- anims -----------------------------------------------------------------------------------
for a in ANIMS:
    d = {}
    obj = unreal.load_asset(FOLDER + "/" + a)
    if obj is None:
        res["anims"][a] = {"loaded": False}
        out("%s NOT LOADED" % a)
        continue
    d["loaded"] = True
    try:
        d["n_frames"] = int(LIBS.get_num_frames(obj))
    except Exception as exc:  # noqa: BLE001
        note(a + ".get_num_frames", "%s: %s" % (type(exc).__name__, exc))
    frames = [0]
    if d.get("n_frames"):
        frames += [d["n_frames"] // 2, max(0, d["n_frames"] - 1)]
    for fr in frames:
        e = {"frame": fr}
        try:
            pose = APX.get_anim_pose_at_frame(obj, fr, unreal.AnimPoseEvaluationOptions())
            txt = pose.export_text()
            e["txt_len"] = len(txt)
            rows, meta = parse_pose(txt)
            e["n_groups"] = meta.get("n_groups")
            e["rows"] = watch(rows)
            if fr in (0, d.get("n_frames", 0) // 2):
                e["export_text"] = txt
        except Exception as exc:  # noqa: BLE001
            e["err"] = "%s: %s" % (type(exc).__name__, exc)
        d["f%d" % fr] = e
        out("%s f%d -> %s" % (a, fr, json.dumps({k: e.get(k) for k in ("n_groups", "rows", "err")},
                                               default=str)))
    # cross-check through the 4-arg library call at a MID frame too
    for b in ("GN_Endo", "pelvis", "spine_02", "head"):
        try:
            d.setdefault("lib4", {})[b] = str(
                LIBS.get_bone_pose_for_frame(obj, b, (d.get("n_frames", 1) // 2), True))
        except Exception as exc:  # noqa: BLE001
            d.setdefault("lib4", {})[b] = "ERR %s" % type(exc).__name__
    out("%s lib4 mid -> %s" % (a, json.dumps(d.get("lib4"), default=str)))
    res["anims"][a] = d

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS6_DONE wrote %s" % OUT)
