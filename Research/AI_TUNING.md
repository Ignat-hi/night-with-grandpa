# AI_TUNING — Night with Grandpa (UE 5.8)

**Lane:** Agent 4 — AI / threat tuning + difficulty curve.
**Owner of this file only.** New file, 2026-09-25.
**Scope of writes:** `Research/` only. `Source\`, `Config\`, `Content\`, `Art\`, `Audio\` and the
`.uproject` are **untouched** by this document. No UBT build was run. No editor, Blender or
REAPER was launched. `llama-server` / `ask-eyes.ps1` were **not** used.

**Rule for this file:** every statement about existing code cites `file:line`. Every number that
is not traceable to `GDD.md` is marked `[PROPOSED]`. Nothing here changes the design — this tunes
an approved design and names the code locations a C++ lane must edit.

**Companion:** `Research/DIFFICULTY_MODEL.md` (player side).
**Dependency update — `Research/GAMEPLAY_LOOP.md` landed (123 355 B) while this file was being
written.** It was absent when §0 was drafted, so the §0 reasoning is independent. It has now been
read for conflicts, and the result is unusually good:

**Corroboration (two lanes, same numbers, same sources, no coordination):** `GAMEPLAY_LOOP.md:312-320`
independently derives `HearingRange = 7273.0` from the same `4000 / 0.55` arithmetic and the same
UE model; `:363` independently reaches "crouch at 0.2475 falls below 0.3 ⇒ he does not notice",
which is my §C.2 table; `:204` proposes the same Phase-1 clock gate (`bClockAwardsWin`) that my
§D.1 calls for. **Property name adopted from that file below** so the lanes do not fork.

**Gap I can close for them:** `GAMEPLAY_LOOP.md:1038` flags its own item as *"This is the documented
model, but I did not read `UAISenseConfig_Hearing` in the 5.8.3 source. The whole of §3.4's …"*.
It is read. The primary evidence is `AISense_Hearing.cpp:147`
(`if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness)) continue;`)
and the engine's own doc comment at `AISense_Hearing.h:100`: *"otherwise modifies the squared
distance of the sensor's range."* Their §3.4 is VERIFIED, not `UNVERIFIED`.

**One genuine disagreement, recorded rather than buried.** `GAMEPLAY_LOOP.md:367` puts the rain
mask on the **threshold** (*"`RainMask` 0.55 on the **threshold**, not the loudness"*, calling rain
"a *global* difficulty reducer; puddles are a *local* aggro sp[otter]"). My §D.4 proposed putting it
on **`HearingRange`**. **Their placement is the better one, and I am adopting it.** A threshold
multiplier leaves `HearingRange` as a pure distance figure and keeps the GDD's 40 m / 120 m intact
at the nominal no-rain condition; scaling `HearingRange` instead would move the walk figure that
§B.2 is built on, and `GDD.md:40` states the 40 m without a rain caveat. The revised recommendation
is therefore: `RainMaskingThresholdScale` `[PROPOSED]` 0.60 / 0.75 / 0.85 / 0.95, applied to
**`StalkHearingThreshold` and `ChargeHearingThreshold` only**, leaving `HearingRange` alone. Puddles
remain a local loudness *spike* (raise, never lower) — same file, same reasoning.

---

## 0. The one fact that decides Section C

Before any table: the engine's hearing model is **linear in loudness**, and it is stated in the
engine source, not inferred.

`Engine/Source/Runtime/AIModule/Private/Perception/AISense_Hearing.cpp:143-150`

```cpp
const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);
const FVector::FReal DistToSoundSquared = FVector::DistSquared(Event.NoiseLocation, Listener.CachedLocation);

// Limit by loudness modified squared range (this is the old behavior)
if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))
{
    continue;
}
```

The engine's own doc comment says the same thing in words —
`Engine/Source/Runtime/AIModule/Classes/Perception/AISense_Hearing.h:100`:
`Loudness of the noise. If MaxRange is non-zero, modifies MaxRange, otherwise modifies the
squared distance of the sensor's range.`

**So: audible distance = `HearingRange` × `Loudness`. Linear. Not inverse-square, not a falloff
curve.** The sound gets *further*, not *quieter-then-silent*.

The loudness value arrives on the stimulus as `FAIStimulus::Strength` —
`Engine/Source/Runtime/AIModule/Classes/Perception/AIPerceptionTypes.h:172` takes
`StimulusStrength`, stored at `AIPerceptionTypes.h:149` (`float Strength;`), and it is populated
with `ClampedLoudness` at `AISense_Hearing.cpp:165`.

**This closes an open item.** `Research/CHASE_SPECS.md:168` and `:410` record item 5 as
`UNVERIFIED`: *"Whether 3x loudness = 3x audible distance depends on how GNThreat's hearing config
decays loudness with distance, and I have not read that config."* It is now read. **3× loudness is
exactly 3× audible distance**, and that is precisely why `SprintNoiseLoudnessMultiplier = 3.0`
was chosen (`GNCharacter.h:169-172`). The multiplier is not a guess; it is arithmetically correct
against this engine. `CHASE_SPECS.md` item 5 can be marked **VERIFIED**.

Second consequence, also new: **the `MaxRange` parameter of `ReportNoiseEvent` can only ever
*narrow* the range, never widen it.** `AISense_Hearing.cpp:147` tests `HearingRangeSq` first and
`continue`s on failure, so a stimulus is discarded before line 152's `MaxRange` test is ever
reached. There is no per-stimulus way to make a sound carry *further* than `HearingRange`.
Any design that wants "loud carries further without moving the walk figure" **cannot** be done
with `MaxRange`. It has to be done with `HearingRange` itself.

---

## SECTION A — The complete tunable inventory

### A.0 Method and totals

Scanned every header under `E:\GNight\Source\` for `UPROPERTY(EditAnywhere`. Result:

| Class | Header | `EditAnywhere` count |
|---|---|---|
| `AGNThreat` | `GNThreat.h` | **15** |
| `AGNCharacter` | `Character\GNCharacter.h` | 12 (listed in A.2 for completeness; not the tuning spine) |
| `AGrandpaNightGameMode` | `GrandpaNightGameMode.h` | **6** |
| `AGNGameUserSettings`, `AGNVoiceSubsystem` | — | 0 |

**Spine of this document: `AGNThreat` + `AGrandpaNightGameMode` = 21 tunables.**

| Verdict | Count | Names |
|---|---|---|
| `WIRED` — read in C++, the value changes behaviour | **15** | see A.1/A.2 |
| `DEAD` — never read anywhere in C++ or Blueprint | **4** | `StalkHearingThreshold`, `ChargeHearingThreshold`, `CloseProximityDistance`, `NearProximityDistance` |
| `PARTIAL` — read, but the value does not mean what its name says | **2** | `RetreatNavSnapRadius`, `ThreatSpawnNavSnapRadius` |
| **Total** | **21** | |

Plus a third table, **A.3**, which is not tunables but is load-bearing: gameplay values that are
**hard-coded literals with no `UPROPERTY` at all**. Four of the six state-machine durations live
there, and so does `HearingRange`. Section B cannot be applied by a designer until A.3 is promoted.

`DEAD` verification method: a recursive symbol search over all 13 `.h`/`.cpp` files under
`E:\GNight\Source\` for each name, all files, no glob. Results are quoted inline per row. For
`CloseProximityDistance` / `NearProximityDistance` the search returns **exactly one hit each** —
the declaration itself. Neither is `BlueprintReadOnly`, so there is no Blueprint read path either.

### A.1 `AGNThreat` — 15 tunables (`Grandpa|Tuning`)

Defaults quoted verbatim from `E:\GNight\Source\GrandpaNight\GNThreat.h`.

| # | Name | h:line | Default | Unit | Read at | Verdict | Note |
|---|---|---|---|---|---|---|---|
| A1.1 | `WanderRadius` | `GNThreat.h:41` | `1800.0f` | cm | `GNThreat.cpp:229,230` | **WIRED** | X/Y only, Z forced to 0 (`GNThreat.cpp:228-231`), so it is a planar disc. |
| A1.2 | `StalkHearingThreshold` | `GNThreat.h:45` | `0.3f` | loudness 0..∞ | **nowhere** | 🔴 **DEAD** | Sole search hit is the declaration. |
| A1.3 | `StalkAcceptanceRadius` | `GNThreat.h:54` | `440.0f` | cm | `GNThreat.cpp:238` | **WIRED** | Deliberately decoupled from `AttackDistance` (BUG-T3 fix). Reproduces the old `AttackDistance*2` value exactly. |
| A1.4 | `ChargeHearingThreshold` | `GNThreat.h:58` | `0.75f` | loudness 0..∞ | **nowhere** | 🔴 **DEAD** | Sole search hit is the declaration. |
| A1.5 | `AttackDistance` | `GNThreat.h:62` | `220.0f` | cm | `GNThreat.cpp:244, 368` | **WIRED** | Two jobs: Charge acceptance radius **and** the proximity kill. Unlike A1.3 these are *not* decoupled. |
| A1.6 | `FlashlightLethalRange` | `GNThreat.h:66` | `900.0f` | cm | `GNThreat.cpp:341` | **WIRED** | GDD-pinned, 9 m (`GDD.md:41`). Must not move — see §B.4. |
| A1.7 | `FlashlightBeamDotThreshold` | `GNThreat.h:74` | `0.925f` | cosine | `GNThreat.cpp:331` | **WIRED** | `acos(0.925) = 22.33°` half-angle. Header's "~22 deg" is correct. |
| A1.8 | `FlashlightVerticalLethalRange` | `GNThreat.h:83` | `900.0f` | cm | `GNThreat.cpp:342` | **WIRED** ⚠ *default is non-binding* | At 900 it can never reject: `DistToPlayer ≤ 900` already implies `\|ΔZ\| ≤ 900`. Park/Factory are bit-identical to the pre-BUG-T1 build. See §B.4 for the Tower value. |
| A1.9 | `FlashlightScareTime` | `GNThreat.h:87` | `1.2f` | s | `GNThreat.cpp:350` | **WIRED** | Decays at 1:1 when out of beam (`GNThreat.cpp:359`). |
| A1.10 | `RetreatDuration` | `GNThreat.h:91` | `8.0f` | s | `GNThreat.cpp:171, 410` | **WIRED** | Also defines the re-stalk half-life at `:171`. |
| A1.11 | `RetreatDistance` | `GNThreat.h:95` | `2400.0f` | cm | `GNThreat.cpp:289` | **WIRED** ⚠ *rung 1 of 3* | The ladder at `GNThreat.cpp:283` tries `{1.0, 0.5, 0.25}`, so the realised distance may be 2400, 1200 **or 600**. |
| A1.12 | `RetreatNavSnapRadius` | `GNThreat.h:101` | `200.0f` | cm | `GNThreat.cpp:285, 296` | 🟡 **PARTIAL** | **Two different meanings on one knob.** At `:285` it becomes a cube *half-extent* (`FVector(200,200,200)` ⇒ an 8 m box). At `:296` it becomes a *maximum travel distance*. A designer who sets 400 to "snap 4 m" gets an ~6.9 m half-box. Fix in §F. |
| A1.13 | `WanderSpeed` | `GNThreat.h:105` | `170.0f` | cm/s | `GNThreat.cpp:33, 119` | **WIRED** | |
| A1.14 | `StalkSpeed` | `GNThreat.h:109` | `260.0f` | cm/s | `GNThreat.cpp:123, 141` | **WIRED** | Also reused as the Retreat speed (`:141`). |
| A1.15 | `ChargeSpeed` | `GNThreat.h:113` | `520.0f` | cm/s | `GNThreat.cpp:127` | **WIRED** | |

**`AGNThreat` subtotal: 12 WIRED · 2 DEAD · 1 PARTIAL = 15.**

### A.2 `AGrandpaNightGameMode` — 6 tunables

| # | Name | h:line | Default | Unit | Read at | Verdict | Note |
|---|---|---|---|---|---|---|---|
| A2.1 | `RealSecondsPerGameHour` | `GrandpaNightGameMode.h:33` | `60.0f` | s / game-hour | `GrandpaNightGameMode.cpp:67` | **WIRED** | The only `BlueprintReadOnly` in this class. 60 s ⇒ a 6-minute night. |
| A2.2 | `ThreatClass` | `GrandpaNightGameMode.h:73` | *(unset)* | `TSubclassOf` | `GrandpaNightGameMode.cpp:28, 50` | **WIRED** | Unset ⇒ silent night, by design (`:29-32`). |
| A2.3 | `ThreatSpawnLocation` | `GrandpaNightGameMode.h:77` | `ZeroVector` | cm | `GrandpaNightGameMode.cpp:38, 42` | **WIRED** | |
| A2.4 | `ThreatSpawnNavSnapRadius` | `GrandpaNightGameMode.h:85` | `200.0f` | cm | `GrandpaNightGameMode.cpp:42` | 🟡 **PARTIAL** | `FVector(200,200,200)` is a cube half-extent, so the accepted projection may travel up to the diagonal **346 cm**, not 200. Unlike the retreat path there is **no travel check** (contrast `GNThreat.cpp:296`). A 3.5 m teleport to another floor is possible if one is within 346 cm of Z. Fix in §F. |
| A2.5 | `CloseProximityDistance` | `GrandpaNightGameMode.h:89` | `1200.0f` | cm | **nowhere** | 🔴 **DEAD** | `EditAnywhere`, **no `BlueprintReadOnly`**, zero C++ reads. Not settable-into-effect by any consumer. |
| A2.6 | `NearProximityDistance` | `GrandpaNightGameMode.h:92` | `3600.0f` | cm | **nowhere** | 🔴 **DEAD** | Same. |

**`AGrandpaNightGameMode` subtotal: 3 WIRED · 2 DEAD · 1 PARTIAL = 6.**

> ⚠ **Stale citation found.** `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:747-748` and `:702` cite
> these two properties as `GrandpaNightGameMode.h:81` and `:84`. The true lines are **89 and 92**.
> `:702` also cites `:81` for `ThreatSpawnNavSnapRadius`, true line **85**. All three are off by
> 8 lines — consistent with `ThreatSpawnNavSnapRadius` being inserted at `:84-85` after that spec
> was written. `:33`, `:73`, `:77` in the same table are still correct. A docs lane should correct
> those four citations; I have not edited another lane's file.

### A.3 Not tunables, but they behave like tunables — the hard-coded set

These are **not** in Section A's count because they have no `UPROPERTY`. They are listed because
Section B's preset table cannot be applied by anyone without promoting them, and because two of
them are the subject of the loudness decision.

| # | Value | Location | Current | Should be |
|---|---|---|---|---|
| H1 | `HearingConfig->HearingRange` | `GNThreat.cpp:24` | `4000.0f` | 🔴 **the single most important missing tunable.** See §0 and §C. |
| H2 | `HearingConfig->SetMaxAge(4.0f)` | `GNThreat.cpp:25` | `4.0f` s | stimulus memory window |
| H3 | Wander forget timer | `GNThreat.cpp:379` | `16.0f` s | `WanderForgetTime` |
| H4 | Stalk cold timer | `GNThreat.cpp:387` | `14.0f` s | `StalkGiveUpTime` |
| H5 | Stalk→Charge commit delay | `GNThreat.cpp:392` | `2.0f` s | `StalkCommitDelay` |
| H6 | Stalk→Charge silence window | `GNThreat.cpp:393` | `3.0f` s | `NoiseSilenceWindow` |
| H7 | Charge timeout | `GNThreat.cpp:402` | `12.0f` s | `ChargeTimeout` |
| H8 | Grandpa capsule | `GNThreat.cpp:20` | r44 / h96 cm | geometry |
| H9 | `bCanWalkOffLedges` / `JumpZVelocity` | `GNThreat.cpp:34-35` | `false` / `0.0f` | he can neither step off nor jump — see §E |
| H10 | Player crouch speed | `GNCharacter.cpp:48` | `110.0f` cm/s | `MaxWalkSpeedCrouched` is a hard literal, not a tunable |
| H11 | Player spot cone | `GNCharacter.cpp:37-39` | atten 2800, inner 7.0°, outer 13.5° | the *visual* cone A1.7 is measured against |
| H12 | Footstep emission gate | `GNCharacter.cpp:118` | `Velocity().Size() > 40.0f` | no tunable; also means a crouched walk under 40 cm/s is **silent** |
| H13 | Senses configured | `GNThreat.cpp:22-29` | **Hearing only.** `// Hearing is Grandpa's world. Sight config intentionally absent.` | no sight sense exists — see §B.3 and §D |

**On H12 — a real, undocumented stealth mechanic.** `GNCharacter.cpp:118` gates footstep noise on
`GetVelocity().Size() > 40.0f`. Crouch speed is 110 cm/s (`GNCharacter.cpp:48`), so crouching
still emits. But *any* motion under 40 cm/s emits nothing at all, in any gait, regardless of
crouch. There is no GDD line for this and no tunable. It is a hidden safe-movement band. Marked
`[PROPOSED]` in §D as something the difficulty presets must account for, and it is one of the
unfair-death candidates in `DIFFICULTY_MODEL.md`.

### A.4 What is structurally absent (not dead — never built)

| # | Missing system | GDD source | Consequence |
|---|---|---|---|
| M1 | **Rain/puddle noise masking** — "ливень маскирует шаги (порог слышимости падает)" | `GDD.md:40` | No tunable, no code. `HearingRange` is a constant. The single most atmospheric GDD mechanic is unimplemented. Needs `RainNoiseMaskingFactor` + a surface-type read. |
| M2 | **Breath / hold-breath meter** — "шкала воздуха", Space | `GDD.md:42` | `GNCharacter` has `Stamina` only. No breath, no hold, no scale. See `DIFFICULTY_MODEL.md`. |
| M3 | **Hiding (E)** — bushes, wardrobe, under a table | `GDD.md:42` | No `SetHidden`, no hide volume, no `IA_` for E beyond the existing 6 actions. |
| M4 | **Flashlight battery** — "Фонарь мигает при разряде (батарейки собираются по уровню)" | `GDD.md:41` | No battery, no flicker, no per-level pickup count. |
| M5 | **Senses other than hearing** | `GDD.md:24` ("Зрение почти отсутствует") | Deliberate for Phases 1-3. **But `GDD.md:156` (Phase 4) requires "Дед видит свет" through the peephole** — a light-seeing rule with no sight sense behind it. See §D. |
| M6 | **Per-level difficulty selection** | — | Nothing anywhere selects a difficulty. `GNGameUserSettings` handles video/AA only. §B defines the numbers; *nothing* reads them. |
| M7 | **Per-phase AI escalation** | `GDD.md:27-29` | `SetState` is called only by perception, timers, the flashlight test and the proximity kill. There is no hook for "phase changed, become more aggressive." `EGNSceneId` (`GNGameTypes.h:20-26`) is **declared and never read** anywhere. |

> M7 is a fifth dead surface and it is load-bearing for §D: **the 4-phase difficulty curve in
> Section D cannot be implemented without new code**, because nothing currently knows what phase
> it is. `AGrandpaNightGameMode.h:72` even says *"set per-phase in level"* for `ThreatClass` — but
> `SpawnThreat()` is called exactly once, from `BeginPlay` (`GrandpaNightGameMode.cpp:23`). There
> is no re-spawn and no per-phase swap.

---

## SECTION B — Per-difficulty presets

### B.0 What the GDD actually pins, and what it does not

Only **five** AI numbers are traceable to `GDD.md`. Everything else in this section is
`[PROPOSED]` and is marked as such, per-row, in the source column.

| GDD-pinned AI value | GDD line | Value |
|---|---|---|
| Hearing — walk | `GDD.md:40` — «Дед слышит на 40 м.» | 40 m ⇒ `HearingRange = 4000 / 0.55` = **7272.73 cm** (see §0 for why the division) |
| Hearing — sprint | `GDD.md:40` — «Бег (Shift) — на 120 м, почти самоубийство.» | 120 m ⇒ same 7272.73 × 1.65 = **12000 cm** exactly |
| Flashlight lethal range | `GDD.md:41` — «ближний (< 9 м) в лицо → мгновенный рывок и джампскейр» | **900 cm — identical at every difficulty** |
| Factory night length | `GDD.md:43` — «фаза 2 — реальные 8 минут до 6:00» | `RealSecondsPerGameHour = 480 / 6` = **80.0 s** |
| Cover / breath distance | `GDD.md:42` — «если тот в 3 м» | 300 cm (Phase-4 / hiding only; no current implementation) |

`GDD.md:40` also pins the **ratio** 120/40 = 3.0, which is already implemented as
`SprintNoiseLoudnessMultiplier = 3.0` (`GNCharacter.h:172`) and is arithmetically exact against
the engine's linear model (§0). That one is WIRED and correct today.

**Everything in §B that is not one of the five above is `[PROPOSED]`.** The four difficulty names
(Easy / Normal / Horror / Nightmare) are mine — the GDD has no difficulty tiers anywhere. So is
the whole shape of the ramp. This is tuning an approved design, not a redesign: the states, the
loop, the 9 m rule and the 40/120 m rule are all unchanged.

### B.1 The spine rows — speeds, hearing, attack, flashlight

| Row | Tunable | h:line | **Easy** | **Normal** | **Horror** | **Nightmare** | Source |
|---|---|---|---|---|---|---|---|
| `HearingRange` | **H1** new | `GNThreat.cpp:24` | **5455** | **7273** | **8000** | **9000** | Normal = GDD 40/120. Others `[PROPOSED]`, scaled ±25 / +10 / +24 %. Walk / crouch / sprint metres in §B.2. |
| `StalkHearingThreshold` | `GNThreat.h:45` | | 0.22 | **0.30** | 0.26 | 0.22 | **Normal = today's default.** Others `[PROPOSED]` — lower = you are heard by quieter things. |
| `ChargeHearingThreshold` | `GNThreat.h:58` | | 0.60 | **0.75** | 0.62 | 0.55 | Normal = today's default. Others `[PROPOSED]`. |
| `WanderSpeed` | `GNThreat.h:105` | | 150 | **170** | 190 | 210 | Normal = default. Others `[PROPOSED]`. |
| `StalkSpeed` | `GNThreat.h:109` | | 230 | **260** | 300 | 340 | Normal = default. Others `[PROPOSED]`. |
| `ChargeSpeed` | `GNThreat.h:113` | | 440 | **520** | 600 | 680 | Normal = default. Others `[PROPOSED]`. |
| `AttackDistance` | `GNThreat.h:62` | | 260 | **220** | 200 | 180 | Normal = default. Others `[PROPOSED]`. A *smaller* catch radius is harder to satisfy while sprinting, so harder = tighter. Cross-ref `CHASE_SPECS.md:323` which already flags 220 as too generous for a sprinting boy. |
| `FlashlightLethalRange` | `GNThreat.h:66` | | **900** | **900** | **900** | **900** | 🔒 **GDD-pinned, `GDD.md:41`. Not a difficulty knob. See §B.4.** |
| `FlashlightVerticalLethalRange` | `GNThreat.h:83` | | **900** | **900** | **900** | **900** | Flat-ground value, unchanged — see §B.4 for the reasoning that 900 cannot alter flat behaviour. |
| `FlashlightBeamDotThreshold` | `GNThreat.h:74` | | 0.900 | **0.925** | 0.940 | 0.950 | Normal = default. `[PROPOSED]`. Cosine: 0.900 = 25.8°, 0.925 = 22.3°, 0.940 = 19.9°, 0.950 = 18.2°. Higher = narrower cone = harder to hold on him. Must stay **wider** than the 13.5° visual spot (`GNCharacter.cpp:39`) at every tier or the aim lies — all four satisfy that. |
| `FlashlightScareTime` | `GNThreat.h:87` | | 1.8 | **1.2** | 0.9 | 0.6 | Normal = default. `[PROPOSED]`. Time you must hold the beam before he gives up. |
| `RetreatDuration` | `GNThreat.h:91` | | 10.0 | **8.0** | 6.0 | 4.0 | Normal = default. `[PROPOSED]`. He also re-stalks after half of this (`GNThreat.cpp:171`). |
| `WanderRadius` | `GNThreat.h:41` | | 2400 | **1800** | 1400 | 1000 | Normal = default. `[PROPOSED]`. Smaller = less cover from simply standing still. |
| `StalkAcceptanceRadius` | `GNThreat.h:54` | | 500 | **440** | 380 | 320 | Normal = today's value exactly. `[PROPOSED]`. |

### B.2 Derived audible distances (the GDD's real deliverable)

`audible = HearingRange × loudness`, per §0. Loudness values from the player side, all
`[PROPOSED]`-but-currently-live: crouch `0.55 × 0.45 = 0.2475`, walk `0.55`, sprint
`0.55 × 3.0 = 1.65` (`GNCharacter.h:225, 229, 172`).

| Difficulty | `HearingRange` | crouch | walk | sprint |
|---|---|---|---|---|
| Easy | 5455 | 13.5 m | **30 m** | 90 m |
| **Normal** | **7273** | 18 m | **40 m** ✅ GDD | **120 m** ✅ GDD |
| Horror | 8000 | 20 m | 44 m | 132 m |
| Nightmare | 9000 | 22 m | 49.5 m | 148 m |
| *(today's build)* | *4000* | *9.9 m* | *22 m* ❌ | *66 m* ❌ |

**The last row is the finding.** The build in the repo today delivers **22 m**, not the GDD's
40 m, because `HearingRange` is a hard-coded literal (`GNThreat.cpp:24`) that nobody could change
without a recompile. Nobody changed it, so the GDD's headline perception number has never once
been live in a build.

### B.3 Sight range and FOV — honest answer: they do not exist

The brief asks for sight range and FOV per difficulty. **Neither exists, and I will not invent
current values.**

`GNThreat.cpp:22-29` configures exactly one sense:

```cpp
HearingConfig = CreateDefaultSubobject<UAISenseConfig_Hearing>(TEXT("HearingConfig"));
HearingConfig->HearingRange = 4000.0f;
HearingConfig->SetMaxAge(4.0f);
Perception->ConfigureSense(*HearingConfig);
Perception->bAutoActivate = true;
// Hearing is Grandpa's world. Sight config intentionally absent.
Perception->SetDominantSense(UAISense_Hearing::StaticClass());
```

There is no `UAISenseConfig_Sight`, no `SightRadius`, no peripheral-vision angle. This is
**correct and GDD-backed** — `GDD.md:24`: *«Зрение почти отсутствует: старческая катаракта в обеих
глазах, белый туман. Свет для него — не „увидеть", а „обида"».* Grandpa does not see. Light is an
insult to him, not a detection channel.

So the only angular gate in the entire AI is `FlashlightBeamDotThreshold` — the *player's* beam
tolerance, not his vision. It is in §B.1 and it is the correct place for the aiming difficulty.

**One exception, and it is a real design hole.** `GDD.md:156` (Phase 4, Home): *«глазок (фонарик =
смотреть в глазок, но Дед видит свет!)»* — at the peephole, **Grandpa sees the light.** That is
the single sanctioned sight rule in the design, and there is no sense behind it. Resolution in §D
and §F: this must be a **scripted proximity rule in the phase-4 level**, not a general sight
sense. Adding `UAISenseConfig_Sight` to `AGNThreat` would break Phases 1–3, where the GDD says he
is blind.

`[PROPOSED]` forward-looking tunables, **not** to be added now: `SightRange` and
`SightFOVDegrees`, both defaulting to 0 = disabled, so a future phase can enable them per-level
without touching Phases 1–3. Listed in §F as *do not build yet*.

### B.4 The `FlashlightLethalRange` constraint — verified and preserved

Requirement: flat-ground behaviour must stay bit-identical, and 900 must survive on flat ground.

**Verified.** The lethal test is `GNThreat.cpp:341-342`:

```cpp
const bool bLethalRange = DistToPlayer <= FlashlightLethalRange
    && VerticalDelta <= FlashlightVerticalLethalRange;
```

`DistToPlayer` is a full 3D `FVector::Dist` (`GNThreat.cpp:316`). Therefore
`DistToPlayer ≤ 900` **implies** `|ΔZ| ≤ 900`. At the default
`FlashlightVerticalLethalRange = 900` the second clause is *logically implied by the first* and
can never reject. Flat ground has `|ΔZ| ≈ 0`, which is under any value. So:

- Setting `FlashlightVerticalLethalRange` to 900 (or anything ≥ 900) **cannot** change flat-ground
  behaviour. Not approximately — cannot. Confirmed by construction, not by measurement.
- `FlashlightLethalRange` stays **900 at all four difficulties**, because `GDD.md:41` states it as
  a rule of the fiction («ближний (< 9 м) в лицо»), not as a balance parameter. A difficulty that
  made the light safe at 9 m would be contradicting the design.
- Difficulty therefore moves lethality **only** via `FlashlightBeamDotThreshold` and
  `FlashlightScareTime` (§B.1). That is the right place: it taxes *aiming and nerve*, not the
  stated rule.

**The Tower's vertical value: `FlashlightVerticalLethalRange = 300.0f` `[PROPOSED]`.**

Justification, tied to the number rather than to taste:

- The tower deck pitch is **420 cm** (`LEVELS_TOWER_HOMEDAWN_SPEC.md` BUG-T1 discussion, and the
  same figure the `GNThreat.h:80-81` comment cites).
- At `VerticalLethalRange = 300`, a player one deck up has `|ΔZ| = 420 > 300` ⇒ the second clause
  **rejects**. The light in his eyes from the deck above is **not** an instant kill.
- The 120 cm of margin below the pitch is deliberate buffer. Navmesh deck heights are authored, not
  measured; a deck authored at 400 instead of 420 would sit *inside* a 420 bound and reopen the
  kill. 300 gives a deck-pitch error of 28 % before the rule breaks.
- It is still `≥` the plausible error of a same-deck standing position (±100 cm of capsule
  centre travel), so **on-deck play is untouched** — the 9 m rule behaves exactly as the GDD says.
- The *beam* test at `GNThreat.cpp:331-332` has **no vertical term** and uses
  `Player->GetFlashlightRange()` = 2400 (`GNCharacter.h:142`). So from the deck above you can still
  blind him: the exposure timer runs and he **Retreats** (`GNThreat.cpp:350-355`). The deck above
  is a place where the light is a *tool* rather than a *mistake*. That is exactly the inversion
  the Tower wants.

`[PROPOSED]` and **per-level only**: 900 for `L_ParkNight` and `L_FactoryNight`, 300 for
`L_TowerNight`. Never 300 globally.

### B.5 State durations, hearing memory, crouch, sprint loudness, retreat

| Row | Tunable | h/cpp:line | **Easy** | **Normal** | **Horror** | **Nightmare** | Source |
|---|---|---|---|---|---|---|---|
| `WanderForgetTime` | **H3** new | `GNThreat.cpp:379` | 20.0 | **16.0** | 13.0 | 10.0 | Normal = today's literal. Others `[PROPOSED]`. |
| `StalkGiveUpTime` | **H4** new | `GNThreat.cpp:387` | 18.0 | **14.0** | 11.0 | 8.0 | Normal = today's literal. Others `[PROPOSED]`. |
| `StalkCommitDelay` | **H5** new | `GNThreat.cpp:392` | 3.0 | **2.0** | 1.5 | 1.0 | Normal = today's literal. Others `[PROPOSED]`. |
| `NoiseSilenceWindow` | **H6** new | `GNThreat.cpp:393` | 4.0 | **3.0** | 2.5 | 2.0 | Normal = today's literal. Others `[PROPOSED]`. Lower = he commits to the last heard spot faster. |
| `ChargeTimeout` | **H7** new | `GNThreat.cpp:402` | 15.0 | **12.0** | 10.0 | 8.0 | Normal = today's literal. Others `[PROPOSED]`. |
| `HearingMaxAge` | **H2** new | `GNThreat.cpp:25` | 5.0 | **4.0** | 4.0 | 5.0 | Normal = today's literal. `[PROPOSED]`. Longer memory is easier — he keeps a stale fix. |
| `RetreatDistance` | `GNThreat.h:95` | | 2000 | **2400** | 2600 | 2800 | Normal = default. `[PROPOSED]`. |
| `RetreatNavSnapRadius` → **split** into two, see §F.4 | `GNThreat.h:101` | | — | — | — | — | Split into `RetreatSnapExtent` (cm, half-box) and `RetreatMaxTravel` (cm). Normal values `[PROPOSED]` 200 / 200. |
| `SprintNoiseLoudnessMultiplier` | `GNCharacter.h:172` | | 2.4 | **3.0** | 3.4 | 3.8 | 🔒 **Normal = 3.0 is GDD-pinned** (`GDD.md:40`, 120/40). Others `[PROPOSED]`. **Note:** the name says "multiplier on loudness" but the engine turns loudness into a *distance* (§0), so ±0.4 here is ±24 % of the GDD's 120 m. Raising it above 3.0 means sprinting is *louder than the GDD says*; that is a deliberate difficulty decision and must be written down as one, not slipped in. |
| `CrouchedNoiseMultiplier` | `GNCharacter.h:229` | | 0.55 | **0.45** | 0.38 | 0.32 | Normal = default. `[PROPOSED]`. Crouch reach at Normal: 18 m (§B.2). |
| `FootstepNoiseLoudness` | `GNCharacter.h:225` | | 0.55 | **0.55** | 0.55 | 0.55 | **Do not touch.** It is the denominator of the GDD's 40 m. Changing it moves walk hearing without touching `HearingRange`, which would silently invalidate §B.2. If difficulty needs to move the walk figure, move `HearingRange`. |
| `SprintStaminaPool` / `Recovery` | `GNCharacter.h:162,167` | | 8.0 / 9.0 | **6.0 / 12.0** | 5.0 / 13.0 | 4.0 / 15.0 | Normal = defaults, and the pool reads in seconds by construction (`GNCharacter.cpp:146-148`). Others `[PROPOSED]`. Cross-ref `DIFFICULTY_MODEL.md`. |

### B.6 How a preset is actually applied — the gap nobody should be surprised by

**There is no difficulty system.** M6 in §A.4. `GNGameUserSettings`
(`GNGameUserSettings.h`/`.cpp`) handles video and anti-aliasing; it holds no AI values, and
`AGNThreat` / `AGrandpaNightGameMode` read nothing from it. So §B is, today, **a specification for
a table that does not exist.**

The cheapest honest application path, in order of effort — I am not choosing for the C++ lane, but
the option order matters:

1. **Zero code: four `BP_Threat` Blueprint children** + four per-level `GameMode` children, with
   the values typed in the details panel. Works for every `EditAnywhere` in §A.1/A.2 **today**.
   Does **not** work for §A.3 (H1–H7) — those are literals.
2. **One C++ function: `ApplyDifficulty(EGNDifficulty)`** on `AGNThreat`, a `switch` assigning the
   §B values at `BeginPlay`. Requires H1–H7 to be promoted to `UPROPERTY` first. ~60 lines.
3. Not recommended: a data table / DataAsset. Overkill for 21 floats, and it adds a load step.

**Recommendation: option 2, gated on A.3.** The hard-coded literals at `GNThreat.cpp:24-25` and
`:379-402` are the real blocker, not the absence of a difficulty enum. Promoting them is a
mechanical, low-risk change that this document specifies exactly (§C.3, §F.2).

---

## SECTION C — The loudness-axis decision

### C.1 The problem, restated with the engine's own numbers

Two things are true at once and they are usually presented as a conflict. They are not.

1. `StalkHearingThreshold` (`GNThreat.h:45`) and `ChargeHearingThreshold` (`GNThreat.h:58`) are
   declared and never read. `LastNoiseLoudness` (`GNThreat.h:168`) is written at
   `GNThreat.cpp:164` and never read.
2. `OnPerceptionUpdated` (`GNThreat.cpp:154-176`) moves Wander → Stalk on **any** successfully
   sensed stimulus, regardless of how quiet it was.

And separately: `HearingRange` is 4000 (`GNThreat.cpp:24`), which delivers a **22 m** walk, not the
GDD's **40 m** (`GDD.md:40`).

The framing I was given — that wiring loudness "requires growing `HearingRange` to ~12000, which
changes `L_ParkNight` feel" — is **half wrong, and the half that is wrong is the load-bearing
half**. Per §0, audible distance is `HearingRange × Loudness`. The sprint figure is *already*
`3.0 ×` the walk figure, by construction, from `SprintNoiseLoudnessMultiplier = 3.0`
(`GNCharacter.h:172`). So:

- The correct `HearingRange` is **7273**, not 12000.
- 7273 delivers walk = 40 m **and** sprint = 120 m **simultaneously and exactly** — both GDD
  numbers, from one number.
- The 3.0 in the header comment at `GNCharacter.h:169-172` is not an approximation of the GDD, it
  is the exact ratio the GDD specifies, validated against the engine.

**The "12000" figure in the brief is the sprint *distance*, mistaken for the *range* parameter.**
Wiring loudness does require touching `HearingRange` — that part is real — but the value is
7273 and both GDD numbers land together. There is no sacrifice being made.

### C.2 What wiring the thresholds actually *buys* — the three-gaits argument

This is the part that settles the decision, and it is not about distance at all.

Today's gait → response mapping, from `GNCharacter.cpp:343-348` and `GNThreat.cpp:161-175`:

| Gait | Emitted loudness | Reaches him at | What he does today |
|---|---|---|---|
| Crouch | 0.2475 | 9.9 m | **Stalk.** Any sensed stimulus. |
| Walk | 0.55 | 22 m | **Stalk.** |
| Sprint | 1.65 | 66 m | **Stalk** — *not* Charge. |

Two design failures fall out of that table:

- **Crouching is not stealth.** It buys you distance but not *silence*, and silence is what the
  GDD's hiding rules are built on (`GDD.md:42`, the 3 m breath rule). Today a crouched footstep
  at 9 m flips him into a stalk exactly as loudly as a walk at 9 m. `CrouchedNoiseMultiplier`
  (`GNCharacter.h:229`) is therefore only half a mechanic.
- **Sprinting is not dangerous.** `GDD.md:40` calls 120 m *«почти самоубийство»* — almost suicide.
  A sprint today produces a stalk, not a charge. And `Charge` is unreachable from `Wander` by any
  stimulus: the only `Wander → Charge` path is `GNThreat.cpp:392-397`, which requires
  `StateTimer > 2.0f` **and** 3 s of *silence* since the last noise — i.e. he only charges a spot
  that has gone **quiet**. A sprinting player is the *least* likely to trigger it. That is the
  mechanism behind `CHASE_SPECS.md:239-242`'s "distance cannot break it" and
  `CHASE_SPECS.md:156`'s "1.65 > 0.75, every single sprint step is a Charge trigger" — the
  arithmetic was right and the behaviour was inverted, because nothing read the 1.65.

Now apply the thresholds, and the **existing player-side numbers map onto three distinct AI
responses with no new tuning anywhere**:

| Gait | Loudness | vs `StalkHearingThreshold` 0.3 | vs `ChargeHearingThreshold` 0.75 | New response |
|---|---|---|---|---|
| Crouch | 0.2475 | **below** | below | **ignored.** He hears a shape, does nothing. |
| Walk | 0.55 | above | **below** | **Stalk.** He comes to look. |
| Sprint | 1.65 | above | **above** | **Charge.** He runs, immediately, from wherever he is. |

`0.3` sits between crouch and walk. `0.75` sits between walk and sprint. **Both defaults are
already in the right place for the three gaits to separate cleanly** — the numbers were designed
correctly and then thrown away by `LastNoiseLoudness = 1.0f` at `GNThreat.cpp:164`. Restoring
them is a *restoration*, not a design.

That is the argument. The GDD's three-verb vocabulary (тихо двигайся / идти / бежать) becomes three
AI states, and "sprint is almost suicide" becomes literally true.

### C.3 The verdict

**Option C — split the axes — and the split is not where the brief put it.**

- ❌ **Option A** (wire loudness *and* grow range to 12000) — 12000 is the sprint *distance*, not
  the range. Using it would make walk hearing 66 m, breaking the GDD's 40 m.
- ❌ **Option B** (delete the two thresholds) — would delete the only mechanism that makes crouch
  meaningful and sprint lethal, both of which the GDD explicitly states.
- ✅ **Option C, corrected:** the two axes are **who decides** (loudness → AI state, currently
  severed) and **how far it carries** (`HearingRange`, currently a hard-coded literal). They were
  never in conflict; both were simply not reachable by a designer. Sever *and* re-expose both.

Concretely, three changes:

1. **Re-expose `HearingRange`** as a tunable (H1) at the GDD value 7273.
2. **Restore `Stimulus.Strength`** into `OnPerceptionUpdated` and gate the state change on it.
3. **Gate the new `Wander → Charge` edge** behind a tunable so Easy can decline it and a shipped
   level can be re-levelled without a recompile.

### C.4 The exact code change

**No new function signature is needed.** The brief asked what the new signature would be; the
honest answer is that the existing one already carries the data and only its body is wrong.
`OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)` is correct as declared
(`GNThreat.h:148`). `Stimulus.Strength` is populated with `ClampedLoudness` at
`AISense_Hearing.cpp:165` and declared at `AIPerceptionTypes.h:149`.

**Change 1 — `E:\GNight\Source\GrandpaNight\GNThreat.h`, insert after line 58** (i.e. directly
after `ChargeHearingThreshold`, before the `AttackDistance` doc comment at line 60):

```cpp
	/** Base hearing range (cm), before loudness scaling. A stimulus of loudness L
	 *  is audible out to HearingRange * L — see AISense_Hearing.cpp:147
	 *  (DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)); the engine
	 *  model is LINEAR in loudness, not a falloff curve.
	 *  GDD §2.2 "Дед слышит на 40 м" with FootstepNoiseLoudness 0.55
	 *  (GNCharacter.h:225) therefore needs 4000/0.55 = 7273 cm, and the same
	 *  value yields exactly 120 m for a sprint because
	 *  SprintNoiseLoudnessMultiplier is 3.0 (GNCharacter.h:172) — 120/40 is the
	 *  GDD's own ratio. This is a hard-coded 4000 at GNThreat.cpp:24 today,
	 *  which delivers 22 m, not 40 m. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Perception")
	float HearingRange = 7273.0f;

	/** GDD §2.2: "Бег (Shift) — на 120 м, почти самоубийство." A stimulus at or
	 *  above this loudness sends him straight into Charge from any state,
	 *  instead of making him stalk a spot that then has to go quiet for 3 s
	 *  (GNThreat.cpp:392-397). Disable on Easy so the shipped Park night keeps
	 *  its current feel without a recompile. */
	UPROPERTY(EditAnywhere, Category = "Grandpa|Perception")
	bool bChargeOnLoudNoise = true;
```

**Change 2 — `GNThreat.cpp:24`**, one line:

```cpp
-		HearingConfig->HearingRange = 4000.0f;
+		HearingConfig->HearingRange = HearingRange;
```

(Order matters: `HearingRange` is a member initialiser, so it is already 7273 by the time the
constructor body runs. Nothing else to change.)

**Change 3 — `GNThreat.cpp:161-175`**, the body of `OnPerceptionUpdated`, inside the existing
`if (Stimulus.WasSuccessfullySensed())`:

```cpp
 	if (Stimulus.WasSuccessfullySensed())
 	{
 		LastKnownNoiseLocation = Stimulus.StimulusLocation;
-		LastNoiseLoudness = 1.0f;
+		// The stimulus carries the loudness the player actually emitted
+		// (AISense_Hearing.cpp:165 -> AIPerceptionTypes.h:149). Hard-coding 1.0
+		// here is what made both thresholds dead and made crouch worth nothing.
+		LastNoiseLoudness = Stimulus.Strength;
 		LastNoiseTime = GetWorld()->GetTimeSeconds();
 
-		if (State == EGNThreatState::Wander)
+		// A sprint crosses ChargeHearingThreshold on the spot. A walk lands
+		// between the two thresholds and only earns a stalk. A crouch falls
+		// below StalkHearingThreshold and is heard but not acted on — which is
+		// what GNCharacter.h:229's CrouchedNoiseMultiplier was for.
+		const bool bLoudEnoughToCharge = bChargeOnLoudNoise
+			&& LastNoiseLoudness >= ChargeHearingThreshold;
+		const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;
+
+		if (bLoudEnoughToCharge
+			&& (State == EGNThreatState::Wander || State == EGNThreatState::Stalk))
+		{
+			SetState(EGNThreatState::Charge);
+		}
+		else if (bLoudEnoughToStalk && State == EGNThreatState::Wander)
 		{
 			SetState(EGNThreatState::Stalk);
 		}
 		else if (bLoudEnoughToStalk
-			&& State == EGNThreatState::Retreat && StateTimer > RetreatDuration * 0.5f)
+			&& State == EGNThreatState::Retreat && StateTimer > RetreatDuration * 0.5f)
 		{
 			SetState(EGNThreatState::Stalk);
 		}
 	}
```

Four notes for the reviewer, all of which change behaviour and must be agreed before merge:

- `LastKnownNoiseLocation` / `LastNoiseTime` are still updated for a below-threshold stimulus.
  That is deliberate: he *should* know roughly where the sound was. But it means a silent crouch
  still refreshes the 16 s Wander forget timer (`GNThreat.cpp:379-383`), so camping quietly never
  lets him drift. If that is wrong, gate those two lines on `bLoudEnoughToStalk` too.
- The `Wander → Charge` edge is **new**. Today it does not exist. `SetState(Charge)` sets
  `MaxWalkSpeed = ChargeSpeed` (`GNThreat.cpp:127`) and `UpdateMovement` then paths at the player's
  live location with `AttackDistance` acceptance (`GNThreat.cpp:241-247`).
- `bChargeOnLoudNoise = false` reproduces today's behaviour exactly, which is the escape hatch for
  Easy and for a level that must not change.
- `SetState(Charge)` from `Wander` resets `StateTimer` (`GNThreat.cpp:113`), so the
  `ChargeTimeout = 12.0f` at `GNThreat.cpp:402` starts from the charge. That is the desired
  reading: he gets 12 s to reach you, or gives up.

### C.5 What this changes in shipped content, honestly

`L_ParkNight` is a shipped level. Two of its numbers move:

| | Before | After | GDD |
|---|---|---|---|
| Walk heard at | 22 m | **40 m** | 40 m ✅ |
| Sprint heard at | 66 m | **120 m** | 120 m ✅ |
| Crouch heard at | 9.9 m | **18 m** | — |
| Crouching in his hearing radius | still triggers a stalk | **triggers nothing** | — |
| Sprinting near him | triggers a stalk | **triggers a charge** | *«почти самоубийство»* ✅ |

The mitigation is structural, not a hope: `bChargeOnLoudNoise` and `HearingRange` are now
per-level `EditAnywhere`, so a per-level `BP_Threat` can set `bChargeOnLoudNoise = false` and
`HearingRange = 4000` to restore today's feel with **zero recompiles** — which is exactly the
lever that did not exist before. **The regression risk was never "the change is unsafe", it was
"the change is unrevertable without a C++ lane."** That is now fixed by the change itself.

---

## SECTION D — Difficulty curve over the four phases

### D.0 The blocker, stated first

**The curve cannot be implemented without new code, and that is a finding, not a caveat.**

- `AGrandpaNightGameMode::SpawnThreat()` is called exactly once, from `BeginPlay`
  (`GrandpaNightGameMode.cpp:23`). There is no re-spawn, no phase swap, no escalation hook.
- `EGNSceneId` (`GNGameTypes.h:20-26`) lists `ParkNight`, `FactoryNight`, `TowerNight`,
  `HomeDawn` and is **read nowhere in the codebase** (M7, §A.4). Nothing knows what phase it is.
- `AGNThreat` has no phase input of any kind. Its only inputs are stimuli, timers, the flashlight
  and the proximity test.
- `GrandpaNightGameMode.h:72` even documents `ThreatClass` as *"set per-phase in level"* — but with
  a single spawn that comment describes a capability that is not there.

**Minimum viable escalation mechanism `[PROPOSED]`:** `NotifyGameHourPassed(int32 Hour)` is already
dispatched every hour (`GrandpaNightGameMode.cpp:76-84` → `OnGameHourPassed`, declared
`GrandpaNightGameMode.h:65`). Phase boundaries are whole hours (0/2/4/6 in §D.1). So a per-level
Blueprint can already listen to `OnGameHourPassed` and drive Grandpa without touching C++ — the
only C++ need is a setter on `AGNThreat` for the per-phase overrides in §D.2. Name it
`ApplyPhaseOverrides(float SpeedScale, float HearingScale, ...)` or, simpler and more in keeping
with the existing code: expose the §B fields as `BlueprintReadWrite` and let the phase Blueprint
write them directly. `SetState` already re-applies speeds (`GNThreat.cpp:116-144`), so a speed
change needs an explicit re-apply.

### D.1 The phase boundaries

The GDD fixes the *order* and the *content*; it does not fix hour boundaries. The clock is
`CurrentGameHour` 0..6 (`GrandpaNightGameMode.cpp:67,70`), so boundaries must land on integers.

| Phase | Level | GDD hour gate | GDD source |
|---|---|---|---|
| 1 | `L_ParkNight` — «Чёрный пруд» | **no clock** — «дойти до подъезда (любое время)» | `GDD.md:43` |
| 2 | `L_FactoryNight` — «Кожзавод №4» | **8 real minutes to 6:00** ⇒ `RealSecondsPerGameHour = 80.0` | `GDD.md:43` |
| 3 | `L_TowerNight` — «Водокачка» | `[PROPOSED]` hours 0→3 | `GDD.md:152` |
| 4 | `L_HomeDawn` — «Дом» | `[PROPOSED]` hours 0→6 | `GDD.md:156` |

**Phase 1 needs no gate at all** — which is the *point* of `GDD.md:43`'s "любое время", and it is
also the answer to the brief's "the night clock has no per-level gate". The clock is a Phase-2+
device. Phase 1 should be won by reaching a door, and the clock should not even be running. The
code today runs the clock unconditionally from `BeginPlay` (`GrandpaNightGameMode.cpp:66-73`) and
wins at hour 6 regardless of level, so **Phase 1 "wins" by standing still for six minutes** — the
   reported bug. Fix is a per-level **`bClockAwardsWin`** bool `[PROPOSED]` — name adopted from
   `GAMEPLAY_LOOP.md:204`, which specifies the same gate independently — defaulting to the current
behaviour, set `false` on `L_ParkNight`.

### D.2 The escalation mechanism — per-phase multipliers `[PROPOSED]`

Rather than four separate `BP_Threat` assets (which drifts the moment §B changes), one
`BP_Threat` plus four phase-preset rows. Each row is a multiplier on the §B difficulty value, so
the two axes stay orthogonal: **difficulty is a property of the player, phase is a property of the
narrative.**

| Phase | Speed × | `HearingRange` × | `AttackDistance` × | `FlashlightScareTime` × | `WanderRadius` × | Start state | Justification |
|---|---|---|---|---|---|---|---|
| **1** Park | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | **Wander**, far | GDD `GDD.md:27`: «Дед уже вышел на свой обход» — on his round, not hunting. Cover is plentiful («кусты, беседка, туалет, карусель»). Baseline. |
| **2** Factory | 1.10 | 0.85 | 1.00 | **0.60** | 0.55 | Wander, close | GDD `GDD.md:28` gives three explicit changes: «меньше ходит» ⇒ `WanderRadius` 0.55, «больше слушает стоя» ⇒ longer stalk commitment, «фонарик почти бесполезен» ⇒ `FlashlightScareTime` 0.60 (0.72 s at Normal). The 0.85 hearing cut is the GDD's «идти на слух» — indoors he is *less* precise, which is the only way "go by ear" is survivable. |
| **3** Tower | 1.00 | 0.70 | 0.55 | 1.00 | 0.40 | Wander, **ground floor** | GDD `GDD.md:152`: «Дед-эндоскелет ходит **ВНИЗУ**». He does not follow you up. `AttackDistance` 0.55 (121 cm) is below the 420 cm deck pitch, so even a mis-prompted proximity kill cannot reach across a floor. `FlashlightVerticalLethalRange = 300` (§B.4) is the other half of "upstairs is safe". |
| **4** Home | 0.95 | **0.60** | 0.80 | 1.00 | 0.30 | **fixed point: the door** | GDD `GDD.md:156`: Grandpa «входит через подъезд — держи дверь». He does not roam; he is a door-holder. `HearingRange` 0.60 is the hardest number in the game — 0.60 × 40 m = **24 m** of walk-hearing inside a 72 m² flat (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.7.2), whose longest dimension is under 10 m. **You are inside his hearing range for essentially the whole level.** Difficulty comes from the room, not from his speed. |

### D.3 The curve table — the deliverable

| Phase | Grandpa state at start | Aggression | Player capability | Expected survival `[PROPOSED]` | What makes it harder than the last |
|---|---|---|---|---|---|
| **1** — Park, rain, open | `Wander`, 18 m patrol disc around spawn (H-A1.1) | **Lowest.** Blind, slow (170), loses interest in 16 s. Attacks only if you walk into 220 cm or blind him at < 9 m. | Flashlight fully effective (1.2 s to scare, 9 m to kill). Bushes, gazebo, toilet, carousel. Walking at 240 is 2× safe. Crouch reach 18 m. | ~3-5 deaths typical; most first-timers lose 0-2 | — (baseline) |
| **2** — Factory, interior, 8 min | `Wander`, **5 m** radius (WanderRadius 0.55) | **Higher, but quieter.** He stops ranging and starts *committing* — StalkGiveUp 14 s is long relative to a 5 m disc, so once he has a fix he keeps it. Flashlight 0.72 s to scare. | Flashlight degraded to 0.60×. Must go by ear; the GDD says the floor is full of reflections that mask the beam. Under tables, wardrobes, shelving. | ~2-4 deaths | **Loss of the light.** The one lever that was free in Phase 1 now takes 0.72 s of committed aim in a space too small to aim in, and he is already close. |
| **3** — Tower, vertical | `Wander`, **ground floor only**, WanderRadius 0.40 | **Lowest raw numbers, highest perceived threat.** He is slower to find you (HearingRange 0.70 = 28 m walk) and physically cannot reach you (deck pitch 420 > AttackDistance 121). | The floor is the information channel: GDD `GDD.md:152` «шаги отзываются в железных настилах». Height buys silence. Light from above is a *tool* (300 cm vertical bound) not a mistake. | ~1-2 deaths, and they are mostly missteps | **The player is exposed the moment they descend.** Silence is height; height is finite; the window closes. Plus the first scripted vertical chase (`GDD.md:167` CHASE_2) which the AI cannot supply (§E). |
| **4** — Flat at dawn, 72 m² | `Retreat`-looping at the door; effectively a **fixed threat**, not a patroller | **Relentless but slow.** Hearing 0.60 means you are heard *always*. No space to break line. WanderRadius 0.30 ≈ nothing. | Ears-to-the-door listen, peephole with the flashlight (which he can see the light of — `GDD.md:156`, M5). Survive to 6:00. | ~1 death, and it should be a fair one | **No room.** Phase 3 was open vertical space; Phase 4 is 72 m². Every Phase-3 instinct (crouch, go quiet, gain height) is either unavailable or already assumed. The GDD calls it «зеркальный геймплей Фазы 1» — mirrored because the *house* defends you and *he* holds the door. |

### D.4 The two design holes this exposes

1. **`GDD.md:156` requires Grandpa to see light in Phase 4, and there is no sight sense.** See §B.3.
   `[PROPOSED]` resolution: a **scripted** rule in `L_HomeDawn` — a sphere overlap on the peephole
   actor that calls `SetState(Charge)` when the flashlight is on and he is within the door radius.
   Do **not** add `UAISenseConfig_Sight` to `AGNThreat`; `GDD.md:24` says he is blind and adding it
   would invalidate Phases 1-3.
2. **`GDD.md:40`'s rain masking does not exist** (M1). On a level called «Чёрный пруд» in a rain
   storm, the GDD's own headline mechanic — *«ливень маскирует шаги (порог слышимости падывает)»* —
   is unimplemented, and Phase 1's difficulty is therefore flatter than designed. The puddle
   mechanic it pairs with (*«собственная лучша под ногами звенит»*) is also absent. This is the
   single highest-value missing mechanic for Phase 1 specifically, and it is also the natural home
   for the loudness axis the brief is worried about. **Correction after reading
   `GAMEPLAY_LOOP.md:367`, which puts the mask on the *threshold* and is right to: scaling
   `HearingRange` would move the 40 m walk figure that `GDD.md:40` states without a rain caveat,
   whereas scaling the thresholds leaves `HearingRange` a pure distance number and keeps the GDD's
   40/120 m intact at the nominal no-rain condition. Adopted: `[PROPOSED]`
   `RainMaskingThresholdScale` (Easy 0.60 / Normal 0.75 / Horror 0.85 / Nightmare 0.95), applied to
   `StalkHearingThreshold` and `ChargeHearingThreshold` **only**. Puddles stay a local loudness
   *spike* — they raise, never lower — plus a surface-type read.

---

## SECTION E — The verticality problem

### E.1 The verdict

**The Tower is a stealth level. Not a chase level.**

Three independent facts force this, and all three are in the code or the GDD:

1. **The GDD says so.** `GDD.md:152`: «Дед-эндоскелет **ходит ВНИЗУ** — его шаги отзываются в
   железных настилах.» He walks *below*. The level's information channel is the floor, not the
   room. That is a stealth-level grammar.
2. **He cannot follow you up.** `AttackDistance = 220` cm (`GNThreat.h:62`) is tested against
   `FVector::Dist(MyLoc, PlayerLoc)` — a **3D** distance (`GNThreat.cpp:316`). The deck pitch is
   420 cm. `420 > 220`, so standing one deck up is **structurally outside his kill radius** before
   any tuning is considered. §D.2 then tightens it to 121 cm, widening the structural margin.
3. **He has no vertical movement primitive.** Every move he makes is
   `AAIController::MoveToLocation` (`GNThreat.cpp:232, 238, 244, 262`). There is no climb, no
   ladder use, no `SetActorLocation` anywhere in `GNThreat.cpp`. Pathfinding resolves on the
   navmesh, and a ladder is not a walkable surface.

**The one exception is not the AI's job.** `GDD.md:167` mandates CHASE_2 — «вертикальная погоня по
башне: **Дед лезет следом по лестнице**». That sentence cannot be satisfied by this AI. It is a
scripted set-piece, and it must be built as one: a `Timeline` / Sequencer beat that drives his
position along the ladder spline, or an `ANavLinkProxy` ladder link that makes the navmesh
vertically connected for the duration of the chase only. Both are level-side. Neither is a
`GNThreat` change. **See §E.4 for which.**

### E.2 Why BUG-T1/T2/T3 all bite only here — and the one mechanism behind T2

All three fixes are in the current build (`GNThreat.cpp:330` 3D normal, `:272-304` the retreat
ladder, `:238` + `GNThreat.h:54` the decoupled acceptance radius) and **none has been observed in
PIE** — `L_TowerNight` does not exist as a `.umap`, and input is unbound
(`AGENTS.md` §3.1, §4 priority 0), so it could not be tested even if it did.

They share one root cause, and it is worth stating because it predicts the *next* bug: **Wander
self-heals from an unreachable target, and Stalk and Charge do not.**

| State | Target | Behaviour when the target is off his navmesh island |
|---|---|---|
| `Wander` | random XY point around the anchor (`:228-231`) | Guarded: `if (Status != Idle) break;` (`:223-226`). A failed move returns to `Idle`, so **he re-rolls a new point next tick.** Self-correcting. |
| `Stalk` | `LastKnownNoiseLocation`, acceptance 440 (`:238`) | **Unguarded.** The same impossible request is re-issued every frame forever. He walks to the closest reachable edge and stands there. |
| `Charge` | the player's live location, acceptance 220 (`:244`) | **Unguarded**, and worse — the target *moves*, so he trails it to the nearest reachable point. |
| `Retreat` | **Fixed** by BUG-T2's ladder (`:283, 296`) | The `FindRetreatDestination` returns `false` and `:260-266` issues **nothing** rather than a hopeless request. |

That asymmetry *is* BUG-T2: `Retreat` was the only state with a failure path, and T2 was exactly the
"frozen 8 s in your face" symptom. **Stalk and Charge still have no failure path.** On a tower deck
a `Stalk` aimed at a noise heard one floor up will pin him against a railing for the full
`StalkGiveUpTime` — 14 s at Normal. The same failure, the same duration, a different state. It has
not been reported as a bug because the Tower does not exist. **Recommend the C++ lane port
`FindRetreatDestination`'s pattern into the Stalk and Charge branches** — it is ~15 lines and it is
the same defensive class of fix as the two already in the file (`IsAlreadyBound` at `:54-57`, the
spawn projection at `GrandpaNightGameMode.cpp:39-46`). §F.1 item 6.

### E.3 Per-deck AI behaviour the Tower needs

Deck pitch **420 cm** (from `GNThreat.h:80-81` and the Tower spec). `[PROPOSED]` for the zone layout;
the `HearingRange` / vertical-lethal numbers are §D.2 and §B.4.

| Zone | His `WanderRadius` | `StalkAcceptanceRadius` | `FlashlightVerticalLethalRange` | `AttackDistance` | Design intent |
|---|---|---|---|---|---|
| **Z0 — hall / pumps** | 1200 (0.55×) | 300 | 900 (he is *at* your floor) | 220 | The only place you can be caught by proximity. He patrols it densely. The 8-minute clock is a lie here — it is a knife fight. |
| **Z1 — catwalk A** | — | 200 | **300** | 121 | He may come up if a noise reaches him and a nav-link exists. From Z2 above you are safe; from Z1 you are not. |
| **Z2 — catwalk B** | — | 150 | **300** | 121 | Squeezed. Metal creak (`GDD.md:152` «металл выдаёт скрипом») is the hazard. |
| **Z3 — roof hatch / window** | — | 120 | **300** | 121 | The goal. `StalkAcceptanceRadius` 120 is the figure `GNThreat.h:51-52` already anticipates: *«L_TowerNight wants ~120»*. |
| **The ladder (CHASE_2)** | n/a | n/a | 300 | scripted | `GDD.md:167`. Not AI. §E.4. |

Two `[PROPOSED]` mechanics the Tower needs and does not have, both in M1/M7 territory:

- **Deck material modulates emitted loudness** — `GDD.md:152`'s «металл выдаёт скрипом» is the
  inverse of the design's usual bargain: on metal you are *louder*, not quieter, and the floor tells
  him where you are even when you do nothing. `[PROPOSED]` `SurfaceLoudnessOverride` read from the
  physical material under the player. This is the loudness axis's *missing third axis*: not "how
  loud is the player" but "what is he standing on".
- **Height attenuation** — `GDD.md:152` «чем выше Игнат, тем тише он для Деда». The GDD says
  explicitly that height reduces audibility. Nothing implements it, and the engine gives no
  vertical term at all: `AISense_Hearing.cpp:144` uses `DistSquared` (3D) so height *does* attenuate
  — but only through the 3D distance against a flat `HearingRange`. At deck 3 the 3D distance
  already includes ~1260 cm of pure Z, which silently eats most of a 7273 range. **The GDD's stated
  mechanic is partially delivered by accident, by geometry.** That is worth knowing before anyone
  "fixes" it by making the test planar — making it planar would make the top deck *louder*, not
  quieter, and would contradict the GDD.

### E.4 The design lever is navmesh authoring, not code

`ANavLinkProxy` exists in this engine at
`Engine/Source/Runtime/AIModule/Classes/Navigation/NavLinkProxy.h` (verified on disk 2026-09-25).
It is a level actor that bridges two navmesh islands. Consequences:

- **Default (no nav-link on the ladder):** the decks are separate islands. He cannot path between
  them. He patrols Z0, stalks toward noises he can hear, and his `Stalk`/`Charge` targets may be
  unreachable — the §E.2 failure. **This is the stealth level, and it is the correct default.**
- **With a nav-link on the ladder:** he *can* path vertically, and the Tower silently becomes a
  chase level — badly, because his speeds (170/260/520) were never tuned for ladder movement, the
  link has no cost, and he would beeline for the ladder from 60 m away. Nothing in the code
  discourages that.

**Recommendation: the ladder carries NO permanent `ANavLinkProxy`.** For CHASE_2 only, spawn or
enable a link for the chase's duration and destroy/disable it after. The lever is
`bEnabled` on the proxy, drivable from the same `OnGameHourPassed` Blueprint that drives §D.2 —
so the whole Tower escalation is level-side, with the §C.4 `HearingRange`/`bChargeOnLoudNoise`
tunables the only C++ it needs.

**And the win condition closes the design:** the objective is «пролезть в окно сушильного цеха»
(`GDD.md:152`). You leave *through a window*, not by killing or outrunning him. That is the
GDD's own confirmation that the deck is the wall and the level is a stealth level.

---

## SECTION F — The dead surfaces

### F.1 Removal-or-wiring list

| # | Surface | Exact location | Verdict | Argument |
|---|---|---|---|---|
| **1** | `StalkHearingThreshold` | `GNThreat.h:45` (decl), zero reads | ✅ **WIRE** — §C.4 change 3 | The GDD's crouch/walk distinction is real design and it currently has no mechanism. Both default thresholds already sit correctly between the three gaits (§C.2). Restoration, not invention. |
| **2** | `ChargeHearingThreshold` | `GNThreat.h:58` (decl), zero reads | ✅ **WIRE** — §C.4 change 3, gated by `bChargeOnLoudNoise` | `GDD.md:40` *«почти самоубийство»* is not currently true. `CHASE_SPECS.md:156` already computed that a sprint (1.65) exceeds 0.75 and concluded "every sprint step is a Charge trigger" — correct arithmetic, and the behaviour is the opposite because the value was discarded at `GNThreat.cpp:164`. |
| **3** | `LastNoiseLoudness` | `GNThreat.h:168` (decl), `GNThreat.cpp:164` (write), zero reads | ✅ **WIRE** — becomes live via #1/#2 | Same line. Do not remove; it is the value the thresholds compare. |
| **4** | `CloseProximityDistance` | `GrandpaNightGameMode.h:89` | 🟡 **WIRE, do not remove** — §F.3 | The level spec tells designers to set it, so removing it makes the spec wrong. But see the counter-argument. |
| **5** | `NearProximityDistance` | `GrandpaNightGameMode.h:92` | 🟡 **WIRE, do not remove** — §F.3 | Same. |
| **6** | `MakeNoiseForAI` | `GNCharacter.h:187` (decl), `GNCharacter.cpp:351-354` (def), **zero callers** | 🟡 **KEEP, and give it one caller** | It is a `UFUNCTION(BlueprintCallable)`-adjacent private helper with no Blueprint path either. `EmitFootstepNoise` (`GNCharacter.cpp:327-349`) duplicates its single line. The right fix is not deletion: `GDD.md:42`'s breath-in-hiding rule and `GDD.md:40`'s puddles both need to emit a noise from an *arbitrary location* with an *arbitrary loudness* — which is exactly this function's signature. **It is the correct hook for M1/M2 and should be called from them, not deleted.** |
| **7** | `EGNProximity` enum | `GNGameTypes.h:29-34`, zero reads | 🟡 **KEEP, wire to #4/#5** | The tier enum exists for the same consumer as #4/#5. Wiring one without the other leaves half a system. |
| **8** | `EGNSceneId` enum | `GNGameTypes.h:20-26`, zero reads | 🟡 **WIRE** — it is the phase gate (§D) | M7. Without it, §D's curve has no input. The Tower spec §4.1 already proposes extending it; the C++ lane should extend and consume it in one change. |
| **9** | `HearingRange` literal | `GNThreat.cpp:24` | ✅ **PROMOTE to `UPROPERTY`** — §C.4 change 1 | Not dead — actively wrong. Delivers 22 m against a GDD-mandated 40 m, and is unreachable by a designer. Highest-value single change in this document. |
| **10** | Four state-duration literals | `GNThreat.cpp:379, 387, 392, 393, 402` | ✅ **PROMOTE to `UPROPERTY`** | §B.5's whole state-timing column is unapplyable without this. Five literals, mechanical, zero behaviour change at the current values. |
| **11** | `ThreatSpawnNavSnapRadius` | `GrandpaNightGameMode.h:85`, used `GrandpaNightGameMode.cpp:42` | 🟡 **PARTIAL — tighten** — §F.4 | |
| **12** | `RetreatNavSnapRadius` | `GNThreat.h:101`, used `GNThreat.cpp:285, 296` | 🟡 **PARTIAL — split** — §F.4 | |

### F.2 Priority order for the C++ lane

1. **`HearingRange` → `UPROPERTY`, 7273** (`GNThreat.cpp:24`). One line of value, one added
   property. Delivers the GDD's 40 m and 120 m — the game's headline perception numbers, live for
   the first time. Lowest risk, highest value in the whole document.
2. **Promote the five duration literals.** No behaviour change at current values; unblocks §B.5.
3. **Wire `Stimulus.Strength`** (§C.4 change 3), with `bChargeOnLoudNoise` as the kill switch.
4. **Port the retreat failure path into Stalk/Charge** (§E.2 item 6) — same defensive class as the
   two fixes already in the file, and it is a *new* bug the existing fixes imply.
5. **Split the two nav-snap knobs** (§F.4).
6. **Read the two proximity distances** (§F.3) + `EGNProximity`.
7. **Phase plumbing**: `EGNSceneId` + a per-phase override path (§D.0).
8. **Give `MakeNoiseForAI` a caller** — as part of M1 (rain/puddles) and M2 (breath), not before.
9. **Do not build:** `SightRange` / `SightFOVDegrees` (§B.3). Phase 4's peephole rule is a scripted
   proximity check; a real sight sense contradicts `GDD.md:24`.

### F.3 `CloseProximityDistance` / `NearProximityDistance` — the explicit ruling

**The question:** the level spec tells designers to set these per level
(`LEVELS_TOWER_HOMEDAWN_SPEC.md:747-748`, and `:702`'s "zero C++ changes" claim). They are inert.
So either they become readable, or the spec is wrong.

**Ruling: they must become readable. The spec is not wrong; it is describing a capability that
was never finished.**

The argument for wiring, over deleting:

- They are **already** `UPROPERTY(EditAnywhere)` (`GrandpaNightGameMode.h:88, 91`). Deleting them
  is a *behaviour-neutral* act that also deletes a designer intent that the level spec, written by
  another lane, has already built two per-level tables around (`LEVELS_TOWER_HOMEDAWN_SPEC.md`
  §2.7.2 and §3.7.2 give 900/2700 for the Tower and 1200/3600 for the Home, with reasoning).
- The values are **not arbitrary.** §2.7.2 of that spec makes a real argument: on a 5 m deck,
  `Close = 1200` means *you are always in Close*, so the tier stops carrying information. At
  900/2700, `Close` means "on this deck or the one below". That is a correct observation about a
  3-tier distance model on a vertical level, and it is the same class of insight as §B.4's
  vertical-lethal argument.
- `EGNProximity` (`GNGameTypes.h:29-34`) already defines the three tiers with exactly the right
  display semantics: *Far — barely audible / Near — wet breathing, stick taps / Close — panic*
  (`GDD.md:128` gives the same ordering: «Дед всегда сначат звук, потом силуэт, потом лицо»).
  **The data model is finished. Only the reader is missing.**
- `GDD.md:39` makes listening a *core verb* and says it is delivered by making his steps
  «громче/направленнее» with «точная локализация». Proximity tiers are the mechanism by which a
  player localises him without seeing him. Removing the knobs removes the only distance cue the
  audio mix has.

**The cost of wiring is small and the surface is named.** `[PROPOSED]`, on
`AGrandpaNightGameMode`:

```cpp
	UFUNCTION(BlueprintPure, Category = "Grandpa|Audio")
	EGNProximity GetProximityTier() const;      // reads both properties
```

and the read happens in the threat-state notification that already exists —
`GrandpaNightGameMode::NotifyThreatStateChanged` (`GrandpaNightGameMode.cpp:108-111`) — plus a
per-tick refresh, or more simply a `BlueprintPure` the audio Blueprint polls, which needs **no
C++ beyond the one function** and no change to any existing call site. That is a strictly smaller
change than the `HearingRange` promotion, for a system two other documents already depend on.

**Two things must be done at the same time, or the fix is half a fix:**

1. **Add `BlueprintReadOnly`** to both (`GrandpaNightGameMode.h:88, 91`). Without it there is no
   Blueprint read path, which is why they are invisible today.
2. **Correct the level spec's citations.** It points at `GrandpaNightGameMode.h:81` and `:84`; the
   true lines are **89** and **92** (§A.2). An agent applying that spec's §4.3 table will edit the
   wrong lines, or conclude the properties are missing. I have not edited that file — it is
   another lane's.

### F.4 The two PARTIAL knobs — split them

Both are the same defect: **one number doing two geometric jobs, with incompatible units.**

**`RetreatNavSnapRadius` (`GNThreat.h:101`)** — used twice in `FindRetreatDestination`:
- `GNThreat.cpp:285` — `FVector SnapExtent(RetreatNavSnapRadius, RetreatNavSnapRadius, RetreatNavSnapRadius)`
  passed to `ProjectPointToNavigation`. This is a **cube half-extent**, so 200 means a 400 cm box.
- `GNThreat.cpp:296` — `FVector::Dist(Projected.Location, Desired) <= RetreatNavSnapRadius`.
  This is a **maximum travel distance**, so 200 means 200 cm.

Same variable, 200 cm, two meanings that disagree by a factor of two. `[PROPOSED]` split into
`RetreatSnapExtent` (cm, half-box, default **200**) and `RetreatMaxTravel` (cm, default **200**).
No behaviour change at the current values — which is the point: the split is a correctness fix to
the *tuner's meaning*, and it happens to be free.

**`ThreatSpawnNavSnapRadius` (`GrandpaNightGameMode.h:85`)** — used once, at
`GrandpaNightGameMode.cpp:42`, as a cube half-extent. So on its own it is *internally* consistent.
The defect is that it is **unguarded**: `ProjectPointToNavigation` with `FVector(200,200,200)` can
legally return a point up to the **box diagonal, 346 cm**, away — and on a tower, 346 cm of Z is
most of a deck pitch, so a spawn request can land Grandpa on the floor above the one the designer
chose.

The retreat path already solves this, and the fix is to copy it: `GNThreat.cpp:296` exists
precisely to reject a projection that had to travel further than the snap radius *"landed on a
different island — usually the deck above"*. `GrandpaNightGameMode.cpp:39-46` has no such check.
`[PROPOSED]` add the same guard:

```cpp
	FVector SpawnLocation = ThreatSpawnLocation;
	if (UNavigationSystemV1* NavSys = UNavigationSystemV1::GetCurrent(GetWorld()))
	{
		FNavLocation Projected;
		if (NavSys->ProjectPointToNavigation(ThreatSpawnLocation, Projected,
		        FVector(ThreatSpawnNavSnapRadius))
			&& FVector::Dist(Projected.Location, ThreatSpawnLocation) <= ThreatSpawnNavSnapRadius)
		{
			SpawnLocation = Projected.Location;
		}
	}
```

i.e. **one added condition**, and the comment above the function
(`GrandpaNightGameMode.cpp:34-37`) becomes true on the Tower as well as in the flat case it was
written for.

---

## Appendix — file:line index of everything cited

**`E:\GNight\Source\GrandpaNight\GNThreat.h`** — `:41` WanderRadius · `:45` StalkHearingThreshold ·
`:51-52` "L_TowerNight wants ~120" · `:54` StalkAcceptanceRadius · `:58` ChargeHearingThreshold ·
`:62` AttackDistance · `:66` FlashlightLethalRange · `:74` FlashlightBeamDotThreshold ·
`:80-81` "the tower's deck pitch is 420 cm" · `:83` FlashlightVerticalLethalRange ·
`:87` FlashlightScareTime · `:91` RetreatDuration · `:95` RetreatDistance ·
`:101` RetreatNavSnapRadius · `:105` WanderSpeed · `:109` StalkSpeed · `:113` ChargeSpeed ·
`:148` OnPerceptionUpdated decl · `:168` LastNoiseLoudness

**`GNThreat.cpp`** — `:20` capsule · `:22-29` hearing-only senses · `:24` `HearingRange = 4000` ·
`:25` `SetMaxAge(4.0f)` · `:28` "Sight config intentionally absent" · `:33` ctor speed ·
`:34-35` no ledges / no jump · `:54-57` `IsAlreadyBound` guard · `:113` `StateTimer = 0` ·
`:116-144` `SetState` switch · `:127` Charge speed · `:141` Retreat speed ·
`:154-176` `OnPerceptionUpdated` · **`:164` `LastNoiseLoudness = 1.0f`** ·
`:167-170` Wander→Stalk on any stimulus · `:171-174` Retreat→Stalk · `:178-189` OnPlayerFlashlight ·
`:222-232` Wander (self-healing) · `:238` Stalk move · `:244` Charge move · `:252-268` Retreat ·
`:272-304` `FindRetreatDestination` · `:283` the `{1.0, 0.5, 0.25}` ladder · `:285` cube extent ·
`:296` travel guard · `:306-419` `TransitionCheck` · `:316` 3D distance · `:317` `VerticalDelta` ·
`:330` 3D beam normal (BUG-T1 fix) · `:331-332` beam test · `:341-342` lethal test ·
`:350-355` scare→Retreat · `:359` exposure decay · `:368-373` proximity kill ·
`:379` 16.0 s · `:387` 14.0 s · `:392-393` 2.0 s / 3.0 s · `:402` 12.0 s

**`GrandpaNightGameMode.h`** — `:33` RealSecondsPerGameHour · `:65` `OnGameHourPassed` ·
`:72` "set per-phase in level" · `:73` ThreatClass · `:77` ThreatSpawnLocation ·
`:85` ThreatSpawnNavSnapRadius · `:88-89` CloseProximityDistance · `:91-92` NearProximityDistance

**`GrandpaNightGameMode.cpp`** — `:23` single `SpawnThreat()` · `:26-55` `SpawnThreat` ·
`:34-46` spawn projection (no travel guard) · `:42` the projection call · `:57-74` `Tick` /
clock · `:66-73` unconditional clock, wins at hour 6 · `:76-84` `CheckHourBoundary` ·
`:108-111` `NotifyThreatStateChanged` · `:113-130` `FinishNight`

**`Character\GNCharacter.h`** — `:137-138` FlashlightIntensity · `:141-142` FlashlightRange ·
`:146-147` WalkSpeed · `:157-158` SprintSpeed · `:161-162` SprintStaminaPool ·
`:166-167` SprintStaminaRecovery · **`:169-172` SprintNoiseLoudnessMultiplier = 3.0** ·
`:187` `MakeNoiseForAI` decl · `:214` `Stamina` · `:221-222` FootstepIntervalDistance ·
`:224-225` FootstepNoiseLoudness · `:228-229` CrouchedNoiseMultiplier

**`Character\GNCharacter.cpp`** — `:37-39` spot attenuation / cone · `:47-48` walk + crouch speeds ·
`:49-50` no ledges / no jump · `:113-169` `Tick` · `:118` `Velocity().Size() > 40.0f` ·
`:137-142` the sprint gate · `:146-148` "one stamina unit is one second" · `:156-158` recovery +
speed write · `:327-349` `EmitFootstepNoise` · `:336-342` the KNOWN GAP comment already
documenting this document's subject · `:343-348` loudness × 3.0 and `ReportNoiseEvent` ·
`:351-354` `MakeNoiseForAI` definition

**`GNGameTypes.h`** — `:9-16` `EGNThreatState` · `:20-26` `EGNSceneId` (dead) ·
`:29-34` `EGNProximity` (dead)

**Engine (read-only, cited for §0 and §E.4)**
`AIModule/Private/Perception/AISense_Hearing.cpp:143-150, 152, 165` ·
`AIModule/Classes/Perception/AISense_Hearing.h:100, 102, 106` ·
`AIModule/Classes/Perception/AIPerceptionTypes.h:149, 172` ·
`AIModule/Classes/Navigation/NavLinkProxy.h` (class exists) ·
`Engine/Private/Components/CharacterMovementComponent.cpp:3587-3593` (`GetMaxSpeed` returns
`MaxWalkSpeedCrouched` when crouching — so the per-frame `MaxWalkSpeed = WalkSpeed` write at
`GNCharacter.cpp:158` does **not** break crouch speed. Verified, not assumed.)

**Cross-doc** — `GDD.md:24` blind · `:27` Phase 1 · `:28` Phase 2 · `:39` listening · `:40`
40 m / 120 m / rain masks footsteps / puddles · `:41` 9 m rule + battery · `:42` 3 m breath ·
`:43` Phase 1 "любое время" / Phase 2 "8 минут" · `:128` sound→silhouette→face · `:152` Phase 3
"ходит ВНИЗУ", 420 deck logic, creaking metal, window objective · `:156` Phase 4 peephole-sees-light ·
`:166-167` CHASE_1/CHASE_2 ·
`CHASE_SPECS.md:156` "1.65 > 0.75" · `:168`/`:410` item 5 now VERIFIED per §0 ·
`:239-242` "distance cannot break it" · `:323` AttackDistance for a chase ·
`LEVELS_TOWER_HOMEDAWN_SPEC.md:702` (line refs stale, see §A.2) · `:747-748` per-level table ·
`CLAIMS_LEDGER.md` — see §I of the return report; it did not bear on this document.

---

*End of `AI_TUNING.md`. No file outside `Research\` was modified. The four AI bug fixes (BUG-T1/T2/T3
and the `IsAlreadyBound` guard) remain **unverified in PIE** — nothing in this document observes
them, and this document does not claim otherwise.*





