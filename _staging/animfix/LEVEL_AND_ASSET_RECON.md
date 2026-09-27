# L_ParkNight + asset reconnaissance (read-only, live editor)

**Captured:** 2026-09-25 ~21:52, editor PID 18420, over the MCP bridge.
Raw: `E:\GNight\_staging\animfix\park_actors.json`, `E:\GNight\_staging\animfix\park_geometry.json`.

---

## 1. Which maps exist

`AssetTools.exists`:

| path | exists |
|---|---|
| `/Game/GrandpaNight/Maps/L_ParkNight` | **true** |
| `/Game/GrandpaNight/Maps/L_FactoryNight` | **true** |
| `/Game/GrandpaNight/Maps/L_TowerNight` | **false** |
| `/Game/GrandpaNight/Maps/L_HomeDawn` | **false** |

`find_assets /Game` recursive returns **16 assets total** — the entire shipped content of this project:

```
/Game/GrandpaNight/Maps/L_ParkNight      <- the level
/Game/GrandpaNight/Maps/L_FactoryNight   <- the level
/Game/L_ParkNight                        <- the stray duplicate (41 KB, 13.09)
/Game/GN_Character/BP_Threat
/Game/GN_Character/GN_Grandpa                 (SkeletalMesh)
/Game/GN_Character/GN_Grandpa_Skeleton
/Game/GN_Character/GN_Grandpa_PhysicsAsset
/Game/GN_Character/GN_Face
/Game/GN_Character/GN_Metal
/Game/GN_Character/GN_Cloth
/Game/GN_Character/antag_face_4k
/Game/GN_Character/antag_eye_mask_4k
/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_{Walk,Idle,Grab,Charge}
```

Confirms the duplicate `Content/L_ParkNight.umap` vs `Content/GrandpaNight/Maps/L_ParkNight.umap`
noted in `AGENTS.md` §3.1 — both are real, loaded, and distinct. Still awaiting an LO decision on
deleting the stray; not touched.

**`L_TowerNight` and `L_HomeDawn` genuinely do not exist** — now verified against the live asset
registry, not just the filesystem.

---

## 2. `L_ParkNight` — is the origin still the UE template? **NO. THEORY REFUTED.**

`get_current_level` was already `/Game/GrandpaNight/Maps/L_ParkNight` on boot, so no level load
was needed (and none was performed).

**`find_actors` -> 30 actors.** `AGENTS.md` / `rt_evidence.md` §7 claims the world-origin sector is
leftover template ("rocket in a cage, spheres, checkered floor, single hanging bulb", 21 actors).
**Every element of that claim is wrong.** There is no rocket, no spheres, no checkered floor, no
cage, one bulb. There are 10 labelled `SM_*` static meshes forming a designed radial park.

### Class histogram (30 total)

| class | count |
|---|---|
| `StaticMeshActor` | **10** |
| `PointLight` | 4 |
| `Brush_0` (the level's own geometry volume) | 1 |
| `WorldSettings` | 1 |
| `PlayerStart_0` | 1 |
| `TargetPoint_0` | 1 |
| `DirectionalLight_0` | 1 |
| `SkyAtmosphere_0` | 1 |
| `SkyLight_0` | 1 |
| `ExponentialHeightFog_0` | 1 |
| `NavMeshBoundsVolume_0` | 1 |
| `RecastNavMesh-Default` | 1 |
| `BP_Threat_C_0` | 1 |
| `BuoyancyManager_0` | 1 |
| `DefaultPhysicsVolume_0` | 1 |
| `GameplayDebuggerPlayerManager_0` | 1 |
| `ChaosDebugDrawActor` | 1 |
| `AbstractNavData-Default` | 1 |

The lighting/atmosphere set is a hand-assembled night setup (4 point lights + directional + skylight
+ height fog + sky atmosphere) — a template level has exactly one point light and nothing else.

### The built park — all 10 static meshes, with real world bounds (cm)

| actor | label | location | bounds min | bounds max |
|---|---|---|---|---|
| `StaticMeshActor_0` | **`SM_Ground_Park`** | (0, 0, 0) | (-6000, -6000, -0) | (6000, 6000, 0) |
| `StaticMeshActor_1` | **`SM_Path_Ring`** | (0, 0, 12) | (-2000, -2000, 12) | (2000, 2000, 12) |
| `StaticMeshActor_2` | `SM_Bush_0` | (1800, 0, 100) | (1650, -150, -25) | (1950, 150, 225) |
| `StaticMeshActor_3` | `SM_Bush_1` | (900, 1558.8, 100) | (750, 1408.8, -25) | (1050, 1708.8, 225) |
| `StaticMeshActor_4` | `SM_Bush_2` | (-900, 1558.8, 100) | (-1050, 1408.8, -25) | (-750, 1708.8, 225) |
| `StaticMeshActor_5` | `SM_Bush_3` | (-1800, 0, 100) | (-1950, -150, -25) | (-1650, 150, 225) |
| `StaticMeshActor_6` | `SM_Bush_4` | (-900, -1558.8, 100) | (-1050, -1708.8, -25) | (-750, -1408.8, 225) |
| `StaticMeshActor_7` | `SM_Bush_5` | (900, -1558.8, 100) | (750, -1708.8, -25) | (1050, -1408.8, 225) |
| `StaticMeshActor_8` | **`SM_Gazebo`** | (0, 0, 100) | (-300, -300, -50) | (300, 300, 250) |
| `StaticMeshActor_9` | **`SM_Carousel`** | (-1500, 900, 100) | (-1700, 700, 0) | (-1300, 1100, 200) |

**The layout is a deliberate radial composition:**
- `SM_Ground_Park` = a **120 m x 120 m** ground plane centred on the world origin. This is the
  level's floor, not template geometry.
- `SM_Path_Ring` = a **40 m x 40 m** path/ring platform at the origin, +12 cm above the ground.
- `SM_Gazebo` = 6 m x 6 m, 3 m tall, **dead centre**, straddling the ground plane (z -50..250).
- 6 x `SM_Bush_*`, each 3 m x 3 m x 2.5 m, in a **perfect hexagon of radius 18 m**:
  `1800*cos(60°) = 900`, `1800*sin(60°) = 1558.77` — matches the measured 900 / 1558.8 exactly.
  That is authored layout, not a scatter.
- `SM_Carousel` = 4 m x 4 m x 2 m, offset to (-1500, 900), ~17.5 m from centre at ~149°.

**Conclusion: the world-origin sector is the CENTRE OF THE ACTUAL PARK, and it is built content.
"Построены, не грейбокс" is correct for the origin; `rt_evidence.md` §7 is not.** The template
actors are gone. §7 of that document should be corrected or struck.

Each `SM_*` actor has exactly one component, `StaticMeshComponent0`.

### Level bounding box
Driven by `SM_Ground_Park`: **X [-6000, 6000], Y [-6000, 6000]** cm = **120 m x 120 m**, Z from
-0 (ground plane) up to **+250 cm** (gazebo top). The playable area is 120 m square and essentially
flat — there is no verticality, no elevation change, no multi-level geometry anywhere in the level.

---

## 3. Navmesh / constraint actors — all present, nothing discarded

| required actor | present |
|---|---|
| `NavMeshBoundsVolume_0` | **YES** |
| `RecastNavMesh-Default` | **YES** |
| `BP_Threat_C_0` | **YES** |
| (plus `AbstractNavData-Default`, the normal companion) | YES |

All three project-mandated actors are in the level and were not touched. Grandpa is placed as a
`BP_Threat_C_0` instance in the park.

---

## 4. Screenshots

Saved to `E:\GNight\Research\shots\`:

| file | capture | size |
|---|---|---|
| `L_ParkNight_origin_aerial_2026-09-25.png` | camera at (-7000, -7000, 4500), rot pitch -28 / yaw 45, FOV 90 | 753x856 PNG, 591,859 B |
| `L_ParkNight_topdown_2026-09-25.png` | camera at (0, 0, 9000), rot pitch -89.9 (straight down) | 753x856 PNG, 557,426 B |

Captured with `EditorToolset.EditorAppToolset.CaptureViewport`, `annotations` all-zeroed and
`classFilter: null` so no overlay/label grid is drawn, `bShowUI: false` so no editor gizmos.

Not critiqued here — the main thread's native vision is the image gate for these.
