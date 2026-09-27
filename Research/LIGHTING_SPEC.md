# LIGHTING SPEC — Night with Grandpa, all four levels

**Lane:** Agent 6. **Owner of this file only.** **Date:** 2026-09-25. **Engine:** UE 5.8.3
(`++UE5+Release-5.8`, CL 58210709), at `C:\Users\Ignat\UE5.8\UE_5.8`.

**Companion:** `MATERIAL_SPEC.md` (same lane, same date). The emissive-eye budget in §5 here and
the eye chain in `MATERIAL_SPEC.md` §5 are one system and must be read together.


> **CITATION FRESHNESS.** Citations into \Config\DefaultEngine.ini\ and \Config\DefaultScalability.ini\ were line-verified against the files on disk at 2026-09-26 00:20. \DefaultEngine.ini\ was last written 00:13:03 by another lane, so **re-verify line numbers before applying**; cvar *names* and *values* are unaffected.

**No number in this document is invented.** Every cvar cited is verified by the method in §6, and
every figure that has never been observed carries `[TARGET — UNMEASURED]`. This lane did not launch
the editor, so **no frame was rendered and no `stat` was run** — which is precisely why §7 exists.

---

## 0. THE HEADLINE: the shadow path in the brief's question does not exist as posed

The brief asks for "the shadow path (VSM vs CSM per tier)". That question has a single answer for
every MegaLights-lit light in this project, and it is not tier-dependent.

`r.MegaLights.EnableForProject=True` — `Config/DefaultEngine.ini:96`, cvar verified live in
`UnrealEditor-Engine.dll` and `UnrealEditor-Renderer.dll`. Its ToolTip, quoted verbatim from
`Engine\Source\Runtime\Engine\Classes\Engine\RendererSettings.h:652`:

> *"When MegaLights is enabled, other direct lighting algorithms like Deferred Shading will no
> longer be used, and other shadowing methods like **Ray Traced Shadows, Distance Field Shadows and
> Shadow Maps** will no longer be used. MegaLights requires Hardware Ray Tracing, and does not
> support Directional Lights. Experimental feature."*

**"Shadow Maps" is CSM.** So:

| Light | Which path | Tier-dependent? |
|---|---|---|
| Any MegaLights-eligible point / spot light | **MegaLights** only. No CSM, no RT shadows, no DF shadows. | **No.** Same on all four tiers. |
| A DirectionalLight (default config) | non-MegaLights path | No, but see §1.1 — 5.8.3 has a switch |

> **The `r.Shadow.CSM.*` block in `Config/DefaultScalability.ini` (lines 343–348, 382–386,
> 416–420, 455–459) is therefore inert for the actual lamps.** `r.Shadow.CSM.MaxCascades`,
> `r.Shadow.MaxCSMResolution`, `r.Shadow.CSM.TransitionScale` — all verified LIVE cvars, all
> correctly tuned per tier, and **all doing nothing for the lights that exist**, because MegaLights
> lights do not allocate cascades. `[VERIFIED]` that they are live; `[PROPOSED]` that they are
> inert-in-practice, which is the one claim here that needs a frame to confirm.
>
> The one thing that is genuinely tier-dependent is the **VSM page pool**, which MegaLights uses
> for its shadow tracing: `r.Shadow.Virtual.MaxPhysicalPages` = 256 / 512 / 2048 / 4096 at
> `@0`/`@1`/`@2`/`@3` (`DefaultScalability.ini:354, 390, 430, 469`). That is the real per-tier
> shadow budget and §4.3 is built on it.

**Do not delete the CSM keys.** They are the fallback if MegaLights is ever turned off, and they are
the correct path for a DirectionalLight. Just do not tune them expecting the sodium lamps to move.

---

## 1. ⚠ MEGALIGHTS + DIRECTIONALLIGHT — the shipped ToolTip is STALE

This is the most consequential single finding in the document, and it **corrects both my brief and
`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.4.2.**

### 1.1 5.8.3 has directional-light support, behind a cvar

The ToolTip says MegaLights "does not support Directional Lights". **In 5.8.3 that is no longer
true.** `[VERIFIED]` — `Engine\Source\Runtime\Renderer\Private\MegaLights\MegaLights.cpp:238-243`:

```cpp
static TAutoConsoleVariable<int32> CVarMegaLightsDirectionalLights(
    TEXT("r.MegaLights.DirectionalLights"),
    0,
    TEXT("Whether to support directional lights."),
    ECVF_Scalability | ECVF_RenderThreadSafe
);
```

And the gate, `MegaLights.cpp:647`:

```cpp
if ((LightType != LightType_Directional || CVarMegaLightsDirectionalLights.GetValueOnRenderThread())
    && IsEnabled(ViewFamily)
    && bLightAllowsMegaLights)
```

**So: with the default `0`, a DirectionalLight is excluded from MegaLights and falls through to the
classic path. With `1`, it is handled by MegaLights.** One cvar, `ECVF_Scalability` flagged, which
means it is *designed* to be changed per quality level.

### 1.2 The catch, and the extra cvars

`MegaLights.cpp:2551-2556`:

```cpp
bool IsMissingDirectionalLightData(const FSceneViewFamily& ViewFamily)
{
    static auto LightBufferModeCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Forward.LightBuffer.Mode"));
    return CVarMegaLightsDirectionalLights.GetValueOnRenderThread() && LightBufferModeCVar->GetInt() == 0;
}
```

and the on-screen message the player/artist sees when that is true, `MegaLights.cpp:2658`:

> `"MegaLights requires r.Forward.LightBuffer.Mode > 0 when using r.MegaLights.DirectionalLights=1."`

The message and the code agree (the failure case is `Mode == 0`, so success needs `Mode > 0`).
**All three cvars are verified LIVE.** Plus two tuning knobs exist in
`Engine\Source\Runtime\Renderer\Private\MegaLights\MegaLightsSampling.cpp:7-15`:

| Cvar | Purpose (from its own help string) |
|---|---|
| `r.MegaLights.Directional.LightSampleFraction` | *"Max fraction of samples which should be used to sample directional lights. Higher values make directional lights higher quality, but reduce quality of local lights."* |
| `r.MegaLights.Directional.MinSampleClampingWeight` | directional sample clamping weight |

### 1.3 What this means for `L_HomeDawn` and `L_FactoryNight`

`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.4.2 concludes that the dawn sun "is not a MegaLights light, and
will not be lit by MegaLights", and logs the mixed path as an open `UNVERIFIED` risk. **That
conclusion is right about the default and incomplete about the options.** There are three buildable
configurations, and the choice should be made deliberately:

| Option | Config | Consequence | My recommendation |
|---|---|---|---|
| **A — as-is** | `r.MegaLights.DirectionalLights=0` | Sun on the classic path. **This is the configuration the levels spec flagged as a never-run mixed path, and it is the shipped default, so it is the *most* likely to already work.** | ✅ **Ship this first.** It is the default; a default is the lowest-risk thing to render. |
| **B — sun into MegaLights** | `r.MegaLights.DirectionalLights=1` + `r.Forward.LightBuffer.Mode>0` | One unified stochastic light path; no mixed path at all. Costs local-light sample share (`LightSampleFraction`). **Never run on this project.** | ⚠ Second choice, after A is proven. |
| **C — MegaLights off for this level** | Per-PostProcessVolume `bMegaLights = 0` | The sun and the interior lamps both go classic. Most expensive, most control. | Only if both A and B look wrong. |

> **Recommendation, and it differs from the levels spec:** render **Option A first and gate it**, and
> only then spend a run on Option B. The levels spec treats the mixed path as a risk to be
> measured; I agree it must be measured, but I would order the measurement so the *default*
> configuration is the one that gets proven, because if A works the risk evaporates and B is an
> optimisation rather than a requirement.
>
> **Named acceptance test — `AT-MEGA-DIR-1` `[TARGET — UNMEASURED]`.** On `L_HomeDawn`, one
> DirectionalLight with shadows, at sun pitch +3° (levels spec key 4), Option A, `sg.*@2`:
> 1. the sun casts a shadow, and it moves when the sun is animated;
> 2. the 7 interior lamps still light under MegaLights;
> 3. `stat GPU` shows both paths' cost; log it;
> 4. no on-screen MegaLights message (`r.MegaLights.DirectionalLights=0` should suppress it — if a
>    message appears, that alone is a fail);
> 5. a native-vision frame at the §5.4 framing. **A red on-screen message fails the gate**
>    (`GRANDPA_VISUAL_QA.md` §5.3).

**`L_TowerNight` is unaffected** — it uses only point and spot lights, which is MegaLights' ideal
case, and the levels spec already says so correctly.

---

## 2. LEVEL-BY-LEVEL

### 2.1 `L_ParkNight` — 120 m × 120 m, flat, sodium vapour, wet ground

**⚠ The map does not match the brief.** `[VERIFIED]` from `Research\.actors_raw.txt`, the actor
roster for
`/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel`:

| Actor class | Count in the roster |
|---|---|
| `PointLight` | **2** (`PointLight_1`, `PointLight_2`) — **the brief says 4** |
| `SkyAtmosphere` | 1 |
| `SkyLight` | 1 |
| `ExponentialHeightFog` | 1 |
| `StaticMeshActor` | 7 visible (`_0 _1 _4 _5 _6 _8 _9`; indices 2, 3, 7 absent) — **the brief lists 10 named meshes** |
| `DirectionalLight` | **0** — the park has **no sun** |
| `BP_Threat_C` | 1 |
| `Brush_0` | 1 (the level volume) |
| misc | `TargetPoint_0`, `BuoyancyManager_0`, `DefaultPhysicsVolume_0`, `GameplayDebuggerPlayerManager_0`, `ChaosDebugDrawActor`, … |

> **Two corrections.** (1) There are **2 point lights, not 4**. (2) **There is no
> DirectionalLight**, so there is no moon and no sun — consistent with GDD §6 *"Ночь без луны"*, and
> it means the wet ground has nothing to reflect except the two sodium lamps and the SkyLight.
> (3) The roster is **truncated** in the source file (it ends mid-token at `"...Abs`), and the 7
> visible `StaticMeshActor`s do not obviously map to the 10 named meshes in the brief. Treat the
> mesh inventory as `UNVERIFIED` and re-read it from the editor.
>
> **Consequence for the wet-ground look `[PROPOSED]`:** with 2 lamps and no sun, "wet" must come
> from the **SkyLight + SkyAtmosphere** reflection and from **Lumen reflections** of the lamps — not
> from a specular sun streak. `r.Lumen.Reflections.Allow=1` at `@1`+ is therefore the wet look, and
> at `@0` (Low) there is no Lumen reflections and no sun, so **the ground goes matte and the park
> loses its signature.** That is a real, specific Low-tier regression, and it is a *level* fix
> (add a lamp) not a material fix.

**Light specification `[PROPOSED]`:**

| Light | Type | Position | Intensity `[PROPOSED]` | Colour / temp |
|---|---|---|---|---|
| L1 | `APointLight` | over the gazebo | **3 500 lm** `[TARGET — UNMEASURED]` | sodium, `(1.00, 0.62, 0.20)` ≈ **2000 K** |
| L2 | `APointLight` | on the `SM_Path_Ring` / carousel | **2 800 lm** `[TARGET — UNMEASURED]` | sodium, `(1.00, 0.62, 0.20)` |
| Sky | `ASkyAtmosphere` | — | — | moonless: sun intensity 0, a small night-sky tint |
| Sky fill | `ASkyLight` | — | **0.02** `[PROPOSED]`, `r.SkylightIntensityMultiplier=1.0` at `@2` | deep blue-black `(0.02, 0.03, 0.06)` |
| Fog | `AExponentialHeightFog` | — | Fog Density 0.02, Height Falloff 0.2 | tinted to the sodium hue |
| Volumetrics | scene-wide | — | `r.VolumetricFog=1` at `@2`/`@3`, `=0` at `@0`/`@1` | — |

**The 6-bush hexagon and the wet ground are a lighting problem, not a mesh problem `[PROPOSED]`.**
Six `SM_Bush_*` on an exact hexagon of r = 18 m is a *lighting armature*: it exists to break up two
lamps into six shadow pockets. That only works if the lamps are at a height where the hexagon reads
in perspective — roughly 4.5–5.5 m. Below that the six shadows collapse into one ring; above it
they spread past the path. **`[TARGET — UNMEASURED]` — lamp height is the single most important
unmeasured number in this level.**

**Cvars this level depends on, all `[VERIFIED]`:**

| Cvar | Project value | Where | Source of truth |
|---|---|---|---|
| `r.MegaLights.EnableForProject` | `True` | `DefaultEngine.ini:96` | `RendererSettings.h:651` + `Engine.dll`/`Renderer.dll` |
| `r.MegaLights.DirectionalLights` | **not set → 0** | — | `MegaLights.cpp:238` + `Renderer.dll` |
| `r.MegaLights.NumSamplesPerPixel` | `2` @0/@1, `4` @2/@3 | `DefaultScalability.ini:364, 400, 440, 479` | `Renderer.dll` |
| `r.MegaLights.ScreenTraces.Quality` | `0` @0/@1, `1` @2/@3 | `DefaultScalability.ini:366, 402, 442, 481` | `Renderer.dll` |
| `r.MegaLights.Volume.GridPixelSize` | `16` @0–@2, `8` @3 | `DefaultScalability.ini:372, 408, 448, 487` | `Renderer.dll` |
| `r.MegaLights.Volume.GridSizeZ` | `64` @0–@2, `128` @3 | `DefaultScalability.ini:373, 409, 449, 488` | `Renderer.dll` |
| `r.LumenScene.DirectLighting.MaxLightsPerTile` | `4` @0–@2, `8` @3 | `DefaultScalability.ini:137, 174, 226` | `Renderer.dll` |
| `r.Lumen.FinalGatherMethod` | `1` = **ScreenProbeGather** @2/@3 | `DefaultScalability.ini:172, 219` | enum verified `Lumen.cpp:56-61` |
| `r.Lumen.HardwareRayTracing` | `True` | `DefaultEngine.ini:90` | `RendererSettings.h:619` + `Engine.dll` |
| `r.Lumen.HardwareRayTracing.LightingMode` | `0` = **SurfaceCache** | `DefaultEngine.ini:91` | enum verified `RendererSettings.h:274-282` |
| `r.Lumen.HardwareRayTracing.HitLighting.Allowed` | `0` @0–@2, `1` @3 | `DefaultScalability.ini:156, 206, 255` | `Renderer.dll` |
| `r.Lumen.ScreenTracingSource` | `1` = **AntialiasedSceneColorWithTranslucency** | `DefaultEngine.ini:94` | enum verified `RendererSettings.h:285-291` |
| `r.Lumen.TraceMeshSDFs.Allow` | `0` @0–@2, `1` @3 | `DefaultScalability.ini:182, 206, 231` | `Renderer.dll` |
| `r.LumenScene.SurfaceCache.AtlasSize` | 3072 / 3584 / 4096 | `DefaultScalability.ini:133, 173, 222` | `Renderer.dll` |
| `r.Lumen.Reflections.Allow` | `0` @0, `1` @1–@3 | `DefaultScalability.ini:287, 292, 306, 320` | `Renderer.dll` |
| `r.Shadow.Virtual.Enable` | `1` | `DefaultEngine.ini:99` | `Engine.dll` |
| `r.Shadow.Virtual.MaxPhysicalPages` | 256 / 512 / 2048 / 4096 | `DefaultScalability.ini:354, 390, 430, 469` | `VirtualShadowMapArray.cpp:174` |
| `r.VolumetricFog` | `0` @0/@1, `1` @2/@3 | `DefaultScalability.ini:351, 387, 424, 463` | `Renderer.dll` |
| `r.VolumetricFog.GridPixelSize` | `16` @0–@2, `8` @3 | `DefaultScalability.ini:425, 464` | `Renderer.dll` |
| `r.VolumetricFog.GridSizeZ` | `64` @0–@2, `128` @3 | `DefaultScalability.ini:426, 465` | `Renderer.dll` |
| `r.SupportSkyAtmosphereAffectsHeightFog` | `True` | `DefaultEngine.ini:167` | `Engine.dll` + `Renderer.dll` |
| `r.SupportExpFogMatchesVolumetricFog` | `True` | `DefaultEngine.ini:168` | `Engine.dll` + `RenderCore.dll` |
| `r.VertexFoggingForOpaque` | `True` | `DefaultEngine.ini:115` | `Engine.dll` + `RenderCore.dll` |
| `r.SkyAtmosphere.FastSkyLUT` | `1` all tiers | `DefaultScalability.ini:783, 801, 838, 876` | `Renderer.dll` |
| `r.MinScreenRadiusForLights` | `0.030000` | `DefaultEngine.ini:53` | `Renderer.dll` |

**`r.MinScreenRadiusForLights=0.03` deserves a note.** It culls a local light when its screen radius
falls below 3 % of the viewport. **That is a deliberate cull and it is correct** — but it means the
two sodium lamps will *pop out* at a specific distance, and that pop is a gate item:
`[PROPOSED]` raise to `0.05` if the park lamps visibly pop during a chase, since 2 lamps is not a
performance problem.

---

### 2.2 `L_FactoryNight` — interior, industrial, the daylight-shaft risk

**State `[VERIFIED]`:** `Content\GrandpaNight\Maps\L_FactoryNight.umap`, **75,180 B**, dated
**2026-09-13 08:39:05** — the oldest map in the project, predating every render in
`Research\grandpa_*` and `Art\WIP\jaw5_*`. Its actor roster has never been extracted. Treat its
contents as unknown. `[UNVERIFIED]`

**Light specification `[PROPOSED]`:**

| Light | Type | Note |
|---|---|---|
| Interior work lamps | `APointLight` × 4–6 | sodium orange, per the GDD palette |
| **Daylight shafts** | `ADirectionalLight` + holes in the roof | **⚠ see below — this is `AT-FACTORY-DIR-1`** |
| Sky | `ASkyAtmosphere` + `ASkyLight` | overcast, cold — the contrast against sodium is the level's idea |
| Fog | `AExponentialHeightFog` + `r.VolumetricFog` | interior haze so the shafts read |

**The shafts: a named acceptance test, because of §1.**

A factory lit by daylight through roof holes is *literally* the MegaLights-does-not-support-
Directional-Lights case from the brief. §1 established that 5.8.3 **can** do it. So the honest
status is: **the configuration is buildable, and has never been run on this project.**

> **Named acceptance test — `AT-FACTORY-DIR-1` `[TARGET — UNMEASURED]`.** A DirectionalLight, sun
> pitch ~35° (a midday shaft), over a 40 m × 30 m interior with 3 real holes cut in the roof.
> 1. **The shafts are visible volumetrically** — `r.VolumetricFog=1` @2, and the shaft is defined
>    by the hole, not by a fake cone mesh.
> 2. **The hole edges are sharp**, i.e. the DirectionalLight casts through real geometry. Requires
>    VSM (`r.Shadow.Virtual.Enable=1`) and the `AT-FACTORY-GRATE-1` grating behaviour from §2.3.
> 3. **No light leak through the roof.** Tune with `r.Shadow.Virtual.NormalBias` (verified live,
>    `Renderer.dll`) and `r.Shadow.Virtual.PageDilationBorderSize{Directional,Local}` (both
>    verified live). **Not** with `r.Shadow.Virtual.ShadowResolutionScale` or
>    `r.Shadow.Virtual.PremiumVsMainLight` — **both of those names were tested and do not exist**
>    (§6.3). This is exactly the plausible-name trap this lane exists to catch.
> 4. Option A (§1.3) only. If it fails, fall back to a `ASpotLight` per shaft aimed down, which is
>    a MegaLights-eligible light type and cannot fail. `[PROPOSED]` **The spot fallback is strictly
>    safer and I would not be upset if the level shipped on it** — three spot lights cost nothing
>    under MegaLights and a spot aimed down a shaft gives a *better* hard-edged shaft than a
>    directional does, because a spot cone can be matched to the hole.

**Cvars this level adds:** the same §2.1 set, plus volumetric fog, which an interior needs far more
than the park does.

### 2.3 `L_TowerNight` — vertical, 7 zones, one sodium lamp at the base

**State `[VERIFIED]`:** `L_TowerNight.umap` **does not exist** in `Content\`. Per `AGENTS.md` §3.1
this is one of the two missing levels. The spec below is built on
`LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.2/§2.4, which is `[PROPOSED]` throughout.

**The light budget from the levels spec §2.4.1, carried forward:**

| Light | Type | Zones | Count |
|---|---|---|---|
| Work lamp (sodium) | `APointLight` | Z0 (1), Z2 (1), Z3 (2), Z4 (2), Z6 lamp room (1) | **7** |
| Caged inspection lamp, flickering | `APointLight` + Sequencer/Blueprint intensity track | Z2, Z3 | (among the 7) |
| **Grated deck lamp** | `ASpotLight` aimed **down through** the grating | Z5 | **1** |
| Rain specular | `ASpotLight` / player flashlight | Z6 | 1 |
| Sky | `ASkyAtmosphere` + `ASkyLight` | Z6, Z7 | 1 + 1 |
| Fog | `AExponentialHeightFog` | whole | 1 |

**The signature beat, and its hard precondition.**

> **The backlight-through-grating shot is impossible unless the grating has real holes.** The levels
> spec says it plainly and it is right: *"If grating is faked, this entire effect dies and the level
> loses its best image."* A grating modelled as an opaque plane with a normal map produces a
> continuous shadow, not stripes. **The grating must be real thin-solid geometry with real holes**
> (per `megascans_asset_list.md` §8.1), and the Z5 spot must be aimed **down through** it with
> enough bias that the light does not leak around the hole edges.

**The three cvars that decide whether the stripes are clean `[VERIFIED]`:**

| Cvar | Why it is here |
|---|---|
| `r.Shadow.Virtual.NormalBias` | The primary anti-leak control for thin geometry. A 5 mm grating with a fat normal bias will self-shadow and go black; too little and the hole edges leak. **This is the tuning knob.** `Renderer.dll` |
| `r.Shadow.Virtual.SubsurfaceShadowMinSourceAngle` | Directly named for thin/translucent shadow casters. Verify it does something for thin solid before relying on it. `Renderer.dll` |
| `r.Shadow.Virtual.PageDilationBorderSizeLocal` | Page-border dilation is what stops a light leaking at a VSM page boundary — the classic "shadow disappears at the edge of the screen" artefact. `Renderer.dll` |

**Named acceptance test — `AT-FACTORY-GRATE-1` (a.k.a. the Z5 shot) `[TARGET — UNMEASURED]`:**
1. Individual stripes are **resolvable and separated by true black**, not a soft grey wash.
2. Stripes are visible **from below only**; from above the lamp reads as a pool on the deck.
3. **No leak** at the hole rims, and no leak at the VSM page boundary as the camera moves.
4. Stripes survive at `sg.ShadowQuality` @2 **and** @0 (at @0, `r.Shadow.Virtual.MaxPhysicalPages`
   drops 2048 → 256 and `r.Shadow.Virtual.SMRT.RayCountLocal=0`, so the stripe edges will be the
   first thing to degrade — **confirm the stripes still read on the Low tier, or the level's best
   image is a 3-of-5-tier image**).
5. Native-vision frame at the `GRANDPA_VISUAL_QA.md` §5.4 framing, no on-screen error.

**No DirectionalLight in this level** — the roof is `ASkyAtmosphere` + `ASkyLight` only, per GDD §6
*"Ночь без луны"*. **This is the one level completely unaffected by §1, and it is the level the
`AT-MEGA-DIR-1` risk should be tested on first**, because if MegaLights is broken for directional
lights this level will still render correctly and the rest of the project has a working reference.
`[PROPOSED]`

### 2.4 `L_HomeDawn` — domestic interior, dawn finale, DirectionalLight

**State `[VERIFIED]`:** `L_HomeDawn.umap` **does not exist**. Spec is
`LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.4, `[PROPOSED]` throughout.

**⚠ The dawn palette is not in the GDD.** The levels spec §3.4.1 is right and I adopt its finding
rather than re-deriving it: GDD §6 (`GDD.md:88`) describes only the night — *"Ночь без луны.
Единственные цвета: натриевые окна (оранж) и аварийка киоска (красный)… Дед всегда сначак звук,
потом силуэт, потом лицо. Никогда наоборот."* **Nothing describes a dawn level.** The palette is
inferred from GDD §10 and `megascans_asset_list.md` §6.

**Light specification, adopting the levels spec §3.4.3 `[PROPOSED]`:**

| Game hour | 0 | 2 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| Sequencer key | 0 | 1 | 2 | 4 | 5 |
| Sun pitch | — | — | **−8°** | **−2°** | **+8°** |
| `L_Skylight` intensity | 0.02 | 0.05 | 0.35 | 0.8 | 1.6 |
| `L_Skylight` colour | `(0.02,0.03,0.06)` | `(0.08,0.10,0.16)` | `(0.35,0.42,0.60)` | `(0.85,0.72,0.58)` | `(1.0,0.86,0.70)` |
| Sun colour | — | — | `(0.6,0.65,0.8)` | `(1.0,0.80,0.60)` | `(1.0,0.90,0.78)` |
| `ExponentialHeightFog` | 0.02 | 0.01 | **0.0** | **0.0** | **0.0** |
| Vestibule lamp | **on** | on | on | fading | **off** |

**Keep the levels spec's two structural points, both of which I agree with:**

1. **`phase 4 has NO fog`**, and *"Do not try to get dawn by re-grading a night setup."* A separate
   Post Process Volume blended by Sequencer, **not** a night volume pushed warm.
2. **The vestibule lamp is the last light off.** *"The house going dark is the moment the player
   realises the night is over"* — narrative work done by a light cue, which is free.

**Plus one the levels spec does not make, and it matters for this lane `[PROPOSED]`:**
**This is the one level where the emissive eyes must be re-tuned, and the re-tune is downward.**
At sun pitch +8° with `L_Skylight` at 1.6 and no fog, the face is lit by an ambient level it never
sees in the other three levels. `EyeEmissive=8.0` was chosen against a 0.056-albedo face in a
sodium-lit park; under a full dawn skylight the same 8.0 may be invisible, or — worse — the whole
face may wash out and the eyes stop being the brightest thing, which is the one thing
`MATERIAL_SPEC.md` §2.4 says must never happen. `[TARGET — UNMEASURED]`
**Gate `AT-HOME-EYES-1`:** at Sequencer key 5, measure eyes vs face vs cloth luminance
(`MATERIAL_SPEC.md` criterion F4-6) and confirm the eyes still lead. If not, the fix is
`EyeEmissive` in a Sequencer track — **not** darkening the face, because the face albedo is now
load-bearing for the peephole scene earlier in the same level.

---

---

## 3. THE EMISSIVE BUDGET — why this is the spine of the whole spec

**The art direction, stated once:** the emissive eyes are the **only** bright thing on the
character. Everything else — face, metal, cloth — is dark, and the two eyes are the read.

This is not a taste note. It is an **optical budget**, and it is the one constraint that couples
`MATERIAL_SPEC.md` and this document.

### 3.1 The measured baseline `[VERIFIED]`

| Quantity | Value | Source |
|---|---|---|
| Face albedo, before darkening | **0.3323** mean linear luminance, whole image | measured, `MATERIAL_SPEC.md` §2.3 |
| Face albedo, before darkening, skin only | **0.3290** | same |
| Face albedo **target** | **0.056** | art direction |
| `FaceDarken` that achieves it | **0.170** (not the briefed 0.070) | `MATERIAL_SPEC.md` §2.3 |
| Cloth albedo | 0.035 / 0.033 / 0.040 | as specified |
| Metal albedo, current Blender value | 0.72 / 0.74 / 0.76 | `v43` scene |
| Metal albedo, proposed | **0.16 / 0.165 / 0.175** | `MATERIAL_SPEC.md` §3.4 |
| `EyeEmissive` | **8.0**, effective **6.4 – 9.6** | `MATERIAL_SPEC.md` §5.7 |
| v40-era ratio, face : cloth | 0.80 : 0.035 = **23 : 1** | `GRANDPA_VISUAL_QA.md` §2 defect 3 |
| v43 ratio, face : cloth | 0.056 : 0.035 = **1.6 : 1** | computed |

> **The face and the cloth are now within a factor of 1.6 of each other.** That is the correct
> relationship for this character — both are near-black fabric/skin, and both are separated by
> *specular and sheen*, not by diffuse value. The earlier 23 : 1 was the bug.
>
> **The consequence is that the eyes no longer win by default.** At 8.0 emissive against 0.056
> albedo the ratio is ~143 : 1 and the eyes dominate, which is what we want. But **the margin is
> carried entirely by `EyeEmissive`, not by the surrounding albedos.** If `EyeEmissive` drifts, or
> if a light level rises, the eyes stop leading. That is why `MATERIAL_SPEC.md` F4-6 and M3-6 are
> hard gates and not nice-to-haves.

### 3.2 The emissive items in the project, and their budget

| Emitter | Where | Value | Note |
|---|---|---|---|
| **Grandpa's eyes** | `GN_Face` emissive | `EyeEmissive = 8.0` × Flicker 0.8–1.2 | the only emissive on the character |
| Sodium lamp bulbs | the lamp geometry | `[PROPOSED]` emissive 3–8, **visible geometry only** | the light itself is an `APointLight`; the bulb is set dressing |
| Kiosk emergency red | per GDD §6 | `[PROPOSED]` emissive 2–4 | the second GDD colour |
| Carousel bulbs | `SM_Carousel` | `[PROPOSED]` emissive 2–5, **at most 6 instances lit** | a carousel with 24 lit bulbs is a light-box, not a prop |

**Rules for the budget `[PROPOSED]`:**

1. **The eye emissive is the only one allowed to bloom.** Bloom threshold is a per-PostProcessVolume
   scalar, not a cvar (`r.Bloom.Threshold` **does not exist** — §6.3). Set the threshold above the
   lamp bulbs' rendered value and below the eyes'. That is the mechanism that makes the eyes the
   first and only thing to glow.
2. **Lamp bulbs get no bloom at Low.** `r.BloomQuality=4` at `@0`/`@1` and `5` at `@2`/`@3`
   (`DefaultScalability.ini:639, 661, 695, 729`). Bloom is the cheapest thing to lose and it is
   carrying the art direction, so **it is the last thing to cut, not the first.** If the Low tier
   must cut something, cut `r.LensFlareQuality` (`0` at `@0`/`@1`, `2` at `@2`/`@3` —
   `DefaultScalability.ini:636, 658, 692, 726`) first.
3. **No emissive on the metal or the cloth.** Verified: `GN_Metal` and `GN_Cloth` are 1-node
   placeholders with no emissive at all (`MATERIAL_SPEC.md` §0.1). **Keep it that way.** If either
   material grows an emissive input, the eye budget is broken.

### 3.3 Why small bright emissives are NOT a Lumen noise risk here — verified and deliberate

Two small bright emissives under a stochastic direct-lighting solver is the classic noise source.
**This project has already selected the mitigation.** `r.Lumen.ScreenTracingSource=1`
(`DefaultEngine.ini:94`) = `ELumenScreenTracingSource::AntialiasedSceneColorWithTranslucency`, and
the enum's own comment (`RendererSettings.h:289-290`) says:

> *"Lumen screen traces will sample the previous frame's **anti-aliased** Scene Color (TSR output).
> This contains translucency and is **prefiltered, reducing Lumen's noise from small emissive
> elements**."*

The alternative, `SceneColor` (0), is documented in the same place as *"can increase Lumen's noise
from small emissive elements"*. **The project is on the right setting and the reason should be
written down**, because the natural instinct when an emissive fizzes is to blame the emissive.

Corollary, and it is the reason the flicker gate exists: **if the eyes are ever moved to a different
Lumen setting, the E4 series must be re-gated.** The 12-frame flicker series
(`MATERIAL_SPEC.md` E4-1…4) is the test.

---

## 4. SHADOW PATH, PER TIER — the real answer

### 4.1 The one-paragraph version

`r.MegaLights.EnableForProject=True` removes CSM, ray-traced shadows and distance-field shadows
from the direct-lighting path (§0). Every lamp in `L_ParkNight` and `L_TowerNight`, and the
interior lamps in `L_FactoryNight` and `L_HomeDawn`, therefore use **MegaLights with VSM**, on
every tier. **The per-tier shadow budget is the VSM page pool, not the cascade count.**

### 4.2 The per-tier table

| | **Low `@0`** | **Medium `@1`** | **REFERENCE `@2`** | **High `@3`** | **Ultra `@3`+Cine** |
|---|---|---|---|---|---|
| Tier GPU | GTX 1080-class | RTX 4060 | **RTX 3070 (dev box)** | RTX 5070 | RTX 5080 |
| Direct lighting | **MegaLights** | **MegaLights** | **MegaLights** | **MegaLights** | **MegaLights** |
| Cascades (CSM) | **inert for lamps** | inert | inert | inert | inert |
| **`r.Shadow.Virtual.MaxPhysicalPages`** | **256** | **512** | **2048** | **4096** | 4096 |
| `r.Shadow.Virtual.ResolutionLodBiasLocal` | `1.0` | `1.0` | `0.0` | `0.0` | `0.0` |
| `…ResolutionLodBiasDirectional` | `0.0` | `0.0` | `0.0` | `−1.5` | `−1.5` |
| `r.Shadow.Virtual.SMRT.RayCountLocal` | **`0`** | `4` | `4` | `8` | 8 |
| `r.Shadow.Virtual.SMRT.RayCountDirectional` | **`0`** | `4` | `8` | `8` | 8 |
| `r.MegaLights.NumSamplesPerPixel` | `2` | `2` | `4` | `4` | 4 |
| `r.MegaLights.ScreenTraces.Quality` | `0` | `0` | `1` | `1` | 1 |
| `r.LumenScene.DirectLighting.MaxLightsPerTile` | `4` | `4` | `4` | `8` | 8 |
| Lumen reflections | **off** | on, `DownsampleFactor=2` | on, `2` | on, `1` | on, `1` |
| Volumetric fog | **off** | **off** | on, grid 16×64 | on, grid 8×128 | on |
| Distance field shadows *(set but superseded by MegaLights)* | `0` | `0` | `1` | `1` | `1` |
| Texture pool | 400 MB | 700 MB | **800 MB** | 1000 MB, uncapped | 1000 MB |
| Foliage density | `0.2` | `0.4` | `0.8` | `1.0` | `1.0` |
| Anisotropic materials | `0` | `0` | `1` | `1` | `1` |
| Bloom quality | `4` | `4` | `5` | `5` | `5` |
| **Wet-ground look survives?** | ❌ **no** | 🟡 partly | ✅ **yes** | ✅ yes | ✅ yes |

All values `[VERIFIED]` against `Config/DefaultScalability.ini` with the line numbers in §2.1's
table pattern. Source: that file, plus the cvar verification in §6.

**Three rows in that table matter more than the rest:**

1. **`r.Shadow.Virtual.SMRT.RayCountLocal = 0` at `@0`.** Soft shadows from local lights are off
   entirely on the Low tier. The six-bush hexagon in `L_ParkNight` and the deck striping in
   `L_TowerNight` will both be **hard-edged** on Low. That is a legitimate look, but it is a
   *different* look, and the `AT-FACTORY-GRATE-1` gate must judge the Low tier separately (§2.3).
2. **Lumen reflections off at `@0`, and `L_ParkNight` has no sun** (§2.1). So on Low the park has
   *no* specular reflection source at all except the two sodium lamps' direct specular. **The wet
   ground goes matte.** This is the single biggest per-tier visual regression in the project and it
   is not currently documented anywhere. `[PROPOSED]` Fix at the level, not the material: add a
   third point light aimed at the path on `@0`, or accept it.
3. **Volumetric fog off at `@0` and `@1`.** Every signature image in this game is a *volumetric*
   image — light shafts in the factory, sodium cones in the park, stripes through the tower grating.
   **The Low and Medium tiers cannot render any of them.** This is a much bigger deal than the
   frame-rate cost it saves, and it should be an explicit product decision rather than an accident
   of the shipped scalability file.

### 4.3 Measuring the shadow budget — the three cvars that do it `[VERIFIED]`

| Cvar | What it gives you |
|---|---|
| `r.Shadow.Virtual.ShowStats` | `1` draws the VSM statistics overlay |
| `r.Shadow.Virtual.AccumulateStats` | accumulates over frames instead of per-frame — **this is the one you want for a soak** |
| `r.Shadow.Virtual.Stats.Visible` / `.Sections` | which panels are drawn |

`r.Shadow.Virtual.MaxPhysicalPages` is the ceiling; `ShowStats` tells you the **peak** and the
**resident** count, and the gap between them is the thrash signal. `[TARGET — UNMEASURED]` — the
thresholds are in §7.

**`r.Shadow.Virtual.Cache.DeformableMeshesInvalidate` (verified live) is the one to watch on this
project specifically.** Grandpa is a skeletal mesh, so his VSM pages invalidate on deformation.
A park where the player is being chased by a 24-bone character while standing in two sodium lamps'
VSM frustums is the project's most likely shadow-page thrash scenario, and no one has ever watched
`ShowStats` during it. §7 makes that a named test.

---

---

## 5. KEEPING BLACKS BLACK UNDER LUMEN + BLOOM

**The problem, stated precisely.** This is a night game. The palette is warm amber against deep
blue-black. The antagonist is 0.056 albedo. The scene has volumetric fog, Lumen screen-probe gather,
MegaLights, bloom, and a TSR tonemapper. Every one of those is a mechanism that lifts black.

**There are exactly three mechanisms that lift black, and each has exactly one correct fix.**

### 5.1 Mechanism 1 — exposure. Fix the *range*, not the bias.

| Cvar | Project value | Source | Note |
|---|---|---|---|
| `r.DefaultFeature.AutoExposure.Method` | **`0`** | `DefaultEngine.ini:130` | enum `EAutoExposureMethodUI` (`RendererSettings.h:144-155`): **`0 = AEM_Histogram`**, `1 = AEM_Basic`, `2 = AEM_Manual`. **Histogram is the correct choice here** and the project is on it. It is the physically-correct 64-bin method; `AEM_Basic` downsamples to a single value and is visibly worse under a single dominant light. |
| `r.DefaultFeature.AutoExposure.Bias` | `1.000000` | `DefaultEngine.ini:131` | ⚠ **see below** |
| `r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange` | `False` | `DefaultEngine.ini:132` | ⚠ **⚠ DEPRECATED AND FORCED — see below** |
| `r.EyeAdaptationQuality` | `2` at all tiers | `DefaultScalability.ini:638, 660, 694, 728` | |

> **⚠⚠ `r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=False` is a no-op, and it is
> marked deprecated in the engine itself.** `RendererSettings.h:829-832`:
>
> ```cpp
> UE_DEPRECATED(4.26, "Extend Default Luminance Range is deprecated, and is forced to ON at all times in new projects.")
> UPROPERTY(config, EditAnywhere, Category = DefaultSettings, meta = (
>     ConsoleVariable = "r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange", ...
> ```
>
> **The cvar is verified LIVE** (it is in `UnrealEditor-Engine.dll` and
> `UnrealEditor-DetailCustomizations.dll`), so it will not log a "dummy variable" warning — **it will
> look like it worked.** But Epic's own deprecation note says the range is forced ON for new
> projects, so writing `False` is either ignored or fighting the engine's default.
>
> **What this means practically, and it is the single most useful line in this section:** the
> exposure MinBrightness/MaxBrightness range in **EV100** is available regardless, because the range
> is extended. **`r.DefaultFeature.AutoExposure.MinBrightness` and `.MaxBrightness` do not exist as
> cvars** (§6.3) — they are **`APostProcessVolume` → Exposure → Min/Max Brightness** properties. So
> the actual control for "how black do the blacks go" is a **Post Process Volume**, not a cvar, and
> nobody should go looking for a cvar. `[PROPOSED]` Set **Min Brightness ≈ −2.0 EV100** on a
> level-bounding PPV and confirm the park's unlit ground actually reaches near-black.
>
> `r.DefaultFeature.AutoExposure.Bias = 1.0` is the shipped default and is correct — **Bias is not
> the knob for this.** Bias shifts exposure globally and will grey out the sodium lamps along with
> everything else.

### 5.2 Mechanism 2 — bloom. Fix the *threshold*, and the threshold is not a cvar.

| Cvar | Project value | Source |
|---|---|---|
| `r.DefaultFeature.Bloom` | `True` | `DefaultEngine.ini:126` |
| `r.BloomQuality` | `4` @0/@1, `5` @2/@3 | `DefaultScalability.ini:639, 661, 695, 729` |
| `r.Bloom.ScreenPercentage` | `25.000` @0/@1, `50.000` @2/@3 | `DefaultScalability.ini:640, 662, 696, 730` |
| `r.Bloom.Threshold` | **DOES NOT EXIST** | **rejected — §6.3** |

> **`r.Bloom.Threshold` and `r.Bloom.Intensity` are not cvars in UE 5.8.** Both were tested against
> engine source, all 548 editor DLLs in both encodings, and every engine `.ini` — absent. **They are
> `APostProcessVolume` → Bloom → Threshold / Intensity properties.** A config line setting either one
> would be a sixth dead cvar, in a project that already has one. `[VERIFIED REJECT]`
>
> **This is the whole "blacks stay black" mechanism for bloom:** set the PPV Bloom Threshold above
> the darkest value you want to stay black. With a 0.056-albedo face and a night park, that
> threshold will be low and will pick up a lot. `[PROPOSED]` **Threshold 1.2, Intensity 0.9** as a
> starting pair `[TARGET — UNMEASURED]`, then gate: *is the only thing glowing the eyes?*
>
> `r.Bloom.ScreenPercentage=25` at `@0`/`@1` is Agent 2's deliberate 2× reduction for the 8 GB
> 4060 (`DefaultScalability.ini:653, 662`). **That halves bloom resolution, which on a 25 %
> downsample softens the eye glow's edge.** It is the right call for VRAM and it is a real
> perceptual cost. Note it and move on; do not re-litigate it here.

### 5.3 Mechanism 3 — Lumen's indirect floor. Accept it, and shape it.

Lumen's screen-probe gather will put a floor under black surfaces. There is no cvar that turns that
off without turning Lumen off.

**The lever that exists: `r.Lumen.FinalGatherMethod`.** Enum verified from `Lumen.cpp:55-61`:
- `0` = **Irradiance Field Gather** — *"places World Space Radiance Cache probes around pixels,
  pre-calculates their irradiance, and interpolates to pixels with probe occlusion. **Faster but
  lower quality GI**."*
- `1` = **Screen Probe Gather** — *"traces from Screen Probes placed on pixels… **Higher quality
  GI**."*

Project: `1` at `@2`/`@3` (REFERENCE and up), `0` at `@0`/`@1`. That is the right ladder.

> **`[PROPOSED]` This is the correct place to spend a Low-tier decision, and the trade is explicit:
> `r.Lumen.FinalGatherMethod=0` at Low gives a *darker, flatter, less noisy* image than SPG — which
> suits a no-RT floor. Keep it. Do not "fix" Low by raising Lumen quality; the floor is the point
> of a night game and Low is where the floor is most affordable.**

Also relevant and already correct: `r.Lumen.HardwareRayTracing.LightingMode = 0` = **SurfaceCache**
(`DefaultEngine.ini:91`; enum `RendererSettings.h:274-282` where `0 = SurfaceCache`,
`1 = HitLighting`, `2 = HitLightingForReflections`). The enum's own comment for SurfaceCache: *"This
method gives the best GI and reflection performance, but quality will be limited by how well surface
cache represents given scene."* On an 8 GB card, **SurfaceCache is the correct trade** and the
project is on it. Do not raise it to `1` to "fix" indirect lighting quality — that is the most
expensive single switch in the renderer.

### 5.4 The net recipe `[PROPOSED]`, and the one gate that tests all of it

| # | Action | Where |
|---|---|---|
| 1 | Confirm `r.DefaultFeature.AutoExposure.Method=0` (Histogram) | already set — `DefaultEngine.ini:130` |
| 2 | **Ignore** `ExtendDefaultLuminanceRange` (deprecated, forced ON) | `DefaultEngine.ini:132` — leave it, it is not doing what it looks like it is doing |
| 3 | Leave `AutoExposure.Bias = 1.0` | `DefaultEngine.ini:131` |
| 4 | Add a level-bounding PPV, **Min Brightness ≈ −2.0 EV100** | the real "blacks black" control |
| 5 | Add a level-bounding PPV, **Bloom Threshold 1.2 / Intensity 0.9** | the real "only the eyes bloom" control |
| 6 | Leave `Lumen.FinalGatherMethod=0` at Low, `1` at Reference+ | `DefaultScalability.ini:132, 172, 219` |
| 7 | Leave `Lumen.HardwareRayTracing.LightingMode=0` | `DefaultEngine.ini:91` |
| 8 | Leave `r.VolumetricFog` **on** at Reference+ | the fog is what makes black *readable* by separating it from more black |

> **The philosophical point, and it is the last thing in this document that is not a number:** step 8
> is counter-intuitive and it is the most important. **Volumetric fog is not what lifts blacks; it
> is what makes them legible.** A flat black frame and a black frame with a sodium cone in it are
> the same amount of black — but only the second one is a horror image. If the Low and Medium tiers
> turn `r.VolumetricFog` off (§4.2), they do not get "faster", they get **visually empty**, and
> that is a worse trade than the frame rate it buys.

**The gate — `AT-BLACK-1` `[TARGET — UNMEASURED]`:** one frame per level at the
`GRANDPA_VISUAL_QA.md` §5.4 framing, three-quarter front, no on-screen error. Measure, in the
rendered frame:
1. mean luminance of an unlit ground patch — **target ≤ 0.02**;
2. the sodium lamp pool — **target 0.25–0.60**;
3. **the eyes — target > 5× the face mean**;
4. the ratio (3) : (2) — the eyes may be brighter than the lamp, or not; **either is acceptable, but
   the eyes must never be dimmer**;
5. a native-vision verdict on *"does this read as night, and is the only thing glowing the eyes?"*

---

## 6. cvar VERIFICATION — method, tally, and the rejections

### 6.1 The method, and a correction to the method the ledger calls "validated"

Four independent sources, checked in order:

| # | Source | What it proves |
|---|---|---|
| 1 | `Engine\Source\**\*.cpp` / `*.h` — the `TEXT("r.…")` argument of a `TAutoConsoleVariable`, or a `UPROPERTY meta=(ConsoleVariable="…")` | **the definition site.** Cites `path:line`. |
| 2 | `Engine\Config\**\*.ini` | a shipped default exists |
| 3 | `Engine\Binaries\Win64\UnrealEditor-*.dll` — **UTF-16LE** literal | it survived compilation into the 5.8.3 editor on this machine |
| 4 | `E:\GNight\Plugins\*\Binaries\Win64\UnrealEditor-*.dll` | same, for the DLSS / Streamline / NIS plugins |

> **⚠ METHOD CORRECTION, and it matters.** `CLAIMS_LEDGER.md` row 7 describes scanning editor DLLs
> for the cvar string as a *"validated method"*. **A pure-ASCII byte scan produces false negatives**,
> because UE's `TEXT()` macro is `L"…"` on Windows, so a cvar literal lands in the compiled binary
> as **UTF-16LE**. Proof: a pure-ASCII scan of `UnrealEditor-Renderer.dll` (36,254,648 B) returns
> index **−1** for `r.Shadow.Virtual.Enable`, a cvar that unquestionably exists; the same scan
> decoded as UTF-16LE returns a hit in `UnrealEditor-Engine.dll`.
>
> **This scanner does both encodings.** It also runs **three positive controls**
> (`r.Shadow.Virtual.Enable`, `r.RayTracing.Enable`, `r.Lumen.HardwareRayTracing`) on every
> invocation, so a zero row can never be an empty search path. Scope: **573 DLL targets, 0.7 GB,
> ~3 s per batch**; engine source index **41,752 files → 4,285 distinct cvar names**.

The ledger's *conclusion* on row 7 (OMM absent) survives my stronger method — see §6.3.

### 6.2 Tally

| | Count |
|---|---|
| **cvars explicitly checked for this document** (distinct names) | **177** |
| …**verified LIVE** (found in source and/or a compiled DLL) | **130** |
| …**rejected as non-existent** (absent from all four sources) | **47** |
| Positive controls per run | 3 (all LIVE, both methods) |
| **Project config keys audited** — every `r.*`/`sg.*`/`fx.*`/`foliage.*`/`grass.*`/`pcg.*` key across all five `Config\Default*.ini` | **362** |
| …of those, found to be **dead** | **1** |
| Distinct cvar names indexed in engine source | **4,285** (from 41,752 `.h`/`.cpp` files) |
| DLL corpus | **573** targets, 0.7 GB, ~16 s per full 177-needle pass |
| Full ledger | `C:\Users\Ignat\AppData\Local\Temp\opencode\cvar_verdicts.csv` |
| Scanner | `C:\Users\Ignat\AppData\Local\Temp\opencode\verify_cvars.ps1` |

**The rejection rate is 47 of 177 = 27 %.** One name in four that looks like a cvar in this
domain is not one. That ratio is the argument for this lane existing.

### 6.3 ⚠ THE DEAD CVAR — one, and it is still in the project

> **`r.Shadow.Virtual.ResolutionLevel` does not exist.**
>
> - `Config\DefaultEngine.ini:262`, in `[SystemSettings]`, reads `r.Shadow.Virtual.ResolutionLevel=2`.
> - Absent from **all 4,285** cvar names in engine source, from every engine `.ini`, and from all
>   573 editor + plugin DLLs in **both** UTF-16LE and ASCII.
> - **It is the same name the brief listed among the five historical dead cvars, and it is the only
>   one of the five that is still in the config.**
>
> **It is a live silent no-op.** The boot log will not warn, because the cvar does exist as a *dummy*
> — the `r.Shadow.Virtual.Resolution*` family that *does* exist is
> `ResolutionLodBias{Directional,Local}[Moving]` (`DefaultScalability.ini:355-358, 391-394, 431-434,
> 470-473`) plus the clipmap levels. **The line at `DefaultEngine.ini:262` should be deleted** by the
> applying lane. This lane does not edit `Config\`.
>
> The other four historical dead cvars are now accounted for: `r.NGX.DLSSAA.Mode` and
> `r.Streamline.DLSSRR.Enable` were **already removed** from the config and replaced with the real
> `r.NGX.DLSS.Preset` / `r.NGX.DLSSRR.Preset` (both now **verified LIVE** in
> `UnrealEditor-DLSS.dll`), and the DLSS plugin is installed at `E:\GNight\Plugins\`
> (9 plugins, present in the `.uproject`), so the whole `r.NGX.*` / `r.NIS.*` / `r.Streamline.*`
> family is now live rather than inert.

### 6.4 All 47 rejections - every one a trap avoided

**Group 1 - PostProcessVolume properties masquerading as cvars (17).** The largest single
category. All are real *settings* with no console variable.

| Rejected name | Use instead |
|---|---|
| `r.Bloom.Threshold` | `APostProcessVolume` - Bloom - **Threshold** |
| `r.Bloom.Intensity` | `APostProcessVolume` - Bloom - **Intensity** |
| `r.DefaultFeature.AutoExposure.MinBrightness` | `APostProcessVolume` - Exposure - **Min Brightness** (EV100) |
| `r.DefaultFeature.AutoExposure.MaxBrightness` | `APostProcessVolume` - Exposure - **Max Brightness** (EV100) |
| `r.DefaultFeature.AutoExposure.StaticBrightness` | `r.DefaultFeature.AutoExposure.Method = 2` (`AEM_Manual`) - verified enum |
| `r.PostProcess.Tonemapper.Sharpen` | `APostProcessVolume` - Tonemapper - **Sharpen** |
| `r.LightShaftExposureScale` | PPV LightShaft - **Exposure Scale** |
| `r.LightShaftMaxOpacity` | PPV LightShaft - **Max Opacity** |
| `r.LightShaftSamples` | `r.LightShaftQuality` (verified) + PPV LightShaft - **Samples** |
| `r.VolumetricFog.Absorption` | PPV VolumetricFog - **Absorption** |
| `r.VolumetricFog.Scattering` | PPV VolumetricFog - **Scattering** |
| `r.VolumetricFog.StartDistance` | PPV VolumetricFog - **Start Distance** |
| `r.VolumetricFog.VolumeInjectionFactor` | PPV VolumetricFog - **Volume Injection Factor** |
| `r.VolumetricFog.VolumeInjectionExponent` | PPV VolumetricFog - **Volume Injection Exponent** |
| `r.VolumetricFog.UseEmissiveForBlocker` | PPV VolumetricFog - **Use Emissive for Blockers** |
| `r.VolumetricFog.FogRenderTarget` | not a cvar; the volumetric fog buffer is fixed-format |
| `r.ExponentialHeightFog` | the **`AExponentialHeightFog` actor**, not a cvar |
| `r.Atmosphere.AerialPerspective` | the `r.SkyAtmosphere.*` family, all verified live |

**Group 2 - the VSM / shadow family (4).** The dangerous group, because `r.Shadow.Virtual.*` is
real and enormous - **117 distinct `r.Shadow.Virtual.*` cvars are registered** - which makes a
plausible-looking invented sibling almost certain.

| Rejected name | Looks like | Use instead |
|---|---|---|
| `r.Shadow.Virtual.ResolutionLevel` | the VSM resolution dial | `r.Shadow.Virtual.Clipmap.{FirstLevel,LastLevel,FirstCoarseLevel,LastCoarseLevel}`, or `...ResolutionLodBias*`. **This one is still live in `Config\DefaultEngine.ini:262`** - see 6.3. |
| `r.Shadow.Virtual.ShadowResolutionScale` | a resolution scale factor | the clipmap levels above |
| `r.Shadow.Virtual.PremiumVsMainLight` | sounds like a 5.4 feature | absent in 5.8.3. Nearest real thing: `r.Lumen.HardwareRayTracing.LightingMode=2` (`HitLightingForReflections`) |
| `r.Shadow.Virtual.HardwareOmniShadowMaps` | hardware OMM | **confirmed absent. This extends `CLAIMS_LEDGER` row 7 with a stronger method. Do not plan an OMM pass for 5.8.** |

**Group 3 - MegaLights (6).** The namespace is real and the invented names cluster around it,
because MegaLights is new in 5.x and its naming is not yet memorised by anyone.

| Rejected | Note |
|---|---|
| `r.MegaLights.AtlasSize` | the Lumen surface cache has `r.LumenScene.SurfaceCache.AtlasSize`; MegaLights has no atlas cvar |
| `r.MegaLights.MaxAtlasSize` | absent |
| `r.MegaLights.TilesPerRow` | tiles-per-row belongs to the Lumen / VT surface-map machinery, not MegaLights |
| `r.MegaLights.LightTypeBitmask` | **the obvious thing to reach for to "fix" the directional-light problem, and it does not exist.** The real control is `r.MegaLights.DirectionalLights` (1.1) |
| `r.MegaLights.Spatial.BilateralFilter` | absent; `r.MegaLights.Spatial.UseHistorySpatialVariance` is real and verified |
| `r.MegaLights.Translucent.EmissiveScale` | absent |

**Group 4 - Nanite (5).** `r.Nanite.AllowPackedVector4`, `r.Nanite.MaxPixelsPerEdgeLog`,
`r.Nanite.ProgrammableRaster.MaterialVisibility`, `r.Nanite.LODLevelCutoff`,
`r.Nanite.ForceFullStreamAlwaysLoaded`. The real, verified and relevant set is
`r.Nanite.ProjectEnabled`, `.Foliage`, `.MaxPixelsPerEdge`, `.ProgrammableRaster`,
`.MaterialVisibility`, `.Streaming`, `.Streaming.StreamingPoolSize`.

**Group 5 - Substrate (2).** `r.Substrate.ShowSubstrate` and `r.Substrate.DerivedSubstrate`.
The real verified set is exactly: `r.Substrate`, `.EnableLayerSupport`, `.ProjectGBufferFormat`,
`.ProjectClosuresPerPixel`, `.ProjectClosuresPerPixelOverride`, `.BytesPerPixel`,
`.OpaqueMaterialRoughRefraction`, `.Debug.AdvancedVisualizationShaders`.

**Group 6 - Lumen (5).** `r.Lumen.AllowSkyLighting`, `r.Lumen.HardwareRayTracing.ShadowTraceRes`,
`r.Lumen.Reflections.Translucency`, `r.LumenScene.SurfaceCache.SmoothSurfaces`,
`r.LumenScene.SurfaceCache.FrontLayerTranslucency`, `r.LumenScene.SurfaceCache.MeshCardsCompressedSize`.
The last three are surface-cache *asset* settings, not cvars. Note the trap direction here: this
project runs Lumen **software** tracing, so surface-cache asset knobs are doubly irrelevant.

**Group 7 - the two dead NVIDIA cvars (2).** `r.NGX.DLSSAA.Mode` and `r.Streamline.DLSSRR.Enable`.
Both absent from all four sources. They are the two `r.NGX.*` / `r.Streamline.*` names the brief
listed as historical dead cvars, and **both have already been removed from the config** and
replaced with the real `r.NGX.DLSS.Preset` / `r.NGX.DLSSRR.Preset` (both now verified LIVE in
`UnrealEditor-DLSS.dll`).

**Group 8 - SkeletalMesh (2).** `r.SkeletalMesh.MinLOD`, `r.SkeletalMesh.ForceRefpose`. Absent.
The real LOD control on this project is `r.SkeletalMeshLODBias` (verified live,
`DefaultScalability.ini:84, 90, 95, 101`).

**Group 9 - SkyAtmosphere (1).** `r.SkyAtmosphere.SampleCountMaxPerSlice` - **note this is a real
setting under a longer name:** `r.SkyAtmosphere.AerialPerspectiveLUT.SampleCountMaxPerSlice` is
verified LIVE and is correctly used at `DefaultScalability.ini:780, 819, 841, 878`. Recorded here
because the short form is the natural mistake and the short form is a no-op.

**Group 10 - rendering core (2).** `r.MeshDeferredShading` and `r.TranslucentRenderTarget`.
Neither exists. Deferred shading is not switchable by cvar in 5.8, and the translucent render
target format is not exposed.

**Group 11 - one in the project's own config (1).** `r.Shadow.Virtual.ResolutionLevel` - counted
in Group 2, listed again here because it is the only rejection that is actually *shipped* rather
than merely *proposed*. See 6.3.

### 6.5 The pattern, and why this lane exists

> **47 of 177 = 27 % of the plausible cvar names in this domain are not cvars.** The failure mode
> is uniform and it is invisible: a config line naming a non-existent cvar is accepted silently by
> the ini parser, does nothing, and produces no warning unless someone reads the boot log for
> `deferred - dummy variable created`. This project has already been bitten by that shape twice -
> `gc.AssetClustreringEnabled` (a misspelling, fixed 25.09) and the `r.NGX.*` family.
>
> **The three cheapest traps, in order of how likely someone is to fall in:**
> 1. **`r.Bloom.*` and `r.DefaultFeature.AutoExposure.{Min,Max}Brightness`** - everyone reaches for
>    these first when told to "keep blacks black", and none of them is a cvar.
> 2. **`r.MegaLights.LightTypeBitmask`** - the invented name for the real
>    `r.MegaLights.DirectionalLights`. Its absence would push someone back to the false conclusion
>    that MegaLights cannot do directional lights at all.
> 3. **`r.Shadow.Virtual.<anything>Resolution*`** - 117 real siblings guarantee an invented one.
>
> **The rule that follows, and it costs nothing:** before any cvar is written into
> `Config\`, confirm it with this scanner, then confirm the *value took effect* with a boot-log
> `Set CVar [[name:value]]` line. A DLL hit proves the name is registered. Only a boot log proves
> the setting is doing anything. **This lane could do the first and not the second** - it is
> forbidden from launching the editor - and the second half of the rule is still owed.

---

## 7. MEASUREMENT — the first real numbers this project has never taken

> **⚠ The premise, confirmed.** There is no `stat GPU`, no `stat unit`, no `stat RHI` capture
> anywhere in this project. `Research\rt_evidence.md` (18,474 B) is a 17-hour RT soak with visual
> notes; `Research\gpu_crash_rt_stability_audit.md` (64,000 B) is a crash analysis. **Neither
> contains a frame-time, a GPU-time or a VRAM figure.** Every performance and VRAM number in
> `AGENTS.md` §2.5, `SCALABILITY_TIERS.md` and `LEVELS_TOWER_HOMEDAWN_SPEC.md` is either a shipped
> default copied from the engine or a `[TARGET — UNMEASURED]`.
>
> **Everything in this section is therefore a procedure and a proposed threshold, not a result.**
> I have not run any of it. The thresholds are `[TARGET — UNMEASURED]` and their first honest use
> will be to *produce* numbers that replace them.

### 7.1 ⚠ The measurement cannot be taken yet, and this is the blocker

**`Config/DefaultInput.ini` contains zero `+ActionMappings` and zero `+AxisMappings`, and no
`IMC_*` / `IA_*` asset exists in `Content\`.** `[VERIFIED — `AGENTS.md` §3.1, and no `IMC_*`/`IA_*`
file appears in the 16-asset `Content\` listing]` Per `AGENTS.md` §4 item 0, **it is impossible to
walk the character in PIE**, which means:

- no chase, so no worst-case light count,
- no flashlight cone moving, so no moving-shadow case,
- no door interaction, so no `r.CustomDepth` cost,
- **and no way to reach the parts of a level where the lighting is hard.**

**Priority 0 of the project is input binding, and until it lands, this entire section is
un-executable.** That is not this lane's problem to fix and not this lane's place to fix it, but it
is the reason the section is written as a procedure rather than as results.

### 7.2 The procedure — exact steps

**Setup, once per session:**

```
1.  Launch the editor. In the console, before loading any map:
      stat unit                     <- frame/GPU/Draw/RHI times in ms, plus the game/RHI/Render/GPU graph
      stat GPU                     <- per-pass GPU timings, the top-level view
      stat RHI                     <- RHI thread time, draw-call and PSO counts
      r.Shadow.Virtual.ShowStats 1  <- VSM pages: peak vs resident  (VERIFIED cvar)
      r.Shadow.Virtual.AccumulateStats 1   <- accumulate over frames, for soaks  (VERIFIED cvar)
2.  Set the tier explicitly. Do NOT rely on auto-scaling -- the PerfIndexThresholds in
    DefaultScalability.ini:59-70 are the SHIPPED values, and Agent 2 left them alone precisely
    because they cannot be retuned without per-machine measurement. So:
      scalability 0    (Low)
      scalability 1    (Medium)
      scalability 2    (REFERENCE -- this is the dev box, RTX 3070)
      scalability 3    (High/Ultra)
    Confirm with:  scalability  (no argument) -- prints the current group levels
3.  Confirm the live cvar values, not the ini values. The ini is not the truth at runtime:
      (SystemSettings) is applied last and wins, and scalability groups override both.
    Read back every cvar in the 2.1 table and log the value next to the ini value.
    Any mismatch is a finding, not a nuisance.
4.  Wait 30 s of continuous play before sampling. Shader compilation, PSO precache
    (r.PSOPrecache.ProxyCreationStrategy=1, DefaultEngine.ini:238) and texture streaming
    (r.Streaming.Boost) all settle in the first seconds and will poison a short sample.
```

**The three captures, per level:**

| Capture | What it is for |
|---|---|
| **A — idle** | Standing still, camera at eye height, nothing happening. **The floor.** Every other number is meaningless without it. |
| **B — traverse** | Walk the level's critical path at normal speed. Reveals streaming and page-invalidation cost. |
| **C — stress** | `[PROPOSED]` the specific worst case per level: park = standing in the hexagon with `BP_Threat` 2 m away and the flashlight on; tower = in the Z5 grating shaft looking up; factory = under a daylight shaft; home = peephole, face 15 cm from camera. |

**Sample rule `[PROPOSED]`:** 180 s per capture, and **report the 95th percentile and the 1 %-low,
not the mean.** A night game with volumetric fog will have a stable mean and a bad tail, and the
tail is what the player feels.

**Log to a file, not to a screenshot.** `stat unit` output is text; `stat GPU` is text. Either pipe
the console to a file, or screenshot with the graph visible. `[PROPOSED]`
`E:\GNight\Research\perf\<level>_<tier>_<capture>_<date>.txt` — **a new directory this lane has not
created**, because the applying lane owns the write.

### 7.3 The numbers to record, per capture

| Metric | Source | Why this one |
|---|---|---|
| Game thread ms | `stat unit` | CPU-side, includes gameplay + GNCharacter |
| **GPU ms** | `stat unit` / `stat GPU` | **the primary number** |
| **Render thread ms** | `stat unit` | MegaLights + VSM + Lumen are render-thread heavy |
| **RHI thread ms** | `stat unit` / `stat RHI` | if this is the longest thread, the bottleneck is submission, not shading |
| Draw calls | `stat RHI` | clustered-deferred light count |
| **VRAM total** | `stat RHI` → "Allocated" / the RHI resource bar | **the number nobody in this project has ever recorded** |
| **VSM pages peak / resident** | `r.Shadow.Virtual.ShowStats 1` | §4.3; the gap is the thrash signal |
| Lumen surface-cache atlas | `stat Lumen` | `AtlasSize` 3584 at Reference — is it actually allocated? |
| Streaming pool used | `stat streaming` / `r.Streaming.PoolSize` | is 800 MB enough, or is it thrashing? |
| Frame-time 95th pct / 1 % low | `stat unit` over 180 s | §7.2 |
| Any on-screen error | **the frame itself** | `GRANDPA_VISUAL_QA.md` §5.3 — a red message voids the capture |

### 7.4 Per-tier acceptance thresholds — ALL `[TARGET — UNMEASURED]`

> **These are proposals, and they are aggressive on the Low tier on purpose.** No figure here is
> derived from a measurement. They are the numbers I would hold the project to, and the first run
> should be expected to fail some of them — that is the point of writing them down.

| | **Low `@0`** | **Medium `@1`** | **REFERENCE `@2`** | **High `@3`** |
|---|---|---|---|---|
| Hardware | i5-12100F + GTX 1080 | i5-12400F + RTX 4060 | **i7-12700 + RTX 3070** | R7 5700X3D + RTX 5070 |
| Resolution | 1080p | 1080p | 1440p | 1440p |
| **GPU ms, idle** | ≤ 33.3 (30 fps) | ≤ 16.7 (60 fps) | ≤ 16.7 (60 fps) | ≤ 13.9 (72 fps) |
| **GPU ms, traverse** | ≤ 33.3 | ≤ 16.7 | ≤ 16.7 | ≤ 13.9 |
| **GPU ms, stress** | ≤ 41.7 (24 fps) | ≤ 22.2 (45 fps) | ≤ 22.2 (45 fps) | ≤ 16.7 (60 fps) |
| **1 % low** | ≥ 24 fps | ≥ 40 fps | ≥ 40 fps | ≥ 55 fps |
| **VRAM total** | **≤ 7.0 GB** | **≤ 7.2 GB** | **≤ 7.2 GB** | ≤ 10.5 GB |
| VSM pages, peak | ≤ **256** (the @0 ceiling — a peak above the ceiling is a bug) | ≤ 512 | ≤ 2048 | ≤ 4096 |
| VSM resident / peak ratio | ≥ 0.85 | ≥ 0.85 | ≥ 0.85 | ≥ 0.85 |
| Draw calls | ≤ 1 500 | ≤ 2 500 | ≤ 4 000 | ≤ 6 000 |
| `stat streaming` overflows | **0** | **0** | **0** | 0 |

**Three of those rows need an explicit caveat, and they are the ones most likely to be wrong:**

1. **The VRAM rows are pure arithmetic plus hope.** 7.0/7.2 GB on an 8 GB card is the usual
   practical ceiling, but **nobody on this project has ever read a VRAM total** (§7). The first
   measurement may show 5.1 GB, in which case the budget is generous and 1 GB of texture headroom
   is available — **or** 7.6 GB, in which case §1.4's 800 MB pool and this whole texture plan need
   redoing. **Do not treat the VRAM rows as predictions. Treat them as the first thing the
   measurement is for.**
2. **The Low tier's 30 fps floor is a guess about a GPU this project has never run on.** And
   `CLAIMS_LEDGER.md` row 3 is emphatic that the Low tier's real problem is *no Tensor cores, no RT*,
   not frame rate. `r.MegaLights.EnableForProject=True` requires hardware ray tracing; on a
   Pascal part there is none, so **MegaLights cannot run at all on the declared Low target** and
   Lumen falls back to software tracing — which is a different performance regime entirely, and
   one nobody has measured. **The Low-tier row is the least trustworthy row in this table.**
   `AGENTS.md` §2.5 already records that the Low target may not be runnable at all in this build
   (`SCALABILITY_TIERS.md` §1); that open question is upstream of this measurement.
3. **The frame-time rows assume the tier is the only variable.** They are not. The
   `PerfIndexThresholds_*` in `DefaultScalability.ini:59-70` are shipped engine values, and if
   auto-scaling is left enabled the engine will move the quality level under you and every
   comparison becomes meaningless. **§7.2 step 2 is not optional.**

### 7.5 Named acceptance tests — consolidated index

Every one is `[TARGET — UNMEASURED]` and none has been run.

| ID | What it proves | Where | Blocker |
|---|---|---|---|
| `AT-MEGA-DIR-1` | MegaLights + DirectionalLight works (Option A) | §1.3 | needs `L_HomeDawn` or a scratch map |
| `AT-FACTORY-DIR-1` | Daylight shafts through real roof holes | §2.2 | needs `L_FactoryNight` work |
| `AT-FACTORY-GRATE-1` | Backlight stripes through real-hole grating, incl. Low tier | §2.3 | needs `L_TowerNight` |
| `AT-BLACK-1` | Blacks stay black; only the eyes bloom | §5.4 | per level |
| `AT-HOME-EYES-1` | Eyes still lead at Sequencer key 5 (dawn) | §2.4 | needs `L_HomeDawn` |
| `AT-PERF-1` | The first real VRAM / GPU-time numbers, all 4 tiers, 3 captures | §7 | **needs input binding (§7.1)** |
| `AT-SHADOW-1` | VSM page thrash during a chase with a 24-bone skeletal mesh | §4.3 | needs input binding + `BP_Threat` lit |

### 7.6 What the first run will probably find `[PROPOSED]`

Stated as expectations so they can be falsified, not as results:

1. **`AT-SHADOW-1` is the most likely real problem.** A skeletal mesh invalidating VSM pages per
   frame, inside two lamps' frusta, during a chase, with `MaxPhysicalPages=2048` on 8 GB. Nobody
   has watched `r.Shadow.Virtual.ShowStats` during that. If the resident/peak ratio is below 0.85,
   the fix is `r.Shadow.Virtual.Cache.DeformableMeshesInvalidate` (verified live) or Grandpa's
   shadow-update rate — **not** more pages.
2. **Volumetric fog at Reference is the frame-time ceiling, not Lumen.** `GridPixelSize 16 ×
   GridSizeZ 64` plus `r.HeterogeneousVolumes.MaxStepCount=96` and
   `r.HeterogeneousVolumes.Shadows.Resolution=256` (`DefaultScalability.ini:855-857`) is a lot of
   volumetric work, and the project's art direction needs all of it. Expect the stress capture to be
   fog-bound.
3. **The Low tier will fail its VRAM row or its frame-time row, and possibly both.** §7.4 caveat 2.
4. **Nothing will be Lumen-diffuse-bound.** `r.Lumen.HardwareRayTracing.HitLighting.Allowed=0` at
   `@0`–`@2` and `r.RayTracing.Scene.BuildMode=0` at `@0`–`@2` are the two most expensive Lumen
   switches and the project has both correctly off on the 8 GB tiers. That was Agent 2's best call
   and it should hold.

---

## 8. OPEN ITEMS THIS LANE COULD NOT CLOSE

| # | Item | Why | Who |
|---|---|---|---|
| 1 | Every number in §7.4 | **never measured**, and blocked on input binding | applying lane, after Priority 0 |
| 2 | `L_ParkNight`'s full actor roster | `Research\.actors_raw.txt` is **truncated** mid-token | editor lane |
| 3 | The 10 named park meshes vs the 7 `StaticMeshActor`s | the roster is truncated; the mapping is unverified | editor lane |
| 4 | `L_FactoryNight`'s actor roster | never extracted; map is the oldest in the project (13.09) | editor lane |
| 5 | Whether `AT-MEGA-DIR-1` Option A works | needs a render | applying lane |
| 6 | Whether MegaLights runs at all on the declared Low (Pascal) target | requires HW RT; nobody has run it | research lane — this is upstream of §7 |
| 7 | The exact node names for Sheen on the Principled BSDF | forbidden to launch the editor | applying lane (see `MATERIAL_SPEC.md` §8) |
| 8 | `r.Shadow.Virtual.ResolutionLevel` removal from `Config\DefaultEngine.ini:262` | this lane does not edit `Config\` | applying lane |

---

## 9. WHAT THE BRIEF AND THE PRIOR DOCS GOT WRONG — index

| # | Source says | Actually | § |
|---|---|---|---|
| 1 | `r.MegaLights.EnableForProject`'s ToolTip: MegaLights "does not support Directional Lights" | **5.8.3 does**, behind `r.MegaLights.DirectionalLights` (default 0) + `r.Forward.LightBuffer.Mode > 0`. **The ToolTip is stale.** | 1.1 |
| 2 | The mixed path is an unquantified risk | it is the **shipped default**, so it is the *lowest*-risk thing to render. Prove Option A first. | 1.3 |
| 3 | "the shadow path (VSM vs CSM per tier)" | **there is no per-tier choice for the lamps.** MegaLights removes CSM. The per-tier budget is the VSM page pool. | 0, 4 |
| 4 | `L_ParkNight` has 4 point lights | the map has **2** (`PointLight_1`, `PointLight_2`) | 2.1 |
| 5 | (unmentioned) | **`L_ParkNight` has no DirectionalLight.** No sun, no moon. The wet look has no sun to reflect. | 2.1 |
| 6 | VRAM pool is "4566 MB" | unreconcilable with the engine. `70 % × 8 GB = 5734 MB` cap, and `r.Streaming.PoolSize=800` at Reference is the binding figure. | `MATERIAL_SPEC.md` §1.4 |
| 7 | (unmentioned) | **`r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange` is `UE_DEPRECATED(4.26)` and forced ON.** `DefaultEngine.ini:132` is a no-op that will not warn. | 5.1 |
| 8 | (implicit) that bloom/exposure/fog are cvar-tunable | **they are `APostProcessVolume` properties.** **47 of 177 names rejected (27 %)**, 17 of them in these families alone. | 6.4 |
| 9 | `r.Shadow.Virtual.ResolutionLevel` is one of five dead cvars | it is **the only one of the five still present** in `Config\DefaultEngine.ini:262`. The other four are fixed or superseded by the installed DLSS plugin. | 6.3 |
| 10 | Scanning editor DLLs for ASCII is a "validated" cvar method | it produces **false negatives** — `TEXT()` is UTF-16LE on Windows. | 6.1 |
| 11 | (unmentioned) | **`r.VolumetricFog` is off at `@0` and `@1`**, so the Low and Medium tiers cannot render *any* of the project's signature volumetric images. Bigger than the frame rate it saves. | 4.2 |
| 12 | (unmentioned) | **`r.Shadow.Virtual.SMRT.RayCountLocal=0` at `@0`** — no soft local-light shadows on the Low tier. | 4.2 |
| 13 | (unmentioned) | `r.Lumen.Reflections.Allow=0` at `@0` **and no sun in the park** = the wet ground goes matte on Low. | 2.1, 4.2 |

---

*End of `LIGHTING_SPEC.md`. Written 2026-09-25 by Agent 6.*
*Companion: `MATERIAL_SPEC.md`. Both are specifications; neither has been applied.*
*No UnrealEditor.exe, Blender, or REAPER was launched. No UBT build was run. No `Config\`,
`Content\`, `Source\` or `.uproject` file was modified by this lane.*
