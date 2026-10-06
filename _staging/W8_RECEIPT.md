# W8 RECEIPT — JOB 1 (CS_03_Dawn camera) and JOB 2 (CA_GN_Cloak binding)

Lane: W8 engine implementor. Editor/engine owner for this wave.
No source file was changed. No test suite was run (per the brief's time-box).

## Protected file — hashed at start AND at end

| file | start | end | verdict |
|---|---|---|---|
| `Content/GN_Character/BP_Threat.uasset` | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D` 77,735 B | **identical** | never opened for write, never re-saved |

Also untouched: `GN_Grandpa.uasset` 77,400,936 B `099563D9…` and `CA_GN_Cloak.uasset`
1,241,042 B `02941FA8…`, both byte-identical to start. `git status` on the three Sequencers
shows them modified against HEAD, but that is W7's uncommitted rewrite which predates this lane —
this lane did not write them.

---

# JOB 1 — CS_03_Dawn

## The brief's premise is REFUTED by measurement. The remedy is already applied.

The brief states the camera "yaw is frozen at 90.0 deg across all 32 frames" and that the
`_look_at` remedy "was applied to two shots and not the third." Both halves are wrong.

- The `_look_at` mechanism is `author_cutscenes.py:652`, applied to **all three** shots through
  `build_camera()` (`author_cutscenes.py:705-724`), which rewrites every camera key's pitch/yaw
  from `_path_at(subject_path, frame/DISPLAY_RATE)`. `CS_03_Dawn` carries a 20-sample measured
  `subject_path` (`author_cutscenes.py:484-506`) and **five** keys, two of them placed *on* the
  walk (`:591` frame 167, `:593` frame 268).
- Measured over the 32 sampled cine frames of `_staging/w7_pie/result_L_HomeDawn.json`:
  **yaw spans 136.00 → 144.10 with 17 distinct values.** Not frozen, not constant.
- The frame-0 aim in that receipt is yaw **136.00**; the W7 scout candidate
  `A_pick__aim_1_hold` is yaw **135.971** (`w7_scout_candidates.json`). The shipped asset carries
  the fix.
- The `90.0` figure the brief quotes is the PRE-fix receipt, which the W7 script itself cites as
  pre-fix evidence at `author_cutscenes.py:445-447`. The confusion is between two receipts that
  both have 32 cine frames.

Receipts: `_staging/w8_cs03_offaxis.py` → `_staging/w8_cs03_offaxis.json`

## Per-frame off-axis (authored 37.5° horizontal half-FOV basis)

28 unique states (32 rows, 5 identical pre-roll samples). Worst **29.52°**, min **2.72°**,
**6/28** at or under 10°, 28/28 inside 37.5°.

| n | t | cam yaw | bearing | off-axis | dist cm | | n | t | cam yaw | bearing | off-axis | dist cm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 11.67 | 136.00 | 122.12 | **13.88** | 1273 | | 15 | 19.68 | 135.90 | 122.34 | 13.56 | 1278 |
| 5 | 13.14 | 136.00 | 124.93 | 11.07 | 1289 | | 16 | 20.20 | 135.90 | 119.53 | 16.37 | 1250 |
| 6 | 14.20 | 136.00 | 127.80 | 8.20 | 1308 | | 17 | 20.76 | 135.80 | 116.60 | 19.20 | 1225 |
| 7 | 15.04 | 136.00 | 130.59 | 5.41 | 1331 | | 18 | 21.29 | 135.70 | 116.60 | 19.10 | 1225 |
| 8 | 15.79 | 136.00 | 133.28 | **2.72** | 1357 | | 19 | 21.83 | 135.60 | 116.60 | 19.00 | 1225 |
| 9 | 16.42 | 136.00 | 133.28 | 2.72 | 1357 | | 20 | 22.42 | 135.40 | 117.80 | 17.60 | 1165 |
| 10 | 16.96 | 136.00 | 130.64 | 5.36 | 1338 | | 21 | 23.04 | 135.20 | 119.19 | 16.01 | 1103 |
| 11 | 17.52 | 136.00 | 127.80 | 8.20 | 1321 | | 22 | 23.62 | 135.00 | 120.76 | 14.24 | 1042 |
| 12 | 18.04 | 136.00 | 124.89 | 11.11 | 1307 | | 23 | 24.18 | 134.70 | 120.76 | 13.94 | 1042 |
| 13 | 18.64 | 136.00 | 124.89 | 11.11 | 1307 | | 24 | 24.70 | 134.50 | 120.76 | 13.74 | 1042 |
| 14 | 19.17 | 136.00 | 124.89 | 11.11 | 1307 | | 25 | 25.29 | 134.40 | 118.92 | 15.48 | 1097 |
| | | | | | | | 26 | 25.81 | 134.30 | 117.19 | 17.11 | 1155 |
| | | | | | | | 27 | 26.36 | 134.80 | 115.62 | 19.18 | 1215 |
| | | | | | | | 28 | 26.95 | 136.80 | 115.62 | 21.18 | 1215 |
| | | | | | | | 29 | 27.45 | 139.70 | 115.32 | 24.38 | 1151 |
| | | | | | | | 30 | 27.98 | 142.40 | 114.97 | 27.43 | 1083 |
| | | | | | | | 31 | 28.53 | 144.10 | 114.58 | **29.52** | 1016 |

## I LOOKED. Honest count, and a retraction of my own first reading.

Frames opened full-size with the `read` tool this session: **000, 008, 017, 020, 031**, plus a
contact sheet of all 28 crops (`_staging/w8_cs03_contact_sheet_wide.png`).

- **cut_020 full-size: the antagonist is plainly visible** — a dark hooded spindly figure at the
  left of frame. This **retracts** my first reading of the narrow contact sheet, which said
  "empty from n10 onward". The narrow crops missed him; the figure was there the whole time.
- **cut_031 full-size: genuinely empty** — roof deck, pergola, sky, one lit window. No figure.
- **cut_008: present but clipped** — only the upper body clears a dark beam crossing the frame.
- **cut_000: present, same beam occlusion.** **cut_017: a sliver at the left border.**

Honest per-frame count over the 28 unique states, from the wide contact sheet:

| | frames | n |
|---|---|---|
| clearly contains him | **17** | 0, 5, 6, 7, 8, 9, 10, 11, 12, 13, 18, 19, 20, 21, 22, 23, 24 |
| edge sliver / barely | 3 | 14, 15, 25 |
| **empty** | **8** | **16, 17, 26, 27, 28, 29, 30, 31** |

So the honest figure is **17/28 clearly, 20/28 counting slivers — not 32/32, and not 28/28.**
The brief's warning that every prior `N/N` was over-stated by one is right in kind and
understates it: the cone check counts 28/28 and the screen shows 17.

## THE CERTIFICATION'S FOV BASIS LOOKS WRONG BY ~2× — flagged, needs calibration

The antagonist renders roughly **twice** as far from frame centre as a 37.5° half-FOV predicts:

- n8: predicted sx 600 (40 px left of centre), measured figure centre ≈ 555 (85 px) → ratio 2.13
- n20: predicted sx 375 (265 px), measured ≈ 105 (535 px) → ratio 2.02

That implies an effective horizontal half-FOV of **≈20.7°**, not 37.5°. On that basis the worst
frame is `atan(tan(29.52°) × 2.02)` ≈ **48.6°**, i.e. *outside* even the 37.5° cone the
certification claims 32/32 against.

This is **an indication from hand-measured pixel positions on two frames, not a calibration.** It
is the single highest-value thing to confirm next, because if it holds, every cone number in
`author_cutscenes.py` (including the 2.93°/6.48° fixes on CS_01/CS_02) is ~2× optimistic.

## What JOB 1 actually needs, and is NOT done here

The mechanism is correct and applied. The remaining defect is the **vantage**, not the aim: the
camera is locked at (1300, 120, 415), south-east of the whole route and at roof level, and that
vantage is what puts a beam across the frame, clips him to a sliver, and loses him entirely for
the back third. Fixing it is a change to the camera *positions* in `author_cutscenes.py:586-598`
— the same `_look_at` mechanism, different vantage — and it needs a scout render pass
(`_staging/w7_scout.ps1`) to pick a position with line of sight, followed by a PIE night to
measure. **I did not do this: it is a second authoring pass, not a re-application of a
mechanism, and I am not claiming it done.**

---

# JOB 2 — bind `CA_GN_Cloak`

## DONE: the correct section is determined by measurement, and the bind was executed.

`w8_cloth_probe.py` → `_staging/w8_cloth_probe.json`. `GN_Grandpa` has exactly 3 material slots
and exactly one carries the cloak's material:

| slot | material | section tri | section verts |
|---|---|---|---|
| 0 | `GN_Face` | 463,536 | 360,497 |
| 1 | `GN_Metal` | 14,824 | 9,131 |
| 2 | **`GN_Cloth`** | **4,868** | **2,430** |

**The prior lane's blocker inverted the question.** Its receipt stopped with *"every one of the
3 sections in LOD 0 carries geometry, so there is no section provably free of the body"*. Epic's
Cloth panel wording is *"Apply Clothing Asset — Select a clothing asset to apply to the selected
section"*: it asks for the section that **occupies the garment**, not one empty of it. A garment
section carries the garment's geometry by construction. Section 2 is also the least risky target
by a wide margin — 4,868 triangles against 463,536 — so this does not put the silhouette at risk.

The binder already existed and is correct: `BindClothAssetToSection`
(`GNClothCollectionAuthor.cpp:3752`), verified present in the shipped binary by UTF-16 symbol scan
(`target_section`, `wrapper_index`, `clothing_array`, `engine_lookup` — an ASCII scan of the DLL
returns 0 for all of them, which is the same "prove the instrument before reporting a zero" trap).

Executed (`_staging/w8_cloth_bind.py`, receipt `_staging/w8_cloth_bind.json`):

```
BIND target_section   ok  {'lod_models': 1, 'sections_in_lod': 3, 'requested_section': 2, 'sim_models': 1}
BIND wrapper          ok  {'outer_is_the_mesh': 1}
BIND clothing_array   ok  {'array_before': 0, 'array_after': 1, 'wrapper_index': 0}
BIND bind             ok  {'bound': 1}
BIND failures: 'GetSectionClothingAsset(0,2) is NULL after a successful BindToSkeletalMesh, so
                the garment will NOT render even though the array holds 1 entries.'
```

Three API facts, each measured by a failure first: the Python-visible signature is **five**
arguments (the sixth, `FString& Failures`, is an out param the bridge drops); it returns a
**tuple**, not a struct; and `MeshClothingAssets` is `VisibleAnywhere`, which is why Python can
read `clothing_assets_in_array` and never write it.

## BLOCKED: the binding does not resolve, so nothing was saved and nothing is claimed

`BindToSkeletalMesh` returned **true** and the wrapper entered the array, but the engine's own
lookup `USkeletalMesh::GetSectionClothingAsset(0, 2)` returned **NULL** after `Mesh->Build()`.
`section_resolves` stayed `0.0` on all three sections.

The binder behaved correctly and **refused to save** — `GN_Grandpa` is byte-identical at
77,400,936 B, so there is no half-written garment on disk and `BP_Threat` has no dangling
clothing reference to inherit.

Two independent blockers to clearing this, and I cleared neither:

1. **The engine lookup returns NULL.** Per `GNClothCollectionAuthor.h:309-312` the binding is an
   `FGuid` on the section, read back through `LODRenderData → RenderSections → ClothingData.
   AssetGuid`. `BindToSkeletalMesh` reports success while that guid does not reach the render
   sections — most likely `Mesh->Build()` is not re-copying the source-section clothing data into
   render data, so the lookup consults render sections that predate the bind. Fixing it means
   C++ in `GNClothCollectionAuthor.cpp` (which this lane owns) plus a rebuild. **Not done.**
2. **No render is possible.** The editor now **stalls at frame 0 on every launch** and never
   executes `-ExecCmds`; a trivial one-line Python script also produced nothing. Measured: a
   working boot reaches frame `[13]` with 3,239 log lines, a stalled one stops at frame `[0]` with
   2,894. Nothing under `Config/` or `Content/` changed, no orphan processes or lock files exist,
   and the only boot that works is `-nullrhi`. `-nullrhi` is how the bind above was executed — and
   it has no rasterizer.

So per the brief's "no render, no claim": **I am not claiming the cloak is visible, because I
could not produce a single frame of it.** The section is settled, the binder runs, and the
binding is refused by the engine at the last step.

I also did not run the sanctioned `_staging/rebuild_and_launch.ps1`: the editor stall is in RHI
init, and a rebuild would have compiled `GNAudioDirector.cpp`/`.h`, which another lane has dirty
and in flight (`M` in `git status`, mtime 02:00-02:01, not mine).

---

## Build status

**No C++ was changed by this lane, so no build was required and none was run.** The shipped
`UnrealEditor-GrandpaNight.dll` (2026-10-06 01:00:22) is newer than `GNClothCollectionAuthor.cpp`
(00:58:48) and its binder stages were confirmed present by symbol scan.

## Test suites

**Not run**, per the brief's time-box. No source that the suites exercise was touched.

## Files this lane wrote

All under `_staging/` (owned): `w8_cs03_offaxis.py`/`.json`, `w8_cs03_presence.py`/`.json`,
`w8_cs03_contact.py`/`_wide.py`, `w8_cs03_contact_sheet.png`, `w8_cs03_contact_sheet_wide.png`,
`w8_cs03_plate.png`, `w8_cs03_presence2/3.json`, `w8_cloth_probe.py`/`.json`,
`w8_cloth_spawn.py`, `w8_cloth_bind.py`/`.json`, `w8_alive.py`, `w8_run_py.ps1`, `w8_cloth.ps1`,
`w8_cloth_run.out`, `W8_RECEIPT.md`, plus the `w8*.log`/`.copy` engine logs.
