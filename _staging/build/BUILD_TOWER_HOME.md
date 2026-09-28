# BUILD_TOWER_HOME.md

`L_TowerNight` and `L_HomeDawn` — import-measured geometry, actor rosters, lighting, navigation,
verification steps, and the risks. Everything numeric in this document was **measured from the OBJ
files on disk**, not copied from a brief. Where a measurement contradicts a specification, both
numbers appear and the verdict is stated.

**Do not trust any of the dimension figures quoted in the task brief.** They turned out to be
correct about the OBJ extents, but two of its navmesh numbers and one of its statements about the
Home's agent height were wrong. §7 and §3.4 list them.

---

## 1. Scope: what these scripts do and do not build

| | Built by the scripts | Not built |
|---|---|---|
| **L_TowerNight** | A complete vertical structure, full lighting rig, navigation, gameplay actors — **21 static meshes, 48 actors** | The spec's 22 *newly authored* prop meshes (`SM_flange_ring`, `SM_rust_lump`, `SM_valve_handwheel`, `SM_drip_catcher_pan`, `SM_Tower_Winch`, the sconces, the crane, the rollershutter…). Spec §3 lists **82** StaticMeshActors; only the 13 structural OBJs exist on disk. 6 `NavLinkProxy`, 6 `LadderVolume`, 12 `TriggerBox`, 5 `ReverbVolume` are also spec'd and omitted — they are Blueprint/Trigger/plugin work, not Engine classes. |
| **L_HomeDawn** | One room + courtyard + well, dawn lighting rig, navigation, gameplay actors — **18 static meshes, 38 actors** | Five of the spec's eight zones (H1 vestibule/stairwell, H2 corridor, H3 kitchen, H5 bedroom, H7 bathroom) **have no geometry at all**. H6 exists as a window, not as an alcove. There is no peephole, no sofa, no kitchen units, no transom/bulkhead. |

**The structural consequence, stated plainly:** the Tower is a real level with an empty prop layer.
The Home is a real room that is *one space*, not the eight-zone flat the spec describes. Neither is
"four playable levels, no greybox" yet — both are the next step toward it.

---

## 2. Measured geometry — L_TowerNight

Parsed from `E:\GNight\_staging\geo\out\*.obj` with a numpy reader over `v`/`f`/`vt` records only.
All 13 files are present. Bounds are **local-space, centimetres, Z-up**. All 13 are pure triangles
(0 ngons) with **3 real `vt` on 100 % of faces** and exactly **one `usemtl` group each** — the
measured import contract is satisfied, so MikkTSpace cannot produce a degenerate tangent basis.

| Mesh | verts | tris | min X | min Y | min Z | max X | max Y | max Z | size X×Y×Z | `usemtl` |
|---|---|---|---|---|---|---|---|---|---|---|
| SM_TowerPumpHall | 1224 | 408 | −579.99 | −519.99 | −19.99 | 580.01 | 510.01 | 276.01 | 1160×1030×296 | GN_Tower_Concrete |
| SM_TowerShaft | 2304 | 768 | −499.99 | −499.99 | 270.01 | 500.01 | 500.01 | 1600.01 | 1000×1000×1330 | GN_Tower_Metal |
| SM_TowerDecks | 10620 | 3540 | −502.99 | −502.99 | 240.01 | 503.01 | 503.01 | 1721.01 | 1006×1006×1481 | GN_Tower_Metal |
| SM_Tower_Tank | 4584 | 1528 | −348.00 | −352.58 | 1712.00 | 348.00 | 348.00 | 1960.01 | 696×700.58×248.01 | GN_Tower_Metal |
| SM_TowerRoofDeck | 10692 | 3564 | −440.00 | −440.00 | 1960.00 | 440.00 | 440.00 | 2170.01 | 880×880×210.01 | GN_Tower_Metal |
| SM_TowerLampRoom_Glass | 288 | 96 | −119.99 | −119.99 | 1980.01 | 120.01 | 120.01 | 2160.01 | 240×240×180 | GN_Tower_Glass |
| SM_TowerFinial | 618 | 206 | −129.99 | −129.99 | 2160.01 | 130.01 | 130.01 | **2200.00** | 260×260×39.99 | GN_Tower_Metal |
| SM_TowerBridge | 3060 | 1020 | 437.01 | −82.99 | 1894.01 | 2643.97 | 83.01 | 2163.02 | 2206.96×166×269.01 | GN_Tower_Metal |
| SM_TowerWindow | 504 | 168 | 2610.01 | −117.99 | 1964.01 | 2692.01 | 118.01 | 2230.01 | 82×236×266 | GN_Tower_Metal |
| SM_TowerWindow_Glass | 108 | 36 | 2646.01 | 81.01 | 1974.01 | 2652.01 | 211.01 | 2160.01 | 6×130×186 | GN_Tower_Glass |
| SM_TowerLadder | 2232 | 744 | −36.97 | −28.00 | **0.01** | 36.97 | 42.00 | 420.01 | 73.94×70×420 | GN_Tower_Metal |
| SM_TowerServiceSlot | 288 | 96 | −50.99 | −104.99 | **−177.99** | 51.01 | 0.01 | 0.01 | 102×105×178 | GN_Tower_Metal |
| SM_WindowGlowPlane | 36 | 12 | 2655.01 | −64.99 | 1980.01 | 2657.01 | 65.01 | 2160.01 | 2×130×180 | GN_Tower_WindowGlow |

**Total 15 668 verts / 8 656 tris.** All 31 files together (13 tower + 18 home) reconcile exactly
with the brief's counts, so the geometry audit that produced them was sound.

### 2.1 The single most important structural fact

**The tower meshes are authored in WORLD space, not origin-centred.** Their local Z values *are*
their world Z values: the pump hall floor is at Z 0, the finial tip at Z 2200. Therefore the actor
transform the spec requires is **identity** — location (0,0,0), rotation 0, **scale 1.0** (the OBJs
are in cm, 1 unit = 1 UE unit). Moving these actors would double-apply the author's placement.

Three consequences the placement code depends on:

- **`SM_TowerLadder` has its origin at its BASE** (local Z 0→420). Place-and-forget instancing works.
- **`SM_TowerServiceSlot` has its origin at its TOP** (local Z −178→0). It hangs *downward*.
- **`SM_TowerRoofDeck` is not a deck.** It spans Z 1960→2170, a 2.10 m tall housing. The lamp-room
  glass (1980→2160) is inset inside it and the finial caps it. The *walkable* summit is the tank
  roof at Z 1960. See mismatch **T3**.

### 2.2 What the geometry confirms (these specs are RIGHT)

| Spec claim | Measured evidence | Verdict |
|---|---|---|
| D1/D2 deck pitch 400 cm, decks at 0/400/800/1200/1600 | Deck surfaces at Z **396.65, 796.65, 1196.65, 1599.33**, and 1713.12 | **CONFIRMED** |
| D9 a 130 cm services zone hangs under each deck | z-clusters at 520–557, 920–957, 1320–1357 | **CONFIRMED** |
| D6 shaft clear interior 5.00 m | Only **0.7 %** of 2304 shaft verts lie in the central 500×500; 99.3 % are in the outer band, and the densest \|x\|/\|y\| populations are **239–261** | **CONFIRMED** — the 1000 bbox is bundled skin/rail, *not* a 10 m shaft |
| D7 ladder well 1.40 m | Second densest population at **35–60** (i.e. a ~140 cm well) | **CONFIRMED** |
| D21 total structure height 22.00 m | Finial max Z = **2200.00** exactly | **CONFIRMED** |
| D19 roof deck ⌀8.80 m | RoofDeck size X = **880.00** | **CONFIRMED** |
| D23 bridge 440→2640 (2200 long) | Bridge X **437.01→2643.97** = 2206.96 | **CONFIRMED** |
| D22 bridge clear width 1.60 m | Bridge Y size = **166.00** | **CONFIRMED** |
| D24 opening 130 W | Pane Y size = **130.00** | **CONFIRMED** |
| D26 service slot 178 tall | Slot Z size = **178.00** | **CONFIRMED** — the level's central mechanic is physically in the mesh |

---

## 3. Measured geometry — L_HomeDawn

| Mesh | verts | faces | min X | min Y | min Z | max X | max Y | max Z | size X×Y×Z |
|---|---|---|---|---|---|---|---|---|---|
| SM_Home_Walls | 1320 | 330 | −24.00 | −184.00 | 0.00 | 1584.40 | 664.33 | 250.42 | 1608×848×250 |
| SM_Home_Roof | 24 | 6 | −24.00 | −184.00 | 270.00 | 1584.21 | 664.22 | 288.19 | 1608×848×18.19 |
| SM_Home_Ceiling | 28 | 7 | 0.00 | −160.00 | 230.00 | 1560.00 | 640.00 | 250.08 | 1560×800×20.08 |
| SM_Home_Floor | 20 | 5 | 0.00 | −160.00 | 0.00 | 1560.00 | 640.00 | 0.04 | 1560×800×0.04 |
| SM_Home_FloorWet | 8 | 2 | 320.00 | 180.00 | 0.00 | 640.00 | 640.00 | 0.01 | 320×460×0.01 |
| SM_Home_Courtyard | 100 | 25 | −120.00 | −1280.00 | −2.00 | 1520.38 | −139.62 | 250.32 | 1640×1140×252 |
| SM_Home_Door | 148 | 37 | 153.00 | −10.00 | 4.00 | 237.25 | −3.58 | 202.32 | 84×6.4×198 |
| SM_Home_DoorInt | 144 | 36 | 362.00 | 170.00 | 2.00 | 978.42 | 474.21 | 203.36 | 616×304×201 |
| SM_Home_WindowFrame | 1152 | 288 | 24.00 | −187.00 | 75.00 | 1570.39 | 644.42 | 246.36 | 1546×831×171 |
| SM_Home_Glass | 128 | 32 | 34.00 | −181.00 | 86.00 | 1563.00 | 637.00 | 234.00 | 1529×818×148 |
| SM_Home_Curtain | 432 | 108 | 1270.00 | −159.00 | 6.00 | 1558.42 | 564.16 | 234.42 | 288×723×228 |
| SM_Home_Stove | 520 | 130 | 328.00 | 389.50 | 0.00 | 392.42 | 468.22 | 92.19 | 64×78×92 |
| SM_Home_Samovar | 896 | 224 | 471.00 | 264.00 | 79.40 | 509.21 | 309.32 | 126.79 | 38×45×47 |
| SM_Home_Bed | 264 | 66 | 700.00 | 240.00 | 0.00 | 900.42 | 380.38 | 76.19 | 200×140×76 |
| SM_Home_Table | 192 | 48 | 430.00 | 250.00 | 0.00 | 550.21 | 330.22 | 76.19 | 120×80×76 |
| SM_Home_Radiator | 2928 | 732 | 923.55 | 22.90 | 3.00 | 1391.45 | 623.52 | 79.40 | 468×601×76 |
| SM_Home_Chest | 168 | 42 | 18.50 | 197.00 | 0.00 | 113.90 | 247.92 | 49.39 | 95×51×49 |
| SM_Home_Well | 184 | 46 | 604.00 | −755.43 | 0.00 | 796.13 | −644.39 | 186.07 | 192×111×186 |

**Total 8656 verts, 2164 faces — every face a quad, = 4328 triangles.** This is exactly the brief's
"4,328 tris / 8,656 verts", so the brief counted triangulated triangles while the files are quads.
The legacy FbxFactory triangulates quads without incident. 3 real `vt` on 100 % of faces, one
`usemtl` per file.

All 18 are world-authored → identity actor transform, scale 1.0.

### 3.1 The Home is ONE room, not the eight-zone flat

Measured interior floor: **1560 × 800 cm** (15.6 × 8.0 m), ceiling 230, walls to 250, roof 270–288.
Courtyard: 1640 × 1140 cm at Y −1280…−140. That is **one room and one yard**. Spec §3.2 describes
H0 courtyard, H1 vestibule+stairwell, H2 corridor, H3 kitchen, H4 main room, H5 bedroom, H6 window
alcove, H7 bathroom — seven distinct enclosed spaces. **Six of them do not exist in the geometry.**

This is the Home's equivalent of the Tower's missing prop layer, and it is a bigger gap: the room
*partition* walls are absent, not just the furniture.

### 3.2 H6 located by measurement, not assumption

Clustering `SM_Home_Glass` by face connectivity yields 29 quads in 29 separate panes. Every window
is a two-sash unit: lower light Z 86–154, upper light Z 158–234, so **sill 86, transom ~156,
head 224**. By wall, in OBJ space:

| Wall | Plane | Opening | Sill→head |
|---|---|---|---|
| south | y = −181 | **x 1306…1414** | 86 → 209 |
| south | y = −21 | x 34…112 | 96 → 224 |
| west | x = 1023 | y 41…139 | 96 → 224 |
| west | x = 637 | y 256…354 | 96 → 224 |
| north | y = 517 | x 706…814 | 96 → 224 |
| north | y = 637 | x 366…414 | 176 → 234 |
| east | x = 1563 | y 246…344 **and** y 426…524 | 86 → 214 |

**H6 = the south window at x 1306…1414, y −181.** It is the only south-facing opening, the only one
`SM_Home_Curtain` is modelled on (curtain x 1270…1558), and the only one that overlooks the
courtyard, the well (x 604…796, y −755…−644) and the entrance — precisely what spec §3.2 H6
requires ("the camera looks out at the courtyard, the well, the entrance").

---

## 4. The Y mirror, and where it applies

The importer maps OBJ `(x,y,z)` → UE `(x,−y,z)`. That reflection happens **inside the mesh data**.

- **Mesh actors → identity.** Applying a transform would double-apply the mirror.
- **Non-mesh actors → spec coordinates must be mirrored** or they land on the wrong side of the
  level. `U(x,y,z) = (x,−y,z)`.
- **Rotations: only YAW negates.** A reflection conjugates a rotation: `Rz(θ) → Rz(−θ)`, while pitch
  (about Y) and roll (about X) are unchanged. Verified by hand — spec `Moonlight` rot `(0,−58,215)`
  has forward `(−0.434,−0.304,−0.848)`; mirrored it must be `(−0.434,+0.304,−0.848)`, which is UE
  **yaw 145 = −215**. `R()` does exactly this.

Resulting Home layout in **UE** space: interior X 0…1560, Y −664…+184; courtyard Y +140…+1280;
**H6 window at x ≈ 1360, y = +181, facing +Y.** Therefore the dawn sun must *travel toward −Y* to
enter it, which UE rotator `(pitch −8, yaw −90)` does: forward `(0, −0.990, −0.139)`.

The tower is very nearly Y-symmetric, so its mirror is close to a no-op **except** the shop-window
pane (see **T4**).

---

## 5. Mismatches with the specifications

### Tower

| # | Item | Spec | Measured | Verdict |
|---|---|---|---|---|
| **T1** | Tank outer diameter | D11 = **6.80 m** | 696.00 (X) × 700.58 (Y); mean ≈ **6.98 m** | **+18 cm oversize.** X/Y differ by 4.6 cm because it is a low-poly cylinder. Cosmetic at this scale; does not touch the 160 cm Z4 ring walk, which is set by the deck, not the tank. |
| **T2** | Lamp room exterior | D20 = **2.60 m** | **2.40 m** (240×240) | **−20 cm.** Interior becomes 200 rather than 220. Still > the 164 capsule. Cosmetic. |
| **T3** | Z6 roof-deck walk surface | D18 = **19.80 m** | Tank roof top = **19.60 m**; the mesh named `RoofDeck` spans 19.60–21.70 and is the *lantern housing*, not a deck | **−20 cm.** The bridge deck *is* at 19.80 (its underside 18.94 = deck + kick plate, per D25), so the step from tank roof to bridge is 20 cm — **inside the 35 cm max step, so the player walks over it.** Cosmetic, not blocking. |
| **T4** | Shop-window pane position | D24 — a 130×180 opening, sill flush, centred on the bridge | Frame `SM_TowerWindow` Y −117.99…118.01 (centred on 0, as is the bridge at −82.99…83.01). Pane Y **81.01…211.01** — 130 wide but **146 cm off-centre, with 93 cm of it outside the frame** | **AUTHORING ERROR, corrected in the script.** The pane is placed at spec `(0,−146,0)` to centre it. Revert to `(0,0,0)` if the OBJ is re-exported centred. |
| **T5** | Service slots S1/S2/S3 | §2.2 puts them at Z **695 / 1095 / 1495**; D28 says 3 treads × 35 cm = a 105 cm drop; D26 says the enclosure is 178 tall | Placed at the spec Z values. The enclosure then spans 517…695, the treads 590…695, and **Z1's deck is at 400 — leaving a 190 cm gap** the player cannot cross | **SPEC ARITHMETIC IS BROKEN.** The treads do not reach the deck below. For a flush landing the slots belong at **578 / 978 / 1378** (deck + 178). Placed per spec; **this needs an LO ruling.** |
| **T6** | Prop mesh count | §3.1 lists **82** StaticMeshActors from 22 new meshes | **13** OBJs exist, of which 11 are structural → 21 actors after instancing | **61 actors short.** The prop layer must be authored. |

### Home

| # | Item | Spec | Measured | Verdict |
|---|---|---|---|---|
| **H1** | Room count | §3.2: eight zones H0…H7 | **One** 1560×800 room + courtyard + well | **BLOCKER for spec fidelity.** Partitions, kitchen, bathroom, bedroom, stairwell all absent. |
| **H2** | Agent height | §3.8:675 = **120 cm** | Furniture heights: table **76.19**, bed **76.19**, radiator **76.40**, chest **49.39** | **120 is refuted by the geometry.** A 120 cm agent clears all of it, so Recast would generate walkable navmesh **on top of the table, the bed and the radiator** and Grandpa's 192 cm capsule would walk into furniture. The script applies **190**. See §7.3. |
| **H3** | H1 "stairwell landing" as Grandpa's spawn | §3.8:680 | No stairwell exists | Substituted: just inside the entrance, which is the beat the spec actually needs (§3.3 "Grandpa is **AT THE DOOR**. Not hunting. Waiting."). Documented in the script. |
| **H4** | Door as `NavArea_Null` while closed | §3.8:678 | — | **Deliberately NOT baked.** It is a *dynamic* blocker toggled by the door-hold Blueprint (§3.7.3). A static one would make the finale unreachable. Listed as a skipped item in the script report. |
| **H5** | Which opening is the entrance | §3.2 H1 | `SM_Home_Door` leaf centre is at OBJ (195, −7) — but the room's south **interior** face is at Y −160, so the leaf sits **153 cm inside the room**, not in a wall | **AMBIGUOUS — needs a human.** The leaf may be mis-placed, or it may be an interior door. Grandpa and the PlayerStart are anchored to it as the only "Door"-named object on the courtyard side. |
| **H6** | Dawn sun intensity | §3.4.3 gives skylight 1.6 and sun *colour* (1.00, 0.90, 0.78) but **no sun intensity** | — | Script uses **8.0**, marked `[PROPOSED BY THIS SCRIPT]`. Rationale: 8.0 : 1.6 skylight ≈ a 5:1 sun-to-sky ratio, natural for an overcast dawn, and just above the Tower's verified moonlight 7.0. **Must be judged on a render, not on paper.** |
| **H7** | PPV values | none supplied | — | All `[PROPOSED BY THIS SCRIPT]`. Spec §3.4.1 requires a *separate* volume from the Tower's, which the script does. |

---

## 6. Actor rosters

### 6.1 L_TowerNight — 48 actors

| Class | Count | Names |
|---|---|---|
| StaticMeshActor | **21** | Tower_PumpHall, Tower_Shaft, Tower_Decks, Tower_Tank, Tower_RoofDeck, Tower_LampRoomGlass, Tower_Finial, Tower_Z7_Bridge, Tower_ShopWindow, Tower_ShopWindow_Glass, Tower_WindowGlowCard, Tower_Ladder_Z0_Z1 … Tower_Ladder_Z5_Z6 (6), Tower_ServiceSlot_Yard, Tower_ServiceSlot_S1_Z2Z1, _S2_Z3Z2, _S3_Z4Z3 |
| DirectionalLight | **1** | Moonlight_Tower |
| SkyLight | **1** | Skylight_Night |
| PointLight | **8** | Lamp_Z0, Lamp_Z1, Lamp_Z2, Lamp_Z3a, Lamp_Z3b, Lamp_Z4, Lamp_LampRoom, Window_Emissive |
| SpotLight | **2** | Spot_Grate_Z3, Spot_Grate_Z1 |
| ExponentialHeightFog | 1 | Fog_Shaft |
| LocalFogVolume | 1 | Fog_Roof |
| PostProcessVolume | 1 | PPV_Tower |
| NavMeshBoundsVolume | 1 | NavMeshBoundsVolume_Tower |
| RecastNavMesh | **1** | RecastNavMesh-Default |
| PlayerStart | 1 | PlayerStart_Tower |
| TargetPoint | 8 | TP_Z0 … TP_Z7 |
| BP_Threat | 1 | BP_Threat_C_0 |
| **Total** | **48** | 5 shadow-casting static lights + 1 dynamic (the player's flashlight) |

All scale values are 1.0 except the two spec-sanctioned ladder Z-scales: **0.286** (Z4→Z5, 120 cm
rise) and **0.571** (Z5→Z6, 240 cm rise) — `level_tower_spec_2026-09-27.md:244`.

### 6.2 L_HomeDawn — 38 actors

| Class | Count | Names |
|---|---|---|
| StaticMeshActor | **18** | Home_Walls, Home_Roof, Home_Ceiling, Home_Floor, Home_FloorWet, Home_Courtyard, Home_WindowFrames, Home_Glass, Home_Door_Entry, Home_Door_Inner, Home_Curtain_H6, Home_Stove, Home_Samovar, Home_Bed, Home_Table, Home_Radiator, Home_Chest, Home_Well |
| DirectionalLight | **1** | DawnSun_H6 |
| SkyLight | 1 | Skylight_Dawn |
| PointLight | **4** | Lamp_Vestibule, Lamp_MainRoom, Lamp_Stove, Lamp_Window_H6 |
| ExponentialHeightFog | 1 | Fog_Dawn *(authored at density 0.0 — see below)* |
| PostProcessVolume | 1 | PPV_HomeDawn |
| NavMeshBoundsVolume | 1 | NavMeshBoundsVolume_Home |
| NavModifierVolume | 1 | NavModifier_Well_Null |
| RecastNavMesh | **1** | RecastNavMesh-Default |
| PlayerStart | 1 | PlayerStart_Home |
| TargetPoint | 7 | TP_Courtyard, TP_Well, TP_Entrance, TP_MainRoom, TP_Bed, TP_Samovar, TP_Window_H6 |
| BP_Threat | 1 | BP_Threat_C_0 |
| **Total** | **38** | 2 shadow-casting static lights + 1 dynamic |

**Collision is deliberately off on three actors**, each for a stated reason: `Tower_WindowGlowCard`
(emissive card, must never block), `Home_FloorWet` (floor overlay, must not fight the floor),
`Home_Curtain_H6` (heavy cotton, 2-sided per Megascans §8.1 — you do not walk into a curtain).

**`Fog_Dawn` is authored at density 0.0 on purpose.** The task requires an ExponentialHeightFog;
spec §3.4.1 (quoting Megascans §6) states *"phase 4 has NO fog"*, and the §3.4.3 keyframe table gives
`FogDensity` 0.0 at game hours 4, 5 and 6. Both are honoured: the actor exists and is
Sequencer-driven, authored at its key-5 value.

---

## 7. Lighting tables

### 7.1 L_TowerNight

**EXACTLY ONE shadow-casting DirectionalLight.** A second triggers the engine warning at
`LightGridInjection.cpp:1899-1908`.

| Actor | Type | Spec (x, y, z) | Intensity | Radius | Colour | Shadows |
|---|---|---|---|---|---|---|
| Moonlight_Tower | Directional | (0, 0, 2400) rot (0, −58, 215) | 7.0 | — | (0.62, 0.68, 0.80) | **yes** |
| Skylight_Night | SkyLight | (0, 0, 2200) | 2.2 | — | (0.60, 0.66, 0.78) | no |
| Lamp_Z0 | Point | (0, 0, 300) | 300 | 900 | (1.00, 0.52, 0.18) | **yes** |
| Lamp_Z1 | Point | (250, 0, 620) | 300 | 900 | (1.00, 0.52, 0.18) | no |
| Lamp_Z2 | Point | (−250, 0, 1020) | 300 | 900 | (1.00, 0.52, 0.18) | no |
| Lamp_Z3a | Point | (250, 250, 1420) | 300 | 900 | (1.00, 0.52, 0.18) | no |
| Lamp_Z3b | Point | (−250, −250, 1420) | 300 | 900 | (1.00, 0.52, 0.18) | no |
| Lamp_Z4 | Point | (0, 0, 1820) | 300 | 900 | (1.00, 0.52, 0.18) | **yes** |
| Lamp_LampRoom | Point | (0, 0, 2070) | 120 | 400 | (1.00, 0.78, 0.45) | no |
| Window_Emissive | Point | (2560, 0, 2070) | 400 | 350 | (1.00, 0.84, 0.60) | no |
| Spot_Grate_Z3 | Spot | (0, 250, 1520) rot (0, −90, 0) | 1200 | 500 | (1.00, 0.52, 0.18) | **yes** |
| Spot_Grate_Z1 | Spot | (0, −250, 720) rot (0, −90, 0) | 900 | 450 | (1.00, 0.52, 0.18) | **yes** |

**Shadow-casting statics: 5** (1 directional + 2 point + 2 spot) — matches the spec census exactly.
**No fill lights**, per spec §6.3: *"Do not add fill lights. The temptation will be strong and it
will kill the level."* The unshadowed Z1–Z3 lamps are each room's key, cut off by the deck above.

Fog: `Fog_Shaft` density 0.030, height falloff 0.020, height offset −200, start 500, inscattering
(0.55, 0.60, 0.68) exp 4.0, directional inscattering (0.62, 0.68, 0.80) from 2000, fade 6000.
`Fog_Roof` (LocalFogVolume) at (0, 0, 2280), extent (700, 700, 400), density **0.060** — twice the
shaft, roof only. Requires `r.SupportLocalFogVolumes=True`, verified present at
`DefaultEngine.ini:235`.

Post-process `PPV_Tower`, unbound, priority 10, at (0, 0, 1000): min brightness **−2.0**,
bloom 0.9 / threshold 1.2, vignette 0.35, **saturation 0.72** (GDD:128 — only sodium and kiosk red
exist, so saturation goes *down*), contrast 1.15, temperature 6800, tint (4, 0, 0).

### 7.2 L_HomeDawn — the dawn

| Actor | Type | Spec (x, y, z) | Intensity | Radius | Colour | Shadows |
|---|---|---|---|---|---|---|
| **DawnSun_H6** | Directional | (0, 0, 2000) rot (0, −8, **90**) → UE (0, −8, 270) | **8.0** `[PROPOSED]` | — | (1.00, 0.90, 0.78) | **yes** |
| Skylight_Dawn | SkyLight | (780, 240, 240) | 1.6 | — | (1.00, 0.86, 0.70) | no |
| Lamp_Vestibule | Point | (195, 40, 200) | 300 | 900 | (1.00, 0.52, 0.18) | **yes** |
| Lamp_MainRoom | Point | (780, 240, 240) | 200 | 700 | (1.00, 0.88, 0.72) | no |
| Lamp_Stove | Point | (360, 428, 140) | 120 | 400 | (1.00, 0.62, 0.28) | no |
| Lamp_Window_H6 | Point | (1360, −150, 190) | 150 | 500 | (1.00, 0.84, 0.66) | no |

Skylight intensity and both key-5 colours are the spec's own §3.4.3 values. `Lamp_Vestibule` is the
only shadow-caster and the last lamp to go off at the finale (spec §3.4.3) — the house going dark
is the narrative beat, so it is load-bearing, not fill.

**Why the sun rotation is what it is.** H6 is at UE (x ≈ 1360, y = +181) facing **+Y** toward the
courtyard. A light travels along its **+X** axis, so to enter the window it must travel toward −Y
and downward. Spec-space `(roll 0, pitch −8, yaw 90)` mirrors to UE `(0, −8, 270)`, whose forward is
`(cos(−8)cos(270), cos(−8)sin(270), sin(−8)) = (0, −0.990, −0.139)` — travelling −Y, 8° above the
horizon. Spec §3.4.2 flags that **MegaLights does not support DirectionalLights**
(`RendererSettings.h:651`), so this sun takes the standard non-MegaLights path with
`r.RayTracing.Shadows=True` (ini:97) and VSM (ini:98) while the interior lamps run under MegaLights.
That mixed path is `UNVERIFIED` in this project and is a named acceptance test in the spec.

`PPV_HomeDawn`, unbound, priority 10, at (780, 240, 125): min brightness −1.0, bloom 1.1 / threshold
1.1 (spec key 5 "window bloom"), vignette 0.22, saturation 0.80, contrast 1.05, temperature 5200,
tint (6, 1, 0). All `[PROPOSED BY THIS SCRIPT]` — the spec supplies no Home post-process numbers,
and §3.4.1 explicitly requires this to be a **separate volume** from the Tower's, not a night
volume pushed warm.

---

## 8. Navigation

### 8.1 Numbers applied

| Parameter | Tower | Home | Engine property (`RecastNavMesh.h`) |
|---|---|---|---|
| Volumes | **1** | **1** | one per level, seams are where stealth AI pops |
| Centre (spec) | (0, 0, 1050) | (400, 0, 250) | — |
| Half-extent (spec) | (1100, 1100, 2400) | (1600, 1400, 450) | — |
| **Agent Radius** | **35.0** | **35.0** | `agent_radius` :730 |
| **Agent Height** | **190.0** | **190.0** | `agent_height` :734 |
| **Agent Max Slope** | **44.0** | **44.0** | `agent_max_slope` :738 |
| Agent Max Step | 35.0 | 35.0 | `nav_mesh_resolution_params[0].agent_max_step_height` :726 (+ deprecated :720) |
| Cell Size / Height | 19.0 / 4.0 | 19.0 / 4.0 | `nav_mesh_resolution_params[0]` :726 |
| **Tile Size UU** | **48.0** | **48.0** | `tile_size_uu` :691 |
| Min Region Area | 8.0 | 8.0 | `min_region_area` :742 |
| Merge Region Size | 20.0 | 20.0 | `merge_region_size` :746 |
| Max Simplification Error | 16.0 | 16.0 | `max_simplification_error` :757 |
| Runtime Generation | STATIC | STATIC | `runtime_generation` (NavigationData.h:583) |
| Force Rebuild On Load | true | true | `force_rebuild_on_load` (NavigationData.h:562) |

Plus `NavModifier_Well_Null` in the Home, an `ANavModifierVolume` with `AreaClass = NavArea_Null`
over the measured well (192×111×186), per spec §3.8:679. Belt-and-braces: the well is open-topped
with no floor, so Recast has no walkable surface inside it anyway.

### 8.2 Two claims in the task brief are refuted by the engine

**"TileSizeUU 24 (not 48)" is impossible.** `RecastNavMesh.h:690` carries
`meta=(ClampMin = "300.0")`. A 24 cm tile is clamped to 300 on write. The string `TileSizeUU` appears
**nowhere** in `Research/`, and the only statement in the authoritative spec is
`level_tower_spec_2026-09-27.md:1051` — *"48 / 4 cm — UE defaults; do not change without a reason."*
**The script applies 48.**

**"NavMeshBoundsVolume centre (0,0,1050) half (1600,1400,2400)" is a retracted source.** The
brief's X/Y comes from `BUILD_ORDER.md:252-253`, which the spec explicitly declares **WRONG** at
`level_tower_spec_2026-09-27.md:1009-1016` for four independent reasons, the first being that its
Z half-extent of 450 centred at 250 tops out at **+700 cm = 7.0 m** — leaving **four of the tower's
seven decks with no navmesh at all**. The adopted value is half-extent **(1100, 1100, 2400)**
(spec:1024). **The script applies (1100, 1100, 2400).**

### 8.3 "Agent Max Climb 35" is not settable in UE 5.8

The brief and the spec both ask for it. Grepping `RecastNavMesh.h` for `MaxClimb`, `ClimbInTiles`
and `AgentMaxClimb` returns **nothing**. The only `AgentMaxClimb` in the module is
`RecastNavMeshGenerator.h:86`, a plain C++ build parameter with no `UPROPERTY`. There is no
serialisable max-climb property on the actor.

What 5.8 actually reads per-resolution is `FNavMeshResolutionParam::AgentMaxStepHeight`
(default **35**, `RecastNavMesh.h`), which the script sets on both the array and the deprecated
property. The report prints this as **NOT SETTABLE** rather than pretending it applied.

### 8.4 The Home's agent height — a documented override

Spec §3.8:675 says **120 cm**. The script applies **190 cm**. The arithmetic against the measured
geometry is decisive:

- Table **76.19 cm**, bed **76.19 cm**, radiator **76.40 cm**, chest **49.39 cm**. A 120 cm agent
  clears all four, so Recast generates **walkable navmesh on top of the furniture** and Grandpa's
  192 cm capsule walks into it. 190 cm clears none of them.
- The spec's stated reason — *"a 120 cm agent also fits under the corridor's low transom panels,
  which is how a 192 cm Grandpa is kept out of the corridor"* — is **inverted**. A shorter agent
  generates navmesh *under* a low transom, which **admits** him. Excluding a body requires an agent
  height at or above the body **and** above the opening — the same `>=` relationship the Tower uses
  for its 178 cm slots. There is additionally **no transom or bulkhead in the authored geometry**
  to exclude him from, so 120 buys nothing here.
- The Tower spec §5.3:1046 independently rejects 120 outright: *"A 120 cm agent would generate
  navmesh through 178 cm slots and destroy the level's central mechanic."*

**This override is flagged in the script's own report and needs an LO ruling.**

---

## 9. How to verify — including how to prove the agent numbers took

A cvar or a log line **cannot** prove a Recast property (see `AGENTS.md` §2.6: a boot log records
`Set CVar` only on *change*, and a plugin cvar always logs `deferred`). Read the values off the
actor.

**Running it**

```powershell
E:\GNight\_staging\build\run_tower_home.ps1 -DryRun     # prints the plan, changes nothing
E:\GNight\_staging\build\run_tower_home.ps1 -Execute    # controlled window only
```

The runner reuses `rebuild_and_launch.ps1`'s guard pattern verbatim: same editor path, same MCP
flags, same `PackageRestoreData.json` `RestoreEnabled=false` pre-arm (UTF-16LE, no BOM), same
`/mcp` initialize poll. Additions are only a `-Execute` interlock and log-driven waits. One editor
process per script, then a clean relaunch — because asset reads can be stale immediately after an
import.

**Per-level checks**

1. Select `RecastNavMesh-Default` → RecastNavMesh → **Generation**: Radius `35.0`, Height `190.0`,
   Slope `44.0`, Tile Size UU `48.0`.
2. Console `NavigationSystemV1`, then **P** on the Recast actor for on-screen tile debug.
3. PIE + `showflag Navigation`.
4. **Tower, the decisive test** (spec §5.2 lock 2): with agent height 190, the **178 cm service
   slots must generate NO navmesh**. If they do, the height did not take and the level's central
   mechanic is deleted. Also confirm navmesh is *not* on the grating edges (45 cm inset).
5. **Home, the decisive test:** navmesh must **not** appear on top of the table, bed, radiator or
   chest. If it does, agent height is too low — this is the specific failure the 190 override
   prevents.
6. **Home, the dawn:** View → Show → Light Channels. `DawnSun_H6` must light the interior floor
   through the south window and the courtyard beyond it from **+Y**. If the room is lit from the
   wrong side, the yaw is mirrored.
7. `Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[TOWER\]|\[HOME\]|RecastNavMesh'`
8. Read the captured log in `_staging\build\logs\`.

Both scripts print, at the end: actor count by class, every import with pass/fail, every property
that failed to set, the applied Recast settings, and every actor whose mesh failed to load.

---

## 10. Known risks

### 10.1 The imports are DESTRUCTIVE

Both scripts set `replace_existing = True` and `replace_existing_settings = True`. Re-running them
**overwrites** `/Game/Art/Tower/SM_*` and `/Game/Art/Home/SM_*` in place, including the imported
materials. Anyone who has hand-edited those assets loses that work.

**Fresh-name alternative:** change `IMPORT_DEST` to `/Game/Art/Tower_v2` / `/Game/Art/Home_v2`, or
set `destination_name` to a suffixed name (`SM_TowerShaft_v2`). Both are one-line edits at the top
of each script. Nothing else needs to change, because no other asset references these meshes yet.

### 10.2 Can Grandpa ever reach the player on the Tower? — the design question

**Short answer: no, by construction, and that is the intended design. It is not a navmesh bug. It
is, however, a hard blocker for the CHASE_2 beat, and the way the vertical links are authored is a
live landmine.**

The confinement is five independent mechanisms, all in already-compiled code:

| Mechanism | Value | Source |
|---|---|---|
| No ledge-walking | `bCanWalkOffLedges = false` | `GNThreat.cpp:42` |
| Cannot leave the ground plane | `JumpZVelocity = 0.0f` | `GNThreat.cpp:43` |
| Every state moves with `MoveToLocation` | Recast-only, no other primitive | `GNThreat.cpp:565, 577, 595` |
| All 6 `NavLinkProxy` saved `bEnabled = False` | spec §5.5 | `level_tower_spec:1076-1085` |
| The 178 cm slots generate no navmesh | 178 < agent height 190 | spec §5.2 lock 2 |

This is the level's central conceit — GDD:152 *"Дед-эндоскелет ходит ВНИЗУ"*, and spec §5.7:1124
calls it *"a safety property here, not a limitation."* The player climbs away from him; the whole
climb is a stealth-against-a-thing-that-cannot-follow. **On that reading, correct, and the level
is better for it.**

**But two things make it a blocker rather than a detail:**

1. **CHASE_2 is unimplementable as authored.** Spec §5.5 requires `BP_ChaseActivator` to set
   `AgentWidth = 70`, `AgentHeight = 190` **and** `Enabled = True` on all six links *in one
   Blueprint function*, or Grandpa's verticality **fails silently**.
2. **The link widths make the silent failure permanent.** The six links are **60 cm** wide against
   a **70 cm** agent diameter, so Recast would reject them *even if enabled*. Spec §5.5:1087 calls
   this "intentional and load-bearing" — it forces the CHASE_2 designer to look at what they are
   doing. The trap is that someone who flips `bEnabled` in the Details panel sees **no change**,
   concludes the links are broken, and "fixes" them by widening to 70+ — at which point Grandpa
   *can* climb, silently destroying the level's central mechanic.

**Verdict: acceptable design for the climb; a blocker for CHASE_2; and a documented trap that must
be surfaced in the Blueprint, not left to the Details panel.** The links are not created by these
scripts (they are spec'd but omitted — §1). Someone must own that Blueprint before the Tower can
be called playable.

### 10.3 A live bug in `L_ParkNight` that these scripts do not touch

The existing `L_ParkNight` `RecastNavMesh` carries **no agent override**, so it runs on the UE
defaults **radius 34 / height 144** — both **below the player's 164 cm capsule**
(`GNCharacter.cpp:23`). Grandpa in the Park is pathing on a navmesh that is shorter than the body
walking on it. This is a bug in a level that already exists, not in these two, and neither script
touches it. It should be fixed in the Park.

### 10.4 Other risks

- **Asset reads can be stale right after import.** Both scripts save the level at the end, and
  `run_tower_home.ps1` restarts the editor between them. Verify mesh/material binding **after** a
  restart, not from the import report.
- **`SM_TowerWindow_Glass` corrective offset (T4).** If someone re-exports that OBJ centred and
  forgets to remove the `(0,−146,0)` offset, the pane will be 146 cm off again. The script prints
  this in its notes.
- **The Tower's prop layer does not exist** (T6, 61 actors short). The level will read as a bare
  structure. That is honest but it is not "no greybox" yet.
- **The Home is one room** (H1). The dawn rig, the H6 framing and the well all work, but the
  mirrored-loop circulation the spec is built on (courtyard → vestibule → corridor → kitchen →
  main room → window) has nothing to flow through.
- **The service-slot arithmetic is broken** (T5) and the levels are unplayable end-to-end until it
  is ruled on: a 190 cm gap between the last tread and the deck below.
- **The dawn sun intensity and the whole `PPV_HomeDawn` grade are unproven** (H6, H7). Auto-exposure
  is Histogram with bias 1.0 (`DefaultEngine.ini:196-197`); judge them on a render.
- **The mixed MegaLights / DirectionalLight path is unproven in this project** (spec §3.4.2:554).
  Measure `stat GPU` and `stat Lumen` before signing off the dawn.
- **Material assignment is a placeholder pass.** The spec's four ambientCG materials are verified
  present and are applied as overrides, but the OBJs' own `usemtl` groups
  (`GN_Tower_Metal`, `M_SM_Home_*`) import as generated materials that will need replacing with the
  real families.
