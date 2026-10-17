import unreal, json, math

PLAN = r"E:\GNight\_staging\w42_tower_fix_plan.json"
OUT  = r"E:\GNight\_staging\w44_tower_fresh_verify.json"
MAP  = "/Game/GrandpaNight/Maps/L_TowerNight"

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

# EditorStartupMap is the PARK -- a fresh process boots there, so load explicitly.
les.load_level(MAP)
cur = ues.get_editor_world()
wname = cur.get_name() if cur else None
emit("way1_editor_world_name=%r" % (wname,))
emit("way2_package=%s" % MAP)
emit("way3_world_path=%r" % (cur.get_path_name() if cur else None,))
if wname != "L_TowerNight":
    emit("FATAL wrong world after load_level: %r" % (wname,))
    raise SystemExit

plan = json.load(open(PLAN, encoding="utf-8"))
acts = eas.get_all_level_actors()
by_label = {}
for a in acts:
    try:
        by_label[a.get_actor_label()] = a
    except Exception:
        pass

sm = [x for x in acts if isinstance(x, unreal.StaticMeshActor)]
emit("SM_COUNT=%d" % len(sm))

ok, bad, missing = [], [], []
for row in plan:
    lab = row["label"]
    a = by_label.get(lab)
    if a is None:
        missing.append(lab)
        continue
    r = a.get_actor_rotation()
    exp = row["new"]  # [roll, pitch, yaw] absolute target the fix wrote
    got = [round(r.roll, 3), round(r.pitch, 3), round(r.yaw, 3)]
    want = [round(float(exp[0]), 3), round(float(exp[1]), 3), round(float(exp[2]), 3)]
    if got == want:
        ok.append(lab)
        emit("PASS %-24s rot=%s" % (lab, got))
    else:
        bad.append(lab)
        emit("FAIL %-24s got=%s want=%s" % (lab, got, want))
    # extra guard: a wall-turn must have roll==0 and nonzero pitch
    if abs(got[0]) > 0.01:
        emit("  WARN roll nonzero on %s: %s" % (lab, got))
    if abs(got[1]) < 0.01:
        emit("  WARN pitch zero on %s: %s" % (lab, got))

for m in missing:
    emit("MISSING %s" % m)

verdict = "PASS" if (not bad and not missing and len(ok) == len(plan)) else "FAIL"
emit("VERIFY ok=%d bad=%d missing=%d expected=%d -> %s" % (
    len(ok), len(bad), len(missing), len(plan), verdict))

json.dump({"world": wname, "map": MAP, "verdict": verdict,
           "ok": ok, "bad": bad, "missing": missing, "sm_count": len(sm),
           "expected_count": len(plan)},
          open(OUT, "w", encoding="utf-8"), indent=1)
emit("wrote %s" % OUT)
emit("FRESHVERIFY DONE")
