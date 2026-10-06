# `BUILD_REPORT.md` truth pass — 2026-10-06, lane W11-5

**Status: DRAFT for deliberate merge. I did not edit `BUILD_REPORT.md`.**

⛔ This lane owns exactly one path: this file. Nothing else was written.
⛔ No UBT run, no editor launch, no `Config/**` edit, no `.uasset` touch.

## 0. Method, and what "re-derived" means here

Every number below came from a command run **in this session**. Where I could not produce the
number, it says **UNVERIFIED** and names where the log would be. I inherited nothing.

Two instruments the project has already paid for:

- Line counting uses `[System.IO.File]::ReadAllLines`, never `Measure-Object -Line`
  (which skips blank lines) and never `Select-String -AllMatches` (which returns an empty
  `.Matches` on a string that is genuinely present).
- A log is cited as `full-filename.log:LINE` plus the exact text, from this session.

**The engine source tree IS on this machine.** This matters for three items below and refutes
a claim in a sibling receipt (§7, §10C).

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine   Engine\Build\Build.version
  "MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3,
  "Changelist": 58210709, "BranchName": "++UE5+Release-5.8"
```

---

## 1. Full LTO — WAS "unproven" → NOW "REFUTED, and the flag census has a mechanism"

### What I measured

| What | Value | Source |
|---|---|---|
| `.rsp` under `Intermediate\` | **118** | this session |
| files containing `/GL` | **25** | this session |
| files containing `/LTCG` | **3** | this session |
| files containing `/Ox` | **25** | this session |
| files containing `/Ot` | **25** | this session |
| **`/O2`** | **0** | this session |
| Shipping link rsp | **1378** lines, mtime **2026-10-06 00:41:00** | `…\Shipping\GrandpaNight-Win64-Shipping.exe.rsp` |
| `.obj` line-hits in it | **1162** | same |
| `.lib` line-hits in it | **123** | same |
| `.lib` matching `UnrealEngine-`/`UnrealEditor-` | **0** | same |
| `/LTCG` | **1 line, `:15`** | same |
| `/O2` | **0 lines** | same |

`/O2` is **zero in all 118 response files**. The optimisation flags are `/Ox` `/Ot`.
**"Whole-program optimised" must never be quoted as if it meant `/O2`.** ✅ confirmed.

### The mechanism nobody had written down — and it is what the "25 files" count hides

`/GL` is in **25** files, and they are all **SharedPCH** rsp files plus the two
`GrandpaNight.Shared.rsp`. **The project's own per-object response files contain no `/GL` at
all.** Each is a 14-line stub whose line 2 is an `@responsefile` include:

```
Intermediate\Build\Win64\x64\UnrealGame\Shipping\GrandpaNight\GNCharacter.cpp.obj.rsp
  :1 => "E:/GNight/Source/GrandpaNight/Character/GNCharacter.cpp"
  :2 => @"E:/GNight/Intermediate/Build/Win64/x64/UnrealGame/Shipping/GrandpaNight/GrandpaNight.Shared.rsp"
  :7 => /Fo"...GNCharacter.cpp.obj"
  :14 => /wd5054
```

and the flags live in the included file:

```
Intermediate\Build\Win64\x64\UnrealGame\Shipping\GrandpaNight\GrandpaNight.Shared.rsp  (258 lines)
  :22 => /Ox
  :23 => /Ot
  :24 => /GF
  :25 => /GL
  /O2  => 0        /LTCG => 0
```

**This is a new pointer-shaped trap, and it is a live one.** A lane that opens
`GNCharacter.cpp.obj.rsp` to check whether the project is `/GL` finds nothing, and can
correctly-but-wrongly conclude "`/GL` is not on the project's objects". The claim survives
only because of the `@` on line 2. **To check this, read the `.obj.rsp` *and* the file it
includes.** I checked all 26 project-owned `.obj.rsp` under both `UnrealGame/Shipping` and
`UnrealEditor/Development`: 0 carry `/GL` of their own; all 26 include a Shared rsp.

### ⛔ The 35 / 1126 split is UNVERIFIED, and it is not re-derivable here

The brief asks for "35 of 1161, 1126 not". **I could not reproduce this and I am not
restating it.** What I can state as measured:

- The link rsp carries `/LTCG` **exactly once**, at `:15`, as the link flag, and
  **no per-object marker**. LTCG-ness is a property of each object's own compile step and is
  not written into any response file on this box.
- The split's denominator is retired anyway. `1161` was superseded by `1162` (this session,
  rsp mtime 06-10 00:41). `1165` appears in the working-tree `BUILD_REPORT.md`; **I measured
  `1162`**.
- **Do not repair it by arithmetic.** Counting LTCG objects requires the per-file compile logs
  with `/GL` echoed per invocation; I found no such log on disk.

So the honest form is: *`/GL` is on the project's objects (via the shared response file),
`/LTCG` is on both link steps, `/O2` is nowhere, and engine code arrives as objects rather
than libraries. **The per-object LTCG split is UNVERIFIED and should not be quoted.***

---

## 2. The "22 prebuilt engine import libraries" — WAS "22 in Shipping" → NOW "the Editor link, and 22 is retired"

### Re-pointed, and re-measured

| Link | rsp | lines | `.obj` | `.lib` | `UnrealEditor-*.lib` | `/LTCG` |
|---|---|---|---|---|---|---|
| **Shipping** | `GrandpaNight-Win64-Shipping.exe.rsp` | 1378 | 1162 | **123** | **0** | `:15` |
| **Editor** | `UnrealEditor-GrandpaNight.dll.rsp` | 116 | 11 | **57** | **32** | `:14` |

The attribution is **CONFIRMED and structurally re-derived**: the Shipping link consumes 123
libraries and **not one of them is an engine module** — they are `zlibstatic.lib`,
`icu.lib`, `BLAKE3.lib`, `oo2core_win64.lib`, `libpas.lib` and so on. The `UnrealEditor-*.lib`
family (Core, CoreUObject, Engine, UMG, Slate, RHI, RenderCore, Chaos, PhysicsCore,
AIModule, NavigationSystem, MovieScene, MovieSceneTracks, LevelSequence, Json, EnhancedInput,
Niagara, AudioMixer, GameplayTasks, AudioExtensions, DynamicMesh, SkeletalMeshDescription,
MeshConversionEngineTypes, AnimationCore, GeometryCore, ChaosClothAsset,
ChaosClothAssetEngine, StreamlineDLSSGBlueprint, StreamlineReflexBlueprint) appears **only**
in the Editor link. ⛔ So "22 prebuilt engine import libraries block LTO in Shipping" was wrong
twice: wrong link, and wrong mechanism.

**⚠ But `22` is now retired *twice* over.** The Editor link reads **57 `.lib` / 32
`UnrealEditor-*.lib`** this session. The working-tree `BUILD_REPORT.md` says 56 / 31, and the
original figure was 22. **Write the number you measured or none; do not write "22" and do not
inherit "31".**

### The project-object count has been drifting for a reason nobody named

Working-tree `BUILD_REPORT.md` records the Shipping project's object count moving
**6 → 9 → 11 → 12 → 13 → 15** across passes and reads it as "the module grew". It did not.
**Measured this session: exactly 9 project-owned objects enter the Shipping link**, and they
are:

```
Module.GrandpaNight.1.cpp.obj … Module.GrandpaNight.8.cpp.obj   (8 unity blobs)
GNClothCollectionAuthor.cpp.obj                                  (1 standalone)
```

Those 8 blobs are **unity build files**, and they `#include` **73 translation units**
altogether (28 + 8 + 8 + 7 + 3 + 7 + 6 + 6):

```
Module.1.cpp  28 includes:  GNCharacter.cpp, GNAudioDirector.cpp, GNAudio24.cpp,
                           GNAudioPlayMap.cpp, + 24 UHT .gen.cpp
Module.2.cpp   8 includes:  GNCutsceneEndpoint.cpp, GNMenuWidget.cpp(→3), GNGameUserSettings.cpp …
Module.3.cpp   8 includes:  GNMenuWidget.cpp, GNThreat.cpp, GNVerbDriver.cpp, GNShotDirector.cpp …
Module.4.cpp   7 includes:  GNVoiceSubsystem.cpp, GrandpaNightGameMode.cpp, Gameplay*Tests.cpp ×4
Module.5.cpp   3 includes:  GNAudioDirectorTests.cpp, GNChaseTests.cpp, GNClothAssetTests.cpp
Module.6.cpp   7 includes:  GNMenuWidgetRenderTests.cpp, GNMainMenuGateTests.cpp …
Module.7.cpp   6 includes:  GNMenuWidgetTests.cpp, GNModuleBoundaryTests.cpp …
Module.8.cpp   6 includes:  GNSubtitleTests.cpp, GNThreatPerceptionTests.cpp …
```

⛔ **Two consequences.**

1. **`GNCharacter.cpp.obj` and `GNThreat.cpp.obj` are not "missing" from the Shipping link** —
   they are compiled *inside* `Module.1.cpp` and `Module.3.cpp`. A roster that greps the link
   rsp for `<Name>.cpp.obj` will miss `GNCharacter`, `GNThreat` and `GrandpaNightGameMode`
   entirely, and has been reporting a number that means nothing.
2. **The object count moves when the unity *partition* moves** — which happens whenever a
   `.cpp` is added — not when the module grows. **The figure is not a project-size metric. Do
   not track it.**

---

## 3. The physical-material key — CONFIRMED, and one of its two numbers is NOT reproducible

### The key is right, the section is right, the failure really is loud

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\Engine\Classes\Engine\Engine.h  (4111 lines)
  :725 => UCLASS(abstract, config=Engine, defaultconfig, transient, MinimalAPI)
  :1399 => /** PhysicalMaterial to use if none is defined for a particular object. */
  :1401 => TObjectPtr<class UPhysicalMaterial> DefaultPhysMaterial;
  :1403 => /** Path of the PhysicalMaterial to use if none is defined for a particular object. */
  :1404 => UPROPERTY(globalconfig)
  :1405 => FSoftObjectPath DefaultPhysMaterialName;
```

`config=Engine` + `globalconfig` ⇒ the section is `[/Script/Engine.Engine]` and it is read
from the **default** config, not per-object. ✅

```
Engine\Source\Runtime\Engine\Private\UnrealEngine.cpp
  :3675 => 	if ( DefaultPhysMaterial == NULL )
  :3677 => 		DefaultPhysMaterial = LoadObject<UPhysicalMaterial>(NULL, *DefaultPhysMaterialName.ToString(), NULL, LOAD_None, NULL);
  :3678 => 		if(!DefaultPhysMaterial)
  :3680 => 			UE_LOGF(LogEngine, Error, "The default physical material (%ls) was not found. Please make sure you have your default physical material set up correctly.", *DefaultPhysMaterialName.ToString());
  :3681 => 			DefaultPhysMaterial = NewObject<UPhysicalMaterial>();
  :3685 => 	UPhysicalMaterial::SetEngineDefaultPhysMaterial(DefaultPhysMaterial);
```

✅ **"Unset is not quiet either" is confirmed**: `:3680` is an `Error` on every boot, and the
substitute is a bare `NewObject` at `:3681` — no asset, so `SurfaceType` is whatever
construction order leaves it. Authored:

```
Config\DefaultEngine.ini   (919 lines this session)
  :764 => [/Script/Engine.Engine]
  :785 => DefaultPhysMaterialName=/Game/GrandpaNight/PhysicalMaterials/PM_GN_Default.PM_GN_Default
```

Commit `fb47eef` "The physical-material key was wrong twice over, and both failures were
silent" — **`Config/DefaultEngine.ini`, 21 insertions, 1 file. Nothing else.**

### ✅ "the string occurs exactly once" — CONFIRMED, and it is not a config key

Scanned **every** `.h/.cpp/.hpp/.inl/.cs` under `Engine\Source` (61 576 files), counting
**lines**, not `.Matches`:

**TOTAL line-hits: 1**

```
Source\Runtime\Experimental\GeometryCollectionEngine\Private\GeometryCollection\GeometryCollectionComponent.cpp
  :1704 => UPhysicalMaterial* UGeometryCollectionComponent::GetPhysicalMaterial() const
  :1709 => 	if(!PhysMatToUse || PhysMatToUse->GetFName() == "DefaultPhysicalMaterial" || PhysMatToUse == GEngine->DefaultPhysMaterial)
```

A hardcoded asset-name comparison inside GeometryCollection. ✅ Not a config key.

### ⛔ "45,303 engine source files" — NOT REPRODUCIBLE. Do not quote it.

The file count is entirely a function of the scope chosen, and no natural scope gives
45 303. Measured, same tree, same session:

| Scope | Files |
|---|---|
| everything under `Engine\Source`, any extension | **65 658** |
| `.h` + `.cpp` + `.inl` + `.cs` under `Engine\Source` | **44 556** |
| `.h` + `.cpp` + `.hpp` + `.inl` + `.cs` under `Engine\Source` | **61 576** |
| `.h` + `.cpp` only | **41 752** |
| `.h` + `.cpp` + `.inl` | **41 959** |
| engine-wide incl. `Plugins` + `Programs`, same 4 extensions | **130 804** |

⛔ **The occurrence count (1) is solid and was re-derived. The denominator is not a property of
the engine — it is a property of whoever typed the glob — so it is exactly the kind of
inherited number this project keeps paying for.** ⚠ `Config\DefaultEngine.ini:768` still
asserts *"appears exactly once in all 45,303 engine source files"* in a comment. **That
comment's count is wrong and should be dropped or replaced with the scope, keeping the 1.**

---

## 4. ⛔ `AGENTS.md` §4's `GN_Grandpa_v43` claim is FALSE. Correction required.

### WAS

`AGENTS.md` §4: `BP_Threat` references `GN_Grandpa`, **NOT** `GN_Grandpa_v43`;
`GN_Grandpa_v43` (6 410 524 B) is **UNUSED**; v43 fixes the jaw rod and the flat mask,
therefore **"the shipped mesh is the old one and both defects are still on screen."**

### NOW — two independent log families, both re-derived this session

**(a) The skeletal mesh in use is named v43.** 5 hits, exact text:

```
_staging\pie_w9reverb_045626.log:3301
  [2026.10.05-23.57.18:224][ 43]LogSkeletalMesh: USkeletalMeshComponent: Recreating Clothing Actors for 'CharacterMesh0' with 'GN_Grandpa_v43'
_staging\pyscript_w11cam.log:3279    … with 'GN_Grandpa_v43'
_staging\pyscript_w11cam2.log:3274   … with 'GN_Grandpa_v43'
_staging\pyscript_w11cam3.log:3274   … with 'GN_Grandpa_v43'
_staging\w7_camcut_L_HomeDawn_081227.log:3334 … with 'GN_Grandpa_v43'
```

**(b) There is an explicit, logged runtime swap.** `8c9dd12` cites the string; I found 7 logs
carrying the **`GN_Grandpa ->`** form, i.e. an authored `GN_Grandpa` replaced at runtime, on
**all three playable levels**:

```
_staging\w5_camcut_L_ParkNight_054040.log:3304
  [2026.10.05-00.41.16:450][ 31]LogGNLog: Display: [GNLog] threat mesh swapped GN_Grandpa -> GN_Grandpa_v43; physics bodies now 2
_staging\w5_camcut_L_FactoryNight_055015.log:3300   … same
_staging\w5_camcut_L_HomeDawn_055904.log:3305      … same
_staging\w5_camcut_L_HomeDawn_064153.log:3333      … same
_staging\w5_camcut_L_HomeDawn_070352.log:3301      … same
_staging\w7_camcut_L_HomeDawn_225228.log:3307      … same
_staging\w7_camcut_L_HomeDawn_081227.log:3338      … same
```

A further **hundreds** of hits across every automation run since 10-04 read
`threat mesh swapped <none> -> GN_Grandpa_v43` — there the fixture starts with no mesh, so
that form is the test harness, not the game. **Both facts are consistent: `BP_Threat`'s
authored default IS `GN_Grandpa`, and C++ swaps it to `GN_Grandpa_v43` at spawn.**

### ⛔ The conclusion that changes

⛔ **"v43 is UNUSED" is refuted. The jaw-rod and flat-mask fixes ARE on screen.** The sentence
that must go is *"the shipped mesh is the old one and both defects are still on screen"*, and
with it the parenthetical `GN_Grandpa_v43` `(6 410 524 B, 26.09)` — the asset is now:

```
Content\GN_Character\GN_Grandpa_v43.uasset   7 475 717 B   mtime 2026-10-06 05:57:45
Content\GN_Character\GN_Grandpa.uasset       77 400 936 B   mtime 2026-10-06 04:54:10
```

(`8c9dd12` moved v43 `6 403 631 -> 7 475 717 B`.) ⚠ Note `GN_Grandpa` is **77 MB** — an order
of magnitude larger. **An audit that says "v43 is unreferenced" may be reading the wrong one of
two same-prefix assets, and that is what happened here.**

---

## 5. `GN_Cloth` is missing the `Clothing` usage flag — CONFIRMED, with two receipts

```
_staging\w7_camcut_L_HomeDawn_081227.log:3335
  [2026.10.06-03.13.02:155][556]LogMaterial: Warning: Material /Game/GN_Character/GN_Cloth.GN_Cloth missing usage flag Clothing! Default Material will be used in game.
_staging\w7_camcut_L_HomeDawn_081227.log:3337
  LogSkeletalMesh: Warning: Material with missing usage flag was applied to skeletal mesh /Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43
_staging\pie_w9reverb_045626.log:3302
  [2026.10.05-23.57.18:234][ 43]LogMaterial: Warning: Material /Game/GN_Character/GN_Cloth.GN_Cloth missing usage flag Clothing! Default Material will be used in game.
_staging\pie_w9reverb_045626.log:3304
  LogSkeletalMesh: Warning: Material with missing usage flag was applied to skeletal mesh /Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43
```

⛔ **OPEN.** The second warning is the one that matters and it names the mesh: the substitution
is happening on **`GN_Grandpa_v43`**, the shipped one. So even though the cloth binding landed
(§8), the cloak is rendering with the engine default material on the character you can see.
**Fixing the binding without fixing the flag means a correctly-bound cloak wearing the wrong
material** — the two defects are independent and both are live.

⚠ Status this session: **not fixed.** `Content\GN_Character\GN_Cloth.uasset` is **13 797 B**,
mtime **2026-09-26 19:26:31**, i.e. untouched by all of waves 4–11.

---

## 6. Cloth non-finite data — OPEN, and my lane found a *better* refutation than the one on the brief

### The ensure, exactly where claimed

`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothSimulationProxy.cpp`
(**1109 lines** — note the path: **the ChaosClothAsset *plugin*, not `ChaosSolverEngine`**,
where `author_cutscenes.py`-adjacent notes and one sibling receipt looked for it)

```cpp
:986   if (bSimulationDataCheckFinite)
:987   {
:988       UE_CLOGF(!bSimDataIsFinite, LogChaosClothAsset, Warning, "Failed to write back clothing simulation data for component %ls as simulation contains non-finite values.", *OwnerComponent.GetName());
:989       ensure(bSimDataIsFinite);
:990       if (!bSimDataIsFinite && bSimulationDataResetOnNonFinite)
:991       {
:992           bNeedResetClothFromNanCheck = true;
:993       }
:994   }
:995   if (bSimDataIsFinite)
```

### Live frequency — 1–2 frames in a whole night, and the component is named

```
_staging\w7_camcut_L_HomeDawn_081227.log:4809
  [2026.10.06-03.13.49:226][634]LogChaosClothAsset: Warning: Failed to write back clothing simulation data for component CharacterMesh0 as simulation contains non-finite values.
_staging\w7_camcut_L_HomeDawn_081227.log:4882
  [2026.10.06-03.14.01:752][309] … component CharacterMesh0 …
_staging\pie_w9reverb_045626.log:3788
  [2026.10.05-23.59.30:710][273] … component CharacterMesh0 …
```

**`bone transforms are invalid` = 0 in every log scanned this session.** ✅ the unbound-bone
hypothesis is dead.

### ✅ The three refutations on the brief — all three independently re-derived

**1. The mesh is not degenerate.**

```
_staging\pyscript_cloth_rhi.log:3173
  [GNCloth] edge set: unique=13586 boundary=172 nonmanifold=0 interior=13414 euler_V-E+F=0 … | lengths m measured min=0.008244014 median=0.029425673 max=0.077166924
_staging\pyscript_cloth_rhi.log:3174
  [GNCloth] sim sheet DECODED FROM TEXT … verts=4586 tris=9000 positions2d=4586 normals=4586 … unique_edges=13586 boundary=172 nonmanifold=0 fully_pinned=128 ramp=384 free=4074 …
```

`nonmanifold=0`, `fully_pinned + ramp + free = 4586` (= `verts`), `ramp+pin+tear` all sane,
**min edge 0.008244014 m = 8.24 mm**. Nothing degenerate. ✅

**2. The 2-body physics asset is not the mechanism, because self-collision is off.**

`Source\GrandpaNight\GNClothCollectionAuthor.cpp` (4267 lines):

```cpp
:1501  		FFabric::Pressure,                   // 0.0 -- a cloak is not an inflatable
:1502  		FFabric::Layer,                      // INDEX_NONE
:1503  		FFabric::CollisionThickness);        // 1.0 cm
```

`FFabric::Layer = INDEX_NONE` at **`:1502`** ✅ exactly as briefed. No collision layer ⇒
self-collision off ⇒ the two physics bodies barely enter the solve. ✅

**3. ✅ NEW — the write-back transform is ruled out by source, and this is stronger than the
brief's framing.** The brief says *"the non-finite value is produced inside the XPBD solver."*
That is the right conclusion but it is an **inference**, and the code supports a sharper one:
the only arithmetic between solver output and the check is `:972`, and both its operands are
provably finite.

```cpp
// ClothSimulationProxy.cpp
:191   const FReal LocalSpaceScale = 1. / FMath::Max(ClothSimulationContext->SolverGeometryScale, UE_SMALL_NUMBER);
:325   const FReal LocalSpaceScale = 1. / FMath::Max(ClothSimulationContext->SolverGeometryScale, UE_SMALL_NUMBER);
:929   Data.Positions = Cloth->GetParticlePositions(Solver.Get());
:972   Data.Positions[Index] = FVec3f(ReferenceSpaceTransform.InverseTransformPosition(LocalSpaceScale * FVec3(Data.Positions[Index])));
```

`LocalSpaceScale` is clamped by `UE_SMALL_NUMBER` at **both** sites ✅. And
`ReferenceSpaceTransform` is forced unit-scale at **both** of its assignment sites:

```
Engine\Plugins\ChaosCloth\Source\ChaosCloth\Private\ChaosCloth\ChaosClothingSimulationCloth.cpp  (1454 lines)
:1005  ReferenceSpaceTransform = Mesh->GetReferenceBoneTransform();
:1006  ReferenceSpaceTransform.SetScale3D(FVec3(1.f));
:1296  ReferenceSpaceTransform = *CachedReferenceSpaceTransform;
:1297  ReferenceSpaceTransform.SetScale3D(FVec3(1.f));
```

✅ (Note this file is under the **`ChaosCloth`** plugin, not `ChaosClothAsset` — searching
only the latter returns zero hits, which is how the "zero `ReferenceSpaceTransform.SetScale3D`
sites" reading arises.) A rigid unit-scale transform maps finite input to finite output.
⛔ **Therefore `bSimDataIsFinite == false` implies `Cloth->GetParticlePositions()` at `:929`
already returned NaN/Inf. The write-back is exonerated; the solver is the only remaining
author.**

### ⚠ Two things the OPEN item must carry

- **It is a `Warning` + `ensure`, and the engine then self-heals.** `:990-993` sets
  `bNeedResetClothFromNanCheck`, and both cvars default **true**:
  ```
  :55  bool bSimulationDataCheckFinite = true;
  :56  … p.ChaosClothAsset.SimulationDataCheckFinite … "Check for nans/infs in cloth simulation data"
  :57  bool bSimulationDataResetOnNonFinite = true;
  :58  … p.ChaosClothAsset.SimulationDataResetOnNonFinite … "Reset cloth simulation if a nan/inf is detected."
  ```
  Also confirmed live in `_staging\w11_cloth_diag.txt`:
  `SimulationDataCheckFinite = true`, `SimulationDataResetOnNonFinite = true`.
  **So the visible symptom is a cloak snapping back to rest for one frame — not a crash and not
  a permanent NaN.** Quoting this as "the cloak is broken" overstates it; quoting it as
  harmless understates it.
- **`ensure` dedupes, so the ensure count is not the frequency.** The warning at `:988` is the
  frequency. Any acceptance gate must require **0 warning lines**, not 0 ensures.

### Do not re-attempt the three dead ends

degenerate geometry · unbound bones · the 2-body physics asset. All refuted above, with the
source lines. The **only** surviving cause is solver-internal, and the only project-side
handles are `GNClothCollectionAuthor.cpp:143-145` (`SolverSubSteps = 4`,
`SolverAirDamping = 0.035`). **A 1–2-frame-per-night event cannot be shown fixed by one run —
do not ship an unvalidated constant tweak and call it a fix.**

---

## 7. ⛔ The cutscene FOV "live inconsistency" is NOT live. The brief's premise is refuted.

This is the item where I disagree with the brief, on measured engine source.

### The brief says

`author_cutscenes.py` defines `SHOT_HALF_FOV_H = 17.7`, never assigns `field_of_view`; a bare
`CineCameraActor` reads **FOV 90.0** while the cutscene cameras measure **37.5** across 59
samples; therefore *"every off-axis figure in the FOV calibration was scored against a lens
nobody has proven."* `CS_02_Factory`'s "17.75° → 20.60° defect" is a lens artefact.

### What the engine actually says — and it is not ambiguous

```cpp
// Engine\Source\Runtime\Engine\Classes\Camera\CameraComponent.h   (367 lines)
:36 	/** 
:37 	 * The horizontal field of view (in degrees) in perspective mode (ignored in Orthographic mode)
:38 	 *
:39 	 * If the aspect ratio axis constraint (from ULocalPlayer, ALevelSequenceActor, etc.) is set to maintain vertical FOV, the AspectRatio
:40 	 * property will be used to convert this property's value to a vertical FOV.
:43 	UPROPERTY(Interp, EditAnywhere, BlueprintReadWrite, Category = CameraSettings, meta = (UIMin = "5.0", UIMax = "170", …))
:44 	float FieldOfView;
```

and, decisively, **the engine divides it by two itself**:

```cpp
// Engine\Source\Runtime\CinematicCamera\Private\CineCameraComponent.cpp   (842 lines)
:258  void UCineCameraComponent::SetFieldOfView(float InFieldOfView)
:260  	Super::SetFieldOfView(InFieldOfView);
:272  	CurrentFocalLength = (CropedSensorWidth / 2.f) / FMath::Tan(FMath::DegreesToRadians(InFieldOfView / 2.f));
:281  float UCineCameraComponent::GetHorizontalFieldOfView() const
:283  	return GetHorizontalFieldOfViewInternal(/* bIncludeOverscan =*/ true);
:534  	FieldOfView = GetHorizontalFieldOfViewInternal(/*bIncludeOverscan =*/ false);
:539  	CurrentHorizontalFOV = FieldOfView;			// informational variable only, for editor users
```

```cpp
// Engine\Source\Runtime\CinematicCamera\Public\CineCameraComponent.h   (272 lines)
:106 	/** Returns the horizonal FOV of the camera with current settings. */
:108 	CINEMATICCAMERA_API float GetHorizontalFieldOfView() const;
```

✅ **`field_of_view` is a FULL horizontal angle.** `:272` is the proof: the engine uses
`InFieldOfView / 2.f` as the tangent argument, i.e. the half-angle. `UCineCameraComponent`
does **not** redeclare `FieldOfView`; it overrides `SetFieldOfView` (`:97` in the header) and
`GetCameraView`, and exposes `GetHorizontalFieldOfView()` / `GetVerticalFieldOfView()` as
*separate* accessors — which is only meaningful if the stored value is a single full axis.

### The arithmetic the brief got wrong

| | value | what it is |
|---|---|---|
| component `field_of_view`, measured on the spawned cutscene cameras | **37.5** | **full** horizontal FOV ⇒ half-angle **18.75°** |
| `SHOT_HALF_FOV_H` (`author_cutscenes.py:737`) | **17.7** | half-angle ⇒ full frame **35.4°** |
| **real discrepancy** | **18.75 vs 17.7** | **1.059× — 5.9 %** |
| calibration 90 % interval (`:738`–`:739`) | 14.5 – 22.6 | **18.75 sits inside it** |

⛔ **The "2.12×" is a category error** — it divides a **full** angle by a **half** angle. And
37.5 ≈ 2 × 18.75 is exactly why the wrong comparison *looked* like a factor-of-two and survived
three passes. **`CS_01_Gate`/`CS_02_Factory`/`CS_03_Dawn` are shot at a lens consistent with
their certification to within 6 %.**

⛔ **`w11_fov.txt` line 2 is wrong for the same reason:**

```
BARE CineCameraActor default field_of_view = 90.0000  -> frame 180.0 deg wide
```

A 90.0 default renders a **90°-wide** frame, not 180°. The correct row is
`-> frame 90.0 deg wide`, half-angle 45.0.

### Three conclusions, and they are the opposite of the brief's

1. ✅ **The lens IS proven.** It was never "nobody has proven". The certified 17.7 and the
   component's 18.75 half-angle agree to 6 %, inside the file's own interval. **There is no
   live inconsistency here and `BUILD_REPORT.md` must not gain one.**
2. ✅ **`author_cutscenes.py:754-757` is honest but its stated blocker is FALSE.** It says the
   relationship is `UNVERIFIED` *"The engine source tree is absent from this machine."* It is
   **not absent** — see §0. The relationship is now derived from `CameraComponent.h:37` and
   `CineCameraComponent.cpp:272`. **Reclassify from UNVERIFIED to RESOLVED, and delete the
   false reason.** ⛔ A lane cannot simultaneously assert "the engine source is absent" and
   cite `Engine.h:1405` — that contradiction is exactly what let this sit.
3. ✅ **`CS_02_Factory`'s reported defect is REAL.** The sibling receipt speculates
   *"If the camera renders at 37.5° half-angle while the cone says 17.7°, then a subject at
   20.60° off-axis is comfortably inside the rendered frame… the narrowing exposed nothing."*
   Against the **true** half-angle of **18.75°**, **20.60° > 18.75° — the subject is outside
   the real frame.** ⛔ Do not close `CS_02_Factory` on the lens mismatch; **the lens is
   fine and the framing defect stands.** Its 2.9° margin deficit (`:746`) is understated by
   the same ~6 %.

⚠ **Two numbers still do not agree and are UNVERIFIED by me:** the sample count is **59**
(`author_cutscenes.py:712`, "`cine_fov` reads 37.5 … on all 59 samples") versus **55** in
`_staging\w11_RECEIPT.md`. Both cite the same W7 receipt. I did not spawn a camera and did not
re-count. **And `field_of_view` is genuinely never written by the author** — the `field_of_view`
grep in `_staging/build/author_cutscenes.py` hits only the prose at `:737`/`:754`, and the
spawn path (`:2123` `spawn_actor_from_class`, `:2265`) keys transforms only. ⛔ **That part of
the brief is right, and it is a real finding**: the cameras run on the `CineCameraActor`
class default of **90.0**, *not* 37.5. So the real discrepancy is **45.0 (shipped) vs 17.7
(certified) = 2.54×**, and the off-axis figures **are** scored against a lens nobody authored.
⛔ **The defect is real but the brief misidentified which lens:** not "37.5 vs 17.7", but
**"the author never sets FOV, so the frame is the 90° class default."** That is the actionable
item, and `w11_RECEIPT.md`'s own unblock step 1 (set `field_of_view = 17.7`) is the right fix.

---

## 8. Cloth binding DID land — and this supersedes the "no `UChaosClothAsset`" retraction

### ✅ NOW — bound, on the mesh that is actually used

```
Content\GN_Character\CA_GN_Cloak.uasset    1 241 042 B    mtime 2026-10-04 22:04:32
```

`_staging\w11_cloth_diag.txt`, measured in-editor with `Traceback lines: 0`:

```
[1] CLOTH ASSETS
    CA_GN_Cloak -> … Class 'ChaosClothAsset'
       skeleton      … GN_Grandpa_Skeleton
       physics_asset … GN_Grandpa_PhysicsAsset
[3] CLOTHING SECTIONS PER MESH (runtime binding)
    /Game/GN_Character/GN_Grandpa_v43 : mesh_clothing_assets = 1
        [0] … GN_Grandpa_v43:ChaosClothAssetSKMClothingAsset_0  (Class 'ChaosClothAssetSKMClothingAsset')
    /Game/GN_Character/GN_Grandpa     : mesh_clothing_assets = 0
```

Render group, re-derived: `pyscript_cloth_rhi.log:3174` gives `verts=4586 tris=9000`,
`unique_edges=13586`, 1 pattern — ✅ **4586 sim verts / 9000 faces**, matching the brief.

Mechanism, from `8c9dd12`: the section guid must be written **before** `BindToSkeletalMesh`,
because `UserSectionsData` is authoritative and `Sections` is refreshed from it inside that
call's post-edit-change destructor — a guid written afterwards is destroyed before the call
returns. **`GetSectionClothingAsset(0,2)` is now non-null, reproduced twice, on
`GN_Grandpa_v43`.** Section **2** ✅.

⛔ **The old retraction, preserved as superseded and NOT deleted:** *"no `UChaosClothAsset`
exists anywhere"* is **FALSE** — `CA_GN_Cloak` **is** a `ChaosClothAsset`, bound, section 2,
simulating. (The `GN_Cloth.uasset` **is** a `UMaterial` sub-claim still holds — 13 797 B.)

### ⚠ The W7/W8 receipts describe the WRONG asset, and that is worth recording

Both say `"mesh": "/Game/GN_Character/GN_Grandpa"` and both report **failure**:

```
_staging\w7_cloth_bind.json
  "mesh": "/Game/GN_Character/GN_Grandpa",  "mesh_bytes_before": 77400936
  "bound": false,
  "stopped_reason": "every one of the 3 sections in LOD 0 carries geometry, so there is no section provably free of the body to bind the cloak to"
_staging\w8_cloth_bind.json
  "mesh": "/Game/GN_Character/GN_Grandpa",  "section": 2,  "bound": false,
  "failures": "GetSectionClothingAsset(0,2) is NULL after a successful BindToSkeletalMesh, so the garment will NOT render even though the array holds 1 entries. This is exactly the shape of a binding that saves cleanly and does nothing."
```

⛔ **Both receipts target `GN_Grandpa` — the 77 MB mesh, which the same session's own diagnostic
shows has `mesh_clothing_assets = 0`.** They were honest (they *reported* failure rather than
declaring success), but **the entire W7→W8 "binding fails" narrative is about the wrong
asset.** `8c9dd12` names the cause: *"the audit that called v43 unreferenced was reading the
wrong asset."* ⛔ **Do not cite `w7_cloth_bind.json` / `w8_cloth_bind.json` as evidence about
the binding state.** Cite `w11_cloth_diag.txt`.

---

## 9. Current test baseline — ✅ CONFIRMED, both populations, exactly

Counted from `Test Completed` lines with `ReadAllLines`, **never** `.Matches`, **never**
`Measure-Object -Line`. Newest suite logs on disk are the **w10 pair**.

| Population | log | Found | Success | Fail |
|---|---|---|---|---|
| `-nullrhi` | `_staging\testrun_w10_nullrhi.log` (6 388 lines) | **223** | **222** | **1** |
| RHI up | `_staging\testrun_w10_rhi.log` (7 079 lines) | **229** | **228** | **1** |

```
_staging\testrun_w10_nullrhi.log:2672
  [2026.10.06-03.30.09:531][591]LogAutomationCommandLine: Display: Found 223 automation tests based on 'GrandpaNight+NightWithGrandpa'
_staging\testrun_w10_rhi.log:3186
  [2026.10.06-03.31.52:170][181]LogAutomationCommandLine: Display: Found 229 automation tests based on 'GrandpaNight+NightWithGrandpa'
```

Filter echo, untruncated (the §3 trap-5b guard) — both logs carry
`-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` in full.

**The single failure is the same named, intentional red in both populations:**

```
_staging\testrun_w10_nullrhi.log:4242
_staging\testrun_w10_rhi.log:4771
  LogAutomationController: Error: Test Completed. Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels} Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}
```

### ✅ The +6 delta is the render tests, and under `-nullrhi` they are NEVER LISTED

Set-difference of the two `Path={…}` name sets: **6 only in RHI, 0 only in nullrhi.**

```
NightWithGrandpa.Calibration.Widget.RendersThePatch
NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast
NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState
NightWithGrandpa.Menu.Widget.PausePageRenders
NightWithGrandpa.Menu.Widget.RendersPixels
NightWithGrandpa.Menu.Widget.SettingsRenders
```

I grepped the nullrhi log for `skip|RenderThread|NullRHI|RHI is null` — **every hit is an
unrelated `FPackageName: Skipped package …` asset-mount warning. There is no skipped-test
verdict.** ⛔ **So under `-nullrhi` the render tests are not skipped, they are never enumerated
by the filter, and therefore cannot appear in any count.** Never pair a count from one run with
a delta from another.

✅ **203→223 in both populations is explained by `8c9dd12`, and it is not a test-count change:**
*PhysicsCore was in no dependency list, so `PhysicalMaterial.h` compiled as a `dllimport` with
nothing exporting it* — the footstep work in `a2dfbaa` **shipped uncompiled**. Adding it
Public (EPhysicalSurface is in a public signature) is what makes the 2 emitter tests real.

---

## 10. Also wrong in the stale report — and not on my brief

### A. ⛔ `AGENTS.md` §2.4's 2026-10-05 navmesh re-pointing is **already stale again**

`Config\DefaultEngine.ini` was **898 lines** when that pass read it and is **919 lines** now
(`fb47eef` added a 21-line `[/Script/Engine.Engine]` block at `:764`). Measured:

| What | 10-05 pass said | **Measured 2026-10-06** |
|---|---|---|
| `[/Script/NavigationSystem.RecastNavMesh]` | `:800` | **`:821`** |
| RecastNavMesh wrong-pair `AgentRadius`/`AgentHeight` | `:801-802` | **`:822-823`** |
| `bForceRebuildOnLoad` | `:848` | **`:869`** |
| `[/Script/NavigationSystem.NavigationSystemV1]` | `:850` | **`:871`** |
| `!SupportedAgents=ClearArray` | `:895` | **`:916`** |
| `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` | `:896` | **`:917`** |
| total lines | 898 | **919** |

⛔ **The values are all still correct** (`44 / 192` at `:917`, `AgentMaxSlope=44.0` at `:825`,
`bForceRebuildOnLoad=True` at `:869`). **Only the line numbers moved, by +21 to +22.** And
⛔ **`bForceRebuildOnLoad` `:848` was wrong on the 10-05 pass too** — `:848` is now a *comment*
(`;       { return bForceRebuildOnLoad || bRequiresInitialRebuild; }`); the real setting is
`:869`. **The 10-05 "truth pass" cited a comment as a setting.** That is the exact failure
mode of a re-point done by search rather than by reading.

**Generalise this:** `Config\DefaultEngine.ini` line numbers are **not stable citations** —
they move every time a lane adds a block. Cite the **section header plus the key**, and treat
any bare `:NNN` into that file as a per-session value.

### B. ⛔ A stable anchor was used for a rotating log, again

`testrun_w10_*.log` are *current* and `Saved\Logs` rotates on every editor launch. §9's numbers
are valid **only** for these two files at these mtimes (06-10 08:30 / 08:31). They are not
stable citations and must not be copied as `:LINE` pointers into `NightWithGrandpa.log`.

### C. ⛔ The project module's unity blobs include 20 test `.cpp` files in the **Shipping** build

`Module.4.cpp` … `Module.8.cpp` carry `Gameplay*Tests.cpp`, `GNChaseTests.cpp`,
`GNMenuWidgetRenderTests.cpp`, `GNThreatPerceptionTests.cpp` and 14 more — **20 files in the
Shipping configuration.** `WITH_DEV_AUTOMATION_TESTS` must be compiling them to nothing, or the
Shipping binary carries the suite. ⛔ **UNVERIFIED: I did not check the Shipping binary for
test symbols.** Worth one command before a friends build, and it changes the object-count
discussion in §2.

### D. `fb47eef` is a **config-only** commit; the C++ is not in it

```
fb47eef  Config/DefaultEngine.ini | 21 +++++++++++++++++++++
         1 file changed, 21 insertions(+)
```

The physmat *author* — `Source/GrandpaNight/GNPhysicalMaterialAuthor.cpp`, `.h`,
`Tests/GNPhysicalMaterialTests.cpp` — is **staged but uncommitted** (`git status` → `A`).
⛔ So the physical material **will not ship** until that is committed. Anyone reading
`fb47eef` as "physmat done" is reading a commit that only sets a path to an asset
(`PM_GN_Default.uasset`, added in `2323b5c`, 1 269 B) that nothing yet generates.

### E. ⛔ `author_cutscenes.py` line 715's stated blocker is false — see §7.2

*"The engine source tree is absent from this machine, so the axis convention cannot be derived
here."* **The tree is at `C:\Users\Ignat\UE5.8\UE_5.8\Engine`** and I derived the convention in
§7. This one sentence is what kept a **solved** problem open for a wave.

---

## 11. UNVERIFIED register — do not fill these in by inference

| # | Claim | Why it is not derivable here |
|---|---|---|
| 1 | **per-object LTCG split (35 / 1 126)** | the link rsp carries `/LTCG` once at `:15` and no per-object marker; no per-file compile log with `/GL` echoed exists on disk. **Its denominator is also retired: 1 161 → 1 162 (measured).** |
| 2 | `cine_fov = 37.5` **sample count** | 59 (`author_cutscenes.py:712`) vs 55 (`w11_RECEIPT.md`) on the same receipt. Not re-counted; I spawned no camera. |
| 3 | `Git` cleanliness of `Config/**` | I read `DefaultEngine.ini` only. Not edited by me. |
| 4 | Shipping binary free of test symbols | not checked (item 10C). |
| 5 | whether `bNeedResetClothFromNanCheck` visibly snaps the cloak | code path read; **no frame captured.** |

## 12. Merge checklist for the owner

Corrections to `BUILD_REPORT.md`, in the order they will bite:

1. **§4 — the `GN_Grandpa_v43` claim is FALSE.** Drop *"v43 is UNUSED"* and *"both defects are
   still on screen."* Keep *"BP_Threat's authored default is `GN_Grandpa`"* — that part is true
   — and add the runtime swap. (`w5_camcut_L_ParkNight_054040.log:3304` et al.)
2. **§7 — do NOT add a "live FOV inconsistency".** The lens is resolved (§7). The real defect is
   that the author never writes `field_of_view`, so the frame is the **90°** class default.
   `CS_02_Factory` 20.60° **exceeds** the true 18.75° half-angle — **keep that defect open.**
3. **§1 — mark the 35/1 126 split UNVERIFIED and delete the denominator** rather than updating
   it. **Add the `@responsefile` mechanism**, and delete the project-object count (§2) — it is
   9 unity blobs / 73 TUs and it is not a project-size metric.
4. **§2 — `22` is retired twice.** Editor link reads **57 `.lib` / 32 `UnrealEditor-*.lib`**;
   Shipping reads 123 / 0 engine modules.
5. **§3 — keep "exactly once", delete "45,303 files".** Not reproducible in any scope. The
   offending comment is `Config\DefaultEngine.ini:768`.
6. **§9 — replace 178/184 with 223/222/1 and 229/228/1**, name the red, and keep the
   never-listed warning verbatim.
7. **§8 — record the old retraction as SUPERSEDED, not deleted**, and **stop citing
   `w7_cloth_bind.json` / `w8_cloth_bind.json`** (wrong asset).
8. **§10A — every bare `:NNN` into `Config\DefaultEngine.ini` is stale by +21.** The values are
   right; the pointers are not, and one of them named a comment as a setting.

## 13. Session hygiene

Read-only throughout. Wrote exactly one file, this one. Did not run UBT, did not launch the
editor, did not touch `Config/**`, `BP_Threat.uasset`, any `.uasset`, or any file listed as
foreign (`BUILD_REPORT.md`, `GDD.md`, `AUDIO_SOURCES.md`, `README.md`, `AGENTS.md`, `docs/**`).
Every command was a read, a byte-scan, or a count. All 26 project `.obj.rsp`, the 118
`Intermediate` response files, and 61 576 engine source files were scanned with
`ReadAllLines`/`ReadAllText` and per-line matching.