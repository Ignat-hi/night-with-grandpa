# L_FactoryNight AAA pass — factory lane, 2026-09-30

**Lane:** factory art pass. **Files I own and wrote:**
`_staging/build/art_pass_factory.py` · `Saved/dl/factory/*` ·
`Research/art_pass_factory_2026-09-30.md` (this file) · `Saved/shots/factory_aaa_*`.
**Nothing else was created, edited or deleted. No other lane's level was touched.
No file in `Config/` was touched. Zero purchases. No login of any kind.**

> ## ⛔ STATUS: THE PLACEMENT AND CAPTURE STAGES DID NOT RUN.
> The shared editor lock `_staging/editor.lock` was created by another lane at
> **09/30/2026 08:08:02** and was still held when I finished. I waited **~35
> minutes** across two attempts and did not take it. An `UnrealEditor-Cmd`
> (PID 196280, started 08:17:18) was running throughout and its CPU time rose
> from 931 s to 996 s across my session, so it was a live build/run, not a
> stale lock. **No asset was imported, no actor was placed, no light or
> reflection capture was added, and the level was not saved.** Everything in
> §4–§6 is authored, downloaded, measured and ready; nothing in §7 happened.
> That is the single most important sentence in this document.

---

## 1. What the factory looked like

I opened six existing captures with the `read` tool and judged them by eye.
All of them **predate the current `.umap`** (`L_FactoryNight.umap`, 263 119 B,
last write **29.09.2026 21:06:52**), so they are evidence of their capture date
and nothing more.

| capture | bytes | captured | what is in it |
|---|---:|---|---|
| `Saved\shots\factory_fix_png\f20_along_s_wall.png` | 959 213 | 28.09 06:00 | the decisive frame |
| `Saved\shots\factory_png\f20_along_s_wall.png` | 953 604 | 28.09 05:53 | same pose, earlier pass |
| `Saved\shots\fac_overview.png` | 573 355 | 27.09 22:24 | top-down |
| `Saved\shots\fac5_aisle.png` | 659 202 | 27.09 22:41 | eye level, down the hall |
| `Saved\shots\fac5_bay.png` | 842 878 | 27.09 22:41 | framed by columns |
| `Saved\shots\fac_wide.png` | 404 278 | 27.09 01:02 | wide |

**`f20_along_s_wall.png` is exactly as described and the contrast is real.** The
left third is an amber-orange **coursed masonry** wall — regular rectangular
coursing, clearly textured, saturated by warm light. To its right, in the same
frame and the same light, the floor is **completely flat untextured grey** with
zero material detail. Upper right: red industrial ceiling structure (girders
and rectangular ducting) and an overhead gantry crane in silhouette. Yellow
lines trace the floor edge — that is **editor debug wireframe**, not level
content, and it is present in the other captures too.

**The floor has no texture on it in any view.** Not "a grey grid" — no
material at all. That is what a 1-`VectorParameter`, 0-texture-sample
placeholder renders as, and it is consistent with `defaultMat` (see §2).

**A correction to the brief's premise: there is no grey grid.** I looked for
one specifically. In `fac_overview.png` (top-down) the floor is **uniformly
flat dark grey with no grid whatsoever**, and in `fac5_bay.png` it is **uniformly
flat blue-grey, again no grid**. A grid appears only in the two grazing-angle
views, at roughly 1 m spacing and fading with distance. A grid that is absent
from a top-down view and a near-orthogonal view, and present only at grazing
incidence, is a **moiré/aliasing signature of a flat untextured plane**, not a
grid material. Combined with the exposure trap
(`Research/CAPTURE_EXPOSURE_ARTIFACT.md`: never judge brightness or surface
from a single frame), I am recording the "grid" as **not established**.

**Other things I saw that are worth naming:**

- **26 identical repeated objects** in the right third of `fac_overview.png`,
  laid out in a regular grid. That is a repetition defect: one mesh instanced 26
  times with no variation, visible instantly from above. Nothing in this lane
  addressed it (see §8).
- The colour story is **coherent and deliberate** — red/amber industrial, warm
  sodium, cool blue-grey fill. This is not a greybox and importing more
  geometry would attack a problem that does not exist. The prior lane's
  measurement of that (0 `/Engine/BasicShapes`, 82 `SM_` tokens → 15 real mesh
  assets) is confirmed: I read the `.umap` import table directly and it lists
  exactly 15 `/Game/Art/...` mesh assets and **zero** `/Engine/BasicShapes`
  references.
- Two red point lights are visible as glowing dots down the hall; the
  illumination is entirely point-light driven with no directional shaping.

### The level's actual contents, measured from the `.umap`

I parsed the actor objects and the import table myself (the file is an
uncompressed legacy-format UE package, magic `0x9E2A83C1`, and its actor data
is plain ASCII inside the binary, so this is a real measurement and not a
guess):

| | count |
|---|---:|
| **all** actor objects | **111** |
| `StaticMeshActor` | **87** |
| `PointLight` | **11** |
| `DirectionalLight` | 2 |
| `PlayerStart` | 2 |
| `AudioVolume` | 2 |
| `SkyAtmosphere` / `SkyLight` / `ExponentialHeightFog` | 1 each |
| `TargetPoint` / `NavMeshBoundsVolume` / `PostProcessVolume` | 1 each |
| `GrandpaNight.GNThreat` (`BP_Threat_C_0`) | 1 |
| **`SpotLight`** | **0** — confirmed, gap 1 is real |
| **`ReflectionCapture`** | **0** — confirmed, gap 2 is real |
| `/Engine/BasicShapes` references | **0** — confirmed, not a greybox |

Also measured: `RecastNavMesh-Default` **is** present in `L_FactoryNight`, so
the factory has a navmesh actor (unlike Tower and Home, which bake none).
The floor's geometry is `SM_FactoryFloor_v2` — 12 000 × 12 000 cm, a **120 m
slab**, 5 cm thick, single flat plane with no interior subdivision. It is 30×
the wall's area in plan and there is nothing in the middle of the room to
break it up.

---

## 2. ⛔ THE PER-ACTOR OVERRIDE — the brief's "single most important finding" is REFUTED as stated, and the truth is more interesting

**The brief asked me to verify this myself, and it does not survive
verification. Its evidence is refuted. Its conclusion is unresolved.**

### 2.1 The evidence is refuted: the `WorldGridMaterial` import is level boilerplate

The prior lane's reasoning was: `WorldGridMaterial` is in the `.umap` import
table, a package only references what it uses, therefore the floor actor
carries a `WorldGridMaterial` override. The first clause is right. The
inference is not, and a **four-level control** kills it:

| level | `/Engine/EngineMaterials/WorldGridMaterial` imports | bare-name hits | `OverrideMaterials` name entry | `StaticMeshActor`s |
|---|---:|---:|---:|---:|
| `L_ParkNight` | **1** | 2 | 1 | 38 |
| `L_FactoryNight` | **1** | 2 | 1 | 87 |
| `L_TowerNight` | **1** | 2 | 0 | 23 |
| `L_HomeDawn` | **1** | 2 | 0 | 19 |

In **all four** levels the import appears exactly once, in the same position:
immediately after `WorldSettings` in the import table, in the same relative slot
between `WalkableFloorZ`/`WorldSettings` and the `/Game/Art/...` imports. A
factory-floor override cannot be a thing the park, the tower and the house all
do identically. **`WorldGridMaterial` is a level-wide default import. It is
not evidence of anything on the floor.**

### 2.2 The conclusion is *not* established, and I will not pretend otherwise

There **is** a real, unexplained signal, and it is the one the prior lane
should have been looking at. `OverrideMaterials` appears in the **name table**
of `L_ParkNight` and `L_FactoryNight` and is **completely absent** from
`L_TowerNight` and `L_HomeDawn` — which nonetheless have 23 and 19
`StaticMeshActor`s respectively.

That is genuinely asymmetric and it is not explainable by "every mesh actor
serialises the property", because then Tower and Home would carry the name
too. So *something* in Park and Factory caused that property to be tagged.

**But a name-table entry cannot settle the question, and I am not going to let
it.** The name table is **deduplicated**: one entry serves all 87 actors, so it
cannot name the actor. And a property name enters the name table whether the
value is **populated or tagged-but-empty** — one actor touched by the editor's
material UI records the name without any element being written. There is no
bit in the name table that distinguishes those two cases.

**Honest verdict, stated at the strength the evidence supports:**

- The prior lane's *stated basis* is **refuted** (§2.1).
- A per-actor override is **neither confirmed nor refuted**. It is possible,
  and the `OverrideMaterials` asymmetry is weak supporting evidence for it,
  but "weak supporting evidence" is not "measured".
- The **only** instrument that settles it is reading `override_materials` on
  live actors. That is `stage_diagnose()` in my script, and it is **queued and
  unrun**.
- **This is the trap this project keeps hitting**: a name-table hit, an import
  hit and a log-line hit were all treated as *values* rather than as *pointers*.
  AGENTS.md §2.4 is explicit that a permanent anchor in a rotating log is
  fiction; a deduplicated name entry is the same species of error.

### 2.3 What actually explains the flat grey floor

If there is no override, the floor's appearance is fully accounted for:

| | measured |
|---|---|
| `Content\Art\Factory\SM_FactoryFloor_v2.uasset` | 78 620 B |
| its imports | `/Game/Art/Factory/defaultMat` **only** |
| `/Engine/` references in it | **0** |
| `Content\Art\Factory\defaultMat.uasset` | 9 337 B |
| `MaterialExpressionVectorParameter` in it | **1** |
| `MaterialExpressionTextureSample*` in it | **0** |
| `/Engine/` references in it | **0** |

A single colour parameter and no texture samples. **A flat untextured plane is
precisely what that material renders**, and that is what all four captures show.
There is also **no BSP builder brush in the level** — `BuilderBrush` occurs
**0** times and the ten `Brush` hits are all name-table class/property entries
(`BrushBodySetup`, `BrushBuilder`, `BrushComponent`, `BrushType`), not an actor
— so there is no second, hidden floor actor either.

**So the real defect is a 9 337 B placeholder, not an override.** That is
fixable by material authoring, and it is what
`_staging/build/author_factory_materials.py` was written to do — a script the
prior lane never executed against the engine. It is not my file and I did not
run it; it is the correct next action for the floor, and it is listed in §8.

---

## 3. 🚨 THE OTHER FINDING: every Poly Haven FBX is in METRES while its header claims centimetres

This is the project's own §2.2 scale trap, and it would have hit this lane hard
and silently. I decoded all 32 FBX binaries myself (FBX 7400; the `Vertices`
array is zlib-deflated and its header layout is **not** consistent between
files, so the reader tries every plausible offset and accepts the first that
actually decompresses — a file that does not decode is reported, never
guessed). **32 of 32 decoded.**

Every file reports **`UnitScaleFactor = 1.0`**, which in FBX means "1 unit =
1 cm". **The geometry is not in centimetres.** The measured spans are metres,
and every one is dimensionally correct in metres:

| asset | measured span (file units) | what it actually is |
|---|---|---|
| `can_rusted` | 0.125 × 0.125 × **0.151** | a 15 cm tin |
| `water_manhole_cover` | 0.691 × 0.691 × 0.068 | a 70 cm cover |
| `Barrel_02` | 0.488 × 0.485 × **0.880** | a 200 L drum |
| `hanging_industrial_lamp` | 0.550 × 0.550 × **1.355** | a 55 cm shade |
| `concrete_road_barrier_02` | 1.566 × 0.442 × **1.112** | a road barrier |
| `old_military_crate` | 0.933 × 0.684 × 0.360 | an ammo crate |
| `steel_frame_shelves_01` | 1.097 × 0.500 × **2.141** | a 2.1 m rack |
| `modular_chainlink_fence` | 3.906 × 1.115 × **3.468** | a 3.5 m fence |
| `modular_fire_escape` | 4.894 × 1.640 × **6.466** | a 6.5 m fire escape |
| `modular_electricity_poles` | 2.025 × 0.852 × **10.039** | a 10 m pole |

**The files lie about their unit.** An importer that believes the header lands
every one of them **100× too small** — a 55 cm lamp becomes 0.55 cm, and a 10 m
pole becomes a 10 cm stick. That is the exact failure AGENTS.md §2.2 records as
having already ruined the park's landmarks.

**Therefore `import_uniform_scale = 100.0`, actor scale `1.0`.** It is
*derived* from the measured geometry and then *re-checked* in the engine, not
asserted: stage 1 fails any asset whose imported height misses
`fbx_span_z × 100` by more than 2%.

Note the contrast with this project's rule, which is about the **authored**
`.obj` meshes (`_staging/geo/gen_factory.py`, centimetres at scale 1). Poly
Haven FBX is a different supplier with a different convention. The rule
"everything is centimetres" is a fact about *those* files, not a law.

---

## 4. Research, licences, and downloads

### 4.1 Two of the three named gaps need **no asset at all**

The brief asked me to research assets for "zero spotlights" and "zero
reflection captures". **Both are native engine actors.**
`unreal.SpotLight` and `unreal.ReflectionCapture` are spawnable classes. There
is nothing to download, no licence to reason about, and no marketplace
involved. The fix is spawning actors, and my script does that. Reporting this
plainly is more useful than manufacturing a download for it.

The third gap — no exterior dressing — genuinely needs assets.

### 4.2 Source, licence, and the one thing worth knowing about Poly Haven's ToS

Fetched and read **2026-09-30**, `https://polyhaven.com/license`, **HTTP 200**.
Verbatim: *"All assets (HDRIs, textures and 3D models) on this site are the
original work of Poly Haven staff… Our assets are all licensed as **CC0**,
which is effectively **Public Domain**… You do not need to give credit or
attribution when using them (although it is appreciated). You can redistribute
them, share them around, include them when sharing your own work, or even in a
product you sell."*

**Licence: CC0 1.0 Universal.** Zero purchase, no account, no payment path
touched. This satisfies AGENTS.md §2.6 (provenance recorded before use — the
licence header is the first thing written to `PROVENANCE.txt`, before the
first download).

**One ToS detail worth recording**, because it constrains how the project should
keep using this source: §3.2 forbids *"Web scraping or data mining without
express permission"* on the **website**, and §5 states the public API at
`api.polyhaven.com` is governed by **separate API Terms**. My entire retrieval
went through the documented public API and `dl.polyhaven.org`; **nothing was
scraped from the HTML site.** That is the sanctioned route and it is the one
the project should stay on.

Also: **Poly Haven's own assets API is case-inconsistent.** The catalogue
(`assets?t=models`) returns `barrel_02` in lower case, but the file-listing API
(`/files/barrel_02`) returns **HTTP 404** and only answers to `Barrel_02`. Its
siblings are `Barrel_01` (capital, both APIs) and `barrel_03` (lower, both APIs),
so case is per-asset and cannot be normalised. My first download run failed
`barrel_02` with a 404 for exactly this reason; the manifest now carries the
capital spelling with a comment. **A wrong-looking id that 404s is not a
network failure** — it is a case bug in the source.

### 4.3 What was downloaded

**32 FBX, 2K, 25 822 832 B total, 0 zero-byte, 32/32 md5-verified** against the
md5 Poly Haven publishes in its own API response, with byte length compared to
the published size. Each file's header was then read and confirmed to be
`FBX-binary`. Provenance, per-file, with the reason each one was chosen, is in
`Saved/dl/factory/PROVENANCE.txt`; the fetcher is
`Saved/dl/factory/fetch_ph_factory.py`; the console log is
`Saved/dl/factory/_fetch_log.txt`.

Textures were **deliberately not downloaded** — this project assigns its own CC0
PBR materials (`import_materials=false`, `import_textures=false`), so the ~100 MB
of `.exr` payload in each Poly Haven bundle was left on the server on purpose.

Selected for the named gaps:

| gap | assets |
|---|---|
| **interior, task lighting** | `hanging_industrial_lamp`, `industrial_pipe_lamp`, `mounted_fluorescent_lights` — a physical fixture body for every new `SpotLight` |
| **interior, machines** | `old_military_compressor`, `drill_press_01` — real machines; the level has 12 abstract `Machine_*` boxes |
| **interior, dressing** | `tool_cart`, `hand_truck`, `metal_tool_chest`, `industrial_storage_cart`, `old_military_crate`, `wooden_military_crate`, `plastic_crate_02`, `steel_frame_shelves_01`, `worn_metal_rack`, `Barrel_02`, `barrel_03`, `can_rusted`, `ceiling_fan`, `modular_airduct_circular_01` |
| **exterior dressing** | `modular_chainlink_fence`, `modular_electricity_poles`, `modular_electric_cables`, `utility_box_01`, `power_box_01`, `security_light`, `security_camera_01`, `concrete_road_barrier_02`, `modular_fire_escape`, `exterior_aircon_unit`, `water_manhole_cover`, `modular_pipes_plastic_01`, `rollershutter_window_01` |

**A free win I did not have to download:** `_staging/ph/` already holds 20
Poly Haven **FBX** 2K on disk with `LICENCE-PolyHaven.txt`, and three of them
are factory-relevant and **not in the level** — `propane_tank_2k.fbx`,
`modular_industrial_pipes_01_2k.fbx`, `modular_pipes_2k.fbx`. They are also
already imported as `.uasset` (`Content\Art\PH_Industrial\SM_propane_tank`,
`SM_modular_industrial_pipes_01`, `SM_modular_pipes`). **The project's existing
CC0 cache was under-used**, and the `.gltf` copies in
`_staging/downloads/polyhaven/models/` are unusable because this project's
importer takes `.fbx`/`.obj` only — which is exactly why fetching FBX was
necessary rather than optional.

---

## 5. The script

`_staging/build/art_pass_factory.py`. Two entry paths.

**`python … --dry` — standalone, no engine.** Measures all 32 FBX off disk,
checks each is non-zero and a real binary FBX, derives the importer scale, and
reconciles the manifest against the measurements. **Verified working:**
`VERDICT: PASS mode=DRY failures=0 warnings=0 assets=32`, exit 0.

**Inside a live editor** (full RHI) it runs stage 1 import → stage 2 diagnose →
stage 3 place → stage 4 lights + reflection captures → save. **Not run** (§7).

### 5.1 It is built around four traps this project has already paid for

**The stale-read trap.** `get_bounds()`/`get_num_triangles()` are keyed on the
asset *path* and go stale across a delete-and-reimport
(`Research/park_art_pass_2026-09-26.md:46-48`). So each import lands under a
**name that has never existed** (a run-stamped scratch name), is verified *at
that scratch path*, is renamed to its final name, and is then **re-read at the
final name and compared** — a difference between the two reads is itself a
failure, because that is what a stale read looks like. The script also refuses
to start the move step at all if `EditorAssetLibrary.rename_asset` is absent:
that call **has never been used in this project** (I checked all 40 scripts in
`_staging/build/`), so it is probed, and its absence is a loud failure rather
than a silent fallback.

**The importer contract** is taken from the project's own measured notes, not
from memory: `AssetImportTask` + `FbxImportUI` + `import_uniform_scale`
(`ingest_gap_props.py:144-186`), the result read from
`task.imported_object_paths`/`task.result` rather than a path-keyed guess
(`:219-227`), the spawn pattern from `build_home_umap.py`, and the
`hasattr`-before-`set_editor_property` guard so a renamed UPROPERTY in 5.8
shows up as a report line instead of a silent no-op.

**The identity-transform trap.** AGENTS.md §2.5 records that a partial
transform is treated as IDENTITY and that a scale-only call once silently
zeroed 27 factory actors. Every spawn here sets rotation, scale **and** location
in full, always.

**The inverted-verifier trap** — see §5.3.

There is no `mkdir` in `EditorAssetLibrary`, so the script imports into
`/Game/Art/PH_Props`, which already exists and already holds this project's
Poly Haven props, with a `SM_FacAAA_` prefix that cannot collide with another
lane's asset names.

### 5.2 Nothing is placed from a hardcoded coordinate

Every position is resolved against anchors **read from the live level** at run
time: the floor actor's centre and half-extent, the ceiling height, the machine
rows, the shelf positions, the wall lines, the barrel cluster, the facade
instances. The level on disk is from 29.09 and the captures are from 27–28.09;
a hardcoded coordinate would be a guess about a file that has since moved. The
script is idempotent — an actor label that already exists is left alone — so a
second run cannot double the dressing.

### 5.3 ✅ The gate is proven in BOTH directions, by fault injection

The brief flagged the `author_audio_zones.py` failure, where the success counter
sat inside the `if not good:` branch and four working graphs reported four
failures — a shape a second lane has since reproduced independently. My gate
reads **one** list, `FAILS`, and every `fail()` in the file is obliged to reach
it. There is no second `healthy` flag to drift.

`--self-test` **injects a fault and requires the gate to report it**, then
removes exactly that entry and requires the gate to pass again. Observed:

```
FAIL  INJECTED FAULT -- self-test, must appear in the verdict
ART_PASS_FACTORY VERDICT: FAIL  mode=SELFTEST failures=1 warnings=0
ART_PASS_FACTORY VERDICT: PASS  mode=SELFTEST-CLEAN failures=0 warnings=0
SELF-TEST OK: gate FAILs on a fault and PASSes with FAILS empty.
```

**The gate earned its keep on its first real run, and it caught me.** The dry
run initially returned `VERDICT: FAIL failures=2` on `mounted_fluorescent_lights`
and `modular_pipes_plastic_01`. Both were **my own errors**: the check compared
a declared expected *height* against the FBX's **Z** extent, but a strip light
fixture and a pipe run are both long in **X** and thin in **Z**, so "the
expected height" and "the expected longest edge" are different numbers, and my
manifest rows described different axes from the one the check measured. The
check was wrong and I fixed it to compare against the longest edge, with the
`expect_max` column restated as such. **A gate that has never been observed to
fail is not a gate; this one failed within minutes of existing.**

---

## 6. What the AFTER images show

**Nothing. No after image exists.** No capture was taken, because no placement
happened, because the editor lock was held. Any "after" description here would
be a fabrication. The capture route remains **unverified**: I confirmed the
editor is not running, `:8000` is not serving, and the project's own
`_staging/rebuild_and_launch.ps1` documents the known-good launch
(`-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`, plus the
`Saved\Autosaves\PackageRestoreData.json` `RestoreEnabled: false` guard —
without it the editor binds `:8000` but never services HTTP, and every MCP call
times out). When the lock frees, the plan is the full editor plus MCP
`EditorAppToolset` `CaptureViewport`, **3 settle frames per position, judging
only the third** — per `Research/CAPTURE_EXPOSURE_ARTIFACT.md`, three successive
captures at one pose that differ in byte size are still converging, and a
position render can come back pure black while a nearby one reads lit.

---

## 7. What I could not do, honestly

1. **The placement and capture did not run.** The editor lock was held by
   another lane for the whole of my working window (~35 min across two attempts;
   `UnrealEditor-Cmd` PID 196280 live throughout). **No import, no placement,
   no lights, no reflection captures, no save, no render.** The 32 FBX are
   downloaded and md5-verified but **not yet in the project** — they sit in
   `Saved/dl/factory/`, and the level on disk is byte-for-byte unchanged.
2. **The override question is still open.** §2.2 is the honest state: premise
   refuted, conclusion unresolved, `stage_diagnose()` written and unrun. I am
   explicitly not claiming either answer.
3. **The 100× import scale is derived from the FBX bytes but not yet confirmed
   in the engine.** It is very strong evidence — ten independent dimensional
   checks — and the script verifies it in-engine on first run, but "the engine
   agrees" is currently `UNVERIFIED`.
4. **No material was authored and the floor is still flat grey.** The
   placeholder is confirmed as the cause (§2.3), but the fix belongs to
   `_staging/build/author_factory_materials.py`, which is not my file and which
   the prior lane never executed against the engine. Running it is the single
   highest-value next action for the factory, and it is a different lane's
   script.
5. **Reflection captures, even once placed, will mostly mirror flat grey** until
   a real PBR floor exists. The actors are the right fix; the visual payoff is
   gated on point 4. I have said this in the script output so nobody reads a
   later capture as a failure of the captures.
6. **The 26 identical repeated objects** visible in `fac_overview.png` are a
   real repetition defect that I identified but did not address.
7. **I did not verify whether `unreal.SpotLight` / `unreal.ReflectionCapture` are
   exposed in this build's Python.** The script probes `hasattr` for both and
   fails loudly with a specific message if either is missing, but that branch is
   unexercised.
8. **Poly Haven's ToS §3.2 / §5 nuance is a policy question for the owner**,
   not an agent: using the API is sanctioned and is what I did, but the
   project should keep to that route deliberately.

---

## 8. Recommended next actions, in order of value

1. **Run `_staging/build/author_factory_materials.py --real --with-extras`**
   (prior lane's script, never executed) and then **look at the floor**. §2.3
   proves the placeholder is the cause; this is the fix. It outranks everything
   below, because on a 120 m slab the untextured floor is the single largest
   thing wrong with the image.
2. **Take the lock and run `_staging/build/art_pass_factory.py --real`.** It
   will settle §2.2 with the real instrument, import the 32 verified FBX at the
   measured 100× scale, place them, and close the two zero-count gaps. Then
   capture with 3 settle frames per position and judge with eyes.
3. **Rename or drop the 26-fold repeated object**, or vary it. Visible from
   directly above, which is the angle a player never sees but a review render
   does.
4. **Give the floor an AO channel or an explicit decision to ship it
   unoccluded** — inherited from the prior lane and still open; on a flat 120 m
   plane AO is what makes a slab sit in a room rather than float on it.

---

## Appendix — evidence index

Every row was produced by a command run in this session. Line numbers are
where a file has them; byte counts and counts are from the current disk.

| claim | how established |
|---|---|
| umap 263 119 B, last write 29.09.2026 21:06:52, uncompressed legacy package, magic `0x9E2A83C1` | `Get-ChildItem` + `struct` header read |
| 111 actor objects: 87 `StaticMeshActor`, 11 `PointLight`, 2 `DirectionalLight`, 2 `PlayerStart`, 2 `AudioVolume`, 1 each `SkyAtmosphere`/`SkyLight`/`ExponentialHeightFog`/`TargetPoint`/`NavMeshBoundsVolume`/`PostProcessVolume`/`GNThreat`; **0 `SpotLight`, 0 `ReflectionCapture`** | regex over `PersistentLevel.<Name>,<Class>,` in the `.umap` |
| 15 `/Game/Art/...` mesh imports, **0** `/Engine/BasicShapes` | import-path regex over the `.umap` |
| `WorldGridMaterial` imported **once in each of the 4 levels**, immediately after `WorldSettings` | byte-count + 420-byte printable context dump, all 4 levels |
| `OverrideMaterials` name entry: Park 1, Factory 1, Tower 0, Home 0, against 38/87/23/19 `StaticMeshActor`s | cross-level census script |
| `RecastNavMesh-Default` present in the factory | import/object scan |
| `SM_FactoryFloor_v2.uasset` 78 620 B, imports `defaultMat` only, 0 `/Engine/` | byte scan of the package |
| `defaultMat.uasset` 9 337 B, 1 `MaterialExpressionVectorParameter`, 0 `TextureSample`, 0 `/Engine/` | byte scan of the package |
| no BSP brush actor: `BuilderBrush` 0 hits, 10 `Brush` hits all name-table class/property names | byte scan + context dump |
| floor is a 120 m × 120 m × 5 cm single plane | prior lane's OBJ vertex scan, `_staging/geo/SM_FactoryFloor.obj` |
| 32/32 FBX decoded; every one `UnitScaleFactor = 1.0`; spans in metres; ten dimensional cross-checks | embedded FBX reader in `art_pass_factory.py --dry`, output in `Saved/shots/factory_aaa_report.txt` |
| 32 FBX downloaded, 25 822 832 B, 0 zero-byte, 32/32 md5 match, all `FBX-binary` | `Saved/dl/factory/_fetch_log.txt`, `PROVENANCE.txt` |
| Poly Haven CC0, zero purchase, no login; `/licence` 404s, `/license` 200 | fetched `https://polyhaven.com/license` this session |
| `barrel_02` 404s, `Barrel_02` works (API case bug) | two live API calls this session |
| Poly Haven ToS §3.2 forbids scraping the site, §5 governs the API separately | same fetch |
| gate: DRY `PASS failures=0`; injected fault → `FAIL failures=1` → clean → `PASS failures=0` | `python art_pass_factory.py --dry` and `--self-test` |
| gate caught 2 real manifest errors on its first run | same dry run, `factory_aaa_report.txt` |
| script compiles | `python -m py_compile` → exit 0 |
| editor lock held by another lane; `UnrealEditor-Cmd` PID 196280 CPU 931 s → 996 s | `Get-Item` on the lock + `Get-Process` twice this session |
| captures opened and judged by eye, all predating the umap | `read` on 6 PNGs; `Get-ChildItem` for bytes and dates |
