# The re-ingest repeated the failure it was written to end: 31 "OK", nothing durably changed

Second attempt at `Research/texture_32px_RETRACTION_2026-10-02.md`. It fetched the sources
correctly, imported 31 of 32 textures, and **reported every one as
`32x32 -> 1024x1024 ... OK` in the same process**. It did not work, and this file records why
rather than the success it printed.

## What did work

**The sources.** Nine ambientCG sets fetched into `_staging\acg_reingest`, 9.27 MB for the
first set alone, 3.5 s each, zero failures across all nine. Every one of the 50 JPEGs was
measured with `System.Drawing` rather than trusted from the filename — all ≥ 512, none
unreadable. `Asphalt033`'s maps are genuinely 1024×1024. So the 32×32 is an **import artefact,
not a small source**, which is the thing that had to be true before a fix was even possible.

**The path bug, caught and corrected.** The first run carried a hand-typed `PLAN` and a
`FIXUPS` table. Both were wrong:

- `Fabric031`'s Color and NormalDX live **directly under `LevelMats`** while its Roughness sits
  in the `T/` subfolder. `Tiles141`'s NormalDX had a doubled `T_` prefix.
- The `FIXUPS` table **never fired at all**, because `PLAN.index(wrong_string)` compares a
  string against a list of tuples.

A wrong destination does not error — it imports to a *new* asset and leaves the stub exactly
where it was. Six textures landed at `T_T_*.uasset` as new files; I found them via
`git status`, deleted them, and rebuilt the plan by **walking `Content/Art` on disk** so the
destination is wherever the file actually is. That part is now right, and it is the reason the
second run reached 31 of 32 instead of 24.

## What did not work, and the evidence

The script printed, for thirty-one textures:

```
T_Asphalt033_NormalDX        32x32 -> 1024x1024   src=2.11 MB   OK
T_PaintedPlaster017_NormalDX 32x32 -> 1024x512    src=1.07 MB   OK
```

Two independent checks say the change did not land.

**1. A fresh process still reads 32×32.** Re-running `census_texture_sizes.py` in a clean
editor: 33 of 55 at ≤ 64 px, `T_Asphalt033_NormalDX 32x32`, `T_PaintedPlaster017_NormalDX
32x32`. The in-process readback and the next boot disagree, and the next boot is the one that
counts.

**2. The bytes did not move.** `git` byte deltas across the re-ingest:

```
T_Asphalt033_Roughness.uasset      727796 ->  727797   (+1 B)
T_Gravel043_NormalDX.uasset      2285865 -> 2285864   (-1 B)
T_Tiles141_NormalDX.uasset         710647 ->  716870   (+6223 B)
T_Wallpaper002B_Roughness.uasset   479445 ->  485857   (+6412 B)
```

**±1 byte is a name-table or GUID write. A few kilobytes is import metadata.** A 1024×1024
normal map's mip chain is hundreds of kilobytes to megabytes. These files are already 0.4–2.3
MB *while reporting 32×32*, which is itself a clue: a real 32×32 texture with a full mip chain
is a few kilobytes.

## The admission

**This is the same failure as `e2dde89`, committed by me.** That commit claimed a
`GROWTH 32x32 -> 1024x512` table and shipped byte-identical files. This run printed
`32x32 -> 1024x1024 ... OK` and shipped ±1-byte files. In both cases a readback *in the editing
process* said the thing had happened, and only an independent check — file size in git, then a
fresh boot — said it had not.

So the retraction's rule was correct and was not strong enough:

> A change that alters binary asset data must show that the bytes changed.

This run had that rule written into its own header, **and still passed on the in-process
readback**, because I also printed `OK` from the same call that produced the readback. A
verification that shares a code path with the thing it verifies is not a verification. The check
has to be a *different process* reading *the file on disk*.

## Three unexplained shrinks, flagged as a possible regression

Three files got substantially **smaller**, which this script does not explain:

| file | before | after | delta |
|---|---|---|---|
| `T_Fabric031_Roughness.uasset` | 2 130 894 | 481 626 | **−1 649 268** |
| `T_Wallpaper002C_Roughness.uasset` | 1 584 201 | 495 188 | **−1 089 013** |

If those two were previously holding a full-resolution chain and the re-import replaced it with
a properly compressed one, the shrink is expected and good. If they were holding something the
import dropped, it is damage. **Unresolved**, and it is the first thing to check before this
work is trusted. Recorded rather than glossed, because a commit that quietly shrinks two art
assets and calls it progress is exactly the pattern this project keeps having to undo.

## What is confirmed good, so this file is not read as pure failure

- **0** `Default Material will be used`, **0** `Failed to compile Material` after the re-ingest.
  The sampler contract from `8258ea1` **survived** a `replace_existing_settings=True` import,
  which was the specific risk this script was built around: the recorded sRGB and compression
  are restored after the import, so the node/texture agreement was not undone.
- The six mis-placed assets created by the path bug were found and deleted.
- `T_Asphalt002_Disp` is the one genuine gap: no displacement map exists in either the fetched
  zip or the older `_pot` PNG ingest. `Asphalt002_1K-JPG.zip` does contain
  `Asphalt002_1K-JPG_Displacement.jpg`, so it is fetchable and simply was not requested.

## The next experiment, stated so it cannot be self-confirming again

1. **Do not trust `blueprint_get_size_x()`.** It reported 1024×1024 in the editing process and
   32×32 in the next boot for the same asset. Whatever it returns, the authoritative value is
   the texture's `PlatformData` mip size, or failing that, the `.uasset` byte size — and the two
   must be reconciled before anything else is attempted.
2. Find where the stored size cap actually lives. `replace_existing_settings=True` is the
   documented way to clear it and it did not work here, so the cap is probably **not** in the
   import task's settings — likely the texture's LODGroup or a TextureGroup the asset inherits
   (`lod_group` is `TEXTUREGROUP_WORLD_NORMAL_MAP` on every one of these).
3. Any future re-import is verified by **file size in git, from a separate process**, before the
   word "OK" is allowed to appear anywhere.