# w99 RV30 — Streamline UE plugin code review (read-only lane)

- **Lane:** RV30, read-only code review of the NVIDIA Streamline UE plugins in
  `Plugins/StreamlineCore/Source/**` and `Plugins/Streamline/**`.
- **Constraints honored:** no source edits, no file creation except this report, no UBT, no
  editor, no tests. Clang LSP diagnostics ignored (no UE include paths); UBT is the authority
  and was not run, so **build state on UE 5.9 is `UNVERIFIED`**.
- **Context:** project mid-migration UE 5.8.3 → 5.9 Preview 2. A prior fix lane applied
  UE 5.9 FormatStringSan fixes at 11 lines in 6 files. Those edits are verified in §1 and are
  correct — none is re-reported.
- **Engine ground truth used:** `E:\fortnite\UE_5.9` source tree (verified locally, not from
  memory). SDK ground truth: the bundled Streamline headers under
  `Plugins/StreamlineCore/Source/ThirdParty/Streamline/include/` (`sl_helpers.h`,
  `sl_struct.h`, `sl_result.h`, `sl_dlss_g.h`) plus Microsoft Learn (fetched through the
  required `127.0.0.1:4444` proxy).

**Result: 16 findings — 1 High, 2 Medium, 13 Low. None blocks the 5.9 migration by itself;
F1 is the one outright wrong-result logic defect, F2 the one crash path.**

---

## 1. Verification of the prior FormatStringSan pass

All 11 edits exist as described and are correct. Current text re-read this session:

| File:line | Current code | Verdict |
|---|---|---|
| `Plugins/StreamlineCore/Source/StreamlineBlueprint/Public/StreamlineLibrary.h:169` | `TEXT("%s should not be called with an invalid enum value (%lld) \"%s\""), ..., int64(Value), ...` | Correct — `%lld` matches `int64` |
| `StreamlineLibrary.h:203` | `... (%lld) ...`, `int64(Value)` | Correct |
| `Plugins/StreamlineCore/Source/StreamlineRHI/Private/StreamlineAPI.cpp:101` | `(%d, %s)`, `static_cast<int32>(SupportedResult)` | Correct — `sl::Result` is `enum class` (`sl_result.h:32`), `%d` needs the cast |
| `StreamlineAPI.cpp:109` | `static_cast<int32>(VersionResult)` | Correct |
| `StreamlineAPI.cpp:113` | `static_cast<int32>(RequirementsResult)` | Correct |
| `Plugins/StreamlineCore/Source/StreamlineRHI/Private/StreamlineRHI.cpp:1233` | `static_cast<uint32>(Preferences.logLevel)` | Correct |
| `StreamlineRHI.cpp:1235` | `0x%llx %s`, `static_cast<uint64>(Preferences.flags)` | Correct — `PreferenceFlags` is `uint64` (`sl_core_types.h:520`); this was the dangerous truncation |
| `StreamlineRHI.cpp:1251` | `static_cast<int32>(Result)` | Correct |
| `Plugins/StreamlineCore/Source/StreamlineD3D12RHI/Private/StreamlineD3D12RHI.cpp:604` | `static_cast<int32>(Result)` | Correct |
| `Plugins/StreamlineCore/Source/StreamlineD3D11RHI/Private/StreamlineD3D11RHI.cpp:311` | `static_cast<int32>(Result)` | Correct |
| `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:683` | `static_cast<int32>(State.status)` | Correct |

**Same-class sites the pass did not touch, `UNVERIFIED` against the 5.9 checker** (left alone
deliberately; varargs-safe on MSVC x64 because `HRESULT`/`long` is 32-bit and `bool` promotes
to `int`, so these are not the same 64-bit truncation class as the fixed ones):
`StreamlineD3D12RHI.cpp:552` (`0x%x` with `HRESULT`), `StreamlineD3D11RHI.cpp:290` (`%d` with
`HRESULT`), `StreamlineRHI.cpp:1234` (`%u` with `bool` `Preferences.showConsole`). Cast them
only if a build flags them.

---

## 2. Findings, severity-ordered

### F1 — HIGH. `r.Streamline.ViewIndexToTag` operator-precedence bug: the documented default tags only view 0, and every configured index selects the wrong view.

**Location:** `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp:295`

```cpp
if (const int32 ViewIndexToTag = CVarStreamlineViewIndexToTag->GetInt() != -1)
```

`!=` binds tighter than the assignment, so the initializer is the **bool**
`(GetInt() != -1)`, implicitly converted to `int32` 0 or 1. `ViewIndexToTag` is therefore
never the configured value; it is a 0/1 flag.

**Defect, measured against the cvar's own help text**
(`StreamlineViewExtension.cpp:106-112`: `-1: all views (default)`, `0: first view`,
`1..n: nth view`):

| cvar | `GetInt() != -1` | `ViewIndexToTag` | Loop keeps |
|---|---|---|---|
| **-1 (default, "all views")** | false | **0** | only view index 0 — every other view is dropped |
| 0 ("first view") | true | **1** | view index 1 — the second view, not the first |
| 1 ("nth view") | true | 1 | view 1 — correct only by coincidence |
| 2..n | true | **1** | view 1 regardless of n |

Single-view rendering is unaffected only by accident: with one view, cvar 0's wrong index 1
matches nothing and the list is left alone. Multi-view (split-screen, multi-viewport captures)
silently tags the wrong view or drops all but one.

**Evidence that the intended logic is known in this codebase:** the correct sibling is
`StreamlineViewExtension.cpp:560-562` —

```cpp
const int ViewIndexToTag = GetViewIndexToTag();
const bool bTagAllViews = -1 == GetViewIndexToTag();
const bool bTagThisView = bTagAllViews || (ViewIndexToTag == GetViewIndex(&View));
```

**Exact fix:**

```cpp
const int32 ViewIndexToTag = CVarStreamlineViewIndexToTag->GetInt();
if (ViewIndexToTag != -1)
{
    for (int32 ViewIndex = 0; ViewIndex < ViewsInThisBackBuffer.Num(); ++ViewIndex)
    {
        ...
    }
}
```

---

### F2 — MEDIUM. `WrapSwapChain` asserts *before* its own null guard, and both RHI callers register a null swapchain after a failed creation.

**Location:** `Plugins/StreamlineCore/Source/StreamlineDXGIRHI/Private/StreamlineDXGISwapchainProxy.cpp:145-152`

```cpp
bool FStreamlineDXGISwapChainProxy::WrapSwapChain(IDXGISwapChain** ppSwapChain, ...)
{
    check(ppSwapChain && *ppSwapChain);

    if (ppSwapChain == nullptr || *ppSwapChain == nullptr)
    {
        return false;
    }
```

The defensive guard is unreachable in any build where `DO_CHECK == 1` (Debug and
Development; `Engine/Source/Runtime/Core/Public/Misc/Build.h:269-274`). The function's own
contract in the header (`StreamlineDXGISwapchainProxy.h:119-123`) says
"`@return true if wrapping succeeded, false if the swap chain was left unchanged`" — the
`check` contradicts the documented contract. When `CreateSwapChainForHwnd` /
`CreateSwapChain` fail (device removed, OOM, invalid desc) the out-pointer is null and a
Development build crashes on the assert instead of returning the failure HRESULT.

**Callers additionally ignore the result:** after `ensure(WrapSwapChain(...))` they call
`StreamlineRHI->OnSwapchainCreated(*ppSwapChain, bUseStreamlineProxy)` unconditionally:

- `StreamlineD3D12RHI.cpp:102-107` and `:129-134`
- `StreamlineD3D11RHI.cpp:87-92` and `:113-118`

`OnSwapchainCreated(nullptr, true)` does not dereference (it takes the
`bIsKnownStreamlineProxy` branch because `IsPluginSideSwapchainProxyEnabled()` is true on
5.8+, `StreamlineDXGISwapchainProxy.cpp:136-143`), but it increments the proxy counter for a
swapchain that does not exist, and the `ensure` produces a non-fatal report on top of the
failed creation.

**Exact fix:** delete the `check` line (keep the guard — it matches the header contract), and
in all four caller blocks only wrap/register on success:

```cpp
if (FStreamlineDXGISwapChainProxy::IsEnabled() && *ppSwapChain != nullptr)
{
    ensure(FStreamlineDXGISwapChainProxy::WrapSwapChain(ppSwapChain, StreamlineRHI, bUseStreamlineProxy));
    StreamlineRHI->OnSwapchainCreated(*ppSwapChain, bUseStreamlineProxy);
}
```

(or gate the whole block on `SUCCEEDED(DXGIResult)`).

---

### F3 — MEDIUM. `QueryInterface` violates the COM identity rule: `IID_IUnknown` returns the wrapped native swapchain, not the proxy.

**Location:** `Plugins/StreamlineCore/Source/StreamlineDXGIRHI/Private/StreamlineDXGISwapchainProxy.cpp:47-87`

`QueryInterface` returns the proxy only for the swapchain interfaces and the proxy's own IID
(`:75`). Everything else — including `IID_IUnknown`, `IID_IDXGIObject`,
`IID_IDXGIDeviceSubObject` — falls through to `WrappedSwapchain->QueryInterface(...)`
(`:84`). Those three are *implemented by the proxy itself*
(`StreamlineDXGISwapchainProxy.h:54-67`; the class derives from `IDXGISwapChain4`, `:42`), so
the fallthrough is not only a spec violation but unnecessary.

**Evidence (Microsoft Learn, fetched through the proxy):**
<https://learn.microsoft.com/en-us/windows/win32/com/rules-for-implementing-queryinterface>
— "For any given object instance, a call to QueryInterface with IID_IUnknown must always
return the same physical pointer value. This allows you to call QueryInterface on any two
interfaces and compare the results to determine whether they point to the same instance of an
object." The same page: "It must be possible to query successfully for any interface on an
object from any other interface."

Consequences: `QI(proxy, IID_IDXGISwapChain4)` → proxy, but `QI(proxy, IID_IUnknown)` →
native pointer; a caller that obtains `IUnknown` and QIs again lands on the native object and
permanently bypasses the proxy's `Present`/`Present1` hooks (`:117-133`). The two-pointer
identity also breaks the "same instance" comparison the rule exists for.

**Exact fix:** return `this` for the base IIDs as well, since the class implements them:

```cpp
if (IsSwapChainInterface(riid)
    || riid == __uuidof(IUnknown)
    || riid == __uuidof(IDXGIObject)
    || riid == __uuidof(IDXGIDeviceSubObject)
    || riid == __uuidof(FStreamlineDXGISwapChainProxy))
{
    AddRef();
    *ppvObj = this;
    return S_OK;
}
```

The native-support probe at `:61-72` can stay limited to `IsSwapChainInterface(riid)`.

---

### F4 — LOW. Signature verification leaks crypt handles on every failure path (fail-closed direction is correct).

**Location:** `Plugins/StreamlineCore/Source/StreamlineRHI/Private/StreamlineSecureLoad.cpp`

- `:192-195` — `CryptMsgGetParam` fails: `hStore` and `hMsg` (opened at `:170-180`) are never closed.
- `:199-202` — `LocalAlloc` fails: `hStore`, `hMsg` leak.
- `:210-214` — second `CryptMsgGetParam` fails: `pSignerInfo` is freed, `hStore`/`hMsg` leak.
- `:243-245` — `hStore2` fails to open: `hMsg2` (opened `:222`), `hStore`, `hMsg` leak.
- `:261-264` — signer cert not found: `hStore2` is closed but `hMsg2`, `hStore`, `hMsg` leak.

`hMsg2` is closed only on the success path at `:318`.

**Explicit non-finding (recorded so it is not re-litigated):** the function is **fail-closed**.
`bool valid = false;` at `:138`, set true only on the full success path at `:307`, and
`slVerifyEmbeddedSignature` overwrites its own `valid = true` with the WinVerifyTrust status at
`:439`. There is no fail-open here.

**Exact fix:** one cleanup path (RAII wrapper or `goto cleanup`) that closes `hMsg2`,
`hStore2`, `hMsg`, `hStore` and frees both `CMSG_SIGNER_INFO` blocks before every return.
Only affects the failure path of a one-shot validation at plugin load, hence Low.

---

### F5 — LOW (latent crash). The `OnBeginPIE` assertion is unsatisfiable by construction; it is dead in UE 5.9 only because the delegate never fires for that mode.

**Location:** `Plugins/StreamlineCore/Source/StreamlineRHI/Private/StreamlineRHI.cpp:332-342`

```cpp
const bool bIsSupportedMode = !bIsMultiplayer && !bIsSimulating && (PlayMode == EPlayModeType::PlayMode_InEditorFloating);
bIsSupportedPIEActive = bIsSupportedMode;
bIsUnsupportedPIEActive = !bIsSupportedMode && (PlayMode != EPlayModeType::PlayMode_InNewProcess);

if (PlayMode == EPlayModeType::PlayMode_InNewProcess)
{
    check(bIsSupportedPIEActive == true && bIsUnsupportedPIEActive == false);
}
```

In the `InNewProcess` branch, `bIsSupportedMode` is necessarily false (the mode is not
`InEditorFloating`), so `bIsSupportedPIEActive == false` and the check always fails if
reached — the correct invariant for this branch is
`!bIsSupportedPIEActive && !bIsUnsupportedPIEActive`. It is currently unreachable: UE 5.9
dispatches `PlayMode_InNewProcess` at `Engine/Source/Editor/UnrealEd/Private/PlayLevel.cpp:1206`
to `StartPlayInNewProcessSession`, while the only `BeginPIE` broadcast is at
`PlayLevel.cpp:2660`, and `PlayLevelNewProcess.cpp` contains **zero** `BeginPIE` matches
(verified by grep this session). A latent landmine if the editor ever broadcasts `BeginPIE`
for a NewProcess launch.

**Exact fix:** delete the `if`/`check` block (`:339-342`); the comment above it already states
the intent.

---

### F6 — LOW. Reflex diagnostics print the wrong `sl::Result` variable, and the failure branch is unreachable in check-enabled builds.

**Location:** `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp:125` and `:133`

```cpp
sl::Result ResultReflexGetState = CALL_SL_FEATURE_FN(sl::kFeatureReflex, slReflexGetState, ReflexState);
checkf(ResultReflexGetState == sl::Result::eOk, TEXT("slReflexGetState failed (%s)"), ANSI_TO_TCHAR(sl::getResultAsStr(Result)));
```

`Result` is the earlier feature-support result and is necessarily `eOk` inside the
`if (sl::Result::eOk == Result)` branch at `:120`, so a firing check prints
`failed (eOk)`. The `else` at `:131-134` logs the same wrong variable. Additionally, with
`DO_CHECK == 1` the `checkf` halts before the `else` can ever run, so the branch is
Development-unreachable and Shipping-only — where it then logs the misleading value.

**Exact fix:** pass `ResultReflexGetState` to both messages. If `slReflexGetState` failure is
meant to be non-fatal (the function already falls back to `bStreamlineReflexSupported`),
replace the `checkf` with a log so the code path is testable.

---

### F7 — LOW. Duplicated reset block in the Reflex latency reset path.

**Location:** `StreamlineReflex.cpp:494-526` — lines `:511-526` repeat `:494-509` verbatim
(same eleven members assigned `0.0f`, including `AverageTotalLatencyMs`,
`AverageGameLatencyMs`, `AverageRenderLatencyMs` and the six offsets). No functional effect.

**Exact fix:** delete `:511-526`.

---

### F8 — LOW. Unregister paths call `Get()` with the default `bCreateIfInvalid = true`, constructing replacement objects during teardown.

**Location:** `StreamlineReflex.cpp:789-800`, plus the `OnPreShutdown` lambda at `:777-784`.

`FStreamlineMaxTickRateHandler::Get(bool bCreateIfInvalid = true)` and
`FStreamlineLatencyMarkers::Get(bool bCreateIfInvalid = true)` (`StreamlineReflex.h:76` and
`:158`) allocate on demand. Registration legitimately creates them (`:769-775`), but the
unregister path also calls `Get()` — so if the singleton is already null (registration skipped
by the `FNullPlatformApplicationMisc::IsUsingNullApplication()` branch at `:762-767`, or a
previous `Reset()`), teardown silently constructs a fresh instance just to unregister a
modular feature that was never registered. Same for the shutdown lambda: if the instance had
been reset before `OnPreShutdown` fired, `RemoveMessageHandler` would target the new object and
leave the old handler pointer in `WindowsApplication`'s list.

Whether that ordering ever occurs in practice is `UNVERIFIED` (it is an engine shutdown-order
question), so this is Low.

**Exact fix:** `Get(/*bCreateIfInvalid=*/ false)` with a null check in
`UnregisterStreamlineReflexHooks` and in the lambda.

---

### F9 — LOW (dead code). Five unused delegate handles and an unused instance counter in the DLSSG translation unit.

**Location:** `StreamlineDLSSG.cpp:38-43` and `:127`

`OnPreRHIViewportCreateHandle`, `OnPostRHIViewportCreateHandle`, `OnSlateWindowDestroyedHandle`,
`OnPreResizeWindowBackBufferHandle`, `OnPostResizeWindowBackBufferHandle` are declared and
never read or written anywhere (grep over the whole file: only the declarations). Only
`OnBackBufferReadyToPresentHandle` (`:44`) is used, at `:405` and `:415`.
`static int32 NumDLSSGInstances = 0;` (`:127`) has no other occurrence.

**Exact fix:** delete the five handles and `NumDLSSGInstances`.

---

### F10 — LOW (dead branch + typo). The "elide the copy" optimization in the DeepDVC pass is hardcoded off with its real expression commented out.

**Location:** `Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineViewExtension.cpp:854-855`

```cpp
//const bool bHasImplicitUAVCompatibilityViaStreamlneSwapChainProvider = StreamlineRHIExtensions->IsSwapchainProviderInstalled();
const bool bHasImplicitUAVCompatibilityViaStreamlneSwapChainProvider = false;
```

The comment above (`:851-852`) describes the case where the copy is unnecessary; the live
constant makes `bNeedsCopies` (`:858`) always true unless SceneColor already carries
`TexCreate_UAV`. This is a performance-only defect (extra intermediate resources/copies), and
the hardcode may be deliberate — but the commented-out line plus the misspelling
("Streamlne") reads as an accidental disable.

**Exact fix:** either restore the expression (and fix the spelling to `Streamline`) or delete
the constant, the commented line, and reword the comment to state the optimization is not
used.

---

### F11 — LOW (dead declaration). `BeginRenderViewFamilyDeepDVC` is declared and has no definition or caller.

**Location:** `Plugins/StreamlineCore/Source/StreamlineCore/Public/StreamlineDeepDVC.h:31`

Grep over all of `Plugins/StreamlineCore/Source` returns only this declaration. The DLSSG
analogue (`StreamlineDLSSG.h:37`) *is* defined (`StreamlineDLSSG.cpp:761`) and called
(`StreamlineViewExtension.cpp:331`), so this is a leftover, not a parallel API awaiting a
caller.

**Exact fix:** remove the declaration (or define and wire it if DeepDVC view-family setup is
actually intended).

---

### F12 — LOW (wrong macro prefix, dead definitions). The MSVC branch defines `DLSS_*` deprecated-warning macros, but every call site uses `SL_*`.

**Location:** `Plugins/StreamlineCore/Source/StreamlineRHI/Private/StreamlineRHIPrivate.h:30-35`

The `_MSC_VER` branch defines `DLSS_DISABLE_DEPRECATED_WARNINGS` /
`DLSS_RESTORE_DEPRECATED_WARNINGS`; the only call sites are
`StreamlineAPI.cpp:148/:150` and `:705/:709`, which use `SL_DISABLE_DEPRECATED_WARNINGS` /
`SL_RESTORE_DEPRECATED_WARNINGS`. On MSVC those resolve to the SDK's own definitions in
`ThirdParty/Streamline/include/sl_helpers.h:47-51`, so the local MSVC branch is dead. If
`sl_helpers.h` were ever not visible, MSVC builds would silently lose the pragma (the
`#else` branch defines the `SL_*` names as empty, but `_MSC_VER` is defined, so the `#elif`
wins with the wrong names).

**Exact fix:** rename the two macros in the `_MSC_VER` branch to `SL_*` (keeping the same
pragmas), or delete the local block entirely and rely on `sl_helpers.h`.

---

### F13 — LOW (wrong diagnostic value). `ValidateNumSwapchainProxies` logs a hardcoded `1` as the valid maximum.

**Location:** `StreamlineRHI.cpp:436`

```cpp
UE_LOG(..., TEXT("... valid range of [0, %d] ..."), ..., NumActiveSwapchainProxies, /*GetMaxNumSwapchainProxies()*/ 1);
```

The message can claim a range of `[0, 1]` while the actual maximum is larger, because the
real call was commented out and replaced with a literal. Diagnostics only.

**Exact fix:** `GetMaxNumSwapchainProxies()` (compute once into a local).

---

### F14 — LOW (cosmetic). Stray `)` in the `RequestedFeatures` log line.

**Location:** `StreamlineRHI.cpp:458` — `TEXT("RequestedFeatures = %s)")`. Log-only.

**Exact fix:** drop the `)`.

---

### F15 — LOW (dead local). Unused `TArray<FString>` in the feature-command-line parsing function.

**Location:** `StreamlineRHI.cpp:827` — `TArray<FString> FeatureEnableDisableCommandlines;`
has no use in its scope. (The same-named array at `:1078`, used through the lambda at `:1092`
and logged at `:1238`, belongs to a different function and is correct.)

**Exact fix:** delete `:827`.

---

### F16 — LOW (stale comments). Two comments reference `SetStreamlineDLSSGState`, which does not exist in the file.

**Location:** `StreamlineDLSSG.cpp:631` ("...see SetStreamlineDLSSGState") and `:644` ("TODO
incorporate the checks (foreground, viewport large enough) from SetStreamlineDLSSGState").
Grep over all of `Plugins/StreamlineCore/Source` finds these comments only — no definition,
no declaration, no caller. The nearest real logic is the mode selection at `:642` and
`GetStreamlineDLSSGNumFramesToGenerate()` at `:645`.

**Exact fix:** reword both comments to name the real code path, or delete them; the `:644`
TODO describes checks that no longer exist anywhere.

---

## 3. Verified non-issues (do not re-report)

- **`isSignedByNVIDIA` is not a fail-open.** `valid` starts `false`
  (`StreamlineSecureLoad.cpp:138`) and is set only on the full success path (`:307`);
  `slVerifyEmbeddedSignature` starts `true` but immediately replaces it with the
  WinVerifyTrust status (`:439`). Only the handle cleanup defects (F4) remain.
- **The asymmetric hook registration in `StreamlineCore.cpp:143-146` vs `:190-193` is benign.**
  Startup registers DLSSG hooks on `ForceTagStreamlineBuffers() || IsStreamlineDLSSGSupported()`;
  shutdown unregisters only on `IsStreamlineDLSSGSupported()`. The unregister function is an
  empty body (`StreamlineDLSSG.cpp:424-427`), so nothing is left registered either way.
- **The `SetTag`/`SetTagForFrame` split is intentional and correct**: deprecated `SLsetTag` is
  gated behind `ShouldUseSlSetTag()` and the frame-based path is selected via
  `sl::PreferenceFlags::eUseFrameBasedResourceTagging` (`StreamlineRHI.cpp:1227-1230`).
- **Null-tagging textures in the D3D12/D3D11 `TagTextures` paths is deliberate**, per the
  D3D12 comment at `StreamlineD3D12RHI.cpp:433-437` ("explicitely nulltagging") and the
  `eOnlyValidNow`/`eValidUntilEvaluate` lifecycle selection at
  `StreamlineD3D11RHI.cpp:227`.
- **`unreal.Rotator`-style engine traps do not apply here** (no Unreal Python in this lane).

## 4. Observations, `UNVERIFIED` (not counted as findings)

- `StreamlineDLSSG.cpp:618-624` zeroes `GDLSSGMinGeneratedFrames`/`GDLSSGMaxGeneratedFrames`
  before `:645` calls `GetStreamlineDLSSGNumFramesToGenerate()`; the min/max are only restored
  at `:673-676`, after the call. On the first `bQueryOncePerAppLifetimeValues` pass the state
  query could therefore receive `numFramesToGenerate = 0`. The value is an input to a
  `slDLSSGGetState` query and the empirical product works, so impact is likely nil — but
  confirming it needs a build or a runtime log, which this lane forbids. `UNVERIFIED`.
- Whether UE 5.9's FormatStringSan flags `HRESULT`/`long` with `%x`/`%d` (see §1) is
  `UNVERIFIED`; the previous pass's 11 fixes were all genuine 64-bit truncations and are
  correct regardless.

## 5. Method and coverage

- Every file under `Plugins/StreamlineCore/Source/**` was read at least once this lane:
  `StreamlineCore` (Core, DLSSG, Reflex, DeepDVC, ViewExtension, Menu/UI-related glue),
  `StreamlineRHI` (API, RHI, conversions, secure load, private header),
  `StreamlineD3D11RHI`, `StreamlineD3D12RHI`, `StreamlineDXGIRHI`, `StreamlineBlueprint`,
  `StreamlineShaders` (no functional defects found — only comment typos "channek"/"alphA" at
  `UIHintExtractionPass.cpp:83` and a `GMaxRHIFeatureLevel` vs `View.ShaderMap` nuance at
  `:96` that is not a defect in the current pipeline).
- `Plugins/Streamline/Streamline.uplugin` (+ icon/readme) read: deprecated compatibility
  plugin, `Hidden: true`, `EngineVersion 5.9.0`, `VersionName 8.8.0`, no code. Nothing to
  review.
- `Intermediate/` and `ThirdParty/` were excluded per the brief; `sl_helpers.h`,
  `sl_struct.h`, `sl_result.h`, `sl_core_types.h`, `sl_dlss_g.h` were consulted only as SDK
  ground truth for the findings above.
- Web evidence: Microsoft Learn COM rules page, fetched through `127.0.0.1:4444` (HTTP 200,
  quoted in F3). No other external claim is load-bearing.
- No build, editor, or test was run: the only build-state statement in this report is
  `UNVERIFIED`.

Found 16 issue(s). Ready for implementer.
