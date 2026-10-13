# Render and spawn probe — W14-8, 2026-10-06

> **Lane scope: READ-ONLY.** Nothing was edited, built, or launched. Every number below is
> from a command run **this session** against the files named in its row, or it is written
> **UNVERIFIED**. No pointer is inherited. Where a figure I was handed does not reproduce,
> that is recorded as a pointer error rather than quietly replaced.
>
> **This lane does NOT design the GameMode override.** That is the engine lane's. This file
> gives the *measurement* and the *probe* that would decide it.
>
> **The only file this lane wrote is this one.**

---

## 0. TL;DR — the six findings that change what the next lane should do

1. ⛔ **`run_level_pie.ps1`'s hardcoded camera has produced zero images.** The burst writes
   `cut_NN.png` (`:337`); that pattern exists **0 times** under `Research/` and `Saved/`.
   The brief's premise — "every `CaptureViewport` render this project has ever produced for
   the park frames a position the player will never occupy" — is an **over-claim**, and the
   correction matters: the defect is a *latent* defect, not a falsified evidence base.
2. ⛔ **The camera is not at "a position the player never occupies". It is at
   `PlayerStart_1`'s exact XY** — `(-2500, 4400)` — raised to `z=400`. The brief's "accident
   spawn" framing is right about the *walls* and wrong about the *identity*: 740 cm W / 2940 cm
   N of the ring's inner faces is **the same coordinate the pawn spawns at in ~30 log files**.
3. ✅ **The die roll has come up BOTH ways, and both are on disk.** `PlayerStart_0`
   (`PS_Ignat`) spawned a pawn at `(2100,-2100,101)` in two logs dated **29.09**;
   `PlayerStart_1` (`PlayerStart_PIEGate`) spawned one at `(-2500,4400,100)` in ~30 logs from
   01.10 onward. So the risk is not hypothetical: **half the park's receipts are of the wrong
   end of the map**, and which half is decided by a coin.
4. ✅ **The authored Z of `PlayerStart_0` is NOT unverifiable any more.** `_staging\w13_park_census.json`
   reads `loc = [2100.0, -2100.0, 200.0]` — which **confirms** `art_pass_park_v2.py:126`'s
   `z=200` claim from a second instrument. The caveat in my brief is stale.
5. ✅ **`GetPlayerStartRating` does not exist in 5.8 — confirmed, 0 hits** in the engine
   source that is present on this machine. The spawn has no scoring, no distance, no tag, no
   index. And `find_actors(name=…)` filters on **LABEL** — its own schema says so — which is
   the exact mechanism behind the `d0fe322` false premise, now provable end to end.
6. ⚠ **Two "SETTLED" figures I was told to trust do not reproduce** against the census:
   the park floor is **z=7.1**, not 18–20; and `PlayerStart_0` is **~97 cm** inside the chain
   fence's inner face, not 250 cm. See §3.4. I did not re-derive the frame — I only found that
   the numbers attached to it disagree with the receipt.

---

## 1. What the engine actually does when it picks a spawn

Read from the engine source **on this machine** — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` —
because it is present (AGENTS.md §2.4 still carries an `UNVERIFIED` marker saying it is not;
that marker is **stale**, and this lane can retire it).

`Runtime\Engine\Private\GameModeBase.cpp`, **1467 lines total**.

| What | Line, read this session | Verbatim |
|---|---|---|
| `ChoosePlayerStart_Implementation` | `:1093` | `AActor* AGameModeBase::ChoosePlayerStart_Implementation(AController* Player)` |
| Bucket 0 — "Play from Here" wins outright | `:1106-1111` | `if (PlayerStart->IsA<APlayerStartPIE>()) { FoundPlayerStart = PlayerStart; break; }` |
| Bucket A — **unoccupied** | `:1116-1119` | `if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation)) { UnOccupiedStartPoints.Add(PlayerStart); }` |
| Bucket B — **occupied but teleportable** | `:1120-1123` | `else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation)) { OccupiedStartPoints.Add(PlayerStart); }` |
| **The die roll** | `:1130` | `FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];` |
| Second roll, only if A is empty | `:1134` | `FoundPlayerStart = OccupiedStartPoints[FMath::RandRange(0, OccupiedStartPoints.Num() - 1)];` |

**There is no third bucket.** An `APlayerStart` that is neither un-encroaching nor
teleportable is dropped from both arrays and can never be chosen.

> ✅ **`GetPlayerStartRating` does not exist in 5.8.**
> `Get-ChildItem 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine' -Recurse -Include *.cpp,*.h | Select-String 'GetPlayerStartRating'`
> → **0 matches.** Not "not found in one file" — **zero across the whole
> `Runtime/Engine` tree.** The engine's own log string
> `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating` is
> **vestigial**: no code path reads a rating. **No scoring, no distance, no tag, no index —
> only `!EncroachingBlockingGeometry`.**

⛔ **`PlayerStartPIE` is the only non-random lever, and this project has none of it.**
`:1106` breaks on the first `APlayerStartPIE` found and never rolls. The census class
histogram (§3.1) shows `PlayerStart=2` — **zero** `PlayerStartPIE` actors in `L_ParkNight`.
So the 50/50 roll is unconditional today.

---

## 2. What the game actually spawns — measured across the whole log corpus

The product already logs the engine's chosen spawn on every chase beat
(`[GNLog] chase start … player=(x,y,z)`). That line is the instrument: it is the **pawn's real
transform**, read by the game, not a re-derivation from the level.

> **Command (this session):**
> `Get-ChildItem E:\GNight -Recurse -Include *.log | Where-Object { $_.Length -gt 50000 }`
> → every line matching `player=\(`, across **753 log files**.
> **5395 `player=` lines.** Counted by iterating `[System.IO.File]::ReadAllLines`, not by
> `Measure-Object -Line` and not by `.Matches.Count` (AGENTS.md §2.4's counting rule).

### 2.1 The distribution

| `player=(x,y,z)` | Lines | Reading |
|---|---|---|
| `(0,0,0)` | **4888** | the no-pawn era: the pawn existed at the origin. `d0fe322`'s subject. |
| `(0,0,124)` · `(0,0,-427516)` | 160 each | `L_HomeDawn` in **headless automation** — a synthetic world, not a real spawn. Not comparable. |
| `(-2500,4400,100)` | **103** | ⛔ **`L_ParkNight` → `PlayerStart_1`** (`PlayerStart_PIEGate`) |
| `(2100,-2100,101)` | **8** | ⛔ **`L_ParkNight` → `PlayerStart_0`** (`PS_Ignat`) |
| `(5600,-5600,89)` | 16 | `L_FactoryNight` |
| `(-1717,1983,101)` | 12 | `L_ParkNight`, **third** position — not either authored start |
| `(700,400,334)` | 10 | `L_HomeDawn`, **not** either authored start |
| `(0,554,62)` · `(10 more…` | 10 | `L_TowerNight` |
| `(-4091,4400,101)` · `(-5825,4400,101)` · `(-4090,4400,101)` | 9 | `L_ParkNight`, player **walking west and falling** |
| `(-94,-10,80)` | 5 | `L_HomeDawn` at the **engine fallback** — AGENTS.md §4's open item, still open |
| `(16388,554,-429330)` · `(16388,554,-421330)` | 2 | ⛔ **`L_TowerNight`, z ≈ −429 330 cm** — 4.3 km below the world |
| `(-27251,4400,-435547)` · `(-28282,4400,-445819)` · `(-7953,4400,-10829)` · `(-8282,4400,-14142)` · … | 14 more singles | **`L_ParkNight`/`L_TowerNight` pawns in free-fall**, one line each |

### 2.2 The park's two branches, with file:line

**Branch `_1` — `(-2500,4400,100)`, ~30 files.** Representative:
- `_staging\H_runH_allgn.log:7179` — `chase start beat=CHASE_1_YardSprint … player=(-2500,4400,100) threat=(-1501,3052,115) contact=1677cm`
- `_staging\H_runH_allgn.log:8592` — `chase end … player=(-2500,4400,100) … outcome=Timeout elapsed=20.00s`
- `_staging\H_runH_allgn.log:15663`, `:15923` — the `CHASE_2` beat, `outcome=LosesHim`
- `_staging\soakpie_arm1_*.log` ×10 (the RT soak arm) — all four beats `(-2500,4400,100)`
- `_staging\camcut_L_ParkNight_0{24056,31133,34037,34305,34530}.log`, `pie_L_ParkNight_{104439,203733,204815,205951,211224}.log`, `w5_camcut_L_ParkNight_054040.log`, `Saved\Logs\runH_pie_park.log`

**Branch `_0` — `(2100,-2100,101)`, 2 files, both 29.09, both pre-`d0fe322`:**
- `Research\logs\diag_verbose_pre_20260929-175059.log:3467` — `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(2100,-2100,101) threat=(-21,-184,113) contact=2858cm`
- `Research\logs\diag_verbose_pre_20260929-175059.log:3477` — `chase end … outcome=Timeout elapsed=20.00s`
- `Research\logs\diag_verbose_pre_20260929-175059.log:3482`, `:3490` — the `CHASE_2` beat
- `Research\logs\diag_verbose_session_20260929-180027.log:3567`, `:3577`, `:3583`, `:3591` — the same night, 9 minutes later

> ### ⛔ THE CONSEQUENCE, STATED PLAINLY
>
> **The two branches are not the same night.** In branch `_1` the pawn stands at
> `(-2500,4400,100)` and `CHASE_1` ends **`Timeout`** at `contact=1201cm`; in branch `_0` the
> pawn stands at `(2100,-2100,101)` and the same beat also ends `Timeout` but at
> **`contact=2858cm`**, against a threat that never moved from `(-21,-184,113)`.
> **4600 cm in X, 6500 cm in Y, and a 2.4× difference in the number the chase gate reports.**
>
> **A render framed at `(-2500,4400,400)` is a valid photograph of half the park's nights and
> a photograph of a place the player was not in for the other half.** No receipt that does not
> record the pawn's own transform can be told apart from the other.

### 2.3 The Z gap — measured, mechanism UNVERIFIED

| Start | Authored Z | Pawn Z | Δ |
|---|---|---|---|
| `PlayerStart_1` | **124.0** (census) | **100.3** (`result_L_ParkNight.json`, 82 samples) | **−23.7** |
| `PlayerStart_1` | **124.0** | **100** (103 log lines, integer-rounded by the C++ formatter) | **−24** |
| `PlayerStart_0` | **200.0** (census) | **101** | **−99** |

⛔ **Do not hardcode a Z.** The authored Z is **not** where the pawn stands, in either branch,
and the two deltas differ by 75 cm, so a single "spawn height" constant would be wrong for one
branch or the other. `result_L_ParkNight.json` is the high-resolution receipt:
**82 samples, `t = 9.8 s … 425.4 s`, every one `loc = [-2500.0, 4400.0, 100.3]`** — the pawn
does not move in that run, so `100.3` is the settled spawn height for branch `_1`.

**Mechanism: UNVERIFIED.** A plausible reading — `PlayerStart_0`'s authored `z=200` puts its
**bottom at 108 cm** (census `bounds_extent.z = 92`), and `100.3 ≈ 108`; the ground top is
`7.1`. But `PlayerStart_1`'s bottom is at `124 − 92 = 32 cm` and the pawn lands at `100.3`, so
the same reading does **not** cover both. **The probe in §5 is what settles it**, because it
reads `get_actor_bounds` and the floor together in one pass.

---

## 3. Render inventory — which camera each receipt used

### 3.0 What counts as a "render receipt"

`.gitignore` is **189 lines**; the blanket ignore is **`:143` `*.png`** (was `:114`).
So the durable set is what git tracks.

> **Commands (this session):**
> `git ls-files -- "*.png"` → **246 tracked**. Minus root `antag.png` → **245 in `Research/evidence/`**.
> `Get-ChildItem Research\evidence -Recurse -Filter *.png` → **1020** on disk (775 untracked).
> `Get-ChildItem Saved\shots -Recurse -Filter *.png` → **1049**, **all untracked**.
> **Total PNGs on disk: 2315. Durable receipts: 245.**

⛔ **`Saved\shots/` is 1049 renders and none of them are receipts.** AGENTS.md §4.1 already
says "a render nobody committed is a render that did not happen." That is measured, not
rhetoric: **42.7 % of this project's renders are in a gitignored directory.**

### 3.1 The two park `PlayerStart` actors — from `_staging\w13_park_census.json`

The census is the park's own receipt (editor world, 06.10.2026 11:08:09, 314 actors,
`load_map` ONCE — see §6). Three-way map assert, all four fields agreeing:
`assert_1_loaded_world_name = L_ParkNight` · `assert_2_editor_world_name = L_ParkNight` ·
`assert_2b_editor_world_path = /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` ·
`assert_3_loaded_path_name = /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`.

| | `PlayerStart_0` | `PlayerStart_1` |
|---|---|---|
| **name** | `PlayerStart_0` | `PlayerStart_1` |
| ⛔ **label** | **`PS_Ignat`** | **`PlayerStart_PIEGate`** |
| **class** | `PlayerStart` | `PlayerStart` |
| **loc** | `(2100.0, −2100.0, 200.0)` | `(−2500.0, 4400.0, 124.0)` |
| **rot** | `(0, 0, 0)` | `(0, 180, −0)` |
| **bounds** | origin `(2200, −2100, 200)` extent `(140, 80, 92)` | origin `(−2600, 4400, 124)` extent `(140, 80, 92)` |
| `playerstarts` count | **2** (class histogram: `PlayerStart=2`, no `PlayerStartPIE`) | |
| `player_start_tag` | ⛔ **UNVERIFIED** — the census never read it. `APlayerStart` inherits `Tags` from `AActor`; nothing on disk records it. **Assume unset.** | |

### 3.2 The five sites that hardcode the literal `(-2500, 4400, 400)`

`run_level_pie.ps1:279` is **one of five**. Found by
`Get-ChildItem _staging -Recurse -Include *.ps1,*.py | Select-String '2500\.0|4400'`:

| File:line | What it is | Images produced |
|---|---|---|
| `_staging\run_level_pie.ps1:279` | `$CAPTURE_TRANSFORM`, consumed only by `Save-Capture` (`:284-313`), called only from the burst at `:340` | **0** |
| `_staging\run_camcut_pie.ps1:301` | the `CONTROL` capture (`:288-330`), writes `CONTROL_captureTransform_levelviewport.png` (`:316`) | **1** |
| `_staging\w5_camcut_pie.ps1:301` | same control, `after_w5` variant | **0** (no `CONTROL_*` in `after_w5`) |
| `_staging\w7_camcut_pie.ps1:301` | same control, w7 variant | **0** |
| `_staging\w6_home_night_quiet.ps1:279` | ⛔ a **copy of `run_level_pie.ps1` with the park camera**, used for a `L_HomeDawn` night — the park's coordinates applied to a different level | **0** |

⛔ **THE MEASURED CORRECTION.** `run_level_pie.ps1:337` writes `cut_{0:d2}.png` into `$ShotDir`.
`$CamCutCaptureSeconds` **defaults to `30`** (`:58`), so the burst is ON by default.
> `Get-ChildItem E:\GNight\Research, E:\GNight\Saved -Recurse -Include 'cut_*.png' | Measure-Object` → **Count = 0**
> `Get-ChildItem E:\GNight -Recurse -Filter capture_index.json` → **0 files** (the index the burst writes at `:358-359`)

**So `run_level_pie.ps1`'s hardcoded camera has never produced an image.** Not "the images are
wrong" — there are none. The defect is **latent**: one `-CamCutCaptureSeconds` run away from
becoming a real falsified receipt.

### 3.3 The instrument that **does** put the player in frame

`Research\evidence\cutscene_camcut_pie\result_L_ParkNight.json` records
`cutscene_camcut_pie.py`'s camera field, and its reason is on disk at
`_staging\build\cutscene_camcut_pie.py:47-55`:

> *"The instrument used instead is `AutomationLibrary.take_high_res_screenshot`… so no camera
> is imposed."*

**`take_high_res_screenshot` renders the GAME viewport. Its camera is whatever the game chose
— i.e. the pawn.** These are the only renders in the project that are, by construction,
photographs of the player's actual view. **6 of the 245 tracked PNGs are park frames from this
instrument** (`L_ParkNight_CS_01_Gate_cut_000/069`, `after_w5/…_cut_024/025`, and
`committed_w5/CS_01_Gate_COMPOSED_cut_011/020`).

> ⚠ The `*_COMPOSED_*` names are a **verdict, not a capture pattern**:
> `_staging\build\w5_analyse_framing_after.py:97` computes
> `verdict = "COMPOSED" if in_count == with_threat else "NOT COMPOSED"` and `:110` formats the
> filename. They are derivatives of frames already on disk and inherit the same camera.

### 3.4 Full cluster inventory — every tracked PNG, with its camera

| Cluster (tracked) | n | Instrument | Camera | Is it a position the game puts the player in? |
|---|---|---|---|---|
| `cutscene_camcut_pie/*_cut_*` + `/after_w5/*_cut_*` | 26 | `take_high_res_screenshot` | **the pawn's real view** | ✅ **yes** — by construction |
| `cutscene_camcut_pie/committed_w5/*_COMPOSED_*` | 6 | derived from the above | same | ✅ yes (derivative) |
| `cutscene_camcut_pie/CONTROL_captureTransform_levelviewport.png` | 1 | `CaptureViewport` + `captureTransform` | **`(−2500, 4400, 400)`** | ⚠ **XY = `PlayerStart_1`, z +300 above the pawn.** Branch `_0` → **no**. |
| `eyes_gate/gate_parknight_*` + 3 other levels | 16 | `CaptureViewport`, pose table `capture_eyes_gate.py:384-401` | park: `wide_interior (−2000,3000,600)`, `close_texture (300,300,220)`, `void_check (0,0,500)`, `exterior (−5000,6000,1400)` | ❌ **0 of 4.** See below. |
| `cutscene_w10_vantage/*` | 21 | `CaptureViewport`, poses from `_staging\build\w10_cs03_vantage.json` — a **scouting grid**, all `z=415`, x∈[1300,1550], y∈[−640,110] | ❌ no — a search grid for a camera, not a view |
| `cloth_w10/*` | 10 | `CaptureViewport` at `w10_cloth_control*.ps1:86` `$X=-2500.0; $Y=1500.0` | ❌ no — that is the **antagonist's** spawn (`BP_Threat`), not a player start |
| `eyes_face_truth_f1/*` | 17 | antagonist framing | ❌ no |
| `eyes_face_truth_g2/*` | 4 | `eyes_face_truth_g2.py:534` `v.x, v.y, v.z = -2500.0, 1500.0, 116.0` | ❌ no |
| `eyes_emissive_ladder/*` | 29 | antagonist framing | ❌ no |
| `eyes_flicker_*` (series/time/time_lowE1-7) | 79 | antagonist framing + crops | ❌ no |
| `eyes_flicker_e4_pie/*` | 11 | PIE + antagonist framing | ❌ no |
| `face_v43/*` | 18 | antagonist/mesh crops | ❌ no |
| `face_yaw_correction/*` | 8 | `face_yaw_capture.py:84` `PROXY_LOC = (-2500.0, 1500.0, 116.0)`; the `pie_az*` are PIE game shots | ❌ no |
| `emissive_headroom_v43/*`, `eyes_rect_series_h1/*` | 2 | antagonist framing | ❌ no |
| `cutscene_w10_frames/*` | 2 | contact sheets | n/a | n/a |
| `gn_menu_main.png`, `gn_calib_screen.png`, `subtitles_while_voice_ONSCREEN*.png` | 4 | `FWidgetRenderer` — **no world camera** | n/a | n/a |
| loose `Research/evidence/` root (`level_L_*`, `gate_*`, `rg*_*`, `fv_05_floor`, `checkerboard_*`, `afterlight_*`, `homedawn_walls_*`) | 15 | ⛔ **UNATTRIBUTED** | ⛔ **UNVERIFIED** — see below | ⛔ unknown |
| `antag.png` (repo root) | 1 | source photo, not a render | n/a | n/a |

### 3.5 The park verdict rests on 4 frames, and 0 of them is the player's view

`capture_eyes_gate.py:384-401` — the park's camera table, cited at `:387-389` as derived from
`player=(-2500,4400,100)` and `threat actor=(-5600,5600,103)`:

```python
384: "L_ParkNight": {
388: #   threat actor=(-5600,5600,103)    _staging\pie_L_ParkNight*.log
395: _shot("wide_interior", -2000, 3000, 600, -56, -8,
396: "across the park from the PlayerStart side toward the centre"),
397: _shot("close_texture", 300, 300, 220, 200, -14, ...
399: _shot("void_check", 0, 0, 500, 45, -18,
400: "dead centre of the park; THE enclosure shot"),
401: _shot("exterior", -5000, 6000, 1400, -50, -10, ...
```

| shot | camera | distance from the pawn at `(−2500,4400,100)` | from `PlayerStart_0` at `(2100,−2100,101)` |
|---|---|---|---|
| `wide_interior` | `(−2000, 3000, 600)` | 500 W, 1400 S, **+500 up** | 4100 W, 5100 N |
| `close_texture` | `(300, 300, 220)` | 2800 E, 4100 S | 1800 W, 2400 N |
| `void_check` | `(0, 0, 500)` | 2500 E, 4400 S, **+400 up** | 2100 W, 2100 N |
| `exterior` | `(−5000, 6000, 1400)` | 2500 W, 1600 N, **+1300 up** | 7100 W, 8100 N |

⛔ **The receipt doc is honest about the exposure limit and silent about the camera limit.**
`Research\evidence\eyes_gate_2026-10-01.md:52-65` records that park shots 02 and 03 are
`NEAR-BLACK-CHECK-FRAME` and that "no verdict about the park's ground or enclosure may be taken
from shots 02 and 03". Then `:71-79` delivers the verdict **from shots 01 and 04** — and
**neither of those is a player position, in either spawn branch.**
`wide_interior` is an establishing shot *deliberately* placed "across the park from the
PlayerStart side toward the centre" (`:396`). `exterior` is 1300 cm above the pawn.

> **So the "the park reads as a greybox" verdict (§4.1 of AGENTS.md) has never been rendered
> from where the player stands.** That is a real gap, and it is a **camera-placement** gap, not
> an art gap. I am not claiming the art is fine — I am saying the evidence that judged it was
> taken from 4–13 m away at a raised or off-axis pose, which is the wrong instrument for
> "does the ground read".

### 3.6 Two "SETTLED" figures that do not reproduce — pointer errors, recorded not resolved

I was told the park frame is settled and not to re-derive it. I did not re-derive it. But
while reading the census I hit two numbers attached to it that disagree with it, and the rule
that binds me is *never inherit a number*:

| Claim I was handed | Measured in `w13_park_census.json` | Verdict |
|---|---|---|
| floor `z ≈ 18–20` | `largest_slab = SM_Ground_Park / SM_Ground_Park_Geo`, **`aabb_z = −15.1 .. 7.1`**, i.e. **top at 7.1**, over `x,y = −6000..6000`. 16 `SM_Park_Groundcover` patches sit on it reaching `z_top` 33.5 max. | ⛔ **the 18–20 does not appear in the census.** `eyes_gate_2026-10-01.md:42` also says "floor z=20" and cites `_staging\pie_L_ParkNight*.log`. **Two receipts disagree: 7.1 (authored AABB top) vs 20 (logged).** ⛔ **UNRESOLVED — I did not run the log.** |
| `PlayerStart_0` is "250 cm inside the chain fence" | `AAA_Chain_06` (`SM_Park_Chain`) `aabb_x = 2003.4 .. 2154.9`; `PlayerStart_0.x = 2100`. Inside the inner face by **96.6 cm**; inside the fence's centre (`loc.x = 2000`) by **100 cm**. The other five chains are at `x = ±400/±1200/2000`, `y = −2350`. | ⛔ **neither reading gives 250.** |
| wall ring inner faces | `ParkWall_W0` `aabb_max.x = −1760.0` → inner face **x = −1760**. `ParkWall_N0` `aabb_min.y = 1460.0` → inner face **y = 1460**. | ✅ **740 W and 2940 N CONFIRMED arithmetically**: `2500 − 1760 = 740`, `4400 − 1460 = 2940`. |
| which start is INTENDED | `art_pass_park_v2.py:125-129`: *"B. THE PLAYER NEVER STANDS IN THE PARK AT THE START. `PlayerStart_0` is at (2100,−2100,200)… Both are OUTSIDE the walls, on the asphalt apron… So the most-travelled, most-seen ground in the level is the SOUTH APRON."* | ⛔ **STILL OPEN. Recorded, not resolved.** Note the claim is self-contradicting on its face: "the player never stands in the park at the start" is asserted while the level's own design argument depends on the player standing there. |

---

## 4. The fix for `run_level_pie.ps1:279` — read the engine's choice, then assert it

### 4.1 Why not simply move the constant

Moving `(-2500,4400,400)` to `PlayerStart_1`'s authored `(−2500,4400,124)` would still be
**hardcoding one branch of a coin flip**, and would still be wrong about the Z (§2.3: the pawn
stands at `100.3`, not `124`). A constant cannot be correct here, because the thing it must
track is computed per-run by `FMath::RandRange`.

### 4.2 The mechanism — read the pawn, then bind the camera to it

Two UFUNCTIONs exist for this, both confirmed on this machine this session:

| Call | Declaration, read this session |
|---|---|
| get the PIE world | `Engine\Source\Editor\UnrealEd\Public\Subsystems\UnrealEditorSubsystem.h:51-52` — `UFUNCTION(BlueprintCallable, Category = "Editor Scripting \| Level Utility")` / `UNREALED_API UWorld* GetGameWorld();` |
| get the player's pawn from it | `Engine\Source\Runtime\Engine\Classes\Kismet\GameplayStatics.h:200-201` — `UFUNCTION(BlueprintPure, Category="Game", meta=(WorldContext="WorldContextObject", UnsafeDuringActorConstruction="true"))` / `static ENGINE_API class APawn* GetPlayerPawn(const UObject* WorldContextObject, int32 PlayerIndex);` |

**So the exact call is:**

```python
w  = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p  = unreal.GameplayStatics.get_player_pawn(w, 0)
v  = p.get_actor_location()          # <- THE engine's chosen spawn. Not a guess.
```

⚠ **Two runtime hazards, both with receipts, both `UNVERIFIED` at runtime:**
- `get_editor_subsystem` **nativises the class name and rejects anything that is not an
  `EditorSubsystem`** — proven by `w13_park_census.py:226-230`, whose
  `unreal.NavigationSystemV1` attempt returned
  `TypeError: NativizeClass: Cannot nativize 'NavigationSystemV1' as 'Class' (allowed Class type: 'EditorSubsystem')`.
  `UnrealEditorSubsystem` *is* an `EditorSubsystem`, so it should pass — **but this has not been
  run.** If it throws, `w13_park_census.py:33-34`'s fallback shape
  (`unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()`) is the
  pattern to copy, not the answer here.
- `GetPlayerPawn` is `BlueprintPure`. **`BlueprintPure` does export to Python in 5.x but I
  have not proven it for this symbol.** If it is absent, the fallback is the product's own log
  line — §4.3.

**Zero Z is hardcoded anywhere in this fix.** The camera's Z is read off the pawn.

### 4.3 The fallback that needs no new API at all — and it is already in the file

`run_level_pie.ps1:438` already runs `Show 'CHASE' 'chase (start|end)'`, and the product logs
`player=(x,y,z)` on those lines (§2.2). So the cheapest correct mechanism is **zero new
instrument**:

> parse the first `player=\((-?[\d\.]+),(-?[\d\.]+),(-?[\d\.]+)\)` out of the live log and use
> that triple as `$CAPTURE_TRANSFORM.location`.

⛔ **Its cost is real and must be stated:** `CHASE_1_YardSprint` fires at `trigger=clock-1.00h`,
`elapsed=60.0s` (`H_runH_allgn.log:7179`). So the log route needs a **60 s wait**, while
`GetPlayerPawn` is available the moment the PIE world confirms. **Prefer `GetPlayerPawn`;
fall back to the log line; never fall back to a constant.**

### 4.4 The assertion — this is the part that is not optional

Reading the pawn is necessary and not sufficient: a `null` pawn or a stale world would hand back
`None` or the editor world's origin, and a hardcoded constant fails *silently* while
`GetPlayerPawn` failing *throws*. The fix is worthless unless it asserts. **Four checks, all
mandatory, all must run before the first capture:**

| # | Assert | Why this exact form |
|---|---|---|
| **A1** | the pawn is not `None`, and `get_class().get_name() == 'GNCharacter'` | `None` and a wrong-class pawn both look like "no data" otherwise. `result_L_ParkNight.json` records `pawn_class = 'GNCharacter'`, `pawn = 'GNCharacter_0'` — that is the known-good value to match. |
| **A2** | **the pawn's location is within 1 cm of one of the `PlayerStart` locations the §5 probe read, in XY** — and **the chosen one is logged by `name` AND `label`** | This is the assertion that kills the silent fallback. It binds the camera to *a spawn the engine actually chose*, and it is checkable without knowing in advance which one. |
| **A3** | **the pawn's Z is recorded, not assumed**: `Δ = authored_Z − pawn_Z` is printed per start, and **the camera Z is `pawn_Z`, never `authored_Z`** | §2.3 measured two different deltas (−23.7 and −99). A constant Z is wrong for one branch. |
| **A4** | the pawn's **rotation** is recorded, and the receipt stores the camera pose it used | `PlayerStart_1.rot = (0,180,−0)` — the pawn faces **south**, i.e. into the park from the apron. The hardcoded camera uses `yaw=175`, which is **close to but not equal to** the authored `180`. §5 must read both. |

**The receipt, not just the fix.** Whatever camera is used must be **written into the filename
or a sidecar** the way `run_level_pie.ps1:358-359` already writes `capture_index.json`. A PNG
whose camera is not in its own sidecar is the defect this whole file is about.

### 4.5 Acceptance criterion

> **The capture burst is accepted only when all four hold, and the run's stdout carries the
> evidence:**
>
> 1. `spawn_source=GetPlayerPawn` (or `spawn_source=log:player=(...)`) and the **triple printed**.
> 2. `spawn_start=<name>` **and** `spawn_label=<label>` printed — e.g. `PlayerStart_1` /
>    `PlayerStart_PIEGate`. ⛔ Printing the *name* alone is not enough: `find_actors` filters on
>    the **label**, and the two differ (§6). Print both or the receipt is ambiguous.
> 3. `spawn_xy_matches_a_playerstart=TRUE` with the matched start's own label beside it (A2).
> 4. `camera_z = pawn_z`, and `authored_z − pawn_z` printed (A3).
>
> **And the negative test, which is the one that proves it is load-bearing:**
> **revert the fix and confirm the burst now frames `PlayerStart_1`'s XY while the pawn is at
> `PlayerStart_0`'s.** A gate that cannot fail on the old code is not a gate — that is the rule
> §4.1 of AGENTS.md already learned the hard way about the anim hysteresis.

---

## 5. The probe — ONE script, one load, three agreeing censuses

**This is the measurement the engine lane needs. It designs nothing; it observes.**

### 5.1 ⛔ The failure history that shapes it, with receipts

1. ⛔ **`find_actors(name=…)` filters on LABEL, not actor name.** Not inferred — the tool's own
   schema, from `_staging\w9_scene_desc.json` (an MCP `describe` receipt on disk):
   > `name: If set, will only return actors whose **label** contains this string (case-insensitive).`
   > `required: ["name","tag","collision_channels"]`
2. ⛔ **`find_actors(name='PlayerStart')` returned `[]` for a level that HAD one.**
   `git log -1 --format=%B d0fe322` — the commit made on that premise:
   > *"MCP `find_actors(name='PlayerStart')` returned `[]`. So the player existed at (0,0,0) for
   > the whole night, and both chases resolving `outcome=Captured elapsed=0.33s` were captures of
   > NOTHING."*
   and its subject line: *"L_ParkNight had NO PlayerStart."*
3. ⛔ **Why it was false is now provable.** At that moment the only start in the level was
   `PlayerStart_0`, whose **label is `PS_Ignat`** (§3.1) — the string `PlayerStart` does not
   appear in it. A **label**-contains filter returns `[]`. The actor was there the whole time.
   `d0fe322` then *added* `PlayerStart_1` (label `PlayerStart_PIEGate`) on the false premise.
4. ⛔ **And the wrong control is the specific failure mode here**: a filter that returns empty is
   **indistinguishable from a level with nothing in it**, and it **fails toward manufacturing
   work** — its output is a `.umap` edit, not a null.

### 5.2 ⛔ THE CONTROL — three agreeing censuses PLUS a deliberately-wrong one

**If the three censuses disagree, or if the wrong control is non-empty, STOP and report. Do not
proceed, do not edit, do not "work around it".**

| # | Census | How | What proves it is alive |
|---|---|---|---|
| **C1** | **the MCP tool, `name=''` (NO filter)** | `find_actors` with `name=''`, `tag=''`, `collision_channels=@()` — then filter the returned refs **client-side** on the class. | A filter that can return `[]` for a present actor is the whole defect. **An unfiltered call cannot.** If C1 returns fewer actors than C2, the tool is dropping rows and C1 is not usable as a census. |
| **C2** | **Python `get_all_level_actors()` + `isinstance`** | `unreal.EditorLevelLibrary.get_all_level_actors()`, then `[a for a in actors if isinstance(a, unreal.PlayerStart)]`. **`isinstance`, not `cls.startswith("PlayerStart")`** — `w13_park_census.py:82` uses `startswith`, which would also catch a `PlayerStartPIE` and silently merge two different buckets. | `w13_park_census.py:29` proves the call works; `:33-34` is the documented fallback. |
| **C3** | ⛔ **THE WRONG CONTROL — must come back EMPTY** | `find_actors(name='PlayerStart', tag='', collision_channels=@())` against the **same world, same call shape**, then assert the result has **zero** actors whose `name` is `PlayerStart*` **and** whose `label` contains `PlayerStart`. | **This is the control that catches C1's filter silently misbehaving.** It is constructed to be wrong on purpose: it asserts a false predicate. ⛔ **If it comes back non-empty, the label filter is not what the schema says, every label in §3.1 is suspect, and nothing downstream of this probe may be trusted.** That is the stop condition. |

**All three must return the same `PlayerStart` count.** For `L_ParkNight` that count is **2**
(`w13_park_census.json` `playerstarts: 2`, class histogram `PlayerStart=2`) — so a probe
returning 1 or 3 is wrong, and returning 0 is the `d0fe322` bug reproduced.

**Log BOTH `name` and `label` for every actor.** That is the field pair whose mismatch caused
the incident. `w13_park_census.py:83` already does it and should not be dropped.

### 5.3 What the probe records, per `PlayerStart`

| Field | Source | Why it is load-bearing |
|---|---|---|
| `name` | `a.get_name()` | the level-unique identity. `EditorAppToolset.cpp:1276-1279` says the label "isn't unique so we don't rely on it for reference". |
| ⛔ **`label`** | `a.get_actor_label()` | the field `find_actors` actually filters on. **This is the one that was missed.** |
| `class` | `a.get_class().get_name()` | distinguishes `PlayerStart` from `PlayerStartPIE` (the `:1106` bucket). |
| `location`, `rotation` | `get_actor_location/rotation()` | the authored values. **Both Zs, unconditionally.** |
| `bounds_origin`, `bounds_extent` | `get_actor_bounds(False)` | `extent.z = 92` for both — the datum needed to test the Z hypothesis in §2.3. |
| ⛔ **`player_start_tag`** | `get_editor_property('tags')` or `'player_start_tag'` | **UNVERIFIED on this build** — `w13_park_census.py` never read it. If a `GameMode` override ever wants a deterministic pick, **a tag is the cheapest lever and nobody has checked whether one exists.** |
| `is_pie` | `isinstance(a, unreal.PlayerStartPIE)` | if a `PlayerStartPIE` exists, `:1106` makes the roll dead. Currently zero. |
| ⛔ **`encroaching_blocking_geometry`** | the bucket predicate at `:1116` | ⛔ **not directly callable from Python** — it needs a `PawnToFit` built from `PawnClass->GetDefaultObject<APawn>()` (`:1098`). **UNVERIFIED whether any Python path reaches it.** If not, report `UNAVAILABLE` — **do not substitute a proxy and call it the bucket.** |
| `find_teleport_spot` | the bucket-B predicate at `:1120` | same caveat. Same rule. |
| **the bucket it lands in** | derived from the two above | **`unoccupied` / `occupied` / **`neither`**.** A third bucket exists — `:1124` drops it — and §5.4 says that matters. |
| ⛔ **`UnOccupiedStartPoints.Num()`** | derived: count of starts in the `unoccupied` bucket | **this is the die's face count.** `2` today. **If it is ever `0`, `:1128` skips the roll entirely and `:1132` rolls `OccupiedStartPoints` instead — a different array with a different size.** |

### 5.4 The `neither` bucket is why the probe must exist even after a GameMode fix

`:1124` has no `else`. A start that is neither un-encroaching nor teleportable **vanishes** —
it is in neither array and can never be chosen. So a level can *author* two starts, *log* two
starts in a census, and still have `UnOccupiedStartPoints.Num() == 1` or `0`. **Nothing in the
current evidence base can distinguish that**, because every park log's `player=(…)` shows a pawn
*did* spawn and a spawned pawn is exactly what you cannot see when there is none.

⛔ **The park's own `floor_under` data makes this a live risk, not a theoretical one.**
`w13_park_census.json` reports for `PlayerStart_1`: `floor_under_n = 1`,
`floor_under_zmax = 7.1` — **exactly one slab under it**, the ground, at `7.1`, while the start
itself is at `124`. And for `PlayerStart_0`: `floor_under_n = 5`, but `floor_under_zmax =
11196.9` — ⛔ **that is a tree-trunk AABB (`AAA_DeadTrunk_02`, `z_top = 2627.0` /
`11196.9`), not a floor.** So `PlayerStart_0`'s floor reading is **contaminated**, and the
probe must report the floor as a **list with labels**, never as a single `z`. `w13_park_census.py:179`
already carries the label; anyone summarising it to a scalar will get this wrong.

### 5.5 ⛔ LOAD ONCE — and never swap worlds inside a tick callback

`run_level_pie.ps1` already loads once (`:173` `load_level`, `:175` `get_current_level`,
`:177` refuses on mismatch). **The probe must do the same and must not reload.**

> ⛔ **The measured cost of swapping:** `homecol_pie.py:9-14` records
> `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"`, which killed the
> run meant to verify the fix. **One load, one world, one census pass.** `w13_park_census.py:1`
> states it as its first line of doctrine — *"ONE pass, ONE level, no world swapping"* — and
> its output is the §3.1 receipt that this whole file rests on. **Follow it.**

### 5.6 The three-way map assert, on the loaded world

`w13_park_census.json` carries **four** agreeing fields and the pattern should be kept verbatim:

| Assert | Field | Value on the park receipt |
|---|---|---|
| 1 | the object `load_map` handed back — `.get_name()` | `L_ParkNight` |
| 2 | the **editor** world the level library sees — `.get_name()` | `L_ParkNight` |
| 2b | that world's `.get_path_name()` | `/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` |
| 3 | the **loaded object's own** `.get_path_name()` | `/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` |

⛔ **Assert 1 is the one that matters** and it is the one most often skipped: `EditorStartupMap`
is the park, so **the editor boots the park regardless of what the script believes**
(`Config\DefaultEngine.ini:3`). `run_level_pie.ps1:4-13` records the measurement — passing the
map on the command line is silently ignored, "the Factory path appeared in the log only inside
the commandline echo", and `get_current_level` returned `L_ParkNight`.

**Plus the engine's own PIE-copy line**, which is the only assert that proves the *PIE world*
exists rather than the editor world: `run_level_pie.ps1:197` polls for
`UEDPIE_0_<MapName>`, and `get_current_level` alone proves the editor world and nothing else
(`:188-192`). **A probe that reads starts before that line exists is reading the editor world.**

### 5.7 The probe's output shape

One JSON, one file, written once, at the end. Minimum keys:
`map_requested` · the four assert fields · `playerstarts_total` · `census_counts{c1,c2,c3}` ·
`wrong_control_hits` · `unoccupied_num` · `occupied_num` · `neither_num` · `starts[]` (the §5.3
records) · `read_only: true` · `errors[]`.

⛔ **`wrong_control_hits != 0` ⇒ abort and report. Do not emit a `bucket` field at all.**
And **never a bare `except: return None`** around any read — AGENTS.md §2.5 already records
that pattern turning a crash into a silent "unreadable" 80 lines later. **A swallowed
exception in this probe would produce exactly the `d0fe322` incident again.**

---

## 6. Receipts at risk vs recoverable — the cost that decides whether this is worth doing

### 6.1 Non-reproducible **while the spawn is a coin flip** (the honest count)

| Receipt | n | Why |
|---|---|---|
| `eyes_gate/gate_parknight_*` | **4** | Framed at hand-picked poses 4.6–13 m from either spawn. **Unaffected by the roll** — they were never player views. But they are also **not evidence about the player's view**, so they cannot be re-used to close §5.2 of this file either. They are *reusable for what they measured* (the level is dressed and lit) and *not reusable for what they were read as* (does the ground read from the player's eye). |
| `cutscene_camcut_pie/L_ParkNight_CS_01_Gate_cut_*` (tracked) | 2 | Camera is the pawn's real view, **but only because `result_L_ParkNight.json` records which pawn.** Re-runnable → reproducible. |
| `cutscene_camcut_pie/after_w5/L_ParkNight_*` (tracked) | 2 | same |
| `committed_w5/CS_01_Gate_COMPOSED_*` (tracked) | 2 | derivatives of the above; reproducible transitively |
| `CONTROL_captureTransform_levelviewport.png` | 1 | ⛔ **not reproducible and not intended to be** — it is explicitly a CONTROL (`run_camcut_pie.ps1:286` "it is NOT the framing receipt", `:290`, `:318` "LEVEL EDITING VIEWPORT, not the cut"). **Its camera is a hardcoded constant by design. Do not "fix" it; deleting the label is what would break it.** |
| `cutscene_w10_vantage/*` | 21 | A camera **search grid** at `z=415`. Reproducible by re-running the search; its output is a *recommendation*, not a view. Not at risk, and not evidence about the player's view either. |
| `eyes_face_truth_f1`, `_g2`, `face_v43`, `eyes_emissive_ladder`, `eyes_flicker_*`, `face_yaw_correction`, `cloth_w9/w10` | **~160 tracked** | Framed at the **antagonist's** spawn `(−2500,1500,116)` or on the mesh. ⛔ **The antagonist's spawn is a separate die roll** — `BP_Threat`'s placement — so strictly these are also non-reproducible. **But they were never meant to be player views**, so this is a non-issue: they answer material questions about the face and the cloth. **Listed for completeness, not as a defect.** |

**The honest count of receipts rendered from a position the game put the player in:
6 of 245 (2.4 %).** The count rendered from a position the game did **not** put the player in:
**239 of 245 (97.6 %)**, of which **4** carry the park's "greybox?" verdict.

### 6.2 Becomes reproducible once the spawn is deterministic

| Once… | these become reproducible |
|---|---|
| a `GameMode::ChoosePlayerStart_Implementation` override (or a single start, or a `PlayerStartPIE`) picks the same start every run | the **6** cutscene frames, **and** every future `take_high_res_screenshot` receipt — which is the *only* instrument that was ever going to answer "does the park read from the player's eye" |
| the probe in §5 runs once and its `starts[]` is committed | the **claim** that `PlayerStart_1` is 740 W / 2940 N of the walls, and that `PlayerStart_0` is on the apron — **today both are prose in `art_pass_park_v2.py:125-129` with no actor-level receipt attached** |
| `run_level_pie.ps1` asserts and prints `spawn_source` + `spawn_start` + `spawn_label` (§4.5) | **every** future render receipt in the project becomes self-describing. A PNG with no camera in its sidecar is currently indistinguishable from a PNG whose camera was invented. |

### 6.3 What it costs, stated as the decision

- **1 probe** (one script, one editor load, read-only, ~1 file out).
- **1 fix** in `run_level_pie.ps1` plus the same assertion in its 4 siblings — because ⛔ **fixing
  only `:279` leaves 4 other sites hardcoding the same literal**, and `w6_home_night_quiet.ps1`
  hardcodes the *park's* camera for a *Home* night.
- **1 re-run** of the park cutscene capture to regenerate the 6 player-view frames.
- **The engine lane's GameMode change** — out of scope here.

**The finding that makes it cheap: the defect has produced zero false evidence.** `cut_*.png`
= 0. The one image at the hardcoded camera is a labelled CONTROL. **This is not a retraction
that invalidates prior work — it is a gate that was never installed.** That is a much easier
thing to fix than a wrong receipt set, and it should be said plainly rather than dressed up.

---

## 7. UNVERIFIED register

Everything I could not measure without running the editor, the build, or the game.

| # | Item | Why unverified | What would settle it |
|---|---|---|---|
| U1 | Which start is **INTENDED** | Two actors, two labels, no tag, no doc naming a winner. `art_pass_park_v2.py:125-129` argues for `_0` (apron is "the most-travelled, most-seen ground") and `PlayerStart_1`'s own label `PlayerStart_PIEGate` argues for `_1`. | **LO's call. This is a design decision, not a measurement.** |
| U2 | `player_start_tag` on any start | never read by any script on disk | §5.3 probe |
| U3 | `EncroachingBlockingGeometry` / `FindTeleportSpot` from Python | need a `PawnToFit` from `PawnClass->GetDefaultObject<APawn>()` (`GameModeBase.cpp:1098`); no Python path known | §5.3 probe. **Report `UNAVAILABLE`, never a proxy.** |
| U4 | `UnOccupiedStartPoints.Num()` at runtime | needs C++ or a faithful reimplementation; §5.4 shows the derived number can be wrong | §5.3 probe |
| U5 | Whether `PlayerStart_1` / `PlayerStart_0` is in the `unoccupied` bucket | `PlayerStart_1` sits 117 cm above the ground top (`124` vs `7.1`) with a capsule whose half-height is ~96 — ⛔ **which means it may well be `EncroachingBlockingGeometry == true`**, and `PlayerStart_0` is 193 cm above the ground. **If BOTH are occupied, `:1128` skips the roll and `:1132` rolls `OccupiedStartPoints` instead — a different array.** The 50/50 in §1 may not even be the array being rolled. | §5.3 probe — **this is the single highest-value unknown in this file** |
| U6 | Mechanism of the pawn's Z drop (§2.3) | two deltas, −23.7 and −99, no single reading covers both | §5.3 probe + one `get_actor_bounds` read |
| U7 | `unreal.UnrealEditorSubsystem` + `get_game_world()` reachable from Python | `get_editor_subsystem` nativisation is strict (`w13_park_census.py:226-230`) | one editor run |
| U8 | `UGameplayStatics::GetPlayerPawn` exported to Python | declared `BlueprintPure` (`GameplayStatics.h:200`); not proven for this symbol | one editor run |
| U9 | Camera of the 15 loose `Research/evidence/` root PNGs (`level_L_*`, `gate_*`, `rg*_*`, `fv_05_floor`, `checkerboard_*`, `afterlight_*`, `homedawn_walls_*`) | ⛔ **`capture_level.ps1` is PARAMETERISED — `-CamX/-CamY/-CamZ/-TgtX/-TgtY/-TgtZ` (`:19`) — and `Select-String 'capture_level\.ps1'` over all of `_staging` returns ZERO callers.** The camera was passed on a command line nobody wrote down. | **git history of the file's invocation, or `Saved\Logs` from the producing session.** Until then these 15 are **unattributable renders** — the same disease as `cut_*.png`, one layer worse: no script, no parameters, no receipt. |
| U10 | Park floor `z` — **7.1 or 20?** | census AABB top `7.1`; `eyes_gate_2026-10-01.md:42` says `z=20` and cites a pie log. Two receipts disagree. | read `Saved\Logs` or re-measure. **Not resolved here.** |
| U11 | `PlayerStart_0`'s "250 cm inside the chain fence" | measured ~96.6 cm from `AAA_Chain_06`'s inner face, ~100 cm from its centre | re-read the fence AABBs. **Not resolved here.** |
| U12 | `(700,400,334)` on `L_HomeDawn` — matches neither authored start | `GameplayTowerTests.cpp:884-885` hardcodes Tower's starts; Home's authored starts are `UNVERIFIED` | §5.3 probe on Home |
| U13 | `(16388,554,−429330)` — a pawn at **z ≈ −429 km** | `pie_L_TowerNight_205717.log`. Free-fall garbage or a real spawn defect | §5.3 probe on Tower |
| U14 | The other 14 single-occurrence `player=` triples (`(3908,554,62)`, `(−5121,4400,101)`, `(−6462,4400,−442)`, …) | one line each, no context read | not chased — out of the park's scope |
| U15 | Whether `capture_eyes_gate.py`'s park poses will still be the same | the script is **2499 lines** and poses may have been edited since 01.10 | re-read at run time |

---

## 8. Pointer errors found in the material I was handed

Recorded because a wrong pointer reads as verification, which is how the anim-thrash line
survived one round.

| I was told | Measured this session | Verdict |
|---|---|---|
| `GameModeBase.cpp:1130` picks the die roll | `GameModeBase.cpp:1130` is exactly `FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];` (file is 1467 lines) | ✅ **correct** |
| `GetPlayerStartRating` does not exist in 5.8 | **0 hits** in `Engine\Source\Runtime\Engine` | ✅ **correct — and now measured, not inherited** |
| the engine source is not on this machine (`UNVERIFIED` in AGENTS.md §2.4) | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Private\GameModeBase.cpp` **exists** | ⛔ **the marker is stale; this lane retires it** |
| `L_TowerNight` has 2 hardcoded starts at `GameplayTowerTests.cpp:884-885` | `:884-885` are `{ "PlayerStart_0", 300.0f, 350.0f, 0.0f }, { "PlayerStart_1", 0.0f, 400.0f, 90.0f },` | ✅ **correct** |
| `art_pass_park_v2.py:126` claims `PlayerStart_0` is at `z=200` | census reads `loc = [2100.0, −2100.0, 200.0]` | ✅ **confirmed by a second instrument. The "UNVERIFIED" caveat is retired.** |
| `art_pass_park_v2.py:125-129` says `_0` is deliberately outside the walls on the apron | `:126` "(2100,-2100,200)… Both are OUTSIDE the walls, on the asphalt apron, 950 cm south of the south wall" | ✅ **correct — recorded as OPEN, not resolved (U1)** |
| `.gitignore` is 189 lines, `*.png` at `:143` | 189 lines; `:143` is `*.png` | ✅ **correct** |
| the park floor is `z ≈ 18–20` | census: `7.1` | ⛔ **disagrees (U10)** |
| `PlayerStart_0` is 250 cm inside the chain fence | ~97–100 cm | ⛔ **disagrees (U11)** |
| "every park `CaptureViewport` render frames a position the player never occupies" | `cut_*.png` count **0**; the camera's XY **is** `PlayerStart_1`'s | ⛔ **over-claim. The defect is latent, not falsified (U9-adjacent, §3.2)** |

---

*W14-8 · 2026-10-06 · read-only · one file written · no build, no editor, no `Source/`, no
`Content/`, no `Config/`, no `_staging/`, no `AGENTS.md`, no existing Research file touched.*