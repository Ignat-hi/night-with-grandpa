# HUD amber clock opacity audit — lane L6 (w24)

Branch `main`, HEAD `b8efc36`. All source files read are clean against HEAD (`git status --short` on
`GNHudWidget.{h,cpp}`, `GrandpaNightGameMode.{h,cpp}`, `Tests/GNHudWidgetTests.cpp` returned no
rows; `git diff --stat HEAD` on the same paths returned no rows). No Source/Config/Content/docs file
was edited by this lane; only this file was written.

## 1. Code as built

### 1.1 Declaration and doc block

`Source/GrandpaNight/GrandpaNightGameMode.h:721-739`:

- `:721-737` doc block. Key sentences:
  - `:722-724` "Render opacity of the night clock. 0.5 is the Phase 1 value: UI_SPEC.md §3.2
    rules that in `L_ParkNight` the clock is atmosphere, not a countdown the player is being
    timed against (GDD.md:43 — Phase 1 is "any time")."
  - `:728-736` "⛔ THE SPEC'S PER-LEVEL ROUTE IS NOT IMPLEMENTED … (RV16-F11). UI_SPEC.md:126 says
    the per-level value is "set by the level Blueprint, not a hardcoded branch"; what ships is
    ONE GameMode-wide value applied to every map by EnsureHudWidget (GrandpaNightGameMode.cpp:3140).
    So L_FactoryNight's Phase 2 clock would still render at 50 %, and there is no data path to
    change it per level without a GameMode subclass or a level-placed override actor — neither of
    which exists today. This is a Phase 2 item, not a defect at the shipped Phase 1 values."
  - Two pointers inside this block are stale (see §1.5): `:724` `GDD.md:43` (current line 43 is
    the 7.1.4 audio note; the Phase 1 "любое время" line is `GDD.md:93`) and `:732`
    `GrandpaNightGameMode.cpp:3140` (EnsureHudWidget is defined at `:3418`).
- `:738` `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|HUD")`
- `:739` `float HudClockOpacity = 0.5f;`

The earlier note's `:536-542` pointer (and w92's `.h:544` / `.cpp:2661` pointers) are pre-5.9
history; the file is now 1472 lines (`GrandpaNightGameMode.h`) and 4077 lines
(`GrandpaNightGameMode.cpp`). `_staging/roadmap/hud_spec_audit.md:116` already records w92's
pointers at `.h:544` / `.cpp:2661` as historical.

### 1.2 Every use of `HudClockOpacity`, `ClockOpacity`, and the clock colour

| What | File:line |
|---|---|
| CDO property default `0.5f` | `Source/GrandpaNight/GrandpaNightGameMode.h:739` |
| Push at widget creation: `Widget->SetClockOpacity(HudClockOpacity);` | `Source/GrandpaNight/GrandpaNightGameMode.cpp:3449` (inside `EnsureHudWidget`, defined `:3418`) |
| Log line `[GNLog] hud widget added zorder=10 clock_opacity=%.2f objective_delay_s=%.2f` with `HudClockOpacity` arg | `Source/GrandpaNight/GrandpaNightGameMode.cpp:3465-3467` |
| Setter declaration + doc | `Source/GrandpaNight/GNHudWidget.h:336-346` (`BlueprintCallable`) |
| Widget field `float ClockOpacity = 1.0f;` ("Multiplied into the clock's own render opacity.") | `Source/GrandpaNight/GNHudWidget.h:531-533` |
| Setter body: clamp 0..1, push to text block | `Source/GrandpaNight/GNHudWidget.cpp:641-648` |
| Applied at construct | `Source/GrandpaNight/GNHudWidget.cpp:527-530` (`ClockTextBlock->SetRenderOpacity(ClockOpacity)`) |
| Applied every tick | `Source/GrandpaNight/GNHudWidget.cpp:574-576` |
| Normal colour `#C8C2B4` (`FromSRGBColor`) | `Source/GrandpaNight/GNHudWidget.cpp:38-39` |
| Final-hour colour `#D8C89A` (`FromSRGBColor`) | `Source/GrandpaNight/GNHudWidget.cpp:41-43` |
| Threshold `FinalHourProgress = 5.0f / 6.0f` | `Source/GrandpaNight/GNHudWidget.cpp:49-53` |
| Initial colour set in widget tree | `Source/GrandpaNight/GNHudWidget.cpp:236` |
| Colour switch helper `NightClockColour(NightProgress)` | `Source/GrandpaNight/GNHudWidget.cpp:671-676`; declaration `GNHudWidget.h:177-183` |
| `ClockOpacity` in headers/brief | `GNHudWidget.h:15-16` ("50 % opacity in L_ParkNight (Phase 1: the clock is atmosphere, not a countdown)") |

No other C++ caller of `SetClockOpacity` exists: `rg` over `Source/` for
`SetClockOpacity|ClockOpacity|HudClockOpacity|clock_opacity` returns only the rows above plus the
log line (`GrandpaNightGameMode.cpp:3466`). The `SetClockOpacity` applying call is the single
`GrandpaNightGameMode.cpp:3449`.

### 1.3 Is opacity uniform, and does it touch the whole HUD?

- It is **clock-only**. `ClockOpacity` is pushed only to `ClockTextBlock`
  (`GNHudWidget.cpp:529`, `:576`, `:646`). The root panel and the other HUD widgets have their own
  independent `SetRenderOpacity` calls: listen letterbox `:362`, crouch text `:494`, objective
  `:533`/`:591`/`:606`/`:634`, stamina bar `:773`, battery flicker strip `:895`, listen vignette
  `:1012`, listen ring `:1037`.
- It is **one constant for the whole night**: `UpdateClock()` calls `NightClockColour(
  GM->GetNightProgress())` for colour (`GNHudWidget.cpp:574-575`) but `SetRenderOpacity(ClockOpacity)`
  with the unmodified field (`:576`). There is no per-hour / per-phase opacity change.
- `ClockTextBlock` carries a 2 px shadow (`GNHudWidget.cpp:237-240`). The render opacity is set on
  the whole `UTextBlock` element, so the shadow belongs to the same element; no separate shadow
  opacity measurement exists in any receipt (shadow behaviour at 50 % is UNVERIFIED, see §5).
- `SetClockOpacity` clamps to `[0,1]` (`GNHudWidget.cpp:643`). Widget default is `1.0f`
  (`GNHudWidget.h:533`), so an un-parented `UGNHudWidget` would draw at 100 %; in game the GameMode
  always calls the setter once at creation (`GrandpaNightGameMode.cpp:3449`).

### 1.4 Per-level / per-scene opacity: planned, but NOT implemented

- `UI_SPEC.md:126` (the Phase 1 caveat `[PROPOSED]`): "in `L_ParkNight` the clock should render at
  **50 % opacity** — present, readable, not a countdown … Phase 2 (`L_FactoryNight`,
  `RealSecondsPerGameHour = 80.0`) renders at full opacity. This is a per-level parameter on the
  widget, set by the level Blueprint, not a hardcoded branch."
- `UI_SPEC.md:522` (S3 verification): "**In `L_ParkNight` it must be at 50 % opacity** (§3.2)."
- Implemented reality: one GameMode-wide CDO value (`GrandpaNightGameMode.h:739`), pushed for every
  map (`GrandpaNightGameMode.cpp:3449`), recorded as not implemented at
  `GrandpaNightGameMode.h:728-736` (RV16-F11).
- `_staging/roadmap/hud_spec_audit.md:32` R4 = "❌ one GameMode-wide value; no data path without a
  GameMode subclass or an override actor … **GAP (documented)**"; `:97` G4 repeats it (LOW);
  `docs/ROADMAP.md:546` (Q10) says "per-level clock opacity unimplemented and documented
  (`GrandpaNightGameMode.h:657-665`)" (old line numbers; see §1.5); `docs/ROADMAP.md:759` index
  row says "per-level clock opacity unimplemented".
- No C++ subclass of `AGrandpaNightGameMode` exists (`rg` for `public AGrandpaNightGameMode` finds
  only the base class in `GrandpaNightGameMode.h:208`). `Config/DefaultEngine.ini:4` sets
  `GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode`. The only Blueprint asset under
  `Content/` is `Content/GN_Character/BP_Threat.uasset` (glob `Content/**/BP_*.uasset`), i.e. no
  GameMode Blueprint and no level Blueprint that could call `SetClockOpacity`. So the `BlueprintCallable`
  setter exists but nothing calls it today.
- No per-scene opacity logic exists anywhere: only the single `ClockOpacity` float and one setter.

### 1.5 Stale comments found (measured against current files)

| File:line | Stale text | Current truth |
|---|---|---|
| `Source/GrandpaNight/GNHudWidget.h:340` | `its CDO property \`HudClockOpacity = 0.5f\` (GrandpaNightGameMode.h:668)` | `GrandpaNightGameMode.h:739` |
| `Source/GrandpaNight/GNHudWidget.h:341` | `at widget creation (GrandpaNightGameMode.cpp:3185)` | `GrandpaNightGameMode.cpp:3449` (inside `EnsureHudWidget` at `:3418`) |
| `Source/GrandpaNight/GrandpaNightGameMode.h:732` | `EnsureHudWidget (GrandpaNightGameMode.cpp:3140)` | `GrandpaNightGameMode.cpp:3418` |
| `Source/GrandpaNight/GrandpaNightGameMode.h:724` | `(GDD.md:43 — Phase 1 is "any time")` | `GDD.md:93` ("фаза 1 — дойти до подъезда (любое время)"; GDD line 43 is the 7.1.4 audio note) |

The exact stale comment at `GNHudWidget.h:340` is inside the block `GNHudWidget.h:336-346`:

```
336	/** Phase 1 (L_ParkNight) renders the clock at 50 %: present and readable,
337	 *  not a countdown the player is being timed against (UI_SPEC.md §3.2).
338	 *
339	 * ⛔ The implemented route is ONE value for every map: the GameMode applies
340	 * its CDO property `HudClockOpacity = 0.5f` (GrandpaNightGameMode.h:668)
341	 * at widget creation (GrandpaNightGameMode.cpp:3185). UI_SPEC.md:126 asks
342	 * for a per-level parameter "set by the level Blueprint"; that mechanism is
343	 * NOT implemented. A level wanting a different opacity must override the
344	 * GameMode class or call this setter from its own Blueprint. */
345	UFUNCTION(BlueprintCallable, Category = "Grandpa|HUD")
346	void SetClockOpacity(float InOpacity);
```

Historical receipts containing old pointers (snapshots; not to be rewritten):
`Research/w92_end_of_night_2026-11-05.md:285` (`.h:544` / `.cpp:2661`),
`_staging/roadmap/design_night_length.md:57` and `:262-266` (`.h:668` / `.cpp:3185`),
`_staging/roadmap/hud_spec_audit.md:50` (`.h:668` / `.cpp:3185`; its `:116` already marks the w92
pointers historical). Also `Research/UI_SPEC.md:113` quotes `GDD.md:43` for the GDD line that is
now `GDD.md:93` (same drift, outside this source audit).

## 2. Tests that pin the clock

### 2.1 What exists

In `Source/GrandpaNight/Tests/GNHudWidgetTests.cpp`:

- `GrandpaNight.Hud.NightClock.FormatsEveryHourWithoutLocalisation` (`:101-168`): format only
  (`FormatNightClock`), ten inputs `:112-124`, length/separator/ASCII-digit checks `:135-157`,
  floored-minute check `:160-165`. No colour/opacity.
- `GrandpaNight.Hud.NightClock.TurnsAmberOnlyPastHourFive` (`:174-224`): calls the pure
  `UGNHudWidget::NightClockColour` at `0.0`, `4/6`, `4.99/6`, `5/6`, `1.0` (`:180-184`); compares
  against `GNHudTestsPrivate::SpecBone` = sRGB `#C8C2B4` (`:62-63`) and `SpecAmber` = sRGB
  `#D8C89A` (`:64-65`) with tolerance `0.002` (`ColoursAgree`, `:86-91`); assertions at `:186-221`,
  including "the two clock colours are distinguishable" (`:217-221`).
- `GrandpaNight.Hud.StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed` (`:660-704`): cross-checks
  the stamina bar's palette against the clock's own colours — high band == `SpecBone` and
  `NightClockColour(0.0f)` (`:670-679`), mid band == `SpecAmber` and `NightClockColour(1.0f)`
  (`:681-690`), low band == `BarRed` and != pure red (`:692-704`).

Opacity is **untested**: `rg` over `Source/GrandpaNight/Tests/` for
`SetClockOpacity|ClockOpacity|HudClockOpacity|clock_opacity|EnsureHudWidget` returns **0 hits**.
The only test hits for `Clock` are the two test names above and the `NightClockColour` calls.
Confirmed by `_staging/roadmap/hud_spec_audit.md:30` (R2: "❌ no test touches `HudClockOpacity` or
`SetClockOpacity` (0 hits in `Tests/`)") and `:98` (G5: "No test reads the drawn clock colour/opacity;
only the pure colour is asserted").

### 2.2 What a change would break

| Proposed change | Existing test impact |
|---|---|
| Change `HudClockOpacity` value (0.5 → 1.0, or any float) | **0 assertions break** — nothing reads the property or `SetClockOpacity`, and no test reads a pixel. |
| Add per-phase opacity in `UpdateClock` | **0 assertions break**; no existing test observes opacity. |
| Change the amber hex `#D8C89A` | **2 tests break**: `TurnsAmberOnlyPastHourFive` (`:205-214`, `SpecAmber` fixture `:64-65`) and `StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed` (`:681-690`). Also disagrees with `UI_SPEC.md:127`. |

## 3. Receipts and measured evidence

### 3.1 w92 (only runtime pixel read)

`Research/w92_end_of_night_2026-11-05.md:264-294` §9.1 "The amber clock: reachable, measured, and
fainter than its own spec". Instrument: clock glyph core in a 90×34 px box at x 915–1005, y 38–72
(`System.Drawing`, brightest pixel per frame), `:267-268`. Table `:270-274`:

| Frame | Clock | Brightest glyph pixel | R−B | R/B |
|---|---|---|---|---|
| `w92_midnight.png` (01:09) | 01:09 | `116,115,112` | 4 | 1.036 |
| `w92_night_end.png` (02:49) | 02:49 | `116,115,112` | 4 | 1.036 |
| `w92_dawn_amber.png` (05:05) | 05:05 | `119,115,102` | 17 | 1.167 |

- Frames exist: `E:\GNight\_staging\w92_midnight.png` (2 964 083 B), `_staging\w92_night_end.png`
  (1 264 687 B), `_staging\w92_dawn_amber.png` (147 270 B); the evidence copy
  `Research/evidence/w92_dawn_amber_clock.png` (147 270 B) exists.
- Authored: `#C8C2B4` (200,194,180, R−B 20) → `#D8C89A` (216,200,154, R−B 62) once
  `NightProgress >= 5/6` (`:276-278`; current source `GNHudWidget.cpp:38-43`, `49-53`, `671-676`).
- Fitted single scalar `k ~ 0.226` in linear space maps bone onto the measured midnight pixels and
  amber onto `(121,117,103)`; measured 05:05 is `(119,115,102)`, "within one rounding step of that
  prediction" (`:278-281`). "So the widget draws exactly the authored amber - the compression is
  the render transform, not the colour choice." (`:281-282`)
- Cause `:284-289`: clock is drawn at `HudClockOpacity = 0.5f` (receipt cites stale `.h:544`,
  pushed at stale `.cpp:2661`), a documented Phase 1 decision citing UI_SPEC §3.2 and GDD.md:43,
  "the clock is atmosphere, not a countdown". "At half opacity the authored 42-unit R-B gap
  arrives as 13 units: visibly warmer, not amber. The eye verdict agrees with the pixels - at 3x,
  the 05:05 glyph reads pale khaki-grey beside the 01:09 glyph's neutral grey." (`:287-289`)
- Verdict `:291-294`: "the switch works and is now observed; 'sodium amber, the last hour only' is
  true of the colour it draws and NOT of what a player sees. If the last hour is meant to be
  legible as a warning, the lever is `HudClockOpacity` (a Phase 1 tunable) or a more saturated
  final-hour colour. **A product decision, not a bug. No code was changed.**"
- Provenance caveat: this is a 5.8-era packaged run (2026-11-05, before the 5.9 migration
  `ce1fa9e`), recorded at `_staging/roadmap/hud_spec_audit.md:56` and `:125`; the 100 % opacity
  pixel read was never measured (`hud_spec_audit.md:127` item 6).

### 3.2 Other receipts checked

- `Research/w81_hud_2026-11-03.md:93-96`: "The clock renders at 50 % (`HudClockOpacity = 0.5`),
  because §3.2 rules that in `L_ParkNight` — Phase 1 — the clock is atmosphere and not a countdown
  the player is being timed against. It is a GameMode property rather than a branch on the level's
  name inside the widget, which the spec explicitly forbids." Also `:42` restates the §3.2
  contract including "**50 % opacity in `L_ParkNight`**".
- `Research/w89_controls_legend_2026-11-04.md:227-228`: "The amber clock (05:00+) is still
  unit-tested only — an input-free night is caught at ~143 s, so the clock never reaches hour 5 in
  a packaged run." (This was superseded by w92 §9.1, which reached 05:05 and measured it.)
- `Research/w93_chase_lure_2026-11-05.md`: no clock-colour/opacity measurement — its only clock
  references are the log line `[GNHud] clock 01:47` (`:285`) and clock-01:07/01:47 captures
  (`:313`, `:384`); no `HudClock`/`opacity`/`amber` hits beyond chase wording.
- `Research/w90_cold_launch_acceptance_2026-11-04.md:43,58-59`: clock `00:11` / `00:47` frames
  (`w90_cold_launch_objective.png`, `w90_cold_launch_clock_only.png`); no opacity/amber pixel
  measurement.
- `_staging/roadmap/w17_hud_receipt.md`: covers the G-2 HUD widgets (battery/vignette/crouch/
  stamina scale); its only opacity values are the stamina pulse `0.45→1.0` (`:30`, `:127`); no
  clock-opacity change.
- `_staging/roadmap/hud_spec_audit.md`:
  - `:30` R2 "PARTIAL — R4 is the missing half", no test touches `HudClockOpacity`/`SetClockOpacity`.
  - `:31` R3 "DONE as authored; player-legibility caveat open (§2)".
  - `:32` R4 "GAP (documented)" for per-level opacity.
  - `:54` "The only drawn-colour measurement in the project is the w92 packaged-run receipt …
    That is the 'amber reads as pale khaki' finding: the colour drawn is exactly `#D8C89A`; the
    compression is the 50 % render opacity, not the palette. The receipt calls it a product
    decision, not a bug."
  - `:97-98` G4 per-level opacity gap (LOW, documented); G5 no test reads drawn clock colour/
    opacity (LOW-MEDIUM); baseline "w92's R−B 4 → 17".
  - `:126-127` open: Phase 2 full-opacity clock; w92 amber read at 100 % opacity never measured.
- `docs/ROADMAP.md:546` (Q10) and `:759`: per-level clock opacity unimplemented and documented;
  no separate ROADMAP row declares the 0.5 value a defect. A substring search of `docs/ROADMAP.md`
  for `amber|HudClock|clock.opacity|D8C89A|khaki|w92_dawn|NightClock` returns only lines
  `:432`, `:543`, `:546`, `:759` (the Q10 status row, its index row, and unrelated HUD/GAP rows);
  no open-register item demands raising the opacity.
- 5.9-era wiring proof (log only, not pixel): `_staging/roadmap/w24/gap19/gap19_pie_20261210-214105.log.copy:3731`
  `[GNLog] hud widget added zorder=10 clock_opacity=0.50 objective_delay_s=8.00` (same line in the
  other gap19 PIE logs, e.g. `gap19_pie_20261210-233009.log.copy:3733`). This proves the 0.5 push
  in a 5.9 PIE process, not the rendered pixel.

### 3.3 Intended choice or defect?

Per the documents, **0.5 is the intended, documented shipped Phase 1 value — not a code defect**:

- `UI_SPEC.md:126` mandates 50 % in `L_ParkNight` (Phase 1), full in Phase 2; `:522` S3 says "In
  `L_ParkNight` it must be at 50 % opacity".
- `GrandpaNightGameMode.h:722-726` and `Research/w81_hud_2026-11-03.md:93-96` document it as a
  deliberate Phase 1 rule ("atmosphere, not a countdown").
- `Research/w92_end_of_night_2026-11-05.md:291-294` explicitly concludes "the switch works … the
  compression is the render transform, not the colour choice … A product decision, not a bug. No
  code was changed."
- What IS a gap: (a) the per-level route (R4/G4, documented at `GrandpaNightGameMode.h:728-736`);
  (b) no test pins opacity or the drawn pixel (G5); (c) the final-hour colour at 50 % reads as pale
  khaki (R−B 17) rather than sodium amber (authored R−B 62) — a player-legibility / taste open
  question, not a colour bug.

## 4. Recommendation for w25

### 4.1 Recommended: keep `0.5f`, fix only the stale comment pointer(s)

Rationale: 0.5 is the spec-mandated Phase 1 value and all documents call it intended; changing it
without an owner ruling would contradict `UI_SPEC.md:126` / `:522` and the header's stated design
goal (the clock must not read as a countdown in Phase 1). The w92 receipt itself classifies the
khaki result as a product decision, not a bug. A pointer-only patch is zero-risk (comments only,
no behaviour change, no test impact) and closes the audit finding "stale `GrandpaNightGameMode.h:668`
at `GNHudWidget.h:340`".

### 4.2 Minimal w25 patch spec (comments only; do not change code)

Owned files: `Source/GrandpaNight/GNHudWidget.h` and `Source/GrandpaNight/GrandpaNightGameMode.h`
(comment-only edits; no `.cpp`, no `Config/`, no tests):

1. `Source/GrandpaNight/GNHudWidget.h:340`:
   `its CDO property \`HudClockOpacity = 0.5f\` (GrandpaNightGameMode.h:668)`
   → `its CDO property \`HudClockOpacity = 0.5f\` (GrandpaNightGameMode.h:739)`
2. `Source/GrandpaNight/GNHudWidget.h:341`:
   `at widget creation (GrandpaNightGameMode.cpp:3185).`
   → `at widget creation (GrandpaNightGameMode.cpp:3449).`
3. `Source/GrandpaNight/GrandpaNightGameMode.h:732`:
   `(GrandpaNightGameMode.cpp:3140)` → `(GrandpaNightGameMode.cpp:3418)`.
4. `Source/GrandpaNight/GrandpaNightGameMode.h:724`:
   `(GDD.md:43 — Phase 1 is "any time")` → `(GDD.md:93 — Phase 1 is "any time")`.

Acceptance for w25: after the edit, `Select-String` on the four literal old pointers returns 0
hits in the two headers; no `.cpp`/test/Config diff; suite unchanged; lint PASS. (No code path
touched, so no behaviour verification is required beyond the build/lint gate.)

### 4.3 If the owner rules "raise opacity" (alternative, needs owner taste ruling first)

This is an owner taste call, not an engineering defect fix. Two shapes:

- **Blanket `HudClockOpacity = 1.0f`** (`GrandpaNightGameMode.h:739`): one-token change, **0 existing
  tests break** (nothing pins opacity, §2.2), and it also changes every map because the value is
  GameMode-wide (`GrandpaNightGameMode.cpp:3449`). It contradicts `UI_SPEC.md:126` / `:522`'s
  Phase 1 50 % rule and the "atmosphere, not a countdown" intent for the whole night, so it needs
  the spec amended in the same wave (outside this lane's writable path).
- **Per-phase opacity (preferred if the goal is only "the last hour reads as a warning")**: keep
  50 % until hour 5 and raise to e.g. 1.0 once `GetNightProgress() >= 5.0f/6.0f` (reuse
  `FinalHourProgress`), applied in `UpdateClock()` (`GNHudWidget.cpp:574-576`) as
  `SetRenderOpacity(ClockOpacity * PhaseFactor)` so a future per-level override still composes.
  This matches the spec's own narrative ("at 05:00–06:00 «часы — теперь антагонист»",
  `UI_SPEC.md:127`) while preserving 50 % for the first five hours, but it still deviates from
  `UI_SPEC.md:126`'s flat 50 % in `L_ParkNight`, so it also needs an owner ruling + a `UI_SPEC.md`
  §3.2/S3 amendment. Add a pure helper (e.g. `static float NightClockOpacity(float NightProgress)`)
  so it is testable like `NightClockColour` (`GNHudWidget.cpp:671-676`), with a boundary test at
  `4.99/6` vs `5/6`.
- Do **not** change the `#D8C89A` hex as the minimal route: it breaks
  `TurnsAmberOnlyPastHourFive` (`GNHudWidgetTests.cpp:205-214`) and
  `StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed` (`:681-690`) and contradicts `UI_SPEC.md:127`.
- Measured-contrast impact of any raise: at 1.0 the glyph should land at the authored
  `#D8C89A` (216,200,154, R−B 62) instead of the measured half-opacity `119,115,102` (R−B 17);
  the exact 1.0 pixel read is **UNVERIFIED** (never measured — `hud_spec_audit.md:127`; the only
  pixel receipt, w92, is 50 % and 5.8-era, `hud_spec_audit.md:56`). A re-measurement in a 5.9
  packaged run would be needed to certify the new value.
- The per-level Phase 2 gap (R4/G4, `GrandpaNightGameMode.h:728-736`) is a separate Phase 2 item
  and should not be bundled into a w25 opacity tweak.

## 5. UNVERIFIED / open

1. **5.9-era rendered pixel read of the clock at 05:xx**: only the 5.8-era w92 packaged run
   measured pixels (`Research/w92_end_of_night_2026-11-05.md:264-294`); the 5.9-era evidence is
   the log line `clock_opacity=0.50` in w24 gap19 PIE logs (e.g.
   `_staging/roadmap/w24/gap19/gap19_pie_20261210-214105.log.copy:3731`), not a glyph-pixel
   measurement. `_staging/roadmap/hud_spec_audit.md:56,125` records the 5.8-era caveat.
2. **Pixel read at 100 % opacity**: never measured (`hud_spec_audit.md:127` item 6).
3. **Shadow opacity at 50 %**: the 2 px shadow (`GNHudWidget.cpp:237-240`) is part of the
   `ClockTextBlock` element and therefore multiplied by the same render opacity; no receipt
   measured the shadow separately.
4. **Per-level override path**: none exists (documented RV16-F11 / R4 / G4); no Blueprint Asset
   calls `SetClockOpacity` (only `BP_Threat.uasset` exists under `Content/`). Whether a level
   Blueprint could be authored to do so is a Phase 2 workflow question, not measured here.
5. **No w73/w89 HUD pixel receipt for clock opacity**: w73 is the settings-back fix, w89 the
   controls legend; the HUD runtime receipts are w81 (design/ship, 50 % stated), w90 (cold-launch
   frames at 00:11/00:47), and w92 §9.1 (the only pixel measurement).

## 6. Evidence commands run this session

- `rg` over `E:\GNight\Source` for `HudClockOpacity|HudClock|D8C89A|ClockOpacity|ClockColour|ClockColor`
- `rg` over `E:\GNight\Source\GrandpaNight\Tests` for `SetClockOpacity|ClockOpacity|HudClockOpacity|clock_opacity|EnsureHudWidget|HudClock`
- `rg` over `_staging\roadmap` and `Research` for `HudClockOpacity|D8C89A|amber.*clock|clock.*opac`
- `git status --short` and `git diff --stat HEAD` on the five HUD/GameMode paths (both empty)
- file line counts: `GNHudWidget.h` 561, `GNHudWidget.cpp` 1175, `GrandpaNightGameMode.h` 1472,
  `GrandpaNightGameMode.cpp` 4077
- `Get-ChildItem` for w92/w90 frames; `Test-Path Research/evidence/w92_dawn_amber_clock.png` = True
- `Get-ChildItem` under `_staging\roadmap\w24\gap19` for `hud widget added zorder=10 clock_opacity=0.50`
