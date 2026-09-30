# L_TowerNight — AAA art pass, 2026-09-30

**Lane:** `L_TowerNight` only. Owned `art_pass_tower.py`, `Saved/shots/tower_aaa_*`,
`Saved/dl/tower/*`, this file. Touched no sibling level, no `Config/`, no other lane's file.

Everything below is either cited to a file, produced by a command run in this session, or
marked `UNVERIFIED`. The engine phase did **not** run — see §7 — so nothing here is a claim
about what the tower looks like *after* my pass. It is a claim about what I established
*before* it, and about work that is authored, verified and ready to run.

---

## 1. Headline: the brief's stated root cause is FALSE

> The brief said: *"A materials pass log recorded three missing meshes with
> `no .uasset found in /Game/Art/Tower`: `SM_Tower_Ground`, `SM_Tower_ShaftShell` …
> **VERIFY THE CURRENT STATE YOURSELF from `Content\` before acting** — do not take the
> missing-mesh claim at face value, because a later wave may have landed them."*

It asked me to check. I checked, and **a later wave had landed them.**

| Asset | Size | mtime | In `L_TowerNight.umap`? |
|---|---|---|---|
| `SM_Tower_Ground.uasset` | 78 805 B | **29.09 10:32:23** | **yes** |
| `SM_Tower_ShaftShell.uasset` | 80 776 B | **29.09 10:32:23** | no (superseded) |
| `SM_Tower_ShaftShell_V2.uasset` | 18 698 B | **29.09 10:34:00** | **yes** |
| `SM_Tower_Ground_W3.uasset` | 1 388 B | 29.09 09:31:10 | no (debris) |
| `SM_Tower_ShaftShell_W3.uasset` | 1 424 B | 29.09 09:31:10 | no (debris) |

**`L_TowerNight.umap` carries 15 distinct `/Game/Art` refs and all 15 resolve to a real file
on disk — 0 missing**, measured this session by reading the `.umap` name table. `SM_Tower_Ground`
and `SM_Tower_ShaftShell_V2` are both among them. `L_TowerNight.umap` itself was last saved
**29.09 21:06:52**, well after the 10:32 landing.

So: **the floor is not missing, and the shell is not missing.** The "checkerboard floor" is not
what a missing ground mesh looks like. The brief's third clause was correct and I am recording
that it paid out.

**Also stale, and worth flagging for the record:** the newest tower capture is
`gate_towernight_04_catwalk_void.png` at **29.09 10:52**, and the Poly Haven industrial kit
landed at **29.09 11:11** — *after* every tower capture on disk. `gate_towernight_01/02/03`
(09:55) predate the ground landing entirely. **No capture of this level exists that shows the
level as it is now.** That is why §7 matters.

### 1a. Orphans and debris (reported, not deleted — `Content/` is not this lane's)

- `SM_Tower_ShaftShell` (80 776 B) — superseded by `_V2`; not referenced by the level.
- `SM_Tower_Ground_W3` (1 388 B) / `SM_Tower_ShaftShell_W3` (1 424 B) — ~1.4 KB against a
  78–80 KB sibling. `checkerboard_diagnosis.py` reports **no material slot record** for both.
  They are failed/empty imports from a 09:31 wave.

---

## 2. What the tower actually is, from the captures I looked at

I opened five images with the `read` tool and looked at them. `tower_audit.png` and
`tower_overview.png` (28–29.09) I judged redundant against the newer set; these are the three
that decided the work:

- **`gate_towernight_01_wide_interior.png`** (09:55, looking up the shaft) — there is a
  **real authored steel structure**: four vertical columns, horizontal beams, diagonal
  cross-bracing, a ladder, and a deck overhead. This is not a greybox. The **walls carry a
  regular checkerboard**, and the whole frame is blown out orange.
- **`gate_towernight_03_void_check.png`** (09:55) — the clearest read. **Beams and roof panels
  above, lit and correct. A large pale cream untextured block in the foreground. Checkerboard
  left and right walls. Flat cream floor, bottom right.**
- **`gate_towernight_04_catwalk_void.png`** (10:52) — **checkerboard wall, checkerboard floor,
  a real brown column, and a black void bottom-left where floor should be.**

Comparing `tower_03_void_check.png` (05:05) against `gate_towernight_03` (09:55) is the most
useful thing in this set: **the earlier frame shows open blue sky where the walls are in the
later one.** A wall shell landed between 05:05 and 09:55. The geometry really is being fixed
underneath these captures.

**Honest note on brightness:** the frames are heavily orange and clipped (`MEAN` 121–154 of 255
in `checkerboard_diagnosis.py` stage 3). Per `Research/CAPTURE_EXPOSURE_ARTIFACT.md` I make
**no per-location brightness claim from any of these single frames.** The "black void" in
`04` and the "blown out" in `01` are both unadapted-exposure readings and are not evidence of
a lighting defect.

---

## 3. The material chain is intact — so the checkerboard is NOT a material defect

`_staging/build/checkerboard_diagnosis.py` is `MODE=DRY` and reads `.uasset` name tables
without the editor. Its last run on disk was **29.09 05:47**, i.e. *before* the 10:32 mesh
landing, so I re-ran it this session (`python _staging/build/checkerboard_diagnosis.py`).

**Stage 1 — every tower mesh has exactly one slot, and every slot resolves to a real material:**

```
SM_TowerBridge          [0] GN_Tower_Metal  -> /Game/Art/LevelMats/M_Tower_Metal
SM_TowerDecks           [0] GN_Tower_Metal  -> .../M_Tower_Metal
SM_TowerPumpHall        [0] GN_Tower_Concrete-> .../M_Tower_Concrete
SM_TowerShaft           [0] GN_Tower_Metal  -> .../M_Tower_Metal
SM_Tower_ShaftShell     [0] GN_Tower_Metal  -> .../M_Tower_Metal
SM_Tower_ShaftShell_V2  [0] defaultMat      -> .../M_Tower_Metal
SM_Tower_Ground         [0] GN_Ground_Concrete002 -> /Game/Art/AC_Concrete002/M_Concrete002_Ground
... 15 tower meshes, 1 slot each
```

Two flags the tool raises are **not defects**, and I checked rather than assumed:
- `SM_Tower_Ground` "points outside LevelMats" — it points at `AC_Concrete002`, a real imported
  ambientCG PBR concrete. The check is a *policy* (`must be under LevelMats`), not a validity
  test. Arguably better than LevelMats.
- `SM_Tower_ShaftShell_V2`'s slot is *named* `defaultMat` but *resolves to* `M_Tower_Metal`. A
  cosmetically odd name, functionally correct.

**Stage 2 — the level serialises `WorldGridMaterial`.** That is the one live lead.
`Content/.../L_TowerNight.umap` contains `/Engine/EngineMaterials` and `WorldGridMaterial`.
Decoding `Engine/Content/EngineMaterials/WorldGridMaterial.uasset` shows it samples
`T_Default_Material_Grid_M` and carries the parameters **`Create Checkerboard`** and
**`Checkerboard Subdivisions`**. **It is the checkerboard material UE draws for a surface with
no material.** So a regular lattice in a capture is a surface with no valid material, *not* a
broken texture.

**Which object references it is `UNVERIFIED`.** The name table gives me the string, not the
FName→property binding — `m_tower_metal_rootcause_2026-09-29.md:384-391` establishes that the
FName index→property mapping is not recoverable from these bytes, and warns explicitly against
lanes claiming otherwise. Candidates: the BSP default brush (`AGENTS.md` §4 says leave it
alone; `RepairDefaultBrush()` re-spawns it every world init), or a component override —
though `OverrideMaterial` is **absent** from the level's name table, which argues against the
latter. **Resolving this needs the editor.**

**Also `UNVERIFIED`, and I am flagging it rather than repeating it:** the ACF stage-3 column is
**inconclusive for this level.** A genuine block lattice should show secondary ACF_x peaks at a
single fixed lag with ACF_y lag1 near 1.0. The tower frames show peaks at a *run* of lags
(2,3,4,5,6) with ACF_y lag1 of 0.589–0.743, and `park_lit_eye.png` — a level nobody calls
broken — shows the same 2,3,4,5,6 run. The fixed analysis window (x 13–46 %, y 27–85 %) may
simply not land on the wall. **I do not cite the ACF as proof of a checkerboard.**

### 3a. One prior claim I am retracting for the record

`m_tower_metal_rootcause_2026-09-29.md:380-383` already retracted *"a sample bound to
`/Engine/EngineResources/DefaultTexture` (the checkerboard asset)"* — §1d of that file measures
`DefaultTexture` as a 128×128 soft grey-green noise field and finds no material-sampler
checkerboard fallback in the engine shaders. **I re-confirm that**: the checkerboard lattice
came from `WorldGridMaterial`, a different asset, reached by a different route. Anyone chasing
`M_Tower_Metal` for the checkerboard is chasing the wrong material.

---

## 4. Research: what the brief asked me to download was already on disk

The brief asked me to source *"a concrete/steel industrial floor and wall set, pipework and
valve assets, grating/catwalk decking, and industrial lighting fixtures."* Measured against
`Content/Art/`, **four of those five categories are already imported** — `Content/Art/PH_Industrial/`
and `Content/Art/PH_Props/`, 20 assets, all mtime **29.09 11:11**:

| Brief's gap | Already in `Content/Art` | Size |
|---|---|---|
| pipework | `PH_Industrial/SM_modular_industrial_pipes_01` | 373 KB |
| pipework | `PH_Industrial/SM_modular_pipes` | 2 357 KB |
| industrial lighting | `PH_Industrial/SM_industrial_caged_sconce` | 847 KB |
| industrial lighting | `PH_Props/SM_industrial_wall_lamp` | 187 KB |
| duct (Z2 beat) | `PH_Industrial/SM_modular_airduct_rectangular_01` | 1 156 KB |
| propane (Z2 beat) | `PH_Industrial/SM_propane_tank` | 220 KB |
| Z0 door | `PH_Industrial/SM_rollershutter_door` | 44 KB |
| Z1 ladder | `PH_Industrial/SM_wooden_ladder` | 280 KB |
| grating / catwalk | authored: `SM_TowerDecks` (168 KB), `SM_TowerBridge` | — |

**The genuine remaining gap is the valve.** `level_tower_spec_2026-09-27.md:108` names
**"Z3 valve gallery — THE CROSSROADS"** as beat 6, and the spec's own actor table lists
`/Game/Art/Tower/SM_valve_handwheel`. Diffing the spec's full asset list against disk
case- and underscore-insensitively leaves these truly absent, with no same-as-different-name
equivalent:

- **`SM_valve_handwheel`** — the Z3 valve gallery has no valve at all
- `SM_Tower_Winch` — spec beat 10, "Z6 roof deck … lamp room, **winch**"
- `SM_Tower_Plinth` — `[D16]` z 1600..1720, dia 600
- `SM_Tower_VentCap` — `[D21]` apex 2200 over lamp roof 2160
- `SM_drip_catcher_pan`

(Satisfied-by-rename, not missing: `SM_Tower_FloorSlab`→`SM_Tower_Ground`,
`SM_Tower_ShaftFrame`→`SM_TowerShaft`, `SM_Tower_DeckPlate_Grating`→`SM_TowerDecks`,
`SM_Tower_Ladder_Caged`→`SM_TowerLadder`, `SM_Tower_LampRoom`→`SM_TowerLampRoom_Glass`,
`SM_DryingShopWindow_Frame`→`SM_TowerWindow`.)

### 4a. Licences, recorded BEFORE use

**Poly Haven — `https://polyhaven.com/license`, fetched 2026-09-30, verbatim:**
> "All assets (HDRIs, textures and 3D models) on this site are the original work of Poly Haven
> staff, or artists who willingly and directly donate/sell their work to Poly Haven. Our assets
> are all licensed as **CC0**, which is effectively Public Domain even in jurisdictions that do
> not support the Public Domain."
> "You can use our assets for any purpose, including commercial work. You do not need to give
> credit or attribution when using them […] You can redistribute them, share them around,
> include them when sharing your own work, or even in a product you sell."

**CC0 1.0 Universal. No attribution owed. Redistribution permitted. Zero purchase.**
This closes the gap `megascans_asset_list.md:505` left open (*"Poly Haven was not fetched"*).
Provenance of the on-disk kit: `INGEST.md:43` ("22 Poly Haven glTF models"), `:285` ("the 20 FBX
models from Poly Haven's own downloader in FBX format").

**MEASURED NEGATIVE — Poly Haven has no valve to give.**
`api.polyhaven.com/assets?type=models`, parsed this session: **521 models**;
`valve` **0**, `flange` **0**, `gauge` **0**, `manometer` **0**, `winch` **0**, `crank` **0**.
The nearest 3D-adjacent hits are `rusted_wheel_rim_01/02`, `fire_hydrant`, `tire_pump` — none a
valve handwheel.

**ambientCG — checked, not used.** `ambientcg.com/models` → **HTTP 404**. The nav does expose
`/list?type=3d-model,terrain` and a collection **"Industrial Manufacturing Facility (110)"**, so
a 3D category exists and **`megascans_asset_list.md:585` ("It is not [a mesh library]") is now
STALE** — worth correcting there. But the listing is XHR-rendered: the page shell returns 200 and
the asset rows never appear without JS, and I established **no login-free direct download route**.
`UNVERIFIED` whether a valve exists in that collection.

**Sketchfab — not attempted.** The known `HTTP 401` needs a login, and per the project rule
that decision is the owner's, not an agent's. Nothing to record.

**Downloads performed: none.** Not a shortcut — the four categories the brief named were already
on disk and licence-verified, and for the one true gap the sources have nothing, so authoring is
both the licence-clean *and* the scale-correct answer. `Saved/dl/tower/` was created and is
**empty**. Downloading filler to make the directory non-empty would be theatre.

---

## 5. What I authored and placed

`_staging/build/art_pass_tower.py` — `MODE=DRY` runs with no editor and no `unreal`; `MODE=EDITOR`
imports, places and verifies. It **imports `gen_tower.Mesh` and its constants** rather than
reinventing them, so the import contract (one `usemtl`, `vt` always, no shared vertices,
sub-0.2 mm per-element epsilon + per-face centroid shrink, zero `/Engine/BasicShapes`) is
inherited rather than reimplemented. Local space, Z-up, **centimetres**, mounting face at z = 0.

Five meshes, covering the spec gaps above plus the thing that makes kitbashing read as authored:

| Mesh | Spec basis | Extent (cm) | Tris |
|---|---|---|---|
| `SM_Tower_ValveWheel` | beat 6, Z3 valve gallery | 50 × 50 × 66.5 | 304 |
| `SM_Tower_Winch` | beat 10, Z6 roof deck | 65 × 36 × 45.7 | 188 |
| `SM_Tower_Plinth` | `[D16]`/`[mesh5]` 1600..1720, dia 600 | 608 × 608 × 120 | 596 |
| `SM_Tower_VentCap` | `[D21]` 2160→2200 | 78 × 78 × 57 | 1 372 |
| `SM_Tower_ServicesBracket` | `[D9]` "130 cm services zone … pipes, ducts, cable trays" | 30 × 18 × 24 | 180 |

**The bracket is the one I'd argue matters most.** `[D9]` says a 130 cm services zone of pipes,
ducts and cable trays hangs under every deck, and the Poly Haven pipes are already imported —
but they had **nothing to hang from**, which is precisely why a dressed shaft still reads as
loose props rather than a building. The bracket gives them a wall plate, channel section,
U-bolt clamps and a tray lip.

**Placements: 14 authored + 10 Poly Haven kit instances = 24 rows**, all at
**scale (1,1,1)**, inside the 560 cm shaft frame. Kit rows serve the spec's named beats: Z2 duct
+ propane, Z1 ladder, sconces at Z0/Z2/Z3 as the sodium-orange key the GDD §6 asks for.

**On scale — the project's number-one recorded trap.** `Research/ground_checkerboard_root_cause.md:9-12`
records a ground read as `120`, treated as 120 **metres**, "fixed" to 1, and collapsed to 1.2 m.
**No scale in this pass is derived from bounds.** Every row is 1.0 by construction, and the
verifier *rejects* any row that is not. The kit meshes get placed at 1.0 and then judged by
render against a known object — the 500 cm shaft, the 180 cm ring — never by dividing a bounding
box. The verifier's scale check is a **two-sided** band against each mesh's spec dimension,
because metres make a cm object 100× *smaller*: a one-sided upper bound cannot catch that at all.

---

## 6. The verifier, and the two bugs the self-test found in it

The project has a recorded gate bug: `author_audio_zones.py` had a success counter **inside the
failure branch**, so four working graphs reported four failures, and another lane independently
reinvented it. So this pass does not merely *have* a gate, it **injects five faults every run**
and asserts the gate catches each: coincident vertex positions, degenerate triangle, two
`usemtl` groups, metres-instead-of-centimetres, and a truncated file that disagrees with the mesh.
`selftest_gate()` — **5 of 5 caught**, every run.

**That self-test immediately found two real defects in my own gate. Both would have shipped.**

1. **The "degenerate triangle" probe was a false negative, and the reason is a property of the
   generator.** `gen_tower.py:136-138` (`_emit`) returns early when the cross product is under
   `1e-9`, so a zero-area triangle **cannot be emitted at all** through `tri()`/`quad()`/`poly()`.
   Probing it that way reported *"zero faces"* — a different fault — and the gate scored it
   **NOT caught**. So the `verify()` degenerate check is defence-in-depth against a builder that
   writes `m.pos`/`m.face` directly, and it is now tested that way: a hand-built collinear face
   with three *distinct* positions, the only shape that defeats both `_emit`'s guard and the dup
   check. **A gate check that cannot be reached by the code it guards was a check I could not
   honestly claim was tested.**

2. **The self-test's injected faults were leaking into the production verdict.** A clean build
   reported `RESULT FAIL (5)` — five failures, all of them deliberately-broken probes. **This is
   the exact mirror of the recorded bug:** theirs flipped a *failure into a pass*; mine flipped a
   *pass into a failure*. Same species, opposite sign. The cause was identical in kind — test
   state and production state sharing one accumulator. `selftest_gate()` now snapshots and
   restores `FAILURES`, so the verdict is computed from production failures only.

Also caught and fixed en route: my radial gusset and louvre stand-off both had **zero extent on
two axes**, which `Mesh.box()`'s inverted-box guard rejected — that guard doing precisely the
job `gen_tower.py:206-208` says it exists for. Rather than patch two sites I added an
order-independent `box_any()` that sorts per axis, removing the whole class, because a
direction-derived box flips which corner is "lo" depending on the angle.

**DRY verdict, this session, verbatim:**
```
STAGE 1  BUILD + VERIFY  (5 meshes)
  MESH                             TRIS  VERTS   DUP DEGEN  EXTENT cm (x,y,z)
  SM_Tower_ValveWheel               304    912     0     0  [49.99, 49.99, 66.5]
  SM_Tower_Winch                    188    564     0     0  [65.49, 36.0, 45.7]
  SM_Tower_Plinth                   596   1788     0     0  [607.98, 607.98, 120.0]
  SM_Tower_VentCap                 1372   4116     0     0  [77.98, 77.98, 57.0]
  SM_Tower_ServicesBracket          180    540     0     0  [30.0, 18.0, 24.0]
STAGE 2  PLACEMENT TABLE  (14 authored + 10 kit instances)
  24 placement rows, 0 out-of-frame
SELF-TEST  --  5 of 5 injected faults caught
FINAL VERDICT  --  computed from the real failure list, len=0
RESULT  PASS  -- 0 failures, 5 meshes, 24 placements, 5/5 injected faults caught
EXIT=0
```

`0` coincident positions and `0` degenerate triangles across all five meshes is the load-bearing
number: it is the weld defect that produces "black shards". On-disk check of the five `.obj`s
confirms **`usemtl=1`, `o=1`, `g=0`** each — the one-`usemtl` contract holds on the real bytes,
not just in the generator's intent.

---

## 6a. The navmesh claim: the evidence is wrong, the conclusion is unresolved

A prior audit recorded that `L_TowerNight` **"bakes no navmesh at all" (Recast bounds
`[0,0,0,0,0,0]`, zero `LogNavigationDataBuild` lines)**. I can test the *evidence* offline, and
it does not survive.

**First, prove the instrument.** A zero is worthless unless the measuring session actually
loaded the level. Counting with `File::ReadAllLines` (never `Measure-Object -Line`, never
`Select-String .Matches.Count`):

| Log | `L_TowerNight` refs | `LogNavigationDataBuild` lines |
|---|---|---|
| `...2026.09.30-02.50.27.log` | **61** | **74** |
| `...2026.09.29-15.07.51.log` | 10 | 6 |
| `...2026.09.29-15.01.00.log` | 2 | 3 |
| all 11 other logs | 0 | 2–3 each |

The instrument is valid — and the tower-loaded session has **74** nav-build lines against the
**zero** the audit reported. It also shows the load itself:

```
[2026.09.29-23.59.54:568] Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_TowerNight.umap" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4
```

**So "zero `LogNavigationDataBuild` lines" is REFUTED.** The bake is invoked after the tower
loads, repeatedly, and with the corrected agent value:

```
:8174  LogNavigationDataBuild: Display:  RebuildAll building NavData:  Name Default class
       /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
:8524  LogNavigationDataBuild: Display:  FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 139.12s
:9087  LogNavigationDataBuild: Display:  FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 248.28s
```

**But the same lines point the other way, and this is the honest state of it.** Every one of
those `RebuildAll` calls reports **`load time: 0.00s`**, and the session is interleaved with:

```
:8166  LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance
```

That warning is the tell — at the moment the crowd manager initialised, **no `RecastNavMesh`
instance existed in the world.** So: *invoked, logged, and evidently yielding nothing usable.*
That is a different diagnosis from "no navmesh at all" and it points at the bounds volume, not
at the build being skipped.

**A trap I nearly walked into, recorded because the next lane will hit it.** That log has **16**
`no-polygon-within-max-ladder-extent` GNLog failures, and they look exactly like the tower
defect — they even name `rungs=(200,600,1500)cm`. They are **not tower evidence**:

```
:3579  requested=(-5600,5600,107)     <- 56 m out
:3913  requested=(700,700,92)         <- outside the 560 shaft frame
:4069  requested=(-1500,-1500,76)     <- outside
:9215  requested=(-2500,1500,115)     <- outside
```

The tower's interior clear is 1100 × 900 cm inside a **560 × 560 cm** frame, and its decks are
at **400 / 800 / 1200 / 1600** — none of which matches `rungs=(200,600,1500)`. Every one of
those points belongs to a much larger level. **A log line that names a tower-ish constant is not
evidence about the tower.** This is the same discipline as §3: compare the method before
trusting the number.

**Verdict: UNRESOLVED.** The recorded claim's *evidence* is wrong — the bake is not skipped and
the log lines exist. Its *conclusion* may well be right — Grandpa may still be off-mesh. Settling
it needs the editor: read the tower's `RecastNavMesh` bounds and the extent of
`NavMeshBoundsVolume_Tower` (both names are confirmed present in the `.umap`, §6b).

### 6b. One more offline result: the level DOES carry a BSP brush

`L_TowerNight.umap` contains `Brush`, `Brush0`, **`Brush_Add`**, `BrushBuilder`, `BrushComponent`,
`BrushBodySetup`, plus `NavMeshBoundsVolume`, **`NavMeshBoundsVolume_Tower`**, `RecastNavMesh`,
`RecastNavMesh-Default`, `PostProcessVolume`, `PlayerStart_Tower`, `BP_Threat_C` / `BP_Threat_C_0`.

`Brush_Add` is meaningful: brush geometry has been *added* to this level, so the `WorldGridMaterial`
referrer is not necessarily the stock 256 cm default cube — it may be a real, large brush whose
surfaces carry no material, which would explain a checkerboard spanning whole walls **and** a floor,
which a 256 cm cube could not. `AGENTS.md` §4 says leave the default brush alone; that instruction
is about `RepairDefaultBrush()`'s re-spawn and does not obviously extend to hand-added brush, but
**deciding that is the owner's call, not mine.** One editor inspection settles it.

**I never touched the editor.** At the point I went for the lock, another lane held it
(`_staging/editor.lock` created **30.09 08:08:02**, `UnrealEditor-Cmd` pid 196280 running since
08:17:18 with 528 s CPU). My acquire loop polled for 120 s and never won it. I did not kill
that process, did not bypass the lock, and did not proceed. The lock is the whole point of a
shared single-resource engine, and taking it would have meant destroying an active lane's work.

Consequences, stated plainly:

- **Nothing was imported.** The five `.obj` files exist and verify, but no `.uasset` was created
  and **no actor was placed.** `Content/Art/Tower/` is untouched by me.
- **No AFTER captures.** `Saved/shots/tower_aaa_*` — **none exist.** I have not seen my own
  work rendered, so I make **no claim whatsoever** about how it looks.
- **Scale is unverified in-engine.** The `EXPECT` bands and the 1.0 placements are checked in
  the abstract only. The real judgement — kit mesh beside a known object, at eye level — needs a
  render. `Research/CAPTURE_EXPOSURE_ARTIFACT.md` applies: 3 settle frames per position, and no
  brightness claim from any single frame.
- The `WorldGridMaterial` referrer is still **strongly indicated but not proven** — see §3a.
- **The "tower bakes no navmesh" claim is UNRESOLVED, and its stated evidence is wrong** — see §6a.
- `MODE=EDITOR` is **authored and syntax-clean but never executed.** Treat it as unproven code.
  It follows `build_tower_umap.py:375-454` for import/spawn, and honours the fresh-name rule
  from the brief (import under a `_AP` suffix, measure there, then rename into place) because
  `get_bounds`/`get_triangle_count` return stale values on a reused path.

### 7a. Route assessment for whoever runs it next

- **MCP is live and healthy.** `127.0.0.1:8000/mcp` answered `405` on GET and `400` on an empty
  POST — HTTP responses from a running server, not connection failures. `EditorToolset.EditorAppToolset`
  (CaptureViewport) and `editor_toolset.toolsets.scene.SceneTools` (load level, place actors,
  level camera) were both enumerated. **The render route is the full editor with a real RHI plus
  MCP CaptureViewport** — not `-run=pythonscript`, which forces NullRHI.
- **That also means no rebuild is needed for the place+capture step**, which is why I planned to
  drive the already-running editor rather than pay a kill → UBT → relaunch cycle.
- Per `AGENTS.md` §2.5: `set_properties` takes a **JSON string** and is all-or-nothing; array
  args must go through the programmatic toolset; `CaptureViewport` needs **all six**
  `annotations` keys.

---

## 8. Recommended next steps, in order

1. **Take the lock, open `L_TowerNight`, and inspect the `Brush` / `Brush_Add` actors and what
   holds `WorldGridMaterial`.** One inspection, and it decides whether the checkerboard is a real
   material defect or just an unmaterialed brush — the difference between fixing and not touching.
   (§3, §6b)
2. **Read the tower's `RecastNavMesh` bounds and `NavMeshBoundsVolume_Tower` extent.** The build
   runs but yields `load time: 0.00s` and no instance; the volume is the prime suspect. (§6a)
3. **Capture the level as it is, before any change.** No capture on disk is newer than the
   11:11 kit landing, so there is currently **no true picture of this level at all.**
4. Run `MODE=EDITOR` for import + placement; the 24-row table is verified in DRY.
5. **Render and look** at Z0, Z2, Z3 and the Z6 roof; judge the kit meshes at scale against the
   500 cm shaft and the 180 cm ring. Only then adjust — and never by dividing bounds.
6. Re-run `checkerboard_diagnosis.py`; it should go from 4 slot problems to 2 (the two
   `_W3` debris files), which is a clean, checkable improvement.
7. Consider deleting the three orphan/debris assets in §1a. **Not this lane's file** — needs the
   owner's call.
8. Correct `megascans_asset_list.md:585`: ambientCG now has a 3D category, so "it is not a mesh
   library" is stale.
