> ## RECEIPT OF 2026-10-02 (art + texture pass) - THIS BLOCK IS NEWEST AND WINS ON EVERY FACT BELOW
>
> ### Suite re-verified green, and the build is clean
>
> | | | receipt |
> |---|---|---|
> | build, Editor target | `Result: Succeeded`, **0 errors** | `_staging\postart_build.log` |
> | `-nullrhi` population | **178 / 178**, 0 Fail, 0 without verdict | `_staging\testrun_postart_nullrhi.log` |
> | RHI population | **184 / 184**, 0 Fail, 0 without verdict, **6 render tests** | `_staging\testrun_postart_rhi.log` |
> | `-nullrhi` after the texture restore | **178 / 178** | `_staging\testrun_texrestore_nullrhi.log` |
> | RHI after the texture restore | **184 / 184** | `_staging\testrun_texrestore_rhi.log` |
> | art materials force-loaded | **38 / 38**, **0** `Default Material will be used` | `_staging\matverify_after_restore.log` |
>
> The 38/38 is the denominator that makes the 0 mean something; 441 non-material assets were walked
> to reach it. Full LTO remains **UNPROVEN** - unchanged, and the warning below still stands
> verbatim.
>
> ### A wall defect was misdiagnosed for several commits, then found by looking at the frame
>
> `M_Home_Walls` carried `Wetness = 0.70` against `M_Home_Ceiling`'s `0.00`. That difference is
> the control: the ceiling never showed the artifact, and it is the only material-level difference
> between two otherwise identical expression sets. The defect was a **low-frequency blotchy
> specular sheen** - the walls reading as damp, and under the night lighting as crumpled foil.
>
> **One variable changed: `Wetness` 0.70 -> 0.00. Sheen gone, verified by eye** at an identical
> camera pose (`x=330.0 y=-100.0 z=150.0`, `frame_verdict: OK`, `temporal_neutralised: True`,
> mean luminance 48.24). Evidence: `Research/evidence/homedawn_walls_wetness_fixed.png`.
> Full reasoning, including two refuted hypotheses and one instrument that measured the wrong
> thing: `Research/home_walls_wetness_fixed_2026-10-02.md`.
>
> ### The failed re-ingest had silently DOWNSCALED six textures. Now measured, and reverted
>
> Comparing file size against `HEAD`:
>
> | asset | HEAD | after the failed re-ingest | kept |
> |---|---:|---:|---:|
> | `T_Wallpaper002C_NormalDX` | 6 302 433 | 1 760 031 | 28 % |
> | `T_Wallpaper002C_Color` | 3 616 993 | 1 024 575 | 28 % |
> | `T_Fabric031_Roughness` | 2 130 894 | 481 626 | 23 % |
> | `T_Wallpaper002C_Roughness` | 1 584 201 | 495 188 | 31 % |
> | `T_Fabric031_Color` | 6 032 482 | 1 254 775 | 21 % |
> | `T_Fabric031_NormalDX` | 9 660 746 | 2 041 892 | 21 % |
>
> Keeping 21-31 % of the bytes is the area ratio of a **4096 -> 1024** rescale. The re-ingest did
> not fail to resize these - it resized them **in the wrong direction**, on textures that were
> already 3072 and 4096. It printed `OK` thirty-one times because the re-import genuinely
> succeeded: resampling is the importer doing its job, not an error. **All six restored from
> `HEAD`, two orphaned duplicates deleted, `Content/Art` now clean.**
> `Research/reingest_downscaled_six_textures_2026-10-02.md`.
>
> ### "31 of 53 art textures are 32x32" is FALSE, and is now closed by measurement
>
> File size plus BC block format resolves to within one power of two, with no engine internals:
>
> ```
> resolution ~= sqrt( bytes / (bytes_per_texel * (4/3 if mips else 1)) )
> ```
>
> Across **53 art textures** every resolution that fits is 256, 512, 1024, 2048, 3072, 4096.
> **32 fits none.** `T_PaintedPlaster017_NormalDX` is **1024x1024**; `T_Fabric031_NormalDX` is
> **3072x3072**; `T_Fabric031_Color` is **4096x4096**. `README.md:1739-1747` independently
> recorded these sets as 1024x1024 / 1024x512 from the ambientCG 1K-JPG archives and never said
> 32x32 - so the false claim lived only in an accessor and in these notes.
>
> **Consequence: the residual softness in the wall is the normal map's own low-frequency content,
> not its resolution. Re-importing it larger cannot help.** That is the opposite of the
> conclusion that started three commits of work.
> `Research/texture_resolution_CLOSED_2026-10-02.md`.
>
> ### A trap this session paid for twice, now written down
>
> **`git diff --quiet` exits with a status, it prints nothing.** `if ((git diff --quiet -- f)) {}`
> tests the *output*, so it reports a clean file as dirty. Use `$LASTEXITCODE`.
>
> **A gate that greps a log must exclude its own output.** A compile-failure regex matched the
> literal instruction text the script itself printed, and a run with **zero** failures reported
> **1**. Every count is now taken over lines filtered with `-notmatch 'LogPython|GNLog'` before
> anything is counted.
>
> **Build, recompile and save in ONE editor process.** Doing it in two, with a kill in between, as
> a "safety" measure, silently discarded the entire graph edit: the second process faithfully
> saved an unchanged package, returned `True`, and rewrote the `.uasset` with a fresh thumbnail,
> so the byte count and the blob hash both changed while the graph did not. This was the fourth
> instance of one family - **an in-process success reported as a durable result**, alongside
> `e2dde89` (resize claimed, bytes unchanged), the re-ingest (`OK` x31), and a `Wetness` write that
> was never saved. Verify in a fresh process, never in the one that did the work.
>
> ### Commits for this pass
>
> `385cbb8` wall sheen fixed - `ee827a4` six downscaled textures restored - `d05cb73` texture
> resolution closed by measurement - `4681fde` README cross-check and a units-error retraction.