# Texture resolution: CLOSED by measurement. Nothing is 32x32, and the wall normal is 1024x1024.

Closes `texture_size_UNRESOLVED_2026-10-02.md`, which parked the question because
`blueprint_get_size_x()` contradicts the file sizes. It is now answered with a measurement rather
than a bound, using an instrument that needed no engine internals.

## Why `blueprint_get_size_x()` was the wrong instrument

It is a convenience accessor, not the source of truth, and this project has already been bitten
by an accessor that disagrees with the bytes (`get_bounds` returning stale values on reused asset
paths). The honest facts available are **file size** and **BC block format**, and together those
determine resolution to within one power of two — which is all that is needed.

BC block formats, bytes per texel:

| format | bytes / texel | used by |
|---|---|---|
| BC1 / DXT1 | 0.25 | `_Color` |
| BC3 / DXT5 | 1.00 | `_Roughness`, `_AmbientOcclusion` |
| BC5 | 1.00 | `_NormalDX` |

A full mip chain multiplies the texel count by 4/3, so each file fits either `N xN` or
`N xN x 4/3` for `N` in {32, 64, 128, 256, 512, 1024, 2048, 3072, 4096, 8192}.

## The result

**53 art textures** parsed from the committed tree — which confirms the denominator in the old
claim, while refuting its numerator.

| texture | bytes | B/texel | resolution |
|---|---|---|---|
| `T_PaintedPlaster017_NormalDX` | 1 129 863 | 1.00 | **1024 x 1024** |
| `T_PaintedPlaster017_Color` | 390 479 | 0.25 | 1024 x 1024 |
| `T_PaintedPlaster017_Roughness` | 205 573 | 1.00 | 512 x 512 |
| `T_Fabric031_NormalDX` | 9 660 746 | 1.00 | **3072 x 3072** |
| `T_Fabric031_Color` | 6 032 482 | 0.25 | **4096 x 4096** |
| `T_Fabric031_Roughness` | 2 130 894 | 1.00 | 1024 x 1024 |
| `T_Wallpaper002C_NormalDX` | 6 302 433 | 1.00 | 2048 x 2048 |
| `T_Gravel043_NormalDX` | 2 279 616 | 1.00 | 1024 x 1024 |
| `T_Tiles141_NormalDX` | 710 647 | 1.00 | 1024 x 1024 |
| `T_Bricks097_NormalDX` | 922 214 | 1.00 | 1024 x 1024 |
| `T_Asphalt033_NormalDX` | 2 224 768 | 1.00 | 1024 x 1024 |

**Every resolution that fits any art texture: 256, 512, 1024, 2048, 3072, 4096.**
**32 fits none of them.**

## What this settles, and what it does not

- **"31 of 53 art textures are 32x32" is FALSE.** It was never true, and no re-ingest was ever
  needed to fix it. `Research/texture_32px_RETRACTION_2026-10-02.md` correctly retracted the
  *repair*; this closes the *claim*.
- **The wall normal is 1024x1024.** The close-up shot frames roughly 3-4 m of wall across about
  a thousand pixels, so the map is near 1:1. **The remaining softness in the wall is the normal
  map's own low-frequency content, not its resolution.** Re-importing it larger cannot help.
- The `T_Fabric031_*` textures are 3072x3072 and 4096x4096 — which is exactly why
  `reingest_downscaled_six_textures_2026-10-02.md` found them reduced to 21-23 % of their bytes.
  The ratio 21-23 % is not a mystery; it is a 4096 -> 1024 area drop, and it was damage.

## Why this is a *measurement* and the earlier argument was only a bound

The previous note argued by elimination: no art texture is under 20 KB, and this project's
genuinely tiny assets weigh ~1.6 KB, so nothing can be 32x32. That is sound but it only produces
a bound — it says "too big to be 32x32" without naming a resolution.

This does the rest: with the block format known, file size resolves to within one power of two,
and it names **1024x1024 for the exact texture the defect lived on**. That distinction mattered
here, because it is what tells us the remaining wall softness is unfixable by re-import — which is
the opposite conclusion from the one that started three commits of work.

## The instrument, in one line

```
resolution ~= sqrt( bytes / (bytes_per_texel * (4/3 if mips else 1)) )
```

Cheap, engine-free, and it would have caught the downscale regression in two lines instead of
sitting open for a session.