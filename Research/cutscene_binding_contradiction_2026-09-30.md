# The cutscene-binding contradiction is settled. It was never a state — it was a clock.

Measured 2026-09-30, on this build, with a real editor run. **Contradiction closed**, with one
secondary claim left explicitly `UNVERIFIED` (§7) and one real defect found in an unrelated file
(§8). Nothing in the project was modified; the three `.uasset` hashes are byte-identical before
and after the probe (§6).

---

## 1. The verdict in one paragraph

Both readings were correct, and neither was a lie. `binding_count 0` and `bindings=1` are the
**same three files at two different moments, eleven minutes apart.** The zero was measured
*before* a fix was committed; the one was measured *after*. There is no condition under which
"0" is still true, because the assets were rewritten in between. The project has been treating a
**temporal** difference as a **state-dependent** mystery, and that misframing is what let a
second, much worse error survive: it concluded that the recommended Unreal API is broken.

**The recommended API is not broken.** `LevelSequenceEditorSubsystem.add_spawnable_from_class`
is correct and is the only supported route. It has an unmet precondition — the sequence must be
open in a Sequencer — and when that precondition is unmet **in the specific way this project
hits it, it fails completely silently**. The project read that silence as a broken API and moved
its content onto a **deprecated** API that Epic's own deprecation message redirects away from
route A. That is the real defect, and it is still live in `author_cutscenes.py`.

---

## 2. The two readings, dated (git — the strongest evidence available)

`_staging/` is tracked, so this project's own history is the audit trail.

| When | What | Commit |
|---|---|---|
| 2026-09-29 **21:48** | "the three cutscenes have no object bindings. NOT FIXED" — the `binding_count 0` reading, and `Research/cutscene_binding_rootcause_2026-09-29.md` is committed here | `dd24a34` |
| 2026-09-29 **21:54:51** | **the three `.uasset` files are written** — 17 699 / 17 842 / 17 815 B | (file mtimes) |
| 2026-09-29 **21:59** | "FIXED. The three cutscenes have object bindings. The 'preferred' UE API is a silent no-op on this build." | `8fb86d1` |
| 2026-09-29 **22:02** | "the camera CUT is bound on disk too." | `909f992` |

Before 21:54:51 the files were **12 951 / 13 091 / 13 067 B** (`cutscene_binding_rootcause_2026-09-29.md:69`,
which records them as byte-identical across four runs because *nothing was being written*).
They are now 17 699 / 17 842 / 17 815 B and are **dated 29.09 21:54:51**.

So the file that produced `binding_count 0` no longer exists. `verify_cutscene_bindings.py` (authored
22:01, i.e. *after* the rewrite) reports `bindings=1`; the `binding_count 0` quote in the rootcause
doc was taken at 21:48 against the 12.9 KB generation. **Both measurements were honest. They are
11 minutes and one asset-generation apart.** Re-running either script today cannot reproduce the
zero, because the zero is gone.

⛔ **Consequence for the register:** "an earlier check reported `binding_count 0`" is not an
unresolved contradiction any more. It is a superseded reading of a superseded file, and the
surviving claim is `bindings=1`.

---

## 3. What `AddSpawnableFromClass` actually does — engine source, this build

### 3a. The path in the brief does not exist. This is why the previous lane could not settle it.

> "Read the engine source at `Engine\Source\Runtime\LevelSequenceEditor\` and
> `Engine\Source\Editor\LevelSequenceEditor\`"

**Neither path exists on this machine.** `Engine\Source\Editor\LevelSequenceEditor` is absent
(`Test-Path` → `False`; 145 directories under `Engine\Source\Editor`, no `LevelSequenceEditor`
among them), and a recursive search of `Engine\Source` for `AddSpawnableFromClass` returns
**0 hits**. That zero is *real*, not a broken instrument — proved by a control: the same
`Select-String` call on the same tree finds `LevelSequenceEditorSubsystem` **110 times**, and finds
`Spawnable` in `Runtime\LevelSequence\Public\LevelSequence.h:55`.

The reason is that in 5.8 `LevelSequenceEditor` is a **plugin, not an engine module**:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\MovieScene\LevelSequenceEditor\Source\LevelSequenceEditor\
```

**This engine install is partial.** `Runtime\MovieScene` has 500 files, but `SequenceExtensions.h`
— the header holding the *deprecated* `UMovieSceneSequenceExtensions` — **is not among them**,
and neither is `FSequencerUtilities` / `SequencerUtilities.h`. So route B's implementation could
not be read from source on this machine. Everything in §3b–§3c is therefore read from source
(route A) plus the *runtime docstrings* (route B). Marked accordingly.

### 3b. Route A — the exact function, and it has FOUR exits, only two of which log

`Engine\Plugins\MovieScene\LevelSequenceEditor\Source\LevelSequenceEditor\Private\LevelSequenceEditorSubsystem.cpp:1647-1680`

```cpp
1647: FMovieSceneBindingProxy ULevelSequenceEditorSubsystem::AddSpawnableFromClass(UMovieSceneSequence* Sequence, UClass* ClassToSpawn)
1648: {
1649: 	TSharedPtr<ISequencer> Sequencer = GetActiveSequencer();
1650: 	if (Sequencer == nullptr)
1651: 	{
1652: 		return FMovieSceneBindingProxy();      // <-- SILENT. no UE_LOG at all.
1653: 	}
1654:
1655: 	UMovieSceneSequence* FocusedSequence = Sequencer->GetFocusedMovieSceneSequence();
1656: 	if (!FocusedSequence)
1657: 	{
1658: 		return FMovieSceneBindingProxy();      // <-- SILENT.
1659: 	}
1660:
1661: 	if (FocusedSequence != Sequence)
1662: 	{
1663: 		UE_LOGF(LogLevelSequenceEditor, Error, "AddSpawnableFromClass requires that the requested sequence %ls be open in the editor", *GetNameSafe(Sequence));
1664: 		return FMovieSceneBindingProxy();      // <-- LOGS the Error.
1665: 	}
1666:
1667: 	if (!ClassToSpawn)
1668: 	{
1669: 		UE_LOGF(LogLevelSequenceEditor, Error, "AddSpawnableFromClass requires a valid ClassToSpawn");
1670: 		return FMovieSceneBindingProxy();      // <-- LOGS the Error.
1671: 	}
1672:
1673: 	UE::Sequencer::FCreateBindingParams Params;
1674: 	Params.BindingNameOverride = ClassToSpawn->GetName();
1675: 	Params.bSpawnable = true;
1676:
1677: 	FGuid Guid = FSequencerUtilities::CreateBinding(Sequencer.ToSharedRef(), *ClassToSpawn, Params);
1678: 	FMovieSceneBindingProxy BindingProxy(Guid, Sequence);
1679: 	return BindingProxy;
1680: }
```

The two supporting pieces, both in the same file:

- `GetActiveSequencer()` at **`:864-876`** walks `Sequencers` and returns the first one whose
  focused sequence `IsA<ULevelSequence>()` (`:871`).
- `Sequencers` is filled only by `OnSequencerCreated()` at **`:724-732`** (`Sequencers.Add(...)`
  at `:728`), which also registers the close callback.

**The engine's own answer to "which is correct":** the error at `:1663` fires only when a Sequencer
*is* open but is focused on a **different** sequence. In a headless `-ExecutePythonScript` run there
is **no Sequencer at all**, so control never reaches `:1661` — the call returns at **`:1650-1653`,
which logs nothing at all.**

### 3c. Route B — and the deprecation, read off the live runtime

`SequenceExtensions.h` is absent from this partial install, so the deprecation the project asserts at
`author_cutscenes.py:1322` could not be confirmed from source. It was confirmed from the **live
Python docstrings during the probe run** (`Saved\Logs\NightWithGrandpa.log`, in-log `02:59:45`):

```
MovieSceneSequenceExtensions.add_spawnable_from_class
  doc: X.add_spawnable_from_class(sequence, class_to_spawn) -> MovieSceneBindingProxy
       Add Spawnable from Class
       deprecated: AddSpawnableFromClass is deprecated. Please use AddSpawnableFromClass in the Level[SequenceEditorSubsystem]
  *** MARKED DEPRECATED IN THE PYTHON DOCSTRING ***

LevelSequenceEditorSubsystem.add_spawnable_from_class
  doc: x.add_spawnable_from_class(sequence, class_to_spawn) -> MovieSceneBindingProxy
       Add a new binding to this sequence that will spawn the specified class.
```

⛔ **Epic's deprecation message names route A as the replacement.** The project's content depends
on the route Epic tells you to stop using, and the reason recorded for that choice
(`author_cutscenes.py:1366-1385`) is a misreading of a **silent** early return as a broken function.

---

## 4. The authoring script: which API, and was the sequence open?

`E:\GNight\_staging\build\author_cutscenes.py` (2 443 lines)

- **Route order — `:1398-1405`:** tries `LevelSequenceEditorSubsystem.add_spawnable_from_class`
  first (`:1400-1401`), then falls back to `MovieSceneSequenceExtensions.add_spawnable_from_class`
  (`:1402-1405`).
- **Gating — `:1407-1425`:** a route is believed only if the binding *count* rose (`:1413-1414`).
  This part is genuinely good and is why the false green eventually died.
- **`open_level_sequence` is called ZERO times.** Searched the whole file: the only matches for
  `open_level_sequence` / `OpenLevelSequence` are inside a *comment* at `:1365`. **The sequence is
  never opened before route A is called.** That is precisely the unmet precondition from `:1661`.
- So on every run, route A takes the silent `:1650` branch, the count does not move, the script
  logs "treating as a NO-OP", and it falls through to route B — which needs no Sequencer, mutates
  the `UMovieSceneSequence` directly, and works. That is the 21:54:51 write.
- The explanatory docstring at `:1366-1385` and the `note()` at `:1418-1422` are now **known wrong**
  in their causal claim ("a no-op on this build", "Worth a look by Epic"). The measurement inside
  them was accurate; the explanation is not. Per the brief, this file was **not modified**.

---

## 5. The measurement — BEFORE vs AFTER opening, actual numbers

Probe: `E:\GNight\_staging\build\probe_cutscene_bindings.py` (new). Run under
`E:\GNight\_staging\editor.lock`, editor killed first, `PackageRestoreData.json` re-armed
(`"RestoreEnabled": false`), driven by `-ExecutePythonScript` with the editor **keeping ticking**
(a slate-post-tick state machine, because opening an asset editor needs a frame and
`FEditorPythonExecuter` refuses scripts inside a commandlet).

Numbers are `len(MovieSceneSequenceExtensions.get_bindings(seq))`. **All three sequences behaved
identically.**

| State | Call | Before | After | Δ | Outcome |
|---|---|---|---|---|---|
| **BASELINE** — asset on disk, nothing mutated | — | — | **1** | — | the asset has one binding |
| **S1 CLOSED** | route A (subsystem) | 1 | 1 | **+0** | **NO-OP, silent** — proxy `sequence=None` |
| **S2 OPEN** | route A (subsystem) | 1 | **3** | **+2** | **CREATED BINDINGS** — proxy `sequence=set` |
| **S4 after close** | — | — | 3 | — | **survived the close** (unchanged) |
| **S3 CLOSED AGAIN** | route A (subsystem) | 3 | 3 | **+0** | **NO-OP again** — control |
| **S5** | route B (deprecated) | 3 | 4 | **+1** | creates a binding |

Verbatim, from `Saved\Logs\NightWithGrandpa.log` (in-log stamps, `CS_01_Gate`; the other two are
character-for-character the same shape):

```
[2026.09.30-02.59.45:689]  BASELINE (asset as it stands on disk, nothing mutated yet): bindings=1
[2026.09.30-02.59.45:689]    sequencer state at baseline: current=None focused=None
[2026.09.30-02.59.45:689]    BASELINE: tracks=2
[2026.09.30-02.59.45:689]      MovieSceneEventTrack sections=1
[2026.09.30-02.59.45:689]      MovieSceneCameraCutTrack sections=1
[2026.09.30-03.00.24:293]  S1  CLOSED  +  route A (LevelSequenceEditorSubsystem, non-deprecated)
[2026.09.30-03.00.24:293]      sequencer state: current=None focused=None
[2026.09.30-03.00.24:293]      before=1
[2026.09.30-03.00.24:293]      proxy{guid=? sequence=None}
[2026.09.30-03.00.24:293]      after=1   DELTA=+0   -> NO-OP (silent)
[2026.09.30-03.00.24:998]      open_level_sequence -> True
[2026.09.30-03.00.25:266]      sequencer is open for this sequence after 1 frame(s): current=...CS_01_Gate focused=...CS_01_Gate
[2026.09.30-03.00.25:414]      before=1
[2026.09.30-03.00.25:568]      proxy{guid=? sequence=set}
[2026.09.30-03.00.25:568]      after=3   DELTA=+2   -> CREATED A BINDING
[2026.09.30-03.00.26:054]      closed after 1 frame(s). bindings=3  (s2_after was 3) -> survived the close
[2026.09.30-03.00.26:061]      proxy{guid=? sequence=None}
[2026.09.30-03.00.26:061]      before=3 after=3 DELTA=+0 -> NO-OP (silent)
[2026.09.30-03.00.26:089]      proxy{guid=? sequence=set}
[2026.09.30-03.00.26:089]      before=3 after=4 DELTA=+1 -> CREATED A BINDING
```

> ⚠ **These `2`s and `3`s and `4`s are in-memory deltas, not asset state.** Only `BASELINE = 1`
> describes the files on disk. The probe deliberately added bindings it never saved, and closed
> every editor it opened. Anyone quoting "3" or "4" as a binding count is misreading this table.

### 5a. Yes — open-then-close explains a *mechanism*, but it does not explain the contradiction

This is the important distinction, because two different things were being conflated.

- **Open-then-close is REAL and it WORKS.** S2 → S4 proves it: open, call route A, close, and the
  binding is still there. So the web lane's proposed *fix* is correct, and the project's
  "the recommended API is a no-op on this build" is refuted by measurement.
- **But open-then-close is NOT what produced `bindings=1`.** Both verified runs had **no Sequencer
  open at all** (`current=None focused=None` at every baseline), and the `bindings=1` on disk came
  from **route B**, the deprecated one, at 21:54:51. The open-state mechanism was never involved in
  producing the assets that exist.

So the answer to "does open-then-close explain the contradiction?" is **no — git explains the
contradiction; open-then-close explains a separate, real defect in how the script calls the API.**
Both were true at once, and conflating them is what kept the contradiction alive.

### 5b. The web lane is right about the precondition and wrong about the error

The lane claimed the recommended API "does not silently no-op — it **errors**". Measured, over six
route-A calls made with nothing open (S1 and S3, three sequences each):

```
AddSpawnableFromClass requires* (any variant)  -> 0 log lines
LogLevelSequenceEditor* Error*                 -> 0 log lines
```

Counted as **array elements of a line array** — the log was read through a `FileStream` opened with
`FileShare::ReadWrite` (it is locked while the editor runs), then split on newlines and counted with
`Where-Object` + `.Count` on the array. Never `Select-String -AllMatches` `.Matches.Count`, which
returns empty on genuinely present strings (`AGENTS.md` §2.4). Instrument proved by the positive
control in §3a. **Zero errors.** The string exists in the binary and in `:1663`, but that branch
is unreachable in this failure mode — `:1650` returns first. The lane's own quoted error is real
*code*, but it is **not the code that runs here**. The correct refinement is:

| Claim | Verdict |
|---|---|
| Route A has an "open in the editor" precondition | ✅ **TRUE** — `:1661` |
| The fix is to open the sequence first, then close it | ✅ **TRUE** — measured, S2/S4 |
| Route A "does not silently no-op, it errors" | ❌ **FALSE here** — 0 error lines, 6 calls |
| Route B (deprecated) is what actually works | ✅ true but **irrelevant** — the assets came from B, and B is deprecated |

---

## 6. Nothing was modified — hash proof

SHA256, truncated to 32 hex, before the run and after the editor exited:

| File | Bytes | SHA256 (pre) | SHA256 (post) |
|---|---|---|---|
| `CS_01_Gate.uasset` | 17 699 | `C3F4E883CAF25C84E91925F75803A300` | `C3F4E883CAF25C84E91925F75803A300` |
| `CS_02_Factory.uasset` | 17 842 | `91E857007377160116D12F385E01C661` | `91E857007377160116D12F385E01C661` |
| `CS_03_Dawn.uasset` | 17 815 | `24F9499B86FDAE3B0E4CB9D680E879D4` | `24F9499B86FDAE3B0E4CB9D680E879D4` |

Byte-identical. The probe calls no save function of any kind. The lock was released and the editor
exited on its own (0 `UnrealEditor` processes).

An earlier crashed run of the probe (a harness bug, §8) also left the hashes unchanged — the
`BASELINE` of the successful run was still `bindings=1`, so the crash wrote nothing either.

---

## 7. The `CS_` naming collision — confirmed, and it is **twice as bad as briefed**

A grep for `CS_` in `Content\` returns **NINE** assets, not six. Only **three** are sequences.

| Asset | Folder | Bytes | What it is |
|---|---|---|---|
| `CS_01_Gate` | `GrandpaNight\Cutscenes\` | 17 699 | **sequence** |
| `CS_02_Factory` | `GrandpaNight\Cutscenes\` | 17 842 | **sequence** |
| `CS_03_Dawn` | `GrandpaNight\Cutscenes\` | 17 815 | **sequence** |
| `CS_INTRO_Arrival` | `Audio\Music\` | 5 120 777 | music bed (SoundWave) |
| `CS_MIDPOINT_Discovery` | `Audio\Music\` | 4 040 243 | music bed (SoundWave) |
| `CS_FINALE_Escape_Dawn` | `Audio\Music\` | 8 153 655 | music bed (SoundWave) |
| `CS_INTRO_Arrival` | `Audio_Lossy\Music\` | 5 120 791 | music bed, lossy **duplicate** |
| `CS_MIDPOINT_Discovery` | `Audio_Lossy\Music\` | 4 040 257 | music bed, lossy **duplicate** |
| `CS_FINALE_Escape_Dawn` | `Audio_Lossy\Music\` | 8 153 669 | music bed, lossy **duplicate** |

Verified from the bytes on disk, not from the folder name — the class name lives in plaintext in the
package name table:

```
CS_INTRO_Arrival    -> /Game/Audio/Music/CS_INTRO_Arrival            | /Script/Engine
CS_MIDPOINT_Discovery -> /Game/Audio/Music/CS_MIDPOINT_Discovery    | /Script/Engine
CS_FINALE_Escape_Dawn  -> /Game/Audio/Music/CS_FINALE_Escape_Dawn   | /Script/Engine
CS_01_Gate          -> /Game/GrandpaNight/Cutscenes/CS_01_Gate | /Script/CinematicCamera | /Script/LevelSequence | /Script/MovieScene | /Script/MovieSceneTracks
```

The three music beds carry **`/Script/Engine` only** — a SoundWave, no `LevelSequence`, no
`MovieScene`, no `CinematicCamera`. `CS_01_Gate` carries all four sequencer modules. That is the
classification, from the files themselves.

**Three traps in one, worth stating plainly for the next lane:**

1. **The naming implies the GDD's beat names.** `CS_01/02/03_Gate/Factory/Dawn` are named after the
   three **phases**; the music beds are named after `INTRO` / `MIDPOINT` / `FINALE`, which are
   `GDD.md` §11 **beat** names. So `grep CS_` returns GDD beat names and phase names in one result
   set, and the beat names are the ones that are music.
2. **The music beds are not under `GrandpaNight/`.** They are at **`/Game/Audio/Music/`** and
   **`/Game/Audio_Lossy/Music/`** — the default `/Game/Audio/` location. A path built as
   `/Game/GrandpaNight/Audio/Music/...` does not exist. (The brief's stated path was wrong on this
   point too; I hit the same `ReadAllBytes` failure and re-derived it.)
3. **Each bed exists twice**, in `Audio\` and `Audio_Lossy\`, 14 bytes apart — a lossy
   re-encode, not two different assets. So a `CS_` count of 9 is really 3 sequences + 3 beds × 2
   encodings.

**Rule for the register:** *"three cutscenes exist"* means exactly the three files in
`Content\GrandpaNight\Cutscenes\`, 17–18 KB each. Never cite a `CS_` match from
`Content\Audio\` or `Content\Audio_Lossy\` as a cutscene.

---

## 8. A real defect found in a file this lane does not own

`verify_loop.py` — the project's main verification harness — **cannot release its own keep-alive
flag**, and does not know it.

`unreal.EditorPythonScriptingLibrary` **does not exist on this build.** The C++ class is
`UEditorPythonScriptingLibrary`, but it is declared

```cpp
// Engine/Plugins/Experimental/PythonScriptPlugin/Source/PythonScriptPlugin/
//     Private/EditorUtilities/EditorPythonScriptingLibrary.h:12
UCLASS(meta=(ScriptName="EditorPythonScripting"))
```

so the Python name is **`unreal.EditorPythonScripting`**. Measured live:

```
LogPython: Error: [GNCUT] FATAL AttributeError: module 'unreal' has no attribute 'EditorPythonScriptingLibrary'
```

`verify_loop.py:2690` and `:2704` and `:2710` all call the `...Library` spelling. `_finish()` writes
its RESULT block at `:2686` *before* the bad call at `:2690`, which is why every
`testrun_*.log` looks green and complete — **and then the editor never exits on its own**, and has
to be killed. That is invisible in the logs and is very likely part of why so many runs here are
witnessed by a kill rather than a clean `QUIT_EDITOR`. The header at `:25` names
`unreal.SystemLibrary.quit_editor()` as the supported alternative.

**Not fixed here** — not this lane's file. `probe_cutscene_bindings.py` resolves both spellings and
falls back to `quit_editor`, and it exited cleanly (`keep-alive released via EditorPythonScripting`,
0 processes remaining).

---

## 9. Reconciling the other prior analysis — it had two things right that I got wrong

`Research\cutscene_camera_binding_2026-09-29.md` (667 lines, written 29.09 **17:48** — the same wave
as the `binding_count 0` reading) is the deeper of the two prior notes, and two of its claims are
better than mine:

1. **It already had the correct engine path.** At `:546-547` it cites
   `Plugins/MovieScene/LevelSequenceEditor/Source/LevelSequenceEditor/Public/LevelSequenceEditorSubsystem.h:156-158`.
   That is the **plugin**, and `:156-158` is exactly the `AddSpawnableFromClass` declaration I read
   (`:156` the doc comment, `:157` the `UFUNCTION`, `:158` the decl). The brief handed to this lane
   pointed at `Engine\Source\Editor\LevelSequenceEditor`, which does not exist — so this file, not
   the brief, is the project's authority on where the code lives. **Its citation is correct and
   should be preferred over the path in the lane brief.**
2. **It refused to guess.** At `:549-553` it wrote `UNVERIFIED: why` and listed three candidates —
   wrong `UMovieSceneSequence` object, package saved without the spawnable marked dirty, or the
   proxy discarded — and required an assert that the binding survives save-and-reload. That instinct
   was right and the uncertainty was honest.

**What changed is that all three of its candidates are now refuted, and none of them was the cause.**
Measured: the call was never given its precondition, so it returned at `:1650` and **no binding was
ever created** — which is neither "wrong object", nor "not dirty", nor "discarded after creation".
There was nothing to discard. The missing candidate, which that file's list did not contain, is
*"the API requires the sequence to be open in a Sequencer and fails silently without one."*

It also independently corroborates §3b: its quoted log receipt
(`NightWithGrandpa-backup-2026.09.29-12.15.38.log:3923`) contains
`binding added via LevelSequenceEditorSubsystem.add_spawnable_from_class` — **that string is
`author_cutscenes.py`'s own `say()`, not an engine log line.** The engine's two `UE_LOGF` calls at
`:1663`/`:1669` are the only things it ever emits on this path, and it emitted neither. So the
"binding added" receipt that anchored three waves of reasoning was the script congratulating itself
on a return value.

**Its step 2 (`:578-581`, "make the spawnable survive the save") is therefore the wrong fix** and
should not be actioned: there was never a save problem to solve. The assert it asked for — re-read
`get_bindings` and hard-fail if empty — is exactly the assert `author_cutscenes.py:1413-1414` now
performs, and that assert is what eventually routed the work to route B.

**Separately, one finding in that file survives untouched by all of this and is still open** — the
doubled transform track at `:555-561`: twelve keys requested, **twenty-four** written, because the
master `UMovieScene3DTransformTrack` accumulated **two** `MovieScene3DTransformSection`s on re-run.
My probe's `BASELINE: tracks=2` (`MovieSceneEventTrack` + `MovieSceneCameraCutTrack`) shows the
*current* assets have no transform track at all, so that particular defect is not visible in the
present generation — but the script's re-run behaviour at `author_cutscenes.py:97-98` ("an existing
asset is REUSED, not deleted and recreated") means nothing prevents it returning. **Not verified,
not fixed, out of scope here.**

---

## 10. What remains unresolved

**`UNVERIFIED` — the camera cut's `camera_binding_id` is non-zero.** The probe confirmed a
`MovieSceneCameraCutTrack` with **1 section** on all three, and `bindings=1` at baseline, but the
cut's own id did not read back as a comparable value: `get_editor_property("guid")` on the
`MovieSceneObjectBindingID` returned a **struct repr** rather than a Guid, so the all-zero test
never actually ran. The log line truncated to `guid=<Struct 'MovieSceneObjectBindingID name=`.

This matters because it is the *second half* of the claim — an unbound cut in a sequence that has a
binding is exactly the failure `cutscene_binding_rootcause_2026-09-29.md:111-115` called the more
worrying one, and `bindings=1` on its own does not close it. `909f992` ("the camera CUT is bound on
disk too", 29.09 22:02) is the project's claim; I did not independently re-verify it.

**One honest loose end in my own table:** route A's S2 delta is **+2**, not +1. One binding is the
`CineCameraActor` spawnable; the second is most likely a binding the Sequencer adds when it opens
(its default track settings / director binding). I did not decompose the +2, so I am not claiming
which. It does not affect the verdict — the delta is non-zero only when open, which is the whole
point — but do not read "+2" as "it made two cameras".

### Manual procedure for the one open item (5 minutes, no build)

1. Open the editor **with no script** (double-click `NightWithGrandpa.uproject`).
2. In the Content Browser, open `GrandpaNight/Cutscenes/CS_01_Gate` — the Sequencer tab opens.
3. Look at the **Camera Cut** track (the diamond row at the top). Click the diamond.
4. In the **Outliner on the left of the Sequencer**, the selected object must be a
   `CineCameraActor` named `..._Cam`, **not** `(None)` and **not** an empty entry.
   - `(None)` ⇒ the cut is unbound; the sequence has a binding but the camera never cuts.
   - a real `CineCameraActor` ⇒ bound, and Wave 25's claim holds.
5. Repeat for `CS_02_Factory` and `CS_03_Dawn`.
6. **Do not save.** This is a read-only inspection; if the prompt offers to save the level, decline.

The programmatic equivalent, if you want it as a test rather than a look — read the id off the
**binding** (which works: the probe printed `sequence=set` for real proxies) and compare it to the
cut's id, instead of trying to read `.guid` off the cut's struct:

```python
EXT = unreal.MovieSceneSequenceExtensions
seq = unreal.load_asset("/Game/GrandpaNight/Cutscenes/CS_01_Gate")
want = str(getattr(EXT.get_bindings(seq)[0], "binding_id", ""))
for t in EXT.get_tracks(seq):
    if type(t).__name__ == "MovieSceneCameraCutTrack":
        for s in t.get_sections():
            print(t, str(s.get_editor_property("camera_binding_id"))[:120])
```

Assert the two strings agree. That is the check Wave 25 should have left behind as a test, and
there is no test for it — which is why it is still open.

---

## 11. Recommended follow-up (diagnose-only lane; nothing here was applied)

1. **`author_cutscenes.py:1398-1405` — replace route B with route A + open.** Call
   `unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)`, wait for
   `get_current_level_sequence()` to match (it took **1 frame** in all three cases), call
   `inst.add_spawnable_from_class(...)`, then `close_level_sequence()`. Verified working in §5.
   Keep the count gate at `:1413-1414` — it is the one part of that function that was right.
2. **Delete the false explanation** at `:1366-1385` and the `note()` at `:1418-1422`. Both assert a
   broken engine API. Leaving them in place is what will re-teach the next lane the wrong lesson,
   and the wording ("Worth a look by Epic") actively invites a bug report against correct engine code.
3. **Fix `verify_loop.py:2690`, `:2704`, `:2710`** → `unreal.EditorPythonScripting` (§8).
4. **Correct the register.** `bindings=1` is the current truth; `binding_count 0` is a retracted
   reading of a file that was overwritten 11 minutes later; and the "the preferred UE API is a
   silent no-op on this build" claim is **retracted** — refuted by §5 and by `:1650-1653`.
5. **Grep-proof the `CS_` trap** (§7) wherever cutscene counts are cited.

---

## Evidence index

| What | Where |
|---|---|
| Probe script (new) | `E:\GNight\_staging\build\probe_cutscene_bindings.py` |
| Measurements | `Saved\Logs\NightWithGrandpa.log`, in-log `02.59.45`–`03.01.52`, tag `[GNCUT]`, 168 lines |
| Route A source | `Engine\Plugins\MovieScene\LevelSequenceEditor\...\Private\LevelSequenceEditorSubsystem.cpp:1647-1680` |
| `GetActiveSequencer` / `OnSequencerCreated` | same file, `:864-876` / `:724-732` |
| Open + close + `SetSequencer` | `...\Private\LevelSequenceEditorBlueprintLibrary.cpp:37-45` / `:108-114` / `:683-686` |
| Deprecation message | live docstring, `Saved\Logs\NightWithGrandpa.log` in-log `02:59:45` |
| `EditorPythonScripting` ScriptName | `Engine\Plugins\Experimental\PythonScriptPlugin\...\EditorPythonScriptingLibrary.h:12` |
| Timeline | `git log` — `dd24a34` (21:48), file mtimes (21:54:51), `8fb86d1` (21:59), `909f992` (22:02) |
| Prior analyses read | `Research\cutscene_binding_rootcause_2026-09-29.md`, `Research\cutscene_camera_binding_2026-09-29.md` (37 826 B), `Research\CUTSCENE_SPECS.md` (60 112 B) |

⛔ **Log-rotation warning.** `Saved\Logs\NightWithGrandpa.log` is truncated on every editor launch
and backup logs are deleted mid-session (`AGENTS.md` §2.4). The measurements above are reproduced
**verbatim inside this report** for exactly that reason — do not rely on re-reading the log later.
Cite this file, not the log.
