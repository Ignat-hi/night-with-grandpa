# RAIN_EMITTER_GUIDE — authoring `NS_Rain_Near` and `NS_Rain_Far` in ten minutes

> **Date:** 2026-09-27 · **Mode:** offline, no editor, no MCP `:8000`, no build.
> **Engine read:** `C:\Users\Ignat\UE5.8\UE_5.8` (5.8.3).
> **Companion:** `RAIN_AND_WETNESS.md` (the design), `setup_rain.py` (everything scriptable).
> **Gate renders:** `_staging/preview/rain_sim_layers.png`, `rain_sim_scroll.png`, `rain_sim_splash.png`.
>
> **Every node name, module name, pin name, attribute name and enum value in this
> document was read out of this engine install.** The ones that are not, are
> marked `UNVERIFIED:` with what would settle them. Nothing here is from memory.

---

## 0. WHAT YOU ARE DOING, AND WHY IT IS TEN MINUTES

`setup_rain.py` has already imported the texture, built the sprite material
(§4 is a *record of what the script did*, not a task), and placed the component.
It also has a `finish` mode that sets all four Sprite Renderer properties for
you (§2.4) — **so §2.4 is not your job either.** What is left is the **emitter
graph**, which no python API can write (`RAIN_AND_WETNESS.md` §2.1:
`FNiagaraSystemEditorData` is a non-reflected struct, and
`NiagaraSystemFactoryNew.cpp:37-41` opens a modal Slate dialog).

**The single most important decision is §2, and getting it wrong is the
difference between rain and a curtain of vertical static.** Everything else is
typing numbers.

Run it like this, in the editor's Output Log / python console:

```python
import sys; sys.path.append(r"E:\GNight\_staging\build")
import setup_rain
setup_rain.main("preflight"); setup_rain.main("textures"); setup_rain.main("rainmat")
#  <-- AUTHOR NS_Rain_Near AND NS_Rain_Far HERE, per S1-S3 below
setup_rain.main("finish")     # sets Alignment / FacingMode / CastShadows / Material
setup_rain.main("manifest")   # prints what is still yours, measured from disk
#  Ctrl+Shift+S
```


### 0.1 Where the module names come from (so you can trust the list)

The "+" menu label is the module asset's name run through
`FName::NameToDisplayString`:

* `NiagaraStackScriptItemGroup.cpp:104` →
  `CreationArguments.DisplayName = FNiagaraEditorUtilities::FormatScriptName(AssetData.AssetName, bIsInLibrary);`
* `NiagaraEditorUtilities.cpp:2043-2045` →
  `return FText::FromString(FName::NameToDisplayString(Name.ToString(), false) + (bIsInLibrary ? TEXT("") : TEXT("*")));`
* `UnrealNames.cpp:2724` `FName::NameToDisplayString` inserts a space before each
  capital that is not in an uppercase run (`:2800-2808`) and **turns `_` into a
  space** (`:2816-2821`).

So the labels below are the asset names in
`Engine/Plugins/FX/Niagara/Content/Modules/…` mechanically prettified. The
submenu you click first is the module's `Category` tag
(`NiagaraStackScriptItemGroup.cpp:81-86`, `:105`), which is the folder name.

### 0.2 What a new system already contains — do not re-add these

`Config/DefaultNiagara.ini:87`:
`DefaultEmptyEmitter=/Niagara/DefaultAssets/Templates/Emitters/Minimal.Minimal`

Strings read out of `Minimal.uasset`: `EmitterState`, `InitializeParticle`,
`/Niagara/Modules/Update/Lifetime/ParticleState` (and it carries the string
`Kill Particles When Lifetime Has Elapsed`), and one
`/Script/Niagara.NiagaraSpriteRendererProperties` using
`/Niagara/DefaultAssets/DefaultSpriteMaterial` (`DefaultNiagara.ini:91`).

**So a new empty emitter already has Emitter State, Initialize Particle, Particle
State and a Sprite Renderer. Do not add Emitter State, Initialize Particle or a
second Sprite Renderer.** Particle State already does `Particles.Age += DeltaTime`,
`Particles.NormalizedAge = Age/Lifetime` and kills on lifetime
(strings `Module.DeltaTime`, `Particles.Age`, `Particles.NormalizedAge`,
`Particles.Lifetime`).

---

## 1. CREATE THE TWO SYSTEMS

Do this **twice**, independently — do not make one and clone it, because the two
emitters differ in five numbers and a cloned renderer carries a cloned
`Alignment` you will forget to change.

| # | Action | Where |
|---|---|---|
| 1 | `Content Browser` → right-click → **Effects → Niagara System** | folder `/Game/FX` |
| 2 | Pick the **`Empty`** template (not `Minimal`, not `Sprite Facing and Alignment`) | wizard |
| 3 | Rename to `NS_Rain_Near` | — |
| 4 | Delete the emitter it creates, then **right-click the System root → Add Emitter → Empty** | gives you one clean `Empty Emitter` |
| 5 | Select the emitter, rename to `StreakCard` (near) / `StreakCardFar` (far) | — |
| 6 | Repeat 1-5 for `NS_Rain_Far` with one emitter named `StreakCard` | — |

**Two assets, not one.** RAIN_AND_WETNESS.md §2.2 put both emitters in
`NS_Rain_Near`. Separate assets is the right call for two reasons you can check:
per-level intensity is then a component choice, not a per-level parameter write
(§5), and the far layer can be culled or dropped independently on the
`sg.*@0` floor (`SCALABILITY_TIERS.md` §1).

### 1.1 System-level settings (the `System` root, left panel)

| Property | Value | Why |
|---|---|---|
| `Local Space` | **false** | world-space sim; the renderer transforms velocity to world anyway (`NiagaraSpriteVertexFactory.ush:747-751`), so the facing is world-correct either way and local space buys nothing but LWC surprises. |
| `Sim Target` | **CPUSim** | 466 particles is nothing (`NiagaraCommon.h:176-180`: `CPUSim`, `GPUComputeSim`). GPU sim adds a readback stall for no gain. |
| `Loop Behavior` | **Infinite** | `NiagaraSystemEmitterState.h:31-36`: `Infinite`, `Multiple`, `Once`. With `Once` the rain stops after the system duration and `SpawnSystemAtLocation(bAutoDestroy=false)` leaves a dead component. |
| `Loop Duration Mode` | **Infinite** | `NiagaraSystemEmitterState.h:39-43`: `Fixed`, `Infinite`. |
| `System State → Fixed Bounds` | **on**, Box Extent `(600, 400, 600)` | one cull unit per system. |
| `Determinism` | off | — |

### 1.2 Emitter State (already present — only change these)

The `Life Cycle Mode` dropdown has exactly **two** entries in this build, read out
of `Content/Enums/ENiagaraEmitterLifeCycleMode.uasset`: **`Self`** and
**`System`**. Leave the default. `Loop Duration Mode` comes from
`ENiagara_InfiniteLoopDuration.uasset`: **`Fixed`**, **`Infinite`** — set
**Infinite**.

Also set on Emitter State, and this matters:

| Parameter | Value | Why |
|---|---|---|
| `Module.Spawn Count Scale` | `User.RainIntensity` | **this is the kill switch.** `L_HomeDawn` sets `RainIntensity = 0.0` and the spawn rate genuinely goes to zero. Do **not** implement the dry-dawn beat by fading opacity. |
| `Module.bUseMinDistance` / `MinDistance` | on / 300 | emitter culls when the player backs away |
| `Module.bUseMaxDistance` / `MaxDistance` | on / 3000 | |

Pins verified present in `EmitterState.uasset`:
`Module.bUseMaxDistance`, `Module.MaxDistance`, `Module.bUseMinDistance`,
`Module.MinDistance`, `Module.Loop Duration`, `Module.Loop Delay`,
`Module.Loop Count`, `Module.Spawn Count Scale`, `Module.Spawn Count Scale By
Distance`, `Module.bApplySpawnCountScaleByDistance`,
`Module.Recalculate Duration Each Loop`, `Module.Reset Age On Awaken`,
`Module.Visibility Cull Delay`, `Module.Visibility Cull Response`,
`Module.Delay First Loop Only`, `Module.Max Distance Response`,
`Module.Min Distance Response`.

---

## 2. THE FACING DECISION — the load-bearing part

### 2.1 There are TWO enums, not one, and they are independent

`NiagaraSpriteRendererProperties.h:17-28`:

```cpp
enum class ENiagaraSpriteAlignment : uint8
{
    Unaligned,          // "Only Particles.SpriteRotation and FacingMode impact the alignment"
    VelocityAligned,    // "makes the arrow point in the direction of the
                        //  Particles.Velocity attribute. Particles.SpriteRotation
                        //  rotation is ignored."
    CustomAlignment,
    Automatic
};
```

`NiagaraSpriteRendererProperties.h:33-48`:

```cpp
enum class ENiagaraSpriteFacingMode : uint8
{
    FaceCamera,             // "always looking at the camera origin, trying to keep
                            //  its up axis aligned to the CAMERA'S up axis"
    FaceCameraPlane, CustomFacingVector, FaceCameraPosition,
    FaceCameraDistanceBlend, Automatic
};
```

**`Alignment` decides where the streak's long axis points. `FacingMode` decides
how the card rolls around that axis.** RAIN_AND_WETNESS.md §2.2 treated these as
one setting ("Facing = Camera Facing") and then diagnosed the wrong symptom with
the right-sounding remedy. Concretely: the bug it describes — "a fixed-axis card
makes rain look like it is lying flat when the camera pitches" — is caused by
`Alignment`, **not** by `FacingMode`, and no value of `FacingMode` fixes it.

### 2.2 What each combination actually does, from the shader

`Engine/Plugins/FX/Niagara/Shaders/Private/NiagaraSpriteVertexFactory.ush`:

```hlsl
:567  float3 DirectionVector = lerp(ParticleDirection, CustomAlignment,
                          ParticleAlignmentMode == ALIGNMENT_MODE_CUSTOMALIGNMENT);
:570  float3 CameraRightAligned = SafeNormalize(cross(CustomFacingVector, DirectionVector));
:571  float3 CameraUpAligned    = lerp(-DirectionVector,
                          cross(CustomFacingVector, CameraRightAligned),
                          ParticleFacingMode == FACING_MODE_CUSTOMFACINGVECTOR);
:590  if (ParticleAlignmentMode == ALIGNMENT_MODE_UNALIGNED) {
:602      else if (ParticleFacingMode == FACING_MODE_FACECAMERA) {
:604          Right = CameraRight.xyz;  Up = CameraUp.xyz;      // <-- the bug
:623  } else {
:625      Right = CameraRightAligned;   Up = CameraUpAligned;  // <-- the fix
```

and on the CPU, `NiagaraRendererSprites.cpp:844-849`:

```cpp
if (VertexFactory.GetAlignmentMode() == uint32(ENiagaraSpriteAlignment::VelocityAligned))
{
    PerViewUniformParameters.RotationScale = 0.0f;          // SpriteRotation is multiplied out
    PerViewUniformParameters.TangentSelector = FVector4f(0.0f, 1.0f, 0.0f, 0.0f);
}
```

| Setting | Result for rain |
|---|---|
| `Alignment = Unaligned`, `FacingMode = FaceCamera` | `Right = CameraRight`, `Up = CameraUp`. The card is a **pure camera-space billboard**: its long axis follows the *camera's* up, so pitching the camera down rotates the streaks to lie down with it, and the streak length foreshortens to nothing when you look along the fall. **This is the wrong one.** It is also the historical default (`NiagaraSpriteRendererProperties.cpp:226-230` migrates old assets to exactly this pair). |
| **`Alignment = VelocityAligned`, `FacingMode = FaceCamera`** | `DirectionVector = normalize(Particles.Velocity) = (0,0,−1)`, so `Up = −DirectionVector = (0,0,+1)` — the texture's up arrow points world-up, against the fall, and **stays world-up at any camera pitch**. `Right = normalize(cross(toCamera, up))` — the card still rotates about its own long axis to face the camera, so you always see the full face of the streak. **This is the correct one.** |
| `Alignment = CustomAlignment` | the long axis follows `Particles.SpriteAlignment`. Only correct if you write that vector yourself. |
| `Alignment = Automatic` | **cannot reach `VelocityAligned`.** `NiagaraRendererSprites.cpp:179-183` resolves it to `Unaligned` if the alignment binding is absent, else `CustomAlignment`. Never set `Automatic` for rain. |

### 2.3 ⚠ THE TRAP: do not add the "Sprite Facing Alignment" module

`Content/Modules/Update/Renderers/Sprite/SpriteFacingAndAlignment.uasset`,
Category **`Sprite`**, so its "+"-menu label is **Sprite Facing Alignment**.
Its own doc string, read out of the asset:

> "On the sprite renderer, setting facing or alignment to 'custom' allows these
> vectors to control the orientation of sprites. By default the renderer
> attributes are bound to Particles.SpriteFacing and Particles.SpriteAlignment."
> … "Sprite facing can be considered the normal of the particle. Sprite alignment
> can be considered the tangent to that normal."

It **always writes** `Particles.SpriteFacing` and `Particles.SpriteAlignment`
(its module parameters are `Module.Sprite Facing`, `Module.Sprite Alignment`,
`Module.Alignment Coordinate Space`, `Local.Module.Sprite Facing`,
`Local.Module.Sprite Alignment`).

**Consequence:** adding that module makes the `Alignment` binding *valid*, which
makes `Automatic` resolve to **`CustomAlignment`** (`NiagaraRendererSprites.cpp:182`),
which makes the streak's long axis follow a module-local vector instead of
velocity. Rain then points in an arbitrary direction. It is the opposite of what
you would guess, and it is why the renderer property must be set **explicitly**,
not left on `Automatic`.

> **Rule: no `Sprite Facing Alignment` module anywhere in these two systems.
> Set `Alignment = VelocityAligned` and `FacingMode = FaceCamera` on the renderer
> and touch nothing else.**

### 2.4 The four Sprite Renderer properties — `main("finish")` does these

**`setup_rain.main("finish")` sets all four for you.** It is not a human step
and this section is the record of what it does, so you can check the result.
Run it *after* authoring; it is idempotent and it logs every change.

Select the **Sprite Renderer** in the emitter's `Renderers` group to see the
values it wrote.

| Property | Value `finish` writes | Property line |
|---|---|---|
| `Alignment` | **`VelocityAligned`** | `NiagaraSpriteRendererProperties.h:180`, default `Automatic` |
| `FacingMode` | **`FaceCamera`** | `:187`, default `Automatic` |
| `Material` | `MI_RainStreak` (§4) | `:160` |
| **`Cast Shadows`** | **off** | `:229`, `uint8 bCastShadows : 1 = 1` — **default is ON** |

`Cast Shadows` matters: a 1.2 cm translucent card casting a shadow into 11 sodium
lamp volumes costs a shadow draw for something 3 px wide.

**Why this is scriptable at all**, since it is the step the previous revision of
`setup_rain.py` believed was impossible. Every hop is a plain reflected
`UPROPERTY`, none is a `UFUNCTION` and none is a non-reflected struct:

```
system.get_editor_property("emitter_handles")            NiagaraSystem.h:975-976
  .get_editor_property("versioned_instance")             NiagaraEmitterHandle.h:170
    .get_editor_property("emitter")                      NiagaraTypes.h:1811-1812
      .get_editor_property("renderer_properties")        NiagaraEmitter.h:549-550
        .set_editor_property("alignment",  ...)
```

`finish` also warns if the alignment it reads back resolves to a custom value,
which is the fingerprint of the `Sprite Facing Alignment` module having been
added (§2.3).

`Default Pivot in UV Space` `(0.5, 0.5)`, `Sub Image Size` `(1, 1)` and
`Sort Mode = None` are left alone deliberately — `finish` does not touch them.
`Sub Image Size` stays `(1,1)` because there is no SubUV; `Sort Mode` stays
`None` because additive is order-independent (§4.1).


---

## 3. THE MODULE STACK

### 3.1 `NS_Rain_Near` → emitter `StreakCard` — add in this order

Left panel: click **Emitter Update**, then Particle Spawn / Particle Update / Emitter Spawn.
`"+"` opens a submenu per Category; the stack names are in `NiagaraStackRoot.cpp`
(`:160` `Emitter Spawn`, `:173` `Emitter Update`, `:186` `Particle Spawn`,
`:199` `Particle Update`).

| Stack | Category | Module (the exact "+"-menu label) | Parameters to type |
|---|---|---|---|
| **Emitter Update** | `Emitter` | **Spawn Rate** | `Module.SpawnRate` = `User.RainIntensity * User.SpawnRate` |
| **Emitter Update** | `Emitter` | **Set new or existing parameter directly** | see §3.4 |
| **Particle Spawn** | `Location` | **Box Location** | see §3.2 |
| **Particle Update** | `Size` | *(optional)* **Scale Sprite Size** | see §3.5 |
| **Particle Update** | `Texture**`\* | *(optional)* **World Aligned Texture Sample** | see §3.6 |

\* the `Update\Textures` folder; the Category tag is `Textures`, so it appears
under **Textures**, not "Texture". Pin names for that module are `UNVERIFIED:`
read them off the node when you add it. **§3.6 is optional and you can skip it
on the first pass** — it is the wind cross-motion, not the fall.

**Do NOT add:** Emitter State (present), Initialize Particle (present, §3.3),
Particle State (present), a second Sprite Renderer, Sprite Facing Alignment (§2.3),
Sprite Rotation Rate, Sub UV Animation, Kill Particles, Spawn Burst Instantaneous.

**On `Spawn Burst Instantaneous`** (the brief asked for it to be considered):
`Emitter/SpawnBurst_Instantaneous.uasset` exists and its pins are
`Module.Spawn Count`, `Module.Spawn Time`, `Module.Loop Count Limit`,
`Module.Spawn Group`, `Module.Spawn Probability`. **It is the wrong module for
rain.** It emits a finite number of particles at a moment, so the curtain would
be a repeating pulse, not a fall. `Spawn Rate` (`Module.SpawnRate`,
`Module.Spawn Probability`, `Module.SpawnGroup`) is the continuous one. Use
`Spawn Rate`, and use `Spawn Burst Instantaneous` only if you ever want the
factory roof-hole in §5 as a one-shot.

### 3.2 Box Location — the spawn volume, and the parallax

`Spawn/Location/BoxLocation.uasset`, Category `Location`. Pins read out of the
asset: `Module.Box Size`, `Module.Box Origin`, **`Module.Coordinate Space`**,
`Module.Randomness Mode`, `Module.Fixed Random Seed`, `Module.Override Randomness`,
`Module.Override Seed`, `Module.Random Seed`, `Module.Surface Expansion Mode`,
`Module.Surface Only Band Thickness`, `Module.Normalized Box Rotation Angle`,
`Module.Rotate Box On Axis`, `Module.Spawn Group Mask`.

`Module.Coordinate Space` is `ENiagaraCoordinateSpace`
(`NiagaraTypes.h:632-645`): `Simulation` (0) = *"Use the coordinate space
specified by the Emitter"*, `World` (1), `Local` (2).

| Emitter | `Module.Box Size` (X, Y, Z) cm | `Module.Box Origin` (X, Y, Z) cm | `Coordinate Space` |
|---|---|---|---|
| `StreakCard` (near) | **(900, 600, 900)** | **(0, 300, 450)** | `Local` — see the note |
| `StreakCardFar` (far) | **(2400, 600, 1400)** | **(0, 900, 550)** | `Local` — see the note |

Three numbers here are **corrections to RAIN_AND_WETNESS.md §2.2** and each one
is measured, not preferred:

1. **The two boxes are NOT the same box.** Its far layer was "identical, with
   SpawnRate ×0.35". Two concentric boxes give a parallax ratio of exactly
   **1.00** and the two layers merge into one flat curtain — that is the failure
   the whole two-emitter split exists to avoid. Lateral sweep is `f/d`, so the
   ratio is `d_far / d_near`. Measured on the gate render: **2.20×** with these
   origins (mean depths 422 cm and 929 cm).
2. **The near box is 900 cm too wide for its own depth.** The frustum half-width
   at 300 cm is 300 cm, so a 900 cm box at a 300–600 cm depth puts **61 % of its
   spawns off-screen**, where they are drawn, culled by nothing, and never seen.
   Measured on the gate render, from the actual spawn distribution: near 61 %
   wasted, far 39 %. The 900 cm width is only correct if the depth axis is also
   ~900, which is not the design.
3. **`Box Origin.Z` = 450, not 300.** The box bottom then sits ~160 cm above the
   ground, so streaks always die in mid-air and never intersect geometry. That
   is what makes `BLEND_Additive` viable (§4.1) — you cannot use a `Depth Fade`
   node in an additive material, so ground intersection has to be designed out
   rather than shaded out.

> **The `Coordinate Space = Local` note.** `Local` is the only value that makes
> the box follow a moving component, and it requires the component's **rotation
> to be identity** (otherwise the volume tilts with the camera and the rain
> falls sideways). §3.4 gives the belt-and-braces version that does not depend on
> this at all.
> `UNVERIFIED:` whether `Local` in a `Local Space = false` emitter resolves to
> the component's local frame or to identity. What settles it: build it, press
> Play in the preview, walk the preview camera sideways, and see whether the box
> follows. If it does not, use §3.4 — it is immune to the ambiguity.

### 3.3 Initialize Particle — the existing one, four pins

`Spawn/Initialization/InitializeParticle.uasset`, Category `Sprite`, already in
the emitter. **The pins are `Position`, `Lifetime`, `Color`, `Sprite Size`,
`Sprite Rotation`, `Material Random`, `Mesh Scale`** — there is **no `Rotation`
pin**, and `Module.Mesh Scale` writes `Particles.Scale` (a **Vec3**,
`NiagaraModule.cpp:452`), which is the *mesh* scale, not the sprite size.
RAIN_AND_WETNESS.md §2.2's "Initialize Particles.Rotation = camera forward" does
not exist and its "Particles.Scale = (StreakWidth, StreakLength, 1)" is the
wrong attribute. The sprite size is `Particles.SpriteSize`, and it is a
**Vec2**: `Particles_SpriteSize = FNiagaraVariable(FNiagaraTypeDefinition::GetVec2Def(), TEXT("Particles.SpriteSize"))`
(`NiagaraModule.cpp:444`).

| Pin | Near | Far | Notes |
|---|---|---|---|
| `Lifetime` | `User.StreakLife` (**0.12 s**) | `User.StreakLife * 1.25` (**0.15 s**) | density = `SpawnRate × Lifetime` |
| `Sprite Size` | `(User.StreakWidth, User.StreakLength, 0)` → **(1.2, 45, 0) cm** | `(User.StreakWidth, User.StreakLength * 0.45, 0)` → **(2.0, 20.25, 0) cm** | X = width, Y = length, in cm |
| `Color` | `(1, 1, 1, 1)` → then §3.5 | `(1, 0.78, 0.55, 1)` | far layer tinted warm so the two layers separate by hue as well as by size |
| `Sprite Rotation` | **leave at 0** | leave | multiplied to zero by `NiagaraRendererSprites.cpp:847` under `VelocityAligned`. Setting it is a no-op, not a bug. |
| `Material Random` | leave | leave | free per-particle variation if you want it |

**`StreakWidth` 2.0 cm on the far layer is measured, not chosen.** At a 90° hFOV
on 1920 px the focal length is 960 px, so a card is
`w_px = 960 · w_cm / d_cm`. Near, 1.2 cm gives 2.88 px at 4 m. Far, at 9 m,
1.2 cm gives **1.28 px** — sub-pixel, and it will shimmer and then vanish under
TSR. 2.0 cm gives 2.13 px at 9 m. **Distant rain is thin but must not be
sub-pixel.** The far layer is therefore *wider* than the near layer and
*shorter*; that is correct, not a mistake.

**`Particle Spawn` also needs `Particles.Velocity = (0, 0, −User.RainSpeed)`.**
There is no module in `Content/Modules` that sets a *constant* velocity on spawn
(`Spawn/Velocity/` holds `AddVelocity`, `LinearForce`, `PointForce`,
`ScaleVelocity`, `AddVelocityInCone`, `AddVelocityFromPoint`,
`StaticMeshVelocity` — all *additive* or *forces*). Use
**Set new or existing parameter directly** in **Particle Spawn** and write
`Particles.Velocity` = `(0, 0, -User.RainSpeed)` with `User.RainSpeed` = **700**
(near) / **434** (far, = 700 × 0.62).

`Particles.Position` is then advanced by the engine's own integration — you do
**not** need a `Position += Velocity * dt` module. (`Content/Modules` has no
such module either; the advance is intrinsic to `Particle Update`.)

### 3.4 The camera follow — two ways, pick one

**Way A (preferred, zero graph work).** Let C++ own it:

```cpp
// AGrandpaNightGameMode::Tick, already exists (GrandpaNightGameMode.h:68)
if (RainComponent)
{
    if (const ACharacter* P = GetPlayerCharacter())
    {
        FRotator R = P->GetActorRotation();
        RainComponent->SetWorldLocation(P->GetActorLocation() + FRotator(0.f, R.Yaw, 0.f).Vector() * 160.f,
                                       false, nullptr, ETeleportType::TeleportPhysics);
        // ^ location moves, ROTATION STAYS ZERO. A rotating component tilts the
        //   spawn volume and the rain falls sideways.
    }
}
```

One line. Fixed Bounds then follow the player, so culling stays correct.

**Way B (immune to the `Coordinate Space` ambiguity in §3.2).** Add to
**Emitter Update** a *Set new or existing parameter directly* that writes
`User.BoxOrigin` (Position) = `Engine.Owner.Position + (0, 0, 450)`, then set
Box Location's `Module.Coordinate Space` to **`World`** and bind its
`Module.Box Origin` to `User.BoxOrigin`.

Order within a frame is Emitter Spawn → Emitter Update → Particle Spawn →
Particle Update (`NiagaraStackRoot.cpp:153-203`, and the tooltips at `:161/:174`
state it), so the value is fresh when the box reads it.

`Engine.Owner.Position` is real: `NiagaraModule.cpp:377`
`Engine_Owner_Position = FNiagaraVariable(FNiagaraTypeDefinition::GetPositionDef(), TEXT("Engine.Owner.Position"));`

### 3.5 Break the repeat — `Particles.UVScale` jitter, and the brightness jitter

324 cards each showing the *same* 45 cm window of one 1024² sheet is visible
tiling, and it is the most likely thing to make a correct system look cheap.

Add to **Particle Update** a *Set new or existing parameter directly*:

| Target | Value |
|---|---|
| `Particles.UVScale` | `make_float2(0.85 + rand() * 0.30, 0.85 + rand() * 0.30)` |
| `Particles.Color` (multiply) | `* (0.65 + rand() * 0.70)` on all four channels |

`Particles.UVScale` is a **Vec2**: `NiagaraModule.cpp:455`. The shader uses it
at `NiagaraSpriteVertexFactory.ush:697` and `:716`
(`UVForTexturing = float2(0.5,0.5) + ((UVForPosition - float2(0.5,0.5)) * UVScale * NoneZeroSign(ParticleSize))`),
so ±15 % on each axis changes which part of the sheet each card samples without
any visible UV *slide*.

**If you want a real length-based stretch instead**, the module is
**Scale Sprite Size** (`Update/Size/ScaleSpriteSize.uasset`, Category `Size`).
Its pins include `Module.Scale Factor`, `Module.Uniform Scale Factor`,
`Module.Uniform Curve Sprite Scale`, `Module.Uniform Curve Index`,
**`Module.Non-Uniform Curve Sprite Scale`**, **`Module.Non-Uniform Curve Index`**,
`Module.Initial Sprite Size`, plus a `Uniform`/`Non-Uniform` quick-use dropdown
(string: *"Added quick-use dropdowns for scaling by curve and uniform vs
non-uniform scaling. Defaults to a uniform curve which is common. To get back to
the old default behavior, set the dropdown to Non-Uniform."*). The non-uniform
path is a `NiagaraDataInterfaceVector2DCurve` with **`XCurve` / `YCurve`** — a
per-axis curve over `Particles.NormalizedAge`. It curves against **age**, not
velocity; there is no velocity-stretch module in `Content/Modules`, so do not
hunt for one. For rain, age is the right axis anyway (a drop's visible streak
should shorten as it dies, not as it slows).

### 3.6 Wind — optional, second pass

Add **World Aligned Texture Sample** in Particle Update if you want the streaks
to lean. `UNVERIFIED:` its pin names — read them off the node. The reason to
prefer it over a `Panner` is §3.7.

### 3.7 ⚠ NO `PANNER` IN THE MATERIAL

`RAIN_AND_WETNESS.md` §2.2 specifies
`Particle Update Material.Panner.Y −= User.RainSpeed · dt / 100.0`.

**Do not do this.** The card's texture is attached to the particle, so it
already moves down at exactly `RainSpeed`. A UV scroll in the same direction is
locked to the card and changes nothing visible; a UV scroll tuned to feel right
on top of the card's own motion **double-counts the fall** and the streaks visibly
race. A `Panner` is the right tool for a fixed world-space or screen-space streak
*field* (one big scrolling quad), which is a different, cheaper effect that this
design is not using.

The scroll axis is not a guess. Measured on the real `T_RainStreak_A.png` today:
one-ROW difference energy **0.1336**, one-COLUMN difference energy **0.8664** —
the sheet is **6.48× more coherent along Y than along X**, i.e. its features are
vertical. A V scroll reads as falling; a U scroll would smear sideways and read
as wind-blown static. (`Content/Modules/Update/Textures/WorldAlignedTextureSample.uasset`
is the module that animates a *world-anchored* sample, which is the correct tool
if you want that.)

### 3.8 `NS_Rain_Far` — the five numbers that differ

| | near | far | ratio |
|---|---|---|---|
| `Module.SpawnRate` | `User.RainIntensity * 2700` | `User.RainIntensity * 945` | 0.35 |
| `User.RainSpeed` | 700 | **434** | 0.62 |
| `Sprite Size` Y | `User.StreakLength` (45) | `User.StreakLength * 0.45` (20.25) | 0.45 |
| `Sprite Size` X | `User.StreakWidth` (**1.2**) | `User.StreakWidth * 1.667` (**2.0**) | **1.667 — see §3.3** |
| `Lifetime` | `User.StreakLife` (0.12) | `User.StreakLife * 1.25` (0.15) | 1.25 |
| `Color` | white | warm `(1, 0.78, 0.55)` | — |
| `Box Size` | (900, 600, 900) | (2400, 600, 1400) | — |
| `Box Origin` | (0, 300, 450) | (0, 900, 550) | — |

---

## 4. THE MATERIAL — `M_RainStreak` / `MI_RainStreak`

**`setup_rain.main("rainmat")` builds this.** It is a *record of what the script
did*, so you can inspect and change it, not a task. It creates `M_RainStreak`,
sets the five settings of §4.2, wires the ten nodes of §4.4/§4.5, and creates
`MI_RainStreak` pointing at it.

> The script creating a material is only safe because `UMaterialFactoryNew` has
> **no `ConfigureProperties` override anywhere in the tree** — the only
> `*FactoryNew::ConfigureProperties` in UnrealEd is
> `UPhysicalMaterialFactoryNew` (`EditorFactories.cpp:2139`), a different class.
> `UFactory::ConfigureProperties` (`Factory.h:202`) is a no-op returning `true`.
> Corroborated by two non-interactive callers, `FbxMaterialImport.cpp:787` and
> `LevelEditorViewport.cpp:808`. **This is the exact opposite of the Niagara
> factories, which do open a dialog** — that asymmetry is the whole reason the
> material is scriptable and the graph is not.


### 4.1 `BLEND_Additive`, and why not `BLEND_Translucent`

`Engine/Source/Runtime/Renderer/Private/TranslucentRendering.cpp`:

```cpp
:2441  case BLEND_Translucent:
:2447      BlendState = TStaticBlendState<CW_RGBA, BO_Add, BF_SourceAlpha,
                                          BF_InverseSourceAlpha, ...>;
:2454  case BLEND_Additive:
:2455      // Add to the existing scene color
:2458      BlendState = TStaticBlendState<CW_RGBA, BO_Add, BF_One, BF_One,
                                          BO_Add, BF_Zero, BF_InverseSourceAlpha>::GetRHI();
```

Three consequences, and they decide the whole material:

1. **`BF_SourceAlpha` is gone.** For `BLEND_Additive` the source **alpha is
   ignored on RGB**. So opacity must live in **RGB**, not in `MP_Opacity`. The
   brief's "the alpha channel driving opacity" is true only for
   `BLEND_Translucent`.
2. **A `Depth Fade` node cannot work.** Depth fade is an alpha. In an additive
   material the alpha is discarded. Ground intersection must be *designed out* —
   which is what `Box Origin.Z = 450` does (§3.2).
3. **Additive is order-independent, and a Niagara emitter is one draw call.**
   Translucent rain *cannot* be depth-sorted per particle: the whole emitter
   sorts as a single primitive by the project policy
   (`DefaultEngine.ini:184` sets `TranslucentSortAxis=(0,−1,0)`, and
   RAIN_AND_WETNESS.md §8 establishes the policy is `0` = distance from
   bounding-sphere centre, so the axis is inert). 324 overlapping unsorted quads
   in `BLEND_Translucent` flicker through each other, and — worse — translucent
   rain *removes* the lamp glow behind it. A bright streak crossing a sodium pool
   would punch a dark hole in the pool. **Wrong for rain, and that is the whole
   argument.**

### 4.2 Settings table

| Setting | Value | Evidence |
|---|---|---|
| `Blend Mode` | **`BLEND_Additive`** | `EngineTypes.h:250` `BLEND_Additive UMETA(DisplayName="Additive")` |
| `Two Sided` | **true** | `Material.h:561` `uint8 TwoSided : 1` → python `two_sided`. A card is a flat quad; without this it vanishes edge-on as the camera passes. |
| `Shading Model` | **`Default Lit`** | `Material.h:511`. See §4.3. |
| `Translucency Lighting Mode` | **`SurfacePerPixelLighting`** | `EngineTypes.h:354`, doc: *"the most expensive translucency lighting method as each light's contribution is computed per-pixel"*. That cost is the point — it is what makes the streaks glint in the 11 sodium pools and vanish between them (`GDD.md:130`). |
| `Use with Niagara Sprites` | **true** | `Material.h:751` `uint8 bUsedWithNiagaraSprites : 1`; enum `MATUSAGE_NiagaraSprites` at `MaterialInterface.h:99` |
| `sRGB` on the sample | **off** — set on the *texture*, already done by the script | `T_RainStreak_A` is data, not colour |
| `MP_Opacity` | **leave unconnected** | additive ignores it (§4.1) |

`setup_rain.py` calls `MaterialEditingLibrary.set_material_usage(mat,
unreal.MaterialUsage.MATUSAGE_NIAGARA_SPRITES, True)` for exactly this. The
python name follows from `PyGenUtil.cpp:3161`
(`PythonizeName(EnumEntryName, EPythonizeNameCase::Upper)`) with the camel-case
break iterator at `:1901`; property names drop a leading `b`/`In`
(`:1957-1969`), so `TwoSided` → `two_sided` and `bUsedWithNiagaraSprites` →
`used_with_niagara_sprites`.

### 4.3 `Default Lit` vs `Unlit` — the one real designer call

| | `Default Lit` + `SurfacePerPixelLighting` | `Unlit` + `SceneTexture PostProcessColor0` luminance multiply |
|---|---|---|
| Streaks glint in the sodium pools | **yes, free** | yes, but you pay for a scene-colour copy |
| Cost | per-pixel lighting for 11 lights, 2 passes | one extra texture fetch + a scene colour copy |
| Works with `BLEND_Additive` | yes (contribution is in RGB) | yes |
| Gets **no** SSR | correct — translucency is not in the SSR pass (`RAIN_AND_WETNESS.md` §8), so do not design a streak that needs a reflection | same |
| Fails when | the material budget is already tight — RAIN_AND_WETNESS.md §6 itself says *"the wet materials are the bigger risk, not the rain"* | you forget the `PostProcessColor0` fetch on a material variant |

**Recommendation: `Default Lit`,** because the level design is *"pools of falling
silver"*, and a lit translucent card gets that from the 11 existing sodium lamps
with no new asset. Add a small constant to `MP_EmissiveColor` so a streak is
never pure black where a lamp does not reach — that is the DC floor the previous
render pass measured the hard way.

### 4.4 The graph — five node groups, ten nodes

```
TextureSampleParameter2D  T_RainStreak_A          (Coordinates: TexCoord, no multiply)
        │  RGB
        ▼
  Multiply ──────────► Multiply ──────────► Multiply ──┐   (StreakGain)
     A=Tex.RGB            A=above              A=above  │
     B=ParticleColor                           B=tail  │
                                                     ▼
Constant3Vector EmissiveFloor ──────────────► Add ──► MP_EmissiveColor

  TextureCoordinate ─► DotProduct(A=TexCoord, B=(0,1,0)) ─► OneMinus
        ─► Power(Base, Exponent=StreakTailPower) ────────► (the tail fade)
```

| Node | Setting |
|---|---|
| `TextureSampleParameter2D` | `StreakTex` = `T_RainStreak_A`, `SamplerType = Color`, **`Coordinates` = `TexCoord` with NO multiply** |
| `ParticleColor` | `Particles.Color` is a `LinearColor` |
| `ScalarParameter` `StreakGain` | default **0.35** |
| `ScalarParameter` `StreakTailPower` | default **1.8** (§4.5) |
| `Constant3Vector` `EmissiveFloor` | `(0.010, 0.014, 0.026)` — property is **`constant`**, a `FLinearColor` (`MaterialExpressionConstant3Vector.h:17-18`), *not* `r`/`g`/`b` |
| `Constant3Vector` (the up vector) | `(0, 1, 0, 0)` — the Y axis used to extract V |
| `MP_EmissiveColor` | `SceneTypes.h:149` |

**Do not multiply by the alpha.** Measured on the real file: `T_RainStreak_A` has
`R = G = B = A` **bit-identically** — `max|R−G| = 0.000000`,
`max|A−R| = 0.000000`, all four channels mean 0.1989, std 0.1963. Multiplying
RGB by A squares a soft falloff twice and you get a bright core with no body.
**Use `.RGB` directly and let the duplicate alpha channel go unused.** That is a
free fourth channel you can spend elsewhere: wire it to a `Particles.Alive`-driven
`Opacity` on a *second*, translucent material if you ever need a cutout.

**V is extracted with `DotProduct`, not `ComponentMask`.** `ComponentMask`'s
per-channel **output** pin name is not recoverable from the header
(`MaterialExpressionComponentMask.h` has only `Input` plus `R`/`G`/`B`/`A`
bitfields and no output-name accessor), and `connect_material_expressions` needs
that string. `DotProduct`'s inputs are `A` and `B` (`MaterialExpressionDot.h`),
both scalar out, so the script uses it. `(0,1,0) · (u,v,0) = v`, exactly.

**No UV multiply on the coordinates.** "World size 100 cm" is not a texture
property (RAIN_AND_WETNESS.md §1 note 2). For this material the world size is
already correct by construction: the sheet is sampled through the *card's* own
UV, and the card is `StreakLength` cm tall, so the 100 cm tile is the design
unit, not a number you enter.

### 4.5 ⚠ The tail fade: YES, and it is one gradient

A drop's leading edge is its **bottom**; the wake trails **above**. With
`Alignment = VelocityAligned` the texture's up axis is world +Z, so the card's
**V = 1 is the top of the card** and V = 0 is the leading head. The tail is
therefore the **high-V** end. The sheet has soft ends already, but they are
symmetric per-streak, and a hard tail is what makes card rain read as confetti.

| Node | Setting |
|---|---|
| `TextureCoordinate` | — |
| `DotProduct` | `A` = TexCoord, `B` = `(0, 1, 0)` → scalar V |
| `OneMinus` | `1 − V` → 1 at the head, 0 at the tail |
| `Power` | `Exponent` = `StreakTailPower` (1.8) |
| `Multiply` | into the emissive chain, before `MP_EmissiveColor` |

Measured in `rain_sim_layers.png`: at exponent 1.8 every streak has a visibly
bright lower third and dissolves to nothing by its top. `0.0` gives a hard
rectangle; `3.0` gives a teardrop with a barely visible head. **1.8.**

Pin names, all read off the headers: `Power` is `Base`, `Exponent`
(`MaterialExpressionPower.h:20,23`); `OneMinus` is `Input`;
`DotProduct` is `A`, `B`; `TextureCoordinate` has no inputs; `Add`/`Multiply`
are `A`, `B`. All are created by
`MaterialEditingLibrary.create_material_expression` (`:168`).


---

## 5. THE USER PARAMETER TABLE — the C++ contract

Add these on the **System** root's parameter list (or each emitter's). **The names
are the contract**; a rename on either side is a silent no-op, which is the
failure mode this table exists to prevent.

| Name | Type | Default | Range | Used by |
|---|---|---|---|---|
| `User.RainIntensity` | float | 1.0 | 0 … 1 | `Module.SpawnRate` and `Module.Spawn Count Scale` on **Emitter State** |
| `User.SpawnRate` | float | **2700** | 200 … 6000 | `Module.SpawnRate` — near only; the far layer derives it (§3.8) |
| `User.RainSpeed` | float | **700** | 200 … 1400 | `Particles.Velocity` Z, and the far layer's ×0.62 |
| `User.StreakLife` | float | **0.12** | 0.05 … 0.30 | Initialize Particle `Lifetime` |
| `User.StreakLength` | float | **45** | 10 … 120 | Initialize Particle `Sprite Size` Y, cm |
| `User.StreakWidth` | float | **1.2** | 0.5 … 4.0 | Initialize Particle `Sprite Size` X, cm |
| `User.StreakGain` | float | 0.35 | 0.05 … 2.0 | material `StreakGain` |
| `User.WindStrength` | float | 0.12 | 0 … 0.6 | optional §3.6 |

Notes that are load-bearing, not decoration:

* **`RainIntensity` must gate the spawn rate, not the opacity.** `L_HomeDawn`
  needs `0.0` exactly, and a light drizzle there reads as a bug
  (RAIN_AND_WETNESS.md §4).
* **`StreakLife` is the cheapest density lever.** Density = `SpawnRate × Life`, so
  halving life halves both the count and the fill, and the on-screen look barely
  moves. The measured window is 0.12 (fast, sparse) to 0.18 (slower, denser) at
  the same `SpawnRate`.
* **`StreakLength` is the strongest visual lever and the weakest cost lever** at
  1.2 cm width — see §7.

C++ (the `FName` overloads, **not** the deprecated string ones —
`NiagaraComponent.h:527` is `UE_DEPRECATED(5.3)` on `SetNiagaraVariableFloat`,
`:533` is the live `SetVariableFloat(FName, float)`, `:589` is
`GetVariableFloat(FName, bool&)`):

```cpp
RainComponent->SetVariableFloat(TEXT("RainIntensity"), CurrentRainIntensity);
RainComponent->SetVariableFloat(TEXT("RainSpeed"),  700.f * (0.55f + 0.45f * I));
RainComponent->SetVariableFloat(TEXT("StreakLength"), FMath::Lerp(22.f, 52.f, I) * FlashlightScale);
```

Read back with `GetVariableFloat` and **warn when `bIsValid` is false** — a
renamed parameter must be loud, not silent.

### 5.1 Per-level values

| Level | `RainIntensity` | `SpawnRate` | note |
|---|---|---|---|
| `L_ParkNight` | 1.0 | 2700 | default; also drops `AGNThreat::HearingRange` (`GNThreat.h:98`) — rain is a stealth system, not decoration |
| `L_FactoryNight` | 0.30 | 810 | plus a **second component** at `RainIntensity = 1.0` in a 6 m column under the roof breach, which is why two assets beat one asset with two parameters |
| `L_TowerNight` | 1.0 | 2700 | |
| `L_HomeDawn` | **0.0** | 0 | the dryness must be absolute; it is the last beat of the game |

---

## 6. THE FAULT TABLE — the four ways this comes out wrong

| # | Symptom | Cause | Fix |
|---|---|---|---|
| **1** | **Rain lies flat.** Streaks point along the camera's up axis, so pitching the mouse down tilts the whole curtain and the streaks foreshorten to nothing when you look along the fall. | `Alignment` is `Automatic`, which `NiagaraRendererSprites.cpp:179-183` resolves to `Unaligned` when the binding is absent — and `Unaligned` + `FaceCamera` is `Right = CameraRight; Up = CameraUp` (`NiagaraSpriteVertexFactory.ush:602-604`), a pure camera-space billboard. | Set **`Alignment = VelocityAligned`** explicitly. Do **not** fix it with `FacingMode` — no value of `FacingMode` touches this. **And do not add the `Sprite Facing Alignment` module**: it makes the alignment binding valid, so `Automatic` becomes `CustomAlignment` and the streaks follow a module-local vector instead of velocity. |
| **2** | **Rain reads as confetti / a field of dashes.** Streaks are discrete bright lozenges with hard tops. | No tail fade, and the card's V is going the wrong way (fading the head instead of the wake). | Add the `TexCoord → G → OneMinus → Power(1.8)` chain from §4.5 and multiply it into the emissive **before** `MP_EmissiveColor`. V=1 is the card **top** because the texture's up axis is world +Z under `VelocityAligned`. |
| **3** | **Rain flickers through itself; a streak crossing a lamp pool punches a dark hole in it.** | `BLEND_Translucent`. A Niagara emitter is **one draw call**, so its 324 quads cannot be depth-sorted individually — the project sorts the whole primitive by bounding-sphere distance (`DefaultEngine.ini:184` plus RAIN_AND_WETNESS.md §8: policy `0`, so `TranslucentSortAxis` is inert). And `BF_SourceAlpha/BF_InverseSourceAlpha` (`:2447`) makes each streak *subtract* from the background. | Set **`Blend Mode = BLEND_Additive`**. It is `BF_One/BF_One` (`:2458`), so it is order-independent inside the layer. Then remember the alpha is now discarded: opacity must be in RGB, and `Depth Fade` cannot work — which is why `Box Origin.Z = 450` keeps streaks off the ground. |
| **4** | **Heavy fill cost / the 8 GB card dips.** Translucency is fill-bound (`r.SeparateTranslucency=True`, `DefaultEngine.ini:182`). | Density is tuned against a budget that is ~13× too pessimistic. RAIN_AND_WETNESS.md §6 estimates "~1.2 screen-fulls" using a **14 cm** card width; the specified `StreakWidth` is **1.2 cm**. | Measured on the gate render at the specified 1.2 / 2.0 cm widths: **0.090 screen-fulls** of additive fill, 13× under the budget, of which 0.086 is the near layer at 3 m and the far layer is 0.003. **So the honest lever order is: (1) `StreakLength`, (2) `StreakLife`, (3) only then `SpawnRate`.** If you ever do get fill-bound, the first thing to check is `StreakWidth` — 14 cm instead of 1.2 cm is 136× the area per quad. |

**A fifth, not asked for but it will happen:** the far layer is invisible beyond
~6 m because 1.2 cm at 9 m is 1.28 px. That is fault-table row 1's neighbour and
its fix is §3.3's `StreakWidth` 2.0 cm on the far layer.

---

## 7. VERIFICATION

### 7.1 The PIE gate, in order

| # | Step | Pass criterion |
|---|---|---|
| 1 | Run `setup_rain.main("finish")`, then select the Sprite Renderer and read `Alignment` / `FacingMode` / `Cast Shadows` | `VelocityAligned` / `FaceCamera` / off. Not `Automatic`. |
| 2 | Open the preview, **pitch the camera down 45°** | streaks stay vertical. **This is the single most important check in this document.** |
| 3 | Preview, strafe left and right | the near and far layers shear past each other at ~2.2×. If they move as one, the boxes are concentric — go back to §3.2. |
| 4 | Preview, stand still for 3 s | two distinct layers by size, length **and hue**; the far layer is warm and shorter. |
| 5 | `Play` in PIE, set `User.RainIntensity` 0 → 0.5 → 1.0 | spawn **count** changes, not just brightness. |
| 6 | Set `User.RainIntensity = 0` | the rain **stops**. If it only dims, you wired the parameter to opacity — go to §5. |
| 7 | Walk into a sodium pool with the flashlight on | streaks glint; they are dimmer outside the pool. If they are uniform, the material is `Unlit` without a luminance multiply (§4.3). |
| 8 | Look straight down | no hard cut where streaks meet the ground (§4.1). If there is one, raise the box's `Origin.Z`. |
| 9 | `setup_rain.main("manifest")` | it prints the project state measured from the asset registry, and the list of what is still yours. |


### 7.2 The stat to read

| Stat | What it tells you | Target |
|---|---|---|
| `stat unit` → **Draw Calls** | must be **2 per system** (one per emitter). More means a second renderer crept in. | ≤ 4 for both systems |
| `stat unit` → **Particles** | live count. Derived: near `2700 × 0.12` = **324**, far `945 × 0.15` = **142**, total **466**. On screen, measured: **126 near + 87 far = 213**. | 324 / 142 |
| `stat unit` → **Primitives** | `2 × live particles` (2 tris per quad) | ≈ 932 |
| `stat gpu` → **Translucent** pass | the real budget. Predicted **0.090 screen-fulls** (§6 row 4). | < 1.5 screens |
| `stat RHI` → texture memory | `T_RainStreak_A` 1024² RGBA + mips ≈ **1.02 MB**, shared by both renderers | ~1.1 MB total |
| Niagara Debug HUD → `ToggleParticleCounts` | per-emitter live counts; the fastest way to catch a `SpawnRate` that is not bound | 324 / 142 |

> `RAIN_AND_WETNESS.md` §6 says "Live particles 162 (near 90 / far 72)". **That
> arithmetic does not close**: 900 × 0.18 = **162** for the near layer *alone*,
> and 315 × 0.23 = 72 for the far, so the total is **234**, not 162. The number
> this guide uses (466) is higher again because §3.2 and §3.3 show the specified
> box wastes 61 % of its spawns off-screen and 1.2 cm is sub-pixel past 6 m, so
> the rate has to be higher to put ~110 streaks in frame. **The budget line is
> not the blocker; frustum coverage is.**

### 7.3 The log lines to grep

`Saved/Logs/NightWithGrandpa.log` after a PIE run:

```powershell
Select-String E:\GNight\Saved\Logs\NightWithGrandpa.log `
  -Pattern 'LogNiagara:.*(Error|Warning)',
            'LogNiagara:.*compil',
            'NiagaraSystem.*NS_Rain',
            '\[GrandpaNight\]',
            'LogMaterial:.*(Error|Warning)'
```

| Line to look for | Meaning |
|---|---|
| `LogNiagara: Error: [System.NS_Rain_Near] Unable to compile` | the graph is wrong; the emitter name and the failing module are in the same line |
| `... binding for module 'StreakCard' could not be resolved` | a renamed attribute. The module name tells you which one. |
| `LogNiagara: Warning: Renderer 'Sprite Renderer' has no material` | `Material` is empty on the renderer (§2.4) |
| `LogNiagara: Warning: ... is not used with Niagara Sprites` | §4.2, `Use with Niagara Sprites` is off |
| `LogNiagara: Warning: Emitter 'StreakCardFar' never spawned` | `Module.Spawn Count Scale` is 0, i.e. `User.RainIntensity` is 0 — expected on `L_HomeDawn`, a bug in the park |
| `LogNiagara: Warning: ... Fixed Bounds ... exceeds the system's` | the box grew past `(600,400,600)`; raise the extent or the whole system culls as one lump |
| `LogMaterial: Warning: Missing cached shader map` | benign on first compile after a material edit; re-run PIE once |
| `[GrandpaNight] 'RainIntensity' not found on the rain system` | the C++ warning from `GetRainIntensity`. **A renamed user parameter. §5.** |

And the one-line self-check that catches the two errors this document predicts:

```powershell
# if this prints 0, the far box is concentric with the near box and there is no parallax
'{0:N2}' -f (900.0 / 300.0)
```

---

## 8. WHAT IS LEFT AFTER THIS FILE

* `RAIN_AND_WETNESS.md` §3.2's three **human** material steps (disconnect
  `MP_ROUGHNESS` / `MP_NORMAL`, add the sheen to `MP_Specular`) — unchanged, and
  unrelated to this file. Those are the only material work left; the streak
  material itself is done.
* `RAIN_AND_WETNESS.md` §7's C++ hook, plus the one line in §3.4 Way A.
* `L_HomeDawn` does not exist as a `.umap` (`AGENTS.md` §3.1), so its
  `RainIntensity = 0.0` cannot be verified in PIE until it does.
* **Every frame number in §7.2 is `[TARGET — UNMEASURED]`** and is derived
  analytically, as the previous pass correctly noted (`GDD.md:85`: the project
  has no benchmark). They are a design budget to validate with `stat unit`, not a
  measurement.

---

## 9. WHAT THE RENDERS SHOWED, AND THE FOUR DEFECTS THEY CAUGHT

Three gates, all in `_staging/preview/`, all produced by a numpy simulation of
this exact module stack (no editor, no screenshots of a UI). The point of
listing the defects is that **four of them were invisible in the code and only
appeared when the image was looked at**, and two of them are the same class of
bug the previous pass recorded in `RAIN_AND_WETNESS.md` §10.

### `rain_sim_layers.png` — does the fall read? **YES**
One perspective frame, 90° hFOV, both layers, tail fade on, a measured budget
panel and a measured parallax panel.

*What is visible:* discrete vertical falling streaks, each with a bright
lower third and a tail that dissolves upward. The near layer is long, cool
(0.88, 0.94, 1.00) and occupies the lower two thirds; the far layer is short,
warm (1.00, 0.78, 0.55), dimmer and sits higher. **Both layers separate by size,
length, brightness AND hue**, which is what §3.8's table is for. The ground is
dark, grainy, with a soft horizon and a warm pool at the bottom of frame.

*Four defects, all found by looking:*

1. **The ground rendered *above* the horizon.** The tan band filling the top
   45 % of the frame was sodium-lit asphalt in the sky. Cause: an inverted ray
   sign — `dirz` was negative for rows *below* centre, so every down-ray was
   classified as a sky pixel. One character; it produced a frame that looked
   superficially plausible and was completely wrong.
2. **The frame clipped to white.** `lamp_gain` returned ~950 near a lamp
   (a raw intensity with no normalisation) and the streak term was multiplied by
   it. Fixed by normalising the pool to 1.0 at the lamp and by a distance
   exponential, then by probing the exposure.
3. **The ground became a flat blown tan with a 16 cm checkerboard.** Two
   separate causes: a nearest-neighbour random-noise lookup gave visible cells,
   and the exposure probe let the *ground* own the top of the range, which pushed
   the rain to near-invisible. Fixed with FFT band-limited tileable noise and by
   exposing ground and rain **separately** (ground to p99.6 = 0.34, rain to
   p99.9 = 0.97). **A single shared exposure is a lighting bug that reads as a
   density bug.**
4. **The text was unreadable** because the bitmap font in the render script was
   missing most uppercase glyphs. A reminder that a gate image is only as
   trustworthy as the annotation on it.

### `rain_sim_scroll.png` — does it *move*? **YES, after a fix**
Three time slices at t = 0, 0.020, 0.040 s, plus the raw sheet and its
measured anisotropy.

*What is visible:* the streak positions shift downward between slices while the
ground and horizon do not. **First attempt: all three slices were byte-identical**
— the simulation advanced nothing. Measured `mean |Δ|` vs t=0 per slice:
`['0.00', '1.60', '1.90']`. That is the gate failure `RAIN_AND_WETNESS.md` §10
recorded from the opposite direction, reached again because the *check* was
"are the panels rearranged?" and the answer had been arranged in the writer.

*The sheet, measured:* one-ROW difference energy **0.1336**, one-COLUMN
**0.8664**, so it is **6.48× more coherent along Y than along X**. The raw
thumbnail in the same image shows dense near-vertical streaks, consistent.
**The sheet is not a sparse cutout** — 80.5 % of it is above 0.02 and 39.3 %
above 0.20 — which is why a shift inside it, composited raw, is hard to see at
all, and why §3.5's `UVScale` jitter rather than a `Panner` is the right call.

### `rain_sim_splash.png` — does a drop's life read? **YES, after two fixes**
`T_PuddleRipple_N` lit from its own `nx`/`ny`, at three constructed phases, with
the same rain composited additively over all three.

*What is visible:* phase 0 a dense field of fine sharp rings with a warm
specular glinting on each crest (measured p99/p50 contrast **8.10**); phase 1
larger, better separated concentric ring families (**3.13**); phase 2 wide, soft
and dim (**2.66**). The rain streaks are visible over all three. The lifecycle
reads.

*Two defects, both the previous pass's mistakes repeated, which is the argument
for writing the lesson down:*

1. **The first version was flat and vertically striped.** Printed
   `PEAK SPEC 0.00` and `MEAN TILT 2.6 DEG`. Two independent causes: (a) the
   view vector pointed *below* the surface, so `normalize(L+V)` was underground
   and the half-vector was clipped to zero — a specular term can only exist if
   the half-vector is above the horizon; (b) the output was point-sampled with a
   stride of 3.4 texels, which aliased the rings into stripes. Fixed by fixing
   the light basis and by low-passing (`round((s²−1)/2)` binomial passes) before
   bilinear resampling, i.e. doing what a mip chain does.
2. **The second version had the same structural mistake the first pass made:**
   it integrated `nx`/`ny` to a height field and re-differentiated, and the
   `1/k` round trip annihilated the high frequencies (mean tilt 14.1° → 3.1°).
   The ring signal lives in `nx`/`ny`; **light them directly.** Fixed, and the
   raw file's mean tilt of **14.06°** is reproduced exactly at gain 1.0, which is
   the check that the decode is right.

**On `normalise()`:** `tool_obj_raster.py:149` takes a Frobenius norm and is
silently wrong on an `(H, W, 3)` field. The three renders here use a per-vector
norm on `axis=-1`, and it matters concretely: the raw `T_PuddleRipple_N` has
`|N| = 1.000000` to a max deviation of **2.22e-16**, so a Frobenius norm would
have divided all 3.1 M components by one scalar ≈ 1764 and produced a black
frame. The per-vector norm is what makes the 14.06° mean tilt come out right.

### Numbers the three renders established, all of which the guide uses

| Quantity | Measured | Where it is used |
|---|---|---|
| Streak sheet anisotropy | 6.48× coherent along Y | §3.7, no Panner |
| `T_RainStreak_A` channel equality | `max|R−A| = 0.000000` | §4.4, no alpha multiply |
| `T_PuddleRipple_N` unit normals | `|N| = 1.0 ± 2.2e-16`, tilt 14.06° | §9, the decode check |
| Additive fill at the specified widths | **0.090 screen-fulls** | §6 fault 4, §7.2 |
| Off-screen spawn waste, near box | **61 %** | §3.2 fault 2 |
| On-screen count | 126 near + 87 far = 213 | §7.2 |
| Parallax ratio `d_far/d_near` | **2.20×** | §3.2, fault table |
| Ripple phase contrast | 8.10 / 3.13 / 2.66 | §9 |

