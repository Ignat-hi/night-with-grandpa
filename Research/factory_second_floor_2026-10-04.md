# `L_FactoryNight` — the second floor of the drying shop

**Date:** 2026-10-04
**Lane:** read-only analysis + one new generator script. **No build, no editor, no
`.uasset`, no `.umap` touched.** Two files created: this one, and
`_staging\build\gen_factory_floor2.py` (plus the seven `.obj` files it writes, which
`.gitignore:92` already excludes, exactly as `_staging/geo/SM_FactoryWall.obj` is).
**Target:** `Content\GrandpaNight\Maps\L_FactoryNight.umap`, **445 803 B**, mtime
**01.10.2026 05:32:48** — re-read at the end of this session, byte-identical.

**The headline:** the seven ladders are not decoration. Their coordinates, read out of
the export blob, describe a deck. Four of them share **x = +60 to the centimetre** at
480 / 920 / 920 cm spacing, all yawed −90°. That is a line somebody chose, and it is
this report's deck edge. The other three land on two separate landings. The floor plan
in §2 is built on those numbers, not near them.

---

## 0. Method, and the instrument that made this possible

The prior audit (`factory_audit_2026-10-04.md` §0.2) established that the name table
proves **existence and vocabulary, never placement**, and stopped there because the
export table could not be framed. **That limit is now lifted.** The export blob in this
build is readable, and every transform below is read out of it.

### 0.1 The tag layout, established structurally and not guessed

The package is `PACKAGE_FILE_TAG_UE5` (`0x9E2A83C1` at byte 0), name table
**0x2A0 … 0x33FB, 404 entries**, entry layout `[uint32 hash][int32 len=strlen+1][bytes
incl. NUL]` — the layout the prior audit measured on the park, confirmed here on six
consecutive entries starting `0x2A0 /Engine/EditorResources/LightIcons/S_LightError`
(len 0x30).

| what | offset in the tag | note |
|---|---|---|
| `FName Name` | +0 | uint32 index, int32 number |
| `FName Type` | +8 | e.g. `StructProperty` = index 177, `StrProperty` = 176 |
| int32 | +16 | |
| `FName InnerStruct` | +20 | e.g. `Vector` = 186, `Rotator` = 160 |
| int32, int32 | +28, +32 | |
| int64 | +36 | |
| **int32 `Size`** | **+44** | |
| uint8 | +48 | |
| **value** | **+49** | `value[Size]` |

`StrProperty` is a different variant: `Size` is int32 @+25 and the value is at **+29**.

**Three independent validations, all 100 %:**

1. `RelativeScale3D` lands at exactly **73 = 49 + 24** bytes after `RelativeLocation`
   in the same component run (`0x0429b4` → `0x0429fd`). One stride, confirmed.
2. **222 / 222** `RelativeLocation` tags decode to three finite doubles inside the
   factory extent, and the 8 bytes immediately after each value decode to a valid FName
   whose index is inside the 404-entry table. A wrong offset cannot produce 222
   consecutive valid successor FNames.
3. **229 / 229** `ActorLabel` tags decode to printable NUL-terminated ASCII at +29.

The export *table* still resisted pattern-matching (a hard-framed header walk read the
custom-version count as 264 341 — the prior audit's Trap 1 — and a scan for
monotonically-increasing `ObjectPos` chains found nothing in 0x3300..0x4200). So
pairing is done ordinally and **the constant is solved against a control, not guessed.**

### 0.2 The three controls that solve and then prove the pairing

An actor and its root component are **separate exports**, so a label and a transform are
not in the same property run. Pairing is ordinal with a constant `k = −5`. `k` was
solved against control A and then re-confirmed by B and C — three different label
indices, three different label families, all exact:

| | label | index | decoded | independently recorded at |
|---|---|---|---|---|
| **A** | `NavMeshBounds_Factory` | #7 | `(0.0, 0.0, 100.0)`, scale **`(62, 62, 10)`** | `fix_navmesh.py:918` `((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0))` |
| **B** | `PS_Ignat` | #8 | `(−5600.00, 5600.00, 96.00)` | `fix_navmesh.py:923` `"threat": (-5600.0, 5600.0, 96.0)` |
| **C** | 13 × `SM_Ceiling_*` | #163–176 | all `z = 900.00`, `x = 0.00`, `y = −5520 … +5520` in **exact 920 cm steps** | the ceiling spacing is not recorded anywhere; it is an arithmetic sequence of 13 |

Control A is the strong one, because the **scale** decodes too: the default brush half-extent
is 100 cm, and `100 × 62 = 6200` in X and Y and `100 × 10 = 1000` in Z — **three numbers
matching `fix_navmesh.py:918` exactly.** Control B is a *fourth* number in the same
record. Control C proves there is no ordinal shift anywhere in the back half of the map,
because thirteen consecutive components land on thirteen exactly-spaced labels.

Two further self-consistency proofs, in blocks that *interleave* the ladder actors:

- `SM_Machine_0…5` decode to a perfect `x = ±1400`, `y ∈ {1200, −1400, −4000}` grid —
  and `SM_Machine_3` sits at label #121, **between** ladder #120 and ladder #122.
- `SM_Duct_0_0 … SM_Duct_4_4` decode to all `z = 780.00` on an exact 5 × 5 grid at
  2000 cm centres; `SM_Machine_B0…B5` to a perfect `(±2600, ±2600)` + `(0, ±4600)`
  symmetry; `SM_Shelf_*` to `(±4200, 0)` and `(4200, ±1500)`.

**Instruments that were tried and rejected, recorded so they are not retried:** the
hardcoded header walk (custom-version count misread as 264 341); pattern-searching the
export table by `ObjectPos` monotonicity across three entry layouts and strides 56–96
(no chain ≥ 30); the float-bit-pattern scale probe inherited from the prior audit
(already rejected there — `1.0` and `100.0` are both frequent in all four maps).

**Rotations are stored in DEGREES, not radians.** The first pass applied
`math.degrees()` and produced −5156.6° for a ladder yaw. The raw doubles are −90.0, and
`Lamp_1` reads `(−50.0, 30.0, 0.0)` at `z = 3000` — a pitched moon. That is the proof.

---

## 1. The existing vertical structure — every ladder, catwalk, stair, mezzanine, platform, railing and pillar

### 1.1 The seven ladder actors, all at z = 0

| # | ActorLabel | X (cm) | Y (cm) | Z (cm) | yaw | asset |
|---|---|---|---|---|---|---|
| 120 | `AAA_ladder_sectioned_01_00` | **+60** | −6140 | 0 | −90° | `/Game/Art/PH_Props/SM_FacAAA_ladder_sectioned_01` |
| 123 | `AAA_wooden_ladder_02_00` | **+60** | −5660 | 0 | −90° | `/Game/Art/PH_Props/SM_FacAAA_wooden_ladder_02` |
| 122 | `AAA_ladder_sectioned_01_01` | **+60** | −4740 | 0 | −90° | `SM_FacAAA_ladder_sectioned_01` |
| 124 | `AAA_wooden_ladder_02_01` | **+60** | −3820 | 0 | −90° | `SM_FacAAA_wooden_ladder_02` |
| 160 | `Ladder_1` | −5200 | **+2200** | 0 | +90° | `/Game/Art/PH_Industrial/SM_wooden_ladder` |
| 162 | `Ladder_2` | −5200 | **−2200** | 0 | +90° | `SM_wooden_ladder` |
| 71 | `AAA_modular_fire_escape_00` | +5900 | −3200 | 0 | — | `/Game/Art/PH_Props/SM_FacAAA_modular_fire_escape` |

⛔ **CORRECTION TO THE PRIOR AUDIT: there are SEVEN ladder actors, not eight.**
`factory_audit_2026-10-04.md:133-134` lists eight labels and includes `SM_wooden_ladder`
as the eighth. `SM_wooden_ladder` is an **asset name** (name-table entries 207 and 395)
and **no actor carries that label** — the full 229-label table contains no such string.
The audit counted an asset reference as a placement. The name table proves the asset is
*referenced*; it does not prove an actor *uses* it, and the label census says the actor
using it is one of the two `Ladder_*`.

The four `x = +60` ladders are spaced **480, 920, 920 cm** apart in y. Two of those
spacings are **exactly the ceiling-rib pitch** (`SM_Ceiling_*` step 920 cm at `x = 0`).
The pipe lamps are also on that axis: `AAA_industrial_pipe_lamp_00` at `(0, −5400, 580)`
and `_01` at `(0, −4480, 580)`. **x = 0 is an existing service axis in this level**, and
the ladders were placed on it.

**Two things the plan cannot absorb, both measured:**

- `AAA_ladder_sectioned_01_00` at `y = −6140` is **178 cm north of the north wall's inner
  face** (−5961.6) and **102 cm north of its outer face** (−6038.4). **It stands outside
  the building.** Either the map mislocated it or the mesh carries a large −Y offset;
  the asset's bounds are `UNVERIFIED` from this lane (no editor).
- Ladder mesh **heights are `UNVERIFIED`.** They are imported ambientCG assets, not
  project-generated `.obj`s. The project's own precedent for this is
  `GrandpaNightGameMode.cpp:174-179`, where `SM_TowerLadder` placements are **420 cm each
  on a 400 cm pitch**. So a 520 cm deck is plausibly ladder-reachable — plausibly is not
  measured.

### 1.2 Pillars, columns, beams, ducts, ceiling — the frame the deck must land on

| family | count | decoded positions | z |
|---|---|---|---|
| `SM_Pillar_0…3` | **4** | `(±3000, ±3000)` — a 60 × 60 m structural grid | 0 |
| `SM_Ceiling_00…12` | **13** | `x = 0`, `y = −5520 … +5520` step **920**, roll −90° | **900.00** |
| `SM_Duct_{0..4}_{0..4}` | **25** | `x, y ∈ {−4000, −2000, 0, 2000, 4000}` | **780.00** |
| `OverheadCrane` | 1 | `(0, 0)` | **1400** |
| `AirDuct` | 1 | `(−5990, 0)` | **1500** |
| `AAA_ceiling_fan_00` | 1 | `(0, −5520)` | **1502.81** |
| `AAA_modular_industrial_pipes_01_00/01/02` | 3 | `(0, −6300 / −5820 / −4900)` | **1502.81** |

**`SM_Wall_*` — the envelope, now measured rather than inferred:**

| actor | position | yaw | mesh |
|---|---|---|---|
| `SM_Wall_N` | `(0, −6000, 0)` | 0 | `SM_FactoryWall_v2`, 12 000 long × 76.83 thick × 900 tall |
| `SM_Wall_S` | `(0, +6000, 0)` | 0 | ” |
| `SM_Wall_W` | `(−6000, 0, 0)` | 90° | ” |
| `SM_Wall_E` | `(+6000, 0, 0)` | 90° | ” |

⇒ **clear interior 11 923.2 × 11 923.2 cm** (11 961.6 minus half the 76.83 thickness,
twice). The prior audit's "~120 × 120 m" is confirmed, and the *walls' placement* — which
it marked `UNVERIFIED` — is now read.

**The interior lights all sit under 900 cm**: hanging lamps z = 840, fluorescents z = 860,
pipe lamps z = 580, sconces z = 620, security light z = 620. So 900 is the working
soffit and the crane rail / air duct / pipe run at 1400–1503 are **above the wall top**,
in a roof void. `UNVERIFIED` whether that is deliberate; it is flagged, not diagnosed.

### 1.3 The negatives, on a proved instrument

The full 404-entry name table is dumped at
`Content/GrandpaNight/Maps/L_FactoryNight.umap.nametable.txt` — **no**, that scratch file
was written and then deleted (§7). The instrument:

| term | hits in the 404-entry name table |
|---|---|
| `Dry`, `Drying`, `Second`, `Upper`, `Catwalk`, `Mezzan`, `Stair`, `Level2`, `Floor2` | **0** |
| `Railing`, `Balustrade`, `Deck`, `Platform`, `Walkway`, `Mezzanine` | **0** |
| `ladder` / `Ladder` | **6** — 3 asset paths + 3 bare asset names |
| `fire_escape` | **2** — 1 asset path + 1 bare asset name |
| **`leather`** | **2** — the known-positive control |

**Control first:** the same sweep returns `leather` = 2 in the name table (the prior
audit's 4 were whole-file, counting the two `ActorLabel` FStrings, which live outside the
name table). Instrument proved ⇒ the zeros are earned. **There is no second floor, no
drying shop, no catwalk, no railing and no stair anywhere in the package.**

---

## 2. The floor plan, dimensioned

**UNITS: 1 UE unit = 1 cm.** `AGENTS.md:112` — *"**1 UE unit = 1 cm. Always.**"*. The
factory is the **centimetre regime at actor scale 1**; every `SM_Factory*` `.obj` measures
12 000 / 400 / 800 cm across (`author_factory_materials.py:187-191`). Nothing here is
authored in metres and **nothing is placed at scale 100** — only the four
`METER_SCALE_100_MESHES` are (`AGENTS.md:113-115`), and none of them is here.
`gen_factory_floor2.py` states this in its own header and writes `v` lines Z-up with no
axis swap, because the importer maps OBJ `(x,y,z) → UE (x,−y,z)`.

### 2.1 Interior height available, and the arithmetic that chose 520

```
  900.0   ceiling soffit                    MEASURED: SM_FactoryWall is 900 tall
                                              (author_factory_materials.py:188), and
                                              all 13 SM_Ceiling_* decode to z=900.00
 -520.0   SECOND FLOOR, deck TOP            <-- the chosen number
 =380.0   clear headroom above the deck
            vs agent  192 cm  -> 188 cm slack   (DefaultEngine.ini:896)
            vs player 164 cm  -> 216 cm slack   (GNCharacter.cpp:42, capsule 34/82)

  520.0   deck top
   -8.0   deck plate                        -> 512.0
  -22.0   joists                            -> 490.0   joist soffit
  -60.0   primary beams                     -> 430.0   BEAM SOFFIT = governing
  = 90.0 cm total build-up under the walking surface
```

**Why 520 and not the two smaller numbers I tried first:**

| floor-to-floor | beam soffit | vs machine 354 | eye at +160 | vs window band 648–855 | verdict |
|---|---|---|---|---|---|
| 430 | 340 | **−14 cm — machines do NOT fit** | 590 | 58 cm below the sill | ✗ rejected |
| 460 | 390 | +36 cm | 620 | **28 cm below the sill** | ✗ rejected |
| **520** | **430** | **+76 cm** | **680** | **32 cm above the sill, 175 below the head** | ✓ |

The window band is `height*0.72 … height*0.95` of the 900 cm wall —
`gen_factory.py:262-264` — i.e. **648 … 855 cm**. `GDD.md:79` opens Phase 3 with
*«Рассвет сквозь окна цеха»*, dawn **through** the shop's windows. At 520 the player's eye
is at 680 cm and the dawn is *through* the glass, not at a wall. At 460 it is not. That,
plus a 76 cm machine clearance, is the whole argument.

**Floor-to-floor: 520 cm. Deck: 8 cm plate + 22 cm joists + 60 cm beams = 90 cm.**

### 2.2 Footprint — six bands, 2 357.5 m², 16.6 % of the hall

| band | X range (cm) | Y range (cm) | plan | serves |
|---|---|---|---|---|
| **A — drying gallery** | −2400 … **+60** | −5961.6 … −3400 | 630.2 m² | **all four `x=+60` ladders**, on its east edge |
| **B — west gallery** | −5961.6 … −4560 | −4560 … −440 **and** +440 … +4560 | 1154.9 m² | `Ladder_1` (−5200, +2200), `Ladder_2` (−5200, −2200) |
| **C — east landing** | 4560 … +5961.6 | −3900 … −2500 | 196.2 m² | `AAA_modular_fire_escape_00` (+5900, −3200) |
| **AB — link** | −4560 … −2400 | −4100 … −3400 | 151.2 m² | A ↔ B |
| **AC — link** | +60 … +4560 | −3900 … −3400 | 225.0 m² | A ↔ C |
| | | | **2 357.5 m²** | of **14 216.3 m²** hall = **16.6 % decked** |

**Band A's east edge is x = +60 because four ladders are at x = +60.** Not near them. On
them. Band B's west edge is 800 cm from the `x = −5200` ladder line's wall, which is the
depth that puts both west ladder heads on it. Band B is split by an **880 cm light-well**
at `y ∈ (−440, +440)` so it reads as two landings rather than one 91 m corridor.

**83.4 % of the hall floor stays open to the roof void.** The 9 m volume — the thing the
prior audit called the factory's best asset — survives.

### 2.3 Joist direction, and why

**Primary beams run along X; joists run along Y.**

Band A is 2 460 cm (x) × 2 561.6 cm (y). The short dimension is x, so beams span x and
land on the y-lines:

- **5 primary beams** at `y = −5961.6, −5310, −4660, −4010, −3400` — **650 cm centres** —
  each spanning 2 460 cm, 60 cm deep. The north line bears on the wall.
- **Joists** span y between them: **650 cm clear**, 22 cm deep, 12 cm wide, 90 cm centres.
- **4 columns**, 20 × 20 cm, at **`x = −120`** on `y = −5310, −4660, −4010, −3400`, from the
  slab (z 0) to the beam soffit (z 430) — **430 cm tall**.

`x = −120` and not `x = +60`: the column line is **140 cm in from the east edge, clear of
the ladder line**, so the four ladder heads arrive on a clean strip. Over-redundant spans
are deliberate — the navmesh does not care and the geometry cost is trivial at this scale.

### 2.4 Stair opening — 600 × 220 cm, and the two agent limits it is sized against

```
rise  520.0 cm   14 risers x 37.143 cm   <= AgentStepHeight 45.000     margin  7.857 cm
run   577.5 cm   14 goings x 41.251 cm
pitch atan(37.143 / 41.251) = 42.0 deg   <= agent_max_slope 44         margin  2.0 deg
```

44° is the Recast default and `NavigationSystemV1` at `DefaultEngine.ini:896` **does not
override it** — so 42.0° leaves 2° of margin rather than sitting on the limit.
`AgentStepHeight=45.000000` and the absence of any `agent_max_slope` line are both from
the same quoted line:

```
Config\DefaultEngine.ini:896  +SupportedAgents=(Name="Default",Color=(B=255,G=128,R=0,A=255),
DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000),
NavDataClass="/Script/NavigationSystem.RecastNavMesh",AgentRadius=44.000000,
AgentHeight=192.000000,AgentStepHeight=45.000000,NavWalkingSearchHeightScale=0.800000,
PreferredNavData="/Script/NavigationSystem.RecastNavMesh",bCanCrouch=False,bCanJump=False,
bCanWalk=True,bCanSwim=False,bCanFly=False)
```

**Hole: `x ∈ [−2000, −1422.5]`, `y ∈ [−5400, −5180]`, 600 × 220 cm.** Head at
`(−1422.5, −5290, 520)`, descending in −X, foot on the slab at `x = −2000`. The
`y ∈ [−5400, −5180]` footprint of the flight is **clear of ground-floor content** — the
three machines under Band A are at `y = −4000` (`SM_Machine_4` (−1400,−4000),
`AAA_old_drill_press_00/_01` (−1060,−4000)).

⛔ **`bCanJump=False` and `bCanCrouch=False` on that same line.** The antagonist will
not jump a 520 cm floor and will not crouch under anything. See §5.

### 2.5 Drying-room partitions — four rooms, on the beam lines

`GDD.md:78` lists `сушка` (drying) among the six things inside the factory:
*«Внутри: станки, кожа, сушка, бочки, цеха.»*

**3 partitions, 12 cm thick × 300 cm tall**, on three of the five beam lines
(`y = −5310, −4660, −4010` — free, since the beams are already there), spanning
`x = −2400 … −80`, each with a **120 cm doorway** at `x = −1200`:

| room | clear depth | length |
|---|---|---|
| 1 | 639.6 cm | 2 320 cm |
| 2 | 638.0 cm | 2 320 cm |
| 3 | 638.0 cm | 2 320 cm |
| 4 | 598.0 cm | 2 320 cm |

The partitions **stop 140 cm short of the east edge** (`PART_X1 = A_X1 − 140`), which
leaves a continuous **140 cm catwalk spine** connecting all four ladder heads. That is the
constraint solving itself: a partition running to `x = +60` would wall off the very
ladders the deck exists to serve.

Bonus, unplanned: the 25-duct grid at `z = 780` passes directly over Band A, so each
drying room is fed by three real `SM_Duct_*` runs at `y = −4000`. The ducts become the
rooms' supply air, which is what a drying shop *is*.

### 2.6 The two conflicts this creates, both measured

- **`AAA_industrial_pipe_lamp_00` `(0, −5400, 580)` and `_01` `(0, −4480, 580)` are
  inside Band A's footprint at `x = 0`, `z = 580`** — 120 cm *above* the 520 deck. They
  end up inside drying rooms 1 and 2. Either raise them above 900 or accept them as
  in-room fittings on the 380 cm-high ceiling.
- **The 10 shelf actors must move out from under the gallery.** `SM_FactoryShelf` is
  **600 cm** tall (`author_factory_materials.py:191`) against a 430 cm beam soffit — a
  **170 cm shortfall**. Affected: `SM_Shelf_NW` (4200,1500), `SM_Shelf_SE` (4200,−1500),
  `SM_Shelf_B0` (−4200,0), `SM_Shelf_B1` (4200,0), `AAA_steel_frame_shelves_01_00/01`,
  `AAA_worn_metal_rack_00/01`. The 12 machines at **354 cm** fit under a 430 cm soffit
  with 76 cm to spare and **stay**.

---

## 3. What the floor must contain, item by item from `GDD.md:78`

`GDD.md:78`, quoted exactly:

> **Фаза 2 — «Кожзавод №4» (заброшенный завод).** Игнат бежит внутрь, потому что дверь
> подъезда не открывается, а дождь стал ливнем. Завод — где дед работал полвека
> сапожником. Внутри: станки, кожа, сушка, бочки, цеха. Дед меняет тактику: меньше
> ходит, больше **слушает стоя** — и рывками. Укрытия: под столами, в шкафах, за
> стеллажами. Фонарик тут почти бесполезен (всё отражается в лужах и маскирует) —
> приходится идти на слух. Дожить до рассвета 6:00 на втором этаже сушильного цеха.

| GDD item | where it is satisfied | mesh | status |
|---|---|---|---|
| **второй этаж** (2nd floor — **the win**) | the deck, §2 | `SM_FactoryFloor2_Deck` + `Joist` + `Beam` + `Column` + `Stair` + `Railing` | ❌ **MISSING → authored here** |
| **сушильный цех** (the drying shop) | Band A, 4 rooms, §2.5 | `SM_FactoryFloor2_DryPartition` ×3 | ❌ MISSING → authored here |
| **сушка** (drying) | Band A rooms, fed by the real `SM_Duct_*` grid at z=780 | — | ✅ satisfied by the deck |
| **станки** (machines) | ground floor, 12 `SM_Machine_*` + drill presses + compressor + generator | `SM_FactoryMachine_v2` ×12 | ✅ **EXISTS** — 354 cm, fits under 430 |
| **бочки** (barrels) | ground floor, 10 placements | `SM_Barrel_01`, `SM_FacAAA_Barrel_02`, `SM_FacAAA_barrel_03`, `SM_FacAAA_wine_barrel_01`, `SM_FacAAA_wooden_barrels_01`, `SM_FacAAA_can_rusted` | ✅ **EXISTS** |
| **цеха** (workshops) | 2 reverb zones (`FZ_Hall_Main`, `FZ_Duct_Bay`) + now 4 drying rooms | — | ✅ 2 → 6 spaces |
| **стеллажи** (shelving — hiding behind) | 10 racks, but 600 cm vs 430 cm soffit | `SM_FactoryShelf_v2`, `SM_FacAAA_steel_frame_shelves_01`, `SM_FacAAA_worn_metal_rack` | ⚠ **EXISTS but must move out from under the gallery** |
| **кожа** (leather) | 2 × `AAA_leather_cleaner_can_00/01` at (4900,1240) and (1700,−1860) | `SM_FacAAA_leather_cleaner_can` | ⚠ **NEARLY ABSENT — a can of cleaner, no hides, no bench, no cutting table.** The single most identity-defining prop of a *shoemaker's* factory. **MUST BE AUTHORED**; the shoemaker's bench is also the GDD's `под столами` hiding spot |
| **под столами** (under tables) | `AAA_metal_stool_01_00/01/02` at (1560,−4420), (−1560,−1820), (1560,780) | `SM_FacAAA_metal_stool_01` | ⚠ **WRONG FURNITURE — stools, not tables.** **MUST BE AUTHORED** (a bench and a cutting table) |
| **в шкафах** (in cabinets) | nothing | — | ❌ **MISSING — MUST BE AUTHORED** (locker mesh) |
| **лужи** (puddles — *"всё отражается в лужах и маскинет"*) | `M_Concrete002` only; the map references exactly 3 materials | — | ❌ **MISSING.** ⚠ **CORRECTION to the prior audit:** `author_factory_materials.py` **specifies** `M_Factory_Floor/Wall/Machine/Column/Shelf` + `MPC_FactoryWet` (`:206-208`, `:659-660`), but **`Content\Art\LevelMats` contains ZERO `M_Factory*` and ZERO `MPC_Factory*` files** — the script has never been run. So this is *"a script that would author them"*, not *"a set that exists and is unreferenced"* |
| **рассвет сквозь окна** (`GDD.md:79`) | eye at 680 cm vs the 648–855 cm window band | — | ✅ **satisfied BY the 520 choice** — see §2.1 |

**Net: 4 meshes must be authored that do not exist in any form** (drying partitions, the
deck itself, a shoemaker's bench/cutting table, a locker), **1 must be corrected**
(stools → tables), **1 must be moved** (shelves out from under the gallery), and **1
material set must actually be run** (`author_factory_materials.py`).

---

## 4. `gen_factory_floor2.py`

`_staging\build\gen_factory_floor2.py`, **41 130 B**, 7 meshes, **1 620 triangles**,
`CONTRACT PASS`, `exit 0`.

```
asset                               verts    uvs   tris    xspan    yspan   zspan   zones
SM_FactoryFloor2_Deck                1188    1188    396  11923.3  10521.7    14.2      2
SM_FactoryFloor2_Joist                108     108     36     28.1    656.0    36.1      1
SM_FactoryFloor2_Beam                 180     180     60    656.1     44.0    60.0      2
SM_FactoryFloor2_Column               108     108     36     48.1     48.0   430.1      1
SM_FactoryFloor2_Railing              300     300    100    200.1      6.1   110.1      2
SM_FactoryFloor2_Stair               2652    2652    884    658.9    591.9   645.9     25
SM_FactoryFloor2_DryPartition         324     324    108   2320.1     15.1   300.1      1
TOTAL TRIS 1620
```

### 4.1 Conventions, matched to the files I was told to read first

`gen_factory.py` (323 lines) read in full before writing. Its unit contract
(`:3-6`), its `s 1` rationale (`:124-135`), its per-index anti-weld epsilon on the wall
(`:238-249`), its single-`usemtl` + `s 1` + 3-`vt`-per-face writer (`:136-157`) and its
`audit()` that re-reads the written text (`:159-202`) are all reproduced in behaviour.
`gen_gap_props.py` supplied the parts `gen_factory.py` does not have:
`_jit` determinism (`:120-146`), `anti_weld` + `enforce_min_distance` (`:1550-1600`),
`write_obj` (`:1665-1728`), `audit_obj` (`:1731+`), and `main()`'s contract gate
(`:1996-2036`).

**The importer contract, as implemented:**

| requirement | source | how this script meets it |
|---|---|---|
| `.fbx`/`.obj` only via legacy `FbxFactory` | `ingest_gap_props.py:65-67` (`FbxFactory.cpp:1179`, `:53`, `:320-324`) | emits `.obj` |
| OBJ `(x,y,z)` → UE `(x,−y,z)`, author Z-up | `gen_gap_props.py:49-50` | Z-up, **no swap** on write |
| **ONE** `usemtl` group | `gen_gap_props.py:51-52`, `gen_park_props.py:11`, `gen_props.py:137` | `usemtl M_<name>`, audit asserts `usemtl == 1` on all 7 |
| 3 `vt` per face, 1:1 with the face's own `v` indices | `gen_gap_props.py:53-56` | audit asserts `vt == 3f`, `v == 3f`, and `v_index == vt_index` per corner |
| no vertex sharing | `gen_gap_props.py:57` | `verts == 3 × tris`, asserted |
| per-vertex anti-weld baked into the written positions | `gen_gap_props.py:58-59` | `anti_weld` + `enforce_min_distance`; measured `mindist` **0.0128–0.0129 cm** on all 7, floor 0.013 |
| `s 1`, never `s off` | `gen_factory.py:124-135` | audit asserts `s == ["1"]` |
| ⛔ `get_bounds`/`get_triangle_count` go **STALE** on a reused asset path | `ingest_gap_props.py:72-77`, `art_pass_tower.py:964`, `art_pass_tower_v2.py:1249-1266` | the importer must import under a **fresh run-stamped name**, verify, then move. **This script cannot do that and does not pretend to** — it makes the *file's own* counts authoritative and says so in the manifest |

**⛔ CORRECTION TO THE BRIEF, and it matters.** The brief said the importer "accepts
`.fbx`/`.obj` only (legacy `FbxFactory`, **glTF rejected**)". That is **true of the
legacy factory and false of this install.** `ingest_assets.py:839-860` measures UE 5.8's
first-class glTF importer — `InterchangeGltfTranslator.cpp:492-497` returns
`{"gltf","glb"}` with **no feature-flag gate**, and `ScriptedImportAssetAsync()` is
documented verbatim *"Call this from blueprint or python"*
(`InterchangeManager.h:693-694`) — and concludes at `:857-860`:

> *"So **"FbxFactory rejects glTF" is TRUE OF THE LEGACY FACTORY and FALSE OF THE
> INSTALL.** The legacy FbxFactory still exists (UnrealEd/Private/Fbx/FbxFactory.cpp) but
> is no longer the importer for OBJ, and was never the route for glTF."*

Moot here — these are `.obj` — but the brief's premise was wrong and the record says so.

### 4.2 The verification it runs, and the manifest it prints

`verify()` recomputes **every number §2 claims, from the geometry**, and prints a
PASS/FAIL per line. It caught two real bugs during development: the section constants
were initially left in world units while the mesh is authored with `z = 0` at the walking
surface, and the stair's expected foot position was mis-stated by 22.5 cm. Both fixed;
the verifier is not decorative.

It checks, and all pass: the 7 band edges; `mesh x span == 2 × 5961.6`; plate 8 / joist
22 / beam 60 / build-up 90; beam soffit 430 and its **+76 vs the 354 cm machine** and
**−170 vs the 600 cm shelf**; eye 680 vs the 648 sill; 380 headroom vs 192 agent; riser
37.143 vs `AgentStepHeight` 45; pitch 42.0° vs `agent_max_slope` 44; `14 × 37.143 == 520`;
the hole inside Band A; the foot on the slab; **4 drying rooms**; the 140 cm catwalk
spine; and **every one of the 7 ladders against the deck** — 6 `ON DECK`, 1
`DEVIATION` with the reason printed inline.

`--check` re-audits the written files without rebuilding: **exit 0**.
**Two consecutive builds are byte-identical (SHA256)** — determinism holds.

The manifest prints the actor transform for each of the 7 meshes. **It does not place
them.** `Loc (0,0,520)`, `Rot (0,0,0)`, `Scale 1` for the deck; import uniform scale
**1.0**, per `ingest_gap_props.py:78-82` (the 100× trap that made the park's landmarks
5 cm tall).

---

## 5. The navmesh consequence

**What must be true for the finale to work.** All six, with the byte source for each:

1. **The deck mesh must carry collision.** Recast cannot generate without it. Per
   `AGENTS.md` §2.5, `get_simple_collision_count` and `get_convex_collision_count`
   *contradict each other and the negative control came back non-empty* — **so neither
   is evidence.** The only valid check is the bake itself.
2. **The deck must be inside the nav volume.** ✅ **MEASURED AND IT IS.** The byte read
   gives `NavMeshBounds_Factory` at `(0, 0, 100)` with scale `(62, 62, 10)`; the default
   brush half-extent is 100 cm, so the volume is **X ±6200, Y ±6200, Z −900 … +1100**.
   The deck plate sits at 512–520 and the beam soffit at 430 — **inside, with 640 cm to
   spare.** A 520 cm deck is covered. (`fix_navmesh.py:918` records the same
   `((0,0,100),(6200,6200,1000))`.)
3. **The X/Y deficit does not block this.** `fix_navmesh.py:921-924` recorded the volume
   *"NO, clipped. 716 cm at +X, 716 cm at −Y, 1600 cm at +Z."* The +Z 1600 cm shortfall
   is against geometry reaching z = 2700 — the crane (1400), air duct (1500) and pipe run
   (1502.81), none of it walkable. **A 520 cm deck is nowhere near it.** The X/Y deficits
   are on a volume already 238 cm wider than the hall's inner faces, so they bite
   exterior dressing only.
4. **The stair must be walkable by the AI.** 42.0° ≤ 44°, riser 37.143 ≤ 45, headroom
   380 ≥ 192. **All satisfied by construction** — but only *after* a bake proves it.
5. ⛔ **The ladders will NOT generate navmesh.** A ladder is a 90° surface; Recast does
   not walk it. And `DefaultEngine.ini:896` sets **`bCanJump=False`** and
   **`bCanCrouch=False`**. So **a deck reached only by ladders is a separate navmesh
   island**, and the antagonist cannot reach the win location at all. That is a
   **gameplay defect, not a cosmetic one**: the finale becomes unlosable-by-design and
   the last six minutes are a walk in an empty room. **Each of the 7 ladder heads needs
   either an `ANavLinkProxy`/`NavLink` or replacement by a stair.**
6. ⛔ **The player cannot climb a ladder either.** `GNCharacter.h` (1 120 lines) and
   `GNCharacter.cpp` (1 713 lines) contain **86** and **121** hits for
   `Sprint|Crouch|JumpZVelocity` and **ZERO** for `Ladder|Climb|Mantle|Vault` —
   a proved zero on a proved instrument. The only traversal numbers are
   `GNCharacter.cpp:113` `JumpZVelocity = 480.0f` and `:121` `AirControl = 0.30`, which
   the comment at `:100-105` derives to a **235 cm walk-jump reach** — against a 520 cm
   floor-to-floor. **The seven ladders are, today, unclimbable scenery.**

**What static evidence would show it is *not* true.** In preference order, and every one
of these is a bake artefact, not a field read:

- `LogNavigationDataBuild: Display: RebuildAll building NavData: … agent radius 44.0` present
  **and** no deck polygons in the resulting navmesh.
- On-mesh % over a grid sampled **on the deck** < 100 %. The park's control is 441/441.
- `ISLANDS ≥ 2` — the deck separate from the floor. The park measured `ISLANDS=1` with
  840/840 adjacency.
- The 14-riser flight absent from the navmesh despite satisfying both agent limits,
  which would point at the mesh's collision rather than the sizing.

⛔ **The three instruments this project has already broken, none of which may be used
here:** `line_trace_single` (null 0/5 in the park), `find_path_to_location_synchronously`
(links 0/840 — every island count derived from it is an artefact, which is what produced
the phantom `ISLANDS=418` for Home), and `project_point_to_navigation` **without an
explicit `query_extent`**.

✅ **And here is the fix for the third, read out of the config this session.**
`DefaultEngine.ini:896` carries **`DefaultQueryExtent=(X=50.000000,Y=50.000000,
Z=250.000000)`** — a non-zero, asymmetric default that exists precisely so the zero-extent
trap cannot be hit by accident. **Pass at least `(50, 50, 250)`**, and for a deck at
520 cm query from the deck surface, not from the floor.

---

## 6. The two options for LO — and a recommendation

⛔ **This is an owner decision.** `audio_coverage_gap_2026-09-28.md:452` already flagged it
as *"Unspecified — I did not guess. The owner's call."* It has been open since 2026-09-28.
I am not deciding it. Here is what each costs and breaks.

### (a) Build the second floor and make it the win location

**Costs.** Seven new meshes (1 620 tris, authored and verified). One editor lane to
import under fresh names and place. ~366 m of railing ≈ 183 modules. 3 partitions. A
re-bake plus a **first-ever measurement** of the factory navmesh — `factory_audit`
§6.3 records on-mesh %, island count and even *whether it bakes* as `UNVERIFIED`,
because all three instruments are banned. 10 shelf actors moved. Either 7 `NavLink`s
plus a player climb verb, or 7 ladders replaced by stairs.

**Breaks.** Nothing existing — there is no second floor to break. It does collide with
two pipe lamps at `(0, −5400/−4480, 580)` inside Band A (§2.6), and it makes the
**climb mechanic a prerequisite**, which does not exist today (§5.6). And it would
duplicate a structure the **tower already has**: 6 `SM_TowerLadder` placements, decks
`z 240…1721`, tank `1712…1960`, roof deck `1960…2170`, and a **coded** chase —
`GrandpaNightGameMode.cpp:146-152` and `:226` set `Tower.EscapeHeightCm = 1960.0f` with
`ExpectedThreatState = Stalk`, driven by the comment at `:109-110`
*«вертикальная погоня по башне: Дед лезет следом по лестнице»*.

**Makes true.** `GDD.md:78`'s win condition literally. `GDD.md:79`'s dawn — because the
eye at 680 cm lands inside the 648–855 cm window band, which is the *only* floor-to-floor
in the candidate set that does (§2.1). `GDD.md:78`'s `сушка`, as four real rooms fed by
the real duct grid. And it gives the seven placed ladders a reason to exist instead of a
reason to be deleted.

### (b) Move the win location to the ground floor and drop the ladder fiction

**Costs.** Near-zero geometry. Pick a ground-floor vantage or accept the clock. Decide
what "the win location" *is* — `GrandpaNightGameMode.cpp:950-961` already resolves the
win on the clock, so today the location is not load-bearing at all.

**Breaks.** **`GDD.md:78` verbatim**, and the project's rule is that the GDD is not an
agent's to rewrite. It leaves **seven ladder actors and a fire escape reaching nothing** —
the precise defect `factory_audit_2026-10-04.md:493-506` names: *"Eight ladders and a fire
escape stand ready to reach a floor that was never built."* Deleting the fiction means
either deleting the ladders or shipping them as unexplained geometry.

**Makes true.** That Phase 2 is completable, and nothing a player sees today breaks —
because `Config\DefaultEngine.ini:2` is
`GameDefaultMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`. **The factory is not
even the shipping entry point.** ⛔ Both options are therefore invisible to a player
today, which is exactly why this has been able to stay open for six days.

### Recommendation — (a), at 520 cm, conditional on the climb verb

Three evidence-backed reasons:

1. **The ladders are placed, not decorative.** Four share `x = +60` **to the
   centimetre**, at 480/920/920 cm spacing, all yawed −90°, and two of those spacings are
   the ceiling-rib pitch. The other three land on two clean landings. That is authored
   vertical intent. Option (b) throws away geometry that somebody positioned.
2. **The hall survives.** 16.6 % decked leaves 83.4 % of the floor open to the full 9 m
   volume — the enclosure is the factory's best asset (`factory_audit` §4.2) and it is
   not compromised.
3. **520 cm is the only number that satisfies both constraints**, and it was not a
   preference: 430 fails the machine clearance, 460 fails the window. §2.1.

**But the honest condition:** (a) is **blocked on a mechanic that does not exist**.
`GNCharacter` has no ladder, climb, mantle or vault code at all — a proved zero — and
`NavigationSystemV1:896` gives the AI `bCanJump=False`. **So (a) is really two
decisions**: *build the deck*, and *give someone a way up it*. If LO will not add a climb
verb, then (a) must also convert the 7 ladders to stairs, which roughly triples its cost
— and at that point (b) is the cheaper honest answer.

---

## 7. Method, reproducibility, and what is `UNVERIFIED`

**Two files created:** this one, and `_staging\build\gen_factory_floor2.py` (plus the
seven `.obj` files it writes, already excluded by `.gitignore:92`).
**Nothing modified.** `L_FactoryNight.umap` re-read at the end: **445 803 B,
mtime 01.10.2026 05:32:48 — identical to the first read.**
⛔ **Self-correction:** my name-table scanner initially wrote
`L_FactoryNight.umap.nametable.txt` and `L_ParkNight.umap.nametable.txt` **into
`Content\GrandpaNight\Maps\`**. That was careless — it put scratch files next to the
package. **Both deleted**; `git status -- Content/` is clean bar a `.uasset` that
another session modified on **01.10.2026 20:36**, three days before this session.
Scratch tooling now lives in `%TEMP%\opencode\`.

**Counting rules honoured:** `rg` not used; line counts via
`[System.IO.File]::ReadAllLines` (never `Measure-Object -Line`); the `.umap` read as
bytes throughout; no `find_actors(name=…)` anywhere.

**Controls run before any claim was trusted:**

| claim | control | result |
|---|---|---|
| name-table instrument | `leather` = 2 in the same sweep | ✅ valid zeros |
| struct tag layout | 222/222 in-extent + 222/222 successor FName chained | ✅ |
| string tag layout | 229/229 printable NUL-terminated | ✅ |
| tag stride | `RelativeScale3D` at `RelativeLocation` + 73 = 49+24 | ✅ |
| pairing `k = −5` | `NavMeshBounds_Factory` → `(0,0,100)` **and scale `(62,62,10)`**; `100 × those` = `fix_navmesh.py:918`'s 6200/6200/1000 | ✅ three numbers exact |
| pairing `k = −5` | `PS_Ignat` → `(−5600, 5600, 96)` = `fix_navmesh.py:923` | ✅ exact |
| pairing, back half | 13 ceilings on an exact 920 cm grid; 25 ducts on an exact 2000 cm grid; 6 machines on a perfect `±1400` grid, interleaved with the ladder labels | ✅ no ordinal shift |
| rotation units | `Lamp_1` = `(−50, 30, 0)` at z 3000 — a pitched moon | ✅ degrees |
| "no climb mechanic" | 86 / 121 hits for `Sprint\|Crouch\|JumpZVelocity` in the same two files | ✅ **0** is earned |
| `AGENTS.md` §2.4 stale lines | file is **898** lines; `:850` header, `:895` ClearArray, `:896` agent values, `:848` `bForceRebuildOnLoad`, `:800` RecastNavMesh | ✅ all five confirmed this session |
| generator determinism | two consecutive builds, SHA256 | ✅ byte-identical |

**Marked `UNVERIFIED` rather than guessed:**

- ladder / fire-escape **mesh heights** (imported assets; no editor). Whether a 520 cm
  deck is ladder-reachable is therefore *not* measured — the tower's 420 cm placements
  (`GrandpaNightGameMode.cpp:174-179`) are precedent, not proof.
- which ladder **asset** each of the 7 actors uses, beyond the label→asset name
  correspondence. Only the 3 asset paths exist in the name table; an actor's `Mesh`
  property is an object-table index and resolving it needs the export table.
- ladder **facing**: yaw is measured, but the mesh's local axes are not, so "faces −Y"
  is not claimed.
- `TP_Grandpa_Factory`'s transform — label #227, one of the 7 with no paired component.
  (`fix_navmesh.py:923` records `(-5600.0, 5600.0, 96.0)` under a key named `threat`;
  that value matches `PS_Ignat`, so either the key is a slip or the two are co-located.
  **Not resolved.**)
- the factory's on-mesh %, island count, and whether it bakes at all.
- `AAA_ladder_sectioned_01_00`'s 178 cm overshoot beyond the north wall: mislocated
  actor, or a large −Y mesh offset. **Both readings fit the bytes and neither is proven.**
- whether the crane/duct/pipe run at z 1400–1503 above a 900 cm wall is a deliberate
  roof void or a placement error.
- `SM_Wall_*`'s **scale**: none of the 4 decoded a `RelativeScale3D` tag, so actor scale
  is 1 by the absence of a non-default value, not by a read of `(1,1,1)`.

**Corrections to existing project documents, from this lane:**

1. **`factory_audit_2026-10-04.md:133-134` — "8 ladders" is 7.** `SM_wooden_ladder` is an
   asset name, not an actor label.
2. **`factory_audit_2026-10-04.md:479` — wall placement is no longer `UNVERIFIED`.** It
   is measured: `±6000` on all four sides.
3. **`factory_audit_2026-10-04.md:479` — the ceiling is 900 cm, and the crane rail, air
   duct and pipe run are above it.**
4. **`factory_audit_2026-10-04.md:193` — `M_Factory_*` do not exist on disk.** The script
   that would author them has never been run. "Already owns the richer set; simply not
   referenced" overstates it by one whole authoring pass.
5. **`factory_audit_2026-10-04.md:390-397`'s corrected nav line numbers are confirmed
   correct** — 898 lines, `:850` / `:895` / `:896` / `:848` / `:800`.