# w25 — durable byte-level language guards in the narrative and subtitle-widget tests

**Lane:** W25-L4 · **Date:** 2026-12-17 · **Branch:** `main` · **HEAD at start:** `d7c8b3b`
**Status:** working-tree edits only. **No build, no editor, no PIE, no commit** (lane rule; the
merged w25 gate compiles). Files touched: exactly the three owned paths.

**Source of the change:** `_staging/roadmap/w24/w24_voice_persist_receipt.md` §6 residuals 1–2;
reference implementation `Source/GrandpaNight/Tests/GNSubtitleTests.cpp:267-314`
(`FScopedSavedLanguage` byte-level save/restore, plus `HAL/FileManager.h` at
`GNSubtitleTests.cpp:109`).

---

## 1. `Source/GrandpaNight/Tests/GNNarrativeTests.cpp` (residual 1)

### Include change

- Added `:55`:
  `#include "HAL/FileManager.h" // IFileManager::Delete (byte-level ini guard)`
  (placed between `GNVoiceSubsystem.h` and `InputAction.h`, matching the engine-include block).
- Already present and reused unchanged: `Misc/ConfigCacheIni.h` (`:59`), `Misc/FileHelper.h`
  (`:60`), `Misc/Paths.h` (`:61`).

### Struct replacement

- Old GConfig guard was at `:257-281`; replaced by the byte-level guard at **`:258-306`**
  (comment `:258-274`, `struct FScopedSavedLanguage` `:275-306`).
- Stale comment "Copied from GNSubtitleTests.cpp:269-295" is gone; the new comment names the
  source (`GNSubtitleTests.cpp FScopedSavedLanguage`) and the w24 residual-1 reason (a GConfig
  restore without a product write is a silent no-op because `FConfigCacheIni::Find` creates a
  `NoSave` branch, `ConfigCacheIni.cpp:4452`, refused by `SaveBranch` `:1343-1346`; the product's
  `GConfig->SetFile` only makes today's flow happen to work, and the guard must not depend on it).
- New implementation is the reference block verbatim in behaviour:
  - ctor: `bHadFile = FFileHelper::LoadFileToString(SavedContents, *IniPath)` (raw bytes, not the
    cached value);
  - dtor: `FFileHelper::SaveStringToFile(SavedContents, *IniPath)` when the file existed, else
    `IFileManager::Get().Delete(*IniPath, false, true, true)` — absent-file case restored by
    deletion — then `GConfig->UnloadFile(IniPath)` and
    `GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath))`.
  - members renamed `Saved`/`bHadValue` → `SavedContents`/`bHadFile`; no other reference to the old
    field names exists in the file (grep-confirmed).
- Call site unchanged: `FScopedSavedLanguage RestoreIni;` at `:719` (was `:694`; shifted by the
  larger comment/struct), before `Voice->SetLanguage(EGNAudioLanguage::Russian)`.
- Test logic otherwise identical; only the guard type's body changed.

## 2. `Source/GrandpaNight/Tests/GNSubtitleWidgetTests.cpp` (residual 2)

### Include changes

- Added `:56-59`:
  ```cpp
  // The byte-level ini guard below: IFileManager::Delete and FFileHelper I/O.
  #include "HAL/FileManager.h" // IFileManager::Delete (byte-level ini guard)
  #include "Misc/FileHelper.h" // FFileHelper::LoadFileToString / SaveStringToFile
  #include "Misc/Paths.h"      // FPaths::ProjectSavedDir
  ```
- `Misc/ConfigCacheIni.h` was already included (`:55`); still needed for `GConfig->UnloadFile` and
  `FConfigCacheIni::NormalizeConfigIniPath`.

### Inline guard → scoped struct

- The old inline GConfig save/restore (`:209-236`) is replaced by:
  - `struct FScopedSavedLanguage` added to the existing `GNSubtitleWidgetTestPrivate` namespace at
    **`:97-146`** (comment `:97-114`, struct `:115-146`) — same byte-level implementation as §1,
    comment naming `GNSubtitleTests.cpp FScopedSavedLanguage` and w24 residual 2.
  - `FScopedSavedLanguage RestoreIni;` at **`:270`** in
    `FGNSubtitleWidgetSeamTest::RunTest`, replacing the old `IniPath`/`Saved`/`bHadValue` locals and
    the trailing `SetString`/`RemoveKey`/`Flush` block. The destructor runs on the function's
    `return true;` (`:283`); there are no early returns after the guard is constructed (the two
    `return false;` exits at `:256`/`:261` precede it, same as before).
  - Assertions and the "widget's own poll is unreachable here" comment (`:272-282`) unchanged.

### ODR / name uniqueness

- Both structs live in the files' existing distinct named namespaces
  (`GNNarrativeTestPrivate::FScopedSavedLanguage`, `GNSubtitleWidgetTestPrivate::FScopedSavedLanguage`),
  separate from `GNVoiceTestPrivate::FScopedSavedLanguage` in `GNSubtitleTests.cpp`. Member
  functions are defined inline in-class, so there is no cross-TU definition to coincide at link
  time. No new free functions or globals were added.

## 3. Verification performed here

- `git diff --stat -- Source/GrandpaNight/Tests/GNNarrativeTests.cpp Source/GrandpaNight/Tests/GNSubtitleWidgetTests.cpp`:
  2 files changed, 96 insertions(+), 25 deletions(-).
- `git status --short` on the two files: both ` M`, no other source/docs files touched by this lane.
- Full diff read: only the include lines, the two guard definitions, and the `GNSubtitleWidgetTests`
  guard call-site changed; test bodies/assertions unchanged.
- `grep` over `Source/GrandpaNight/Tests/` confirms no leftover `bHadValue`/`Saved` guard locals and
  that `HAL/FileManager.h` is present in both edited files.
- The new code is a verbatim behavioural copy of `GNSubtitleTests.cpp:267-314` (already in the tree
  from w24), so engine-API resolution for `FFileHelper`, `IFileManager`, `GConfig->UnloadFile`,
  `FConfigCacheIni::NormalizeConfigIniPath` matches a block already used by three tests.

## 4. Risks / not done

- **Uncompiled by design.** No UBT build and no suite run were performed (lane rule). The merged
  w25 gate must compile and re-run the suite; expected test count delta for this lane is **0**
  (no tests added or removed — two existing tests' guards changed form:
  `NightWithGrandpa.Narrative.NoteActor.ReadsThroughTheCharacterHook` and
  `GrandpaNight.SubtitleWidget.PollsTheSubsystemLanguageItWasGiven`).
- `FFileHelper::LoadFileToString` returns false for a zero-byte existing file; the reference guard
  treats that as "absent" and deletes it on exit. Same semantics as `GNSubtitleTests.cpp`; not a
  new deviation.
- `GNSubtitleWidgetTests.cpp` now includes `Misc/Paths.h` explicitly even though `FPaths` resolved
  transitively before; harmless and makes the dependency direct.
