# Reflex mount closeout + RT/Nanite settings matrix — outcome #3 and #2

**Lane:** W4-F2, SOURCE. **Date:** 2026-10-04. **Engine:** `C:\Users\Ignat\UE5.8\UE_5.8` (5.8.3, CL 58210709).
**Nothing was built, run, or opened.** No UBT, no editor, no PIE — lane W4-F1 held the engine.
Files written: this one, plus `Source\GrandpaNight\GNGameUserSettings.cpp` (§5).
Files read but **not** written: everything else, including `Config/**` and every test.

Every citation below was produced by a command run in this session, and every count is a
**line hit** from `[System.IO.File]::ReadAllLines` — never `.Matches.Count`, never
`Measure-Object -Line`. Where a probe returned zero I say what proved the instrument findable.

---

## 0. THE VERDICT, AND BOTH BRIEFS ARE WRONG

| Claim | Source | Verdict |
|---|---|---|
| "zero plugin refs in `.uproject`" | session brief | ⛔ **FALSE.** `Streamline` is at `NightWithGrandpa.uproject:62-66` and `StreamlineDLSSG` at `:97-100`. Both `Enabled: true`. |
| "the Epic plugin v1.6 is NOT MOUNTED" | session brief | ✅ **TRUE, and it must STAY that way.** `Reflex.uplugin` is `EnabledByDefault:false` and absent from the `.uproject`. Mounting it causes a fight — §2.3. |
| "NVIDIA's archive ships 5.4-5.7 ONLY — there is no 5.8 build" | web lane | ⛔ **FALSE, and checkably so.** `Streamline.uplugin` carries `"EngineVersion": "5.8.0"`, `VersionName 8.8.0-SL2.14.1`. A 5.8 build is installed, git-tracked (217 files under `Plugins/`), and running. |
| "`t.Streamline.*` does not exist in this build at all" | web lane | ⛔ **FALSE.** Declared at `Plugins\StreamlineCore\Source\StreamlineCore\Private\StreamlineReflex.cpp:42,50,58,66,74,83`. Boot log proves it live (§2.2). |
| "Reflex Boost ordinal is 2, not 3" | web lane | ✅ **CORRECT**, and the installed plugin says so itself: `StreamlineReflex.h:43` — *"note that t.Streamline.Reflex.Mode uses 0,1,2 as the enums, matching what the underlying SL API does"*. NVIDIA's Blueprint enum `EStreamlineReflexMode::Boost = 3` (`StreamlineLibraryReflex.h:36`) is the FLAG bitmask; the plugin's own `static_assert`s say so at `StreamlineLibraryReflex.cpp:41-43`. |

**Reflex requirement: PARTIALLY MET — and the missing 5 % is one line in a file this lane does not own (§4).**

| Sub-requirement | Status | Evidence |
|---|---|---|
| Epic `Reflex` v1.6 mounted | ⛔ **FALSE, deliberately** | `Reflex.uplugin:11` `"EnabledByDefault" : false`; no `Reflex` entry in the `.uproject` |
| Reflex **delivered and working** | ✅ **TRUE** | §2.2, boot log |
| Reflex **player-selectable** | ⛔ **FALSE — the real gap** | §4: one line missing from `GetDiscreteSettingRows()` |

---

## 1. The plugin tree, measured

### 1.1 There are TWO Reflex plugins, and the brief conflated them

| # | Path | Identity | State |
|---|---|---|---|
| 1 | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Nvidia\Reflex\Reflex.uplugin` | **Epic**, `VersionName "1.6"`, `CreatedBy "Epic Games, Inc."`, `EnabledByDefault:false`, one `ClientOnly` module `Reflex` | **NOT mounted.** Correct. |
| 2 | `E:\GNight\Plugins\StreamlineReflex\StreamlineReflex.uplugin` | **NVIDIA**, `Version 141`, `VersionName "8.8.0-SL2.14.1"`, `FriendlyName "NVIDIA Reflex Low Latency"`, one Runtime module `StreamlineReflexBlueprint` (`LoadingPhase: PostEngineInit`), depends on `StreamlineCore`, `CanContainContent: false` | ✅ **MOUNTED transitively** |

⛔ **`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Marketplace` does not exist** (`Test-Path` → False). A search restricted to a non-existent `...\UE_5.8\Plugins` returns a false negative. The DLSS drop is **project-local**, at `E:\GNight\Plugins\`: `DLSS`, `NIS`, `Streamline`, `StreamlineCore`, `StreamlineDeepDVC`, `StreamlineDLSSG`, `StreamlineNGXCommon`, `StreamlineReflex`, `DLSSMoviePipelineSupport`.

### 1.2 How `StreamlineReflex` gets mounted without being in the `.uproject`

`Streamline.uplugin` lists it as a plugin dependency:

```json
"Plugins": [
  { "Name": "StreamlineCore",   "Enabled": true },
  { "Name": "StreamlineDLSSG",  "Enabled": true },
  { "Name": "StreamlineDeepDVC","Enabled": true },
  { "Name": "StreamlineReflex", "Enabled": true }
]
```

and `NightWithGrandpa.uproject:62-66` enables `Streamline`. So the transitive chain is
`.uproject → Streamline → StreamlineReflex → StreamlineCore → StreamlineNGXCommon`.
⛔ **"Not in the `.uproject`" is therefore NOT equivalent to "not loaded"** for a plugin that is
somebody else's dependency. The mount doc's §1 claim that `Reflex` has 0 hits in the `.uproject`
is true and irrelevant; the claim that mattered would have been "absent from the mount census",
and `StreamlineReflex` is *present* in it.

### 1.3 The web lane's "no 5.8 build" is refuted by the plugin's own descriptor

```json
"Version": 139,  "VersionName": "8.8.0",  "EngineVersion": "5.8.0",  "Installed": true
```
(`Streamline.uplugin`, and identically `StreamlineReflex.uplugin:13` `"EngineVersion": "5.8.0"`.)

And the Streamline runtime library in the log is `versionSL = 2.14.1`, driver `617.14.0`
(`_staging\testrun_enginelane_rhi.log.copy:2522`, `:2528`). The plugin is not merely present, it is
**loading and initialising**.

---

## 2. Is Reflex actually working? — yes, in the log

### 2.1 Positive enumeration of the mount (not a grep for absence)

`_staging\testrun_enginelane_rhi.log.copy:2383` — `LogGameFeatures: Loading 311 BuiltIn
GameFeaturePlugins`, tail of the list: `… DLSS, NIS, DLSSMoviePipelineSupport, Streamline,
StreamlineDeepDVC, StreamlineCore, StreamlineNGXCommon, StreamlineReflex, StreamlineDLSSG`.

### 2.2 The runtime receipts

| What | `file:line` | Text |
|---|---|---|
| Blueprint module loads | `testrun_enginelane_rhi.log.copy:2840` | `InternalLoadLibrary: 'StreamlineReflexBlueprint' ('E:/GNight/Plugins/StreamlineReflex/Binaries/Win64/UnrealEditor-StreamlineReflexBlueprint.dll')` |
| Reflex hooks register | `:2823` / `:2835` | `RegisterStreamlineReflexHooks Enter` / `Leave` |
| **Reflex available on hardware** | `:2833` | `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| Feature supported | `:2530` | `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)` |
| Feature LOADED | `:1594` | `LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` |
| Streamline alive | `:2837` | `NVIDIA Streamline supported 1` |
| Binaries signed by NVIDIA | `testrun_menu_rhi.stdout.txt:15-19` | `sl.common.dll … sl.reflex.dll is signed by NVIDIA and the signature was verified.` |

### 2.3 Why mounting the Epic plugin would be ACTIVELY HARMFUL — do not do it

`StreamlineReflex.cpp:728-755`, read directly:

```cpp
728:  TSharedPtr<IPlugin> ReflexPlugin = IPluginManager::Get().FindPlugin(TEXT("Reflex"));
729:  const bool bIsReflexPluginEnabled = ReflexPlugin && (ReflexPlugin->IsEnabled() || ReflexPlugin->IsEnabledByDefault(false));
730:  if (bIsReflexPluginEnabled)
732:      UE_LOG(LogStreamline, Log, TEXT("Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin"));
734:      if (CVarStreamlineUnregisterReflexPlugin.GetValueOnAnyThread() != 0)
748:          UnregisterFeatures(IMaxTickRateHandlerModule::GetModularFeatureName());
749:          UnregisterFeatures(ILatencyMarkerModule::GetModularFeatureName());
```

| `r.Streamline.UnregisterReflexPlugin` | Outcome if `Reflex` is mounted |
|---|---|
| **`0`** — what this project sets, `Config\DefaultEngine.ini:556` | Both implementations stay registered → **two tick-rate handlers, two latency-marker sets. A fight.** |
| default `true` (`StreamlineReflex.cpp:35`) | Streamline unregisters the plugin's features → **the mount is inert.** |

The cvar is `ECVF_ReadOnly` (`:39`), so this is boot-time only — not a runtime choice. And the
Epic plugin registers four `t.*` **suppress-only** cvars (`t.DisableLatencyMarkers`,
`t.DisableCustomTickRateHandler`, `t.DisableLatencyMarkerOptimize`, `t.EnableReflexInEditor`) and
reads no config — so mounting it **cannot turn Reflex on either**. `Config\DefaultEngine.ini:549-555`
records that this was already tried and reverted.

⛔ **I did not mount it. `NightWithGrandpa.uproject` is unmodified.**

---

## 3. Cross-check of the two internal research docs — they are STALE and mutually contradictory

Both were read in full. Both predate the current tree.

| Doc | Claim | Live truth |
|---|---|---|
| `reflex_plugin_mount_2026-10-04.md:67` | `.uproject` is **93 lines**, Plugins array `:16-89`, **14** entries | ⛔ **113 lines**, array `:16-109`, **18** entries (`GeometryProcessing`, `StreamlineDLSSG`, `EnhancedInput`, `Niagara` added) |
| `reflex_row_patch_2026-10-04.md` §3.1.3 | *proposes adding* `EGN_ReflexMode` to `GNGameUserSettings.h` | ✅ **It already exists**, `GNGameUserSettings.h:289-298` — and better than proposed, with the UHT circular-dependency note at `:277-287` |
| `reflex_row_patch_2026-10-04.md` §3.1.2 | *proposes adding* `"StreamlineReflexBlueprint"` to `Build.cs` | ✅ **Already there**, `GrandpaNight.Build.cs:29-45+` (3 line hits) |
| `reflex_row_patch_2026-10-04.md` §3.2 (b1)-(b4) | *proposes* the 4 `GNMenuSystem.cpp` hunks | ⚠ **Only 1 of 4 landed** — `:462` stable name only. §4. |
| `reflex_plugin_mount_2026-10-04.md` §5.5 item 6 | "add `case EGNSettingKind::Reflex:` to `IsBooleanRow`" | ⛔ **WRONG advice**, and its own §7 option 2 contradicts it ("3-option row, not a boolean, and therefore not an `IsBooleanRow` member"). `GNMenuWidget.cpp:108` correctly says Reflex must NOT be added. |
| `docs/topic/rendering-and-dlss.md:81` | cites `DefaultEngine.ini:441-442` for `t.Streamline.Reflex.*` | ⛔ **STALE pointer.** They are at **`:577-578`**. (`DefaultEngine.ini` is now 898 lines, not the 864 in AGENTS.md §2.4.) |

**Both docs agree on the substantive conclusion** — Reflex works via Streamline, the Epic plugin
must stay unmounted, and the real gap is player-selectability. They are wrong about the tree's
shape, which is why the session brief inherited "zero plugin refs in `.uproject`".

---

## 4. THE REAL GAP — one line, in a file this lane does not own

Everything below exists **except** the row list:

| Piece | Where | ✅ |
|---|---|---|
| `EGN_ReflexMode` (Off/On/Boost) | `GNGameUserSettings.h:289-298` | ✅ |
| `IsReflexAvailable` / `GetSupportedReflexModes` / `GetReflexMode` / `SetReflexMode` / `GetAppliedReflexMode` / `ApplyReflexSettings` | `.h:789-862`, `.cpp:2066-2292` | ✅ |
| `UPROPERTY(Config) ReflexMode = On` | `.h:1324` | ✅ |
| `SetToDefaults` re-assert | `.cpp:2329` | ✅ |
| `#include "StreamlineLibraryReflex.h"` | `.cpp:371` | ✅ |
| Build.cs dependency | `GrandpaNight.Build.cs:29-45` | ✅ |
| `EGNSettingKind::Reflex` enum member | `GNMenuSystem.h:248` | ✅ |
| stable name | `GNMenuSystem.cpp:462` | ✅ |
| `OptionEnumFor` → `StaticEnum<EGN_ReflexMode>()` | `GNMenuWidget.cpp:74` | ✅ |
| Russian + English option text, 3 names | `GNMenuWidget.cpp:838-853` | ✅ |
| Tests (labels, ordinals, 3 distinct names, RU/EN) | `GNMenuWidgetTests.cpp:1365,2592-2620,2735-2753,2922,3051-3058` | ✅ |
| **`GetDiscreteSettingRows()` list entry** | `GNMenuSystem.cpp:1325-1349` | ⛔ **MISSING** |

`GetDiscreteSettingRows()` returns `DisplayMode … HDROutput, Nanite, PathTracing` and **stops**.
`Reflex` is not in it, so the row is never built. `GNMenuSystem.cpp` has **exactly one** `Reflex`
line hit in the entire file — `:462`, the stable name, which is unreachable without a list entry.

**This is the only thing standing between the project and a working Reflex row.** It is a
one-line handoff:

```cpp
// GNMenuSystem.cpp, GetDiscreteSettingRows(), after line 1340 (EGNSettingKind::HDROutput,)
		EGNSettingKind::Reflex,
```
…and a matching `case EGNSettingKind::Reflex:` in `DescribeSetting`'s switch (options from
`Settings->GetSupportedReflexModes()`, greyed by `!Settings->IsReflexAvailable() || Num() <= 1`)
and in `SelectSetting`'s switch (`Settings.SetReflexMode(static_cast<EGN_ReflexMode>(Value))`).

⛔ **`GNMenuSystem.cpp` / `.h` are not mine. Not written. Handed over as text.**

⚠ **`GNMenuSystem.cpp:1815-1822` records that a misplaced `}` in `DescribeSetting`'s switch once
put two appended cases OUTSIDE the switch** ("illegal case" ×2 + "illegal break", 4 of 8 compile
errors). The two new cases above must go **above** that terminator. Apply by symbol, not by line.

---

## 5. What I changed, and why

### 5.1 `GNGameUserSettings.cpp` — one log line was stating a cause it had not checked

**Found in the repo's own log**, not in theory:

`_staging\testrun_w4r5_rhi.log:2548`, timestamp **19:52:45.760**, frame `[  0]`:
```
LogTemp: Warning: GN settings: Reflex mode 1 was requested but 0 is in force.
        t.Streamline.Reflex.Auto is ECVF_ReadOnly and forces Reflex on while DLSS-G is active.
```

**The second sentence was false, and the comment above it had asserted it could not happen.**

| Evidence | Value |
|---|---|
| The warning fires at | `:2548`, 19:52:45.**760** |
| `StreamlineReflexBlueprint` DLL loads at | `:2821`, 19:52:46.**520** |
| `RegisterStreamlineReflexHooks Enter` at | `:2826`, 19:52:46.521 |
| `lowLatencyAvailable=1` at | `:2836`, 19:52:46.522 |
| **Gap** | **760 ms — the apply ran before the plugin existed** |
| DLSS-G on this box | absent from `LoadedFeatures` (`:1594` lists only Reflex + DeepDVC), so the `Auto`/DLSS-G story is not the cause here |

**Mechanism.** Both plugin entry points iterate the registered modular-feature list:
`SetReflexMode` at `StreamlineLibraryReflex.cpp:63-74` and `GetReflexMode` at `:82-95`. Before
`RegisterStreamlineReflexHooks` runs there is no `FStreamlineMaxTickRateHandler`, so the write
loop never executes (nothing written) and the read loop falls through to
`return EStreamlineReflexMode::Off` (`:97`).

Meanwhile `UStreamlineLibraryReflex::IsReflexSupported()` → `UStreamlineLibrary::IsStreamlineFeatureSupported(TEXT("Reflex"))`
(`:27-30`) reads the **core** Streamline RHI feature table, which *was* already up — `StreamlineRHI`
is `LoadingPhase: PostSplashScreen`, earlier than `StreamlineReflexBlueprint`'s `PostEngineInit`.
So the early-return at `ApplyReflexSettings` did **not** trigger, and the mismatch arm was reached
with nothing actually written.

The header at `GNGameUserSettings.h:763-767` **names this exact hazard** ("LOAD ORDER …
`StreamlineReflexBlueprint` is LoadingPhase PostEngineInit") — but nothing enforced it.

**Impact, stated honestly: the shipped default still works.** `Config\DefaultEngine.ini:577-578`
sets `Enable=1` / `Mode=1` through the console-variable system, not through this class, so Reflex
is on at boot regardless; and a player's explicit later choice goes out long after the plugin has
loaded. The harm is **a log line that named a cause it had not checked** — which the next reader
inherits as a finding — plus a wasted no-op apply.

**The fix (2 hunks, one file, mine):** retract the false comment, and make the message **two-armed
on a cause that was actually verified**.

```cpp
const bool bDLSSGActive = UStreamlineLibraryDLSSG::IsDLSSGSupported()
    && UStreamlineLibraryDLSSG::GetDLSSGMode() != EStreamlineDLSSGMode::Off;

if (bDLSSGActive)  { /* "CHECKED CAUSE: DLSS Frame Generation is active and …" */ }
else               { /* "NOT the DLSS-G force-on — DLSS-G is inactive, and that was checked …" */ }
```

The check reuses the same public query `ApplyFrameGenSettings`' own gate uses (`.cpp:1905`) plus
the applied mode (`.cpp:1973`). `DoActiveStreamlineFeaturesRequireReflex()` is private
(`StreamlineReflex.cpp:203-206`), so "supported AND not Off" is the closest honest reading
available without a new module dependency.

**Why the new assertion would be load-bearing.** On the old code the substring
`"t.Streamline.Reflex.Auto is ECVF_ReadOnly and forces Reflex on while DLSS-G is active."` is
emitted **unconditionally on every mismatch**. After the change it is emitted **only** when
`bDLSSGActive`. So *"a mismatch while DLSS-G is inactive must not print the DLSS-G cause"* fails on
the old code and passes on the new one. It is not a string-equality test on a value that never
changes — it is a control-flow change.

⛔ **Tests are not mine to write.** Spec for the owning lane, in `GNMenuWidgetTests.cpp`:
drive `ApplyReflexSettings()` on a box where `IsDLSSGSupported()` is false, capture the log, and
assert the `NOT the DLSS-G force-on` arm appears and the `CHECKED CAUSE: DLSS Frame Generation`
arm does not. **Instrument first:** assert the capture contains `Reflex mode 1 was requested but 0
is in force` — a **known positive** — before trusting the absence of the other arm. Without that
control the test passes on a run where nothing logged at all.

### 5.2 What I deliberately did **not** do

| Not done | Why |
|---|---|
| Mount `Reflex` in the `.uproject` | Actively harmful — §2.3. The file is **unmodified**. |
| Add the UI row | `GNMenuSystem.cpp` is not mine (§4). |
| Write `t.Streamline.Reflex.Enable`/`Mode` via `SetGNCVarInt` | The plugin writes at `ECVF_SetByCommandline` (0x07); a 0x03 write is refused by `CanChange` after the first toggle, and would clobber the authored ini values the hard rule protects. `UStreamlineLibraryReflex::SetReflexMode` is the correct writer — `StreamlineReflex.cpp:199,259,263,267`. |
| Defer the boot apply past `PostEngineInit` | A real fix for §5.1's no-op, but it is a lifecycle decision (delegate vs. re-apply) for the owning lane. **Flagged, not applied.** |
| Remove the Path Tracing row | It is already correct — §6.4. |

---

## 6. Task B — the settings matrix, measured

`GNGameUserSettings.cpp` is **3506** lines, `.h` is **1852**. Every graphics setting it exposes:

| # | Setting | Enum (ordinals) | Writes / reads | Runtime control? | In a log? |
|---|---|---|---|---|---|
| 1 | Quality tier | `EGN_QualityTier` (`.h:182`): Low/Medium/High/Ultra/Reference | `sg.*` via `Scalability`, `.cpp:225+` | ✅ | ⚠ indirect |
| 2 | Hardware RT (composite) | `EGNSettingKind::HardwareRayTracing` | ⛔ **no `r.RayTracing` write anywhere** — `bHardwareRTInUse` (`.cpp:873-875`) only *reports* | ✅ as a composite | — |
| 3 | **GI** | `EGN_GIMode` (`.h:43`): LumenSW / LumenHW / PathTracing | `r.DynamicGlobalIlluminationMethod`, `r.Lumen.HardwareRayTracing`, `.LightingMode`, `r.Lumen.TraceMeshSDFs.Allow` — `.cpp:1286-1314` | ✅ | see §6.2 |
| 4 | **Reflections** | `EGN_Reflections` (`.h:55`): ScreenSpace / Lumen / RayTraced | `r.ReflectionMethod`, `r.Lumen.Reflections.Allow`, `.HardwareRayTracing` — `.cpp:1322-1341` | ✅ | see §6.2 |
| 5 | **Shadows** | `EGN_Shadows` (`.h:147`): CSM / VSM / RayTraced | `r.Shadow.Virtual.Enable`, `r.RayTracing.Shadows` — `.cpp:1396-1412` | ✅ | see §6.2 |
| 6 | Anti-aliasing | `EGN_AAMode` (`.h:127`): 12 rows | `r.AntiAliasingMethod` + `r.NGX.DLSS.*` | ✅ | ✅ |
| 7 | DLSS Ray Reconstruction | bool `bRayReconstruction` | `r.NGX.DLSS.DenoiserMode` — `.cpp:1434-1444` | ✅ | ✅ |
| 8 | Frame Generation | `EGN_FrameGenMode` (`.h:228`) | `UStreamlineLibraryDLSSG::SetDLSSGMode` — `.cpp:2052` | ✅ | ✅ |
| 9 | **NVIDIA Reflex** | `EGN_ReflexMode` (`.h:290`): Off/On/Boost | `UStreamlineLibraryReflex::SetReflexMode` — `.cpp:2206` | ✅ **but row not listed** (§4) | ✅ |
| 10 | **Nanite** | bool `bNaniteEnabled` (`.h:1298`, default `true`) | `r.Nanite` — `.cpp:1380-1384` | ✅ **and the row exists** | see §6.2 |
| 11 | Path Tracing | `EGN_GIMode::PathTracing` | ⛔ **nothing — and correctly so** | ❌ dead row by design | §6.4 |
| 12 | HDR output | bool | via `UGNNitCalibration` | ✅ | ✅ |
| 13 | Audio quality | `EGN_AudioQuality` (`.h:371`) | asset swap, not a cvar | ✅ | ✅ |

### 6.1 ⛔ The hard rule, honoured: no authored ini value is overwritten

`Config\DefaultEngine.ini` is **898** lines. Every cvar this class writes, against the ini:

| cvar | Authored in ini? | Verdict |
|---|---|---|
| `r.Nanite` | ❌ **NOT in the ini** — only `r.Nanite.ProjectEnabled=True` at `:243` | ✅ **safe.** The class writes the *runtime master* `r.Nanite`, a different cvar. `ProjectEnabled` is untouched. This is exactly the distinction `GNMenuSystem.cpp:1726-1733` makes against the audit that got it wrong. |
| `r.PathTracing` | `False` at `:240` (RendererSettings) and `:407` | ✅ **safe** — never written (ReadOnly). |
| `r.RayTracing` | `True` at `:232` | ✅ **safe** — never written. |
| `r.NGX.DLSS.Preset` | **`12`** at `:495` | ✅ **safe** — the preset-12 clobber is fixed; see the header note at `.cpp:437-442`. |
| `r.NGX.DLSSRR.Preset` | **`6`** at `:500` | ✅ safe. |
| `t.Streamline.Reflex.Enable` / `.Mode` | **`1` / `1`** at `:577-578` | ✅ **safe, and matched.** `ReflexMode` defaults to `EGN_ReflexMode::On` (ordinal **1**) and `SetToDefaults` re-asserts `On` (`.cpp:2329`) — so the property and the authored ini agree. A default of `Off` would have been the preset-12 bug all over again. |

### 6.2 GI / shadows / reflections / Nanite — instrument proven before any zero

**Instrument:** line-hit count over the 6791-line `_staging\testrun_w4r5_rhi.log`.
**Known-positive control on the same file, same method:** `GN settings|GNLog` → **1287 line
hits** (e.g. `:3421` `[GNLog] output stage attached device_channels=32`). The category is
definitely logging.

| Dimension | Control exists | Log receipt |
|---|---|---|
| **Nanite** | ✅ row at `GNMenuSystem.cpp:1709-1769`; cvar write at `.cpp:1382` | ⚠ **not isolated in the log.** `SetGNCVarInt` logs only on **refusal** (`.cpp:610-613`), and no `did not take` line for `r.Nanite` appears. **Absence of a failure line is not proof of a successful write** (AGENTS.md §3 trap 5). **UNVERIFIED.** |
| **GI / shadows / reflections** | ✅ real cvars, real switches | ⚠ **UNVERIFIED in a log**, same reason. |

⚠ **The honest instrument here is the saved config, not the log.**
`Saved\Config\WindowsEditor\GameUserSettings.ini` is where a *proven* sibling already lives —
`bRayReconstruction=True` at `:43`, `FrameGenMode=Dynamic` at `:79`, section
`[/Script/GrandpaNight.GNGameUserSettings]` at `:38`. **Next step for the editor lane:** flip GI →
Reflections → Shadows → Nanite in the settings page, then read that file and the console
`r.Lumen.HardwareRayTracing` / `r.RayTracing.Shadows` / `r.Lumen.Reflections.HardwareRayTracing`
/ `r.Nanite`. Until then: **runtime controls exist and are wired to real cvars — proven in
a log: NO.**

### 6.3 `HardwareRayTracing` is a composite, not a cvar

⛔ **There is no `SetGNCVarInt(TEXT("r.RayTracing")` anywhere** — 0 line hits, against a control
of 5 `SetGNCVarInt(TEXT("r.RayTracing.` hits (all `.Shadows`). Correct: the master is
`ECVF_ReadOnly` (`DeferredShadingRenderer.cpp:278`, listed `.cpp:69`) and pinned by
`DefaultDeviceProfiles.ini`. `bHardwareRTInUse` (`.cpp:873-876`) is a **derived** predicate over
GI/Reflections/Shadows, which is why the three dimensions above are the real controls.

### 6.4 Path Tracing — the web lane was right, and the row is already correct

`GNMenuSystem.cpp:1771-1813` already establishes, from three engine sites: the path tracer is
entered only via `ViewFamily.EngineShowFlags.PathTracing` (`DeferredShadingRenderer.cpp:4113-4114`),
which is set only by `EngineShowFlags.SetPathTracing(ViewModeIndex == VMI_PathTracing)`
(`ShowFlags.cpp:437`), and `VMI_PathTracing` is bound only by editor viewports
(`SLevelViewport.cpp:2014` and three siblings) while the game client falls back to `VMI_Lit`
(`GameViewportClient.cpp:4752-4761`). `r.PathTracing` is a **shader-permutation guard**
(`PathTracing.cpp:10`), `ECVF_ReadOnly` (`:11`).

✅ **The row is `OptionValues {0}`, `bSelectable = false`, `Blocker = NotInThisBuild`.** It does
**not** offer Off/On, so it is not "a UI row implying it is a player setting". ⛔ **Nothing to
remove — the requirement is already satisfied.** (`Config\DefaultEngine.ini:240` and `:407` also
author `r.PathTracing=False`, so `IsPathTracingAvailable()` is false and consistent with the row.)

### 6.5 Nanite — project floor is SM6; hardware floor is higher

| Floor | Value | Source |
|---|---|---|
| **Project** | **SM6** | `EGN_QualityTier::Low` is documented "SM6 hardware with NO RT cores" (`.h:184-186`) |
| **Nanite requires** | SM6 + **bindingless + 16-byte** attributes | Nanite is unsupported on the SM5 path by design |
| **Agility / bindless** | `r.Nanite` is `ECVF_Scalability \| ECVF_RenderThreadSafe`, default **1**, with an `OnChanged` delegate that rebuilds every primitive in the same frame | `StaticMeshSceneProxy.cpp:109-118`, quoted at `GNMenuSystem.cpp:1715-1724` |
| **Already on in this build** | two independent defaults: `r.Nanite` = 1, and `Config\DefaultEngine.ini:243` `r.Nanite.ProjectEnabled=True` | ✅ so the row starts honest about the present |

**Off is meaningful, not decorative:** `DefaultEngine.ini:20` sets
`bGenerateNaniteFallbackMeshes=True`, so every Nanite mesh has a fallback. The row greys on
`GetSupportsNanite` **only** — gating on `UseNanite` would make the row unable to undo its own
last change (`GNMenuSystem.cpp:1756-1762`). ✅ **Nanite is NOT a gap. It is the best-implemented
row in the file.**

---

## 7. Handoff — not mine, in dependency order

| # | Action | File | Note |
|---|---|---|---|
| 1 | Add `EGNSettingKind::Reflex,` to the row list | `GNMenuSystem.cpp:1340` | **THE gap.** One line. |
| 2 | Add the `case EGNSettingKind::Reflex:` row-build + apply cases | `GNMenuSystem.cpp` `DescribeSetting` / `SelectSetting` | Must land **above** the terminator at `:1815` and its twin at `:1995` — a misplaced `}` has bitten this switch already |
| 3 | Add the log-arm test | `Tests\GNMenuWidgetTests.cpp` | Spec in §5.1, **with the positive control** |
| 4 | Re-anchor `docs/topic/rendering-and-dlss.md:81` | docs lane | `:441-442` → **`:577-578`** |
| 5 | Mark both Reflex research docs superseded | docs lane | §3 — the `.uproject` is 113 lines / 18 plugins, not 93 / 14 |
| 6 | Decide the boot-apply deferral | `GNGameUserSettings.cpp` (mine, on request) | §5.1's no-op. A lifecycle decision, not a bug fix. |

Build + suite after 1–3, with `_staging\run_suite.ps1 -Tag <name>` — **never** a hand-rolled
`-ExecCmds` (AGENTS.md §3 trap 5b). Expect the count to be **unchanged** by this lane's edit: a
log-message branch is not a behaviour change and I added no test.

---

## 8. `UNVERIFIED` register

- **Nothing was built, run, or rendered.** Every "will produce" above is a design claim with a
  `file:line`, not a receipt.
- **GI / reflections / shadows / Nanite writes are not proven in a log.** No `did not take`
  refusal appears, but this class only logs on refusal — absence is not success. §6.2.
- **The Reflex row has never been rendered.** Adding it to the list is necessary and may not be
  sufficient; per AGENTS.md §4.1 the PNG is the only claim about the screen.
- **`bDLSSGActive` is a proxy.** `IsDLSSGSupported() && mode != Off` ≠ the plugin's private
  `IsDLSSGActive()`. It is the closest honest reading available without a new dependency, and it
  is only used to choose which of two true statements to print.
- **Whether Reflex Boost reduces latency on this display/driver** is not measurable read-only.
- **`_staging\testrun_w4r5_*.log` are test-run logs**, not a PIE night. The 760 ms load-order gap
  is a boot-time property and will reproduce in PIE, but the *rendered* consequence is unverified.
- The Epic plugin's "no config reader, no `r.Reflex.*` cvar" claim is **inherited** from
  `reflex_plugin_mount_2026-10-04.md` §3.2–3.3, **not re-derived here**. §2.3's recommendation
  rests on `StreamlineReflex.cpp:728-755` and the `ECVF_ReadOnly` flag at `:39`, both read directly.
