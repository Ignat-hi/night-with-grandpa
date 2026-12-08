# Docs pointer audit — `docs/topic/*.md` → `Source/`, `Config/`, `Audio/`, `Content/`

**Measured:** 2026-12-07 15:55 local. **Tree:** working tree (multiple source files modified by
parallel review lanes; see §0). **Scope:** all `file:line` citations in the nine `docs/topic/*.md`
files that resolve into `Source/`, `Config/`, `Audio/` or `Content/`. Citations into engine source
(`Runtime\…`, `Engine/…`, `E:\fortnite\UE_5.9\…`), `_staging\…` and `Saved\…` were excluded per
the lane brief; `levels-and-art.md`, `licensing-and-provenance.md` and `tooling-contracts.md`
contain **zero** in-scope citations.

**Method.** Extracted with
`(GNThreat|GNCharacter|GNAudioDirector|GNVoiceSubsystem|GNCutsceneEndpoint|GNCutsceneReceiver|GNShotDirector|GrandpaNightGameMode|GNGameUserSettings|GNCutsceneEndpointTests)\.(cpp|h):[0-9]+` and
`(Config[/\\])?(DefaultEngine|DefaultDeviceProfiles)\.ini:[0-9]+`; every cited line was then
opened in the working tree (`awk NR==…`), and every claimed construct was located by symbol grep
rather than by arithmetic on old pointers. Each correct pointer below was re-read from the file in
this session.

> ⛔ **Tree-state caveat, and it is load-bearing.** `git status` at measurement time listed
> `GNThreat.cpp`, `GNCharacter.cpp/.h`, `GNAudioDirector.cpp/.h`, `GNCutsceneEndpoint.*`,
> `GNShotDirector.cpp`, `GrandpaNightGameMode.cpp/.h`, `GNUIVoiceSubsystem.*` and both configs as
> modified in the working tree, and several review lanes were still editing. Line counts at this
> snapshot: GNThreat.cpp **2380** (HEAD 2369), GNCharacter.cpp **2943** (HEAD 2368),
> GNCharacter.h **1758** (HEAD 1475), GNAudioDirector.cpp **3543** (HEAD 3541),
> GrandpaNightGameMode.cpp **3633** (HEAD 3608), GrandpaNightGameMode.h **1278** (HEAD 1248),
> GNVoiceSubsystem.cpp **962** (HEAD 958), GNVoiceSubsystem.h **298** (HEAD 292),
> GNShotDirector.cpp **692** (HEAD 690), DefaultEngine.ini **938** (HEAD 938).
> **Re-derive after the wave commits.** The HEAD cross-check in §8 shows most of these defects
> predate the wave and are not merely working-tree drift.

---

## 1. Counts by category

| Category | Count |
|---|---:|
| VALID (cited line contains the claimed construct) | **15** |
| HISTORICAL-CORRECT (doc itself flags the pointer as the *old wrong* one; it is indeed wrong) | **3** |
| WRONG-LINE (construct exists elsewhere in the same file) | **87** |
| PHANTOM (construct absent from the file entirely) | **3** |
| CLAIM-FALSE (the line exists, but the claim attached to it is now false) | **6** |
| PAST-EOF (cited line is beyond end of file) | **0** |
| UNCHECKABLE (binary / needs a tool) | **0** |
| **Total in-scope citations** | **114** |

Per doc: ai-and-npc 9 · audio-and-music 13 · build-and-toolchain 2 · horror-mechanics 12 ·
known-false-claims 66 · rendering-and-dlss 12.

No citation in the nine files points into `Content/` or `Audio/` at a line (0 `.uasset:NN`,
0 `.wav:NN`); all in-scope pointers are into `Source/` and `Config/`.

---

## 2. `ai-and-npc.md` (9 citations: 4 VALID, 2 HISTORICAL, 3 WRONG-LINE)

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 14 | `Character/GNCharacter.cpp:47` | WRONG-LINE | `}` — end of a switch; `InitCapsuleSize(34.0f, 82.0f)` is at **:54** | `:54` (HEAD `:47` — this one was clean at HEAD and drifted in the working tree) |
| 22 | `GNThreat.cpp:51-57` | WRONG-LINE | Comment about `MoveToLocation` failure and `threat nav projection FAILED … snap_radius=200cm`; **not** the `IsAlreadyBound` guard | `:1495-1497` (`!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(…)` / `AddDynamic`) |
| 403 | `GNThreat.cpp:538` | WRONG-LINE | Comment about `bWalkableFloor`; `bool bLooping = true;` is at **:1706** | `:1706` |

VALID: `:11` and `:70` `GNThreat.cpp:891` (`InitCapsuleSize(44.0f, 98.0f)`);
`:19` `Config/DefaultEngine.ini:936` (`+SupportedAgents=(…AgentRadius=44.000000,AgentHeight=196.000000…)`);
`:266` `GNThreat.cpp:1171-1172` (`DesiredMeshPath = "/Game/GN_Character/GN_Grandpa_v43…"`).

HISTORICAL-CORRECT: `:16` `GNThreat.cpp:44` (line is `default: return TEXT("Unknown");`) and
`:17` `GNThreat.cpp:563` (line is a `TEXT("dist=…")` format) are both cited **as examples of old
wrong pointers** and are indeed not `InitCapsuleSize`.

---

## 3. `audio-and-music.md` (13 citations: 1 CLAIM-FALSE, 1 PHANTOM, 11 WRONG-LINE)

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 21 | `GNVoiceSubsystem.cpp:487` | WRONG-LINE | Comment about the voice-manifest acceptance log; `PlayVoiceLine` is at **:541**, `NewObject<USoundWaveProcedural>` at **:615** | `:541` / `:615` (HEAD `:537` / `:611`) |
| 23 | `GNThreat.cpp:371` | WRONG-LINE | `Folded = Gate->Folded;` — the voice-id switch is at **:1557-1590** (ids `:1562/:1567/:1573/:1578`, call `:1590`) | `:1562` etc. / call `:1590` |
| 117 | `DefaultEngine.ini:26` | WRONG-LINE | `ReverbPlugin=Resonance Audio`; `AudioMaxChannels=32` is at **:22** | `:22` |
| 124 | `DefaultEngine.ini:620` | WRONG-LINE | Config comment; `+QualityLevels=(…MaxChannels=32)` is at **:649** | `:649` |
| 134 | `DefaultEngine.ini:654` | WRONG-LINE | Same comment block; the QualityLevels line is at **:649** | `:649` |
| 137 | `GNAudioDirector.h:62-72` | WRONG-LINE | UE 5.9 format facts (SPEAKER_Count/16-bit); the corrected voice-cap statement is at **:84-93** | `:84-93` |
| 149 | `DefaultEngine.ini:28` | WRONG-LINE | Comment about `OcclusionPlugin`; `SpatializationPlugin=Resonance Audio` is at **:24** | `:24` |
| 161 | `GNAudioDirector.cpp:1765` | WRONG-LINE | `music one-shot REFUSED …not-in-music-lane` warning; `Settings.bEnableOcclusion = false;` is at **:2424** (second at `:2434`) | `:2424` (HEAD `:2422`) |
| 405 | `GNVoiceSubsystem.cpp:25` | WRONG-LINE | `// Helpers`; the stream-from-disk statement is the file header **:2**, `LoadPcmFromDisk` at **:494** | `:2` / `:494` (HEAD `:490`) |
| 408 | `DefaultEngine.ini:500` | WRONG-LINE | DLSS FG-preset comment; `DefaultAudioCompressionType=PCM` is at **:707** | `:707` |
| 412 | `DefaultEngine.ini:506` | **PHANTOM** | The file contains **no `AudioMixerMaxChannels` at all**; the whole `[/script/AudioMixer.AudioMixerSettings]` block was removed, with the removal note at **:710-716** | — |
| 460 | `GNAudioDirector.h:29` | **CLAIM-FALSE** | Line 29 is the PCM/attenuation comment. The phrase “the MetaSound families” now appears **only at :35**, where it is explicitly retracted (“WAS ITSELF THE FICTION, and it has been cut”). The doc's present-tense “already calls them … which misleads” is no longer true | `:35` (retraction) |
| 489 | `GrandpaNightGameMode.h:320` | WRONG-LINE | Comment about the park's y-span; `RealSecondsPerGameHour = 60.0f` is at **:446** | `:446` (HEAD `:416`) |

**Bare continuations on these lines, outside the extraction regex, also wrong:**
`:149`'s `:30` is `ReverbPlugin` at **:26**; `:471 bSpatializeAllSources=True` is **not a setting
in the file at all** — the string occurs once, inside a comment listing non-properties, at **:598**
(the audio lane's own `GNAudioDirector.cpp:2184-2200` records this).

---

## 4. `build-and-toolchain.md` (2 citations: 2 WRONG-LINE)

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 269 | `GNThreat.cpp:51-57` | WRONG-LINE | Nav-projection comment; `IsAlreadyBound` guard is at **:1495-1497** | `:1495-1497` |
| 302 | `DefaultEngine.ini:308-311` | WRONG-LINE | `r.GPUCrashDebugging`, `vr.InstancedStereo`, `r.MobileHDR`, `vr.MobileMultiView`; the DLSS package + SHA256 record is at **:372** (`2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip, SHA256 05830BA4...`) | `:372` |

(`:256` `ScriptDelegates.h:1551` is engine source and out of scope.)

---

## 5. `horror-mechanics.md` (12 citations: 12 WRONG-LINE)

All twelve point at a file that has grown a large documentation block since they were written.
`GNCharacter.h` is **1758** lines in the working tree (HEAD 1475); `GNCharacter.cpp` is **2943**
(HEAD 2368). The values are all present; only the pointers are wrong.

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 32 | `GNCharacter.h:165` | WRONG-LINE | `*` inside the key-choice comment; `FlashlightIntensity = 26000.0f` is at **:980** | `:980` (HEAD `:834`) |
| 33 | `GNCharacter.h:169` | WRONG-LINE | `* nowhere in the project…`; `FlashlightRange = 2400.0f` is at **:984** | `:984` (HEAD `:838`) |
| 34 | `GNCharacter.h:174` | WRONG-LINE | `TObjectPtr<UInputAction> PeekAction;`; `WalkSpeed = 240.0f` is at **:1103**, `SprintSpeed = 400.0f` at **:1115** | `:1103` / `:1115` (HEAD `:957`/`:969`) |
| 35 | `GNCharacter.cpp:68` | WRONG-LINE | `Flashlight->SetAttenuationRadius(2800.0f);`; `MaxWalkSpeedCrouched = 110.0f` is at **:80** | `:80` (HEAD `:73`) |
| 36 | `GNCharacter.cpp:112` | WRONG-LINE | Comment in the jump derivation; `JumpZVelocity = 480.0f` is at **:163** | `:163` (HEAD `:156`) |
| 37 | `GNCharacter.cpp:124` | WRONG-LINE | Comment; `bCanWalkOffLedges = true;` is at **:175** | `:175` (HEAD `:168`) |
| 38 | `GNCharacter.h:267` | WRONG-LINE | `/** Seconds the current hide has lasted…`; `CrouchedNoiseMultiplier = 0.45f` is at **:1615** | `:1615` (HEAD `:1332`) |
| 39 | `GNCharacter.cpp:240-247` | WRONG-LINE | `MakeAction(GNIA_Sprint/Jump)` + modifier comment; the sprint gate is `ApplySprintGait`, condition at **:757-767** | `:757-767` |
| 40 | `GNCharacter.cpp:156-157` | WRONG-LINE | Comments in the jump argument; the 12 s linear recovery is at **:693-694** (`RecoveryRate = SprintStaminaPool / SprintStaminaRecovery`) | `:693-694` |
| 41 | `GNCharacter.cpp:42` | WRONG-LINE | `case EGNBatteryBand::Low:`; `InitCapsuleSize(34.0f, 82.0f)` is at **:54** | `:54` (HEAD `:47`) |
| 59 | `Source/GrandpaNight/Character/GNCharacter.cpp:130` | WRONG-LINE | Comment; the `InitializeInputBootstrap()` call is at **:181**, definition `:184` | `:181` (HEAD `:174`) |
| 108 | `GNCharacter.h:167` | WRONG-LINE | `* "укрытие / задержать дыхание"…`; `SprintStaminaRecovery = 12.0f` is at **:1128** | `:1128` (HEAD `:982`) |

Bare continuations in the same doc: `:120` (`AirControl = 0.30f`) is **:171** (HEAD `:164`);
`:185` (`SprintSpeed`) is **:1115** (HEAD `:969`); `:75`/`:393`/`:523` accessors and
`:189`/`:194` are all shifted likewise. `:56`'s `AttenuationRadius = 2800` is now at
`GNCharacter.cpp:68`.

---

## 6. `known-false-claims.md` (66 citations: 11 VALID, 1 HISTORICAL, 4 CLAIM-FALSE, 50 WRONG-LINE)

### 6.1 WRONG-LINE and CLAIM-FALSE

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 131 | `DefaultEngine.ini:308-311` | WRONG-LINE | `r.GPUCrashDebugging`/`vr.*`; DLSS zip+SHA record at **:372** | `:372` |
| 178 | `DefaultDeviceProfiles.ini:278-280` | **CLAIM-FALSE** | The comment says VSM cost is `r.Shadow.Virtual.Enable` in the **`[ShadowQuality@N]`** groups, not `sg.*`. The doc's “claims VSM is in the `sg.*` groups — false” no longer describes the file | `:278-280` (text needs rewording, not re-pointing) |
| 299 | `GrandpaNightGameMode.cpp:196` | WRONG-LINE | `//`; the `audio director up … resolve=…` format string is at **:1004** | `:1004` (HEAD `:982`) |
| 340 | `Config\DefaultEngine.ini:618-620` | **CLAIM-FALSE** | The config **now retracts** the exact text the doc calls “subtly wrong”: `:616` “SAYING THEY 'AGREE' WAS THE BUG”, `:620` “comment that used to sit here ('8 is the real ceiling…')”. QualityLevels is `MaxChannels=32` at **:649** | `:613-620` + `:649`; the doc sentence needs a dated retraction |
| 367 | `GNVoiceSubsystem.cpp:487` | WRONG-LINE | Manifest-log comment; `PlayVoiceLine` at **:541** | `:541` |
| 368 | `GNThreat.cpp:371` | WRONG-LINE | `Folded = Gate->Folded;`; voice ids at **:1562/:1567/:1573/:1578**, call **:1590** | `:1562` etc. |
| 520 | `DefaultEngine.ini:26` | WRONG-LINE | `ReverbPlugin=Resonance Audio`; `AudioMaxChannels=32` at **:22** | `:22` |
| 571 | `GNVoiceSubsystem.h:79` | WRONG-LINE | Blank/`UENUM` region; `DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam` is at **:91**, `BlueprintAssignable` at **:191** | `:91` / `:191` (HEAD `:85`/`:185`) |
| 572 | `GNThreat.h:246-253` | WRONG-LINE | UHT/test-access comment for `UpdateWanderAnimHysteresis`; the `BlueprintImplementableEvent`s are at **:304-311** | `:304-311` |
| 572 | `GNThreat.cpp:501` | WRONG-LINE | `: FString(TEXT(" nav_mesh=n/a"));`; the BIE calls are `OnAttackLunge` **:1654**, `OnScaredOff` **:1684**, `OnStateChanged` **:1693** | `:1654`/`:1684`/`:1693` |
| 579 | `GNThreat.h:226` | **CLAIM-FALSE** | **`PlayAnim` IS a `UFUNCTION` now**: `:226` is `UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")`, `:227` the declaration. The doc's “not a `UFUNCTION`” is refuted by the current header | `:226-227` (claim must be withdrawn) |
| 579 | `GNThreat.cpp:1151` | WRONG-LINE | Comment about a BeginPlay write; `PlayAnim` call sites are **:1749** and **:2170**, definition **:1752** | `:1749` / `:2170` |
| 584 | `GNThreat.cpp:1401-1427` | WRONG-LINE | Face-yaw / sequence-resolution code; the hysteresis gate is **:2144-2172**, `PlayAnim(..., true)` at **:2170** | `:2144-2172` |
| 595 | `GNThreat.cpp:596` | WRONG-LINE | `* GNNavProbeExtentCm is used deliberately…`; `SetAnimationMode(EAnimationMode::AnimationSingleNode)` is **:1788**, the mode/`live=` log **:1802-1809** | `:1788` / `:1802-1809` |
| 596 | `GNThreat.cpp:610-611` | WRONG-LINE | Projection-extent comment; `SingleNodeInstance = ThreatMesh->GetSingleNodeInstance()` and `LiveAsset` are **:1802-1803**, log **:1804-1809** | `:1802-1809` |
| 607 | `GrandpaNightGameMode.cpp:313-315` | WRONG-LINE | Comment on `PlayerStart` naming; the `// PIE logged this line verbatim, twice…` comment is **:1379-1380** | `:1379-1380` (HEAD `:1354`) |
| 609 | `GNThreat.cpp:46` | WRONG-LINE | `}`; the quoted `threat nav projection FAILED … snap_radius=200cm` comment is **:51-57** (exact text `:55`) | `:51-57` |
| 610 | `GrandpaNightGameMode.cpp:406` | WRONG-LINE | Comment about `BP_Threat_C_0`; the live `rungs=(%.0f,%.0f,%.0f)cm reason=%s` format is **:1511** | `:1511` (HEAD `:1486`) |
| 755 | `GrandpaNightGameMode.cpp:313-315` | WRONG-LINE | Same `PlayerStart` comment; the false source comment is **:1379-1380** | `:1379-1380` |
| 997 | `GrandpaNightGameMode.cpp:1819-1821` | WRONG-LINE | Comment about dying after sunrise; `TActorIterator<AGNShotDirectorActor>` is **:3103-3105** | `:3103-3105` (HEAD `:3078`) |
| 998 | `GNCutsceneReceiver.cpp:789` | WRONG-LINE | `Cast`/`TObjectPtr` comment; the “payload is INERT” log string is **:940** | `:940` |
| 1197 | `GrandpaNightGameMode.cpp:950-961` | WRONG-LINE | Audio-director two-step helper; `ResolveWin(FName(TEXT("dawn_timer")))` is **:1812** (comment **:1990-1993**) | `:1812` (HEAD `:1787`) |
| 1297 | `GNThreat.cpp:1190` | WRONG-LINE | `MeshComp->GetSkeletalMeshAsset()->GetName() : TEXT("<none>")`; `SetAnimationMode(AnimationSingleNode)` is **:1788** | `:1788` |
| 1298 | `GNThreat.cpp:1204` | WRONG-LINE | Comment about a test log line; `live=` read-back is **:1802-1809** | `:1802-1809` |
| 1309 | `GNThreat.h:226` | **CLAIM-FALSE** | Same as `:579` — `PlayAnim` is now a `BlueprintCallable` `UFUNCTION` at `:226-227` | `:226-227` |
| 1310 | `GNThreat.cpp:1151` | WRONG-LINE | Comment; call sites **:1749**/**`:2170** | `:1749` / `:2170` |
| 1312 | `GNThreat.h:200` | WRONG-LINE | `// GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Walk}`; the `absent: PlayAnim…` line is **:201** (off by one) | `:201` |
| 1314 | `GNThreat.h:276` | WRONG-LINE | `UPROPERTY AnimStalk`; the three `BlueprintImplementableEvent`s are **:304** (`OnStateChanged`), **:307** (`OnAttackLunge`), **:310** (`OnScaredOff`) | `:304`/`:307`/`:310` |
| 1319 | `GNThreat.cpp:1401-1427` | WRONG-LINE | Face-yaw/sequence resolution; hysteresis **:2144-2172** | `:2144-2172` |
| 1331 | `GNThreat.cpp:1266` | WRONG-LINE | Capsule-top comment; `OnPerceptionUpdated` is **:1864** | `:1864` |
| 1334 | `GNThreat.cpp:1293` | WRONG-LINE | `TEXT("[GNLog] threat mesh scale …")`; `bLoudEnoughToCharge` is **:1891** | `:1891` |
| 1335 | `GNThreat.cpp:1295` | WRONG-LINE | Mesh-scale `TEXT(…)` continuation; `bLoudEnoughToStalk` is **:1893** | `:1893` |
| 1336 | `GNThreat.cpp:1303` | WRONG-LINE | Comment on `SetCollisionProfileName`; `SetState(EGNThreatState::Charge)` is **:1901** | `:1901` |
| 1340 | `GNCharacter.cpp:1620` | WRONG-LINE | Comment on flashlight modulation; `ReportNoiseEvent` call sites are **:2856** and **:2861** | `:2856` / `:2861` (HEAD `:2291`/`:2296`) |
| 1340 | `GNCharacter.h:1054` | WRONG-LINE | Blank; `FootstepNoiseLoudness = 0.55f` is **:1611** | `:1611` (HEAD `:1328`) |
| 1348 | `GNThreat.cpp:1608` | WRONG-LINE | Comment “SetState is the single funnel…”; the flashlight-lethal `SetState(EGNThreatState::Attack)` is **:2264** (proximity kill `:2323`) | `:2264` |
| 1352 | `GrandpaNightGameMode.cpp:1499-1500` | WRONG-LINE | Nav-projection retry `UE_LOG`; the `chase start … expectedState=%s` log inside `StartChaseBeat` (definition `:2561`) is **:2626** | `:2626` (HEAD `:2601`) |
| 1363 | `GNShotDirector.cpp:139` | WRONG-LINE | Blank line; `AGNShotDirectorActor::PlayCutscene` definition is **:142** | `:142` (HEAD `:140`) |
| 1364 | `GNShotDirector.h:161` | WRONG-LINE | `UPROPERTY(EditAnywhere…)`; the `bool PlayCutscene(FName)` declaration is **:185** | `:185` |
| 1369 | `GrandpaNightGameMode.cpp:1819-1821` | WRONG-LINE | Post-sunrise comment; `TActorIterator<AGNShotDirectorActor>` is **:3103-3105** | `:3103-3105` |
| 1375 | `GNCutsceneReceiver.cpp:789` | WRONG-LINE | `Cast` comment; inert-payload string **:940** | `:940` |
| 1711 | `Config\DefaultEngine.ini:814` | WRONG-LINE | Comment about `FNavDataConfig`; `bForceRebuildOnLoad=True` is **:888** (the doc's own 2026-12-07 addendum says 888 — the body sentence was not updated) | `:888` |
| 1763 | `Config\DefaultEngine.ini:896` | WRONG-LINE | `bShouldDiscardSubLevelNavData=True`; `bCanJump=False` is inside the `+SupportedAgents=(…)` entry at **:936** | `:936` |
| 1876 | `Source\GrandpaNight\GNAudioDirector.cpp:1853-1904` | WRONG-LINE | Music-trim / ear-mode code; the attenuation-ordering block (with the engine ctor quote and the fix) is **:2416-2500** | `:2416-2500` (HEAD `:2414-2498`) |
| 1905 | `GNAudioDirector.cpp:1876-1879` | WRONG-LINE | `AudioComponent.h` low-pass comment; “Too wet and completely flat” is **:2473** | `:2473` (HEAD `:2471`) |
| 1945 | `GNAudioDirector.cpp:1926-1929` | WRONG-LINE | `EAR mode=…` log; “exactly one place, ActiveSound.cpp:2055” is **:2523** | `:2523` (HEAD `:2521`) |
| 2048 | `Source\GrandpaNight\GNCutsceneEndpoint.h:163-169` | WRONG-LINE | `PlayCutsceneByName` doc comment; the quoted “WAS 'A test asserts this is > 0' … RETRACTED” text is **:228-238** | `:228-238` |
| 2057 | `GNCutsceneEndpoint.h:236-243` | WRONG-LINE | The equality criterion comment; the `MirroredUpToSeconds was seeded 0.0. So the first window was (0.0, Now]` text is **:331-340** | `:331-340` |
| 2066 | `Source\GrandpaNight\GNCutsceneEndpoint.cpp:711` | WRONG-LINE | `FMovieSceneSequencePlaybackSettings Settings;`; `return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;` is **:958** | `:958` |
| 2075 | `GNCutsceneEndpoint.cpp:659` | WRONG-LINE | A `UE_LOG` refusal branch; `MirroredUpToSeconds = FirstWindowOpenBoundSeconds;` is **:869** | `:869` |
| 2077 | `GNCutsceneEndpoint.h:257` | WRONG-LINE | `CutscenePackagePath` doc; `static constexpr double FirstWindowOpenBoundSeconds = -1.0e9;` is **:354** | `:354` |
| 2078 | `GNCutsceneEndpoint.cpp:810-812` | WRONG-LINE | Script-table load; “The fix is the SEED (FirstWindowOpenBoundSeconds)” is **:1127** | `:1127` |
| 2084 | `GNCutsceneEndpoint.h:171-173` | WRONG-LINE | `StopCutscene` doc; “The criterion is now an EQUALITY…” is **:236-238** | `:236-238` |
| 2086 | `Tests\GNCutsceneEndpointTests.cpp:1544-1546` | WRONG-LINE | `UWorld::CreateWorld` null check; “it held at 6 of 7 for every run…” is **:1748-1749** | `:1748-1749` |

### 6.2 VALID (11)

`:38` `GNThreat.cpp:891`; `:63` `Config/DefaultEngine.ini:935` (`!SupportedAgents=ClearArray`);
`:338` `DefaultEngine.ini:612-613` (the comment block starts at `:613` and re-derives
`SPEAKER_Count=8` at `:617`); `:1007` `GNCutsceneEndpointTests.cpp:389-407` (the three
`Sections > 0` / `CutTrackCount >= 1` / `TestEqual(Bound, Sections)` assertions);
`:1310` `GNThreat.h:205-207` (the “no `BlueprintAssignable` delegate … handover is a
`BlueprintImplementableEvent` call-out” text is verbatim there); `:1682` and `:2023`
`GNCutsceneEndpoint.cpp:179-200` (the block is now **182-232**, but the cited range still overlaps
its core); `:1793` and `:2259` `GNThreat.cpp:965` (`JumpZVelocity = 0.0f`);
`:2021` and `:2023` `GNCutsceneEndpoint.cpp:189` (line 189 is inside the
“CAMERA CUT TRACK IS NOT IN GetTracks()” block that begins at `:183`).

### 6.3 HISTORICAL-CORRECT (1)

`:38` `GNThreat.cpp:44` — cited as the stale pointer for `InitCapsuleSize`; the line is
`default: return TEXT("Unknown");`, so the doc's “was stale” is correct.

---

## 7. `rendering-and-dlss.md` (12 citations: 9 WRONG-LINE, 2 PHANTOM, 1 CLAIM-FALSE)

| doc:line | cited | status | line actually says | correct pointer |
|---|---|---|---|---|
| 28 | `Config/DefaultEngine.ini:15` | WRONG-LINE | `+VulkanTargetedShaderFormats=SF_VULKAN_SM6`; `-D3D12TargetedShaderFormats=PCD3D_SM5` is **:11** | `:11` |
| 55 | `GNGameUserSettings.h:524` | WRONG-LINE | Comment about `r.Streamline.DLSSRR.Enable`; `GetAppliedScalabilityLevel()` is **:947**, definition `GNGameUserSettings.cpp:1149` | `:947` |
| 63 | `DefaultEngine.ini:345-347` | **PHANTOM** | Those lines are `r.GPUSkin.Limit2BoneInfluences` / `r.SupportDepthOnlyIndexBuffers` / `r.SupportReversedIndexBuffers`. There is **no `r.TemporalAA.Upscaler=1` setting** in the file; the string occurs only in a comment at **:407** | `:407` (comment) — setting absent |
| 81 | `DefaultEngine.ini:441-442` | WRONG-LINE | Comment about log line `:2813`; `t.Streamline.Reflex.Enable=1` / `.Mode=1` are **:572-573** | `:572-573` |
| 83 | `DefaultEngine.ini:375` | WRONG-LINE | Comment “Cvar names below were read out of the plugin binaries…”; `r.NGX.DLSSRR.Preset=6` is **:495** | `:495` |
| 90 | `GNGameUserSettings.h:130-132` | WRONG-LINE | DLSS-mode/help-text comment (`DLSSLibrary.h:130-132`); the three FSR enum rows are **:153-155** | `:153-155` |
| 93 | `GNGameUserSettings.cpp:1200` | WRONG-LINE | DLSS-preset help-text comment; the MegaLights writes (`r.MegaLights.EnableForProject` / `.HardwareRayTracing`) are **:2020-2021** (block `:2011-2021`) | `:2020` |
| 94 | `DefaultDeviceProfiles.ini:278-280` | **CLAIM-FALSE** | The file says VSM cost is `r.Shadow.Virtual.Enable` in **`[ShadowQuality@N]`** groups, not `sg.*`; the “claims VSM is in the `sg.*` groups” sentence no longer describes the file | `:278-280` (reword) |
| 176 | `Config/DefaultEngine.ini:370` | WRONG-LINE | `; NVIDIA DLSS 4.5 / Streamline…` comment; `r.NGX.DLSS.Preset=12` is **:490** | `:490` |
| 181 | `DefaultEngine.ini:333-339` | WRONG-LINE | `r.Material.*` / `r.OIT.*` / `r.VRS.*` settings; the `[SystemSettings]` precedence mechanism comment is **:427-438** (`[SystemSettings]` header `:386`) | `:427-438` |
| 196 | `DefaultEngine.ini:333-339` | WRONG-LINE | Same as above | `:427-438` |
| 201 | `DefaultEngine.ini:128` | **PHANTOM** | Line 128 is a comment about `DefaultScalability.ini`; `:130` records “AGENT 2026-09-27 - REMOVED `r.Lumen.HardwareRayTracing.LightingMode=0`”. The setting is **absent**; the only occurrences (`:130`, `:146`, `:149`) are removal/retry comments | — |

---

## 8. HEAD cross-check — these are not only working-tree drift

Spot-checked the committed tree (`git show HEAD:<file>`) for the files whose working-tree line
counts moved. Result: **the same defects exist at HEAD** for the sampled rows.

| claim | doc pointer | at HEAD |
|---|---|---|
| `GNCharacter.cpp` `InitCapsuleSize(34,82)` | `:42` (horror) / `:47` (ai) | **:47** — the ai doc was right at HEAD, horror was wrong; both wrong in the working tree (`:54`) |
| `MaxWalkSpeedCrouched = 110` | `:68` | **:73** |
| `JumpZVelocity = 480` / `AirControl` / `bCanWalkOffLedges` | `:112`/`:120`/`:124` | **:156**/**`:164`**/**`:168** |
| `ReportNoiseEvent` call sites | `:1620`/`:1625` | **:2291**/**`:2296** |
| `GNCharacter.h` flashlight/stamina/noise constants | `:165`/`:169`/`:174`/`:185`/`:267`/`:167`/`:1054` | **:834**/**`:838`**/**`:957`**/**`:969`**/**`:1332`**/**`:982`**/**`:1328` |
| `PlayAnim` call sites | `:1151`/`:1426` | **:1749**/**`:2170`** |
| `OnPerceptionUpdated` | `:1266` | **:1864** |
| `GNVoiceSubsystem::PlayVoiceLine` | `:487` | **:537** |
| `GNVoiceSubsystem.h` delegate | `:79` | **:85** |
| `GNShotDirector.cpp` `PlayCutscene` definition | `:139` | **:140** |
| `DefaultEngine.ini` `AudioMaxChannels=32` | `:26` | **:22** |
| `GrandpaNightGameMode.cpp` audio-director format / dawn win / expectedState / TActorIterator | `:196`/`:950-961`/`:1499-1500`/`:1819-1821` | **:982**/**`:1787`**/**`:2601`**/**`:3078** |

The 2026-12-07 “measured at HEAD” label on `ai-and-npc.md:11/70` and
`known-false-claims.md:63` is borne out (both valid at HEAD and in the working tree). The
`audio-and-music.md` and `rendering-and-dlss.md` config pointers are wrong **at HEAD** too, not
just after the wave's edits.

---

## 9. Items worth the orchestrator's attention beyond line numbers

1. **`audio-and-music.md:412` cites a setting that no longer exists.** `AudioMixerMaxChannels`
   is gone from `DefaultEngine.ini`; the whole `[/script/AudioMixer.AudioMixerSettings]` block was
   removed as dead (removal note `:710-716`). A “probably inert” warning about a deleted line is
   now unverifiable and should be retired.
2. **`audio-and-music.md:460` / `GNAudioDirector.h:29`** — the header sentence the doc warns
   about has been *cut*, not moved: `:35` explicitly says the phrase “WAS ITSELF THE FICTION, and
   it has been cut”. The warning is obsolete.
3. **`known-false-claims.md:340`** — the config now retracts exactly the “the two 8s agree”
   text the doc calls a live subtle error. The doc's sentence needs a dated retraction, not a new
   line number.
4. **`known-false-claims.md:579` and `:1309`** — `AGNThreat::PlayAnim` is now a
   `UFUNCTION(BlueprintCallable)` in the working tree (`GNThreat.h:226-227`). The doc's argument
   (“a plain C++ method, not a `UFUNCTION`”) is refuted by the current header; the surrounding
   conclusion (the anim delegate hypothesis is moot) may still hold, but that premise must be
   re-derived.
5. **`rendering-and-dlss.md:63` and `:201`** — both cite settings that are not in the ini at all
   (`r.TemporalAA.Upscaler`, `r.Lumen.HardwareRayTracing.LightingMode`). The first survives only
   as a comment; the second was explicitly removed on 2026-09-27. No line number can fix these —
   the sentences need rewording.
6. **`known-false-claims.md:178` and `rendering-and-dlss.md:94`** — `DefaultDeviceProfiles.ini`
   no longer makes the `sg.*` claim; both docs are refuting a sentence the file no longer
   contains.

---

## 10. Provenance

- Extraction: `grep -noE` over `docs/topic/*.md` with the two patterns above; total 114.
- Verification: every cited line printed with `awk 'NR==… {printf "%d\t%s\n",NR,$0}'` from the
  working-tree file; every “correct pointer” located by symbol grep in the same file, same
  session.
- Line counts and timestamp: §0 (2026-12-07 15:55).
- No doc was edited; no project file was edited; the only write is this receipt.
