# W18 RECEIPT — UE 5.8.3 engine implementor, 2026-10-08

HEAD `a284cc8`. BP_Threat SHA256 **at start and at end** =
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B —
**unchanged** (`_staging/w18_save.json` asserts it before *and* after the save).

**Editor access note.** No `unreal_*` MCP tools are exposed to this session, as in
W17. Toolsets were reached over raw streamable HTTP on `127.0.0.1:8000`
(`_staging/build/w17_mcp.py`). The live editor was **never killed and never
rebuilt**, and `load_level` was used once per assertion block rather than per
actor.

---

## JOB 1 — the lamps: **UPRIGHT**, and the count in the paperwork is wrong twice

### Verdict

**UPRIGHT.** All four surviving lamp housings stand vertical, and the census's
"toppled" reading is a **pitch**, proved to 0.090 cm over 22 observations — the
sweep lane was right about the geometry and wrong about what that implies for the
shipped map.

### ⛔ The count is 4 upright lamps, not 11

This is the finding that matters most and it is **not** in any prior document.
W17's receipt asserts both "yaw = (37·i) mod 360 for **11 of 11**" and "7 wall
lamps mounted". Those two statements cannot both be true, and neither can the
brief's "11 `AAA_Lamp_*` housings".

Measured live, in one enumeration, transform **and** bounds on the same object:

| Actor | rot (roll, pitch, yaw) | scale | z-span cm | mesh |
|---|---|---|---|---|
| `AAA_Lamp_01` | 0 / 0 / **37.0** | 1.808318 | **699.920** | `SM_Park_Lamp` |
| `AAA_Lamp_02` | 0 / 0 / **74.0** | 1.808318 | **699.920** | `SM_Park_Lamp` |
| `AAA_Lamp_03` | 0 / 0 / **111.0** | 1.808318 | **699.920** | `SM_Park_Lamp` |
| `AAA_Lamp_04` | 0 / 0 / **148.0** | 1.808318 | **699.920** | `SM_Park_Lamp` |
| `AAA_Lamp_05` | 0 / 0 / 180 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_06` | 0 / 0 / 180 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_07` | 0 / 0 / 180 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_08` | 0 / 0 / 0 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_09` | 0 / 0 / 0 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_10` | 0 / 0 / −90 | 1 | 42.990 | `SM_industrial_wall_lamp` |
| `AAA_Lamp_11` | 0 / 0 / 90 | 1 | 42.990 | `SM_industrial_wall_lamp` |

**Only `AAA_Lamp_01..04` are the 7 m street-lamp housings** the brief is about,
and only those 4 satisfy `yaw = (37·i) mod 360` — checked independently:
**4 of 11 match**, and the 7 misses are exactly the 7 wall sconces, which is
W17's own JOB 2 output. They are a *different asset on a different actor* reusing
the label: `SM_industrial_wall_lamp`, local box 27.34 × 14.04 × 43.0 cm at scale
1, mounted flat on the wall at z 148.5…191.5. They are correctly oriented and are
**not toppled and never were** — a wall sconce is supposed to be horizontal-ish.

Receipt: `_staging/w18_lamp_reading.json`, arithmetic in
`_staging/build/w18_lamp_arith.py`, the count audit in
`_staging/build/w18_selfcritique.py` (block A3).

### The arithmetic that settles upright vs toppled

`SM_Park_Lamp`'s own local box, read from the asset this session:
**X 70.4336 · Y 38.6493 · Z 387.0555 cm**, × actor scale **1.808318**.

- **upright** predicts a world z span of `387.0555 × 1.808318 = ` **699.920 cm**
- **toppled** predicts `70.4336 × 1.808318 = ` **127.366 cm** (lying on X)
  or `38.6493 × 1.808318 = ` **69.890 cm** (on Y)

Measured: **699.920** on all four. Residual against upright **0.000 cm**; against
toppled **572.554 cm**. And the full three-axis prediction matches the measured
AABB to **0.0008 cm** on every lamp — so the live rotation and the live bounds are
one state, not two measurements that happen to coexist.

The span routine is gated against direct 8-corner rotation over **150** roll/pitch/yaw
combinations: worst error **0.000000000 cm**, asserted before any verdict line
prints.

### ⛔ Both lanes were right about different things, and neither described the shipped map

| | W17 (live, this session re-measured) | Census (`w13_park_census.json`) |
|---|---|---|
| `rot[0]` = 37·i means | **yaw** | **pitch** |
| lamp 01 AABB z span | **699.92** | 635.60 |
| fits its own rot to | 0.0008 cm | **0.090 cm** |

The census is **internally consistent and correct about itself**: fitting its
AABBs with `rot[0]` as **PITCH** gives 0.090 cm; as **ROLL** gives **630.6 cm**; as
**YAW** gives **618.5 cm**. Only pitch fits, by two orders of magnitude — so the
sweep lane's offline fit is confirmed, and `w13_park_census.py:70-71`
(`r3(v) = [v.pitch, v.yaw, v.roll]`) is the reason.

And the census matches the live map on everything else: **22 of 22** non-lamp
actors agree to **≤ 0.09 cm** (`_staging/w18_census_control.json`) — 12
`AAA_Cover_*`, 4 `AAA_Chain_*`, 4 `AAA_WallMoss_*`, `SM_Gazebo`, `SM_Carousel`. So
it is a faithful reading of *a real editor state of this same map*, and the
disagreement is confined to the 11 lamps.

**But it is stale, and here is the proof that does not depend on any inherited
claim:** the census's lamp *locations* no longer match the map. `AAA_Lamp_05..11`
sit **170 cm** away from where the census recorded them (live y 1460 vs census
1500; live z 170 vs census 0). **4 of 11** locations match, and the 7 that do not
are exactly the 7 that W17's JOB 2 moved. A file that disagrees with the current
map on 7 of the 11 actors' positions cannot be a description of the current map,
whatever it says about their rotations.

So: **the census describes a pitched state of 11 lamp housings; the shipped map
carries 4 upright housings plus 7 wall sconces.** Neither dataset is two different
objects — they are two different *rotation states of the same actors at the same
11 locations*, which is the signature of the arg-order bug at
`art_pass_park_v2.py:1695` (`unreal.Rotator(entry["pitch"], entry["yaw"],
entry["roll"])`, positional into `(roll, pitch, yaw)`).

### ⛔ No fixing done, and one correcting record is owed

Nothing was written to the level for JOB 1. The map is upright already; writing to
it would have been manufacturing work.

**Commit `a284cc8`'s message states a defect that is not in the shipped map.** It
says "all 11 lamp housings are toppled by a Rotator argument-order bug". The
shipped map has **4** upright housings, and `Research/park_lamp_mount_plan_2026-10-07.md`
— committed in that same commit — is built on census rows that describe neither the
shipped map nor, for 7 of 11 actors, the right positions. ⛔ That commit needs a
correcting record; the `Rotator` bug at `art_pass_park_v2.py:1695` **is real and
still latent** (verified at source), so a future run of that script recreates it.

### ⛔ An instrument of mine that was wrong, recorded because it nearly was not

I first tried to settle "was the pitched state ever on disk" by byte-scanning the
`.umap` for the 37·i quaternions in all three axis orders. It returned **0 hits in
all three files** — including for the working map, whose live read *proves* those
rotations are in it. My positive control (a deadbeef sentinel) passed, because a
sentinel can never appear. **A negative-only control proves nothing**, and a zero
from a broken instrument looks exactly like a clean negative. The scan is
**retracted**; no conclusion in this receipt rests on it. The `UNVERIFIED`
question it was meant to answer — whether the pitched state ever reached disk —
remains open, and the census being untracked is why nothing on disk can settle it.

### Eyes

`_staging/w17_evidence/02_spawn_toward_park_shot.png` and `J3_M_spawn_final_shot.png`
read with the `read` tool: vertical posts with lit globes standing on the ground,
a row of them along the back wall. Consistent with 699.92 cm upright AABBs.

---

## JOB 2 — ⛔ **NOT RUN.** The instrument destroys the editor this lane was told to keep

No frame was counted, no filmres change was applied to a run, and **no revert was
performed or needed.**

**The blocker is concrete and I am not going to work around it silently.**
`_staging/w16_cs03_sweep.ps1` is the designated instrument and it is the only way
to reach the probe:

- `:115` — `Get-Process UnrealEditor, UnrealEditor-Cmd | Stop-Process -Force`,
  immediately after which `:188` launches a **second** editor.
- `:328` — the same `Stop-Process` again, to tear that editor down.

The brief's first instruction is "do NOT kill it", and the editor holds work that
is not on disk. There is **no attach mode**: the param block (`:60-67`) offers
`-MapName -NightSeconds -WindowSeconds -SampleGap -Quick -NoCaptureTransformControl`
and nothing that reuses a running editor.

**Why I could not substitute another route.** The probe needs to run *inside* a
ticking editor, because it drives a slate post-tick callback (`-ExecutePythonScript`
kills the editor — W16's own header documents this at length). Over MCP I
enumerated the full tool list for a console-command or script-execution tool and
found **none**; the one scripting surface, `ProgrammaticToolset`, has a sandbox
limited to `{datetime, re, copy, json, time, math}` with **no `unreal` module**
(verified: `get_execution_environment` returns exactly that set). So there is no
`StartPIE` + "run this probe" path from where I sit.

⛔ **What I deliberately did not do.** I could have approximated the frames with
`CaptureViewport`, which is reachable. I did not, because the brief names that
instrument as the source of **two prior wrong conclusions** — its lens is far wider
than the cine camera's settled 37.225 mm, and I cannot read the lens from here to
correct for it. Producing a plausible-looking contact sheet from the instrument the
brief explicitly distrusts would be the exact failure mode this project keeps
paying for. **Reporting an undecidable bar as undecidable is the honest result.**

**The filmres change is staged and inert.** `_staging/w18_cs03_sweep_config.json`
is a copy of the W16 config with **only** `shot_w`/`shot_h` changed `1280×720` →
**640×360**, plus two comment fields recording that it was not consumed and why.
Same map, same cutscene, same 11.0 s cut, same 45 s window, same 420 s night, same
0.30 s sample gap. When an editor relaunch is authorised: copy it over
`_staging/w16_cs03_sweep_config.json` (hardcoded at `:72`, rewritten at `:144`).

**Revert status: not triggered.** The revert trigger fires only "if nothing reaches
the bar". No bar was evaluated, so no revert is due — and importantly **no cutscene
key was authored**, so there is nothing to restore. HEAD still carries its four
keys at `(1550, 60, 415)` and no `aim_locked` was dropped. The five keys at
`(1300, 120, 415)` and `aim_locked` were left exactly as I found them, so the
hand-restore the brief warned about **did not arise**.

---

## JOB 3 — ✅ **BLOCKER NAMED AND FIXED: `AAA_Treeline_05`, by the engine's own verdict**

`PlayerStart_0` was **never moved**. The blocker was moved, and only after its
destination was proven clear.

### `pawn_fits=0` is real, and W17's tree move was not enough

Reproduced on a fresh PIE spawn this session
(`_staging/w18_ps0_night.log`, the W17 log copy):
`NightWithGrandpa.log:6458` — `playerstart candidate label=PS_Ignat
name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) … pawn_fits=0`.

### The experiment that names it

The offline instruments all failed here, and I record that because each failure
would have produced a confident wrong answer:

- **`find_actors`'s `bounds` is an AABB test, not a collision query.** It returns
  `AAA_Treeline_05` for the capsule box, and that box computes to **218 cm below**
  the tree's own local mesh bounds. It is proved to be AABB-shaped by the floor:
  `SM_Ground_Park` appears at probe z=0 and z=50 and vanishes at z=100, which is
  exactly its AABB top edge (world z 7.13). A hit is not evidence of a collision.
- **`trace_world` is dead in this park.** Its positive control — a vertical trace
  2000→0 onto the floor, which must hit — returned `None`
  (`_staging/w18_ps0_trace.json`).
- **My own local-frame transform was wrong twice.** First the `w2l`/`l2w` pair was
  not an inverse pair, caught by the round-trip gate at **1829 cm**. Then the
  corrected pair was *self-consistent but still not the geometric inverse*, caught
  by a mesh-box-vs-engine-AABB check disagreeing by **729 cm** in x while the
  spans agreed to 0.02 cm. ⛔ **A round-trip gate proves self-consistency, not
  correctness** — only the cross-check against the engine's own AABB caught it.
- **My candidate-elimination test was unsound.** "0 of 8 capsule-AABB corners
  inside the mesh" is *not* a proof of non-overlap; a capsule can pass through a
  box with all 8 corners outside it.

So the question was settled by **experiment on the engine**, which is the only
instrument left: move `AAA_Treeline_05`, start PIE, read `pawn_fits`.

**Destination proven empty first**, with a capsule-shaped box and bracketing
controls (`_staging/w18_ps0_experiment.json`):

- positive control — the tree's own column: `['AAA_Treeline_05']` ✅
- negative control — `PlayerStart_1`, engine-measured `pawn_fits=1`: `[]` ✅
- destination column `(-1900, -3000)` at spawn height: `[]` ✅

(`SM_Ground_Park` is excluded from these: the park floor is a 20 cm slab at z≈0
and no 164 cm capsule standing at z=200 touches it. Two earlier versions of this
check used a 200/300 cm box and a z=0 probe and their negative control returned the
floor — a control that fails for a reason unrelated to the thing under test is a
broken control, and it stopped the move.)

### Result — the engine flips the verdict

```
before : [00.10.35] name=PlayerStart_0 … pawn_fits=0  centroid=(-33.5,-36.0)
after  : [00.28.59] name=PlayerStart_0 … pawn_fits=1  centroid=(-44.4,-37.7)
after  : [00.28.59] playerstart SELECTED label=PS_Ignat name=PlayerStart_0
```

ⓘ **The gate start is now the ship pick.** `engine_would_have_picked=PlayerStart_1`
and the rule selects `PlayerStart_0`, so the park's authored apron spawn finally
hosts the pawn and the game's own preference override is no longer needed. The
centroid moved `(-33.5,-36.0) → (-44.4,-37.7)`, the expected shift from moving one
tree 3150 cm in x and y; `authored_meshes=289` is unchanged, so nothing was added
or removed.

The move is **kept** and the level was **saved**:
`_staging/w18_save.py`, explicit package path `/Game/GrandpaNight/Maps/L_ParkNight`
— never the empty-list "save all dirty", which could have written BP_Threat.

**Level bytes:** 670 178 → **670 033 B**, SHA256 `9674409A…` → `0DFB90C8…`.
**BP_Threat before and after:** `109DEDAC…C43C4D3D`, 77 735 B, **unchanged** —
asserted in the script, so the save could not have silently passed had it moved.

⛔ **Not verified from a fresh process.** W17 verified its own save by killing and
relaunching the editor; I could not, so the fix is proven in the live editor
*before* the save plus a successful save whose bytes changed. That is a weaker
chain than W17's and I am not going to describe it as equivalent.

---

## Self-critique

Run as `_staging/build/w18_selfcritique.py`. The attacks that **landed**:

1. **A1** — the census is stale: 7 of 11 lamp locations are off by 170 cm, and
   those 7 are exactly the ones W17 moved. This is the load-bearing proof and it
   was not in W17's receipt.
2. **A3** — "yaw = 37·i for 11 of 11" is **false**; it is 4 of 11. W17 asserted
   both that and its own JOB 2 output, which are mutually exclusive.
3. **A4** — lamps 05–11 are a different asset (`SM_industrial_wall_lamp`), so
   "11 housings" is 4 housings and 7 sconces.
4. **The retracted byte scan** (§JOB 1) — a negative-only control that would have
   supported a false claim about disk history.

The attacks that **did not** land: **A2** — the census's `rot[0]` cannot be a roll
(630.6 cm residual) or a yaw (618.5 cm); only pitch fits, at 0.090 cm. **A5** — the
mesh box × scale reproduces the measured AABB to 0.0008 cm, so the mesh and scale
are the real ones.

**What I would attack next.** JOB 1's open question is whether the pitched state
ever reached disk; that needs a correct binary instrument (or a UE-side dump), not
another guess. JOB 3's open question is whether the save survives a fresh editor
process, which needs a relaunch this lane was not given.

---

## Final state

| | |
|---|---|
| BP_Threat SHA256 start **and** end | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B — **unchanged** |
| `L_ParkNight.umap` | **modified and saved** (JOB 3), **not committed**; `git status` shows `M` on the `.umap` and **nothing** on BP_Threat |
| `PlayerStart_0` | **never moved** — (2100, −2100, 200) throughout |
| `AAA_Treeline_05` | moved (1250, −2500, 0) → (−1900, −3000, 0); rotation and scale carried unchanged |
| Editor | **never killed, never rebuilt** (PID 163292, up since 2026-10-07 19:09) |
| Commits | **none.** `git add -A` never run |
| Owned paths written | `_staging/w18_*` (new), `_staging/w18_RECEIPT.md`, `Content/GrandpaNight/Maps/L_ParkNight.umap` |
| Untouched as instructed | `GDD.md`, `AUDIO_SOURCES.md`, `BUILD_REPORT.md`, `docs/**`, `AGENTS.md`, `README.md`, `Content/Art/**`, `Content/GN_Character/BP_Threat.uasset`, `GNMenuSystem.*`, `art_pass_park*.py`, `author_cutscenes.py`, `w16_cs03_sweep.ps1`, `w16_cs03_sweep_config.json`, `_staging/w16_pie/**` |
| Not written, by design | no cutscene key, no `aim_locked`, no `L_HomeDawn` edit |

### The one thing a reader should take away

**The lamp headline was wrong about the number, and the census that produced it is
untracked and stale — but it is not garbage.** It is a *correct* measurement of a
pitched state that the map does not ship, and it is right that
`art_pass_park_v2.py:1695` has a live arg-order bug: its lamp rows fit a pitch of
37·i to 0.090 cm where a yaw fits to 618 cm. What it does not describe is the
shipped map, which carries **4** upright 7 m housings and **7** wall sconces under
the same eleven labels. Anyone who "fixed" the map to the census's numbers would
have toppled four working lamps and broken seven mounted ones.

And the defect the paperwork has been chasing for two sessions — a player start
that cannot host a pawn — **was real, was still open after W17, and is now closed
by the engine's own verdict**: move `AAA_Treeline_05`, and `pawn_fits` flips 0→1
and the apron start becomes the ship pick.