# Research plans status — the five execution plans vs the measured state

**Date:** 2026-10-02 · **Author:** read-only audit lane
**Deliverable requested:** per-plan `step | status | evidence`, then three specific questions.

## Scope and constraints honoured

Read-only. No editor launched, no UBT run, no build, no config/content/source edit. **The five plan
files were not modified** — every citation below is `plan:line` read from the file on disk.
The only file written is this report.

**Plans audited** (all dated 2026-09-15, i.e. **17 days stale** at time of audit):

| Plan | Path | Bytes | Lines |
|---|---|---|---|
| RT / D3D12 SM6 / Agility | `Research\rt_evidence.md` | 18 474 | 210 |
| NVIDIA stack | `Research\nvidia_stack_execution_plan.md` | 35 305 | 265 |
| HDR | `Research\hdr_execution_plan.md` | 23 382 | 217 |
| AAA detail | `Research\aaa_detail_execution_plan.md` | 32 274 | 443 |
| Audio | `Research\audio_execution_plan.md` | 40 176 | 319 |

**Reference docs read:** `E:\GNight\AGENTS.md`, `E:\GNight\BUILD_REPORT.md` (878 lines, headings
enumerated; §0.1.8 DLSS/Reflex/Streamline and §0.1.10/§0.1.10b UNVERIFIED registers read in full).

> **The governing rule, applied throughout:** a plan document is a **proposal, not evidence**. A
> `DONE` in this report means a log line, a file, or a command I ran in this session produced it.
> Anything I could not source that way is `UNVERIFIED`. I did not inherit a single line number from a
> brief, a predecessor's note, or another project document — every citation here was re-derived.

---

## 0. Instruments used, and the positive controls that license their zeros

Per `AGENTS.md` §2.4: **never report a zero without proving the instrument.** Every negative in this
report was produced by a sweep that also returned a known non-zero.

| # | Instrument | Positive control | Control result |
|---|---|---|---|
| 1 | `Select-String` over `Source\` (67 files / 65 142 lines) | `GEngine->Exec` | **4 hits** |
| 2 | `Select-String` over `Source\` for `MS_GN_` / `/Game/Audio/MetaSound` / `SetIntParameter` | same sweep | **0 hits — instrument proven, target genuinely absent** |
| 3 | `Select-String` over 60 REAPER `.rpp` for `^\s*<VST\s+"[^"]*(?:nugen\|Halo)` | `ZZZ_not_a_real_plugin` over the same 30 `_a8` files | **30/30 Halo instances, 0 hits for the fake plugin** |
| 4 | RIFF header parse of all 44 voice WAVs | compared against tag/ch/rate/bits tuple | **44/44 conform** (and it correctly *rejected* my own first, mis-aligned parser — see §6.2) |
| 5 | Per-channel abs-peak decode of 12-ch masters | MUSIC 12-ch master in the same run | **music: 0 silent channels; SFX: 10 silent channels** |
| 6 | `Select-String` over all **39** logs in `Saved\Logs` for `started=1\|played=1\|MUS_\|EGNVoiceLineId` | same sweep, looser pattern | **471 hits**, so the stricter pattern's 0 is real |
| 7 | `Select-String` over `Content\GrandpaNight\Maps\*.umap` for `AudioVolume` / `RE_GN_*` | — | class strings found in all 4 maps, asset names enumerated |
| 8 | Tree sweep for `*.exr` | — | **0 files anywhere on `E:\GNight`** |
| 9 | `Select-String` over `GN_Grandpa.uasset` / `BP_Threat.uasset` for cloth classes | — | **0 hits**, corroborated by the fact that no collection/garment asset exists under `Content\` |

⚠ **Two of my own tools were wrong on first run and are recorded because that is the point.**
(1) My first WAV parser skipped to the wrong offset and reported "44/44 NONCONFORM"; the instrument
was fixed, not the files. (2) My first Halo grep used a loose substring and returned 30/30 in *both*
`_a6` and `_a8` — which is correct here but would have been worthless as an FX-instance test without
the anchored `<VST` regex and the fake-plugin control.

---

## 1. Five verdicts up front

| Plan | Done | Open | Impossible on HW | Superseded | **Furthest from done** |
|---|---|---|---|---|---|
| `rt_evidence` | 2 | 3 | 0 | 4 | — |
| `nvidia_stack_execution_plan` | 7 | 4 | **5** | 5 | — |
| `hdr_execution_plan` | 4 | 1 (+1 split) | **2** | 4 | — |
| `aaa_detail_execution_plan` | 1 | 13 | 0 | 5 | **✅ YES** |
| `audio_execution_plan` | 8 | 8 | **2** | 9 | — |

**`aaa_detail_execution_plan.md` is by a wide margin the furthest from done.** Every one of its four
material passes (M metal, C cloth, F face, E eyes) has **zero** of its named bakes on disk, and its
§0 baseline captures (`gn16_*.png`) do not exist. It is the only plan of the five where the
deliverable artefacts are absent rather than renamed, redirected, or refuted.

---

## 2. `rt_evidence.md` — RT / D3D12 SM6 / Agility stability

Not an ordered plan; it is an evidence document with two "remaining steps" lists (§3 items 1–4, §9
items 1–5). Both are audited.

| # | Step (plan ref) | Status | Evidence produced this session |
|---|---|---|---|
| R1 | D3D12 SM6 + Agility SDK confirmed (§5) | **DONE — still true** | `Saved\Logs\NightWithGrandpa.log:550` `LogRHI: Using Highest Feature Level of D3D12: SM6` · `:564` `LogD3D12RHI: DirectX Agility SDK runtime found.` (log = 3 355 lines, `Log file open` 01-10 12:56) |
| R2 | RT active (§8) | **DONE** | `Config\DefaultEngine.ini:232` `r.RayTracing=True` · log `:725` `LogConfig: Set CVar [[r.RayTracing:1]]` |
| R3 | **Lumen HW RT active, live value 1** (§8) | **SUPERSEDED** | `r.Lumen.HardwareRayTracing=True` was **removed** from `[SystemSettings]` on 26-09 — `DefaultEngine.ini:121` "AGENT1 2026-09-26 - REMOVED `r.Lumen.HardwareRayTracing=True` from this block." It is now a runtime write: `GNGameUserSettings.cpp:1216`/`:1223` on `GIMode==LumenHW`, default `GNGameUserSettings.h:1066`, persisted `Saved\Config\WindowsEditor\GameUserSettings.ini:39 GIMode=LumenHW`. **There is no boot `Set CVar` line for it** — control 1 returned 401 `Set CVar` lines and none names it. The plan's "live value 1" was a `SearchCVars` read, not a log line, so it is **`UNVERIFIED` today** |
| R4 | Nanite active (§8) | **DONE (config)** | `DefaultEngine.ini:243 r.Nanite.ProjectEnabled=True`. I did not capture a fresh boot log line for it this session — config-level only |
| R5 | Stability: 17 h RT-on, **zero** crash signatures (§5, §8) | **SUPERSEDED** | The plan's own zero was for a window that ended clean; the machine later crashed. `gpu_crash_rt_stability_audit.md`: 2 `GPUCrash` bundles, both `MMU Fault Error` in a **`vertex_02`** shader, byte-identical fingerprint `Hash: 10219428950554020920, Quality: 20`, driver-originated (`nvlddmkm` Event 153). Verified on disk: `Saved\Crashes\…2A8DF383…\D3D12.0.2026.09.14-02.51.07.nv-gpudmp` 401 028 B and `…4AA7F7FC…\D3D12.0.2026.09.14-03.14.52.nv-gpudmp` 451 748 B. ⚠ `Saved\Crashes` now holds **57** directories, not the 15 `AGENTS.md` §4 states |
| R6 | **§9.1 — locate the real park content** | **DONE** | `Research\evidence\park_census_2026-10-01.md` + `_staging\park_census.json`; `Research\evidence\level_L_ParkNight.png` 1 067 094 B, 01-10 17:12. The placeholder sector that made §7's VLM verdicts meaningless is gone |
| R7 | **§9.2 / §3.1 — RT on/off screenshot pairs** | **OPEN** | `BUILD_ORDER.md:513`: "`UNVERIFIED`. `.nv-gpudmp` never opened. `gpu_crash_rt_stability_audit.md` §1 is `Outcome-2-CONDITIONAL`; **its RT-off control run has never happened, so there is no A/B.**" No RT-off capture exists under `Research\` |
| R8 | **§3.2 / §9.3 — Path Tracer frame** | **SUPERSEDED (by decision)** | `r.PathTracing=False` is deliberate: `DefaultEngine.ini:240` and `:407`; log `:651` `Set CVar [[r.PathTracing:0]]`. `rtx_kit_ue58_adoption_map.md:46` — "'Path tracing is off' is therefore a **project decision**". `OUTCOME_AUDIT_2026-09-28.md:32` — "**Path Tracing cannot be user-selected - by construction.**" `GNGameUserSettings.h:177`/`:545` `IsPathTracingAvailable()` exists "so the menu can grey that row instead of lying about it". The plan §8's *"Not a blocker — goal outcome 2 requires **user-selectable PT** via settings menu"* is a requirement the project **dropped** |
| R9 | §3.3 / §9.4 — sustained RT workload, window extended past 17 h | **PARTIAL → OPEN** | Window was extended (17 h → 21 h 50 m per `gpu_crash_rt_stability_audit.md`). But two things it flags stand: **U9** "No measurement exists of Lumen/RT cost per frame during the soak… no `stat GPU`, no `stat unit`, no profile capture"; and the driver was replaced on 25-09, so **the baseline has never been reproduced on the installed driver** (see §10) |
| R10 | §3.4 / §9.5 — VLM verdicts on real park frames | **SUPERSEDED** (twice) | (a) The frames were the placeholder sector — moot after R6. (b) **The gate itself changed**: `AGENTS.md` §4.1 makes **native vision via `read`** the gate and demotes `ask-eyes.ps1` to fallback. `.tools\ask-eyes.ps1` still exists, **last written 14.09.2026 — untouched for 18 days** |
| R11 | §10 — "no console-exec MCP tool anywhere in the toolsets" | **still true** | `gpu_crash_rt_stability_audit.md` **U8** re-checks it: "**The `rt_evidence.md` §11 blocker still holds**" |

**Plan-specific contradictions found:** R3, R5, R8, R10 (4).
**Note:** §7's "CRITICAL FINDING — placeholder sector" is the plan's most valuable sentence and it was
correct. It is also the reason every VLM verdict the plan carries is now void.

---

## 3. `nvidia_stack_execution_plan.md` — Reflex, DLSS SR/RR, FG, MFG

The **furthest-advanced** plan of the five. 11 ordered steps.

| # | Step (§7) | Status | Evidence produced this session |
|---|---|---|---|
| N0 | **Step 0** — preflight, NVIDIA App FG/Smooth-Motion presence check | **DONE, by a stronger instrument** | The plan asked for a 2-minute NVIDIA App screenshot. What exists is the engine's own refusal: `NightWithGrandpa.log:2536` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)` and `:2539` `FeatureRequirements kFeatureDLSS_G: flags …\|eD3D12Supported`. `BUILD_REPORT.md:646-648` `:1553 Disabling DLSS-G since it is not supported on current hardware` / `:1554 adapter mask 0x0` |
| N1 | **Step 1** — clone DLSS/RR/Streamline from GitHub into `E:\GNight\Plugins\`, **record exact SHAs** | **SUPERSEDED** (cloned) + **OPEN** (SHAs) | 9 plugin dirs exist: `DLSS`, `Streamline`, `StreamlineCore`, `StreamlineDLSSG`, `StreamlineReflex`, `StreamlineNGXCommon`, `StreamlineDeepDVC`, `NIS`, `DLSSMoviePipelineSupport`. ⚠ But `Plugins\DLSS\DLSS.uplugin` carries `"CreatedBy": "NVIDIA"`, `"MarketplaceURL": "…/marketplace/en-us/product/nvidia-dlss"`, `"VersionName": "8.8.0-NGX310.9.1"` — this is an **Epic Marketplace install, not a `git clone`**, so there is no commit SHA to record. The §2.3 zero-purchase rule still holds. The provenance record the plan asked for **does not exist** |
| N2 | **Step 2** — enable in `.uproject`, rebuild, boot | **DONE** | `.uproject` `Plugins` block enables `DLSS`, `Streamline`, `DLSSMoviePipelineSupport` (+3 `ChaosClothAsset*` added later). `log:546` `LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1` |
| N3 | **Step 3 HARD GATE** — the four `r.NGX.*`/`r.Streamline.*` lines must flip from "deferred - dummy variable created" to "Set CVar" | **DONE — gate passed** | `log:653-657` `Set CVar [[r.NGX.DLSS.Enable:1]]`, `[[r.NGX.DLSS.Preset:12]]`, `[[r.NGX.DLSSRR.Preset:6]]`, `[[r.NGX.DLSS.DenoiserMode:1]]`, `[[r.NGX.DLSS.BuiltInDenoiserOverride:0]]` |
| N4 | §5.3 — add `[/Script/Reflex.ReflexSettings]`, and **set `r.Streamline.Reflex.Enable=0`** | **SUPERSEDED — inverted** | The section was never added. Reflex is single-sourced through StreamlineReflex: `DefaultEngine.ini:577-578 t.Streamline.Reflex.Enable=1` / `.Mode=1`, documented at `ini:548-576`. `BUILD_REPORT.md:673-674`: "**The Reflex prefix is `t.`, not `r.`** — `r.Streamline.Reflex.*` was the removed Epic plugin's namespace and does not exist in this install." Live: `log:2848` `IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1`. **The plan's "keep Epic's plugin, disable Streamline's" is the exact opposite of what shipped, for a reason the plan could not have known** |
| N5 | **Step 4** — §5.2-2: "re-verify the DLSSAA mode mapping, it is probably wrong" | **DONE — the catch was CORRECT** | `GNGameUserSettings.h:10-11` and `:442-443` name `r.NGX.DLSSAA.Mode`, `r.NGX.DLSS.Quality`, `r.NGX.DLSSAA.DLAAEnable`, `r.Streamline.DLSSRR.Enable` as **non-existent in this plugin**. Real cvars: `r.NGX.DLSS.Preset`, `r.NGX.DLSSRR.Preset`, `r.NGX.DLSS.DenoiserMode` |
| N6 | §5.2-3 — `EGN_DenoiserMode` exec'ing `r.Streamline.DLSSRR.Enable` | **SUPERSEDED** | That cvar is dead; `r.NGX.DLSS.DenoiserMode` is used (`ini:502`), registered at `DLSSUpscaler.cpp:135` per `h:439-441` |
| N7 | §5.2-5 — DLSS preset hook, "exact cvar name **[UNCITED]**, do not hardcode a guess" | **DONE — and the plan's own [UNCITED]s resolved** | `BUILD_REPORT.md:651-653`: `DLSSSettings.h:43` → `L=12` (SR), `:61` → `F=6` (RR), matching `ini:495`/`:500`. **The plan's "[UNCITED] DLSS 4.5 preset L" (§3.1) and "preset F" (§3.2) are both CONFIRMED** — the shipped values are literally the letters the brief asked about |
| N8 | §5.2-4/6 — `EGN_ReflexMode`, capability probes | **DONE** | `r.Streamline.Reflex.Mode` (`ini:578 =1` low latency). `IsDLSSAvailable()` (`h:471`), FG probe family (`h:575-654`), RR gating (`h:520-521`) |
| N9 | **Step 5** — DLSS-SR verification (log proof) | **DONE** | `log:2821` `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` · `:2828` `LogDLSSEditor: DLSS supported DLSS-SR=1, DLSS-RR=1` · `:2772-2773` NGX binaries found in `Plugins\DLSS\Binaries\ThirdParty\Win64` · `:2805` `DLSS-RR is supported by the currently installed driver. Minimum driver version was reported as: 537.2` |
| N10 | **Step 5** — DLSS-SR **eyes gate**: DLSS-Q vs TAA pair, ask-eyes on stability/ghosting | **OPEN** | No such capture pair exists under `Research\evidence\`. §6 also asked for the `r.NGX.DLSSAA.Mode ?` enum dump — **superseded**, that cvar does not exist |
| N11 | **Step 6** — RR verification (log proof) | **DONE** | `log:2821` `DLSS-RR=1` · `:2805` driver-supported · `:2794` the `dlssd` model loaded: `C:\ProgramData\NVIDIA\NGX\models\dlssd\versions\20318464\files/160_E658700.bin` |
| N12 | **Step 6** — RR **eyes gate**: noisy RT scene, RR on/off pair | **OPEN** — and it is the one the plan itself calls "THE horror-relevant test" (§6) | No pair on disk |
| N13 | **Step 7** — Reflex: NVIDIA App latency overlay, Markers vs LowLatency+Boost, ms table | **PARTIAL → OPEN** | Availability proven (`log:2848`, `ini:578`). No latency-graph screenshot and no before/after ms table found anywhere |
| N14 | **Step 8** — settings menu (§5.5 rows + gray-out matrix) | **DONE** | `AGENTS.md` §4 settings row: `gn_menu_main.png` works, the `gn_settings.png` soft-lock is **fixed**, toggle scoreboard **14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED** |
| N15 | **Step 9** — 60-min PIE soak, full stack, grep the 4 crash signatures | **OPEN** | `_staging\H_runH_allgn.log` is a 360 s **gameplay** night, not a 60-min DLSS+RR+Reflex+RT soak. `BUILD_REPORT.md:733` item 5 — "DLSS/Reflex runtime evidence predates the current DLL" — is still open for a *graphics* session |
| N16 | **Step 10** — docs (README correction, provenance, SHAs) | **PARTIAL** | `BUILD_REPORT.md §0.1.8` **is** the corrected DLSS/Reflex doc, with the retraction and the preset-letter table. The **SHAs do not exist** (N1) |
| N17 | §5.3 — "`r.AntiAliasingMethod=4` (TSR) stays the default" | **SUPERSEDED** | `ini:270` and `ini:391` both still say 4, but the persisted value is `GameUserSettings.ini:42 AAMode=DLSSQuality`, and `h:1074-1076` explains TSR is "only the upscaler guaranteed live on every supported tier including the no-RT floor" — i.e. TSR is the *fallback*, not the shipped default. ⚠ **Live divergence:** `h:1080` code default is `EGN_AAMode::TSR`, persisted is `DLSSQuality` |

**Plan-specific contradictions found:** N1, N4, N6, N10, N17 (5).
**The plan's two best predictions both held:** the `DLSSAA.Mode` mapping was wrong (N5), and FG
required Ada (N0/N18). Its Reflex recommendation was wrong in direction (N4).

---

## 4. `hdr_execution_plan.md` — nits calibration, paper-white/peak, SDR fallback

6 stages. **This plan is the most completely executed and the most thoroughly corrected.**

| # | Stage | Status | Evidence produced this session |
|---|---|---|---|
| H1 | **Stage A** — register the settings class | **DONE** | `Config\DefaultEngine.ini:731 GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings`. The plan's §0/V4 said this was the blocker for *everything*, including todo #3. Persisted proof the class took over: `GameUserSettings.ini:78-84` `bAutoApplyHDROutput=True`, `bHDRForcePlayerPaperWhite=True`, `HDRUILevel=1.500000`, `HDRSDRDiffuseWhiteNits=100.000000` |
| H2 | **Stage B** — C++ HDR wrappers in `GNGameUserSettings.h/.cpp` | **DONE — and ~4× the plan** | `GNGameUserSettings.h:692-962` carries the full surface the plan §2 specified (`IsHDRAvailable`, `SetHDROutput`, `Get/SetPeakNits`, `Get/SetPaperWhiteNits`, `SetUILuminance`, `ApplyHDRSettings`) **plus** three it did not: `IsHDRActive()` (`:769`), `IsHDRDisplayCapable()` (`:789`), `ApplySDRFallback(bool)` (`:865`), the snapshot/revert pair (`:869`/`:874`), `EGN_HDRCalibStep` (`:379`) and a 5-stage step cursor (`:1006`/`:1011`/`:1016`) |
| H3 | §2 — "**`IsHDRAvailable()` = `SupportsHDRDisplayOutput()`** — gate the screen on it" | **REFUTED — and the code says so in its own words** | `h:732-739`: "**IS HDR ACTUALLY HAPPENING RIGHT NOW.** … **IsHDRAvailable() IS ALWAYS TRUE ON WINDOWS**", because `SupportsHDRDisplayOutput()` returns a hard-coded `true` under `PLATFORM_USES_DYNAMIC_HDR_SETTING` on Windows (`GameUserSettings.cpp:1145-1152`, cited at `h:736-737`). Reading it as a capability probe is exactly the trap the plan walked into |
| H4 | §3 Panel 2 — peak slider **300–4000 nits**, stops 400/600/1000/1400/2000 | **REFUTED — and corrected in code** | `h:1573-1597`: "`MinPeakNits / MaxPeakNits` **WERE 300 / 4000 AND WERE REFUTED**. The value 4000 does not exist in this engine generation: `r.HDR.Display.OutputDevice`'s enum is 0–9 and **the only PQ output nit values anywhere in it are 1000 and 2000**. A 4000-nit 'setting' is a label on a frame the renderer cannot encode." Shipped: `MinPeakNits = 1000`, `MaxPeakNits = 2000` |
| H5 | §3 Panel 1 — paper white 100–400, default 203 | **DONE — unchanged, and confirmed still correct** | `h:1603-1604 MinPaperWhiteNits = 100.0f`, `MaxPaperWhiteNits = 400.0f`; `h:1598-1601` notes this pair was *not* touched, unlike the peak pair. Persisted `GameUserSettings.ini:34 HDRPaperWhiteNits=203.000000` |
| H6 | §3 Panel 2 — "UMG emissive patch driven by `TargetNits / PaperWhiteNits`" | **SUPERSEDED** | The plan itself flagged this as `[UNCITED]` with a fallback. Shipped design uses `r.HDR.Display.OutputDevice` instead — `h:924-926` "`r.HDR.Display.OutputDevice` - **OWNED BY THE WIDGET**", and `h:879-920` enumerates the five HDR cvars the class actually owns (`r.HDR.PaperWhite`, `r.HDR.UI.Luminance`, `r.HDR.UI.Luminance.Mode`, `r.HDR.UI.CompositeMode`, `r.HDR.UI.Level`) |
| H7 | **Stage C** — HDR toggle in the settings menu + apply/revert | **DONE** | `ApplySDRFallback(bHDROutputRequested)` (`h:842-865`) is precisely the "don't cry wolf on an SDR monitor" behaviour the plan asked for, and it captures *what the player requested* separately from the persisted field |
| H8 | **Stage D** — calibration screen `WBP_HDRCalibration` + `M_HDRPeakPatch` | **DONE (code + render)** | `GNNitCalibration.h` 51 091 B / `.cpp` 63 072 B / `.inl` 19 742 B; tests `GNNitCalibrationWidgetTests.cpp` 12 212 B + `GNNitMathTests.cpp` 99 660 B. Rendered: `Research\evidence\gn_calib_screen.png` 56 091 B, 30-09 00:24. ⚠ **The render gate still flags two real defects** (`AGENTS.md` §4.1): the `0%…100%` tick strip is near-illegible light-grey on light-grey, and title/status text is clipped at the left viewport edge |
| H9 | §0/V3 — "**1 attached monitor**, `\\.\DISPLAY1` [PRIMARY], HDR capability unknown" | **SUPERSEDED** | `log:2618-2621`: `Found 2 attached monitors` — `DISPLAY2` [PRIMARY] 1920x1080, plus `DISPLAY1` at `(1920,0)→(3840,1032)`. The unknown resolved **negative**: `h:714` quotes "both attached panels report no HDR"; `h:762-768` "**THERE IS NO WORKAROUND**, and this class does not invent one." Persisted `GameUserSettings.ini:31`/`:71 bUseHDRDisplayOutput=False` |
| H10 | **Stage E** — SDR fallback verification: HDR-off vs HDR-**on** screenshot pair, VLM-gated | **IMPOSSIBLE-ON-HARDWARE** | Requires HDR-on output; neither panel supports HDR (H9). The plan's §6.1 "mitigated by `SupportsHDRDisplayOutput()` gating + SDR path" used the **wrong gate** (H3) — and `AGENTS.md` §4 confirms the screen now *tells the player* "HDR is switched off in this build's configuration, so the game is calibrating in SDR" |
| H11 | **Stage F** — objective `.exr` nits proof | **OPEN** (the render-target half is buildable; it was never written) | **0 `.exr` files exist anywhere on `E:\GNight`** (full tree sweep, control = the sweep itself found 100 WAVs by the same method). `FScreenshotRequest::RequestScreenshot(..., bHdrScreenshot=true)` was never added. Note the render-target half is **not** hardware-blocked: an `.exr` of the scene's linear luminance can be written from an SDR-rendered frame with emissive > 1 |
| H12 | **Stage F** — physical peak-white validation | **IMPOSSIBLE-ON-HARDWARE** | Same cause as H10. The plan §5-F's acceptance ("peak-patch > paper-patch > black in the .exr numbers") is the *substitute* instrument and is still available; validating **display** nits is not |
| H13 | **Stage F** — packaged persistence (`%LOCALAPPDATA%\<Project>\Saved\Config\Windows\GameUserSettings.ini`) | **OPEN** | `Saved\Config\Windows\GameUserSettings.ini` **does not exist**. A Shipping build is recorded in `AGENTS.md` §4 (`GrandpaNight-Win64-Shipping.exe`, 180 350 976 B) but no packaged run's user ini is on disk |
| H14 | §0/V5 header — "UE 5.8.2, changelist 56702186" | **SUPERSEDED** | Measured this session: `Engine\Build\Build.version` → `PatchVersion: 3`, `Changelist: 58210709`. Independently corroborated in-band by `log:2414` `AppVersion = 5.8.3-58210709+++UE5+Release-5.8` |
| H15 | §0/V9 — "the engine HDR fields with defaults are already written to the ini" | **DONE — still true** | `Saved\Config\WindowsEditor\GameUserSettings.ini:31-36` carries all six fields |

**Plan-specific contradictions found:** H3, H4, H9, H14 (4). Note H3 and H4 are the plan's two
*technical* claims, and both were caught and corrected in code with the reason written down.

---

## 5. `aaa_detail_execution_plan.md` — metal / cloth / skin, eye flicker

**This is the plan furthest from done.** 13 of its steps are open, and its four material passes have
produced **none** of their named artefacts.

| # | Pass / step | Status | Evidence produced this session |
|---|---|---|---|
| A0 | §0 eyes gate via `ask-eyes.ps1`; §0 metrics toolkit (lum60 / transitions63 / rust% / Pearson corr) | **SUPERSEDED (gate) / OPEN (toolkit)** | `AGENTS.md` §4.1 makes native vision via `read` the gate; `ask-eyes.ps1` is fallback. `.tools\ask-eyes.ps1` still exists, **last written 14.09.2026**. Toolkit: still runnable, **never run for any of M/C/F/E** |
| A1 | **M0** — baseline capture `gn16_m0_metal_before.png` + metrics | **OPEN** | No `gn16_*` file exists anywhere under `Research\` |
| A2 | **M1** — Blender rust/pit/scratch/edge-wear graph + 2K bakes `T_Metal_BC_2K` / `T_Metal_RustM_2K` / `T_Metal_N_2K` / `T_Metal_Rough_2K` | **OPEN** | None of the four texture names exists under `Content\`. `GN_Metal.uasset` (16 164 B, 26-09 19:26) is the original slot material |
| A3 | **M2** — `M_GN_Metal` / `MI_GN_Metal` | **OPEN** | Neither name exists under `Content\` |
| A4 | **M3** — gate: rust% 15–35, Δlum60 ≥ 0.15, transitions63 ≥ 8, ≤3 bright px on flat panel | **OPEN** | No metric file, no capture |
| A5 | **M1 Option B** — bevel re-export + anim/skin re-verify | **OPEN, correctly not taken** | `GN_Grandpa.uasset` still 77 400 936 B @ 14.09 23:04 — never re-imported. The 4 AnimSequences are intact. **The plan's Option-A (bake-only) preference was right** |
| A6 | **C1** — weave normal `T_Cloth_Weave_N_2K` | **OPEN** | Not on disk. Present instead: `T_GNCloth_BaseColor.uasset` (26-09 18:54), `T_GNCloth_BaseColor_Dark.uasset` (26-09 19:05), `T_GNCloth_Normal.uasset` (26-09 18:21) — an earlier, differently-named cloth texture set |
| A7 | **C2** — tatter `T_Tatter_RingM_2K` + `T_Tatter_HoleM_2K`, Masked blend mode | **OPEN** | Neither texture exists; `GN_Cloth.uasset` is 13 797 B and dated 26-09 19:26, i.e. **untouched since before the ORM work** |
| A8 | C2 — "the mesh already has **14 geometric holes**" | **`UNVERIFIED`** | The plan asserts 14; no measurement of hole count exists on disk, and C4's own gate ("≥14 holes visible") would have caught it |
| A9 | **C3** — sheen / subsurface values | **OPEN** | No Sheen layer or SSS in any `GN_*` material |
| A10 | **C4** — gate: transitions63 ≥ 8, hood stdev 0.008–0.05, hole-boundary ≥ 4, 2.5 m silhouette | **OPEN** | No capture |
| A11 | **F0–F3** — pore normal `T_Face_Pore_N_2K`, wrinkle cavity `T_Face_Wrinkle_Cav_2K`, SSS (0.55,0.18,0.14) | **OPEN** | Neither texture exists. `GN_Face.uasset` 19 824 B @ 26-09 18:01 — **untouched since 26-09** |
| A12 | **F4** — identity hard gate: Pearson corr ≥ 0.90 vs `Art\antag.png` | **OPEN — and the reference itself is unresolved** | `AGENTS.md` §4 lists `antag.png` as "**Unresolved.** Unattributed photograph of an identifiable person". A hard identity gate cannot be closed on an unattributed source |
| A13 | **E1** — author `T_EyeMask_4K` | **OPEN — and the premise is refuted; the real blocker is a re-import** | `grandpa_face_eyes_audit_2026-10-01.md:20-22`: "`antag_eye_mask_4k.uasset` is **31 375 B** against its sibling `antag_face_4k.uasset` at **12 448 667 B**. A 4096² mask cannot be 397× smaller. The **source PNG is perfect** — two crisp white ellipses. The *import* lost the resolution; the *art* is right." So E1 is **not** an authoring task |
| A14 | **E3/E4** — 12 PIE captures 0.5 s apart, breathing metrics (max−min)/mean 0.15–0.45 | **OPEN** | The flicker series is **not on disk** (`grandpa_face_eyes_audit` §0 item 3). The previously "pixel-verified" artefact is a Blender viewport screenshot with a render-error string burned across it |
| A15 | §6 — CC0 provenance table + SHA256 log | **OPEN** | The entire table is marked `[UNCITED]` because "web tools were NOT callable from this researcher's runner". No SHA256 log exists |
| A16 | §6 — **identity rule: NO external skin/face textures** | **DONE — held** | No third-party skin asset found anywhere under `Content\` |
| A17 | §5 — ordering: "all of M/C/F/E BEFORE #15 Chaos Cloth" | **SUPERSEDED — violated, and now moot** | Chaos Cloth reached Phase A authoring on 01-10 (`chaos_cloth_2026-10-01.md`). See §9 |
| A18 | **"Whisper jaw interior"** — the item the brief names for this lane | **NOT IN THE PLAN** ⚠ | The plan has **no step** for it. Closest authored items: §5 seq-5 "whisper-frames at gameplay range" inside the 5-frame static gate, and the audio side's `Endo_Jaw_Open.uasset` / `Endo_Jaw_Clack.uasset`. **The lane the objective points at does not cover the thing the objective names** — flagging rather than guessing at scope |
| A19 | **Cloth ORM** (adjacent, not a plan step) | **FIXED, no visual confirmation** | `T_GNCloth_ORM.uasset` re-written **01-10 20:36:37**, 3 410 114 B. `grandpa_face_eyes_audit:20`: the source `_staging\tex\T_GNCloth_ORM.png` was "a **uniform magenta field** = AO 1 / **Roughness 0** / **Metallic 1** over 100 % of the hood… rendering as a **zero-roughness mirror of the environment**, not as cloth." ⚠ **No image has been re-rendered since the fix**, so the repair has zero visual confirmation — and per §4.1 of `AGENTS.md` that is exactly the class of claim a render, not a file byte-count, has to settle |

**Plan-specific contradictions found:** A13, A17, A18 (3 outright), plus A0/A5/A7/A11 superseded (6).
**The one thing done:** the identity rule held. **Nothing else in this plan has produced an artefact.**

---

## 6. `audio_execution_plan.md` — MetaSounds, 7.1.4, reverb zones, REAPER / Halo / FabFilter

9 stages. Most stages executed; the two that define the plan's identity (7.1.4 and MetaSound
parameter wiring) are the two that cannot or did not land.

### 6.1 Stage table

| # | Stage | Status | Evidence produced this session |
|---|---|---|---|
| S0 | **Stage 0** — REAPER up, verify Halo/FabFilter (**R3**), MCP bridge (**R4**), create `GNight_AudioTemplate.RPP` | **DONE — R3 resolved, R4 moot, template superseded** | R3: `C:\Program Files\Common Files\VST3` contains `FabFilter`, `NUGEN Audio`, `Soundtheory`, `Zynaptiq`. A8 project FX chain, real instances: `Audio\REAPER\_a8\A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp:130` Gullfoss Master → `:143` **Pro-L 2** → `:158` INTENSITY 2 → **`:188` NUGEN Halo Upmix** → `:1212` Pro-L 2, on `NAME CHAIN_7_1_4_12CH` / `NCHAN 12`. Template: does not exist; the layout became `_a6` + `_a8`, **30 projects each**. `reaper.ini:117 wasapi_nch_out=2` — the plan's monitoring constraint is still the live value |
| S1 | **Stage 1** — MetaSounds with the §2.2 parameter contract | **DONE, renamed** | `Content\Audio\MetaSound\`: `MS_GN_Ambience.uasset` 48 363 B, `MS_GN_Footstep` 54 096, `MS_GN_Stinger` 54 079, `MS_GN_Whisper` 54 075, all 29-09 20:31. Names are `MS_GN_*`, not the plan's `MS_*` |
| S2 | **Stage 1** — `AudioMaxChannels=8 → 96` (**R1**) | **REFUTED — DO NOT APPLY** | Measured: `DefaultEngine.ini:26 AudioMaxChannels=32`; `log:2429 Max Channels (voices): 32`; `log:2431 Audio Device MaxSources: 32`. And `ini:606-620` documents why: `EAudioSpeakers` ends at `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`), `MaxChannels=96` "was aspirational and unroutable", and `ini:620` now asserts `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`. `AGENTS.md` §4 is explicit: "fix `AudioMaxChannels=8` is a **misunderstanding to be removed, not applied** — it is a **concurrent voice limit**, not a speaker count" |
| S3 | **Stage 1** — attenuation assets | **DONE (assets) / `UNVERIFIED` (wiring)** | 4 exist: `ATT_GN_Park_Open`, `ATT_GN_Factory_Open`, `ATT_GN_Home_Close`, `ATT_GN_Tower_Close`. ⚠ **No `ATT_GN_*` string appears in any of the four `.umap` files.** They may be set on the MetaSound/SoundWave assets instead — which path is used is `UNVERIFIED` from disk alone |
| S4 | **Stage 1** — reverb zones + occlusion | **DONE — beyond the plan** | **9** `RE_GN_*` reverb assets in `Content\Audio\Reverb\`, **all 9 referenced** by the levels. `AudioVolume` class strings in all four maps (Park 8 / Factory 6 / Tower 8 / Home 12 occurrences), and the factory pair is *proven*, not inferred: `runV_regression.log:3597` "There are two AudioVolume instances in the export band… the level DOES author a reverb zone and DOES author a crossfade." `L_HomeDawn` additionally carries the spec's own zone ids: `HZ_H0_Courtyard`, `HZ_H2_Corridor`, `HZ_H4_MainRoom`, `HZ_H5_Bedroom`, `HZ_H7_Bathroom`. Live plugins: `log:2432 Resonance Audio is external send: 1`, `:2433 Audio Reverb Plugin: Resonance Audio`, `:2434 Occlusion Plugin: None (built-in)` |
| S5 | **Stage 1** — `SM_NightMix` SoundMix ducking | **OPEN** | **0 hits** for `SM_NightMix` in `Source\` (control: `GEngine->Exec` = 4) and no such asset under `Content\`. 5 SoundMix-family hits exist in source but the named asset does not |
| S6 | **Stage 2** — 44 voice lines: **format gate** | **DONE — 44/44** | I parsed every RIFF `fmt ` header this session: **tag 1 (PCM), 1 channel, 48 000 Hz, 16-bit, all 44.** The plan §8's contradiction (task said 24-bit; `ParseWav()` rejects ≠16) was resolved correctly and **holds** |
| S7 | **Stage 2** — voice loudness gate −20±1 LUFS-S, TP ≤ −10 dBTP | **OPEN** | No loudness report for the 44 anywhere on disk |
| S8 | **Stage 2** — voice duration sync, \|dur_manifest − dur_file\| ≤ 0.05 s | **OPEN** | No duration-delta report on disk |
| S9 | **Stage 2** — engine smoke: `[GNVoice] Playing` for all 22 keys × 2 | **`UNVERIFIED`** ⚠ | Swept **all 39** logs in `Saved\Logs` for `started=1\|played=1` → **0 hits** (control: the looser sweep returned 471). `AGENTS.md` §4 cites `NightWithGrandpa.log:3569`/`:3574` for exactly this; the live log is **3 355 lines**, so those are **past EOF**. The claim may well be true — it is simply not on disk now |
| S10 | **Stage 3** — ambience → FabFilter → Halo upmix → bounce 12-ch beds | **DONE, naming superseded** | 60 projects (30 `_a6` + 30 `_a8`); **100 rendered WAVs** across 5 output dirs; full ladder per stem — MONO / STEREO / 5_1 / 8CH / 12CH, 16- and 24-bit. `reaper_render_status_2026-09-30.md` §0: **30/30** declared targets present, 0 missing, 0 zero-byte, **5 681 173 190 B**. §3.4's naming contract was **never adopted**: 0 of the 100 rendered files match `amb_*` / `_714` / `_st` |
| S11 | **Stage 3** — the 7.1.4 SFX defect | **DONE — I re-measured both the defect and the fix** | **Defect**, in `A8_resplit\A8_16bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` (12 ch): per-channel abs peak `[13600, 13600, 0,0,0,0,0,0,0,0,0,0]` — **channels 3–12 digitally silent**. **Positive control in the same run:** `A8_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav` peaks `[14828, 14636, 2256, 2403, 5768, 5563, 1847, 1867, 4426, 4277, 945, 930]` — zero silent channels. **Fix**, in `A8fix_2026-09-30\16bit\`, written 30-09 22:09–22:33: both SFX 12-ch masters now peak on **all 12** channels, e.g. B1 `[11608, 11608, 2474, 2724, 1682, 1682, 608, 608, 241, 241, 17, 17]` |
| S12 | ⚠ **the diagnosis of S11** | **REFUTED** ⚠ | `sfx_714_channels_2026-09-30.md` §0 says the cause is that "in `Audio\REAPER\_a8` **all 20 SFX projects lost that instance entirely**". **It did not.** My anchored regex found a Halo Upmix VST instance in `_a6` **30/30** and `_a8` **30/30**; `A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp:188` carries it with `:187 BYPASS 0 0 0` (not bypassed). Control: same 30 files, **0** hits for `ZZZ_not_a_real_plugin`. **The measurement is confirmed and the cause is refuted** — anyone picking this up must not "re-add Halo" |
| S13 | **Stage 4** — **12-channel WAV acceptance test** (the plan's own R2) | **IMPOSSIBLE-ON-HARDWARE, resolved negative** | `EAudioSpeakers` ends at `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`, restated `ini:612-613`); `ini:620` asserts `MaxChannels=8`; `log:2446` "audio mixer requested num channels: **2**, Wasapi render stream hardware supports num channels: **2**"; `log:2453` `Output buffers initialized: Frames=1024, Channels=2`. **Engine ceiling 8, hardware endpoint 2.** The plan's own staged fallback ("7.1 or per-layer stereo without changing the parameter contract") is the shipped answer |
| S14 | **Stage 4** — import the beds | **OPEN / not attempted** | **No multichannel stem is imported at all.** `Content\Audio` = `SFX` 49 + `Music` 12 + `MetaSound` 4 + `Reverb` 9 + `Attenuation` 4 = 78. `Audio\SFX` holds **0** wav; the 5 aggregated stems per bus were rendered and never imported. The engine plays **61 per-item** clips (49 SFX + 12 music) |
| S15 | **Stage 5** — footsteps: **25 surface×state groups × 3 variants** | **SUPERSEDED by a smaller shipped matrix** | Shipped: **18 variants over 3 surfaces** — `Footstep_Gravel_01..06`, `Footstep_MetalGrate_01..06`, `Footstep_WetConcrete_01..06`. Corroborated in-band: `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252` `registry=61 clips (generated=49 music=12), **footstep variants=18 over 3 surfaces**, one-shot pool=12, beds=3, spatial=1`. The plan wanted 5 surfaces (**puddle** and **grass** do not exist) × 5 threat states (**no per-state set exists at all**) |
| S16 | **Stage 5** — whisper grains + `Trigger Repeat (Random 4–12 s)` loop | **OPEN** | Exactly one clip: `Stinger_Whisper.uasset`. No loop, no grain set |
| S17 | **Stage 5** — stingers, 3 variants per event type | **PARTIAL** | 4 in SFX (`Stinger_Approach/Death/Jumpscare/Whisper`) + 4 in Music (`STG_Death`, `STG_Jumpscare`, `STG_Lose`, `STG_Win_Dawn`) |
| S18 | **Stage 6** — fill MetaSounds; wire threat-state broadcast | **PARTIAL — and the route changed** | The broadcast **already exists in C++**: `GNAudioDirector.h:499 MirrorThreatState(EGNThreatState InThreatState)` → `:501 SetThreatState(EGNThreatAudioState)`. What is missing is the **MetaSound** side: **0 hits** for `MS_GN_`, `/Game/Audio/MetaSound` or `SetIntParameter` anywhere in 67 source files / 65 142 lines. So §9 item 4 ("confirm the AI threat-state enum") is **DONE** — `ff6c9c1` made the ladder *observed* — and only the `SetIntParameter("InThreatState")` hop is missing |
| S19 | **Stage 6** — occlusion-behind-a-wall test (LPF engages) | **OPEN** | No such test result on disk |
| S20 | **Stage 7** — SoundMix ducking (bed −6 dB under VO); virtual-cable loopback, −18±1 LUFS-I, LRA 10–15, TP ≤ −1 | **OPEN** | No `SM_NightMix`, no loopback capture report |
| S21 | **Stage 8** — endpoint matrix | **PARTIAL / settled** | Headphones-first **shipped as the plan recommended** (`ini` Resonance spatialization + reverb; `log:2432-2433`). 7.1 endpoint: **IMPOSSIBLE-ON-HARDWARE**. Stereo fold exists as a render (`A8_*_STEREO_48k_16b.wav`) |
| S22 | §2.3 — "Decide Resonance vs Built-in … keep Resonance" | **DONE, as advised** | `ini` + `log:2432-2433` |
| S23 | §9 item 3 — "decide the ambience source strategy" | **DONE, differently** | The beds are **synthesised**, not recorded/library-sourced: `Rain_Bed_Heavy`, `Rain_Bed_Medium`, `Wind_Bed_Gusty`, `Wind_Bed_Low`, `Park_Ambience`, `Factory_RoomTone` |
| S24 | §2.3 — "offline renders are not limited by the output device" | **DONE — and correctly relied upon** | `reaper.ini:117 wasapi_nch_out=2` never blocked the renders; the 5.29 GB stem set exists |

**Plan-specific contradictions found:** S2, S12, S15 (3 outright), plus S1/S5/S6/S10/S14/S18/S21 superseded (7).

---

## 7. Q1 — Which steps are **impossible on this hardware**, and what the plan says to do instead

**Count: 9 steps.** Grouped by cause.

### 7.1 Ada/Blackwell generation gates — RTX 3070 is Ampere (5 steps)

| Step | Plan ref | What the plan says to do instead |
|---|---|---|
| **DLSS Frame Generation** (plugin path) | `nvidia` §3.3, step 0, §5.5 | §3.3 verbatim: *"NVIDIA's official requirement: Frame Generation requires GeForce RTX 40 Series and newer… RTX 3070 (Ampere) is below the floor. The task's expectation ('plugin path needs Ada+') is **confirmed**: **do not install the FG plugin, do not ship an FG menu row on this hardware profile**."* §5.5 last row: "Frame Generation — **absent by design**". ⚠ **This instruction was not followed:** `StreamlineDLSSG` is installed, `ini:536 r.Streamline.DLSSG.Enable=1` and `ini:543 FramesToGenerate=2` are written, and `GNGameUserSettings.h:562-572` adds a full `EGN_DLSSGMode` enum. **What shipped instead is better than the plan:** the row is gated at runtime by `IsDLSSGSupported()` rather than deleted, so the same menu serves an Ada/Blackwell machine. The engine's own refusal: `log:2536` `eErrorNoSupportedAdapterFound` |
| **Multi Frame Generation** (driver-level) | `nvidia` §3.4 | §3.4 verbatim: "MFG = RTX 50 Series (Blackwell) exclusive at DLSS 4 launch… **Honest local recheck (2 min, part of step 0)**… **Do not use registry hacks / third-party mods to force it** — violates the 'shippable, honest, no dead ends' project rules." §7 step 0 made the 2-minute check a hard preflight. → **Done by a stronger instrument** (N0) |
| **Smooth Motion** (driver-level FG) | `nvidia` §3.4, §9 item 8 | Same: recheck, and "the menu ships without FG and the README documents why (AGENTS.md honesty rule for Ampere limits)". No registry hacks, no modded drivers |
| **Shader Execution Reordering (SER)** | `nvidia` §3.6 | §3.6 verbatim: "Consequence [INFERENCE]: **no SER-dependent optimizations in this project's budget; do not chase them.**" Re-confirmed this session: `log:1248 NVIDIA Shader Execution Reordering NOT supported!` |
| **LSS (Linker Speed Shader)** | `nvidia` §3.6 | Identical instruction — *"do not chase them."* Re-confirmed: `log:1250 LSS not supported on this device.` |

### 7.2 Display cannot emit HDR (2 steps, +1 split)

| Step | Plan ref | What the plan says to do instead |
|---|---|---|
| **Stage E** — HDR-off vs HDR-**on** comparison pair, VLM-gated | `hdr` §5 Stage E, §6.1 | §3: "when `IsHDRAvailable()` is false, the screen shows a single gamma/brightness check pattern instead (see §4), **sliders hidden, HDR toggle disabled** with tooltip 'Windows HDR is off or this display doesn't support HDR.'" §6.1: "Monitor HDR capability unknown… mitigated by `SupportsHDRDisplayOutput()` gating + **SDR path**." → **Shipped, and better than the plan's gate:** `IsHDRDisplayCapable()`/`IsHDRActive()`/`ApplySDRFallback()` (`h:789`/`:769`/`:865`), because `IsHDRAvailable()` turned out to be always-true on Windows (H3). `AGENTS.md` §4: the screen now tells the player it is calibrating in SDR |
| **Stage F (physical half)** — peak-white validated against a real display | `hdr` §5 Stage F | The plan's own substitute is named in §5-F: the **`.exr` render-target measurement** ("at minimum, peak-patch > paper-patch > black in the .exr numbers"). That substitute is **not** hardware-blocked and is still available (H11). What is unavailable is validating the **display's** emitted nits |
| *(split)* **Stage F (render half)** — the `.exr` capture | `hdr` §5 Stage F | **Not** impossible. `FScreenshotRequest::RequestScreenshot(…, bHdrScreenshot=true)` was simply never written; 0 `.exr` on disk |

### 7.3 Engine and endpoint channel ceilings — 12 channels cannot be routed (2 steps)

| Step | Plan ref | What the plan says to do instead |
|---|---|---|
| **Stage 4** — 12-channel (7.1.4) WAV import / channel-mapping acceptance test | `audio` §5 Stage 4, §8 **R2** | The plan anticipated exactly this and pre-wrote the fallback: *"**12-channel WAV acceptance test** (the [UNCITED] risk): if 12-ch import/channel-mapping fails in 5.8, **fall back to 7.1 or per-layer stereo without changing the parameter contract**"*, and "a documented decision + evidence line for whichever layout ships". Shipped decision: `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`), `ini:620 MaxChannels=8`, endpoint 2ch. → **Stereo, per-layer** |
| **Stage 8** — 7.1 speaker endpoint in the matrix | `audio` §5 Stage 8, §2.3 | §2.3 pre-wrote three realistic paths: (a) "Windows Spatial Sound (Dolby Atmos for Home Theater / Windows Sonic) decoding a height bed over HDMI to an AVR", (b) "an Atmos-capable middleware/plugin route", (c) "12 discrete outputs via a multichannel interface" — and states the current endpoint is `S/PDIF Out (AAF Family DCH Audio)` at 2 channels. §2.3 also pre-wrote the real instruction: "**ship headphones-first**". Resonance binaural is what shipped (`log:2432`) |

**Note on a plan claim that was right and is worth preserving:** the audio plan §2.3 states
*"offline renders are not limited by the output device"* and then relies on it. That is correct, and
it is why the 5.29 GB / 30-project stem set exists despite a 2-channel endpoint.

---

## 8. Q2 — Which steps assert something the measured state now contradicts

Ordered by how much damage the contradiction would do if quoted.

| # | Plan claim | Measured reality | Verdict |
|---|---|---|---|
| **1** | `audio` §5 Stage 1 / §8 R1: *"`AudioMaxChannels=8` **bottlenecks** concurrent voices against `MaxChannels=96`… raise to **96**"* and R1 "*likely throttles the simultaneous-voice mix*" | `ini:26 AudioMaxChannels=32`; `log:2429 Max Channels (voices): 32`. `EAudioSpeakers` ends at `SPEAKER_Count = 8`; `MaxChannels=96` was "aspirational and unroutable" (`ini:606-620`) | **REFUTED, and it is a voice cap, not a speaker count.** `AGENTS.md` §4: the fix is "a misunderstanding to be **removed, not applied**". Quoting this step would make an agent edit config to a value the engine cannot route |
| **2** | `sfx_714_channels` diagnosis (the plan's downstream premise, §5 Stage 3): *"`_a8` **all 20 SFX projects lost that instance entirely**"* | Halo Upmix VST instance present in `_a8` **30/30**, `_a6` **30/30**; `A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp:188` with `:187 BYPASS 0 0 0` | **Measurement confirmed, cause refuted.** The fix was a restoration of *signal*, not of a *plugin*. Acting on the stated cause would waste a lane |
| **3** | `hdr` §2 + §3: *"`IsHDRAvailable()` = `SupportsHDRDisplayOutput()`"* as the capability gate | Hard-coded `true` on Windows (`h:736-737`); three predicates now exist instead | **REFUTED, corrected in code with the reason written down.** Anyone re-reading §2 would rebuild the wrong gate |
| **4** | `hdr` §3 Panel 2: *"Peak brightness (slider **300–4000 nits**, default 1000, preset stops 400/600/1000/1400/2000)"* | `h:1573-1597`: the output-device enum's only PQ values are 1000 and 2000; a 4000-nit setting "is a label on a frame the renderer cannot encode". Shipped clamp **1000–2000** | **REFUTED, corrected in code** |
| **5** | `rt` §8: *"**Lumen HW RT active: CONFIRMED** (config + live value **1**)"* | `r.Lumen.HardwareRayTracing=True` **removed** from `[SystemSettings]` 26-09 (`ini:121`); now a runtime write at `GNGameUserSettings.cpp:1216`/`:1223`; **no boot `Set CVar` line exists** (control: 401 such lines, none names it) | **`UNVERIFIED` today.** The claim was a `SearchCVars` read, not a log line — exactly the citation class `AGENTS.md` §2.4 retires |
| **6** | `rt` §8: *"Stability: **STRONG** — 17-hour continuous editor session… **ZERO crash signatures of any class**"* | 2 `GPUCrash` bundles, byte-identical `MMU Fault Error` / `vertex_02` fingerprint, driver-originated. `Saved\Crashes` now holds **57** directories | **SUPERSEDED.** True for its window; false as a statement about the machine. `AGENTS.md` §4's "15 crash bundles" is also stale — **count them, inherit neither number** |
| **7** | `rt` §8: *"**Not a blocker** — goal outcome 2 requires **user-selectable PT** via settings menu"* | `r.PathTracing=False` is a documented **project decision**; `IsPathTracingAvailable()` exists to grey the row "instead of lying about it" | **REQUIREMENT DROPPED.** The PT frame (R8) is not open work; it is a rejected feature |
| **8** | All five plans: **driver 616.92 (2026-09-04)** | Measured: `Win32_PnPSignedDriver` → `NVIDIA GeForce RTX 3070`, `DriverVersion 32.0.16.1714`, `DriverDate 2026-09-17` | **STALE in every plan.** `gpu_crash_rt_stability_audit.md` §11 already flags the consequence: the 17 h known-good baseline is **on a driver that is no longer installed and has never been reproduced on the current one** |
| **9** | `nvidia` §5.3: *"**Change:** `r.Streamline.Reflex.Enable=1` → **0** (or remove)… Keep Reflex single-sourced on the Epic plugin"* | Reflex is single-sourced through **StreamlineReflex** with `t.Streamline.Reflex.Enable=1` / `.Mode=1` (`ini:577-578`); `r.Streamline.*` is not even this install's namespace | **INVERTED.** The plan's instinct (single-source Reflex) was right; the plugin it chose was wrong |
| **10** | `nvidia` §5.3: *"Add `[/Script/Reflex.ReflexSettings]`… `ReflexMode=EnabledPlusBoost`"* | Never added. The section does not exist; `r.Streamline.Reflex.Mode=1` is used instead | **SUPERSEDED** |
| **11** | `nvidia` §5.3: *"`r.AntiAliasingMethod=4` (TSR) stays the **default**"* | Persisted `AAMode=DLSSQuality` (`GameUserSettings.ini:42`); `h:1074-1076` says TSR is the *guaranteed-everywhere* upscaler, i.e. the fallback | **SUPERSEDED** — and there is a live code-vs-ini divergence (`h:1080` default is TSR) |
| **12** | `nvidia` §5.2-3: *"`EGN_DenoiserMode`… exec remains `r.Streamline.DLSSRR.Enable` 1/0"* | `h:442-443` names it "one of the project's **dead cvars**"; real cvar is `r.NGX.DLSS.DenoiserMode` | **SUPERSEDED** |
| **13** | `audio` §5 Stage 5: *"Footstep group matrix… **25 groups** (5 surfaces × 5 states), deliver ≥3 variants each"* | **18 variants over 3 surfaces** (`log …3252`). `puddle`/`grass` absent; **no per-threat-state set exists** | **SUPERSEDED by a smaller matrix.** `InThreatState` currently drives nothing that exists on disk |
| **14** | `aaa` §3 C2: *"Mesh already has **14 geometric holes**"* | No measurement on disk | **`UNVERIFIED`** — and C4's own "≥14 holes visible" gate would have caught a mismatch |
| **15** | `aaa` §3 E1: *"Author `T_EyeMask_4K` from the existing GN_Face 4K texture"* | The mask exists but the **import** is wrong: 31 375 B vs the face's 12 448 667 B; the source PNG is perfect | **PREMISE REFUTED.** E1 is a re-import task, not an authoring task — a different lane, a different skill |
| **16** | `AGENTS.md` §4 audio row (not a plan, but it is the doc these plans are reconciled against): cites `NightWithGrandpa.log:3569`/`:3574` for music-bed-started and voice-played | Live log is **3 355 lines**; all 39 logs swept → **0 hits** for `started=1`/`played=1` (control: 471 for a looser pattern) | **UNVERIFIABLE as cited.** `AGENTS.md` §2.4 itself warns never to cite the live log by line — this row does exactly that |

---

## 9. Q3 — Which steps are blocked only on an already-written script

These are the cheapest remaining wins: the engineering is done, the file is on disk, and the only
thing missing is execution. Ranked by (value ÷ effort).

### 9.1 Ranked list

| Rank | Script (all verified on disk) | Size / mtime | Unblocks | What it needs | Effort |
|---|---|---|---|---|---|
| **1** | **`_staging\build\build_metasound_chooser.py`** | 53 973 B, 01-10 13:03, **1 116 lines** | `audio` **Stage 6** + the §2.2 chooser contract | **Nothing — `--preflight` runs with no editor and no UBT.** Its own header: `python … --preflight`. Then `--apply --i-have-the-editor` | **Lowest.** Preflight is pure Python. Its header states it has **never been run by an author either**, and that preflight *re-derives every engine fact from the installed source and FAILS if one has moved* |
| **2** | **`_staging\build\run_cloth_collection_author.py`** + **`GNClothCollectionAuthor.{h,cpp}`** | 7 579 B / 10 692 B + 24 259 B, 01-10 13:12–13:22 | `aaa` **§5 seq-6** (Chaos Cloth) and `audio`-adjacent hood/cloak sim | **One `GrandpaNight.Build.cs` hunk + paste 2 files into `Source\`.** Its own header names the prerequisite exactly: add `ChaosClothAsset`, `ChaosClothAssetEngine`, `UnrealEd` to `PrivateDependencyModuleNames` | **Low, but two edits + a rebuild + an editor restart.** `MODE = "DRY"` is load-bearing: `-ExecutePythonScript=` does not forward a CLI flag, so the command carries none |
| **3** | **`_staging\build\GNClothAssetTests.cpp`** | 24 996 B, 01-10 13:21 | Test coverage for #2 | Lands with #2 (same Build.cs hunk) | Fold into #2 |
| **4** | *(not blocked — corrected)* `gen_cloak_cloth_sim_2026.py` | 34 862 B, 01-10 13:12 | — | **Already ran, exit 0.** `chaos_cloth_2026-10-01.md` states it plainly, and I verified the outputs on disk: `_staging\geo\GN_CloakCloth_sim.fbx` **667 143 B** + `GN_CloakCloth_sim.pin.json` **606 737 B**, both 01-10 13:27 | **Already DONE** |
| **5** | *(not blocked — corrected)* `capture_eyes_gate.py` | 127 660 B, 01-10 17:19 | Level evidence | **Already ran** with `MODE = "REAL"` — 16 shots, 4 levels × 4 poses, 01-10 (`Research\evidence\eyes_gate_2026-10-01.md`) | **Already DONE** |

### 9.2 Two corrections to the brief's premise

The brief lists four cloth files as "exists, unexecuted". Measured:

- `gen_cloak_cloth_sim_2026.py` — **HAS RUN.** `chaos_cloth_2026-10-01.md` records "FBX generator -
  **ran, exit 0**", and both output files exist with a 13:27 mtime, 15 minutes after the script's
  13:12 write. Only the **engine-side** half (`GNClothCollectionAuthor.cpp` "**never built**",
  `GNClothAssetTests.cpp` "**never compiled**", `run_cloth_collection_author.py` "not executed")
  is genuinely unrun.
- The brief's characterisation of the MetaSound script as blocked is right, but for a sharper reason:
  it is blocked on **nothing but its own invocation**, and its preflight half is explicitly designed
  to run with no editor, no UBT and no shared-resource contention — which is the single most
  contended resource in this project (`AGENTS.md` §2.3, §2.5 item 5).

### 9.3 What the engine-side cloth status actually is

Worth stating because it sizes rank #2 correctly. I scanned the two relevant packages:

```
GN_Grandpa.uasset   ClothAsset=0  ChaosCloth=0  ClothingAsset=0  ClothBindings=0
BP_Threat.uasset    ClothAsset=0  ChaosCloth=0  ClothingAsset=0  ClothBindings=0
```

and there is **no** collection / garment / cloak asset anywhere under `Content\`. The three
`ChaosClothAsset*` plugins **are** enabled in `.uproject`. So the chain is: sim sheet authored →
collection asset never created → never assigned. Ranks #2 and #3 are the whole remaining gap.

---

## 10. One shared defect across all five plans

**Every one of the five plans carries a stale hardware/driver line, and three of them carry a stale
engine version.** This is a single class of error, not five coincidences:

| Fact | What all five plans say | Measured 2026-10-02 |
|---|---|---|
| GPU driver | `616.92 (9-4-2026)` — identical string in `rt_evidence` §1.3, `nvidia` §1.3, `hdr` §0/V3 | `Win32_PnPSignedDriver` → **`32.0.16.1714`, date 2026-09-17** |
| Engine | `hdr` §0/V2 `UE 5.8.2, CL 56702186`; `nvidia` header `UE 5.8.2 (++UE5+Release-5.8-CL-56702186)` | `Build.version` → **`5.8.3`, CL `58210709`**, corroborated in-band by `log:2414 AppVersion = 5.8.3-58210709+++UE5+Release-5.8` |
| Driver consequence | — | `gpu_crash_rt_stability_audit.md` §11 already names it: the 17 h RT-on known-good baseline is on a driver **that is no longer installed** and has **never been reproduced on the current one** |

The generalisation for the plans as a class: they are **proposals dated 2026-09-15 that recorded a
hardware and engine snapshot correctly *for that day***, and two of their snapshot facts have since
moved underneath them. Every citation of the form "the log says X" in these files is also subject to
the rotation hazard `AGENTS.md` §2.4 documents — `NightWithGrandpa.log` is **3 355 lines** today and
was **6 406 lines** when `rt_evidence` §5 measured it, so its §5 line numbers (`:1145`, `:1159`,
`:613-615`) are all past EOF.

---

## 11. `UNVERIFIED` register — what this audit could **not** settle

Each item names the action that closes it. None is asserted anywhere above.

| # | Item | Closing action |
|---|---|---|
| 1 | Whether `r.Lumen.HardwareRayTracing` is **actually 1 right now**. The plan claimed it (R3); there is no boot `Set CVar` line and the editor was not running a settings apply in the live log (control: 401 `Set CVar` lines, none names it) | One PIE with `ApplyGraphicsSettings()`, then read the cvar. Do not inherit §8's `SearchCVars` figure |
| 2 | Whether the 4 `ATT_GN_*` attenuation assets are referenced from the MetaSounds/SoundWaves or are **orphaned**. No `ATT_GN_*` string appears in any `.umap` | Read one `MS_GN_Footstep` asset's attenuation reference, or grep the `Content\Audio` `.uasset` bodies for the names |
| 3 | Whether the 61 imported clips carry the plan's §2.5 loudness targets. `reaper_render_status` measures the stems; nothing measures the imported assets | Loudness pass over `Content\Audio\SFX` + `Music` |
| 4 | The NVIDIA DLSS plugin's **provenance SHA**. `nvidia` step 1 asked for it; the install came from the Epic Marketplace, so no commit exists to record | Record `MarketplaceURL` + `VersionName 8.8.0-NGX310.9.1` + install date as the provenance record instead of a SHA, and say so in the doc |
| 5 | Whether the 44 voice lines meet **−20±1 LUFS-S / ≤ −10 dBTP** (S7) and the **0.05 s duration sync** (S8) | One pass over `Audio\Voice\*.wav` + `subtitles.json` |
| 6 | Whether any of the 5 STAGES in the nvidia plan's eyes gates (N10, N12, N13) ever ran under the **current** binaries. `BUILD_REPORT.md:733` item 5 flags the 9 h gap | One PIE session with DLSS + RR + Reflex + RT on the current DLL |
| 7 | Whether `aaa` §6's CC0 assets were ever downloaded (A15). The whole table is `[UNCITED]` and no SHA256 log exists | Either download per the §6 recipe, or mark the rows permanently `[UNCITED]` and bake procedurally |
| 8 | Whether the **whisper jaw interior** work exists anywhere outside these five plans (A18). The plan has no step for it | Ask the owner what the item is, then either scope it or close it |
| 9 | Whether the 5 RR / SR on-disk renders of `A8fix_2026-09-30` were **imported** (S14). I proved `Content\Audio` contains 61 per-item clips and 0 stems; the fix's 5 aggregates appear nowhere in `Content\` | One import pass, or a decision that per-item clips are the shipping form |
| 10 | The **actual** cause of the SFX 12-ch silent rear channels. The published diagnosis is refuted (S12) and the signal was fixed on 30-09, but **why** it was silent on 29-09 is still unexplained | Re-open one `_a8` SFX project and read the Halo Upmix parameter block + the track's height-channel routing. Do **not** start by "re-adding Halo" |

---

## 12. Bottom line

- **`aaa_detail_execution_plan.md` is furthest from done** — 1 of 14 steps closed, and the one that
  closed is a *rule held* (no third-party skin textures), not a deliverable. Every one of its four
  material passes produced none of its named artefacts, and two of its steps (the eye mask, the
  whisper jaw interior) are mis-scoped relative to what the objective actually asks for.
- **9 steps are impossible on this hardware**: 5 Ada/Blackwell generation gates, 2 display-HDR gates,
  2 channel-ceiling gates. Every one of them has a pre-written fallback **in the plan that proposed
  it** — that is the single strongest quality signal in this whole document set. Three of the five
  NVIDIA gates were nonetheless *not* followed as written; in all three cases the shipped solution is
  better than the instruction, because the code gates at runtime instead of deleting features.
- **The cheapest remaining wins, ranked**, are all blocked on one already-written script:
  1. `build_metasound_chooser.py --preflight` — **needs nothing**, not even the editor
  2. `run_cloth_collection_author.py` — needs one `Build.cs` hunk + 2 pasted files
  3. `GNClothAssetTests.cpp` — rides along with #2
- **The single most valuable thing this audit found** is not a status: it is that the published
  7.1.4 diagnosis (`sfx_714_channels_2026-09-30.md` §0 — "all 20 SFX projects lost that instance
  entirely") is **refuted by a direct file read**, while its measurement is confirmed. The Halo
  Upmix instance is present and un-bypassed in all 30 `_a8` projects. Anyone acting on the stated
  cause will waste a lane; anyone acting on the confirmed measurement will not.
