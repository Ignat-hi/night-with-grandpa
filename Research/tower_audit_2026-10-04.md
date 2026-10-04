# `L_TowerNight` — first audit

**Date:** 2026-10-04
**Lane:** read-only analysis. **No build, no test run, no editor, no `.uasset`/`.umap`
modified, no `.uasset` written.** One file created: this one.
**Target:** `Content\GrandpaNight\Maps\L_TowerNight.umap`, **219 867 B**, mtime
**02.10.2026 17:19:22** — read at the start and re-read at the end of this session,
byte-identical.

> ⛔ **AGENTS.md §4's `219 482 B` is stale** (385 B low). Every other stale pointer this
> lane found is in §9 below.

---

## 0. The premise inverted — a third time

The brief said to assume the tower is better built than believed, the way the park
(17 walls, 11 lamps) and the factory (227 actors, 0 % greybox) audits inverted their
premises. **It is, and it is better built than believed in a way that makes its one
defect much sharper.**

`L_TowerNight` is **108 actors**: 77 static meshes drawn from **48 distinct authored
assets**, 12 lights, 3 reverb zones, 8 target points, 2 player starts, a sky, two fog
volumes, a post-process volume, a navmesh volume, a Recast navmesh and Grandpa — and
**zero engine basic shapes**. It is a **2 252 cm** structure with **four decks on an
exact 400 cm pitch**, a tank, a roof deck, a finial, a 22 m bridge and six ladder
placements chained base-to-summit. Every mesh is authored in centimetres at scale 1.
The GDD's window exists, glazed and emissive.

It also **cannot be climbed.** That is not an opinion; §2.4 measures it.

---

## 1. The instrument — proved on this map, `k` re-solved, not inherited

### 1.1 What was established, and how it was checked

| step | result | its own proof |
|---|---|---|
| package magic | `0x9E2A83C1` at byte 0 | the expected `PACKAGE_FILE_TAG_UE5` |
| name table | **`0x29E … 0x29EE`, 357 entries, 357 non-empty** | **exactly one** offset in `0x100..0x900` achieves that non-empty count — the start is unambiguous. Decoded count **== the header `int32` at `0x18D`** |
| name-entry layout | `[uint32 hash][int32 len=strlen+1][bytes incl. NUL]` | self-synchronising; verified on 6 consecutive entries from `0x29E` |
| property tag | Name `+0`, Type `+8`, InnerStruct `+20`, **Size `+44`**, value **`+49`** | `StrProperty`=161 read straight out of the raw bytes at `TZ_Shaft`'s tag; **size field measured as `0x18`=24 and the value decoded to 185.0 at exactly `+49`** |
| **stride Loc→Rot = 73** | the `RelativeRotation` FName (139) sits at tag `+0x49` | measured on this map, not copied — see §1.2 |
| `RelativeLocation` tags | **94** | **94/94** decode to three finite doubles with `Size==24`, and **94/94** have a successor FName whose index is inside the 357-entry table. A wrong offset cannot produce 94 consecutive valid successor FNames |
| `ActorLabel` tags | **110** (`StrProperty`: Size `+25`, value `+29`) | every one decodes to printable NUL-terminated ASCII |

⛔ **Two traps from the brief, both confirmed live on this map.**

- **The name table holds ZERO actor instance names.** Its 357 entries contain 7
  actor-*class* names (`RecastNavMesh`, `AudioVolume`, `NavMeshBoundsVolume`,
  `PlayerStart`, `PointLight`, `SpotLight`, `StaticMeshActor`) and not one
  `StaticMeshActor_*` or `PlayerStart_*`. A name-table-only census would report
  **0 actors in the tower — false by 108×.** The soft-path chunk is the census
  instrument; the name table is vocabulary only.
- **`0x18F` is the factory's header offset, not the tower's.** The header fields sit
  after the folder-name `FString`, so they move with its length. Measured today:
  **tower `0x18D`** (folder `L_TowerNight`, 12 chars) vs **factory `0x18F`**
  (`L_FactoryNight`, 14 chars). A 2-character difference moves the field by exactly 2
  bytes — the mechanism `umap_verify.py:239-247` documented, now confirmed by
  measurement rather than inherited.

### 1.2 The ordinal constant, re-solved against controls — and the honest result

**I did not inherit `k = −5`.** I scored every `k` from −40 to +40 against **17
independent controls**, each with a source outside this lane:

- the three `TZ_*` centres from `author_audio_zones_ledger.json:826-830 / :870-874 / :914-918`
- `PlayerStart_0` `(300, 350, 0)` and `PlayerStart_1` `(0, 400, 90)` from
  `Research\reverb_reachability_measure_2026-10-04.md:502-503`
- 12 mesh actors at **IDENTITY**, from `build_tower_umap.py:86-87`

**Result: `k = +0` wins with 5 exact hits; runner-up `k = −3` scores 2.** The winning
`k` reproduces `TZ_Shaft`'s fractional centre **980.5** exactly, which no wrong pairing
produces by chance.

**But `k = +0` is not a global constant, and reporting it as one would be wrong.** It
holds exactly for location indices 0–28 and then shifts by **+1** at index 29, for a
reason the instrument itself explains: `StaticMeshActor_11` — ladder `_11`, at
`Loc z 0` — sits at **IDENTITY**, and **UE does not serialise a transform equal to its
default.** There is no `(0,0,0)` entry anywhere in the 94 decoded locations, and that
is the proof, not a gap.

**So the pairing rule is: ordinal, with one documented omission per identity actor.**
`GrandpaNightGameMode.cpp:174-179` independently records the six ladder placements at
`Loc z` 0 / 400 / 800 / 1200 / 1600 / 1720 — five serialised, the sixth omitted —
which is exactly what the decode shows.

### 1.3 The control that settles it: 33/33 against a committed roster

`Saved\shots\tower_rows_flat.txt` (29.09 05:01, **55 lines**, `ReadAllLines`) is a
committed actor roster carrying `loc`, `s` and world `bmin`/`bmax`. Cross-validated:

| | count |
|---|---|
| roster actor locations reproduced **exactly** by the export blob | **33 / 33 attempted** |
| roster locations not found | 22 |
| …of those, sitting at **exactly `(0,0,0)`** (identity ⇒ not serialised) | **21** |
| …remainder | `BP_Threat_C_0 (-380, 300, 0)` — the threat has moved since 29.09 |

A sample of the exact agreements:

| actor | roster `loc` | decoded |
|---|---|---|
| `NavMeshBoundsVolume_0` | `0,0,1050` | `(0.0, 0.0, 1050.0)` |
| `DirectionalLight_0` | `0,0,2400` | `(0.0, 0.0, 2400.0)` |
| `PointLight_3` | `250,-250,1420` | `(250.0, -250.0, 1420.0)` |
| `TargetPoint_4` | `0,420,1600` | `(0.0, 420.0, 1600.0)` |
| `PlayerStart_0` | `300,350,0` | `(300.0, 350.0, 0.0)` |
| `StaticMeshActor_15` | `0,0,1600`, `s=1,1,0.285714285714286` | loc exact; scale exact |

**The instrument is proved on this map. Its numbers are evidence.**

### 1.4 One instrument inherited and one rejected

- **Rejected, as instructed:** the float-bit-pattern scale probe. Already rejected for
  the factory because `1.0` and `100.0` are both frequent in all four maps. §6 uses
  source `.obj` measurement instead, and proves it on a known case.
- **A dead end I re-entered and am recording so nobody repeats it:** the **export
  table**. I found it (40-byte stride at `0x418B`, class index then object-name index —
  `SM_industrial_caged_sconce`=314, `SM_modular_airduct_rectangular_01`=316) and could
  not turn it into a clean grid: the best-scoring origin reads `0` into both name slots
  for every entry. This is the same wall `factory_second_floor_2026-10-04.md:57-61`
  documented. **Mesh references are also unreachable this way** — the meshes live in
  separate packages, so they appear as *imports* (`ObjectProperty`=123) and my
  `ObjectProperty` tag probe returned **0 of 77**. Transform↔label pairing here is
  ordinal-with-omissions, validated by roster, not structural.

---

## 2. Full actor census

### 2.1 By class — **108 actors**, from the export blob's soft-path chunk

| Class | Count | Actor names |
|---|---|---|
| `StaticMeshActor` | **77** | `StaticMeshActor_0` … `StaticMeshActor_76` |
| `PointLight` | **8** | `PointLight_0` … `PointLight_7` |
| `TargetPoint` | **8** | `TargetPoint_0` … `TargetPoint_7` |
| `AudioVolume` | **3** | `AudioVolume_0`, `_1`, `_2` |
| `SpotLight` | **2** | `SpotLight_0`, `SpotLight_1` |
| `PlayerStart` | **2** | `PlayerStart_0`, `PlayerStart_1` |
| `DirectionalLight` | 1 | `DirectionalLight_0` |
| `SkyLight` | 1 | `SkyLight_0` |
| `ExponentialHeightFog` | 1 | `ExponentialHeightFog_0` |
| `LocalFogVolume` | 1 | `LocalFogVolume_0` |
| `PostProcessVolume` | 1 | `PostProcessVolume_0` |
| `NavMeshBoundsVolume` | 1 | `NavMeshBoundsVolume_0` |
| `RecastNavMesh` | 1 | `RecastNavMesh-Default` |
| `GNThreat` | 1 | `BP_Threat_C_0` |
| | **108** | |

**Provenance, stated plainly:** the **class column and the actor-name column are export-blob
readings**. The **transform and scale columns in §2.2 are a mixture** — 33 come from the
export blob and are confirmed by the committed roster; the identity actors come from
the roster (they are *absent* from the blob by construction); everything else is
marked `UNASSIGNED` rather than guessed. **Nothing in this report pairs a label to a
transform by proximity or by similarity.**

### 2.2 Cross-check against the committed baseline

`_staging\phaseB_2026-10-01\verify_L_TowerNight.json` (30.09 23:57, live editor read):

| | baseline | this scan | |
|---|---|---|---|
| total actors | 107 | **108** | **+1** |
| `NavMeshBoundsVolume` | 1 | 1 | ✅ |
| `TargetPoint` | 8 | 8 | ✅ |
| `BP_Threat` | 1 | 1 | ✅ |
| `PlayerStart` | **1** | **2** | **expected +1** |
| distinct meshes | 48 | — | see §2.3 |

**The +1 is the second PlayerStart**, which AGENTS.md §4 records as *"a second was
placed at (0, 400, 90) and persisted 217 507 → 219 482 B"*. **The instrument
independently predicts that delta before the comparison was made**, which is the
strongest form this check can take.

### 2.3 Authored labels — all 110

These are the author-facing names. `Tower_*` = **75**, which is exactly the baseline's
`"prefix_counts_by_label": {"Tower_": 75}` — unchanged, so the +1 is not a mesh.

```
Infrastructure (24)
  TZ_PumpHall  TZ_Shaft  TZ_DeckRing  NavMeshBoundsVolume_Tower  RecastNavMesh-Default
  PlayerStart_Tower  PlayerStart_1  BP_Threat_C_0  Brush0
  Moonlight_Tower  Skylight_Night  Fog_Shaft  Fog_Roof  PPV_Tower  Window_Emissive
  Lamp_Z0  Lamp_Z1  Lamp_Z2  Lamp_Z3a  Lamp_Z3b  Lamp_Z4  Lamp_LampRoom
  Spot_Grate_Z1  Spot_Grate_Z3
  TP_Z0  TP_Z1  TP_Z2  TP_Z3  TP_Z4  TP_Z5  TP_Z6  TP_Z7

Vertical structure (18)
  Tower_Ladder_Z0_Z1  Tower_Ladder_Z1_Z2  Tower_Ladder_Z2_Z3
  Tower_Ladder_Z3_Z4  Tower_Ladder_Z4_Z5  Tower_Ladder_Z5_Z6   <- 6, a full chain
  Tower_Ladder_Z1  Tower_Decks  Tower_Shaft  Tower_PumpHall  Tower_Tank
  Tower_RoofDeck  Tower_Finial  Tower_Plinth  Tower_Antenna
  Tower_LampRoomGlass  Tower_Z7_Bridge  SM_Tower_ShaftShell  SM_Tower_Ground

Deck services (24)
  Tower_ServiceSlot_Yard  Tower_ServiceSlot_S1_Z2Z1  S2_Z3Z2  S3_Z4Z3
  Tower_SvcBr_Z0_L1  Z0_R1  Z400_1  Z400_2  Z800_1  Z800_2  Z1200_1  Z1200_2
  Tower_Pipe_Z1  Z2  Z3     Tower_Duct_Z2     Tower_Conduit_Z1  Z2
  Tower_Tray_Z2  Z3         Tower_Vent_Z2     Tower_VentCap
  Tower_Gauge_Z3_a  Z3_b    Tower_Sign_Z3     Tower_Valve_Z3_a  Z3_b  Z3_c
  Tower_Winch_Z6           Tower_Propane_Z2   Tower_Insul_a  Tower_Insul_b

Props (32)
  Tower_Sconce_Z0_a  Z0_b  Z2  Z3   Tower_Drum_Z2  Z3   Tower_WindowGlowCard
  Tower_ShopWindow  Tower_ShopWindow_Glass
  Tower_Kit_Compressor  DrillPress  ToolChest  HandTruck  CrateA  CrateB
  Crate_Z3  PowerBox  Rack_Z2  ToolCart_Z1  Cable_Z0  Cable_Z2
  UtilBox_Z1  UtilBox_Z3  FireEscape  PipeLamp_Z3  HangLamp_Z0
```

### 2.4 Authored mesh assets — 48 distinct, 77 placements

From `verify_L_TowerNight.json`'s `resolved=77 / missing=[]` and the map's own name
table (28 `/Game/Art/Tower/*` + 20 from other art roots). **Zero missing.**

- **`/Game/Art/Tower/` — 28:** `SM_Tower_{AntennaMast, CableDrum, CableTray,
  ConduitRun, Gauge, Ground, Insulator, Plinth, ServicesBracket, ShaftShell_V2,
  SignPlate, Tank, ValveWheel, VentCap, VentLouvre, Winch}`, `SM_Tower{Bridge,
  Decks, Finial, Ladder, LampRoom_Glass, PumpHall, RoofDeck, ServiceSlot, Shaft,
  Window, Window_Glass}`, `SM_WindowGlowPlane`
- **other roots — 20:** `SM_industrial_caged_sconce` ×3, `SM_modular_industrial_pipes_01`
  ×3, `SM_Tower_ServicesBracket` ×8, `SM_Tower_ValveWheel` ×3, `SM_Tower_CableTray` ×2,
  `SM_Tower_ConduitRun` ×2, `SM_Tower_Gauge` ×2, `SM_Tower_Insulator` ×2,
  `SM_Tower_CableDrum` ×2, `SM_Tower_ServiceSlot` ×4, `SM_FacAAA_*` ×9,
  `SM_industrial_wall_lamp`, `SM_modular_airduct_rectangular_01`, `SM_propane_tank`,
  `SM_wooden_ladder`

⚠ **`SM_Tower_ShaftShell` and `SM_Tower_ShaftShell_V2` both exist** — label `40` is the
V1 label, and the asset table names V2. Two generations of the shaft shell are on disk;
the map references V2. **`V1` is `UNVERIFIED` as orphaned.**

---

## 3. The vertical structure

The tower's whole design is vertical, so this section is the audit.

### 3.1 Decks — four, on an exact 400 cm pitch

From `_staging\build\gameplay_tower_report.json` (`gaps`/`levels`, `gameplay_tower.py`,
no editor): **56 of 568 Z-bands carry hostable area.** Grouped into decks:

| deck | Z (cm) | hostable span | source mesh |
|---|---|---|---|
| **Z0 ground** | 0 / 6 / 11 / 22 | 8000×8000 (ground), 600×600 (plinth), 1160×960 (pump hall) | `SM_Tower_Ground`, `SM_Tower_Plinth`, `SM_TowerPumpHall` |
| pump-hall ceiling | 240 / 270 / 276 | 1160×1020 | `SM_TowerPumpHall` |
| **DECK Z1** | **396.65** | 560×560 + 204×440 ×2 + 367×560 | `SM_TowerDecks` |
| **DECK Z2** | **796.65** | *identical spans to Z1* | `SM_TowerDecks` |
| **DECK Z3** | **1196.65** | *identical spans to Z1* | `SM_TowerDecks` |
| **DECK Z4** | **1599.33** | 1000×1000 | `SM_TowerShaft`, `SM_TowerDecks` |
| tank floor → top | 1720 → 1960 | 680×680 | `SM_Tower_Tank` |
| **roof deck** | 1980 / 1984 … 2170 | 860×860 + 2200×120 bridge | `SM_TowerRoofDeck`, `SM_TowerBridge` |
| finial | 2160 … 2200 | *finial, not floor* | `SM_TowerFinial` |

**Pitch = 400.00, 400.00, 402.68 cm** — confirmed by **two independent instruments**:
`build_tower_umap.py:88` (*"Measured deck surfaces are Z = 396.65, 796.65, 1196.65,
1599.33, 1713.12 — a 400 cm pitch"*) and the flood bands above. The three mid-tower
decks have **byte-identical spans**, i.e. they are one mesh instanced on a 400 cm
pitch, not four hand-built decks.

**Tower AABB, from the source meshes:** Z **−22 … +2230 cm = 2 252 cm = 22.5 m**.

### 3.2 Ladders — six, chained base to summit

Labels `27-32`; `GrandpaNightGameMode.cpp:174-179`; and the roster:

| actor | label | `Loc z` | Z scale | world Z | source |
|---|---|---|---|---|---|
| `StaticMeshActor_11` | `Tower_Ladder_Z0_Z1` | 0 | 1.0 | 0 … 420 | identity ⇒ **not serialised** |
| `StaticMeshActor_12` | `Tower_Ladder_Z1_Z2` | 400 | 1.0 | 400 … 820 | blob + roster |
| `StaticMeshActor_13` | `Tower_Ladder_Z2_Z3` | 800 | 1.0 | 800 … 1220 | blob + roster |
| `StaticMeshActor_14` | `Tower_Ladder_Z3_Z4` | 1200 | 1.0 | 1200 … 1620 | blob + roster |
| `StaticMeshActor_15` | `Tower_Ladder_Z4_Z5` | 1600 | **0.285714** | 1600 … **1720** | blob + roster |
| `StaticMeshActor_16` | `Tower_Ladder_Z5_Z6` | 1720 | **0.571429** | 1720 … **1960** | blob + roster |

The two Z-scaled rungs are **deliberate and arithmetically exact**:
`1600 + 420 × 0.285714 = 1720.0` (lands on the tank floor) and
`1720 + 420 × 0.571429 = 1960.0` (lands on the roof deck). **This is the only
non-uniform scale in the level and it is correct.** `build_tower_umap.py:96` records why
the ladder mesh is authored with its origin at the base: *"place-and-forget instancing
works."*

### 3.3 Stairs, catwalks, railings, pillars

| what | verdict | evidence |
|---|---|---|
| **stairs** | ❌ **none** | zero `Stair` tokens outside `GameplayHomeTests.cpp`; no stair mesh in the 48 |
| **catwalk** | ⚠ **misnamed, not absent** | `Catwalk` = 0 in 74 source files, but `SM_TowerDecks` carries **two 204×440** bands per deck that the flood labels separately — these are deck-edge walkways. Calling them catwalks is reasonable; there is no separate asset |
| **railings** | ❌ **none** | no `Railing`/`Rail`/`Handrail` label in the 110; no such mesh in the 48. **The GDD does not ask for railings, so this is design latitude, not a defect** |
| **pillars / columns** | ⚠ **none as structure** | the shaft's own skin carries the load (`build_tower_umap.py:92-95`: only 0.7 % of `SM_TowerShaft`'s 2304 vertices lie in the central 500×500; **99.3 % sit in the outer band**) |
| **tank** | ✅ `Tower_Tank`, 680×680×248, Z 1712…1960 | `SM_Tower_Tank.obj` |
| **shaft** | ✅ `Tower_Shaft`, Z 270…1600 | `SM_TowerShaft.obj`; plus `SM_Tower_ShaftShell` 1040×1442 and V2 |

### 3.4 ⛔ THE DEFECT: the tower cannot be climbed

This is measured, not inferred, and it is the whole audit.

| measurement | value | source |
|---|---|---|
| links between stacked surfaces | **105** | `gameplay_tower_report.json` `links` |
| **maximum rise across any link** | **40 cm** | same |
| links with rise ≥ 100 cm | **0** | same |
| gaps between islands | **15** | same |
| **gaps the player cannot clear** | **6** | `gaps_player_cannot_clear: 6` |
| **gaps the threat cannot clear** | **15 of 15** | `gaps_threat_cannot_clear: 15`, `threat_apex_cm: 0.0` |
| **worst shortfall** | **274.4 cm** | `worst_shortfall_cm` |
| **ladder footprint vs agent** | **73.9 × 70.0 cm vs 88 cm diameter → `ladder_can_host_agent: false`** | `contract.ladder_footprint_cm`, `contract.agent_diameter_cm: 88.0` |
| **player walk-jump apex** | **117.6 cm** against a **400 cm** pitch → slack **−184.9 cm** | `contract.player_walk_jump`, `contract.walk_jump_vs_deck_pitch_slack_cm` |
| nav agent step height | **45 cm** | `Config\DefaultEngine.ini:896` `AgentStepHeight=45.000000` |
| nav agent jump | **disabled** | `Config\DefaultEngine.ini:896` `bCanJump=False` |
| climb mechanic in the codebase | **none** | §3.5 |

**The six gaps the player cannot clear:** `114→240` (126 cm), `400→770` (370 cm),
`800→1170` (370 cm), `1200→1592` (392 cm), `1592→1720` (128 cm), `1720→1960` (240 cm).
**Every one of them is a deck-to-deck or deck-to-summit transition.**

**So: four decks, correctly pitched 400 cm apart, each individually hostable, each
inside the navmesh volume — and no way between any two of them.** The only vertical
connection is a ladder 14 cm too narrow for the agent, with no climb mechanic, a 45 cm
step height, jumping disabled, and a jump apex less than a third of the pitch.

✅ **Corroborated independently, today, by a sibling lane.**
`Research\climb_mechanic_spec_2026-10-04.md` (879 lines, 12:23) re-derives the vertical
vocabulary from source *and from the engine tree*, and reaches the same two numbers
from a different direction: **jump apex 117.55 cm** (my flood: 117.6), **step height
45.0 cm** (my `AgentStepHeight=45`), **walk-jump reach 235.10 / sprint-jump 391.84**
(my's `-184.9 cm` slack), **`FallDeathHeight 150.0`**, and — in its own words —
*"No climb, no mantle, no vault, no ladder, no swim, no fly, no crouch-into-cover, no
ledge-grab, no zipline."* It also **refines my §3.5**: it notes `SetMovementMode`,
`MOVE_Flying`, `MOVE_Custom` and `NavAgentProps` are **0 across the whole module**, and
that the player's real ceiling is `JumpZVelocity 480` (`GNCharacter.cpp:113`) rather than
the nav agent's `bCanJump`. **Two lanes, two instruments, same blocker.**

### 3.5 "No climb mechanic" — the brief's grep was wrong, the conclusion is right

⛔ **The brief's "zero hits for `Ladder|Climb|Mantle|Vault`" is refuted.** Over the 74
files in `Source\`:

| term | occurrences | files |
|---|---|---|
| `Ladder` | **124** | 8 |
| `Climb` | **42** | 8 |
| `Mantle` | 0 | 0 |
| `Vault` | 0 | 0 |
| *control:* `Threat` | 1416 | — |

**But every hit is a false friend, and the conclusion survives.** `Ladder` in
`GrandpaNightGameMode.cpp:674` is a *search-radius ladder*
(`ExtentLadder[] = {r, r*3, r*7.5}` for `ProjectPointToNavigation`); `Climb` is the
chase-beat enum `EGNChaseBeat::TowerClimb` (`GrandpaNightGameMode.h:86`).
`GNCharacter.cpp` — the actual player pawn — contains **no** ladder, climb, mantle or
vault handler; its three hits are *"charge climbs back to BatteryRearmFraction"* (a
battery recharge) and *"the noise ladder"*. **The verb does not exist.**

### 3.6 The chase gate is unwinnable by construction

`GrandpaNightGameMode.cpp:226` sets `Tower.EscapeHeightCm = 1960.0f`. §3.2 establishes
that 1960 cm is exactly the top of the ladder chain. **CHASE_2's success condition is a
climb no player can perform** — the beat can only end `Timeout`, `Captured` or
`LosesHim`. That is not a prediction; §7.2 shows a real PIE run ending `LosesHim`.

---

## 4. Against the GDD, item by item

### 4.1 ⛔ The brief's pointer is wrong: the tower is `GDD.md:202-204`, not `:79`

`GDD.md:79` is §1's three-phase list, where **Phase 3 is «Утро» (dawn) inside the
factory**. The tower is **§9**, quoted exactly:

> `GDD.md:202` — `## 9. ФАЗА 3 — «ВОДОКАЧКА» (новая)`
>
> `GDD.md:204` — `Вертикальный уровень: старая водонапорная башня завода. Дед-эндоскелет
> ходит ВНИЗУ — его шаги отзываются в железных настилах (дождь барабанит по крыше —
> вся башня гудит). Механика высоты: чем выше Игнат, тем тише он для Деда, но металл
> выдаёт скрипом. Цель: пролизть в окно сушильного цеха.`

And the chase that belongs to it, `GDD.md:232`:

> `- **CHASE_2 (Фаза 3→4)**: вертикальная погоня по башне: Дед лезет следом по лестнице,
> Игнат прыгает по настилам, падение = смерть.`

⚠ **The GDD contradicts itself and this is not my finding to resolve.** §1's phase list
(`:77-79`) has **three** phases ending at dawn-in-the-factory. §9 and §10 add
**Фаза 3 «ВОДОКАЧКА»** and **Фаза 4 «ДОМ» (новая, финал)**, both marked *"(новая)"*.
§10 also relocates the ending — *«Дед снимает кепку у подъезда»* — from the factory
threshold at `:79` to the entrance of Home. **§1's list is stale against §9/§10.**
**The tower is Phase 3; the finale is Home, not the factory.**

### 4.2 Item by item

| GDD item | what exists | verdict |
|---|---|---|
| **«Вертикальный уровень»** — a vertical level | 2 252 cm tall, 4 decks at an exact 400 cm pitch, tank, roof deck, finial, 22 m bridge | ✅ **PRESENT, and precisely built** |
| **«старая водонапорная башня завода»** — the factory's old water tower | `SM_Tower_Tank` 680×680×248 as the summit vessel, Z 1712…1960, with `Valve_Z3_a/b/c`, `Gauge_Z3_a/b`, `Winch_Z6`, `Sign_Z3`, `Antenna` — a working water-tower's valve gear | ✅ **PRESENT and dressed** |
| **«Дед-эндоскелет ходит ВНИЗУ»** — Grandpa walks below | `BP_Threat_C_0` at roster `(-380, 300, 0)`; PIE patrol destinations all at `z = −20`; 19/19 move requests `state=Wander` on the ground | ✅ **PRESENT** |
| **«его шаги отзываются в железных настилах»** — his steps echo in the iron decking | ⛔ **no coupling exists.** Noise is emitted at exactly two call sites, `GNCharacter.cpp:1646` and `:1651`; `GNVerbDriver.cpp:7` states *"there is no `ReportNoiseEvent` call"* outside the character. Nothing receives a surface or a height | ❌ **MISSING** |
| **«дождь барабанит по крыше — вся башня гудит»** — rain drums on the roof, the whole tower hums | a rain audio system exists (148 `Rain` hits in `GNAudioDirector` / `GNAudioPlayMap` / `GNCutsceneReceiver`) | ⚠ **`UNVERIFIED`** — I did not trace the play map to the tower's roof deck this lane, so I neither claim nor deny the binding |
| **«Механика высоты: чем выше Игнат, тем тише он для Деда»** — the higher you are, the quieter you are | ⛔ **not implemented, and unreachable.** Loudness is not a function of Z anywhere: `HeightCm` has 42 hits, **all** in tests and in the GameMode's own chase-height gate. And since no climb exists (§3.4), height cannot change | ❌ **MISSING** |
| **«но металл выдаёт скрипом»** — but metal betrays you with creaking | ⛔ **no ladder-creak audio.** `GNAudioDirector`'s tower entries are the three reverb zones; `Creak`/`Scrape`/`MetalStep` are absent from the tower's asset set | ❌ **MISSING** |
| **«Цель: пролизть в окно сушильного цеха»** — **the objective**: get through into the drying shop's window | `Tower_ShopWindow` (`SM_TowerWindow`, X **2610…2692**, Z 1964…2230), `Tower_ShopWindow_Glass`, `Window_Emissive`, `Tower_WindowGlowCard`; `TargetPoint_7`/`TP_Z7` at `(2400, 0, 1980)` marks it | ⚠ **PRESENT but unreachable — twice over.** No climb to Z 1980 (§3.4), **and** the window is **1510 cm outside the navmesh volume** (§7.1) |
| **`GDD.md:232` «Игнат прыгает по настилам»** — Ignat jumps across the decking | walk-jump apex **117.6 cm** vs a **400 cm** pitch | ❌ **UNSATISFIABLE** — short by **284 cm** |
| **`GDD.md:232` «падение = смерть»** — falling is death | `FallDeathHeight 150 cm`, implemented in `AGNCharacter::Landed` (`GrandpaNightGameMode.cpp:130-131`) | ✅ **IMPLEMENTED** |

**The tower delivers the set, the tank, the valve gear, the target and the objective
window. It delivers none of the three mechanics that make the set matter.**

---

## 5. Greybox — **0 %, and the zero is earned**

Walked **all 646** files in `Content\` (`.uasset` + `.umap`), read as bytes, ASCII **and**
UTF-16:

| marker | files |
|---|---|
| `BasicShapes` | **0** |
| `/Engine/BasicShapes` | **0** |
| `StarterContent` | **0** |
| `Starter_` | **0** |
| `Engine/Cube` | **0** |
| `SM_BasicShape` | **0** |

**Controls run in the same sweep, first:**

| control | result |
|---|---|
| `Game` | **646 / 646** |
| `StaticMesh` | 384 / 646 |
| `Tower` | 54 / 646 |
| `SM_TowerDecks` | 2 / 646 |
| `L_TowerNight` | **1 / 646** |

**The instrument is proved, so the zeros are real.**

⚠ **One marker discarded as non-discriminating, recorded so it is not retried:**
`Cube` returns **395 files**. That is a substring match over binary buffers, exactly the
species of probe the factory audit rejected for float bit-patterns. It is reported here
only to be dismissed.

**Greybox ratio: 77 authored mesh actors / 77 authored mesh actors = 100 % authored,
0 % engine shape.** Every mesh resolves under `/Game/Art/`; `verify_L_TowerNight.json`
independently reports `resolved: 77, missing: []`.

---

## 6. Scale regime — **CENTIMETRES at scale 1.0, with no exception**

### 6.1 The instrument, proved on a known case first

The float-bit-pattern probe was **rejected without use** (inherited rejection: `1.0` and
`100.0` are both frequent in all four maps, so it discriminates nothing). Measuring the
**source `.obj` files** — whose vertex coordinates are the authored units with no engine
round-trip — does discriminate:

| control mesh | span X × Y × Z (authored units) | regime |
|---|---|---|
| `SM_Ground_Park_Geo.obj` | `120.00 × 120.00 × 0.22` | **METRES** → 120 m plate |
| `SM_ParkWall.obj` | `8.12 × 0.80 × 2.20` | **METRES** → 812 × 80 × 220 cm |
| `SM_Gazebo.obj` | `7.90 × 7.90 × 5.06` | **METRES** |
| `SM_Carousel.obj` | `7.74 × 7.74 × 5.40` | **METRES** |
| `SM_FactoryFloor.obj` | `12000.00 × 5.56 × 12000.00` | **CENTIMETRES** → 120 m plate |
| `SM_FactoryWall.obj` | `12000.00 × 76.83 × 900.00` | **CENTIMETRES** → 120 × 0.77 × 9 m |

The ratio between the two regimes is **~100×**, which is exactly the actor-scale factor.
The instrument separates them cleanly, so it can judge the tower.

### 6.2 The tower — every mesh, centimetres

| source `.obj` | verts | span X × Y × Z | reads as |
|---|---|---|---|
| `SM_Tower_Ground` | 24 | `8000.05 × 8000.01 × 22.00` | **80 × 80 m** ground plate |
| `SM_TowerPumpHall` | 2088 | `1160.00 × 1030.00 × 296.00` | 11.6 × 10.3 × **2.96 m** hall |
| `SM_TowerShaft` | 2304 | `1000.00 × 1000.00 × 1330.00` | 10 × 10 × 13.3 m shaft |
| `SM_TowerDecks` | 10620 | `1006.00 × 1006.00 × 1481.00` | 10 × 10 × 14.8 m deck stack |
| `SM_TowerLadder` | 2232 | `73.94 × 70.00 × 420.00` | **74 × 70 cm** ladder, 4.2 m |
| `SM_Tower_Tank` | 4584 | `680.00 × 692.58 × 248.01` | 6.8 m tank |
| `SM_TowerRoofDeck` | 12600 | `880.00 × 880.00 × 210.01` | 8.8 m roof |
| `SM_TowerBridge` | 3060 | `2206.96 × 166.00 × 269.01` | **22 m** bridge |
| `SM_TowerFinial` | 618 | `260.00 × 260.00 × 39.99` | 2.6 m finial |
| `SM_Tower_Plinth` | 1788 | `607.98 × 607.98 × 120.00` | 6 m plinth |
| `SM_Tower_ServicesBracket` | 540 | `30.00 × 18.00 × 24.00` | 30 cm bracket |
| `SM_Tower_ValveWheel` | 912 | `49.99 × 49.99 × 66.50` | 50 cm valve wheel |
| `SM_Tower_Winch` | 564 | `65.49 × 36.00 × 45.70` | 65 cm winch |

**Verdict: `L_TowerNight` is 100 % in the CENTIMETRE regime at actor scale 1 — the same
regime as the factory, and the opposite of the park. No metre-authored mesh, and no mesh
inconsistent with its level.**

### 6.3 The scale is load-bearing, and here is why it is safe

The 13 shell meshes are authored **in world space** — their absolute Z ranges run
`−19.99 … 2200.00`, not `0 … n`. That is exactly why `build_tower_umap.py:86-87` places
them at **IDENTITY**:

> *"Because the meshes are pre-placed in world space, the actor transform the spec
> requires is IDENTITY (0,0,0 / rot 0 / scale 1.0). The geometry lands where the author
> put it."*

**And that is the mechanism behind §1.2's missing `(0,0,0)` entries.** Identity actors
carry no serialised `RelativeLocation`, because it equals the default. Two independent
facts — the docstring and the absence of `(0,0,0)` in 94 decoded locations — agree.

Corroboration from `result_towerverify.txt` (30.09 23:57), which read actor scale live:

| actor | world size cm | actor scale |
|---|---|---|
| `Tower_Decks` | `(1006.0, 1006.0, 1481.0)` | `(1.000,1.000,1.000)` |
| `Tower_Shaft` | `(1000.0, 1000.0, 1330.0)` | `(1.000,1.000,1.000)` |
| `Tower_PumpHall` | `(1160.0, 1030.0, 296.0)` | `(1.000,1.000,1.000)` |
| `Tower_Ladder_Z5_Z6` | `(73.9, 70.0, 240.0)` | `(1.000,1.000,**0.571**)` |
| *actors over 4000 cm on any axis (would be a metres-into-cm error)* | — | **0** |

`Tower_Decks`' world Z of **1481.0** is exactly `SM_TowerDecks.obj`'s span
`1721.01 − 240.01 = 1481.00`. **A third independent confirmation of the regime.**

---

## 7. Lighting and the reverb zones

### 7.1 Lighting — 12 lights against 13 lamp labels, and the best ratio of the four levels

| type | count | locations (roster 29.09, 33-control validated) |
|---|---|---|
| `PointLight` | **8** | `(0,0,300)` `(250,0,620)` `(−250,0,1020)` `(250,−250,1420)` `(−250,250,1420)` `(0,0,1820)` `(0,0,2070)` `(2560,0,2070)` |
| `SpotLight` | **2** | `(0,−250,1520)` `(0,250,720)` |
| `DirectionalLight` | 1 | `(0,0,2400)`, scale **2.5** — the moonlight, left cool `158/173/204` |
| `SkyLight` | 1 | `(0,0,2200)` |
| **total** | **12** | |

**Intensities** — `Research\home_tower_lighting_census_2026-10-02.md:13`, verbatim:
*"**Tower** | 12 | 8 point **400…120**, 2 spot **1200, 900** | every one `255/133/46`"*,
against per-frame mean luminance **Tower 136–141** with a gate of **~20–40**.

⚠ **Those colours are stale as of today.** `_staging\fix_home_tower_lighting.py`
(mtime **02.10.2026 17:18:16** — **66 seconds before the map's 17:19:22 save**) rewrote
every point/spot fixture from saturated amber `255/133/46` to `255/200/150`, and enabled
five overrides on the previously-inert `PostProcessVolume_0`:
`exposure_offset −1.6`, `vignette_intensity 1.6`, `color_contrast 18.0`,
`color_saturation 0.82`, `white_temp 8.0`. **Whether that moved the tower off 136–141 is
`UNVERIFIED` — no re-capture exists.** The intensities were deliberately not touched, so
`400…120 / 1200 / 900` still stands.

**Light-bearing geometry — 9 lamps against 10 local lights:** `Lamp_Z0`, `Lamp_Z1`,
`Lamp_Z2`, `Lamp_Z3a`, `Lamp_Z3b`, `Lamp_Z4`, `Lamp_LampRoom`, `Tower_Kit_PipeLamp_Z3`,
`Tower_Kit_HangLamp_Z0`, plus `Tower_Sconce_Z0_a/b`, `Z2`, `Z3` — **13** lamp-ish labels
in all. **≈1.3 lamps per light.** For comparison the factory audit measured 26 lamps to
17 lights and the park found lamps buried in masonry. **The tower has the healthiest
ratio of the four levels, and it is also the only level whose fixtures were deliberately
re-hued and post-processed two days ago.** I cannot pair a specific light to a specific
lamp — that needs positions per component, which is `UNVERIFIED`.

### 7.2 The three reverb zones — centres decoded, extents confirmed, ledger 3 days stale

All three **centres decode exactly** from the current map and **match the ledger to the
centimetre**, including `TZ_Shaft`'s fractional **980.5**:

| zone | label idx | decoded centre | size | resulting box | reverb / RT60 | priority |
|---|---|---|---|---|---|---|
| `TZ_PumpHall` | 0 | `(0.0, 0.0, 128.0)` | `1100 × 900 × 296` | x ±550, y ±450, **z −20…276** | `RE_GN_Tower_Hall` / **1.6 s** | 0.0 |
| `TZ_Shaft` | 1 | `(0.0, 0.0, 980.5)` | `500 × 500 × 1481` | **x ±250, y ±250**, **z 240…1721** | `RE_GN_Tower_Shaft` / **3.2 s** | 1.0 |
| `TZ_DeckRing` | 2 | `(0.0, 0.0, 1850.0)` | `820 × 820 × 500` | x ±410, y ±410, **z 1600…2100** | `RE_GN_Tower_Shaft` (shared) / 3.2 s | **2.0** — highest in the project |

⛔ **The mtime conflict the brief asked me to report — and it partly dissolves.**
`author_audio_zones_ledger.json` is **29.09.2026 20:31:13**; the map is
**02.10.2026 17:19:22**. The ledger is **3 days 21 hours older**. **But the *centres and
sizes* are not stale**: my decode of the current map reproduces all three exactly, and
`reverb_reachability_measure_2026-10-04.md:867-869` independently hard-codes the same
three boxes. **What remains ledger-only and therefore `UNVERIFIED` against the live map
is the reverb *payload*** — effect asset, volume, fade and RT60 — because those are floats
and object references inside export data I did not decode. So: *geometry of the zones is
current; their sound is 3-day-old paperwork.*

**Both player starts are inside `TZ_PumpHall`** — `PlayerStart_0 (300, 350, 0)` and
`PlayerStart_1 (0, 400, 90)` both fall inside x ±550, y ±450, z −20…276. Confirmed here
independently and matching `reverb_reachability_measure_2026-10-04.md:514`.

### 7.3 Does the geometry enclose `TZ_Shaft`? — **Yes laterally; vertically it is the decks, not the shaft**

| | value |
|---|---|
| `TZ_Shaft` box | x ±250, y ±250, z **240 … 1721** |
| `SM_TowerShaft` mesh | x ±500, y ±500, z **270 … 1600** |
| `SM_TowerDecks` mesh | z **240 … 1721** |

- **Laterally: enclosed, and deliberately so.** The box is 500 cm wide — *exactly* the
  shaft's **500 cm clear core** documented at `build_tower_umap.py:94` (*"the densest
  |x|/|y| populations are 239-261 (the 500 cm clear core, spec D6)"*). The reverb volume
  fills the walkable void and excludes the outer skin/rails. **Correct authoring.**
- **Vertically: the box is the DECKS' span, not the shaft's.** `240…1721` is
  `SM_TowerDecks`' exact Z range; it overshoots `SM_TowerShaft` by **30 cm below** and
  **121 cm above**.

**Verdict:** the geometry does enclose the zone, and a 3.2 s RT60 on the game's tallest
space is well chosen. But `TZ_Shaft` is not really *the shaft* — it is **the entire
climb**, decks included. Given §3.4 (the climb cannot be performed) this is currently
moot, and it becomes a live decision the moment the climb is fixed: **one 1481 cm zone
spanning four decks cannot express four rooms.** Worth splitting then, not before.

---

## 8. The navmesh

### 8.1 Both objects exist, and **the tower DOES bake** — AGENTS.md §2.4's "Tower is UNVERIFIED" is refuted

`NavMeshBoundsVolume_0` (label `NavMeshBoundsVolume_Tower`) and `RecastNavMesh-Default`
are both present, counted in §2.1.

**Bake receipt, from the tower's own PIE log:**
`_staging\pie_L_TowerNight.log:2907` —
`LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class
/Script/NavigationSystem.RecastNavMesh agent radius 44.0.`

⛔ **This closes one of AGENTS.md §2.4's three open items.** That section says
*"**Tower is `UNVERIFIED` in both directions** — the recorded bake band (z 280..2210)
disagrees with the ground floor (z 0) and the live bake is unmeasured."* **The live bake
is now measured, at the correct radius, in the tower's own world.** The
280-vs-0 disagreement was the recorded *band* being the navmesh's own bounds
(`RecastNavMesh` bmin z 280 / bmax z 2210 per the roster) rather than the level's — those
are different things.

**Agent values, re-read today** (`DefaultEngine.ini`, **898 lines** by `ReadAllLines`):

| line | content |
|---|---|
| `:848` | `bForceRebuildOnLoad=True` |
| `:850` | `[/Script/NavigationSystem.NavigationSystemV1]` |
| `:895` | `!SupportedAgents=ClearArray` |
| `:896` | `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…,bCanCrouch=False,bCanJump=False,bCanWalk=True,bCanSwim=False,bCanFly=False)` |
| `:801` / `:804` | `AgentRadius=44.000000` / `AgentMaxSlope=44.000000` (RecastNavMesh section) |

**`bCanJump=False` confirmed at `:896`.** Values are correct and match `BP_Threat`'s
capsule (`GNThreat.cpp:582` `InitCapsuleSize(44.0f, 96.0f)`).

### 8.2 What the volume resolves to — and its arithmetic is exact

From the roster, cross-validated at `:2907`'s sibling fields:

```
NavMeshBoundsVolume_0   loc = (0, 0, 1050)   scale = (11, 11, 24)
                        bmin = (-1100, -1100, -1350)   bmax = (1100, 1100, 3450)
```

A volume brush of half-extent 100 cm scaled `(11, 11, 24)` gives
`100 × 11 = 1100` in X and Y and `100 × 24 = 2400` in Z, centred at 1050 → **−1350 …
3450**. **All three axes exact.** (Same brush half-extent the factory lane solved at
`NavMeshBounds_Factory`; the solve reproduces here on a different map, which is the point
of re-proving it.)

### 8.3 Coverage — **vertically generous, horizontally short, and it misses the objective**

| mesh | world AABB | vs nav `X/Y ±1100` | vs nav `Z −1350…3450` |
|---|---|---|---|
| `SM_Tower_Ground` | ±4000, z −11…11 | ⚠ **overhangs ±2900 cm** | inside |
| `SM_TowerPumpHall` | ±580/520, z −20…276 | inside | inside |
| `SM_TowerShaft` | ±500, z 270…1600 | inside | inside |
| `SM_TowerDecks` | ±503, z 240…1721 | inside | inside |
| `SM_Tower_Tank` | ±348, z 1712…1960 | inside | inside |
| `SM_TowerRoofDeck` | ±440, z 1960…2170 | inside | inside |
| `SM_TowerFinial` | ±130, z 2160…2200 | inside | inside |
| `SM_TowerLadder` | ±37, z 0…420 | inside | inside |
| `SM_TowerBridge` | **x 437…2644**, z 1894…2163 | ⚠ **overhangs −1537 / +1544 cm** | inside |
| **`SM_TowerWindow`** | **x 2610…2692**, z 1964…2230 | ⛔ **FULLY OUTSIDE** | inside |

- **Vertically the volume is generous**: it spans 4 800 cm against a 2 252 cm tower, with
  **1 220 cm to spare above the finial**. The tower's height is not the nav's problem.
- **Horizontally it is a 22 × 22 m box** around a tower standing on an **80 × 80 m**
  ground plate. The yard, the plinth apron and 2 900 cm of ground on every side are
  unnaved.
- ⛔ **`SM_TowerWindow` — the GDD's objective, `«пролизть в окно сушильного цеха»` — is
  1 510 cm outside the navmesh in +X.** `TargetPoint_7`/`TP_Z7` at `(2400, 0, 1980)`,
  which marks it, is outside too. **The volume stops at x = +1100 and the thing the
  player is supposed to reach is at x = +2610.**

### 8.4 ⛔ But the coverage question is the wrong question: **the four decks are four islands**

Even granting perfect coverage, the nav agent cannot cross the tower:

| | |
|---|---|
| deck-to-deck rise | **400 cm** |
| `AgentStepHeight` | **45 cm** — the pitch is **8.9×** the step |
| `bCanJump` | **False** |
| ladder clear width | **73.9 cm** vs agent diameter **88 cm** → `ladder_can_host_agent: false` |
| max rise across **105** measured links | **40 cm** |

**So Grandpa lives on the Z0 island and the player, if they could climb, would be on
Z1–Z4 — four separate islands above him.** `CHASE_2` is *designed* around him following
the player up (`GrandpaNightGameMode.cpp:116` *"Stalk, NOT Charge = he climbs a ladder
behind you"*), and the geometry gives him no route to do it.

⚠ **One contradiction I could not resolve, reported rather than smoothed over:** the
same log's move requests carry `dest=(-2939,-1886,-20)` and the threat is logged at
`(-1930,-2107,76)` — **both outside ±1100**. Either the volume is larger now than the
29.09 roster records, or those were requests the navmesh could not satisfy. **The
roster is 5 days and 51 844 B stale; the volume's current extent is `UNVERIFIED`.** What
is *not* stale is §8.4's arithmetic, which does not depend on the volume's size at all.

### 8.5 What I deliberately did not do

Per the brief, recorded so silence is not mistaken for a clean bill of health:

- **`line_trace_single`** — not called. Returns null 0/5 in the park; `impact_normal.z`
  and floor height are unverifiable through it.
- **`find_path_to_location_synchronously`** — not called. Links 0/840 in the park; any
  island count derived from it is an artefact (this produced the phantom `ISLANDS=418`).
- **`project_point_to_navigation`** — not called. `query_extent` defaults to `(0,0,0)`
  and a zero extent matches nothing, which produced the phantom
  `histogram={"no-floor":1681}`.
- **Light intensity and colour** — read from the 02.10 census and the 02.10 lighting
  script, not from the blob.
- **Reverb payloads** (effect, volume, fade, RT60) — ledger-only; §7.2.

---

## 9. What the tower actually needs — ranked

By (GDD impact × confidence) ÷ effort. **The top four need no new art and no engine time.**

| # | item | why | cost |
|---|---|---|---|
| **1** | **Make the tower climbable.** Widen `SM_TowerLadder` to ≥ 88 cm clear, or author stairs/ramps between the four decks, or add a climb verb to `GNCharacter`. Right now a 22 m building with four floors has no route between any two of them. | **The phase is a climb.** `GDD.md:204` opens *"Механика высоты"* and `CHASE_2`'s success gate *is* a 1960 cm climb. Nothing else in the phase matters until this exists | **The single blocking item.** Either an art edit (ladder width) or a C++ verb. ✅ **`Research\climb_mechanic_spec_2026-10-04.md` (879 lines, today 12:23) has already costed three routes and re-derives the same 45 cm step and 117.55 cm apex from source — read it before designing anything** |
| **2** | **Extend `NavMeshBoundsVolume_0` in +X to cover the shop window** — from ±1100 to at least ±3000. | `GDD.md:204`'s objective *is* the window, and it is 1 510 cm outside the navmesh. Even with a climb, the last 15 m of the phase is unnaved | One transform |
| **3** | **Fix the pawn spawn.** In PIE the player stood at `(0,554,62)` for an entire session — **neither** authored start (`(300,350,0)`, `(0,400,90)`) — and never moved. | The tower has never actually been played, so no climb fix can be validated until this is | Needs an editor lane |
| **4** | **Re-capture the tower** to close the luminance gate (136–141 vs ~20–40) after the 02.10 hue + post-process change. | The 02.10 lighting pass is `UNVERIFIED` and was measured *before* itself | Needs an editor lane |
| **5** | **Author the two missing GDD mechanics**: the height↔loudness coupling (*«чем выше Игнат, тем тише он для Деда»*) and the metal ladder creak (*«металл выдаёт скрипом»*). | Both are named in the same sentence as the phase's identity, and neither exists | C++ + audio |
| **6** | **Couple footstep audio to the decking** (*«его шаги отзываются в железных настилах»*). | Named in the phase's first line; no surface parameter reaches `ReportNoiseEvent` | C++ + audio |
| **7** | **Add railings**, or accept a 22 m climb with none. | Design latitude, not a GDD item — but at this height it is a playability question | New art |
| **8** | **Resolve the nav-volume contradiction** in §8.4 and re-measure the volume. | The roster is 5 days / 51 844 B stale and conflicts with observed threat positions | Needs an editor lane |
| **9** | **Verify the GameMode accepts the second `PlayerStart_1`.** | The park's equivalent took two sessions to settle | Needs an editor lane |
| **10** | **Decide whether `TZ_Shaft` splits** into per-deck zones once the climb works. | One 1481 cm zone cannot express four rooms | C++ |
| 11 | Fix `SM_Tower_ShaftShell` V1/V2 duplication. | Two generations on disk; V2 is referenced | Text + delete |

---

## 10. The single highest-impact missing item

> **The tower cannot be climbed.**

`L_TowerNight` is a **108-actor, zero-greybox, 2 252 cm** structure with **four decks on
an exact 400 cm pitch**, a dressed water tank with valve gear, a 22 m bridge, a
glazed emissive shop window, **13 lights against ~13 lamps**, three reverb zones with
their centres confirmed to the centimetre, and a navmesh volume that covers its full
height with 1 220 cm to spare. **On every axis of build quality it is at least as
complete as the factory.**

It fails on the one thing the phase is *for*. `GDD.md:204` — the actual tower section,
`§9`, which the brief mis-cited as `:79` — opens **«Механика высоты»** and closes
**«Цель: пролизть в окно сушильного цеха»**. The measured chain is:

- a **400 cm** deck pitch, against `AgentStepHeight` **45** and `bCanJump=False`
  (`DefaultEngine.ini:896`)
- a ladder **73.9 × 70.0 cm** against an **88 cm** agent — `ladder_can_host_agent: false`
- a walk-jump apex of **117.6 cm** against that 400 cm — short by **284 cm**, with
  `GDD.md:232`'s *«Игнат прыгает по настилам»* unsatisfiable
- a player jump arc of **0.0 cm** — *«падение = смерть»* with no way to fall *from*
- **max rise across 105 measured links: 40 cm.** **Six** of fifteen island gaps exceed
  the jump, worst shortfall **274.4 cm**
- **no climb verb in 74 source files** — `GNCharacter`, the pawn, has none

And the consequence is already written into the code: `GrandpaNightGameMode.cpp:226`
sets `Tower.EscapeHeightCm = 1960.0f`, which §3.2 shows is exactly the top of the
ladder. **CHASE_2's win condition is a climb no player can perform**, so the beat can
only ever end `Timeout`, `Captured` or `LosesHim` — and a real PIE run did precisely
that (`_staging\pie_L_TowerNight.log:3484`, `outcome=LosesHim elapsed=18.00s of 26.0s`).

**Why this one and not the nav volume or the pawn spawn:** the volume and the spawn are
one-line fixes and item 2 and 3 in §9 cover them. Widening the ladder from 74 cm to 88 cm
is also nearly one edit — but until *something* crosses a deck, the tower is four
isolated floors, `GDD.md`'s height mechanic has no variable, `CHASE_2` is unwinnable, and
Phase 3 has no traversal. **Everything else on this list is polish on a level that
cannot be entered.**

---

## 11. Corrections to existing project documents

Findings from this lane that contradict a currently-cited claim. None is a defect in the
product; all are stale or wrong pointers.

1. **AGENTS.md §4 — the tower's file size.** It carries `219 482 B`; measured today
   **219 867 B** (mtime 02.10.2026 17:19:22). 385 B low, from the second PlayerStart.
2. **AGENTS.md §2.4 — "Tower is `UNVERIFIED` in both directions."** ⛔ **Refuted.**
   `_staging\pie_L_TowerNight.log:2907` carries a live bake at `agent radius 44.0` in the
   tower's own world. The "recorded bake band (z 280..2210) disagrees with the ground
   floor (z 0)" is a **category error**: 280/2210 is the *navmesh's* bounds
   (`RecastNavMesh` bmin/bmax), not the *level's*. **The tower bakes.**
3. **AGENTS.md §2.5 / the brief — `GDD.md:79` is not the tower.** `:79` is §1's phase
   list where Phase 3 is «Утро» in the factory. The tower is **`GDD.md:202-204`, §9**.
4. **AGENTS.md §2.5 / the brief — "zero hits for `Ladder|Climb`."** ⛔ **Refuted as a
   count:** 124 and 42 occurrences across 8 files each. The *conclusion* (no climb
   mechanic) survives, because every hit is a search-radius ladder or the
   `TowerClimb` beat enum — §3.5.
5. **The GDD contradicts itself on phase count.** §1 (`:77-79`) has **three** phases
   ending at dawn-in-the-factory; §9 and §10 add **Фаза 3 «ВОДОКАЧКА»** and
   **Фаза 4 «ДОМ» (новая, финал)** and relocate the ending to Home's entrance. **§1's
   list is stale against §9/§10**, and the finale location — which
   `factory_audit_2026-10-04.md:486` has had open as *"LO's call"* since 28.09 — is
   **already answered in writing at `GDD.md:208`**. Worth confirming with LO rather than
   re-deciding.
6. **`build_tower_umap.py:78`** records `SM_TowerServiceSlot` local Z as `-177.99..0.01`;
   the `.obj` on disk measures **`-294.99..-116.99`**, and the flood bands at
   z −221.99 / −200.99 / −186.99 agree with the file, not the docstring. **The docstring
   is stale.** (Every other bound in that block — `:67`, `:69`, `:70`, `:71` — I measured
   and they are **exact**.)
7. **`author_audio_zones_ledger.json` is 3 days 21 hours older than the map** (29.09
   20:31 vs 02.10 17:19). Its *geometry* is confirmed current by decode; its *reverb
   payloads* are not — §7.2.
8. **`reverb_rain_wind_gap_2026-10-04.md:71` lists the tower as `**3**` reverb zones
   with `2 - Tower_Hall, Tower_Shaft`.** Measured: **3 zones, 2 distinct effects**, with
   **`TZ_DeckRing` sharing `RE_GN_Tower_Shaft`** — so the count of *zones* is 3 and the
   count of *effects* is 2, and that is correct as written. Noted only because "2" and
   "3" appear in the same cell.

---

## 12. Method, reproducibility, and what is not proven

**Written, read-only, nothing modified.** One file created: this one. No build, no test
run, no editor, no `.uasset`/`.umap` read as anything but bytes. The map was read at the
start and re-read at the end of the session, byte-identical.

Counting rules honoured: `rg` **not** used (not installed); every line count via
`[System.IO.File]::ReadAllLines`, never `Measure-Object -Line`; `.umap`/`.uasset` read as
bytes throughout; `find_actors(name=…)` **never used** for any count.

**Proved on known-positive controls before use:**

| claim | control | result |
|---|---|---|
| name table at `0x29E`, 357 entries | unique non-empty maximum; decoded count == header `int32` at `0x18D` | ✅ |
| `Size` at `+44`, value at `+49` | measured `0x18`=24 and a 185.0 double at exactly `+49`; stride Loc→Rot = **73** | ✅ |
| 94 `RelativeLocation` tags | 94/94 three finite doubles; 94/94 successor-FName in range | ✅ |
| **transform pairing** | **`tower_rows_flat.txt`: 33/33 roster locations reproduced exactly; 21 further sit at identity** | ✅ |
| ordinal constant | `k=+0` beats runner-up `k=−3` on 5 independent controls incl. fractional `980.5` | ✅ |
| **108 actors** | vs `verify_L_TowerNight.json`: 107 + a **predicted** second PlayerStart; every other class exact | ✅ |
| 0 basic shapes | `Game` 646/646, `StaticMesh` 384/646, `Tower` 54/646, `L_TowerNight` 1/646 | ✅ |
| scale regime | park metre meshes `120.00`/`8.12` vs factory cm `12000.00`; `Tower_Decks` world Z 1481.0 == obj span 1481.00 | ✅ |
| **rejected:** float-bit-pattern scale probe | `1.0`/`100.0` frequent in all four maps | ❌ discarded, not used |
| **rejected:** `Cube` as a greybox marker | 395/646 files — non-discriminating substring | ❌ discarded |
| **rejected:** export-table grid | 40-byte stride found at `0x418B`, no clean grid; mesh refs are imports, `ObjectProperty` probe 0/77 | ❌ dead end, recorded |

**Marked `UNVERIFIED` rather than guessed:**

- the current `NavMeshBoundsVolume_0` extent (roster is 5 days / 51 844 B stale, and it
  conflicts with observed threat positions in §8.4)
- reverb **payloads** — effect, volume, fade, RT60 (ledger-only)
- whether the 02.10 hue + post-process change moved the tower off 136–141 mean luminance
- whether rain audio is bound to the tower's roof deck (I did not trace the play map)
- light↔lamp pairing
- whether the GameMode accepts `PlayerStart_1`
- whether `SM_Tower_ShaftShell` V1 is orphaned
- label→transform for the **57 mesh actors added between 29.09 and 02.10** — they are in
  the census and the label table, and their locations are decoded, but no control exists
  to pair them, so they are reported as `UNASSIGNED` rather than inferred

**Instruments tried and rejected, recorded so they are not retried:** the hardcoded
package-header walk; longest-run scoring on name-table *length* rather than non-empty
names; the export table by 40-byte grid; mesh references via `ObjectProperty` (meshes are
imports, not exports); and the two scale probes above.