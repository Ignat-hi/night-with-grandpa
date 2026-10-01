# The checkerboard: narrowed twice more, still not closed

This is the third document on this question and it supersedes both earlier ones.
Read this one and ignore the causal claims in the other two.

## run 5: the compile failures vanished and the checkerboard did not

A Home-only gate run with `-LogCmds="LogMaterial VeryVerbose,LogShaderCompilers VeryVerbose,LogShaderCompilers Verbose"`:

| | run 3 | run 4 | **run 5** |
|---|---|---|---|
| `Failed to compile Material` | 14 | 14 | **0** |
| avg RGB | (207,122,33) | (207,122,33) | **(93,35,4)** |
| checker-orange | 32.53 % | 32.50 % | **2.31 %** |
| frame verdict | — | — | **OK** |

So with verbose logging the materials compiled, the exposure settled differently, and
the image changed substantially. **And looking at it, it is still a regular grid of
squares across every surface** — walls, ceiling, floor, one consistent density.

⛔ **That kills the compile-failure hypothesis.** It was the best-supported story for
two runs and it is wrong. `Failed to compile Material ... Default Material will be
used in game` was a *coincident* warning, not the mechanism.

And it makes the warning itself suspect: **14 failures at default verbosity, 0 at
VeryVerbose, on identical work.** That is not a property of the materials. It is a
property of the run. The most likely reading is shader-compile load or cache timing —
verbose logging slows the process, which gives the async compiler time to finish.

So the "14 broken materials" finding is **retracted as a defect claim** and kept only
as an observation about one configuration.

## Where that leaves the checkerboard

Everything below is now established, and none of it explains it:

| | status |
|---|---|
| Materials assigned to every Home actor | ✅ the gate's own per-actor census names them |
| Material graphs rich and bound | ✅ 20–29 expressions, live `TextureSampleParameter2D`, no unbound params |
| Texture resolution | ✅ 15 textures repaired 32×32 → 1024×512/1024×1024, read back |
| Texture compression | ✅ `TC_DEFAULT` 24 / `TC_NORMALMAP` 9 / `TC_MASKS` 1, zero `TC_EditorIcon`, zero `TMGS_NoMipmaps` |
| Level overrides | ✅ `L_HomeDawn.umap` does not contain `OverrideMaterials` at all |
| Materials compile for PCD3D_SM6 | ✅ run 5, zero failures |
| **The image** | ⛔ **still a regular grid** |

The discriminator that seemed strongest — *materials that sample textures fail, ones
that sample none compile* — was built on the compile failures, and the compile
failures have just been shown to be run-dependent. **That discriminator is
retracted too.**

## What is left, honestly

Three candidates, none confirmed:

1. **It is the texture.** `PaintedPlaster017` and `Planks021` are ambientCG sets of
   *tiled architectural surfaces* — plaster panels and planks. Tiled across a large
   interior at a UV scale that repeats the tile many times, a panel texture reads as a
   grid. **On this reading it may not be a defect at all, but a UV scale that makes a
   real texture look like a placeholder.** This is the leading candidate because it is
   the only one consistent with *everything* being correct.
2. **The lerp chain.** `M_Home_Walls` holds 5 `LinearInterpolate` and 4
   `Constant3Vector` nodes driven by a `CollectionParameter` (`Wetness`, a scalar
   defined on `MPC_TowerWet`). If a lerp alpha is pinned wrong, a constant colour is
   blended across the surface — but that would be flat, not gridded.
3. **The material preview / capture mode.** Not yet ruled out. Every image on record
   for this level came from the eyes gate. `render_gate_capture.py` is a different
   implementation and has never been pointed at Home.

**The decisive next test is #3**, and it has been the obvious one for several runs:
render Home through `render_gate_capture.py`, which spawns its own light and takes an
unlit albedo read. If Home comes back textured there, this is a harness artifact and
a dozen prior verdicts need retracting. If it comes back gridded, the grid is real and
the remaining work is UV scale.

## The lesson, now with a sharper edge

Six times in two days a cheap proxy was trusted over the thing it was a proxy for:
a byte scan, a name-table read, an `anim play` line count, a brightness histogram, a
`recompile_material` return, and finally **a log line count**. Each was a reasonable
measurement of *something*, and each pointed at a cause that a direct look
contradicted.

The pattern is always the same and it is worth stating as a rule: **a summary line is
not a mechanism.** "Failed to compile Material, Default Material will be used" is a
report that something happened, not a statement of why — and in this case the report
itself turned out to be configuration-dependent.