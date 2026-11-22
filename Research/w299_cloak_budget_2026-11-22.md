# w299 — the v4 cloak: the garment was right, the cloth budget was wrong

**Date:** 2026-11-22 · **HEAD at start:** `432b579` · **Lane:** shape/import + the sim regression it exposed
**Receipt for:** the v4 garment import, the cloth re-author, the MaxDistance repair, two test repairs, the Shipping archive.

---

## 1. The one-sentence finding

The v4 garment imports and looks like a cloak **the moment the cloth solver is taken out of the
picture**; the solver then collapsed it into a narrow plank, and the cause was a single number —
`MaxDistance` high **100 cm** instead of **12** — that the C++ authoring default had silently
restored during the re-import.

---

## 2. What was measured, in the order it was measured

### 2.1 The garment itself (Blender, `_staging/w299_mats.py`)

`_staging/w294_v43_v4.fbx` → 26 273 verts / 41 166 polys, and the faces land in the slots they
belong in:

| slot | faces | z range (cm) | what it is |
|---|---|---|---|
| `GN_Cloth` | **32 449** | **12.73 – 181.87** | the garment, hood included |
| `GN_Metal` | 7 760 | 0.00 – 174.55 | the endoskeleton |
| `GN_Face` | 957 | 151.45 – 173.82 | the face plate |

⛔ **This kills a plausible diagnosis before it is written down.** The cloak renders near-white
while `GN_Cloth`'s albedo measures 25/255 (dark), and the obvious explanation — "the garment's
faces are in the wrong slot, so it is drawing with the pale face material" — is **false**: the
garment owns the `GN_Cloth` slot outright, 32 449 faces of it, spanning the whole figure. The
white is therefore the **material**, not the mapping, and that is a separate defect (§6).

### 2.2 The sim sheet (regenerated from the garment)

`gen_cloak_cloth_sim_from_cape.py` → **5 198 verts / 9 258 tris**, 1 component, 39/39 checks,
z 12.728..144.002 cm. The sidecar `_staging/geo/GN_CloakCloth_sim.pin.json` was rewritten with
it (744 696 B, `verts_used 5198`, `tris 9258`, `boundary_edges 1142`), and the asset's own
authoring census read the same pair back — source, sidecar and import all agree.

### 2.3 The regression, and it was three independent instruments saying one thing

The w296 chain re-authored the cloth, and `ApplySimulationConstraints` ran with its **C++
defaults**: `MaxDistanceHighCm = 100.0f` (`GNClothCollectionAuthor.cpp:585`) and
`HemMaxDistanceCm = 60.0f`. That is the configuration `ApplyClothMaxDistance`'s own contract
calls the defect — *"a hem vertex could sit a metre from its animated position"*.

**Instrument 1 — the suite.** 262 found / **258 Success / 4 Fail**, against a baseline of
262 / 261 / 1. Three new reds, all cloth, and the budget test named the number outright:

```
lod 0: 'MaxDistance' high is 100.00 cm, outside (0, 20.00]
lod 0: the MaxDistance weight map resolves to 60.0 cm at its maximum, outside (0, 12.0]
```

**Instrument 2 — the frame.** `w297` shot blend 0 (skinned garment, no sim) and blend 1 (full
sim) at three angles, with `cloth_blend_weight` read back as **0.0 and 1.0** so the two renders
differ for the intended reason. Blend 0: a hooded shroud that covers the body and flares at the
hem. Blend 1: a narrow vertical panel with the endoskeleton standing in front of it.

**Instrument 3 — the buffer.** The authored sim span is **108.51 / 63.74 / 131.27 cm**; at
runtime it measured **78.15 / 153.07 / 86.43 cm**, with `buf_min z = -30.18 cm` — the sheet
hanging 30 cm below the feet. Depth more than doubled, height lost a third. That is slack being
spent, and 100 cm is the slack it was given.

### 2.4 The repair

`ApplyClothMaxDistance("/Game/GN_Character/CA_GN_Cloak", 0, 12)` — `_staging/w298_budget.py`.
The apply stage reports `before low_cm 0 / high_cm 100` → `save low_cm 0 / high_cm 12`,
`passed: True`. The asset saved at 18:23:58 (1 401 344 B).

**The hard number that is not confounded by the animation clock** is the sim span **x**:

| | x (cm) |
|---|---|
| authored (rest) | 108.51 |
| runtime, budget 100 | 78.15 |
| runtime, budget 12 | **108.61** |

The garment now holds its own width. (x is the width axis and it is the one the budget moved
from "collapsed" to "authored"; y and z are still larger than rest — 147.42 and 90.33 against
63.74 and 131.27 — and §6 records that honestly rather than rounding it away.)

### 2.5 The visual verdict, which is the gate

Six fresh frames, same camera and pin as the before run (`pin=[0,2600,116]`,
`cam=[0,-1000,159.28]`), placement error **0.00 cm / 0.00°**, 0 errors.

- `Research/evidence/w299_cloak_before_sim_budget100.png` — narrow plank, body exposed.
- `Research/evidence/w299_cloak_after_sim_budget12.png` — hooded shroud, body covered, hem
  flaring and tattered.
- `Research/evidence/w299_cloak_after_34deg.png`, `..._after_side.png` — the same read from two
  more angles.
- `Research/evidence/w299_cloak_cloth_disabled_control.png` — blend 0 at 34°, the no-sim control.

**Verdict: it looks like a cloak.** That is the first time this has been true with the simulation
driving the cape rather than with the sim bypassed, and the sim is not bypassed — blend reads 1.0
in every `b_*` frame.

⚠ **The A/B is not a clean pair and must not be quoted as one.** The animation clock is not
frozen in this harness, so the pose differs between the `w297` and `w298` runs; the two rigid
(`a_*`) frames are not comparable to each other. The comparison that holds is the one above:
same camera, same pin, same instrument, plus the buffer span in §2.4.

---

## 3. Three test repairs, and one of them was measuring nothing

### 3.1 `GrandpaNight.Cloth.SimSheetProvenance` — it never touched the asset

The old assertion compared the **sidecar's** `bounds_cm_predicted` against a **hardcoded table**
of the November garment's box. Two measured consequences:

- it went **red on the v4 garment** (`x -54.7131` against `-34.3508`) with the import perfectly
  correct — the garment is legitimately wider;
- it would have gone **green on a 100× unit error**, which is the single failure its own message
  claims to catch, because a 100× asset never reaches that loop.

It now reads the **asset's** sim vertices (`FCollectionClothConstFacade::GetSimPosition3D()`,
the same accessor the file already used at `:1348`) and compares them to the sidecar's
prediction, 0.5 cm tolerance. Measured — and it is six comparisons, not one:

```
asset sim bounds from 5198 vertices: x -54.7131..53.7990  y -35.3557..28.3854  z 12.7282..144.0021 cm
bounds_cm x[0] asset -54.713100, sidecar -54.713100, delta 0.000000 cm (tolerance 0.50)
bounds_cm x[1] asset  53.799000, sidecar  53.799000, delta 0.000000 cm (tolerance 0.50)
bounds_cm y[0] asset -35.355701, sidecar -35.355700, delta 0.000001 cm (tolerance 0.50)
bounds_cm y[1] asset  28.385401, sidecar  28.385400, delta 0.000001 cm (tolerance 0.50)
bounds_cm z[0] asset  12.728200, sidecar  12.728200, delta 0.000000 cm (tolerance 0.50)
bounds_cm z[1] asset 144.002106, sidecar 144.002100, delta 0.000006 cm (tolerance 0.50)
```

⛔ **This section first claimed the worst delta was 0.013 cm. That was wrong and is retracted:**
the measured worst is **0.000006 cm** (the residual is the sidecar's 6-decimal print). The claim
came from an earlier run and was not re-read before being written down — which is the exact
failure mode this document is about. `_staging/testrun_w299_nullrhi.log.copy:3576-3582`.

An art change now moves both sides; a unit error moves only the asset.

### 3.2 `GrandpaNight.Cloth.RenderMeshIsPopulatedAndSkinned` — re-pinned, deliberately

`kExpectedRenderVerts/Faces` **5 153 / 9 199 → 5 198 / 9 258**, with the derivation written into
the comment. This pair is a **change detector**, not a defect gate, so re-pinning is the correct
maintenance when the sheet legitimately changes — and the contract assertions beside it
(`render verts == sim 2D verts`, `render faces == sim faces`) passed both before and after.

The prose that said *"chi = 4586 − 13586 + 9000 = 0, the sheet is a cylinder"* described the old
tube. The v4 sheet carries **1 142** boundary edges because the garment has a real open front and
a tattered hem; that argument was removed rather than carried forward.

### 3.3 The compact-JSON tripwire — it could only fire on the old numbers

Removing the hardcoded table left a second loop iterating it to rebuild the compact string
`"x": [-34.3508, 36.8992]`. That is now keyed on **layout** instead of numbers: the pretty form
puts `"x": [` on its own line and the values below, so anything after the bracket on the same
line means the generator re-minified. This is what the tripwire's own comment always claimed it
did — the old version could not have caught a re-minified generator writing the new bounds.

---

## 4. Verification

| check | result |
|---|---|
| UBT build | `Result: Succeeded`, `UnrealEditor-GrandpaNight.dll` rewritten 22.11.2026 18:48:56 (5 124 608 B) |
| automation suite (`-nullrhi`) | **262 found / 261 Success / 1 Fail**, MISSING 0, `_staging/testrun_w299_nullrhi.log` |
| the one red | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — red on purpose, unchanged |
| cloth tests | `SimConstraintsAreAuthored`, `SimSheetProvenance`, `RenderMeshIsPopulatedAndSkinned` all green |
| eyes gate | six fresh frames, verdict in §2.5 |

The baseline was 262 / 261 / 1 and the suite is back to 262 / 261 / 1. **Nothing was silenced and
nothing was skipped to get there**: the budget was repaired in the asset, and the two stale
assertions were replaced with ones that measure the thing their own messages claim.

---

## 5. Build

### 5.0 ⛔ The Shipping target did not link, and it was broken before this pass

The first cook failed in **58 seconds**:

```
Module.GrandpaNight.1.cpp.obj : error LNK2001: unresolved external symbol
  "UGNClothAuthorLibrary::RebindClothSectionMapping(FString const &, int, int, bool)"
GrandpaNight-Win64-Shipping.exe : fatal error LNK1120: 1 unresolved externals
```

`RebindClothSectionMapping`'s body sits inside `#if WITH_EDITOR`
(`GNClothCollectionAuthor.cpp:5720` opens the block, `:6883` closes the inner arm) because it
writes `FSkelMeshSection::ClothMappingDataLODs`, which is `WITH_EDITORONLY_DATA`. But the header
declares it **unconditionally** (`GNClothCollectionAuthor.h:517`) and it carries
`UFUNCTION(BlueprintCallable)`, so UHT emits an exec thunk into **every** configuration — and the
thunk references a symbol a non-editor build never defines.

**This is not a regression from this pass.** The comment at `:60` dates the function to
**2026-11-14**. ⛔ **The date this section first carried — "the last successful Shipping build was
2026-10-26" — was inherited from `AGENTS.md` §4 and is wrong on disk:** `_ship\Beta1` and
`_ship\Beta1Dev` both hold binaries stamped **08.11.2026 3:41–3:49**, so Shipping linked
successfully six days *after* the date the doc claimed. The real window is narrower and sharper:
the target worked on **08.11**, the function arrived **14.11**, and it has been unlinkable for the
**eight days** since. Nothing caught it because every gate in the loop (the suite, the editor, the
PIE runs) is an **Editor** target. A green Editor build says nothing about
Shipping, and that is the same species of trap as `AGENTS.md` §3 trap 5: the check that ran was
not the check that mattered.

Fixed by adding the missing refusal stub to the `!WITH_EDITOR` arm (`:7119`), matching the two
stubs beside it (`BindClothAssetToSection`, `SyncMeshRefSkeletonToSkeleton`). A refusal is the
right shape: it names the call, and it cannot silently report success in a build that cannot do
the work. It does not affect the Editor build — the `#else` arm is not compiled there.

### 5.1 The archive — built, cooked, and byte-identical

`_staging/w48_beta1_build.ps1 -Config Shipping -Archive E:\GNight\_ship\Beta1`
(receipt: `_staging/w299_cook_shipping2.log`).

```
[1061] BUILD SUCCESSFUL
[1063] AutomationTool exiting with ExitCode=0 (Success)
[1064] EXITCODE=0 at 2026-11-22T18:56:49
```

**The archive binary is byte-identical to the one the link produced** — same size, same SHA256,
same mtime, so the pack step did not substitute a stale copy:

| | size | mtime | sha256 |
|---|---|---|---|
| `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | 180 968 960 B | 22.11 18:54:26 | `13349323FCE2330044060889C881481FA25409FCFD63B6FCDCCF468FEECED259` |
| `_ship/Beta1/Windows/NightWithGrandpa/Binaries/Win64/…-Shipping.exe` | 180 968 960 B | 22.11 18:54:26 | `13349323…CED259` |

Payload, measured after the cook:

| file | size | mtime | sha256 (first 16) |
|---|---|---|---|
| `Windows/GrandpaNight.exe` (launcher) | 171 520 B | 18:55:54 | `1E653D722436CD7C` |
| `Windows/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | 180 968 960 B | 18:54:26 | `13349323FCE23300` |
| `…/Content/Paks/global.ucas` | 3 531 104 B | 18:56:34 | `667301C2800260B9` |
| `…/Content/Paks/global.utoc` | 842 B | 18:56:36 | `E5211A954BA5D663` |
| `…/Content/Paks/pakchunk0-Windows.pak` | 12 565 945 B | 18:56:28 | `2AAE4D2DDACF02F1` |
| `…/Content/Paks/pakchunk0-Windows.ucas` | 723 211 536 B | 18:56:36 | `FCBFB85F54975939` |
| `…/Content/Paks/pakchunk0-Windows.utoc` | 496 035 B | 18:56:36 | `4427C0BC76BF8AD7` |

**The payload grew against the 08.11 archive, and it grew where it should.** `pakchunk0-Windows.ucas`
**719 506 432 → 723 211 536 B** (+3 705 104) and its `.utoc` **494 140 → 496 035 B**; the `.pak` is
unchanged in size at 12 565 945 B. The v4 garment plus the regenerated sim is +482 857 B of raw
asset (mesh 7 653 406 → 8 136 263, cloth 1 385 574 → 1 401 344), so the rest is the cook's own
compression and the re-saved level packages — not a claim of a precise per-asset delta, since the
`.ucas` is a single opaque container.

**Launch path:** `E:\GNight\_ship\Beta1\Windows\GrandpaNight.exe`

### 5.2 The archive was booted, because a cook proves packing and nothing else

A successful cook says the pak was written. It says nothing about whether the binary starts. So
the archive was launched and watched — and the first attempt produced a **wrong conclusion from a
blind instrument**, which is recorded here rather than quietly corrected.

**Attempt 1 — reported "did not run", and that was wrong.** The launcher was started with
`Start-Process -PassThru` and then polled with `Get-Process -Id $launcherPid`, which showed
**0.0 s CPU, 7 MB, no window** for 25 s. The conclusion drawn was "the launcher never handed off".
⛔ **That probe cannot see the handoff.** `GrandpaNight.exe` is a 171 520 B bootstrap that spawns
`GrandpaNight-Win64-Shipping.exe` as a **child** and then sits idle forever; polling the launcher's
own PID measures the bootstrap, which is idle *by design*. This is `AGENTS.md` §3 trap 6's shape —
a default/absent reading mistaken for a property of the world — and the retraction is the point of
this subsection.

**Attempt 2 — enumerated every `GrandpaNight*` process instead of one PID.**

```
t=5s  : GrandpaNight(15540) cpu=0.0s ws=7MB win=''
        GrandpaNight-Win64-Shipping(5192)  cpu=36.5s  ws=1 510MB win='NightWithGrandpa'
        GrandpaNight-Win64-Shipping(14656) cpu=152.3s ws=2 907MB win='NightWithGrandpa'
...
t=35s : GrandpaNight-Win64-Shipping(5192)  cpu=493.7s ws=2 987MB win='NightWithGrandpa'
```

The Shipping binary **booted, created a window titled `NightWithGrandpa`, and executed**: pid 5192
consumed 493.7 s of CPU in ~35 s of wall clock (a first-run PSO/shader burst), its working set grew
1 510 → 2 987 MB, and it left behind
`Saved\NightWithGrandpa_PCD3D_SM6.upipelinecache` (23:49:25) and
`Saved\Config\Windows\GameUserSettings.ini` (23:49:26) — files a binary that failed to start cannot
write.

**No crash, and the check for it was a negative with its instrument shown.** Two
`CrashReportClient\UECC-Windows-*` folders exist, created **23:48:09** and **23:48:49** — the two
launch instants, not crash instants — and each holds only a 239 B default `CrashReportClient.ini`
with **no minidump and no `CrashContext.runtime-xml`**. `Saved\Crashes\` has **nothing newer than
23.10.2026**, and the Windows Application log carries **zero** level-1/2 events naming
`GrandpaNight` for the window. **Exactly two such folders exist and both align with my two
launches**, which also answers the other question this raised: the second Shipping process
(pid 14656) was the child of my *first* launch, not a session that was already running — if one had
been, its own crash-reporter folder would predate 23:48:09, and none does. **Nothing of the
operator's was closed.**

⛔ **What this does not prove:** that the game is playable end to end, that the cloak looks right in
the *shipped* renderer (the eyes gate in §2.5 was PIE in the editor), or that the four levels load.
It proves the archive starts, renders, and stays up. The visual claim still rests on §2.5.


---

## 6. What is still wrong, measured

1. ⛔ **The cloak renders near-white and the design says black.** The slot is right (§2.1), so
   this is the `GN_Cloth` material: albedo 25/255, roughness uniform 0.851, and the surface still
   draws bright. The next step is inside the material graph, not the mesh.
2. ⛔ **1–3 small grey rectangular patches on the skirt.** They are present at **blend 0** as well
   as blend 1, so they are in the authored mesh or the body poking through — **not** a sim tear.
   Visible in `..._after_34deg.png` and `..._after_side.png`.
3. ⛔ **The shoulder/collar band is reduced, not gone** — 338.5 → 128.7 cm² (−62 %) in the v4
   garment. Bridging the skirt rim (r 15–18.8 cm) to the hood base (r 15.1–19.0 cm) needs new
   geometry, which is authoring work in Blender on `GN_Cloth_Source`.
4. ⛔ **The face plate** is still a jagged flat mask: jaw detached, no normal map,
   `MSM_DefaultLit`, so pores and SSS cannot run.
5. ⚠ **The sim's y and z spans are still larger than rest** (147.42 / 90.33 against 63.74 /
   131.27). The garment holds its width and covers the body, but the sheet is not yet sitting as
   tightly as its rest box. This is the honest residual of the budget change, not a claim of a
   perfect fit.

### 6.1 ⛔ The trap that produced this regression, and why it was NOT closed in this pass

`MaxDistanceHighCm = 100.0f` (`GNClothCollectionAuthor.cpp:585`) and `HemMaxDistanceCm = 60.0f`
(`GNClothCollectionAuthor.h:190`, `:354`) are still the defaults, so **the next re-author restores
the defect**. Changing them alone is not a safe one-line fix, and the coupling is measured:

- `VerifySimulationConstraints` asserts `|measured hem − HemMaxDistanceCm| ≤ 1.0` at
  `GNClothCollectionAuthor.cpp:419`;
- `HemMaxDistanceCm` arrives from the sidecar's `pin.hem_max_distance_cm` at `:5583`, and the
  sidecar says **60.0**;
- the measured hem is `High × max(weight)` = 100 × 0.60 = 60.0 today, and would be **7.2** at
  `High = 12`.

So changing the budget default without changing the sidecar turns a **silent** regression into a
**loud author failure** — better, but a landmine. The correct change is a deliberate one that
moves the default, the sidecar field and the generator together. Until then:

> **After any cloth re-author, re-apply `ApplyClothMaxDistance(asset, 0, 12)` and re-shoot.**

---

## 7. Files

**Changed in this pass**

- `Art/GN_Grandpa_v43.fbx` — carries v4 (2 393 500 B; `.w294bak` is the pre-import file)
- `Content/GN_Character/GN_Grandpa_v43.uasset` — 8 136 263 B (was 7 653 406)
- `Content/GN_Character/CA_GN_Cloak.uasset` — 1 401 344 B, MaxDistance 0..12
- `Source/GrandpaNight/Tests/GNClothAssetTests.cpp` — §3

**New instruments**

- `_staging/w297_cape.py` / `.ps1` — six-frame PIE shooter (before)
- `_staging/w298_budget.py` / `w298_cape.py` / `w298_budget.ps1` — apply budget, then shoot
- `_staging/w299_mats.py` — faces per material slot
- `_staging/w299_build_suite.ps1` — kill → build → suite, in that order and no other

**Evidence**

- `_staging/w297_cape.json`, `_staging/w298_cape.json`, `_staging/w298_budget.json`,
  `_staging/w299_mats.json`, `_staging/testrun_w299_nullrhi.log`
- `Research/evidence/w299_cloak_{before_sim_budget100,after_sim_budget12,after_34deg,after_side,cloth_disabled_control}.png`
