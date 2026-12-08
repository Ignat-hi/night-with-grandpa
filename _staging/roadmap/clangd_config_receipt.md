# `.clangd` — real compile flags for the LSP

**Lane:** tooling (`.clangd` only) · **Date:** 2026-12-07 · **Status:** config written and
validated headlessly; not yet exercised inside a live editor session.

Owned paths: `E:\GNight\.clangd` (new), `E:\GNight\_staging\roadmap\clangd_config_receipt.md`
(this file). Nothing under `Source/`, `Config/`, `.buildfix/` or the compile database was
modified. No build, no editor, no commit.

---

## 1. The compile database

| | |
|---|---|
| Path (relative to repo root) | `_staging/lint/compile_commands.json` |
| Size / mtime | 74 394 B · 2026-12-07 13:25:50 +05 |
| Producer | `.buildfix/lint.ps1` → UBT `-Mode=GenerateClangDatabase GrandpaNightEditor Win64 Development -Compiler=Clang` (`_staging/lint/db_generate.log`: `ClangDatabase written to E:\GNight\_staging\lint\compile_commands.json`, `Result: Succeeded`) |
| Format | Standard `compile_commands.json`: JSON array, **141** objects, keys `command` / `directory` / `file` / `output` |

Every one of the 141 commands is of the form

```
"C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Tools/Llvm/x64/bin/clang-cl.exe" @"E:/GNight/Intermediate/.../<TU>.obj.rsp"
```

i.e. **all real flags live inside UBT response files**, including the engine include paths,
`/std:c++20`, the project defines, and the MSVC/Windows SDK `/external:I` paths. clangd 19.1.5
expands those response files itself before parsing — proven in the check log:

```
Compile command from CDB is: [E:/fortnite/UE_5.9/Engine/Source] "C:\...\clang-cl.exe" --driver-mode=cl /X /nologo ...
/I Runtime/Core/Public ... /I E:/GNight/Source/GrandpaNight /I E:/GNight/Source ... /std:c++20 -- "E:\GNight\Source\GrandpaNight\Character\GNCharacter.cpp"
```

Entry breakdown by location:

| Count | What |
|---|---|
| **56** | project translation units under `E:/GNight/Source/` |
| **83** | project plugin entries under `E:/GNight/Plugins/` (Streamline*, etc., incl. generated) |
| **2** | project `*.gen.cpp` under `Intermediate/` |

## 2. `.clangd` contents

```yaml
CompileFlags:
  CompilationDatabase: _staging/lint
```

That is the whole config. No `Remove`, no `Add`, no `Suppress`, no diagnostic filters.

Why nothing else:

- `Remove` would have nothing to act on. The top-level command is only
  `clang-cl.exe @"<file>.rsp"`; the MSVC flags clangd could mishandle (`/Fo`, `/c`, `/Yu`,
  `/Fp`, `/experimental:log`) are *inside* the response file, where a `.clangd` `Remove`
  cannot reach them. In practice clang-cl accepted all of them: the check runs emitted
  **0** `unknown argument` and **0** `argument unused` warnings.
- `Add` is unnecessary: the response file already carries every include path, define and the
  language standard. Adding any would duplicate, not repair.

## 3. Coverage of the project's own sources

Measured against the current tree (58 `.cpp` / 31 `.h` under `Source/`):

| Class | Total | Exact DB entry | Flags via inference | No flags |
|---|---|---|---|---|
| `Source/**/*.cpp` | **58** | **56** (96.6 %) | 2 | 0 |
| `Source/**/*.h` | **31** | — (DBs never list headers) | 31 | 0 |

The two `.cpp` without an exact entry are `Source/GrandpaNight/Hide/GNHideVolume.cpp` and
`GNPuddleVolume.cpp`, both written at 14:46–14:47 — **after** the database was generated at
13:25:50. They are not excluded from the module; they are simply newer than the DB and will
get exact entries on the next `lint.ps1 -RefreshDb` (the script regenerates automatically when
a source file is newer).

**Correction to the brief's premise:** files without an entry do **not** keep the old
(no-flags) behaviour. clangd's interpolation gives them a real command from a neighbouring TU
in the parent directory. Measured for `GNHideVolume.cpp`:

```
Compile command inferred from E:/GNight/Source/GrandpaNight/Character/GNCharacter.cpp is: [E:/fortnite/...] clang-cl.exe ...
```

It then built a preamble (286 721 880 B in 13.47 s) from the real engine headers. So the
effective coverage of the LSP today is 58/58 `.cpp` and 31/31 `.h`, of which 56 `.cpp` are
exact DB matches and 2 are inferred.

## 4. Headless validation (no editor)

Binary: `C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin\clangd.exe`,
**clangd version 19.1.5** (same LLVM install as the 19.1.5 clang-tidy the lint gate uses).
There is no user-level clangd config (`%LOCALAPPDATA%\clangd\config.yaml` and
`~/.config/clangd/config.yaml` both absent), so nothing merges into or overrides this file.

| Check | Result |
|---|---|
| YAML parse (PyYAML 6.0.3) | **OK** → `{'CompileFlags': {'CompilationDatabase': '_staging/lint'}}` |
| Path resolves from repo root | **OK** → `E:\GNight\_staging\lint\compile_commands.json`, exists, 74 394 B |
| clangd config load | No parse error logged; `Loaded compilation database from E:\GNight\_staging\lint\compile_commands.json` |
| Relative-path semantics | Run from `cwd = E:\` (log: `Working directory: E:\`), it still loaded `E:\GNight\_staging\lint\...` → the relative path is resolved against **the `.clangd` file**, not cwd |
| YAML machine check | PyYAML, as above; clangd additionally accepted the file with no diagnostic |

`clangd --check` parse runs (headless, same pipeline the editor uses):

| File | Diagnostics | Meaning |
|---|---|---|
| `Source/GrandpaNight/Tests/GNModuleBoundaryTests.cpp` | **0** | clean parse, engine-only includes |
| `Source/GrandpaNight/GNThreat.h` | **0** | header edit case; command inferred from `GNThreat.cpp` |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | 22 (21 + fatal cutoff) | all downstream of stale UHT output — see §5 |
| `Source/GrandpaNight/Hide/GNHideVolume.cpp` | 4 | all downstream of its never-generated `.generated.h` — see §5 |
| **Control:** `GNCharacter.cpp` with `--enable-config=0` | 21 (truncated by `fatal_too_many_errors`) | exactly the reported storm: `[pp_file_not_found] 'CoreMinimal.h' file not found`, `[undeclared_var_use] 'TEXT'`, `[expected_class_or_namespace] 'AGNCharacter' is not a class`, `no template named 'TArray'`, plus 897 `IncludeCleaner` failures |

The control is the load-bearing comparison: with the config the `CoreMinimal.h` / `TEXT` /
`AGNCharacter` class of error is **gone**; without it, it is the whole run.

## 5. The 22 remaining diagnostics on `GNCharacter.cpp` are true, not false

They are Unreal's own stale-`UHT` detector firing on the in-flight working tree:

- `GNCharacter.h` mtime **14:59:45**; its generated header
  `Intermediate/Build/Win64/UnrealEditor/Inc/GrandpaNight/UHT/GNCharacter.generated.h`
  mtime **09:16:06** — UHT output is 5 h 43 min older than the header.
- The generated header defines `FID_..._GNCharacter_h_119_PROLOG` and
  `FID_..._GNCharacter_h_122_GENERATED_BODY` (lines 93–94), while the current header has
  `#include "GNCharacter.generated.h"` at **:35** and `GENERATED_BODY()` at **:124** — the FID
  line anchors no longer match, which is precisely what the first error names:
  `unknown type name 'FID_..._GNCharacter_h_121_PROLOG'`. The rest (21 errors on
  `CreateDefaultSubobject` / `GetCharacterMovement` / object-parameter types) is the cascade
  from `AGNCharacter` failing to declare.
- `Source/GrandpaNight/Hide/GNHideVolume.h:20` includes `GNHideVolume.generated.h`, and
  `Intermediate/Build/Win64/UnrealEditor/Inc/GrandpaNight/UHT/` contains **no** `GNHide*`
  generated header — the Hide lane's files (14:46) postdate the last UHT run.
- The 13:28 lint run parsed all 56 TUs with **0** `Error while processing` and 0 findings
  (`_staging/lint/lint_report.txt`, `lint_raw.log`), which is consistent: it ran before the
  14:59 edit.

A UBT build runs UHT first and regenerates both; these diagnostics then disappear. Until that
build, they are the correct answer — a clangd that hid them would be lying about the tree.
They are not caused by the compile database, which is only stale in the same sense the whole
tree is (DB 13:25:50 vs edits at 14:46–15:12).

## 6. Interaction with the lint gate and builds

`.clangd` is **passive and editor-only**:

- `grep -rni "clangd" .buildfix/` returns only the substring inside UBT's mode name
  `GenerateClangDatabase` (`lint.ps1:8`, `:320`, `:337`) — **zero references to a `.clangd`
  file**. `grep -n "\.clangd" .buildfix/lint.ps1` → 0 hits.
- UBT / `Build.bat` / MSVC never read a clangd config file; it is consumed only by clangd.
- The lint gate keeps using its own explicit path (`-p=E:\GNight\_staging\lint`,
  `.buildfix/lint.ps1:102`) and its own `.clang-tidy`; nothing about this change alters that
  invocation or its result.
- The database is untracked (`git status --short _staging/lint/` → `?? _staging/lint/`), so a
  fresh clone has no DB. In that state clangd finds no database and falls back to its previous
  (flag-less) behaviour — no worse than before, until `lint.ps1` regenerates. `.clangd` itself
  is a new untracked file: `git status --short .clangd` → `?? .clangd`.

## 7. Residuals

- **Not exercised in a live editor/LSP session.** Validation is `clangd --check`, which shares
  the config provider, command mangling, preamble and parse pipeline, but not the LSP
  transport or background indexing. The first real edit after this lands is the final check.
- **The DB is stale relative to the working tree** (13:25:50 vs edits through 15:12). That is
  the tooling lane's normal state; `lint.ps1` refreshes it automatically when a source file is
  newer than the DB. Until then, clangd's inferred commands for `Hide/` cover the two new TUs,
  and the missing UHT output is reported truthfully.
- **`_staging/lint/` shows as untracked** in `git status`; that predates this change.
- **Background indexing cost.** clangd will now build real preambles for the project (measured:
  13.5 s and ~287 MB for one TU in `--check`). That is the intended trade for real flags, but
  the first index of the repo will be heavy; it is editor-time only.
