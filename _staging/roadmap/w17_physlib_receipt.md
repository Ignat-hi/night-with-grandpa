# W17-PhysLib — the PhysicsAsset authoring seam (2026-12-08)

Lane: build the C++ read/write seam that the blocked physics-asset rebuild needs, its headless
tests, and the editor-side script that will drive it. **No build was run and no editor was
launched** (the brief reserves the build slot for the later merged lane; the actual asset rebuild
runs in a later editor lane). No git operations.

> **Update 2026-12-08:** the merged lane has since compiled this translation unit and run the
> suite. Attempt 4 found six `GrandpaNight.PhysicsAsset.*` reds — all six diagnosed, fixed and
> quoted in **§9**; attempt 5 follows the fixes.

Files this lane created — all four are `??` in `git status`, nothing else was touched:

| File | Role |
|---|---|
| `Source/GrandpaNight/GNPhysicsAssetLibrary.h` | the published surface (types + 5 static UFUNCTIONs) |
| `Source/GrandpaNight/GNPhysicsAssetLibrary.cpp` | real bodies under `#if WITH_EDITOR`, refusal stubs under `#else` |
| `Source/GrandpaNight/Tests/GNPhysicsAssetLibraryTests.cpp` | 17 headless tests, synthetic assets, real write path |
| `_staging/build/rebuild_physics_v3.py` | editor-side driver: create → apply → census → verify → save |

`git diff --stat -- Source/GrandpaNight/GrandpaNight.Build.cs` is **empty**; the module's
dependency lists are unchanged.

---

## 1. Why this library exists (the measured problem, not a preference)

`UPhysicsAsset::SkeletalBodySetups` is `UPROPERTY(instanced)` with **no specifier**
(`PhysicsAsset.h:212-213`), and `ConstraintSetup` is the same shape (`:219-220`). Python 5.9
exports a property only when it is `CPF_BlueprintVisible | CPF_BlueprintAssignable` or carries
valid `PythonReadOnly`/`PythonReadWrite` metadata:

- `PyGenUtil.cpp:2083-2087` — `IsScriptExposedProperty` returns
  `!ScriptNoExport && (CPF_BlueprintVisible | CPF_BlueprintAssignable || IsPythonMetaDataOnlyProperty)`.
- `PyGenUtil.h:1266-1268` — the Python metadata is "only valid on a property with none of the
  editor/Blueprint flags"; `:1273-1278` — "the flag-based property access checks (which require
  the editor/Blueprint flags)".
- `PyGenUtil.cpp:2422-2426` — the editor-only export path additionally requires `CPF_Edit`, which
  the body/constraint arrays do not have.

So in 5.9 both the attribute path and `get_editor_property` fail (the blocked editor lane measured
both). In 5.8 the attribute path still enumerated the bodies — this is a **5.9 binding
regression**, which is why the old v2 plan looked viable and is not.

`FPhysicsAssetUtils` (the engine's `CreateNewBody` / `CreateNewConstraint`, `CreateFromSkeletalMesh`)
is exported `PHYSICSUTILITIES_API` from the Developer module `PhysicsUtilities`
(`Engine/Source/Developer/PhysicsUtilities`). The project's own boundary test forbids it:

- `Tests/GNModuleBoundaryTests.cpp:368-371`:
  ```cpp
  static bool IsForbiddenType(const FString& Type)
  {
      return Type != TEXT("Runtime");
  }
  ```

Adding that dependency would be an editor/Developer module in the runtime graph — the exact thing
the Shipping target was fixed by removing. So the split is: **Python calls the engine generator
once; the library reads and writes the body set in C++**, using only Engine/CoreUObject/PhysicsCore
symbols the module already depends on.

---

## 2. Library surface

`UCLASS() UGNPhysicsAssetLibrary : public UBlueprintFunctionLibrary` — all functions static,
`BlueprintCallable`, declared **unconditionally** in the header.

| Function | Kind | Behaviour |
|---|---|---|
| `ApplyBodyTable(UPhysicsAsset*, const TArray<FGNPhysicsBoneSpec>&)` | write | whole table: find by bone, create if asked, shape capsules, empty NC rows, read every body back |
| `ApplyOneBody(UPhysicsAsset*, const FGNPhysicsBoneSpec&)` | write | one row; skips the unexpected-body gate (the Python marshalling fallback) |
| `CensusBodySet(UPhysicsAsset*)` | **read-only** | every body's bone/element count/first sphyl radius+length/collision flag, plus constraint count. The read path 5.9 Python lost |
| `EnsureBodyForBone(UPhysicsAsset*, FName)` | write | Plan B body creation, mirroring `CreateNewBodyAtIndexInternal`; dedupes by `FindBodyIndex` |
| `EnsureConstraintForBone(UPhysicsAsset*, FName child, FName parent)` | write | Plan B joint with the generator's own recipe; dedupes by `FindConstraintIndex`; refuses a joint whose existing parent differs |

Types: `EGNPhysicsBodyRole` (`Capsule`, `NoCollision`); `FGNPhysicsBoneSpec` (`BoneName`, `Role`,
`RadiusCm`, `LengthCm`, `bRequired`, `bCreateIfMissing`, `ParentBoneName`); `FGNPhysicsBoneReport`
(per-bone read-back incl. `CollisionEnabled`, `ShapeSummary`, `Notes`, `Failures`);
`FGNPhysicsAssetResult` (`bPassed`, counts, `Bones`, one-line `Summary`, `Failures`).

Write policy, stated because each half was a measured failure somewhere in this project:

- **Capsule replacement preserves the generator's frame.** Exactly one sphyl in the body → keep its
  `Center`/`Rotation`/name, replace only `Radius`/`Length`. A body whose composition is anything
  else (extra boxes, multiple sphyls) is **refused**, not flattened — deleting authored geometry to
  fit a table is how a phantom collider appears.
- **A body with no geometry** (all bodies created by the engine's own `CreateNewBody` are empty,
  `PhysicsAssetUtils.cpp:109-131`: it sets CTF, PhysType, BoneName, array slot and index maps —
  no shape) gets its frame from the **preview mesh's reference skeleton**: first child with a
  non-zero rest translation → midpoint + `FQuat::FindBetweenNormals(Up, Dir)`. If the preview mesh
  or the bone/child is absent, the row is **refused** — the frame is never guessed.
- `CollisionTraceFlag = CTF_UseSimpleAsComplex` and
  `DefaultInstance.SetCollisionEnabled(QueryAndPhysics, /*bUpdatePhysicsFilterData=*/false)`;
  NC rows get `AggGeom.EmptyElements()` + `SetCollisionEnabled(NoCollision, false)`.
- Nothing is saved by the library; the caller saves only after `bPassed`.

---

## 3. Guard proof — Shipping dependency graph unchanged

1. **No `PhysicsUtilities` reference anywhere.** The .cpp's entire include set (re-read this
   session) is:

   ```
   GNPhysicsAssetLibrary.h
   PhysicsEngine/PhysicsAsset.h                    <- OUTSIDE the guard (GetPathName in stubs)
   #if WITH_EDITOR
   Logging/LogMacros.h                             <- Core
   Engine/SkeletalMesh.h                           <- Engine  (GetRefSkeleton, :2119)
   PhysicsEngine/AggregateGeom.h                   <- Engine
   PhysicsEngine/BodySetup.h                       <- Engine
   PhysicsEngine/ConstraintInstance.h              <- Engine
   PhysicsEngine/PhysicsConstraintTemplate.h       <- Engine
   PhysicsEngine/SkeletalBodySetup.h               <- Engine
   PhysicsEngine/SphylElem.h                       <- Engine
   UObject/Package.h, UObject/UObjectGlobals.h     <- CoreUObject
   #else  ... 5 refusal stubs ... #endif
   ```

   `PhysicsAsset.h` is included above the guard deliberately: the `#else` stubs call
   `PhysicsAsset->GetPathName()`, and with only the header's forward declaration that branch does
   not compile.
2. **No Build.cs edit** — `git diff --stat` on it is empty, so `GNModuleBoundaryTests.cpp:368-371`
   evaluates exactly the inputs it evaluated before. Nothing new enters either list.
3. **Shipping stubs exist because UHT emits an exec thunk for every UFUNCTION into every
   configuration.** A declaration with no definition outside the editor is a `LNK2001`; the
   project has already paid for that lesson in `GNClothCollectionAuthor.cpp` (Shipping stub,
   measured 2026-11-22). Every stub returns `bPassed=false` and names the compiled-out operation;
   none reports success.

---

## 4. Engine citations — every symbol, re-read 2026-12-08 from `E:\fortnite\UE_5.9`

| Symbol | Where | Quote / fact |
|---|---|---|
| `SkeletalBodySetups` | `Runtime/Engine/Classes/PhysicsEngine/PhysicsAsset.h:212-213` | `UPROPERTY(instanced)` / `TArray<TObjectPtr<USkeletalBodySetup>>` |
| `ConstraintSetup` | same file `:219-220` | `UPROPERTY(instanced)` / `TArray<TObjectPtr<class UPhysicsConstraintTemplate>>` |
| `FindConstraintIndex` | same `:302-303` | `ENGINE_API int32 FindConstraintIndex(FName ConstraintName) const;` |
| `DisableCollision` / `EnableCollision` | same `:338` / `:341` | public `ENGINE_API` |
| `UpdateBoundsBodiesArray` / `UpdateBodySetupIndexMap` | same `:359` / `:362` | public `ENGINE_API` |
| Python export rule | `PythonScriptPlugin/Private/PyGenUtil.cpp:2083-2087` | `IsScriptExposedProperty` = `!ScriptNoExport && (CPF_BlueprintVisible|CPF_BlueprintAssignable || IsPythonMetaDataOnlyProperty)` |
| Python metadata validity | `PyGenUtil.h:1266-1268`, `:1273-1278` | only on properties with none of the editor/Blueprint flags; flag checks require those flags |
| Editor-only export path | `PyGenUtil.cpp:2422-2426` | `ShouldExportEditorOnlyProperty` additionally requires `CPF_Edit` |
| `CreatePhysicsAsset` (the Python call) | `Editor/SkeletalMeshEditor/Public/SkeletalMeshEditorSubsystem.h:324-325` | `static UE_API UPhysicsAsset* CreatePhysicsAsset(USkeletalMesh*, bool bSetToMesh = true, int32 LodIndex = 0)`; doc `:317-323` "same settings as if it were created through FBX import" |
| `CreateNewBodyAtIndexInternal` | `Developer/PhysicsUtilities/Private/PhysicsAssetUtils.cpp:109-131` | `NewObject` `:111`, `CTF_UseSimpleAsComplex` `:113`, `PhysType_Default` `:115`, `BoneName` `:117`, array assign `:119`, `UpdateBodySetupIndexMap/UpdateBoundsBodiesArray` `:121-122`, `DisableCollision` loop `:124-130` — **no geometry is written** |
| `CreateNewBody` dedupe | same `:1660-1674` | returns the existing index via `FindBodyIndex` `:1664-1668` |
| `CreateNewConstraint` dedupe | same `:1628-1635` | returns the existing index via `FindConstraintIndex` `:1631-1635` |
| Generator joint recipe | same `:496-547` | walks up to the nearest parent **body** `:504-523`; `ACM` swing/twist `:532-534`, `ConstraintBone1/2` `:537-538`, `SnapTransformsToDefault(All)` `:539`, `SetDefaultProfile` `:541`, `DisableCollision` `:544` |
| `SetDefaultProfile` | `PhysicsConstraintTemplate.h:121-126` | inside `#if WITH_EDITOR` |
| `SnapTransformsToDefault` | `ConstraintInstance.h:1126`, impl `ConstraintInstance.cpp:304-330` | `WITH_EDITORONLY_DATA` (`:284`/`:330`) |
| parent transform source | `ConstraintInstance.cpp:286-297` | `PhysicsAsset->GetPreviewMesh()->GetRefSkeleton()` only; `Identity` fallback |
| `ConstraintBone1/2` | `ConstraintInstance.h:269` / `:276` | `FName`, "child"/"parent" |
| angular motion setters | same `:434` / `:466` / `:498` | `SetAngularSwing1Motion`, `SetAngularSwing2Motion`, `SetAngularTwistMotion` |
| `EConstraintTransformComponentFlags` | same `:33-47` | `All` at `:46` |
| `SetCollisionEnabled` | `BodyInstance.h:1264` | `(ECollisionEnabled::Type, bool bUpdatePhysicsFilterData = true)` |
| `GetCollisionEnabled` | `BodyInstance.h:1275-1278` | default `bCheckOwner = true`; the library passes `false` |
| `ECollisionEnabled` | `EngineTypes.h:1813-1831` | `NoCollision`, `QueryOnly`, `PhysicsOnly`, `QueryAndPhysics`, `ProbeOnly`, `QueryAndProbe` |
| `EmptyElements` | `AggregateGeom.h:547-559` | empties every shape array + render info |
| shape name/mass | `ShapeElem.h:93`, `:96`, `:105` | `GetName`, `SetName`, `SetContributeToMass` |
| sphyl fields | `SphylElem.h:26-40` | `Center`, `Rotation`, `Radius`, `Length`; "add Radius to both ends" |
| `GetRefSkeleton` | `SkeletalMesh.h:2119` | `virtual const FReferenceSkeleton& GetRefSkeleton() const` |
| `SetRefSkeleton` | `SkeletalMesh.cpp:7332-7344` | assigns the skeleton; only touches a `USkeleton` if one is already set — safe on a transient mesh |
| `FReferenceSkeletonModifier` | `ReferenceSkeleton.h:64-96` | ctor `:70`, `Add` `:78`, `FindBoneIndex` `:90`, `GetRefBoneInfo` `:93` |
| raw vs final skeleton | `ReferenceSkeleton.h:202-221` vs `:261-270` | `Add` writes RAW arrays; `GetRefBoneInfo`/`GetRefBonePose` return FINAL arrays |
| modifier rebuild | `ReferenceSkeleton.cpp:10-18` | dtor calls `RebuildRefSkeleton(Skeleton, true)` — the supported build route |
| `GetPreviewMesh` / `SetPreviewMesh` | `PhysicsAsset.cpp:863-879` / `:943-969` | `SetPreviewMesh` opens a **modal dialog** if any body bone is missing from the mesh (`:950-959`) — headless tests ensure the bones exist first |
| `FindBetweenNormals` | `Core/Public/Math/Quat.h:622` | geodesic rotation between unit normals |

---

## 5. Python entry points — `_staging/build/rebuild_physics_v3.py`

Follows v2's conventions exactly: `PREFIX = "[rebuild_physics_v3]"`, `emit/warn/error/finish`,
`RESULT rc=<n> <STATUS>` + `DONE` markers, `SystemExit` rc, deferred `import unreal`
(`py_compile`-clean outside the editor), `--key=value` / `GN_PHYSICS_<KEY>` / DEFAULT with the
effective source printed in `ARGS`.

**Modes:** `auto` (default; populated target → `readback`, otherwise `write`), `probe` (read-only
census + S + JSON), `write`, `readback` (fresh-process gate). Run 1 writes; run 2 auto→readback —
that is the idempotence route.

**The table is a JSON sidecar** (`_staging/roadmap/physics_table_v3.json` by default): written from
the embedded `TABLE_ROWS` when absent, **then always read back**, so the run consumes the file, not
the Python list. 24 rows = 18 capsule rows (17 required + optional `neck`, `create_if_missing=true`,
parent `spine_03`) + 6 NoCollision rows (`foot_L/R`, `root`, `jaw`, `fingers_L/R`). The numbers are
the design §2.2 `R_asset`/`L_asset` values, identical to `rebuild_physics_v2.py:115-135`.

**Sequence:** S gate (measured `2*BoxExtent.Z` vs `TABLE_S = 1.077722` ± 0.001, abort on drift) →
backup precondition (mesh always; the target asset only if it exists) → existing-asset precheck
(>2 bodies → **rc=3, nothing written**) → `unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)`
→ post-create roster gate (all 17 required capsule bones, extras refused, `constraints == bodies-1`)
→ `apply_body_table` (tries a plain Python list, then `unreal.Array`, then per-row `apply_one_body`)
→ in-process `census_body_set` verification against the table (**before any save**) → save the
asset → save the mesh only with the **cloth-count gate** (`mesh_clothing_assets` before == after;
design V4.1) → JSON receipt.

**Explicit refusals, each with its own message:** missing library in the editor (rc=4, "build the
project, nothing was written"), S drift, >2-body target, roster missing/extras, wrong returned
package, apply failure, verify failure, constraint-count mismatch, cloth-count change.

Correction carried from the research note (`research_physicsasset_api_2026-12-08.md` Contradiction
1): v2's claim that `CreateNewConstraint` "appends every time" is contradicted by 5.9 source
(`PhysicsAssetUtils.cpp:1631-1635`). v3 prints that regeneration semantics are **untested
caution**, not a proven safety invariant — and keeps the >2-body refusal because end-to-end
regeneration is still unmeasured.

---

## 6. Tests written — 17, `GrandpaNight.PhysicsAsset.*`

All `EAutomationTestFlags::EditorContext | ProductFilter`, guarded
`#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR`. Every test drives the **real** library functions
against a synthetic transient `UPhysicsAsset`; nothing is stubbed.

- `ApplyBodyTable.RefusesNullOrEmpty`, `.RefusesDuplicateRows` — input guards.
- `.ShapesAndEmpties` — capsule written (radius/length/CTF/collision read back), NC body emptied;
  asserts the generator's `Center (1,2,3)` / `Rotation (5,0,0)` survive the reshape.
- `.MissingRequiredBodyFails`, `.AbsentOptionalBodyIsNotAFailure`, `.AbsentNoCollisionBodyIsSkipped`,
  `.UnexpectedBodyFails` — the four roster outcomes.
- `.RefusesUnknownGeometryComposition` — a two-element body is refused and left with both elements.
- `.ApplyTwiceIsIdempotent` — second call changes nothing (counts and geometry identical).
- `.CreatesBodyAndJointWithSkeletonFrame` — create path, frame from the reference skeleton
  (`frame_from_reference_skeleton(child=head)`, Center `(0,0,6)`, identity rotation), joint fields
  (`JointName`/`ConstraintBone1/2`/`ACM_Limited`).
- `.CreateWithoutPreviewMeshFailsLoudly` — created but unshaped, with
  `empty_body_and_no_preview_mesh_for_frame`, `bPassed=false`; the joint IS still created and
  counted, so the failure is attributable.
- `.CreateWithoutParentIsRefused` — an unjointed body is refused.
- `CensusBodySet.ReadsBackEveryBody` — read path returns every body.
- `EnsureBodyForBone.Dedupes`; `EnsureConstraintForBone.RejectsADifferentParent`,
  `.RequiresBothBodies`; `ApplyOneBody.LeavesOtherBodiesUntouched` (`untouched=1` summary).

The preview mesh is built with `FReferenceSkeletonModifier` on a transient `USkeleton`
(pelvis→neck→head, +Z 12 cm per child) — the engine's own build route
(`ReferenceSkeleton.cpp:10-18`), not raw `Add` (`ReferenceSkeleton.h:202-221` writes only the RAW
arrays; the getters read FINAL, `:261-270`).

**What these tests cannot prove:** that `create_physics_asset` on the real `GN_Grandpa_v43` mesh
produces the 19-body / 18-constraint roster on 5.9. That needs the editor and is the first gate in
`rebuild_physics_v3.py`; it is UNVERIFIED here, not implied by a green suite.

---

## 7. Verification performed this session (and what it is worth)

1. **`py_compile`**: `COMPILE_OK`, 33 function definitions, `import unreal` confirmed **not** at
   module level (AST check). This proves the driver is syntactically valid Python; it proves
   nothing about the C++.
2. **Offline self-test of the pure-Python gates** (no editor, no `unreal`):
   - sidecar wrote 24 rows from `TABLE_ROWS`, second `load_table` read it back without rewriting;
   - positive control: a census matching the table → `fails: []`, `counts: bodies=20 qap=18 nc=2
     neck=present`;
   - negative controls, each fired: `pelvis: radius 8.5000 expected 8.7340`;
     `hand_R: required capsule body missing`; `foot_L: NoCollision body carries 2 element(s)` +
     `collision=QueryAndPhysics expected NoCollision`; `tail_01: body the table does not name`.
   Output ended `SELFTEST OK`.
3. **Workspace check**: the four new files are `??`; `GrandpaNight.Build.cs` has an empty diff.

---

## 8. UNVERIFIED — with the exact check that settles each

| # | Not proven here | Settled by |
|---|---|---|
| 1 | ~~**The C++ compiles at all.**~~ **SETTLED 2026-12-08 by the merged lane's build** — proof is execution, not a compile line: all 17 tests ran and the library emitted `[GNPhysAsset]` lines (`_staging/testrun_w17_nullrhi.log.copy:4823-4949`), which needs the TU compiled and linked. | — (settled) |
| 2 | **The 17 tests pass.** **Selected: yes — all 17 ran.** Attempt 4: **11 Success / 6 Fail**, all six diagnosed in §9 (five test-side expected-error declarations, one product `CreatedCount`); the six fixes are in the working tree, unbuilt. | Attempt 5 (merged lane re-run): all six green, none of the other 11 moved. |
| 3 | **The generated roster on the real mesh (5.9).** The 19 bodies / 18 constraints is a 5.8 measurement; research note says "have the lane re-run it and dump the count from C++". | `rebuild_physics_v3.py --mode=write`: its `ROSTER bodies=… constraints=… neck=…` line is a C++ census of the real asset, and it **aborts before any save** if the roster differs. |
| 4 | **Real-asset read-back values** (`R_asset`/`L_asset` actually authored, cloth intact, mesh link). | Same run's `VERIFY PASS` line, then a fresh process with `--mode=readback` (must print `READBACK PASS`), then the existing cloth suite gate. |
| 5 | **The Python property spellings of the UPROPERTYs** (`b_passed` vs `passed`, etc.). Cannot be measured without an editor. | The driver prints `SPEC field names: …` on the first write run; it also tries the raw C++ names through `get_editor_property`/`set_editor_property`, so the resolved spelling is in the log — read it, don't assume. |
| 6 | **Regeneration semantics of `create_physics_asset` over an existing populated asset.** Source dedupes by name; end-to-end is unmeasured. | The >2-body refusal keeps this path unreachable; to measure it deliberately, use a scratch asset, never the target. |
| 7 | **The `#else` refusal stubs link and run in Shipping.** | The merged lane's Shipping build (the `GNClothCollectionAuthor` precedent says this shape links; it has not been built here). |
| 8 | **The design numbers themselves** are inherited from v2 / design §2.2 (R177 × mesh_height/177). They were not re-derived against the mesh in this lane. | The S gate re-measures `S` from the live mesh on every run and aborts on drift > 0.001; if it passes, the inherited table is still dimensionally correct for this mesh. |

---

## 9. Merged suite verdict — attempt 4 (run by the merged lane, not by this one)

The merged build lane compiled this translation unit and ran the suite
(`_staging/testrun_w17_nullrhi.log.copy`; in-log stamps run ~5 h behind wall clock).
Verdict: **351 found / 340 Success / 11 Fail / MISSING 0**. Re-counted here from the log's own
`Result={Fail}` lines: **11** reds, of which **exactly six** are `GrandpaNight.PhysicsAsset.*`
(`:4854`, `:4864`, `:4874`, `:4896`, `:4913`, `:4933`). The other five belong to other lanes
(`Hud.Battery :4485`, `PhysicalMaterial :4801`, the by-design chase-geometry test `:5716`,
`Menu.Rebind :7758`, `Narrative :8038`).

**No INSTRUMENT-class failure among the six** — in every one the fixture, the synthetic asset and
the harness behaved as designed. Two mechanisms, five instances of one and one of the other.

### 9.1 Five Apply* reds = TEST (undeclared expected error), not product

`ApplyBodyTable` logs every refusal at Error **on purpose** (`.cpp:612-615`, `if (!R.bPassed)`),
and UE automation fails a test on ANY undeclared Error logged while it runs. In all five every
assertion PASSED (no `Expected ... to be` line in the block); the sole cause is the product's own
refusal line, which each test deliberately drives:

| Test | The one line that failed it |
|---|---|
| `.ApplyBodyTable.CreateWithoutParentIsRefused` | `:4853` `APPLY failures: create_without_parent:neck` |
| `.ApplyBodyTable.CreateWithoutPreviewMeshFailsLoudly` | `:4863` `... shape_failed:neck(empty_body_and_no_preview_mesh_for_frame)` |
| `.ApplyBodyTable.MissingRequiredBodyFails` | `:4873` `... missing_required_body:pelvis` |
| `.ApplyBodyTable.RefusesUnknownGeometryComposition` | `:4895` `... shape_failed:pelvis(no_single_generated_sphyl(...))` |
| `.ApplyBodyTable.UnexpectedBodyFails` | `:4912` `... unexpected_body:jaw` |

Fix — one shared declaration in the fixture namespace
(`Tests/GNPhysicsAssetLibraryTests.cpp:147-150`) and one call immediately before each driven
Apply (`:290`, `:342`, `:400`, `:571`, `:599`):

```cpp
	static void ExpectOneApplyRefusal(FAutomationTestBase& Test)
	{
		Test.AddExpectedErrorPlain(TEXT("APPLY failures"), EAutomationExpectedErrorFlags::Contains, 1);
	}
```

`Occurrences = 1` is exact, so this is not suppression: if the refusal stops being logged at
Error, the declaration fails the test for a message that never arrived. Same mechanism and
reasoning already in-tree at `GameplayParkTests.cpp:1714-1731` and
`GNPhysicalMaterialTests.cpp:329-333`.

Header lines, re-read this session (not inherited from any brief):

- `AutomationTest.h:1993` — `CORE_API void AddExpectedError(FString ExpectedPatternString, EAutomationExpectedErrorFlags::MatchType CompareType = EAutomationExpectedErrorFlags::Contains, int32 Occurrences = 1, bool IsRegex = true);`
- `AutomationTest.h:2005` — `CORE_API void AddExpectedErrorPlain(FString ExpectedString, EAutomationExpectedErrorFlags::MatchType CompareType = EAutomationExpectedErrorFlags::Contains, int32 Occurrences = 1);`
- The blanket switches exist and are deliberately **NOT** used — `AutomationTest.h:1747-1750`
  (`static CORE_API bool bSuppressLogWarnings; static CORE_API bool bSuppressLogErrors;` …) and
  the accessor `:2046` `virtual bool SuppressLogErrors() { return bSuppressLogErrors; }`. They
  would hide every Error in the test, including one this lane did not predict; the matched
  declaration hides exactly one line and fails if that line is absent.

The variant used is **`AddExpectedErrorPlain`**: the same matched API as `:1993`, with the pattern
taken literally instead of as regex — the product line is `[GNPhysAsset] APPLY failures: …`, which
has no regex metacharacters either way, and the Plain form is the one with the in-tree precedent
(`GameplayParkTests.cpp:1729`; the regex form is at `GNPhysicalMaterialTests.cpp:333`). Both
declarations sit in the `public:` block opened at `:1735`.

### 9.2 The Dedupes red = PRODUCT (`EnsureBodyForBone` under-reported `CreatedCount`)

`...EnsureBodyForBone.Dedupes` failed exactly ONE assertion (`:4935`
`Expected 'the first call creates the body' to be 1, but it was 0`; the `(600)` in the message is
a callstack-derived pointer — the message names the assertion) and emitted **no** product log
line. `TestTrue("the first call passes")`, `TestEqual("the body count grew to two", BodyCount, 2)`
and the `no_joint_created` note all passed, so the body WAS created and only the counter was
wrong.

Cause: `FinishResult` only FORMATS the struct (`.cpp:503-514`); the per-row verbs accumulate the
counts themselves — `ApplyBodyTable` `.cpp:573-575`, `ApplyOneBody` `.cpp:649-651` — and
`EnsureBodyForBone` had no counterpart, so `Rep.bCreated` never reached the asset-level count.
Fix (`.cpp:774`):

```cpp
	R.CreatedCount = Rep.bCreated ? 1 : 0;
```

### 9.3 Attempt 5 — expectation, and why each fix stays load-bearing

- All six `GrandpaNight.PhysicsAsset.*` reds green; the other five reds are other lanes' and
  none of the 11 green physics tests moved.
- Revert test: deleting the five `ExpectOneApplyRefusal` calls re-reds the five on the same
  single Error line; reverting the one `CreatedCount` line re-reds `Dedupes` on the same single
  assertion. Both fixes are therefore proven able to fail, not just able to pass.

---

## 10. Files

- `E:\GNight\Source\GrandpaNight\GNPhysicsAssetLibrary.h` — surface + the file header that records
  the 5.9 regression and the Shipping-stub contract (360 lines)
- `E:\GNight\Source\GrandpaNight\GNPhysicsAssetLibrary.cpp` — 921 lines, real bodies `:33-859`,
  stubs `:860-921` (both re-measured after the §9.2 edit)
- `E:\GNight\Source\GrandpaNight\Tests\GNPhysicsAssetLibraryTests.cpp` — 724 lines, `:25` guard,
  fixture namespace + `ExpectOneApplyRefusal` `:42-151`, test bodies `:153-724`
- `E:\GNight\_staging\build\rebuild_physics_v3.py` — the driver (not run)
- This receipt: `E:\GNight\_staging\roadmap\w17_physlib_receipt.md`
