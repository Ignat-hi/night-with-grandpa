# The checkerboard: the engine told us what it is, and the fallback IS the defect

`Research/level_visual_sweep_2026-10-01.md` proved the grid is the **engine default
material** — `probe_home_z400.png` contains three distinct checker pitches in one room, which
a single tiled texture cannot produce. This file records what the engine's own logs say about
*why*, what was changed, and what is still open. **The fix is not complete.**

## What the engine says, verbatim

```
LogMaterial: Warning: [AssetLog] ...\M_Home_Metal.uasset: Failed to compile Material for
platform PCD3D_SM6, Default Material will be used in game.
  (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
    /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
  (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for
    /Game/Art/LevelMats/T/Rust004/T_Rust004_Metalness
  (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for
    /Game/Art/LevelMats/T/Rust004/T_Rust004_Roughness
```

> **"Default Material will be used in game" IS the checkerboard.**

UE substitutes the default surface material whenever a material's shader fails to compile.
That single sentence explains every earlier dead end, because all of these were **true at the
same time** as a grid on screen:

- actor-level materials correct — 49/49 verified by readback (`1149b99`)
- material graphs rich and fully bound
- textures at the full 1024 source size, not the 32×32 stub (`e2dde89`)
- and in `run5`, **zero compile warnings** (`checkerboard_third_pass_2026-10-01.md`)

None of that is inconsistent with a grid. A perfectly wired material whose *shader* fails to
compile still renders as the default material.

## Inventory

From `Saved\Logs\runM_levels.log` and then from a forced recompile of every art material:

| | |
|---|---|
| materials recompiled | **38** |
| **`Failed to compile Material for platform PCD3D_SM6`** | **38** |
| `Sampler type is … should be …` lines | 82 |
| distinct offending textures (13 named by the engine) | 20 |

Before the forced recompile only **4** failures were logged. That is not because 34 materials
were fine — it is because **only loaded materials are compiled at boot**, so the rest were
never attempted and never logged. Four warnings was an artefact of what happened to be in
memory, which is why `run5`'s zero warnings was never evidence of anything.

## What was changed

`_staging\fix_sampler_types.py` — 15 textures corrected (`srgb=False`; `TC_NORMALMAP` on the
normal maps). All 15 landed on disk (`git status` shows 8 modified art `.uasset`; the rest
were already modified by the earlier 32×32 repair). Verified: **38 readback linear, 0 still
sRGB, 0 failures.**

`_staging\recompile_materials.py` — all 38 art materials force-recompiled via
`MaterialEditingLibrary.recompile_material`, because a material that failed to compile is
**cached as failed** and a new process replays the error instead of retrying it. This is the
mechanism behind `run5`'s paradox, and it is why a texture fix alone could not possibly have
worked.

## What is NOT fixed, and the leading remaining cause

**After both, a fresh process still reports 38 failing materials and 82 sampler errors.** And a
read-only probe shows the individual textures are now correct:

```
T_Rust004_NormalDX     own(srgb=False  TC_NORMALMAP)  -> sampler Normal      (engine wants Normal)
T_Concrete002_Rough    own(srgb=False  TC_MASKS)      -> sampler Masks       (engine wants Masks)
T_Rust004_Roughness    own(srgb=False  TC_DEFAULT)    -> sampler Linear Color (engine wants Linear Color)
T_Gravel043_Roughness  own(srgb=False  TC_GRAYSCALE)  -> sampler Linear Grayscale
```

So the texture and the complaint cannot both describe the same moment. **The leading
explanation is that the per-texture flags are not what the compiler reads.**

These textures carry `lod_group`, and the project set them to `TMGS_FromTextureGroup` — which
this project itself did, per `AGENTS.md` §2.6: `T_Asphalt002_*` and `T_Concrete002_*` were
found on `TMGS_NoMipmaps` and moved to `TMGS_FromTextureGroup` as a project-wide fix. **That
mode is precisely the one in which the GROUP supplies the settings and the texture's own
flags are ignored.**

Checked and eliminated as far as they can be from here:

- `Config\DefaultEngine.ini` declares **no** `[TextureGroups]` block, and contains no
  `sRGB`/`TextureGroup` setting beyond `WorkingColorSpaceChoice=sRGB`.
- There is no `Engine\Content\EngineResources\TextureGroups` folder, so the textures use the
  **engine defaults**, which are `TEXTUREGROUP_World` with **sRGB = true** and
  `TEXTUREGROUP_WorldNormalMap` with sRGB = false.

A roughness, metalness or AO map sitting in `TEXTUREGROUP_World` therefore reports
`SAMPLERTYPE_Color` — which is **exactly** the error text — no matter what its own flag says.
That is the mechanism this file leaves as the leading candidate, and it fits the observed
errors better than "sRGB is wrong on the texture".

**Not yet proven**, because proving it needs the group objects and they were not readable from
Python in this pass (the probe reported `grpSrgb=None`, meaning the group's own properties
could not be read — so "no override detected" is a *failed read*, not a measurement).

## The exact next experiment

1. Read the real settings of `TEXTUREGROUP_World` and `TEXTUREGROUP_WorldNormalMap` and print
   them. If `TEXTUREGROUP_World.sRGB` is true, the mechanism is confirmed.
2. Move every non-colour data map out of `TEXTUREGROUP_World` — either into a group with
   sRGB false, or by putting the texture on `TMGS_NoMipmaps`/an explicit setting so its own
   flags take effect. Do **not** "fix" it by putting roughness maps in the *NormalMap* group;
   that would make the sampler agree and leave the compression setting wrong.
3. Recompile all 38 materials and require **0** `Default Material will be used in game`.
4. Only then re-render and look. A zero-warning log is not a picture.

## Note on the probe's own arithmetic

`probe_sampler_types.py` reported 8 "MISMATCH" rows that are **its own bug**, not asset
defects: it compared `str(compression_settings)` — which is `<TextureCompressionSettings.
TC_NORMALMAP: 1>` — against the literal `'TC_NORMALMAP'`, so its derived sampler always fell
through to `Linear Color`. The textures are correct; the comparison was not. Recorded because a
probe that reports a mismatch it invented is worse than no probe.