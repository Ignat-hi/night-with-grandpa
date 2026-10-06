# Web-Verification Round 7 — 2026-10-05

**Lane:** MANDATORY WEB-VERIFICATION · **Project:** Night with Grandpa, UE **5.8.3** (`E:\GNight`)
**Output file:** this one only. No other file was written.

---

## 0. Method, and which instrument produced each claim

**Round 5's error was declaring the engine source absent. It is present and was used as the
primary instrument for 7 of 9 claims.**

| Instrument | Used for |
|---|---|
| **LOCAL ENGINE SOURCE** at `C:\Users\Ignat\UE5.8\UE_5.8` (45,303 files under `Engine\Source`; 59,349 incl. `Engine\Plugins`) | Claims **2, 3, 4, 6, 7, 8, 9** — decisive |
| **WEB** (Epic docs / Epic tech blog) | Claims **1, 5** — for *intent*, plus the UDK provenance of the `FootPlay` name |

### 0.1 The search instrument, and its positive control

`rg` is **not installed** on this machine (per `AGENTS.md` §2.4). I used a Python
walker (`SCANNED_FILES` reported per run). Per `AGENTS.md` — *"never report a zero without
proving the instrument"* — every zero below is accompanied by a positive control **from the
same instrument, same tree, same file set**:

| Search | Result | Positive control (same instrument) |
|---|---|---|
| `FootPlay` | **0** | `AnimNotify_PlaySound` → **13**, `UAISense_Hearing` → **22** |
| `SurfaceNoiseInterface\|FootstepInterface` | **0** | as above (13 / 22) |
| `DefaultPhysicalMaterial` | **1** | `DefaultPhysMaterial` → **39** |
| `PhysicalMaterials` in `BodySetup.h` | **0** | `PhysMaterial` (singular) → **3** |
| `FootPlant` | **0** | `AnimNotify_PlaySound` → **13** |

⚠️ **One instrument limitation found and disclosed, not hidden:** my walker takes a *directory*
root. Handed a single **file** it reports `SCANNED_FILES=0` and finds nothing. That is a
limitation, **not** a zero. When that happened (`PhysicalMaterials` in `BodySetup.h`) I
re-ran it against the single file with `Select-String` + an explicit positive control, and the
corrected result is what is reported above. **A `SCANNED_FILES=0` line is never evidence.**

---

## 1. Numbered verdicts

| # | Claim | Verdict |
|---|---|---|
| 1 | `UAnimNotify_FootPlay` does not exist in UE 5.8; what is the supported way to vary footsteps by surface with loose WAVs and no notifies? | **CONFIRMED (absent)** — and the supported way is named |
| 2 | Any stock `USurfaceNoiseInterface` / `UFootstepInterface`? | **CONFIRMED: none exist.** 0 / 45,303, instrument proven |
| 3 | `UPhysicalMaterial` has one property `SurfaceType`; `DetermineSurfaceType` returns it verbatim | **PARTIALLY CONFIRMED** — the *behaviour* is confirmed verbatim; *"one property"* is **REFUTED**; the *path* is **WRONG** |
| 4 | `EPhysicalSurface` count; are `SurfaceType4..62` valid? | **CONFIRMED with a correction** — 64 enumerators, 63 usable; `4..62` valid. Plus a rename hazard |
| 5 | Idiomatic mechanism for standing water / puddles | **PhysicalMaterial + SurfaceType + line trace.** Not TraceTag, not a gameplay tag. Two documented traps + the engine's own water hooks |
| 6 | `BodyInstance.cpp` 5-path priority chain; which wins for a static mesh with no per-section override? | **CONFIRMED** — and the static-mesh answer **differs from the comment** |
| 7 | Exact ini key/section for `DefaultPhysicalMaterial`; what if unset? | **CONFIRMED — and the key name in the brief is WRONG** |
| 8 | `EAudioSpeakers` enumerators; trailing comment `4.0 5.1 6.1 7.1`; no height enumerators | **CONFIRMED, both halves, verbatim** |
| 9 | `SoundWave.cpp:4055` "Spatialization on sounds with channels greater than 2 is not supported." | **CONFIRMED verbatim** — plus the qualifier that it is **Verbose, once-only, and enforces nothing** |

---

## 2. Claim 1 — `UAnimNotify_FootPlay` does not exist in 5.8

### Verdict: **CONFIRMED ABSENT** (local, decisive)

**LOCAL.** `Runtime\Engine\Classes\Animation\AnimNotifies\` contains exactly **11** files:

```
AnimNotify.h                                    AnimNotifyState.h
AnimNotify_PauseClothingSimulation.h            AnimNotifyState_DisableRootMotion.h
AnimNotify_PlayParticleEffect.h                 AnimNotifyState_TimedParticleEffect.h
AnimNotify_PlaySound.h                          AnimNotifyState_Trail.h
AnimNotify_ResetClothingSimulation.h
AnimNotify_ResetDynamics.h
AnimNotify_ResumeClothingSimulation.h
```

`FootPlay` → **0 hits in 45,303 files** (positive control: `AnimNotify_PlaySound` → 13).
`FootPlant` → **0 hits in C++**. So **no** footstep notify class exists under any spelling.

**WEB.** Epic's UE 5.8 *Animation Notifies* page documents exactly two sound-ish notifies and
names neither; the footstep recipe is `Sound Notify`:
> "Sound Notifies are used to play sound effects from imported Sound Waves, Sound Cues, and
> MetaSounds. These Notifies are useful for synchronizing foley-type sounds to animations,
> such as footsteps…"
> — https://dev.epicgames.com/documentation/unreal-engine/animation-notifies-in-unreal-engine

**Where `FootPlay`/`Footstep` actually comes from — UDK, not UE5.** Epic's own UDK page:
> "So now when a pawn steps (**either through `AnimNotify_Footstep`** or some other method) you
> can call `PlayFootStepSound()`…"
> — https://docs.unrealengine.com/udk/Three/PhysicalMaterialProperty.html

That is the **Unreal Development Kit** (UE3-era) documenting a *user-authored* class. This is
almost certainly the origin of the phantom `UAnimNotify_FootPlay`. ⛔ **Do not cite a UDK page
as 5.8 evidence.**

**And `FootPlant` is not a class either.** Epic's official footstep tutorial says the template
locomotion animations "come with default Animation Notifies that match when the character's feet
touch the ground (**FootPlant**)" — that is a notify **label inside a template `.uasset`**, not a
C++ type, which is exactly why a grep of the source finds nothing.

### ✅ The supported way (this is the answer the blocked lane needs)

**A `UPhysicalMaterial` per surface, a distinct `SurfaceType`, a downward line trace, and a
surface→sound lookup. Epic states it requires no code support at all:**

> "In general, changing which footstep or other foley sounds play based on what physical
> material the character is walking on or interacting with **does not require code support in
> Unreal Engine**."
> — Epic, *Redesigning Audio in Unreal Engine's Shooter Game* (tech blog)

> "You'll create **Physical Materials** to represent the surface types… You will also create a
> custom **Data Asset** that holds the surface and sound information. Using a Data Asset makes it
> easier to add more surface types and sounds in the future, without modifying the Blueprint
> code."
> — https://dev.epicgames.com/documentation/en-us/unreal-engine/artist-11-add-footstep-sounds-to-a-character

That tutorial's shape, which is the shape to copy: `PhysicalMaterial` per surface → **Data Asset**
holding a `TMap<PhysicalMaterial, SoundCue>` → a **Blueprint Function Library** wrapper. A Data
Asset, not a `switch`, so adding a surface is data work.

The Blueprint-exposed resolver is `UGameplayStatics::GetSurfaceType`:
- `Runtime\Engine\Classes\Kismet\GameplayStatics.h:1108` — declaration
- `Runtime\Engine\Private\GameplayStatics.cpp:1443-1447` — body:

```cpp
EPhysicalSurface UGameplayStatics::GetSurfaceType(const struct FHitResult& Hit)
{
	UPhysicalMaterial* const HitPhysMat = Hit.PhysMaterial.Get();
	return UPhysicalMaterial::DetermineSurfaceType( HitPhysMat );
}
```

> ⛔ Note for the implementer: it is on **`UGameplayStatics`**, *not* `UKismetSystemLibrary`, in 5.8.
> A code-completion habit from 4.x will not find it.

---

## 3. Claim 2 — is there a stock footstep interface?

### Verdict: **CONFIRMED — there is none.**

`SurfaceNoiseInterface` and `FootstepInterface` → **0 hits across 45,303 engine source files**,
with positive controls at 13 and 22 from the same instrument.

`USurfaceNoiseInterface` was a **Lyra sample** class, not an engine class. **Lyra is not in this
install** — `C:\Users\Ignat\UE5.8\UE_5.8\Templates\` holds only the stock templates
(`TP_FirstPerson`, `TP_ThirdPerson`, `TP_Blank`, …) and a recursive search for `Lyra*` returns
nothing. So the interface is unavailable twice over: never an engine type, and its only known
home is absent here.

⛔ **There is no engine interface to implement for footsteps. The pattern is a plain function**
(the `Blueprint Function Library` in Epic's own tutorial). Budget accordingly.

---

## 4. Claim 3 — `UPhysicalMaterial`

### Verdict: **PARTIALLY CONFIRMED** — behaviour confirmed verbatim; "one property" **REFUTED**; file path **WRONG**

**CONFIRMED — `DetermineSurfaceType` returns verbatim, with no lookup.**
`Runtime\PhysicsCore\Private\PhysicalMaterial.cpp:186-193`:

```cpp
EPhysicalSurface UPhysicalMaterial::DetermineSurfaceType(UPhysicalMaterial const* PhysicalMaterial)
{
	if (PhysicalMaterial == NULL)
	{
		PhysicalMaterial = GEngineDefaultPhysMaterial;
	}
	return PhysicalMaterial->SurfaceType;
}
```

**CONFIRMED — the property and its docstring**, `Runtime\PhysicsCore\Public\PhysicalMaterials\PhysicalMaterial.h:177-181`:

```cpp
	/**
	 * To edit surface type for your project, use ProjectSettings/Physics/PhysicalSurface section
	*/
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = PhysicalProperties)
	TEnumAsByte<EPhysicalSurface> SurfaceType;
```

⛔ **REFUTED — "`UPhysicalMaterial` has one property."** It has at minimum: `SurfaceType` (:181),
`Strength` (:184), `DamageModifier` (:187), `DebugColor` (:191), plus deprecated and experimental
members. Epic's API page additionally lists `Density`, `Friction`, `Restitution`, `StaticFriction`.
> https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PhysicsCore/UPhysicalMaterial

**The honest reading:** `SurfaceType` is the only property in the **surface-identity** category —
which is what the brief meant — but the class is not a one-property struct.

⛔ **PATH CORRECTION.** `Runtime\Engine\Classes\PhysicsEngine\PhysicalMaterial.h` **does not
exist** (`Test-Path` → `False`). The real path is
**`Runtime\PhysicsCore\Public\PhysicalMaterials\PhysicalMaterial.h`** (250 lines). Epic's own API
doc states the same path and include:
> "Header File: `/Engine/Source/Runtime/PhysicsCore/Public/PhysicalMaterials/PhysicalMaterial.h`"

`PhysicalMaterial.cpp` sits in `Runtime\PhysicsCore\Private\` (194 lines). The move to
**PhysicsCore** happened when UE5 split physics out of Engine; a brief citing
`Engine\Classes\PhysicsEngine\PhysicalMaterial.h` is citing a 4.x path.

### ⇒ **Is a "mis-named" surface authorable? YES — and it fails silently.**

`DetermineSurfaceType` does no name lookup and no validation. Surface identity is a **raw enum
integer**. Nothing anywhere checks that a surface is sensibly named. Worse, see claim 4's rename
hazard: renaming a surface **silently re-points every asset using that slot**.

---

## 5. Claim 4 — `EPhysicalSurface`: how many slots, and are `4..62` valid?

### Verdict: **CONFIRMED, with a counting correction** — and the project is wasting 59 slots

`Runtime\PhysicsCore\Public\Chaos\ChaosEngineInterface.h:19-86`:

```cpp
UENUM(BlueprintType)
enum EPhysicalSurface : int
{
	SurfaceType_Default UMETA(DisplayName="Default"),
	SurfaceType1 UMETA(Hidden),
	...
	SurfaceType62 UMETA(Hidden),
	SurfaceType_Max UMETA(Hidden)
};
```

**Count, exactly:**
- `SurfaceType_Default` = **0**
- `SurfaceType1 … SurfaceType62` = **1 … 62** (sequential — `SurfaceType1` is already index 1,
  not index 2; the `_Default` enumerator takes index 0)
- `SurfaceType_Max` = **63**, a sentinel
- ⇒ **64 enumerators total; 63 assignable surface slots (0–62).**

**Are `SurfaceType4..62` valid values? — CONFIRMED, YES.** Epic's own settings UI iterates them:

`Editor\DetailCustomizations\Private\PhysicsSettingsDetails.cpp:161`
```cpp
for(int32 Index = (int32)SurfaceType1; Index < SurfaceType_Max; ++Index)
```

⛔ **`UMETA(Hidden)` is why they look unavailable.** All 62 numbered enumerators are marked
`Hidden`, so they never appear in a dropdown. They are *authored*, not *unauthorable* — via
`UPhysicsSettings::PhysicalSurfaces`, `Runtime\Engine\Classes\PhysicsEngine\PhysicsSettings.h:359-361`:

```cpp
	// PhysicalMaterial Surface Types
	UPROPERTY(config, EditAnywhere, Category=PhysicalSurfaces)
	TArray<FPhysicalSurfaceName> PhysicalSurfaces;
```

`FPhysicalSurfaceName` (`PhysicsSettings.h:26-44`) is just `{ TEnumAsByte<EPhysicalSurface> Type;
FName Name; }` — **a numeric slot plus a display alias.**

> ### 🚨 Epic's own rename hazard — quoted from the engine
> `PhysicsSettingsDetails.cpp:142-145`:
> ```
> // I'm listing all of these because it is easier for users to understand how does this work.
> // I can't just link behind of scene because internally it will only save the enum
> // for example if you name SurfaceType5 to be Water and later changed to Sand, everything that used
> // SurfaceType5 will changed to Sand
> ```
>
> **This is the hazard for this project specifically.** The name is a pure alias over an integer.
> Renaming slot 5 from "Water" to "Sand" **silently re-points every asset already assigned to it.**
> There is no warning, no log line, no confirm dialog. If the project later renames a surface,
> every mesh already using that slot changes meaning with zero diagnostics.

### ⇒ **The "only 3 surfaces, discard the rest" pattern is a self-imposed limit.**

There is **no engine constraint** behind using 3. 63 slots are authorable and 60 are unused.
For a rain-soaked park with puddles, water, wood decking, metal, gravel and grass, the headroom
is not the problem — authoring discipline is.

---

## 6. Claim 5 — puddles / standing water ⭐ the blocked lane

### Verdict: **The idiomatic mechanism is a PhysicalMaterial + SurfaceType + a line trace.**
**Not a `TraceTag`. Not a gameplay tag. Not a Blueprint trace *as a category*.**

The brief asked me to *name the mechanism Epic documents*. It is:

> **`UPhysicalMaterial` with a distinct `SurfaceType`, resolved per-hit by
> `UGameplayStatics::GetSurfaceType()` (`GameplayStatics.cpp:1443-1447`), mapped to audio.**

Evidence, in descending authority:

1. **Epic's UE 5.8 tutorial** (the official footstep walkthrough) — Physical Materials → Data
   Asset map → Blueprint Function Library.
2. **Epic's Shooter Game tech blog** — "does not require code support in Unreal Engine".
3. **Epic's own community puddle tutorial thread**, where the tutorial author is asked *exactly*
   this question — "Is there a chance to add footsteps in the puddle?" — and answers:
   > "For the footsteps, you can use a **physical material based approach** to spawn different
   > footstep decals, particles or sounds."
   > — https://forums.unrealengine.com/t/community-tutorial-unreal-engine-5-water-puddle/620638

### 🚨 Trap A — a **decal** puddle cannot be detected by a footstep trace

A `Decal` component has **no collision**. A downward line trace from the foot passes straight
through the puddle decal and hits the ground material underneath, so the puddle is **invisible to
the mechanism**. This is the single most likely reason a puddle implementation "doesn't work" —
and it is a *geometry* fault, not an audio fault. The engine gives two supported fixes:

**Fix A1 — `UPhysicalMaterialMask`, the surface-overlay mechanism.**
`Runtime\Engine\Classes\PhysicalMaterials\PhysicalMaterialMask.h:17-21`:
> "**Physical material masks are used to map multiple physical materials to a single rendering
> material**"

with `MaskTexture` (:35, RGB), `UVChannelIndex` (:41), runtime resolution via
`GenerateMaskData` (:81) / `GetPhysMatIndex` (:84), and it is consumed during complex-collision
resolution at `BodyInstance.cpp:3344-3360`. It is exposed on `UMaterial::PhysMaterialMask`
(`Materials\Material.h:467`) and `UMaterialInstanceConstant::PhysMaterialMask`
(`MaterialInstanceConstant.h:47`).

This is the engine's real answer to "a thin thing lying on top of another surface", and it also
answers the long-standing forum complaint *"footsteps don't change on carpet — it's too thin"*.
**A puddle is a surface overlay. `UPhysicalMaterialMask` is the mechanism built for surface
overlays.**

**Fix A2 — a thin collision-enabled mesh instead of a decal**, carrying `PM_Water`. Straightforward
but it is real geometry, and it interacts with the scale rules in `AGENTS.md` §2.2.

### The engine's own "the player is IN water" hooks (local, verified)

UE 5.8 ships a **Water System** plugin and a **Buoyancy** plugin under `Engine\Plugins\Experimental\`.
Both are **present in this install.**

**(a) `IBuoyancyEventInterface` — the wading signal.**
`Engine\Plugins\Experimental\Buoyancy\Source\Runtime\Public\BuoyancyEventInterface.h:18-97`,
declared `UINTERFACE(MinimalAPI, Blueprintable)` at `:12-16`:

```cpp
	/** Called when part of a submerged simulated actor first comes in contact with a water surface. */
	virtual void OnSurfaceTouchBegin_Native(
		UPrimitiveComponent* WaterComponent, UPrimitiveComponent* SubmergedComponent,
		float SubmergedVolume, const FVector& SubmergedCenterOfMass, const FVector& SubmergedVelocity) = 0;
	/** Called continually while objects maintain contact with a water surface. */
	virtual void OnSurfaceTouching_Native(...) = 0;
	/** Called when a submerged body loses contact with all water surfaces. */
	virtual void OnSurfaceTouchEnd_Native(...) = 0;
```

Each has a `UFUNCTION(BlueprintImplementableEvent, Category = WaterBody)` mirror at `:63-96`,
and **every one takes `class AWaterBody* WaterBodyActor`** (`:65`, `:78`, `:91`).

**(b) `UEnvQueryTest_InsideWaterBody`** — an EQS test, `EnvQueryTest_InsideWaterBody.h:8-27`,
with `bIncludeWaves` / `bSimpleWaves` / `bIgnoreExclusionVolumes`.

**(c) `UWaterBodyCustomComponent`** — a puddle-shaped water body,
`Engine\Plugins\Experimental\Water\Source\Runtime\Public\WaterBodyCustomComponent.h:14-49`:
`GetWaterBodyType() → EWaterBodyType::Transition` (:21), `GetCollisionComponents()` (:22), backed by
a `UStaticMeshComponent MeshComp` (:48-49). Epic's docs:
> "A Custom type. This also has a spline for querying data, but you define the shape with a
> **Static Mesh**." — and it is the documented way to do "a water surface for a pool".
> — https://dev.epicgames.com/documentation/unreal-engine/water-body-actors-in-unreal-engine

### ✅ Recommendation for this project, and the trap in taking the fancy route

| Requirement | Mechanism | Cost |
|---|---|---|
| Footstep sound changes in a puddle | **`UPhysicalMaterial` `PM_Water` + `SurfaceType`, downward trace → `GetSurfaceType`** | trivial |
| Footstep sound changes while **wading** | the same trace, or `IBuoyancyEventInterface::OnSurfaceTouchBegin/End` | trivial / small |
| Real water rendering, ripples, splashes | `AWaterBodyCustom` + a **`AWaterZone`** in the level | heavy |

⚠️ **Do not reach for the Water System to get a footstep sound.** Epic's Water System docs say it
supports "ripples caused by footsteps", but it is the mechanism for *rendering and simulating
water*, and it **requires a `WaterZone` placed in the level to generate any surface at all**
("You must place the Water Zone in a scene to generate the surface of a Water Body type"). It also
lives under `Engine\Plugins\Experimental\`. For shallow decorative rain puddles whose only
requirement is a changed footstep sound, that is the wrong tool by an order of magnitude.

**Use PhysicalMaterial + SurfaceType for the audio. Treat `AWaterBodyCustom` as a separate art
decision, not a footstep dependency.**

---

## 7. Claim 6 — the `BodyInstance` 5-path priority chain

### Verdict: **CONFIRMED — the order is documented *in the source itself*. And the static-mesh answer differs from that comment.**

`Runtime\Engine\Private\PhysicsEngine\BodyInstance.cpp:3197-3198`, verbatim:
```
	// Find the PhysicalMaterial we need to apply to the physics bodies.
	// (LOW priority) Engine Mat, Material PhysMat, BodySetup Mat, Component/BodyInstanceOwner Override, Body Override (HIGH priority)
```
Repeated identically for the complex path at `:3301-3302`.

**`FBodyInstance::GetSimplePhysicalMaterial()` — highest to lowest:**

| # | Path | `file:line` |
|---|---|---|
| 1 (HIGH) | `BodyInstance->PhysMaterialOverride` | `BodyInstance.cpp:3203-3207` |
| 2 | Component / `IPhysicsBodyInstanceOwner::GetPhysicsMaterialOverride()` | `:3210-3217` |
| 3 | `BodySetup->PhysMaterial` | `:3220-3226` |
| 4 | `UMaterialInterface::GetPhysicalMaterial()` | `:3229-3240` |
| 5 (LOW) | `GEngine->DefaultPhysMaterial` | `:3241-3246` |

Plus an early-out **async-creation cache** ahead of all five at `:3185-3188`
(`GetAsyncPhysicsCreationInputs()->ResolvedSimpleMaterial`) — a cache short-circuit, not a
resolution path, but it will shadow all five while cooking.

### 🚨 Which path wins for a **static mesh** with no per-section override?

**A static mesh uses COMPLEX (per-polygon) collision, so it never runs that table.**
It runs `GetComplexPhysicalMaterials` (`BodyInstance.cpp:3278-3365`), which has only **three**
branches — and **it never consults `BodySetup->PhysMaterial` at all**:

| # | Path | `file:line` |
|---|---|---|
| 1 (HIGH) | `BodyInstance->PhysMaterialOverride` → `SetNum(1)` | `:3304-3310` |
| 2 | Component / owner `GetPhysicsMaterialOverride()` → `SetNum(1)` | `:3313-3321` |
| 3 | **per render-material-slot** `GetMaterial(MatIdx)->GetPhysicalMaterial()` | `:3333-3342` |
| ↳ fallback | `GEngine->DefaultPhysMaterial` | `:3335` |

```cpp
				for (int32 MatIdx = 0; MatIdx < NumMaterials; MatIdx++)
				{
					UPhysicalMaterial* PhysMat = GEngine->DefaultPhysMaterial;
					UMaterialInterface* Material = EffectiveBodyInstanceOwner->GetMaterial(MatIdx);
					if (Material)
					{
						PhysMat = Material->GetPhysicalMaterial();
					}
					OutPhysMaterials[MatIdx] = PhysMat;
```

### ⇒ **Answer: the RENDER MATERIAL's `PhysicalMaterial` property wins (path 4), falling back to the engine default (path 5).**

**Two corrections to the brief's framing:**

1. **Path 3 (`BodySetup`) is unreachable for a static mesh's complex collision.** A brief that
   says "the static mesh falls through to its BodySetup" is wrong.
2. ⛔ **There is no per-section physical-material override to lose.** `UBodySetup` in 5.8 has
   exactly **one** `PhysMaterial`, `BodySetup.h:249-251`, and its own display name says so:
   ```cpp
	/** Physical material to use for simple collision on this body. Encodes information about density, friction etc. */
	UPROPERTY(EditAnywhere, Category=Physics, meta=(DisplayName="Simple Collision Physical Material"))
	TObjectPtr<class UPhysicalMaterial> PhysMaterial;
   ```
   `PhysicalMaterials` (plural, a per-section array) → **0 hits in `BodySetup.h`**, positive
   control `PhysMaterial` → 3. *"No per-section override"* is the **default state** of every
   static mesh, not an exception.

**Therefore: to make a static mesh report a water surface, set `PhysicalMaterial` on its
**render material**, not in a collision panel.**

> ⚠️ A forum report exists claiming the opposite ("Unreal takes into account the physical material
> that is assigned in the mesh settings, but does not take into account the material that is
> assigned to the mesh in the settings",
> https://forums.unrealengine.com/t/footstep-sounds-dont-change-on-carpet/1164873).
> ⛔ **Do not cite that forum as the mechanism** — the source above shows the render material's
> slot is exactly what *is* consulted. Cite `BodyInstance.cpp:3333-3342`.

---

## 8. Claim 7 — the `DefaultPhysicalMaterial` ini key

### Verdict: **CONFIRMED — and ⚠️ the key name in the brief is WRONG**

**The property**, `Runtime\Engine\Classes\Engine\Engine.h:1399-1405`:
```cpp
	/** PhysicalMaterial to use if none is defined for a particular object. */
	UPROPERTY()
	TObjectPtr<class UPhysicalMaterial> DefaultPhysMaterial;

	/** Path of the PhysicalMaterial to use if none is defined for a particular object. */
	UPROPERTY(globalconfig)
	FSoftObjectPath DefaultPhysMaterialName;
```

- **Section:** `[/Script/Engine.Engine]` (`globalconfig` on `UEngine`)
- **Key:** `DefaultPhysMaterialName`
- **Type:** a **soft object path** (`FSoftObjectPath`), e.g.
  `/Game/GrandpaNight/PhysicalMaterials/PM_Default.PM_Default`

### 🚨 Naming trap — the string in the brief is not the config key

`DefaultPhysicalMaterial` → **exactly 1 hit in all 45,303 engine source files** (positive control
`DefaultPhysMaterial` → **39**). That single hit is a hardcoded **asset-name comparison**, not a
config key — `Runtime\Experimental\GeometryCollectionEngine\Private\GeometryCollection\GeometryCollectionComponent.cpp:1709`:
```cpp
 if(!PhysMatToUse || PhysMatToUse->GetFName() == "DefaultPhysicalMaterial" || PhysMatToUse == GEngine->DefaultPhysMaterial)
```
⛔ **Writing `DefaultPhysicalMaterial=` into an ini does nothing and produces no error.** The real
key is `DefaultPhysMaterialName`.

### What happens if it is unset — `UnrealEngine.cpp:3675-3683`

```cpp
	if ( DefaultPhysMaterial == NULL )
	{
		DefaultPhysMaterial = LoadObject<UPhysicalMaterial>(NULL, *DefaultPhysMaterialName.ToString(), NULL, LOAD_None, NULL);
		if(!DefaultPhysMaterial)
		{
			UE_LOGF(LogEngine, Error, "The default physical material (%ls) was not found. Please make sure you have your default physical material set up correctly.", *DefaultPhysMaterialName.ToString());
			DefaultPhysMaterial = NewObject<UPhysicalMaterial>();
		}
	}
	UPhysicalMaterial::SetEngineDefaultPhysMaterial(DefaultPhysMaterial);
```

**So it fails loudly at boot with an `Error`, then silently substitutes.** Consequences:
1. A `LogEngine` **Error** on every boot.
2. Fallback is a bare `NewObject<UPhysicalMaterial>()` — transient, unnamed, `SurfaceType` = `SurfaceType_Default` (0).
3. **Every unassigned surface reports surface 0.** A `switch` on `SurfaceType` therefore hits its
   default branch everywhere the assignment is missing, and it looks like an authoring bug with no
   pointer to the cause.
4. `MaterialInstance.cpp:2165-2166` and `:2177-2178` `check(GEngine->DefaultPhysMaterial != NULL)`
   in `GetPhysicalMaterial()` — so this is on the hot path for every material resolution.

> **Asymmetry worth knowing:** the *destructible* default right beside it (`:3687-3701`) **does**
> have a hardcoded engine fallback — `"/Engine/EngineMaterials/DefaultDestructiblePhysicalMaterial"`
> at `:3692`. `DefaultPhysMaterialName` has **no** default. So an unset default physical material
> is uniquely boot-loud with no safety net.

---

## 9. Claim 8 — `EAudioSpeakers`

### Verdict: **CONFIRMED, both halves, verbatim.** `AGENTS.md` §4's audio claim is **correct**.

`Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h` — **16 lines total**, read in full:

```cpp
 5: enum EAudioSpeakers  : int
 6: {							//	4.0	5.1	6.1	7.1
 7: 	SPEAKER_FrontLeft,		//	*	*	*	*
 8: 	SPEAKER_FrontRight,	//	*	*	*	*
 9: 	SPEAKER_FrontCenter,	//		*	*	*
10: 	SPEAKER_LowFrequency,	//		*	*	*
11: 	SPEAKER_LeftSurround,	//	*	*	*	*
12: 	SPEAKER_RightSurround,	//	*	*	*	*
13: 	SPEAKER_LeftBack,		//			*	*		If there is no BackRight channel, this is the BackCenter channel
14: 	SPEAKER_RightBack,	//				*
15: 	SPEAKER_Count
16: };
```

- ✅ **Trailing comment CONFIRMED verbatim** — line 6 reads `//	4.0	5.1	6.1	7.1`.
- ✅ **"No height enumerators" CONFIRMED.** There is no `SPEAKER_FrontLeftOfS`, no
  `SPEAKER_HeightLeft`, no top-of-head slot of any kind. The grid at `:7-14` shows `FrontCenter`
  and `LowFrequency` blank for 4.0, and `LeftBack` blank for 5.1/6.1 — 7.1 is the widest column.
- **Enumerators (8 channels + count):** `SPEAKER_FrontLeft`, `SPEAKER_FrontRight`,
  `SPEAKER_FrontCenter`, `SPEAKER_LowFrequency`, `SPEAKER_LeftSurround`,
  `SPEAKER_RightSurround`, `SPEAKER_LeftBack`, `SPEAKER_RightBack`, `SPEAKER_Count`.

⇒ **`AGENTS.md` §4's statement "UE 5.8 supports 7.1 *output* (`EAudioSpeakers` has 8 members, no
height)" is CORRECT and is now measured against the header rather than inherited.** The separate
finding that the *Windows render endpoint is 2-channel and the platform mixer downmixes*
(`Wasapi render stream hardware supports num channels: 2`) is unaffected by this claim and remains
the operative constraint on delivery.

---

## 10. Claim 9 — `SoundWave.cpp:4055`

### Verdict: **CONFIRMED verbatim** — with three qualifiers that change its severity.

`Runtime\Engine\Private\SoundWave.cpp:4055` (file is 5,792 lines):
```cpp
			FString SoundWarningInfo = FString::Printf(TEXT("Spatialization on sounds with channels greater than 2 is not supported. SoundWave: %s"), *GetName());
```
✅ **Exact quote confirmed.** The guard immediately above it, `:4050`:
```cpp
	if (NumChannels > 2 && !WaveInstance->bIsAmbisonics && WaveInstance->GetUseSpatialization() && !WaveInstance->bReportedSpatializationWarning)
```

**Three qualifiers the bare quote hides:**

1. ⛔ **It logs at `Verbose`, not `Warning`/`Error`** — `SoundWave.cpp:4069`:
   `UE_LOGF(LogAudio, Verbose, "%ls Actor: %ls AudioComponent: %ls", ...)`.
   At default log verbosity this line **is never printed**. A developer reading a default-verbosity
   log will see nothing at all.
2. ⛔ **It fires at most once per sound per process** — a `static TSet<USoundWave*>
   ReportedSounds` at `:4052-4053` gates it. A pooled/looping bed therefore produces **at most one
   line for the whole session**, not one per play.
3. ⛔ **It enforces nothing.** `bAllowSpatialization` has **32 hits** in the engine source and is
   **never channel-count-aware anywhere**: it is a plain per-component / per-`ActiveSound` flag
   (`Components\AudioComponent.h:209`, `Public\ActiveSound.h:456`, default `true` at
   `AudioComponent.cpp:126`). The engine does not disable spatialization for a >2ch wave; the
   limitation is simply that a multichannel bed is not spatialized, and the engine only mutters.

### ⇒ Practical consequence for shipping a multichannel music bed

**A 7.1.4 (12-channel) music bed will play, will not be spatialized, and will emit no visible
diagnostic.** It is a **silent downgrade to a 2D bed, not an error** — the project will not be
told, by the log or by any assert.

Combined with claim 8, the two facts compose into the shipping constraint:

> **The engine's maximum *output* is 7.1 (8 channels, no height), AND a >2-channel source is
> excluded from spatialization.** A 12-channel bed therefore cannot be **both** spatialized **and**
> delivered, on any endpoint — even an 8-channel one, because the source is excluded from the
> spatializer by the `:4050` guard.

This is a **stronger** form of the existing `AGENTS.md` §4 claim that *"multichannel sources are
2D-only"*: it is not that multichannel is *less* good, it is that multichannel **cannot be
spatialized at all**, so the 44 archived 12-channel WAVs lose their only remaining advantage over
stereo. ⛔ **This does not change the "archive-only" verdict — it reinforces it, from a second
and independent direction.**

---

## 11. Retraction ledger for this lane

| Prior claim | Status |
|---|---|
| `UAnimNotify_FootPlay` exists in UE5 | ⛔ **does not exist** — 0/45,303. The name is from **UDK**, a UE3-era sample class |
| `FootPlant` is a notify class | ⛔ **not a C++ class** — 0/45,303. It is a notify *label* in template `.uasset`s |
| `USurfaceNoiseInterface` / `UFootstepInterface` | ⛔ **never existed in the engine.** Lyra-only, and Lyra is not in this install |
| `UPhysicalMaterial` "has one property" | ⛔ **refuted.** It has ≥7 live properties; `SurfaceType` is the only *surface-identity* one |
| `PhysicalMaterial.h` is in `Engine\Classes\PhysicsEngine\` | ⛔ **wrong path.** It is in **`Runtime\PhysicsCore\Public\PhysicalMaterials\`** |
| A static mesh falls back to its `BodySetup` physical material | ⛔ **refuted for complex collision.** `GetComplexPhysicalMaterials` never reads `BodySetup`; it reads **render material slots** |
| A static mesh can carry a per-section physical material | ⛔ **no such array in 5.8.** `UBodySetup` has exactly one `PhysMaterial`, labelled "Simple Collision Physical Material" |
| ini key is `DefaultPhysicalMaterial` | ⛔ **wrong key.** It is **`DefaultPhysMaterialName`** in `[/Script/Engine.Engine]`. The brief's string appears once in the whole engine and is *not* a config key |
| "Using only 3 surfaces" is an engine limit | ⛔ **refuted.** 63 assignable slots (0–62); 60 are unused. **And see the rename hazard** |
| `EAudioSpeakers` has no height slots; comment reads `4.0 5.1 6.1 7.1` | ✅ **both confirmed verbatim** (`AudioSpeakers.h:5-16`) |
| `SoundWave.cpp:4055` says spatialization >2ch is unsupported | ✅ **confirmed verbatim** — but it is `Verbose`, once-per-process, and enforces nothing |

---

## 12. ⭐ Answers the blocked engine lane needs, in one place

1. **Footsteps by surface:** `UPhysicalMaterial` per surface → distinct `SurfaceType` → downward
   line trace → `UGameplayStatics::GetSurfaceType` (`GameplayStatics.cpp:1443-1447`) → sound.
   Epic says this **needs no code support**; their tutorial puts the surface→sound map in a
   **Data Asset**, not a `switch`. Resolver is on **`UGameplayStatics`**, *not*
   `UKismetSystemLibrary`.
2. **The surface-name hazard:** surface names are pure aliases over an integer
   (`PhysicsSettingsDetails.cpp:142-145`). **Renaming a surface silently re-points every asset
   using that slot.** Lock the names before mass assignment, not after.
3. **Do NOT use a decal for a puddle.** A `Decal` has no collision, so the footstep trace passes
   through it and the puddle is undetectable. Use a thin **collision-enabled** mesh, or
   `UPhysicalMaterialMask` (the engine's surface-overlay mechanism,
   `PhysicalMaterialMask.h:17-21`).
4. **Water System is not the footstep answer.** `AWaterBodyCustom` + `IBuoyancyEventInterface` +
   `UEnvQueryTest_InsideWaterBody` are real and present, but the Water System requires a
   `AWaterZone` to generate anything and lives under `Engine\Plugins\Experimental\`. Use
   PhysicalMaterial for the audio; treat Water System as a separate art decision.
5. **For a static mesh, the surface comes from its render material slot**, not from a collision
   panel — `BodyInstance.cpp:3333-3342`. `UBodySetup` is not consulted for complex collision.
6. **Unused headroom:** 63 surface slots exist, 3 are used. There is no engine reason for the cap.

---

*Round 7. Local engine source at `C:\Users\Ignat\UE5.8\UE_5.8` was the primary instrument for
claims 2, 3, 4, 6, 7, 8, 9; the web was used only for claims 1 and 5. Every zero is paired with a
positive control from the same instrument. No claim in this document is inherited.*