# w24 — voice language persistence actually writes `Saved/GNVoice.ini`

**Lane:** w24 voice-persistence · **Date:** 2026-12-10 · **HEAD at start:** `2340989` (branch `main`)
**Status:** code + test landed in the working tree. **No UBT build, no editor** (lane rule; the
merged lane compiles). No commit, no push.

---

## 1. The defect (as briefed, verified against source)

`UGNVoiceSubsystem::SetLanguage` (`Source/GrandpaNight/GNVoiceSubsystem.cpp:310-346` before this
change) persisted with `GConfig->SetString` + `GConfig->Flush`, and `Saved/GNVoice.ini` was never
created. `Initialize`'s read (`GNVoiceSubsystem.cpp:283-294`, `GConfig->GetString` at `:290`)
therefore always missed, so a first-run language choice could not survive a restart.

Root cause, re-verified line-by-line in the installed engine tree
(`E:\fortnite\UE_5.9`), not inherited:

| Step | Engine location | What it means here |
|---|---|---|
| `FConfigCacheIni::SetString` → `Find(Filename)`; returns silently when `Find` is null | `Engine/Source/Runtime/Core/Private/Misc/ConfigCacheIni.cpp:5060-5067` | no cache entry ⇒ **no write and no error** |
| `Find` only creates a branch when the file already exists on disk | `ConfigCacheIni.cpp:4423-4475`; existence gate `:4445`, `Add`+`Read` `:4447-4461` | first run (no file) ⇒ `Find` returns `nullptr` |
| A branch added by `Find` is marked `NoSave = true` | `ConfigCacheIni.cpp:4450-4452` | even when the file *does* exist, that branch is write-refusing |
| `SaveBranch` refuses `!Dirty` / `NoSave` / globally-disabled writes | `ConfigCacheIni.cpp:1341-1346` | `Flush` is a silent no-op on such a branch |
| `FConfigCacheIni::LoadFile` cannot rescue the first run either | `ConfigCacheIni.cpp:4800-4820`; `IsUsingLocalIniFile` `Engine/Source/Runtime/Core/Private/Misc/RemoteConfigIni.cpp:442-448` | for a local ini with no fallback and no file on disk it only logs `"failed loading file as it was 0 size"` (`:4818`) and adds **nothing** |

So the old pair failed twice: never created the file on a first run, and could not have saved the
`Find`-created branch on any later run.

---

## 2. The mechanism (engine-source proof)

`GConfig->SetFile(IniPath, &Fresh)` then `GConfig->SetString(...)` then `GConfig->Flush(false, IniPath)`.

| Step | Engine location | Proof |
|---|---|---|
| `SetFile` installs a branch the subsystem owns | `ConfigCacheIni.h:1398` (public `CORE_API`), impl `ConfigCacheIni.cpp:4823-4833` | `KnownFiles` miss (an arbitrary Saved path is never a known ini) → `Add(Filename, *NewConfigFile)` |
| `Add` **replaces** any existing branch for that exact path and deletes the old one | `ConfigCacheIni.cpp:4510-4534` (`FindOrAdd` + `delete Existing`) | a stale `NoSave` branch from `Find` cannot survive the write |
| The new branch copies a default `FConfigFile` | `FConfigBranch(const FConfigFile&)` `ConfigCacheIni.cpp:3466-3474`; `FConfigFile` ctor `:1381-1390` (`Dirty=false`, **`NoSave=false`**) | the entry is saveable — this is the whole fix |
| `SetString` on that entry marks it `Dirty` | `FConfigFile::SetString` `ConfigCacheIni.cpp:3027-3043` | key absent or value changed ⇒ `Dirty = true` |
| `Flush(false, Filename)` → `FindBranch` → `SaveBranch` writes | `ConfigCacheIni.cpp:4582-4601`; `SaveBranch` `:1341-1367` | `Dirty && !NoSave && writes allowed` ⇒ `WriteToString` |
| The bytes are written by `FFileHelper::SaveStringToFile` | `SaveConfigFileWrapper` `ConfigCacheIni.cpp:536-570`, write at `:552` and `:564` (UTF-8, no BOM) | same primitive as the direct-write option, so the file is really created |
| The READ side needs no change | `Find` loads an existing file from disk `ConfigCacheIni.cpp:4445-4463`; `GetString` `:4920-4938` | next-process `Initialize` round-trips the value |

**Why not the alternatives.** Direct `FFileHelper::SaveStringToFile` would create the file but leaves
the GConfig cache stale (a `Find`-created `NoSave` branch), so a same-process `GetString` can answer
the old value. `GConfig->LoadFile` was rejected on engine evidence: for a non-existent local ini it
adds no cache entry (§1 table, `:4800-4820`). `SetFile` is the public API that actually installs a
saveable entry, and every step above is a measured line in the local 5.9 tree.

**Preserving neighbours.** `SetFile` replaces the whole branch, so the product seeds it with
`Persisted.Read(IniPath)` when the file exists (`FConfigFile::Read` is public, `ConfigCacheIni.h:737`;
it does not set `NoSave` — grep of `ConfigCacheIni.cpp` shows `NoSave` assigned only in `Find` `:4452`,
`Detach` `:4847`, and the copy ops). Today the file holds one section and one key; the read keeps a
future neighbour key from being dropped on a language change.

---

## 3. What changed

### `Source/GrandpaNight/GNVoiceSubsystem.cpp`

- `SetLanguage` (`:310`): idempotence early-out untouched (`:312-319`); persistence block replaced
  (`:322-359`): comment with the engine chain, `FConfigFile Persisted` (`:352`), seeded `Read` when
  the file exists (`:353-356`), `GConfig->SetFile` (`:357`), `GConfig->SetString` (`:358`),
  `GConfig->Flush(false, IniPath)` (`:359`).
- The `[GNLog] voice lang ...` line is **kept, unchanged in content** — it moved from `:327` to
  `:361-363` because the persistence comment is longer.
- The mid-playback restart is untouched (`:365-379`).
- No header change. `Initialize` (`:283-294`) untouched.

### `Source/GrandpaNight/Tests/GNSubtitleTests.cpp`

- `#include "HAL/FileManager.h"` (`:109`) for `IFileManager::Delete`.
- `FScopedSavedLanguage` (`:267-314`, struct at `:283`) rebuilt to capture and restore the **raw
  file bytes** instead of the GConfig value: it records `FFileHelper::LoadFileToString`, and on
  destruction restores the bytes or deletes the file if it did not exist, then evicts both possible
  cache keys (`GConfig->UnloadFile` on the raw and the `NormalizeConfigIniPath` form). Reason in the
  block's comment: a `Find`-created branch is `NoSave`, so `SetString` + `Flush` cannot be relied on
  to restore; the guard must not depend on the product having installed a saveable branch first.
- **One new test** (`:1121-1213`): `FGNVoicePersistenceTest`,
  **`GrandpaNight.Voice.LanguagePersistsToAnIniFile`** (`:1126-1127`).

The test proves, on a deleted file and an evicted cache:
1. `SetLanguage(English)` on a default-Russian worldless subsystem **creates**
   `Saved/GNVoice.ini` (the assertion the defect failed);
2. the raw bytes on disk contain `Language=en`;
3. `GConfig->GetString("Audio", "Language", ..., IniPath)` — the exact call and path `Initialize`
   uses — reads `en` back after a cache eviction (fresh-process simulation);
4. a second change (`SetLanguage(Russian)`) rewrites the file to `Language=ru` and the product read
   path reads `ru` back.

The developer's real file is restored on every exit path by the guard.

---

## 4. Verification performed here (no build by lane rule)

- **clangd (LSP) symbol resolution** on the edited code, all resolved to the engine headers:
  - `GConfig->SetFile` → `FConfigCacheIni::SetFile(const FString&, const FConfigFile*)`
    (`Misc/ConfigCacheIni.h`).
  - `Persisted.Read` → `FConfigFile::Read(const FString&)`.
  - `IFileManager::Get().Delete` → `IFileManager::Delete(const TCHAR*, bool, bool, bool)`
    (`HAL/FileManager.h:107`).
  - `FConfigCacheIni::NormalizeConfigIniPath` → public static, `FString(const FString&)`.
  - The test fixture/type lookups (`FScopedSavedLanguage`, `TestFalse`) resolve in the new test body.
- No LSP diagnostic outside the known stale-UHT cascade was surfaced. A UBT build is the merged
  lane's job; this lane ran none, per its brief.

---

## 5. What the merged lane should measure

- **Suite:** exactly **+1 test**. The merged w23 tree is **404 / 403 / 1 (`-nullrhi`)** and
  **411 / 410 / 1 (RHI)**, MISSING 0 (ROADMAP §0, 2026-12-10). With this lane's one test the
  expected found counts are **405 (`-nullrhi`) and 412 (RHI)** — the brief's target. Verify from the
  run's own `Test Completed` lines and confirm `GrandpaNight.Voice.LanguagePersistsToAnIniFile`
  appears once and is green.
- **Roster:** +1 added / 0 removed for this lane (the wave total will also carry the other lanes).
- **Sabotage recipe (load-bearing proof):** delete the `GConfig->SetFile` line (`:357`) or revert the
  whole persistence block to the old `SetString` + `Flush`. The new test must go **red at
  "SetLanguage created Saved/GNVoice.ini"** — the file is deleted and the cache evicted first, so the
  old path has nothing to write. Restore and it is green again.

---

## 6. Residuals and exposures (files this lane does not own)

1. **`Source/GrandpaNight/Tests/GNNarrativeTests.cpp:263-281`** holds a copy of the old GConfig-based
   language guard (used at `:694`, before `SetLanguage(Russian)` at `:709`). It still restores
   correctly in practice **because the product's `SetFile` replaces the `NoSave` branch with a
   saveable one during the test**, but it is fragile for the same reason the guard here was rebuilt:
   a restore that runs without a product write in between would be a silent no-op, and its comment
   ("Copied from GNSubtitleTests.cpp:269-295") now points at a block with different content. A
   byte-level guard is the durable form. Owner: the narrative test lane.
2. **`Source/GrandpaNight/Tests/GNSubtitleWidgetTests.cpp:209-236`** carries the same inline
   GConfig-based save/restore. Same analysis and same recommendation. Owner: the subtitle-widget
   test lane.
3. The file is now actually created, so a developer's `Saved/GNVoice.ini` becomes real state. The
   guard in this lane's file restores it byte-exactly; the two guards above should be upgraded before
   anyone relies on them for a run that flips language without a product write.
4. `GNVoiceSubsystem.h:135` still says "persisted via GameUserSettings ini" — it is `GNVoice.ini`,
   not GameUserSettings. Comment-only, outside this lane's required edit; left untouched.

---

## 7. Engine pointers used (all re-read this session, installed tree `E:\fortnite\UE_5.9`)

- `Engine/Source/Runtime/Core/Private/Misc/ConfigCacheIni.cpp`:
  `:536-570` `SaveConfigFileWrapper` · `:1341-1367` `SaveBranch` · `:1381-1390` `FConfigFile` ctor ·
  `:3027-3043` `FConfigFile::SetString` · `:3466-3474` `FConfigBranch(const FConfigFile&)` ·
  `:4423-4475` `Find` (existence gate `:4445`, `NoSave` `:4450-4452`, `Read` `:4461`) ·
  `:4510-4534` `Add` · `:4582-4601` `Flush` · `:4800-4820` `LoadFile` · `:4823-4833` `SetFile` ·
  `:4920-4938` `GetString` · `:5060-5067` `SetString`.
- `Engine/Source/Runtime/Core/Public/Misc/ConfigCacheIni.h`:
  `:580` `NoSave // = false` · `:737` `FConfigFile::Read` · `:1395-1399` `Flush`/`LoadFile`/`UnloadFile` ·
  `:1398` `SetFile` · `:1940` `NormalizeConfigIniPath`.
- `Engine/Source/Runtime/Core/Private/Misc/RemoteConfigIni.cpp:442-448` `IsUsingLocalIniFile`.
- `Engine/Source/Runtime/Core/Public/HAL/FileManager.h:107` `IFileManager::Delete`.
