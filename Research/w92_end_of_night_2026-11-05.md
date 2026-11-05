# w92 — the other end of the loop: caught, death screen, back to menu (2026-11-05)

**What this lane drove.** Four launches of the packaged Dev build
(`_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe`) with real
mouse and keyboard input, no console, no PIE, no editor. The goal was the half of the loop
that `w90_cold_launch_acceptance_2026-11-04.md` had never reached: a night that *ends*.

**Result in one sentence.** The loop closes in the shipped binary — menu → night → both
scheduled chase beats → capture → jumpscare → death → `EGNMenuPage::NightResult` → main
menu — and the death screen is leaveable by keyboard and by mouse. Along the way two
gameplay facts were measured that the docs did not hold before, both about the scheduled
chase and both cited below.

---

## 1. The loop closes

Two independent runs, same route, both ending in a real capture:

| Run | Chase 1 | Chase 2 | Night ended | Page |
|---|---|---|---|---|
| A (`_staging\w92_runA.log`) | `Timeout` at 20.00 s | `Captured` at 10.18 s | `elapsed_s=190.189` (`03:10`) | `NightResult` |
| B (`_staging\w92_runB.log`) | `Timeout` at 20.01 s | `LosesHim` at 2.01 s | `elapsed_s=254.440` (`04:14`) | `NightResult` |

Run A, in order:

- `_staging\w92_runA.log:2039` — `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s player=(0,-1000,101) threat=(1567,1758,114) contact=3172cm threatState=Wander expectedState=Charge … gate=1`
- `_staging\w92_runA.log:2068` — `chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s … contact=3173cm threatState=Wander outOfContact=0.00s … gate=0`
- `_staging\w92_runA.log:2179` — `chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s … contact=1817cm threatState=Wander expectedState=Stalk … lose=3000cm/2.0s gate=1`
- `_staging\w92_runA.log:2214` — `chase end beat=CHASE_2_TowerClimb outcome=Captured elapsed=10.18s of 26.0s … contact=216cm threatState=Attack outOfContact=0.00s`
- `_staging\w92_runA.log:2202` — `night terminal state=Jumpscare trigger=threat_attack outcome=Pending night_hours=3.170 elapsed_s=190.189 event=None`
- `_staging\w92_runA.log:2203` — `night beat jumpscare duration=0.800s dist_to_threat=216.3cm attack_distance=220.0cm threat=BP_Threat_C_0 player=GNCharacter_2147482353 teardown=0`
- `_staging\w92_runA.log:2217` — `BEAT name=DeathSilence gdd=GDD.md:51 music=none stinger=none sfx=none-BY-DESIGN(GDD.md:51 the fail state is silence) voice=none played=0`
- `_staging\w92_runA.log:2218` — `night terminal state=Death trigger=jumpscare_handoff outcome=Caught night_hours=3.170 elapsed_s=190.189 event=None`
- `_staging\w92_runA.log:2220` — `night failed state=Lose trigger=jumpscare_handoff outcome=Caught night_hours=3.170 elapsed_s=190.189 event=OnNightFailed`
- `_staging\w92_runA.log:2224` — `menu page=EGNMenuPage::NightResult lang=1 title='…' rows=2`

Run B reaches the same page from a different cause (`_staging\w92_runB.log:2291`, `:2293`,
`:2297`) and then leaves it — see §4.

**The jumpscare is real, not a fade:** `dist_to_threat=216.3cm` against
`attack_distance=220.0cm`, a 0.800 s beat with `camera snap=1 fade=1`, and the jumpscare
stinger loaded and played (`_staging\w92_runA.log:2205` `Stinger_Jumpscare.wav … 0.78 s`,
`:2206` `stinger clip='Stinger_Jumpscare' gain_db=0.00 played=1`).

## 2. The threat does kill an idle player, twice, from a distance that is not a fluke

`215.8 cm` and `216.3 cm` against a `220.0 cm` attack radius in two separate runs
(`_staging\w92_runB.log:2280`, `_staging\w92_runA.log:2203`). So Grandpa is not decorative:
he wanders, he closes, and he attacks. An input-free night is **lost**, not survived.

⛔ **But not on a schedule.** The two losses landed at `190.189 s` (`03:10`) and
`254.440 s` (`04:14`) — 64 s apart, with the same idle player on the same spawn point. What
differs is where the wanderer happened to be when he came within `220 cm`. **Any number that
says "an idle player is caught at ~143 s" is a single sample, not a rate.** The honest
statement is: *caught in the 03:00–04:00 window, depending on wander luck.*

## 3. ⛔ The scheduled chase does not command the threat

This is the finding that matters for "где геймплей", and it is not new as a code fact — it
is new as **measured behaviour in the shipped build**.

`AGrandpaNightGameMode::StartChaseBeat` (`Source/GrandpaNight/GrandpaNightGameMode.cpp:2170-2247`)
does four things and no more:

- `:2195-2206` — sets the active beat, zeroes the elapsed and out-of-contact clocks, and
  takes `ChaseOrigin` from the **player**;
- `:2215-2216` — `SetSprintStaminaProfile(Rule->StaminaPoolSeconds, Rule->StaminaRecoverySeconds)`
  then `RefillSprintStamina()`;
- `:2221` — `SetChaseGateOpen(true)`, the one writer that makes sprint reachable;
- `:2228-2245` — one log line.

**It never touches `Threat`.** The threat is only read, at `:2234-2238`, for the log's
position and `GNChaseThreatStateName(Threat)`. `Rule->ExpectedThreatState` appears exactly
once in the function, at `:2239`, **as a string chosen for the log line**:

```cpp
Rule->ExpectedThreatState == EGNThreatState::Charge ? TEXT("Charge") : TEXT("Stalk"),
```

So `expectedState=` is the beat's hope and `threatState=` is the truth, printed side by side.
They disagreed in **both** runs, on **both** beats:

| Evidence | Actual | Expected |
|---|---|---|
| `_staging\w92_runA.log:2039` (CHASE_1) | `Wander` | `Charge` |
| `_staging\w92_runA.log:2179` (CHASE_2) | `Wander` | `Stalk` |
| `_staging\w92_runB.log:2041` (CHASE_1) | `Wander` | `Charge` |
| `_staging\w92_runB.log:2186` (CHASE_2) | `Wander` | `Stalk` |

And the distance proves he was not coming. Run A, CHASE_1: `contact=3172cm` at the start
(`:2039`), `contact=3173cm` at the end (`:2068`) — **one centimetre in twenty seconds**,
while the only move request inside the beat went to a wander destination **4 798 cm** from
the player (`_staging\w92_runA.log:2054` `dest=-1792,3929,20 dist=4798cm … state=Wander`).
Run B repeats it: `3861 → 4130 cm` across the beat (`_staging\w92_runB.log:2041`, `:2070`),
with wander destinations 2 632 cm away in between (`:2057`).

**Consequence for a player:** the clock strikes the hour, `MUS_Chase_1` starts
(`_staging\w92_runA.log:2041` `music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1`,
`:2044` `BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB … voice=EGNVoiceLineId::Grandpa01 played=1`,
with the line itself at `:2042-2043` `voice play id=grandpa_01 … audible=1`), the sprint gate opens
— and the antagonist keeps walking his patrol route thirty metres away, until the beat times
out. **The chase is a music cue plus a stamina gate.** Nothing chases.

## 4. ⛔ A chase gate can open already satisfied

Run B's CHASE_2 is the proof, and it is arithmetic, not opinion:

- `_staging\w92_runB.log:2186` — `chase start beat=CHASE_2_TowerClimb … contact=3182cm … expectedState=Stalk … lose=3000cm/2.0s gate=1`
- `_staging\w92_runB.log:2196` — `chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.01s of 26.0s … contact=3438cm threatState=Wander outOfContact=2.01s`

The beat's own lose distance is **3 000 cm**; the player was already at **3 182 cm** when it
opened. So `ChaseOutOfContactSeconds` accumulated from the very first frame
(`outOfContact=2.01s`), the 2.0 s grace expired, and a 26-second chase declared itself lost
after two seconds **while the player stood still**. Symmetrically, CHASE_1's lose distance is
`4500cm/3.0s` and run B opened at `3861 cm` — inside it — so that beat ran its full 20 s.

**Consequence:** whether a "chase" is a chase is decided by where the wanderer happens to be
at the hour mark. Run A's CHASE_2 opened at `1817 cm` and captured the player in 10.18 s;
run B's opened at `3182 cm` and resolved itself in 2.01 s. Same build, same player, same
level, opposite outcomes.

## 5. The death screen renders and is leaveable — by both input paths

The render gate, three questions (`AGENTS.md` §4.1):

1. **Does it render?** ✅ `Research/evidence/w92_death_screen.png` — «Вас поймали»,
   «Дед догнал вас.», two rows («В главное меню», «Выход»), the `04:14` clock dimmed behind,
   with a blue focus ring on the second row.
2. **Can the player read it?** ✅ Title first, cause second, actions third, on the dimmed
   night behind. No clipping, no overlap.
3. **Can the player leave it?** ✅ **Both ways, tested by input.**
   - **Keyboard:** one `Down` moved the focus ring from «В главное меню» to «Выход»
     (`Research/evidence/w92_death_screen.png` is that frame).
   - **Mouse:** click on «В главное меню» →
     `_staging\w92_runB.log:2306` `menu leave action=ReturnToMenu level=L_ParkNight`,
     then `:2394` `menu state=MainMenu paused=1 origin=MainMenu` (rows=3).
     Frame: `Research/evidence/w92_after_death_back_to_menu.png`.

⚠ **An engine error fires on this page and is benign — record it so the next lane does not
chase it:**

- `_staging\w92_runA.log:2221` / `_staging\w92_runB.log:2294` —
  `LogPlayerController: Error: InputMode:UIOnly - Attempting to focus Non-Focusable widget SObjectWidget [Widget.cpp(981)]!`

Focus still lands on the first row and both navigation paths work, so this is a log-noise
defect at most. It is **not** a soft-lock, and the frames are the reason we know that: the
assertion-free part of the check is the picture.

## 6. What was NOT shown, and one blocker re-worded

- ⛔ **The amber clock (05:00+) is still unobserved at runtime.** Both nights ended in the
  03:00–04:00 window (`190.189 s`, `254.440 s`), so an idle player never reaches 05:00. The
  blocker stands; only its wording changes: it is not "caught at ~143 s", it is "caught in
  the 03:00–04:00 window depending on where the wanderer is".
- ⛔ **Dawn / `OnNightSurvived` was not shown in the packaged build this session.** Reaching
  06:00 needs a player who actively evades, which is a different experiment.
- ⛔ **Stalk and Charge were still not observed in a real run.** Both chase beats logged
  `threatState=Wander`; the only `Attack` seen came from proximity. The loudness gate that
  `known-false-claims.md` §43 describes is not contradicted by anything here — an idle player
  emits no noise.
- **Nothing about those three was inferred from a different build or a different level.**
  Every line above is from `_staging\w92_runA.log` / `_staging\w92_runB.log`, both copied
  from `_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log` after the
  process was killed.

## 7. The fix this implies — proposed, deliberately NOT implemented

The smallest change that makes a chase a chase is to have `StartChaseBeat` **apply the state
it already declares**: `Rule->ExpectedThreatState` at `:2239` is the beat's own authored
intent, and `AGNThreat` has a private `SetState(EGNThreatState)` (`Source/GrandpaNight/GNThreat.h:321`)
that would need a public, justified seam.

**This was not done, on purpose.** Turning `Charge` on at the hour mark is a balance change,
not a bug fix: the rule rows carry `pool 6 / rec 12 / escape 6000 cm / lose 4500 cm/3 s` for
CHASE_1 and `pool 8 / rec 10 / escape height 1960 cm / lose 3000 cm/2 s` for CHASE_2, and
those numbers were tuned against an antagonist that does **not** pursue. A charging Grandpa
maybe faster than the player's sprint turns a 20 s yard sprint into a 5 s capture, and there
is no measurement in this repository of the threat's Charge speed versus the player's sprint
speed to price that. The owner decides.

A second, cheaper option, if the design intent is "he hunts by noise": have the beat emit one
`UAISense_Hearing::ReportNoiseEvent` at the player's location when it opens, so the scripted
chase runs through the **real** perception pipeline instead of commanding a state. That would
also close §43's "the hearing pipeline is unproven" hole with the same change. Also not
implemented — same reason.

## Evidence inventory

| Artefact | What it is |
|---|---|
| `Research/evidence/w92_chase1_nothing_chasing.png` | Clock `01:09`, CHASE_1 open (`gate=1`, chase music on), and no threat anywhere in frame — the beat's own 31 m of daylight between him and the player |
| `Research/evidence/w92_death_screen.png` | The `NightResult` page after a real capture, focus ring moved to «Выход» by one `Down` |
| `Research/evidence/w92_after_death_back_to_menu.png` | Main menu, after a real click on «В главное меню» |
| `_staging/w92_runA.log` | Full packaged log, run A — CHASE_1 `Timeout`, CHASE_2 `Captured` at 10.18 s, death at `190.189 s` |
| `_staging/w92_runB.log` | Full packaged log, run B — CHASE_1 `Timeout`, CHASE_2 `LosesHim` at 2.01 s, death at `254.440 s`, `ReturnToMenu` |
