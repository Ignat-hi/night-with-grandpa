# w19 rotator-residue — static re-sweep of positional `unreal.Rotator(` sites

Lane: `rotator-residue`. Date: 2026-12-09; follow-up 2026-12-10. Host: Windows 11, Git Bash,
Python 3.13.
Scope: READ-ONLY except `_staging/build/w8_cloth_spawn.py`, `_staging/w6_home_fix.py`,
`_staging/build/ingest_gap_props.py`, `_staging/build/w9_cloth_shot.py` (added by the 2026-12-10
team-lead follow-up), and this receipt. No editor, no UBT, no MCP, no build, no commit.

Ground truth used, not re-derived: UE Python `unreal.Rotator(...)` binds positional arguments in
`(roll, pitch, yaw)` order even though the reflected UPROPERTY order is `Pitch, Yaw, Roll`;
keyword form is always safe. Known bug class: a positional call authored as `(pitch, yaw, roll)`.

## 0. What was measured this session

| Check | Command shape | Result |
|---|---|---|
| Positional/keyword sweep | `rg 'Rotator\('` over `E:\GNight` (`*.py`, gitignore rules), plus an explicit `--no-ignore` run over `.tools` | **228 occurrences across 153 files**, all under `_staging/`; `.tools` = 0 (see §6) |
| Space-separated form | `rg 'Rotator\s+\('` | 4 hits, **all comments/docstrings**, no calls (`art_pass_park_v2.py:1710`, `w18_lamp_arith.py:9`, `factory_rotator_probe.py:42`, `park_census.py:89`) |
| `.tools` instrument proof | `rg --no-ignore --hidden -g '*.py' -g '!**/venv/**' -g '!**/venv_chatter/**' -g '!**/.venv/**' 'Rotator\(' .tools` + positive control `'def '` | 0 Rotator hits; control found `def` in `.tools/blend-ai/addon/{dispatcher,auth,render_guard,server,__init__}.py`. ⚠ The default tool zero was **vacuous**: `.gitignore:42` is `.tools/`, so ripgrep skips the whole tree unless `--no-ignore` is passed |
| Python syntax after edits | `python -c "ast.parse(...)"` | `AST OK` on both edited files; changed lines are `w8_cloth_spawn.py:71` (comment) and `:74` (keyword call), and `w9_cloth_shot.py:82-84` (comments + keyword call) |
| C++ side (reported, not owned) | `rg 'FRotator\s*\(' Source/GrandpaNight` | 10 hits; every gameplay one is `FRotator(0.0f, Yaw, 0.0f)` — native C++ order `(Pitch, Yaw, Roll)`, i.e. yaw in the right slot. No C++ rotator-order defect found. `Tests/GNPhysicsAssetLibraryTests.cpp:218,245` use `FRotator(5.0, 0.0, 0.0)` = pitch 5, a body-rotation fixture. |

## 1. The four named residual sites (§8.1–§8.3, §8.5)

### §8.1 `_staging/build/w8_cloth_spawn.py:72` — `Rotator(*rot)` — RESOLVED, safe after 2026-10-16; hardened now

The tuple origin is the function's own `rot` parameter, called twice:

```
:93   add_light(unreal.DirectionalLight, [...],
:94             (SPOT[0] - 600.0, SPOT[1] - 900.0, SPOT[2] + 1400.0),
:95             # (roll,pitch,yaw): test sun 28 deg down, turned 38 deg. Was
:96             # (-28,38,0) positional = roll-28/pitch+38 (sun from below).
:97             # Sweep 2026-10-16. Test-world only, never shipped.
:98             (0.0, -28.0, 38.0), 8.0)
...
:101  add_light(unreal.PointLight, [...],
:104            (0.0, 0.0, 0.0), 40000.0, 900.0)
```

Verdict: **provably safe as it stood** — both tuples are authored `(roll, pitch, yaw)`, the only
non-zero one is documented as corrected by the 2026-10-16 sweep, and the other is all zeros.
It was still the positional-splat shape that produced the original bug, so it is now keyword form
(§3). Behaviour is identical for both call sites.

### §8.2 `_staging/w6_home_fix.py:108` — BRIEF CLAIM DOES NOT REPRODUCE; already keyword form

```
:103  # ---- apply. Three explicit calls, each with a full value, then read back.
:104  #      (unreal.Rotator positional order is roll,pitch,yaw, so use keywords.)
:108  t.set_actor_rotation(unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw), False)
```

Verdict: **provably safe.** The file has exactly one `Rotator(` occurrence (count query, 1), and it
is keyword form with each component in its own named slot. The brief's `Rotator(rot0.pitch,
rot0.yaw, rot0.roll)` does not exist on disk at 2026-12-09. No edit made — there is nothing to fix.

### §8.3 `_staging/build/ingest_gap_props.py:1245` — BRIEF CLAIM DOES NOT REPRODUCE; already keyword form

```
1242  say("for r in PLACEMENTS:")
1243  say("    s = r['scale']")
1244  say("    loc = unreal.Vector(r['loc'][0], r['loc'][1], r['loc'][2])")
1245  say("    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])")
```

Verdict: **provably safe.** This is a string emitted into a paste-ready table, and the enclosing
function says so directly: `print_placement_table()` — *"⛔ It is NOT executed here. This script
places nothing."* (`:1211-1215`). The emitted line is keyword form. Whether a human ever pasted it
into an editor is unrecorded and now immaterial: the actual factory placement path is
`art_pass_factory*.py` (§2), whose rotation tuples put every non-zero angle in the yaw slot. No
edit made.

### §8.5 `-yaw` divergence between the Tower and Home level builders — REFUTED; same convention, provably intended

Both builders define the identical function:

```
_staging/build/build_home_umap.py:252-253
def R(roll, pitch, yaw):
    return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))

_staging/build/build_tower_umap.py:163-165
def R(roll, pitch, yaw):
    """Spec-space UE rotator (roll,pitch,yaw) -> UE placement space (yaw negated)."""
    return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))
```

There is **no Tower-vs-Home divergence**. Both encode
`R(roll,pitch,yaw) = Rotator(roll, pitch, -yaw)`, which is the correct conjugation under the
OBJ→UE Y mirror (`_staging/geo/gn_levelgen_contract.py:116-119`: a reflection negates yaw only;
pitch and roll are unchanged). Each file carries its own numeric derivation:

- `build_tower_umap.py:110-111`: spec Moonlight `(0,-58,215)` forward `(-0.434,-0.304,-0.848)`;
  mirrored it must be `(-0.434,+0.304,-0.848)`, which is UE yaw 145 = −215 — `R()` produces it.
- `build_home_umap.py:106-107`: the old rig `R(0,-8,90)` → UE `(0,-8,270)`, forward
  `(0,-0.990,-0.139)` — i.e. yaw negated, as designed.

The positional order in `R()` is also correct: slot 0 = roll, slot 1 = pitch, slot 2 = −yaw. These
are the only two non-zero positional `Rotator(...)` calls in the sweep that are not a splat
(§4). No editor check is needed for the builders; the convention is settled statically.

## 2. Splat / table sites, resolved

| Site | Construction | Verdict |
|---|---|---|
| `art_pass_factory.py:1152,1156` | `_spawn(..., loc, rot, ...)` → `Rotator(*rot)`; every `plans.append` tuple in the file is `(0.0, 0.0, <yaw>)` or `(0.0, 0.0, 0.0)` (lines 1200-1321) | **Safe** — roll and pitch are literally 0.0 at every call, so slot order cannot change the result |
| `art_pass_factory_v2.py:1397,1402` | same helper; plans built at `:1476` as `(0.0, 0.0, yaw)` | **Safe** — explicit zero roll/pitch |
| `art_pass_tower.py:990,1023` | `Rotator(*r["rot"])`, table at `:426-483` | **Safe** — a full-file scan for a non-zero slot-0 (`rot=\(\s*-?[1-9]`) returns **0 hits**; wall-turns sit in slot 1 as pitch ±90 and Z-turns in slot 2, which is the convention `art_pass_tower_v2.py:525-537` proves at runtime. Note: v1's header at `:424` says only "yaw in degrees", which is imprecise prose (slot 1 is pitch), not a wrong value |
| `art_pass_tower_v2.py:1358` | `Rotator(*r["rot"])`, header `:525-537` | **Safe** — header states the true `(roll,pitch,yaw)` order and that slot 1 is the wall-turn pitch; values (`:538-568`) obey it |
| `w33_reimport_probe32.py:192-193` | `unreal.Rotator(pitch=v["r"][1], yaw=v["r"][2], roll=v["r"][0])` | **Safe** — keyword form with an explicit `(roll,pitch,yaw)` tuple remap |
| `w8_cloth_spawn.py:72` | `Rotator(*rot)` | **Safe, now keyword** (§3) |

## 3. The named scripts — before/after

### 3.1 `_staging/build/w8_cloth_spawn.py` — EDITED

Before (`:69-72`):

```python
    def add_light(cls, comp_classes, loc, rot, intensity, radius=None):
        try:
            a = unreal.EditorLevelLibrary.spawn_actor_from_class(
                cls, unreal.Vector(*loc), unreal.Rotator(*rot))
```

After:

```python
    def add_light(cls, comp_classes, loc, rot, intensity, radius=None):
        try:
            # Rotator args are (roll,pitch,yaw) positionally; keyword form is the safe idiom (w19 rotator-residue)
            a = unreal.EditorLevelLibrary.spawn_actor_from_class(
                cls, unreal.Vector(*loc),
                unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
```

Slot assignment: `rot[0] → roll`, `rot[1] → pitch`, `rot[2] → yaw` — the same geometric slots the
values already occupied. Behaviour identical for both callers (`(0.0,-28.0,38.0)` and
`(0.0,0.0,0.0)`). This is hardening, not a behaviour fix: the tuple had been reordered to the
true order on 2026-10-16.

### 3.2 `_staging/w6_home_fix.py` — NOT EDITED (already keyword form)

Before = after = `:108` `unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw)`.
Nothing to change; an edit here would be churn on an already-correct line.

### 3.3 `_staging/build/ingest_gap_props.py` — NOT EDITED (already keyword form)

Before = after = `:1245` `unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])` inside the
paste-ready `say()` block. Nothing to change.

### 3.4 `_staging/build/w9_cloth_shot.py:81` — EDITED (2026-12-10 follow-up)

Before (`:80-81`):

```python
    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PointLight, unreal.Vector(-2450.0, 1560.0, 280.0), unreal.Rotator(-35, 200, 0))
```

After (`:81-84`):

```python
    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PointLight, unreal.Vector(-2450.0, 1560.0, 280.0),
        # Rotator args are (roll,pitch,yaw) positionally; keyword form is the safe idiom (w19 rotator-residue)
        # INTENT INFERRED: pitch=-35/yaw=200, roll=0, not the positional roll=-35/pitch=200; a PointLight's rotation changes nothing visible, so this is a call-shape fix, not a lighting change.
        unreal.Rotator(roll=0.0, pitch=-35.0, yaw=200.0))
```

Slot assignment: `0.0 → roll`, `-35.0 → pitch`, `200.0 → yaw`. The old call bound `-35` to roll and
`200` to pitch, so this is a **deliberate behaviour change**, not a no-op rewrite: the intent is
inferred from the sibling rig (`w8_cloth_spawn.py:95-98`), which records this same `(pitch, yaw, 0)`
tuple family being reordered after the 2026-10-16 sweep. `ast.parse` = AST OK. The actor is a
`PointLight` with no IES profile, so the visible result is unchanged either way.

## 4. Non-zero positional calls — evaluated

| Site | Expression | Verdict |
|---|---|---|
| `build_home_umap.py:253` | `unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))` | **Correct order** — `(roll, pitch, yaw)`; the negation is the documented mirror, not a slot swap |
| `build_tower_umap.py:165` | identical | **Correct order** — same, with the forward-vector check at `:110-111` |
| `_staging/build/w9_cloth_shot.py:81` | `... unreal.Rotator(-35, 200, 0)` → `... unreal.Rotator(roll=0.0, pitch=-35.0, yaw=200.0)` | **BUGGED SHAPE — FIXED 2026-12-10 (team-lead follow-up, §3.4).** The old call bound `roll=-35, pitch=200, yaw=0`; the sibling rig `w8_cloth_spawn.py:95-98` records this tuple family being reordered from `(-28,38,0)` to `(0,-28,38)`, so intent is inferred as `roll=0, pitch=-35, yaw=200`. **Consequence today: none** — the actor is a `PointLight`, whose rotation does not change point-light illumination (no IES profile is set), and this is a test-world rig only |
| `gnq/quarantine/cmd_007.py:5` | `unreal.Rotator(1.0, 2.0, 3.0)` | **Deliberate** — the order-proof probe; lines `:6`/`:11` print which component each positional landed in |

## 5. Full sweep inventory (228 occurrences / 153 files)

Every occurrence is accounted for below. Files are shown with all their `Rotator(` line numbers;
a file that appears in two groups has two different call forms on different lines.

### 5.A All-zero positional literal or zero-arg `Rotator()` — safe by construction (every slot is zero)

`_staging/blender/apply_physics_table_ue.py:81` · `_staging/blender/physics_table_gen.py:432`
(generated code string, zero) · `_staging/build/add_cloth_bodies.py:194` ·
`_staging/build/build_home_umap.py:505,522` · `_staging/build/build_tower_umap.py:416,526,541,547,561,568,572` ·
`_staging/build/factory_verify.py:356,359` · `_staging/build/fix_navmesh.py:2446` ·
`_staging/build/levelL_fix.py:278` · `_staging/build/levelL_home.py:166` ·
`_staging/build/levelL_place_and_save.py:274` · `_staging/build/probe_actor_slots.py:973,976,1203` ·
`_staging/build/rebuild_physics.py:584` · `_staging/build/verify_loop.py:2736` ·
`_staging/build/w16_spawn_cams.py:9` · `_staging/build/w20_cs03_sweep.py:613` ·
`_staging/build/w21_cs03_sweep_probe.py:618` · `_staging/build/w8_cloth_bind.py:161,165` ·
`_staging/build/w8_cloth_spawn.py:49,56` · `_staging/build/w9_cloth_shot.py:70,75` ·
`_staging/build/eyes_face_truth_f1.py:876` · `_staging/build/eyes_face_truth_g2.py:535,690,752` ·
`_staging/build/eyes_flicker_gate_e4.py:1384` · `_staging/build/eyes_flicker_gate_e4_pie.py:684` ·
`_staging/build/eyes_flicker_gate_e5.py:1382` · `_staging/build/eyes_rect_series_h1.py:337,367` ·
`_staging/build/face_azimuth_measure.py:361,743` · `_staging/build/face_yaw_capture.py:233,404` ·
`_staging/build/face_yaw_pie_capture.py:416` · `_staging/home_actors.py:157,206` ·
`_staging/homecol_apply.py:375` · `_staging/homecol_close.py:200` · `_staging/homecol_final.py:318` ·
`_staging/homecol_final2.py:330` · `_staging/homecol_final3.py:330` · `_staging/homecol_final4.py:363` ·
`_staging/homecol_fix.py:512` · `_staging/homecol_fix5.py:104,301` · `_staging/homecol_probe3.py:201` ·
`_staging/homecol_truth.py:78` · `_staging/w100_probe.py:200,204,263` ·
`_staging/w254_closeups2.py:138,141,190` · `_staging/w94_cmp.py:149` · `_staging/w94_drop.py:58` ·
`_staging/w94_drop2.py:49` · `_staging/w94_drop3.py:56` · `_staging/w94_drop4.py:50` ·
`_staging/w94_drop5.py:50` · `_staging/w94_vis.py:86`

### 5.B Keyword form — safe by construction

`_staging/build/art_pass_park.py:1017,1524` · `_staging/build/art_pass_park_v2.py:1716` ·
`_staging/build/cleanup_orphan_audio_volumes.py:1291` · `_staging/build/probe_actor_slots.py:847` ·
`_staging/build/render_gate_capture.py:652,657` · `_staging/build/render_gate_diag.py:384` ·
`_staging/build/render_gate_final.py:475` · `_staging/build/verify_loop.py:1023,1914` ·
`_staging/build/w16_cs03_sweep.py:583` · `_staging/build/w20_cs03_sweep.py:589` ·
`_staging/build/w21_cs03_sweep_probe.py:594` · `_staging/build/w33_factory_spots.py:54` ·
`_staging/build/w33_reimport_probe32.py:192-193` · `_staging/w6_home_fix.py:108` ·
`_staging/build/w9_cloth_shot.py:50` · `_staging/w100_probe.py:250` · `_staging/w101_cam.py:209` ·
`_staging/w102_cam.py:234` · `_staging/w103_scale.py:169` · `_staging/w104_turn.py:172` ·
`_staging/w105_iso.py:147` · `_staging/w106_bind.py:129` · `_staging/w108_cloaktest.py:184` ·
`_staging/w110_probe.py:198` · `_staging/w112_capture.py:110` · `_staging/w117_capture.py:110` ·
`_staging/w118_iso.py:100` · `_staging/w119_turn.py:103,196` · `_staging/w11_cam_vantage.py:92`
(`pitch=pi` where `pi` is the local pitch returned by `yaw_pitch_to`, not a positional slot) ·
`_staging/w121_closeup.py:105,202` · `_staging/w145_ab.py:115,168` · `_staging/w148_shadow.py:88,145,216` ·
`_staging/w149_clean.py:81,138` · `_staging/w155_diag.py:95,170` · `_staging/w167_diag.py:110,183` ·
`_staging/w188_walk.py:100,242,276,336` · `_staging/w190_walk.py:100` · `_staging/w192_walk.py:98` ·
`_staging/w193_walk.py:98` · `_staging/w194_walk.py:128` · `_staging/w196_navbuild.py:139` ·
`_staging/w197_walkcam.py:166,239,321,348` · `_staging/w198_walk.py:171` · `_staging/w199_clothab.py:112` ·
`_staging/w202_sections.py:66` · `_staging/w203_clothlevers.py:115` · `_staging/w205_geomscale.py:107` ·
`_staging/w210_render.py:96` · `_staging/w211_physics.py:103` · `_staging/w213_render.py:87` ·
`_staging/w215_span.py:121` · `_staging/w217_series.py:99` · `_staging/w218_baseline.py:72` ·
`_staging/w219_cam.py:99` · `_staging/w228_cape.py:125` · `_staging/w245_ab.py:200` ·
`_staging/w247_freeze.py:215` · `_staging/w253_closeups.py:145,219` · `_staging/w254_closeups2.py:232,359` ·
`_staging/w255_editor_shots.py:208` · `_staging/w260_cloth_mat.py:107` · `_staging/w261_cloth_mat2.py:109` ·
`_staging/w262_cloth_ablate.py:115` · `_staging/w264_cloth_views.py:130` · `_staging/w266_cloak_ab.py:234` ·
`_staging/w269_cape_ab.py:254,397` · `_staging/w270_cape_ab.py:260` · `_staging/w271_cape_sep.py:237` ·
`_staging/w272_maxdistance.py:152` · `_staging/w273_solver.py:152` · `_staging/w297_cape.py:125` ·
`_staging/w298_cape.py:125` · `_staging/w74_capture.py:161` · `_staging/w74_fixshot.py:126` ·
`_staging/w74_grandpa_shot.py:145` · `_staging/w74_look2.py:158` · `_staging/w74_look3.py:193` ·
`_staging/w74_view.py:71` · `_staging/w76_park_fix.py:330,359` · `_staging/w77_gate_court.py:153` ·
`_staging/w77_gate_court2.py:140` · `_staging/w94_cmp.py:140` · `_staging/w94_diag.py:154` ·
`_staging/w94_drop.py:46` · `_staging/w94_drop2.py:42` · `_staging/w94_drop3.py:48` ·
`_staging/w94_drop4.py:42` · `_staging/w94_drop5.py:43` · `_staging/w94_eyes.py:143` ·
`_staging/w95_cloak_pie.py:182` · `_staging/w97_mesh_ab.py:159` · `_staging/w98_shots.py:123` ·
`_staging/w99_live.py:147` · `_staging/w99_paint.py:210` · `_staging/w99_paint2.py:210` ·
`_staging/w99_shots.py:202` · `_staging/gnq/quarantine/cmd_004.py:92` ·
`_staging/gnq/quarantine/cmd_007.py:10` · `_staging/gnq/quarantine/cmd_008.py:47` ·
`_staging/gnq/staged/cmd_002.py:62` · `_staging/gnq/staged/cmd_003.py:79` ·
`_staging/gnq/staged/cmd_004.py:92` · `_staging/roadmap/editor/park_census.py:645` ·
`_staging/roadmap/w10a/render_capture.py:654` · `_staging/homecol_shot.py:47` ·
`_staging/homecol_shot2.py:66`

### 5.C Splat / table / explicit-remap sites

`art_pass_factory.py:1152,1156` · `art_pass_factory_v2.py:1397,1402` · `art_pass_tower.py:990,1023` ·
`art_pass_tower_v2.py:1358` · `w8_cloth_spawn.py:72` (edited) · `w33_reimport_probe32.py:192-193`.
Resolutions in §2.

### 5.D Non-zero positional calls

`build_home_umap.py:253` · `build_tower_umap.py:165` · `w9_cloth_shot.py:81` (fixed — §3.4) ·
`gnq/quarantine/cmd_007.py:5`. Evaluations in §4.

### 5.E Not calls (comments, docstrings, shims, string literals)

`_staging/blender/physics_apply_ue_v2_control.py:247` (`class Rotator(object):` shim) ·
`_staging/build/art_pass_tower_v2.py:527,528` (comments) · `_staging/build/eyes_flicker_gate_e5.py:147`
(comment quoting C++ `FRotator(0, 90, 0)`) · `_staging/build/w17_job1_apply.py:5` ·
`_staging/build/w17_show_lamps.py:16` · `_staging/build/w18_umap_bytes.py:4` ·
`_staging/build/w33_factory_spots.py:4` · `_staging/geo/gn_levelgen_contract.py:119` ·
`_staging/gnq/quarantine/cmd_007.py:6,11` (print strings) ·
`_staging/roadmap/editor/factory_rotator_probe.py:130` · `_staging/roadmap/editor/park_census.py:88` ·
`_staging/roadmap/materials/slot_dump.py:65` · `_staging/roadmap/w10a/render_capture.py:620`

## 6. Remaining UNVERIFIED items and the exact editor-lane recipes

1. **`w9_cloth_shot.py:81` intent** — the call is FIXED to `Rotator(roll=0.0, pitch=-35.0,
   yaw=200.0)` (2026-12-10 follow-up, §3.4). The *intent* remains inferred, not measured: the old
   call bound `roll=-35, pitch=200, yaw=0`. To confirm it, run the w9 rig and print
   `light.get_actor_rotation()` — it should now read `roll=0.0, pitch=-35.0, yaw=200.0`.
   Consequence is nil either way: a `PointLight`'s rotation does not affect its illumination
   (no IES profile is set).
2. **Whether L_TowerNight's saved actors predate the tower-table fix** — UNVERIFIED (binary
   `.umap`; not inspected). `art_pass_tower_v2.py:532-534` records that the old table convention
   *"put 13 wall-turned props into roll"*. The current v1/v2 tables have **zero** non-zero slot-0
   values (measured), but an actor saved by an older run would retain roll ±90 in the package.
   Recipe for the editor lane: open `L_TowerNight`, census every `StaticMeshActor` whose label
   starts with `Tower_`, dump `get_actor_rotation()`, and flag any with `abs(roll) > 0.5` and
   `abs(pitch) < 0.5`. If any are found, re-run the current `art_pass_tower_v2.py` placement and
   capture a render; if none, the residue is closed with no change.
3. **Visual facing of the wall-mounted tower props** — deferred to the render gate, not a
   rotator-order question. The table's values are in the correct slots per
   `art_pass_tower_v2.py:525-537`; whether the props *look* right is a camera question. Recipe:
   `get_actor_rotation()` on `Tower_Valve_Z3_a/_b/_c`, `Tower_Sconce_Z2/Z3`, `Tower_Duct_Z2`
   (expect `roll=0`, `pitch=±90`), then one capture from the gallery side.
4. **§8.5** — no longer UNVERIFIED: resolved statically (§1, §8.5). No editor check needed. A
   render of the tower moonlight bearing would be a redundant confirmation.
5. **`ingest_gap_props.py` paste history** — UNVERIFIED and immaterial: the emitted line is
   keyword form, and the function is documented as never executed.

## 7. What this lane did NOT touch

- No `Source/`, no `docs/`, no `Config/`, no `Content/`, no `.umap`/`.uasset`, no editor, no UBT,
  no MCP, no build, no commit/push.
- `_staging/w6_home_fix.py` and `_staging/build/ingest_gap_props.py` were left byte-untouched
  because both already use keyword form (§3.2, §3.3).
- The other 149 files in the sweep were read-only. `w9_cloth_shot.py:81` — the one positional
  defect found outside the original three-file scope — was fixed in the 2026-12-10 follow-up on
  explicit team-lead instruction (§3.4), so two code files were edited in total
  (`w8_cloth_spawn.py`, `w9_cloth_shot.py`), plus this receipt.
- C++ `FRotator(...)` construction was only inspected for a rotator-order issue and reported
  (§0); no C++ file was modified.
