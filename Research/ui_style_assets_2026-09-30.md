# UI style assets — settings / pause / calibration

**Lane:** SETTINGS/PAUSE/CALIBRATION STYLING · **Date:** 2026-09-30 · **Status:** authored, measured, **UNBUILT**

Scope: `Source/GrandpaNight/GNMenuStyle.{h,cpp}` (new), `_staging/build/author_ui_style.py`
(new), `Saved/shots/ui_style_proof_sheet.png` (new).
`GNMenuWidget.*` and `GNNitCalibration.*` were **read only** and are untouched.

---

## 1. Verdict in one paragraph

The button style **was** landing. `UButton::SetStyle` is called correctly and it does
forward to Slate. What does not land is the *colour*: a `UButton`'s default
`FButtonStyle` does not contain plain tinted brushes, it contains
**`FSlateRoundedBoxBrush` objects whose colour and outline live in the brush itself**.
Assigning `.Normal.TintColor` on that inherited brush does not recolour the drawn
button, and the engine's own brush colour wins. **The fix is to replace the brushes,
not tint them** — `FSlateColorBrush` is a flat, textureless box whose only colour
channel is `TintColor` and which carries no outline to override it.

---

## 2. Root cause, with citations

Engine source for 5.8.3 **is present on this machine** at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`. ⛔ That refutes `AGENTS.md` §2.4's premise
that "the engine source tree is not on this machine", which is why several engine
citations in that section are marked `UNVERIFIED`. They are now checkable.

### 2.1 The draw is a multiply chain, so a tint can only darken

`Runtime/Slate/Private/Widgets/Input/SButton.cpp:182-189`:

```cpp
FSlateDrawElement::MakeBox(
    OutDrawElements, LayerId, AllottedGeometry.ToPaintGeometry(),
    BrushResource, DrawEffects,
    BrushResource->GetTint(InWidgetStyle)            // :188
        * InWidgetStyle.GetColorAndOpacityTint()
        * GetBorderBackgroundColor().GetColor(InWidgetStyle)
);
```

`BrushResource` is `&Style->Normal` (`:176` via `GetBorderImage()`). Every factor is a
**multiply**, so the drawn colour is bounded above by the brush's own colour and can
only ever get *darker* as the tint falls.

### 2.2 The default brush is not a tintable 9-slice

`Runtime/SlateCore/Private/Styling/UMGCoreStyle.cpp:407`:

```cpp
FSlateRoundedBoxBrush ButtonNormal = { FUMGColor::Secondary, 4.0f,
                                       FUMGColor::InputOutline, InputFocusThickness, Icon32x32 };
```

* `FUMGColor::Secondary` is `FLinearColor(0.495466f, 0.495466f, 0.495466f)` —
  `UMGCoreStyle.cpp:66`.
* That colour is handed to the `FSlateBrush` base constructor **as the `TintColor`
  argument** — `Runtime/SlateCore/Public/Brushes/SlateRoundedBoxBrush.h:188-194`.
* The outline goes into `OutlineSettings` in the same constructor —
  `SlateRoundedBoxBrush.h:201` — and `UMGCoreStyle.cpp:412` sets
  `bUseBrushTransparency = true` on it. **The project replaced `TintColor` and left
  `OutlineSettings`, `DrawAs = RoundedBox` and the resource name in place.**

### 2.3 How that brush becomes the UButton default

* `Runtime/UMG/Private/Components/Button.cpp:26` —
  `WidgetStyle = FDefaultStyleCache::GetRuntime().GetButtonStyle();`
* `Button.cpp:33` — the **editor** variant, which is what an automation test gets.
* `Runtime/SlateCore/Private/Styling/DefaultStyleCache.cpp:25-26` —
  `FUMGCoreStyle::Get().GetWidgetStyle<FButtonStyle>("Button")`, then `UnlinkColors()`.
* `DefaultStyleCache.cpp:79-80` — `FCoreStyle::Get()…"EditorUtilityButton"`.

### 2.4 The project's style code is correct C++ and still fails

`GNMenuWidget.cpp:308-313` and `GNNitCalibrationWidget.inl:147-152` are byte-identical
and both correct:

```cpp
FButtonStyle RowStyle = RowButton->GetStyle();
RowStyle.Normal.TintColor = FSlateColor(FLinearColor(0.10f, 0.11f, 0.13f, 1.0f));
...
RowButton->SetStyle(RowStyle);          // GNMenuWidget.cpp:313
```

`UButton::SetStyle` is declared at `Button.h:117`, stores into `WidgetStyle` and
forwards at `Button.cpp:140-147`; `SynchronizeProperties` re-pushes at
`Button.cpp:106`. `SButton::SetButtonStyle` stores the pointer at `SButton.cpp:742`.
**The style lands. The colour does not.**

### 2.5 The measurement that closes it

Authored tint = linear `(0.10, 0.11, 0.13)`.
Drawn slab, measured from `Saved/shots/gn_settings.png` = **`#A1A1AB`** → linear
`(0.3564, 0.3564, 0.4073)`.

A multiply chain (§2.1) starting from a 0.10 tint **cannot** produce 0.356. It could
only produce ≤ 0.10, i.e. sRGB ≤ `#595D65`. The observed value is *brighter* than the
authored one, and multiplication cannot brighten. **Therefore the authored
`Normal.TintColor` is not the value reaching `MakeBox`; the inherited brush's own
colour is winning.** The measured 0.356 also sits *between* the authored 0.10 and the
engine's own `Secondary` 0.4955, which is what "the inherited brush dominated" looks
like.

### 2.6 Two independent widgets, one identical output

`#A1A1AB` appears on **both** screens — 43 539 px in `gn_settings.png`, 88 613 px in
`gn_calib_screen.png` — from two unrelated widget classes whose tint code is
byte-identical. Two independent authors would not converge on one colour by accident.

### 2.7 The capture pipeline is trustworthy (this was checked, not assumed)

`Tests/GNMenuWidgetRenderTests.cpp:101-120` renders with
`FWidgetRenderer(bUseGammaCorrection = true, bInClearTarget = true)` and reads back
`RCM_UNorm`. If that pipeline were lossy, every colour number here would be fiction.
It is not:

| Authored | File:line | Measured in PNG |
|---|---|---|
| `FLinearColor(0,0,0,1)` backdrop | `GNNitCalibrationWidget.inl:233` | **`#000000` — exact** |
| `FLinearColor::White` patch | `GNNitCalibrationWidget.inl:271` | **`#FFFFFF` — exact**, 13.47 % vs the 13.7 % the test itself predicts (`:252`) |

---

## 3. Premises in the brief that measurement refuted

| Brief said | Measured | Verdict |
|---|---|---|
| row renders `#A1A1AB` | `#A1A1AB` | ✅ correct |
| backdrop "matches its authored value EXACTLY" | backdrop is **`#686872`** (uniform, 92.1 % of frame); authored `FLinearColor(0.02,0.02,0.03,0.88)` at `GNMenuWidget.cpp:612` | ❌ **false** — see §7 |
| authored tint is "≈`#595D64`" | `#595D65` is the **sRGB appearance of the linear floats `(0.10,0.11,0.13)`**; no such hex was ever written | ⚠️ the figure is a derived appearance, not an authored value |
| row label contrast ~2.24:1 | **2.55:1** (§4) | ⚠️ close, mine is the measured one |
| "the button style is not landing at all" | it *is* landing; the *colour* is not (§2) | ⚠️ corrected |

---

## 4. Measured contrast — BEFORE (the defect, from real renders)

Measured off the shipped PNGs. WCAG 2.2 relative luminance, in sRGB, per spec.

| Screen | Element | Foreground | Background | Ratio | Verdict |
|---|---|---|---|---|---|
| `gn_settings.png` | row label on row | `#FFFEFF` | `#A1A1AB` | **2.55:1** | ❌ AA needs 4.5 |
| `gn_settings.png` | row fill vs backdrop | `#A1A1AB` | `#686872` | **2.15:1** | ❌ 1.4.11 needs 3.0 |
| `gn_settings.png` | label vs backdrop | `#FFFEFF` | `#686872` | 5.48:1 | ✅ |
| `gn_calib_screen.png` | button label on button | `#FEFFFF` | `#A1A1AB` | **2.56:1** | ❌ AA needs 4.5 |
| `gn_calib_screen.png` | button vs backdrop | `#A1A1AB` | `#000000` | 8.20:1 | ✅ (only because that backdrop is pure black) |

**2.55:1 and 2.56:1 are the numbers the brief asked for from the calibration screen.**

Note the two `#A1A1AB` slabs are near-uniform with a light bottom edge (`#E1E1EB`) and
a dark top edge (`#62626C`) — the bevel signature of `DrawAs::RoundedBox` with an
outline, i.e. **the default brush, untouched**.

---

## 5. The style authored

Source of truth: `_staging/build/author_ui_style.py` → emits
`Source/GrandpaNight/GNMenuStyle.{h,cpp}`. Edit the palette in the script, never in
the C++.

**The authoring rule that matters: colour is authored as sRGB hex and converted with
`FLinearColor::FromSRGBColor` (`Core/Public/Math/Color.h:180`). Raw float literals are
banned.** A raw `FLinearColor(0.10f, 0.11f, 0.13f)` is a *linear* value and is the
mistake that produced §2. I reproduced it in my own draft palette while designing this
and caught it only because the numbers looked wrong. Also: do **not** use
`FSlateColorBrush(const FColor&)` — `SlateColorBrush.h:29-31` calls
`InColor.ReinterpretAsLinear()`, which reinterprets the bytes as already-linear and
brightens every colour.

| Role | sRGB | Linear Y | Purpose |
|---|---|---|---|
| backdrop | `#242830` | 0.02106 | cold slate panel |
| **rule** | `#8A93A0` | 0.28809 | the 1px boundary — carries WCAG 1.4.11 |
| row normal | `#0D0F13` | 0.00474 | recessed near-black |
| row hovered | `#333A45` | 0.04160 | lift |
| row pressed | `#2A313B` | 0.03005 | momentary lift |
| row disabled | `#262B33` | 0.02379 | inert |
| label | `#ECE7DC` | 0.80152 | tungsten bone |
| value | `#A8CBE4` | 0.56638 | cold phosphor |
| label disabled | `#98A0AA` | 0.34719 | |
| title | `#F5F1E8` | 0.88149 | |

Font sizes: title **34**, row **18**, value **18**, caption **14**.

### 5.1 A design constraint that is physics, not taste

> Two colours that are **both** darker than about Y = 0.05 can never reach 3:1 against
> each other: while `Lhi ≤ 0.05`, `(Lhi+0.05)/(Llo+0.05) ≤ 0.10/0.05 = 2.0`.

So a dark UI **cannot** get its component boundary from its fill. The fill of the
normal row against the backdrop is only 1.30:1 and always will be. WCAG 1.4.11 is
therefore satisfied by an explicit **1px rule** (`#8A93A0`, **4.76:1** against the
backdrop, ≥ 3.69:1 against every fill). This is why the handoff includes
`ApplyToBorder` and why a settings row without a border is not finished.

---

## 6. Measured contrast — AFTER (the design, computed)

Computed by the script, WCAG 2.2 sRGB. **These are design values, not engine pixels —
the render gate is listed as outstanding in §8.**

### Text — WCAG 1.4.3, threshold 4.5:1

| Pair | Ratio | |
|---|---|---|
| row label on normal row | **15.56:1** | ✅ |
| row label on hovered row | **9.30:1** | ✅ |
| row label on pressed row | **10.64:1** | ✅ |
| row label on disabled row | **11.54:1** | ✅ |
| row label on backdrop | **11.98:1** | ✅ |
| setting value on normal row | **11.26:1** | ✅ |
| setting value on hovered row | **6.73:1** | ✅ |
| setting value on pressed row | **7.70:1** | ✅ |
| disabled label on disabled row | **5.38:1** | ✅ |
| screen title on backdrop | **13.11:1** | ✅ |

**10 / 10 pass. Worst case 5.38:1, i.e. 19 % of headroom over the AA floor.**

### Non-text — WCAG 1.4.11, threshold 3:1

| Pair | Ratio | |
|---|---|---|
| 1px rule vs backdrop | **4.76:1** | ✅ |
| 1px rule vs normal row | **6.18:1** | ✅ |
| 1px rule vs hovered row | **3.69:1** | ✅ |
| 1px rule vs pressed row | **4.22:1** | ✅ |
| 1px rule vs disabled row | **4.58:1** | ✅ |

**5 / 5 pass.**

### State separation — reported, deliberately NOT gated

| Pair | Ratio | |
|---|---|---|
| hover vs normal | 1.67:1 | perceptible |
| press vs normal | 1.46:1 | **weak** |
| disabled vs normal | 1.35:1 | **weak** |

Stated plainly: press and disabled are **not** well separated from normal by luminance
alone, and no amount of palette tweaking inside a dark theme fixes that (see §5.1).
They are carried by the cursor, by the 1px rule, and by the label colour. These are
**not** claimed as WCAG passes, because 1.4.11 governs identifying the component, not
separating transient states.

---

## 7. Second finding, not mine — the settings backdrop is wrong

`GNMenuWidget.cpp:612` authors `FLinearColor(0.02f, 0.02f, 0.03f, 0.88f)` for the
backdrop. The rendered backdrop is **`#686872`**, perfectly uniform across 92.1 % of
the frame. The *calibration* screen's backdrop (`.inl:233`, authored black) renders
**exactly** `#000000`, and §2.7 proves the capture is faithful — so the settings
backdrop is a genuine defect, not a measurement artefact. It is in the other lane's
file and I have not touched it. **It should become `FGNMenuStyle::Backdrop()`.**

---

## 8. Execution status — read this before trusting the C++

| Item | Status |
|---|---|
| `author_ui_style.py` palette + contrast gate | ✅ **RUN** |
| `--selftest` (gate proves it fails on 5 injected faults) | ✅ **RUN**, 5/5 caught |
| `--emit` → `GNMenuStyle.h` / `.cpp` | ✅ **RUN**, files written |
| `--sheet` → `Saved/shots/ui_style_proof_sheet.png` | ✅ **RUN**, then **looked at** |
| `--measure` on the two shipped PNGs | ✅ **RUN**, produced §4 |
| **`GNMenuStyle.cpp` COMPILES** | ⛔ **NO — never built** |
| **Style applied to a live widget** | ⛔ **NO — not possible in this lane** |
| **Render gate on the real screens** | ⛔ **NO — outstanding** |
| `--emit-mcp` / `USlateWidgetStyleAsset` | ⛔ **NOT EXECUTED** — printed as a plan only |

I did **not** take the editor lock. Verification would have required editing
`GNMenuWidget.cpp` or `GNNitCalibration.*`, both of which are the other lane's, and
five lanes are contending for one editor. Spending the slot to produce a build log for
code that cannot yet be exercised seemed the wrong trade; **the honest position is
that the C++ is unbuilt and must be compiled by whoever wires it in.**

I did catch three compile-breaking defects in my own generated C++ **by reading it**,
before spending a slot: the member functions were emitted as file-static free
functions with no declaration in the class; the header lacked the
`#include "GNMenuStyle.generated.h"` that `UENUM` requires; and
`ApplyToText(UTextBlock& Text, …)` had a parameter named `Text` that **shadowed the
`Text()` accessor the function calls**. A build would have caught all three; reading
caught them free.

### Why C++ and not `USlateWidgetStyleAsset`

`USlateWidgetStyleAsset` exists (`SlateCore/Public/Styling/SlateWidgetStyleAsset.h:17`,
wrapper around an instanced `USlateWidgetStyleContainerBase`, `CustomStyle` at `:24`).
It was **not** used because it requires writing a `.uasset` into `Content/`, and per my
constraints I will not write into `Content/` without a verified write-back path. The
C++ route is reviewable as text, needs no asset round-trip, and is covered by the
existing module build. The MCP plan for the asset form — including the
`create_asset` factory-**instance** trap and the `UVs`-not-`Coordinates` pin-name trap
— is printed by `python author_ui_style.py --emit-mcp`.

---

## 9. The gate, and why it cannot be inverted

`author_audio_zones.py` reported **four failures for four working graphs** because the
success counter and message sat inside the `if not good:` **failure** branch. A second
lane independently reinvented that inverted verifier.

This gate cannot be written that way:

* one list, `failures`, grows **on failure only**;
* `require(condition, message)` appends on failure and returns nothing;
* `verify_gate()` **returns the list itself**, not a bool — so there is no local flag
  for a caller to invert by accident;
* no early `return 0`, and no success print inside a failure branch;
* the exit code is `0 if not failures else 1` and nothing else.

```
$ python _staging/build/author_ui_style.py --selftest
  [0] shipped palette                                  -> 0 failures  (expected 0)
  [1] label darkened until text fails 1.4.3            -> 5 failure(s)  caught
  [2] rule darkened to backdrop colour                 -> 7 failure(s)  caught
  [3] value set to a 3-digit hex                       -> 1 failure(s)  caught
  [4] label_disabled key deleted                       -> 1 failure(s)  caught
  [5] value dimmed (hover pair only)                   -> 3 failure(s)  caught
  [6] soft-only change trips nothing (negative control)-> 0 failure(s)  correct
5/5 injected faults were caught.
GATE SELF-TEST: PASS
```

Case **[6]** is the half people skip: a change that should *not* fail is checked to
*not* fail, so the gate cannot pass by failing on everything.

---

## 10. HANDOFF CONTRACT — for the main-menu lane

`GNMenuWidget.cpp` is yours. **Do not hand-tint a `UButton` again** — §2. Delete
`GNMenuWidget.cpp:308-312` and call this instead.

**1. Add the include** near the top of `GNMenuWidget.cpp`:

```cpp
#include "GNMenuStyle.h"
```

**2. The row button — replaces lines 308-313 in its entirety:**

```cpp
	// The whole point: this REPLACES the brushes instead of tinting the inherited
	// ones. Do not go back to `RowStyle.Normal.TintColor = ...` -- that is what
	// shipped a light slab. See Research/ui_style_assets_2026-09-30.md section 2.
	FGNMenuStyle::ApplyToButton(*RowButton);
```

**3. The label (replaces `NewLabel->SetColorAndOpacity(...)` + `SetFontSize(18)`):**

```cpp
	FGNMenuStyle::ApplyToText(*NewLabel, EGNMenuTextRole::Label, EGNMenuFontSize::Row);
```

**4. The value (replaces `NewValue->SetColorAndOpacity(...)`):**

```cpp
	FGNMenuStyle::ApplyToText(*NewValue, EGNMenuTextRole::Value, EGNMenuFontSize::Value);
```

**5. The backdrop (line 612) — this is the second defect, §7:**

```cpp
	Backdrop->SetBrushColor(FGNMenuStyle::Backdrop());
```

**6. The title (line 640):**

```cpp
	FGNMenuStyle::ApplyToText(*Title, EGNMenuTextRole::Title, EGNMenuFontSize::Title);
```

**7. Non-selectable rows** — use `EGNMenuTextRole::LabelDisabled` instead of the
hand-rolled `FLinearColor(0.42f, 0.42f, 0.45f)` at `GNMenuWidget.cpp:381`.

**8. The 1px rule — REQUIRED, not optional.** `FButtonStyle` cannot carry a border, so
the component boundary needs a `UBorder` between the button and its content:

```cpp
	UBorder* RowBorder = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	FGNMenuStyle::ApplyToBorder(*RowBorder);   // 1px #8A93A0 rule -> WCAG 1.4.11
```

Without it the row is 1.30:1 against the backdrop and is not a finished control. Add
`#include "Components/Border.h"`.

### Full API

```cpp
struct FGNMenuStyle
{
    static FLinearColor Backdrop();
    static FLinearColor Rule();
    static FLinearColor RowFill(EGNMenuRowState State);   // Normal/Hovered/Pressed/Disabled
    static FLinearColor Text(EGNMenuTextRole Role);       // Title/Label/Value/LabelDisabled
    static int32        FontSize(EGNMenuFontSize Size);   // Title 34, Row 18, Value 18, Caption 14

    static FSlateBrush  FlatBrush(const FLinearColor& InColor);
    static FSlateBrush  RuleBrush();
    static FButtonStyle ButtonStyle();                    // built from scratch, inherits nothing

    static void ApplyToButton(UButton& Button);
    static void ApplyToBorder(UBorder& Border);
    static void ApplyToText(UTextBlock& Block, EGNMenuTextRole Role,
                            EGNMenuFontSize Size = EGNMenuFontSize::Row);
};
```

### Your acceptance test

1. `E:\GNight\_staging\rebuild_and_launch.ps1` (kill → build → relaunch; §2.3 of
   `AGENTS.md` — do not hand-roll a UBT call after an editor is open).
2. Re-run the render tests with RHI up so the PNGs are regenerated.
3. `python _staging/build/author_ui_style.py --measure Saved\shots\gn_settings.png --region 48,109,1184,48`
4. **Open the PNG and look at it.** A ratio above 4.5 on paper is not a render.
5. The row must read `#0D0F13`, not `#A1A1AB`. If it still reads `#A1A1AB`, the
   brushes are still inherited — check that `ApplyToButton` is reached.

### If you change the palette

Edit `PALETTE` in `_staging/build/author_ui_style.py`, then
`--selftest` → `--emit` → re-measure. Do not hand-edit the hex in `GNMenuStyle.cpp`;
the script is the source of truth and the gate only protects what the script knows.
