# Voice staging defect — the shipped game is mute, and the fix creates a licence problem

**Lane:** read-only analysis. **Written:** 2026-10-04. **Owner of the fix:** not this lane.
**Files touched:** this file only. `AUDIO_SOURCES.md` and `.tools\audio\build_audio_sources.py`
were READ, never written; patches for them appear as diffs.

---

## 0. THE ANSWER THAT DECIDES EVERYTHING: **no staging rule exists in `Config\`**

**There is no `DirectoriesToAlwaysStageAsNonUFS`, no `RuntimeDependencies`, and no
`AdditionalNonAssetDirectoriesToCopy` anywhere in this project.** This is a real shipping
defect, not a one-line config fix that is already in place.

The prior lane did not read `Config\`, and flagged that as the cheapest way to falsify its
finding. It does not falsify it. It **confirms** it, and it turns out the project's own
documentation rests on the opposite assumption in three places.

### The two packaging sections, in full — these are the ONLY keys either one carries

`Config\DefaultEngine.ini:6-8`:

```ini
[/Script/UnrealEd.ProjectPackagingSettings]
BuildConfiguration=PPBC_Development
UsePakFile=True
```

`Config\DefaultGame.ini:8-10` (and **the file is 11 lines total**):

```ini
[/Script/UnrealEd.ProjectPackagingSettings]
bGenerateChunks=True
FullRebuild=True
```

`UsePakFile=True` at `DefaultEngine.ini:8` is what makes this a hard failure rather than a
soft one: loose files outside the pak are simply not there.

### The instrument, proven before the zero is trusted

Per §2.4 of `AGENTS.md`, a zero is only valid if the instrument is proved on a known-positive
control first. Same `Config\DefaultEngine.ini`, same run:

| Pattern | Result |
|---|---|
| `EditorStartupMap` | ✅ 3 hits — `:3 EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight` |
| `SupportedAgents` | ✅ 3 hits — `:895`, `:896`, `:897` |
| `DirectoriesToAlwaysStage` | **0** |
| `AdditionalNonAssetDirectoriesToCopy` | **0** |
| `RuntimeDependencies` | **0** |
| `DirectoriesToNeverStage` | **0** |

The instrument reads this file. The four staging keys are absent.

### Repo-wide sweep — the only two hits are unrelated plugins

Every `*.Build.cs`, `*.Target.cs`, `*.uplugin`, `*.uproject`, `*.ini` outside `_staging\`,
`Research\` and `Engine\`, scanned for the four tokens:

- `Plugins\DLSS\Source\ThirdParty\NGX\NGX.Build.cs` — NVIDIA DLSS, unrelated
- `Plugins\StreamlineCore\Source\ThirdParty\Streamline\Streamline.Build.cs` — unrelated

Neither is the game module and neither names `Audio/Voice`.

**`GrandpaNight.Build.cs` is 173 lines and contains no `RuntimeDependencies` at all.**
`GrandpaNight.Target.cs` is 28 lines, `GrandpaNightEditor.Target.cs` is 18 lines; neither
mentions staging. `NightWithGrandpa.uproject` has no staging field.

### The fix exists in this repo — as a comment, three times, never applied

`DirectoriesToAlwaysStageAsNonUFS` occurs in the entire source tree **only** as the
*proposed* remedy, in three comments:

- `Source\GrandpaNight\GNVoiceSubsystem.cpp:324` — `` // `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` in the packaging ``
- `Source\GrandpaNight\GNVoiceSubsystem.cpp:488` — `` //   UNVERIFIED: adding +DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice") ``
- `Source\GrandpaNight\GNSubtitleWidget.h:35` — `` //     +DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice") ``

Three engineers wrote down the one-line fix. Nobody applied it.

---

## 1. The staging path, established from source

### The manifest

`Source\GrandpaNight\GNVoiceSubsystem.cpp:327-328`:

```cpp
const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
const FString ManifestPath = BaseDir / TEXT("Audio/Voice/subtitles.json");
```

### The 44 WAVs

`Source\GrandpaNight\GNVoiceSubsystem.cpp:491-492` — the exact pattern, inside
`ResolveVoiceFile`:

```cpp
return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice") /
    (InLang == EGNAudioLanguage::English ? Line.FileEn : Line.FileRu);
```

So the resolved path is:

```
<FPaths::ProjectDir()>\Audio\Voice\<file_ru.wav | file_en.wav>
```

`FPaths::ProjectDir()` is the **project root**, not `Content\`. In this tree that is
`E:\GNight\Audio\Voice\grandpa_01_ru.wav`.

### Definitive answer: **outside `Content\`**

`Audio\Voice\` is a sibling of `Content\`, not a child. A cook only stages what is under
`Content\` (or whatever a staging rule names). Therefore:

- **Nothing stages these 44 files.** Not the editor, not a cook, not a Shipping build.
- They reach a friend's machine **only if the whole `Audio\` folder is copied alongside the
  exe by hand**, or if the entire project tree is shipped.

### Measured on disk

| Fact | Value |
|---|---|
| `Audio\Voice\*.wav` | **44** files, 9 960 616 B |
| `Audio\Voice\subtitles.json` | 200 lines, 22 entries × RU/EN (`:1` `[`, `:3` `"file": "ignat_01_ru.wav"`) |
| `*.wav` anywhere under `Content\` | **0** |
| Voice-named `.uasset` in `Content\` | **8** — all of them the Grandpa mesh/anim set (`GN_Grandpa.uasset`, `GN_Grandpa_v43.uasset`, `_Skeleton`, `_PhysicsAsset`, 4 × `_Anim_*`). **None is audio.** |
| `Content\` `.uasset` total | 642 |

**Zero of the 44 WAVs are in `Content\`. Confirmed.**

### The code admits it, in its own comment

`GNVoiceSubsystem.cpp:321-326` — quoted exactly:

> `// It does NOT make this work in a packaged build, and the comment that used`
> `// to say so was wrong: nothing stages this folder, so the path does not`
> `// exist next to the .exe and the whole voice system is silent. The fix is`
> `// `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` in the packaging`
> `// settings, which also covers this manifest. That is a Config change, owned`
> `// by another lane, and is not silently assumed here.`

And the test suite refuses to pretend otherwise —
`Source\GrandpaNight\Tests\GNSubtitleTests.cpp:71-74`:

> `// EditorContext only, deliberately not ClientContext: these tests read loose`
> `// files from the PROJECT directory, and nothing stages Audio/Voice into a pak`
> `// yet, so a packaged client would fail them for a packaging reason that is`
> `// already documented rather than for anything these tests actually check.`

### ⚠ A false premise is propagating through three documents

Both of these state that packaging **does** stage the whole folder. **It does not.**

`Audio\Voice\PACK_PROVENANCE.md:42` — the XTTS pack was moved out for this reason:

> `Archived **outside** `Audio/Voice/` on purpose: packaging stages that whole folder, and 13 MB of dead audio would ship.`

`README.md:1605-1606` — the same claim, in Russian:

> `` `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\` — «за пределами `Audio/Voice/``
> `намеренно, потому что пайплайн упаковки ставит всю папку, и 13 МБ мёртвого звука уехали бы`
> `в сборку».`

That premise is what makes this defect **worse than "silent"**, because it is the reason
`silero_backup/` was left behind. See §3.

---

## 2. What a cook actually stages — the complete negative

| Location | Staging directive | Verdict |
|---|---|---|
| `Config\DefaultEngine.ini:6-8` | none (2 keys) | ❌ |
| `Config\DefaultGame.ini:8-10` | none (2 keys) | ❌ |
| `Source\GrandpaNight\GrandpaNight.Build.cs` (173 lines) | no `RuntimeDependencies` | ❌ |
| `Source\GrandpaNight.Target.cs` (28 lines) | none | ❌ |
| `Source\GrandpaNightEditor.Target.cs` (18 lines) | none | ❌ |
| `NightWithGrandpa.uproject` | none | ❌ |
| all `Plugins\*.uplugin` | no `AdditionalNonAssetDirectoriesToCopy` | ❌ |

**Nothing stages `Audio\Voice\`.** The prior lane's finding stands, and the cheapest way to
falsify it does not work.

---

## 3. The licence exposure, quantified

### 3a. Contents and licence — CONFIRMED

`Audio\Voice\silero_backup\`:

- **44 files, all `.wav`, 10 747 144 B**, flat, no subdirectories, no sidecar files.
- **44 of 44 are git-tracked** (`git ls-files -- Audio/Voice/silero_backup` → 44).
- `Audio\Voice\*.wav` git-tracked: **88** (44 live + 44 backup).

**Primary source, fetched this pass:**
`https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE`

First line, verbatim:

> `Attribution-NonCommercial-ShareAlike 4.0 International`

So **CC BY-NC-SA 4.0 is genuinely correct** for them. `AUDIO_SOURCES.md:175` already records
this correctly, and adds a genuine nuance worth keeping: the silero README's badge says
"CC BY-NC 4.0" and its prose says "CC-NC-BY", while the LICENSE file says **SA** — so
NonCommercial is unambiguous and ShareAlike is what the operative file says.

**Is CC BY-NC-SA 4.0 correct for the 44 *shipped* lines? No — and the ledger says so.**
`AUDIO_SOURCES.md:174` and `PACK_PROVENANCE.md:13-16` record the live pack as
**VoxCPM2 / Apache-2.0**, 43 files, with the one exception of `grandpa_01_ru.wav`, which is
**procedural**, not a TTS render (the "Тс-с-с" hush). So there is no licence defect in the
audio that actually plays. The exposure is entirely the *unused* folder sitting inside the
folder the project stages.

### 3b. ⛔ The zero-licence-file finding — new, and it is a violation on its face

`Get-ChildItem E:\GNight\Audio -Recurse -Include LICENSE*,LICENCE*,COPYING*,NOTICE*` →
**zero files. Not one licence text exists anywhere under `Audio\`.**

CC BY-NC-SA 4.0 §3(a)(1)(C) requires the licensor's notice referring to the Public Licence,
and §3(a)(1)(A) requires identification of the creator. **Neither can be satisfied from a
build that contains 44 CC BY-NC-SA files and no attribution and no licence text.** If those
files ever ship, the distribution is non-compliant on its face, before ShareAlike is even
reached.

### 3c. ⚠ Does ShareAlike actually attach to a game? **Yes — and the licence says so explicitly.**

This is the part that is easy to get wrong. ShareAlike (§3(b)) is conditioned on sharing
**Adapted Material**. Naively, shipping unmodified WAVs beside a game is a plain §2(a)(1)
"reproduce and Share", carrying attribution but not ShareAlike.

**But §1(a) specifically overrides that for sound recordings.** Verbatim from the licence:

> `a. Adapted Material means material subject to Copyright and Similar`
> `   Rights that is derived from or based upon the Licensed Material`
> `   and in which the Licensed Material is translated, altered,`
> `   arranged, transformed, or otherwise modified in a manner requiring`
> `   permission under the Copyright and Similar Rights held by the`
> `   Licensor. For purposes of this Public License, where the Licensed`
> `   Material is a musical work, performance, or sound recording,`
> `   Adapted Material is always produced where the Licensed Material is`
> `   synched in timed relation with a moving image.`

A sound recording "synched in timed relation with a moving image" **is a video game, by
definition.** So if a `silero_backup` WAV is staged into the build as playable audio, it is
Adapted Material, and §3(b) attaches:

> `b. ShareAlike.`
> `  In addition to the conditions in Section 3(a), if You Share`
> `  Adapted Material You produce, the following conditions also apply.`
> `    1. The Adapter's License You apply must be a Creative Commons`
> `       license with the same License Elements, this version or`
> `       later, or a BY-NC-SA Compatible License.`

Combined with §2(a)(1) ("for NonCommercial purposes only") and §1(j)/§6(a) ("your rights
terminate automatically" on non-compliance), the obligations if those files ship are:

1. **ShareAlike on the Adapted Material** — a game containing CC BY-NC-SA audio must be
   released under CC BY-NC-SA 4.0 or a compatible licence. That is incompatible with any
   commercial or closed release, and it is a viral obligation on the *whole work*.
2. **NonCommercial only** — no sale, no paid distribution, no monetisation.
3. **Attribution** — creator, licence notice, licence hyperlink, change notice (§3(a)(1)).
4. **Licence text or URI** — §3(a)(1)(C).

For a project distributed to friends at no charge, (2) is satisfied by luck. **(1) is not
avoidable if the files ship**, and (3)/(4) are currently impossible because no licence file
exists in the tree.

### 3d. 🚨 THE COUPLING — fixing the mute bug *creates* the licence exposure

This is the finding that matters most, and it is not in the prior lane's brief.

The obvious fix for §1 is the one the source comments already name:

```ini
+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")
```

**`DirectoriesToAlwaysStageAsNonUFS` stages subdirectories recursively.** Applying it as
written stages `Audio\Voice\silero_backup\` too — **44 CC BY-NC-SA 4.0 files, 10.7 MB,
with no attribution and no licence text** — into a build that currently ships none of them.

So the mute fix and the licence exposure are **the same commit**. Any lane that applies the
staging line without moving `silero_backup/` out first has made the project's legal position
strictly worse while making the game louder.

`PACK_PROVENANCE.md:43` confirms the folder is genuinely unused, so moving it costs nothing:

> `` `Audio/Voice/silero_backup/` | **A third pack, and the oldest.** The 6 render references every TTS was cut against. | CC BY-NC-SA 4.0 | **Not** a backup of the shipped pack. Verified: 0 of 44 files byte-identical to either the XTTS baseline or VoxCPM2. Untouched by the swap. |`

### 3e. ⛔ CORRECTION to the brief: the licence IS documented — in both files

The brief states the pack is "Not mentioned in `README.md` or `AUDIO_SOURCES.md`". **That is
false.** It is recorded in both, and `README.md` is unusually honest about it:

`README.md:1610-1612`:

> `**Что остаётся в статусе «не чисто»:** `Audio\Voice\silero_backup\` — третий, самый старый`
> `пакет, **CC BY-NC-SA 4.0** (атрибуция + share-alike) и ни одного файла, байт-в-байт`
> `совпадающего с XTTS или VoxCPM2. Он не играет; решение по нему не принято.`

("What remains in a 'not clean' status: … a third, oldest pack, CC BY-NC-SA 4.0
(attribution + share-alike) … It does not play; no decision has been made about it.")

Also `README.md:866` (outcome row 7) and `README.md:1678-1679`, and `AUDIO_SOURCES.md:175`.

So the **documentation is correct and the defect is that nobody acted on it** — which is a
different and smaller failure than "undocumented". The genuine documentation gap is
narrower and I state it precisely in §5: `README.md` never says the folder must be kept out
of the staged build, and `README.md` §2 never says the voice must be staged at all.

---

## 4. The `XTTS` string in `Rain_Bed_Medium.uasset` — verdict CONFIRMED, mechanism REFUTED

**The prior lane's conclusion is right. Its stated reason is wrong.**

### The string is real, and the instrument is proved

`E:\GNight\Content\Audio\SFX\Rain_Bed_Medium.uasset`, 443 453 B, read as bytes and searched
byte-wise:

| Needle | Count | Offsets |
|---|---|---|
| `XTTS` | **1** | 368028 |
| `SoundWave` | 3 | 1143, 4902, 4987 |
| `Rain_Bed` | 7 | 172, 1037, 1119, 4916, 4952, 5075, 5678 |
| `RIFF` | 1 | 6420 |
| `xtts` (lowercase) | 0 | — |
| UTF-16LE `XTTS` | 0 | — |

The scan reads this file. `XTTS` is present once, as 4 raw ASCII bytes.

### ⛔ It is NOT inside compressed data — it is uncompressed PCM

The 64 bytes before the hit and the 64 from the hit:

```
98 a0 a3 a4 a5 a4 b9 bb ba b9 b9 b8 b5 b3 b2 b6 b8 bc bf c1 c2 c1 c2 c2
c1 c1 c0 c2 c1 be b8 b4 b1 b0 af ae ab aa a9 a8 a8 a9 a7 a5 a4 a2 9f 9d
8e 7a 71 6f 6e 6e 6b 67 62 61 60 61 60 60 5c 5b
        58 54 54 53 52 51 52 51 4f 4c 4a 4a 4d 4d 4f 4d 4b 45 42 4c 4c
4a 49 49 4b 4d 50 56 62 66 6e 6f 72 74 7f 91 95 98 9b 9e a0 a4 a6 a8 a8
a7 aa ab ad ad ac ac ac ae b2 b6 b8 b7 b5 b2 b0 b1 b3 b5
```

Rendered: `...zqonnkgba`a``\[XTTSRQRQOLJJMMOMKEBLLJIIKMPVbfnort.....`

That is a **smooth, monotonically varying numeric ramp** — descending to a trough around
`0x45`–`0x49` and climbing back — with no `0x00` bytes anywhere in 128. Compressed data does
not behave like this; this is an **audio sample stream**, specifically a low-amplitude
trough in an 8-bit PCM waveform. The four bytes `0x58 0x54 0x54 0x53` are four consecutive
**samples** that happen to fall in the printable-ASCII range, and their neighbours
(`R Q R Q O L J J M M`) are equally printable.

So: **not provenance, agreed — but the reason is "coincidental PCM sample bytes", not
"a phantom inside compressed data".** Recording it as "compressed" would be a false claim
that a later reader could act on (e.g. by concluding the asset stores metadata), and it
would misattribute the evidence.

**Control:** arbitrary uppercase 4-letter strings in the same file give `QWER` 0, `ASDF` 0,
`ZKQR` 0, `JHTQ` 0, `VQZT` 0, `PLMK` 0, `XKCD` 0, `QWUI` 0, and `WXYZ` **2** (offsets 1882,
2099). `XTTS` at 1 hit is unremarkable against a 443 KB waveform, and `WXYZ` hitting twice
is the direct demonstration that single 4-letter hits in this file carry no signal.

---

## 5. The exact fix, as diffs

### ⛔ First: option (b) as stated in the brief is not viable, and the reason is structural

The brief offers "(b) an import step that copies the 44 WAVs into `Content\`". **Copying is not
enough, and importing as `SoundWave` would not be read.** The voice path does not use
`USoundWave` assets at all — it hand-parses RIFF and streams through a procedural wave:

- `GNVoiceSubsystem.cpp:2` — `// Streams WAVs from disk via USoundWaveProcedural, drives subtitles.`
- `GNVoiceSubsystem.cpp:73` — `bool ParseWav(const TArray<uint8>& Bytes, TArray<uint8>& OutPcm, int32& OutRate, FString* OutError)` — a hand-rolled RIFF walk
- `GNVoiceSubsystem.cpp:454` — `if (!FFileHelper::LoadFileToArray(Bytes, *WavPath))` — reads **loose bytes off disk**
- `GNVoiceSubsystem.cpp:463` — `return ParseWav(Bytes, OutPcm, OutSampleRate, OutError);`
- `GNVoiceSubsystem.cpp:569` — `ActiveWave = NewObject<USoundWaveProcedural>(GetTransientPackage());`
- `GNVoiceSubsystem.cpp:576` — `ActiveWave->QueueAudio(Pcm.GetData(), Pcm.Num());`

A `USoundWave` in `Content\` would be an asset this code never looks at; it would go on
calling `LoadFileToArray` against a path that does not exist. **Option (b) is a rewrite of
the load path, not a file copy.** It also inherits `:144`'s mono-only constraint
(`USoundWaveProcedural::NumChannels` is hardcoded 1). I flag it rather than write a diff for
it, because it is not the cheap fix it appears to be.

### ✅ Recommended: (a) stage loose files — but pair it with moving `silero_backup/`

**Step 1 — move the CC BY-NC-SA pack out of the staged folder, to the sibling the project
already uses for exactly this purpose.** The XTTS pack was moved to
`Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\`; put this one beside it.

```
E:\GNight\Audio\Voice\silero_backup\grandma_01_en.wav
  → E:\GNight\Audio\Voice_Upgrade\_archive_silero_ccbyncsa4\grandma_01_en.wav
```

×44. Then `git rm --cached` the old paths so the repo stops tracking them.

*Why this is safe:* `PACK_PROVENANCE.md:43` records 0 of 44 files byte-identical to either
shipped pack, and the manifest at `subtitles.json:3` names only `ignat_01_ru.wav`-style
`{speaker}_{nn}_{ru|en}.wav` files that resolve inside `Audio\Voice\` directly. Nothing in
`ResolveVoiceFile` can reach a subdirectory. Zero code change. This uses the project's own
precedent.

**Step 2 — add the staging rule.** `Config\DefaultEngine.ini`, insert after `:8`
(`UsePakFile=True`), inside the existing `[/Script/UnrealEd.ProjectPackagingSettings]`
section that begins at `:6`:

```diff
--- a/Config/DefaultEngine.ini
+++ b/Config/DefaultEngine.ini
@@ -6,6 +6,14 @@
 [/Script/UnrealEd.ProjectPackagingSettings]
 BuildConfiguration=PPBC_Development
 UsePakFile=True
+
+; --- VOICE: the 44 RU/EN lines are loose files, NOT assets ------------------
+; UGNVoiceSubsystem::ResolveVoiceFile (GNVoiceSubsystem.cpp:491-492) resolves every
+; line to <ProjectDir>/Audio/Voice/<file>, and LoadVoiceManifest (:327-328) reads
+; <ProjectDir>/Audio/Voice/subtitles.json. Audio\Voice\ is a SIBLING of Content\, so
+; no cook stages it and a packaged game resolves nothing -> every voice line is
+; silent. StageNonUFS (not StageAsUFS) because the loader reads these with
+; FFileHelper::LoadFileToArray off the real filesystem, not through the pak reader.
+; This folder must contain the 44 WAVs, subtitles.json and nothing else: the
+; CC BY-NC-SA 4.0 pack (Audio\Voice\silero_backup\) was moved to
+; Audio\Voice_Upgrade\_archive_silero_ccbyncsa4\ on 2026-10-04 for exactly this
+; reason. Do not put it back. See Research\voice_staging_defect_2026-10-04.md §3.
++DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")
```

**Why `AsNonUFS` and not plain `DirectoriesToAlwaysStage`:** the loader uses
`FFileHelper::LoadFileToArray` (`GNVoiceSubsystem.cpp:454`) and `LoadFileToString`
(`:332`), which go through the platform file layer and need real files on disk.
`…AsNonUFS` is the variant that guarantees that.

**Why this is the lowest-risk option for a friends-only build:** it is **config-only, zero
code, zero assets, zero rebuild of content.** Nothing in `Source\` changes, so no `.Build.cs`
edit, no recompile, no re-cook of 642 `.uasset`, no risk to the 184-test suite. It stages
9.96 MB of already-validated PCM that the editor already plays correctly today.

### Alternative if `Config\` stays owned elsewhere — a `RuntimeDependencies` block

`Config\` is not this lane's to write. The equivalent in `GrandpaNight.Build.cs`, inserted
before the closing `}` at `:173`, after `PublicIncludePaths.Add("GrandpaNight");` at `:32`:

```diff
--- a/Source/GrandpaNight/GrandpaNight.Build.cs
+++ b/Source/GrandpaNight/GrandpaNight.Build.cs
@@ -30,6 +30,26 @@ public class GrandpaNight : ModuleRules
 
         PublicIncludePaths.Add("GrandpaNight");
 
+        // --- VOICE: stage the 44 RU/EN lines ---------------------------------
+        // UGNVoiceSubsystem::ResolveVoiceFile (GNVoiceSubsystem.cpp:491-492) resolves
+        // every line to <ProjectDir>/Audio/Voice/<file> and LoadVoiceManifest (:327-328)
+        // reads <ProjectDir>/Audio/Voice/subtitles.json. Audio\Voice\ is a SIBLING of
+        // Content\, so no cook stages it and a packaged game is mute. RuntimeDependencies
+        // with StageDirectory is the build-side equivalent of
+        // +DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice").
+        //
+        // $(ProjectDir) is the rule that makes this correct: it is the same value
+        // FPaths::ProjectDir() resolves to at runtime, which is what the loader
+        // concatenates onto. Hardcoding "Audio/Voice" instead would be relative to the
+        // module directory (Source\GrandpaNight\), which is NOT the project root.
+        //
+        // SourceFiles rather than a directory glob, so that adding an unrelated file to
+        // Audio\Voice\ can never silently add it to the build. Must be kept in step with
+        // Audio\Voice\subtitles.json — the manifest is what the loader reads first and it
+        // is not optional.
+        RuntimeDependencies.Add("$(ProjectDir)/Audio/Voice/subtitles.json",
+            StageDirectory:"$(ProjectDir)/Audio/Voice");
+        foreach (string VoiceWav in System.IO.Directory.GetFiles("$(ProjectDir)/Audio/Voice", "*.wav"))
+        {
+            RuntimeDependencies.Add(VoiceWav, StageDirectory:"$(ProjectDir)/Audio/Voice");
+        }
+
         PrivateDependencyModuleNames.AddRange(new string[]
```

⚠ **This option is riskier than the ini and I do not recommend it as first choice.** Three
reasons, stated rather than hidden: it requires a full C++ rebuild to take effect; the
`foreach` glob has no cross-module ordering guarantee worth relying on; and it puts a
licensing-relevant packaging decision inside a file that is under a standing "extend, never
break" rule for the gameplay module. It also duplicates logic that belongs in one place —
if both this and the ini land, the files are staged twice. **Pick one. The ini is the
better place for a packaging decision.**

### ✅ The `.gitignore` question the brief asked — answered

> ⛔ *would the WAVs be committed, and is that wanted?*

**This question is moot under the recommended fix, and the answer under option (b) is
"yes, unavoidably".** Measured:

- `.gitignore:120` is `!Content/**/*.png` — a **PNG-only** escape. There is **no** `*.wav`
  blanket anywhere.
- The only `.wav` rules are directory-scoped and all outside `Content\`:
  `.gitignore:77` `Audio/Rendered/*.wav`, `:78` `Audio/Rendered/**/*.wav`,
  `:85` `Audio/REAPER/**/*.wav`, `:86` `Audio/REAPER/**/*.flac`.
- `.gitignore:89` `Audio/QUARANTINE_NONSHIPPABLE/`.

So a WAV placed under `Content\` is matched by **no ignore rule** and **would be tracked** —
adding ~9.96 MB of binary to a repo whose `.gitignore:75` already calls out "~740 MB of
16-bit/48k WAV" as a thing it is trying to keep out. Whether that is *wanted* is a judgement
for the owner, but it is not a default that would surprise anyone quietly: the WAVs would be
committed.

**It is also not necessary.** The recommended fix stages the files from where they already
live, so the repo's tracked-file set does not change at all.

### Bonus, and it is nearly free

If the pack is ever wanted in the build for provenance's sake, the compliant form is a
`LICENSES/` folder with the CC text plus an attribution line — **not** the audio. That
satisfies §3(a) without creating Adapted Material. **Not required by the recommended fix,
because the recommended fix removes the files from the build entirely.**

---

## 6. The ledger gap — confirmed, and larger than stated

**"51 rows" — CONFIRMED exactly.** `E:\GNight\Audio\audio_audit.json` (27 213 B):

- `file_count` = **51**
- `files[]` = **51** entries
- `total_bytes` = 400 480 885
- Composition: `Voice` **44**, `QUARANTINE_NONSHIPPABLE` **4**, `Raw` **3**

`AUDIO_SOURCES.md` itself is **511 lines** with **12 tables** (header rows measured at
`:33`, `:111`, `:143`, `:154`, `:170`, `:203`, `:289`, `:327`, `:401`, `:434`, `:493`) — its
main licence table at `:170-178` has **7 data rows**; the 51 is the machine-readable row
count, and `build_audio_sources.py:351` prints it as `rows={total}`.

**480 `.wav`/`.flac` on disk** under `Audio\`, measured by `Get-ChildItem -Recurse`. So
**480 − 51 = 429 unclassified. CONFIRMED.**

### ⚠ And the 51 rows omit the audio that actually ships

This is the expansion. The 51 rows cover `Audio\Voice\`, quarantine and raw. They contain
**zero rows** for the two folders that produce the **61 clips imported into `Content\` and
played every night**:

| Folder | `.wav` on disk | In the ledger? | Ships? |
|---|---|---|---|
| `Audio\Generated\` | 49 (+19 +19) | ❌ **no rows** | ✅ 49 in `Content\Audio\SFX\` |
| `Audio\Music\` | 12 (+12) | ❌ **no rows** | ✅ 12 in `Content\Audio\Music\` |

Measured `Content\Audio\`: `SFX` **49**, `Music` **12**, `Reverb` 9, `MetaSound` 4,
`Attenuation` 4.

So the provenance ledger's coverage is not "51 of 480". It is **51 rows for a 480-file
tree, of which the 61 files that actually reach the player have no recorded licence basis
at all** — and the project's own zero-purchase rule (`AUDIO_SOURCES.md:14-15`) says every
asset must be CC0 / public domain / self-recorded / procedurally generated *or it does not
ship*. A rule with no ledger rows behind two thirds of the shipping audio is a rule that
cannot be enforced.

### ⚠ `--force` — mechanism confirmed, the "326 of 511" figure UNVERIFIED

I did not run the generator (read-only lane). From source:

- `build_audio_sources.py:345` — `text = header + body + footer`
- `build_audio_sources.py:355` — `if args.out.exists() and not args.force:`
- `build_audio_sources.py:362` — `print(f"REFUSING to overwrite {args.out}", file=sys.stderr)`
- `build_audio_sources.py:375` — `args.out.write_text(text, encoding="utf-8", newline="\n")`
- `build_audio_sources.py:341-343` — the emitted footer: `*Generated by ... Regenerate rather than hand-edit.*`

**Mechanism confirmed:** `--force` replaces the whole 511-line file with three generated
parts. The current file has 12 tables and hand-authored prose sections that `header + body +
footer` cannot reproduce. The refusal at `:355-362` is what has been preventing this.

**The specific figure "326 of 511 lines" is `UNVERIFIED`** — establishing it requires running
`--check` and diffing, which this lane may not do. `AGENTS.md` §4.1 already records the same
residual independently: *"`--force` is **LOSSY** — it emits the 51-row skeleton and would
delete the hand-authored corrections, the audibility section and the addendum."* The
"51-row skeleton" half of that is confirmed by `file_count = 51`. **Treat `--force` as
destructive; edit `AUDIO_SOURCES.md` by hand.**

*No diff offered for `AUDIO_SOURCES.md` or the generator — both are owned by another lane,
and the §6 remedy is a documentation decision (add ~61 rows, or state that the ledger is
voice-only) rather than a patch this lane should propose blind.*

---

## 7. The README correction — diff only, `README.md` is owned elsewhere

Inserted into §2 "Запуск и сборка", immediately after the Shipping-build block that ends at
`README.md:1072`, before the `:1074` ⚠ paragraph. In the file's existing Russian.

```diff
--- a/README.md
+++ b/README.md
@@ -1070,6 +1070,32 @@
 & "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" GrandpaNight Win64 Shipping -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
 ```
 
+### 🔇 Если в собранной игре нет голоса — это не баг движка, а непростейённая папка
+
+**44 озвученные реплики лежат НЕ в `Content\`, а в `Audio\Voice\`** — рядом с `Content\`,
+а не внутри. Каталог Cook не ставит то, что не лежит под `Content\`, поэтому в
+**готовой (упакованной) сборке голос молчит целиком**: 44 WAV и `subtitles.json` просто
+не существуют рядом с `.exe`. В редакторе и в PIE всё работает — поэтому баг и не видно.
+
+Код это признаёт прямо: `GNVoiceSubsystem.cpp:321-326` — *«nothing stages this folder, so
+the path does not exist next to the .exe and the whole voice system is silent»*.
+
+**Что делать (одно из двух):**
+
+1. **Собрать как есть, но отдать папку рядом с игрой.** Скопируйте `Audio\Voice\` в
+   корень собранной игры (рядом с `.exe`). Голос заработает. ⚠ Это та схема, которой
+   пользовался проект: `FPaths::ProjectDir()` укажет на папку с `.exe`.
+2. **Починить навсегда** — одна строка в `Config\DefaultEngine.ini`, в секцию
+   `[/Script/UnrealEd.ProjectPackagingSettings]` (начинается со строки 6):
+   `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")`
+
+⛔ **И не кладите в `Audio\Voice\` ничего, кроме 44 WAV и `subtitles.json`.** Папка
+ставится в сборку **целиком, вместе с подпапками**. `Audio\Voice\silero_backup\` — это
+третий, самый старый пакет, **CC BY-NC-SA 4.0** (атрибуция + **share-alike** +
+non-commercial). Он не играет: 0 из 44 его файлов байт-в-байт совпадают с XTTS или
+VoxCPM2 (`Audio\Voice\PACK_PROVENANCE.md:43`). По лицензии §1(a) звукозапись,
+синхронизированная с движущимся изображением, **всегда** считается Adapted Material —
+то есть если он попадёт в сборку как игровой звук, на игру распространится
+**ShareAlike**, и её придётся отдавать под CC BY-NC-SA 4.0. На 2026-10-04 эта папка
+переехала в `Audio\Voice_Upgrade\_archive_silero_ccbyncsa4\`; **не возвращайте её
+обратно**. Лицензионный текст CC BY-NC-SA 4.0 — первая строка
+`https://raw.githubusercontent.com/snakers4/silero-models/master/LICENSE`.
+Подробности: `Research\voice_staging_defect_2026-10-04.md` §3.
+
+⛔ **Поправка к §6.7 на 2026-10-04.** Утверждения «пайплайн упаковки ставит всю папку
+`Audio/Voice/`» (в `README.md:1605-1606` и `Audio\Voice\PACK_PROVENANCE.md:42`) —
+**неверно**: строки `DirectoriesToAlwaysStageAsNonUFS` в `Config\` нет, `Build.cs` её не
+содержит, и до правки 2026-10-04 папка **не ставилась в сборку вообще**. Именно поэтому
+мёртвый XTTS-пак и уехал в `Audio\Voice_Upgrade\`, а `silero_backup\` остался внутри —
+и остался бы внутри собранной игры, если бы staging уже существовал.
+
 ⚠ **Проверено 30.09 — этот путь даёт настоящий исполняемый файл, а не только линковку модуля.**
 `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **180 350 976 Б**, mtime **30.09 02:09:47**;
 лог `_staging\build_shipping9.log` (38 строк, живой): `Link [x64]
```

**Note on the wording.** Option 1 above is honest and I recommend it for a friends-only
build: it needs no config change, no rebuild and no re-cook, and it is what makes the bug
invisible today. It is also the option that drags `silero_backup\` along — which is exactly
why the ⛔ paragraph about keeping that folder out has to sit immediately next to it and not
in a licence appendix nobody reads.

---

## 8. UNVERIFIED register

| Claim | Status |
|---|---|
| A staged/packaged build resolves `FPaths::ProjectDir()` to the staged game dir | **`UNVERIFIED`** — needs a packaged run. `GNVoiceSubsystem.cpp:486-490` marks the same thing `UNVERIFIED` for the same reason: *"A header-only check cannot confirm it; only a packaged run can."* Not re-derived here. |
| Option 1 (`Audio\Voice\` copied next to the `.exe`) actually produces audible voice | **`UNVERIFIED`** — same reason. It follows from §1's path pattern, but the `ProjectDir()` leg is the unproven half. |
| `--force` deletes exactly 326 of 511 lines | **`UNVERIFIED`** — needs `--check` + diff; generator not run. Mechanism confirmed at `:345`/`:355`/`:375`. |
| `Engine/` source for `DirectoriesToAlwaysStageAsNonUFS` recursion semantics | **`UNVERIFIED`** — engine source is not on this machine, same gap `AGENTS.md` §2.4 records. The recursive behaviour is standard and documented by Epic, but I did not read the engine's own `ProjectPackagingSettings.cpp`. |
| `GDD.md:215-216`, `GDD.md:225-227` cutscene contradictions | out of scope, untouched |
| Whether 61 shipping SFX/Music clips are licence-clear | **`UNVERIFIED`** — §6 shows the ledger has no rows for them; I did not audit their provenance. That is the next lane's job. |

---

## 9. What I did not do

- Did not build, run tests, or open the editor.
- Did not write any file except this one. `AUDIO_SOURCES.md` and
  `.tools\audio\build_audio_sources.py` were read only; every proposed change to them is a
  diff or is explicitly declined in §6.
- Did not run the generator, not even `--check`.
- Did not audit the provenance of the 61 clips that ship in `Content\Audio\` — flagged in §6
  and §8 as the highest-value unmeasured item this lane found.