# Menu toggles & movement verbs — audit

**Date:** 2026-10-01 · **Mode:** READ-ONLY. No editor, no build, no file modified except this report.
**Supersedes:** the *14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED* scoreboard.
**Instrument note:** every count below is a line count over `[System.IO.File]::ReadAllLines` or a
`Get-ChildItem -Recurse` sweep — never `Select-String -AllMatches` (`.Matches` comes back empty on
a string that is genuinely present), never `Measure-Object -Line` (skips blanks). Two of my own
sweeps used a non-recursive `Runtime\**\*.cpp` glob and returned a false zero; both are corrected
in place below, and the corrections are left visible rather than quietly replaced.

---

## 0. Headline

| | |
|---|---|
| Menu toggles that exist | **17** (14 `EGNSettingKind` + 3 `EGNScalarKind`) — *not* 19 |
| WORKS on this machine | **12** |
| SILENTLY IGNORED | **0** — the old "1" no longer exists; every refusal is now logged *and* surfaced |
| WRITES NOTHING HERE, honestly greyed | **5** (1 Frame-Gen, 4 HDR) |
| Features objectives #2/#3/#5 name that have **no row at all** | **5** (Path Tracing option, Nanite, Reflex, Master Loudness, Audio Quality) |
| `BindAction` calls, counted from source | **11** (12 lines match the token; one is a comment) |
| Input actions created | **8** |
| Peek bound to a key | **NO** — and there is no in-game Controls screen to list it in either |
| Tests that assert any key binding | **0** |

---

## 1. The `BindAction` count, counted myself

`GNCharacter.cpp`, `SetupPlayerInputComponent`, lines 633–645:

```
633  Move        Triggered
634  Look        Triggered
635  Flashlight  Started
636  Listen      Started
637  Listen      Completed
638  Crouch      Started
639  Sprint      Started
640  Sprint      Completed
641  Jump        Started
642  Jump        Completed
645  Menu        Started      (Esc; lines 643-644 are a comment, not calls)
```

**11 calls, 11 real.** A naive `grep BindAction` returns **12** because `GNCharacter.cpp:143` is the
comment `//     -> SetupPlayerInputComponent   <-- BindAction() calls happen here`. The inherited
figure of 11 is correct.

Eight actions are created in the constructor, not `BeginPlay` —
`GNCharacter.cpp:181-187` (`Move Look Flashlight Listen Crouch Sprint Jump`) plus `:214` (`Menu`).
Keys are mapped at `:193-215`: WASD+Arrows, `Mouse2D/X/Y`, **F**, **LeftControl**, **C**,
**LeftShift**, **SpaceBar**, **Escape**.

> ⛔ **No test asserts any of this.** A sweep of all 20 files in `Source/GrandpaNight/Tests/` for
> `MapKey|BindAction|SetupPlayerInputComponent|DefaultMappingContext|InputMappingContext|EKeys::|GNIA_`
> returns **0 hits**. The 8 actions and 11 bindings are entirely untested. A future change that
> deleted `IMC->MapKey(SprintAction, EKeys::LeftShift)` would not fail one test.

---

## 2. The menu surface, and the runtime receipt for it

`EGNSettingKind` (`GNMenuSystem.h:194-223`) has **14** members; `EGNScalarKind`
(`GNMenuSystem.h:228-235`) has **3**. The page is built from those two arrays at
`GNMenuSystem.cpp:1138-1151` and `:1159-1161`, and `CommitRow` (`:1516-1632`) has exactly 14 cases
plus `SetScalar` (`:1701-1759`) exactly 3. **17 total.**

The rendered page was captured at runtime, in a test log, with the labels and their blockers:

`_staging\testrun_levels_rhi.log:5851`
> `18 rows produced 18 distinct labels: Display Mode | Resolution | Resolution Scale | VSync |
> Frame Rate Limit | Quality Tier | Hardware Ray Tracing (composite) | Global Illumination |
> Reflections | Shadows | Anti-Aliasing / Upscaling | DLSS Ray Reconstruction | DLSS Frame
> Generation  (Not available on this hardware) | HDR Output  (Not active on this display) | HDR
> Paper White (nits)  (Not active on this display) | HDR Peak Brightness (nits)  (Not active on
> this display) | HDR UI Level  (Not active on this display) | Back`

**17 settings + `Back` = 18.** The old scoreboard's 19 cannot be reconstructed from either enum, the
builder, the commit switch, or the rendered page. Treat 17 as the surface.

There is **no Controls screen**: `EGNMenuScreen` (`GNMenuSystem.h:120-129`) is exactly
`Closed, MainMenu, PauseMenu, Settings`. So the controls table lives in `README.md:1046-1107` only.

---

## 3. The scoreboard, rebuilt

"Writes a real value" means a cvar that (a) is not `ECVF_ReadOnly` and (b) is read by the renderer.
Read-only status was checked against **engine source**, which is present on this machine at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` — so the project's "UNVERIFIED, engine source absent"
caveats on these cvars can now be closed.

### 3a. The 12 that work

| # | Row | Writes | Verdict |
|---|---|---|---|
| 1 | Display Mode | `SetFullscreenMode` → `GameUserSettings.cpp:122` → `ApplyResolutionSettings:563` → `RequestResolutionChange:579` | **WORKS** |
| 2 | Resolution | `GameUserSettings.cpp:95` → same path | **WORKS** |
| 3 | Resolution Scale | `GameUserSettings.cpp:992` sets `ScalabilityQuality.ResolutionQuality` → `ApplyNonResolutionSettings:545` `Scalability::SetQualityLevels` | **WORKS** |
| 4 | VSync | `GameUserSettings.cpp:199` → `ApplyNonResolutionSettings:528-530` writes `r.VSync` | **WORKS** — the engine skips that write **only** if `[SystemSettings] r.Vsync` exists in the ini, and it does not: a section-aware sweep of all six `Config/*.ini` — 2 424 lines total, per-file counts printed as the positive control (`DefaultDeviceProfiles` 443, `DefaultEditor` 6, `DefaultEngine` 864, `DefaultGame` 11, `DefaultInput` 92, `DefaultScalability` 1 008) — finds no `r.VSync` line in any of them |
| 5 | Frame Rate Limit | `GameUserSettings.cpp:956` is a bare field write; `ApplyNonResolutionSettings:537` `SetFrameRateLimitCVar` is what reaches the cvar | **WORKS** |
| 6 | Quality Tier | `GNMenuSystem.cpp:1559` → `ApplyQualityTier` (`GNGameUserSettings.cpp:1362+`) → `sg.*` levels, the RT set, `r.Streaming.PoolSize:1482` | **WORKS** |
| 7 | **Hardware Ray Tracing** | `GNMenuSystem.cpp:1562-1575` sets GI+Reflections+Shadows to the RT triple → `GNGameUserSettings.cpp:1210-1218`, `:1246-1259`, `:1278-1289` write `r.DynamicGlobalIlluminationMethod`, `r.Lumen.HardwareRayTracing`, `r.Lumen.Reflections.Allow`, `r.Lumen.Reflections.HardwareRayTracing`, `r.ReflectionMethod`, `r.Shadow.Virtual.Enable`, `r.RayTracing.Shadows` | **WORKS** — all seven verified writable (see §4) |
| 8 | Global Illumination | `:1209-1227`; **LumenSW and LumenHW work** | **WORKS** (2 of 3 options — see §4) |
| 9 | Reflections | `:1245-1259`; ScreenSpace / Lumen / RayTraced | **WORKS** |
| 10 | Shadows | `:1278-1289`; CSM / VSM / RayTraced | **WORKS** |
| 11 | **Anti-Aliasing / Upscaling** | `GNMenuSystem.cpp:1593` → `SetAAMode` → `r.AntiAliasingMethod` (`:1182`, at priority **0x0E**) and, on a DLSS row, `r.NGX.DLSS.Enable` (`:1010`/`:1014`) + `r.NGX.DLSS.Preset` (`:1033`) | **WORKS** — the escalation to 0x0E is what beats the `[SystemSettings] r.AntiAliasingMethod=4` pin at `DefaultEngine.ini:391`; the 0x0E/0x05/0x07 values are all confirmed at `IConsoleManager.h:161/165/169/183` |
| 12 | **DLSS Ray Reconstruction** | `GNGameUserSettings.cpp:1322` writes `r.NGX.DLSS.DenoiserMode` 0/1 | **WORKS** — see §5 for the cvar-existence proof |

### 3b. The 5 that write nothing here — and say so

| # | Row | Why nothing is written | Verdict |
|---|---|---|---|
| 13 | DLSS Frame Generation | `IsFrameGenAvailable()` → `UStreamlineLibraryDLSSG::IsDLSSGSupported()` = false; the row is greyed at `GNMenuSystem.cpp:1453-1457` and `ApplyFrameGenSettings` early-returns at `:1740-1744` without writing | **INERT — BY HARDWARE, AND CORRECTLY REPORTED.** Hardware fact at `testrun_levels_rhi.log:2521` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`; `:1592` `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` with no DLSS_G. This is an RTX 3070 (`:1202`). On an FG-capable card the path is live — it calls the plugin's own `SetDLSSGMode`, not a cvar |
| 14 | HDR Output | `IsHDRDisplayCapable()` false → greyed `NotActiveOnThisDisplay` (`:1474-1478`) | **INERT HERE, CORRECTLY REPORTED** |
| 15 | HDR Paper White (nits) | `DescribeScalar:1683-1691` requires `IsHDRActive()` | **INERT HERE, CORRECTLY REPORTED** |
| 16 | HDR Peak Brightness (nits) | same | **INERT HERE, CORRECTLY REPORTED** |
| 17 | HDR UI Level | same | **INERT HERE, CORRECTLY REPORTED** |

The four HDR rows are not broken — they are unreachable because the display is in SDR, the menu
names that reason, and the engine's own gate agrees
(`testrun_levels_rhi.log:4097` `r.AllowHDR is off in this build's configuration`).

### 3c. ⛔ SILENTLY IGNORED: **zero**

`SetGNCVarInt` (`GNGameUserSettings.cpp:574-616`) writes, **reads the value back**, and on a
mismatch logs a `Warning` *and* records the name in `UnappliedCVarNames`, which
`GNMenuSystem.cpp:1624-1628` turns into a `row=… apply-did-not-take-effect` refusal. `CommitRow`
cannot report success on a write that did not land. That mechanism is the reason this bucket is
empty, and it is the correct design.

> ⚠ **But it has never run.** A sweep of **476 log files** in `_staging/` and `Saved/Logs/`:
>
> | pattern | files |
> |---|---|
> | `\[GNLog\]` | 126 ← positive control |
> | `menu state=` | 91 ← positive control |
> | `LogGNLog` | 129 ← positive control |
> | `GN settings:` (the `SetGNCVarInt` warning) | **0** |
> | `menu setting row=` (the `CommitRow` success line) | **0** |
> | `menu scalar kind=` | **0** |
>
> There is exactly **one** caller of `ApplySettings` in the whole project
> (`GNMenuSystem.cpp:1785`, inside `ApplyAndSaveSettings`), and `ApplyAndSaveSettings` is reached
> only from `CommitRow` and `SetScalar` — both of which need the player to move a row. So the
> entire settings apply path is **code-read, never runtime-exercised**. The 12 "WORKS" verdicts are
> static analysis plus cvar-existence proof, not observation.

### 3d. The 5 that objectives #2/#3/#5 name and have no row at all

| Feature | Status | Evidence |
|---|---|---|
| **Path Tracing** | Row exists, **option refused** | `r.PathTracing` is `ECVF_ReadOnly` — `PathTracing.cpp:8`, flags at `:11`. `IsPathTracingAvailable():843-851` returns `GetInt() != 0`; the ini pins it 0 (`DefaultEngine.ini:407`) and the boot log confirms `Set CVar [[r.PathTracing:0]]` (`testrun_levels_rhi.log:651`). The menu sets `Row.UnavailableIndex` (`:1382-1386`) and `SelectSetting` refuses with `option-refused-by-the-settings-class` (`:1507-1511`) |
| **Nanite** | **No row, not user-selectable** | No `EGNSettingKind` member. `r.Nanite.ProjectEnabled` is `ECVF_ReadOnly` — `Runtime/RenderCore/Private/RenderUtils.cpp:33`, flags at `:36`. It is **on** at boot (`testrun_levels_rhi.log:730` `Set CVar [[r.Nanite.ProjectEnabled:1]]`) and unreachable by the player. The only Nanite-adjacent write is a proxy, `r.MegaLights.EnableForProject` (`:1349`), driven by the Quality Tier, not by a Nanite control |
| **Reflex** | **No row, no C++ at all** | A sweep of every `*.cpp/*.h/*.inl` under `Source/` for `Reflex\|t\.Streamline` returns **2 hits, both comments** (`GNMenuSystem.h:8`, `GNMenuWidget.h:7`). It is config-only: `DefaultEngine.ini:577-578` `t.Streamline.Reflex.Enable=1` / `t.Streamline.Reflex.Mode=1` |
| **Master Loudness** | **No row** | — |
| **Audio Quality** | **No row** | — |

> ✅ **The documented blocker on audio has evaporated, and the doc saying so is wrong.**
> `GNMenuSystem.h:90` asserts: *"there is no third specifier before the class ends at :1578. So
> everything from `ApplyNonResolutionSettings` (:1060) onward is PROTECTED — including the ENTIRE
> audio surface."*
>
> There **is** a third specifier — **`public:` at `GNGameUserSettings.h:1281`** — with a 12-line
> comment above it (`:1269-1280`) naming exactly what it exposes, including `SetMasterLoudnessDb`
> and the whole `EGN_AudioQuality` API. The class now ends at **line 1605**, not 1578. The access
> specifier audit, re-run over the file, returns exactly three: `public: :406`, `protected: :1057`,
> `public: :1281`. So the audio rows are missing because **nobody wrote them**, not because the
> compiler forbids it. `GNMenuSystem.h:97-100` ("a one-word change to a file this lane does not
> own") is stale and should be corrected — the word is already changed.

---

## 4. Objective #2 — RT, Path Tracing, Lumen HW-RT, Nanite

**Are they user-selectable, and does selecting them do anything?**

| Feature | Selectable? | Does it do anything? |
|---|---|---|
| **Hardware RT** (`r.RayTracing` master) | ❌ **No, and cannot be** | Read-only: `DeferredShadingRenderer.cpp:278`, flags `ECVF_RenderThreadSafe \| ECVF_ReadOnly` at `:283`. Verified in engine source. It is **on** via ini: `testrun_levels_rhi.log:725` `Set CVar [[r.RayTracing:1]]`, and `:1313` `LogRendererCore: Ray tracing is enabled (dynamic). Reason: r.RayTracing=1 and r.RayTracing.EnableOnDemand=1.` Hardware supports it: `:1234` `D3D12 ray tracing tier 1.1 and bindless resources are supported` |
| **Lumen HW-RT GI** | ✅ **Yes** — GI row → LumenHW | Writes `r.Lumen.HardwareRayTracing=1` + `.LightingMode=0` + `r.DynamicGlobalIlluminationMethod=1` (`GNGameUserSettings.cpp:1215-1218`). Cvar verified **writable**: `LumenHardwareRayTracingCommon.cpp:17`, flags `ECVF_Scalability \| ECVF_RenderThreadSafe` at `:28`. `ECVF_Scalability` is `0x02` (`IConsoleManager.h:159`) — **lower** than the menu's `0x03`, so the menu's write wins over `sg.*` |
| **Lumen HW-RT reflections** | ✅ **Yes** — Reflections row → RayTraced | Writes `r.Lumen.Reflections.HardwareRayTracing=1` + `r.Lumen.Reflections.Allow=1` (`:1257-1259`). `LumenReflectionHardwareRayTracing.cpp:25`, flags `ECVF_Scalability \| ECVF_RenderThreadSafe` |
| **RT shadows** | ✅ **Yes** — Shadows row → RayTraced | Writes `r.RayTracing.Shadows=1` (`:1289`). `LightRendering.cpp:84`, flags `ECVF_RenderThreadSafe \| ECVF_Scalability` |
| **Path Tracing** | ❌ **No** | Read-only (`PathTracing.cpp:8`/`:11`). Ini pins it 0 and the boot log confirms 0. Not a defect — an engine constraint, honestly reported by the menu |
| **Nanite** | ❌ **No row exists** | `r.Nanite.ProjectEnabled` read-only (`RenderUtils.cpp:33`/`:36`). On at boot, unreachable by the player |

**So objective #2 is half met.** GI, reflections and shadows are each individually user-selectable
*and* each writes a cvar proven writable. Path Tracing and Nanite are engine-locked, correctly
reported, and — for Nanite — never offered as a control at all.

---

## 5. Objective #3 — DLSS SR/RR and Reflex

### 5a. The cvars are real. The premise that `r.NGX.*` are inert dummies is **wrong**.

Binary scan of the installed plugins. `UnrealEditor-DLSS.dll`, 654 336 B, ASCII string search:

| cvar | in the DLL? |
|---|---|
| `r.NGX.DLSS.Enable` | **yes** @ 445 792 |
| `r.NGX.DLSS.Preset` | **yes** @ 446 208 |
| `r.NGX.DLSS.DenoiserMode` | **yes** @ 445 316 |
| `r.NGX.DLSSRR.Preset` | **yes** @ 447 072 |
| `r.NGX.DLSS.Quality` (v2.x spelling) | no |
| `r.NGX.DLSSAA.Mode` (pre-install guess) | no |
| `r.Streamline.DLSSRR.Enable` | no |

The three negatives are the instrument working, and they are exactly the three names the project's
own comments say do not exist. Runtime corroboration, `testrun_levels_rhi.log:632-636`:
`LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]`, `[[r.NGX.DLSS.Preset:12]]`,
`[[r.NGX.DLSSRR.Preset:6]]`, `[[r.NGX.DLSS.DenoiserMode:1]]` — **"Set CVar"**, i.e. registered and
applied, not deferred. And the plugin is live: `:2805` `LogDLSS: NVIDIA NGX DLSS supported
DLSS-SR=1 DLSS-RR=1`, `:2806` `LogDLSS: FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser`.

> ⛔ **Correction to the brief.** "The project has previously found `r.NGX.*` and `r.Streamline.*`
> ini entries to be inert dummies" is **half right and half wrong**, and the wrong half is the
> dangerous one. `r.NGX.DLSS.*` is **real and active**. What *is* deferred is
> `r.Streamline.DLSSG.*` and `t.Streamline.Reflex.*` — `testrun_levels_rhi.log:661-663` reads
> `CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created`. That is a
> **config-parse-time ordering artifact**, not a bad name: the ini is read at `11.53.34` and
> `StreamlineRHI` registers at `11.53.39`, five seconds later. The names are correct — both strings
> are in `UnrealEditor-StreamlineCore.dll` on disk, and `r.Streamline.Reflex.*` exists in **no**
> plugin at all, which is why the `t.` prefix matters.

### 5b. The three values the brief names

| Value | Where it lives | User-selectable? |
|---|---|---|
| **SR preset = 12** (L / Ultra Performance) | `DefaultEngine.ini` via `[SystemSettings]`, logged at `:633` | ❌ **No — and the menu actively overwrites it away.** `GNGameUserSettings.cpp:1033` writes `r.NGX.DLSS.Preset = 0` (`EDLSSPreset::Default`) the moment the player owns the surface, precisely so a prior `sg.*`/ini pin cannot survive. `:1024-1032` states the consequence: *"a player who opens the menu and picks the DLSS row gets preset 0 — per-mode model, chosen by the plugin — instead of a forced Ultra Performance model."* So the shipped 12 holds only until the first settings change |
| **RR preset = 6** (F) | `DefaultEngine.ini`, logged at `:634` | ❌ **No.** `r.NGX.DLSSRR.Preset` is **never written by any C++ in the project** — a `SetGNCVarInt` sweep over all 2 994 lines of `GNGameUserSettings.cpp` finds no call with that name. It is a fixed config value with no control surface |
| **`DenoiseMode = DLSSRR`** | `GNGameUserSettings.cpp:1322` writes `r.NGX.DLSS.DenoiserMode` 1/0 from `bRayReconstruction` | ✅ **Yes — this is the only one of the three, via the "DLSS Ray Reconstruction" row.** Confirmed live: `testrun_levels_rhi.log:2806` `FDLSSDenoiserWrapper(Active)`, and the ini's own `DenoiserMode=1` corresponds to `r.NGX.DLSS.DenoiserMode:1` at `:635` |

### 5c. Reflex

`DefaultEngine.ini:577-578` `t.Streamline.Reflex.Enable=1` / `Mode=1`. Both names are in
`UnrealEditor-StreamlineCore.dll` on disk; `r.Streamline.Reflex.*` is in no plugin. **Both cvars are
real.** Runtime, `testrun_levels_rhi.log`:

- `:1594` `LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)`
- `:2822`/`:2834` `RegisterStreamlineReflexHooks Enter` / `Leave`
- `:2832` `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1`

**But there is no menu row, no `EGNSettingKind` member, and no C++ that touches Reflex at all.**
It is on because the ini says so, and a player cannot change it.

> ⚠ One honest limit. `lowLatencyAvailable=1` is a **hardware capability** query
> (`sl::ReflexState`), not a read-back of `t.Streamline.Reflex.Enable`. No log line in any of the
> 476 files reports that cvar's *effective* value after the plugin registered. So: *Reflex is
> supported, loaded and hooked* is proven; *the ini's `Enable=1` actually landed rather than being
> left at the registered default of 0* is `UNVERIFIED`. The `DefaultEngine.ini:558-566` comment
> claims the latter; nothing on disk confirms it. A one-line check (`LogStreamline` at
> `LogStreamlineAPI=VeryVerbose`, per `DefaultEngine.ini:593-596`) would settle it.

---

## 6. Objective #5 — the movement verbs

`SetPeeking` sweep over all 67 `*.cpp/*.h/*.inl` under `Source/`: **13 hits.** Six are
`SetPeeking(true)` — **every one of them in `GNFearToolsTests.cpp:1235/1241/1261/1267/1276/1284`.**
The seven production hits are the definition (`.cpp:936`, `.h:512`) and six `SetPeeking(false)`
auto-end paths (`:560` peek deadline, `:759` movement, `:815` light off, `:906` listen, `:1416`
battery death, `:1654` death).

Compare `SetFlashlight`: `.cpp:780` inside `HandleFlashlight`, bound at `:635` to **F** (`:199`).
And `SetListening`: `.cpp:1001` inside `HandleListenStart`, bound at `:636` to **LeftControl**
(`:200`).

| Verb | Exists | Bound to a key | Automated test |
|---|---|---|---|
| **Listen** | ✅ `SetListening` `.h:481` / `.cpp:883` | ✅ **LeftControl** (`.cpp:200`, `:636-637`) | ✅ `GNFearToolsTests.cpp:1024` `ListenSurvivesAnEmptyBattery`, `:1307` `ListenCostsStaminaNotBattery` |
| **Peek / lean** | ✅ `SetPeeking` `.h:511-512` / `.cpp:936-996` — 2.5 s cap (`PeekMaxDuration` `.h:790-791`), 40 cm camera-only offset (`PeekLeanDistance` `.h:807-808`), battery cost | ❌ **NO.** No `GNIA_Peek`, no `MakeAction`, no `MapKey`, no `BindAction` | ✅ **excellent** — `GNFearToolsTests.cpp:1210-1302` `PeekRefusalsAndCost`: 4 refusals (no light, dead battery, light-off ends peek, listen-vs-peek both directions), the exact drain rate, and the 2.5 s ceiling pinned to a literal |
| **Flashlight** | ✅ `SetFlashlight` `.h:477` / `.cpp:783` | ✅ **F** (`.cpp:199`, `:635`) | ✅ indirectly — the battery suite drives it 12× (`GNFearToolsTests.cpp:1051…1361`); no test asserts the *toggle handler* |
| **Battery** | ✅ `UpdateFlashlightBattery` `.cpp:1360-1416` | n/a (passive) | ✅ **8 tests** — `GNFearToolsTests.cpp:340, 407, 563, 630, 682, 757, 914, 1098`; plus `GameplayHomeTests.cpp:1239` `BatteryOutlivesTheNight` |
| **Sprint / stamina** | ✅ `HandleSprintStart/End` `.cpp:1021+` | ✅ **LeftShift** (`.cpp:204`, `:639-640`) | ✅ `GNChaseTests.cpp:1364` `Stamina.DrainsAndRecoversMonotonically`, `:1512` `ExhaustionBlocksSprintUntilReserveReturns`; + park/factory acoustics tests |

**Stamina at runtime, from the 360 s park night** (`_staging\H_runH_allgn.log`, 28 278 lines):

```
:7179   chase start beat=CHASE_1_YardSprint  … pool=6.0s recovery=12.0s gate=1
:8592   chase end   beat=CHASE_1_YardSprint  outcome=Timeout elapsed=20.00s of 20.0s  stamina=6.00/6.00
:15663  chase start beat=CHASE_2_TowerClimb  … pool=8.0s recovery=10.0s gate=1
:15923  chase end   beat=CHASE_2_TowerClimb  outcome=LosesHim elapsed=4.60s of 26.0s  stamina=8.00/8.00
:28267  night survived state=Win … elapsed_s=360.005 event=OnNightSurvived
```

> ⚠ One correction to the brief: `pool=6.0s recovery=12.0s` is **CHASE_1 only**. CHASE_2 runs
> `pool=8.0s recovery=10.0s` / `stamina=8.00/8.00`. Both chases resolve, and both are in that log.
> Sprint is *reachable* in the design and *covered* by tests, but in this unattended run the
> player never pressed Shift — `stamina` is at full on both `chase end` lines, so the log proves the
> stamina system ticks and reports, **not** that sprint was ever spent.

**Peek is the one real gap in objective #5:** a complete, well-tested verb with no way for a player
to reach it. The header is honest about why (`GNCharacter.h:498-503`: a `PeekAction` member would
render a literal `"Peek - "` row in a Controls tab) — but that Controls tab **does not exist**
(`EGNMenuScreen` has 4 members, §2), so the stated reason for not binding it has also gone stale.
The blocker is no longer "the Controls tab would look wrong." It is simply that nobody added the
action.

---

## 7. Test-count reconciliation (an independent check on the suite)

Declared in source, counting only real `IMPLEMENT_SIMPLE_AUTOMATION_TEST(` lines and excluding the
16 comment-only mentions: **183** (`GrandpaNight.*` = 32, `NightWithGrandpa.*` = 151). Of those,
**6** carry `EAutomationTestFlags::NonNullRHI` (`GNLoadingScreenTests.cpp:1949` and
`GNMenuWidgetRenderTests.cpp:505/800/879/947/1171`).

**183 − 6 = 177**, which reproduces both logged populations from source with no reference to either
log. The 6-test RHI delta is exactly the render tests.

---

## 8. What I could not verify

1. **That any settings row has ever been applied.** 0 of 476 logs contain `menu setting row=` or
   `GN settings:`. The apply path is statically traced and its refusal mechanism is sound, but no
   run has exercised it. The 12 WORKS verdicts rest on code + cvar existence, not observation.
2. **That `t.Streamline.Reflex.Enable=1` landed** rather than being left at the registered default
   of 0 (§5c). Reflex being *supported and hooked* is proven; the cvar's effective value is not.
3. **That `r.RayTracing=1` survives on hardware where a device profile outranks the ini.** It is
   read-only and `DefaultDeviceProfiles.ini` pins it at 0x07; on this box the boot log confirms 1,
   so this is fine here and untested elsewhere.
4. **DLSS SR vs DLAA at runtime.** The project's own `DefaultEngine.ini:420-426` notes that at
   `ScreenPercentage 100` the plugin resolves DLAA, not SR — so `DLSS-SR=1` in the boot log is not
   by itself proof that upscaling is engaged. I did not find a log line in this session that
   settles which one was active.
5. **The other three levels' pawns / a second settings pass on non-dev hardware.** Out of scope.

---

## 9. Recommended actions, cheapest first

| # | Action | Cost | Why |
|---|---|---|---|
| 1 | Add `GNIA_Peek` + `MapKey` + `BindAction` | 3 lines, one action | The only implemented verb a player cannot reach. `SetPeeking(true)` already works; the test suite is already there |
| 2 | Fix `GNMenuSystem.h:88-100` | prose | It states an access-specifier blocker that no longer exists (`public:` at `GNGameUserSettings.h:1281`) and a class-end line (1578) that is now 1605 |
| 3 | Add `MasterLoudness` + `AudioQuality` rows | new `EGNSettingKind` members | The C++ is public and implemented; only the menu rows are missing |
| 4 | Add a **Reflex** row (`t.Streamline.Reflex.Enable` / `.Mode`) | new kind + 2 writes | Objective #3. The cvars are real, proven, and the plugin API `UStreamlineLibraryReflex::SetReflexMode` is already exported |
| 5 | Expose **Nanite** as an honest read-only row, or document it as engine-locked | 1 row, no write | Objective #2 asks for it. It cannot be a toggle, but the menu can say so instead of omitting it |
| 6 | Run one PIE session that moves every row, and commit that log | 1 session | The single highest-value item here: it is the only thing that turns 12 static verdicts into 12 observed ones, and §3c is the evidence that this has never been done |
| 7 | If SR preset 12 matters to LO, stop the menu from forcing 0 | 1 line at `:1033` | Currently the menu *undoes* the shipped Ultra Performance pin on first use |
