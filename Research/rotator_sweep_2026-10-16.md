# Rotator-bug + scale-100 sweep — 2026-10-16 (read-only lane; nothing edited, applied nothing)

Scope: all 305 `.py` files under `_staging/build/` + `Saved/shots/` (the whole ingest).
Method: every `Rotator(` construction site enumerated; positional-arg sites judged by
authorial intent (an asymmetric case that is sane under exactly one convention);
zero/keyword sites accepted by construction. Scale-100 sites enumerated separately.
Nothing below was applied — this lane outputs the list only.

## 1. BUGGED — fix proposed, not applied

| # | Site | What it does | Evidence of intent | Proposed fix |
|---|---|---|---|---|
| 1 | `art_pass_factory.py:1499` | `_spawn(... SpotLight ..., (-62.0, 18.0, 0.0), ...)` → splat `Rotator(*rot)` feeds **roll=-62, pitch=+18, yaw=0** | `stage_lights` docstring (v2 `:1714-1718`): "one spot per caged lamp fixture", hung at `cz-60` directly above a machine. A task light there must aim DOWN. pitch=+18 aims above horizontal; pitch=-62 aims steeply down. Only the `(pitch,yaw,roll)` reading of the tuple is sane, so the splat mis-aims by ~80° | keywords: `roll=0.0, pitch=-62.0, yaw=18.0` |
| 2 | `art_pass_factory_v2.py:1747` | same call, same tuple, same `_spawn` splat (`:1397`/`:1402`) | same as #1 | same as #1 |
| 3 | `w8_cloth_spawn.py:95` | `add_light(DirectionalLight, ..., (-28.0, 38.0, 0.0), ...)` → `Rotator(*rot)` (`:72`) feeds **roll=-28, pitch=+38** | a test-world sun at pitch +38 shines from below the horizon; pitch=-28/yaw=38 is the only sane sun. **Test-world script only, never shipped — low severity**, but any `w8` cloth shot is lit from underneath | keywords: `roll=0.0, pitch=-28.0, yaw=38.0` |

Severity: #1/#2 mis-aim every factory ceiling task spot at the ceiling instead of the
machines (symmetric cone hides the roll half; the 80° pitch error does not). #3 is
diagnostic-world only.

## 2. BENIGN — noted, no fix required

- `w9_cloth_shot.py:81`: `Rotator(-35, 200, 0)` positional on a **PointLight** spawn.
  Omni light: rotation has no visible effect. Leave alone.

## 3. CLEAN — verified, no action

- **Tower files** (`art_pass_tower.py:990/:1023`, `art_pass_tower_v2.py:1353`, ` Rotator(*r["rot"])`):
  tuples are `(roll,pitch,yaw)`-ordered **by use** — floor clutter carries yaw-only
  values (`(0,0,24)`, `(0,0,-12)`…), opposite-wall sconces mirror with yaw flips
  (`(90,0,0)` vs `(90,0,180)`), and the `SM_industrial_wall_lamp` sconce at
  `art_pass_tower.py:482-483 rot=(90,0,0)` is roll-90 under the true order, matching the
  plan's own axis analysis. Splat is correct. (The tower-vs-park wall-lamp axis question
  is about MESH axes, not this bug; the one-lamp probe in the lamp plan settles it.)
- **`build_home_umap.py:253`, `build_tower_umap.py:165`**:
  `Rotator(float(roll), float(pitch), float(-float(yaw)))` — positional but in true
  `(roll,pitch,yaw)` order (yaw negated deliberately). Correct.
- **All keyword sites** (park v2 `:1716`, `probe_actor_slots.py:847`, `render_gate_*.py`,
  `verify_loop.py:1023/:1914`, `w16/w20_cs03_sweep.py`, `w9_cloth_shot.py:50`,
  `cap_probe2.py`, `probe_capture.py`, `eyes_gate_retry*.py`, v1 park `:1007`/`:1514-1515`,
  `ingest_gap_props.py:1245` which EMITS keyword text): correct by construction.
- **All-zero positionals** (`Rotator(0,0,0)`, `Rotator()`): identity under any order.
- **Comment-only mentions** (`w17_job1_apply.py:5`, `w18_lamp_arith.py:9`,
  `w18_umap_bytes.py:4`): prose about the bug, not calls.

## 4. Scale-100 — script side clean; MAP side dirty (engine-lane job, not this lane)

- Park Family A (metre meshes at actor scale 100) is **by design** (AGENTS.md §2.2).
  `art_pass_park_v2.py` documents both families (`:28-66`), aborts on family
  violations, and routes every placement through one keyword-Rotator + explicit-scale
  call (`:1716`, `:1758`). v1 `art_pass_park.py` trunk-scale defect was **fixed 2026-10-08
  in the script** (trunk falls through to `EXPLICIT_SCALE 1.2`; 30510.2 → 366.1 cm measured).
- **Still dirty in the MAP:** the 4 `AAA_DeadTrunk_01..04` actors (~30 km AABBs, v1-placed
  pre-fix under the old `AAA_DeadTrunk_*` label scheme; v2 would label them `AAA_Dead_*`).
  Proposed engine-lane map fix: set scale 1.2 + audit rotation (they also carry
  Rotator-bugged rots). No script change needed or proposed.

## 5. What the next lane does with this

- Apply fixes #1–#3 (three one-line keyword edits, three files) — trivial, keep together.
- Fold the trunk map repair into the lamp engine lane (same level, same session pattern).
- Do NOT "fix" tower/home/umap splats: verified correct above; touching them swaps a
  working convention for a broken one.
