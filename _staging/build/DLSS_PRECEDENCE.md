# DLSS / Settings precedence — audit, decision, diff, PIE recipe

**Lane:** Config + `GNGameUserSettings`. Files touched: `Config/DefaultEngine.ini` (comments only),
`Source/GrandpaNight/GNGameUserSettings.h`, `Source/GrandpaNight/GNGameUserSettings.cpp`.
**No build was run and no editor was launched** — every claim below is a file, a line or a log line.

---

## 1. Verified section / priority table

`Config/DefaultEngine.ini` section headers, as they stand **after** this change (line numbers are
post-change; the 58 inserted comment lines all sit after `:359`, so `:1`–`:359` are unmoved):

| Line | Header |
|---|---|
| 1 | `[/script/EngineSettings.GameMapsSettings]` |
| 6 | `[/Script/UnrealEd.ProjectPackagingSettings]` |
| 12 | `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` |
| 45 | `[/Script/Engine.RendererSettings]` |
| **323** | **`[SystemSettings]`** |
| 516 | `[/Script/DLSS.DLSSSettings]` |
| 522 | `[/Script/StreamlineRHI.StreamlineSettings]` |
| 532 | `[/script/Engine.AudioSettings]` |

`[SystemSettings]` therefore spans **323 → 515**, and every audited cvar is inside it. Confirmed:
`[/Script/DLSS.DLSSSettings]` is the next header, at 516.

| cvar | line (post) | line (pre) | value | section | implied `ECVF_SetBy*` |
|---|---|---|---|---|---|
| `r.AntiAliasingMethod` | 324 | 324 | `4` | `[SystemSettings]` | `ECVF_SetBySystemSettingsIni` **0x05** |
| `r.PathTracing` | 340 | 340 | `False` | `[SystemSettings]` | 0x05 (also `ECVF_ReadOnly`) |
| `r.Shadow.Virtual.ResolutionLevel` | 341 | 341 | `2` | `[SystemSettings]` | 0x05 |
| `r.NGX.DLSS.Enable` | **418** | 360 | `1` | `[SystemSettings]` | **0x05** |
| `r.NGX.DLSS.Preset` | **428** | 370 | `12` | `[SystemSettings]` | **0x05** |
| `r.NGX.DLSSRR.Preset` | **433** | 375 | `6` | `[SystemSettings]` | **0x05** |
| `r.NGX.DLSS.DenoiserMode` | **435** | 377 | `1` | `[SystemSettings]` | **0x05** |
| `r.NGX.DLSS.BuiltInDenoiserOverride` | **436** | 378 | `0` | `[SystemSettings]` | **0x05** |
| `r.Streamline.DLSSG.Enable` | 469 | 400 | `1` | `[SystemSettings]` | 0x05 — **not affected, see §5** |
| `r.Streamline.DLSSG.FramesToGenerate` | 476 | 407 | `2` | `[SystemSettings]` | 0x05 — not affected |
| `r.Streamline.DLSSG.DynamicResolutionMode` | 480 | 411 | `0` | `[SystemSettings]` | 0x05 — not affected |
| `r.Streamline.UnregisterReflexPlugin` | 489 | 420 | `0` | `[SystemSettings]` | untouched dead-branch guard |
| `t.Streamline.Reflex.Enable` | 510 | 441 | `1` | `[SystemSettings]` | 0x05 — `t.` prefix, untouched |
| `t.Streamline.Reflex.Mode` | 511 | 442 | `1` | `[SystemSettings]` | 0x05 — `t.` prefix, untouched |
| `r.Lumen.HardwareRayTracing.LightingMode` | 128 | 128 | `0` | `[/Script/Engine.RendererSettings]` | `ECVF_SetByProjectSetting` **0x04** — out of scope, see §7 |

**The audit's claim is CONFIRMED, and it is already in the project's own boot log** —
`Saved/Logs/NightWithGrandpa.log:2525`, from a session whose persisted
`Saved/Config/WindowsEditor/GameUserSettings.ini` contains `AAMode=DLSSQuality`:

```
LogTemp: Warning: GN settings: 'r.NGX.DLSS.Preset' did not take - requested 0, effective 12.
```

The ini pass that produced the incumbents, same log:

```
647: LogConfig: Set CVar [[r.AntiAliasingMethod:4]]
650: LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
651: LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
652: LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
653: LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
654: LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
2813: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2842: LogStreamline: ... sl::ReflexState::lowLatencyAvailable=1
```

**A second defect, which the audit did not name and which no log line can show:** there was no code
path anywhere in the project that wrote `r.NGX.DLSS.Enable = 0`. `TryApplyDLSSUpscaler` returned
`false` for a non-DLSS row and wrote nothing. Precedence was not even the binding constraint there —
the turn-off write simply did not exist.

---

## 2. The `ECVF_SetBy*` ordering, quoted

`Engine/Source/Runtime/Core/Public/HAL/IConsoleManager.h:152` states the rule verbatim:

> `// The ECVF_SetBy flags are sorted in override order (weak to strong), the value is not serialized. It only affects the override behavior when calling Set()`

and the enum that follows (`:155`–`:187`):

```
ECVF_SetByConstructor            = 0x00000000
ECVF_SetByScalability            = 0x02000000
ECVF_SetByGameSetting            = 0x03000000
ECVF_SetByProjectSetting         = 0x04000000
ECVF_SetBySystemSettingsIni      = 0x05000000
ECVF_SetByPluginLowPriority      = 0x06000000
ECVF_SetByDeviceProfile          = 0x07000000
ECVF_SetByPluginHighPriority     = 0x08000000
ECVF_SetByGameOverride           = 0x09000000
ECVF_SetByConsoleVariablesIni    = 0x0A000000
ECVF_SetByHotfix                 = 0x0B000000
ECVF_SetByPreview                = 0x0C000000
ECVF_SetByCommandline            = 0x0D000000
ECVF_SetByCode                   = 0x0E000000
ECVF_SetByTemp                   = 0x0F000000
ECVF_SetByConsole                = 0x10000000
```

`0x01` is reserved: `#define SETBY_ERROR ((EConsoleVariableFlags)0x01000000)` (`:35`).

### Where each ini section lands

| ini source | lands at | evidence |
|---|---|---|
| `[SystemSettings]` in project `DefaultEngine.ini` | `ECVF_SetBySystemSettingsIni` **0x05** | `Runtime/Engine/Private/SystemSettings.cpp:31` (`GIniSectionGame = TEXT("SystemSettings")`) and `:80` — `FSetCVarFromIni::OnEntry` calls `OnSetCVarFromIniEntry(*IniFilename, Key, Value, ECVF_SetBySystemSettingsIni)` |
| `[ConsoleVariables]` in project `DefaultEngine.ini` / `DefaultEditor.ini` | 0x05 as well | `Runtime/Core/Private/Misc/ConfigCacheIni.cpp:6971` and `:6975` |
| `[SystemSettingsEditor]` in `DefaultEditor.ini` | 0x05 | same sink, `SystemSettings.cpp:32` |
| `[Startup]` in the **engine's** `Config/ConsoleVariables.ini` | `ECVF_SetByConsoleVariablesIni` **0x0A** | `ConfigCacheIni.cpp:6950`–`:6951` — only the Engine copy is read; a project's own `ConsoleVariables.ini` `[Startup]` is not |
| `[SomeGroup@N]` in `DefaultScalability.ini` | `ECVF_SetByScalability` **0x02** | `ConfigUtilities.cpp:337`, **gated** — see below |
| `+CVars=` in a device profile | 0x07 | `DeviceProfileManager.cpp`; `Config/DefaultDeviceProfiles.ini:296` pins `r.AntiAliasingMethod=4` |
| `[/Script/Engine.RendererSettings]` property | `ECVF_SetByProjectSetting` **0x04** | `Runtime/Engine/Private/RendererSettings.cpp:300` |

**There is no ini section that lands below `ECVF_SetByGameSetting` (0x03) except Scalability**, and
Scalability is gated. `ConfigUtilities.cpp:337-346`, verbatim:

```cpp
if(SetBy == ECVF_SetByScalability)
{
    if(!CVar->TestFlags(EConsoleVariableFlags::ECVF_Scalability) && !CVar->TestFlags(EConsoleVariableFlags::ECVF_ScalabilityGroup))
    {
        FString Msg = FString::Printf(TEXT("Scalability.ini can only set ECVF_Scalability console variables ('%s'='%s' is ignored)"), Key, Value);
        ensureMsgf(false, TEXT("%s"), *Msg);
```

The DLSS cvars carry neither flag. Registration sites, re-read for this change:

| cvar | registration | flags |
|---|---|---|
| `r.NGX.DLSS.Enable` | `Plugins/DLSS/Source/DLSS/Private/DLSSUpscaler.cpp:40-45` | `ECVF_RenderThreadSafe` |
| `r.NGX.DLSS.Preset` | `DLSSUpscaler.cpp:48` | `ECVF_RenderThreadSafe` |
| `r.NGX.DLSSRR.Preset` | `DLSSUpscaler.cpp:69` | `ECVF_RenderThreadSafe` |
| `r.NGX.DLSS.DenoiserMode` | `DLSSUpscaler.cpp:135-141` | `ECVF_RenderThreadSafe` |
| `r.Streamline.DLSSG.Enable` | `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:45-53` | `ECVF_Default` |
| `r.Streamline.DLSSG.FramesToGenerate` | `StreamlineDLSSG.cpp:119-125` | `ECVF_Default` |

### `Set` vs `SetWithCurrentPriority`

`IConsoleManager.h:766`:

```cpp
template <typename T>
void Set(T Value, EConsoleVariableFlags Flags = ECVF_SetByCode, FName Tag = NAME_None)
```

`IConsoleManager.h:772-787`:

```cpp
template <typename T>
void SetWithCurrentPriority(
    T Value, FName Tag = NAME_None,
    EConsoleVariableFlags MaxPriority = ECVF_SetByConsole,
    EConsoleVariableFlags MinPriority = SETBY_ERROR)
{
    ...
    Context.PriorityMode = FSetContext::EPriorityMode::ReplaceCurrent;
    ...
    EConsoleVariableFlags CurFlags = (EConsoleVariableFlags)(GetFlags() & ECVF_SetByMask);
    Context.Flags = CurFlags;      // <-- reuses whatever the cvar already carries
    Set(Value, Context);
}
```

`Set` takes an explicit priority. `SetWithCurrentPriority` **reads the cvar's current priority back
and reuses it** — so it can never be outranked by the source that set it. This is the whole reason
the `r.Streamline.DLSSG.*` block is unaffected (§5).

The gate is `CanChange`, `Core/Private/HAL/ConsoleManager.cpp` (in `FConsoleVariableBase`):

```cpp
uint32 OldPri = (uint32)Flags & ECVF_SetByMask;
uint32 NewPri = (uint32)SetBy  & ECVF_SetByMask;
bool  bRet   = NewPri >= OldPri;
```

and note the logging branch immediately after it:

```cpp
if (OldPri == ECVF_SetByConsoleVariablesIni || OldPri == ECVF_SetByCommandline
 || OldPri == ECVF_SetBySystemSettingsIni    || OldPri == ECVF_SetByHotfix)
{
    // Set by an ini that has to be hand edited, a deliberate fail
    UE_LOGF(LogConsoleManager, Verbose, "%ls", *Message);
}
```

A refusal against `[SystemSettings]` is logged at **Verbose** — invisible in a normal log. This is
why `SetGNCVarInt`'s read-back exists and why it is the only thing that caught this.

---

## 3. The three options, evaluated

### (a) Remove the lines from the ini, let `UGNGameUserSettings` own them

**Rejected — it would silently change the shipped default, which the task forbids.**

The class's default AA row is `EGN_AAMode::TSR` (`GNGameUserSettings.h:659`, with a long comment
explaining why: TSR is the only upscaler guaranteed live on every supported tier). Under the
corrected semantics *"TSR" means "TSR, DLSS off"* — that is the entire point of the fix. So if the
class owned `r.NGX.DLSS.Enable` from boot, the first apply would write `0` and **the shipped default
would become DLSS off**, on a build where `log:2813` proves DLSS-SR/RR is live today.

The task is explicit: *"The ini must still express the default; what changes is who is allowed to
override it."* Option (a) deletes the default. It is also the move the project already made once,
for `r.Lumen.HardwareRayTracing`, when the line was removed from `[SystemSettings]` on 2026-09-26
(recorded in place at `DefaultEngine.ini:333-339`) — but there the replacement default was
`DefaultScalability.ini`, not a code path that wanted the opposite value.

### (b) Keep the lines but move them to a lower-priority section

**Rejected — it is impossible, not merely unwise.**

Proven in §2: the only ini-reachable rung below 0x03 is `ECVF_SetByScalability` (0x02), and
`ConfigUtilities.cpp:337-346` refuses any entry whose target cvar lacks `ECVF_Scalability` /
`ECVF_ScalabilityGroup`. No DLSS cvar carries either flag. Additionally `ensureMsgf` compiles out
when `DO_CHECK=0`, so in a Shipping build the attempt would be dropped **silently**. Doing (b)
would require editing the NVIDIA plugin's registration flags — outside this lane, and the wrong fix:
the plugin's flags are correct.

### (c) Have `UGNGameUserSettings` write at a priority that outranks the ini

**Adopted.** Two candidates above 0x05:

- **`ECVF_SetByGameOverride` (0x09)** — rejected. A whole-source search of `Engine/Source` finds
  **exactly one occurrence** of the identifier: its own declaration at `IConsoleManager.h:173`. Zero
  call sites. It is declared and never used, so building on it means inventing a mechanism — which
  is precisely the objection the existing `GNGameUserSettings.cpp` header comment already raised, and
  which I re-verified rather than inherited.
- **`ECVF_SetByCode` (0x0E)** — adopted. It is the **default argument of
  `IConsoleVariable::Set`** (`IConsoleManager.h:766`) and the engine's own label for "C++ decided
  this" (`UnrealClient.cpp:1674`, `GameViewportClient.cpp:1644`, `ContentStreaming.cpp:1256`).

The decisive precedent is Epic's own game-settings class escalating to it by provenance,
`Runtime/Engine/Private/GameUserSettings.cpp:1174`:

```cpp
CVarHDROutputEnabled->Set(1, bFromUserSettings ? ECVF_SetByGameSetting : ECVF_SetByCode);
```

That is "a preference, unless something stronger already owns it — then code wins", which is exactly
this situation. `0x0E` also loses only to `ECVF_SetByTemp` (0x0F) and `ECVF_SetByConsole` (0x10),
i.e. to a manual console command — correct, because a debug override that a menu could outrank
would be useless, and the project's own audit workflow is `SearchCVars` plus a typed override.

### The one design question (c) does not answer by itself

Escalating unconditionally is **wrong here**, and this is the part that needed a real decision.

The boot-time apply runs before any player action, `AAMode` is `TSR` by default, and "TSR" now means
"DLSS off". An unconditional 0x0E write would therefore switch DLSS **off at every boot**, destroying
the shipped, log-proven default. But the ini must keep expressing that default, so the values cannot
move into C++ either (option (a)).

Resolution: **the ini keeps sole authority until the player expresses a DLSS-relevant choice.**
A transient, non-persisted latch — `bGNDLSSSurfaceOwned` — is the handover point. It is set by
`SetAAMode`, `SetRayReconstruction` and `SetToDefaults`, i.e. the three places a player states an
intent about AA/DLSS. It is deliberately **not** a `UPROPERTY`, so it cannot return from disk: every
launch starts with the project default in force again, and a player who never opens the menu gets
`log:647-654` → `log:2813` behaviour byte for byte.

---

## 4. The diff applied

### `Config/DefaultEngine.ini` — **comments only, no value touched**

Two comment blocks added. Every cvar value in the file is byte-identical; verified by re-reading all
17 audited keys after the change (table in §1).

1. A 58-line precedence block inserted between `:359` and `r.NGX.DLSS.Enable=1` (now `:418`),
   recording: the 0x05 mechanism with `SystemSettings.cpp:80`; the `log:2525` proof; why the lines
   are **not** deleted; why there is no weaker ini section (with the registration flags re-read); who
   overrides now and via which Epic precedent.
2. A 9-line note above `r.Streamline.DLSSG.Enable=1` (now `:469`) recording why that block is
   **not** affected, so the next reader does not "fix" it.

```diff
 ; "DLSS-SR=1" in the log as proof that upscaling is engaged.
+;
+; AGENT 2026-09-27 - PRECEDENCE. THE VALUES BELOW STAY EXACTLY AS THEY ARE; WHAT
+; CHANGED IS WHO IS ALLOWED TO OVERRIDE THEM. Do not "fix" a settings row by
+; editing this block - that is the move that broke it the first time.
+;
+; THE MECHANISM. Every key in [SystemSettings] is applied at
+; ECVF_SetBySystemSettingsIni (0x05) - SystemSettings.cpp:80, the
+; FSetCVarFromIni sink. UGNGameUserSettings writes at ECVF_SetByGameSetting
+; (0x03), ... 0x03 < 0x05, so the menu lost every one of these, silently.
+; Proven in the boot log, not assumed:
+;   NightWithGrandpa.log:2525
+;     GN settings: 'r.NGX.DLSS.Preset' did not take - requested 0, effective 12
+;
+; WHY THE LINES ARE NOT DELETED. ... a player who never opens the settings menu
+; must keep getting precisely this ...  (full argument, see file)
+;
+; WHY THERE IS NO WEAKER SECTION TO MOVE THEM TO. ...
+;   r.NGX.DLSS.Enable             DLSSUpscaler.cpp:40-45       ECVF_RenderThreadSafe
+;   r.NGX.DLSS.Preset             DLSSUpscaler.cpp:48         ECVF_RenderThreadSafe
+;   r.NGX.DLSSRR.Preset           DLSSUpscaler.cpp:69         ECVF_RenderThreadSafe
+;   r.NGX.DLSS.DenoiserMode       DLSSUpscaler.cpp:135-141    ECVF_RenderThreadSafe
+;
+; WHO OVERRIDES THEM NOW. ... writes these at ECVF_SetByCode (0x0E) ...
+;   CVarHDROutputEnabled->Set(1, bFromUserSettings ? ECVF_SetByGameSetting
+;                                                   : ECVF_SetByCode);   (GameUserSettings.cpp:1174)
+; Until that moment this section keeps sole authority and is not written against.
 r.NGX.DLSS.Enable=1
```

```diff
 ; expresses intent for the 4060/5070/5080 tiers - it is what makes FG switch
 ; itself on the moment the game runs on a Blackwell GPU.
+;
+; NOT AFFECTED BY THE 2026-09-27 PRECEDENCE WORK, AND THE REASON IS WORTH
+; KEEPING. ... SetDLSSGMode writes these two cvars with SetWithCurrentPriority
+; (StreamlineLibraryDLSSG.cpp:281, :287) ... reuses it (IConsoleManager.h:772-787)
+; ... so the FG path already writes at whatever this section established, 0x05,
+; and wins. No escalation is needed and none was made. Do not add one.
 r.Streamline.DLSSG.Enable=1
```

### `GNGameUserSettings.h`

```diff
-	void SetAAMode(EGN_AAMode Mode) { AAMode = Mode; }
+	// ⚠ NOT A PLAIN FIELD WRITE ANY MORE. The AA row owns r.NGX.DLSS.Enable, so
+	// choosing a row is what transfers the DLSS surface from the project config
+	// to the player — see bGNDLSSSurfaceOwned. A one-line setter cannot do that
+	// and must not be inlined back to one.
+	void SetAAMode(EGN_AAMode Mode);

-	void SetRayReconstruction(bool bEnabled) { bRayReconstruction = bEnabled; }
+	// Like SetAAMode, this takes ownership of the DLSS surface: the denoiser
+	// mode is only meaningful while DLSS is live, so deciding it is deciding
+// DLSS state.
+	void SetRayReconstruction(bool bEnabled);
```

Plus, in the transient-never-persisted block:

```diff
+	// --- DLSS surface ownership (transient, never persisted) ------------------
+	// ⛔ THIS FLAG IS THE WHO DLSS-PRECEDENCE FIX. ... (full rationale)
+	bool bGNDLSSSurfaceOwned = false;
```

Plus one corrected stale citation: `r.PathTracing` is `False` at **`DefaultEngine.ini:340`**, not
`:272` (line 272 is blank). Project doctrine is that an unopened `file:line` is a hypothesis.

### `GNGameUserSettings.cpp`

**1. The writer grew a priority parameter.** All ~25 existing call sites are source-compatible.

```diff
-static bool SetGNCVarInt(const TCHAR* Name, int32 Value, bool bVerify = true)
+static bool SetGNCVarInt(const TCHAR* Name, int32 Value, bool bVerify = true,
+                         EConsoleVariableFlags Priority = ECVF_SetByGameSetting)
 {
-	Var->Set(Value, ECVF_SetByGameSetting);
+	Var->Set(Value, Priority);
```

**2. The turn-off write, which did not exist anywhere in the project.**

```diff
-	bool TryApplyDLSSUpscaler(UGNGameUserSettings& Settings, EGN_AAMode Mode)
+	bool TryApplyDLSSUpscaler(UGNGameUserSettings& Settings, EGN_AAMode Mode,
+	                          EConsoleVariableFlags Priority)
 	{
-		if (!IsGNDLSSRow(Mode) || !Settings.IsDLSSAvailable())
+		if (!Settings.IsDLSSAvailable())
 		{
 			return false;
 		}
+		if (!IsGNDLSSRow(Mode))
+		{
+			// ⛔ THE TURN-OFF. ...
+			SetGNCVarInt(G_DLSSEnableCVarNames[0], 0, false, Priority);
+			return false;
+		}
 
-		if (!SetGNCVarInt(G_DLSSEnableCVarNames[0], 1))
+		if (!SetGNCVarInt(G_DLSSEnableCVarNames[0], 1, true, Priority))
 		{
 			return false;
 		}
```

**3. The AA mode, gated on ownership so the boot default is untouched.**

```diff
+	const EConsoleVariableFlags AAWritePriority = bGNDLSSSurfaceOwned
+		? ECVF_SetByCode
+		: ECVF_SetByGameSetting;
...
-	SetGNCVarInt(TEXT("r.AntiAliasingMethod"), AAMethod);
+	if (bGNDLSSSurfaceOwned)
+	{
+		SetGNCVarInt(TEXT("r.AntiAliasingMethod"), AAMethod, true, AAWritePriority);
+	}
 
-	const bool bDLSSModeSelected = TryApplyDLSSUpscaler(*this, AAMode);
+	const bool bDLSSModeSelected = TryApplyDLSSUpscaler(*this, AAMode, AAWritePriority);
```

**4. The denoiser now keys off the player's choice, not off a cvar read-back.**

```diff
-	const IConsoleVariable* DLSSEnable = IConsoleManager::Get().FindConsoleVariable(G_DLSSEnableCVarNames[0]);
-	const bool bDLSSLive = DLSSEnable != nullptr && DLSSEnable->GetInt() != 0;
-	const bool bDLSSRROn = bRayReconstruction && bDLSSLive && IsRayReconstructionAvailable();
-	if (bDLSSLive)
+	if (bGNDLSSSurfaceOwned)
 	{
-		SetGNCVarInt(G_DLSSDenoiserModeCVarNames[0], bDLSSRROn ? 1 : 0, bDLSSRROn);
+		const bool bDLSSRROn = bRayReconstruction && bDLSSModeSelected && IsRayReconstructionAvailable();
+		SetGNCVarInt(G_DLSSDenoiserModeCVarNames[0], bDLSSRROn ? 1 : 0, bDLSSRROn, AAWritePriority);
 	}
```

**5. The two setters, moved out of the header, and `SetToDefaults`.**

```diff
+void UGNGameUserSettings::SetAAMode(EGN_AAMode Mode)
+{
+	AAMode = Mode;
+	bGNDLSSSurfaceOwned = true;
+}
+
+void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)
+{
+	bRayReconstruction = bEnabled;
+	bGNDLSSSurfaceOwned = true;
+}
```

```diff
 	QualityTier = EGN_QualityTier::Reference;
 	bAutoApplyHDROutput = true;
+	// ⚠ Restore Defaults TAKES OWNERSHIP of the DLSS surface ... AAMode is TSR on
+	// the line above, and a TSR row now means "TSR, DLSS off" ...
+	bGNDLSSSurfaceOwned = true;
```

**6. The Low tier's `r.AntiAliasingMethod` write escalates on the same terms**, so applying a tier
while the player owns the AA surface cannot log a refusal the player's own row overwrites on the next
line:

```diff
-		SetGNCVarInt(TEXT("r.AntiAliasingMethod"), 4);
+		SetGNCVarInt(TEXT("r.AntiAliasingMethod"), 4, true,
+			bGNDLSSSurfaceOwned ? ECVF_SetByCode : ECVF_SetByGameSetting);
```

**7. The `SET-BY PRECEDENCE` block was rewritten** — it previously named `0x04` as "the one that
bites" and listed `[SystemSettings]` as a live blocker without saying which keys. A new
`DLSS PRECEDENCE` block sits after it. Two stale claims were corrected while there: the
`r.Lumen.HardwareRayTracing` removal record pointed at `DefaultEngine.ini:90-99` (the record is at
`:116-127`), and the file's "THE REAL INVARIANT" note claimed `ApplyGraphicsSettings()` reads
`r.NGX.DLSS.Enable` directly, which it no longer does.

Structural checks run (no compiler): braces `delta=0`, parens `delta=0` in both files; all 11
`DefaultEngine.ini:<n>` citations in both files re-resolved against the current ini, **0 stale**.

---

## 5. How TSR now disables DLSS

1. The player picks the TSR row. `SetAAMode(TSR)` stores it and sets `bGNDLSSSurfaceOwned = true`.
2. `ApplyGraphicsSettings()` (reached from `ApplyNonResolutionSettings()`, from `ApplyQualityTier()`,
   or from a direct `ApplyGraphicsSettings()` call after a menu change) computes
   `AAWritePriority = ECVF_SetByCode` **0x0E** instead of 0x03.
3. `r.AntiAliasingMethod` is written `4` at 0x0E — beating `[SystemSettings]` 0x05 **and** the device
   profile 0x07, so the Off and TAA rows work too.
4. `TryApplyDLSSUpscaler` sees `IsGNDLSSRow(TSR) == false`, confirms the plugin is present, and writes
   **`r.NGX.DLSS.Enable = 0` at 0x0E**. `CanChange` passes because `0x0E >= 0x05`. DLSS is off.
5. The denoiser block writes `r.NGX.DLSS.DenoiserMode = 0` at 0x0E, because `bDLSSModeSelected` is
   now `false` — decided from the row, not read back from a cvar the ini was holding.
6. Selecting a DLSS row reverses all three: `r.NGX.DLSS.Enable = 1`, `r.NGX.DLSS.Preset = 0`
   (per-mode model, the class's documented position), `DenoiserMode = 1` if the RR toggle is on.

While `bGNDLSSSurfaceOwned` is false, **none** of these cvars is written at all. The ini's
`1 / 12 / 6 / 1 / 0` stands and no spurious verification noise is produced.

### One visible consequence, stated plainly

A player who **opens the menu and picks the DLSS row** now gets `r.NGX.DLSS.Preset = 0` where before
the ini forced `12` into effect (`log:2525`). That is not a regression introduced here — it is this
class's long-argued position (see the `EDLSSPreset` block in the `.cpp`: the class cannot know which
quality mode the render resolution will select, and `r.NGX.DLSS.Preset` is an override on top of the
per-mode default, so forcing a single value is a coin toss). Fixing precedence makes the code do what
it always said it did. **The shipped default for a player who never opens the menu is untouched at
12.** Flagging it because it is a rendering change on the DLSS row and LO should know.

### Not affected, and why

`r.Streamline.DLSSG.*` was flagged as possibly outranking the menu. It does not.
`UStreamlineLibraryDLSSG::SetDLSSGMode` writes those cvars with `SetWithCurrentPriority`
(`StreamlineLibraryDLSSG.cpp:281`, `:287`), which reuses the cvar's **current** priority
(`IConsoleManager.h:772-787`) with `MaxPriority = ECVF_SetByConsole` — so the FG path already writes
at the ini's 0x05 and wins. No escalation was added, and `DefaultEngine.ini:469/:476/:480` are
untouched.

---

## 6. PIE verification

**Nothing here has been run.** No build, no editor, no PIE. This is the recipe.

### 6.1 Default path must be unchanged (do this first)

1. Launch PIE with the menu untouched. Delete
   `Saved/Config/WindowsEditor/GameUserSettings.ini` first if you want a clean default; note that a
   file containing `AAMode=DLSSQuality` is *not* the default — it latches nothing on its own, but it
   changes which row is persisted.
2. Grep the boot log:

```
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Set CVar \[\[r\.NGX|Set CVar \[\[r\.Streamline\.DLSSG'
```

**Expected, unchanged from today:**

```
LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
```

3. And the capability line, which must still read:

```
2813: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2842: LogStreamline: FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1
```

4. And the regression check for the fix: **`GN settings: 'r.NGX.DLSS.Preset' did not take` must be
ABSENT** when the menu is untouched. Before the fix it fired on every boot that had a DLSS row
persisted (`log:2525`). With the ownership latch closed the class does not attempt the write, so
neither the warning nor a phantom `UnappliedCVarNames()` entry appears.

### 6.2 The defect itself — TSR must now turn DLSS off

1. PIE, open the settings menu, set **AA / Upscaling → TSR**, apply.
2. In the editor console (not the log — the console gives value *and* `SetBy`):

```
r.NGX.DLSS.Enable
```

**Expected: `r.NGX.DLSS.Enable = "0" (ECVF_SetByCode)`.**

3. In the log, **no** line of this shape may appear for this action:

```
Setting the console variable 'r.NGX.DLSS.Enable' with 'SetByGameSetting' was ignored
```

4. `DidLastApplyTakeEffect()` should be `true` and `GetUnappliedCVarNames()` empty. The menu's
   "requested but not applied" line must be clear.
5. Regression: the log must still contain **no** `GN settings: 'r.NGX.DLSS.Enable' did not take`.

### 6.3 The reverse — a DLSS row must turn it back on

1. Set **AA / Upscaling → DLSS Super Resolution**, apply.
2. Console: `r.NGX.DLSS.Enable` → **expected `1` (ECVF_SetByCode)**;
   `r.NGX.DLSS.Preset` → **expected `0` (ECVF_SetByCode)** — see §5, this is the visible change;
   `r.NGX.DLSS.DenoiserMode` → **expected `1`** if the Ray Reconstruction toggle is on (it is, by
   default, and `IsRayReconstructionAvailable()` is true on the Reference tier).
3. `r.NGX.DLSSRR.Preset` → **expected still `6`**, and its `SetBy` still `ECVF_SetBySystemSettingsIni`.
   The class never writes it, by decision; if this reads anything else, something else is writing it.

### 6.4 The AA rows that were also dead

Set **AA / Upscaling → Off**, apply. Console: `r.AntiAliasingMethod` → **expected `0`
(ECVF_SetByCode)**. Before the fix this could not land — it lost to `[SystemSettings]` `:324` at 0x05
*and* to `DefaultDeviceProfiles.ini:296` at 0x07. Then set **TAA**, apply, expect `2`.

### 6.5 Reflex must be untouched

```
t.Streamline.Reflex.Enable
```

**Expected `1`**, and `log` line 2842 `lowLatencyAvailable=1` must still be present. The class never
touches a `t.` cvar; `DefaultEngine.ini:510-511` are unchanged.

---

## 7. Deliberately left alone

| Thing | Why |
|---|---|
| `r.NGX.DLSS.Preset=12`, `r.NGX.DLSSRR.Preset=6`, `DenoiserMode=1`, `Enable=1`, `BuiltInDenoiserOverride=0` | The shipped, log-proven default. Task requires it unchanged; §3(a) explains why moving them is not the fix. |
| `r.Streamline.UnregisterReflexPlugin=0` and its comment | Deliberate dead-branch guard, per the task. Untouched. |
| `t.Streamline.Reflex.Enable/Mode` | `t.` prefix, hardware-verified via `lowLatencyAvailable=1`. Untouched. |
| `r.Streamline.DLSSG.Enable/FramesToGenerate/DynamicResolutionMode` | Already win via `SetWithCurrentPriority`. §5. |
| `r.Lumen.HardwareRayTracing.LightingMode=0` at `DefaultEngine.ini:128` | A **live** 0x04-over-0x03 refusal (`log:2526`), but it is not a DLSS cvar and not in the task's list. Recorded in the `.cpp` precedence block as an open item rather than silently expanded into. |
| `r.AntiAliasingMethod=4` in `[SystemSettings]` and `DefaultDeviceProfiles.ini:296` | Both left in place. `0x0E` outranks both, so the menu now wins; editing them would change what a *non-menu* boot does for no gain. |
| `r.NGX.DLSSRR.Preset` and `r.NGX.DLSS.BuiltInDenoiserOverride` in C++ | Not written by the class, by decision (cannot know the input signal; no menu row). The ini's `6`/`0` therefore remain the only authority, which is the shipped default. |
| `Fog`, `RT` and every other ini line | Out of scope. Only two comment blocks were added to `DefaultEngine.ini`; no line was added, removed, moved or re-valued anywhere in the file. |
| `DefaultDeviceProfiles.ini`, `DefaultScalability.ini` | Not in this lane's file list. Untouched. |
| A build | Forbidden by the task. Structural checks only: brace/paren balance, declaration-vs-definition match, and a full re-resolution of all 11 ini line citations. |

**Known residual honesty gap, not papered over:** on a fresh launch where the player has never
touched the menu, the AA row reads TSR while `r.NGX.DLSS.Enable` is `1` from the ini. That is the
*shipped project default* the task forbids me to change. It is the same class of gap the
`IsAAModeResolutionDriven()` / `IsSelectedAAModeAvailable()` read-backs already exist to let a menu
describe honestly; changing the shipped default to close it is a design decision for LO, not a
side effect of a precedence fix.
