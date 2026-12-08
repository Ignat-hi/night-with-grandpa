# Docs pointer fix — receipt (2026-12-07)

Lane: docs pointer correction. Text-only; no build, no editor, no git writes.
Every pointer below was re-measured in the **current worktree** with
`[System.IO.File]::ReadAllLines`; `worktree` means the dirty tree at the time of writing,
`HEAD` means commit `b0cb55e`. A pointer was only written after printing the line it lands on
and quoting that line here. Sources of flags: `_staging/roadmap/docs_pointer_audit.md` §§2-7,
`_staging/roadmap/docs_verify_receipt.md`, and the pointer receipts
`_staging/roadmap/ptrs_gnthreat.md`, `ptrs_gncharacter.md`, `ptrs_gamemode_menu.md`,
`ptrs_audio_settings.md`, plus the lane brief's Tasks 3 and 4.

---

## TASK 1 — `Source/GrandpaNight/Tests/GNSubtitleTests.cpp` (comment-only)

Applied the five exact old→new replacements from
`_staging/roadmap/subtitle_test_comment_patch.md` (patches 1, 2, 2b, 2c, 3), matching on
content including TAB indentation.

What the new comments now say:

- **Patch 1** (~line 45-55): the acceptance-grep block names `manifest_s`, `drift_ms`,
  `component=1 playing=1 buffered_bytes=...`, and explains that `component=` was renamed from
  `audible=` in `ce1fa9e` (`GNVoiceSubsystem.cpp:662-669`, emitted at `:670`).
- **Patch 2** (~:1040): `grandpa_04` is NOT the widest split — 2.360 vs 2.771 s, 0.411 apart;
  the widest row is `grandma_03`, 2.039 vs 3.706 s = 1.667 s, citing `GNSubtitleWidget.h:83-86`.
- **Patch 2b** (~:857-859): the same correction as a 3-line block in `FGNVoiceLanguageSwitchTest`.
- **Patch 2c** (~:1082): "This row's live gap is 2.360 s vs 2.771 s (0.411 s); the widest row …
  grandma_03 … 1.667 s gap."
- **Patch 3** (~:1006): "carries component=0 playing=0".

Verification (`Select-String`, actual output, not the contract's expectation):

| pattern | hits | lines |
|---|---|---|
| `audible=` | **1** | `50: // was renamed from \`audible=\` in ce1fa9e, and it means "a component exists", not` |
| `5\.93` / `3\.07` | **2** | `859: // 2.039 vs 3.706 s. The 5.93/3.07 pair was the superseded XTTS-era table.` and `1042: // 2.360 s RU against 2.771 s EN, 0.411 s apart. (The 5.93/3.07 quoted here was` |

⛔ **The patch receipt's "expect 0 hits" contract cannot coexist with its own new text.** Both
patterns are now present only as the intentional historical mentions inside the new comments;
every old assertion-site occurrence is gone (the pre-patch hits at the assertion blocks are not
in the file any more). Reported, not "fixed" by deleting the explanatory text.

---

## TASK 2 — pointer corrections

### `AGENTS.md`

Flagged by the pointer receipts and the lane brief. All edits are additive/dated; retraction
history ("was cited as") is preserved.

| § | Old pointer | New pointer (worktree) | Line relied on (verbatim) |
|---|---|---|---|
| Banner | suite of record `270 found / 269 Success / 1 Fail` | **287 / 286 / 1**, `-nullrhi`, MISSING 0, `_staging/testrun_w9_final_nullrhi.log.copy` | see Task 3 |
| §1 | `GNCharacter.cpp:226-233` + `:318` (9 actions), `:861-880` (13 binds) — HEAD | added worktree pair: **2 943 lines**, **10** actions `:233-241` + `:331`, **14** binds `:972-996`; HEAD pair retained as HEAD | `:233: MoveAction = MakeAction(TEXT("GNIA_Move"), EInputActionValueType::Axis2D);` … `:331: MenuAction = MakeAction(TEXT("GNIA_Menu"), …)`; `:972: EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AGNCharacter::HandleMove);` |
| §4 Works | `GNCharacter.cpp:219-226`/`:261`/`:689-708` | HEAD `:226-233` + `:318` / `:861-880`; worktree `:233-241` + `:331` / `:972-996`; old numbers recorded as wrong | same lines as above |
| §4 v43 row | `GNThreat.cpp:1131` (mesh path) | `:1172` | `:1172: TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");` |
| §4 v43 row | `:1150` (`SetSkeletalMesh`) | `:1191` | `:1191: MeshComp->SetSkeletalMesh(V43);` |
| §4 v43 row | guard `:1138-1145`, `LoadObject :1146` | `:1179-1186`, `:1187` | `:1179: else if (MeshComp->GetSkeletalMeshAsset() != nullptr &&` … `:1187: else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))` |
| §4 Chaos Cloth | mesh **325.1 cm**, scale **0.5906**, "correct reimport yields 1.0" | mesh **181.9 cm**, capsule **196 cm**, scale **1.0777** (`196/181.9`), block `GNThreat.cpp:1275-1296`; "yields 1.0" **refuted** | `:1285: const double Scale = TargetHeightCm / MeshHeightCm;`; log line quoted in Task 4 |
| §4 Stalk/Charge | `OnPerceptionUpdated :1759` | `:1864` | `:1864: void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)` |
| §4 Stalk/Charge | gates `:1787`/`:1788` | `:1891-1892` (Charge) / `:1893` (Stalk) | `:1891: const bool bLoudEnoughToCharge = bChargeOnLoudNoise`; `:1893: const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;` |
| §4 Stalk/Charge | `ReportNoiseEvent :1693`/`:1698` | `GNCharacter.cpp:2856`/`:2861` (HEAD `:2291`/`:2296`) | both are the emitters; measured in the worktree |
| §4 Stalk/Charge | flashlight kill `:1608` | `GNThreat.cpp:2264` | `:2264: SetState(EGNThreatState::Attack);` |
| §4 Stalk/Charge | `expectedState` `GrandpaNightGameMode.cpp:1500` | `:2626` | `:2626` is the `chase start … expectedState=%s` format string |
| §4 Animation | `GNThreat.h:226` as plain method; `:1644`/`:2038` | `GNThreat.h:226-227` (`UFUNCTION(BlueprintCallable)` + decl); call sites `:1749`/`:2170` | `:226: UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")`; `:1749: PlayAnim(Sequence, bLooping);` |
| §4 chase row | `GNThreat.cpp:2189` | `:2363` | `:2363` is the 12.0 s StateTimer gate referenced by the w92 receipt |
| §4 pawn row | `GrandpaNightGameMode.cpp:950-961` (win) | `:1812` | `:1812: ResolveWin(FName(TEXT("dawn_timer")));` |
| §4 Settings | `GrandpaNightGameMode.cpp:862` | `:884` (HEAD `:862`) | `:884: Menu->SetCalibrationWidgetClass(...)` |
| §4 Tests | 270/269/1 | **287/286/1**, +17 `GrandpaNight.Defend.*`, RHI **294/291/3** | see Task 3 |

### `README.md`

| Location | Old | New (worktree) | Line relied on |
|---|---|---|---|
| Tests row | 270/269/1 | **287/286/1**, RHI **294/291/3**, +17 Defend tests | Task 3 |
| agent-size line | "44/192" | **44/196** | `GNThreat.cpp:891: InitCapsuleSize(44.0f, 98.0f)` → 44 r / 196 h |
| player capsule | `GNCharacter.cpp:43` | `:54` | `:54: GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` |
| Grandpa capsule | "r 44 / h 192"; `GNThreat.cpp:850` | **r 44 / h 196**; `:891` | `:891: InitCapsuleSize(44.0f, 98.0f);` |
| player capsule (second row) | `GNCharacter.cpp:43` | `:54` | same line |

### `docs/topic/ai-and-npc.md`

| Old | New | Line relied on |
|---|---|---|
| `Character/GNCharacter.cpp:47` | `:54` (HEAD `:47`) | `:54: GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` |
| `GNThreat.cpp:51-57` (IsAlreadyBound) | `:1495-1497` | `:1495-1497` is the `IsAlreadyBound` block (the old range is a nav-projection comment) |
| `GNThreat.cpp:538` | `:1706` | `:1706: bool bLooping = true;` |

### `docs/topic/build-and-toolchain.md`

| Old | New | Line relied on |
|---|---|---|
| `GNThreat.cpp:51-57` | `:1495-1497` | same as above |
| `DefaultEngine.ini:308-311` | `:372` | `:372: ; (2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip, SHA256 05830BA4...E76E0A).` |

### `docs/topic/horror-mechanics.md`

Flagged by `docs_pointer_audit.md` §5 (12 WRONG-LINE). All pointers re-read in the worktree.

| Row | Old | New | Line relied on |
|---|---|---|---|
| Flashlight intensity | `GNCharacter.h:165`; `SetFlashlight :393` | `.h:980`; `GNCharacter.cpp:1625` | `:980: float FlashlightIntensity = 26000.0f;`; `:1625: Flashlight->SetIntensity(bOn ? FlashlightIntensity : 0.0f);` |
| Flashlight range | `.h:169`; accessor `:75`; ctor `:56` | `.h:984`; `.h:333`; `cpp:68` | `:984: float FlashlightRange = 2400.0f;`; `:333: float GetFlashlightRange() const { return FlashlightRange; }`; `:68: Flashlight->SetAttenuationRadius(2800.0f);` |
| Walk/Sprint | `.h:174`, `.h:185` | `.h:1103`, `.h:1115` | `:1103: float WalkSpeed = 240.0f;`; `:1115: float SprintSpeed = 400.0f;` |
| Crouch speed | `cpp:68` | `cpp:80` | `:80: GetCharacterMovement()->MaxWalkSpeedCrouched = 110.0f;` |
| Jump/AirControl | `cpp:112`, `:120` | `cpp:163`, `:171` | `:163: GetCharacterMovement()->JumpZVelocity = 480.0f;`; `:171: GetCharacterMovement()->AirControl = 0.30f;` |
| Ledges | `cpp:124` | `cpp:175` | `:175: GetCharacterMovement()->bCanWalkOffLedges = true;` |
| Crouched noise | `.h:267`, applied `:523` | `.h:1615`, `cpp:2333` | `:1615: float CrouchedNoiseMultiplier = 0.45f;`; `:2333: ComputeGaitLoudness(FootstepNoiseLoudness, CrouchedNoiseMultiplier,` |
| Sprint gate | `cpp:240-247` | `cpp:757-767` | `:757: const bool bWantsSprint = bChaseGateOpen` … `:767: && !IsCrouched();` |
| Stamina | pool/recovery `:189`/`:194`; `cpp:156-157` | `.h:1122`/`.h:1128`; `cpp:693-694` | `:1122: float SprintStaminaPool = 6.0f;`; `:1128: float SprintStaminaRecovery = 12.0f;`; `:693: const float RecoveryRate = SprintStaminaPool / FMath::Max(SprintStaminaRecovery, KINDA_SMALL_NUMBER);` |
| Player capsule | `cpp:42` | `cpp:54` | `:54: GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` |
| Controls paragraph | `cpp:130`, binds `:137-155` | `cpp:181`, `:972-996` | `:181: InitializeInputBootstrap();`; 14 `BindAction` at `:972-996` |
| E row + blockquote | "no code, no binding"; 8 actions / 11 binds | `GNIA_Hide` created `:238`, `MapKey :317`, bound `:988`; worktree 10 actions / 14 binds; 2026-09-30 counts preserved as dated history | `:317: IMC->MapKey(HideAction, EKeys::E);`; `:988: EIC->BindAction(HideAction, ETriggerEvent::Started, this, &AGNCharacter::HandleHideToggle);` |
| Recovery conflict | `.h:167` | `.h:1128` (`CHASE_SPECS.md:100` re-read and stands) | `Research/CHASE_SPECS.md:100` — `SprintStaminaRecovery = 12.0f` s / 12.0 s |

### `docs/topic/audio-and-music.md`

Flagged by `docs_pointer_audit.md` §3 (13 citations).

| Old | New (worktree) | Line relied on |
|---|---|---|
| `GNVoiceSubsystem.cpp:487` (`PlayVoiceLine`) | `:541`; `NewObject<USoundWaveProcedural>` `:615` | `:541: bool UGNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId LineId)`; `:615: ActiveWave = NewObject<USoundWaveProcedural>(GetTransientPackage());` |
| `GNThreat.cpp:371,376,382,387` | `:1562,1567,1573,1578`; call `:1590` | `:1562: Line = EGNVoiceLineId::Grandpa02;` … `:1590: Voice->PlayVoiceLine(Line);` |
| `DefaultEngine.ini:26` (AudioMaxChannels) | `:22` | `:22: AudioMaxChannels=32` |
| `DefaultEngine.ini:620` (QualityLevels) | `:649` | `:649: +QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` |
| `DefaultEngine.ini:654` | `:649` | same line; `:654` is `;` |
| `GNAudioDirector.h:62-72` | `:84-93` | `:84: // * \`AudioMaxChannels=32\` at Config/DefaultEngine.ini:22 is a simultaneous-VOICE` |
| `DefaultEngine.ini:28` / `:30` (plugins) | `:24` / `:26` | `:24: SpatializationPlugin=Resonance Audio`; `:26: ReverbPlugin=Resonance Audio` |
| `DefaultEngine.ini:471 bSpatializeAllSources=True` | **not a setting**; sole occurrence in a comment at `:598` | `:598: ; --- bSpatializeAllSources, bListenerFocusesSources, …`; 1 hit in the whole file |
| `GNAudioDirector.cpp:1765` / `:1775` / comment `:1774` | `:2424` / `:2434` / `:2433`; `bSpatialize` `:2423`/`:2432` | `:2424: Settings.bEnableOcclusion = false;`; `:2434: Settings.bEnableOcclusion = false;`; `:2433: // No occlusion path exists to enable: see PlayEndoOneShot.` |
| `GNVoiceSubsystem.cpp:25` | file header `:2`; `LoadPcmFromDisk :494` | `:2: // Streams WAVs from disk via USoundWaveProcedural, drives subtitles.` |
| `DefaultEngine.ini:500` | `:707` | `:707: DefaultAudioCompressionType=PCM` |
| `DefaultEngine.ini:35 bResampleForDevice` | `:36` | `:36: bResampleForDevice=False` |
| `DefaultEngine.ini:506 AudioMixerMaxChannels` | **phantom** — 0 hits; block removed, removal note `:710-716` | `:710: ; The [/script/AudioMixer.AudioMixerSettings] section that used to live here` |
| `GrandpaNightGameMode.h:320` (RealSecondsPerGameHour) | `:446` (HEAD `:416`) | `:446: float RealSecondsPerGameHour = 60.0f;` |

`GNAudioDirector.h:35-41` (the MetaSound-family retraction) was already correct and was left
untouched; the audit's CLAIM-FALSE note was against the pre-rewrite present-tense sentence.

### `docs/topic/rendering-and-dlss.md`

Flagged by `docs_pointer_audit.md` §7 (12 citations).

| Old | New (worktree) | Line relied on |
|---|---|---|
| `DefaultEngine.ini:15` (−SM5) | `:11` | `:11: -D3D12TargetedShaderFormats=PCD3D_SM5` |
| `GNGameUserSettings.h:524` | `:947`; definition `cpp:1149` | `:947: int32 GetAppliedScalabilityLevel() const;`; `cpp:1149: int32 UGNGameUserSettings::GetAppliedScalabilityLevel() const` |
| `DefaultEngine.ini:345-347` (`r.TemporalAA.Upscaler=1`) | **not a setting**; only a comment at `:407` | `:407: ; not a fallback: r.TemporalAA.Upscaler=1 is what lets the DLSS plugin take the` |
| `DefaultEngine.ini:441-442` (Reflex) | `:572-573` | `:572: t.Streamline.Reflex.Enable=1`; `:573: t.Streamline.Reflex.Mode=1` |
| `DefaultEngine.ini:375` (DLSSRR preset) | `:495` | `:495: r.NGX.DLSSRR.Preset=6` |
| `GNGameUserSettings.h:130-132` (FSR) | `:153-155` | `:153: FSRQuality UMETA(DisplayName = "FSR Quality"),` |
| `GNGameUserSettings.cpp:1200` (MegaLights) | `:2020-2021`, block `:2011-2021` | `:2020: SetGNCVarInt(TEXT("r.MegaLights.EnableForProject"), …);` |
| `DefaultDeviceProfiles.ini:278-280` "claims VSM is in sg.* — false" | **CLAIM-FALSE, reworded**: the file says VSM cost is `r.Shadow.Virtual.Enable` in `[ShadowQuality@N]` | `:278: ; is r.Shadow.Virtual.Enable in the [ShadowQuality@N] groups (0x02), which the` |
| `DefaultEngine.ini:370` (DLSS preset) | `:490` | `:490: r.NGX.DLSS.Preset=12` |
| `DefaultEngine.ini:333-339` (×2, precedence) | `:427-438`, header `:386` | `:427: ; THE MECHANISM. Every key in [SystemSettings] is applied at` |
| `DefaultEngine.ini:128` (Lumen HRT pin) | **absent**; removal note `:130`, retry comments `:146`/`:149` | `:130: ; AGENT 2026-09-27 - REMOVED \`r.Lumen.HardwareRayTracing.LightingMode=0\` from this` |

### `docs/topic/known-false-claims.md`

Flagged by `docs_pointer_audit.md` §6.1 (50 WRONG-LINE + 4 CLAIM-FALSE). Every row below was
re-read in the worktree; the "line relied on" is the source line that now carries the quoted
construct. The file's retraction structure is preserved: each old pointer is kept as the
historical/wrong one, with the measured pointer attached.

| § / row | Old | New (worktree) | Line relied on |
|---|---|---|---|
| DLSS zip+SHA | `DefaultEngine.ini:308-311` | `:372` | `:372` zip + SHA256 comment |
| VSM/`sg.*` | `DefaultDeviceProfiles.ini:278-280` "claims … false" | **CLAIM-FALSE reworded** | `:278` `r.Shadow.Virtual.Enable` in `[ShadowQuality@N]` |
| audio director resolve | `GrandpaNightGameMode.cpp:196` | `:1004` (HEAD `:982`) | `:1004` `audio director up … resolve=GetGameInstance->GetSubsystem` format string |
| 7.1.4 / `MaxChannels` | `DefaultEngine.ini:618-620` "subtly wrong" | **CLAIM-FALSE → dated retraction**; config now says `:616` "THE TWO 8s ARE UNRELATED…", live value `:649`, platform `:22` | `:616`, `:620`, `:649`, `:22` |
| voice pack | `GNVoiceSubsystem.cpp:487` | `:541` | `:541` `PlayVoiceLine` |
| voice triggers | `GNThreat.cpp:371,376,382,387` | `:1562/:1567/:1573/:1578`, call `:1590` | as above |
| `AudioMaxChannels` | `DefaultEngine.ini:26` | `:22` | `:22` |
| voice delegate | `GNVoiceSubsystem.h:79` | `:91`; `BlueprintAssignable :191` | `:91: DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(...)`; `:191: UPROPERTY(BlueprintAssignable, Category = "Voice")` |
| BIE handover | `GNThreat.h:246-253`; calls `GNThreat.cpp:501,463,492` | `GNThreat.h:304-311`; calls `:1654`/`:1684`/`:1693` | `:1654: OnAttackLunge();`, `:1684: OnScaredOff();`, `:1693: OnStateChanged(NewState);` |
| PlayAnim is a UFUNCTION | `GNThreat.h:226` "not a UFUNCTION" | **CLAIM-FALSE withdrawn**: `:226-227` `UFUNCTION(BlueprintCallable, Category = "Grandpa|Anim")`; call sites `:1749`/`:2170`, definition `:1752` | `:226-227`; `:1749: PlayAnim(Sequence, bLooping);` |
| hysteresis | `GNThreat.cpp:1401-1427` | `:2144-2172`, `PlayAnim(..., true)` `:2170` | `:2144: bool AGNThreat::UpdateWanderAnimHysteresis(...)` |
| animation mode | `GNThreat.cpp:596` | `:1788` | `:1788: ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);` |
| live readback | `GNThreat.cpp:610-611` | `:1802-1809` | `:1802: const UAnimSingleNodeInstance* SingleNodeInstance = …GetSingleNodeInstance();` |
| PlayerStart comment | `GrandpaNightGameMode.cpp:313-315` | `:1379-1380` (HEAD `:314-315`) | `:1379: // PIE logged this line verbatim, twice, at 200 cm and then never again:` |
| nav projection comment | `GNThreat.cpp:46`, `:127-128` | `:51-57` (exact text `:55`) | `:51: // value, and that single omission is the most expensive silence in the project.` |
| rungs format | `GrandpaNightGameMode.cpp:406` | `:1511` (HEAD `:1486`) | `:1511` `rungs=(%.0f,%.0f,%.0f)cm reason=%s` |
| `TActorIterator` (×2) | `GrandpaNightGameMode.cpp:1819-1821` | `:3103-3105` (HEAD `:3078`) | `:3103: for (TActorIterator<AGNShotDirectorActor> It(GetWorld()); It; ++It)` |
| inert payload | `GNCutsceneReceiver.cpp:789` | `:940` | `:940` `a payload is INERT until a Director Blueprint …` |
| dawn win | `GrandpaNightGameMode.cpp:950-961` | `:1812` (HEAD `:1787`; comment `:1990-1993`) | `:1812: ResolveWin(FName(TEXT("dawn_timer")));` |
| animation mode (2nd) | `GNThreat.cpp:1190` | `:1788` | as above |
| live readback (2nd) | `GNThreat.cpp:1204` | `:1802-1809` | as above |
| PlayAnim call sites (2nd) | `GNThreat.cpp:1151` | `:1749`/`:2170` | as above |
| header absence | `GNThreat.h:200` | `:201` | `:201: //   absent:   PlayAnim, PlayAnimForState, and the category "Grandpa|Anim"` |
| BIE list | `GNThreat.h:276`/`:279`/`:282` | `:304`/`:307`/`:310` | `:304: UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|State")` |
| `OnPerceptionUpdated` | `GNThreat.cpp:1266` | `:1864` (HEAD `:1759`) | `:1864` definition |
| gates | `GNThreat.cpp:1293`/`:1295`/`:1303` | `:1891-1892`/`:1893`/`:1901` | `:1891`, `:1893`, `:1901: SetState(EGNThreatState::Charge);` |
| `ReportNoiseEvent` | `GNCharacter.cpp:1620`/`:1625` | `:2856`/`:2861` (HEAD `:2291`/`:2296`) | the only two call sites |
| noise budget | `GNCharacter.h:1054` | `:1611`; also corrected `:1079`→`:1636`, `:723`→`:1133`, `:681`→`:1091` | `:1611: float FootstepNoiseLoudness = 0.55f;`; `:1636: float LandingNoiseLoudness = 0.9f;`; `:1133: float SprintNoiseLoudnessMultiplier = 3.0f;`; `:1091: float DyingFlashlightNoiseLoudness = 0.35f;` |
| flashlight lethality | `GNThreat.cpp:1608` | `:2264` (proximity `:2320-2323`) | `:2264: SetState(EGNThreatState::Attack);` |
| expectedState | `GrandpaNightGameMode.cpp:1499-1500` | `:2626` (HEAD `:2601`; def `:2561`) | `:2626` chase-start format |
| PlayCutscene definition | `GNShotDirector.cpp:139` | `:142` (HEAD `:140`) | `:142: bool AGNShotDirectorActor::PlayCutscene(FName CutsceneName)` |
| PlayCutscene declaration | `GNShotDirector.h:161` | `:185` | `:185: bool PlayCutscene(FName CutsceneName);` |
| navmesh rebuild | `DefaultEngine.ini:814` | `:888`; `SupportedAgents` `:935-936`, header `:890` | `:888: bForceRebuildOnLoad=True`; `:936` `…AgentHeight=196.000000…` |
| `bCanJump` | `DefaultEngine.ini:896` | `:936` | `:936` `…bCanJump=False…` |
| attenuation ordering | `GNAudioDirector.cpp:1853-1904` | `:2416-2500` (HEAD `:2414-2498`) | `:2416: FSoundAttenuationSettings Settings;` |
| shape assignment | `:1849-1850` | `:2445` | `:2445: Settings.AttenuationShapeExtents = FVector(FalloffCm, 0.0f, 0.0f);` |
| reverb fix | `:1902-1904` | `:2498-2500` | `:2498: const float ReverbInnerCm = UE_REAL_TO_FLOAT(Settings.AttenuationShapeExtents.X);` |
| "too wet" | `:1876-1879` | `:2473` (HEAD `:2471`) | `:2473` `// distance, permanently. Too wet and completely flat…` |
| `bEnableReverbSend` | `:1926-1929` | `:2523` (HEAD `:2521`) | `:2523` `// exactly one place, ActiveSound.cpp:2055, inside UpdateAttenuation` |
| retraction quote | `GNCutsceneEndpoint.h:163-169` | `:228-238` | `:228` `WAS "A test asserts this is > 0, not == 0" - RETRACTED` |
| window arithmetic | `.h:236-243` | `:331-340` | `:331` `IT IS NEGATIVE ON PURPOSE…` |
| predicate | `.cpp:711` | `:958` | `:958: return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;` |
| seed reset | `.cpp:659` | `:869` | `:869: MirroredUpToSeconds = FirstWindowOpenBoundSeconds;` |
| seed constant | `.h:257` | `:354`; member `:424` (old `:317`) | `:354: static constexpr double FirstWindowOpenBoundSeconds = -1.0e9;`; `:424: double MirroredUpToSeconds = FirstWindowOpenBoundSeconds;` |
| seed comment | `.cpp:810-812` | `:1123-1129` (quote `:1125-1127`) | `:1127` `The fix is the SEED (FirstWindowOpenBoundSeconds), not this test` |
| EQUALITY criterion | `.h:171-173` | `:236-238` | `:236` `The criterion is now an EQUALITY…` |
| tally quote | `GNCutsceneEndpointTests.cpp:1544-1546` | `:1748-1749` | `:1748` `"DROPPED key: it held at 6 of 7 for every run…"` |

The 11 §6.2 VALID rows and the 1 §6.3 HISTORICAL-CORRECT row were checked against the audit's
own wording and left alone (the audit marks them as still landing on the claimed construct).

---

## TASK 3 — suite of record

**Suite of record (per the team lead's late update): `_staging/testrun_w9_final2_nullrhi.log.copy`**
— the DEFEND final tree, 7 599 lines, engine span `2026.12.07-12.39.50:877 .. 12.40.35:160`.
The runner's own VERDICT block for it is `_staging/w9_suite_final2.log:21-46` (`found 287`,
`verdict 287`, `missing 0`, `STATE COMPLETE-FAILED`, `EXITCODE 1`).

- `:2844` — `Found 287 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- Counted from that file's own `Test Completed` lines: **286 `Result={Success}`, 1 `Result={Fail}`,
  0 `Result={None}`** → **287 found / 286 Success / 1 Fail, MISSING 0**.
- The single red, `:5287`:
  `Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}`
  — by design (it asserts the shipped chase geometry and is red on purpose).

**Pre-HUD receipt, kept as history:** `_staging/testrun_w9_final_nullrhi.log.copy` (7 648 lines)
gives the same arithmetic — banner `:2891`, red `:5336`. A `Path=` roster diff between `final2`
and `final` is **0 added / 0 removed** (identical rosters). The first version of this receipt
cited that file; it is not wrong, it is pre-HUD.

Roster diff against `_staging/testrun_w99e1_nullrhi.log.copy` (270 tests), re-run this session
on the final2 copy: **+17, 0 removed**, all 17 rooted at `GrandpaNight.Defend.*` — Breath 5,
Hide 7, Hud 1, Puddle 1, Rain 1, Threat 2. (287 unique `Path=` values vs 270; `Path=` is the key
because `Name=` is not unique — `LaysOutTheCanvas` exists under both Loading and Menu.)

RHI population — folded verbatim from `_staging/roadmap/suite_rhi_parity.md` §2 (its VERDICT
block is `_staging/w9_suite_final_rhi.log:36-63`, not the launcher prelude):

| Field | Value |
|---|---|
| file verdicted | `testrun_rhi_w9_rhi.log.copy` (8 661 lines, `2026.12.07-12.14.35:805 .. 12.15.54:267`) |
| found | **294** |
| verdict | **294** (Success **291** + Fail **3**) |
| no verdict (`Result={None}`) | 0 |
| MISSING | **0** (`found=N completed=294 missing=0`) |
| render (substring count) | **10** |
| roster | 294 paths enumerated under the banner; no roster MISMATCH line |
| STATE | **COMPLETE-FAILED** |
| EXITCODE | **1** |

Its §4 nullrhi column: found 287 · Success 286 · Fail 1 · MISSING 0 · render 3.
Its §5 roster delta: **RHI-only = 7, nullrhi-only = 0** — all seven are widget render tests
(`Calibration.Widget.RendersThePatch`, `Loading.Widget.RendersWithMeasuredContrast`,
`Menu.Widget.MainHoverRendersTheAnimatedState`, `Menu.Widget.NightResultPageRenders`,
`Menu.Widget.PausePageRenders`, `Menu.Widget.RendersPixels`, `Menu.Widget.SettingsRenders`).
Reds, exact `Test Completed` lines (parity receipt §3): copy `:6230` chase-geometry (by design),
`:7991` `RendersWithMeasuredContrast`, `:8237` `RendersPixels`. The parity receipt's own §7
records that the root cause of the two render reds is `UNVERIFIED`, and that the "by-design"
status of the chase red is the orchestrator's brief rather than something that lane verified.
Independently re-counted here from `_staging/testrun_rhi_w9_rhi.log.copy` (8 661 lines, identical
to the raw log): `Found 294` at `:3769`; 291 Success / 3 Fail / 0 None; the same three reds at
`:6230` / `:7991` / `:8237`.

⛔ **The RHI population is NOT green at this HEAD, and two of the three reds are REAL render
regressions, not by-design.** `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast`
fails `GNLoadingScreenTests.cpp:2422` (`'the rain is drawn across the empty upper frame, not
only over the lockup (0 px above, 1462 total)'`) and `:2281` (light pool `peak 1.72:1` against a
3.00:1 floor); `NightWithGrandpa.Menu.Widget.RendersPixels` fails `GNMenuWidgetRenderTests.cpp:727`
(`'the accent bar has real geometry (0.0,0.0 0.0x0.0), one Spacing().AccentWidth = 3 px wide'`)
and `:750`. The third, `:6230`, is the by-design chase red. AGENTS.md and README.md now state
this explicitly, and AGENTS §4.1 records that the `b57cef6` render fixes certified the 2026-10-01
build, not this one. Propagated to `docs/topic/build-and-toolchain.md` §1.2, whose
`SUPERSEDED AT HEAD` banner now carries 287/286/1 and the non-green 294/291/3 RHI state, with
270/268/2 and 270/269/1 kept as history.

⛔ Never pair 287 with 294 as one build: the 7-test delta is the render population, which
`-nullrhi` does not list at all.

---

## TASK 4 — Chaos Cloth / mesh scale

- Live asset in the running log: **mesh 181.9 cm**, capsule **196 cm**, component scale
  **1.0777** (= 196 / 181.9).
- Exact log line (`_staging/testrun_w9_final2_nullrhi.log.copy:4027`, repeated 19×, first
  `:4027`, last `:6546`; the pre-HUD final copy carries the same line at `:4074`):
  `[GNLog] threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00`
- Source block `GNThreat.cpp:1275-1296` (worktree): `:1281` `MeshHeightCm = 2.0 * MeshBounds.BoxExtent.Z`,
  `:1285` `Scale = TargetHeightCm / MeshHeightCm`, `:1293-1295` the log format and arguments.
- Capsule `GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)` → 44 r / 196 h.
- Cross-check, not copied: `_staging/roadmap/blender_grandpa_units.md:79` measures the FBX world
  bbox Z at **181.865133 cm** and the expected factor at ≈**1.0775**, and explicitly refutes the
  earlier w98 claim that "a correct reimport yields 1.0". The runtime measured 1.0777; the two
  agree within rounding, and the AGENTS row now says so.

---

## Deferred — HUD pointer rows (team-lead rule)

The DEFEND/HUD lane was live-editing `Source/GrandpaNight/GNHudWidget.{h,cpp}` and may touch
`GrandpaNightGameMode.{h,cpp}`, so HUD-specific pointer rows were left alone this pass and **no
`HudClockOpacity` / HUD-row pointer was written by this lane**. ⚠ The `GrandpaNightGameMode.cpp`
pointers this lane did write — `:884` (settings), `:1812` (dawn win), `:2626` (chase
`expectedState`) — were measured before that lane's GameMode edits (if any) landed and must be
re-measured as the very last action after `_staging/w9_build_hud2.log` reaches a `Result:` line
and a `w9_suite_hud*` log exists. `GNThreat.cpp` and `GNCharacter.cpp` pointers are not HUD-owned
and stand.

---

## UNVERIFIED / not done

1. **RHI arithmetic is the parity receipt's, re-counted here.** `_staging/w9_suite_final_rhi.log`
   does carry the VERDICT block (`:36-63`); an earlier reading of this lane mistook the launcher
   prelude for the whole file and wrote "no verdict block" — corrected in AGENTS.md and README.md
   in this lane after `suite_rhi_parity.md` was found and read. The parity receipt's own §7
   leaves the two render reds' root cause `UNVERIFIED`; this receipt does not add a cause.
2. **`docs/topic/known-false-claims.md` §6.2 VALID rows (11) and §6.3 (1) were not rewritten** —
   the audit marks them valid/historical, and rewriting a valid pointer would be churn. One of
   them (`GNCutsceneEndpoint.cpp:179-200`, cited at two doc lines) is noted by the audit as
   "the block is now 182-232, but the cited range still overlaps its core"; it was left as-is
   rather than replaced with an overlapping-range judgement call.
3. **`GNThreat.h:207`'s own comment cites `GNVoiceSubsystem.h:117`**, which is stale (the
   delegate is at `:91`, the `BlueprintAssignable` at `:191`). That is a Source comment and was
   outside this lane's write scope; recorded here so the next Source lane can fix it.
4. **Archive-only 12-channel WAV / HDR / other §4 numbers were not re-measured** — this lane
   only touched pointers and the four task items; nothing else in §4 was re-derived.
5. **`git diff --stat` is dominated by pre-existing worktree changes** from other lanes (the
   docs were already dirty before this lane). The per-file table above is the authoritative list
   of what this lane changed.
