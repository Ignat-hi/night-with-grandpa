# w92 — the other end of the loop, and what a chase actually does (2026-11-05)

**What this lane drove.** Six launches of the packaged Dev build
(`_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe`) with real mouse
and keyboard input — no console, no PIE, no editor, no code change. The aim was the half of
the loop `w90_cold_launch_acceptance_2026-11-04.md` never reached: a night that *ends*.
It ended five times, and the run that mattered most was the one where the player made noise.

**Result in four sentences.**
1. The loop closes: menu → night → both scheduled chase beats → capture → jumpscare → death
   screen → main menu, and the death screen is leaveable by keyboard and by mouse.
2. Grandpa **is** real: he killed an idle player twice, from `216.3 cm` and `215.8 cm` against
   a `220.0 cm` attack radius.
3. **The escalation ladder is real, and this is its first observation in a shipped build
   driven by the player's own input**: one sprint footstep at `loudness=1.6500` put him into
   `Charge` on the *same tick*, and he committed a `2951 cm` move to the noise location.
4. **But a scheduled chase is decided before the player moves.** If you are already outside
   the beat's lose radius when the clock strikes, it resolves `LosesHim` in 2–3 s; the park
   lets you stand `7030 cm` away at the hour.

---

## 1. The loop closes, in two different ways

| Run | CHASE_1 | CHASE_2 | Night ended | Page |
|---|---|---|---|---|
| A (`_staging\w92_runA.log`) | `Timeout` 20.00 s | `Captured` 10.18 s | `elapsed_s=190.189` (`03:10`) | `NightResult` |
| B (`_staging\w92_runB.log`) | `Timeout` 20.01 s | `LosesHim` 2.01 s | `elapsed_s=254.440` (`04:14`) | `NightResult` |

Run A, in order:

- `_staging\w92_runA.log:2039` — `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s player=(0,-1000,101) threat=(1567,1758,114) contact=3172cm threatState=Wander expectedState=Charge … gate=1`
- `_staging\w92_runA.log:2068` — `chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s … contact=3173cm threatState=Wander`
- `_staging\w92_runA.log:2179` — `chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s … contact=1817cm … expectedState=Stalk … lose=3000cm/2.0s gate=1`
- `_staging\w92_runA.log:2214` — `chase end beat=CHASE_2_TowerClimb outcome=Captured elapsed=10.18s of 26.0s … contact=216cm threatState=Attack`
- `_staging\w92_runA.log:2202` — `night terminal state=Jumpscare trigger=threat_attack outcome=Pending night_hours=3.170 elapsed_s=190.189`
- `_staging\w92_runA.log:2203` — `night beat jumpscare duration=0.800s dist_to_threat=216.3cm attack_distance=220.0cm threat=BP_Threat_C_0 player=GNCharacter_2147482353 teardown=0`
- `_staging\w92_runA.log:2217` — `BEAT name=DeathSilence gdd=GDD.md:51 music=none stinger=none sfx=none-BY-DESIGN(GDD.md:51 the fail state is silence) voice=none played=0`
- `_staging\w92_runA.log:2218` — `night terminal state=Death trigger=jumpscare_handoff outcome=Caught night_hours=3.170 elapsed_s=190.189`
- `_staging\w92_runA.log:2220` — `night failed state=Lose trigger=jumpscare_handoff outcome=Caught … event=OnNightFailed`
- `_staging\w92_runA.log:2224` — `menu page=EGNMenuPage::NightResult lang=1 title='…' rows=2`

**The jumpscare is a real beat, not a fade:** `dist_to_threat=216.3cm` against
`attack_distance=220.0cm`, `duration=0.800s`, `camera snap=1 fade=1`, and the stinger loaded
and played (`_staging\w92_runA.log:2205-2206`: `Stinger_Jumpscare.wav … 0.78 s`,
`stinger clip='Stinger_Jumpscare' gain_db=0.00 played=1`).

## 2. Grandpa kills an idle player, from the same distance, twice

`215.8 cm` and `216.3 cm` against `220.0 cm`, in two separate runs
(`_staging\w92_runB.log:2280`, `_staging\w92_runA.log:2203`). He wanders, he closes, he
attacks. An input-free night is **lost**, not survived.

⛔ **Not on a schedule.** The two losses landed at `190.189 s` (`03:10`) and `254.440 s`
(`04:14`) — 64 s apart, same player, same spawn, same build. What differs is where the
wanderer happened to be when he crossed `220 cm`. **"An idle player is caught at ~143 s" is a
single sample, not a rate.** The defensible wording is *caught in the 03:00–04:00 window,
depending on wander luck*.

## 3. ⛔ The scheduled chase does not command the threat — and that is a written contract

`AGrandpaNightGameMode::StartChaseBeat`
(`Source/GrandpaNight/GrandpaNightGameMode.cpp:2170-2247`) does four things:

- `:2195-2206` — sets the active beat, zeroes the elapsed and out-of-contact clocks, takes
  `ChaseOrigin` from the **player**;
- `:2215-2216` — `SetSprintStaminaProfile(...)` then `RefillSprintStamina()`;
- `:2221` — `SetChaseGateOpen(true)`, the one writer that makes sprint reachable;
- `:2228-2245` — one log line.

**It never touches `Threat`.** The threat is only *read*, at `:2234-2238`, for the log's
position and `GNChaseThreatStateName(Threat)`. `Rule->ExpectedThreatState` appears exactly
once, at `:2239`, **as a string chosen for the log**:

```cpp
Rule->ExpectedThreatState == EGNThreatState::Charge ? TEXT("Charge") : TEXT("Stalk"),
```

This is not an oversight — it is documented as the design, in the chase test file's own
header (`Source/GrandpaNight/Tests/GNChaseTests.cpp:81-82`):

> `//  10. The threat-state mapping is DATA, not forced: StartChaseBeat declares`
> `//      what the beat expects and does not drag the AI into it.`

So `expectedState=` is the beat's hope and `threatState=` is the truth, printed side by side.
They disagreed in **every** run, on **every** beat:

| Evidence | Actual | Expected |
|---|---|---|
| `_staging\w92_runA.log:2039` (CHASE_1) | `Wander` | `Charge` |
| `_staging\w92_runA.log:2179` (CHASE_2) | `Wander` | `Stalk` |
| `_staging\w92_runB.log:2041` (CHASE_1) | `Wander` | `Charge` |
| `_staging\w92_runB.log:2186` (CHASE_2) | `Wander` | `Stalk` |
| `_staging\w92_runC.log:2048` (CHASE_1) | `Wander` | `Charge` |
| `_staging\w92_runD.log:2042` (CHASE_1) | `Wander` | `Charge` |

And an undisturbed beat proves he is not coming. Run A, CHASE_1: `contact=3172cm` at the
start (`:2039`), `contact=3173cm` at the end (`:2068`) — **one centimetre in twenty seconds**,
while the only move request inside the beat went to a wander destination **4 798 cm** from the
player (`_staging\w92_runA.log:2054` `dest=-1792,3929,20 dist=4798cm … state=Wander`). Run B
repeats it: `3861 → 4130 cm` (`_staging\w92_runB.log:2041`, `:2070`).

**So a chase does not drag him. But he is not deaf — §4 is the half this project had never
measured.**

## 4. ✅ The ladder is real: the player's own sprint puts him into `Charge`

This is the finding that answers "где геймплей", and it took a run where the player *made
noise*. Run C (`_staging\w92_runC.log`), real `LeftShift`+`W`, no console:

- `:2048` — `chase start beat=CHASE_1_YardSprint … contact=3443cm threatState=Wander expectedState=Charge … gate=1`
- `:2054` — `chase sprint engaged stamina=6.00 pool=6.00 speed=400` *(the gate opened and the held key took effect)*
- `:2055` — `chase noise gait=sprint loudness=1.6500 sprintMult=3.00`
- `:2059` — **`threat state -> Charge`** — one millisecond after the noise, same tick
- `:2071` — `threat move request state=Charge result=RequestSuccessful dest=(-898,418,20) dist=2951cm accept=220.0cm threat_nav=on-mesh …`

The only producers of `Charge` in the class are `GNThreat.cpp:1796` (loud noise in
`OnPerceptionUpdated`) and `:2184` (the Stalk commit, also loudness-gated at `:2181`), so a
state change 1 ms after `loudness=1.6500` can only have come through the perception path —
**`UAISense_Hearing` is live in the shipped build with a real player's footsteps.** That is
the thing `known-false-claims.md` §43 recorded as unproven ("the honest coverage claim is
*the gate*, not *the hearing*").

Two more measured facts from the same run:

- **`Charge` lasts 12 s and then he gives up.** `:2059` at `16:38:49.184` → `:2089`
  `threat state -> Wander` at `16:39:01.198` = **12.014 s**, matching
  `GNThreat.cpp:2189` `if (StateTimer > 12.0f)`.
- **He charges to where you *were*, not to where you are.** The commit went to
  `dest=(-898,418,20)` (`:2071`) while the player was already moving; the beat ended
  `contact=3937cm` (`:2104`, up from `3443`), because you outran the spot. That is the
  designed "commit and re-decide" behaviour (`GNThreat.cpp:1950-1969`), not a miss.

**What this changes about §3.** Nothing in the code, and everything in the reading: the chase
beat is not supposed to drag the AI, because the AI is supposed to *hear you*. The designer's
loop is: the gate opens → you sprint → sprinting is `1.65` loud → he charges. It works. The
defect is not that the predator is deaf; it is that **the beat's gates resolve before the
predator can matter** — §5.

## 5. ⛔ A chase gate can open already satisfied, so the outcome is decided at the bell

Three data points, two beats, two runs:

| Run | Beat | `contact` at open | Beat's own `lose` | Outcome | Duration |
|---|---|---|---|---|---|
| B (`:2186`) | CHASE_2 | `3182cm` | `3000cm/2.0s` | `LosesHim` | **2.01 s of 26.0** |
| D (`:2042`) | CHASE_1 | `7030cm` | `4500cm/3.0s` | `LosesHim` | **3.00 s of 20.0** |

`_staging\w92_runD.log:2042` — `chase start beat=CHASE_1_YardSprint … player=(-0,-2912,101) threat=(-1257,4005,114) contact=7030cm … gate=1`
`_staging\w92_runD.log:2056` — `chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=3.00s of 20.0s … contact=6931cm`
`_staging\w92_runB.log:2196` — `chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.01s of 26.0s … contact=3438cm threatState=Wander outOfContact=2.01s`

In both, `ChaseOutOfContactSeconds` accumulated from the **first frame** (`outOfContact=2.01s`
in run B), the grace expired, and the beat declared itself lost while the player stood still —
because the player was already beyond the lose radius when the hour struck. In run D the
player simply walked 19 m backwards from the spawn before 01:00. The park is big enough that
this is trivial.

And when the player *is* inside the radius, the beat runs its full length and the outcome then
depends on where the wanderer happens to be: run A's CHASE_2 opened at `1817 cm` and captured
him in 10.18 s; runs A and C's CHASE_1 opened at `3172`/`3443 cm` and timed out at 20 s.

**The consequence for a player:** a chase can be won by standing in the right place, and lost
by standing in another, without either of you doing anything. The gate is measuring the
player's distance from the *threat at the bell*, not a pursuit.

## 6. The death screen renders and is leaveable — by both input paths

The render gate, three questions (`AGENTS.md` §4.1):

1. **Does it render?** ✅ `Research/evidence/w92_death_screen.png` — «Вас поймали»,
   «Дед догнал вас.», two rows («В главное меню», «Выход»), the `04:14` clock dimmed behind,
   focus ring on the second row.
2. **Can the player read it?** ✅ Title, cause, then actions, over the dimmed night. No
   clipping, no overlap.
3. **Can the player leave it?** ✅ **Both ways, by input.**
   - **Keyboard:** one `Down` moved the ring from «В главное меню» to «Выход»
     (`Research/evidence/w92_death_screen.png` *is* that frame).
   - **Mouse:** a click on «В главное меню» →
     `_staging\w92_runB.log:2306` `menu leave action=ReturnToMenu level=L_ParkNight`, then
     `:2394` `menu state=MainMenu paused=1 origin=MainMenu` (rows=3).
     Frame: `Research/evidence/w92_after_death_back_to_menu.png`.

⚠ **An engine error fires on this page and is benign — record it so the next lane does not
chase it:** `_staging\w92_runA.log:2221` / `_staging\w92_runB.log:2294` —
`LogPlayerController: Error: InputMode:UIOnly - Attempting to focus Non-Focusable widget SObjectWidget [Widget.cpp(981)]!`.
Focus still lands on the first row and both navigation paths work. It is log noise, not a
soft-lock, and the frames are why we know that.

## 7. What was NOT shown, and the blocker re-worded

- ⛔ **The amber clock (05:00+) is still unobserved at runtime.** Every night this session
  ended in the 03:00–04:00 window (`190.189 s`, `254.440 s`), so an idle player never reaches
  05:00. The blocker stands; only its wording changes: *caught in the 03:00–04:00 window
  depending on where the wanderer is*, not "caught at ~143 s".
- ⛔ **Dawn / `OnNightSurvived` was not shown in the packaged build.** Reaching 06:00 needs a
  player who actively evades for six minutes; that is a separate experiment.
- ⛔ **`Stalk` was still not seen in a real run.** Only `Charge` was. The Stalk threshold is
  `0.3` and a walk is `0.55`, so it should be reachable, but the walk step at
  `_staging\w92_runC.log:2025` (`loudness=0.5500`) did not promote him — and the distance at
  that moment is not in the log, so **why is `UNVERIFIED`**. Do not conclude the walk path is
  broken from one line with no distance on it.
- ⛔ **The hearing range/attenuation is unmeasured.** A sprint at `3443 cm` was heard; a walk
  at an unknown distance was not. This says nothing about occlusion, which is the engine's.
- Nothing above was inferred from another build or another level. Every line is from
  `_staging\w92_run{A,B,C,D}.log`, each copied from
  `_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log` after its process was killed.

## 8. The decision this implies — proposed, deliberately NOT implemented

Two independent problems, and both are balance calls, not bug fixes:

**(a) The beat cannot make him come, by contract.** Wiring `Rule->ExpectedThreatState` into
the threat would contradict `GNChaseTests.cpp:81-82`. If it is wanted, the honest form is to
change that contract deliberately (a public `AGNThreat` seam that only escalates, plus the
test rewritten to assert the opposite of what it asserts today).

**(b) The gates are timed wrong for the map.** `escape=6000cm` on CHASE_1 against
`pool=6.0s` at `speed=400` covers **2 400 cm** on a full pool — a quarter of the way, before
any recovery. Meanwhile the lose distance (`4500 cm`) is smaller than distances the player
freely stands at (`7030 cm` in run D). So the two gates that can resolve a beat are both
reachable without any pursuit happening. A defensible fix is to establish contact before the
out-of-contact clock may run (a chase can only be "lost" after it was "had"), and to price the
escape radius against the sprint pool the beat itself hands the player.

**Neither was implemented.** Changing them changes how the night plays, and the rule rows were
tuned against an antagonist that never engages. The numbers needed to price it are now on the
page: charge `520 cm/s` (`GNThreat.h:169`) against sprint `400 cm/s`
(`GNCharacter.h:912`), so a charge closes at `120 cm/s` — 3 443 cm takes ~29 s, longer than
CHASE_1's 20 s, which is exactly why a charging threat is survivable on paper and why the beat
must not be judged on capture alone.

## Evidence inventory

| Artefact | What it is |
|---|---|
| `Research/evidence/w92_chase1_nothing_chasing.png` | Clock `01:09`, CHASE_1 open (music on, `gate=1`), no threat in frame — the 31 m the beat leaves between him and the player |
| `Research/evidence/w92_death_screen.png` | `NightResult` after a real capture, focus ring moved to «Выход» by one `Down` |
| `Research/evidence/w92_after_death_back_to_menu.png` | Main menu after a real click on «В главное меню» |
| `_staging/w92_runA.log` | Packaged run A — CHASE_1 `Timeout`, CHASE_2 `Captured` 10.18 s, death `190.189 s` |
| `_staging/w92_runB.log` | Packaged run B — CHASE_2 `LosesHim` 2.01 s, death `254.440 s`, `ReturnToMenu` |
| `_staging/w92_runC.log` | Packaged run C — **sprint → `Charge` in the same tick**, 2 951 cm commit, 12.0 s charge |
| `_staging/w92_runD.log` | Packaged run D — CHASE_1 opened at `7030 cm`, `LosesHim` in 3.00 s |
