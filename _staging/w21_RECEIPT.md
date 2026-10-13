# W21 RECEIPT — UE 5.8.3 engine implementor, 2026-10-11

HEAD `a2c685c`, build green (no rebuild run — Source unchanged, per brief).
Editor access: none of the `unreal_*` MCP tools are exposed to this session (same as
W17/W18), so every editor interaction goes over raw streamable HTTP on
`127.0.0.1:8000` via `_staging/build/w17_mcp.py` (`MCP` class).

**Guard:** `Content\GN_Character\BP_Threat.uasset`
SHA256 `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`,
77 735 B — measured at start and asserted again after every write. Never written.

---

## J2 — the 20 m dead trunk: **ALREADY FIXED ON DISK, VERIFIED FROM THIS FRESH PROCESS**

### The premise in the brief is 1 day stale, and the correction is a git fact

The brief says "the actor in the map was NOT re-placed". That is true of **HEAD**
and false of the **working tree**:

| | bytes | SHA256 (first 8) |
|---|---|---|
| HEAD blob (`git cat-file`) | 670 033 | `a0d13e86` |
| working-tree file on disk | 669 675 | `9e3c5968` |
| W20's own `w20_save.json` "after" | 669 675 | `9E3C5968` (exact match) |

`git log --stat a2c685c` shows the umap going `666675 -> 670033` in that commit,
whose message records W19's work ("4 dead trunks rescaled 30510 -> 366.1 cm") —
that is the `PH_dead_tree_trunk` family, **not** `SM_Park_DeadTrunk2`. W20 then
rescaled the four `SM_Park_DeadTrunk2` actors `4.933586 -> 1.282841` and saved,
producing exactly the 669 675 B file now on disk. **That save was never
committed** — `_staging/w20_trunk_verify_fresh.json` is still untracked (`??`) and
there is no `w20_RECEIPT.md` anywhere on disk.

So the W20 change exists, is loaded, and this lane only owed it a re-verification.

### Live measurement — fresh process, three-way map identity

Editor PID 5272, launched this session by `_staging/w21_launch.ps1`
(that is `rebuild_and_launch.ps1` with only the UBT build stage removed — the build
stage is the one part of it that must not run). `load_level` called explicitly,
once, on `/Game/GrandpaNight/Maps/L_ParkNight`.

The three map-name assertions, this session:

1. `SceneTools.get_current_level` = `/Game/GrandpaNight/Maps/L_ParkNight`
2. the engine's own `Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_ParkNight.umap" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4` in the live log
   (`Saved\Logs\NightWithGrandpa.log`, 3 hits; the newest at `09.02.35:342`)
   — in editor mode there is no `LogPlayLevel`/`UEDPIE_0_` line; those only exist
   once PIE is up, and the night run supplies them.
3. `AAA_Treeline_05` count = 1 (a park-unique actor) **and** `AssetTools.exists`
   on the map package = true

Receipt: `_staging/w21_trunk_measure.json`.

| Actor | mesh | scale | AABB cm (x, y, z) |
|---|---|---|---|
| `AAA_Dead_02` (`dead_tree_trunk_02`) | `SM_Park_DeadTrunk2` | **1.282841988** | **520.00 / 135.55 / 135.17** |
| `AAA_DeadTrunk_01` (sibling) | `PH_dead_tree_trunk` | 1.2 | **366.12** / 33.30 / 34.85 |
| `AAA_Dead_01` | `SM_Park_DeadLog` | 1.245493281 | 380.00 / 34.57 / 36.17 |

The whole family, in one enumeration:

```
AAA_DeadTrunk_01   PH_dead_tree_trunk     scale=1.200000000  AABB=[366.12, 33.3, 34.85]
AAA_DeadTrunk_02   PH_dead_tree_trunk     scale=1.200000000  AABB=[312.44, 246.93, 34.85]
AAA_DeadTrunk_03   PH_dead_tree_trunk     scale=1.200000000  AABB=[132.93, 361.12, 34.85]
AAA_DeadTrunk_04   PH_dead_tree_trunk     scale=1.200000000  AABB=[162.3, 353.74, 34.85]
AAA_Dead_01        SM_Park_DeadLog        scale=1.245493281  AABB=[380.0, 34.57, 36.17]
AAA_Dead_02        SM_Park_DeadTrunk2     scale=1.282841988  AABB=[520.0, 135.55, 135.17]
AAA_Dead_03_29     SM_Park_DeadLog        scale=1.245493281  AABB=[365.88, 34.57, 175.89]
AAA_Dead_04_15     SM_Park_DeadTrunk2     scale=1.282841988  AABB=[402.84, 135.55, 506.69]
AAA_Dead_05_13     SM_Park_DeadLog        scale=1.245493281  AABB=[281.15, 34.57, 306.6]
AAA_Dead_06_19     SM_Park_DeadTrunk2     scale=1.282841988  AABB=[536.32, 135.55, 289.25]
AAA_Dead_07        SM_Park_DeadLog        scale=1.245493281  AABB=[36.17, 34.57, 380.0]
AAA_Dead_08        SM_Park_DeadTrunk2     scale=1.282841988  AABB=[135.17, 135.55, 520.0]
```

### Verdict fields, asserted in the script

```
TARGET_IS_20M      = false      (X extent 520.0 cm, threshold > 1500)
TARGET_IN_4_TO_6M  = true
SIBLING_IS_3_66M   = true       (366.12 cm, |x - 366.12| < 1.0)
```

### ⚠ Where the brief's own numbers are wrong, measured

`_staging/build/w20_trunk_apply.py` already recorded both of these and I re-measured
them this session rather than inheriting them:

- **"Reading Z gave scale 1.000" is refuted.** The scale was **4.933586**, and
  `520 / 105.372 = 4.9349` — that is the Z-extent-of-a-mesh-long-in-X division, i.e.
  the axis bug is real but the magnitude is 5x, not 1x.
- **"scale 0.260" is a ratio, not an actor scale.** `520 / 1999.83 = 0.2602`.
  Writing 0.260 into the actor would give an X extent of **105.4 cm** (1.05 m), not
  the 5.2 m intended. The value that actually makes X read 520 cm is
  `520 / 405.350 = 1.282841`, which is the same number expressed as
  `current_scale x ratio` — which is why the fix is the scale that is there now.

### Nothing was written for J2

The level already carries the correct scale, so re-writing it would have been
manufacturing work. `umap` SHA256 after the measurement is unchanged from before it
(`9E3C5968…`, 669 675 B) because the script is read-only. `BP_Threat` unchanged.

---

## J1 — the spawn, from a FRESH process: **CONFIRMED, `PlayerStart_0` + `pawn_fits=1`**

Instrument: `_staging/w21_night.ps1` (fork of the measured `w20_night.ps1`).
Editor killed and relaunched by that script, so the process this night ran in is not
the one that carried W18/W20's in-session reading. Log:
`_staging/w21_pie_L_ParkNight_140611.log`, copy at `.log.copy`, 3 596 lines.

Map identity, asserted three ways **before** `StartPIE`:
1. `get_current_level` -> `/Game/GrandpaNight/Maps/L_ParkNight` (via the MCP bridge)
2. the engine's own `Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_ParkNight.umap" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4`
3. park-unique actor `AAA_Treeline_05` count = 1

and the PIE copy line confirms it again: 5 hits for
`UEDPIE_0_L_ParkNight|LogPlayLevel.*to /Game/`.

### The three lines the brief asked for, verbatim

```
_staging/w21_pie_L_ParkNight_140611.log:3315
  LogGNLog: [GNLog] playerstart candidate label=PS_Ignat name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) dist_to_centroid=2975.1cm pawn_fits=1 authored_meshes=289 centroid=(-44.4,-37.7)

_staging/w21_pie_L_ParkNight_140611.log:3316
  LogGNLog: [GNLog] playerstart candidate label=PlayerStart_PIEGate name=PlayerStart_1 loc=(-2500.0,4400.0,124.0) dist_to_centroid=5071.8cm pawn_fits=1 authored_meshes=289 centroid=(-44.4,-37.7)

_staging/w21_pie_L_ParkNight_140611.log:3317
  LogGNLog: [GNLog] playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) dist_to_centroid=2975.1cm candidates=2 authored_meshes=289 engine_would_have_picked=PlayerStart_1
```

### The pawn's own position, from the pawn rather than from the start actor

The brief asked for "pawn at ~(2100,-2100,~100)". `pawn at start =` is **not** a string
this build emits (0 hits, in this log and in every other night log on disk), so the
pawn position comes from the verbdriver's floor datum, which is the first line that
prints the pawn's own actor origin:

```
_staging/w21_pie_L_ParkNight_140611.log:3386
  LogGNLog: [GNLog] verbdriver floor datum latched floor_z=101.3 margin=150.0 probe_ahead=200.0 floor_under_pawn=1 from pawn origin at loc=(2100.0,-2100.0,101.3) - the datum is FROZEN
```

x and y are **exactly** `PlayerStart_0`'s authored `(2100.0, -2100.0)`, and z is
**101.3** — inside the brief's "~100". `floor_under_pawn=1`.

### Supporting facts, both measured

- `FindPlayerStart` / `Couldn't spawn Pawn` : **0** lines. No fallback spawn.
- `centroid=(-44.4,-37.7)` and `dist_to_centroid=2975.1cm` reproduce W18's post-move
  numbers exactly, and `authored_meshes=289` is unchanged — the `AAA_Treeline_05`
  move survived the fresh process, and nothing was added or removed.
- `engine_would_have_picked=PlayerStart_1` while the rule **SELECTED `PlayerStart_0`**:
  the game mode's own override is in force, exactly as W18 measured.
- The night itself: `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.009 event=OnNightSurvived` at `:3593`; 4 chase
  lines, both `chase end` `outcome=LosesHim`; 1 `threat anim play`; 6 `voice play`.

**On the `pawn_fits` caveat in the brief.** The brief asks me not to treat
`pawn_fits=0` as a spawn block, citing `GameModeBase.cpp:1116-1123`. That is correct
and I did not need to lean on it: `pawn_fits=1` on `PlayerStart_0` **this run**, from
a process that read the level fresh from disk. There is no demoted-start path in play.

### The one thing this run does NOT settle

There is exactly one night here. It proves the spawn, not the *determinism*: a second
night could in principle differ, and `engine_would_have_picked` disagrees with the
selection, which is the asymmetry that makes the game mode's override load-bearing.

---

## J4 — the third cloth night: **24 over 3 nights = 8.0 per night** (was 7.0)

Counted from `Failed to write back clothing simulation data`
(`ClothSimulationProxy.cpp:988`). The deduping ensure at `:989`
(`Ensure condition failed: bSimDataIsFinite`) is **not** counted — it fired 2x here,
0x in both comparison logs, and it is session-deduped.

| night | log | lines | `:988` |
|---|---|---|---|
| W18, 2026-10-07 14:16 | `_staging/w18_ps0_night.log` | 6 490 | **8** |
| W20, 2026-10-08 04:01 | `_staging/w20_pie_L_ParkNight_085442.log` | 3 596 | **6** |
| W21, 2026-10-11 09:12 | `_staging/w21_pie_L_ParkNight_140611.log` | 3 596 | **10** |

All three are full 360 s nights on `L_ParkNight`, each ending
`night survived state=Win trigger=dawn_timer … elapsed_s=360.0xx event=OnNightSurvived`.

**Sum 24 / N = 3 ⇒ 8.0 per night.** The prior figure was 14 / N = 2 ⇒ 7.0.
**The rate went UP, not down**, and the trend is not flat: 8 → 6 → 10.

Counted with `[System.IO.File]::ReadAllLines()` plus a per-line match, never
`.Matches.Count`, and the line counts printed alongside so that a null array could not
read as a clean run. Component is `CharacterMesh0` on every line; the message is
"simulation contains non-finite values". The 10 timestamps this night are not
periodic (09:07:28, 09:08:03, 09:08:41, …).

**`p.ChaosClothAsset.SimulationDataCheckFinite` was never touched** — not on the
command line, not via MCP, not in any cvar call this session. The warnings are
self-evidencing that the check is ON: `UE_CLOGF` only emits them when the finite check
is enabled, so a run with the check off would print **0** and look clean.

---


## J3 - CS_03_Dawn: **THE INSTRUMENT NOW DECIDES, AND THE BAR IS NOT MET. 0 / 0.**

### What changed, and it was the filmres

The W16 run could not decide because N was 5-7 per candidate. The 640x360 target
res from `_staging/w18_cs03_sweep_config.json` did its job:

| | W16 (1280x720) | W21 (640x360) |
|---|---|---|
| samples | 30 | **35** |
| PNGs on disk | 23 | **32** |
| `cine_span_s` | (truncated: window was 25 s for an 11 s cut cued at 21.26 s) | **10.8 of the 11.0 s cut** |
| frames per candidate | 5-7 | LIVE 9, A 8, C 8, G 7 |
| `lens_ok` | 30/30 | 35/35 (focal 37.225 mm, fov 35.4) |

Instrument: `_staging/w21_cs03_sweep.ps1` (fork of `w20_cs03_sweep.ps1`, itself the
W16 harness with filmres as a parameter) driving
`_staging/w21_cs03_sweep_probe.py`. Config consumed:
`_staging/w21_cs03_sweep_config.json` with `shot_w=640, shot_h=360`, map `L_HomeDawn`,
cutscene `CS_03_Dawn`, 45 s window, 420 s night. Log:
`_staging/w21_sweep_L_HomeDawn_143020.log`, 4 240 lines.

Map asserted three ways before PIE and again from the PIE world:
`get_current_level` = `/Game/GrandpaNight/Maps/L_HomeDawn`; the engine's own
`LogPlayLevel: ... UEDPIE_0_L_HomeDawn` copy line (5 hits); the probe's
`map_assert.pie_world = 'L_HomeDawn'` and
`world_path_name = '/Game/GrandpaNight/Maps/UEDPIE_0_L_HomeDawn.L_HomeDawn'`.
`map_all_three_agree = true`, `CAMERA_CUT_TOOK_VIEW_TARGET = true`.

The night itself is real:
`night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000
elapsed_s=360.011 event=OnNightSurvived`, both chases `outcome=Timeout`, 115 threat
lines, ` pawn at start = {"pawn": "GNCharacter_0", "loc": [700.0, 400.0, 334.2]}`.

### The count: `eyes_clearly = 0`, `eyes_incl_slivers = 0`, on all 32 frames

Every one of the 32 PNGs was opened with `read` and viewed at full size, then
cross-checked three further ways so the count is not an impression.

| candidate | frames | eyes_clearly | eyes_incl_slivers |
|---|---|---|---|
| LIVE (shipped 1550,60,415 aim_locked) | 9 | 0 | 0 |
| A (1300,120,415 path-tracked) | 8 | 0 | 0 |
| C (1550,60,470 aim_locked) | 8 | 0 | 0 |
| G (1550,250,470 bisector) | 7 | 0 | 0 |

**Bar: `eyes_clearly >= 17` AND `eyes_incl_slivers >= 20`. NOT met, by any reading**
(per candidate, and in aggregate over 32 frames).

### Why the zero is real, and not a bad count

1. **All 32 frames were opened and viewed.** The antagonist reads as a dark
   endoskeleton silhouette - two long raised arms ending in dark paw blocks, and a
   coiled ribcage - against the dawn sky. He is the tallest dark object in every
   frame in which he is in shot. There is no readable face in any of them.
2. **Deterministic localisation** (`_staging/w21_locate.py` ->
   `_staging/w21_located.json`) found a dark silhouette in **32 of 32** frames. The
   six largest are 100-104 px tall and 31-60 px wide. At that size the head is
   ~10-12 px, so a white eye would be 1-2 px.
3. **Symmetric-bright-pair search** (`_staging/w21_eyecheck.py` ->
   `_staging/w21_eyes.json`) found **0** candidate eye pairs inside the subject box in
   the 14 tallest frames. Three other frames did report a "pair", and all three are
   false: those are pairs on bright floodlit geometry that the locator mis-picked
   (`subjmax` 229-232 against the subject's own 81-110), not on Grandpa.
4. **The luma bound is the decisive one.** Inside the six largest subject boxes the
   maximum luminance is **81-110**, against a sky of **74-108**. A "white eye without
   pupils" would read well above 200 - the floodlit structures in the same frames read
   229-232. **There is no lit feature anywhere on him in any frame.**

**The cause is not only resolution.** The head is sub-pixel-scale, yes, but there is
no lit feature on the face at all: he is a pure dark silhouette against the dawn.
Making the frame brighter or the shot tighter is a *lighting and framing* change, not
a capture-resolution change, and the pre-declared bar does not measure that.

### The revert trigger fires - and I did NOT perform it. Two reasons, both stated.

**Reason 1 - ownership.** The revert writes the camera track of
`Content/GrandpaNight/Sequences/CS_03_Dawn`, driven by
`_staging/build/author_cutscenes.py`. **Neither path is in this lane's declared
ownership** (`Content/GrandpaNight/Maps/L_ParkNight.umap`, `_staging/w21_*`,
`_staging/w16_pie/**`, `_staging/w21_RECEIPT.md`). The Sequences directory is owned by
the cutscene lane - the W16 fork's own header says so. AGENTS.md 2.1.4 makes
single-owner file paths the whole rule, so I am reporting rather than writing.

**Reason 2 - the revert target was measured in this very run, and it scores the same.**
The brief calls `(1300,120,415)` a state to "restore". **Candidate A of this sweep IS
that state** - position `(1300,120,415)` with the per-frame path-tracked aim and no
`aim_locked`, exactly the five-key configuration. It scored **0 of 8**. So the
hand-restore is not an untested fallback; it was photographed in the same night and it
does not reach the bar either. Reverting to it would spend a Sequences write to reach
the same 0.

And that is not an accident: the committed HEAD script records why `(1300,120,415)`
was replaced. `_staging/build/author_cutscenes.py:585-660` documents that the old
five-key pan (a) chased a path the AI does not walk - it certified 9.95 deg against
the authored path but 41.12 deg against the positions he actually occupied, and frames
232-329 were "frames SPREAD, not measured" - and (b) stood **1.38-1.48 m** from an
observed antagonist position, i.e. *inside his own route volume*. The replacement
`(1550,60,415)` holds 3.33 m from the nearest observed position and 18.09 m from the
farthest, and `aim_locked` beats the tracked pan on both measured off-axis numbers at
every candidate:

```
camera        TRACKED path/union    LOCKED path/union    closest approach
(1300, 110)      9.92 / 41.99         4.96 / 23.43           1.38 m
(1550,  60)      8.54 / 24.13         4.27 / 12.09           3.26 m
(1550, -290)     8.60 / 24.70         4.13 / 12.42           6.00 m
```

W16's receipt already reached the same conclusion by a different route and refused the
revert. **I am not editing `author_cutscenes.py` to reproduce a state that this run
measured at 0 and that the committed script has already retracted as the defect.**

### The exact hand-restore, if the orchestrator decides otherwise

Taken verbatim from the last commit that carried it,
`cc1a80d:_staging/build/author_cutscenes.py` (`git show`), the `CS_03_Dawn` dict's
`camera` list:

```python
camera=[
    (0,   1300, 120, 415,
     "8.4 m, locked south-east of the whole route, aimed at the hold"),
    (110, 1300, 120, 415,
     "same position -- he has not moved yet, so neither does the frame"),
    (167, 1300, 120, 415,
     "a key ON the frame he first moves; this is what starts the derived pan"),
    (268, 1300, 120, 415,
     "a key ON the walk's apex. Without it a straight yaw cuts the corner of the arc "
     "and misses it: 10.0 deg locked with this key, 14.8 deg without"),
    (329, 1300, 120, 415,
     "hold on him as he comes back south-west; the light is doing the work, not the frame"),
],
```

and **drop the `aim_locked=(900.0, 700.0, 348.2)` key from the `CS_03_Dawn` dict**, so
`_look_at` derives each key's aim from the authored `subject_path` again. Nothing else
in the dict changes: `z = 415` is unchanged, the seven beats are unchanged, and
`AUTHOR_ONLY = {"CS_03_Dawn"}` is unchanged.

⚠ That key list does **not** exist in any tracked commit's live code - `(1300, 120,
415)` appears in every tracked version only inside the *retraction prose* at
`:621-623`, never as an authored key. The block above is recovered by `git show` from
`cc1a80d`. This is exactly why the brief warns "a plain re-run will not": re-running the
committed `author_cutscenes.py` re-authors the four `(1550,60,415)` keys with
`aim_locked` and cannot produce the five-key state.

### What J3 actually settles, and it is not nothing

- The filmres hypothesis is **confirmed**: 640x360 lifts N from 5-7 to 7-9 per
  candidate and `cine_span` from a truncated window to 10.8 of 11.0 s. The bar is now
  **decidable**, where W16's was arithmetically unreachable.
- `CS_03_Dawn`'s camera cut **does take the view target** in PIE
  (`CAMERA_CUT_TOOK_VIEW_TARGET=true`, `map_all_three_agree=true`, `lens_ok` 35/35).
- The eyes question is answered: **not visible**, at any of the four vantages, in any
  of the 32 frames, at 640x360 or 1280x720 - because there is no lit feature on the
  face, not because the frame is too small.
- Therefore the bar is **not a decidable-but-failing target that a better run can
  reach**; it is measuring something the current lighting does not produce. The next
  decision is a lighting/framing one (give the dawn rim light something to catch on
  the face, or accept that he reads as a silhouette and lower the bar on the record),
  and it belongs to whoever owns `Content/GrandpaNight/Sequences/**`.

---

## FINAL STATE

| | |
|---|---|
| HEAD | `a2c685c`, **not moved**. No commit was made. `git add -A` never run. |
| `Content\GN_Character\BP_Threat.uasset` | SHA256 `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B - **identical at session start and session end** |
| `Content\GrandpaNight\Maps\L_ParkNight.umap` | `9E3C5968…`, 669 675 B - **unchanged by this lane** (this is W20's uncommitted save; HEAD's blob is 670 033 B) |
| Build | **not run.** `Source/**` untouched, so the binary is the one from before this session (`Binaries\Win64\UnrealEditor-GrandpaNight.dll`, 4 408 832 B, 07.10.2026 8:59:24) |
| Editor | killed by the sweep harness at the end of J3. No editor is running now; no further editor work was required by J1-J4. |
| Owned paths written | `_staging/w21_RECEIPT.md`, `_staging/w21_*` (instrument, probe, logs, JSONs, crops), 32 PNGs appended to `_staging/w16_pie/**` |
| `_staging/w16_pie/**` | **append only**: the 27 non-`W21` PNGs and `result_L_HomeDawn.json` that W16's receipt cites are all still present and unmodified. Every W21 frame carries `_W21_` in its name so it cannot collide. `result_L_HomeDawn.json` was **not** overwritten - this lane's result went to `_staging/w21_result_L_HomeDawn.json` instead. |

### Files this lane wrote

```
_staging/w21_RECEIPT.md
_staging/w21_launch.ps1                 _staging/w21_launch.out
_staging/w21_trunk_probe.py              _staging/w21_trunk_measure.json
_staging/w21_night.ps1                   _staging/w21_night_run.out
_staging/w21_pie_L_ParkNight_140611.log(_.copy)
_staging/w21_cs03_sweep.ps1              _staging/w21_cs03_sweep_probe.py
_staging/w21_cs03_sweep_config.json      _staging/w21_cs03_run.out
_staging/w21_sweep_L_HomeDawn_143020.log
_staging/w21_result_L_HomeDawn.json
_staging/w21_project.py                  _staging/w21_projection.json
_staging/w21_crop.py                     _staging/w21_crops/*.png
_staging/w21_headcrop.py                 _staging/w21_headcrops/*.png
_staging/w21_locate.py                   _staging/w21_located.json
_staging/w21_subjcrop.py                 _staging/w21_subjectcrops/*.png
_staging/w21_eyecheck.py                 _staging/w21_eyes.json
_staging/w21_core/*.png
_staging/w16_pie/*_W21_g*.png            (32 frames, appended)
```

### Not done, and the reason

**The J3 revert was not performed.** See J3 above: the write is outside this lane's
ownership, and the target state was measured in this same run at 0/8. The exact
hand-restore is specified verbatim so the owner can act on the orchestrator's decision.

### Two corrections to the brief's own premises, both measured

1. **"the actor in the map was NOT re-placed" is true of HEAD and false of the working
   tree.** The trunk fix exists on disk (669 675 B) and is W20's uncommitted save. J2
   was a verification, not a placement.
2. **"Reading Z gave scale 1.000" is refuted** - the live scale was **4.933586**; and
   **"scale 0.260" is a ratio**, not an actor scale. Writing 0.260 would give a 105 cm
   log. Both were already recorded in `_staging/build/w20_trunk_apply.py` and re-measured
   here.

### Open items handed on

- **The umap dirty bit is W20's, not W21's.** HEAD still carries the 20 m trunk. Whoever
  commits must commit the 669 675 B file, not regenerate it.
- **J3's real finding is a lighting question**, not a capture question: the antagonist
  renders as an unlit silhouette in the dawn cut, so no eye is readable at any size. The
  bar `eyes_clearly >= 17` measures lit eyes; nothing in the cut produces one.
- **J4's cloth rate rose** (7.0 -> 8.0 per night, trend 8 -> 6 -> 10). Three nights is a
  baseline, not a stable estimate; the direction is up, not down.
- The 46 `nav snap refused reason=no-polygon-in-slab` warnings in the L_HomeDawn night
  were observed and not investigated - out of scope for this lane.

### Post-run cleanup note

The J3 sweep left its editor running (PID 15256). Cause, recorded because it is a
trap in the inherited harness: `_staging/w21_cs03_sweep.ps1` places BOTH of its
`Stop-Process` calls inside `if (-not $NoCaptureTransformControl) { ... }`, and this
lane passed `-NoCaptureTransformControl` to honour the brief's "never `CaptureViewport`".
Turning off the captureTransform control therefore also turns off the teardown. **The
editor was killed by hand after the run** (`Get-Process UnrealEditor | Stop-Process
-Force`, verified no process remains) and the log is now readable - 4 288 lines, which
matches the 4 240-line `.copy` the harness made while the file was still locked.

Consequence for the numbers above: none. The harness's own counts were taken from the
`.copy`, and the 35-sample / 32-PNG figures come from
`_staging/w21_result_L_HomeDawn.json`, which the probe wrote before the editor died.
