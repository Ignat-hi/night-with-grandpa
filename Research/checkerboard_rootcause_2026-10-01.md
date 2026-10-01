# The checkerboard is a CAPTURE HARNESS artifact — correcting my own previous conclusion

This supersedes the `UNRESOLVED` framing in `level_mesh_repoint_2026-10-01.md`. The
re-point was very likely correct all along, and the render was lying.

## The chain, in the order it was actually established

1. A visual audit of 289 renders reported Home and Tower showing "the default
   checkerboard".
2. `L_HomeDawn` references **zero** materials; 22 Home-specific materials sit unused.
3. 49 meshes re-pointed. `SUMMARY pairs=49 applied=49 failed=0`, every one verified by
   a fresh readback, 20 `.uasset` files changed, all three `.umap` hashes unchanged.
4. Re-rendered through the same eyes gate. **Still checkerboard**, and the measured
   orange fraction went *up* (Home 29.55 % → 32.59 %).
5. Ruled out, one link at a time: the materials are real and fully textured
   (`M_Home_Walls` → `T_PaintedPlaster017`, and `T_Concrete002_Ground` as a control);
   those textures exist at 205 KB–1.63 MB; the level places exactly those 19 meshes;
   and `L_HomeDawn.umap` does not contain the string `OverrideMaterials` at all.

At that point the gate's own per-actor census settled the assignment question:

```
Home_Walls    mesh=SM_Home_Walls    slots=1 -> /Game/Art/LevelMats/M_Home_Walls
Home_Floor    mesh=SM_Home_Floor    slots=1 -> /Game/Art/LevelMats/M_Home_Floor
Home_Ceiling  mesh=SM_Home_Ceiling  slots=1 -> /Game/Art/LevelMats/M_Home_Ceiling
```

Every actor carries the right material. So the "materials are broken" story had to
carry the whole explanation, and I went looking for why.

## What the log says, and it is unambiguous

```
LogMaterial: Warning: ...\M_Home_Walls.uasset: Failed to compile Material for
platform PCD3D_SM6, Default Material will be used in game.
```

**15 materials** report this. And "Default Material" *is* the checkerboard. That is
the mechanism, stated by the engine: a material that fails to compile is silently
replaced by the default surface, and the capture faithfully records the substitute.

## Why it is not those materials' fault — four controls

**Control 1 — the same materials compile fine outside the gate.**
A dedicated run loaded `M_Home_Walls`, `M_Concrete002_Ground` and `M_Park_Bark` and
called `recompile_material` on each, at `LogMaterial VeryVerbose`:

```
[COMPILE] recompile_material(/Game/Art/AC_Concrete002/M_Concrete002_Ground) called
[COMPILE] recompile_material(/Game/Art/LevelMats/M_Home_Walls) called
Failed to compile Material  count: 0
```

Zero. The same materials that "cannot compile" in a gate run compile cleanly on the
same machine, same build, same binary.

**Control 2 — the failing set is NOT stable between two gate runs.**

| | run 1 `eyes_gate.log` (4 levels) | run 2 `remat.log` (3 levels) |
|---|---|---|
| materials that failed | 14 | 15 |

```
only in run 1:  M_Home_Wallpaper002C
only in run 2:  M_Home_Courtyard, M_Home_Walls
symmetric difference: 3 materials
```

A property of a material does not change between runs. An unstable failure set is
the signature of something environmental — most plausibly shader-compiler resource
pressure in an unattended `-windowed` editor run, where materials fall back to
default when compilation cannot complete.

**Control 3 — the Park never fails, and the Park renders textured.**
Zero Park materials failed in either run. And the Park is the one level whose
committed renders show real texture: mottled rock, foliage, rail detail. If the
LevelMats materials were intrinsically broken, the Park would be affected too.

**Control 4 — the MPC hypothesis was wrong, and said so.** Every failing
Home/Tower material holds a `MaterialExpressionCollectionParameter` asking
`MPC_TowerWet` for a scalar named `Wetness`. That looked like a smoking gun until
two facts killed it:

- `MPC_TowerWet` **does** define `Wetness`. The byte scan that said otherwise was
  wrong — the fourth time this session a substring search over a binary reported an
  absence that was not there.
- `M_Concrete002_Ground`, the *control*, has **zero** collection parameters and
  still fails. So the collection cannot be the cause.

## Conclusion

**The checkerboard renders are a harness artifact.** The engine substitutes the
Default Material for materials whose shaders do not finish compiling inside the
eyes-gate run, and the capture records the substitute without saying so.

Three consequences, and the first is a correction to my own last commit:

1. ⛔ **The mesh re-point was probably never the problem.** 49/49 applied and
   read back, and the per-actor census confirms the level resolves them. The render
   simply cannot display them because the harness cannot compile their shaders.
   `level_mesh_repoint_2026-10-01.md` framed this as "fix applied, render
   unchanged, UNRESOLVED"; the accurate framing is "fix applied, harness cannot
   show it".
2. ⛔ **Every "default checkerboard" finding against Home, Tower and the Factory
   floor across this project is suspect** and should be treated as
   `HARNESS-SUSPECT` until a capture that does not suffer the failure confirms it.
   That includes `level_visual_audit_2026-10-01.md`'s two most serious claims.
3. ✅ **One defect from that audit survives**, because it was never a material
   question: `M_Home_Curtain_Fabric` references
   `/Game/Art/LevelMats/T/Fabric031/T_Fabric031_Color`, which does not exist. Its
   three textures sit directly in `Art/LevelMats/`.

## What would settle it, and it is not expensive

Render Home through a code path that is not the eyes gate — e.g.
`_staging/build/render_gate_capture.py`, which is a different implementation and
spawns its own light — and compare. If Home comes back textured, this document is
confirmed and roughly a dozen prior verdicts need retracting. If it comes back
checkered, the materials really are at fault and the intermittent failure is a
second, separate problem on top of it.

## The lesson, which is the fourth instance of one rule

Four times in two days, a substring search over a binary reported an absence that
was not there: the `_MAX` UENUM sentinel, the cutscene camera-cut track, the MPC's
`Wetness` parameter, and now this. A negative from a byte scan is not evidence. It
needs a positive control, or it needs to be corroborated by something that is not a
string match — which in every case here meant asking the engine through `unreal`,
and asking it twice.