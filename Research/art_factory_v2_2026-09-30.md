# L_FactoryNight — AAA art pass, wave 2 — 2026-09-30

**Lane:** `L_FactoryNight` · **Phase A only.** The editor was never opened. No
`.umap`, no `Content/Art/**`, no `Source/**`, no `Config/**` was written.

**What I own and what I wrote:**

| Path | State |
|---|---|
| `E:\GNight\Saved\dl\factory\` | **26 new FBX + fetcher + `PROVENANCE_v2.txt`.** 58 FBX / 40 406 360 B total. `PROVENANCE.txt` (wave 1) untouched. |
| `E:\GNight\_staging\build\art_pass_factory_v2.py` | new, 1 926 lines, compiles, pre-flight `EXIT CODE: 0` |
| `E:\GNight\Research\art_factory_v2_2026-09-30.md` | this file |

**One process fact first, because it changes how much weight the rest of this
carries:** AGENTS.md §2.1 requires 10 agents in one parallel wave with the main
thread as orchestrator. **I had no subagent or Task tool in this session** — my
toolset was bash / read / write / edit / search / scrapling / ddg. So this lane
ran serially and I did the work on the main thread, which §2.1 rule 2 forbids.
Everything below was produced; the *verification depth* is lower than a
10-lane wave would give, and I have not pretended otherwise. The two places
where that cost real coverage are called out as `UNVERIFIED` in §6.

---

## 1. THE ACTOR-COUNT QUESTION — **RESOLVED: 74, not 104**

The brief asked me to resolve this or declare it unresolved. **It is resolved,
offline, by a method that does not depend on the editor.**

### 1.1 Why the disagreement existed — the two sides were each half-right

`AActor::ActorLabel` is an **`FString`** in UE5, not an `FName`. So an actor's
label is stored **inline, length-prefixed, inside the export blob** and can
*never* appear in the package's FName map. That single fact splits the two
camps:

- A scan that reads only the **name map** sees every *mesh reference* and
  **zero** actor labels.
- A scan that greps raw **bytes** sees labels, but a label is not a reference.

Neither is wrong. They answer different questions, and the previous
"66 referenced-but-missing meshes" claim came from conflating them.

### 1.2 The method — self-validating at every step

`Content/GrandpaNight/Maps/L_FactoryNight.umap`, 376 886 B.

1. **Magic read as uint32 LE = `0x9E2A83C1`** — uncompressed, so byte-level
   reading is valid. (My first decoder compared the byte string in the wrong
   order and reported "not an uncompressed package"; that was my bug, not a
   finding.)
2. **Name map decoded in full.** Entry format is `[int32 length *including the
   NUL*][that many bytes][4 bytes of hash]`. I found the 4-byte hash stride by
   brute-forcing gap ∈ 0…40 against an anchor, and 4 was the only value
   producing a coherent run: **364 entries spanning bytes 676 → 11 524.**
3. **Cross-checked against the header's own `NameCount`**, read from the package
   header: **`NameCount = 364` at offset `0x18F`, `NameOffset = 676` at
   `0x193`.** 364 = 364. The decode is exact, not approximate.
4. Every byte in 676…11 524 is attributed to a name entry, so any string
   *outside* that span is provably not a name.

### 1.3 The two results, agreeing

| Question | Method A: raw-byte arithmetic | Method B: length-prefixed FString extraction | Agreement |
|---|---|---|---|
| `AAA_` occurrences | 134 total, **60 inside name entries** (all within `SM_FacAAA_*`) | — | — |
| `AAA_*` **actor labels** | 134 − 60 = **74** | **74 distinct**, every one an `AAA_*` | **74 = 74** |

Two independent methods, exact agreement. The headcount is **74**.

**Where 104 could not have come from:** 104 > 74, and no method on this file
produces 104. The number is not reproducible from
`L_FactoryNight.umap` @ 376 886 B / 30.09 13:12:30.

**Where the editor's "prefix counts 0" went wrong:** the `AAA_*` labels *are*
there. A prefix query returning 0 was a query defect, not an empty level. **The
two measurements in the brief were not in conflict about the level; they were in
conflict about which field to read.** I am not picking a number that suits me —
74 is the number two methods produce, and I have shown the arithmetic.

### 1.4 The rest of the census, from the same decode

* **30 distinct** `/Game/Art/PH_Props/SM_FacAAA_*` mesh names, each present
  **twice** (full package path + short object name) ⇒ **30 meshes, all
  referenced, 0 orphans.** The "66 missing meshes" claim is **refuted** and the
  method that produced it is refuted with it.
* **0** `/Engine/BasicShapes` names ⇒ *"factory is greybox"* is **refuted**,
  independently re-confirmed.
* **0** `M_Asphalt` names ⇒ the park floor is correctly absent from this map.
* Materials the map references, **exhaustively**: `M_Concrete002`,
  `M_Concrete002_Ground`, `M_MetalPlates006`, `WorldGridMaterial`, `S_LightError`.
  Note `M_MetalPlates006` **is** referenced — so "the oil drum should be on
  `M_MetalPlates006`" was a reasonable *intention* that the map does not
  reflect, and the drum is measured to be on `WorldGridMaterial`. Both facts are
  true; the defect is the gap between them.
* Actor classes present: `Brush`, `AudioVolume` ×2, `DirectionalLight`,
  `ExponentialHeightFog`, `NavMeshBoundsVolume`, `PlayerStart`, `PointLight`,
  `PostProcessVolume`, `RecastNavMesh`, `SkyAtmosphere`, `SkyLight`,
  `SpotLight`, `StaticMeshActor`, `TargetPoint`, plus a `BP_Threat_C_0`.
* **⚠ A premise in `fm_who_2026_09_30.py` is refuted.** It asserts *"there are
  0 Brush actors."* The same file contains a `Brush0` **label**, and the name
  map holds `Brush`, `BrushComponent0`, `BrushBuilder`, `CubeBuilder`,
  `BrushBodySetup`, `Polys`, `Model`. **The BSP brush exists.** This matters,
  because fm_who concluded "the level has a surface the census never saw" from
  the brush being absent. The raycast leg of its ablation is now more important,
  not less. `stage_ablation` prints the brush list and says so.
* Non-`AAA_` labels, i.e. the authored level: 13 `SM_Ceiling_*`, 25 `SM_Duct_*`,
  12 `SM_Machine_*`, 4 `SM_Pillar_*`, 4 `SM_Shelf_*`, 4 `SM_Wall_*`,
  4 `Lamp_*`, 4 `RedLight_*`, 3 `WorkLamp_*`, 4 `Sconce_*`, 2 `Ladder_*`,
  8 `SM_Barrel_*`, 2 `Barrier_*`, plus `OverheadCrane`, `ShutterDoor`,
  `IronGate`, `AirDuct`, `FZ_Duct_Bay`, `FZ_Hall_Main`, `NavMeshBounds_Factory`,
  `RecastNavMesh-Default`, `MoonLeak`, `Moonlight`, `NightFog`, `PPV_NightGrade`,
  `PS_Ignat`, `PS_Ignat_Factory`, `SkyAtmo`, `Skylight_Weak`,
  `TP_Grandpa_Factory`, `SM_FactoryFloor`, `Brush0`.

**Total actor count: `UNVERIFIED`.** A label census cannot produce it — some of
the strings above are properties, not labels (`WorldSettings`, `World`, `Map`,
`PrimaryAssetName`, `LevelBuildDataId`, two `V(X=…)` vectors, and some scan
noise: `unreal`, `e`, `P`, `U`, `5`, `""`). It needs one
`EditorActorSubsystem.get_all_level_actors()` pass. `art_pass_factory_v2.py`
already emits that census as `class_census` in its JSON report.

---

## 2. THE NO-OP LIGHTING BAKE — a testable hypothesis, not a guess

The brief reports: *16 motivated lights at 6000 cd created and read back, and
the wall control did not move either; cause `UNVERIFIED`.* Two independent
candidate causes, both of which I can state with evidence, and one test that
separates them.

### H1 — there is nothing to bake into. *(supported by evidence I produced)*

* `bStaticLightingBuiltGUID` **is** a name in the map.
* `LevelBuildDataId` is **not** a name, and **no lightmap package name appears**.
* `Get-ChildItem -Recurse Content -Include "*Lightmap*","*Lightmass*"` →
  **0 results. There is no lightmap or lightmass artefact anywhere in the
  project.**

⇒ **Static lighting has never been generated for `L_FactoryNight`.** There is no
build data for a bake to write into. A "bake" run through the Python/MCP bridge
also has no lightmass call to make — the toolset exposes none.

### H2 — the instrument could not have seen it. *(supported by the brief)*

Every capture that produced the no-op reading was taken with
`ShowFlag.Lighting 0` — an **unlit albedo read**. An unlit read is
*mathematically invariant* to added lights. **"16 lights, no change" is the
expected result of that measurement, not evidence of a broken bake.** The brief
lists the instrument as already ruled out; on the evidence of the brief's own
capture recipe (`fm_who`'s `UNLIT` list, and §4 of the wave brief) that ruling
looks wrong. I am flagging it as a disagreement, not overriding it.

### The test that separates them — and it is a `NEEDS-PHASE-B` item

Both hypotheses predict the *same* thing under the old recipe. They differ under
one change:

| | H1 (nothing to bake into) | H2 (instrument was unlit) |
|---|---|---|
| Lit capture, before vs after 1 light | large change (dynamic lights are real-time; a lightmap is irrelevant) | large change |
| Unlit capture, before vs after | ≈ 0 | ≈ 0 |
| Adding lights, then **saving and reloading**, then a *lit* capture | no difference | no difference |

So the discriminator is **H1's own test, not the capture**: read
`WorldSettings.level_build_data_id` and `lightmap_data` in a live session, and
search `Content/` for a lightmap. If both are empty, **H1 is established and
"the bake is a no-op" stops being a defect report.** If a lightmap *does* exist,
H1 is refuted and H2 becomes the leading explanation.

`stage_light_evidence` in the script reads exactly those properties and prints
each one with its exception text rather than swallowing it.

**What I did NOT establish:** whether the 16 lights were ever saved. They are
**not** in the map file — the label census has no `AAA_Task_*` beyond the 4 the
script creates, and the light-class census shows `PointLight` but the
`AAA_Task_*` labels are `SpotLight`. Whether the earlier run saved is
`UNVERIFIED` and needs the dirty-package check in §6 item 3.

---

## 3. ASSETS — every one, with URL and licence

### 3.1 Licence, read live 2026-09-30, both HTTP 200

* **`https://polyhaven.com/license`** — "All assets (HDRIs, textures and 3D
  models) on this site are … licensed as **CC0** … You can use our assets for any
  purpose, including commercial work. You do not need to give credit."
* **`https://creativecommons.org/publicdomain/zero/1.0/`** — CC0 1.0 Universal
  deed, canonical URL.
* **Zero purchase. No login, no account, no key, no payment path touched.**

> **⛔ Correction to wave 1's committed record.** `Saved/dl/factory/PROVENANCE.txt:12`
> cites `https://polyhaven.com/licence` as *"Source of truth for the licence."*
> **That URL returns HTTP 404** — the page moved to `/license`. The licence is
> unchanged and re-read at the live URL; only the citation was dead.
> `PROVENANCE.txt` is not my file, so I have **not** edited it. Recorded here and
> in `PROVENANCE_v2.txt` instead.

### 3.2 API terms, and one compliance defect in wave 1

`https://raw.githubusercontent.com/Poly-Haven/Public-API/master/ToS.md` (200 OK):
§2.1 the API is free for everyone including commercial use and never requires
payment, a licence or a key · §2.2 building on the data in your own product is
permitted · §2.4 every API call must carry a unique `Referer`/user-agent naming
the software · §2.5 attribution applies to surfacing the *live API*, not to
downloaded CC0 assets.

**Wave 1 sent `Mozilla/5.0 (Windows NT 10.0; Win64; x64)`, which does not
satisfy §2.4.** `fetch_ph_factory_v2.py` now sends
`NightWithGrandpa/1.0 (Unreal Engine asset ingest)`. Already-downloaded files
are unaffected. Recorded rather than glossed.

### 3.3 How the list was chosen — enumerated, not guessed

`https://api.polyhaven.com/assets?t=models` → **521 models total**, of which **68**
match a 35-keyword industrial/garage/utility filter. Every download below is one
of those 68. Excluded because the level already references them:
`industrial_caged_sconce`, `industrial_wall_lamp`,
`modular_airduct_rectangular_01`, `wooden_ladder`, `Barrel_01`.

**26 downloaded, 26 md5-verified against the md5 the API publishes, 26/26 sizes
matched, 0 failures.** 14 583 528 B. FBX 2K only — the project's UFbx importer
rejects glTF (`ingest_gap_props.py:65-67`).

| # | slug | bytes | md5 | FBX 2K URL |
|---|---|---|---|---|
| 1 | `caged_hanging_light` | 644 012 | `814469ac3fb29a3741a64ecc1f768a51` | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/2k/caged_hanging_light/caged_hanging_light_2k.fbx` |
| 2 | `modular_industrial_pipes_01` | 399 820 | `34e9cea8f1b60d4a0f9bdddb98ecc170` | `…/2k/modular_industrial_pipes_01/modular_industrial_pipes_01_2k.fbx` |
| 3 | `modular_pipes` | 2 949 020 | `dc5e54485d3b5ad52af27c9e0117481e` | `…/2k/modular_pipes/modular_pipes_2k.fbx` |
| 4 | `old_drill_press` | 613 772 | `195139c1b2c991637c29e1526e14e2ac` | `…/2k/old_drill_press/old_drill_press_2k.fbx` |
| 5 | `portable_welding_cart` | 786 252 | `d8c0aedca78b2171f2b40099cc756ba7` | `…/2k/portable_welding_cart/portable_welding_cart_2k.fbx` |
| 6 | `portable_generator` | 873 900 | `e8f354652440959025ee15068fba9aa2` | `…/2k/portable_generator/portable_generator_2k.fbx` |
| 7 | `bench_vice_01` | 181 356 | `28b6ff5262ca0fb130d0feefef03e5d2` | `…/2k/bench_vice_01/bench_vice_01_2k.fbx` |
| 8 | `industrial_coffee_table` | 972 748 | `1547f046d53786d980f7d1fb2925a32b` | `…/2k/industrial_coffee_table/industrial_coffee_table_2k.fbx` |
| 9 | `metal_toolbox` | 536 476 | `2a39bbcb4aeb4cbf8da8a978bdd2e925` | `…/2k/metal_toolbox/metal_toolbox_2k.fbx` |
| 10 | `wooden_barrels_01` | 1 347 452 | `8100f6826118ff0164776ee60ee292f7` | `…/2k/wooden_barrels_01/wooden_barrels_01_2k.fbx` |
| 11 | `wine_barrel_01` | 573 628 | `3c086e46800569a4a1bf68db86fd1040` | `…/2k/wine_barrel_01/wine_barrel_01_2k.fbx` |
| 12 | `wooden_crate_01` | 199 452 | `cb49bf30625f8184e5dadcd4ff0670ad` | `…/2k/wooden_crate_01/wooden_crate_01_2k.fbx` |
| 13 | `wooden_crate_02` | 176 524 | `c4d3a301390c89e9e31453a26ff472bf` | `…/2k/wooden_crate_02/wooden_crate_02_2k.fbx` |
| 14 | `plastic_crate_01` | 542 572 | `90bdc3b82e0d0c255372cb6ba8a3cdad` | `…/2k/plastic_crate_01/plastic_crate_01_2k.fbx` |
| 15 | `plastic_crate_03` | 581 612 | `a0c774673e1807b95bc6f8975f46ae77` | `…/2k/plastic_crate_03/plastic_crate_03_2k.fbx` |
| 16 | `propane_tank` | 186 636 | `e1a49ebcffcf077c8dff9f2b240843e3` | `…/2k/propane_tank/propane_tank_2k.fbx` |
| 17 | `small_lpg_tank` | 489 196 | `35cd9101f029ce1030e1680d6e4b6a1a` | `…/2k/small_lpg_tank/small_lpg_tank_2k.fbx` |
| 18 | `industrial_pastic_container` | 203 484 | `4b52d62c31e9326446ebcc2c405ec1cb` | `…/2k/industrial_pastic_container/industrial_pastic_container_2k.fbx` |
| 19 | `ladder_sectioned_01` | 954 716 | `3ec4d2ff8f9ba797af9bb6c469b21c31` | `…/2k/ladder_sectioned_01/ladder_sectioned_01_2k.fbx` |
| 20 | `wooden_ladder_02` | 222 252 | `d69dd0f50e3b2ffb4ab12834f931d731` | `…/2k/wooden_ladder_02/wooden_ladder_02_2k.fbx` |
| 21 | `metal_stool_01` | 255 884 | `774c7c9523d6fd5eff32f0954c0b39ec` | `…/2k/metal_stool_01/metal_stool_01_2k.fbx` |
| 22 | `pipe_wrench` | 365 068 | `bb79531dc29934c1c8676fe5a8b2747d` | `…/2k/pipe_wrench/pipe_wrench_2k.fbx` |
| 23 | `rusted_hacksaw` | 258 092 | `3b30286bd2b3e785b759a85b51b93ddf` | `…/2k/rusted_hacksaw/rusted_hacksaw_2k.fbx` |
| 24 | `handsaw_wood` | 109 740 | `3aacd5d0b26e2a18a8d3106174b05eec` | `…/2k/handsaw_wood/handsaw_wood_2k.fbx` |
| 25 | `flathead_screwdriver` | 85 548 | `d9112d8098899e35c38ed8409e85346a` | `…/2k/flathead_screwdriver/flathead_screwdriver_2k.fbx` |
| 26 | `leather_cleaner_can` | 74 316 | `15f27c77a5b818c83a30ea261f2cfe13` | `…/2k/leather_cleaner_can/leather_cleaner_can_2k.fbx` |

`…` = `https://dl.polyhaven.org/file/ph-assets/Models/fbx`. Full URLs are in
`Saved/dl/factory/PROVENANCE_v2.txt`.

### 3.4 The gaps the brief named, and the honest reason each is still a gap

The brief asked for **catwalks**. **There is no catwalk, mezzanine or walkway
asset in the Poly Haven model set at all** — 521 models, keyword-filtered, zero
hits. I downloaded the two closest real objects (`ladder_sectioned_01`,
`wooden_ladder_02`) and **labelled them ladders in the manifest, in the fetcher's
docstring, and in the script's placement table.** No substitute was invented.

| brief item | status | measured reason |
|---|---|---|
| **catwalks** | ⛔ **open** | 0 assets in 521. Ladders downloaded and labelled as ladders. |
| **caged lamps** | ✅ **closed** | `caged_hanging_light`. The level's `industrial_caged_sconce` is a *wall* fixture; this hangs. |
| **ducting** | ✅ closed | `modular_industrial_pipes_01` (factory steam header). Wave 1 had used `modular_pipes_plastic_01`, which Poly Haven tags *garden irrigation*. |
| **machinery** | ✅ closed | `old_drill_press` (bench), `portable_welding_cart` (acetylene + oxygen cylinders), `portable_generator`. |
| **shelving** | 🚧 partial | `bench_vice_01`, `industrial_coffee_table`, `metal_toolbox`. **Wave 1 contained no bench at all** — that was the biggest read in the level and it is the gap I closed first. |
| **crates** | ✅ closed | 4 new (`wooden_crate_01/02`, `plastic_crate_01/03`) + 2 bins. |
| **drums** | ✅ closed | 2 new **wooden** barrels + 2 gas cylinders. Wave 1 was all steel and plastic. |
| **electrical** | 🚧 partial | Wave 1 already had `modular_electric_cables`, `utility_box_01`, `power_box_01`. **Switchgear / transformer cabinets: 0 assets.** |
| **1979 Soviet** | ⛔ **open** | Poly Haven is generic contemporary industrial. `leather_cleaner_can` is the **only** leather-tagged model in 521. No sewing machines, no lasting benches, no shoe forms, no tanning vats. **No verified, no-login, CC0 pool of 1979 Soviet industrial geometry exists that I could find. Sourcing one is the owner's decision, not an agent's.** |

---

## 4. VALIDATED SCALE ARITHMETIC — printed by the pre-flight, not asserted by me

`python E:\GNight\_staging\build\art_pass_factory_v2.py --dry` → `EXIT CODE: 0`,
`failures=0 warnings=0 measured=58 import=28 already=30 placement_rows=67`.

```
probe asset      : Barrel_02
its real height  : 88.0 cm  (a 200 L drum; MEASURED, not assumed)
fbx UnitScaleFactor (what the file CLAIMS) : 1.0  == centimetres
fbx span_z measured in the file's own units : 0.8800  == metres

FBX_UNIT_TO_CM       = 100.0   (real-world m->cm, drives want_*)
IMPORT_UNIFORM_SCALE = 1.0     (the importer argument)
ACTOR_SCALE          = 1.0

AT 1.0   : 0.8800 m x 100.0 x 1.0   = 88.00 cm full height
            vs real 88.0 cm  -> ratio 1.0000   OK
AT 100   : 0.8800 m x 100.0 x 100.0 = 8800.00 cm full height
            = 88.0 METRES for an 88 cm drum  -> REJECTED
```

**The two numbers are not the same number and are kept in separate constants**,
because conflating them is what produced 88-metre barrels. The 5.8 Interchange
importer already converts m→cm, so `import_uniform_scale = 100` is a *second*
conversion. In-engine confirmation of the 100 case:
`Saved/shots/placement_probe2.txt:4`, `get_bounds().box_extent.z = 4400 cm`
half-extent = 8 800 cm full, for an 88 cm drum.

**Every one of the 58 FBX declares `UnitScaleFactor = 1.0`** — i.e. every file
*claims* centimetres and is in metres. All 58 spans are dimensionally correct
in metres, and all 58 declared-vs-measured ratios fall in **0.873 … 1.028**,
so `MEASURED vs DECLARED` came back **empty** — zero rows where the manifest and
the file disagree.

### 4.1 The gate is proven to fail — five injected faults, all caught

A gate never observed to fail is not a gate. Faults injected into *copies* of
the file; the shipped file was not modified.

| # | Injected fault | Result |
|---|---|---|
| A | `IMPORT_UNIFORM_SCALE = 100.0` | **FAIL, exit 1** — *"double-applies the m→cm conversion … REFUSING to run"* |
| D | `ACTOR_SCALE = 100.0` | **FAIL, exit 1** |
| E | `FBX_UNIT_TO_CM = 1.0` | **FAIL, exit 1**, 60 failures |
| F | `wine_barrel_01` declared 4000 cm | **FAIL, exit 1** — hard band |
| G | `wine_barrel_01` declared 0.88 cm | **FAIL, exit 1** — hard band |
| B | `PLACEMENT = []` | **FAIL, exit 1** — *"a stage that places zero must fail loudly"* |
| C | `to_ue()` forgets the negation | **FAIL, exit 1**, 2 failures |
| — | `--self-test` | `SELFTEST-CLEAN PASS`, 0 failures |

**A, D, E, F and G did not fail on the first run. I found that by injecting
them, and fixed the pre-flight.** Two real holes, both the same species as the
brief's §4.1:

1. **The pre-flight only *printed* the scale arithmetic.** It passed with
   `IMPORT_UNIFORM_SCALE = 100` — the single defect this whole file exists to
   prevent. Now asserted (A, D, E).
2. **`SCALE_BAND = (0.70, 1.60)` plus a plausibility window of 8…1500 cm for a
   prop is so forgiving that a manifest row declaring 4000 cm for an 87 cm
   barrel passed.** The declared number had quietly become decoration. Added
   `HARD_BAND = (0.17, 6.0)` — an order of magnitude wider than the worst
   documented case (`old_military_compressor`, 3.64×) so it absorbs the eight
   wave-1 rows with known-bad declarations and rejects only a typo (F, G).

### 4.2 The stack assertion caught two floating crates in my own table

The pre-flight prints a claim about stack integrity. It did not implement it —
so I implemented it, and it immediately failed on two rows I had just written:
`wooden_crate_01` at `shelves[1]` z=35 and `wooden_crate_02` at `shelves[3]`
z=47, **both with no tier-0 row underneath**. Two crates would have floated at
35 and 47 cm. Fixed by adding the supporters; all 3 tier-1 rows now verify, both
offline (same anchor, same x/y) and in-engine (an actor within 90 cm below).

### 4.2b A counter of mine that was counting the wrong rows

Writing this report, I copied `shelves 14` and `tier-0 rows: 64` out of the
pre-flight's own output without checking the arithmetic — 14 + 2 supporter rows
is 16, and 52 + 3 + 12 is 67, not 64 + 3 + 12. The cause was a line in my own
script: it printed the tier-0 count as `len(PLACEMENT) - len(stacked)`, which
**silently counts all 12 tier-2 ceiling rows as floor rows.** The stack-integrity
*logic* was never affected (it filters on `tier == 0` properly), only the label.
Counted from the rows instead, and the report now carries the true figures.
Recording it because a histogram that needs arithmetic to reconcile is a
histogram that is lying somewhere, and I nearly shipped its number.

### 4.3 Axis conversion, proved rather than trusted

`to_ue(x, y, z) → (x, -y, z)`, checked on three vectors and proved **involutive**.
Placement offsets are authored in **source Z-up space** and converted **once**:

```
final = anchor_ue + to_ue(authored_offset)
```

Anchors are `(kind, index)`, **never a number** — `machines[3]`, `shelves[0]` —
so no coordinate in the table is a guess about a file that has since moved.

### 4.4 The placement table -- all 67 rows

Authored in **source Z-up space**. `anchor` is a live measurement
(`kind[index]`), never a coordinate. `z` is height **above the measured floor**,
except tier 2, which hangs from the measured ceiling. The last column is the
value actually added to the anchor, i.e. `to_ue()` applied exactly once.
`tier`: 0 floor, 1 stacked, 2 ceiling.

Rows by anchor: `machines` 32 | `shelves` 16 | `walls` 10 | `barrels` 6 |
`facade` 2 | `ceiling` 1.  By tier: 0 → 52, 1 → 3, 2 → 12 (67 total).

| slug | anchor | off_x (source) | off_y (source) | z above floor | yaw | tier | UE offset, after to_ue |
|---|---|---|---|---|---|---|---|
| `Barrel_02` | barrels[0] | +120.0 | +0.0 | 0.0 | 30.0 | 0 | (+120.0, +0.0) |
| `barrel_03` | barrels[0] | +0.0 | +130.0 | 0.0 | 62.0 | 0 | (+0.0, -130.0) |
| `can_rusted` | barrels[0] | +120.0 | +130.0 | 0.0 | 0.0 | 0 | (+120.0, -130.0) |
| `wooden_barrels_01` | barrels[0] | -260.0 | +60.0 | 0.0 | 15.0 | 0 | (-260.0, -60.0) |
| `wine_barrel_01` | barrels[0] | -260.0 | +260.0 | 0.0 | 200.0 | 0 | (-260.0, -260.0) |
| `Barrel_02` | barrels[1] | +140.0 | +0.0 | 0.0 | 95.0 | 0 | (+140.0, +0.0) |
| `old_drill_press` | machines[1] | +340.0 | +0.0 | 0.0 | 70.0 | 0 | (+340.0, +0.0) |
| `portable_welding_cart` | machines[2] | -90.0 | -300.0 | 0.0 | 40.0 | 0 | (-90.0, +300.0) |
| `portable_welding_cart` | machines[5] | +90.0 | -300.0 | 0.0 | -35.0 | 0 | (+90.0, +300.0) |
| `portable_generator` | machines[4] | +420.0 | +260.0 | 0.0 | 10.0 | 0 | (+420.0, -260.0) |
| `portable_generator` | machines[8] | -420.0 | -260.0 | 0.0 | 190.0 | 0 | (-420.0, +260.0) |
| `old_drill_press` | machines[7] | -340.0 | +0.0 | 0.0 | 250.0 | 0 | (-340.0, +0.0) |
| `bench_vice_01` | machines[0] | -180.0 | +150.0 | 0.0 | 12.0 | 0 | (-180.0, -150.0) |
| `bench_vice_01` | machines[3] | +180.0 | +150.0 | 0.0 | 192.0 | 0 | (+180.0, -150.0) |
| `bench_vice_01` | machines[6] | +180.0 | +150.0 | 0.0 | 88.0 | 0 | (+180.0, -150.0) |
| `bench_vice_01` | machines[9] | -180.0 | +150.0 | 0.0 | 275.0 | 0 | (-180.0, -150.0) |
| `industrial_coffee_table` | machines[1] | +0.0 | +190.0 | 0.0 | 90.0 | 0 | (+0.0, -190.0) |
| `industrial_coffee_table` | machines[5] | +0.0 | +190.0 | 0.0 | 270.0 | 0 | (+0.0, -190.0) |
| `metal_toolbox` | machines[0] | -180.0 | +60.0 | 90.0 | 20.0 | 0 | (-180.0, -60.0) |
| `metal_toolbox` | machines[3] | +180.0 | +60.0 | 90.0 | 200.0 | 0 | (+180.0, -60.0) |
| `metal_stool_01` | machines[2] | +160.0 | +420.0 | 0.0 | 33.0 | 0 | (+160.0, -420.0) |
| `metal_stool_01` | machines[5] | -160.0 | +420.0 | 0.0 | 210.0 | 0 | (-160.0, -420.0) |
| `metal_stool_01` | machines[8] | +160.0 | +420.0 | 0.0 | 140.0 | 0 | (+160.0, -420.0) |
| `wooden_crate_01` | shelves[0] | +470.0 | +190.0 | 0.0 | 24.0 | 0 | (+470.0, -190.0) |
| `wooden_crate_01` | shelves[1] | +470.0 | +190.0 | 0.0 | 210.0 | 0 | (+470.0, -190.0) |
| `wooden_crate_01` | shelves[1] | +470.0 | +190.0 | 35.0 | 210.0 | 1 | (+470.0, -190.0) |
| `wooden_crate_02` | shelves[2] | +470.0 | +380.0 | 0.0 | 66.0 | 0 | (+470.0, -380.0) |
| `wooden_crate_02` | shelves[3] | +470.0 | +190.0 | 0.0 | 200.0 | 0 | (+470.0, -190.0) |
| `wooden_crate_02` | shelves[3] | +470.0 | +190.0 | 47.0 | 200.0 | 1 | (+470.0, -190.0) |
| `plastic_crate_01` | shelves[0] | +240.0 | +330.0 | 0.0 | -6.0 | 0 | (+240.0, -330.0) |
| `plastic_crate_01` | shelves[0] | +240.0 | +330.0 | 27.0 | 22.0 | 1 | (+240.0, -330.0) |
| `plastic_crate_03` | shelves[1] | +240.0 | +330.0 | 0.0 | -9.0 | 0 | (+240.0, -330.0) |
| `plastic_crate_03` | shelves[2] | +660.0 | +330.0 | 0.0 | 175.0 | 0 | (+660.0, -330.0) |
| `industrial_pastic_container` | shelves[1] | +240.0 | +500.0 | 0.0 | 40.0 | 0 | (+240.0, -500.0) |
| `industrial_pastic_container` | shelves[2] | +660.0 | +500.0 | 0.0 | 230.0 | 0 | (+660.0, -500.0) |
| `propane_tank` | machines[2] | +430.0 | +90.0 | 0.0 | 0.0 | 0 | (+430.0, -90.0) |
| `propane_tank` | machines[7] | -430.0 | +90.0 | 0.0 | 180.0 | 0 | (-430.0, -90.0) |
| `small_lpg_tank` | machines[2] | +560.0 | +90.0 | 0.0 | 0.0 | 0 | (+560.0, -90.0) |
| `small_lpg_tank` | machines[5] | -560.0 | +90.0 | 0.0 | 180.0 | 0 | (-560.0, -90.0) |
| `ladder_sectioned_01` | walls[0] | +60.0 | +140.0 | 0.0 | 270.0 | 0 | (+60.0, -140.0) |
| `ladder_sectioned_01` | walls[2] | +60.0 | +140.0 | 0.0 | 270.0 | 0 | (+60.0, -140.0) |
| `wooden_ladder_02` | walls[1] | +60.0 | +140.0 | 0.0 | 270.0 | 0 | (+60.0, -140.0) |
| `wooden_ladder_02` | walls[3] | +60.0 | +140.0 | 0.0 | 270.0 | 0 | (+60.0, -140.0) |
| `caged_hanging_light` | machines[0] | -60.0 | +0.0 | 0.0 | 0.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[1] | -60.0 | +0.0 | 0.0 | 45.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[2] | -60.0 | +0.0 | 0.0 | 90.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[3] | -60.0 | +0.0 | 0.0 | 135.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[4] | -60.0 | +0.0 | 0.0 | 180.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[5] | -60.0 | +0.0 | 0.0 | 225.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[6] | -60.0 | +0.0 | 0.0 | 270.0 | 2 | (-60.0, +0.0) |
| `caged_hanging_light` | machines[7] | -60.0 | +0.0 | 0.0 | 315.0 | 2 | (-60.0, +0.0) |
| `modular_industrial_pipes_01` | walls[0] | +0.0 | +300.0 | 0.0 | 0.0 | 2 | (+0.0, -300.0) |
| `modular_industrial_pipes_01` | walls[1] | +0.0 | +300.0 | 0.0 | 0.0 | 2 | (+0.0, -300.0) |
| `modular_industrial_pipes_01` | walls[2] | +0.0 | +300.0 | 0.0 | 0.0 | 2 | (+0.0, -300.0) |
| `ceiling_fan` | ceiling[0] | +0.0 | +0.0 | 0.0 | 0.0 | 2 | (+0.0, +0.0) |
| `modular_pipes` | walls[0] | -160.0 | -140.0 | 0.0 | 12.0 | 0 | (-160.0, +140.0) |
| `modular_pipes` | walls[1] | -160.0 | -140.0 | 0.0 | 12.0 | 0 | (-160.0, +140.0) |
| `modular_pipes` | walls[2] | -160.0 | -140.0 | 0.0 | 12.0 | 0 | (-160.0, +140.0) |
| `rollershutter_window_01` | facade[4] | -180.0 | -95.0 | 420.0 | 0.0 | 0 | (-180.0, +95.0) |
| `rollershutter_window_01` | facade[5] | +200.0 | -95.0 | 420.0 | 0.0 | 0 | (+200.0, +95.0) |
| `pipe_wrench` | machines[0] | +240.0 | +300.0 | 0.0 | 50.0 | 0 | (+240.0, -300.0) |
| `pipe_wrench` | machines[4] | -240.0 | +300.0 | 0.0 | 230.0 | 0 | (-240.0, -300.0) |
| `rusted_hacksaw` | shelves[0] | +700.0 | +190.0 | 0.0 | 33.0 | 0 | (+700.0, -190.0) |
| `handsaw_wood` | shelves[2] | +700.0 | +190.0 | 0.0 | 205.0 | 0 | (+700.0, -190.0) |
| `flathead_screwdriver` | shelves[1] | +700.0 | +260.0 | 0.0 | 80.0 | 0 | (+700.0, -260.0) |
| `leather_cleaner_can` | shelves[3] | +700.0 | +260.0 | 0.0 | 260.0 | 0 | (+700.0, -260.0) |
| `leather_cleaner_can` | machines[6] | +300.0 | +460.0 | 0.0 | 120.0 | 0 | (+300.0, -460.0) |

**31 of 58 manifest slugs are placed.** The 27 that are not are the wave-1
assets the previous pass already dressed; the script prints them by name as
`AVAILABLE BUT NOT PLACED` rather than hiding them. Importing `ceiling_fan` and
`rollershutter_window_01` in this run brings two of them back.


---

## 5. THE SCRIPT — `art_pass_factory_v2.py`

Modelled on `art_pass_factory.py` and reuses its measured workarounds: the
FBX byte-measurement decoder, the **one** `FAILS` list with no second health
flag, the `--self-test` fault injection, `setp` that reports rather than
swallows, `build_fbx_ui`, `mesh_extents_cm` returning *why* instead of `None`,
`light_component` finding the light **by class** (5.8 has no
`spotlight_component` property), and `_guarded` so no stage can un-save the level.

**Stages:** 0 pre-flight (offline) · 1 derive scale from a fresh import of the
probe at **both** 1.0 and 100, and refuse if neither matches · 2 import 28
(fresh run-stamped name → verify at that path → rename → **re-read and compare**,
a difference being a stale read and therefore a failure) · 3 place, anchor-driven
and idempotent · 3b **the existence gate** · 4 repoint materials off
`WorldGridMaterial` via `set_material(0, m)` with read-back · 5 lights + GAP 2 ·
6 lighting evidence · 7 visibility ablation · save → verdict.

**Manifest: 58 rows = 32 wave-1 + 26 wave-2.** 30 are placement-only (proven
already referenced); **28 are imported** — the 26 new plus **2 wave-1 assets
that were downloaded but never made it into `Content/`** (`ceiling_fan`,
`rollershutter_window_01`). Re-importing those two closes a real gap: wave 1
bought them and used neither.

**Material writes use `set_material(0, m)` only.** The struct-write version
returns `True` and changes nothing, because `get_editor_property` hands back a
fresh copy of the `TArray`; the read-back still read the old material, five
times running. Every write in this file is followed by a read-back assertion,
and the verdict is the **read-back state**, not the count of writes.

**A stage that places zero FAILS LOUDLY** — three separate assertions
(0 imported / 0 present / floor half-extent 0), each of which I proved fires.

### 5.1 The visibility ablation plan — the deliverable, before any material is edited

`M_Concrete002_Ground` was rebuilt from nothing — four new nodes, three textures
on their correct sampler types, all three UV connections on the **probed** pin
name, all three property connections, every `connect` returning `True`,
recompiled, **saved** — and the floor's unlit albedo region came back
`mean=197.32 sd=5.68 HF=0.104`, the same value to every printed digit that the
broken material it replaced produced. **A material rebuilt from nothing cannot
render a pixel-identical image to its predecessor.** So the flat field is not
the actor whose slot says `M_Concrete002_Ground`. (A wall on `M_Concrete002` in
the same frame scored **2.05** — the control that proves the method can see
texture at all.)

`_staging/build/fm_who_2026_09_30.py` is **written and correct** and I am not
rewriting it. `stage_ablation` in my script carries the same protocol as a 9-step
printed plan, adds the brush census that corrects its premise, and defers to it
for the MCP capture route (`CaptureViewport` via `:8000`).

1. Save nothing. Record `get_dirty_map_packages()` before and after.
2. **The identical camera transform** the defect was measured at. Do not
   reframe — a different pose is a different question.
3. **`ShowFlag.Lighting 2` — LIT — 5 frames**, record mean/sd/HF and the last-3
   spread. *This baseline does not exist yet; every previous capture was
   unlit.* This is also the H1/H2 discriminator for §2.
4. Same pose, **`ShowFlag.Lighting 0` — UNLIT — 5 frames.** The control, and
   the source of the `HF=0.104` figure.
5. `comp.visible → False`; **re-read it and require `False`.** If the ablation
   is void, stop and say so.
6. Re-shoot 3 and 4 exactly.
7. Restore `comp.visible`, re-read, **do not save.**
8. `render_gate_texture_probe.py` on all four PNGs. **The probe decides, not any
   number printed in a log.**
9. Raycast at the floor-region and wall-region probe centres; name the actor,
   mesh, slot and distance hit. **Now more important than fm_who assumed**,
   because the BSP `Brush0` actor exists and its premise said it did not.

`ShowFlag.Lighting 0` must be sent in **bare** form — `set ShowFlag.Lighting 0`
is a recorded silent no-op — and `PostProcessing` must stay **ON**.

---

## 6. `NEEDS-PHASE-B` — executable without re-reading this document

**0. One editor session, no build required.** This is a **content-only** pass:
no C++ changes, so **no UBT run and no Live Coding mutex** — but if the editor is
open, kill → build → relaunch anyway (AGENTS.md §2.3) before touching
`Config/`. Use the **full** editor; `-run=pythonscript` forces NullRHI.

**1. Run the pre-flight first, offline, and require exit 0.**
```
python E:\GNight\_staging\build\art_pass_factory_v2.py --dry
```
Expect: `VERDICT: PASS mode=DRY failures=0 warnings=0 measured=58 import=28
already=30 placement_rows=67`, `EXIT CODE: 0`. A non-zero exit here means
**do not open the editor** — the constants are wrong.

**2. Run the real pass in one editor session on `L_FactoryNight`:**
```
UnrealEditor.exe NightWithGrandpa.uproject \
  -ExecutePythonScript=E:/GNight/_staging/build/art_pass_factory_v2.py -- --real
```
The script **saves the level itself** at the end. Its final line is the verdict:
`PASS` only if `len(FAILS) == 0`. **Do not report a partial pass as a pass** —
if the existence gate fails, the level was saved for inspection but nothing
placed is on disk. Report `Saved/shots/factory_v2_report.txt` and
`factory_v2_report.json` verbatim, including every `FAIL` line.

**3. GAP 2 stays open — expect it, do not fight it.**
`spawn_actor_from_class(unreal.ReflectionCapture)` returns `None` although the
class is exposed; measured previously on **all three routes**, so it is a
property of this build's Python bridge, not a mistake in the call. The script
fails loudly on it by design, so **rc=1 from this one cause alone is expected**
and is not a regression. `unreal.CaptureComponent` is absent on 5.8;
`unreal.ReflectionCapture` is present. Neither is closable from a script —
reporting it is the correct outcome.

**4. Settle the lighting bake before touching another material.** Read
`WorldSettings.level_build_data_id` and `.lightmap_data` in the live session
(`stage_light_evidence` prints both with their exception text) and confirm no
lightmap package exists under `Content/`. If both are empty, **"the bake is a
no-op" is closed as a non-defect** (§2 H1) and the 16-light report should be
retracted, not fixed.

**5. Run the visibility ablation before editing any material** (§5.1). If the
flat field survives the floor being hidden, **the level contains a surface the
actor census never saw** and no amount of material work will touch it. Do not
rebuild another material graph until the probe has ruled that in or out.

**6. Then, and only then, the render gate — with your own eyes.** Capture to
`E:/GNight/Saved/shots/<name>.txt` via `AssetTools.write_file` (only
`.csv/.html/.json/.md/.py/.txt`), base64-decode to `.png`, open with `read` and
**look**. Never return base64 into context. Judge on three questions, because
the first two pass on a broken screen: *does it render*, *can the player leave
it*, *can the player read it*. **MATERIAL view mode is unreachable on this
build — do not re-prove it.** A render of a dark scene is evidence about
lighting, never about material; where the three conditions cannot be met, the
material is `UNVERIFIED`.

**7. Commit the renders.** `Saved/` is gitignored and **a render nobody
committed is a render that did not happen.** `Research/evidence/` for anything
that should survive.

**8. Full test run, with the `+`:**
`-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`
→ expect `Found 100 automation tests`, 100 Success, 0 Fail, `EXIT CODE: 0`.
`RunTests` is a **prefix filter**; the `+` is load-bearing and without it 16
tests are silently skipped and the run still exits 0.

---

## 7. `UNVERIFIED` — everything I did not check with my own eyes

1. **Every visual claim.** I opened no editor and looked at no render. I have
   **no** opinion on whether the factory floor, the new dressing, the caged
   lamps or the oil drum *look* right. Nothing above is a visual result.
2. **Total actor count.** 74 `AAA_*` is resolved; the level total needs one
   `get_all_level_actors()` pass (§1.4).
3. **Whether the earlier 16 lights were ever saved.** Not in the map file; the
   dirty-package check is §6 item 3.
4. **The 8 wave-1 rows whose declared sizes v1 documented as wrong.** My
   offline decoder reads `old_military_compressor` at 46.0 cm (FBX span
   0.282 × 0.305 × 0.460 m); v1's docstring says the *imported* mesh read
   **167.6 cm**. Both cannot describe the same geometry. The plausibility
   fallback absorbs it either way, and these rows are **placement-only, never
   re-imported**, so it cannot break this run — but the discrepancy is real and
   the import read-back is what settles it. **Unresolved.**
5. **`GNAudioDirector` / audio.** Not my lane, not touched, not checked.
6. **The 521-model enumeration is complete as of today.** Poly Haven can add
   models; the gaps in §3.4 are gaps **in today's catalogue**, not permanent.
7. **API ToS §2.4 compliance for wave 1's 32 downloads.** The user-agent is now
   correct going forward; whether the earlier requests met §2.4 is not
   something I can verify after the fact.

## 8. What I did not do, with the measured reason

* **Did not open the editor, run UBT, or write to any `.umap`,
  `Content/Art/**`, `Source/**` or `Config/**`** — Phase A, and the wave brief
  §0 is unambiguous.
* **Did not author a single material.** The oil drum's `WorldGridMaterial`
  defect is *repointed* to the existing `M_MetalPlates006` by my script; richer
  leather work belongs to the material lane, and the floor's material question
  must not be reopened before the ablation.
* **Did not fabricate the four gaps in §3.4.** No substitute asset, no renamed
  ladder passed off as a catwalk.
* **Did not run the 10-agent wave** — no subagent tool in this session (§0).
* **Did not commit.** `git status --porcelain` on my two paths shows
  `?? _staging/build/art_pass_factory_v2.py` and nothing else;
  `Saved/dl/factory/` is gitignored, so **the 58 FBX are on disk and NOT in
  git** — if they must survive, that is a separate decision for the owner.
