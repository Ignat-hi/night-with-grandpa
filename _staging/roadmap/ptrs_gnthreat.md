# GNThreat.cpp / GNThreat.h — pointer verification (2026-12-07)

Lane: read-only pointer audit of `_staging/roadmap/INDEX.md` §3.2–§3.3.
Subject: `Source/GrandpaNight/GNThreat.cpp` and `Source/GrandpaNight/GNThreat.h`.
Baseline: **HEAD `b0cb55ecc8d3f10fdeb224076471c386a3904ced`** (`git rev-parse`).
Worktree: dirty (`M Source/GrandpaNight/GNThreat.cpp` only; `.h` byte-identical — `git diff` = 0 lines).

Sizes: cpp **2369** lines at HEAD, **2380** in the worktree (`awk END{NR}`). `.h` **413**/413.
Worktree cpp delta vs HEAD is exactly two hunks, both inside `TransitionCheck`:
`@@ -2303,0 +2304,10 @@` (a new `D3:` comment block) and `@@ -2305,3 +2315,3 @@` (the gate expression,
currently carrying `// SABOTAGE-W9: D3 gate removed for the revert receipt` — i.e. the worktree is
a deliberate sabotage/revert arm, not a new baseline). Every cited line at or below 2298 is
identical in HEAD and worktree.

Result: **42 cited entries — HEAD: 32 VALID, 9 WRONG-LINE, 1 UNVERIFIABLE, 0 PAST-EOF.**
Worktree: same tally; `:2189` resolves to `:2363` instead of `:2352`, and `:2299-2314` still opens
the proximity-kill block but the cited expression has moved `+10`.

---

## 1. Verdict table — GNThreat.cpp

HEAD line text quoted; "→" gives the real line by content where the citation is stale.

| Cite | Citer | HEAD text (quoted) | HEAD | Worktree |
|---|---|---|---|---|
| `:871-889` | blender_grandpa_units | `871: PrimaryActorTick.bCanEverTick = true;` … `873: // 98, not 96: +4 cm of standing height (192 -> 196 cm), asked for 2026-11-23.` … `889: // rates are unaffected; ...` | VALID (comment block; the call itself is `:891`) | same |
| `:873` | docs_verify (row 12) | `// 98, not 96: +4 cm of standing height (192 -> 196 cm), asked for 2026-11-23.` | VALID | same |
| `:878` | docs_2 §"Cloth asset" | `//   Scale          = TargetHeightCm / MeshHeightCm          = 196 / 325.1 = 0.60289` | VALID | same |
| `:891` | docs_verify, docs_2 | `GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);` | VALID | same |
| `:903-956` | design_defend §1.4/§2.3 | `903: HearingConfig = CreateDefaultSubobject<UAISenseConfig_Hearing>(...)` … `952-954: ...DetectionByAffiliation.bDetectEnemies/bDetectNeutrals/bDetectFriendlies = true;` … `956: Perception->ConfigureSense(*HearingConfig);` | VALID | same |
| `:907` (bonus) | design_defend §1.4 | `907: // it; see the comment there.` — the assignment is **`:908`**: `HearingConfig->HearingRange = HearingRange;` | **WRONG-LINE → `:908`** | same |
| `:1131` | docs_1/§3.3 Claim A | `// placed after the collision setup would discard the channel table that call just wrote.` (a comment) | **WRONG-LINE → `:1172`** | same |
| `:1150` | docs_1/§3.3 Claim A | `// is precisely how the committed +90 yaw compensation failed to reach the shipping actor` (a comment) | **WRONG-LINE → `:1191`** | same |
| `:1171-1172` | docs_verify (row 13) | `1171: static const TCHAR* const DesiredMeshPath =` / `1172: TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");` | VALID | same |
| `:1187` | docs_verify (row 14) | `else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))` | VALID | same |
| `:1191` | docs_verify (row 14) | `MeshComp->SetSkeletalMesh(V43);` | VALID | same |
| `:1226-1231` | AGENTS §4 / w98 | `1226: {` … `1230: UE_LOG(LogGNLog, Warning,` `1231: TEXT("[GNLog] threat mesh swap could not load %s; staying on %s"),` | **WRONG-LINE → `:1275-1296`** | same |
| `:1275-1296` | blender_grandpa_units §7.6 | `1280: const FBoxSphereBounds MeshBounds = MeshAsset->GetBounds();` `1281: MeshHeightCm = 2.0 * MeshBounds.BoxExtent.Z` `1282: TargetHeightCm = 2.0 * Capsule->GetScaledCapsuleHalfHeight()` `1285: Scale = TargetHeightCm / MeshHeightCm` `1286: MeshComp->SetRelativeScale3D(FVector(Scale));` `1289: RelZ = -MeshBounds.Origin.Z * Scale` `1292-1295: UE_LOG(... "threat mesh scale %.4f: mesh %.1f cm -> capsule %.1f cm ...")` | VALID | same |
| `:1475-1490` | design_defend §1.4 | `1475: HearingConfig->HearingRange = HearingRange;` … `1486-1488: ...bDetect* = true;` `1490: Perception->ConfigureSense(*HearingConfig);` | VALID | same |
| `:1517-1522` | design_cs03 §3.2 | `1517: void AGNThreat::SetThreatEnabled(bool bInEnabled)` … `1520: SetActorHiddenInGame(!bEnabled);` `1522: SetActorTickEnabled(bEnabled);` | VALID | same |
| `:1524-1544` | design_cs03 §3.2 | `1524: if (Perception)` … `1532: Perception->Deactivate();` … `1541-1542: ResumeMove() : PauseMove();` | VALID | same |
| `:1595-1602` | design_cs03 §3.2 | `1595: void AGNThreat::SetState(EGNThreatState NewState)` … `1599: if (bHasEnteredState && State == NewState)` | VALID | same |
| `:1644` | AGENTS §4 (Animation) | `GetCharacterMovement()->MaxWalkSpeed = StalkSpeed;` | **WRONG-LINE → `:1749`** (and the second call site `:2170`) | same |
| `:1759` | AGENTS §4 (Stalk/Charge) | `return;` (inside `PlayAnim`'s null-mesh guard) | **WRONG-LINE → `:1864`** (`void AGNThreat::OnPerceptionUpdated(...)`) | same |
| `:1787` | AGENTS §4 (Stalk/Charge) | `// AnimBlueprint.` | **WRONG-LINE → `:1892`** (`&& LastNoiseLoudness >= ChargeHearingThreshold;`) | same |
| `:1788` | AGENTS §4 (Stalk/Charge) | `ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);` | **WRONG-LINE → `:1893`** (`const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;`) | same |
| `:1881-1884` | design_defend §1.4/§2.3 | `1881: LastKnownNoiseLocation = Stimulus.StimulusLocation;` `1882: LastNoiseLoudness = Stimulus.Strength;` `1883: LastNoiseTime = GetWorld()->GetTimeSeconds();` `1884: bHasNoiseLocation = true;` | VALID | same |
| `:1891-1906` | design_defend §1.4/§2.3 | `1891: const bool bLoudEnoughToCharge = bChargeOnLoudNoise` … `1901: SetState(EGNThreatState::Charge);` `1903: else if (State == EGNThreatState::Wander && bLoudEnoughToStalk)` | VALID | same |
| `:1934-1947` | design_cs03 §3.2 | `1934: void AGNThreat::Tick(float DeltaSeconds)` … `1945: UpdateMovement(DeltaSeconds);` `1946: TransitionCheck(DeltaSeconds);` | VALID | same |
| `:2016-2046` | design_cs03 §3.2 | `2016: switch (State)` … `2026: const FVector RandPoint = SpawnAnchor + FVector(` … `2041: GNLogNavRequest(... AIC->MoveToLocation(Destination, -1.0f), ...)` | VALID | same |
| `:2026-2029` | design_cs03 §3.5 | `2026-2029: RandPoint = SpawnAnchor + FVector(FRandRange(-WanderRadius, WanderRadius), ..., 0.0f)` | VALID | same |
| `:2038` | AGENTS §4 (Animation) | `// The result is captured as an argument, so the request is issued exactly` (a comment) | **WRONG-LINE → `:2170`** (`PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);`) | same |
| `:2189` | AGENTS §4 (chase) | `{` (the `for (const float Scale : AttemptScales)` body in `FindRetreatDestination`) | **WRONG-LINE → `:2352`** | **WRONG-LINE → `:2363`** |
| `:2220` | docs_4, design_defend | `// --- Flashlight dilemma (the FNAF4 core) ---` | VALID | same |
| `:2248-2282` | docs_4 | `2248: const bool bInBeam = FVector::DotProduct(AimDirection, ToGrandpa) > FlashlightBeamDotThreshold` … `2282: if (FlashlightExposureTimer >= FlashlightScareTime)` | VALID | same |
| `:2299-2314` | design_defend §1.4/D3 | `2299: // --- Proximity kill ---` … `2304: const bool bCanKillByProximity =` `2309: if (bCanKillByProximity && DistToPlayer <= AttackDistance)` … `2314: }` | VALID at HEAD | VALID as a range, **shifted**: `bCanKillByProximity` at `:2314`, kill check at `:2319`; the design's proposed edit range `:2304-2307` is now `:2314-2317` (sabotage arm: gate comment `// SABOTAGE-W9...`) |

Notes that follow from the table:
- `:2189` is **not** a charge timeout at HEAD. The charge timeout is
  `case EGNThreatState::Charge:` → `if (StateTimer > 12.0f)` at **HEAD `:2352`**, **worktree `:2363`**
  (`HEAD 2351: case EGNThreatState::Charge:` / `2352: if (StateTimer > 12.0f)` /
  `2354: SetState(EGNThreatState::Wander);`). The 12.0 s threshold and w92's measured 12.014 s agree;
  only the pointer is stale.
- The two real `PlayAnim(` call sites at HEAD are `:1749` (state-change resolve, `PlayAnim(Sequence, bLooping);`)
  and `:2170` (wander hysteresis). The definition is `:1752`. The count "two call sites" in AGENTS is
  right; both line numbers are stale.

## 2. Verdict table — GNThreat.h

Worktree file is byte-identical to HEAD (`git diff HEAD` = 0 lines), so every verdict is the same.

| Cite | Citer | HEAD text (quoted) | Verdict |
|---|---|---|---|
| `:50` | design_defend | `float StalkHearingThreshold = 0.3f;` | VALID |
| `:59` | design_defend | `float StalkAcceptanceRadius = 440.0f;` | VALID |
| `:66` | design_defend | `float ChargeHearingThreshold = 0.75f;` | VALID |
| `:75` | design_defend | `bool bChargeOnLoudNoise = true;` | VALID |
| `:82-92` | design_defend | `82: * The engine's model is LINEAR in loudness, not a falloff curve —` … `91: * 4000 / 0.55 = 7273, and 7273 x 1.65 = 12000. [PROPOSED] target 7273.` | VALID |
| `:99` | design_defend | `float HearingRange = 4000.0f;` | VALID |
| `:103` | design_defend | `float AttackDistance = 220.0f;` | VALID |
| `:180-182` | design_cs03 | `180: /** GameMode wiring. */` `181: void SetGameMode(AGrandpaNightGameMode* InGM);` `182: void SetThreatEnabled(bool bInEnabled);` | VALID |
| `:262-272` | design_cs03 | `262: /** The PATROL gait, played while Wander is actually moving.` … `264: * AnimWander is the STANDSTILL sequence (idle) and this is the locomotion` … | VALID |
| `:375-384` | design_cs03 | `375: FVector LastKnownNoiseLocation = FVector::ZeroVector;` … `383: bool bHasNoiseLocation = false;` | VALID |
| `:386` | design_cs03 | `FVector SpawnAnchor = FVector::ZeroVector;` | VALID |
| `:400` | (INDEX says design_cs03) | `// Tests/GNTestAccessors.h for why this is a friended struct rather than a` | **UNVERIFIABLE attribution** — the line exists and is the accessor-block comment, but **no receipt under `_staging/roadmap/` contains `GNThreat.h:400`**; `grep -rn "GNThreat\.h:400\|h:400" _staging/roadmap/` = 0 hits and `design_cs03.md` has no `:400`. The INDEX entry's citer is misplaced |

Bonus, same row as the PlayAnim claim: AGENTS §4 cites `GNThreat.h:226` for the `PlayAnim`
declaration; at HEAD `:226` is `UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")` and the
declaration is **`:227`** (`void PlayAnim(UAnimSequence* NewAnimToPlay, bool bLooping);`).
`:226` was exactly right at `993471b`.

PAST-EOF: **none** (max cited 2314 < 2369/2380; `.h` max 400 < 413).

---

## 3. INDEX §3.3 contradictions — resolved with version evidence

### 3.1 Mesh path / LoadObject / SetSkeletalMesh

| Line | HEAD `b0cb55e` = worktree | `b7f214f` (pre-5.9, w98-era) |
|---|---|---|
| `:1131` | `// placed after the collision setup would discard the channel table that call just wrote.` | `TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");` |
| `:1150` | `// is precisely how the committed +90 yaw compensation failed to reach the shipping actor` | `MeshComp->SetSkeletalMesh(V43);` |
| `:1171` | `static const TCHAR* const DesiredMeshPath =` | (not yet at this line) |
| `:1172` | `TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");` | — |
| `:1187` | `else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))` | — |
| `:1191` | `MeshComp->SetSkeletalMesh(V43);` | — |

**Resolution: B (docs_verify `:1172/:1187/:1191`) is right at HEAD and in the worktree. A
(`:1131`/`:1150`) was right at `b7f214f`** — the exact pre-5.9 tree, exactly as the INDEX guessed.
⛔ But the INDEX's attribution is itself stale: `blender_grandpa_units.md` no longer contains
`1131`/`1150` anywhere (grep = 0 hits); its current text already cites `:1171-1172` and `:1191`
correctly. The stale pair now lives in **`docs_1_outcomes.md:83`** (C5, both numbers) and
**`docs_4_spec.md:72`** (`:1131` only).

### 3.2 Derived component scale

| Line | HEAD `b0cb55e` = worktree | `b7f214f` (w98-era) |
|---|---|---|
| `:1226` | `{` | `const double MeshHeightCm = 2.0 * MeshAsset->GetBounds().BoxExtent.Z;` |
| `:1230` | `UE_LOG(LogGNLog, Warning,` | `const double Scale = TargetHeightCm / MeshHeightCm;` |
| `:1231` | `TEXT("[GNLog] threat mesh swap could not load %s; staying on %s"),` | `MeshComp->SetRelativeScale3D(FVector(Scale));` |
| `:1275` | `USkeletalMeshComponent* const MeshComp = GetMesh();` | — |
| `:1281-1282` | `MeshHeightCm = ...BoxExtent.Z` / `TargetHeightCm = ...GetScaledCapsuleHalfHeight()` | — |
| `:1285-1286` | `Scale = TargetHeightCm / MeshHeightCm` / `SetRelativeScale3D(FVector(Scale));` | — |

**Resolution: B (blender_grandpa_units `:1275-1296`) is right at HEAD and in the worktree. A
(AGENTS/w98 `:1226-1231`) was right at `b7f214f` and only there** — the derivation moved when
`fabf85f` (11-23 comment growth + 96→98) and `ce1fa9e` (5.9 migration) inserted lines above it.
Neither claim is "wrong"; they are two different versions. Bonus: **`design_cs03.md:322` also
cites `:1226-1231`** for the same derivation and must be updated to `:1275-1296`.

---

## 4. Version attribution of the stale AGENTS pointers

The six AGENTS §4 pointers landed exactly on `993471b` (2026-10-04 21:05, the tree the 10-05 truth
pass measured), and every one of them drifted afterwards:

| AGENTS cite | `993471b` text | HEAD real line | Worktree real line |
|---|---|---|---|
| `:1644` PlayAnim | `PlayAnim(Sequence, bLooping);` | `:1749` | `:1749` |
| `:1759` OnPerceptionUpdated | `void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)` | `:1864` | `:1864` |
| `:1787` Charge gate | `&& LastNoiseLoudness >= ChargeHearingThreshold;` | `:1892` | `:1892` |
| `:1788` Stalk gate | `const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;` | `:1893` | `:1893` |
| `:2038` PlayAnim | `PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);` | `:2170` | `:2170` |
| `:2189` charge timeout | `if (StateTimer > 12.0f)` (under `case EGNThreatState::Charge:`) | `:2352` | `:2363` |

Intermediate drift is already visible at `fabf85f`: `:1702` / `:1817` / `:2096` / `:2247`.
`GNThreat.h:226` was also correct at `993471b` (`void PlayAnim(...)` at `:226`) and is `:227` now.

---

## 5. Pointer corrections required in docs

| File | Wrong | Right (HEAD / worktree) |
|---|---|---|
| `AGENTS.md` §4, Stalk/Charge row | `GNThreat.cpp:1759`, `:1787`, `:1788` | `:1864`, `:1892`, `:1893` |
| `AGENTS.md` §4, Animation row | `GNThreat.cpp:1644`, `:2038`; `GNThreat.h:226` | `:1749`, `:2170`; `.h:227` |
| `AGENTS.md` §4, chase row | `GNThreat.cpp:2189` | `:2352` (worktree `:2363`) |
| `AGENTS.md` §4, cloth/mesh-scale row | `GNThreat.cpp:1226-1231` | `:1275-1296` |
| `design_cs03.md:322` | `GNThreat.cpp:1226-1231` (scale derivation) | `:1275-1296` |
| `design_defend.md:77` | `GNThreat.cpp:907` | `:908` |
| `docs_4_spec.md:72` | `GNThreat.cpp:1131` (v43 path) | `:1172` |
| `docs_1_outcomes.md:83` | `GNThreat.cpp:1131` / `:1150` | `:1172` / `:1191` |
| `INDEX.md` §3.2/§3.3 | attributes `:1131`/`:1150` to `blender_grandpa_units.md` | that file has no such numbers; the carriers are `docs_1_outcomes.md:83` and `docs_4_spec.md:72` |
| `INDEX.md` §3.2 | `.h:400` citing `design_cs03` | no receipt under `_staging/roadmap/` cites `.h:400`; attribution unverifiable |

Product comments that carry stale self-pointers (report only — this lane does not edit them):
- `GNThreat.cpp:877` says `(GNThreat.cpp:1281)`, but `TargetHeightCm` is `:1282`.
- `GNThreat.cpp:1245` says `(GNThreat.cpp:890)`, but `InitCapsuleSize` is `:891`.
- `GNThreat.h:78-79` says the `HearingRange` assignment is `GNThreat.cpp:907`, re-applied at `:1474`;
  actual `:908` and `:1475`.

---

## 6. Confirmed claims

1. **`GNThreat.cpp:891` = `InitCapsuleSize(44.0f, 98.0f)`** — confirmed verbatim at HEAD and in the
   worktree (`GetCapsuleComponent()->InitCapsuleSize(44.0f, 98.0f);`, → 44 r / 196 h).
   It was `:850` with `96.0f` at `993471b` and `:865` with `98.0f` at `fabf85f`.
2. **The 12.014 s charge timeout is `if (StateTimer > 12.0f)`** under
   `case EGNThreatState::Charge:` — HEAD `:2352`, worktree `:2363`. It was exactly `:2189` at
   `993471b`, which is where the AGENTS claim came from. `:2189` at HEAD is `{` inside
   `FindRetreatDestination`'s scale ladder and has nothing to do with the charge state.
3. **INDEX §3.1's "do not re-audit" set is confirmed VALID at HEAD:** `:873`, `:891`,
   `:1171-1172`, `:1187`, `:1191`; docs_verify rows 11-14 quote exactly the text on disk.

## 7. UNVERIFIED

- `GNThreat.h:400` — line content is the `GNTestAccessors` accessor-block comment, but the stated
  citer (`design_cs03`) does not cite it and no receipt in `_staging/roadmap/` does. Attribution
  UNVERIFIED; the line itself exists and is benign.
- The engine-source pointers embedded *inside* the quoted comments (`AIPerceptionTypes.h:217-234`,
  `AISense_Hearing.cpp:42/147/157`, `AIPerceptionComponent.cpp:154`) were not re-checked against
  `E:\fortnite\UE_5.9`; they are comment content, not project line pointers, and were out of scope.
- The worktree `TransitionCheck` arm is a `SABOTAGE-W9` revert fixture (`:2317`), so its gate
  expression is not a shipping-state claim; only line positions were verified there.
