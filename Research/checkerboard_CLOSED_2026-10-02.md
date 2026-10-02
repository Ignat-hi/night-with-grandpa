# Checkerboard CLOSED at the material level: 38/38 materials now compile

`Research/checkerboard_sampler_rootcause_2026-10-02.md` left this open with a named next
step. This file closes it. The grid on screen was the **engine default material**, and the
engine said why in a single line it had been printing all along.

## The defect, in the engine's own words

```
LogMaterial: M_Home_Metal.uasset: Failed to compile Material for platform PCD3D_SM6,
Default Material will be used in game.
  (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
    /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
```

`Default Material will be used in game` **is** the checkerboard. It explains why every earlier
theory failed: actor materials were correct (49/49), graphs were rich and fully bound, textures
were full 1024 — and `run5` showed **zero** compile warnings — all at the same time as a grid,
because a perfectly wired material whose *shader* fails to compile still renders as the
default material.

## Two independent defects, and neither alone was enough

**The textures.** 15 data maps carried sRGB. The compiler refuses to sample a normal map
through an sRGB sampler. Fixed by `_staging/fix_sampler_types.py`.

**The material nodes** — this is what actually held the door shut. The material generator set
**every** `TextureSampleParameter2D` node to the default `SAMPLERTYPE_COLOR`, regardless of
which texture it sampled. Proven by `_staging/probe_material_nodes.py`, which read each node
and its texture live in one process:

| material | texture | node declares | texture derives |
|---|---|---|---|
| `M_Home_Metal` | `T_Rust004_NormalDX` | `SAMPLERTYPE_COLOR` | `SAMPLERTYPE_NORMAL` |
| `M_Home_Wood` | `T_Planks021_NormalDX` | `SAMPLERTYPE_COLOR` | `SAMPLERTYPE_NORMAL` |
| `M_Concrete002_Ground` | `T_Concrete002_Rough` | `SAMPLERTYPE_LINEAR_COLOR` | `SAMPLERTYPE_MASKS` |

The compiler compares those two against each other, so fixing one side only moved the
mismatch. `_staging/fix_sampler_type_nodes.py` retyped **43 nodes across 19 materials**, 0
failures.

**The node type is DERIVED from the texture, not hardcoded.** That matters: `T_Rust004_Color`
and every other genuine colour map kept `SAMPLERTYPE_COLOR`. The tempting shortcut — "set
every node to Normal" — would have compiled everything and then sampled albedo as if it were a
normal map, which fails quietly instead of loudly.

## The gate, with its denominator

`_staging/verify_material_compile.py` force-loads every art material first, because a green
boot alone proves nothing: **only materials that are actually loaded get compiled at boot.**
Before the fix the live log showed 4 failures — not because 34 were healthy, but because only
4 were in memory. "0 failures" could equally mean "none loaded".

| | before | after |
|---|---|---|
| art materials **loaded** (denominator) | 4 at boot / 38 force-loaded | **38** |
| `Failed to compile Material for platform PCD3D_SM6` | **38** | **0** |
| `Sampler type is … should be …` | **82** | **0** |
| `Default Material will be used in game` | **38** | **0** |

Receipt: `_staging/materialverify.log` — 3478 lines, `MATERIALS LOADED : 38`.

⚠ One apparent survivor in that log is **my own log line**:
`[GNLog] NOW READ: "Default Material will be used in game" must be 0.` — the verifier's
instruction to the reader matched its own grep. Counted, it looks like one remaining failure.
It is not one. **A verifier that matches its own output has to say so.**

## What is NOT claimed

**This closes the material cause. It does not close the render.** The project's own rule: a
zero-warning log is not a picture. `Research/level_visual_sweep_2026-10-01.md` measured the
grid across 313 images and `probe_home_z400.png` holds three checker pitches in one room — the
picture has to be re-shot and looked at before the grid is called gone.

Also unexamined: materials outside `/Game/Art` (Grandpa's face, the character masters). They
were not touched and if they fail for the same reason that is a separate change with its own
gate.

## Two instrumentation lessons, both the expensive kind

1. **`-ExecutePythonScript` runs AFTER the editor has compiled materials.** So the 41 failures
   in the fix run were the *pre-fix* state, not a failed fix. Only a fresh process with no
   script shows the effect. Reading the fixing run's own log is how a working fix looks broken.
2. **A probe that stops after two property names concludes "not reachable".**
   `expressions` and `expression_collection` both fail on UE 5.8 materials — the expression
   collection refactor. `MaterialEditingLibrary.get_material_expressions()` is the real
   accessor and was sitting in the same library. Enumerating the API surface cost one editor
   boot and ended four rounds of theorising.