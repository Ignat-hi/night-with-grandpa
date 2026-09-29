# VERIFY cloth readiness — editor-lane runbook

**Written:** 2026-09-29 · **Lane:** write + diagnostic (no editor, no UBT, no `.uasset` touched)
**Engine:** UE 5.8.3, CL 58210709, `++UE5+Release-5.8` — `C:\Users\Ignat\UE5.8\UE_5.8\Engine`
**For:** whichever lane holds the editor next. **This is a prescription, not a report. Nothing in it has
been executed. The cloth classes have never been loaded into a live class table.**

> **Ordering is not advisory.** `setup_cloak_cloth.py` writes solver properties into a property collection
> that is **populated by Dataflow, not by the script**. Run it before the Dataflow graph exists and stage 4
> will report every property as `NO-OP` — which is the correct, honest answer to a correct question, and the
> script says so itself (`setup_cloak_cloth.py:1920-1923`). Stages 1–4 below come first.

---

## Three things that will silently do nothing

Read these before you start. Each is verified engine behaviour, not a style warning.

| # | Trap | Verified at | What you will see if you get it wrong |
|---|---|---|---|
| 1 | A weight map whose length ≠ the sim vertex count is **discarded without warning** and replaced by a uniform one | `ClothEngineTools.cpp:207-211` | A floating cloak with a uniform 100 cm leash. Nothing in the log. |
| 2 | `SetValue` on a key the interactor does not hold is a **silent no-op** — proven, not inferred | see the chain below | `NO-OP` rows in the script ledger — or worse, a Python-side `ok` that changed nothing. |
| 3 | There is **no "import vertex colours" checkbox in 5.8** | `bImportVertexColors` — **0 matches** in all of `Source/` and `Plugins/` | `MaxDistance` is dropped on import; the pin reverts to 0; the cloak falls off the character on frame one. |

---

## The silent no-op, proven end to end

This is the one that most needs proving rather than asserting, so here is the whole chain, each link read
this session:

```cpp
// CollectionPropertyFacade.h:656-664
int32 SafeSet(const FName& Key, CallableType&& Callable)
{
    const int32 KeyIndex = GetKeyNameIndex(Key);
    if (KeyIndex != INDEX_NONE)   // unknown key -> callable is NEVER invoked
    {
        Callable(KeyIndex);
    }
    return KeyIndex;              // INDEX_NONE, no log, no warning, no check()
}

// CollectionPropertyFacade.h:71
int32 GetKeyNameIndex(const FName& Key) const { ... return Index ? *Index : INDEX_NONE; }

// CollectionPropertyFacade.h:455
int32 SetValue(const FName& Key, const T& Value)
{ return SafeSet(Key, [this, &Value](int32 KeyIndex) { SetValue(KeyIndex, Value); }); }
```

and the index is then thrown away by the caller:

```cpp
// ClothAssetInteractor.cpp:439  -- void return, nothing propagated to Python
void UChaosClothAssetInteractor::SetFloatPropertyValue(const FName PropertyName, int32 LODIndex, float Value)
{ ... SetValueWithAlias(PropertyFacade, PropertyName, [&](const FName& Name){ PropertyFacade->SetValue(Name, Value); }); }
```

**So a typo and a success are genuinely indistinguishable from the return value alone.** The only
discriminator is `GetAllPropertyNames(LODIndex)`
(`ClothAssetInteractor.h:28-29`, implementation `ClothAssetInteractor.cpp:202-231`) before the write, and
the read-back after it. `setup_cloak_cloth.py` already does both, with sentinel defaults so that "key
absent" reads differently from "key present, value unchanged" — do not remove that.

**And the same chain is why the two weighted properties need their own setter:**

```cpp
// CollectionPropertyFacade.h:412-413
template<typename T UE_REQUIRES(TIsWeightedType<T>::Value)>
void SetValue(int32 KeyIndex, const T& Value) { SetWeightedValue(KeyIndex, Value, Value); }
                                                       // ^^^^^^^^^^^^^^^^^^^^^ Low == High
```

`SetFloatPropertyValue` reaches that overload, so `MaxDistance = (0, 100)` written as a float arrives as
`Low == High == 0` — **the weighted range is silently collapsed.** Use
`set_weighted_float_property_value` with a `Vector2D`, which routes to
`SetWeightedFloatValue(int32, const FVector2f&)` (`CollectionPropertyFacade.h:410`) via
`ClothAssetInteractor.cpp:529-544`.

---

**0.1 — Build green.** Kill → build → relaunch, in that order, via
`_staging/rebuild_and_launch.ps1`. Do not hand-roll a UBT invocation. A live `UnrealEditor.exe` holds the
Live Coding mutex and any build after it fails in under a second with zero compile errors.

**0.2 — Restart the editor.** The three plugin entries were added to the `.uproject` this session and the
editor has not been restarted since. Confirm they are present:

```powershell
(Get-Content -Raw E:\GNight\NightWithGrandpa.uproject | ConvertFrom-Json).Plugins |
  Where-Object Name -like 'ChaosCloth*' | Format-Table Name, Enabled
```

Expected: `ChaosClothAsset`, `ChaosClothAssetDataflowNodes`, `ChaosClothAssetEditorCore` — all `True`.
**A restart is mandatory.** Plugin enablement is read at startup; without it these classes do not exist in
the session and every probe below returns `MISSING` for the uninteresting reason.

**0.3 — Class-table probe.** Before anything else, prove the classes loaded. If this fails, stop — nothing
downstream is meaningful:

```python
import unreal
for n in ("ChaosClothAsset", "ChaosClothAssetInteractor", "ClothComponent",
          "ChaosClothAssetSKMClothingAsset"):
    c = unreal.load_class(None, "/" + n)
    print("%-40s %s" % (n, "OK" if c else "MISSING"))
```

`ClothComponent` is the engine-side name of `UChaosClothComponent`; if that lookup misses, try
`unreal.ChaosClothComponent`. **Record which spelling resolved** — do not guess past it.

**0.4 — Authoring cvars** (all three verified to exist in 5.8.3):
```
p.ChaosClothAsset.SimulationDataCheckFinite 1
p.ChaosClothAsset.SimulationDataResetOnNonFinite 1
p.ChaosClothAsset.EnableAsyncClothInitialization 0
```
Leave these on for the whole bring-up. The first two are how you catch a cloak driven inside-out by a bad
MaxDistance map or a bad Physics Asset — which are two of the three things most likely to be wrong.

---

## Stage 1 — Import the cloak under a FRESH name

**Do not import over an existing asset path.** This project's measured rule: `get_bounds` and
`get_triangle_count` return stale values on a reused path, so a re-import appears to succeed and then
reports the old mesh forever.

**Which FBX.** Per `Research/cloth_pin_collapse_verdict_2026-09-29.md` §1.4, import the **full
10,330-vertex authored** sheet, *not* `_staging/blender/out/GN_Cloak_Sim_Decimated_PinFix.fbx`. The
299-vertex decimated mesh is 87% boundary with 39 interior vertices and a 135 cm longest edge; it is not a
simulation mesh. The whole point of the engine's `Remesh` node is that the sim count is reduced *after*
import, with the pin band protected — so the render mesh keeps its full detail regardless.

- render + sim source: `_staging/blender/out/GN_Cloak_Sim_PinFix.fbx` (or `GN_Cloak_Sim.fbx` if you are
  willing to re-author the pin band; the shipped `MaxDistance` channel on the 299 sheet is worthless — 7
  anchors, 8.9–23.9 cm apart).
- suggested fresh name: `SK_GN_Cloak_r1`

**1.1 — The vertex colour option (the one that is not a checkbox).**
The 5.8 option is the enum `EVertexColorImportOption::Type { Replace, Ignore, Override }`
(`FbxMeshImportData.h:31-43`), surfaced as `VertexColorImportOption` on
`FbxSkeletalMeshImportData.h:61` and `FbxStaticMeshImportData.h:27`. **Set it to `Replace`.**

```python
data = unreal.EditorAssetLibrary.find_asset_data(sk_path).get_editor_property("options") \
      if False else None
# In 5.8 read it off the import data asset:
imp = unreal.load_asset(sk_path + "_importdata")   # or via SkeletalMeshEditorSubsystem
imp.set_editor_property("vertex_color_import_option", 0)   # 0 = Replace
```

`0` is `Replace`. If you cannot find the import-data object, set it in the **Skeletal Mesh Editor's import
options** panel and re-import into the fresh name — do not proceed on the assumption it defaults correctly.
`Ignore` keeps existing colours, and there are none on a fresh import, so the channel arrives empty.

**1.2 — Prove the channel arrived.** Do not skip. A missing channel looks exactly like a working one until
the first PIE frame:

```python
mesh = unreal.load_asset(sk_path)
# Any accessor that enumerates colour channels; print what exists.
print([p for p in dir(unreal.SkeletalMesh) if "color" in p.lower()])
# Then confirm the asset carries a channel named 'MaxDistance' with a non-zero range.
```

Acceptance: a colour channel named exactly `MaxDistance` (that is the name the Blender carrier wrote —
`cloth_pin_carrier_decimated.py:267-275`, FLOAT_COLOR on POINT domain), with a non-zero maximum.
**If it is absent, stop.** Everything downstream assumes a pin.

---

## Stage 2 — Build the Dataflow graph (this is the part Python cannot do)

The sim mesh enters the cloth asset through a **Dataflow node**, not through the asset directly. The import
nodes take an already-imported project asset — `TObjectPtr<const USkeletalMesh>` on
`SkeletalMeshImportNode.h:26`, `TObjectPtr<const UStaticMesh>` on `StaticMeshImportNode.h:27`. So Stage 1
must complete first.

**Node order (this order is load-bearing):**

1. **`SkeletalMeshImport`** — `SkeletalMesh` = the Stage 1 asset; `bImportSimMesh = true`;
   `bImportRenderMesh = true`; `LODIndex = 0`; `UVChannel = 0`.
   *(`UVChannel` matters: it is the channel the **2D simulation pattern** is read from.
   `StaticMeshImportNode.h:57` — at `-1`, or a channel that does not exist, the import unwraps the 3D sim
   mesh into 2D patterns itself, which changes your UVs and your weight-map authoring.)*
2. **`Remesh`** (`RemeshNode.h:34`, the `_v2` node) —
   - `bRemeshSim = true` (`:48`)
   - `bRemeshRender = false` (`:85`) — **this is what keeps the render mesh at full detail**
   - `DensityMapSim` = your resolution percentage, Low/High (`:66`; divided by 100 at `RemeshNode.cpp:2342`)
   - `DensityMapThresholdSim` = `1.0` (`:73`) with a density map of **1.0 on the pin band, 0.0 on the body**
   - `IterationsSim` = 10, `SmoothingSim` = 0.25 (defaults, `:77`, `:81`)

   **Why 1.0 protects the band:** the selection rule at `RemeshNode.cpp:2206-2215` selects a triangle for
   remeshing **iff all three of its vertices are below the threshold**. Band vertices at 1.0 are not below
   1.0, so those triangles are never selected. The header states it: "the one not in the selection will
   remain unchanged" (`:55-58`). The body, at 0.0, is remeshed down.

   Weight maps survive the remesh — copied to the output collection behind a hard `checkf`
   (`RemeshNode.cpp:1188-1191`) — and the kinematic vertex set is reconstructed (`:1204`).

3. **The MaxDistance density map** (see Stage 3) must exist and be connected as `DensityMapSim.WeightMap`
   (`RemeshNode.cpp:2172` registers that input).
4. **`ProxyDeformer` — AFTER `Remesh`, never before.** The Remesh node strips deformer bindings and emits an
   explicit warning to that effect (`RemeshNode.cpp:2288-2293`).
5. **`MakeClothAsset`** → **`Terminal`**.

**2.1 — After the graph evaluates, record the numbers.** These are the real budget, not the 299 figure:

```python
# vertex count of the SIM mesh as the solver sees it, after Remesh
# and of the RENDER mesh, which should be unchanged from Stage 1.
```

Acceptance: sim vertex count recorded, render vertex count **equal to the imported count**. If the render
count changed, `bRemeshRender` is not doing what you think and the 135 cm-edge problem is back.

---

## Stage 3 — The MaxDistance weight map (the invisible failure)

The facade reaches the *range*; it cannot author the *map*. `ClothEngineTools.cpp:205-206` reads
`MaxDistanceOffset` from the key's **Low** and `MaxDistanceScale` from **High − Low**, then
`ClothEngineTools.cpp:207` fetches the map **by the key's string value** — which is the map's *name*.

So the property the script sets, `MaxDistance = (Low 0.0, High 100.0)`, means
`max_travel_cm = 0.0 + map_value * 100.0`. Paint 1.0 at the shoulders and 0.0 at the hem and the hem is
pinned to the skinned pose while the shoulders may travel a metre.

**3.1 — THE CHECK THAT MATTERS.** Immediately after painting, confirm the map's length equals the sim
vertex count. If it does not, `ClothEngineTools.cpp:209-211` returns a **uniform** map and the cloak floats
with no diagnostic anywhere:

```python
# num weight-map entries must == NumLodSimVertices for the sim mesh
```

**Paint the map on the sim mesh, not the render mesh.** A map authored against the 10,330-vertex render
mesh is exactly the length-mismatch case above, and it is the single most likely way this build fails
looking like it succeeded.

**3.2** Repeat for `BackstopDistance` (`Low 0.0`, `High 2.0`) — the backstop is the only collision shape
available to a cloak with 2 physics bodies, and it keeps collision O(1) instead of O(n).

---

## Stage 4 — Run `setup_cloak_cloth.py`

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" `
  "E:\GNight\_staging\build\setup_cloak_cloth.py"
```

It self-refuses and exits non-zero if the cloth classes are absent from the live class table, so a
non-zero exit at Stage 0.3 means the restart in 0.2 did not take — do not work around it.

**It writes no report file by design; the ledger is printed and lives in memory only.** Capture stdout to a
log before you close the console.

### 4.1 — The read-back: all 20 rows, individually

`SOLVER_BUDGET` has **20 rows** (`setup_cloak_cloth.py:339-414`) — not 18. Stage 4 already performs a
per-row read-back with **sentinel defaults** (`nan` for float, `-12345` for int, `-1.0` for bool0) so that
"key absent" is distinguishable from "key present, value unchanged" (`setup_cloak_cloth.py:1858-1916`).

The three outcomes, and what each means:

| State | Meaning | Action |
|---|---|---|
| `APPLIED` | write took, read-back matches within tolerance | none |
| `NO-OP` | write was accepted and the value **did not change** | the key is not in this LOD's property collection. Usually means the Dataflow graph has not evaluated, or the name is not one of the synthesised aliases. **Do not proceed.** |
| `ERROR` | the call itself failed | fix the call before reading anything else |

Two of the 20 need their own setter — using the plain float setter would **collapse the pair**:

- `MaxDistance`, `BackstopDistance` → `set_weighted_float_property_value` with a `Vector2D`
  (`CollectionPropertyFacade.h:412` does `SetWeightedValue(i, v, v)`, i.e. Low = High).
- `SolverGravity` → `set_vector_property_value`, `-980.665` on Z (engine's own default, and the proof that
  1 UE unit = 1 cm).

**Acceptance for this stage: 20/20 `APPLIED`.** Anything less is a stop condition, not a warning.

**A caution on "it returned True".** `SetFloatPropertyValue` is `BlueprintCallable` and returns `void`; the
facade's own return value is discarded inside the interactor. A Python-side `ok` from the call means *the
call happened*, not *the value took*. Only the read-back proves the second thing. This is why the sentinels
exist.

---

## Stage 5 — Bind the clothing data

The cloth asset is referenced from the character by **clothing data**, not by the cloth asset directly:
`UChaosClothAssetSKMClothingAsset` holds `Asset` and a `ClothSimulationModelIndex`
(`ClothAssetSKMClothingAsset.h:88-101`), and `IsValid()` is just
`GetClothSimulationModelIndex() != INDEX_NONE` (`:70-73`). **A cloth asset with no simulation model index
is silently invalid** — the component will exist and do nothing.

- `BP_Threat` → skeletal mesh component → clothing data → the cloth asset.
- Confirm `ClothSimulationModelIndex != INDEX_NONE`.
- Confirm the component resolves: `get_cloth_outfit_interactor(0)`
  (`ClothComponent.h:190` — note the signature is
  `GetClothOutfitInteractor(int32 ModelIndex = 0, const FName ClothSimulationModelName = NAME_None)`; the
  second argument matters for an Outfit Asset with more than one model).

**`Skeleton` and `PhysicsAsset` on the cloth asset are greyed out when a Dataflow graph is present** — both
carry `EditCondition = "!HasDataflow()"` (`ClothAsset.h:244-249`). That is expected and not a bug: Dataflow
owns them. A programmatic write still lands, but **Dataflow will overwrite it on the next evaluation.** Set
the physics asset in the graph (`SkeletalMeshImportNode.bSetPhysicsAsset`, `SkeletalMeshImportNode.h:65`), not
on the asset.

---

## Stage 6 — The visibility gate is not optional

I read the solver gate. `FClothSimulationProxy::ShouldEnableSolver`, `ClothSimulationProxy.cpp:1092-1108`:

```cpp
switch (SolverMode) { case ...EnableSolverForSimulateRecord: return true;
                      case ...DisableSolverForPlayback:    return false;
                      case ...Default: default:
                          if (ClothSimulationContext->CacheData.HasData()) return false; }
return bSolverCurrentlyEnabled;
```

**No visibility, no distance, no frustum.** 5.8.3 has no sim-only-when-in-frame behaviour. An off-screen
cloak costs full price every frame unless suspended by hand.

- **Correct lever:** `bSuspendSimulation` (`ClothComponent.h:463`), setters `SuspendSimulation()` /
  `ResumeSimulation()` (`:149`, `:153`). Drive it from `WasRecentlyRendered()`.
- **Wrong lever:** `bEnableSimulation = false` (`ClothComponent.h:459`, setter `:164`). Different flag, and
  switching simulation off reverts the mesh to the skinned pose, so the cloak **pops** on re-acquire.

Record this in `BP_Threat` as a tick that mirrors `WasRecentlyRendered()` into `bSuspendSimulation`.

---

## Stage 7 — Measure. `stat cloth` does not exist.

**The command is `stat ChaosClothAsset`** (`ClothAssetPrivate.h:9`). The legacy plugin's group is
`ChaosCloth` (`ChaosClothPrivate.h:9`). `stat cloth` returns nothing in 5.8.3 — I searched the whole engine
and there is no such group.

The five counters, declared at `ClothSimulationProxy.cpp:29-33`:

| Counter | What it is | Why you care |
|---|---|---|
| **ClothSimulationProxy Tick Physics** | the solve | **this is the number the ≤0.5 ms heuristic is about** |
| ClothSimulationProxy Tick Game | game-thread prep | overhead, not the solve |
| ClothSimulationProxy Write Simulation Data | sim → render | **not free** on a 1,300-vertex sheet |
| ClothSimulationProxy Calculate Bounds | bounds refresh | scales with vertex count too |
| ClothSimulationProxy End Parallel Cloth Task | task-graph join | measures contention |

Add `stat ChaosSolver` (`ChaosSolverEnginePluginPrivate.h:12`) and `stat Chaos` (`ChaosStats.h:8`) for the
solver thread and iteration counts.

**Measure four configurations, and do not quote any of them from memory:**

1. cloak visible, this threat only
2. cloak suspended via Stage 6 (to size the gate's actual saving)
3. **with the rest of the night load running** — the budget is per-frame-per-cloak, and the night has
   multiple threats
4. both, in `stat startfile` for a whole night, if you want the honest average

**Do not compare against ≤0.5 ms.** That heuristic is scoped to a sub-300-vertex sim mesh. The mesh this
runbook produces is ~1,000–1,500 — **3.3–5× that range** — and the 299-vertex mesh that *was* in range by
count was 87% boundary with a 135 cm longest edge, i.e. cheap because it was wrong, not cheap because it
was good. Until Stage 7 has a number, the cloak's cost is `UNMEASURED`.

---

## Stage 8 — Acceptance, and the two visual gates

A cloth cloak is not accepted on a green log. It is accepted on:

- [ ] 20/20 solver properties `APPLIED` with read-back
- [ ] MaxDistance map length == sim vertex count (Stage 3.1)
- [ ] the pin reads as a **continuous** collar, not discrete anchors. This is the failure this whole runbook
      exists to prevent: 7 anchors at 8.9–23.9 cm spacing scallops and can rotate about the ring
- [ ] no pop when the cloak is suspended and resumed (Stage 6)
- [ ] `stat ChaosClothAsset` numbers recorded **with the night load running**
- [ ] **eyes on a render, per project rule.** Every geometry iteration ends with a visual verdict. Use
      `view_selected` + MATERIAL shading; the gate is the orchestrator's native vision via `read`, not
      `ask-eyes.ps1`.

Then: **does the cloak read as cloth, and is the pin visible as a line of attachment?** On a hooded
antagonist in the dark at 3 m, a broken pin silhouette is the first thing a viewer sees.

---

## Rollback

The cloth is additive: a cloth asset, a Dataflow graph, and a clothing-data entry. If Stage 4 or 7 fails,
unbind the clothing data from `BP_Threat` and Grandpa returns to `GN_Hood_Rigid` + the rigid cloak. **No
existing asset is modified by any step in this runbook**, which is the point of importing under a fresh name.

---

## What this runbook does not settle

- **The pin has to be re-mapped before Stage 1 is worth running.** The `MaxDistance` channel currently on
  disk carries 7 anchors on a 299-vertex mesh, 8.9–23.9 cm apart. The fix is a *selection change against
  existing data*, not a re-model: keep the **192 cap-rim vertices** of the authored sheet at weight 1.0
  (measured spacing 1.11 / 1.45 / 2.35 cm, median 1.45) and drop the 1,056 cap-interior vertices to 0.0.
  See `Research/cloth_pin_collapse_verdict_2026-09-29.md` §1.3–1.4. **Until that re-export exists, Stage 1
  will import a pin that is already broken**, and no amount of engine configuration repairs it.
- **Whether the pin survives the UE FBX round-trip is still `UNVERIFIED`.** The Blender carrier proved it
  survives *Blender's* FBX reader (`cloth_pin_carrier_decimated.json:39-57`, `verified: true`, `lost: 0`)
  and its own handoff note (`cloth_pin_carrier_decimated.py:386-390`) says explicitly that this says
  nothing about UE. Stage 1.2 is the first real test.
- **`setup_cloak_cloth.py` has never been executed.** 2,100 lines, 20 solver rows, dry-run clean.
- **The cloth classes have never been loaded.** The plugin entries exist in the `.uproject`; the editor has
  not restarted since. Stage 0.3 is the gate.
