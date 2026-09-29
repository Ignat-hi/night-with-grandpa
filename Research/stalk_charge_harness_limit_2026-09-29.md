# Why Stalk and Charge cannot be proven by the current PIE harness

Measured 2026-09-29, live, `L_ParkNight`, no scripting shortcuts beyond the MCP bridge.

## The short version

The hunt loop is **complete in code** and **has never fired in any run**, because
the one thing that triggers it requires genuine player input, and the harness
cannot produce genuine player input. Every automated PIE session in this project
has a stationary player, so `Stalk` and `Charge` have zero transitions by
construction. That is a **harness limitation, not a game defect** — but it also
means the loop is **unproven**, and an unproven loop is not a working loop.

## The gate, quoted

`Source/GrandpaNight/Character/GNCharacter.cpp:284-294`

```cpp
// Walking makes noise at fixed distance intervals. Noise drives Grandpa.
if (!bDead && GetVelocity().Size() > 40.0f)
{
    const float DistSinceLastStep = FVector::Dist(GetActorLocation(), LastFootstepLocation);
    if (DistSinceLastStep >= FootstepIntervalDistance)
    {
        LastFootstepLocation = GetActorLocation();
        EmitFootstepNoise();
        OnFootstepTaken(IsCrouched());
    }
}
```

and `EmitFootstepNoise` ends at `:1562` with the real hearing stimulus:

```cpp
UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);
```

`GNThreat` consumes exactly that, at `GNThreat.cpp:1266` `OnPerceptionUpdated`, and
`GNThreat.cpp:1294-1295` is the only exit from Wander:

```cpp
&& LastNoiseLoudness >= ChargeHearingThreshold;   // 0.75
const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;  // 0.3
```

So the chain is: player moves → footstep noise → `ReportNoiseEvent` →
`OnPerceptionUpdated` → Stalk. Step one requires **player velocity above 40 cm/s**.

## What I tried, and why each failed

| Attempt | Result | Why |
|---|---|---|
| Teleport the player in 50 cm steps | 0 noise lines | `SetActorLocation` is a teleport: it produces **zero velocity**. The gate at `:285` never opens. |
| Teleport in one MCP script, 30 steps | 0 noise lines | Same, plus the whole script runs on the game thread, so the character never ticks between steps — the distance test never gets a chance to see intermediate positions. |
| Poke `CharMoveComp.Velocity` directly, 4× at 6 s spacing | 0 noise lines | `Velocity` **is** readable and writable through the bridge (only `max_walk_speed` and `movement_mode` refused), but `UCharacterMovementComponent` recomputes velocity from input every tick, so a value written between ticks is gone before the next one. |

The component is named `CharMoveComp` on this actor, not `CharacterMovement` — the
first velocity attempt silently no-opped on a name mismatch, which is worth
recording because it looked like a successful call.

I also spent a move placing the player in the **wrong direction**: I moved him to
`(900,-900)` while the threat was at `(-3624,1604)` — 5,168 cm apart, well outside
`HearingRange = 4000`. Corrected to 1,100 cm, which is inside it. The distance was
not the cause; velocity was.

## What a real PIE session would show

The pass criteria, from the objective and the code:

- `threat state -> Stalk` at least once, with a footstep loudness ≥ 0.3
- `threat state -> Charge` at least once, with loudness ≥ 0.75
  (sprint mult is 3.0, so a sprinting walk emits 0.55 × 3.0 = 1.65)
- `anim play 'GN_Grandpa_Anim_GN_Endo_GN_Charge' mode=1 live='…Charge'`
- and for Attack, `GN_Grab` — the only non-looping request, and the terminal beat

**This needs a human at the keyboard, or an input-injection harness that goes
through the PlayerController.** Nothing in the MCP bridge injects input. That is
the unblocking input, stated plainly rather than approximated.

## What WAS proven in the same session, so the record is not only negative

From `Saved/Logs/NightWithGrandpa.log`, one `L_ParkNight` PIE run:

```
move requests      = 30
GN_Walk anim lines = 487
chase end beat=CHASE_1_YardSprint  outcome=LosesHim elapsed=3.00s of 20.0s
                   threat=(-2489,1644,115) contact=5923cm
chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.00s of 26.0s
                   threat=(-3709,1199,115) contact=6680cm
outcome=Timeout x0
```

Two things worth having:

1. **Both beats now end `LosesHim`, not `Timeout`.** Every prior session in this
   project's history ended `outcome=Timeout threatState=Wander` — the antagonist
   never moved, so the chase could only time out. He moves now, so the beats
   resolve on their own condition. That is a real behavioural change, and it is
   the consequence of the navmesh and spawn fixes, not of any chase tuning.
2. **`escape=0cm/1960cm`** appears on the CHASE_2 start line, confirming the
   retuned 1960 cm vertical gate is the value actually running — the one that
   took the red `TestEqual(2400)` green.

`contact` also differs between the two beats (5923 cm vs 6680 cm) and from the
start line on each, which is the acceptance criterion set on 2026-09-29.
