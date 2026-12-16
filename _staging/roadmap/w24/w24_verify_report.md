# w24 — independent verification report (lane L4)

Measured 2026-12-16 · branch `main` · HEAD `b8efc36` · read-only verification (only this file written).
No editor, no UBT, no Blender, no REAPER, no commit/push. All commands bounded; all counts below were
re-measured in this session, not inherited from the receipts.

**Race note (L1 sabotage edit of `GNVoiceSubsystem.cpp`).** Mid-session a read caught the file in the
sabotaged state (`sha256 d2394708…`, `GConfig->SetFile` absent). Per the lane brief it was not treated as
a finding; it was re-polled until restored. **Final read:** `sha256 fe2ea96b58e397356ac10d045f21a6d1e013feee46085e6b05e648cce331c4be`,
`GConfig->SetFile(IniPath, &Persisted);` present at `Source/GrandpaNight/GNVoiceSubsystem.cpp:357`
(identical to `_staging/roadmap/w24/w24_sabotage_GNVoiceSubsystem.cpp.orig`). All findings below are
from the restored file.

---

## 1. Verdict table

| # | Claim | Verdict | Evidence (measured this session) |
|---|---|---|---|
| 1 | `git diff --stat -- Source/ docs/ROADMAP.md` expected set | **PASS** | `Source/GrandpaNight/GNAudioDirector.cpp` (4 lines, 61→64 comment), `GNVoiceSubsystem.cpp` (+34), `GNVoiceSubsystem.h` (2 lines, 1 comment), `Tests/GNSubtitleTests.cpp` (+138/−14), `docs/ROADMAP.md` (2 lines: `@@ -705 +705`, `@@ -749 +749`). No other tracked non-`_staging` path is modified. |
| 2 | Fix is `GConfig->SetFile(IniPath,&Persisted)` + `SetString` + `Flush` at the receipt's lines | **PASS** | `GNVoiceSubsystem.cpp:352` `FConfigFile Persisted;`, `:353-356` hash-guarded `Persisted.Read(IniPath)`, `:357` `GConfig->SetFile(IniPath, &Persisted);`, `:358` `GConfig->SetString(TEXT("Audio"), TEXT("Language"), …)`, `:359` `GConfig->Flush(false, IniPath);`. `SetLanguage` starts `:310`; early-out `:312-319`; `[GNLog] voice lang` moved to `:361-363`; restart block `:365-379`. All match receipt §3. |
| 3 | `#include "HAL/FileManager.h"` | **PASS (in test, not product cpp)** | Present at `Source/GrandpaNight/Tests/GNSubtitleTests.cpp:109` (`// IFileManager::Delete (byte-level ini guard)`), matching receipt §3. Product `GNVoiceSubsystem.cpp` does **not** include `HAL/FileManager.h` and does not use `IFileManager`; its product write path uses `FPaths::FileExists` (`Misc/Paths.h`, already included `:14`) and `FConfigFile::Read` (`Misc/ConfigCacheIni.h`, `:15`). |
| 4 | Header comment consistency | **PASS (code/comment), receipt stale — see D1** | `GNVoiceSubsystem.h:135` now reads `/** Language is global for the game, persisted to Saved/GNVoice.ini (see SetLanguage). */`, consistent with the implementation. The receipt (§3 "No header change"; §6.4 "still says … left untouched") is stale against the current working tree (`GNVoiceSubsystem.h` has an uncommitted +1/−1 diff). |
| 5 | Engine-source root-cause chain cited by receipt §1–§2/§7 | **PASS** | Re-read in `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Private\Misc\ConfigCacheIni.cpp`: `Find` at `:4423`, existence gate `:4445`, `Add`+`Read` `:4447`/`:4461`, `NoSave = true` `:4452`; `SaveBranch` refusal `:1343`; `FConfigFile` ctor `:1381` (`Dirty=false, NoSave=false`); `FConfigFile::SetString` `:3027-3043`; `SetFile` `:4823-4833`; `Add` replace `:4510-4534`; `Flush` `:4582-4601`; `LoadFile` `:4800-4820`; `GetString` `:4920-4938`; `FConfigCacheIni::SetString` → `Find` at `:5060-5067`; write at `:552`/`:564`; `FConfigBranch` copy ctor `:3466-3474`. `RemoteConfigIni.cpp:442-448` `IsUsingLocalIniFile`. Headers: `ConfigCacheIni.h:580` (`NoSave : 1`), `:737` `Read`, `:1395` `Flush`, `:1398` `SetFile`, `:1399` `UnloadFile`, `:1940` `NormalizeConfigIniPath`. `HAL/FileManager.h:107` `Delete` signature. |
| 6 | New test `GrandpaNight.Voice.LanguagePersistsToAnIniFile` | **PASS** | `GNSubtitleTests.cpp:1126-1127` `IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNVoicePersistenceTest, "GrandpaNight.Voice.LanguagePersistsToAnIniFile", GNVoiceTestFlags)`; body `:1129-1213` (file is 1215 lines, `#endif` at 1215). Assertions listed in §2. Scope note: the "restart" leg is a **simulated** fresh-process read (`GConfig->UnloadFile` of both keys `:1186-1187` then `GConfig->GetString` `:1189-1190`), not a second subsystem/process; it asserts the raw string `en`, not `Initialize`'s enum parse. |
| 7 | Byte-level `FScopedSavedLanguage` guard restores bytes | **PASS** | `GNSubtitleTests.cpp:267-314` (comment starts `:267`, struct `:283`). Ctor captures raw file via `FFileHelper::LoadFileToString(SavedContents, *IniPath)` `:290`; dtor restores bytes via `SaveStringToFile` `:297` or deletes the file `:301`, then unloads both cache keys `:307-308`. Matches receipt §3. |
| 8 | `w24_voice_persist_receipt.md` line references | **PASS except D1** | Checked every concrete pointer in §1–§3, §6, §7 against the current files: all matched (see §2/§3 here) except §3 "No header change" and §6.4 (discrepancy D1). §1 pre-change range `GNVoiceSubsystem.cpp:310-346` verified against `git show HEAD:…` (SetLanguage `:310-346`). |
| 9 | Receipt §4 clangd LSP symbol-resolution claim | **UNVERIFIED (process claim)** | L4 ran no LSP. The symbol signatures it claims are confirmed from engine headers directly (`SetFile(const FString&, const FConfigFile*)` `ConfigCacheIni.h:1398`; `FConfigFile::Read` `:737`; `IFileManager::Delete(const TCHAR*, bool, bool, bool)` `FileManager.h:107`; `NormalizeConfigIniPath` static `:1940`). |
| 10 | Receipt §5 expected suite counts 405 / 412 | **UNVERIFIED by L4 (corroborated by concurrent L1 logs)** | Arithmetic from ROADMAP §0 banner (`docs/ROADMAP.md:5-6`, `:253` = 404/403/1 and 411/410/1) + 1 test = 405/412. Concurrent L1 log copies observed during this session (not certified by L4): `_staging/testrun_w24merged_nullrhi_nullrhi.log.copy` `Found 405 automation tests`, 405 `Test Completed.` = 404 Success + 1 Fail, new test `Result={Success}`; `_staging/testrun_w24merged_rhi_rhi.log.copy` `Found 412`, 412 = 411 + 1; sabotage copy `_staging/testrun_w24sab_nullrhi_nullrhi.log.copy` `Found 405` = 403 + 2 fails (`LanguagePersistsToAnIniFile` + the by-design chase test). L1 owns the build/suite gate. |
| 11 | GAP-3: 230 scripts named `UE5.8` before; 200 retargeted; 30 kept | **PASS** | Re-ran read-only `_staging/roadmap/w24/gap3/w24_gap3_classify.py`: `files=230 functional=201 prose_only=29` (201 functional − 1 brief-excluded `author_cutscenes.py` = 200 retargeted; 29 prose = 21 reverted + 8 history; + 1 excluded = 230). Current `rg -l 'UE5\.8' _staging -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd'` excluding `roadmap/w24`: **30 files / 40 lines** = 9 history files (17 lines) + 21 prose files (23 lines); per-file counts match receipt §4.1/§4.2 exactly. |
| 12 | GAP-3: `git diff --stat -- _staging` = 201 files / +209 −207 | **PASS** | First snapshot: `git diff --shortstat -- _staging` → `201 files changed, 209 insertions(+), 207 deletions(-)`; extensions `3 bat, 193 ps1, 5 py`; `git diff --numstat` sums `files=201 ins=209 del=207`. `_staging/roadmap/w24/gap3/w24_gap3_final.json` has `files_changed` 200 + `replacements` 203, `unresolved` `[]`; set difference: `git diff` has exactly one extra file `_staging/w8b_build.ps1` (comment-only tense fix, +6/−4), matching receipt §0; 203 substitutions + 6/−4 = 209+/207−. **Concurrent note:** during this session L1's gate updated tracked `_staging/lint/lint_report.json` and `.txt` (4+/4−, timestamps 2026-12-16); excluding those two, the script diff is still 201/209/207. |
| 13 | Among changed scripts: still `UE5.8` / now `E:\fortnite\UE_5.9` | **PASS** | All 201 changed scripts contain `E:\fortnite\UE_5.9`. Scripts still containing `UE5.8`: **1** — `_staging/w8b_build.ps1` (3 lines, kept history record per receipt §4.1). The 200 retargeted files contain zero `UE5.8`. `_staging/w63_cook.ps1:11` contains the non-matching variant `UE_5.8` (not `UE5_8` — see D3) and is unmodified. |
| 14 | PowerShell syntax of every changed `.ps1` | **PASS** | `pwsh` 7.6.11 `[System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e)` over `git diff --name-only -- _staging` filtered `.ps1`: **PS1 total=193 failed=0** (192 retargeted + `w8b_build.ps1`). Receipt quotes 192 + 1 separately, same population. |
| 15 | Python AST parse of every changed `.py` | **PASS** | `ast.parse(open(p, encoding='utf-8', errors='replace').read())` on the 5 changed `.py` (`setup_cloak_cloth.py`, `gn_levelgen_contract.py`, `umap_verify.py`, `w94_final4.py`, `w94_matfix.py`): **PY total=5 failed=0**. The 21 reverted `.py` (final.json `prose_reverted`) also parse: 21/21, 0 failures; none is in `git diff` (HEAD bytes). |
| 16 | 3 `.bat` files inspected by content | **PASS** | `_staging/w45_stage_dev_fix.bat`, `w45_stage_devpak.bat`, `w45_stage_shipping_fix.bat`: one-line diffs, only `call "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat"` → `call "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\RunUAT.bat"`; all other argv tokens identical. No batch parser exists on host. |
| 17 | Preflight 226/226 subpaths exist | **PASS (with nuance)** | `w24_gap3_preflight.json` has 226 rows, statuses `{'OK': 226}`, 0 MISSING/ELIDED. Independent check: 207 suffixes resolve directly under `E:\fortnite\UE_5.9`; 2 rows are `\LevelEditorSubsystem.h` (`gnq/quarantine/cmd_004.py:33`, `gnq/staged/cmd_004.py:33`) accepted by the tool's basename allowlist — header exists at `E:\fortnite\UE_5.9\Engine\Source\Editor\LevelEditor\Public\LevelEditorSubsystem.h` (16 707 B, verified); 17 rows are empty-suffix bare roots (`E:\fortnite\UE_5.9` exists). Receipt §2 states the hand-verification. |
| 18 | Idempotence: re-run reports 0 pending, exit 0 | **PASS (log + state; `--check` not re-run)** | `_staging/roadmap/w24/gap3/w24_gap3_idempotence.log`: `files with pending change: 0 replacements: 0`, `skipped: 33 unresolved: 0`. L4 did not re-execute `w24_gap3_retarget.py --check` because the tool calls `pf.write_text(...)` when preflight rows exist (`w24_gap3_retarget.py:374-376`) — read-only lane. Equivalent state verified independently: only 1 of 201 changed files contains `UE5.8` (kept `w8b_build.ps1`; none of the 200 retargeted), the 30 kept are the only script hits, and the 29 other kept files (30 minus `w8b_build.ps1`) are unmodified vs HEAD. |
| 19 | 21 prose files reverted to HEAD bytes; 8 + 1 history never touched | **PASS** | final.json `prose_reverted` has 21 entries; none appears in `git diff --name-only -- _staging`; all 21 AST-parse. Remaining 9 history files appear in the 30-file rg set; only `w8b_build.ps1` is modified (the documented comment-only tense fix). |
| 20 | `.tools/` gitignored and 0 `UE5.8` hits | **PASS** | `rg -l 'UE5\.8' .tools/` → 0; `.gitignore:42` = `.tools/`. |
| 21 | W19 receipt comparison numbers | **PASS** | `_staging/roadmap/w19_ue58_sweep_receipt.md:15-16` reads `226 = 195 .ps1 + 31 .py` and `239 = 198 ps1 + 41 py`; w24 measured `230 = 196 .ps1 + 31 .py + 3 .bat` (196 = 192 retargeted + 4 kept ps1; 31 = 5 retargeted + 26 kept py; 3 bat) — consistent with receipt §6 item 5, which correctly leaves the extra `.ps1` unidentified as `UNVERIFIED`. |
| 22 | No uncommitted change outside the expected set | **PASS (with concurrent-L1 note)** | Snapshot 1: 206 modified tracked = 4 `Source/` + `docs/ROADMAP.md` + 201 `_staging` scripts; untracked = 44 under `_staging/roadmap/w24/` + 64 pre-existing outside (`_staging/roadmap/w19_footsteps_scratch`, `w12` probes, `_staging` scratch — mtimes 2026-11-22…2026-12-10). Later snapshot: 208 modified = those 206 + concurrent L1 `_staging/lint/lint_report.{json,txt}` (4+/4− timestamps 2026-12-16); untracked 50 in w24 (L1 pid files, `w24_sabotage_GNVoiceSubsystem.cpp.orig`, `w24_gate_receipt.md` added) + 67 outside (the 64 pre-existing + 3 L1 test-log copies `_staging/testrun_w24sab_nullrhi_nullrhi.log.copy`, `_staging/testrun_w24merged_nullrhi_nullrhi.log.copy`, `_staging/testrun_w24merged_rhi_rhi.log.copy`, all dated 2026-12-16). No w24-authored change exists outside the expected set. |

---

## 2. New test — exact assertions with line numbers

File `Source/GrandpaNight/Tests/GNSubtitleTests.cpp` (`sha256 04f36be7d264feaf7511b90320f5d37a945f4acfc116ace37b4d4912f3641193`,
1215 lines).

- `:1126-1127` registration `GrandpaNight.Voice.LanguagePersistsToAnIniFile` (`FGNVoicePersistenceTest`); body `:1129-1213`; guard constructed first `:1136`.
- `:1137` `IniPath = RestoreIni.IniPath`; pre-condition **delete + cache eviction** `:1145-1147`.
- `(a)` `:1148` `TestFalse("the test starts with no Saved/GNVoice.ini", FPaths::FileExists(IniPath))` — early-returns false on failure.
- `:1153-1154` worldless subsystem constructed (`TestNotNull("the voice subsystem is constructed")`).
- `:1162` `Subsystem->SetLanguage(EGNAudioLanguage::English)` (default is `Russian`, `GNVoiceSubsystem.h:280`).
- `(b)` `:1166` `TestTrue("SetLanguage created Saved/GNVoice.ini", FPaths::FileExists(IniPath))` — the assertion the defect fails.
- `:1175` `TestTrue("the new ini is readable", FFileHelper::LoadFileToString(Written, *IniPath))`; `:1179` `TestTrue("the file carries Language=en", Written.Contains(TEXT("Language=en")))` — raw bytes, not cache.
- `(c)` `:1186-1187` `GConfig->UnloadFile(IniPath)` and `GConfig->UnloadFile(FConfigCacheIni::NormalizeConfigIniPath(IniPath))`; `:1189-1190` `TestTrue("GConfig->GetString reads the file back", GConfig->GetString(TEXT("Audio"), TEXT("Language"), RoundTripped, IniPath))`; `:1192` `TestEqual("the round-tripped value is en", RoundTripped, FString(TEXT("en")))`. This is the same call/path as `UGNVoiceSubsystem::Initialize` (`GNVoiceSubsystem.cpp:290`), simulating a fresh process by evicting the cache; no second subsystem/`Initialize` call is made.
- Second write: `:1199` `SetLanguage(Russian)`; `:1201` `TestTrue("the rewritten ini is readable", …)`; `:1205` `TestTrue("the file carries Language=ru", Rewritten.Contains(TEXT("Language=ru")))`; `:1207-1208` `TestTrue("GConfig->GetString reads the rewrite back", …)`; `:1210` `TestEqual("the second write persisted ru", SecondRead, FString(TEXT("ru")))`.

Guard `FScopedSavedLanguage` (`:267-314`):
- `:283-292` ctor: `:288` sets `IniPath`, `:290` `bHadFile = FFileHelper::LoadFileToString(SavedContents, *IniPath);` (raw bytes).
- `:293-309` dtor: `:295-298` if `bHadFile` → `FFileHelper::SaveStringToFile(SavedContents, *IniPath);` (`:297`); else `:300-302` `IFileManager::Get().Delete(*IniPath, false, true, true)` (`:301`); `:307-308` `UnloadFile` on raw and normalized paths.
- `:310-312` fields `IniPath`, `SavedContents`, `bHadFile = false`.

---

## 3. Receipt discrepancy list

- **D1 — `w24_voice_persist_receipt.md` header claims are stale (FAIL against current tree, minor).**
  §3 says "No header change." and §6 item 4 says "`GNVoiceSubsystem.h:135` still says 'persisted via
  GameUserSettings ini' … left untouched." In the current working tree the header **was** edited:
  `GNVoiceSubsystem.h:135` reads `/** Language is global for the game, persisted to Saved/GNVoice.ini (see SetLanguage). */`
  (`git diff -- Source/GrandpaNight/GNVoiceSubsystem.h` = 1 line replaced; sha256 `e4fd628b…`).
  The edit is consistent with the implementation; only the receipt wording is stale (written before
  the header edit).
- **D2 — clangd/LSP verification claim (§4) is not reproducible by L4 (UNVERIFIED, not an error).**
  Symbol signatures independently confirmed from engine headers.
- **D3 — `w63_cook.ps1:11` spelling.** Receipt §1.1 (and the lane brief) say the file keeps `UE5_8`
  (underscore). The measured line 11 is `# install, which is how a stray Beta1 directory appeared next to UE_5.8.`
  — i.e. `UE_5.8` (underscore after `UE`, **dot** before `8`), a variant that also does not match the
  `UE5\.8` pattern. The substantive claim (non-matching variant, left untouched, 0 edits in the
  retarget population) holds; the quoted spelling is wrong.
- **D4 — `gap3/w24_gap3_stats.py` reads `w24_gap3_run.json`, not `final.json` (note, not a receipt error).**
  Re-running it prints `changed=221 replacements=226 skipped=10 … py:26` — numbers from the pre-revert
  first pass (`w24_gap3_run.json`). The receipt's of-record numbers (`200` retargeted / `203`
  replacements / `30 kept`) live in `w24_gap3_final.json` (verified: `files_changed` 200,
  `replacements` 203, `prose_reverted` 21, `unresolved` []). No receipt sentence cites the stale
  `stats.py` output, so nothing in the receipt is wrong; a future re-run of `stats.py` would print
  misleading pre-revert numbers.
- **D5 — Preflight "226/226 subpaths exist" nuance.** 226 rows all OK, but 2 rows are basename-allowlisted
  (`\LevelEditorSubsystem.h`; header verified present) and 17 are empty-suffix bare roots; direct
  path checks = 207. Receipt §2 already discloses the hand-verification, so this is a wording nuance,
  not a false claim.
- **D6 — Concurrent L1 artifacts observed during verification (not w24 gap3/voice authored).**
  `_staging/lint/lint_report.json` and `.txt` became modified mid-session (timestamps 2026-12-16;
  only `generated_utc`/`db_timestamp_utc` changed, 4+/4−) and three untracked
  `_staging/testrun_w24*_nullrhi_nullrhi.log.copy` / `_staging/testrun_w24merged_rhi_rhi.log.copy`
  plus w24 pid/gate files appeared. They are L1's merged-gate/sabotage outputs. The gap3 script diff
  remains 201 files / +209 −207 excluding the two lint reports.

---

## 4. Commands run (exact, bounded)

- `git diff --stat -- Source/ docs/ROADMAP.md`; `git diff -- Source/GrandpaNight/GNVoiceSubsystem.h Source/GrandpaNight/GNVoiceSubsystem.cpp`; `git diff -- Source/GrandpaNight/Tests/GNSubtitleTests.cpp`; `git diff -- docs/ROADMAP.md`; `git diff --unified=0 -- docs/ROADMAP.md | grep '^@@'` → hunks `@@ -705 +705 @@`, `@@ -749 +749 @@`.
- `sha256sum Source/GrandpaNight/GNVoiceSubsystem.cpp Source/GrandpaNight/GNVoiceSubsystem.h Source/GrandpaNight/Tests/GNSubtitleTests.cpp Source/GrandpaNight/GNAudioDirector.cpp docs/ROADMAP.md` → `fe2ea96b…`, `e4fd628b…`, `04f36be7…`, `3541de54…`, `42f878f5…`; final re-read of cpp `fe2ea96b…` with `:357 SetFile` present.
- `git status --porcelain --untracked-files=all | wc -l` → 314 at first snapshot (`206 M`, `108 ??`); later `208 M`, `116 ??` (concurrent L1 additions as in D6). First snapshot `M`: 201 `_staging` scripts + 4 `Source/` + `docs/ROADMAP.md`.
- `git diff --shortstat -- _staging` → `201 files changed, 209 insertions(+), 207 deletions(-)` at first snapshot; `git diff --numstat -- _staging | grep -v lint_report | awk …` → `script files=201 ins=209 del=207`; extension counts of changed scripts: `3 bat, 193 ps1, 5 py`.
- `rg -l 'UE5\.8' _staging -g '*.py' -g '*.ps1' -g '*.bat' -g '*.cmd' | grep -vE 'roadmap[\\/]w24[\\/]' | wc -l` → `30`; `rg -n … | wc -l` → `40`; per-file `rg -c` matches receipt §4.1/§4.2.
- Python one-shot (heredoc, no file written): changed scripts referencing `UE5.8` → 1 (`_staging/w8b_build.ps1`); referencing `E:\fortnite\UE_5.9` → 201/201; `final.json` vs git diff set diff → only `_staging/w8b_build.ps1`; `ast.parse` changed `.py` → 5/5 OK; reverted `.py` → 21/21 OK; preflight rows → 226 OK, 207 direct-exists / 2 basename-allowlist / 17 bare-root.
- `python _staging/roadmap/w24/gap3/w24_gap3_classify.py` → `files=230 functional=201 prose_only=29`; `python _staging/roadmap/w24/gap3/w24_gap3_stats.py` → `before files=230 lines=243`, `styles: root=235 elided=4 bare_parent=4 escaped_style=9`, `preflight rows: 226 statuses: {'OK': 226}`, `missing rows: []`.
- `pwsh -NoProfile -Command '… [System.Management.Automation.Language.Parser]::ParseFile($p,[ref]$t,[ref]$e) …'` (pwsh 7.6.11) → `PS1 total=193 failed=0`.
- `git diff --unified=0 -- _staging` filtered for non-`UE5.8`/`UE5.9` +/- lines → only the 8 lines of concurrent L1 `_staging/lint/lint_report.{json,txt}` timestamp churn; no gap3 script edit touches any other token.
- Engine reads (read-only): `awk 'NR>=a && NR<=b'` on `E:/fortnite/UE_5.9/Engine/Source/Runtime/Core/Private/Misc/ConfigCacheIni.cpp`, `…/Public/Misc/ConfigCacheIni.h`, `…/Private/Misc/RemoteConfigIni.cpp`, `…/Public/HAL/FileManager.h`; `ls -la …/Editor/LevelEditor/Public/LevelEditorSubsystem.h`.
- L1 log peek (informational only): `grep 'Found .* automation tests'`, `Test Completed.` / `Result={Success|Fail}` counts, `LanguagePersistsToAnIniFile` lines in `_staging/testrun_w24merged_nullrhi_nullrhi.log.copy`, `_staging/testrun_w24merged_rhi_rhi.log.copy`, `_staging/testrun_w24sab_nullrhi_nullrhi.log.copy`.

**Not run (out of lane / by rule):** no UBT, no `UnrealEditor`, no Blender, no REAPER, no `w24_gap3_retarget.py --check` (can write `w24_gap3_preflight.json`), no git commit/push.
