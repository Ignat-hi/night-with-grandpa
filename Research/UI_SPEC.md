# UI SPEC — Night with Grandpa (UE 5.8)

**Owner:** UI lane. **Scope:** every widget in the game, plus the one new C++ class (`UGNSubtitleWidget`, delivered).
**Status:** design complete, **zero assets built** — the editor was owned by another lane. Build order is queued in `E:\GNight\_staging\ui_build_checklist.md`.

> **Standing honesty rule for this document.** Every reflection path, property name and cvar below was read out of the **installed** engine at `C:\Users\Ignat\UE5.8\UE_5.8` or out of this project's own files, and the file:line is given. Where I could not verify something, it says so and gives the command to check it. There are no invented UMG property names here. If a name is marked `[VERIFY]`, treat it as unproven.

---

## 0. Verification basis

| Fact this spec depends on | Source | Verified how |
|---|---|---|
| `BindWidget` is a **metadata** keyword, not a UPROPERTY specifier | `Components/Widget.h:68-70` | read |
| `NativeTick(const FGeometry&, float)` is the C++ tick override | `Blueprint/UserWidget.h:1586` | read |
| A WBP child's C++ `NativeTick` fires iff the native parent lacks `meta=(DisableNativeTick)` | `UMGEditor/Private/WidgetBlueprint.cpp:1563` → `bClassRequiresNativeTick = !NativeParent->HasMetaData("DisableNativeTick")`, consumed at `UserWidget.cpp:2360` | read, both ends |
| Setting the WBP's **Tick Frequency** to anything but `Auto` **disables** ticking | `UserWidget.cpp:2348-2370` — `bool bCanTick = false;` then `if (TickFrequency == Auto) {…}`; any other value skips the branch and leaves it false | read |
| `SetRenderOpacity` / `GetRenderOpacity` | `Components/Widget.h:598,602` | read |
| `UTextBlock::SetText/SetColorAndOpacity/SetShadowOffset/SetShadowColorAndOpacity/SetAutoWrapText/SetWrapTextAt/SetLineHeightPercentage/SetJustification` | `Components/TextBlock.h` + `Components/TextWidgetTypes.h:83-92` (`SetJustification`, `SetWrappingPolicy`, `SetAutoWrapText`, `SetWrapTextAt`, `SetLineHeightPercentage`, `SetMargin` all exist) | read |
| `UImage::SetBrush/SetColorAndOpacity/SetBrushFromMaterial` | `Components/Image.h` | read |
| `UProgressBar::SetPercent/SetFillColorAndOpacity` | `Components/ProgressBar.h` | read |
| `USizeBox::SetWidthOverride/SetHeightOverride/MinDesired*` | `Components/SizeBox.h` | read |
| `EAntiAliasingMethod` = `None 0, FXAA 1, TemporalAA 2, MSAA 3, TSR 4, SMAA 5` — **no DLSS member** | `Engine/Public/SceneUtils.h` | read |
| `ECVF_SetBy*` override order, weak→strong: `Scalability 02 < GameSetting 03 < ProjectSetting 04 < SystemSettingsIni 05 < DeviceProfile 07 < GameOverride 09 < Code 0E < Console 10` | `Core/Public/HAL/IConsoleManager.h:152-187` | read |
| `GEngine->Exec` writes cvars at **`ECVF_SetByConsole`** | `Core/Private/HAL/ConsoleManager.cpp:3228` and `:3007` | read |
| `FText::EqualTo/IsEmpty/GetEmpty` | `Core/Public/Internationalization/Text.h:599,626,410` | read |
| `UWorld::GetSubsystem<T>()` | `Engine/Classes/Engine/World.h:4314` | read |
| Engine default UI font **Roboto covers Cyrillic** | measured with `System.Windows.Media.GlyphTypeface`: `Roboto-Regular.ttf` = 878 glyphs, contains U+0410 / U+0430 / U+044F | measured, not assumed |
| `DroidSansFallback.ttf` = 34 492 glyphs, also Cyrillic-capable | same measurement | measured |
| Subsystem subtitle API is a **pull**, language-timed | `GNVoiceSubsystem.h:110-115`, `.cpp:339-362` | read |

### 0.1 Cross-checked against `Research/FOR_RESEARCHER.md` (pass-2 ledger, 2026-09-26)

⚠ **That file did not exist when this lane started** — it appeared at 00:59:42, mid-task. The standing rule was honoured by re-reading it before reporting, and it is load-bearing for three sections below. Result of the cross-check:

| # | `FOR_RESEARCHER.md` | Effect on this document |
|---|---|---|
| 1 | **F2** gives the identical `ECVF_SetBy` table I read from `IConsoleManager.h:150-187`, same values, and **REFUTED-2** explicitly overturns the project's old doctrine. | ✅ **Independently confirms §6.2.** My correction (that `ECVF_SetByGameSetting` is *weaker* than `ECVF_SetBySystemSettingsIni`, so the brief's suggested fix alone is insufficient) is corroborated by a second lane. **Two documents in this project have the precedence backwards** — the brief and `DefaultDeviceProfiles.ini:158-159`. |
| 2 | **F1 / REFUTED-1** — `deferred - dummy variable created` does **not** mean a cvar is dead; the value *and its priority* transfer on real registration. `Set CVar` is logged **only on a change** (`ConfigUtilities.cpp:388`). | ✅ **Validates the method used in §6.4.** I established the DLSS probe failure by scanning the plugin **source** for cvar registrations, not by reading a log — which is the method F1 endorses. §6.4's conclusion is unaffected. **The project's usual log-reading audit would have given the wrong answer here.** |
| 3 | **F14** — NVIDIA's own Streamline guide (v2.14.1, the same generation as the installed DLSS 4.5 plugin): `dlaaPreset/qualityPreset/balancedPreset = ePresetK`, `performancePreset = ePresetM`, `ultraPerformancePreset = ePresetL`; usable band **J–O**. | ✅ **Independently confirms the §6.4 mapping**, which I had derived from the installed `EDLSSPreset` tooltips. Two sources, same answer, and it also settles Ultra Quality to the **J–O** band. |
| 4 | **F10** — CPML is scoped to "the model or its output", and a human re-performing a script is **neither**, so re-recording falls outside the licence entirely. | ✅ **Strengthens the header's legal note** from "must be re-recorded" to "re-recording is provably licence-clean, on an explicit definition, not by inference." |
| 5 | ⚠ **F2's scalability interlock** — `ConfigUtilities.cpp:337-346`: an `sg.*` key whose cvar lacks `ECVF_Scalability` is **silently dropped** with an `ensureMsgf`. **O10** names this the project's highest-value new audit target (`DefaultScalability.ini`, 650 keys). | ⚠ **NEW RISK to this menu — see §6.9.** The tier rows *advertise* promises (`Ultra` ⇒ "ResQual 100") that this interlock can silently void. |
| 6 | **O2** — "DLSS RR requires an RT input signal" is **still unsourced from primary**, third pass. | ⚠ §6.1 row 6: the *code* greys the RR row out (`GNGameUserSettings.cpp:174-184`), but the **justification comment in that code is not a verified fact.** Moot in practice while `IsRayReconstructionAvailable()` returns false (§6.4), but do not restate the justification as established. |

**What `FOR_RESEARCHER.md` does NOT touch:** it contains nothing about UMG, widgets, subtitles, HUD or the HDR screen. **No widget spec in §3–§5 or §6.6–6.8 was corrected, invalidated or contradicted by it.** The listen-vignette design, the subtitle design and the HDR calibration spec stand as written.

---

## 1. Hard rules (these override taste)

1. **⛔ NEVER render `EGNProximity`. No exceptions, no "temporary" debug build.** `GAMEPLAY_LOOP.md` §9.2 and `LEVELS_TOWER_HOMEDAWN_SPEC.md:380` reach this independently: a distance readout converts a *listening* problem into a *reading* problem, and the listening problem is the game. Threat information is **audio, directional**. If a threat indicator is ever needed, it is a binaural/7.1.4 cue, not a pixel.
2. **No unread numbers.** No `dist=12m`, no `stamina: 4.2`, no debug text in a shipping HUD. The GDD's horror is a *scale*, not a readout (`GAMEPLAY_LOOP.md` §5.4: «шкала», not a number). The **only** numerals permitted in the HUD are the night clock and the settings menu.
3. **The base loop's HUD is nearly empty.** Outside a chase and outside cover, the screen shows the clock and nothing else. A permanent stamina bar advertises a verb the player does not have yet (`GDD.md:166` scopes sprint to chases).
4. **Nothing in the HUD is a health bar, a minimap, or a compass.** He hunts by sound; you hunt by listening.
5. **Every widget has a caller and a screenshot.** No widget is specified here that §9 cannot be verified against.

---

## 2. Type and layout

**Reference resolution** 1920×1080. All sizes below are in reference pixels; set the root CanvasPanel to a `ScaleBox` (or DPI curve) so 1280×720 and 2560×1440 letterbox correctly rather than clip.

**Font — verified, and the obvious trap is not the one that bites:**

- **Roboto** (the engine default, `Engine/Content/Slate/Fonts/Robot-Regular.ttf`) **does contain Cyrillic** — 878 glyphs including U+0410/U+0430/U+044F, measured. One composite font covers RU and EN, so **there is no per-language font swap** and therefore no missing-glyph class of bug. Use Roboto everywhere by default.
- Fallback if any glyph is ever missing: **DroidSansFallback** (34 492 glyphs, same folder). Not needed today; recorded so a future agent does not go font-hunting.
- **1979 USSR domestic register `[PROPOSED]`:** the correct typographic voice is a **narrow grotesque with a mechanical feel**, not a typewriter face. Typewriter faces (Courier/Consolas) read as *1940s office*, and worse, they make Cyrillic look American because Courier's Cyrillic is a poor fit. Recommendation: **Roboto Condensed** (shipped: `Roboto-BoldCondensed.ttf`, `Roboto-ItalicCondensed` etc. in the same folder) at **uppercase with +6% letter-spacing** for labels and section headers, and regular Roboto for body. This is `[PROPOSED]` design, subject to LO. It is a *style* choice, not a technical constraint, and it must not block the build.
- **All copy is bilingual and switchable at runtime** via `UGNVoiceSubsystem::SetLanguage(EGNAudioLanguage)`, which persists to `Saved/GNVoice.ini` (`.cpp:159-161`). **⚠ Every string in this document is `[DRAFT]` — the GDD contains no menu copy at all** (checked: the only UI line in `GDD.md` is roadmap item 6, `GDD.md:137` «UI: часы ночи, шкала дыхания, батарея фонаря»). Nothing here is LO-approved wording. Strings marked **GDD** are quoted verbatim and *are* approved.

**Subtitle legibility rule (this is a hard spec, not a suggestion):**

| Property | Value | Why |
|---|---|---|
| Font size | **30** at 1080p (≈2.8 % of height) | broadcast subtitle convention is 2–3 % of frame height |
| Max width | **1280 px** (`SetWrapTextAt(1280)` inside a `SizeBox` width override) | 66 % of frame width; keeps text off the extreme edges where the eye loses it |
| **Max 2 lines** | enforced by `SizeBox` `MaxDesiredHeight` + `SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis)` | a 3rd line is read as a wall of text and stops being listened to |
| Outline | `UTextBlock::SetShadowOffset(FVector2D(2,2))` + `SetShadowColorAndOpacity(FLinearColor(0,0,0,0.85))` — **and** a font outline material | a 2 px offset shadow alone disappears against the sodium-lamp bloom; the outline is what survives it |
| Safe area | block anchored bottom-centre, **bottom offset 90 px** (≈8 % of 1080) | clears the stamina bar (bottom-centre) and the objective line |
| Anchor | bottom-centre, alignment (0.5, 1.0) | |
| Never | a background plate behind dialogue | a plate is a UI element in a game about a man in the dark; it also hides the thing he is behind |

**Measured against the real manifest** (22 entries, `Audio/Voice/subtitles.json`): longest RU string is **47 characters**, longest EN is **62 characters**. At 30 px Roboto, 62 characters is ≈1050 px — **fits on one line inside the 1280 px box.** So the 2-line cap will rarely engage at 1080p and *will* engage at 720p or with a larger font. That is the correct relationship: the cap is a guarantee, not the common case.

---

## 3. Widget catalogue

Z-order is the render order inside `WBP_HUD`'s CanvasPanel (higher = on top).

| Z | Widget asset | C++ parent | Anchor | Visible when |
|---|---|---|---|---|
| 0 | `WBP_ListenVignette` | `UUserWidget` (plain) | full-screen stretch | `bListening == true` |
| 10 | `WBP_NightClock` | `UUserWidget` | top-centre | whole night, all levels |
| 20 | `WBP_ObjectiveLine` | `UUserWidget` | top-centre, under clock | past the intro cutscene |
| 30 | `WBP_FlashlightBattery` | `UUserWidget` | bottom-left | `bFlashlightOn \|\| battery < 100 %` |
| 40 | `WBP_StaminaBar` | `UUserWidget` | bottom-centre | `bChaseActive \|\| in hide volume` |
| 50 | `WBP_CrouchIndicator` | `UUserWidget` | bottom-centre, above bar | crouched |
| 60 | `WBP_Subtitle` | **`UGNSubtitleWidget`** ✅ delivered | bottom-centre, offset 90 | a voice line is active |
| 100 | `WBP_DeathCard` | `UUserWidget` | full-screen | `bDead` |
| 200 | `WBP_PauseMenu` | `UUserWidget` | full-screen | game paused |
| 300 | `WBP_SettingsMenu` | `UUserWidget` | full-screen | opened from main or pause |
| 400 | `WBP_MainMenu` | `UUserWidget` | full-screen | boot / after death |

### 3.1 `WBP_HUD` — the root

**Purpose:** the single always-added-in-viewport widget. Everything else is a child, so there is exactly one `AddToViewport` in the whole game.
**Who creates it:** ⚠ **there is no `AHUD` subclass in this project, and adding one is a C++ change outside my lane.** `HUDClass` on the GameMode only accepts an `AHUD` — a `UUserWidget` cannot be a HUD class. Therefore: **a per-level Blueprint (or a PlayerController Blueprint child) calls `Create Widget(WBP_HUD)` → `Add To Viewport` in `BeginPlay`.** Zero C++ change, zero `Config/` change. The level lane owns that one line.
**Layout:** `CanvasPanel` root, `SizeBox` 1920×1080 inside a `ScaleBox` set to `Scale to Fit` (letterbox, never crop — cropping the vignette on an ultrawide is worse than bars).
**States:** normal · paused (children 0–60 keep ticking but are covered by Z 200) · dead (child Z 100 up).

### 3.2 `WBP_NightClock` — top-centre

**Purpose:** the night clock. `GDD.md:43` asks for it explicitly: «фаза 2 — реальные 8 минут до 6:00 (шкала ночи, **часы на экране**)».
**Shows:** `00:00` … `06:00`. **No other numerals anywhere.**
**Source of truth (all three exist, all read-only):**
- `AGrandpaNightGameMode::GetCurrentGameHour()` → `float`, 0..6, 0 = midnight (`GrandpaNightGameMode.h:36-37`) — `BlueprintPure`
- `GetNightProgress()` → `float` 0..1 (`:40-41`) — `BlueprintPure`
- `OnGameHourPassed(int32 Hour)` (`:64-65`) — `BlueprintImplementableEvent`

**Layout:** anchor top-centre, alignment (0.5, 0), **top offset 40 px**. `SizeBox` 200×48. `TextBlock`, Roboto Medium **26**, letter-spacing +4, colour **#C8C2B4** (dirty bone — never pure white; pure white on a night scene reads as a UI overlay, which is exactly what this must not look like). Rendered with the same 2 px shadow as subtitles.

**Format rule `[PROPOSED]`:** `FText::AsNumber` is **wrong** here — it would localise digits and add grouping. Format by hand from `GetCurrentGameHour()`: `Hour = FloorToInt(H)`, `Minute = FloorToInt(Frac(H) * 60)`, then `FString::Printf(TEXT("%02d:%02d"), …)` and wrap in `FText::AsCultureInvariant`. This keeps `0:00` in RU and `00:00` in EN identical, which is correct — a clock is not a sentence.

**States:**
- **normal** — as above.
- **Phase 1 caveat `[PROPOSED]`:** `GAMEPLAY_LOOP.md` §2.2/§2.3 rules that in Phase 1 the clock is *atmosphere*, not the win condition (`GDD.md:43` says Phase 1 is «любое время»). So in `L_ParkNight` the clock should render at **50 % opacity** — present, readable, not a countdown the player is being timed against. Phase 2 (`L_FactoryNight`, `RealSecondsPerGameHour = 80.0`) renders at full opacity. This is a per-level parameter on the widget, set by the level Blueprint, not a hardcoded branch.
- **last hour** — at `GetNightProgress() > 0.833` (hour 5), the clock colour shifts to **#D8C89A** (sodium amber). `GAMEPLAY_LOOP.md` §2.1: at 05:00–06:00 «часы — теперь антагонист». `[PROPOSED]`, and the only colour change the clock ever makes.

⚠ **`OnGameHourPassed` has never been observed firing in PIE** (`BEAT_SHEET.md:153`, per `GAMEPLAY_LOOP.md` §9.1). **Therefore the clock must NOT be driven by it.** Drive it from `GetCurrentGameHour()` polled in the widget's own tick, exactly like the subtitle. Treat the delegate as an optional audio stinger hook only. **Verify before building against it** — this is the doc's own warning, repeated.

### 3.3 `WBP_StaminaBar` — bottom-centre, **two skins, one bar**

**Purpose:** the single shared stamina/air pool. `GAMEPLAY_LOOP.md` §5.3 is the reconciliation and I adopt it unchanged: **one pool, sprint drains 1.0/s, breath-hold drains 1.2/s, no second bar, no second widget.** `GDD.md:42` calls it «шкала воздуха», `GDD.md:168` ties stamina to breath — two bars would be a lie about the model.
**Source of truth (both exist):**
- `AGNCharacter::GetStaminaNormalized()` → `float` 0..1, `BlueprintPure` (`GNCharacter.h:87-88`). **Zero-safe**: returns 1.0 on a zero pool.
- `OnStaminaChanged(float Normalized)` — `BlueprintImplementableEvent`, **quantised to 20 steps** (`GNCharacter.h:128-129`). **Do not raise the quantisation** — 20 steps is the right call and re-polling every frame would be wasted work.

**Layout:** anchor bottom-centre, alignment (0.5, 0), **bottom offset 120 px** (clears the subtitle's 90 px). `SizeBox` **320 × 8** (the figure is `GAMEPLAY_LOOP.md` §5.4's, `[PROPOSED]`). Inner: a 2-slot `Overlay` — slot 0 a `Border` track at #1A1814, slot 1 a `Border` fill whose `SetColorAndOpacity` is driven by the value. **No `ProgressBar`:** `UProgressBar` draws a rounded, gradient-filled, auto-scaled bar and there is no way to make it read as a Soviet industrial gauge. A `Border` is the honest shape.

**States:**

| State | Condition | Fill colour | Extra |
|---|---|---|---|
| Sprint skin | `IsChaseActive()` | `>0.5` **#D8D4CC** · `0.2–0.5` **#C89A3C** amber · `<0.2` **#A32B1E** red | — |
| Breath skin | inside a `HideVolume` | same ramp | **`<0.2` + breath held → pulse at 2 Hz**, scale 1.0→1.06, opacity 0.75→1.0 |
| **Hidden** | `!IsChaseActive() && !bInHideVolume` | — | `Collapsed`, not just transparent |
| **Value printed** | **never** | — | §5.4: «шкала», not a readout |

**The 2 Hz pulse is the entire "you are spending, not recovering" signal** and it is the one non-obvious thing here. It is what makes the bar mean the same thing whichever drain emptied it. `[PROPOSED]`, and it must be a `UWidgetAnimation` on the widget, not a tick — a tick-driven sine on a 320×8 bar is free CPU for a 1979 USSR horror game with an 8 GB card.

⚠ **Dependency the UI lane does not own:** `bInHideVolume` **does not exist as a variable.** `GAMEPLAY_LOOP.md` §5.3 specifies it as a `HideVolume` box per bush/locker/table and defines the breath-hold drain condition from it. There is no `HideVolume` actor and no `bInHideVolume` anywhere in `Source/`. **The hide-volume trigger is a gameplay-lane deliverable and this bar cannot be finished before it exists.** Spec'd here so the widget is ready the moment it lands; see §8.

### 3.4 `WBP_FlashlightBattery` — bottom-left

**Purpose:** the battery. `GDD.md:41`: «фонарь мигает при разряде (батарейки собираются по уровню) — экономь», and `GDD.md:137` lists «батарея фонаря» as required UI.
**⛔ BLOCKED — no data source exists.** `GAMEPLAY_LOOP.md` §9.1 row 3 and §7.2 both record it: there is no battery variable, no drain rate, and no pickup anywhere in `Source/`. `AGNCharacter` has `bFlashlightOn` and `GetFlashlightRange()` but **no battery accessor** — I checked `GNCharacter.h` in full.
**So: what I can specify, and what I refuse to fake.**

**Layout (final, so the widget is drop-in when the variable lands):** anchor **bottom-left**, alignment (0, 0), offsets left **48 px**, bottom **48 px**. `SizeBox` **140 × 20**. A horizontal row: a `[DRAFT]`-label-free row of **5 discrete cells** (`Border`, 24×14, 4 px gaps) — a bar graph would imply smooth measurement the fiction does not have. Cells fill #C89A3C when charged, #2A2620 when spent. Plus a 4 px tall `Border` "flicker" strip beneath that the C++ strobes when the battery is under 20 %.

**States (all keyed to a `GetFlashlightBatteryNormalized()` that does not exist yet):**
- **hidden** — `100 %` and light off
- **normal** — ≥20 %, N of 5 cells lit
- **low** — <20 %, amber, and the flicker strip strobes at **~7 Hz** (a failing incandescent bulb, not an LED)
- **critical** — <5 %, last cell #A32B1E, flicker at ~12 Hz
- **flicker (light on, <20 %)** — per `GDD.md:41` the *beam* flickers; the UI flicker is the readable echo of it, and must share the same rate so the player learns one signal, not two

**Honest statement:** I am not writing a fake `GetBattery()` into `GNCharacter` — that is the C++ lane's file and inventing a value would be a dead path. This widget is **specified, not buildable**, and its verification is listed in §8 as blocked on the variable.

---

## 4. `WBP_ListenVignette` — the loop's first verb

`GDD.md:37` names the loop **СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ/ЗАММИ → ОБОРОНЯЙСЯ**. Listening is verb #1 and it is currently **literally nothing on screen**. This is the single most important widget in the document, so it gets a real design and not the word "vignette".

**GDD source, verbatim (`GDD.md:39`):**
> **Слушай (зажатый Ctrl / ear-режим):** Игнат замирает, мир «сужается»: экран затемняется по краям, шаги Деда становятся громче/направленнее (7.1.4 даёт точную локализацию). Это аналог «прислушивания к дыханию» FNAF4.

Four mandated elements, all four implemented below: **мир сужается** (FOV), **экран затемняется по краям** (the vignette), **шаги громче** (audio gain), **направленнее** (spatialisation + the narrowing makes direction readable).

**Data source (both exist, both verified):**
- `AGNCharacter::IsListening()` → `bool`, `BlueprintPure` (`GNCharacter.h:60-61`)
- `OnListeningChanged(bool bActive)` — `BlueprintImplementableEvent` (`GNCharacter.h:117-118`)

⚠ **Neither is consumed by anything today.** `bListening` is a fully-wired bool with a complete hook set and **zero consumers** — the state is computed, propagated to a delegate, and dropped on the floor.

**Layout:** full-screen stretch, Z 0, hit-test invisible. Composition, back to front:
1. `Image` **edge darkening** — a radial-gradient brush, `Draw As: Image`, tint `#000000`, opacity driven 0→0.82. Brush resource: a **256×256 radial-gradient texture**, `Tiling: No Tile`, `Image Size` 1920×1080 so it stretches. **This is the «затемняется по краям» element and it is the whole visual identity of the verb.**
2. `Image` **letterbox mask** — two `Border`s, top and bottom, 12 % of height each, `#000000` at 0.55, sliding in from the edges. Physically narrows the eye's aperture, which is what makes the *centre* of the frame feel like an ear.
3. `Image` **pulse ring** — a single soft-edged ring, centred, `Render Transform` scale 0.86→1.0, opacity 0.10→0.0, driven by a sine at **0.55 Hz**. **This is the player's own pulse made visible.** At 0.55 Hz it reads as a heartbeat rather than as an animation.

**Why a ring and not a screen-wide pulse:** a full-screen pulsing overlay is a video-game "focus" idiom. A ring at the centre, expanding, is an *eye*. This is the cheapest possible way to make a 2D element say "body" instead of "interface".

### 4.1 The four required effects, precisely

| # | Effect | Value | Mechanism | Verified / owned by |
|---|---|---|---|---|
| 1 | **FOV narrows** | **90° → 74°** over **0.18 s** in, **0.30 s** out | `UCameraComponent::FieldOfView` on `AGNCharacter::FirstPersonCamera` (`GNCharacter.h:25-26`, the component exists) | camera FOV is engine-native; **the interpolation is a UI-lane animation, the FOV property is the character's** |
| 2 | **Desaturation + crush** | saturation → **0.15**, contrast → **1.35**, applied over 0.18 s | `APlayerCameraManager` post-process, or a `UPostProcessComponent` — **`[VERIFY]` which of the two is available in 5.8; see §8** | UI lane |
| 3 | **Audio ducking** | non-threat bed → **−9 dB**, `SourceBuss`/submix, 0.15 s | `bSpatializeAllSources` / a `SoundSubmix` with a duck volume | **audio lane** — this is MetaSounds work (`Research/audio_execution_plan.md`) |
| 4 | **Heartbeat** | 62 BPM rising to **104 BPM** over 6 s of holding | MetaSound cue, rate driven by a `FloatParameter` the widget writes | **audio lane** |

**On #2, the honest part:** `GNCharacter` has **no** `PostProcessComponent` and **no** camera-modifying function beyond `FirstPersonCamera` being a `UCameraComponent`. So the desaturation needs either a new component on the character (**C++ lane**) or a `UCameraComponent` post-process settings block. `UCameraComponent::PostProcessSettings` + `PostProcessBlendWeight` is the engine-native route and needs no new component — **but it will overwrite whatever the level's PostProcessVolume is doing to that camera.** ⚠ That is a real conflict, not a theoretical one: the sodium-lamp night grade is a `PostProcessVolume` (`hdr_execution_plan.md` §4), and fighting it from the camera is the wrong layer. **Recommendation `[PROPOSED]`: drive saturation/contrast from the level's own `PostProcessVolume` via a `PostProcessVolume` blend weight animated by the widget, not from the camera.** Flagged for the level lane.

**On #3 and #4 — a hard honesty gate.** `GDD.md:39` promises «7.1.4 даёт точную локализацию». The config is *set up* for it: `DefaultEngine.ini:323` `MaxChannels=96`, `:339` `AudioMixerMaxChannels=96`, `:28/:30` `SpatializationPlugin=Resonance Audio` / `ReverbPlugin=Resonance Audio`, and `Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio.uplugin` has `EnabledByDefault = true`. **But `AGENTS.md` §4 item 17 records the shipped state as binary Resonance with 7.1.4 as a *target*, not a fact, and the runtime audio graph cannot be inspected without the editor.** So: **the directional half of listening is UNVERIFIED.** Effects #1 and #2 (visual narrowing) work regardless and carry the verb even if audio direction is late. That is the right order to build in — the visual is not blocked on the audio lane.

### 4.2 The trade-off — why it is worth it

Listening is currently a **pure downside**: `GNCharacter.h:105-107` — «Hold-to-listen: stand still, ears open, **flashlight forced off**». It kills your light and your movement and pays you nothing. A verb with no payout is not a verb, it is a tax. The design has to make it a **trade**, and it does it by taking two things away and giving one thing back:

| | Cost while listening | What you get |
|---|---|---|
| Light | **flashlight forced OFF** (`GNCharacter.h:105-107`) — you are blind in a park where he is 40 m away and blind in one ear | the single most valuable sensory channel: **directional audio**, which is the *only* way to locate him (`GDD.md:39`) |
| Movement | you are **stopped** — and stopping is the resource: `GDD.md:40` «каждый шаг создаёт noise event», 40 m walk / 120 m sprint | you become **unlocatable**. Your noise drops to zero. `Wander` still cannot converge on a stationary target (`GAMEPLAY_LOOP.md` §2.4) — standing still is *safe but not winning* |
| Vision | FOV 90→74, edges black, −9 dB on the bed | the world **narrows**, so what little you can see is all detail and no periphery — you read the scene instead of scanning it |

**The design argument, stated once:** the loop is СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ. Listening is the *evaluate* step, and evaluate must be possible **before** you have committed to a direction — otherwise you are guessing and then walking. Paying light + movement for information is the correct price, because *movement is the thing that gets you killed* and information is the thing that lets you choose where to spend it. Making listening cheap (e.g. free to hold) would delete the ОЦЕНИ step, because the player would simply hold it forever and the game would stop being about commitment.

**One rule that keeps it honest:** the vignette must **never** show *where* he is. Not a direction arrow, not a proximity tint, not a compass tick, not a subtle edge-glow on the side he is on. §1 rule 1 is not a style note — the moment pixels start pointing at him, the audio stops being necessary and the game becomes a radar. The vignette communicates *"your body changed"*, never *"he is there"*.

**State machine:**

| State | Enter | Exit |
|---|---|---|
| `Idle` | — | `OnListeningChanged(true)` |
| `Engaging` | 0.18 s: FOV 90→74, vignette 0→0.82, duck 0→−9 dB | auto |
| `Holding` | heartbeat ramps 62→104 BPM over 6 s and then **holds at 104** | `OnListeningChanged(false)` |
| `Releasing` | 0.30 s: all four effects back to 0 | auto → `Idle` |

⚠ **`Release` is slower than `Engage` on purpose** (0.30 vs 0.18). Coming out of listening is the moment the player is most vulnerable — the vignette snapping off instantly would feel like a camera cut. A slow fade-out sells "coming back into the world".

---

## 5. The rest of the HUD

### 5.1 `WBP_CrouchIndicator` — bottom-centre, above the bar

**Purpose:** crouch state. **Source: `IsCrouched()` — `ACharacter` built-in, exists, no project code needed.** (`GAMEPLAY_LOOP.md` §9.1 row 6.)
**Layout:** anchor bottom-centre, alignment (0.5, 0), bottom offset **152 px** (above the 120 px bar). `SizeBox` 40×20. A single `TextBlock`, **Roboto Condensed Bold 18**, uppercase, letter-spacing +6, colour #8A8578 at 70 % opacity. **No icon** — an icon needs an imported asset and `Content/` has no art; a glyph would be a placeholder.
**States:** visible while crouched, `Collapsed` otherwise. **Lowest priority in the whole HUD** — `GAMEPLAY_LOOP.md` §9.1 notes the camera can carry it instead (a lowered FOV already reads as crouching). **Build this last, and consider never building it.**

### 5.2 `WBP_ObjectiveLine` — top-centre, under the clock

**Purpose:** where to go. `GDD.md:27`'s objective is a *crossing* — «пересечь ночной парк от остановки до дома» — through hand-built geography, with an elder who is effectively blind beyond 40 m. `GAMEPLAY_LOOP.md` §9.1 row 7: **"Recommended anyway"**, and it agrees: unfair without one.
**⛔ `NOT IN GDD` and `[PROPOSED]`.** There is no objective variable, no level-name string, and no waypoint anywhere. The only honest, shippable version that invents no new gameplay state:
**a `FText` set per level by the level Blueprint, rendered as a single fading line.** No marker, no distance, no arrow, no waypoint icon. It reads *"Дойти до подъезда"* once, fades out over 4 s, and does not come back unless the level re-triggers it.
**Layout:** anchor top-centre, alignment (0.5, 0), top offset **96 px** (below the 48 px clock). Roboto **24**, italic, colour #B0AA9C, 1 px shadow, auto-wrap at 900 px, max 2 lines, opacity animated 0→1→0 over 4 s.
**States:** `Collapsed` normally. `FadeIn` 0.6 s → `Hold` 2.8 s → `FadeOut` 0.6 s. **Never a persistent objective tracker** — a permanent objective line is a quest marker, and this game is about not knowing.
**This needs a level-lane string and nothing else. It is the cheapest fairness win in the document.**

### 5.3 `WBP_Subtitle` — bottom-centre · **C++ DELIVERED**

**C++ class:** `Source/GrandpaNight/GNSubtitleWidget.h` + `.cpp`. Both written, compile-ready, not yet compiled (no UBT run — not mine to run).
**Binds to:** `UGNVoiceSubsystem::GetActiveSubtitle()` (pull) and `GetSubtitleFade()` (0.25 s in / 0.5 s out).
**Critical properties of the delivered class, and each one is a deliberate decision:**

| Decision | Why |
|---|---|
| **Pulls in `NativeTick`, never a delegate** | `GetActiveSubtitle()` has no change delegate. The only push is `OnLineFinished`, which fires when the line is *already over*. Polling is the only correct option. |
| **Visibility keyed off `GetActiveSubtitle().IsEmpty()`, NOT `IsPlaying()`** | `IsPlaying()` is literally `ActiveAudio != nullptr` (`GNVoiceSubsystem.h:107`), and the component is only created when the PC has a pawn (`.cpp:302-313`). During a cutscene the line is playing and timed but `IsPlaying()` is false. Keying off it would drop subtitles in exactly the frames `CUTSCENE_SPECS.md` §5.2 cares about. |
| **Never caches or divides a duration** | RU/EN are timed by the subsystem against `ActiveLang`. Measured divergence: mean **798 ms**, max **2857 ms** (`grandpa_04`: 5.930 s RU vs 3.073 s EN). A local timer desyncs by up to 2.9 s. |
| **Text-diffed, so a live language switch lands same-frame** | `SetLanguage` restarts the line in the new language (`.cpp:163-170`); RU and EN rows differ, so the compare misses and the swap is immediate. |
| **Never `Collapsed`; opacity only** | The tick gate is `SObjectWidget`'s can-tick flag and I cannot test collapsed-ticking without the editor. A wrong answer kills every subtitle. The WBP has a `TextBlock` and no background brush, so opacity 0 *is* "nothing on screen" — the actual requirement. |
| **Never touches `EGNProximity`** | §1 rule 1. No include of `GNGameTypes.h` in the file at all. |
| **`meta=(BindWidget)`, non-optional** | A WBP that forgets the TextBlock fails to **compile** rather than silently showing nothing — which is the exact failure this class exists to end. |
| **Class is `Abstract`** | The visuals must live in `WBP_Subtitle`; the bare C++ class is not instantiable. |
| **No speaker name plate** | `FGNVoiceLine::Speaker` exists (`GNVoiceSubsystem.h:43`) but **the subsystem exposes no getter for it**. I will not invent a subsystem method — that file is not mine. **Blocked on the C++ lane: add `FName GetActiveSpeaker() const`.** |

**Manifest-failure degradation, for free:** `LoadVoiceManifest()` returning false leaves `ActiveIndex == INDEX_NONE`, so `GetActiveSubtitle()` returns empty and the widget stays hidden with no extra branch. Verified by reading `.cpp:173-233`.
**Widget tree:** `CanvasPanel` → `SizeBox` (1280 wide, `MaxDesiredHeight` 80) → `TextBlock` named exactly **`SubtitleText`**. Fonts/margins per §2's legibility table.
**Verification:** see §8 row S1.

### 5.4 `WBP_DeathCard` — full-screen

**Purpose:** death. **`GDD.md:45`, verbatim — and it constrains the design hard:**
> **Смерть:** джампскейр — лицо Деда с antag.png враскачку, белый шум, красный экран, «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — нет. Просто тишина и «дождь продолжается» на чёрном.

**So: no stats card, no "YOU DIED", no score, no retry button, no run summary.** The GDD explicitly rejects a dramatic death card. This is a **black screen with one line and nothing else.**
**Source:** `OnDeath()` — `BlueprintImplementableEvent` (`GNCharacter.h:123-124`); `IsDead()` — `BlueprintPure` (`:63-64`).
**Layout:** full-screen `Border`, `#000000`, opacity 1.0. Centred `TextBlock`, Roboto Light **34**, colour #6E6A60, letter-spacing +2: **«дождь продолжается»** (GDD-approved, the only string on the screen). EN: *"the rain goes on"* `[DRAFT — the GDD gives no EN string]`.
**States:** `Collapsed` → (death) → fade in black over **1.2 s** while the mix goes to silence, text fades in at **+2.0 s** → holds **6 s** → prompt «Нажми Enter» `[DRAFT]` at 70 % opacity.
**Why 1.2 s and not 0:** the jump scare is `antag.png` full-screen with white noise and a red flash; cutting to black instantly throws away the transition and feels like a crash. A slow black is the exhale after the scare.
**Returns to `WBP_MainMenu`, not in-level.** The GDD's death is terminal for the night.
⚠ `GAMEPLAY_LOOP.md` §8.1 finds the death path **forked and the AI taking the broken branch**; the death card is therefore spec'd but its trigger is contested. **Verify the death path before building the card's caller.**

### 5.5 `WBP_PauseMenu` — full-screen, Z 200

**Purpose:** pause + hub for settings, controls, quit.
**⚠ Caller:** pausing needs `SetGamePaused(true)` (Blueprint node `Set Pause`), which requires the GameMode to allow pausing. `AGrandpaNightGameMode` sets **no** `bPauseAllowed` and has **no** pause hooks — it is the C++ lane's file. **Blueprint fallback that needs nothing:** `WBP_PauseMenu` is shown by the PlayerController's `Input` → `Paused` event, and while it is up the widget calls `Set Input Mode Game and UI` + `Set Pause`. **If the GameMode blocks pausing, the menu must still open** — so the *visual* pause (blur + dim + panel) is driven by the widget and the *logical* pause is attempted and may fail. **Verify `bPauseAllowed` in PIE before relying on the logical half.** This is a real, unverified dependency, not a formality.
**Layout:** full-screen `Border` #000000 at 0.72. `Overlay`: a `GaussianBlur` post-process is `[VERIFY]`-dependent, so instead a **layered scrim** — a 1 px #3A3630 border inset 40 px around the viewport, plus the 0.72 dim. Reads as a lens aperture closing. Centred `VerticalBox`, 420 wide, Roboto Condensed 28 headers / 22 rows, 12 px row spacing.
**Rows `[DRAFT all]` — *no GDD or LO-approved menu copy exists*:**
| Row | RU | EN |
|---|---|---|
| 1 | Продолжить | Continue |
| 2 | Настройки | Settings |
| 3 | Управление | Controls |
| 4 | В главное меню | Main menu |
| 5 | Выход | Quit |
**States:** `Collapsed` / visible. Rows are `Button` + `TextBlock`, hover = #C8C2B4 fill at 0.12, focus = a 2 px #C89A3C left bar. **Gamepad and keyboard both first-class** (the game is a console-shaped horror game; see §7).
⚠ **Quit on a platform build must not be a bare `FPlatformMisc::RequestExit`.** **[VERIFY]:** in a packaged build that can leave a shipping game in a broken state. Ship `RequestExitWithStatus` guarded by `#if !UE_BUILD_SHIPPING`, or omit the row. **Audio lane / packaging owns this call.**

### 5.6 `WBP_MainMenu` — full-screen, Z 400

**Purpose:** boot screen. **There is no menu map and no front-end level** — `Content/` holds only `L_ParkNight` (×2, one a stray duplicate) and `L_FactoryNight`. So the main menu is **a widget added to an empty default map, or layered over the first level's BeginPlay.**
**Layout — the 1979 register, stated as a spec:** a full-screen `Image` of a **rain-streaked window at night** (⛔ **no such texture exists in `Content/`** — it must be sourced or generated; ambientCG CC0 per `Research/megascans_asset_list.md` §11 is the licence-clean route). Title centred, Roboto Condensed Light **64**, uppercase, letter-spacing **+18**, colour #D8D4CC. Below it, a 1 px #4A4640 rule, 120 px wide, centred.
**Rows `[DRAFT]`:** Новая ночь / Продолжить / Настройки / Управление / Выход. **`Продолжить` is `Collapsed` until a `GameUserSettings.ini` save exists** — there is no save-slot system in the project, so "continue" would be a lie.
**⚠ `GAMEPLAY_LOOP.md` §2.1 is the authority on the title:** the game is called **«Ночь с Дедом»** (the `.uproject` is `NightWithGrandpa`, and `Research/` documents render the RU title as «Ночь с Дедом»). **Confirm the exact title string with LO before it is burned into a texture** — a title card is the least cheap place to be wrong.
**States:** `Collapsed` / visible. Menu open ⇒ `Set Input Mode UI Only` + pause.

---

## 6. `WBP_SettingsMenu` — the settings menu

**Why it matters more than usual:** `UGNGameUserSettings` is no longer dead code. `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` is in the ini, so the class went from unreachable to **live**, and the engine calls `ApplyNonResolutionSettings()` on every apply (`.cpp:540-553`) — which means the cvars are already being written with **no menu in existence**. A live settings class with no UI is worse than a dead one, because the player cannot see or correct what it is doing to their GPU.

**Structure:** full-screen `Border` #0C0B0A at 0.90 · `VerticalBox` 720 wide · header row (title + tab strip) + `WidgetSwitcher` content + footer (**Apply / Restore Defaults / Back**).
**Tabs `[VERIFY]` — this needs an in-editor check I could not run:** a `HorizontalBox` of 4 `Button`s, a `WidgetSwitcher` with 4 children, and `Switcher->SetActiveWidgetIndex(n)`. The `WidgetSwitcher` header exists (`Components/WidgetSwitcher.h`) and the engine's own tab pattern uses exactly this; I simply could not confirm the *Designer* control names in 5.8's UMG editor, and the `umg` skill explicitly warns that control names are version-specific. **Confirm the palette entries before building the tab strip.**

### 6.1 Graphics tab — every `UGNGameUserSettings` field, as it now exists

All rows are `Config` properties. Default = the value in the header.

| # | Field | Enum | **Default** | Get / Set | Control | Notes |
|---|---|---|---|---|---|---|
| 1 | `QualityTier` | `EGN_QualityTier` | **`Reference`** | `GetQualityTier` / `SetQualityTier` | `ComboBoxString` | One-click hardware preset. Maps to `SetOverallScalabilityLevel`: Low→0, Medium→1, **Reference→2**, High→3, Ultra→3. Offer in the enum's own order. |
| 2 | `GIMode` | `EGN_GIMode` | **`LumenHW`** | `GetGIMode` / `SetGIMode` | `ComboBoxString` | LumenSW / LumenHW / PathTracing |
| 3 | `ReflectionsMode` | `EGN_Reflections` | **`RayTraced`** | `GetReflectionsMode` / `SetReflectionsMode` | `ComboBoxString` | ScreenSpace / Lumen / RayTraced |
| 4 | `ShadowsMode` | `EGN_Shadows` | **`VSM`** | `GetShadowsMode` / `SetShadowsMode` | `ComboBoxString` | CSM / VSM / RayTraced. **Force the row to CSM and disable VSM when `GetQualityTier() == Low`** — `.cpp:375-380` already coerces it, so a menu that shows VSM while running CSM is lying. |
| 5 | `AAMode` | `EGN_AAMode` | **`TSR`** | `GetAAMode` / `SetAAMode` | `ComboBoxString` | 12 rows: Off, TAA, TSR, DLSS Quality, DLSS Balanced, DLSS Performance, DLSS Ultra Performance, DLSS Ultra Quality, DLSS (DLAA), FSR Quality, FSR Balanced, FSR Performance. **Do not renumber the enum** — `.h:66-67` states the ordinals are already persisted as `uint8` on player disks. |
| 6 | `bRayReconstruction` | — | **`true`** | `IsRayReconstructionEnabled` / `SetRayReconstruction` | `CheckBox` | **Greyed out unless `IsRayReconstructionAvailable()`** — and that returns false here (bug 3). |
| 7 | HDR group | — | see §6.6 | §6.6 | §6.6 | `bUseHDRDisplayOutput`, `HDRDisplayOutputNits`, `HDRPaperWhiteNits`, `bIsHDRUILuminanceSeparate`, `HDRUILuminanceNits` |
| 8 | `bAutoApplyHDROutput` | — | `true` | **no accessor** | — | ⛔ `UPROPERTY(Config)`, `protected`, no getter/setter (`GNGameUserSettings.h:305-306`). **The menu cannot show it.** C++ lane: add a getter or accept it as a silent default. |

**Parent `UGameUserSettings` rows (verified present in `GameUserSettings.h`):**

| Field | Line | Control |
|---|---|---|
| `ResolutionSizeX` / `ResolutionSizeY` | 465 / 469 | `ComboBoxString` of the display modes, or leave to a separate resolution widget |
| `FullscreenMode` | 500 | `ComboBoxString` (Fullscreen / Windowed Fullscreen / Windowed) |
| `bUseVSync` | 453 | `CheckBox` |
| `FrameRateLimit` | 538 | `Slider` 0–240, 0 = uncapped |

⛔ **`OverallVolume` and `SubtitleScale` do NOT exist on `UGameUserSettings` in 5.8** — I grepped the installed header and both are absent. So **there is no audio settings surface and no subtitle-scale setting in this project at all.** Volume belongs on `USoundClass`/a `SoundSubmix` and subtitle scale needs new `Config` fields on `UGNGameUserSettings`. **Both are gaps, not oversights, and the Audio tab is blocked until the audio lane / C++ lane adds them.** The menu must not ship a volume slider wired to nothing.

### 6.2 ⚠ BUG 1 — `r.Lumen.HardwareRayTracing` is self-locked at console priority

**This is the bug named in the brief, and the suggested fix is *insufficient*. Both halves matter.**

**Root cause, verified at both ends.** `GNGameUserSettings.cpp` writes this cvar through `GEngine->Exec` at lines **318, 327, 339 and 469**. `GEngine->Exec` reaches `IConsoleManager::ProcessUserConsoleInput`, which does `CVar->Set(*Param2, ECVF_SetByConsole)` — `Core/Private/HAL/ConsoleManager.cpp:3228` (and `:3007`). From the override ladder in `IConsoleManager.h:152-187`:

```
weakest → strongest
Scalability 0x02 < GameSetting 0x03 < ProjectSetting 0x04 < SystemSettingsIni 0x05
            < PluginLow 0x06 < DeviceProfile 0x07 < PluginHigh 0x08 < GameOverride 0x09
            < ConsoleVariablesIni 0x0A < Hotfix 0x0B < Preview 0x0C < Commandline 0x0D
            < Code 0x0E < Temp 0x0F < Console 0x10
```

`ECVF_SetByConsole` is **the strongest value in the entire enum.** So the settings code, on its very first apply, pins `r.Lumen.HardwareRayTracing` at a priority nothing can ever override — **including the settings menu on every later apply.** It is a self-lock, and it is why the toggle "does nothing" from the player's side.

**⚠ The correction.** The brief (and `DefaultDeviceProfiles.ini:158-159`) both say to use `ECVF_SetByGameSetting` and assert that value is *"STRONGER than ECVF_SetBySystemSettingsIni"*. **That assertion is inverted.** `ECVF_SetByGameSetting = 0x03000000` (`IConsoleManager.h:161`) is **weaker** than `ECVF_SetBySystemSettingsIni = 0x05000000` (`:165`). And `Config/DefaultEngine.ini:271` sets `r.Lumen.HardwareRayTracing=1` under `[SystemSettings]`. **So a menu write at `GameSetting` priority would lose to the shipped ini and the toggle would stay just as dead.** The comment at `DefaultDeviceProfiles.ini:157-159` is the kind of trusted-but-wrong note that costs a lane an afternoon.

✅ **Independently corroborated.** `FOR_RESEARCHER.md` **F2** publishes the same ladder from the same header lines, and **REFUTED-2** names this exact inversion as a project-wide error ("the middle is inverted"). **So there are two documents in this project carrying the wrong precedence** — the brief I was handed, and `DefaultDeviceProfiles.ini` — and both will send the next lane down the same dead end. `FOR_RESEARCHER.md` **F16** corroborates the ordering a second time from `WindowsPlatformMisc.cpp` (`ECVF_SetByHotfix` > `ECVF_SetByDeviceProfile`), stated in Epic's own prose.

**The fix is two changes in two different lanes:**

- **(a) C++ lane — `GNGameUserSettings.cpp`:** stop routing feature cvars through `GEngine->Exec`. Write them as
  `IConsoleVariable::Set(v, ECVF_SetByGameSetting)`.
  This is the engine's own convention for a user preference — `UGameUserSettings` does exactly this for VSync (`GameUserSettings.cpp:529`), frame-rate mode (`:439`) and HDR enable (`:810`). It also has the correct *semantics*: a menu value that yields to the ini, so removing a shipped ini line reveals the player's choice again on relaunch.
- **(b) Config lane — `DefaultEngine.ini:271`:** **delete `r.Lumen.HardwareRayTracing=1` from `[SystemSettings]`.** A shipped ini must not set a cvar the menu owns. `ApplyQualityTier()` already sets the correct value per tier (`.cpp:461-519`), so nothing is lost.
- **(c) Optional hardening, C++ lane:** the menu can also call `SetWithCurrentPriority` or tag its writes and `UnsetAllConsoleVariablesWithTag` on restore-defaults, so a "reset" genuinely returns to the ini's value instead of to the last menu value.

**Why this is not cosmetic:** with the toggle dead, `LumenSW` on the menu does *not* turn hardware ray tracing off. The player pays for HW RT in a game where they asked for software tracing, on a card where that is the difference between 60 fps and 20.

### 6.3 ⚠ BUG 2 — `AAMode` default: the stale warning, and what is actually true now

**The stale part, retired.** `GAMEPLAY_LOOP.md` §9.1 row 10 and `GDD.md:98` both say *"change the default to `TSR` before any menu ships."* **That is already done** — `GNGameUserSettings.h:293` is `EGN_AAMode AAMode = EGN_AAMode::TSR;` and `SetToDefaults()` re-asserts it (`.cpp:562`). **This menu-lane task is closed. Do not act on the old instruction.**

**The true part, and it is the opposite of the old claim: DLSS is now genuinely installed.**

| Old belief | Disk reality |
|---|---|
| "DLSS plugin not installed, login-gated, all DLSS rows must be permanently dead" (`AGENTS.md` §2.6; `GNGameUserSettings.h:11-13,150-154`) | `E:\GNight\Plugins\DLSS\` exists with `DLSS.uplugin`, `Binaries\Win64\UnrealEditor-DLSS.dll` (+7 more), full source; `"Name": "DLSS", "Enabled": true` in the `.uproject`; `DefaultEngine.ini:253-256` records the install as `2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip` |
| "AAMode defaults to DLSSQuality and silently gives TSR" (`GDD.md:98`) | default is `TSR` **and** `DefaultEngine.ini:269` ships `r.AntiAliasingMethod=4` (TSR) with `r.NGX.DLSS.Enable=1` at `:278` |

**Consequence for the menu:** DLSS rows must be **live and enabled**, not greyed out. The menu greys a row on `IsDLSSAvailable()` — which, per bug 3, returns **false**. So the menu as written today would hide working features.

### 6.4 ⚠ BUG 3 (not in the brief, and it is the one that matters) — `IsDLSSAvailable()` probes cvars that do not exist

**The probe looks for the wrong names.** `GNGameUserSettings.cpp:115`:
```cpp
static const TCHAR* const G_DLSSQualityCVarNames[] = { TEXT("r.NGX.DLSSAA.Mode"), TEXT("r.NGX.DLSS.Quality") };
```
I scanned the **installed plugin source** (`E:\GNight\Plugins\DLSS\Source`) for every `r.NGX.*` token. The registered set contains **`r.NGX.DLSS.Enable`**, `r.NGX.DLSS.Preset`, `r.NGX.DLSS.DenoiserMode`, `r.NGX.DLSS.BuiltInDenoiserOverride`, `r.NGX.DLSS.AutoExposure`, `r.NGX.Enable`, and 25 more — and it contains **neither `r.NGX.DLSSAA.Mode` nor `r.NGX.DLSS.Quality`**. `Config/DefaultEngine.ini:263-266` already says this in prose: *«CORRECTION: `r.NGX.DLSSAA.Mode` is NOT registered by this plugin. The real Super Resolution preset cvar is `r.NGX.DLSS.Preset`…»* (registered at `DLSSUpscaler.cpp:48`, enable at `:41`).

**Therefore `FindGNConsoleVariable` returns `nullptr` for both candidates, the `&&` in `IsDLSSAvailable()` fails, and every DLSS row goes grey on a machine where DLSS is running.** `TryApplyDLSSUpscaler` is dead code for the same reason, and it also writes `r.NGX.DLSSAA.DLAAEnable` (`:242`), which does not exist either.

**Second half: the mode values are wrong for this generation.** `TryApplyDLSSUpscaler` writes the old signed convention (`2` UltraQuality, `1` Quality, `0` Balanced, `-1` Performance, `-2` UltraPerformance; `.cpp:231-236`). The installed `EDLSSPreset` is an **unsigned** enum with `Default=0, A=1 … O=15, MAX=16` (`Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h`) — **there are no negative values**, and `GetDLSSPresetFromCVarValue` (`DLSSUpscaler.cpp:248-255`) logs *«Invalid r.NGX.DLSS.DLSSPreset value»* and falls back to `Default` for anything out of range. So `-1` and `-2` are invalid inputs.

**The correct mapping, read out of the installed enum** (the enum's own tooltips name the modes):

| Menu label | `r.NGX.DLSS.Preset` | Enum tooltip (verbatim) |
|---|---|---|
| DLSS Ultra Quality | **11** (`K`) or 10 (`J`) | K: *"Default preset for DLAA/Balanced/Quality modes"* |
| DLSS Quality | **11** (`K`) | as above |
| DLSS Balanced | **11** (`K`) | as above |
| DLSS Performance | **13** (`M`) | *"Default preset for Performance mode"* |
| DLSS Ultra Performance | **12** (`L`) | *"Default preset for UltraPerformance mode"* |
| DLSS (DLAA) | **11** (`K`) | DLAA is a **preset in this generation, not a flag** |

✅ **Independently corroborated, from a different evidence tier.** `FOR_RESEARCHER.md` **F14** quotes NVIDIA's own Streamline guide (`ProgrammingGuideDLSS.md`, v2.14.1) with a worked example: `dlaaPreset = ePresetK`, `qualityPreset = ePresetK`, `balancedPreset = ePresetK`, `performancePreset = ePresetM`, `ultraPerformancePreset = ePresetL` — **identical to the table above**, derived from the installed enum rather than from a vendor doc. F14 also establishes the **usable band is J–O** (A–D removed, E/F legacy-deprecated, G–I/N/O reserved), which settles Ultra Quality inside J–O, and confirms v2.14.1 is the same generation as the installed DLSS 4.5 plugin. **Do not use D, E or F** — they are deprecated or legacy in this generation.

⚠ **This is a C++ lane change** — `GNGameUserSettings.cpp` is not my file. The menu's job is to expose the six *intents* and let the C++ own the integers. `UE_ARRAY_COUNT`-style probing stays: keep the runtime probe, just point it at `r.NGX.DLSS.Preset`.

### 6.5 ⚠ One more dead-config note: `r.AntiAliasingMethod` has **no DLSS value**

`DefaultEngine.ini:277` says *"Switch to 6 (DLSS) only after 'Set CVar' is seen."* **6 is not a valid value.** The installed `EAntiAliasingMethod` (`Engine/Public/SceneUtils.h`) is `AAM_None 0, AAM_FXAA 1, AAM_TemporalAA 2, AAM_MSAA 3, AAM_TSR 4, AAM_SMAA 5`. **DLSS is not a member of this enum in 5.8** — it is an overlay that replaces temporal AA, driven by `r.NGX.DLSS.Enable` + `r.NGX.DLSS.Preset` while `r.AntiAliasingMethod` stays **4**. `ApplyGraphicsSettings` already does the right thing (`.cpp:307` forces `r.AntiAliasingMethod 0` on the plugin path and the plugin owns the sample). **Nobody should ever write 6. That ini comment should be corrected by the Config lane.**

### 6.6 HDR tab and the calibration screen — `WBP_HDRCalibration`

Per `hdr_execution_plan.md` §3 (Stage D) and §4, with the honesty constraint from §2.6 of `AGENTS.md` and `.cpp:571-585` **made explicit**:

> **This machine has no HDR-capable display.** Both panels report no HDR at EDID level, so `SupportsHDRDisplayOutput()` is expected to return **false**, the SDR path is what actually runs, and the calibration sliders have **no display to calibrate against.** This screen is **code-complete and cannot be calibrated here.** It is not a verified-working feature and must not be described as one.

**Gating — every control is behind one predicate:**
```
IsHDRAvailable()  ==  SupportsHDRDisplayOutput()
```
- **`false`** → the entire HDR group is `Collapsed` and replaced by the SDR tab (§6.7). HDR enable checkbox `Disabled` with tooltip *«Windows HDR выключен, либо монитор его не поддерживает»* `[DRAFT]`.
- **`true`** → the group shows. Row values come from the `UGNGameUserSettings` HDR wrappers, all `BlueprintPure`/`BlueprintCallable`, all verified present (`.h:206-270`).

**Rows:**

| # | Row | Control | Bound to | Bounds | Default |
|---|---|---|---|---|---|
| 1 | HDR output | `CheckBox` | `IsHDROutputEnabled` / `SetHDROutput(bOn, nits)` | — | off |
| 2 | Peak brightness | `Slider` | `GetPeakNits` / `SetPeakNits` | **`GetMinPeakNits()`=300 → `GetMaxPeakNits()`=4000**, step 50, preset stops 400/600/1000/1400/2000 | 1000 |
| 3 | Paper white | `Slider` | `GetPaperWhiteNits` / `SetPaperWhiteNits` | **100 → 400**, step 1 | **203** |
| 4 | Separate UI luminance | `CheckBox` | `IsUILuminanceSeparate` / `SetUILuminance(bSep, nits)` | — | off |
| 5 | UI luminance | `Slider` | `GetUILuminanceNits` | 100 → 400 | 203 |
| 6 | Live readout | `TextBlock` | `GetActiveDisplayNits()` | — | `0` on SDR |

**The clamp bounds are not mine to invent:** `GetMinPeakNits/GetMaxPeakNits/GetMinPaperWhiteNits/GetMaxPaperWhiteNits` are `static` `BlueprintPure` on the class (`.h:263-270`) returning the compile-time constants `MinPeakNits=300`, `MaxPeakNits=4000`, `MinPaperWhiteNits=100`, `MaxPaperWhiteNits=400` (`.h:318-321`). **The sliders must read the bounds from those functions, never from retyped numbers** — if the constants change, the UI follows.

**Layout** — fullscreen black canvas is **mandatory**, per §3: clean near-black is the comparison anchor for a sodium-lamp horror game. `Border` #000000 opacity 1.0, then three panels:
- **Panel 1 — paper white.** A plain white `Image` (white `FSlateBrush`). `SizeBox` 320×240. Instruction copy `[DRAFT]`: *«Подстройте, чтобы белый квадрат казался белой бумагой при вашем свете, а не лампой.»* Keep the default at **203** — raising paper white lifts the whole night and flattens the horror contrast (§3's own recommendation).
- **Panel 2 — peak brightness.** An `Image` using a **custom unlit emissive material** whose emissive is a `ScalarParameter = TargetNits / PaperWhiteNits`. ⚠ **UNCITED, and it is the plan's own open risk (§6 item 3):** whether UMG clamps emissive >1.0 in HDR UI composition is not established from a launcher install. **Fallback if it clamps: a scene-space quad in front of a dedicated calibration camera, or a post-process material** — same nits maths, guaranteed >1.0 path. **Stage F is the closure test** (an `.exr` capture; the peak patch must measure > paper patch > black).
- **Panel 3 — UI luminance.** Toggle + slider. **Recommended ON for this game** `[PROPOSED]`: it is what keeps subtitles readable when the player drags scene paper white down, which is the horror-night case. This is the one place the HDR feature and the subtitle feature intersect, and `SetUILuminance` exists precisely for it (`.h:236-239`).

⚠ **No blinking patches.** The plan requires it (§3, "Comfort note") — brief bright flashes are a photosensitivity trigger. Patches are **static**; only the slider moves. Copy carries a photosensitivity note.

### 6.7 ⏱ The 15-second auto-revert — mandatory

**Why:** a swapchain colorspace change on every slider tick is a black-flash generator, and a player who lands on an unreadable nits value has no way back if the UI is the only way out. So calibration is a **transaction, not a live setting.**

The C++ half already exists and is correct — `BeginHDROutputCalibration()` (`.cpp:649-662`) snapshots peak / paper-white / UI nits / enable / UI-separate, and `RevertHDROutputCalibration()` (`.cpp:664-678`) restores and re-applies. **The UI must use exactly these two and invent no third path.** `IsHDROutputCalibrationOpen()` (`.h:260`) is the state to poll.

**The contract:**

| Event | Action |
|---|---|
| Calibration screen opens | `BeginHDROutputCalibration()` |
| Any slider changes | write through `SetPeakNits` / `SetPaperWhiteNits` / `SetUILuminance`, **then `ApplyHDRSettings()`** — live preview is required, a slider that needs an OK press cannot be calibrated |
| **15 s elapse with no input** | `RevertHDROutputCalibration()` → back to the pause/main menu, with a visible countdown ring `15 → 0` |
| Any input | reset the 15 s timer |
| **Cancel / Back** | `RevertHDROutputCalibration()` |
| **Apply / OK** | leave the session open — values are already persisted by `ApplyHDRSettings()` → `SaveConfig()` (`.cpp:646`) — then close the screen |

**The countdown is a `UWidgetAnimation` with 15 discrete keyframes**, not a tick — a 0→1 float per second is free CPU, and an animation can be scrubbed/paused for free.
⚠ **The 15 s is `[PROPOSED]` and is mine, not the plan's** — `hdr_execution_plan.md` §3 does not specify one. The *requirement* (a revert path must exist) is the plan's, at `.cpp:254-255`; the duration is a UX judgement. **15 s is long enough to try a value and short enough that a player cannot get stranded. LO to confirm.**
⚠ **Reverting must not flash.** `.cpp:254-255` calls out that a swapchain colorspace change can black-flash. So the revert path is: fade the UI to black over 0.3 s → `RevertHDROutputCalibration()` → fade back over 0.3 s. **The flash is hidden inside the fade, which is why the fade is mandatory rather than cosmetic.**

### 6.8 SDR tab — the fallback that actually runs here

Per §4 of the plan. **With no HDR display this is the only path that will ever execute on the dev box, so it is not a fallback — it is the tested one.**
- **Grayscale ramp patch** — a `HorizontalBox` of 11 `Border`s, 40×120 each, value 0.0→1.0 in 0.1 steps, as literal greys. Plus **pure black (0)** and **pure white (1.0)** end stops labelled, because a ramp without end stops cannot show you that its black is actually black.
- **Brightness slider** ⚠ **gamma command availability is `[UNCITED]` in the plan (§4) — the executor types `Gamma` in the PIE console and reports.** If `Gamma` exists, it is the honest control (display gamma, 1.0–3.0). If it does not, substitute `r.DefaultFeature.AutoExposure.Bias` and **change the label** — it is an exposure bias in EV, not a display gamma, and calling it "gamma" would be a lie the player can feel.
- Copy `[DRAFT]`: *«Этот монитор не поддерживает HDR. Игра выводит в SDR через ACES.»*
- **Windows Auto HDR must be OFF for any SDR comparison** or the OS fake-HDRs the game and every comparison is meaningless (plan §4, DOC D6). Not code — a QA instruction, and it belongs in the tab's copy.

### 6.9 ⚠ NEW RISK (found in `FOR_RESEARCHER.md` F2) — the tier rows may advertise settings the engine silently drops

`ApplyQualityTier()` selects an `sg.*` level with `SetOverallScalabilityLevel()` and then writes a handful of non-`sg` cvars itself. **Everything inside the `sg.*` groups lives in `Config/DefaultScalability.ini` — 650 keys, authored 2026-09-25.**

`FOR_RESEARCHER.md` **F2** documents an interlock I had not accounted for, quoting `Core/Private/Misc/ConfigUtilities.cpp:337-346`: if a config entry arrives with `SetBy == ECVF_SetByScalability` and the target cvar carries **neither** `ECVF_Scalability` **nor** `ECVF_ScalabilityGroup`, the value is **dropped**, with `ensureMsgf(false, ...)` and the message `Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)`. F2's `OPEN` item **O10** names auditing those 650 keys against engine cvar flags as *"the highest-value new audit target the project has"*, and notes it is a **static** check, not a runtime one.

**Why it is a UI problem and not only a graphics problem:** row 1 of the Graphics tab (`QualityTier`) makes **promises in the player's face** — `Ultra` is labelled *"ResQual 100"*, and every tier implies a concrete look. `GNGameUserSettings.cpp:523-526` even hand-sets `ScalabilityQuality.ResolutionQuality = 100.0f` for Ultra outside the `sg` path. **If a tier's `sg.*` keys are being dropped, the menu is a lie the player cannot detect** — the dropdown says Ultra, the frame does not change, and there is no error the UI can show.

**So the menu must do two things:**
1. **Route O10 to the ini/scalability lane.** Not this lane's file, and not fixable from UMG. But the menu is the surface that *advertises* the result, so it needs the answer.
2. **Never display a tier's promise as a guarantee.** Label the tiers with what they *request*, and if a verification pass ever shows drops, add a line under the dropdown saying which keys are in effect. `[PROPOSED]` — a settings menu that says "Ultra — requested, 12 of 14 keys applied" is more honest than one that says "Ultra" and delivers Reference.

**The correct runtime check, per `FOR_RESEARCHER.md` REFUTED-1: a boot log cannot answer this.** `Set CVar` is logged only on change, and `deferred - dummy variable created` does not mean a cvar is dead. Query the live value and its priority instead: `SearchCVars <name>` in the editor console, or `IConsoleManager::Get().FindConsoleVariable(Name)->GetFlags() & ECVF_SetByMask` and `->GetString()`. **Grep the log for the `ensureMsgf` text in §6.9's first paragraph instead** — that one *is* emitted unconditionally on a drop, and it is the single highest-signal string to search for in `Saved/Logs/NightWithGrandpa.log`.

---

## 7. Controls tab, keyboard and gamepad

`Config/DefaultInput.ini` has **zero** `+ActionMappings` / `+AxisMappings` and **no `IMC_*` / `IA_*` asset exists in `Content/`** — that is todo #0 and it is the project's own **Priority 0** blocker. `GNCharacter.h:33-54` declares `DefaultMappingContext` plus 6 `UInputAction` pointers (Move, Look, Flashlight, Listen, Crouch, **Sprint**), all null.

**So the Controls tab cannot show real bindings yet.** What it must do meanwhile:
- Show the **intended** bindings as `[DRAFT]` static text, clearly marked as not-yet-bound, so the design is reviewable.
- Source the intent from `GDD.md:39-43`, which names them: **Ctrl** (hold, listen) · **WASD** (move) · **C** (crouch) · **F** (flashlight) · **E** (cover) · **Space** (hold breath) · **Shift** (sprint, chase only).
- ⚠ **Space collides.** `GAMEPLAY_LOOP.md` §6.5 records that Space is both «jump» and «hold breath» and flags the collision. The Controls tab is where that becomes visible, and the resolution is a gameplay decision (remap jump to mouse-wheel, or gate jump out inside hide volumes). **Not a UI decision.**
- ⚠ **Every UI action must be input-action-driven, never hardcoded to keys.** With Enhanced Input unbound, a `Button` that only responds to Enter is a menu the player cannot leave. Use `IsFocusable` + an `IsGamepadKey`-style accept path so **gamepad and keyboard are both first-class** — this is a console-shaped horror game.

---

## 8. Per-widget verification method

**⛔ The trap that has already caught a lane here:** `GAMEPLAY_LOOP.md` §9.3 records that `shots_nopie.json` (138 B, 23:12) is the record of an agent screenshotting **the editor viewport and finding no HUD** — because a UMG HUD **only exists in PIE**. `AGENTS.md` §2.3 records the same class of mistake on a render. **A viewport screenshot is not a HUD verification.**

**Mandatory sequence, every time:**
1. `EditorToolset.EditorAppToolset.StartPIE` with `{"options":{"playMode":"PlayMode_InViewPort","warmupSeconds":2}}`
2. `EditorToolset.EditorAppToolset.CaptureViewport` — **`annotations` is REQUIRED** even though the schema does not mark it required; omitting it returns `Function "CaptureViewport", input param "annotations" needs a default value`. Pass the full zeroed object with `classFilter: null` to suppress overlays.
3. Decode: `[IO.File]::WriteAllBytes($p, [Convert]::FromBase64String($o.image.data))`

| ID | Widget | How to drive it in PIE | What the screenshot must prove |
|---|---|---|---|
| **S1** | `WBP_Subtitle` | `Play Voice Line` on the subsystem, or a Sequencer event track (cutscene lane) | RU and EN frames **differ**; text is centred; the longest RU line (`grandpa_04`, 47 chars, 5.93 s) holds **≥2 lines max** and does not clip; fade-in and fade-out are visible across the 0.25 s / 0.5 s envelope. **Then switch language mid-line and re-shoot: the text must change on the same frame and the fade must restart from 0.** |
| **S2** | `WBP_ListenVignette` | hold the listen input (or call `SetListening(true)`) | edges darken, FOV narrows, the centre ring pulses at 0.55 Hz. **⛔ assert no pixels indicate *direction*.** Shoot listening and not-listening back to back. |
| **S3** | `WBP_NightClock` | let the clock run; force hour 5 | `00:00`…`06:00`, **no digit grouping**, `05:00`+ is amber. **In `L_ParkNight` it must be at 50 % opacity** (§3.2). |
| **S4** | `WBP_StaminaBar` | `SetChaseActive(true)` then sprint; separately enter a hide volume | bar is **`Collapsed`** in the base loop — this is the single most important assertion; two skins; no numerals; the `<0.2 + breath-held` state pulses at 2 Hz |
| **S5** | `WBP_FlashlightBattery` | ⛔ **blocked** — no battery variable exists | ⛔ cannot verify. Listed so it is not mistaken for done. |
| **S6** | `WBP_ObjectiveLine` | play the level's `BeginPlay` | one line, fades in and out over 4 s, never persists |
| **S7** | `WBP_DeathCard` | kill the player | black fades in over 1.2 s, **nothing else on screen**, text at +2.0 s, holds 6 s. **⛔ assert: no score, no retry button, no "YOU DIED"** — `GDD.md:45` explicitly rejects them. |
| **S8** | `WBP_PauseMenu` | open it | 5 rows, scrim dims the game, keyboard **and** gamepad can both leave it |
| **S9** | `WBP_SettingsMenu` | open → Graphics tab | every row reflects the **actual** current value read back from `UGNGameUserSettings`; DLSS rows **enabled**; the RR row greyed |
| **S10** | HDR calibration | open it | on this machine: **the HDR group must be absent and the SDR tab shown.** If the HDR group is visible, the gate is broken — that is the failure this screenshot exists to catch. |
| **S11** | `WBP_MainMenu` | boot | title, rule, rows; `Продолжить` `Collapsed` (no save system) |

**Two screenshot rules that are not negotiable:**
- **In PIE, always.** Never the editor viewport.
- **Cyrillic renders as `?` or blank ⇒ the font is wrong, not the string.** I verified the engine's `Roboto-Regular.ttf` *does* carry Cyrillic (878 glyphs, U+0410/U+0430/U+044F measured via `System.Windows.Media.GlyphTypeface`), so a tofu box means the widget is pointing at a different font asset than the engine default. Check the `Font` on the `TextBlock` before touching the string.

---

## 9. Blockers and open items — nothing here is hidden

| # | Item | Owner | Blocks |
|---|---|---|---|
| 1 | **Build all `WBP_*` assets** | editor-owning agent | everything |
| 2 | **Delete the `EnsureSubtitleWidget()` stub** (`GNVoiceSubsystem.cpp:364-369`) — it is dead code whose comment claims a HUD Blueprint owns the widget, and it is **never called** by `TickVoice`. `GAMEPLAY_LOOP.md` §9.3 is explicit: **delete, do not fill.** | C++ lane (not my file) | nothing — but it violates the no-dead-code rule today |
| 3 | **Add `FName GetActiveSpeaker() const`** to `UGNVoiceSubsystem` | C++ lane | the speaker name plate (deliberately omitted rather than faked) |
| 4 | **Fix the three cvars bugs** (§6.2 / §6.4 / §6.5) | C++ lane + **Config lane** | DLSS rows, the GI toggle, any honest AA menu |
| 5 | **`bInHideVolume` / `HideVolume` does not exist** | gameplay lane | the breath skin of the stamina bar |
| 6 | **No battery variable** | gameplay/C++ lane | `WBP_FlashlightBattery` entirely |
| 7 | **No objective string or variable** | level lane | `WBP_ObjectiveLine` (one `FText` is enough) |
| 8 | **`bPauseAllowed` unset on the GameMode** | C++ lane | the *logical* half of pause; the visual half works without it |
| 9 | **No volume or subtitle-scale settings exist** (§6.1) | audio + C++ lanes | the Audio tab |
| 10 | **Main-menu background texture does not exist** (`Content/` has no UI art at all) | art lane | `WBP_MainMenu`'s look |
| 11 | **The 44 voice lines are CPML non-commercial** | **LO / production** | any commercial build, regardless of UI |
| 12 | **Packaged builds are silent** — needs `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` | Config lane | any packaged build's audio |
| 13 | **HDR cannot be calibrated on this machine** | LO (needs an HDR panel) | closing `hdr_execution_plan.md` Stage D/F |
| 14 | **7.1.4 spatialisation UNVERIFIED** (`Resonance Audio` is enabled-by-default and `MaxChannels=96` is set, but `AGENTS.md` §4 item 17 records shipped binary audio) | audio lane | the *directional* half of the listen verb — the visual half is not blocked |
| 15 | **All menu copy is `[DRAFT]`** | **LO** | shipping wording |
| 16 | **Title string «Ночь с Дедом» unconfirmed** | **LO** | the main-menu title card |
| 17 | **The 15 s auto-revert is `[PROPOSED]`** | **LO** | the calibration screen's feel |
| 18 | ⚠ **NEW — audit `DefaultScalability.ini`'s 650 `sg.*` keys against `ECVF_Scalability` flags** (`FOR_RESEARCHER.md` **O10**, §6.9). Mismatches are **silently dropped** with an `ensureMsgf`. | ini/scalability lane | the Graphics tab's tier rows advertise results that may not be applied |
| 19 | ⚠ **NEW — `DefaultDeviceProfiles.ini:158-159` states the cvar precedence backwards** and its removal rationale at `:141-151` is built on the inverted order. `FOR_RESEARCHER.md` **REFUTED-2** corrects it. | whoever owns that file | a future lane will trust it and re-introduce the same bug I flagged in §6.2 |
| 20 | ⚠ **NEW — `GNGameUserSettings.cpp:174-184`'s RR justification ("only denoises ray-traced signals") is unsourced** (`FOR_RESEARCHER.md` **O2**, third pass open). The *behaviour* is fine; the *comment* is a claim. | C++ lane / research lane | nothing today (the row is already greyed); do not restate it as fact |

---

*Written by the UI lane. Evidence: installed UE 5.8 source at `C:\Users\Ignat\UE5.8\UE_5.8`, installed `E:\GNight\Plugins\DLSS` source, project `Config/*.ini`, `Source/GrandpaNight/*`, `Audio/Voice/subtitles.json`, `Research/GAMEPLAY_LOOP.md` §2/§5/§9, `hdr_execution_plan.md` §3/§4, `CUTSCENE_SPECS.md` §5.2, `_staging/mcp_tool_inventory.md`, and `Research/FOR_RESEARCHER.md` (pass 2) — see §0.1 for exactly what that last file changed. No editor, no UBT build, no Blender, no REAPER, no llama-server was launched. No file outside `Source/GrandpaNight/GNSubtitleWidget.{h,cpp}` and this document was written. ⚠ `FOR_RESEARCHER.md` **did not exist when this lane began** (it appeared at 00:59:42, mid-task) and was only caught by an explicit re-check before reporting — worth remembering that the standing rule can be satisfied by a file that appears late.*
