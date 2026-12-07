# W99 — UE 5.9 format-string sweep, `Source/GrandpaNight` (read-only)

Date: 2026-12-06. Lane: W99-Source-Format. Scope: `Source/GrandpaNight/**/*.{cpp,h,inl}`,
excluding the four files already owned by other lanes: `GNFearToolsTests.cpp`,
`GNModuleBoundaryTests.cpp`, `GNLoadingScreenTests.cpp`, `GNNThreatCollisionTests.cpp`.
No source file was edited. This is the only file created.

## Result

**Zero change-requiring findings outside the four excluded files.**

| Confidence | Count |
|---|---|
| HIGH | 0 |
| MEDIUM | 0 |
| LOW | 0 |

This is a measured zero, not an unchecked one — the evidence is below.

## Ground truth: the UE 5.9 build already checked this tree

`_staging/b59_editor.log` is a `GrandpaNightEditor Win64 Development` build against
`E:\fortnite\UE_5.9`, dated **2026-11-30 20:30**. Every in-scope source file except the four
excluded Tests is older than that log (newest: `GrandpaNightGameMode.cpp`, 2026-11-23 15:38),
so the log is a receipt for the current content.

- The log shows all ten module unity blobs compiling:
  `_staging/b59_editor.log:289-334` — `Module.GrandpaNight.1.cpp` … `Module.GrandpaNight.10.cpp`.
- UBT enables the checker per module:
  `E:\fortnite\UE_5.9\Engine\Source\Programs\UnrealBuildTool\Configuration\UEBuildModuleCPP.cs:2831`
  adds `UE_VALIDATE_FORMAT_STRINGS=(Rules.bValidateFormatStrings ? "1" : "0")`.
- The build reports exactly four `Source\GrandpaNight` errors, all the same class:
  `b59_editor.log:297, :316, :335, :353` — `error C7595` from
  `TCheckedFormatStringPrivate<..., unsigned __int64, ...>` /
  `FormatStringSanErrors.inl(42)` `DNeedsSmallerIntegerArg: '%d' expects 32-bit integral arg`.

The failing pattern is `UE_ARRAY_COUNT(...)` (a `size_t`) passed straight to `%d`. The working
tree now shows the fix at all four sites (`static_cast<int32>(UE_ARRAY_COUNT(...))`), applied by
their own lanes: `GNFearToolsTests.cpp:1663`, `GNLoadingScreenTests.cpp:1643`,
`GNModuleBoundaryTests.cpp:467`, `GNNThreatCollisionTests.cpp:1749`. Those files are out of
scope here and were not re-verified by building.

Because the checker is a `consteval` on every literal format, and it ran over all ten unity
blobs, every literal format call in the compiled configuration is already known-clean. The
sweep's real job was therefore to find code that configuration did **not** compile.

## Coverage measured by this sweep

Counted over the in-scope tree (excluding the four files):

- **1,470** printf-family call sites, counted with comments and string contents masked:
  `FString::Printf` (1,101), `UE_LOG` (367), `checkf` (2). `UE_CLOG`, `checkfSlow`,
  `ensureMsgf`, `ensureAlwaysMsgf`, `ensureAlways`: **0** each.
  `KismetExecutionMessage`: **0** occurrences in the whole tree.
- **1,409** call sites carry a literal format with at least one `%`; **3,891** specifiers parsed.
- **0** non-literal format arguments. All 487 raw “not a literal” parser hits were adjacent
  `TEXT("…") TEXT("…")` concatenations, which the compiler sees as one literal and the checker
  still validates. There is no variable-format call and no project macro wrapping
  `Printf`/`UE_LOG`.
- **0** actual format calls in headers (the `checkf`/`ensureMsgf` hits in `GNGameUserSettings.h`,
  `GNNitCalibration.h`, `GNTestAccessors.h` are all prose inside comments).
- **0** `%hs` / `%ls` / `%S` format specifiers in real calls (the two `%ls` hits in
  `GNClothCollectionAuthor.cpp:3898` and `GNClothCollectionAuthor.h:31` are quoted engine text
  in comments).
- **2** real `checkf` calls, both clean: `GNAudioDirectorTests.cpp:573`
  (`%d` + `static_cast<int32>(Surface)`) and `:655` (`%s` + `ClipId`, a `const TCHAR*` — it is
  passed to `FCString::Strcmp` at `:648`, which requires `const TCHAR*`).
- No `verifyf` calls, no `AddExpectedError` with `%` (and `AddExpectedError` is a wildcard
  pattern, not a printf format, so it is not checker-relevant).

## Code the Editor build did not compile — all six sites verified by hand

A preprocessor scan evaluated every enclosing `#if` against `GrandpaNightEditor Win64
Development` (`WITH_EDITOR=1`, `WITH_EDITORONLY_DATA=1`, `WITH_DEV_AUTOMATION_TESTS=1`,
`UE_BUILD_SHIPPING=0`, `DO_CHECK=1`). Exactly six format calls sit in branches false in that
configuration. Every one was read and type-checked:

| Site | Format | Arguments | Verdict |
|---|---|---|---|
| `GNClothCollectionAuthor.cpp:7084` | `%s -> %s LOD %d section %d cloth LOD %d` | `*ClothAssetPath`, `*SkeletalMeshPath`, `MeshLodIndex`, `SectionIndex`, `ClothLodIndex` (`int32` params) | clean |
| `GNClothCollectionAuthor.cpp:7105` | `%s <- %s` | `*SkeletalMeshPath`, `*SkeletonPath` | clean |
| `GNClothCollectionAuthor.cpp:7136` | `%s LOD %d section %d (save=%d)` | `*SkeletalMeshPath`, `MeshLodIndex`, `SectionIndex`, `bSave ? 1 : 0` | clean |
| `GNCutsceneEndpoint.cpp:795` | `cutscene='%s' event_keys=%d … table_reason='%s'` | `*CutsceneName.ToString()`, `EventKeys`, `*TableRefusal`; `EventKeys` is `const int32` (`:705`) | clean |
| `GNPhysicalMaterialAuthor.cpp:782` | `AllowOrdinalCorrection=%d` | `bAllowOrdinalCorrection ? 1 : 0` | clean |
| `GNPhysicalMaterialAuthor.cpp:799` | `mesh=%s surface=%s slots=%d physmat=%s` | `*MeshPath`, `*UEnum::GetValueAsString(Surface)`, `SlotIndices.Num()`, `*PhysicalMaterialPath` | clean |

These are all in `#if !WITH_EDITOR` / `#else` shipping stubs, i.e. they will be compiled by a
UE 5.9 Shipping build. They are clean now, before that build runs.

## Near-misses examined and rejected

The static scan deliberately over-matched (a single `int64 i` anywhere poisoned every argument
named `i`). Representative cleared items, each resolved against its declaration or its call site:

| Site | Why it looked wrong | Why it is clean |
|---|---|---|
| `GNAudio24.cpp:211,237` | `%d` with `Bytes.Num()` / `Bytes.Num() - ChunkDataOffset`; `%u` with `ChunkSizeRaw` | `.Num()` is `int32`; `ChunkDataOffset` is `int32`; `ChunkSizeRaw` is `const uint32` (`:232`) |
| `GNAudio24.cpp:364` | two `%lld` | `TotalSamples` and `GNMaxQueuedFloats` are `constexpr int64` (`:47`, `:360`) |
| `GNClothCollectionAuthor.cpp:1186` | `%d` with `Pair.Value` | loop binds `const TPair<FString, int32>& Pair` (`:1183`) |
| `GNClothCollectionAuthor.cpp:5019, 5442, 5537, 5545, 5553, 5564, 5596, 5600` | `%lld` specifiers | arguments are the 64-bit counters declared at `:4688-4689`, `:4804-4805`, `:5479`; `%d` arguments are 32-bit counts |
| `GNNitCalibrationWidget.inl:176` | `%s` with `Name` | parameter is `const TCHAR* Name` (`:166`) |
| `GNGameUserSettings.cpp:640,650,704,711` | `%s` with `Name` | `static bool SetGNCVarInt(const TCHAR* Name, …)` (`:636`) |
| `GNNitMathTests.cpp:1173,1176,1246` | `%d` with `Out` / `Out.PeakNits` | `const int32 Out` (`:1171`); `FClampedCalibration::PeakNits` is `int32` (`GNNitCalibration.h:233`); the `%g` arguments are floats |
| `GNMenuWidget.cpp:1316` | `%d FPS` with `Value` | `const int32 Value = Row.OptionValues[OptionIndex]` (`:1295`) |
| `GNMenuSystem.cpp:2473,2530` | `%d` with `Value`, `%s` with `What` | `const int32 Value` (`:2340`); `What` is the `const TCHAR*` parameter of `CommitRow` (`:2335`) |
| `GNThreat.cpp:552,1204` | `%s` with `MoveStatusText`, `DesiredMeshPath` | `const TCHAR*` locals; b59 additionally compiled them under the checker |
| `GrandpaNightGameMode.cpp:1506,2550` | parser reported count mismatch | commas inside comments split the argument list; real argument counts match |

All remaining `%s`-vs-object suspicions (`Row->Name`, `Reason`, `AssetName`, `What`, `ClipId`,
`Key`, …) resolve to `const TCHAR*` / `FString::operator*` (`const TCHAR*` by value) or to a
ternary whose branches are both `TCHAR*`. `GNClothAssetTests.cpp:367` documents the one genuinely
sharp edge: `*kMaterialPath` on a `const TCHAR*` decays to `wchar_t` and would be
`SNeedsPtrButGotChar`, so that site correctly passes `kMaterialPath` with no `*`.

## Template bodies

A brace scan found five “template containing Printf” hits; four are the word `template` inside
comments. The one real template body is `GNClothAssetTests.cpp:131` (`LoadChecked`), whose
format is `%s: %s did not load from %s` with two `const TCHAR*` parameters and
`*T::StaticClass()->GetName()` (`FString::operator*`, by value). It is instantiated throughout
that file and compiled in b59. Clean.

## What this sweep could not cover

1. **Shipping / Test / Debug / Server configurations were not compiled under UE 5.9.** The only
   format calls in `#if !WITH_EDITOR` / `#if !WITH_EDITORONLY_DATA` branches are the six in the
   table above, all manually verified. There are no `UE_BUILD_SHIPPING`, `UE_BUILD_TEST`,
   `UE_BUILD_DEBUG`, `PLATFORM_*`, `UE_SERVER` or `#if 0` regions containing format calls in this
   tree.
2. **`checkf` / `ensureMsgf` compile to `CA_ASSUME` outside `DO_CHECK`**, so they are not
   format-checked in Shipping. Every such site in scope is checked in Development, and none sits
   in a shipping-only branch.
3. **Plugins and other modules are out of scope.** `b59_editor.log` shows outstanding 5.9 errors
   in `Plugins/StreamlineCore`, `Plugins/DLSS` (other lanes' files), not in `Source/GrandpaNight`.
4. **The four excluded Tests files** are other lanes' responsibility. Their fixes are visible in
   the working tree but were not compiled here.
5. **`FString::Format` (brace templates)** is a different formatter and is not printf-checked;
   grep found no uses in scope.
6. Static analysis is heuristic. The zero above rests on the b59 checker receipt for compiled
   code plus manual reads for the six uncovered branches — not on the absence of parser output.
