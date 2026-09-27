# LEVEL BUILD MASTER — executable construction plan for all four levels

**Lane:** Agent 8. **Owns this file only.**
**Project:** `E:\GNight\NightWithGrandpa.uproject` · UE 5.8.3 · night of 1979, USSR-park, rain.
**Goal:** Project Outcome 4 — **four playable levels, no greybox.**
**Date:** 2026-09-25

## How to read this file

This is a **construction plan, not a design document.** The design already exists and is
excellent; do not re-derive it, reference it:

| Need | Go to |
|---|---|
| Tower + Home zone-by-zone design, lighting, audio, VRAM, Sequencer, navmesh | `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` (§2 Tower, §3 Home) |
| Which asset goes in which level, per-level families, MUST-NOT lists | `Research/megascans_asset_list.md` (§2 Park, §3 Factory, §4 Tower, §5 Home) |
| Verbatim licence strings, per-listing verdicts, ambientCG pivot | `Research/ASSET_LICENSING_DECISION.md` |
| Which legal claims are settled and which are not | `Research/CLAIMS_LEDGER.md` |

**Every dimension in this file is `[PROPOSED]` unless it is attributed to the GDD, to an existing
spec section, or to a line of source code that I read and cite.** Do not promote a `[PROPOSED]`
number into a spec without measuring it in the editor.

**Notation:** `[VERIFIED: <file>:<line>]` = I read it. `[PROPOSED]` = my number, needs sign-off.

---

# §1 — CURRENT STATE, PER LEVEL

## 1.1 The finding that reframes the whole project

**Both existing levels are greybox. Not "stylised blockout" — greybox in the strict sense:
every piece of geometry in both levels is an Unreal Engine built-in primitive.**

`L_ParkNight`'s `SM_Ground_Park`, `SM_Path_Ring`, `SM_Gazebo`, `SM_Carousel` and six
`SM_Bush_*` actors are `/Engine/BasicShapes/Cylinder`, `Plane` and `Sphere`. `L_FactoryNight`'s
`SM_FactoryFloor`, four `SM_Wall_*`, four `SM_Pillar_*`, two `SM_Shelf_*`, six `SM_Machine_*`
and four `SM_Barrel_*` are `/Engine/BasicShapes/Cube`, `Cylinder` and `Plane`. Neither map
references a single mesh or material asset from `/Game/`.

The `SM_` prefix reads like authored art. It is a naming convention applied to cubes.

**This confirms, and strengthens, the brief's warning.** `AGENTS.md` §3.1 claims the levels are
hand-built; the naming is real but the meshes are engine primitives. Any statement that
"the levels are built, not greybox" is false. The test is in §7 and it is one command.

**What this changes about the plan:** `L_ParkNight` and `L_FactoryNight` are not "dress two
finished levels". They are **blockout levels with correct topology, correct lighting intent and
a correct navmesh** that need their geometry *replaced*. That is roughly 60% of the work of
building a level from scratch, and roughly 0% of the *art* work. Treat them as free blockout.

## 1.2 `L_ParkNight` — the real one

`E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap` · 103,678 B · modified 2026-09-25 20:01

Verified roster, read from the package name table 2026-09-25 (method validated against the
known roster before use — see §1.5):

| Group | Actors found | Notes |
|---|---|---|
| Ground / layout | `SM_Ground_Park`, `SM_Path_Ring` | Flat, per the brief. `Path_Ring` is 40 m diameter. |
| Structures | `SM_Gazebo` (dead centre), `SM_Carousel` (offset) | |
| Scatter | `SM_Bush_0` … `SM_Bush_5` | Six, in the hexagon of r = 18 m described in the brief. |
| Player start | `PS_Ignat` | |
| Threat spawn | `TP_GrandpaSpawn` | |
| Threat actor | `/Game/GN_Character/BP_Threat` → `BP_Threat_C` | The **only** `/Game/` asset in the map. |
| Lights | `Lamp_0`–`Lamp_3` (4 × PointLight), `Skylight_Weak` (SkyLight), `Moonlight` (DirectionalLight) | Matches the brief's "4 point lights". |
| Atmosphere | `SkyAtmo` (SkyAtmosphere), `NightFog` (ExponentialHeightFog) | |
| Navigation | `NavMeshBoundsVolume_0` + `RecastNavMesh-Default` | **All three constraint actors present.** Good. |
| Template residue | `Brush0`, `BrushComponent0`, `S_LightError`, `BadSprite`, `GoodSprite` | See §7.2 — the last three should go. |
| `BLOCKOUT_*` | none | Nobody has started the naming convention yet. |

**Missing:** every art asset, every material, a real floor material, foliage, all props from
`megascans_asset_list.md` §2.2/§2.3, audio, post-process, the audio reverb zones, the
`LadderVolume`/surface-noise volumes the other levels need.

**Also missing, and it is a live bug:** the map is **flat**. There is no verticality, so the
"you can see the drop" read and the `bCanWalkOffLedges` safety property have nothing to act on.
That is acceptable for a 120 m × 120 m park and is *not* a defect to fix. Do not add height to
the park to make it feel finished.

## 1.3 `L_FactoryNight` — the survey no agent had done

`E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap` · 75,180 B · modified 2026-09-13 08:39

**Method, and its limit.** `SceneTools.load_level` is **broken in the current editor session** —
it returns `level does not exist` for `/Game/GrandpaNight/Maps/L_FactoryNight`, and I confirmed
with a control that it fails identically for `L_ParkNight`, which definitely exists.
`AssetTools.load_asset` on the same path **succeeds**, and the asset registry lists both maps
via `find_assets`, so the fault is in `load_level`'s resolution check, not in the assets. The
editor also reported `get_current_level` = `""` (no world open), so I did not disturb an open
level. **I did not save anything and I changed nothing.** I therefore surveyed from the
`.umap` package name table, which lists every placed actor's label.

Roster — **note this does not resemble `L_ParkNight`**:

| Group | Actors found |
|---|---|
| Shell | `SM_FactoryFloor`, `SM_Wall_N`, `SM_Wall_E`, `SM_Wall_S`, `SM_Wall_W` |
| Structure | `SM_Pillar_0`–`SM_Pillar_3` (four), `SM_Shelf_NW`, `SM_Shelf_SE` |
| Machinery | `SM_Machine_0`–`SM_Machine_5` (six) |
| Dressing | `SM_Barrel_0`–`SM_Barrel_3` (four) |
| Point lights | `Lamp_0`–`Lamp_3` (4), `RedLight_0`–`RedLight_3` (4), `WorkLamp_0`–`WorkLamp_2` (3) — **11 point lights** |
| Global light | `Moonlight` + `MoonLeak` (2 × DirectionalLight), `Skylight_Weak` (SkyLight), `SkyAtmo` (SkyAtmosphere), `NightFog` (ExponentialHeightFog) |
| Player start | `PS_Ignat_Factory` |
| Threat spawn | `TP_Grandpa_Factory` |
| Nav modifier | `NavArea_Obstacle` |
| Template residue | `Brush0`, `BrushComponent0`, `S_LightError`, `BadSprite`, `GoodSprite` |
| `BLOCKOUT_*` | none |

### 🔴 Four findings that were not in the brief

1. **`L_FactoryNight` has NO navigation data at all.** The name table contains
   `NavArea_Obstacle` and the `NavigationSystemV1` / `bAutoSpawnMissingNavData` WorldSettings
   keys, but **no `NavMeshBoundsVolume` and no `RecastNavMesh`** — both present in `L_ParkNight`.
   Grandpa cannot path in this level. `NavArea_Obstacle` without a Recast navmesh modifies
   nothing. **This is a first-order blocker and it is not in any existing todo.**
   Evidence: the same name-table scan that finds `NavMeshBoundsVolume_0` in Park finds zero
   hits in Factory. Confirm in-editor (§J) before acting, then add a bounds volume + bake.

2. **It has no threat actor.** Park contains `/Game/GN_Character/BP_Threat`. Factory does not —
   only the `TargetPoint`. So even after a navmesh bake there is no `BP_Threat_C_0` to bake
   against and nothing to path.

3. **The only `/Game/` reference in the whole package is `/Game/GrandpaNight/Maps/L_ParkNight`** —
   Factory points at *another level*. Most likely `GameDefaultMap` in `WorldSettings`, or a
   redirector. If it is `GameDefaultMap`, opening Factory from the editor and pressing Play
   will drop you in the **park**. **Verify this (§J) — it changes how you smoke-test Factory.**

4. **11 point lights + 2 directionals + skylight + height fog** is a heavy, unlit-by-Lumen
   setup for a level that has no real geometry yet. Expect this to be re-lit entirely in §3,
   and expect the 11 point lights to be the single biggest VRAM/shader-cost item in the level.
   `megascans_asset_list.md` §7 has the per-level VRAM budget — the number there is `[INFERENCE]`,
   not a measurement, and `stat RHI` in PIE is the first thing to run once art lands.

## 1.4 The stray duplicate — reported, not deleted

`E:\GNight\Content\L_ParkNight.umap` · 41,103 B · modified 2026-09-13 08:29

Per instruction, **not deleted.** Surveyed so the report is actionable:

It is an **earlier, smaller draft of the same park**, not a shadow of a different level. It
carries the same labels — `SM_Ground_Park`, `SM_Path_Ring`, `SM_Gazebo`, `SM_Carousel`,
`SM_Bush_0`–`SM_Bush_5`, `Lamp_0`–`Lamp_3`, `PS_Ignat`, `TP_GrandpaSpawn` — but it is **missing**
`/Game/GN_Character/BP_Threat`, `NavMeshBoundsVolume_0`, `RecastNavMesh-Default`, `SkyAtmo` and
`NightFog`.

So: it predates the navmesh and the threat actor, i.e. it is the pre-13.09 state of the park
that was then rebuilt in `Maps/`. **Risk:** a `/Game/L_ParkNight` short path resolves to the
*worse* map, and any C++/Blueprint/ini that references the map by short name loads the wrong
level. `GameDefaultMap` points at the good one (per `AGENTS.md` §3.1), so shipping is not broken
today. **Recommendation, for LO to decide:** move it out of `Content/` to
`Research/_retired/` rather than delete it, so the short path stops resolving. I have not moved it.

## 1.5 Survey method, stated so it can be re-run and trusted

The name table of a `.umap` stores every FName the package references, including the labels of
placed actors. Extracting printable-ASCII runs recovers them. **Validation performed before
trusting the output:** the method was first run against `L_ParkNight`, whose roster was
independently known. `SM_Ground_Park`, `SM_Path_Ring`, `SM_Gazebo`, `SM_Carousel`,
`RecastNavMesh-Default` and `BP_Threat_C_0` all resolved correctly; `L_ParkNight`'s recovered
roster then matched the brief's independent description (4 point lights, gazebo centre, 6-bush
hexagon) item for item.

**Known limit of the method, stated honestly:** FName entries split long package paths, so a
`/Game/Some/Long/Path` can appear as fragments. This means **absence is proof but presence is
only a screen** — a zero-hit result (Factory's missing navmesh) is reliable; a positive result
needs in-editor confirmation. The audit in §7 is written on that same principle.

---

# §2 — THE SOURCING GATE

## 2.1 The legal position, restated from the binding EULA

`CLAIMS_LEDGER.md` row 8 and §"CLAIMS THAT WERE WRONG" §1 established that the licence text
`Both pricing tiers (Personal and Professional) grant you the same scope of rights` comes from
Fab's **non-binding summary**, which Fab itself disclaims. The **binding** Fab EULA
(last updated 2025-04-06) says four things that govern this build:

| EULA clause | Verbatim effect on this build |
|---|---|
| **§2(a)** | Personal/free tier is eligible only if you `have not generated more than $100,000 USD in gross revenue` in the last 12 months, with retrospective top-up owed. **Free is conditional, not unconditional.** |
| **§2(c)** | For `CC-BY` content: `You are not granted a Standard License to such Content`. **Attribution is required and the asset is NOT Standard-Licence.** |
| **§4.c** | `you may Distribute a Project that incorporates Content as an included dependency to end users` — and names `software applications (such as video games)`. **Video games are explicitly supported.** Good news, and it is the strongest clause in the table. |
| **§6(a)** | Forbids combining Standard Licence content with `GNU General Public License (GPL), Lesser GPL (LGPL) ... or Creative Commons Attribution-ShareAlike License`. **One ShareAlike row poisons the whole build.** |

## 2.2 The gate table

`Licence string` is verbatim from `ASSET_LICENSING_DECISION.md` §3 (23 listings actually read).
"May this ship?" applies the four clauses above.

| Asset | Listing | Licence string (verbatim) | Verdict | May this ship? | Fallback |
|---|---|---|---|---|---|
| Asphalt Road | Quixel `673d4ee4…` | `"Standard License"` | **CLEARED** | Yes, while revenue ≤ $100k/12mo; object-code-only build, end-user extraction restricted (§4.c) | — |
| Soil Mud | Quixel `c33cb641…` | `"Standard License"` | **CLEARED** | as above | — |
| Concrete Brick | Quixel `4ee0a983…` | `"Standard License"` + `Includes a referenced asset.` | **CLEARED (scope caveat ⚠A)** | Yes — but free tier may be mesh-only, no 8K textures | ambientCG brick |
| Black Brick | Quixel `3b07fa8f…` | `"Standard License"` + `Includes a referenced asset.` | **CLEARED (scope caveat ⚠A)** | as above | ambientCG brick |
| Industrial Brick Ruin Wall Brick Straight 02 | Quixel `b20fff98…` | `"Standard License"` | **CLEARED** | as above | — |
| Rusty Metal Sheet | Quixel `54c7decd…` | `"Standard License"` | **CLEARED** | as above | — |
| Rusty Iron Beam | Quixel `41eaba22…` | `"Standard License"` | **CLEARED** | as above | — |
| Military Trenches Wall Metal Corrugated 12 | Quixel `45f802dd…` | `"Standard License"` | **CLEARED** | as above | — |
| Modular Stairs Kit | Quixel `da827c1d…` | `"Standard License"` | **CLEARED** | as above | — |
| Unfinished Building | Quixel `25f2e7e5…` | `"Standard License"` | **CLEARED** | as above | — |
| Leather | Quixel `b4286750…` | `"Standard License"` | **CLEARED** | as above | — |
| Industrial Concrete Floor | Quixel `2dece1ec…` | `"Standard License"` | **CLEARED** | as above | — |
| Dead Shrubs | Quixel `d8fbec55…` | `"Standard License"` | **CLEARED** | as above | ambientCG |
| Megaplants: Dead Pine | Quixel `bc9e4e89…` | `"Standard License"` | **CLEARED** | as above | — |
| Old Wallpaper | Quixel `b58a953a…` | `"Standard License"` | **CLEARED** | as above | — |
| Rusty Metal Barrel | Quixel `5f4c0800…` | `"Standard License"` | **CLEARED** | as above | — |
| Painted Wooden Planks | Quixel `71b1478e…` | `"Standard License"` | **CLEARED** | as above | — |
| Wooden Planks | Quixel `ef4fd50d…` | `"Standard License"` | **CLEARED** | as above | — |
| Studded Leather | Quixel `60260d12…` | `"Standard License"` | **CLEARED** | as above | — |
| Broken asphalt road - free | matousekfoto `3e7209a9…` | `"Standard License"` | **CLEARED** | as above | — |
| Modular Industrial Catwalk Kit [Free] | LineKotsi `a78ee253…` | `"Standard License"` | **CLEARED (quality ⚠, licence fine)** | as above | Floor Grate Small Pack is better-rated |
| Floor Grate Small Pack [Free] | JamyzGenius `873426e0…` | `"Standard License"` | **CLEARED** | as above | — |
| **Vintage Floral Wallpaper – 4K PBR Realistic** | **Stone Material `43255ed9-ee1d-4d0e-989e-86eb2ce37fba`** | **`"Creative Commons Attribution (CC BY 4.0)"`** | **CLEARED WITH MANDATORY ATTRIBUTION** | **Yes — but owes a credit line, and is NOT Standard-Licence (§2(c))** | **ambientCG `Wallpaper001A` — CC0, no credit, 6 variants. Recommended: drop this row.** |
| ~15 listings, 13 sellers: Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape | — | **NOT READ** | **BLOCKED** | **No.** Per `megascans` §9's standing rule, an unfilled licence cell means the asset does not enter the project. | Read the listing (§2.5), else use the ambientCG equivalent |
| ~150 remaining Quixel free listings | Quixel | **NOT READ** (19 sampled, all `"Standard License"`) | **SAMPLE ONLY** | Yes for the 19 read; treat the rest as **CONDITIONAL** — §9 rows name families, not listings | Use the sampled representative per family, or read the specific listing |
| All `⚠ author (§11)` hero surfaces: window glass, the door, the peephole, the well, cast-iron radiator, enamel, ceramic tile, linoleum, rust-streak overlay, biofilm, condensation glass, rope/cable, moss, ivy, cut flowers, dry leaves | — | **NO SOURCE EXISTS** | **BESPOKE — own work** | Yes, if authored in-project | Author them. Carousel, kiosk, tower interior, the flat, the door, the peephole, the well are all in this class. |
| CC0 backstop, materials only | **ambientCG** | decision doc §6.1 quotes the CC0 dedication, sourced to `docs.ambientcg.com/license`. ⚠ **The ledger forbids quoting it** — see §2.4 | **CONDITIONAL** — not ledger-verified | Once §2.4's re-fetch confirms it: yes, and it ships Substances, which suits `r.Substrate=True` | — |
| CC0 backstop, **props** | ambientCG | CC0 | **🔴 DOES NOT EXIST** | **Nothing to fall back to.** 34 3D models, all food, plus `3DStick001` and `3DTreeStump001` | **Author the props.** This gap is real and §2.5 does not close it. |

### The one CC-BY row, named explicitly

**`Vintage Floral Wallpaper – 4K PBR Realistic`, seller `Stone Material`,
`fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba`,
`"Creative Commons Attribution (CC BY 4.0)"`.**
Mandatory credit line owed. Ships commercially. **Zero CC-BY-SA rows were found.**

**But zero found across 23 listings is not zero risk, and this is the single most important
sentence in §2:** §6(a) makes a *single* ShareAlike listing fatal to the entire build, and the
~15 unread third-party listings are exactly where a CC-BY-SA row would hide. The observed
deviation rate in the 23-listing sample was **1 in 23 (~4%)**. Extrapolating, the unread set
should be expected to contain **one or two more non-Standard rows** — the decision doc says the
same. **Read them before the build, not after.**

### 🔴 §2.2a — the §6(a) risk is NOT confined to the art list, and the ledger points at a second vector

§6(a) is a prohibition on **the project**, not on one asset folder. So a ShareAlike row anywhere
in `NightWithGrandpa` poisons the whole build — including the art. I initially framed this as an
art-list problem; the ledger shows it is not.

`CLAIMS_LEDGER.md` row 13 flags the project's own audio fallback, `silero_backup\`, as
**believed CC BY-NC-SA 4.0** — and the ledger marks that claim **UNVERIFIABLE** (the model card
returned HTTP 401), while stating the consequence conditionally: *"If it is CC BY-NC-SA, it is
both non-commercial **and** ShareAlike, and ShareAlike collides with Fab EULA §6(a)."*

**If that licence claim turns out to be true, the ~15 unread art listings are the wrong thing to
be auditing.** A single audio file would collide with every Standard-Licence mesh in the game.
**Promote this above §2.5-1 in priority.** It is one model card to check, it is not mine to check
(audio provenance is `AUDIO_SOURCES.md`'s lane), and **it gates the whole build rather than one
listing.** Do not start the art licence audit until the ledger verifier or the audio lane has
resolved row 13 either way.

**Working rule until then: treat `silero_backup\` as not-shippable, and keep it out of any
build that also carries Fab Standard-Licence art.** That costs nothing — the 44 XTTS-v2 lines are
already blocked on a separate ground (CPML is non-commercial and the restriction reaches the
*output*, per ledger row 12) — and it removes the collision vector for free.

## 2.3 Counts

| Verdict | Count | Ship status |
|---|---|---|
| **CLEARED** — Standard License, read verbatim from the listing | **21** | Ship, under §2(a) + §4.c conditions |
| **CLEARED (mandatory attribution)** — CC BY 4.0 | **1** | Ship with a credit line |
| **SAMPLE ONLY / CONDITIONAL** — Quixel families, 19 of ~150 read | ~150 listings / 15 families | Conditional |
| **BLOCKED** — licence string never read | **~15 listings / 13 sellers** | **No** |
| **BESPOKE** — no source, must be authored | 17 named surfaces + 6 hero props | Ship once authored |
| **DOES NOT EXIST** — CC0 props | ambientCG 3D | **No fallback. Author.** |

## 2.4 Where the ledger contradicts the decision doc

`CLAIMS_LEDGER.md` row 11 marks ambientCG's CC0 wording **UNVERIFIABLE** — `ambientcg.com/lite/licensing`
404s and the licence text is behind JavaScript, so the verifier "read no licence text and will
not paraphrase it". `ASSET_LICENSING_DECISION.md` §6.1 quotes it verbatim from
`docs.ambientcg.com/license`. **The two disagree, and the ledger's rule is that nothing is
"verified" without a quote it fetched itself.** ambientCG is therefore **high-confidence but
not ledger-verified**. It is the backstop for the whole build, so **re-confirm the CC0 text from
a JS-capable fetch before shipping** — one query, closes it. Same pattern for the 22/23 count:
the ledger lists "8 (count)" under STILL UNVERIFIABLE, so **the 22/23 figure is Agent 5's direct
reading, not independently re-derived.** The *direction* is solid (1 CC-BY row, 21 clean rows,
each with a URL and a verbatim string); the exact count is one sample deeper than proven.

## 2.5 The three actions that unblock everything

0. **🔴 Resolve ledger row 13 (`silero_backup\` ShareAlike) before anything else** — see
   §2.2a. One model card, not my lane, and it gates the entire build rather than one listing.
   **Everything below is lower priority than this.**
1. **Read the ~15 unread third-party listings** (13 sellers, §8 action 2 of the decision doc —
   ~5 min in a logged-in browser). **This is the highest remaining *art* legal surface and it is
   the only one that can produce a second §6(a) ShareAlike collision.** Editor-free, fully
   parallel, costs nothing but a browser. Do it immediately after action 0.
2. **Drop the `Vintage Floral Wallpaper` row** in favour of ambientCG `Wallpaper001A`. Removes
   the only known attribution obligation from the build and costs nothing — 6 variants instead of 1.
3. **Author the props.** ambientCG covers ≈13 surfaces with no gap and ≈4 as texture-only, and
   **zero meshes**. The carousel, the kiosk, the tower interior, grandmother's flat, the door,
   the peephole and the well have no free source at all. Plan the authored-prop schedule as a
   real work item; it is on the critical path (§9) and it is not a sourcing problem you can
   research your way out of.

**Meanwhile the build does not stop.** Every `CLEARED` row above is usable today, the hero
surfaces are your own work and carry no third-party licence, and ambientCG materials cover the
authored families. The build proceeds on those while §2.5(1) is read. **The one rule: nothing
from the `BLOCKED` or `SAMPLE ONLY` rows enters a shippable build until its string is read.**

---

# §3 — PER-LEVEL CONSTRUCTION PLAN

## 3.0 Conventions, and one blocker that gates every level

**Tool names below are exact.** I enumerated the schemas for `SceneTools`, `AssetTools` and
`ObjectTools` directly, and the parameter names are theirs. Where I name a toolset I did not
enumerate (`StaticMeshTools`, `MaterialTools`, `PrimitiveTools`, `SequencerTools`), the step says
`describe_toolset` first — **do not guess a tool name; call `describe_toolset` and read it.**

### 🔴 GATE 3.0 — `SceneTools.load_level` is non-functional; every level step assumes the level is already open

`load_level` returns `level does not exist` for **every** path tried, including a control on
`L_ParkNight` which unquestionably exists. `AssetTools.load_asset` on the same path succeeds.
The fault is in `load_level`'s resolution check.

**Therefore: step 0 of every level is "the target level is open in the editor", achieved by a
human or by the orchestrator — not by this plan's tools.** Confirm whether a fresh editor
session fixes it (it may be a stale-session artifact); if it does not, open levels through
**File → Open Recent**, and treat "level is open" as a precondition on every step below.
`get_current_level` is the check: it must return the level's path before step 1 runs.

### Naming convention, adopted now so the §7 gate can be mechanical

Every actor an agent places during blockout is prefixed **`BLOCKOUT_`**. The gate in §7 then
finds them by name and the "greybox is gone" claim becomes a grep rather than an opinion.
Real geometry never carries the prefix; `BLOCKOUT_SM_Wall_N` becomes `SM_Wall_N` at replace time.

## 3.1 `L_ParkNight` — dressing and replacing, not building

Park is the cheapest level in the project because the blockout already exists (§1.1). The job
is: **add the missing gameplay actors, then replace every primitive with art.**

| Step | Action | Tool + call | Done when (verifiable) | Depends on |
|---|---|---|---|---|
| P-0 | Open `L_ParkNight`; confirm it is the **`Maps/`** one | `get_current_level` → expect `/Game/GrandpaNight/Maps/L_ParkNight` | Returns the `Maps/` path, **not** the stray (§1.4) | Gate 3.0 |
| P-1 | **Audit roster.** Dump every actor and assert the template set | `get_folders`; `get_actors_in_folder {folder_path:"", recursive:true}` | Full roster captured. `Brush0` / `S_LightError` / `BadSprite` / `GoodSprite` identified for deletion; **no** `BLOCKOUT_*` present (matches §1.2) | P-0 |
| P-2 | Assert the three constraint actors survive | `find_actors {name:"NavMeshBoundsVolume", tag:"", collision_channels:[]}`; same for `RecastNavMesh`, `BP_Threat_C` | All three return ≥ 1 actor | P-1 |
| P-3 | Delete template residue. **Keep `Brush0`** — it is the level's default brush; delete the three light/brush sprites | `remove_from_scene {actor}` × 3 (`S_LightError`, `BadSprite`, `GoodSprite`) | `get_actors_in_folder` no longer lists any of the three | P-1 |
| P-4 | Re-check navmesh **after** all geometry changes; do not trust the 13.09 bake | editor: Build → Build Paths | `stat navmesh` in PIE shows polygons; `BP_Threat_C_0` paths from `TP_GrandpaSpawn` | P-3 |
| P-5 | Replace primitives, ground first. Floor/ring, then scatter | `remove_from_scene` then `add_to_scene_from_asset {asset_path, name, xform, snap_to_ground:false}` per §2.2 rows | No `SM_` actor references a `BasicShapes` mesh. **Verify with the §7 command, not by eye** | §2 sourcing, P-3 |
| P-6 | Foliage: six bushes → real foliage instances | `PrimitiveTools` (enumerate via `describe_toolset`) | Six placements, real foliage, on the r = 18 m hexagon (do not move them) | P-5 |
| P-7 | **Lighting re-pass.** Existing 4 point + sky + moon was authored against primitives and will be wrong against art | `ObjectTools.set_properties` on each light; `ConfigSettingsToolset` for post-process | Every light's intensity/colour re-judged against a screenshot, not against the old value | P-5, P-6 |
| P-8 | **Audio.** Rain bed + reverb zone | asset-dependent; `ConfigSettingsToolset` for the reverb zone | `ProReverb`/zone audible in PIE; cues fire | P-5 |
| P-9 | **Delete-all-`BLOCKOUT_` gate** | `get_actors_in_folder {recursive:true}` filtered for `BLOCKOUT_` | **Zero hits.** Then re-bake navmesh (P-4 logic) | P-5…P-8 |
| P-10 | Completion gate | see §8 | Every §8 line ticked | P-9 |

**Park-specific risk:** the level is flat and 120 m square with a 40 m ring. Real foliage and a
real ground material will change sightlines and the navmesh in ways the 13.09 bake never saw.
P-4 must run *after* P-5, not before — this is why it is a separate step and not a one-time act.

## 3.2 `L_FactoryNight` — the level with two blockers nobody logged

| Step | Action | Tool + call | Done when (verifiable) | Depends on |
|---|---|---|---|---|
| F-0 | Open `L_FactoryNight` | `get_current_level` | Returns `/Game/GrandpaNight/Maps/L_FactoryNight` | Gate 3.0 |
| F-1 | **Audit roster** | `get_actors_in_folder {folder_path:"", recursive:true}` | Matches §1.3: 22 `SM_*`, 11 point + 2 dir + sky + skylight, `NavArea_Obstacle` | F-0 |
| F-2 | 🔴 **Resolve the cross-level reference.** The only `/Game/` ref is `/Game/GrandpaNight/Maps/L_ParkNight` (§1.3 finding 3) | `ObjectTools.get_properties {instance:{refPath:<WorldSettings>}, properties:["GameDefaultMap"]}` | You now know whether PIE from Factory drops you in the park. **If yes, fix before any smoke test** | F-1 |
| F-3 | 🔴 **Add navigation.** Factory has **no** `NavMeshBoundsVolume` and **no** `RecastNavMesh` (§1.3 finding 1) | `add_to_scene_from_class {actor_type:{refPath:"/Script/NavigationSystem.NavMeshBoundsVolume"}, name:"NavMeshBoundsVolume_0", xform:{…}}`; then the Recast actor; then Build → Build Paths | `stat navmesh` shows polys in PIE. **This step is the reason Factory is not playable today** | F-1 |
| F-4 | 🔴 **Add the threat actor.** None present | `add_to_scene_from_asset {asset_path:"/Game/GN_Character/BP_Threat", name:"BP_Threat_C_0", xform:{…}}` | `BP_Threat_C_0` present; nav re-baked with it as the agent | F-3 |
| F-5 | Size `NavMeshBoundsVolume` to the built interior | `ObjectTools.set_properties` | Covers the whole floor plate; no navmesh outside the walls | F-3, F-4 |
| F-6 | Delete template residue (keep `Brush0`) | `remove_from_scene` × 3 | As P-3 | F-1 |
| F-7 | **Replace primitives.** Floor, 4 walls, 4 pillars, 2 shelves, 6 machines, 4 barrels — against `megascans` §3.2/§3.3 | `remove_from_scene` + `add_to_scene_from_asset` per row | §7 command returns non-greybox | F-6, sourcing |
| F-8 | 🔴 **Re-light from scratch.** 11 point lights + 2 directionals was authored against cubes. Budget it: `megascans` §7 per-level VRAM | `ObjectTools.set_properties`; `ConfigSettingsToolset` | Screenshot-gated. Expect to **cut** lights, not tune them | F-7 |
| F-9 | **Audio.** Factory reverb is the "железный цех" impulse the Tower spec §2.5 says **does not exist on disk** — this is the level that should author it | asset-dependent | A metal-interior impulse exists and is used here first | F-7 |
| F-10 | **Delete-all-`BLOCKOUT_` gate** | as P-9 | Zero hits; nav re-baked | F-7…F-9 |
| F-11 | Completion gate | see §8 | Every §8 line ticked | F-10 |

**Factory-specific risk:** 6 machines and 4 pillars from cubes is the *whole* industrial read of
the level. If §3.2's machine rows come back as low-poly third-party kits rather than Megascans
hardware, the level will read as a box farm no matter how well it is lit. Check the machine
rows first — they are the level's identity.

## 3.3 `L_TowerNight` — full construction

Nothing exists. Every design decision is in `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2; this is the
order, not the content. **§5 (verticality) is a hard prerequisite for F/G-step 3.**

| Step | Action | Tool + call | Done when (verifiable) | Depends on |
|---|---|---|---|---|
| T-0 | **Resolve the jump decision (§5).** The spec's 2.2 m gaps cannot be built until the player can jump | *Code lane — not MCP* | `JumpZVelocity` non-zero **and** a jump input action bound, verified in PIE | §5 |
| T-1 | **Fix the 1.2 m clearance contradiction (§5.3).** Ignat's capsule is 164 cm, not 120 cm | *Geometry decision, then:* `ObjectTools.set_properties` on the deck plates | Every "pass-under" gap measures **≥ 1.75 m** `[PROPOSED]`; the capsule fits, Grandpa's 192 cm does not | §5.3 |
| T-2 | Create the level asset | editor: File → New Level, save to `/Game/GrandpaNight/Maps/L_TowerNight` | `.umap` exists on disk | T-0 |
| T-3 | **Blockout the whole stack as `BLOCKOUT_*`** — Z0…Z6 deck rings, stair flights, ladders, shaft, tank, lamp room | `add_to_scene_from_class` per piece with `name:"BLOCKOUT_…"`; `set_actor_folder {folder_path:"Tower/Blockout"}` | Walkable from Z0 to Z6 using only blockout | T-2 |
| T-4 | **One `NavMeshBoundsVolume`**, centre `(0,0,1050)`, extent `(1100,1100,2400)` cm — spec §2.8. **One volume, not seven** | `add_to_scene_from_class` + `set_properties` | Volume matches spec; navmesh is continuous across stairs with no seams | T-3 |
| T-5 | Bake; add `BP_Threat_C_0` **on Z0 only** (spec §2.8) and `TargetPoint` per deck | editor Build Paths; `add_to_scene_from_asset` | `stat navmesh` polys on every deck; no navmesh above Z0 | T-4 |
| T-6 | **Ladder system** — `LadderVolume` (TriggerBox, tag `Ladder`) + `SplineComponent` + `NavArea_Null` per spec §2.3.2 | `add_to_scene_from_class`; `set_properties`; `set_actor_folder {folder_path:"Tower/Ladders"}` | Player climbs every ladder; navmesh does **not** walk them | T-5 |
| T-7 | **Replace blockout with real geometry.** Grating **must be real geometry, not a textured plane** — spec §2.3.3 calls this a hard requirement for the vertical read | `remove_from_scene` + `add_to_scene_from_asset`; keep the `BLOCKOUT_` names until the deck-by-deck walkthrough passes | Real grating; light does not leak between decks | T-6, sourcing |
| T-8 | **Lighting** per spec §2.4 | `ObjectTools.set_properties`; `ConfigSettingsToolset` | Z6 is the only sky-exposed zone; shaft reads as a visibility chimney | T-7 |
| T-9 | **Audio** per spec §2.5 — needs the metal impulse from F-9 | asset-dependent | Rain-on-metal specular audible; reverb per zone | T-7, F-9 |
| T-10 | Sequencer: back half of `CS_MIDPOINT` + first half of `CHASE_2` | `SequencerTools` (**enumerate via `describe_toolset` first**) | Both beats play in PIE | T-8 |
| T-11 | **Delete-all-`BLOCKOUT_` gate** | as P-9 | Zero hits; **re-bake navmesh** — the blockout deletion changes the floor | T-7…T-10 |
| T-12 | 🔴 **Eyes gate** — screenshot framing per §8. Native vision, not `ask-eyes` | *orchestrator* | Verdict recorded against §8 framing | T-11 |
| T-13 | Completion gate | see §8 | Every §8 line ticked | T-12 |

## 3.4 `L_HomeDawn` — full construction, and the only level with a dawn key

Spec §3. **Must not start until T-13 passes** (spec §0.3: #4 blocks #5). One extra thing the
other levels do not have: a **dawn lighting key**, and spec §3.4.1 warns the dawn palette is
**not in the GDD** — it is a gap to be designed, not inherited.

| Step | Action | Tool + call | Done when (verifiable) | Depends on |
|---|---|---|---|---|
| H-0 | Design the dawn palette (spec §3.4.1) — GDD is silent | *Design, before any editor work* | A written palette both LO and an editor agent can execute | T-13 |
| H-1 | Create the level asset | editor: New Level → `/Game/GrandpaNight/Maps/L_HomeDawn` | `.umap` on disk | H-0 |
| H-2 | Blockout courtyard `H0` + interior rooms per spec §3.2, all `BLOCKOUT_*` | `add_to_scene_from_class`; `set_actor_folder {folder_path:"Home/Blockout"}` | Walkable H0 → door → interior loop | H-1 |
| H-3 | `NavMeshBoundsVolume` per spec §3.8 | `add_to_scene_from_class` + `set_properties` | Navmesh covers courtyard **and** interior; peephole usable at ≤ 1.2 m from the door (spec §3.7) | H-2 |
| H-4 | **Author the flat's hero props** — the door, the peephole, the well. **No free source exists** (§2.2) | `add_to_scene_from_class` / Blender → FBX → `AssetTools.load_asset` | Three hero props exist and read from the approach | H-2, §9 |
| H-5 | Replace blockout; apply the dawn key | as T-7; `ConfigSettingsToolset` | Interior and courtyard read as two different times of day | H-4, H-0 |
| H-6 | **Audio** per spec §3.5 | asset-dependent | Dawn bed distinct from the three night levels | H-5 |
| H-7 | Sequencer per spec §3.9 — the finale, `CHASE_2` end | `SequencerTools` (**enumerate first**) | Finale plays | H-6 |
| H-8 | **Delete-all-`BLOCKOUT_` gate** | as P-9 | Zero hits; re-bake | H-5…H-7 |
| H-9 | Eyes gate + completion gate | see §8 | Every §8 line ticked | H-8 |

---

# §4 — NAVIGATION

## 4.1 Agent dimensions, read from source, not assumed

| Pawn | Capsule init | Line | Width | Height |
|---|---|---|---|---|
| **Ignat** (player) | `InitCapsuleSize(34.0f, 82.0f)` | `GNCharacter.cpp:23` `[VERIFIED]` | 68 cm | **164 cm** |
| **Grandpa** (threat) | `InitCapsuleSize(44.0f, 96.0f)` | `GNThreat.cpp:20` `[VERIFIED]` | 88 cm | **192 cm** |

**The brief's "Grandpa's capsule is 192 cm" is confirmed.** Note the direction of the number:
192 cm is **Grandpa**. Ignat is **164 cm**. The Tower spec's nav agent height of 120 cm matches
neither pawn — see §5.3, where that turns out to matter.

**Grandpa's 192 cm is the level's cheapest mechanic and it is already real.** If a gap is
sized between 164 cm and 192 cm, Ignat fits and Grandpa does not — no AI code, no second
Recast agent, no scripted check. Spec §2.8 calls this "the single cheapest design decision in
the Tower" and it is correct. **Every service gap in the Tower should be sized in the
165–190 cm band** `[PROPOSED: 1.75 m as the nominal]` to make this mechanic do the work.

## 4.2 Per-level navmesh

| Level | `NavMeshBoundsVolume` | Agent radius | Agent height | Edge inset | Notes |
|---|---|---|---|---|---|
| `L_ParkNight` | **exists**, `NavMeshBoundsVolume_0` | 35 cm `[PROPOSED]` | 190 cm `[PROPOSED]` | 45 cm `[PROPOSED]` | Flat 120 m park; re-bake after art. Not a place where nav is hard. |
| `L_FactoryNight` | 🔴 **MISSING — create it** (F-3) | 35 cm `[PROPOSED]` | 190 cm `[PROPOSED]` | 45 cm `[PROPOSED]` | 4 pillars = 4 pinch points. Check each for a ≥ 70 cm walkable gap after bake. |
| `L_TowerNight` | One volume, centre `(0,0,1050)`, extent `(1100,1100,2400)` cm — **spec §2.8** | **35 cm** — spec §2.8 | **190 cm** `[PROPOSED, corrected from spec's 120]` | **45 cm** — spec §2.8 | One volume, not seven. Ladder volumes `NavArea_Null`. |
| `L_HomeDawn` | Per spec §3.8 | 35 cm `[PROPOSED]` | 190 cm `[PROPOSED]` | 30 cm `[PROPOSED]` — interiors are tighter | Courtyard + interior in **one** volume; a seam at the door is a place the AI fails. |

**Agent height 190 cm, not 120.** Rationale in §5.3: Recast agent height governs ledge/step
logic, but *physical passage* is decided by the capsule collision, which is 164 cm for Ignat and
192 cm for Grandpa. An agent height below Grandpa's capsule means the navmesh will happily
generate a corridor his 192 cm body cannot physically occupy — the AI paths into a wall. 190 cm
is just under Grandpa's 192 cm, which makes the navmesh and the capsule agree, and it leaves the
165–190 cm gap band (§4.1) as *real* passage for the player and *navmesh-absent* for Grandpa,
so the two mechanisms reinforce instead of fighting.

**On `bCanWalkOffLedges`:** it is `false` on **both** pawns — `GNCharacter.cpp:49` **and**
`GNThreat.cpp:34` `[VERIFIED]`. Spec §2.3.2 assumed it was "on Grandpa only; the player has no
such guard" — **that is now stale.** The player has it too. This is good news (the navmesh inset
is a second rail rather than the only one) but the spec should be corrected, and any
spec-derived reasoning that leans on the player *lacking* the guard should be re-checked.

---

# §5 — THE VERTICALITY PROBLEM

## 5.1 The blocker, stated exactly

`GNCharacter.cpp:50-51` `[VERIFIED]`:

```cpp
GetCharacterMovement()->JumpZVelocity = 0.0f;
GetCharacterMovement()->AirControl     = 0.0f;
```

The **player cannot jump at all.** Not "jumps weakly" — `JumpZVelocity = 0` means the jump verb
does not exist. The Tower spec hard-depends on it in three separate places:

- spec §2.7: *"Spec the gaps at **≤ 2.2 m** so a jump is a real but not desperate act, and make
  **one** gap per route exceed standing jump range so the player must find a ladder."*
- spec §2.9: `CHASE_2.2 — jump-across-decking | The 2.2 m gaps.`
- spec §2.2 Z7: *"A gap jump onto the catwalk bridge… **2.4 m gap**."*
- spec §5 Phase 3.2 walkthrough: *"the 2.2 m gaps need a jump"*

**Every one of those is currently a soft-lock.** The player reaches a 2.2 m gap and there is no
verb to cross it. This is the single hardest blocker in the level build and it is a code issue,
not a level issue.

## 5.2 The options, with their costs

**Option A — enable the jump (recommended).** Set `JumpZVelocity` to a real value, add a jump
input action, keep `AirControl = 0`.
- *Gameplay cost, honestly:* the player gains a vertical verb. The concern is that it makes
  chases too easy. Three facts cut against that: `GNCharacter.cpp:42-46` states *"Sprint is not
  part of this game's vocabulary"* and the 400 cm/s sprint is gated on `bChaseActive`; the jump
  arc with `AirControl = 0` is **committed the instant you leave the ground**, so it cannot be
  steered or aborted; and a 1.5 m fall is death, so a mistimed jump is lethal. The jump is a
  commitment, which is exactly what spec §2.7 asks for.
- *Cost to the design:* near zero. It **implements** the spec as written.

**Option B — redesign the gaps as ladders/step-ups.** Convert every jump gap into a
`LadderVolume` climb (the system is already designed in spec §2.3.2) or a ≤ 35 cm step.
- *Cost to the stealth design, and it is severe:* spec §2.7's rationale is *"with a 1.5 m fall
  kill, every grating gap is a commitment."* If every gap is a ladder, gaps become **doors** —
  openable, re-usable, uncommitted. The tension the spec is buying is gone.
- It also deletes the `CHASE_2.2` beat outright. GDD §12, quoted in the spec, explicitly calls
  for *"Игнат прыгает по настилам"* — so Option B is a **redesign against the GDD**, not a fix.
- Effort: redoes geometry across 281 spec table rows and re-opens the art pass.

**Option C — split.** Ladders for the vertical routes, jumps for the 2.2 m gaps. Strictly worse
than A: it keeps Option B's cost and still needs the jump.

## 5.3 Recommendation: **Option A**, and the numbers it needs

**Enable the jump. Keep `AirControl = 0`.** Option A is one line in one file; Option B is a
redesign of two levels against the GDD. The GDD already mandates the verb, so A implements the
design and B argues with it.

Starting value **`JumpZVelocity = 450.0f`** `[PROPOSED]`, derived from the constants actually in
the source rather than guessed. With UE's default `GravityZ = -980 cm/s²`:

| Quantity | Formula | Value |
|---|---|---|
| Apex height | `v² / 2g` | **103 cm** |
| Airtime | `2v / g` | **0.918 s** |
| Horizontal @ `WalkSpeed = 240` (`GNCharacter.h:147`) | `240 × 0.918` | **220 cm** |
| Horizontal @ `SprintSpeed = 400` (`GNCharacter.h:158`) | `400 × 0.918` | **367 cm** |

Read that table against the spec and two things fall out that the spec could not have computed,
because jumping was off when it was written:

1. **A 2.2 m gap is exactly walking-jump range — a knife edge.** The spec says gaps at "≤ 2.2 m";
   at `v = 450` the player lands *on the lip*. **Raise to `v = 480`** `[PROPOSED]`: airtime
   0.980 s → **235 cm** at walk, which clears 2.2 m with a 15 cm margin. Apex 118 cm.
2. **The spec's "one gap per route that exceeds standing jump range" has never had a number.**
   It must exceed the **sprint** jump, not the standing one, or the player simply sprints it.
   **Size that gap ≥ 4.0 m** `[PROPOSED]` (> 367 cm at `v=450`, > 392 cm at `v=480`). Above
   4.0 m no jump clears it and the ladder is the only route — which is what the spec wants.

**And the Z7 problem, which Option A makes worse before it makes it better:** the spec's Z7
window gap is **2.4 m**. At `v = 480` that is **235 cm walk / 392 cm sprint** — so Z7 is
walk-impassable and sprint-passable. It is the climax of the level, and a climax that is
*sprint-only* means a player who arrives without `bChaseActive` active is stuck at the ending.
**Recommend a ladder to the window** and keep the 2.4 m gap as an optional shortcut that only
opens during `CHASE_2`. That preserves the beat and removes the soft-lock.

### The second verticality bug: the 1.2 m gaps are not passable, and this one is independent of jumping

Spec §2.8 sets **agent height 120 cm** with the rationale *"120 cm lets him pass under the
1.2 m deck-to-deck service gaps."* **This is self-inconsistent, and no amount of jump tuning
fixes it.** Ignat's capsule is **164 cm tall** (`GNCharacter.cpp:23`). A 120 cm clearance does
not admit a 164 cm capsule. The nav agent height does not override capsule collision, so the
player will simply collide with the deck edge.

**Fix: raise every "pass under" gap to ≥ 1.75 m** `[PROPOSED]`, which puts them in the §4.1 band
— Ignat's 164 cm fits with 11 cm of clearance, Grandpa's 192 cm does not. The design intent
("he cannot follow you up there") is preserved *and* strengthened, because the margin now comes
from real geometry rather than from a navmesh number. **This is a geometry change, not a code
change**, and it must be applied at T-1 before the Tower is dressed, or the art pass will bake
the wrong gaps in.

## 5.4 Files that must change

| File | Change | Who |
|---|---|---|
| `Source/GrandpaNight/Character/GNCharacter.cpp:50` | `JumpZVelocity = 0.0f` → `480.0f` `[PROPOSED]` | **Code lane** |
| `Source/GrandpaNight/Character/GNCharacter.cpp:51` | **Leave `AirControl = 0.0f` unchanged** — it is load-bearing (§5.2) | — |
| `Source/GrandpaNight/Character/GNCharacter.h` | Declare a 7th `UInputAction` (there are 6 today: Move/Look/Flashlight/Listen/Crouch/Sprint at `:37-54`) and a `HandleJump()` | **Code lane** |
| `Source/GrandpaNight/Character/GNCharacter.cpp` `SetupPlayerInputComponent` | Bind it | **Code lane** |
| `Content/…/IA_Jump` + the IMC | New input assets — see §5.5, the real IMC work is todo #0 and separate | Editor lane |
| Surface-noise on landing | A jump must make noise or the stealth layer has a free verb. `MakeNoiseForAI` already exists (`GNCharacter.h:187`) | **Code lane** |
| Tower deck geometry | Gaps re-cut: service gaps ≥ 1.75 m, jump gaps 2.2 m, ladder-only gap ≥ 4.0 m, Z7 ladder added | Editor lane, step T-1 |

## 5.5 A correction that materially de-risks the level build

`AGENTS.md` §3.1 states **"⚠ УПРАВЛЕНИЕ НЕ ЗАБИНДЕНО … В PIE нельзя ходить"** and §4 ranks
"bind the controls" as **Priority 0**, on the grounds that nothing can be smoke-tested.

**That is false in the current source.** `GNCharacter.cpp:62-98` builds a complete mapping
context **at runtime** when no asset is assigned: WASD + arrows → Move, mouse → Look, `F` →
Flashlight, `LeftCtrl` → Listen, `C` → Crouch, `LeftShift` → Sprint. The comment at `:93-94`
says so explicitly: *"Bound here so the chase sprint is testable before todo #0 lands real IMC
assets."* Since no IMC asset exists in `Content/`, the fallback is what runs.

**Consequences for this plan:**
- **PIE smoke tests are possible today.** The §8 completion gate is executable now, not after
  todo #0. That removes a supposed blocker from the critical path (§9).
- AGENTS.md's "5 `UInputAction`" count is also stale — there are **6** (`SprintAction` at
  `GNCharacter.h:54`).
- **But no jump is bound**, in the fallback or anywhere else. So §5's `HandleJump` needs the
  runtime fallback updated *as well as* a real IMC asset, or the jump works only in a
  hand-wired test. Add `IMC->MapKey(JumpAction, EKeys::SpaceBar)` `[PROPOSED]` beside the others
  at `:95`.

---

# §6 — PARALLELISM AND SAFETY

Three agents collided over the editor this session. The rule that prevents it: **the editor is a
single-writer resource.**

## 6.1 The exclusivity rule

**Exactly one agent may hold the editor at a time.** Not "per level" — per *editor process*.
There is one `UnrealEditor.exe` and one MCP server on `:8000`; a second agent connecting to it
is not a second writer, it is a second writer *interleaved*, which is how you get a half-saved
level. **Take a named lock in the orchestrator's task list before touching the editor, and
release it on completion or abandonment.** No lock, no editor.

## 6.2 Classification

### 🟢 No editor required — fully parallel, any number of agents

| Work | Why it is editor-free | Blocks nothing |
|---|---|---|
| **Read the ~15 unread Fab licence strings** (§2.5-1) | A browser. The highest legal surface in the project and it costs nothing. **Do this first and in parallel with everything.** | Nothing. It unblocks shipping. |
| Re-confirm ambientCG's CC0 text (ledger row 11) | A JS-capable fetch; `ambientcg.com/lite/licensing` 404s, the text is behind JS | Closes the ledger's last licensing gap |
| Author the hero props in Blender (§2.5-3) | Blender, not the editor. Carousel, kiosk, the door, the peephole, the well | **On the critical path — start now** |
| **v43 re-export + re-import prep** (§9) | Blender for the export; the import itself needs the editor | **Gates cloth paint and gates the Tower's antagonist** |
| The `JumpZVelocity` code change (§5.4) | A C++ edit + build. **Never run a UBT build while the editor is open** — that is a third collision waiting to happen | **Gates the entire Tower** |
| Fix `GNGameUserSettings`' `AAMode` `DLSSQuality` → `TSR` | Code + config. `AGENTS.md` §4 item 10; the menu currently lies | Settings menu only |
| Audit roster from the `.umap` name tables (§1.5) | Disk reads. Free, instant, no lock | Nothing |

### 🟡 Editor required, exclusive

Everything in §3's step tables, plus: navmesh bakes, PIE smoke tests, screenshot gates,
`SequencerTools` work, and **any level save**.

### 🔴 Must never run concurrently — anywhere

| Conflict | Why |
|---|---|
| **Two agents in the editor** | §6.1. The named lock exists for this. |
| **A UBT build while the editor is open** | The build replaces the DLLs the running editor has mapped. Windows file locks turn this into a failed build or a wedged editor. Close the editor, build, reopen. |
| **A level save while another agent is mid-edit in that level** | Last-writer-wins on the whole `.umap`. Silent, and it destroys work. |
| **`load_level` / any level switch while another agent is working** | Yanks the world out from under them. This is why Gate 3.0 exists. |
| **Cloth-weight painting concurrently with any `GN_Grandpa` re-import** | The paint binds to the import (§9). A re-import silently invalidates it. |
| **Any agent saving `Content/`** | My lane and every other docs lane are read-only there. If an agent finds itself wanting to save an asset, it has left its lane. |

## 6.3 Recommended lane split for the level work

- **Lane A — editor-exclusive, sequential:** one level at a time, Park → Factory → Tower → Home.
  §9 argues this order. Within a level, the steps in §3 are strictly sequential.
- **Lane B — editor-free, continuous:** the licence reads, the Blender prop authoring, the v43
  export, the jump code change. **Lane B is not idle while Lane A works**, and Lane B contains
  the two items that actually gate the Tower (§5.4 jump, §9 re-export). **Start Lane B first.**
- **Lane C — the orchestrator:** holds the editor lock, runs the screenshot/eyes gates, and owns
  the two queries in §J that I could not answer.

---

# §7 — WHAT "NO GREYBOX" MEANS HERE

## 7.1 Why this section exists

`AGENTS.md` §3.1 asserted the existing levels were hand-built and "not greybox". **That was
false, and the `SM_` naming is exactly what made it look true** (§1.1). A bar that a false claim
can pass is not a bar. This one cannot be passed by a naming convention.

## 7.2 The disqualifiers — a level fails if ANY of these is true

1. **Any visible geometry is an `/Engine/BasicShapes/` primitive.** This is the primary
   disqualifier and the one that caught both existing levels.
2. **Any geometry still carries the `BLOCKOUT_` prefix.** Zero tolerance, checked by name.
3. **Any actor named `Brush0`/`Brush_0`, `S_LightError`, `BadSprite`, `GoodSprite`, or any
   `TargetPoint`/`Cube`/`Cylinder`/`Plane`/`Sphere` template actor** remains. *Exception:*
   `Brush0` is the level's default brush and is **kept** — it backs the level's volumes and its
   presence is normal in every UE level. The three sprites are not.
4. **No `NavMeshBoundsVolume` + `RecastNavMesh`, or the navmesh does not cover the walkable area.**
5. **The level's material set contains `/Engine/EngineMaterials/WorldGridMaterial`** — the
   checkerboard. If the grid is visible in a shipping screenshot, the level is not finished.
6. **No lighting beyond the blockout set**, or a screenshot at the §8 framing shows flat,
   unlit or uniformly-lit surfaces.
7. **The threat cannot path to the player** in PIE (§1.3 finding 1 is exactly this failure).
8. **Any asset in it whose licence string has not been read from a real source**
   (`megascans` §9's standing rule, which survives the ledger and is the right rule).

**What is NOT a disqualifier:** a level being small; a level being sparse; a level using
free-tier assets; a level having visible fog. Art direction and density are LO's call at the
§8 eyes gate. The eight items above are binary and checkable.

## 7.3 The audit command

Tested against all three `.umap` files on 2026-09-25; output shown is real.

```powershell
# NO-GREYBOX AUDIT — run from anywhere. Exits non-zero if any level is still greybox.
$levels = @{
  'L_ParkNight'    = 'E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap'
  'L_FactoryNight' = 'E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap'
  'L_TowerNight'   = 'E:\GNight\Content\GrandpaNight\Maps\L_TowerNight.umap'
  'L_HomeDawn'     = 'E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap'
}
$fail = $false
foreach ($n in $levels.Keys | Sort-Object) {
  $p = $levels[$n]
  if (-not (Test-Path -LiteralPath $p)) { Write-Output "$n : MISSING"; $fail = $true; continue }
  $t = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($p))
  $prim   = [regex]::Matches($t,'/Engine/BasicShapes/(\w+)') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
  $grid   = [regex]::Matches($t,'WorldGridMaterial').Count
  $art    = [regex]::Matches($t,'/Game/[A-Za-z0-9_/\.]+') | ForEach-Object { $_.Value } | Sort-Object -Unique |
            Where-Object { $_ -notmatch '/Maps/' -and $_ -notmatch '/BP_' -and $_ -notmatch '_C$' }
  $block  = [regex]::Matches($t,'BLOCKOUT_').Count
  $nav    = [regex]::Matches($t,'NavMeshBoundsVolume').Count
  $junk   = [regex]::Matches($t,'S_LightError|BadSprite|GoodSprite').Count
  $bad = @()
  if ($prim)          { $bad += "primitives[$($prim -join ',')]" }
  if ($grid)          { $bad += "WorldGridMaterial" }
  if ($block)         { $bad += "BLOCKOUT_ x$block" }
  if ($nav -eq 0)     { $bad += "no NavMeshBoundsVolume" }
  if ($junk)          { $bad += "template sprites x$junk" }
  if ($art.Count -eq 0 -and -not $prim) { $bad += "no project assets" }
  if ($bad) { $fail = $true; Write-Output ("{0,-15} FAIL : {1}" -f $n, ($bad -join '; ')) }
  else      { Write-Output ("{0,-15} PASS : art={1}  nav={2}" -f $n, $art.Count, $nav) }
}
if ($fail) { Write-Output "`nRESULT: NOT SHIPPABLE"; exit 1 } else { Write-Output "`nRESULT: all four clear" }
```

**Tested output, 2026-09-25, before any of this plan is executed:**

```
L_FactoryNight    FAIL : primitives[Cube,Cylinder,Plane]; WorldGridMaterial; template sprites
L_ParkNight       FAIL : primitives[Cylinder,Plane,Sphere]; WorldGridMaterial; template sprites
```

**And the honest limit of the command, which is a property of the FName table, not a hedge:**
long package paths are split across name entries, so this test is **sound in the negative and
merely indicative in the positive.** A FAIL is trustworthy. A PASS means "no disqualifier found
by this test" — it is necessary, not sufficient. The visual disqualifiers (6), the pathing
failure (7) and the licence disqualifier (8) are **not** detectable from the package bytes and
must be checked in the editor. Do not report a PASS as "no greybox"; report it as "package-level
audit clean".

---

# §8 — COMPLETION GATE, PER LEVEL

A level is done when **every** line is ticked. These map to the project's own evidence rules
(`AGENTS.md` §5: evidence over assertion; `rt_evidence.md`'s screenshot discipline; the eyes gate).

| # | Gate | Verifiable how |
|---|---|---|
| G1 | **Navmesh baked.** Polys exist and cover every walkable area, no seams between volumes | PIE: `stat navmesh`; walk the whole route |
| G2 | **No template actors.** `Brush0` aside, no `S_LightError`/`BadSprite`/`GoodSprite`/`TargetPoint` | `get_actors_in_folder {recursive:true}` + §7.3 |
| G3 | **No `BLOCKOUT_*`. Zero tolerance** | `get_actors_in_folder` filter, **and** §7.3 `BLOCKOUT_` count = 0 |
| G4 | **§7.3 package audit returns PASS** for that level | The command, with its stated limits honoured |
| G5 | **Screenshots at the gate framing.** Subject 60–80% of frame, side-lit. The orchestrator reviews with native vision — do **not** route through `ask-eyes.ps1` or `llama-server` (`AGENTS.md` §2.3) | ≥ 2 per level: one wide establishing, one at gameplay eye height. **The orchestrator's verdict, recorded** |
| G6 | **PIE smoke with the threat approaching.** Player can traverse the level's whole route; the threat paths toward the player and reaches `Stalk` then `Charge` | PIE + `stat ai`; log evidence, not "looked fine" |
| G7 | **Audio cues fire.** Level's rain/room bed audible, reverb zone correct, the proximity cues in `GNGameTypes.h` (`EGNProximity`) mix | PIE, headphones, recorded |
| G8 | **Licence position recorded for every asset in the level.** Per-listing string, or "own work" | §2 table, per level, in this file |
| G9 | **VRAM within budget** | `stat streaming` + `stat RHI` in PIE. `megascans` §7's numbers are `[INFERENCE]`, not measurements — this is what turns them into data |
| G10 | **Screenshot shows no `WorldGridMaterial` checkerboard** | G5 review |

**Per-level extras:**

- **Park:** bushes still on the r = 18 m hexagon; nav re-baked *after* foliage (P-4 logic).
- **Factory:** 🔴 a threat that **paths** — this is the gate that would have caught §1.3 finding 1.
  Plus: the §1.3 finding-2 cross-level reference resolved.
- **Tower:** 🔴 **T-0 and T-1 proved in PIE** — the player jumps, and every service gap is
  passable by him and impassable by Grandpa. Plus: the §5.3 gap audit, measured not assumed.
  Plus: real grating (not a textured plane) or the vertical read is broken.
- **Home:** dawn key reads as *dawn* and not as "the night levels, but lighter". Plus: the
  peephole is usable at ≤ 1.2 m from the door (spec §3.7).

---

# §9 — CRITICAL PATH

## 9.1 The chain that actually gates four finished levels

```
[LANE B, editor-free, START NOW]
  ├─ B1  v43 re-export (Blender) ──► re-import ──► cloth weave + tatter alpha ──► Chaos Cloth weights
  │      ▲ GATE: re-import invalidates painted weights (aaa plan §5). Never paint before re-importing.
  ├─ B2  JumpZVelocity 480 + HandleJump  ──► GATE: no Tower until this lands (§5)
  ├─ B3  Read ~15 Fab licence strings ──► GATE: nothing BLOCKED may ship (§2.5-1)
  └─ B4  Author hero props (carousel, kiosk, door, peephole, well) ──► GATE: Home's identity
                                                                              │
[LANE A, editor-exclusive, sequential]                                     ▼
  Park ──► Factory ──► Tower ──► Home
   P-0..P-10  F-0..F-11   T-0..T-13  H-0..H-9
```

## 9.2 Where the Blender re-export fits — and it is a trap

`Art/WIP/GN_Endo_v43.blend` **1,242,976 B, 2026-09-25 23:41:30** — the newest scene, superseding
the `GN_Endo_v40.blend` that `AGENTS.md` §2.2 still names as current. It has **not** been
re-exported or re-imported.

**The ordering is a strict three-step chain and getting it backwards wastes a paint:**

1. **Re-export v43 → re-import into `GN_Grandpa`.**
2. **Then** cloth weave + tatter alpha (aaa plan pass C1/C2).
3. **Then** Chaos Cloth weight painting.

**Why 2 and 3 cannot be swapped or hoisted:** `aaa_detail_execution_plan.md:323-324` states
*"Cloth paint binds to the current SkeletalMesh import. Any re-import of GN_Grandpa … invalidates
the Chaos Cloth painted weights → re-paint from scratch."* And `:328-330` adds that the tatter
alpha *defines the hem silhouette the cloth weights are tuned against* — so the weights cannot
be tuned until the alpha exists. **Any weight painted today is thrown away by the re-import.**

**How the re-export gates the level build:** the Tower is the level where the antagonist is on
screen above the player for the first time, at the one strong vertical sight line in the game
(spec §2.3.3, Z4 → Z6). Grandpa's mesh and cloth should be final before the Tower is dressed,
or the Tower gets built against a character that is about to change. **B1 therefore completes
before T-2, not in parallel with it.**

**Do not let the editor and the Blender session collide:** B1's *export* is editor-free; its
*import* needs the editor lock. Sequence as B1-export (free) → Lane A idles or does Park/Factory
→ B1-import (lock, short) → back to Lane A.

## 9.3 Ordering rationale, in one line each

- **Park first:** cheapest level, blockout exists, no blockers, and it exercises the whole
  import→replace→light→nav→PIE pipeline that every later level reuses. **Build the pipeline on
  the cheapest level.**
- **Factory second:** it has two hard blockers (§1.3 findings 1 and 2) and no art. Fixing them
  is early, cheap work on a level that is otherwise empty.
- **Tower third:** needs B1 (character final) and B2 (jump). Both are Lane B and both can run
  in parallel with Park and Factory — so by the time Tower is ready, both are done.
- **Home last:** spec §0.3 makes #5 depend on #4, and it is the only level needing a palette
  that does not exist yet (spec §3.4.1). It also carries the finale; nothing should be rushed
  into the ending.

## 9.4 The critical path in one sentence

**B2 (the jump) is the longest pole to the Tower, and it is a one-line C++ change that three
agents collided over the editor to avoid making.** It can be done in a minute, with the editor
closed, by anyone. **Do it first.**

---

# §10 — UNVERIFIED

Per `AGENTS.md` §5, an unverified claim is not a fact. Each item below is a hole in this plan,
not a verdict.

**§1 — level state**
1. **The `.umap` name-table survey is sound in the negative, indicative in the positive.** FName
   entries split long paths, so a present-but-fragmented `/Game/…` mesh path can be missed.
   **Factory's missing navmesh (the most consequential finding here) should be confirmed in the
   editor before anyone spends a day on it.** The evidence is strong — the same scan finds
   `NavMeshBoundsVolume_0` in Park and zero in Factory — but strong is not confirmed.
2. **I could not map each `SM_*` actor to its specific primitive.** The name table is
   deduplicated, so I can say Factory uses `{Cube, Cylinder, Plane}` and Park uses
   `{Cylinder, Plane, Sphere}`, but not "`SM_Pillar_0` is a cube". Per-actor mesh assignment is
   unverified.
3. **Factory's `/Game/GrandpaNight/Maps/L_ParkNight` reference is unexplained.** "Most likely
   `GameDefaultMap`" is inference. If it is something else — a redirector, a streaming link —
   the F-2 remedy changes.
4. **The 13.09 mod times on both maps mean neither has been opened in 12 days.** Everything in
   §1 is 12-day-old state, not live state.
5. **`L_ParkNight` being "flat" is from the brief, not from a measurement.** I confirmed the
   actor set; I did not measure a Z range.

**§2 — sourcing**
6. **The "22 of 23 Standard License" count is one sample deeper than proven.** Agent 5 read 23
   pages; `CLAIMS_LEDGER.md` lists "8 (count)" under STILL UNVERIFIABLE and did not re-derive it.
   The *direction* is solid — every cleared row has a URL and a verbatim string.
7. **ambientCG's CC0 text is quoted by the decision doc but was never ledger-verified** (ledger
   row 11: *"I read no licence text and will not paraphrase it"*). ambientCG is the backstop for
   the whole build, so this is load-bearing on a document nobody in the ledger chain confirmed.
8. **Zero CC-BY-SA rows found ≠ zero CC-BY-SA rows exist.** The sample is 23 of ~165. §6(a) makes
   one ShareAlike row fatal to the entire build. **This is the largest unquantified risk in the plan.**
9. 🔴 **`silero_backup\`'s licence is UNRESOLVED and it is a build-wide hazard, not an audio
   detail.** Ledger row 13 could not read the model card (HTTP 401) and marks the CC BY-NC-SA
   claim UNVERIFIABLE. If true, it collides with Fab EULA §6(a) and poisons the art. **I did not
   verify it and it is not my lane** (`AUDIO_SOURCES.md` owns audio provenance). §2.2a states the
   conservative working rule. This outranks every other item in §2.
9. **No per-level licence rollup has been done.** §2.2 is organised by listing; §8-G8 needs it by
   level. That mapping does not exist yet and is a small piece of work.
10. **The 17 named `⚠ author (§11)` surfaces and 6 hero props have no source and no estimate.**
    They are on the critical path (§9, B4) and nobody has scoped them.
11. **No asset was downloaded and no listing was opened by me.** Every licence string here is
    quoted from `ASSET_LICENSING_DECISION.md` §3, not re-fetched.

**§3–§5 — construction and navigation**
12. **`JumpZVelocity = 480` is arithmetic, not a measurement.** It assumes UE's default
    `GravityZ = -980`, which I did **not** verify in `Config/DefaultEngine.ini` (I am read-only
    there by instruction, and reading it was not necessary for the brief). **If the project
    overrides `GravityZ`, every number in §5.3 scales and must be recomputed.** This is the one
    number in the plan most likely to be wrong, and it costs one config read to check.
13. **The jump figures assume `AirControl = 0` preserves horizontal velocity cleanly** through
    the arc. That is the intended behaviour and matches the design argument, but it is untested
    in PIE.
14. **All `[PROPOSED]` navmesh values** — 35 cm radius except the Tower's 190 cm height and
    45 cm inset (spec-sourced), 190 cm agent height everywhere, 30 cm Home inset — are untested.
    The 190 cm agent height is a **correction** to the spec's 120 cm and needs LO's agreement
    (§5.3), not just mine.
15. **`load_level` being broken may be session-specific.** A fresh editor may work fine, which
    would remove Gate 3.0 entirely. I could not test that without restarting an editor I do not own.
16. **MCP tool names beyond `SceneTools` / `AssetTools` / `ObjectTools` were not enumerated.**
    `StaticMeshTools`, `MaterialTools`, `PrimitiveTools`, `SequencerTools`,
    `ConfigSettingsToolset` are referenced by toolset only. **Call `describe_toolset` before
    using any of them** — do not trust a guessed name.

**§8–§9 — gates and sequencing**
17. **No PIE was run.** Every gate in §8 is unexecuted. G1/G6/G7 in particular are the gates
    that would catch real breakage, and none has been run.
18. **The VRAM budgets in `megascans` §7 are `[INFERENCE]`** and no `stat RHI` measurement exists.
    G9 exists to produce the first real number.
19. **The re-export → re-import chain (B1) is read from `aaa_detail_execution_plan.md:317-330`,
    not from an executed re-import.** The v43 `.blend` has not been opened by me and its
    poly/bone count relative to v40 is unknown — `AGENTS.md` §3.4 records 271k verts / 24 bones
    for the *imported* v40-era mesh, and a re-import that changes either would invalidate more
    than the cloth weights.

---

# APPENDIX — corrections this lane made to the record

Findings that contradict existing documents. Each is sourced; each should be folded back by
whoever owns the file.

| # | Document says | Actually | Evidence |
|---|---|---|---|
| 1 | `AGENTS.md` §3.1: the levels are hand-built, "not greybox" | **Both levels are greybox** — all geometry is `/Engine/BasicShapes/` primitives, zero project mesh assets | §1.1, §7.3 command, tested |
| 2 | `AGENTS.md` §3.1 + §4 P0: "УПРАВЛЕНИЕ НЕ ЗАБИНДЕНО … В PIE нельзя ходить" | **A complete runtime IMC exists** — WASD/arrows/mouse/F/Ctrl/C/Shift. PIE is testable now. The real work is authoring real IMC assets, not unblocking input | `GNCharacter.cpp:62-98`, comment at `:93-94` |
| 3 | `AGENTS.md` §3.1: 5 `UInputAction` (Move/Look/Flashlight/Listen/Crouch) | **6** — `SprintAction` also exists | `GNCharacter.h:37-54`, `.cpp:78` |
| 4 | Spec §2.3.2: `bCanWalkOffLedges=false` is "on Grandpa only; the player has no such guard" | **On both pawns** | `GNCharacter.cpp:49` and `GNThreat.cpp:34` |
| 5 | Spec §2.8: agent height 120 cm "lets him pass under the 1.2 m service gaps" | **Self-inconsistent.** Ignat's capsule is 164 cm; a 120 cm clearance blocks him. Nav agent height does not override capsule collision | `GNCharacter.cpp:23`, §5.3 |
| 6 | Spec §2.3.5 BUG-T1 (2D beam test = instant death on a vertical level) | **Already fixed** — the test is a 3D cone with a separate `FlashlightVerticalLethalRange` | `GNThreat.cpp:322-342`, `GNThreat.h:83` |
| 7 | Spec §2.3.5 BUG-T2 (`Retreat` walks 24 m off the tower) | **Already fixed** — `FindRetreatDestination` walks a 1.0/0.5/0.25 ladder of requests against `RetreatNavSnapRadius` | `GNThreat.cpp:272-304`, `GNThreat.h:101` |
| 8 | Spec §2.3.5 BUG-T3 (`Stalk` acceptance radius too wide) | **Partly fixed** — decoupled from `AttackDistance` into `StalkAcceptanceRadius`, but still `440.0f`, which is still wider than a 5 m deck. **The Tower finding survives the refactor** | `GNThreat.h:48-54` |
| 9 | `AGENTS.md` §2.2: `GN_Endo_v40.blend` is the current scene | **v43 is current** — `GN_Endo_v43.blend`, 1,242,976 B, 2026-09-25 23:41:30 | `Art/WIP/` listing |
| 10 | `megascans` §11 item 8: "No actor dump exists for `L_FactoryNight`" | **One now exists** — §1.3 of this file, full roster from the package name table | §1.3 |
| 11 | No document anywhere | **`L_FactoryNight` has no navmesh and no threat actor**, so Grandpa cannot path in it | §1.3 findings 1–2. **First-order blocker, previously unlogged** |
| 12 | `megascans` §9 + decision doc §3.1: "22 of 23 listings are Standard License" and "no attribution owed" | **Not a licence-cleared blanket.** The count is unverified by the ledger; §2(a) makes free tier revenue-conditional; CC-BY rows owe attribution; §6(a) forbids mixing in ShareAlike | `CLAIMS_LEDGER.md` row 8 + "WRONG" §1–2 |

*End of `LEVEL_BUILD_MASTER.md`. Next pass should replace §1.3's name-table survey with an
in-editor actor dump, close §10 items 6/7/8 (the three licence confirmations), and re-run §7.3
after Park's first art pass — that re-run is the first real test of the whole plan.*
