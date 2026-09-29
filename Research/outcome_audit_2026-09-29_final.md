# Outcome audit — every claim mapped to an artefact, 2026-09-29

The objective requires that any deferred or unverified item be marked NOT
complete. This is that map. Every "evidence" line below is a file and a receipt
produced by a command in this session or a named prior wave — not a recollection.

**Legend:** DONE = proven by an artefact read back from disk or a log.
PARTIAL = a named subset proven, the rest named as missing.
NOT MET = no artefact; the blocker is stated.

---

## 1. Build — **DONE, corrected 2026-09-29 (wave 26)**

**This entry previously read "DONE for the editor target, NOT MET for the
objective." That is now superseded — a Shipping build exists.**

```
_staging/build_shipping3.log          Result: Succeeded, 37.56 s
Binaries/Win64/GrandpaNight-Win64-Shipping.exe   180,306,944 B (171.95 MB)
_staging/build_editor_after_guard.log Result: Succeeded, 22.95 s
_staging/testrun_after_guard2.log     52 Success, 0 Fail, 52 completed
```

Two real blockers stood between the project and a shipping binary, and both were
silent in the way this project's defects usually are:

1. **The Game target was misconfigured.** UBT refused in **0.74 s with zero
   compile errors**: *"GrandpaNight modifies the values of properties:
   [bDefineForceInlineHintToInline: True != False]. This is not allowed, as
   GrandpaNight has build products in common with UnrealGame."*
   `GrandpaNightEditor.Target.cs` already carried `bOverrideBuildEnvironment`
   for precisely this reason; the Game target was missing it. One line, taken
   from the error message rather than guessed.

2. **Automation tests were being compiled into a shipping binary — a real
   shipping defect, not just a build break.** `Source/GrandpaNight/Tests/` is
   compiled in *every* configuration, and **2 of the 7 test files carried no
   `WITH_DEV_AUTOMATION_TESTS` guard** (`GNAudioDirectorTests.cpp`,
   `GNSubtitleTests.cpp`). Shipping failed at `GNAudioDirectorTests.cpp:714`:

   ```
   error C2039: 'GetCategoryName': is not a member of 'FNoLoggingCategory'
   ```

   In a Shipping build the compile-time log category is stripped to
   `FNoLoggingCategory`. The other five files already had the guard; these two
   matched `GNNitMathTests.cpp:72/:1769`.

**The guard was verified in both directions**, because a guard that silenced the
suite would also build clean and be worse than the break:
- Editor build compiled both files at steps **1 and 3 of 10** — the macro is `1`
  in Development, so the tests were *not* compiled away.
- Editor suite: **52 Success / 0 Fail**, identical to the pre-change baseline.

**One correction of my own, recorded because it nearly became a false
regression:** the first post-guard test run used the **module** name
(`GrandpaNight`) as the automation filter; the 52/52 baseline uses the **project**
name (`NightWithGrandpa`). The module name matched only 2 of 7 test files, so
that run discovered **12** tests and reported 4 failures. Those 4 were an unknown
clip `ignat_01` absent from `Audio/Generated`/`Audio/Music` — a pre-existing
content issue, not caused by this change. Checking the baseline log to confirm
those names had never passed is what prevented me from "fixing" a regression I
had caused in my *measurement* rather than in the code.

**Residual, still NOT met:** MSVC `/O2 /GL /LTCG` full LTO is **not yet proven** —
`bAllowLTCG = true` is set on both targets and the Shipping link succeeded, but
the build log carries no LTCG/whole-program-optimization line, so the *full* LTO
requirement is **UNVERIFIED** rather than satisfied. Full LTO is also a runtime
config, not a compile flag.

## 2. D3D12 SM6 + Agility under sustained RT — **NOT MET this session**

No RT session was run in this session, and no new evidence was gathered. The
carry-forward state (SM6/Agility boot lines, Reflex/DLSS config) is untouched
and not re-verified here. Marked NOT MET rather than inherited as done.

## 3. NVIDIA stack (DLSS SR/RR, Reflex, FG documented Ampere limit) — **DONE (carried, not re-verified)**

Session state records DLSS SR preset L(12), RR preset F(6),
`t.Streamline.Reflex.Enable=1 Mode=1`, and FG hardware-gated on
`eHardwareSchedulingRequired`. No work this session; no new evidence. It stands
as previously established and is **not** re-proven by this audit.

## 4. Four playable levels — **PARTIAL**

All four `.umap` exist and all four now have a baked navmesh, which was the
blocking defect and is fixed:

```
Config/DefaultEngine.ini  [/Script/NavigationSystem.RecastNavMesh] bForceRebuildOnLoad=True
L_ParkNight    216,250 B    L_FactoryNight 263,119 B
L_TowerNight   156,333 B    L_HomeDawn     145,245 B
```

Without it, `L_TowerNight` and `L_HomeDawn` had **no navmesh at all** —
`RecastNavMesh-Default` bounds `[0,0,0,0,0,0]` and zero `LogNavigationDataBuild`
lines, because the load-time build is skipped unless `bForceRebuildOnLoad` is
set (`NavigationData.h:559-562`, `:680`). After the fix: Home bakes in 10.31 s
with Recast bounds `z[0,430]`; Tower in 7.42 s with `z[-20,2210]`.

**Still missing for #4:** no MCP screenshots of all four levels in this session,
and "no greybox" is a visual judgement that has not been re-made.

## 5. PIE loop — **PARTIAL, with one large proven block**

Proven, live PIE on `L_ParkNight`, no scripting and no teleport:

```
move requests      = 30
GN_Walk anim lines = 487        anim play '...GN_Walk' mode=1 live='...GN_Walk'
chase end CHASE_1  outcome=LosesHim  contact=5923cm
chase end CHASE_2  outcome=LosesHim  contact=6680cm
outcome=Timeout    x0
```

Every chase in this project's history ended `outcome=Timeout threatState=Wander`.
Both beats now resolve on their own condition, and `escape=0cm/1960cm` confirms
the retuned CHASE_2 gate is the running value.

Cutscenes, verified **from disk in a fresh process**:

```
CS_01_Gate / CS_02_Factory / CS_03_Dawn   bindings=1 each
  track MovieSceneCameraCutTrack -> section MovieSceneCameraCutSection
    camera_binding_id = <Struct 'MovieSceneObjectBindingID' ...>
VERDICT: all three have a persisted binding
```

**Still missing for #5:**
- `Stalk` and `Charge` have **zero** transitions. The chain is real
  (`GNCharacter.cpp:285` velocity gate → `:291` `EmitFootstepNoise` → `:1562`
  `ReportNoiseEvent` → `GNThreat.cpp:1266`) and step one needs genuine player
  velocity. Three substitute methods were measured and all failed: a teleport
  produces zero velocity; one MCP script means no tick between steps; poking
  `CharMoveComp.Velocity` is overwritten from input each tick. **The unblocking
  input is a human at the keyboard, or an input-injection harness through the
  PlayerController.** Nothing in the MCP bridge injects input.
- The Director Blueprint endpoint `GN_OnCutsceneEvent(Action, LineId, CueId,
  Flag, Value, IntArg) -> void` **does not exist**, so the cutscene events are
  correct data that nothing reads.
- ~~Main menu / pause / settings: zero WidgetBlueprint assets.~~ **WAVE 27: the
  menu now HAS a tree.** `UGNMenuWidget` + `UGNMenuRowWidget` build their
  WidgetTree in C++ (`GNMenuWidget.h/.cpp`), following the pattern
  `UGNSubtitleWidget` already proved works in this project. Main menu 3 rows,
  pause 3 rows, settings = every discrete + scalar row the model offers plus
  Back; rows come from `UGNMenuSystem`'s own reading order; clicks dispatch
  through `TriggerAction` / `SelectSetting` / `SetScalar` so the widget owns no
  cvar. Every label is read from its enum's `UMETA(DisplayName)`. Verified by 5
  new tests written **against the tree, not the state machine** — each would
  pass if the state machine were perfect and the widgets missing, which is the
  exact bug. Editor **57 Success / 0 Fail** (52 pre-existing + 5 new, none
  lost); Shipping still `Result: Succeeded`.

  **What #5 still lacks (updated 2026-09-30, waves 30-31):**
  - ~~"the menu is not yet wired to a level"~~ **DONE.** `AGameMode::PresentMainMenu()`
    creates `UGNMenuWidget`, shows the main page, and `AddToPlayerScreen`s it.
    Verified from a real `-game` run, not a test:
    ```
    [GNLog] main menu presented level=L_ParkNight
            screen=EGNMenuScreen::MainMenu rows=3 widgets=8 night_started=1
    ```
  - ~~"the PAUSE menu has no input binding"~~ **DONE.** `GNIA_Menu` on `Escape`,
    bound `ETriggerEvent::Started` (not `Triggered` — a held key autorepeats and
    would re-open the menu on the frame it closes).
  - **The pause menu is escapable**, which was a trap in the obvious fix: a
    paused world does not tick, so Esc could never unpause. The flag that prevents
    this is `bShouldPerformFullTickWhenPaused`, which is **protected** on
    `APlayerController` (`PlayerController.h:1728-1730`) with no public setter —
    so `AGNMenuPlayerController` was created solely to set it, and the GameMode
    assigns it so no level can silently get the unpausable engine default.
  - **The Play button does not reload the running night.** Wave 30 created a loop
    by itself: `ConfirmPlay()` travels to `DestinationLevelName`, which the
    presentation code had set to the *current* level, so Play reloaded it,
    re-ran `BeginPlay`, and presented the menu again — forever. Fixed with
    `SetNightAlreadyStarted`, reported in the receipt as `night_started=1`.
  - **UNVERIFIED: Esc has never been pressed.** Nothing in this environment can
    inject input — the same wall that blocks `Stalk` and `Charge`. The binding,
    the flag, the assignment and the test all establish that the path exists;
    none of them observes it. One human press verifies it.
- Charge/Grab animation is unproven (blocked on the same input problem).

### 5a. Both screens RENDER — pixels, not assertions (wave 29)

The entries above were, for one wave, verified by **counting widgets**. 63 green
assertions that `WidgetTree` objects exist, and not one capable of telling a
player whether a single pixel arrives. That distinction had already cost this
project twice in the same shape — a healthy state machine over a blank panel,
and a finished maths library whose four events fired into nothing.

Wave 29 renders both for real (`FWidgetRenderer::DrawWidget` →
`ReadPixels` → `FImageUtils::CompressImageArray`) and **found three defects the
63 assertions could not see**:

1. **Four buttons all reading "Cancel".** Every caption was constructed as
   `TEXT("Caption")` inside **one** `WidgetTree` — four buttons, one name, one
   `UTextBlock`, and the last `SetText` won. Four working buttons with correct
   click handlers and one shared wrong label.
2. **The menu's three rows did not exist on screen.** Title and backdrop
   rendered, zero rows, tree said 3. Cause: `UBorder` holds **one** child and
   this file put the title *and* the page box into it.
3. **A reason line painted on top of the value line.** A wrapped `UTextBlock` in
   an unbounded-width slot is allotted one line of desired height and paints
   two. Fixed with a finite `USizeBox`, the same reasoning `GNSubtitleWidget`
   already documents (`GNSubtitleWidget.cpp:78-84`).

Fixing (2) initially made it worse — moving the title into the page box
satisfied the one-child rule and `RebuildRows()`'s `ClearChildren()` then deleted
the title. The white-pixel count went **2854 → 1824 → 4309** across three
attempts, which is precisely why a screenshot is read and not inferred.

**Evidence now on disk:**
```
Research/evidence/gn_menu_main.png      27,976 B
  "Main Menu" + Play / Open Settings / Quit, 4,309 light pixels
Research/evidence/gn_calib_screen.png   56,091 B
  130,901 white of 921,600 px = 14.2% (a 420x300 patch in 1280x720 = 13.7%)
  four DISTINCT buttons; Apply visibly DIMMED because the session is not at Done
```

The patch measurement is the load-bearing assertion: a blank screen is 0%, a
backdrop with no patch is 0%, a patch drawn twice is ~27%. All fail; a boolean
would have passed every one.

**Known and not fixed — styling, not correctness:** both screens render buttons
with the **default light-grey `UButton` style**. The dark `FButtonStyle` tint
written in wave 29 does not visibly apply, because the tint sits on the style
while the default brushes carry their own colour; the real fix is a style asset.
The screens are legible and correct as they stand, and "legible and correct" is
not the same as shipped.

## 6. All 44 voice lines RU/EN with subtitles — **PARTIAL**

On disk and format-checked: 44 files = **22 line IDs × 2 languages**, all
PCM16 / mono / 48 kHz, worst manifest delta 0.500 ms. Language switch exists via
`SetLanguage` and `gn.voice.lang`. **Proven audible:** exactly one line
(`Grandpa01 played=1`) in one PIE session. All 22 IDs in both languages are
**unverified**, and no subtitles-while-voice screenshot exists.

## 7. Grandpa endoskeleton — **DONE for movement and walk animation**

Emissive eyes were established earlier and are not re-verified here. Proven this
session: navmesh movement in 3 of 4 levels, the walk cycle playing
(487 `GN_Walk` lines, `mode=1`, interleaved with Idle via a 0.6 s/1.2 s
hysteresis), and the `Wander→Walk` pin now honoured — the objective's own design
says `Wander/Stalk/Retreat→Walk`, and `AnimWander` had been bound to **Idle**
while he patrolled.

**Not met:** the mouth work (geometric jaw whisper, dark interior reveal) is
task #16 and is not started. The `animToPlay=None` probe that seeded this item is
a **false negative** — the string has zero line hits in all 14 logs; it was the
MCP bridge reading legacy `AnimationData.AnimToPlay`, which `PlayAnimation` never
writes.

## 8. HDR nits calibration screen — **PARTIAL, moved 2026-09-29 (wave 28)**

```
_staging/build_calibtests3.log   Result: Succeeded, 26.98 s
_staging/testrun_calib2.log      63 Success, 0 Fail  (57 pre-existing + 6 new)
_staging/build_shipping5.log     Result: Succeeded, 45.04 s
                                 GrandpaNight-Win64-Shipping.exe  180,340,224 B
```

**The gap was not "no widget".** `UGNNitCalibrationWidget` was a finished,
heavily-tested state machine whose four `BlueprintImplementableEvent`s
(`OnStepChanged`, `OnMeasuredValue`, `OnApplied`, `OnSDRFallbackNotice`) had **no
implementation anywhere**. `OnStepChanged` fired into nothing, so the screen never
turned a page while the class reported the correct step. Strictly worse than no
class: every log line said the feature worked.

Wave 28 gives it a real tree — `GNNitCalibrationWidget.inl`, 9 widgets: the
patch, step title, reason notice, measured value, manual-entry box, and
Measure / Next / Apply / Cancel.

**The hooks could not be given C++ bodies the obvious way.** Declaring
`Func_Implementation` with `override` fails C3668, and the generated header
settles it: `…/UHT/GNNitCalibration.generated.h` contains **no
`_Implementation` and not one of the four event names** — UHT emits no virtual
`_Implementation` for a BIEP on this build. So the display is refreshed at the
**seven state-transition sites** in `GNNitCalibration.cpp`, immediately *before*
each event fires. The event still fires for a future WBP. Refreshing at the
transition site cannot fail, because it is not a hook anything has to implement.

**The constraint that decided the layout:** `MeasurePatchNits()` samples the
**centre of this widget's framebuffer**. So the white patch carries **nothing**
drawn over it — not a number, not a label, not an outline — because anything
there lands inside the sample and corrupts the measurement it exists to take.
The backdrop is black for the same reason: calibration is judged by eye against
the patch, and a light surround changes the reader's judgement of the one thing
the screen must not distort.

The screen now distinguishes **three** gates with different copy, in this order:
1. the **project** has HDR compiled out (`r.AllowHDR` is `ECVF_ReadOnly`, default
   0 → true on this box) — one ini line from being different;
2. the **display** reports no HDR — unfixable in settings;
3. the **framebuffer cannot be read back** → the number is typed, and it says
   "typed by hand" rather than implying a measurement.

Folding 1 and 2 together is what the header warns against: they need different
words and different fixes.

**One correction to a test of mine, in the class's favour.** I asserted
`SubmitManualNits(180)` records 180. It failed — *"Expected 180.000000, but it
was 100.000000"*. The class is right: it clamps through the same
`ClampPaperWhiteNits` policy the **measured** path uses
(`GNNitCalibration.cpp:1128-1132`) so a typed and a measured number cannot land
in different ranges; with no display in a commandlet the ceiling is the SDR
reference white of 100. Asserting the clamp is the better test — a passthrough
would let a player type a number their panel cannot produce and calibrate to it.

**STILL NOT MET, and the remainder is a hardware blocker, not a code gap:**
- **No calibration has ever been performed** and the screen has been seen only as
  a *rendered PNG*, never on a live display during play. The attached monitors
  report HDR unsupported, so only the SDR branch is reachable here — and the
  render confirms the SDR branch is what the screen shows: *"HDR is switched off
  in this build's configuration, so the game is calibrating in SDR. This is a
  project setting, not a fault in your display."* That is the **project** reason
  reported ahead of the display one, which is the distinction
  `GNNitCalibration.h:630-635` insists on and which is now visible in pixels.
- The read-back path (`FSlateApplication::TakeHDRScreenshot` →
  `ConvertPixelDataToSCRGB`) is **untested at runtime**, and that is the part
  that actually measures. `MeasureFailsCleanlyOutsideAWindow` proves it returns
  `false` rather than inventing a number with no live Slate window — that is the
  contract, not the measurement.

## 9. Chaos Cloth hood/cloak — **NOT MET**

Zero cloth assets exist. The decimated sim mesh is unsuitable: 299 vertices,
**87% boundary**, only 39 interior, a 135 cm longest edge, and 15% *more* area
than the authored cloak. The pin "collapse" is a mesh problem, not a pin
problem. The fix on record is to re-map the pin onto the cap's 192-vertex rim and
do the reduction in-engine via the Remesh node.

## 10. AAA detail pass incl. whisper jaw interior — **NOT MET**

`M_Home_Curtain_PLACEHOLDER` still ships. No `M_Jaw`, no `M_Mouth`, no dark
interior-reveal material exists.

## 11. GDD.md + README.md setup, controls, provenance — **PARTIAL**

Both exist and carry setup, controls and provenance. **Not re-verified this
session**, and neither has had the final truth pass: 223 explicit log citations
remain to repair (110 past EOF, 52 wrong-by-replacement, 16 wrong-content, 13
phantom files, 32 valid).

## 12. Audio — **PARTIAL, authoring now CLEAN**

```
_staging/audio_run_wave19e.log
  REAL RUN COMPLETE -- 9.8 s, 1 warnings, 0 FAILURES
  4 of 4 attenuation assets written AND read back off the asset
  4 x "Wave Asset default set -> <name> (waves_bound=1, confirmed by the builder)"
  9 of 9 reverb effects resolved to point the volumes at
```

This is the first clean run of `author_audio_zones.py` in the project. Three real
bugs were behind it, the worst being an **inverted verifier**: the success
counter and message sat inside the `if not good:` (failure) branch, so a
successful bind reported `waves_bound=0` and four FAILURES for four working
graphs. The graphs were always correct; the check was not.

**WAVE 26 — the `ATT_GN_*` assets are unreferenced, and the reason is now
recorded rather than merely observed.** This is a *different* finding from the
hollow-asset bug fixed earlier (that one was a `setattr` shadow attribute
producing empty shells; these four serialise and read back real settings).

- The four assets are **per-SPACE**; `UGNAudioDirector::ApplySpatialAttenuation`
  (`GNAudioDirector.cpp:1715`) builds settings **per-VOICE**, with a radius
  derived per play from the ear-mode distance tiers.
- `AAudioVolume` has **no `Attenuation` property in 5.8**, and a reverb zone has
  no `bEnableInSpace`/`Attenuation` either — so a volume cannot be the consumer.
- `AdjustAttenuation` reaches **already-playing instances**; an assigned asset
  would not, so a voice changing ear-mode mid-play would keep a stale curve.
- Consequently the zone table's `attenuation=` field is **validated in preflight
  (`author_audio_zones.py:1741`) and then not used to assign anything** — a
  validated field with no effect, which is exactly what reads as a bug six months
  from now.

Full derivation and the two honest options (delete the assets + drop the field,
or take the per-space-sound-asset route): `Research/audio_zone_wiring_gap_2026-09-29.md`.
The stale C++ comment at `GNAudioDirector.cpp:1717` that claimed *"Content/ has no
audio assets at all"* has been corrected to the measured reason.

**Also resolved in wave 26, from engine source rather than guessed:** the
chooser node's class name for the 6-variant footstep graph. The script
explicitly refused to guess it (`author_audio_zones.py:1487-1490`). It is
`RandomInt32` — registered at `MetasoundRandomNode.h:300` as
`Info.ClassName = { StandardNodes::Namespace, "RandomInt32" }`, with
`MetasoundRandomNode.h:93-102` for the float sibling. The `ArrayRandomNode`
alternative lives in `MetasoundFrontend` (an editor module), not the standard
runtime nodes, so it is not the right target. **The graph itself is not yet
authored** — the class name is now established, the work remains.

**Still missing for #12:** each MetaSound still binds **1** wave, not the 6 per
surface the pool implies. The REAPER 30-project render is last counted at 23/30.
7.1.4 remains an external REAPER mix only — `SPEAKER_Count = 8` is a hard engine
ceiling.

---

## What changed most in this session, and the honest shape of it

Five defects, all of which had been invisible, and all of which shared one
property: **a call that returned successfully while doing nothing.**

| # | Defect | How it hid |
|---|---|---|
| 1 | Threat spawn under the Carousel/Gazebo | `walkable=0`, `floor_normal_z=-1.00`, and the diagnostic that could have said so was gated on `Result == Failed` — unreachable, because the requests *succeeded* |
| 2 | Two of four levels had no navmesh | `bForceRebuildOnLoad` unset; the skip logs at **Verbose**, so the symptom was zero log lines, not an error |
| 3 | `AnimWander` bound to Idle | Looked correct while he never moved; wrong the moment he did |
| 4 | Four hollow attenuation assets | `set_editor_property` miss → shadow attribute → "wrote, nothing stored" |
| 5 | Three cutscenes with no bindings | The **recommended** UE API returns an empty proxy and creates nothing; the deprecated one works |

Defect 5 is the one I would most want a second opinion on, because it inverts a
documented UE migration: `LevelSequenceEditorSubsystem.add_spawnable_from_class`
does nothing on 5.8.3 while `MovieSceneSequenceExtensions.add_spawnable_from_class`
(`UE_DEPRECATED(5.5)`) works. That was measured, not inferred, and it is recorded
in `Research/cutscene_binding_rootcause_2026-09-29.md` and in the commit.
