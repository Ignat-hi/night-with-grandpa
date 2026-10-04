# Reflex menu row — design, exact diffs, and the mount verdict

**Lane:** READ-ONLY analysis. **Date:** 2026-10-04. **Nothing was built, run, opened or
modified.** The only file written is this one. `GNMenuSystem.cpp` was **read only** — it is
` M` dirty and owned by another lane; every change to it below is text, not applied.

Predecessor: `Research\reflex_plugin_mount_2026-10-04.md` (620 lines, read in full). Its
plugin forensics are **confirmed** in §4. Its *menu* half was explicitly deferred, and two of
the premises handed to me turn out to be **wrong or incomplete** — §1.2 and §2.4.

**Instrument note.** `rg` is not installed. Every count here is line-by-line
`[System.IO.File]::ReadAllLines` + regex, counting **line hits**. No `.Matches.Count`, no
`Measure-Object -Line`. Every zero is preceded by a control on the same file and method.

---

## 0. THE VERDICT FIRST

### 0.1 Should the `Reflex` plugin be mounted? **NO. Do not mount it.**

Mounting is not a missing mount. It is a **reversal of a deliberate, evidence-backed
reversal** (`Config\DefaultEngine.ini:548-556`), and the two possible outcomes are a
**fight** or a **silent no-op** — never "Reflex works". Full reasoning in §4.

### 0.2 Is the row still worth building? **Yes — and the row is the whole deliverable.**

Reflex is **already ON and available on this machine**, proven in a log written today:

```
E:\GNight\Saved\Logs\NightWithGrandpa.log:2851
LogStreamline: FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1
```

So the objective's real want — *a player can choose their Reflex mode* — is a **menu +
settings-class** task against the **Streamline** plugin, and it is **unbuilt**. This lane
delivers the complete design and exact diffs.

### 0.3 The three things the predecessor's brief got wrong, which change the design

| # | Handed to me | What the source says | Consequence |
|---|---|---|---|
| 1 | "the row is `Mode` 0/1/2, a 3-option row" | `Mode` and `Enable` are **two independent cvars**; `Auto` (ReadOnly, default 1) **overrides both** when DLSS-G is active (`StreamlineReflex.cpp:223`, `:277`) | A 3-option `Mode`-only row is a **half-row**. See §1.3. |
| 2 | "add a Reflex getter/setter" | NVIDIA already ships `UStreamlineLibraryReflex::SetReflexMode/GetReflexMode` (`StreamlineLibraryReflex.h:53-57`), and `GrandpaNight` already depends on the DLSSG twin for exactly this reason (`GrandpaNight.Build.cs:23-29`) | Use the library, not `SetGNCVarInt`. §3.1. |
| 3 | "`IsBooleanRow` requirement drops entirely" — true, but | `IsBooleanRow` **already misclassifies the 8-option `FrameGeneration` row** and is **tested zero times** | A Reflex row must **not** copy the FG pattern. §2.4. |

---

## 1. The cvars

### 1.1 Every `t.Streamline.Reflex.*` cvar — all six, with defaults and flags

The brief asked for "the actual Streamline Reflex cvars … and any suppress cvars". There are
**six**, not two. All declarations are in
`E:\GNight\Plugins\StreamlineCore\Source\StreamlineCore\Private\StreamlineReflex.cpp`
(800 lines, read in full).

| cvar | line | type | **default** | flags | meaning |
|---|---|---|---|---|---|
| `t.Streamline.Reflex.Enable` | `:41-47` | `int32` | **`0`** | `ECVF_RenderThreadSafe` | Master on/off for the **max-tick-rate handler**. Help text: `"Enable Streamline Reflex extension. (default = 0)"` / `"0: Disabled"` / `"1: Enabled)"` (`:44-46`) |
| `t.Streamline.Reflex.EnableLatencyMarkers` | `:49-55` | `int32` | **`1`** | `ECVF_RenderThreadSafe` | PC Latency metrics. `"Enable Streamline PC Latency metrics. (default = 1)"` (`:52`) |
| `t.Streamline.Reflex.Auto` | `:57-63` | `int32` | **`1`** | ⛔ **`ECVF_ReadOnly`** | ⛔ **Force-enables Reflex whenever another SL feature needs it.** `"Enable Streamline Reflex extension when other SL features need it. (default = 1)"` (`:60`). Consumed at `:223` and `:275`. **Not runtime-settable by any means** — `SetGNCVarInt` refuses `ECVF_ReadOnly` at `GNGameUserSettings.cpp:586-594`. |
| `t.Streamline.Reflex.EnableInEditor` | `:65-72` | `bool` | **`true`** | `ECVF_RenderThreadSafe` | Reflex + PC Latency in the editor. Read at `:105`, `:157`, `:215` |
| `t.Streamline.Reflex.Mode` | `:73-80` | `int32` | **`1`** | `ECVF_RenderThreadSafe` | The mode. Help text verbatim (`:76-79`): `"Streamline Reflex mode (default = 1)"`, `"0: off "`, `"1: low latency"`, `"2: low latency with boost"` |
| `t.Streamline.Reflex.HandleMaxTickRate` | `:82-86` | `bool` | **`true`** | `ECVF_Default` | `"Controls whether Streamline Reflex handles frame rate limiting instead of the engine (default = true)"` (`:85`). Read at `:388` |

Plus the one that is **not** `t.`-prefixed, because it is the fork switch:

| cvar | line | type | default | flags |
|---|---|---|---|---|
| `r.Streamline.UnregisterReflexPlugin` | `:33-39` | `bool` | **`true`** | ⛔ `ECVF_ReadOnly` (`:39`) |

**There are no "suppress" cvars in the Streamline plugin** — the four suppress-only `t.*`
cvars the predecessor found (`t.DisableLatencyMarkers`, `t.DisableCustomTickRateHandler`,
`t.DisableLatencyMarkerOptimize`, `t.EnableReflexInEditor`) belong to the **Epic** plugin,
not this one. I did not re-derive that pair; it is not load-bearing for this lane and is
marked **UNVERIFIED-by-inheritance**.

### 1.2 `DefaultEngine.ini:577-578`, quoted exactly

`E:\GNight\Config\DefaultEngine.ini` (898 lines; note AGENTS.md's "864 lines" is stale):

```
577: t.Streamline.Reflex.Enable=1
578: t.Streamline.Reflex.Mode=1
```

Both lines are reached by the engine, proven in today's log:

```
E:\GNight\Saved\Logs\NightWithGrandpa.log:662
LogConfig: CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created
E:\GNight\Saved\Logs\NightWithGrandpa.log:663
LogConfig: CVar [[t.Streamline.Reflex.Mode:1]] deferred - dummy variable created
```

So the shipped state is **Enable=1, Mode=1** = *Reflex on, low latency, no boost.* The
project's own reasoning is at `DefaultEngine.ini:574-576`: *"Mode values
(StreamlineReflex.cpp:74-80): 0 off, 1 low latency, 2 low latency with boost. 1 is the right
default for this project; boost is a frame-pacing crutch and costs power."*

### 1.3 ⛔ What Mode 0/1/2 mean to a player — and the trap that makes a Mode-only row wrong

**Ordinals are exactly 0/1/2**, and they are the `sl::ReflexMode` ordinals verbatim:

`E:\GNight\Plugins\StreamlineCore\Source\ThirdParty\Streamline\include\sl_reflex.h:30-34`
```cpp
30: enum ReflexMode
31: {
32:     eOff,
33:     eLowLatency,
34:     eLowLatencyWithBoost,
```

Player-facing meaning, taken from NVIDIA's own help strings and nothing invented:

| Mode | cvar value | Player-facing label | What it does |
|---|---|---|---|
| **Off** | `0` | `Off` | Reflex contributes nothing. The engine's own frame limiter is in charge. |
| **On** | `1` | `On` (low latency) | Reflex sleeps the CPU in the GPU's queue so input-to-photon is cut. This is the shipped default. |
| **Boost** | `2` | `Boost` (low latency + boost) | As On, plus a **frame-pacing crutch**: Reflex holds a frame at the display's refresh boundary to smooth pacing. Costs power; can add latency on a healthy frame-time. |

**The trap.** `Enable` and `Mode` are separate cvars read by two separate functions, and a
**third, ReadOnly** cvar can overrule both:

```cpp
// StreamlineReflex.cpp:203-206
bool DoActiveStreamlineFeaturesRequireReflex()
{
	return IsDLSSGActive();
}

// StreamlineReflex.cpp:221-230  (inside GetEnabled)
	int32 CVarReflexEnable = CVarStreamlineReflexEnable.GetValueOnAnyThread();
	int32 CVarReflexAuto = CVarStreamlineReflexAuto.GetValueOnAnyThread();
	if ((CVarReflexAuto) != 0 && DoActiveStreamlineFeaturesRequireReflex())
	{
		return true;
	}
	else
	{
		return CVarReflexEnable != 0;
	}

// StreamlineReflex.cpp:274-289  (inside GetFlags)
	int32 CVarReflexMode = FMath::Clamp(CVarStreamlineReflexMode.GetValueOnAnyThread(), sl::eOff, sl::eLowLatencyWithBoost);
	int32 CVarReflexAuto = CVarStreamlineReflexAuto.GetValueOnAnyThread();

	if ((CVarReflexAuto != 0) && DoActiveStreamlineFeaturesRequireReflex() && CVarReflexMode == sl::eOff)
	{
		return uint32(ReflexFlags::ReflexOn);
	}
```

⛔ **So when DLSS Frame Generation is active, a player who picks `Off` gets `On`.** The row
would render "Off", store Off, apply Off, and Reflex would stay on. That is the exact
dishonesty class AGENTS.md §3 trap 8 and §4.1 exist to prevent.

**Is that reachable on this machine? NO — and I proved it rather than assuming it.**
`IsDLSSGActive()` is false here, so `DoActiveStreamlineFeaturesRequireReflex()` is false and
both cvars are read honestly:

```
E:\GNight\Saved\Logs\NightWithGrandpa.log:1438
LogStreamlineAPI: Warning: … dlss_gEntry.cpp:345[updateEmbeddedJSON] Disabling DLSS-G since it is not supported on current hardware
E:\GNight\Saved\Logs\NightWithGrandpa.log:2536
LogStreamlineRHI: SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)
E:\GNight\Saved\Logs\NightWithGrandpa.log:1595
LogStreamlineRHI: LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)
```

`kFeatureDLSS_G` is absent from `LoadedFeatures` (`:1595`) while `kFeatureReflex` is present.
Consistent with the hardware note at `GNGameUserSettings.h:1094-1095` (*"this dev box (i7-12700
+ RTX 3070 Ampere 8 GB)"*) and with `IsFrameGenAvailable()`'s own comment at
`GNGameUserSettings.cpp:1686-1688`, which quotes the same log lines.

⚠️ **But `DefaultEngine.ini:536` sets `r.Streamline.DLSSG.Enable=1`** ("always on"). It is
inert on this Ampere card and would **not** be inert on a 40/50-series build. **Therefore:**
the row is honest here and would lie on a Blackwell card. §3.1's `ApplyReflexSettings`
resolves the request against `GetReflexMode()` after the write and reports a refusal through
`GNNoteUnapplied`, so the menu can say so rather than the row quietly lying. This is a
**forward-looking honesty requirement**, not a hypothetical.

### 1.4 Is Boost available on this hardware? **YES, per the only authority that can answer.**

The plugin's own per-mode query is the project's stated authority for every other row — see
`IsFrameGenAvailable()`'s comment at `GNGameUserSettings.cpp:1689-1690` (*"Query the plugin
rather than inferring from the device name"*) and `IsRayReconstructionAvailable()` at `:833-837`.

`StreamlineLibraryReflex.cpp:101-119`:
```cpp
101: bool UStreamlineLibraryReflex::IsReflexModeSupported(EStreamlineReflexMode ReflexMode)
...
105: 		if (ReflexMode == EStreamlineReflexMode::Off)
106: 		{
107: 			return true;
108: 		}
109: 
110: 		if (!IsReflexSupported()) // that returns false if WITH_STREAMLINE is false 
111: 		{
112: 			return false;
113: 		}
114: 
115: 		return true; // TODO, right now Enabled and Boost
```

`IsReflexSupported()` (`:27-30`) → `UStreamlineLibrary::IsStreamlineFeatureSupported(TEXT("Reflex"))`.
Today's log answers it twice:

```
E:\GNight\Saved\Logs\NightWithGrandpa.log:1451
LogStreamlineAPI: … pluginManager.cpp:1193[loadPlugins] P100 - sl.reflex
E:\GNight\Saved\Logs\NightWithGrandpa.log:2842
LogStreamlineRHI: SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)
```

⇒ `GetSupportedReflexModes()` returns **{Off, Enabled, Boost}** on this box. All three modes
are offered. **That is the library-level answer and it is verified.**

⚠️ **`UNVERIFIED`: whether Boost actually *engages* at runtime.** `IsReflexModeSupported` is
NVIDIA's own coarse gate — `:115`'s `// TODO, right now Enabled and Boost` says outright that
Enabled and Boost are not distinguished. Real Boost engagement depends on driver/display state
(refresh-rate reporting, G-Sync/FreeSync interaction) which I cannot measure read-only. The
honest claim is **"the plugin reports all three modes supported on this GPU"**, not "Boost
visibly reduces latency here." The §5 evidence plan is built to settle the second claim.

ⓘ One more measured fact, since it affects a possible future row: the flash indicator is
**driver-controlled**, so the in-engine setter is dead. `StreamlineReflex.cpp:649` —
`"FStreamlineFlashIndicator… SetFlashIndicatorEnabled is obsolete and non-functional. The
Reflex Flash Indicator is configured by the NVIDIA GeForce Experience overlay"`, and the log
confirms it: `NightWithGrandpa.log:2852` `… flashIndicatorDriverControlled=1`.

---

## 2. The row design

### 2.1 The enums, as they stand

`GNMenuSystem.h` (822 lines) — `EGNSettingKind` at `:193-223`, **14 members, ordinals 0-13**,
`HDROutput` last at `:222` (no trailing comma). Its doc block is load-bearing and I am obeying it:

> `:190-192` — *"ordinal compatibility with configs already on player disks while only a handful
> are distinct behaviours, and re-deriving that collapse in a second place is how a menu drifts
> from what the class actually does."*

⇒ **Append `Reflex` LAST, ordinal 14. Never insert mid-enum.**

`EGNScalarKind` at `:227-236` — **3 members** (`HDRPaperWhiteNits`, `HDRPeakNits`,
`HDRUILevel`). A Reflex mode is a **discrete choice**, so it belongs in `EGNSettingKind`.
**No `EGNScalarKind` change.** ✅ the predecessor was right about this.

### 2.2 Does a 3-option discrete row type already exist? **YES — and an 8-option one too.**

`FGNSettingsRow` (`GNMenuSystem.h:240-283`) is already fully N-option and needs **no change**:

```cpp
256: 	/** Option values in display order, cast to this kind's own underlying
257: 	 *  type. Resolution is packed (see GetResolutionValue); ResolutionScale and
258: 	 *  FrameRateLimit are plain numbers; every other row is an enum ordinal. */
259: 	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Menu")
260: 	TArray<int32> OptionValues;
```

**`FrameGeneration` is the working template** — `GNMenuSystem.cpp:1440-1459`, quoted verbatim:

```cpp
1440: 	case EGNSettingKind::FrameGeneration:
1441: 	{
1442: 		// The plugin's own per-mode support list, so the dropdown can never
1443: 		// offer a mode the hardware will refuse. IsFrameGenAvailable() stays
1444: 		// the "does the feature exist at all" gate; the list only says which
1445: 		// modes.
1446: 		const TArray<EGN_FrameGenMode> Supported = Settings->GetSupportedFrameGenModes();
1447: 		for (const EGN_FrameGenMode Mode : Supported)
1448: 		{
1449: 			Row.OptionValues.Add(static_cast<int32>(Mode));
1450: 		}
1451: 		Row.SelectedIndex = GNMenuPrivate::FindIndex(
1452: 			Row.OptionValues, static_cast<int32>(Settings->GetFrameGenMode()));
1453: 		if (!Settings->IsFrameGenAvailable() || Row.OptionValues.Num() <= 1)
1454: 		{
1455: 			Row.bSelectable = false;
1456: 			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
1457: 		}
1458: 		break;
1459: 	}
```

Three things to copy from this: the dynamic option list, `FindIndex` for `SelectedIndex`
(honest `INDEX_NONE` when the stored value is not an option — documented as a real case at
`GNMenuSystem.h:262-265`), and the `OptionValues.Num() <= 1` grey-out that keeps a
compiled-out build from shipping an empty dropdown.

### 2.3 DLSS Ray Reconstruction end to end — all five sites, quoted

| # | What | File:line | Text |
|---|---|---|---|
| 1 | enum member | `GNMenuSystem.h:218` | `RayReconstruction	UMETA(DisplayName = "DLSS Ray Reconstruction"),` |
| 2 | stable name | `GNMenuSystem.cpp:273` | `case EGNSettingKind::RayReconstruction:	return TEXT("RayReconstruction");` |
| 3 | row list | `GNMenuSystem.cpp:1149` | `EGNSettingKind::RayReconstruction,` |
| 4 | row build | `GNMenuSystem.cpp:1429-1438` | options `{0,1}`, index from `IsRayReconstructionEnabled()`, greyed by `IsRayReconstructionAvailable()` |
| 5 | apply | `GNMenuSystem.cpp:1596-1601` | `Settings.SetRayReconstruction(Value != 0);` |

Row build (`:1429-1438`):
```cpp
1429: 	case EGNSettingKind::RayReconstruction:
1430: 		Row.OptionValues.Add(0);
1431: 		Row.OptionValues.Add(1);
1432: 		Row.SelectedIndex = Settings->IsRayReconstructionEnabled() ? 1 : 0;
1433: 		if (!Settings->IsRayReconstructionAvailable())
1434: 		{
1435: 			Row.bSelectable = false;
1436: 			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
1437: 		}
1438: 		break;
```

Apply (`:1596-1601`):
```cpp
1596: 	case EGNSettingKind::RayReconstruction:
1597: 		// Same reason as the AA row: the denoiser mode is only meaningful while
1598: 		// DLSS is live, so deciding it is deciding DLSS state
1599: 		// (GNGameUserSettings.h:445-451).
1600: 		Settings.SetRayReconstruction(Value != 0);
1601: 		break;
```

Settings-class end (`GNGameUserSettings.cpp:1571-1577`):
```cpp
1571: void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)
1572: {
1573: 	// Same handover, different cvar: the denoiser mode is only meaningful while
1574: 	// DLSS is live, so deciding RR is deciding DLSS state too.
1575: 	bRayReconstruction = bEnabled;
1576: 	bGNDLSSSurfaceOwned = true;
1577: }
```

Registration → build → select → apply, end to end:
`GetDiscreteSettingRows()` `:1132-1153` → `DescribeSetting()` `:1190` (switch `:1407-1480`) →
`SelectSetting()` `:1485` (switch `:1535-1614`) → `ApplyAndSaveSettings()` `:1617`, defined `:1765`.

Persistence is `UPROPERTY(Config, EditAnywhere, …)` — `GNGameUserSettings.h:1082-1083`
(`bRayReconstruction`) and `:1091-1092` (`FrameGenMode`). Verified on disk:
`E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini:43` → `bRayReconstruction=True`.

### 2.4 ⛔ The exact enum additions required — and a live defect in the FG row

**A Reflex row needs a real `UENUM`, and here is the proof, not the assertion.**

The widget resolves an option's text in this order (`GNMenuWidget.cpp:655-710`):
1. `:668-690` a `switch (Row.Kind)` for DisplayMode / Resolution / ResolutionScale / FrameRateLimit
2. `:692-699` `if (IsBooleanRow(Row.Kind))` → returns **"On" / "Выкл."-style** pair
3. `:709` `return EnumText(OptionEnumFor(Row.Kind), Value);`

So a row that is **neither** in the `:668` switch **nor** boolean **nor** has an
`OptionEnumFor` entry falls to `EnumText(nullptr, Value)`, and `EnumText` is explicit that
this yields a bare number (`GNMenuWidget.cpp:120-132`):

```cpp
120: 	FText EnumText(const UEnum* Enum, int64 Value)
121: 	{
122: 		if (Enum != nullptr)
123: 		{
124: 			const FText Name = Enum->GetDisplayNameTextByValue(Value);
125: 			if (!Name.IsEmpty())
126: 			{
127: 				return Name;
128: 			}
129: 		}
130: 		// No display name: show the value. A number is honest; a guess is not.
131: 		return FText::FromString(FString::Printf(TEXT("%lld"), Value));
132: 	}
```

⇒ **A Reflex row with no `OptionEnumFor` entry renders its options as the literal digits
`0` / `1` / `2`.** That is the "can the player read it?" failure from AGENTS.md §4.1 — legible
pixels, zero meaning. **So yes, a new `UENUM` is genuinely required**, exactly as the brief
anticipated:

```cpp
// NEW — in GNGameUserSettings.h, beside EGN_FrameGenMode (:227-253)
UENUM(BlueprintType)
enum class EGN_ReflexMode : uint8
{
	Off		UMETA(DisplayName = "Off"),
	/** t.Streamline.Reflex.Mode = 1. The shipped default. */
	On		UMETA(DisplayName = "On"),
	/** t.Streamline.Reflex.Mode = 2. A frame-pacing crutch; costs power. */
	Boost	UMETA(DisplayName = "Boost")
};
```

…plus one line in `GNMenuWidget.cpp`'s `OptionEnumFor` (`:45-57`), mirroring `:54`:

```cpp
case EGNSettingKind::Reflex:			return StaticEnum<EGN_ReflexMode>();
```

⚠️ **Do NOT reuse NVIDIA's `EStreamlineReflexMode` as the option type.** Two reasons, both
verified:

1. ⛔ **Its ordinals are 0 / 1 / 3, not 0 / 1 / 2.**
   `StreamlineLibraryReflex.h:31-37`:
   ```cpp
   31: UENUM(BlueprintType)
   32: enum class EStreamlineReflexMode : uint8
   33: {
   34: 	Off = 0 UMETA(DisplayName = "Off"),
   35: 	Enabled = 1 UMETA(DisplayName = "Enabled"),
   36: 	Boost = 3 UMETA(DisplayName = "Boost")
   37: };
   ```
   `3` is the **bitmask** encoding (`ReflexBoost = EnabledBit | BoostBit`,
   `StreamlineReflex.h:55`), not the cvar's ordinal. NVIDIA's own code bridges the two and its
   `static_assert`s say so (`StreamlineLibraryReflex.cpp:41-43`). Letting a `3` reach a player's
   `GameUserSettings.ini` as an option value would put a number in a config that means
   something else to the cvar.
2. Its `DisplayName`s are **English and untranslatable** (`:34-36`), so the option column
   would be English in a Russian menu — the "half done screen" that
   `GNMenuWidgetTests.cpp:2348-2350` calls out by name.

**A project-local enum, mirroring `EGN_FrameGenMode`, is the right call** — same shape, same
`To…`/`From…` converter discipline, contiguous 0/1/2 ordinals, and copy this project owns.

#### ⛔ SECONDARY FINDING — `IsBooleanRow` misclassifies Frame Generation, and nothing tests it

`GNMenuWidget.cpp:59-73`, quoted verbatim:
```cpp
59: 	/** True for the discrete rows whose options are 0/1 rather than an enum. */
60: 	bool IsBooleanRow(EGNSettingKind Kind)
61: 	{
62: 		switch (Kind)
63: 		{
64: 		case EGNSettingKind::VSync:
65: 		case EGNSettingKind::HardwareRayTracing:
66: 		case EGNSettingKind::RayReconstruction:
67: 		case EGNSettingKind::FrameGeneration:
68: 		case EGNSettingKind::HDROutput:
69: 			return true;
```

`:67` lists **`FrameGeneration`**, whose options are the 8 `EGN_FrameGenMode` ordinals
(`GNMenuSystem.cpp:1446-1450`, `GNGameUserSettings.h:228-253`). The doc comment at `:59` says
*"whose options are 0/1"*, so **the function contradicts its own stated contract**, and
because `:692` fires **before** `:709`, FrameGeneration can never reach its
`OptionEnumFor` entry at `:54`.

**Consequence: the DLSS Frame Generation row renders every one of its eight modes as either
"Вкл." or "Выкл."** — so a player who selected `4X` cannot tell it from `Off`. This is a
**render-only defect, invisible to field assertions**, precisely the class AGENTS.md §4.1
documents.

**It is untested, and I proved the instrument before claiming the zero:**
- `IsBooleanRow` across all 21 files in `Source\GrandpaNight\Tests\*.cpp` → **0 hits**,
  against a control of **2 hits** in `GNMenuWidget.cpp` (`:60`, `:692`) on the same method.
- `GNMenuTextForOption` is called **10** times in the suite, and the rows passed are only
  `VSync` (`:2352`), `FrameRateLimit` (`:2361`), `QualityTier`-orphan (`:2375`) and
  `DisplayMode` (`:2388`). **No enum-backed row's option text is asserted anywhere.**
- `GNMenuWidgetTests.cpp:1010-1011` (`WithRenderedValue == SettingRows`) would **not** catch
  it: `"2"` is not empty. It is a non-empty check, not a meaningfulness check.

**The one-line fix is deleting `:67`** — FG then renders real `DisplayName`s via `:709`. I am
**not** folding that into the Reflex diff: it trades wrong-but-short strings for
correct-but-English ones, which is a copy decision for the owning lane. Flagged, not applied.

⚠️ **One coverage claim in `GNMenuWidget.cpp` does not hold.** `:706-708` says
*"EveryMenuStringHasARussianTranslation knows which keys fall through here and asserts only
that the fall-through is the known list, so a new one has to be added deliberately."* The
test exists as `FGNMenuEveryStringHasARussianTranslation` (`:2232`, not the name written at
`:706`), and I read it end to end — `:2347-2395` is its entire option-column section, and
**there is no fall-through list**. So a new enum-backed row's option text would be
**neither asserted-translated nor asserted-known-English**: simply unchecked. §3.3 adds the
assertion that should exist.

---

## 3. The exact diffs — text only, NOT applied

### 3.0 File ownership, from `git status --porcelain` this session

| File | State | May I write it? |
|---|---|---|
| `Source/GrandpaNight/GNMenuSystem.cpp` | **` M` DIRTY** | ⛔ **NO — text only.** §3.2 |
| `Source/GrandpaNight/GNMenuSystem.h` | clean | ✅ (not written this lane) |
| `Source/GrandpaNight/GNMenuWidget.cpp` | clean | ✅ (not written this lane) |
| `Source/GrandpaNight/GNGameUserSettings.h` | clean | ✅ (not written this lane) |
| `Source/GrandpaNight/GNGameUserSettings.cpp` | clean | ✅ (not written this lane) |
| `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` | clean | ✅ (not written this lane) |
| `Source/GrandpaNight/GrandpaNight.Build.cs` | ⛔ **became ` M` mid-session** — see below | ⛔ **NO — text only** |

**Nothing below was applied.** This lane wrote exactly one file: this one.

⛔ **`GrandpaNight.Build.cs` was modified by ANOTHER lane while I was reading it.** It was clean
in my first `git status --porcelain` and is ` M` in my last. `git diff` attributes it to a
**cloth/D4 lane** — 61 insertions of `DynamicMesh`, `MeshConversionEngineTypes`,
`SkeletalMeshDescription`, `AnimationCore`, `GeometryCore` for position-based skin-weight
transfer, landing at `:107-173`. **Not mine; I only ever `read` that file.**

**It does not collide with §3.1.2, but the hunk must be re-anchored.** That lane edited
`PrivateDependencyModuleNames`; my Reflex hunk targets `PublicDependencyModuleNames` at `:29`.
Still: **re-verify `:26-29` against the live file before applying**, because a 61-line insert
elsewhere in the same file means line-anchored hunks are no longer trustworthy. Apply by
symbol (`PublicDependencyModuleNames`, the `"StreamlineDLSSGBlueprint"` entry), not by line
number — which is the same rule AGENTS.md §2.4 states for a rotating log, applied here to a
file another agent is holding open.

✅ **Re-verified after the fact, so the hunk above is usable as written:** the file grew
**159 → 173 lines** and `PublicDependencyModuleNames` is still at `:12` with
`"StreamlineDLSSGBlueprint"` still at `:29`. The cloth lane's 61 lines all landed below
`:107`. My `:26-29` anchor is intact — but that is luck, not a method, which is why the
symbol-anchored rule above is the one to follow.

---

### 3.1 (a) `GNGameUserSettings` — the getter/setter, and why it goes through the plugin library

#### 3.1.1 The reason `SetGNCVarInt` is the WRONG tool here

Three measured facts, each of which independently rules out the raw-cvar path:

1. ⛔ **The 3-vs-2 encoding.** Writing `t.Streamline.Reflex.Mode = 3` for Boost (NVIDIA's
   ordinal) would be **out of range** for a cvar whose valid set is 0..2. It would *appear* to
   work only because `GetFlags()` clamps: `StreamlineReflex.cpp:274` —
   `FMath::Clamp(..., sl::eOff, sl::eLowLatencyWithBoost)` → 3 becomes 2. **Working by
   accident, via a clamp, is not a design.**
2. ⛔ **`SetReflexMode` writes at `ECVF_SetByCommandline` (0x07).**
   `StreamlineLibraryReflex.cpp:72-73` calls `SetEnabled`/`SetFlags`, which do
   `CVarStreamlineReflexEnable->Set(bInEnabled, ECVF_SetByCommandline)` (`:199`) and
   `CVarStreamlineReflexMode->Set(..., ECVF_SetByCommandline)` (`:259`/`:263`/`:267`).
   Once anything has set these at 0x07, `SetGNCVarInt`'s `ECVF_SetByGameSetting` (0x03) write
   is **refused by `CanChange`** — and `SetGNCVarInt` would then log the mismatch warning at
   `GNGameUserSettings.cpp:610-613` on *every* subsequent toggle. First toggle works, rest
   silently fail.
3. ✅ **The project already decided this shape for the DLSSG twin.**
   `GrandpaNight.Build.cs:23-28`:
   > `// NVIDIA DLSS 4.5 plugin (E:\GNight\Plugins) - required for`
   > `// UStreamlineLibraryDLSSG, which is the ONLY way to select a`
   > `// Frame Generation mode: there is no cvar for it. The mode is`
   > `// exposed as EStreamlineDLSSGMode (Off/Auto/OnDynamic/2X..6X) and`
   > `// SetDLSSGMode() writes the cvars itself. Omit this and the`
   > `// Dynamic-MFG default below cannot compile.`

   and `GNGameUserSettings.cpp:1848` — `UStreamlineLibraryDLSSG::SetDLSSGMode(Desired);`

⇒ **Use `UStreamlineLibraryReflex`.** It is the same argument, the same module family, and it
handles the encoding.

#### 3.1.2 `GrandpaNight.Build.cs` — one line, required

```diff
--- a/Source/GrandpaNight/GrandpaNight.Build.cs
+++ b/Source/GrandpaNight/GrandpaNight.Build.cs
@@ -26,7 +26,11 @@
             // exposed as EStreamlineDLSSGMode (Off/Auto/OnDynamic/2X..6X) and
             // SetDLSSGMode() writes the cvars itself. Omit this and the
             // Dynamic-MFG default below cannot compile.
-            "StreamlineDLSSGBlueprint"
+            "StreamlineDLSSGBlueprint",
+            // NVIDIA Reflex, for UStreamlineLibraryReflex. Same argument as the
+            // line above: SetReflexMode() is the only writer that translates the
+            // Boost ordinal (3, StreamlineLibraryReflex.h:36) into the cvar's own
+            // range (0..2, StreamlineReflex.cpp:77-79), and it writes at
+            // ECVF_SetByCommandline so a later 0x03 SetGNCVarInt cannot override it.
+            "StreamlineReflexBlueprint"
         });
```

#### 3.1.3 `GNGameUserSettings.h` — enum, accessors, property

```diff
--- a/Source/GrandpaNight/GNGameUserSettings.h
+++ b/Source/GrandpaNight/GNGameUserSettings.h
@@ -227,6 +227,20 @@
 UENUM(BlueprintType)
 enum class EGN_FrameGenMode : uint8
 {
 	Off		UMETA(DisplayName = "Off"),
@@ -253,6 +267,32 @@
 	X4		UMETA(DisplayName = "4X"),
 };
+
+/**
+ * NVIDIA Reflex mode, as the PLAYER chooses it. Three options, not a boolean:
+ * Reflex is a shipped default (t.Streamline.Reflex.Enable=1 / Mode=1 at
+ * DefaultEngine.ini:577-578), so the honest control is Off / On / Boost and a
+ * two-state toggle would hide Boost entirely.
+ *
+ * Ordinals are 0/1/2 = sl::ReflexMode (sl_reflex.h:32-34), deliberately NOT
+ * NVIDIA's own EStreamlineReflexMode, whose Boost is 3 (StreamlineLibraryReflex.h:36)
+ * because it is a bitmask. EGNGameUserSettings::ApplyReflexSettings owns the
+ * translation, the same way ToStreamlineMode() owns it for frame generation.
+ */
+UENUM(BlueprintType)
+enum class EGN_ReflexMode : uint8
+{
+	Off		UMETA(DisplayName = "Off"),
+	/** t.Streamline.Reflex.Mode = 1. The project's shipped default. */
+	On		UMETA(DisplayName = "On"),
+	/** t.Streamline.Reflex.Mode = 2. A frame-pacing crutch; costs power. */
+	Boost	UMETA(DisplayName = "Boost")
+};
 
 /**
  * Owns the menu state machine, the real pause, the input-mode switch and the
```

Accessors, after `SetFrameGenMode` (`GNGameUserSettings.h:615`):

```diff
@@ -613,6 +641,34 @@
 	UFUNCTION(BlueprintCallable, Category = "Graphics|NVIDIA")
 	void SetFrameGenMode(EGN_FrameGenMode NewMode);
+
+	/** False when the GPU/driver cannot do Reflex at all. Grey the row on false.
+	 *  No hardware floor is claimed: the plugin's own query is the authority,
+	 *  the same rule IsFrameGenAvailable() follows (GNGameUserSettings.cpp:1689-1690). */
+	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
+	bool IsReflexAvailable() const;
+
+	/** The modes the plugin reports supported, for populating the dropdown.
+	 *  Guaranteed non-empty and to contain Off, because the plugin's own list is
+	 *  empty on a build where Streamline is compiled out (WITH_STREAMLINE=0) and an
+	 *  empty dropdown with no Off row is a control the player cannot leave - the
+	 *  identical floor GetSupportedFrameGenModes() enforces (…cpp:1738-1741). */
+	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
+	TArray<EGN_ReflexMode> GetSupportedReflexModes() const;
+
+	/** The REQUESTED mode. What the player picked, which is what the row shows. */
+	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
+	EGN_ReflexMode GetReflexMode() const;
+
+	UFUNCTION(BlueprintCallable, Category = "Graphics|NVIDIA")
+	void SetReflexMode(EGN_ReflexMode NewMode);
+
+	/** What is IN FORCE, read back through the plugin. Differs from
+	 *  GetReflexMode() whenever t.Streamline.Reflex.Auto overrode the request,
+	 *  which it does whenever DLSS-G is active (StreamlineReflex.cpp:223,:277). */
+	UFUNCTION(BlueprintPure, Category = "Graphics|NVIDIA")
+	EGN_ReflexMode GetAppliedReflexMode() const;
+
+	void ApplyReflexSettings();
```

Property, after `FrameGenMode` (`GNGameUserSettings.h:1091-1092`):

```diff
@@ -1090,6 +1146,12 @@
 	 * Low/Reference tier implies nothing about it. What this line prevents is the
 	 * ordering bug the rest of this function is full of: without it, a tier apply
 	 * would re-derive every cvars-backed setting and silently leave FG holding
 	 * whatever the last full settings apply put there, so the class would have no
 	 * single point at which "everything requested is in force" is true.
 	 */
 	UPROPERTY(Config, EditAnywhere, Category = "Graphics|NVIDIA")
 	EGN_FrameGenMode FrameGenMode = EGN_FrameGenMode::Dynamic;
+
+	/** Default On, matching the project's shipped t.Streamline.Reflex.Mode=1
+	 *  (DefaultEngine.ini:578). Not a literal in spirit: this UPROPERTY and
+	 *  SetToDefaults() must agree, or "Restore Defaults" silently drifts. */
+	UPROPERTY(Config, EditAnywhere, Category = "Graphics|NVIDIA")
+	EGN_ReflexMode ReflexMode = EGN_ReflexMode::On;
```

#### 3.1.4 `GNGameUserSettings.cpp` — implementation, apply hook, restore-defaults line

```diff
--- a/Source/GrandpaNight/GNGameUserSettings.cpp
+++ b/Source/GrandpaNight/GNGameUserSettings.cpp
@@ -12,6 +12,10 @@
 #include "Engine/GameUserSettings.h"
+#include "StreamlineLibraryReflex.h"
```

```diff
@@ -1855,6 +1859,12 @@
 void UGNGameUserSettings::ApplyNonResolutionSettings()
 {
 	Super::ApplyNonResolutionSettings();
 	ApplyGraphicsSettings();
+	// Reflex rides the same path as frame generation, for the same reason: the
+	// mode is applied through the plugin library rather than a raw cvar, so it
+	// cannot live inside ApplyGraphicsSettings' cvar map. Without this a player
+	// who chose Boost once would find it gone on the next launch, because the
+	// value would sit in the config as a number nothing reads.
+	ApplyReflexSettings();
 	// Frame generation is applied through the plugin library, not a cvar, so it
 	// cannot live inside ApplyGraphicsSettings' cvar map. It goes here so a
 	// normal settings apply carries it.
 	ApplyFrameGenSettings();
```

```diff
@@ -1898,6 +1908,10 @@
 	Super::SetToDefaults();
 
 	GIMode = EGN_GIMode::LumenHW;
 	ReflectionsMode = EGN_Reflections::RayTraced;
 	ShadowsMode = EGN_Shadows::VSM;
 	AAMode = EGN_AAMode::TSR;
 	bRayReconstruction = true;
+	// ⚠ SAME "Restore Defaults left it alone" BUG FrameGenMode's comment above
+	// describes. Every Config property this class owns is re-asserted here, so a
+	// property added without a matching line here survives a restore. The value is
+	// the UPROPERTY initialiser's, for the same drift reason.
+	ReflexMode = EGN_ReflexMode::On;
 	// ⚠ THIS WAS MISSING, and it is the one a player would notice: every other
```

The new function, appended after `ApplyFrameGenSettings()` (which ends at `:1851`):

```cpp
// ---------------------------------------------------------------------------
// Reflex. Three options, not a boolean, and the reason is the shipped default:
// DefaultEngine.ini:577-578 already ships Enable=1 / Mode=1, so the control the
// player needs is Off / On / Boost.
// ---------------------------------------------------------------------------

/** EGN_ReflexMode -> the plugin's enum. The ONLY place the 0/1/2 vs 0/1/3
 *  mismatch is allowed to live. */
static EStreamlineReflexMode ToStreamlineReflexMode(EGN_ReflexMode Mode)
{
	switch (Mode)
	{
		case EGN_ReflexMode::Off:		return EStreamlineReflexMode::Off;
		case EGN_ReflexMode::On:		return EStreamlineReflexMode::Enabled;
		case EGN_ReflexMode::Boost:	return EStreamlineReflexMode::Boost;
		default:						return EStreamlineReflexMode::Off;
	}
}

static EGN_ReflexMode FromStreamlineReflexMode(EStreamlineReflexMode Mode)
{
	switch (Mode)
	{
		case EStreamlineReflexMode::Enabled:	return EGN_ReflexMode::On;
		case EStreamlineReflexMode::Boost:		return EGN_ReflexMode::Boost;
		default:								return EGN_ReflexMode::Off;
	}
}

bool UGNGameUserSettings::IsReflexAvailable() const
{
	// The plugin's own query, not the device name - the rule IsFrameGenAvailable
	// states at :1689-1690. IsReflexSupported returns false rather than crashing
	// when Streamline is compiled out (StreamlineLibraryReflex.cpp:110 comment),
	// so this is safe on every platform.
	return UStreamlineLibraryReflex::IsReflexSupported();
}

TArray<EGN_ReflexMode> UGNGameUserSettings::GetSupportedReflexModes() const
{
	TArray<EGN_ReflexMode> Result;
	for (const EStreamlineReflexMode Mode : UStreamlineLibraryReflex::GetSupportedReflexModes())
	{
		// AddUnique, not Add: this array is the source of a UI list, and a
		// duplicated row is a bug the player sees rather than one we log.
		Result.AddUnique(FromStreamlineReflexMode(Mode));
	}
	// The floor. On a build where Streamline is compiled out the plugin's list is
	// empty, and an empty dropdown with no Off row is a control the player cannot
	// leave. Same repair, same reason, as GetSupportedFrameGenModes (:1738-1741).
	if (!Result.Contains(EGN_ReflexMode::Off))
	{
		Result.Insert(EGN_ReflexMode::Off, 0);
	}
	return Result;
}

EGN_ReflexMode UGNGameUserSettings::GetReflexMode() const
{
	return ReflexMode;
}

void UGNGameUserSettings::SetReflexMode(EGN_ReflexMode NewMode)
{
	// A pure field write, matching SetFrameGenMode (:1750-1758) and the five
	// graphics setters. The apply is ApplyReflexSettings' job, not the setter's.
	ReflexMode = NewMode;
}

EGN_ReflexMode UGNGameUserSettings::GetAppliedReflexMode() const
{
	if (!UStreamlineLibraryReflex::IsReflexSupported())
	{
		return EGN_ReflexMode::Off;
	}
	return FromStreamlineReflexMode(UStreamlineLibraryReflex::GetReflexMode());
}

void UGNGameUserSettings::ApplyReflexSettings()
{
	// No Reflex-capable GPU. Nothing to write, nothing to report: Off is the
	// truth, the row is already greyed by IsReflexAvailable(), and writing
	// blind would be claiming to control a feature the plugin already disabled.
	if (!UStreamlineLibraryReflex::IsReflexSupported())
	{
		return;
	}

	EGN_ReflexMode Desired = ReflexMode;

	// Resolve the request against what the hardware will actually accept. Off is
	// never substituted away and a supported mode is never swapped for a
	// different one: handing a player who pressed Boost a different mode is a lie
	// by omission, which is the exact policy ApplyFrameGenSettings states at
	// :1796-1802 for an explicit multiplier.
	if (!UStreamlineLibraryReflex::IsReflexModeSupported(ToStreamlineReflexMode(Desired)))
	{
		Desired = EGN_ReflexMode::Off;
		// Reported under t.Streamline.Reflex.Mode, the cvar that actually carries
		// the mode, and the one the plugin writes first.
		GNNoteUnapplied(TEXT("t.Streamline.Reflex.Mode"));
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: Reflex mode %d is not supported by this GPU; resolved to Off rather than ")
			TEXT("substituting a different mode. GetUnappliedCVarNames() reports it."),
			static_cast<int32>(Desired));
	}

	// The library writes both cvars itself - t.Streamline.Reflex.Mode (0/1/2) and
	// t.Streamline.Reflex.Enable - at ECVF_SetByCommandline, and it owns the
	// Boost(3) -> cvar(2) translation we must not reimplement (…Reflex.cpp:72-73).
	UStreamlineLibraryReflex::SetReflexMode(ToStreamlineReflexMode(Desired));

	// Read the request back through the SAME path the plugin's tick handler uses.
	// This is not belt-and-braces: t.Streamline.Reflex.Auto is ECVF_ReadOnly
	// (StreamlineReflex.cpp:63) and defaults to 1, so whenever DLSS Frame
	// Generation is active it forces Reflex On regardless of what was just asked
	// for (:223, :277). On an RTX 40/50-series build a player who picks Off gets
	// On, and the row would be lying. Comparing the two is what turns that from a
	// silent lie into a report the menu already knows how to render
	// (UI_SPEC.md §6.9, per the FrameGen comment at :1800-1802).
	const EGN_ReflexMode Applied = GetAppliedReflexMode();
	if (Applied != Desired)
	{
		GNNoteUnapplied(TEXT("t.Streamline.Reflex.Mode"));
		UE_LOG(LogTemp, Warning,
			TEXT("GN settings: Reflex mode %d was requested but %d is in force. ")
			TEXT("t.Streamline.Reflex.Auto is ECVF_ReadOnly and forces Reflex on while DLSS-G is active."),
			static_cast<int32>(Desired), static_cast<int32>(Applied));
	}
}
```

⚠️ **One thing this deliberately does NOT do:** it does not write
`t.Streamline.Reflex.EnableLatencyMarkers` (`:49-55`, default 1) or
`t.Streamline.Reflex.HandleMaxTickRate` (`:82-86`, default true). Both are shipped-on and
neither is a player-facing choice; Reflex Boost is meaningless without the tick-rate handler,
and turning that off would be a diagnostic switch, not a setting.

---

### 3.2 (b) `GNMenuSystem.cpp` — ⛔ DIRTY FILE, TEXT ONLY, NOT APPLIED

**All four hunks below land in `Source/GrandpaNight/GNMenuSystem.cpp`, which is ` M` dirty and
owned by another lane. I read it and wrote nothing.** Hand these over as-is.

#### (b1) Stable name — insert after `:275`

```diff
--- a/Source/GrandpaNight/GNMenuSystem.cpp
+++ b/Source/GrandpaNight/GNMenuSystem.cpp
@@ -273,6 +273,7 @@
 	case EGNSettingKind::RayReconstruction:	return TEXT("RayReconstruction");
 	case EGNSettingKind::FrameGeneration:		return TEXT("FrameGeneration");
 	case EGNSettingKind::HDROutput:			return TEXT("HDROutput");
+	case EGNSettingKind::Reflex:				return TEXT("Reflex");
 	default:									return TEXT("Unknown");
 	}
 }
```

#### (b2) Row list — insert after `:1151`

```diff
@@ -1149,7 +1149,8 @@
 		EGNSettingKind::AntiAliasing,
 		EGNSettingKind::RayReconstruction,
 		EGNSettingKind::FrameGeneration,
-		EGNSettingKind::HDROutput
+		EGNSettingKind::HDROutput,
+		EGNSettingKind::Reflex
 	};
 }
```

#### (b3) Row build — insert after `:1479` (end of the `HDROutput` case, before the switch's `}` at `:1480`)

```diff
@@ -1476,6 +1476,29 @@
 			Row.bSelectable = false;
 			Row.Blocker = EGNSettingBlocker::NotActiveOnThisDisplay;
 		}
 		break;
+
+	case EGNSettingKind::Reflex:
+	{
+		// THREE options, not two. Reflex ships ON (DefaultEngine.ini:577-578), so
+		// a 0/1 row would hide Boost from a player who can reach it. This is the
+		// same shape as the FrameGeneration row above: the plugin's own per-mode
+		// list, so the dropdown can never offer a mode the hardware will refuse.
+		const TArray<EGN_ReflexMode> Supported = Settings->GetSupportedReflexModes();
+		for (const EGN_ReflexMode Mode : Supported)
+		{
+			Row.OptionValues.Add(static_cast<int32>(Mode));
+		}
+		Row.SelectedIndex = GNMenuPrivate::FindIndex(
+			Row.OptionValues, static_cast<int32>(Settings->GetReflexMode()));
+		// The Num() <= 1 arm matters: on a build where Streamline is compiled out
+		// the plugin's list is empty and GetSupportedReflexModes repairs it to
+		// {Off} only, which is a control the player cannot leave.
+		if (!Settings->IsReflexAvailable() || Row.OptionValues.Num() <= 1)
+		{
+			Row.bSelectable = false;
+			Row.Blocker = EGNSettingBlocker::NotOnThisHardware;
+		}
+		break;
+	}
 	}
 
 	return Row;
 }
```

#### (b4) Apply — insert after `:1605`

```diff
@@ -1603,6 +1603,11 @@
 	case EGNSettingKind::FrameGeneration:
 		Settings.SetFrameGenMode(static_cast<EGN_FrameGenMode>(Value));
 		break;
+
+	case EGNSettingKind::Reflex:
+		// The enum, not Value != 0: this row has THREE options and Boost is a
+		// real third state, so a boolean collapse here would silently drop it.
+		Settings.SetReflexMode(static_cast<EGN_ReflexMode>(Value));
+		break;
 
 	case EGNSettingKind::HDROutput:
```

#### (b5) `GNMenuWidget.cpp` — the two lines that make the row legible

`GNMenuWidget.cpp` is **CLEAN**. Still not written this lane; supplied as text.

```diff
--- a/Source/GrandpaNight/GNMenuWidget.cpp
+++ b/Source/GrandpaNight/GNMenuWidget.cpp
@@ -52,6 +52,7 @@
 		case EGNSettingKind::QualityTier:			return StaticEnum<EGN_QualityTier>();
 		case EGNSettingKind::AntiAliasing:			return StaticEnum<EGN_AAMode>();
 		case EGNSettingKind::FrameGeneration:		return StaticEnum<EGN_FrameGenMode>();
+		case EGNSettingKind::Reflex:				return StaticEnum<EGN_ReflexMode>();
 		default:									return nullptr;
 		}
 	}
@@ -60,13 +61,13 @@
-	/** True for the discrete rows whose options are 0/1 rather than an enum. */
+	/** True for the discrete rows whose options are 0/1 rather than an enum.
+	 *  ⛔ Reflex is deliberately NOT here: it has three options, and listing it
+	 *  would render all three as "On"/"Off", making Boost indistinguishable from
+	 *  On. It gets its option text from OptionEnumFor above, like FrameGeneration
+	 *  was MEANT to. */
 	bool IsBooleanRow(EGNSettingKind Kind)
 	{
 		switch (Kind)
 		{
 		case EGNSettingKind::VSync:
 		case EGNSettingKind::HardwareRayTracing:
 		case EGNSettingKind::RayReconstruction:
-		case EGNSettingKind::FrameGeneration:
 		case EGNSettingKind::HDROutput:
 			return true;
 		default:
 			return false;
 		}
 	}
```

ⓘ **The `IsBooleanRow` hunk deletes `FrameGeneration` (§2.4's defect) as well as declining to
add `Reflex`.** These are separable: if the owning lane wants the Reflex row alone, take only
the `OptionEnumFor` addition and leave `IsBooleanRow` untouched — Reflex will still render
correctly, because it is absent from that function. The `:67` deletion is an **independent
bug fix with its own copy trade-off** (real mode names, in English), and should be its own
commit with its own render.

Label table — insert after `:612`:

```diff
@@ -609,6 +609,10 @@
 	// The two DLSS product names, deliberately NOT translated. See the note above
 	// the table.
 	case EGNSettingKind::RayReconstruction:	return English;
 	case EGNSettingKind::FrameGeneration:		return English;
+	// "NVIDIA Reflex" is a THIRD NVIDIA product name and follows the same rule for
+	// the same reason: a player looking for the low-latency setting looks for the
+	// Latin name, and NVIDIA does not translate it in Russian retail. Delegating it
+	// is what keeps the Delegated count in
+	// FGNMenuEveryStringHasARussianTranslation honest at 3 rather than 2.
+	case EGNSettingKind::Reflex:				return English;
 	default:									return English;
 	}
 }
```

---

### 3.3 (c) `GNMenuWidgetTests.cpp` — the comments read FIRST, per project law

AGENTS.md §3 trap 8: *"read the comment above an assertion before you change the code to
satisfy it … an assertion that is arithmetically impossible for any input is a typo."* I read
both regions before deciding. **Both are characterisation tests with a stated design intent,
and both intents SURVIVE the change.** Neither is being weakened to pass.

#### (c1) The comment above `:2327-2328`, quoted

```cpp
2327: 	TestEqual(TEXT("exactly two settings are deliberately untranslated - the DLSS product "
2328: 		"names - so a third one appearing means a real gap"), Delegated, 2);
```

and the comment that explains `Delegated`, `:2301-2304`:

```cpp
2301: 	// The two that are NOT translated, and why. NVIDIA's product names are not
2302: 	// translated in Russian retail and a player looking for the frame-generation
2303: 	// setting looks for the Latin name, so these are correct in Russian and a
2304: 	// "missing translation" here would be a BUG in the test.
```

**Characterisation verdict: this is a tripwire on untranslated NVIDIA product names.** Its
stated reason for existing is *"a third one appearing means a real gap."*

**Reading it against the design it states:** Reflex **is** an NVIDIA product name, and the
comment's own reasoning — *"NVIDIA's product names are not translated in Russian retail and a
player looking for the … setting looks for the Latin name"* — applies to it word for word.
Delegating Reflex is therefore the **design-consistent** choice, and `Delegated` becomes **3**.

⛔ **The tripwire is not disarmed.** It still counts *"how many product names are deliberately
delegated"* and still fails if a *fourth* untranslated name appears. Updating `2` → `3` changes
the true answer, not the sensitivity. Contrast the alternative the brief floated — labelling it
translated (`"Низкая задержка"`) — which leaves the assertion at `2` **passing while the new
kind is absent from `AllSettings[]` and therefore never checked at all.** That is a coverage
hole dressed as a green light.

ⓘ **One knock-on the brief did not name:** `:2319-2320` asserts, inside the product-name
branch, `Ru.Contains(TEXT("DLSS"))`. `"NVIDIA Reflex"` does not contain `"DLSS"`, so simply
adding Reflex to `:2311-2312` **fails a second assertion**. The branch needs generalising.

```diff
--- a/Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp
+++ b/Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp
@@ -2296,8 +2296,10 @@
 		EGNSettingKind::FrameRateLimit, EGNSettingKind::QualityTier,
 		EGNSettingKind::HardwareRayTracing, EGNSettingKind::GlobalIllumination,
 		EGNSettingKind::Reflections, EGNSettingKind::Shadows,
 		EGNSettingKind::AntiAliasing, EGNSettingKind::RayReconstruction,
-		EGNSettingKind::FrameGeneration, EGNSettingKind::HDROutput };
+		EGNSettingKind::FrameGeneration, EGNSettingKind::HDROutput,
+		// ⛔ ADDED so the new row is actually CHECKED. Absent from this array the
+		// loop below never visits it and its label is never asserted at all -
+		// a coverage hole, not a pass.
+		EGNSettingKind::Reflex };
@@ -2309,15 +2311,20 @@
 		TestFalse(*FString::Printf(TEXT("setting '%s' renders in Russian"), *En), Ru.IsEmpty());
-		const bool bIsProductName = (Kind == EGNSettingKind::RayReconstruction
-			|| Kind == EGNSettingKind::FrameGeneration);
+		// Three NVIDIA product names now, not two. "Reflex" joins them because
+		// the reason above is NVIDIA's, not DLSS's.
+		const bool bIsProductName = (Kind == EGNSettingKind::RayReconstruction
+			|| Kind == EGNSettingKind::FrameGeneration
+			|| Kind == EGNSettingKind::Reflex);
 		if (bIsProductName)
 		{
 			++Delegated;
 			// And they must still NAME the technology, in both languages - that is
 			// the assertion TextComesFromTheEnums makes in English, and it holds
 			// here for the Russian side too.
 			TestTrue(*FString::Printf(TEXT("'%s' keeps the DLSS name in Russian"), *En),
-				Ru.Contains(TEXT("DLSS")));
+				Ru.Contains(TEXT("DLSS")) || Ru.Contains(TEXT("Reflex")));
 		}
 		else
 		{
 			TestNotEqual(*FString::Printf(TEXT("setting '%s' is actually translated"), *En), Ru, En);
 		}
 	}
-	TestEqual(TEXT("exactly two settings are deliberately untranslated - the DLSS product "
-		"names - so a third one appearing means a real gap"), Delegated, 2);
+	TestEqual(TEXT("exactly three settings are deliberately untranslated - the NVIDIA product "
+		"names - so a fourth one appearing means a real gap"), Delegated, 3);
```

#### (c2) The comment above `:2293-2300`, quoted

```cpp
2292: 	// -- settings, every member -----------------------------------------------
2293: 	static const EGNSettingKind AllSettings[] = {
```

**Characterisation verdict: it is an exhaustive census, and its own section header says
"every member".** Adding a member to the enum while leaving it out of this array makes the
array lie about its own name. Adding `Reflex` is what the header already demands.

#### (c3) Making the row's option text CHECKED, not merely tolerated

⛔ **This is the gap the brief asked about, and it is real.** Measured this session:
`GNMenuTextForOption` is called **10** times in the whole suite, and the rows passed are only
`VSync`, `FrameRateLimit`, `QualityTier`-orphan and `DisplayMode` — **no enum-backed row's
option text is asserted anywhere.** `GNMenuWidget.cpp:706-708` claims
`EveryMenuStringHasARussianTranslation` *"knows which keys fall through here"*; the test is
`FGNMenuEveryStringHasARussianTranslation` (`:2232`) and I read it end to end — **there is no
such list.** So the new row would ship unchecked.

Insert at the end of the option-column section, after `:2395`:

```diff
@@ -2393,6 +2393,34 @@
 		TestNotEqual(*FString::Printf(TEXT("window mode %d differs from the English word"), Mode),
 			Ru, GNMenuTextForOption(Window, 0, EGNMenuLanguage::English).ToString());
 	}
+
+	// -- and the N-option row, which nothing asserted until now ----------------
+	// ⛔ WHY THIS BLOCK EXISTS. GNMenuTextForOption falls through three layers
+	// (GNMenuWidget.cpp:668 switch, :692 IsBooleanRow, :709 EnumText) and the
+	// suite exercised only the first two. An enum-backed row that is neither in
+	// the :668 switch nor boolean reaches EnumText(nullptr, …), which returns the
+	// BARE NUMBER (…cpp:130-131). A row reading "0 1 2" instead of "Off On Boost"
+	// is a real defect that every existing assertion passes, because "2" is not
+	// empty. This asserts the three NAMES, so that failure cannot recur silently.
+	//
+	// It is also the test that would have caught §2.4's live FrameGeneration
+	// defect, which is why it is written against EGN_ReflexMode and not against
+	// whatever row happens to be newest.
+	FGNSettingsRow Reflex;
+	Reflex.Kind = EGNSettingKind::Reflex;
+	Reflex.OptionValues = { 0, 1, 2 };
+	Reflex.SelectedIndex = 1;
+	TestEqual(TEXT("Reflex option 0 is named, not numbered"),
+		GNMenuTextForOption(Reflex, 0, EGNMenuLanguage::English).ToString(), FString(TEXT("Off")));
+	TestEqual(TEXT("Reflex option 1 is named, not numbered"),
+		GNMenuTextForOption(Reflex, 1, EGNMenuLanguage::English).ToString(), FString(TEXT("On")));
+	TestEqual(TEXT("Reflex option 2 is named, not numbered"),
+		GNMenuTextForOption(Reflex, 2, EGNMenuLanguage::English).ToString(), FString(TEXT("Boost")));
+	// The three must be DISTINCT. Boost rendering as "On" is the specific lie a
+	// boolean collapse produces, and distinctness catches it without asserting a
+	// wording this project could legitimately change.
+	TArray<FString> ReflexOptions;
+	for (int32 Index = 0; Index < 3; ++Index)
+	{
+		ReflexOptions.AddUnique(GNMenuTextForOption(Reflex, Index, EGNMenuLanguage::English).ToString());
+	}
+	TestEqual(TEXT("all three Reflex options read differently to a player"), ReflexOptions.Num(), 3);
```

#### (c4) The product-name assertion, following `:1357-1362`'s pattern

```diff
@@ -1360,6 +1360,9 @@
 	TestEqual(TEXT("the Ray Reconstruction row names DLSS"),
 		GNMenuTextForSetting(EGNSettingKind::RayReconstruction).ToString(),
 		FString(TEXT("DLSS Ray Reconstruction")));
+	// Same rule for the third NVIDIA product name: the row names the technology
+	// rather than describing it, so a player can search for what they know.
+	TestEqual(TEXT("the Reflex row names NVIDIA Reflex, not 'Reflex' or 'Low Latency'"),
+		GNMenuTextForSetting(EGNSettingKind::Reflex).ToString(),
+		FString(TEXT("NVIDIA Reflex")));
```

#### (c5) Tests that need NO change — verified, not assumed

| Test | Line | Why it is safe |
|---|---|---|
| `FGNMenuSettingsBackRowNavigatesInsteadOfCycling` | `GNMenuWidgetTests.cpp:815-819` | `ExpectedRows = NonModelRows + GetDiscreteSettingRows().Num() + GetScalarSettingRows().Num()` — **derived**, follows automatically |
| `GNMenuWidgetRenderTests` | `:1050-1051` | same derived construction |
| `FGNMenuSettingsPageEnumeratesEveryRow` | `:1021-1033` | distinct-label check. `"NVIDIA Reflex"` collides with nothing (`:1028-1031` already `AddInfo`s the full list, so a collision would be visible in the log) |
| `FGNMenuSettingsPageEnumeratesEveryRow` | `:1010-1011` | `WithRenderedValue == SettingRows`. Passes **only because** §3.2(b5) registers `EGN_ReflexMode` — without it the options render `"0"/"1"/"2"`, which are non-empty, so this test would still pass. That is why (c3) is necessary. |
| main-menu / pause-page `== 3` literals | `GNMenuWidgetTests.cpp:372/376/382/458/1081`, `GNMenuWidgetRenderTests.cpp:762/1248` | those pages are unaffected by a settings-page row |
| every test that greps `IsBooleanRow` | **0 hits in 21 test files** | control: 2 hits in `GNMenuWidget.cpp` |

---

## 4. The mount question, answered

### 4.1 The predecessor's forensics: independently re-verified

| Claim | Verdict | Evidence |
|---|---|---|
| Plugin is on disk as `Reflex`, not `EpicReflex` | ✅ **confirmed** | `Reflex.uplugin` (26 lines) `:4` `"FriendlyName" : "Reflex"`, `:6` `"VersionName" : "1.6"`, `:9` `"CreatedBy" : "Epic Games, Inc."`, `:11` `"EnabledByDefault" : false` |
| The brief's path does not exist | ✅ **confirmed** | `Test-Path 'C:\Users\Ignat\UE5.8\UE_5.8\Plugins'` → **False**. Searching only that path yields a false negative. |
| Mount name must be `"Reflex"` | ✅ **confirmed** | `StreamlineReflex.cpp:728` — `IPluginManager::Get().FindPlugin(TEXT("Reflex"))` |
| The warning is verbatim in NVIDIA's source | ✅ **confirmed** | `StreamlineReflex.cpp:732` |
| It was mounted and deliberately removed | ✅ **confirmed** | `DefaultEngine.ini:548-556`, ending `r.Streamline.UnregisterReflexPlugin=0` |
| Not currently mounted | ✅ **confirmed, by census** | `NightWithGrandpa.log:110-421` enumerates **every** `LogPluginManager: Mounting` line. The nine project plugins are `DLSS`(413) `NIS`(414) `StreamlineDeepDVC`(415) `DLSSMoviePipelineSupport`(416) `Streamline`(417) `StreamlineReflex`(418) `StreamlineDLSSG`(419) `StreamlineCore`(420) `StreamlineNGXCommon`(421). **No `Reflex`.** `NightWithGrandpa.uproject` (93 lines) has no `Reflex` entry — `:58` `"Name": "DLSS"`, `:62` `"Name": "Streamline"`, `:66` `"Name": "DLSSMoviePipelineSupport"` are the only NVIDIA-adjacent hits. |
| The Epic plugin registers no `r.Reflex.*` cvar and reads no config | ⛔ **not re-derived this lane** | UNVERIFIED-by-inheritance. Not load-bearing for the recommendation, which rests on §4.2. |

⚠️ **One of my own controls came back void and I am reporting it rather than hiding it.** I
probed `NightWithGrandpa.log` for `incompatible` to prove the conflict-warning family was
findable — **0 hits, so that control proved nothing.** The `conflict_warning_hits=0` result I
first obtained is therefore **not** evidence. The claim "the warning is absent" rests instead
on the **mount census** above, which is a positive enumeration of every mounted plugin by name
and is the stronger instrument anyway.

### 4.2 Why mounting is wrong — the two outcomes, both bad

`StreamlineReflex.cpp:728-755`, the branch that fires the moment `Reflex` is enabled:

```cpp
728: 	TSharedPtr<IPlugin> ReflexPlugin = IPluginManager::Get().FindPlugin(TEXT("Reflex"));
729: 	const bool bIsReflexPluginEnabled = ReflexPlugin && (ReflexPlugin->IsEnabled() || ReflexPlugin->IsEnabledByDefault(false));
730: 	if (bIsReflexPluginEnabled)
731: 	{
732: 		UE_LOG(LogStreamline, Log, TEXT("Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin"));
733: 
734: 		if (CVarStreamlineUnregisterReflexPlugin.GetValueOnAnyThread() != 0)
```

and the controlling cvar, `:33-39`:
```cpp
33: static TAutoConsoleVariable<bool> CVarStreamlineUnregisterReflexPlugin(
34: 	TEXT("r.Streamline.UnregisterReflexPlugin"),
35: 	true,
...
39: 	ECVF_ReadOnly);
```

| `r.Streamline.UnregisterReflexPlugin` | Outcome if `Reflex` is mounted |
|---|---|
| **`0`** — what this project sets, `DefaultEngine.ini:556` | `:753` logs a recommendation and **both** implementations stay registered: two `IMaxTickRateHandlerModule` handlers (`:748`) and two `ILatencyMarkerModule` sets (`:749`). **A fight.** |
| default `true` | Streamline **actively unregisters** the plugin's features. **The mount is inert.** |

Because the cvar is `ECVF_ReadOnly` (`:39`), **neither can be chosen at runtime** — this is a
boot-time decision. And on this project the `0` at `DefaultEngine.ini:556` guarantees the first
row of that table, i.e. **the fight**.

**Neither outcome is "Reflex works via the Epic plugin."** The Epic plugin exposes only
suppress-only `t.*` cvars and no config reader, so mounting it cannot turn Reflex on either.

### 4.3 The objective line's honest status

> *"Epic plugin v1.6 mounted"*

| Claim | Honest status |
|---|---|
| The plugin is **on disk** | ✅ **TRUE.** `Reflex.uplugin`, `VersionName "1.6"` (`:6`), `CreatedBy "Epic Games, Inc."` (`:9`) |
| It is **mounted** | ⛔ **FALSE, and should stay FALSE.** Not in `NightWithGrandpa.uproject`; absent from the `Mounting` census. |
| **Reflex is delivered** | ✅ **TRUE, via the other path.** `sl.reflex` loaded at priority 100 (`NightWithGrandpa.log:1451`), `lowLatencyAvailable=1` (`:2851`), and **enabled** by `t.Streamline.Reflex.Enable=1` / `Mode=1` (`DefaultEngine.ini:577-578`), reaching the console at `:662-663`. |
| **Reflex is player-selectable** | ⛔ **FALSE — and this is the real gap.** `GNGameUserSettings.cpp` has **0** `Reflex` hits against a control of **76** `Streamline` hits on the same file and method. No getter, no setter, no property, no row. §3 is that work. |

**The line should be rewritten, not executed:**
> ~~Reflex (Epic plugin v1.6 mounted)~~
> **Reflex ON via Streamline (`sl.reflex`, `lowLatencyAvailable=1`), and player-selectable
> Off / On / Boost from the settings screen. The Epic `Reflex` v1.6 plugin is deliberately
> NOT mounted: `r.Streamline.UnregisterReflexPlugin=0` (`DefaultEngine.ini:556`) would leave two
> tick-rate handlers registered, and the plugin exposes no enable cvar, so mounting it neither
> turns Reflex on nor improves it.**

---

## 5. Acceptance evidence

Per AGENTS.md §4.1: *a passing assertion is a claim about a field; a render is the only claim
about the screen.* Ordered, because the order matters.

| # | Artifact | Exact expected content | File it lands in |
|---|---|---|---|
| **0** | ⛔ **Regression gate — check FIRST** | **ABSENT:** `LogStreamline: Reflex plugin enabled, which is incompatible with the Reflex implementation provided by this Streamline UE plugin` (`StreamlineReflex.cpp:732`). **Non-appearance proves the Epic plugin is still unmounted**, i.e. no fight. Control on the same file: 373 `Streamline` line hits, so the category is definitely logging. | `Saved\Logs\NightWithGrandpa.log` |
| **1** | **Saved settings** | Under `[/Script/GrandpaNight.GNGameUserSettings]`, **after** setting Boost: `ReflexMode=Boost`. After Off: `ReflexMode=Off`. Sibling of the proven `bRayReconstruction=True` (`:43`). ⛔ If `ReflexMode` is missing entirely, the property was not declared `UPROPERTY(Config)` or `SetToDefaults` was skipped — that is the whole persistence claim failing. | `E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini` |
| **2** | **Live cvar read-back** | Console, after choosing Boost:<br>`t.Streamline.Reflex.Mode` → **`2`** (⛔ **not 3** — `3` would mean the raw ordinal leaked past `ToStreamlineReflexMode`)<br>`t.Streamline.Reflex.Enable` → **`1`**<br>After choosing Off: `Mode` → **`0`**, `Enable` → **`0`**<br>These are the §1.3 values, and `2`/`0` are the load-bearing pair. | console; `Saved\Logs\NightWithGrandpa.log` |
| **3** | **Runtime log line — success, NEW** | §3.1.4's `ApplyReflexSettings` adds a log the project previously had **none** of. Reflex has **no** unconditional success line, so on a clean run **nothing is printed** — and per AGENTS.md §3 trap 5, *absence is not an all-clear.* ⛔ **Deliberately force a mismatch to prove the logger works:** on a build where DLSS-G is active, choosing `Off` must produce:<br>`LogTemp: Warning: GN settings: Reflex mode 0 was requested but 1 is in force. t.Streamline.Reflex.Auto is ECVF_ReadOnly and forces Reflex on while DLSS-G is active.`<br>**On this Ampere box that line CANNOT fire**, because DLSS-G is unavailable (§1.3) — so it is **UNVERIFIED until run on 40/50-series hardware.** | `Saved\Logs\NightWithGrandpa.log` |
| **4** | **Refusal log line — must be ABSENT on this hardware** | `LogTemp: Warning: GN settings: Reflex mode %d is not supported by this GPU; resolved to Off…` (§3.1.4), and `GN settings: 't.Streamline.Reflex.Mode' is not registered in this build` / `is ECVF_ReadOnly — write skipped` (`GNGameUserSettings.cpp:581`/`:591`). All three would mean the row is inert. | `Saved\Logs\NightWithGrandpa.log` |
| **5** | **Rendered row** | Settings-page PNG showing the Reflex row with its **three named options** — `Off` / `On` / `Boost`, **not** `0` / `1` / `2` — legible, distinct from every other row, and a `Back` row still reachable. **Judge with the `read` tool**; native vision is the gate (AGENTS.md §4.1). ⚠ `Saved\` is gitignored — **a render nobody committed is a render that did not happen.** Two of the three existing menu PNGs are committed; `gn_settings.png` is not. | `Research\evidence\` to survive; `Saved\shots\` is scratch |
| **6** | **Test receipt** | `_staging\run_suite.ps1 -Tag reflex_row` (⛔ **never** a hand-rolled `-ExecCmds` — AGENTS.md §3 trap 5b). Expect the **same count as the current baseline plus the new tests**, with `FGNMenuEveryStringHasARussianTranslation` and `FGNMenuTextComesFromTheEnums` still green. ⛔ Report the filter **as the engine received it** and look for a truncated `GrandpaNight+N`. | `_staging\testrun_reflexrow_*.log` |

⛔ **Ordering.** #0 first. If the conflict warning is present, #1–#6 are all describing a row
that is fighting another implementation — and #5 in particular can look perfect while the
feature is broken. **A green settings page is not evidence that Reflex is what is running.**

---

## 6. `UNVERIFIED` register for this lane

- **Whether Reflex Boost actually engages at runtime.** The plugin reports all three modes
  supported (§1.4) and that is verified; whether Boost reduces latency on this display/driver
  is not measurable read-only. Evidence #3 needs 40/50-series hardware to exercise.
- **Whether the §3.1.4 mismatch line ever fires.** Structurally unreachable on this Ampere box,
  because `IsDLSSGActive()` is false (§1.3). Only a Blackwell build reaches it.
- **`t.DisableLatencyMarkers`, `t.DisableCustomTickRateHandler`, `t.DisableLatencyMarkerOptimize`,
  `t.EnableReflexInEditor`** — the Epic plugin's four suppress cvars. Inherited from the
  predecessor's §3.2, **not re-derived here.** Not load-bearing for the recommendation.
- **The Epic plugin's "no config reader, no `r.Reflex.*` cvar" claim.** Inherited, not
  re-derived. §4.2's recommendation rests on the fork branch at `:728-755` and the ReadOnly
  flag at `:39`, both of which I read directly.
- **The Russian option column for Reflex.** `EGN_ReflexMode`'s `DisplayName`s are English and
  `EnumText` has no translation table, so the option text will be **English in a Russian menu**
  — the same known gap `GNMenuWidget.cpp:701-708` names for the existing enum rows. Whether to
  localise it is a **copy decision**, not a code one, and it is the same decision §2.4's
  FrameGeneration fix forces. Both should go to the owning lane together.
- **Nothing was built.** No compile, no PIE, no render, no cvar write. Every "will produce"
  above is a design claim with a file:line behind it, not a receipt.
