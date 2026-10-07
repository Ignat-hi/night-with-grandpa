# Park lamp mount plan - 2026-10-07 (READ-ONLY lane; nothing was edited, built or opened)

Scope: `L_ParkNight`, 11 `PointLight`s, 11 `AAA_Lamp_NN` housings (`SM_Park_Lamp`). Output of this
lane is this file only. Every number below came from a command run in this session; anything else is
marked `UNVERIFIED`.

---

## 0. Findings that change the brief (read first)

| # | Brief said | Measured | Evidence |
|---|---|---|---|
| 1 | "`w13_park_census.json` has the lights" | ⛔ **It has NONE.** `w13_park_census.py:118-130` records only `StaticMeshActor`s (+2 `PlayerStart`, 1 `TargetPoint`); a `PointLight` has no `static_mesh_component`, so it `continue`s out. The file's only light fact is `class_histogram.PointLight = 11`. **Light positions come from `_staging/build/art_pass_park_probe.json` `lights[]`** - git-dated 2026-09-30 15:47, `actor_count=62`, i.e. **7 days and ~250 actors stale**. XY of all 11 lights equals XY of the 11 `AAA_Lamp_NN` housings in the *fresh* census exactly, which cross-validates them, but the live light positions are `UNVERIFIED` until the engine lane's precondition assert (§3) runs | `w13_park_census.json` keys; probe `level`/`actor_count` |
| 2 | "334 records" | **292 unique actor records** (289 mesh + 2 `PlayerStart` + 1 `TargetPoint`). The list entries sum to **333**, because `walls`(17) `gates`(1) `fences`(6) `ground`(17) are subsets of `meshes`. 334 is not reproducible | `len()` of each list |
| 3 | "7 light origins buried inside 80 cm wall solids" | ⚠ **Half right.** In XY all 7 lights (`PointLight_4..10`) are inside a wall footprint. **In 3D no light origin is inside any wall:** the lights are at z=700, walls top out at z=220, so each is **480 cm above** the wall. What IS buried is the **housing**: the base of `AAA_Lamp_05..11` (z=0) is inside the wall AABB for **7/7** | §1 table, `light3D_in_wall=no`, `base_in_wall=yes` |
| 4 | (not in brief) | ⛔ **All 11 housings are knocked over, not standing.** `art_pass_park_v2.py:1846` sets `"yaw": (37.0*i)%360, "pitch": 0, "roll": 0` and `:1695` builds `unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])`. **`unreal.Rotator` is `(roll, pitch, yaw)`** (project precedent: `build_home_umap.py:253`, `cleanup_orphan_audio_volumes.py:1291` uses `roll=/pitch=/yaw=` keywords). So `yaw=37*i` was applied as **pitch**. Reproduced **11/11** by arithmetic: `37*i mod 360` normalised to UE `(pitch,yaw,roll)` equals the census `rot` for every lamp (e.g. i=3: 111 -> `(69,180,180)`; i=8: 296 -> `(-64,0,0)`). The census AABBs agree: `AAA_Lamp_03` z-range -310..59, `AAA_Lamp_05` -703..6 - upside-down and sunk underground | python run, `rot reproduced 11/11` |
| 5 | (not in brief) | ⛔ **The 4 `PH_dead_tree_trunk` actors (`AAA_DeadTrunk_01..04`) have AABBs ~30 km wide** (e.g. `_01` x -16411..14099, `_04` z -15310..14214). Mesh is 305 cm (`art_pass_park_v2.py` comment: "65 m log"); 30 510 cm span = 305.1 x ~100, i.e. an actor scale of 100 on a centimetre mesh, plus the same `Rotator` bug (their rots are the same 0/37/74/69 sequence). **They poison any AABB containment test**: the first negative control `(0,0,5000)` came back *inside* 3 meshes - exactly these. Excluded below, negative control then clean. Fixing them is OUT OF SCOPE for this lane and is a separate defect | census rows; negative control run |
| 6 | "`SM_industrial_wall_lamp` ... unreferenced" | True **for the park only**. Byte scan of the `.umap`s: `L_FactoryNight` x2, `L_TowerNight` x2, `L_ParkNight` x0, `L_HomeDawn` x0. `art_pass_tower.py:482` places one (`Tower_Sconce_Z3`, `rot=(90,0,0)`) - see §2.3, it is a conflicting orientation precedent | byte scan |
| 7 | "`ParkWallLamp` phantom (0 hits)" | **Confirmed**: 0 in all four `.umap`s | byte scan |
| 8 | (not in brief) | **The shipped spawn is outside the wall ring**: `PlayerStart_1` `(-2500, 4400, 124)` (label `PlayerStart_PIEGate`); `PS_Ignat` `(2100,-2100,200)` is also outside (x>1840, y<-1190). `park_play_space_resolution_2026-10-06.md:301`, receipts `player=(-2500,4400,100)`. "Render from the actual spawn" therefore means **from outside the ring, ~3.2-5.5 km from the lamps** | census `starts` |

---

## 1. Per-light table (from `w13_park_census.json` + probe `lights[]`)

**Instrument proof (done before any number below was trusted):**
- Parse: 289 mesh records, **0** missing `aabb_*`, **0** where `aabb` centre/half-size disagrees with `bounds_origin`/`bounds_extent` (tol 0.2 cm).
- Positive control: **17/17** `ParkWall_*` `bounds_origin` points are inside their own AABB; `(-1440,1500,110)` is inside `ParkWall_N0`, `(-1440,1400,110)` is not.
- Negative control: `(0,0,5000)` inside **0** meshes after excluding the 4 giant dead-trunk actors (inside 3 of them if not excluded - finding 5). All "inside" results below exclude those 4 and the ground slab (top z=7.1).
- "Structural" = 30 actors: 17 `ParkWall_*`, `SM_large_iron_gate`, `SM_Gazebo`, `SM_Carousel`, 6 `SM_Park_Chain`, 2 `SM_concrete_road_barrier`, `SM_horse_statue_01`, `SM_marble_bust_01`, (count from the script's own filter).

Wall solids (from census): all 17 are **220 cm tall, 80 cm thick** (N: y 1460..1540; S: y -1190..-1110; W: x -1840..-1760; E: x 1760..1840). Housing = `AAA_Lamp_NN` (`SM_Park_Lamp`) at the light's XY, z=0; `Lamp_NN` <-> `PointLight_(NN-1)` (XY identical).

| Light (pos cm) | Nearest structural (XY dist to AABB) | Nearest structural (3D dist) | Light origin inside wall solid (3D)? | Light XY inside wall footprint? | Housing base (x,y,z=5) inside wall AABB? | Housing rot as authored -> as placed |
|---|---|---|---|---|---|---|
| `PointLight_0` (989.95, 989.95, 700) | `ParkWall_N3` 470 | N3 671.8 | no | no | no (inside canopy AABBs only) | yaw37 -> pitch 37 (leaning) |
| `PointLight_1` (-989.95, 989.95, 700) | `ParkWall_N1` 470 | N1 671.8 | no | no | no | 74 -> pitch 74 (near-horizontal) |
| `PointLight_2` (-989.95, -989.95, 700) | `ParkWall_S0` 120 | S0 494.8 | no | no | no | 111 -> `(69,180,180)` inverted |
| `PointLight_3` (989.95, -989.95, 700) | `ParkWall_S3` 120 | S3 494.8 | no | no | no | 148 -> `(32,180,180)` inverted |
| `PointLight_4` (-1200, 1500, 700) | `ParkWall_N0` **0** | N0 480 | **no (480 above)** | **yes** | **yes `ParkWall_N0`** | 185 -> `(-5,180,180)` inverted |
| `PointLight_5` (0, 1500, 700) | `ParkWall_N2` **0** | N2 480 | no (480 above) | **yes** | **yes `ParkWall_N2`** | 222 -> `(-42,180,180)` inverted |
| `PointLight_6` (1200, 1500, 700) | `ParkWall_N4` **0** | N4 480 | no (480 above) | **yes** | **yes `ParkWall_N4`** | 259 -> `(-79,180,180)` inverted |
| `PointLight_7` (-1200, -1150, 700) | `ParkWall_S0` **0** | S0 480 | no (480 above) | **yes** | **yes `ParkWall_S0`** | 296 -> `(-64,0,0)` |
| `PointLight_8` (1200, -1150, 700) | `ParkWall_S3` **0** | S3 480 | no (480 above) | **yes** | **yes `ParkWall_S3`** | 333 -> `(-27,0,0)` |
| `PointLight_9` (-1800, 400, 700) | `ParkWall_W2` **0** | W2 480 | no (480 above) | **yes** | **yes `ParkWall_W2`** | 10 -> `(10,0,0)` |
| `PointLight_10` (1800, 400, 700) | `ParkWall_E2` **0** | E2 480 | no (480 above) | **yes** | **yes `ParkWall_E2`** | 47 -> `(47,0,0)` |

**Counts:** lights 11 · XY inside a wall footprint **7** · light origin inside a wall solid in 3D **0** · housing base inside a wall AABB **7** · housings with non-upright rotation **11/11** (5 inverted; of the other 6 only `AAA_Lamp_10` is within 10 deg of upright) · lights within the authored 300 cm wall band but off-wall **2** (`_2`,`_3`, 120 cm from the S face) · lights with no wall within 300 cm **2** (`_0`,`_1`, 470 cm).
Caveats: the census AABB is the axis-aligned world box of the **tilted** lamps, so lamp AABBs are not lamp footprints; tree-canopy AABBs contain the lamp base/light in 5 rows - that is a bounding box around foliage, **not solid**, and is not counted as burial.

---

## 2. Proposed fix per light - (actor, new location, mount mesh)

### 2.0 Mesh paths - all verified on disk

| Mesh | Path | On disk | Bytes |
|---|---|---|---|
| `SM_Park_Lamp` | `/Game/Art/Park/SM_Park_Lamp.SM_Park_Lamp` | `Content\Art\Park\SM_Park_Lamp.uasset` | 1 124 421 |
| `SM_Park_LampB` (fallback only) | `/Game/Art/Park/SM_Park_LampB.SM_Park_LampB` | `Content\Art\Park\SM_Park_LampB.uasset` | 740 118 |
| `SM_industrial_wall_lamp` | `/Game/Art/PH_Props/SM_industrial_wall_lamp.SM_industrial_wall_lamp` | `Content\Art\PH_Props\SM_industrial_wall_lamp.uasset` | 191 938 |

No other mesh is used. (`Content\Art\Park\_tmpv2_SM_Park_Lamp_*` are leftover temp files, not assets.)

Dimensions used (derived, **not** read from the `.uasset`):
- `SM_Park_Lamp`: glTF `street_lamp_01_1k.gltf` accessors (Y-up metres): total h 3.8706 m, base half-width x 0.352 / z 0.193; globe (glass) y 3.1377..3.5095; **bulb y 3.2271..3.3016**. Actor scale = 700/387.06 = **1.8086**. Cross-check against the census: `AAA_Lamp_10` (pitch 10) AABB z-max 700.3 and y-range +-34.9 (= 19.32 x 1.8086) and x +63 (= 35.2 x 1.8086) all match. => upright lamp: 700 cm tall, **bulb centre z ~ 590.4**, globe z 567.5..634.8. **The current light at z=700 is at the very top of the 700 cm mesh, i.e. on/in the cap, not at the bulb.** Whether the cap is solid at the pole axis is `UNVERIFIED`.
- `SM_industrial_wall_lamp`: probe `bounds` `size_cm [27.3, 14.0, 43.0]`, `origin_cm [0, 7, 0]`, `extent_cm [13.7, 7, 21.5]` => occupies local **Y 0..14**, X +-13.7, Z +-21.5; pivot on a Y-end face and Z-centred. Scale 1 (family B).

### 2.1 Plaza lamps - `PointLight_0..3` (`AAA_Lamp_01..04`, mesh stays `SM_Park_Lamp`)

| Actor | New location | New rotation (roll,pitch,yaw) | Scale | Mount mesh |
|---|---|---|---|---|
| `AAA_Lamp_01` | unchanged (989.95, 989.95, 0) | (0, 0, 37) | **read, keep (~1.8086)** | `SM_Park_Lamp` |
| `AAA_Lamp_02` | (-989.95, 989.95, 0) | (0, 0, 74) | keep | `SM_Park_Lamp` |
| `AAA_Lamp_03` | (-989.95, -989.95, 0) | (0, 0, 111) | keep | `SM_Park_Lamp` |
| `AAA_Lamp_04` | (989.95, -989.95, 0) | (0, 0, 148) | keep | `SM_Park_Lamp` |
| `PointLight_0..3` | XY unchanged, **z 700 -> 590.4** (bulb centre) | n/a | n/a | n/a |

The only defect here is the rotation (finding 4). The light move to the bulb is **conditional**: a shadow-casting light (these 4 have `shadows=1`) enclosed by the globe may be fully blocked. The engine lane must test `SM_Park_Lamp` component `cast_shadow=False` (property name `UNVERIFIED`) on the 4 plaza lamps, else fall back to leaving the light at z=700 and judging from the render.

### 2.2 Wall lamps - `PointLight_4..10` (`AAA_Lamp_05..11` re-meshed to `SM_industrial_wall_lamp`)

Default = **interior (plaza-side) face**; decision D1 below. Mount z=170 (lamp spans 148.5..191.5, wall top 220). Light 24 cm off the wall face (lamp is 14 cm deep, +10 cm clearance), z=170. Projection direction uses the assumption "lamp projects along local +Y from its pivot" (`UNVERIFIED`, §2.3). Yaw maths: local +Y -> (-sin(yaw), cos(yaw)); N face needs (0,-1) -> yaw 180; S needs (0,+1) -> yaw 0; W needs (+1,0) -> yaw -90; E needs (-1,0) -> yaw 90.

| Light | Actor (re-mesh) | Wall / face plane | New actor location | Yaw | New light location |
|---|---|---|---|---|---|
| `PointLight_4` | `AAA_Lamp_05` | `ParkWall_N0` interior face y=1460 | (-1200, 1460, 170) | 180 | (-1200, 1436, 170) |
| `PointLight_5` | `AAA_Lamp_06` | `ParkWall_N2` y=1460 | (0, 1460, 170) | 180 | (0, 1436, 170) |
| `PointLight_6` | `AAA_Lamp_07` | `ParkWall_N4` y=1460 | (1200, 1460, 170) | 180 | (1200, 1436, 170) |
| `PointLight_7` | `AAA_Lamp_08` | `ParkWall_S0` interior face y=-1110 | (-1200, -1110, 170) | 0 | (-1200, -1086, 170) |
| `PointLight_8` | `AAA_Lamp_09` | `ParkWall_S3` y=-1110 | (1200, -1110, 170) | 0 | (1200, -1086, 170) |
| `PointLight_9` | `AAA_Lamp_10` | `ParkWall_W2` interior face x=-1760 | (-1760, 400, 170) | -90 | (-1736, 400, 170) |
| `PointLight_10` | `AAA_Lamp_11` | `ParkWall_E2` interior face x=1760 | (1760, 400, 170) | 90 | (1736, 400, 170) |

Mount mesh for all 7: `SM_industrial_wall_lamp`, **scale (1,1,1) explicitly** (the existing actors carry ~1.8086; leaving it would give a 78 cm lamp). Component material overrides: clear them (`UNVERIFIED` whether any exist).

**Alternate exterior faces** (use if D1 chooses spawn-facing; light = face +/- 24 cm outward; lamp yaw flips 180):
N: face y=1540, yaw 0, light (x, 1564, 170) · S: face y=-1190, yaw 180, light (x, -1214, 170) · W: face x=-1840, yaw 90, light (-1864, 400, 170) · E: face x=1840, yaw -90, light (1864, 400, 170).

**D1 (owner decision, not mine):** interior vs exterior. The spawn is outside the ring to the NW (finding 8), so the N-wall lamps are seen from the outside and the interior ones only through the gate/over the wall. Default is interior because the plaza is where the corner lamps already are; the eyes-gate (§4) decides.

**Intensity consequence (UNVERIFIED):** moving 7 lights from z=700 to z=170 changes the lit pools from a 1600 cm radius at 7 m height to a 1600 cm radius at 1.7 m: much brighter wall washes, tighter floor pools. `intensity=700`/`atten=1600` are not changed by this plan; whether they need retuning is an eyes-gate verdict.

**Fallback (Option B), if the wall-lamp orientation cannot be resolved:** `SM_Park_Lamp` upright, 120 cm inboard of the interior face, yaw 0 (N/S) or 90 (W/E), light at (same XY, 590.4). N: (x, 1340), S: (x, -990), W: (-1640, 400), E: (1640, 400). ⚠ S-wall posts at (+-1200,-990) sit 210 cm from the plaza lamps at (+-989.95,-989.95): crowded duplicate row; prefer shifting to y=-1030. Not preferred.

### 2.3 What is NOT proven about the wall lamp (do not skip)
- **Which end of local Y is the back plate** is `UNVERIFIED`. `origin_cm.y=+7` only says the mesh spans Y 0..14.
- **Conflicting precedent:** `art_pass_tower.py:482` places `SM_industrial_wall_lamp` with `rot=(90,0,0)` through `unreal.Rotator(*rot)`, which is roll=90. A roll of 90 about X maps local +Y to +Z, i.e. the author treated a different axis as the projection axis. Neither placement has a recorded render, so the tower precedent neither confirms nor refutes mine.
- **The wall may not be a flat slab.** The census gives a bounding box; `SM_ParkWall` may carry relief, so a plate flush to the AABB face may float or clip. `UNVERIFIED`.
- Therefore: the engine lane **probes one lamp first** (spawn-free: re-mesh `AAA_Lamp_05` only, render a close-up, read the PNG) and only then applies the other six. A 7-up change before a 1-up eyes check is how the prior art got built wrong.

---

## 3. Engine-lane Python (unreal) - snippet shape

Honours: complete transform (loc, rot, scale all set explicitly, scale **read** not defaulted - `set_actor_transform` treats omitted fields as identity); park meshes are metres at scale 100 vs lights/lamps cm (**this edit touches neither the walls nor the gazebo/carousel/ground, and takes every position in cm straight from the census**); `load_level` once; map name asserted 3 ways; `Rotator` by keyword.

```python
import json, math, unreal

MAP  = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT  = r"E:\GNight\_staging\w14_lamp_mount_result.json"
res  = {"errors": []}

# ---- load ONCE, assert the map 3 ways (AGENTS.md section 3 trap 7) -----------
loaded = unreal.EditorLoadingAndSavingUtils.load_map(MAP)          # no second load_map anywhere
ell    = unreal.EditorLevelLibrary
w      = ell.get_editor_world()
res["map"] = {"loaded_name": loaded.get_name(), "editor_world": w.get_name(),
              "loaded_path": loaded.get_path_name()}
assert loaded.get_name() == "L_ParkNight"
assert w.get_name() == "L_ParkNight"
assert loaded.get_path_name() == MAP + ".L_ParkNight"
# third leg, independent of Python: the engine's own "LogPlayLevel ... UEDPIE_0_L_ParkNight"
# line in the log of THIS run (grep it after the run; paste it into the result).

# ---- index actors. find_actors(name=) filters LABEL; do not use it for counts -
eas  = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = list(eas.get_all_level_actors())
by_label = {a.get_actor_label(): a for a in acts}
lights   = {a.get_name(): a for a in acts if a.get_class().get_name() == "PointLight"}
assert len(lights) == 11, len(lights)

V = lambda x, y, z: unreal.Vector(x, y, z)
def near(a, b, t=0.6): return all(abs(p - q) <= t for p, q in zip(a, b))
def loc3(a): v = a.get_actor_location(); return (v.x, v.y, v.z)

PLAZA = {  # label -> (expected current xy, yaw)
 "AAA_Lamp_01": ((989.95, 989.95), 37.0), "AAA_Lamp_02": ((-989.95, 989.95), 74.0),
 "AAA_Lamp_03": ((-989.95, -989.95), 111.0), "AAA_Lamp_04": ((989.95, -989.95), 148.0)}
WALL = {   # label -> (light name, actor xyz, yaw, light xyz)
 "AAA_Lamp_05": ("PointLight_4",  (-1200, 1460, 170), 180.0, (-1200, 1436, 170)),
 "AAA_Lamp_06": ("PointLight_5",  (0,     1460, 170), 180.0, (0,     1436, 170)),
 "AAA_Lamp_07": ("PointLight_6",  (1200,  1460, 170), 180.0, (1200,  1436, 170)),
 "AAA_Lamp_08": ("PointLight_7",  (-1200,-1110, 170),   0.0, (-1200,-1086, 170)),
 "AAA_Lamp_09": ("PointLight_8",  (1200, -1110, 170),   0.0, (1200, -1086, 170)),
 "AAA_Lamp_10": ("PointLight_9",  (-1760, 400, 170),  -90.0, (-1736, 400, 170)),
 "AAA_Lamp_11": ("PointLight_10", (1760,  400, 170),   90.0, (1736,  400, 170))}
LIGHT_FOR_PLAZA = {"AAA_Lamp_01": "PointLight_0", "AAA_Lamp_02": "PointLight_1",
                   "AAA_Lamp_03": "PointLight_2", "AAA_Lamp_04": "PointLight_3"}
BULB_Z = 590.4

# ---- PRECONDITIONS: stale census must match the live level (lights are 7 days old)
for lab, (xy, _) in PLAZA.items():
    a = by_label[lab]; assert near(loc3(a)[:2], xy), (lab, loc3(a))
for lab, (ln, *_r) in WALL.items():
    a = by_label[lab]; assert near(loc3(lights[ln])[:2], loc3(a)[:2]), (ln, lab)
    assert abs(loc3(lights[ln])[2] - 700.0) < 0.6, (ln, loc3(lights[ln]))

wall_lamp = unreal.load_asset("/Game/Art/PH_Props/SM_industrial_wall_lamp.SM_industrial_wall_lamp")
assert wall_lamp is not None
bounds = wall_lamp.get_bounds()                    # ONE BoxSphereBounds, not a tuple
res["wall_lamp_bounds"] = {"origin": str(bounds.origin), "extent": str(bounds.box_extent)}
# expected origin ~ (0, 7, 0), extent ~ (13.7, 7, 21.5): abort on a mismatch
assert abs(bounds.origin.y - 7.0) < 0.5 and abs(bounds.box_extent.y - 7.0) < 0.5

def place(actor, loc, yaw, scale):
    # COMPLETE transform, three separate explicit calls; never rely on defaults.
    actor.set_actor_location(V(*loc), False, False)
    actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)   # keywords!
    actor.set_actor_scale3d(V(*scale))

# ---- PLAZA: fix rotation only, KEEP scale read from the actor ----------------
for lab, (xy, yaw) in PLAZA.items():
    a = by_label[lab]; s = a.get_actor_scale3d()
    assert 1.7 < s.x < 1.9 and abs(s.x - s.z) < 1e-3, (lab, s)   # expect ~1.8086, uniform
    place(a, loc3(a), yaw, (s.x, s.y, s.z))
    lt = lights[LIGHT_FOR_PLAZA[lab]]
    lt.set_actor_location(V(xy[0], xy[1], BULB_Z), False, False)  # see section 2.1 shadow caveat

# ---- WALL: re-mesh, scale (1,1,1), clear overrides, place --------------------
for lab, (ln, aloc, yaw, lloc) in WALL.items():
    a = by_label[lab]
    comp = a.static_mesh_component
    comp.set_static_mesh(wall_lamp)
    for i in range(comp.get_num_materials()):
        comp.set_material(i, None)
    place(a, aloc, yaw, (1.0, 1.0, 1.0))
    lights[ln].set_actor_location(V(*lloc), False, False)

# ---- POST-CHECK: re-read, do not trust the setters ---------------------------
for lab in list(PLAZA) + list(WALL):
    a = by_label[lab]; o, e = a.get_actor_bounds(False)
    res[lab] = {"loc": loc3(a), "rot": str(a.get_actor_rotation()),
                "aabb_min": (o.x-e.x, o.y-e.y, o.z-e.z), "aabb_max": (o.x+e.x, o.y+e.y, o.z+e.z)}
# plaza lamps must be upright: z_min ~ 0 and z_max ~ 700; wall lamps ~43 cm tall at z 148..192
json.dump(res, open(OUT, "w"), indent=1, default=str)
# Save only after the render gate (section 4): unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
```

Contract notes for whoever runs it: do **not** wrap any step in a bare `except: pass`; `AStaticMeshActor` has no `.static_mesh` (use `static_mesh_component.static_mesh`, `w13_probe.json`); `get_bounds()` returns one object; the PlayerStart/LogPlayLevel third assert must be pasted from the log. The 4 giant `PH_dead_tree_trunk` actors are **not touched** by this script.

---

## 4. Acceptance criteria

**Numeric (from the post-check JSON, each must hold):**
1. 11/11 lamp actors present with the expected labels; 4 plaza + 7 wall; `PointLight` count still 11.
2. Plaza lamps: AABB z-min within [-5, 10], z-max within [690, 710]; rotation `(0,0,yaw)` read back.
3. Wall lamps: AABB size ~ 27 x 14 x 43 (+-2 cm) with its 14 cm axis along the wall normal, and **back face within 1 cm of the wall face plane** (N y=1460, S y=-1110, W x=-1760, E x=1760); z-range inside [148, 192].
4. Every light's 3D origin is inside **no** non-giant, non-foliage structural AABB, and is >=20 cm from its wall face plane. Re-run the §1 instrument first: positive control 17/17 and negative control `(0,0,5000)` -> 0 hits.
5. Scale of the 7 wall-lamp actors is exactly `(1,1,1)`; scale of the 4 plaza lamps unchanged (~1.8086).
6. Map asserted 3 ways in the result file; `load_map` called once.
7. `.umap` size re-measured after save (a live `.umap` size is a moving target; do not quote the pre-edit 666 675 B).

**Render (the eyes gate, AGENTS.md section 4.1 - the field checks above cannot see a flipped lamp):**
1. Camera at the **actual spawn**: `PlayerStart_1` `(-2500, 4400, 124)`, not `PS_Ignat`. It is outside the ring, so also capture the interior from `(0,-1000,160)` facing the N wall.
2. **Warm up** before capturing (auto-exposure; `Research/CAPTURE_EXPOSURE_ARTIFACT.md`) - a single cold frame is unmeasurable.
3. Close-up of the **first** wall lamp (`AAA_Lamp_05`) **before** applying the other six: it is flush, upright, facing the plaza, light visibly falling away from the wall, not clipped into it or floating off it. Read the PNG with `read`.
4. All 7 wall lamps and all 4 plaza lamps captured; each judged on the three questions - renders at all / sits on its wall or stands upright / is it readable (not a dark silhouette).
5. Plaza lamps: globe visibly lit; if light-in-globe blacks the ground pool, record it and fall back per §2.1.
6. Commit the PNGs next to the verdict (`Saved/` is gitignored; an uncommitted render did not happen). Any `UNVERIFIED` above that the render settles must be rewritten in this file as measured.

---

## 5. Summary

- Table: **11 lights**; **7** XY-inside a wall (N 3, S 2, W 1, E 1); **0** light origins inside a wall in 3D (480 cm above); **7** housing bases buried in wall AABBs; **11/11** housings knocked over by the `Rotator` argument-order bug (reproduced arithmetically 11/11); 2 plaza lights 120 cm off the S face; 2 with no wall within 300 cm.
- Fix: 4 plaza lamps rotate upright (`SM_Park_Lamp`, scale kept), 7 wall lights get `SM_industrial_wall_lamp` at z=170 on the wall face (interior default), all three mesh paths verified on disk.
- Not proven: live light positions (probe is 7 days old), wall-lamp projection axis/back face (one precedent contradicts), `SM_ParkWall` relief, light-inside-globe shadowing, whether materials are overridden, retuning of intensity.
- Out-of-scope defect found: 4 `PH_dead_tree_trunk` actors ~30 km wide (scale 100 on a cm mesh + the same `Rotator` bug); any other `art_pass_park_v2.py` actor using positional `Rotator(pitch, yaw, roll)` is suspect and **not swept here** (`UNVERIFIED`).
