# The walls have no normal-strength control, and my hypothesis test was aborted by reading the name

Follows `Research/texture_size_UNRESOLVED_2026-10-02.md`. That file parked the resolution line
because `blueprint_get_size_x()` contradicts the file sizes, and left one alternative live: the
normal map is simply **too strong**, which is a material property and independent of resolution.

That alternative is now measured rather than assumed, and the answer is more specific than
expected.

## What the graph contains

`M_Home_Walls` — 20 expressions. `M_Home_Ceiling` — 22. Both carry the identical expression set:

```
MaterialExpressionTextureSampleParameter2D   T_PaintedPlaster017_Color
MaterialExpressionTextureSampleParameter2D   T_PaintedPlaster017_NormalDX
MaterialExpressionTextureSampleParameter2D   T_PaintedPlaster017_Roughness
MaterialExpressionScalarParameter            <-- the ONLY parameter, and it is not this
MaterialExpressionMultiply
MaterialExpressionConstant3Vector
MaterialExpressionConstant3Vector
MaterialExpressionMultiply
MaterialExpressionConstant3Vector
MaterialExpressionConstant3Vector
MaterialExpressionConstant   r = 1.00
MaterialExpressionConstant   r = 0.40
MaterialExpressionConstant   r = 0.18
```

**There is no normal-strength parameter.** The normal chain runs `Multiply → Constant3Vector →
Multiply → Constant3Vector` and terminates in a bare `Constant 1.00` — a multiply by one, which
attenuates nothing. The normal therefore reaches the Normal pin at **full strength**, and there
is no knob on either material to pull it back with.

The other two constants, 0.40 and 0.18, are levels consistent with a roughness/AO contribution
and a low value; neither is attached to a named parameter, so neither is tunable without editing
the graph.

## The test I ran, and why it was aborted rather than reported

I wrote `_staging/fix_wall_normal_strength.py` to set a scalar to 0.35 and re-capture. It ran,
and the very first line of output was:

```
M_Home_Walls     param=Wetness    default_value=0.699999988079071
  set Wetness: 0.699999988079071 -> 0.35  and recompiled
M_Home_Ceiling   param=Wetness    default_value=0.0
  set Wetness: 0.0 -> 0.35  and recompiled
```

**The parameter is `Wetness`, not a normal strength.** `M_Home_Walls` was at **0.70** and
`M_Home_Ceiling` at **0.0**, and the script was about to write 0.35 into a wetness value and
describe it in a commit message as a normal-strength correction.

**Nothing was persisted.** The script deliberately saves only after a separate check, and the
independent evidence agrees:

```
git status -- Content/Art/LevelMats/M_Home_Walls.uasset   (empty)
M_Home_Walls     20 732 B   last write 15:49:49
M_Home_Ceiling   22 004 B   last write 15:49:28
```

Both timestamps predate the run. The guard did its job.

The lesson is the one this project keeps teaching from both directions, and this instance is the
cheapest yet: **an unnamed assumption about what a parameter controls was caught by reading the
parameter's own name in the output, one line into the run.** The number was about to be written;
the label was what stopped it. `AGENTS.md` carries the same rule in its other form — *read the
comment above an assertion before you change the code* — and a parameter name is that comment.

## Where the wall speckle now stands

| explanation | state |
|---|---|
| default material / checkerboard | **eliminated** — 0 compile failures, verified by render |
| 32 × 32 normal map | **in doubt** — the accessor that produced that count contradicts file sizes |
| over-strong normal map | **live and now the leading explanation** — the normal runs at full strength and nothing attenuates it |

The fix is a **graph** edit, not a scalar: insert a `Multiply` between the `NormalDX` sample and
the Normal pin, with a constant around 0.35. That is more invasive than setting a property, it
touches a material three commits of work established as correct, and it must be verified the same
way everything else here has been — by the pixel change in a re-captured frame, not by the
absence of a warning.

**The wall speckle is still open.** What this pass established is that it is not a resolution
problem and not a wiring problem: the normal is simply arriving at full strength with no control
on it.

## A second, smaller thing this turned up

`M_Home_Walls` has `Wetness = 0.70` while `M_Home_Ceiling` has `Wetness = 0.0`. If `Wetness`
drives a wet-surface blend, a wall at 0.70 is a damp wall — which under a dark, blue-lit night
scene contributes to exactly the cold specular sheen visible in the capture. **Unverified and
untouched.** It is worth checking whether 0.70 was authored deliberately, because it is the kind
of value that gets carried over from a floor material and never revisited. Not changed here.