# W19 docs lane — `docs/topic/levels-and-art.md` truth pass, 2026-12-09

**Lane:** docs-topic-levels (read-only + one owned doc). **Scope:** re-measure every current-state
number in `docs/topic/levels-and-art.md`; no editor, no UBT, no MCP, no git operation.
**Owned writes:** this receipt and `docs/topic/levels-and-art.md` only.

Status of record: `docs/ROADMAP.md`. Where the topic doc and the ROADMAP disagree, the ROADMAP wins.

## 1. Claim → old → new → evidence

| # | Claim | Old (as written) | New (measured 2026-12-09) | Evidence |
|---|---|---|---|---|
| 1 | `Content/` `.uasset` total | **672** (12-08 w17-licences reading); 669 (12-07); 643 (10-05) | **684** ( + 4 `.umap` = 688 packages) | `Get-ChildItem E:\GNight\Content -Recurse -Filter *.uasset -File \| Measure-Object` → `684` |
| 2 | Per-folder `.uasset` split | Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GrandpaNight 7 · GN_Debug 6 · TempW35* 11 | **Art 482 · Audio 85 · Audio_Lossy 64 · GN_Character 29 · GN_Debug 6 · GrandpaNight 7 · TempW35* 11** | Group-Object by top-level folder. Art second level: Park 260 · LevelMats 76 · PH_Props 61 · Tower 29 · Home 19 · Factory 11 · PH_Industrial 10 · AC_* 5+5+5 · Foliage 1. Audio: SFX 52 · Music 12 · Reverb 9 · MetaSound 8 · Attenuation 4. Audio_Lossy: SFX 52 + Music 12. GrandpaNight: Cutscenes 3 + PhysicalMaterials 4 |
| 3 | The +12 delta | — | **Audio +7** (`SFX` +3: `Carousel_SpinUp/Running/Stop`, mtime 12-09 16:00; `MetaSound` +4: `MS_GN_Stinger_{Approach,Whisper,Jumpscare,Death}`, 14:55) · **Audio_Lossy +3** (carousel SFX mirrors) · **GN_Character +2** (`GN_TurnHeadBack` 13:31, `GN_Grandpa_v43_PhysicsAsset` 14:48) · **Art 0** | `Get-ChildItem … Where LastWriteTime -ge 2026-12-08` listing; each file named with its size and mtime |
| 4 | Level `.umap` sizes | `L_ParkNight` **674 835** (12-07 ROADMAP); Factory **449 064**; Tower **246 340**; Home **201 263** | **Park 597 245 B** (mtime **2026-12-09 16:32:11 +05:00**) · **Factory 449 064 B** (12-06 19:58:14) · **Tower 246 340 B** (12-06 19:58:16) · **Home 201 263 B** (12-06 19:58:15) | `Get-ChildItem E:\GNight\Content -Recurse -Filter *.umap -File`; all four committed (`git status --short -- Content/GrandpaNight/Maps/` empty; `git cat-file -s HEAD:…` matches each size). Park delta is `6950778`'s own stat: `L_ParkNight.umap \| Bin 674835 -> 597245 bytes` |
| 5 | Park map shrink cause | — | The w18 E9 carousel-anchor save re-serialised the map; **byte delta measured, no content change claimed** | Park mtime 16:32:11 +05:00 vs E9 first-run log name `w18_e9_carousel_20261209-113203Z` (= 16:32:03 +05:00); tag re-read at 16:33:21 says `save_returned="not needed (tag already present)"` |
| 6 | Scale rule | Rule block | **Kept verbatim**, as instructed; added a 2026-12-09 note that the retraction was re-read | `Research/ground_checkerboard_root_cause.md:9-12`: `get_actor_bounds` returns X/Y cm but Z m; ground read 120 → "fixed" to scale 1 → 1.2 m |
| 7 | Trees / census | 153 vegetation actors, 67 trees (+3 `Broad2` = 70), no birch | **314 actors, 153 vegetation, 70 tree actors over 9 mesh names — 67 "tree actors alone" plus the 3 `SM_ParkTree_Broad2`; zero birch.** Breakdown: Decid 15 · Broad 14 · Fir 14 · Spruce 7+7 · dead trunk 4 · Broad2 3 · Pine 3+3 | `_staging/park_census.json` (`vegetation_count: 153`, `anything_named_birch: []`); `Research/evidence/park_census_2026-10-01.md:36-51`; tree asset `Content/Art/Park/SM_ParkTree_Decid.uasset` = **32 557 163 B** re-measured |
| 8 | Materials ingest | Doc had **no level-materials status section** | Added **§5.7**: pipeline **47 meshes / 69 actor-slots**; dry PASS; real PASS `stage 5: 47/47`, `slots on /Engine/ = 0`; fresh slot dump `mismatch=0 problems=0`; w18 E6 physmat **4/4**; residuals **`affected_mismatch=3`** and **`affected_engine=6`**; `CONFORMANCE: NOT-YET` | `_staging/roadmap/w17_materials_receipt.md` §1, §3-§5, §7 (`:6483`, `:6597`, `:7232`, `:4525`, `:4526`); ROADMAP P1-7 (w18 E6 block) |
| 9 | Residual field name | Brief said "dependent_mismatch=3" | **The measured field is `affected_mismatch=3`** — three actor overrides: `StaticMeshActor_37` (Plinth, Metal vs table Concrete), `StaticMeshActor_55/56` (Drum_Z2/Z3, Concrete vs table Metal) | `w17_materials_receipt.md` §5 `:102-112`; the same section defines `affected_engine=6` as six non-inventory Poly Haven kit-prop slots |
| 10 | AAA art detail | Same claim existed only in ROADMAP/README | Added **§5.8**: **1 of 27 items; 0 of 4 gates ever run**; `GN_Face` no Normal input (`MSM_DefaultLit`); `GN_Cloth` `BLEND_Opaque` → masked tatter pass impossible by blend mode | `docs/ROADMAP.md` P1-5 row (line 396). `_staging/roadmap/p1_5_aaa_gates.md` **does not exist** (`Test-Path` = `False`), so the ROADMAP row was cited, per the brief |
| 11 | Carousel anchor | Not in doc | Added **§3.2**: `StaticMeshActor_9` is the only `SM_Carousel` among 314 actors in `L_ParkNight`, tagged `GNAudioCarousel`; fresh-process re-read at 16:33:21 +05:00, `tag_present_after=true`, `carousel_count=1`, `save_returned="not needed (tag already present)"` | `_staging/roadmap/w18/w18_e9_carousel_tag.json` (read in full); ROADMAP P1-12; §6.4 for the other three levels and the unproven runtime cue |
| 12 | Home stairwell / zones | ⛔ **"The geometry is one room 1560 × 800 cm plus a yard and a well, with no partitions, kitchen, bathroom, bedroom, or stairwell at all."** | **RETRACTED.** Flight inside `SM_Home_Floor`: 160 verts, 30 Z heights 105.86–220.0 cm, 17.857/20.571 cm = **40.9°** (inside 44°). Corridor: **593** verts of `SM_Home_Walls` in H2. **All eight zones authored** (`gen_home.py:261-274`: V0-V7). **`TP_Stairwell` at (140, 200, 0)**. Corridor reverb `HZ_H2_Corridor` was never missing. Test renamed **`StairwellSpineIsAuthored`**, **Success** | `Source/GrandpaNight/Tests/GameplayHomeTests.cpp:1465-1500`, `:1510-1511`; `_staging/geo/gen_home.py:261-274`; `_staging/testrun_w18merged_nullrhi.log.copy:7453` `Test Completed. Result={Success} Name={StairwellSpineIsAuthored}` |
| 13 | Tower navmesh | "**It does bake a navmesh** … coverage and islands are `UNVERIFIED`" | **Bake line exists; two surveys disagree by z band — conflict, not closure.** w10a: `on_mesh=441/441 islands=1 adjacency=840 z=[-20.0..-20.0]` (single plane at the bounds bottom). w18 E7: `tested=441 on_mesh=0` at z=1050 with explicit `query_extent=300`, measured twice. Record the z-dependence; neither "bakes everywhere" nor "zero coverage" is the honest quote. | `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:4199`/`:4236`; `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843`/`:2889`; ROADMAP §6.4 and the W18 block (`:106-107`) |
| 13b | Home navmesh band | "418/441 at z=0.0, 5.8-era" | **418/441 over `z=[0.0..260.0]`, islands=1, adjacency=792 — re-measured on 5.9 by w10a**; the 5.8-era homecol count agrees and differs only in band. Park control: 441/441, islands=1, adjacency=840, `z=[20.0..290.0]`. | `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:3696`/`:4231`/`:4235`/`:4237` |
| 14 | Base-vs-`_v2` factory mesh form | "**Still open** … `UNVERIFIED`" | Superseded by the live slot dump: `mesh_assets=48 pipeline=47/47 actor_slots=762 mismatch=0`, one extra identified as `SM_Tower_ShaftShell_V2` | `w17_materials_receipt.md` §5 `:4525`; §7 item 5 (`extra=1`) |
| 15 | Auto-exposure follow-up | "Queued for the next build/restart window" | **Still queued.** `Config/DefaultEngine.ini:276` `r.DefaultFeature.AutoExposure=True` (Method 0, Bias 1.0 at `:277-278`) | `Select-String` on `Config/DefaultEngine.ini` |
| 16 | Importer contracts | ambientCG naming / `UVs` pin / factory instance were **not in this doc** | Added three verified bullets to **§5.6**: (a) members are `<Set>_1K-JPG_<Map>.jpg`, `-1K-JPG_` matches nothing (`ingest_level_materials.py:2141-2146`); (b) coordinate pin `UVs` on this build, `Coordinates` returns `False` (`:1928-1932`); (c) `create_asset` wants a factory **instance** (`:2538-2539`) | The ingest source lines above, read this session |

## 2. What was preserved

- The **entire §1 scale rule block, verbatim** — the doc's core rule, as instructed.
- Every existing retraction: 306/72 `.uasset`, "2 of 4" levels, 27.09 sizes, "park has no tree",
  the "30 m missing perimeter" false defect, the exposure artifacts, the birch/Zenodo/Objaverse
  search history, the puddle WON'T-FIX, the MikkTSpace and `s 1` doubts.
- All historical tables (10-05 and 27.09 content breakdowns) are kept, explicitly marked dead.
- Level audit pointers: `Research/level_reality_audit_2026-09-29.md`,
  `Research/LEVEL_BUILD_MASTER.md`, `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md`,
  `Research/level_tower_spec_2026-09-27.md`, `_staging/build/BUILD_TOWER_HOME.md`,
  `_staging/build/GEOMETRY_GAPS.md`, `Research/CAPTURE_EXPOSURE_ARTIFACT.md` (all `Test-Path` true
  this session).

## 3. UNVERIFIED, left as UNVERIFIED

- **Park art verdict** — both directions; ROADMAP §6.4 still carries it. No new render was taken.
- **Tower navmesh coverage/islands** — a real z-band conflict: 441/441 at `z=[-20.0..-20.0]`
  (w10a) vs 0/441 at z=1050 (w18 E7), both measured. Not a closure in either direction; a w19
  nav probe must reconcile the bands.
- **Home 418/441** — re-measured on 5.9 over `z=[0.0..260.0]`, islands=1, adjacency=792 (w10a);
  the older pathfinder-based island claim remains withdrawn (`known-false-claims.md` §40).
- **Carousel runtime cue** — the tag is proven in level data; no PIE night has played
  `Carousel_Running` with the anchor resolved.
- **Other three levels' carousel tag presence** — only `L_ParkNight` was tagged.
- **V5.5 eyes gate for the materials ingest** — not run; no before/after Tower captures.
- **`affected_mismatch=3` / `affected_engine=6`** — look decisions reserved to the owner.
- The park map's 77 590 B shrink is a **measured byte delta**; no claim is made about what
  content changed.

## 4. Verification commands (all bounded, run 2026-12-09)

```
Get-ChildItem E:\GNight\Content -Recurse -Filter *.uasset -File | Measure-Object   # 684
Group-Object by top folder / second level                                          # table above
Get-ChildItem E:\GNight\Content -Recurse -Filter *.umap -File | Select Name,Length,LastWriteTime
git -C E:\GNight show --stat 6950778 -- Content/GrandpaNight/Maps/                 # 674835 -> 597245
git -C E:\GNight cat-file -s HEAD:Content/GrandpaNight/Maps/<map>.umap
Test-Path E:\GNight\_staging\roadmap\p1_5_aaa_gates.md                             # False
Select-String Config\DefaultEngine.ini -Pattern AutoExposure                       # :276 True
```

No editor, UBT or MCP invocation. No commit, no push.

## 5. Cross-check

The orchestrator independently measured the same two headline facts this session —
`L_ParkNight.umap` **597 245 B** on disk with the HEAD blob also 597 245 B, and
`Content/` **684** `.uasset` via `find Content -name '*.uasset' | wc -l` — and both match this
lane's `Get-Item` / `Get-ChildItem` readings. The other three map sizes (449 064 / 246 340 /
201 263 B) also match HEAD blobs.

⚠ **Tower navmesh was corrected after the first cross-check message:** the w10a survey's
441/441 at `z=[-20.0..-20.0]` and the w18 E7 probe's 0/441 at z=1050 are **both real**, so the
doc now records a z-dependent conflict for the w19 nav probe, not a closure. The cited w10a
lines were re-opened before quoting (`:3696`, `:4199`, `:4231`, `:4235-4237`).
