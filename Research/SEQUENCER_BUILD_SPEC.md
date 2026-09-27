# SEQUENCER_BUILD_SPEC — how to actually build `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`

> **Lane:** Sequencer + SFX spec owner. **Written:** 2026-09-26.
> **Scope:** turns `CUTSCENE_SPECS.md` (narrative, settled) into a buildable Sequencer asset spec. **The narrative is not changed here.** Shot counts, shot durations, TTS line assignments and transitions are carried forward verbatim.
> **Engine:** UE **5.8.3**, CL 58210709, at `C:\Users\Ignat\UE5.8\UE_5.8`.
> **Files written:** this file and `SFX_IMPLEMENTATION_SPEC.md`. **Nothing else was created or modified.** No editor, Blender, REAPER, UBT build, llama-server or ask-eyes was launched. `Source/`, `Config/`, `Content/`, `Audio/` and the `.uproject` were not touched.

---

## 0. What this lane had to fix, and what it found

`CUTSCENE_SPECS.md:229` closed with a hand-off, and the hand-off was honest:

> *"I am not naming specific Sequencer UI track labels beyond `Camera`, `Audio` and `Event`, because **no Sequencer has ever been opened in this project** and I cannot verify what the 5.8 Sequencer calls its tracks. The structure above is engine-accurate; the menu labels are the Sequencer agent's to confirm."*

**This file is that verification.** Every track type, section class and menu label below is quoted from installed engine source with a `file:line`. Where a name could not be pinned down, it is in the `UNVERIFIED` register in §11 with the exact check to run. **No track type in this document is invented.**

### 0.1 Two findings that change other lanes' documents

**(a) 🔴 DLSS IS NOW INSTALLED AND WORKING. `AGENTS.md` §2.6 is stale.**

`AGENTS.md` §2.6 states DLSS SR/RR are *"❌ недостижимо — плагина за логин-гейтом"*, and cites as proof that `r.NGX.DLSS.Enable` logs `deferred - dummy variable created`. That was true on 25.09. It is not true now:

| Evidence | Source |
|---|---|
| `E:\GNight\Plugins\DLSS\DLSS.uplugin` exists, `"VersionName": "8.8.0-NGX310.9.1"`, `"EngineVersion": "5.8.0"`, 9 modules incl. `NGXD3D12RHI` | on disk |
| `E:\GNight\Plugins\DLSSMoviePipelineSupport\DLSSMoviePipelineSupport.uplugin` exists, `"VersionName": "8.8.0"` | on disk |
| `"DLSS": {"Enabled": true}`, `"Streamline": {"Enabled": true}`, `"DLSSMoviePipelineSupport": {"Enabled": true}` in `NightWithGrandpa.uproject` | on disk |
| `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` | `Saved/Logs/NightWithGrandpa.log:2942` |
| `LogDLSS: QualityMode -2/-1/0/1/3: bSupported = 1` (only mode `2` = Ultra Performance is unsupported) | log:2930–2940 |
| `LogDLSSNGXRHI: NVIDIA NGX DLSS is supported by the currently installed driver` | log:2925 |
| `LogStreamline: NVIDIA Streamline supported 1`; `kFeatureReflex -> eOk` | log:2988, 2975 |
| `LogModuleManager: InternalLoadLibrary: 'DLSSMoviePipelineSupport'` | log:2951 |
| `kFeatureDLSS_G -> (6, Result::eErrorNoSupportedAdapterFound)` — **frame generation still unavailable** (Ampere) | log:2954 |

**Consequence for this lane:** `AGENTS.md` §4 item 10 (*"починить дефолт `AAMode` с `DLSSQuality` на `TSR`"*) is **obsolete** — the config already sets `LogConfig: Set CVar [[r.AntiAliasingMethod:4]]` (log:647) and DLSS SR now genuinely works. **The MRQ DLSS setting in §9 below is therefore buildable, not aspirational.** Whoever owns `AGENTS.md` should correct §2.6; I have not edited it.

⚠ **But do not over-read this, and here is the correction.** `UI_SPEC.md` §6.4–6.5 (written 01:05, after this file's first draft) finds that **`IsDLSSAvailable()` in `GNGameUserSettings` probes cvars that do not exist**, and that **`r.AntiAliasingMethod` has no DLSS value at all** in 5.8. So: **DLSS *rendering* now works; the *settings menu* still misreports it.** Those are different claims and only the first is verified. A player moving the DLSS slider may still get nothing, and that is a `GNGameUserSettings` bug, not a plugin problem. **My §9 recommendation to use `DLAA` for cutscene frames is unaffected** — it is an MRQ setting, not a menu one — but anyone who reads §0.1a as "DLSS is now solved" would be wrong.

⚠ **And the audit method I would have used is itself refuted.** `FOR_RESEARCHER.md` **REFUTED-1** (verification pass 2, 2026-09-26 — *this file appeared at 00:59:42, mid-session, after my first check found it absent*) overturns the doctrine I was about to lean on: **a `Set CVar` line does not prove a cvar is live, and `deferred - dummy variable created` does not prove it is dead.** The value and its `SetBy` priority are held by a dummy and transferred on real registration (`ConfigUtilities.cpp:412-426`, `ConsoleManager.cpp:3326-3346`); and `Set CVar` is logged **only on a change** (`ConfigUtilities.cpp:388`), so a cvar set to the value it already holds logs nothing. **A boot log cannot establish a cvar's state in either direction.** The correct method is `SearchCVars <name>` at runtime. **The one thing in this file that rests on a log line is §9's DLAA recommendation, and that is a *capability* claim (`DLSS supported DLSS-SR=1`, log:2942), not a cvar-state claim — it stands.**

**(b) 🔴 `CUTSCENE_SPECS.md` §5.3's licence ledger is one revision out of date — and the correction is worse.**

`CUTSCENE_SPECS.md:241-243` says *"44 YES — shippable, licence recorded"*. `AUDIO_SOURCES.md` (129 512 B, **modified 2026-09-26 00:02 — four hours after `CUTSCENE_SPECS.md`**) now says:

> | **0** | **YES — nothing in this project is licence-clear for a commercial release** |
> | **48** | **NO** — must not ship (44 voice + 4 album tracks) |
> | **3** | **REPLACE** — provenance destroyed |

So the 44 XTTS lines moved from **YES to NO**: CPML restricts *"a machine learning model **and its outputs**"*. This does not change my conclusions — it makes them **stricter**. §8 below is written against the corrected ledger, and there is now **not one licence-clear audio asset of any kind in the project.**

---

## 1. VERIFIED Sequencer track and section types (UE 5.8.3)

**How to check any row yourself:** the track class is in `Engine\Source\Runtime\MovieSceneTracks\Public\Tracks\<Name>.h`; the section class is in `...\Public\Sections\<Name>Section.h`; the label you see in the `+ Track` menu is a `LOCTEXT("AddTrack…")` string inside the track editor, and the track editors live in **`Engine\Source\Editor\MovieSceneTools\Private\TrackEditors\`** (note: the old `Editor\MovieSceneTracksEditor` module does **not** exist in 5.8 — I checked; do not go looking for it).

### 1.1 Master table

| Purpose | Track class (verified) | Section class (verified) | `+ Track` menu label (verified) | Track display name (verified) |
|---|---|---|---|---|
| **Camera cut** | `UMovieSceneCameraCutTrack` | `UMovieSceneCameraCutSection` | **`"Camera Cut Track"`** | `LOCTEXT("TrackName", "Camera Cuts")` |
| **Camera/actor transform** | `UMovieScene3DTransformTrack` | `UMovieScene3DTransformSection` | *no master-level entry* — added per binding as **`"Transform"`** | `NSLOCTEXT(…,"DefaultLabel","Transform")` |
| **Shots** | `UMovieSceneCinematicShotTrack` | `UMovieSceneCinematicShotSection` | *no `BuildAddTrackMenu` — see §11.2* | `LOCTEXT("TrackName", "Shots")` |
| **Audio** | `UMovieSceneAudioTrack` | `UMovieSceneAudioSection` | **`"Audio Track"`** | `LOCTEXT("TrackName", "Audio")` (editor) |
| **Event (call Blueprint/subsystem)** | `UMovieSceneEventTrack` | `UMovieSceneEventSection` | **`"Event Track"`** — *gated, see §11.3* | `LOCTEXT("TrackName", "Events")` |
| **Fade** | `UMovieSceneFadeTrack` | `UMovieSceneFadeSection` | **`"Fade Track"`** — *gated, see §11.3* | `LOCTEXT("TrackName", "Fade")` |
| **Skeletal animation** | `UMovieSceneSkeletalAnimationTrack` | `UMovieSceneSkeletalAnimationSection` | ✅ exists (anim section) | `LOCTEXT("TrackName", "Animation")` (editor: `"Skeletal Animation"`) |
| **Subtitles** | `UMovieSceneSubtitlesTrack` ⚠ **plugin, off by default** | `UMovieSceneSubtitleSection` | **`"Subtitles Track"`** | `LOCTEXT("SubtitlesTrackName", "Subtitles")` |
| **Sequence/user parameter** | `UMovieSceneParameterTrack` | `UMovieSceneParameterSection` | ✅ exists | — |
| **Visibility** | `UMovieSceneVisibilityTrack` | `UMovieSceneVisibilitySection` | ✅ exists | — |
| **Attach (parent constraint)** | `UMovieScene3DAttachTrack` | `UMovieScene3DAttachSection` | ✅ exists | — |

**There is no `MovieSceneSubtitlesTrack` in `MovieSceneTracks`.** It lives in a plugin — see §1.3, which is the single most consequential verification in this document.

### 1.2 Quoted source, line by line

**Camera cut.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieSceneCameraCutTrack.cpp:231
    return LOCTEXT("TrackName", "Camera Cuts");

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/CameraCutTrackEditor.cpp:104
    FText FCameraCutTrackEditor::GetDisplayName() const
    { return LOCTEXT("CameraCutTrackEditor_DisplayName", "Camera Cut"); }

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/CameraCutTrackEditor.cpp  (BuildAddTrackMenu)
    LOCTEXT("AddCameraCutTrack", "Camera Cut Track"),
    LOCTEXT("AddCameraCutTooltip", "Adds a camera cut track, as well as a new camera cut at the
            current scrubber location if a camera is selected."),
    FSlateIcon(FAppStyle::GetAppStyleSetName(), "Sequencer.Tracks.CameraCut"),
```
The same `BuildAddTrackMenu` also registers a context-menu toggle: `LOCTEXT("CanBlendShots", "Can Blend")` — *"Enable shot blending on this track, making it possible to overlap sections."* **This is how `CS_MIDPOINT` shot 5 and `CS_FINALE` shot 6 get their "no cut" moves: overlap two camera-cut sections and enable `bCanBlend` on the track.** Both sequences need it; neither spec mentioned it.

**Transform.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieScene3DTransformTrack.cpp:42-49
    FText UMovieScene3DTransformTrack::GetDisplayName() const
    {   FText CustomDisplayName = Super::GetDisplayName();   …
        return NSLOCTEXT("MovieScene3DTransformTrack", "DefaultLabel", "Transform"); }

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/TransformTrackEditor.cpp:1352
    FText F3DTransformTrackEditor::GetDisplayName() const
    { return LOCTEXT("3DTransformTrackEditor_DisplayName", "3D Transform"); }

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/TransformTrackEditor.cpp (BuildObjectBindingTrackMenu)
    NSLOCTEXT("Sequencer", "AddTransform", "Transform"),
    NSLOCTEXT("Sequencer", "AddTransformTooltip", "Adds a transform track."),
    … if (ObjectClass != nullptr && (ObjectClass->IsChildOf(AActor::StaticClass())
                                    || ObjectClass->IsChildOf(USceneComponent::StaticClass())))
```
⚠ **There is no `BuildAddTrackMenu` on the transform track editor** — it is added **per object binding** from the `+ Track` button on a binding row, and only for `AActor`/`USceneComponent` bindings. Practical consequence: a Sequencer script cannot add a transform track to a binding that does not already exist, and there is no "master-level" transform track to add. This is the mechanical reason a cinematic needs a bound camera actor rather than a loose camera.

`UMovieScene3DTransformSection` exposes (all in `MovieScene3DTransformSection.h`): `EulerTransform` (`:194`/`:214` UCLASSes), rotation modes `EST_OnlyWhenSelected` / `EST_Always` / `EST_Never` (`:28-30`, `DisplayName` quoted verbatim), `"Use Quaternion Interpolation"` (`:330`), `"Show 3D Trajectory"` (`:395`). **Which rotation modes exactly exist is in the header at those three lines — read them before authoring interpolation; the names above are the literal `UMETA(DisplayName=…)` strings.**

**Shots.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieSceneCinematicShotTrack.cpp:153
    return LOCTEXT("TrackName", "Shots");

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/CinematicShotTrackEditor.cpp:69
    FText FCinematicShotTrackEditor::GetDisplayName() const
    { return LOCTEXT("ShotTrackEditor_DisplayName", "Shot"); }
```
`UMovieSceneCinematicShotSection` carries `FString ShotDisplayName` + `GetShotDisplayName()` / `SetShotDisplayName()` (`MovieSceneCinematicShotSection.h:41,45,49,57`) — **this is the per-shot name field the shot table below should write into.** The section's right-click menu is verified: `LOCTEXT("ShotMenuText", "Shot")` with `LOCTEXT("TakesMenu", "Takes")`, `LOCTEXT("NewTake", "New Take")`, `LOCTEXT("InsertNewShot", "Insert Shot")`, `LOCTEXT("DuplicateShot", "Duplicate Shot")`, `LOCTEXT("EditMetaData", "Edit Meta Data")`, `LOCTEXT("RenderShot", "Render Shot")`, `LOCTEXT("RenameShot", "Rename Shot")` (`CinematicShotSection.cpp:283-346`). **`Render Shot` is a per-shot MRQ entry point** — the cheapest verification path for §9.

**Audio.**
```
Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/AudioTrackEditor.cpp:1495
    FText FAudioTrackEditor::GetDisplayName() const
    { return LOCTEXT("AudioTrackEditor_DisplayName", "Audio"); }

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/AudioTrackEditor.cpp:1524
    LOCTEXT("AddTrack", "Audio Track"),
    LOCTEXT("AddTooltip", "Adds a new audio track that can play sounds."),
    FSlateIcon(FAppStyle::GetAppStyleSetName(), "Sequencer.Tracks.Audio"),

…and, per binding (BuildObjectBindingTrackMenu):
    LOCTEXT("AddAttachedAudioTrack", "Audio"),
    LOCTEXT("AddAttachedAudioTooltip", "Adds an audio track attached to the object."),
```
`AudioTrackEditor.cpp:57` includes `"Sections/MovieSceneAudioSection.h"` — that is the section class, confirmed by include rather than by guess. `UMovieSceneAudioSection` has `GetPlaybackSound()` (`AudioTrackEditor.cpp:990`) and a `"Play Until Finished"` boolean (`MovieSceneAudioSection.h:362`).

**Event.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieSceneEventTrack.cpp:161
    return LOCTEXT("TrackName", "Events");

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/EventTrackEditor.cpp:91
    FText FEventTrackEditor::GetDisplayName() const
    { return LOCTEXT("EventTrackEditor_DisplayName", "Event"); }

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/EventTrackEditor.cpp (BuildAddTrackMenu)
    UMovieSceneSequence*       RootMovieSceneSequence = GetSequencer()->GetRootMovieSceneSequence();
    FMovieSceneSequenceEditor* SequenceEditor = FMovieSceneSequenceEditor::Find(RootMovieSceneSequence);
    if (SequenceEditor && SequenceEditor->SupportsEvents(RootMovieSceneSequence))
    {   MenuBuilder.AddSubMenu(
            LOCTEXT("AddEventTrack", "Event Track"),
            LOCTEXT("AddEventTooltip", "Adds a new event track that can trigger events on the timeline."), … … }
```
⚠ **The Event track is conditionally registered.** If `SupportsEvents()` is false for the root sequence, the menu entry does not exist at all. The entire voice architecture in §7 rides on this track. **First build action, before anything else: prove the Event track can be added.** See §11.3 for the exact check.

**Fade.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieSceneFadeTrack.cpp:33
    return LOCTEXT("TrackName", "Fade");

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/FadeTrackEditor.cpp (BuildAddTrackMenu)
    LOCTEXT("AddFadeTrack", "Fade Track"),
    LOCTEXT("AddFadeTrackTooltip", "Adds a new track that controls the fade of the sequence."),

…and FFadeTrackEditor::SupportsSequence:
    return InSequence->IsTrackSupported(UMovieSceneFadeTrack::StaticClass()) == ETrackSupport::Supported;
```
Also gated. `UMovieSceneFadeSection` exists (`MovieSceneFadeSection.h:22` UCLASS).

**Skeletal animation.**
```
Engine/Source/Runtime/MovieSceneTracks/Private/Tracks/MovieSceneSkeletalAnimationTrack.cpp:175
    return LOCTEXT("TrackName", "Animation");

Engine/Source/Editor/MovieSceneTools/Private/TrackEditors/CommonAnimationTrackEditor.cpp:1564
    FText FCommonAnimationTrackEditor::GetDisplayName() const
    { return LOCTEXT("CommonAnimationTrackEditor_DisplayName", "Skeletal Animation"); }
```
⚠ An **Animation** section plays a named sequence on an **AnimBlueprint that already has a matching `Sequence Player` node**. It is not a raw `AnimSequence` drop onto a mesh. `CS_MIDPOINT` shot 5 and `CS_FINALE` shot 4 therefore need an **AnimBP for `GN_Grandpa`**, which does not exist in `Content/` (census in §3.1).

### 1.3 🔴 Subtitles: a real track exists, it is in a disabled plugin, and it is wrong for this project

This is the verification the previous lane could not do, and the answer changes the architecture.

```
Engine/Plugins/SubtitlesAndClosedCaptions/SubtitlesAndClosedCaptions.uplugin
    "FriendlyName": "Subtitles and Closed Captions",
    "EnabledByDefault": false,          <-- must be explicitly enabled in the .uproject
    "Installed": false,
    "IsBetaVersion": true,

Engine/Plugins/SubtitlesAndClosedCaptions/Source/SubtitlesAndClosedCaptions/Public/MovieSceneSubtitlesTrack.h:13-16
    UCLASS(MinimalAPI)
    class UMovieSceneSubtitlesTrack : public UMovieSceneNameableTrack { … };

Engine/Plugins/SubtitlesAndClosedCaptions/Source/SubtitlesAndClosedCaptions/Public/MovieSceneSubtitleSection.h:16-21,44-45
    UCLASS(MinimalAPI)
    class UMovieSceneSubtitleSection : public UMovieSceneSection, public IMovieSceneEntityProvider
    {   …
        UPROPERTY(EditAnywhere, Category = "Subtitles")
        TObjectPtr<const USubtitleAssetUserData> Subtitle;      <-- ONE baked subtitle asset per section

Engine/Plugins/SubtitlesAndClosedCaptions/Source/SubtitlesAndClosedCaptionsEditor/Private/SubtitlesTrackEditor.cpp
    :34   return LOCTEXT("SubtitilesTrackEditor_DisplayName", "Subtitles");
    :40   LOCTEXT("AddTrack", "Subtitles Track"),
    :41   LOCTEXT("AddTooltip", "Adds a new subtitles track that can display subtitles and closed captions."),
    :69   NewTrack->SetDisplayName(LOCTEXT("SubtitlesTrackName", "Subtitles"));

Engine/Plugins/SubtitlesAndClosedCaptions/Source/SubtitlesAndClosedCaptions/Private/MovieSceneSubtitlesTrack.cpp:14,26-45
    constexpr float DefaultSubtitleSectionDuration = 3.f;
    const float SubtitleDuration = Subtitle.GetMaximumDuration();   // baked into the asset
    … if (Subtitle.Subtitles.IsEmpty()) NewSection->SetColorTint(FColor::Orange);  // "duration was defaulted"
```
It is a real, shipped Epic track. **Three facts disqualify it for this project:**

1. **A subtitle section holds one `USubtitleAssetUserData` — one baked, single-language, fixed-timing asset.** 11 of 22 lines diverge ≥ 0.5 s between RU and EN (§7.3). A baked track is **wrong in one of the two languages by construction**, and the game is bilingual at runtime (`UGNVoiceSubsystem::SetLanguage`).
2. **The plugin is `EnabledByDefault: false`.** Turning it on is a `.uproject` edit — a file this lane does not own, and a decision the orchestrator should make deliberately, not a side effect of a cutscene build.
3. **The subsystem already does this better and free** — it ticks, fades (0.25 s in / 0.5 s out), localises, and matches audio because both come from the same manifest row (`GNVoiceSubsystem.cpp:339-362`).

**Verdict: do not build a Subtitles track. See §7 for the full decision and the fallback if a UI lane insists.**

### 1.4 Section header labels are dynamic in 5.8 — do not expect a fixed name

There is no `GetSectionName()` in 5.8. The interface method is:

```
Engine/Source/Editor/Sequencer/Public/ISequencerSection.h:188,198
    virtual FText GetSectionTitle()  const { return FText(); }
    virtual FText GetSectionToolTip() const { return GetSectionTitle(); }
```

and the titles are computed at runtime:

| Section | Title source (verified) |
|---|---|
| Camera cut | `FCameraCutSection::GetSectionTitle()` → `HandleThumbnailTextBlockText()` — `MovieSceneTools/Private/Sections/CameraCutSection.cpp:171` |
| Shot | `FCinematicShotSection::GetSectionTitle()` → thumbnail text, **empty while the rename field is visible** — `CinematicShotSection.cpp:64` |
| Audio | `FAudioSection::GetSectionTitle()` → the **sound asset's name** — `AudioTrackEditor.cpp:989-995` |
| Anim | `FCommonAnimationSection::GetSectionTitle()` → the **animation asset's name** — `CommonAnimationTrackEditor.cpp:687` |
| Sub-track | `TSubSectionMixin::GetSectionTitle()` → the **inner sequence's name**, else `LOCTEXT("NoSequenceSelected", "No Sequence Selected")` — `MovieSceneTools/Public/TrackEditors/SubTrackEditorBase.h:199-208` |

**So: a shot section shows a camera name, an audio section shows a sound name, an anim section shows an animation name.** When scripting verification, match on the *class*, not the label.

### 1.5 The DLSS item is a **Movie Render Pipeline setting**, not a Sequencer track

The brief asked for "the DLSS movie-pipeline section". It is not a section and it does not appear in a sequence. It is an MRQ setting class, in the project-local plugin:

```
E:\GNight\Plugins\DLSSMoviePipelineSupport\Source\DLSSMoviePipelineSupport\Public\MoviePipelineDLSSSetting.h:30-52
    UCLASS(MinimalAPI, BlueprintType)
    class UMoviePipelineDLSSSetting : public UMoviePipelineViewFamilySetting
    {
    #if WITH_EDITOR
        virtual FText GetDisplayText() const override
        { return NSLOCTEXT("MovieRenderPipeline", "DlssSettingDisplayName", "DLSS/DLAA"); }
    #endif
        virtual void SetupViewFamily(FSceneViewFamily& ViewFamily) override;
        virtual void GetFormatArguments(FMoviePipelineFormatArgs& InOutFormatArgs) const override;
        virtual void ValidateStateImpl() override;
        UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "DLSS/DLAA settings", DisplayName = "DLSS Quality")
        TEnumAsByte<EMoviePipelineDLSSQuality> DLSSQuality;
    };

…:19-28  enum EMoviePipelineDLSSQuality : int
        { DLAA, Ultra Quality, Quality, Balanced, Performance, UltraPerformance }
```
`DLSSMoviePipelineSupport.uplugin` depends on `MovieRenderPipeline` and `DLSS` (both enabled) and is `"EnabledByDefault"`-irrelevant here because the `.uproject` already lists it as `true`. `SetupViewFamily` "is run right before rendering starts which forwards all required info to DLSS plugin" (header comment, `:42`).

**What this means for the cutscenes:** a Level Sequence carries **no** DLSS setting. DLSS/DLAA quality is chosen in the **MRQ job's setting list**, and the sequence is the job's input. So DLSS is a *render* decision made once per sequence, not per shot. §9.

---

## 2. Track layout common to all three sequences

Two cameras' worth of things are needed and one of them (`Shots`) may be auto-created. Everything below is ordered top-of-outliner to bottom.

```
SEQUENCE  (LevelSequence asset, e.g. /Game/GrandpaNight/Sequences/CS_INTRO)
│
├─ [root]  Camera Cut Track ........... UMovieSceneCameraCutTrack / UMovieSceneCameraCutSection
│                                        one section per shot; bCanBlend ON for the two
│                                        "no cut" moves (MIDPOINT.5, FINALE.6)
│                                        AND for MIDPOINT.2-3 and FINALE.4 (see shot tables)
│
├─ [root]  Event Track ................ UMovieSceneEventTrack / UMovieSceneEventSection
│                                        one key per TTS line, calling
│                                        UGNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId::…)
│                                        ← GATED. Prove the track exists before planning (§11.3)
│
├─ [root]  Fade Track .................. UMovieSceneFadeTrack / UMovieSceneFadeSection
│                                        INTRO: the shot-7 beam flash-out.
│                                        FINALE: 88.0 s → 90.0 s.
│                                        ← GATED (§11.3)
│
├─ [root]  Audio Track ................. UMovieSceneAudioTrack / UMovieSceneAudioSection
│                                        the beds. ⚠ ALL BEDS ARE UNBUILDABLE TODAY (§8)
│
├─ [root]  Audio Track (7.1, Surround).. ditto — a separate section per bed layer
│
├─ BINDING  "CAM_ShotA" (Spawnable) .. ALevelSequenceActor + ACineCameraActor  ← per §4.1
│   └─ Transform ..................... UMovieScene3DTransformTrack / UMovieScene3DTransformSection
│                                        translation + rotation keys, one section per shot
│   └─ 3D Attach (optional) .......... UMovieScene3DAttachTrack / UMovieScene3DAttachSection
│
├─ BINDING  "CAM_ShotB" (Spawnable) .. ditto
└─ BINDING  "GN_Grandpa" (Spawnable) . GN_Grandpa.uasset  (EXISTS, 77 400 936 B)
    ├─ Transform ..................... move/turn keys (MIDPOINT.5, FINALE.4)
    └─ Animation .................... UMovieSceneSkeletalAnimationSection
                                        ⚠ REQUIRES AN AnimBP THAT DOES NOT EXIST (§3.1)
```

**Verified vs. author-choice, stated plainly:**

| Element | Status |
|---|---|
| Track **classes** and **section classes** in the diagram above | ✅ **verified from source**, §1.1–1.2 |
| `+ Track` menu **labels** | ✅ **verified from source**, §1.2 |
| `Shots` track placement and whether it auto-creates | ⚠ **author choice + UNVERIFIED**, §11.2 |
| Whether one camera binding per shot vs one binding for the whole sequence | **[PROPOSED] author choice.** One binding per shot is cleaner for authoring but multiplies spawnables; one binding with 22 transform sections is fewer objects and the sections *are* the shots. **Recommendation: one binding per shot** for `CS_INTRO`/`CS_FINALE` (long moves, per-shot framing) and one binding for `CS_MIDPOINT` (short, mostly locked-off) — no, actually: **use one binding per shot everywhere.** The cost is a few spawnable actors; the benefit is that a shot can be re-timed or re-framed without touching its neighbours, and `Render Shot` works per shot. |
| `bCanBlend` usage | **[PROPOSED]** — verified to exist, but the overlap pattern is a design decision |
| Actor spawn mode (Spawnable vs possessable) | **[PROPOSED]** Spawnable for cameras. Rationale in §4.1. |

### 2.1 Camera handling — the one decision that can silently kill the voice

`CUTSCENE_SPECS.md:225` flagged this as untested and recommended not possessing the camera away from `AGNCharacter`. I re-read the code and **that recommendation is confirmed and hardened**, because the failure mode is worse than "untested":

```
Source/GrandpaNight/GNVoiceSubsystem.cpp:300-318
    // --- Audio component on the player ---
    UAudioComponent* Comp = nullptr;
    if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
    {
        if (APawn* Pawn = PC->GetPawn())
        {
            Comp = NewObject<UAudioComponent>(Pawn);
            Comp->SetSound(ActiveWave);
            Comp->bAllowSpatialization = false;   // 2D — voice-over style
            Comp->bIsUISound = true;
            Comp->RegisterComponentWithWorld(GetWorld());
            Comp->Play(0.0f);
            ActiveAudio = Comp;
        }
    }

    LineTimer = (Language == EGNAudioLanguage::English) ? Line.DurationEn : Line.DurationRu;
    …
    return true;          // ← returns TRUE whether or not Comp was created
```

**Three verified consequences, all load-bearing for the build:**

1. **If the pawn is null at the moment an Event-track key fires `PlayVoiceLine`, the line plays nothing and the function returns `true`.** No error, no log, no sound. `TickVoice` then counts `LineTimer` down and fires `OnLineFinished` on schedule, so **any sequencing logic that chains off `OnLineFinished` advances as if the line had played.** This is a silent-audio failure that a screenshot will not catch.
2. **The audio component is parented to the pawn** (`NewObject<UAudioComponent>(Pawn)`). Possessing a camera actor away from `AGNCharacter` destroys the component; `TickVoice:387-390` then calls `StopActive()` early. Same outcome.
3. **The subsystem is a `UTickableWorldSubsystem`** (`GNVoiceSubsystem.h:73`) — it is created and torn down with the world. **Any level load inside a cutscene destroys the subtitle and the audio mid-line.**

**Therefore, the binding mechanism must be:**

> **[PROPOSED] Do NOT possess a camera. Leave `AGNCharacter` possessed the whole time. Drive the cutscene view by (a) setting `FirstPersonCamera` relative transform from the Transform track, and/or (b) `SetViewTargetWithBlend` to a `ACineCameraActor` that is *not* possessed.**

`FirstPersonCamera` is a real, verified component: created in the constructor (`GNCharacter.cpp:25-30`), attached to the capsule at `(0,0,58)`, `bUsePawnControlRotation = true`. A Sequencer Transform track **cannot** address a component sub-object directly — it needs a binding whose object is a `USceneComponent`. That is achievable (a `Camera Component` binding), and the transform track editor's menu condition already permits it: `ObjectClass->IsChildOf(USceneComponent::StaticClass())` (verified, §1.2). **So the executable version of (a) is: bind the pawn's `FirstPersonCamera` component and key it.** The pawn stays possessed; only the camera moves.

⚠ **This whole mechanism is `[PROPOSED]` and unverified.** It is the highest-risk single item in this document. Verification: bind `FirstPersonCamera`, key a translation, press play in PIE, confirm the view moves and `LogTemp` prints `[GNVoice] Playing 'ignat_01' (RU), 3.72s` (the log line exists, `.cpp:317`).

### 2.2 Level-load boundary

| Sequence | Boundary | Verified consequence |
|---|---|---|
| `CS_INTRO` | `L_ParkNight` — level exists (`GrandpaNight/Maps/L_ParkNight.umap`, 103 678 B). A `LevelSequenceActor` in the level, fired on begin-play. **No level load inside the sequence.** | `UTickableWorldSubsystem` survives; voice path intact. `CUTSCENE_SPECS.md:140`'s choice adopted. |
| `CS_MIDPOINT` | `L_TowerNight` — **does not exist.** Nothing to place an actor in. | Blocked. See §5.1. |
| `CS_FINALE` | `L_HomeDawn` — **does not exist**, and is blocked on `L_TowerNight`. | Blocked. See §6.1. |

⚠ **A level load inside any cutscene is architecturally fatal today**, because `UGNVoiceSubsystem` is a world subsystem (`GNVoiceSubsystem.h:73`) and is destroyed with the world mid-line. `CUTSCENE_SPECS.md:342` already reached this conclusion independently for the carousel cutaway (*"a cutaway to another level means a level load inside a cutscene, which the project has no machinery for"*) — **confirmed, and the reason is stronger than taste.** The far-background-instance recommendation is adopted.

### 2.3 Camera-cut timing and transform easing — what a Sequencer build actually needs

The narrative specs give durations and moves. Sequencer additionally needs:

| Requirement | Rule | Source / status |
|---|---|---|
| **Frame rate** | Set the sequence's tick resolution explicitly, then author cuts **on whole frames**. The event-key offset of a TTS line is a fraction of a second (e.g. 0.35 s = 8.4 frames @ 24 fps) and **will not land on a frame**. Either author at a rate that divides your offsets or accept quantisation. | `FFrameRate FrameRate = GetTypedOuter<UMovieScene>()->GetTickResolution();` — real code, `MovieSceneSubtitlesTrack.cpp:26`. Recommended tick: **30 fps** (all existing anims are 30 fps, `AGENTS.md` §3.2) → 0.35 s = 10.5 frames, still fractional. **Recommendation: put the first line at the exact shot start (`offset = 0`) and let gaps be ≥ 0.5 s** so every offset is a whole number of frames at 30 fps. |
| **Cut points** | Camera-cut sections must be **contiguous** (shot *n*'s out == shot *n+1*'s in) or the gap plays as a black/last-camera-hold frame. Every table in §4–§6 is contiguous by construction; the sum checks confirm it. | author rule, verified-safe |
| **Easing** | Default key interpolation in a 3D Transform section is **linear**, which reads as robotic on a crane. Shot 1 of `CS_INTRO` (11 s crane) and shot 6 of `CS_FINALE` (14 s corridor move) both need eased handles. | `UMovieScene3DTransformSection` has `"Use Quaternion Interpolation"` (`MovieScene3DTransformSection.h:330`); handle editing is standard keyframe UI. **The exact default interpolation curve is `UNVERIFIED` — read the key's right-click interpolation menu once in the editor and record it here.** |
| **Hand-authored camera actor?** | **Yes, per shot.** `ACineCameraActor` gives focal length, aperture, and a film-back, none of which exist on `AGNCharacter::FirstPersonCamera` (verified: `GNCharacter.cpp:25-30` sets location, rotation flag and post-process only — **no FOV, no aperture**). Shot 6 of `CS_FINALE` is a 14 s corridor move that *must* have a lens. | verified absence of lens params; `ACineCameraActor` presence is stock-engine, **[PROPOSED]** to bind |
| **Shot names** | Write each shot's name into `UMovieSceneCinematicShotSection::SetShotDisplayName()` (`MovieSceneCinematicShotSection.h:45`) so the outliner is readable. | verified |
| **Post-process** | `CS_MIDPOINT` shot 6 is a face close-up and needs its own exposure/DOF. `MovieSceneCameraShakeTrack` / `UMovieSceneCameraShakeSourceShakeTrack` exist and are editor-verified (`CameraShakeTrackEditor_DisplayName` = `"Camera Shake"`, `CameraShakeSourceShakeTrackEditor_DisplayName` = `"Camera Shake Source"`) — **not specified here, flagged as available.** | verified classes |

---

## 3. The asset census this spec is built against

### 3.1 `Content/` — complete, 16 files

```
   4 963  GN_Character/GN_Cloth.uasset
   4 963  GN_Character/GN_Metal.uasset
   5 248  GN_Character/GN_Grandpa_PhysicsAsset.uasset
   6 794  GN_Character/GN_Grandpa_Skeleton.uasset
  20 113  GN_Character/GN_Face.uasset
  31 375  GN_Character/antag_eye_mask_4k.uasset
  46 518  GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset
  47 113  GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset
  49 734  GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset
  58 788  GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset
  77 735  GrandpaNight/Maps/L_FactoryNight.umap
  77 735  GN_Character/BP_Threat.uasset
 103 678  GrandpaNight/Maps/L_ParkNight.umap
  41 103  L_ParkNight.umap            ← the orphan duplicate in Content/ root (AGENTS.md §3.1)
  12 448 667  GN_Character/antag_face_4k.uasset
  77 400 936  GN_Character/GN_Grandpa.uasset
```

**Zero Level Sequences. Zero MetaSound sources. Zero UMG widgets. Zero Niagara systems. Zero CineCameraActors. Zero AnimBlueprints. Zero PhysicalMaterials. Zero SoundCues. Zero SoundWaves.**

### 3.2 `Audio\Voice\` — 44 WAVs, 22 lines × 2 languages, all present, all licence-blocked

22 `_ru.wav` + 22 `_en.wav` = 44, matching `subtitles.json` exactly. All CPML non-commercial at the output level (§0.1b). `SFX_SHOOT_LIST.md:0.1` adds a hard technical trap: `GNVoiceSubsystem.cpp`'s WAV parser **hard-rejects any file whose bit depth ≠ 16** and `:293` hardcodes `NumChannels = 1`, failing with a misleading `[GNVoice] WAV missing: <path>`. The existing files are 48 kHz / 16-bit / mono, so they pass today.

---
## 4. `CS_INTRO` — 7 shots, 60.0 s, `L_ParkNight`

### 4.1 Asset list and blocking status

| # | Asset / capability | Status | Blocks | Note |
|---|---|---|---|---|
| A1 | `L_ParkNight.umap` in `GrandpaNight/Maps/` | ✅ **EXISTS** (103 678 B) | — | 2 of 4 levels exist. |
| A2 | Level Sequence asset `CS_INTRO` | ❌ must be created | all 7 shots | `Content/` has 0. |
| A3 | `ACineCameraActor` spawnable per shot (7×) | ❌ not in `Content/` | shots 1,2,4,5,6,7 | Stock engine class, no project asset needed — **spawnable binding, not a placed actor.** ✅ *buildable now.* |
| A4 | Camera lens data (focal length / aperture) | ❌ | shots 1, 2, 4 | `GNCharacter::FirstPersonCamera` has **no** FOV or aperture (`GNCharacter.cpp:25-30`) — a `CineCameraActor` is mandatory for the wides. |
| A5 | **Ignat's body** | ❌ **HARD BLOCK — changes a shot** | **shot 3** | See below. |
| A6 | Phone prop + `FirstPersonCamera` insert framing | ❌ | shots 4, 5 | A hand-and-phone insert needs a prop mesh; none exists. |
| A7 | Carousel prop, rigged to rotate | ❌ | shot 2 | Named in GDD §5 as a point source (`карусель-скрип (точечный 3D)`), referenced by level spec, not present in `Content/`. |
| A8 | Bus stop / park path set dressing | ❌ | shot 1 | **And `L_ParkNight`'s real geography has never been surveyed** (`CUTSCENE_SPECS.md:142`, AGENTS.md §3.1: the world-origin sector is UE template leftovers). Shot 1's 11 s crane cannot be authored until someone opens the level and flies it. |
| A9 | Event Track available | ⚠ **GATED — must prove first** | **all 8 voice lines** | §1.2, §11.3. |
| A10 | Subtitle display path | ❌ **BLOCKING** | all 8 lines | `UGNSubtitleWidget` is a forward declaration only (`GNVoiceSubsystem.h:14`); `EnsureSubtitleWidget()` is an **empty stub with a comment** (`GNVoiceSubsystem.cpp:364-369`: *"Widget is created/owned by the HUD Blueprint — this function exists so Blueprint subclasses can bind"*); 0 widget assets. §7.5 specifies against the expected API. |
| A11 | Audio beds (rain, carousel creak, phone tone, fluorescent hum) | ❌ **LICENCE-BLOCKED** | shots 1–7 | §8. |
| A12 | Flashlight beam as a visual event | ⚠ partial | shot 7 | `USpotLightComponent` exists and is real (`GNCharacter.cpp:32-40`, 2800 u attenuation, 7°/13.5° cone) but `SetFlashlight` is driven by input, not Sequencer. §4.3. |

#### A5 — the one that changes a shot, stated as a block not a workaround

`CUTSCENE_SPECS.md:178` already found this and I confirm it: Ignat has **no skeletal mesh, no animation, no AnimBP** in `Content/`. The only skeletal assets are `GN_Grandpa*`. Shot 3 is specified as **over-the-shoulder, medium-close, "Ignat's back, his hood"** — and *his hood* requires a body.

**Shot 3 is therefore not buildable as specified.** The `CUTSCENE_SPECS.md` `[PROPOSED]` fallback (reframe to first-person) is adopted, and it is a small change because the GDD constraint it serves (`GDD.md:56` puts Ignat's face in the player's ear, never on screen) is satisfied *more* strictly by not showing him at all:

> **[PROPOSED] CS_INTRO shot 3 becomes a first-person framing.** Over-the-shoulder implies a body; there is no body; the narrative gain from showing his back is zero because the audience is his own eyes. Reframe to a slow crane down behind the camera's own eyeline, settling on the lit block ahead, with the *implication* of a second person in the room carried by a shadow edge at frame bottom. **This removes the project's only player-mesh dependency.** LO's call, but it is the cheapest correct answer and it unblocks the sequence.

**The same block, softer, applies to shots 4, 5, 6 and 7** — all four are hand/phone inserts and a "flashlight coming up" beat, all needing a body. They are **not impossible** (a first-person hand-and-phone prop is a much smaller asset than a full character) but they are **not free**, and shot 7's "the beam fires" needs the flashlight to be driven by something other than the F key.

### 4.2 Track layout for `CS_INTRO`

```
CS_INTRO (LevelSequence, 30 fps, 60.0 s = 1800 frames)
├─ Camera Cut Track   bCanBlend = FALSE          7 sections, contiguous, 0.0→60.0
├─ Event Track        8 keys → PlayVoiceLine     ⚠ gated (A9)
├─ Fade Track         1 section                  shot 7 flash-out, 59.0→60.0
├─ Audio Track (7.1)  4 sections                 rain bed, per-shot filter/volume  ❌ licence
├─ Audio Track (7.1)  2 sections                 carousel creak (3D, point), phone tone  ❌
├─ BINDING CAM_01..CAM_07  (7 × Spawnable ACineCameraActor)
│   └─ Transform  (7 sections, 1 per shot)
├─ BINDING FirstPersonCamera (Possessable → UMovieSceneActorReferenceChannel on GN_Character)
│   └─ Transform  (shots 3,4,5,6,7 — the reframed FP beats)   §2.1
└─ BINDING PROP_Carousel (Spawnable)  ❌ A7
    └─ Transform  (shot 2, continuous Y rotation)
```

⚠ **`PROP_Carousel` rotation is the correct mechanism and it is `[PROPOSED]`:** the carousel turns by itself for 8 s and stops later in `CS_FINALE`, so it must be a keyed rotation with a real stop, not a looping Niagara or a material scroll. A 3D Transform section with a `Rotation Z` ramp is the honest way, and it gives `CS_FINALE` shot 5 the decelerating stop for free — **the two sequences should share the same carousel asset and the same key shape.**

### 4.3 Shot table — `CS_INTRO` with Sequencer columns

Carried from `CUTSCENE_SPECS.md:148-154`. **New columns** are marked ➕. All TTS text is quoted from `Audio/Voice/subtitles.json`; durations are that file's own `dur_ru`/`dur_en`; headroom is against `max(dur_ru, dur_en)` per §7.4.

| Shot | Dur | In–Out | Frames @30 | Camera move | Framing | On screen | TTS (quoted) | `max` | Hdrm | Audio bed | Transition | ➕ Sequencer build notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | 11.0 | 0.0–11.0 | 0–330 | Slow crane down + forward, continuous, no cuts | Wide → medium. Park, bus stop, path to the block | Park in heavy rain. No character. No light except distant sodium | **none** | — | — | Rain (external) | — | `CAM_01` Transform, translation Z + rotation P eased. **Flight path unauthorable until `L_ParkNight` is surveyed (A8).** 330 frames of *one* transform section is a lot of hand-keying → see §10 automation estimate. `bCanBlend` FALSE, single section. |
| **2** | 8.0 | 11.0–19.0 | 330–570 | Slow dolly-in | Close on carousel hub, slight rise | Carousel **turning, unoccupied** | `ignat_06` — «Карусель крутится... сама по себе.» / *"The carousel is turning... all by itself."* | **4.058** | 3.94 | Rain + carousel creak, 3D point | Cut | `PROP_Carousel` rotation section 330→570, constant Z rate. `CAM_02` dolly. **Event key at 330 + 0 (shot start).** Bed ❌ (A11). |
| **3** | 8.0 | 19.0–27.0 | 570–810 | Crane down, settles | **REFRAMED: first-person (A5)** | The lit block ahead; implied second figure at frame bottom | `ignat_01` — «Дедушка?.. Это ты?» / *"Grandpa?.. Is that you?"* | **3.723** | 4.28 | Rain | Cut | ➕ `FirstPersonCamera` Transform, **not** a `CineCameraActor` — there is no body to look over. This is the §2.1 binding. **Verify the voice survives it (A9/§2.1).** |
| **4** | 10.0 | 27.0–37.0 | 810–1110 | Locked-off, slight handheld float | Insert: hand + old phone. **Phone screen = only key light** | Handset, thumb, rain outside frame | `grandma_01` → `grandma_02`<br>«Игнаточка, солнышко. Я на смене, вернусь утром.»<br>«Не сиди у окна, пожалуйста.» | 4.323 + 2.722 = **7.045** | 2.96 | Rain muffled + phone-line tone | Cut | Two event keys: 810 and 810+135 (**4.5 s gap** = 135 frames @30 — the smallest whole-frame gap that fits both languages). Needs prop (A6). Phone screen light = a small `PointLightComponent` keyframed on, or a material emissive on the phone's screen. |
| **5** | 7.0 | 37.0–44.0 | 1110–1320 | Same locked-off | Same insert. Thumb still on the phone | Same. She finishes; line goes dead | `grandma_03` → `grandma_04`<br>«Фонарик деда в шкафу. Если что.»<br>«Целю. Спи, родной.» | 4.127 + 2.625 = **6.752** | **0.248** ⚠ | Phone tone dies, rain returns to full | Cut | 🔴 **THE TIGHTEST SHOT IN THE GAME.** 0.248 s of slack. Event keys at 1110 and 1110+127 (4.233 s = **127 frames** @30, the only whole-frame gap ≥ 4.23 s that leaves 0.25 s). **Recommendation, and it is a `[PROPOSED]` change to shot *durations*, which the orchestrator must approve: steal 1.0 s from shot 1 (11 s of empty park, no VO) and make shot 5 = 8.0 s.** That takes headroom to 1.248 s. `CUTSCENE_SPECS.md:152` floated the same 0.5 s steal; I am asking for 1.0 s because 0.248 s is one dropped frame from a visibly truncated line. **Without this, `grandma_04` «Целю. Спи, родной.» is cut off in Russian and English both.** |
| **6** | 7.0 | 44.0–51.0 | 1320–1530 | Slow push-in, ends 2-shot of phone + lowering hand | Medium | Phone going dark. The room light he has been standing in | `ignat_03` — «До шести утра... всего шесть часов.» / *"Six more hours... just six hours till dawn."* | **3.518** | 3.48 | Rain | Cut | Event key at 1320. ➕ The phone-screen light needs a **keyed fade to 0** here, on the phone's light component, synced to the line's natural end. `grandma_04` ends at 44.0; the light should die on the *audio*, not the frame. |
| **7** | 9.0 | 51.0–60.0 | 1530–1800 | Tilt up to ceiling as the beam fires, then **hard cut to black on the first full frame of the beam** | Starts medium on chest, ends looking up past camera | The flashlight coming up. The beam. **The beam is the transition** | `ignat_04` — «Фонарик... только не светить в упор.» / *"The flashlight... just never point it at his face."* | **3.026** | 5.97 | Rain + fluorescent-hum click | **Fade to black on the beam** | ➕ **This is the one shot where a real `Fade` track section does the transition** — 1530+? → 1800, and per `CUTSCENE_SPECS.md` the cut lands on the first full frame of the beam. **Also the shot where the flashlight must be driven by the sequence, not the F key (A12):** key `Flashlight->Intensity` on the pawn's `SpotLightComponent` from 0 to `FlashlightIntensity` (verified real property, `GNCharacter.cpp:227`) and let the `Fade` section ride the beam. ⚠ **`GDD.md:41` makes the flashlight the game's only defence, so the player must still be able to toggle it after the cutscene — keying the component does not consume input.** |
| | **60.0** | | 0–1800 | | | | | | | | **Sum 11+8+8+10+7+7+9 = 60.0 ✓ · 7 cuts · 8 lines (all 4 Grandma, 4 Ignat) · 14 distinct lines used across the three sequences** |

### 4.4 `CS_INTRO` — what happens at the sequence boundary

- **Start:** `LevelSequenceActor` placed in `L_ParkNight`, autoplay on begin-play. At 0.0 the game mode must **not** have granted the player control yet — otherwise the player can walk out of a crane shot. **No code path exists for this;** `[PROPOSED]`: the `LevelSequenceActor`'s `OnFinished` callback calls a `BlueprintCallable` on the game mode to enable input. `AGNCharacter::TriggerDeath` shows the disable pattern (`GNCharacter.cpp:364-368` → `DisableInput(PC)`), and there is no matching enable.
- **End (60.0 s):** the `Fade` section reaches 1.0 on the same frame the sequence finishes. Hand control here, per `CUTSCENE_SPECS.md:154`.
- **Mid-sequence:** no level load, so `UGNVoiceSubsystem` is never torn down. ✅ This is why `CS_INTRO` is the right first sequence to build.

---

## 5. `CS_MIDPOINT` — 7 shots, 45.0 s, `L_TowerNight`

### 5.1 Asset list and blocking status

| # | Asset / capability | Status | Blocks | Note |
|---|---|---|---|---|
| B1 | **`L_TowerNight.umap`** | ❌ **HARD BLOCK — all 7 shots** | all | Does not exist. `CUTSCENE_SPECS.md:271`. **Every shot below is blocked on a level that is not built.** |
| B2 | Level Sequence asset `CS_MIDPOINT` | ❌ | all | — |
| B3 | Drying-shop window as an emissive hero prop | ❌ | shot 1 | — |
| B4 | Work-order papers (1979–1991) as legible art | ❌ | shot 3 | The game's entire backstory (`GDD.md:31`). |
| B5 | `GN_Grandpa` spawnable binding | ✅ **EXISTS** (77 400 936 B) | — | The only pre-existing character asset in the project. |
| B6 | **`GN_TurnToCamera` AnimSequence** | ❌ | **shot 5 — the shot the game is built for** | The 4 existing anims are Idle / Walk / Charge / Grab. **None is a turn-to-camera.** GDD §11 capitalises it: «Дед **МЕДЛЕННО** поворачивает голову **В КАМЕРУ**». |
| B7 | **AnimBP for `GN_Grandpa` with a Sequence Player** | ❌ | shots 2, 4, 5 | **New in this document.** A Sequencer `Animation` section plays a named sequence through an AnimBP's Sequence Player — it is not an `AnimSequence` drop. Verified: `UMovieSceneSkeletalAnimationSection` + `FCommonAnimationSection::GetSectionTitle()` returns the *animation asset* name. **No AnimBP exists in `Content/`.** |
| B8 | Face close-up lighting rig | ⚠ | shot 6 | `antag_face_4k.uasset` (12 448 667 B) + `GN_Face.uasset` (20 113 B) exist. The *lighting* is unspecified. |
| B9 | Roof-rain bed + floor footstep | ❌ **LICENCE-BLOCKED** | shots 1,2,3,6 | §8 |
| B10 | Subtitles | ❌ **BLOCKING** | 4 lines | §7.5 |
| B11 | `FirstPersonCamera` component binding (§2.1) | ❌ unverified mechanism | shots 1,6 | The push-in on shot 1 and the 5 % push on shot 6 can be on `CAM_01` instead — **lower risk, prefer a `CineCameraActor` where a body is not needed.** |

⚠ **The face is safe — re-confirmed, not re-litigated.** `CUTSCENE_SPECS.md:298-314` established that GDD §11 specifies no mouth beat, that `antag_face_4k` is the closed-mouth texture, and that the mask has `head`/`jaw` vertex groups so a jaw *can* open. I did not find anything that contradicts this. **Shot 6 needs no open mouth and no jaw animation.** I am restating it because it is the kind of thing a build agent will otherwise invent a workaround for.

⚠ **The level ambiguity and the dawn contradiction are unchanged and still need LO.** `CUTSCENE_SPECS.md:259-267`: GDD §11 says «рассветный проблеск **в цехе**», but the sun does not rise 45 s into a night that peaks at 6:00 — so "рассветный" must be read as a *colour word for a warm rectangle of light*, i.e. the tower window, or the whole night clock is wrong. **I am not resolving an ambiguity in `GDD.md` from a Sequencer spec.** The `[PROPOSED]` reading (`L_TowerNight` Z7, the drying-shop window) is adopted for planning only.

### 5.2 Track layout for `CS_MIDPOINT`

```
CS_MIDPOINT (30 fps, 45.0 s = 1350 frames)
├─ Shots Track  ..................... 7 sections, ShotDisplayName per §4.3 pattern
├─ Camera Cut Track  bCanBlend = **TRUE**  7 sections
│                                    ⚠ shots 3→4 and 4→5 are specified as continuous
│                                      ("pan continues", "no cut — the turn is continuous")
│                                      → those three sections OVERLAP and the track blends
├─ Event Track   4 keys → PlayVoiceLine       ⚠ gated
├─ Audio Track   4 sections                    ❌ licence
├─ BINDING GN_Grandpa (Spawnable)      ✅ exists
│   ├─ Transform                     shots 2 (motionless), 4, 5 (the turn)
│   └─ Animation                     shot 5 → GN_TurnToCamera   ❌ B6 + ❌ B7
└─ BINDING CAM_01..CAM_07 (Spawnable ACineCameraActor)
    └─ Transform
```

**`bCanBlend = TRUE` is load-bearing here and was missed by the narrative spec.** Shot 4's note says *"Pan continues and he enters frame at the edge"* and shot 5's says *"No cut — the turn is continuous."* In Sequencer, "no cut" is expressed by **overlapping camera-cut sections with the track's `Can Blend` enabled** — verified menu item, §1.2. Without it, a cut happens and the single best moment in the game is chopped.

⚠ **[PROPOSED] and worth flagging to LO:** with blend on, shots 3→4→5 run as one 15 s move. Shot 5 is *"locked off. The camera does not move. **He does.**"* (`CUTSCENE_SPECS.md:279`). A locked-off shot **cannot** be produced by blending a moving shot into it — blending interpolates. **Resolution: make the 3→4 camera move decelerate to a full stop by the start of shot 5, and give shot 5 a camera section whose transform is constant.** The blend then has nothing to interpolate and reads as a hold. Author the ease-out on shot 4's last 10 frames.

### 5.3 Shot table — `CS_MIDPOINT` with Sequencer columns

| Shot | Dur | In–Out | Frames @30 | Camera move | Framing | On screen | TTS (quoted) | `max` | Hdrm | Audio bed | Transition | ➕ Sequencer build notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | 5.0 | 0.0–5.0 | 0–150 | Slow push toward window, very slight | Wide; window fills ⅓ frame | **The window.** A warm rectangle. Rain on glass | **none** | — | — | Rain on iron roof (the tower's hum) | Cut | `CAM_01` Transform, translation only, 150 frames ≈ 5 s of slow push = **gentle**. The window is an emissive material; **key its emissive from 0 → 1 across this shot** (`UMovieSceneMaterialParameterTrack` / `UMovieScenePrimitiveMaterialTrack` both exist, editor-verified as `"Material Parameter Collection"` and `"Primitive Material"`). B3 blocks the prop. |
| **2** | 7.0 | 5.0–12.0 | 150–360 | Slow lateral dolly L→R | Medium. **Backlit — silhouette only** | **Grandpa, motionless, at a machine.** No face, no detail | **none** | — | — | Roof rain + distant floor footstep (grating) | Cut | 🔴 **§6 art rule is load-bearing: `GDD.md:128` — «Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот.»** The *only* thing keeping him a silhouette is that his front is unlit. **Do not key any light onto his face.** `GN_Grandpa` exists, so a motionless idle is available — but see B7: an `Animation` section needs an AnimBP. **[PROPOSED] for a motionless figure: no `Animation` section at all.** Leave the spawnable at its rest pose. This dodges B7 for shot 2. |
| **3** | 8.0 | 12.0–20.0 | 360–600 | Slow tilt down, then horizontal pan along the wall | Close, raking light across paper | **The wall of work orders, 1979–1991** | `ignat_10` — «Запах кожи. Он работал здесь. Полвека.» / *"Leather. He worked here. Half a century."* | **5.749** | 2.25 | Roof rain, ducked under the pan | Cut (→ blends into 4) | Event key at 360. B4 blocks the art. **The "raking light across paper" is a second light key** — rotate a `SpotLightComponent` on a pan path, or key its rotation. Raking light on flat paper is the entire shot; an unlit pan of a flat wall is a slideshow. |
| **4** | 6.0 | 20.0–26.0 | 600–780 | Pan continues; he enters frame at the edge, unlit | Medium two-shot, ⅔ in shadow | **He has not moved. He is simply in the frame now.** | `grandpa_07` — «В цеху темно. Как тогда.» / *"It's dark in the workshop. Like back then."* | **4.732** | 1.27 | Footsteps stop. **Silence for 1 s after the line** | Cut (→ blends into 5) | Event key at 600. **Decelerate the camera to a full stop over frames 770–780** so the blend into shot 5 has nothing to interpolate (§5.2). The "1 s of silence after the line" = 30 frames of nothing; in a Sequencer build that is *the absence of an event key*, which is the correct way to express it. |
| **5** | 7.0 | 26.0–33.0 | 780–990 | **Locked off. The camera does not move. He does.** | Medium → he fills frame as he turns | **He turns his head TO CAMERA. Slowly. The face arrives last.** | `grandpa_08` — «Шесть утра? Не дождёшься.» / *"Six a.m.? You won't live to see it."* | **3.754** | 3.25 | One dry footstep on concrete, then nothing | **No cut — continuous** | 🔴 **The shot the whole game is built for.** Needs B6 (`GN_TurnToCamera`) **and** B7 (an AnimBP). The head turn is a `Transform` key on the **`head` bone** — verified the bone exists: the 24-bone skeleton has `head` and `jaw` (AGENTS.md §3.2), and the mask carries `head`/`jaw` vertex groups with an Armature modifier. **[PROPOSED] if B6 proves expensive: key the `head` bone rotation directly on the `GN_Grandpa` skeletal mesh's Transform track over 210 frames with an ease-in-out.** A bone-level transform is not a substitute for a proper AnimSequence and will look wrong on the mask, but it is *something*, and it is zero new assets. **Do not fake it with a camera move.** GDD §11's capitalisation is the instruction. |
| **6** | 10.0 | 33.0–43.0 | 990–1290 | Very slow 5 % push, or fully locked | **Close on the antag face. `antag_face_4k` on `GN_FaceMask`.** Rain on the glass behind him | The face, held. **Closed mouth.** White eyes, no pupils | `ignat_08` — «Он остановился. Он слушает.» / *"He stopped. He's listening."* | **4.699** | 5.30 | Rain fills the room, then ducks | — | Event key at 990. **The remaining 5.3 s of EN silence is the shot** (`CUTSCENE_SPECS.md:280`) — do not fill it, do not add a sting. B8 is the unverified part: the close-up needs its own key/fill and the emissive-eye chain is described but never lighting-verified. ➕ A `MovieSceneCameraShakeSourceShakeTrack` is available if the "listening" stillness wants a sub-pixel hand float — **verified to exist, not specified, flagged.** |
| **7** | 2.0 | 43.0–45.0 | 1290–1350 | — | **Black** | Nothing. 2.0 s of black | **none** | — | — | **Audio tail only, out-decaying over 2 s** | **Hard cut to black** | 🔴 **Do NOT use the `Fade` track here.** The spec says *hard cut* and, more importantly, *"The audio must outlive the image — the image is the thing that stops, not the sound."* A `Camera Cut` to a null/black camera at 1290 **plus an audio section whose 2 s fade-out is independent** is the correct build. The `Fade` track is for `CS_INTRO` shot 7 and `CS_FINALE` shot 8 only. **Using `Fade` here would fade the audio with the image and destroy the beat.** |
| | **45.0** | | 0–1350 | | | | | | | | | **Sum 5+7+8+6+7+10+2 = 45.0 ✓ · 7 shots · 4 lines** |

---

## 6. `CS_FINALE` — 8 shots, 90.0 s, `L_HomeDawn`

### 6.1 Asset list and blocking status

| # | Asset / capability | Status | Blocks | Note |
|---|---|---|---|---|
| C1 | **`L_HomeDawn.umap`** | ❌ **HARD BLOCK — all 8 shots** | all | Does not exist, **and is itself blocked on all of `L_TowerNight`** (`CUTSCENE_SPECS.md:324`: the Home's domestic materials are instances of the Tower's Substrate masters). **This is the last thing that gets built, not the first.** |
| C2 | Level Sequence asset `CS_FINALE` | ❌ | all | — |
| C3 | **LO ruling on the headwear beat** | ❌ **BLOCKS shot 3 only (8 s of 90)** | shot 3 | GDD §11 «снимает кепку» vs. GDD §8: the endoskeleton's cloak is «единственная "одежда"». There is no cap. Full analysis in `CAP_HOOD_RULING.md`; recommendation is Option A (the hood falls back) as a `head`-bone keyframe, zero new assets. **`CUTSCENE_SPECS.md:332`'s instruction adopted: build shots 1, 2 and 4–8; leave a marked hole at 3.** |
| C4 | `SEQ_Dawn_Home` — the 6-key dawn track | ❌ | shots 2, 7 | Depends on `OnGameHourPassed`, **never observed firing in PIE** (`CUTSCENE_SPECS.md:355`). |
| C5 | Carousel instanced into `L_HomeDawn` far background | ❌ | shot 5 | **Recommendation: instance it, do not cut away to `L_ParkNight`.** Reason is now verified-strong, not stylistic: `UGNVoiceSubsystem` is a `UTickableWorldSubsystem` (`GNVoiceSubsystem.h:73`) and is destroyed by a world change, so a level load inside a cutscene kills the voice and the subtitle mid-line. §2.2. |
| C6 | H0 courtyard, H1 vestibule, H2 corridor, H6 window dressed | ❌ | shots 1,2,4,6,7,8 | The whole level. |
| C7 | Door as `NavArea_Null` while closed | ❌ | shot 1 | — |
| C8 | Dawn `DirectionalLight` | ⚠ | shot 7 | 🔴 **Now a two-setting mixed path, verified.** `FOR_RESEARCHER.md` F4: `r.MegaLights.DirectionalLights=1` **additionally requires `r.Forward.LightBuffer.Mode > 0`**, or the engine shows `MegaLights requires r.Forward.LightBuffer.Mode > 0 when using r.MegaLights.DirectionalLights=1.` (`MegaLights.cpp:2658`) — **an on-screen error message, not a crash.** And REFUTED-3 settles the companion question: the MegaLights ToolTip saying directional lights are unsupported is **correct about the default** (`DirectionalLights` is registered with default `0`), not stale — the cvar *is* the documented opt-in. **So the dawn sun is a deliberate two-setting opt-in, and both are `Config/` edits this lane does not make.** `FOR_RESEARCHER.md` F4 also notes *"a dawn key light is the single most likely light in the project to want to be a MegaLights path."* Budget it as a risk, not a default. |
| C9 | 5 per-surface footsteps for the flat | ❌ | shot 6 | SFX spec §2. |
| C10 | 8 `ReverbVolume`s | ❌ | shots 1–8 | SFX spec §6. |
| C11 | Subtitles | ❌ **BLOCKING** | 4 lines | §7.5 |
| C12 | **A separate sequence (or sub-sequence) for the dawn** | ❌ | shots 2, 7 | 🔴 **Hard requirement, quoted from `CUTSCENE_SPECS.md:322`:** *"Keep the dawn track and `CS_FINALE` on separate Sequencer tracks so a death during the finale does not freeze the sky … If the player dies mid-finale, the sky must keep moving and the clock must keep running."* **A `UMovieSceneSubSequenceTrack` (editor: `"Subsequence"`, `LOCTEXT("SubsequenceTrackEditor_DisplayName", "Subsequence")`, verified) is the mechanism** — `SEQ_Dawn_Home` as a child sequence with its own player. `TSubSectionMixin::GetSectionTitle()` shows the inner sequence's name, so it will be readable in the outliner. |
| C13 | The vestibule lamp going dark at ~68 s | ❌ | shot 7 | `CUTSCENE_SPECS.md:344` asks to sequence it at ~68 s, not 78 s. A keyframed intensity on the lamp component. |

### 6.2 Track layout for `CS_FINALE`

```
CS_FINALE (30 fps, 90.0 s = 2700 frames)
├─ Subsequence Track ............... 1 section → SEQ_Dawn_Home (child sequence)   ❌ C12
│                                    ↑ THE DAWN LIVES HERE, NOT ON A ROOT TRACK
├─ Camera Cut Track  bCanBlend = **TRUE**   8 sections
│                                    shots 3→4 and 5→6 are cuts; shot 6 is one move
├─ Event Track   4 keys → PlayVoiceLine       ⚠ gated
├─ Fade Track    1 section  88.0→90.0 s  (2640→2700 frames)
├─ Audio Track   5 sections                    ❌ licence — ALL of them
├─ BINDING GN_Grandpa (Spawnable)      ✅ exists
│   ├─ Transform                     shot 2 (at the door), shot 3 (the headwear beat) ❌ C3,
│   │                                shot 4 (walks away east through H0)
│   └─ Animation                     ❌ needs B7-class AnimBP
├─ BINDING PROP_Carousel (Spawnable)  ❌ C5
│   └─ Transform   shot 5: decelerating Z ramp → **exactly zero at the section end**
├─ BINDING LAMP_Vestibule (Possessable)  ❌ C13
│   └─ Transform  / Material track  intensity 1 → 0 across frames ~2040→2100 (68.0→70.0 s)
└─ BINDING CAM_01..CAM_08 (Spawnable ACineCameraActor)
    └─ Transform
```

🔴 **The carousel stop is a design constraint, not a flourish.** Shot 5: *"It is slowing. It stops."* — and the same carousel turned *by itself* in `CS_INTRO` shot 2, where it was horror. **Two different rotations of the same asset: constant rate in `CS_INTRO`, an ease-out to a dead stop in `CS_FINALE`.** Sharing the key shape between sequences is what makes the callback legible. If `CS_INTRO` shot 2's rotation is a constant-rate section and `CS_FINALE` shot 5's is an eased ramp, the read is exact.

### 6.3 Shot table — `CS_FINALE` with Sequencer columns

| Shot | Dur | In–Out | Frames @30 | Camera move | Framing | On screen | TTS (quoted) | `max` | Hdrm | Audio bed | Transition | ➕ Sequencer build notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **1** | 12.0 | 0.0–12.0 | 0–360 | **No camera move. Locked off on the vestibule from inside, looking at the closed door.** | Medium; door fills centre | **The door. The peephole. One dead sodium lamp.** Rain audible, **visually not changing** | **none** | — | — | Rain, **filtered down over ~40 s from loud** | Cut | 360 frames of a **constant** transform. This is the cheapest shot in the game to build and the hardest to shoot well, because the entire shot is a lighting problem. 🔴 **And it is the sequence's biggest audio hole:** 12 s, no VO, no visual event. The bed is licence-blocked (§8), and `RainOnBlinds_16min.flac` — the file this shot was designed around — is REPLACE status, 279 MB, and oversampled to 96 kHz against a 48 kHz project (`SFX_SHOOT_LIST.md:140`). **`[PROPOSED]`: build this shot silent and light-only. Rain returns in shot 4 anyway, and a 12 s silent hold on a dead door with a sodium lamp is a stronger opening than a rain bed that is about to be taken away.** LO's call; I am not adding a VO line, because GDD `GDD.md:64` says Grandma speaks «только по телефону» and she is not on the phone (`CUTSCENE_SPECS.md:338`). |
| **2** | 10.0 | 12.0–22.0 | 360–660 | Slow push toward the door, stopping just short | Medium, tightening | 6:00. The clock hits. Dawn key moves 4→5. Through the peephole: two white eyes. Then he is at the door | `grandpa_04` — «Я всегда проверяю карусели. Всегда.» / *"I always check the carousel. Always."* | **5.930** | 4.07 | Rain down to a whisper. Room tone | Cut | Event key at 360. **The widest margin in the sequence, deliberately** — this is the thesis line (`GDD.md:31`: the street repeats the habit). ➕ **"The clock hits, the dawn key moves 4→5" is a sub-sequence call, not a root-track key** — it is `SEQ_Dawn_Home`'s job (C12). ⚠ The two white eyes through the peephole is the **second** time the face is implied; GDD §6's order (sound → silhouette → face) is respected because we see *eyes only*. |
| **3** | 8.0 | 22.0–30.0 | 660–900 | **Locked off. Nothing in frame moves but him.** | Close. Head and shoulders, hooded, lit from the side | ⚠ **THE HEADWEAR BEAT. The cap that does not exist.** | **none — SILENCE** | — | — | **Nothing.** Room tone only | Cut | 🔴 **LEAVE A MARKED HOLE.** 8 s, no VO, no music — and `CUTSCENE_SPECS.md:340` is emphatic: *"Do not put a line here. Do not put music here. The absence is the payoff."* The 8 s is a camera section with a constant transform and a `GN_Grandpa` binding that does nothing. **It costs nothing to leave empty and it is the correct build until LO rules on `CAP_HOOD_RULING.md`.** If Option A is ruled: a `head`-bone rotation key plus a lighting cue. |
| **4** | 10.0 | 30.0–40.0 | 900–1200 | Slow lateral track, following him | Medium-wide; he crosses **H0 courtyard** past the well | He walks east, through the courtyard the player entered 8 minutes earlier, **on camera** | `grandpa_05` — «Дождь... мой дождь.» / *"The rain... my rain."* | **2.178** | 7.82 | Rain **returns** for one line, then thins | Cut | Event key at 900. 7.82 s of headroom after a 2.178 s line — **7.6 s of silence after he says it.** That silence is the beat (`CUTSCENE_SPECS.md:341`: *"He leaves without a word to Ignat"*). Needs an `Animation` section (❌ AnimBP, C7-class) **or** a root-motion-style Transform key on `GN_Grandpa` — **[PROPOSED] the Transform key is sufficient here**: he crosses frame and exits, and the walk cycle is 6 s of mostly out-of-frame. Verify at 30 fps whether the mask's metal frame visibly slides; if it does, the AnimBP is unavoidable. |
| **5** | 8.0 | 40.0–48.0 | 1200–1440 | Cut to the carousel, or a long lens across the courtyard's far edge | Medium on the carousel | The carousel, far background. **Slowing. Stops.** | `ignat_06` — «Карусель крутится... сама по себе.» / *"The carousel is turning... all by itself."* | **4.058** | 3.94 | Carousel creak, decelerating, **then not** | Cut | **The callback line — same words, inverted meaning.** Event key at 1200. 🔴 **The deceleration must reach an exact stop at frame 1440**, and the audio must stop with it. ➕ The creak's pitch should follow the rotation: a MetaSound Source with a `RotationRate` input driving a `Wave Player` `Pitch Shift` (§2 of the SFX spec). **This is the one place in the project where a sound and an animation key must agree, and it is invisible if they don't.** |
| **6** | 14.0 | 48.0–62.0 | 1440–1860 | **One continuous move: H1 vestibule → H6 window.** Past the kitchen, up to the alcove | Starts OTS on the empty doorway, ends at the window looking out | Ignat leaves the door he defended for 8 min and goes to the window | `ignat_09` — «Бабушка, возьми трубку... возьми же трубку...» / *"Grandma, pick up... please pick up..."* | **2.596** | 11.40 | Room tone; his footsteps on lino | **No cut — one move** | 420 frames = **14 s in one camera section** — the longest single move in the project and the hardest to key by hand. Event key at 1440. **The "no cut" means no new camera-cut section, not a blend** — one section, one move. **11.4 s of post-call silence is the point; do not fill it** (`CUTSCENE_SPECS.md:343`). Footsteps on lino need C9 (SFX spec §2). ➕ **If the "OTS on the empty doorway" framing implies Ignat's body, it hits the same A5 block as `CS_INTRO` shot 3.** *He is not in any existing asset.* **[PROPOSED]: start the move on the empty doorway itself, not over his shoulder** — the shot's meaning is that the *door* is now behind him, and an empty doorway says that better than a shoulder would. |
| **7** | 16.0 | 62.0–78.0 | 1860–2340 | Slow settle to a static frame at the window | Wide from inside H6, courtyard below | **Full dawn. Sun +8°, window bloom. The vestibule lamp — the last light — goes off** | **none** | — | — | **Nothing but the dawn.** Rain at zero | — | The dawn lives in `SEQ_Dawn_Home` (C12) — **a sub-sequence, so a mid-finale death cannot freeze the sky.** ➕ **Sequence the lamp-out at ~68 s = frame 2040, not 2340** (`CUTSCENE_SPECS.md:344`), so there are 10 s of warm fully-lit frame before the cut. Key it as a light `Transform`/material intensity, ~60 frames of fade. `CUTSCENE_SPECS.md:344` calls this *"the best idea in the finale"* and I agree: it is the moment the player realises the night is over. Rain at zero = the rain bed's volume keys go to silence here, which is a **[PROPOSED] extension of the licence problem** — see §8.4. |
| **8** | 12.0 | 78.0–90.0 | 2340–2700 | Very slow drift out through the window, or a held static | Window frame → courtyard → nothing | **The credits roll over the courtyard. Nobody in frame** | **none** | — | — | Dawn room tone. **No music** | Fade to black at 88.0 s, black to 90.0 s | `Fade` section **2640→2700** (88.0→90.0 s). `[PROPOSED]` **no music** — and note this is now doubly forced: there is no licence-clear music in the project *at all* (§0.1b, §8), and `CUTSCENE_SPECS.md:345` argues the thesis demands silence. **The credits are a separate concern and out of this lane's scope.** |
| | **90.0** | | 0–2700 | | | | | | | | | **Sum 12+10+8+10+8+14+16+12 = 90.0 ✓ · 8 shots · 4 lines · 8 s deliberately empty at shot 3** |

---
## 7. 🔴 The subtitle architecture decision

This is the decision the brief called "the important architectural decision". It is resolved, with the evidence.

### 7.1 The three options, scored

| | **A. Event track → `PlayVoiceLine`, subsystem owns text** | **B. Sequencer Subtitles track** (`UMovieSceneSubtitlesTrack`) | **C. Both** |
|---|---|---|---|
| Bilingual at runtime | ✅ `SetLanguage` picks `TextRu`/`TextEn` from the manifest row | ❌ **one `USubtitleAssetUserData` per section = one baked language** | ⚠ B still wrong in one language |
| Survives a mid-line language switch | ✅ nothing to desync | ❌ **permanent desync** — the track keeps its own clock while `SetLanguage` restarts the line from the top (`GNVoiceSubsystem.cpp:163-170`) | ❌ |
| Matches the audio exactly | ✅ **by construction** — text, duration and audio come from the same manifest row | ❌ manual, 11/22 already off by ≥0.5 s | ⚠ |
| Fade behaviour | ✅ 0.25 s in / 0.5 s out, implemented (`GetSubtitleFade()`, `.cpp:349-362`) | ✅ track-native | ✅ |
| Needs a `.uproject` edit | ❌ no | ✅ **yes** — plugin is `EnabledByDefault: false` | ✅ |
| Works if the UI lane never lands | ⚠ partially — see §7.5 | ✅ track renders subtitles with **no widget at all** | ⚠ |
| Cost | one event key per line | one plugin enable + one subtitle asset per line per language + import | both |

### 7.2 Decision: **Option A**, with Option B as a documented fallback only

**Do not build a Subtitles track.** The disqualifier is not preference — it is that `UMovieSceneSubtitleSection` stores `TObjectPtr<const USubtitleAssetUserData> Subtitle` (`MovieSceneSubtitleSection.h:44-45`): **one baked, single-language, fixed-timing asset per section.** The game switches language at runtime from a settings menu. A baked track is wrong in one of the two languages *by construction*, and the error is invisible until someone plays the other language.

The second disqualifier is that turning the plugin on is a `.uproject` edit, and this lane does not own that file. **The orchestrator should not have a cutscene build silently enable a beta plugin.**

The third is that `UGNVoiceSubsystem` already does the job: it ticks (`TickVoice`), fades (`GetSubtitleFade`), localises (`GetActiveSubtitle` picks `ActiveLang`), and — critically — **reads the duration from the same manifest row as the audio** (`GetActiveSubtitle` and `GetSubtitleFade` both index `Lines[ActiveIndex]`, `.cpp:339-362`). There is no second clock to drift.

**The one rule:** *the Sequencer fires the intent at a frame; the subsystem owns everything after that.* The event key's timestamp is authored in **seconds** and converted by the track; the text, the fade and the duration are the engine's. **The only thing that must be authored to a number is the shot length** — and §7.4 says author it to the longest line.

### 7.3 The divergence, measured

Read directly from `Audio/Voice/subtitles.json` (22 entries), both languages present on disk (22 `_ru.wav` + 22 `_en.wav`). **Totals: 76.253 s RU, 62.203 s EN — a 14.05 s (22.6 %) difference across the whole library.**

| ID | RU s | EN s | Δ s | Δ % | `max` | used in |
|---|---|---|---|---|---|---|
| **`grandpa_04`** | **5.930** | **3.073** | **2.857** | 93 % | **5.930** | FINALE.2 |
| `ignat_08` | 4.699 | 2.071 | 2.628 | 127 % | 4.699 | MID.6 |
| `ignat_10` | 5.749 | 3.809 | 1.940 | 51 % | 5.749 | MID.3 |
| `grandpa_07` | 4.732 | 2.914 | 1.818 | 62 % | 4.732 | MID.4 |
| `ignat_06` | 4.058 | 2.701 | 1.357 | 50 % | 4.058 | INTRO.2, FINALE.5 |
| `grandpa_03` | 4.278 | 3.002 | 1.276 | 42 % | 4.278 | *(reserved, `CUTSCENE_SPECS.md` §7.4)* |
| `grandpa_08` | 3.754 | 2.831 | 0.923 | 33 % | 3.754 | MID.5 |
| `grandpa_02` | 1.825 | 1.162 | 0.663 | 57 % | 1.825 | *(reserved)* |
| `grandma_02` | 2.107 | 2.722 | **−0.615** | 29 % | **2.722** | INTRO.4 |
| `grandma_03` | 3.594 | 4.127 | **−0.533** | 15 % | **4.127** | INTRO.5 |
| `grandpa_01` | 1.560 | 1.050 | 0.510 | 49 % | 1.560 | *(sting only, gameplay)* |
| `ignat_03` | 3.518 | 3.105 | 0.413 | 12 % | 3.518 | INTRO.6 |
| `grandma_01` | 4.323 | 3.973 | 0.350 | 8 % | 4.323 | INTRO.4 |
| `grandpa_05` | 2.178 | 1.845 | 0.333 | 15 % | 2.178 | FINALE.4 |
| `ignat_01` | 3.723 | 3.456 | 0.267 | 7 % | 3.723 | INTRO.3 |
| `grandpa_06` | 3.332 | 3.595 | **−0.263** | 8 % | 3.595 | *(unused)* |
| `ignat_05` | 4.372 | 4.131 | 0.241 | 6 % | 4.372 | *(gameplay ambience)* |
| `ignat_09` | 2.402 | 2.596 | **−0.194** | 8 % | 2.596 | FINALE.6 |
| `ignat_04` | 3.026 | 2.906 | 0.120 | 4 % | 3.026 | INTRO.7 |
| `ignat_07` | 1.758 | 1.652 | 0.106 | 6 % | 1.758 | *(gameplay ambience)* |
| `grandma_04` | 2.540 | 2.625 | **−0.085** | 3 % | 2.625 | INTRO.5 |
| `ignat_02` | 2.795 | 2.857 | **−0.062** | 2 % | 2.857 | *(held in reserve)* |

**Measured: exactly 11 of 22 lines diverge by ≥ 0.5 s.** Confirms the brief's figure. Note the sign flips: **`grandma_02`, `grandma_03`, `grandma_04` and `ignat_09` are LONGER in English.** A shot timed to Russian under-runs in English. That is why `CS_INTRO` shot 5 is the tight one and not shot 2.

### 7.4 The rule, in exact form

> **For a shot containing an ordered list of lines `L = [l₁ … lₙ]`:**
>
> ```
> Len(shot)  ≥  Σ max(dur_ru(lᵢ), dur_en(lᵢ))  +  Σᵢ₌₁..ₙ₋₁ gap  +  headroom
>
> headroom   =  1.0 s minimum,  2.0 s preferred
> gap        =  the pause between lines inside one shot
> ```
>
> **The event key for `lᵢ` is placed at**
> ```
> t(lᵢ)  =  shot_start  +  Σ_{j<i} ( max(dur_ru(lⱼ), dur_en(lⱼ))  +  gap(lⱼ, lᵢ) )
> ```
>
> **Three corollaries that matter more than the formula:**
>
> 1. **The gap is what buys the language-independence.** The shot is long enough for the *Russian* line *plus* the gap *plus* the *English* line's worth of slack. It is not "sum both languages" — the two languages never play simultaneously. `max` per line, summed, is the correct conservative bound and is what the tables above use.
> 2. **A silent shot needs no rule** — length it to picture. Shots INTRO.1, MID.1, MID.2, MID.7, FINALE.1, FINALE.3, FINALE.7, FINALE.8 carry no line and are authored on camera timing alone.
> 3. **`gap` must be a whole number of frames at the sequence's tick rate**, or the event key quantises and drifts from the audio by up to one frame per line. At 30 fps, 0.5 s = 15 frames exactly. **Use `gap = 0.5 s` and author all event keys at `shot_start` and `shot_start + max(l₁) + 0.5 s`.** `CS_INTRO` shot 4 is the worked example: keys at 810 and 810 + 135 frames (4.5 s = 4.323 + 0.5 ≈ 4.82 → 135 frames gives 4.5 s of line+gap for a 4.323 s line, 0.18 s of true gap; tight but exact). Shot 5's second key is the one number that does not land cleanly, and it is why §4.3 asks for 1.0 s from shot 1.

**Applied to all 12 dialogue shots — result: 11 pass, 1 fails.**

| Sequence | Shot | Lines | `Σ max` | Len | Headroom | Verdict |
|---|---|---|---|---|---|---|
| INTRO | 2 | `ignat_06` | 4.058 | 8.0 | 3.942 | ✅ |
| INTRO | 3 | `ignat_01` | 3.723 | 8.0 | 4.277 | ✅ |
| INTRO | 4 | `grandma_01`+`grandma_02` | 7.045 | 10.0 | 2.955 | ✅ |
| **INTRO** | **5** | **`grandma_03`+`grandma_04`** | **6.752** | **7.0** | **0.248** | 🔴 **FAIL — ask for 8.0 s** |
| INTRO | 6 | `ignat_03` | 3.518 | 7.0 | 3.482 | ✅ |
| INTRO | 7 | `ignat_04` | 3.026 | 9.0 | 5.974 | ✅ |
| MID | 3 | `ignat_10` | 5.749 | 8.0 | 2.251 | ✅ |
| MID | 4 | `grandpa_07` | 4.732 | 6.0 | 1.268 | ✅ |
| MID | 5 | `grandpa_08` | 3.754 | 7.0 | 3.246 | ✅ |
| MID | 6 | `ignat_08` | 4.699 | 10.0 | 5.301 | ✅ |
| FINALE | 2 | `grandpa_04` | 5.930 | 10.0 | 4.070 | ✅ |
| FINALE | 4 | `grandpa_05` | 2.178 | 10.0 | 7.822 | ✅ |
| FINALE | 5 | `ignat_06` | 4.058 | 8.0 | 3.942 | ✅ |
| FINALE | 6 | `ignat_09` | 2.596 | 14.0 | 11.404 | ✅ |

### 7.5 ✅ `UGNSubtitleWidget` HAS LANDED — the contract was right, and the UI lane found the same trap I did

**This section was written as a contingency and the contingency is no longer needed.** `UI_SPEC.md` (73 424 B, 2026-09-26 01:05) §3 line 98 and §5.3 record `WBP_Subtitle` / `UGNSubtitleWidget` as **"✅ C++ DELIVERED"**, and §5.3 binds it to *exactly* the two members I specified:

> **Binds to:** `UGNVoiceSubsystem::GetActiveSubtitle()` (pull) and `GetSubtitleFade()` (0.25 s in / 0.5 s out).

**The contract in §7.5 below is confirmed by the implementation, not merely compatible with it.** The three members I listed are the three they use. Two independent confirmations worth recording:

1. **`GetActiveSubtitle()` is pulled in `NativeTick`, never a delegate** — the UI lane reached the same conclusion I did from the source, and for the same reason: `GetActiveSubtitle()` has no change delegate, and the only push (`OnLineFinished`) fires when the line is *already over*.
2. 🔴 **They independently found the exact failure mode I predicted in §2.1**, and it is worth quoting because it means the bug is *designed around* rather than merely avoided: *"`IsPlaying()` is literally `ActiveAudio != nullptr` (`GNVoiceSubsystem.h:107`), and the component is only created when the PC has a pawn (`.cpp:302-313`). **During a cutscene the line is playing and timed but `IsPlaying()` is false.** Keying off it would drop subtitles in exactly the frames `CUTSCENE_SPECS.md` §5.2 cares about."*

**So the widget is safe from the pawn-null trap. §2.1's risk is now confined to the audio path, not the text path** — the text will render regardless; what can go silent is the sound. That is a smaller blast radius and a better place to be.

**The contract, for the record (confirmed, and no C++ is required for any of it):**

| Member | Signature (verified in `GNVoiceSubsystem.h`) | Behaviour the widget must implement |
|---|---|---|
| `GetActiveSubtitle()` | `UFUNCTION(BlueprintPure) FText` — `.h:110-111` | Returns `FText::GetEmpty()` when nothing plays (`.cpp:341-344`). **The widget hides on empty text — that is the whole "no subtitle" state machine and it is already correct.** |
| `GetSubtitleFade()` | `UFUNCTION(BlueprintPure) float` — `.h:114-115` | 0→1 over 0.25 s in, 1→0 over the last 0.5 s (`.cpp:359-361`). Multiply opacity by it. **The fade is already implemented; do not re-implement it in UMG.** |
| `GetLanguage()` | `UFUNCTION(BlueprintPure) EGNAudioLanguage` — `.h:91-92` | `Russian`/`English`, `UMETA(DisplayName = "Русский")`/`"English"` (`.h:63-64`) — the settings labels already exist. |

**Degradation is now free, and this closes the blocking status:** a `LoadVoiceManifest()` failure leaves `ActiveIndex == INDEX_NONE`, so `GetActiveSubtitle()` returns empty and the widget stays hidden with **no extra branch** (UI §5.3, verified from `.cpp:173-233`).

⚠ **One open item the UI lane raised that is in my lane's blast radius:** `UI_SPEC.md:543` asks the C++ lane to **delete** the `EnsureSubtitleWidget()` stub (`GNVoiceSubsystem.cpp:364-369`) as dead code, since it is never called by `TickVoice`. **Agreed, and it retires the last trace of the "the HUD Blueprint owns the widget" contract** that §2.1 and this section both reasoned around. Deleting it makes the pull-only architecture unambiguous.

⚠ **And the residual risk is not the widget — it is widget *lifetime* during a cutscene.** `UI_SPEC.md` §3 line 98 lists `WBP_Subtitle` as part of `WBP_HUD`, the root. If `WBP_HUD` is created by the game mode on possession, and a cutscene changes possession, the widget is destroyed mid-line. **§2.1's recommendation not to possess a camera therefore protects the widget too, not just the audio** — which raises its value from "audio might go silent" to "text and audio both stay alive." **Tie `WBP_HUD`'s lifetime to the game mode, not the pawn** (UI lane's call, flagged here because a cutscene is the case that breaks it).

**The Option-B fallback is now moot.** The widget exists, the pull API works, and the Subtitles track remains excluded for the three reasons in §1.3. **No `.uproject` plugin enable is needed for subtitles.**

---

## 8. 🔴 The audio-bed gap, stated plainly

### 8.1 There is no audio bed that can legally ship. None. In any sequence.

This is not a soft statement. Per `AUDIO_SOURCES.md` (2026-09-26 00:02, the current ledger):

| Count | Meaning | Detail |
|---|---|---|
| 51 | audio source files inventoried | |
| **0** | **YES — licence-clear for a commercial release** | |
| **48** | **NO — must not ship** | 44 voice (CPML reaches outputs) + 4 album tracks |
| **3** | **REPLACE — provenance destroyed** | `RainOnBlinds_16min.flac`, `RainStorm_Night_Poland.flac`, `PuddleSplash_60s.flac` |
| 6 | files whose real format contradicts a documented claim | |

**Consequence: every "Audio bed" cell in every shot table in §4–§6 is unbuildable from existing assets. That is 4 beds in `CS_INTRO`, 3 in `CS_MIDPOINT`, 5 in `CS_FINALE` — 12 bed slots, 0 buildable.**

The 3 FLACs' provenance was not merely absent, it was **destroyed**: each `VORBIS_COMMENT` holds only `reference libFLAC 1.3.1 20141125` and zero user comments — the signature of a batch decode-and-rewrite (`SFX_SHOOT_LIST.md:130-135`). *"You cannot re-license these in place because there is nothing left to attribute."* One of them (`RainStorm_Night_Poland.flac`) is 44.1 kHz / 16-bit, contradicting `GDD.md:83`'s "all source tracks FLAC 48/24" on both counts.

### 8.2 `[PROPOSED]` bed per cutscene

**The project already has the answer and it is not mine to invent:** `E:\GNight\.tools\audio\SFX_SHOOT_LIST.md` (390 lines, 24 650 B, 2026-09-26 00:03) is a complete self-recording spec built around the **already-installed HyperX QuadCast S**, with a REAPER project (`Audio\REAPER\_record\gn_foley_7_1_4.rpp`, 6 121 B, 48 kHz / 24-bit / **master 12-ch 7.1.4**, input track still armed) and six named capture tracks already laid out. **My job is the Sequencer side — where each bed goes and how it is keyed — not the recording side, which is done and which I must not contradict.**

| Seq | Bed | What the shot needs it to do | `[PROPOSED]` source | Ready? |
|---|---|---|---|---|
| INTRO | **Rain, exterior, continuous** | The constant of the whole sequence. Present in shots 1,2,3,6,7; muffled in 4; returns to full in 5. | **Self-record, 20 min, ORTF stereo pair 25 cm, 3-inch off-axis, on a rainy night** — `SFX_SHOOT_LIST.md` §2.4, ranked *"the highest-value single recording in the project"*. Loop seamlessly. | ❌ needs the session |
| INTRO | **Carousel creak, 3D point source** | GDD §5 mandates «карусель-скрип (точечный 3D)». Must be a point source attached to `PROP_Carousel` so it moves with it. | **Self-record** the mechanism, or — cheaper and better — **procedural**: a MetaSound Source driven by `RotationRate`, §4 of the SFX spec. This also solves `CS_FINALE` shot 5's deceleration for free. | `[PROPOSED]` |
| INTRO | **Phone-line tone, then dead** | 4.323 + 2.107 s of tone, then it dies at 37.0 s and rain returns to full. | **Fully procedural** — a 425 Hz sine + a 0.5 Hz AM, gated by an event. **Zero recording, zero licence risk.** | ✅ buildable now |
| INTRO | **Fluorescent-hum click** | One transient as the flashlight fires, shot 7. | **Fully procedural** — a 1 ms noise burst through a resonant band-pass. Zero recording. | ✅ buildable now |
| MID | **Rain on iron roof** — the tower's signature, GDD `GDD.md:152` «вся башня гудит» | Bed under shots 1,2,3,6. Ducked under the shot-3 pan. | **Self-record on corrugated sheet**, same session. | ❌ |
| MID | **Distant floor-level footstep, grating** | Shot 2 only, distant, once. | Reuse the **rusted-metal catwalk** footstep take (`SFX_SHOOT_LIST.md` §1.2 S4) at low level through heavy attenuation. Zero extra mic time. | ❌ (depends on S4) |
| MID | **One dry footstep on concrete, then nothing** | Shot 5. The single footstep before the turn. | Reuse the **wet-concrete** take, **dried** — a high-pass at 200 Hz removes the water film. | ❌ (depends on S2) |
| FINALE | **Rain decaying 12 s → whisper → zero** | 🔴 **The sequence's whole opening.** Shot 1: *"the single most important audio asset in the level"* is the file that cannot ship. | **Self-record, 20 min** (`SFX_SHOOT_LIST.md` §2.4 — the `RainOnBlinds` replacement). **[PROPOSED] if the session is not ready: build shot 1 silent.** See §8.4. | ❌ |
| FINALE | **Rain returns for one line, then thins** | Shot 4, 10 s. Same bed, a different key. | Same recording, **re-keyed**. One asset serves shots 1, 2, 4, 7. | ❌ |
| FINALE | **Dawn room tone** | Shots 7, 8. No rain. | **Self-record at dawn**, or **fully procedural** (a low noise floor + a slow LFO). | `[PROPOSED]` |
| FINALE | **No music** | Shots 3 and 8. | **`[PROPOSED]` no music at all**, and it is now doubly forced: nothing licence-clear exists, and the thesis (`GDD.md:29`, *"на секунду это снова просто старик"*) is a habit ending, not a horror beat. | ✅ decision made |

### 8.3 Sequencer-side mechanics for the beds

- **One `Audio` track per layer, `7.1, Surround` wave-player variant**, so a bed can be a true multichannel asset rather than a stereo pair. `FCommonAnimationSection`… no: the verified name is **`Wave Player (7.1, Surround)`** (`MetasoundWavePlayerNode.cpp:733`). ⚠ **There is no `Wave Player (7.1.4)` variant** — the engine's node set stops at 7.1 (`MetasoundEngineNodesNames.h:17` declares `SevenDotOneVariant` and nothing wider). **A 12-channel bed therefore cannot be played by a Wave Player node.** SFX spec §6 specifies the `Audio Bus` route for it. **This is a real, verified limitation and it changes how the 7.1.4 goal is built.**
- **Filter/volume ducking per shot is the `Audio` section's own properties**, keyed on the section — a low-pass sweep on the shot-4 "rain muffled" and a high-pass + level drop on shot 5's "rain returns to full". No extra tracks needed.
- **The one hard cross-system constraint:** `CS_FINALE` shot 5's carousel creak must decelerate in lockstep with the rotation keys (§6.3). **A `MovieSceneAudioSection` cannot read an animation curve.** The mechanism is a `MovieSceneParameterSection` (`UMovieSceneParameterTrack`, verified) driving a user parameter, with the MetaSound Source's `RotationRate` input bound to it — **and the same parameter must drive the transform key.** A hand-set parameter curve that does not match the transform curve produces a visible desync. SFX spec §2 specifies the Source; this is the binding contract.

### 8.4 `[PROPOSED]` — build the beds last, and build `CS_FINALE` shot 1 silent

Sequencing consequence worth stating: **the licence problem blocks the last thing you need, not the first.** All 12 bed slots are unbuildable *today*, but the beds are all **continuous loops keyed by volume**, and **none of them carries a line**. So:

- Every dialogue shot can be authored, previewed and verified on picture with **no audio bed at all**.
- The beds are additive: they attach to existing audio-track sections without moving a single event key.
- **Therefore: build and verify all three sequences with empty `Audio` sections first; add beds when the recording session exists.** This is why §10's build order puts audio last.

**And one specific recommendation:** `CS_FINALE` shot 1 is 12 seconds of "the rain gets quieter" with no visual event. If the bed does not exist, the shot is 12 seconds of a locked-off door with one sodium lamp. `CUTSCENE_SPECS.md:338` flags this as the biggest hole in the finale. **[PROPOSED]: author the shot and its light now, leave the `Audio` section empty, and treat "does the shot work silent?" as the acceptance test.** A locked-off shot of a dead door and a dying sodium lamp is a legitimate, strong opening. If it is not, the fix is a new self-recorded bed — not a VO line (GDD `GDD.md:64` forbids Grandma off-phone) and not a download.

---

## 9. Rendering the cutscenes: MRQ + DLSS/DLAA

**The DLSS setting is an MRQ setting, not a Sequencer track** (§1.5). A Level Sequence carries no DLSS state. The pipeline is: **sequence → MRQ job → setting list → frames.**

### 9.1 The verified setting

`UMoviePipelineDLSSSetting`, display text **`"DLSS/DLAA"`** (`MoviePipelineDLSSSetting.h:39`), base class `UMoviePipelineViewFamilySetting` (`:31`), one property `DLSSQuality` (`:51-52`) with six values (`:19-28`): `DLAA`, `Ultra Quality`, `Quality`, `Balanced`, `Performance`, `Ultra Performance`. `SetupViewFamily()` "is run right before rendering starts which forwards all required info to DLSS plugin" (`:42-43`), and `GetFormatArguments()` embeds the quality in the output filename args (`:45-46`) — **so the setting is also how you know which frames came from which quality.**

**It is buildable today:** the plugin is installed project-local, its dependencies (`MovieRenderPipeline`, `DLSS`, `StreamlineNGXCommon`) are all enabled, and the `.uproject` lists it `true`. And DLSS itself now works (§0.1a) — the log says `DLSS supported DLSS-SR=1 DLSS-RR=1` with four of five quality modes supported.

### 9.2 🔴 But DLSS is the wrong tool for a 90 s cinematic, and here is the verified reason

**A temporal upscaler is an anti-aliasing decision. A cutscene render is a native-resolution decision.** Two concrete, source-backed reasons:

1. **`DLAA` is in the enum and DLAA is not an upscaler** — it is AA at native resolution with the input resolution preserved. **For stills and for a game that is streamed as video, `DLAA` is the correct and only defensible choice** in this enum. Using `Ultra Quality` (0.333 resolution fraction, verified: `LogDLSS: QualityMode -2 … ResolutionFraction = 0.3330`, log:2930) to render a 90-second cutscene produces a soft image that then gets upscaled again by whatever the player watches it on. **That is a double upsample and it is visible.**
2. **The project's own AA default is TSR, not DLSS:** `LogConfig: Set CVar [[r.AntiAliasingMethod:4]]` (= `AAM_TSR`, log:647) and `r.TemporalAA.Upsampling:1`. The scene is authored for TSR upsampling. Swapping the AA method for MRQ changes the look of the shot relative to the game the player just played.

**Recommendation:**
- **Frame generation is unavailable and this is verified:** `kFeatureDLSS_G -> (6, Result::eErrorNoSupportedAdapterFound)` (log:2954), and only `QualityMode 2` reports `bSupported = 0`. **Do not put FG in a cutscene pipeline on an RTX 3070.** (Matches `AGENTS.md` §2.5's Reference tier: *"FG недоступен"*.)
- **Use `DLAA` for cutscene frames**, and render at or above 1080p.
- **Reflex is available and is worth enabling for MRQ if the project ever wants frame pacing in preview renders** — `kFeatureReflex -> eOk`, `lowLatencyAvailable=1` (log:2975, 2984). **But Reflex reduces latency, and an offline render has no latency to reduce.** Not applicable. Recorded so nobody re-litigates it.

### 9.3 The per-shot render path, verified

`UMovieSceneCinematicShotSection`'s context menu has **`LOCTEXT("RenderShot", "Render Shot")`** with tooltip *"Render shot movie"* (`CinematicShotSection.cpp:319-320`). **This is the cheapest verification loop available and it should be the acceptance test for every shot:** render one shot, look at it, fix it. It is also why §2's recommendation of one camera binding per shot pays off twice.

⚠ **One render-stack conflict, stated because it will bite:** the project is a **VSM + Lumen HW-RT + Nanite** scene (`r.Lumen.HardwareRayTracing:1`, `r.Nanite.ProjectEnabled:1`, `r.Shadow.Virtual.Enable=1` per `GDD.md:94`; `RayTracingMode=Full` in `DefaultEngine.ini`). **MRQ renders deterministic frames and temporal effects like Lumen's screen-trace history and TSR jitter need warm-up.** `AGENTS.md` §2.5's tier table and `nvidia_stack_execution_plan.md` cover the interactive case; **nobody has rendered a single frame in this project.** **First MRQ render: expect a warm-up artefact on frame 1 and possible Lumen history noise.** Fix is a per-shot render with a few warm-up frames discarded, not a config change. **Marked `UNVERIFIED` — no frame has been rendered.**

---

## 10. Build order

### 10.1 Dependency graph

```
                    ┌─────────────────────────────────────────┐
                    │  STEP 0 — PROVE THE EVENT TRACK (§11.3)  │  ← gates EVERYTHING
                    │  and the Fade track. 15 minutes.         │
                    └────────────────────┬────────────────────┘
                                         │
              ┌──────────────────────────┼──────────────────────────┐
              ▼                          ▼                          ▼
   ┌────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
   │ STEP 1             │      │ STEP 2             │      │ STEP 3             │
   │ Smoke sequence     │      │ CS_INTRO           │      │ SUBTITLE WIDGET    │
   │ in L_ParkNight     │      │ (the only one whose│      │ (UI lane — I do    │
   │                    │      │  level exists)     │      │  not own it)       │
   │ • 1 CAM_01 binding │      │                    │      └────────────────────┘
   │ • 1 cut, 1 event   │      │ • 7 cuts           │
   │ • play in PIE      │      │ • 8 events         │◄─────┘ blocks *visibility* of
   │ • CONFIRM the log  │      │ • 7 cam transforms │      subtitles, not the
   │   line "[GNVoice]  │      │ • FP camera binding│      sequence
   │   Playing …"      │      │ • PROPS (blockers) │
   │ • CONFIRM subtitle │      │ • 1 Fade section   │
   │   text appears     │      │                    │
   └─────────┬──────────┘      └─────────┬──────────┘
             │                           │
             └───────────┬───────────────┘
                         ▼
              ┌────────────────────┐
              │ STEP 4             │
              │ GN_TurnToCamera +  │
              │ AnimBP for         │  ← shared dependency of MID and FINALE
              │ GN_Grandpa         │
              └─────────┬──────────┘
                        │
          ┌─────────────┴─────────────┐
          ▼                           ▼
   ┌──────────────┐           ┌──────────────┐
   │ STEP 5       │           │ STEP 6       │
   │ CS_MIDPOINT  │           │ CS_FINALE    │
   │ ⛔ L_TowerNight│          │ ⛔ L_HomeDawn │
   │   DOES NOT    │          │   DOES NOT    │
   │   EXIST       │          │   EXIST       │
   └──────────────┘           └──────────────┘
          │                           │
          └─────────────┬─────────────┘
                        ▼
              ┌────────────────────┐
              │ STEP 7             │
              │ AUDIO BEDS         │  ← 12 slots, 0 buildable today (§8)
              │ last, because they │     SFX_SHOOT_LIST.md session
              │ move nothing       │
              └────────────────────┘
```

**The two hard blocks are levels, not Sequencer.** `CS_MIDPOINT` and `CS_FINALE` cannot start until `L_TowerNight` and `L_HomeDawn` exist, and `L_HomeDawn` is blocked on all of `L_TowerNight` (`CUTSCENE_SPECS.md:324`). **This lane can deliver `CS_INTRO` and nothing else.** That is the honest shape of the work.

### 10.2 Per-shot estimate: hand-author vs. MCP-automatable

`Content/` has **no Level Sequence asset at all**, and there is no `unreal_*` MCP tool verified to create a sequence, add a track, or key a transform. **So the honest split today is: everything is hand-authored, and the automation is a proposal.** I am not going to claim an MCP capability I have not seen.

| Shot | Hand-author (irreducible) | Automatable **if** an MCP track/section API exists | Est. |
|---|---|---|---|
| INTRO.1 | **the flight path** — 330 frames of crane over unsurveyed geometry (A8) | section add, tick-resolution set, key insertion at computed frames | **BLOCKED** |
| INTRO.2 | carousel rotation rate; dolly shape | event key at 330; cut boundaries | 0.5 h |
| INTRO.3 | reframe decision (A5) | event key at 570; binding | 0.5 h |
| INTRO.4 | phone prop + its light; raking key light | two event keys at 810 / 945; light keys | 1.5 h |
| INTRO.5 | 🔴 **the 1.0 s re-timing decision needs LO before anything else** | two event keys | 0.5 h |
| INTRO.6 | phone-screen light fade sync | event key at 1320 | 0.5 h |
| INTRO.7 | flashlight component key; Fade section on the beam | event key at 1530; Fade section 1770→1800 | 1.0 h |
| MID.1–7 | **all 7** — level does not exist | event keys at 360/600/780/990 are the *only* automatable part | **BLOCKED** |
| FINALE.1 | the lighting design of a 12 s static frame | nothing automatable — a constant transform is trivial but the light is the shot | 2.0 h |
| FINALE.2 | peephole eye reveal; sub-sequence call | event key at 360 | 1.5 h |
| FINALE.3 | **leave empty** | nothing — 240 frames of deliberate nothing | 0.1 h |
| FINALE.4 | walk animation (AnimBP?) | event key at 900 | 2.0 h |
| FINALE.5 | **the decelerating rotation + pitch-locked creak** | event key at 1200 | 1.5 h |
| FINALE.6 | 420-frame one-take move; the reframe | event key at 1440 | 3.0 h |
| FINALE.7 | lamp-out at 68 s; the dawn sub-sequence | 3 light keys | 1.5 h |
| FINALE.8 | the Fade | Fade section 2640→2700 | 0.5 h |
| | | | **≈ 16 h + 15 blocked** |

**The 16 h is a floor, not an estimate of quality.** It assumes every blocker above is resolved by someone else. It excludes all art, all lighting design, all the mask/jaw work, and the `CS_MIDPOINT` face close-up entirely.

---

## 11. UNVERIFIED register — what I could NOT verify, and how to check it

**Nothing in §1–§9 is invented.** This section is everything I deliberately left open.

| # | Item | Status | Exact way to check |
|---|---|---|---|
| 1 | **How the `Shots` track gets created** | `FCinematicShotTrackEditor` has **no `BuildAddTrackMenu`** (I read the whole file) — unlike every other track here. So there is no menu entry, which means it is created by another path. | Open any sequence, add a `Camera Cut Track` and a camera cut, and look for a `Shots` track appearing. If it does not, right-click the root for a `Shots` entry. **Record which.** |
| 2 | Whether an `Animation` section can target an `AnimSequence` directly, or strictly requires an AnimBP with a Sequence Player | `UMovieSceneSkeletalAnimationSection` + `FCommonAnimationSection::GetSectionTitle()` returning the *animation asset* name suggests direct. Not proven. | Add an `Animation` track to a binding whose object is a plain `SkeletalMeshComponent` and see whether the section's animation picker offers raw `AnimSequence`s. |
| 3 | 🔴 **Whether the `Event` track can be added to a sequence rooted in this project** | The menu entry is conditional on `SequenceEditor->SupportsEvents(RootMovieSceneSequence)` (`EventTrackEditor.cpp`, `BuildAddTrackMenu`). **The entire voice architecture rides on this.** | **Build a Level Sequence in `L_ParkNight` and look for `Event Track` in the `+ Track` menu. If absent, the whole subtitle decision in §7 needs a fallback.** Do this first. |
| 4 | Whether the `Fade` track can be added | Same gating, via `FFadeTrackEditor::SupportsSequence` → `IsTrackSupported(UMovieSceneFadeTrack::StaticClass())`. | Same sequence, same menu. |
| 5 | Default key interpolation on a new 3D Transform key | Not read; the transform section exposes `"Use Quaternion Interpolation"` but I did not find a stated default curve. | Add a transform key, right-click it, read the interpolation submenu. **Then write it here.** |
| 6 | The exact rotation-mode enum values of `UMovieScene3DTransformSection` | `DisplayName`s verified (`Only When Selected` / `Always` / `Never`, `MovieScene3DTransformSection.h:28-30`) but not the `EulerTransformRotationMode` members. | Read `MovieScene3DTransformSection.h:20-32`. |
| 7 | Whether `USubtitleAssetUserData` supports a runtime language switch at all | I proved the section holds *one* asset; I did not read the asset class. **My §7 conclusion does not depend on this** — one asset per section is enough. | `Engine/Source/Runtime/Engine/Public/Subtitles/SubtitlesAndClosedCaptionsTypes.h`. |
| 8 | Whether the sequencer supports a **12-channel** wave player | **Strongly suggests not.** `MetasoundEngineNodesNames.h` declares up to `SevenDotOneVariant`; `MetasoundWavePlayerNode.cpp:660-733` registers exactly Mono / Stereo / Quad / 5.1 / 7.1. | Open a MetaSound graph and read the Wave Player node list. If confirmed, the 7.1.4 bed **must** route through an `Audio Bus` (SFX spec §6). |
| 9 | `ACineCameraActor`'s exact binding/possessable workflow in 5.8 | Stock engine class; the Sequencer side is `UNovieSceneActorReferenceChannel` + possessable, which exists (`MovieSceneActorReferenceChannel.h`, `MovieSceneReplaceableActorBinding.h`) but I did not verify the UI flow. | Add a possessable binding on a `CineCameraActor` in the test sequence. |
| 10 | Whether an `Event` track key can call a **`UTickableWorldSubsystem`** function | `PlayVoiceLine` is `UFUNCTION(BlueprintCallable)` on `UGNVoiceSubsystem` (`.h:102-103`), and subsystem nodes are standard. **Likely fine, not proven.** | Same test sequence: add an Event key, pick the subsystem, pick `PlayVoiceLine`. **This is the single most important 10-minute test in the project.** |
| 11 | Whether a voice line survives the `FirstPersonCamera` binding (§2.1) | Untested, and the failure mode is **silent with a `true` return** (`.cpp:301-318`). | Play the test sequence with a voice key and watch for `[GNVoice] Playing 'ignat_01'` **and** audible sound. |
| 12 | Any MRQ render at all | **No frame has ever been rendered in this project.** §9.3's warm-up warning is inference. | Render one shot via `Render Shot`. |
| 13 | `L_ParkNight`'s real geography | Never surveyed; world-origin sector is UE template leftovers (`AGENTS.md` §3.1). INTRO shot 1 is unauthorable. | Open the level and fly it. |
| 14 | `OnGameHourPassed` firing in PIE | Never observed (`CUTSCENE_SPECS.md:355`). The finale's trigger rides on it. | Existing gameplay lane's job. |
| 15 | **The `max(dur_ru, dur_en)` rule's `gap` value** | `1.0 s` headroom and `0.5 s` gap are **my engineering choice**, chosen so keys land on whole frames at 30 fps. Not derived from the GDD. | LO may override. The one place it bites is INTRO shot 5. |
| 16 | Whether a 3D Transform section can key a **bone** on a skeletal mesh | `CS_FINALE` shot 3 (Option A) and my MID.5 fallback both assume yes. Bone tracks exist (`UBoneTrack` is stock) but I did not verify it for a skeletal-mesh *object* binding. | Add a Bone track to the `GN_Grandpa` binding. |

### 11.1 ✅ `FOR_RESEARCHER.md` — it arrived mid-session, and it corrected me three times

**The file did not exist when I started and did when I finished.** First check (early in the session): absent, and a recursive `E:\GNight` search for `FOR_RESEARCHER*` returned nothing. Final check: **`FOR_RESEARCHER.md`, 62 011 B, 423 lines, written 00:59:42** — it landed *while I was writing*. **The standing rule could not be satisfied on the first pass and was satisfied on the second. Both facts belong in the record.**

**What it changed in this document — three corrections, all applied:**

| # | Its finding | What I had written | Status |
|---|---|---|---|
| 1 | **REFUTED-1** — *"A cvar is proven live only if the log says `Set CVar`"* is **unsound in both directions**. `Set CVar` fires only on a change (`ConfigUtilities.cpp:388`); `deferred - dummy variable created` means the value is held by a dummy and transferred on registration (`ConsoleManager.cpp:3326-3346`). **A boot log cannot establish a cvar's state either way.** | I was about to lean on that doctrine in the SFX spec's verification register. | ✅ Corrected there. §0.1a now states the refutation and notes that the one log claim this file makes (DLSS capability, log:2942) is a *capability* claim, not a cvar-state claim, and stands. |
| 2 | **F4 + REFUTED-3** — `r.MegaLights.DirectionalLights=1` needs `r.Forward.LightBuffer.Mode > 0` too (`MegaLights.cpp:2658`), and the "unsupported" ToolTip is **correct about the default**, not stale. | C8 said "untested mixed path". | ✅ C8 rewritten with both settings and the failure mode. |
| 3 | **F8 / F7 / F10** — the 4 Bandcamp tracks are **prohibited** (not uncleared); `silero_backup` is **confirmed CC BY-NC-SA 4.0 with ShareAlike reaching the shipped game**; and **CPML does not reach a human re-recording**, so the 44 lines are a re-record script. | §0.1b cited `AUDIO_SOURCES.md`'s 0-YES ledger. | ✅ SFX spec §0.2 now carries all three; the re-record door is surfaced as the audio lane's and LO's call. |

**And one thing it did NOT change, which is worth saying:** it **independently confirms** `GDD.md:104`'s own binaural warning, and its F5 finding (`Distance ≤ HearingRange × Loudness`) **invalidated my original rain-mask reasoning in the SFX spec** — see `SFX_IMPLEMENTATION_SPEC.md` §4.2, where I withdrew the argument in writing rather than quietly editing it.

⚠ **`CHASE_SPECS.md` was not line-read.** My lane is Sequencer + SFX; the chases are gameplay. I read its section headers and the parts that constrain audio (its §4.5 *"heartbeat music does not exist and cannot ship"*, §7.2 on `CHASE_2`'s architectural escape) as cross-references. **I have not verified its shot-level claims and make none.**

⚠ **Two other documents landed after my drafts and I have not read them:** `LIGHTING_SPEC.md` (01:14 → 26.09 0:14, 70 138 B) and `MATERIAL_SPEC.md` (75 307 B). **Both are directly relevant to this lane's shot tables** — `CS_MIDPOINT` shot 6 is a face close-up and `CS_FINALE` shot 7 is a dawn key light, and both documents are about exactly that. **I have not read them and I make no claim about their contents.** Whoever builds those two shots must read them first; my shot tables say what the *narrative* needs, not what the *lighting* is.

### 11.2 Carried-forward flags I did not resolve

- **`CUTSCENE_SPECS.md` §2** — is «тс-с-с» really his only line, given 8 exist? **LO ruling required; it gates VO in 2 of 3 sequences.** I did not touch it; it changes which lines are *available*, not how to key them.
- **`CUTSCENE_SPECS.md` §6.1** — which level `CS_MIDPOINT` is in, and whether «рассветный проблеск» means literal dawn. **A GDD contradiction, not a Sequencer one.** Adopting the window reading for planning only.
- **`CAP_HOOD_RULING.md`** — `CS_FINALE` shot 3. **Left as a marked hole.**
- ⚠ **A new flag I am raising:** `CUTSCENE_SPECS.md:321` says `grandpa_01` (the jumpscare sting) *"NEVER appears in a cutscene"*, and §7.4 reserves `grandpa_02`/`grandpa_03`. **Neither line appears in any shot table, so neither is at risk from this spec.** Recording it so a build agent adding "one more line for warmth" knows the trap is documented and deliberate.

---

## 12. Self-critique — what could go wrong in *this document*

An agent asked me to review my own output with "what could go wrong, what did I miss". Running it honestly:

| Risk | Severity | Honest assessment |
|---|---|---|
| **The Event track is gated and I never proved it works** | 🔴 **critical** | §11.3 items 3 and 10. If `SupportsEvents()` is false, or an Event key cannot call a `UTickableWorldSubsystem`, **the entire subtitle architecture in §7 collapses and all 16 dialogue lines across three sequences become unkeyable.** I have specified the most consequential thing in the project on an unverified assumption. **Mitigation: §10.1 makes it STEP 0, before anything else is built. That ordering is the mitigation.** |
| **The §2.1 camera mechanism is `[PROPOSED]`** | 🔴 high | `FirstPersonCamera` is a real component but I have not verified a Sequencer binding to a component sub-object works, nor that the voice survives it. The failure is **silent** (`.cpp:301-318` returns `true` with no component). This is the second-highest-risk item and it is in §11.1 item 11. |
| **I changed a shot's duration** | 🟡 medium | §4.3 asks for `CS_INTRO` shot 5 to go 7.0 → 8.0 s, with 1.0 s taken from shot 1. **The brief said "do not change the narrative."** I judged a 0.248 s margin to be a *build* defect rather than a narrative change, and I have marked it as needing approval rather than applying it. **The orchestrator should treat this as a request, not a fait accompli.** If it is refused, the mitigation is to accept a visibly truncated `grandma_04` in both languages. |
| **I re-suggested the `CS_FINALE` carousel as a far-background instance** | 🟢 low | `CUTSCENE_SPECS.md:342` already reached this; I only strengthened the reason (world-subsystem teardown). Not a new proposal. |
| **I asserted `L_TowerNight`/`L_HomeDawn` block `CS_MIDPOINT`/`CS_FINALE`** | 🟢 low | Verified: the census in §3.1 has exactly 3 `.umap` and neither file exists. |
| **The DLSS correction to `AGENTS.md` §2.6** | 🟡 medium | I did not edit `AGENTS.md` — not my lane. **If nobody acts on it, the next lane will re-derive "DLSS is unavailable" from a stale document and make the same wrong call.** I have flagged it loudly in §0.1a. |
| **16 h estimate** | 🟡 medium | It excludes art, lighting, the face close-up, and all 15 blocked shots. It is a floor. I have said so. |
| **I did not verify `CHASE_SPECS.md` line by line** | 🟢 low | Not my lane, and I have said so in §11.1 rather than implying coverage. |

---

*End of `SEQUENCER_BUILD_SPEC.md`. Written 2026-09-26. `GDD.md`, `CUTSCENE_SPECS.md`, `CHASE_SPECS.md` and `LORE.md` were read, not edited. `Source/`, `Config/`, `Content/`, `Audio/` and the `.uproject` were not touched. No editor, Blender, REAPER, UBT build, download, llama-server or ask-eyes was launched. Every track class, section class and menu label is quoted from `C:\Users\Ignat\UE5.8\UE_5.8\Engine\` with a `file:line`; everything unverified is in §11 with the exact check to run.*

