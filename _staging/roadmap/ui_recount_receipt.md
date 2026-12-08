# UI settings-toggle recount — 2026-12-07

**Lane:** read-only recount. No project file, no build, no editor, no commit. Only file written: this receipt.
**Question:** the settings-page toggle scoreboard last recorded as **14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED** (`AGENTS.md:719`, `docs/topic/rendering-and-dlss.md:142`, `docs/ROADMAP.md:254`) — re-derive it against the current source, not inherit it.
**Answer:**

> **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED — of 22 player-visible settings rows (17 discrete + 5 scalar).**

The old 14/1/4 was an **API-toggle** table (`Research/rtx_kit_ue58_adoption_map.md:487`), not a count of the settings page. Its 19 entries cannot be reconstructed from either enum, the page builder, or the rendered page; the 2026-10-01 audit already said so (`Research/menu_verbs_audit_2026-10-01.md:80-81`). This receipt counts **rows a player sees on the Settings page**, which is the surface the phrase "behind the settings" now names. The 14/14 match with the old WORKS number is a coincidence of different units — see §5.

---

## 1. Surface, counted from source and confirmed by the current suite log

| | |
|---|---|
| Discrete rows | **17** — `EGNSettingKind` (`Source/GrandpaNight/GNMenuSystem.h:274-332`), returned by `GetDiscreteSettingRows()` (`GNMenuSystem.cpp:1997-2030`) |
| Scalar rows | **5** — `EGNScalarKind` (`GNMenuSystem.h:337-360`), returned by `GetScalarSettingRows()` (`GNMenuSystem.cpp:2032-2045`) |
| Settings rows on the page | **22** |
| Page rows including actions | **24** = 22 settings + `Nits Calibration` (`GNMenuWidget.cpp:2780`) + `Back` (`:2797`) |
| Page builder | `GNMenuWidget.cpp:2755-2762` loops both arrays, then adds the two action rows |
| Current-build roster receipt | `_staging/testrun_w99e1_nullrhi.log.copy:7025` — `24 rows produced 24 distinct labels: Display Mode \| Resolution \| … \| Music Volume (dB) \| Master Volume (dB) \| Nits Calibration \| Back` |
| Earlier packaged confirmation of the same 24 | `_staging/w73_packaged_run.log:1881` — `menu page=EGNMenuPage::Settings lang=1 title='Настройки' rows=24` |

Excluded as **not toggles**, per the brief and by their own construction: `Nits Calibration` (opens the calibration wizard), `Back` (navigation), and the controls legend (`AddControlsLegendSection`, `GNMenuWidget.cpp:2813`; a text section, not a row).

> ⚠ The `-nullrhi` roster prints blockers for RT / RR / Reflex ("Not available on this hardware") because the Null RHI has no RT cores and Streamline is not implemented there (`:1320` — `LogStreamlineRHI: Streamline not implemented for the Null RHI`). Those three rows are selectable in a real RHI build on this RTX 3070; the verdicts below are for the **packaged RHI** population. The roster's 24-row *set* is population-independent.

---

## 2. The 22 rows

Legend: **WORKS** = the value reaches the engine (cvar, user-settings field, subsystem, or audio device) through a real apply path and is observable in code/log. **SILENTLY IGNORED** = the row and apply path exist but on this build nothing reaches the frame (early-out, read-only master, or display gate). **NOT IMPLEMENTED** = no apply path / permanently refused. **UNVERIFIED** = the write is a deferred platform request whose success can only be observed in a packaged run.

All line numbers re-read from the working tree this session. `GNMenuSystem.cpp`, `GNGameUserSettings.cpp` and `GNMenuWidget.cpp` are unmodified against HEAD `b0cb55e`; `GNMenuSystem.h` differs from HEAD only by an added `Templates/SubclassOf.h` include (5 lines, unrelated to the enums).

### 2.1 Discrete rows (17)

| # | Label EN / RU | Id | Apply path (menu → class) | Cited code | Verdict |
|---|---|---|---|---|---|
| 1 | Display Mode / Режим окна | `DisplayMode` | `GNMenuSystem.cpp:2665` → `ApplyAndSaveSettings` `:3060` → engine `GameUserSettings.cpp:596` `ApplySettings` → `:601` `ApplyResolutionSettings` → `:585` `RequestResolutionChange` | `Settings.SetFullscreenMode(static_cast<EWindowMode::Type>(Value));` (`GNMenuSystem.cpp:2665`); `Settings->ApplySettings(false);` (`:3060`) | **UNVERIFIED** — actual mode change needs a packaged run (§4) |
| 2 | Resolution / Разрешение | `Resolution` | `GNMenuSystem.cpp:2669` → same apply chain as above | `Settings.SetScreenResolution(GetResolutionForValue(Value));` (`:2669`) | **UNVERIFIED** — actual resolution change needs a packaged run (§4) |
| 3 | Resolution Scale / Масштаб разрешения | `ResolutionScale` | `GNMenuSystem.cpp:2673` → `:3060` → `Super::ApplyNonResolutionSettings` (`GNGameUserSettings.cpp:3039`) → engine `GameUserSettings.cpp:551` `Scalability::SetQualityLevels(ScalabilityQuality)` | `Settings.SetResolutionScaleValueEx(static_cast<float>(Value));` (`GNMenuSystem.cpp:2673`); engine body `GameUserSettings.cpp:998-1004` sets `ScalabilityQuality.ResolutionQuality` and `DesiredScreenWidth/Height` | **WORKS** |
| 4 | VSync / Вертикальная синхронизация | `VSync` | `GNMenuSystem.cpp:2677` → `:3060` → engine `GameUserSettings.cpp:535` | `Settings.SetVSyncEnabled(Value != 0);` (`:2677`); engine `CVar->Set(IsVSyncEnabled(), ECVF_SetByGameSetting);` (`GameUserSettings.cpp:535`). No `r.VSync`/`r.Vsync` line exists in any `Config/*.ini` (grep: 0 hits), so the engine's "SystemSettings already owns it" skip at `:528-531` does not fire | **WORKS** |
| 5 | Frame Rate Limit / Ограничение частоты кадров | `FrameRateLimit` | `GNMenuSystem.cpp:2681` → engine `GameUserSettings.cpp:543` `SetFrameRateLimitCVar(GetEffectiveFrameRateLimit())` → `:415` `GEngine->SetMaxFPS(...)` | `Settings.SetFrameRateLimit(static_cast<float>(Value));` (`:2681`); engine `SetFrameRateLimitCVar` body `GameUserSettings.cpp:413-416` | **WORKS** |
| 6 | Quality Tier / Уровень качества | `QualityTier` | `GNMenuSystem.cpp:2685` + `:2689` `Settings.ApplyQualityTier();` → `GNGameUserSettings.cpp:2063-2231` | `SetOverallScalabilityLevel(OverallLevel);` (`GNGameUserSettings.cpp:2091`), `Scalability::SetQualityLevels(ScalabilityQuality);` (`:2190`), read-back `:2192-2200`, pool writes `:2208-2209` | **WORKS** |
| 7 | Hardware Ray Tracing (composite) / Трассировка лучей | `HardwareRayTracing` | `GNMenuSystem.cpp:2692-2704` sets the GI+Reflections+Shadows triple → apply writes those rows' cvars (`GNGameUserSettings.cpp:1781-1799`, `:1855-1885`, `:1955-1967`); commit logs the renderer's own probe `GNMenuSystem.cpp:2710-2714` | `Settings.SetGIMode(...)/SetReflectionsMode(...)/SetShadowsMode(...)` (`GNMenuSystem.cpp:2695-2703`); `UE_LOG(... menu rt pre-apply requested=%d runtime_now=%d hardware=%d ...)` (`:2710-2714`) | **WORKS** — a composite by design; `r.RayTracing` master is read-only and is not claimed by this row |
| 8 | Global Illumination / Глобальное освещение | `GlobalIllumination` | `GNMenuSystem.cpp:2718` → `GNGameUserSettings.cpp:1778-1818` | `SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1)` / `r.Lumen.HardwareRayTracing` / `r.Lumen.TraceMeshSDFs.Allow` (`:1781-1799`); PathTracing option refused at `GNMenuSystem.cpp:2288-2292` | **WORKS** — runtime receipt below |
| 9 | Reflections / Отражения | `Reflections` | `GNMenuSystem.cpp:2722` → `GNGameUserSettings.cpp:1850-1896` | `SetGNCVarInt(TEXT("r.ReflectionMethod"), …)` / `r.Lumen.Reflections.Allow` (`:1855-1885`) | **WORKS** — runtime receipt below |
| 10 | Shadows / Тени | `Shadows` | `GNMenuSystem.cpp:2726` → `GNGameUserSettings.cpp:1947-1979` | `SetGNCVarInt(TEXT("r.Shadow.Virtual.Enable"), …)` / `r.RayTracing.Shadows` (`:1955-1966`) | **WORKS** — runtime receipt below |
| 11 | Anti-Aliasing / Upscaling / Сглаживание / Апскейл | `AntiAliasing` | `GNMenuSystem.cpp:2733` `Settings.SetAAMode(...)` → `GNGameUserSettings.cpp:2241-2265` → apply `:1683` + `:1325-1377` | `SetGNCVarInt(TEXT("r.AntiAliasingMethod"), AAMethod, true, AAWritePriority);` (`:1683`); `TryApplyDLSSUpscaler` writes `r.NGX.DLSS.Enable/.Preset` at `:1346-1375` | **WORKS** |
| 12 | DLSS Ray Reconstruction | `RayReconstruction` | `GNMenuSystem.cpp:2740` `Settings.SetRayReconstruction(...)` → `GNGameUserSettings.cpp:2293-2347` → apply `:1735` | `SetGNCVarInt(G_DLSSDenoiserModeCVarNames[0], bDLSSRROn ? 1 : 0, …);` (`:1735`); selectable only while hardware RT is in use (`GNMenuSystem.cpp:2365-2370`, class probe `GNGameUserSettings.cpp:1116-1137`) | **WORKS** |
| 13 | DLSS Frame Generation | `FrameGeneration` | `GNMenuSystem.cpp:2744` field write → `ApplyFrameGenSettings` `GNGameUserSettings.cpp:2654-2733` | `if (!UStreamlineLibraryDLSSG::IsDLSSGSupported()) { … return; }` (`:2667-2671`); the real write `UStreamlineLibraryDLSSG::SetDLSSGMode(Desired);` (`:2730`) is unreachable on this GPU. Row greyed `GNMenuSystem.cpp:2386-2390` | **SILENTLY IGNORED** (by hardware, correctly reported) |
| 14 | HDR Output / Вывод HDR | `HDROutput` | `GNMenuSystem.cpp:2753` `Settings.SetHDROutput(...)` → `GNGameUserSettings.cpp:3325-3351`; apply `:3485-3588` | `if (bEnable && !IsGNHDRDisplayCapable()) { bEnable = false; }` (`:3327-3334`); `if (!IsGNHDRDisplayCapable()) { ApplySDRFallback(...); return; }` (`:3500-3505`); `r.AllowHDR` is `ECVF_ReadOnly`, default `0` (`E:\fortnite\UE_5.9\Engine\Source\Runtime\RenderCore\Private\RenderCore.cpp:320-326`); row gate `GNMenuSystem.cpp:2407-2411` | **SILENTLY IGNORED** on this build |
| 15 | NVIDIA Reflex | `Reflex` | `GNMenuSystem.cpp:2770` `Settings.SetReflexMode(...)` → `GNGameUserSettings.cpp:2801-2810` → `ApplyReflexSettings` `:2835-2970` | `UStreamlineLibraryReflex::SetReflexMode(ToStreamlineReflexMode(Desired));` (`:2884`), read-back and mismatch report `:2927-2967`; row live when `IsReflexAvailable()` (`:2744-2762`) | **WORKS** (RHI population; greyed under `-nullrhi`) |
| 16 | Nanite / Nanite (виртуализация геометрии) | `Nanite` | `GNMenuSystem.cpp:2780` `Settings.SetNaniteEnabled(...)` → `GNGameUserSettings.cpp:2404-2414` → apply `:1936-1940` | `SetGNCVarInt(TEXT("r.Nanite"), bNaniteEnabled ? 1 : 0, true, bGNNaniteSurfaceOwned ? ECVF_SetByCode : ECVF_SetByGameSetting);` (`:1936-1940`); commit probe `GNMenuSystem.cpp:2788-2792` | **WORKS** — runtime receipt below |
| 17 | Path Tracing / Трассировка путей | `PathTracing` | Row is permanently unselectable; `CommitRow` arm refuses | `Row.bSelectable = false; Row.Blocker = EGNSettingBlocker::NotInThisBuild;` (`GNMenuSystem.cpp:2582-2583`); `LogRefusal(... TEXT("no-cvar-to-write-path-tracing-is-a-view-mode-in-5.8")); return false;` (`:2806-2808`). `r.PathTracing` is `ECVF_ReadOnly` and is a view mode, not a render switch (`:2542-2570`) | **NOT IMPLEMENTED** |

### 2.2 Scalar rows (5)

| # | Label EN / RU | Id | Apply path | Cited code | Verdict |
|---|---|---|---|---|---|
| 18 | HDR Paper White (nits) / HDR: белая точка (нитс) | `HDRPaperWhiteNits` | `GNMenuSystem.cpp:2993` `Settings->SetPaperWhiteNits(Clamped);` → `GNGameUserSettings.cpp:3358-3361`; the emitting cvar is written only in `ApplyHDROutputCVars` `:3590-3625`, which `ApplyHDRSettings` does not reach on this build | `SetHDRPaperWhiteNits(FMath::Clamp(Nits, MinPaperWhiteNits, MaxPaperWhiteNits));` (`:3358-3361`); gate `if (!bIsHDRRow || Settings->IsHDRActive())` (`GNMenuSystem.cpp:2941-2951`); SDR early-out `GNGameUserSettings.cpp:3500-3505` | **SILENTLY IGNORED** |
| 19 | HDR Peak Brightness (nits) / HDR: пиковая яркость (нитс) | `HDRPeakNits` | `GNMenuSystem.cpp:3000` `Settings->SetPeakNits(...)` → `GNGameUserSettings.cpp:3353-3356`; same HDR apply path as #18 | `SetMaximumHDRDisplayNits(FMath::Clamp(Nits, MinPeakNits, MaxPeakNits));` (`:3353-3356`) | **SILENTLY IGNORED** |
| 20 | HDR UI Level / Уровень интерфейса HDR | `HDRUILevel` | `GNMenuSystem.cpp:3004` `Settings->SetHDRUILevel(Clamped);` → `GNGameUserSettings.cpp:3392-3400`; `r.HDR.UI.Level` is written at `:3622` inside `ApplyHDROutputCVars`, unreachable behind the SDR return | `SetGNCVarFloat(G_HDRUILevelCVar, HDRUILevel, true, ECVF_SetByGameSetting);` (`:3622`); `if (!IsGNHDRDisplayCapable()) { ApplySDRFallback(...); return; }` (`:3500-3505`) | **SILENTLY IGNORED** |
| 21 | Music Volume (dB) / Громкость музыки (дБ) | `MusicVolume` | `GNMenuSystem.cpp:3013` `Settings->SetMusicLoudnessDb(Clamped);` → `GNGameUserSettings.cpp:3876-3888`; applied per tick by `UGNAudioDirector::RefreshPlayerMusicTrim()` (`GNAudioDirector.cpp:565`, body `:1831-1869`) | `MusicLoudnessDb = FMath::Clamp(dB, GetMinMusicLoudnessDb(), GetMaxMusicLoudnessDb());` (`:3881`); `const float Desired = Settings ? Settings->GetMusicLoudnessDb() : 0.0f;` (`GNAudioDirector.cpp:1839`) | **WORKS** — runtime receipts below |
| 22 | Master Volume (dB) / Общая громкость (дБ) | `MasterVolume` | `GNMenuSystem.cpp:3019` `Settings->SetMasterLoudnessDb(Clamped);` → `GNGameUserSettings.cpp:3802-3808` (setter calls `ApplyMasterLoudness` immediately) and `:3059` in `ApplyNonResolutionSettings` | `AudioDevice->SetTransientPrimaryVolume(Gain);` (`:3853`); log `GN audio: master loudness %.1f dB -> gain %.4f (linear)` (`:3855`) | **WORKS** — runtime receipts below |

---

## 3. Runtime evidence that exists now (this corrects the 2026-10-01 audit)

The 2026-10-01 audit said the settings apply path was code-read only — 0 of 476 logs contained `menu setting row=` (its §3c). **That is no longer true.** The current suite exercises it:

| Receipt | Where |
|---|---|
| `menu setting row=GlobalIllumination value=0 applied=1` | `_staging/testrun_w99e1_nullrhi.log.copy:7120` |
| `menu setting row=Reflections value=0 applied=1` | `:7126` |
| `menu setting row=Shadows value=0 applied=1` | `:7131` |
| `menu nanite pre-apply requested=0 runtime_now=0 hardware=1` → `menu setting row=Nanite value=0 applied=1` | `:7132` → `:7136` |
| `menu setting cvar row=Nanite name=r.Nanite before=1 after=0 changed=1 registered=1` | `:7135` |
| `GraphicsRowsWriteTheirCVars` **Success** | `:7088` |
| `MenuRowsEmitCVarReceipts` **Success**; `rows with a proven before/after receipt: 4 of 4` | `:7137`, `:7148` |
| `menu scalar kind=3 value=3.00 applied=1` / `value=0.00 applied=1` (kind 3 = `MusicVolume`) | `:7013`, `:7017` |
| `GN audio: master loudness 0.0 dB -> gain 1.0000 (linear)` | `:2293`, `:2679`, `:7012`, `:7122`, `:7134` (repeated per apply) |
| `GN audio: music loudness -6.0 dB -> gain 0.5012 (linear)` | `:3131` |
| `music trim applied trim_db=-6.00 gain=0.5012 delta_db=-6.00` | `_staging/w92_runA.log:1899`; `_staging/w73_packaged_run.log:1901` |
| `VolumeRowsAreOnTheSettingsPage` **Success** | `_staging/testrun_w99e1_nullrhi.log.copy:3163` |

What this proves and what it does not: the GI/Reflections/Shadows/Nanite cvar writes land and are read back (cvar `before`/`after` pairs), and both audio-volume rows reach their sinks. It does **not** prove the rendered effect of any row under `-nullrhi` — there is no frame there. The rows without an apply receipt are statically traced: `ResolutionScale`, `VSync`, `FrameRateLimit`, `QualityTier`, `AntiAliasing`, `RayReconstruction`, `Reflex`.

---

## 4. UNVERIFIED register (exact checks)

| Row | Why unverifiable statically | Packaged-run check |
|---|---|---|
| `DisplayMode` | `RequestResolutionChange` is a deferred platform request; the project never reads back `LastConfirmedFullscreenMode` after the call | In a packaged RHI build, set Fullscreen→Windowed; confirm `GetFullscreenMode()` changes, `Saved/Config/Windows/GameUserSettings.ini` `FullscreenMode` changes, and the window actually changes mode (no fallback) |
| `Resolution` | Same deferred path; the project stores the request, the window manager decides | In a packaged RHI build, pick a non-desktop supported resolution; confirm `ResolutionSizeX/Y` persist, the viewport reports the new size, and the mode is not reverted on the next launch |

No other row is `UNVERIFIED`: every other row ends in a state write the project or the engine reads back (cvar read-back in `SetGNCVarInt`, `ScalabilityQuality` + explicit `SetQualityLevels`, `GEngine->SetMaxFPS`, the audio device call, or the Streamline plugin read-back).

---

## 5. Added / removed since the old counts

**Since the 2026-10-01 menu-surface audit (17 rows: 14 discrete + 3 scalar)** — `Research/menu_verbs_audit_2026-10-01.md:17`, `:68`:

| Change | Rows |
|---|---|
| **+3 discrete** | `Reflex` (ordinal 14), `Nanite` (15), `PathTracing` (16) — `GNMenuSystem.h:303-331` |
| **+2 scalar** | `MusicVolume` (ordinal 3), `MasterVolume` (ordinal 4) — `GNMenuSystem.h:345-359` |
| **Removed** | **None.** Both enums are append-only by their own stated rule (ordinals are persisted in player configs) |

**Against the 14/1/4 table itself** (`Research/rtx_kit_ue58_adoption_map.md:463-487`), the units do not map one-to-one; the table counted API-level switches, several of which were never player-visible rows. Reconciliation of its four `NOT IMPLEMENTED` entries:

- `SetGIMode(PathTracing)` / the PathTracing option → now its **own permanently-greyed row** (#17), still not writable, and now honest about it.
- `r.RayTracing` master → still read-only and never written; **no row claims it** — the `Hardware Ray Tracing (composite)` row is three writable switches (#7).
- `r.Nanite.ProjectEnabled` master → still read-only; the new `Nanite` row owns the **writable runtime master `r.Nanite`** instead (#16), which is a different cvar and does work.
- FSR rows (3) → no row; the AA row would offer an FSR entry only if `IsFSRAvailable()` (`GNGameUserSettings.cpp:1079-1082`), and no FSR plugin is installed.

And the old scoreboard's **single `SILENTLY IGNORED`** was a different species from any of today's five: `r.Lumen.HardwareRayTracing.LightingMode`, pinned at `ECVF_SetByGameSetting`-beating priority in `Config/DefaultEngine.ini` (`Research/rtx_kit_ue58_adoption_map.md:487`, `:727`). That pin is **no longer in the ini** — its removal is recorded in the comment at `Config/DefaultEngine.ini:130` — so it is fixed, not merely re-counted. The current five are hardware/display gates, not ini overrides.

Still not exposed as rows: Audio Quality (the setter/apply exists, `GNGameUserSettings.cpp:4074`, `:4109-4155`, but no menu row), `r.Nanite.ProjectEnabled`, `r.RayTracing`, FSR.

**Excluded action/section rows:** `Nits Calibration` (`GNMenuWidget.cpp:2780`), `Back` (`:2797`), the controls legend section (`:2795`, `:2813`).

---

## 6. Stale documents this recount supersedes (not edited by this lane)

| Doc | Current text | Status |
|---|---|---|
| `AGENTS.md:719` | settings row carries `14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED` | **stale** — replace with the §0 count |
| `README.md:1379`, `:2217`, `:2294` | same scoreboard, in Russian | **stale** |
| `docs/topic/rendering-and-dlss.md:142` | `Scoreboard across every settings toggle: 14 WORKS · 1 SILENTLY IGNORED · 4 NOT IMPLEMENTED` | **stale** — the table above it is API-level, not the menu surface |
| `docs/ROADMAP.md:254` | "toggle scoreboard … needs a recount" | **done by this receipt** |
| `Research/menu_verbs_audit_2026-10-01.md` §3c | "the apply path is code-read, never runtime-exercised" | **superseded** by §3 here — `MenuRowsEmitCVarReceipts` now proves 4 of 4 rows with before/after cvar pairs |

---

## 7. Count line

> **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED — 22 settings rows (17 discrete + 5 scalar).**

Bucket members: WORKS = `ResolutionScale`, `VSync`, `FrameRateLimit`, `QualityTier`, `HardwareRayTracing`, `GlobalIllumination`, `Reflections`, `Shadows`, `AntiAliasing`, `RayReconstruction`, `Reflex`, `Nanite`, `MusicVolume`, `MasterVolume`. SILENTLY IGNORED = `FrameGeneration`, `HDROutput`, `HDRPaperWhiteNits`, `HDRPeakNits`, `HDRUILevel`. NOT IMPLEMENTED = `PathTracing`. UNVERIFIED = `DisplayMode`, `Resolution`.
