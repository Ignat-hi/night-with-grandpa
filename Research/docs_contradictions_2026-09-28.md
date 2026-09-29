# Documentation contradictions register — 2026-09-28

**Lane W10 · documentation-truth · read-only on every file except this one.**
No editor, no UBT, no MCP `:8000`, no `Config/`, no `git commit`.

## Method and scope

**Audited (12 files):** `AGENTS.md`, `README.md`, `BUILD_REPORT.md`, and the nine
files in `docs/topic/`.

**Ground truth established by direct command**, not by trusting any prior report:

| Fact | How it was established |
|---|---|
| All four levels exist | `Get-ChildItem E:\GNight\Content -Recurse -Filter *.umap` |
| 122 audio `.uasset` in `Content/` | `Get-ChildItem E:\GNight\Content\Audio{,Lossy} -Recurse -Filter *.uasset` |
| C++ does call `Play()` | `Select-String` over `Source/GrandpaNight\*.cpp` |
| Engine is 5.8.3 / CL 58210709 | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version` |
| Live DLL size | `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` |
| Navmesh agent authored at 44/192 | `Config/DefaultEngine.ini:777-778` |
| Dead config keys | `Select-String` over `Engine/Source/Runtime/**.h` |
| `SPEAKER_Count = 8` | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` |
| Active voice pack | `Audio/Voice/PACK_PROVENANCE.md`, `Audio/Voice_Upgrade/_comparison.json` |

**The engine is NOT at `E:\GNight\Engine`.** `AGENTS.md:106-121` and several topic
files cite `Engine/Source/...` paths that are only resolvable if you know the real
root is `C:\Users\Ignat\UE5.8\UE_5.8`. This is a navigation hazard, not a defect,
but it is why `AGENTS.md §4` could go stale unnoticed: nobody re-ran the engine grep.

**Four of the ten briefed checks did not survive verification.** Items 5, 8, and
parts of 6 and 9 are recorded below as *premise refutations*, not findings. See
"Premises that did not survive verification" at the end.

---

## Findings

### F-01 · Levels — all four exist

- **Doc + line:** `AGENTS.md:197`
- **Quoted claim:** `| Levels | **2 of 4.** `L_TowerNight` and `L_HomeDawn` do not exist as `.umap` at all. Geometry for both is written (31 `.obj`) |`
- **Contradicting fact:**

  ```
  Get-ChildItem E:\GNight\Content -Recurse -Filter *.umap
  L_FactoryNight.umap   342988  28.09.2026  6:16:50
  L_HomeDawn.umap       104990  28.09.2026 13:31:15
  L_ParkNight.umap      191663  28.09.2026 12:22:49
  L_TowerNight.umap     111511  28.09.2026 13:25:31
  ```

  Both named levels were saved on 2026-09-28, 7.2 and 7.3 hours *after* this
  document was written (`AGENTS.md` mtime 08:1x). Corroborated independently by
  `Research/eyes_gate_2026-09-28.md:32-34`.
- **Severity:** **WRONG**
- **Exact corrected sentence:** `| Levels | **4 of 4 exist.** `L_TowerNight` (111,511 B, 09-28 13:25) and `L_HomeDawn` (104,990 B, 09-28 13:31) were both built on 2026-09-28. Capture state is uneven: `L_HomeDawn` has zero captures, `L_TowerNight` has one unusable one |`

---

### F-02 · `BUILD_REPORT.md` — same stale levels claim, second location

- **Doc + line:** `BUILD_REPORT.md:563` and `BUILD_REPORT.md:564`
- **Quoted claim:** `| `L_TowerNight` | ? **does not exist** | ? **12** `.obj` in `_staging/geo/out/` | Geometry done, level not built. |` (and the same for `L_HomeDawn`)
- **Contradicting fact:** same listing as F-01. Both `.umap` files exist and are
  larger than a stub — 111,511 B and 104,990 B respectively.
- **Severity:** **WRONG**
- **Exact corrected sentences:**
  - `| `L_TowerNight` | **exists** | `Content/GrandpaNight/Maps/L_TowerNight.umap`, 111,511 B, saved 09-28 13:25:31 | Level built. One capture exists (`tower_overview`, 09-28 16:22) and it is overlay-contaminated. |`
  - `| `L_HomeDawn` | **exists** | `Content/GrandpaNight/Maps/L_HomeDawn.umap`, 104,990 B, saved 09-28 13:31:15 | Level built. **Zero captures** — its art has never been looked at. |`

---

### F-03 · Audio in `Content/` — "Zero" is wrong twice over

- **Doc + line:** `AGENTS.md:199`
- **Quoted claim:** `| Audio in `Content/` | **Zero.** 49 SFX + 12 music + 44 voice files on disk, nothing imported, and the C++ makes **zero** sound-playback calls |`
- **Contradicting fact — three separate errors in one row:**

  1. **Not zero. 122 audio `.uasset` are imported.**
     ```
     Content\Audio          -> 61  (SFX 49, Music 12)
     Content\Audio_Lossy    -> 61  (SFX 49, Music 12)
     Content (all .uasset)  -> 225
     ```
     The 61 files in `Content\Audio_Lossy` mirror the 61 in `Content\Audio` — a
     second lossy-import set, which the row does not mention at all.
  2. **The C++ does make sound-playback calls.**
     `Source/GrandpaNight/GNAudioDirector.cpp:1633` `Component.Play(0.0f);`
     `Source/GrandpaNight/GNAudioDirector.cpp:1625` `Component.FadeIn(FadeSeconds, …)`
     `Source/GrandpaNight/GNVoiceSubsystem.cpp:586` `Comp->Play(0.0f);`
     (`GNAudioDirector.cpp:1576` and `GNVoiceSubsystem.cpp:582` also call
     `SetSound(...)`.)
  3. **What *is* still true:** zero *voice* `.uasset` in `Content/`. The 43 voice
     WAVs are still streamed from disk, and `Content\Audio\SFX` has no
     `Footstep_StandingWater_*` entry (see F-05).
- **Severity:** **WRONG**
- **Exact corrected sentence:** `| Audio in `Content/` | **122 audio `.uasset` imported** — 49 SFX + 12 music in `Content\Audio\`, mirrored 1:1 in `Content\Audio_Lossy\`. Voice is the only un-imported lane: 43 WAVs still stream from disk. The C++ **does** play audio (`GNAudioDirector.cpp:1633`, `GNVoiceSubsystem.cpp:586` both call `Play()`) |`

---

### F-04 · `known-false-claims.md` §15 — same false claim, presented as settled

- **Doc + line:** `docs/topic/known-false-claims.md:267`
- **Quoted claim:** `**Nothing is imported, and the C++ makes zero sound-playback calls.** A grep for …`
- **Contradicting fact:** 122 audio `.uasset` in `Content/`; `GNAudioDirector.cpp:1633`
  and `GNVoiceSubsystem.cpp:586` both call `Play(0.0f)`. (F-03.)
- **Severity:** **WRONG**
- **Note:** this is the most damaging placement in the register. `known-false-claims.md`
  is the file the project designates as *"read before citing anything that sounds
  authoritative."* A false retraction there propagates harder than a false status
  row, because a reader arriving at it has already been told to trust it.
- **Exact corrected sentence:** `**122 audio `.uasset` are imported** (49 SFX + 12 music, in `Content\Audio\` and mirrored in `Content\Audio_Lossy\`), and **the C++ does make sound-playback calls** — `GNAudioDirector.cpp:1633` and `GNVoiceSubsystem.cpp:586` each call `Play(0.0f)`. What is genuinely un-imported is the **voice** lane only: 43 WAVs still stream from disk via `GNVoiceSubsystem`.`

---

### F-05 · `GNAudioDirector.h` StandingWater comment vs. disk — half wrong, half right

- **Doc + line:** `Source/GrandpaNight/GNAudioDirector.h:283-289` (code comment)
- **Quoted claim:** `? NO StandingWater FILE SET EXISTS. Audio/Generated/MANIFEST.md §7 lists WetAsphalt, WoodPlank and StandingWater as still missing, and the 18 footsteps on disk cover exactly 3 surfaces.`
- **Contradicting fact:**

  ```
  Get-ChildItem E:\GNight\Audio -Recurse -Filter "Footstep_*.wav"
    -> 24 files, 4 surfaces x 6 variants:
       Footstep_Gravel_01..06
       Footstep_MetalGrate_01..06
       Footstep_StandingWater_01..06   <-- these exist
       Footstep_WetConcrete_01..06
  ```

  `Audio/Generated/SFX_Batch2/Footstep_StandingWater_01..06.wav`, 61–73 KB each.
  So **6 StandingWater files exist**, and the count is **24 across 4 surfaces**,
  not 18 across 3.
- **The claim is nonetheless half right, and this matters:** none of the six are
  imported. `Get-ChildItem E:\GNight\Content\Audio\SFX\*.uasset` lists 49 assets
  including `Footstep_Gravel_01..06`, `Footstep_MetalGrate_01..06` and
  `Footstep_WetConcrete_01..06` — and **no** `Footstep_StandingWater_*`. The
  runtime gap the comment describes is real; its stated reason is false.
- `Audio/Generated/MANIFEST.md:211` carries the same stale figures
  (`18 of the required set`, `3 surfaces x 6 variants`, `StandingWater` missing).
- **Severity:** **WRONG** (the disk facts; the *conclusion* survives)
- **Exact corrected text for `GNAudioDirector.h:283-289`:**
  `/** A StandingWater file set EXISTS on disk - 6 variants, 01..06, generated`
  ` * 2026-09-28 in Audio/Generated/SFX_Batch2/ (audio_code_audit_2026-09-28.md:76).`
  ` * It has NOT been imported: Content/Audio/SFX has no Footstep_StandingWater_*`
  ` * asset, so the 24 footsteps on disk are 18 imported across 3 surfaces. This`
  ` * flag therefore still does NOT switch to a different file: it applies the`
  ` * documented wet transform to the WetConcrete set and PlaySurfaceStep logs the`
  ` * substitution, so the import gap stays visible instead of being papered over.`
  ` * MANIFEST.md:211 is stale - it still says 18 files / 3 surfaces. */`
- **Exact corrected sentence for `MANIFEST.md:211`:** `**The footstep matrix is 24 of the required set** (4 surfaces x 6 variants: Gravel, MetalGrate, StandingWater, WetConcrete), and 18 of those are imported. The plan wants 5 surfaces x 5 threat states x >=3 variants = 75+; there is still no state axis, and WetAsphalt and WoodPlank remain missing entirely.`

---

### F-06 · Spatialization is **not** configured by the keys the docs cite

- **Doc + line:** `docs/topic/audio-and-music.md:54-55`, `README.md:165`,
  `README.md:651-652`, `README.md:697-699`, `BUILD_REPORT.md:510-512`
- **Quoted claim:** (`audio-and-music.md:54-55`) `On disk: `DefaultEngine.ini:28`
  `SpatializationPlugin=Resonance Audio`, `:30` `ReverbPlugin=Resonance Audio`,
  `:471` `bSpatializeAllSources=True`.`
  (`README.md:165`) `… `SpatializationPlugin=Resonance Audio` + `bSpatializeAllSources=True` + `ReverbPlugin=Resonance Audio` …`
- **Contradicting fact — this goes further than the brief assumed.**
  Enumerating every `UPROPERTY(config …)` in
  `Engine/Source/Runtime/Engine/Classes/Sound/AudioSettings.h` (the class
  `[/script/Engine.AudioSettings]` binds to):

  | Key in `DefaultEngine.ini` | Line | Is it a `UAudioSettings` member? |
  |---|---|---|
  | `SpatializationPlugin` | `:28` | **NO** — lives on `UWindowsTargetSettings` |
  | `ReverbPlugin` | `:30` | **NO** — lives on `UWindowsTargetSettings` |
  | `OcclusionPlugin` | `:31` | **NO** — lives on `UWindowsTargetSettings` |
  | `bSpatializeAllSources` | `:603` | **NO — 0 hits engine-wide** |
  | `bAllowVirtualizedSources` | `:596` | NO — 0 hits |
  | `bEnableAudioOcclusion` | `:597` | NO — 0 hits |
  | `bAllowPCMBufferGen` | `:598` | NO — 0 hits |
  | `bEnableSubmixEffects` | `:600` | NO — 0 hits |
  | `bListenerFocusesSources` | `:604` | NO — 0 hits |
  | `bEnableFocusInterpolation` | `:605` | NO — 0 hits |
  | `bEnableFocusAzimuthInterpolation` | `:606` | NO — 0 hits |
  | `MaxChannels` | `:599` | **yes** (`AudioSettings.h:90`) |
  | `DefaultAudioCompressionType` | `:649` | **yes** (`AudioSettings.h:180`) |
  | `bAllowCenterChannel3DPanning` | `:650` | **yes** (`AudioSettings.h:222`) |

  The three plugin keys are real properties — of the **wrong class**:
  `Engine/Source/Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h:107`
  `FString SpatializationPlugin;` `:111` `SourceDataOverridePlugin;`
  `:115` `ReverbPlugin;` `:119` `OcclusionPlugin;`. Written under
  `[/script/Engine.AudioSettings]` they bind to nothing.

  **So `README.md:651-652`'s claim that "`DefaultEngine.ini:28`
  `SpatializationPlugin=Resonance Audio` … **determines the 3D-audio path**" is
  itself false.** The brief's premise that `:28`/`:30` "route to Resonance" is
  refuted: those lines are inert in the section that holds them. Resonance is
  selected by the platform settings section, not by these.
- **What the brief got right:** `bSpatializeAllSources` really is a dead key
  (0 hits engine-wide), and `[/script/AudioMixer.AudioMixerSettings]` really is a
  dead section — `UAudioMixerSettings` does not exist anywhere under
  `Engine/Source`, and `AudioMixerSettings.h` is not present in the install.
  `DefaultEngine.ini:652-656` is four lines of no-op.
- **Severity:** **WRONG**
- **Exact corrected sentence for `audio-and-music.md:54-55`:**
  `On disk: `DefaultEngine.ini:28` `SpatializationPlugin=Resonance Audio`, `:30`
  `ReverbPlugin=Resonance Audio`, `:603` `bSpatializeAllSources=True` — but all
  three are in `[/script/Engine.AudioSettings]`, and **none of them is a
  `UAudioSettings` member.** `SpatializationPlugin` / `ReverbPlugin` /
  `OcclusionPlugin` are `UWindowsTargetSettings` properties
  (`WindowsTargetSettings.h:107/:115/:119`) and must be written under
  `[/Script/WindowsTargetPlatform.WindowsTargetSettings]`; `bSpatializeAllSources`
  has **zero hits in the entire engine source** and is inert anywhere. The
  `[/script/AudioMixer.AudioMixerSettings]` block at `:652-656` is a dead section
  — `UAudioMixerSettings` does not exist in this install.`

---

### F-07 · Stale `DefaultEngine.ini` line citations (five of them)

The ini was edited after the docs were written; the docs still point at pre-edit
line numbers. Verified by `Select-String -Path Config\DefaultEngine.ini -Pattern "^key="`.

- **Doc + line:** `README.md:652`, `docs/topic/audio-and-music.md:55` ·
  **Quoted claim:** `` `bSpatializeAllSources=True` `` at **`:471`**
- **Contradicting fact:** the key is at **`DefaultEngine.ini:603`**.
- **Severity:** **STALE**
- **Exact corrected text:** `:603`

- **Doc + line:** `README.md:704` · **Quoted claim:** `| `:500` `DefaultAudioCompressionType` | **PCM** (lossless) …`
- **Contradicting fact:** the key is at **`DefaultEngine.ini:649`**.
- **Severity:** **STALE**
- **Exact corrected text:** `:649`

- **Doc + line:** `README.md:703`, `BUILD_REPORT.md:2296` · **Quoted claim:**
  `| `:506` `AudioMixerMaxChannels` | 96 …` marked **`UNVERIFIED`**
- **Contradicting fact:** the key is at **`DefaultEngine.ini:655`**, and the
  question is no longer open: `UAudioMixerSettings` does not exist in the engine,
  so the whole section at `:652-656` is dead and `AudioMixerMaxChannels=96` is
  **definitively inert**, not `UNVERIFIED`.
- **Severity:** **STALE** (line) / **WRONG** (the open `UNVERIFIED` status)
- **Exact corrected sentence:** `` | `:655` `AudioMixerMaxChannels` | 96 - **RESOLVED 2026-09-28: definitively inert.** `UAudioMixerSettings` does not exist anywhere in `Engine/Source`, so the enclosing `[/script/AudioMixer.AudioMixerSettings]` section binds to nothing. Delete the section. | ``

- **Doc + line:** `BUILD_REPORT.md:1823-1824` · **Quoted claim:** `Current lines:
  `DefaultEngine.ini:26` (32), `:467` (`MaxChannels=96`), `:506`
  (`AudioMixerMaxChannels=96`)`
- **Contradicting fact:** `:26` correct; `MaxChannels=96` is at **`:599`**;
  `AudioMixerMaxChannels=96` is at **`:655`**. Ironically this same row calls out
  *other* revisions' "stale line numbers" while carrying two of its own.
- **Severity:** **STALE**
- **Exact corrected text:** `Current lines: `DefaultEngine.ini:26` (32), `:599` (`MaxChannels=96`), `:655` (`AudioMixerMaxChannels=96` - dead section) - the 252/268 and 467/506 figures quoted by earlier revisions are **stale line numbers**.`

---

### F-08 · Navmesh — value and location are right, "not yet authored" is not

- **Doc + line:** `AGENTS.md:204` · **Quoted claim:** `| Navmesh | Agent values not yet
  authored in the correct config; 4 further navmesh defects open |`
- **Contradicting fact — `Config/DefaultEngine.ini:777-778`:**
  ```
  !SupportedAgents=ClearArray
  +SupportedAgents=(Name="Default",…,NavDataClass="/Script/NavigationSystem.RecastNavMesh",
                    AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,…)
  ```
  It is authored, it is in the correct section, and it is the correct value
  (44/192, matched to `GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)`).
  `:747-748` also sets the `RecastNavMesh` CDO to 44/192, exactly as the doc's
  own note at `:742-744` prescribes. The `ClearArray`-before-`+` discipline the
  config comment at `:770-777` insists on is also present and correct.
- **Severity:** **STALE**
- **Exact corrected sentence:** `| Navmesh | **Authored and correct.** `DefaultEngine.ini:777-778` sets `NavigationSystemV1 > SupportedAgents` to `AgentRadius 44` / `AgentHeight 192` with a `ClearArray` first, so the engine's 35/144 fallback no longer wins. The 4 further navmesh defects remain open |`

- **Same false status, three more locations** (all identical claim):
  - `BUILD_REPORT.md:1364` — `Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet.`
  - `docs/topic/ai-and-npc.md:101` — `discarded anyway. Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet.`
  - `docs/topic/known-false-claims.md:62` — `authored in `NavigationSystemV1 > SupportedAgents` yet.`
  - **Severity:** **STALE**
  - **Exact corrected text (all four):** `` Authored since 2026-09-28: `Config/DefaultEngine.ini:777-778` clears the array and appends a single `AgentRadius=44` / `AgentHeight=192` entry. The open item is now **re-bake and verify in PIE with `showdebug navigation`**, not authoring. ``

---

### F-09 · XTTS-v2 is no longer the active voice pack (21 locations)

- **Doc + line:** `AGENTS.md:29` · **Quoted claim:** `| Languages | RU/EN bilingual, 44
  XTTS-v2 voice lines + synchronised subtitles |`
- **Contradicting fact — `Audio/Voice/PACK_PROVENANCE.md` (written 2026-09-28):**
  > `The pack the engine plays` … `Engine` = **VoxCPM2, 43 files** ·
  > `Licence` = **Apache-2.0** · `Source` = `Audio/Voice_Upgrade/voxcpm2/` +
  > `Audio/Voice_Upgrade/procedural/`
  >
  > `GNVoiceSubsystem::ResolveVoiceFile` resolves every id to
  > `<project>/Audio/Voice/<file>`. Nothing else is on the playback path.`

  XTTS-v2 is archived: `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/`
  contains 44 files. `Audio/Voice_Upgrade/_comparison.json` scores all three
  candidates over the same 44 lines — VoxCPM2 wins on WER (0.0703 mean, 35/43
  zero-error) vs XTTS (0.0889, 32/43), and on speaker similarity (0.9808 vs
  0.9619).
  `grandpa_01_ru.wav` is the documented exception: **procedural**, not VoxCPM2.
- **Severity:** **STALE**
- **Exact corrected sentence:** `| Languages | RU/EN bilingual, **44 voice lines from VoxCPM2 (Apache-2.0)** + synchronised subtitles. XTTS-v2 is archived under `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928\`; the CPML non-commercial blocker no longer applies |`

- **Full list of XTTS-as-current statements, all needing the same edit:**

  | Doc + line | What it says |
  |---|---|
  | `AGENTS.md:29` | `44 XTTS-v2 voice lines` |
  | `README.md:141` | `44 … XTTS-v2 RU+EN`; plus a CPML non-commercial note at `:6.7` |
  | `README.md:719` | `44 … XTTS` "lossless" |
  | `README.md:729` | table row `44 XTTS RU+EN` |
  | `README.md:774` | `2. … — CPML, non-commercial. huggingface.co/coqui/XTTS-v2` |
  | `README.md:843` | licence table row `44 … XTTS-v2` → `CPML = NON-COMMERCIAL` |
  | `README.md:1033` | `44 … XTTS-v2` in the asset-provenance rollup |
  | `README.md:1036` | `44 … XTTS` in the licensing summary |
  | `BUILD_REPORT.md:236` | `All 44 XTTS lines remain CPML non-commercial and cannot ship.` |
  | `BUILD_REPORT.md:250` | `so the XTTS input almost certainly contained …` |
  | `BUILD_REPORT.md:546` | `44 XTTS voice lines still stream from disk` |
  | `BUILD_REPORT.md:719` | `All 44 XTTS lines are CPML non-commercial` |
  | `BUILD_REPORT.md:1326` | row 7 `44 voice lines shippable` → CPML verdict |
  | `docs/topic/audio-and-music.md:264` | `"Lossless" is true only for the 44 XTTS voice lines` |
  | `docs/topic/audio-and-music.md:281` | `then Coqui XTTS-v2 cloning each character` |
  | `docs/topic/audio-and-music.md:289` | `44/44 final files are XTTS-v2` |
  | `docs/topic/build-and-toolchain.md:211` | `Audio/Voice WAVs are tracked (XTTS output is the source of truth)` |
  | `docs/topic/build-and-toolchain.md:242` | `TTS (XTTS-v2): 44 voice lines in … Audio\Voice` |
  | `docs/topic/licensing-and-provenance.md:11` | `44 XTTS-v2 voice lines (CPML)` |
  | `docs/topic/licensing-and-provenance.md:35` | licence table row `44 voice lines XTTS-v2` → CPML |
  | `docs/topic/licensing-and-provenance.md:135` | `what the 44 XTTS` would do to 3D art |

  - **Severity:** **STALE** for all 21.
  - **Exact corrected replacement text for the licence-bearing rows**
    (`README.md:774`, `README.md:843`, `BUILD_REPORT.md:236`, `BUILD_REPORT.md:719`,
    `BUILD_REPORT.md:1326`, `licensing-and-provenance.md:11`,
    `licensing-and-provenance.md:35`):
    `**44 voice lines - VoxCPM2, Apache-2.0. Permissive, commercial, attribution
    only.** The CPML non-commercial blocker applied to XTTS-v2 and is retired with
    it: the XTTS pack is archived under
    `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928\`. The Silero fallback
    (`Audio\Voice\silero_backup\`) remains CC BY-NC-SA 4.0 and must not be
    promoted in its place.`
  - **Exact corrected text for `audio-and-music.md:289`:**
    `**Result: 44/44 final files ship from VoxCPM2** (Apache-2.0), with
    `grandpa_01_ru` synthesised procedurally; the XTTS-v2 comparison render is
    retained in `_comparison.json` and the winning pack was promoted into
    `Audio/Voice/` on 2026-09-28.`

---

### F-10 · The live voice pack is 43 files, not 44 — a defect nobody has recorded

- **Doc + line:** every one of the 21 XTTS locations above, plus the bare number
  "44" wherever it is presented as a file count rather than a line count
- **Quoted claim:** `44 voice lines` / `44/44 final files` / `Audio/Voice/*.wav
  (44 files, 22 lines x RU/EN)` — `Audio/Voice/PACK_PROVENANCE.md`
- **Contradicting fact — one line is missing from the live folder:**
  ```
  Get-ChildItem E:\GNight\Audio\Voice -Filter *.wav   -> 43
    grandma 7, grandpa 16, ignat 20
  (the pack should be grandma 8 + grandpa 16 + ignat 20 = 44)
  ```
  Cross-checked against the authoritative line list in
  `Audio/Voice_Upgrade/_comparison.json` → `common` (44 entries): iterating it and
  testing each against `Audio\Voice\` returns exactly one gap —
  **`grandma_01_en.wav` is absent from `Audio/Voice/`**, while present in
  `_archive_xttsv2_cpml_20260928\` and in `Audio/Voice_Upgrade\voxcpm2\`.
  `PACK_PROVENANCE.md`'s own arithmetic (43 VoxCPM2 + 1 procedural = 44) does not
  close against the directory either: 42 VoxCPM2 + 1 procedural = 43.
- **Severity:** **WRONG** (a number presented as a verified fact, in a document
  whose stated purpose is provenance)
- **Exact corrected sentence for `Audio/Voice/PACK_PROVENANCE.md`:** `` `Audio/Voice/*.wav` is the **live** pack: **43 files present, 1 short of the 44-line set** — `grandma_01_en` is missing from the live folder (it exists in `_archive_xttsv2_cpml_20260928\` and `Voice_Upgrade/voxcpm2\`). Engine = **VoxCPM2, 42 files** + 1 procedural (`grandpa_01_ru`), licence **Apache-2.0**. Restore `grandma_01_en` before the next voice-dependent capture. ``

---

### F-11 · `BUILD_REPORT.md` §0.7 "pixel-verified in PIE" — the evidence exists

- **Doc + line:** `BUILD_REPORT.md:182` and `BUILD_REPORT.md:184`
- **Quoted claim:** `### 0.7 Emissive eyes - SOLVED (magnitude, not wiring)` …
  `**Status: DONE, flicker proven, pixel-verified in PIE.** Closed 2026-09-26 ~10:05.`
- **Contradicting fact — careful here, the evidence is real:**
  - The cited evidence `BUILD_REPORT.md:220` names `pie_eyes_1.png`. It **exists**:
    `E:\GNight\_staging\shots\pie_eyes_1.png`, 252,711 bytes, `2026-09-26 10:02:29`.
  - **I opened it.** It shows Grandpa's hooded head with **two distinct glowing
    pale-white eyes** clearly resolved in the face. The claim is *not* refuted.
  - **But** the file lives in `_staging\shots\`, **not** `Saved\shots\` — the
    120-image directory the 2026-09-28 eyes gate audited
    (`Research/eyes_gate_2026-09-28.md:15`, 120 of 479 files are images). The
    gate's "zero positive evidence" verdict therefore never examined this file,
    and its 0-neutral-bright-pixel result does not contradict it.
  - **And** the frame is overlay-contaminated: yellow annotation lines, the XYZ
    widget and a magenta navmesh wireframe are baked in, which `AGENTS.md §2.5`
    contract #3 says disqualifies a capture as art evidence.
  - **And** it is from 2026-09-26 10:02, which predates the current
    `L_ParkNight.umap` save (2026-09-28 12:22) by 2.2 days.
- **Severity:** **STALE**
- **Exact corrected sentence:** `**Status: MATERIAL VERIFIED 2026-09-26, NOT re-verified since.** Two glowing eyes are visible in `_staging/shots/pie_eyes_1.png` (26.09 10:02) — I confirmed this directly. However that frame carries the editor annotation overlay (disqualified by AGENTS.md §2.5 #3), predates the current `L_ParkNight` save by 2.2 days, and was never re-audited: the 09-28 eyes gate measured 0 neutral-bright pixels across the 14 park captures in `Saved\shots\`, a directory that does not contain this file. Flicker remains unproven. Treat the eyes as **authored but unconfirmed on current geometry** and re-shoot annotation-free before closing §0.7.`

---

### F-12 · `BUILD_REPORT.md` DLL size — three stale figures in one file

- **Doc + line:** `BUILD_REPORT.md:63` · **Quoted claim:** `| **DLL** | … - **700,416
  bytes**, `2026-09-26 13:41:18` - ? **size/mtime `UNVERIFIED`, now for the SECOND
  consecutive documentation pass**`
- **Also stale:** `BUILD_REPORT.md:73` (`DLL 700416 bytes  26.09.2026 13:41:18`),
  `BUILD_REPORT.md:813` (`| **700,416** | 2026-09-26 13:41:18 |`), and
  `BUILD_REPORT.md:817` which calls **`1,007,616` bytes / `2026-09-27 14:33:13`**
  "the current figure".
- **Contradicting fact:**
  ```
  Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll
  Length      : 1811968
  LastWriteTime: 2026-09-28 13:54:48
  ```
  So `700,416` (stale), `701,440` (already retired at `:2304`), and
  `1,007,616` (stale) are all wrong. The real figure is **1,811,968 bytes,
  2026-09-28 13:54:48** — 2.59x the value in the header table. The row has been
  marked `UNVERIFIED` for two consecutive passes while the answer sat one
  `Get-Item` away, exactly as its own `:63` text instructs.
- **Severity:** **STALE**
- **Exact corrected sentences:**
  - `BUILD_REPORT.md:63` → `| **DLL** | `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` - **1,811,968 bytes**, `2026-09-28 13:54:48` - **MEASURED 2026-09-28** via `Get-Item`. The 700,416 and 1,007,616 figures in earlier revisions are retired; 701,440 was unsourced. The file's existence, path and module identity are independently confirmed from the project's own `UnrealEditor.modules`. |`
  - `BUILD_REPORT.md:73` → `DLL 1811968 bytes  28.09.2026 13:54:48`

---

### F-13 · `BUILD_REPORT.md:2112` — the 12-channel framing survives inside the record it was retired from

- **Doc + line:** `BUILD_REPORT.md:2112`
- **Quoted claim:** `- 7.1.4 needs **12** channels. 32 carries it with headroom.`
- **Contradicting fact:** `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16`
  — `SPEAKER_Count` is the 9th enumerator of 8 speakers, i.e. **8**; the enum has no
  height speaker. `Engine/Source/Runtime/Engine/Private/SoundWave.cpp:1822-1823`:
  ```cpp
  check(ChannelOffsets.Num() == ChannelSizes.Num());
  check(ChannelOffsets.Num() == SPEAKER_Count);
  ```
  A `USoundWave` therefore cannot exceed 8 channels at all. 12 is not a target this
  engine can represent.
- **Severity:** **WRONG** (severity capped by context: it sits inside a block
  `BUILD_REPORT.md:2100` explicitly labels "Kept below as the original decision
  record", so a careful reader sees the retraction 12 lines above)
- **Exact corrected sentence:** `- ~~7.1.4 needs **12** channels.~~ **WRONG, 2026-09-28** - 7.1.4 is not representable: `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`) and `SoundWave.cpp:1823` checks a `USoundWave` against it, so 12 channels is impossible. 32 is correct for a different reason: it is a simultaneous-voice cap, not a channel count.`

---

### F-14 · `DefaultEngine.ini:619-622` self-reference to a retired analogy

- **Doc + line:** `Config/DefaultEngine.ini:619-622` (in-file comment, cited by
  `docs/topic/audio-and-music.md:273`)
- **Quoted claim:** `;    … Any config key by that name is inert, exactly like the
  r.NGX.DLSS.* cvars were.`
- **Contradicting fact:** `docs/topic/known-false-claims.md:112-118` **retracts** the
  DLSS-inert claim (`## 6. "DLSS is dead / the DLSS cvars are inert dummies"` →
  `RETRACTED`), and `BUILD_REPORT.md:1893` records `r.NGX.DLSS.Enable=1` as **live**
  (`log:650 Set CVar [[r.NGX.DLSS.Enable:1]]`, `log:2813 DLSS-SR=1 DLSS-RR=1`).
  `rendering-and-dlss.md:76-77` likewise reports SR/RR working.
- **Severity:** **STALE**
- **Exact corrected text:** `;    … Any config key by that name is inert - the same class
  ;    of no-op as the retired r.NGX.DLSSAA.Mode / r.Streamline.DLSSRR.Enable
  ;    cvars, which never existed. (r.NGX.DLSS.Enable and friends ARE live.)`
- **Note:** `Config/` is the editor lane's property. This is filed here for the
  main thread to route, not for me to edit.

---

## Premises that did not survive verification

The brief said to verify each check before writing it up. Four failed. Recording
them matters as much as the findings: acting on any of them would have introduced
a new error.

### P-1 · Item 5 — the 10 m grid defect is not asserted in any audited doc

Searched all 12 audited files for `10 m tile`, `tile grid`, `checkerboard`,
`non-seamless`, `seam`, `grid`. The only matches are the *scale* checkerboard
(`AGENTS.md:86`, `README.md:189/:214`, `levels-and-art.md:20/:46/:119`,
`known-false-claims.md:181`) — an unrelated defect about actor scale — and
`levels-and-art.md:216` "UV tiling" in a texture-quality list.

The grid claim lives only in `Research/birch_and_final_manifest_2026-09-27.md:379`
(`Raise Tiling on the ground so texel density matches the 10 m grid`) — a
recommendation, in a Research file outside this lane's write scope, and phrased as
advice rather than as an asserted defect.

**Verdict: nothing to close in the 12 audited docs.** For the record, the eyes
gate's position (`Research/eyes_gate_2026-09-28.md:90-98`) is that H1
(non-seamless texture tiling) is **NOT CONFIRMED** — four ground scanlines return
no periodic peak above r=0.25, the one hit is at 20 px lag (far too fine for a
10 m tile at that depth) and sits on a railing picket row, and the full ACF decays
monotonically. Its likelier origin is the editor grid overlay baked into the
09-26 `gridtest_*` / `gridfix_*` / `topdown_*` captures — the same overlay that
contaminates 12 of its 15 audited frames. **Reclassify as a capture-pipeline defect,
not a material defect**, and re-open only as a texture question if a clean
annotation-free ground shot ever shows periodicity.

### P-2 · Item 8 — no doc claims 7.1.4 support; all five locations are correct

Every audited doc states 7.1.4 is **impossible**, not unconfigured:
`AGENTS.md:200`, `README.md:628`, `BUILD_REPORT.md:481-482`, `audio-and-music.md:31`,
`known-false-claims.md:253-257`. I re-verified both citations from source and they
are exact — `AudioSpeakers.h:5-16` and `SoundWave.cpp:1822-1823` are quoted
correctly, including the path (`Public/Audio/AudioSpeakers.h`, not
`Public/AudioSpeakers.h`). No correction needed; the register's only 7.1.4 defect
is the surviving line at `BUILD_REPORT.md:2112` (F-13).

### P-3 · Item 6, part 2 — the installed-Halo licence is not applicable here

`Get-ChildItem C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins -Recurse -Directory |
Where-Object Name -match Halo` returns **nothing**. The `ResonanceAudio` plugin
directory contains only `Binaries`. **Halo Probe is not installed on this
machine**, so "the installed Halo licence is 5.1-only" has no referent here and is
recorded `UNVERIFIED`. It is moot regardless: `SPEAKER_Count = 8` caps the engine
below 7.1.4 before any plugin is consulted. (F-06 stands on its own evidence.)

### P-4 · Item 9, parts 1 and 2 — BUILD_REPORT's engine version and DLSS claims are already correct

- **Engine version: not stale.** `BUILD_REPORT.md:1`, `:58`, `:353`, `:1386`,
  `:1416-1418` all say **5.8.3 / CL 58210709 / `++UE5+Release-5.8`**, matching
  `Engine/Build/Build.version` exactly. `:1403` goes further and explicitly
  retires the older figure: *"Every document that said `5.8.2` was describing the
  previous engine."* Correcting it again would be a regression.
- **DLSS-inert: already retracted.** `known-false-claims.md:112-118` carries the
  retraction; `BUILD_REPORT.md:1893-1895` records the correction with log lines;
  `rendering-and-dlss.md:76-77` reports SR/RR working. The only residue is the
  stale analogy at `DefaultEngine.ini:619-622` (F-14).

The real staleness in `BUILD_REPORT.md` is the DLL size (F-12) and five ini line
citations (F-07) — not the fields the brief expected.

---

## Top 10 corrections by severity

| # | Doc + line | Correction |
|---|---|---|
| 1 | `AGENTS.md:197` | `| Levels | **4 of 4 exist.** `L_TowerNight` (111,511 B, 09-28 13:25) and `L_HomeDawn` (104,990 B, 09-28 13:31) were both built on 2026-09-28. Capture state is uneven: `L_HomeDawn` has zero captures, `L_TowerNight` has one unusable one |` |
| 2 | `AGENTS.md:199` | `| Audio in `Content/` | **122 audio `.uasset` imported** — 49 SFX + 12 music in `Content\Audio\`, mirrored 1:1 in `Content\Audio_Lossy\`. Voice is the only un-imported lane: 43 WAVs still stream from disk. The C++ **does** play audio (`GNAudioDirector.cpp:1633`, `GNVoiceSubsystem.cpp:586` both call `Play()`) |` |
| 3 | `known-false-claims.md:267` | `**122 audio `.uasset` are imported** … and **the C++ does make sound-playback calls** … What is genuinely un-imported is the **voice** lane only.` |
| 4 | `BUILD_REPORT.md:563-564` | `L_TowerNight` / `L_HomeDawn`: `**exists**` + path, size, save time, and capture state. |
| 5 | `GNAudioDirector.h:283-289` | StandingWater exists on disk (6 files, 24 footsteps / 4 surfaces) but is **not imported**; `MANIFEST.md:211` is stale. |
| 6 | `audio-and-music.md:54-55` (+ `README.md:165/:651-652/:697-699`, `BUILD_REPORT.md:510-512`) | All three cited spatialization keys are in the **wrong config section**; `bSpatializeAllSources` has 0 engine-wide hits; `[/script/AudioMixer.AudioMixerSettings]` is a dead section. |
| 7 | `AGENTS.md:204` (+ `BUILD_REPORT.md:1364`, `ai-and-npc.md:101`, `known-false-claims.md:62`) | Navmesh agent **is** authored: `DefaultEngine.ini:777-778`, 44/192, `ClearArray`-first. Open item is re-bake + PIE verify. |
| 8 | `AGENTS.md:29` (+ 20 more XTTS locations) | `44 voice lines from VoxCPM2 (Apache-2.0)`; XTTS archived; CPML blocker retired. |
| 9 | `Audio/Voice/PACK_PROVENANCE.md` | Live pack is **43 files, 1 short** — `grandma_01_en.wav` missing from `Audio/Voice/`. |
| 10 | `BUILD_REPORT.md:182-184` | Emissive eyes: material verified 26.09 (`_staging/shots/pie_eyes_1.png`, which I opened and which does show two glowing eyes) but overlay-contaminated, 2.2 days stale, and never re-audited. Reclassify, do not delete. |

---

## Register summary

| Severity | Count |
|---|---|
| **WRONG** | 9 findings (F-01 … F-05, F-06, F-10, F-13, plus F-04 as its own entry) |
| **STALE** | 12 findings/locations (F-07, F-08, F-09, F-11, F-12, F-14 + the 21-row XTTS group) |
| **Premise refuted** | 4 (P-1 grid, P-2 7.1.4, P-3 Halo, P-4 engine/DLSS) |
| **`UNVERIFIED`** | 1 (P-3, Halo licence) |

**Total distinct doc locations requiring an edit: 34**, spread over 6 of the 12
audited files plus `GNAudioDirector.h`, `MANIFEST.md`,
`Audio/Voice/PACK_PROVENANCE.md` and a `Config/` comment.

### Why this register exists at all

The pattern across F-01, F-02, F-03, F-08 and F-10 is the same: **a document said
something, the thing changed, and nobody re-ran the command that would have
caught it.** `AGENTS.md §4` is a status table with no refresh date; its four worst
rows were all written on 2026-09-28 morning and falsified on 2026-09-28 afternoon.
The two most expensive instances are the ones that assert *verification*:
`known-false-claims.md:267` claims a grep was run, and `BUILD_REPORT.md:63` has
been marked `UNVERIFIED` for two consecutive passes while naming the exact
one-line command that settles it.

`AGENTS.md`'s own standard is "truth in docs beats convenience … any claim not
backed by a file, a command, or a boot log is marked `UNVERIFIED`". The gap is not
the standard — it is that nothing forces the check to run. **Recommendation for
the main thread: every row in an `AGENTS.md §4`-style table should carry the date
it was last measured, the same way `Build.version` carries `Changelist`.** A row
that cannot state when it was last true cannot be trusted to still be true.
