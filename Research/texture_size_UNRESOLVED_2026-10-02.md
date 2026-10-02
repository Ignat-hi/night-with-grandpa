# The size census rests on an accessor that contradicts the file sizes. Unresolved.

Follows `Research/reingest_attempt2_FAILED_2026-10-02.md`. Three more experiments were run to
find the cap. They eliminated the obvious suspect and produced a contradiction instead. **This
line is parked here, honestly, rather than pushed to a third false "fix".**

## What was eliminated

**The LODGroup / TextureGroup.** The prime suspect was `lod_group`, because
`replace_existing_settings=True` clears the *import task's* stored settings and not a group's
`MaxTextureSize`, and every one of these textures carries
`lod_group = TEXTUREGROUP_WORLD_NORMAL_MAP`.

A read-only probe (`_staging/probe_texture_cap.py`) read a **known-good control** alongside the
broken assets:

| texture | `blueprint_get_size` | `lod_group` | `mip_gen_settings` |
|---|---|---|---|
| `T_Concrete002_Normal` (**control**) | **1024 × 1024** | `TEXTUREGROUP_WORLD_NORMAL_MAP` | `TMGS_FROM_TEXTURE_GROUP` |
| `T_Asphalt002_Normal` (**control**) | **1024 × 1024** | `TEXTUREGROUP_WORLD_NORMAL_MAP` | `TMGS_FROM_TEXTURE_GROUP` |
| `T_Asphalt033_NormalDX` | 32 × 32 | `TEXTUREGROUP_WORLD_NORMAL_MAP` | `TMGS_FROM_TEXTURE_GROUP` |
| `T_PaintedPlaster017_NormalDX` | 32 × 32 | `TEXTUREGROUP_WORLD_NORMAL_MAP` | `TMGS_FROM_TEXTURE_GROUP` |
| `T_Fabric031_NormalDX` | 32 × 32 | `TEXTUREGROUP_WORLD_NORMAL_MAP` | `TMGS_FROM_TEXTURE_GROUP` |

**The control is configured identically to the broken assets and imports at 1024.** So the group
is not the differentiator. Hypothesis eliminated.

## What else was eliminated

**Delete-then-import.** `EditorAssetLibrary.delete_asset` returned success, but re-loading
immediately afterwards still returned an object, and the import that followed left the file
**0 bytes changed**.

**Reusing the destination path at all.** Importing the same source under a never-used name,
`T_Asphalt033_NormalDX_FRESHIMPORT`, read **1024 × 1024** both on import and after save+reload —
consistent with the project's own recorded contract that reused asset paths return stale values.
That probe asset has been deleted; it was a test, not content.

## The contradiction, which is the finding

| asset | file size | accessor says |
|---|---|---|
| `T_Asphalt033_NormalDX` | **2 224 930 B** | 32 × 32 |
| `T_Asphalt033_NormalDX_FRESHIMPORT` (same source) | **2 224 985 B** | 1024 × 1024 |
| `T_Concrete002_Normal` (control) | 2 555 326 B | 1024 × 1024 |
| `T_Fabric031_NormalDX` | **9 660 746 B** | 32 × 32 |

**Two files built from the same source are 55 bytes apart, and the accessor reports different
sizes for them.** And `T_Fabric031_NormalDX` is 9.7 MB while claiming 32 × 32 — a 32 × 32 texture
with a full mip chain is a few kilobytes. The smallest art texture on disk is 98 837 B.

There is no reading of these numbers in which the accessor's answer and the file size agree.
Either the assets already hold full-resolution data and `blueprint_get_size_x()` is reporting
something else, or the files hold large data the accessor is not describing.

**So `blueprint_get_size_x()` is not a trustworthy measurement of stored resolution**, which is
precisely the accessor `census_texture_sizes.py` used to produce "31 of 53 are 32×32", and
precisely the one `texture_32px_rootcause_2026-10-01.md` claimed to have "read back after
import".

## What this does and does not retract

**Still standing:** `e2dde89` changed no image data. That is proved by git byte identity and
does not depend on any accessor. The retraction of that specific claim is unaffected.

**Now in doubt:** the *count*. "31 of 53 art textures are 32×32" rests entirely on
`blueprint_get_size_x()`, and this file shows that accessor contradicting the file sizes on
identical inputs. The census may be overstating the extent of the defect, and it may be
reporting an import-record field rather than platform data.

**Also in doubt:** the wall-speckle diagnosis. `T_PaintedPlaster017_NormalDX` at 1 130 092 B is
large enough to hold a full 1024 × 512 chain, so "32×32 normal map" may be the wrong explanation
for the blue speckle. The alternatives remain open, and one of them was already noted as most
likely in `home_tower_lighting_fixed_2026-10-02.md`: **an over-strong normal map**, which is a
material change rather than an asset change.

## The one measurement that would settle it

Not another Python accessor. **Render the same wall at two texture scales and compare pixels**,
or read the `.uasset`'s mip header bytes directly. Both are outside what this session can do
without a purpose-built tool, and both are better than arguing with an accessor that has already
been caught disagreeing with itself.

## State of the tree, and what was NOT damaged

- **0** `Default Material will be used`, **0** `Failed to compile Material` after the re-ingest.
  The sampler contract from `8258ea1` survived, because the script records and restores sRGB and
  compression around every import. The material fix is intact.
- The six mis-placed `T_T_*.uasset` files created by the path bug were deleted.
- `T_Asphalt033_NormalDX_FRESHIMPORT.uasset` deleted.
- `_staging\acg_reingest\` retains all nine fetched ambientCG sets at full resolution, so the
  sources are on disk and a correct import needs no network.
- The two unexplained shrinks from the previous attempt (`T_Fabric031_Roughness` −1.6 MB,
  `T_Wallpaper002C_Roughness` −1.1 MB) remain **unexplained and unverified**. Both assets still
  load and no material fails to compile, but nothing has confirmed they are intact.