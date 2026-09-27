# HDR EXECUTION PLAN — "Night with Grandpa" (UE 5.8.2, todo #14)

**Deliverable owner (research):** researcher subagent. **Executor:** main thread.
**Scope:** in-game HDR display output with nits calibration (paper-white + peak-brightness screen) and SDR fallback. Engine features only — nothing paid, no plugins to buy.

---

## 0. EVIDENCE BASIS (how every claim below was checked)

This plan was researched **from the actual project and the actual installed engine** (no generic web guesses for engine API):

| ID | Evidence source | Path |
|----|----------------|------|
| V1 | Project descriptor (module `GrandpaNight`, EngineAssociation `5.8`, plugins incl. Reflex/DLSS-adjacent) | `E:\GNight\NightWithGrandpa.uproject` |
| V2 | Installed engine identity: **UE 5.8.2, changelist 56702186, ++UE5+Release-5.8** (launcher build at `C:\Users\Ignat\UE5.8\UE_5.8`) | `C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat` + `Engine\Build\Build.version` |
| V3 | Machine/runtime facts from the project's own log | `E:\GNight\Saved\Logs\NightWithGrandpa.log` |
| V4 | Custom settings class source (fields quoted below are REAL, not invented) | `E:\GNight\Source\GrandpaNight\GNGameUserSettings.h` / `.cpp` |
| V5 | Engine 5.8.2 `UGameUserSettings` HDR API (version-exact, read from installed engine headers) | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Classes\GameFramework\GameUserSettings.h` |
| V6 | `UEngine::GameUserSettingsClassName` (globalconfig) registration mechanism | `...\Engine\Classes\Engine\Engine.h` |
| V7 | Engine defaults: `GameUserSettingsClassName=/Script/Engine.GameUserSettings`, `DisplayGamma=2.2` | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Config\BaseEngine.ini` |
| V8 | Project render stack config (DX12/SM6, RT, Substrate, MegaLights, exposure) | `E:\GNight\Config\DefaultEngine.ini` |
| V9 | Persisted settings file format — **already contains the engine HDR fields with defaults** | `E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini` |
| V10 | `FRenderTarget` HDR interface + HDR (.exr) screenshot API | `...\Engine\Public\UnrealClient.h` |
| V11 | Display enumeration API `RHIGetDisplaysInformation` | `...\RHI\Public\DynamicRHI.h` |
| V12 | Module deps (UMG, Niagara already in Build.cs) | `E:\GNight\Source\GrandpaNight\GrandpaNight.Build.cs` |

Web citations are labeled **[DOC]** (canonical Epic/Microsoft documentation URL; **not fetched this session** — this subagent has no web tool; URLs are the stable canonical ones). Anything that could not be verified either locally or by a known canonical doc is labeled **[UNCITED]** with an explicit executor verification step.

### V3 — verified machine facts (from `NightWithGrandpa.log`, read this session)
- OS: **Windows 11 25H2 [10.0.26200.9445]**, CPU: **i7-12700** (12 cores), RAM 32 GB, locale ru-RU.
- GPU: **NVIDIA GeForce RTX 3070**, VendorId 10de, **DeviceId 0x2488**, **8017 MB dedicated VRAM**, driver **616.92 (9-4-2026)**, Max Feature Level **12_2**, shader model 6.7, **D3D12 ray tracing tier 1.1**, bindless enabled.
- RHI: **Default RHI D3D12, feature level SM6** (project forces DX12+SM6 — good; no RHI change needed for HDR).
- Displays: **1 attached monitor, `\\.\DISPLAY1` [PRIMARY], 1920x1080, work area (0,0)→(1920,1032)**. Its HDR capability is **unknown from the log** — the plan gates on `SupportsHDRDisplayOutput()` (see Stage C).

### V4 — verified GNGameUserSettings reality (do NOT design against imaginary fields)
`UGNGameUserSettings : public UGameUserSettings`, `GRANDPANIGHT_API`, `UCLASS()` no config-name override → inherits `config=GameUserSettings`.
- Static: `UGNGameUserSettings* GetGNSettings()` → `Cast<UGNGameUserSettings>(UGameUserSettings::GetGameUserSettings())`.
- Real `UPROPERTY(Config)` fields: `EGN_GIMode GIMode = LumenHW`, `EGN_Reflections ReflectionsMode = RayTraced`, `EGN_Shadows ShadowsMode = VSM`, `EGN_AAMode AAMode = DLSSQuality`, `bool bRayReconstruction = true`.
- Pattern used by the project: setters are inline `UFUNCTION(BlueprintCallable)`, and one `ApplyGraphicsSettings()` pushes everything via `GEngine->Exec(nullptr, TEXT("r...."))` console commands, ending with `SaveConfig()`.
- **Gap found (V6/V7/V8):** `[/Script/Engine.Engine] GameUserSettingsClassName` is **NOT** overridden in `E:\GNight\Config\DefaultEngine.ini`, and engine default is `/Script/Engine.GameUserSettings` (V7). Until fixed, `GetGNSettings()` returns **nullptr** and every settings feature (todo #3 included) silently breaks. Fixing this is Stage A below.

### V5 — verified UE 5.8.2 HDR API on `UGameUserSettings` (exact signatures from the installed header)
```cpp
ENGINE_API virtual bool SupportsHDRDisplayOutput() const;      // "Whether the currently running system supports HDR display output"
ENGINE_API void EnableHDRDisplayOutput(bool bEnable, int32 DisplayNits = 1000); // "Can be called again to change the desired nit level"
ENGINE_API int32  GetCurrentHDRDisplayNits() const;            // "Returns 0 if HDR isn't supported or is turned off"
ENGINE_API void   SetMaximumHDRDisplayNits(int32 DisplayNits); // "Sets the maximum luminance that we want to display"
ENGINE_API int32  GetMaximumHDRDisplayNits() const;
ENGINE_API void   SetHDRCalibrationUsed(bool bUseCalibration);  // "(only used for platforms without system HDR calibration)"
ENGINE_API bool   IsHDRCalibrationUsed() const;
ENGINE_API void   SetHDRPaperWhiteNits(float Nits);             // "control scene brightness, also UI unless bIsHDRUILuminanceSeparate is true"
ENGINE_API float GetHDRPaperWhiteNits() const;
ENGINE_API void   SetHDRUILuminanceNits(float Nits);            // separate UI luminance
ENGINE_API float GetHDRUILuminanceNits() const;
ENGINE_API void   SetHDRUILuminanceSeparate(bool bIndependent);
ENGINE_API bool   IsHDRUILuminanceSeparate() const;
ENGINE_API void   SetHDREnabled(bool bEnableHDR);               // "ignored if support is unavailable"
ENGINE_API bool   IsHDREnabled() const;
private: ENGINE_API void EnableHDRDisplayOutputInternal(bool bEnable, int32 DisplayNits, bool bFromUserSettings);
```
Verified `UPROPERTY(config)` storage fields on the engine class (these are what persist — V5, and V9 proves they're already written to the project's ini):
`bUseHDRDisplayOutput` (bool), `bUseHDRDisplayCalibration` (bool), `HDRDisplayOutputNits` (int32), `HDRPaperWhiteNits` (float), `HDRUILuminanceNits` (float), `bIsHDRUILuminanceSeparate` (bool).

### V9 — proof of persistence format (already on disk, engine-written)
```ini
[/Script/Engine.GameUserSettings]
...
bUseHDRDisplayOutput=False
bUseHDRDisplayCalibration=False
HDRDisplayOutputNits=1000
HDRPaperWhiteNits=203.000000
HDRUILuminanceNits=203.000000
bIsHDRUILuminanceSeparate=False
```
⇒ **Design rule:** do **not** re-declare HDR fields in `UGNGameUserSettings` (shadowing the parent's config properties would desync persistence). Wrap the parent API only.

### V10 — verified render-target/screenshot HDR surface (UnrealClient.h, installed 5.8.2)
`FRenderTarget` virtuals: `GetDisplayColorGamut()` (default sRGB_D65), `GetDisplayOutputFormat()` (default SDR_sRGB), `GetSceneHDREnabled()`, `GetMinimumLuminanceInNits()`, `GetMaximumLuminanceInNits()` (default 100), `GetMaximumFullFrameLuminanceInNits()`, `GetHDRPaperWhiteInNits()` (default 203), `GetLimitingColorSpace()`.
`FScreenshotRequest::RequestScreenshot(Filename, bShowUI, bAddSuffix, bHdrScreenshot=true)` + `OnHDRScreenshotCaptured(int32,int32,const TArray<FLinearColor>&)` → engine saves **.exr** HDR screenshots. This is our objective verification instrument (Stage F).

---

## 1. UE 5.8 HDR OUTPUT PATH — how it actually works

**Pipeline (verified parts + DOC parts):**
1. **Game-side API** (V5): the game never touches DXGI. It calls `SupportsHDRDisplayOutput()` → `EnableHDRDisplayOutput(true, peakNits)` and tunes `SetHDRPaperWhiteNits / SetHDRUILuminanceNits / SetMaximumHDRDisplayNits`. The engine stores these in GameUserSettings.ini (V9) and replays them through `EnableHDRDisplayOutputInternal` when settings are applied.
2. **Viewport/RHI**: the scene renders in linear HDR; the D3D12 RHI switches the swapchain colorspace (scRGB `DXGI_COLOR_SPACE_RGB_FULL_G10_NONE_P709` or ST.2084/PQ `DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020`) and attaches HDR10 metadata (max/min luminance, mastering primaries — `DXGI_HDR_METADATA_HDR10`). [DOC: D4, D5 — Microsoft DXGI HDR documentation. Exact UE-internal choice of scRGB vs PQ per platform: [UNCITED] — engine .cpp not shipped in launcher builds; irrelevant to the game layer because the nits parameters flow through the V5 API.]
3. **Console-variable back door** (useful for testing without UI): `r.HDR.EnableHDRDisplayOutput=1` and `r.HDR.DisplayOutputDevice=<n>` with documented values: 0=ACES 1000-nit ST.2084, 1=ACES 2000-nit ST.2084, 2=ACES 4000-nit ST.2084, 3=sRGB 1000-nit, 4=sRGB 2000-nit, 5=sRGB 4000-nit, 6=sRGB gamma 2.2, 7=no tonemap linear; plus `r.HDR.UI.CompositionMode` (sRGB/Linear/Optical — UI white maps to paper white in sRGB composition). [DOC: D1 — Epic "Outputting to HDR Displays". Exact numeric enums and 5.8-specific defaults: [UNCITED] — executor confirms live with `r.HDR.` autocomplete in the PIE console; nothing in the plan depends on them because we drive the V5 API.] Note the **`GEngine->Exec` pattern already used by `ApplyGraphicsSettings()` (V4)** works for these cvars identically.
4. **What Windows 11 requires**: HDR enabled system-wide (Settings → System → Display → HDR, or Win+Alt+B); an HDR-capable display; on HDR-capable Windows, Microsoft's free **Windows HDR Calibration** app can generate a system ICC profile (mainly improves OS SDR content; our game ships its own calibration, which is why the in-game screen exists). [DOC: D6 — Microsoft "Using HDR in Windows".]
5. **RTX 3070 + typical monitor (V3 + inference)**: the 3070 (HDMI 2.1/DP 1.4a-class Ampere) fully supports HDR swapchains; 8 GB VRAM is unaffected by HDR output (swapchain format change only). The current single 1080p display's HDR capability is unknown — many 1080p panels are SDR-only, so **the toggle must be gated by `SupportsHDRDisplayOutput()` and the SDR path must be first-class**. *Researcher inference:* on a typical HDR400–HDR1000 panel, clamp the peak slider to the panel's rating and default peak to 1000 (engine default, V9).
6. **Nits metadata**: paper white default **203 nits** (V5/V9/V10) is the BT.2408 reference white [DOC: D7]; the UI-nits-separate flag exists precisely for subtitles/HUD readability (V5) — for a dark horror game this is the field to use for caption brightness.

---

## 2. GNGameUserSettings INTEGRATION (real code plan)

**Add to `GNGameUserSettings.h`** (wrappers only — persistence stays in the engine parent, V5/V9):

```cpp
// --- HDR display output (thin wrappers over UGameUserSettings, UE 5.8) ---
UFUNCTION(BlueprintPure, Category="Graphics|HDR")
bool IsHDRAvailable() const { return SupportsHDRDisplayOutput(); }

UFUNCTION(BlueprintPure, Category="Graphics|HDR")
bool IsHDROutputEnabled() const { return IsHDREnabled(); }

// Enables/disables HDR and (re)sets peak nits in one call — mirrors engine's
// EnableHDRDisplayOutput(bEnable, DisplayNits=1000) which handles swapchain change.
UFUNCTION(BlueprintCallable, Category="Graphics|HDR")
void SetHDROutput(bool bEnable, int32 PeakNits);

UFUNCTION(BlueprintPure, Category="Graphics|HDR")
int32 GetPeakNits() const { return GetMaximumHDRDisplayNits(); }

UFUNCTION(BlueprintCallable, Category="Graphics|HDR")
void SetPeakNits(int32 Nits) { SetMaximumHDRDisplayNits(Nits); }

UFUNCTION(BlueprintPure, Category="Graphics|HDR")
float GetPaperWhiteNits() const { return GetHDRPaperWhiteNits(); }

UFUNCTION(BlueprintCallable, Category="Graphics|HDR")
void SetPaperWhiteNits(float Nits) { SetHDRPaperWhiteNits(Nits); }

// Subtitles/HUD brightness independent of scene paper white (bIsHDRUILuminanceSeparate).
UFUNCTION(BlueprintCallable, Category="Graphics|HDR")
void SetUILuminance(bool bSeparate, float UINits);

UFUNCTION(BlueprintCallable, Category="Graphics|HDR")
void ApplyHDRSettings(); // apply-through + SaveConfig(), mirrors ApplyGraphicsSettings() pattern
```

**`SetHDROutput` implementation note (V5 semantics):** `EnableHDRDisplayOutput(bEnable, PeakNits)` is the one-shot call ("Can be called again to change the desired nit level"); when already enabled and only changing nits, `SetMaximumHDRDisplayNits` suffices. `ApplyHDRSettings()` should end with `SaveConfig()` exactly like the existing `ApplyGraphicsSettings()` (V4) — the engine HDR fields then persist automatically (V9 format).

**Revert/confirm flow (mirrors engine's `ConfirmVideoMode`/`RevertVideoMode` pattern, V5):** keep transient copies of the five HDR values when the calibration screen opens; on "Cancel"/timeout, restore + re-apply. Swapchain color-space changes can black-flash, so apply on explicit **Confirm** with a 15-second auto-revert timer.

---

## 3. CALIBRATION SCREEN DESIGN (WBP_HDRCalibration)

Layout: fullscreen black (0 nits) canvas — critical for judging near-black; sodium-lamp horror needs clean blacks as the comparison anchor.

**Panel 1 — Paper white (slider 100–400 nits, step 1, default 203):**
- Patch: plain white UMG `Image` (white `FSlateBrush`) → in sRGB UI composition this renders at UI/paper-white [DOC D1]; live-updates as the slider moves (call `SetPaperWhiteNits` on value-changed).
- Instruction copy (ru/en per project locale ru-RU, V3): "Adjust until the white patch looks like white paper under your room's light — not like a lamp."
- *Recommendation (researcher inference, not a source claim):* keep default 203 for this game; raising paper white lifts the whole night scene and flattens the horror contrast.

**Panel 2 — Peak brightness (slider 300–4000 nits, step 50, default 1000, preset stops 400/600/1000/1400/2000):**
- Patch: a `Image` using a custom **unlit emissive material** whose emissive is driven by a ScalarParameter = `TargetNits / PaperWhiteNits` (scene-linear multiplier >1). Exact clamp behavior of UMG materials in HDR composition modes is **[UNCITED]** (shader internals not shipped in the launcher install) — Stage D verification closes this with an .exr measurement (Stage F): the patch pixel's max luminance in the .exr must track the slider. If UMG clamps, fall back to a scene-space quad (post-process material or a plane in front of a dedicated calibration camera) — same nits math, guaranteed >1.0 path.
- Instruction: "Raise until the white square is distinctly brighter than Panel 1 but still comfortable, then back off one step. If it never changes, your display/Windows HDR is limiting output — stop at the last visible step."
- Comfort note: brief bright flashes → keep patches static (no blink), add "photosensitivity" note in copy.

**Panel 3 — UI luminance (optional toggle + slider 100–400, default 203):**
- Toggle drives `SetUILuminanceSeparate(true)` + `SetHDRUILuminanceNits(x)` (V5). Recommended ON for this game so subtitles stay readable when the player drops paper white low (*inference*).

**SDR state:** when `IsHDRAvailable()` is false, the screen shows a single gamma/brightness check pattern instead (see §4), sliders hidden, HDR toggle disabled with tooltip "Windows HDR is off or this display doesn't support HDR."

**Wiring:** one `BP_GNSettingsSubsystem` (or direct calls from the widget) → `UGNGameUserSettings::GetGNSettings()` (V4) → wrappers above. No new persistence fields, no new ini sections — engine fields only (V9).

---

## 4. SDR FALLBACK PATH

- HDR off (or unsupported): engine routes through the standard **ACES-filmic tonemapper → 8-bit sRGB backbuffer at `DisplayGamma=2.2`** (V7; tonemap identity of the pipeline is engine-internal — behavior confirmed by default config V8: `r.DefaultFeature.AutoExposure.Method=0`, bias 1.0). **No code needed** — the fallback exists by construction; the job is verification + calibration parity.
- SDR calibration tab: grayscale ramp patch + a gamma slider. Gamma console command availability (`Gamma 2.2`) is **[UNCITED — executor verifies by typing `Gamma` in PIE console]**; if absent, substitute `r.DefaultFeature.AutoExposure.Bias` (already project-managed, V8) as "SDR brightness" and document the semantic difference (EV vs display gamma).
- QA gotchas: Windows **Auto HDR** must be OFF when comparing SDR output or the OS will fake-HDR the game [DOC D6]; Windows "SDR content brightness" slider only affects SDR-in-HDR, not our native HDR [DOC D6].
- Creative parity: grade (PostProcessVolume: exposure, contrast, local exposure) is shared — engine maps the same scene to either display target; verify sodium lamps don't clip to detail-less white in HDR at default 1000-nit peak (see Stage F evidence).

---

## 5. ORDERED EXECUTION — files touched + verification evidence per stage

**Stage A — Register the settings class (BLOCKER for todo #3 and #14).**
- File: `E:\GNight\Config\DefaultEngine.ini` → add under `[/Script/Engine.Engine]` (create the section if absent — currently the file has none, V8): `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` [DOC D3 — Epic "Graphics settings in Unreal Engine projects" documents exactly this override; mechanism verified in V6/V7].
- **Evidence:** after rebuild + PIE: `GetGNSettings()` cast prints Valid (BP `Print String`); and once `ApplyGraphicsSettings()` runs, `GameUserSettings.ini` gains the `GIMode=/ReflectionsMode=/...` keys (either new section `[/Script/GrandpaNight.GNGameUserSettings]` or parent-section merge — exact section naming: [UNCITED], the ini diff itself is the evidence). Failing check = plan stops here.

**Stage B — C++ HDR wrappers (§2) in `GNGameUserSettings.h/.cpp`.**
- Files: the two source files only. No Build.cs change (Engine module already linked, V12).
- **Evidence:** compile via `Engine\Build\BatchFiles\Build.bat GrandpaNightEditor Win64 Development -project=E:\GNight\NightWithGrandpa.uproject` returns 0 errors; PIE console `r.HDR.` autocomplete lists the engine HDR cvars (documents D1 surface live); BP test node `IsHDRAvailable` returns true on the HDR-enabled machine.

**Stage C — HDR toggle in the settings menu (todo #3 dependency) + apply/revert.**
- Files: settings-menu UMG asset (main thread), `GNGameUserSettings.cpp` (`SetHDROutput` + confirm/revert snapshot).
- **Evidence:** toggle on → Windows HDR active → scene visibly changes (lamp highlights exceed SDR white); `E:\GNight\Saved\Config\Windows\GameUserSettings.ini` shows `bUseHDRDisplayOutput=True`, `HDRDisplayOutputNits=1000` (V9 format). Toggle with Windows HDR off → stays SDR, no crash (V5 "ignored if support is unavailable"). Look for the engine's HDR log line in `NightWithGrandpa.log` — exact wording [UNCITED]; absence of log line is not failure if the ini + visuals prove it.

**Stage D — Calibration screen (§3): `WBP_HDRCalibration` + `M_HDRPeakPatch` (+ optional `M_HDRGammaRamp` for SDR tab).**
- Files: `Content/GrandpaNight/UI/…` assets (editor — main thread per LO rules), no new C++ beyond Stage B.
- **Evidence:** with `HDRPaperWhiteNits=203` vs `300`, screenshots of Panel 1 differ measurably; slider → `GameUserSettings.ini` `HDRPaperWhiteNits=` updates live. Peak-patch truth test = Stage F .exr.

**Stage E — SDR fallback verification (§4).**
- Files: none (config/QA only; optional SDR tab if gamma check demands it).
- **Evidence:** HDR-off screenshot vs HDR-on screenshot of the same sodium-lamp night frame; SDR shows standard ACES rolloff, no washed-out gray blacks. Comparison imagery **must pass the project VLM gate** (LO rule): `powershell & E:\GNight\.tools\ask-eyes.ps1 -Image <png> -Prompt <check> -MaxTokens 600` (e.g., check: "is image A visibly higher-contrast with brighter lamp highlights than B; are blacks identical?").

**Stage F — Objective nits proof + packaging.**
- Add a dev-only BP/C++ hook calling `FScreenshotRequest::RequestScreenshot(Filename, false, false, /*bHdrScreenshot=*/true)` (V10) → capture `.exr` of the calibration screen at paper-white 203 / peak 1000: max linear luminance of the peak patch should be ≈ peak/PaperWhite in scene-linear units; at minimum, peak-patch > paper-patch > black in the .exr numbers. **[UNCITED exact shader scaling — the .exr pixel readout is the closure test.]**
- Package Win64 (project uses chunks/OnDemand, V1/V8), run the exe, confirm the user ini path on the packaged build (`%LOCALAPPDATA%\<Project>\Saved\Config\Windows\GameUserSettings.ini` — [UNCITED exact dir], `SaveConfig` behavior in packaged builds is the check) and that saved HDR values survive relaunch.

**Definition of Done:** A ✓ (GetGNSettings valid) · B ✓ (compile + nodes callable) · C ✓ (ini persists, SDR-safe when unsupported) · D ✓ (sliders live-patch + persist) · E ✓ (VLM-gated SDR/HDR comparison) · F ✓ (.exr nits proof + packaged persistence).

---

## 6. RISK REGISTER / KNOWN UNKNOWNS (honesty list)
1. **Monitor HDR capability unknown** (V3) — mitigated by SupportsHDRDisplayOutput gating + SDR path.
2. Engine-side application of saved HDR state **at boot** (does `ApplySettings` replay HDR without the game calling it?) — [UNCITED]; plan calls `ApplyHDRSettings()` from the settings flow regardless, executor verifies boot-time behavior once.
3. UMG >1.0 emissive in HDR UI composition — [UNCITED]; fallback path defined in §3 Panel 2.
4. PIE vs Standalone behavior of swapchain HDR — verify in **Standalone/packaged**, not PIE-embedded viewport only [UNCITED].
5. DLSS/TSR/Reflex/Substrate/MegaLights — no known HDR conflicts (all operate pre-output-transform); visual QA covers.
6. ru-RU locale (V3): calibration copy must be localized (project already runs ru-RU by default).

## 7. SOURCES (URL per claim; all engine/OS features — **nothing paid**)
- **V1–V12** — local project/engine files listed in §0 (authoritative for this exact 5.8.2 install; read this session).
- D1 (HDR cvars, DisplayOutputDevice modes, UI composition): Epic Docs — *Outputting to HDR Displays* — https://docs.unrealengine.com/5.0/en-US/outputting-to-hdr-displays-in-unreal-engine/ (page maintained across 5.x; **not fetched this session**).
- D2 (UGameUserSettings HDR API reference): https://dev.epicgames.com/documentation/en-us/ue/api/engine/classes/gameframework/ugameusersettings (function pages e.g. `/enablehdrdisplayoutput`, `/sethdrpaperwhitenits`; signatures independently verified against installed header V5).
- D3 (custom GameUserSettings + GameUserSettingsClassName override): Epic Docs — *Graphics Settings in Unreal Engine Projects* — https://docs.unrealengine.com/5.0/en-US/graphics-settings-in-unreal-engine-projects/ (not fetched; mechanism verified in V6/V7).
- D4 (DXGI HDR colorspaces scRGB/PQ + swapchain): Microsoft Learn — https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range
- D5 (HDR10 metadata struct): https://learn.microsoft.com/en-us/windows/win32/api/dxgi/ns-dxgi-dxgi_hdr_metadata_hdr10
- D6 (Windows 11 HDR usage/calibration, Auto HDR): https://support.microsoft.com/en-us/windows/using-hdr-in-windows
- D7 (203-nit reference white): ITU-R BT.2408 — https://www.itu.int/rec/R-REC-BT.2408
- [UNCITED] items are enumerated in §6 and each has an explicit closure step in §5.
