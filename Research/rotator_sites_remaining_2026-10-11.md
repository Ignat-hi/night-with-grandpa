# Rotator argument-order sites — re-measured 2026-10-11 (lane: rotator-sites-remaining)

READ-ONLY lane. No build, no editor, no edits, nothing commited. Every claim is `file:line`
or command output from this session. Counts use `[System.IO.File]::ReadAllLines` + a per-line
`-match` loop with an integer accumulator — **never** `Measure-Object -Line` and **never**
`.Matches.Count` (both under-count here; the latter returns empty `.Matches` on present strings).

---

## 0. Instrument + known-positive control (proven BEFORE any count)

**The bug.** `unreal.Rotator(...)` positional order is **`(Roll, Pitch, Yaw)`**, because
`FRotator` carries `HasNativeMake=KismetMathLibrary.MakeRotator` (`NoExportTypes.h:831`) and
`PyWrapperStruct.cpp:360-363` short-circuits onto the native make *before* the reflected
`UPROPERTY` order `(Pitch, Yaw, Roll)`. Source scripts written assuming Pitch-first land roll.
Transposing to `(pitch,yaw,roll)` is **not** a fix — it trades one real bug for another.
Keywords are the only unambiguous form.

**Control.** The just-fixed `art_pass_park_v2.py:1716` now reads
`unreal.Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])` = **SAFE**. The
pre-fix positional form is still quoted inside two report strings, `w17_job1_apply.py:5` and
`w18_umap_bytes.py:4`: `unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])`. `git show
a2c685c` confirms the flip (`- rot = unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])`
→ `+ rot = unreal.Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])`). Same
file, two states visible to the sweep ⇒ **the sweep sees a swapped site.** ✅

**Command output** (`Get-ChildItem E:\GNight -Recurse -Filter *.py`, exclude `.git`):
```
unreal.Rotator( LINEHITS=87
Rotator( LINEHITS(incl U.Rotator/H.U.Rotator)=108
MakeRotator LINEHITS=4
set_actor_rotation LINEHITS=17
```
The 108 adds the no-arg `U.Rotator()/H.Rotator()` calls (face_yaw / eyes_face_* — SAFE), the
`class Rotator(object)` def in `physics_apply_ue_v2_control.py:247`, and `fix_navmesh.py:2446`
`Rotator(0.0,0.0,0.0)` (bare name, zero → SAFE). The four `MakeRotator` are all comment/doc
lines in the two park files describing the fix — not calls.

Sweep widened beyond the brief's roots (Art/_staging/Source/.tools/root) to include
`Saved\shots\`, because that is where the camera-capture scripts that produced historical
baselines live. That is deliberate and material to §4.

---

## 1. Re-measured totals vs the prior brief

| | prior brief | this lane |
|---|---|---|
| universe | "101 `unreal.Rotator` sites" | **87** `unreal.Rotator(` line-hits (plus 21 bare/U. sites) |
| BUGGED | 27 | **20** genuinely order-sensitive (below) |
| SAFE | 68 | ~61 (all-zero identity, no-arg, keyword, or order-correct positional) |
| fixed this cycle | 0 | **3** (control, `a2c685c`) |
| UNKNOWN | 1 | **1** (`w8_cloth_spawn.py:72`) |

**Why my BUGGED count (20) is lower than 27, and why that is honest not lax:**
1. **−3:** the park trio are fixed (`art_pass_park.py:1007`, `:1514`, `art_pass_park_v2.py:1716`).
2. The prior lane almost certainly counted the **`*rot`/`*r["rot"]` spread class as BUGGED**.
   It is not — see §2. That single reclassification removes the biggest block of false positives.
3. All-zero `Rotator(0,0,0)`, no-arg `Rotator()`, and no-arg `U.Rotator()` are order-irrelevant
   and excluded.
4. Two "sites" are inert report strings (`w17_job1_apply.py:5`, `w18_umap_bytes.py:4`) quoting
   the old bug — text, not a call — and one is a comment (`gn_levelgen_contract.py:119`).
   `ingest_gap_props.py:1245` is a `say(...)` *code-gen* string but emits a real buggy template,
   so it **is** counted.

---

## 2. The `*rot` spread class is ORDER-SAFE (the reclassification that mattered)

`unreal.Rotator(*rot)` / `Rotator(*r["rot"])` is order-correct **iff** the tuple is authored
`(roll, pitch, yaw)`. It is, project-wide: `w17_verify_fresh.py:49,66` serialize
`"rot": [r["roll"], r["pitch"], r["yaw"]]`; `gn_levelgen_contract.py:119` states the convention
`R(roll,pitch,yaw)=unreal.Rotator(roll, pitch, -yaw)`; `build_tower_umap.py:165` and
`build_home_umap.py:253` consume named `(float(roll), float(pitch), float(-float(yaw)))`.
Concrete literals confirm intent: `art_pass_tower.py:435` `Tower_Winch_Z6 rot=(0,0,25)` (yaw in
slot 3); `:438` `Tower_Valve_Z3_a rot=(90,0,0)` (roll 90 stands the wall-mounted handwheel up);
`art_pass_factory.py:1201` `(0.0, 0.0, R+15)` and `art_pass_factory_v2.py:1476`
`(0.0, 0.0, yaw)`.

⇒ **SAFE (order-correct positional):** `art_pass_tower_v2.py:1353`; `art_pass_tower.py:990,1023`;
`art_pass_factory_v2.py:1397,1402`; `art_pass_factory.py:1152,1156`; `build_tower_umap.py:165`;
`build_home_umap.py:253`.
⚠ Separate, **not a Rotator-order bug and UNVERIFIED:** the umap *builders* negate yaw
(`R(0,-58,215)` moon at `build_tower_umap.py:577`, doc `BUILD_TOWER_HOME.md:258`) while the
art-pass spreads do not. That is a **sign-convention** question between two different sources on
possibly different objects; it is out of scope here and I am not calling it damage.

---

## 3. BUGGED list — ranked by risk of damaging SHIPPED content if re-run

Genuinely order-sensitive calls that are still positional and non-zero. Corrected call preserves
the author's evident arg intent (arg1→`pitch=`, arg2→`yaw=`, arg3→`roll=`) and moves to keywords —
**never a transpose.**

### Rank 1 — writes to a saved level (shipped content risk)
| file:line | positional | variable / value | damage if re-run | corrected |
|---|---|---|---|---|
| `_staging\w6_home_fix.py:108` | `Rotator(rot0.pitch, rot0.yaw, rot0.roll)` | live threat actor rot | **HIGH.** Relocates the L_HomeDawn threat and re-writes orientation: `rot0`'s yaw lands in the **pitch** slot (e.g. yaw Y → tips the actor forward Y°), yaw collapses to `rot0.roll`. Log at `:98/:116` prints `rot0.yaw`/`rot1.yaw` and would show the facing drop to 0. If run and the level saved, the Home threat ships mis-facing. | `unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw)` (or just pass `rot0`) |
| `_staging\build\ingest_gap_props.py:1245` | `say(" rot = unreal.Rotator(0.0, r['yaw'], 0.0)")` | code-gen template | **HIGH/conditional.** Emits yaw into the **pitch** slot into a generated PLACEMENTS list that feeds the factory `Rotator(*rot)` → props **tipped**, not turned. Only bites if the emitted script was run. | emit `rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])` |

### Rank 2 — PIE/harness measurement corruption (no shipped asset, breaks research data)
| file:line | positional | variable / value | damage | corrected |
|---|---|---|---|---|
| `_staging\build\verify_loop.py:1023` | `Rotator(0.0, yaw, 0.0)` | `yaw=atan2(dy,dx)` (`_face_towards`) | Faces a pawn but puts yaw in **pitch** → pawn tilts, faces +X. Also fed to `set_control_rotation`/`set_actor_rotation` (`:1029-1030`). Any chase/facing number from this harness is wrong. | `unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)` |
| `_staging\build\verify_loop.py:1914` | `Rotator(-10.0, 20.0*beat_index, 0.0)` | `camera_rotation` of a `GNShot` | Cuts bank (`roll=-10`) and look **up** (`pitch=20*beat`) instead of pitch-down/panned-yaw. | `unreal.Rotator(roll=0.0, pitch=-10.0, yaw=20.0*beat_index)` |

### Rank 3 — capture/camera baselines banked (level not saved ⇒ no shipped-asset damage)
`probe_actor_slots.py:845-847` states its CameraActor "is DESTROYED immediately after and the
level is NEVER saved, so no capture scaffold can end up in shipped content" — that clause covers
this whole rank: the damage is a **banked PNG baseline**, not content. Intent was
(pitch\_look, yaw); they land as roll-bank + pitch-up.

| file:line | positional | intended (pitch,yaw) | corrected |
|---|---|---|---|
| `_staging\build\render_gate_final.py:475` | `Rotator(-58.0, 40.0, 0.0)` | pitch −58, yaw 40 | `Rotator(roll=0.0, pitch=-58.0, yaw=40.0)` |
| `_staging\build\render_gate_capture.py:652` & `:657` | `Rotator(-55.0, 35.0, 0.0)` | pitch −55, yaw 35 | `Rotator(roll=0.0, pitch=-55.0, yaw=35.0)` |
| `_staging\build\render_gate_diag.py:384` | `Rotator(-55.0, 45.0, 0.0)` | pitch −55, yaw 45 | `Rotator(roll=0.0, pitch=-55.0, yaw=45.0)` |
| `_staging\homecol_shot.py:47` | `Rotator(pitch, 0.0, 0.0)` viewport cam | pitch (→roll!) | `Rotator(roll=0.0, pitch=pitch, yaw=0.0)` |
| `_staging\homecol_shot2.py:66` | `Rotator(pitch, 0.0, 0.0)` viewport cam | pitch (→roll!) | `Rotator(roll=0.0, pitch=pitch, yaw=0.0)` |
| `_staging\w11_cam_vantage.py:92` | `Rotator(pi, y, 0.0)`; `y,pi=yaw_pitch_to(...)` | pitch=pi, yaw=y | `Rotator(roll=0.0, pitch=pi, yaw=y)` |
| `_staging\build\w9_cloth_shot.py:50` | `Rotator(pitch, yaw, 0.0)` viewport cam | pitch, yaw | `Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |
| `_staging\build\probe_actor_slots.py:847` | `Rotator(pitch, yaw, 0.0)` CameraActor | pitch, yaw (nonzero off-axis slots) | `Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |
| `Saved\shots\probe_capture.py:93` & `:123` | `Rotator(-20.0, 45.0, 0.0)` CameraActor/SceneCapture2D | pitch −20, yaw 45 | `Rotator(roll=0.0, pitch=-20.0, yaw=45.0)` |
| `Saved\shots\cap_probe2.py:79,89,94` | `Rotator(-4.0, 20.0, 0.0)` viewport + `take_automation_screenshot_at_camera` | pitch −4, yaw 20 | `Rotator(roll=0.0, pitch=-4.0, yaw=20.0)` |
| `Saved\shots\eyes_gate_retry2.py:105` | `Rotator(pitch, yaw, 0.0)` gate cam | pitch, yaw | `Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |
| `Saved\shots\eyes_gate_retry3.py:114` | `Rotator(pitch, yaw, 0.0)` gate cam | pitch, yaw | `Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |

### Positional but NOT counted (benign / not order-sensitive in effect)
- `_staging\build\w9_cloth_shot.py:81` `Rotator(-35, 200, 0)` — a **PointLight**; omnidirectional,
  rotation has no directional effect on emission. Not order-sensitive in damage.

---

## 4. Genuinely order-sensitive count = **20** (not padded)

20 order-sensitive BUGGED sites (2 Rank-1 + 2 Rank-2 + 15 Rank-3 + `ingest_gap_props.py:1245`'s
one codegen template, counted once). **Excluded as SAFE regardless of order:** all
`Rotator(0,0,0)`/`(0.0,0.0,0.0)` literals (homecol_apply/final/final2/final3/final4/fix/fix5/close/probe3,
home_actors, homecol_truth, levelL_*, build_tower/home zeros, add_cloth, rebuild_physics,
physics_table_gen, w8_cloth_*, w16_spawn_cams, w20/w16/w21 cs03 cine spawns); no-arg
`Rotator()` (`factory_verify.py:356,359`); every `U.Rotator()/H.U.Rotator()` in face_yaw_* /
eyes_face_truth_* / eyes_flicker_* (built via operators, not the constructor); the keyword
`cleanup_orphan_audio_volumes.py:1291`, `w16_cs03_sweep.py:583`, `w20_cs03_sweep.py:589`,
`w21_cs03_sweep_probe.py:594`; and the §2 spread class. **UNKNOWN (1):** `w8_cloth_spawn.py:72`
`Rotator(*rot)` — a caller-supplied light rig tuple whose values I did not read (ephemeral run,
so baseline risk at most).

---

## 5. Historical PNG baselines BANKED by the pre-fix cameras

`art_pass_park.py:1007` before `a2c685c` was `unreal.Rotator(-60.0 - pitch, yaw, 0.0)`: the −60
look-down and the walk `yaw` both landed in **roll**, banking/pitching every frame. It writes
`dst = os.path.join(SHOTS, "park_aaa_%s.png" % label)` (`art_pass_park.py:1054`), raw frames
`parkaaa_<label>_f<N>.png` in the engine ScreenShotDir, for the six CAPTURES at
`art_pass_park.py:911-918`:

**Unusable as a framing baseline (banked by `:1007`):**
- `park_aaa_wide_corner.png` (was yaw 36 → pitched ~36°)
- `park_aaa_eye_gate_in.png` (yaw 90 → pitched ~90°, i.e. looking at the sky)
- `park_aaa_eye_north_in.png` (yaw 270)
- `park_aaa_eye_sw_trees.png` (yaw 37)
- `park_aaa_high_south.png` (yaw 90)
- `park_aaa_eye_lamp.png` (yaw 200)

These were the **"eyes after every iteration"** park sign-off renders — the highest-value banked
set. The other scripts in §4 Rank 3 banked the same way, so treat as unusable baselines:
`cap_probe_shot.png` (factory, `cap_probe2.py:84`); `probe_a_2arg.png`/`probe_b_5arg.png` +
SceneCapture2D RT (probe_capture); the per-slot camera shots and the `w11_cam_vantage`,
`w9_cloth_shot`, `render_gate_capture/final/diag`, `eyes_gate_retry2/3` frames. The
`homecol_shot*` shots are also banked, but that decision was settled by a **nav/ray measurement**
(418/441 on-mesh), not by the PNG, so no false visual verdict rides on them — noted for accuracy.

⚠ Per §"no stable anchor": these outputs live under gitignored `Saved/` and the engine's rotating
ScreenShotDir; exact on-disk existence at write-time is **UNVERIFIED**. The claim is about the
*pipeline* that produced them, which is fixed in git.

---

## 6. Truthiness-guard-defeats-EXPLICIT_SCALE class

The defect shape: `dict.get("scale", fallback)` uses `fallback` only when the **key is absent**;
a present-but-falsy value (or a pre-seeded truthy default) defeats an explicit override. Sites:

| file:line | code | note |
|---|---|---|
| `art_pass_park.py:1549-1551` | `s = float(entry.get("scale", rec.get("scale", 100.0)))` then `if not entry.get("scale"): s = float(rec.get("scale", 100.0))` | self-contradictory two-arm scale guard — **the live defect** |
| `art_pass_park.py:1474-1475` | `if dest_name in EXPLICIT_SCALE: rec["scale"] = EXPLICIT_SCALE[dest]` | the override source |
| `art_pass_park.py:849-852` | comment | documents that `entry.get("scale", rec["scale"])` with `rec["scale"]` already 100.0 made `EXPLICIT_SCALE["PH_dead_tree_trunk"]=1.2` dead code |
| `art_pass_park_v2.py:91-93` | same `get("scale", …)` + `if not entry.get("scale")` guard | carried into v2; `:106`/`:330`/`:1117` comment the fix |
| `ingest_gap_props.py:1369` | `sc = r.get("scale")` | "has scale?" via truthiness — 0.0 conflated with missing |
| `ingest_gap_props.py:1425` | `[r["scale"] for r in lamp_rows if r.get("scale")]` | drops a 0.0-scale row (benign-ish; 0 scale is degenerate) |
| `ingest_gap_props.py:1531` | `("?") if … else` on `r.get("scale")` | 0.0 reads as "?" unknown |

**Not the defect (contrast, proven):** `.get(key, default)` where the default fires only on an
absent key and no explicit override is being defeated — `foliage/render_foliage.py:77`,
`foliage/build_park_plan.py:572,587,593,604,639`, `author_foliage_material.py:1386`.
**The correct anti-truthiness idiom, cited as the model:** `run_cutscenes.py:446,450`
`entry.get("event_keys", -1)` / `entry.get("camera_keys", -1)` — a `-1` sentinel so a legitimate
`0` is never mistaken for "missing". `w20_trunk_apply.py:177` `.get("scale")` returns 0.0
unchanged (present key) — low risk.

---

## 7. Census dispute — **292 is right; 333 double-counts**

Primary sources (read this session):
- `Research\park_lamp_mount_plan_2026-10-07.md:14`: `"334 records" → **292 unique actor records**
  (289 mesh + 2 PlayerStart + 1 TargetPoint). "The list entries sum to **333**, because walls(17)
  gates(1) fences(6) ground(17) are subsets of meshes. 334 is not reproducible."`
- `Research\rotator_scale_bug_sweep_2026-10-07.md:355`: "292 unique actor records — **CONFIRMED**".
- `_staging\build\w17_census_parse.py:82`: instrument gate `"289 records": out["records"] == 289`.

**Resolution:** **292 unique actor records** is the correct actor-level count (289 mesh actors +
2 PlayerStart + 1 TargetPoint). **333** is the arithmetic sum of the census's *overlapping list
lengths* (`meshes` + `walls` + `gates` + `fences` + `ground` + …), where walls/gates/fences/ground
are **subsets of meshes** and therefore counted twice — a naive `sum(len(list))`, not a unique
count. Also in play: **259** distinct mesh *labels*, **314** live actors. The two lanes disagree
because one unique-dedupes (292) and the other sums groups with membership overlap (333).

---

## 8. UNVERIFIED / open
1. `w8_cloth_spawn.py:72` `Rotator(*rot)` — caller-supplied light-rig tuple not read (UNKNOWN).
2. Whether `w6_home_fix.py` was actually run and L_HomeDawn saved with the bad rotation — the
   shipped-map damage in §3 Rank-1 is **conditional** until a level read confirms it.
3. Whether the `ingest_gap_props.py:1245` template was ever emitted *and* executed — the factory
   tip risk is conditional on that.
4. Existence of each named PNG at write-time (rotating `Saved/`+ScreenShotDir).
5. The Tower/Home builder `-yaw` sign divergence vs the art-pass spreads (§2) — flagged, not
   proven a bug; needs the two sources compared on the same object before any claim.

### Ownership / status
No lane currently owns `_staging\build\art_pass_factory*.py`, `art_pass_tower*.py`, the
`Saved\shots\*` probes, `_staging\homecol_shot*.py`, `_staging\w6_home_fix.py`,
`_staging\w11_cam_vantage.py`, `_staging\build\w9_cloth_shot.py`,
`_staging\build\render_gate_*.py`, `_staging\build\verify_loop.py`, or
`_staging\build\ingest_gap_props.py` — the 20 BUGGED sites are the ranked fix list for whoever
takes that lane. All are one-token-per-line keyword rewrites; none require a transpose.
