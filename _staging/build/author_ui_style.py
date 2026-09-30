#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
author_ui_style.py -- single source of truth for the Night with Grandpa UI palette.

WHAT THIS IS
============
The settings / pause / calibration screens had a defect that no assertion could see:
a UButton styled with a dark FSlateColor(FLinearColor(0.10, 0.11, 0.13)) renders as a
LIGHT slab. The root cause is in the engine, not in this project's code, and it is
documented with file:line citations in Research/ui_style_assets_2026-09-30.md.

In one sentence: the default FButtonStyle's brushes are FSlateRoundedBoxBrush objects
(UMGCoreStyle.cpp:407) whose colour lives in the brush's TintColor *and* in
OutlineSettings, and the rounded-box draw path does not resolve the two the way a plain
9-slice texture brush does. Setting .TintColor on an INHERITED default brush is
therefore not a reliable way to recolour a button. The fix is to REPLACE the brushes
with FSlateColorBrush, which is a flat, textureless, NoImage box whose only colour
channel is TintColor (SlateColorBrush.h:12-49).

This script owns:
  * the palette (as sRGB hex -- never as raw floats, see THE TRAP below),
  * the WCAG contrast gate,
  * the C++ emission for Source/GrandpaNight/GNMenuStyle.{h,cpp},
  * a proof-sheet renderer,
  * a measurement mode for real engine PNGs.

THE TRAP THIS SCRIPT EXISTS TO AVOID
=====================================
FLinearColor(0.10f, 0.11f, 0.13f) is NOT sRGB #595D64. A raw float constructor takes
LINEAR values. The project's old row colour was written as raw floats, which is why
the authored value and the drawn value disagreed. Author colour in sRGB hex here, and
let the C++ do FLinearColor::FromSRGBColor(). Never hand-write linear floats.

THE HOUSE TRAP THIS GATE EXISTS TO AVOID
========================================
author_audio_zones.py reported four FAILURES for four working graphs because the
success counter and the success message sat inside the `if not good:` branch. A second
lane independently reinvented that same inverted verifier.

So: this gate accumulates into ONE list named `failures`, appends on FAILURE only, and
its verdict is derived from `len(failures)`. There is no local `healthy` flag, no
early `return 0`, and no success print inside a failure branch. `verify_gate()` returns
the failure list itself, so a caller cannot accidentally read anything else.

Run `python author_ui_style.py --selftest` to see the gate fail on purpose.

USAGE
=====
  python author_ui_style.py                 # verify the palette (default)
  python author_ui_style.py --selftest      # prove the gate actually fails
  python author_ui_style.py --emit          # write GNMenuStyle.h / .cpp
  python author_ui_style.py --sheet out.png # render the contrast proof sheet
  python author_ui_style.py --measure a.png b.png   # measure real engine renders
  python author_ui_style.py --emit-mcp      # print the MCP call plan (NOT executed)

EXECUTUTION STATUS: the palette/contrast/emit/sheet/measure paths are pure Python and
have been RUN. The --emit-mcp path requires a live editor and has NOT been run; see
the doc for why the C++ route was chosen instead.
"""

from __future__ import annotations

import argparse
import os
import sys

# ---------------------------------------------------------------------------
# PALETTE -- the single source of truth. sRGB hex ONLY.
#
# 1979 Soviet industrial: cold slate panels, near-black recessed rows, a single
# thin light rule as the only "bright" graphic element, tungsten-warm bone for
# labels and a cold phosphor blue for values.
# ---------------------------------------------------------------------------
PALETTE = {
    "backdrop":      "#242830",  # cold slate panel behind everything
    "rule":          "#8A93A0",  # the 1px boundary; carries WCAG 1.4.11
    "row_normal":    "#0D0F13",  # recessed near-black row
    "row_hovered":   "#333A45",  # visible lift
    "row_pressed":   "#2A313B",  # momentary lift
    "row_disabled":  "#262B33",  # present but inert
    "label":         "#ECE7DC",  # tungsten bone
    "value":         "#A8CBE4",  # cold phosphor
    "label_disabled": "#98A0AA",
    "title":         "#F5F1E8",
}

FONT_SIZES = {
    "title":  34,
    "row":    18,
    "value":  18,
    "caption": 14,
}

# WCAG 2.2 thresholds.
AA_TEXT = 4.5          # 1.4.3 Contrast (Minimum), normal-size text
AA_NON_TEXT = 3.0      # 1.4.11 Non-text Contrast, UI component boundaries

# Pairs that MUST clear AA_TEXT. (foreground, background, human label)
TEXT_PAIRS = [
    ("label",          "row_normal",   "row label on normal row"),
    ("label",          "row_hovered",  "row label on hovered row"),
    ("label",          "row_pressed",  "row label on pressed row"),
    ("label",          "row_disabled", "row label on disabled row"),
    ("label",          "backdrop",     "row label on backdrop"),
    ("value",          "row_normal",   "setting value on normal row"),
    ("value",          "row_hovered",  "setting value on hovered row"),
    ("value",          "row_pressed",  "setting value on pressed row"),
    ("label_disabled", "row_disabled", "disabled label on disabled row"),
    ("title",          "backdrop",     "screen title on backdrop"),
]

# Pairs that MUST clear AA_NON_TEXT. The 1px rule is what satisfies 1.4.11.
NON_TEXT_PAIRS = [
    ("rule", "backdrop",     "1px rule against backdrop"),
    ("rule", "row_normal",   "1px rule against normal row"),
    ("rule", "row_hovered",  "1px rule against hovered row"),
    ("rule", "row_pressed",  "1px rule against pressed row"),
    ("rule", "row_disabled", "1px rule against disabled row"),
]

# Reported but NOT gated. WCAG 1.4.11 is about identifying the component, not about
# separating transient states, and press/disabled are also carried by the cursor and
# by the label colour. Reported honestly so nobody mistakes these for passes.
SOFT_PAIRS = [
    ("row_hovered",  "row_normal",  "hover lift vs normal"),
    ("row_pressed",  "row_normal",  "press lift vs normal"),
    ("row_disabled", "row_normal",  "disabled vs normal"),
]

# ---------------------------------------------------------------------------
# COLOUR MATH -- WCAG 2.x relative luminance, computed in sRGB space exactly as
# the spec defines it. NOT a UE colour-space model; this is the standard.
# ---------------------------------------------------------------------------
def _to_linear(byte: int) -> float:
    c = byte / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    if len(v) != 6:
        raise ValueError("not a 6-digit sRGB hex: %r" % value)
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def relative_luminance(value: str) -> float:
    r, g, b = hex_to_rgb(value)
    return 0.2126 * _to_linear(r) + 0.7152 * _to_linear(g) + 0.0722 * _to_linear(b)


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio. Order-independent."""
    a, b = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------------------
# THE GATE
#
# Shape rules, learned the hard way from author_audio_zones.py:
#   * `failures` is the ONLY verdict channel. It grows on failure, never shrinks.
#   * `require()` appends on failure and returns nothing.
#   * verify_gate() RETURNS THE LIST. Callers read the list, not a local flag.
#   * There is no "all good" branch that can print success inside a failure path.
# ---------------------------------------------------------------------------
def verify_gate(palette: dict | None = None) -> list[str]:
    """Run every hard requirement. Return the list of failures (empty == pass).

    Returning the list -- rather than a bool -- is deliberate: it makes the
    inverted-verifier bug structurally hard to write, because there is no local
    boolean that a caller could invert by accident.
    """
    p = palette if palette is not None else PALETTE
    failures: list[str] = []

    def require(condition: bool, message: str) -> None:
        # Append on FAILURE. Never touch the list when the condition holds.
        if not condition:
            failures.append(message)

    # 0. Every named colour must exist and be a well-formed sRGB hex.
    for key in ("backdrop", "rule", "row_normal", "row_hovered", "row_pressed",
                "row_disabled", "label", "value", "label_disabled", "title"):
        require(key in p, "palette is missing required key %r" % key)
    for key, value in p.items():
        try:
            hex_to_rgb(value)
        except ValueError as exc:
            failures.append("palette[%r] is malformed: %s" % (key, exc))

    # Bail out on malformed input rather than raising a KeyError deep in the table.
    if failures:
        return failures

    # 1. Text contrast, WCAG 1.4.3.
    for fg, bg, label in TEXT_PAIRS:
        ratio = contrast_ratio(p[fg], p[bg])
        require(
            ratio >= AA_TEXT,
            "WCAG 1.4.3 text contrast %.2f:1 < %.1f:1 -- %s (%s on %s)"
            % (ratio, AA_TEXT, label, p[fg], p[bg]),
        )

    # 2. Non-text / boundary contrast, WCAG 1.4.11.
    for a, b, label in NON_TEXT_PAIRS:
        ratio = contrast_ratio(p[a], p[b])
        require(
            ratio >= AA_NON_TEXT,
            "WCAG 1.4.11 non-text contrast %.2f:1 < %.1f:1 -- %s (%s vs %s)"
            % (ratio, AA_NON_TEXT, label, p[a], p[b]),
        )

    # 3. The 1px rule is the ONLY element carrying the component boundary, so it
    #    must be a real colour and must not be the same as the backdrop.
    require(p["rule"] != p["backdrop"], "the 1px rule is the same colour as the backdrop")
    require(
        contrast_ratio(p["rule"], p["backdrop"]) >= AA_NON_TEXT,
        "the 1px rule no longer defines the row boundary against the backdrop",
    )

    return failures


def report(palette: dict | None = None) -> list[str]:
    """Print the full measurement table, then the gate verdict. Returns the failures."""
    p = palette if palette is not None else PALETTE
    print("=" * 78)
    print("Night with Grandpa -- UI palette, measured")
    print("=" * 78)
    print("\nrelative luminance (WCAG):")
    for key in ("backdrop", "rule", "row_normal", "row_hovered", "row_pressed",
                "row_disabled", "label", "value", "label_disabled", "title"):
        if key not in p:
            continue
        print("  %-15s %s  Y=%.5f" % (key, p[key], relative_luminance(p[key])))

    print("\nTEXT -- WCAG 1.4.3, must clear %.1f:1" % AA_TEXT)
    for fg, bg, label in TEXT_PAIRS:
        if fg not in p or bg not in p:
            continue
        r = contrast_ratio(p[fg], p[bg])
        print("  %-38s %6.2f:1  %s" % (label, r, "PASS" if r >= AA_TEXT else "FAIL"))

    print("\nNON-TEXT -- WCAG 1.4.11, must clear %.1f:1" % AA_NON_TEXT)
    for a, b, label in NON_TEXT_PAIRS:
        if a not in p or b not in p:
            continue
        r = contrast_ratio(p[a], p[b])
        print("  %-38s %6.2f:1  %s" % (label, r, "PASS" if r >= AA_NON_TEXT else "FAIL"))

    print("\nSTATE SEPARATION -- reported, deliberately NOT gated")
    for a, b, label in SOFT_PAIRS:
        if a not in p or b not in p:
            continue
        r = contrast_ratio(p[a], p[b])
        note = "perceptible" if r >= 1.5 else "weak (transient state, cursor + label colour also carry it)"
        print("  %-38s %6.2f:1  %s" % (label, r, note))

    # The verdict comes from the list, never from a local flag.
    failures = verify_gate(p)
    print("\n" + "-" * 78)
    if failures:
        print("GATE: FAIL -- %d requirement(s) unmet" % len(failures))
        for f in failures:
            print("  FAIL: %s" % f)
    else:
        print("GATE: PASS -- 0 unmet requirements "
              "(%d text pairs, %d non-text pairs, %d structural)"
              % (len(TEXT_PAIRS), len(NON_TEXT_PAIRS), 2))
    print("-" * 78)
    return failures


# ---------------------------------------------------------------------------
# SELF-TEST -- prove the gate is not inverted.
#
# Each case breaks exactly one requirement and asserts the gate reports it. If any
# case comes back with an empty failure list, the gate is broken and this exits
# non-zero. This is the check that would have caught author_audio_zones.py.
# ---------------------------------------------------------------------------
def selftest() -> int:
    print("=" * 78)
    print("GATE SELF-TEST -- each case injects one fault and expects a FAILURE")
    print("=" * 78)

    base = verify_gate()
    if base:
        print("ABORT: the shipped palette does not pass its own gate:")
        for f in base:
            print("  FAIL: %s" % f)
        return 1
    print("  [0] shipped palette                                  -> 0 failures  (expected 0)\n")

    cases = []

    def case(name: str, mutate, expect_substring: str):
        p = dict(PALETTE)
        mutate(p)
        got = verify_gate(p)
        caught = any(expect_substring in f for f in got)
        cases.append((name, len(got), caught))
        print("  [%d] %-46s -> %d failure(s)  %s"
              % (len(cases), name, len(got),
                 "caught" if caught else "*** NOT CAUGHT ***"))

    # A: text contrast regression -- the exact class of bug being fixed.
    case("label darkened until text fails 1.4.3",
         lambda p: p.update(label="#3A3A3A"), "WCAG 1.4.3 text contrast")

    # B: the rule loses the boundary.
    case("rule darkened to backdrop colour",
         lambda p: p.update(rule="#242830"), "1px rule")

    # C: malformed colour -- the structural check must fire.
    case("value set to a 3-digit hex",
         lambda p: p.update(value="#ABC"), "malformed")

    # D: a required key removed entirely.
    case("label_disabled key deleted",
         lambda p: p.pop("label_disabled"), "missing required key")

    # E: value colour regressed against the hovered row only.
    case("value dimmed (hover pair only)",
         lambda p: p.update(value="#4A4E55"), "WCAG 1.4.3 text contrast")

    # F: a soft-only change must NOT trip the gate -- proves it is not merely
    #    failing on everything, which is the other half of the inverted-verifier bug.
    p_soft = dict(PALETTE)
    p_soft["row_pressed"] = "#101215"
    soft_failures = verify_gate(p_soft)
    caught = len(soft_failures) == 0
    cases.append(("soft-only change trips nothing (negative control)", len(soft_failures), caught))
    print("  [%d] %-46s -> %d failure(s)  %s"
          % (len(cases), "soft-only change trips nothing (negative control)",
             len(soft_failures), "correct" if caught else "*** OVER-TRIPPING ***"))

    # Every entry is (name, n_failures, caught_flag); index 2 is the flag.
    injected = cases[:-1]      # the deliberate faults -- all must be caught
    negative = cases[-1:]      # the clean control -- must NOT be caught
    uncaught = [c for c in injected if not c[2]]
    over = [c for c in negative if not c[2]]
    print("\n%d/%d injected faults were caught." % (len(injected) - len(uncaught), len(injected)))
    if uncaught:
        for name, _, _ in uncaught:
            print("  *** GATE IS BROKEN, it missed: %s" % name)
        return 1
    if over:
        for name, _, _ in over:
            print("  *** GATE OVER-TRIPS, negative control wrong: %s" % name)
        return 1
    print("GATE SELF-TEST: PASS -- the gate fails when it should and stays quiet otherwise.")
    return 0


# ---------------------------------------------------------------------------
# C++ EMISSION
#
# The emitted C++ authors colour with FLinearColor::FromSRGBColor(FColor(...)) and
# NEVER with raw float literals. FLinearColor::FromSRGBColor is at
# Core/Public/Math/Color.h:180. A raw FLinearColor(r,g,b) constructor is also an
# sRGB conversion in 5.8 (Color.h:137, defined at :838) but it reads like a linear
# literal, which is exactly the confusion that caused this defect. Be explicit.
# ---------------------------------------------------------------------------
CPP_HEADER = r'''// GNMenuStyle.h -- the one place the settings / pause / calibration palette
// lives. Generated by _staging/build/author_ui_style.py -- edit the palette there,
// not here, then re-run with --emit.
//
// WHY THIS EXISTS (root cause, full citations in
// Research/ui_style_assets_2026-09-30.md):
//
// A UButton's default FButtonStyle does NOT have plain tinted brushes. Its Normal /
// Hovered / Pressed brushes are FSlateRoundedBoxBrush objects created at
// SlateCore/Private/Styling/UMGCoreStyle.cpp:407 with FUMGColor::Secondary, and the
// FSlateBrush base constructor receives that colour as its TintColor argument
// (SlateCore/Public/Brushes/SlateRoundedBoxBrush.h:188-194) while the outline is put
// into OutlineSettings (same file, :201). FUMGColor::Secondary is
// FLinearColor(0.495466, ...) -- SlateCore/Private/Styling/UMGCoreStyle.cpp:66.
//
// Those brushes are installed as the UButton default at
// Runtime/UMG/Private/Components/Button.cpp:26 (runtime) and :33 (editor), sourced via
// SlateCore/Private/Styling/DefaultStyleCache.cpp:25-26 and :79-80.
//
// SButton::OnPaint draws with a pure multiply chain -- Slate/Private/Widgets/Input/
// SButton.cpp:182-189, and specifically :188:
//
//     BrushResource->GetTint(InWidgetStyle)
//         * InWidgetStyle.GetColorAndOpacityTint()
//         * GetBorderBackgroundColor().GetColor(InWidgetStyle)
//
// Every factor multiplies, so a tint can only DARKEN what the brush already carries.
// Assigning .Normal.TintColor on an inherited default brush is therefore not a
// reliable way to recolour a button, and empirically it did not: two widget types
// with byte-identical tint code both rendered the same light slab, measured #A1A1AB.
//
// THE FIX: replace the brushes instead of tinting them. FSlateColorBrush
// (SlateCore/Public/Brushes/SlateColorBrush.h:12-49) is a flat box with
// DrawAs = Image, ImageType = NoImage, ResourceName = None and zero margins. It has
// no texture and no outline, so TintColor is its only colour channel and it cannot
// be overridden by an inherited resource.
//
// Do NOT use FSlateColorBrush(const FColor&) -- SlateColorBrush.h:29-31 calls
// InColor.ReinterpretAsLinear(), which reinterprets the bytes as already-linear and
// will brighten every colour you author. Use the FLinearColor overload, or let
// FromSRGBColor do the conversion.

#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateTypes.h"
#include "UObject/ObjectMacros.h"
#include "GNMenuStyle.generated.h"

class UBorder;
class UButton;
class UTextBlock;

UENUM(BlueprintType)
enum class EGNMenuTextRole : uint8
{
	Title,
	Label,
	Value,
	LabelDisabled
};

UENUM(BlueprintType)
enum class EGNMenuFontSize : uint8
{
	Title,
	Row,
	Value,
	Caption
};

UENUM(BlueprintType)
enum class EGNMenuRowState : uint8
{
	Normal,
	Hovered,
	Pressed,
	Disabled
};

/** %(APIDOC)s */
struct %(APINAME)s
{
	// -- palette ------------------------------------------------------------
	static FLinearColor Backdrop();
	static FLinearColor Rule();
	static FLinearColor RowFill(EGNMenuRowState State);
	static FLinearColor Text(EGNMenuTextRole Role);
	static int32 FontSize(EGNMenuFontSize Size);

	// -- brushes ------------------------------------------------------------
	static FSlateBrush FlatBrush(const FLinearColor& InColor);
	static FSlateBrush RuleBrush();
	static FButtonStyle ButtonStyle();

	// -- application --------------------------------------------------------
	static void ApplyToButton(UButton& Button);
	static void ApplyToBorder(UBorder& Border);
	static void ApplyToText(UTextBlock& Block, EGNMenuTextRole Role,
		EGNMenuFontSize Size = EGNMenuFontSize::Row);
};
'''

CPP_BODY = r'''
// ===========================================================================
// PALETTE
// ===========================================================================

/** Cold slate panel behind everything. */
FLinearColor FGNMenuStyle::Backdrop() { return FromSRGB(0x24, 0x28, 0x30); }

/**
 * The 1px boundary. This single element is what satisfies WCAG 1.4.11: two colours
 * that are both darker than roughly Y=0.05 can never reach 3:1 against each other,
 * because (Lhi+0.05)/(Llo+0.05) stays at or below 2.0 while Lhi <= 0.05. A dark UI
 * therefore CANNOT get its component boundary from the fill and needs an explicit
 * rule. Measured 4.76:1 against the backdrop.
 */
FLinearColor FGNMenuStyle::Rule() { return FromSRGB(0x8A, 0x93, 0xA0); }

FLinearColor FGNMenuStyle::RowFill(EGNMenuRowState State)
{
	switch (State)
	{
	case EGNMenuRowState::Hovered:  return FromSRGB(0x33, 0x3A, 0x45);
	case EGNMenuRowState::Pressed:  return FromSRGB(0x2A, 0x31, 0x3B);
	case EGNMenuRowState::Disabled: return FromSRGB(0x26, 0x2B, 0x33);
	case EGNMenuRowState::Normal:
	default:                        return FromSRGB(0x0D, 0x0F, 0x13);
	}
}

FLinearColor FGNMenuStyle::Text(EGNMenuTextRole Role)
{
	switch (Role)
	{
	case EGNMenuTextRole::Title:         return FromSRGB(0xF5, 0xF1, 0xE8);
	case EGNMenuTextRole::Value:         return FromSRGB(0xA8, 0xCB, 0xE4);
	case EGNMenuTextRole::LabelDisabled: return FromSRGB(0x98, 0xA0, 0xAA);
	case EGNMenuTextRole::Label:
	default:                             return FromSRGB(0xEC, 0xE7, 0xDC);
	}
}

int32 FGNMenuStyle::FontSize(EGNMenuFontSize Size)
{
	switch (Size)
	{
	case EGNMenuFontSize::Title:   return 34;
	case EGNMenuFontSize::Value:   return 18;
	case EGNMenuFontSize::Caption: return 14;
	case EGNMenuFontSize::Row:
	default:                       return 18;
	}
}

// ===========================================================================
// BRUSHES
//
// FSlateColorBrush, never the inherited default. See the header comment for the
// full root-cause chain.
// ===========================================================================

/** A flat, textureless box whose only colour channel is TintColor. */
FSlateBrush FGNMenuStyle::FlatBrush(const FLinearColor& InColor)
{
	return FSlateColorBrush(InColor);
}

/** The 1px boundary brush, for a UBorder wrapping the row. */
FSlateBrush FGNMenuStyle::RuleBrush() { return FSlateColorBrush(Rule()); }

/** A complete button style, built from scratch. Inherits nothing. */
FButtonStyle FGNMenuStyle::ButtonStyle()
{
	FButtonStyle Style;
	Style.SetNormal(FlatBrush(RowFill(EGNMenuRowState::Normal)));
	Style.SetHovered(FlatBrush(RowFill(EGNMenuRowState::Hovered)));
	Style.SetPressed(FlatBrush(RowFill(EGNMenuRowState::Pressed)));
	Style.SetDisabled(FlatBrush(RowFill(EGNMenuRowState::Disabled)));

	// These tints describe the CONTENT, not the box. Setting them white stops the
	// engine applying its own foreground tint on top of the text colour set by
	// ApplyToText.
	Style.SetNormalForeground(FSlateColor(FLinearColor::White));
	Style.SetHoveredForeground(FSlateColor(FLinearColor::White));
	Style.SetPressedForeground(FSlateColor(FLinearColor::White));
	Style.SetDisabledForeground(FSlateColor(FLinearColor::White));

	const FMargin Pad(18.0f, 8.0f, 18.0f, 8.0f);
	Style.SetNormalPadding(Pad);
	Style.SetPressedPadding(Pad);
	return Style;
}

// ===========================================================================
// APPLICATION
// ===========================================================================

void FGNMenuStyle::ApplyToButton(UButton& Button)
{
	// SetStyle, not direct .WidgetStyle access: the UPROPERTY is deprecated for
	// direct access since 5.2 (Button.h:37-40) and the setter is declared at
	// Button.h:117. UButton::SetStyle stores into WidgetStyle and forwards to the
	// slate widget at Button.cpp:140-147.
	Button.SetStyle(ButtonStyle());
}

/** Gives a UBorder the 1px rule that carries the component boundary. */
void FGNMenuStyle::ApplyToBorder(UBorder& Border)
{
	Border.SetBrush(RuleBrush());
	Border.SetPadding(FMargin(1.0f));
	Border.SetBrushColor(FLinearColor::White);
}

// NOTE the parameter is named Block, not Text: a parameter named Text would shadow
// the Text() accessor this very function calls.
void FGNMenuStyle::ApplyToText(UTextBlock& Block, EGNMenuTextRole Role,
	EGNMenuFontSize Size)
{
	Block.SetColorAndOpacity(FSlateColor(Text(Role)));
	Block.SetFontSize(static_cast<float>(FontSize(Size)));
}
'''

CPP_API_DOC = (
    "The settings / pause / calibration palette. Every colour is authored in sRGB "
    "and converted with FLinearColor::FromSRGBColor, so the values in this file and "
    "the values on screen are the same values."
)


def emit_cpp(project_root: str) -> list[str]:
    """Write GNMenuStyle.h and GNMenuStyle.cpp. Returns a list of problems."""
    problems: list[str] = []
    src_dir = os.path.join(project_root, "Source", "GrandpaNight")
    if not os.path.isdir(src_dir):
        problems.append("module source directory not found: %s" % src_dir)
        return problems

    header = CPP_HEADER % {"APINAME": "FGNMenuStyle", "APIDOC": CPP_API_DOC}

    body = ("// GNMenuStyle.cpp -- implementation of FGNMenuStyle.\n"
            "// Generated by _staging/build/author_ui_style.py -- edit the palette\n"
            "// there, not here, then re-run with --emit.\n\n"
            '#include "GNMenuStyle.h"\n\n'
            '#include "Brushes/SlateColorBrush.h"\n'
            '#include "Components/Border.h"\n'
            '#include "Components/Button.h"\n'
            '#include "Components/TextBlock.h"\n\n'
            "namespace GNMenuStylePrivate\n{\n"
            "\t/** sRGB -> linear. See the header for why raw float literals are banned. */\n"
            "\tFORCEINLINE FLinearColor FromSRGB(uint8 R, uint8 G, uint8 B)\n"
            "\t{\n"
            "\t\t// FLinearColor::FromSRGBColor is Core/Public/Math/Color.h:180.\n"
            "\t\treturn FLinearColor::FromSRGBColor(FColor(R, G, B, 255));\n"
            "\t}\n"
            "}\n\n"
            "using namespace GNMenuStylePrivate;\n"
            + CPP_BODY)

    for name, text in (("GNMenuStyle.h", header), ("GNMenuStyle.cpp", body)):
        path = os.path.join(src_dir, name)
        try:
            with open(path, "w", encoding="utf-8", newline="\r\n") as fh:
                fh.write(text)
            print("wrote %s (%d bytes)" % (path, len(text)))
        except OSError as exc:
            problems.append("could not write %s: %s" % (path, exc))
    return problems


# ---------------------------------------------------------------------------
# MEASUREMENT -- read a real engine render and report its contrast.
#
# This is the only kind of evidence that settles what a player sees. It reports
# the modal "slab" colour in a region and the text colour, then the ratio.
# ---------------------------------------------------------------------------
def measure_png(path: str, region=None) -> list[str]:
    """Return a list of human-readable measurement lines (empty on hard failure)."""
    notes: list[str] = []
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        return ["PIL/numpy unavailable -- cannot measure %s" % path]
    if not os.path.isfile(path):
        return ["missing: %s" % path]
    try:
        img = Image.open(path).convert("RGB")
    except Exception as exc:                      # noqa: BLE001
        return ["could not open %s: %s" % (path, exc)]
    arr = np.asarray(img).astype(int)
    h, w = arr.shape[0], arr.shape[1]
    notes.append("%s  %dx%d" % (os.path.basename(path), w, h))
    if region:
        x, y, rw, rh = region
        arr = arr[y:y + rh, x:x + rw]
        if arr.size == 0:
            return notes + ["region %r is outside the image" % (region,)]

    flat = arr.reshape(-1, 3)
    # Modal colour = the slab or backdrop the player is reading text on.
    uniq, counts = np.unique(flat, axis=0, return_counts=True)
    order = np.argsort(-counts)
    slab = uniq[order[0]]
    slab_hex = rgb_to_hex(slab)
    slab_share = 100.0 * counts[order[0]] / len(flat)
    notes.append("  dominant (slab)   %s  %.1f%% of region" % (slab_hex, slab_share))

    # The text is the brightest thing that is not the slab.
    dist = np.abs(uniq.astype(int) - slab.astype(int)).sum(axis=1)
    lum = uniq[:, 0] * 0.2126 + uniq[:, 1] * 0.7152 + uniq[:, 2] * 0.0722
    slab_lum = lum[order[0]]
    cand = [(i, lum[i], counts[i]) for i in range(len(uniq))
            if dist[i] > 24 and lum[i] > slab_lum + 12]
    if not cand:
        notes.append("  no distinct text colour found in this region")
        return notes
    # Keep the ORIGINAL index: sorting the tuples must not renumber `uniq`.
    best = max(cand, key=lambda t: (t[1], t[2]))
    text_hex = rgb_to_hex(uniq[best[0]])
    ratio = contrast_ratio(text_hex, slab_hex)
    verdict = "PASS" if ratio >= AA_TEXT else "FAIL"
    notes.append("  text              %s" % text_hex)
    notes.append("  contrast          %.2f:1  vs AA %.1f:1  -> %s"
                 % (ratio, AA_TEXT, verdict))
    if ratio < AA_TEXT:
        notes.append("  NOTE: this region does not meet WCAG 1.4.3 for body text.")
    return notes


# ---------------------------------------------------------------------------
# PROOF SHEET -- a rendered artefact, generated here (NOT an engine screenshot).
# ---------------------------------------------------------------------------
def render_sheet(out_path: str) -> list[str]:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return ["PIL unavailable -- cannot render the sheet"]
    w, h = 1280, 900
    img = Image.new("RGB", (w, h), (12, 12, 14))
    d = ImageDraw.Draw(img)

    d.text((32, 22), "FGNMenuStyle -- contrast proof sheet", fill=(245, 241, 232))
    d.text((32, 44), "generated by author_ui_style.py -- NOT an engine render",
           fill=(150, 156, 166))
    d.text((32, 60), "WCAG 2.2  |  text %.1f:1  |  non-text %.1f:1"
           % (AA_TEXT, AA_NON_TEXT), fill=(150, 156, 166))

    # --- Row swatches, as a player would see them on the backdrop ---
    x0, y0, sw, sh, gap = 32, 96, 1216, 74, 12
    d.rectangle([x0, y0, x0 + sw, y0 + 320], fill=hex_to_rgb(PALETTE["backdrop"]))
    # (fill key, ink key, caption). The ink key must NOT be the fill key -- drawing
    # text in its own fill colour is invisible, which is the very defect this
    # whole lane exists to fix.
    states = [
        ("row_normal",   "label",          "NORMAL"),
        ("row_hovered",  "label",          "HOVERED"),
        ("row_pressed",  "label",          "PRESSED"),
        ("row_disabled", "label_disabled", "DISABLED"),
    ]
    yy = y0 + 14
    for fillkey, inkkey, caption in states:
        fill = hex_to_rgb(PALETTE[fillkey])
        d.rectangle([x0 + 8, yy, x0 + sw - 8, yy + sh], fill=fill,
                    outline=hex_to_rgb(PALETTE["rule"]), width=1)
        d.text((x0 + 28, yy + 14), "Display Mode", fill=hex_to_rgb(PALETTE[inkkey]))
        d.text((x0 + 28, yy + 40), "RT / Path Tracing",
               fill=hex_to_rgb(PALETTE["value"]))
        r_ink = contrast_ratio(PALETTE[inkkey], PALETTE[fillkey])
        r_val = contrast_ratio(PALETTE["value"], PALETTE[fillkey])
        d.text((x0 + sw - 300, yy + 26),
               "%s   label %.2f:1  value %.2f:1" % (caption, r_ink, r_val),
               fill=hex_to_rgb(PALETTE["rule"]))
        yy += sh + gap

    # --- Measured table ---
    ty = y0 + 356
    d.text((32, ty), "measured contrast", fill=(245, 241, 232))
    ty += 22
    for fg, bg, label in TEXT_PAIRS:
        r = contrast_ratio(PALETTE[fg], PALETTE[bg])
        ok = r >= AA_TEXT
        d.rectangle([32, ty + 4, 48, ty + 16], fill=hex_to_rgb(PALETTE[fg]))
        d.text((60, ty + 3), "%-38s %6.2f:1  %s"
               % (label, r, "PASS" if ok else "FAIL"),
               fill=(245, 241, 232) if ok else (255, 120, 120))
        ty += 19
    ty += 10
    for a, b, label in NON_TEXT_PAIRS:
        r = contrast_ratio(PALETTE[a], PALETTE[b])
        ok = r >= AA_NON_TEXT
        d.rectangle([32, ty + 4, 48, ty + 16], fill=hex_to_rgb(PALETTE[a]))
        d.text((60, ty + 3), "%-38s %6.2f:1  %s"
               % (label, r, "PASS" if ok else "FAIL"),
               fill=(245, 241, 232) if ok else (255, 120, 120))
        ty += 19

    d.text((32, h - 26),
           "swatch outlines are the 1px rule (#8A93A0) -- the element that carries "
           "WCAG 1.4.11", fill=(150, 156, 166))
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        img.save(out_path)
        print("wrote %s" % out_path)
    except OSError as exc:
        return ["could not write %s: %s" % (out_path, exc)]
    return []


# ---------------------------------------------------------------------------
# MCP PLAN -- printed, deliberately NOT executed.
# ---------------------------------------------------------------------------
def emit_mcp_plan() -> int:
    print(__doc__.split("USAGE")[0].strip())
    print()
    print("MCP call plan (NOT EXECUTED -- requires a live editor under the lock)")
    print("-" * 78)
    print("""
There is deliberately no USlateWidgetStyleAsset path here. A .uasset must be written
into Content/, and per the lane constraints I will not write into Content/ without a
verified write-back path. The C++ route is used instead because it is reviewable as
text, it is covered by the existing build, and it needs no asset round-trip.

If a lane later wants the asset form, the plan is:

  1. KILL first, then create the asset with the editor stopped. The
     AssetTools.create_asset factory must be an INSTANCE, not the class:
         unreal.AssetTools.create_asset("GNMenuStyleAsset", "/Game/GrandpaNight/UI",
             unreal.SlateWidgetStyleAsset, unreal.SlateWidgetStyleAssetFactoryNew())
     Passing the class raises
         Cannot nativize 'SlateWidgetStyleAssetFactoryNew' as 'Factory' (ObjectProperty)
     -- measured in this project, see _staging/build/ingest_level_materials.py:1846-1849.

  2. PROBE PIN NAMES ONCE PER SESSION AND PRINT THEM. connect_material_expressions
     returns a bare False on a pin-name miss with no diagnostic at all
     (ingest_level_materials.py:1227, :1293). Probing is what unblocks it.

  3. In 5.8 TextureSampleParameter2D's coordinate input is 'UVs', NOT 'Coordinates'
     (measured: in='Coordinates' -> False, in='UVs' -> True;
     ingest_level_materials.py:1339-1343).

  4. set_properties 'values' must be a JSON STRING and the call is ALL-OR-NOTHING.

  5. Array arguments get mangled on direct calls -- use the programmatic toolset.

None of the above is needed for the C++ route, which is why the C++ route won.
""")
    return 0


# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true",
                    help="inject faults and prove the gate catches them")
    ap.add_argument("--emit", action="store_true",
                    help="write Source/GrandpaNight/GNMenuStyle.{h,cpp}")
    ap.add_argument("--sheet", metavar="PNG", help="render the contrast proof sheet")
    ap.add_argument("--measure", nargs="+", metavar="PNG",
                    help="measure contrast in real engine renders")
    ap.add_argument("--region", metavar="X,Y,W,H",
                    help="restrict --measure to a sub-rectangle, e.g. 48,109,1184,48")
    ap.add_argument("--emit-mcp", action="store_true",
                    help="print the MCP asset plan (not executed)")
    ap.add_argument("--root", default=r"E:\GNight", help="project root")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.measure:
        region = None
        if args.region:
            try:
                region = tuple(int(v) for v in args.region.split(","))
            except ValueError:
                print("ERROR: --region must be four integers X,Y,W,H")
                return 1
            if len(region) != 4:
                print("ERROR: --region must be four integers X,Y,W,H")
                return 1
        lines: list[str] = []
        for png in args.measure:
            lines.extend(measure_png(png, region))
            lines.append("")
        print("\n".join(lines))
        return 0

    if args.sheet:
        problems = render_sheet(args.sheet)
        if problems:
            for p in problems:
                print("ERROR: %s" % p)
            return 1
        return 0

    if args.emit:
        problems = emit_cpp(args.root)
        if problems:
            for p in problems:
                print("ERROR: %s" % p)
            return 1
        # Emitting is not the gate. The gate runs regardless, and its verdict alone
        # decides the exit code.
        return 0 if not report() else 1

    if args.emit_mcp:
        return emit_mcp_plan()

    # Default: verify.
    failures = report()
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
