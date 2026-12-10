# w22 — P1-3's two owed halves: explicit cutscene skip + credits

**Lane:** source only. **No editor, no UBT, no build, no cook, no MCP :8000, no commit.**
Everything below is either (a) a command run in this session, (b) a `file:line` re-read in
this session, or (c) marked **UNVERIFIED**. There is no compile claim anywhere in this file —
no compiler ran.

## 0. Deliverable status

| # | Deliverable | Status |
|---|---|---|
| 1 | Explicit skip for a playing cutscene | **DELIVERED in the working tree** — real input path (Enter), stop through the endpoint's own release path, one measured log line, 3 tests + 5 sabotage recipes. Uncompiled (lane rule). |
| 2 | Credits presentation | **ALREADY DELIVERED AND SHIPPED by the w19 credits-ui lane** — verified this session, **zero files touched here**. Duplicating it would have moved pinned row counts for nothing. Evidence in §4. |
| 3 | `GN_TurnHeadBack` on the CS_FINALE beat | **NOT WIRED — deliberately.** The per-event seam exists, but the beat does not: `CS_03_Dawn`'s baked asset carries 7 event keys and none is a head-turn. Adding one is an editor bake plus a regenerated script table. Exact signal for the editor lane in §5; faking it in C++ would have been a second owner of the sequencer's timeline. |

## 1. The skip — chosen design and why

### 1.1 The key is Enter

`AGNCutsceneEndpoint::SkipKey()` returns `EKeys::Enter` (`GNCutsceneEndpoint.cpp:983-988`).

- **Unbound in the pawn.** The pawn's real binding table is `AGNCharacter::ControlLegend()`
  (`Character/GNCharacter.h:92` struct, `:264` accessor), filled beside the `MapKey` calls:
  `Character/GNCharacter.cpp:337` binds `EKeys::SpaceBar` to `GNIA_Jump`, `:344` binds
  `EKeys::Escape` to `GNIA_Menu`; the legend rows are `:426` (`GNIA_Jump`/``Space``) and
  `:427` (`GNIA_Menu`/``Esc``). Enter appears in neither. Space would jump on the way out;
  Esc would open the pause menu.
- **Not an InputAction.** The mapping context belongs to the pawn, not to the endpoint. Adding
  an action would have meant editing `GNCharacter.*` (outside this lane's ownership), the
  controls legend, and the two tests that pin the legend against the mapping context
  (`ControlsLegendMatchesTheRealBindings`, `EveryVerbHasAKey`) — and it would have made the
  skip a gameplay verb, which is precisely what a skip must not be.
- The test **reads that table** rather than trusting the reasoning: it sweeps every
  `MappedKeys` entry in `ControlLegend()` and fails if the skip key is any of them (§3.1).

### 1.2 The key is polled, not routed through Enhanced Input

`APlayerController::WasInputKeyJustPressed(FKey)` — `GameFramework/PlayerController.h:1606`,
`const`, edge-triggered, consumes nothing. Two reasons the poll is the correct instrument here:

- A cutscene **locks the player's input by design**: the frame-0 authored key dispatches
  `GN_InputLocked`, and the receiver applies stacked `SetIgnoreMoveInput`/`SetIgnoreLookInput`.
  Those calls gate *move/look* input, not key events, so a raw key poll keeps working through
  the lock (`GNCutsceneEndpoint.h:214-266` records the same argument).
- An InputAction fired through the pawn's mapping context would have to answer what the input
  lock does to it; the poll has no such coupling.

### 1.3 The 0.5 s grace, on the world clock

`SkipInputGraceSeconds = 0.5f` (`GNCutsceneEndpoint.h:249`), predicate
`IsSkipInputLive` (`GNCutsceneEndpoint.cpp:990-995`), armed when playback is **confirmed** —
not when requested — at `GNCutsceneEndpoint.cpp:948` (`PlaybackStartWorldSeconds =
World->GetTimeSeconds()` immediately before `bPlaying = true`; a refused play must not arm a
skip for the next one).

Why: the main menu's rows are `SButton`s, and `SButton` treats Slate's "Accept" navigation
action — Enter — as a click (`Slate/Private/Widgets/Input/SButton.cpp:293-296`). The same
Enter that activates the focused PLAY row can still be "just pressed" on the tick the
auto-cue starts the intro; an ungraced skip would throw away the cutscene the player just
asked to see. 0.5 s is many frames at any frame rate this game runs at. The grace gates the
**input only** — `SkipCutscene()` itself has no grace, so a Blueprint/console call and a test
are not subject to a wall clock.

### 1.4 The stop path — and why not a raw `Player->Stop()`

`SkipCutscene()` (`GNCutsceneEndpoint.cpp:1006-1057`) does, in order:

1. **Measures before stopping.** `Player->GetCurrentTime().AsSeconds()` and
   `MirroredEventCount` are read *first*; `Stop()` resets the sequence clock, so a skip line
   that read the time afterwards would report `0.000` for every skip.
2. **Releases the input lock** via `UGNCutsceneReceiver::SetPlayerInputLocked(false)` — the
   SAME call the authored `GN_InputFree` key reaches (`GNCutsceneReceiver.h:177` sets it,
   `:168` queries it). The method is idempotent, so an already-free player is a no-op.
   Without this, a skip between the frame-0 `GN_InputLocked` key and the `GN_InputFree` key
   would leave `SetIgnoreMoveInput`/`SetIgnoreLookInput` stacked and the player unable to move
   for the rest of the night — the soft-lock this method's contract exists to make impossible.
3. **Stops through the endpoint's own finish path**, `StopCutscene()` — which releases the
   CS_03 staged hold (above its own `bPlaying` early-out, so a hold cannot leak), calls
   `Player->Stop()`, destroys the engine-spawned `ALevelSequenceActor` (a raw `Stop()` leaks
   it — the RV12-F6 finding recorded at `GNCutsceneEndpoint.cpp:971-975`), and clears
   `bPlaying`. It returns `true` only when it actually stopped something.
4. **Logs one measured line** (`GNCutsceneEndpoint.cpp:1046-1049`):
   `[GNLog] cutscene endpoint SKIPPED cutscene='<name>' at=<s>s mirrored_events=<n>
   input_locked_after=<0|1> stopped=<0|1> key=<Enter>`.
5. **Counts** `SkipCount` only when `bStopped`.

**Does a skip break night state?** The only C++ night state a cutscene writes is the input
lock and (for CS_03 only) the staged threat pose; both are released in the stop path above.
The four remaining authored flags — `GN_Dawn`, `GN_ScareArmed`, `GN_ChaseArmed`,
`GN_CarouselTurning` — are **Blueprint-only**: the receiver broadcasts `OnGameplayFlag` and has
no C++ target for them, so a skip that passes one changes no C++ state. The night's win/lose
resolution is the game mode's clock and beat scheduler, not a cutscene event key (the shipped
receipts resolve `Win trigger=dawn_timer` irrespective of cutscene playback). **Residual,
stated rather than hidden:** if any Blueprint graph subscribes to `OnGameplayFlag`, a skip
before that key means the subscriber does not hear it — a visible consequence, not a dead end
(night continues, no soft-lock). No Blueprint subscription was enumerated in this lane
(Content/ is out of scope) — see §6 UNVERIFIED.

**Refusal is quiet by design:** `SkipCutscene()` on a non-playing endpoint logs one `Verbose`
line and returns `false` (`GNCutsceneEndpoint.cpp:1011-1016`) — a player holding Enter after a
cutscene has ended must not write a Warning every frame.

### 1.5 The Tick wiring

`GNCutsceneEndpoint.cpp:602-616` — after the auto-cue block and `if (!bPlaying) return;`,
before the mirror step, so a keypress is honoured on the frame it arrives rather than after one
more event window:

```cpp
const UWorld* const TickWorld = GetWorld();
const double SecondsSinceStart = TickWorld
    ? TickWorld->GetTimeSeconds() - PlaybackStartWorldSeconds
    : 0.0;
if (IsSkipInputLive(SecondsSinceStart) && IsSkipKeyJustPressed())
{
    SkipCutscene();
    return;
}
```

`UWorld::GetTimeSeconds()` is `double` and `const` in this engine
(`Engine/Classes/Engine/World.h:2848`), so the arithmetic stays in double.

## 2. Files and lines changed — all pure insertions, nothing removed

Diff hunks re-read this session (`git diff -U0`):

| File | Lines | What |
|---|---|---|
| `Source/GrandpaNight/GNCutsceneEndpoint.h` | `:66` | `#include "InputCoreTypes.h"` (FKey; InputCore is a PUBLIC dep, `GrandpaNight.Build.cs:17`) |
| | `:180-209` | `bool SkipCutscene()` — `UFUNCTION(BlueprintCallable)`, full contract in the doc block |
| | `:214-266` | `static FKey SkipKey()`, `static constexpr float SkipInputGraceSeconds = 0.5f`, `static bool IsSkipInputLive(double)`, `UPROPERTY(BlueprintReadOnly) int32 SkipCount` |
| | `:466-477` | private `bool IsSkipKeyJustPressed() const`, private `double PlaybackStartWorldSeconds = 0.0` |
| `Source/GrandpaNight/GNCutsceneEndpoint.cpp` | `:5` | `#include "GameFramework/PlayerController.h"` |
| | `:602-616` | the Tick poll + grace |
| | `:946-948` | grace seed (`PlaybackStartWorldSeconds`) on confirmed playback |
| | `:983-995` | `SkipKey()`, `IsSkipInputLive()` |
| | `:997-1004` | `IsSkipKeyJustPressed()` (`GetFirstPlayerController` + `WasInputKeyJustPressed`, both const) |
| | `:1006-1057` | `SkipCutscene()` — measure, release lock, stop, log (`:1047`), count |
| `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp` | `:2081-2358` | section 12: header comment + `⛔ WHAT IS NOT COVERED` + **sabotage block `:2105-2141`** + three tests at `:2148`, `:2188`, `:2216` |

Files **not** touched by this lane: `GNCutsceneReceiver.*`, `GNMenuWidget.*`, `GNMenuSystem.*`,
`GrandpaNightGameMode.*`, `GNCharacter.*`, `Content/`, `Config/`, `docs/`, `Audio/`. No other
test file was edited; the two other files in the repo-wide `git diff` (`Tests/GNSpatialDownmixTests.cpp`,
`docs/ROADMAP.md`) belong to other lanes.

Engine APIs the new code depends on, each re-read in `E:\fortnite\UE_5.9` this session:

- `ULevelSequencePlayer::GetCurrentTime()` is **const** — `MovieSceneSequencePlayer.h:238`
  (so the `const ULevelSequencePlayer*` cast in `SkipCutscene` is correct).
- `APlayerController::WasInputKeyJustPressed(FKey)` is **const** — `PlayerController.h:1606`.
- `UWorld::GetTimeSeconds()` is **double, const** — `World.h:2848`.
- `EKeys::Enter` declared — `InputCore/Classes/InputCoreTypes.h:364`.

## 3. Tests added

All three are `EAutomationTestFlags::EditorContext | ProductFilter` and live in the file's
existing `WITH_DEV_AUTOMATION_TESTS` block.

**Expected roster delta: +3 in EACH population** (they are not render tests, so `-nullrhi`
lists them too) — arithmetic, not a receipt. The merged lane must count from its own
`Test Completed` lines.

### 3.1 `NightWithGrandpa.Cutscene.SkipKeyIsNotAGameplayVerb` (`:2148`)

Pins that `SkipKey()` is valid, is `EKeys::Enter`, and — **the load-bearing half** — that it is
not any key in `AGNCharacter::ControlLegend()`. Non-vacuity controls: the legend must be
non-empty and ≥10 distinct keys must have been compared, so an empty or truncated table cannot
make the sweep pass by having swept nothing.

### 3.2 `NightWithGrandpa.Cutscene.SkipInputHasAGraceWindow` (`:2188`)

Pins both sides of the predicate: not live at `0.0`, `1/60`, `grace - 0.001`, or `-1.0`;
live at exactly `grace` and at `4.0`; and `SkipInputGraceSeconds > 0` (a zero would be the
no-grace build). Asserting only the "not live" side would pass on `return false;` — hence both.

### 3.3 `NightWithGrandpa.Cutscene.SkipStopsThePlaybackAndCannotSkipTwice` (`:2216`)

Boots the same world fixture `NightWithGrandpa.Cutscene.ActuallyPlays` proved necessary
(`UWorld::CreateWorld` + `CreateNewWorldContext` + `UGameInstance::Init` + `InitializeActorsForPlay`
+ `SetBegunPlay`; transcribed deliberately, not shared, so an edit to that test cannot silently
weaken this one). Plays `CS_01_Gate` through the real `PlayCutsceneByName`, then asserts:

- playing before the skip, `SkipCount == 0`;
- `SkipCutscene()` returns `true`, `IsPlaying()` is `false`, `SkipCount == 1`,
  `ActiveCutsceneName` still names the skipped cutscene;
- a **second** `SkipCutscene()` returns `false` and does **not** move the counter.

The return value *and* the endpoint's own `bPlaying` are asserted separately: a sabotage that
only calls `Player->Stop()` satisfies neither the counter nor `IsPlaying()` (see S3b).

### 3.4 Sabotage recipes — RECORDED, NOT EXECUTED (this lane ran no build)

Each names the one edit that must turn specific assertions red; they are also recorded beside
the tests (`GNCutsceneEndpointTests.cpp:2105-2141`).

| # | Edit | Expected red |
|---|---|---|
| S1 | `SkipKey()` → `return EKeys::SpaceBar;` | `SkipKeyIsNotAGameplayVerb`: "the skip key is Enter" AND "the skip key is not 'SpaceBar', which GNIA_Jump (jump) binds" (Space IS a gameplay verb — the conflict sweep doing its job). Grace test stays GREEN (it never reads the key). |
| S2 | `IsSkipInputLive` body → `return true;` | `SkipInputHasAGraceWindow` on the four "not live" cases. The two "live" cases still pass — which is why both sides are asserted. |
| S3a | `SkipCutscene()` first statement → `return false;` | "SkipCutscene reports that it stopped a playing cutscene" + "the skip is counted exactly once" (counter stays 0). `IsPlaying()` stays false here — exactly why the return value and counter are asserted, not only state. |
| S3b | replace `StopCutscene()` with `Cast<ULevelSequencePlayer>(SequencePlayer)->Stop();` and return `true` unconditionally | "the endpoint no longer reports itself playing" (bPlaying still true) + the second skip's refusal. Proves the test reads the endpoint's state, not just the player's. |
| S3c | delete `++SkipCount;` | only "the skip is counted exactly once" (0 vs 1). Sole witness that a skip happened. |

### 3.5 What a green run would NOT prove — the key → Tick link

A synthesized world has no key state, so no headless test can press Enter. The link closes in
PIE only. **Acceptance recipe:** during a playing cutscene press Enter after ~1 s; the log must
carry one line matching `cutscene endpoint SKIPPED cutscene='<name>' at=<0.5..length>s
mirrored_events=<n> input_locked_after=0 stopped=1 key=Enter`, the player must be able to
move/look immediately after, and the night clock must keep running (the soft-lock and
staged-hold proofs). Not run in this lane.

## 4. Deliverable 2 — credits: already delivered, verified, not duplicated

The w19 credits-ui lane shipped a Credits page; this lane re-verified it in the **current
tree** rather than trusting the receipt:

- Table: `GNMenuCreditLines()` declared at `GNMenuWidget.h:1117` (`FGNCreditLine` struct
  `:1094`), defined at `GNMenuWidget.cpp:828`.
- Main-menu row: `AddRow(EGNMenuAction::Credits, …)` at `GNMenuWidget.cpp:3107`.
- Page: `case EGNMenuPage::Credits:` at `GNMenuWidget.cpp:3214`; section built at `:3418-3423`.
- System: `EGNMenuScreen::Credits → EGNMenuPage::Credits` at `GNMenuSystem.cpp:278`;
  `UGNMenuSystem::OpenCredits()` at `:946`; `BackFromCredits()` at `:1157` (returns to
  `OpenMainMenu()`, **not** `CloseMenu()` — the w72 rule); Escape arm at `:1219-1220`.
- Tests: `NightWithGrandpa.Menu.Widget.CreditsPageIsReachableFromTheMainMenu`
  (`Tests/GNMenuWidgetTests.cpp:5817`), `CreditsPageIsBilingual` (`:5918`),
  `CreditsComeFromTheProvenanceRegister` (`:5996`); their sabotage recipes at `:5806-5812`.
- Suite evidence: the w19 gate run lists all three in its roster
  (`_staging/testrun_w19gate2_nullrhi.log.copy:3160-3162`) and reports
  `Result={Success}` for `CreditsComeFromTheProvenanceRegister` at `:8101`.
- Release evidence: the credits commit `7203739` (2026-12-10 04:48:55 +0500) is an ancestor of
  the release commit `89a4c84` — `git merge-base --is-ancestor 7203739 89a4c84` exited **0** —
  so the credits are in the `_ship/W21` tree.

**This lane touched no menu file, so every pinned row count is unchanged by construction.**

## 5. Deliverable 3 — `GN_TurnHeadBack`: not faked; the exact editor-lane signal

**What exists.** `Content/GN_Character/GN_TurnHeadBack.uasset` (9 888 B) — a 1.0 s anim on
`/Game/GN_Character/GN_Grandpa_Skeleton` with 3 authored keys on `head` (28° at t = 0.5 s),
authored and played on the real mesh path in w18 (E3 HOOD PASS,
`_staging/roadmap/w18/w18_wave_receipt.md:190`, `:403`). **Zero callers today** —
`grep -rn GN_TurnHeadBack Source/` = 0 hits.

**Why it was not wired in this lane.** The endpoint's per-event seam exists (script-table
driver + `UGNCutsceneReceiver::HandleCutsceneEvent` dispatch, action strings at
`GNCutsceneReceiver.cpp:320-322`). But `CS_03_Dawn`'s baked asset carries **7 event keys at
frames 0/24/100/140/170/205/280** (`CutsceneScripts/CS_03_Dawn.json`, `"event_keys": 7`;
authoring beat rows `_staging/build/author_cutscenes.py:682-703`) and **none is a head-turn
beat**. Adding one is a sequencer asset bake plus a regenerated script table — editor work —
and a C++ timer keyed to the cutscene's own clock would be a second owner of the sequencer's
timeline, i.e. exactly the kind of drift this project bans. Per the brief: recorded, not faked.

**The signal the editor lane needs — both halves must land in the same commit:**

1. `_staging/build/author_cutscenes.py`: add `ACTION_PLAY_ANIM = "PlayAnim"` beside
   `ACTION_PLAY_VOICE`/`ACTION_PLAY_STING`/`ACTION_SET_FLAG` (`:219-221`), and one beat row in
   the `C["CS_03_Dawn"]["beats"]` list (`:682-703`) at the chosen hood frame, e.g.
   `(140, ACTION_PLAY_ANIM, {"LineId": "GN_TurnHeadBack"}, "the hood turn")` — the payload's
   `LineId` field is already a free string in both the asset payload struct
   (`GNCutsceneEndpoint.h:88`) and the table (`CutsceneScripts/CS_03_Dawn.json`).
2. Run the bake → the asset's event-key count becomes **8**.
3. Regenerate `CutsceneScripts/CS_03_Dawn.json` with `_staging/build/bake_cutscene_scripts.py`
   (the file's own `"generated_by"`) and confirm `"event_keys": 8`. The endpoint **refuses**
   `script-table-asset-mismatch` (`GNCutsceneEndpoint.cpp:869`) if the two disagree.
4. Product C++ in the same commit: accept the new action in
   `UGNCutsceneReceiver::HandleCutsceneEvent` beside the three at `GNCutsceneReceiver.cpp:320-322`:
   resolve the world the receiver already knows, `GNCutscenePrivate::ResolveWorld()`
   (`GNCutsceneReceiver.cpp:64-79`, the loop at `:70`), take
   `World->GetAuthGameMode<AGrandpaNightGameMode>()`, read the **public**
   `AGrandpaNightGameMode::Threat` (`GrandpaNightGameMode.h:1426`), `LoadObject<UAnimSequence>(nullptr,
   TEXT("/Game/GN_Character/<LineId>"))`, then `Threat->PlayAnim(Anim, /*bLooping=*/false)`
   (`GNThreat.h:410`, public `BlueprintCallable`). Refuse loudly for an empty name, a missing
   asset, or no threat, in the existing refusal style. **Order matters:** the asset must not
   carry the `PlayAnim` key before the handler exists — the receiver refuses unknown actions
   with a named warning (`:403-404`).
5. Re-certify the cut (the endpoint's PLAN/`event_keys` lines, the mirrored-events count on a
   PIE night, the CS_03 eyes gate).

The C++ half alone would be dead code with zero emitters — which is why this lane did not land
it, and why step 4 and steps 1-3 cannot be split.

## 6. Verification record — what was run, what was not

**Run this session (bounded):**
- Engine-header checks listed in §2 (const-ness, overloads, `EKeys::Enter`).
- Product anchors: receiver action strings, `StopCutscene` return contract
  (`GNCutsceneEndpoint.cpp:956-981`: returns `true` only when `bPlaying` was true, clears it),
  `PlayAnim` signature and access (`GNThreat.h:410`), `Threat` member access
  (public, `GrandpaNightGameMode.h:1358` is the enclosing `public:`), credits anchors (§4),
  `git merge-base --is-ancestor` = 0.
- `LSP documentSymbol` on `GNCutsceneEndpoint.h`: parses, but clangd is in the known
  **stale-UHT state** (synthetic `FID_*` fields) and the LSP tool exposes **no diagnostics
  operation**. This is explicitly **not** compile evidence — per the project's own rule, only
  the build log is.

**Not run, per lane constraints:** UBT/build, editor, automation suite, cook, packaged run.

**UNVERIFIED:**
1. **Compilation** of all three files — no compiler ran.
2. **Runtime results** of the three new tests — no suite ran.
3. The **key → Tick link** (Enter actually skipping in a playing game) — PIE receipt owed;
   recipe in §3.5.
4. The **soft-lock release in a real cutscene** — headless has no player controller, so
   `SetPlayerInputLocked(false)` and the staged-hold release are exercised only by code path,
   not by a live lock.
5. Whether any **Blueprint subscribes to `OnGameplayFlag`** and what a skipped `GN_ScareArmed`
   means for the scare beat (Content/ out of scope).
6. **Credits runtime reachability** beyond the suite's `Success` line — the packaged click path
   was proven by w19/w73 and was not re-run in this lane.

## 7. Diff stat (this lane's files only)

```
 Source/GrandpaNight/GNCutsceneEndpoint.cpp         |  95 +++++++
 Source/GrandpaNight/GNCutsceneEndpoint.h           |  96 +++++++
 .../GrandpaNight/Tests/GNCutsceneEndpointTests.cpp | 277 +++++++++++++++++++++
 3 files changed, 468 insertions(+), 0 deletions(-)
```

Uncommitted, by lane rule. The repo-wide `git diff --stat` additionally lists
`Tests/GNSpatialDownmixTests.cpp` and `docs/ROADMAP.md` — other lanes' work, untouched here.
