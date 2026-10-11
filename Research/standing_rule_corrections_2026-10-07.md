# Standing-Rule Corrections — 2026-10-07

**Lane:** DOC correction. **File owned:** `AGENTS.md` (listed corrections only) + this file.
**Method:** every pointer below was re-read this session with
`[System.IO.File]::ReadAllLines` from engine source at `C:\Users\Ignat\UE5.8\UE_5.8` and from
project files on disk. **No line number in this file is inherited** — each was re-printed and
checked against the text it claims to quote.

**Upstream receipt:** `Research/web_verify_rotator_cloth_2026-10-07.md` (the lane that raised
both refutations). This file records *verification* and *blast radius*; it does not restate
that lane's argument as evidence for itself.

---

## 0. THE HEADLINE, and it is about this file's own method

> ⛔ **The engine source tree is NOT absent. It is at `C:\Users\Ignat\UE5.8\UE_5.8`.**
> Commits `23053e0` and `43db66a` had already fixed the three `UNVERIFIED — engine source
> absent` markers in `AGENTS.md` §2.4 **before this lane started**. What was left over was not
> a documentation gap — it was a **stale working copy** (see §5).

Three markers were being carried as `UNVERIFIED` with the stated reason *"the engine source
tree is not on this machine."* All three reasons were false, and all three claims they guarded
were re-derivable in seconds.

---

## 1. Rule 1 — REFUTED: "`set_actor_transform` treats OMITTED fields as IDENTITY"

### What was claimed

`AGENTS.md` §2.5 and the standing HARD RULES stated this as a contract, and gave it a causal
role: *"A scale-only call silently zeroed 27 factory actors."*

### What the source says — three independent legs, all re-read

**(a) There are no per-component parameters to omit.**
`Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python\editor_toolset\toolsets\actor.py`
is **592 lines**; `:122-123` reads verbatim:

```python
    def set_actor_transform(
        actor: unreal.Actor, xform: unreal.Transform, worldspace: bool = True) -> bool:
```

Three parameters: `actor`, `xform`, `worldspace`. **There is no `location`/`rotation`/`scale`
parameter, optional or otherwise**, so there is no omitted field to omit. The rule describes an
API that does not exist.

**(b) An omitted scale cannot become `(0,0,0)`.**
`Engine\Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PyWrapperStruct.cpp`
is **1806 lines**; `:476` reads verbatim:

```cpp
		PY_UFUNCTION_STACK(FuncParams, InFuncDef.Func);
		PyGenUtil::ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);
```

Every argument is pre-seeded from the **declared C++ default** before Python fills it. And
`Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h` (4583 lines) `:3932`:

```cpp
	static UE_INL_API FTransform MakeTransform(FVector Location, FRotator Rotation, FVector Scale = FVector(1,1,1));
```

`Scale` defaults to **`FVector(1,1,1)`**. The zeroing mechanism the rule names is unavailable.

**(c) `set_actor_transform` is Epic's plugin, not project code.** No project file defines it,
so a project-side default cannot be the cause either.

### ⛔ The incident is now UNEXPLAINED — and that is the finding

The 27-zeroed-actors incident is **not** deleted and **not** re-caused. It is **open**. The
honest state: a real, observed incident now has **no verified mechanism**, and the mechanism
this project had on record is the one that just got refuted.

⛔ **Do not cite the omitted-fields rule as its cause. ⛔ Do not invent a replacement cause.**
The one candidate the refutation did *not* eliminate is recorded in §6 as `UNVERIFIED`: the
**MCP resource layer** that turns the Python signature into a tool schema. It lives in
`Engine\Plugins\Experimental\ModelContextProtocol`, and `set_actor_transform` was not located in
it. That is a search that returned nothing, which is not the same as a search that found
nothing — see the instrument trap in §4.

### ✅ The part of the rule that SURVIVES

**The parameter is `xform`, not `transform`.** Re-confirmed at `actor.py:122`. This is
independently true and load-bearing (a wrong keyword name fails the call outright), and it was
carried in `docs/topic/tooling-contracts.md:84`. **Keep it.** It is now also in `AGENTS.md`.

**Operational rule that survives unchanged:** keep sending the complete transform. It is
*correct* — but note the honest reason is hygiene, **not** the refuted omission semantics.

---

## 2. Rule 2 — REFUTED: "`AActor::EncroachingBlockingGeometry`"

### What was claimed

The project has been citing the function as an `AActor::` member.

### What the source says

`Engine\Source\Runtime\Engine\Classes\Engine\World.h` (4785 lines) `:3942`, verbatim:

```cpp
	UE_API bool EncroachingBlockingGeometry( const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment = NULL );
```

`Engine\Source\Runtime\Engine\Private\LevelActor.cpp` (1883 lines) `:1443`:

```cpp
bool UWorld::EncroachingBlockingGeometry(const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment)
```

**It is `UWorld::`, not `AActor::`.** Any note citing `AActor::EncroachingBlockingGeometry`
cites a non-existent function.

### Three consequences the project did not know — all re-read

**(a) It queries the pawn's OWN object channel.**
`LevelActor.cpp:1271`: `ECollisionChannel const BlockingChannel = PrimComp->GetCollisionObjectType();`
(and identically `:1336` in the adjustment variant). The trace runs
`OverlapBlockingTestByChannel` (`:1300`) / `ComponentOverlapMultiByChannel` (`:1286`) — **blocking
only**. A touch-only or overlap-only actor can never make a start fail this test.

**(b) The shape is SHRUNK before the test — by 0.15 cm.**
`LevelActor.cpp:37-42`, verbatim:

```cpp
static TAutoConsoleVariable<float> CVarEncroachEpsilon(
	TEXT("p.EncroachEpsilon"),
	0.15f,
	TEXT("Epsilon value used during encroachment checking for shape components\n")
	TEXT("0: use full sized shape. > 0: shrink shape size by this amount (world units)"),
	ECVF_Default);
```

So the test is **not** a tight fit test. A start with 0.15 cm of genuine clearance **passes**.
Any `pawn_fits` census field must be read with that slack in mind.

**(c) ⛔ `pawn_fits=0` is a PREFERENCE FLAG, not a spawn block — this is the load-bearing one.**
`Engine\Source\Runtime\Engine\Private\GameModeBase.cpp` (1467 lines), inside
`ChoosePlayerStart_Implementation` (which starts at `:1093`), verbatim at `:1116-1123`:

```cpp
			if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
			{
				UnOccupiedStartPoints.Add(PlayerStart);
			}
			else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
			{
				OccupiedStartPoints.Add(PlayerStart);
			}
```

Both branches **still add the start to a list.** There is no branch that discards one. The
selection at `:1128-1135` draws from `UnOccupiedStartPoints` first and falls back to
`OccupiedStartPoints` — **a random pick, not a rejection.**

⛔ **Therefore a lone `pawn_fits=0` cannot explain a fallback spawn.** If the authored start were
genuinely unusable, `FindTeleportSpot` succeeding would place the pawn *at that start, moved* —
not at the engine's fallback. **Any level fix justified by `pawn_fits=0` is fixing the wrong
thing.** This matters because `pawn_fits` is an emitted project field: see §6.

---

## 3. The corrections worth adding — verified, with the mechanism

### 3.1 `unreal.Rotator` Python order is `(roll, pitch, yaw)` — and do NOT transpose call sites

The reflected `UPROPERTY` order is `Pitch, Yaw, Roll`
(`Engine\Source\Runtime\CoreUObject\Public\UObject\NoExportTypes.h`, 2940 lines, `:835-844`).
That is **not** the Python argument order. The reason is two lines above it, `:831`:

```cpp
USTRUCT(immutable, noexport, ..., meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator", HasNativeBreak="..."))
```

and the short-circuit in `PyWrapperStruct.cpp:359-363`:

```cpp
	// If this struct has a custom make function, use that rather than the generic version
	if (StructMetaData->MakeFunc.Func)
	{
		return CallMakeFunction_Impl(InSelf, InArgs, InKwds, StructMetaData->MakeFunc);
	}
```

The native make runs **before** the reflection-order path, so positional args follow
`MakeRotator`'s own parameter order — `(roll, pitch, yaw)`.

**Keywords are accepted and are the safe form** — `PyGenUtil.cpp:1087-1096` parses keyword and
index args in one loop and prefers keywords.

⛔ **Do not "fix" the ~27 bugged construction sites by transposing to `(pitch, yaw, roll)`.**
Those sites are currently correct; transposing swaps one real bug for another.

### 3.2 `unreal.Transform` keywords are `location`/`scale` — not `translation`/`scale3d`

Same mechanism, different struct. The reflected names really are `Translation` and `Scale3D`
(`NoExportTypes.h:2105`, `:2109`), but `:2116` carries
`HasNativeMake="/Script/Engine.KismetMathLibrary.MakeTransform"`, and `MakeTransform`'s
parameters are `Location` / `Rotation` / `Scale`. Same short-circuit, same answer.

### 3.3 ⛔ `bShouldTick` does NOT exist in UE 5.8 Chaos Cloth

Measured **0 hits** across the whole `Engine\Plugins\ChaosClothAsset` plugin. **That zero was
proven with a control** — see §4, because this exact search shape produces silent false zeros.

The real tick gate is the CVar **`p.ClothPhysics`**, default `1` —
`Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp:59`:

```cpp
TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, TEXT("If 1, physics cloth will be used for simulation."), ECVF_Scalability);
```

⚠ **`Research\boundary_and_playerstart_websources_*.md` (~14 lines) and
`Research\cloth_amplifier_arms_2026-10-06.md` (6 lines) and
`Research\cloth_solver_stability_plan_2026-10-*.md` (3 lines) are built on the false symbol.**
None is this lane's file.

### 3.4 Cloth finite-check guard, and where `NumSubsteps` really lives

The guard is **`bSimulationDataCheckFinite`**, default `true` —
`Engine\Plugins\ChaosClothAsset\...\ClothSimulationProxy.cpp:55-56`:

```cpp
	bool bSimulationDataCheckFinite = true;
	FAutoConsoleVariableRef CVarSimulationDataCheckFinite(TEXT("p.ChaosClothAsset.SimulationDataCheckFinite"), bSimulationDataCheckFinite, TEXT("Check for nans/infs in cloth simulation data"));
```

**Off ⇒ silent, and this is structural, not incidental.** At `ClothSimulationProxy.cpp:986-992`
the warning *and* the `ensure` are both **inside** `if (bSimulationDataCheckFinite)`. The
`else` arm at `:977-984` transforms the data and performs **no** finite check and emits **no**
log. There is no "quiet but still asserting" state.

**`NumSubsteps` is a solver property key, not a Project Settings field.**
`ClothAssetSKMClothingSimulation.cpp:276` sets it through a facade:

```cpp
			SolverPropertyFacade->SetValue(::Chaos::FClothingSimulationSolver::NumSubstepsName, NumSubsteps);
```

and it is populated by a Dataflow node —
`Engine\Plugins\ChaosClothAssetDataflowNodes\...\SimulationSolverConfigNode.cpp:23`:

```cpp
		PropertyHelper.SetSolverProperty(FName(TEXT("NumSubsteps")), NumSubstepsImported...);
```

---

## 4. ⛔ I fell into the trap this project documents, and it is worth writing down

My first attempt to find `bSimulationDataCheckFinite` searched
`Engine\Plugins\Chaos` and `Engine\Source\Runtime\Engine\Classes`. It returned **0 hits**, and
that zero was **entirely fictitious**: `Engine\Plugins\Chaos` **does not exist**. The Chaos tree
is `Engine\Plugins\ChaosClothAsset` plus `Engine\Source\Runtime\Experimental`. `Get-ChildItem`
on a non-existent path returns nothing and `Select-String` on nothing returns nothing, so the
pipeline reported a clean, confident **zero**.

This is `AGENTS.md` §2.4's *"Never report a zero without proving the instrument"* — and note the
shape is subtler than `rg` being absent: **here the path itself was wrong**, so even a
correctly-installed search tool returns a phantom. **A zero from a search is evidence about the
search, not about the symbol.** Every "0 hits" in §3.3 and §4 above was re-run against a path
proven to exist and, where the zero is load-bearing, paired with a control that must return > 0.

---

## 5. ⚠️ A stale working copy nearly caused a real regression — and this is the most important entry here

The brief named `AGENTS.md:210-212` and `:225-227` as stale "engine source absent" markers to
finish. I read those lines, edited them, and only caught it because **`git diff` disagreed with
my own read**.

- `git log -- AGENTS.md` showed **`43db66a`** — *"the 'engine source absent' UNVERIFIED markers
  are stale, it is on this machine"* — and **`23053e0`** — *"the navmesh default was swapped,
  and the section was wrong"*.
- Both already fixed the three markers. `HEAD` carried a **superior** paragraph at `:209-217`
  ("**the live values were SWAPPED**", citing `Research/navmesh_agent_cause_2026-10-07.md`).
- **The working copy on disk still held the pre-`23053e0` text.** So the file I read was
  *newer-looking but older-actual*.

⛔ **My first edit papered over that local revert and deleted the "values were SWAPPED" finding
and its receipt citation.** I restored `HEAD`'s text verbatim in both regions. The final diff is
**one hunk, in §2.5 only**.

**The generalisable rule:** ⛔ **on this project, `git show HEAD:<file>` is a distinct instrument
from `read <file>`, and when a lane's brief names line numbers, the *commit* that last touched
the file is part of the evidence.** A file that is clean-but-stale looks exactly like a file
with work to do. The brief's named line numbers pointed at text that had already been corrected
upstream, and the stale copy is precisely what made it look actionable.

---

## 6. Occurrences I did NOT fix — with locations

Everything below repeats a refuted rule or rests on one. None is in a file this lane owns.

### 6.1 "OMITTED fields as IDENTITY" — **87 locations** (exact grep, 2026-10-07)

`_staging\build\` **48** · `Research\` **19** · `Research\evidence\` **7** ·
`_staging\` **7** · `docs\topic\` **3** · `BUILD_REPORT.md` **1** · `AGENTS.md` **2**
(the refutation itself).

| File | Lines | Note |
|---|---|---|
| `docs/topic/tooling-contracts.md` | **27** | §2.1 is a whole subsection headed by the refuted rule |
| `docs/topic/known-false-claims.md` | **88, 93** | the retraction register; carries `~~…~~` at 90 for a *different* claim |
| `BUILD_REPORT.md` | **2462** | + **378** in the older §, and the historical table at **255-256, 826-827** still carries `:814`/`:848`/`:861`/`:895` |
| `Research\DOCS_TRUTH_AUDIT.md` | 27 | claim→verdict table |
| `Research\art_pass_park_2026-09-30.md` | 278 | the origin of the "27 actors" phrasing |
| `Research\*.md` (10 more) | see §6.5 | |
| `_staging\build\*.py` (**48**) | see §6.5 | ⚠ **these are comments in live scripts** |

⚠ **The `_staging\build\` hits are the ones with teeth**: they are *comments inside scripts that
run*, and several (`w8_cloth_spawn.py:52`, `w9_cloth_shot.py:73`, `w17_*.py`) justify a code
pattern on the refuted rule. The code is still correct; the stated reason is not.

### 6.2 `pawn_fits=0` treated as a spawn block — **35 locations** for `pawn_fits` / `AActor::EncroachingBlockingGeometry`

`Research\` **22** · `_staging\` **8** · `Source\GrandpaNight\` **2** · `AGENTS.md` **3**
(the correction itself). The load-bearing ones:

| File | Lines | Note |
|---|---|---|
| `Source\GrandpaNight\GrandpaNightGameMode.cpp` | **498, 509** | ⚠ **the field itself is emitted from C++**; its log text asserts the reading |
| `_staging\w17_RECEIPT.md` | 191, 354, 356, 361 | "still 0 … after the AAA …" — a level fix justified by it |
| `_staging\w17_night.ps1` | 5 | harness wording |
| `_staging\w16_RECEIPT.md` | 16, 17 | |
| `_staging\commit_w16.txt` | 4 | |

⚠ **`GrandpaNightGameMode.cpp:498` is the load-bearing one**: the *comment* says the column is
what makes the verdict, and `:509` formats `pawn_fits=%d`. **It is `Source/**` and therefore not
mine.** ⛔ Until it is corrected, the field's own log text will keep re-teaching the refuted rule
to the next reader — a log line is more persuasive than a retraction.

### 6.3 `bShouldTick` — **31 locations**: `Research\` **27**
(`boundary_and_playerstart_websources_*.md` ~14, `cloth_amplifier_arms_2026-10-06.md` 6,
`cloth_solver_stability_plan_2026-10-*.md` 3, `web_claims_audit2_2026-09-30.md` 3) ·
`_staging\` **3** (`w13_park_census.py:3, 234, 261`) · `AGENTS.md` **1** (the correction).

### 6.4 `AActor::EncroachingBlockingGeometry` — **0 occurrences in `AGENTS.md`.**

⛔ Worth stating plainly: **the project never actually wrote this one down.** It appears only in
`Research\web_verify_rotator_cloth_2026-10-07.md` (the lane that refuted it) — 7 lines. So
Rule 2 required **no in-place correction**, only the positive correction now in §2.5 plus this
file. **A refuted claim with no standing rule to retract is the cheapest kind of win, and it is
invisible in a diff.** The reason to write it down anyway: `AGENTS.md:641` still says
`L_TowerNight` *"had a `PlayerStart_0` that the GameMode rejected"* and `L_HomeDawn` *"spawns a
pawn at the engine's fallback"* — and **§2 makes that reading unsafe to act on.** Those two
sentences are **not** rewritten here: the *observed* fallback spawn is real and I cannot
re-derive its cause without a PIE run, so rewriting them would replace one `UNVERIFIED` with
another. **Flagged instead.**

### 6.5 Full survivor list (exhaustive grep, 2026-10-07)

`OMITTED field`: `_staging\build\ai_input_harness.py:287` · `capture_eyes_gate_towerhome.py:198,1507,1731` ·
`capture_eyes_gate.py:198,1507,1731` · `capture_gate_homeonly.py:198,1507,1731` ·
`capture_ground_swap.py:198,1508,1732` · `capture_remat.py:198,1510,1734` ·
`capture_run3.py:198,1508,1732` · `capture_run4.py:198,1508,1732` · `capture_run5.py:198,1508,1732` ·
`fix_navmesh.py:500,1898,2439` · `fix_tower_ladder.py:24` · `ingest_gap_props.py:76,1229` ·
`w8_cloth_spawn.py:52` · `w9_cloth_shot.py:73` · `_staging\home_actors.py:34,153` ·
`_staging\w10_cloth_control.ps1:141` · `w10_cloth_control2.ps1:82` · `w6_home_fix.py:103` ·
`Research\eyes_gate_capture_method_2026-09-29.md:236` · `level_materials_plan_2026-09-28.md:74` ·
`park_fall_diagnostic_2026-10-06.md:336` · `park_lamp_mount_plan_2026-10-07.md:116` ·
`reflex_plugin_mount_2026-10-07.md:17` · `stalking_harness_2026-09-30.md:172` ·
`tower_home_shell_plan_2026-09-29.md:344` · `WAVE_BRIEF_2026-09-30.md:67` ·
(`docs\`, `BUILD_REPORT.md` and `Research\DOCS_TRUTH_AUDIT.md` as listed in §6.1)

⛔ **EXCLUDED as false positives:** `pyparsing/common.py:416` and its copies under
`.tools\audio\music\ACE-Step-1.5\.venv\`, `.tools\audio\uvcache\archive-v0\`,
`.tools\mp-venv\Lib\site-packages\`, `.tools\tts\venv\Lib\`, `.tts\Lib\` — all third-party
`# ``OMITTED FIELDS`` `` a number of …` syntax-highlighting comments in `pyparsing`. **Not
project text.**

---

## 7. What I could NOT verify — `UNVERIFIED`, listed rather than guessed

1. **The MCP resource layer.** Whether `ModelContextProtocol` injects `"0,0,0"` for an omitted
   scale is the one mechanism still standing that could explain the zeroing. **Not located.**
   Per §4, "not located" is a statement about my search, not about the code.
2. **The actual cause of the 27-actor incident.** No cause is proposed. The incident is open.
3. **The 27 `unreal.Rotator` construction sites.** Inherited count from the upstream lane; **I did
   not re-sweep the ingest**, so the number is not re-measured here.
4. **Whether `AGENTS.md:641`'s Home fallback spawn is `pawn_fits`-related.** Needs a PIE run; not
   attempted.
5. **`_staging\w17_night.ps1` / `w13_park_census.py` behaviour.** Read-only grep; not executed.

---

## 8. Pointer verification table — every line re-read 2026-10-07

**Engine** (root `C:\Users\Ignat\UE5.8\UE_5.8`):

| Claim | File:line | Verdict |
|---|---|---|
| `UWorld::EncroachingBlockingGeometry` decl | `World.h:3942` (4785 lines) | ✅ VALID |
| impl | `LevelActor.cpp:1443` (1883 lines) | ✅ VALID |
| pawn's own object channel | `LevelActor.cpp:1271` | ✅ VALID |
| blocking-only trace | `LevelActor.cpp:1286`, `:1300` | ✅ VALID |
| `p.EncroachEpsilon` = 0.15 | `LevelActor.cpp:37-42` | ✅ VALID |
| `pawn_fits` demote-only | `GameModeBase.cpp:1116-1123` (1467 lines) | ✅ VALID |
| `FRotator` reflected order | `NoExportTypes.h:835-844` (2940 lines) | ✅ VALID |
| `HasNativeMake` → MakeRotator | `NoExportTypes.h:831` | ✅ VALID |
| native-make short-circuit | `PyWrapperStruct.cpp:359-363` (1806 lines) | ✅ VALID |
| keywords preferred | `PyGenUtil.cpp:1087-1096` (3614 lines) | ✅ VALID |
| arg pre-seed from C++ default | `PyWrapperStruct.cpp:476` | ✅ VALID |
| `MakeTransform` scale default `(1,1,1)` | `KismetMathLibrary.h:3932` (4583 lines) | ✅ VALID |
| `FTransform` reflected names | `NoExportTypes.h:2105`, `:2109`, `:2116` | ✅ VALID |
| `set_actor_transform` signature | `actor.py:122-123` (592 lines) | ✅ VALID |
| `p.ClothPhysics` default 1 | `SkeletalMeshComponentPhysics.cpp:59` (4070 lines) | ✅ VALID |
| `bSimulationDataCheckFinite` default true | `ClothSimulationProxy.cpp:55-56` (1109 lines) | ✅ VALID |
| warning+ensure inside the guard | `ClothSimulationProxy.cpp:986-992` | ✅ VALID |
| unchecked else arm (silence) | `ClothSimulationProxy.cpp:977-984` | ✅ VALID |
| unchecked else arm (silence) | `ClothSimulationProxy.cpp:977-984` | ✅ VALID |
| `NumSubsteps` solver property key | `ClothAssetSKMClothingSimulation.cpp:276` (546 lines) | ✅ VALID |
| populated by Dataflow node | `SimulationSolverConfigNode.cpp:23` | ✅ VALID |
| `bShouldTick` absent | `Engine\Plugins\ChaosClothAsset` — **0 hits, control-proven** | ✅ VALID |
| `NavMeshBoundsVolume.h:22` | 41 lines — `FNavAgentSelector SupportedAgents;` | ✅ VALID |
| `RecastNavMesh.cpp:4246` | 4980 lines — the "unsupported" warning | ✅ VALID |
| `FallbackAgentRadius/Height` | `NavigationTypes.cpp:26-27` (534-line .cpp; 762-line header `:33`/`:36`) | ✅ VALID |

**Project:**

| Claim | File:line | Verdict |
|---|---|---|
| `DefaultEngine.ini` length | **919 lines** | ✅ VALID |
| navmesh header / clear / entries / rebuild | **`:871` / `:916` / `:917` / `:869`** | ✅ VALID, all four |
| `RecastNavMesh` header / wrong pair | **`:821` / `:822-823`** | ✅ VALID |
| the "fix lives below" comment | **`:816`** | ✅ VALID |
| the `{ return bForceRebuildOnLoad … }` comment | **`:848`** | ✅ VALID — **still a comment, not the setting** |
| restated Recast sentence | **`:807-810`** | ✅ VALID |
| `.gitignore` length / `*.png` | **189 lines / `:143`** | ✅ VALID |
| `GNThreat.cpp:850` `InitCapsuleSize(44.0f, 96.0f)` | 2206 lines | ✅ VALID |

**No pointer in this file is inherited.** 25 engine + 13 project locations re-read.

---

## 9. Bottom line for the next reader

Two standing rules were wrong, and **both failed the way §2.4 predicts: each was attached to a
real citation.** `set_actor_transform` had three file:line pointers that all pointed at real
things and none of which supported the claim. That is the whole lesson — and it is why the
verification rule is *re-read it*, not *it has a citation*.

⛔ **Do not replace a refuted cause with an invented one.** The 27-actor incident is now
**unexplained**, and that is its correct state until a PIE run or a read of the MCP resource
layer says otherwise. Recording "we don't know" is cheaper than the two rounds this project
just spent on a rule that read as verified because it was formatted like evidence.