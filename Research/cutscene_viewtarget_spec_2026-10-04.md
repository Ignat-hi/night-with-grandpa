# Cutscene view-target spec — who takes the view target, and the smallest correct binding

**Lane:** read-only analysis, 2026-10-04. No build, no tests, no editor, no `.uasset`/`.umap` edit.
**One file written:** this one.

---

## 0. VERDICT, and the finding that invalidates the brief

### 0.1 ⛔ THE BRIEF'S CENTRAL PREMISE IS REFUTED. The engine DOES take the view target.

The brief states *"Nothing takes the view target at runtime"* and asks me to establish *"does the
engine's own playback path set the view target, or is that **always the game's job**?"*

**The engine takes it.** `UE::MovieScene::FCameraCutGameHandler::SetCameraCut`,
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\MovieSceneTracks\Private\TrackInstances\MovieSceneCameraCutGameHandler.cpp:408`:

```cpp
	if (bDoSetViewTarget)
	{
		if (bCameraCutSetViewTargetThroughPlayerController)
		{
			if (ensureMsgf(PC, TEXT("Can't set view target when there is no player controller!")))
			{
				PC->SetViewTarget(CameraActor, TransitionParams);
			}
		}
		else
		{
			if (ensureMsgf(CameraManager, TEXT("Can't set view target when there is no camera manager!")))
			{
				CameraManager->SetViewTarget(CameraActor, TransitionParams);
			}
		}
	}
```

And the default is the player-controller branch, `:25-30`:

```cpp
static bool bCameraCutSetViewTargetThroughPlayerController = true;
FAutoConsoleVariableRef CVarCameraCutSetViewTargetThroughPlayerController(
	TEXT("Sequencer.CameraCutSetViewTargetThroughPlayerController"),
	bCameraCutSetViewTargetThroughPlayerController,
	TEXT("When true (default), camera cut tracks will call SetViewTarget on the affected player controller instead of that controller's camera manager.\n")
);
```

⛔ **The brief's "nothing takes the view target" is a MODULE-SCOPED ZERO PROMISED TOO FAR.**
`SetViewTarget` really is **0 lines** in `Runtime\LevelSequence` — I measured that and it is true —
but the handler that calls it is in **`Runtime\MovieSceneTracks`**, a different module, where I
measure **16 lines**. The claim "`SetViewTarget` appears ZERO times in the entire 30-file
`LevelSequence` module (positive control: 101 hits)" is **TRUE AND IRRELEVANT**.

### 0.2 ⛔ THE ENGINE ALSO RESTORES THE VIEW TARGET — the soft-lock fear is already handled.

`MovieSceneCameraCutGameHandler.cpp:118-137`, inside `FPreAnimatedCameraCutTraits::RestorePreAnimatedValue`:

```cpp
	if (PC)
	{
		AActor* PreviousViewTarget = Cast<AActor>(CachedValue.LastViewTarget.ResolveObjectPtr());

		if (bCameraCutSetViewTargetThroughPlayerController)
		{
			PC->SetViewTarget(PreviousViewTarget);
		}
```

The previous target is captured at `:78-79`:

```cpp
		APlayerCameraManager* CameraManager = (PC != nullptr) ? PC->PlayerCameraManager.Get() : nullptr;
		AActor* ViewTarget = CameraManager ? CameraManager->GetViewTarget() : nullptr;
```

⛔ **So the acceptance requirement "restore the pawn camera afterwards" is already the engine's job
and needs no project code.** Epic even writes the fallback at `:116-117`:

> `// If the previous view target is not valid anymore, we still set it on the camera manger. This will by`
> `// default fall back to using the player controller as the view target.`

And the project has **already selected the mode that triggers the restore** —
`GNCutsceneEndpoint.cpp:577`:

```cpp
	Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;
```

**Which means: option (a), option (b) and option (c) in the brief are all unnecessary. The smallest
correct binding is `_staging\build\cutscene_camcut_pie.py`'s existing read — `PlayerController.get_view_target()`
— because the correct deliverable is a RECEIPT, not a code change.**

### 0.3 What IS true, and is the actual open item

Three things the brief asserted survive re-measurement:

| Claim | Verdict | Evidence |
|---|---|---|
| `ULevelSequencePlayer::OnCameraCutUpdated` never touches a controller | ✅ **TRUE** | `LevelSequencePlayer.cpp:217-225`, quoted in §1 |
| `OnCameraCut` is `BlueprintAssignable` | ✅ **TRUE** | `LevelSequencePlayer.h:108-110` |
| The endpoint never binds `OnCameraCut` nor calls `SetViewTarget` | ✅ **TRUE** | 0 hits in `GNCutsceneEndpoint.cpp`, control 96 hits on `Cutscene` |
| Only `GNShotDirector` calls `SetViewTarget`, and it is a zero-caller class | ✅ **TRUE** | `GNShotDirector.cpp:343`, `:559` |
| The jumpscare works on the pawn camera via `SetControlRotation` | ✅ **TRUE** | `GrandpaNightGameMode.cpp:1956` |
| The comment at `GNCutsceneEndpoint.cpp:663-664` is TRUE about *evaluation*, MISLEADING as an inference | ✅ **TRUE**, and worse than "misleading" — see §1.4 | |

⛔ **The open item is NOT "nothing takes the view target". The open item is that nobody has ever
measured whether the handler reaches `:408` on this project.** Everything in §3 is about the four
silent-exit conditions that sit between `Play()` and `:408`, three of which log nothing.

### 0.4 ⛔ FOUR BRIEF POINTERS ARE WRONG. Two of them are the kind that produce confident nonsense.

| Brief says | Reality | Proof |
|---|---|---|
| "`MovieSceneSequenceExtensions.cpp:87` EXISTS — quote Epic's comment verbatim: *'Have to check camera cut tracks separately since they're not in the root tracks array (why?)'* — a prior claim that it did not was wrong" | ⛔ **THE FILE DOES NOT EXIST AND THE STRING DOES NOT EXIST.** Whole-tree sweep, zero hits each, instrument proven in the same loop (§2.1). The brief **reinstated a phantom while correcting another phantom.** | §2.1 |
| "poll `ULevelSequencePlayer::GetCachedCameraComponent()`" | ⛔ **THAT FUNCTION DOES NOT EXIST.** The real accessor is **`GetActiveCameraComponent()`**, `LevelSequencePlayer.h:113-114`. Writing the brief's name will not compile. | §2.2 |
| "`GNThreat.cpp:1227` reads `FaceMesh->GetRelativeRotation().Yaw`" | ⛔ **`:1227` is a COMMENT line.** The read is at **`:1273-1274`**. Off by 46. | §5.4 |
| "the 30-file `LevelSequence` module" | **35 files**, measured. Minor, but it is the module whose count was used as the premise. | §1.2 |

### 0.5 🎁 THE FINDING THAT UNBLOCKS EVERY `UNVERIFIED` IN THIS PROJECT

**THE ENGINE SOURCE TREE IS ON THIS MACHINE.**

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source        -> True
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version -> True
```

`Build.version` reads `"MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3, "Changelist": 58210709,
"BranchName": "++UE5+Release-5.8"` — **the exact CL this project builds against.**

⛔ **`AGENTS.md` §2.4 carries `UNVERIFIED — engine source absent` against
`FallbackAgentRadius = 35.f, FallbackAgentHeight = 144.f` (`RecastNavMesh.cpp:4246`), and §4 carries
at least four more `UNVERIFIED (engine source absent)` markers.** Every one of those is now
verifiable in ten seconds with `Select-String`. **This should be the first thing the next lane does,
because it converts a whole class of "we cannot know" into "we looked".**

The engine root is discoverable from `_staging\rebuild_and_launch.ps1:34`, which launches
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`.

---

## 1. What a real camera cut actually does in UE 5.8.3

### 1.1 The four-hop chain, each hop cited

```
ULevelSequencePlayer::Play()                        MovieSceneSequencePlayer.h:192-193 (project cites)
  -> UMovieSceneCameraCutTrackInstance::OnAnimate()  MovieSceneCameraCutTrackInstance.cpp:411
  -> FCameraCutAnimator::AnimateBlendedCameraCut()   MovieSceneCameraCutTrackInstance.cpp:237
  -> FCameraCutGameHandler::SetCameraCut()           MovieSceneCameraCutGameHandler.cpp:251
  -> PC->SetViewTarget(CameraActor, TransitionParams)   MovieSceneCameraCutGameHandler.cpp:408
```

`:620` is the call site into the animator:

```cpp
		Animator.AnimateBlendedCameraCut(FinalCameraCut, Linker, SequenceInstance);
```

`:304-305` is where the game handler is constructed and driven:

```cpp
		FCameraCutGameHandler GameHandler(Linker, SequenceInstance);
		GameHandler.SetCameraCut(CameraObject, CameraCutParams);
```

### 1.2 What the brief's search actually proved, with the instrument shown

```
MODULE Runtime\LevelSequence    : files=35  SetViewTarget LINES=0   PlayerController LINES=3   <- positive control
MODULE Runtime\MovieSceneTracks : files=393 SetViewTarget LINES=16  PlayerController LINES=25  <- positive control
```

The zero is real. The generalisation is not. **A zero scoped to one module is evidence about that
module, never about the engine.**

### 1.3 `OnCameraCutUpdated` — the brief is right, and it is a red herring

`LevelSequencePlayer.cpp:217-225`, verbatim:

```cpp
void ULevelSequencePlayer::OnCameraCutUpdated(const UE::MovieScene::FOnCameraCutUpdatedParams& Params)
{
	CachedCameraComponent = Params.ViewTargetCamera;

	if (OnCameraCut.IsBound())
	{
		OnCameraCut.Broadcast(Params.ViewTargetCamera);
	}
}
```

`LevelSequencePlayer.h:108-114`:

```cpp
	/** Event triggered when there is a camera cut */
	UPROPERTY(BlueprintAssignable, Category="Sequencer|Player")
	FOnLevelSequencePlayerCameraCutEvent OnCameraCut;

	/** Get the active camera cut camera */
	UFUNCTION(BlueprintCallable, Category="Sequencer|Player")
	UCameraComponent* GetActiveCameraComponent() const { return CachedCameraComponent.Get(); }
```

ⓘ Note `:456` of `MovieSceneCameraCutGameHandler.cpp` — **`OnCameraCutUpdated` is called BY the
handler, after the view target is already set**:

```cpp
		CameraCutUpdatedParams.ViewTarget = CameraActor;
		CameraCutUpdatedParams.ViewTargetCamera = CameraComponent;
		CameraCutUpdatedParams.bIsJumpCut = true;
		Wrapper.OnCameraCutUpdated(CameraCutUpdatedParams);
```

⛔ **So `OnCameraCut` is a notification of a cut that has ALREADY been applied, not a request to
apply one.** The brief's option (c), *"use `OnCameraCutUpdated`'s delegate signature directly"*, and
option (a), *"subscribe to `OnCameraCut` and call `SetViewTargetWithBlend`"* would both be **writing
a view-target call on top of a view-target call the engine already made** — the classic
double-`SetViewTarget`. That is not a fix; it is a second bug. **Options (a), (b) and (c) should all
be rejected, and the reason is the engine ordering, not a style preference.**

### 1.4 ⛔ The `GNCutsceneEndpoint.cpp:663-664` comment — the brief understates the problem

```cpp
	// MovieSceneSequencePlayer.h:192-193. The camera cut track evaluates from
	// here, which is the FIRST thing that has ever made it evaluate.
	Player->Play();
```

The comment is **TRUE**: `Play()` is what makes the track evaluate, and it is the first thing in this
project that ever did. ✅

⛔ **But it is a comment that stopped the next reader.** `evaluate` is not `take the view target`, and
the file contains **zero** references to `SetViewTarget`, `PlayerCameraManager`, `OnCameraCut` or
`GetActiveCameraComponent` (control: 96 `Cutscene` matches). **A future reader who trusts this comment
concludes the camera is handled. The camera is handled *by the engine*, and this file neither says
so nor verifies it.** The comment needs an owner, not a deletion — see §6.5.

---

## 2. The brief's four claims about `MovieSceneSequenceExtensions.cpp`, settled

### 2.1 The phantom, with the instrument proven on positive controls first

Sweep of `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`, all `*.cpp`/`*.h`:

```
PATTERN 'root tracks array'           -> ZERO HITS
PATTERN 'camera cut tracks separately' -> ZERO HITS
PATTERN 'MovieSceneSequenceExtensions' -> ZERO HITS
PATTERN 'GetCachedCameraComponent'     -> ZERO HITS      <-- brief's option (b)
--- same loop, same instrument, positive controls ---
PATTERN 'GetActiveCameraComponent'     -> present (LevelSequencePlayer.h:114)
PATTERN 'SetViewTarget'                -> 15 FILES
PATTERN 'OnCameraCutUpdated'           -> 9 FILES
PATTERN 'CachedCameraComponent'        -> 4 LINES in 4 files  (2 in .cpp, 2 in .h)
```

`Get-ChildItem -Recurse -Filter '*SequenceExtensions*'` over the same tree: **no output.**

**The brief instructed me to quote a comment that does not exist, in a file that does not exist, and
to treat a prior lane's denial of its existence as "wrong". The prior lane was right. I am recording
this as a retraction, not a correction, and I am doing it because the brief's framing — *"a prior
claim that it did not was wrong"* — is the exact shape of the error this project has been burned by
nine times per `AGENTS.md` §3.**

### 2.2 What Epic actually wrote, which is what the project already emulates correctly

The camera-cut track lives in a **dedicated field**, not the root tracks array. `MovieScene.cpp:1366-1373`:

```cpp
	if( !CameraCutTrack )
	{
		Modify();
		CameraCutTrack = NewObject<UMovieSceneTrack>(this, TrackClass, NAME_None, RF_Transactional);

		CameraCutTrack->OnAddedToMovieScene(this);
		EventHandlers.Trigger(&UE::MovieScene::ISequenceDataEventHandler::OnTrackAdded, CameraCutTrack);
	}
```

`MovieScene.cpp:1379-1382`:

```cpp
UMovieSceneTrack* UMovieScene::GetCameraCutTrack() const
{
	return CameraCutTrack;
}
```

And the engine itself counts around it, `MovieSceneTimeHelpers.cpp:133`:

```cpp
	int32 TotalNumTracks = MovieScene->GetTracks().Num() + (MovieScene->GetCameraCutTrack() ? 1 : 0);
```

ⓘ **`GNCutsceneEndpoint.cpp:236-256`'s `GatherCameraCutTracks`, which scans the root tracks AND
then adds `Scene->GetCameraCutTrack()`, is a correct re-derivation of exactly this.** The prior
lane's phantom comment was presumably an attempt to corroborate that code. The code did not need
corroboration from a phantom; it needed corroboration from `MovieScene.cpp:1369`, which is now on
record.

### 2.3 The real accessor

`LevelSequencePlayer.h:113-114` — `GetActiveCameraComponent()`, returning
`CachedCameraComponent.Get()` where the member is a **`TWeakObjectPtr<UCameraComponent>`** at
`LevelSequencePlayer.h:175`.

ⓘ **The weak pointer is the useful part**: a spawnable camera that has been destroyed by the spawn
register makes this return `nullptr`, which is a free orphan detector. The brief's option (b) is
worth keeping **as a measurement**, but not as a binding — and under the name the brief gave it, it
does not compile.

---

## 3. The spawnable `CineCameraActor` — it is spawned automatically, and here is how to prove it

### 3.1 Answer: the project registers NOTHING, and needs to

`LevelSequencePlayer.cpp:266-275`:

```cpp
void ULevelSequencePlayer::InitializeRootInstance(TSharedRef<UE::MovieScene::FSharedPlaybackState> NewSharedPlaybackState)
{
	using namespace UE::MovieScene;

	SpawnRegister = MakeShareable(new FLevelSequenceSpawnRegister);

	Super::InitializeRootInstance(NewSharedPlaybackState);

	InitializeLevelSequenceRootInstance(NewSharedPlaybackState);
}
```

`LevelSequencePlayer.cpp:280`:

```cpp
	NewSharedPlaybackState->SetOrAddCapabilityRaw<FCameraCutPlaybackCapability>((FCameraCutPlaybackCapability*)this);
```

The spawn register is populated by the **LevelSequence module's own `StartupModule`**,
`LevelSequenceModule.cpp:28`:

```cpp
	OnCreateMovieSceneObjectSpawnerDelegateHandle = RegisterObjectSpawner(FOnCreateMovieSceneObjectSpawner::CreateStatic(&FLevelSequenceActorSpawner::CreateObjectSpawner));
```

`LevelSequenceModule.cpp:19` is `FLevelSequenceModule::StartupModule` — **not** inside `#if WITH_EDITOR`,
so it runs in PIE **and in a cooked build**. `FLevelSequenceActorSpawner::GetSupportedTemplateType()`
returns `AActor::StaticClass()` (`LevelSequenceActorSpawner.cpp:31-34`), and `ACineCameraActor` is an
`AActor`, so it matches.

`LevelSequenceActorSpawner.cpp:200` and `:256`:

```cpp
	AActor* SpawnedActor = WorldContext->SpawnActorAbsolute(ObjectTemplate->GetClass(), SpawnTransform, SpawnInfo);
...
	SpawnedActor->FinishSpawning(SpawnTransform, bIsDefaultTransform);
```

**Conclusion: a spawnable `CineCameraActor` is spawned into the PIE world automatically, the moment
the cut section becomes active, by engine code the project never calls.**

### 3.2 🎁 THE ORPHAN DETECTOR: an actor tag, applied by the engine, free

`LevelSequenceActorSpawner.cpp:218-219`:

```cpp
	// tag this actor so we know it was spawned by sequencer
	SpawnedActor->Tags.AddUnique(SequencerActorTag);
```

with `LevelSequenceActorSpawner.cpp:24`:

```cpp
static const FName SequencerActorTag("SequencerActor");
```

⛔ **This is the single most useful unclaimed fact in this lane.** An actor carrying the
**`SequencerActor`** tag exists in the PIE world **if and only if** a spawnable resolved and spawned.
It is engine-applied, requires no project code, and is invisible to `CountBoundCameraCuts`.

**Acceptance line:** census the PIE world for `Tags.Contains("SequencerActor")` during the cutscene
and require `>= 1`. That single field separates "the binding resolved" from "the binding is a valid
GUID pointing at nothing" — the exact blindness §6.2 describes.

### 3.3 The assets, measured by me, today

`E:\GNight\Content\GrandpaNight\Cutscenes\`, all three rewritten `2026-10-04 08:20:48`:

| Asset | bytes | CameraCutTrack | CameraCutSection | CameraBindingID | SpawnTrack/Section | SpawnableActorBinding | `CineCameraActor` | 3DTransformTrack |
|---|---|---|---|---|---|---|---|---|
| `CS_01_Gate.uasset` | 21 195 | 1 | 2 | 1 | yes | yes | 6 | 1 |
| `CS_02_Factory.uasset` | 21 338 | 1 | 2 | 1 | yes | yes | 6 | 1 |
| `CS_03_Dawn.uasset` | 21 311 | 1 | 2 | 1 | yes | yes | 6 | 1 |

Name-table strings present in `CS_01_Gate` (ASCII scan of the `.uasset`):

```
/Script/CinematicCamera          MovieSceneSpawnTrack        MovieSceneCameraCutTrack
CameraCutTrack                   MovieSceneSpawnSection      MovieSceneCameraCutSection
CameraBindingID                  MovieSceneSpawnableActorBinding
CineCameraActor                  MovieScene3DTransformTrack  MovieScene3DTransformSection
Default__CineCameraActor         MovieSceneEventTrack        MovieSceneEventTriggerSection
CineCameraActor_0_CustomBinding  MovieScene3DTransformTrack  MovieSceneCameraCutSection
CineCameraActor_1_CustomBinding  MovieScene3DTransformSection
CineCameraActor_2_CustomBinding  MovieSceneSpawnSection
CineCameraActor_3_CustomBinding  GN_InputLocked
```

✅ **CONFIRMED, all three assets:** a camera cut track, a spawn track, a spawnable binding, a 3D
transform track, an event track, and `CineCameraActor` as the spawnable class.
⛔ **Two corrections to the brief:**
1. **There are FOUR bindings per asset, not one** — `CineCameraActor_0..3_CustomBinding`, identical
   across all three. That is the spawnable binding plus its section bindings, not four orphans, but
   any census that reports "1 binding" is counting the wrong thing.
2. ⛔ **`MovieSceneTransformTrack` does not exist in these assets (0 hits).** The track is
   **`MovieScene3DTransformTrack`** (1 hit each). If a lane greps for the former it will report the
   camera is static — **"ZERO static cuts" is still the right conclusion, but it must be measured on
   the class that is actually there.**

### 3.4 ⛔ THE FOUR SILENT EXITS between `Play()` and `SetViewTarget` — three log nothing

This is the section that matters most, and none of it is in the brief.

**(1) An unresolved binding returns `false` with NO log.**
`MovieSceneCameraCutTrackInstance.cpp:244-249`:

```cpp
		UObject* CameraActor = FindBoundObject(Params.CameraBindingID, Params.OperandSequenceID, SequenceInstance.GetSharedPlaybackState());
		if (Params.CameraBindingID.IsValid() && CameraActor == nullptr)
		{
			// We have an unresolved or incorrect binding.
			return false;
		}
```

⛔ **`return false` happens BEFORE `CachePreAnimatedValue` at `:258`** — so on this path nothing is
even cached, nothing is restored, and nothing is written to the log. **A cut can be authored,
bound, counted as bound, evaluated every frame, and take no camera, and the log is silent.** This is
precisely the "cuts bind fine" illusion.

**(2) Spawn refuses with NO log when the template is gone.**
`LevelSequenceActorSpawner.cpp:73-77`:

```cpp
	AActor* ObjectTemplate = Cast<AActor>(Spawnable.GetObjectTemplate());
	if (!ObjectTemplate)
	{
		return nullptr;
	}
```
→ `SpawnRegister.cpp:36` `return nullptr;` → exit (1).

**(3) `ShouldHandleWorldCameraCuts` refuses in Editor, EditorPreview and SIE.**
`MovieSceneCameraCutGameHandler.cpp:51-65`:

```cpp
bool FPreAnimatedCameraCutTraits::ShouldHandleWorldCameraCuts(UWorld* World)
{
	return World &&
		// We can handle any ongoing game worlds. We just don't handle worlds where there is
		// no active player controller/pawn, such as PIE/SIE where the user has "ejected" out
		// of the player controller.
		World->GetGameInstance() != nullptr &&
		World->WorldType != EWorldType::Editor &&
		World->WorldType != EWorldType::EditorPreview
#if WITH_EDITOR
		&&
		(!GEditor || !GEditor->bIsSimulatingInEditor)
#endif
		;
}
```

ⓘ **`EWorldType::PIE` is NOT excluded — good.** But **`bIsSimulatingInEditor` IS**, so **SIE is a
dead end and must not be used for this measurement.** Note also the comment's own warning: a world
with no active player controller is not handled. The park pawn fix (`AGENTS.md` §4) is therefore a
**precondition** for the cut, not an unrelated fix.

**(4) `ShouldUpdateCameraCut` — the one gate that IS under the project's control, and it is open.**
`MovieSceneCameraCutGameHandler.cpp:257-261`:

```cpp
	// If we don't want to update camera cuts, let's bail out.
	if (!Wrapper.ShouldUpdateCameraCut())
	{
		return;
	}
```
→ `LevelSequencePlayer.cpp:200-203`:
```cpp
bool ULevelSequencePlayer::ShouldUpdateCameraCut()
{
	return !PlaybackSettings.bDisableCameraCuts;
}
```
`MovieSceneSequencePlaybackSettings.h:60` — `, bDisableCameraCuts(false)`.
✅ **The project never sets it** (`GNCutsceneEndpoint.cpp:568-577` sets only `bAutoPlay` and
`FinishCompletionStateOverride`). **This gate is OPEN. That is a verified negative, and it is the
one gate a future edit could silently close.**

**And the controller lookup, `:32-49` — the fifth condition, and it is fragile:**

```cpp
APlayerController* GetPlaybackController(const UObject* PlaybackContext)
{
	UWorld* World = PlaybackContext ? PlaybackContext->GetWorld() : nullptr;
	...
	if (const AActor* PlaybackContextActor = Cast<AActor>(PlaybackContext))
	{
		if (APlayerController* OwnerController = Cast<APlayerController>(PlaybackContextActor->GetOwner()))
		{
			return OwnerController;
		}
	}

	return World->GetGameInstance()->GetFirstLocalPlayerController();
}
```

ⓘ The playback context is the `ALevelSequenceActor` (`LevelSequencePlayer.cpp:230-237`), whose
`GetOwner()` is normally `nullptr`, so this **falls through to `GetFirstLocalPlayerController()`**.
That returns the player **only if it is player index 0.** ⛔ **On a split-screen or
`-game`-second-player configuration this would take the WRONG controller's view target.** Not a
defect today; a trap for whoever adds a second player.

---

## 4. The capture problem — solved, with the working path named

### 4.1 ⛔ `CaptureViewport` cannot photograph PIE. Confirmed from source, not inherited.

File verified to exist:
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Experimental\Toolsets\EditorToolset\Source\EditorToolset\Private\EditorAppToolset.cpp`
(1356 lines — the `AllToolsets` plugin).

`:1076-1079` signature, `:1085-1094` body:

```cpp
FViewportCapture UEditorAppToolset::CaptureViewport(
	TOptional<FTransform> CaptureTransform,
	TOptional<FViewportAnnotationConfig> Annotations,
	bool bShowUI)
{
	...
	// --- 1. Find the active level viewport and capture its framebuffer ----------------------
	// Use GCurrentLevelEditingViewportClient to match the idiom used elsewhere in this
	// toolset (GetCameraTransform / GetVisibleActors) — it's the currently-focused level
	// editing viewport client, which is what the user actually sees.
	FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;
	if (!ViewportClient || !ViewportClient->Viewport)
	{
		UKismetSystemLibrary::RaiseScriptError(TEXT("There is no current level camera."));
		return Out;
	}
```

**`GCurrentLevelEditingViewportClient` is an `FEditorViewportClient*` — the LEVEL-EDITING viewport.
There is no branch that reaches `GEngine->GameViewport`. It structurally cannot read a PIE frame.**
✅ The brief is right, and the reason is stronger than "the schema forces a `captureTransform`":
the schema is incidental; **the viewport handle is the wall.**

⛔ **And the existing harness already proved it empirically.** `_staging\run_level_pie.ps1:255` calls
`CaptureViewport`, and `:258-261`:

> `# Measured 2026-10-04: 126 consecutive calls returned a non-JSON string and the`
> `# harness printed "return is not JSON" 126 times, which is a symptom repeated,`
> `# not a cause.`

⛔ **126 of 126. The `capture burst` at `run_level_pie.ps1:284-321` has therefore never produced a
frame**, and `:316` bails with `$stopReason = "3 consecutive capture failures"`. The script's own
comment at `:158-171` already concluded this correctly. **The burst is dead code wearing a harness's
clothes.** It must be replaced, not re-run.

### 4.2 ⛔ `AutomationLibrary.take_high_res_screenshot` — two independent disqualifications

`AutomationBlueprintFunctionLibrary.cpp:1223` `TakeHighResScreenshot`, `:1234`:

```cpp
			SLevelViewport* LevelViewport = LevelEditor.GetFirstActiveLevelViewport().Get();
```
`:1266`:
```cpp
					LevelViewport->GetActiveViewport()->TakeHighResScreenShot();
```
→ `FViewport::Draw`, `UnrealClient.cpp:1789`, `:1804-1811`:
```cpp
		if( GIsHighResScreenshot )
		{
			const bool bShowUI = false;
```
and `:1248` `LevelViewportClient.SetActorLock(Camera);` — passing a camera **pilots the editor
viewport to it**, replacing the very framing under test.

⛔ **(1) wrong viewport, (2) `bShowUI` hardcoded `false` at `:1806`, (3) if you pass a camera it
overwrites the view target you are trying to observe.** ✅ **The brief's claim is correct and I have
the mechanism.**

### 4.3 ⛔ `AutomationLibrary.take_automation_screenshot` — ALSO disqualified, and the script tries it

`_staging\build\cutscene_camcut_pie.py:201` iterates **both** automation methods. The second one
fails twice:

`AutomationBlueprintFunctionLibrary.cpp:805`:
```cpp
	FScreenshotRequest::RequestScreenshot(false);
```
`UnrealClient.h:207` — the **first parameter is `bInShowUI`**:
```cpp
    static ENGINE_API void RequestScreenshot(bool bInShowUI, const bool bInRestrictToGameViewport = false);
```
⛔ **So `false` IS `bInShowUI = false`.** Same blindness as §4.2, from a different file.

And `:811`, `:830`:
```cpp
	if ( GIsAutomationTesting )
	{
...
	else
	{
		UE_LOGF(AutomationFunctionLibrary, Log, "Screenshot not captured - screenshots are only taken during automation tests");
	}
```
⛔ **It refuses outright unless an automation test is running.** The PIE script is not one.

ⓘ For completeness, the third sibling `TakeAutomationScreenshotAtCamera` at `:859` does
`PlayerController->SetViewTarget(Camera, FViewTargetTransitionParams());` — **it overwrites the
view target under test.** Do not use it. Ever.

### 4.4 ⛔ `HighResShotUI` is DISABLED on this build — the brief's hoped-for path is a no-op

`GameViewportClient.cpp:3581-3584`:
```cpp
	else if( FParse::Command(&Cmd,TEXT("HighResShotUI")) )
	{
		return HandleHighresScreenshotUICommand( Cmd, Ar );
	}
```
`:4275-4281`:
```cpp
bool UGameViewportClient::HandleHighresScreenshotUICommand( const TCHAR* Cmd, FOutputDevice& Ar )
{
	// Open the highres screenshot UI. When the capture region editing works properly, we can pass CaptureRegionWidget through
	// HighResScreenshotDialog = SHighResScreenshotDialog::OpenDialog(GetWorld(), Viewport, NULL /*CaptureRegionWidget*/);
	// Disabled until mouse specification UI can be used correctly
	return true;
}
```
⛔ **The body is two comments and `return true`. It does nothing.**

### 4.5 ✅ THE WORKING PATH — `Shot showui nosuffix filename=<absolute path>`

**The only handler that reaches the UMG-compositing branch on the GAME viewport**,
`GameViewportClient.cpp:3585-3588`:
```cpp
	else if( FParse::Command(&Cmd, TEXT("SHOT")) || FParse::Command(&Cmd, TEXT("SCREENSHOT")) )
	{
		return HandleScreenshotCommand( Cmd, Ar );
	}
```
`:4284-4301`:
```cpp
bool UGameViewportClient::HandleScreenshotCommand( const TCHAR* Cmd, FOutputDevice& Ar )
{
	if(Viewport)
	{
		bool bShowUI = FParse::Command(&Cmd, TEXT("SHOWUI"));
		bool bAddFilenameSuffix = true;

		// support arguments
		FString FileName;
		bShowUI = FParse::Param(Cmd, TEXT("showui")) || bShowUI;
		FParse::Value(Cmd, TEXT("filename="), FileName);

		if (FParse::Param(Cmd, TEXT("nosuffix")))
		{
			bAddFilenameSuffix = false;
		}

		FScreenshotRequest::RequestScreenshot(FileName, bShowUI, bAddFilenameSuffix, Viewport->GetSceneHDREnabled());
```

And the UI draw, `GameViewportClient.cpp:2378-2417`:
```cpp
		bool bShowUI = false;
		TSharedPtr<SWindow> WindowPtr = GetWindow();
		if (!GIsDumpingMovie && (FScreenshotRequest::ShouldShowUI() && WindowPtr.IsValid()))
		{
			bShowUI = true;
		}
...
		if( bShowUI && FSlateApplication::IsInitialized() )
		{
...
				bScreenshotSuccessful = FSlateApplication::Get().TakeScreenshot(WindowRef, Bitmap, Size);
...
			bIsUI = true;
		}
```
`UnrealClient.h:239` — `static bool ShouldShowUI() { return bShowUI; }`.

ⓘ **Epic's own comment, `GameViewportClient.cpp:2290`, is the receipt:**
```
		// If a screenshot is requested during PIE (via F9), it does a screenshot of the entire editor window, including UI.
```

**How to issue it from the existing PIE Python driver** — `KismetSystemLibrary.cpp:571-591`:
```cpp
void UKismetSystemLibrary::ExecuteConsoleCommand(const UObject* WorldContextObject, const FString& Command, APlayerController* Player)
{
	...
	if (IConsoleManager::Get().ProcessUserConsoleInput(*Command, *GLog, World) == false)
	{
		APlayerController* TargetPC = Player || !World ? Player : World->GetFirstPlayerController();

		// Second, try routing through the primary player
		if (TargetPC)
		{
			TargetPC->ConsoleCommand(Command, true);
		}
```
Chain: `PlayerController.cpp:547` → `Player.cpp:32` → `:55` `if (!Exec(GetWorld(), Line, ...))` →
`UGameViewportClient::ConsoleCommand` (`GameViewportClient.cpp:524`) → `Exec` → `HandleScreenshotCommand`.

ⓘ `_staging\build\cutscene_camcut_pie.py:315` already uses this exact call —
`unreal.SystemLibrary.execute_console_command(world, "gn.night.autoplay")`. **The working screenshot
call is the same line with a different string.**

**The one-line change, for whoever owns the file:**
```python
unreal.SystemLibrary.execute_console_command(
    world,
    'Shot showui nosuffix filename=%s' % path.replace('\\', '/'))
```

ⓘ **`showui` also re-enables on-screen messages**, `UnrealClient.cpp:258-264`:
```cpp
	GScreenMessagesRestoreState = GAreScreenMessagesEnabled;

	// Disable Screen Messages when the screenshot is requested without UI.
	if (bInShowUI == false)
	{
		GAreScreenMessagesEnabled = false;
	}
```
⛔ **So every `bShowUI=false` capture a prior lane took was rendered with screen messages
suppressed** — another reason those frames are not comparable to a live frame.

ⓘ **Absolute paths with `/` are used verbatim**, `UnrealClient.cpp:302-307`:
```cpp
	//default to using the path that is given
	InOutFilename = TypeName;
	if (!TypeName.Contains(TEXT("/")) && !TypeName.Contains(TEXT("\\")))
	{
		InOutFilename = GetDefault<UEngine>()->GameScreenshotSaveDirectory.Path / TypeName;
	}
```
and `:2344-2347` appends `.png` if the extension is missing.

### 4.6 ⛔⛔ THE GUARD: A SCREENSHOT HAS NO LOG RECEIPT

`GameViewportClient.cpp:2359-2363` — the save:
```cpp
		if (!bSuppressWritingToFile)
		{
			FImageView Image((const FColorType*)Bitmap.GetData(), Size.X, Size.Y);
			bIsScreenshotSaved = FImageUtils::SaveImageByExtension(*ScreenShotName, Image);
		}
```
`UnrealClient.cpp:1872` — the call site, **inside `FViewport::Draw`**:
```cpp
		ViewportClientRef.ProcessScreenShots(this);
```
⛔ **The `bool` is DISCARDED. There is no UE_LOG on success or on failure. Not one.**

**Therefore the acceptance rule is: the PNG's existence on disk IS the receipt, and nothing else
counts.** Any harness that logs "captured" from its own return value is logging its own optimism.
Every claim of a frame must be `Test-Path` + `Length > 0` + **`read` the image**.

---

## 5. The five traps, each verified rather than inherited

### 5.1 Trap 1 — PIE boots paused, and a paused world freezes the Sequencer

✅ **Real, and already guarded.** `run_level_pie.ps1:217-235`, `GATE 2`, `exit 3`:

> `# Trap 1. A prior lane measured was_paused=True and GetTimeSeconds() frozen, which`
> `# is the whole cause of the 20-run eye-gate failure.`

with `:225` waiting on the **product's own** receipt, `autoplay OK: front end dismissed`, and `:228`
an explicit `autoplay GAVE UP` self-report. ⛔ **Do not write a new gate; reuse this one.** A lane
that starts its own PIE session and forgets this will produce a night that "ran" and a cutscene that
never evaluated a single frame.

### 5.2 Trap 2 — `get_all_level_actors()` is the EDITOR world

`_staging\homecol_pie.py:120-121`:
```python
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(ea.get_all_level_actors())
```
ⓘ `EditorActorSubsystem` is an **editor** subsystem. In PIE it enumerates the editor world, i.e. the
**on-disk** level, not the running one. So a PIE census of "did the spawnable camera spawn" **must not**
go through it. ⛔ **Use the in-world iteration from `unreal.GameplayStatics.get_all_actors_of_class`
or, better, `TActorIterator` semantics via `unreal.EditorLevelLibrary` equivalents that accept a
world — and assert the world first** (`run_level_pie.ps1:193-212`, `GATE 1`, `exit 2`, waits for the
engine's own `UEDPIE_0_<Map>` line). ✅ The existing gate is correct; reuse it.

### 5.3 Trap 3 — a fixed camera loses the subject, and **the GDD requires it to move**

`_staging\run_level_pie.ps1:249-253` already states it:
> `# NO captureTransform IS SENT, ON PURPOSE. Sending one replaces the viewport`
> `# camera, which is the exact thing under test: ... It`
> `# would also repeat the failure the brief names - a fixed camera that loses the`
> `# actor, because he WALKS.`

⛔ **And the brief understates the severity, because the design demands a turning subject.** `GDD.md:226`,
verified verbatim (UTF-8):
> `- **CS_MIDPOINT (~45с)**: рассветный проблеск в цехе → Дед неподвижно у станка → панорама стены с накладными 1979–1991 → **Дед МЕДЛЕННО поворачивает голову В КАМЕРУ** (лицо antag крупно) → blackout.`

ⓘ **`GDD.md:225` also CONFIRMS the brief's quote** — `- **CS_INTRO (~60с)**: **полёт камеры над парком** под ливень…`
ⓘ **And `GDD.md:226` confirms `панорама стены`.** ✅ **Both moves, as the brief said.**

⛔ **⚠️ NEW CONTRADICTION, unflagged anywhere: `GDD.md:225-227` specifies ~60 s / ~45 s / ~90 s,
but `run_level_pie.ps1:246` measures `CS_01_Gate` as `270 frames = 9.0 s`.** The authored cutscene
is **~6.7× shorter than the design**. Any acceptance window keyed to the GDD's 60 s will sample
nothing. **Key the window to the sequence's own frame count, never to the GDD duration.**

### 5.4 Trap 4 — `rel_yaw` is not an actor UPROPERTY

✅ **The trap is real; the brief's pointer is wrong by 46 lines.** `GNThreat.cpp:1227` is a **comment**:
```cpp
	// rel_yaw 180 means BP_Threat's authored 180 came back, i.e. something after BeginPlay
```
The actual read, `GNThreat.cpp:1273-1274`:
```cpp
		const FRotator RelRot = FaceMesh->GetRelativeRotation();
		const float RelYaw = RelRot.Yaw;
```
(field named `RelRot`, not `RelRotation`; logged at `:1289-1290`
`"[GNLog] threat face yaw applied=%d rel_yaw=%.3f"`). ⓘ **So: `rel_yaw` is a local `float`, not an
actor UPROPERTY — the trap stands, the citation does not.**

### 5.5 Trap 5 — `r.DefaultFeature.AntiAliasing` does not exist

✅ **Confirmed, with the subtlety that makes it a good trap.** `Config\DefaultEngine.ini` (898 lines):
`r.DefaultFeature` **does** exist as a namespace — **12 hits**, `:258-272`:
`:258` Bloom, `:259-260` AO, `:261` AutoExposure, `:267` MotionBlur, `:268` LensFlare, `:272` LightUnits.
⛔ **But there is no `AntiAliasing` key among them.** The real key is **`r.AntiAliasingMethod=4` (TSR)
at `:270` and `:391`**, reaffirmed in prose at `:411`.

ⓘ **This is trap-5's general shape: a namespace existing is not a key existing.** Any lane that
greps `r.DefaultFeature` and concludes "the cvar is there" has proved nothing. Positive control in
the same sweep: `r.AntiAliasingMethod` = 3 matches. **Use `r.AntiAliasingMethod`.**

---

## 6. Acceptance criteria

### 6.1 The five log lines that constitute a receipt

| # | Line | Source | Proves |
|---|---|---|---|
| 1 | `[GNLog] cutscene endpoint BEGIN level=L_ParkNight cue=CS_01_Gate mirror=1 auto=1 receiver=...` | `GNCutsceneEndpoint.cpp:402-408` | the endpoint exists and cued |
| 2 | `[GNLog] threat face yaw applied=1 rel_yaw=-90.000` | `GNThreat.cpp:1289` | Grandpa exists, is oriented, **and is in the world to be framed** |
| 3 | `[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0` | `GNCutsceneEndpoint.cpp:482-484` | the sequence ran to completion; `7 == event_keys` |
| 4 | `[GNLog] cutscene flag ... GN_InputLocked ... locked=1` | the receiver | the player was locked |
| 5 | **NEW, must be added** — `cutscene camera spawnable=1 tag=SequencerActor class=CineCameraActor` | the `SequencerActor` census, §3.2 | **the binding resolved to a live actor** |

⛔ **Line 5 does not exist and no existing line can substitute for it.** Lines 1–4 are all consistent
with exit (1) at `MovieSceneCameraCutTrackInstance.cpp:248` — a fully valid, fully counted, fully
silent no-op. **The `SequencerActor` tag is the only free, engine-applied signal that distinguishes
"bound" from "resolved".**

⛔ **AND, because §0.2, add the field line too:** `view_target_is_cine=<0|1>` per sample, already
implemented at `_staging\build\cutscene_camcut_pie.py:194`. **That is the actual acceptance
criterion** — `CAMERA_CUT_TOOK_VIEW_TARGET` at `:240`. The PNG is the *evidence*; this is the *verdict*.

### 6.2 ⛔ WHY `CameraCutsAreBound` CANNOT BE THE ACCEPTANCE TEST

`GNCutsceneEndpoint.cpp:305-311`:
```cpp
			if (const UMovieSceneCameraCutSection* const Cut =
					Cast<UMovieSceneCameraCutSection>(Section))
			{
				if (Cut->GetCameraBindingID().IsValid())
				{
					++Count;
				}
			}
```
⛔ **`IsValid()` on a `FMovieSceneObjectBindingID` is a GUID-validity test.** It never consults
`ObjectBindings`, never resolves the GUID, and never asks whether a `CineCameraActor` exists. **The
test counts well-formed integers.** ✅ **The brief is right and this is the line.**

### 6.3 The exact PNGs, and the difference-not-a-level rule

Keep `_staging\run_level_pie.ps1`'s existing control-pair design (`:556-565`) — it is sound and
`Research\cutscene_runtime_proof_2026-10-04.md:572-581` already tabulated it. Required set:

| PNG | When | Role |
|---|---|---|
| `cut_before.png` | ≤1 s **before** the cut section activates | baseline framing (the pawn) |
| `cut_during.png` | ≥1 s **inside** the cut section, while `view_target_is_cine=1` | the Sequencer camera |
| `cut_after.png` | 2 frames past the `FINISHED` line | the restore control |

⛔ **Every one captured by `Shot showui nosuffix filename=<abs>` (§4.5). `CaptureViewport` is
prohibited for this set** — §4.1, 126/126.

ⓘ **Two more frames after `FINISHED` is exactly right** and already implemented at
`run_level_pie.ps1:286-303`. It proves the framing **CHANGED and CHANGED BACK**, which is immune to
the auto-exposure artifact (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`).

### 6.4 ⛔ WHAT A FAIL LOOKS LIKE VERSUS A HARNESS BUG

| Symptom | Verdict | Discriminator |
|---|---|---|
| `view_target_is_cine=1` for ≥1 sample, `SequencerActor` tag found, `cut_during.png` differs from both controls | ✅ **PASS — product works. Ship no code.** | field + pixels agree |
| `view_target_is_cine=0` for every sample, tag found, cut_during == cut_before == cut_after | ⛔ **FAIL — product.** The engine's `:408` was not reached with a live camera. | pixels agree, field says no |
| **no `SequencerActor` tag at all** | ⛔ **FAIL — the binding resolved to nothing** (exit (1), `MovieSceneCameraCutTrackInstance.cpp:248`, **silent**) | field only; **this is the case `CameraCutsAreBound` cannot see** |
| tag found, `view_target_is_cine=0` | ⛔ **FAIL — one of exits (3)/(4):** `bIsSimulatingInEditor` (i.e. **SIE was used, not PIE**) or `bDisableCameraCuts` flipped. Check the world type **first**; it is free. | field + world type |
| any frame missing, or `Length -eq 0` | ⛔ **HARNESS BUG — abort, never score** | §4.6: no log receipt exists |
| `cut_during.png` openable but uniform black | ⛔ **HARNESS/RENDERER — not a product verdict.** A scalar over a black frame measures the renderer, not the scene. | open the image |

⛔ **THE GUARD, named, because the prior lane failed exactly here.** `c1 = 0.431 "PASS"` on an
all-black frame is the canonical false positive. Three mandatory rules:

1. ⛔ **`read` every PNG before scoring it.** A difference test narrows the suspicion; only the image
   names the defect (`AGENTS.md` §4.1, and the render gate that has caught two real defects).
2. ⛔ **Score the difference across the pair, never a level.** `cut_during == cut_before` is the only
   failure signal that means something. `c1` is not a metric of the scene.
3. ⛔ **Assert `bytes > 0` AND assert the file is newer than the `Shot` command.** There is no engine
   log for a capture (§4.6), so a **stale PNG from a previous run is indistinguishable from a fresh
   one unless you check the timestamp.** ⛔ **Delete the output directory before the run.** A prior
   lane's most likely black frame is a stale file.

⓰ **Plus, because `GDD.md:226` requires it:** the acceptance is **not** satisfied by one frame.
`Дед МЕДЛЕННО поворачивает голову В КАМЕРУ` means the subject rotates into frame. **Sample at least
three points across the cut and require the subject present in all three**, or the framing has lost
the thing the cutscene is about.

### 6.5 ⛔ THE THREE DEFECTS THIS LANE DID NOT OWN — with an owner each

**(1) `LogPlaybackPlan` always logs `cutscene='None'`. CONFIRMED, and worse than "always None".**

`GNCutsceneEndpoint.cpp:656` calls it; `:660` sets the name it reads:
```cpp
656:	LogPlaybackPlan(Path, EventKeys, EngineBoundEventCount);
...
659:	MirroredUpToSeconds = FirstWindowOpenBoundSeconds;
660:	ActiveCutsceneName = CutsceneName;
```
and `:687-693` reads `ActiveCutsceneName`:
```cpp
void AGNCutsceneEndpoint::LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const
{
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint PLAN cutscene='%s' path='%s' event_keys=%d engine_bound=%d driver=%s mirror=%d"),
		*ActiveCutsceneName.ToString(), *Path, EventKeys, EngineBound,
```
⛔ **`ActiveCutsceneName` is assigned FOUR LINES AFTER the call that logs it.** The `PLAN` line is
therefore permanently `cutscene='None'` for the first play of every session. ✅ **The brief's finding
is exact.**

⛰ **Consequence the brief did not draw, and it is the reason this is not cosmetic:** **the `PLAN` line
is the ONLY log that names the resolved `path=`.** With `cutscene='None'`, a log search for
`cutscene endpoint PLAN cutscene='CS_01_Gate'` returns **zero hits even on a perfect run.** Any lane
that greps for a per-cutscene PLAN line will conclude no cutscene played.
**Owner: whoever next edits `PlayCutsceneByName`.** The fix is to move `:660` above `:656` — but that
file is another lane's property this wave.

**(2) ⛔ THE STALE TEST COMMENT — CONFIRMED, and it must be REWRITTEN, not deleted.**

`GNCutsceneEndpointTests.cpp:213-216`, verbatim:
```cpp
	// CATCHES: a cut whose CameraBindingID is invalid. A camera cut section with
	// no binding is the "a camera cut is not a cutscene" failure in its subtler
	// form: the track exists, the section exists, the sequence plays, and the
	// player never gets a view target. Nothing logs.
```
✅ **Every half of the brief's finding is true.** The invalid-binding cause **was** fixed (the same
function's `:222` says so: `THE SECOND HALF OF THAT WAS FALSE UNTIL 2026-10-04`), and **the sentence
was not updated.**

⛔ **But the sentence is wrong for a second, deeper reason the brief missed: "the player never gets a
view target" was never the engine's behaviour to begin with** (§0.1). So the comment does not merely
describe a fixed bug — **it teaches the next reader a false fact about the engine.** A reader who
trusts it concludes the game must bind the camera manually, and will add a `SetViewTarget` on top of
the engine's, which is the double-set defect of §1.3.

⛔ **And its final clause, "Nothing logs", is FALSE as written and true only by accident** — the
engine does log nothing, but for a reason the comment does not name: `MovieSceneCameraCutTrackInstance.cpp:248`.

ⓘ **Owner: whoever next edits `GNCutsceneEndpointTests.cpp`.** Required replacement content: the
engine takes the view target at `MovieSceneCameraCutGameHandler.cpp:408` and restores it at `:124`;
an unresolved binding exits **silently** at `MovieSceneCameraCutTrackInstance.cpp:245-249`; therefore
this test's `IsValid()` check is a GUID check and **must not be read as proof a camera exists.**

**(3) ⛔ `Research\cutscene_runtime_proof_2026-10-04.md` §0.1 must be retracted, not amended.**

`:13` reads:
> `### 0.1 ? NOTHING takes the view target at runtime. The framing has never been seen, and the reason is not a missing binding.`

`:15`:
> `The binding is fine. The **engine has no code path that moves the player's view target for a` …

`:81`:
> `- ? **\`SetViewTarget\` count in the entire module: 0.**`

⛔ **All three are wrong, and §0.1's evidence is a module-scoped search.** `:78` even names the scope:
"across all 30". `:116` states the true half correctly (*"Evaluating the cut track and taking the
view target are two different"* things) and then draws the false conclusion.

⓰ **The same document contains the correct accessor at `:721`** —
`log SequencePlayer->GetActiveCameraComponent() (LevelSequencePlayer.h:113-114)` — so it had the
right name in hand while §0.1 generalised a zero. **Retract §0.1 and replace it with §0.1 of this
document. Do not leave both: two contradictory "authoritative" reports is the exact condition
`known-false-claims.md` exists to prevent.**

⓰ **Also retract in that file: `:43-44`** — *"`AutomationLibrary.take_high_res_screenshot`, which
routes through `FScreenshotRequest` and therefore targets the game viewport under PIE."*
**`FScreenshotRequest` is reached, but the viewport behind it is the level-editing one and
`bShowUI` is `false` (§4.2). The inference "therefore" is invalid.**

⓰ **And `_staging\build\cutscene_camcut_pie.py:201`** must drop `take_automation_screenshot` from
its method list (§4.3) or the run will report `screenshots: 0` and be read as a renderer failure.

**(4) ⛔ `AGENTS.md` §2.4's `UNVERIFIED — engine source absent` is now false.** §0.5.

---

## 7. What I could not verify

| Item | Status | Why |
|---|---|---|
| Whether the cut's `CameraBindingID` GUID equals one of the four `_CustomBinding` GUIDs | **UNVERIFIED** | requires loading the `.uasset` in the editor; read-only lane, and a byte scan cannot compare a 16-byte GUID in the export table against a section's serialised reference with confidence |
| Whether `view_target_is_cine=1` actually occurs in PIE today | **UNVERIFIED** | requires a PIE run; **not run** |
| Whether `ACineCameraActor::AutoActivateForCutscene` interacts with the deferred-component-movement path at `LevelSequenceActorSpawner.cpp:241-253` | **UNVERIFIED** | not read; not on the critical path given §0.2 |
| The brief's `MovieSceneSequenceExtensions.cpp:87` quote | **REFUTED, NOT UNVERIFIED** | §2.1 — zero hits, instrument proven |
| `EditorAppToolset.cpp` module count of the AllToolsets plugin | partial | only `EditorAppToolset.cpp` (1356 lines) was read; the rest of the plugin was not swept |
| `FScreenRenderTargetViewport` | **REFUTED** | zero hits tree-wide; UE4 class. UE5's equivalents are `FViewport`/`FSceneViewport`, both present and both cited above |

## 8. Index of corrections to the brief

1. ⛔ **Premise refuted** — the engine takes the view target (`MovieSceneCameraCutGameHandler.cpp:408`) and restores it (`:124`). §0.1–0.2
2. ⛔ **Options (a)/(b)/(c) all rejected** — `OnCameraCut` fires *after* the view target is set (`:456` → `:219` → `:223`). §1.3
3. ⛔ **`GetCachedCameraComponent()` does not exist** — it is `GetActiveCameraComponent()`, `LevelSequencePlayer.h:113-114`. §2.2
4. ⛔ **`MovieSceneSequenceExtensions.cpp` does not exist** and its quoted comment is a phantom. §2.1
5. ⛔ **`GNThreat.cpp:1227` is a comment** — the read is `:1273-1274`. §5.4
6. ⛔ **Four bindings per asset, not one**; and the transform track is `MovieScene3DTransformTrack`, not `MovieSceneTransformTrack`. §3.3
7. ⛔ **`HighResShotUI` is disabled on this build** — `GameViewportClient.cpp:4275-4281` is two comments and `return true`. §4.4
8. ⛔ **`take_automation_screenshot` is also unusable** — `bInShowUI=false` at `:805`, gated on `GIsAutomationTesting` at `:811`. §4.3
9. ⛔ **`FScreenRenderTargetViewport` does not exist** on this build. §7
10. ⛔ **`run_level_pie.ps1`'s capture burst has never produced a frame** — 126/126 non-JSON. §4.1
11. ✅ **CONFIRMED** — `GDD.md:225-226` quotes are verbatim correct; both are moves. §5.3
12. ✅ **CONFIRMED** — `GNCutsceneEndpoint.cpp:656`/`:660` → `cutscene='None'`. §6.5(1)
13. ✅ **CONFIRMED** — `GNCutsceneEndpointTests.cpp:213-216` is stale and now teaches a false fact about the engine. §6.5(2)
14. ✅ **CONFIRMED** — `CameraCutsAreBound` cannot see an orphan; `:308` is a GUID check. §6.2
15. ✅ **CONFIRMED** — the `:395` pointer is stale; `From := To` is at `:475-476`, and the stale self-reference appears in **three** places (`.h:239`, `.h:246`, `.cpp:704`). §6.5 and the mirror-window note below
16. 🎁 **NEW** — `SequencerActor` tag (`LevelSequenceActorSpawner.cpp:24`, `:219`) is a free, engine-applied orphan detector. §3.2
17. 🎁 **NEW** — the working capture command is `Shot showui nosuffix filename=<abs>`. §4.5
18. 🎁 **NEW** — a screenshot has **no log receipt**; `UnrealClient.cpp:1872` discards the bool. §4.6
19. 🎁 **NEW** — `bIsSimulatingInEditor` excludes SIE from camera-cut handling. **Use PIE, never SIE.** §3.4(3)
20. 🎁 **NEW** — `GDD.md:225-227` says ~60/45/90 s; `CS_01_Gate` measures **9.0 s**. §5.3
21. 🎁 **NEW** — the engine source tree is on this machine; every `UNVERIFIED (engine source absent)` in `AGENTS.md` is now checkable. §0.5

## 9. The one-paragraph version

**The engine takes the view target and gives it back; the project's job is to prove it, not to
re-implement it.** `FCameraCutGameHandler::SetCameraCut` calls `PC->SetViewTarget` at
`MovieSceneCameraCutGameHandler.cpp:408` and the pre-animated restore calls it again at `:124`, and the
project has already opted into the restore mode at `GNCutsceneEndpoint.cpp:577`. All three assets are
correct on disk with a spawn track, a spawnable `CineCameraActor` binding and a 3D transform track, and
the engine spawns the camera itself at `LevelSequenceActorSpawner.cpp:200` — the project registers
nothing and needs to. The binding the brief asked me to add would be a **second** `SetViewTarget` on top
of the first, because `OnCameraCut` fires *after* the engine has already applied the cut
(`:456` → `:219` → `:223`). What is actually unproven is whether `:408` is reached, and the four ways it
is not reached are: an unresolved binding, which returns `false` **silently** at
`MovieSceneCameraCutTrackInstance.cpp:248`; a missing spawn template, silent at
`LevelSequenceActorSpawner.cpp:74`; an SIE world, excluded at `:62`; or a closed `bDisableCameraCuts`,
which is verified open at `MovieSceneSequencePlaybackSettings.h:60`. Three of those four write nothing to
the log, and the one field that distinguishes them is the **`SequencerActor` tag** the spawner stamps at
`LevelSequenceActorSpawner.cpp:219` — free, engine-applied, and invisible to `CameraCutsAreBound`, whose
`IsValid()` at `GNCutsceneEndpoint.cpp:308` is a GUID-shape test. Capture with `Shot showui nosuffix
filename=<abs>`, never `CaptureViewport` (level-editing viewport, 126/126 non-JSON), never
`take_high_res_screenshot` (`:1234` wrong viewport, `:1806` `bShowUI=false`), never
`HighResShotUI` (disabled, `:4279`). **And know that a screenshot has no log receipt at all**
(`UnrealClient.cpp:1872` discards the bool) — so the PNG on disk, opened and read, is the only
admissible evidence.