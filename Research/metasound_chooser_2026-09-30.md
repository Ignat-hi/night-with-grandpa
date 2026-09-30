# MetaSound chooser authoring — lane report, 2026-09-30

**Objective #12 — MetaSounds (footsteps/whispers/stingers/ambience).** Sub-objective: close the
`waves_bound=1` gap on the footstep graph by building a real 6-way random chooser, and do it from
verified engine source rather than a guessed node name.

**Files I own and touched — exactly two:**

- `_staging/build/author_audio_zones.py` (extended)
- `Research/metasound_chooser_2026-09-30.md` (this file)

Nothing else was written. No editor, no `UnrealEditor-Cmd`, no build, no `Config/`, no other lane's
file.

---

## 0. THE HEADLINE: THE CHANGE IS **UNEXECUTED**

The script compiles (`py_compile` clean, one pre-existing pyflakes warning in untouched
`_audio_out_pins` code) and every engine fact below was read out of real source on this machine.
**But it has never been run.** Another lane owns the engine, so:

- **No graph has been authored.** `MS_GN_Footstep` on disk is still the 2026-09-29 single-wave
  asset until someone runs `author_audio_zones.py` in the editor.
- **`_staging/audio_run_wave19e.log` is still the last real evidence**, and it describes the
  *previous* behaviour (`waves_bound=1`, 4 graphs rebuilt, 9/9 reverbs, 0 failures). Do not cite
  it as evidence for this change.
- Every claim in sections 2–4 below is a **source-level derivation**, not a measurement. The
  first real measurement will be the next run of this script, and it may fail — see §6.

Also note the pre-existing gate at the top of `_build_one_metasound`: if
`/Game/Audio/MetaSounds/MS_GN_Footstep` already exists (it does), the run **reuses** it and
verifies nothing. To see this code execute, the asset must be deleted **in the Content Browser**
first — not via `delete_asset`, which leaves the object resident
(`_build_one_metasound`'s own comment, and `MetasoundEditorSubsystem.cpp:71`).

---

## 1. THE CHOOSER ARCHITECTURE THAT IS NOW BUILT

Thirteen nodes, zero guessed class names:

```
On Play  (root trigger, returned by CreateSourceBuilder)
   |
   +--> RandomInt32.'Next'                        (MetasoundRandomNode.h:24)
   |
RandomInt32.'Value'  ---> Trigger Select (6).'Index'   (MetasoundTriggerSelectNode.cpp:29)
On Play               ---> Trigger Select (6).'In'      (:28)
   |
Trigger Select (6).'Out 0' --> Wave Player 0.'Play'   (MetasoundWavePlayerNode.cpp:26)
Trigger Select (6).'Out 1' --> Wave Player 1.'Play'
   ...                                              (:31 "Out {0}", 0-based)
Trigger Select (6).'Out 5' --> Wave Player 5.'Play'

RandomInt32.'Min' = 0        (int32 literal)
RandomInt32.'Max' = 5        (int32 literal; N-1, see §3.2)
RandomInt32.'Seed' = untouched, class default -1  (MetasoundRandomNode.h:251, :263)

Wave Player i.'Wave Asset' = Footstep_WetConcrete_0(i+1)   (6 object literals)

Wave Player 0.'Out Mono' ---> Add (Audio) 1.'PrimaryOperand'
Wave Player 1.'Out Mono' ---> Add (Audio) 1.'AdditionalOperands'
Add (Audio) 1.'Out'       ---> Add (Audio) 2.'PrimaryOperand'
Wave Player 2.'Out Mono' ---> Add (Audio) 2.'AdditionalOperands'
   ...
Wave Player 5.'Out Mono' ---> Add (Audio) 5.'AdditionalOperands'
Add (Audio) 5.'Out'       ---> Audio Out      (the handle CreateSourceBuilder returned)

13 nodes, 20 connects, 8 input defaults, 1 summed output.
```

Only `MS_GN_Footstep` gets this. `MS_GN_Whisper`, `MS_GN_Stinger` and `MS_GN_Ambience` do not
declare `variant_waves` and take the **untouched** single-wave path, so the three that pass today
keep the code that passes today.

### 1.1 What I did NOT build, and why

- **No per-variant pitch or level variation.** A random *wave* is not a randomised wave. The Wave
  Player's `Pitch Shift` input exists (`MetasoundWavePlayerNode.cpp:30`) and takes a float, so it
  is settable exactly the way `Wave Asset` is — but that is a second `RandomFloat` plus a
  multiply, i.e. a different graph, and it is not part of this change.
- **No cross-surface switching in one asset.** Three assets, one per surface, is the plan; the
  deferred list says so.
- **No fallback to one wave.** If any node add, pin lookup, connect or default set fails, the run
  **fails that family**. There is deliberately no "wired what it could" path.

---

## 2. ENGINE CITATIONS

Engine: **UE 5.8.3, CL 58210709, `++UE5+Release-5.8`** (`Engine/Build/Build.version`).
All paths below are relative to
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Metasound\Source\`.

### 2.0 THE PREVIOUS LANE LOOKED IN THE WRONG DIRECTORY

This is the finding that unblocked everything, so it goes first.

| Path | `Test-Path` |
|---|---|
| `Engine/Source/Runtime/MetaSoundEngine` | **False** |
| `Engine/Plugins/Runtime/Metasound/Source/…` | **True** |

MetaSound is a **plugin**, not a Runtime module. `_staging/build/author_audio_zones.py` previously
carried, in three places, the claim that *every MetaSound citation in the file was UNVERIFIABLE
FROM THIS MACHINE* because `Engine/Source/Runtime/MetaSoundEngine` does not exist. That inference
was wrong, and it is the reason a buildable chooser sat on the deferred list for a day. I have
corrected all three sites in the script. The one true fact in the old claim — that path is absent —
was used to support a false conclusion, which is the same shape of error the file exists to catch.

Subtrees present: `MetasoundStandardNodes`, `MetasoundEngine`, `MetasoundFrontend`,
`MetasoundGraphCore`, `MetasoundEditor`, `MetasoundEngineTest`, `MetasoundGenerator`.
`MetasoundStandardNodes` is a **Runtime module of `Metasound.uplugin` itself**, so its nodes are
registered in any project with the (default-enabled) Metasound plugin. No `.uproject` change is
needed.

### 2.1 The chooser node — it exists

**`RandomInt32`**

| Fact | Citation |
|---|---|
| `Info.ClassName = { StandardNodes::Namespace, TRandomNodeSpecialization<ValueType>::GetClassName(), "" }` | `MetasoundStandardNodes/Public/MetasoundRandomNode.h:300` |
| the int32 specialisation returns `FName("RandomInt32")` | `MetasoundRandomNode.h:44-47` |
| registered | `MetasoundStandardNodes/Private/MetasoundRandomNode.cpp:16-17` (`METASOUND_REGISTER_NODE(FRandomNodeInt32)`) |
| inputs `"Next"` (FTrigger), `"Reset"` (FTrigger), `"Seed"` (int32), `"Min"` (int32), `"Max"` (int32) | `MetasoundRandomNode.h:24-28` |
| outputs `"On Next"`, `"On Reset"`, `"Value"` (int32) | `MetasoundRandomNode.h:30-32` |
| `DefaultSeed = -1` | `MetasoundRandomNode.h:251`, used as the pin default at `:263` |
| `Min` default 0 / `Max` default 100 | `MetasoundRandomNode.h:64-66` / `:68-72` |
| `Max` semantics — `InStream.RandRange(InMin, InMax)`, **inclusive both ends** | `MetasoundRandomNode.h:74-77` |

**It is trigger-driven.** `Value` only advances when `Next` is triggered; the graph must carry
`On Play → RandomInt32.'Next'` or it emits one value forever.

**`Trigger Select (N)` — the switch that was asked about**

| Fact | Citation |
|---|---|
| `FName OperatorName = *FString::Printf(TEXT("Trigger Select (%d)"), NumOutputs)` | `MetasoundStandardNodes/Private/MetasoundTriggerSelectNode.cpp:165` |
| `Info.ClassName = { StandardNodes::Namespace, OperatorName, TEXT("") }` | `MetasoundTriggerSelectNode.cpp:170` |
| instantiated for **2, 3, 4, 5, 6, 7, 8** — so `(6)` exists | `MetasoundTriggerSelectNode.cpp:192-198` |
| input `"In"` (FTrigger) | `MetasoundTriggerSelectNode.cpp:28` |
| input `"Index"` (int32, **default 1**) | `MetasoundTriggerSelectNode.cpp:29`, default at `:146` |
| outputs `"Out {0}"` … | `MetasoundTriggerSelectNode.cpp:31` |
| the `{0}` is filled with a **0-based** index | `MetasoundTriggerSelectNode.cpp:149-152` (`for (uint32 i = 0; i < NumOutputs; ++i)`) + `MetasoundGraphCore/Public/MetasoundParamHelper.h:99` (`METASOUND_GET_PARAM_NAME_WITH_INDEX` = `*FString::Format(..., {INDEX})`) |

So the pins are literally **`Out 0` … `Out 5`**. The script does not assume this: it looks up
`"Out %d" % i` and raises on a miss.

**Answer to the question asked:** yes, a node exists that routes a trigger to one of N outputs
selected by an integer. It is `Trigger Select (N)`, for N in 2…8. It was not invented.

### 2.2 The audio sum — the requirement nobody had written down

**`Add (Audio)`**

| Fact | Citation |
|---|---|
| `GetClassName() { return { ::Metasound::StandardNodes::Namespace, TEXT(#OpName), TEXT(#DataTypeName) }; }` | `MetasoundStandardNodes/Private/MetasoundMathNodes.cpp:33` |
| `DEFINE_METASOUND_MATHOP(Add, Audio, FAudioBuffer, …)` → the triple is `{ "UE", "Add", "Audio" }` | `MetasoundMathNodes.cpp:1403` |
| registered | `MetasoundMathNodes.cpp:1434` (`METASOUND_REGISTER_NODE(FAddAudioNode)`) |
| inputs `"PrimaryOperand"` (FAudioBuffer), `"AdditionalOperands"` (FAudioBuffer); output `"Out"` (FAudioBuffer) | `MetasoundMathNodes.cpp:787-795` |
| `Out = Primary + each additional`, sample-by-sample | `MetasoundMathNodes.cpp:816-829` |
| **two inputs only** — `// TODO: Support dynamic number of inputs`, one `GetOrCreateDefaultDataReadReference` for the additional operand | `MetasoundMathNodes.cpp:261-263` |

**One connection per input — this is the load-bearing constraint.**

| Fact | Citation |
|---|---|
| `bSuccess = false;` and the log `Connection between MetaSound output '%ls' and input '%ls' not added: Input already connected to '%ls'.` | `MetasoundFrontend/Private/MetasoundFrontendDocumentBuilder.cpp:1060` and `:1075` |
| the same rule as a `checkf` | `MetasoundFrontendDocumentBuilder.cpp:957` |

**Consequence, and it is not optional:** six Wave Players **cannot** all feed the single graph
audio-out handle `CreateSourceBuilder` returns (`TArray<FMetaSoundBuilderNodeInputHandle>`,
`MetasoundEngine/Public/MetasoundBuilderSubsystem.h:186`). Five of the six connects would be
refused with only a `LogMetaSound` warning, and the graph would play whichever player won the
race — while the script's own `waves_bound` counter still read **6**. That is a green report on a
graph that plays one wave, which is the exact failure class this file was written to prevent. So
the six outputs are summed pairwise by five `Add (Audio)` nodes.

**Summing is arithmetically safe** because an idle Wave Player emits exact silence, not stale
audio:

| Fact | Citation |
|---|---|
| un-played frame ranges are zeroed every block: `if (bIsPlaying) RenderFrameRange(...) else ZeroFrameRange(...)` | `MetasoundEngine/Private/MetasoundWavePlayerNode.cpp:425-432` |
| all output buffers zeroed on `Reset` | `MetasoundWavePlayerNode.cpp:348-351` |

So `sum(six players) == the one that is playing`. Two overlapping footsteps sum correctly, which
is the behaviour a six-variant footstep bank wants.

### 2.3 The one silent-failure trap, and the guard against it

`Trigger Select` guards its output write with

```cpp
if (FMath::IsWithin(*IndexInput, 0, static_cast<int32>(NumOutputs)))
    TriggerOutputs[*IndexInput]->TriggerFrame(StartFrame);
```
— `MetasoundTriggerSelectNode.cpp:106`

and `FMath::IsWithin` is **half-open**:

```cpp
return ((TestValue >= MinValue) && (TestValue < MaxValue));
```
— `Engine/Source/Runtime/Core/Public/Math/UnrealMathUtility.h:368` (the inclusive sibling is
`IsWithinInclusive` at `:373`)

So for six outputs the legal indices are **0…5**.

**`Max` must be `N-1`.** Setting `Max = 6` — the number a person gives "six variants" on sight —
produces an index of 6 about one time in seven, which `IsWithin` **rejects**. The rejected index
routes no trigger anywhere: **a footstep that plays nothing**, with no log line, no compile error,
no assert, and a graph that looks finished. My first instinct on reading line 106 was that
`IsWithin` was inclusive and that index 6 was an out-of-bounds array read; checking the header
showed the opposite, and the engine is correct while the naive reading is the bug. The script
writes `Max = n - 1`, prints the value it wrote, and the citation is in the code.

### 2.4 Supporting citations

| Fact | Citation |
|---|---|
| `StandardNodes::Namespace == "UE"` | `MetasoundStandardNodes/Private/MetasoundStandardNodesNames.cpp:10` |
| `EngineNodes::Namespace == "UE"`, `MonoVariant == "Mono"` | `MetasoundEngine/Private/MetasoundEngineNodesNames.cpp:9-11` |
| Wave Player class `{UE, "Wave Player", <variant>}` | `MetasoundEngine/Private/MetasoundWavePlayerNode.cpp:147` |
| Wave Player pins `"Play"`, `"Wave Asset"`, `"Loop"`, `"Out Mono"` | `MetasoundWavePlayerNode.cpp:26`, `:28`, `:31`, `:46` |
| `CreateIntMetaSoundLiteral(int32 Value, FName& DataType)` | `MetasoundEngine/Public/MetasoundBuilderSubsystem.h:213-214` |
| `CreateObjectMetaSoundLiteral(UObject*)` | `MetasoundBuilderSubsystem.h:219-220` |
| Builder methods — **UFUNCTION line / declaration line** | `MetasoundEngine/Public/MetasoundBuilderBase.h` — `:178`/`:179` `AddNodeByClassName`, `:196`/`:197` `ConnectNodes`, `:285`/`:286` `FindNodeInputByName`, `:297`/`:298` `FindNodeOutputByName`, `:511`/`:512` `SetNodeInputDefault`, `:241` `ContainsNode`, `:341` `GetGraphOutputNames` |
| `EMetaSoundBuilderResult` is `UENUM(BlueprintType, …)` | `MetasoundBuilderBase.h:116` |

**On the builder line numbers:** the older citations in the file (`:178`, `:196`, `:285`, `:297`,
`:511`) were **not wrong** — they name the `UFUNCTION(… ExpandEnumAsExecs = "OutResult")`
attribute line, one above the signature. Both halves are now recorded in the code so a reader
checking one and not the other can tell which was meant. I checked rather than assuming an error.

---

## 3. HOW THE SCRIPT DEGRADES, AND WHY IT IS TRUSTWORTHY

### 3.1 Every step raises. There is no partial-success path.

`_build_variant_graph` calls only four helpers, and none of them can return a "carry on":

- `_add_node_verified` — adds by class name, identifies the handle **by struct type** (a
  `FMetaSoundNodeHandle` is a `USTRUCT` with **no `get_class()`**), then proves the node is in the
  document **functionally** by asking the builder for a pin that node really has. `SUCCEEDED` is
  enum value 0, so it is trusted in neither direction. A pin miss raises with the pin set it
  tried.
- `_find_in` / `_find_out` — a pin-name miss raises. `FindNodeInputByName` returns no diagnostic on
  a miss, and an unwired graph is worse than an unwritten one.
- `_must_connect` — raises unless the builder reported success.
- `_must_set_default` — raises unless the builder reported success.

Any raise is a `GraphError`, which `stage3_metasounds` turns into
`fail("METASOUND %s: %s")` — a **failure for that family**, and no asset is written, because the
`BuildToAsset` call lives in the shared tail *after* the whole graph is built.

`_prove_node_present` gained a `pins=` argument. Probing a `RandomInt32` for `'Wave Asset'` would
have reported it absent — a false negative indistinguishable from "the node was not created".

### 3.2 The inverted-verifier bug cannot recur

The 2026-09-29 defect was that `waves_bound` **and the success message** sat *inside* the
`if not good:` branch, so the two branches were backwards: the engine accepting a literal produced
nothing, and the engine refusing one produced both the failure line and a `waves_bound=1` line.
Four correct graphs reported four failures.

Now: `bound += 1` is a statement in the *caller*, on the line **after** `_must_set_default`
returns — and `_must_set_default` raises rather than returning a flag, so the increment is
unreachable on failure. There is no failure branch to put a counter in. `row["waves_bound"]` is
assigned once, from `bound`, and then re-checked against `n` with a raise.

### 3.3 The verifier, extended

`waves_bound` is now **the number of `SetNodeInputDefault` calls on a `'Wave Asset'` pin that the
builder reported SUCCEEDED for** — target **6** — and it is reported per family with the shape and
the chooser's parts. Three gates, all on the counter the builder actually incremented, never on a
plan table:

1. **Vacuity** (existing): `waves_bound < 1` → fail.
2. **Target** (new): a family that declares `variant_waves` and binds fewer than it declared →
   **fail**. A four-of-six randomiser sails through the old `< 1` gate; this is the failure that
   matters now. The target is `row["variant_target"]`, set from the family's declaration *after*
   `_variant_wave_names` cross-checks that declaration against the pool preflight measured on
   disk. A wave deleted from `Content/` since the list was written is a `GraphError`, not a
   five-variant graph.
3. **Chooser presence** (new): `waves_bound == 6` proves six *writes*, not six *reachable waves* —
   six players that are never triggered bind six waves and play the same one forever. So the gate
   also requires `chooser.proved`, a recorded `RandomInt32`, a recorded `Trigger Select (N)`, and
   exactly `N-1` sum nodes. Missing any of them → **fail**.

The report prints the chooser parts and the resolved path of every bound wave, so "6 variants" can
never again be a plan number wearing a measurement's clothes.

### 3.4 Other changes in the same file

- Shared tail extracted to `_finalise_metasound(builder, m, row, saved, handles)`, so both graph
  shapes go through **one** `BuildToAsset` + `save` path. Two copies would be two places for the
  name-collision and non-null-asset checks to drift.
- `contains_node` is now checked over **every** handle added, not one. On a thirteen-node graph,
  proving node 0 exists says nothing about the twelve after it.
- `_meta_literal_int` added, for the `Min`/`Max` int32 pins (a float literal is the wrong type).
- Builder methods resolved once, before the shape branch, instead of twice inside the single-wave
  path.

---

## 4. WHAT I COULD **NOT** VERIFY

Ranked by how likely it is to be the thing that breaks.

1. **Everything at runtime. The change is unexecuted.** No node was added, no pin looked up, no
   connect made, no asset written. Every statement above is a source derivation.
2. **The empty `Variant` FName.** `RandomInt32`, `Trigger Select (6)` and `Add` all register with
   `TEXT("")` as the third class-name component, i.e. `NAME_None`. The script passes `variant=""`
   into `unreal.MetasoundFrontendClassName(namespace=…, name=…, variant=…)`. The struct
   constructor accepting an empty string is untested; whether the *registry lookup* resolves
   `{UE, "RandomInt32", NAME_None}` is untested. If it fails, `add_node_by_class_name` returns a
   FAILED result, `_add_node_verified` raises with the triple in the message, and the run fails
   loudly. That is the intended behaviour, but it means the first run may well fail here.
3. **`Trigger Select (6)` as a literal class name.** The name is built at runtime by
   `FString::Printf`, so `"Trigger Select (6)"` is a derivation from `:165`, not a string read out
   of a table. The parens and the space are part of the `FName`.
4. **`_meta_literal_int`'s Python spelling.** The C++ name is
   `CreateIntMetaSoundLiteral`; the helper tries four encodings and warns on each failure. The
   `DataType&` out-param means one positional argument only (the arity trap already documented for
   the float literal) — reasoned from `PyUtil.cpp:593-599`, not measured on this build.
5. **Whether the graph output has one audio-in handle or more.** The return is a
   `TArray<FMetaSoundBuilderNodeInputHandle>`; I take `audio_ins[0]`, as the pre-existing code
   does and as its measured `audio_out_inputs` count supports. If the array had room for six, the
   sum chain would be unnecessary — but the one-connection rule makes the chain correct either
   way.
6. **Mono channel compatibility across the sum.** All six waves are single-channel mono
   `SoundWave`s and the builder is created with the engine's Mono default, so all six `Out Mono`
   buffers and the `FAudioBuffer` addendends are the same channel count. Consistent on paper;
   `Add (Audio)` does `ensure(NumSamples == OutResult->Num())` per operand
   (`MetasoundMathNodes.cpp:809`, `:821`), and I have not observed a runtime block-size mismatch.
7. **Runtime DSP behaviour** — that a footstep actually sounds different each play, that the
   one-connection warning does not appear in the log, that no click occurs at the sum. None of it
   is observable without a run **and a human ear**. The file's own rule applies: `played=1` in a
   log is the log's claim, not a listening.
8. **Whether the `RandomInt32` seed is re-rolled per instance.** `Seed` is left at its class
   default `-1` (= random seed, `MetasoundRandomNode.h:26`), which is the documented "randomised
   repetition" behaviour, but I did not trace `ResetInternal` to confirm the stream is re-seeded on
   every playback rather than once per graph load.

---

## 5. WHAT A REVIEWER SHOULD CHECK FIRST, IN ORDER

1. `python -m pyflakes _staging/build/author_audio_zones.py` → expect exactly one warning, the
   pre-existing unused `exc` at `_audio_out_pins`. Anything new is mine.
2. Delete `/Game/Audio/MetaSounds/MS_GN_Footstep` **in the Content Browser**, then run the script.
   Expect `waves_bound=6`, `shape=random-chooser`,
   `chooser=RandomInt32 + Trigger Select (6) + 5 x Add(Audio)`, and **0 failures**.
3. If it fails, the first `GraphError` names the class-name triple and the pin set that was tried.
   That is the whole diagnosis; do not go looking further.
4. Confirm in the log that `RandomInt32.'Max' = 5` was written. Anything else is a bug in my
   arithmetic, and it produces a silent 1-in-7 dropout (§2.3).
5. Listen to it. Six footstep triggers, six different samples.

## 6. IF THE SWITCH NODE HAD NOT EXISTED

It does, so this did not happen — but for the record, the finding would have been reported, not
worked around, and the graph left at `waves_bound=1` with the next step named. The brief allows
that outcome explicitly, and `Switch And Ramp`
(`MetasoundStandardNodes/Private/MetasoundSwitchAndRampNode.cpp:43`, class `{UE,"SwitchAndRamp",""}`)
was checked and **is not a substitute**: it has one `In Audio` input
(`MetasoundSwitchAndRampNode.cpp:24`, `:67`) and exists to de-click a discontinuity, not to select
between sources.

## 7. LEDGER / FILE OWNERSHIP

Only these two files were written:

- `_staging/build/author_audio_zones.py` — +815 / −106 lines
- `Research/metasound_chooser_2026-09-30.md` — new

`Research/metasound_chooser_2026-09-30.md` is a report, not a source of truth for the script; if the
two ever disagree, the script's own comments carry the citations and this file carries the caveats.
Nothing was committed — the change is unexecuted and should not be committed as "done".
