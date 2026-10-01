# The checkerboard root cause: 15 textures were imported at 32x32

This supersedes both `checkerboard_rootcause_2026-10-01.md` (which blamed the
capture harness) and the "materials are broken" reading in
`level_mesh_repoint_2026-10-01.md`. **The art was fine, the meshes were fine, the
capture harness was fine. The textures were 32 pixels wide.**

## What it actually was

Four ambientCG texture sets were imported at **32x32** while their source JPEGs on
disk are 1024x512 / 1024x1024 and 193 KB - 2.2 MB:

| Set | imported | source on disk | used by |
|---|---|---|---|
| `PaintedPlaster017` | **32x32** | 1024x512 | `M_Home_Walls`, `M_Home_Ceiling` |
| `CorrugatedSteel009` | **32x32** | 1024x512 | `M_Home_Roof` |
| `Bricks097` | **32x32** | 1024x512 | — |
| `Asphalt033` | **32x32** | 1024x1024 | — |

Six sibling sets imported correctly at 1024x1024 (`Planks021`, `Plaster007`,
`Rust004`, `Concrete002`, `MetalPlates006`), so this was a **per-set import
failure**, not a project setting.

A 32x32 albedo + normal + roughness triple, tiled across a wall, **is** a regular
repeating grid. That is what every Home and Tower capture was showing. It looks
exactly like UE's default-material checkerboard, which is why two rounds of
diagnosis chased the material graphs and found them innocent — they were innocent.

## The discriminator that found it

Not compression, which is clean everywhere:

```
TC_DEFAULT      24 textures      TC_NORMALMAP  9      TC_MASKS  1
TC_EditorIcon    0               TMGS_NoMipmaps 0
```

The real discriminator was **which materials fail at all**:

- `M_Park_Bark`, `M_Park_Conifer`, `M_Park_Shrub` — **never fail**, and a name-table
  scan shows they reference **no textures whatsoever**. They are procedural. They
  also render with real surface detail.
- `M_Home_Walls` and its 13 siblings — fail, and every one samples an ambientCG set.

Materials that sample textures fail; procedural materials compile. That pointed at
the textures, and their resolved size was the answer.

## The fix, and why the obvious flag did not work

`AssetImportTask` has **no `max_texture_size` property** in 5.8.3 — probed, 37
members, the only size-adjacent one is `options`. Assuming the property cost a run
and produced nothing.

The fix is `replace_existing_settings=True`. **The 32 px cap lived in each asset's
stored import data**, so re-importing while *preserving* that data faithfully
reproduces the bug — which is exactly what my first attempt did with
`replace_existing_settings=False`.

```
T_PaintedPlaster017_Color           GROWTH 32x32 -> 1024x512
T_PaintedPlaster017_NormalDX        GROWTH 32x32 -> 1024x512
T_PaintedPlaster017_Roughness       GROWTH 32x32 -> 1024x512
T_CorrugatedSteel009_*  (4)         GROWTH 32x32 -> 1024x512
T_Bricks097_*           (4)         GROWTH 32x32 -> 1024x512
T_Asphalt033_*          (4)         GROWTH 32x32 -> 1024x1024
SUMMARY textures grown: 15   sets with problems: 0
```

Every size read back through `blueprint_get_size_x/y` after import, not assumed.

## Still OPEN, and deliberately not conflated with this

**14 materials still log `Failed to compile Material for platform PCD3D_SM6,
Default Material will be used in game`**, reproducibly, on every Home render. That
is a *separate* issue from texture resolution and this document does not close it.

Two of my earlier controls for it were invalid and are retracted here:

- *"The materials compile fine standalone."* `MaterialEditingLibrary.recompile_material`
  is **asynchronous**; that session exited before the result flushed, so the zero
  measured the exit, not the shader.
- *"The failing set is unstable, so it is environmental."* Running the gate on Home
  **alone** a third time gave **14 failures** and a render effectively identical to
  the second (avg RGB 207,122,33 in both; checker-orange 32.53 % vs 32.59 %). The
  core 13 are stable. I over-fitted a 3-material difference to noise.

So the compile failure is real and reproducible. Its cause is still unknown. Note
that the earlier MPC hypothesis is dead: `MPC_TowerWet` **does** define `Wetness`,
and the control `M_Concrete002_Ground` has **zero** collection parameters and still
fails.

## What to do next

1. **Re-render Home through the eyes gate and look at it.** The texture fix is
   proven by readback, not yet by eye. If the grid is gone, the checkerboard
   question is closed and the only thing left is the compile warning.
2. Then chase the compile failure properly, with the level's real materials in
   scope, rather than with a park-session control that never exercised them.

## The lesson, fifth instance of one rule

Five times in two days a substring search or a name-table read reported something
that was not there, or missed something that was — the `_MAX` sentinel, the
camera-cut track, `MPC_TowerWet`'s `Wetness`, a fabricated Park texture path, and
now a stored import setting invisible to any grep. Two of the five produced a
confident wrong verdict that survived a commit.

The reliable instrument, every time, was asking the engine through `unreal` and
**reading the value back**: `blueprint_get_size_x()` found in one probe what no
amount of reading `.uasset` bytes could.