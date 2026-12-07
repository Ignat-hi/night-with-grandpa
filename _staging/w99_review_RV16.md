# W99 review — RV16: UI support classes

**Lane:** read-only fresh-eyes review of the UI support layer. No source file was edited,
renamed, deleted or created. This report is the only file written.
**Date:** 2026-12-06
**Engine authority:** `E:\fortnite\UE_5.9` (UE 5.9 Preview 2). Project: `E:\GNight`.
**Method:** every lane file read in full this session; every `file:line` below re-read this
session; engine contracts read from `E:\fortnite\UE_5.9`, not remembered.

## Findings

### F1 — HIGH (latent, guaranteed on first call): `FormatControlsList` calls `TMap::FindChecked` on a key it never inserted

**Location:** `Source\GrandpaNight\GNUIStatics.cpp:400` (`TMap<FName, TArray<FString>> KeysByAction;`),
`:414-417` (the `Contains` branch adds the action to `ActionOrder` but never inserts into the map),
`:423` (`KeysByAction.FindChecked(ActionName).Add(...)`), `:441` (the same call in the print loop).
Function spans `:367-447`.

**What is wrong:** the map is declared and never populated. `TMap::FindChecked` is not a
null-returning lookup — it is `check(Pair != nullptr); return Pair->Value;`
(`E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Public\Containers\Map.h.inl:648-653`, non-const
overload). Every action's first mapping reaches `:423` with the key absent, so the function
asserts in Development/Editor/Test and dereferences null in Shipping. It can never return a list.
A second defect hides behind the first: because nothing is inserted, a second key for the same
action re-enters the `!Contains` branch and appends a duplicate action name, so even a null guard
would produce duplicated rows.

**Failure scenario:** a Blueprint or widget calls the "controls list" node documented at
`GNUIStatics.h:353-407`. In PIE/editor: assertion failure (`check(Pair != nullptr)`) on the first
evaluation. In Shipping: access violation reading through a null `TPair*`. There is no graceful
path.

**Why it has not been caught:** there are no callers. A source-wide grep finds only the
declaration/definition plus the comment at `GNCharacter.h:234`; a binary scan of `Content\` for
the symbol returns no file. The shipped help screen is drawn from
`AGNCharacter::ControlLegend()` (`GNCharacter.cpp:311`), not from this function. That makes it
latent, not harmless: it is `BlueprintPure` and documented as the Controls-tab source, so one
designer wire-up arms it.

**Fix:** `TArray<FString>& Keys = KeysByAction.FindOrAdd(ActionName); Keys.Add(...)`, which also
removes the need for the `Contains` branch. Alternatively, since the legend requirement is
already met by `ControlLegend()`, delete `FormatControlsList` and its header block as dead API.
Either is correct; do not leave the current code.

**Confidence:** certain (project code and engine implementation both read).

### F2 — MAJOR: the battery HUD bridge was never updated after the gameplay battery was implemented

**Location:** `Source\GrandpaNight\GNUIStatics.cpp:126-139` (`GetBatteryNormalized` returns
`0.0f`), `:141-147` (`IsBatteryDataAvailable` returns `false`); header `GNUIStatics.h:63-99`
("RETURNS 0.0f ALWAYS. There is no battery in this game yet.") and `:101-111`.

**What is wrong:** every factual premise in that block is now false.
- The battery system exists and is complete: `GNCharacter.h:228-247`
  (`GetFlashlightBatteryNormalized`, zero-safe), `:252` `IsBatteryExhausted`, `:257`
  `GetBatteryBand`, `:272/:276/:281` the three `BlueprintImplementableEvent`s, `:293/:297`
  capacity/seconds, `:316` `AddFlashlightCharge`, `:334` `UpdateFlashlightBattery`;
  implementation `GNCharacter.cpp:1834-1848`, drain/rearm logic `:1894-2092`.
- `GNCharacter.h:229-237` is an explicit handoff: "THE GETTER UGNUIStatics IS WAITING FOR ...
  it exists now, so that pair needs a two-line change this file cannot make."
- The "one grep hit" claim (`GNUIStatics.h:68-71`, `GNUIStatics.cpp:129-131`) no longer holds;
  the module now has dozens of `Battery`/`FlashlightBattery` identifiers.
- `GNUIStatics.cpp:135-137` calls `(void)GNUIStaticsPrivate::ResolveWorld(WorldContextObject);`
  with a comment saying "the log line below is emitted once per session with real context";
  there is no `UE_LOG` in the function. Dead call, false rationale.

**Spec evidence:** `Research\ui_spec_2026-09-27.md:983` lists the battery row as "none — N-1";
`:1018-1036` declares §4.3 "The battery gauge — specified, not buildable / Blocked on N-1", with
the "absent | IsBatteryDataAvailable() == false | Collapsed ← what actually happens today" state;
`:1475` files B-3 as the N-1 blocker. N-1 is resolved in gameplay code, so the blocker has moved
to this bridge.

**Failure scenario:** a gauge built exactly as §4.3 specifies stays `Collapsed` for the whole
game because `IsBatteryDataAvailable()` is a constant `false`, even while the beam flickers, the
exhausted latch closes, and `OnBatteryBandChanged` fires. The player never sees the gauge the
spec asks for, and the HUD and gameplay disagree about whether a battery exists.

**Fix:** in `GetBatteryNormalized`, resolve
`GNUIStaticsPrivate::ResolvePlayerCharacter(WorldContextObject)` and return
`Character->GetFlashlightBatteryNormalized()` when present, `1.0f` when absent (same rationale as
`GetStaminaNormalized` at `:149-159`, and the same contract `GNCharacter.cpp:1834-1848` states for
a zero capacity: full, because nothing is draining it). In `IsBatteryDataAvailable`, return
`ResolvePlayerCharacter(...) != nullptr`. Replace the stale block in both files with the measured
state.

**Confidence:** high (all cited code read this session; the handoff is explicit).

### F3 — MEDIUM: the HUD clock and objective colours are sRGB hex values passed as linear light

**Location:** `Source\GrandpaNight\GNHudWidget.cpp:23` (`ClockColourNormal(0.7843f, 0.7608f,
0.7059f)` = 200/255, 194/255, 180/255), `:26` (`ClockColourFinalHour(0.8471f, 0.7843f,
0.6039f)`), `:29` (`ObjectiveColour(0.6902f, 0.6667f, 0.6118f)`); applied at `:80`, `:108`,
`:181-182`.

**What is wrong:** `FLinearColor` is linear light; the spec's `#C8C2B4`, `#D8C89A` and `#B0AA9C`
are sRGB code values. Passing `byte/255` straight into `FLinearColor` treats a display-referred
value as scene-referred, and Slate converts element colours from linear to display space on
output. The project already knows this and says so in `GNMenuStyle.cpp:37-41`: "sRGB #8A93A0,
authored as bytes and converted, because FLinearColor IS linear light and a raw float literal
would be read as linear by whoever copied it. The conversion is FLinearColor::FromSRGBColor."
See also `GNMenuStyle.h:282`: "Every colour the row draws, in LINEAR light. Not sRGB, not a hex
literal."

Engine chain, read end to end this session:
- `E:\fortnite\UE_5.9\Engine\Source\Runtime\SlateRHIRenderer\Private\SlateRHIRenderingPolicy.h:37`
  returns `false` from `IsVertexColorInLinearSpace()`.
- `Engine\Source\Runtime\SlateCore\Private\Rendering\ElementBatcher.cpp:291` therefore sets
  `bSRGBVertexColor = !false = true`.
- `Engine\Source\Runtime\SlateCore\Public\Rendering\ElementBatcher.h:282-287` packs the vertex
  colour with `InLinearColor.ToFColor(bSRGBVertexColor)` — a linear-to-sRGB encode of the
  `FLinearColor`.
- `Engine\Shaders\Private\SlateVertexShader.usf:27-29` converts that byte back with
  `sRGBToLinear(InColor.rgb)` for shading.
- `Engine\Shaders\Private\SlateElementPixelShader.usf:87-99` and `:652-653` convert linear back to
  sRGB on output.

Net: the displayed byte is `sRGBEncode(FLinearColor component)`. So the raw literals are
gamma-encoded twice relative to the spec's intent; `FromSRGBColor` decodes once and lands on the
spec byte.

**Effect:** linear 0.7843 is displayed at sRGB ~0.898 (~229), not 200. The bone clock renders
around `#E5E2DB` instead of `#C8C2B4`, the amber around `#EDE5CC` instead of `#D8C89A`, and the
objective around `#D8D5CD` instead of `#B0AA9C` — near-white. `UI_SPEC.md:120` is explicit about
why that is not acceptable: "colour #C8C2B4 (dirty bone — never pure white; pure white on a night
scene reads as a UI overlay, which is exactly what this must not look like)." This is a
visual-identity defect, not a legibility one: the text is brighter, so contrast is not harmed.

**Why the suite passes:** `Tests\GNHudWidgetTests.cpp:38-39` restates the same raw fractions as
`SpecBone`/`SpecAmber`, and `ColoursAgree` (`:41-46`) compares the production constants against
those literals. The test pins the literal, not the displayed colour, so it is green while the
render is wrong — the render-gate distinction AGENTS.md §4.1 records.

**Fix:** author the constants as `FLinearColor::FromSRGBColor(FColor(0xC8, 0xC2, 0xB4, 255))`,
`FColor(0xD8, 0xC8, 0x9A, 255)`, `FColor(0xB0, 0xAA, 0x9C, 255)`, and change the test to compare
against the same `FColor` bytes (or against `FromSRGBColor`) so a raw-literal regression fails.
Per AGENTS.md §4.1, confirm with a captured frame — the exact displayed pixel depends on the
capture path and the clock's 50 % opacity.

**Confidence:** certain on the colour-space mechanism (policy, batcher and both shader stages
read end to end); the exact RGB is arithmetic from the sRGB OETF, still worth confirming with a
capture because the shipped clock is also drawn at 50 % opacity.

### F4 — MEDIUM (latent): the shot director attaches placed actors to the camera and never detaches or restores them

**Location:** `Source\GrandpaNight\GNShotDirector.cpp:407`
(`Target->AttachToComponent(CineCamera, FAttachmentTransformRules::KeepWorldTransform)`),
`:414-418` (`SetActorLocationAndRotation` plus the comment claiming world-space parking), `:333`
(`ApplyCameraCut` teleports the camera on every cut), `:497-508` / `:510-527` (cleanup destroys
only), `:529-547` (`EndPlay`), `:553-564` (`RestoreViewTarget`), `:220-221` ("leaves the level
exactly as it found it"); header `GNShotDirector.h:98-118` (`AttachedActor`, `AttachOffset`
"World-space, not relative, so a rotating shot does not swing the subject around with it",
`bDestroyAttachedOnEnd = false` by default).

**What is wrong:** `AttachToComponent` parents the actor's root to the camera
(`USceneComponent::AttachToComponent`,
`Engine\Source\Runtime\Engine\Private\Components\SceneComponent.cpp:2311`). `KeepWorldTransform`
only computes the new relative transform at attach time; after that the child's world transform
is composed from the parent's every frame. So the actor does ride the shot. The subsequent
`SetActorLocationAndRotation` sets a world position once, but it is stored relative to the
camera, so any camera move moves the subject. The comments assert the opposite.

With the default `bDestroyAttachedOnEnd = false`, nothing ever detaches the actor: `StartShot`
(`:302-322`) only destroys actors tagged on the previous beat, and `StopCutscene`/`EndPlay`
destroy spawned props and beat-scoped actors but do not restore attachments. Failure sequence:

1. Beat N attaches a placed Grandpa actor to the camera and parks it at the framed world position.
2. Beat N+1 cuts the camera (`:333`); the actor is dragged along with it, still parented.
3. Every later cutscene does the same, because the attachment outlives the cutscene.
4. After `StopCutscene`, the level actor is left at a camera-relative transform, permanently
   displaced from where the level author placed it — contradicting the teardown comment at
   `:220-221`.

`bDestroyAttachedOnEnd` avoids the leak only by destroying a level actor, which the header itself
calls destructive (`:112-116`).

Secondary, same file: `RestoreViewTarget` (`:553-564`) silently does nothing when
`SavedViewTarget` is stale (the pawn was destroyed mid-cutscene). The view target then stays on
the director actor with no log, and the player's camera is stuck at the last framing. At minimum
this path needs a warning and a fallback to the controller's pawn.

**Status:** latent. `AGNShotDirectorActor::PlayCutscene` has zero callers today
(`GNCutsceneEndpoint.h` records this; AGENTS.md §4 calls it deliberate — the Sequencer endpoint is
the shipping path). It is reported because the class is maintained as the alternative route and
its own docs promise cleanup it does not perform.

**Fix:** save the target's original parent and world transform in the attach path, and on shot
end/cutscene stop either `DetachFromActor(FDetachmentTransformRules::KeepWorldTransform)` and
restore the saved world transform, or re-attach to the original parent. Add the stale-view-target
warning and fallback.

**Confidence:** high (attachment semantics from the engine; all call paths read).

### F5 — LOW: the pause-tick class and its test assert a false engine fact, and the test was weakened because of it

**Location:** `Source\GrandpaNight\GNMenuPlayerController.h:14-29` ("The flag that prevents that
is bShouldPerformFullTickWhenPaused, and it is NOT reachable from outside ...
PlayerController.h:1728-1730"), `.cpp:17-18` ("the engine's flag cannot be read from outside the
class either"), `Tests\GNMainMenuGateTests.cpp:205` ("The public reader, because the engine's own
flag is unreadable from here"), `:226-229` (the engine-default comparison was abandoned on that
premise).

**What is wrong:** the field is protected, but there is a public getter:
`APlayerController::ShouldPerformFullTickWhenPaused()` at
`Engine\Source\Runtime\Engine\Classes\GameFramework\PlayerController.h:2184` (5.9; the header's
`:1728-1730` pointer is stale — the property is at `:1749-1751`), implemented at
`PlayerController.cpp:6621-6626`, and called from outside the class at `LevelTick.cpp:1847`. The
class therefore carries a redundant mirror, `bTicksWhilePaused`
(`GNMenuPlayerController.h:77-80`), which `TicksWhilePaused()` returns. The mirror is set once in
the constructor and can never notice the real flag changing; the test asserts the mirror, not the
flag, so it would pass even if the engine flag were cleared after construction — the exact failure
its own comment at `:220-229` was trying to make falsifiable. The `TestTrue` at `:207`/`:217` and
the game-mode link check at `:238+` still cover the wiring, so the one-way-door risk is not
unguarded today.

**Fix:** `bool TicksWhilePaused() const { return ShouldPerformFullTickWhenPaused(); }`, delete
`bTicksWhilePaused` and the stale comment, and restore the engine-CDO comparison the test says it
wants: `TestFalse(GetDefault<APlayerController>()->ShouldPerformFullTickWhenPaused())`. Caveat to
record in the test: the getter ORs a VR-HMD term (`PlayerController.cpp:6623-6625`), so on a
machine with a connected HMD both CDOs read true; this project is non-VR, and the caveat belongs
in a comment rather than in silence.

**Confidence:** high (engine source read).

### F6 — LOW: the subtitle header's legal and packaging blocks are refuted, and its suggested packaging fix is the path the config documents as broken

**Location:** `Source\GrandpaNight\GNSubtitleWidget.h:10-19` (XTTS-v2/CPML, "the lines must be
RE-RECORDED by a voice actor before any commercial build"), `:22-37` ("PACKAGED BUILDS ARE
SILENT", suggested `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")`).

**Refutation:**
- The shipped 44 lines are VoxCPM2 under Apache-2.0: `AUDIO_SOURCES.md:17-23` ("the 44 voice
  lines are VoxCPM2, not XTTS-v2 ... There is no Coqui model and no CPML anywhere on the playback
  path"), `GNVoiceSubsystem.h:6-12` (VoxCPM2, with the XTTS baseline archived).
- Packaging is fixed: `Config\DefaultGame.ini:63` stages `../Audio/Voice`, and `:27-48` explains
  why the leading `..` is mandatory and names `GNSubtitleWidget.h:35` as one of the three source
  comments carrying the naive `Path="Audio/Voice"`, which resolves to
  `<Project>\Content\Audio\Voice`, does not exist, and makes UAT log only a warning and continue —
  "a silent no-op that reads like a fix".

**Failure scenario:** a maintainer trusting the header either repeats a false licensing blocker
and re-records 44 lines unnecessarily, or applies the suggested staging line, which the config
file already documents as a silent no-op. Both are real costs, and both are the class of inherited
claim the project's truth passes exist to stop.

**Fix:** replace both blocks with the measured state (VoxCPM2/Apache-2.0 with the archive path;
staging fixed at `DefaultGame.ini:63`, including the `../` reason), or mark them clearly as
superseded in the style of `docs/topic/known-false-claims.md`.

**Confidence:** high.

### F7 — LOW: the subtitle timing statistics no longer match the shipped manifest, and the direction claim is now false

**Location:** `Source\GrandpaNight\GNSubtitleWidget.h:88-96`, repeated at
`GNSubtitleWidget.cpp:7-9`.

**Measured this session** from `E:\GNight\Audio\Voice\subtitles.json` (22 rows, the file's own
`dur_ru`/`dur_en` fields):

| | claimed in the header | measured |
|---|---|---|
| RU mean / min / max | 3.466 / 1.560 / 5.930 s | 2.236 / 0.870 / 3.882 s |
| EN mean / min / max | 2.827 / 1.050 / 4.131 s | 2.479 / 1.258 / 3.706 s |
| mean / max absolute gap | 798 ms / 2.857 s | 486 ms / 1.667 s |
| worst pair | grandpa_04: 5.930 vs 3.073 | grandma_03: 2.039 vs 3.706 |
| grandpa_04 | 5.930 vs 3.073 | 2.360 vs 2.771 |
| "RU is the longer timeline across the board" | asserted | false: 16 of 22 rows have EN longer, 6 have RU longer |

**Impact:** the rule the block justifies — never cache a duration, read the fade from the
subsystem in the playing language — is still correct and still implemented
(`GNSubtitleWidget.cpp:171-174`; `GNVoiceSubsystem.cpp:655-669`). But the numbers are from the
superseded XTTS master and the direction claim is backwards for most rows, so a future layout or
fade decision taken from "RU is what the layout has to survive" would rest on a false premise. The
pointer to `GetSubtitleFade()` at `GNVoiceSubsystem.cpp:349-362` is stale (now `:655-669`).

**Fix:** recompute and restate, or replace the per-language framing with the invariant that
matters: each row is timed in the language actually playing, and the layout must survive the
per-row maximum, which is EN on 16 of 22 rows today.

**Confidence:** certain (recomputed from the shipped data this session).

### F8 — LOW: stale `file:line` citations across the lane, including one stale design premise

Every pointer below was checked against the current tree this session. All are in comments/doc
blocks; none affect behaviour. AGENTS.md's fourth truth pass is explicit that a wrong pointer is
worse than a wrong number because it looks verified.

| Cited | Actual (2026-12-06) |
|---|---|
| `GNUIStatics.h:72` GNCharacter.h:228 | `bFlashlightOn` at `GNCharacter.h:1171` |
| `GNUIStatics.h:73` GNCharacter.h:165 | `FlashlightIntensity` at `:811` |
| `GNUIStatics.h:74` GNCharacter.h:169 | `FlashlightRange` at `:815` |
| `GNUIStatics.h:77` GNCharacter.h:65 | `IsFlashlightOn` at `:214` |
| `GNUIStatics.h:78` GNCharacter.h:74 | `GetFlashlightRange` at `:226` |
| `GNUIStatics.h:79` GNCharacter.h:111 | `SetFlashlight` at `:718` |
| `GNUIStatics.h:117-120` GNCharacter.h:95 / cpp:511-518 | declaration `:567`; definition `GNCharacter.cpp:1661-1670` |
| `GNUIStatics.h:124` GNCharacter.h:137 | `OnStaminaChanged` at `:775` |
| `GNUIStatics.cpp:70-71` GameMode.h:131-132 | `Threat` at `GrandpaNightGameMode.h:1177` |
| `GNUIStatics.cpp:91` GNThreat.h:160 | `IsThreatEnabled` at `:177` |
| `GNUIStatics.cpp:113` GNCharacter.cpp:160-166 | `InitializeInputBootstrap` at `:176-307` |
| `GNUIStatics.cpp:161-163` GNCharacter.h:95 / cpp:511-518 | `:567`; `:1661-1670` |
| `GNUIStatics.cpp:184-186` GameMode.h:40 / cpp:120-123 | declaration `:413`; definition `:2201` |
| `GNUIStatics.cpp:207` VoiceSubsystem.h:109 | `GetActiveSubtitle` at `:146` |
| `GNUIStatics.cpp:214` VoiceSubsystem.h:106 | `IsPlaying` at `:142` |
| `GNUIStatics.cpp:233` GNThreat.h:231 | `OnStateChanged` at `:304` |
| `GNUIStatics.cpp:238` GNThreat.h:157 | `GetThreatState` at `:174` |
| `GNUIStatics.cpp:375-376` GNCharacter.h:33-34 | `DefaultMappingContext` at `:121` |
| `GNShotDirector.cpp:17-19` VoiceSubsystem.cpp:98-126 / :231-233 | `VoiceIdToKey` at `:177-205`; manifest build at `:339-428` |
| `GNShotDirector.cpp:34` VoiceSubsystem.cpp:423 | the subsystem stores the id and says so at `:711`; `ActiveIndex + 1` survives only as a comment at `:296` |
| `GNSubtitleWidget.h:25` VoiceSubsystem.cpp:277-287 | `LoadFileToArray` at `:454`; path at `:328` and `:491` |
| `GNSubtitleWidget.h:84` VoiceSubsystem.cpp:349-362 | `GetSubtitleFade` at `:655-669` |
| `GNSubtitleWidget.h:87` VoiceSubsystem.cpp:163-170 | `SetLanguage` at `:271-305` |
| `GNMenuPlayerController.h:17-21` PlayerController.h:1728-1730 | `PlayerController.h:1749-1751` (5.9) |
| `GNShotDirector.h:81` VoiceSubsystem.cpp:231-233 | manifest build `:339-428` |
| `GNSubtitleWidget.h:69-70` "installed UE 5.8 source"; UserWidget.cpp:2348 | engine is 5.9; `UpdateCanTick` at `UserWidget.cpp:2379`, `bCanTick |=` at `:2392`; `WidgetBlueprint.cpp:1563` is still exact, and the tick contract itself still holds |

Separate factual claim, not just a pointer: `GNShotDirector.h:10-12` says "Content/ currently has
none, and the three cutscenes do not exist." The assets exist:
`Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset`, `CS_02_Factory.uasset`, `CS_03_Dawn.uasset`.
The class is now an unused alternative to the Sequencer endpoint, not a fallback for a project
with no cutscenes.

**Confidence:** high for every row (grep/read this session).

### F9 — LOW: dead store in `SkipCutscene`, and a missing re-check of the non-empty invariant

**Location:** `Source\GrandpaNight\GNShotDirector.cpp:240-243`, `:250`, `:208-211`.

`NextShotIndex = LastIndex + 1;` at `:243` is written and then immediately overwritten with `0`
by `StopCutscene` (`:210`) on the next line (`:250`). It has no effect; either remove it or stop
calling `StopCutscene`.

Also, `Shots.Num() - 1` at `:240` assumes non-empty. `PlayCutscene` enforces that at `:155-159`,
so the public path is safe, but `Shots` is an `EditAnywhere` UPROPERTY and `TArray::operator[]`
does not check; if a Blueprint or designer empties the list during playback, `Shots[-1]` is an
out-of-bounds read. A two-line guard at the top of `SkipCutscene`
(`if (Shots.Num() == 0) { StopCutscene(true); return; }`) closes it.

**Confidence:** certain for the dead store; high for the unguarded path.

### F10 — LOW: the objective's lifetime exists twice, and the two can disagree

**Location:** `Source\GrandpaNight\GNHudWidget.cpp:285-301` (`ObjectiveOpacityAt` hard-codes
4.0 s total, 0.6 in, 3.4 hold end, 0.6 out) versus `GNHudWidget.h:164-166`
(`float ObjectiveLifetimeSeconds = 4.0f`, `EditAnywhere`) used at `GNHudWidget.cpp:205` to clear
the text.

At the default they agree. If a designer raises the property, the line sits at opacity 0 for the
extra seconds and then clears; if they lower it, the text is cleared mid-fade. Either way the fade
and the lifetime have become two independent numbers for one rule (UI_SPEC §5.2). **Fix:** derive
the curve from the property (keep the 0.6/2.8/0.6 proportions and scale by lifetime/4), or delete
the property and keep the constants in one place, so there is one source of truth.

**Confidence:** high.

### F11 — LOW: the clock's 50 % opacity is one GameMode-wide value, while the spec calls for a per-level value

**Location:** `Source\GrandpaNight\GrandpaNightGameMode.cpp:2995`
(`Widget->SetClockOpacity(HudClockOpacity)` at widget creation),
`GrandpaNightGameMode.h:609-617` (`float HudClockOpacity = 0.5f`, one CDO property).

`UI_SPEC.md:126`: "in `L_ParkNight` the clock should render at 50 % opacity ... Phase 2
(`L_FactoryNight`, `RealSecondsPerGameHour = 80.0`) renders at full opacity. This is a per-level
parameter on the widget, set by the level Blueprint, not a hardcoded branch." The implementation
is neither the Blueprint route nor a branch: it is a single GameMode value applied to every map
that uses the GameMode. Today that is correct while every level is effectively Phase 1; the moment
FactoryNight's Phase 2 clock is wanted, the clock is still at 50 % and there is no data path to
change it per level without overriding the GameMode class.

**Fix:** add a per-level override (a level-placed actor or a GameMode subclass per level) or make
the widget's own `SetClockOpacity` callable from a level Blueprint as the spec assumes, and
document the actual route. At minimum record that the spec's per-level mechanism is not
implemented.

**Confidence:** high on the mechanism; medium on whether the Phase 2 distinction is active in the
current build.

## Coverage

Lane files, all read in full this session:

- `Source\GrandpaNight\GNUIStatics.cpp` (448 lines), `.h` (408)
- `Source\GrandpaNight\GNHudWidget.cpp` (338), `.h` (195)
- `Source\GrandpaNight\GNSubtitleWidget.cpp` (210), `.h` (178)
- `Source\GrandpaNight\GNShotDirector.cpp` (613), `.h` (266)
- `Source\GrandpaNight\GNMenuPlayerController.cpp` (20), `.h` (81)
- `Source\GrandpaNight\GNGameTypes.h` (42)
- `Source\GrandpaNight\GrandpaNight.h` (4), `.cpp` (5)

Supporting files read for evidence: `Character\GNCharacter.h`/`.cpp`, `GNVoiceSubsystem.h`/`.cpp`,
`GrandpaNightGameMode.h`/`.cpp`, `Tests\GNHudWidgetTests.cpp`, `Tests\GNMainMenuGateTests.cpp`,
`Config\DefaultGame.ini`, `Research\UI_SPEC.md`, `Research\ui_spec_2026-09-27.md`,
`AUDIO_SOURCES.md`, `Audio\Voice\subtitles.json`; engine contracts from `E:\fortnite\UE_5.9`
(`Actor.h`, `PlayerController.h`/`.cpp`, `LevelTick.cpp`, `Map.h.inl`, `UserWidget.cpp`,
`WidgetBlueprint.cpp`, `SceneComponent.cpp`, `SlateElementPixelShader.usf`,
`InputMappingContext.h`, `EnhancedActionKeyMapping.h`, `InputCoreTypes.h`, `GameplayStatics.h`).

## Verified correct (explicitly checked, not findings)

- **HUD clock:** `%02d:%02d`, clamp [0,6], floored minutes, 5/6 amber threshold (the spec's 0.833
  is 4.998 h; the exact fraction is documented at `GNHudWidget.cpp:31-35`), colour and opacity
  applied every frame, `SetClockOpacity` clamped, `NativeConstruct` applies it before first paint.
- **HUD objective:** 0.6/2.8/0.6 curve, `ObjectiveElapsed < 0` sentinel, text cleared (not merely
  opacity-zeroed) at end of life, no digits in either language (`UI_SPEC.md:52`), reveal gate is
  delay-minimum plus cutscene veto, `ShouldRevealObjective` measured against `_staging\w84_hud.log`.
- **Subtitle widget:** no local timer or duration cache (the drift protection is real), fade read
  verbatim from `UGNVoiceSubsystem::GetSubtitleFade`, empty-text predicate rather than `IsPlaying()`
  (which is `ActiveAudio != nullptr`, `GNVoiceSubsystem.h:142`), language-switch path via
  `EqualTo`, never `Collapsed`, `Initialize()`-before-`RebuildWidget` pattern, idempotent tree
  build.
- **Shot director camera math:** camera as root with `SetAbsolute(true,true,true)`,
  `SetWorldLocationAndRotation(..., TeleportPhysics)`, FOV applied only when > 0 (default 90,
  clamped 5-170), duration = max(StartTime+Duration), loop wrap by `Fmod` with same-frame beat
  catch-up in array order, `bTickEvenWhenPaused = false` so a paused world cannot advance, skip
  path restores input.
- **Menu player controller:** the protected flag is legally set in the constructor; the game mode
  assigns the class (`GrandpaNightGameMode.cpp:88`). I suspected the pause-input path was broken
  by Enhanced Input's `bTriggerWhenPaused` (default false, `InputAction.h:92`,
  `EnhancedPlayerInput.cpp:954`) and cleared it: the full pause-tick path calls
  `PlayerTick(DeltaSeconds)` and `TickPlayerInput(DeltaTime, DeltaTime == 0.f)`
  (`PlayerController.cpp:2334`), so input is processed with `bGamePaused = false`. No defect.
- **`UGNUIStatics` remainder:** null guards on every getter, `GetStaminaNormalized` zero-safe with
  a 1.0 absent-pawn default, dawn progress via `GetNightProgress`, string-table availability
  checked before `FText::FromStringTable`, `FTextKey` built from `FString` (no `FName`
  constructor), spatialization cvar fail-open and `ECVF_SetByGameSetting` rationale, threat
  iteration skipping disabled actors, diagnostic-only state getter.
- **`GNGameTypes.h`, `GrandpaNight.h/.cpp`:** no defects found.

## Not done / UNVERIFIED

- No build, no editor launch, no PIE, no automation run, no commit (lane contract).
- The exact displayed HUD RGB (F3) is predicted from the colour-space conversion, not measured; a
  capture is the recommended acceptance step.
- Whether `L_FactoryNight` is intended as Phase 2 for the clock (F11) is not established from the
  code in this lane.
- No source file was edited.
