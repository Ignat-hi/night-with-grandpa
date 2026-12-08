# G-10 — ensure / crash bundle triage (2026-12-08)

**Lane:** read-only triage, owner ruling #7 (all GAPs to be built/closed).
**Scope:** every `CrashContext.runtime-xml` reachable under `E:\GNight`, re-counted and
re-classified from the files themselves. The inherited "36 bundles (17 Ensure + 12 Crash + 5
Assert + 2 GPUCrash)" is **not what is on disk**, and the specific defects it named are gone.

> ⛔ **Headline.** Re-measured 2026-12-08: **84 bundle files / 58 distinct processes / 7 distinct
> defects** — **81 Ensure, 2 Crash, 1 OutOfMemory, 0 Assert, 0 GPUCrash**. The inherited 36 lived
> in `E:\GNight\Saved\Crashes` and **no longer exist there** (that folder now holds 3, all from the
> 5.9 migration). The population that exists now is **78 packaged Development-build crashes under
> `_ship\Beta1Dev`**, plus 2 under `_ship\Beta0Dev`, 3 in `Saved\Crashes`, and 1 relocated to
> `_staging\w45_crash_optix`. Every bundle is **engine 5.8.4** (`BuildVersion
> ++UE5+Release-5.8-CL-58902052`), i.e. pre-migration; every engine line number in a bundle is a
> 5.8 pointer and has been re-read against the 5.9 tree below.

---

## 1. What was counted, and the instrument

- Command shape (bounded Python walk, no full reads of the 1–4 MB minidumps; each XML capped at
  700 KB): walked `E:\GNight` excluding `.git`, matched the exact filename
  `CrashContext.runtime-xml`, parsed `CrashGUID`, `IsEnsure`, `IsAssert`, `CrashType`,
  `ErrorMessage`, `ExecutableName`, `BuildConfiguration`, `EngineVersion`, `TimeOfCrash`, and the
  first `<Thread>`'s `<CallStack>`/`<PCallStack>`.
- **Counting rule:** one **bundle** = one `UECC-Windows-*/` directory. A `_0000`/`_0001`/`_0002`
  suffix is a *separate crash event in the same process* (UE increments it per crash), so "bundle"
  and "process" are counted separately: 84 bundles, 58 process GUIDs.
- **Not counted as bundles:** `Saved\Config\CrashReportClient` holds **97** `UECC-*` config
  subdirectories. That is a per-crash settings folder, it does not track bundle lifetime, and its
  count does not match 84. It is a third, wrong number; do not use it.
- The two 2026-09-14 **GPUCrash** bundles from the inherited inventory are **not on disk**. No
  `.nv-gpudmp` file exists anywhere in the tree. They survive only as decoded JSON in
  `_staging\aftermath\dump_4FB_0000.json` and `dump_802_0000.json`, analysed in
  `Research\gpu_crash_decode_2026-10-01.md` (null bindless write at GPU VA 0, driver 616.92,
  `Error_DMA_PageFault`, two identical signatures). **Not re-triaged here — already diagnosed.**

### 1.1 The inherited 36 are gone, and so are their signatures

Re-measured `E:\GNight\Saved\Crashes`: **3 bundles**, all dated 2026-12-06/07:

| GUID | type | date |
|---|---|---|
| `UECC-Windows-8F9272674A774E6DE21D098074E1205A_0000` | Ensure | 2026-12-06 19:49 |
| `UECC-Windows-8F9272674A774E6DE21D098074E1205A_0001` | Crash | 2026-12-06 19:49 |
| `UECC-Windows-E32F9B13453509B64577D2B279A5484A_0000` | OutOfMemory | 2026-12-07 18:41 |

String sweep across **all 84** contexts for the four signatures the inherited inventory named:
`RF_ClassDefaultObject` **0**, `InvocationList` **0**, `PipelineStateCache` **0**,
`ScriptDelegates.h` **0**. The 16-save ensures, the `ScriptDelegates.h:1551` ensure and the
`PipelineStateCache.cpp:730` assert **do not exist in any surviving bundle**. They cannot be
triaged from disk because they are not on disk; the honest register entry is *"pruned, not
triaged"*, and the one place they survive is prose in `README.md`.

---

## 2. Inventory, re-measured — 7 defects, 84 bundles

| id | defect | bundles | processes | first .. last (bundle mtime) | exe / config | class |
|---|---|---|---|---|---|---|
| **D1** | Chaos Cloth: non-finite simulation data (`bSimDataIsFinite`) | **46** | 46 | 2026-10-25 16:09 .. 2026-11-07 21:34 | `GrandpaNight` / Development | **(a) already diagnosed** |
| **D2** | Audio components outered to the World survive `CleanupWorld` | **20** | 20 (each co-resident with a D3 bundle) | 2026-10-31 04:31 .. 2026-11-15 09:23 | `GrandpaNight` / Development | **(c) product** |
| **D3** | Procedural-wave payload width ≠ declared format (`QueueAudio`) | **14** | 14 | 2026-11-02 00:47 .. 2026-11-15 09:22 | `GrandpaNight` / Development | **(c) product** |
| **D4** | Interchange import-data ensure during unscoped `ResavePackages` | **1** | 1 (same process as D5) | 2026-12-06 19:49 | `UnrealEditor-Cmd` / Development | **(b) instrument** |
| **D5** | Access violation reading `0x10`, same commandlet, 12 s later | **1** | (same process) | 2026-12-06 19:49 | `UnrealEditor-Cmd` / Development | **(b) instrument** |
| **D6** | Cook OOM — commit/page-file exhaustion at 707/861 packages | **1** | 1 | 2026-12-07 18:41 | `UnrealEditor-Cmd` / Development | **(d) external / (a)** |
| **D7** | Shipping delay-load: `OptiXDenoiseBase.dll` never staged | **1** | 1 | 2026-10-23 18:18 | `GrandpaNight-Win64-Shipping` / Shipping | **(a) diagnosed + fixed** |

Class totals: **(a) 47 · (b) 2 · (c) 34 · (d) 1 · (e) 0.** No bundle is a duplicate of another;
D4/D5 are two events of one process, and D2/D3 co-occur in the same processes but are different
defects with different callstacks and different fixes.

---

## 3. Per-defect detail

### D1 — Chaos Cloth non-finite simulation data — 46 bundles — **(a) already diagnosed**

**Verbatim `ErrorMessage`** (one representative; identical text in all 46, only addresses differ):

```
Ensure condition failed: bSimDataIsFinite
[File:D:\build\++UE5\Sync\Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothSimulationProxy.cpp]
[Line: 989]
Stack:
0x00007ff738f2e76c GrandpaNight.exe!UE::Chaos::ClothAsset::FClothSimulationProxy::WriteSimulationData() []
0x00007ff738f1fbbf GrandpaNight.exe!UE::Chaos::ClothAsset::FClothSimulationProxy::PostSimulate_GameThread() []
0x00007ff738f0430e GrandpaNight.exe!UE::Chaos::ClothAsset::FSKMClothingSimulation::AppendSimulationData() []
0x00007ff733c2327e GrandpaNight.exe!USkeletalMeshComponent::WritebackClothingSimulationData() []
0x00007ff733bf72c4 GrandpaNight.exe!USkeletalMeshComponent::HandleExistingPa…
```

**Class:** **(a) ALREADY DIAGNOSED.** This is the engine-side face of the cloak divergence that
`Research\w98_grandpa_artifacts_2026-11-08.md` and `_staging\w30_CLOTH_NARROW.md` own: the sheet
left the body because `CA_GN_Cloak` carried **512 self-attachment tethers out of 512** and no
distance constraints, so the dynamic vertices had nothing holding them. `_staging\roadmap\cs03_asset_audit.md:165-166`
already counts them in a night run: *"the AFTER2 night logged **2 `bSimDataIsFinite` ensures** and
**29** 'Failed to write back clothing simulation data … non-finite values' warnings"*.

**Ordering evidence that the fix post-dates the last crash:** last D1 bundle **2026-11-07 21:34**;
the constraint authoring landed **2026-11-08** (`_staging\roadmap\e1_cloth_receipt.md`; AGENTS §4
cloth row). No `bSimDataIsFinite` appears in any `_staging` log after **2026-11-05 21:15**, and the
newest full PIE night on the 5.9 tree (`_staging\roadmap\w10a\w10a_night2_editor.log`, 2026-12-08
05:35 — 277 `[GNLog]` lines, 3 `OnNightSurvived` lines, 20 cloth mentions) has **0**.

**Residual:** no *packaged* run since 2026-11-15, so "the ensure is gone in a shipped build" is
**UNVERIFIED**; the in-suite gate `GrandpaNight.Cloth.SimConstraintsAreAuthored` is green on the
working-tree asset (AGENTS §4). One clause of the old row still holds: this is a **handled**
ensure, the game continues.

**Pointer status:** bundle says `ClothSimulationProxy.cpp:989` (5.8). In the 5.9 tree the check is
at **`:1006`** —

```cpp
:1005   UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.", *OwnerComponent.GetName());
:1006   ensure(bSimDataIsFinite);
```

and both the warning and the ensure sit inside `if (bSimulationDataCheckFinite)` (`:1003`), the CVar
`p.ChaosClothAsset.SimulationDataCheckFinite` (default true). **Moving the pointer is the whole
correction here; the defect is unchanged.**

---

### D2 — Audio components outered to the World are still registered after `CleanupWorld` — 20 bundles — **(c) PRODUCT**

**Verbatim `ErrorMessage`** (truncated only where it repeats; 6–50 components per message):

```
Ensure condition failed: Errors.Len() == 0
[File:D:\build\++UE5\Sync\Engine\Source\Runtime\Engine\Private\World.cpp] [Line: 6275]
Found components to be incorrectly unregistered: Component AudioComponent
/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:AudioComponent_2147481835
(Outer: World /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight) still registered and renderstate
created after world cleanup. It was either re-registered during clean up or registered in the
world without being owned by an actor and never unregistered.
```

**Callstack:** not captured — `<PCallStack>` is empty in these contexts (the ensure is raised at
world teardown, after the stack has unwound). The log line that brackets it is decisive:
`_staging\w92_runB.log:2312` `LogWorld: UWorld::CleanupWorld for L_ParkNight, bSessionEnded=true,
bCleanupResources=true`, then `:2314` the error and `:2331-2333` the handled ensure.

**All 20 are `L_ParkNight`**; 9 distinct component ids (`AudioComponent_2147481835` … `_2147482286`);
6–50 components named per event, 20 events.

**Cause, in current source.** `UGNAudioDirector` is a **`UGameInstanceSubsystem`**
(`Source/GrandpaNight/GNAudioDirector.h:542`), so it outlives any one world, and its pooled
components are created with the **World as outer**:

```cpp
// Source/GrandpaNight/GNAudioDirector.cpp:2213
Voice.Component = NewObject<UAudioComponent>(World);
```

with `bAutoDestroy = false` (`:2216`) and a ring that is only torn down in `Deinitialize()`
(`:478-512`, which runs at GameInstance shutdown, **not** at world cleanup). `DestroyVoice`
(`:2088-2105`) does `Stop()` + `DestroyComponent()`, but nothing calls it on
`FWorldDelegates::OnWorldCleanup` — that symbol appears **0 times** in the file. So at level
travel / night end the pooled components are still registered against a world being destroyed.

**Class:** **(c) PRODUCT candidate, low severity.** It is log noise plus a stale
component/renderstate across world teardown; the runs continue (w92 `runB`/`runE` both went on to
finish). Fix location is exact: hook world cleanup (or outer the components to the subsystem
instead of the world) and `DestroyVoice` on teardown. **No fix has been attempted.**

**Pointer status:** bundle says `World.cpp:6275` (5.8). In the 5.9 tree the ensure is at
**`:6277`** — `ensureMsgf(Errors.Len() == 0, TEXT("Found components to be incorrectly unregistered: \n%s"), Errors.GetData());`.
`:6275` is now the closing brace of the preceding `if (Errors.Len())` block.

---

### D3 — Procedural-wave payload width ≠ declared format — 14 bundles — **(c) PRODUCT**

**Verbatim `ErrorMessage`:**

```
Ensure condition failed: (BufferSize % SampleByteSize) == 0
[File:D:\build\++UE5\Sync\Engine\Source\Runtime\Engine\Private\SoundWaveProcedural.cpp] [Line: 35]
Stack:
0x00007ff75f0cfc5e GrandpaNight.exe!USoundWaveProcedural::QueueAudio() []
0x00007ff75a2c3321 GrandpaNight.exe!UGNAudioDirector::StartClipOnVoice() [E:\GNight\Source\GrandpaNight\GNAudioDirector.cpp:1937]
0x00007ff75a2c1352 GrandpaNight.exe!UGNAudioDirector::PlaySurfaceStep() [E:\GNight\Source\GrandpaNight\GNAudioDirector.cpp:1110]
0x00007ff75a2c18d8 GrandpaNight.exe!UGNAudioDirector::EmitPlayerFootsteps() [E:\GNight\Source\GrandpaNight\GNAudioDirector.cpp:1296]
```

**Class:** **(c) PRODUCT**, cause named and **fix-shaped code present in the current tree; runtime
closure UNVERIFIED**.

The engine sizes the payload from `GetGeneratedPCMDataFormat()` (`SoundWaveProcedural.cpp:31-35`:
`SampleByteSize = (Format == Int16) ? 2 : 4;`), so the ensure fires exactly when the bytes handed
to `QueueAudio` are a different width than the wave declares. A 16-bit `Pcm` is always even and a
float `FloatPcm * 4` is always a multiple of 4 — the only way to fail the modulo is the **pooled
wave of the wrong class**: the one-shot ring is shared between footstep/prop SFX (16-bit,
`USoundWaveProcedural`) and 24-bit music one-shots (`UGNFloatProceduralWave`), and a recycled slot
kept the previous class. Footsteps are the observed caller, which is what the stack says.

Current source guards both directions:

```cpp
// GNAudioDirector.cpp:2130
const bool bClipHasFloat = Clip->FloatPcm.Num() > 0;
// :2163-2170
const bool bWaveIsFloat = Cast<UGNFloatProceduralWave>(Voice.Wave.Get()) != nullptr;
if (bClipHasFloat != bWaveIsFloat) { Voice.Wave = bClipHasFloat ? NewObject<UGNFloatProceduralWave>(this) : NewObject<USoundWaveProcedural>(this); … }
```

and the comment at `:2154-2160` names the exact case this bundle class represents: *"The DOWNGRADE
was open: a slot that had played a 24-bit music cue kept its `UGNFloatProceduralWave`, and the next
16-bit clip on that slot … queued int16 bytes into a wave that still declared Float."*

**Dating the fix:** the packaged dev binary at `_ship\Beta1Dev\…\GrandpaNight.exe` (mtime
2026-11-23 15:16) contains **0** occurrences of `GNFloatProceduralWave` while the control string
`GNAudioDirector` is present (2 hits) — so the rebuild that produced the Nov 15 crashes **did not
contain** the fix. It is a December change. No packaged run exists since 2026-11-15, so this is
**fixed-in-source, unproven at runtime**.

**Pointer status (all three project frames moved):**
`GNAudioDirector.cpp:1937` (StartClipOnVoice, 5.8 build) → the function is **`:2107`** at HEAD and
the two `QueueAudio` calls are **`:2202-2204`** (float) / **`:2208`** (int16).
`:1110` (PlaySurfaceStep) → `PlaySurfaceStep` is **`:1089`** now; `:1110` is the unrelated
`[GNLog] surface step REFUSED surface=%d reason=no-variants` warning.
`:1296` (EmitPlayerFootsteps) → **`:1310`**. Engine line `SoundWaveProcedural.cpp:35` is unchanged in
5.9.

---

### D4 + D5 — the unscoped `ResavePackages` commandlet — 2 bundles, 1 process — **(b) INSTRUMENT**

**D4 verbatim (Ensure):**

```
Ensure condition failed: ClassPerName.Contains(ClassFullName)
[File:D:\build\++UE5\Sync\Engine\Source\Runtime\Interchange\Engine\Private\InterchangeAssetImportData.cpp] [Line: 497]
Stack:
0x00007ff9735e5a10 UnrealEditor-InterchangeEngine.dll!UnknownFunction []
0x00007ff9735f0022 UnrealEditor-InterchangeEngine.dll!UnknownFunction []
0x00007ff9c6ded2ea UnrealEditor-CoreUObject.dll!UnknownFunction []
0x00007ff9c6d993db UnrealEditor-CoreUObject.dll!UnknownFunction []
0x00007ff9c6d9a6c8 UnrealEditor-CoreUObject.dll!UnknownFunction []
```

**D5 verbatim (Crash):** `Unhandled Exception: EXCEPTION_ACCESS_VIOLATION reading address 0x0000000000000010`

```
UnrealEditor-InterchangeCore   0x00007ff973680000 + 18ca9b
UnrealEditor-InterchangeEngine 0x00007ff973580000 + 721aa
UnrealEditor-InterchangeEngine 0x00007ff973580000 + 654c4
UnrealEditor-InterchangeEngine 0x00007ff973580000 + 65439
UnrealEditor-InterchangeEngine 0x00007ff973580000 + 7001a
```

**Same process, 12 s apart**, and the bundle carries the whole 6.2 MB session log
(`w99_resave_all.log`). Its command line is **`:LogInit: Command Line: E:\GNight\NightWithGrandpa.uproject -unattended -nopause -nosplash -log -NoLiveCoding -nullrhi -run=ResavePackages -abslog=E:\GNight\_staging\w99_resave_all.log`**
— **unscoped**, and the log shows it resaving **engine plugin content** (`…/Engine/Plugins/Runtime/nDisplay/Content/Materials/Editor/M_nDisplayGrid.uasset`) when it died.

**Class:** **(b) INSTRUMENT / tooling artifact**, and **already documented**:
`Research\handover_2026-11-26.md:357-369` describes this exact run as *"Attempt 2 (still unscoped) —
gate cleared, but destructive to the engine install. 5,444 loaded, **5,419** `Correctly saved`: 5,414
engine-install packages … then `Critical error` at `:37147`"*. The two crash bundles **are** that
`Critical error`: `_staging\w99_resave_all_attempt2_engine-content.log:36546` is the identical
Interchange ensure and `:37147` is `LogWindows: Error: === Critical error: ===`. Attempt 3
(`-PACKAGEFOLDER=E:\GNight\Content`) completed green — 673/673 saved, 0 engine packages, 0 critical
errors (`:370-378`). **Nothing to fix in the product**; the lesson is already written: never run
`ResavePackages` unscoped.

**Pointer status:** `InterchangeAssetImportData.cpp:497` is **still `:497`** in 5.9, unchanged:

```cpp
:496   //This cannot fail to make sure we have a healthy serialization
:497   if (!ensure(ClassPerName.Contains(ClassFullName)))
```

---

### D6 — Cook OOM at 707/861 packages — 1 bundle — **(d) EXTERNAL, already diagnosed**

**Verbatim `ErrorMessage`:**

```
Fatal error: [File:D:\build\++UE5\Sync\Engine\Source\Runtime\Core\Private\GenericPlatform\GenericPlatformMemory.cpp] [Line: 300]
Ran out of memory allocating 3154123 (3.0 MiB) bytes with alignment 1.
Last error msg: Файл подкачки слишком мал для завершения операции..
```

**Bundle carries the cook log** (`Cook-2026.12.07-18.09.56.txt`, opened 18:09:59, died ~18:41) and
`ActivePackage.txt` = **`/Game/GN_Character/GN_Cloth`**. Log tail: 17 `ShaderCompileWorker`
processes, `PeakUsedPhysical 10.72 GiB`, `PeakUsedVirtual 12.59 GiB`, then the OOM.

**Class:** **(d) EXTERNAL** (system commit charge / page file), **already diagnosed**:
`_staging\roadmap\w8b_release_receipt.md:176-186` records the same allocation size
(`Attempt 1 died of commit exhaustion … Ran out of memory allocating 3154123 (3.0 MiB) bytes`,
`VirtualMemoryAvailable=165MiB`, `ExitCode=25`), with the cause *"16 `ShaderCompileWorker` processes
on a machine whose commit charge was near its ~62.5 GB limit (llama-server alone held ~12 GB
private)"* and the fix (`NumUnusedShaderCompilingThreadsDuringGame=10`, shader cache warm).
`_staging\roadmap\w16_release_receipt.md:36-37` confirms the operative precondition: *"llama-server:
NOT running — the w8b cook-OOM trap … is [avoided]"*, and the following cook passed.

**Nothing to fix in the product.** Note only: `GN_Cloth` is where the allocator happened to fail,
not the cause.

---

### D7 — `0xC06D007E` in the Beta0 Shipping package — 1 bundle — **(a) diagnosed and fixed**

**Verbatim:** `Unhandled Exception: 0xc06d007e` — `CrashType=Crash`, `IsEnsure=false`,
`IsAssert=false`, `SecondsSinceStart=0`, `EngineVersion 5.8.4-58902052`,
`BaseDir E:/GNight/_ship/Beta0/Windows/NightWithGrandpa/Binaries/Win64/`,
`-windowed -ResX=1280 -ResY=720 -nosplash -log -abslog=E:\GNight\_staging\w45_beta0_packaged.log`.

**Callstack head (GameThread):**

```
ntdll 0x00007ffbfdb00000 + 161dd4
KERNELBASE 0x00007ffbfaf70000 + 1be9f
GrandpaNight-Win64-Shipping 0x00007ff6a6790000 + 152276f
GrandpaNight-Win64-Shipping 0x00007ff6a6790000 + 7d7cabe
VCRUNTIME140 0x00007ffbea9f0000 + 1a9c0
```

**Class:** **(a) ALREADY DIAGNOSED, and the cause is already fixed.**
`Research\beta0_receipt_2026-10-23.md:198-260`: `0xC06D007E` is
`VcppException(ERROR_SEVERITY_ERROR, ERROR_MOD_NOT_FOUND)` from `__delayLoadHelper2`; the dump's
`DelayLoadInfo` (`cb=72`) names **`OptiXDenoiseBase.dll`**, which the `OptiXDenoise` plugin's
`Build.cs` puts in `PublicDelayLoadDLLs` but never in `RuntimeDependencies`, so no cook stages it.
The project does not use the plugin (0 references in `Source/`, `Config/`).

**Current state:** `NightWithGrandpa.uproject:46-47` now reads `"Name": "OptiXDenoise", "Enabled":
false`, and `Config`/`Source` contain 0 references. **Fixed; the artifact is historical.**

**Note:** the bundle was preserved at `_staging\w45_crash_optix\` (moved out of
`%LOCALAPPDATA%`), which is why it is the only bundle outside a `Saved\Crashes` tree. It is a
**single** bundle, not a duplicate — its GUID appears once in the whole tree.

---

## 4. Duplicates and exclusions

- **D4/D5** are two events of one process (`…8F92…_0000`, `_0001`) — group, do not double-count.
- **D2/D3** appear in the same 20 processes (e.g. `08E36827…_0000` D3 then `_0001` D2) but are
  distinct defects: D3's stack is `QueueAudio ← StartClipOnVoice` during play; D2's is world
  teardown, and it names the components D3's path created. Fixing D2 does not fix D3 and vice
  versa.
- **No bundle duplicates another bundle.** 84 unique `CrashGUID`s.
- **Excluded from this triage (already diagnosed elsewhere):** the two `.nv-gpudmp` GPU crashes
  (`Research\gpu_crash_decode_2026-10-01.md`, `_staging\aftermath\*.json`) — not on disk as
  bundles.

---

## 5. Source-line re-reads (pointer drift table)

Every line the bundles cite, re-read 2026-12-08 against the current tree. All bundles are 5.8.4;
the project is 5.9.

| bundle cites | current tree | quote / note |
|---|---|---|
| `ClothSimulationProxy.cpp:989` | **`:1006`** | `ensure(bSimDataIsFinite);` (warning `:1005`, both inside `if (bSimulationDataCheckFinite)` `:1003`) |
| `World.cpp:6275` | **`:6277`** | `ensureMsgf(Errors.Len() == 0, TEXT("Found components to be incorrectly unregistered: \n%s"), Errors.GetData());` |
| `SoundWaveProcedural.cpp:35` | **`:35`** | `if (BufferSize == 0 \|\| !ensure((BufferSize % SampleByteSize) == 0))` — unchanged |
| `InterchangeAssetImportData.cpp:497` | **`:497`** | `if (!ensure(ClassPerName.Contains(ClassFullName)))` — unchanged |
| `GNAudioDirector.cpp:1937` (StartClipOnVoice) | **`:2107`** definition; QueueAudio at **`:2202-2204` / `:2208`** | function moved +170; the queue call moved +265 |
| `GNAudioDirector.cpp:1110` (PlaySurfaceStep) | **`:1089`** definition; `:1110` is now `[GNLog] surface step REFUSED surface=%d reason=no-variants` | the cited line is now a *different* statement in the same function |
| `GNAudioDirector.cpp:1296` (EmitPlayerFootsteps) | **`:1310`** | moved +14 |

⚠ **Do not "correct" these in the bundles' favour.** The bundles are receipts of a 5.8 build; the
5.9 numbers are the current truth. Any future citation must say which engine version it is
pointing at.

---

## 6. What this closes, and what it does not

**G-10's stated deliverable** — "triage the 17 Ensure + 12 Crash + 5 Assert bundles by
`ErrorMessage`" — **cannot be executed as written**, because those 36 bundles no longer exist.
What replaces it:

1. ✅ **84 surviving bundles are classified** — 7 defects, all named, 2 of them already diagnosed
   elsewhere (D1 cloth, D7 delay-load) and 1 already diagnosed as environment (D6 cook OOM).
2. ✅ **The one genuinely undiagnosed pattern that is still live in source is D2** (audio
   components outered to the World) — a named product defect with a named fix location and no fix.
3. ✅ **D3 is fixed in source, unproven at runtime**; the proof needs one packaged Development run
   after the Dec build.
4. ⛔ **The 36 inherited bundles are unrecoverable** — say so in the register rather than quoting a
   count that measures nothing. Recommended register text: *"36 bundles counted 2026-09-30 in
   `Saved\Crashes`; that folder now holds 3. Re-measured 2026-12-08: 84 bundles / 58 processes /
   7 defects / 0 Assert / 0 GPUCrash, all 5.8-era."*
5. **No Assert bundles exist on disk.** The inherited "5 Assert" has no surviving representative;
   the `IsAssert=false` field is uniform across all 84.

**Top 3 product candidates by name (for the build lanes):**

| rank | defect | evidence | fix site |
|---|---|---|---|
| 1 | **D2 — `UGNAudioDirector` pooled `UAudioComponent`s outered to the World survive `UWorld::CleanupWorld`** | 20 bundles, all `L_ParkNight`; `_staging\w92_runB.log:2312-2333` | `GNAudioDirector.cpp:2213` + a world-cleanup hook calling `DestroyVoice` (`:2088`) |
| 2 | **D3 — pooled procedural wave of the wrong width class (`QueueAudio` modulo ensure)** | 14 bundles; stack `QueueAudio ← StartClipOnVoice ← PlaySurfaceStep` | `GNAudioDirector.cpp:2130`/`:2163-2170` already carry the fix — needs a packaged run to close |
| 3 | **D1 — Chaos Cloth non-finite write-back** | 46 bundles, last 2026-11-07; fixed 2026-11-08 | `CA_GN_Cloak` constraints (done) — needs a packaged run to close |

---

## 7. Appendix — every bundle (84)

Generated from the files; `class` is the defect id from §2.

| class | mtime (local) | CrashGUID | exe | location |
|---|---|---|---|---|
| D1 cloth | 2026-10-25 16:09 | `UECC-Windows-FD646D0142E0A04FF46C5E864893D656_0000` | GrandpaNight | _ship/Beta0Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 00:49 | `UECC-Windows-36799D35491E0C3472B9A8956586829C_0000` | GrandpaNight | _ship/Beta0Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 18:06 | `UECC-Windows-8F128D4A421F01FC97F24D8F65256584_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 18:32 | `UECC-Windows-BF7FA464414EAA2312571E95FBD8B9AB_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 19:18 | `UECC-Windows-303413154C55906E479C6693F6E9EBCE_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 20:23 | `UECC-Windows-907E430042FABE6F9B2E1B9CE4ADFA07_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-26 21:26 | `UECC-Windows-E93A95FF41ADA37687C8FE85D7AA485A_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-30 16:54 | `UECC-Windows-FFEB7AF04F65CBB274D5C98268C6125D_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-30 17:05 | `UECC-Windows-2DBF470745C799E3D82645B936E55446_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-30 17:16 | `UECC-Windows-0A514B194D880DFC6D114DB9B14B5C7B_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-31 04:06 | `UECC-Windows-5038390C4D2E73FCA953F9B4ED66749F_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-31 04:09 | `UECC-Windows-704293154D0B0E6A7762B99D45DDED80_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-31 04:25 | `UECC-Windows-A0D7BE5945E21342AC0A5C9E959B2B78_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-31 05:05 | `UECC-Windows-AC0C8B694585A5033F6E168C90BC72F8_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-10-31 13:43 | `UECC-Windows-0C0D3168431FAD977BD0028376D0D854_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 00:47 | `UECC-Windows-0FB5F27247B22065DF9A6BB90EA4EC01_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 00:59 | `UECC-Windows-7155BEFB4FFA10F41F711C909834F69C_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 02:18 | `UECC-Windows-1FCC79C14FB1F2E8D2969A807D768F83_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 18:51 | `UECC-Windows-5FE710A0421E0C74CF4FB083DC8BC8BA_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 18:55 | `UECC-Windows-182C10704A472494E404D788CBA80F13_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-02 19:01 | `UECC-Windows-7E966BD94822407EC7AD03BC63F9FDBE_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-03 19:38 | `UECC-Windows-EC34F3694DC76E746DA5EE920BB1E65F_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-03 19:48 | `UECC-Windows-2CC4BE304A8AAC25048AB2BA77C1DE66_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-04 17:56 | `UECC-Windows-485C2E514D486C9A8191C2834D0AF721_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-04 18:11 | `UECC-Windows-4C9F70D04DEF25EC9B6CABA5DC6C1CB6_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-04 18:16 | `UECC-Windows-2882ABF0465112E94E59A9BBACC9D4BA_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-04 21:27 | `UECC-Windows-8FC34D50487DE15E20F67B95CFFCAED3_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-04 22:44 | `UECC-Windows-9B5190B944106B1058725580B70EBA20_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:14 | `UECC-Windows-4FA907114EFC55E0291393B8CED158FE_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:24 | `UECC-Windows-A787DA07423EE1F6E21E93926928E84B_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:36 | `UECC-Windows-BFA277C24606AE0D370CCEAD70923E09_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:38 | `UECC-Windows-887D23094EB71EB4D45ABFB990913F17_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:41 | `UECC-Windows-3D8B549D4EAB390F4222A7BF5AD98D3E_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 16:49 | `UECC-Windows-74D38A08464CEBA2C7E938864EA0718A_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 20:22 | `UECC-Windows-13B0B2974BCF9966C41CCE84487C4C7E_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 20:38 | `UECC-Windows-38F8E6B5427A2B414343FA8E5B6C033A_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-05 21:14 | `UECC-Windows-01D296074BA352376D8BECBC6084CCAE_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-06 23:49 | `UECC-Windows-4D8801284481467251AFE1A28EF8BEF3_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 07:25 | `UECC-Windows-72A4F0174C24CBE62E28899B1BCCABF5_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 09:25 | `UECC-Windows-8FC1501249AF9F8166ECAEBF4C59FAD3_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 11:34 | `UECC-Windows-38B948974783723732A8718A52267CA7_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 11:44 | `UECC-Windows-BB5D63DD4C9241668765F4AC6101C969_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 17:42 | `UECC-Windows-BAE916E9430C8B0FF1E5C19CAC445EC2_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 18:54 | `UECC-Windows-3E73FE164EE758E8E8ECBCA8451E6A26_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 21:29 | `UECC-Windows-6E7DC29C409A87644268A9BF4FEE5625_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D1 cloth | 2026-11-07 21:34 | `UECC-Windows-81ECDFE84FF7122E33275F8A8F3174BA_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-10-31 04:31 | `UECC-Windows-A0D7BE5945E21342AC0A5C9E959B2B78_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-10-31 05:11 | `UECC-Windows-AC0C8B694585A5033F6E168C90BC72F8_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-10-31 13:48 | `UECC-Windows-0C0D3168431FAD977BD0028376D0D854_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-02 00:49 | `UECC-Windows-0FB5F27247B22065DF9A6BB90EA4EC01_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-02 01:00 | `UECC-Windows-7155BEFB4FFA10F41F711C909834F69C_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-02 02:09 | `UECC-Windows-1FCC79C14FB1F2E8D2969A807D768F83_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-04 17:55 | `UECC-Windows-485C2E514D486C9A8191C2834D0AF721_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-04 18:06 | `UECC-Windows-4C9F70D04DEF25EC9B6CABA5DC6C1CB6_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-04 22:45 | `UECC-Windows-9B5190B944106B1058725580B70EBA20_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-05 16:29 | `UECC-Windows-A787DA07423EE1F6E21E93926928E84B_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-05 16:54 | `UECC-Windows-74D38A08464CEBA2C7E938864EA0718A_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-05 23:03 | `UECC-Windows-0D93AC7C4F9E9CD2C94FE0A32ED9CCBF_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-06 18:22 | `UECC-Windows-08E368274B345F2798CFF89D5B14181E_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-07 17:31 | `UECC-Windows-EB2DE1CA49ECEEE5ACF358AEA02E4100_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-07 17:45 | `UECC-Windows-BAE916E9430C8B0FF1E5C19CAC445EC2_0002` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-07 21:55 | `UECC-Windows-7858699A4EDFCADE00C35594654243AD_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-08 00:50 | `UECC-Windows-905E543241310FFA2D724AA92A454FF7_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-08 03:54 | `UECC-Windows-63E8227943DBC28C706ECF8229966744_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-08 06:07 | `UECC-Windows-26650E0B4E58014BEF2B22AA784FD4B1_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D2 world | 2026-11-15 09:23 | `UECC-Windows-3FDB8A1D44D003027299ED9DBECB7946_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-02 00:47 | `UECC-Windows-0FB5F27247B22065DF9A6BB90EA4EC01_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-02 00:59 | `UECC-Windows-7155BEFB4FFA10F41F711C909834F69C_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-02 19:04 | `UECC-Windows-7E966BD94822407EC7AD03BC63F9FDBE_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-04 17:54 | `UECC-Windows-485C2E514D486C9A8191C2834D0AF721_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-04 18:08 | `UECC-Windows-4C9F70D04DEF25EC9B6CABA5DC6C1CB6_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-04 18:15 | `UECC-Windows-2882ABF0465112E94E59A9BBACC9D4BA_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-04 22:45 | `UECC-Windows-9B5190B944106B1058725580B70EBA20_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-06 18:21 | `UECC-Windows-08E368274B345F2798CFF89D5B14181E_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-07 17:31 | `UECC-Windows-EB2DE1CA49ECEEE5ACF358AEA02E4100_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-07 17:39 | `UECC-Windows-BAE916E9430C8B0FF1E5C19CAC445EC2_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-07 19:18 | `UECC-Windows-8D66FE914640D9F793B2EFBE6A197E35_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-08 03:54 | `UECC-Windows-63E8227943DBC28C706ECF8229966744_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-08 06:07 | `UECC-Windows-26650E0B4E58014BEF2B22AA784FD4B1_0001` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D3 soundwave | 2026-11-15 09:22 | `UECC-Windows-3FDB8A1D44D003027299ED9DBECB7946_0000` | GrandpaNight | _ship/Beta1Dev/Windows/NightWithGrandpa |
| D4 interchange-ensure | 2026-12-06 19:49 | `UECC-Windows-8F9272674A774E6DE21D098074E1205A_0000` | UnrealEditor-Cmd | Saved/Crashes |
| D5 interchange-AV | 2026-12-06 19:49 | `UECC-Windows-8F9272674A774E6DE21D098074E1205A_0001` | UnrealEditor-Cmd | Saved/Crashes |
| D6 cook OOM | 2026-12-07 18:41 | `UECC-Windows-E32F9B13453509B64577D2B279A5484A_0000` | UnrealEditor-Cmd | Saved/Crashes |
| D7 beta0 delayload | 2026-10-23 18:18 | `UECC-Windows-D8C00A4D4D7E5B7FC21BAC87F1AF166D_0000` | GrandpaNight-Win64-Shipping | _staging/w45_crash_optix |

**Totals:** 46 + 20 + 14 + 1 + 1 + 1 + 1 = **84**.
