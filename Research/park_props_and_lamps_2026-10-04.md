# Park props, lamps and the ground lattice — a read-only audit

**Lane:** read-only analysis. No build, no editor, no tests, no `.uasset`/`.umap` touched, nothing
committed. One new file written: this one.
**Date:** 2026-10-04.
**Question answered:** is the five-step runbook in `Research/park_import_runbook_2026-10-04.md`
executable as written, and are the lamp and lattice numbers safe to act on?

**Headline: the runbook is executable, but three of its supporting claims are wrong and one of its
safety warnings is aimed at a hazard that does not exist.** The `PointLight` positions the runbook
calls `UNVERIFIED` are on disk, and they are *identical* to the fixture positions — which turns a
guess into a proof and moves the real risk somewhere else. Details in §2 and §3.

---

## 0. Instruments, and their receipts

Two rules govern every count below, so each instrument is proved on a known-positive control
**before** its zero is believed.

| Instrument | Positive control | Negative control | Verdict |
|---|---|---|---|
| short-name byte scan over 647 `.uasset`/`.umap` under `Content\` | `SM_ParkWall` → **2 refs** (`Art\Park\SM_ParkWall.uasset`, `GrandpaNight\Maps\L_ParkNight.umap`) | `GenuineControl_NotPresent` → **0** | **live** |
| same, full-path needle | `/Game/Art/Park/SM_ParkWall` → **2**; `/Game/Art/Park/SM_Ground_Park_Geo` → **2** | `/Game/Art/Park/GenuineControl_NotPresent` → **0** | **live** |
| `Select-String` over `Source\**\*.cpp,*.h` | `HideVolume` → 2 hits, `GNIA_Interact` → 1 hit | `class .*Interact` → 0 hits | **live** |
| line counts | `[System.IO.File]::ReadAllLines` only | — | `Measure-Object -Line` never used |

⚠ **One instrument is proved UNSOUND, and it is the obvious one.** Scanning for the *folder path*
`/Game/Art/Park/_tmp` returns **247** hits across live assets. That is not 247 live references. The
context dump shows what it really is — `Content\Art\Park\SM_Park_Lamp.uasset` at byte 4236 carries:

```
/Game/Art/Park/_tmpv2_SM_Park_Lamp_1790810211/street_lamp_01
/Game/Art/Park/_tmpv2_SM_Park_Lamp_1790810211/street_lamp_01_bulb
/Game/Art/Park/_tmpv2_SM_Park_Lamp_1790810211/street_lamp_01_glass
```

inside its `InterchangeAssetImportData` block. **Those are breadcrumbs from the importer's scratch
output, not object references.** A substring scan cannot tell "this asset is used" from "this
asset's importer once wrote to a temp folder". This is a new instance of the project's standing
trap (§3 trap 6 in `AGENTS.md`: *a default that means "matches nothing" and a name that matches
everything are the same failure*).

---

## 1. The five-step runbook, verified against `ingest_gap_props.py`

The script exists: `_staging\build\ingest_gap_props.py`, 20 522 B, **442 lines**.

### Step 1 — collision decision: import unrenamed. **CONFIRMED, and the script needs no change.**

`_staging\build\ingest_gap_props.py:204` builds the destination path from the mesh's own name:

```python
    path = "%s/%s.%s" % (DEST, name, name)
```

and `:210` sets the **final** name, with replacement:

```python
    setp(task, "destination_name", name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")
```

The runbook is right that there is **no literal clash**, and I confirmed the pair on disk:
`Content\Art\Park\SM_Park_Bench.uasset` = **79 164 B** exists; `SM_ParkBench.uasset` (no underscore)
exists **nowhere** under `Content\`. They differ by an underscore, so `replace_existing` cannot hit
the placed asset. The level references the underscore form —
`L_ParkNight.umap` contains `/Game/Art/Park/SM_Park_Bench`, so `SM_Park_Bench` **is** live and placed.

⛔ **The brief's stated reason for importing unrenamed is right but under-argued.** The strong
argument is not the underscore; it is `replace_existing=True` at `:211`. A rename would change
`destination_name`, and `replace_existing=True` plus a different final name is precisely the shape
of operation that has already destroyed placed work in this project.

### Step 2 — clear the 37 temp directories. **CONFIRMED as 37, and the file list is correct. One claim needs correcting.**

`Content\Art\Park` holds **37** `_tmp*` directories (not 36) and **`Content\Art\Park\Foliage` does
not exist** (`Test-Path` → `False`).

Exactly **two** are non-empty, holding **6** files totalling **8 023 812 B** — matching the brief
byte-for-byte:

| # | File (delete THIS, not the parent) | B |
|---|---|---|
| 1 | `Content\Art\Park\_tmp_SM_ParkSpruce_Trunk_1790746334\SM_ParkSpruce_Trunk.uasset` | 75 229 |
| 2 | `Content\Art\Park\_tmpv2_SM_Park_BarkLitter_1790809979\bark_debris_01.uasset` | 62 518 |
| 3 | `…\bark_debris_01_a_LOD0.uasset` | 1 632 766 |
| 4 | `…\bark_debris_01_b_LOD0.uasset` | 1 987 392 |
| 5 | `…\bark_debris_01_c_LOD0.uasset` | 2 578 481 |
| 6 | `…\bark_debris_01_d_LOD0.uasset` | 1 687 426 |

(`_tmpv2_SM_Park_BarkLitter_1790810090` is a sibling and is **0 B**.)

⛔ **CORRECTION — "all six are 0-ref duplicates with live copies elsewhere" is true for five and
misleading for the sixth.** Re-derived byte deltas against the live survivors:

| tmp file | live survivor | Δ B |
|---|---|---|
| `SM_ParkSpruce_Trunk` (75 229) | `Art\Park\SM_ParkSpruce_Trunk.uasset` (75 370) | **141** |
| `bark_debris_01` (62 518) | `Art\Park\SM_Park_BarkLitter__bark_debris_01.uasset` (62 558) | 40 |
| `bark_debris_01_a_LOD0` (1 632 766) | `…__bark_debris_01_a_LOD0.uasset` (1 632 815) | 49 |
| `bark_debris_01_b_LOD0` (1 987 392) | `…__bark_debris_01_b_LOD0.uasset` (1 987 441) | 49 |
| `bark_debris_01_c_LOD0` (2 578 481) | `…__bark_debris_01_c_LOD0.uasset` (2 579 635) | 1 154 |
| `bark_debris_01_d_LOD0` (1 687 426) | **no standalone package** — embedded in `Art\Park\SM_Park_BarkLitter.uasset` (1 687 331) as `Factory_RootNode.bark_debris_01_d_LOD0` | **95** |

The brief's two fingerprints, **95 B and 141 B**, are real and I have re-derived both. The 40/49/49
deltas are new. The sixth file's geometry lives *inside* the parent package, not beside it — deleting
the tmp copy is still safe, but "there is a live copy elsewhere" is the wrong description of it.

⛔ **AND THE LEVEL IS CLEAN — proved from the level side, not the census side.** `L_ParkNight.umap`
contains `/Game/Art/Park/SM_ParkSpruce_Trunk` and `/Game/Art/Park/SM_Park_Lamp`, both **with no
`_tmp` segment**. The short name `SM_ParkSpruce_Trunk` has 2 hits in the `.umap`; both resolve to the
live path in context. So deleting the temp trees breaks **no** reference.

⚠ **The one real cost, which cuts the opposite way from the runbook's advice.** `SM_Park_Lamp` and
247 other live assets carry `_tmpv2_*` **source paths inside their import data**. Nothing references
the temp *packages*, but if `SM_Park_Lamp` is ever **re-imported**, Interchange will look for
`/Game/Art/Park/_tmpv2_SM_Park_Lamp_1790810211/street_lamp_01`. Deleting the folders destroys that
route. The runbook's "delete files before directories, never `Remove-Item -Recurse` the parent" is
correct as file hygiene and **does not address this**.

### Step 3 — create `/Game/Art/Park/Foliage`. **Folder absent: CONFIRMED. "No MCP mkdir exists": UNVERIFIED.**

`Test-Path "E:\GNight\Content\Art\Park\Foliage"` → **False**. `Content\Art\Park` contains only the
37 `_tmp*` directories.

The script's own prediction is at `_staging\build\ingest_gap_props.py:83-85`:

> `3. NO MKDIR / SAVE PYTHON API.  There is no create-directory call in`
> `   EditorAssetLibrary, so if /Game/Art/Park/Foliage/ does not exist the import`
> `   fails and is reported as a MANUAL STEP rather than papered over.`

and it is enforced at `:322-326`:

```python
    if not asset_exists(DEST + "/SM_GapPoplar.SM_GapPoplar"):
        REPORT["manual_steps"].append(
            "%s does not exist yet and there is NO python mkdir API "
```

⛔ **I cannot confirm the MCP half, and I am not going to pretend the check I ran was worth
anything.** `C:\Users\Ignat\.config\opencode\skills\unreal-mcp\SKILL.md` is **135 lines** and
contains **0** occurrences of `CaptureViewport` and **0** of `list_actors` — so it is a *summary*,
not a tool inventory, and a 0-hit grep on it proves nothing about the toolset. **Marked
`UNVERIFIED`.**

What I *can* add, and it is negative evidence worth having: a sweep of **78 404** `.py`/`.ps1` files
under `_staging`, `Source` and `.tools` for `os.makedirs` / `os.mkdir` /
`New-Item -ItemType Directory` returns ~25 hits and **not one of them creates a directory under
`Content\`** — they all target `_staging`, `Saved` or Blender work dirs. **There is no precedent in
this project for scripting a `Content\` subfolder into existence.** Every existing `Content\`
subfolder was made by hand in the Content Browser. Step 3 should be done by hand too, and the
honest one-line receipt is "the folder did not exist; I made it in the Content Browser", not
"there is no API".

### Step 4 — run once. **The failure mode is real and self-reporting; so is the free win (§2).**

`:341-352` is the loop, and note that its three guards all `continue`:

```python
    for name in order:
        row = rows.get(name)
        if row is None:
            REPORT["failed"].append((name, "no measurement row"))
            continue
        if row.get("unit") != "CENTIMETRES":
            REPORT["failed"].append((name, "unit is %s, refusing to import"
                                    % row.get("unit")))
            continue
        nm, obj_path = import_obj(name)
        if obj_path:
            verify(name, obj_path, row)
```

⛔ **The run is genuinely safe to perform even though it will fail.** Nothing in the loop mutates a
placed actor: `import_obj` writes only under `DEST`, `verify` only reads, and the placement table is
`print`ed at `:415-438` for a human to paste — *"does NOT save the level"*, `:415`.

⛔ **The measurement gate is satisfied.** `:314-317` hard-returns 1 if the measurements file is
missing; it is present at `_staging\foliage\measurements.json`, **15 528 B**, 671 lines, with
`park` = 10 rows and `gap` = 9 rows. All 10 park rows carry `unit = CENTIMETRES`, so the `:346`
guard passes and the failure, if any, is **only** the missing folder.

All 10 measured extents and triangle counts, re-read from the JSON this session (the brief's ten
figures are **all confirmed**; note the number after each name in the brief is *tris*, not cm, and
`LampPost` is the only one the brief gave in both):

| mesh | tris | X cm | Y cm | Z cm | `s1` | `usemtl` | `verts == 3×faces` |
|---|---|---|---|---|---|---|---|
| `SM_ParkLampPost` | 2 952 | 138.36 | 72.59 | 432.06 | 1 | 1 | 8 856 = 3×2 952 ✓ |
| `SM_ParkGlobeLamp` | 2 972 | 60.05 | 60.07 | 396.11 | 1 | 1 | 8 916 ✓ |
| `SM_ParkFencePost` | 296 | 26.10 | 26.10 | 160.08 | 1 | 1 | 888 ✓ |
| `SM_ParkFenceRun` | 1 824 | 426.13 | 26.20 | 160.21 | 1 | 1 | 5 472 ✓ |
| `SM_ParkBench` | 960 | 179.40 | 59.71 | 92.69 | 1 | 1 | 2 880 ✓ |
| `SM_ParkBin` | 1 658 | 73.12 | 71.28 | 202.06 | 1 | 1 | 4 974 ✓ |
| `SM_ParkBusStop` | 1 862 | 432.26 | 218.32 | 274.17 | 1 | 1 | 5 586 ✓ |
| `SM_ParkMonumentBase` | 108 | 120.12 | 120.15 | 120.11 | 1 | 1 | 324 ✓ |
| `SM_ParkGate` | 2 436 | 584.05 | 84.14 | 425.10 | 1 | 1 | 7 308 ✓ |
| `SM_ParkKiosk` | 780 | 312.17 | 355.12 | 308.12 | 1 | 1 | 2 340 ✓ |

⛔ **Two script claims the runbook inherits are false, and both concern the report, not the import.**

- **`get_num_triangles` is never called.** Grep of all 442 lines: the only mention is the docstring
  at `:63`. Harmless, but the header at `:22-63` presents a verified call list that includes a call
  the file does not make.
- **`:374-375`'s claim about `verify()` is false for anything but a first import.** `:249` reads the
  untrusted channel:

  ```python
          b = sm.get_editor_property("bounds")
  ```

  while the header at `:72-77` says the report reads *"from `task.imported_object_paths` /
  task.result` … and only treats `get_bounds()` as corroboration"*. In the code, `verify()` reads
  **only** `get_bounds()`; `imported_object_paths` is used at `:220-227` purely to decide *whether*
  the import produced anything. **The 100×-scale verdict at `:260-267` therefore rests entirely on
  the channel the header calls untrustworthy.** For this run that is harmless — all 19 destinations
  are new, so nothing is stale — but the header's reassurance does not apply and should not be
  quoted.

- ⛔ **`:214` `setp(task, "save", False, "AssetImportTask")     # main thread saves`** — the run
  alone persists nothing. Confirmed, and Step 5 is mandatory.

### Step 5 — read `scale_verdicts`, then save by hand. **CONFIRMED.**

`:366-368` prints the verdicts; `:394-395` writes the machine-readable copy:

```python
    with open(os.path.join(HERE, "ingest_gap_props_report.json"), "w") as fh:
```

and `:396` closes with the instruction itself:

```python
    L("[FOLIAGE] ===== done.  NOTHING WAS PLACED.  Save the level yourself. =====")
```

⚠ **Read `scale_verdicts` before saving, and read `preexisting` too.** `:369-375` fires its
staleness warning *only* when `REPORT["preexisting"]` is non-empty. On the intended first run it
is empty, so that warning will be silent — which is correct behaviour, and also means the run gives
you no positive signal that it took the trustworthy branch. The verdict to actually read is
`REPORT["scale_verdicts"]`, and on a first import the `slots=%d` suffix at `:278` is worth a glance
because a `slots=0` would mean the mesh imported with no material slot at all.

---

## 2. The free win: `read_lights()` runs even when every import fails

⛔ **CONFIRMED from the code, and the brief is right that this is free.**

`ingest_gap_props.py:354` is **after** the loop and is not inside it:

```python
    lights = read_lights()
```

The loop at `:341-352` only ever `continue`s; there is no `break`, no `return`, no `sys.exit`. So
with the folder absent and all 19 imports failing, `read_lights()` at `:281-308` still executes.

Its two dependencies are both satisfied:

- **`measurements.json`** — `:314` returns 1 *before* the loop if it is missing. It is present
  (15 528 B), so control reaches `:354`.
- **`EditorActorSubsystem`** — `:288` is the only gate:

  ```python
      if not have("EditorActorSubsystem"):
  ```

  and `:295-296` uses the core-registered subsystem:

  ```python
          sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
          actors = sub.get_all_level_actors()
  ```

  The filter is a **substring test on the class name**, `:303`:

  ```python
          if "PointLight" not in cn:
              continue
  ```

### ⛔ CORRECTION — the count is 11, but the script's stated reason for needing this is stale.

The brief asks what "the 11 `PointLight_*` positions will be read from". **11 is right**, and two
independent instruments agree:

- `_staging\park_census.json`, `by_class`: `PointLight = 11`, plus `DirectionalLight = 1` and
  `SkyLight = 1`. This census is the 10-01 one — `actor_count = 314`, after all placement.
- `_staging\build\art_pass_park_probe.json`, `lights`: 11 `PointLight` entries, `PointLight_0`
  through `PointLight_10`, read from `actor_source = EditorActorSubsystem`.

⛔ **But the script's docstring is out of date, and it is the reason the runbook thinks a live read
is needed.** `_staging\build\ingest_gap_props.py:284-287`:

> `    Read-only.  The 11 lights exist in the level but their coordinates are not`
> `    recorded in any dump on disk -- the newest park inventory is from 26.09 and`
> `    carries 4 lights -- so the plan's lamp positions are NOMINAL and this is`
> `    where the real ones are recovered.`

Both halves of that are now false. A **30.09** dump carries all 11 with positions
(`art_pass_park_probe.json`, written 09/30/2026 10:14:17). The 26.09 dump it means is
`_staging\animfix\park_actors.json` (09/25/2026 21:41:46), which does list only
`PersistentLevel.PointLight_0` … `PointLight_3`.

**Running `read_lights()` is still the right call** — the dump is four days older than the census,
and it is **demonstrably incomplete as a light census**: its `lights` array holds 12 entries (11
PointLight + 1 DirectionalLight) and **omits `SkyLight_0`**, which the 10-01 census records. So it
is the right call *for a different reason than the docstring gives*.

**What it closes:** the report's `SODIUM LIGHTS FOUND IN THE LEVEL: %d` block at `:380-382`, plus
`REPORT["lights_found"]` in `ingest_gap_props_report.json`. **What it does not close:** nothing
about the 7 buried lamps — `read_lights()` reads *lights*, and the burial is a *fixture* defect.
It supplies the input to §3's guard and nothing more.

---

## 3. The 7 lamps: exact transforms, the arithmetic, and a guard that is now provable

### 3.1 The wall geometry, from source

`_staging\build\art_pass_park_v2.py:231-239`:

```python
WALL_NORTH_Y = 1500.0
WALL_NORTH_X = (-1440.0, -720.0, 0.0, 720.0, 1440.0)
WALL_SOUTH_Y = -1150.0
WALL_SOUTH_X = (-1390.0, -570.0, 570.0, 1390.0)
WALL_WEST_X = -1800.0
WALL_EAST_X = 1800.0
WALL_SIDE_Y = (-818.75, -156.25, 506.25, 1168.75)
WALL_LOCAL_THICKNESS_CM = 0.8              # probe bounds size_cm[1] for SM_ParkWall
WALL_HALF_CM = WALL_LOCAL_THICKNESS_CM * FAMILY_A_ACTOR_SCALE / 2.0   # = 40 cm
```

⛔ **`WALL_HALF_CM = 40` is independently confirmed by measurement, not by inheritance.**
`_staging\build\art_pass_park_probe.json` → `bounds` → `/Game/Art/Park/SM_ParkWall` reads
`size_cm: [8.1, 0.8, 2.2]` and `extent_cm: [4.1, 0.4, 1.1]`. The **Y** size is 0.8 local units;
× 100 (`FAMILY_A_ACTOR_SCALE`, `:227`) = 80 cm thick; ÷ 2 = **40 cm**. Inner faces from `:257-260`:
`PARK_X0 = -1760`, `PARK_X1 = +1760`, `PARK_Y0 = -1110`, `PARK_Y1 = +1460`.

⛔ **The park is 36 × 26.5 m — confirmed as the OUTER extent.** X: −1800…+1800 = 3 600 cm =
**36.0 m**. Y: −1150…+1500 = 2 650 cm = **26.5 m**. The walled *interior* is 35.2 × 25.7 m. Any
citation should say which.

### 3.2 ⛔ CORRECTION — it is 7 lamps, but not "at y=1500 / x=±1800"

The brief's phrasing omits the south wall. Positions are on disk at
`_staging\phaseB_2026-10-01\dedup_L_ParkNight.json` (`utc` `09/30/2026 23:55:54`, `killed` 11,
`kept` 11, `label_only_collisions` 30, **`fails` 0**), `kept` bucket:

| actor | label in that dump | pos (cm) | on which centreline |
|---|---|---|---|
| `StaticMeshActor_107` | `AAA_Lamp_01` | (990, 990, 0) | none — plaza |
| `_108` | `AAA_Lamp_02` | (−990, 990, 0) | none — plaza |
| `_109` | `AAA_Lamp_03` | (−990, −990, 0) | none — plaza |
| `_110` | `AAA_Lamp_04` | (990, −990, 0) | none — plaza |
| **`_111`** | `AAA_Lamp_05` | (−1200, **1500**, 0) | north |
| **`_112`** | `AAA_Lamp_06` | (0, **1500**, 0) | north |
| **`_113`** | `AAA_Lamp_07` | (1200, **1500**, 0) | north |
| **`_114`** | `AAA_Lamp_08` | (−1200, **−1150**, 0) | **south** |
| **`_115`** | `AAA_Lamp_09` | (1200, **−1150**, 0) | **south** |
| **`_116`** | `AAA_Lamp_10` | **(−1800**, 400, 0) | west |
| **`_117`** | `AAA_Lamp_11` | (**1800**, 400, 0) | east |

So **7 buried: 3 north + 2 south + 1 west + 1 east.** The brief's *count* is right; its enumeration
was missing `y = −1150`. The brief's own deltas (`_114`/`_115` **+175** in y) are consistent with the
south wall, so the arithmetic was derived correctly — only the prose was short.

### 3.3 Burial depth

`SM_Park_Lamp`'s half-extents are **63.7 cm (X) / 34.9 cm (Y)**, from
`Research\art_pass_park_2026-09-30.md:341` (`70.4 × 38.6 × 387.1` at import, actor scale `1.8083`),
corroborated by `Research\asset_sources_wave_2026-09-30.md:185` (`704 × 386 × 3 871`).
⛔ These two figures are **inherited from research docs, not re-measured by me** — the raw bounds
are not in any dump I could reach. Marked `UNVERIFIED` at source; the arithmetic below is exact
*given* them, and §3.5 says how to re-measure them in the same run that reads the lights.

At `(x, 1500)` a lamp's Y extent is **[1465.1, 1534.9]**, entirely inside the wall body
[1460, 1540]. The masonry height is `_staging\geo\gen_props.py:312` `wall_h = 1.15      # masonry
height`, with `:314` `m.box((-h, 0.0, -th), (h, wall_h, th), "Stone")`. So the lamp's **bottom
1.15 m is inside concrete** and its upper **5.85 m** of the 7.00 m post towers above a 1.15 m
parapet. **That is the whole reason this survived a 10-01 census: the visible part looks correct.**

### 3.4 The corrected transforms

Rule: service gap **S = 100 cm** from the wall's inner face to the nearest point of the lamp's
bounding box, along the wall's normal. Centre = inner face ∓ (S + half-extent on that axis).

- N/S walls — normal Y, half-Y **34.9** → offset **134.9**
- E/W walls — normal X, half-X **63.7** → offset **163.7**

| actor | now | **target** | Δ | arithmetic |
|---|---|---|---|---|
| `_111` | (−1200, 1500, 0) | **(−1200, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| `_112` | (0, 1500, 0) | **(0, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| `_113` | (1200, 1500, 0) | **(1200, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| `_114` | (−1200, −1150, 0) | **(−1200, −975, 0)** | y **+175** | −1110 + 100 + 34.9 = −975.1 |
| `_115` | (1200, −1150, 0) | **(1200, −975, 0)** | y **+175** | −1110 + 100 + 34.9 = −975.1 |
| `_116` | (−1800, 400, 0) | **(−1596, 400, 0)** | x **+204** | −1760 + 100 + 63.7 = −1596.3 |
| `_117` | (1800, 400, 0) | **(1596, 400, 0)** | x **−204** | 1760 − 100 − 63.7 = 1596.3 |

Rounded to integer cm, every clearance clears 100 cm:

- `_111`–`_113`: near edge 1325 + 34.9 = 1359.9 → gap to 1460 = **100.1 cm**
- `_114`–`_115`: near edge −975 − 34.9 = −1009.9 → gap to −1110 = **100.1 cm**
- `_116`: near edge −1596 − 63.7 = −1659.7 → gap to −1760 = **100.3 cm**
- `_117`: near edge 1596 + 63.7 = 1659.7 → gap to 1760 = **100.3 cm**

**Z stays 0** — the base sits on the ground, and the mesh's own 387.1 cm × 1.8083 puts the head at
700 cm, which is where the lights already are.

⛔ **These four need no change:** `_107`/`_108`/`_109`/`_110` at (±990, ±990, 0) — free-standing in
the open plaza. ⛔ And **address the actors by object path, never by label** — §3.6.

### 3.5 ⛔ THE WARNING THAT DECIDES SAFETY — and the runbook's version of it is aimed at nothing

The brief says: *"the `PointLight`s must move by the same Δ, and their (x,y) are `UNVERIFIED` — if a
light is already inboard, a −175 y Δ overshoots into the wall."*

⛔ **The (x,y) are not `UNVERIFIED`. They are on disk, and they coincide exactly.**
`_staging\build\art_pass_park_probe.json` → `lights`:

| light | loc | fixture at the same (x,y) |
|---|---|---|
| `PointLight_0` | (989.95, 989.95, 700) | `_107` (990, 990) |
| `PointLight_1` | (−989.95, 989.95, 700) | `_108` |
| `PointLight_2` | (−989.95, −989.95, 700) | `_109` |
| `PointLight_3` | (989.95, −989.95, 700) | `_110` |
| **`PointLight_4`** | (−1200, **1500**, 700) | **`_111`** |
| **`PointLight_5`** | (0, **1500**, 700) | **`_112`** |
| **`PointLight_6`** | (1200, **1500**, 700) | **`_113`** |
| **`PointLight_7`** | (−1200, **−1150**, 700) | **`_114`** |
| **`PointLight_8`** | (1200, **−1150**, 700) | **`_115`** |
| **`PointLight_9`** | (−1800, **400**, 700) | **`_116`** |
| **`PointLight_10`** | (1800, **400**, 700) | **`_117`** |

The coincidence is by construction, and the intent is written down —
`_staging\build\art_pass_park_v2.py:458-461`:

> `why="All ELEVEN park PointLights sit at z=700 with has_mesh_component=`
> `    false -- they are bare orbs. Target height is 700 cm precisely so`
> `    the housing's emissive head lands where the light already is. This`
> `    is the v1 fix done with a DERIVED scale instead of a typed 100."`

**So the hazard the runbook fears cannot occur: every one of the 7 wall lights is on the *same*
centreline as its fixture, so moving both by the same Δ keeps them coincident and moves both
inboard.** The 30.09 dump is four days older than the 10-01 census, so the *pairing* is one
instrument strong; §3.6 is how to make it two.

⛔ **The real risks are two, and neither is the one named.**

1. **Moving the 4 plaza lights.** A rule written as "move every light" displaces
   `PointLight_0..3` at (±989.95, ±989.95, 700) by 175–204 cm for no reason. `PLAZA_KEEPOUT_CM = 560`
   (`:247`), so 204 cm stays inside it and no wall is involved — but the plaza corners are the most
   visible lights in the level and four of them would visibly shift.
2. **Label-based selection.** ⛔ **The labels disagree across three dumps**: `AAA_Lamp_05` (dedup
   JSON), `StaticMeshActor_111` (census), `ParkLamp_N0` (per the 10-04 lamp report). Any script
   selecting by `get_actor_label()` may match nothing, or match the wrong one. **Select by object
   path only.**

### 3.6 The procedure, and the guard

**Order matters: read, then decide, then move. Never move first and check afterwards.**

```
STEP A  READ (free — see §2; runs even if all 19 imports fail)
  A1  read_lights() output / REPORT["lights_found"] -> 11 rows of
      (label, class, x, y, z).  KEEP THIS FILE. Do not proceed without it.
  A2  re-read the 11 lamp actors' locations, by OBJECT PATH:
        sub.get_actor_level_actors()  or  get_all_level_actors()
        -> filter on path suffix  .PersistentLevel.StaticMeshActor_111  ... _117
      NOT on label. Expect 7 rows with y in {1500, -1150} or x in {-1800, 1800}.
      If any of the 7 does NOT sit on a centreline -> STOP. The table in §3.4 is stale.
  A3  re-measure the lamp half-extents from the LIVE asset (they are inherited above):
        sm = unreal.load_asset('/Game/Art/Park/SM_Park_Lamp')
        b  = sm.get_bounds()
        (b.box_extent.x, b.box_extent.y)   with actor scale read from _107
      Recompute the two offsets. If either differs from 34.9 / 63.7 by > 1 cm, recompute
      all seven targets. This closes the one inherited number in §3.3.

STEP B  PAIR (this is the guard's input)
  B1  for each of the 7 fixtures, find the light whose (x, y) matches it within 1 cm.
      Expected: _111<->PointLight_4 ... _117<->PointLight_10.  7 pairs.
  B2  ASSERT len(pairs) == 7.  If any fixture has no partner, that fixture does NOT get
      moved — the guard below has nothing to protect it.

STEP C  GUARD — refuse any move that puts a body inside the masonry
  For each pair, compute the post-move nearest-face gap on the moved axis:
      north/south:  gap = abs( (inner_face - new_y) - half_extent_on_that_axis )
      east/west:    gap = abs( (inner_face - new_x) - half_extent_on_that_axis )
      where inner_face = +1460 (N), -1110 (S), -1760 (W), +1760 (E)
  RULE: if gap < 100.0 cm for EITHER member of the pair, ABORT that pair.
  Second RULE, and it is the one the brief asked for: if the light's CURRENT position is
  already inboard (i.e. |current - centreline| > WALL_HALF_CM), then its fixture's delta is
  NOT the light's delta. Compute the light's target from its OWN current position with the
  same S + half-extent rule, and if that disagrees with the fixture's target by > 1 cm,
  ABORT and report — do not silently move them apart.
  Third RULE: PointLight_0..3 must appear in NEITHER delta list.  Assert it.

STEP D  APPLY, then re-read
  D1  set_actor_location with the COMPLETE FVector. Never a partial write.
  D2  re-read all 14 actors (7 fixtures + 7 lights). Assert every gap >= 100.0 and every
      pair still coincident within 1 cm.  Print the table.
  D3  save the level BY HAND.  This is not optional (see §1 step 5).
```

⛔ **The guard's one honest limit.** Steps A and D need a live editor; this lane could run neither,
so the *values* in §3.4 remain derived from two on-disk dumps of different ages (30.09 23:55 for
fixtures, 30.09 10:14 for lights). **Step A is what converts that from two instruments into one
fresh read, and it costs nothing because it rides along with the free win.**

---

## 4. The 10 m ground grid: predictions, computed from the probe's own code

### 4.1 The premise, restated

H1 (non-seamless texture) is **dead**: the wrap-seam difference versus an interior-neighbour control
was Asphalt002 **13.96 vs 19.42** and Concrete **4.92 vs 5.33** — the seam is *quieter* than
ordinary texel variation. There is **no UV scale on the material**; the period **is the mesh UV**,
and `park_ground_lattice_probe.py:218` and `:260` both state it:

> `  _staging/geo/SM_Ground_Park_Geo.obj         U span 12 over 120 m = 10.000 m`
> `#   U min=-5.5  U max=6.5  U SPAN=12  ->  120.000/12 = 10.000000 m per tile`

with `TILE_M = 10.0` at `:267`.

### 4.2 ⛔ The predictions — taken from `predicted_px()`, not from the docstring

I extracted `row_fraction_at_distance`, `distance_at_row_fraction`, `fundamental_px_for_tile` and
`predicted_px` from the 2 450-line probe and ran them on their own constants
(`EYE_CM = 164.0`, `VFOV_DEG = 58.7`, `PITCH_DOWN_DEG = 22.0`, `HFOV_DEG = 88.9`,
`STRIP_LO_F = 0.42`, `STRIP_HI_F = 0.86`, `height_px = 1080`):

| tag | k | tile | **CODE predicted nearest-pair px** | repeats across 36 m |
|---|---|---|---|---|
| `baseline_1.00` | 1.00 | 10.00 m | **85.11 px** | 3.600 |
| **`ctrl_0.25`** | **0.25** | **40.00 m** | **21.59 px** | **0.900** |
| `coarse_0.50` | 0.50 | 20.00 m | **43.05 px** | 1.800 |
| `dense_2.50` | 2.50 | 4.00 m | **197.02 px** | 9.000 |

⛔ **The brief's "k=0.25 predicts 21.6 px" is CORRECT** — 21.59, and it agrees with the module
docstring's 21.5 px to 0.4 %.

⛔ **But the docstring's own 10 m row is wrong, and this is a new finding.** `:88-91` claims:

```
      tile 10 m -> nearest pair  10..20 m -> 50.7 px
      tile 20 m -> nearest pair  20..40 m -> 43.8 px
      tile 40 m -> nearest pair  40..80 m -> 21.5 px     <-- SMALLER, not 4x
      tile  4 m -> nearest pair   4.. 8 m -> 196.8 px
```

The code returns **85.11** for the 10 m tile, a **1.68× disagreement**; the other three rows agree to
within 1.7 %. Arithmetic check: 10 m → `f = 0.7160`, 20 m → `f = 0.7949`, Δ × 1080 = **85.2 px**.
⛔ **The 10 m row is the one that would be quoted — it is the shipped value — and it is wrong by
two-thirds.** The runtime report does not use the docstring: `:1712-1716` prints
`predicted_px(k, 1080)` live, so the receipt will carry 85.11. Quote the report, never `:88`.

### 4.3 `k=0.25` is the decisive rung — and precisely why

Walled interior: x ∈ [−1760, 1760] = 3 520 cm; y ∈ [−1110, 1460] = 2 570 cm.

| k | tile | internal tile boundaries in X | in Y |
|---|---|---|---|
| **0.25** | 4 000 cm | **0** | **0** |
| 0.50 | 2 000 cm | 1 | 1 |
| 1.00 | 1 000 cm | 3 | 2 |
| 2.50 | 400 cm | 8 | 6 |

⛔ **At k=0.25 there is not a single tile boundary inside the walled park in either axis.** A
structure whose coverage is 0.90 of one tile cannot *be* the tile. That is the probe's own logic at
`:2342-2345`:

> `  k=0.25 is the decisive rung: the tile becomes 40 m and the 36 m`
> `  walled park holds 0.90 of ONE tile, so there are ZERO tile`
> `  ...  tile -- a structure with sub-one-tile coverage cannot be the tile.`

**The decision rule, as the probe states it at `:2333-2335`:**

- implied tile ≈ 10.000/k at k=0.25 → **H3 proven**. The lattice IS the UV period.
- implied tile **flat** across k → **NOT H3**. Go to the cvars (the `:2254` "H2 arm": UV held at
  baseline, only UV-independent filters changed).

⚠ **One nuance the runbook should not smooth over.** "k=0.25 predicts 21.6 px and a vanishing
lattice ⇒ H3 proven" is right in spirit but the two estimators **disagree about whether k=0.25 is
measurable at all**, and the probe says so in its own control. `fundamental_px_for_tile` finds a
pair (the 40 m and 80 m lines are both inside the visible 326 cm – 10 825 cm strip), giving
21.59 px. But the ordinal estimator `fit_depth_family` needs ≥ 2 lines whose depth is resolvable,
and `:1793-1807` records that a 40 m tile is **expected to be a null there**:

> `#             # A 40 m tile puts 1 usable line in the strip.  "No fit" is the`
> `#             the candidate k=0.25 is expected to be a null result for exactly`

⛔ **So "no lines at any k" and "lines at the autocorrelation path but no ordinal fit" are two
different nulls and the report distinguishes them.** Either way:

⛔ **A no-lattice result at ANY k means "no lattice measurable" — never "the grid is fixed".** The
probe says this itself at `:2356`: `"  NO CANDIDATE YIELDED AN IMPLIED TILE -- 'no lattice
measurable'."` A negative measurement cannot distinguish "no artifact" from "instrument too weak
at this k", and the probe carries seven controls precisely because that distinction has already
cost this project two false verdicts.

### 4.4 ⛔ The carried "4 m/tile removes the artifact" is wrong in *direction*

k=2.50 → tile 4.00 m → **9.000 repeats across the park instead of 3.600**, and the nearest-pair
signature moves to **197.02 px**. **A 4 m tile makes the lattice 2.5× DENSER.** The probe flags this
at `:297-298` and `:2346-2347`:

> `    ("dense_2.50", 2.50, "4.0 m tile -- 9.0 repeats, 2.5x DENSER. Moves the "`
> `  k=2.50 is NOT a quality fix: a 4 m tile makes the lattice 2.5x`
> `  DENSER (9.0 repeats instead of 3.6).  Measure first.`

**Refuted as stated.** If a lattice is measured at all, 4 m/tile is the *worst* of the four
candidates, not the fix.

---

## 5. Does `k=0.25` mutate a material slot? **YES. Here is the guard, and here is its limit.**

`_staging\build\park_ground_lattice_probe.py`, 2 450 lines. **Every part of the brief's §5 is
confirmed from the code.**

**The mutation.** `:2234`, inside the candidate loop:

```python
            set_tiling(rec, base_u * k, base_u * k)
```

`set_tiling` at `:1426` writes a live float UPROPERTY on the
`MaterialExpressionTextureCoordinate` node, and `:2239`, `:2257`, `:2268` each call
`recompile(mat)`. **The probe writes to `M_Asphalt002` four times (once per candidate) plus once
back to baseline at `:2256`.** Say so plainly: this is not a read-only probe.

**Snapshot before.** `:2189-2206`:

```python
    say("STEP 0 -- snapshot.  Nothing below this line may be permanent.")
    slots_before, slot_err = snapshot_slots(sm)
```
```python
    tiling_before = read_tiling(rec)
```

**Abort before any mutation** if the target is not provable — `:2197-2202`:

```python
    if len(nodes) != 1):
        say("ABORT BEFORE ANY MUTATION: expected exactly 1 TextureCoordinate "
```

**Re-read after EVERY candidate** — `:2242-2246`:

```python
            slots_now, _ = snapshot_slots(sm)
            if slots_now != slots_before:
                say("     *** SLOT ARRAY CHANGED after k=%s: %r -- INVESTIGATE"
```

**Restore in a `finally`, with read-back** — `:2264-2283`:

```python
    finally:
        say("STEP 4 -- RESTORE.  Always runs, including on an exception above.")
        set_tiling(rec, base_u, base_u)
        recompile(mat)
        after = read_tiling(rec)
        same = (after.get("u") == base_u)
```
```python
        say("  RESTORE %s" % ("OK" if "same" else ...))
```

Failure is not cosmetic — `:2358-2360` prints `RESTORE CHECK FAILED -- exit code 3.  Nothing in this
report is` trustworthy, and `restore_ok[0]` gates the exit code.

**Never writes a `.uasset`, never saves the level.** Confirmed by exhaustive grep of all 2 450 lines
for `save_asset|save_level|save_current|write_file|EditorAssetLibrary|\.save\(|SavePackage|
EditorLoadingAndSavingUtils`: the **only** hits are `write_file` at `:133`, `:134`, `:1509`, `:1511`,
`:1514`, `:1515`. And that is fenced — `:333`:

```python
ALLOWED_WRITE_EXT = (".csv", ".html", ".json", ".md", ".py", ".txt")
```

enforced at `:1509` with `say("     REFUSING write_file: %r is not in %r" % (ext, ALLOWED_WRITE_EXT))`.
`.uasset` is not in the tuple. ⛔ *(the grep is proved live: it returned six hits for the term that
does appear and zero for the eleven that do not.)*

⚠ **The guard's limit, stated honestly.** The probe restores the **value** and re-reads it. It does
**not** clear the package's dirty flag, and it never calls `save_asset`. `recompile(mat)` at `:2268`
leaves `M_Asphalt002` **dirty in the editor session with an identical value**. So:

- **Safe as designed**, for the value and for every reference to it.
- **Not** a licence to run it and then save everything. If the operator ends the session with a
  "save all", they persist a recompiled `M_Asphalt002` package that was never saved before.
- **Operational rule: run the probe in its own editor session, and close that session without
  saving.** Then the dirty flag dies with it and the restore is total.

⛔ **A second limit, and it is the sharp one.** `recompile()` is irreversible within the session
in a way `set_tiling` is not. If the restore fails, the report says so and exits 3 — but the
material on disk is still fine, because nothing was ever written. **The probe's non-destructiveness
rests entirely on never saving, not on the restore.** That is the right design; it also means the
restore is a courtesy to the operator's next action rather than the safety mechanism.

---

## 6. `SM_ParkToilet` — the highest-impact missing mesh, and the smaller half of a larger gap

### 6.1 It is the only one of four named shelters that is missing

`GDD.md:77` (read as UTF-8; a PowerShell `Get-Content` renders it as `?` and the line is
unreadable that way):

> `- **Фаза 1 — «Чёрный пруд» (парк, ночь, дождь).** Игнат должен пересечь ночной парк от остановки до дома бабушки. Дед уже вышел на свой обход. Укрытия: кусты, беседка, туалет, карусель.`

**Four shelters: кусты (bushes), беседка (gazebo), туалет (toilet), карусель (carousel).** Three are
placed — bushes as 153 vegetation actors, `SM_Gazebo` and `SM_Carousel` as `FAMILY_A_MESHES`
(`art_pass_park_v2.py:226`). The toilet is absent:

- `SM_ParkToilet` appears in **zero** `.py`, `.json`, `.uasset` or `.obj` files anywhere in the
  repository — only in three 2026-10-04 research `.md` files.
- `Get-ChildItem Content -Recurse -Filter "*Toilet*"` → **0 files**.
- No generator, no `.obj` among the 74 in `_staging\geo\out`, no download record.

⛔ **So this is not a "not imported" item like the 19 in §1. There is nothing to import. It must be
authored from zero.**

### 6.2 ⛔ The kiosk cannot substitute — and the reason is structural, not aesthetic

`GDD.md:77` needs somewhere a player can *hide*. `_staging\geo\gen_park_props.py:751`:

```python
# 8. SM_ParkKiosk -- wooden kiosk, corrugated awning, serving hatch
```

`:758`:

```python
    HZ0, HZ1 = 104.0, 192.0      # serving hatch opening
```

⛔ **Confirmed: the opening is a serving hatch, 104–192 cm above the floor** — a counter you lean at,
not a door you walk through. And the generator says so itself at `:762-763`:

> `#   walls: -Y solid, +-X solid, and +Y built AROUND the hatch opening so the`
> `#   hatch is a real hole. A solid +Y box here z-fights with the board and`

⛔ **And the primitive set contains no boolean.** The full `Mesh` method list in that file is
`tri` (`:81`), `quad` (`:94`), `box` (`:99`), `frustum` (`:109`), `disc` (`:123`), `lathe` (`:136`),
`tube` (`:163`), `ring` (`:202`), `star5` (`:217`), `scroll` (`:256`). **No CSG, no
subtract-with-void, no door aperture, no interior cavity.** The kiosk is a closed box with a hole
in one wall; there is no pit, no vent, and no way to author one with what is on hand. `:773`
records the same failure mode once already: *"A single solid box here (first build) PLUGGED the
hatch."*

### 6.3 ⛔ THE FINDING THAT CHANGES THE PRIORITY: there is no hide mechanic at all

The brief frames this as a missing mesh. **It is not — or rather, the mesh is the smaller half.**
From `Source/GrandpaNight/Character/GNCharacter.h:508-518`:

> `* ⛔ ⛔ THERE IS NO KEY FOR THIS AND NONE IS INVENTED HERE. The seven real`
> `* bindings are Move (WASD+arrows), Look (mouse), Flashlight (F), Listen`
> `* (LeftControl), Crouch (C), Sprint (LeftShift), Jump (SpaceBar) —`
> `* InitializeInputBootstrap, and there is no eighth MapKey in it. E is NOT`
> `* bound: GDD.md:43 reserves E for cover/hide («Укрытия (E)»), and`
> `* ui_spec §2.5 item N-4 files that as a separate `GNIA_Interact` action plus`
> `* a HideVolume actor. Silently taking E here would collide with the GDD's`
> `* own verb and pre-empt N-4.`

and `GNCharacter.h:137-141`:

> `/** GDD.md:167: «прыгает по настилам» — the decking jumps the Tower is built`
> ` *  around. SpaceBar, which GAMEPLAY_LOOP.md §6.5 reserves for breath-hold`
> ` * *inside a HideVolume*; that volume does not exist yet, so Space is free`

Instrument receipt: `Select-String` over `Source\**\*.cpp,*.h` returns `HideVolume` **2 hits** (both
in those two comments) and `GNIA_Interact` **1 hit** (in the comment above), against a
`class .*Interact` control of **0**. So there is **no `HideVolume` actor class, no
`GNIA_Interact` action class, and no `E` binding.**

⛔ **Consequence: authoring `SM_ParkToilet` would not make it "the hiding place the player is told to
use".** It would make it a shed. Four things are missing, and the geometry is one of them:

| # | Missing | Evidence |
|---|---|---|
| 1 | `SM_ParkToilet` geometry | §6.1 — nothing on disk |
| 2 | `AHideVolume` actor class | `GNCharacter.h:139` *"that volume does not exist yet"* |
| 3 | `GNIA_Interact` input action | `GNCharacter.h:513-514`, `ui_spec §2.5 item N-4` |
| 4 | the `E` binding | `GNCharacter.h:511-512`, `GDD.md:43` reserves it |

⛔ **And the brief's phrase "the only hiding place the player is told to use" is wrong in a way that
understates the problem.** The player is told to use **four**; three are placed but **none of the
four is functional**, because items 2–4 do not exist. **The correct statement is: the park has no
hiding mechanic, and the toilet is the most visible symptom of that, not the cause.**

### 6.4 What authoring it would take

**Geometry (small, and there is a proven pattern).** A `gen_park_props.py`-style function using the
existing primitives, with a real interior: four walls, a roof, and a **door aperture built as four
boxes around the opening** — the same technique the kiosk already uses successfully at `:768-771`,
since there is no boolean. Interior ≥ ~1.2 × 1.2 m so a 164 cm capsule fits; a vent slot high on a
side wall for the "am I seen?" read the GDD implies; the whole thing at **centimetres, scale 1**, per
`AGENTS.md` §2.2's second family. Then `measure_props.py` → a `measurements.json` row with
`unit = CENTIMETRES` → an `ASSETS` entry → import.

**Wiring (this is the real cost, and it is C++).** An `AHideVolume` brush class; a
`GNIA_Interact` `UInputAction` with `E` mapped; the enter/exit state on `GNCharacter` with the
breath-hold on `SpaceBar` that `GNCharacter.h:139-141` explicitly reserves; the AI side, so
`GNThreat` treats an occupied volume as cover; and the interaction prompt.

⚠ **Two of those are decisions this project has twice got wrong by guessing.** `GNCharacter.h:513`
records that `ui_spec §2.5 item N-4` is the filed design, and `:516-518` says the key is *"reported
as an LO / Config decision rather than guessed at"* — the same call already made for `Peek`. **Take
the same route: build the volume and the interaction, leave the binding as the reported decision,
do not bind `E` on your own initiative.** Binding it would "collide with the GDD's own verb and
pre-empt N-4" in the author's own words.

**Cost ranking, honestly:** the toilet mesh is a **half-day** item and the mechanic is a **multi-day**
one. If the goal is "the player can hide", the mesh is not where the time goes.

---

## 7. Corrections to the brief, and the `UNVERIFIED` register

| # | Brief's claim | Verdict |
|---|---|---|
| 1 | 19 meshes authored and never imported; `Test-Path` on the folder → False | **CONFIRMED** |
| 2 | all ten extents/tris, `objs=1 usemtl=1`, `verts == 3×faces` | **CONFIRMED**, re-read from `measurements.json` |
| 3 | 37 `_tmp*` dirs, 2 non-empty, 6 files, 8 023 812 B | **CONFIRMED byte-for-byte** |
| 4 | all six are 0-ref duplicates with live copies elsewhere | **5 of 6.** `_d_LOD0`'s geometry is *embedded* in `SM_Park_BarkLitter.uasset`, not duplicated beside it. Deleting is still safe. |
| 5 | fingerprints of 95 B and 141 B | **CONFIRMED and re-derived.** Plus 40/49/49/1 154 B for the other four. |
| 6 | `import unrenamed` | **CONFIRMED**, and the load-bearing reason is `replace_existing=True` at `:211`, not the underscore. |
| 7 | `:214 save=False`; step 5 is a manual save | **CONFIRMED** (`:214`, `:396`) |
| 8 | importer does not do the fresh-name dance; `get_num_triangles` never called; `:249` is the untrusted channel | **CONFIRMED, all three** |
| 9 | 7 lamps at `y=1500` / `x=±1800` | **7 is right; the enumeration is short** — it is 3 north (y=1500), **2 south (y=−1150)**, 1 west, 1 east |
| 10 | burial 1.15 m, visible 5.85 m | **CONFIRMED** — `gen_props.py:312` `wall_h = 1.15`, and 1.15 + 5.85 = 7.00 m |
| 11 | corrected deltas −175/+175/±204, all ≥100.1 cm clear | **CONFIRMED and re-derived** (100.1 / 100.3 cm) |
| 12 | **`PointLight` (x,y) are `UNVERIFIED`** | **REFUTED.** On disk at `art_pass_park_probe.json`, and each of the 7 is at *exactly* its fixture's (x,y). Pairing is 1:1 by construction (`art_pass_park_v2.py:458-461`). |
| 13 | **"a −175 y Δ could overshoot into the wall"** | **REFUTED for all 7.** Every wall light is on the same centreline as its fixture, so both move inboard together. The real risks are moving `PointLight_0..3` and label-based selection. |
| 14 | `read_lights()` runs even with the folder absent | **CONFIRMED from `:341-354`** |
| 15 | "the 11 `PointLight_*`" | **11 CONFIRMED** by two instruments — but the *script's* stated reason for the read (`:284-287`, "newest inventory is 26.09 and carries 4 lights") is **stale**; a 30.09 dump carries all 11. That dump does omit `SkyLight_0`, so it is not a complete light census. |
| 16 | H1 dead; no UV scale; period is the mesh UV at 10.000 m/tile | **CONFIRMED** (`:218`, `:260`, `:267`) |
| 17 | `k=0.25` predicts 21.6 px | **CONFIRMED — 21.59 px from `predicted_px()`** |
| 18 | — | **NEW.** The probe's own docstring `:88` gives the 10 m tile as **50.7 px**; the code returns **85.11 px**. Three rows agree to 1.7 %, the shipped-value row is wrong by 1.68×. Quote `:1712-1716`'s runtime print, not `:88`. |
| 19 | "4 m/tile removes the artifact" is wrong — 4 m makes it 2.5× denser | **CONFIRMED** — 9.000 vs 3.600 repeats; 197.02 px |
| 20 | probe snapshots, re-reads per candidate, restores in `finally` with read-back, never writes a `.uasset`, never saves | **CONFIRMED**, all five, with lines |
| 21 | — | **NEW.** It **does** mutate: `:2234` ×4 candidates + `:2256`, each followed by `recompile(mat)`. The guard restores the *value*; it does **not** clear the dirty flag. Run it in a throwaway session and close without saving. |
| 22 | probe has seven green controls | **CONFIRMED** — A, A2, B, C, D, E, F (`:1725`, `:1776`, `:1903`, `:1957`, `:2027`, `:2086`) |
| 23 | kiosk opening is a serving hatch at 104–192 cm; no pit/vent/boolean | **CONFIRMED** — `gen_park_props.py:758`, and the primitive list `:81-256` has no CSG |
| 24 | `SM_ParkToilet` is the highest-impact missing mesh | **CONFIRMED as the highest-impact missing MESH, and refuted as the priority.** `GNCharacter.h:508-518` and `:137-141`: no `HideVolume`, no `GNIA_Interact`, no `E` binding. The park has **no** hiding mechanic; the toilet is its most visible symptom. |

**`UNVERIFIED`, and not to be quoted without saying so:**

- **"No MCP mkdir exists."** The skill file `unreal-mcp\SKILL.md` is a 135-line summary with **0**
  occurrences of `CaptureViewport` or `list_actors`, so a 0-hit grep there proves nothing. What is
  proved: the folder is absent, and `ingest_gap_props.py:83-85` / `:322-326` emit a MANUAL STEP. A
  78 404-file sweep found **no** script in this project that creates a `Content\` subfolder — make
  it by hand.
- **Lamp half-extents 63.7 / 34.9 cm.** Inherited from two research docs
  (`art_pass_park_2026-09-30.md:341`, `asset_sources_wave_2026-09-30.md:185`); the raw bounds are in
  no dump I could reach. `art_pass_park_probe.json` → `bounds` does **not** list `SM_Park_Lamp`
  (it predates the lamp placement). Step A3 closes this in the same run as the light read.
- **`vFOV = 58.7°`.** The probe says so itself at `:406-408`: *"VFOV is the single largest UNVERIFIED
  term in the whole probe -- no script in this project states the editor viewport FOV."* CONTROL F
  exists to measure the sensitivity. **The RATIO verdict is admissible; any absolute tile figure is
  not** (`:2143-2147`).

**One methodological note for whoever runs this.** The `/Game/Art/Park/_tmp` needle matching **247**
live assets is a new member of the family in `AGENTS.md` §3 trap 6: *a name that matches everything
carries no information either.* A byte scan can prove **presence**, never **provenance** — only a
context dump around the hit, or a `get_actor_location` read, tells you which.

---

## 8. What I did not do

No build, no test run, no editor, no MCP call. No `.uasset` or `.umap` opened for write. No existing
file modified. **Nothing committed.** The only artifact is this document.

Two claims in this report rest on instruments I could run without the editor — the byte scan and the
extracted pure-math functions. Everything about the *live* level (§3's actual positions, §2's actual
light read, §6's hide mechanic) is read from **source files and on-disk dumps**, with the file and
line given in every case, and is marked `UNVERIFIED` where the dump is older than the census.