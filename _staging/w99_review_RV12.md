# W99 / RV12 — fresh-eyes review: cutscene endpoint + receiver

Date: 2026-12-06. Lane: RV12. Engine authority: `E:\fortnite\UE_5.9` (all engine
citations below were read from that tree this session).

**Contract:** read-only lane. No source file was edited, renamed, deleted or created.
This report is the only file written. No build, no editor, no commit, no test run.

## Scope read in full this session

| File | Lines |
|---|---|
| `Source/GrandpaNight/GNCutsceneEndpoint.cpp` | 1060 |
| `Source/GrandpaNight/GNCutsceneEndpoint.h` | 414 |
| `Source/GrandpaNight/GNCutsceneReceiver.cpp` | 877 |
| `Source/GrandpaNight/GNCutsceneReceiver.h` | 235 |

Also read: `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp`; the three cooked tables
`CutsceneScripts/CS_01_Gate.json`, `CS_02_Factory.json`, `CS_03_Dawn.json`;
`_staging/build/bake_cutscene_scripts.py`; `_staging/build/author_cutscenes.py`; the
`SpawnCutsceneEndpoint` / `IsCutscenePlaying` sites in `GrandpaNightGameMode.cpp`.

Engine sources consulted: `LevelSequencePlayer.cpp/.h`, `MovieSceneSequencePlayer.cpp/.h`,
`MovieScene.h`, `MovieSceneEventTriggerSection.cpp`, `MovieSceneEvent.h`,
`UObjectIterator.h`, `Parse.cpp`, `ConsoleManager.cpp`, `Enum.cpp`, `Casts.h`,
`RangeBound.h`.

---

## Findings

### F1 — HIGH (dev console; undefined behaviour, likely crash). `TObjectIterator` is self-initialised.

- **File:line** — `Source/GrandpaNight/GNCutsceneReceiver.cpp:855`

  ```cpp
  for (TObjectIterator<UGNCutsceneReceiver> It(It); It; ++It)
  ```

- **What is wrong.** The initializer names the variable being declared, so this is
  self-initialisation: the implicitly generated copy constructor (TObjectIterator declares
  no copy constructor — `UObjectIterator.h:469-495`) copies an *uninitialised*
  `TObjectIteratorBase` (`UObjectIterator.h:346-431`). For a non-`UObject` element type the
  base holds `FLocalObjectArrayIterator` (`UObjectIterator.h:258-274`), which owns a
  `TArray<UObject*> ObjectArray` and an `int32 Index`. Copying it reads indeterminate
  values, and the temporary's destructor then destroys a `TArray` built from garbage.
  That is UB by the language rule; in practice it means the loop may dereference a garbage
  object pointer at `:860` (`Receiver = *It`) and the command may crash on entry or on
  scope exit.
- **Concrete failure scenario.** The documented acceptance path
  `gn.cutscene.event PlayVoiceLine grandpa_02` (`:832`) can crash the dev process the
  first time it is invoked, or silently iterate garbage and call
  `HandleCutsceneEvent` on a bogus `UGNCutsceneReceiver*` (`:876`). It can also skip the
  intended "no receiver" warning at `:864-868`.
- **Spec evidence.** Every other `TObjectIterator` in this project uses the
  default-constructor idiom: `GNSpatialDownmix.cpp:756`, `:840`;
  `GNAudioDirectorTests.cpp:859`, `:2762`; `GNAudioFootstepTests.cpp:237`. The zero-arg
  constructor is `explicit TObjectIterator(EObjectFlags = RF_ClassDefaultObject, ...)`
  (`UObjectIterator.h:482-485`).
- **Fix.** `for (TObjectIterator<UGNCutsceneReceiver> It; It; ++It)`.
- **Confidence.** High (language rule + engine storage layout inspected). Whether MSVC
  warns under this project's warning level is unknown; it does not change the UB.

### F2 — HIGH (latent; silent total event loss). The playback-range clamp mixes seconds with tick frames.

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:988` and `:996-998`

  ```cpp
  const double KeySeconds = static_cast<double>(Times[Index].Value) / FramesPerSecond;   // :988, seconds
  const double ClampedKey = FMath::Clamp(KeySeconds,
      static_cast<double>(Range.GetLowerBound().GetValue().Value),                      // ticks
      static_cast<double>(Range.GetUpperBound().GetValue().Value));                     // ticks
  ```

- **What is wrong.** `KeySeconds` is in seconds (`:947` divides tick frames by the tick
  rate). `Range` is `TRange<FFrameNumber>` and its bounds are **tick-resolution frames**
  (`MovieScene.h:805-809`; the engine converts them with
  `ConvertFrameTime(SrcStartFrame, TickResolution, DisplayRate)` before use —
  `MovieSceneSequencePlayer.cpp:985-995`, and again at `:645-646`). The clamp therefore
  compares a number of seconds against a number of frames.
- **Concrete failure scenario.**
  - Shipped assets: playback range `[0 .. 216000]` ticks (0..9 s at 24 kHz). Lower = 0, so
    the clamp is inert; Upper = 216000 s, so the upper clamp can never bind. A key
    authored past the playback end fires late instead of being clamped to the end — the
    one job the clamp exists for.
  - Any sequence re-authored or retimed with a non-zero playback start (representable and
    normal: `UMovieScene::SetPlaybackRange(FFrameNumber Start, int32 Duration, …)`,
    `MovieScene.h:1011`) makes `FMath::Clamp(0.0, 24000.0, …)` return **24000 seconds**
    for every key before 24 000 s, i.e. all of them. Every event then lands in the far
    future and is never mirrored. The failure is silent: the mirror returns 0 and the
    FINISHED line reports `mirrored_events=0`.
- **Spec evidence.** `MovieScene.h:805-809`; `MovieSceneSequencePlayer.cpp:985-995`,
  `:645-646`. The file's own comment at `:939-944` correctly identifies the range as
  frames but never converts it.
- **Fix.** Divide both bounds by `FramesPerSecond` (or convert tick→display and then
  divide) before clamping.
- **Confidence.** High.

### F3 — HIGH (latent; wrong payload and duplicated `event_index`). A section-local key index is passed where a flattened index is required.

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:963` and `:1020`
  (the log lines at `:1047`/`:1054` reuse the same value).

- **What is wrong.** `GatherEventKeys` explicitly builds a **flattened**
  `(section, key-index-within-section)` array (`:100-120`; its own comment says
  "Flattened (section, index) pairs so an event index is stable across sections"). In the
  mirror loop `Index = Pair.Value` (`:963`) is the key's index **inside its own section**.
  `DescribeEventPayload(Asset, Index, …)` (`:1020`) interprets its argument as an index
  into the flattened array (`Keys[EventIndex]`, `:359-373`). The two agree only while
  there is exactly one trigger section.
- **Concrete failure scenario.** A sequence with two event-trigger sections (e.g. a second
  section added for a later beat) makes the second section's key 0 read the **first**
  section's key 0 payload: the wrong voice line or flag is dispatched at the right time,
  and the log prints duplicate `event_index` values. The header's own criterion
  (`GNCutsceneEndpoint.h:226-228`: the dispatched index set must be
  `{0 .. event_keys-1}`, each once) becomes unsatisfiable.
- **Spec evidence.** The two function contracts above; `CountEngineBoundEvents`
  (`:323-341`) uses `Pair.Value` correctly because it stays inside `Pair.Key`, which
  shows the flattening exists and is simply not applied at `:1020`.
- **Fix.** Enumerate the flattened position explicitly (a counter over
  `0 .. Keys.Num()-1`), or change `DescribeEventPayload` to take `(Section, KeyIndex)`.
- **Confidence.** High. Latent today: all three shipped assets have one trigger section
  and 7 keys each (`CutsceneScripts/*.json` declare `"event_keys": 7`;
  `bake_cutscene_scripts.py:144-149` warns if more than one channel ever appears).

### F4 — MEDIUM (incorrect log evidence). The PLAN line names the previous cutscene.

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:806` vs `:811`; body at
  `:838-845` (prints `ActiveCutsceneName` at `:842`).

- **What is wrong.** `LogPlaybackPlan(...)` runs **before**
  `ActiveCutsceneName = CutsceneName` (`:811`). On the first playback the PLAN line reads
  `cutscene='None'`; on a replay it names the cutscene played before. The script-table
  PLAN at `:775` prints `CutsceneName` directly and is correct, so the two routes log
  different names for the same playback.
- **Additional inconsistency.** `GNCutsceneEndpoint.h:212` documents `ActiveCutsceneName`
  as "the cutscene most recently asked for"; it is assigned only on success, so every
  refusal leaves it stale.
- **Concrete failure scenario.** Anyone (human or agent) auditing a PIE log takes
  `cutscene='…'` on the PLAN line as the identity of the playback and matches it to the
  wrong asset, or concludes the endpoint did not identify itself. This project treats log
  lines as receipts (`AGENTS.md` §2.4: a citation is `full-filename.log:LINE` plus the
  exact text, verified in-session); a receipt naming the wrong subject is exactly the
  failure that rule exists to prevent.
- **Fix.** Assign `ActiveCutsceneName` immediately after the `NAME_None` check
  (`:638-644`), before any refusal; keep or drop the later assignment.
- **Confidence.** High (statement order is explicit in the source).

### F5 — MEDIUM (cooked route drops rows silently; a dropped `GN_InputFree` soft-locks the player).

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:445-475`. Silent drops at
  `:448-451` (non-object row) and `:455-459` (row missing numeric `index`/`time_seconds`);
  only an empty result is caught, at `:477-481`.

- **What is wrong.** The file's declared metadata — `"event_keys": 7` in all three tables
  (`CutsceneScripts/CS_01_Gate.json:7`, and the same line in the other two), plus
  `cutscene` and `source_asset` — is never read, never compared to the parsed rows, and
  never compared to `CountEventKeys(asset)`.
- **Concrete failure scenario.** A stale or hand-edited table whose `GN_InputFree` row
  (CS_01_Gate row `index=2`) is malformed loads with 6 rows, plays every other beat, and
  leaves the player input-locked for the rest of the night. Nothing warns:
  `ScriptTableEventCount` is 6, the cutscene reaches FINISHED, and `mirrored_events`
  simply reports the smaller number. A table generated from an older asset plays the
  wrong beat pattern with equal silence.
- **Spec evidence.** The header's own criterion (`GNCutsceneEndpoint.h:226-228`, equality
  against `CountEventKeys`) is the intended guard but is applied only to the asset route;
  `bake_cutscene_scripts.py:194-244` writes and read-back-checks `event_keys`, so the data
  needed to validate the table is present and unused at runtime.
- **Fix.** Count skipped rows and warn/refuse on any; refuse when the parsed count differs
  from the declared `event_keys` or from `CountEventKeys(asset)`.
- **Confidence.** High.

### F6 — LOW-MEDIUM (spawn/lifetime). The engine-spawned `ALevelSequenceActor` is never destroyed.

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:680-693` (spawn and store),
  `:714-716`, `:729-731`, `:792-794` (refusal cleanup), `:821-836` (`StopCutscene`),
  `:660-665` (stop before replay).

- **What is wrong.** `ULevelSequencePlayer::CreateLevelSequencePlayer` spawns an
  `ALevelSequenceActor` into the world with `RF_Transient`, then `FinishSpawning`
  (`LevelSequencePlayer.cpp:64-85`). The endpoint keeps it in `SequenceActor` (`:693`), but
  every refusal path and every replay only calls `Player->Stop()` and nulls the pointers —
  `OutActor->Destroy()` is never called. The world keeps the actor in the level's actor
  list, so it survives until level unload.
- **Concrete failure scenario.** Each refused play (for example a missing script table in
  a dev build, `:792-798`) and each replay leaves a stopped `ALevelSequenceActor` holding
  a sequence player and a sequence reference. One dropped actor per night is
  player-invisible; a PIE/dev session that retries or replays cutscenes accumulates them.
  It also produces the multi-actor state the header warns against at `h:146-149` ("two of
  them would both mirror and the payloads would fire twice").
- **Fix.** `OutActor->Destroy()` on every refusal path and before replacing on replay (or
  reuse the existing actor and re-point its player).
- **Confidence.** High on mechanism; impact low.

### F7 — LOW (return contract). `Play()` is not verified; `bPlaying`/`return true` are unconditional.

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.cpp:809-818` (`bPlaying = true`
  at `:812`, `Player->Play()` at `:816`, `return true` at `:818`).

- **What is wrong.** `ULevelSequencePlayer::Play()` returns void, and `PlayInternal`
  (`MovieSceneSequencePlayer.cpp:311`) can early-return without playing: an observer that
  cannot observe the sequence, a queued latent action, or `!CanPlay()`
  (`ULevelSequencePlayer::CanPlay()` is `return World.IsValid();`,
  `LevelSequencePlayer.cpp:165-168`). The endpoint then has `bPlaying=true`; the next Tick
  polls `!Player->IsPlaying()` and logs FINISHED with `mirrored_events=0` — a success line
  for a cutscene that never started.
- **Spec evidence.** `GNCutsceneEndpoint.h:163-165`: "It never returns true for a cutscene
  that did not start".
- **Concrete failure scenario.** Any of the early-return conditions above turns the lane's
  central guarantee into a false success. Not reachable with the shipped standalone setup;
  latent.
- **Fix.** After `Play()`, if `!Player->IsPlaying()`, log a Warning, set
  `LastRefusalReason`, clear `bPlaying` and return false.
- **Confidence.** High on the code path; the concrete trigger is unproven for this title.

### F8 — LOW (accepted counter honesty). A refused input lock is reported `accepted=1` and counted.

- **File:line** — `Source/GrandpaNight/GNCutsceneReceiver.cpp:626-635` (`return true` at
  `:634`); the refusal is at `:691-701`.

- **What is wrong.** For `GN_InputLocked`/`GN_InputFree`, `ApplyGameplayFlag` calls
  `SetPlayerInputLocked` (void) and unconditionally returns true. When there is no player
  controller, `SetPlayerInputLocked` logs `cutscene input lock refused
  reason=no-player-controller` and leaves the state unchanged — but the caller reports
  success, the mirror logs `accepted=1` (`GNCutsceneEndpoint.cpp:1046-1048`), and
  `MirroredEventCount` credits the key.
- **Spec evidence.** `GNCutsceneReceiver.h:146-147`: "Returns false for a refused payload,
  and a refusal ALWAYS logs."
- **Concrete failure scenario.** A cutscene that begins before the player controller
  exists logs a refused lock and an accepted key in the same window; the "was the player
  locked?" evidence contradicts itself while `MirroredEventCount == CountEventKeys` still
  passes. The receiver's own `locked=0` field at `:631-633` is the only honest signal.
- **Fix.** `return bPlayerInputLocked == bLocked;` after the call, treating an idempotent
  no-op as success and documenting that choice.
- **Confidence.** High.

### F9 — LOW (the documented dev command cannot be invoked as documented). `""` terminates console parsing.

- **File:line** — `Source/GrandpaNight/GNCutsceneReceiver.cpp:832-835` (examples),
  `:840-841` (help text: `Unused arguments are ""`), dispatch at `:876`.

- **What is wrong.** The console manager builds the argument array with
  `while (FParse::Token(It, Arg, false))`
  (`Runtime/Core/Private/HAL/ConsoleManager.cpp:3163`), and `FParse::Token` returns
  `Arg.Len() > 0` (`Runtime/Core/Private/Misc/Parse.cpp:1017-1018`). An empty quoted token
  therefore parses to an empty string **and terminates the loop**.
  `gn.cutscene.event SetGameplayFlag "" "" GN_InputLocked` arrives as a single argument.
- **Concrete failure scenario.** The documented acceptance path for `SetGameplayFlag`
  refuses with `empty-Flag`; the `GN_ScareArmed 0.75` example fails the same way. Only the
  two examples with no empty middle arguments (`:832-833`) work.
- **Fix.** Switch to named arguments (e.g. `Flag=GN_InputLocked Value=0.75`), or accept
  and map a documented placeholder, or document the limitation and provide a command shape
  that does not require positional gaps.
- **Confidence.** High (engine tokenizer source).

### F10 — LOW (claim without a test; wrong refusal-token list).

- **File:line** — `Source/GrandpaNight/GNCutsceneEndpoint.h:302-304` and `:299-300`.

- **What is wrong.** The header says `LoadScriptTable` exists "so the packaged route has a
  headless test". A search this session for `LoadScriptTable`, `ScriptTablePath` and
  `bPreferScriptTable` under `Source/GrandpaNight/Tests/` returns **0 hits**, so the cooked
  route's parse — the part that must work in a packaged build — has no test at all.
  Separately, the documented refusal list includes `script-table-unreadable`, which the
  implementation never emits; it emits `script-table-name-none` (`:419`),
  `script-table-missing` (`:426`), `script-table-malformed` (`:434`, `:441`) and
  `script-table-empty` (`:479`).
- **Concrete failure scenario.** The next reader trusts the header and assumes the suite
  covers the packaged parse; it does not. This is the claim-shaped-as-evidence failure the
  project docs warn about (`AGENTS.md` §2.6, §3 trap 5).
- **Fix.** Add the test or correct the header; align the token list.
- **Confidence.** High (grep output above).

### F11 — LOW (cleanup; no behaviour change).

- **Unused includes** — `GNCutsceneEndpoint.cpp:5`
  (`GameFramework/PlayerController.h`, 0 references) and `:17` (`GNShotDirector.h`; the
  only match is a comment at `:630`, not the type).
- **Wrong UCLASS meta** — `GNCutsceneEndpoint.h:151` declares
  `meta = (BlueprintSpawnableComponent)` on an `AActor`; the meta is meaningful on
  components only.
- **Indentation** — `GNCutsceneReceiver.cpp:141-190`: the enum-loop body and the mismatch
  block sit four levels deeper than the enclosing scope. Braces are balanced and the logic
  is correct (the `_MAX` by-name skip at `:181-184` is right for a namespaced UENUM:
  `UEnum::GetNameStringByIndex` strips the `EnumName::` prefix,
  `Runtime/CoreUObject/Private/UObject/Enum.cpp:770-782`), but the block reads as wrongly
  nested in the one function whose comments document three wrong hypotheses.
- **Confidence.** High.

---

## What was checked and found sound (focus areas)

1. **The `(From, To]` window and exactly-once.** The seed
   `FirstWindowOpenBoundSeconds = -1.0e9` (`GNCutsceneEndpoint.h:335`) plus the predicate
   `KeySeconds > From && KeySeconds <= To` (`:851-863`) admits the `t = 0` key; `Tick`
   advances `From := To` only when `Now` increases (`:571-576`), so a key exactly on a
   shared boundary is admitted once. A 10 fps hitch is caught up by one wide window.
   Completion path verified in engine source: the final `NewPosition` is clamped to
   `GetLastValidTime()` (`MovieSceneSequencePlayer.cpp:1384-1385`) and
   `StopInternal(NewPosition)` resets the position to it (`:448-476`), so the endpoint's
   next tick still samples the end time and mirrors the tail window before observing
   `!IsPlaying()`. No missed tail key, no re-admission.
2. **Payload decoding on the shipped assets.** The per-key `Ptrs.Function != nullptr`
   guard (`:971-980`) matches the engine's silent-null return in `ImportEntityImpl`, so
   bound keys are the engine's and unbound keys are the mirror's — no double fire. In a
   cooked build `DescribeEventPayload` refuses with `payloads-are-editor-only-data`
   (`:387`), which is the intended loud refusal.
3. **Spawn/Play ordering.** `CreateLevelSequencePlayer` with `bAutoPlay = false` spawns
   and begins the actor (`LevelSequencePlayer.cpp:64-85`), and the explicit `Play()`
   starts it. The receiver is stamped with the sequence and player before the refusal
   checks (`:699-703`), so receiver refusals name the right sequence.
4. **Seconds everywhere that matters.** `PlayPosition.SetTimeBase(DisplayRate,
   TickResolution, …)` (`MovieSceneSequencePlayer.cpp:981`) makes `GetCurrentTime()` a
   display-rate quantity, so `GetCurrentTime().AsSeconds()` and the channel times at
   `:988` are both in seconds. (Only the range clamp in F2 breaks this.)
5. **Accepted counters.** `MirroredEventCount` counts dispatch attempts, including
   payloads the receiver refused (`++Fired` independent of `bHandled` at `:896` and
   `:1036`). That matches the documented meaning, "event keys mirrored"; the
   payload-unreadable path at `:1020-1026` correctly does **not** increment, because that
   key was not mirrored. Note: `accepted=0` means "the receiver refused", not "the
   mirror failed".
6. **Input-lock stacking.** The idempotent guard (`GNCutsceneReceiver.cpp:683-686`) is
   correct and necessary; `SetIgnoreMoveInput`/`SetIgnoreLookInput` are stacked counters.
   `EndPlay` releases on the remembered controller (`:344-353`). The header's scope note
   (`:750-753`) that Enhanced Input never consults `IsMoveInputIgnored` is accurate and
   important.

## Unverified

- The `It(It)` runtime symptom is predicted from the language rule and the iterator's
  storage layout; no build or run was performed in this lane. The UB conclusion does not
  depend on the observed symptom.
- The trigger-section count of the three assets (one each, 7 keys) was established by the
  earlier asset read this session and is consistent with the baked tables; it was not
  re-measured in the final pass because this lane may not open the editor.
- Whether `PlayInternal`'s early-return paths are reachable in this title's standalone
  configuration is unproven; F7 is rated low for that reason.

Found 11 issue(s). Report: `E:\GNight\_staging\w99_review_RV12.md`
