# Park art pass — verified state (2026-09-26)

All claims below are read back from the editor or from a rendered frame. Anything not
listed as verified is explicitly marked.

## Fixed and verified this session

### 1. No-greybox gate: L_ParkNight no longer uses /Engine/BasicShapes
`PRIMITIVE_USERS_LEFT: []` — measured by walking every `StaticMeshActor` in the level
and reading its `StaticMeshComponent.StaticMesh`. All 23 actors now reference
`/Game/Art/...` assets.

Replaced:
| Actor | Was | Now |
|---|---|---|
| `SM_Ground_Park` | `/Engine/BasicShapes/Plane` | `/Game/Art/Park/SM_Ground_Park_Geo` |
| `SM_Path_Ring` | `/Engine/BasicShapes/Plane` | `/Game/Art/Park/SM_Ground_Park_Geo` |
| `SM_Gazebo` | `/Engine/BasicShapes/Cylinder` | `/Game/Art/Park/SM_Gazebo` |
| `SM_Carousel` | `/Engine/BasicShapes/Cylinder` | `/Game/Art/Park/SM_Carousel` |

Note: the ground was **load-bearing**, not junk. Deleting the Plane actors would have
deleted the park floor. Deleting `SM_Ground_Park_Geo` while the level still referenced it
nulled both ground actors — caught by read-back and repaired.

### 2. Authored meshes (not primitives)
- `SM_Ground_Park_Geo` — 120 m, 64x64 quads, gentle relief, analytic normals, Z-up.
  OBJ source 4,225 v / 8,192 f. Fresh import measured **8,190 tris / 4,711 verts**,
  bounds 120 m span, relief −0.151..0.071 m. M_Asphalt002, Nanite on.
- `SM_Gazebo` — octagonal pavilion: plinth, 8 columns, capitals, two-tier railing with
  balusters, hipped roof, finial. 982 tris, 5.06 m tall, 7.9 m footprint, base at Z=0.
  M_Concrete002, Nanite on.
- `SM_Carousel` — the CS_INTRO focal prop: deck, centre column, fascia, scalloped
  valance, cone canopy, finial, 6 radial arms, 6 brass poles, 6 stylised horses.
  3,692 tris, 5.40 m tall, 7.74 m footprint, base at Z=0. M_MetalPlates006, Nanite on.

Sources: `E:\GNight\_staging\geo\gen_props.py` (props), and the ground generator.
Both are deterministic and re-runnable.

### 3. OBJ importer contract (measured, not guessed)
- Accepted extensions: **`.fbx` and `.obj` only** — it is hardwired to the legacy
  `FbxFactory`. glTF is rejected: `FbxFactory does not support ".gltf"`.
- Axis mapping, proven with an asymmetric 10/20/30 probe: OBJ `(x,y,z)` → UE `(x,−y,z)`.
  **Y comes back negated; X and Z pass through.** UE's up axis is Z, so meshes must be
  authored **Z-up**.
- Emit **one `usemtl` group**. Multi-group OBJs import unreliably.
- `get_bounds` / `get_triangle_count` return **stale values keyed on the asset path** when
  an asset is deleted and re-imported under the same name. Import under a fresh name,
  verify, then `move` into place. Trust a fresh-path read, never a reused-path read.

### 4. Lighting rebuilt — the orange flood was the real "greybox" tell
Before (read back from the level):
- 4 × `PointLight` at **intensity 1500**, colour (1.00, 0.52, 0.18) — sodium orange
- `Moonlight` `DirectionalLight` at **intensity 2**
- `Skylight` at **intensity 0.4**

After:
- `Lamp_0..3` → intensity **300**, `AttenuationRadius` **900 cm** (localised pools)
- `Moonlight` → intensity **7**, colour (0.62, 0.68, 0.80) — desaturated overcast
- `Skylight_Weak` → intensity **2.2**, colour (0.60, 0.66, 0.78), **renamed
  `Skylight_Night`** (the old name became a lie the moment it was boosted)

Result: the frame went from a full-frame orange wash to a cold blue night with warm
sodium accents. Verified in `E:\GNight\Saved\shots\light_fix_gazebo.png`.

### 5. Texture bug: no mipmaps across two of three materials
`T_Asphalt002_*` and `T_Concrete002_*` were all `MipGenSettings: TMGS_NoMipmaps`, and
`T_Asphalt002_Color` / `_Rough` were on `CompressionSettings: TC_EditorIcon` (icon
compression on a world surface). No mipmaps on a 120 m ground is textbook aliasing —
it was the blue speckle.

`M_MetalPlates006` was already correct (`TMGS_FromTextureGroup`), which is why the metal
props read fine while the ground crawled. This was a bulk-import bug, not a one-off.

Fixed and read back on all six:
| Texture | Compression | MipGen | sRGB |
|---|---|---|---|
| `T_Asphalt002_Color` | `TC_Default` | `TMGS_FromTextureGroup` | true |
| `T_Asphalt002_Normal` | `TC_Normalmap` | `TMGS_FromTextureGroup` | false |
| `T_Asphalt002_Rough` | `TC_Masks` | `TMGS_FromTextureGroup` | false |
| `T_Concrete002_Color` | `TC_Default` | `TMGS_FromTextureGroup` | true |
| `T_Concrete002_Normal` | `TC_Normalmap` | `TMGS_FromTextureGroup` | false |
| `T_Concrete002_Rough` | `TC_Masks` | `TMGS_FromTextureGroup` | false |

Speckle confirmed gone in `E:\GNight\Saved\shots\mipfix_park.png`.

### 6. Everything put at real-world scale
Measured mesh bounds showed the greybox transforms were nonsense:

| Mesh | Real size | Was | Now |
|---|---|---|---|
| `SM_grass_medium_01` | 560 cm wide | scale 1.6–3.0 → 9–17 m grass | 0.27 → 1.5 m |
| `SM_nettle_plant` | 108 cm | scale 4–5 → 4–5 m nettles | 0.37 → 40 cm |
| `SM_horse_statue_01` | 22 cm | scale 10, **floating at Z=250** | scale 10, Z=0 (2.2 m monument) |
| `SM_marble_bust_01` | 51 cm | scale 4 | scale 4, Z=0 (was floating check) |
| `SM_Gazebo` | 5.06 m | scale (6,6,3) at Z=100 | scale 1, Z=0 |
| `SM_Carousel` | 5.40 m | scale (4,4,2) at Z=100 | scale 1, Z=0 |

`SM_Gazebo` and `Monument_Horse` were both at (0,0,0) — intersecting. Gazebo moved to
(700, 500, 0), yaw 25°. Overlap audit now shows only props-vs-ground (expected: they
rest on it) plus one 10.5 cm gazebo-eave vs `ParkBarrier_B` near-miss.

## Corrections to earlier claims in this project

**The park is 36 m × 32 m, not 3.6 km.** Actor locations read −1800..1800 in X, but UE
units are centimetres. The viewport label `ParkGate @(0,-11,0)` settled it: 11 m from
origin, not 1,500. An earlier note in this session calling the park "3,600 m × 3,200 m"
was wrong by 100×. The 120 m ground comfortably covers it, and there is no void problem.

## Known remaining defects (NOT done)

1. **Visible 10 m tiling grid on the ground.** After the mipmap fix the ground shows a
   hard checkerboard at the UV tile boundary. Not yet root-caused. Candidates: the
   ambientCG asphalt source is not seamless on the axis I tiled, or the normal map has a
   hard seam. `E:\GNight\Saved\shots\v3_gazebo.png` shows it plainly. Not UV-frequency —
   dropping 30 → 12 repeats did not remove it, which argues the source itself seams.
2. **Park has no buildings.** No walls, no fence line, no paths beyond one ring, no
   skyline. ~20 real meshes cannot make a park; the level still reads as a lit plane with
   props. This is the dominant gap against the "no greybox" outcome.
3. **4 point lights have no lamp-post geometry.** `ParkWallLamp` is a wall-mounted fixture
   floating at Z=150 with no wall, and the four `Lamp_*` lights have no visible source.
4. `L_FactoryNight` still has its own `/Engine/BasicShapes` users — not audited this pass.
5. Grandfather-level outcome #4 (four playable levels) is far from met: `L_TowerNight`
   and `L_HomeDawn` do not exist as `.umap` at all.
