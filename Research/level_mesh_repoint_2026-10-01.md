# Level mesh re-point — applied, and it did NOT fix the render

`research/level_material_refs_2026-10-01.md` established that `L_HomeDawn` references
**zero** materials while 22 Home-specific materials sit unused in `Art/LevelMats/`. This
is the attempt to fix that, and its honest result: **the data fix worked and the render
did not change.**

## What was done

49 mesh→material assignments, written at the **StaticMesh asset** level rather than as
level overrides — no actor is touched, so it cannot lose one, and it fixes every level
that places the mesh. Every pair is explicit; no fuzzy substring matching, because a
wrong material assignment is a silent no-op that still looks assigned.

| Level | Meshes | Materials assigned |
|---|---|---|
| `L_HomeDawn` | 19 | `M_Home_Walls`, `M_Home_Floor`, `M_Home_Floor_Wet`, `M_Home_Ceiling`, `M_Home_Roof`, `M_Home_Courtyard_Gravel`, `M_Home_Courtyard`, `M_Home_Well`, `MI_Home_Window_Painted`, `MI_Home_Door_Painted`, `MI_Home_DoorInt_Painted`, `M_Home_Glass_Dawn`, `M_Home_Curtain_Fabric`, `M_Home_Metal_Painted`, `M_Home_Metal_Brass`, `MI_Home_Bed_Metal`, `MI_Home_Chest_Painted`, `MI_Home_Stove_Sooted`, `MI_Home_Table_Wood` |
| `L_TowerNight` | 27 | `M_Tower_Concrete` (8), `M_Tower_Metal` (17), `M_Tower_Glass_Grime` (2), `M_Tower_WindowGlow` (1) |
| `L_FactoryNight` | 2 | `M_Concrete002_Ground` on both floors |

**Result: `SUMMARY pairs=49 applied=49 failed=0`**, every one verified by a fresh
`get_editor_property` readback. 20 `.uasset` files changed on disk (the other 29 were
already pointing at the right material). No `.umap` was opened or written — all three
map hashes verified unchanged.

## Two API failures on the way, both from assuming instead of probing

1. **`StaticMeshEditorSubsystem.set_material` does not exist in 5.8.3.** All 49 pairs
   failed with `AttributeError`. A follow-up probe printed the subsystem's **87 exposed
   members** and confirmed none of them set materials.
2. **The working route is writing the mesh's own `static_materials` array**, building
   `unreal.StaticMaterial` structs in Python. Applied to all 49 on the retry.

This is the third tool assumed rather than probed this session — after
`get_current_level_name()`'s required world argument and `load_level()` under
`-ExecutePythonScript`. Probe first.

## The result that does NOT support the fix

Re-rendered with the same eyes-gate tool, same poses, same 6-frame settle, separately
prefixed `remat_` so the baseline could not be overwritten.

`remat_gate_homedawn_01_wide_interior.png` is **still the default checkerboard** — a
perfect regular grid, uniform across walls, ceiling and floor, at one consistent
density, tinted amber by the dawn lighting. Measured, not impression:

| Frame | avg RGB | default-checker orange |
|---|---|---|
| Home 01 **before** | (208,125,35) | 29.55 % |
| Home 01 **after** | (207,122,33) | **32.59 %** |
| Tower 01 **before** | (110,47,9) | 7.62 % |
| Tower 01 **after** | (169,92,24) | **26.45 %** |

The orange fraction went **up**, not down, on both levels.

## What is ruled out, so the next step is not guesswork

Every link in the chain was checked individually:

- **The materials are real, not placeholders.** `M_Home_Walls` references
  `T_PaintedPlaster017` (Color/Normal/Roughness), `M_Home_Floor` → `T_Planks021`
  (AO/Color/NormalDX/Roughness), `M_Home_Roof` → `T_CorrugatedSteel009`. Control:
  `M_Concrete002_Ground` → the `T_Concrete002` set.
- **Those textures exist and are substantial** — 205 KB to 1.63 MB each, 19 files
  across 6 sets under `Art/LevelMats/T/`.
- **The level places exactly these meshes.** `L_HomeDawn.umap` contains precisely the
  19 `/Game/Art/Home/SM_Home_*` references and nothing else from `Art/`.
- **The assignments took.** 49/49 applied, read back, 20 files changed on disk.
- **Nothing overrides them.** `L_HomeDawn.umap` does not contain the string
  `OverrideMaterials` at all, so no actor-level override can be winning.

So the data chain is sound end to end and the render is unchanged. Two candidates
remain, and **neither is settled**:

1. **A capture-mode artifact.** If the eyes gate renders in a mode that ignores
   assigned materials, every "checkerboard" finding across this project is a harness
   bug rather than a level bug. This has to be ruled out by capturing the same level
   through a *different* code path and comparing.
2. **Something at render time overrides the mesh material**, in a way that does not
   appear as `OverrideMaterials` in the package.

⛔ **Until one of those is resolved, the checkerboard findings are `UNVERIFIED` and the
mesh re-point is `UNRESOLVED`.** The assets are more correct than they were — that part
is real — but it has not been shown to change anything on screen, and reporting it as a
fix would be exactly the "green run that means nothing" failure this project keeps
documenting.

## A real, separate defect found on the way

**`M_Home_Curtain_Fabric` references a texture path that does not exist.** It points at
`/Game/Art/LevelMats/T/Fabric031/T_Fabric031_Color`, but the three fabric textures
(`T_Fabric031_Color` 6 032 482 B, `_NormalDX` 9 658 991 B, `_Roughness` 2 130 894 B)
sit **directly in `Art/LevelMats/`**, not in a `T/Fabric031/` subfolder. There is no
`T/Fabric031` directory. The curtain material has been pointing at nothing, and its
textures are unusually large enough that the intended folder is obvious.

Relatedly, `M_Home_Curtain_PLACEHOLDER` exists alongside it — the folder's own naming
convention admits placeholders are in circulation, which is worth knowing before any of
these materials is trusted as final art.