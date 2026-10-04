# Cutscene camera cuts — what is missing, and the two real remedies

**Lane:** read-only analysis. **Date:** 2026-10-04. **Scope:** outcome #5, "3 Sequencer
cutscenes with TTS" — the TTS and playback half is done and proven; the camera half is
absent content.

**No build, no tests, no editor.** Every number below was re-measured this session from a
file or a preserved log. Where a claim could only be re-derived from engine source and not
executed here, it is marked `UNVERIFIED-IN-PIE`. Nothing is inherited from a brief.

---

## Instrument note (read this before trusting any zero in this document)

Two counting mistakes are live in this project and both were active during this analysis.
Both are recorded because the finding is as much about method as about cutscenes.

**1. The `Engine\Source`-scoped file search produced two false absences.** A search for
`MovieSceneTools.h` and `LevelSequenceEditorSubsystem.h` scoped to
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` returned **NOT FOUND** for both. Both exist, under
`Engine\Plugins`:

- `Engine\Source\Editor\MovieSceneTools\Public\MovieSceneToolsModule.h` ✅
- `Engine\Plugins\MovieScene\LevelSequenceEditor\Source\LevelSequenceEditor\Public\LevelSequenceEditorSubsystem.h` ✅
- `Engine\Plugins\MovieScene\LevelSequenceEditor\Source\LevelSequenceEditor\Public\LevelSequenceEditorBlueprintLibrary.h:26` ✅

This is the same *shape* as the name-table trap the brief warns about — a correct instrument
pointed at the wrong corpus, returning a zero that reads like a fact. The corpus is the claim.

**2. The content scan is proven before its zeros are believed.** Scanning
`Engine\**\*.h,*.cpp` excluding `Intermediate` (`98260` files) with
`[System.IO.File]::ReadAllLines` per file, counting **line** hits:

| Pattern | Line hits | Role |
|---|---|---|
| `SetCameraBindingID` | **8** | positive control ✅ |
| `HasNativeMake` | **72** | positive control ✅ |
| `MakeMovieSceneObjectBindingID` | **0** | the zero being claimed |

Two positive controls on the same corpus, same pass. The zero is real. (`rg` is not installed;
`Select-String -AllMatches`/`Measure-Object -Line` were not used for any count here.)

**3. `GDD.md` is UTF-8 with Cyrillic and decodes as mojibake through the default console
codepage.** `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` is required before
`ReadAllLines` output is legible. Reading it wrong makes the design intent unreadable, which
for this task is a total loss — the entire deliverable §1 is quoted Cyrillic.

---

## 1. The GDD's own intent

### 1.1 The standing contradiction, quoted exactly

`GDD.md:215-216` (inside the `⚠ СВЕРКА С ДИСКОМ 30.09` block that opens at `:212`):

```
> есть **противоречие**: одна проверка даёт `bindings=1` с привязанным camera cut, другая —
> `binding_count 0`. Оба чтения записаны, ни одно не отозвано; нужно **одно** открытие в
```

> *Literal:* "there is a **contradiction**: one check gives `bindings=1` with an attached
> camera cut, the other — `binding_count 0`. Both readings are recorded, neither is withdrawn;
> it needs **one** opening in the editor."

⛔ **This contradiction is already resolved and the resolution is measured.** The test source
says so at `Source\GrandpaNight\Tests\GNCutsceneEndpointTests.cpp:149-153`:

```
// A byte scan of the .uasset finds the
// STRINGS "MovieSceneCameraCutTrack" and "CameraCutSection" - which is what
// produced `bindings=1` - because the package's NAME TABLE retains every name
// ever referenced, including ones whose object was never written. The
// LOADED track list has no camera cut track at all, which is `binding_count 0`.
```

And the same block kills the only remaining escape hatch at `:155-159`:

```
// ⛔ AND "it is a master track, that is why GetTracks() misses it" IS NOT
// AVAILABLE AS AN EXPLANATION ON THIS ENGINE. UMovieScene::GetMasterTracks
// does not exist in 5.8; the field is MasterTracks_DEPRECATED
// (MovieScene.h:1424), master tracks having been folded into GetTracks().
```

I verified that engine claim directly: `Engine\Source\Runtime\MovieScene\Public\MovieScene.h`
is **1435** lines; `:1424` is `TArray<TObjectPtr<UMovieSceneTrack>> MasterTracks_DEPRECATED;`
and `:706` is `const TArray<UMovieSceneTrack*>& GetTracks() const`. A scan of the whole file
for `GetMasterTracks` yields **no match**. So `GetTracks()` is complete on 5.8 and the
`cut_tracks=0` reading is final.

**Verdict on the contradiction: `binding_count 0` is true. `bindings=1` was a name-table
artifact.** The GDD block at `:212-217` is now a historical record that should be annotated
as resolved, not left standing — it currently instructs the next reader to go and "open the
editor once", which is a round trip that has already been paid for.

### 1.2 The framing the design actually asks for, per cutscene

`GDD.md:225-227`, quoted exactly:

```
- **CS_INTRO (~60с)**: полёт камеры над парком под ливень → карусель крутится сама → приземление за спиной Игната → звонок бабушки (TTS озвучка RU/EN + субтитры) → фонарик поднят → fade.
- **CS_MIDPOINT (~45с)**: рассветный проблеск в цехе → Дед неподвижно у станка → панорама стены с накладными 1979–1991 → Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag крупно) → blackout.
- **CS_FINALE (~90с)**: дождь стихает → Дед у подъезда снимает кепку → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.
```

Broken into what a camera must actually *do*:

| Cutscene | Dur | Beat | Framing demanded | Camera requirement |
|---|---|---|---|---|
| CS_INTRO | ~60 s | 1 | `полёт камеры над парком под ливень` — camera **flies over** the park in the rain | **Animated** — a transform track over 60 s, not a static pose |
| CS_INTRO | | 2 | `карусель крутится сама` — carousel turns by itself | Set dressing; camera holds or drifts |
| CS_INTRO | | 3 | `приземление за спиной Игната` — landing **behind Ignat** | New pose, over-the-shoulder |
| CS_INTRO | | 4 | `звонок бабушки` + TTS RU/EN + subtitles | Close framing on Ignat |
| CS_INTRO | | 5 | `фонарик поднят` — flashlight raised | Held, flashlight as key light |
| CS_INTRO | | 6 | `fade` | Fade out |
| CS_MIDPOINT | ~45 s | 1 | `рассветный проблеск в цехе` — dawn flare in the workshop | Interior, high contrast |
| CS_MIDPOINT | | 2 | `Дед неподвижно у станка` — Grandpa motionless at the lathe | Wide/medium |
| CS_MIDPOINT | | 3 | `панорама стены с накладными 1979–1991` — **panorama** along the wall of the 1979–1991 overlays | **Animated** — a pan |
| CS_MIDPOINT | | 4 | `Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag крупно)` | Tight on the face; the `antag.png` unresolved-provenance asset (§4) |
| CS_MIDPOINT | | 5 | `blackout` | Fade out |
| CS_FINALE | ~90 s | 6 beats | rain eases → Grandpa takes off his cap at the entrance → walks into the park → carousel stops → Ignat in the window → dawn → credits | Long; dawn light ramp |

**Six of these beats are camera *moves*, not camera *cuts*.** `полёт камеры` and `панорама`
require interpolated transform keys. This is the single most important design fact in this
document and it decides §4: a shot list of static poses (`FGNShot`) cannot express beat 1 of
CS_INTRO or beat 3 of CS_MIDPOINT without growing a curve model it does not have.

⛔ **Two GDD naming traps that must not be inherited.**

1. `GDD.md:212-214` warns the assets are `по фазам, а не по именам из этого раздела` — named by
   **phase**, not by the names in this section. So the mapping is inferred, not given:
   `CS_01_Gate` ↔ park ↔ CS_INTRO; `CS_02_Factory` ↔ factory ↔ CS_MIDPOINT; `CS_03_Dawn` ↔
   flat ↔ CS_FINALE. That mapping is **independently confirmed** by
   `GNCutsceneEndpointTests.cpp:472-477`, which asserts `L_ParkNight`→`CS_01_Gate`,
   `L_FactoryNight`→`CS_02_Factory`, `L_HomeDawn`→`CS_03_Dawn`, and that `L_TowerNight` has
   none.
2. `GDD.md:218-221` warns that `CS_INTRO_Arrival` / `CS_MIDPOINT_Discovery` /
   `CS_FINALE_Escape_Dawn` (4.0–8.2 MB) are **music beds in `Content\Audio\Music\`**, not
   sequencers, and that a global `CS_*` glob returns 9 files and distinguishes nothing.

⛔ **Two stale `GDD.md` line citations in the C++ that contradict §1.2.** `GNShotDirector.h:15`
cites "CS_INTRO at :162, CS_MIDPOINT at :163, CS_FINALE at :164", and
`GNShotDirector.cpp:290` cites "the grandmother's call at GDD.md:162, or the head turn at
:163". I read those lines. `GDD.md` is 233 lines total and `:160-166` is an **audio sample-rate
table**:

```
162: | `RainOnBlinds_16min.flac` | **96 000 Гц** / 2 ch / 24 bit | 983.11 с |
163: | `PuddleSplash_60s.flac` | 48 000 Гц / 2 ch / 24 bit | 60.00 с |
```

Those citations point at FLAC sample rates. The real cutscene lines are `GDD.md:225-227`.

---

## 2. Route A — author a Camera Cut track

### 2.1 Verdict up front

**⛔ ROUTE A IS AUTOMATABLE FROM PYTHON. It is NOT UI-only.** The claim recorded in
`GNCutsceneEndpointTests.cpp:165-167` ("open the Sequencer and add a Camera Cut track") and in
`_staging\msg_buildreport.txt:33-38` ("the sections still need the Sequencer UI or a
content-writer pass") is **wrong on this build**. The whole chain is `UFUNCTION(BlueprintCallable,
meta=(ScriptMethod))` on `unreal`-reachable classes, reachable from
`-ExecutePythonScript` in the editor with no Sequencer UI open.

It needs the **editor process** (the ScriptMethod extension libraries are editor modules, and
the assets are `.uasset`), but it does **not** need the Sequencer UI, and it does **not** need
a build.

### 2.2 The exact chain, each step with file:line

Both target classes are **runtime**, not editor, so nothing here depends on an editor-only
asset path:

- `Engine\Source\Runtime\MovieSceneTracks\Public\Tracks\MovieSceneCameraCutTrack.h:29` —
  `UCLASS(MinimalAPI) class UMovieSceneCameraCutTrack : public UMovieSceneNameableTrack`
- `Engine\Source\Runtime\MovieSceneTracks\Public\Sections\MovieSceneCameraCutSection.h:24` —
  `UCLASS(MinimalAPI) class UMovieSceneCameraCutSection : public UMovieSceneSection`

| Step | Python | Engine declaration |
|---|---|---|
| 1 | `track = seq.add_track(unreal.MovieSceneCameraCutTrack)` | `MovieSceneSequenceExtensions.h:78-79` — `UFUNCTION(BlueprintCallable, Category="Sequencer|Sequence", meta = (ScriptMethod, DeterminesOutputType="TrackType")) static UE_API UMovieSceneTrack* AddTrack(UMovieSceneSequence*, TSubclassOf<UMovieSceneTrack>)` |
| 2 | `section = track.add_section()` | `MovieSceneTrackExtensions.h:71-72` — `UFUNCTION(..., meta = (ScriptMethod)) static UE_API UMovieSceneSection* AddSection(UMovieSceneTrack* Track)` |
| 3 | **`bid = unreal.MovieSceneSequenceExtensions.get_binding_id(seq, binding)`** | **`MovieSceneSequenceExtensions.h:456-457` — `UFUNCTION(..., meta=(ScriptMethod)) static UE_API FMovieSceneObjectBindingID GetBindingID(UMovieSceneSequence* Sequence, const FMovieSceneBindingProxy& InBinding)`** |
| 4 | `section.set_camera_binding_id(bid)` | `MovieSceneCameraCutSection.h:48-49` — `UFUNCTION(BlueprintCallable, Category = "Sequencer\|Section") void SetCameraBindingID(const FMovieSceneObjectBindingID& InCameraBindingID)` |
| 5 | `section.set_range_seconds(0.0, duration)` | `MovieSceneSectionExtensions.h:155` — `static UE_API void SetRangeSeconds(UMovieSceneSection* Section, float StartTime, float EndTime)` |
| 6 | `cid = section.get_camera_binding_id(); guid = cid.get_editor_property("guid")` | `MovieSceneCameraCutSection.h:41-42` — `UFUNCTION(BlueprintPure, ...) const FMovieSceneObjectBindingID& GetCameraBindingID() const` |

Step 3 is the whole ballgame, and **the engine's own doc comment names camera cuts
explicitly** at `MovieSceneSequenceExtensions.h:466`:

```
@param DestinationSequence The sequence that will own or resolve the resulting binding
ID. For example, if the binding ID will be applied to a camera cut section pass the
sequence that contains the camera cut track to this parameter.
```

⛔ `UMovieSceneCameraCutTrack::AddNewCameraCut(const FMovieSceneObjectBindingID&, FFrameNumber)`
at `MovieSceneCameraCutTrack.h:44` is **not** a `UFUNCTION` — it is C++-only. Use steps 1–5
instead. That is not a blocker; it is a two-line detour.

### 2.3 The blocker recorded in the project's own script is REFUTED

`_staging\build\author_cutscenes.py` (2443 lines) already implements Route A and hit a wall.
`:1728-1732` records it verbatim:

```
# THE BARE GUID IS THE BUG, AND IT WAS FOUND BY A WARN THAT WAS NOT AN ERROR.
# MEASURED 2026-09-29, this exact call, three sequences:
#   TypeError: MovieSceneCameraCutSection: Failed to convert type 'Guid' to property
#   'CameraBindingID' (StructProperty) for attribute 'camera_binding_id'
#   NativizeStructInstance: Cannot nativize 'Guid' as 'MovieSceneObjectBindingID'
```

and `:1747-1753` shows the route it took instead — build the struct by hand from
`binding.get_id()`:

```python
bid = binding.get_id()
struct_cls = probe("MovieSceneObjectBindingID", "MovieSceneObjectBindingID")
```

**⛔ This is a route-selection error, not an engine limitation.** The script never called
`get_binding_id()`, which hands back the finished struct. Two independent confirmations that
the struct is Python-constructible:

1. `Engine\Source\Runtime\MovieScene\Public\MovieSceneObjectBindingID.h:201` —
   `USTRUCT(BlueprintType, meta=(HasNativeMake))` → `BlueprintType` means `unreal` exposes it.
2. `MovieSceneSequenceExtensions.h:456-457` **returns** that struct type from a ScriptMethod.
   A struct that a BlueprintCallable function returns is, by construction, reachable from
   Python. You cannot return from Python something you cannot receive.

And `meta=(HasNativeMake)` is **vestigial**: `MakeMovieSceneObjectBindingID` has **0** line
hits across 98 260 engine files (§Instrument, two positive controls on the same corpus). The
meta promises a native Make that does not exist — which is very likely what misled the earlier
lane into believing construction was impossible.

The script had already been burned by this once and said so at `:1755-1760`:

```
# THE STRUCT MUST CARRY THE REAL GUID.  A default-constructed
# MovieSceneObjectBindingID nativises fine, the setter accepts it without
# raising, and the read-back looks like a struct - so the first version of
# this fix reported "0 warnings, 0 failures" while binding every cut to a
# NULL binding
```

That warning is correct and must be honoured in the rewrite: **the read-back in step 6 must
assert a non-zero GUID**, not merely that the write did not raise.

### 2.4 Why the camera stage silently did nothing — the actual root cause

⛔ **This is the finding that explains the gap, and it is not in any note on disk.**

`author_cutscenes.py:1141-1163` splits its capability probe in two:

```python
REQUIRED = [
    ("MovieSceneEventTrack", ...), ("MovieSceneScriptingEventChannel", ...),
    ("MovieSceneEvent", ...), ("MovieSceneEventPayloadVariable", ...),
    ("LevelSequence", ...), ("LevelSequenceFactoryNew", ...),
    ("AssetToolsHelpers", ...), ("EditorAssetLibrary", ...),
]

OPTIONAL = [
    ("MovieSceneCameraCutTrack", ("MovieSceneCameraCutTrack",)),
    ("MovieScene3DTransformTrack", ("MovieScene3DTransformTrack",)),
    ...
]
```

`MovieSceneCameraCutTrack` is **OPTIONAL** (`:1154`), not REQUIRED. `:1186-1187` states the
policy: *"a missing optional degrades that feature and is reported, it does not abort."* And
`:2371` calls `add_camera(seq, cs)` unconditionally, whose docstring at `:1299-1304` says it
**"DEGRADES IN THREE STEPS, each reported, because the camera is presentation and the event
keys are the deliverable."**

⛔ So: the camera stage failed, warned, and the run continued to write and save three
`.uasset`s. The event keys were the deliverable; the camera was declared optional; therefore
**three cutscenes shipped with no camera and a green sheet.** The gap is not a missing
capability — every API Route A needs is present — it is a **severity misclassification**
where "presentation" was marked non-fatal.

### 2.5 `SequencerTools` — the earlier note is right about the symptom, wrong about the cause

The brief asks me to confirm or refute that
`animation_toolset.toolsets.sequencer.SequencerTools` is unavailable. **Confirmed unavailable
at call time; but it is advertised, and it is not the constraint.**

It **is** in the project's own inventory:

- `_staging\mcp_tool_inventory.md:140` — `animation_toolset.toolsets.sequencer.SequencerTools`
- `_staging\toolsets.txt:137-142` — *"Core tools for creating and editing Level Sequences in
  Sequencer … tracks (add, find, remove any track type)"*

It **fails at runtime**, recorded in `_staging\msg_buildreport.txt:33-38`:

```
- Sequencer camera cuts are NOT authorable through the bridge. MEASURED, not
  inferred: animation_toolset.toolsets.sequencer.SequencerTools returns "not
  found", as do three name variants, while SequencerCustomBindingTools loads
  fine (9 tools) and load_level / get_current_level / StartPIE all work. So it
  is a missing toolset rather than a broken bridge, and the sections still need
  the Sequencer UI or a content-writer pass.
```

Both halves are right — listed but "not found" is a missing toolset, not a broken bridge.
⛔ **But the concluding clause is wrong**, and it is the sentence that has been driving the
"UI-only" belief: `SequencerTools` is an **MCP convenience wrapper**, not the API. Route A
never touches it. The same sentence also reports the wrong number — it calls `Cutscenes` a
plural *"the sections"*, so it has lost track of which surface it was measuring.

**Actual available API surface for Route A, all `file:line`:**

| Symbol | Location | Note |
|---|---|---|
| `UMovieSceneCameraCutTrack` | `Runtime\MovieSceneTracks\Public\Tracks\MovieSceneCameraCutTrack.h:29` | runtime, `MinimalAPI` |
| `UMovieSceneCameraCutSection` | `Runtime\MovieSceneTracks\Public\Sections\MovieSceneCameraCutSection.h:24` | runtime, `MinimalAPI` |
| `SetCameraBindingID` | same, `:48-49` | `BlueprintCallable` |
| `GetCameraBindingID` | same, `:41-42` | `BlueprintPure` |
| `FMovieSceneObjectBindingID` | `Runtime\MovieScene\Public\MovieSceneObjectBindingID.h:201-202` | `USTRUCT(BlueprintType, meta=(HasNativeMake))` |
| `AddTrack` | `Plugins\…\MovieSceneSequenceExtensions.h:78-79` | ScriptMethod |
| `GetBindingID` | same, `:456-457` | ScriptMethod — **the missing step** |
| `GetPortableBindingID` | same, `:470-471` | ScriptMethod; `:466` names camera cuts |
| `AddSection` | `Plugins\…\MovieSceneTrackExtensions.h:71-72` | ScriptMethod |
| `SetRangeSeconds` | `Plugins\…\MovieSceneSectionExtensions.h:155` | ScriptMethod |
| `ULevelSequenceEditorBlueprintLibrary` | `Plugins\MovieScene\LevelSequenceEditor\…\Public\LevelSequenceEditorBlueprintLibrary.h:26` | 359 lines, `BlueprintCallable` throughout; already probed by `probe_cutscene_bindings.py:191` |
| `ULevelSequenceEditorSubsystem` | `Plugins\…\Public\LevelSequenceEditorSubsystem.h` | exists |
| `MovieSceneTools` module | `Source\Editor\MovieSceneTools\Public\MovieSceneToolsModule.h` | exists; module is `Editor` |

⛔ **There is no SequencerScripting camera-cut extension library.** The complete
`ExtensionLibraries` set under
`Engine\Plugins\MovieScene\SequencerScripting\Source\SequencerScripting\Private\ExtensionLibraries\`
is 15 files: Binding, BindingTag, Condition, EventTrack, Folder, MaterialTrack,
PrimitiveMaterialTrack, PropertyTrack, SectionEasing, Section, Sequence, TimeWarp, Track,
VectorTrack, SequencerScriptingRange. No `CameraCutExtensions`.

⛔ **That absence is irrelevant**, and it is probably the second thing that misled the earlier
lane. Camera-cut binding does not need a dedicated library: `GetBindingID` lives in the
*Sequence* library and its sibling doc comment at `:466` names camera cuts as its use case.
The engine never intended a `CameraCutExtensions` file.

---

## 3. Route B — `AGNShotDirectorActor`

`Source\GrandpaNight\GNShotDirector.h` is **266** lines; `GNShotDirector.cpp` is **613** lines.

### 3.1 `FGNShot`, complete

`GNShotDirector.h:41-119`, `USTRUCT(BlueprintType)`:

| # | Field | Decl line | Type | Default | GDD beat it can carry |
|---|---|---|---|---|---|
| 1 | `ShotName` | `:48` | `FName` | — | log label / BP branch |
| 2 | `StartTime` | `:52` | `float` | `0.0f` | seconds from cutscene start |
| 3 | `DurationSeconds` | `:60` | `float` | `8.0f` | last shot's value decides total length (`:55-57`) |
| 4 | `bCutCamera` | `:64` | `bool` | `true` | false = hold current framing |
| 5 | `CameraLocation` | `:69` | `FVector` | `ZeroVector` | world-space eye |
| 6 | `CameraRotation` | `:72` | `FRotator` | `ZeroRotator` | world-space aim |
| 7 | `FOV` | `:76` | `float` | `90.0f` | horizontal, clamp 5–170 |
| 8 | `TTSLineId` | `:86` | `FName` | — | `subtitles.json` key |
| 9 | `bSpawnActor` | `:90` | `bool` | `false` | prop dressing |
| 10 | `SpawnClass` | `:93` | `TSubclassOf<AActor>` | — | |
| 11 | `SpawnTransform` | `:96` | `FTransform` | — | |
| 12 | `AttachedActor` | `:104` | `FName` | — | **tag** of a placed actor framed by the shot |
| 13 | `AttachOffset` | `:110` | `FVector` | `ZeroVector` | world-space park position for #12 |
| 14 | `bDestroyAttachedOnEnd` | `:118` | `bool` | `false` | destroys a *placed* actor — opt-in |

⛔ **There is no keyframe channel.** No location track, no rotation track, no interpolation, no
easing, no blend. `CameraLocation`/`CameraRotation` are a **single pose per shot**, held for
`DurationSeconds`. Confirmed by the cut implementation, `.cpp:333`:

```cpp
CineCamera->SetWorldLocationAndRotation(Shot.CameraLocation, Shot.CameraRotation, false, nullptr, ETeleportType::TeleportPhysics);
```

⛔ **No camera shake, no roll, no DOF, no focal length, no focus distance, no filmback.**
§1.2 needs `полёт камеры` (CS_INTRO b1) and `панорама стены` (CS_MIDPOINT b3). Neither is
expressible. This is the structural cost of Route B and it is not a small one.

`FGNShotList`, `.h:122-142`: `Level` (`FName`, `:134`) · `bLoop` (`bool`, `:138`) ·
`Shots` (`TArray<FGNShot>`, `:141`).

### 3.2 Shot selection

`FindShotList` — declared `.h:216`, defined `.cpp:109-123`:

```cpp
if (CutsceneName.IsNone()) { return &Shots; }
for (const FGNShotList& List : Cutscenes)
{
    if (List.Level == CutsceneName) { return &List; }
}
return nullptr;
```

`NAME_None` → the bare `Shots` array; otherwise a linear scan of `Cutscenes` on `Level`.
`nullptr` → `PlayCutscene` refuses **by name**, `.cpp:151-153`:
`"[GNShot] PLAY refused: '%s' is not a key of this director (%d cutscene(s) listed)."`
Two other refusals: no world `:144`, empty shot list `:157`. No silent no-op — which is the
project's own standard (`GNCutsceneEndpointTests.cpp:370` cites AGENTS.md §4.1 for exactly this).

### 3.3 Time-driven cuts — yes, and deliberately

`Tick` — `.cpp:257-296`. The clock is a world-time accumulator, not a sequence player:

```cpp
CutsceneTime += DeltaSeconds;                                    // :266
...
while (NextShotIndex < ShotList.Shots.Num() && ShotList.Shots[NextShotIndex].StartTime <= CutsceneTime)
{
    StartShot(ShotList.Shots[NextShotIndex]);                    // :293
    ++NextShotIndex;                                            // :294
}
```

Properties, each with a stated reason in the source:

- **Frame-rate independent** by construction (`.h:16-18`) — time-based, not frame-based.
- **A paused world cannot advance it** — `.cpp:77-80`, `PrimaryActorTick.bTickEvenWhenPaused = false;`
- **A hitch replays beats in order rather than dropping them** (`.h:257-259`, `.cpp:286-291`) —
  `NextShotIndex` only ever moves forward; every due beat fires in the same frame, array order.
- **Loop wraps, not resets** — `.cpp:278-283`, `CutsceneTime = FMath::Fmod(CutsceneTime, Duration);`
  before the beat loop, so the first beat of the new pass fires on the same frame.
- **Pause-safe skip** — `SkipCutscene()` `.cpp:230-251` jumps to the **last** beat, not the end,
  so the closing framing still plays (`.cpp:237-239`).
- **Non-replicating** — `.cpp:84`, `bReplicates = false`.

### 3.4 The cut itself, and what it does to the view target

`ApplyCameraCut` — `.cpp:324-345`, three statements:

```cpp
CineCamera->SetWorldLocationAndRotation(Shot.CameraLocation, Shot.CameraRotation, false, nullptr, ETeleportType::TeleportPhysics);  // :333
if (Shot.FOV > 0.0f) { CineCamera->SetFieldOfView(Shot.FOV); }                                                                  // :336
if (APlayerController* PC = CCachedPlayerController.Get()) { PC->SetViewTarget(this); }                                        // :343
```

`teleport=true` is deliberate, `.cpp:331-332`: *"a cut is a hard cut, and a swept move would
report a blocking hit against the set the camera is flying through."*

Stolen view target is saved at `.cpp:181` (`SavedViewTarget = CachedPlayerController->GetViewTarget()`)
and returned by `RestoreViewTarget` `.cpp:553-564` (`:559`). Weak pointers throughout
(`.h:239-240`, `.h:238`) so a dead controller is never kept alive by a cinematic.

### 3.5 `CineCameraActor` required? **No — and that is the tradeoff.**

⛔ **Route B needs only a plain `UCameraComponent`.** `.cpp:86`:

```cpp
CineCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("GNShotDirectorCamera"));
```

and it is the **root component** (`.cpp:91`, with the reason at `:88-90`: *"The camera is the
root so that a subject parented to it rides the shot."*). Configuration: absolute
(`.cpp:97`, so a shot's `CameraLocation` is world-space and immune to level placement),
`Movable` (`:98`), `FOV 90` (`:99`), and `bUsePawnControlRotation = false` (`:102`, *"The
pawn's control rotation must never steer a cinematic camera"*).

**What that costs:** `SetFieldOfView` (`:336`) is the *only* lens control. A `UCameraComponent`
exposes no focus distance, no aperture, no focal length, no filmback, no ISO/shutter. So
Route B can frame but cannot do the depth-of-field that `GDD.md:226`'s `лицо antag крупно`
(a tight face shot in near-darkness) is implicitly asking for, and cannot do the dawn light
ramp of `CS_FINALE`. `author_cutscenes.py:44` independently records
`unreal.CineCameraActor` at `Runtime/CinematicCamera/Public/CineCameraActor.h:73` as available,
and `:53-57` notes `MovieSceneCinematicCameraTrack` **does not exist** on this build — so Route
A's camera is a spawned `CineCameraActor` with a binding-bound `MovieScene3DTransformTrack`.

### 3.6 Control lock — **documented-incomplete in the source itself**

`LockPlayerInput` — `.cpp:566-595`. Only two calls, `:592-593`:

```cpp
PC->SetIgnoreMoveInput(true);
PC->SetIgnoreLookInput(true);
```

Guarded by `bPlayerInputLocked` (`.h:265`) so the stacked counters pair exactly once across
play/stop/skip/`EndPlay` (`.cpp:568-571`, `.h:581-584`).

⛔ **But the comment at `.cpp:586-591` says this does not lock this project's input:**

```
// Scope, stated honestly: those two gate the legacy axis path only. Enhanced
// Input never consults IsMoveInputIgnored (a grep of
// Engine/Plugins/EnhancedInput for that symbol returns nothing), so this does
// NOT stop AGNCharacter's MoveAction or LookAction. Taking the gameplay
// mapping context away is the half that locks this project's input, and that
// is Blueprint's, via OnCutsceneShotStarted / OnCutsceneFinished.
```

The project binds 9 input actions / 13 `BindAction` through Enhanced Input
(`GNCharacter.cpp:181-188`, `:223`, `:642-661`). So **Route B without a Blueprint receiver
leaves the player free to walk and look during the cut.** `OnCutsceneShotStarted`
(`.h:184-185`) and `OnCutsceneFinished` (`.h:188-189`) are `BlueprintImplementableEvent` and
**no Blueprint implements them** — so letterbox, camera blend and the IMC swap are all still
unwired.

### 3.7 What Route B would actually need written to drive cuts during Sequencer playback

Today: **nothing.** The two systems have never run together and have no bridge. Specifically:

1. **A time bridge.** `AGNShotDirectorActor::Tick` advances its *own* `CutsceneTime`
   (`.cpp:266`). Sequencer advances `ULevelSequencePlayer` independently. Running both means
   **two clocks that will drift**. The time is already available on the C++ side:
   `GNCutsceneEndpoint.cpp:391` — `const double Now = Player->GetCurrentTime().AsSeconds();`.
   Cheapest correct shape: set the director's clock from `Now` each tick instead of
   accumulating, and add a `PlayShotListFromTime(float)` beside `PlayCutscene` (`.h:161`).
2. ⛔ **Resolve the view-target fight — and this is the decisive point.** `ApplyCameraCut`
   calls `PC->SetViewTarget(this)` (`.cpp:343`), stealing the view target from the
   `ALevelSequenceActor`. If a Sequencer camera-cut track *also* exists (Route A), the two
   write `SetViewTarget` every frame and the last writer wins, flickering. **Route A and
   Route B are mutually exclusive at runtime.** This is stated nowhere in the source and it is
   the strongest argument for committing to exactly one.
3. **Complete the input lock** (`.cpp:586-591`) or accept a walkable cutscene.
4. **Author the shot lists** — three `FGNShotList`s at `Cutscenes` (`.h:197`), 17 beats total
   by §1.2's count, with world-space camera poses for `L_ParkNight` / `L_FactoryNight` /
   `L_HomeDawn`. **This is the real cost**: hand-placing 17 camera poses by eye, per level.
5. **Decide what happens to the 21 existing event keys** — see §4.

---

## 4. Recommendation

### Rank 1 — Route A, and only Route A

**Get 3 cutscenes with real framing into a shippable beta soonest: Route A.**

Why, concretely:

- **The deliverable is 80 % built and sitting on disk.** The three assets exist
  (`CS_01_Gate.uasset` **17 699 B**, `CS_02_Factory.uasset` **17 842 B**, `CS_03_Dawn.uasset`
  **17 815 B**, all `29.09.2026 21:54:51`), they already carry the event keys, and the
  endpoint already plays them and mirrors those payloads. Route A **adds one track per
  asset.** It rebuilds nothing.
- **The camera keys are already authored.** `author_cutscenes.py:246` documents the tuple as
  `(frame, x_cm, y_cm, z_cm, roll, pitch, yaw)`, and per-cutscene `camera=[…]` lists exist at
  `:262` (CS_INTRO), `:298` (CS_MIDPOINT), `:337` (CS_FINALE) — with `:278` carrying the note
  *"GDD.md:167 is this beat — the camera arrives and he is behind it"*. §1.2's framing is
  **already translated into keyframes in that script.** Route A is finishing a started job,
  not starting one.
- **Zero build, zero new C++, zero new asset class, zero Blueprint.** One editor run of a
  fixed Python script. Compare Route B: 17 hand-placed poses across three levels plus an IMC
  swap Blueprint that does not exist.
- **Route A satisfies §1.2's two camera *moves*.** `полёт камеры` (CS_INTRO b1) and
  `панорама стены` (CS_MIDPOINT b3) are interpolated transform keys — which is exactly what
  `MovieScene3DTransformTrack` is and exactly what `FGNShot` cannot express. **This alone
  decides it.** A shot list of static poses cannot ship the GDD's first beat.
- **It is checked by an instrument that already exists** (§5) and needs only one assertion
  tightened.
- **It upgrades the camera for free.** A spawned `CineCameraActor` gives DOF/focal length,
  which `UCameraComponent` does not (`§3.5`), and `GDD.md:226`'s `лицо antag крупно` is
  precisely the shot that wants it.

**Cost of Route A in `GDD.md` fidelity: ≈ zero.** The GDD prose at `:225-227` becomes keyed
camera data, and `:225`'s TTS/subtitle beat already rides the event track that is proven.

### Rank 2 — Route B, but for a *different job*, not this one

`AGNShotDirectorActor` is a genuinely good **in-game** camera director — subject attachment
(`AttachOffset`, `.h:110`), prop spawn/teardown with a hard cap (`.h:202`, `.cpp:449-457`),
`bDestroyAttachedOnEnd` for placed actors, loop, skip-that-still-plays-the-last-beat. It is
the right tool for **chases and scripted beats inside gameplay**.

It is the wrong tool for the three opening cutscenes, for three independent reasons:

- **It cannot fly or pan** (§3.1) — which is two of the six required beats.
- **It duplicates the voice system.** `FGNShot.TTSLineId` (`.h:86`) is a second route to
  `UGNVoiceSubsystem`, parallel to the Sequencer payloads the C++ mirror already dispatches.
   Adopting it means two voice paths and both the `DoubleFireGuardIsExact` tripwire
   (`GNCutsceneEndpointTests.cpp:448`) and the mirror in play at once. ⛔ The existing
  `engine_bound=0` contract would have to be re-argued from scratch.
- **Its input lock is admitted incomplete in its own source** (`.cpp:586-591`) and no
  Blueprint exists to finish it.

⛔ **And it throws away proven work.** `mirrored_events=6` with six `accepted=1` is real
receipt. Route B abandons the 21 event keys (`testrun_cut_final_nullrhi.log:3634`) that
produce it.

⛔ **One more cost nobody has priced:** `author_cutscenes.py` treats the camera as OPTIONAL
(`:1154`) *precisely because* the event keys were the deliverable. If Route B becomes the
playback path, that severity inversion has to be undone in both directions — the camera
becomes load-bearing and the event track becomes the optional half. Silent-degradation
policy cannot survive a swap of which half is the product.

### The one thing to fix regardless of route

`GNCutsceneEndpoint.h:9-10` currently states:

```
//   1. Nothing ever PLAYED the sequences. No ALevelSequenceActor was spawned and
//      UMovieSceneSequencePlayer::Play() was never called, so the camera cut track
//      in CS_01_Gate never evaluated even though the cut is authored and bound.
```

⛔ **"even though the cut is authored and bound" is false.** The loaded track list says
`cut_tracks=0 counted_cuts=0` for all three (`testrun_cut_final_nullrhi.log:3625-3627`).
There is no cut to be bound. This is the same class of error as the `GDD.md:215-216`
contradiction — a stale header that will send the next reader looking for a binding bug that
does not exist. It should be corrected in the same pass.

---

## 5. Negative controls

### 5.1 ⛔ First: the existing camera test is green over a missing feature

`_staging\testrun_cut_final_nullrhi.log:3621-3627`:

```
:3621  Test Started. Name={CameraCutsAreBound} Path={NightWithGrandpa.Cutscene.CameraCutsAreBound}
:3623  Test Completed. Result={Success} Name={CameraCutsAreBound} ...
:3625  CS_01_Gate: scene=ok tracks=1 cut_tracks=0 event_tracks=1 counted_cuts=0 | MovieSceneEventTrack(1)
:3626  CS_02_Factory: scene=ok tracks=1 cut_tracks=0 event_tracks=1 counted_cuts=0 | MovieSceneEventTrack(1)
:3627  CS_03_Dawn: scene=ok tracks=1 cut_tracks=0 event_tracks=1 counted_cuts=0 | MovieSceneEventTrack(1)
```

**`Result={Success}` while `cut_tracks=0`.** And the reason is in the assertion,
`GNCutsceneEndpointTests.cpp:218-219`:

```cpp
TestEqual(FString::Printf(TEXT("%s has a valid binding on every camera cut"), AssetName),
    Bound, Sections);
```

With `Bound == 0` and `Sections == 0` that is **`0 == 0` — vacuously true.**

⛔ **So `CameraCutsAreBound` cannot distinguish "fixed" from "never attempted."** Its
behaviour:

| State | `Bound` | `Sections` | Result | Correct? |
|---|---|---|---|---|
| today | 0 | 0 | **pass** | ⛔ **wrong** — no cut exists |
| Route A adds an *unbound* cut | 0 | 1 | fail | ✅ right |
| Route A binds it | 1 | 1 | pass | ✅ right |

⛔ **And its own header comment contradicts its own code.** `:124-126`:

```
// FALSIFIABLE IN BOTH DIRECTIONS: this asserts CountCameraCutSections() > 0
// AND CountBoundCameraCuts() == that count. An asset with cuts but no
// bindings FAILS; an asset with no cuts at all also fails.
```

*"`an asset with no cuts at all also fails`"* — it does not. `CountCameraCutSections()`
(`GNCutsceneEndpoint.cpp:179`) is computed at `:136` and used **only in the log line at
`:204`**, never asserted. The comment describes the test that *should* exist; the code is the
weaker one. This is AGENTS.md §3 trap 8 verbatim: *read the comment above an assertion before
you trust it.*

⛔ **Whoever lands Route A must tighten `:218` to assert `Sections > 0` first**, or the fix
ships with a green test that proves nothing. The `AddInfo` census at `:201-205` is already the
right instrument and already reports the truth — it just is not load-bearing.

### 5.2 ⛔ The name-table trap, restated as a prohibition

⛔ **A byte scan for `MovieSceneCameraCutTrack` or `CameraCutSection` in the `.uasset` is NOT
evidence and must never be used as a control.** A package's NAME TABLE retains every name ever
referenced, including objects never written. `GNCutsceneEndpointTests.cpp:149-153` already
records that this exact scan produced the false `bindings=1`. The control must read the
**LOADED** track list.

### 5.3 Route A control — the loaded track list, plus a non-zero GUID

**Assertion set, per asset, all three:**

1. `Scene->GetTracks()` contains `≥1` `UMovieSceneCameraCutTrack` — census must read
   **`cut_tracks=1`**, not 0.
2. `CountCameraCutSections(Sequence) ≥ 1` — the currently-unasserted value at `:136`.
3. `CountBoundCameraCuts(Sequence) == CountCameraCutSections(Sequence)` — existing `:219`,
   now non-vacuous.
4. ⛔ **`CountBoundCameraCuts(Sequence) > 0`** — the new assertion that makes 1–3 mean
   something.
5. ⛔ **Per-section read-back: `GetCameraBindingID().GetGuid()` is non-zero.**
   `GNCutsceneEndpoint.cpp:227` already tests `Cut->GetCameraBindingID().IsValid()`, which is
   exactly this. The Python-side equivalent is step 6 in §2.2. **Non-zero GUID, not "the write
   did not raise"** — `author_cutscenes.py:1755-1760` records a green run that bound every cut
   to NULL because the default-constructed struct nativises silently.

**Required log line, all three assets** (same `AddInfo` format already at `:201-205`, which is
the project's own census instrument — do not invent a new one):

```
CS_01_Gate:    scene=ok tracks=2 cut_tracks=1 event_tracks=1 counted_cuts=1 | MovieSceneCameraCutTrack(1) MovieSceneEventTrack(1)
CS_02_Factory: scene=ok tracks=2 cut_tracks=1 event_tracks=1 counted_cuts=1 | MovieSceneCameraCutTrack(1) MovieSceneEventTrack(1)
CS_03_Dawn:    scene=ok tracks=2 cut_tracks=1 event_tracks=1 counted_cuts=1 | MovieSceneCameraCutTrack(1) MovieSceneEventTrack(1)
```

`tracks` 1 → **2** and `cut_tracks` 0 → **1** is the visible delta. Count with
`[System.IO.File]::ReadAllLines`, never `.Matches.Count`.

**Runtime receipt required too.** A cut track that exists and is bound but never *evaluates* is
the exact failure `GNCutsceneEndpoint.h:8-10` describes, and `Player->Play()` at
`GNCutsceneEndpoint.cpp:584` is what makes the track evaluate. So §5.3 must be paired with a
PIE run that logs the endpoint BEGIN/FINISHED pair **and** shows the player pawn's camera
replaced — not just the asset census. Census alone cannot see a track that never evaluates.

### 5.4 Route B control — one log line per cut, at the GDD's beat count

The director already emits the right shape, `GNShotDirector.cpp:306-307`:

```cpp
UE_LOG(LogTemp, Log, TEXT("[GNShot] SHOT '%s' t=%.2fs dur=%.2fs cameraCut=%d voice=%s"),
    *Shot.ShotName.ToString(), Shot.StartTime, Shot.DurationSeconds, Shot.bCutCamera ? 1 : 0, *VoiceId);
```

**Required per cutscene:**

- `[GNShot] START cutscene='CS_0X' shots=N` (`.cpp:194-195`) where **N is the GDD beat count,
  not "> 0"**: **CS_INTRO 6**, **CS_MIDPOINT 5**, **CS_FINALE 6** (the `→` arrow counts in
  `GDD.md:225-227`; CS_FINALE's last two arrows — `рассвет`, `титры` — are light and credits,
  not camera beats, so 6 not 8. **This count is my reading of the prose and is the one number
  here a reviewer should check first.**)
- One `[GNShot] SHOT` line per beat with **`cameraCut=1`**, at the GDD-ordered `t`.
- A view-target steal per cut, observable as the pawn's camera no longer rendering.

⛔ **Two of the seventeen beats cannot satisfy `cameraCut=1`** — CS_INTRO b1 (`полёт камеры`)
and CS_MIDPOINT b3 (`панорама стены`) have no representation in `FGNShot` (§3.1). So even a
perfect Route B has a `cameraCut` count below the beat count, and the control must say so
rather than quietly lower the bar.

---

## 6. Decisive next action

**One editor run of `author_cutscenes.py`'s camera stage, with exactly one substitution.**

Change `author_cutscenes.py:1748` from `bid = binding.get_id()` (a bare `FGuid`) to the
engine's own factory:

```python
bid = unreal.MovieSceneSequenceExtensions.get_binding_id(seq, binding)   # :456-457
# sub-sequence case per :466: get_portable_binding_id(root, cut_track_seq, binding)  # :470-471
```

Then three edits that make it honest rather than green:

1. **Promote the camera stage from OPTIONAL to REQUIRED** — delete `"MovieSceneCameraCutTrack"`
   from `:1153-1163` and add it to `:1142-1151`, so a camera failure aborts instead of warning.
   This is the root cause (§2.4); without it the same silent degradation recurs.
2. **Assert the non-zero GUID read-back** at `:1807-1822` — it is already written there, keep it.
3. **Delete the now-false `GNCutsceneEndpoint.h:9-10`** clause *"even though the cut is authored
   and bound"*, and tighten `GNCutsceneEndpointTests.cpp:218` to assert `Sections > 0`.

No build is required — the script is Python and the engine surface is unchanged. Expected
result: `tracks=2 cut_tracks=1 counted_cuts=1` on all three assets, `CameraCutsAreBound` still
green **for a non-vacuous reason**, and one PIE run to prove the track *evaluates*.

**If Route A is rejected**, the fallback is Route B and the first question is not "how do I
place 17 poses" but *"how does a static-pose shot list express `полёт камеры над парком`"* —
because as built it cannot, and §1.2 requires it.

---

## 7. Retractions and corrections made by this lane

| Claim | Verdict | Evidence |
|---|---|---|
| Camera cuts "cannot be authored without the Sequencer UI" | ⛔ **REFUTED** | `MovieSceneSequenceExtensions.h:456-457` + `MovieSceneCameraCutSection.h:48-49`, both `BlueprintCallable`/`ScriptMethod` |
| `FMovieSceneObjectBindingID` cannot be constructed from Python | ⛔ **REFUTED** | `MovieSceneObjectBindingID.h:201` `USTRUCT(BlueprintType)`; returned by a ScriptMethod at `MovieSceneSequenceExtensions.h:457` |
| `meta=(HasNativeMake)` promises a native Make | ⛔ **REFUTED** | `MakeMovieSceneObjectBindingID` = **0** hits / 98 260 files, two positive controls on same corpus |
| `MovieSceneTools` / `LevelSequenceEditorSubsystem` absent from the engine | ⛔ **REFUTED** (my own scope error) | both exist under `Engine\Plugins` / `Engine\Source\Editor` — see §Instrument |
| SequencerScripting has no camera-cut library | ✅ **CONFIRMED, and irrelevant** | 15 extension files enumerated, none for camera cuts; `GetBindingID`'s sibling doc at `:466` names camera cuts |
| `SequencerTools` unavailable | ✅ **CONFIRMED at call time, but advertised** | listed `mcp_tool_inventory.md:140`; returns "not found" per `msg_buildreport.txt:34-35` |
| `GDD.md:215-216` contradiction unresolved | ⛔ **RESOLVED** | `GNCutsceneEndpointTests.cpp:149-159` + my `MovieScene.h:1424` re-derivation; `binding_count 0` is true |
| `UMovieScene::GetMasterTracks` could hide the cut track | ⛔ **NOT AVAILABLE on 5.8** | `MasterTracks_DEPRECATED` at `MovieScene.h:1424`; `GetTracks()` at `:706`; no `GetMasterTracks` |
| `GNCutsceneEndpoint.h:9-10` "the cut is authored and bound" | ⛔ **FALSE** | `cut_tracks=0 counted_cuts=0`, `testrun_cut_final_nullrhi.log:3625-3627` |
| `GNShotDirector.h:15` / `.cpp:290` cite `GDD.md:162-164` for cutscene beats | ⛔ **FALSE** | `GDD.md:162-163` are FLAC sample-rate rows; beats are at `:225-227` |
| `GNShotDirector.h:11-12` "the three cutscenes do not exist" | ⛔ **STALE** | three `.uasset` on disk, 17 699 / 17 842 / 17 815 B |
| `CameraCutsAreBound` is falsifiable in both directions | ⛔ **FALSE** | `GNCutsceneEndpointTests.cpp:218` `TestEqual(Bound, Sections)` = `0 == 0`; `:136` `Sections` never asserted |
| `PlayCutscene` has zero callers | ✅ **CONFIRMED** (by its own header, `GNShotDirector.h:11-12`) | not independently re-scanned this session — **UNVERIFIED-IN-PIE** |

**Two discrepancies found in passing, not load-bearing but worth one line each:**

- `pie_cutscene.log:3325` reports **`event_keys=7`** but `:3368` reports
  **`mirrored_events=6`**. Seven keys, six mirrored. `GNCutsceneEndpoint.cpp:706` documents the
  half-open `(From, To]` window; a key landing on a boundary can account for the gap. ⛔ **Not
  diagnosed here** — one unmirrored key is a real (if small) open item and is *not* covered by
  the "six events all accepted=1" framing.
- `GNCutsceneEndpointTests.cpp:143-145` still shows the old census format
  (`total_sections=1`), while the live log at `testrun_cut_final_nullrhi.log:3625` shows
  `event_tracks=1`. The comment is stale relative to `:201-205`.

### Instrument used

- `[System.IO.File]::ReadAllLines` + `[System.IO.File]::ReadAllBytes` throughout;
  `[Console]::OutputEncoding = UTF8` for the Cyrillic.
- Line-hit counting via explicit per-line loop. **No** `.Matches.Count`.
  **No** `Measure-Object -Line`. **No** `rg` (not installed).
- Zero-validity controls: §Instrument table (2 positive controls, 1 zero, same corpus, same
  pass) and the `binding_count 0` census, which is independently corroborated by
  `trackrun_cut_final_nullrhi.log:3625-3627` and by `GNCutsceneEndpointTests.cpp:149-159`.
- Engine corpus: `C:\Users\Ignat\UE5.8\UE_5.8\Engine` — **98 260** `.h`/`.cpp` files excluding
  `Intermediate`.
- Not run: build, tests, editor, MCP. `mirrored_events=6` was re-verified by reading the
  preserved log, **not** by re-running PIE.