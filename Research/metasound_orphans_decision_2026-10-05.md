# MetaSound orphans — a decision, not an edit

**Lane W7-3 · 2026-10-05 · READ-ONLY.** No asset, level, config or source file was
modified. No file was deleted. This document is the deliverable.

> **What was measured, in one line:** the four `MS_GN_*` MetaSounds are orphans; the
> thing that actually plays audio is a loose-WAV streaming path that never touches a
> `UAsset`; and the misleading comment the brief points at **was already fixed on
> 2026-10-04** — so the brief's premise is stale on item 5, and one number inside
> item 3 ("11 contract parameters") is inherited and wrong.

---

## 0. POSITIVE CONTROLS — read this before believing any "absent"

A zero is a claim about an instrument. Every instrument below was fired on a string
known to be present **in the same corpus, in the same run**, before its absence was read.

| # | Instrument | Corpus | Positive control fired | Result it licenses |
|---|---|---|---|---|
| C1 | ANSI/UTF-16 byte scan of `.umap` | 4 maps | `PlayerStart` **FOUND ×7/6/8/5**, `StaticMeshActor` **FOUND ×580/394/156/40**, `Reverb` **FOUND ×4/4/4/5**, `Blueprint` FOUND, `BP_Threat` **FOUND ×6** | `MS_GN_*` absent, `MetaSound` absent, `InSurface` absent in all four maps |
| C2 | byte scan of all `Content` packages | **643** packages | `MetaSoundSource` = **FOUND ×3 in the four `MS_GN_*` packages and 0 in the other 639** — same needle, same run | the four assets are the only holders of their own names, and no other package names them |
| C3 | byte scan of `Saved\Logs` | **39** logs | `Footstep_WetConcrete` **28 hits** (`regression_run1.log` 14 + `runV_regression.log` 14) | `MS_GN_` **0**, `MetaSoundSource` **0**, `/Game/Audio/MetaSound` **0** across all 39 logs |
| C4 | word-boundary referencer scan | 643 pkgs + 4 maps | `RE_GN_Park_Outdoor` → `L_ParkNight.umap`; `CS_INTRO_Arrival` → `CS_01_Gate.uasset` — both live references found | the scanner finds real references when they exist |
| C5 | text search of `Source` | 73 files | n/a (exhaustive text search) | one `MS_GN_` hit, and it is a **comment** |

**A control I ran that failed, and what it taught me.** An earlier referencer scan
reported *every* one of the 61 SFX/Music assets as "referenced by itself". That was my
bug: I compared `$f.FullName` against a *base name*, so `Where-Object { $_ -ne $n }`
never removed a self-reference. Subtracting by base name is also wrong, because
`Content\Audio_Lossy\SFX\` holds a **second** package with the same base name. Two
corrections were needed — full-path compare, then a word boundary, because
`Distant_Thunder` is a proper prefix of `Distant_Thunder_Close` and the loose version
manufactured a reference. **The first version of that number was wrong and is not used
anywhere in this report.** §4 uses the corrected figures.

---

## 1. The orphan claim, re-measured

### 1.1 C++ — `Source/`, exhaustive

```
Select-String -Path "Source\*\*.cpp","Source\*\*.h","Source\*\*\*.cpp","Source\*\*\*.h" -Pattern "MS_GN_"
```

**One hit in 73 files, and it is a comment:**

- `Source\GrandpaNight\GNAudioDirector.h:37` — `// 2026-10-04 against the four MS_GN_* assets in Content/Audio/MetaSound/:`

Zero code references. Zero `#include` of any MetaSound header. `GrandpaNight.Build.cs`
contains **0** occurrences of `MetaSound`, so the module does not even link the plugin's
types — a C++ caller could not name a `UMetaSoundSource` without adding the dependency.

### 1.2 `Config/` — exhaustive

```
Select-String -Path "Config\*.ini" -Pattern "MS_GN_"
```

**0 hits.** The only `MetaSound` token anywhere in `Config/` is a comment at
`Config\DefaultEngine.ini:614`:
`; --- MetaSound's documented output formats top out at 7.1. 12-channel 7.1.4 lives`

### 1.3 The four `.umap` files — byte-level, both encodings

| Map | `MS_GN_Footstep` | `MS_GN_Whisper` | `MS_GN_Stinger` | `MS_GN_Ambience` | `MetaSound` | `InSurface` | **C1 control `PlayerStart`** |
|---|---|---|---|---|---|---|---|
| `L_ParkNight.umap` (666 675 B) | absent | absent | absent | absent | absent | absent | **FOUND ×7** |
| `L_FactoryNight.umap` (445 803 B) | absent | absent | absent | absent | absent | absent | **FOUND ×6** |
| `L_TowerNight.umap` (219 867 B) | absent | absent | absent | absent | absent | absent | **FOUND ×8** |
| `L_HomeDawn.umap` (147 622 B) | absent | absent | absent | absent | absent | absent | **FOUND ×5** |

### 1.4 All 643 `Content/` packages

Only four packages contain any of `MS_GN_Footstep|Whisper|Stinger|Ambience`,
`MetaSoundSource` or `/Game/Audio/MetaSound` — **and they are the four themselves**:

```
Content\Audio\MetaSound\MS_GN_Ambience.uasset   MetaSoundSource=3  MS_GN_Ambience=5  /Game/Audio/MetaSound=2
Content\Audio\MetaSound\MS_GN_Footstep.uasset   MetaSoundSource=3  MS_GN_Footstep=5  /Game/Audio/MetaSound=2
Content\Audio\MetaSound\MS_GN_Stinger.uasset    MetaSoundSource=3  MS_GN_Stinger=5   /Game/Audio/MetaSound=2
Content\Audio\MetaSound\MS_GN_Whisper.uasset    MetaSoundSource=3  MS_GN_Whisper=5   /Game/Audio/MetaSound=2
```

Each package names only itself (`MS_GN_X=5`: package name + object name + path) and its
own folder. **No package names another.**

### 1.5 All 39 logs

`MS_GN_` = **0**, `MetaSoundSource` = **0**, `/Game/Audio/MetaSound` = **0**. The only
`MetaSound` lines in a boot are the engine mounting its own plugin
(`LogPluginManager: Mounting Engine plugin Metasound`, `LogMetaSound: MetaSound Engine Initialized`).
A 39-log corpus with zero hits while `Footstep_WetConcrete` scores 28 (control C3).

### 1.6 Confidence

| Claim | Confidence | Why |
|---|---|---|
| No C++ reference | **HIGH** | exhaustive text search, 73 files; corroborated by `Build.cs` having no MetaSound dependency |
| No config reference | **HIGH** | exhaustive text search of `Config/*.ini` |
| No level reference | **HIGH** | name-table absence *is* absence of a reference in a UE package — both hard and soft references store the object name. Controls C1 fired on six different name kinds in the same four files |
| No asset-to-asset reference | **HIGH** | control C2: the same needle returned ×3 in four packages and 0 in the other 639 |
| Never loaded at runtime | **HIGH** | control C3 across 39 logs |
| A caveat, stated rather than hidden | — | `GNCharacter` is **also absent** from `L_ParkNight.umap` even though `GNCharacter` *is* the pawn class. That is not a hole in the method: `DefaultPawnClass` is set in C++ (`GrandpaNightGameMode.cpp:68` — `DefaultPawnClass = AGNCharacter::StaticClass();`) and the GameMode comes from `Config\DefaultEngine.ini:4` (`GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode`). So "absent from the map" means exactly what it says: *the map does not reference it* |
| ⛔ **UNVERIFIED** | — | whether the MetaSound plugin's editor-side asset registry / thumbnail cache holds a stale entry. Never observed, never checked, and it changes no verdict — it is a cache, not a reference |

---

## 2. What actually plays audio today

**The mechanism is a loose-WAV streaming path. It is not a SoundWave asset, not a
MetaSound, and not a DataAsset. It reads PCM bytes off disk and queues them into a
procedural wave at runtime.**

The chain, all four steps verified in `Source/GrandpaNight/GNAudioDirector.cpp`:

| Step | Evidence |
|---|---|
| Resolve a clip id to an absolute path under `Audio/Generated` or `Audio/Music` | `:2041-2046` — `const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());` then `case EGNClipLane::Generated: Folder = TEXT("Audio/Generated"); break;` / `case EGNClipLane::Music: Folder = TEXT("Audio/Music"); break;` |
| Read the bytes and parse PCM | `:2116` — `if (!FFileHelper::LoadFileToArray(Bytes, *WavPath))`; `:2123` — `GNDirectorPrivate::ParsePcmWav(Bytes, Clip->Pcm, Clip->SampleRate, Clip->Channels, Clip->SourceBitDepth)` |
| Wrap it in a procedural wave | `:1574-1576` — `Voice.Wave = bClipHasFloat ? NewObject<UGNFloatProceduralWave>(this) : NewObject<USoundWaveProcedural>(this);` |
| Queue the PCM and drive a component | `:1625` / `:1631` — `Voice.Wave->QueueAudio(...)`; `:1650` — `Component.SetSound(Voice.Wave);` |

**Runtime proof** — `Saved\Logs\NightWithGrandpa-backup-2026.10.05-03.32.30.log` (3 678 lines):

```
[GNLog] director up: registry=61 clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1, path=E:/GNight/
[GNLog] loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB, source 16-bit -> 16-bit (looped)
[GNLog] loaded E:/GNight/Audio/Generated/Wind_Bed_Low.wav: 1 ch, 48000 Hz, 12.00 s, 1125 KB, source 16-bit -> 16-bit (looped)
[GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] ... pool=0/12 cached=2/2.20MB spatial=1
```

`E:/GNight/Audio/Generated/` holds **49** loose `.wav`; `Audio\Music\` holds **12**.
The registry table `GClipTable` at `GNAudioDirector.cpp:260-287` carries the ids:
`:260` `{ TEXT("Park_Ambience"), true, EGNClipLane::Generated },`
`:286` `{ TEXT("Stinger_Whisper"), false, EGNClipLane::Generated },`
`:287` `{ TEXT("Stinger_Jumpscare"), false, EGNClipLane::Generated },`

**Family by family:**

- **Ambience** — `SetChannelClip()` at `:679`, driven by the threat-state bed table
  (`:652`). Played as looped beds, re-queued rather than faked (`:1612` — *"the beds are
  looped by re-queue, not by lying about the length"*). The `MIXER state=` line above is
  this mechanism running.
- **Stingers / whispers** — the same one-shot pool. `GrandpaNightGameMode.cpp:2272-2279`
  calls the director for the jumpscare stinger; the Sequencer reaches stingers through
  `GNCutsceneReceiver` (`GNCutsceneReceiver.cpp:546` names `Stinger_Whisper` as a registry
  id). `GNAudioPlayMap.cpp:284` fires `FName(TEXT("Stinger_Jumpscare"))` from a beat row.
- **Footsteps** — `BuildFootstepTable()` at `:846-869` builds `FootstepVariants` as
  prefix × `_01.._06` for three surfaces (`FootstepVariants.SetNum(3)` at `:851`), then
  `PlayFootstep()` at `:895` picks a variant under a rate limit. The log confirms
  `footstep variants=18 over 3 surfaces`.

**A finding the brief did not ask for, and it is larger than the question.** The only
runtime caller of `PlayFootstep` in the whole module is the **console command**
`gn.audio.step` (`:2664` declared, `:2686` calls it). `AGNCharacter::Tick` reaches
footsteps through `OnFootstepTaken` (`Character\GNCharacter.cpp:362`), which is a
`BlueprintImplementableEvent` (`Character\GNCharacter.h:547-548`) — and a byte scan of
all 643 `Content/` packages finds **0** implementers of it (also 0 for
`OnListeningChanged`, 0 for `OnFlashlightToggled`, 0 for `GNCharacter`). So **no player's
footstep sound is triggered by gameplay in the shipped build**; the footstep path is
reachable from a console command and from tests only. That is a separate defect and
outside this lane's ownership, but it is why "delete four unused MetaSounds" is a
low-stakes decision: the audio the MetaSounds were meant to serve is not running either way.

---

## 3. The contract — and a wrong number in the brief

The contract is `Research\audio_execution_plan.md` §2.2, "MetaSound source design per
class", at lines **63-68**:

| Row | Parameters | Slot count |
|---|---|---|
| `:65` `MS_Footstep` | `InSurface` Int 0-4 · `InThreatState` Int 0-4 · `InIntensity` Float 0-1 | **3** |
| `:66` `MS_Whisper` | `InThreatState` Int · `InAggression` Float | **2** |
| `:67` `MS_Stinger` | `InVariant` Int | **1** |
| `:68` `MS_Ambience` | `InStormIntensity` Float 0-1 · `InThreatTension` Float 0-1 | **2** |

> ⛔ **The "11 contract parameters" figure is inherited and WRONG.** The table names
> **8 parameter slots** across 4 assets, and **7 distinct names** (`InThreatState`
> appears on two rows, so 8 slots ≠ 8 unique). Both numbers were re-derived by reading
> `:63-68` line by line in this session. A search of all 100+ files in `Research\` for
> `11 param|11 parameter` returns **0** — the figure has no traceable origin in the
> project and entered the docs already wrong.
>
> It is already written into source at **`GNAudioDirector.h:38`** —
> `// ZERO of the 11 contract parameters bound, 1 of 6 footstep waves bound, ZERO C++`
> — and into `Research\reverb_rain_wind_gap_2026-10-04.md:407` (heading) and `:411`
> (`**0 of 11**`). **The direction of the claim survives; the number does not.** The
> honest form is **0 of 8 slots** (0 of 7 distinct names).

**What the assets actually contain.** Measured per package, controls `Wave Player` and
`MetaSoundSource` FOUND on all four:

| Asset | Graph nodes in the name table | `/Game/…` paths carried | Contract inputs bound |
|---|---|---|---|
| `MS_GN_Footstep.uasset` (54 096 B) | `On Play` · `Wave Player` | `/Game/Audio/SFX/Footstep_WetConcrete_01` | **0 of 3** |
| `MS_GN_Whisper.uasset` (54 075 B) | `On Play` · `Wave Player` | `/Game/Audio/SFX/Stinger_Whisper` | **0 of 2** |
| `MS_GN_Stinger.uasset` (54 079 B) | `On Play` · `Wave Player` | `/Game/Audio/SFX/Stinger_Jumpscare` | **0 of 1** |
| `MS_GN_Ambience.uasset` (48 363 B) | `On Play` · `Wave Player` | `/Game/Audio/SFX/Rain_Bed_Heavy` | **0 of 2** |

Each is a **one-input passthrough**: `On Play → Wave Player(one wave)`. Absent from all
four: `Random Get`, `Array Random`, `Modulator`, `Delay`, `Crossfade`, `Mixer`, `Smooth`,
`Envelope Follower`, `Attenuation`, `Occlusion`, `ObjectRef`.

Confirmed **`1 of 6`** footstep waves: `Content\Audio\SFX\` holds
`Footstep_WetConcrete_01..06` (measured) and only `_01` is bound. The count is right, and
it also means the contract's "Random Get with no-repeat window ≥3" is **not implementable
in a graph holding one wave** — the feature the asset was created for is not merely
unfinished, it is arithmetically absent.

---

## 4. Blast radius of DELETE — measured, not assumed

**The one thing that makes DELETE non-obvious, and it is not the four MetaSounds.**

A `.uasset` names its own folder in its package summary, so "is this referenced?" needs
self-references subtracted — and the corrected scan (§0, C4) shows the SFX/Music tree is
*already* almost entirely unreferenced by anything:

| Referenced by | Count (of 61 SFX+Music packages) |
|---|---|
| **0 external referencers** | **54** |
| only by a `MS_GN_*` MetaSound | **4** — `Footstep_WetConcrete_01`, `Rain_Bed_Heavy`, `Stinger_Jumpscare`, `Stinger_Whisper` |
| by a genuine non-MetaSound consumer | **3** — `CS_INTRO_Arrival` ← `CS_01_Gate`, `CS_MIDPOINT_Discovery` ← `CS_02_Factory`, `CS_FINALE_Escape_Dawn` ← `CS_03_Dawn` |

That is consistent and unsurprising given §2: the runtime reads loose `.wav` from
`Audio\Generated` and `Audio\Music`, so the 61 `Content/Audio/SFX|Music` `.uasset`
packages are **editor-side copies the runtime never opens**. Deleting the four MetaSounds
moves 4 rows into the first bucket (58 / 0 / 3). **It does not create the condition.**

For completeness, the same scan over `Attenuation` + `Reverb` (control C4 fired:
`RE_GN_Park_Outdoor → L_ParkNight.umap`): **4 orphan, 9 live.** All 9 `RE_GN_*` are
referenced by levels. All 4 `ATT_GN_*` are referenced by no asset and no level — but they
**are** loaded by a test, `GameplayFactoryTests.cpp:437-439`:
`USoundAttenuation* const FactoryAttenuation = Cast<USoundAttenuation>(StaticLoadObject(... TEXT("/Game/Audio/Attenuation/ATT_GN_Factory_Open.ATT_GN_Factory_Open")));`
So they are **test-referenced, not runtime-referenced**. Out of this lane's gift either
way, but it is the honest reason they are not in the DELETE list below.

---

## 5. RECOMMENDATION: **DELETE**

One option, with the alternatives priced.

### Why DELETE and not WIRE

1. **The director physically cannot reach them without rewriting the audio pipeline.**
   `ClipFilePath` (`:2041-2046`) resolves every id to a loose file under `Audio/Generated`
   or `Audio/Music`. The reason is load-bearing on this machine and is written in the
   source at `:2015-2017` — *"The project ships audio as loose files and cooks none of it —
   there is no pak and no `/Game/` mount for `Audio/Generated`, so a `/Game/` path would
   resolve to nothing at runtime."* Routing a MetaSound means moving the whole pipeline
   onto cooked `Content/` assets: a project-scale decision (cook policy, pak, the voice
   subsystem, the 24-bit float path), not an audio-lane fix.
2. **On the merits, the graphs are strictly worse than the wave they wrap.**
   `MS_GN_Ambience` is "play `Rain_Bed_Heavy`" — a node, a graph instance and a failure
   mode in exchange for zero variation, zero randomisation, zero parameterisation. The
   project's quality bar does not need a passthrough in a folder; it needs the *feature*,
   and the feature belongs in the director.
3. **They were never in the plan.** The zone ledger's own field is empty —
   `_staging\build\author_audio_zones_ledger.json` carries `"metasounds": []` on the zone
   table, alongside 9 `"reverbs"` and 4 `"attenuations"`.
4. **Standing rule.** `AGENTS.md` §2.6 — *"No greyboxes, no TODO stubs, no dead code in
   shipped content."* Four unreachable, untestable assets are dead code. Leaving them is
   not a neutral act: it is the folder that misleads.

### Why not LEAVE-and-fix-the-comment

The comment **has already been fixed** (§6), so "LEAVE + comment fix" now reduces to
"LEAVE + nothing" — the one option with no action behind it. If the four are kept, the next
reader meets four `MetaSoundSource` packages in a folder whose graphs bind no contract
parameter, and has to re-run this entire audit to learn they are inert.

### Why not WIRE

Priced honestly: binding 8 slots across 4 graphs means authoring real graphs (Random Get
with a no-repeat window, a `Trigger Repeat` whisper scheduler, a rain/wind crossfade bus),
then building the cook+pak path, then rewriting `ResolveClip` / `StartClipOnVoice` to
accept a `USoundBase` instead of a file path — while the runtime is mid-flight on 24-bit
float ingest. Weeks of work, and it touches the one audio subsystem that is currently
**green and proven playing**. Against four inert files, that is the wrong trade.

### Exact paths

```
E:\GNight\Content\Audio\MetaSound\MS_GN_Ambience.uasset    48 363 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Footstep.uasset    54 096 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Stinger.uasset     54 079 B
E:\GNight\Content\Audio\MetaSound\MS_GN_Whisper.uasset     54 075 B
```

All four are **tracked in git** (`git ls-files -- Content/Audio/MetaSound/` returns all
four; committed in `4d5cb5e` "Wave 19: audio authoring runs CLEAN", 2026-09-29), **not
gitignored** (`git check-ignore -v` exits 1), and the working tree is **clean** for that
path (`git status --porcelain -- Content/Audio/MetaSound/` prints nothing). Deletion is
therefore fully reversible:
`git checkout 4d5cb5e -- Content/Audio/MetaSound/`

### What DELETE would break — exhaustively

| Thing | Breaks? | Evidence |
|---|---|---|
| Any C++ build | **No** | 0 code refs; `GrandpaNight.Build.cs` has 0 `MetaSound` tokens |
| Any test | **No** | 0 of the 11 test files load a MetaSound; the only `/Game/Audio/*` `StaticLoadObject` calls target `Reverb/` and `Attenuation/` (`GameplayFactoryTests.cpp:367-372`, `:437-439`) |
| Config / `.uproject` | **No** | 0 hits in `Config\*.ini`; the `.uproject` `Plugins` array does not list MetaSound |
| The 4 levels | **No** | §1.3, all four absent, controls fired |
| Runtime audio | **No** | `MS_GN_` = 0 in 39 logs; the runtime path never opens a `Content` audio package |
| The 61-clip registry count | **No** | `GClipTable` never counted these; `registry=61 clips (generated=49 music=12)` is unchanged |
| `Content/Audio/` 78 → **74** | **Yes — and it fixes a live error** | `GNAudioDirector.h:22` *already says* `holds 74 .uasset`, and its own arithmetic `49 + 12 + 9 + 4 = 74`. The header is **4 short of disk today** (78) precisely because it forgot the MetaSound folder. DELETE makes that sentence **true** |
| `Content/` 643 → **639** | Yes — cosmetic | `AGENTS.md:41`, `AGENTS.md:603`, `README.md:298` quote `643`. Three doc lines to re-measure and update. **Not a build or test dependency** |
| 4 SFX `.uasset` lose their only referencer | Yes — cosmetic | already 0 runtime referencers (§4); they were never opened by the shipping build |

⛔ **Not done, and not in this lane's gift:** the actual deletion, the `643 → 639` doc
re-measurement, and the **54 already-orphaned `SFX`/`Music` `.uasset` packages** — a
separate and larger question that this report deliberately does not decide.

---

## 6. The comment at `GNAudioDirector.h` — **already corrected**, and here is the last edit

The brief asks whether the misleading comment "the MetaSound families" should be fixed
**regardless of the decision**, and where. **It already has been**, on **2026-10-04**,
commit **`79800e6`**.

`git blame -L 35,41 --date=short -- Source/GrandpaNight/GNAudioDirector.h`:

```
79800e65 (Ignat 2026-10-04 35) // ⛔ "the MetaSound families" WAS ITSELF THE FICTION, and it has been cut rather
79800e65 (Ignat 2026-10-04 36) // than corrected, because it invented a consumer that does not exist. Measured
79800e65 (Ignat 2026-10-04 37) // 2026-10-04 against the four `MS_GN_*` assets in Content/Audio/MetaSound/:
79800e65 (Ignat 2026-10-04 38) // ZERO of the 11 contract parameters bound, 1 of 6 footstep waves bound, ZERO C++
79800e65 (Ignat 2026-10-04 39) // references and ZERO level references. They are ORPHANS. Naming them here as
79800e65 (Ignat 2026-10-04 40) // something this header's own paragraph had to account for is what told the next
79800e65 (Ignat 2026-10-04 41) // reader they sat on the playback path, and they do not.
```

**The brief's line number is stale.** It points at `GNAudioDirector.h:29`, and `:29` now
reads `// attenuation curves), while THIS subsystem decodes loose PCM at runtime and never`.
The phrase `MetaSound families` appears **0 times** as a live claim anywhere in `Source`
— its single occurrence is the retraction itself at `:35`. The stale pointer is exactly
the failure mode `AGENTS.md` §2.4 warns about: **a wrong `file:line` reads as evidence.**

### So: should the comment be corrected regardless? — Two answers, and they differ

**Answer A — the misleading claim: NO further action.** It is already cut and replaced
with an accurate retraction. There is nothing left to correct. This part of the brief is
done, and re-doing it would be the third rewrite of a comment that is currently correct.

**Answer B — the number inside the retraction: YES, one edit remains.** `:38` says
`ZERO of the 11 contract parameters`. §3 measured that number as **8 slots / 7 distinct
names**. The retraction is the one place a reader will look for the figure, so a wrong
figure there is worse than no figure. **This is the single edit I recommend, and it is a
one-word change in a comment, not a code change.**

### Exact replacement wording

**Edit 1 — `GNAudioDirector.h:38`**, replacing the whole line:

```cpp
// ZERO of the 8 contract parameter slots bound (7 distinct names —
// audio_execution_plan.md §2.2, :63-68), 1 of 6 footstep waves bound, ZERO C++
```

> Rationale for dropping the parenthetical count in the second clause: "8 slots (7 names)"
> is two numbers for one fact, and the second is trivia. The slot count is the one a reader
> can check against the plan table.

**Edit 2 — `GNAudioDirector.h:22`**, optional and independently correct *only after* §5's
deletion lands. Today it reads `holds 74 .uasset` against a measured **78**; the
discrepancy is exactly the four MetaSounds. Either:

- after DELETE: leave `:22` untouched — it becomes true — or
- before/without DELETE: change `holds 74` → `holds 78`.

⛔ **Do not "fix" `:22` to 78 and then delete the assets.** That sequence leaves the header
wrong in the other direction. Pick one.

---

## 7. What a future lane should NOT re-derive

This audit cost six instrument builds and one self-inflicted bug. Recording the traps so
the next reader does not repeat them:

1. **A `.uasset` names itself.** Any "is this asset referenced?" query must subtract
   self-references, and **must compare full paths, not base names** — `Content\Audio_Lossy\SFX\`
   holds a second package per name. Getting this wrong reported all 61 assets as
   self-referenced.
2. **Substring names manufacture references.** `Distant_Thunder` is a prefix of
   `Distant_Thunder_Close`; a naive `IndexOf` invents a consumer that does not exist. A
   word-boundary test is mandatory. It removed one phantom reference here.
3. **`rg` is not installed on this machine**, and `Select-String -AllMatches` returns an
   empty `.Matches` on genuinely present text. `AGENTS.md` §2.4 records both; both are
   still true, and both are why this report uses `[System.IO.File]::ReadAllLines` /
   `ReadAllBytes` throughout.
4. **A `.uasset` name-table scan proves absence, not liveness.** It cannot tell a
   referenced-but-unloaded asset from a stale name-table entry left by a deleted
   reference. Here that limitation is harmless — the claim being made is *absence*, which
   is the direction the instrument is sound in. It would **not** be harmless for a claim
   that an asset IS live.
5. **The "11 contract parameters" number had no origin.** It is in `GNAudioDirector.h:38`
   and in two places in `Research\`, and it matches nothing in the plan it cites. This is
   the AGENTS.md §2.4 pattern at its purest: **a number that arrived with a citation
   attached and was never checked against it.**

---

## 8. Verdict in one table

| Question | Answer | Confidence |
|---|---|---|
| Are the four MetaSounds orphans? | **Yes** — 0 C++, 0 config, 0 level, 0 asset-to-asset, 0 runtime | **HIGH**, four independent instruments, all controlled |
| What plays audio today? | `UGNAudioDirector` streams loose `.wav` → `USoundWaveProcedural`/`UGNFloatProceduralWave` → `UAudioComponent`. **No `UAsset` on the playback path at all.** | **HIGH**, source + boot log |
| Contract size | **8 slots / 7 distinct names** — not 11 | **HIGH**, re-derived from `audio_execution_plan.md:63-68` |
| Recommendation | **DELETE the four** | — |
| Would DELETE break anything? | **No build, no test, no level, no runtime audio.** It makes `GNAudioDirector.h:22` true and forces a `643 → 639` doc re-measure | **HIGH** |
| Is `GNAudioDirector.h:29` misleading? | **It was — and it is already fixed** (commit `79800e6`, 2026-10-04). The brief's line number is stale; `:29` no longer contains the phrase | **HIGH**, `git blame` |
| Is anything still wrong in that comment? | **Yes — one number.** `:38`'s "11" should read "8 slots (7 distinct names)" | **HIGH**, §3 |
| Bonus defect found | **Player footsteps never play.** `OnFootstepTaken` is a `BlueprintImplementableEvent` with **0 implementers** in all 643 packages; the only caller is the console command `gn.audio.step`. Separate lane, bigger than this one | **MEDIUM-HIGH** — the implementer scan has a known limit (a Bytecode-only reference could in principle evade a name scan) |

---

*Lane W7-3, 2026-10-05. Read-only. No asset, level, config or source file was modified;
nothing was deleted. Every `file:line` above was produced by a command run in this
session, and every absence was preceded by a positive control on the same corpus.*

