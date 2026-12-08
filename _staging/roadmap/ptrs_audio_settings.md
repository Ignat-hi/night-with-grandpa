# Pointer receipt — `GNAudioDirector.{cpp,h}` and `GNGameUserSettings.cpp`

Date **2026-12-07**. Baseline **HEAD `b0cb55e`**. Read-only audit; the only write is this file.
Every quoted line below was read in this session from `git show HEAD:<file>` or the worktree, and
every verdict is per-file.

## 0. Worktree state, and why it matters

| File | Worktree vs HEAD | Consequence |
|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.cpp` | **differs**, `16 insertions(+), 14 deletions(-)`, NET **+2 lines** | HEAD `1-1395` == worktree `1-1395`; HEAD `1396-1409` → worktree `1396-1410`; HEAD `1410-1414` == worktree `1411-1415`; HEAD `1415-1422` → worktree `1416-1424`; **every HEAD line ≥ 1423 is worktree `HEAD+2`**. The diff rewrites the puddle block (`:1394-1408` HEAD). |
| `Source/GrandpaNight/GNAudioDirector.h` | identical | one number set |
| `Source/GrandpaNight/GNGameUserSettings.cpp` | identical | one number set (the `ui_recount` receipt's §35 claim "unmodified against HEAD `b0cb55e`" is TRUE) |

Docs are worktree-dirty. Doc line numbers below are **worktree** lines unless marked HEAD:
`AGENTS.md` (:716 worktree / **:690 HEAD**), `README.md` (:1688/:1725 worktree / **:1649/:1686 HEAD**),
`docs/topic/known-false-claims.md` (:1876/:1905/:1945 worktree / **:1810/:1839/:1879 HEAD**).
`docs/ROADMAP.md` is **untracked (`??`)** — it has no HEAD copy, so its line numbers only exist in the worktree.

Verdict vocabulary: **VALID** (cited line/range exists and carries the claimed content) ·
**WRONG-LINE** (the claimed text is elsewhere; includes off-by-one and `CLAIM-FALSE`) ·
**PAST-EOF** · **UNVERIFIABLE** (attribution could not be traced; or the line exists but no citing
receipt was found). `HEAD:` numbers throughout §1-§3 unless a worktree number is given.

---

## 1. `GNAudioDirector.cpp` — the INDEX §3.2 inventory set (21 citations)

### 1a. `design_defend` set (8)

| Cite | Claim in the receipt | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:296-297` | rain beds exist (`Rain_Bed_Medium`, `Rain_Bed_Heavy`) | `{ TEXT("Rain_Bed_Medium"),     true, EGNClipLane::Generated },` / `{ TEXT("Rain_Bed_Heavy"),      true, EGNClipLane::Generated },` | **VALID** |
| `:302-311` | 3 surfaces × 6 variants = 18 files | `:302 // --- 18 footsteps: 3 surfaces x 6 variants (MANIFEST.md §2) ---` then the 18 `Footstep_{WetConcrete,Gravel,MetalGrate}_0N` entries, 9 lines | **VALID** |
| `:597-663` | rain beds + "the mix is threat-state-driven" | `:597 const FName RainMedium(TEXT("Rain_Bed_Medium"));` … `:625 switch (State)` … `:663 OutMix.Channel[0] = { RainHeavy,    0.0f };` | **VALID** (range ends mid-function, in the `Attack` arm; `BuildStateMix` itself is `:592-687`) |
| `:1137-1141` | `WetAsphalt`/`WoodPlank`/`StandingWater` have no file set | `:1137 // There is no StandingWater set. Audio/Generated/MANIFEST.md §7 lists` / `:1138 // WetAsphalt, WoodPlank and StandingWater as still missing, and the 18` / `:1139 // footsteps on disk cover exactly WetConcrete / Gravel / MetalGrate. The` | **VALID** |
| `:1151-1162` | puddle = WetConcrete + documented wet transform, always logged | `:1151 if (Context.bInPuddle && Context.PuddleStrength > 0.0f)` … `:1159-1161 UE_LOG(… "reason=no-StandingWater-set (MANIFEST.md 7)")` | **VALID** |
| `:1394-1408` | shipping emitter "leaves the puddle fields false on purpose" | `:1394 FGNStepContext Context;` `:1398 // bInPuddle and PuddleStrength are left at their FGNStepContext defaults` `:1399 // (false / 1.0) ON PURPOSE.` … `:1408 if (!PlaySurfaceStep(Context))` | **VALID at HEAD; SUPERSEDED in the worktree** — the dirty worktree deletes that block and writes `:1407 Context.bInPuddle = Character->IsInPuddle();` `:1408 Context.PuddleStrength = Character->GetPuddleStrength();` (worktree numbers, inside new comment `:1398` `// THE PUDDLE STATE IS NOW READ, NOT GUESSED.`). Any doc asserting the "on purpose" behaviour is true only of HEAD/committed code, not of the worktree. |
| `:1433-1482` | surface resolved by downward `ECC_Visibility` trace + physical material | `:1433 EGNSurface UGNAudioDirector::ResolveFootstepSurface(const FVector& FootLocation) const` … `:1464 // ECC_Visibility because it is the channel a footstep cares about` … `:1482 }` | **VALID** (exact function) |
| `:1486-1490` | `WetAsphalt`, `WoodPlank`, `StandingWater` have no file set (second cite) | `:1486 // Three slots for three generated sets, and NOTHING for WetAsphalt,` / `:1487 // WoodPlank or StandingWater — Audio/Generated/MANIFEST.md §7 lists all three` | **VALID** |

### 1b. `audio_seams` / `ui_recount` set (11)

| Cite | Claim | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:349-351` | `bLooped` = "re-queued on a circular timeline by `PumpVoiceLoop`" | `:349 // bLooped means "re-queued on a circular timeline by PumpVoiceLoop", and` `:350 // it is set here for a REASON, not copied from the generator: the five` `:351 // bed-ish cues are looped, the seven stingers and cutscene cues play` | **VALID** (quote is `:349`) |
| `:352-358` | `CS_FINALE` is "deliberately a one-shot there" | `:352 // once. The one place this is arguable is CS_FINALE_Escape_Dawn, which` … `:355 // that restarts into its own opening. It is treated as a ONE-SHOT here` `:356 // because it is the credits bed, and a credits cue that loops is a bug.` | **VALID** (the quoted sentence spans `:355-356`) |
| `:360-364` | runtime loop table = **five** beds (ROADMAP claim) | `:360 MUS_Ambient_Park true` `:361 MUS_Ambient_Factory true` `:362 MUS_Chase_1 true` `:363 MUS_Chase_2 true` `:364 MUS_Menu_Title true` — exactly 5 × `EGNClipLane::Music` with `bLooped=true`; `:367 CS_FINALE_Escape_Dawn false` | **VALID** — five is right |
| `:565` | `RefreshPlayerMusicTrim()` runs per tick | `:565 RefreshPlayerMusicTrim();` (preceded by `:562-564` comment "Before the pumps, so a slider moved this frame is already in the gain the pumps re-apply") | **VALID** |
| `:937` | "this re-queue IS the loop" | `:937 // circular by construction, so this re-queue IS the loop — the seam is the` | **VALID** (exact quote) |
| `:1831-1869` | body of `RefreshPlayerMusicTrim` | `:1831 void UGNAudioDirector::RefreshPlayerMusicTrim()` … `:1869 }` | **VALID** (exact function) |
| `:1839` | (no claim found in either receipt) | `:1839 const float Desired = Settings ? Settings->GetMusicLoudnessDb() : 0.0f;` | line **VALID**; **attribution UNVERIFIED** — neither `audio_seams_receipt.md` nor `ui_recount_receipt.md` cites `:1839` |
| `:2575` | music lane folder | `:2575 case EGNClipLane::Music:     Folder = TEXT("Audio/Music");     break;` | **VALID** |
| `:2591` | "THE 24-BIT MASTER IS PREFERRED" | `:2591 // THE 24-BIT MASTER IS PREFERRED, and this inverts the earlier preference` | **VALID** |
| `:2611` | master path | `:2611 const FString Master = BaseDir / Folder / (Id + TEXT(".wav"));` | **VALID** |
| `:2614-2621` | PCM16 fallback on a missing master | `:2614 const FString Fallback = BaseDir / Folder / TEXT("PCM16") / (Id + TEXT(".wav"));` … `:2620 return Fallback;` `:2621 }` | **VALID** |

### 1c. `docs_4` set (2)

| Cite | Claim | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:1789-1810` | "ear-mode duck" | `:1789 // Listen / ear mode — GDD.md:45` `:1792 float UGNAudioDirector::EarModeGainAdjustmentDb(EGNVoiceRole Role) const` … `:1810 return EarModeWorldDuckDb;` | **VALID** |
| `:1927` | EAR log | `:1926 UE_LOG(LogGNLog, Log,` `:1927 TEXT("[GNLog] EAR mode=%d lowpass_hz=%.0f world_duck_db=%.1f endo_boost_db=%.1f range_scale=%.2f"),` | **VALID** (`:1926` is the call, `:1927` the format string) |

**Additional `design_defend` cites encountered while reading the same receipt, verified VALID:**
`:1289-1294` (measured "0 Blueprint overrides"), `:1301-1308` (the duplicated-cadence cost note),
`:1398-1407` (the puddle block — same worktree caveat as `:1394-1408`), `.h:626-627`
(`bool PlayPuddleSplash(float Strength = 1.0f, float VolumeDb = 0.0f);`).

---

## 2. `GNAudioDirector.cpp` — doc-quoted pointers (priority 1)

Found with `rg -n "GNAudioDirector\.(cpp|h):" AGENTS.md README.md docs/` (no other citation form exists).

| Doc site | Doc claims | Exact text at HEAD | Verdict |
|---|---|---|---|
| `docs/ROADMAP.md:343` | master is the top-level 24-bit WAV (`:2591-2624`) | the whole block `:2591-2623` is the 24-bit preference + PCM16 fallback, `:2624` closes the `if` | **VALID** |
| `docs/ROADMAP.md:344` (and `:252`) | loop set is five beds (`:360-364`) | five `true` music entries at `:360-364`, `:367 CS_FINALE_Escape_Dawn false` | **VALID** |
| `docs/topic/audio-and-music.md:161` | occlusion off by code: `:1765` `Settings.bEnableOcclusion = false;`, `:1775` same, comment at `:1774` "No occlusion path exists to enable.", `:1764` `bSpatialize=false`, `:1773` `true` | `:1765` is **`return false;`** (inside the music one-shot refusal). Real cluster: `:2421 Settings.bSpatialize = false;` `:2422 Settings.bEnableOcclusion = false;` `:2430 Settings.bSpatialize = true;` `:2431 // No occlusion path exists to enable: see PlayEndoOneShot.` `:2432 Settings.bEnableOcclusion = false;` | **WRONG-LINE** — every pointer in the cluster is stale by **+657/+658** (`1764→2421`, `1765→2422`, `1773→2430`, `1774→2431`, `1775→2432`). The claim itself is true. |
| `docs/topic/known-false-claims.md:1876` (HEAD `:1810`) | "The real defect: an attenuation-ordering bug … `GNAudioDirector.cpp:1853-1904`" | `:1853` is inside `RefreshPlayerMusicTrim` (`// carrier and cannot square. A short fade, because a step would click.`); the attenuation block is `:2414-2532`, headed `:2447 // THE REVERB RAMP, and its POSITION in this function - after the shape is` / `:2448 // known, above AdjustAttenuation - is the entire content of this fix.` | **WRONG-LINE** — real block `:2414-2532` (fix at `:2496-2498`) |
| `docs/topic/known-false-claims.md:1905` (HEAD `:1839`) | "`:1876-1879` states the reason nobody caught it: 'Too wet and completely flat — never absent …'" | `:2471 // distance, permanently. Too wet and completely flat - never absent - which is` `:2472 // exactly why it presented as "the reverb sounds wrong" rather than "there is no` `:2473 // reverb", and why nobody described 0.95-everywhere as silence.` | **WRONG-LINE** — quote is `:2471-2473` (the doc's own text says `:1876-1879`) |
| `docs/topic/known-false-claims.md:1945` (HEAD `:1879`) | "`:1926-1929` … 'bEnableReverbSend is read at exactly one place, ActiveSound.cpp:2055 …'" | `:2520 // attenuation is re-applied on every play). bEnableReverbSend is read at` `:2521 // exactly one place, ActiveSound.cpp:2055, inside UpdateAttenuation - which` `:2522 // this path never calls - so setting it false in the dry block would be dead` `:2523 // code wearing the costume of a fix. Measured on this build, not assumed.` | **WRONG-LINE** — quote is `:2520-2523` |

---

## 3. `GNAudioDirector.h` (worktree == HEAD, 1467 lines)

| Cite | Claim / doc site | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:38` | "ZERO of the 11 contract parameters bound …" | `38: // ZERO of the 11 contract parameters bound, 1 of 6 footstep waves bound, ZERO C++` | **line VALID, CONTENT STALE.** The plan defines **8 slots / 7 distinct names** (`Research/audio_execution_plan.md:63-68`: `MS_Footstep` 3 + `MS_Whisper` 2 + `MS_Stinger` 1 + `MS_Ambience` 2 = 8 bindings; `InThreatState` appears on two rows → 7 names). "11" matches nothing in the plan. **Replacement wording:** `// ZERO of the 8 contract parameter slots (7 distinct names) bound, 1 of 6 footstep waves bound, ZERO C++`. Corroborated independently by `_staging/roadmap/design_metasound.md:420` and `Research/metasound_orphan_redecision_2026-10-06.md:158` (`**8 slots, 7 distinct names** (`InThreatState` appears on two rows). The "11" figure matches nothing in the plan it cites`). The full `:35-41` replacement block is at redecision §4.2 (`:362` ff.), marked "Not applied — `Source/**` is not this lane's" (`:532`). |
| `:29` | quoted by `AGENTS.md:716`, `README.md:1688`/`:1725`, `docs/topic/audio-and-music.md:460` as "`GNAudioDirector.h:29` already calls them 'the MetaSound families'" | `29: // attenuation curves), while THIS subsystem decodes loose PCM at runtime and never` | **WRONG-LINE / CLAIM-FALSE.** The phrase exists **only at `:35`**: `// ⛔ "the MetaSound families" WAS ITSELF THE FICTION, and it has been cut rather` / `:36 // than corrected, because it invented a consumer that does not exist.` The header no longer calls them that — the sentence is a retraction, so the docs' present-tense warning is itself false against this tree. Already recorded at `_staging/roadmap/docs_pointer_audit.md:85`; the correction has not propagated to the four doc sites. |
| `:241-249` | `EGNSurface` is the 3-surface authority | `241: enum class EGNSurface : uint8` / `244: WetConcrete …` `246: Gravel …` `248: MetalGrate …` `249: };` | **VALID** |
| `:384-423` | `FGNStepContext` carries `bInPuddle` / `PuddleStrength` (0..1) | `384: struct FGNStepContext` … `418: bool bInPuddle = false;` … `421-422: UPROPERTY(… ClampMin = "0.0", ClampMax = "1.0") float PuddleStrength = 1.0f;` `423: };` | **VALID** (exact struct) |
| `:151` | (no citing receipt found) | `151: // CORRECTED 2026-09-28. This header used to claim two things about the registry` | line exists; **attribution UNVERIFIABLE** |
| `:159` | (no citing receipt found) | `159: // "ResolveClip() additionally refuses any id whose file would have to come` | line exists (the removed-false-claim text); **attribution UNVERIFIABLE** |
| `:653` | (no citing receipt found) | `653: // with this at WetConcrete while the player stands on the factory catwalk, the` | line exists (doc comment for `GetLastFootstepSurface`, defined `:659`); **attribution UNVERIFIABLE** |
| `:62-72` | `docs/topic/audio-and-music.md:137`: "The corrected statement now lives in `GNAudioDirector.h:62-72`" (voice cap) | `:62-72` is the **UE 5.9 format-facts block** (`SPEAKER_Count = 8`, 16-bit import). The corrected voice-cap statement is `:84-95`: `:84 // * \`AudioMaxChannels=32\` at Config/DefaultEngine.ini:22 is a simultaneous-VOICE` … `:91 // global quality setting. So the effective cap is min(32, :649) and the` `:92 // value at :649 decides it. This comment used to assert the cap "can never be"` | **WRONG-LINE** — real `:84-95` (`docs_pointer_audit.md:79` says `:84-93`) |
| `:626-627` | `design_defend`: `PlayPuddleSplash` exists | `626: UFUNCTION(BlueprintCallable, Category = "Audio|Ambience")` `627: bool PlayPuddleSplash(float Strength = 1.0f, float VolumeDb = 0.0f);` | **VALID** |

---

## 4. `GNGameUserSettings.cpp` — the `ui_recount` minimum set (28 citations; worktree == HEAD)

Claim source: `_staging/roadmap/ui_recount_receipt.md` rows 3-22, unless noted.

| Cite | Claim | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:1079-1082` | FSR row offered only if available | `:1079 if (IsFSRAvailable())` `:1081 Rows.Add(GetRepresentativeAAMode(EGN_AAMode::FSRQuality));` | **VALID** |
| `:1116-1137` | RR class probe | `:1116 bool UGNGameUserSettings::IsRayReconstructionAvailable() const` … `:1137 }` | **VALID** (exact function) |
| `:1325-1377` | `TryApplyDLSSUpscaler`; writes Enable/Preset at `:1346-1375` | `:1325 bool TryApplyDLSSUpscaler(UGNGameUserSettings& Settings, EGN_AAMode Mode, EConsoleVariableFlags Priority)` … `:1346 SetGNCVarInt(G_DLSSEnableCVarNames[0], 0, false, Priority);` … `:1372 SetGNCVarInt(G_DLSSPresetCVarNames[0], GN_DLSSPresetSR_L, true, Priority)` … `:1377 }` | **VALID** |
| `:1683` | AA cvar write | `:1683 SetGNCVarInt(TEXT("r.AntiAliasingMethod"), AAMethod, true, AAWritePriority);` | **VALID** |
| `:1735` | denoiser-mode write | `:1735 SetGNCVarInt(G_DLSSDenoiserModeCVarNames[0], bDLSSRROn ? 1 : 0, bDLSSRROn, AAWritePriority);` | **VALID** |
| `:1778-1818` | GI block | `:1778 switch (GIMode)` `:1781 SetGNCVarInt(TEXT("r.DynamicGlobalIlluminationMethod"), 1);` … `:1818 }` | **VALID** (`:1781-1799` also VALID as quoted) |
| `:1850-1896` | Reflections block | `:1850 switch (ReflectionsMode)` `:1855 SetGNCVarInt(TEXT("r.ReflectionMethod"), 2);` … `:1896 }` | **VALID** (`:1855-1885` also VALID) |
| `:1936-1940` | Nanite write | `:1936 if (IsNaniteHardwareAvailable())` `:1938 SetGNCVarInt(TEXT("r.Nanite"), bNaniteEnabled ? 1 : 0, true,` `:1939 bGNNaniteSurfaceOwned ? ECVF_SetByCode : ECVF_SetByGameSetting);` | **VALID** |
| `:1947-1979` | Shadows block | `:1947 EGN_Shadows EffectiveShadows = ShadowsMode;` … `:1955 SetGNCVarInt(TEXT("r.Shadow.Virtual.Enable"), 0);` … `:1979 }` | **VALID** (`:1955-1966`/`:1955-1967` also VALID) |
| `:2063-2231` | `ApplyQualityTier` | `:2063 void UGNGameUserSettings::ApplyQualityTier()` … `:2231 GNEndApplyVerification(*this);` (`}` at `:2232`) | **VALID** (last statement; closing brace excluded) |
| `:2190` | scalability push | `:2190 Scalability::SetQualityLevels(ScalabilityQuality);` | **VALID** |
| `:2241-2265` | `SetAAMode` | `:2241 void UGNGameUserSettings::SetAAMode(EGN_AAMode Mode)` … `:2265 }` | **VALID** |
| `:2293-2347` | `SetRayReconstruction` | `:2293 void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)` … `:2347 }` | **VALID** |
| `:2654-2733` | `ApplyFrameGenSettings` | `:2654 void UGNGameUserSettings::ApplyFrameGenSettings()` … `:2733 }` | **VALID** |
| `:2744-2762` | `IsReflexAvailable` | `:2744 bool UGNGameUserSettings::IsReflexAvailable() const` … `:2762 }` | **VALID** |
| `:2835-2970` | `ApplyReflexSettings` | `:2835 void UGNGameUserSettings::ApplyReflexSettings()` … `:2970 }` | **VALID** |
| `:3039` | `Super::ApplyNonResolutionSettings` | `:3039 Super::ApplyNonResolutionSettings();` | **VALID** |
| `:3059` | `ApplyMasterLoudness` in the apply path | `:3059 ApplyMasterLoudness();` | **VALID** |
| `:3325-3351` | `SetHDROutput` | `:3325 void UGNGameUserSettings::SetHDROutput(bool bEnable, int32 PeakNits)` … `:3351 }` | **VALID** |
| `:3392-3400` | `SetHDRUILevel` | `:3392 void UGNGameUserSettings::SetHDRUILevel(float Level)` … `:3400 }` | **VALID** |
| `:3485-3588` | `ApplyHDRSettings` | `:3485 void UGNGameUserSettings::ApplyHDRSettings()` … `:3588 }` | **VALID** |
| `:3590-3625` | `ApplyHDROutputCVars` | `:3590 void UGNGameUserSettings::ApplyHDROutputCVars()` … `:3625 }` | **VALID** |
| `:3802-3808` | `SetMasterLoudnessDb` (setter applies immediately) | `:3802 void UGNGameUserSettings::SetMasterLoudnessDb(float dB)` `:3806 MasterLoudnessDb = FMath::Clamp(dB, -60.0f, 12.0f);` `:3807 ApplyMasterLoudness();` | **VALID** |
| `:3853` | transient primary volume | `:3853 AudioDevice->SetTransientPrimaryVolume(Gain);` | **VALID** |
| `:3855` | master-loudness log | `:3855 UE_LOG(LogTemp, Log, TEXT("GN audio: master loudness %.1f dB -> gain %.4f (linear)"), MasterLoudnessDb, Gain);` | **VALID** |
| `:3876-3888` | `SetMusicLoudnessDb` | `:3876 void UGNGameUserSettings::SetMusicLoudnessDb(float dB)` … `:3888 }` | **VALID** |
| `:4074` | `SetAudioQuality` | `:4074 void UGNGameUserSettings::SetAudioQuality(EGN_AudioQuality Quality)` | **VALID** |
| `:4109-4155` | `ApplyAudioQuality` | `:4109 void UGNGameUserSettings::ApplyAudioQuality()` … `:4150 }` (`:4152-4155` is the next section header) | **VALID** (boundary over-runs the function by 5 lines) |

**Sub-pointers quoted inside those ranges, all verified VALID in place (20):** `:1346-1375`,
`:1781-1799`, `:1855-1885`, `:1955-1966`, `:1955-1967`, `:2091 SetOverallScalabilityLevel(OverallLevel);`,
`:2192-2200` (read-back), `:2208-2209` (`r.Streaming.PoolSize`, `r.Streaming.LimitPoolSizeToVRAM`),
`:2404-2414 SetNaniteEnabled`, `:2667-2671 if (!UStreamlineLibraryDLSSG::IsDLSSGSupported())`,
`:2730 UStreamlineLibraryDLSSG::SetDLSSGMode(Desired);`, `:2801-2810 SetReflexMode`,
`:2884 UStreamlineLibraryReflex::SetReflexMode(ToStreamlineReflexMode(Desired));`, `:2927-2967`
(read-back + mismatch report), `:3327-3334` (SDR coercion), `:3353-3356 SetPeakNits`,
`:3358-3361 SetPaperWhiteNits`, `:3500-3505` (SDR-return gate), `:3622 SetGNCVarFloat(G_HDRUILevelCVar, …)`,
`:3881 MusicLoudnessDb = FMath::Clamp(dB, GetMinMusicLoudnessDb(), GetMaxMusicLoudnessDb());`.

---

## 5. `GNGameUserSettings.cpp` — remainder / docs singles (14 sites)

Claim source: `_staging/roadmap/docs_3_receipts.md:48-54` (the INDEX attributes these to `docs_2`,
but `docs_2_registry.md` contains **zero** mentions of `GNGameUserSettings`; the claims live in
`docs_3_receipts.md`). Also `v_pointers.md:31-32`.

| Cite | Claim | Exact text at HEAD | Verdict |
|---|---|---|---|
| `:846` | `if (!HasAnyFlags(RF_ClassDefaultObject) && !EngineLoopInitCompleteHandle.IsValid())` | `846: // every module phase, and OnFEngineLoopInitComplete fires at :5093 — this`; the `if` is at **`:850`** | **WRONG-LINE** (real `:850`; the quoted line is `:850`) |
| `:852` | `AddUObject` | `852: EngineLoopInitCompleteHandle = FCoreDelegates::OnFEngineLoopInitComplete.AddUObject(` | **VALID** |
| `:858` | `⛔ R1 — ONLY THE ACTIVE SETTINGS OBJECT MAY APPLY` | `858: void UGNGameUserSettings::HandleEngineLoopInitComplete()`; the quoted text is `859: // ⛔ R1 — ONLY THE ACTIVE SETTINGS OBJECT MAY APPLY. AddUObject keeps the` | **VALID line, quote off-by-one** (`:859`) |
| `:1807` | heading `N1 —` | `1807: default:`; `1808: // N1 — a persisted value outside EGN_GIMode is a recorded no-write,` | **WRONG-LINE** (off-by-one; real `:1808`) |
| `:1887` | heading `N1 —` | `1887: default:`; `1888: // N1 — same rule as the GI switch: an out-of-range persisted value is` | **WRONG-LINE** (off-by-one; real `:1888`) |
| `:1969` | heading `N1 —` | `1969: default:`; `1970: // N1 — the third switch gets the same rule. The VSM->CSM substitution` | **WRONG-LINE** (off-by-one; real `:1970`) |
| `:2273` | BUG-1: `return bGNDLSSSurfaceOwned && GNDLSSOwnershipSchema >= GNDLSSOwnershipSchemaCurrent;` | exact at `:2273` | **VALID** |
| `:2293-2294` | `⛔ R2 — THE LATCH IS NOT AT THE TOP ANY MORE` | `2293: void UGNGameUserSettings::SetRayReconstruction(bool bEnabled)` `2294: {`; the quoted text is `2295: // ⛔ R2 — THE LATCH IS NOT AT THE TOP ANY MORE. It used to sit above every` | **VALID as function identity; quote WRONG-LINE by 1** (`:2295`) |
| `:2310` | one of the two refusal arms | `2310: // D10, direction 2 of 2. Two independent ways the request is impossible, and`; first arm is **`:2314 if (!IsDLSSAvailable())`** | **WRONG-LINE** (real `:2314`) |
| `:2322` | refusal arm | `2322: if (!IsRayReconstructionAvailable())` | **VALID** |
| `:2336-2337` | "accepted latch" | `2336: // RR On while the AA row is not DLSS SELECTS DLSS in the same act — the` `2337: // invariant in both directions, so the player never has to know the order.`; the accepted latch is **`:2333-2334`** (`bGNDLSSSurfaceOwned = true;` / `GNDLSSOwnershipSchema = GNDLSSOwnershipSchemaCurrent;`) | **WRONG-LINE** (real `:2333-2334`) |
| `:3194` | boot latch `bGNDLSSSurfaceOwned = GIsRunning;` | exact at `:3194`; `:3195 GNDLSSOwnershipSchema = GIsRunning ? GNDLSSOwnershipSchemaCurrent : 0;` | **VALID** |
| `:3195` | schema latch (v_pointers) | exact at `:3195` | **VALID** |
| `:2267` | `IsDLSSSurfaceOwnedByPlayer` definition (v_pointers) | `2267: bool UGNGameUserSettings::IsDLSSSurfaceOwnedByPlayer() const` | **VALID** |

---

## 6. Counts

| Target | Citations checked | VALID | WRONG-LINE (incl. CLAIM-FALSE/off-by-one) | PAST-EOF | UNVERIFIABLE (attribution) |
|---|---|---|---|---|---|
| `GNAudioDirector.cpp` — inventory set | 21 | 21 at HEAD | 0 | 0 | 0 line-attribution (1: `:1839` had no citing text found — counted below) |
| `GNAudioDirector.cpp` — doc-quoted | 6 doc sites | 2 | 4 | 0 | 0 |
| `GNAudioDirector.h` | 9 | 4 (`:241-249`, `:384-423`, `:626-627`; `:38` valid-line/stale-content) | 2 (`:29` CLAIM-FALSE, `:62-72`) | 0 | 3 (`:151`, `:159`, `:653`) |
| `GNGameUserSettings.cpp` — minimum | 28 | 28 | 0 | 0 | 0 |
| `GNGameUserSettings.cpp` — remainder | 14 | 8 (6 exact + 2 valid-line/quote-off-by-one) | 6 | 0 | 0 |
| `GNGameUserSettings.cpp` — sub-pointers | 20 | 20 | 0 | 0 | 0 |
| **Totals** | **98** | **82** | **12** (4 aud-cpp + 2 header + 6 GUS) | **0** | **4** (`:1839`, `.h:151`, `.h:159`, `.h:653`) |

`ui_recount`'s settings work is clean: **all 28 minimum ranges and all 20 sub-pointers are exact.**
The six GUS failures are all in the `docs_3_receipts.md` R1/R2/N1 rows, not in `ui_recount`.

---

## 7. Key corrections

1. **`docs/topic/known-false-claims.md` (worktree `:1876`, `:1905`, `:1945`; HEAD `:1810`,
   `:1839`, `:1879`) has four stale `GNAudioDirector.cpp` pointers.** The attenuation-ordering
   defect is at **`:2414-2532`** (not `:1853-1904`), the "Too wet and completely flat" sentence at
   **`:2471-2473`** (not `:1876-1879`), the fix `ReverbInnerCm = …` at **`:2496-2498`** (not
   `:1902-1904`), and the `bEnableReverbSend` paragraph at **`:2520-2523`** (not `:1926-1929`).
   Every claim is true; every pointer is stale.

2. **`docs/topic/audio-and-music.md:161` occlusion pointers are stale by +657/+658.**
   `:1765`/`:1775` (`Settings.bEnableOcclusion = false;`) are really **`:2422`/`:2432`**, the
   comment (`No occlusion path exists to enable.`) is **`:2431`**, and `:1764`/`:1773`
   (`bSpatialize`) are **`:2421`/`:2430`**. At HEAD `:1765` is `return false;`.

3. **`GNAudioDirector.h:29` is quoted as live by four doc sites — `AGENTS.md:716` (HEAD `:690`),
   `README.md:1688`/`:1725` (HEAD `:1649`/`:1686`), `docs/topic/audio-and-music.md:460` — and it
   is CLAIM-FALSE.** Line 29 is a PCM/attenuation comment. The phrase "the MetaSound families"
   appears only at **`:35`**, inside the retraction sentence "WAS ITSELF THE FICTION, and it has
   been cut rather than corrected". The header does not "already call them" that; the docs are
   warning about a sentence that is now its own retraction.

4. **`GNAudioDirector.h:38` still reads "11 contract parameters"; the plan defines 8 slots /
   7 distinct names** (`Research/audio_execution_plan.md:63-68`; `InThreatState` on two rows).
   Exact replacement: `// ZERO of the 8 contract parameter slots (7 distinct names) bound, 1 of 6
   footstep waves bound, ZERO C++`. The long-form replacement block for `:35-41` is
   `Research/metasound_orphan_redecision_2026-10-06.md` §4.2, explicitly not applied.

5. **`docs_3_receipts.md` R1/R2/N1 rows: 6 pointers wrong (3 are off-by-one), 2 quote-shifted.**
   `:846` → `:850` (the quoted `if`); `:858` → quote is `:859`; `:2310` → `:2314` (first refusal
   arm; `:2310` is the D10 comment); `:2336-2337` → `:2333-2334` (accepted latch; `:2336-2337` is
   the coercion comment); `:2293-2294` → quote is `:2295`; `:1807`/`:1887`/`:1969` are `default:`
   lines and the `N1 —` heading is at `:1808`/`:1888`/`:1970`. `:852`, `:2322`, `:2273`, `:3194`
   are correct. The INDEX also attributes this series to `docs_2`, but `docs_2_registry.md`
   contains no mention of the file — the claims live in `docs_3_receipts.md`.

**Flagged observation (not counted as a wrong line):** the uncommitted worktree **already
implements `design_defend`'s own recommendation** for `GNAudioDirector.cpp:1394-1408` — the
"left at defaults ON PURPOSE" block is deleted and replaced with
`Context.bInPuddle = Character->IsInPuddle();` / `Context.PuddleStrength = Character->GetPuddleStrength();`
(worktree `:1398-1408`). So that citation is correct **only against HEAD/committed code**; any doc
sentence asserting the emitter deliberately leaves the puddle fields false is stale against the
working tree. Note the worktree edit is NOT committed, and all worktree lines ≥ HEAD `:1423` are
shifted by +2.

---

## 8. UNVERIFIED / notes

- **`.h:151`, `.h:159`, `.h:653`** — the lines exist and their subjects match what a citation
  would plausibly assert (registry correction; the removed `Audio/Voice/` check; the
  `GetLastFootstepSurface` rationale), but **no receipt or doc citing these three pointers was
  found** in `_staging/roadmap/*.md`, `AGENTS.md`, `README.md` or `docs/`. Attribution UNVERIFIED.
- **`:1839`** — line exists and is the `GetMusicLoudnessDb()` read, but neither `audio_seams_receipt.md`
  nor `ui_recount_receipt.md` cites it; attribution UNVERIFIED (the value itself is part of the
  verified `:1831-1869` body).
- **The redecision's own replacement block** (`Research/metasound_orphan_redecision_2026-10-06.md`
  `:405-420`) carries internal `GNAudioDirector.cpp` pointers that do NOT match HEAD: it says
  `Park_Ambience (:590, :638)` (HEAD: `:631` and `:679`) and `bEnableOcclusion is false at :2139
  and :2149` (HEAD: `:2422`, `:2432`). Its `:1437-1444` was not checked. Out of this brief's
  scope, but do not paste the block's pointers as-is.
- **No build, editor, test, or git write was performed.** No compilation claim is made or implied.
- Doc line numbers drift: `AGENTS.md`, `README.md` and `known-false-claims.md` are dirty against
  HEAD (see §0). `docs/ROADMAP.md` is untracked and has no HEAD copy.
- `docs_pointer_audit.md` independently reached the same conclusions for `.h:29` (`:85`) and
  `.h:62-72` (`:79`); this receipt confirms both by re-reading the source rather than inheriting them.
