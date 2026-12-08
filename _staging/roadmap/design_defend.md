# DEFEND verbs — implementation design (hide / breath / puddle-rain masking)

**Lane:** read-only design lane, measured 2026-12-07 at HEAD `b0cb55e`.
**Scope:** this file only. No `Source/`, `Content/`, `Config/`, `docs/` or git writes; no build, no editor, no UBT.
**Authorities read for this file:** `GDD.md`, `Research/DIFFICULTY_MODEL.md`, `Research/GAMEPLAY_LOOP.md`,
`docs/topic/horror-mechanics.md`, `_staging/roadmap/docs_4_spec.md`, plus the live source cited inline.
Line numbers are re-read from the working tree in this session, not inherited from a brief.

**The gap in one sentence:** the loop is `LISTEN → ASSESS → MOVE/FREEZE → DEFEND → REPEAT`
(`GDD.md:87`), and the DEFEND step has no implementation — `E` is unbound, there is no hide
state or volume, there is no breath pool (`Space` is jump), and puddle/rain masking exists only
as audio code with no gameplay caller (`_staging/roadmap/docs_4_spec.md:42-44`;
`GNCharacter.cpp:294-319`; `GNCharacter.h:181-185`; `GNCharacter.cpp:312`).

---

## 0. Decisions this lane makes (the four open conflicts, resolved)

These four are contradictions between existing documents or between document and code. Each is
resolved here with a reason; an implementer should not re-open them without new evidence.

| # | Conflict | Decision | Why |
|---|---|---|---|
| D1 | Breath pool: **two meters** (`DIFFICULTY_MODEL.md:190-204`: stamina 6 s, breath 8 s, separate) vs **one shared pool** (`GAMEPLAY_LOOP.md:548-566` §5.3: breath 1.2/s out of the sprint pool, 5.0 s hold, one bar) | **Shared pool.** | The GDD explicitly couples them: `GDD.md:92` gives the breath meter and `GDD.md:168` says «Стамина связана с дыханием». The code already has exactly one pool (`GNCharacter.h:976`), one getter (`GNCharacter.cpp:1766-1775`), one quantised broadcast (`GNCharacter.cpp:659-663`) and one Blueprint hook (`GNCharacter.h:786`) — and **no widget at all** (`GNHudWidget.h:44-51`). A second pool means a second bar for a mechanic whose failure mode ("you were heard") is already distinct from stamina's ("you cannot run"). One pool, two spends, one bar. |
| D2 | Breath loudness: `0.18` (`DIFFICULTY_MODEL.md:133`), `0.5` + a ≤300 cm distance gate (`GAMEPLAY_LOOP.md:570-578`), `1.0` forced exhale (`GAMEPLAY_LOOP.md:579`) | **Quiet breathing = `300 / HearingRange` (0.075 at the shipped 4000). Forced exhale = `0.30`.** | The engine's model is linear: audible distance is exactly `HearingRange * Loudness` (`GNThreat.h:82-92`, `AISense_Hearing.cpp:147`). `0.18` is 720 cm at 4000 — 2.4× the GDD's «если тот в 3 м» (`GDD.md:92`). A `≤300 cm` distance gate is a **proximity radar in disguise** (the meter would drain only when he is near), which UI_SPEC §1.2 forbids and `GNHudWidget.h:44-51` explains. `1.0` is a 40 m Charge trigger for one failed hold — not recoverable-in-principle (`DIFFICULTY_MODEL.md:244`). `0.30` is exactly `StalkHearingThreshold` (`GNThreat.h:50`): the failure stalks, it never charges. |
| D3 | Is hiding a defence against the proximity kill? `TransitionCheck` kills on raw distance with no perception check (`GNThreat.cpp:2299-2314`) | **Gate the proximity kill on `!Player->IsHiding()`.** | The threat is hearing-only (`GNThreat.cpp:903-956`; no sight sense configured anywhere in the module). If he cannot hear you he cannot know you are there, so a silent hidden player 2 m away must not die. Without this gate the DEFEND verb is decorative: his `StalkAcceptanceRadius` is 440 cm (`GNThreat.h:59`), wider than the kill radius, so he would walk onto every hiding spot and kill through the bush. |
| D4 | Can a player hide during a chase? | **No. `SetChaseGateOpen(true)` forces an exit (`reason=chase`).** | The GameMode emits the beat's lure noise at the player's position (`GrandpaNightGameMode.cpp:2633-2649`) to stop a silent player winning by standing still (w92 run E). A hidden player would be charged inside the hide with the lure bypassing the hide's whole rule. The chase is the GDD's sprint beat (`GDD.md:166`), not a cover beat. |

---

## 1. Current state — exactly what exists, measured

### 1.1 Input, binds, legend

| Fact | Measured value | Cite |
|---|---|---|
| `UInputAction`s created | **9** — Move, Look, Flashlight, Listen, Peek, Crouch, Sprint, Jump + Menu (built separately) | `GNCharacter.cpp:226-233` and `:318` |
| `IMC->MapKey` entries | **16** — 8 move keys + Mouse2D + F + Ctrl + Q + C + Shift + Space + Esc | `GNCharacter.cpp:274-281`, `:294-296`, `:304-305`, `:308`, `:312`, `:319` |
| `BindAction` calls | **13** | `GNCharacter.cpp:861-880` |
| Controls legend rows | **9**, one per action | `GNCharacter.cpp:373-386`; table build `:324-391` |
| `E` | **unbound.** `EKeys::E` occurs 0 times in `GNCharacter.cpp`; README §3 reserves it and strikes it through as *unbuilt, not abandoned* | `GNCharacter.h:751-754`; `README.md:1205`, `:1236-1253`; `docs/topic/horror-mechanics.md:79-86` |
| `Space` | jump: `MapKey(JumpAction, SpaceBar)`; `HandleJumpStart` calls `Jump()` unconditionally | `GNCharacter.cpp:312`, `:893-900`, `:902-908` |
| The reservation that matters | *"SpaceBar, which GAMEPLAY_LOOP.md §6.5 reserves for breath-hold **inside a HideVolume**; that volume does not exist yet, so Space is free and a later breath-hold binding must defer to bCanJump"* | `GNCharacter.h:181-185` |

So the intended path is already written down: **Space keeps working as jump everywhere except
inside a hide, where it becomes breath-hold.** No new key for breath; `E` is the only new action.

### 1.2 Stamina (the one pool)

| Quantity | Value | Cite |
|---|---|---|
| Pool | 6.0 s | `GNCharacter.h:976` |
| Recovery | 12.0 s from empty, linear, rate = pool/recovery = 0.5/s | `GNCharacter.h:982`; `GNCharacter.cpp:637-638` |
| Sprint drain | 1.0/s ("one unit is one second of sprint") | `GNCharacter.cpp:588` |
| Listen drain | 0.35/s, **no exhaustion latch** | `GNCharacter.cpp:614-630` |
| Exhaustion latch | trips only in the sprint branch; resumes at 35 % of pool | `GNCharacter.cpp:560-567`, `:608-612`; `GNCharacter.h:1298`, `:1306` |
| Broadcast | quantised to 20 steps → `OnStaminaChanged(float)`; **no implementer in the project** | `GNCharacter.cpp:659-663`; `GNCharacter.h:786`; zero Blueprint function overrides measured at `GNAudioDirector.cpp:1289-1294` |
| Read path | `GetStaminaNormalized()` (zero-safe, returns 1.0 on a zero pool) and `UGNUIStatics::GetStaminaNormalized` | `GNCharacter.cpp:1766-1775`; `GNUIStatics.h:113` |
| HUD | **nothing draws it.** `UGNHudWidget` is clock + objective only, "Deliberately absent … no stamina bar" | `GNHudWidget.h:44-51` |

### 1.3 Noise the player emits

| Emitter | Value / gate | Cite |
|---|---|---|
| Footstep | every 120 cm travelled, grounded, `GetVelocity().Size() > 40` | `GNCharacter.h:1325`; `GNCharacter.cpp:525-535` |
| Gait ladder | crouch `0.55 × 0.45 = 0.2475`; walk `0.55`; sprint `0.55 × 3.0 = 1.65`; one function for getter and emit path | `GNCharacter.cpp:1777-1802`, `:2263-2264`; `GNCharacter.h:1328`, `:1332`, `:987` |
| Landing | `0.9`, via `MakeNoiseForAI` from `Landed()` | `GNCharacter.h:1353`; `GNCharacter.cpp:984-987` |
| Dying torch | `0.35` every 1.5 s (unreachable in a 360 s night at 480 s capacity, documented) | `GNCharacter.h:945`, `:952`; `GNCharacter.cpp:2206-2208` |
| Chase lure | `ChaseLureReachCm / Threat->HearingRange`, emitted at the player's position | `GNCharacter.cpp:2299-2307`; `GrandpaNightGameMode.cpp:2633-2649` |
| All of it | `UAISense_Hearing::ReportNoiseEvent` — exactly one owner | `GNCharacter.cpp:2291`, `:2296` |

### 1.4 What GNThreat actually perceives

| Fact | Cite |
|---|---|
| **Hearing only.** `UAISenseConfig_Hearing` is created, configured, and re-applied in `BeginPlay`; **no sight config exists anywhere in the module** | `GNThreat.cpp:903-956`, `:1475-1490` |
| Linear model: audible = `HearingRange * Loudness` | `GNThreat.h:82-92`; `GNThreat.cpp:907`, `:1475` |
| `HearingRange` default **4000** | `GNThreat.h:99` |
| `StalkHearingThreshold = 0.30`, `ChargeHearingThreshold = 0.75`, `bChargeOnLoudNoise = true` | `GNThreat.h:50`, `:66`, `:75` |
| Every sensed noise refreshes `LastKnownNoiseLocation`/`LastNoiseLoudness`; **only promotion is threshold-gated** | `GNThreat.cpp:1881-1884`, gates `:1891-1906` |
| Proximity kill: raw distance ≤ `AttackDistance = 220`, in Wander/Stalk/Charge, **no perception test** | `GNThreat.h:103`; `GNThreat.cpp:2299-2314` |
| Flashlight dilemma reads the player's state directly, not a sense | `GNThreat.cpp:2220-2297` |

### 1.5 Surfaces, puddles, rain (audio exists; gameplay does not)

| Fact | Cite |
|---|---|
| 3 surfaces × 6 variants = **18 files**: WetConcrete / Gravel / MetalGrate | `GNAudioDirector.cpp:302-311`; `GNAudioDirector.h:241-249` |
| `WetAsphalt`, `WoodPlank`, `StandingWater` **have no file set** (`MANIFEST.md §7`) | `GNAudioDirector.cpp:1137-1141`, `:1486-1490` |
| Puddle is a **sublimation**: WetConcrete + documented wet transform, always logged | `GNAudioDirector.cpp:1151-1162` |
| `FGNStepContext` carries `bInPuddle` / `PuddleStrength` (0..1) | `GNAudioDirector.h:384-423` |
| The shipping footstep emitter **leaves the puddle fields false on purpose** — no code can say whether the pawn is wading | `GNAudioDirector.cpp:1394-1408` |
| Surface is resolved by a downward `ECC_Visibility` trace + physical material | `GNAudioDirector.cpp:1433-1482` |
| **No puddle asset exists**: `Content/**/*Puddle*` = 0 files (measured this session) | Glob |
| Rain beds exist (`Rain_Bed_Medium`, `Rain_Bed_Heavy`) but there is **no getter** for rain level, and the mix is threat-state-driven | `GNAudioDirector.cpp:296-297`, `:597-663`; no `GetRain*`/`GetChannel*` in `GNAudioDirector.h` |
| Gameplay "puddle"/"rain masking" code | **none** — the only hits are the audio files and tests (`GNAudioDirector.cpp:1398-1407` says so and is correct) |

### 1.6 Placement assets that already exist

| Level | Candidate hide geometry | Cite |
|---|---|---|
| Park | `SM_Gazebo`, `SM_Carousel` (both placed, `StaticMeshActor_8/9`); **64 shrub-family actors** measured: `SM_ParkShrub` 34, `SM_Park_ShrubA` 10, `ShrubB` 11, `ShrubC` 6, `ShrubD` 3 (153 vegetation total) | `_staging/build/art_pass_park_v2.py:152-153`; census `_staging/park_census.json` (`vegetation_count 153`, counted this session); shrub plan `_staging/build/art_pass_park.py:807-819`, `SHRUB_COUNT 34` `:849` |
| Factory | `SM_FactoryShelf_v2` (800 × 200 × 600 cm) and `SM_FactoryMachine_v2`; **no cabinet, locker or table mesh exists** (10 meshes under `Content/Art/Factory/`, measured) | `_staging/build/author_factory_materials.py:191`; Glob |
| Home | `SM_Home_Table` (76.19 cm tall), `SM_Home_Bed`, `SM_Home_Stove`, `SM_Home_Radiator` | `_staging/build/build_home_umap.py:49`, `:582` |
| Tower | no enclosed prop. Nearest candidates `SM_Tower_CableDrum`, `SM_Tower_PumpHall`; suitability **UNVERIFIED** | Glob `Content/Art/Tower/*.uasset` |

The park census stores empty `loc` arrays for vegetation and lamps (`_staging/park_census.json`),
so **exact transforms for volume placement are UNVERIFIED** and must come from an editor census.

---

## 2. Hide design

### 2.1 `AGNHideVolume` — new actor, new files

```cpp
// Source/GrandpaNight/Hide/GNHideVolume.h   (new)
UCLASS()
class GRANDPANIGHT_API AGNHideVolume : public AActor
{
    GENERATED_BODY()
public:
    AGNHideVolume();

    /** Box the player capsule must overlap to be offered the hide. */
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
    TObjectPtr<UBoxComponent> Bounds;

    /** Log identity and the ledger a placement script prints. */
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
    FName HideId;

    /** How far the eye drops while hidden, composed onto the rest pose.
     *  55 cm: the capsule is 164 cm (`GNCharacter.cpp:42` InitCapsuleSize(34, 82)),
     *  and a crouched eye in cover reads as "inside", not "standing behind". */
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Hide")
    float CameraDropCm = 55.0f;

protected:
    virtual void BeginPlay() override;

    UFUNCTION()
    void OnBeginOverlap(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp,
        int32 OtherBodyIndex, bool bFromSweep, const FHitResult& Sweep);

    UFUNCTION()
    void OnEndOverlap(UPrimitiveComponent* Overlapped, AActor* Other, UPrimitiveComponent* OtherComp,
        int32 OtherBodyIndex);
};
```

Construction (`GNHideVolume.cpp`):
- `Bounds = CreateDefaultSubobject<UBoxComponent>(TEXT("Bounds")); SetRootComponent(Bounds);`
- `Bounds->SetBoxExtent(FVector(90, 90, 110))` (default; per-instance override is expected),
  `SetCollisionEnabled(ECollisionEnabled::QueryOnly)`,
  `SetCollisionObjectType(ECC_WorldDynamic)`,
  `SetCollisionResponseToAllChannels(ECR_Ignore)`,
  `SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap)`,
  `SetGenerateOverlapEvents(true)`.
- `SetActorEnableCollision(true)`, `PrimaryActorTick.bCanEverTick = false`.
- BeginPlay: `Bounds->OnComponentBeginOverlap.AddDynamic(this, &AGNHideVolume::OnBeginOverlap);`
  same for End. **Why BeginPlay and not the constructor**: dynamic delegates need a live world;
  the constructor runs on the CDO.
- Overlap handlers: `if (AGNCharacter* C = Cast<AGNCharacter>(Other)) { C->RegisterHideVolume(this); }`
  (and the End counterpart). No state on the volume itself — one owner, on the character.

The actor is deliberately **placeable and C++-spawnable** (no `.uasset` required), the same
constraint that decided `AGNVerbDriver`'s shape (`GNVerbDriver.h:72-75`).

### 2.2 Hide state on `AGNCharacter`

**Header additions** (mirror the `bPeeking`/`bListening` shape at `GNCharacter.h:235-239`,
`GNCharacter.h:739-764`):

```cpp
// --- Input ---
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Input")
TObjectPtr<UInputAction> HideAction;            // GNIA_Hide, E

// --- Hide, read side ---
UFUNCTION(BlueprintPure, Category = "Grandpa|Hide") bool IsHiding() const { return bHiding; }
UFUNCTION(BlueprintPure, Category = "Grandpa|Hide") bool HasHideVolumeInRange() const;
UFUNCTION(BlueprintPure, Category = "Grandpa|Hide") float GetHideElapsedSeconds() const { return HideElapsed; }

// --- Hide, state ---
void RegisterHideVolume(AGNHideVolume* Volume);     // overlap enter
void UnregisterHideVolume(AGNHideVolume* Volume);   // overlap leave
UFUNCTION(BlueprintCallable, Category = "Grandpa|Hide") void SetHiding(bool bActive);
/** Forced release with a machine-readable reason token; used by death and chase-start. */
void ForceExitHide(FName Reason);

UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Hide") void OnHidingChanged(bool bIsHiding);
```

**Private state:** `TArray<TWeakObjectPtr<AGNHideVolume>> HideVolumesInRange;`
`TWeakObjectPtr<AGNHideVolume> CurrentHideVolume;` `bool bHiding = false;`
`float HideElapsed = 0.0f;` `float HideBlend = 0.0f;`
`float HideEngageSeconds = 0.25f; float HideReleaseSeconds = 0.35f;`

**`SetHiding(true)` — refusal table, each refusal a distinct `[GNLog]` line and a no-op**
(the `SetPeeking` pattern at `GNCharacter.cpp:1568-1610`):

| Refusal | Token | Condition |
|---|---|---|
| dead | `reason=dead` | `bDead` |
| no volume | `reason=no-volume` | `HideVolumesInRange` empty |
| chase | `reason=chase` | `bChaseGateOpen` |
| volume lost | `reason=volume-lost` | chosen volume invalid/destroyed |

On success: `bHiding = true; HideElapsed = 0; CurrentHideVolume = best;`
`GetMovementComponent()->StopMovementImmediately();` (same call listen/peek use,
`GNCharacter.cpp:1535-1538`, `:1629-1632`); end peek (`SetPeeking(false)`) and drop a held
sprint (`bSprintHeld = false`) exactly as `SetListening` does (`GNCharacter.cpp:1517-1532`,
`:1688-1700`); **force the torch off** (`SetFlashlight(false)`, which notifies the GameMode —
`GNCharacter.cpp:1467-1473`); log `[GNLog] hide enter volume=%s loc=%s`; fire `OnHidingChanged(true)`.

**`SetHiding(false)` / `ForceExitHide(reason)`:** clear `bHoldingBreath` (a voluntary release is
**silent** — no penalty noise), clear the volume, log
`[GNLog] hide exit reason=%s held=%.2fs stamina=%.2f`, fire `OnHidingChanged(false)`.
Exit reasons: `toggle`, `left-volume` (EndOverlap of the current volume), `death`, `chase`,
`volume-lost`.

**While hidden, these handlers change:**

| Handler | Change | Cite |
|---|---|---|
| `HandleMove` (`GNCharacter.cpp:1323`) | early-return when `bHiding` (no pending input). The body is anchored; look is free. | — |
| `ApplySprintGait` (`:698-752`) | want-test gains `&& !bHiding`; reason string gains `hiding` | `:700-705`, `:741-747` |
| `HandleJumpStart` (`:893-900`) | `if (bHiding) { SetHoldingBreath(true); return; }` — the header's own option-iii deferral (`GNCharacter.h:181-185`). `HandleJumpEnd` calls `StopJumping()` only when not holding. | — |
| `SetFlashlight(true)` | refused `reason=hiding`; a light in a hiding spot defeats the verb | `GNCharacter.cpp:1467-1487` |
| `SetPeeking(true)` | refused `reason=hiding` (peek needs the torch, which is forced off — same cause-first ordering as the listen refusal at `:1579-1584`) | — |
| `SetListening(true)` | **allowed**; listening does not end the hide. If breath-hold starts while listening, `SetListening(false)` — holding breath is the deeper freeze and two drains must not stack (see §3.3) | — |
| `Crouch` | allowed; no effect (the body is already anchored) | — |
| `TriggerDeath` (`:2309-2368`) | direct assignment `bHiding=false; bHoldingBreath=false;` + fire both hooks, exactly the pattern used for peek/listen at `:2327-2342` — the setters early-return on `bDead` | — |

**Camera:** add `HideBlend` to `UpdateAbilities`/`UpdateCameraForAbilities` (`:754-851`) with the
same `FInterpConstantTo` reciprocal-duration blend used by listen and peek (`:791-807`), composed
into the location:

```cpp
const FVector ComposedLocation = BaseCameraRelativeLocation
    + FVector(0.0f, PeekLeanDistance * PeekBlend, 0.0f)
    + FVector(0.0f, 0.0f, -CurrentHideCameraDropCm * HideBlend);
```

The three effects write three different axes/components, so they compose without arbitration —
the argument already written for listen-vs-peek at `:819-823`.

### 2.3 What the threat must NOT perceive while hidden

The threat is hearing-only (`GNThreat.cpp:903-956`), so "hidden" means **not heard**, plus one
explicit kill gate:

1. **Footsteps:** the Tick gate already requires movement (`GNCharacter.cpp:525-535`); the hide
   anchors the body, so no steps fire. Belt-and-braces: add `&& !bHiding` to the gate so a physics
   shove or a future verb cannot emit a step from cover.
2. **Landing:** suppress in `Landed()` (`:984-987`) while hidden. A hidden body cannot jump
   (Space is breath), but a fall into a volume would otherwise emit `0.9`.
3. **Dying torch:** unreachable (the torch is forced off on entry and refused back on). Gate it
   anyway at `:2206-2208`; the cost is one bool and the failure would be silent.
4. **Breathing:** the only emitter while hidden — §3.
5. **Proximity kill:** `TransitionCheck`'s `bCanKillByProximity` gains `&& !Player->IsHiding()`
   at `GNThreat.cpp:2304-2307`. The flashlight lethal path is moot (torch off) but keep its
   `Player->IsFlashlightOn()` guard as the single entry condition.
6. **The chase lure is NOT suppressed by the hide.** It is the beat's tool
   (`GrandpaNightGameMode.cpp:2633-2649`) and suppressing it would make the beat toothless. D4
   resolves the interaction by forcing exit when the chase opens.

**What he still does:** a noise inside the hide (breath, exhale) still refreshes
`LastKnownNoiseLocation` at any loudness (`GNThreat.cpp:1881-1884`) and still promotes at the
gates (`:1891-1906`); a Stalking threat still creeps to that point (`StalkAcceptanceRadius`
440 cm, `GNThreat.h:59`) and stands there — he does not kill a silent hidden player, which is the
DEFEND verb working.

### 2.4 Exit-on-damage / forced exit

There is **no damage system**: the only "damage" is death (`TriggerDeath`, `GNCharacter.cpp:2309`).
So:

- **Death** → cleanup in `TriggerDeath` (§2.2), reason `death`.
- **Chase opens** → `SetChaseGateOpen(true)` in `AGNCharacter` (`:1679-1729`) calls
  `ForceExitHide(TEXT("chase"))` before setting `bChaseGateOpen` (the GameMode is the only caller
  of the opening edge: `GrandpaNightGameMode.cpp:2593`).
- **Volume destroyed / level transition** → EndOverlap or `IsValid(CurrentHideVolume)` check in
  Tick → `volume-lost`.
- **Voluntary** → E again, `toggle`.

### 2.5 Placement plan per level

The volumes are authored content; the *rule* is one volume per hiding spot, box sized to the prop,
bottom at floor level. Counts below are the minimum for a first pass; exact transforms are an
editor-lane deliverable (census first, save after).

| Level | Volumes | Where | Evidence status |
|---|---:|---|---|
| `L_ParkNight` | ≥ 6 | gazebo ×1, carousel ×1, 4 of the 64 shrub-family actors | Assets and actor counts measured (§1.6). Individual shrub size/suitability **UNVERIFIED** — needs a render gate (`AGENTS.md` §4.1). |
| `L_FactoryNight` | ≥ 4 | behind `SM_FactoryShelf_v2` ×3, beside `SM_FactoryMachine_v2` ×1 | Shelf dimensions measured; placements **UNVERIFIED**. GDD's cabinets/tables do not exist as meshes — content gap, not a design gap. |
| `L_HomeDawn` | ≥ 2 | under `SM_Home_Table`, beside `SM_Home_Stove` | Table height measured (76.19 cm); placements **UNVERIFIED**. |
| `L_TowerNight` | **0 in v1** | — | No enclosed prop exists; the tower is the vertical chase level (`GDD.md:167`, CHASE_2) and a hide would compete with the beat. Revisit only if the tower stops being a chase map. |

A volume with no visible occluder is unfair (the player cannot know it exists); every volume must
be paired with a prop that reads as cover in the render gate.

---

## 3. Breath design

### 3.1 The pool — shared, with the drain value from `GAMEPLAY_LOOP.md` §5.3

- **Pool:** the existing `Stamina` (`GNCharacter.h:976`, 6.0 s).
- **Drain:** `BreathStaminaDrainRate = 1.2f` per second while `bHoldingBreath`
  (`GAMEPLAY_LOOP.md:550-564`). From full: **5.0 s of hold** (`6.0 / 1.2`), which also reconciles
  `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4's 5.0 s (`GAMEPLAY_LOOP.md:562`).
- **Recovery:** the existing 12 s linear, 0.5/s (`GNCharacter.cpp:637-638`).
- **Arbitration:** add a fourth claimant to `UpdateSprint` (`:575-639`), in this order:
  `bSprintActive` (1.0/s) → `bHoldingBreath` (1.2/s) → `bListening` (0.35/s) → recovery.
  Sprint and breath cannot both be true because a chase forces the hide open (D4). Breath and
  listen cannot both drain: starting a hold calls `SetListening(false)`.
- **No exhaustion latch for breath.** The listen branch deliberately does not latch
  (`GNCharacter.cpp:616-630`) for exactly this reason; a breath-empty must not silently disable
  sprint for a whole chase through `bStaminaExhausted`.
- **Minimum to start a hold:** `MinBreathToHoldSeconds = 0.6f` (10 % of pool) — prevents the
  stutter-hold exploit (hold 0.05 s, release, repeat) that would otherwise make the meter free.

### 3.2 Space deferral — no new action, no new key

`HandleJumpStart` (`GNCharacter.cpp:893-900`) becomes:

```cpp
if (bDead) return;
if (bHiding) { SetHoldingBreath(true); return; }   // GAMEPLAY_LOOP §6.5 option iii, via GNCharacter.h:181-185
Jump();
```

`HandleJumpEnd` (`:902-908`) calls `StopJumping()` only when `!bHoldingBreath`. Result: Space is
jump everywhere in the base game and inside a hide is breath-hold — the exact deferral the header
promised. **The action count is unaffected by breath.**

`SetHoldingBreath(bool)`:
- start: requires `bHiding && Stamina >= MinBreathToHoldSeconds && !bDead`; `SetListening(false)`;
  computes and latches `HideBreathLoudness` for this hold (§3.3); logs
  `[GNLog] breath hold start stamina=%.2f/%.2f drain=%.2f/s buys=%.1fs`;
  fires `OnBreathHoldChanged(true)`.
- voluntary release: silent, fires the hook, logs the held duration.
- forced release (pool reached 0 while holding): `bHoldingBreath=false`,
  `BreathNoiseCount++`, `LastBreathNoiseLoudness = ExhaleNoiseLoudness`,
  `MakeNoiseForAI(ExhaleNoiseLoudness, GetActorLocation())`, `BreathRecoveryLock = 2.0f`,
  log `[GNLog] breath forced exhale loudness=%.3f`; hook fired.

### 3.3 The 3 m audibility rule — derived, not typed

The GDD: «В укрытии дыхание Игната слышно Деду, если тот в 3 м» (`GDD.md:92`). The engine's
model is linear (`GNThreat.h:82-92`), so the emitted loudness that makes that sentence true is:

```
HideBreathLoudness = HideBreathAudibleCm / Threat->HearingRange
                   = 300 / 4000 = 0.075   at the shipped default
```

- `HideBreathAudibleCm = 300.0f` is the GDD's number, not a tuned one.
- The value must be derived from the **live threat**, not the CDO: `BP_Threat` may override
  `HearingRange` (the warning about CDO staleness is already written at
  `GNVerbDriver.h:455-459`). Mirror the chase-lure pattern, which reads `Threat->HearingRange`
  live at beat start (`GrandpaNightGameMode.cpp:2645`): add
  `AGrandpaNightGameMode::GetHideBreathLoudness()` returning
  `HideBreathAudibleCm / FMath::Max(Threat->HearingRange, KINDA_SMALL_NUMBER)`, and have
  `SetHoldingBreath(true)` latch it once per hold (log it).
- **0.075 is below `StalkHearingThreshold` 0.30**, so a Wanderer tracks the position but does not
  promote (`GNThreat.cpp:1881-1906`); a Stalker creeps to it. That is the intended pressure:
  breathing refreshes his fix, it does not start a hunt.
- **Emission cadence:** while `bHiding && !bHoldingBreath`, every
  `BreathNoiseIntervalSeconds = 1.0f` via `MakeNoiseForAI` (`GNCharacter.cpp:2294-2297`).
  Add the public counters `GetBreathNoiseCount()` and `GetLastBreathNoiseLoudness()` — the same
  "read what the pawn was actually asked to report" seam as `LastChaseNoiseLoudness`
  (`GNCharacter.h:711-725`), and the pattern w93 proved necessary: a test that recomputes the
  formula from the same inputs cannot catch a hardcoded literal.
- **This refutes the two upstream values.** `0.18` (`DIFFICULTY_MODEL.md:133`) is 720 cm at 4000;
  `0.5` (`GAMEPLAY_LOOP.md:578`) is 2000 cm, and its ≤300 cm distance gate makes the meter a
  proximity readout. Both are replaced by the derivation above.

**Forced exhale loudness = 0.30**, exactly `StalkHearingThreshold` (`GNThreat.h:50`): the failure
stalks, it never charges, so it is recoverable-in-principle (`DIFFICULTY_MODEL.md:244`).
`GAMEPLAY_LOOP.md:579`'s `1.0` would be a 40 m Charge trigger for one failed hold — rejected.
The 2.0 s `BreathRecoveryLock` is the failure's real cost and comes from the same paragraph.

### 3.4 HUD — one bar, two skins; today no bar exists

- **No second meter, no second widget** (`GAMEPLAY_LOOP.md:581-593`). The breath value *is*
  `GetStaminaNormalized()` (`GNCharacter.cpp:1766-1775`) — do not add a duplicate getter.
- **Surface:** `UGNHudWidget` (`Source/GrandpaNight/GNHudWidget.h`) builds its own tree in C++
  (`:23-28`, `BuildWidgetTree` `:149-151`) and already ticks a pull in `NativeTick` (`:32-34`,
  `:65-67`). Add a bottom-centre bar (320 × 8 px, no numerals — UI_SPEC §1.2 per `:20-21`):
  a `UProgressBar` created in `BuildWidgetTree`, plus `UpdateStaminaBar()` in `NativeTick`.
  Value from `UGNUIStatics::GetStaminaNormalized(this)` (already zero-safe, `GNUIStatics.h:113`);
  visibility from a new `UGNUIStatics::IsHiding(WorldContext)` plus the existing
  `AGNCharacter::IsChaseActive()` (`GNCharacter.h:579`).
- **Hidden when** neither a chase nor a hide is active: the bar must not advertise sprint in the
  base loop (`GDD.md:166`; `GAMEPLAY_LOOP.md:591`).
- **Colour:** >0.5 bone-white, 0.2–0.5 amber, <0.2 red; while holding breath and <0.2, pulse at
  2 Hz (`GAMEPLAY_LOOP.md:590`). No numbers (`GNHudWidget.h:20-21`).
- **This is the largest scope item in the design.** The stamina bar does not exist at all
  (`GNHudWidget.h:44-51`; `OnStaminaChanged` has no implementer), so the DEFEND lane must ship
  the bar or the breath meter has no surface. It also needs the §4.1 render gate, not just field
  assertions.

---

## 4. Puddle / rain masking design

### 4.1 Detecting the surface under the player

**A physical-material trace cannot see puddles.** The project has exactly one physical-material
slot per surface and no water slot: `EGNSurfaceSlot` is Default/WetConcrete/Gravel/MetalGrate
(`GNPhysicalMaterialAuthor.h:97-110`), and `SurfaceTypeToFootstepSurface` collapses an unknown
material to WetConcrete (`GNAudioDirector.cpp:1484-1490`). The existing trace
(`ResolveFootstepSurface`, `:1433-1482`) is therefore correct for the *audio surface* and useless
for *wading*.

So: **`AGNPuddleVolume : AActor`** (new files, same shape as `AGNHideVolume`):

- `UBoxComponent` root, overlap `ECC_Pawn` only, same profile as §2.1.
- `PuddleStrength` 0..1 (ClampMin 0, ClampMax 1) — depth, authored per spot.
- Begin/End overlap → `AGNCharacter::RegisterPuddleVolume/UnregisterPuddleVolume`.
- Character keeps `TArray<TWeakObjectPtr<AGNPuddleVolume>> PuddleVolumesInRange` and exposes
  `float GetPuddleStrength()` = max over overlapping volumes, `bool IsInPuddle()`.
- **Visual requirement:** no puddle asset exists (`Content/**/*Puddle*` = 0, measured). A volume
  with no visible puddle is unfair. Author a decal/plane material (`M_Puddle` + MI over the wet
  materials from `_staging/build/setup_rain.py`) and place it with every volume. This is a content
  dependency, not an optional polish item.

### 4.2 Loudness scaling — one function, two multipliers

The project's rule is that the getter and the emit path share one function
(`GNCharacter.h:622-626`); extend `ComputeGaitLoudness` (`GNCharacter.cpp:1777-1793`) — do not
add a second ladder.

```
emitted = ComputeGaitLoudness(base, crouchMult, sprintMult, sprinting, crouched)
        * RainMaskingFactor
        * (IsInPuddle() ? PuddleNoiseMultiplier : 1.0)
```

Proposed values: `RainMaskingFactor = 0.75` (the Normal column of `DIFFICULTY_MODEL.md:221`),
`PuddleNoiseMultiplier = 1.75`. At the shipped gaits (`GNCharacter.h:1328`, `:1332`, `:987`) and
gates (`GNThreat.h:50`, `:66`):

| Gait | Dry, no rain | Rain 0.75 | Rain + puddle 1.75 | Gate result |
|---|---:|---:|---:|---|
| Crouch | 0.2475 | 0.1856 | **0.3248** | silent → silent → **Stalk** |
| Walk | 0.5500 | 0.4125 | 0.7219 | Stalk → Stalk → Stalk (0.028 below Charge) |
| Sprint | 1.6500 | 1.2375 | 2.1656 | Charge → Charge → Charge |

This is the GDD's sentence made mechanical: *rain masks footsteps, your own puddle rings*
(`GDD.md:90`). Crouching is silent on dry ground even in rain, but a puddle betrays a crouch;
walking betrays you anywhere; sprinting is always a Charge.

**Two tight margins are load-bearing and must be asserted as ordering, not literals:**
walk+puddle sits 0.028 below `ChargeHearingThreshold`, crouch+puddle 0.025 above
`StalkHearingThreshold`. Retuning any of the three inputs re-runs the test
(`GNCharacter.h:613-626`'s argument, applied).

**What rain masking does NOT scale:** breath/exhale (close-field inside the hide, and the GDD's
3 m rule is the point) and the dying torch (`GNCharacter.cpp:2206-2208`, an electrical whine at
arm's length). It DOES scale the landing (`0.9 × 0.75 = 0.675`, still Stalk not Charge) — rain
covers an impact too.

### 4.3 Where `RainMaskingFactor` lives

**One owner: `AGrandpaNightGameMode`.** A `UPROPERTY(EditAnywhere)` `RainMaskingFactor = 0.75f`,
pushed to the character at night start (or read through a getter when a step is emitted). A future
difficulty preset writes the same property — the four values in `DIFFICULTY_MODEL.md:221` are
0.60/0.75/0.85/0.95.

Rejected alternatives:
- **Read the audio director's rain bed clip name** (`Rain_Bed_Medium`/`Heavy`,
  `GNAudioDirector.cpp:296-297`, mixed at `:641-663`). It couples a gameplay number to an asset
  id, and the bed is threat-state-driven, so masking would change mid-hunt with no design reason.
- **A CVar.** A second owner; the project's rule against two owners of one number
  (`GNCharacter.cpp:2272-2278`) applies.
- **A distance/occlusion model.** The engine's hearing is linear and has no occlusion
  (`GNThreat.h:82-92`); inventing one in the character would be a second hearing model.

### 4.4 Feeding the audio side (the existing puddle transform becomes live)

`UGNAudioDirector::EmitPlayerFootsteps` currently builds `FGNStepContext` and explicitly leaves
`bInPuddle`/`PuddleStrength` at their defaults because nothing can say whether the pawn is wading
(`GNAudioDirector.cpp:1394-1408`). Replace that block with reads off the same pawn:

```cpp
Context.bInPuddle = Character->IsInPuddle();
Context.PuddleStrength = Character->GetPuddleStrength();
```

Everything downstream already exists and is tested: the wet transform and its mandatory
`reason=no-StandingWater-set` log (`:1151-1162`), `PlayPuddleSplash` (`GNAudioDirector.h:626-627`),
and the 18-file surface matrix (`:302-311`). No new clips are needed; the 18/75 coverage is a
content gap, and the log keeps it visible.

**One cadence, two consumers.** The character emits the *danger* noise and the director plays the
*sound*, both from the same puddle state and both at the 120 cm cadence (`GNCharacter.cpp:529`;
`GNAudioDirector.cpp:1301-1308` documents the duplication). They must read the same getter, or the
sound and the danger disagree — the exact class of defect the director's own comment warns about.

---

## 5. File-by-file change list

### New files

| File | Contents |
|---|---|
| `Source/GrandpaNight/Hide/GNHideVolume.h/.cpp` | `AGNHideVolume` per §2.1: box root, overlap handlers, `HideId`, `CameraDropCm`, no tick, logs enter/leave. |
| `Source/GrandpaNight/Hide/GNPuddleVolume.h/.cpp` | `AGNPuddleVolume` per §4.1: box root, overlap handlers, `PuddleStrength`, `PuddleId`. |
| `Source/GrandpaNight/Tests/GNDefendTests.cpp` | Character-side arithmetic: hide refusals, Space deferral, pool arbitration, loudness ladder (§6). |
| `Source/GrandpaNight/Tests/GNHideThreatTests.cpp` | Threat-side gate: proximity kill vs `IsHiding` (§6). Uses the existing `FScopedTestWorld` and `FGNGameModeTestAccessor` (`GNTestAccessors.h:131-196`). |
| `_staging/build/author_defend_volumes.py` | Editor-lane placement script: spawns `AGNHideVolume`/`AGNPuddleVolume` at authored transforms per level, saves each `.umap`, prints a census of placed volumes. Precedent: `art_pass_park_v2.py` / `build_home_umap.py` placement style. |

### Edited files

| File | Change |
|---|---|
| `Source/GrandpaNight/Character/GNCharacter.h` | `HideAction`; hide/puddle/breath state, getters, setters, hooks; `BreathStaminaDrainRate`, `ExhaleNoiseLoudness`, `BreathNoiseIntervalSeconds`, `MinBreathToHoldSeconds`, `BreathRecoveryLockSeconds`, `RainMaskingFactor`, `PuddleNoiseMultiplier`, `HideBreathAudibleCm`; counters `BreathNoiseCount`/`LastBreathNoiseLoudness`. |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | 10th action at `:226-233`/`:318`; `MapKey(HideAction, EKeys::E)` (17th entry); `BindAction` Started at `:861-880` (14th); `HandleHideToggle`; `HandleJumpStart` deferral `:893-900`; hide/puddle registration + `SetHiding`/`ForceExitHide`/`SetHoldingBreath`; `ApplySprintGait` `!bHiding` `:698-752`; pool arbitration in `UpdateSprint` `:575-639`; `UpdateAbilities`/`UpdateCameraForAbilities` hide blend `:754-851`; footstep/landing/torch noise gates `:525-535`, `:984-987`, `:2206-2208`; `ComputeGaitLoudness` multipliers `:1777-1793`; `TriggerDeath` cleanup `:2327-2342`; `SetChaseGateOpen` forced exit `:1679-1729`; control legend row `:373-386`. |
| `Source/GrandpaNight/GNThreat.cpp` | Proximity-kill gate `&& !Player->IsHiding()` at `:2304-2307`. One line plus a comment naming D3. |
| `Source/GrandpaNight/GNHudWidget.h/.cpp` | One stamina/breath bar: member, `BuildWidgetTree`, `UpdateStaminaBar` in `NativeTick`, visibility rule. Two skins, no second widget. |
| `Source/GrandpaNight/GNUIStatics.h/.cpp` | `IsHiding(WorldContext)` and `GetPuddleStrength(WorldContext)` for the HUD/prototype; `GetStaminaNormalized` is reused unchanged. |
| `Source/GrandpaNight/GrandpaNightGameMode.h/.cpp` | `RainMaskingFactor` property + push; `GetHideBreathLoudness()` deriving `300 / Threat->HearingRange` (pattern: `:2633-2649`). Push after threat adoption/spawn (`:1002-1047`). |
| `Source/GrandpaNight/GNAudioDirector.cpp` | Feed `bInPuddle`/`PuddleStrength` from the character at `:1394-1407`; delete the "left at defaults ON PURPOSE" block and replace it with the measured sentence. |
| `Source/GrandpaNight/GNVerbDriver.h/.cpp` | **Recommended, separable:** add `Hide`, `Unhide`, `HoldBreath`, `ReleaseBreath` to `EGNVerbDriverVerb` (`:302-328`), `ChannelCount` 6→8 (`:1008`), `ChannelOf`/`IsHoldVerb`/`OppositeOf`/`ReadBackState`/`ResolveExpectedLoudness`. This is the harness that makes an unattended PIE night exercise the DEFEND verbs at all — the reason the driver exists (`GNVerbDriver.h:1-27`). |
| `README.md` §3 | Un-strike the E row (docs lane, not this one) — the row is an authority the tests cite (`GNFearToolsTests.cpp:1894-1895`). |

### Build-order constraint (one editor lane)

1. **C++ + tests.** New classes and all edits compile; suite green. No editor.
2. **Editor lane (the only one in the wave).** Run `author_defend_volumes.py`: census first,
   place volumes, save each `.umap`, commit. Do not build while the editor is open — UBT fails in
   under a second on the Live Coding mutex (`rebuild_and_launch.ps1` is the order: kill → build →
   relaunch).
3. **Suite + packaged proof.** `run_suite.ps1` in both populations; then a packaged/PIE night with
   real input (hide → hear him pass → exhale → he stalks) because overlap events and the hearing
   pipeline are not provable headless (§7).
4. **Render gate.** The breath bar and a hide spot each need a frame read with native vision
   (`AGENTS.md` §4.1) — a field assertion cannot see a bar that never draws.

---

## 6. Tests to add

Test names follow the project's `<Root>.<Area>.<Behaviour>` convention. Each row states the
**sabotage** that must turn it red — a test that cannot fail on the broken code is not a test
(`AGENTS.md` §3 trap 5; `known-false-claims.md` §42).

### 6.1 `GNDefendTests.cpp` (character arithmetic, headless)

| Test | Asserts | Sabotage that must turn it red |
|---|---|---|
| `Hide.RefusedWithNoVolume` | `SetHiding(true)` with an empty registry leaves `IsHiding()==false` and logs `reason=no-volume` | delete the registry-empty guard → state flips true |
| `Hide.EnterForcesTheTorchOffAndRefusesItBackOn` | entering with the torch on leaves `IsFlashlightOn()==false`; `SetFlashlight(true)` while hidden stays false | delete the `SetFlashlight(false)` on entry, or the `reason=hiding` refusal |
| `Hide.AnchorsMovement` | drive `HandleMove` via `FGNCharacterTestAccessor` (`GNTestAccessors.h:125-128`) while hidden; the pending input vector is zero | remove the `bHiding` early-return in `HandleMove` |
| `Hide.SprintIsRefused` | with `bChaseGateOpen` true and Shift held, `IsChaseSprintActive()==false` while hidden | remove `&& !bHiding` from `ApplySprintGait` |
| `Hide.SpaceHoldsBreathInsteadOfJumping` | `HandleJumpStart` while hidden sets `IsHoldingBreath()` and leaves `bPressedJump==false`; outside a hide it jumps | restore the unconditional `Jump()` |
| `Hide.DeathClearsTheState` | `TriggerDeath` while hidden clears hide **and** breath and fires both hooks | remove the direct-assignment cleanup in `TriggerDeath` |
| `Breath.PoolIsTheStaminaPool` | holding drains at `BreathStaminaDrainRate` from `GetSprintStaminaPoolSeconds()`; 6.0/1.2 = 5.0 s of hold | change the drain to 1.0 and the expected 5.0 s assertion fails |
| `Breath.ForcedExhaleIsExactlyTheStalkThreshold` | at pool 0 the forced exhale emits `StalkHearingThreshold` (read off `GNThreat`'s CDO), not a literal | hardcode 0.30 in the character and move the threshold → mismatch |
| `Breath.LoudnessIsDerivedFromTheThreatRange` | the latched `HideBreathLoudness` equals `300 / HearingRange`; run it with a range of 4000 and 1000 | replace the derivation with `0.075f` → the 1000 case fails |
| `Breath.QuietBreathingDoesNotPromoteAWanderer` | deliver `HideBreathLoudness` through `FGNThreatTestAccessor::ReportNoise` (`GNTestAccessors.h:245-252`); state stays `Wander`; then deliver `0.30` and it becomes `Stalk` | raise the quiet value above the threshold |
| `Breath.ReleaseIsSilentAndRecoveryStarts` | a voluntary release emits no noise (`BreathNoiseCount` unchanged) and stamina recovers on the next tick | route the voluntary release through the exhale path |
| `Puddle.LadderOnDryRainAndPuddle` | the three-gait table of §4.2 as **ordering**: crouch(dry) < 0.30; crouch(rain) < 0.30; crouch(rain+puddle) ≥ 0.30; walk+puddle < 0.75; sprint ≥ 0.75 | change any multiplier so a row crosses its gate |
| `Rain.MaskingKeepsWalkAudible` | walk × 0.75 = 0.4125 ≥ `StalkHearingThreshold` | set the factor to 0.5 → walk falls silent and crouch/walk become indistinguishable |

### 6.2 `GNHideThreatTests.cpp` (the kill gate)

| Test | Asserts | Sabotage |
|---|---|---|
| `Threat.HiddenPlayerIsNotKilledByProximity` | threat at 150 cm, player hidden: `TransitionCheck` does not enter `Attack`; unhide and the same distance kills | remove `&& !Player->IsHiding()` at `GNThreat.cpp:2304-2307` |
| `Threat.HiddenPlayerStillRefreshesHisFixFromBreath` | a breath-loudness stimulus while hidden moves `LastKnownNoiseLocation` but leaves `State==Wander` | gate the tracking on the threshold (it must stay ungated: `GNThreat.cpp:1881-1884`) |

### 6.3 Existing tests that WILL go red and must be updated

| Test / assertion | Cite | Required change |
|---|---|---|
| `"the character declares exactly nine input actions"` — `Declared.Num() == 9` | `GNFearToolsTests.cpp:1908-1909` | 10. The reflective census at `:1772-1800` also fails DIRECTION 1 (`:1811-1820`) until a `GNIA_Hide` row with required key `E` is added to the `FExpected` table (`:1760-1770`). |
| Hand-listed `Actions` array (9 entries) in `ControlsLegendMatchesTheRealBindings` | `GNMenuWidgetTests.cpp:4707-4711` | add `CDO->HideAction`; the per-row pairing (`:4763-4811`) then requires the legend row's `ActionName` to be `GNIA_Hide` and its `MappedKeys` to be `{ EKeys::E }` |
| Row count == action count; claimed keys == bound keys | `GNMenuWidgetTests.cpp:4813-4819` | passes only when both grow together — do not touch the numbers without adding the row |
| `"the legend contributes 288 px for ten lines"` | `GNMenuWidgetTests.cpp:4993-4998` | **eleven lines now: 312 px** (`288 + LegendLineHeight()`; `GNMenuLayout::LegendLineHeight` returns 24.0f at `GNMenuWidget.cpp:424-438`, `TextSectionHeight` at `:455-472`) |
| `GetControlsLegendLineCount() == ControlLegend().Num() + 1` | `GNMenuWidgetTests.cpp:4968-4970` | auto-follows; no literal edit |
| `ControlsLegendIsBilingualAndHasNoNumerals` (iterates every row) | `GNMenuWidgetTests.cpp:4824-5049` | the new row needs `VerbRu`/`VerbEn` («укрыться»/«hide»), no digits, and an empty `KeysRu` (E is a key cap, same in both languages — the rule at `GNCharacter.cpp:354-357`) |
| Render-gate frames | `AGENTS.md` §4.1 | the settings legend PNG must be re-shot: the section grew 24 px |
| `GNVerbDriverTests` | `GNVerbDriver.h:1008` (channels 6→8) | if the driver verbs are added, the per-channel `HoldTicks >= Steps` contract (`GNVerbDriver.h:892-901`) applies to the two new channels |

### 6.4 What cannot be tested headless

Overlap events need a ticking world with physics; `FScopedTestWorld` does not tick `UWorld`
(`GNCharacter.h:336-344`), so `OnComponentBeginOverlap` may never fire in the fixture. Therefore:
test the **state machine** through `RegisterHideVolume` + `SetHiding`, and prove the **overlap
path** in PIE/packaged with a real walk into a placed volume. Mark the overlap claim `UNVERIFIED`
until that run exists — do not let a green unit test stand in for it.

---

## 7. Risks and unknowns

1. **The HUD bar is the biggest hidden scope.** It does not exist today
   (`GNHudWidget.h:44-51`); the DEFEND lane is really "hide + breath + a stamina bar". If the bar
   slips, the breath meter has no surface and the mechanic is invisible.
2. **Shared pool vs. sprint reserve (D1).** Holding breath spends the escape resource. If PIE
   playtests show CHASE_1 becoming unwinnable because the player hid earlier, the fallback is the
   dedicated 8 s pool of `DIFFICULTY_MODEL.md:193-196`. **Tripwire:** a chase log where the player
   enters with `stamina < 2.0` after a hide. Do not pre-emptively build two pools.
3. **Breath loudness depends on the live `HearingRange`.** Derived per hold (§3.3), so a
   `BP_Threat` override is honoured — but a level that changes the range *after* the hold starts
   gets the old value for that hold. Acceptable; log the latched value so it is visible.
4. **Overlap reliability is UNVERIFIED** (§6.4). Mitigation: `SetHiding` works from a registered
   volume pointer, so the feature is testable and PIE-provable independently of the overlap.
5. **Hide placement and shrub suitability are UNVERIFIED.** The census has counts, not transforms
   (`_staging/park_census.json` `loc: []`). Needs an editor census + the §4.1 render gate before
   the volumes are called done.
6. **Puddle visuals do not exist** (`Content/**/*Puddle*` = 0). The mechanic is unfair until a
   visible puddle decal is authored; do not ship the volume alone.
7. **The proximity-kill gate (D3) changes existing lethality.** A hidden player is immune in
   Wander/Stalk/Charge. That is the design, but it must be validated against CHASE_1/CHASE_2 —
   which is why D4 forces the hide open on a chase, so the beats are unaffected.
8. **The tight loudness margins** (0.028 below Charge, 0.025 above Stalk in the puddle ladder)
   are the design's whole edge. If any of `FootstepNoiseLoudness`, `CrouchedNoiseMultiplier`,
   `PuddleNoiseMultiplier` or `RainMaskingFactor` is retuned, re-run the ordering tests; the
   values were chosen for these two margins, not for roundness.
9. **The chase-forces-exit rule** calls `ForceExitHide` from `SetChaseGateOpen`'s opening edge
   (`GNCharacter.cpp:1679-1729`). The GameMode is the only caller (`GrandpaNightGameMode.cpp:2593`),
   so this is one writer; verify in PIE that a player hiding when the hour-1 beat opens is
   expelled once with `reason=chase` and not every frame.
10. **The verb driver extension is optional but recommended.** Without it, an unattended night
    cannot press E or Space-in-hide, and "never observed" will again be indistinguishable from
    "does not work" (`GNVerbDriver.h:1-27`). It is separable: ship the feature, then the driver.

---

*End of design. No file outside `_staging/roadmap/` was written. Every claim marked `UNVERIFIED`
above is one this lane could not measure without an editor or a PIE run; none of the design
depends on an unverified claim being true, and each has a named measurement that would settle it.*
