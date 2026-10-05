# Web verification — round 3 (2026-10-04)

**Lane:** mandatory web-verification lane. **Sole file owned by this lane.**
**Method:** search → fetch primary sources. No verdict below comes from a search snippet.
**Standing rule honoured (AGENTS.md §2.4):** a claim that could not be verified from a primary
source in this session is written `UNVERIFIED`, not guessed. Every "CONFIRMED" carries a URL and
a quote or a verbatim line of source.

> ⛔ **A note on how far this lane can reach.** Epic does not publish Unreal Engine source.
> Public mirrors are the only route, and the two 5.5+/5.6+ mirrors reachable from search
> (`realAYAYA/UnrealEngine-ToonLit`, which at 595 lines / 24.1 KB *is* the file in question for a
> later version) are **DMCA-blocked by GitHub as of 2026-06-05** — API returns
> `451 Repository access blocked / reason: dmca`. The 5.3.2 mirrors are still up. Therefore:
> **claims 5, 6 and 7 are verified against UE 5.3.2, not 5.8**, and the delta between them is
> stated explicitly rather than papered over.

---

## Verdict table

| # | Claim | Verdict | Primary source |
|---|-------|---------|----------------|
| A1 | Separate NVIDIA Reflex plugin in UE 5.8, separate from DLSS/Streamline | **PARTIALLY CONFIRMED** (plugin exists — named `StreamlineReflex` — but **not for UE 5.8**) | `StreamlineReflex.uplugin`; NVIDIA DLSS plugin archive |
| A2 | Streamline Reflex "Boost" ordinal = 2 or 3 | **CONFIRMED: 2** (the "3" note is wrong) | `NVIDIA-RTX/Streamline` `include/sl_reflex.h` |
| A3 | Nanite requires SM6, or is SM6.6 + Agility enough | **PARTIALLY CONFIRMED** — both, and they are different things | Epic hardware/software specs |
| A4 | RTX Path Tracing in a packaged Shipping build | **UNVERIFIED for Shipping** — documented only as an editor/MRQ rendering mode | Epic Path Tracer docs |
| B5 | `CopySimMeshToRenderMesh` bone copy is dead code inside its own function | **PARTIALLY CONFIRMED / partly REFUTED** — overwrite semantics CONFIRMED; the self-call is REFUTED in 5.3.2, UNVERIFIED in 5.8 | `ClothGeometryTools.cpp` (5.3.2) |
| B6 | Is render-group bone binding meant to follow the sim group, or root-binding the default? | **CONFIRMED: sim→render is the design; root-binding is explicit opt-in** | same file + `BindToRootBoneNode.cpp` |
| B7 | Correct authoring for a cloth mesh following legs/pelvis | **PARTIALLY CONFIRMED** — sim-bone influence + pinned/kinematic map; root-binding is the wrong tool | same file + facade API |
| C8 | Russia, Civil Code Art. 152.1 — consent, non-commercial exception, remedies | **CONFIRMED — and there is NO non-commercial exception** | КонсультантПлюс, ГК РФ ст. 152.1 |
| C9 | EU/EEA — real identifiable likeness in a distributed free game | **CONFIRMED** that the data-protection and personality-right exposure both stand | GDPR Art. 4(14); Recital 51; EDPB Guidelines 3/2019 |
| C10 | Free, redistributable, licence-clean alternatives to a real face texture | **CONFIRMED** — and every clean option is a *parametric/base* mesh, not a photograph | MakeHuman licence; Poly Haven; ambientCG; Quaternius; TheBaseMesh |
| D11 | Steam Audio / RTX Audio free in stock UE 5.x; UE 5.8 audio "path tracing" | **Steam Audio CONFIRMED (Apache-2.0). RTX Audio UNVERIFIED. No UE audio path tracer exists — UNVERIFIED/absent** | ValveSoftware/steam-audio `LICENSE.md` |

---

## A. UE 5.8 / NVIDIA plugin facts

### A1 — Is there a separate Reflex plugin? → PARTIALLY CONFIRMED

**There is one, and its name is `StreamlineReflex` — but it ships inside NVIDIA's DLSS plugin
drop, not in the stock engine tree, and NVIDIA publishes no UE 5.8 build of it.**

Verbatim from the UE 5.7 copy of the plugin descriptor
(<https://raw.githubusercontent.com/XPOL555/unreal-engine-5.7-dlss4/master/Plugins/StreamlineReflex/StreamlineReflex.uplugin>):

```json
{
	"FileVersion": 3,
	"Version": 125,
	"VersionName": "8.3.0-SL2.9.0",
	"FriendlyName": "NVIDIA Reflex Low Latency",
	"Description": "NVIDIA Reflex Low Latency reduces PC latency and increases responsiveness.",
	"Category": "Rendering",
	"CreatedBy": "NVIDIA",
	"EngineVersion": "5.7.0",
	"CanContainContent": false,
	"Installed": true,
	"Modules": [ { "Name": "StreamlineReflexBlueprint", "Type": "Runtime", "LoadingPhase": "PostEngineInit" } ],
	"Plugins": [ { "Name": "StreamlineCore", "Enabled": true } ]
}
```

So, answering the literal question: **it contains exactly one module, `StreamlineReflexBlueprint`,
a Blueprint-facing runtime module with no content and no assets**, and it hard-depends on
`StreamlineCore`. It is a thin Blueprint surface over the Streamline Reflex plugin, not a
self-contained implementation.

**The plugin set it belongs to** (same drop, `Plugins/` root, 9 entries —
<https://api.github.com/repos/XPOL555/unreal-engine-5.7-dlss4/contents/Plugins?ref=master>):
`DLSS`, `DLSSMoviePipelineSupport`, `NIS`, `Streamline`, `StreamlineCore`, `StreamlineDLSSG`,
`StreamlineDeepDVC`, **`StreamlineReflex`**, `UIWidgetsLib`.

**⛔ The part that matters for this project.** NVIDIA's own plugin archive
(<https://forums.developer.nvidia.com/t/nvidia-dlss-unreal-engine-plugin-archive/377564>) lists
the newest release as **DLSS 4.5 Plugin 8.6.1, 21 May 2026, with downloads for Unreal Engine
5.4, 5.5, 5.6 and 5.7 only**. There is no 5.8 entry in any row of that table. Combined with the
plugin descriptor's own `"EngineVersion": "5.7.0"`, the conclusion is:

> **No NVIDIA DLSS/Streamline/Reflex plugin — including `StreamlineReflex` — is available for
> UE 5.8 from NVIDIA.** Neither is it in a stock engine tree; it is a drop-in drop.

This is consistent with what the project already measured and is therefore *not* a correction of
behaviour, only of vocabulary: `_staging\dlss_game_preset12.log` reads
`NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6)`. `NGXDLSS*` is the **engine's built-in
NGX path** (`Engine\Plugins\Runtime\DLSS`, the pre-Streamline path), not the Streamline path. Any
note in this project that speaks of "`t.Streamline.Reflex.*`", "the Reflex plugin", or "Streamline
ordinals" is describing a plugin **this project does not have and cannot install for 5.8**.

### A2 — Reflex "Boost" ordinal: 2, not 3 → CONFIRMED

Verbatim from the Streamline public header
(<https://raw.githubusercontent.com/NVIDIA-RTX/Streamline/main/include/sl_reflex.h>):

```cpp
enum ReflexMode
{
 eOff,
 eLowLatency,
 eLowLatencyWithBoost,

 // ReflexMode is a C-enum (rather than enum class) so we can't add an eCount value
 // without polluting the global namespace (and conflicts with SMSCGMode::eCount in sl.dlss_g/defines.h)
 ReflexMode_eCount
};
```

C-enum, no explicit initialisers ⇒ `eOff = 0`, `eLowLatency = 1`, **`eLowLatencyWithBoost = 2`**.

Corroborated by the programming guide
(<https://raw.githubusercontent.com/NVIDIA-RTX/Streamline/main/docs/ProgrammingGuideReflex.md>):

> `reflexOptions.mode = eLowLatency; // enable Reflex Low Latency mode, or eOff to disable, eLowLatencyWithBoost for "On + Boost"`
> **NOTE:** For Reflex "On + Boost" set `sl::ReflexOptions.mode` to `sl::ReflexMode::eLowLatencyWithBoost`.

**The older project note saying `3` is REFUTED.** A value of 3 would be `ReflexMode_eCount` — the
sentinel immediately *after* the last real mode, i.e. out of range. The agent that measured 2 from
local data was right. (Third-party corroboration of the same integer, for what it is worth: a
Steam Community config post uses `t.Streamline.Reflex.Mode=2` with the comment "Enables Nvidia
Reflex with boost" — a forum post, not primary, and not load-bearing here.)

### A3 — Nanite: SM6, or SM6.6 + Agility? → PARTIALLY CONFIRMED (the question conflates two things)

Epic's own requirements table, "Requirements for UE5 Rendering Features"
(<https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine>):

> **Nanite Virtualized Geometry and Virtual Shadow Maps**
> - All versions of Windows 10 build 1909.1350 and newer, and Windows 11 with support for [DirectX 12 Agility SDK](https://devblogs.microsoft.com/directx/gettingstarted-dx12agility) are supported.
>   + DirectX 12 (**with Shader Model 6.6 atomics**), or Vulkan (`VK_KHR_shader_atomic_int64`).
>   + **SM6 must be enabled in the Project Settings.** (On by default in new projects.)
> - Latest graphics drivers.

Two distinct requirements, and **both** apply:

1. **Hardware/API floor:** Shader Model **6.6 atomics** + the **D3D12 Agility SDK**. So "SM6.6 +
   Agility" is the correct hardware statement. (Microsoft's own announcement:
   <https://devblogs.microsoft.com/directx/hlsl-shader-model-6-6/> — "To compile shaders using
   ShaderModel6.6, you need the latest DirectXShaderCompiler release. To run those compiled
   shaders, you need the DirectX 12AgilitySDK and the corresponding graphics driver.")
2. **Project setting floor:** `SM6` must be enabled in **Project Settings → Targeted RHIs**. This
   is a *shader target*, not the hardware's shader model.

The same page, for the neighbouring row, also matters to this project:

> **Lumen Global Illumination, Lumen Reflections, and MegaLights** — Windows 10 build 1909.1350
> and newer with DirectX 12 support. + **SM6** must be enabled in the Project Settings. …
> **Lumen Hardware Ray Tracing now requires SM6 to be set in Project Settings.**

**Verdict wording for the register:** *"Nanite needs SM6.6-atomics hardware via the D3D12 Agility
SDK, and separately needs the SM6 target enabled in Project Settings."* Writing either half alone
is the error.

### A4 — Is RTX path tracing available in a packaged Shipping build? → UNVERIFIED for Shipping

**What Epic actually documents** (<https://dev.epicgames.com/documentation/en-us/unreal-engine/path-tracer-in-unreal-engine>):

> The Path Tracer is a progressive, hardware-accelerated rendering mode…

> **Enabling the Path Tracer in Your Project** — The Path Tracer requires [Hardware Ray Tracing]
> to be enabled for the project. […] Project Settings: Platforms > Windows > Targeted RHIs >
> Default RHI: **DirectX 12**; Engine > Rendering > Hardware Ray Tracing: Enable **Path Tracing**;
> Enable **Support Hardware Ray Tracing**; Engine > Rendering > Optimizations: Enable **Support
> Compute Skin Cache**.

> **Using the Path Tracer in the Level Editor** — Enable the Path Tracer view in the Level
> Viewport by using the **View Modes** dropdown menu to select **Path Tracing**.

Every documented consumption path is **editor-viewport, Sequencer, or Movie Render Queue**. The
page documents no packaged/Shipping path, no runtime console command for a shipped game, and no
`Shipping`-specific note. The platform detail is `Platforms > Windows`, i.e. a *project* setting.

⛔ **What I could not establish:** that `r.RayTracing.PathTracing` (or any equivalent) can be relied
on to run in this project's Shipping build. Absence of documentation is not proof of absence in
the code, and I could not read the engine's `RayTracingPathTracing` module on this machine. Marked
**UNVERIFIED — do not quote "available in Shipping" as a fact.** If a lane wants to settle it, the
only honest instrument is a Shipping run with `r.RayTracing.PathTracing 1` and a log line, and the
project already has a Shipping exe at `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`.

Adjacent, and equally load-bearing for expectations: the same doc's *Limitations* section says
dynamic elements (skinned meshes, animated meshes) "do not invalidate path tracing in the editor
and appear as blurred, or streaking artifacts in the frame" — a progressive offline mode is not a
real-time one, whatever the packaging story turns out to be.

---

## B. Chaos Cloth engine semantics (HIGH PRIORITY)

Source used: **UE 5.3.2**, the oldest publicly-readable version of the exact file.
- Header: `Engine/Plugins/Experimental/ChaosClothAsset/Source/ChaosClothAsset/Public/ChaosClothAsset/ClothGeometryTools.h`
- Implementation: `…/Private/ChaosClothAsset/ClothGeometryTools.cpp`
  (<https://raw.githubusercontent.com/Mccrae15/Unreal-engine-5.3.2/release/Engine/Plugins/Experimental/ChaosClothAsset/Source/ChaosClothAsset/Private/ChaosClothAsset/ClothGeometryTools.cpp>)
- Dataflow node: `Engine/Plugins/Experimental/ChaosClothAssetEditor/Source/ChaosClothAssetDataflowNodes/Private/ChaosClothAsset/BindToRootBoneNode.cpp`
  (<https://raw.githubusercontent.com/Mccrae15/Unreal-engine-5.3.2/release/Engine/Plugins/Experimental/ChaosClothAssetEditor/Source/ChaosClothAssetDataflowNodes/Private/ChaosClothAsset/BindToRootBoneNode.cpp>)

### B5 — The engine lane's reading → PARTIALLY CONFIRMED, and the important half is REFUTED

The lane's claim has three separable parts. Verdict on each:

**(i) "`BindMeshToRootBone`'s render half overwrites every vertex with `{0}` / `{1.0f}`" —
**CONFIRMED, verbatim: ✅**

```cpp
void FClothGeometryTools::BindMeshToRootBone(
	const TSharedRef<FManagedArrayCollection>& ClothCollection,
	bool bBindSimMesh,
	bool bBindRenderMesh)
{
	if (!bBindSimMesh && !bBindRenderMesh)
	{
		return;
	}

	FCollectionClothFacade ClothFacade(ClothCollection);
	if (bBindSimMesh)
	{
		const int32 NumVertices = ClothFacade.GetNumSimVertices3D();
		TArrayView<TArray<int32>> BoneIndices = ClothFacade.GetSimBoneIndices();
		TArrayView<TArray<float>> BoneWeights = ClothFacade.GetSimBoneWeights();

		for (int32 VertexIndex = 0; VertexIndex < NumVertices; ++VertexIndex)
		{
			BoneIndices[VertexIndex] = { 0 };
			BoneWeights[VertexIndex] = { 1.0f };
		}
	}

	if (bBindRenderMesh)
	{
		const int32 NumVertices = ClothFacade.GetNumRenderVertices();
		TArrayView<TArray<int32>> BoneIndices = ClothFacade.GetRenderBoneIndices();
		TArrayView<TArray<float>> BoneWeights = ClothFacade.GetRenderBoneWeights();

		for (int32 VertexIndex = 0; VertexIndex < NumVertices; ++VertexIndex)
		{
			BoneIndices[VertexIndex] = { 0 };
			BoneWeights[VertexIndex] = { 1.0f };
		}
	}
}
```

It is unconditional, it uses **`= { … }` (assignment, not `Append`/`Emplace`)**, so it also
*discards* any pre-existing multi-bone influence, and it runs over **every** render vertex. The
mechanism is exactly as described.

**(ii) "`CopySimMeshToRenderMesh` copies sim bones"** — **CONFIRMED, verbatim: ✅**

```cpp
		// NOTE: This sim data is stored on welded vertices.
		const TArrayView<TArray<int32>> SimBoneIndices = ClothFacade.GetSimBoneIndices();
		const TArrayView<TArray<float>> SimBoneWeights = ClothFacade.GetSimBoneWeights();

		for (int32 VertexIndex = 0; VertexIndex < TotalNumVertices; ++VertexIndex)
		{
			const int32 VertexIndex3D = SimVertex3DLookup[VertexIndex];

			RenderPosition[VertexIndex] = SimPosition3D[VertexIndex3D];
			RenderNormal[VertexIndex] = -SimNormal[VertexIndex3D];  // Simulation normals use reverse normals
			RenderUVs[VertexIndex] = { (SimPosition2D[VertexIndex] - MinPosition) * UVInvScale };
			RenderUVs[VertexIndex][0].Y = 1.f - RenderUVs[VertexIndex][0].Y;  // Reverse Y axis
			RenderColor[VertexIndex] = FLinearColor::White;
			RenderTangentU[VertexIndex].Normalize();
			RenderTangentV[VertexIndex].Normalize();
			RenderBoneIndices[VertexIndex] = SimBoneIndices[VertexIndex3D];
			RenderBoneWeights[VertexIndex] = SimBoneWeights[VertexIndex3D];
		}
```

**(iii) "…then calls `BindMeshToRootBone` at `:627`, whose render half overwrites every vertex …
so the copy is dead code inside its own function" — REFUTED for 5.3.2. ⛔**

In 5.3.2, `CopySimMeshToRenderMesh` **contains no call to `BindMeshToRootBone`**. Its full body is:
set render-pattern counts → set material path / vertex / face counts → compute UV scale from the
sim 2D bounds → zero render tangents → per-face index copy + tangent accumulation → the per-vertex
loop quoted above. The two functions are siblings in the file, not nested. **So in 5.3.2 the
sim→render bone copy is live code, not dead code.**

**UNVERIFIED for 5.8.** The lane's line numbers (`:620-621`, `:627`, `:850-854`) imply a file at
least ~850 lines long. The 5.3.2 file is far shorter, and the one later mirror indexed by search
is 595 lines — so a 5.8 file of that size is entirely plausible, and a 5.8 regression that folded a
`BindMeshToRootBone` call into the copy path is plausible too. But **I could not read UE 5.8's
`ClothGeometryTools.cpp` from any primary source** (see the DMCA note at the top of this file), so
this specific claim stays **UNVERIFIED**.

**What survives all of that, and is the actionable part:** the *ordering* semantics are version-proof.
Whichever version, if `BindToRootBone` runs **after** `CopySimulationToRenderMesh` in the same
`ClothCollection`, the render bone weights are flattened to `{0}` / `{1.0f}` and every subsequent
node sees bone 0. That is the mechanism to test first, and it is a **Dataflow graph-ordering**
problem, not an engine-code problem. A Dataflow node named `BindToRootBone` sitting downstream of
the sim→render copy is a configuration defect that no engine patch fixes.

### B6 — Is render binding meant to follow the sim group, or is root-binding the default? → CONFIRMED: sim→render is the design; root-binding is explicit opt-in

Three pieces of primary evidence, all pointing the same way:

1. **`CopySimMeshToRenderMesh` exists to propagate sim data into the render mesh**, bone weights
   included (quoted above). If root-binding were the intended default, that copy would be
   pointless.
2. **`BindMeshToRootBone` takes two independent booleans** — `bBindSimMesh`, `bBindRenderMesh`.
   A function that were "the default" would not need to be told twice whether to act, and would
   not let you bind the render mesh *without* binding the sim mesh.
3. **It is wrapped in a Dataflow node with the same two toggles** —
   `BindToRootBoneNode.cpp`, verbatim:

```cpp
void FChaosClothAssetBindToRootBoneNode::Evaluate(Dataflow::FContext& Context, const FDataflowOutput* Out) const
{
	if (Out->IsA<FManagedArrayCollection>(&Collection))
	{
		using namespace UE::Chaos::ClothAsset;

		FManagedArrayCollection InCollection = GetValue<FManagedArrayCollection>(Context, &Collection);
		const TSharedRef<FManagedArrayCollection> ClothCollection = MakeShared<FManagedArrayCollection>(MoveTemp(InCollection));

		if (FCollectionClothFacade(ClothCollection).IsValid())  // Can only act on the collection if it is a valid cloth collection
		{
			FClothGeometryTools::BindMeshToRootBone(ClothCollection, bBindSimMesh, bBindRenderMesh);
		}

		SetValue(Context, MoveTemp(*ClothCollection), &Collection);
	}
}
```

⛔ **No Epic documentation or forum statement was found that states this as prose.** The verdict
rests on the code, which is stronger evidence than prose anyway. Registered as: *"root-binding is
an explicit, opt-in Dataflow node; the sim group's bone assignment is the designed source for the
render group."*

### B7 — Correct authoring for a cloth mesh that must follow legs/pelvis (floor-length cloak hem) → PARTIALLY CONFIRMED

**What the source establishes, no prose required:**

- Sim bones originate in the **simulation mesh's skin weights**, read at build time by
  `BuildSimMeshFromDynamicMesh`:

```cpp
const UE::Geometry::FDynamicMeshAttributeSet* const AttributeSet = DynamicMesh.Attributes();
const UE::Geometry::FDynamicMeshVertexSkinWeightsAttribute* SkinWeights =
    AttributeSet ? AttributeSet->GetSkinWeightsAttribute(FName("Default")) : nullptr;
…
if (SkinWeights)
{
    TArrayView<TArray<int32>> BoneIndices = Cloth.GetSimBoneIndices();
    TArrayView<TArray<float>> BoneWeights = Cloth.GetSimBoneWeights();
    …
    SkinWeights->GetValue(Island.PositionToSourceIndex[VertexIndex],
                          BoneIndices[VertexIndex + VertexOffset],
                          BoneWeights[VertexIndex + VertexOffset]);
}
```

  i.e. a **`Default` skin-weight attribute on the sim mesh is the mechanism**, and that is exactly
  where pelvis/thigh influence belongs.

- Garment anchoring is a **separate, explicit mechanism** — pinned/kinematic particles plus
  tethers, in the same collection facade (`DeleteTethers` reads
  `ClothFacade.GetTetherKinematicIndex()` and `GetTetherReferenceLength()`):

```cpp
	void FClothGeometryTools::DeleteTethers(const TSharedRef<FManagedArrayCollection>& ClothCollection)
	{
		FCollectionClothFacade ClothFacade(ClothCollection);
		for (TArray<int32>& KinematicIndex : ClothFacade.GetTetherKinematicIndex())
		{
			KinematicIndex.Reset();
		}
		for (TArray<float>& ReferenceLength : ClothFacade.GetTetherReferenceLength())
		{
			ReferenceLength.Reset();
		}
	}
```

**Secondary source** (clearly labelled as third-party; <https://adventuresincausality.com/unreal/unreal-chaos-physics/cloth/>,
CC BY 4.0, targets 5.8, and itself says "Confirm behavior in your installed engine"):

> 2. Define **skin weights, fixed/kinematic regions, seam/panel construction, and cloth-to-character
>    mapping.**
> …
> **stronger animation drive** holds cloth closer to animated pose and reduces free secondary motion.

**So the answer to the three-way question:**

| Option | Verdict for a floor-length cloak hem |
|---|---|
| **Sim-bone influence** (skin weights on the sim mesh) | ✅ **Yes** — this is the designed source of influence and the only way legs/pelvis drive the cloth |
| **Pinned (fixed/kinematic) constraint map** | ✅ **Yes** — for *anchoring* the garment to the body (shoulders/upper back), not for driving the hem |
| **Separate render skin** | ❌ **Not a ChaosCloth mechanism.** The sim↔render split is a *proxy-deformer* boundary, not a place to inject a second skeleton |
| **`BindToRootBone`** | ❌ **Wrong tool, and actively harmful here** — it pins *every* vertex to bone 0 with weight 1, i.e. it deletes both of the above |

⚠️ **The specific trap for this project:** if the cloak hem is supposed to be *free* (swinging,
floor-length) and only *anchored* at the shoulders, then pinning is right at the top and wrong at
the hem, and root-binding is wrong **everywhere**. A cloak that hangs from bone 0 is the signature
of `BindToRootBone` having been left in the graph.

---

## C. Legal / provenance

> ⛔ **This section is a research summary of published law and licence texts. It is NOT legal
> advice, and this project should not ship a likeness-restricted asset on the strength of it.**
> The correct action for a real person's photograph is to obtain a written licence or replace the
> asset.

### C8 — Russia, Civil Code Art. 152.1 → CONFIRMED. There is no non-commercial exception.

Full current text, ГК РФ part one, ed. 10.06.2026, from КонсультантПлюс
(<https://www.consultant.ru/document/cons_doc_LAW_5142/14c6c3902cffa17ab26d330b2fd4fae28e5cd059/>),
article introduced by Federal Law No. 231-FZ of 18.12.2006:

> **1.** Обнародование и дальнейшее использование изображения гражданина (в том числе его
> фотографии, а также видеозаписи или произведения изобразительного искусства, в которых он
> изображен) **допускаются только с согласия этого гражданина**. После смерти гражданина его
> изображение может использоваться только с согласия детей и пережившего супруга, а при их
> отсутствии — с согласия родителей. Такое согласие не требуется в случаях, когда:
>
> 1) использование изображения осуществляется в государственных, общественных или иных публичных
>    интересах;
> 2) изображение гражданина получено при съемке, которая проводится в местах, открытых для
>    свободного посещения, или на публичных мероприятиях (собраниях, съездах, конференциях,
>    концертах, представлениях, спортивных соревнованиях и подобных мероприятиях), **за исключением
>    случаев, когда такое изображение является основным объектом использования**;
> 3) гражданин позировал за плату.
>
> **2.** Изготовленные в целях введения в гражданский оборот, а также находящиеся в обороте
> экземпляры материальных носителей, содержащих изображение гражданина, полученное или
> используемое с нарушением пункта 1 настоящей статьи, подлежат **на основании судебного решения
> изъятию из оборота и уничтожению без какой бы то ни было компенсации**.
> (п. 2 введен Федеральным законом от 02.07.2013 N 142-ФЗ)
>
> **3.** Если изображение гражданина, полученное или используемое с нарушением пункта 1 настоящей
> статьи, **распространено в сети "Интернет", гражданин вправе требовать удаления этого
> изображения, а также пресечения или запрещения дальнейшего его распространения**.
> (п. 3 введен Федеральным законом от 02.07.2013 N 142-ФЗ)

Answering the three sub-questions precisely:

- **Is consent required?** Yes, categorically: "допускаются только с согласия этого гражданина".
  The statute names "его фотографии" explicitly — a still photograph is exactly the covered object.
- **Is there a non-commercial exception?** **No.** ⛔ Read the list: (1) state/public/other public
  interest; (2) shot in a publicly accessible place or at a public event — *except* where the image
  is **the principal object of the use**; (3) the person posed **for payment**. **Commerciality is
  nowhere in the test.** "Free game for friends" buys nothing.
- **Do the exceptions rescue this project?** **No — and (2) actively excludes it.** `antag.png` is
  the antagonist's face, stretched over the metal skull: it *is* the principal object of use, which
  is the exact carve-out the statute names. Exception (3) requires the sitter to have been *paid*,
  and `antag.png` is recorded in this project as an "Unattributed photograph of an identifiable
  person, sole source of the antagonist's face" — unattributed, therefore almost certainly unpaid
  and unconsented. Exception (1) is a state/public-interest limb; a commercial-ish entertainment
  product does not qualify.
- **What remedies can a rights holder seek?** Under this article: (a) **seizure and destruction
  without any compensation** of physical carriers made for or in circulation; (b) **removal from
  the internet plus an injunction/prohibition on further distribution**. Separately, ГК РФ
  ст. 152 (защита чести, достоинства и деловой репутации) and ст. 152.2 (охрана частной жизни)
  sit immediately alongside 152.1 and are cross-linked from it — ⛔ **their remedy schedules
  (including damages) were NOT verified by this lane; mark `UNVERIFIED`.** What is verified is that
  the exposure here is not only a takedown: destruction "без какой бы то ни было компенсации" is on
  the face of the statute.
- **Practical consequence:** the distribution surface matters. Free distribution to friends is still
  distribution, and para 3 attaches to the internet specifically.

### C9 — EU/EEA: real identifiable likeness in a distributed (even free) game → CONFIRMED, two independent exposures

**GDPR Art. 4(14)** verbatim (<https://gdpr-info.eu/art-4-gdpr/>, EUR-Lex-equivalent text):

> 'biometric data' means personal data resulting from **specific technical processing** relating to
> the physical, physiological or behavioural characteristics of a natural person, **which allow or
> confirm the unique identification** of that natural person, such as **facial images** or
> dactyloscopic data;

**GDPR Recital 51(3)** verbatim (<https://gdpr-info.eu/recitals/no-51/>):

> The processing of photographs should not systematically be considered to be processing of special
> categories of personal data as they are covered by the definition of biometric data **only when
> processed through a specific technical means allowing the unique identification or
> authentication** of a natural person.

**EDPB Guidelines 3/2019 on processing of personal data through video devices** (Version 2, adopted
29 Jan 2019) — <https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_en_0.pdf> —
take the same position on photographs. ⛔ The EDPB PDF itself did **not** render in this session
(fetcher timeouts on the PDF); the position is confirmed from **Recital 51 verbatim** above and
from the guidelines' existence/title. Mark the **PDF as `UNVERIFIED` for a page-level quote.**

**What this means for a distributed game, stated carefully:**

- A real, identifiable face shipped inside a build **is personal data** (Art. 4(1): identifiable
  "by reference to … one or more factors specific to the physical … identity of that natural
  person"). Shipping it is *processing* under Art. 4(2). There is no commerciality condition in
  the GDPR's territorial or material scope — Art. 2/3 turn on establishment and on targeting
  monitoring, not on payment.
- ⛔ **What does NOT automatically apply:** Art. 9 special-category processing. Putting a photo on
  a mesh is not "specific technical processing … allowing the unique identification", so a game
  face texture is generally *not* biometric data under Art. 4(14) and does not trigger Art. 9 by
  itself. That is the honest reading of Recital 51 — and it is exactly the kind of half-truth that
  gets quoted as "so GDPR doesn't apply". It does not.
- **Art. 5 and Art. 6 still apply in full**: the developer is the controller, and needs a lawful
  basis to process an identifiable person's image. Consent (Art. 7) would be the realistic one for
  a likeness, and it is not documented.
- **And data protection is only half the exposure.** The EU has **no harmonised image right**;
  the right of personality / droit à l'image lives in each Member State's tort and privacy statutes
  and is generally **independent of data-protection law and not waived by non-commercial
  distribution.** ⛔ **UNVERIFIED in this lane** — no Member-State statute was read here, so the
  register should say "member-state personality rights, not verified" rather than assert a rule.
- **The clean exit** is the CJEU line that a person who cannot be identified is not a data subject
  at all. ⛔ **Case C-667/21 (*SRB v EDPS*) was NOT verified in this session — `UNVERIFIED`.** Do not
  cite it from this file. The practical consequence stands without it: if the antagonist's face is
  sculpted or textured to the point of non-identifiability, the GDPR analysis largely falls away;
  if it is recognisably a person, it does not.

**Bottom line for the register:** *free distribution is not an exemption, in either jurisdiction.*
Art. 152.1 has no non-commercial limb; the GDPR has no payment condition. The asset must be
licensed or replaced.

### C10 — Licence-clean alternatives that avoid the likeness problem entirely → CONFIRMED

Every genuinely free, redistributable option below is CC0 **and**, crucially, is a **parametric or
synthetic base mesh — not a photograph of a person.** That is the whole point: they remove the
likeness question instead of arguing about it.

| Source | Licence (verbatim where available) | Why it solves the likeness problem |
|---|---|---|
| **MakeHuman / MPFB** | "The asset license: All core assets are shared under Creative Commons, **CC0**." (<https://static.makehumancommunity.org/about/license.html>); repo `LICENSE.md`: assets "…have been released under **CC0 1.0 Universal**"; scope listed as base meshes and proxies, targets and modifiers, textures, clothes, poses and expressions. Code is AGPL — **assets, not code**, are CC0. | Fully procedural human head/face. Zero likeness. Explicitly permits closed-source commercial use without attribution (the FAQ at <https://static.makehumancommunity.org/makehuman/faq/are_makehuman_files_free.html> states the asset licence is CC0 and "imposes no restriction on your use of the core assets"). |
| **The Base Mesh** | "1250+ BaseMeshes · 100% Free · **CC0 License**" (<https://www.thebasemesh.com/>) | Same idea, distributable base heads with full control to sculpt from. |
| **Poly Haven** | CC0, "ready to use for any purpose. **No login required**" (<https://polyhaven.com/all>) | Skins/materials, not faces. Already the project's source for park/factory surfaces — same provenance discipline, no new liability. |
| **ambientCG** | "2000+ PBR Materials, HDRIs and more for free under the **CC0 Public Domain** license" (<https://ambientcg.com/>) | Already in use per project provenance notes. |
| **Quaternius** | "a library of hundreds of free LowPoly 3D Models, using the **CC0 License**" (<https://quaternius.com/>) | Stylised low-poly figures; no photographic likeness. |
| **Self-authored** (Blender sculpt from a CC0 base, or in-engine) | Output is the author's own work | The only option that also lets you hit the project's own art bar (`GN_Face` already has no Normal input and is `MSM_DefaultLit` — a procedural/sculpted face suits that constraint better than a photo projection anyway). |

⛔ **Explicitly NOT licence-clean — do not reach for these:**

- **Sketchfab "free" downloads.** Licence varies per upload and commonly includes
  **attribution and/or NC (non-commercial) terms**; "free to download" is not a licence. The
  project's existing rule (no logins, no marketplace-EULA giveaways, provenance recorded) already
  excludes these.
- **Renderpeople / Human Generator free samples.** Free-tier access is gated behind registration
  and its terms are not a redistribution licence.
- **Anything "inspired by" / traced from a real person's photo.** Derivative works inherit the
  likeness problem; "it's heavily stylised" is not a defence under Art. 152.1 para 1(2), which turns
  on *being the principal object of use*, not on stylisation degree.

**Recommendation with a receipt attached:** replace `antag.png` with a **MakeHuman/MPFB CC0 base
head, sculpted** (or generate a fully synthetic face). That clears C8 and C9 at the root, needs no
account or login — which also closes the standing `HTTP 401` question in the project's asset rules —
and costs one Blender session.

---

## D. Audio

### D11 — Steam Audio: CONFIRMED, Apache-2.0, and it is the answer to the project's 7.1.4 blocker

- **Licence, verified byte-for-byte:** `LICENSE.md` in the repository root is the Apache License,
  11 358 bytes, first lines `Apache License / Version 2.0, January 2004 /
  http://www.apache.org/licenses/` (<https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/LICENSE.md>).
  This matches Valve's 4.5.2 release statement that "the complete source code to the core Steam
  Audio SDK as well as the Unity, Unreal Engine, and FMOD Studio plugins, are available under an
  **Apache-2.0 opensource license**."
- **Not paid middleware.** `README.md` (v4.8.1, <https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/README.md>):
  "Steam Audio supports **Unreal Engine 4.27+**", plus Unity, FMOD and Wwise. A `unreal/` directory
  is present in the repo root. ⛔ Note precisely: it is **not** a stock *engine* plugin — it is a
  third-party plugin you add to the project. That distinction matters and is the same shape of
  correction as A1.
- **What it would replace.** From Valve's user guide, Steam Audio applies "**HRTF-based binaural
  rendering**" to the `AudioSource`, controlled by the `SteamAudioSource` component and the
  `SteamAudioSpatializationSettings` asset; it also does reflection, transmission, pathing and
  scene-driven reverb baking. That is precisely the honest deliverable `docs/topic/audio-and-music.md`
  already concluded is the only option ("the honest deliverable is therefore binaural/HRTF STEREO")
  given the machine's 2-channel WASAPI endpoint. **Steam Audio makes that decision implementable
  instead of aspirational.**

### D11 (cont.) — RTX Audio → UNVERIFIED as a game-audio feature

- **What exists:** "RTX Voice" is a *consumer* runtime plugin that adds a virtual microphone and
  speaker to Windows and does AI noise suppression on voice-chat/stream output (NVIDIA's own
  setup guide: <https://www.nvidia.com/en-us/geforce/guides/nvidia-rtx-voice-setup-guide/>).
- ⛔ **What I could not verify:** any UE5 stock plugin, any spatial-audio/rendering feature under
  the "RTX Audio" name, or the licence terms under which a developer might embed NVIDIA's neural
  audio (the Maxine Audio Effects SDK family) in a shipped game. Third-party blogs describe
  Maxine/RTX Voice pricing as "free to use, no subscription" for *consumers*; that is **not** a
  redistribution grant and must not be read as one. **`UNVERIFIED`.**
- **Do not plan against it.** For this project's goal (spatialised binaural horror audio in a
  packaged build), Steam Audio is the verified, licence-clean path; NVIDIA's audio stack is not a
  verified option for this use.

### D11 (cont.) — "UE 5.8's built-in path tracing for audio" → does not exist; UNVERIFIED as phrased

I searched for it and found **no such feature**. There is **no ray-traced audio renderer in UE 5.8**
— the Path Tracer is a *rendering* mode (A4 above) and touches no audio subsystem. The real audio
systems in the current docs are **AudioModulation** and **Audio Gameplay Volumes**
(<https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-gameplay-volumes-overview>), plus
the legacy Sound Fields / Ambisonics path, and the **Resonance Audio** plugin, which Google has
stopped maintaining and whose own developer guide is still live but is not an Epic-supported UE5
feature (<https://resonance-audio.github.io/resonance-audio/develop/unreal/developer-guide>).

⛔ **`UNVERIFIED`:** whether the `Resonance` plugin is still shipped in the UE 5.8 plugin tree
(it was still discussed on the Epic forums in the UE5 era, <https://forums.unrealengine.com/t/resonance-plugin/256145>).
No UE 5.8 plugin-tree listing was reachable from a primary source in this session. If this matters,
the instrument is the local plugin tree, not the web.

---

## What this lane could not settle, and why

| Gap | Why | What would settle it |
|---|---|---|
| UE 5.8 `ClothGeometryTools.cpp` line-level truth | Epic does not publish source; the only indexed 5.5+/5.6+ mirror is GitHub-DMCA-blocked since 2026-06-05 | The file the engine lane already has on disk. Ask it for `:615-630` and `:845-860` **with the file's own byte count**, and for the `git`/build string in the same directory |
| Whether Reflex is present in *this project's* plugin tree | The web cannot see your install | Read the local `Plugins/` tree. §A1 says the answer is almost certainly "no" |
| Shipping-build path tracing | Not documented by Epic; engine source unreadable here | A Shipping run with the cvars set and a log line |
| Member-State image-right law, and CJEU C-667/21 | Out of scope of this session's fetches; not read | `docs/topic/licensing-and-provenance.md` should keep these as `UNVERIFIED` |
| EDPB Guidelines 3/2019 page-level quote | PDF fetch timed out | Re-fetch the PDF with a longer timeout, or read the equivalent passage in the EDPB's HTML version |
| Resonance Audio in the 5.8 tree | Not observable from the web | Local plugin tree |
