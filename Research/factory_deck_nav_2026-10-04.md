# `L_FactoryNight` — the deck, the navmesh, and the hood gap

**Date:** 2026-10-04
**Lane:** read-only + one new generator script. **No build, no editor, no `.uasset`, no
`.umap` touched. Nothing committed.**
**Files written:** this one, and two comment/dead-code repairs to
`_staging\build\gen_factory_floor2.py` (see §1.2).
**Target:** `Content\GrandpaNight\Maps\L_FactoryNight.umap`, **445 803 B**, magic
`0x9E2A83C1` = `PACKAGE_FILE_TAG_UE5` at byte 0 — read as bytes only, never parsed by
the editor.

**The three headlines.**

1. **The generator script already exists, is complete, and passes.** `CONTRACT PASS`,
   exit 0, seven meshes, 1 620 triangles.
2. ⛔ **The brief's navmesh premise is refuted by arithmetic. The deck at 520 cm is
   inside the nav volume with 580 cm to spare** — not "barely clearing" it. And because
   the plan already authors a **42.0° stair**, *neither* the player *nor* the antagonist
   needs a climb verb. The prior report's headline "**(a) is blocked on a mechanic that
   does not exist**" is **wrong**, and it was the reason this was recommended as blocked.
3. ⛔ **All eight shelf/rack actors are clear of every deck band.** "The 10 shelf actors
   must move out from under the gallery" is **refuted** — measured, per actor, below.

---

## 0. Corrections to the brief, and to the prior report

Both were checked against the bytes rather than accepted. **Neither side was right
about the property-tag layout**, because there are two layouts and each document cited
only one.

| claim | source | verdict |
|---|---|---|
| `Size` @ tag+**20**, `Flags` @ +24, value @ **+25** | brief | ✅ **correct for `StrProperty` only** — 229/229 `ActorLabel` values decode printable NUL-terminated at +25; **0/229** at +29 and at +49 |
| `Size` @ +44, value @ **+49** | prior report | ✅ **correct for the struct properties that carry transforms** — `Size@+44` histogram = `{24: 222}` for **222/222**, successor-FName valid **222/222**, stride **73** |
| "a prior note said +44/+49 and was **wrong by 24 bytes**" | brief | ⛔ **REFUTED as applied to transforms.** The 24 bytes are `StructName` FName (8) + a **16-byte package GUID** (16). Reading `RelativeLocation` at +25 gives **0/222**; at +49 gives **222/222** |
| prior report: "`StrProperty` … value at **+29**, 229/229 printable" | prior report | ⛔ **REFUTED.** +29 gives **0/229**. Its 229/229 was correct; its stated offset was not |
| pairing constant `k = −5` | prior report | ✅ **re-solved independently, exact on both controls** |
| `GNThreat.cpp` `JumpZVelocity = 0.0f` at `:694`, then `:848` | brief | ⛔ **both wrong. It is `:878`.** File is 2 146 lines |
| "10 shelf actors must move out from under the gallery" | prior report §2.6 | ⛔ **REFUTED — 0 of 8 are under any band** (§2.5) |
| "no climb verb: **ZERO** hits" | prior report §5.6 | ⚠ **imprecise.** **3 hits, all comments** (`:97`, `:101`, `:1425`); **0 code**. The conclusion holds; the count did not |
| Nav volume spans z −400…600, "barely clears" | brief | ⛔ **REFUTED — it spans −900…+1100** (§3) |

### 0.1 The two tag layouts, measured

Established by hexdumping a tag rather than by reading the engine, because a wrong
offset read 24 bytes of the *next* tag's header and the "finite doubles" test passes
anyway — this report's own first probe returned `222/222 finite` at **sixteen different
offsets**, because zero-filled payload neighbourhoods all decode as `0.0`. **The
"does it decode to a finite double" test is not an instrument here.** The instruments
that work are `Size` consistency and a solved control.

`RelativeLocation` at `0x429B4`, verbatim:

```
+0   int32 152  -> RelativeLocation      (FName index; +4 = number 0)
+8   int32 177  -> StructProperty         (FName index; +12 = number 0)
+16  int32 1    -> ArrayIndex
+20  int32 186  -> Vector                 (StructName FName; +24 = number 0)
+28  16 bytes   -> package GUID, all zero
+44  int32 24   -> Size
+48  uint8 0x08 -> PropertyFlags
+49  3 doubles -> value
```

`Size@+44` = 24 for **222/222** tags whose `StructName@+20` is `Vector`. The next tag
begins at `+49 + 24 = +73`, and at `+73` the bytes are `9A 00 00 00` = **154 =
`RelativeScale3D`** — one stride, confirmed. Decoding that tag's payload gives
`(0, 0, 450)` for Z, and reading the 222 payloads at `+49` gives **222/222 finite
in-extent triples** with **222/222** valid successor FNames.

`ActorLabel` is a `StrProperty` with **no** `StructName` and **no** GUID: `Size@+20`,
value `@+25`, and `Size == 4 + strlen + 1` holds **229/229**.

> ⛔ **So the 24-byte offset is real, and it is a property of the property class, not of
> the prior note.** A single layout for both classes does not exist.

### 0.2 `k = −5`, solved against two controls, not assumed

An actor and its root component are separate exports, so pairing is ordinal. Every `k`
from −80 to +80 was tried. Only `k = −5` puts **both** controls where an independent
record says they are:

| control | label # | decoded @ k=−5 | independent record |
|---|---|---|---|
| `NavMeshBounds_Factory` | **7** | `(0.0, 0.0, 100.0)` | `fix_navmesh.py:918` `((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0))` |
| `PS_Ignat` | **8** | `(−5600.0, 5600.0, 96.0)` | `fix_navmesh.py:923` `"threat": (-5600.0, 5600.0, 96.0)` |

**The scale is the strong control**, and it is on the same actor:
`NavMeshBounds_Factory`'s `RelativeScale3D` sits at exactly `+73` from its
`RelativeLocation` (`0x42B9C` → `0x42BE5`) and decodes **`(62, 62, 10)`**. With the
default brush half-extent of 100 cm, `100 × (62,62,10)` = `6200/6200/1000` — **`fix_navmesh.py:918`'s three numbers exactly.**

The neighbourhood is unmistakably garbage, which is what makes `k = −5` a solution and
not a coincidence:

```
k= -6   (0,0,210)            (0,0,100)
k= -5   (0,0,100)  <==       (-5600,5600,96)  <==   both exact
k= -4   (-5600,5600,96)      (2100,-2100,200)
k= +1   (989.949, 989.949, 700)      k=+17  (-2600, 2600, 1502.808)
k=+57   (-9300,-6700,0)      k=+58  (5900,-3200,0)
```

**Control first, on the instrument itself:** the name table is **404 entries** at
`0x2A0 … 0x33FC`, walked forward with entry layout `[uint32 hash][int32 len][bytes
incl. NUL]`, entry 0 = `/Engine/EditorResources/LightIcons/S_LightError` with
`len = 0x30 = 48 = strlen+1`. In that same sweep, before any zero was trusted:
`leather` = **2**, `Ladder` = **6**. Only then were the zeros believed:
`Dry`/`Drying`/`Second`/`Upper`/`Catwalk`/`Mezzan`/`Stair`/`Railing`/`Balustrade`/
`Deck`/`Platform`/`Walkway` = **0 each**.

⛔ **A negative the prior report got backwards:** `NavMeshBounds_Factory`, `PS_Ignat`,
`Ladder_1`, `Ladder_2` and all four `AAA_*` ladder labels are **absent from the name
table** (0 hits). `ActorLabel` is name-table entry **7** *itself*. The labels live as
raw FString **values**, so the prior report's "label #7 = `NavMeshBounds_Factory`" and
"name entry 7 = `ActorLabel`" are two different sequences that happen to share a number.
The label enumeration is nonetheless **correct** — see §1.1.

---

## 1. `gen_factory_floor2.py` — verified, complete, two repairs

### 1.1 It already exists and it is the whole thing

**It exists.** `_staging\build\gen_factory_floor2.py`, **900 lines, 41 130 B**, SHA256
`6E6B84B88D91A84F1E5A4A0B01A8FB72F858F2BBB687635894F562CF9BD5DF47` at first read.
It matches the prior report's §4 headline exactly (7 meshes, 1 620 tris).

**It is complete and correct.** Run read-only with `--check` this session:

```
asset                            usemtl   vt/f    v/f  vt=3f  idx   degen   mindist    s1
SM_FactoryFloor2_Deck                 1      3      3   True   True      0    0.0128     1
SM_FactoryFloor2_Joist                1      3      3   True   True      0    0.0129     1
SM_FactoryFloor2_Beam                 1      3      3   True   True      0    0.0129     1
SM_FactoryFloor2_Column               1      3      3   True   True      0    0.0129     1
SM_FactoryFloor2_Railing              1      3      3   True   True      0    0.0129     1
SM_FactoryFloor2_Stair                1      3      3   True   True      0    0.0129     1
SM_FactoryFloor2_DryPartition         1      3      3   True   True      0    0.0129     1

CONTRACT PASS   exit 0
```

Every importer-contract clause holds, and each is **re-read from the written file**
(`audit_obj`, `:488-544`), not from the in-memory mesh: one `usemtl`; `vt == 3f`; `v == 3f`;
the k-th face's `vt` index **is** the k-th face's own `v` index; zero degenerate faces;
minimum vertex separation **0.0128–0.0129 cm** ≥ the 0.013 floor minus float rounding;
`s == ["1"]`.

**The `get_bounds`/`get_triangle_count` staleness trap is handled correctly and the
script is honest about it.** `:54-59` states that the stale-read problem is the
*importer's* to solve — import under a fresh run-stamped name, verify, then move — and
that this script's contribution is to make **the file's own counts authoritative**.
It does not pretend to import, and it touches no `.uasset`.

**Units are right and stated in the header:** `:25-29` — the OBJ importer maps
`(x,y,z) → (x,−y,z)`, so the file is authored **Z-up with no swap**, the factory is in
the **centimetre regime at actor scale 1**, and only four meshes in the project are
metres-at-scale-100, none of them here. It matches `gen_factory.py:3-6`, which I re-read:
*«the OBJ importer treats 1 file unit as 1 UE unit = a centimetre, so world_cm =
file_span * actor_scale. Everything here is therefore authored in CENTIMETRES and placed
with actor scale 1.»* Import uniform scale **1.0**, printed in the manifest.

### 1.2 The two repairs, both provably geometry-neutral

| line | defect | repair |
|---|---|---|
| `:509-511` | a dead `if … : pass` block that computed a face-index check and then **discarded it** — the three lines below it already set `idx_ok` correctly | removed the dead block |
| `:92` | cited `GrandpaNightGameMode.cpp:164-165` for the player capsule | corrected to **`GNCharacter.cpp:43` `InitCapsuleSize(34.0f, 82.0f)`** |

**Proof of neutrality:** a comment and an expression with no side effects cannot change an
emitted byte. Re-ran `--check` after both edits → **`CONTRACT PASS`, exit 0**, and the
seven `.obj` files still carry their pre-edit timestamps **04.10.2026 11:44:03**. Script
is now 897 lines.

> ⛔ **A third citation defect I did NOT repair, because the file is not mine to change
> and the user should know:** `GrandpaNightGameMode.cpp:164` cites the capsule as
> *«`GNCharacter.cpp:42`, InitCapsuleSize(34, 82)»*. It is on **line 43**. One line, in a
> comment, in a file this lane does not own.

---

## 2. The deck layout, dimensioned

### 2.1 The seven ladder actors — all seven re-read independently

All at **z = 0**, all from my own byte read at `k = −5`:

| label # | ActorLabel | X | Y | Z | asset family |
|---|---|---|---|---|---|
| **120** | `AAA_ladder_sectioned_01_00` | **+60** | −6140 | 0 | `SM_FacAAA_ladder_sectioned_01` |
| **123** | `AAA_wooden_ladder_02_00` | **+60** | −5660 | 0 | `SM_FacAAA_wooden_ladder_02` |
| **122** | `AAA_ladder_sectioned_01_01` | **+60** | −4740 | 0 | `SM_FacAAA_ladder_sectioned_01` |
| **124** | `AAA_wooden_ladder_02_01` | **+60** | −3820 | 0 | `SM_FacAAA_wooden_ladder_02` |
| **160** | `Ladder_1` | −5200 | +2200 | 0 | `SM_wooden_ladder` |
| **162** | `Ladder_2` | −5200 | −2200 | 0 | `SM_wooden_ladder` |
| **71** | `AAA_modular_fire_escape_00` | +5900 | −3200 | 0 | `SM_FacAAA_modular_fire_escape` |

**Seven, not eight — confirmed.** `SM_wooden_ladder` appears twice in the name table
(the `/Game/…` path and the bare name) and **no actor carries that label**; the two
actors using the asset are `Ladder_1`/`Ladder_2`. A sweep of all 229 labels for
`adder`/`escape` returns **exactly these seven**.

**Four share `x = +60` to the centimetre**, at **480 / 920 / 920 cm** spacing. Two of
those spacings are the ceiling-rib pitch: `SM_Ceiling_00…12` decode to `x = 0`,
`y = −5520 … +5520` on an exact **920 cm** step, all at **z = 900.00**. So `x = 0` is an
existing service axis — ceiling ribs at `x = 0`, `AAA_industrial_pipe_lamp_00`
`(0, −5400, 580)` and `_01` `(0, −4480, 580)` also on it — and the ladders were put on
the **east edge** of it. **That is the deck's east edge, not near it.**

### 2.2 Envelope and vertical structure, re-measured

| what | measured | source |
|---|---|---|
| `SM_Wall_N` / `_S` / `_W` / `_E` | `(0,−6000,0)` `(0,+6000,0)` `(−6000,0,0)` `(+6000,0,0)` | my byte read, labels 44/55/66/77 |
| clear interior | **11 923.2 × 11 923.2 cm** | 11 961.6 − 76.83/2 |
| ceiling soffit | **900** | 13 × `SM_Ceiling_*` all `z = 900.00`; `gen_factory.py:264` uses `height` |
| window band | **648 … 855 cm** | `gen_factory.py:264` `height * 0.72` … `height * 0.95` of 900 |
| 25 ducts | `z = 780.00`, 5×5 on `x,y ∈ {−4000…4000}` step 2000 | labels 177–201 |
| 4 pillars | `(±3000, ±3000)`, z 0 | labels 147/148/149/151 |
| 12 machines | `x = ±1400`, `y ∈ {+1200, −1400, −4000}` + `(±2600,±2600)` + `(0,±4600)` | labels 88…210 |

### 2.3 Floor-to-floor: 520 cm, and the arithmetic

```
  900.0   ceiling soffit                     MEASURED
 -520.0   DECK TOP                           <-- the number
 =380.0   clear headroom   vs agent 192 -> 188 slack   vs player 164 -> 216 slack

  520.0  deck top
   -8.0  plate   -> 512
  -22.0  joists  -> 490
  -60.0  beams   -> 430   BEAM SOFFIT = governing
  = 90.0 cm total build-up under the walking surface
```

| floor-to-floor | beam soffit | vs machine **354** | eye at +160 | vs window **648…855** | verdict |
|---|---|---|---|---|---|
| 430 | 340 | **−14 — machines do NOT fit** | 590 | 58 cm below sill | ✗ |
| 460 | 390 | +36 | 620 | **28 cm below sill** | ✗ |
| **520** | **430** | **+76** | **680** | **32 above sill, 175 below head** | ✓ |

Machine 354 from `author_factory_materials.py:190`, shelf 600 from `:191` — both in the
centimetre regime. 520 is confirmed and is the smallest value satisfying both
constraints.

### 2.4 The footprint and its transforms

Interior half-span `HALL_HALF = 5961.6`.

| band | X range | Y range | plan | m² | serves |
|---|---|---|---|---|---|
| **A — drying gallery** | −2400 … **+60** | −5961.6 … −3400 | 2460.0 × 2561.6 | **630.2** | all four `x=+60` ladders |
| **B-N — west gallery** | −5961.6 … −4560 | −4560 … −440 | 1401.6 × 4120.0 | **577.5** | `Ladder_2` (−5200,−2200) |
| **B-S — west gallery** | −5961.6 … −4560 | +440 … +4560 | 1401.6 × 4120.0 | **577.5** | `Ladder_1` (−5200,+2200) |
| **C — east landing** | +4560 … +5961.6 | −3900 … −2500 | 1401.6 × 1400.0 | **196.2** | fire escape (+5900,−3200) |
| **AB — link** | −4560 … −2400 | −4100 … −3400 | 2160.0 × 700.0 | **151.2** | A ↔ B |
| **AC — link** | +60 … +4560 | −3900 … −3400 | 4500.0 × 500.0 | **225.0** | A ↔ C |
| | | | | **2 357.5** | of **14 216.3 m²** = **16.58 % decked** |

**83.4 % of the hall floor stays open to the full 9 m volume.** Band B is split by an
880 cm light-well at `y ∈ (−440, +440)` so it reads as two landings, not one 91 m
corridor.

**Actor transforms — one deck actor, then tiles:**

| mesh | actor location | rotation | scale | count |
|---|---|---|---|---|
| `SM_FactoryFloor2_Deck` | **`(0, 0, 520)`** | yaw 0 | 1.0 | **1** (all 6 bands + stair hole) |
| `SM_FactoryFloor2_Beam` | per beam line, **z 520** | yaw 0 | 1.0 | 5 lines × ~4 bays on A, plus B and C |
| `SM_FactoryFloor2_Joist` | per **90 cm** along X | yaw 0 | 1.0 | tiles along +Y |
| `SM_FactoryFloor2_Column` | **x −120**, y ∈ {−5310, −4660, −4010, −3400}, **z 520** | yaw 0 | 1.0 | **4** |
| `SM_FactoryFloor2_Railing` | per **200 cm** on every open edge | yaw 0/90 | 1.0 | ≈183 modules |
| `SM_FactoryFloor2_Stair` | **`(−1422.5, −5290, 520)`** | yaw 0 | 1.0 | **1** |
| `SM_FactoryFloor2_DryPartition` | **y ∈ {−5310, −4660, −4010}**, **z 520** | yaw 0 | 1.0 | **3** |

**Deck local space:** XY is world XY, **z = 0 IS the walking surface**, the structure
hangs into negative z. One actor places the whole deck at `(0,0,520)`.

**Beams and joists.** Primary beams run along **X**; joists run along **Y**. Band A is
2 460 cm (x) × 2 561.6 cm (y), so the short dimension is x and beams span x onto the
y-lines: **5 primary beams** at **y = −5961.6, −5310, −4660, −4010, −3400** — 650 cm
centres, each 2 460 cm, 60 cm deep. Joists span y between them: 650 cm clear, 22 cm
deep, 12 cm wide, **90 cm centres**. The north line bears on the wall.

**Columns at `x = −120`, not `x = +60`** — 140 cm in from the east edge, clear of the
ladder line, so the four ladder heads arrive on a clean strip. 20 × 20 cm box section,
z 0 → 430, **430 cm tall**, with base and cap plates.

**Stair — 600 × 220 cm hole, `x ∈ [−2000, −1422.5]`, `y ∈ [−5400, −5180]`:**

```
  rise  520.0 cm   14 risers × 37.1429 cm   <= AgentStepHeight 45.000  margin 7.8571 cm
  run   577.5 cm   14 goings × 41.2513 cm
  pitch atan(37.1429 / 41.2513) = 42.0000°  <= agent_max_slope 44      margin 2.0000°
  head (first nosing) (-1422.5, -5290, 520)   descending in -X
  foot  on the slab  (-2000.0, -5290, 0)
```

`AgentStepHeight=45.000000` and the **absence** of any `agent_max_slope` line are both
from the same quoted line — `Config\DefaultEngine.ini:896`, which I re-read this session:

```
+SupportedAgents=(Name="Default",Color=(B=255,G=128,R=0,A=255),
DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000),
NavDataClass="/Script/NavigationSystem.RecastNavMesh",AgentRadius=44.000000,
AgentHeight=192.000000,AgentStepHeight=45.000000,NavWalkingSearchHeightScale=0.800000,
PreferredNavData="/Script/NavigationSystem.RecastNavMesh",bCanCrouch=False,bCanJump=False,
bCanWalk=True,bCanSwim=False,bCanFly=False)
```

So 44° is the Recast default and `:896` does not override it → 42.0° leaves 2° of margin
rather than sitting on the limit. The hole's footprint `y ∈ [−5400, −5180]` is clear of
the machines under Band A, which sit at `y = −4000` (`SM_Machine_4` (−1400,−4000),
`SM_Machine_B5` (0,−4600), `AAA_old_drill_press_00` (−1060,−4000)).

**Drying rooms — 3 partitions, 12 cm thick × 300 cm tall**, on three of the five beam
lines (`y = −5310, −4660, −4010`, free since the beams are already there), spanning
`x = −2400 … −80`, each with a **120 cm doorway at `x = −1200`** and a 210 cm door head:

| room | y range | clear depth | length |
|---|---|---|---|
| 1 | −5961.6 … −5310 | **639.6 cm** | 2 320 |
| 2 | −5310 … −4660 | **638.0 cm** | 2 320 |
| 3 | −4660 … −4010 | **638.0 cm** | 2 320 |
| 4 | −4010 … −3400 | **598.0 cm** | 2 320 |

The partitions stop **140 cm short of the east edge** (`PART_X1 = A_X1 − 140 = −80`),
leaving a continuous **140 cm catwalk spine** — `60 − (−80) = 140` — connecting all four
ladder heads. A partition running to `x = +60` would wall off the very ladders the deck
exists to serve. **The constraint solves itself.**

Unplanned bonus: the 25-duct grid at `z = 780` passes directly over Band A, so each
drying room is fed by real `SM_Duct_*` runs at `y = −4000`. That is what a drying shop
*is*.

### 2.5 ⛔ The shelves do **not** need to move — measured, per actor

The prior report's §2.6 says *"The 10 shelf actors must move out from under the
gallery."* I ran the containment test the other way: every actor at `z ≤ 200` against
every band rectangle. **All eight shelf/rack actors are clear.**

| label # | ActorLabel | position | under a band? |
|---|---|---|---|
| 145 | `SM_Shelf_NW` | (4200, 1500, 0) | **clear** — Band C starts at x +4560 |
| 146 | `SM_Shelf_SE` | (4200, −1500, 0) | **clear** |
| 211 | `SM_Shelf_B0` | (−4200, 0, 0) | **clear** — Band B ends at x −4560 |
| 212 | `SM_Shelf_B1` | (4200, 0, 0) | **clear** — and y = 0 is outside LinkAC's y −3900…−3400 |
| 218 | `AAA_steel_frame_shelves_01_00` | (−4200, −260, 0) | **clear** |
| 219 | `AAA_worn_metal_rack_00` | (−4200, −520, 0) | **clear** |
| 221 | `AAA_worn_metal_rack_01` | (4200, −520, 0) | **clear** |
| 223 | `AAA_steel_frame_shelves_01_01` | (4200, 1240, 0) | **clear** |

All eight sit at **x = ±4200**. Band C's west edge is **+4560** and Band B's east edge is
**−4560** — so every shelf is **360 cm outside** the nearest band edge, and the two links
are narrow in y and miss them all. The 600 cm-vs-430 cm soffit conflict **does not
exist**, because no shelf is under a deck.

**This also removes a cost from option (a) below**: "10 shelf actors moved" was not a cost.

### 2.6 ⛔ A conflict the prior report missed: four interior `Wall_*` inside bands B and C

| label # | ActorLabel | position | falls in |
|---|---|---|---|
| **205** | `Wall_N` | (−5900, −3000, 0) | **Band B-N** |
| **194** | `Wall_S` | (−5900, +3000, 0) | **Band B-S** |
| **152** | `Wall_E` | (+5900, −3000, 0) | **Band C** |
| **216** | `Wall_W` | (+5900, +3000, 0) | **Band C** |

These are four actors **distinct from** the four envelope walls (`SM_Wall_*` at
`±6000`), standing 61.6 cm inside them. If they carry the same 900 cm
`SM_FactoryWall_v2` mesh they pass straight through the deck plate (512–520) and the
beams (430–490). ⛔ **`UNVERIFIED`** — an actor's `Mesh` is an object-table index and
resolving it needs the export table, which is outside this lane. **It is a one-line
check in the editor and it must be done before placing the deck.**

### 2.7 The 18 actors actually under a band

Complete list, so no one is surprised at placement time. **The 354 cm machines fit under
the 430 cm soffit with 76 cm to spare and stay.**

| band | actors |
|---|---|
| A | `SM_Machine_4` (−1400,−4000) · `SM_Machine_B5` (0,−4600) · `AAA_old_drill_press_00` and `AAA_drill_press_01_00` (both at (−1060,−4000)) · `AAA_old_military_compressor_00` (−320,−4600) · `AAA_Task_01` (0,−4600, **z −60**) · **the four `x = +60` ladders, by design** |
| B-N | `Ladder_2` · `Wall_N` · `AAA_power_box_01_00` (−5700,−3090, z 190) |
| B-S | `Ladder_1` · `Wall_S` · `AAA_power_box_01_01` (−5700,+2910, z 190) |
| C | `AAA_modular_fire_escape_00` · `Wall_E` |
| AC | `AAA_portable_welding_cart_00` (1310,−3700) |

**Two incidental placement defects, noted not diagnosed:** `AAA_drill_press_01_00` and
`AAA_old_drill_press_00` occupy the **identical** position (−1060, −4000, 0); and
`AAA_Task_01` sits at **z = −60**, sunk below the floor. Separately, `Barrel_A` and
`AAA_Task_05` decode to **z = 1502.81**, 15 m up, sharing that z with the
`AAA_modular_industrial_pipes_01_*` run — small props in the roof void.

---

## 3. ⛔ The navmesh consequence — the arithmetic, and the brief's premise is wrong

### 3.1 What `NavMeshBounds_Factory` actually is

Byte-read, at `k = −5`, from label #7:

```
Location        (0.0, 0.0, 100.0)      at 0x42B9C
RelativeScale3D (62, 62, 10)           at 0x42BE5  = +73, one stride
```

Default brush half-extent **100 cm** → **half-extents** `(6200, 6200, 1000)`.

### 3.2 Those are half-extents — proved three ways

`fix_navmesh.py:918-924` is an independent record of the same volume:

```python
918:  "volume_now": ((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0)),
919:  "geom":       ((-6143.70, -6916.00, -200.00), (6916.00, 6030.00, 2700.00)),
921:  "deficits":   {"x+": 716.00, "x-": 0.00, "y+": 0.00, "y-": 716.00, "z+": 1600.00, "z-": 0.00},
```

Every deficit reproduces **only** under the half-extent reading:

```
  x+ :  6916.00 − 6200        =  716.00   ✓ matches :921
  y- :  6916.00 − 6200        =  716.00   ✓ matches :921
  z+ :  2700.00 − (100+1000)  = 1600.00   ✓ matches :921
```

The control is arithmetic that **cannot** be satisfied by the full-extent reading, and it
satisfies all three exactly.

### 3.3 The span, and the deck inside it

```
  Z extent  =  100 ± 1000  =  −900 … +1100 cm
  X extent  =  ±6200 cm    (hall inner face ±5961.6 -> 238 cm of slack)
  Y extent  =  ±6200 cm
```

| what | z | inside −900…+1100? | margin to the top |
|---|---|---|---|
| beam soffit | **430** | ✅ | 670 cm |
| deck plate bottom | **512** | ✅ | 588 cm |
| **deck top / walking surface** | **520** | ✅ | **580 cm** |
| ceiling soffit | 900 | ✅ | 200 cm |

> ⛔ **THE BRIEF'S PREMISE IS REFUTED.** *"a 1000 cm tall volume centred at z=100 spans z
> −400…600, so it barely clears"* — **no.** 1 000 is the **half**-extent, so the volume is
> **2 000 cm tall and spans −900…+1100**. Under the brief's reading the X half-extent
> would be 3 100, which does not even reach the hall's inner face at 5 961.6 — the volume
> would cover almost none of the factory, and `fix_navmesh.py:921`'s three deficits could
> not reproduce. They reproduce to the centimetre.
>
> **A 520 cm deck is covered with 580 cm to spare.** The prior report reached the same
> verdict (§5.2) and it is right. Containment was never the problem.

### 3.4 The real question is connectivity — and the stair answers it

Containment is necessary, not sufficient. The antagonists reachability chain:

| link | evidence | verdict |
|---|---|---|
| can it jump 520 cm? | `DefaultEngine.ini:896` `bCanJump=False` | ❌ |
| is the jump actually zeroed in code? | **`GNThreat.cpp:878`** `GetCharacterMovement()->JumpZVelocity = 0.0f;` | ❌ confirmed at source |
| can it climb a ladder? | a ladder is a 90° surface; Recast never walks one | ❌ |
| **is there a walkable route?** | the stair: **42.0000° ≤ 44**, riser **37.1429 ≤ 45**, headroom **380 ≥ 192** | ✅ **all three satisfied by construction** |
| can the **player** use the same stair? | `MaxStepHeight` is never set in `GNCharacter.cpp` (grep: 0 hits) → engine default **45 cm**; riser 37.1429 ≤ 45 | ✅ **no climb verb needed** |

**This is the finding that changes the recommendation.** The prior report (§5.5, §6) said
option (a) is *"blocked on a mechanic that does not exist"* and therefore roughly triples
in cost. **That is wrong**, and it was wrong because it treated the ladders as the only
vertical connection while the plan already authors a compliant stair.

**Neither party needs to climb anything.** The stairs are the navmesh link and the
player's route. The ladders become what they should have been: the *fiction*, the player's
fast way up, and the reason the deck edge sits at `x = +60`.

⛔ **What is still genuinely unproven: the stair must actually BAKE.** Its mesh needs
collision, and its 42° surface must survive rasterisation. That is a bake artefact, not a
field read — see §3.5.

### 3.5 ⛔ Acceptance design — none of the three broken instruments can be the instrument

The three tools this project has already broken, and why each is banned here:

| tool | measured failure | why it cannot decide this |
|---|---|---|
| `line_trace_single` | **`null` at 0/5** in the park, whose navmesh is 441/441 | returns `null`, not a failure — indistinguishable from "no floor" |
| `find_path_to_location_synchronously` | **links 0/840** grid-adjacent pairs in the park, where adjacency is documented 840/840 | **every island count derived from it is an artefact** — this is what produced the phantom `ISLANDS=418` for Home |
| `project_point_to_navigation` **without** `query_extent` | defaults to **`(0,0,0)`**; a zero extent matches **nothing** | returned `None` 1 681 times across three lanes and was read as "Home has no collision" |

**For the third there is a fix already in the config, re-read this session.**
`DefaultEngine.ini:896` carries
**`DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000)`** — non-zero and
asymmetric, which is exactly what stops the zero-extent trap from being hit by accident.

**So the acceptance, in order, all four bake artefacts and none a field read:**

1. **Bake log line.** `LogNavigationDataBuild: Display: RebuildAll building NavData: …
   agent radius 44.0` — the same receipt the park used. If absent, nothing below means
   anything.
2. **On-mesh %, control-first, in the SAME run with the SAME extent.** Sample a grid
   **on the deck surface** at z = 520 and call
   `project_point_to_navigation(…, query_extent=(50,50,250))`. ⛔ **Run the identical
   probe on the factory ground floor first** — it is known walkable, with 12 machines on
   it. **If the ground-floor control does not read ≈100 %, the instrument is broken and
   the deck number is discarded.** This is the rule that would have caught the 1 681 false
   readings: prove the instrument on a known-positive control **before** reading the
   unknown.
   - ⛔ **Query from z = 520, not from the floor.** This is the cross-floor trap. The
     engine already fails that projection twice — `DetourNavMeshQuery.cpp:1288-1291`
     filters on vertical offset (Recast's Y is UE's Z), and
     `PImplRecastNavMesh.cpp:2013-2015` does a per-axis box check with
     `ModifiedExtent.Z = 200 + VerticalDeviationFromGroundCompensation`, which has no
     assignment in any engine `.cpp` and no key in any ini → **0.0** → the Z slab is
     exactly **200 cm**. A goal at z = 520 is discarded before it can be scored. The
     **real** defect was never the geometry — it was that **the refusal was silent**.
3. **Island count — and the honest ceiling on it.** ⛔ **Do not derive it from
   `find_path_to_location_synchronously`**; that is the 0/840 instrument. Use the
   bake's own tile/poly counts. And state plainly: **the factory's on-mesh %, island
   count, and whether it bakes at all are `UNVERIFIED` today.** No bake artefact for
   this level exists in the project. The park's control is `ISLANDS=1` with 840/840
   adjacency — that is a *different level*.
4. **The stair specifically.** The 14-riser flight must appear as navmesh polys despite
   satisfying both agent limits. If it does not, the cause is the **mesh's collision**,
   not the sizing — because the sizing is arithmetic (§2.4).

**A negative result is only admissible if the ground-floor control in the same run reads
≈100 %.** Otherwise the zero proves the instrument, not the level.

---

## 4. ⛔ The 6.38 cm hood gap is **two** gaps, and one is worse than reported

### 4.1 The two measurements

| feature | low (cm) | high (cm) | source, re-read this session |
|---|---|---|---|
| cloak sim sheet | 3.2237 | **144.0151** | `_staging\geo\GN_CloakCloth_sim.pin.json:61-62` — `"z": [ 3.2237129570954814, 144.0151 ]` |
| cloak pin band | **129.5151** | **141.0151** | `pin.json:16-17` — `z_weight1_above: 1.410151333808899`, ×100 |
| hood | **147.4019** | 189.5648 | `GN_Hood_Rigid.obj`, 6 372 v / 12 744 f |

```
  gap 1   pin-band-top -> hood-bottom   147.4019 - 141.0151 =  6.3868 cm
  gap 2   sheet-top    -> hood-bottom   147.4019 - 144.0151 =  3.3868 cm   <-- worse
```

**Gap 2 is the one that matters**, because it is *not* a pin-band offset — the cloak's
**topmost geometry** ends at 144.0151 and the hood begins at 147.4019. For **3.3868 cm
there is literally no geometry at all**, anywhere, across the neck.

**Why no amount of simulation tuning fixes it.** The cloak's top edge **cannot move
upward at all**: `max_distance_cm(z) = (1.0 - pin_weight(z)) ** 1.5 * 60`, and
`pin_weight(z)` returns `1.0` for `z >= PIN_Z1`, so at the collar **MaxDistance = 0**,
which the solver treats as a hard pin; and
`TetherLen[i].Add(MaxD[i] * 100.0f * (1.0f - Pin[i]))` makes it **0 again** for every
`Pin[i] == 1`. All 128 pinned vertices are rigidly skinned. The hood is a **separate
rigid skinned mesh** (`o GN_Hood_Rigid`, `usemtl GN_Cloth`), not a second sim sheet.

### 4.2 ⛔ `fix_hood_apex.py` cannot close it — and the search proves it, not my reading it

`_staging\blender\fix_hood_apex.py`, **1 100 lines**. Swept all 1 100 lines.
⛔ **Control first**, in the same sweep, so the zero is earned:

| term | hits | | term | hits |
|---|---|---|---|---|
| `apex` | **59** | | `hood` | **7** |
| `cloth` | **62** | | `FIX 1` | **2** |
| `vertex_group` | **6** | | **`skirt`** | **0** |
| `1.84` | **6** | | **`hem`** | **0** |
| `1.885` | 5 | | `Skirt`/`Hem`/`SKIRT`/`HEM` | **0 / 0 / 0 / 0** |

The instrument is proven by `apex` = 59, so `skirt` = 0 and `hem` = 0 are real zeros.

**And the only vertex filter in the file is the crown.** Every z-threshold is one of
`1.80` (3×), `1.84` (6×), `1.885` (5×), `1.86` (1×) — metres, so `z > 1.84` selects
**184–189.56 cm, the top 5.6 cm of a 42.16 cm mesh**. The gap is at **140–147 cm**.
The fix paths are `:730-751` (FIX 1, `cap = [v for v in cloth_v if v.co.z > 1.84]`),
`:753-…` (FIX 2, cloth UVs — whole mesh), `:838-…` (FIX 3, verify). **There is no fourth
fix and no bottom band.** It also never imports `GN_Hood_Rigid`; it works on
`GN_Endo_v44.blend` selecting cloth **by material slot** (`:116` *"cloth is identified by
MATERIAL SLOT, not object name"*).

### 4.3 The arithmetic that would close it

Extend the hood's **skirt** downward. It is a clean vertical extension — measured
cross-sections of `GN_Hood_Rigid.obj` (12 bands of 3.51 cm):

| Band | z range (cm) | verts | width x | depth y |
|---|---|---|---|---|
| **0** | **147.40 – 150.92** | 849 | **35.70** | 17.66 |
| 3 | 157.94 – 161.46 | 632 | 35.43 | 17.83 |
| 6 | 168.48 – 172.00 | 633 | 30.82 | 15.64 |
| 9 | 179.02 – 182.54 | 263 | 21.66 | 10.50 |
| 11 | 186.05 – 189.56 | 798 | 8.94 | 5.85 |

The cloak's top ring is **17.70 cm** wide (x ∈ [−8.85, +8.85]) and **16.80 cm** deep.
The hood's band 0 is **35.70 cm** wide — **twice the cloak's collar** — so the hood
already overhangs it completely and the extension lands *outside* the cloak with no
intersection to arrange.

```
  target: hood bottom z <= 140.2 cm
  extension                        = 147.4019 - 140.2 =  7.20 cm
  overlap below the cloak's top ring = 144.0151 - 140.2 =  3.82 cm
```

7.20 cm gives **3.82 cm** of overlap below the cloak's topmost vertex — enough that
solver motion of the free cloth cannot expose the seam — while staying **10.68 cm above**
the pin band's lower edge (129.5151) so the hood does not cover the ramp. Landing exactly
on the pin-band top (141.0151) would need only 6.3868 cm but gives 3.00 cm of overlap.

**It is a fourth fix, on the bottom band, with its own assertion — e.g.
`SKIRT_TARGET_Z = 1.402` metres with `BOTTOM_BAND = 1.60` (vs the apex's 1.84), and
`assert z_after <= SKIRT_TARGET_Z, "skirt did not reach the cloak collar"`.**

### 4.4 ⚠️ The Y offset is a **separate** defect a vertical extension does **not** fix

```
  hood band 0:   y in [-1.52, +16.14] cm   centre = +7.31 cm
  cloak top ring: y in [-8.40, +8.40] cm    centre =  0.00 cm
  pin.json:11  "front": "Y"
```

The hood sits **7.31 cm forward** of the cloak's centreline, and its front lip overhangs
the cloak's front by `16.14 − 8.40 = 7.74 cm`. Extending the skirt down does nothing
about this. It may be intentional (a hood worn forward of the body axis) or an authoring
offset. **Decide it in a render** — `AGENTS.md` §4.1, native vision — and it is a
one-value change in the same script.

---

## 5. The two options for LO, honestly — ⛔ **this is LO's decision**

### 5.1 What is settled underneath both of them

* 520 cm is the only floor-to-floor that satisfies **both** the 354 cm machine clearance
  (+76) and `GDD.md:79`'s dawn-through-the-windows (eye 680 inside the 648–855 band).
  430 fails the machine by 14 cm; 460 puts the eye 28 cm **below** the sill. §2.3.
* `GDD.md:78` makes the second floor the **win condition**: *«Дожить до рассвета 6:00 на
  втором этаже сушильного цеха.»*
* The nav volume **covers** the deck with 580 cm to spare. §3.3.
* A compliant **stair** links deck to floor for **both** player and antagonist. §3.4.
* ⛔ **Both options are invisible to a player today.**
  `Config\DefaultEngine.ini:2` reads, verbatim:
  `GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`
  — **the factory is not the shipping entry point.** That is why this has stayed open.
* ⛔ **`M_Factory_*` do not exist on disk.** `Content\Art\LevelMats` holds **35** files —
  Home and Tower have their sets — and **zero** `M_Factory*` and **zero** `MPC_Factory*`.
  `author_factory_materials.py` *specifies* them; **it has never been run.** So the
  wet-floor material a puddle needs is **not available**, which is a separate blocker on
  `GDD.md:78`'s *«всё отражается в лужах и маскирует»*.

### 5.2 Option (a) — build the deck, make it the win location

**Costs.** 7 new meshes, **1 620 triangles**, authored and contract-verified (§1.1). One
editor lane to import **under fresh names**, verify, then move — because
`get_bounds`/`get_triangle_count` go stale on a reused asset path. ~183 railing modules.
3 partitions. 10 shelf moves — ⛔ **now zero, §2.5.** A re-bake plus a **first-ever
measurement** of the factory navmesh. Resolve the four interior `Wall_*` (§2.6).

**Breaks / risks.** Nothing existing — there is no second floor to break. It collides
with two pipe lamps at `(0, −5400, 580)` and `(0, −4480, 580)`, **120 cm above the deck**,
inside drying rooms 1 and 2 — raise them above 900 or accept them as in-room fittings on
the 380 cm ceiling. It duplicates a structure the **tower already has**: 6
`SM_TowerLadder` placements at a 420 cm pitch on a 400 cm pitch
(`GrandpaNightGameMode.cpp:174-179`), decks `z 240…1721`, and a **coded** tower chase —
`EscapeHeightCm = 1960.0f`, *«вертикальная погоня по башне: Дед лезет следом по
лестнице»*.

**Makes true.** `GDD.md:78`'s win condition literally. `GDD.md:79`'s dawn — the eye at
680 cm lands **inside** the window band, which is the only floor-to-floor in the
candidate set that does. `сушка` as four real rooms fed by the real duct grid. And it
gives seven deliberately-placed ladders and a fire escape a reason to exist.

### 5.3 Option (b) — move the win to the ground floor, drop the ladder fiction

**Costs.** Near-zero geometry. Decide what "the win location" *is* — the win already
resolves on the clock (`GrandpaNightGameMode.cpp:950-961`), so the location is not
load-bearing today.

**Breaks.** `GDD.md:78` verbatim, and the GDD is not an agent's to rewrite. It leaves
**seven ladder actors and a fire escape reaching nothing** — the defect
`factory_audit_2026-10-04.md:493-506` already names. Deleting the fiction means either
deleting the ladders or shipping them as unexplained geometry.

**Makes true.** That Phase 2 is completable, and nothing a player sees today breaks —
because the factory is not the entry point (§5.1).

### 5.4 Recommendation — **(a) at 520 cm**, and the blocker the prior report named is not real

⛔ **I am not deciding this.** `audio_coverage_gap_2026-09-28.md:452` already flagged it
as *"Unspecified — I did not guess. The owner's call."* Here is the evidence and a
recommendation, and the recommendation is weaker than the prior one because two of its
three cost items were fiction.

1. **The ladders are placed, not decorative.** Four share `x = +60` **to the centimetre**,
   at 480/920/920 cm, and two of those spacings are the 920 cm ceiling-rib pitch. The
   other three land on two clean landings. That is authored vertical intent.
2. **520 cm is not a preference.** 430 fails the machine clearance; 460 fails the window.
   Both by arithmetic, not taste.
3. **The 9 m hall survives.** 16.58 % decked leaves 83.4 % open to the full volume.

**What changed from the prior report, and it is the whole difference between "blocked"
and "doable":**

- ⛔ **"(a) is blocked on a mechanic that does not exist" is refuted.** The plan already
  authors a **42.0° stair** — under `agent_max_slope` 44 and `AgentStepHeight` 45 — and
  the **player** walks it too (`MaxStepHeight` is never set; the 45 cm engine default
  clears a 37.14 cm riser). **No climb verb is required by either party.** The prior
  report treated the ladders as the only vertical link while its own stair existed.
- ⛔ **"10 shelf actors moved" is refuted** — all eight are 360 cm clear of the nearest
  band edge.
- ⛔ **"The nav volume barely clears the deck" is refuted** — 580 cm of margin.

**So (a) is one decision, not two: build the deck, with its stair.** The remaining
prerequisite is *not* a mechanic but a **measurement**: the stair must bake. Until a bake
artefact exists for this level, **the factory's on-mesh %, its island count, and whether
it bakes at all remain `UNVERIFIED`** — and the acceptance in §3.5 is designed so that no
one of this project's three broken instruments can produce that verdict.

**(b) becomes the right answer only if** LO declines to author the deck *and* the stair's
bake is the one thing that fails. If the stair bakes, (a) costs seven verified meshes and
no new mechanic.

---

## 6. Method, controls, and what is `UNVERIFIED`

**Counting rules honoured:** `rg` not used; all line counts via
`[System.IO.File]::ReadAllLines` (never `Measure-Object -Line`, which skips blank lines);
the `.umap` read as bytes throughout; **no `find_actors(name=…)` anywhere** — it filters
on LABEL and has lied about PlayerStart counts.

**Controls run before any claim was trusted:**

| claim | control | result |
|---|---|---|
| name-table instrument | `leather` = 2, `Ladder` = 6 in the same sweep | ✅ zeros earned |
| name table = 404 entries at 0x2A0…0x33FC | walked forward with the measured entry layout; ends exactly on `WorldThumbnailInfo` | ✅ |
| 229 `ActorLabel` values | 229 `ActorLabel` FName occurrences; **229/229** printable NUL-terminated at +25; **0/229** at +29 and +49 | ✅ layout is class-dependent |
| struct tag layout | `Size@+44` = `{24: 222}` for **222/222**; successor-FName valid **222/222**; stride **73** confirmed by a `RelativeScale3D` FName at exactly `+73` | ✅ |
| `k = −5` | `NavMeshBounds_Factory` → `(0,0,100)` **and** its `RelativeScale3D` → `(62,62,10)`, which ×100 = `fix_navmesh.py:918`'s three numbers; `PS_Ignat` → `(−5600,5600,96)` = `:923`; neighbouring k garbage | ✅ 4 numbers exact |
| label enumeration | ladders at #71/120/122/123/124/160/162; `SM_Machine_3` at #121 **interleaved** between ladders #120 and #122 | ✅ no ordinal shift |
| grid regularity | 13 ceilings on an exact 920 step all `z = 900.00`; 25 ducts on an exact 2000 grid all `z = 780.00`; 6 machines on a perfect `±1400` grid; 6 shelf/racks at `x = ±4200` | ✅ |
| `agent_max_slope` = 44 default | `DefaultEngine.ini:896` re-read: `AgentStepHeight=45.000000`, **no** `agent_max_slope` key | ✅ |
| half-extent reading | `fix_navmesh.py:921`'s three deficits reproduce to the centimetre **only** as half-extents | ✅ 3 of 3 |
| "no climb verb" | **148** hits for `Sprint\|Crouch\|JumpZVelocity` in `GNCharacter.cpp` | ✅ **3 hits, all comments** |
| "`fix_hood_apex.py` cannot" | `apex` = 59, `cloth` = 62, `hood` = 7 in the same 1 100-line sweep | ✅ `skirt` = 0, `hem` = 0 earned |
| `M_Factory_*` absent | `LevelMats` enumerated: **35** files, `M_Factory*` = 0, `MPC_Factory*` = 0, while `M_Home_*`/`M_Tower_*` are present | ✅ |
| script determinism | `--check` after two comment/dead-code edits → `CONTRACT PASS` exit 0; the 7 `.obj` retain mtime **04.10.2026 11:44:03** | ✅ geometry untouched |

**Marked `UNVERIFIED` rather than guessed:**

- **Whether the four interior `Wall_*` at `(±5900, ±3000/−3000)` collide with the deck.**
  An actor's `Mesh` is an object-table index; resolving it needs the export table. **One
  editor check, before placing the deck.**
- Ladder / fire-escape **mesh heights** (imported assets, no editor). Whether a 520 cm
  deck is *ladder*-reachable is not measured. The tower's 420 cm placements
  (`GrandpaNightGameMode.cpp:174-179`) are precedent, not proof.
- Which ladder **asset** each of the 7 actors uses beyond label→asset-name correspondence.
- Ladder **facing**: yaw is measured, mesh local axes are not.
- **The factory's on-mesh %, island count, and whether it bakes at all.** No bake artefact
  for this level exists. §3.5 is the acceptance, and it is control-first by construction.
- `AAA_ladder_sectioned_01_00`'s 178 cm overshoot beyond the north wall: mislocated actor,
  or a large −Y mesh offset. **Both fit the bytes; neither is proven.**
- Whether the crane/duct/pipe run at z 1400–1503 above a 900 cm wall is a deliberate roof
  void or a placement error.
- `SM_Wall_*` **scale**: none of the 4 decoded a `RelativeScale3D` tag, so scale 1 by the
  absence of a non-default value, not by reading `(1,1,1)`.
- Whether the hood's 7.31 cm forward Y offset is design or authoring error. **One render.**

**Corrections to existing project documents, from this lane:**

1. **`factory_second_floor_2026-10-04.md:0.1` — its `StrProperty` offset (+25 size /
   +29 value) is wrong.** Measured: **Size @ +20, value @ +25**, `229/229`, and **0/229**
   at +29. Its **struct** layout (+44/+49) is **correct** — `222/222`.
2. **Same file §2.6 and §6 — "the 10 shelf actors must move" is refuted.** All eight are
   clear of every band by ≥360 cm. §2.5.
3. **Same file §5.5/§5.6/§6 — "blocked on a climb mechanic" is refuted.** A 42.0° stair is
   already in the plan and serves both player and antagonist. §3.4.
4. **Same file §5.2 — the nav-volume span is wrong**; it says `Z −900 … +1100`, which is
   **correct**, so no correction — but the *brief* that prompted this lane states
   `−400…600`, which is not. Recorded because the brief will be read again.
5. **`GrandpaNightGameMode.cpp:164`** cites `GNCharacter.cpp:42` for `InitCapsuleSize`;
   it is on **line 43**.
6. **`AGENTS.md` §2.4's `GNThreat.cpp` line for `JumpZVelocity`** — neither `:694` nor
   `:848` nor the brief's `:848`; it is **`:878`**, and the file is 2 146 lines.