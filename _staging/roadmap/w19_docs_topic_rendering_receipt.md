# w19 docs lane — `docs/topic/rendering-and-dlss.md` truth pass

**Date:** 2026-12-09 · **Lane:** docs-topic-rendering · **Scope:** read-only plus one owned file.
**File:** `E:\GNight\docs\topic\rendering-and-dlss.md` (rewritten in place, 287 → **519** lines,
`wc -l` after the final edit).
**No editor, no UBT, no MCP, no commit.** Every fact below was read from a file this session.

> ⚠ **The worktree was being edited concurrently during this pass** (`GNMenuSystem.cpp`,
> `GNMenuWidget.cpp` mtime 02:15; `GrandpaNightGameMode.cpp` mtime 23:07). Line numbers are a
> snapshot; the document phrases pointers with the symbol name primary so a move is re-locatable.

---

## 1. Brief item 1 — owner ruling #5, SM6-only

| | |
|---|---|
| **Claim** | The Low target (i5-12100F + GTX 1080) is a dead end because the project cooks SM6-only, and the decision "change the minimum spec" was LO's, not an agent's. |
| **Old** | `rendering-and-dlss.md` §1.1 ended: *"**That is LO's decision, not an agent's.**"* — an open decision on a retired GPU. |
| **New** | §1.1 records the ruling as made: **"Accept SM6-only. The 1080 is retired from supported targets; no SM5 cook."** (owner ruling #5, 2026-12-08). The target table's Low row is marked ⛔ RETIRED 2026-12-08 with the SM6-without-RT floor (`sg.*@0`) kept for GTX 1660 / RTX 2050 class. `sg.*@0` is retained, not deleted. |
| **Evidence** | `_staging/roadmap/owner_rulings_2026-12-08.md:13` (row 5), read this session. Shader-format proof unchanged and re-read: `Config/DefaultEngine.ini:16-19` (`+D3D12TargetedShaderFormats=PCD3D_SM6`, `-D3D11TargetedShaderFormats=PCD3D_SM5`). |

---

## 2. Brief item 2 — DLSS preset L: refuted claim, fix, receipt

| | |
|---|---|
| **Claim** | "DLSS SR is not on preset L; all preserved observations read `Default(0)` because `GNGameUserSettings.cpp` wrote 0 over the ini's 12; the preset is NOW applied; verify the receipt before quoting." |
| **Old** | §2's retraction block said preset L "had never been observed" and cited `log:3643` — a line in a log instance that has since rotated away. |
| **New** | §2 keeps the retraction **as a retraction** with its measured counts (389 `NGXDLSSPreset=` lines, all `Default(0)`, only 4 `Preset L(12)` lines and all four in 10/03 logs; the brief's 239 is the narrower scope — different units, not a contradiction), records the cause (the class wrote `0` over the ini's `12`), records the fix (`2249ad2`), and carries the verified receipt line verbatim. It also states explicitly that the **RR half (`Preset F(6)`) was never part of the defect** and is proven 38/38 — the retraction must not be carried onto it. |
| **Evidence** | `_staging/dlss_game_preset12.log:2534` read this session, verbatim: `Creating NGX DLSS Feature SrcRect=[0x0->1280x720], DestRect=[0x0->1280x720], ScaleX=1.000000, ScaleY=1.000000, NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), … DenoiseMode=DLSSRR`. File is 2,735 lines, `Log file open, 10/03/26 03:09:35`. `git show --stat 2249ad2` lists this log itself among the commit's files. |

---

## 3. Brief item 3 — HDR: calibration reachable, EDID measured

| | |
|---|---|
| **Claim** | The calibration screen exists and is reachable (locate callers fresh, do not inherit ROADMAP pointers); `r.AllowHDR` is `ECVF_ReadOnly` default 0; both attached displays are measured SDR-only. |
| **Old** | §4.1 heading read **"EXISTS and RENDERS — and is UNREACHABLE"**, and its body asserted `SetCalibrationWidgetClass` has zero callers repo-wide, via a `grep '\.Action ='` instrument that cannot match an `AddRow(Action, Band)` call. §4.2 carried the EDID capability question as `UNVERIFIED` and had the two display identities reversed. |
| **New** | §4.1 heading is **"✅ The calibration screen EXISTS, RENDERS, and IS REACHABLE"**, with a four-row caller table (registration → row → dispatch → definitions) measured this session. The false zero is preserved as a **retraction with its broken instrument named** (the same class as `AGENTS.md` §6 item 3). The section still records what is genuinely open: the SDR text has no player-facing receipt, and `r.AllowHDR`'s `ECVF_ReadOnly` 0 leaves the HDR branch with zero runtime coverage. §4.2 is rewritten as settled: **neither display is HDR-capable** (no CEA-861 extended tag 0x06 in either 256-byte EDID, `highDynamicRangeSupported=0`, `activeColorMode=0 (SDR)`, SDR white 80.00 nits on both), with the display identities corrected — **DISPLAY1 = ACR KG271** (DP, 1080p144), **DISPLAY2 = GSM LG TV** (HDMI, 1080p60). |
| **Evidence** | Callers re-measured this session: `GrandpaNightGameMode.cpp:902` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass())`; `GNMenuWidget.cpp:3049` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)`; `GNMenuSystem.cpp:1240-1243` `case EGNMenuAction::NitsCalibration: … OpenNitsCalibration();`; `GNMenuSystem.cpp:1591` setter definition, `:1598` `OpenNitsCalibration()`. HDR: `_staging/roadmap/hdr_edid_receipt.md` read in full. `r.AllowHDR` state: `Config/DefaultEngine.ini:407-415` (the read-only refusal in the boot log). |

---

## 4. Brief item 4 — render gates (V5.5)

| | |
|---|---|
| **Claim** | Add the V5.5 render-gate status: menu/settings/loading/HUD/calibration; w12 fixed the loading pool to 2.50:1 and the menu probe was an INSTRUMENT defect; keep the auto-exposure single-frame caveat. |
| **Old** | The file had **no render-gate section at all**. Ingestion of a render verdict was scattered across §4.1 (calibration) and a one-line note, and the w12 fix was only in `AGENTS.md`. |
| **New** | New **§5** with four subsections: **5.1** the two former RHI reds — loading (one real product shortfall 1.72→2.50:1 plus a stale one-cluster rule and a mis-calibrated rain band) and menu (`RendersPixels` was INSTRUMENT; the bar was drawn at x=72..74 all along; the root cause is a `UWidget`/`SWidget` `TWeakPtr` lifetime bug in the probe, no product change); **5.2** the w18 E2 wave — front-end 4/4 with `scroll_proof=True` and HUD 4/4, with the loading screen explicitly marked **captured but NOT judged** and the window-frame capture route recorded as an instrument limitation; **5.3** V5.5 proper (materials eyes gate) **not run** — after-only by necessity, no before/after captures. The three gate questions (renders / leaveable / readable) are stated as the criterion, and **§7** keeps the auto-exposure single-frame caveat with a forward link. |
| **Evidence** | `_staging/roadmap/render_fail_diagnosis.md` and `_staging/roadmap/w12_render_fix_receipt.md` read in full. Log lines verified directly this session: `_staging/testrun_renderfix3_rhi.log.copy:7930` `Result={Success} Name={RendersWithMeasuredContrast}`, `:7948` `loading: pool peak 2.50:1 inside GNLoadingPoolRect (asked for >= 2.40:1 and < 3.00:1), outermost ring 1.07:1, 156400 px drawn below 3:1 inside the rect of 50000`, `:8179` `Result={Success} Name={RendersPixels}`. Sabotage: `_staging/testrun_sab1_rhi.log.copy:7952` `pool peak 1.63:1`, `:7953` the red assertion. w18: `_staging/roadmap/w18/logs/w18_e2_frames_20261209-004806Z.log.copy:4707` `UMG front-end=4/4 (scroll_proof=True) hud=4/4`, `:4716` `W18 E2 VERDICT: PASS`; `_staging/roadmap/w18/w18_wave_receipt.md` §E2; `_staging/roadmap/materials/README.md:209-214`; `_staging/roadmap/w17_materials_receipt.md` §7 item 1 (the eyes gate; ⚠ its §5 is the *slot* gate — the two were confused in the first draft of the rewrite and corrected here); `_staging/roadmap/w18_editor_wave_brief.md:97`, `:151`. |

---

## 5. Brief item 5 — GPU crash signature and the RT soak

| | |
|---|---|
| **Claim** | Keep the decoded crash signature (GPU null-VA write, one code path, driver 616.92) and the arm-1 soak (4/4 nights, ~24.3 min GPU-active, 0 `RHIInterrupt`). |
| **Old** | The file mentioned the crash in two lines, had no kept signature table, no dump-field list, and no soak scope statement. |
| **New** | New **§6**, two subsections. **6.1** the signature as a table (D3D12, **616.92**, `Error_DMA_PageFault`, **Write**, **Graphics Processing Cluster**, failed-to-translate, **GPU VA 0**, engine reset true / adapter reset false, GA104-A), with the interpretation (a null-pointer write on the GPU; two identical dumps 23 min apart = one code path, not flakiness) and the driver-moved caveat (**616.92 dumps vs 617.14 dev box today**, so a clean run is evidence about 617.14). **6.2** arm 1 with its three scope limits, including the newly found one below. |
| **Evidence** | `Research/gpu_crash_decode_2026-10-01.md` and `Research/rt_soak_arm1_2026-10-02.md`, both read in full. Dev-box driver: `_staging/dlss_game_preset12.log:541` `Driver Version 617.14 (internal 32.0.16.1714)`. Crash population census: `docs/ROADMAP.md` §6.5 GAP-13 / `_staging/roadmap/ensure_triage_2026-12-08.md` (84 bundles / 58 GUIDs, 81 Ensure / 2 Crash / 1 OutOfMemory / 0 Assert / 0 GPUCrash, all 5.8.4). |

### ⛔ New finding this pass, not in the brief — the arm-1 soak ran with RT scene build OFF

Recorded in §6.2 limit 3. The soak's own heading is "RT requested and log-verified", and the boot
line `Ray tracing is enabled (dynamic)` does **not** prove a built RT scene — it reports the
requested mode, not scene existence or `BuildMode`. Measured this session:

- `Config/DefaultScalability.ini:256` `r.RayTracing.Scene.BuildMode=0` inside
  `[GlobalIlluminationQuality@2]` (section starts `:211`); `@0`/`@1` also 0 (`:162-164`, `:206`);
  `@3` = 1 (`:305`).
- The Reference tier maps to level 2 (`GNGameUserSettings.cpp:2092-2099`).
- The class now writes that cvar from `bNeedsHW` (`GNGameUserSettings.cpp:2024-2064`, landed at
  HEAD) — but the arm-1 soak predates it, and **no post-fix RT soak exists**.

**Consequence stated in the doc:** arm 1 certifies the bindless/RHI path under a non-RT-scene
configuration, not sustained RT scene construction. Arms 2/3 remain unwarranted (they only earn
their keep if arm 1 faults); the missing receipt is a post-`BuildMode`-fix soak.

---

## 6. Brief item 6 — what was preserved (feature table, TSR reasoning, cvar traps, retractions)

| | |
|---|---|
| **Claim** | Keep the feature-by-feature NVIDIA verdicts, the TSR-vs-DLSS reasoning and the cvar-precedence traps; only re-point and re-date what changed; preserve retractions. |
| **Old** | §2 anchored all 15 rows to `Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log`, a file that **is no longer on disk** (checked this session). §2.3 described the precedence trap correctly but ended on "exactly three honest options … choosing DLSS in the menu will not work", which the landed fix supersedes. §2.4 carried `:130`/`:146`/`:149`. |
| **New** | §2 re-anchored to **`_staging/dlss_game_preset12.log`** with a 30-line verbatim block, and the dead-anchor fact written into the section header as a warning of the same class the project keeps recording ("a preserved log is only preserved while it exists"). §2.3 keeps the precedence table and the *silent loss* mechanism as the lesson, then records the resolution that landed: `ECVF_SetByCode` (0x0E) writes gated on persisted ownership (`bGNDLSSSurfaceOwned` / `GNDLSSOwnershipSchema`), with the ini left untouched on purpose. §2.4 re-pointed to `:140` (removal note), `:156`/`:159` (retry excerpts), plus the 5.9 correction at `:422-426` (engine default 1; nothing in the ini decides the pre-settings value). §2.2's `deferred - dummy variable created` retraction is preserved and **extended**: it now also names `Research/SCALABILITY_TIERS.md:275-282` as still carrying the retracted rule (out of this lane's edit scope — recorded, not edited). All retraction blocks survive as retractions. |
| **Evidence** | `_staging/dlss_game_preset12.log` read line by line this session (`:529`, `:636-640`, `:645-646`, `:1239`, `:1241`, `:1384`, `:1415`, `:1569`, `:1571`, `:1573`, `:2164`, `:2165`, `:2167`, `:2314`, `:2328`, `:2329`, `:2341`, `:2351`, `:2353`, `:2355`). `Config/DefaultEngine.ini` read this session: `:16-19`, `:140`, `:156`, `:159`, `:289`, `:405-406`, `:422-426`, `:432`, `:452-462`, `:464-471`, `:505`, `:515`, `:520`, `:522-523`, `:556`, `:588-592`, `:597-598`, `:826`. `GNGameUserSettings.cpp` read: `:1161` (`GetAppliedScalabilityLevel`, declaration `GNGameUserSettings.h:1031`), `:1448-1491` (the "why 0x0E and not 0x03" block, `AAWritePriority = ECVF_SetByCode` at `:1491`), refusal quotation `:1458-1459`, non-owner branch `:1481-1489`, `:2024-2064`, `SetAAMode` `:2253-2264` (latch `:2261`, schema stamp `:2264`). ⚠ These five were re-measured by `grep -n` after a by-eye count landed 3 lines off — the exact defect this pass documents. `_staging/roadmap/ui_recount_receipt.md:51-55`, `:64-65`, `:146`. `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Public\SceneUtils.h:44-52`. Plugin manifests: `Plugins/DLSS/DLSS.uplugin`, `NIS/NIS.uplugin`, `StreamlineCore/StreamlineCore.uplugin` (all `EngineVersion 5.9.0`). `Plugins/NIS/Source/NISBlueprint/Public/NISLibrary.h:47-91`. |

---

## 7. Other corrections made in the same pass

| # | Claim | Old | New | Evidence |
|---|---|---|---|---|
| 7.1 | Dev-box driver | `616.92` | **`617.14`** (internal 32.0.16.1714), and `616.92` named as the dump driver | `_staging/dlss_game_preset12.log:541` |
| 7.2 | SM6 shader model | "SM6" | **SM 6.7, feature level 12_2**, 8017 MB dedicated VRAM | `_staging/dlss_game_preset12.log:533`, `:539`, `:540` |
| 7.3 | `GameUserSettingsClassName` line | `DefaultEngine.ini:826` unstated / earlier pointers | **`:826`** | re-read this session |
| 7.4 | NIS entry point | "`UNISLibrary` … `UNVERIFIED`" | **`NISLibrary.h:47`**, `IsNISSupported()` `:55`, `SetNISMode` `:79`, VersionName `8.8.0` | header + `NIS.uplugin` read this session |
| 7.5 | Reflex "no menu row" | greyed, no row | **WORKS** in the RHI population; greyed only under `-nullrhi` | `_staging/roadmap/ui_recount_receipt.md:55`, `:27` |
| 7.6 | Scoreboard | 14 WORKS / 1 / 4 (API-level) | **14 WORKS · 5 SILENTLY IGNORED · 1 NOT IMPLEMENTED · 2 UNVERIFIED** of 22 player-visible rows, with the different-units note | `_staging/roadmap/ui_recount_receipt.md:146` |
| 7.7 | FPS targets | open gap, no pointer | Open gap named as **GAP-12** in `docs/ROADMAP.md` §6.5 | `docs/ROADMAP.md` |
| 7.8 | Tier attribution | "boots at `sg.*@3`" asserted flatly | Kept, and tied to **GAP-15** in `docs/ROADMAP.md` §6.5 as the open attribution gap | `docs/ROADMAP.md` |
| 7.9 | `hdr_nits_ue58.md` | cited | **does not exist** (re-checked this session) — marked in the doc | filesystem |
| 7.10 | HDR plan display count | "1 attached monitor" | **two** | `hdr_edid_receipt.md` |

---

## 8. Document structure (final)

`§1` hardware targets (+1.1 ruling, 1.2 what was built, 1.3 TSR-not-DLSS) · `§2` NVIDIA stack
(+2.1 verbatim proof, 2.2 deferred-cvar retraction, 2.3 precedence + landed fix, 2.4 LightingMode)
· `§3` FPS (unmeasured) · `§4` HDR (+4.1 reachable calibration, 4.2 EDID settled) · `§5` render
gates **NEW** (+5.1 w12, 5.2 w18 E2, 5.3 V5.5 not run) · `§6` GPU crashes + soak **NEW** (+6.1
signature, 6.2 arm 1) · `§7` exposure trap (renumbered from §5).

**Cross-reference check:** only `docs/topic/horror-mechanics.md` cites `rendering-and-dlss.md §4.1`
(HDR — still §4.1) and `docs/topic/known-false-claims.md` cites §2 (NVIDIA stack — still §2). The
§5→§7 renumber is safe.

---

## 9. Verification performed on this pass (so the next reader can repeat it)

1. **Presence check of every repo path the document cites** — extracted with anchored prefixes
   (`_staging/`, `Research/`, `Config/`, `Source/`, `Plugins/`, `Saved/`) and tested with `-f`.
   **Every cited path exists.** The only two misses are the ones the document itself declares
   missing: `Research/hdr_nits_ue58.md` and
   `Saved/Logs/NightWithGrandpa-backup-2026.09.30-23.50.59.log`.
2. **Engine-source anchors re-read**, not inherited: `SWidget.cpp:1549` is the single assignment
   to `PersistentState.DesktopGeometry` (`:1172` is the read);
   `LumenHardwareRayTracingCommon.cpp:19-21` registers `r.Lumen.HardwareRayTracing` with default
   **1**; `MegaLights/MegaLightsRayTracing.cpp:148-149` registers
   `r.MegaLights.HardwareRayTracing`.
3. **Pointers measured with `grep -n`, never counted by eye.** A by-eye count of the 0x0E comment
   block landed 3 lines off (`:1488` vs the measured `:1491`); the measured values are what the
   document carries.
4. **Cross-reference sweep:** `known-false-claims.md:143` cites §2, `AGENTS.md:881` and
   `BUILD_REPORT.md:2667` cite §4 — none of the moved sections (§5→§7). No other file cites this
   document at all, so the renumber breaks nothing.
5. **`git show HEAD:…` vs worktree** on the calibration caller: HEAD `820b5bf` `:893`, worktree
   `:902` — the document names both and says which tree it means.

## 10. What this lane did NOT do

- No editor, no UBT, no MCP, no cook, no render — read + write only.
- No `git add`/`commit`/`push`.
- Nothing written outside the two owned paths.
- `Research/SCALABILITY_TIERS.md:275-282` still carries the retracted "deferred = dead cvar" rule —
  reported here and in the doc, **not edited** (Research file, outside this lane's ownership).
- The loading screen's native-`Read` verdict, the calibration screen's packaged-run receipt, the
  V5.5 materials eyes gate, a post-`BuildMode`-fix RT soak, and any FPS measurement remain **owed**
  and are marked owed, not passed.
