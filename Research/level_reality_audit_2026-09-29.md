# Level reality audit — 2026-09-29

`AGENTS.md` §4 and the carried session state both say:

> "Levels: **2 of 4.** `L_TowerNight` and `L_HomeDawn` do not exist as `.umap` at all."

That is **false and has been for some time.** All four `.umap` files exist on
disk. The finding below is a fresh, measured audit of the two that were called
missing, because the honest gap is not "does not exist" — it is "partially
built", and those need different work.

## The four maps, as measured

| map | bytes | status |
|---|---|---|
| `L_ParkNight.umap` | 191,663 | built; **passes** the visual gate |
| `L_FactoryNight.umap` | 342,988 | built; greybox floor, open roof |
| `L_TowerNight.umap` | 111,511 | **partially built** (detail below) |
| `L_HomeDawn.umap` | 104,990 | partially built |

## L_TowerNight — what is actually there

Not empty. Four authored static meshes, all with real bounds:

| actor | mesh | bounds (cm) | size |
|---|---|---|---|
| `StaticMeshActor_0` | `SM_TowerPumpHall` | −580…580, −510…520, −20…276 | 11.6 × 10.3 × 3.0 m |
| `StaticMeshActor_1` | `SM_TowerShaft` | −500…500, −500…500, 270…1600 | 10 × 10 × 13.3 m |
| `StaticMeshActor_2` | `SM_TowerDecks` | −503…503, −503…503, 240…1721 | 10 × 10 × 14.8 m |
| `StaticMeshActor_11` | `SM_TowerLadder` | −37…42, −42…28, 0…420 | 0.74 × 0.70 × 4.2 m |

Plus `NavMeshBoundsVolume_0`, `RecastNavMesh-Default`, `BP_Threat_C_0`,
`PlayerStart_0`, two `TargetPoint`s, a `PointLight`, a `SkyLight` and height fog.

The scale is credible: a 4.2 m ladder, a 13 m shaft, decks stacking to 17 m. This
is authored level design, not a blockout.

`Saved/shots/tower_audit2.png` shows the pump hall interior: **real brick
geometry with warm sodium lighting** on the right, a light tiled wall centre. The
geometry and at least one material are finished.

## What is actually missing, and it is three specific things

1. **The room is open to the void.** The left half of that capture is the default
   `WorldGridMaterial` grid running to the horizon. The pump hall has no
   enclosing shell, no exterior floor, no ceiling beyond the mesh bounds.
2. **`Brush_0` is still present** — the 256 cm default starter cube at
   `−128…128` on all three axes. It is the level's own admission of being a
   blockout and it should be deleted.
3. **The 39-slot material plan has not been applied.** A research pass already
   mapped 39 slots to CC0 materials with a ready script
   (`_staging/build/ingest_level_materials.py`, plan in
   `Research/level_materials_plan_2026-09-28.md`). The script has never been run.

## The correction that matters

Calling these levels "non-existent" sent every previous session looking for
missing files and finding nothing, when the actual work was **three concrete,
cheap steps**: delete a cube, run an existing script, and add an enclosing shell.

The material plan is the largest of the three and the most ready: the mapping
exists, the script exists, and it touches no geometry.
