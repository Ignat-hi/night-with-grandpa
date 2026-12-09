# w19 loading-instantiate receipt — Q7 G1 (2026-12-09)

**Lane:** `loading-instantiate`. **Status:** implemented in the working tree, **not built, not run in an
editor, not committed** (lane rule: source lane only). Compile truth belongs to the gate build;
clangd output in this tree is stale UHT stubs from other lanes' concurrent edits and is ignored
per the brief.

**Line numbers below were measured this session** (`grep`/`Read`, 2026-12-09) in
`E:\GNight` and will drift as other lanes edit the same tree — re-measure before quoting.

**Owned paths touched, and nothing else:**
`Source/GrandpaNight/GNLoadingScreen.h`, `GNLoadingScreen.cpp`,
`GrandpaNightGameMode.h`, `GrandpaNightGameMode.cpp`,
`Tests/GNLoadingScreenTests.cpp`, and this receipt.

**Sister-lane hardening preserved, not regressed:** the `bLoadAttempted` member and the two-arm
`CanDismissNow` landed by the loading-fix lane are untouched and were re-read before editing —
`GNLoadingScreen.h:857` (member), `GNLoadingScreen.cpp:1557` (set in `BeginLoadForArea`, def.
`:1535`), `:1665` (cleared in `AdvancePhase`), `:1918-1958` (`CanDismissNow`, refusal arm
`:1953-1956`).

---

## 1. What changed

| File | Lines | What |
|---|---|---|
| `Source/GrandpaNight/GNLoadingScreen.h` | `871-890` | New plain-C++ helper `GNLoadingPhaseForLevelName(const FString& CleanLevelName, EGNLoadingScreenPhase& OutPhase)`: the flow owner's one mapping step. Returns **false and leaves the caller's out-param untouched** for anything that is not one of the four authored maps — no default phase (a default would put a false area on the hero line AND pin the screen, since an un-asked screen sits in `NoSource` with `bLoadAttempted=false`, which `CanDismissNow` refuses forever). Case-insensitive. |
| `Source/GrandpaNight/GNLoadingScreen.cpp` | `806-841` | The implementation: one static table (`L_ParkNight`→Park, `L_FactoryNight`→Factory, `L_TowerNight`→Tower, `L_HomeDawn`→Home), `ESearchCase::IgnoreCase`, `return false` fallthrough with the no-default-phase comment. |
| `Source/GrandpaNight/GrandpaNightGameMode.h` | `782-841` | The seam block: `PresentNightStartLoadingScreen()` (`:803`), `TickNightStartLoadingScreen()` (`:813`), `UPROPERTY(Transient) TObjectPtr<UGNLoadingScreen> NightStartLoadingScreen` (`:819-820`), `UPROPERTY(EditAnywhere, BlueprintReadOnly) float NightStartLoadingDwellSeconds = 0.75f` (`:828-829`), `bool bNightStartLoadingArmed = false` (`:841`). Also `class UGNLoadingScreen;` forward decl (`:31`, top of file). |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | `16` | `#include "GNLoadingScreen.h"`. |
| | `729-738` | `BeginPlay`, immediately after `PresentMainMenu()`: `bNightStartLoadingArmed = (MenuWidget != nullptr);` — the flag is armed only when a front end actually came up, so a session with no menu arms nothing and shows no screen (there is no Play to wait for). |
| | `1001-1038` | `TickNightStartLoadingScreen()`: consumes the seam once per night (fires when `ResolveMenuSystem()` is null or `!Menu->IsMenuOpen()`), then asks the class's own `CanDismissNow()` and, on true, `RemoveFromParent()` + clears the pointer + logs `loading screen removed dwell_s=… (CanDismissNow true)`. |
| | `1041-1122` | `PresentNightStartLoadingScreen()`: once-per-night guard; world/teardown guard; `GetFirstPlayerController()` + `GetLocalPlayer()` guard (the same precondition `CreateWidget` checks); resolves the phase via `GNLoadingPhaseForLevelName(NightLevelName, …)` and **logs-not-shows** for an unknown level; `CreateWidget<UGNLoadingScreen>`; `SetMinimumDwellSeconds(NightStartLoadingDwellSeconds)`; package path `UWorld::RemovePIEPrefix(World->GetOutermost()->GetName())`; `BeginLoadForArea(Phase, FSoftObjectPath(PackageName))` (return value logged, not branched on — a refused source is still a screen and still dismisses through the refusal arm); `AddToPlayerScreen(ZOrder 150)`; stores the pointer; logs `loading screen shown level=… phase=… package=… load_started=… dwell_s=…`. |
| | `1888-1891` | The `Tick()` call, next to `EnsureHudWidget()` and **above** the night-over early-out (a night that resolves during the dwell must not leave the screen pinned over the result). |
| `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` | `2810-3010` | Three new tests appended before the final `#endif` (`:3012`). The 13 pre-existing tests are untouched. |

The seam itself, in one paragraph: this product has **no level travel on the Play path**
(`PresentMainMenu` pauses the world and marks the night already started; `UGNMenuSystem::ConfirmPlay`
resumes in place). A paused world does not tick the GameMode, so the open-menu state is never
observable from `Tick`; the first tick that runs with the menu gone **is** the Play transition.
`bNightStartLoadingArmed` is that memory, and it is consumed the frame it fires. This is also
correct for the Escape-from-main-menu route, which the menu system documents as the same outcome as
Play (`GNMenuSystem.cpp:1231-1243` — `CloseMenu(night starts, same outcome as Play)`).

Widget layering: Z 150 — above the HUD (10) and the night, below the pause menu (200). The main
menu (100) is already closed on this path.

---

## 2. No new soft-lock — every reachable state enumerated

| State | Outcome |
|---|---|
| Menu never closes | Flag stays armed, no screen is created. Nothing to hang. |
| Level not one of the four | No screen at all (would otherwise draw a false area and pin itself — see §1). |
| `BeginLoadForArea` returns false (null path / no AssetManager) | Screen still shown in `NoSource` with `bLoadAttempted=true`; dismisses after the same minimum dwell through the refusal arm (`GNLoadingScreen.cpp:1953-1956`). |
| `RequestAsyncLoad` fails asynchronously | Engine still completes the handle: `FStreamableHandle::CompleteLoad()` sets `bLoadCompleted = true` even when `Error.IsSet()` (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\StreamableManager.cpp:1299-1339`), so the completion arm fires. An invalid handle falls to the refusal arm instead. No stuck Streaming. |
| Night resolves during the dwell | Removal call sits above the night-over early-out, so the screen is removed on the tick after dismissal is owed. |
| World tearing down | `bIsTearingDown` guard in Present; the widget dies with the world regardless. |
| Pause menu opened during the dwell | Screen sits at Z 150 under the menu (200); the player can use the menu normally; removal waits for resume (paused world does not tick) and happens on the first resumed tick. No input is captured by the loading screen (it is display-only), so the pause menu is fully usable. |

The class still never removes itself; the removal is the class's own predicate asked by its flow
owner. No timer-based teardown anywhere.

---

## 3. Proven headlessly (assertions in `GNLoadingScreenTests.cpp:2810-3010`)

1. `NightWithGrandpa.Loading.Seam.LevelNameMapsToTheAuthoredArea` (`:2832-2887`): all four names map
   to their phases with the out-param **seeded to a guaranteed-different value** (so a function that
   returns true without writing cannot pass — for the Home row the seed is Park); lower-case
   `l_parknight` maps to Park; `L_Nowhere` is refused **and leaves the out-param untouched**;
   empty string refused.
2. `NightWithGrandpa.Loading.Seam.InstantiatesDrivesAndDismisses` (`:2889-2966`): `NewObject` screen
   starts with no tree (`GetBuiltWidgetCount()==0`, the documented construction contract) →
   `EnsureTree()` builds `UGNLoadingScreen::LoadBearingWidgetCount` widgets → level name maps →
   a **real resident package** (`/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial`, forced
   with `LoadSynchronous`) → `BeginLoadForArea` true and `GetPhase()` is the mapped phase → one
   tick's worth of work in `NativeTick` order (`AdvanceDwell(0.016)` then `PollProgress()`) reports
   `Complete` and `GetBarPercent()==1.0` → teardown predicate at the boundary: false while the dwell
   is owed, false at `owed-0.01`, **true** at `+0.02`. This is the exact pair of calls
   `PresentNightStartLoadingScreen` makes and the exact predicate `TickNightStartLoadingScreen` asks.
3. `NightWithGrandpa.Loading.Seam.RefusedSourceStillDismisses` (`:2968-3010`): null path →
   `BeginLoadForArea` false, state genuinely `NoSource`, not instantly dismissible, still held at
   0.74 s, **dismissible at +0.02** — the G2 arm, asserted through the seam's own predicate.

## 4. UNVERIFIED — deferred to the editor/PIE gate (do not read as delivered)

- **Compilation.** No build was run by this lane. The gate build is the first compile truth.
- **`CreateWidget<UGNLoadingScreen>` + `AddToPlayerScreen`** — both need a local player; the test
  file records this at `:2821-2824`. The actual instantiation path, the Z-order 150 layering, and
  `AddToPlayerScreen` returning true are PIE checks.
- **`NativeTick` actually running on the widget** — the headless test drives `AdvanceDwell` /
  `PollProgress` in the same order `NativeTick` does (`GNLoadingScreen.cpp:2163`), but never the tick
  itself.
- **The seam firing in a real session** (`BeginPlay → menu → Play/Escape → first tick`). Headlessly
  the GameMode is not constructed (no local player), so `bNightStartLoadingArmed` and the
  menu-closed gate have no assertion; they are code-read only.
- **`UWorld::RemovePIEPrefix` under real PIE** — engine source (`World.h:4457`, `World.cpp:9338`)
  and project precedent (`GNDifficultyProfile.cpp:292`), not a run.
- **Render:** the hero line / bar legibility and contrast, and how a 0.75 s screen reads over the
  opening frame of `CS_01_Gate`. The render gate needs a capture; none was taken.
- **`NightStartLoadingDwellSeconds` is a tuning default (0.75 s), not a measured value.** The screen
  covers roughly the first 0.75 s of the intro cutscene, which reads naturally as an area title
  card — deliberate, and adjustable from the GameMode's data without touching the widget.

---

## 5. Sabotage recipes — one line per new test

| Test | Sabotage | Expected red |
|---|---|---|
| `LevelNameMapsToTheAuthoredArea` | In `GNLoadingPhaseForLevelName`'s fallthrough, replace `return false;` with `OutPhase = EGNLoadingScreenPhase::Park; return true;` | both refusal assertions (`an unknown level is refused…` and `an empty name is refused too`) — the seeded-untouched `TestEqual` also fails on `L_Nowhere` |
| `InstantiatesDrivesAndDismisses` | Make `UGNLoadingScreen::CanDismissNow()` return `false` unconditionally | `the GameMode removes the screen exactly when the dwell is spent…` (final `TestTrue`) |
| `RefusedSourceStillDismisses` | Delete `bLoadAttempted = true;` in `BeginLoadForArea` (`GNLoadingScreen.cpp:1557`) | `a refused source becomes dismissible after the same minimum dwell…` (final `TestTrue`) |

The seam gate itself (the `Menu->IsMenuOpen()` check and the armed flag) has **no headless sabotage
recipe** because it has no headless assertion — it is PIE-gated (§4); deleting it would change no
test outcome, which is exactly why it is listed as UNVERIFIED rather than claimed proven.
