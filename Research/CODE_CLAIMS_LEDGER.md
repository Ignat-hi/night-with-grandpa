# CODE_CLAIMS_LEDGER.md

> **Lane:** CODE-VERIFICATION. **Owner:** this file only.
> **Status:** complete for the enumerated claim set; §6 lists what is still open.
> **Authority:** `Source/` is the ground truth. Where a Research document and
> `Source/` disagree, `Source/` wins and the document is wrong.
>
> **Companion:** `CLAIMS_LEDGER.md` (external claims). `FOR_RESEARCHER.md` verifies
> **external** claims only and has no code lane, which is why this file exists.

---

## 0. Scope, snapshot, and method

### 0.1 The snapshot this ledger describes

`Source/` was **being edited by another lane while this verification ran.** Every
`file:line` below is valid for this exact snapshot:

| File | Bytes | LastWriteTime |
|---|---|---|
| `GNGameTypes.h` | 1 178 | 25.09.2026 22:04 |
| `GNGameUserSettings.h` | 14 274 | 25.09.2026 21:54 |
| `GNGameUserSettings.cpp` | 27 460 | 25.09.2026 22:55 |
| `GNSubtitleWidget.h` | 7 914 | **26.09.2026 00:57** |
| `GNSubtitleWidget.cpp` | 4 767 | **26.09.2026 00:57** |
| `GNThreat.h` | 9 600 | **26.09.2026 01:04** |
| `GNThreat.cpp` | 17 681 | **26.09.2026 01:06** |
| `GNVoiceSubsystem.h` | 5 135 | 13.09.2026 18:10 |
| `GNVoiceSubsystem.cpp` | 12 254 | 13.09.2026 18:13 |
| `GrandpaNightGameMode.h` | 5 045 | **26.09.2026 01:06** |
| `GrandpaNightGameMode.cpp` | 4 243 | **26.09.2026 01:07** |
| `Character/GNCharacter.h` | 11 534 | **26.09.2026 01:04** |
| `Character/GNCharacter.cpp` | 17 619 | **26.09.2026 01:05** |

The five bolded 26.09 files are the ones a C++ lane changed **during** the last
research wave. **That single fact explains most of the STALE verdicts below:**
`GNThreat.h`, `GNThreat.cpp`, `GrandpaNightGameMode.h/.cpp` and `GNCharacter.h/.cpp`
all gained code after the documents that cite them were written. The documents are
not sloppy; they are one edit behind.

### 0.2 Method

- Every `file:line` was **opened**, not inferred. Line numbers come from reading
  the file, not from grepping a pattern and counting.
- For "no caller" / "dead" claims: recursive symbol search over all 13 `.h`/`.cpp`
  in `Source/`, then a **manual classification of each hit** into
  declaration / UPROPERTY / comment / real use. A naive count is worthless here —
  see §6.2 for the trap that produced a wrong count in this very lane's first pass.
- **`UPROPERTY(EditAnywhere)` is not Blueprint-readable.** Only
  `BlueprintReadOnly` / `BlueprintReadWrite` put a property on the Blueprint graph.
  A property can be *set in the details panel* and still be unreachable from a
  Blueprint. This distinction decided four of the claims below.
- Engine-side oracles were read in the installed engine at
  `C:\Users\Ignat\UE5.8\UE_5.8` (UE 5.8.3), not recalled.
- `Source/`, `Config/`, `Content/`, `Audio/` and the `.uproject` were **read only.**
  No file outside this ledger and the `FOR_RESEARCHER.md` append was written.

### 0.3 Verdict vocabulary

| Verdict | Meaning |
|---|---|
| **TRUE** | Claim is correct as written, for this snapshot. |
| **FALSE** | Claim is wrong. The correct statement is given. |
| **PARTIAL** | Core assertion right, a detail (line, count, unit, mechanism) wrong. |
| **STALE** | Was true when written; the code has since moved or changed. Not the writer's error. Actionable now. |

---

## 1. THE LEDGER

`GNThreat.h` / `GNCharacter.h` line numbers are the **declaration line** (the line
bearing the variable), which is the convention `AI_TUNING.md` A.1/A.2 uses.

### 1.1 `AGNThreat` tunables — `AI_TUNING.md` §A.1

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 1 | `WanderRadius` = 1800.0f | AI_TUNING A1.1 | `GNThreat.h:41` | `GNThreat.h:41` | **TRUE** | — |
| 2 | `WanderRadius` read at `GNThreat.cpp:229,230` | AI_TUNING A1.1 | `:229,230` | **`:310,311`** | **STALE** | Read at `GNThreat.cpp:310,311` (X/Y of `SpawnAnchor + FVector(...)`, Z forced 0). Planar-disc claim still TRUE. |
| 3 | `StalkHearingThreshold` = 0.3f | AI_TUNING A1.2 | `GNThreat.h:45` | **`GNThreat.h:50`** | **STALE** | Line is 50. Value 0.3f correct. |
| 4 | `StalkHearingThreshold` is **DEAD** — "sole search hit is the declaration" | AI_TUNING A1.2, A.0 | nowhere | **`GNThreat.cpp:222`** | **FALSE** | **WIRED.** `const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;` Read on every successful stimulus. |
| 5 | `StalkAcceptanceRadius` = 440.0f | AI_TUNING A1.3 | `GNThreat.h:54` | **`GNThreat.h:59`** | **STALE** | Line is 59. |
| 6 | `StalkAcceptanceRadius` read at `GNThreat.cpp:238` | AI_TUNING A1.3 | `:238` | **`:324`** | **STALE** | Read at `GNThreat.cpp:324` as the `MoveToLocation` acceptance radius. |
| 7 | `ChargeHearingThreshold` = 0.75f | AI_TUNING A1.4 | `GNThreat.h:58` | **`GNThreat.h:66`** | **STALE** | Line is 66. |
| 8 | `ChargeHearingThreshold` is **DEAD** | AI_TUNING A1.4, A.0 | nowhere | **`GNThreat.cpp:221, 504`** | **FALSE** | **WIRED**, twice: the Stalk→Charge promotion gate (`:221`) and the time-based commit gate (`:504`). |
| 9 | `AttackDistance` = 220.0f | AI_TUNING A1.5 | `GNThreat.h:62` | **`GNThreat.h:101`** | **STALE** | Line is 101. |
| 10 | `AttackDistance` read at `GNThreat.cpp:244, 368` | AI_TUNING A1.5 | `:244,368` | **`:336, 469`** | **STALE** | Read at `:336` (Charge acceptance radius) and `:469` (proximity kill). The "two jobs, not decoupled" claim is **TRUE**. |
| 11 | `FlashlightLethalRange` = 900.0f | AI_TUNING A1.6 | `GNThreat.h:66` | **`GNThreat.h:105`** | **STALE** | Line is 105. |
| 12 | `FlashlightLethalRange` read at `GNThreat.cpp:341` | AI_TUNING A1.6 | `:341` | **`:433`** | **STALE** | Read at `:433`. |
| 13 | `FlashlightBeamDotThreshold` = 0.925f | AI_TUNING A1.7 | `GNThreat.h:74` | **`GNThreat.h:113`** | **STALE** | Line is 113. **Value 0.925f is correct and is the shipped value.** |
| 14 | `FlashlightBeamDotThreshold` read at `GNThreat.cpp:331` | AI_TUNING A1.7 | `:331` | **`:423`** | **STALE** | Read at `:423`. |
| 15 | `acos(0.925) = 22.33°`, header's "~22 deg" correct | AI_TUNING A1.7 | — | — | **TRUE** | Recomputed: 22.33°. Header comment at `GNThreat.h:109` is right. |
| 16 | `FlashlightVerticalLethalRange` = 900.0f | AI_TUNING A1.8 | `GNThreat.h:83` | **`GNThreat.h:122`** | **STALE** | Line is 122. |
| 17 | `FlashlightVerticalLethalRange` read at `GNThreat.cpp:342` | AI_TUNING A1.8 | `:342` | **`:434`** | **STALE** | Read at `:434`. |
| 18 | At 900 the vertical gate "can never reject" | AI_TUNING A1.8 | — | — | **TRUE** | `DistToPlayer <= 900` implies `\|ΔZ\| <= 900`. Bit-identical to pre-fix behaviour at defaults. The `⚠ default is non-binding` warning is **correct and important**. |
| 19 | `FlashlightScareTime` = 1.2f | AI_TUNING A1.9 | `GNThreat.h:87` | **`GNThreat.h:126`** | **STALE** | Line is 126. |
| 20 | `FlashlightScareTime` read at `GNThreat.cpp:350`; decays 1:1 at `:359` | AI_TUNING A1.9 | `:350, :359` | **`:442` / `:451`** | **STALE** | Read at `:442`; decay at `:451` is `FMath::Max(0.0f, t - DeltaSeconds)` = 1:1. Claim TRUE, lines moved. |
| 21 | `RetreatDuration` = 8.0f | AI_TUNING A1.10 | `GNThreat.h:91` | **`GNThreat.h:130`** | **STALE** | Line is 130. |
| 22 | `RetreatDuration` read at `GNThreat.cpp:171, 410` | AI_TUNING A1.10 | `:171,410` | **`:237, 520`** | **STALE** | `:237` = re-stalk half-life `RetreatDuration * 0.5f`; `:520` = the timeout. "Also defines the re-stalk half-life" is **TRUE**. |
| 23 | `RetreatDistance` = 2400.0f | AI_TUNING A1.11 | `GNThreat.h:95` | **`GNThreat.h:134`** | **STALE** | Line is 134. |
| 24 | `RetreatDistance` read at `GNThreat.cpp:289`; ladder at `:283` is `{1.0, 0.5, 0.25}` so realised distance may be 2400/1200/600 | AI_TUNING A1.11 | `:289, :283` | **`:381` / `:375`** | **STALE** | Read at `:381`; `AttemptScales[] = {1.0f, 0.5f, 0.25f}` at `:375`. The **three-rung analysis is TRUE and still correct** — this is the single most useful note in the table. |
| 25 | `RetreatNavSnapRadius` = 200.0f | AI_TUNING A1.12 | `GNThreat.h:101` | **`GNThreat.h:140`** | **STALE** | Line is 140. |
| 26 | `RetreatNavSnapRadius` is **PARTIAL**: cube half-extent at one site, max-travel at another | AI_TUNING A1.12 | `:285` = half-extent, `:296` = travel | **`:377` = half-extent, `:388` = travel** | **STALE** (verdict TRUE) | `FVector SnapExtent(r,r,r)` at `:377`; `FVector::Dist(Projected.Location, Desired) <= r` at `:388`. **Two meanings on one knob is real.** `FVector(200,200,200)` half-extent ⇒ 346 cm diagonal. |
| 27 | `WanderSpeed` = 170.0f | AI_TUNING A1.13 | `GNThreat.h:105` | **`GNThreat.h:144`** | **STALE** | Line is 144. |
| 28 | `WanderSpeed` read at `GNThreat.cpp:33, 119` | AI_TUNING A1.13 | `:33,119` | **`:37, 139`** | **STALE** | Read at both. |
| 29 | `StalkSpeed` = 260.0f | AI_TUNING A1.14 | `GNThreat.h:109` | **`GNThreat.h:148`** | **STALE** | Line is 148. |
| 30 | `StalkSpeed` read at `GNThreat.cpp:123, 141`; also reused as Retreat speed | AI_TUNING A1.14 | `:123,141` | **`:143, 180`** | **STALE** | Read at `:143` (Stalk) and `:180` (Retreat). Reuse claim **TRUE**. |
| 31 | `ChargeSpeed` = 520.0f | AI_TUNING A1.15 | `GNThreat.h:113` | **`GNThreat.h:152`** | **STALE** | Line is 152. |
| 32 | `ChargeSpeed` read at `GNThreat.cpp:127` | AI_TUNING A1.15 | `:127` | **`:147`** | **STALE** | Read at `:147`. |
| 33 | `AGNThreat` has **15** `EditAnywhere` properties | AI_TUNING A.0 | 15 | **17** | **STALE** | 17. The two additions are `bChargeOnLoudNoise` (`GNThreat.h:75`) and `HearingRange` (`GNThreat.h:97`) — i.e. **exactly the two promotions AI_TUNING asked for.** |

### 1.2 `AGrandpaNightGameMode` tunables — `AI_TUNING.md` §A.2

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 34 | `RealSecondsPerGameHour` = 60.0f | AI_TUNING A2.1 | `GameMode.h:33` | `GameMode.h:33` | **TRUE** | — |
| 35 | "The only `BlueprintReadOnly` in this class" | AI_TUNING A2.1 | — | 4 exist | **FALSE** | `GameMode.h:32, 88, 91` are `BlueprintReadOnly` (3), and `GetProximityTier`/`GetCurrentProximityTier` are `BlueprintPure`. Was true before the proximity wire landed. |
| 36 | `RealSecondsPerGameHour` read at `GameMode.cpp:67` | AI_TUNING A2.1 | `:67` | `:67` | **TRUE** | — |
| 37 | `ThreatClass` read at `GameMode.cpp:28, 50` | AI_TUNING A2.2 | `:28,50` | `:28, 50` | **TRUE** | — |
| 38 | `ThreatSpawnLocation` read at `GameMode.cpp:38, 42` | AI_TUNING A2.3 | `:38,42` | `:38, 42` | **TRUE** | — |
| 39 | `ThreatSpawnNavSnapRadius` = 200.0f, read at `GameMode.cpp:42`, **PARTIAL** — no travel check, so a projection may travel the 346 cm diagonal | AI_TUNING A2.4 | `GameMode.h:85`, `.cpp:42` | `GameMode.h:85`, `.cpp:42` | **TRUE** | Verified `GameMode.cpp:39-46`: `ProjectPointToNavigation` with `FVector(200,200,200)` and **no distance check**, unlike `GNThreat.cpp:388`. The floor-hop risk is **real**. |
| 40 | `CloseProximityDistance` = 1200.0f | AI_TUNING A2.5 | `GameMode.h:89` | `GameMode.h:89` | **TRUE** | — |
| 41 | `CloseProximityDistance` is **DEAD** — "no `BlueprintReadOnly`, zero C++ reads" | AI_TUNING A2.5, A.0 | nowhere | **`GameMode.cpp:133`; header IS `BlueprintReadOnly` (`:88`)** | **FALSE** | **WIRED twice over.** Read at `GameMode.cpp:133`; and `UPROPERTY(EditAnywhere, BlueprintReadOnly, …)` at `GameMode.h:88`. Both halves of the claim are now false. |
| 42 | `NearProximityDistance` = 3600.0f | AI_TUNING A2.6 | `GameMode.h:92` | `GameMode.h:92` | **TRUE** | — |
| 43 | `NearProximityDistance` is **DEAD** | AI_TUNING A2.6, A.0 | nowhere | **`GameMode.cpp:137`; `BlueprintReadOnly` at `:91`** | **FALSE** | **WIRED twice over.** Read at `GameMode.cpp:137`. |
| 44 | "Neither is `BlueprintReadOnly`, so there is no Blueprint read path either" | AI_TUNING A.0 method note | — | both are | **FALSE** | This is the specific sentence the orchestrator asked to be checked. **It is wrong twice:** the specifier is now present, *and* a C++ reader exists. `GameMode.h:94-101` documents the fix in-place. |
| 45 | `AGrandpaNightGameMode` has **6** `EditAnywhere` | AI_TUNING A.0 | 6 | **6** | **TRUE** | Confirmed. ⚠ A naive `Select-String 'UPROPERTY\(EditAnywhere'` returns **7** because `GameMode.h:95` contains that string *inside a comment*. See §6.2. |
| 46 | `LEVELS_TOWER_HOMEDAWN_SPEC.md` cites the proximity distances as `GameMode.h:81/84`; true lines are 89/92 | AI_TUNING A.2 stale-citation note | 81/84 | **89/92** | **TRUE** | Confirmed. `:702` also cites `:81` for `ThreatSpawnNavSnapRadius`, true line **85**. All three off by 8. `:33/:73/:77` in that same table are still correct. |
| 47 | `EGNSceneId::TowerNight` / `HomeDawn` landed at `GNGameTypes.h:24-25` | task brief / LEVELS §4.1 | `:24-25` | `:24, :25` | **TRUE** | Confirmed exactly. |

### 1.3 The loudness wire — the single most load-bearing subsystem

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 48 | **The loudness axis is severed** — `OnPerceptionUpdated` hard-codes `LastNoiseLoudness = 1.0` | `GNCharacter.cpp:461-467` (**in-source**), relayed widely | severed | **WIRED** | **FALSE** | `GNThreat.cpp:211` is `LastNoiseLoudness = Stimulus.Strength;`. The comment at `GNCharacter.cpp:461-467` is **stale in the source tree itself** and is the single most dangerous item in this ledger — see §2.1. |
| 49 | `LastNoiseLoudness` is **write-only** | prior-agent list | write-only | read 4× | **FALSE** | Read at `GNThreat.cpp:221, 222, 238, 504`. |
| 50 | `StalkHearingThreshold` / `ChargeHearingThreshold` are "declared and read by nobody" | `GNThreat.h:47` (older text), AI_TUNING A1.2/A1.4 | dead | both read | **FALSE** | See rows 4 and 8. The current `GNThreat.h:43-48` / `:61-66` comments correctly say **LIVE**. |
| 51 | `bChargeOnLoudNoise` is a proposed kill switch | `GNThreat.h:73` `[PROPOSED]` | proposed | **SHIPPED + read** | **STALE** | `UPROPERTY(EditAnywhere)` at `GNThreat.h:75`, read at `GNThreat.cpp:220` and `:504`. The `[PROPOSED]` tag in the comment is out of date. |
| 52 | `HearingRange` is "a hard-coded literal (`GNThreat.cpp:24`) that nobody could change" | AI_TUNING :273, :412, :484, A.3 H1 | `GNThreat.cpp:24`, hard-coded | **`GNThreat.h:97` UPROPERTY, read at `GNThreat.cpp:28, 68`** | **FALSE / STALE** | Promoted. `float HearingRange = 4000.0f;` at `GNThreat.h:97`; consumed twice. The line is **28**, not 24. |
| 53 | `HearingRange` re-applied in `BeginPlay` is required, because a BP override is written after the C++ constructor | `GNThreat.cpp:55-67` | — | `:68-69` | **TRUE** | Correct and important. `ConfigureSense` is re-issued because `HearingRangeSq` is cached in the per-listener digest. Without it the promoted value would be stored and never consulted. |
| 54 | `LastKnownNoiseLocation` zero-test made world origin a safe spot; replaced by `bHasNoiseLocation` | `GNThreat.h:210-215` | — | `:215`, used `:213, 259, 322, 484, 496` | **TRUE** | Implemented and consumed. `L_ParkNight`'s world origin is the gazebo, so this was a live silent-hole. |
| 55 | `MakeNoiseForAI` has **no caller** | prior-agent list | no caller | **`GNCharacter.cpp:299`** | **FALSE** | Called from `Landed()` with `LandingNoiseLoudness`. Definition at `:476`. See §2.3. |
| 56 | `MakeNoiseForAI` / `EmitFootstepNoise` set a non-zero `MaxRange`? | orchestrator question | — | **No — neither passes `MaxRange`** | **TRUE (negative)** | Both call `UAISense_Hearing::ReportNoiseEvent(World, Location, Loudness, this)` — 4 args. Signature default is `MaxRange = 0.f` (`AISense_Hearing.h:106`). Per `AISense_Hearing.h:102`, "Values <= 0 mean no limit". **No second ceiling exists.** Decisive for §4.1. |
| 57 | `TriggerDeath()` has **no caller** | prior-agent list | no caller | **`GNCharacter.cpp:291`, `GNThreat.cpp:173`** | **FALSE** | Two call sites plus a `BlueprintCallable` surface. See §2.2. |
| 58 | `SetState(Attack)` is "the single funnel both kill routes pass through" | `GNThreat.cpp:155-158` | — | `:439` (beam), `:472` (proximity) | **PARTIAL** | The funnel claim is **TRUE**. The inline line refs **`:347` and `:371` are both wrong** — stale, pre-fix. Also `GameMode.cpp:101` cited at `:166` is wrong; the `bNotifiedDeath` guard is at **`GameMode.cpp:106`**. |
| 59 | `TriggerDeath()` "calls `GM->NotifyPlayerDied()` itself (`:374`)" | `GNThreat.cpp:164` | `:374` | **`GNCharacter.cpp:518`** | **FALSE** | Stale ref. Actual call at `GNCharacter.cpp:518`. |
| 60 | `Tick()` emits footstep noise from a corpse, stopped by `bDead` — cited `(:118)` | `GNCharacter.cpp:494` | `:118` | **`:177`** | **PARTIAL** | The mechanism is **TRUE** (`if (!bDead && GetVelocity().Size() > 40.0f)` at `:177`). The inline ref `:118` is stale. |
| 61 | `TriggerDeath()` is idempotent, `OnDeath()` fires exactly once | `GNCharacter.cpp:483-497` | — | `:488-491` guard, `:522` fire | **TRUE** | Correct. The `bDead` early-return at `:488` precedes everything. |
| 62 | Death uses `ForceFlashlightOff()` not `SetFlashlight(false)` because the latter early-returns on `bDead` | `GNCharacter.h:206-212`, `GNCharacter.cpp:504-512` | — | `:508-512` | **TRUE** | Correct, and it is a real fix: `SetFlashlight` returns early on `bDead` at `:334`. |
| 63 | `GNThreat` capsule is r44 / h96 | AI_TUNING A.3 H8 | `GNThreat.cpp:20` | **`GNThreat.cpp:20`** | **TRUE** | `InitCapsuleSize(44.0f, 96.0f)`. The "CapsuleHalfHeight is 164" claim is **FALSE** — it is **96**. |
| 64 | `bCanWalkOffLedges=false` / `JumpZVelocity=0` for Grandpa | AI_TUNING A.3 H9 | `GNThreat.cpp:34-35` | **`:38-39`** | **STALE** | Values TRUE, lines are 38-39. |
| 65 | Player crouch speed 110.0f hard-coded | AI_TUNING A.3 H10 | `GNCharacter.cpp:48` | **`GNCharacter.cpp:48`** | **TRUE** | — |
| 66 | Player spot cone: atten 2800, inner 7.0°, outer 13.5° | AI_TUNING A.3 H11 | `GNCharacter.cpp:37-39` | **`GNCharacter.cpp:37-39`** | **TRUE** | And `:39` outer cone 13.5° is the number `AI_TUNING` A1.7 correctly measures 0.925 against. |
| 67 | Footstep gate `Velocity().Size() > 40.0f`; sub-40 cm/s is silent in any gait | AI_TUNING A.3 H12 | `GNCharacter.cpp:118` | **`GNCharacter.cpp:177`** | **STALE** | Line is 177. The **hidden safe-movement band is real** and still undocumented in `GDD.md`. |
| 68 | Senses: hearing only, sight config absent | AI_TUNING A.3 H13, GAMEPLAY_LOOP :252 | `GNThreat.cpp:22-29`, `:29` | **`:22-33`, dominant at `:33`** | **PARTIAL** | Configuration is exactly as described; the range is 22-33, not 22-29. `SetDominantSense` at `:33`. |
| 69 | `SetMaxAge(4.0f)` is a hard literal (A.3 H2) | AI_TUNING A.3 H2 | `GNThreat.cpp:25` | **`:29`** | **STALE** | Line is 29. Still a literal, no UPROPERTY. |
| 70 | Wander forget 16.0s / Stalk cold 14.0s / commit 2.0s / silence 3.0s / charge 12.0s | AI_TUNING A.3 H3-H7 | `:379/:387/:392/:393/:402` | **`:480/:489/:494/:495/:512`** | **STALE** | All five values **TRUE**, all five lines moved. Still hard-coded with no UPROPERTY. |
| 71 | `GNThreat.cpp:22-29` has the `IsAlreadyBound` guard | AGENTS.md §3.1 (`GNThreat.cpp:51-57`) | `:51-57` | **`:74-77`** | **STALE** | The guard exists and is correct; it now lives at `GNThreat.cpp:74-77`. AGENTS.md's own pointer is one edit behind. |

### 1.4 Subtitles and voice

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 72 | `UGNSubtitleWidget` is **BROKEN — class does not exist**; "exactly 1 hit in the whole module: the forward declaration" | **ARCHITECTURE.md:315** | does not exist | **EXISTS** | **FALSE** | `UCLASS(Abstract, Blueprintable) class GRANDPANIGHT_API UGNSubtitleWidget : public UUserWidget` at `GNSubtitleWidget.h:99`, full implementation in `GNSubtitleWidget.cpp` (133 lines). Created 26.09 00:57. See §2.4. |
| 73 | `UGNSubtitleWidget` is "a forward declaration only (`GNVoiceSubsystem.h:14`) - the class does not exist" — **BLOCKING** | **CUTSCENE_SPECS.md:174** | does not exist | **EXISTS** | **FALSE** | Citation `GNVoiceSubsystem.h:14` is still literally true (`class UGNSubtitleWidget;`), but the conclusion is stale. See §2.4. |
| 74 | same claim, still **BLOCKING** | **SEQUENCER_BUILD_SPEC.md:441** | does not exist | **EXISTS** | **FALSE** | As above. Two specs gate work on a resolved blocker. |
| 75 | `EnsureSubtitleWidget()` is an **empty stub** | GAMEPLAY_LOOP :734, ARCHITECTURE :314, BUILD_ORDER :333, UI_SPEC :543, CUTSCENE :174, SEQ :441 | empty | **empty** | **TRUE** | `GNVoiceSubsystem.cpp:364-369`: body is 3 comment lines, zero statements. Declaration `GNVoiceSubsystem.h:135`. |
| 76 | `EnsureSubtitleWidget()` has **no caller** | ARCHITECTURE :314, GAMEPLAY_LOOP :734 | no caller | **no caller** | **TRUE** | Full-tree search: 2 hits total = the declaration and the definition. `TickVoice` (`:371-391`) never calls it. |
| 77 | It should be **deleted**, not filled in | GAMEPLAY_LOOP :875-876, BUILD_ORDER :345, UI_SPEC :543, SEQ :737 | delete | delete | **TRUE** | **No fork.** Every lane that opines says DELETE. ARCHITECTURE's table label is the outlier wording — see row 78. |
| 78 | ARCHITECTURE labels it "**BROKEN** twice over" | ARCHITECTURE :314 | broken | **inert, not broken** | **PARTIAL** | The two factual sub-claims (comment-only body, no caller) are **TRUE**. "BROKEN" overstates: a comment-only function is inert by design and cannot misbehave. It is also **not amended** — `:314` still reads BROKEN while `:175` reads "dead". The *actionable* recommendation (delete) matches all other lanes. |
| 79 | `LoadVoiceManifest()` "has no caller" | prior-agent list | no caller | **`GNVoiceSubsystem.cpp:254`** | **FALSE** | Called from `PlayVoiceLine()`. Definition at `:173`. See §2.5. |
| 80 | "Called once on world begin play (from the GameMode)" | `GNVoiceSubsystem.h:96` (**in-source**) | GameMode calls it | **GameMode never calls it** | **FALSE** | `GameMode.cpp:18-24` `BeginPlay` does `PlayerCharacter = Cast<…>` and `SpawnThreat()` only. The manifest loads **lazily on first `PlayVoiceLine()`** at `:254`. The comment lies; the code is fine. See §2.5. |
| 81 | `IsPlaying()` is literally `ActiveAudio != nullptr` | `GNSubtitleWidget.cpp:63-64` | `GNVoiceSubsystem.h:107` | **`:107`** | **TRUE** | Confirmed. |
| 82 | Audio component only created when the PC **has a pawn**, `:302-313` | `GNSubtitleWidget.cpp:66` | `:302-313` | **`:302-313`** | **TRUE** | Confirmed exactly. The reasoning that follows (widget must not key off `IsPlaying()`) is sound. |
| 83 | `GetSubtitleFade()` at `GNVoiceSubsystem.cpp:349-362` | `GNSubtitleWidget.h:84` | `:349-362` | **`:349-362`** | **TRUE** | Confirmed exactly, including "fades against `ActiveLang`'s own duration" (`:356`). |
| 84 | `SetLanguage()` restart block at `GNVoiceSubsystem.cpp:163-170` | `GNSubtitleWidget.h:86` | `:163-170` | **`:165-170`** | **TRUE** | The cited range is the comment block start; the restart is `:165-170`. Close enough to be non-misleading. |
| 85 | `FFileHelper::LoadFileToArray` + `ProjectDir()/Audio/Voice` at `GNVoiceSubsystem.cpp:277-287` | `GNSubtitleWidget.h:25` | `:277-287` | **`LoadFileToArray` is at `:238`; the path build is at `:277-278`** | **PARTIAL** | One citation conflates two sites 39 lines apart. The *packaging conclusion* (nothing stages the folder, so packaged builds are silent) is unaffected and remains valid. |
| 86 | `EGNProximity` is at `GNGameTypes.h:29-35` | `GNSubtitleWidget.h:42` | `:29-35` | **`:29-35`** | **TRUE** | Confirmed. |
| 87 | Widget must never surface `EGNProximity`; no include, no member | `GNSubtitleWidget.h:40-49` | — | confirmed | **TRUE** | `GNSubtitleWidget.h` does not include `GNGameTypes.h` and holds no `EGNProximity` member. The constraint is structurally enforced, not just documented. Good design. |
| 88 | "Packaged builds are silent" — WAVs are loose files, never staged | `GNSubtitleWidget.h:22-37` | — | consistent with `:277-278` | **TRUE** | Consistent with code. The proposed `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` fix is Config-lane work and remains outstanding. |

### 1.5 User settings, tiers, and cvars

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 89 | `AAMode` default must be fixed from `DLSSQuality` to `TSR` — "first action" of todo #1 | AGENTS.md §4.10 | needs fixing | **already `TSR`** | **STALE** | `GNGameUserSettings.h:293` `EGN_AAMode AAMode = EGN_AAMode::TSR;`, and `SetToDefaults` at `.cpp:562`. **Done — do not re-report as outstanding.** |
| 90 | `EAntiAliasingMethod` has no DLSS member: `{None=0,FXAA=1,TemporalAA=2,MSAA=3,TSR=4,SMAA=5}` | AGENTS.md §2.5, `GNGameUserSettings.cpp:26` | 6 entries, no DLSS | — | **TRUE** | Verified against installed `SceneUtils.h`. The AGENTS.md citation `SceneUtils.h:44` is the enum's home. TSR (4) is the only RT-free upscaler. |
| 91 | The old code wrote `r.AntiAliasingMethod 1` for TAA, "which is FXAA" | `GNGameUserSettings.cpp:287` | bug fixed | fixed | **TRUE** | `case EGN_AAMode::TAA: AAMethod = 2;` at `:292`. Real bug, real fix. |
| 92 | `EDynamicGlobalIlluminationMethod {None=0,Lumen=1,ScreenSpace=2,Plugin=3}`; value 3 means "use a GI plugin" and no GI plugin is installed | `GNGameUserSettings.cpp:23, 312-313` | — | consistent | **TRUE** | The PathTracing branch at `:333-343` correctly sets method **1** (Lumen) not 0, with a comment recording the old bug. Good. |
| 93 | `EReflectionMethod {None=0,Lumen=1,ScreenSpace=2}`; old code set 0 for ScreenSpace = None, disabling reflections | `GNGameUserSettings.cpp:24, 348-349` | bug fixed | fixed | **TRUE** | `case ScreenSpace: r.ReflectionMethod 2` at `:353`. Real bug, real fix. |
| 94 | `EShadowMapMethod {ShadowMaps=0,VirtualShadowMaps=1}` must match `r.Shadow.Virtual.Enable` | `GNGameUserSettings.cpp:25, 372` | — | consistent | **TRUE** | `:384/389` pair correctly. |
| 95 | **`EDLSSPreset` unsigned mapping K=11, M=13, L=12** — "going into `DefaultEngine.ini`" | orchestrator question | K/M/L = 11/13/12 | **`EDLSSPreset` does not exist in this install** | **FALSE (premise)** | **Zero occurrences** of `EDLSSPreset` anywhere in `Engine/Plugins` headers or sources. **No DLSS plugin directory and no Streamline plugin directory exist.** The project does not use `EDLSSPreset` at all — it uses `r.NGX.DLSSAA.Mode` with **signed inverted** values (`:231-236`). Writing K/M/L into `DefaultEngine.ini` would create a **fifth inert cvar**. See §4.2. |
| 96 | DLSS mode values are the SIGNED INVERTED convention (2/1/0/-1/-2), and the previous 1/2/3/4 mapping was wrong for every value except Quality | `GNGameUserSettings.cpp:196-203` | self-reported UNVERIFIED | internally consistent | **TRUE (as a self-report)** | The code is honest that it is UNVERIFIED and gates every write behind `IsDLSSAvailable()`, which returns false here. **Safe because unreachable.** |
| 97 | `ECVF_SetByGameSetting` = 0x03, `ECVF_SetBySystemSettingsIni` = 0x05 | orchestrator question | 0x03 / 0x05 | `0x03000000` / `0x05000000` | **TRUE** | `IConsoleManager.h:161, 165`. Low bytes match. Full values are the `0xNN000000` masked forms. |
| 98 | **Can the settings menu win against the shipped ini?** | orchestrator question | — | **It depends which writer** | **PARTIAL** | Engine orders these **weak→strong** (`IConsoleManager.h:152`). `SystemSettingsIni`(05) **> `GameSetting`(03) ⇒ a `DefaultEngine.ini` value BEATS a `SetByGameSetting` write.** But this project writes with `ECVF_SetByCode`(0x0E, `:224/239/244/271/406/411`) and `GEngine->Exec` → `ECVF_SetByConsole`(0x10, `ConsoleManager.cpp:3228`), **both stronger than 0x05** ⇒ **the project's own AA/RT writes DO win.** See §4.4. |
| 99 | The engine's own `UGameUserSettings` writes VSync and HDR output with `ECVF_SetByGameSetting` | (discovered here) | — | `GameUserSettings.cpp:529, 810, 1174, 1180` | **TRUE (new finding)** | Consequence: for **VSync** and **HDR output enable**, a `DefaultEngine.ini` value (0x05) **beats the engine's own menu toggle** (0x03). Neither cvar is set in project Config today, so no live conflict — but it is a trap. |
| 100 | `SetOverallScalabilityLevel()` writes with `ECVF_SetByScalability` | (discovered here) | — | `Scalability.cpp:397, 435, 446` (0x02) | **TRUE** | 0x02 is the **weakest** relevant priority, so the C++/ini layers can always override the tier level. The interlock is sound. |
| 101 | `r.AntiAliasingMethod` is **not** an `sg.*` key; C++ owns it, ini sets the shipped default | `GNGameUserSettings.cpp:40-41`, `DefaultScalability.ini:561-563` | — | `DefaultEngine.ini:149` and `:269` = `4` | **TRUE** | Verified in Config. Because it is not `sg.*`-driven, the tier's `SetByScalability` (0x02) never fights the C++ `SetByConsole` (0x10) write. **The interlock is correct.** |
| 102 | `Config/DefaultEngine.ini` has **no** `DefaultGravityZ` key; gravity is inherited from `Engine/Config/BaseEngine.ini:3407` = `-980.0` | `GNCharacter.cpp:57-61` (**in-source**) | absent / `:3407` | absent / **`:3407` = `-980.0`** | **TRUE** | **Both halves verified independently.** The most precisely correct in-source citation found in this pass. |
| 103 | "Engine\Config\BaseHardwareTargeting.ini … that FILE DOES NOT EXIST in this install (only BaseHardware.ini)" | `GNGameUserSettings.cpp:68-70` | absent | — | **TRUE** | Consistent with `AGENTS.md` §2.6's warning about unverified engine-install claims; this one checked out. |
| 104 | `DefaultScalability.ini` has **650** keys | AGENTS.md §2.5 | 650 | **650 assignment lines**, 956 total lines, 41 section headers | **TRUE** | Count reproduced exactly. Structure = **10** `sg.*` groups × 4 levels = 40, plus `[ScalabilitySettings]`. |
| 105 | "11 групп `sg.*`" in `DefaultScalability.ini` | **AGENTS.md §2.5** | 11 | **10** | **FALSE** | The 41st header is `[ScalabilitySettings]`, not a group. Groups are ViewDistance, GlobalIllumination, Reflection, Shadow, Texture, AntiAliasing, PostProcess, Effects, Foliage, Shading = **10**. |
| 106 | `UGNGameUserSettings` has 0 `EditAnywhere` | AI_TUNING A.0 | 0 | **0** | **TRUE** | All its state is `UPROPERTY(Config)`, verified by count. |
| 107 | `EDLLSQuality` … `Low` tier forces CSM "even if the user picked VSM" | `GNGameUserSettings.cpp:373-380` | tier-guarded | guarded at `:375` | **TRUE** | `bNaniteAvailable = GetQualityTier() != EGN_QualityTier::Low`. Shadows, Nanite (`:425`) and MegaLights (`:428`) **are** tier-guarded. |
| 108 | **"Low forces CSM … GI and RT are not tier-guarded"** | (discovered here) | — | **DEFECT** | **FALSE (implied by the comment)** | `ApplyQualityTier()` sets `r.DynamicGlobalIlluminationMethod 0` / `r.Lumen.HardwareRayTracing 0` / `r.RayTracing 0` at `:467-470`, then calls `ApplyGraphicsSettings()` at **`:533`**, which switches on `GIMode` (default `LumenHW`) with **no tier check** and rewrites them to `1` at `:326-330`, then `r.RayTracing 1` at `:421`. **The Low tier's GI-off and RT-off are undone.** See §2.6. |

### 1.6 Input, and the "you cannot walk in PIE" claim

| # | Claim | Source doc | Claimed | Actual | Verdict | Correct statement |
|---|---|---|---|---|---|---|
| 109 | `DefaultInput.ini` contains **zero** `+ActionMappings` / `+AxisMappings` | **AGENTS.md §3.1** | 0 | **0 / 0** (92 lines, only `AxisConfig`) | **TRUE** | Reproduced. |
| 110 | No `IMC_*` / `IA_*` asset exists anywhere in `Content/` | **AGENTS.md §3.1** | 0 | **0** | **TRUE** | Reproduced. `Content/` holds 16 `.uasset`/`.umap` total. |
| 111 | **"В PIE нельзя ходить"** (cannot walk in PIE) — the project's top-priority blocker | **AGENTS.md §3.1, §4.0** | cannot walk | **there is a runtime bootstrap** | **STALE / FALSE** | `GNCharacter.cpp:116-157` creates a `UInputMappingContext` and **7** `UInputAction`s with `NewObject` when `DefaultMappingContext` is null, maps WASD+arrows, `Mouse2D/X/Y`, `F`, `LeftControl`, `C`, `LeftShift`, `SpaceBar`, and pushes it via `AddMappingContext` at `:164`. Bound at `:236-245`. See §2.7 — **but this is the one STALE claim I could not test**, because testing it means launching the editor, which is out of scope for this lane. |
| 112 | `GNCharacter.h` declares `DefaultMappingContext` + **5** `UInputAction` | **AGENTS.md §3.1** | 5 | **7** | **STALE** | `MoveAction:37`, `LookAction:40`, `FlashlightAction:43`, `ListenAction:46`, `CrouchAction:49`, **`SprintAction:54`**, **`JumpAction:62`**. `SprintAction` and `JumpAction` are new. |
| 113 | `DefaultPlayerInputClass=EnhancedPlayerInput` is set, i.e. "обвязка наполовину" | AGENTS.md §3.1 | half-wired | — | **TRUE** | Legacy mappings are still empty, but the Enhanced path is now self-contained in C++. |
| 114 | `SetChaseActive(bool)` is a `BlueprintCallable` the **level** calls, so the chase trigger is level content, not code | CHASE_SPECS :287 | level content | **`GNCharacter.h:101-102`** | **TRUE** | Correct, and the header comment at `:98-100` says so. No C++ caller exists (only the definition) — which is **correct by design**, not dead. |

---

## 2. WRONG CLAIMS THAT NEARLY SHIPPED

Ordered by how much damage belief would have caused.

### 2.1 🔴 `GNCharacter.cpp:461-467` — the source itself still says the loudness axis is severed

> *"KNOWN GAP (Agent 6, 2026-09-25): `AGNThreat::OnPerceptionUpdated` ignores stimulus loudness and hard-codes `LastNoiseLoudness = 1.0`, so this multiplier is registered with the perception system but does not yet change Grandpa's decision."*

**This is false, and it is false *inside the source tree*.** `GNThreat.cpp:211` reads
`LastNoiseLoudness = Stimulus.Strength;` and the thresholds are consumed at `:221`, `:222`,
`:238` and `:504`.

The comment is also internally contradictory with the file it lives in: the function it
describes, `EmitFootstepNoise`, computes the sprint loudness at `:468-470` two lines below.

**What would have happened if believed:** a lane would "fix" the loudness wire a second time,
or — worse — read the comment, conclude the sprint multiplier is inert, and delete
`SprintNoiseLoudnessMultiplier` (`GNCharacter.h:191`) as dead code. That would delete the
`3.0` that `GDD.md:40`'s 120 m depends on, and `GDD.md`'s only pinned number would silently
become unreachable. **This is the single most dangerous item in the ledger because it is not
in a document — it is in the file the next lane opens first.**

*Owner: C++ lane. Delete or correct the comment at `GNCharacter.cpp:461-467`. This lane is
read-only on `Source/` and did not touch it.*

### 2.2 🔴 "`TriggerDeath()` has no caller"

**False.** `GNCharacter.cpp:291` (fall death, from `Landed()`) and `GNThreat.cpp:173`
(`SetState(Attack)`, the single funnel for both kill routes). It is also
`UFUNCTION(BlueprintCallable)` at `GNCharacter.h:118-119`.

**What would have happened if believed:** the entire death chain reads as unreachable, so a
lane would either re-wire it (double-firing `OnDeath()`, which the idempotence guard at
`:488-491` exists to prevent) or conclude the game has no lose condition and ship the night
loop with no fail state. GDD.md:45's death beat hangs on this call.

### 2.3 🔴 "`MakeNoiseForAI` has no caller"

**False.** Called at `GNCharacter.cpp:299` from `Landed()` with `LandingNoiseLoudness` (0.9).

**What would have happened if believed:** `MakeNoiseForAI` (`GNCharacter.h:217`) looks like a
vestigial wrapper and would be deleted. That silently removes the landing-noise verb — and
with it `LandingNoiseLoudness = 0.9` at `GNCharacter.h:280`, the only value positioned
between walk (0.55) and sprint (1.65) to cross `ChargeHearingThreshold` (0.75). The
audible ordering `crouch 0.2475 < walk 0.55 < land 0.9 < sprint 1.65` would collapse to three
rungs, and `LEVEL_BUILD_MASTER.md` §1.2's "a jump must make noise" would stop being true.

### 2.4 🔴 "`UGNSubtitleWidget` — class does not exist" — still BLOCKING in two specs

`ARCHITECTURE.md:315` (`BROKEN - class does not exist`, "exactly 1 hit in the whole module"),
`CUTSCENE_SPECS.md:174` and `SEQUENCER_BUILD_SPEC.md:441` (both **BLOCKING**).

**All three are false.** `GNSubtitleWidget.h:99` declares
`UCLASS(Abstract, Blueprintable) class GRANDPANIGHT_API UGNSubtitleWidget : public UUserWidget`,
with a 133-line `.cpp` implementing `NativeConstruct`/`NativeDestruct`/`NativeTick`/
`GetVoiceSubsystem`/`ClearSubtitle`, a `BindWidget` `UTextBlock`, and three `BlueprintPure`
getters. Created 26.09 00:57.

The stale citation `GNVoiceSubsystem.h:14` is still literally true — the forward declaration is
still there — which is exactly why the claim survived: the doc checked the one line that
confirmed it and never checked whether a definition had landed.

**What would have happened if believed:** cutscene and sequencer work stays blocked on a
solved problem; a lane rebuilds a subtitle widget from scratch beside the one that already
exists, producing two competing widgets and a `BindWidget` compile error the moment a WBP is
parented to the wrong class.

### 2.5 🟠 "`LoadVoiceManifest()` has no caller"

The *code* claim is false; the *comment* is the true-but-wrong thing. `GNVoiceSubsystem.cpp:254`
calls it from `PlayVoiceLine()`. The comment at `GNVoiceSubsystem.h:96` — "Called once on
world begin play (from the GameMode)" — is false: `GameMode.cpp:18-24` never calls it.

**What would have happened if believed:** a lane adds a `LoadVoiceManifest()` call to
`GameMode::BeginPlay` "to fix" it. Harmless in itself — `bManifestLoaded` makes it idempotent
at `:175-178` — but it would add a call that does nothing while making the false comment look
vindicated. The real cost is diagnostic: the next lane reads the comment, believes the manifest
loads at BeginPlay, and reasons about subtitle timing from a lifecycle that never happens.

### 2.6 🟠 "Low forces CSM" — but GI and RT are silently re-enabled on the same tier

`GNGameUserSettings.cpp:531-532` promises *"the player's own per-feature choices win on top of
it, except where the tier forbids them (Low forces CSM, above)."*

`ApplyQualityTier()` writes, for Low, at `:467-470`:
`r.DynamicGlobalIlluminationMethod 0`, `r.Lumen.HardwareRayTracing 0`, `r.RayTracing 0`.
Then at **`:533`** it calls `ApplyGraphicsSettings()`, which switches on `GIMode` with **no
tier guard** (`:314-344`) and rewrites them to `1` at `:326-330`; `ReflectionsMode` defaults to
`RayTraced` and sets `r.Lumen.Reflections.HardwareRayTracing 1` at `:367`; `bNeedsHW` is then
true and `:421` sets `r.RayTracing 1`.

Only Shadows (`:375-380`), Nanite (`:425`) and MegaLights (`:428`) are tier-guarded.

**What would have happened if believed:** the Low tier is documented as "GI off, RT off" for
GTX 1660 / RTX 2050 class hardware. On a card with no RT cores the menu would turn Lumen
hardware ray tracing **on**, on a card that cannot run it. That is a black or degraded frame on
exactly the hardware the tier exists to serve — and it would be reported as a driver bug, an
Lumen bug, or a "Low tier is just broken", none of which is the cause.

### 2.7 🟡 "В PIE нельзя ходить" — the project's stated **top-priority blocker**

`GNCharacter.cpp:116-157` builds a mapping context and 7 input actions at runtime when no asset
is assigned, and `:164` installs it. The claim in `AGENTS.md` §3.1 and §4.0 is therefore
**stale**.

**What would have happened if believed:** todo #0 — "bind input", the item every other
verification task is blocked on — gets re-executed. Worse, the runtime bootstrap gets
"fixed" by authoring `IMC_*`/`IA_*` assets that the `if (!DefaultMappingContext)` guard at
`:116` will then *skip*, or (if the assets are assigned on the BP) will *replace*, with no
lane having checked which of the two paths is live.

**⚠ This is the one STALE claim in this ledger I could not test.** Confirming it needs a PIE
session, which this lane is not permitted to run. It is reported as STALE-on-code-reading with
the test named, not as verified.

### 2.8 🟡 `AI_TUNING.md`'s DEAD table — 4 of 4 wrong, and the reasoning error generalises

`StalkHearingThreshold`, `ChargeHearingThreshold`, `CloseProximityDistance`,
`NearProximityDistance` are all listed 🔴 **DEAD**. All four are now **WIRED**
(`GNThreat.cpp:222`, `:221`+`:504`, `GameMode.cpp:133`, `GameMode.cpp:137`).

The method note at `AI_TUNING.md:117-120` is the real casualty:

> *"Neither is `BlueprintReadOnly`, so there is no Blueprint read path either."*

The first clause was correct when written. The **inference** is what fails: the lane correctly
observed `EditAnywhere` and correctly concluded "no C++ caller", then treated "no C++ caller"
as "unreachable", skipping the question of whether the specifier had since been added. A
property that is `EditAnywhere` + `BlueprintReadOnly` + unread in C++ is a **designer-facing
knob**, not dead code. **That inference error is what produces "dead" verdicts in this
project**, and it is now the highest-frequency failure mode to guard against.

**What would have happened if believed:** all four get "wired" a second time, or — since three
of the four are already wired — a lane adds a parallel read path and the same threshold ends
up applied twice with different semantics.

### 2.9 🟡 `AGENTS.md` §2.5 — "11 `sg.*` groups"

It is **10** (`DefaultScalability.ini` has 41 section headers = 10 groups × 4 levels + one
`[ScalabilitySettings]`). 650 keys is **correct**.

**What would have happened if believed:** a scalability lane writes an 11th group, or believes
`ShadingQuality` is duplicated/missing. Low blast radius, but it is the number a lane uses to
decide whether the ini is complete.

---

## 3. LANE CONTRADICTIONS RESOLVED

### 3.1 Did `AI_TUNING` or `GAMEPLAY_LOOP` read `UAISenseConfig_Hearing`? — **both right, for different files**

| Lane | Position | Verdict |
|---|---|---|
| `GAMEPLAY_LOOP.md:1038` | "I did not read `UAISenseConfig_Hearing` in the 5.8.3 source. The whole of §3.4's arithmetic rests on it." marks its model `UNVERIFIED` | **Correct and properly flagged** |
| `AI_TUNING.md:24-29` | "**It is read.** … Their §3.4 is VERIFIED, not `UNVERIFIED`." | **Right about the model, imprecise about the file** |

**Resolution.** `AI_TUNING` read `AISense_Hearing.cpp` and `AISense_Hearing.h` — the **sense
implementation**. `GAMEPLAY_LOOP` flagged `UAISenseConfig_Hearing.h` — the **config class**.
Those are different files, so both self-reports are accurate and the apparent disagreement is
a category error.

I closed the exact gap `GAMEPLAY_LOOP` named, by reading
`AISenseConfig_Hearing.h:26-27`:

```cpp
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sense", meta = (UIMin = 0.0, ClampMin = 0.0, Units="Centimeters"))
float HearingRange;
```

`Units="Centimeters"` confirms the unit the whole 40 m / 120 m arithmetic rests on.
**`AI_TUNING`'s VERIFIED verdict is now fully supported, and `GAMEPLAY_LOOP`'s UNVERIFIED flag
was correct to be raised.** Neither lane was wrong; the ledger records the merge.

**Bonus finding from the same read:** `HearingRange` is `BlueprintReadOnly`, **not** `config`
(unlike `Implementation` and `DetectionByAffiliation` on the same class). So it is
Blueprint-readable but **not** ini-persisted — the promoted `GNThreat::HearingRange`
(`GNThreat.h:97`) is the right promotion target, and there is no second persistence path to
keep in sync.

### 3.2 Rain mask: `HearingRange` or the threshold? — **threshold, adopted, no fork**

`GAMEPLAY_LOOP.md:367` → threshold. `AI_TUNING.md` §D.4 originally proposed `HearingRange`,
then **adopted** at `:31-40`: *"Their placement is the better one, and I am adopting it."*
Recommendation: `RainMaskingThresholdScale` `[PROPOSED]` 0.60/0.75/0.85/0.95 applied to
`StalkHearingThreshold` and `ChargeHearingThreshold` only.

**Confirmed — the final text of both files carries the threshold position.** The reasoning is
also correct on the merits: scaling `HearingRange` would move the 40 m walk figure that
`AI_TUNING` §B.2 is built on, and `GDD.md:40` states 40 m with no rain caveat.

**Bonus, now checkable because both thresholds are wired:** the threshold position is now
*implementable* in a way it was not when written. `GNThreat.cpp:222` and `:221`/`:504` are the
exact three read sites, and `bChargeOnLoudNoise` (`:220`, `:504`) is already a shipped
per-level escape hatch.

### 3.3 `EnsureSubtitleWidget()` — broken or deleted? — **all lanes say DELETE; one label is stale**

`GAMEPLAY_LOOP.md:875` (delete, not fill), `BUILD_ORDER.md:345` (delete), `UI_SPEC.md:543`
(delete), `SEQUENCER_BUILD_SPEC.md:737` (*"Agreed"*), `RESEARCH_INDEX.md:247` (delete).
`ARCHITECTURE.md:314` labels it **BROKEN**, `:175` calls it **dead**.

**No actionable fork — five lanes and the index converge on DELETE, and that is correct.** The
`ARCHITECTURE.md:314` "BROKEN" label is the only wording outlier, and it overstates: the
function is inert by construction, not malfunctioning. It has **not** been amended to
"deleted" as the brief anticipated — `:314` still reads BROKEN. Rows 75-78.

### 3.4 `bClockAwardsWin` — **no fork, confirmed**

`GAMEPLAY_LOOP.md:182, 191, 204, 810-813` is the sole definition.
`AI_TUNING.md:21` notes agreement; `AI_TUNING.md:656` states explicitly:
*"Fix is a per-level **`bClockAwardsWin`** bool `[PROPOSED]` - name adopted from"*
`GAMEPLAY_LOOP.md`. One name, one owner. **Confirmed.**

### 3.5 BUG-T1: is the beam threshold 0.94 or 0.925? — **0.925 shipped; 0.94 is superseded but still live in one file**

| Source | Says | Verdict |
|---|---|---|
| `LEVELS_TOWER_HOMEDAWN_SPEC.md:760` | *"[PROPOSED] 0.94"* | **Superseded** |
| `GAMEPLAY_LOOP.md:273` | "the value was already 0.925 … **Report the spec's 0.94 as superseded, not pending**" | **Correct** |
| `GNThreat.h:113` (shipped) | `FlashlightBeamDotThreshold = 0.925f` | **Ground truth** |

**Shipped value is 0.925 — confirmed at `GNThreat.h:113`.** `GAMEPLAY_LOOP`'s judgement is
right, and its reason is right too: the 0.925 default is *narrower* than 0.94, and the visual
spot is 13.5° (`GNCharacter.cpp:39`), so 0.925 ≈ 22.3° already clears the "aim must not lie"
constraint — raising it would tighten an already-generous cone for no stated benefit.

**⚠ Trap not yet closed:** `LEVELS_TOWER_HOMEDAWN_SPEC.md:760` still reads `[PROPOSED] 0.94`
and `:220` still quotes the **old 2D** beam test (`GetSafeNormal2D()`) as current. Both are
stale. A lane reading the levels spec alone raises the threshold to 0.94 and un-fixes BUG-T1.
`GAMEPLAY_LOOP.md:273` is the only place the supersession is written down.

### 3.6 `CHASE_SPECS.md` §8 "`GNCharacter.h` does not compile" — **claim already removed; do not re-report**

Grepping `CHASE_SPECS.md` for `does not compile` / `not compile` / `fails to compile` returns
**nothing**. The claim is **gone from the file**, replaced by `:66`:

> *"Cross-checked against `Source/GrandpaNight/Character/GNCharacter.h` as of 2026-09-25 22:05.
> Note: **this file was being edited while I read it** - it went 136 → 173 → 210 lines across
> three of my reads this session."*

**The stale claim has already been retired by its author.** Current state: `GNCharacter.h` is
286 lines and internally consistent — all 7 `UInputAction` members are declared (`:37-62`),
all 7 are created in `BeginPlay` (`:127-133`), all 7 are bound (`:236-245`), and every
`Handle*` referenced by a `BindAction` is declared (`:194-204`) and defined. **No caller-side
dangling reference found.** Noted so nobody spends a lane re-reporting it.

*(One caveat the CHASE_SPECS note deserves credit for: its cited sprint line numbers —
`GNCharacter.h:156-172` — are now `177-191`, and `:201` is now `:255`. Same one-edit-behind
pattern as everywhere else.)*

### 3.7 `GAMEPLAY_LOOP.md:252` cites `GNThreat.cpp:22-29`; `:29` for `SetDominantSense`

Actual span is **`:22-33`**, with `SetDominantSense` at **`:33`**. PARTIAL — the described
configuration is exactly right (hearing only, no sight config, comment verbatim at `:32`).

### 3.8 `AI_TUNING.md` A.0 counts `EditAnywhere` per class

| Class | Claimed | Actual | Verdict |
|---|---|---|---|
| `GNThreat.h` | 15 | **17** | **STALE** — `bChargeOnLoudNoise` (`:75`) and `HearingRange` (`:97`) added, i.e. exactly the two promotions the doc requested |
| `Character/GNCharacter.h` | 12 | **20** | **PARTIAL** — 12 is right for *non-input* properties; 8 more are `UInputAction`/context pointers. Wording should say so. |
| `GrandpaNightGameMode.h` | 6 | **6** | **TRUE** |
| `GNGameUserSettings.h` | 0 | **0** | **TRUE** |

---

## 4. NUMBERS HEADED FOR SHIPPED CODE

### 4.1 `HearingRange` — the number is **SAFE**; changing the default is **NOT** a code-lane call

**Shipped value: `4000.0f` at `GNThreat.h:97`.** `7273` appears **only inside the comment** at
`GNThreat.h:90` as `[PROPOSED] target 7273`. Nothing in `Source/` writes 7273.

**The engine model — VERIFIED, not assumed.** `AISense_Hearing.cpp:147`:

```cpp
if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))
{
    continue;
}
```

⇒ `audible_distance = HearingRange × Loudness`. Linear. `FMath::Max(0.f, Event.Loudness)`
at `:143` clamps loudness at 0 only — **there is no upper clamp**, so 1.65 is delivered
verbatim, and `FAIStimulus(*this, ClampedLoudness, …)` at `:165` hands it to
`Stimulus.Strength`, which `GNThreat.cpp:211` now reads.

**The `MaxRange` second ceiling — INACTIVE, and the researcher was right to flag it.**
`AISense_Hearing.cpp:151-152`:

```cpp
// Limit by max range
else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))
```

Three facts, all verified:
1. It is an `else if`, so it is only reached after the `HearingRangeSq` test passes ⇒ it can
   only ever **narrow**. (`GNThreat.h:84-85` and `AI_TUNING.md:82-87` both state this, and both
   are **TRUE**.)
2. It is gated on `Event.MaxRange > 0.f`.
3. **`GNCharacter` never passes `MaxRange`.** `GNCharacter.cpp:473` and `:478` both call
   `ReportNoiseEvent(GetWorld(), Location, Loudness, this)` — 4 args. The signature default is
   `MaxRange = 0.f` (`AISense_Hearing.h:106`) and `:102` documents "Values <= 0 mean no limit".

⇒ **No second ceiling. 7273 is not clamped.**

*(Nuance worth carrying: `MaxRange` is itself multiplied by loudness at `:152`, so a per-event
`MaxRange` could never implement a flat absolute cutoff either. `GNThreat.h:84-85` says
"only narrow" but does not mention the multiplication. Not wrong — incomplete.)*

**The derivation, recomputed from the shipped constants:**

| Loudness | Source | Value | × 7273 | × 4000 (shipped) |
|---|---|---|---|---|
| crouch | `GNCharacter.h:255` × `:259` (0.55 × 0.45) | 0.2475 | 1 800.0 cm = 18.0 m | 990 cm = 9.9 m |
| walk | `GNCharacter.h:255` | 0.55 | **4 000.2 cm = 40.0 m** ✅ GDD | 2 200 cm = **22.0 m** |
| land | `GNCharacter.h:280` | 0.9 | 6 545.7 cm | 3 600 cm |
| sprint | `GNCharacter.h:255` × `:191` (0.55 × 3.0) | 1.65 | **12 000.5 cm = 120.0 m** ✅ GDD | 6 600 cm = 66.0 m |

`4000 / 0.55 = 7272.727…` → **7273** ✅. `7273 × 1.65 = 12 000.45` ✅.

**Threshold consistency at 7273 — all four orderings hold against the shipped thresholds:**

| Step | Loudness | vs `StalkHearingThreshold` 0.3 (`h:50`) | vs `ChargeHearingThreshold` 0.75 (`h:66`) |
|---|---|---|---|
| crouch | 0.2475 | **below** → never promotes him out of Wander ✅ | below ✅ |
| walk | 0.55 | above → **Stalk** ✅ | below → no Charge ✅ |
| land | 0.9 | above ✅ | **above → Charge** ✅ |
| sprint | 1.65 | above ✅ | **above → Charge** ✅ |

⇒ `crouch 0.2475 < StalkHearingThreshold 0.3 < walk 0.55 < ChargeHearingThreshold 0.75 < land 0.9 < sprint 1.65`
— the ordering `GNThreat.h:43-48, 61-66` and `GNCharacter.h:274-278` describe is **arithmetically
real**, and the "walk stalks, sprint charges, crouch is silent" table is correct.

> ### Verdict
> **The number 7273 is SAFE TO WRITE** — derivation verified end-to-end against the installed
> engine, no MaxRange clamp, all threshold orderings consistent.
> **Raising the shipped default from 4000 is NOT safe as a code edit.** `GNThreat.h:92-95`
> deliberately holds it at 4000: *"Raising it changes L_ParkNight's feel by +82 % and that is
> an editor-side, PIE-measured decision … Do not fold the two."* `4000` delivers a **22 m**
> walk, not the GDD's 40 m — that gap is real and unresolved, but it is a **tuning** decision
> for a PIE pass, exactly as the header says. The two-line promotion (property + BeginPlay
> re-apply) is already shipped, so nothing blocks the later value change.

### 4.2 The `EDLSSPreset` unsigned mapping (K=11, M=13, L=12) — **DO NOT WRITE. FALSE PREMISE.**

| Check | Result |
|---|---|
| `EDLSSPreset` in `Engine/Plugins` headers/sources | **0 occurrences** |
| DLSS plugin directory | **does not exist** |
| Streamline plugin directory | **does not exist** |
| Does the project use `EDLSSPreset`? | **No.** It uses `r.NGX.DLSSAA.Mode`, signed inverted (`:231-236`) |

There is **no plugin binary to verify against**, and `EDLSSPreset` is not a symbol in this
install. The project's existing approach is the correct one: probe with
`IConsoleManager::Get().FindConsoleVariable(...)` and **only write if non-null**
(`:207-210`, `:87-107`). `IsDLSSAvailable()` (`:136-142`) returns **false** on this build, so
`TryApplyDLSSUpscaler` returns false at `:207` and the code falls through to TSR at `:301`.

> ### Verdict
> **UNSAFE — do not write K/M/L into `DefaultEngine.ini`.** It would create a **fifth inert
> cvar**, joining `r.NGX.DLSS.Enable`, `r.NGX.DLSSAA.Mode`, `r.Streamline.DLSSRR.Enable` and
> `r.Streamline.Reflex.Enable` — the exact failure class `GNGameUserSettings.h:9-13` was written
> to prevent, and the one the boot log already proves happens silently
> (`deferred - dummy variable created`). If a mapping must be recorded, record it in a
> **comment**, as `:196-203` already does, with its `UNVERIFIED` tag intact.

### 4.3 `JumpZVelocity` 480 / `AirControl` 0.30 — **SAFE, and the arithmetic is exact**

**Shipped: `JumpZVelocity = 480.0f` at `GNCharacter.cpp:92`; `AirControl = 0.30f` at `:100`;
`bCanWalkOffLedges = true` at `:104`.** AirControl 0.30 sits inside the claimed 0.2–0.35 band.

**Gravity verified independently, twice:** no `DefaultGravityZ` key anywhere in
`E:\GNight\Config\*.ini`, and `Engine\Config\BaseEngine.ini:3407` = `DefaultGravityZ=-980.0`.
**`GNCharacter.cpp:57-61`'s citation of `:3407` is exactly right.**

**Recomputed every figure in the `:63-91` comment — all correct:**

`T = 2·v₀/g`, `reach = T · v_horiz`, `g = 980`, walk 240, sprint 400:

| v₀ | T = 2v₀/g | walk reach (240) | sprint reach (400) | comment says |
|---|---|---|---|---|
| 420 (engine default) | 0.85714 | 205.7 cm | 342.9 cm | `0.857 / 206 / 343` ✅ |
| 450 (GAMEPLAY_LOOP §6.3 B) | 0.91837 | 220.4 cm | 367.3 cm | `0.918 / 220 / 367` ✅ |
| **480 (chosen)** | **0.97959** | **235.1 cm** | **391.8 cm** | `0.980 / 235 / 392` ✅ |

Apex at 480 = `v₀²/2g` = **117.6 cm** (not quoted, harmless).

**The two-constraint argument also checks out.** `LEVELS_TOWER_HOMEDAWN_SPEC.md:400` requires
a ≤2.2 m gap to clear at a **walk** and one gap to *exceed* standing-jump range (`:158` sizes
it 2.4 m):

| v₀ | walk reach | vs 220 cm gap | vs 240 cm gap | verdict |
|---|---|---|---|---|
| 450 | 220.4 cm | **+0.4 cm** | −19.6 cm | coin toss; ladder gate collapses ✅ (as the comment says) |
| **480** | **235.1 cm** | **+15.1 cm** | **−4.9 cm** | both constraints hold ✅ |

> ### Verdict
> **SAFE — and 480 dominates 450 on the stated constraints.** Three honest caveats the code
> itself already raises and which survive review: (a) the 2.4 m gate has only **4.9 cm** of
> margin at a walk; (b) `AirControl = 0.30` lets the player *exceed* the ballistic reach in
> flight, so the gate depends on not sprinting across it — which holds only because sprint is
> gated on `bChaseActive` (`GNCharacter.cpp:196-199`); (c) `GNCharacter.cpp:90` correctly marks
> the whole thing **`UNVERIFIED in PIE`**. That marker is the right one and should survive into
> any doc that repeats these numbers.

### 4.4 `ECVF_SetByGameSetting` (0x03) vs `ECVF_SetBySystemSettingsIni` (0x05) — **the ini WINS; but this project does not use the losing flag**

`HAL/IConsoleManager.h:161,165` — `ECVF_SetByGameSetting = 0x03000000`,
`ECVF_SetBySystemSettingsIni = 0x05000000`. The low bytes in the question are right.

**The engine's own comment at `IConsoleManager.h:152` is the whole answer:**
*"The `ECVF_SetBy` flags are sorted in override order (**weak to strong**)."* Verified order:

`Constructor 00 < Scalability 02 < **GameSetting 03** < ProjectSetting 04 < **SystemSettingsIni 05** < PluginLow 06 < DeviceProfile 07 < PluginHigh 08 < GameOverride 09 < ConsoleVariablesIni 0A < Hotfix 0B < Preview 0C < Commandline 0D < **Code 0E** < Temp 0F < **Console 10**`

And `ConsoleManager.cpp:286-291` proves the consequence: a `Set` whose priority is lower than
the current one is **ignored** and the value is retained.

> **`ECVF_SetBySystemSettingsIni` (0x05) BEATS `ECVF_SetByGameSetting` (0x03).**
> A value shipped in `DefaultEngine.ini` **cannot be overridden** by a menu write that uses
> `ECVF_SetByGameSetting`. If the brief's premise was "decide whether the settings menu can win
> against the shipped ini" using that pair — **it cannot.**

**But that pair does not describe this project.** What `GNGameUserSettings` actually writes:

| Writer | Flag | Strength | Line |
|---|---|---|---|
| `IConsoleVariable::Set` (DLSS/FSR/RR) | `ECVF_SetByCode` | **0x0E** | `:224, 239, 244, 271, 406, 411` |
| `GEngine->Exec("r.…")` (AA, GI, reflections, shadows, RT, Nanite, pool) | `ECVF_SetByConsole` | **0x10** | `ConsoleManager.cpp:3228, 3007` |
| `SetOverallScalabilityLevel()` | `ECVF_SetByScalability` | 0x02 | `Scalability.cpp:397, 435, 446` |

**Both project writers (0x0E, 0x10) outrank the ini (0x05).** So:

> ### Verdict
> **The project's settings menu DOES win against the shipped ini** — but by a wide margin
> (0x0E/0x10 vs 0x05), not by the narrow pair in the question. The `0x03` vs `0x05` ordering
> matters only for the cvars the **engine's own** `UGameUserSettings` writes with
> `ECVF_SetByGameSetting`: **VSync** (`GameUserSettings.cpp:529`) and **HDR output enable**
> (`:810, 1174, 1180`). **Neither is set in `E:\GNight\Config\*.ini` today**, so there is no
> live conflict — but if a Config lane ever writes `r.VSync` or `r.HDR.Enable.Output` into
> `DefaultEngine.ini`, **the menu toggle for that row will silently stop working.** That is
> the concrete, forward-looking consequence of this precedence pair, and it is worth a line in
> the Config lane's notes.

### 4.5 The 650 scalability keys and the `ECVF_Scalability` interlock — **REPORTED, NOT DUPLICATED**

Per the orchestrator's instruction this is reported rather than re-derived; another lane owns
it. What this lane independently measured, for cross-check:

| Measure | Value |
|---|---|
| Assignment lines in `DefaultScalability.ini` | **650** — matches the claim exactly |
| Total lines | 956 |
| Section headers | 41 = **10** `sg.*` groups × 4 levels + `[ScalabilitySettings]` |
| Group names | ViewDistance, GlobalIllumination, Reflection, Shadow, Texture, AntiAliasing, PostProcess, Effects, Foliage, Shading |
| Group count claimed in `AGENTS.md` §2.5 | 11 — **FALSE, it is 10** (row 105) |
| `r.AntiAliasingMethod` inside an `sg.*` group? | **No** (`DefaultScalability.ini:561-563`), so the tier's `SetByScalability` (0x02) can never fight the C++ `SetByConsole` (0x10) write |
| `r.AntiAliasingMethod` in `DefaultEngine.ini` | `:149` and `:269`, both `=4` (TSR) |
| `r.AntiAliasingMethod` in `DefaultDeviceProfiles.ini` | `:203` `+CVars=r.AntiAliasingMethod=4` (DeviceProfile 0x07) |

> ### Verdict
> **650 keys is TRUE and reproducible. The interlock is sound in structure**: C++ owns
> `r.AntiAliasingMethod` outright and the ini only sets the shipped default, so nothing
> competes at the same priority. **The one thing to hand the owning lane is the group count:
> 10, not 11.** The **one live gap found here is §2.6** — the Low tier's GI/RT-off is undone
> by `ApplyGraphicsSettings()` at `GNGameUserSettings.cpp:533`. That is a C++ fix, not a Config
> one, but it is the reason a no-RT card can still be told to use hardware ray tracing.

---

## 5. STILL UNVERIFIED

| # | Open item | What would settle it |
|---|---|---|
| U1 | **Does the runtime input bootstrap actually work in PIE?** (`GNCharacter.cpp:116-157`) — the single most consequential UNVERIFIED item, because it decides whether todo #0 is open or closed (§2.7) | One PIE session: launch, press W/A/S/D, F, Ctrl, C, Shift-in-chase, Space. Outside this lane's permissions. **Highest-value follow-up in the project.** |
| U2 | `JumpZVelocity = 480` / `AirControl = 0.30` — arithmetic verified, **behaviour not** | PIE on the real `L_TowerNight` blockout: can a walk clear the 2.2 m gap, can a walk *not* clear the 2.4 m one. `GNCharacter.cpp:90` already says `UNVERIFIED in PIE`; that is still true. |
| U3 | The DLSS signed mapping (2/1/0/−1/−2) at `GNGameUserSettings.cpp:231-236` | Installing the DLSS plugin, then reading `r.NGX.DLSSAA.Mode ?` in the PIE console. **Unreachable from this machine** (login-gated). Currently harmless because every write is behind `IsDLSSAvailable()`. |
| U4 | `SupportsHDRDisplayOutput()` behaviour, and the whole calibration screen | A display that reports HDR. Both attached panels are unconfirmed either way — `WmiMonitorListedSupportedSourceModes` shows no HDR modes, but raw EDID is unreadable, so **the LG panel cannot be excluded**. 2 minutes in Settings → Display. |
| U5 | Whether `WBP_Subtitle` exists / binds | Not in `Content/` (0 widget assets as of this pass). `UGNSubtitleWidget` is `UCLASS(Abstract)`, so **it cannot be instantiated directly** — a WBP child is mandatory, and `BindWidget` (`GNSubtitleWidget.h:131-132`) makes a missing `TextBlock` a compile error. Deliberate and correct. |
| U6 | Are `EGNSceneId` / `SetChaseActive` / `bChargeOnLoudNoise` used from **Blueprints**? | `.uasset` contents. This lane searched `Source/` only. `EGNSceneId` has 1 hit in `Source/` and no BP-facing UFUNCTION, so it is dead in C++ — but a `UENUM(BlueprintType)` can still be *selected* in a Blueprint dropdown. Cheap check: open the editor and search the asset graph. |
| U7 | Does `GDD.md:40`'s "40 m" refer to audible distance or to a detection *radius*? | A GDD author, not code. The engine model settles the *mechanism*; only the design intent settles the *intent*. §4.1 shows 4000 gives 22 m and 7273 gives 40 m. |
| U8 | Whether packaged builds are silent (subtitle + voice) | A packaged build with `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` applied. `GNSubtitleWidget.h:22-37` is right that nothing stages the folder today; the fix is unapplied. |
| U9 | The **two GPU crashes** of 14.09 (`D3DDeviceRemovedReason -2005270522`) | Still undiagnosed; mini-dumps unopened. Out of this lane's scope but still the project's largest open technical risk. |

---

## 6. METHOD NOTES AND TRAPS

### 6.1 What made this pass find what it found

1. **Read the file, don't count the grep.** Every verdict here comes from opening the cited
   region. The most common single error in this project is a *stale line*, not a wrong fact —
   60+ of the rows above are `STALE` with a **TRUE** underlying claim.
2. **Classify every symbol hit before concluding "no caller".** Declaration / UPROPERTY /
   comment / real use. A raw hit count cannot tell them apart.
3. **`UPROPERTY(EditAnywhere)` ≠ Blueprint-readable.** Only `BlueprintReadOnly` /
   `BlueprintReadWrite` reaches the graph. Conflating the two is what produced §2.8.
4. **Read the engine, don't recall it.** `AISense_Hearing.cpp:147`, `:152`,
   `IConsoleManager.h:152-187` and `ConsoleManager.cpp:286-291` decided §4.1 and §4.4 outright.
   Two of the four numbers in those sections would have been wrong from memory.

### 6.2 ⚠ Trap: a naive `EditAnywhere` count is wrong on `GrandpaNightGameMode.h`

`Select-String 'UPROPERTY\(EditAnywhere'` on that header returns **7**. The correct answer is
**6** — `GameMode.h:95` contains the string **inside a comment**:

```
94:	/** Audio/UI tier for Grandpa's distance, resolved from the two properties
95:	 *  above. LIVE as of this wiring: the two were UPROPERTY(EditAnywhere) with
```

This lane's first pass produced 7 and would have "corrected" a correct document. **Match
`^\s*UPROPERTY\(EditAnywhere` (comment lines start with `*` after the tab) and you get 6.**
`AI_TUNING.md`'s count of 6 is right; the in-source comment that documents the proximity fix
is what breaks the grep. Expect this trap in any header where a fix was documented in prose.

### 6.3 Two stale citations that live *inside* `Source/`

Not documents — source comments. Both will mislead the next lane that opens the file:

| File:line | Says | Actual |
|---|---|---|
| `GNThreat.h:88` | emitted loudness 0.55 is at `GNCharacter.h:225` | **`GNCharacter.h:255`** |
| `GNThreat.h:89` | sprint 1.65 is at `GNCharacter.h:172` | **`GNCharacter.h:191`** |
| `GNCharacter.cpp:494` | corpse footstep gate is at `:118` | **`:177`** |
| `GNThreat.cpp:158` | lethal beam at `:347`, proximity at `:371` | **`:439`, `:472`** |
| `GNThreat.cpp:164` | `TriggerDeath()` calls `NotifyPlayerDied()` at `:374` | **`GNCharacter.cpp:518`** |
| `GNThreat.cpp:166` | `bNotifiedDeath` guard at `GameMode.cpp:101` | **`GameMode.cpp:106`** |

The `GNThreat.h:88-89` pair is the most costly: it is the justification for the `HearingRange`
value, and it points 30 and 19 lines short of the constants that justify it.

### 6.4 What this lane did **not** do

- Did not edit `Source/`, `Config/`, `Content/`, `Audio/`, `README.md`, `AGENTS.md`, `GDD.md`
  or the `.uproject`. **The C++ lane owns those files and is mid-edit.**
- Did not run UBT, the editor, Blender or REAPER.
- Did not use `llama-server` / `ask-eyes.ps1`.
- Did not verify `.uasset` internals (see U6).
- Did not re-derive the `DefaultScalability.ini` value matrix — reported for cross-check only
  (§4.5), per the orchestrator's instruction not to duplicate the owning lane.

---

## 7. THE SEVEN "BROKEN" CLAIMS — INDEPENDENT RE-VERIFICATION

The prior agent verified 6 of 7 and found 1 wrong. **Re-checked from source, all seven.
Result: 4 genuinely broken, 3 not — and the 3 that are not broken are the more dangerous
ones, because each reads as a defect.**

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| B1 | `TriggerDeath()` has no caller | **NOT BROKEN** | `GNCharacter.cpp:291` and `GNThreat.cpp:173`. Also `BlueprintCallable` at `GNCharacter.h:118`. |
| B2 | The loudness axis is severed | **NOT BROKEN** | `GNThreat.cpp:211` reads `Stimulus.Strength`; thresholds consumed at `:221, :222, :238, :504`. **The stale claim is at `GNCharacter.cpp:461-467`.** |
| B3 | `EGNSceneId` is dead | **✅ GENUINELY BROKEN** | Exactly **1** hit in the whole 13-file `Source/` tree — the definition at `GNGameTypes.h:19-26`. No UFUNCTION returns or accepts it, no member holds it. `TowerNight`(`:24`)/`HomeDawn`(`:25`) landed correctly, so the enum grew without a consumer. **Caveat: `UENUM(BlueprintType)`, so U6 applies — check the asset graph before deleting.** |
| B4 | `EGNProximity` is dead | **NOT BROKEN** | `GameMode.cpp:122` `GetProximityTier()` (a `BlueprintPure` UFUNCTION at `GameMode.h:102-103`), `:126/135/139/141` returns, `:146-150` `RefreshProximityTier()`, called from `Tick():73` and `NotifyThreatStateChanged():119`, plus `OnProximityTierChanged` (`:112`, fired `:150`). **15 occurrences module-wide.** This one reversed completely. |
| B5 | `LastNoiseLoudness` is write-only | **NOT BROKEN** | Written `:211`; read `:221, :222, :238, :504`. |
| B6 | `MakeNoiseForAI` has no caller | **NOT BROKEN** | `GNCharacter.cpp:299` (from `Landed()`); definition `:476`. |
| B7 | `UGNSubtitleWidget` is undefined | **NOT BROKEN** | `GNSubtitleWidget.h:99` + a 133-line `GNSubtitleWidget.cpp`. Full implementation with a non-optional `BindWidget`. |
| B8 | `EnsureSubtitleWidget()` is an empty stub | **✅ GENUINELY BROKEN** | `GNVoiceSubsystem.cpp:364-369` — three comment lines, zero statements. Declaration `GNVoiceSubsystem.h:135`. **Zero callers** (2 hits tree-wide = decl + def). |

**Score: 2 of 8 genuinely broken (B3, B8), not 4 of 7.**

**What this means for the method.** The prior agent's list was directionally right — a real
dead enum and a real empty stub exist — but **three of its "broken" items were fixed by the
C++ lane mid-wave** (`GNThreat.cpp` 01:06, `GrandpaNightGameMode.cpp` 01:07,
`GNSubtitleWidget.*` 00:57) and a fourth was never broken at all.

**The load-bearing conclusion:** *a "broken" verdict is only valid against a timestamped
snapshot.* Every document in `Research/` predates the 26.09 01:0x C++ edits, so **any
WIRED/DEAD/PARTIAL verdict produced before ~01:10 on 26.09 is stale by default** — including
the ones in `AI_TUNING.md` §A, which are the most careful and most-cited table in the corpus.
**Re-verify dead claims against a fresh read before acting on them.** The reverse error is
equally live: B4 (`EGNProximity`) had gone from dead to *load-bearing*, and acting on the old
verdict would have deleted a wired audio-tier system.
