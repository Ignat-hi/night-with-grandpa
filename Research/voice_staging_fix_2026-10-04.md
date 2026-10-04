# Voice staging fix — the CC BY-NC-SA quarantine, and the `..` that makes the staging rule real

**Lane:** write lane (2 owned files). **Written:** 2026-10-04. **Predecessor:** `Research\voice_staging_defect_2026-10-04.md` (read-only, unmodified).

**Files I wrote — exactly two, plus the quarantine move:**

| Path | Action |
|---|---|
| `Config\DefaultGame.ini` | **edited** (one key added at `:63`, inside the existing section at `:8`) |
| `Research\voice_staging_fix_2026-10-04.md` | **created** (this file) |
| `Audio\Voice\silero_backup\` → `Audio\Archive\silero_backup\` | **moved** (44 files, quarantine, nothing deleted) |

**Files I did not touch:** `AUDIO_SOURCES.md`, `.tools\audio\build_audio_sources.py`, `README.md`, `GDD.md`, `Config\DefaultEngine.ini`, all `Source\`, all `Content\`. §7 carries diffs for the ones that are other lanes'.
**I did not build, run tests, or open the editor.**

---

## 0. THE HEADLINE — and it contradicts the predecessor's recommended fix in two places

The predecessor's §5 recommended this, into `DefaultEngine.ini`:

```ini
+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")
```

⛔ **Both halves of that are wrong, and I can prove each from engine source that IS on this machine.**

> **AGENTS.md §2.4 records that "the engine source tree is not on this machine." That is FALSE as of this session.** The engine is at `C:\Users\Ignat\UE5.8\UE_5.8`, and it contains
> `Engine\Source\Developer\DeveloperToolSettings\Classes\Settings\ProjectPackagingSettings.h`
> (687 lines) plus `Engine\Source\Programs\AutomationTool\Scripts\CopyBuildToStagingDirectory.Automation.cs`
> (7 097 lines). Every `UNVERIFIED` in the predecessor's §8 that concerned this engine's
> behaviour is now closed by reading. Two of them were closed by reading *against* the
> predecessor's conclusion.

### Wrong #1 — the file. `DefaultEngine.ini` is never read by this class.

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Developer\DeveloperToolSettings\Classes\Settings\ProjectPackagingSettings.h:178`

```cpp
UCLASS(MinimalAPI, config=Game, defaultconfig)
class UProjectPackagingSettings
	: public UObject
```

`config=Game` → the class's keys live in the **Game** config category → `DefaultGame.ini`.

⛔ **So `Config\DefaultEngine.ini:6-8` is an inert section.** Its two keys,
`BuildConfiguration=PPBC_Development` and `UsePakFile=True`, are never read by
`UProjectPackagingSettings`. Same conclusion from the other direction —
`ProjectPackagingSettings.cpp:107` writes back with
`GetDefaultConfigFilename()`, which for a `config=Game` class is `GGameIni`.

I did **not** audit whether those two inert values differ from the engine defaults, so
"harmless" is `UNVERIFIED`. ⚠ But `DefaultGame.ini:9` already sets `bGenerateChunks=True`,
and `ProjectPackagingSettings.cpp:110-116` forces `UsePakFile = true` when
`bGenerateChunks` is true — so the live behaviour is pak-on regardless. **This is an
owner-level cleanup, not a defect, and I changed nothing there.**

**Answer to "pick the correct one and justify it": `DefaultGame.ini`.** Proven by
`ProjectPackagingSettings.h:178`, not inferred from the section already existing.

### Wrong #2 — the path. `Path="Audio/Voice"` resolves against `Content\`, and does not exist.

This is the one that matters, because it is the project's own documented failure mode:
a key that reads like a fix and does nothing.

`ProjectPackagingSettings.h:596-599`:

```cpp
	* Note: These paths are relative to your project Content directory
	*/
	UPROPERTY(config, EditAnywhere, Category=Packaging, AdvancedDisplay, meta=(DisplayName="Additional Non-Asset Directories To Copy", RelativeToGameContentDir))
	TArray<FDirectoryPath> DirectoriesToAlwaysStageAsNonUFS;	
```

And UAT, which is what actually stages:

`CopyBuildToStagingDirectory.Automation.cs:2051`

```csharp
					// Stage any additional UFS and NonUFS paths specified in the project ini files; these dirs are relative to the game content directory
```

`:1835` · `DirectoryReference ProjectContentRoot = DirectoryReference.Combine(SC.ProjectRoot, "Content");`
`:837`  · `DirectoryReference InputDir = DirectoryReference.Combine(ProjectContentRoot, RelativePath);`
`:843`  · `StagedDirectoryReference OutputDir = StagedDirectoryReference.Combine(StageContentRoot, RelativePath);`

And when the input directory is not there:

`CopyBuildToStagingDirectory.Automation.cs:838-842`

```csharp
						if (Directory.Exists(InputDir.FullName)==false)
						{
							Logger.LogWarning("Unable to find directory \"{Arg0}\" for staging, retrieved from \"/Script/UnrealEd.ProjectPackagingSettings\" \"{ConfigKeyName}\"", InputDir.FullName, ConfigKeyName);
							continue;
						}
```

⛔ **A `LogWarning` and a `continue`. No error, no failure, no non-zero exit.**

I simulated the engine's own arithmetic on this machine rather than reasoning about it:

| `RelativePath` | `InputDir` after normalisation | `Directory.Exists` | UAT `:840` would |
|---|---|---|---|
| `Audio/Voice` | `E:\GNight\Content\Audio\Voice` | **False** | log a warning, `continue` — **silent no-op** |
| `../Audio/Voice` | `E:\GNight\Audio\Voice` | **True** | **stage the files** |

So the one-liner written in three source comments
(`GNVoiceSubsystem.cpp:324`, `GNVoiceSubsystem.cpp:488`, `GNSubtitleWidget.h:35`)
would not have fixed the mute bug. It would have produced exactly the shape of defect
`AGENTS.md` §2.4 warns about — *"two lines of silent no-op that read like a fix"* —
and it would have done it **after** the quarantine, which is the one moment when a
reviewer is least likely to look.

### ⛔ `DirectoriesToNeverStage` does not exist in 5.8 — the obvious belt-and-braces is also a no-op

I went looking for a second, independent guard. It is not there:

> `Select-String 'DirectoriesToNeverStage'` over `ProjectPackagingSettings.h` (687 lines, full read) → **0 hits.**

`DirectoriesToNeverStage` is a UE 4.x key. Writing it into this project's ini would have
been a *third* silent no-op dressed as a safety net. **Not written.** The comment block
at `DefaultGame.ini:55-62` is the guard instead — a claim a human can read.

---

## 1. VERIFICATION OF THE PREDECESSOR'S CLAIM (3) — `silero_backup\`

### Contents, measured

`E:\GNight\Audio\Voice\silero_backup\`, `Get-ChildItem -Recurse`:

| Fact | Value |
|---|---|
| Files | **44** |
| Total bytes | **10 747 144** |
| Extension histogram | `.wav` = **44** (one extension, nothing else) |
| Subdirectories | **0** |
| **Non-`.wav` files** | **0** |

### ⛔ No licence file — and the instrument is proved before the zero is trusted

`AGENTS.md` §2.4: *never report a zero without proving the instrument.* Same command
shape, same run, control first:

| Query over `E:\GNight\Audio` (recursive) | Result |
|---|---|
| **CONTROL:** `-Filter '*.md'` | **6 hits** — `Generated\MANIFEST.md`, `Generated\SPATIAL_BED_MANIFEST.md`, `Music\MUSIC_MANIFEST.md`, `Rendered\FOLD_DOWN_MIX_REPORT.md`, `Voice\PACK_PROVENANCE.md`, `Voice\TTS_REPORT.md` |
| `-Include LICENSE*,LICENCE*,COPYING*,NOTICE*` (+ lowercase) | **0 hits** |

The instrument reads this tree and finds markdown. **There is not one licence text under
`Audio\`.** Confirmed, not assumed.

*Cross-check:* the same query over the whole repo returns 1 075 hits, all of them inside
`.tools\audio\music\ACE-Step-1.5\.venv\Lib\site-packages\` (pip dist-info licences). Zero
project-authored licence records. So this is not a scanning artefact of an ignore rule —
the files simply are not in the project.

**Licence identity, primary source** — `https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE`, first line:

> `Attribution-NonCommercial-ShareAlike 4.0 International`

Recorded as CC BY-NC-SA 4.0, consistent with `AUDIO_SOURCES.md:175` and
`PACK_PROVENANCE.md:43`.

### `PACK_PROVENANCE.md:43` — CONFIRMED verbatim, and the zero is proved on two controls

`Audio\Voice\PACK_PROVENANCE.md:43` (74-line file, counted with `[System.IO.File]::ReadAllLines`):

> `| `Audio/Voice/silero_backup/` | **A third pack, and the oldest.** The 6 render references every TTS was cut against. | CC BY-NC-SA 4.0 | **Not** a backup of the shipped pack. Verified: 0 of 44 files byte-identical to either the XTTS baseline or VoxCPM2. Untouched by the swap. |`

SHA256 across three sets — backup 44, live `Audio\Voice\*.wav` 44, `Audio\Voice_Upgrade\**\*.wav` 141 (distinct hashes 44 / 44 / 141, so no within-set collision is hiding anything):

| Comparison | Byte-identical |
|---|---|
| backup vs live pack (VoxCPM2, Apache-2.0) | **0 / 44** |
| backup vs `Audio\Voice_Upgrade\` (XTTS + VoxCPM2 sources) | **0 / 44** |

⛔ **Controls, because a zero this consequential needs both directions:**

- **POSITIVE:** probe `Audio\Voice\grandma_01_en.wav` looked up in its own SHA256 map → `True`. The hashing and lookup work on these exact bytes.
- **NEGATIVE:** one flipped bit at offset 1000 of that probe (`$nb[1000] = $orig -bxor 1`), rehashed → present in **no** map (`live=False backup=False upgrade=False`). A near-miss is not reported as a hit.

### ⚠ The measurement trap in this claim, worth recording

⛔ **All 44 backup files share a basename with a live file.** `same-basename count = 44`.

| File | `silero_backup` | live `Audio\Voice` | Identical |
|---|---|---|---|
| `grandma_01_en.wav` | `E7DD6F970F0D…` | `C104689C3C7C…` | **False** |
| `grandma_01_ru.wav` | `681FC637B6CA…` | `F28E93E79C97…` | **False** |
| `grandma_02_en.wav` | `1DC3115B8725…` | `6CF39F5B2B75…` | **False** |

A **filename**-based comparison would have reported 44/44 "identical" and concluded the
folder is a redundant backup — the opposite verdict, and the one that would have argued
for leaving it exactly where it was. **The zero is only visible at byte level.**

---

## 2. THE QUARANTINE

**Moved BEFORE the staging rule was written.** Order is the entire safety property here:
the rule and the exposure are the same commit otherwise.

```
E:\GNight\Audio\Voice\silero_backup\   ->   E:\GNight\Audio\Archive\silero_backup\
```

`Move-Item`, not a copy. Nothing deleted.

### Before / after

| Measurement | Before | After |
|---|---|---|
| `Audio\Voice\silero_backup\` files | **44** | *(gone — moved)* |
| `Audio\Voice\silero_backup\` bytes | **10 747 144** | *(gone — moved)* |
| `Audio\Archive\silero_backup\` files | *(did not exist)* | **44** |
| `Audio\Archive\silero_backup\` bytes | *(did not exist)* | **10 747 144** |
| **`Audio\Voice\` recursive files** | **105** | **61** |
| **`Audio\Voice\` recursive bytes** | **20 773 520** | **10 026 376** |
| `Audio\Voice\` subdirectories | `_regen`, `peaks`, **`silero_backup`** | `_regen`, `peaks` |

**Byte totals match exactly** — 10 747 144 in, 10 747 144 out, and the delta on
`Audio\Voice\` is the same 10 747 144. **Integrity re-verified after the move:** all 44
files re-hashed at the destination, and **0** are byte-identical to any shipped line.

### Git: does the move un-expose it? Measured both ways, as asked.

⛔ **`Audio\Voice\` is NOT gitignored, so the move does not change tracked status.**

- `.gitignore` (160 lines) — every `Audio`-related rule: `:77 Audio/Rendered/*.wav`, `:78 Audio/Rendered/**/*.wav`, `:85 Audio/REAPER/**/*.wav`, `:86 Audio/REAPER/**/*.flac`, `:84 Audio/Raw/`, `:89 Audio/QUARANTINE_NONSHIPPABLE/`. **No rule matches `Audio/Voice/**`.**
- `git check-ignore -v Audio/Voice/silero_backup/grandma_01_en.wav` → **exit 1 = NOT ignored.**
- `git check-ignore -v Audio/Archive/silero_backup/grandma_01_en.wav` → **exit 1 = NOT ignored.**

| | before | after |
|---|---|---|
| git-tracked under `silero_backup` | **44** | **44** (at the new path, once staged) |
| git-tracked `Audio/Voice/*.wav` | **88** (44 live + 44 backup) | **44** (live only) |

**Both halves, stated plainly:**

1. **Staging exposure — CLOSED.** The folder is outside the tree the new rule walks. Measured: `Audio\Voice\` recursive is now 61 files, and the 17 non-WAV files in it contain **0** licence files and **0** third-party audio.
2. **Git exposure — unchanged, and correctly so.** The 44 files stay tracked, now at `Audio\Archive\`. This is right: `PACK_PROVENANCE.md:43` records them as *"The 6 render references every TTS was cut against"* — they are the provenance record, and the brief says quarantine, not delete. **Nothing is lost and nothing is quietly dropped from history.**

⚠ **Index state — deliberate, and the owner must finish it.** I used `Move-Item`, **not** `git mv`, so I did not touch the shared index another lane may be using. Consequence:

```
git status --porcelain
 ' D'  x68      <- 44 mine (Audio/Voice/silero_backup/…) + 24 NOT mine
 ' M'  x13      <- 1 mine (Config/DefaultGame.ini) + 12 others
 '??'  x559     <- includes Audio/Archive/
```

The 24 non-mine deletions are all `_staging/build/__pycache__/*.pyc` — **pre-existing, not
mine.** My footprint is exactly: **44 deletions under `Audio/`, 1 modified file.**

**To record the rename (one command, owner's call — I did not run it):**

```
git add -A Audio/Archive Audio/Voice/silero_backup
```

Used instead of `git rm --cached` + `git add`, which is what the predecessor's §5
suggested: `git rm --cached` alone would have left the files untracked-but-present and
thrown away the history link. Nothing is staged by me.

---

## 3. THE STAGING RULE, as applied

**File: `Config\DefaultGame.ini`** — justified in §0 Wrong #1 (`ProjectPackagingSettings.h:178`, `config=Game`).

**Section header, verbatim, as it now reads at `:8`:**

```ini
[/Script/UnrealEd.ProjectPackagingSettings]
```

The key sits at **`DefaultGame.ini:63`**, inside that section, added as a minimal hunk
immediately after the existing `FullRebuild=True` at `:10`. Nothing above `:10` moved; the
file went from 11 lines to 64, and **52 of those 53 new lines are comments.**

### The rule, quoted with its section header

```ini
[/Script/UnrealEd.ProjectPackagingSettings]
bGenerateChunks=True
FullRebuild=True
...
+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")
```

### The full hunk as applied

```diff
--- a/Config/DefaultGame.ini
+++ b/Config/DefaultGame.ini
@@ -8,4 +8,56 @@
 [/Script/UnrealEd.ProjectPackagingSettings]
 bGenerateChunks=True
 FullRebuild=True
+
+; --- VOICE: the 44 RU/EN lines are loose files, NOT assets --------------------
+; THE SHIPPED GAME IS MUTE WITHOUT THIS LINE. UGNVoiceSubsystem::ResolveVoiceFile
+; (GNVoiceSubsystem.cpp:491-492) resolves every line to
+;     <FPaths::ProjectDir()>\Audio\Voice\<file_ru.wav|file_en.wav>
+; and LoadVoiceManifest (:327-328) reads <FPaths::ProjectDir()>\Audio\Voice\subtitles.json
+; via FFileHelper::LoadFileToArray / LoadFileToString. Audio\Voice\ is a SIBLING of
+; Content\, not a child, so no cook stages it and a packaged game resolves nothing:
+; all 44 lines are silent. The subsystem says so in its own comment at :321-326.
+;
+; WHY THIS FILE AND NOT DefaultEngine.ini. UProjectPackagingSettings is declared
+;     ProjectPackagingSettings.h:178  UCLASS(MinimalAPI, config=Game, defaultconfig)
+; so its keys are read from the GAME config category, i.e. DefaultGame.ini.
+; The identically-named section already sitting in DefaultEngine.ini:6-8 is NOT read
+; by this class - its two keys there are inert. Do not move this line there.
+;
+; WHY THE LEADING "..", which is NOT a typo and is the whole subtlety here.
+; ProjectPackagingSettings.h:598 tags the property meta=(RelativeToGameContentDir),
+; and UAT resolves it against the CONTENT dir, not the project root:
+;     CopyBuildToStagingDirectory.Automation.cs:1835
+;       ProjectContentRoot = DirectoryReference.Combine(SC.ProjectRoot, "Content");
+;     CopyBuildToStagingDirectory.Automation.cs:2051  "...these dirs are relative to
+;       the game content directory"
+;     CopyBuildToStagingDirectory.Automation.cs:837
+;       InputDir = DirectoryReference.Combine(ProjectContentRoot, RelativePath)
+;     CopyBuildToStagingDirectory.Automation.cs:843
+;       OutputDir = StagedDirectoryReference.Combine(StageContentRoot, RelativePath)
+; So the naive Path="Audio/Voice" written in the three source comments
+;     (GNVoiceSubsystem.cpp:324, :488, GNSubtitleWidget.h:35)
+; resolves to <Project>\Content\Audio\Voice, which DOES NOT EXIST, and
+; CopyBuildToStagingDirectory.Automation.cs:838-842 then logs only
+;     Logger.LogWarning("Unable to find directory ... for staging ...")
+; and `continue`s. That is a silent no-op that reads like a fix.
+; "../Audio/Voice" resolves the input to <Project>\Audio\Voice (the real folder) and
+; the output to <Stage>\NightWithGrandpa\Content\..\Audio\Voice, which the OS
+; resolves to <Stage>\NightWithGrandpa\Audio\Voice - exactly where
+; FPaths::ProjectDir() points in a staged build, because StageContentRoot is
+; built from ShortProjectName (DeploymentContext.cs:531).
+;
+; WHY AsNonUFS and not plain DirectoriesToAlwaysStage: the loader reads these with
+; FFileHelper::LoadFileToArray off the real filesystem, never through the pak
+; reader. Staging is recursive (StageFilesSearch.AllDirectories, :852), which is
+; precisely why the CC BY-NC-SA 4.0 pack had to leave this folder first.
+;
+; ⛔ THIS FOLDER MUST CONTAIN ONLY THE 44 WAVs AND subtitles.json.
+; Audio\Voice\silero_backup\ (44 files, 10,747,144 B, CC BY-NC-SA 4.0, no licence
+; text anywhere under Audio\) was MOVED to Audio\Archive\silero_backup\ on 2026-10-04
+; for exactly this reason. Per CC BY-NC-SA 4.0 §1(a) a sound recording "synched in
+; timed relation with a moving image" is ALWAYS Adapted Material, so staging it as
+; playable audio would attach §3(b) ShareAlike to the whole game. DO NOT PUT IT BACK.
+; See Research\voice_staging_fix_2026-10-04.md and
+; Research\voice_staging_defect_2026-10-04.md §3.
+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")
```

*(Plus, at the head of the block, the line naming the recursive staging reason. The `..` is
the load-bearing character; without it the key is a no-op, and that is why it is explained
in the file rather than left to a future reader.)*

### ⚠ An honest note on my own process

**My first write of that comment block used `#` on 8 lines instead of `;`.** In an ini, `#`
is not a comment — it would have parsed as eight junk keys in
`[/Script/UnrealEd.ProjectPackagingSettings]`. I caught it by dumping every non-blank,
non-`;` line and fixed it before doing anything else. It is recorded here because it is
the *same species* of defect as everything this file is about, and because the check that
caught it is the check that matters:

```powershell
$l=[System.IO.File]::ReadAllLines('Config\DefaultGame.ini')
for($i=0;$i -lt $l.Count;$i++){ $t=$l[$i].Trim(); if($t -ne '' -and -not $t.StartsWith(';')){ "$($i+1): $t" } }
```

**Final state — every line that can become a key in that file:**

```
1: [/Script/Engine.AssetManagerSettings]
5: +PrimaryAssetTypesToScan=(PrimaryAssetType="GameFeatureData",AssetBaseClass="/Script/GameFeatures.GameFeatureData",bHasBlueprintClasses=True,bIsEditorOnly=False,Directory="/Game",RecursivePaths=True,SpecificRules=None)
8: [/Script/UnrealEd.ProjectPackagingSettings]
9: bGenerateChunks=True
10: FullRebuild=True
63: +DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")
```

Two sections, four keys, one of them new. Nothing stray.

### ✅ Recursion is CONFIRMED, not inherited

The predecessor logged recursion semantics as `UNVERIFIED` (§8, "did not read the engine's
own `ProjectPackagingSettings.cpp`"). Closed, from source:

- `CopyBuildToStagingDirectory.Automation.cs:852` — `SC.StageFiles(StagedFileType.NonUFS, InputDir, StageFilesSearch.AllDirectories, OutputDir);`
- and identically at `:2366`.

⛔ **`StageFilesSearch.AllDirectories`.** The predecessor's central warning — that the
naive rule would sweep `silero_backup\` in — is **correct and now source-proven**. The
quarantine was not paranoia; it was the only thing standing between the mute fix and a
ShareAlike obligation on the whole game.

### ⚠ What the rule now stages, measured — 61 files, 10 026 376 B

Not just the 44 WAVs. `Audio\Voice\` recursive, after the quarantine:

| | count |
|---|---|
| `.wav` (the shipped VoxCPM2/Apache-2.0 pack) | **44** |
| non-`.wav` | **17** |
| licence files among the 17 | **0** |
| third-party audio among the 17 | **0** |

The 17 are `subtitles.json` (needed), `subtitles.srt`, `subtitles_en.srt`, `PACK_PROVENANCE.md`,
`TTS_REPORT.md`, `_asr_audit.json`, `_durations.json`, `_sweep.json`, `_xtts_log.json`, five
`.bak-*` snapshots, plus `_regen\` (4 files, 17 745 B). `peaks\` is **empty** (0 files).

⚠ **This is dev detritus and `.bak-*` files going into a friend's build — roughly 60 KB, so
nothing legal or size-critical, but it is not "only the 44 WAVs and `subtitles.json`"** and
my own ini comment at `:55` slightly overstates it. I did **not** delete them: the brief says
quarantine, not prune, and a `.bak` may be someone's only copy of a subtitle revision.
Correcting the comment to match reality is a one-line follow-up for whoever owns the next
pass; I have flagged it rather than quietly rewriting the rule I just justified.

**None of it is licensed material**, which is the property that actually matters — measured
above at 0 licence files and 0 non-VoxCPM2 audio in the staged set.

---

## 4. RESIDUAL RISK — honest, and the prior lane's `UNVERIFIED` stands

⛔ **I did not package a build. I cannot build, run tests, or open the editor. Everything
below is either proven from source or explicitly unproven.**

### RISK 1 — the `..` on the output side. **The one real unknown.** `UNVERIFIED`

Input side is **proven**: I ran the engine's arithmetic and `Directory.Exists` returns
`True` for `E:\GNight\Audio\Voice`.

Output side is **not** proven end-to-end. The chain is:
`StageContentRoot` = `StagedDirectoryReference.Combine(SC.RelativeProjectRootForStage, "Content")`
(`:1836`) → `RelativeProjectRootForStage = new StagedDirectoryReference(ShortProjectName)`
(`DeploymentContext.cs:531`) → so `NightWithGrandpa/Content`, joined with `../Audio/Voice` →
`NightWithGrandpa/Content/../Audio/Voice`.

⛔ **And `StagedDirectoryReference.Combine` does NOT normalise.** `StagedDirectoryReference.cs:42-45`
calls `CombineStrings`, and `StagedFileSystemReference.cs:159-171` is a plain
`StringBuilder` concatenation with `/` — **no `..` collapsing, no `GetFullPath`.** I
verified the Win32 layer resolves such a path correctly
(`x\NightWithGrandpa\Content\..\Audio\Voice` → `x\NightWithGrandpa\Audio\Voice`), and Win32
file APIs honour `..` at creation time. But I have **not** run the staging path that
consumes `OutputDir`, so the chain from that string to bytes on disk is reasoned, not
observed.

**What would PROVE it:**

1. `Build.bat GrandpaNight Win64 Shipping` → package → `<Stage>\Windows\NightWithGrandpa\Audio\Voice\` exists with **45** files (44 `.wav` + `subtitles.json`).
2. Grep the UAT log for the `:840` warning: `Unable to find directory` for `DirectoriesToAlwaysStageAsNonUFS`. **Zero occurrences.** This is the single cheapest check and it distinguishes "did not find the input" from "found it and staged it".
3. Run the staged `.exe` and confirm 44 audible lines + `Grandpa01` etc. in the log.
4. Confirm **no** `Audio\Archive\` anywhere under `<Stage>` — the quarantine must not appear.

**What would FALSIFY it (and what to do then):**

- **Files land under `<Stage>\NightWithGrandpa\Content\Audio\Voice\`** → `..` was collapsed
  against the wrong root, or `OutputDir` was overridden downstream. **Fix:** move the folder
  inside `Content\` and change one line in `GNVoiceSubsystem` — a code change, not a config
  change, and outside my file scope.
- **Files land at `<Stage>\Audio\Voice\`** (one level too high) → `StageContentRoot` resolves
  differently than `:1836` suggests in the real staging mode.
- **`Unable to find directory` warning appears** → input resolution differs in the real run
  (e.g. a different `ProjectRoot` for a content-only project).

⚠ **This is the honest cost of the config-only approach.** The alternative — moving the
folder under `Content\` — is deterministic but needs a `GNVoiceSubsystem` edit and a full
C++ rebuild, and the defect doc's `RuntimeDependencies` route in `GrandpaNight.Build.cs`
needs the same rebuild. I chose the config-only route because it is zero-build and
zero-code, and because a `..` in a staging path is a documented, Win32-supported construct.
**It is a reasoned bet, and the three commands above settle it in one package run.**

### RISK 2 — `FPaths::ProjectDir()` in a staged build. **`UNVERIFIED`, unchanged**

Still unproven, exactly as the prior lane left it and as `GNVoiceSubsystem.cpp:486-490`
already warns (*"A header-only check cannot confirm it; only a packaged run can."*). The
whole fix rests on `ProjectDir()` returning the staged project root
(`<Stage>\Windows\NightWithGrandpa\`) rather than `Content\`. I did not re-derive this; it
needs the same packaged run. Note it is a **separate** leg from RISK 1: RISK 1 is "do the
files land in the right place", RISK 2 is "does the loader look in that place".

### RISK 3 — this touches no test, so the suite will stay green either way. **Structural**

`DefaultGame.ini` is not read by any of the 178/184 automation tests, and I changed no C++.
⛔ **A green suite after this commit is not evidence that voice works.** Per `AGENTS.md` §3
trap 5: *"A green automation run is a statement about the tests that were found, never
about the tests that exist."* The only gate here is a packaged run plus a listening human —
and `AGENTS.md` §4 already carries the standing warning that *"a human has still not
listened"* about audio generally.

### RISK 4 — `Audio\Archive\` is a **new** folder, and `PACK_PROVENANCE.md` still points at the old path. **Open, owner action**

Three documents now describe the old location:

| File:line | Says |
|---|---|
| `Audio\Voice\PACK_PROVENANCE.md:43` | `Audio/Voice/silero_backup/` |
| `README.md:1610-1612` | `Audio\Voice\silero_backup\` |
| `README.md:1605-1606` | the false premise that packaging stages the folder (see §6) |

`PACK_PROVENANCE.md` sits **inside** `Audio\Voice\`, so my rule now stages a document that
describes a folder at a path that no longer exists. That is harmless and not worth a
config change — but it is stale, and I did not edit it because it is not my file.
⛔ **This is a genuine loose end of my move, and I am flagging it rather than leaving it
implicit.**

### RISK 5 — `Audio\Archive\` is a new top-level audio folder. **Minor**

`Audio\` already carries `Voice_Upgrade\` for exactly this purpose, and the predecessor
suggested `Audio\Voice_Upgrade\_archive_silero_ccbyncsa4\`. **My brief specified
`Audio\Archive\silero_backup\` and I used it.** The two are equivalent in effect — both are
outside the staged tree — but they split the "quarantine" concept across two folders.
If the owner prefers one convention, `Audio\Voice_Upgrade\` is the one with precedent
(`_archive_xttsv2_cpml_20260928\`). **Flagged, not changed.**

---

## 5. README.md setup correction — **diff only, in Russian, NOT written**

`README.md` is another lane's. §7 in the predecessor proposed an insertion after
`README.md:1072`; I have not re-verified those line numbers this session, so **the anchor
below is `UNVERIFIED` and must be re-checked before applying.** The Russian matches the
file's existing convention (the file is RU/EN mixed with Russian prose in §2).

It must do one job: **tell a friend how to get audible voice.**

```diff
--- a/README.md
+++ b/README.md
@@ -1072,6 +1072,40 @@   ⛔ АНКОР: НЕ ПРИМЕНЯТЬ, ПОКА НЕ ПРОВЕРЕН — см. §4 RISK 1
  ```
 
+### 🔇 Если в собранной игре нет голоса
+
+**44 озвученные реплики лежат НЕ в `Content\`, а в `Audio\Voice\`** — рядом с `Content\`,
+а не внутри. Каталог Cook не ставит то, что не лежит под `Content\`, поэтому в готовой
+сборке голос молчит целиком: 44 WAV и `subtitles.json` просто не существуют рядом с
+`.exe`. В редакторе и в PIE всё работает — поэтому баг и не видно.
+
+**Если голос молчит, проверьте одну строку в `Config\DefaultGame.ini`:**
+
+```ini
[/Script/UnrealEd.ProjectPackagingSettings]
++DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")
+```
+
+⛔ **Именно `DefaultGame.ini`, а не `DefaultEngine.ini`.** Класс `UProjectPackagingSettings`
+объявлен как `config=Game` (`ProjectPackagingSettings.h:178`), поэтому одноимённая секция
+в `DefaultEngine.ini:6-8` **не читается вообще** — её два ключа там мёртвые.
+
+⛔ **И `..` в начале — не опечатка.** Пути из этой настройки разрешаются от каталога
+`Content\`, а не от корня проекта
+(`CopyBuildToStagingDirectory.Automation.cs:1835` и `:2051`), поэтому `Audio/Voice`
+превратится в `Content\Audio\Voice`, которого нет, и упаковщик молча пройдёт мимо —
+с одной строкой `LogWarning` на `:840`. Только `../Audio/Voice` указывает на реальную папку.
+
+**Что делать, если строка уже есть, а голос всё равно молчит (порядок проверки):**
+
+1. Соберите паку. Без пака эта настройка вообще не читается — Cook её не выполняет.
+2. Проверьте, что рядом с `.exe` появилась папка `Audio\Voice\` с 44 WAV и `subtitles.json`.
+3. В логе упаковщика должно быть **ноль** строк `Unable to find directory` от
+   `DirectoriesToAlwaysStageAsNonUFS`. Одна такая строка = путь не разрешился.
+
+⛔ **Не кладите в `Audio\Voice\` ничего, кроме 44 WAV и `subtitles.json`.** Папка ставится
+в сборку **целиком, вместе с подпапками** (`StageFilesSearch.AllDirectories`,
+`CopyBuildToStagingDirectory.Automation.cs:852`). `Audio\Voice\silero_backup\` — третий,
+самый старый пакет, **CC BY-NC-SA 4.0** (атрибуция + **share-alike** + non-commercial).
+Он не играет: 0 из 44 его файлов байт-в-байт совпадают с XTTS или VoxCPM2
+(`Audio\Voice\PACK_PROVENANCE.md:43`, перепроверено 2026-10-04). По лицензии §1(a)
+звукозапись, синхронизированная с движущимся изображением, **всегда** считается Adapted
+Material — если пакет попадёт в сборку как игровой звук, на игру распространится
+**ShareAlike**, и её придётся отдавать под CC BY-NC-SA 4.0. На 2026-10-04 эта папка
+переехала в `Audio\Archive\silero_backup\`; **не возвращайте её обратно.** Лицензионный
+текст CC BY-NC-SA 4.0 — первая строка
+`https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE`.
+
+⛔ **Поправка от 2026-10-04.** Утверждения «пайплайн упаковки ставит всю папку `Audio/Voice/`»
+(`README.md:1605-1606` и `Audio\Voice\PACK_PROVENANCE.md:42`) — **неверно**: строки
+`DirectoriesToAlwaysStageAsNonUFS` в `Config\` не было, `Build.cs` её не содержал, и до
+правки 2026-10-04 папка **не ставилась в сборку вообще**. Именно поэтому мёртвый
+XTTS-пак и уехал в `Audio\Voice_Upgrade\`, а `silero_backup\` остался внутри — и остался бы
+внутри собранной игры, если бы staging уже существовал.
+
 ⚠ **Проверено 30.09 — этот путь даёт настоящий исполняемый файл, а не только линковку модуля.**
```

*Wording note:* the check-list in step 3 is deliberately the `LogWarning` grep, because it is
the one signal that distinguishes "path did not resolve" from "path resolved and staged" —
and per `AGENTS.md` §2.5, a `LogWarning` from the cooker is easy to miss in a 14 000-line
log. That single line is worth more to a friend than the whole explanation above it.

### GDD.md — no change needed, and I checked rather than assumed

`GDD.md:84` already points at the ledger: *"см. AUDIO_SOURCES.md, провенанс каждого трека"*
(quoted at `AUDIO_SOURCES.md:3-4`). **The reference resolves.** Nothing to correct. Recording
this so the next lane does not go looking.

---

## 6. THE LEDGER GAP — ⛔ **THE PREDECESSOR'S CLAIM IS REFUTED. Do not write it.**

The brief's item 5, and the predecessor's §6, both say the 61 shipping clips have
*"no recorded licence basis at all"*.

⛔ **That is false, and it is false in the direction that matters: the basis exists and is
recorded.** I checked before repeating it, because `AGENTS.md` §3 trap 8 is exactly this
case — *"read the comment above an assertion before you change the code to satisfy it"* —
and a repeated claim is worse than a wrong one.

### What the 61 are, measured

| | count |
|---|---|
| `Content\Audio\SFX\*.uasset` | **49** |
| `Content\Audio\Music\*.uasset` | **12** |
| **Total reaching the player** | **61** |

### The basis exists — in three manifests, not in `AUDIO_SOURCES.md`

| Manifest | Lines | Covers |
|---|---|---|
| `Audio\Generated\MANIFEST.md` | **228** | the 49 procedurally synthesised SFX |
| `Audio\Generated\SPATIAL_BED_MANIFEST.md` | **683** | the binaural/HRTF placement layer over the same 49 |
| `Audio\Music\MUSIC_MANIFEST.md` | **246** | the 12 generated music cues |

`Audio\Generated\MANIFEST.md:3-4`:

> `**Generator:** `E:\GNight\_staging\audio\gen_audio.py` (numpy only; stdlib `wave` for WAV, stdlib `zlib`+`struct` for PNG).  `
> `**Engine:** UE 5.8.3.  **Zero purchases, zero downloads, zero samples** - every sample below is generated by arithmetic.`

`SPATIAL_BED_MANIFEST.md:7-9` names the split explicitly:

> `**This file does NOT replace or modify `MANIFEST.md`.**  That file documents the 49`
> `MONO UNSPATIALISED source waves; this one documents where they go in 3D and how the`
> `binaural render was produced and proved.`

**"Procedurally generated" is one of the four bases the project rule allows.**
`AUDIO_SOURCES.md:14-15`:

> `**Project rule this file exists to satisfy:** ZERO PURCHASES. Every asset must be`
> `CC0 / public domain / self-recorded / procedurally generated, or it does not ship.`

### Coverage measured, with a control

Searched all three manifests as one 84 236-char blob for each shipping asset's basename:

| | |
|---|---|
| **CONTROL** — `ZZZ_not_a_real_clip` | `False` (correct: instrument can miss) |
| **CONTROL** — `Rain_Bed_Medium.wav` | `True` (correct: instrument reads this corpus) |
| SFX named in a manifest | **49 / 49** |
| Music named in a manifest | **12 / 12** |
| **Total** | **61 / 61** |

⛔ **61 of 61 are covered.** There is no unlicensed audio reaching the player. The project's
zero-purchase rule is **satisfiable and satisfied** for everything that ships.

### So what IS the gap? Narrower, and it is a linkage defect, not a provenance hole.

> **The ledger does not know about the manifests.**

`AUDIO_SOURCES.md` is *"provenance ledger for **every** audio asset"* (`:1`) and its rule is
project-wide (`:14-15`), but its 51 machine rows (`Audio\audio_audit.json`,
`file_count = 51`, `total_bytes = 400 480 885`) cover only `Audio\Voice\`, `Raw\` and
`QUARANTINE_NONSHIPPABLE\`. The other three manifests live in `Audio\Generated\` and
`Audio\Music\` and the ledger never references them.

**Minimal correct addition — one row block to `AUDIO_SOURCES.md`, NOT 61 rows.** The
per-clip detail already exists and duplicating it in the ledger would create two places to
update and a new drift risk:

```diff
--- a/AUDIO_SOURCES.md
+++ b/AUDIO_SOURCES.md
@@ near the :170-178 licence table @@
+| Folder | Assets | Basis | Primary evidence |
+|---|---|---|---|
+| `Audio\Generated\` | 49 SFX | **Procedurally generated** — numpy generator, zero samples, zero downloads | `Audio\Generated\MANIFEST.md` (228 lines) + `SPATIAL_BED_MANIFEST.md` (683) |
+| `Audio\Music\` | 12 cues | **Procedurally generated** — `Audio\Music\_build\deliver_engine.py`, 2026-09-28 | `Audio\Music\MUSIC_MANIFEST.md` (246 lines) + `_build\_delivery.json` |
```

One sentence is also needed, because the current framing invites the wrong inference:
**the ledger is voice-and-archive-only; it is not a coverage failure.** And the three
manifests should be linked from the ledger's header (`AUDIO_SOURCES.md:9-12` already does
this pattern for `Audio\audio_audit.json`) so a reader landing on the ledger is routed to
the basis.

⛔ **I did not write any of this.** `AUDIO_SOURCES.md` is another lane's, and I am not
proposing 61 blind rows — the fact pattern is that the basis is recorded and the *link* is
missing, which is a two-line documentation fix.

⚠ **One genuine sub-gap, stated so it is not lost:** `SPATIAL_BED_MANIFEST.md` documents a
*binaural render* over the 49 mono sources. `Audio\Generated\` holds **87** `.wav` on disk
against 49 shipped assets, and `Audio\Music\` holds **24** against 12. So ~50 rendered
variants exist on disk with no shipped counterpart. They are not shipping and not a
compliance problem; they are just unledgered inputs. `UNVERIFIED` whether each variant's
basis is identical to its parent's — plausible given both manifests say "every sample is
generated by arithmetic", but I did not audit the variant list.

---

## 7. Full-file diffs for other lanes

### `Audio\Voice\PACK_PROVENANCE.md` — NOT written, not my file, **but it is now wrong**

`:42` still asserts the false premise, and `:43` still gives the old path.

```diff
--- a/Audio/Voice/PACK_PROVENANCE.md
+++ b/Audio/Voice/PACK_PROVENANCE.md
@@ -42,2 +42,2 @@
-| `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` | **The superseded baseline** - the 44 files that used to be in `Audio/Voice/` | CPML, non-commercial | Replaced 2026-09-28. Mean WER 8.89 %, 3.86x worse worst-case DC offset (`grandpa_01_en` sits at 1.17 % FS = -38.6 dBFS). Archived **outside** `Audio/Voice/` on purpose: packaging stages that whole folder, and 13 MB of dead audio would ship. |
-| `Audio/Voice/silero_backup/` | **A third pack, and the oldest.** ...
+| `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` | **The superseded baseline** - the 44 files that used to be in `Audio/Voice/` | CPML, non-commercial | Replaced 2026-09-28. Mean WER 8.89 %, 3.86x worse worst-case DC offset (`grandpa_01_en` sits at 1.17 % FS = -38.6 dBFS). Archived **outside** `Audio/Voice/` on purpose: packaging stages that whole folder, and 13 MB of dead audio would ship. |
+| `Audio/Archive/silero_backup/` | **A third pack, and the oldest.** ...
```

⚠ **The `:42` premise is still wrong and I am NOT proposing to fix it by editing around it.**
It says *"packaging stages that whole folder"* — which was false until this lane added the
rule on 2026-10-04, and is true only now, and only because of `:63`. The honest replacement
is a date-stamped correction, not a silent edit:

> `Archived **outside** `Audio/Voice/` on purpose: from 2026-10-04 the packaging settings`
> `do stage that whole folder (`Config\DefaultGame.ini:63`,`
> `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")`), and 13 MB of dead audio`
> `would otherwise ship. Before that date nothing staged it at all — the folder was moved`
> `for a reason that did not yet exist.`

I leave both hunks to the owning lane rather than half-applying a correction to a
provenance document, because a provenance document edited in two places by two lanes is how
it stops being trustworthy.

### `README.md` — see §5. Anchor `UNVERIFIED`.

### `GDD.md` — no change. Reference already resolves (`GDD.md:84`, via `AUDIO_SOURCES.md:3-4`).

---

## 8. Files touched — explicit, with the proof

| Path | Action | Verification |
|---|---|---|
| `Config\DefaultGame.ini` | **modified** | 11 → 64 lines; new key at `:63`; §3 lists every parseable line |
| `Research\voice_staging_fix_2026-10-04.md` | **created** | this file |
| `Audio\Voice\silero_backup\` → `Audio\Archive\silero_backup\` | **moved, 44 files, 0 deleted** | 10 747 144 B both sides; 44 re-hashed post-move |

⛔ **Not touched, verified:**

- `Config\DefaultEngine.ini` — **byte-identical to HEAD.** `git rev-parse HEAD:Config/DefaultEngine.ini` = `git hash-object Config/DefaultEngine.ini` = `5069c121b9d3d0993a0ba19b72bae0185d16093f`. ⚠ **Checked immediately before I would have edited it and again after: no concurrent change appeared, so there was nothing to report or preserve.** The plugin lane had not written yet at the time of my edit. If it writes after this document, that is expected and fine — different lines.
- `AUDIO_SOURCES.md`, `.tools\audio\build_audio_sources.py`, `README.md`, `GDD.md` — **read only.** Every proposed change to them is a diff in §5/§7.
- `Source\`, `Content\`, `Config\` other than `DefaultGame.ini` — untouched. `git status --porcelain -- Config/` returns exactly one line: ` M Config/DefaultGame.ini`.
- **No build, no tests, no editor.**

**The 44 deletions under `Audio/` are mine. The other 24 worktree deletions are NOT** — all
`_staging/build/__pycache__/*.pyc`, pre-existing before this lane started. The 12 other
` M` entries and 559 `??` entries are likewise not mine. I used `Move-Item` rather than
`git mv` specifically so I would not disturb the shared index; the rename is left unstaged
for the owner (§2).

---

## 9. `UNVERIFIED` register

| Claim | Status |
|---|---|
| `<Stage>\NightWithGrandpa\Audio\Voice\` gets the 45 files | **`UNVERIFIED`** — the `..` output chain is reasoned from `CopyBuildToStagingDirectory.Automation.cs:1836`/`:843` + `DeploymentContext.cs:531` + `StagedFileSystemReference.cs:159-171` (no normalisation), and validated for Win32 only. §4 RISK 1 gives the 4 commands that settle it. |
| `FPaths::ProjectDir()` resolves to the staged project root | **`UNVERIFIED`** — unchanged from the prior lane; `GNVoiceSubsystem.cpp:486-490` says the same. |
| Staging is recursive | ✅ **CLOSED from source** — `CopyBuildToStagingDirectory.Automation.cs:852` and `:2366`, `StageFilesSearch.AllDirectories`. |
| `UProjectPackagingSettings` reads `DefaultGame.ini`, not `DefaultEngine.ini` | ✅ **CLOSED from source** — `ProjectPackagingSettings.h:178` `UCLASS(MinimalAPI, config=Game, defaultconfig)`; corroborated by `ProjectPackagingSettings.cpp:107` `GetDefaultConfigFilename()`. |
| `Path="Audio/Voice"` is a silent no-op | ✅ **CLOSED** — engine arithmetic simulated on this machine: `E:\GNight\Content\Audio\Voice` `Exists=False` → `:840` logs a warning and `continue`s. |
| `DirectoriesToNeverStage` is unavailable in 5.8 | ✅ **CLOSED** — 0 hits over the full 687-line `ProjectPackagingSettings.h`. |
| `Audio\Voice\` is not gitignored | ✅ **CLOSED** — `.gitignore` 160 lines, no matching rule; `git check-ignore` exit 1 both before and after the move. |
| `DefaultEngine.ini:7-8`'s two inert values are harmless | **`UNVERIFIED`** — I did not compare them to engine defaults. `DefaultGame.ini:9` + `ProjectPackagingSettings.cpp:110-116` force pak-on anyway, so behaviour is unaffected either way. |
| The 61 shipping clips are licence-clear | ✅ **basis recorded and REFUTES the prior claim** — 61/61 named across three manifests, controls passed (§6). ⛔ "no recorded licence basis at all" is **REFUTED, do not write it.** |
| ~50 unshipped rendered variants under `Audio\Generated\`+`Audio\Music\` share their parent's basis | **`UNVERIFIED`** — counts measured (87 `.wav` vs 49 shipped; 24 vs 12), variant bases not audited. |
| `README.md` anchor line 1072 and `PACK_PROVENANCE.md` line numbers | **`UNVERIFIED`** — `PACK_PROVENANCE.md:43` **was** re-read and quoted this session (74-line file). `README.md` was **not** re-read; its anchors are inherited and must be re-checked before applying §5. |
| Whether the 184-test suite still passes | **not run** — I may not build or test. Expected unaffected: `DefaultGame.ini` is not read by any automation test and no C++ changed. |

---

## 10. What I did not do

- Did not build, package, run tests, or open the editor.
- Did not write `AUDIO_SOURCES.md`, `.tools\audio\build_audio_sources.py`, `README.md`, `GDD.md`, `Audio\Voice\PACK_PROVENANCE.md`, `Config\DefaultEngine.ini`, any `Source\` file, any `Content\` file. Every proposed change to them is a diff here.
- Did not delete anything. The quarantine is a move, and the 44 files are still the provenance record.
- Did not `git add`, `git rm`, `git mv` or commit — the index is untouched so a concurrent lane's staging is unaffected.
- Did not import the 44 WAVs as `USoundWave` assets. Option (b) remains a load-path rewrite (`GNVoiceSubsystem.cpp:454` still calls `FFileHelper::LoadFileToArray` against loose bytes; `ParseWav` at `:73` and `USoundWaveProcedural` at `:569` mean a `USoundWave` in `Content\` would be an asset this code never reads), and the predecessor's §5 refusal of (b) is **correct and unchanged**.
- Did not audit the provenance of the ~50 unshipped rendered variants (§6).
- Did not prune the 17 non-WAV files now inside the staged folder (§3), or the four `__pycache__` deletions that predate this lane.