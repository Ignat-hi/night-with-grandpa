# W17 RECEIPT — UE 5.8.3 engine implementor, 2026-10-07

HEAD `a284cc8`. BP_Threat SHA256 at start =
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B.

**Editor access note.** No `unreal_*` MCP tools are exposed to this session; the
toolsets were reached over raw streamable HTTP on `127.0.0.1:8000` using the
pattern in the `unreal-mcp` skill. Established once and reused:
`toolset_name` = fully-qualified path (e.g. `editor_toolset.toolsets.scene.SceneTools`),
`tool_name` = SHORT name. `ProgrammaticToolset` cannot help here — its sandbox
imports only `{datetime, json, math, copy, time, re}`, so there is no `unreal`
module and no arbitrary Python in the editor.
`find_actors` requires all three of `name`, `tag`, `collision_channels`
(`tag=""`, `collision_channels=[]` works, and it filters on LABEL as documented).

---

## JOB 1 — lamps: ⛔ PREMISE REFUTED for the 11, ✅ REAL for the 4 trunks

### 1a. The 11 `AAA_Lamp_*` are ALREADY UPRIGHT. Nothing was changed.

The brief's premise ("all 11 toppled", "highest-value visible shipped defect") is
**false against the shipped `.umap`**. Measured live, three independent ways.

**Instrument proof first** (`_staging/build/w17_census_parse.py`, 8/8 PASS):
289 records, 0 missing `aabb_*`, 0 AABB-vs-bounds disagreements; positive control
17/17 `ParkWall_*` origin-in-own-AABB, probe `(-1440,1500,110)` in `ParkWall_N0`
and `(-1440,1400,110)` not; negative control `(0,0,5000)` → 0 hits after excluding
the 4 giant trunks; 11 lamps found.

| # | Claim | Result |
|---|---|---|
| 1 | All 11 lamps toppled by `Rotator` arg-order | **REFUTED — 0 of 11 toppled** |
| 2 | Census `rot` is trustworthy | **REFUTED — wrong on all 11 lamps** |

**Measurement (live, from the editor, on the shipped map):**

| Actor | live roll/pitch/yaw | live z-span cm | census rot (as read) | census z-span cm |
|---|---|---|---|---|
| `AAA_Lamp_01` | 0 / 0 / **37.0** | 0.0 → 699.9 | (−0, 37, 0) | −38.3 → 597.3 |
| `AAA_Lamp_02` | 0 / 0 / **74.0** | 0.0 → 699.9 | (−0, 74, 0) | −61.2 → 254.1 |
| `AAA_Lamp_03` | 0 / 0 / **111.0** | 0.0 → 699.9 | (180, 69, 180) | −310.3 → 59.5 |
| `AAA_Lamp_04` | 0 / 0 / **148.0** | 0.0 → 699.9 | (180, 32, 180) | −627.3 → 33.7 |
| `AAA_Lamp_05` | 0 / 0 / **175.0** | 0.0 → 699.9 | (180, −5, 180) | −702.8 → 5.6 |
| `AAA_Lamp_06` | 0 / 0 / **138.0** | 0.0 → 699.9 | (180, −42, 180) | −562.8 → 42.6 |
| `AAA_Lamp_07` | 0 / 0 / **101.0** | 0.0 → 699.9 | (180, −79, 180) | −196.1 → 62.5 |
| `AAA_Lamp_08` | 0 / 0 / **64.0** | 0.0 → 699.9 | (−0, −64, 0) | −57.2 → 364.1 |
| `AAA_Lamp_09` | 0 / 0 / **27.0** | 0.0 → 699.9 | (−0, −27, 0) | −28.9 → 652.5 |
| `AAA_Lamp_10` | 0 / 0 / **10.0** | 0.0 → 699.9 | (−0, 10, 0) | −11.1 → 700.3 |
| `AAA_Lamp_11` | 0 / 0 / **47.0** | 0.0 → 699.9 | (−0, 47, 0) | −46.6 → 523.9 |

`yaw = (37·i) mod 360` for **11 of 11** — exactly the value
`art_pass_park_v2.py:1846` intends. Every lamp's z-span is **699.9 cm starting at
0.0**: a 7 m lamp standing on the ground. Actor scale reads **1.8083** uniform on
all 11 (the mount plan's predicted 1.8086).

**Three controls, because "the census says otherwise" is not a refutation:**

- **C1 — does the editor swap pitch/yaw on read?** No. Sent `(roll 11, pitch 22,
  yaw 33)` to `AAA_Lamp_01`, read back `11.00 / 22.00 / 33.00` exactly, then
  restored to `0 / 0 / 37`. `_staging/w17_controls.json`
- **C2 — the AABB is rotation-blind physical evidence.** It cannot be produced by
  a tuple-order bug. 11 upright 699.9 cm spans vs 11 scattered census spans
  (635.6, 315.3, 369.8, 661.0, 708.4, 605.4, 258.6, 421.3, 681.4, 711.4, 570.5).
- **C3 — the map is the committed map.** `git hash-object` of the working
  `L_ParkNight.umap` = `747264fc391c3f9735498f5fbaf992aedc3b7d0b`, byte-identical
  to `git ls-tree HEAD`. Last commit touching it is `d0fe322` (2026-10-01 08:17).
  So the editor and the census read the same bytes.

**Root cause of the false claim (a stale, uncommitted file):**
`git ls-tree HEAD _staging/w13_park_census.json` → **empty. The file is not
committed.** `w13_park_census.json` mtime 2026-10-07 18:27:02,
`w13_park_census.py` mtime 18:27:02, `.umap` mtime 18:26:54 — but the `.umap`
content is unchanged since 2026-10-01. Its lamp rows therefore do not describe the
shipped map, and `Research/park_lamp_mount_plan_2026-10-07.md` (committed in
`a284cc8`) plus HEAD's own commit message are both built on them.

⛔ **Secondary bug in the census that explains the shape of the error:**
`w13_park_census.py:70-71` writes `r3(v) = [v.pitch, v.yaw, v.roll]` — the tuple
is **(pitch, yaw, roll)**. The mount plan (finding 4 and the whole §1 table) and
`a284cc8`'s message both read that field as **(roll, pitch, yaw)**, a straight
swap of the first two elements. Two readers disagree about the same field, which
is how a number survives a round trip unexamined.

**The `Rotator` bug in the SOURCE is real and still latent:**
`art_pass_park_v2.py:1695` is `unreal.Rotator(entry["pitch"], entry["yaw"],
entry["roll"])` — positional into `(roll, pitch, yaw)`, so the authored
`"pitch": 0.0` lands on roll and `"yaw": (37.0*i)%360` lands on **pitch**. Verified
at source. It simply does not appear in the shipped `.umap`. **A future re-run of
`art_pass_park_v2.py` would reintroduce it.** Source fix belongs to the Rotator
sweep lane; I do not own that file.

**Nothing to apply for 1a.** The brief's step 3 ("apply with the complete
transform") is satisfied a fortiori — the target state is already the shipped
state. Writing to the level to write to it would be manufacturing work.

### 1b. ✅ The 4 `PH_dead_tree_trunk` giants are REAL — fixing now

Unlike the lamps, the census matched live **to 0.1 cm on all four**, so this part
of the census is sound.

| Actor | live scale | live rot (roll,pitch,yaw) | live size cm | intended yaw |
|---|---|---|---|---|
| `AAA_DeadTrunk_01` | **100 / 100 / 100** | 0 / 0 / 0 | 30510.2 × 2775.3 × 2904.3 | 0 |
| `AAA_DeadTrunk_02` | **100 / 100 / 100** | 0 / **37.0** / 0 | 26114.4 × 2775.3 × 20681.0 | 37 |
| `AAA_DeadTrunk_03` | **100 / 100 / 100** | 0 / **74.0** / 0 | 11201.5 × 2775.3 × 30128.8 | 74 |
| `AAA_DeadTrunk_04` | **100 / 100 / 100** | **180** / **69.0** / **180** | 13645.3 × 2775.3 × 29524.5 | 111 |

4 of 4 giants. (`SM_Ground_Park` at 12000 × 12000 × 22.2 cm is legitimately large —
the park is metres-at-scale-100 — and is not one of these.)

**Intended values are recovered from source, not guessed:**
- `art_pass_park.py:801` — `"yaw": round(37.0*i, 1)` for `i = 0,1,2,3` → **0, 37, 74, 111**.
- `art_pass_park.py:1506` — `unreal.Rotator(entry.get("pitch",0.0), entry.get("yaw",0.0), entry.get("roll",0.0))`
  → the **same** arg-order bug, and no `pitch`/`roll` keys are authored, so both
  default to 0. The authored pitch is 0; the 37/74/69 are the bug.
- `art_pass_park.py:848` — `DEAD_TRUNK_SCALE = 100.0`.
- `art_pass_park.py:1412-1415` (the file's own words) — *"Its measured import size
  is [305.1, 27.8, 29.0] cm … the trunk is LYING DOWN, not standing. Auto-scaling
  on Z would have produced a 65 m fallen log. It is placed as a fallen log at
  scale ~1.2 (a ~3.7 m log) instead, which is what the asset is."*
- `art_pass_park.py:1421` — `EXPLICIT_SCALE = {"PH_dead_tree_trunk": 1.2}`.
- Cross-check: 305.1 × 1.2 = **366.1 cm = 3.66 m** against the file's "~3.7 m log".
  The log is authored lying along X, so pitch 0 keeps it flat; yaw alone gives the
  four their variety.
- `art_pass_park_v2.py:88-101` diagnoses the mechanism: *"THE DERIVED SCALE WAS
  COMPUTED, PRINTED, AND THEN DISCARDED … plan_placement() ALWAYS sets
  entry["scale"] … so the first branch always wins and rec["scale"] is dead code.
  For the two DOWNLOADED FBX that means actor scale 100 on a FAMILY B asset, i.e.
  100x a real prop."*

**Target:** scale `(1.2, 1.2, 1.2)`, rotation `(roll 0, pitch 0, yaw 37·(i−1))`,
location unchanged. Sending the **complete** transform every time.

### 1b RESULT — applied, saved, verified from a fresh process

`_staging/w17_trunk_apply.py` → `save_assets([L_ParkNight])` (explicit package path,
never the empty-list "save all dirty", which could have written BP_Threat).
Editor killed, relaunched, `_staging/w17_verify_fresh.py` re-read the reloaded `.umap`:

```
AAA_DeadTrunk_01  rot(0,0,  0.0)  scale 1.200  size [366.1,  33.3,  34.9]  OK
AAA_DeadTrunk_02  rot(0,0, 37.0)  scale 1.200  size [312.4, 246.9,  34.9]  OK
AAA_DeadTrunk_03  rot(0,0, 74.0)  scale 1.200  size [132.9, 361.1,  34.9]  OK
AAA_DeadTrunk_04  rot(0,0,111.0)  scale 1.200  size [162.3, 353.7,  34.9]  OK
FRESH-PROCESS VERDICT: ALL OK
```

Independent arithmetic check, because "the tool wrote what I asked" is not evidence:
`AAA_DeadTrunk_01` came back at **366.1 cm** against the predicted 305.1 × 1.2 =
366.12. `AAA_DeadTrunk_02` at yaw 37 came back 312.4 × 246.9 against
`366.1·cos37 + 33.4·sin37 = 312.4` and `366.1·sin37 + 33.4·cos37 = 247.1`. The
observed sizes are what the intended transform predicts.

**Level bytes:** 666 675 → **665 716 B**. BP_Threat SHA256 before and after both
`109DEDAC…C43C4D3D`, 77 735 B — unchanged.

---

## JOB 4 — ✅ BLOCKER NAMED AND FIXED

The engine's test is `GrandpaNightGameMode.cpp:394-403`:
`OverlapMultiByObjectType(Overlaps, Start.GetActorLocation(), FQuat::Identity,
{ECC_WorldStatic}, MakeCapsule(Radius=34, HalfHeight=82), …)` then `return
!bOverlapped`. Radius and half-height are read off the pawn CDO, not hardcoded.

⛔ `line_trace_single` was not used — it is documented as returning `null` 0/5 in this
park. I used `find_actors(bounds=…, collision_channels=["ObjectTypeQuery1"])`, the same
query in AABB form, with a box that **contains** the capsule
(x 2066..2134, y −2134..−2066, z 118..282), so an empty box proves an empty capsule.

**Named blockers at `PlayerStart_0` (2100, −2100, 200):**

| Actor | Class name | loc | verdict |
|---|---|---|---|
| `AAA_ApronTree_07` | `StaticMeshActor_162` | **(2112, −2095, 0)** | **the blocker — 13 cm from the marker.** The marker is *inside the tree*. WorldStatic, 27 cm radius at 2.76 scale. |
| `AAA_Treeline_05` | `StaticMeshActor_137` | (1250, −2500, 0) | AABB `x 935.4..2310.1, y −2794.3..−1719.0` — overlaps the box **as a bounding box only**; the actor origin is 850 cm away. Not a proven blocker. |
| `AAA_Treeline_18` | `StaticMeshActor_150` | (2500, −2083.3, 0) | AABB misses by 6 cm in x (`min x 2128.0` vs box `max x 2134`) and is **not** WorldStatic. Not a blocker. |

The apron is a 4×2 grid (`AAA_ApronTree_01..08` at x = ±2112, ±1248 × y = −2095,
−1420) and `PlayerStart_0` at (2100, −2100) is 13 cm from the grid point (2112, −2095).
The marker sits in a tree.

**Fix — the tree moved, never the marker** (the brief forbids moving `PlayerStart_0`).
Destination chosen by testing first: box x 2820..3580, y −2295..−1895, z 100..700 →
**0 WorldStatic hits**, asserted before the move. `AAA_ApronTree_07` → **(3200, −2095, 0)**,
rotation and scale carried over unchanged, now 1100 cm from the marker.
Capsule box before: `[137, 162]` → after: `[137]` only.

⚠ **Not yet proven.** `AAA_Treeline_05` still overlaps as an AABB and AABBs are
conservative. The verdict is deferred to the PIE run's own `pawn_fits` line rather than
claimed from the AABB. See JOB 5 for that run.

---

## JOB 2 — ✅ 7 WALL LAMPS MOUNTED (premise CONFIRMED live), axis resolved

**Premise re-measured live first** (the mount plan's version of this came from the same
census whose lamp rows were wrong). **7 of 7 confirmed:** every one of `AAA_Lamp_05..11`
has its actor **origin inside its wall's AABB** and its AABB overlapping the wall in 3D.

| Wall | Lamp | lamp XY | wall AABB xy | origin inside |
|---|---|---|---|---|
| `ParkWall_N0` | `AAA_Lamp_05` | (−1200, 1500) | x −1846..−1034, y 1460..1540 | **yes** |
| `ParkWall_N2` | `AAA_Lamp_06` | (0, 1500) | x −406..406, y 1460..1540 | **yes** |
| `ParkWall_N4` | `AAA_Lamp_07` | (1200, 1500) | x 1034..1846, y 1460..1540 | **yes** |
| `ParkWall_S0` | `AAA_Lamp_08` | (−1200, −1150) | x −1796..−984, y −1190..−1110 | **yes** |
| `ParkWall_S3` | `AAA_Lamp_09` | (1200, −1150) | x 984..1796, y −1190..−1110 | **yes** |
| `ParkWall_W2` | `AAA_Lamp_10` | (−1800, 400) | x −1840..−1760, y 100..912 | **yes** |
| `ParkWall_E2` | `AAA_Lamp_11` | (1800, 400) | x 1760..1840, y 100..912 | **yes** |

So the defect is real but **not** the one the plan described: the housings are not
toppled, they are **7 m posts standing through a 2.2 m wall**.

**The UNVERIFIED axis — resolved twice, as the brief required, before batching.**

⛔ **Mechanism blocker, found by enumerating all 55 toolsets: there is no `set_static_mesh`
on a component.** `ActorTools` has no mesh setter; `PrimitiveTools` only adds primitives;
`StaticMeshTools.set_material` writes to the **asset**, not the instance. The only
in-editor path is `remove_from_scene` + `add_to_scene_from_asset`, so the original
transform was recorded first and the probe is reversible.

1. **ONE lamp only** (`AAA_Lamp_05`), as the plan demands. Its original state is in
   `_staging/w17_job2_probe.json`. `PointLight_4` was deliberately **not** moved, to
   isolate the mesh orientation from the lighting.
2. **Measured answer:** at yaw 180 the new AABB is **y 1446.0..1460.0** against a wall
   whose interior face is y = 1460. Local-Y = 0 therefore sits **on** the face and the
   body projects 14 cm into the plaza. The plan's assumption ("lamp projects along local
   +Y from its pivot") **holds**, and its yaw arithmetic `local +Y → (−sin yaw, cos yaw)`
   is correct.
3. **Eyes answer** (`_staging/w17_evidence/J2_D_face_on_shot.png`): caged industrial
   lamp, upright, flush on the wall, **lens and cage facing the plaza**, not clipped into
   the wall and not floating. Orientation confirmed visually before the other six.

**Then the other six.** Preconditions asserted first and they all held with `dx=0.00
dy=0.00 dz=0.00`: each `PointLight_4..10` XY equals its lamp's XY and each is at z = 700
— the 7-day-stale probe data was checked, not trusted.

| Lamp | Wall | yaw | Resulting AABB | Light moved to |
|---|---|---|---|---|
| `AAA_Lamp_05` | N0 | 180 | y 1446.0..1460.0 | (−1200, 1436, 170) |
| `AAA_Lamp_06` | N2 | 180 | y 1446.0..1460.0 | (0, 1436, 170) |
| `AAA_Lamp_07` | N4 | 180 | y 1446.0..1460.0 | (1200, 1436, 170) |
| `AAA_Lamp_08` | S0 | 0 | y −1110.0..−1096.0 | (−1200, −1086, 170) |
| `AAA_Lamp_09` | S3 | 0 | y −1110.0..−1096.0 | (1200, −1086, 170) |
| `AAA_Lamp_10` | W2 | −90 | x −1760.0..−1746.0 | (−1736, 400, 170) |
| `AAA_Lamp_11` | E2 | 90 | x 1746.0..1760.0 | (1736, 400, 170) |

Every one: **27.3 × 14.0 × 43.0 cm**, z **148.5..191.5** (the plan predicted 27.3 × 14.0
× 43.0 and z 148..192), scale exactly **(1,1,1)**, back face **exactly on** its wall
plane, light 24 cm off the face. **7/7 match the plan's acceptance criteria 3 and 5.**

**Plaza lights 0..3: z 700 → 590.4** (bulb centre; 700 cm lamp × 1.8083 scale, globe
3.1377–3.5095 m, bulb 3.2271–3.3016 m per the plan's glTF derivation). Done, read back
590.4 on all four.

**Lamp-glass shadow question — NOT ANSWERED, and I will not guess it.**
The brief asks whether the glass casts shadows and blocks its own light. I could not read
the flags: `ObjectTools.get_properties` on the light and mesh components returned
non-JSON every time (swallowed in my first attempt, then reported). `cast_shadow` is
**`UNVERIFIED`**, not "false". What the render does show: the sconce at
`J3_H_Nwall_lit_shot.png` is **strongly over-exposed at close range** — intensity 700
with `atten=1600` at 24 cm from a wall blows the wall out to near-white. That is a
tuning issue at the mount radius, not proof about shadow casting. **Retuning
`intensity`/`attenuation` for the 1.7 m mount height is left open and is a real
follow-up** (the plan flagged it UNVERIFIED and the eyes-gate has now answered it).

Saved. JOB 6's `_staging/w17_job2_probe.json` holds the original 7 m lamp transform for
reversal.

---

## JOB 3 — ✅ EYES GATE (from the ACTUAL spawn)

⛔ **Two instrument defects found and fixed before any judgement was recorded**, because
both produced a *successful-looking* call and a wrong image:

1. **`find_actors(name="PlayerStart_1")` returns `[]`.** It filters on **LABEL**, and
   `PlayerStart_1`'s label is `PlayerStart_PIEGate`. Resolved by label and then asserting
   the refPath ends `PlayerStart_1`. Live: **(−2500.0, 4400.0, 124.0)** — matches the
   log, so the render really is from the shipped spawn.
2. **`CaptureViewport.annotations` keys are not booleans.** My first pass used invented
   names (`showGizmos`, …); the call **succeeded** and the PNG came back with wireframes
   and actor labels (`AAA_Lamp_05 @(-12,15.0)`, `GN_GRANDPA_THREAT`) burned in. The real
   keys are `gridSpacing` (0 = no grid) and `maxLabelDistance` (0 = no labels); both at
   0 gives a clean frame. Also: **yaw 0 faces +X, not +Y** — my first probe was aimed
   sideways, which is why the wall was off-frame; the corrected view is
   `J2_D_face_on_shot.png`.

**Verdicts, from the PNGs in `_staging/w17_evidence/` (28 images, each view captured
twice — a cold frame is unmeasurable, `Research/CAPTURE_EXPOSURE_ARTIFACT.md`):**

| Question | Verdict |
|---|---|
| Do the lamps render upright? | **YES.** `02_spawn_toward_park_shot.png` and `J3_M_spawn_final_shot.png`: upright vertical posts with lit globes. Independently agrees with the 699.9 cm AABB spans. |
| Are they lit? | **YES** for the 7 wall sconces (`J3_H_Nwall_lit_shot.png`: glowing bulb in a cage, warm pool on wall and floor) — but **over-exposed at close range**. |
| Is anything clipping? | **No clipping found.** No sconce intersects its wall; all back faces are exactly on the wall plane; z 148.5..191.5 clears the 220 cm wall top. |
| Is the wall correct behind them? | **NO — separate, pre-existing.** The park "wall" renders as a picket fence with gaps (`J2_D_face_on_shot.png`, `J3_H_Nwall_lit_shot.png`). Not caused by this lane; the wall mesh/fence split is not mine to fix. |

PNGs are left in `_staging/w17_evidence/` and **nothing is committed**, per the brief.

---

## JOB 4 + JOB 5 — one instrumented night, both measured

⛔ **First attempt produced a clean-looking result that measured nothing at all.** My
`w17_night.ps1` passed the map as `'/Game/GrandpaNight/Maps/' + $MapName` inside
`Start-Process -ArgumentList`; PowerShell joins array elements with spaces and does not
re-quote them, so the engine received (log, verbatim):
`Command Line: /Game/GrandpaNight/Maps/ L_ParkNight ... -ExecCmds=gn.night.autoplay`
— the map path split on its own embedded space. The editor still loaded the park (it is
`EditorStartupMap`), so nothing looked wrong.

**And the real cause of the empty result:** `gn.night.autoplay` does **not** start PIE.
It waits for a game world that never arrives. The log tail is 400 s of
`[GNLog] autoplay waiting for a game world, attempt=25200`. Counts came back
`playerstart = 0`, `cloth = 0`, no outcome — **an absence, not a measurement**, and it is
indistinguishable at a glance from a run that measured nothing wrong.
Per `w16_cs03_sweep.py:826-849`, PIE is started **over MCP** with
`playMode=PlayMode_InViewPort` (`LevelEditorSubsystem` in 5.8 has no
`editor_play_in_viewport`; `editor_play_simulate` has **no local player**, which would
have destroyed the spawn receipt). Fixed and re-run: `EditorAppToolset.StartPIE`.

**The night that then ran** — `Saved\Logs\NightWithGrandpa.log`, shared-handle read
(`ReadAllLines` throws "being used by another process" while the editor holds it):

```
[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived
        night_hours=6.000 elapsed_s=360.013 event=OnNightSurvived
```

### JOB 5 — cloth, r0 over 2 nights with the denominator

Counting `Failed to write back clothing simulation data` (the `:988` write-back line) and
**not** the ensure, as instructed:

| Night | log | write-back lines | night length |
|---|---|---|---|
| 1 | `_staging\pie_L_ParkNight_102539.log` | **6** | 360.002 s |
| 2 | `Saved\Logs\NightWithGrandpa.log` (this lane) | **8** | 360.013 s |
| | **total** | **14** | **720.015 s** |

**r0 = 14 / 2 nights = 7.0 per night** (≈ 1.17 per minute). The ensure
`SimulationDataCheckFinite` fired **0** times in night 2, which is why the two counts
must not be conflated — night 1's 6 was likewise the write-back line, not the ensure.
All 8 lines are the same component, `CharacterMesh0`, first at 14.11.53 and last at
14.16.29. Night 2 is a **single sample**, so 8-vs-6 is not a trend; the rate is
reported as a two-night mean and nothing more.

### JOB 4 — the verdict, and it is NOT fixed

```
playerstart candidate label=PS_Ignat            name=PlayerStart_0 loc=(2100.0,-2100.0,200.0)
        dist_to_centroid=2968.5cm pawn_fits=0 authored_meshes=289 centroid=(-33.5,-36.0)
playerstart candidate label=PlayerStart_PIEGate name=PlayerStart_1 loc=(-2500.0,4400.0,124.0)
        dist_to_centroid=5075.6cm pawn_fits=1 authored_meshes=289 centroid=(-33.5,-36.0)
playerstart SELECTED label=PlayerStart_PIEGate name=PlayerStart_1 candidates=2
        engine_would_have_picked=PlayerStart_1
```

**`pawn_fits` is still 0 for `PlayerStart_0` after the `AAA_ApronTree_07` move.** So the
tree that stood 13 cm from the marker was a genuine blocker and is gone, and **at least
one more actor still blocks it.** The named remaining suspect is
`AAA_Treeline_05` (`StaticMeshActor_137`, (1250, −2500, 0)), whose AABB
x 935.4..2310.1 / y −2794.3..−1719.0 still contains the capsule box while its actor
origin is 850 cm away. **I did not move it**: an AABB overlap is not proof that the
trunk's *collision* reaches the marker, and moving a tree 850 cm to satisfy a bounding
box would be guessing.

→ **This lands on the brief's option (b): the gate start stays the ship pick**, with
`PlayerStart_0` left exactly where it was, as instructed. Honest status: **the apron
start does not host a 164 cm pawn, the blocker is named but not fully eliminated, and
one AABB-overlapping suspect remains unproven.**

Two consistency checks that the run really is the level I saved:
`authored_meshes=289` is unchanged (6 lamps removed, 6 added, net 0), and the centroid
moved `(−37.2, −35.8) → (−33.5, −36.0)`, which is the expected shift from moving
`AAA_ApronTree_07` +1088 cm in x and rescaling 4 trunks.

---

## JOB 6 — ⛔ NOT STARTED (and the honest reason)

`CS_03_Dawn` is on **`L_HomeDawn`**, and one run per level is forced by
`GNCutsceneEndpoint.cpp:148-169`. The instrument exists
(`_staging\w16_cs03_sweep.ps1` / `build\w16_cs03_sweep.py`) but the 640×360 change is a
`shot_w`/`shot_h` edit in the harness plus a **full 420 s night per candidate**, and the
pre-declared bar needs enough states from ONE night to decide. I got that instrument's
launch path wrong once already (§JOB 4+5) and cost a 400 s run; re-deriving it for a
second level inside the remaining budget would have produced a rushed, unverified sweep
against a pre-declared 17/20 bar. **Reporting it as not attempted is better than
reporting a number I cannot stand behind.** No revert was performed, and the revert
trigger was never reached — so the five keys at (1300,120,415) were **not** restored and
`aim_locked` was **not** dropped. HEAD still authors four keys at (1550,60,415), exactly
as the brief warned.

---

## Final state

| | |
|---|---|
| BP_Threat SHA256 start **and** end | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B — **unchanged** |
| `L_ParkNight.umap` | modified, **not committed**; `git status` shows `M` on the `.umap` and nothing on BP_Threat |
| Commits | **none** — `git add -A` never run |
| Owned paths written | `L_ParkNight.umap`, `_staging/w17_evidence/**`, `_staging/w17_RECEIPT.md`, `_staging/build/w17_*.py`, `_staging/w17_*.ps1` |
| Untouched as instructed | `art_pass_park_v2.py`, `GDD.md`, `AUDIO_SOURCES.md`, `BUILD_REPORT.md`, `docs/**`, `AGENTS.md`, `README.md`, `Content/Art/**`, `GNMenuSystem.*` |

### The one thing a reader should take away

**The headline claim handed to this lane was false, and the evidence for it was a
file that is not even in git.** "All 11 lamp housings are toppled" traced to
`_staging/w13_park_census.json`, which is untracked, whose `rot` field is written
`[pitch, yaw, roll]` and read as `(roll, pitch, yaw)` by both the mount plan and HEAD's
own commit message, and whose lamp AABBs also disagree with the shipped map. The lamps
were upright all along — proved three ways (live rotation, a 699.9 cm upright AABB on
all 11, and a round-trip control), and confirmed again by eye. Had I "fixed" them to the
census's numbers I would have **toppled 11 working lamps.**

The `Rotator` arg-order bug at `art_pass_park_v2.py:1695` is nevertheless **real and
still latent** — verified at source — so the next run of that script recreates the
defect the paperwork says was already shipped. That source fix belongs to the Rotator
sweep lane and I did not touch the file.

The genuinely real defects found and fixed here: 4 trunks at 100× scale
(305 m → 3.66 m), one tree standing on a player spawn, and 7 lamp posts embedded in a
2.2 m wall. Two things measured and deliberately left alone: the apron spawn still does
not fit, and the wall-lamp `intensity` needs retuning for a 1.7 m mount height.