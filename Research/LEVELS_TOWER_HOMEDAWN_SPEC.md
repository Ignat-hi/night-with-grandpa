# L_TowerNight & L_HomeDawn — Build Specification

**Project:** Night with Grandpa (`E:\GNight\NightWithGrandpa.uproject`)
**Document owner:** Agent 7 (build-spec lane), wave of 8
**Date:** 2026-09-25
**Status:** Specification only. **No `.umap`, asset, source, or config file was created, modified, moved or deleted by this document.** The editor is owned by another agent.
**Supersedes:** nothing. **Referenced by:** the editor agent that will build todo **#4** (`L_TowerNight`) and, after it, todo **#5** (`L_HomeDawn`).

---

## 0. Header — purpose, constraints, dependencies

### 0.1 Purpose

Project Outcome 4 requires **four playable levels, no greybox**: `L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn`.

On disk today (`E:\GNight\Content\GrandpaNight\Maps\`):

| Map | Bytes | State |
|---|---|---|
| `L_ParkNight.umap` | 103,678 | exists |
| `L_FactoryNight.umap` | 75,180 | exists |
| `L_TowerNight.umap` | — | **DOES NOT EXIST** (todo #4) |
| `L_HomeDawn.umap` | — | **DOES NOT EXIST** (todo #5, `blockedBy` #4) |

A third `.umap`, `E:\GNight\Content\L_ParkNight.umap` (41,103 bytes), sits at the `Content` root and shadows the real one. See **§6**.

This document is the build spec for the two missing maps. It is written so that an editor agent who has never seen either level can construct them without improvising design.

### 0.2 Constraint set (all binding)

| # | Constraint | Source of truth |
|---|---|---|
| C1 | **Zero purchases.** Free/repack sources only, provenance recorded in the README. | Project rule; `AGENTS.md` §5 |
| C2 | **Nanite on for all static level geometry**; **OFF for skeletal meshes** (both Grandpas, Ignat). | GDD §4, §8; `DefaultEngine.ini:105` `r.Nanite.ProjectEnabled=True` |
| C3 | **Lumen GI** primary, **Hardware RT** on, **virtual shadow maps** on, **Substrate** on, **Virtual Textures** on. | `DefaultEngine.ini:89-98, 190-198, 57-58` |
| C4 | **8 GB reference box.** Texture pool `4566 MB` is the binding constraint; see **§2.6** / **§3.6**. | `Research/nvidia_stack_execution_plan.md:61,65`; `Research/megascans_asset_list.md` §7 |
| C5 | **No greybox in shipped content.** Blockout is permitted as a *construction scaffold* but must be fully replaced, and the scaffold must be named so it can be audited (§5, Phase 0/2). | Project rule; see the `L_ParkNight` failure mode in **§1.2** |
| C6 | **Nanite static materials**, downscale on import (§10.2 of the Megascans file: hero 2K, tiling 1K, background 512, foliage 1K). Never ship Megascans 8K. | `megascans_asset_list.md` §10.2 |
| C7 | **Megascans licensing is NOT cleared.** Every asset was confirmed *free*; **no license string was read** (`megascans_asset_list.md` §11 items 1-3). Sourced but legally uncleared. **No asset may ship before a human pastes its license string.** | `megascans_asset_list.md` §9, §11 |
| C8 | **Do not break compiled behaviour.** `GNCharacter`, `GNThreat`, `GNGameUserSettings`, `GNVoiceSubsystem`, `GrandpaNightGameMode`, both existing levels, the 44 voice lines, `DefaultGame.ini`, ProjectID — extend only. | `AGENTS.md` §5 |
| C9 | **Eyes after every iteration.** Any geometry/material iteration ends in a main-thread VLM verdict. This lane is not the image gate; the main thread is. | `AGENTS.md` §5 |

### 0.3 Dependency: #4 must complete before #5

`L_HomeDawn` is `blockedBy` `L_TowerNight`. Concretely, three things are shared and would otherwise be built twice:

1. **The dawn material set.** `L_HomeDawn` is the only level that needs the **DRY** state of every family that `L_TowerNight` needs the **WET** state of (Megascans §6 matrix: Concrete, Brick, Rusted Metal, Corrugated, Soil Mud, Painted Planks, Leather, Foliage). The Substrate master materials are built **once** with a `Wetness` scalar; the Tower authors them wet, the Home instances them dry. Building the Home first means writing the wet variant into the wrong level.
2. **The `EGNSceneId` extension** (see **§4.1**). Both levels need it; doing it once with both values is cheaper than two recompiles.
3. **The reusable Substrate masters + the Material Parameter Collection** that drives the wet/dry scalar. Owned by the Tower build; the Home build consumes it.

**Rule for the build wave: the shared material library is a Tower deliverable.** `L_HomeDawn` is not opened until the Tower's master materials exist and the Tower has passed its eyes gate.

---

## 1. Baseline — what actually exists, and the trap in "it exists"

### 1.1 Verified disk state (2026-09-25)

```
E:\GNight\Content\GrandpaNight\Maps\
  L_FactoryNight.umap   75,180   13.09.2026 08:39
  L_ParkNight.umap     103,678   25.09.2026 20:01
E:\GNight\Content\
  L_ParkNight.umap      41,103   <- STRAY DUPLICATE, see §6
```

**`L_TowerNight` and `L_HomeDawn` do not exist as any `.umap` anywhere under `Content/`.** Verified by directory listing, not assumed.

### 1.2 The failure mode these two levels must avoid — "exists" ≠ "built"

`Research/rt_evidence.md` §7 ("CRITICAL FINDING — placeholder sector at world origin", lines 152-160) documents that the world-origin sector of `L_ParkNight` contains **leftover UE template/placeholder actors**, not built content. The documented 21-actor visible roster is `Brush_0`, `StaticMeshActor_0/1/4/5/6/8/9`, `TargetPoint_0`, `PointLight_1/2`, `SkyAtmosphere_0`, `SkyLight_0`, `ExponentialHeightFog_0` (plus `WorldSettings`, `BP_Threat_C_0`, `BuoyancyManager_0`, `DefaultPhysicsVolume_0`, `GameplayDebuggerPlayerManager_0`, `ChaosDebugDrawActor`). A rocket in a cage, spheres, a checkered floor and a single hanging bulb. Every screenshot taken at the origin graded **BROKEN** — and the honest note in `rt_evidence.md:160` is that the verdicts graded the *placeholder sector*, not the renderer.

**Three rules follow, and they are the reason this section is first:**

- **R1 — A new map is created from the Empty template, never from Basic or Open World.** `Brush_0` (the default floor brush) is the single most reliable signature of an untouched template. If a new map's roster contains `Brush_0` + `TargetPoint_0` + unnamed `StaticMeshActor_N` beyond 48 hours of blockout, it is a greybox that got committed.
- **R2 — Audit the actor roster, not the file size.** A 103 KB `.umap` can be 100% placeholder actors. The only valid built-content evidence is a `GetVisibleActors` roster plus an eyes-gate screenshot from a framed camera **inside the intended play space**.
- **R3 — `BP_Threat_C_0` must be present in every playable level.** It is the Grandpa instance. Its presence in `L_ParkNight` is confirmed in `Research/.actors_raw.txt`.

**Discrepancy — RESOLVED 2026-09-25 21:46.** The task brief states `NavMeshBoundsVolume_0` + `RecastNavMesh-Default` + `BP_Threat_C_0` exist in `L_ParkNight` as required project state. I initially could **not** confirm the first two: `Research/.actors_raw.txt` is **truncated at 2,002 characters** (it ends mid-token, `…:PersistentLevel.Abs`), so its roster is incomplete and its silence proved nothing.

A **fresh, untruncated** actor dump produced by a parallel wave agent at `E:\GNight\_staging\animfix\park_actors.json` (2,885 bytes) **confirms both, with positive evidence**:

```
...L_ParkNight:PersistentLevel.NavMeshBoundsVolume_0
...L_ParkNight:PersistentLevel.RecastNavMesh-Default
```

Together with `BP_Threat_C_0` in `.actors_raw.txt`, the required project state is **VERIFIED**: `L_ParkNight` carries one `NavMeshBoundsVolume_0`, one `RecastNavMesh-Default`, and one `BP_Threat_C_0`, and is therefore the correct NavMesh template for §2.8 / §3.8.

⚠ One caution on that dump: at 2,885 bytes it is a **curated subset**, not a full roster. It contains **no** `Brush_0`, `TargetPoint_0` or `StaticMeshActor_N` — but the original `.actors_raw.txt` **does** contain all three. So the curated dump's silence on template actors is **not** evidence the placeholders are gone. R1/R2 still stand, and a template audit still needs a *full* roster.

---

## 2. `L_TowerNight` — «ВОДОКАЧКА» (Phase 3, vertical water tower)

### 2.1 GDD fidelity

**Verbatim, GDD §9 (`GDD.md:110-112`):**

> Вертикальный уровень: старая водонапорная башня завода. Дед-эндоскелет ходит ВНИЗУ — его шаги отзываются в железных настилах (дождь барабанит по крыше — вся башня гудит). Механика высоты: чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом. Цель: пролезть в окно сушильного цеха.

> **§9 is five sentences. Everything below is a spatial interpretation of them, and every inference is marked.**

**And, GDD §12 CHASE_2 (`GDD.md:127`):**

> **CHASE_2 (Фаза 3→4)**: вертикальная погоня по башне: Дед лезет следом по лестнице, Игнат прыгает по настилам, падение = смерть.

#### The design axis, stated precisely

The single most important sentence is the **third**: *"чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом."*

This is **not** "up is safe." It is a **two-sided risk axis** with an optimum in the middle:

| | **Surface** | **Loudness to Grandpa** | **Why** |
|---|---|---|---|
| **High deck** | concrete/duckboard landing | **quiet** | your footsteps don't carry up the shaft |
| **High deck** | **grating** | **loud** | *"металл выдаёт скрипом"* — metal betrays you with creaks |
| **Low deck** | anything | **loud** | you are in his hearing volume (40 m, verified §2.8) |

So the vertical climb is a **surface-selection puzzle dressed as a climbing puzzle**: the safe route is the long one on non-metal decking, the fast route is the grating shortcut that will get you heard. `megascans_asset_list.md` §4.4 states the same constraint as an art rule — *"Multiple safe-looking routes. The tension is that most grating is the ground you fall to; if a walkway reads safe it must be safe for a reason."*

#### GDD §9 spatial interpretation — what I inferred

| GDD phrase | Interpretation | Status |
|---|---|---|
| "старая водонапорная башня завода" | An on-grounds Soviet water tower (водонапорная башня): a concrete base building (pump house) + a riveted steel column cage + a cylindrical tank + a roof deck. | **INFERRED** — the GDD names the type, not the elevation or the internal layout. The two-block form (base + stack) is period-standard. |
| "Дед ходит ВНИЗУ" | Grandpa is **confined to the ground-floor base hall and the yard**. He never ascends during the stealth phase. | **INFERRED**, and *enforced by code* — see **§2.4**. |
| "его шаги отзываются в железных настилах" | Footsteps are heard **through the deck**, not around a corner. The player must learn to read the *floor*, not the sightline. | **INFERRED** from "отзываются в настилах" (answer in the decking). |
| "дождь барабанит по крыше — вся башня гудит" | A continuous rain-on-metal bed that **masks** the player and makes the tower a resonating tube. The roof is the loudest surface; the base is the loudest *reverb*. | **INFERRED**; the masking behaviour is consistent with GDD §2.2 (*"ливень маскирует шаги"*), extended to a new surface. |
| "Цель: пролезть в окно сушильного цеха" | The objective is a **window on an upper wall of the drying shop** — entering through a window, not a door. | **INFERRED** location; the *window-as-objective* is GDD-literal and is flagged as a **Must** asset in `megascans_asset_list.md` §4.2 (*"Lamp room + the drying-shop window = the objective … The goal is a window; it must read from far away"*). |
| Deck count, dimensions, floor plan | 7 zones over ~24.5 m. | **`[PROPOSED]`** — no square metre or deck count in the GDD. See the zone table; every dimension is labelled. |

#### An ambiguity I cannot resolve from the GDD (needs an LO ruling)

GDD §1 (phase 2) says the factory phase ends with *"Дожить до рассвета 6:00 на втором этаже сушильного цеха"* — survive to 6:00 dawn **on the drying shop's second floor**. GDD §9 (phase 3, the tower) says the objective is to *"пролезть в окно сушильного цеха"* — get in through the drying shop's window.

Both name the drying shop as a terminus. If the tower's exit window dumps you back into the shop you already survived, phases 2 and 3 collapse into one. The readings that survive:

- **Reading A (adopted here, `[PROPOSED]`).** The tower stands on the factory grounds. You leave the drying shop, cross the yard, climb the tower, and at the top a **catwalk bridge** reaches the drying shop's upper window — entering *higher up* than phase 2 ended, at the top of the shop's drying racks. The shop is therefore a **bookend, not a destination**: the tower is the loop that goes out and comes back in higher. This also puts CS_MIDPOINT's *"рассветный проблеск в цехе"* (dawn flash in the shop) immediately after the tower, where the phase transitions to `L_HomeDawn`.
- **Reading B.** The GDD has a drafting error and "сушильного цеха" in §9 should read as a different building (e.g. the boiler house). Then the tower's window looks onto a separate structure.

**Reading A is adopted** because it is the only one under which all three of §9's window, §11's CS_MIDPOINT, and §1's drying-shop dawn coexist without contradiction. **This is a `[PROPOSED]` design decision and it is cheap to change** — it only moves one window prop and one catwalk. Flagged in **§7**.

### 2.2 Tower zone table

All sizes are **`[PROPOSED]`** — the GDD specifies no dimensions. All Megascans references are by **name, cited to `Research/megascans_asset_list.md` §4.2/§4.3 and reused by reference**; none is invented here.

| Zone | Purpose (gameplay) | Size (m² / m³) `[PROPOSED]` | Key props / set-dressing | Lighting intent | Megascans refs (§4.2/§4.3) | Threat relevance | Notes |
|---|---|---|---|---|---|---|---|
| **Z0 — Base machine hall** | Spawn-in, the one place you must never be. The "bottom". Grandpa's home volume. | 12 × 9 = **108 m²**, h = 5.0 m (**540 m³**) | Pump housing, feed drums, drip catchers, scrap pile, `Metal Hatch` floor penetrations, cement rubble | One sodium work-lamp at 2.6 m (the only warm source, and the one that rakes the whole hall); everything else is bounce. Sodium-orange per GDD §6. | `Industrial Concrete Floor`, `Rusty Metal Tank`, `Rusty Metal Barrel`, `Rusty steel scrap pile`, `Metal Hatch`, `Cement Rubble`, `Military Trenches Ground Mud`, `Stagnant water / biofilm` *(authored, §11)* | **Maximum.** This is where he spawns and wanders. `WanderRadius` 1800 cm keeps him inside. | The floor is wet-mirror (`megascans` §6 Concrete row: wet roughness 0.2) — your own reflection is the tell. |
| **Z1 — First landing / flight foot** | Tutorial for the height mechanic. Safe, quiet, teaches "the deck you're on is the surface that betrays you." | 4.5 × 4.5 = **20 m²** | Stair stringers, `Rusty Iron Beam` stanchions, safety kick-plate | Unlit; reads by bounce from Z0. The player arrives here and cannot see Z0. | `Modular Stairs Kit`, `Rusty Iron Beam`, `Military Trenches Beam Metal Rusted 02`, `Grime / rust-streak overlay` *(authored)* | Low — out of his 40 m hearing if you move, but see the Z0/Z1 vertical-distance note in **§2.7**. | First place the `Floor Grate Small Pack` appears — deliberately as the *unsafe* option, so the lesson lands before it is tested. |
| **Z2 — Pump deck** | Mid-climb. Machinery that turns (audio + visual motion). The mezzanine. | r = 5.0 ring → **~79 m²** walkable | `Rusty Metal Gear`, `Rusty Metal Flywheel`, pump drive, valve stands, bearing blocks | One caged inspection lamp, **flickering on a 3.1 s / 0.4 s cycle** (a scarier light than a static one, and free). | `Floor Grate Small Pack`, `Rusty Metal Gear`, `Rusty Metal Flywheel`, `Rusty Metal Stand`, `Rusty Metal Utility Cover`, `Rusty Metal Sheet` | Medium. Open to the shaft — see **§2.4** sight lines. | Megascans §4.2 rates the flywheel/gear "Should" — but the *turning* is the level's only mechanical motion above the base. Promote to Must. |
| **Z3 — Valve gallery** | The crossroads: two routes up. One grating (loud, direct). One duckboard (quiet, long). **The level's central decision.** | r = 4.5 ring → **~64 m²** | Valve wheels, `Rusty Metal Can` / `Ring` scatter, utility floor covers, drips | Two lamps, one per route, so both paths are readable before commitment. | `Floor Grate Small Pack` (fast/loud), `Military Trenches Duckboard Wood S` / `…Bridge Wood` (slow/quiet — ⚠ §8 thin, α-tested, needs care), `Rusty Metal Utility Cover`, `Rusty Metal Cover`, `Rusty Metal Can`, `Rusty Metal Ring` | Medium-high. He can hear a duckboard route from Z0 if you hurry. | Megascans §8.1: duckboard is thin/two-sided — **do not** put it on Nanite; use the legacy path (`bGenerateNaniteFallbackMeshes=True`, ini:19). |
| **Z4 — Tank support ring** | The ring walk around the tank base. Wide, exposed, the "you are visible now" beat. | r = 5.5 ring → **~95 m²** | Tank cladding, `Military Trenches Wall Metal Corrugated` series, moss at joints, drips, a `Metal Hatch` | Two opposed caged lamps → hard backlight **through** the grating. This is the level's signature image and it is why the grating must be real thin-solid geometry with real holes (Megascans §8.1). | `Rusty Metal Sheet` / `Plate` / `Panel`, `Military Trenches Wall Metal Corrugated 0x/05/09/12`, `Moss (patchy, on ledges)` *(authored)*, `Mossy Rocks`, `Standing water (material)` *(authored)* | Low-medium, but **maximum visibility** — you are silhouetted. | Megascans §6 Rusted Metal wet row: wetness runs. Vertical rust-streak overlay is a **Must** here. |
| **Z5 — Tank interior** | Optional risk pocket. Climb in through a hatch; a dead end with the best acoustics in the level. Loud to enter, then silent. | r = 3.5 → **~38 m²**, h = 4.2 m (**161 m³**) | Interior ladder, ribbed plate walls, standing water on the floor, `Rusty Metal Tank` inner surface | **No lamps.** A single grated floor plate with a deck lamp above it, so light arrives as stripes through the holes. Biofilm / stagnant water material. | `Rusty Metal Tank`, `Rusty Metal Sheet`, `Stagnant water / biofilm` *(authored)*, `Standing water (material)` *(authored)*, `Metal Ladder` | **Dead end by design** — leaving is a committed decision. | Biggest reverb volume in the game (see **§2.5**). The best place in the level to hide from everything, including the player. |
| **Z6 — Roof deck + lamp room** | The summit. Rain finally hits the player. The window must be *seen* from here. | r = 4.0 → **~50 m²** | Lamp-room glazing (multi-pane, grime), `Rope / cable` bucket line, one `Megaplants: Dead Pine` at the edge, a `Bird nest / droppings` + one caught dead branch | **The roof is the only place in the level with sky exposure.** Rain-on-metal specular is the payoff. Lamp room is a single dead interior lamp. | `Military Trenches Wall Metal Corrugated 10/11/13/14` + `…Corner 01`, `Glass (grime, multi-pane)` *(authored)*, `Rope / cable, bucket line` *(authored)*, `Megaplants: Dead Pine`, `Bird nest / droppings` *(authored)*, `Dead Shrubs` | None — he is 21 m below and cannot come up. Safe. **The only safe zone.** | Megascans §4.4: *"Bright daylight or clear sky"* is a MUST NOT; it is still night and still raining here. |
| **Z7 — The window (objective)** | The goal. A gap jump onto the catwalk bridge, then through the drying-shop window. | 2.4 m gap, **~9 m²** landing | The window itself (hero prop, multi-pane, illuminated from inside), catwalk bridge deck | **Backlit from inside the shop** — the only warm interior light in the level, and the first time the player has seen a "safe" light in three phases. | `Glass (grime, multi-pane)` *(authored — Must)*, `Floor Grate Small Pack`, `Rusty Iron Beam`, `Military Trenches Bridge Wood` | None. Terminal beat. | The Megascans file is explicit: *"The goal is a window; it must read from far away."* Its emissive interior must be visible **from Z3** as a goal beacon. This is a **gameplay-readable light**, not decoration. |

**Vertical stack, for the builder:** `Z0 z=0.00` → `Z1 z=+4.20` → `Z2 z=+8.40` → `Z3 z=+12.60` → `Z4 z=+16.80` → `Z5 z=+16.80` (inside tank, entered by hatch from Z4) → `Z6 z=+21.00` → `Z7 z=+21.00`. Deck pitch 4.20 m. Total rise to the roof ≈ **21.0 m**; 1979 Soviet plant water towers are routinely 20-28 m, so this is period-plausible `[PROPOSED]`.

### 2.3 Verticality — navigation graph, sight lines, occlusion, and the AI implication

#### 2.3.1 The verified constraint that makes this level work

I read `Source/GrandpaNight/GNThreat.cpp` rather than assume. Three lines decide the whole level:

- **Line 34 — `GetCharacterMovement()->bCanWalkOffLedges = false;`**
- **Line 35 — `GetCharacterMovement()->JumpZVelocity = 0.0f;`**
- **Lines 119-123, 238, 244, 258 — every state moves with `AIC->MoveToLocation(...)`**, i.e. Recast NavMesh only. Grandpa is planar and jump-less **by construction**, not by configuration.

**Therefore: Grandpa cannot reach any deck above the ground floor, and cannot fall off the grating either.** GDD §9's "Дед ходит ВНИЗУ" is not a design promise that needs enforcing in AI code — it is the *default behaviour of the character class that is already compiled*. `bCanWalkOffLedges = false` is a safety property here, not a limitation: it means he can never accidentally suicide off a catwalk, and the player can never be killed by an NPC falling on them.

**Design verdict: keep it. Do not give Grandpa vertical movement outside CHASE_2.**

#### 2.3.2 Navigation graph

The NavMesh cannot express a ladder, and a climbing character is not what this class is. The correct decomposition:

| Traversal | Mechanism | NavMesh involvement |
|---|---|---|
| **Deck → deck via stairs** | Walkable stair flights (4.20 m rise) | **Fully navmesh.** The Recast agent climbs the `Modular Stairs Kit` geometry as a normal slope. |
| **Deck → deck via ladder** | **CharacterMovement `MOVE_Custom` climb, driven by Blueprint.** Hold forward on a `LadderVolume`; the pawn lerps along the ladder spline, exits at the top. | **None.** Ladder volumes are marked `NavArea_Null` so the navmesh does not try to walk them. |
| **Hatch (Z4→Z5)** | Same ladder mechanism, 2.2 m. | None. |
| **Grating with real holes** | Walkable, but **mark `bCanWalkOffLedges = false` on the PLAYER too for the outer edges** — i.e. the outer 60 cm of every deck gets a low kerb or the navmesh is inset by the agent radius. | Navmesh is **inset 45 cm** from every deck's physical edge. This is a deliberate safety rail: it makes the "you can see the drop" read and prevents the navmesh from producing a walkable sliver the player can fall off. |
| **Fall** | Instant death above 1.5 m. | Not a navmesh concern. See **§2.7**. |

**Required scene actors on the ladder/trap system:** `LadderVolume` (`TriggerBox`, tag `Ladder`, with an `InstancedStaticMesh` caged-riser mesh), a `SplineComponent` for the climb path, and one `NavLinkProxy` per ladder **landing** (so his navmesh path can still terminate at a deck the player can reach from above — he just can't get there himself).

#### 2.3.3 Sight lines — the vertical gaze is the level

| From | Can see | Cannot see |
|---|---|---|
| Z0 hall | Everything on Z0. Up the stairwell shaft — a narrow slot, so Z0 sees Z1 and Z2 as *silhouettes in a slot* but not the deck surface. | Z3+ entirely. The shaft occludes. |
| Z2 / Z3 | The **central shaft volume** — decks Z2/Z3/Z4 form a visible column, so a player on Z2 sees Z3 and Z4. | The *underside* of any deck above. |
| Z4 ring | Up the tank wall to Z6 roof deck (the only strong vertical sight line in the level). | Z0. |
| Z6 roof | Nothing but sky and rain. | Everything. **The only blind zone.** |

**Design use:** the shaft is a **visibility chimney**. Being in the shaft means being seen from the decks above and below; being against the outer wall means being hidden by the tank. This is the level's spatial rhythm, and it is the reason the deck ring is an annulus rather than a disc: the middle is where you're visible, the edge is where you're not.

**Occlusion:** every deck plate is a real solid occluder. VSM + Lumen HW RT will handle the light bounce between decks correctly *if* the grating is real geometry — a grating that is a plane with a texture will leak light and destroy the entire vertical read. This is Megascans §8.1's grating rule and it is a **hard requirement for this level**, not a nicety.

#### 2.3.4 The AI implication, stated as a decision

**Verticality is a player advantage during stealth, and CHASE_2 removes it on purpose.**

- **Stealth phase:** he cannot follow you up. Your plan is *height*. You are choosing, at every decision point, a route whose **surface noise** you can afford (grating = loud, duckboard = quiet, stairs = mid).
- **CHASE_2 (GDD §12):** *"Дед лезет следом по лестнице, Игнат прыгает по настилам, падение = смерть."* He climbs after you. This is **not** navmesh movement — it is a **scripted, navmesh-free pursuit**. See **§4.4** for the required code change and **§2.8** for the stamina budget.

**Consequence: the level has two movement regimes and the player must learn both.** The stealth regime teaches surface-noise discipline; the chase regime teaches that height no longer protects you. That is a good escalation, and it is *only* available because the character class is planar — which is why the decision in §2.3.1 is to keep it rather than "fix" it.

#### 2.3.5 **Three verified bugs that will break this level if not fixed**

These are the highest-value findings in this document. All are read directly off `GNThreat.cpp`; all are triggered specifically by a vertical level.

> **BUG-T1 — the flashlight beam test is 2D, so pointing your light down the shaft kills you.**
> `GNThreat.cpp:279-281`:
> ```cpp
> const FVector ToGrandpa = (MyLoc - PlayerLoc).GetSafeNormal2D();
> const bool bInBeam = FVector::DotProduct(Player->GetActorForwardVector().GetSafeNormal2D(), ToGrandpa) > 0.925f
>     && DistToPlayer < Player->GetFlashlightRange();
> ```
> `GetSafeNormal2D()` **zeroes Z on both operands**, so the beam test is purely horizontal. On Z4 you can look straight down the shaft; if he is on Z0 directly beneath you, the 2D test evaluates as though you were pointing at him *across* a flat floor.
> Compounding it, `FlashlightLethalRange = 900.0f` (`GNThreat.h:57`) and `DistToPlayer <= FlashlightLethalRange` goes straight to `SetState(EGNThreatState::Attack)` — **instant death** (`GNThreat.cpp:287-291`).
> **Net effect: standing on the deck above him with your flashlight on, pointed anywhere near his horizontal position, is a scripted instant kill, at 4.2 m.** This inverts the level's entire mechanic. **Must be fixed before the Tower ships.** See **§4.4**.

> **BUG-T2 — `Retreat` walks 24 m in a straight line off the tower.**
> `GNThreat.cpp:252-260`: `AIC->MoveToLocation(MyLoc + AwayFromPlayer * 2400.0f, -1.0f)`. On a deck of radius 5 m, a 24 m straight-line destination is off every deck and off the navmesh. The move fails, and Grandpa sticks in `Retreat` until `StateTimer >= RetreatDuration` (8 s) with him not actually having moved. **Must be clamped to the current deck**, or routed to the navmesh via `ProjectPointToNavigation`.

> **BUG-T3 — `Stalk`'s acceptance radius is larger than the tower is wide.**
> `GNThreat.cpp:238`: `AIC->MoveToLocation(LastKnownNoiseLocation, AttackDistance * 2.0f)` = 440 cm acceptance radius. On a 5 m-radius deck, a 4.4 m acceptance sphere covers nearly the whole walkable area — so he "arrives" at almost any noise and, combined with `TransitionCheck`'s `DistToPlayer <= AttackDistance` (220 cm) proximity kill at line 311, the tower becomes a coin flip rather than a stealth puzzle. The Tower needs a smaller acceptance radius and/or a larger `AttackDistance` *upward* with height (see **§2.7**).

### 2.4 Lighting plan — Tower

#### 2.4.1 Real UE 5.8 light types used

| Light | Class | Where | Why |
|---|---|---|---|
| Work lamp (sodium) | `APointLight` | Z0 (1), Z2 (1), Z3 (2), Z4 (2), Z6 lamp room (1) | GDD §6: only colours are sodium orange and kiosk red. Point lights + MegaLights is exactly the configuration MegaLights is designed for. |
| Caged inspection lamp (flicker) | `APointLight` + `UMaterialFunction`/Sequencer flicker on Intensity | Z2, Z3 | A flickering light is more frightening than a static one and costs nothing. Drive the flicker from a Sequencer track or a Blueprint timer, **not** per-frame random. |
| Grated deck lamp | `ASpotLight` aimed **down through** the grating, high shadow bias | Z5 | The light must arrive as **stripes through holes**, which requires a spot, a real-hole grating, and no light leak. |
| Rain specular | `ASpotLight` / the player's own `Flashlight` | Z6 | GDD §4: *"Дождь — серебро Nanite-капель в свете фонаря."* |
| Sky | `ASkyAtmosphere` + `ASkyLight` | Z6, Z7 | Night, moonless (GDD §6: *"Ночь без луны"*). The Tower's base is enclosed so sky contributes almost nothing below Z4 — which is correct and is what makes the base feel underground. |
| Fog | `AExponentialHeightFog` | whole level | GDD §6 / Megascans §6: dense, for phases 1-3. In a 24 m shaft, height fog must be scaled so it does not erase the deck-to-deck sight lines in §2.3.3. |

#### 2.4.2 Cvars — **verified against the real UE 5.8 install, with a correction**

⚠ **The task brief directed verification against `Engine/Config/BaseEngine.ini`. I did that first and it is the wrong file.** I searched the entire `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Config\` tree and **none** of `r.Lumen.HardwareRayTracing`, `r.Lumen.ScreenTracingSource`, `r.Shadow.Virtual.Enable` or `r.MegaLights.EnableForProject` appears in **any** `.ini` there. `BaseEngine.ini`'s `[/Script/Engine.RendererSettings]` block (line 1848) contains only calibration material paths.

**Reason:** in UE5 these are not ini-shipped defaults; they are `UPROPERTY(config, EditAnywhere, ...)` members of `URendererSettings` whose cvar names live in `meta = (ConsoleVariable = "...")`. **The authoritative source is the header.** Verified there:

| CVar | Verified in `Engine\Source\Runtime\Engine\Classes\Engine\RendererSettings.h` | Project value (`Config\DefaultEngine.ini`) |
|---|---|---|
| `r.Lumen.HardwareRayTracing` | **line 619** (`uint32 bUseHardwareRayTracingForLumen : 1;` at 621) | `89` = `True`; `242` = `1` |
| `r.Lumen.HardwareRayTracing.LightingMode` | **line 625** | `90` = `0` (SurfaceCache hit lighting) |
| `r.Lumen.ScreenTracingSource` | **line 641** | `93` = `1` |
| `r.Shadow.Virtual.Enable` | **line 666** | `98` = `1` |
| `r.MegaLights.EnableForProject` | **line 651** | `95` = `True` |
| `r.RayTracing.Shadows` | **line 661** | `97` = `True` |
| `r.GenerateMeshDistanceFields` | **line 701** | `103` = `True` |
| `r.Nanite.ProjectEnabled` | **line 715** | `105` = `True` |
| `r.VirtualTextures` | **line 414** | `57` = `True` |
| `r.VirtualTexturedLightmaps` | **line 421** | `58` = `True` |
| `r.Nanite.Foliage` | **line 1550** | `225` = `True` |
| `r.Substrate` | **line 1258** (`bEnableSubstrate : 1` at 1261) | `190` = `True` |
| `r.Substrate.ProjectGBufferFormat` | **line 1267** | `191` = `1` (Adaptive GBuffer) |
| `r.Substrate.ProjectClosuresPerPixel` | **line 1277** | `192` = `4` |
| `r.Substrate.BytesPerPixel` | **line 1300** | `194` = `80` |
| `r.Substrate.EnableLayerSupport` | **line 1340** | `198` = **`False`** ⚠ |
| `r.VolumetricFog` | line 1087 | not set in project |

**Three findings that matter for this build:**

1. **`r.Substrate.EnableLayerSupport=False`** (`DefaultEngine.ini:198`, verified header 1340). The wet/dry state matrix (Megascans §6) therefore **cannot** use a `SubstrateLayerBlend` node. It must be **scalar parameters on a single Substrate graph** — a `Wetness` lerp on BaseColour/Roughness/Normal. This is the Tower's entire material strategy and it is non-negotiable.
2. **`r.MegaLights.EnableForProject=True` (ini:95) is verified real** — the header at line 651 carries the cvar. Its `ToolTip` states, verbatim: *"MegaLights requires Hardware Ray Tracing, and does not support Directional Lights."* **The Tower is unaffected** (it uses only point/spot lights — MegaLights' ideal case). **`L_HomeDawn`'s dawn sun IS affected — see §3.4.2.**
3. **Do not copy the known-inert-cvar trap.** `gc.AssetClustreringEnabled` was a misspelling that silently created a dummy variable. `Config/DefaultEngine.ini:306-307` now reads the **correct** `gc.AssetClusteringEnabled=True` / `gc.ActorClusteringEnabled=True`. Any cvar added for this build must be confirmed by a boot-log `Set CVar` line, **not** by a `deferred - dummy variable created` line. Same rule as `r.NGX.DLSS.*` (`ini:237-239`), which `AGENTS.md` §2.6 documents as inert.

#### 2.4.3 Light propagation up the shaft — the money shot

This is the level's signature image and it is free, because Lumen HW RT is already on (ini:89, live value `1` per `rt_evidence.md:82`).

- **Z0's sodium lamp is the only light source for the lower half of the tower.** With `r.Lumen.HardwareRayTracing=1` and VSM on, its bounce up a metal-clad shaft produces exactly the sodium-on-steel read GDD §6 asks for. **Do not add fill lights.** The temptation will be strong and it will kill the level.
- **The decks occlude each other, and that is the point.** Each 4.2 m deck cuts the shaft. Z0's light reaches Z1 and dies; Z2 has its own lamp; Z4's opposed lamps backlight the grating and die at the deck. The vertical progression is therefore a **sequence of six small lit rooms**, not one lit tube. This is what makes the climb read as a climb.
- **Grating is the exception** — light *does* pass through the holes, which is why the Z4/Z5 striped-deck-lamp shot is possible. It requires the grating to be real thin-solid geometry with real holes (Megascans §8.1). If grating is faked, this entire effect dies and the level loses its best image.

#### 2.4.4 Light count budget (MegaLights)

7 lamps, 1 spot, 1 sky, 1 skylight. With `r.MegaLights.EnableForProject=True` and HW RT on, that is trivially inside MegaLights' budget. **Unmeasured** — see **§7**.

### 2.5 Audio plan — Tower

#### 2.5.1 The 7 FLAC sources, classified

Verified on disk at `E:\GNight\Audio\Raw\` — **exactly 7 FLAC files exist**:

| # | File | Bytes | What it is | Tower use |
|---|---|---|---|---|
| 1 | `PuddleSplash_60s.flac` | 11,341,284 | 60 s water/splash | **Yes — Z0 + Z5.** Loopable drip/pool bed. The only water-in-motion asset available. |
| 2 | `RainOnBlinds_16min.flac` | 279,259,091 | 16 min rain on a hard surface | **Yes — Z6 lamp room + Z7.** 16 min covers the whole phase without a loop point. Rain hitting the lantern glass is the level's top-of-tower signature. |
| 3 | `RainStorm_Night_Poland.flac` | 30,530,216 | night rain storm bed | **Yes — exterior reference bed**, low-passed heavily for everything below Z4 (it is far away, under a roof). |
| 4 | `Sangam … 01 Inclement (Intro).flac` | 8,928,044 | music | **No** — music, not ambience. CHASE_2 candidate. |
| 5 | `Sangam … 02 Broken Town.flac` | 24,472,109 | music | **No** — music. |
| 6 | `Sangam … 05 Motorway Mist.flac` | 20,143,169 | music | **No** — music. |
| 7 | `Sangam … 06 Signals Over Town.flac` | 12,513,296 | music | **No** — music. |

⚠ **Audio gap, and it is a real one:** **none of the 7 sources is a metal-interior or a wet-metal bed.** Sources 1-3 are water/rain; 4-7 are music. GDD §5 calls for convolution reverb impulses named *"парк под ливнем"* and *"железный цех"* — **the "железный цех" (iron shop) impulse does not exist on disk.** The Tower is the level that needs it most. Logged in **§7**; mitigation in **§2.5.3**.

#### 2.5.2 Reverb zones — the shaft is an instrument

The `Resonance Audio` reverb plugin is already configured (`SpatializationPlugin=Resonance Audio`, `ReverbPlugin=Resonance Audio`, per `audio_execution_plan.md:22`, and `bEnableAudioOcclusion=True` at `DefaultEngine.ini:250`). GDD §5 mandates continuous rain through a convolution reverb chain. **Resonance reverb is distance/room based, not a sample convolution bus** — so the GDD's "Convolution Reverb impulse" requirement is only partly satisfied by the current plugin choice. Flagged in **§7**; do not silently swap the plugin, that is an audio-todo (#11) decision.

`ReverbVolume` layout — **7 volumes, RT60 `[PROPOSED]`**:

| Volume | Covers | RT60 `[PROPOSED]` | Rationale |
|---|---|---|---|
| `RV_Tower_Base` | Z0 | **2.2 s** | Concrete hall, hard floor, one hard reflective wall. Matches the audio plan's existing "kiosk interior 2.2 s" (`audio_execution_plan.md:95`). |
| `RV_Tower_Shaft` | Z1-Z4, the open column | **3.5 s** | The shaft is a tube — matches the audio plan's "utility structure 3.5 s" starting point. This is the level's signature. |
| `RV_Tower_Tank` | Z5 | **4.5 s** ⚠ **longest in the game** | Enclosed steel cylinder, worst-case flutter. It should feel wrong. |
| `RV_Tower_Roof` | Z6 | **0.8 s** | Open sky, no walls — the audio plan's "open field 0.8 s". **The contrast with the tank is the point: you go from 4.5 s to 0.8 s in one hatch.** |
| `RV_Tower_Window` | Z7 | **0.6 s** | Half-outdoors on a bridge. |
| `RV_Tower_Grating` | grating strips | **1.1 s** | Diffuse (holes everywhere kill the flutter). Deliberately *shorter* than the shaft, which is counter-intuitive and correct. |
| `RV_Tower_Under` | under-deck void, Z2-Z5 exterior | **2.0 s** | Open grating on both faces. |

**Per Megascans §6 and the audio plan: the bed (rain) and VO stay dry; only `SC_Footstep` and `SC_Whisper` send into the reverb volumes.** VO is 2D (`bIsUISound=true`, `bAllowSpatialization=false`, verified from `GNVoiceSubsystem.cpp`) and must not be routed through a reverb zone — that's an existing, correct behaviour and must not be changed.

#### 2.5.3 Mitigating the missing "iron shop" impulse

Until a metal-interior impulse exists, the Tower's metal character must come from:
1. **The distance-mapped rain bed** — low-pass + reverb-zone EQ per zone, so the rain above you is a filtered roar, not a hiss.
2. **`PuddleSplash_60s` pitched down and reverb-zone'd** into `RV_Tower_Shaft` and `RV_Tower_Tank` — a 60 s splash is a serviceable metallic-drip source when it is 12 semitones down and sent hard into a 3.5-4.5 s room. `[PROPOSED]`, and it is a stopgap, not a substitute.
3. **Grandpa's footsteps on grating as a distinct footstep surface.** This is required regardless of reverb: see **§2.7.3**.

### 2.6 VRAM budget — Tower

Ceiling quoted by the Megascans file §7 from the real boot log: `LogRHI: Texture pool is 4566 MB (70% of 6524 MB)`, on a card reporting `8017 MB` of dedicated video memory. **Tower allocation: 600 MB** (Megascans §7). The per-level split is an **allocation of one global pool**, not four separate pools (Megascans §7 notes; UNVERIFIED whether the run is seamless or separate map loads — see **§7**).

`[PROPOSED]` breakdown, arithmetic shown, using Megascans §10.2's verified rule (2K BC7 map + mips ≈ 5.6 MB; 1K ≈ 1.4 MB):

| Class | Count | Res | Per-set | Subtotal |
|---|---|---|---|---|
| Tiling metal families (grating, corrugated, rusted sheet/plate/panel, iron beam, trenches beam, duckboard, cover, stand) | ~40 variants | **1K** | 5 maps × 1.4 MB = 7 MB | **~280 MB** |
| Hero materials (rust-streak overlay, biofilm, standing water, grating, the window glass, the caged lamp housing) | 6 | **2K** | 5 × 5.6 = 28 MB | **~168 MB** |
| Background / far cladding | ~20 | **512** | ~0.4 MB | **~8 MB** |
| Foliage VT (Dead Pine, Dead Shrubs, Moss — near-zero by design) | 3 | **1K** | — | **~24 MB** |
| Niagara rain + splash + common materials | — | — | — | **~20 MB** |
| Decals, common atlases, UI, streamed headroom | — | — | — | **~100 MB** |
| **TOTAL (Tower)** | | | | **~600 MB** ✓ under the 600 MB ceiling |

**Enforcement, non-negotiable:** the Tower is the *cheapest* level in VRAM precisely because it is **almost entirely tiling metal with a low material count** (Megascans §7's stated reason). Every asset imported at Megascans' default 8K will destroy this budget. On import: tiling 1K, hero 2K, background 512. **Never disable mip generation** (Megascans §10.2) — with VSM and Lumen HW RT, no-mip is exactly the shimmer that the grating rule (§2.3.2) is trying to avoid, and the flashlight is the game's core light.

**These numbers are `[PROPOSED]` estimates, not measurements.** First real number must be `stat streaming` + `stat RHI` in PIE. See **§7**.

### 2.7 Gameplay constants — Tower

#### 2.7.1 Night clock

`RealSecondsPerGameHour = 60.0f` (`GrandpaNightGameMode.h:33`) → a 6-real-minute night (`CurrentGameHour` reaches `6.0f` at `.cpp:55`).

**Tower recommendation: `45.0f` → a 4.5-real-minute night. `[PROPOSED]`.**

Reasoning: the Tower is a **climb**, not a hold. `L_ParkNight` and `L_HomeDawn` are sit-and-survive and can carry a 6-8 minute clock because the loop is stationary. A 21 m ascent through 7 zones at FNAF's deliberate pace is roughly 4-5 minutes of *designed* content; a 6-minute clock would have 1-1.5 minutes of slack, which in a horror game is either dead air or a sprint, and GDD §7's "рекурсивная полировка" forbids dead air. **Do not shorten it below 4.0 minutes** — the stealth loops in Z3 and Z4 need at least one full Wander→Stalk→Charge→give-up cycle (`GNThreat.cpp:319-361`: Wander drifts at 16 s, Stalk commits at ~3 s of silence, Charge lasts 12 s) and that cycle is ~20 s of real time.

#### 2.7.2 Proximity tiers

⚠ **This is where `Close 1200 / Near 3600` (cm) actively breaks the level.** `GrandpaNightGameMode.h:81,84`. The values are 12 m and 36 m, which are tuned for an outdoor park. On a Tower deck of radius 5 m:

- Player on Z4, Grandpa on Z0 directly below: vertical separation 16.8 m, plus lateral ≈ **17 m = 1700 cm**.
- That is already inside **`Near` (3600)** and near the **`Close` (1200)** boundary — for a man **four decks away**.
- Worse: `GetSafeNormal2D()` (BUG-T1) and the `DistToPlayer` at line 274 is a **3D** distance, so the *proximity kill* is height-honest but the *audio tiers* are not, and the flashlight test is not either. The three systems disagree about what "close" means on a vertical level.

**Recommendation: `CloseProximityDistance = 900.0f`, `NearProximityDistance = 2700.0f`. `[PROPOSED]`.**

Reasoning: on a 5 m deck, 1200 cm means *you are always in `Close`*, so the tier stops carrying information and the audio mix loses its only distance cue. At 900/2700, `Close` means "on this deck or the one below" and `Near` means "anywhere in the tower" — which is exactly the mental model the level wants.

⚠ **But the tiers cannot carry the vertical signal, and must not be asked to.** Per GDD §9, *"его шаги отзываются в железных настилах"* — the player reads the **floor**, not the room. So:

#### 2.7.3 The vertical-audio rule (a required audio design decision)

- **Grandpa's footstep must be a per-surface sound** with **at least 3 variants** (grating / duckboard / concrete). Below the player = grating. This is the level's primary information channel.
- **A distinct `MetalRattle` layer** plays *through* the deck at a volume driven by **vertical distance**, not by the proximity tiers. Drive it from a `ReverbVolume`-aware Blueprint in the level, or a simple `GetPlayerPawn → GetActorLocation().Z` delta. Do not reuse `EGNProximity` for it — the enum (`GNGameTypes.h:28-33`) has exactly 3 values and is the wrong shape.
- **The rain masking is inverted from the park.** In the park, rain hides the player (GDD §2.2). In the Tower, rain on the roof is so loud it hides the player *and* hides Grandpa — the tower is the one level where hearing is genuinely compromised both ways. That is a legitimate, and better, horror mechanic, but it must be **authored**, not accidental: the `RainStorm` bed at Z0 must be present and loud enough to mask the deck.

#### 2.7.4 Stamina / chase parameters (CHASE_2)

⚠ **Stamina does not exist in the C++ codebase.** I grepped all 13 source files for `Stamina|Breath|Sprint|Chase`: the only hits are the string `"Near — wet breathing"` in `GNGameTypes.h:31` and a comment at `GNCharacter.cpp:42` — *"Soft kid walk speed. Sprint is not part of this game's vocabulary."*

**GDD §2 and §12 both require sprint + breath-hold + stamina.** §2.2: *"Бег (Shift) — на 120 м, почти самоубийство."* §12 CHASE_1: *"стамина-спринт (Shift только в chase)."* So the correct reading is that sprint was **deliberately excluded from the base loop and scoped to the chases only** — the comment at `GNCharacter.cpp:42` is the author remembering the base loop, not a refusal. **CHASE_2 therefore has no C++ backing and requires new work.** See **§4.5**.

`[PROPOSED]` CHASE_2 budget — a 21 m tower with 6 ladder transitions is roughly 45-70 s of continuous climbing:

| Parameter | Value | Reasoning |
|---|---|---|
| Stamina, sprint | **6.0 s** | GDD §12: Shift is a chase-only resource. 6 s ≈ 17 m of sprint at `MaxWalkSpeed` sprint speed; the longest clear sprint in the Tower is one deck ring (~30 m), so stamina is the binding constraint, not distance. |
| Stamina, ladder climb | **3.0 s** before forced hang | 3.0 s ≈ 4.5 m of climb at 1.5 m/s — i.e. **one ladder**. You can clear exactly one deck per breath. This is the number that makes CHASE_2 a climb rather than a sprint. |
| Stamina recovery | **12.0 s** standing still | 2× the sprint pool, so a mistake costs more than a correct move. GDD §12: *"Провал погони если Дед потерял (дистанция + время)"* — recovery time is the clock. |
| Breath-hold (GDD §2.4) | **5.0 s** max, 8.0 s full recovery | §2.4 ties breath to hiding: *"в укрытии… если тот в 3 м — зажми «задержать дыхание»"*. Keep the 3 m hold distance; the Tower's only hiding spot is `Z5` the tank interior. |
| **Fall lethality** | **any drop > 1.5 m = death** | GDD §12 is explicit: *"падение = смерть."* **No fall-damage curve.** A 1.5 m tolerance lets a player survive a stair misstep without softening a real fall to anything survivable. |
| Chase break | **lose line-of-sight ≥ 4.0 s AND ≥ 15 m vertical** | GDD §12 requires distance + time. On a tower, the vertical term is the discriminator: ducking one deck down is enough, ducking two is not. |

**Jump/fall risk and navmesh:** with a 1.5 m fall kill, every grating gap is a commitment. GDD §12 has Ignat *"прыгает по настилам"* — jumping across decking. Spec the gaps at **≤ 2.2 m** so a jump is a real but not desperate act, and make **one** gap per route exceed standing jump range so the player must find a ladder.

### 2.8 NavMesh spec — Tower

| Parameter | Value `[PROPOSED]` | Reasoning |
|---|---|---|
| `NavMeshBoundsVolume` | **One volume**, a tall box covering the full stack. Centre `(0, 0, 1050)`, extent `(1100, 1100, 2400)` cm → covers `z = -13.5 m … +34.5 m` and a `22 × 22 m` footprint. | **One volume, not seven.** A single volume is essential: the navmesh must be continuous across the stairs, and per-deck volumes leave seams exactly where a stealth AI would pop. The vertical extent must cover **all** decks plus the kill-Z margin below Z0. |
| `RecastNavMesh-Default` | Default agent. **Do not add a second agent.** | Grandpa is 44/96 (`GNThreat.cpp:20`). See below. |
| Agent radius | **35 cm** | Ignat is 11 (`GDD.md:51`). UE's default is 40. A 40 cm radius on 5 m decks costs 11% of the walkable ring to wall-clearance, and the deck edges are inset 45 cm (§2.3.2) — the two insets compound and can close a gap entirely. **35 cm it is.** |
| Agent height | **120 cm** | Ignat is a child; 120 cm lets him pass under the 1.2 m deck-to-deck service gaps that the catwalk kit implies. Grandpa's 192 cm capsule will *not* fit through them — which is a **free, verified, architecture-enforced** expression of "he cannot follow you up there." |
| Agent max slope | **44°** | Comfortable stair flight. Anything steeper is not a walkable surface, which is what you want for the ladder volumes (marked `NavArea_Null`) and the tank's outer cone. |
| Agent max step height | **35 cm** | Clears grating frames, kick-plates and the duckboard's edge. Above 45 cm Recast starts generating ledges the player can walk up but that read as "climbable" — wrong signal in this level. |
| Deck edge inset | **45 cm** navmesh inset from every physical deck edge | §2.3.2. `bCanWalkOffLedges=false` is on **Grandpa only** (`GNThreat.cpp:34`); the player has no such guard, so the navmesh is the safety rail. |
| Ladder volumes | `NavArea_Null` | Not walkable. See §2.3.2. |
| Required actors | `BP_Threat_C_0` on Z0, one `TargetPoint` per deck for checkpointing | `BP_Threat_C_0` is confirmed present in `L_ParkNight` (`.actors_raw.txt`). |

**One-agent decision:** adding a second Recast agent for Grandpa (44/96) would let him use 35 cm gaps. **Do not.** That would give him a vertical route and destroy the level. One agent, Ignat's dimensions, and Grandpa's larger capsule becomes the mechanism. *This is the single cheapest design decision in the Tower.*

### 2.9 Sequencer — Tower

`L_TowerNight` hosts the **back half of CS_MIDPOINT** and the **first half of CHASE_2**.

| Beat | GDD source | In `L_TowerNight` | Notes |
|---|---|---|---|
| `CS_MIDPOINT.0` — "рассветный проблеск в цехе" | `GDD.md:121` | **No** — that is inside the shop, i.e. after Z7. | The Tower ends *entering* the window. |
| `CHASE_2.trigger` | `GDD.md:127` | **Yes — fires on reaching Z3.** Z3 is the crossroads (§2.2), which is exactly where the two-route decision makes a committed run necessary. | Fires only if the player has *not* already used the duckboard (quiet) route; a quiet route should defer the chase to Z4. `[PROPOSED]` |
| `CHASE_2.0` — he enters the shaft below | `GDD.md:127` | Yes | First time the player sees him **from above** — the mirror of the entire stealth phase. |
| `CHASE_2.1` — ladder climb, beat-for-beat with the player's | | Yes | 6 ladder beats, one per deck. |
| `CHASE_2.2` — jump-across-decking | | Yes | The 2.2 m gaps. |
| `CHASE_2.3` — fall / death | `"падение = смерть"` | Yes | |
| `CHASE_2.end` — he loses distance + time (§12) | | Yes | 4.0 s + 15 m vertical (§2.7.4). |
| `SEQ_Window_Reveal` | `GDD.md:112` + Megascans §4.2 | Yes — **first seen at Z3, revealed at Z7** | A 1-shot emissive bloom on the window at Z3 with a 40 s hold. The goal must be visible from two decks down. |

---

## 3. `L_HomeDawn` — «ДОМ» (Phase 4, grandmother's flat, the dawn finale)

### 3.1 GDD fidelity

**Verbatim, GDD §10 (`GDD.md:114-116`):**

> Возвращение домой через двор-колодец. Зеркальный геймплей Фазы 1: дом защищает Игната знакомыми звуками, но Дед входит через подъезд — держи дверь: подслушивание (ухо к двери), глазок (фонарик = смотреть в глазок, но Дед видит свет!). Финал: 6:00, Дед снимает кепку у подъезда (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.

> **§10 is three sentences: the return, the door, the hat.**

**And GDD §11 CS_FINALE (`GDD.md:122`):**

> **CS_FINALE (~90с)**: дождь стихает → Дед у подъезда снимает кепку → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.

**And GDD §1, the story payoff (`GDD.md:27,29`):**

> Дед останавливается на пороге, снимает кепку, и на секунду это снова просто старик, который шёл проверять карусели. Он уходит в дождь.
> …Ужас не от злого существа, а от места, которое любило человека и не заметило, что он умер.

#### The four GDD-mandated beats, extracted

1. **Arrival is via the courtyard and the well** (*"через двор-колодец"*). The well is a named level beat, and Megascans §5.2 rates a built well **Must**.
2. **The level mirrors Phase 1** (*"Зеркальный геймплей Фазы 1"*). Phase 1 = cross the open park from the bus stop to the entrance door. So Phase 4 = cross the *enclosed* courtyard from the well to the same kind of door. **This is the level's organising principle** (§3.3).
3. **The house protects with familiar sounds, but he comes in through the entrance, and you hold the door** — two verbs, two surfaces: **ear to the door** (*"ухо к двери"*, listen mechanic) and **peephole** (*"глазок"*, the flashlight dilemma inverted).
4. **The finale is not a kill. It is a hat.** *"Дед снимает кепку … на секунду это снова просто старик … уходит в дождь."* 6:00, hat off, he walks into the rain, credits. **The antagonist loses interest. That is the win condition.**

#### ⚠ A contradiction inside the GDD that must be resolved before this level is buildable

GDD §8 (`GDD.md:105`) is the **final** Grandpa design and it **removes the cap**: *"Дед больше не «человер в ватнике». Теперь он эндоскелет в капюшоне … чёрный плащ-капюшон (оставшийся от ватника — единственная «одежда»)."* The cap is gone. There is no cap. The only garment is a black hooded cloak.

But GDD §10 and GDD §11 **both** build the climax on the cap: *"Дед снимает кепку"*, *"Дед у подъезда снимает кепку"*. **The finale of the entire game is the removal of an object the final character design deleted.**

**This is an LO decision, not an agent's. I am flagging it, not resolving it.** Three resolutions, with a recommendation:

| Option | Beat becomes | Cost | Note |
|---|---|---|---|
| **A — the hood falls back** (recommended) | He pushes the hood back off the skull-frame, and for one second the endoskeleton is just an old man's face on a metal frame. | Animation on the existing hood mesh; no new asset. | Preserves §8 exactly. Preserves the emotional beat — the *face* is what makes him "просто старик", and the face is the part §8 is emphatic about. Reads as a reveal, not a costume change. |
| **B — a flat cap is reinstated as a prop** | He lifts the cap out from under the hood, holds it, lowers it. | Needs a new prop asset; contradicts §8's "единственная одежда". | GDD-literal, but reverses a signed-off design. |
| **C — a period cap is already at the entrance**, on a hook by the door, from the grandfather who died | He takes *her grandfather's* cap off the hook and leaves it. | New prop; small narrative load. | Literally unifies "снимает кепку" with §8, but adds lore the GDD does not state. |

**Recommendation: A, with B's cap as an optional prop inside the hood.** It is the only option that requires no new asset and no contradiction with §8. **Until LO rules, the finale's blocking moment is a TBD**, and the build order (**§5**, Phase 6) gates Sequencer authoring on this ruling. Logged in **§7**.

#### Everything else in §10 is `[INFERRED]`

Room count, room adjacency, door position, window position, dawn keyframes, reverb values, the peephole interaction range — none of it is in the GDD. Each is marked below.

### 3.2 Home zone / room table

All sizes **`[PROPOSED]`**. Megascans refs by name, cited to `Research/megascans_asset_list.md` §5.2/§5.3.

| Zone | Purpose (gameplay) | Size (m²) `[PROPOSED]` | Key props / set-dressing | Lighting intent | Megascans refs (§5.2/§5.3) | Threat relevance | Notes |
|---|---|---|---|---|---|---|---|
| **H0 — Courtyard & the well** | The approach and the mirror of the park. Establishes "home" as safe before the door betrays it. | 14 × 11 = **154 m²** | The **well** (built, Must), `Concrete Brick` / `Black Brick` walls, `Rusty Metal Sheet` shed roof, `Military Trenches Wall Metal Corrugated 0x` fence, `Megaplants: European Hornbeam`, `Megaplants: Black Alder`, `Dead Shrubs`, `Dry leaves (courtyard)`, `Soil Mud` at the well head, a `Rusty Metal Can` bin | **Dawn key 0 — still night.** One dead sodium lamp over the entrance (sodium orange, GDD §6) and nothing else. | `Concrete Brick`, `Black Brick`, `Rusty Metal Sheet`, `Military Trenches Wall Metal Corrugated 0x`, `Dry leaves (courtyard)` *(authored/VT, §11)*, `Soil Mud`, `Mossy Rocks`, `Ivy on courtyard wall` *(authored)*, `Cement Rubble` | **None yet** — Grandpa is at the entrance, not in the yard. This calm is the setup. | Megascans §5.3: `Soil Mud` at the well is *"the last of the rain"* — the dry/wet boundary is literally a gameplay marker here. §3.4.2. |
| **H1 — Entrance vestibule & landing** | **The level's main object.** Hold this door. Ear-to-door, then the peephole. | 3.2 × 2.6 = **~8.3 m²**, stairwell shaft rising 9 m to H2 | **The door** (`Steel, door, mortice lock, worn` — Must), **the peephole** (`Steel, peephole optic` — Must), `Painted Wooden Planks` frame/skirting, `Leather` letterbox + satchel on a hook, `Leather Wooden Chest`, work-order papers on a shelf, `Cardboard / paper (work orders 1979–1991)`, `Rusty Metal Utility Cover` on the yard drain, coat on a hook | **The most lit room in the level, and deliberately so** — a stairwell bulb, always on, sodium. It is the warm heart of a cold night. It must be the room you want to stay in. | `Steel (door, mortice lock, worn)`, `Steel (peephole optic)`, `Painted Wooden Planks`, `Leather`, `Leather Wooden Chest`, `Cardboard / paper (work orders 1979–1991)`, `Industrial Concrete Floor` (re-surfaced as precast) | **Maximum — the only room he enters.** | GDD §1's work-order wall (*"рабочие накладные 1979–1991"*) lands on this shelf. It is the story-prop and it is one click from the finale. |
| **H2 — Corridor / hallway** | The spine. Connects the flat. Where the "familiar sounds" live. | 1.8 × 7.0 = **~12.6 m²** | `Wooden Interior Wall` panelling, `Wall Molding` architrave, `Old Wallpaper`, a `Steel (cast-iron radiator)` under the window, `Painted Wooden Planks` skirting | A single window at the far end = the dawn light's first advance guard. Rises through the level's keyframes. | `Wooden Interior Wall` (5.0★ — best-rated interior surface in the list), `Wall Molding`, `Old Wallpaper`, `Steel (cast-iron radiator)`, `Painted Wooden Planks` | Indirect — he is audible, not visible. **This corridor is where the "house protects you" claim is either true or false.** | Megascans §5.4 forbids a tidy flat: *"a coat on a hook, a teacup with a ring in it. Perfect is wrong."* |
| **H3 — Kitchen** | Domestic texture, and the first room that feels *lived in*. | 3.2 × 3.0 = **~9.6 m²** | `Wooden Planks` / `Old Planks` units + table, `Enamel` pots/basins/mugs (chipped rims), `Plastic (patinated Tupperware-era)`, `Ceramic tile` splashback, `Linoleum (worn, patterned)` floor, `Decorative Wall Paint` upper walls, `Mould / damp patch` behind the unit | A window over the sink — the **strongest dawn source in the level** (east-facing `[PROPOSED]`). | `Wooden Planks`, `Old Planks`, `Enamel`, `Plastic (patinated Tupperware-era)`, `Ceramic tile`, `Linoleum (worn, patterned)`, `Decorative Wall Paint`, `Mould / damp patch` | Low. The door is elsewhere. | ⚠ **Linoleum is the last true hole in the Megascans "Must" column** (§11 item 6) — no verified free hit. Resolve via ambientCG **Tiles** (CC0, verified live) or author a 1K tile. It is a flat pattern, so it is cheap. |
| **H4 — Main room (гостиная)** | The emotional centre. The most sunlit room. Where the level spends its dawn. | 5.4 × 4.6 = **~24.8 m²** | `Old Wallpaper` / `Old Decorative Wallpaper` / `Framed Wallpaper` (the 3.7★ "old" pair is the right one), `Wooden Planks` floor, `Vintage Floral Wallpaper` accent wall, `Fabric (worn upholstery)` sofa/armchairs, `Fabric (heavy cotton curtains)` on **every** window, `Cut flowers (dried, in a vase)`, `Beech Fern`, a `Geranium / pelargonium (potted)` on the sill, `Wall Molding` cornice | **The dawn payoff room.** Two windows, low sun, warm bounce, the curtains diffusing it. *"warm bounce from the window"* — Megascans §6's own words for the interior family. | `Old Wallpaper` / `Old Decorative Wallpaper` / `Framed Wallpaper` (Quixel, 3.7★/5.0★), `Vintage Floral Wallpaper`, `Wooden Planks`, `Fabric (worn upholstery)`, `Fabric (heavy cotton curtains)`, `Cut flowers (dried, in a vase)`, `Beech Fern`, `Geraniums` / `Vaso Gerani` | Low, rising at the finale — **this is the room the finale camera looks across.** | ⚠ Fabric is 2-sided: **Nanite OFF**, legacy path (Megascans §8.1). Silhouette mesh as solidified geometry, cloth detail in the Substrate normal. |
| **H5 — Grandmother's bedroom** | Domesticity as evidence. *This is her flat and she is not in it.* | 3.8 × 3.4 = **~12.9 m²** | `Wooden Planks` floor, `Old Wallpaper`, bed, `Leather Wooden Chest` under-bed, a `Framed Wallpaper` accent, `Cardboard / paper` on the dresser, a second `Geranium` on the sill | One window, softer than H4. | `Wooden Planks`, `Old Wallpaper`, `Leather Wooden Chest`, `Cardboard / paper (work orders 1979–1991)`, `Old Planks` | None. | Her absence is the level's quietest idea. Do not fill the room with her things — a few, worn, is the point. |
| **H6 — Ignat's window (finale vantage)** | **The final position of the game.** The camera looks out at the courtyard, the well, the entrance. | 2.4 × 1.6 = **~3.8 m²** (alcove) | `Painted Wooden Planks` window frame, `Glass (window, double-glazed, condensation)` — **the dawn light source**, `Fabric (heavy cotton curtains)` drawn back, `Steel (cast-iron radiator)` | **The brightest point in the level at key 5.** The sun hits the sill. | `Glass (window, double-glazed, condensation)` *(authored, Must — §5.2)*, `Painted Wooden Planks`, `Fabric (heavy cotton curtains)`, `Steel (cast-iron radiator)` | **He is directly below and outside.** | GDD §11: *"Игнат в окне."* This is the level's narrative closure — the player watches from inside the home they were defending. |
| **H7 — Bathroom** | Optional. The only tiled, echoey small room — a reverb counterpoint. | 1.8 × 1.6 = **~2.9 m²** | `Ceramic tile (white, grouted)` floor + splashback, enamel basin, `Rusty Metal Can` | One small frosted window. | `Ceramic tile (white, grouted)`, `Enamel` | None. | Megascans §5.3: `Mould / damp patch` is "1979 Soviet flat reality" — behind the wardrobe, not here. |

**Circulation — and why it is a closed loop `[INFERED]`:**

`H0 courtyard → H1 vestibule/stair → H2 corridor → {H3 kitchen | H5 bedroom} → H4 main room → H6 window`

The window in **H6** overlooks **H0**, which is the courtyard you entered through. **The loop closes with Grandpa still standing in it.** That is the level's whole thesis rendered as floor plan: GDD §1's *"улица помнит … и улица продолжает его водить"* — the street repeats the habit. The player starts the level in the courtyard and ends it above the courtyard, watching the routine complete itself. **This is the strongest structural idea available to the level and it costs nothing.**

### 3.3 Interior flow — the mirrored loop

| Phase 1 (`L_ParkNight`) | Phase 4 (`L_HomeDawn`) — the mirror |
|---|---|
| Open, exposed park. Cover is scarce and obvious (bushes, gazebo, toilet, carousel). | Enclosed courtyard. Cover is the *architecture* (walls, the well, the shed). |
| Cross it to reach a door. | Cross it to reach a door — **the same verb, inverted stakes.** |
| Rain hides your footsteps (GDD §2.2). | **Dry.** Your footsteps are fully exposed. Megascans §5.4: *"Wet/dark grading. This level is dry and dawn-lit; reusing the phase-1 night grade here destroys the GDD §10 reversal."* |
| Grandpa is out there, somewhere, hunting by sound. | Grandpa is **at the door.** Not hunting. **Waiting.** One fixed point. |
| The park *feels* hostile. | The flat *feels* protective — and is not. GDD §10: *"дом защищает Игната знакомыми звуками, но Дед входит через подъезд."* |
| Objective: get to the door. | Objective: **keep the door.** Then watch from the window. |
| Ends at the door (GDD §2.5: *"Победа фазы 1: дверь подъезда"*). | Ends at the window. |

**The two verbs on the door, in order — this is the level's mechanic, verbatim from §10:**

1. **Ухо к двери — ear to the door.** The `Listen` mechanic (`GNCharacter::SetListening`, `GNCharacter.h:69`; screen darkens at the edges, per GDD §2.1) is repurposed: hold it at the door, and his breathing, the latch, his weight shifting are audible. **This is the safe information channel** and it is exactly what the house "protecting you with familiar sounds" means. `[INFERRED]` — the GDD names the beat, not the binding or the radius.
2. **Глазок — the peephole. The flashlight is the risk.** Shining your light through the peephole is the *only* way to confirm he is there, **and he sees the light.** This is GDD §2.3's core dilemma (*"фонарь = смотреть в глазок, но Дед видит свет"*) transplanted onto a fixed object instead of a handheld one. It is the best mechanic in the GDD and the spec must not soften it.

**Consequence, which is a real design constraint:** `AGNThreat::OnPlayerFlashlight` (`GNThreat.cpp:178-189`) and `TransitionCheck` (`:277-308`) evaluate the flashlight as a **cone from the player's forward vector**. That works for a handheld beam; it does **not** model a peephole, where the light source is a stationary 1 cm aperture and the player is looking *through* it. **The peephole needs its own interaction**, not the existing flashlight path. See **§4.5**.

### 3.4 Lighting plan — Home

#### 3.4.1 ⚠ The dawn palette is NOT in the GDD. This is a gap, not an omission on my part.

GDD §6 (`GDD.md:88`) is the art-direction section and it reads, in full:

> Ночь без луны. Единственные цвета: натриевые окна (оранж) и аварийка киоска (красный). Дождь — серебро Nanite-капель в свете фонаря. Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот.

Every sentence of §6 describes the **night** phases. **Nothing in it describes a dawn level.** The palette for the finale has to be derived from two other places: GDD §10's implication (the finale is warm and safe enough to be *sad* rather than *scary*), and Megascans §6's phase-4 note (*"phase 4 is dawn — which is a **low-saturation warm gradient**, not a colour scheme you get for free"*). Megascans §5.1 states it plainly: *"this is the only level where the palette inverts."*

**Adopted `[PROPOSED]` dawn palette — to be confirmed by LO against a rendered frame, not against this document:**

| Stage | Sky / sun colour | Fog | Feel |
|---|---|---|---|
| Key 0 (night, 00:00) | Deep blue-black, moonless; only the dead sodium lamp | none visible | still phase 3 |
| Key 1 (first light) | Cold desaturated grey-blue | very light ground mist | the colour drains |
| Key 2 (nautical) | Blue, low contrast, first directional light at ~-8° | none | *"still dark out"* |
| Key 3 (civil) | Pale gold at the horizon, sun at ~-2° | none | **the turn** |
| Key 4 (sunrise) | Warm gold, sun at ~+3°, long shadows down the courtyard | none | *"morning"* |
| Key 5 (credits) | Full warm, sun at ~+8°, window bloom | none | safe |

Megascans §6 is explicit and I am following it: **phase 4 has NO fog**, and *"Do not try to get dawn by re-grading a night setup."* Separate Post Process Volume, blended by Sequencer, not a night volume pushed warm.

#### 3.4.2 ⚠ A verified constraint that decides how the dawn sun is built

`r.MegaLights.EnableForProject=True` (`DefaultEngine.ini:95`) is real — verified at `RendererSettings.h:651`. Its `ToolTip`, verbatim:

> *"MegaLights uses stochastic sampling to render many shadow casting lights efficiently… When MegaLights is enabled, other direct lighting algorithms like Deferred Shading will no longer be used, and other shadowing methods like Ray Traced Shadows, Distance Field Shadows and Shadow Maps will no longer be used. **MegaLights requires Hardware Ray Tracing, and does not support Directional Lights.**"*

**So: the dawn `DirectionalLight` is not a MegaLights light, and will not be lit by MegaLights.** The correct build:

- The **sun is an `ADirectionalLight` with shadows on**, using the standard non-MegaLights path. With `r.RayTracing.Shadows=True` (ini:97) and VSM on (ini:98), it gets ray-traced shadows.
- The **7 interior/domestic lamps** (vestibule bulb, kitchen, corridor, bathroom, two in H4) run under MegaLights, which is exactly what MegaLights is for.
- ⚠ **A MegaLights project with a DirectionalLight is a mixed path.** It works, but it is not a configuration the project has proven in PIE. **This is `UNVERIFIED` and is a named acceptance test in §5 Phase 8** — it must be measured (`stat GPU`, `stat Lumen`) before the dawn is signed off. Logged in **§7**.

#### 3.4.3 The dawn keyframes — what actually gets animated

Driven by `OnGameHourPassed(int32 Hour)` (`GrandpaNightGameMode.h:65`), which currently fires at hours 1-5. `[PROPOSED]` mapping, and **the sun-angle values are inferred — the GDD gives no angles:**

| Game hour | 0 | 2 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| Sequencer key | 0 | 1 | 2 | 4 | 5 |
| Sun pitch | — | — | **-8°** | **-2°** | **+8°** |
| `L_Skylight` intensity | 0.02 | 0.05 | 0.35 | 0.8 | 1.6 |
| `L_Skylight` colour | `(0.02,0.03,0.06)` | `(0.08,0.10,0.16)` | `(0.35,0.42,0.60)` | `(0.85,0.72,0.58)` | `(1.0,0.86,0.70)` |
| Sun colour | — | — | `(0.6,0.65,0.8)` | `(1.0,0.80,0.60)` | `(1.0,0.90,0.78)` |
| `ExponentialHeightFog` | 0.02 | 0.01 | **0.0** | **0.0** | **0.0** |
| Vestibule lamp | **on** | on | on | fading | **off** |

**Note the last row.** The vestibule sodium lamp is the first level of the two the player has been inside, and it is the last to go off. **The house going dark is the moment the player realises the night is over** — and it is a light cue doing narrative work, which is the cheapest good idea available to this level.

#### 3.4.4 Where this level pays off the face design

The brief asks specifically for this, and the answer is structural, not decorative.

- **The emissive-eye chain, pixel-verified by another agent, lands in exactly one place in this game: the peephole.** GDD §8's antagonist is *"лицо с antag.png: родное лицо деда, натянутое на металлический каркас, мокрое, с белыми глазами без зрачков."* You do not need a cutscene to see it. **You shine your light through a 1 cm hole at a dark door, and two white eyes without pupils shine back — because the same light that reveals him reveals you.**
- **"Closed mouth at rest" is the entire reason the peephole moment is bearable and the jump-scare moment is not.** GDD §2.5's death is a face on a black screen. Here, the face is 15 cm from the player's eye and *silent* — a closed mouth, wet skin, white eyes. The horror is the stillness. Then the jaw opens, the *"тс-с-с"* lands, and the charge starts. **The mask's rest pose is doing the scene's load-bearing work.**
- **The finale then reuses the same face, inverted.** GDD §8: *"Контраст «знакомое лицо на НЕ-теле» — весь хоррор образа."* At 6:00, the hood comes down (§3.1, option A) and the same familiar face is on the same metal frame — and it is *sad* instead of *frightening*. **Two reads of one asset, in one level, hours apart. That is the payoff.**
- **What this level must NOT do:** show the face large, well-lit and long before the peephole. GDD §6: *"Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот."* `L_TowerNight` has no face at all (he is below, in silhouette, or unlit) — the face has been **withheld for three phases** and this is where the debt is paid. Do not spend it early.

### 3.5 Audio plan — Home

#### 3.5.1 Sources

| FLAC | Use in `L_HomeDawn` |
|---|---|
| `RainOnBlinds_16min.flac` (279 MB) | **The single most important audio asset in the level.** *"Дождь стихает"* (GDD §11) is the *first beat of CS_FINALE*. Start it loud and slowly filter it down to near-silence over the phase. **16 minutes ≈ the whole phase with no loop point** — a real production fit for a 7.5-minute level. Also: condensation on cold double-glazing is this exact recording, and the windows are the dawn's light source. |
| `RainStorm_Night_Poland.flac` (30.5 MB) | Courtyard exterior, key 0 only. Fades out by key 2. |
| `PuddleSplash_60s.flac` (11.3 MB) | **Almost none.** The yard's last wet spot is the well head (`Soil Mud`, Megascans §5.3). One isolated loop there, and only it. **The absence of puddles inside is the point** — Megascans §5.1, *"dry, warm, safe-feeling."* |
| `Sangam … 01 Inclement (Intro)` / `02 Broken Town` | Music candidates for H2 corridor and the finale. **Not ambience.** |

#### 3.5.2 Reverb zones — 7.1.4 in a domestic interior

Resonance Audio is the configured spatializer **and** reverb plugin (`audio_execution_plan.md:22,79`); `bEnableAudioOcclusion=True` (`DefaultEngine.ini:250`). The audio plan's existing `ReverbVolume` starting points are **all outdoor** (open field 0.8 s / tree line 1.2 s / kiosk interior 2.2 s / utility 3.5 s). **A Soviet flat is a different acoustic problem** — small, hard, dead, and with one long concrete shaft.

| Volume | Covers | RT60 `[PROPOSED]` | Rationale |
|---|---|---|---|
| `RV_Home_Courtyard` | H0 | **1.0 s** | Enclosed by the block but open to the sky — between the audio plan's "open field 0.8" and "tree line 1.2". |
| `RV_Home_Stairwell` | H1, rising | **2.0 s** | The one long hard shaft in the level. Slightly *less* than the tower's 3.5 s — a domestic concrete shaft is not a steel tube. |
| `RV_Home_Corridor` | H2 | **0.45 s** | Narrow, soft-ish (wallpaper + panelling). Nearly dead. |
| `RV_Home_Kitchen` | H3 | **0.50 s** | Small + hard lino/tile. |
| `RV_Home_MainRoom` | H4 | **0.60 s** | The most furniture, the softest surfaces (upholstery, curtains, wallpaper). **And the biggest room.** |
| `RV_Home_Bedroom` | H5 | **0.40 s** | Smallest soft room. |
| `RV_Home_Bathroom` | H7 | **0.90 s** | Tile. The one bright small room — the only true "dead" acoustic in the flat. |
| `RV_Home_Window` | H6 | **0.35 s** | Glass + curtain = the flattest, quietest spot in the game. |

**The mechanic these numbers serve.** GDD §10 says the house protects Ignat *"знакомыми звуками"* — with familiar sounds. A tight, dead, well-known acoustic does exactly that: you learn your flat. **And it is also why a closed door is a genuine tactical win** — with the flat at 0.4-0.6 s, a shut door genuinely attenuates him, and the level's horror is the gradual loss of that certainty as the finale approaches.

**7.1.4 (GDD §5) caveat, carried forward verbatim from `audio_execution_plan.md:76`:** true 7.1.4 is **not a native UE channel layout**, and this machine's REAPER output is a 2-channel AAF S/PDIF device. Beds render offline channel-exact and are monitored folded down. This is an **audio-todo #11** acceptance test, not something the level build can resolve. Unchanged by this document.

#### 3.5.3 Per-surface footsteps — where the level's risk actually lives

`GNCharacter::EmitFootstepNoise` / `MakeNoiseForAI` (`GNCharacter.h:109-111`) drives `FootstepIntervalDistance = 120` cm and `FootstepNoiseLoudness = 0.55`, with `CrouchedNoiseMultiplier = 0.45` (`GNCharacter.h:126-133`). In the tower, those numbers are near-useless (surface noise dominates). **In `L_HomeDawn` they are the whole game**, because the level is dry and interior:

- **Lino (H2, H3)** — the loudest floor in the house. `[PROPOSED]` loudness **0.7** (vs the 0.55 default).
- **Wood plank (H4, H5)** — `[PROPOSED]` **0.6**, and it *creaks* (GDD §2.2's "скрип" — though in the tower, not here; here it is floorboard).
- **Tile (H7)** — `[PROPOSED]` **0.75**.
- **Cobble/soil (H0)** — `[PROPOSED]` **0.65**.
- ⚠ **The dry level removes GDD §2.2's rain masking entirely.** In the park, rain lowers the hearing threshold. Here, every step is at full value. **The level is therefore harder to move through than the park, and it is the calmest-looking one.** That inversion is correct and should be stated to the player by the audio, not by a tutorial.

### 3.6 VRAM budget — Home

Ceiling **650 MB** (Megascans §7).

`[PROPOSED]` breakdown:

| Class | Count | Res | Per-set | Subtotal |
|---|---|---|---|---|
| **Domestic 2K families** — lino, 3× wallpaper, floral wallpaper, wood, painted planks, paint, tile, leather, enamel, radiator, door, peephole, glass, upholstery, curtain | ~18 | **2K** | 5 × 5.6 = 28 MB | **~420 MB** |
| Background dressing (ceiling, hall, brick, precast, concrete stairs) | ~12 | **1K** | 7 MB | **~84 MB** |
| Foliage VT — geranium, fern, hornbeam, alder, dead shrubs, dry leaves | ~6 | **1K** | — | **~48 MB** |
| Authored decals/masks (dry leaves VT, mould patch, condensation, work-order paper) | — | 1K/512 | — | **~30 MB** |
| Common atlases, decals, UI, streamed headroom | — | — | — | **~68 MB** |
| **TOTAL (Home)** | | | | **~650 MB** ✓ |

**The structural saving, and why the Home is *more* expensive per square metre than the tower:** Megascans §6's interior row (lino / wallpaper / paint) says these *"exist **only** in the dry level, so they need no wet variant — this is the VRAM saving that pays for the tower."* The Home carries ~18 unique 2K domestic materials and **zero** wet variants. It is a 154 m² courtyard plus ~72 m² of flat, and it costs 50 MB more than a 21 m tower, because **uniqueness costs VRAM and area does not.** That is exactly the Megascans §7 reasoning for the Factory ("uniqueness is what costs") and it is why the Home's material list must not grow: every new domestic material is +28 MB against a 4566 MB pool with 6 MB of headroom across all four levels.

⚠ **Do not import any Megascans asset at 8K.** 40 materials × 8K ≈ 3.6 GB, which alone exceeds the entire pool (Megascans §7, §10.2).

### 3.7 Gameplay constants — Home

#### 3.7.1 Night clock — the finale gets the 8 minutes the GDD asks for

⚠ **The GDD and the code disagree about the night length.** GDD §2.5 (`GDD.md:41`): *"фаза 2 — реальные 8 минут до 6:00"*. Code: `RealSecondsPerGameHour = 60.0f` → **6 real minutes** (`GrandpaNightGameMode.h:33`; `CurrentGameHour >= 6.0f` at `.cpp:55`).

**Recommendation: `RealSecondsPerGameHour = 80.0f` → 8.0 real minutes for `L_HomeDawn` only. `[PROPOSED]`.**

Reasoning: the finale is the **only** level where the player is stationary and the GDD explicitly specifies a real-time figure. It is the *longest* designed hold in the game (dawn keyframes 0→5, CS_FINALE ~90 s, the door loop). Giving the finale the GDD's own 8 minutes and shortening the Tower to 4.5 (§2.7.1) makes the three phase lengths deliberately distinct — 6 / 4.5 / 8 minutes — instead of three identical 6-minute nights, and it makes the level's clock a *feature* of the finale rather than a constant nobody bothered to tune. Flagged in **§7** for LO to confirm the §2.5 reading.

#### 3.7.2 Proximity tiers

**Recommendation: keep `CloseProximityDistance = 1200.0f` and `NearProximityDistance = 3600.0f` — the defaults, unchanged. `[PROPOSED]`.**

Reasoning: the Home is the **opposite case to the Tower.** The flat is ~72 m² of interior; the courtyard is 154 m². Grandpa is at a *single fixed point* (the door) and does not roam the house. With `Close` at 1200 cm the tier fires precisely when he is on the landing or in the flat — which is exactly when it should. **Tightening to 900 (as the Tower needs) would make `Close` almost unreachable here, because the player is behind a shut door for most of the level.** The two levels want opposite values, which is precisely why these are `UPROPERTY(EditAnywhere)` and belong in per-level GameMode BPs (**§4.3**).

#### 3.7.3 Door-hold parameters

All `[PROPOSED]`; none of these exist in the GDD or the code.

| Parameter | Value | Reasoning |
|---|---|---|
| Door hold duration | **to 6:00**, no counter | GDD §10 has no timer on the door. The clock *is* the timer. **Do not add a second clock.** |
| Ear-to-door listen radius | **3.0 m** `[PROPOSED]` | GDD §2.4 already fixes **3 m** for the breath-hold stealth (*"если тот в 3 м"*) — reuse that number so the player has one distance to learn, not two. |
| Peephole usable | **only at ≤ 1.2 m from the door** | You put your eye to it. |
| Peephole light exposure | **instant `Stalk` + immediate `Charge` commit** `[PROPOSED]` | GDD §10: *"но Дед видит свет."* He sees it. `GNThreat::OnPlayerFlashlight` (`:186-188`) already treats a light click as a noise reveal; the peephole should be strictly worse than a handheld beam, or the beat has no teeth. |
| Breath-hold (held at the door) | **5.0 s max**, 8.0 s recovery | Shared with §2.7.4. |
| Sprint | **disabled** in `L_HomeDawn` | GDD §12 scopes Shift to chases. **There is no chase in the finale** — it is a hold. Sprinting in a 72 m² flat would be both a design error and a cruel one. |

### 3.8 NavMesh spec — Home

| Parameter | Value `[PROPOSED]` | Reasoning |
|---|---|---|
| `NavMeshBoundsVolume` | **One volume** over the whole level, centre `(400, 0, 250)` cm, extent `(1600, 1400, 450)` cm. **The volume must include the courtyard** — Grandpa's `Retreat` state moves 24 m (BUG-T2) and his `Wander` uses `WanderRadius = 1800` cm (`GNThreat.h:41`) around his spawn. A volume that stops at the flat door will make him path onto nothing. | One volume, for the same reason as the Tower (§2.8): seams are where a stealth AI pops. |
| Agent radius | **35 cm** | Same as the Tower — Ignat does not change between levels. |
| Agent height | **120 cm** | Same. **Bonus:** a 1979 Khrushchyovka ceiling is 2.5 m; a 120 cm agent also fits under the corridor's low **transom/bulkhead** panels `[PROPOSED]`, which is how a 192 cm Grandpa is kept out of the corridor. Reuse the Tower's mechanism. |
| Agent max slope | **44°** | Courtyard steps (`Dusty Concrete Stairs`) and the flat's threshold. |
| Agent max step height | **35 cm** | Courtyard steps and the well kerb. |
| **The door** | **`NavArea_Null` while closed** | GDD §10: he comes in through the entrance. If the door is walkable, he walks in whenever he wants and the level has no mechanic. The door is a **dynamic navmesh blocker toggled by the hold**; opening it is a scripted event at the finale, not a player action. |
| Courtyard well | **`NavArea_Null`** | A well you can walk around and fall into is a trap, not a beat. |
| Required actors | `BP_Threat_C_0` **on the stairwell landing** (H1), `TargetPoint` per room | |

### 3.9 Sequencer — Home

`L_HomeDawn` hosts **CS_FINALE in full (~90 s, `GDD.md:122`)**, plus the dawn track.

| Beat | GDD text | In `L_HomeDawn` | Notes |
|---|---|---|---|
| `CS_FINALE.0` — "дождь стихает" | `GDD.md:122` | Yes — **at game hour 5:00** | `RainOnBlinds_16min` filters down over ~40 s. **The first beat of the finale is an audio cue with no visual.** |
| `CS_FINALE.1` — "Дед у подъезда снимает кепку" | `GDD.md:122` | **Yes — the blocking beat, currently TBD** | §3.1. **Gated on the LO ruling. Do not build the Sequencer before it is decided.** |
| `CS_FINALE.2` — "уходит в парк" | `GDD.md:122` | Yes — he exits the courtyard to the east, past the well | **The direction matters:** he must walk *through* H0, the space the player entered 8 minutes earlier, on camera. |
| `CS_FINALE.3` — "карусель останавливается" | `GDD.md:122` | **Off-level — a cutaway.** The carousel is in `L_ParkNight`, not in this map. | ⚠ Requires either a **camera cut to a pre-rendered `L_ParkNight` shot** or the carousel instanced into `L_HomeDawn`'s far background. **The far background is cheaper and needs no new map dependency.** `[PROPOSED]` — and it is a real production decision, logged in **§7**. |
| `CS_FINALE.4` — "Игнат в окне" | `GDD.md:122` | Yes — **camera moves H1 → H6.** | **The level's biggest move is a camera move, not a cut.** The player leaves the door they spent 8 minutes defending and goes to the window. That relocation *is* the resolution: the door is no longer where the story is. |
| `CS_FINALE.5` — "рассвет → титры" | `GDD.md:122` | Yes — dawn key 5, sun at +8°, window bloom, credits | |
| `SEQ_Dawn_Track` | `GDD.md:116,122` | Yes — the keyframe track in §3.4.3, driven by `OnGameHourPassed` | Keep the dawn track and CS_FINALE on **separate Sequencer tracks** so a death during the finale does not freeze the sky. |

---

## 4. Required code changes — **DESCRIBED ONLY. NOTHING WAS EDITED.**

> `Source/`, `Config/`, `Content/`, `Art/`, `Audio/` and the `.uproject` are **untouched** by this document. No UBT build was run. No editor was launched.
>
> **The single most useful finding in this section: almost nothing needs code.** `RealSecondsPerGameHour`, `CloseProximityDistance`, `NearProximityDistance`, `ThreatClass` and `ThreatSpawnLocation` are **all already `UPROPERTY(EditAnywhere)`** (`GrandpaNightGameMode.h:33,73,77,81,84`). Every per-level constant recommended in §2.7 and §3.7 can therefore be set **in a per-level GameMode Blueprint child, with zero C++ changes and zero recompiles.** The hard-coded requirement is only the enum extension (§4.1).

### 4.1 `EGNSceneId` — the one mandatory change

**File:** `E:\GNight\Source\GrandpaNight\GNGameTypes.h`
**Location:** the `EGNSceneId` enum, **lines 19-24**. Line 22 is `ParkNight`, line 23 is `FactoryNight`, line 24 is the closing `};`.
**Action:** insert two members between line 23 and line 24:

```
TowerNight		UMETA(DisplayName = "Phase 3 — Water Tower (Водокачка)"),
HomeDawn		UMETA(DisplayName = "Phase 4 — Grandmother's Flat at Dawn (Дом)"),
```

**Requirements on the edit:**

- **Append only. Do not reorder.** `EGNSceneId : uint8` takes its values from declaration order, so appending keeps `ParkNight = 0` and `FactoryNight = 1` stable. Any saved Blueprint that stores the enum as a byte would silently change meaning on a reorder. Appending is the only safe edit.
- `UMETA(DisplayName = ...)` should match the existing style. The existing values use an em-dash and a parenthetical (`"Phase 1 — Park at Night"`), which is a **non-ASCII em-dash in a `DisplayName`** — UE handles this, and the file is already UTF-8, so the Cyrillic in the new values is consistent. If the project's encoding ever bites, fall back to the English-only form.
- **Requires a recompile.** The Tower build depends on this landing, so this is Phase 1 of §5.

### 4.2 `SpawnThreat()` — dispatch

**File:** `E:\GNight\Source\GrandpaNight\GrandpaNightGameMode.cpp`, lines 25-40. **Header:** `GrandpaNightGameMode.h`.

**Honest statement of the current state: there is no scene dispatch to update.** `SpawnThreat()` reads only `ThreatClass` (early-returns if null, line 27) and `ThreatSpawnLocation` (line 35), and spawns with a hard-coded `FRotator(0,0,0)`. `EGNSceneId` is **not referenced anywhere in `GrandpaNightGameMode.cpp` or `.h`** — I read both in full. So:

- **If the later build sets `ThreatClass` and `ThreatSpawnLocation` per level in a GameMode BP child (§4.3), then §4.2 requires NO code at all.** This is the recommended path and it is what the header's own comment anticipates: *"set per-phase in level, or via SpawnThreat"* (`.h:71`).
- **Two things `SpawnThreat()` genuinely lacks, and both matter for the Tower:**

  1. **No navmesh snap.** Line 35 spawns at an exact `FVector`. In the Tower, `BP_Threat_C_0` must be placed on Z0's concrete floor at a known point; if that point is even slightly inside geometry, `AdjustIfPossibleButAlwaysSpawn` (line 34) resolves it *somehow* and Grandpa may start off-navmesh — and `MoveToLocation` from an off-navmesh point fails, which compounds BUG-T2 (§2.3.5). **Recommended addition, inside `SpawnThreat()` between lines 31 and 33:** a `UNavigationSystemV1::ProjectPointToNavigation` call on `ThreatSpawnLocation`, using `ThreatSpawnLocation` as the result on failure. This is a ~5-line change, works for all four levels, and is the same class of fix as the `IsAlreadyBound` guard already in `GNThreat.cpp:54-57`.
  2. **No facing.** `FRotator(0,0,0)` faces every Grandpa north. For the Home that is harmless (he waits at the door and the finale is Sequencer-driven), but it should be a per-instance `UPROPERTY` if the Home needs him facing the flat. **Low priority; mark as optional.**

- **If a later wave adds a real scene switch**, it must handle **four** cases, not two — `ParkNight`, `FactoryNight`, `TowerNight`, `HomeDawn` — and the new cases are where the per-level tuning overrides live (Tower: tighter proximity per §2.7.2, larger `RetreatDuration`; Home: threat spawned at the stairwell landing per §3.8). The switch belongs in `SpawnThreat()` at the top, after the null-`ThreatClass` guard and before line 33.

### 4.3 Per-level constants — **no code required**

**Recommendation: do not add a per-level C++ config struct.** Instead, author two Blueprint children of `AGrandpaNightGameMode`:

- `BP_GrandpaNightGameMode_Tower` → set as the level's `World Settings → GameMode Override`.
- `BP_GrandpaNightGameMode_Home` → same.

Set, per level, **with no recompile**:

| Property (`GrandpaNightGameMode.h`) | Tower | Home |
|---|---|---|
| `RealSecondsPerGameHour` (line 33) | **45.0** (§2.7.1) | **80.0** (§3.7.1) |
| `CloseProximityDistance` (line 81) | **900.0** (§2.7.2) | **1200.0** (default) |
| `NearProximityDistance` (line 84) | **2700.0** (§2.7.2) | **3600.0** (default) |
| `ThreatClass` (line 73) | `BP_Threat_C` | `BP_Threat_C` |
| `ThreatSpawnLocation` (line 77) | Z0 hall, per §2.2 | H1 stairwell landing, per §3.8 |

⚠ **This is blocked by todo #0, not by code.** `Config/DefaultInput.ini` has zero `+ActionMappings`/`+AxisMappings` and no `IMC_*`/`IA_*` assets exist, so **`L_TowerNight` cannot be smoke-tested in PIE until input is bound** (`AGENTS.md` §3.1). **A spec is not a smoke test.** Both levels are blocked behind the input task, not just behind each other.

### 4.4 BUG-T1/T2/T3 — the three fixes the Tower forces

All three are in `GNThreat.cpp`, and all three are **pre-existing defects exposed by a vertical level**, not new features.

| Bug | File / line | Required change |
|---|---|---|
| **BUG-T1** — 2D flashlight beam test + 900 cm lethal range = instant death through the floor | `GNThreat.cpp:279-281` (`GetSafeNormal2D()` ×2) and `:287` (`DistToPlayer <= FlashlightLethalRange` → `Attack`) | The beam test must be **3D**. Replace both `GetSafeNormal2D()` calls with `GetSafeNormal()` and raise the dot threshold accordingly (a 3D cone needs a tighter angle; `[PROPOSED]` 0.94). **Additionally**, `FlashlightLethalRange = 900.0f` (`GNThreat.h:57`) is 9 m — on a 4.2 m deck pitch that is more than two decks of lethal range. **The Tower needs a per-level override** (e.g. 260 cm) OR the check must become `bInBeam3D && DistToPlayer <= FlashlightLethalRange` with a **height gate**. **A bare 2D→3D swap is necessary but not sufficient** — it fixes the "pointing down the shaft" case, not the "he is on the deck below and you are looking sideways" case. Flagged for whoever implements it. |
| **BUG-T2** — `Retreat` targets 24 m straight-line off a 5 m deck | `GNThreat.cpp:252-260` | Clamp the retreat destination through `UNavigationSystemV1::ProjectPointToNavigation`, and if the projected point is more than a deck's walkable radius from `MyLoc`, fall back to the `SpawnAnchor` side. Without this, `Retreat` is a no-op on the Tower and Grandpa freezes for the full 8 s `RetreatDuration` (`GNThreat.h:64`) directly in the player's face. |
| **BUG-T3** — `Stalk` acceptance radius (440 cm) exceeds the deck width | `GNThreat.cpp:238` (`AttackDistance * 2.0f`) | Make the acceptance radius a tunable (`UPROPERTY(EditAnywhere)` in the `GNThreat.h` Tuning block, lines 37-77) and set **~120 cm** on the Tower. The 440 cm value is a hard-coded multiple of `AttackDistance` and is not independently adjustable today. |

**Do not fix these inside the level.** They are class-level defects; fix them in `GNThreat` and they benefit all four levels. Per the project rule (`AGENTS.md` §5) this is *extension* of working code, not a behaviour change to the existing levels — but it **will** change Park/Factory feel slightly (a tighter `Stalk` acceptance, a 3D beam cone), so **re-smoke-test `L_ParkNight` after the fix.** That is the honest cost.

### 4.5 New gameplay required by `L_HomeDawn` and CHASE_2

Neither exists in the C++ today. Verified by reading all 13 files in `Source/GrandpaNight/` and grepping for `Stamina|Breath|Sprint|Chase` — the only hits are the display string at `GNGameTypes.h:31` and the comment at `GNCharacter.cpp:42`.

| Feature | GDD reference | Where it belongs | Note |
|---|---|---|---|
| **Stamina (sprint)** | `GDD.md:38,126` — *"Бег (Shift) — на 120 м"*, *"стамина-спринт (Shift только в chase)"* | `GNCharacter.h` (next to `FootstepNoiseLoudness`, lines 128-133) + `GNCharacter.cpp` | Scope: **chase only**, per GDD §12. The comment at `GNCharacter.cpp:42` says sprint is "not part of this game's vocabulary" — that is the base loop, and §12 carves out the exception. **This is a design reconciliation, not a contradiction to resolve.** |
| **Breath-hold** | `GDD.md:40` — *"зажми «задержать дыхание» (пробел), шкала воздуха"* | `GNCharacter.h` private block (lines 115-136) | Ties to `EGNProximity::Close` for the 3 m rule (§3.7.3). |
| **Fall = death** | `GDD.md:127` — *"падение = смерть"* | `GNCharacter.h` / a `KillZ` volume per deck | **1.5 m threshold (§2.7.4).** Not a fall-damage curve. |
| **Vertical climb** | `GDD.md:127` — *"Дед лезет следом по лестнице"*; `GDD.md:112` | Player: `MOVE_Custom` on `LadderVolume` (§2.3.2). **Grandpa: navmesh-free pursuit** in `AGNThreat::UpdateMovement` (`.h:115`, `.cpp:206-262`) — a new state or a `bClimbMode` flag in the `.h:37-77` Tuning block, because his only movement primitive is `MoveToLocation` (lines 232/238/244/258). | **CHASE_2 is the only place Grandpa moves vertically, and it must not go through Recast.** |
| **Peephole** | `GDD.md:116` | New interaction, **not** the existing flashlight path | `GNThreat::OnPlayerFlashlight` (`.cpp:178-189`) and `TransitionCheck` (`:277-308`) both model a handheld cone. A peephole is a stationary aperture. Reusing the cone makes the beat meaningless (§3.3). |
| **Ear-to-door** | `GDD.md:116` | Reuse `AGNCharacter::SetListening` (`GNCharacter.h:69`) with a **door-gated variant** | GDD §2.1's listen mode already darkens the edges — perfect for this. The door is just the location. **Cheapest feature in this list; probably BP-only.** |

### 4.6 Asset / config additions that are *not* code

| Item | Where | Note |
|---|---|---|
| `BP_GrandpaNightGameMode_Tower`, `_Home` | `Content/GrandpaNight/` | §4.3. **No recompile.** |
| `BP_LadderVolume_Tower` | `Content/GrandpaNight/` | §2.3.2. |
| `MaterialParameterCollection` for wet/dry | `Content/GrandpaNight/` | **Tower deliverable**, consumed by Home (§0.3). One `Wetness` scalar per family per Megascans §6/§10.4. |
| Sequencer sequences: `SEQ_CHASE_2_Tower`, `SEQ_CS_FINALE_Home`, `SEQ_Dawn_Home` | `Content/GrandpaNight/` | §2.9, §3.9. **`SEQ_CS_FINALE` is blocked on the cap/hood ruling (§3.1).** |
| **No `DefaultEngine.ini` change is required for either level.** | — | The renderer stack is already set (C3). The one caveat — MegaLights vs the dawn `DirectionalLight` (§3.4.2) — is a *build and measure* question, not a cvar edit. **Do not add cvars speculatively**; the project already carries four inert-cvar defects (`AGENTS.md` §2.6) and `r.NGX.DLSS.*` is live in the ini as three dead variables. Any cvar added must be proven by a boot-log `Set CVar` line. |

---

## 5. Construction order

**Assumptions:** editor on `127.0.0.1:8000/mcp` with the `AllToolsets` plugin; one editor agent; this is a **multi-hour** build across at least two sessions per level. Legend: **[E]** = needs the editor exclusively · **[P]** = safe to parallelise (does not need the editor, or needs only a slice of it) · **[A]** = requires an LO decision first.

**Global order rationale: code before content, Tower before Home (§0.3), and the placeholder audit at step 0.1 before anything else** — because §1.2 is the documented way this project has already been fooled once.

### Phase 0 — Preflight (Tower). **[E]**

- **0.1** Create `L_TowerNight` from the **Empty** template (§1.2 R1). Immediately dump the actor roster. **Assert: no `Brush_0`, no `TargetPoint_0`, no `StaticMeshActor_N`.** If the template is not empty, stop and report — this is the `L_ParkNight` failure mode.
- **0.2** Place the four required actors: `NavMeshBoundsVolume` (one, §2.8), confirm `RecastNavMesh-Default` exists, place `BP_Threat_C_0` on Z0, add `TargetPoint` per deck.
- **0.3** Set `World Settings → GameMode Override = BP_GrandpaNightGameMode_Tower` — **but that BP does not exist yet, so defer to Phase 5.** For now leave the override empty and note that the level is not playable.
- **0.4** Verify the boot log for the inert-cvar signature and confirm the render stack came up: `Select-String Saved\Logs\*.log -Pattern 'dummy variable created'`.

### Phase 1 — Code. **[E]** (compile blocks the editor; do it before any BP that references the enum)

- **1.1** Apply the §4.1 `EGNSceneId` extension. **One** edit, one recompile.
- **1.2** Apply §4.4 BUG-T1/T2/T3 to `GNThreat`. **One** edit, one recompile.
- **1.3** Apply §4.2's navmesh snap to `SpawnThreat()`. Optional; bundle it with 1.1/1.2 into the same rebuild.
- **1.4** **Re-smoke-test `L_ParkNight`** after 1.2 — BUG-T3 changes his stalk behaviour there. *(Blocked by todo #0: input is not bound. This smoke test cannot run until it is.)* **Do not skip it silently; record it as unrun and why.**
- **[A]** In parallel with 1.1-1.3: nothing that touches the editor. Asset *downloading* to a staging folder is editor-free — see Phase 2.

### Phase 2 — Sourcing + import (Tower). **[P]** download, **[E]** import

- **2.1 [P]** Download the Tower's Megascans rows from `megascans_asset_list.md` §4.2/§4.3 to a staging folder. **No purchases, no logins, no installs.** Concurrently, **read and record the license string for every family** (Megascans §11 item 1 — C7 blocks shipping without it). This is editor-free and it is the #1 legal gap in the project; it can run in parallel with everything else.
- **2.2 [E]** Import at the §10.2 resolutions: **tiling 1K, hero 2K, background 512, foliage 1K.** Nanite **ON** for statics. Verify mips are generated.
- **2.3 [E]** Build the **Substrate master materials** — one per family, `Wetness` + `Wear` scalars, **no layer blends** (`r.Substrate.EnableLayerSupport=False`, §2.4.2). Create the `MaterialParameterCollection` here: **this is the Home's dependency (§0.3).**
- **2.4 [A]** In parallel: author the §2.2 **hero window prop** and the Z0/Z2/Z4 `ReverbVolume` layouts (2.5.2). Audio authoring needs no editor until import.

### Phase 3 — Blockout → real geometry (Tower). **[E]**

- **3.1** Greybox the 7 zones at the §2.2 dimensions. **Every blockout actor must be named with a `BLOCKOUT_` prefix** (R2 — this is how the scaffold gets audited and removed).
- **3.2** Player walk-through. Confirm: climb, ladders (`LadderVolume`), the Z3 crossroads is a real fork, the 2.2 m gaps need a jump, the window is reachable and visible from Z3.
- **3.3** **Replace every `BLOCKOUT_` actor with the Phase 2 assets.** Then **audit the roster and delete every remaining `BLOCKOUT_*`.** A non-zero count here is a C5 violation.
- **3.4** Navmesh bake. Confirm: one continuous agent, **no navmesh within 45 cm of any deck edge** (§2.8), ladder volumes are `NavArea_Null`, and **Z0 is the highest deck Grandpa can reach.**

### Phase 4 — Lighting + audio (Tower). **[E]**

- **4.1** Place the 7 lamps + 1 spot + sky + skylight + fog (§2.4.1). **Do not add fill.** The Z0-lamp-up-the-shaft read is the level's image and it is free from Lumen HW RT.
- **4.2** Verify the grating is **real thin-solid geometry with real holes** and that the Z5 striped light works (§2.3.2, §2.4.3). If it does not, the effect is not recoverable by lighting and the geometry must be fixed first.
- **4.3** Import the FLAC beds, build `MS_Ambience`, place the 7 `ReverbVolume`s (§2.5.2). Bed and VO stay **dry**; only `SC_Footstep` / `SC_Whisper` send.
- **4.4** Build the 3 Grandpa footstep surfaces and the vertical `MetalRattle` layer (§2.7.3).

### Phase 5 — Gameplay integration (Tower). **[E]**

- **5.1** Author `BP_GrandpaNightGameMode_Tower`; set the 5 properties from §4.3; set as the level override.
- **5.2 [A]** In parallel: the **peephole / ear-to-door** design (§4.5) can be researched against the UI task (#3) while the Tower is lit.
- **5.3** PIE. Walk the full climb. Check: 4.5-min clock, proximity tiers fire at the intended decks, BUG-T1/2/3 are actually gone, BUG-T1's height case is closed, ladder climb works, the fall kill fires.
- **5.4** `stat GPU` + `stat unit` + `stat streaming` + `stat RHI` in PIE. **This is the first real measurement in the project** and it replaces Megascans §7's `[INFERENCE]` VRAM numbers. Record actuals against the 600 MB ceiling.
- **5.5 [A]** In parallel: CHASE_2 implementation (§4.5) — the vertical pursuit and the stamina system. This is the single largest piece of new code in the project.

### Phase 6 — CHASE_2 + Sequencer (Tower). **[E]**, **[A]** for §3.1 gate

- **6.1** `SEQ_CHASE_2_Tower` per §2.9; the window-reveal beat; the 6 ladder beats.
- **6.2** Gate check: `SEQ_CS_FINALE` authoring is **[A]-blocked on LO** for the cap/hood ruling (§3.1). **The Tower's own Sequencer is not blocked** — CHASE_2 is independent. Build 6.1 first.

### Phase 7 — **EYES GATE (Tower). [E]**

- **7.1** Frame and capture from **inside the play space** — not the origin (R2). Minimum set: the Z0 shaft with the lamp bounce, the Z4 backlit grating, the Z5 striped deck lamp, the Z7 window seen from Z3, and the Z3 crossroads fork.
- **7.2** Verdict by the **main thread's native vision** (C9). Iterate. **No render or export before the verdict.** Not `ask-eyes.ps1` — per `AGENTS.md` §2.3 the gate is the orchestrator.
- **7.3** Record the measured VRAM and update §2.6 with real numbers.

### Phase 8 — `L_HomeDawn`. **[E]** after Phase 7 passes

- **8.1 [A]** In parallel with the Tower's Phases 8-9: **resolve the cap/hood decision (§3.1) and the carousel cutaway (§3.9, `CS_FINALE.3`).** Both are LO rulings and both gate Sequencer authoring. Chase them early.
- **8.2** Create from the **Empty** template; **re-run the 0.1 placeholder audit.** Same rules.
- **8.3** Blockout H0-H7 (§3.2), `BLOCKOUT_` prefixed. **The circulation is a closed loop — verify it on foot in both directions before dressing.**
- **8.4** Place the `NavMeshBoundsVolume` **including the courtyard** (§3.8). Make the **door** a `NavArea_Null` blocker.
- **8.5** Build the interior 2K materials (§3.6) **as instances of the Tower's Substrate masters at `Wetness = 0`** (§0.3). **If the Tower's masters are not done, stop — this is the hard dependency.**
- **8.6** Lighting + the dawn track (§3.4.3). **Acceptance test: a MegaLights project with a non-MegaLights `DirectionalLight` must be measured, not assumed (§3.4.2).**
- **8.7** Audio: 8 `ReverbVolume`s (§3.5.2), the 5 per-surface footsteps (§3.5.3), the `RainOnBlinds` decay over 40 s.
- **8.8** `BP_GrandpaNightGameMode_Home` (80 s/h, default proximity). PIE. Verify the door mechanic, the peephole, and that **sprint is disabled**.
- **8.9** `SEQ_CS_FINALE` + `SEQ_Dawn_Home` (§3.9) — **gated on 8.1.**
- **8.10** **EYES GATE (Home).** Frame from **H6 outward** (the finale shot) and from **H1 at the door** (the horror shot). Main-thread vision verdict.

### Phase 9 — Integration. **[E]**

- **9.1** Both levels in the phase list; `EGNSceneId` dispatch verified for all four values.
- **9.2** Full-run VRAM: all four ceilings vs the 4566 MB pool. Megascans §7 allows **6 MB** of headroom — **measure it.**
- **9.3** Re-grep the crash log for the four signatures (`RHIInterruptThread`, `GPU crash`, `device removed`, `Fatal`) to extend the stability window past the 17 h in `rt_evidence.md`.

### Parallelism summary

| Can run concurrently | Cannot |
|---|---|
| **2.1 licensing** (editor-free) with **all** of Phases 0-1 | anything that saves a `.umap` |
| **5.2, 8.1** research/design with any editor phase | two agents in the editor |
| **1.x** compile with 2.1 downloads (not with editor saves) | Home before the Tower's Phase 7 verdict (§0.3) |
| **7.3** doc updates with **8.1** LO rulings | any cvar addition without a boot-log proof (§4.6) |

---

## 6. Cleanup item — the stray `Content\L_ParkNight.umap`

| | |
|---|---|
| **File** | `E:\GNight\Content\L_ParkNight.umap` |
| **Size** | **41,103 bytes** |
| **The real one** | `E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap`, **103,678 bytes** |
| **Status** | `GameDefaultMap` points at the **correct** path, per `AGENTS.md` §3.1. |
| **Action taken by this document** | **NONE. Not deleted, not moved.** Read-only observation. |

**Risk.** Two `.umap` files with the same asset name in different folders. Both resolve to a `/Game/…`-relative path in cooked builds; the root one is at `/Game/L_ParkNight` and the real one at `/Game/GrandpaNight/Maps/L_ParkNight`. Consequences:

1. **Silent wrong-level loads.** A soft reference written to the short path silently picks the 41 KB file.
2. **It is a template leftover, and it is exactly the §1.2 failure mode as a file.** 41 KB with a 103 KB sibling is the size ratio of a placeholder to a built map.
3. **Megascans §11 item 10** flagged it as *"A third `.umap` exists somewhere under `Content` but is not in `Maps\` … Its identity is unknown and it was not opened."* **This document identifies it** and it is not a mystery.

**Recommendation: delete it — but this is an LO decision and it is not urgent.**

- **Recommendation: remove** (`E:\GNight\Content\L_ParkNight.umap`). It is a duplicate of a map that exists correctly elsewhere, `GameDefaultMap` does not reference it, and the project rule forbids template leftovers in shipped content (C5).
- **Before deleting, do one cheap check (30 seconds, editor):** open it, confirm it is a template/unbuilt level, and confirm nothing references the short path. If a reference exists, fix the reference first.
- **If LO prefers to keep it:** move it out of `Content/` entirely (e.g. `E:\GNight\Archive\Maps\`) rather than leaving it in the asset tree. **Leaving it where it is is the only option that has no justification.**
- **Do not delete it blind.** Two agents are working in this project and an unannounced delete of a `.umap` is exactly the kind of action that destroys work.

---

## 7. UNVERIFIED register

Everything this document could **not** establish from a file, a command, or a log. Ordered by how much it would cost to be wrong.

### 7.1 Design / GDD fidelity

1. **The cap/hood contradiction (§3.1).** GDD §8 removes the cap; GDD §10 and §11 both build the finale on removing it. **Unresolved. LO ruling required. It gates `SEQ_CS_FINALE` entirely.**
2. **The drying-shop window topology.** GDD §1 and GDD §9 both terminate on the drying shop. Reading A adopted (§2.1); Reading B not excluded. **The whole Tower exit depends on it.**
3. **Every dimension in this document is `[PROPOSED]`.** No m², m³, deck pitch, ceiling height, room size, door width or sun angle exists in the GDD. The **21.0 m total rise** and the **4.20 m deck pitch** are period-plausible `[PROPOSED]` design, not documented fact.
4. **The dawn palette (§3.4.1).** GDD §6 describes night phases only. The six-stage dawn ramp in §3.4.3 is derived from GDD §10's tone and Megascans §6's *"low-saturation warm gradient"*. **No source specifies a dawn palette.** It must be approved against a rendered frame, not against this document.
5. **`OnGameHourPassed` is unproven in PIE.** `GrandpaNightGameMode.cpp:61-69` looks correct, but nothing documents it having fired. The whole dawn track depends on it.
6. **CS_MIDPOINT's level is ambiguous.** `GDD.md:121` says *"рассветный проблеск в цехе"* — which shop, given §9 ends at the shop window? Assigned to post-Tower by implication of Reading A, not by statement.
7. **The GDD says 8 minutes; the code says 6** (`GDD.md:41` vs `GrandpaNightGameMode.h:33`). §3.7.1 recommends the finale use 8. **Unconfirmed reading of §2.5.**

### 7.2 Project state

8. **RESOLVED 2026-09-25 21:46 — `NavMeshBoundsVolume_0` and `RecastNavMesh-Default` in `L_ParkNight` are now VERIFIED**, via the untruncated dump `E:\GNight\_staging\animfix\park_actors.json` (produced by a parallel wave agent), alongside `BP_Threat_C_0` from `.actors_raw.txt`. §1.2. **Remaining caution:** that dump is a 2,885-byte *curated subset*, so the template-actor audit (R1/R2) still needs a **full** roster — its silence on `Brush_0` is not evidence of absence.
9. **`L_ParkNight`'s and `L_FactoryNight`'s built geography is unknown.** Only the `L_ParkNight` world-origin placeholder sector is documented (21 actors). The real park's location has never been surveyed. Megascans §7 item 7 agrees.
10. **Whether the four levels stream as one run or as separate map loads is unknown** — and it decides whether Megascans §7's per-level VRAM ceilings are real ceilings or soft ones. (§2.6, §3.6.)
11. **No `stat streaming` / `stat RHI` measurement exists.** Every VRAM number here is `[PROPOSED]` arithmetic from the boot `4566 MB` pool. **§5 step 5.4 is the first real measurement in the project.**

### 7.3 Technical

12. **⚠ MegaLights + `DirectionalLight` in one project is untested here (§3.4.2).** The ToolTip at `RendererSettings.h:651` states MegaLights *"does not support Directional Lights"*, and the dawn sun is a DirectionalLight. The project has never run a mixed path. **Named acceptance test in §5 Phase 8.6.** This is the single most likely technical surprise in the Home build.
13. **The 7.1.4 bed is not verified in UE 5.8.** `audio_execution_plan.md:76`: true 7.1.4 *"is not a native UE channel layout"*, staged as a Stage-4 acceptance test. Carried forward unchanged (§3.5.2).
14. **The GDD's convolution-reverb requirement is only partly met.** GDD §5 wants convolution impulses (*"железный цех"*); the configured plugin is **Resonance** (`audio_execution_plan.md:22`), which is distance/room based. **The "iron shop" impulse does not exist on disk.** §2.5.1, §2.5.3.
15. **The Naive fix for BUG-T1 is insufficient (§4.4).** Swapping 2D→3D on the beam test does not close the "he is one deck below and you are looking sideways" case, because `FlashlightLethalRange = 900` exceeds the 4.2 m deck pitch. **Whoever implements it must decide the height gate.**
16. **BUG-T1/2/3 have never been observed in PIE** — they are read off the source, not seen. `BUILD_REPORT.md` §1.3's `IsAlreadyBound` guard is in the same category (compiled 2026-09-25, never PIE-verified).
17. **`r.Shadow.Virtual.ResolutionLevel` is set in the project ini (line 244) but I could not locate its registration** in `Engine/Source/Runtime/**` headers. It is quoted as *set*, not as *verified*. All other cvars in §2.4.2 are verified with a header line number.
18. **The cvar verification method is not what the brief specified.** The brief said verify against `BaseEngine.ini`; **none** of the four candidate cvars is in any `Engine/Config/*.ini`. They were verified in `RendererSettings.h` instead (§2.4.2). Anyone quoting this spec should use the header path.
19. **Ladder traversal is unproven.** `MOVE_Custom` climb on `LadderVolume` (§2.3.2) is a standard pattern but has never been built in this project.
20. **No stamina, breath-hold, fall-kill, peephole or ear-to-door code exists** (§4.5, verified by reading all 13 source files).
21. **`GNVoiceSubsystem` streams from disk and never imports to UE** (`GNVoiceSubsystem.cpp:25`). The Home's 44 voice lines and the 3 grandma/ignat/grandpa sets are on disk in `Audio/Voice/` (`silero_backup` + current) — **the subtitle/manifest timing contract is unverified for any new line.**

### 7.4 Sourcing / licensing — **C7, the top legal gap**

22. **No Megascans asset is license-cleared.** Every asset was confirmed *free*; **no license string was read** (Megascans §11 item 1). The Fab Content EULA governs. **No Tower or Home asset may ship before a human pastes the exact license string per family.** §5 step 2.1 is where this is done, and it is the cheapest high-value action in the whole build.
23. **Third-party license status is entirely unknown** for LineKotsi, JamyzGenius, Gilded 8, Malovsky Store, the unnamed floral-wallpaper seller, and the geranium sellers (Megascans §11 item 3).
24. **`Modular Industrial Catwalk Kit` is 2.6★/19** — the worst-rated asset in the list, and it is a Tower spine candidate (Megascans §11 item 4). **`Floor Grate Small Pack` (5.0★) should win.**
25. **`Linoleum` is a hole in the Home's "Must" column** — no verified free hit (Megascans §11 item 6). ambientCG **Tiles** is CC0 and verified live; a self-authored 1K tile also works. It is a flat pattern, so this is cheap.
26. **Every row marked `⚠ author (§11)` in Megascans §4.2/§4.3 and §5.2/§5.3 has no source at all.** For the Tower that is: the grime/rust-streak overlay, stagnant water/biofilm, grime multi-pane glass, rope/cable, moss, standing water, bird nest. For the Home: ceramic tile, cast-iron radiator, the door, the peephole, enamel, the **well**, condensation glass, mould/damp, dry leaves, cut flowers, ivy. **These are the level's hero surfaces and they are un-sourced.** Megascans §12 names this as the remaining structural work.
27. **CS_FINALE.3's carousel cutaway (§3.9) has no decided solution** — a cutaway to `L_ParkNight` or an instanced far-background carousel. Cost and dependency differ materially.

### 7.5 Explicitly NOT done by this document

28. **No file other than this spec was created, modified, moved or deleted.**
29. **No UBT build. No `UnrealEditor.exe`. No install, no download, no proxy use.**
30. **No `llama-server`, no `ask-eyes.ps1`.** The main thread's native vision is the image gate.
31. **No Megascans asset was opened, downloaded, or license-checked.** Every asset name here is quoted from `Research/megascans_asset_list.md` and attributed to it.

---

## 8. One-page summary for the build agent

| | `L_TowerNight` | `L_HomeDawn` |
|---|---|---|
| GDD | §9 (+ §12 CHASE_2) | §10 (+ §11 CS_FINALE) |
| Shape | **Vertical**, 7 decks, 21.0 m, one continuous metal shaft | **Horizontal interior** + courtyard, 8 rooms, closed circulation loop |
| Core mechanic | Surface-noise as a risk axis: height is quiet, **metal is loud** | Hold the door: **ear-to-door** (safe) then **peephole** (the light betrays you) |
| Grandpa | **Cannot ascend** — verified: `bCanWalkOffLedges=false`, `JumpZVelocity=0`, navmesh-only. Safe by construction. | At the door. Not roaming. Sprint **disabled**. |
| Win | Through the drying-shop window, read from Z3 | 6:00. He takes the cap/hood off and walks into the rain. |
| Clock | **45 s/h → 4.5 min** | **80 s/h → 8.0 min** (the GDD's own figure) |
| Proximity | **Close 900 / Near 2700** (tighten: default makes `Close` meaningless on a 5 m deck) | **Close 1200 / Near 3600** (keep: the flat is small and he is fixed) |
| VRAM | **600 MB** ceiling — tiling metal 1K, hero 2K | **650 MB** ceiling — ~18 unique 2K domestic, **no wet variants** |
| NavMesh | **One** volume, 1 agent @ **r35 / h120**, edge inset 45 cm, ladders `NavArea_Null` | **One** volume **including the courtyard**, door `NavArea_Null` while closed |
| Sequencer | `SEQ_CHASE_2_Tower`, window reveal from Z3 | `SEQ_CS_FINALE_Home` + `SEQ_Dawn_Home` — **gated on the cap ruling** |
| **Blocking** | input (todo #0) · `EGNSceneId` (§4.1) · BUG-T1/2/3 (§4.4) · license strings (C7) | **all of the Tower** (§0.3) · cap/hood ruling (§3.1) · MegaLights+DirectionalLight (12) |

**The three things that will break this build if ignored, in order:**

1. **BUG-T1** (`GNThreat.cpp:279-281`, `:287`). A 2D beam test plus a 900 cm lethal range means standing on the deck above Grandpa with your flashlight on is an instant, scripted kill. It inverts the entire level.
2. **The placeholder trap** (§1.2). `L_ParkNight` is 103 KB of which the world-origin sector is UE template. A map existing is not a map being built. Audit the roster at 0.1 and again at 3.3.
3. **The cap contradiction** (§3.1). The climax of the game removes an object the final character design deleted. Unresolved, and it gates the finale's Sequencer.

---

*End of spec. Written 2026-09-25 by Agent 7. Verification basis: `GDD.md` (128 lines, read in full), `Research/megascans_asset_list.md` (528 lines, §§4-11 read), `Research/rt_evidence.md` (§§6-7 read), `Research/audio_execution_plan.md` (targeted), `Config/DefaultEngine.ini` (325 lines, all relevant cvars), all 13 files in `Source/GrandpaNight/` (read in full), `Audio/Raw/` FLAC census, `Content/` census, and `Engine/Source/Runtime/Engine/Classes/Engine/RendererSettings.h` (1657 lines, cvar registration lines).*

