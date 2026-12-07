# W99 review — RV11: NIT / display calibration

**Lane:** read-only review, one report file.
**Engine:** `E:\fortnite\UE_5.9` (UE 5.9 Preview 2), re-read this session.
**Files read in full:** `Source/GrandpaNight/GNNitCalibration.cpp` (1336 lines),
`GNNitCalibration.h` (972), `GNNitCalibrationWidget.inl` (632),
`Tests/GNNitCalibrationWidgetTests.cpp`, `Tests/GNNitMathTests.cpp`, plus the owning
menu path (`GNMenuSystem.cpp`, `GNMenuPlayerController.*`, `GNCharacter.cpp`),
`GNGameUserSettings.h/.cpp` and the UE 5.9 engine sites cited below.
**No source file was edited. No build, no editor, no commit.**

---

## HIGH

### H1 — The page title never advances; the wizard is permanently on "SDR 1/4"

- **Location:** `Source/GrandpaNight/GNNitCalibrationWidget.inl:402-403` (the only write to
  `StepText`), `GNNitCalibrationWidget.inl:496-562` (`RefreshDisplay` never touches it),
  `GNNitCalibration.h:931` (`CurrentStep` defaults to `SDR_SetBlackPoint`).
- **What the code does:** `StepText` is created once, at tree-build time, with
  `StepLabel(CurrentStep)`. At that moment `CurrentStep` is the member default
  `EGNCalibStep::SDR_SetBlackPoint`, because `BuildWidgetTree()` runs from `Initialize()`
  before any caller can call `BeginCalibration()`. Every later page change goes through
  `RefreshDisplay()`, which rewrites the notice, the value and the button states but never
  `StepText->SetText(...)`.
- **Failure scenario:** open the screen and press Next three times. The body shows the
  paper-white page, the highlight page, the verify page; the title stays
  "SDR 1/4 — Scene Level (black point)" for all of them. On a machine where
  `BeginCalibration()` selects the HDR branch (`GNNitCalibration.cpp:810-811`), the title is
  still the SDR page-1 label for all three HDR pages. The player cannot tell which page they
  are on, so the 4-step wizard is not a wizard.
- **Spec evidence:** this is the exact failure the class was built to end —
  `GNNitCalibration.h:828-833`: *"a state machine that advanced correctly while the screen
  stayed blank… fixed the same way, by building the tree here in C++"*. The widget test's own
  comment asserts the opposite of the code, `Tests/GNNitCalibrationWidgetTests.cpp:145-147`:
  *"RefreshDisplay reads it from there rather than typing it"* — but the test body only reads
  the enum's `DisplayName`s (`:148-180`) and never checks the widget's label at all, which is
  why the suite stays green.
- **Confidence:** High. `StepText` is a `UPROPERTY` with no other assignment anywhere in the
  three files (grep: one write, at `.inl:402`).

### H2 — Measure samples the wrong screen rectangle: patch-local pixels are passed where widget-local pixels are required

- **Location:** `GNNitCalibrationWidget.inl:576-582` (caller) vs
  `GNNitCalibration.cpp:1024-1039` and `GNNitCalibration.h:725-729` (contract).
- **What the code does:** `HandleMeasure()` takes `Patch->GetCachedGeometry()` and passes
  `GetLocalSize() * 0.5f` as the centre. `GetLocalSize()` is the patch's own size (420×300),
  i.e. a *patch-local* coordinate of roughly (210,150). `MeasurePatchNits()` documents and
  implements the rect as *this calibration widget's* pixels: `TakeScreenshotCommon` adds the
  target widget's absolute position to the rect before reading
  (`SlateApplication.cpp:4509-4524`), so the origin must be the calibration widget's top-left,
  not the patch's.
- **Failure scenario (concrete, from the measured layout):** the 1280×720 render documented
  at `.inl:321-334` places the patch's left edge at x = 430 and the patch occupies roughly
  y = 18…318. The rect actually sampled is centre (210,150) ± (147,105), i.e.
  **(63,45)–(357,255) — entirely in the black backdrop to the left of the patch.** The
  "measure the white patch" button measures the black surround. On the black-point page that
  reads ~0 nits and looks plausible; on the paper-white page it reads ~0 and the UI falls back
  to "no measurement yet" (`GNNitCalibrationWidget.inl:539-542`), so the paper-white step can
  essentially never be measured. If the widget has not been painted yet,
  `GetCachedGeometry()` is zero-sized and the fallback samples the top-left corner instead
  (`.inl:574-582`).
- **Spec evidence:** `GNNitCalibration.h:727-728` — *"Coordinates are in THIS WIDGET's
  pixels"*; `.cpp:1024-1026` repeats it; the engine's offset at
  `E:\fortnite\UE_5.9\Engine\Source\Runtime\Slate\Private\Framework\Application\SlateApplication.cpp:4519-4524`.
  `.inl:570-573` claims the patch's cached geometry supplies that coordinate, which conflates
  size with position.
- **Confidence:** High on the coordinate-space mismatch (the rect cannot intersect the patch
  at the documented x = 430); the exact y of the patch changes with layout, but the x range
  63…357 never reaches 430.

### H3 — HDR Apply reverts the just-calibrated paper white and re-pushes only the peak

- **Location:** `GNNitCalibration.cpp:1277-1282` (revert-then-set), `:1206-1231` (commit),
  `GNGameUserSettings.cpp:2974-2999` (revert), `:2649-2675` (`SetHDROutput`).
- **What the code does:** the HDR commit at `:1223-1231` writes the working fields and
  persists them. Then `:1279` calls `RevertHDROutputCalibration()`, which restores the
  **pre-session** paper white, peak, UI luminance and HDR enable state
  (`GNGameUserSettings.cpp:2981-2991`) and persists that restoration. `:1280` then calls
  `SetHDROutput(true, PeakToApply)`, which writes only the peak and the enable flag
  (`:2660-2674`) — it never touches paper white. `:1281` persists again.
  The comment at `:1268-1276` says *"the committed pair is pushed straight back on top"*, but
  the pair is two values and only one is pushed.
- **Failure scenario:** on an HDR-capable machine, open the HDR branch, move the paper-white
  slider from 200 to 120 (live `PushWorkingHdrValues` → `SetPaperWhiteNits`), press Apply.
  The log/report says paper white 120; the persisted config ends with the pre-session 200 and
  the new peak. `OnApplied(PaperWhiteToApply, …)` reports 120 — a number that was not written
  and was not persisted, contradicting `GNNitCalibration.h:689-691` (*"The two numbers are
  what was actually written and persisted"*).
- **Spec evidence:** `GNNitCalibration.h:598` (*"Commit the measured values, persist them"*);
  `GNGameUserSettings.cpp:2649-2675` (`SetHDROutput` touches `bUseHDRDisplayOutput` and the
  peak only), `:2981-2982` (revert restores `SavedHDROutputNits` and
  `SavedHDRPaperWhiteNits`).
- **Severity note:** unreachable on this machine because `r.AllowHDR` is off
  (`GNNitCalibration.h:611-613`), which is precisely why the defect survives — the HDR branch
  has no runtime or test coverage anywhere.
- **Confidence:** High (read directly from the two implementations).

### H4 — SDR Apply persists nothing: the only reachable branch's calibration is lost on relaunch

- **Location:** `GNNitCalibration.cpp:1178-1187` (`CommitSDRValues`), `:1233-1265` (SDR apply
  arm), `:1189-1190` / `GNNitCalibration.h:598`.
- **What the code does:** both SDR controls are **console variables**
  (`r.DefaultFeature.AutoExposure.Bias`, `r.HDR.Display.OutputDevice`), written with
  `IConsoleVariable::Set(..., ECVF_SetByGameSetting)` and verified by read-back
  (`.cpp:768-800`). Nothing writes them to any config. The `ApplyHDRSettings()` /
  `SaveSettings()` calls in the SDR arm (`:1263-1264`) persist the **HDR fields only** — the
  comment at `:1259-1262` says so explicitly. `UGameUserSettings::SaveConfig` cannot persist a
  bare cvar that is not one of its `UPROPERTY(config)` fields.
- **Failure scenario:** a player calibrates scene level and highlight transfer (the two SDR
  pages), presses Apply, plays, quits, relaunches. The exposure bias is back at the
  `DefaultEngine.ini` value and the transfer is back at 0; nothing the player did survives.
  On this machine that is the whole feature, because the HDR branch is unreachable.
- **Spec evidence:** `GNNitCalibration.h:598` — *"Commit the measured values, **persist
  them**, fire OnApplied, close."* The class's own comment at `.cpp:1235-1237` only claims
  the values are written live and read back, not persisted; the public contract is therefore
  false on the branch that actually ships.
- **Confidence:** High.

### H5 — Apply and Cancel do not close the screen, despite both API contracts; after Apply the page is a dead end except Esc

- **Location:** `GNNitCalibration.cpp:1189-1290` (`ApplyCalibrationAndClose` — no
  `RemoveFromParent`, no owner notification), `:1292-1331` (`CancelCalibration` — same),
  `GNNitCalibrationWidget.inl:545-561` (button enablement), `GNNitCalibration.h:594-600`.
- **What the code does:** both functions end at `bCalibrationActive = false; CurrentStep =
  Done;` and refresh the display. Neither removes the widget nor tells the menu. The buttons
  are then set by `RefreshDisplay`: Next/Measure disabled, Apply disabled (not active), and
  **Cancel is never disabled by `RefreshDisplay` at all** — but `CancelCalibration()` now
  early-returns on `!bCalibrationActive`, so it is a button that looks live and does nothing.
  The widget's own `CalibrationWidget` reference in `GNMenuSystem` stays non-null until the
  menu closes it.
- **Failure scenario:** player presses Apply at Done. The screen stays up, showing the Done
  state; every control is inert except Cancel, which is also inert. The only exit is Esc
  (`GNCharacter.cpp:861-866` → `CloseMenu()` → `CloseNitsCalibration()`), which closes the
  **whole menu** and resumes the game, not the settings page the calibration was opened from.
  A player who presses Cancel instead gets the same dead page. This is the "button that
  appears to work and silently does not" class the file itself names at `.inl:546-548`.
- **Spec evidence:** `GNNitCalibration.h:594` (*"Restore every snapshotted value exactly and
  **close**"*) and `:598` (*"…fire OnApplied, **close**"*). The actual closer is
  `GNMenuSystem.cpp:1318-1345` (`CloseNitsCalibration`), which only runs from the menu's own
  `CloseMenu`/`BackFromSettings`, never from the widget.
- **Confidence:** High.

---

## MEDIUM

### M1 — Measurements are inherited across pages, contradicting the code's own comment

- **Location:** `GNNitCalibration.cpp:1148-1167` (advance), `:815` (`LastMeasuredNits` reset
  only in `BeginCalibration`).
- **What the code does:** `AdvanceToNextStep()` files `LastMeasuredNits` into the slot for the
  page being left, but never clears `LastMeasuredNits`. The comment at `:1148-1150` claims
  *"A page with no reading stores zero rather than the last page's number, so a skipped page
  can never inherit a stale measurement"* — the opposite is true.
- **Failure scenario:** on SDR, measure page 1 (black point) → `LastMeasuredNits = 2.0`.
  Press Next without measuring page 2 → `MeasuredPaperWhiteNits = 2.0`. Skip page 3 → the
  same number becomes the peak. Apply then reports `MeasuredPaperWhiteNits` (2 nits) as the
  paper white (`:1252`) and `MeasuredPeakNits` (2 nits) as the peak (`:1253-1255`).
  One measurement is filed under three different names.
- **Spec evidence:** the comment is the spec; `GNNitCalibration.h:585-589` says each page
  takes *its own* measurement. The same number reappearing under later names also defeats the
  "a skipped page can never inherit" guarantee.
- **Confidence:** High.

### M2 — The read-back buffer is crop-local, but the mean indexes it with request coordinates

- **Location:** `GNNitCalibration.cpp:1059-1075` (`Region` + `AverageLinearLuminance`),
  `:352-398` (the averaging helper).
- **What the code does:** `TakeHDRScreenshot` returns a buffer whose origin is
  `ScreenshotRect.Min` and whose size is `OutSize` (`SlateApplication.cpp:4519`,
  `:4550-4552`, `:4576-4578`). The code then builds `Region` by clipping the *request* rect
  against `(0,0,OutSize)` — which leaves `Region.Min` equal to the request's nonzero origin —
  and passes it to `AverageLinearLuminance(Pixels, Region, OutSize.X)`, which indexes the
  crop from row 0 / column 0. The mean is therefore taken from a sub-rectangle shifted by
  `Region.Min` within an already-cropped buffer.
- **Failure scenario:** with a uniform white patch the shifted rectangle still averages 1.0,
  so the bug is invisible today — but any non-uniform patch (the verify ramp the class claims
  to show, a vignette, a partially covered patch) returns a mean of the wrong pixels. It also
  makes the `Region.IsEmpty()` guard at `:1070` effectively unreachable and duplicates the
  engine's own size/data test at `SlateApplication.cpp:4579` (`:1054-1057`).
- **Spec evidence:** engine crop-origin semantics above; `GNNitCalibration.cpp:361-366` even
  documents that `Clip` collapses on no overlap, which shows the coordinate frame was
  considered but the buffer origin was not.
- **Confidence:** High on the indexing mismatch; Medium on the visible impact today (masked
  by the uniform patch and by H2 reading the backdrop).

### M3 — The manual-entry fallback is dead UI: nothing submits the typed value

- **Location:** `GNNitCalibrationWidget.inl:413-424` (entry built), `:611-632`
  (`HandleManualSubmit`, no caller), `GNNitCalibration.h:507` (`UseTyped` enum member,
  never used), `.inl:426-437` (only four buttons are created).
- **What the code does:** the `UEditableTextBox` is constructed and placed, but no
  `OnTextCommitted`/`OnTextChanged` handler is bound (grep over `Source/` finds no
  `SetOnTextCommitted` and no reference to `HandleManualSubmit` outside its own definition),
  and there is no "Use Typed Value" button even though the enum defines one. Typing a number
  and pressing Enter does nothing.
- **Failure scenario:** on a machine where `IsReadBackAvailable()` is false, the header's
  prescribed fallback is *"the caller must then use SubmitManualNits()"*
  (`GNNitCalibration.h:769-770`, `:657-662`). The built tree offers a text box that accepts
  the number and then discards it; the only path that would consume it is unreachable.
  (A Widget Blueprint could call `SubmitManualNits` directly — the C++ screen that ships
  cannot.)
- **Spec evidence:** as above, plus the project's own "no dead code / no stubs" rule.
- **Confidence:** High (exhaustive grep: `HandleManualSubmit`, `UseTyped`, `ManualEntry`).

### M4 — `MeasuredBlackNits` is write-only, and the "Verify" page does not verify anything it promises

- **Location:** `GNNitCalibration.h:535-536` (page spec: *"report black, paper white and
  clipping"*), `.cpp:1154` (write), `.h:953` (declaration), `:816` (reset); no read anywhere
  (grep `MeasuredBlackNits` returns exactly the declaration, the reset and the assignment).
- **What the code does:** the verify page's only display is the shared `ValueText`, which
  shows `LastMeasuredNits` — and `AdvanceToNextStep`'s switch records nothing for a verify
  page (`:1164-1166`). There is no clipping count, no black report, no paper-white report.
- **Failure scenario:** the player reaches SDR 4/4 "Verify". With no measurement since the
  last page turn, the screen says "no measurement yet"; if they press Measure it shows one
  nits number, not the three the page exists to show. `MeasuredBlackNits` — presumably the
  value the verify report was meant to use — can never be read by any UI, C++ or Blueprint
  (there is no getter).
- **Confidence:** High.

### M5 — SDR page 3 ("Highlight Transfer") cannot change anything the player sees, and a refused write is invisible

- **Location:** `GNNitCalibration.cpp:964-974` (`SetWorkingOutputTransfer`), `:1178-1187`
  (`CommitSDRValues`), `GNNitCalibrationWidget.inl:545-561` (no `bLastWriteVerified`
  display); engine: `SceneViewport.cpp:2128`, `:2165`; `RenderCore.cpp:475-490`.
- **What the code does:** the page writes `r.HDR.Display.OutputDevice`. That cvar is read
  only by `HDRGetDefaultMetaData` (`RenderCore.cpp:485-490`), and the resulting format is
  copied into the viewport's cached `DisplayOutputFormat` only inside
  `FSceneViewport::UpdateViewportRHI` (`SceneViewport.cpp:2165`). The tonemapper consumes the
  cached member, not the cvar. Nothing in the calibration path recreates the viewport (the
  SDR apply arm only calls `ApplyHDRSettings`/`SaveSettings`), and the cvar is not persisted
  anywhere, so the value is gone on relaunch before it could ever take effect.
- **Failure scenario:** move the highlight-transfer control on SDR 3/4 and press Apply: the
  image does not change, now or after a restart. The class's rule at
  `GNNitCalibration.h:701-704` is *"Each applies immediately, because a calibration the
  player cannot see change is not a calibration."* Additionally, if the write is refused by
  a stronger `[SystemSettings]`/device-profile source, `WriteCVarInt` returns false and
  `bLastWriteVerified` records it — but the shipped tree never renders that verdict, so the
  refusal is silent exactly as the file warns at `.cpp:776-781`.
- **Confidence:** High on the cvar→viewport indirection and on non-persistence; the
  "refused write is invisible" half is High by inspection of `RefreshDisplay`.

### M6 — Every working setter silently re-opens a finished calibration session

- **Location:** `GNNitCalibration.cpp:901-907` (`EnsureSessionStarted`), `:956-1007` (the four
  setters), `:1284-1285` / `:1326-1327` (`bCalibrationActive = false` at Apply/Cancel).
- **What the code does:** all four `SetWorking*` entry points call `EnsureSessionStarted()`,
  which calls `BeginCalibration()` whenever `bCalibrationActive` is false. After Apply or
  Cancel the session is inactive but the widget is still on screen (H5), so any WBP slider
  still bound to these functions re-enters calibration: on SDR it resets `CurrentStep` to
  page 1 and zeroes all measurements; on HDR it calls `BeginHDROutputCalibration()` again,
  taking a **new** snapshot of the post-apply state.
- **Failure scenario:** the design says "the UMG sliders call these"
  (`GNNitCalibration.h:701-704`). A slider bound to `SetWorkingPaperWhiteNits` that ticks
  after Apply turns the Done screen back into page 1 and discards the reported result;
  pressing Apply a second time then commits values seeded from the post-apply state, so
  Cancel can no longer return to the original session.
- **Spec evidence:** `GNNitCalibration.h:580` only makes `BeginCalibration` idempotent while
  a session is active; nothing documents re-entry after Done. The "close" contract (H5) is
  what would normally prevent it.
- **Confidence:** High on the code path; Medium on how often a WBP would tick a slider after
  Apply (the C++ tree has no sliders at all — this bites the Blueprint layer the class is
  written for).

---

## LOW

### L1 — `ClampPeakNits` can exceed the display ceiling for a reason its documentation does not allow

- **Location:** `GNNitCalibration.cpp:481-493`; `GNNitCalibration.h:444-450`.
- **Detail:** `Hi = min(InMaxNits, display)`, `Lo = max(InMinNits, ceil(paper white))`, and
  `if (Hi < Lo) Hi = Lo`. On an HDR panel reporting 400 nits with the policy floor
  `MinPeakNits = 1000` and a paper white of 100, `Lo = 1000 > Hi = 400`, so the function
  returns 1000 — above the panel's reported maximum. The header justifies exceeding the
  ceiling **only** when paper white conflicts with it; here paper white does not. Either the
  policy floor should win by design (then the header should say so) or the result should stay
  at the display ceiling.
- **Confidence:** High on behavior, Medium on intended policy.

### L2 — The "read-back unavailable, type the value" notice is shadowed by the SDR notice

- **Location:** `GNNitCalibrationWidget.inl:501-521` (`if (!IsHDRAvailable()) … else if
  (!IsReadBackAvailable())`), `GNNitCalibration.h:657-662`.
- **Detail:** on this machine `IsHDRAvailable()` is always false, so the first branch always
  wins. If the read-back is also unavailable (no live window, first frame, a WBP host), the
  player is told only that the game is calibrating in SDR and is never told the number must
  be typed — the one thing the header says the UI *has to* say. Both conditions can be true
  at once and the copy is not composed.
- **Confidence:** High.

### L3 — `ApplyCalibrationAndClose` can be called from any page

- **Location:** `GNNitCalibration.cpp:1189-1194`.
- **Detail:** the function checks `bCalibrationActive` but not `CurrentStep == Done`. The
  button is gated (`RefreshDisplay` enables Apply only at Done), but the function is
  `BlueprintCallable`; a Blueprint call mid-wizard applies the working values while the
  `Measured*` fields are empty and reports derived defaults as a calibration. A one-line
  guard would make the contract structural rather than a property of one button.
- **Confidence:** High.

### L4 — The measurement-path documentation cites a 5.8 call graph that the 5.9 engine does not have

- **Location:** `GNNitCalibration.h:762-767`, `:731-733`, `:916-917`;
  `GNNitCalibration.cpp:1044-1048`.
- **Detail:** the header says `TakeHDRScreenshot` internally calls
  `GeneratePathToWidgetChecked` (hard `check`) and that the pre-flight
  `GeneratePathToWidgetUnchecked` "makes the fatal unreachable". In UE 5.9,
  `TakeHDRScreenshot` (`SlateApplication.cpp:4556`) calls `FindWidgetWindow` and then
  `TakeScreenshotCommon`, which uses `GeneratePathToWidgetUnchecked` at `:4509` — there is no
  checked lookup on this path at all. The cited line numbers are also stale: the
  implementation is `:4556` (not `:4452`), the size/data verdict is `:4579` (not `:4472`), and
  `GeneratePathToWidgetChecked` is `:3406` (not `:3310-3317`). The pre-flight check is
  harmless but its stated justification is false; a future reader will keep it for a fatal
  that cannot happen, or remove it for a reason that no longer exists.
- **Confidence:** High (engine source read this session).

### L5 — SDR paper-white input pollutes a nits-named field; `BeginCalibration` refreshes twice

- **Location:** `GNNitCalibration.cpp:976-995`, `:885-898`.
- **Detail:** `SetWorkingPaperWhiteNits` assigns `WorkingPaperWhiteNits = InNits` before the
  branch test; on SDR `InNits` is an EV offset, so `GetWorkingPaperWhiteNits()`
  (`GNNitCalibration.h:801-802`) then returns e.g. 0.5 "nits" — a value a WBP paper-white
  control can display as a luminance. The SDR branch also calls `RefreshDisplay()` at `:893`
  and again unconditionally at `:897` (harmless, but one of the two is redundant).
- **Confidence:** High.

---

## Checked and found correct (not findings)

- **Session idempotence while active:** `BeginCalibration` early-returns on
  `bCalibrationActive` (`.cpp:802-807`); the menu also refuses a second open
  (`GNMenuSystem.cpp:1268-1274`). A fresh widget is created per open, so the double-open
  path has no stale state: close restores via `CancelCalibration` (`GNMenuSystem.cpp:1325-1331`),
  and the next open re-snapshots.
- **SDR cancel exactness:** both cvars are snapshotted at `BeginCalibration` (`.cpp:822-838`)
  and written back at Cancel (`:1312-1322`), including on the HDR branch.
- **cvar write verification:** `WriteCVarFloat`/`WriteCVarInt` verify by read-back and the
  `ECVF_SetByGameSetting` priority rationale is correct (`.cpp:768-800`).
- **HDR gate selection:** `IsHDRAvailable()` correctly avoids `SupportsHDRDisplayOutput`
  (hard-coded true on Windows) and uses the DXGI verdict + `IsHDRAllowed()`
  (`.cpp:648-694`). The two-gate notice copy matches the stated design.
- **Non-finite policy:** `ClampExposureBiasEv`, `ClampPaperWhiteNits`, `ClampPeakNits`,
  `SignalToNits`, `ResolveDisplayPeakNits` all scrub before `Clamp`/int conversion, with
  NaN→floor and +Inf→ceiling applied consistently as documented (`.cpp:280-522`);
  `QueryDisplayPeakNitsCeiling` skips non-finite entries because `Max(A,NaN)` is NaN
  (`.cpp:744-766`).
- **Averaging helper:** `AverageLinearLuminance` guards stride/empty/bounds and rejects a
  non-finite mean (`.cpp:352-398`).
- **Widget lifetime:** all nine tree widgets are `UPROPERTY(Transient) TObjectPtr`
  (`GNNitCalibration.h:962-970`), and the menu's `CalibrationWidget` is a
  `TObjectPtr` (`GNMenuSystem.h:1045`); no dangling path found.
- **Apply gating at the button level:** Next/Measure/Apply enablement is correct for the
  Done state (`.inl:545-561`); the defect is that Cancel is not included.
- **Tree build:** idempotent, self-healing on a null `WidgetTree`, and does not rebuild over
  an existing root (`.inl:244-271`), matching its tests.

## Files examined

`Source/GrandpaNight/GNNitCalibration.cpp`, `GNNitCalibration.h`,
`GNNitCalibrationWidget.inl`, `Tests/GNNitCalibrationWidgetTests.cpp`,
`Tests/GNNitMathTests.cpp`, `GNMenuSystem.cpp/.h`, `GNMenuPlayerController.cpp/.h`,
`Character/GNCharacter.cpp`, `GNGameUserSettings.cpp/.h`;
engine `SlateApplication.cpp:4490-4580`, `IntRect.h:289-313`, `SceneViewport.cpp:2128-2175`,
`RenderCore.cpp:341-592`.

Found 16 issues.
