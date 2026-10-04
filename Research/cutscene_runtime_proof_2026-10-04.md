# Cutscene runtime proof — 2026-10-04

**Lane:** READ-ONLY analysis. No build, no test run, no editor, no `.uasset`/`.umap` touched, no
commit. One new file written: this one.

Every line number below was re-derived by a command run in this session. Where a pointer was
inherited from a brief and did not survive, it is recorded as a correction, not quietly dropped.

---

## 0. THE TWO HEADLINE ANSWERS

### 0.1 ⛔ NOTHING takes the view target at runtime. The framing has never been seen, and the reason is not a missing binding.

The binding is fine. The **engine has no code path that moves the player's view target for a
runtime camera cut in UE 5.8, and this project never adds one.**

The full chain, each link verified on disk:

**Link 1 — the cut track evaluates and asks the playback client to react.**

`MovieSceneTracks\Public\Evaluation\CameraCutPlaybackCapability.h:39-40`

```cpp
	/** Called when a camera cut has happened */
	virtual void OnCameraCutUpdated(const FOnCameraCutUpdatedParams& Params) {}
```

The parameter struct carries the resolved camera at `:16-21`:

```cpp
	struct FOnCameraCutUpdatedParams
	{
		AActor* ViewTarget = nullptr;
		UCameraComponent* ViewTargetCamera = nullptr;
		bool bIsJumpCut = true;
	};
```

**Link 2 — `ULevelSequencePlayer` is the capability implementation, and it does not touch the controller.**

`Engine\Source\Runtime\LevelSequence\Private\LevelSequencePlayer.cpp:217-225` (file verified
present, 413 lines):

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

It caches the camera component and broadcasts a delegate. That is all. There is no
`SetViewTarget`, no `APlayerController` call, no possession check.

**Link 3 — the delegate is declared for the CALLER to bind, and nobody binds it.**

`LevelSequencePlayer.h:108-110`

```cpp
	/** Event triggered when there is a camera cut */
	UPROPERTY(BlueprintAssignable, Category="Sequencer|Player")
	FOnLevelSequencePlayerCameraCutEvent OnCameraCut;
```

`BlueprintAssignable` on a player-side delegate. The engine exposes the event and waits for the
game to handle it.

**Link 4 — the whole `LevelSequence` runtime module never binds it.**

- Files enumerated: 30 (`AnimSequenceLevelSequenceLink.cpp`, `LevelSequenceActor.cpp`,
  `LevelSequencePlayer.cpp`, `LevelSequenceSpawnRegister.cpp`, … `LevelSequence.h`,
  `LevelSequencePlayer.h`).
- Grep for `SetViewTarget|OnCameraCut` across all 30: **the only hits are the four lines quoted
  above in `LevelSequencePlayer.cpp:217/221/223` and the two declarations in
  `LevelSequencePlayer.h:110/141`.**
- ⛔ **`SetViewTarget` count in the entire module: 0.**
- **Instrument proven first:** grep for `LevelSequenceActor` over the same 30 files returns
  **101** hits. The zero is a real zero, not a broken search. `LevelSequenceActor.cpp` was in
  the scanned set — the agent that previously reported "cannot find the file" never had that
  problem.

**Link 5 — and the project never binds it either.**

Grep for `SetViewTarget|OnCameraCut|CachedCameraComponent` across every `.cpp/.h/.inl` in
`E:\GNight\Source`:

- `OnCameraCut` as a **runtime** symbol: **0 hits.** Every occurrence is a test name
  (`GNCutsceneEndpointTests.cpp:207-208`, `FGNCutsceneCameraCutsAreBound`), a comment, or the
  endpoint's own `CountCameraCutSections` / `CountBoundCameraCuts` counters.
- `SetViewTarget`: **2 hits, both in `GNShotDirector.cpp` — `:343` (`PC->SetViewTarget(this);`)
  and `:559` (`PC->SetViewTarget(Target);`)** — and `AGNShotDirectorActor::PlayCutscene` has zero
  callers, so that is a separate, unwired shot-list system.
- **Instrument proven first:** grep for `cutscene` (case-insensitive) over the same tree returns
  **587** hits.

**Conclusion.** `AGNCutsceneEndpoint` creates the player, calls `Play()`, the cut track evaluates,
the `CineCameraActor` spawns and is animated — and the player's view stays on the pawn for the
entire cutscene. The camera never goes anywhere.

⛔ **The one comment that misleads the next reader, quoted exactly:**

`GNCutsceneEndpoint.cpp:663-665`

```cpp
	// MovieSceneSequencePlayer.h:192-193. The camera cut track evaluates from
	// here, which is the FIRST thing that has ever made it evaluate.
	Player->Play();
```

Every clause of that comment is true. The inference a reader will draw from it — *so the camera
works now* — is false. **Evaluating the cut track and taking the view target are two different
events, and only the first one happens.**

ⓘ **And the test's own comment already names this exact failure, four months before it was
measured.** `GNCutsceneEndpointTests.cpp:213-216`:

```cpp
	// CATCHES: a cut whose CameraBindingID is invalid. A camera cut section with
	// no binding is the "a camera cut is not a cutscene" failure in its subtler
	// form: the track exists, the section exists, the sequence plays, and the
	// player never gets a view target. Nothing logs.
```

"the player never gets a view target. Nothing logs." **The test fixed the *invalid-binding* cause
of that sentence. The sentence itself is still true, for a different reason, with a perfectly
valid binding.** `CameraCutsAreBound` is green and cannot see this, because it counts fields
(`GetCameraBindingID().IsValid()`), not the screen.

**Is possession required?** ⛔ **The question does not arise**, and that is the finding. No code
path in the engine or the project ever reads `GetPlayerController`, `Possess`, or
`GetPawn` in order to decide whether to take a view target — there is nothing to gate. The
nearest thing is `GrandpaNightGameMode.cpp:1914-1924`, `PlayJumpscareCameraAction()`, which is a
**different system**: it grabs `UGameplayStatics::GetPlayerController(this, 0)`, refuses loudly
if null, and rotates the **player's own camera** with `PC->SetControlRotation(...)` at `:1956`.
⛔ **So the jumpscare framing works today — on the pawn camera — while the Sequencer framing does
not work at all.** Two cameras, one live, and the live one is the one nobody is looking for.

**The fix, for whoever takes it** (not in this lane's scope): bind `SequencePlayer`'s
`OnCameraCut` delegate to a handler that calls `PC->SetViewTargetWithBlend(...)` on the resolved
camera component's owner, and unbind/clear on `StopCutscene()` (`GNCutsceneEndpoint.cpp:670-685`)
and on `EndPlay` (`:489-504`) so the pawn camera is restored. That is ~10 lines and it is the
single highest-value change in this whole area.

---

### 0.2 ✅ NO orphan bindings remain. Verified on disk, before and after, with a fresh process.

The brief's premise was right and the fix landed. Two independent measurements on disk:

**BEFORE the purge** — `_staging\build\camcut_keys.json` (08:09:05), method at its last line:
`"method": "per-channel key counts read from the saved asset"`. For **all three** assets
`"binding_count": 2`, and **both** bindings carry a full transform track:

```json
          "binding": "4DD1CF9746663D0446556E88948597D6",
          "binding_name": "CS_01_Gate_Cam",
          "channel_key_counts": { "Location.X": 4, ... "Rotation.Z": 4 },
          "distinct_frames": [ 0, 90, 180, 269 ],
          "total_keys": 24,
```

Two spawnables, same display name, same 24 keys at the same four frames, **one** camera cut
pointing at one of them → **1 orphan per asset**, each spawning a `CineCameraActor` that no cut
selects.

⛔ **CORRECTION to the brief: it was ONE orphan per asset, not three.** The script's own record
says so — `author_cutscenes.py:1515-1517`:

```python
    #   binding_count=2, BOTH named "CS_01_Gate_Cam", BOTH carrying a
    #   MovieSceneSpawnTrack + a MovieScene3DTransformTrack with the SAME 24 keys at the SAME
    #   four frames -- and exactly ONE camera cut, pointing at one of them.
```

and the accumulation trail at `:1510-1511` is `0 -> 1` (wave24b, 29.09) then `1 -> 2` (this run).
The `0→1→2→3` reading in the brief does not match any recorded run.

**AFTER the purge** — `_staging\build\camcut_readback2.json` (08:26:23), method at `:163`:

```json
  "method": "root tracks via LevelSequence.get_tracks() PLUS binding-attached tracks via binding.get_tracks(); no byte scan"
```

| Asset | `binding_count` | `binding_guids` | `bound_cuts` | `counted_cuts` | `cuts_resolve_to_a_binding` | `camera_is_animated` |
|---|---|---|---|---|---|---|
| `CS_01_Gate` | **1** | `CD076DEF497B800D1290418E87138FD1` | 1 | 1 | true | true |
| `CS_02_Factory` | **1** | `2CBBB0B74C10E4BBB457EFAE37C5DE63` | 1 | 1 | true | true |
| `CS_03_Dawn` | **1** | `B5283F564BD307B927E630812EF69244` | 1 | 1 | true | true |

Exactly **one** binding each, and the single cut's `guid` is **byte-identical** to the single
binding's GUID in all three assets (`:15` vs `:6`; `:68` vs `:59`; `:121` vs `:112`). Tracks per
asset: `MovieSceneEventTrack` ×1 and `MovieSceneCameraCutTrack` ×1 at sequence level, plus
`MovieSceneSpawnTrack` ×1 and `MovieScene3DTransformTrack` ×1 **on the binding** — so the
transform track is driving the spawnable camera, which is the correct route for a spawnable.

**This is a genuinely fresh process reading the saved asset, not a re-read of a live session:**

- `_staging\camcut_readback_cmd.log:1` → `Log file open, 10/04/26 08:26:14`
- `_staging\camcut_readback_cmd.log:33` → `commandline="" E:\GNight\NightWithGrandpa.uproject -ExecutePythonScript=E:\GNight\_staging\build\camcut_readback2.py -unattended -nopause -nosplash -nullrhi -log -abslog=...`
- Asset mtimes: all three `04.10.2026 8:20:48` — **5 min 35 s before the reader started.**
- The pre-purge `camcut_keys.json` is 08:09:05, i.e. **before** the save. So the two measurements
  straddle the fix and cannot both be describing the same bytes.

ⓘ The GUIDs differ between the two files (`4DD1CF97…` before, `CD076DEF…` after). That is
expected and is itself evidence: the purge **deleted** the old bindings and a **new** spawnable
was minted, rather than the old one being reused. That matches `author_cutscenes.py:1531-1535`:
*"THE FIX IS TO PURGE, NOT TO REUSE."*

**The idempotency fix is in the source**, at `_staging\build\author_cutscenes.py:1536`, called
before the new binding is created:

```python
    removed = _purge_camera_bindings(seq)
```

and `_purge_camera_bindings` at `:1400`, identifying a camera binding by its **object template**
(`:1451`: `if isinstance(tmpl, U.CineCameraActor):`) and removing it with
`b.remove()` (`:1460`) — chosen over `remove_binding` because, per `:1412-1417`,
`MovieSceneSequenceExtensions.remove_binding(binding, seq)` **does not exist** on this build
(87 members enumerated, absent; the call raised `AttributeError` on all three assets, and that
first failed purge is exactly how the second orphan got created). It is **not silent if it cannot
check** — `:1428-1439` returns `-1` and the caller warns, because *"I could not check for orphans"
and "there are none" are the same sentence.*

### 0.3 ⛔ Can `CameraCutsAreBound` see an orphan? **No — and this is structural, not a gap in the test.**

`GNCutsceneEndpoint::CountBoundCameraCuts`, `GNCutsceneEndpoint.cpp:283-316`:

```cpp
	TArray<const UMovieSceneCameraCutTrack*> CutTracks;
	GatherCameraCutTracks(Scene, CutTracks);
	...
		for (UMovieSceneSection* const Section : CutTrack->GetAllSections())
		{
			if (const UMovieSceneCameraCutSection* const Cut =
					Cast<UMovieSceneCameraCutSection>(Section))
			{
				if (Cut->GetCameraBindingID().IsValid())
```

It walks **sections of the camera cut track** and asks whether each section's GUID is valid. It
**never enumerates bindings.** `CountCameraCutSections` (`:258-281`) is the same shape. Therefore:

- an asset with 1 cut and **3** camera bindings scores `bound=1 sections=1` → **green**.
- the test's own aggregate guard (`GNCutsceneEndpointTests.cpp:410-414`,
  `TotalSections > 0`) is equally blind.

ⓘ The script already says this, `:1527-1529`:

```python
    # It is invisible to the acceptance test as well, which is the more uncomfortable half:
    # CameraCutsAreBound counts ROOT tracks (GNCutsceneEndpoint.cpp:189), so an extra binding
    # cannot make it red. Only a fresh process that enumerates binding.get_tracks() sees it.
```

⚠️ **One correction inside that comment:** `GNCutsceneEndpoint.cpp:189` is a comment line
(`//                              and NEVER touches Tracks[]`), not the counter. The accurate
pointer is `:283-316`. The *conclusion* is right; the citation is to the wrong line.

**How to prove an orphan cannot be back, in one command** — the receipt is `binding_count` plus
the GUID equality, from a fresh process. Re-run `_staging\build\camcut_readback2.py` and require,
per asset, all four of: `binding_count == 1`; `len(binding_guids) == 1`;
`cuts[0].guid == binding_guids[0]`; `cuts_resolve_to_a_binding == true`. ⛔ A byte scan cannot do
this — `author_cutscenes.py:1513` and `GNCutsceneEndpoint.cpp:216` both record that a package's
NAME TABLE retains every name ever referenced, which is what produced the old phantom
`bindings=1` / `binding_count 0` readings.

---

## 1. Where the camera actually goes at runtime

### 1.1 How the sequence player is created

`GrandpaNightGameMode.cpp:1870` `AGrandpaNightGameMode::SpawnCutsceneEndpoint()`, called from
`BeginPlay` at `:259`. It iterates for an existing endpoint (`:1875-1884`, logging `REUSED` so a
second one cannot double-speak), then spawns one at identity:

```cpp
	AGNCutsceneEndpoint* const Spawned =
		World->SpawnActor<AGNCutsceneEndpoint>(
			AGNCutsceneEndpoint::StaticClass(),
			FTransform::Identity);
```
(`:1897-1900`)

**No transform, no camera, no view target is set here.** The endpoint is a plain actor whose only
job is timing.

### 1.2 `bAutoPlay` is explicitly OFF, and `Play()` is called manually — correctly

`GNCutsceneEndpoint.cpp:568-577`:

```cpp
	FMovieSceneSequencePlaybackSettings Settings;
	// bAutoPlay is a uint32 : 1 at MovieSceneSequencePlaybackSettings.h:69-70.
	// There is NO AutoPlayMethod on this struct in 5.8 - do not write one.
	Settings.bAutoPlay = false;
	...
	Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;
```

Creation, `:581-583` — the engine spawns the `ALevelSequenceActor` and hands it back:

```cpp
	ALevelSequenceActor* OutActor = nullptr;
	ULevelSequencePlayer* const Player =
		ULevelSequencePlayer::CreateLevelSequencePlayer(World, Sequence, Settings, OutActor);
```

Playback start, `:665` — **this is the only `Play()` in the project:**

```cpp
	Player->Play();
```

Sequence position is **not** ticked manually; the player advances itself and the endpoint only
**polls** it, `:472` and `:480`:

```cpp
	const double Now = Player->GetCurrentTime().AsSeconds();
	...
	if (!Player->IsPlaying())   // MovieSceneSequencePlayer.h:363-364
```

with completion logged at `:482-484`:

```cpp
			TEXT("[GNLog] cutscene endpoint FINISHED cutscene='%s' mirrored_events=%d engine_bound=%d"),
```

**Four refusal paths fire before `Play()`** and are all loud — `no-world` `:523`,
`world-tearing-down` `:534`, `name-none` `:540`, `no-such-asset` `:556`,
`create-player-failed` `:588`, `no-event-track` `:618`, `no-payload-route` `:633`,
`payloads-editor-only-data` `:649`. Every one sets `LastRefusalReason` and logs a `Warning`.

### 1.3 What happens to the player pawn's view target

⛔ **Nothing.** Exhaustive grep of the entire project source for `SetViewTarget` returns exactly
two hits, both in `GNShotDirector.cpp:343` and `:559`, on a class with zero callers. The cutscene
path — `GrandpaNightGameMode::SpawnCutsceneEndpoint`, `AGNCutsceneEndpoint::BeginPlay/Tick/
PlayCutsceneByName/StopCutscene/EndPlay` — contains no `SetViewTarget`, no
`SetViewTargetWithBlend`, no `PlayerCameraManager`, and no binding of `OnCameraCut`.

So the answer to *"does the cut track's `CineCameraActor` binding do it through the engine's own
`MovieSceneCameraCutSection` evaluation?"* is: **it gets halfway and stops.** The section resolves,
the capability fires, the player caches the camera and broadcasts — and there the engine's part
ends. The remaining step is the game's to take, by design (`BlueprintAssignable`), and this game
has not taken it. Full chain in §0.1.

### 1.4 The two engine citations in the brief — one was doubted, both are real

The brief flagged that a prior lane could not find `MovieSceneSequenceExtensions.cpp` and had
re-derived the substance on `MovieScene.cpp:1379`. **The file exists.** The engine source tree is
on this machine at `C:\Users\Ignat\UE5.8\UE_5.8\`, and **both** files verify exactly:

`...\SequencerScripting\Private\ExtensionLibraries\MovieSceneSequenceExtensions.cpp` (1377 lines),
`:87-92`:

```cpp
		// Have to check camera cut tracks separately since they're not in the root tracks array (why?)
		UMovieSceneTrack* CameraCutTrack = MovieScene->GetCameraCutTrack();
		if (CameraCutTrack && CameraCutTrack->GetClass()->IsChildOf(DesiredClass))
		{
			MatchedTracks.Add(CameraCutTrack);
		}
```

`:62-65` (`GetTracks`):

```cpp
		if (UMovieSceneTrack* CameraCutTrack = MovieScene->GetCameraCutTrack())
		{
			Tracks.Add(CameraCutTrack);
		}
```

`:141-143` (`AddTrack`):

```cpp
		if (TrackType->IsChildOf(UMovieSceneCameraCutTrack::StaticClass()))
		{
			return MovieScene->AddCameraCutTrack(TrackType);
```

`MovieScene.cpp` (2048 lines), `:1357-1376` / `:1379-1382`:

```cpp
UMovieSceneTrack* UMovieScene::AddCameraCutTrack( TSubclassOf<UMovieSceneTrack> TrackClass )
{
	...
	if( !CameraCutTrack )
	{
		Modify();
		CameraCutTrack = NewObject<UMovieSceneTrack>(this, TrackClass, NAME_None, RF_Transactional);
```
```cpp
UMovieSceneTrack* UMovieScene::GetCameraCutTrack() const
{
	return CameraCutTrack;
}
```

✅ **All four engine citations in `GNCutsceneEndpoint.cpp:187-208` are CORRECT.** The "could not
find that file" report was a search failure, not a missing file — and the corrected search path is
`C:\Users\Ignat\UE5.8\UE_5.8\`, which future lanes should use instead of re-deriving.

---

## 2. Does the bound `CineCameraActor` exist at runtime?

**The asset side is fully proven. The runtime-spawn side is `UNVERIFIED` and unverifiable without
a run** — and per §0.1 it does not matter yet, because even a perfectly spawned camera is never
selected.

| Question | Answer | Source |
|---|---|---|
| Bindings per asset | **1** each | `camcut_readback2.json:4/57/110` |
| Is it a spawnable? | Yes — `MovieSceneSpawnTrack` ×1 `where: "binding"` | `:43-47`, `:95-99`, `:148-152` |
| Does the transform track drive it? | Yes — `MovieScene3DTransformTrack` ×1 `where: "binding"`, `camera_is_animated: true` | `:49-53`, `:11` |
| Keys per camera | **24** total (4 frames × 6 channels; Scale unkeyed) | `camcut_keys.json` `total_keys: 24`, `distinct_frames` |
| Cut sections | **1** per asset, `where: "root"` | `root_cut_sections: 1` |
| Cut → binding | GUID identical, `valid: true`, `cuts_resolve_to_a_binding: true` | `:15-21` |
| Orphans | **0** | §0.2 |
| Actor spawned at runtime? | **`UNVERIFIED`** | no log line enumerates spawned `CineCameraActor`s |

### 2.1 The framing data — the brief's measurements all re-derived, all correct

`_staging\build\author_cutscenes.py`, 2731 lines. `:246` (exact text):

```python
# Camera keys are (frame, x_cm, y_cm, z_cm, roll, pitch, yaw).  1 UE unit = 1 cm (AGENTS.md 2.2),
```

⚠️ the brief wrote `(frame, x, y, z, roll, pitch, yaw)`; the file says `x_cm, y_cm, z_cm`. Same
meaning, and the `_cm` suffix is load-bearing context for §2.2 of AGENTS.md.

**`CS_01_Gate`, camera list at `:262-267` — 4 keys, two moves and a hold:**

```python
        camera=[
            (0,   1800, -900, 165, 0.0, -4.0,  20.0),   # gate arch, looking in past the player
            (90,  2400, -700, 168, 0.0, -2.0,  28.0),   # slow push, he is behind the left lamp
            (180, 3000, -450, 172, 0.0,  0.0,  35.0),   # he has not moved; the frame has
            (269, 3000, -450, 172, 0.0,  0.0,  35.0),   # hold -- the last beat is a hold, not a move
        ],
```

`:266` is an **exact value-duplicate** of `:265` — same xyz, same rpy, different frame. That is
what makes the tail a hold. ✅ Confirmed.

**`CS_02_Factory`, `:298-303`** — 4 keys, frames `0 / 120 / 210 / 299`; `:302` duplicates `:301`.
**`CS_03_Dawn`, `:337-342`** — 4 keys, frames `0 / 110 / 220 / 329`; `:341` duplicates `:340`.

✅ **All three frame sets match `camcut_keys.json`'s measured `distinct_frames` exactly**
(`[0,90,180,269]`, `[0,120,210,299]`, `[0,110,220,329]`). Source and saved asset agree.

✅ **"4 keys, 2 interpolated move segments, 1 hold, ZERO static cuts" is CORRECT**, and the
conclusion holds: **one camera-cut section per cutscene is the right end state.** Do not "fix"
this into four sections — a static cut cannot express a move, and `GDD.md:225-226`'s two named
beats (`полёт камеры над парком`, `панорама стены`) both require interpolated keys. The
`end_frame` values (`:258` 270, `:294` 300, `:331` 330) confirm 9.0 s / 10.0 s / 11.0 s at 30 fps.

ⓘ **The prior lane's 6/5/6 beat counts remain REFUTED.** Nothing in the data produces them.

---

## 3. The exact capture procedure for the framing

⛔ **The harness already exists and already implements all five guards.**
`_staging\run_level_pie.ps1` (373 lines, last modified **today 19:28:44**) has a capture burst
built for exactly this. Its default shot directory
(`:59`) is `E:\GNight\Research\evidence\cutscene_camcut_pie`, and ⛔ **that directory does not
exist** — ⛔ **the burst has never been run.**

### 3.1 Procedure

```powershell
# CS_01_Gate — the park gate. Start from a build that is green.
_staging\rebuild_and_launch.ps1                    # kill -> build -> relaunch (AGENTS.md 2.3)
_staging\run_level_pie.ps1 -MapName L_ParkNight -NightSeconds 400
_staging\run_level_pie.ps1 -MapName L_FactoryNight -NightSeconds 400   # CS_02
_staging\run_level_pie.ps1 -MapName L_HomeDawn    -NightSeconds 400   # CS_03
```

⛔ **One editor lane per wave, and the editor owns the build OR the capture, never both**
(AGENTS.md §2.1 rule 5-6). Build first, green, then capture.

What the script does, and why each step cannot silently yield an empty frame:

| # | Trap | Guard | Where |
|---|---|---|---|
| 1 | PIE boots paused; a paused world freezes the Sequencer | **GATE 2**, exit 3: polls until `was_paused=False`; refuses to claim a night otherwise | `:182-200` |
| 2 | `get_all_level_actors()` empty in PIE | **GATE 1**, exit 2: proves the PIE world from the engine's own `UEDPIE_0_<Map>` copy line, explicitly **not** `get_current_level` | `:29-31`, `:153-177` |
| 3 | A fixed camera loses the subject by sample 8, because **he walks** | **No `captureTransform` is sent, at all.** Comment at `:216-220`: *"Sending one replaces the viewport camera, which is the exact thing under test"* | `:221-223` |
| 4 | `r.DefaultFeature.AntiAliasing` does not exist on this build | Script never sets it. The real cvar is `r.AntiAliasingMethod`, verified at `SceneView.cpp:236-238` (`CVarDefaultAntiAliasing`, default 4 = TSR), set to 4 at `DefaultEngine.ini:270` and `:391` | verified in this session |
| 5 | `rel_yaw` is not an actor UPROPERTY | Script never reads it. Confirmed at `GNThreat.cpp:1227-1228`: `const FRotator RelRot = FaceMesh->GetRelativeRotation(); const float RelYaw = RelRot.Yaw;` — a **local**, log-only. Do not try to `get_editor_property("rel_yaw")` | verified in this session |

Two further design points worth keeping:

- **Burst from the `BEGIN` line, not from a guessed offset.** `:252-258`: CS_01_Gate cues on the
  first tick after the front end closes (`GNCutsceneEndpoint.cpp:427-448`) and is 270 frames =
  9.0 s, so a fixed delay can start the burst *after* the cutscene ends. The script captures
  continuously, stamps **wall clock** per frame, and correlates against the cutscene's own engine
  timestamps afterwards. *"A missing frame is then a fact about the window rather than a guess
  about my own timing."*
- **`-ExecCmds` quoting is load-bearing** (AGENTS.md §3 trap 5b). `:109`:
  `-ExecCmds="gn.night.autoplay; gn.night.verbdriver"`, and `:340-350` **echoes the line the
  engine received** so a truncation is visible in one glance.

### 3.2 The two named frames

Per level, from `CutsceneForLevel` (`GNCutsceneEndpoint.cpp:148-169`): `L_ParkNight → CS_01_Gate`,
`L_FactoryNight → CS_02_Factory`, `L_HomeDawn → CS_03_Dawn`, `L_TowerNight → NAME_None`
(deliberately — *"substituting the park cutscene would play a gate scene in a water tower"*).

- ⛔ **`FRAMING_NEAR` — "2.5 m".** ⛔ **This lane cannot verify that a 2.5 m framing is even
  reachable, and I am not going to invent the number.** What the data supports: CS_01_Gate's camera
  travels `(1800,-900,165) → (2400,-700,168) → (3000,-450,172)` with yaw `20° → 28° → 35°`. Grandpas
  authored position is **not in `author_cutscenes.py`** — the camera keys are free-hand, not
  look-ats. ⛔ **So "2.5 m" is `UNVERIFIED` until a run reports camera-to-subject distance.**
  Measure it in the run, do not assert it now: log `PlayerCameraManager->GetCameraLocation()` and
  the threat's location each frame, and report the achieved distance. ⛔ **`line_trace_single` is
  broken in this build** (AGENTS.md §2.5 — returns `null` at 0/5 in the park), so do **not** use
  it for the distance.
- **`FRAMING_JUMPSCARE`.** Owned by `PlayJumpscareCameraAction()`
  (`GrandpaNightGameMode.cpp:1914-1956`), which sets `PC->SetControlRotation(...)` at `:1956` —
  **the pawn camera, yaw only, pitch deliberately left to the player** (`:1933-1936`). ⛔ **This
  framing does not depend on the Sequencer camera at all**, so a green jumpscare frame proves
  nothing about the cut track. Keep the two claims separate in the write-up.

---

## 4. What a FAIL looks like versus a harness bug — and the guard

### 4.1 The failure class

⛔ A prior lane produced an **entirely black frame with the subject absent**, and its metric read
`c1 = 0.431 "PASS"`. It was voided **only by opening the image**. That is the whole lesson: a
scalar computed over a black frame is not a measurement of the scene, it is a measurement of the
arithmetic, and a mid-grey average is exactly what a *correctly computed* statistic returns on a
frame containing nothing. **No numeric gate can distinguish "the camera did not move" from "the
renderer produced black."**

⛔ **And per AGENTS.md §3 trap 4, single-frame brightness readings are unmeasurable anyway:**
`CaptureViewport` renders one frame before the eye adapts, so a dark scene reads as pure black.
The 26.09 "86.7-89% pure black" figures were measurement artifacts.

### 4.2 The guard

✅ **The guard already exists in the harness, and it is the right one: a paired after-cutscene
control.** `run_level_pie.ps1:281-283`:

```powershell
    # Once the cutscene has reported FINISHED, keep two more frames as the
    # after-cutscene control and stop - that pair is what proves the framing
    # CHANGED rather than the scene being uniformly dark.
```

implemented at `:286-303`, writing `cut_NN.png` past the `FINISHED` line, with the receipt at
`:309-311` (`capture_index.json`).

**Why this is the correct guard and a brightness threshold is not.** The question is not "is the
frame bright?" It is **"did the framing change across the cutscene boundary?"** A control pair
answers that directly and is immune to the exposure artifact, because auto-exposure is slow and
both members of the pair sit seconds apart under the same eye state:

| Outcome | During-cutscene frame | Paired control | Verdict |
|---|---|---|---|
| Sequencer camera works | different framing | different again (back to pawn) | ✅ **PASS** |
| Sequencer camera dead | same framing | same framing | ⛔ **FAIL — product** |
| Renderer black / harness bug | black | black | ⛔ **HARNESS BUG** |
| Capture returned nothing | file missing | file missing | ⛔ **HARNESS BUG** |

Row 3 is the one that catches the prior lane's black frame. Rows 1 and 2 differ **only** in
whether the during-frame matches the control — so **the acceptance test is a
difference, never a level.**

**Three mandatory add-ons:**

1. ⛔ **Never judge a capture without opening it** — `read` the PNG, per AGENTS.md §4.1. A
   difference test narrows the suspicion; only the image names the defect.
2. ⛔ **Assert `bytes > 0` for every frame**, and record it — the script already logs per-frame
   byte counts (`:277-279`, `:297-298`) and `Save-Capture` returns a **reason string** on every
   failure mode (`:224/232/233/243/245`: `empty return`, `blank return`, `return is not JSON`,
   `no image.data in the return`, `base64 decode failed`). ⛔ **A zero-byte PNG must abort the
   verdict, never be scored.**
3. ⛔ **Byte size alone is not a brightness proxy** — a black PNG compresses small, a noisy dark
   PNG compresses large. Use byte size to detect *truncation*, never to assert *content*.

---

## 5. The event-mirroring side

### 5.1 The defect, confirmed

`GNCutsceneEndpoint.cpp:700-712`, the predicate:

```cpp
	return KeySeconds > FromSeconds && KeySeconds <= ToSeconds;
```

⛔ **Half-open `(From, To]`.** With `MirroredUpToSeconds` seeded `0.0`, the first window was
`(0.0, Now]`; a key authored at exactly `t = 0.0` evaluated `0.0 > 0.0` → false, and no later
window could admit it.

⛔ **CORRECTION — the `:395` pointer in the brief is STALE.** The brief (and the header's own
comments at `GNCutsceneEndpoint.h:239` and `:246`) place `From := To` at `:395`. **cpp `:395` is a
comment inside `BeginPlay()`.** The real site is `GNCutsceneEndpoint.cpp:475-476`:

```cpp
		MirroredEventCount += MirrorEventsInWindow(MirroredUpToSeconds, Now);
		MirroredUpToSeconds = Now;
```

ⓘ **So the source carries a stale self-reference in three places.** Anyone re-deriving this will
land on the wrong line — flag it when the next edit to that header happens.

### 5.2 The fix, and why `>= From` must not be used

`GNCutsceneEndpoint.h:257`:

```cpp
	static constexpr double FirstWindowOpenBoundSeconds = -1.0e9;
```

assigned at `GNCutsceneEndpoint.cpp:659` (`MirroredUpToSeconds = FirstWindowOpenBoundSeconds;`),
declared at `.h:317`.

✅ **The brief's warning is correct and the reasoning in `.h:245-252` is right:** `:475-476`
manufactures **shared endpoints** between consecutive windows, so `>= From` would admit a
boundary key in **both** windows — a doubled voice line. Seeding the first bound to `-1.0e9`
keeps `(From, To]` **byte-identical**: every key at `t > 0` lands in the same window as before,
and only the `t = 0` key becomes newly reachable. `-1.0e9` rather than `-DBL_MAX` keeps the value
a finite double (`.h:254-255`) — **do not "improve" it to `-inf`.**

The dropped key was `event_index=0` on all three assets, and on every one it is the input lock:
`author_cutscenes.py:269-270` (`CS_01_Gate`, note: *"lock the player before frame 0 evaluates, not
after"*), `:305` (`CS_02_Factory`), `:344` (`CS_03_Dawn`) — all
`(0, ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED}, …)`.

### 5.3 ⛔ What a fresh three-cutscene run must show — per cutscene

**The brief's "39 log occurrences" is CONFIRMED and exactly right.** Measured across every `.log`
under `_staging\` and `Saved\Logs\` (92 files contain mirrored lines, **341** `cutscene mirrored`
lines total):

| `mirrored_events=` in a `FINISHED` line | count |
|---|---|
| **6** | **39** |
| **7** | **1** |

and ⛔ **`cutscene flag … GN_InputLocked … locked=1` appears exactly ONCE in every log on disk** —
`_staging\pie_L_ParkNight_104439.log:3322`. So the player has been locked during a cutscene
**once, ever, and it was today.**

⚠️ **CORRECTION: the `mirrored_events=6` in AGENTS.md §4 is STALE.** Today's run is **7**.
`event_keys=7` on all three assets (`CS_01_Gate` has 7 beats: `author_cutscenes.py:269, 271, 273,
275, 281, 283, 285`). The delta **6 → 7 is the fix, measured.** Anyone quoting "6" is quoting the
broken build.

**Per-cutscene acceptance, from the two states on disk:**

| Cutscene / level | Pre-fix receipt (must be replaced) | Required fresh lines |
|---|---|---|
| `CS_01_Gate` / `L_ParkNight` | ✅ **ALREADY PROVEN** — `pie_L_ParkNight_104439.log:3323` `event_index=0 t=0.000s … flag='GN_InputLocked' accepted=1`, and `:3322` `cutscene flag at seq='CS_01_Gate' frame=0 flag=GN_InputLocked target=C++ (player input) locked=1`; `:3357` `FINISHED … mirrored_events=7 engine_bound=0` | keep as the reference |
| `CS_02_Factory` / `L_FactoryNight` | ⛔ `pie_L_FactoryNight.log:3332` `event_keys=7`; mirrored lines are `:3352`–`:3371`, `event_index=1..6` only — **no `event_index=0`**; `:3373` `FINISHED … mirrored_events=6`. **The player was never locked.** | `event_index=0 t=0.000s … flag='GN_InputLocked' accepted=1` + `locked=1` + `mirrored_events=7` |
| `CS_03_Dawn` / `L_HomeDawn` | ⛔ `pie_L_HomeDawn.log:3360` `event_keys=7`; `event_index=1..6` only; `:3420` `FINISHED … mirrored_events=6`. **Never locked.** | same three lines |

**For each of the three, a fresh run must show exactly:** `event_index` = **0,1,2,3,4,5,6** with no
gap and no repeat; exactly **one** `t=0.000s` line; `locked=1` **before** the first voice line;
`mirrored_events=7`; and `engine_bound=0` (the C++ mirror is the only route — correct, because the
payload map is editor-only data, `:639-654`).

⛔ **Double-fire is the failure this fix could introduce.** `mirrored_events=8` or two `t=0.000s`
lines means the window was widened. Count the `event_index` values, do not just read the total.

### 5.4 ⛔ A second, unrelated defect found in the same lines

**The `PLAN` log line always reports `cutscene='None'`.** `LogPlaybackPlan` is called at
`GNCutsceneEndpoint.cpp:656`, but `ActiveCutsceneName` is not assigned until `:660`:

```cpp
	LogPlaybackPlan(Path, EventKeys, EngineBoundEventCount);   // :656
	MirroredEventCount = 0;                                     // :658
	MirroredUpToSeconds = FirstWindowOpenBoundSeconds;          // :659
	ActiveCutsceneName = CutsceneName;                          // :660
```

and `LogPlaybackPlan` reads `ActiveCutsceneName` at `:691` (`*ActiveCutsceneName.ToString()`;
format string at `:690`). Observed in all three logs:
`plan.py:3320`, `pie_L_FactoryNight.log:3332`, `pie_L_HomeDawn.log:3360` — all
`cutscene='None' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate'` etc. **Cosmetic, but it makes the
one line that describes the playback plan untrustworthy for triage.** Move the assignment above the
call. ⛔ **Reported, not fixed — this lane may not modify existing files.**

---

## 6. Acceptance criteria

### 6.1 Log lines (exact text, per cutscene)

**Already satisfied — cite these, do not re-derive:**

| Claim | Exact line | File:LINE |
|---|---|---|
| Mirror fix landed on `CS_01_Gate` | `[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=0 t=0.000s action='SetGameplayFlag' line_id='' flag='GN_InputLocked' accepted=1` | `pie_L_ParkNight_104439.log:3323` |
| …and the lock **applied** | `[GNLog] cutscene flag at seq='CS_01_Gate' frame=0 flag=GN_InputLocked target=C++ (player input) locked=1` | `pie_L_ParkNight_104439.log:3322` |
| All 7 keys, none dropped, none doubled | `[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0` | `pie_L_ParkNight_104439.log:3357` |

**Still required** — same three lines for `CS_02_Factory` (fresh `L_FactoryNight` PIE) and
`CS_03_Dawn` (fresh `L_HomeDawn` PIE). Plus, for the cutscene camera:

| Claim | Required line | Status |
|---|---|---|
| A view target is taken | ⛔ **no such line exists in the codebase today** | **the gap** |
| The spawned camera is the cut's camera | ⛔ must be added — log `SequencePlayer->GetActiveCameraComponent()` (`LevelSequencePlayer.h:113-114`) and `PC->GetViewTarget()` each cut | not implemented |

### 6.2 PNGs (exact paths)

Directory **`E:\GNight\Research\evidence\cutscene_camcut_pie\`** — ⛔ **does not exist; the burst has
never been run.** Produced by `run_level_pie.ps1` (`:59` default, `:270` naming):

| File | What it proves |
|---|---|
| `capture_index.json` | **the receipt.** Per frame: `n`, `wall` (ISO), `tRel`, `bytes`. Without it a PNG has no position relative to the cutscene (`:307-308`). Written at `:309-311` |
| `cut_01.png` … `cut_NN.png` | during-cutscene frames, wall-clock stamped |
| the **last two** frames | ⛔ **the control pair** (`:281-303`). They are the acceptance test (§4.2) |

**Commit them.** `Saved\` is gitignored; `Research\evidence\` is not (§4.1). ⚠ Set
`-ShotDir` per level so the three do not overwrite each other — the default path has no
`$MapName` in it, which is a latent collision.

**Per PNG, state what it proves — and only that:**

- during-frame ≠ control-pair member → **the framing changed.** Combined with the log line naming
  the camera, that is a view target taken.
- during-frame == control member → ⛔ the Sequencer camera never took. **Product defect, §0.1.**
- both black → ⛔ harness/renderer. Do not call it a product failure.
- any `bytes == 0` → ⛔ abort the verdict.

### 6.3 The verdict, stated honestly

| Claim | Verdict | Evidence |
|---|---|---|
| Camera cut **sections** exist and are **bound** | ✅ **PROVEN** | `camcut_readback2.json`, GUID equality, fresh process 08:26:23 vs save 08:20:48 |
| **No orphan bindings** | ✅ **PROVEN** | `binding_count: 1` × 3, pre/post straddling the fix |
| Transform track **drives** the spawnable camera | ✅ **PROVEN** (fields) | `MovieScene3DTransformTrack` on the binding, 24 keys, frames match source exactly |
| Cut track **evaluates** at runtime | ✅ **PROVEN** | `Player->Play()` `:665` + `FINISHED` with `engine_bound=0` |
| ⛔ **A view target is taken** | ❌ **NOT PROVEN — and now REFUTED** | nothing binds `OnCameraCut`; 0 `SetViewTarget` in the `LevelSequence` module (control 101) and in `Source` (control 587) |
| ⛔ **The framing has ever been seen** | ❌ **NOT PROVEN** | shot directory absent; burst never run |
| ⛔ **A `CineCameraActor` spawns at runtime** | `UNVERIFIED` | no log line enumerates it |
| `CS_01_Gate` mirror fix | ✅ **PROVEN today** | `:3322`, `:3323`, `:3357` |
| ⛔ `CS_02` / `CS_03` mirror fix | ❌ **NOT PROVEN** | both still `mirrored_events=6`, no `event_index=0` |

**The one sentence to carry forward:** ⛔ **the cutscenes are authored correctly, bound
correctly, and evaluate correctly, and the camera still never moves — because in UE 5.8 taking
the view target is the game's job, via a `BlueprintAssignable` delegate, and this game never
binds it.** Everything already proven is a claim about fields. The framing is a claim about the
screen, and the screen has never been photographed.

### 6.4 Corrections to the brief, collected

| Brief said | Measured |
|---|---|
| `MovieSceneSequenceExtensions.cpp` "could not be found on this machine" | ⛔ **file EXISTS**; `:87` comment exact. Engine tree: `C:\Users\Ignat\UE5.8\UE_5.8\` |
| `MovieScene.cpp:1379` as a substitute | ✅ also correct — `GetCameraCutTrack()` at `:1379-1382` |
| "3 orphan `CineCameraActor` bindings" per asset | ⛔ **1 orphan** (`binding_count=2`, one selected) |
| `:395` sets `From := To` | ⛔ **`:475-476`**. cpp `:395` is a `BeginPlay` comment — and the header repeats the stale pointer at `:239`/`:246` |
| `mirrored_events=6` (and AGENTS.md §4) | ⛔ **STALE — it is 7.** 6 × 39 FINISHED lines, 7 × 1 |
| keys are `(frame, x, y, z, roll, pitch, yaw)` | `author_cutscenes.py:246` says `x_cm, y_cm, z_cm` |
| "39 log occurrences" | ✅ **exact** — 39 `FINISHED` lines with `mirrored_events=6` |
| 4 keys / 2 moves / 1 hold / 0 static cuts per cutscene | ✅ **exact**, all three, frames matching source |
| `:711` half-open window | ✅ exact |
| ⛔ nothing flagged | **`LogPlaybackPlan` always logs `cutscene='None'`** (`:656` before `:660`) |
| ⛔ nothing flagged | **the test's own comment at `GNCutsceneEndpointTests.cpp:213-216` already describes this exact defect** — "the player never gets a view target. Nothing logs" — and fixing the invalid-binding cause did not fix the sentence |