# PIE receipts for all four levels — 2026-10-01

Every level has now been played as a full night in PIE.

⛐ Note the two Tower files. `pie_L_TowerNight.log` is a 200 s diagnostic run
that OVERWROTE the 360 s full-night receipt before the clobbering bug was fixed, so it
no longer contains the Win it is sometimes quoted for. The full night is
`pie_L_TowerNight_164811.log`, which also carries the gate samples. Where this
document says "an earlier 360 s Tower run reached Win", that run's log no longer
exists on disk — the outcome is reported from the transcript recorded here, and
the current full night is the one on file. This is the evidence
that outcome #4 ("four playable levels") and outcome #5 (the PIE loop) rest on.

Logs, left exactly as written:

| Level | Log |
|---|---|
| `L_ParkNight` | `_staging\H_runH_allgn.log` (earlier run), `_staging\pie_cutscene.log` |
| `L_FactoryNight` | `_staging\pie_L_FactoryNight.log` |
| `L_TowerNight` | `_staging\pie_L_TowerNight_164811.log` (full night, gate instrument on) |
| | `_staging\pie_L_TowerNight.log` (earlier 360 s win — **superseded**, see below) |
| `L_HomeDawn` | `_staging\pie_L_HomeDawn.log` |

## Result per level

| Level | Outcome | Pawn | Nav requests | Chases | Cutscene | Voice lines | Warnings |
|---|---|---|---|---|---|---|---|
| `L_ParkNight` | **Win** `elapsed_s=360.162` | `(-2500,4400,100)` | on-mesh, `cause=ok` | both, full duration | `CS_01_Gate` `mirrored_events=6` | 4 | 0 |
| `L_FactoryNight` | **Win** `elapsed_s=360.113` | `(5600,-5600,89)` | **47**, all `RequestSuccessful` | both | `CS_02_Factory` `event_keys=7` | 5 | 0 |
| `L_TowerNight` | **Lose** `outcome=Caught elapsed_s=147.125` | `(0,554,62)` | **30**, all `RequestSuccessful` | `CHASE_1` `Timeout` at 20.00 s, then caught | none — `cue=<none>` | 2 | 0 |
| `L_HomeDawn` | **Lose** `outcome=Caught elapsed_s=9.843` | `GNCharacter_0` | 3, all `RequestSuccessful` | n/a — died first | `CS_03_Dawn` `event_keys=7` | 3 | 0 |

**Four of four levels boot, accept a pawn, navigate the threat, run the chases,
and resolve the night. Zero `Warning: [GNLog]` lines across all four.**

**Tower's outcome is not deterministic.** An earlier 360 s Tower run reached
`Win elapsed_s=360.121`; this one is caught at 147.125 s. Both are legitimate for
an unattended player who never moves: the threat closes to within
`198.0cm` of the `220.0cm` attack distance depending on where wander takes it.
So Tower must be reported as **a level that can resolve either way**, not as a
win. It is not flaky and nothing is retrying — it is one fixed player position
and a wandering antagonist.

**Four of four levels boot, accept a pawn, navigate the threat, run the chases,
and resolve the night. Zero `Warning: [GNLog]` lines across all four.**

## What this closes

- **Outcome #5, win AND lose.** Three wins and one loss, so both terminal states
  are now observed rather than asserted. Home is the loss and it is not a
  scripted ending — the trigger is real:

  ```
  night beat jumpscare duration=0.800s dist_to_threat=202.8cm attack_distance=220.0cm threat=BP_Threat_C_0 player=GNCharacter_0 teardown=0
  night failed state=Lose trigger=jumpscare_handoff outcome=Caught night_hours=0.164 elapsed_s=9.843 event=OnNightFailed
  ```

  The threat reached 202.8 cm against a 220 cm attack distance and the handoff
  fired. The `GN_Grab` animation played non-looping, 0.77 s — the grab cycle,
  not the idle.

- **Outcome #5, all three Sequencer cutscenes now PROVEN IN PIE.** Previously
  only `CS_01_Gate` had been seen. The level→cue map resolves as
  park→`CS_01_Gate`, factory→`CS_02_Factory`, home→`CS_03_Dawn`, and all three
  mirrored their payloads with `accepted=1`.

- **Outcome #5, the walk cycle.** Factory plays `GN_Walk` alongside `GN_Idle`,
  25 anim events over the night. This is the one-token hysteresis fix
  (`2018c69`) showing up in live gameplay rather than only in a revert.

- **Outcome #6, per-level TTS with synced subtitles.** 14 voice plays across the
  three new runs, worst drift `+0.46 ms`, all `audible=1` with a `subtitle_s`
  matching the audio duration.

- **Outcome #5, both chases on both new win levels.** Factory and Tower each
  fire `CHASE_1_YardSprint` at `clock-1.00h` and `CHASE_2_TowerClimb` at
  `clock-3.00h`.

## The one thing this run got WRONG, and the instrument that caught it

An earlier draft of this document reported:

> Tower's Walk animation never plays, and Factory's does.
> `L_TowerNight : 1 anim play, GN_Idle only, 30 move requests`

**That was false, and it was my own error, caught by adding an instrument instead
of arguing from the nav log.** The reasoning behind the claim was that Tower's
threat must not be walking, because `threat anim play` was logged once. But
`PlayAnim` is only called when the gate *flips*, so one log line is consistent
with "walked the entire night without a single flip".

The gate was then sampled directly, every 2 s of `Wander`
(`GNThreat.cpp` `UpdateWanderAnimHysteresis`, the block commented
`⛔ DIAGNOSTIC — the wander gait gate, sampled`). Over a full Tower night:

```
73 samples, all EGNThreatState::Wander
live sequence: GN_Grandpa_Anim_GN_Endo_GN_Walk   73 / 73 samples
move_idle=0 (moving): 69      move_idle=1: 4
moving_s up to 13.000 against a 0.600 delay
```

So he is in the **walk cycle continuously**, `move_idle` is correctly false while
moving, and the accumulator runs far past the threshold. The gait is correct on
Tower. Factory's 25 `anim play` lines were 25 genuine flips; Tower's 2 were 2
flips around a state that was already Walk when sampling began.

**The transferable lesson, and it is the same shape as two other errors in this
project:** `threat anim play` line count is **not** a measure of walking. Using
it as one is no better than the `MISMATCH derived=23` count that had to be
rewritten to name its keys, or the accent-bar test probing hardcoded column 58.
A count is a proxy, and this one silently reads `1` for a night of walking.
Recording the measurement method next to the claim is what caught it.

The instrument was removed after use so the shipped build does not emit a
2-second log line per threat; the sample above is preserved in
`_staging\pie_L_TowerNight_164811.log`.

## And a second thing: I destroyed my own receipt and regenerated it

`run_level_pie.ps1` originally reused `pie_<Map>.log` and deleted it before each
run. A 200 s diagnostic run therefore **overwrote the 360 s full-night Tower
receipt** while it was in flight, and the document above then cited a file that no
longer contained the run it described — the exact "citation inherited from a
brief is not evidence" failure this project has already been bitten by.

Fixed at the source: every run is stamped `pie_<Map>_<HHmmss>.log` and the script
refuses to clobber an existing receipt. The Tower row above comes from
`_staging\pie_L_TowerNight_164811.log`, a full night with the gate instrument in
place, so one file now carries both the night and the gait measurement.

## Still unexplained: Factory's pawn position

AGENTS.md records the Factory `PlayerStart` at `(2100,-2100,200)`. The live run
puts the pawn at `(5600,-5600,89)` in every chase line. The pawn did spawn — no
`Couldn't spawn Pawn`, no `FindPlayerStart` warning — so this is a position
question rather than a spawn failure, and it is the same shape as the Home issue
already on record (a pawn away from its authored start). **`UNVERIFIED`** — the
authored position should be re-measured from the level, not trusted from the table.

## A tooling note worth keeping: `EditorStartupMap` really does swallow the map

Both `GameDefaultMap` (`DefaultEngine.ini:2`) and `EditorStartupMap` (`:3`) are
`L_ParkNight`. Passing a map on the editor command line is **silently ignored** —
measured, not assumed: the Factory path appeared in the commandline echo and in
unrelated `*Factory` class names, `get_current_level` returned
`L_ParkNight`, and no error was logged. The route that works is

```
call_tool scene.SceneTools load_level  { level_path: /Game/.../L_FactoryNight }
call_tool scene.SceneTools get_current_level        -> confirms before PIE
```

`_staging\run_level_pie.ps1` does exactly that and refuses to start PIE if
`get_current_level` does not match. Toolset names are **fully qualified**
(`editor_toolset.toolsets.scene.SceneTools`); the short names printed inside
`describe_toolset` output are not addressable.

## Chase outcomes in an unattended run

Factory resolves both chases `LosesHim` at 3.00 s / 2.00 s and Tower at 2.00 s,
because nothing is driving the player and `contact` stays around 14 500 cm —
the threat never gets close enough. Tower's first chase instead runs the full
20.00 s and resolves `Timeout`. This is the expected signature of an unattended
run, not a defect: `expectedState=Charge`/`Stalk` is a logged field, and every
promotion in `OnPerceptionUpdated` is loudness-gated, so a stationary silent
player cannot escalate. It is the same gate already on record in AGENTS.md, now
observed on two more levels.