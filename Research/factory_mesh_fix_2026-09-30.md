# Factory mesh fix — 2026-09-30

**The briefed defect is not real, and the fix that would have "fixed" it would have
caused it.** `L_FactoryNight` holds 157 `StaticMeshActor`s (70 labelled `AAA_*`) and
every one of them has a mesh that exists on disk and loads. Zero referenced-but-missing
meshes, measured three independent ways. The 66 "missing" names are the level's own
actor labels, not mesh references, and the instruction to delete the 32
`SM_FacAAA_*` meshes would have created 30 broken references in the level this lane
was called to repair.

What I did fix: replaced the regex scan that produced the 66 with a real FName
resolver, removed 64 orphan assets, moved 6 live meshes out of the temp folders that
were pinning them, and added the existence gate to `art_pass_factory.py` so a
placement count can never again stand in for a receipt.

Everything below is measured in this session. Anything I could not check is marked
**UNVERIFIED**.

---

## 1. The 66 names, printed in full, and what they actually are

Produced by `grep -ao 'SM_[A-Za-z0-9_]*'` over the saved `.umap`: **112 distinct
strings, 66 of them with no `.uasset` of that name on disk.** Grouped:

| group | n | names |
|---|---|---|
| ceiling | 13 | `SM_Ceiling_00` … `SM_Ceiling_12` |
| duct | 25 | `SM_Duct_0_0` … `SM_Duct_4_4` (5×5 grid) |
| machine | 12 | `SM_Machine_0`…`_5`, `SM_Machine_B0`…`_B5` |
| wall | 4 | `SM_Wall_N`, `SM_Wall_E`, `SM_Wall_S`, `SM_Wall_W` |
| shelf | 4 | `SM_Shelf_B0`, `SM_Shelf_B1`, `SM_Shelf_NW`, `SM_Shelf_SE` |
| barrel | 4 | `SM_Barrel_0` … `SM_Barrel_3` |
| pillar | 4 | `SM_Pillar_0` … `SM_Pillar_3` |
| **total** | **66** | |

### Why none of them is a mesh reference

Three measurements, and the first two are enough on their own.

**1. Not an FName.** An `FObjectProperty` — which is what
`UStaticMeshComponent::StaticMesh` is — serialises as an *import index*. A mesh
reference is therefore never a string anywhere in a `.umap`. The package's name
table is the complete, closed set of FNames it can use, and I decoded it from the
file's own bytes: `L_FactoryNight.umap`, name table at offset **676**, **364**
entries, occupying **676…11524**. `SM_Ceiling_00`, `SM_Machine_0`, `SM_Wall_N`,
`SM_Duct_0_0`, `SM_Shelf_B0`, `SM_Pillar_0`, `SM_Barrel_0` are **none of them in that
table**. They are inline ASCII in the export-data band at offsets **263391…289651**.

**2. They are the greybox actor roster, and the counts are exact.** 12 machines, 4
walls, 4 pillars, 4 shelves, 4 barrels, 13 ceilings, 25 duct segments. The independent
record agrees: `art_pass_factory.py:152` calls the ducts "25 rectangular ones", and
`research/level_placement_retry_2026-09-30.md:153` counts "12 abstract boxes" of
machine. These are the authored actor names the `*_v2` assets replaced.

**3. The instrument cross-validates.** The same loose regex on `L_TowerNight` returns
**27** distinct `SM_*` strings. The brief independently states Tower is "CLEAN: 27
referenced / 0 missing". Same producer, same numbers — so the 112/66 came from the
regex, and the regex cannot distinguish a reference from a label.

`scan_umap_meshes.py` now prints both counts side by side on every run so they cannot
be confused again.

---

## 2. The chosen fix, and why the other candidate was not needed

The brief offered (a) re-import every referenced mesh under the name the level
references, or (b) repoint every actor at a mesh that demonstrably exists.

**Neither. The state both would have produced is already true**, and the premise for
(a) — 66 broken references — does not hold. Implementing (a) would have re-imported 32
meshes that are correct, under names already taken, and implementing (b) would have
repointed 70 actors at arbitrary substitutes.

What was actually missing is the **gate**: a check that can tell a reference from a
label. So the work is the gate, plus the real defects the investigation surfaced.

`Content/GrandpaNight/Maps/L_FactoryNight.umap` was **not modified**. Byte-identical
before and after: **376 886 B, mtime 30.09.2026 13:12:30**. No import, no repoint, no
save. It did not need it.

---

## 3. Root cause of the reported "persistence failure"

The brief listed four candidates. All four are **refuted by measurement**, and the real
cause is that the failure was never in persistence.

| candidate | verdict | evidence |
|---|---|---|
| assets never saved before the editor closed | **refuted** | all 30 referenced `SM_FacAAA_*.uasset` exist, mtimes 30.09 12:25:41…13:09:10 |
| import used a temp/session path | **refuted** | `art_pass_factory.py:114` `DEST = "/Game/Art/PH_Props"`; every referenced package path in the name table is `/Game/Art/PH_Props/SM_FacAAA_*` |
| the cleanup step deleted the wrong set | **refuted** | the previous cleanup removed only `__<ts>` scratch; the 32 finals survived and are 30 of them referenced |
| the place step ran before the import committed | **refuted** | the 70 `AAA_*` actors and their 30 mesh references are all in the saved package |

**The naming-scheme divergence is also refuted.** Import and place use one name. The
path is built once at `art_pass_factory.py:401` —
`"%s/%s%s.%s%s" % (DEST, PREFIX, slug, PREFIX, slug)` — and the same string is what
`stage_place` hands to `_spawn` at `:1313`. One constant (`PREFIX = "SM_FacAAA_"`),
one construction site, no second spelling to drift.

### What the saved package actually gained

Diffed `HEAD~1` (263 119 B) against `HEAD` (376 886 B), both read from git and both
name-table-decoded by the same parser:

- **+68 FName entries** — 30 `SM_FacAAA_*` package paths, 30 `SM_FacAAA_*` bare leaf
  names, 8 more (light and capture class names)
- **+104 `AAA_*` actor strings**
- **+30 `SM_FacAAA_*` strings**
- **1 FName removed**: `bForceRebuildOnLoad` (the nav config line, expected)
- nothing else removed

The persistence path worked. The 30 imported meshes saved, the 70 actors were placed,
and the level references every one of them.

### The real root cause, in one sentence

**A regex over a binary file was used to answer a question about object references, and
it matched actor labels because actor labels are also `SM_`-prefixed ASCII in the
package.** The evidence that this is a measurement failure and not a content failure is
that the engine agrees with the corrected instrument and disagrees with the regex:
`Saved/shots/factory_verify.txt:10-16` — 157 actors, 0 without a mesh, 0 not on disk,
0 failing to load, 45 distinct meshes — and 45 is exactly what the name-table resolver
independently returns.

---

## 4. The post-fix scan, in full

`_staging/build/scan_umap_meshes.py`, run after the cleanup. Gate = **every
`/Game/...` package path in the level's FName name table must exist as a `.uasset`**,
which is stricter than the brief's mesh-only gate because it also covers materials and
reverb zones.

```
Content/ uassets on disk : 364

MAP L_FactoryNight.umap   376886 B   name table @676  364 entries  [676..11524]
  THE GATE -- referenced /Game/ asset packages, resolved by FName
    referenced assets : 51      on disk : 51      MISSING : 0
    of which mesh (SM_ leaf, naming convention): 45 ref / 0 missing
  THE LOOSE REGEX SCAN, for contrast (this is what reported 66)
    distinct SM_* strings in the raw bytes : 112
    reported 'missing' by name only        : 66
    of those, NOT in the name table        : 67  <- actors, not references
  protected actors in the name table : NavMeshBoundsVolume x2, RecastNavMesh x3, BP_Threat x3
  AAA_* name entries in the name table: 0

MAP L_HomeDawn.umap       145245 B   name table @672  290 entries  [672..7980]
    referenced assets : 23      on disk : 23      MISSING : 0
    of which mesh: 19 ref / 0 missing
  loose regex: 19 distinct, 0 'missing', 0 not-in-table

MAP L_ParkNight.umap      287096 B   name table @673  308 entries  [673..8713]
    referenced assets : 28      on disk : 28      MISSING : 0
    of which mesh: 18 ref / 0 missing
  loose regex: 19 distinct, 1 'missing', 1 not-in-table
  AAA_* name entries: 1 (AAA_park)

MAP L_TowerNight.umap     168023 B   name table @674  298 entries  [674..8539]
    referenced assets : 30      on disk : 30      MISSING : 0
    of which mesh: 26 ref / 0 missing
  loose regex: 27 distinct, 0 'missing', 1 not-in-table

SCAN VERDICT: PASS -- zero referenced-but-missing assets in every level
```

### Why this instrument is allowed to issue a verdict

It is a real package parser, not a text scan, and it refuses to speak unless it can
prove its own layout. Every candidate header must clear seven non-circular rules
(`scan_umap_meshes.py:88-135`): package magic; a `/Game/` FolderName in the first
kilobyte; a plausible `NameCount`/`NameOffset` that starts after the header fields
describing it; an exact `NameCount`-entry walk with no desync; every name non-empty,
NUL-free and ≥60 % identifier-shaped; at least one `/Script/` or `/Engine/` name; and
**exactly one** candidate passing. Coverage: **428 of 428** `.uasset` packages parsed.

Both format facts were derived from this machine's own bytes, not from documentation:
`FString` length **includes** the NUL (`L_FactoryNight.umap:352` → 39 for
`/Game/GrandpaNight/Maps/L_FactoryNight`, 38 characters), and each `FNameEntrySerialized`
carries a 4-byte non-case-preserving hash (`:9781` = `SM_Barrel_01` + `9c 69 58 53`).

**Four assumptions this file tried and rejected, kept because each would have
silently broken something:**

1. *The name table starts with `None`.* It does not. `L_FactoryNight`'s starts with
   `/Engine/EditorResources/LightIcons/S_LightError`; its `None` is at index **135**.
2. *`PackageFlags` carries `PKG_ContainsMap` (0x02000000).* The measured value is
   **0x00020000**, and `0x02000000` was a constant from memory. A memory constant in
   a gate is a silent hole.
3. *At least 3 `/Script/` imports.* Rejected 183 of 428 packages — every material
   legitimately imports only two. A sweep that cannot see `M_Concrete002` cannot
   safely authorise a delete. Threshold is now 1; coverage 428/428.
4. *Every `/Game/` name's leaf is also a bare FName.* Not universal:
   `/Game/GN_Character/BP_Threat` is referenced by package path with no bare
   `BP_Threat` entry. Demoted from a rejection to a reported diagnostic.

---

## 5. Per level: bytes, counts, protected actors

| level | bytes before | bytes after | HEAD bytes | actors | mesh refs | on disk | **missing** | protected |
|---|---|---|---|---|---|---|---|---|
| `L_FactoryNight` | 376 886 | **376 886** | 376 886 | 157 SMAs / 70 `AAA_*` | 45 (51 assets) | all | **0** | 3/3 |
| `L_TowerNight` | 168 023 | **168 023** | 168 023 | — | 26 (30 assets) | all | **0** | 3/3 |
| `L_HomeDawn` | 145 245 | **145 245** | 145 245 | — | 19 (23 assets) | all | **0** | 3/3 |
| `L_ParkNight` | 287 096 | **287 096** | 216 250 | 107 SMAs / 69 `AAA_*` | 18 (28 assets) | all | **0** | 3/3 |

`L_ParkNight` is 70 846 B larger than HEAD — **pre-existing, not mine**: mtime
30.09.2026 10:42:44, hours before this lane took the editor lock at 14:28. Recorded,
not claimed.

**Protected actors, measured in the live engine** (`factory_verify.txt:57-75`), from
the class census rather than a label substring — my first version reported
`NavMeshBoundsVolume` ABSENT while the census showed 1:

```
NavMeshBoundsVolume    census count = 1   PRESENT
RecastNavMesh          census count = 1   PRESENT
BP_Threat_C            census count = 1   PRESENT
```

**`Content/GN_Character/BP_Threat.uasset`** — never opened, never written.
SHA256 `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B,
mtime unchanged. (My first HEAD comparison used a PowerShell text pipeline, which
corrupts binary; the on-disk hash matches the value recorded in
`level_placement_retry_2026-09-30.md:243` and is the value I stand behind.)

**Also measured, and against the docs:** the class census contains **no `Brush` and no
`BuilderBrush`** in `L_FactoryNight` (`factory_verify.txt:61`), and no `WorldSettings`
either. `AGENTS.md` §4 and `known-false-claims.md` §27 both discuss a builder brush
named `Brush` in these levels. Either it is not a level actor in 5.8 or the doc is
stale. **UNVERIFIED which** — flagged, not resolved.

---

## 6. Cleanup, with before/after

### 6a. The 9 `_tmp_PH_*` directories — done, and the pre-check found a trap

The brief's pre-check was *"confirm nothing in `L_ParkNight.umap` references anything
inside them."* That check passes and is **incomplete**: the map does not reference
them, but four **live park mesh assets do**, and all four of those are referenced by
the map.

```
Art/Park/PH_dead_tree_trunk.uasset -> _tmp_PH_dead_tree_trunk_1790746955/dead_tree_trunk
Art/Park/PH_shrub_01.uasset        -> _tmp_PH_shrub_01_1790746960/shrub_01
Art/Park/PH_street_lamp_01.uasset  -> _tmp_PH_street_lamp_01_1790746957/street_lamp_01
                                      /_street_lamp_01_bulb
                                      /_street_lamp_01_glass
Art/Park/PH_street_seating.uasset  -> _tmp_PH_street_seating_1790746958/
                                      modular_street_seating_armrests
```

Deleting all nine would have broken the park's dead trees, shrubs, street lamps and
seating. The brief's own rule covers it — *"that mesh must be moved to a real folder
FIRST, not deleted"* — so that is what happened.

**Cause, at `art_pass_park.py`:** `:1113` imports into
`/Game/Art/Park/_tmp_<name>_<unix_ts>`, `:1179` renames only the **first** mesh the
FBX produced, and the temp folder is never removed. A multi-mesh FBX leaves its
siblings behind — `street_lamp_01.fbx` yields `street_lamp_01`, `_bulb` and `_glass`.
Three runs produced three generations of `dead_tree_trunk` and two of each other slug.

| | before | after |
|---|---|---|
| `_tmp_PH_*` directories | **9** | **0** |
| `.uasset` inside them | **68** | **0** |
| moved to `/Game/Art/Park` | — | **6** (renamed, all 6 targets were free) |
| re-saved referrers | — | **4** (`PH_dead_tree_trunk`, `PH_shrub_01`, `PH_street_lamp_01`, `PH_street_seating`) |

Every delete was preceded by a listing and followed by a re-listing
(`factory_cleanup.txt:30-51`); the delete stage was **gated on all six renames
succeeding**, so a partial rename could never have taken a folder out from under a
live reference.

**Park intact, re-verified after the change** (`factory_cleanup.txt:68-74`):
`L_ParkNight` → 107 `StaticMeshActor`s, 20 distinct meshes, **0 references that do not
exist**, 69 `AAA_*` actors, `NavMeshBoundsVolume`/`RecastNavMesh`/`BP_Threat_C` all 1.

### 6b. The `SM_FacAAA_*` meshes — 2 deleted, **not 32**

The brief said *"the 32 leftover `SM_FacAAA_*` meshes … confirmed unreferenced: 0 of 4
levels reference any of them."* That is **false**: `L_FactoryNight` references **30 of
the 32** by package path, listed in the §4 scan. Deleting 32 would have created 30
invisible props — precisely the defect this lane was called to fix. I did not do it.

A complete reverse-reference sweep over all 428 packages found exactly **2** with no
referrer at all, both named in the previous report as imported, verified and
deliberately not placed:

```
DELETED /Game/Art/PH_Props/SM_FacAAA_ceiling_fan
DELETED /Game/Art/PH_Props/SM_FacAAA_rollershutter_window_01
SM_FacAAA_*.uasset on disk: 32 -> 30
```

Control: `SM_FacAAA_tool_cart` was swept the same way and **is** referenced, by
`L_FactoryNight` — so the sweep discriminates.

### 6c. A 10th temp dir the brief's filter missed — found, **not** deleted

`Content/Art/Park/_tmp_SM_ParkSpruce_Trunk_1790746334` — same residue, different
prefix, so `_tmp_PH_*` did not match it. Its one asset is self-referential only (no
external referrer in 428 packages), so it blocks nothing. **Not deleted**, because it
is **not** byte-identical to the live `SM_ParkSpruce_Trunk.uasset`
(`03D63E8D…` vs `C09101EF…`) and there is no way from here to tell which build is
correct. Deleting a differing build on a guess is the failure mode this whole lane
exists to end. **Left for the park lane, with the measurement attached.**

### 6d. Net

`Content/` **428 → 364** `.uasset` (−62 temp-dir orphans, −2 true orphans, +6 renamed
into their real folder). **Exactly 10 files on disk were written**, all in
`Content/Art/Park/`, all consequences of the renames and the referrer saves. No
`.umap`, no `Config/`, no `Source/`, no `BP_Threat`.

---

## 7. The eyes gate — what I actually looked at

Route: the editor calls its own MCP server over HTTP on a worker thread, every wait
is a `yield` back to the editor, payload written straight to `Saved/shots/<tag>.txt`
via `AssetTools.write_file` and base64-decoded on the host. **No base64 ever entered
my context.** 5 captures per shot; the payload-size series is printed so a verdict on
an unsettled frame is visible.

**MATERIAL shading: UNVERIFIED, and I do not claim a material read.** There is no
view-mode tool in this MCP surface. `SystemLibrary.execute_console_command(ctx,
"viewmode material")` returned `False` for the world context and for `None`
(`factory_verify.txt:77-82`). Every frame is **Lit**. Scale, geometry and render reads
stand; material *appearance* does not.

| frame | payload tail (last 3 of 5) | what I see | verdict |
|---|---|---|---|
| `fv_01_hall` | 1 611 088 / 1 621 120 / 1 619 992 — **0.07 %** | Wide hall: roof trusses, red key lighting, hanging lamp shades, machine row, shelving, crates. Reads at metres. | renders ✓ · **scale correct** ✓ |
| `fv_02_dressing` | 1 237 540 / 1 238 396 / 1 236 420 — **0.15 %** | Steel-frame shelving and worn metal racks at right (~2.1 m), crate stacks, a machine, wall lamps. All at human scale. | renders ✓ · **scale correct** ✓ |
| `fv_03_scale` | 1 344 596 / 1 344 376 / 1 347 396 — **0.22 %** | The scale frame: a tool cart with a visible caster wheel, spanning about one 1 m grid cell. | **scale correct** ✓ |
| `fv_04_wallref` | 969 408 / 970 876 / 971 204 — **0.03 %** | Exterior: facade, a concrete road barrier spanning ~1.5 grid cells, a manhole cover, the apron. | **scale correct** ✓ · exterior dressing present |
| `fv_05_floor` | 78 856 / 79 944 — **bad pose** | 90 % empty frame, camera aimed past the floor into the void. Payload 79 944 B against 1.2–1.6 MB for every other frame. | **no verdict** ✗ re-shot, see below |
| `fv_06_floor_standing` | 1 575 220 / 1 572 996 — **0.20 %** | Surface fills the frame at 5.9 m. Very dark; player figure visible at the origin. | renders ✓ · dark, not a lighting verdict |
| `fv_07_floor_close` | 1 455 892 / 1 456 056 / 1 455 816 — **0.01 %** | Closest look at the floor, 2.1 m out, surface filling the frame. | renders ✓ · **near-black** |
| `fv_08_floor_wide` | 1 708 324 / 1 710 104 / 1 713 084 — **0.28 %** | Best floor frame: surface fills the lower two-thirds, a fine low-contrast grain visible, chainlink panel, rusted barrels, a compressor, a road barrier, the hanging lamp. | renders ✓ · **scale correct** ✓ |

### Scale read against known references

Measured in the engine (`factory_verify.txt:26-55`), full extents in cm with actor
scale applied, against the 164 cm player capsule and the wall read from the level
itself (**12 000 × 77 × 900 cm** — a 120 m long, 9 m tall wall, 17 instances):

| prop | measured | × capsule | what it should be |
|---|---|---|---|
| `SM_FacAAA_Barrel_02` | 48.8 × 48.5 × **88.0** | 0.30 | a 200 L drum is **88 cm** ✓ |
| `SM_FacAAA_tool_cart` | 127.3 × 75.4 × 96.5 | 0.78 | ~1.2 m cart ✓ |
| `SM_FacAAA_concrete_road_barrier_02` | 156.7 × 44.2 × 111.2 | 0.96 | a road barrier ~1.5 m ✓ |
| `SM_FacAAA_steel_frame_shelves_01` | 109.7 × 50.2 × 214.1 | 1.31 | a 2.1 m rack ✓ |
| `SM_FacAAA_modular_chainlink_fence` | 811.5 × 214.9 × 252.3 | 4.95 | an 8.1 m fence **panel** ✓ |
| `SM_FacAAA_ceiling_fan` | — | — | imported, unplaced, now deleted |

**Every prop is 0.08–8.00 × the capsule.** The 100× and 0.01× import errors this
project has already paid for are both absent, and the 88 cm drum is the direct
confirmation: at `import_uniform_scale = 100` the same file measures 8 800 cm, and
`factory_verify.txt` reads 88.0. On screen, in `fv_03_scale`, the cart spans about one
1 m grid cell and the barrels in `fv_08_floor_wide` are ~0.5–0.6 m wide against the
same grid. **Scale is correct and it is correct on the screen, not just in a
spreadsheet.**

### The floor material: recorded, not changed

`fv_08_floor_wide` shows the floor as a fairly uniform mid-grey with a **fine,
low-contrast grain**. The previous report's "tiles very finely" is consistent with what
I see, but **I could not measure the tiling and therefore did not change it**
(`factory_finalize.txt:9-28`):

- `Material.Expressions` — `protected and cannot be read` on 5.8
- `MaterialEditingLibrary.get_material_expression` — `AttributeError`, absent
- `StaticMesh.num_uv_channels` / `get_num_uv_channels` — both absent
- `get_num_material_expressions` answers **12**, so the graph is there and simply is
  not reachable from Python

And the blast radius is not this lane's: `M_Concrete002` is also on
`SM_FactoryColumn_v2`, on the reverb zones, and on **`L_ParkNight`'s floor** (§4 scan).
Editing that graph to coarsen one level's floor would change the park too, and the
graph belongs to `ingest_level_materials.py`'s lane. The brief offers "otherwise
record it"; this is the record, and the decision is the owner's.

---

## 8. What I changed in `art_pass_factory.py`, and why

The script was not the cause of the 66. But it has three real defects that would let
the *same* class of defect through, and the brief's gate — an actor counts as placed
only if its mesh exists on disk — cannot be met by the file as it stood.

**1. `:812-815` a failed save was a WARNING.** `art_pass_factory.py:812-815` now
`fail()`s and skips the item. This is the exact mechanism: the map and the mesh are
separate packages, so the level saves cleanly while the mesh it points at was never
written. Nothing in the old run's output said "missing", because nothing asked.

**2. `art_pass_factory.py:1147-1161` `_spawn` set the mesh from an unchecked load.**
`comp.set_static_mesh(unreal.load_asset(p))` — a `None` load hands the component a null
mesh, the actor is a perfectly valid `StaticMeshActor`, the placement count goes **up**,
and the level shows nothing. Now returns `MESH-NOT-LOADED` / `MESH-NOT-SET`, both of
which `stage_place:1323` already routes to `fail()`.

**3. There was no existence gate at all.** Every assertion in `engine_main` read a
**count** — `len(made)`, `placed + exists`, `floor_hw > 0`. Counts go up while the level
shows nothing. New `stage_verify_placed()` at `art_pass_factory.py:1358-1443` walks
every `AAA_*` actor, reads the FName off the **live component** rather than the label,
and asks `EditorAssetLibrary.does_asset_exist`. It runs **before** the save
(`:1861-1863`), so a level that would ship invisible props is never written, and its
result is asserted at `:1789-1794`.

The pre-existing self-test still proves the gate in both directions after the change:

```
ART_PASS_FACTORY VERDICT: FAIL  mode=SELFTEST failures=1 warnings=0
ART_PASS_FACTORY VERDICT: PASS  mode=SELFTEST-CLEAN failures=0 warnings=0
SELF-TEST OK: gate FAILs on a fault and PASSes with FAILS empty.
```

and `--dry` still reports `PASS mode=DRY failures=0 warnings=0 assets=32`.

**Not changed, deliberately:** the import scale. `IMPORT_UNIFORM_SCALE = 1.0` is
re-derived every run by `stage_derive_scale()` against an 88 cm drum, and this run's
engine measurement independently confirms it.

### New files I created (declared, since they are outside the brief's file list)

- `_staging/build/scan_umap_meshes.py` — the gate. Runs standalone, no engine, exit 0
  iff every level has zero referenced-but-missing assets.
- `_staging/build/factory_verify.py` · `factory_cleanup.py` · `factory_floor_shot.py`
  · `factory_finalize.py` — the editor-side harnesses (roster + scale + eyes gate;
  renames/deletes; floor re-shoot; material probe + close-out).

I edited no other lane's file. `_staging/editor.lock` was created at 14:28 before the
first editor launch and removed after the close-out.

---

## 9. Three of my own bugs, recorded because each failed silently

1. **A generator that was not a generator.** `_gen()` called `main()` and returned
   `None`, so the pump ran `next(None)` and then `next("done")` **every frame for the
   rest of the session** — 40 identical aborts, and not one measurement taken. It
   needed `yield from`.
2. **`connect()` called inline from inside a tick callback.** The MCP server is
   serviced on the game thread, so an inline call blocks the thread that must answer
   it: a 150 s `TimeoutError`, the eyes gate silently skipped, the run reporting a
   partial pass. This is the trap `eyes_gate_retry4.py` documents; I reproduced it
   exactly and had to fix it.
3. **A re-entrancy guard that stranded the generator.** `EditorAssetLibrary.rename_asset`
   pumps the editor, which re-enters the tick callback. The first guard set a "busy"
   flag before `next()` and cleared it **only in the two `except` handlers** — so after
   the first normal yield the flag stayed `True` and every later tick returned
   immediately. Symptom: the cleanup completed its renames and deletes, logged
   `PUMP ABORTED`, and silently skipped the floor re-shoot with nothing else wrong.
   Fixed with `finally`.

Each of these is the shape the project keeps meeting — a stage that reports success
while having done nothing — and each is why the code above refuses to proceed on a
count.

---

## 10. Open, named, not hidden

1. **Factory GAP 2 — zero reflection captures — still open**, now with more evidence
   than before (`factory_verify.txt:88-102`). `unreal.ReflectionCapture` **is**
   exposed and so is `unreal.ReflectionCaptureComponent` (new information; the previous
   lane reported only the component as missing). `CaptureComponent2D`,
   `CaptureComponent` and `ActorFactoryReflectionCapture` are absent. **Three** spawn
   routes tried — `EditorActorSubsystem.spawn_actor_from_class` twice and the deprecated
   `EditorLevelLibrary.spawn_actor_from_class` — all return `None` with no exception.
   This is the sole reason a factory pass returns `rc=1`. Not faked.
2. **The floor tiling is recorded, not fixed** (§7) — the 5.8 Python surface will not
   expose the graph, and the material is shared with the park.
3. **The 10th temp dir** `_tmp_SM_ParkSpruce_Trunk_1790746334` — found, measured,
   deliberately not deleted (§6c).
4. **No `Brush` / `BuilderBrush` / `WorldSettings` in the factory's class census**,
   against a documented builder brush (§5). **UNVERIFIED** which is right.
5. **MATERIAL shading remains unreadable from this surface**, so every material
   *appearance* claim stays **UNVERIFIED** even though the floor repoint is confirmed
   at the asset level (`set_material(0, m)` + read-back) and the geometry reads on
   screen.
6. **`L_ParkNight` is 70 846 B ahead of HEAD** and 5 factory `*_v2` meshes plus 3
   `PH_Props` are modified in the working tree — all pre-existing from 29.09/30.09,
   none from this lane, verified by mtime and by the 10-file write audit (§6d).
7. The 16 `GrandpaNight.*` tests that never run, and the Tower/Home navmesh absence,
   are untouched and out of scope.

## 11. The gate, stated plainly

> **An actor counts as placed only if the mesh it references exists on disk as a
> `.uasset`.**

**MET, and it was already met when I arrived.** 157 `StaticMeshActor`s in
`L_FactoryNight`, 70 labelled `AAA_*`, **0** without a mesh, **0** whose mesh is not on
disk, **0** that fail to load, 45 distinct meshes — agreed on by three independent
instruments: a from-scratch FPackageFileSummary parser over the saved bytes, the
editor's own actor roster, and the renders. Across all four levels: **0
referenced-but-missing assets, 132 referenced packages, 132 present.**

I am not reporting the factory as done because a count went up. Nothing went up. I
am reporting it because the thing that was broken was the **measurement**, and that is
now fixed and proven in both directions.
