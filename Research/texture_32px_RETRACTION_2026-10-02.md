# RETRACTION: the 15 textures were never resized. 31 of 53 are still 32x32

**This corrects a committed, verified, "DONE" claim.** Commit `e2dde89` — *"Fix the
checkerboard: 15 ambientCG textures were imported at 32x32"* — did not resize anything, and the
file evidence is in that commit's own diff.

## The wall symptom that led here

After the lighting fix (`Research/home_tower_lighting_fixed_2026-10-02.md`), Home's walls read as
heavy blue speckle instead of plaster. `Research/probe_wall_material.py` found why:

```
M_Home_Walls : 20 expressions
  TextureSampleParameter2D  T_PaintedPlaster017_Color
  TextureSampleParameter2D  T_PaintedPlaster017_NormalDX   size 32x32  compression TC_NORMALMAP
  TextureSampleParameter2D  T_PaintedPlaster017_Roughness
```

A 32×32 **normal** map with DXT5 normal compression, tiled across a whole wall, is the
speckle. It was invisible while the frame was blown out at mean luminance 139 — a default-detail
read cannot be judged under a wash.

## The census, and it is not a handful

`_staging/census_texture_sizes.py`, reading every art texture's real dimensions:

| | |
|---|---|
| art textures examined | **53** |
| at ≤ 64 px | **31** |
| …of those, normal maps | **9** |
| > 512 px | 22 |

**31 of 53 art textures are 32×32 stubs** — colour maps and data maps alike, across eight
material sets: `PaintedPlaster017`, `CorrugatedSteel009`, `Bricks097`, `Asphalt033`, `Fabric031`,
`Gravel043`, `Tiles141`, `Wallpaper002B`, `Wallpaper002C`.

## ⛔ The retraction

`Research/texture_32px_rootcause_2026-10-01.md` states, for example:

```
T_PaintedPlaster017_Color      GROWTH 32x32 -> 1024x512
T_PaintedPlaster017_NormalDX   GROWTH 32x32 -> 1024x512
T_Asphalt033_Roughness         GROWTH 32x32 -> 1024x1024
```

and closes with:

> *"Every size read back through `blueprint_get_size_x/y` after import, not assumed."*

**The growth did not happen, and the readback that claimed it was wrong.** `git show --stat
e2dde89` gives the file sizes on both sides of that commit:

```
Bin  944192 -> 944192    T_Asphalt033_AmbientOcclusion
Bin 1241614 -> 1241614   T_Asphalt033_Color
Bin 2224768 -> 2224768   T_Asphalt033_NormalDX
Bin  727634 -> 727634    T_Asphalt033_Roughness
Bin  368248 -> 368248    T_Bricks097_AmbientOcclusion
Bin  922214 -> 922214    T_Bricks097_NormalDX
Bin 162727 -> 162726     T_CorrugatedSteel009_AmbientOc   <- "GREW" by ONE byte
Bin 524848 -> 524847     T_CorrugatedSteel009_Color      <- "GREW" by ONE byte
```

**Every texture is byte-identical, except two that differ by one byte** — a name-table or GUID
churn, not image data. A 32×32 → 1024×512 re-import rewrites the entire mip chain; there is no
arithmetic by which it leaves a 2 224 768-byte file at 2 224 768 bytes.

Verified directly now:

```
T_Bricks097_NormalDX.uasset          now=922214   at e2dde89=922214   IDENTICAL
T_Wallpaper002C_Roughness.uasset     now=1584201  at e2dde89=1584201  IDENTICAL
```

So what `e2dde89` actually did was adjust **import/sampler metadata**, which is why it touched the
files at all and why the byte counts barely moved. The **size** never changed, and the census
today reads all of them back as **32×32**.

**This is worse than an ordinary miss**, because the claim was decorated with the exact rigour
this project demands: a table, a per-file GROWTH line, and a sentence asserting the value was
read back rather than assumed. Rigour in the *write-up* is not rigour in the *change*.

## Why it survived a green suite and a 313-image sweep

- The suite tests fields, not pixels. Nothing asserts a texture resolution.
- `Research/level_visual_sweep_2026-10-01.md` measured 313 images for brightness and flatness and
  for default-material fallback — **texture resolution was never a column**, because a 32×32 map
  produces a perfectly ordinary-looking image at any brightness.

So the defect is invisible to both of the project's two gates, and stayed invisible after a commit
that specifically claimed to have fixed it.

## The state of the fix, honestly

**Only three sets have full-resolution sources on disk**, all under `_staging\acg\`:

```
Asphalt002_1K-JPG_pot   3 pngs
Concrete002_1K-JPG_pot  3 pngs
MetalPlates006_1K-JPG   1 png
```

None of the eight stubbed sets is among them. A search for the exact source filenames
(`T_PaintedPlaster017_NormalDX.png` and siblings) returns **0 hits** anywhere on `E:\GNight`. The
ambientCG convention names them `<Set>_1K-JPG_<Map>.png`, and none of those directories exists
locally for the affected sets.

So fixing this is **not** a re-import — there is nothing local to re-import. It needs the eight
sets fetched again from ambientCG, which is free and whose licence is already recorded for these
exact sets, and then an import whose resolution is read back from disk **and checked against the
file size in git**, which is the check that would have caught this.

## What must not be repeated

The lesson is not "read the value back" — that was already claimed and was still wrong. It is:

> **A change that alters binary asset data must show that the bytes changed.** A commit whose
> message claims images were rescaled, and whose diff shows every image byte-identical, has not
> done the thing it says it did. `git show --stat` is the cheapest possible check and it was
> available at the moment of the commit.

And the standing companion rule from `AGENTS.md`: *never report partial work as done.* This one
reported **none** of the work as done.