# The checkerboard: narrowed to one discriminator, cause still open

Supersedes `texture_32px_rootcause_2026-10-01.md`'s causal claim. The 32x32 textures
were a **real** bug and are fixed, but they were **not** the cause of the checkerboard,
and this document says so.

## The state after the texture fix

15 textures re-imported from 32x32 to 1024x512 / 1024x1024, every size read back
through `blueprint_get_size_x/y`. Then Home rendered again, same gate, same poses:

| | before fix | after fix |
|---|---|---|
| avg RGB | (207,122,33) | (207,122,33) |
| checker-orange | 32.53 % | 32.50 % |
| distinct colours | 115 | 114 |
| materials failing to compile | 14 | **14** |

**Byte-for-byte the same image.** The texture fix changed nothing on screen, because
the material never compiles.

## The one discriminator that survives every control

```
materials that FAIL for PCD3D_SM6            materials that COMPILE
  M_Home_Walls        1 collection node        M_Park_Bark        0 collection nodes
  M_Home_Floor        1                        M_Park_Conifer     0
  M_Home_Ceiling      1                        M_Park_Shrub       0
  M_Home_Roof         1
  M_Home_Metal        1                        M_Concrete002_Ground  0   <- and it FAILS
  M_Home_Wood         1                        M_Concrete002         0   <- and it FAILS
  M_Home_Courtyard    1
  M_Home_Well         1
  M_Tower_Concrete    1
  M_Tower_Metal       1
```

**Every material that samples a texture fails. Every material that samples none
compiles.** `M_Park_Bark` has 8 expressions and zero texture samples; it renders
with real surface detail. `M_Concrete002_Ground` has 6 expressions — 4
`TextureSample` and 2 `TextureCoordinate` — and it fails.

Texture *size* was the wrong variable. It is not size.

## Hypotheses killed, with the control that killed each

**"The MPC parameter type mismatches."** Tempting: all 10 Home/Tower materials hold a
`MaterialExpressionCollectionParameter` on `MPC_TowerWet`, which defines
`Wetness` (scalar) and `WetTint` (vector), and a node whose declared type disagrees
with the collection is a compile error. **Dead** — `M_Concrete002_Ground` and
`M_Concrete002` have **zero** collection nodes and still fail.

**"A texture is capped or mis-compressed."** **Dead** — 37 textures probed:
`TC_DEFAULT` 24, `TC_NORMALMAP` 9, `TC_MASKS` 1, `TC_EditorIcon` **0**,
`TMGS_NoMipmaps` **0**. And resolution was fixed without moving the image.

**"Some textures are 32x32 placeholders."** **Real bug, wrong cause** — fixed, image
unchanged.

## Two retractions of my own, and why they happened

**"The materials compile fine standalone."** `MaterialEditingLibrary.recompile_material`
is **asynchronous**; that session exited before the result flushed, so the zero
measured the process exit, not the shader.

**"The failing set is unstable, so it is environmental."** Home-only run 3 gave 14
failures and an image identical to run 2. The core 13 are stable. I over-fitted a
3-material difference between two runs that also rendered different levels.

Both were me reaching for an environmental explanation because the obvious one
("these materials are broken") was unwelcome. The obvious one is still the best
supported one: **14 materials do not compile for PCD3D_SM6, every run, and the engine
substitutes the Default Material, which is the checkerboard.**

## What is left to find

The exact translator error. At default verbosity UE emits only the summary line:

```
LogMaterial: Warning: [AssetLog] ...M_Home_Walls.uasset: Failed to compile Material
for platform PCD3D_SM6, Default Material will be used in game.
```

No detail accompanies it. Getting the detail needs one run with
`-LogCmds="LogMaterial VeryVerbose,LogShaderCompilers VeryVerbose"` **on a level that
actually renders one of the failing materials** — my earlier verbose attempt failed to
produce any error text because it ran in a park session where none of them are used,
so nothing was ever compiled.

That is the next single action, and it is cheap.

## Note on the 32x32 textures

Fixed and worth keeping: `PaintedPlaster017`, `CorrugatedSteel009`, `Bricks097` and
`Asphalt033` were at 32x32 against 1024x512/1024x1024 sources. They are now correct,
and once the compile failure is resolved they will be what actually reaches the
screen. `replace_existing_settings=True` was the fix — the cap lived in each asset's
stored import data, so preserving it faithfully reproduced the bug.