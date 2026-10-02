# The failed re-ingest silently DOWNSCALED six textures. Now measured, and reverted.

Follows `reingest_attempt2_FAILED_2026-10-02.md`, which recorded that the re-ingest printed
`OK` thirty-one times and shipped files whose bytes barely moved. It left two items explicitly
open and unverified:

> "T_Fabric031_Roughness shrank ~1.6 MB" — **the unexplained shrinks**
> "my '31 of 53' count rests on an accessor that contradicts the file sizes"

Both are now closed, and the answer is worse than "unexplained". **The re-ingest destroyed
resolution on six textures**, and nothing noticed for the rest of the session.

## The measurement: file size, not the accessor

`blueprint_get_size_x()` is unusable and was never the right instrument. A `.uasset` does not
embed its source PNG — UE compresses it — so the honest proxy is **file size**, and it is
decisive in both directions.

**A 32x32 texture cannot exceed a few KB.** For a control, this project's genuinely small assets
weigh `1 635 B` (`RE_GN_Home_Room`), `1 640 B`, `1 645 B`. Those are what tiny assets look like
here.

| population | count | verdict |
|---|---|---|
| art assets in the committed tree | 82 | — |
| **art textures under 20 KB** | **0** | nothing is small enough to be 32x32 |
| art textures under 100 KB | 22 | mostly small meshes, not textures |
| art textures 500 KB or larger | **42** | 9.66 MB is not 32x32 |

**The "31 of 53 art textures are 32x32" claim is refuted by elimination.** The distribution runs
78 KB -> 9.66 MB, which is exactly what a mix of 512²/1024²/2048²/4096² textures looks like, and
nothing like 32x32.

## The regression, which is the opposite problem

Comparing the working tree (carrying the failed re-ingest) against `HEAD`:

| asset | HEAD | worktree | delta | kept |
|---|---|---|---|---|
| `T_Wallpaper002C_NormalDX` | 6 302 433 | 1 760 031 | **-4 542 402** | 28 % |
| `T_Wallpaper002C_Color` | 3 616 993 | 1 024 575 | **-2 592 418** | 28 % |
| `T_Fabric031_Roughness` | 2 130 894 | 481 626 | **-1 649 268** | 23 % |
| `T_Wallpaper002C_Roughness` | 1 584 201 | 495 188 | **-1 089 013** | 31 % |
| `T_Asphalt002_Color` | 2 204 756 | 2 193 219 | -11 537 | 99 % |

Keeping 23-31 % of the bytes is the area ratio of a **2048² -> 1024²** rescale (1/4, plus the mip
tail). The re-ingest did not fail to resize these — **it resized them, in the wrong direction.**
It was written to fix a resolution problem and instead *created* one, at 1024², on textures that
were already 2048².

Plus two more, found by noticing the path convention had changed:

| asset | HEAD (committed) | re-ingest output | kept |
|---|---|---|---|
| `T_Fabric031_Color` | 6 032 482 B | 1 254 775 B (`T/Fabric031/`, untracked) | **21 %** |
| `T_Fabric031_NormalDX` | 9 660 746 B | 2 041 892 B (`T/Fabric031/`, untracked) | **21 %** |

`T_Fabric031_NormalDX` is the largest asset in the project at **9.66 MB**, and the re-ingest
replaced it with a **2.04 MB** copy under a path nothing references. `git grep` over `Source/`
returns **0** references to `T/Fabric031`, so those two were pure orphans and have been deleted.

## The rest of the residue was benign, and provably so

The other 24 dirty assets split into two groups that are both harmless:

- **+155 B to +237 B** (Bricks097, Asphalt033, PaintedPlaster017, CorrugatedSteel009) — every
  member of the group gained the *same* handful of bytes. That is the cost of a longer source-path
  string. **A pixel change cannot be 155 B across four files at once.**
- **+6 kB to +11 kB** (Tiles141, Gravel043, Wallpaper002B) — about 1 % each. Consistent with a
  different mip tail, not with a resolution change, which moves bytes by factors, not percents.

## What was done

- The five downscaled assets were restored from `HEAD`.
- The two orphaned `T/Fabric031/*` duplicates were deleted.
- The 24 metadata-only assets were restored too, so the failed experiment leaves no footprint.
- **`Content/Art` is now clean.** The re-ingest's entire footprint on disk is gone.

Verification after touching 32 texture files:

```
art assets walked        : 479
MATERIALS LOADED         : 38      <- the denominator that makes 0 meaningful
non-materials            : 441
Default Material / compile failures : 0

-nullrhi  178 / 178   Fail 0   no verdict 0
RHI       184 / 184   Fail 0   no verdict 0   render tests 6
```

## Why it went unnoticed, and the rule

The re-ingest printed `OK` for every file it touched, and `OK` was correct — the re-import
*succeeded*. The re-ingest had no way to know it was resampling downward, because resampling is
the importer doing its job, not an error.

**A "resize to 1024" pass must check the direction, not just that a resize happened.** The
instrument was the log line `resized ... -> OK`, which cannot distinguish a fix from a
regression. The instrument that works is file size against the committed version, before and
after, per asset — and it is a two-line check.

This is the same family as the other three in-process-success failures this session, wearing a
new disguise. There, success was claimed and nothing was written. Here, success was claimed and
something *was* written — just the wrong thing.