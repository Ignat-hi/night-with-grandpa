# MetaSound chooser — verification + redesign + execution script, 2026-10-01

**Lane:** MetaSound chooser. **Phase A only.** No editor, no UBT, no build, no `Config/`, no C++.

**Files I own and wrote — exactly two:**

- `_staging/build/build_metasound_chooser.py` — **new**, 1116 lines, 53 973 B, `py_compile` clean
- `_staging/build/chooser_preflight.txt` — **new**, 11 896 B, this script's own preflight output

`Research/metasound_chooser_2026-10-01.md` (this file) is the third.

I did **not** modify `setup_metasound.py`, `author_audio_zones.py`, the 2026-09-30 lane report,
any C++ file, or any `.uasset`. Nothing was committed (§9).

---

## 0. TWO OF THE BRIEF'S PREMISES ARE WRONG. BOTH CORRECTED BELOW.

The brief said *"verify in the installed engine, do not assume either way."* I did. Both nodes are
in **Epic's own** source. One of the brief's claims is false and one existing script carries a
name that does not exist.

| Brief's claim | Verdict | Evidence |
|---|---|---|
| "`RandomInt32` IS real" — display name is `Random (Int)` | ✅ **CONFIRMED, and the display-name theory is right** | `MetasoundRandomNode.h:51` reads `METASOUND_LOCTEXT("RandomNode_Int32RandomValueDisplayName", "Random (Int)")` |
| "`Trigger Select (%d)` … only from a **third-party source** (the Demute plugin) … absent from Epic's own node reference" | ⛔ **FALSE. It is Epic's, first-party, shipped.** | `MetasoundTriggerSelectNode.cpp:165`, registered `:192-198` for N = 2…8, in `MetasoundStandardNodes` — a **Runtime** module of `Metasound.uplugin`, which is `"EnabledByDefault": true` |

**On the Demute attribution:** absence from Epic's *node reference documentation* is not absence
from the engine. This is the same error shape as `RandomInt32` — the docs are a subset. The
authoritative instrument is the source tree, and the source tree is on this machine. I did not find
Demute anywhere in this engine install, and I did not need to: the built-in node satisfies the
requirement regardless. **A third-party plugin is therefore NOT needed and must not be installed.**
If a future lane adds Demute, its 8-output `Trigger Select` would collide by name with the built-in.

---

## 1. BOTH NODES, VERIFIED — `file:line` produced this session

Engine: **UE 5.8.3, CL 58210709, `++UE5+Release-5.8`** (`Engine/Build/Build.version`, read this
session). MetaSound is a **plugin**, not a Runtime module:

| Path | `Test-Path` |
|---|---|
| `Engine/Source/Runtime/MetaSoundEngine` | **False** |
| `Engine/Plugins/Runtime/Metasound/Source` | **True** |

That absence is the single most expensive fact in this project's MetaSound history — the 2026-09-30
lane recorded it as "every MetaSound citation is UNVERIFIABLE FROM THIS MACHINE" and parked a
buildable chooser on the deferred list. **Every `UNVERIFIED (engine source absent)` caveat about
MetaSound in this repo is now resolvable and 38 of them are resolved in this file.**

### 1.1 `RandomInt32` — ✅ PRESENT, first-party

| Fact | Citation (this session) |
|---|---|
| int32 specialisation returns `FName("RandomInt32")` | `MetasoundStandardNodes/Public/MetasoundRandomNode.h:46` |
| class triple `{ "UE", "RandomInt32", "" }` | `MetasoundRandomNode.h:300` |
| display name is `Random (Int)` — **not** the class name | `MetasoundRandomNode.h:51` |
| registered | `MetasoundStandardNodes/Private/MetasoundRandomNode.cpp:17` |
| pins `Next`/`Reset`/`Seed`/`Min`/`Max` | `MetasoundRandomNode.h:24-28` |
| outputs `On Next`/`On Reset`/`Value` | `MetasoundRandomNode.h:30-32` |
| `Max` is **inclusive**: `InStream.RandRange(InMin, InMax)` | `MetasoundRandomNode.h:76` |

Registered in the same file alongside `RandomFloat` (:20), `RandomBool` (:23) and `RandomTime`
(:26) — matching Epic's doc phrase "Random nodes … including Bool, Float, Int, and Time". The
mismatch between the **class** name `RandomInt32` and the **display** name `Random (Int)` is very
plausibly what produced the original bad refutation: a reader who searches the engine for
`Random (Int)` finds nothing, and concludes the node is absent.

### 1.2 `Trigger Select (%d)` — ✅ PRESENT, first-party, N = 2…8

| Fact | Citation (this session) |
|---|---|
| name built at runtime: `*FString::Printf(TEXT("Trigger Select (%d)"), NumOutputs)` | `MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp:165` |
| class triple `{ "UE", OperatorName, "" }` | `MetasoundTriggerSelectNode.cpp:170` |
| instantiated for **2,3,4,5,6,7,8** — so `(6)` exists | `MetasoundTriggerSelectNode.cpp:192-198` |
| inputs `In` (FTrigger), `Index` (int32) | `MetasoundTriggerSelectNode.cpp:28-29` |
| outputs `Out {0}`, 0-based | `MetasoundTriggerSelectNode.cpp:31` + loop `:149-152` |
| **the trap:** guard is `FMath::IsWithin(*IndexInput, 0, NumOutputs)`, and `IsWithin` is **half-open** | `MetasoundTriggerSelectNode.cpp:106` |

⛔ **The 2026-09-30 lane's `Max = N-1` reasoning is CORRECT and I re-derived it independently.**
`RandomInt32`'s `Max` is inclusive (`MetasoundRandomNode.h:76`) while `IsWithin` excludes its upper
bound, so `Max = 6` yields index 6 about 1 time in 7, `IsWithin` rejects it, no trigger is routed,
and the footstep is **silent** — no log line, no assert, no failed assertion. That is a real
off-by-one in a shape that looks finished, and it is the strongest argument against the
integer-index topology at all.

### 1.3 ⛔ `WaveAsset[]` DOES NOT EXIST. `WaveAsset:Array` DOES.

This is a live defect in an existing script and it would have failed on first run.

| Fact | Citation (this session) |
|---|---|
| the array type-name suffix is the literal `":Array"` | `MetasoundGraphCore/Public/MetasoundDataReferenceMacro.h:55` |
| …applied as `DataTypeName METASOUND_DATA_TYPE_NAME_ARRAY_TYPE_SPECIFIER` | `MetasoundDataReferenceMacro.h:61` |
| so `GetMetasoundDataTypeName<TArray<FWaveAsset>>()` == **`"WaveAsset:Array"`** | composed from `MetasoundEngineModule.cpp:51` (`REGISTER_METASOUND_DATATYPE(… FWaveAsset, "WaveAsset" …)`) |
| **HITS for the literal `WaveAsset[]` across the whole MetaSound source: 0** | measured this session |

⛔ **`setup_metasound.py:604` and `setup_metasound.py:627` both carry
`('("Array", "Random Get", "WaveAsset[]")', …)`.** That node triple is **wrong**. It is inside the
never-executed `MS_NODE_RECIPES` recipe table, which is why it has not bitten. ⛔ **I do not own that
file and did not touch it** — it is a dependency for whoever does. Correcting it to
`("Array", "Random Get", "WaveAsset:Array")` is a one-token fix.

⛔ **`author_audio_zones.py` contains no `WaveAsset[]`** (measured) — its 13-node graph uses
`RandomInt32` + `Trigger Select`, so it is unaffected by this bug.

---

## 2. WHAT THE EXISTING SCRIPT DOES

`_staging/build/author_audio_zones.py` (5 651 lines) is the lane's work. Its chooser is
`_build_variant_graph`, **lines 3919–4145**. It builds, per family:

```
On Play            --> RandomInt32.'Next'                      (:4084)
RandomInt32.'Value'--> Trigger Select (6).'Index'             (:4088)
On Play            --> Trigger Select (6).'In'                 (:4090)
Trigger Select (6).'Out i' --> Wave Player i.'Play'   i 0..5  (:4092-4096)
Wave Player i.'Wave Asset' = Footstep_WetConcrete_0(i+1)      (:4066)
Wave Player 0..5.'Out Mono' -> 5 x Add (Audio) -> Audio Out    (:4106-4130)
```

13 nodes. It is gated hard: `_must_set_default` / `_must_connect` / `_find_in` all raise, `bound`
is incremented in the caller after the raising call so it cannot count a failure
(`:4068`), and `waves_bound` is re-checked against `n` (`:4135`). The 2026-09-29 inverted-verifier
bug genuinely cannot recur there. `BuildToAsset` sits in the shared tail after the whole graph is
built, so a half-wired chooser is never written.

**It has never executed.** `_staging/audio_run_wave19e.log` is the last real evidence and describes
the *previous* single-wave behaviour. `MS_GN_Footstep` on disk is still the 2026-09-29 asset
(54 096 B), and `_build_one_metasound` **reuses** any asset that already exists and verifies nothing
(`:4169`).

### 2.1 What I changed: **nothing in it.** What I added: a different, smaller graph.

**The 13-node graph is not wrong. It is 13 nodes where 3 do the job, and it has the defect this
lane exists to fix** — no anti-repetition. `Min=0, Max=5` picks the same footstep twice in a row 1
time in 6, and a player hears that as a broken sound, not as variety. Fixing it inside that topology
means a "last index" memory, an equality compare and a modulo — i.e. most of a node graph, added to
a graph that already needed five `Add (Audio)` nodes to work around the one-connection rule.

Epic already ships the better graph. `MetasoundRandomizerTemplate.cpp` — the engine's own
"random wave player" document template, the thing you get when you select several SoundWaves and
create a MetaSound — builds exactly:

| Citation (this session) | Wiring |
|---|---|
| `MetasoundRandomizerTemplate.cpp:229` | `FMetasoundFrontendClassName("Array", "Random Get", WaveArrayTypeName)` |
| `:254` | `UE.Source.OnPlay` → `RandomWave.'Next'` |
| `:260` | `RandomWave.'On Next'` → `WavePlayer.'Play'` |
| `:261` | `RandomWave.'Value'` → `WavePlayer.'Wave Asset'` |
| `:262` | `RandomFloat.'Value'` → `WavePlayer.'Pitch Shift'` |

**Three nodes. One of them is an array picker with a built-in `No Repeats` pin.** When the engine
ships a reference implementation of the thing you are about to hand-build, the reference
implementation *is* the design.

| | 13-node graph | 3-node graph |
|---|---|---|
| nodes | 13 | **3** |
| `Add (Audio)` sum nodes | 5 | **0** |
| index arithmetic | yes → half-open-`IsWithin` silent-dropout trap | **none** — an array subscript |
| anti-repetition | **none** | **one integer** |
| unreachable-arm failure | possible, silent | **not reachable** |

The index never exists as a number in the 3-node graph: `*OutValue = InputArrayRef[*OutIndex %
InputArrayRef.Num()]` (`MetasoundArrayRandomNode.h:475`) — the engine does the bounds handling.
The failure mode cannot be built.

---

## 3. THE CHOOSER DESIGN

### 3.1 What it chooses between — and what it refuses to

A chooser is correct only for a family the player hears as **one event class**. Randomising inside a
set of *semantically distinct* cues is not variety, it is a bug. The families are therefore split,
and **the refusal is part of the design**:

| Family | Members on disk (measured) | Verdict |
|---|---|---|
| `MS_GN_Footstep` | `Footstep_WetConcrete_01…06` — **6** | ✅ chooser. 6 interchangeable variants of one boot |
| `MS_GN_EndoStep` | `Endo_Step_Metal_01…04` — **4** | ✅ chooser. 4 variants of the antagonist's own footfall — the sound the player is listening *for* |
| `MS_GN_MetalCreak` | `Metal_Creak_01…03` — **3** | ✅ chooser, weakest window (see 3.3) |
| `MS_GN_Stinger` | `Stinger_Approach`, `_Death`, `_Whisper`, `_Jumpscare` — **4** | ⛔ **REFUSED** |
| `MS_GN_Ambience` | 6 beds | ⛔ **REFUSED** |

⛔ **`MS_GN_Stinger` is refused because a jumpscare stinger firing on a coin flip instead of on the
AI's `Stalk→Charge` transition destroys the pacing the state machine exists to create.** That is a
gameplay change wearing an audio lane's coat. The four waves are four *cues*, not four *variants*,
and the lane brief did not authorise changing AI cue semantics.

⛔ **`MS_GN_Ambience` is refused because beds need a crossfade, not a random pick.** The director
already owns a 3-bed crossfade with its own `xfade` state (`GNAudioDirector.cpp:2351-2352`, the
`[GNLog] MIXER … xfade=%d beds=…` line). Randomising *which* bed sounds would fight that machine.

**⛔ This design does NOT touch `UGNAudioDirector`'s audio table, so it does NOT claim
`GNAudioDirectorTests.cpp:532-546`.** No mix-table row is added, removed or edited. Pool sizes are
measured, not modified: `GNAudioDirector.cpp:337` `constexpr int32 GOneShotPoolSize = 12;`,
`:374` `OneShots.SetNum(GNDirectorPrivate::GOneShotPoolSize);`.

### 3.2 On what trigger

`UE.Source.OnPlay` → the picker's `Next`. The engine template's own wiring
(`MetasoundRandomizerTemplate.cpp:254`). Every director play of the MetaSound yields a different
variant, and nothing else can drive the picker, so it cannot fire twice inside one playback.

### 3.3 Anti-repetition — a pin, not graph logic

`Random Get` has a **`No Repeats`** input (`MetasoundArrayRandomNode.h:68`):

> *"The number of elements to track to avoid repeating in a row. This is clamped to be within half
> the array size. […] Set to -1 to automatically set to half the array size (which is the maximum
> no-repeats behavior)"*

`-1` resolves to `MaxIndex / 2` (`MetasoundArrayRandomNode.cpp:130`), and the mechanism is a
circular queue of the last N indices (`cpp:245-263`). Measured per family by preflight:

| Family | N | resolved `No Repeats` | guarantee |
|---|---|---|---|
| `MS_GN_Footstep` | 6 | **3** | no clip repeats inside any window of 3 picks |
| `MS_GN_EndoStep` | 4 | **2** | no repeat inside any window of 2 |
| `MS_GN_MetalCreak` | 3 | **1** | no *immediate* repeat only |

⛔ **The engine's own limit, stated not hidden:** for **N ≤ 2** it forces `No Repeats = 0`
(`MetasoundArrayRandomNode.cpp:140`) because no-repeat cannot be satisfied. `MS_GN_MetalCreak`'s
window of 1 is genuinely weak — with 3 clips and a window of 1, adjacent repeats are barred and
nothing else. Three variants is simply near the floor for this technique. Adding 2 more creaks
would take it to `4/2 = 2`; that is the cheapest real improvement in this family and it needs
**no graph change at all**, only more content.

The pin **defaults to 1** (`cpp:59`), so immediate back-to-back repeats are already prevented in a
stock node; `-1` buys the full window.

### 3.4 ⛔ Determinism under test

A random node is not reproducible, so a test cannot assert "it picks something". It has to pin the
sequence. Three engine facts make that possible and the script uses all three:

| Lever | Evidence | Use |
|---|---|---|
| `Seed` is an int32 **input**; default `-1` | `MetasoundArrayRandomNode.cpp:58` | the pin the test pins |
| seed `-1` → `RandomStream.Initialize(FPlatformTime::Cycles())` | `MetasoundArrayRandomNode.cpp:108` | **deliberately** non-deterministic |
| `Enable Shared State` defaults to `false` | `MetasoundArrayRandomNode.cpp:60` | state is per-instance, so a fixed seed gives a fixed sequence |
| the generator is a plain LCG | `RandomStream.h:364` `Seed = (Seed * 196314165U) + 907633515U;` | the sequence is **computable**, not merely repeatable |

**Test contract:** seed pinned to a literal, shared state **off**, assert the exact `Index`
sequence **plus** the standing no-repeat invariant. **Production seed stays `-1`** — a deterministic
production sound is a machine.

The sequence is **derived**, not copied from a run: `--seq` reimplements `FRandomStream`
(`RandomStream.h:63-67`, `:115-124`, `:221-224`, `:364`) and `FArrayRandomGet::NextValue`
(`MetasoundArrayRandomNode.cpp:186-267`) in pure Python. Measured this session, `seed=20261001`,
`No Repeats=-1`:

```
MS_GN_Footstep  N=6  resolved No Repeats=3
  [0, 5, 3, 2, 0, 1, 4, 3, 2, 1, 4, 5, 3, 1, 4, 5, 3, 2, 1, 4, 3, 2, 0, 5]
MS_GN_EndoStep  N=4  resolved No Repeats=2
  [0, 3, 2, 1, 0, 2, 3, 0, 1, 2, 3, 1, 2, 0, 3, 2, 1, 3, 0, 1, 3, 0, 1, 3]
MS_GN_MetalCreak N=3 resolved No Repeats=1
  [0, 2, 1, 2, 0, 1, 2, 0, 1, 0, 2, 1, 2, 0, 2, 1, 2, 1, 0, 1, 2, 0, 1, 2]
```

All three pass the no-repeat invariant over 24 picks, **checked by the preflight itself** so a
broken model fails now rather than in a test three sessions from now.

⛔ **The model is a model.** It is a transcription of cited engine code, used only to *print* the
expected values. If it ever disagrees with the engine, **the engine is right and the model is a
bug.**

---

## 4. THE AUTHORED SCRIPT

`_staging/build/build_metasound_chooser.py` — **new file. Does not overwrite `setup_metasound.py`
or `author_audio_zones.py`.**

**Usage line:**

```
python E:/GNight/_staging/build/build_metasound_chooser.py --preflight
python E:/GNight/_staging/build/build_metasound_chooser.py --preflight --report E:/GNight/_staging/build/chooser_preflight.txt
python E:/GNight/_staging/build/build_metasound_chooser.py --seq MS_GN_Footstep
py "E:/GNight/_staging/build/build_metasound_chooser.py" --apply --i-have-the-editor   # NEEDS-PHASE-B
```

**Evidence:**

- `python -m py_compile build_metasound_chooser.py` → **clean**, no output
- `--preflight` → **exit 0**, `38/38 citations re-derived exactly`, report written
- `--seq MS_GN_Footstep` → **exit 0**, 24 indices
- `--seq MS_GN_Stinger` (unknown family) → **exit 1** with a named list of known families
- `--apply` without `--i-have-the-editor` → **refuses**, explains the shared-resource rule

### 4.1 The anti-inheritance mechanism

The single most important property: **`ENGINE_FACTS` is a table of 38 citations, and preflight
re-derives every one of them off the installed engine source. A fact that does not re-derive is a
HARD FAILURE**, not a warning:

```
[STAGE FAILURE] [ENGINE-FACTS] 2 of 38 citations did not re-derive: TS-03, CN-03.  This is the
signal that the engine moved.  Read the file and repair the table -- do NOT relax the check, and
do NOT inherit a replacement line from another document.
```

**The gate is proven non-vacuous.** I deliberately moved `TS-03` 106→107 and `CN-03` 55→54,
re-ran (**exit 2**, both named FAIL), restored, re-ran (**exit 0**, 38/38).

### 4.2 ⛔ The gate caught 9 of my own errors, and a 10th

This is the honest part. On its first run the preflight failed **9 of 38** — and every failure was
mine, not the engine's:

| My error | What it was |
|---|---|
| `CORE_SRC` missing `Runtime/Core` | resolved `Engine/Source/Public/…` — **3 facts pointed at a nonexistent file** |
| `METASOUND_GET_PARAM_NAME(…)` for the interface pins | the real macro is `METASOUND_GET_PARAM_NAME_AND_METADATA(…)` — **3 facts** |
| `InNoRepeatOrder = 0;` cited at `:137` | it is at **`:140`** (137 is `else`) |
| display-name `METASOUND_LOCTEXT_FORMAT` cited at `:73` | it is at **`:74`** (73 is `{`) |
| RP-02 substring crossed a tab | replaced with `.Input = "Wave Asset" }`, which is what the fact is actually about |

And a **logic** bug the plan-vs-disk gate caught: `measure_pool` tested
`stem[len(prefix):].isdigit()`, but the suffix is `_01` — so it measured **0 of the 6 files it was
written to count**, and the plan-vs-disk gate above it turned that into a confident *"the content
changed"*. That is the exact failure class this project keeps paying for: **a check that silently
never matches is worse than no check, because it reports a clean zero.** Fixed to accept a number
after an optional underscore; the 6/4/3 now measure.

**Every one of those was found by the script's own gates, in this session, without the editor.**

### 4.3 No silent degradation, anywhere

One `except` handler exists in the file and it re-raises with the stage name attached. There is no
`except: return None`. Every stage is named: `READ`, `POOL`, `ENGINE-FACTS`, `PLUGIN`, `SEQUENCE`,
`REPORT`, `APPLY-API`, `APPLY-POOL`, `APPLY-EXISTS`, `APPLY-ENGINE-FACTS`. An unknown fact root is
a hard failure, not a fallback — a typo'd root resolving to a wrong-but-existing file is how a
citation survives a rename.

---

## 5. `NEEDS-PHASE-B` — executable without re-reading any of the above

**Do these in this order. Each step is independent of the ones after it.**

### B1. Delete the three target assets — **in the Content Browser, by hand**

`/Game/Audio/MetaSound/MS_GN_Footstep`, `MS_GN_EndoStep`, `MS_GN_MetalCreak`.

⛔ **Only `MS_GN_Footstep` currently exists on disk** (measured: `Content\Audio\MetaSound\` holds
4 assets — `MS_GN_Ambience` 48 363 B, `MS_GN_Footstep` 54 096 B, `MS_GN_Stinger` 54 079 B,
`MS_GN_Whisper` 54 075 B). Delete **only** `MS_GN_Footstep`; `EndoStep` and `MetalCreak` do not
exist yet.

⛔ **Delete in the Content Browser, NOT via `delete_asset`** — that leaves the object resident and
the next run collides. **Do NOT delete `MS_GN_Ambience` / `MS_GN_Stinger` / `MS_GN_Whisper`** —
they are not mine and are not in scope.

### B2. Run `--apply` from the editor's Python console

```
py "E:/GNight/_staging/build/build_metasound_chooser.py" --apply --i-have-the-editor
```

Preflight re-runs **inside the editor** first, so the 38 citations are re-derived on the machine that
is about to build.

### B3. The `--apply` body is deliberately NOT written. Here is why, and exactly what to write.

The topology, handles and every class name are in §3 and in the script's stage `[5]`. What is
**not** written is the builder-call plumbing, and the reason is that writing it now, unrun, is how
a script that never executed comes to look finished — which is the failure this project has paid
for more than once. When you write it, against the live editor, each of these must be checked:

1. **Unpack `(value, result)` tuples.** Every one of these UFUNCTIONs carries
   `meta=(ExpandEnumAsExecs="OutResult")`, so from Python each returns a **tuple**, and
   `EMetaSoundBuilderResult::Succeeded` is **enum value 0**. Reading the tuple wrong is how four
   correct graphs reported four failures on 2026-09-29. `_must_*` helpers must **raise** on a
   non-`Succeeded` result — never return a flag.
2. **Every pin lookup must raise on a miss, carrying the pin set it tried.**
   `FindNodeInputByName` reports no diagnostic on a miss, and an unwired graph looks exactly like a
   working one.
3. **`create_object_array_metasound_literal` has NO `FName& DataType` out-param**
   (`MetasoundBuilderSubsystem.h:223`) — unlike every scalar literal (`:214`). Pass one positional
   argument.
4. **`contains_node()` over all three handles.** Proving node 0 exists says nothing about nodes 1–2.
5. **`BuildToAsset` in a shared tail after the whole graph is built**, so a half-wired chooser is
   never written.
6. **`BuildToAsset` returns non-null AND the on-disk size is non-zero after save.** ⛔ `BuildToAsset`
   ends in an unconditional `IAssetTools::CreateAsset`, so it does **not** overwrite — a re-run fails
   on a name collision. **The script refuses to run if the target exists** rather than "reusing and
   verifying nothing", which would report success while proving nothing.
7. ⛔ **Saving is manual.** 5.8 exposes no Python save API (`setup_metasound.py` VERDICT 3: no
   `AssetToolsHelpers` / `EditorAssetLibrary` / `EditorAssetSubsystem`). Packages stay **dirty**
   until `File > Save All` / `Ctrl+Shift+S`.

### B4. Verify, in this order

1. `[GNLog] MIXER` and the editor log contain **no** `Input already connected` warning.
2. In the MetaSound editor, open each of the three assets and **look**: one `Random Get`, one
   `Wave Player`, three wires, `In Array` listing all N waves, `No Repeats = -1`.
3. ⛔ **Then listen** — 24 triggers, no adjacent repeat within the window. **`played=1` in a log is
   the log's claim, not a listening.**
4. The full suite, with the **`+`**:
   `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` → expect `Found 100`, 100
   Success, 0 Fail, `EXIT CODE: 0`.

---

## 6. `UNVERIFIED` — what I could **not** check

1. ⛔ **Everything at runtime. The build is UNEXECUTED.** No node added, no pin looked up, no
   connect made, no asset written. Every engine claim above is a **source derivation**, re-derived
   this session by a script that fails if it stops being true — but still not a measurement.
2. ⛔ **`('Array','Random Get','WaveAsset:Array')` was never passed to `add_node_by_class_name`.**
   Every component is individually verified (`CN-01`, `RG-01`, `CN-02`, `CN-03`, `CN-04`, `CN-05`,
   `CN-06`) and the engine's own template composes the same triple (`:229`) — but the assembled
   triple as a *Python argument* is untested. If it fails, `add_node_by_class_name` returns FAILED
   and the script raises with the triple in the message.
3. ⛔ **`"WaveAsset:Array"` is a derived string**, composed by the preprocessor
   (`MetasoundDataReferenceMacro.h:55` + `:61`). It appears **0 times** as a literal in the engine
   source — as does `WaveAsset[]`. Both are composed; only the macro is checkable.
4. ⛔ **The `--seq` sequences are a MODEL.** They rest on my transcription of `FRandomStream` and
   `FArrayRandomGet`. `FRandRange` is the `FVector::FReal` (**double**) overload
   (`RandomStream.h:221-223`) while `GetFraction` returns `float`; I modelled that, but I have not
   observed the engine agreeing. **If a runtime sequence differs from `--seq`, trust the engine and
   fix the model — never the reverse.**
5. ⛔ **`unreal.MetaSoundBuilderSubsystem` exposure is unverified at runtime.** The C++ reasoning is
   sound (it carries ~30 `BlueprintCallable` members and `ShouldExportClass` is an `OR` over
   `HasScriptExposedFields`), but I could not run a probe. The script's `APPLY-API` stage fails
   loudly if absent rather than falling back.
6. ⛔ **Whether `unreal.EditorAssetLibrary` exists in 5.8.** `setup_metasound.py` VERDICT 3 says no;
   if true, the existence gate in `APPLY-EXISTS` cannot run and the script says so instead of
   skipping it silently.
7. ⛔ **Python spelling of every builder method.** `create_source_builder` →
   `CreateSourceBuilder`, etc. Reasoned from the C++ names and `UPARAM(DisplayName=…)`, never
   observed.
8. ⛔ **Runtime DSP**: that 24 plays sound different, that there is no click at the graph boundary,
   that `Out Mono` matches the builder's Mono format. No run and no ear.
9. ⛔ **Nothing about 7.1.4 is changed or claimed here.** `Config/DefaultEngine.ini` and
   `GNAudioDirector.cpp` were not touched; `SPEAKER_Count = 8` and the `ChannelOffsets.Num() ==
   SPEAKER_Count` check stand as they were. The 8CH render remains the engine-consumable variant.
10. ⛔ **Reverb.** `ATT_GN_Tower_Close` still has no consumer. This lane does not touch attenuation
    and makes no claim about per-space attenuation.

---

## 7. DEPARTURES, INCIDENTS, AND DEPENDENCIES

### 7.1 ⛔ DEPENDENCY — a defect I found but do not own

`setup_metasound.py:604` and `:627` carry `("Array","Random Get","WaveAsset[]")`, which **does not
exist** (§1.3). One-token fix: `WaveAsset[]` → `WaveAsset:Array`. Not touched — not my file.

### 7.2 ⚠️ INCIDENT — I damaged 14 tracked files and repaired them

While testing the gate I ran `Remove-Item -Recurse -Force` on `_staging/build/__pycache__` intending
to clear only my own `.pyc`. **That directory is tracked in git and held 22 other lanes' `.pyc`
files.** Result: **12 modified + 2 deleted tracked files.**

- **No `.py` source was touched.** Measured: the only `.py` entry in the whole repo that is mine is
  my new file. All divergence was in derived bytecode.
- I recorded the SHA comparison for all 14 (`HEAD` vs work-tree hash) before touching anything.
- Repaired with `git checkout -- _staging/build/__pycache__`, then removed only my own
  `build_metasound_chooser.cpython-313.pyc`.
- **Verified after:** `__pycache__` divergence **CLEAN**, **zero deletions** anywhere in the repo.

Reported rather than quietly repaired, per §9. My mistake; the lesson is that a "clean up my own
artefacts" command must name the file, never the directory.

⚠ **A trap this leaves behind:** `python -m py_compile` on a script in this directory writes a
`.pyc` **into the tracked `__pycache__/`**. Running it is harmless to the repo *until someone
stages it*. `build_metasound_chooser.cpython-313.pyc` is an untracked artefact of my verification
and I removed it; ⛔ **do not `git add _staging/build/__pycache__`.** Whoever runs `py_compile` in
Phase B will recreate it.

### 7.3 ⚠️ OBSERVATION — a tracked modification that is **not mine**

`docs/topic/known-false-claims.md` and `AUDIO_SOURCES.md` show ` M` in `git status`. Neither was
modified at session start and **I never touched either** — parallel docs/audio lanes own them.
Reporting, not touching.

Also pre-existing at session start and untouched by me: `Content/GrandpaNight/Maps/L_HomeDawn.umap`
and `Source/GrandpaNight/GNMenuSystem.cpp` (editor-owning lane).

### 7.4 What I recommend, and do not do

**Recommendation only — I did not perform it:** `MS_GN_Footstep` will exist as two competing
implementations (the 13-node graph in `author_audio_zones.py`, the 3-node graph here) targeting the
same asset path. **Someone must choose one before B1.** My recommendation is the 3-node graph, for
the reasons in §2.1 — but the 13-node graph is not *wrong*, and whoever deletes it should say why in
`author_audio_zones.py`'s header rather than letting it look un-run forever. ⛔ Neither file is mine;
I did not edit `author_audio_zones.py`.

---

## 8. LEDGER

| Path | Action |
|---|---|
| `_staging/build/build_metasound_chooser.py` | **new**, 53 973 B, `py_compile` clean, preflight exit 0 |
| `_staging/build/chooser_preflight.txt` | **new**, 11 896 B, preflight output |
| `Research/metasound_chooser_2026-10-01.md` | **new**, this file |
| `_staging/build/setup_metasound.py` | **read only** — dependency reported in §7.1 |
| `_staging/build/author_audio_zones.py` | **read only** — recommendation in §7.4, no edit |
| 14 tracked `.pyc` files | **damaged by me, repaired, verified clean** — §7.2 |

**Nothing was committed.** `Mark NEEDS-PHASE-B`: the build itself, the save, the log check, the
listen, and the 100-test run.