# Level Material References — byte-level audit of four `.umap` files

**Date:** 2026-10-01
**Scope:** READ-ONLY. No editor launch, no UBT, no build, no file modified. All findings come from
`[System.IO.File]::ReadAllBytes` on the four map files and the mesh/material assets they reference.
**Question asked:** which material assets does each level actually reference?

> ⛔ **READ §1 BEFORE QUOTING ANY NUMBER HERE.** Every material path below is a **name-table
> candidate, not a proven assignment**, with exactly one exception that is called out as such.
> This project has been bitten by this distinction before (see §6).

---

## 0. Headline

| Level | Material paths found in the **map package** | Verdict |
|---|---|---|
| `L_ParkNight` | 5 | healthy — materials present |
| `L_FactoryNight` | 3 | thin; floor mesh **does** carry one |
| `L_TowerNight` | 2 | thin, and the 2 are the *only* ones |
| **`L_HomeDawn`** | **0** | **the map references no material at all** |

**The single most important finding:** `L_HomeDawn.umap` contains **zero** `M_*` / `MI_*` tokens,
zero `/Game/Art/LevelMats/...` paths, and **does not even contain the string `OverrideMaterials`**
— while all three other maps do. Yet Home's *mesh assets* each reference a `LevelMats` material
that **exists on disk**. That splits the defect cleanly: **Home's materials exist but are not
referenced from the map**, which is a different fix from "the material is missing".

---

## 1. ⛔ What this evidence is and is not

**A string hit in a UE package name table is NOT proof that the asset is referenced as a material.**

A package's name table (`FName` entries) retains *every name ever referenced*, including names
belonging to objects deleted long ago. The engine does not garbage-collect name entries on save.
So a path can be present because it once was used, or because it appears as an `Outer` for some
unrelated import.

What that means for the tables in §2:

* ✅ **`path appears in the package`** — measured, reproduced, and reliable.
* ❌ **`path is assigned to an actor/component`** — **NOT established here.**

**The one item that IS stronger.** When a material reference is serialised in full object-path
form — `"/Game/Art/LevelMats/M_Home_Wallpaper002C.M_Home_Wallpaper002C"` (path **and** the
repeated `Name.Name` tail) — that is the shape of a serialised `FSoftObjectPath`/import rather
than an incidental name-table string. I found this form in the **mesh `.uasset` files**, not in the
maps. It is marked separately in §4 and is still, strictly, name-table evidence: see §6.

**What would upgrade a candidate to a proven assignment:** reading the level's **export table** and
matching material imports against each `StaticMeshActor`'s `OverrideMaterials`/`StaticMaterials`
array, then confirming in PIE with `CaptureViewport`. **Not done — no editor was launched.** See §6
for the attempt that was made and why it was discarded.

---

## 2. Control evidence — the instrument provably works

Per §2.5 of `AGENTS.md`: never report a zero without proving the instrument. Four independent
controls, all from bytes on disk:

| Control | Expected | Measured | Verdict |
|---|---|---|---|
| **Package magic** `0x9E2A83C1` | present in all 4 | present in all 4 | ✅ valid UE packages |
| **Name-table start** | int32 length prefix immediately before the map's own path | offset **352** in all four; `declaredLen == chars + 1` **in all four** (`36/35`, `39/38`, `37/36`, `35/34`) | ✅ name table located and walked |
| **Map's own package path** | present | `L_ParkNight` **635** raw hits, `L_FactoryNight` **460**, `L_TowerNight` **222**, `L_HomeDawn` **106** | ✅ extraction reaches deep into every file |
| **Known actor names** | non-zero | `PlayerStart` 7 / 6 / 8 / 5; `StaticMeshActor` 580 / 394 / 156 / 40; `DirectionalLight` 5 / 7 / 5 / 5 | ✅ name table is fully readable |

**The decisive control** is the row that makes the Home zero trustworthy: the **same regex, the
same code path, the same 352-byte name-table walk** returns 5 material paths for Park, 3 for
Factory, 2 for Tower, and **0 for Home**. The instrument is not broken; Home is empty.

**Two instrument failures I hit and corrected — both were my bug, not the files:**

1. **First regex was silently wrong.** I wrote `M[Ii]_[A-Za-z0-9_]+`, which requires a character
   *between* `M` and `_`, so it can **never** match `M_Park_Bark`. It returned `0` on all four
   files. Plain `M_[A-Za-z0-9_]+` returned **105** hits on the same bytes. A corrected
   `(?:MI|M)_[A-Za-z0-9_]+` returned 5 / 3 / 2 / **0**. *Had I not cross-checked against a known-
   present string, I would have reported "no materials anywhere in any level."*
2. **`Test-Path` said every mesh was missing.** My first reconciliation omitted the `.uasset`
   suffix, so it reported **46/46, 65/65, 48/48, 19/19 meshes missing** — a total false negative
   that looked like a catastrophic finding. The disk inventory contradicted it immediately. With
   the suffix: **0 missing in every level.** *A 100 % failure rate is the signature of a broken
   instrument, not of 178 missing files.*

---

## 3. Per-level table

| Level | Bytes | Distinct `/Game/` paths | Distinct `/Game/Art/` paths | Material-ish | Level-specific material paths in the map |
|---|---|---|---|---|---|
| `L_ParkNight` | 666 675 | **58** | **52** | **5** | `/Game/Art/Park/M_Park_Bark`, `M_Park_Conifer`, `M_Park_Shrub` |
| `L_FactoryNight` | 445 803 | **75** | **68** | **3** | **none** (materials are shared `AC_Concrete002` / `AC_MetalPlates006`) |
| `L_TowerNight` | 219 482 | **57** | **50** | **2** | `/Game/Art/LevelMats/M_Tower_Concrete`, `M_Tower_Metal` |
| `L_HomeDawn` | 147 135 | **27** | **19** | **0** | **none — and no material of any kind** |

### Material paths by source folder

| Folder | Park | Factory | Tower | Home |
|---|---|---|---|---|
| `/Game/Art/AC_Concrete002` | `M_Concrete002` | `M_Concrete002`, `M_Concrete002_Ground` | — | — |
| `/Game/Art/AC_MetalPlates006` | `M_MetalPlates006` | `M_MetalPlates006` | — | — |
| `/Game/Art/Park` | `M_Park_Bark`, `M_Park_Conifer`, `M_Park_Shrub` | — | — | — |
| `/Game/Art/LevelMats` | — | — | `M_Tower_Concrete`, `M_Tower_Metal` | **none** |
| `/Game/Art/Factory` | — | *(meshes only, no materials)* | — | — |
| `/Game/Art/Tower` | — | — | *(meshes only)* | — |
| `/Game/Art/Home` | — | — | — | *(meshes only)* |

### Full material-ish path lists

* **Park (5):** `/Game/Art/AC_Concrete002/M_Concrete002`, `/Game/Art/AC_MetalPlates006/M_MetalPlates006`,
  `/Game/Art/Park/M_Park_Bark`, `/Game/Art/Park/M_Park_Conifer`, `/Game/Art/Park/M_Park_Shrub`
* **Factory (3):** `/Game/Art/AC_Concrete002/M_Concrete002`, `/Game/Art/AC_Concrete002/M_Concrete002_Ground`,
  `/Game/Art/AC_MetalPlates006/M_MetalPlates006`
* **Tower (2):** `/Game/Art/LevelMats/M_Tower_Concrete`, `/Game/Art/LevelMats/M_Tower_Metal`
* **Home (0):** *(empty)*

### `OverrideMaterials` token presence

| Level | occurrences |
|---|---|
| `L_ParkNight` | 1 |
| `L_FactoryNight` | 1 |
| `L_TowerNight` | 1 |
| **`L_HomeDawn`** | **0** |

`OverrideMaterials` is the `UMeshComponent` property that carries per-actor material overrides.
Its **complete absence from Home's name table** is meaningful: no `StaticMeshActor` in Home has
ever had an override array serialised. Combined with 0 material tokens, Home has no material
assignment *at the actor level* under any reading of the evidence.

---

## 4. Where the materials actually live: mesh-asset level

This is the part that changes the fix. Each map references `SM_*` meshes; **each mesh asset
carries its own material reference.** For Home, **19 of 19** referenced meshes carry one:

| Home mesh | material it references | exists on disk? |
|---|---|---|
| `SM_Home_Walls` | `/Game/Art/LevelMats/M_Home_Wallpaper002C` | ✅ 13 707 B |
| `SM_Home_Ceiling` | `/Game/Art/LevelMats/M_Home_Ceiling` | ✅ 20 504 B |
| `SM_Home_Floor` | `/Game/Art/LevelMats/M_Home_Floor` | ✅ 21 090 B |
| `SM_Home_FloorWet` | `/Game/Art/LevelMats/M_Home_Floor_Wet` | ✅ 21 114 B |
| `SM_Home_Ground` | `/Game/Art/LevelMats/M_Home_Courtyard_Gravel` | ✅ 13 131 B |
| `SM_Home_Courtyard` | `/Game/Art/LevelMats/M_Home_Courtyard_Gravel` | ✅ 13 131 B |
| `SM_Home_Roof` | `/Game/Art/LevelMats/M_Home_Roof` | ✅ 24 020 B |
| `SM_Home_Well` | `/Game/Art/LevelMats/M_Home_Well` | ✅ 21 084 B |
| `SM_Home_Glass` | `/Game/Art/LevelMats/M_Home_Glass_Dawn` | ✅ 14 018 B |
| `SM_Home_Curtain` | `/Game/Art/LevelMats/M_Home_Curtain_Fabric` | ✅ 12 733 B |
| `SM_Home_Samovar` | `/Game/Art/LevelMats/M_Home_Metal_Brass` | ✅ 21 808 B |
| `SM_Home_Radiator` | `/Game/Art/LevelMats/M_Home_Metal_Painted` | ✅ 21 820 B |
| `SM_Home_Bed` | `/Game/Art/LevelMats/MI_Home_Bed_Metal` | ✅ 7 065 B |
| `SM_Home_Chest` | `/Game/Art/LevelMats/MI_Home_Chest_Painted` | ✅ 7 831 B |
| `SM_Home_Door` | `/Game/Art/LevelMats/MI_Home_Door_Painted` | ✅ 7 079 B |
| `SM_Home_DoorInt` | `/Game/Art/LevelMats/MI_Home_DoorInt_Painted` | ✅ 7 843 B |
| `SM_Home_Stove` | `/Game/Art/LevelMats/MI_Home_Stove_Sooted` | ✅ 7 829 B |
| `SM_Home_Table` | `/Game/Art/LevelMats/MI_Home_Table_Wood` | ✅ 7 813 B |
| `SM_Home_WindowFrame` | `/Game/Art/LevelMats/MI_Home_Window_Painted` | ✅ 7 837 B |

**Every Home material referenced by a Home mesh exists on disk.** So the checkerboard is
**not** a missing-material problem — Home has a complete, authored material set that the level
is not using. `Art/LevelMats/` holds **30** materials, of which **22** are Home-specific
(`M_Home_*` ×15, `MI_Home_*` ×7) and **7** are Tower-specific.

**Tower (26 of 48 referenced meshes carry a material)** — mostly `M_Tower_Metal`, plus
`M_Tower_Glass_Grime` (4 glass meshes), `M_Tower_Concrete` (`SM_TowerPumpHall`),
`M_Concrete002_Ground` (`SM_Tower_Ground`), `M_Tower_WindowGlow` (`SM_WindowGlowPlane`).

⚠ **`SM_Tower_ShaftShell_V2` is only 18 698 B** while its siblings are 78–204 KB, and it holds
**4** `M_Tower_Metal` tokens but **0** `MaterialSlots` and **2** `StaticMaterials`. It is the
map's main shell and a prime suspect for the two flat checkerboard wall planes.
**`UNVERIFIED` — size alone does not prove a missing material.**

**Factory (15 of 65 referenced meshes carry a material)** — and the floor is among them:
`SM_FactoryFloor_v2` → `/Game/Art/AC_Concrete002/M_Concrete002` (✅ 16 062 B, exists).
`Art/Factory/` also contains a stray **`defaultMat.uasset` (9 337 B)** with **0** material tokens
— its only `/Game/` path is itself. It is a *material* asset sitting in a *mesh* folder and is
referenced by nothing measured here.

---

## 5. Best assessment — clearly labelled INFERENCE

> Everything in this section is **inference from name-table evidence**, not a measurement of a
> runtime assignment. It is a hypothesis for the fix to test, nothing more.

* **`L_HomeDawn` — most likely a re-point, not a build.** 22 purpose-built Home materials exist and
  are attached to the meshes, but the map names none and has never held an `OverrideMaterials`
  array. This matches `AGENTS.md` §4: the 39-slot repoint ended `stage 5: 31/34 meshes repointed`
  with 3 failures, and `build_round4_logpython.txt` reported `no .uasset found in /Game/Art/Tower or
  /Game/Art/Home`. ⛔ **That log refers to `SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground`**
  — and `Art/Tower/SM_Tower_ShaftShell.uasset` **does** exist (80 776 B) alongside the 18 698 B
  `..._V2`. **The `_V2` naming may be the actual break**, and it is a *naming* mismatch, not a
  missing file. **The most probable fix is repointing actors at `Art/LevelMats/M_Home_*`, which
  all exist.**
* **`L_TowerNight` — `SM_Tower_ShaftShell_V2` is the strongest single suspect** for the two flat
  planes: smallest mesh in the folder, 4 material tokens but no `MaterialSlots` property, and both
  of the map's only materials are `M_Tower_Concrete`/`M_Tower_Metal`. Second suspect: the 7 Tower
  meshes with no material reference at all. The map has the **thinnest** material footprint of the
  three problem levels — 2 materials for 48 meshes.
* **`L_FactoryNight` — "floor has no texture" is probably not "floor has no material."**
  `SM_FactoryFloor_v2` **does** reference `M_Concrete002`, which exists. So either the material is
  assigned but **untextured/flat** (check the material, not the reference), the floor actor carries
  a bad override, or the audit hit `SM_FactoryFloor` (non-`_V2`, 55 555 B) while the map uses
  `_v2`. Note the map **does** reference `M_Concrete002_Ground`, which exists (11 674 B) and is
  used by Tower and by `SM_concrete_road_barrier` — **but not by the factory floor.** That is the
  most concrete actionable lead here.

---

## 6. What I tried and threw away (and one deliberate non-claim)

* ⛔ **Import-table parse: attempted, self-rejected, discarded.** I built a self-validating parser
  that brute-forces the table alignment and accepts only alignments decoding ≥12 consecutive
  plausible UObject class names. It found **no valid alignment** in any of the four files
  (`leadHits=0` everywhere). The real layout differs because these packages are **legacy
  file version −9**, not the −8 I first assumed, and the name-entry stride is not the 8/16 I tried.
  **I am reporting nothing from that parser.** Reporting its output would have been exactly the
  fabricated-evidence failure this project keeps paying for.
* ⛔ **A 100 % "missing on disk" result was my bug** (§2, control 2) and is retracted, not reported.
* ⛔ **`EditorStartupMap` trap (`AGENTS.md` §3 trap 7) does not apply here** — no editor ran and no
  level was loaded. These are file reads, so there is no risk of measuring the park by accident.
* **`UNVERIFIED`, explicitly:** whether any candidate is *actually assigned* to an actor; whether
  `SM_Tower_ShaftShell_V2`'s tiny size means anything; whether `M_Concrete002` is textured;
  whether the visual audit's "interior wall/ceiling" actors are the same ones I matched by name.

---

## 7. Reproduction

Read-only, no editor. Scripts written to `%LOCALAPPDATA%\Temp\opencode\`: `extract_matrefs2.ps1`
(path + material-token extraction), `walk_nametable.ps1` (name-table walk from offset 352),
`recon.ps1` (mesh↔material reconciliation + disk inventory). Intermediate JSON alongside them.

**The regex that matters, and the bug that hid the answer:**

```powershell
# WRONG - needs a char between M and _, can never match M_Park_Bark. Returns 0 everywhere.
[regex]::Matches($t,'(?<![A-Za-z0-9_])M[Ii]_[A-Za-z0-9_]+')
# RIGHT - 5 / 3 / 2 / 0 across the four maps
[regex]::Matches($t,'(?<![A-Za-z0-9_])(?:MI|M)_[A-Za-z0-9_]+')
```
