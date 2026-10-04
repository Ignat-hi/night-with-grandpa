# Emissive setter method — a scripted scalar-default write on `UMaterial`, proven cold

**Date:** 2026-10-04 · **Lane:** research + instrumentation · **Engine:** UE 5.8.3 (`58210709`)
**Deliverable:** this file + three scratch scripts under `_staging/build/`
**Headline:** ⛔ **a sanctioned scripted path DOES exist and IS readable back cold.** The brief's
three "impossible" premises do not survive contact with a runtime probe. The fix does **not** have
to be authored by hand.

⛔ **No `.uasset` was modified by this lane.** Verified by hash, not by intent — see §7.

---

## 1. The premise audit, because two of the four blockers were not real

The brief arrived with four assertions. Three did not survive a probe. I record this first because
each false premise is a trap the next reader would otherwise re-walk.

| # | Premise as received | Verdict | Evidence |
|---|---|---|---|
| 1 | "`MaterialEditingLibrary` has **no setter** for a default scalar parameter" | ✅ **TRUE** | Runtime `dir()` census, §3. `MaterialEditingLibrary.h:295-296` declares only `GetMaterialDefaultScalarParameterValue`. It is irrelevant, though — see §2. |
| 2 | "`UMaterial::Expressions` is **PROTECTED** on this build" | ⚠️ **TRUE but MISLEADING** | `get_editor_property('expressions')` really does raise *"Property 'Expressions' … is protected and cannot be read"*. But `MaterialEditingLibrary.get_material_expressions()` (header `:141`) returns all 21 expressions. The property is protected; **the capability is not.** Concluding "no scripted path" from this is the specific error that stalled the last lane. |
| 3 | "the value **cannot be verified after writing** — `get_editor_property` on a MID returns `None`" | ⛔ **UNSUPPORTED, and off-target** | The receipt backing it, `_staging/build/api_probe_mid_5_8.json`, **does not exist** — that run never wrote one. Worse, `api_probe_mid_5_8.py:58` passes a `MaterialInstanceDynamic` to an API whose C++ signature is `UMaterialInstanceConstant*` (`MaterialEditingLibrary.h:417`). That is a type mismatch, not a broken getter. And it asks the wrong question: you verify a **material default** on the **expression**, not on a MID — and that read returns a real number, cold. §5 R2/R3. |
| 4 | "`GN_Face.uasset` is unmodified at 21,187 B" | ✅ **TRUE** | SHA256 `9108D87D026D00ADBB53D7D59D4D90E29671246AC6D57AA5DCD21DFE2DE63DDF`, byte-identical to `git cat-file HEAD:…`. Note the size was never the tell — `eyes_probe_set_emissive_result.json:18` records a *different* hash (`38124433…`) at the same 21,187 B. **Same byte count ≠ unmodified.** |

ⓘ **And the previous lane had already solved it.** `_staging/build/eyes_probe_set_emissive.py:125`
and `:146` contain the working route — `ml.get_material_expressions(mat)` then
`node.set_editor_property("default_value", value)` — plus a 25-line comment at `:151-172`
explaining that the *save*, not the setter, was the failure. The brief's blockers were re-derived
from a failed run, not from that file.

---

## 2. The method, in one page

```python
import unreal
MEL = unreal.MaterialEditingLibrary

mat  = unreal.load_asset("/Game/GN_Character/GN_Face.GN_Face")
node = next(e for e in MEL.get_material_expressions(mat)
            if type(e).__name__ == "MaterialExpressionScalarParameter"
            and str(e.get_editor_property("parameter_name")) == "EyeEmissive")

node.set_editor_property("default_value", 0.575)   # the setter that exists
MEL.recompile_material(mat)                         # header :267, returns compiler errors
MEL.refresh_material_editor(mat)                    # header :113 -- Epic's own "call after
                                                    #   script-driven edits" (:107-110)

# THE PART THAT SILENTLY FAILS -- only_if_is_dirty DEFAULTS TO True:
unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
# assert on the DISK HASH. A True return value is not evidence of a write.
```

**Why this is sanctioned, not a hack.** `MaterialEditingLibrary.h:107-110` reads, verbatim:

> *"Refresh an open Material Editor's preview from its source asset. **Call after script-driven
> edits** so the editor reflects the change. No-op if no editor is open for the asset."*

Epic ships a dedicated refresh call *for script-driven material edits* and documents the sequence.
The absence of a one-call setter is a deliberate API choice, not an omission: the editor's own UI
writes the default directly on the `UMaterialExpression` object, and so can a script.

---

## 3. Method 1 — `MaterialEditingLibrary`, full runtime census

`dir()` returned **126 attributes, 100 public**. With the positive control first: `dir()` was asked
for `get_material_default_scalar_parameter_value`, which header `:296` proves exists in C++, and
`found_in_dir: true` — **so every "missing" below is a real absence, not a broken instrument.**
(Receipt: `mel_census_and_coldwrite.json` → `dir_control`.)

The complete public surface is listed in that receipt at `mel_dir_full`. The relevant verdict:

```
every set_material_* at runtime:
  set_material_usage            <- a usage flag
  set_material_usage_override   <- a usage flag
  set_base_material_usage       <- a usage flag
```

**Verdict: FAIL as a setter, PASS as everything else.** No function sets a material's default
parameter value. But `get_material_expressions` (`:141`), `get_material_default_scalar_parameter_value`
(`:296`), `recompile_material` (`:267`), `create_material_expression` (`:168`),
`delete_material_expression` (`:154`), `duplicate_material_expression` (`:179`) and
`refresh_material_editor` (`:113`) are all present and functional.

ⓘ **`get_material_default_scalar_parameter_value` reads `GN_Face`'s `EyeEmissive` as `4.0`** — a
single call, no expression enumeration required. That is the cheapest verification route in the
whole API.

## 4. Method 2 — `UMaterial` public API

| Property | Verdict |
|---|---|
| `expressions` | ⛔ raises *"protected and cannot be read"* |
| `expression_collection` | ⛔ no such property |
| `scalar_parameter_values`, `vector_parameter_values`, `texture_parameter_values`, `static_parameters` | ⛔ no such property |
| `base_color`, `emissive_color`, `cached_expression_data`, `editor_only_data` | ⛔ no such property |

**Verdict: FAIL.** Every direct property route is closed. This is the trap that produced the
"protected ⇒ impossible" inference. Each row is a separate instrument with its own recorded error
string; none is a silent `None`.

⛔ **Note the rule this reinforces:** a property that raises *"Failed to find property"* and a
property that returns `None` are different failures. `MaterialEditingLibrary` is the sanctioned
route around the whole table.

## 5. Method 3 — the C++ route: **available, permitted, and unnecessary**

- Module: **`MaterialEditor`** — `MaterialEditingLibrary.h:12` → `#define UE_API MATERIALEDITOR_API`.
- `MaterialEditor.Build.cs:5` → `[SupportedTargetTypes(TargetType.Editor, TargetType.Program)]`
  — **editor-only; it will not build for Game or Shipping.**
- `MaterialEditor.Build.cs:42` → `"UnrealEd"` is a **`PrivateDependencyModuleName`**.

⛔ **So your concern is correct and the placement is forced.** Adding `MaterialEditor` to
`GrandpaNight.Build.cs` would break the Shipping build exactly as `UnrealEd` did. If a C++ route is
ever genuinely needed it must live in **a separate editor-only module** (its own `.Build.cs` with
`Type = ModuleType.Editor`, or `Type = ModuleType.EditorPlusClient`), never in the runtime module
and never behind nothing.

**Verdict: NOT NEEDED.** `MaterialEditor` is already exposed to Python because the editor hosts the
interpreter — which is why §2 works from a script with no compilation at all. There is no scenario
this lane found that needs C++.

## 6. Method 4 — recompile-from-scratch: **WORKS**

Measured on the scratch target, cold: `delete_material_expression` dropped the expression count
2 → 1, `create_material_expression` re-added it as `MaterialExpressionScalarParameter_1`,
`default_value` set to `0.575`, `connect_material_property` rewired it to `MP_Emissive_COLOR`, and
`recompile_material` returned `[]` — **no compiler errors.**

**Verdict: PASS, but it is strictly worse than §2.** It destroys and rebuilds the node, losing its
`desc`, group, editor position and any wiring you do not explicitly restore. Keep it for *adding*
parameters. For *changing* a default, mutate the existing node.

---

## 7. The cold round trip — the actual receipt

Target: a throwaway `/Game/GNProbe/M_ScalarSetterProbe`, created and **deleted** by this lane.
`GN_Face` opened read-only and hashed before *and* after.

**Write phase** (`mel_census_and_coldwrite.json`):

```
hash_before_save : {"error":"FileNotFoundError: ... M_ScalarSetterProbe.uasset"}
post_save_hash   : 938663FC1ED832342A9C2C2D00B559221687747651910CAB1C3B7E81D1DCF7D6
                   8923 B  mtime 2026-10-04T19:43:09
byte scan of the saved package, plain Python, no engine in the path:
  f32 0.575 -> 1 hit @ offset 8605
  f32 0.42  -> 1 hit @ offset 8411
  f32 1.0   -> 0 hits      (the created default is genuinely gone)
```

ⓘ **Before the save, no file existed at all.** `AssetTools.create_asset` stages the package in
memory; nothing reaches disk until a save runs. So the proof of the write is **the file's
existence**, not a byte-diff — which is stronger, but it also means the boolean
`save_changed_bytes: true` in that receipt compares a `FileNotFoundError` against a hash and is
therefore *true for the wrong reason*. Do not read it as a byte-diff. The load-bearing evidence is
the byte scan and the cold read below. (Recorded because a boolean that is right for the wrong
reason is exactly the kind of thing that gets quoted later as if it were right for the right one.)

**Read phase** (`cold_readback.json`) — **a different editor process**, launched only after the
first was killed:

| Gate | What it proves | Result |
|---|---|---|
| **R1** | f32 `0.575` present in the saved package, engine not involved | `hits [8605]` ✅ |
| **R2** | cold process reads the expression's `default_value` | `0.574999988079071` ✅ |
| **R3** | cold process reads `MEL.get_material_default_scalar_parameter_value` | `0.574999988079071` ✅ |
| **R4** | cold process reads a **baked `ConstB`** back | `0.41999998688697815` ✅ |
| **CTRL** | `GN_Face` byte-identical, `EyeEmissive` still `4.0` | `9108D87D…`, `true` ✅ |

`round_trip_pass: true`. **Reproduced byte-identically across two full pairs of runs** — offsets
8605/8411 both times, and the cold phase read back SHA256 `938663FC…` in both. `0.575` is a float32,
so `0.574999988079071` is the exact value, not a rounding artefact.

ⓘ **R4 is the load-bearing one.** It proves the *baked* constants — the ones with no parameter name
— are just as writable and just as durable as a `ScalarParameter`. That is what makes §9's answer
useful rather than academic.

**Save-path findings** (all six attempted, `mel_census_and_coldwrite.json` → `dirty_attempts`):

| Path | Returned | Wrote? |
|---|---|---|
| `Material.modify()` | `False` | — returned `False`, which is itself a bad sign |
| `Material.post_edit_change` | `AttributeError` | not exposed to Python |
| `post_edit_change_property` | `AttributeError` | not exposed to Python |
| `EditorAssetLibrary.save_loaded_asset(…, only_if_is_dirty=False)` | `True` | ✅ |
| `EditorAssetLibrary.save_asset(…, only_if_is_dirty=False)` | `True` | ✅ |
| `EditorLoadingAndSavingUtils.save_packages([mat], …)` | `TypeError` | takes **packages**, not objects |

⛔ **`save_asset(path)` with the default `only_if_is_dirty=True` writes nothing and returns `True`.**
That is the trap `eyes_probe_set_emissive.py:167-172` already documented and it is the single most
likely reason the previous lane concluded it had failed. Always pass `False`, and assert on the file
hash.

---

## 8. The full constant census of the emissive chain

21 expressions. The chain, from `MP_EMISSIVE_COLOR`:

```
Multiply_5 (root, ConstB 1.0 DEAD)
├── A: Multiply_4 (ConstB 1.0 DEAD)
│   ├── A: TextureSample  antag_eye_mask_4k
│   └── B: ScalarParameter "EyeEmissive" = 4.0        ← the target
└── B: Clamp_0  (no baked constants; all 3 pins wired)
    ├── Min: ScalarParameter "FlickerMin" = 0.55
    ├── Max: ScalarParameter "FlickerMax" = 1.45
    └── Input: Add_0 (ConstB 1.0 LIVE)
        ├── A: Add_1 (ConstB 1.0 DEAD) → … → Multiply_3 (0.03 LIVE) ← Sine_2 ← Multiply_2 (45.87 LIVE) ← Time_1
        └── B: Multiply_1 (ConstB 0.42 LIVE) ← Sine_1 ← Multiply_0 (1.382 LIVE) ← Time_0
```

**Named parameters — 3, and the only editable-by-name constants in the material:**

| Parameter | Value | Role |
|---|---|---|
| `EyeEmissive` | `4.0` | scales the mask, **before** the clamp |
| `FlickerMin` | `0.550000011920929` | Clamp Min pin |
| `FlickerMax` | `1.4500000476837158` | Clamp Max pin |

**Baked `ConstB` — every constant in the graph, split by liveness.** Liveness is *measured*, not
inferred: a `ConstB` is live only when its own pin is unwired, and
`MEL.get_inputs_for_material_expression` returns one array slot **per pin** with `null` in the
unwired slots.

| Node | Class | ConstB | Pin state | Live? | Meaning |
|---|---|---|---|---|---|
| `Multiply_0` | Multiply | **1.382** | `[Time_0, null]` | ✅ **LIVE** | breath frequency, rad/s → period **4.5464 s** |
| `Multiply_1` | Multiply | **0.42** | `[Sine_1, null]` | ✅ **LIVE** | **breath amplitude** |
| `Multiply_2` | Multiply | **45.87** | `[Time_1, null]` | ✅ **LIVE** | micro frequency, Hz → period **0.1370 s** |
| `Multiply_3` | Multiply | **0.03** | `[Sine_2, null]` | ✅ **LIVE** | micro amplitude |
| `Add_0` | Add | **1.0** | `[Multiply, null]` | ✅ **LIVE** | offset |
| `Add_1` | Add | 1.0 | `[Add, Multiply]` | ⛔ dead | never read |
| `Multiply_4` | Multiply | 1.0 | `[TextureSample, ScalarParameter]` | ⛔ dead | never read |
| `Multiply_5` | Multiply | 1.0 | `[Multiply, Clamp]` | ⛔ dead | never read |
| `Lerp_0` | Lerp | 1.0 | all 3 wired | ⛔ dead | never read |
| `Clamp_0` | Clamp | `None` | all 3 wired | n/a | window comes only from the 2 parameters |

ⓘ **`BreathAmp` does not exist.** Byte-verified independently of any receipt: the ASCII string
`BreathAmp` occurs **0 times** in the 21,187-byte package. Your prior lane's claim of "zero times"
is correct.

ⓘ **The clamp never clips.**

```
crest  = Add_0.ConstB + Σ|live amplitudes| = 1.0 + 0.42 + 0.03 = 1.4500
trough = 1.0 − 0.42 − 0.03                            = 0.5500
clamp window = [FlickerMin, FlickerMax]        = [0.5500, 1.4500]
```

The window is **exactly** the signal's natural range. `Clamp_0` is an inert safety net. An
independent numeric evaluator on disk agrees: `eyes_graph_probe_result.json` → `eval.clamps[0]`
measured the live clamp input as `min 0.550153473800209`, `max 1.45`, `n_distinct 2050`,
`is_time_driven: true`, `verdict: "MOVES"`. It reaches 0.55015 rather than 0.55 because the 4.546 s
breath and the 0.137 s micro-flicker never peak together.

---

## 9. Which lever actually controls the crest — and is it settable?

**The crest is controlled by `MaterialExpressionMultiply_1.ConstB = 0.42`. It is settable.**

- It is a **baked `ConstB`**, not a `ScalarParameter`. There is no name to look up.
- Its B pin is unwired, so it *is* the live amplitude — measured, not assumed.
- §7 gate **R4 proves it survives a cold round trip** (`0.41999998688697815` read back in a new
  process, f32 present at offset 8411).

ⓘ **`EyeEmissive` is the wrong lever for the crest, and this is the substantive finding.**
It sits on `Multiply_4`, *upstream of the clamp*, as a pure scale on the mask:

| | `EyeEmissive = 4.0` (shipped) | `EyeEmissive = 0.575` (the brief's target) |
|---|---|---|
| crest / trough **ratio** | 1.45 / 0.55 = **2.64×** | 1.45 / 0.55 = **2.64×** — *unchanged* |
| absolute emissive | 5.80 … 2.20 | 0.834 … 0.316 |

Lowering `EyeEmissive` **removes clipping** (the 251/255 saturation that made the breath invisible in
the PIE series) but **does not change the breath ratio at all**. If the goal is "make the crest
dimmer relative to the trough," `EyeEmissive` cannot do it. The levers for that are `Multiply_1.ConstB`
(depth) and `FlickerMax` (ceiling) — and ⚠️ **raising `FlickerMax` alone would do nothing**, because
the clamp never clips; the crest is set upstream by the arithmetic.

---

## 10. Three instruments that lied to me, and what each cost

Kept deliberately. Each produced a confident, plausible, **wrong** answer — which is the failure mode
that has repeatedly cost this project days.

1. **PowerShell text-mode redirect.** `git cat-file blob … > file` appeared to work and my float
   scan reported **0 hits for `1.0`** in a material containing three `ConstB = 1.0` nodes. The blob
   was corrupt. Fixed by reading `[System.IO.File]::ReadAllBytes` and proving the instrument with a
   control value before believing any negative.
2. **A mislabeled field.** I computed `pre_save_hash` *after* the save loop. The before/after pair
   was necessarily identical, and I nearly reported a successful write as a silent no-op. A
   before/after pair is only evidence if "before" is actually taken before. Now asserted with a
   dedicated `save_changed_bytes` boolean.
3. ⛔ **`get_inputs_for_material_expression` returns one slot per PIN, not per connection.** My first
   liveness classifier used `len(kids)` as the connected count, so every `ConstB` read as **DEAD** —
   which implies the breath chain is inert, the exact opposite of the measured truth. The array came
   back `['MaterialExpressionTime', 'NoneType']`: length 2, one real child. **Count non-null
   entries.** This one nearly made me report that the antagonist's eyes do not breathe.

Also worth recording: `eyes_probe_time_wiring.py:21-25` documents that
`get_material_expression_input_names` (header `:325`) and `get_material_expression_output_names`
(header `:333`) **native-crash** `UnrealEditor-MaterialEditor.dll`. I did not call them. I did call
`get_inputs_for_material_expression` (header `:337`) on all 10 graph nodes and it was stable — but
one revision that inlined that walk took the editor down mid-`MAP LOAD` of `L_ParkNight` with no
Python traceback and no receipt, which is why it now lives in `pin_state_probe.py` with a flush
after every node.

---

## 11. Recommendation

**Use §2. It is sanctioned, it is proven cold, and it is readable back by two independent routes.**

For the actual `EyeEmissive` change (4.0 → 0.575), the edit is a two-line script on a *known-good*
route. Before running it on `GN_Face` itself, decide which of these you actually want, because they
are different requests:

- **"Un-clip the emissive so the breath becomes visible in renders"** → set `EyeEmissive = 0.575`.
  Correct and sufficient. Ratio unchanged, which is the point.
- **"Make the crest dimmer relative to the trough"** → `EyeEmissive` **cannot** do it. Edit
  `Multiply_1.ConstB` (0.42 → e.g. 0.18) and, if you want the micro-flicker to stay proportional,
  `Multiply_3.ConstB` (0.03) to match. Both are provably writable and durable (R4).

Practical notes for whoever runs it:
- `save_loaded_asset(mat, only_if_is_dirty=False)` — **never** the default.
- Assert on the file hash, never on a return value.
- Consider `git stash`-style discipline: `GN_Face.uasset` is the control for the `4.0` regression and
  its hash is recorded in §7. A byte copy before the write costs nothing.
- `refresh_material_editor` after the recompile if the material editor is open, per header `:107-110`.
- ⛔ **A read-back that returns `None` is a FAILED read-back.** Do not record it as "no override
  present" — that conflation is what turned a working method into an "impossible" one.

### Answering the two closing questions

- **Is scripted material editing supported in UE 5.8?** **Yes.** Not via a one-call setter, but via
  `get_material_expressions` + `set_editor_property` + `recompile_material` +
  `refresh_material_editor` + an explicit save — a sequence Epic ships helpers for and documents at
  `MaterialEditingLibrary.h:107-110`.
- **Which module is `MaterialEditingLibrary` in?** **`MaterialEditor`**, editor-only
  (`MaterialEditor.Build.cs:5`), with `UnrealEd` as a private dependency
  (`MaterialEditor.Build.cs:42`). Any C++ use must sit in a **separate editor-only module**. Python
  needs no such module, because the editor already hosts the interpreter.

---

## Appendix — artifacts

| Path | What it is |
|---|---|
| `_staging/build/mel_census_and_coldwrite.py` | `dir()` census + `UMaterial` property sweep + GN_Face census + scratch write. Flushes after the census so a later crash cannot lose it. |
| `_staging/build/mel_census_and_coldwrite.json` | Its receipt: `dir_control`, `mel_dir_full`, `umaterial_property_candidates`, `lever_analysis`, `dirty_attempts`, `save_changed_bytes`, `byte_scan`, `gn_face_untouched`. |
| `_staging/build/cold_readback.py` | The receipt producer. Separate process. Gates R1–R4 + the `GN_Face` control. Records a `None` from any getter as a **failure**. |
| `_staging/build/cold_readback.json` | `round_trip_pass: true`, `checks` all true. |
| `_staging/build/pin_state_probe.py` | ConstB liveness by pin occupancy. Flushes after every node so a crash names the culprit. |
| `_staging/build/pin_state.json` | Measured liveness table, crest/trough derived from connectivity. |
| `_staging/build/mel_census_and_coldwrite.py.bak` | The revision with the broken classifier, kept so §10.2 is checkable rather than anecdotal. |

**Forbidden-asset integrity.** `BP_Threat.uasset` SHA256
`109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D` — matches the protected value
exactly. `GN_Face.uasset` SHA256 `9108D87D026D00ADBB53D7D59D4D90E29671246AC6D57AA5DCD21DFE2DE63DDF`
— byte-identical to `HEAD`. `antag_eye_mask_4k.uasset` mtime `2026-10-01 20:36:37`, three days
before this session; its `M` in `git status` is a **prior lane's**, not this one's. The scratch
folder `/Game/GNProbe` was deleted after the round trip. **Nothing was committed.**