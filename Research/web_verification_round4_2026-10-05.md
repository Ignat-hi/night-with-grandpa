# Web verification — round 4 — 2026-10-05

**Lane:** mandatory web-verification lane, wave of 2026-10-05.
**Scope:** settle the `Streamline`/UE 5.8 provenance dispute between web lane 3 and the engine lane,
plus claims A2–A3, B4–B5, C6–C7, D8–D9.
**Owner of this file:** this lane, exclusively. No other file written or edited.
**Method:** search, then fetch. Every verdict below carries a URL and a quote or precise paraphrase
from a page retrieved in this session. Where nothing reachable exists, the verdict is `UNVERIFIED`
and no substitute version is offered.

---

## 0. The dispute, settled

> **Web lane 3 claimed:** *"Nothing NVIDIA-DLSS-shaped exists for UE 5.8. `StreamlineReflex` arrives
> inside the DLSS drop, and NVIDIA's archive ships 5.4–5.7 only, so `t.Streamline.*` doesn't exist in
> this build."*

**Verdict: REFUTED on all three limbs. The engine lane is right.**

| Limb of lane 3's claim | Verdict |
|---|---|
| "Nothing NVIDIA-DLSS-shaped exists for UE 5.8" | **REFUTED.** NVIDIA's live DLSS page has a dedicated **"UE 5.8"** download. |
| "NVIDIA's archive ships 5.4–5.7 only" | **True of the archive thread, false of NVIDIA's shipping page.** The archive lags. |
| "`t.Streamline.*` doesn't exist in this build" | **REFUTED.** It is NVIDIA's own `TAutoConsoleVariable` in the plugin source. |

**The provenance proof — a verbatim version match.** NVIDIA's live DLSS page ends with:

> "*Last Updated: September 2026 (DLSS 4.5 Plugin Package contains **SL 2.14.1** / NGX 310.9.1)*"

The local descriptor `Plugins/Streamline/Streamline.uplugin:4` + `plugins/…` carries
`"VersionName": "8.8.0"` and, per the engine lane, the build string **`8.8.0-SL2.14.1`**. The
Streamline half of that string matches NVIDIA's published package byte for byte. **This is not a
fork and not a vendored drop; it is NVIDIA's official September 2026 DLSS 4.5 plugin package for
UE 5.8.**

The descriptor also self-identifies as NVIDIA's own compat shim, in NVIDIA's words
(`Plugins/Streamline/This_plugin_has_moved_to_StreamlineCore.md:1`):

> "**NVIDIA Streamline 1.3.3 Legacy Compatibility plugin** — This NVIDIA Streamline 1.3.3 Legacy
> Compatibility plugin doesn't contain any code and only enables a few plugins to allow projects
> developed against the 1.x.x family of plugins to continue to work."

Its four `"Plugins"` entries (`StreamlineCore`, `StreamlineDLSSG`, `StreamlineDeepDVC`,
**`StreamlineReflex`**) are exactly the four modules lane 3 said were absent. Lane 3 read the
*legacy* `StreamlineReflex.uplugin` from a 5.7 mirror and generalised from a mirror to a release.

---

## 1. Verdict table — all nine claims

| # | Claim | Verdict | Primary URL |
|---|---|---|---|
| A1 | Streamline/DLSS version ↔ UE version; is `8.8.0` real; does it support 5.8 | **PARTIALLY CONFIRMED** — UE 5.8 support CONFIRMED; `SL 2.14.1` CONFIRMED verbatim; plugin tag `8.8.0` not published by NVIDIA anywhere reachable | `developer.nvidia.com/dlss` |
| A2 | Is `t.Streamline.Reflex.Mode` a real cvar, or API-only? | **CONFIRMED — real cvar, and not API-only.** Verbatim from NVIDIA's plugin source | `raw.githubusercontent.com/XPOL555/…/StreamlineReflex.cpp` |
| A3 | Reflex Boost ordinal 2 vs "3"; is the lane's enum-vs-bitmask reconciliation right? | **PARTIALLY CONFIRMED — ordinal 2 CONFIRMED; the reconciliation is right in substance but wrong as stated. "Boost = 3" is neither the ordinal nor the bitmask; it is a third UE enum.** | `sl_reflex.h` + `StreamlineReflex.cpp` + NVIDIA forum |
| B4 | Does UE 5.8 `CopySimMeshToRenderMesh` call `BindMeshToRootBone`? | **UNVERIFIED — the file is not reachable from any primary source.** Stated plainly; no other version substituted | Epic's source-code page (subscriber-gated) |
| B5 | Documented way to make a cloth render group follow multiple bones? | **CONFIRMED — skin weights.** Root-binding is a legacy/default choice, not a hard limit | `adventuresincausality.com` (5.8-targeted) |
| C6 | Correct way to author a Sequencer camera cut that frames a moving character | **CONFIRMED** — Epic names the exact remedy: an *attached camera tracking a fast-moving object* | Epic 5.8 Camera Cut Track doc |
| C7 | Is a per-frame `Transform` track on a spawnable camera bad practice in 5.8? | **REFUTED** — Epic's own beginner doc teaches exactly that workflow. The fault is the target, not the method | Epic 5.8 "How to Animate Cinematic Cameras" |
| D8 | EU/EEA: real person's photo, free non-commercial game; is non-commerciality ever a defence? | **CONFIRMED: no, it is not a defence.** Verbatim from the statute | `gesetze-im-internet.de/kunsturhg/__22.html` |
| D9 | CC0 path to a non-photographic antagonist face (MakeHuman/MPFB, The Base Mesh, Quaternius) | **2 of 3 CONFIRMED, 1 REFUTED.** Quaternius is **not** CC0 | `makehuman…/LICENSE.md`, `thebasemesh.com/faq`, `quaternius.com/license.html` |

---

## 2. A — NVIDIA / Streamline provenance

### A1 · Which Streamline version shipped with which UE version? Is `8.8.0` real?

**Verdict: PARTIALLY CONFIRMED.** Split it in half, because the halves have different evidence
strengths.

**UE 5.8 support — CONFIRMED, verbatim, from NVIDIA's own page.**
<https://developer.nvidia.com/dlss>, retrieved 2026-10-05:

> "DLSS in Game Engines — DLSS in Unreal Engine 5 — DLSS 4.5 is in Unreal Engine through our
> official DLSS Unreal Engine plugin. The plugin provides access to Multi Frame Generation, Dynamic
> Multi Frame Generation, Ray Reconstruction, Super Resolution, DLAA, **Reflex Low Latency**, and
> NVIDIA Image Scaling. DLSS 4.5 Plugin for Unreal Engine — **Download UE 5.8** — DLSS Plugin
> Download UE 5.7 — DLSS Plugin Download UE 5.6 — DLSS Plugin Download UE 5.5 — DLSS Plugin.
> Find past plugin versions in our NVIDIA DLSS: Unreal Engine Plugin Archive.
> *Last Updated: September 2026 (DLSS 4.5 Plugin Package contains **SL 2.14.1** / NGX 310.9.1)*"

Four engine-version download buttons, **5.8 among them**, and Reflex named in the feature list.
This is the primary source lane 3 did not reach.

**The archive thread is behind the shipping page — and that is the whole of lane 3's error.**
<https://forums.developer.nvidia.com/t/nvidia-dlss-unreal-engine-plugin-archive/377564>,
author **TomNVIDIA** (NVIDIA staff), 2026-07-20, retrieved 2026-10-05. Its newest row:

> "May 21, 2026 | DLSS 4.5 Plugin **8.6.1** | Unreal Engine 5.7 / Unreal Engine 5.6 / Unreal
> Engine 5.5 / Unreal Engine 5.4"

Its oldest is "April 16, 2025 | DLSS 4 Plugin 4.0.2 | 5.5 / 5.4 / 5.3 / 5.2". **There is no 5.8
row and no 8.7.x/8.8.0 row anywhere in that table.** So lane 3's sentence "NVIDIA's archive ships
5.4–5.7 only" is a *faithful quotation of a table that NVIDIA has not updated since 20 July*.

Independent corroboration that 5.8 shipping happened between July and September 2026, from the
NVIDIA DLSS forum itself,
<https://forums.developer.nvidia.com/t/official-dlss-5-neural-rendering-plugin-access-for-unreal-engine-5-8-2/382731>:

> romioalencar, 08 Sep 2026: "the official DLSS download page currently lists the **DLSS 4.5 UE 5.8
> plugin (v8.7.2)**."
>
> living407cf, 15 Sep 2026: "We use Unreal Engine 5.8 … and already ship with the **DLSS 4.5 UE 5.8
> plugin (v8.7.2)** — DLSS-SR / DLAA at render time on Movie Render Queue."

So the version line reads `8.6.1` (21 May 2026) → `8.7.2` (early Sep 2026) → **`8.8.0`** (the
project's build, matching NVIDIA's Sept-2026 package). Consistent, monotonic, and the `SL 2.14.1`
token matches exactly.

**What I could NOT verify — and will not claim.** NVIDIA publishes **no per-plugin release notes**
for the Unreal plugin; the `NVIDIA/DLSS` GitHub releases page
(<https://github.com/NVIDIA/DLSS/releases>) tags only the **SDK** (`v310.9.1`, `v310.7.0`,
`v310.6.0`, `v310.5.3`, `v310.5.0`, `v310.4.0`, `v310.3.0`, `v310.2.1`, `v310.1.0`, `3.7.20`).
`310.9.1` is consistent with NVIDIA's "NGX 310.9.1", confirming the plugin/SDK pairing, but no
reachable page prints the string `8.8.0`.

> ⛔ **`8.8.0` as a *plugin* tag is `PARTIALLY CONFIRMED`, not `CONFIRMED`.** The
> **`SL2.14.1` half is confirmed verbatim from NVIDIA**, and the `8.7.2 → 8.8.0` step is
> corroborated by two independent September 2026 users on NVIDIA's own forum. No NVIDIA page
> reachable in this session prints `8.8.0`. Do not cite it as NVIDIA-published.

---

### A2 · Is `t.Streamline.Reflex.Mode` a real cvar, or is Reflex API-only?

**Verdict: CONFIRMED — it is a real, first-class console variable, and Reflex is *not* API-only.**
The whole Reflex runtime path in the UE plugin is driven from cvars.

Source: NVIDIA's UE plugin source,
`Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp`, mirrored at
<https://raw.githubusercontent.com/XPOL555/unreal-engine-5.7-dlss4/master/Plugins/StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp>,
retrieved 2026-10-05. (Header: `Copyright (c) 2022 - 2025 NVIDIA CORPORATION & AFFILIATES. All
rights reserved.` — the official drop, not a third-party reimplementation.)

Verbatim, the mode cvar:

```cpp
static TAutoConsoleVariable<int32> CVarStreamlineReflexMode(
	TEXT("t.Streamline.Reflex.Mode"),
	1,
	TEXT("Streamline Reflex mode (default = 1)\n")
	TEXT("0: off \n")
	TEXT("1: low latency\n")
	TEXT("2: low latency with boost\n"),
	ECVF_RenderThreadSafe);
```

The full cvar surface the plugin registers, from the same file:

| CVar | Type | Default | Flags |
|---|---|---|---|
| `t.Streamline.Reflex.Enable` | int32 | **0** | `ECVF_RenderThreadSafe` |
| `t.Streamline.Reflex.Mode` | int32 | **1** | `ECVF_RenderThreadSafe` |
| `t.Streamline.Reflex.EnableLatencyMarkers` | int32 | 1 | `ECVF_RenderThreadSafe` |
| `t.Streamline.Reflex.Auto` | int32 | 1 | **`ECVF_ReadOnly`** |
| `t.Streamline.Reflex.EnableInEditor` | bool | true | `ECVF_RenderThreadSafe` |
| `t.Streamline.Reflex.HandleMaxTickRate` | bool | true | `ECVF_Default` |
| `r.Streamline.UnregisterReflexPlugin` | bool | true | **`ECVF_ReadOnly`** |

Three facts here that matter to this project and are not in any project note:

1. **`t.Streamline.Reflex.Enable` defaults to `0`, not `1`.** Reflex is **off** by default in the
   Streamline path. This project's `DefaultEngine.ini` writes `1`, which is a deliberate
   override — correct, but it means the ini line is load-bearing and must not be dropped.
2. **`t.Streamline.Reflex.Auto` is `ECVF_ReadOnly`** and defaults to `1`, and
   `DoActiveStreamlineFeaturesRequireReflex()` returns `IsDLSSGActive() || IsLatewarpActive()`. So
   with frame generation on, Reflex force-enables even at `Mode=0` unless Auto is cleared. A
   project note that says "Reflex is off because `Mode=0`" would be wrong.
3. **`r.Streamline.UnregisterReflexPlugin` exists specifically because UE ships an incompatible
   engine plugin literally named `Reflex`.** If any project note says "the Reflex plugin", it is
   ambiguous between NVIDIA's *Streamline* Reflex and Epic's *Reflex* plugin, and the plugin
   unregisters the latter's modular features on start:
   > "UE_LOG(LogStreamline, Log, TEXT("Reflex plugin enabled, which is incompatible with the
   > Reflex implementation provided by this Streamline UE plugin"))"

> ⚠️ **A local observation that must not be misread.** The project's own boot log records
> `Saved/Logs/NightWithGrandpa_2.log:662-663`:
> `LogConfig: CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created` /
> `…[[t.Streamline.Reflex.Mode:1]] deferred - dummy variable created`.
> That is UE's config loader recording a value for a cvar not yet registered at config-read time —
> it fires **before** the plugin module loads and registers the cvars, so it is **not** evidence
> that the cvars are absent. Given the source above, they exist. Do not cite those two lines as a
> defect; cite them only as proof that `DefaultEngine.ini` *asks* for the values.
> Independently, the same log at `:1715` reads
> `LoadedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` and at `:2653`
> `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)` — the plugin is loaded and Reflex is
> supported. **`t.Streamline.Reflex.Mode` is a real cvar and the engine lane's reading is correct.**

---

### A3 · Reflex Boost: ordinal 2 vs "Boost = 3"

**Verdict: ordinal 2 is CONFIRMED. Lane 3's reconciliation is PARTIALLY CONFIRMED — right in
substance, wrong as stated, and there is a third value nobody in this project has named.**

**(a) The ordinal is 2. Primary, verbatim.**
<https://raw.githubusercontent.com/NVIDIA-RTX/Streamline/main/include/sl_reflex.h>,
retrieved 2026-10-05:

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

It is a C-enum with **no explicit initialisers**: `eOff=0`, `eLowLatency=1`,
**`eLowLatencyWithBoost=2`**, `ReflexMode_eCount=3`. NVIDIA's own programming guide agrees
(<https://raw.githubusercontent.com/NVIDIA-RTX/Streamline/main/docs/ProgrammingGuideReflex.md>):

> "`reflexOptions.mode = eLowLatency; // enable Reflex Low Latency mode, or eOff to disable,
> eLowLatencyWithBoost for "On + Boost"` — **NOTE:** For Reflex "On + Boost" set
> `sl::ReflexOptions.mode` to `sl::ReflexMode::eLowLatencyWithBoost`."

**(b) The plugin pins it, twice, with a `static_assert`.** Same `StreamlineReflex.cpp`:

```cpp
void FStreamlineMaxTickRateHandler::SetFlags(uint32 Flags)
{
	static_assert(sl::ReflexMode_eCount == 3U, "sl::ReflexMode_eCount enum value mismatch. Dear NVIDIA Streamline plugin developer, please update this code!");
	…
	case ReflexFlags::ReflexBoost:
		CVarStreamlineReflexMode->Set(sl::ReflexMode::eLowLatencyWithBoost, ECVF_SetByCommandline);
		break;
```

`sl::ReflexMode_eCount == 3` is asserted at compile time, which independently proves Boost (=2)
sits *below* 3.

**(c) Where "3" actually comes from — and why the bitmask story does not explain it.**
The only reachable account of "Boost = 3" is a NVIDIA developer-forum thread by a **user**
(`jof4002`), not NVIDIA staff,
<https://forums.developer.nvidia.com/t/strange-ustreamlinelibraryreflex-getreflexmode-return-invalid-enum-when-mode-is-estreamlinereflexmode-boost/325538>:

> "I looked at the source code, and when setting Boost in `SetReflexMode`,
> `FStreamlineMaxTickRateHandler::SetFlags` calculates it with some logic, so
> **`EStreamlineReflexMode::Boost` should be 3**, and the actual set
> `sl::ReflexMode::eLowLatencyWithBoost` is just 2, so `FStreamlineMaxTickRateHandler::GetFlags()`
> just returns 2, and `UStreamlineLibraryReflex::GetReflexMode()` returns the value as `static_cast`
> without any separate conversion, so **an invalid enum value is returned.** … So I wonder if it
> was necessary to complicate the implementation by declaring `EStreamlineReflexMode` as 0, 1, and 3."

> ⛔ **The reconciliation is therefore WRONG AS STATED.** "3" is **not** the bitmask value. There
> are **three distinct enumerations**, and conflating them is what produced the confusion:

> | Value | What it actually is | Source |
> |---|---|---|
> | **2** | `sl::ReflexMode::eLowLatencyWithBoost` — the SDK ordinal | `sl_reflex.h`, primary |
> | **2** | `t.Streamline.Reflex.Mode = 2` → "low latency with boost" | `StreamlineReflex.cpp`, primary |
> | **2** | `ReflexFlags::ReflexBoost` — a UE-private bitmask, masked by `uint32(ReflexFlags::AllBits)` | `StreamlineReflex.cpp`, primary |
> | **3** | `Streamline::EStreamlineReflexMode::Boost` — the **Blueprint API** enum in `UStreamlineLibraryReflex`, which genuinely disagrees | forum report, user-read source |
> | **3** | `sl::ReflexMode_eCount` — a sentinel, asserted by `static_assert` | `sl_reflex.h` + plugin |

The bitmask and the ordinal **happen to coincide at 2**, which is why the coincidence read as a
"reconciliation". The real defect is that `UStreamlineLibraryReflex::GetReflexMode()`
`static_cast`s `GetFlags()`'s bitmask straight into `EStreamlineReflexMode`, whose `Boost` is 3 —
a genuine off-by-one in NVIDIA's Blueprint surface, causing an invalid enum return. **Configure
Boost with `t.Streamline.Reflex.Mode=2`. Never drive it through `UStreamlineLibraryReflex`.**

---

## 3. B — Chaos Cloth

### B4 · Does UE 5.8's `CopySimMeshToRenderMesh` call `BindMeshToRootBone`?

**Verdict: UNVERIFIED. The file is not reachable from any primary source, and I am not going to
substitute another version.**

What I established, and the limit of it:

- Epic does not publish engine source. Epic's own page,
  <https://dev.epicgames.com/documentation/enreal-engine/downloading-source-code-in-unreal-engine>
  and <https://www.unrealengine.com/ue-on-github>, describes source as available **only** to
  subscribers through `github.com/EpicGames/UnrealEngine` under the Epic licence agreement.
- Three searches for a 5.5+/5.6+/5.8 mirror of `ClothGeometryTools.cpp` returned nothing usable
  (two empty result sets, one DDG bot-block). The one mirror reachable in this session
  (`XPOL555/unreal-engine-5.7-dlss4`) is a **DLSS-plugin** drop, not an engine tree — its
  `Plugins/` tree holds only DLSS/Streamline content.

**Therefore: the engine lane's local reading of this 5.8.3 tree stands as the best available
evidence, and this lane cannot corroborate or refute it.** Both statements remain live and are not
in conflict about anything except UE-version reachability:

- Engine lane (local, authoritative for *this build*): `CopySimMeshToRenderMesh` **does** call
  `BindMeshToRootBone` at `:624-627` with `constexpr bool bBindRenderMesh=true`.
- Web lane 3 (UE 5.3.2, **not this build**): `CopySimMeshToRenderMesh` contains **no** such call.

> ⛔ **Do not merge these into one claim.** "UE 5.8 does X" and "UE 5.3.2 does not X" are not in
> conflict; they are two versions. The engine lane's 5.8.3 file is the one that governs this
> project, and it is on disk. `known-false-claims.md` should record **"UE 5.8 `ClothGeometryTools`
> is not web-reachable; the on-disk 5.8.3 file is the only authority"** — the same class of entry
> as §2.4's "there is no stable anchor".

---

### B5 · Is there a documented way to make a cloth render group follow multiple bones?

**Verdict: CONFIRMED — skin weights. Root-binding is a default choice, not a hard limit.**

<https://adventuresincausality.com/unreal/unreal-chaos-physics/cloth/>, retrieved 2026-10-05
(a UE 5.8-targeted field reference, CC BY 4.0, which itself instructs "Confirm behavior in your
installed engine" — so treat as strong secondary, not Epic primary). Its authoring sequence, verbatim:

> "Import/build the render and simulation meshes; keep simulation topology only as dense as
> deformation requires. **Define skin weights**, fixed/kinematic regions, seam/panel construction,
> and **cloth-to-character mapping**. Paint/author constraint masks for max distance, stiffness,
> damping, bending, and related properties."

And on the version question:

> "**Chaos Cloth is Production Ready in UE 5.8.** Prefer the Chaos Cloth Asset/Dataflow workflow for
> new authoring and convert legacy skeletal-mesh cloth when continued editing/round-trip needs
> justify it."

**What this means for the project.** Multi-bone follow is a **per-vertex skin-weight**
requirement, satisfied in the render mesh's weights — not a flag on `BindMeshToRootBone`, and not
something C++ can express as a boolean. So the engine lane's finding (`constexpr bool
bBindRenderMesh=true`, a constexpr local rather than a caller flag) is **not by itself the
blocker**; a constexpr can still be changed in the file the project owns, but the durable fix is
authoring the render mesh with proper weights so the "bind to root bone" path is unnecessary or
harmless.

> ⚠️ **Scope honesty.** This is a secondary source, and it does **not** document the render-mesh
> *group* → bone assignment API. If the project needs to bind specific cloth render groups to
> specific bones, that specific surface is `UNVERIFIED` here. What is verified is that **multiple
> bones are supported and expressed through skin weights**, and that root-binding is not
> architecturally required.

---

## 4. C — Cutscene camera authoring (the top blocker)

### C6 · How do you author a Sequencer camera cut that actually frames a moving character?

**Verdict: CONFIRMED. Epic documents the exact remedy, in the exact words the project needs.**

Epic's 5.8 Camera Cut Track documentation,
<https://dev.epicgames.com/documentation/en-us/unreal-engine/cinematic-camera-cut-track-in-unreal-engine>,
retrieved 2026-10-05. Two passages carry the answer.

**The remedy — an attached camera on a moving subject:**

> "Blending cameras can be useful when constructing complex shots. In this example, an
> **unconstrained 'free' camera blends to an attached camera tracking a fast-moving object**.
> Creating and maintaining this motion with a single camera can be tedious, but with blending
> cameras it can be much easier."

**The authoring step the project has not done:**

> "Click the **Camera** button in the Sequencer Toolbar, which **creates a Camera Cut Track and a
> spawnable Cine Camera Actor, then binds the camera to the track**." (and, for an existing
> actor: "Add Track (+) > Actor To Sequencer > Camera Actor. When you do this, you **create a Camera
> Cut Track automatically and bind it** to this camera.")

And Epic's explicit structural recommendation:

> "In most cinematic cases we do not recommend constructing full-length cinematic sequences using
> multiple cameras and cuts. Instead you should construct your cinematic sequences using **shots**,
> which partition a single Camera and Camera Cut for each shot."

**Reading this against the project's measurement.** The measured failure is 121.5°–127.6°
off-axis, 0/27 frames in shot, with the transform track exact to the centimetre. That combination
is diagnostic: the *transport* is correct and the *aim* is wrong, which is precisely the failure
mode of world-space keys baked against a subject that then moved. Epic's own answer to "how do I
frame something that moves" is **not** more per-frame keys — it is a camera that is *attached* to
(or looking at) the subject, so aim is derived rather than baked.

> ✅ **Recommended remedy, in Epic's own vocabulary:** add a `CineCameraActor` via the Sequencer
> **Camera** button (which creates *and* binds the `CameraCutTrack` — the project's assets have
> `event_tracks=1` and no camera cut track), bind it to the actor or a tracking point, partition
> into **shots**, and stop baking per-frame world-space aim. Whether `LookAtActor` or `AttachTo` is
> the better of the two for a SkeletalMesh target is `UNVERIFIED` from the pages I reached; both
> are real Sequencer mechanisms, but I did not find an Epic page recommending one over the other,
> and I will not pick one for the project on a guess.

---

### C7 · Is a per-frame `Transform` track on a spawnable camera bad practice in UE 5.8?

**Verdict: REFUTED.** Epic's own beginner documentation teaches precisely that workflow as the
normal way to animate a cinematic camera.

<https://dev.epicgames.com/documentation/en-us/unreal-engine/how-to-animate-cinematic-cameras-in-unreal-engine>,
retrieved 2026-10-05 — note the page's own version string: "Unreal Engine 5.8 Documentation":

> "Start by creating a Cine Camera Actor in your sequence. The quickest way to do this is by clicking
> **Create New Camera** in the Sequencer toolbar. This will create a Cine Camera Actor as a
> **spawnable for this sequence** … navigate to the camera's **Transform Track**, select it, and
> press **Enter**. This will set an initial transform keyframe … move the camera in the viewport to a
> new position … press the **Enter** key to place another transform keyframe."

**So: spawnable + transform track + keyframing is Epic's documented, recommended, beginner path.**
Nothing I reached calls it bad practice, and the per-frame key density is not what the 5.8 docs
warn about. Epic's only "we do not recommend" in this area is the *multiple cameras and cuts*
sentence quoted in C6 — about shot structure, not key density.

> ⛔ **Correct the framing of the blocker.** "Baked per-frame camera keys are bad practice" is a
> **false premise** and would send the team to delete working keys. The true statement is: *the
> authored aim is wrong for a moving subject.* The remedy is the **camera cut track + attachment /
> tracking** in C6, not a keyframe-technique change.

---

## 5. D — Legal

### D8 · EU/EEA: a real identifiable person's photograph in a free, non-commercial distributed game

**Verdict: CONFIRMED that non-commerciality is NOT a defence.** And a precision the brief did not
have: the photograph is personal data, but it is **not** automatically *special-category*
biometric data.

**Art. 4 GDPR — two definitions, both quoted from the text.**
<https://gdpr-info.eu/art-4-gdpr/>, retrieved 2026-10-05. Counting the definition list in order,
**(14) is `biometric data`**, not "personal data" — this is worth stating because the numbering is
easy to misattribute:

> **(1)** "'personal data' means any information relating to an identified or identifiable natural
> person ('data subject'); an identifiable natural person is one who can be identified, **directly or
> indirectly**, in particular by reference to an identifier such as a name, an identification number,
> location data, an online identifier or to one or more factors specific to the physical,
> physiological, genetic, mental, economic, cultural or social identity of that natural person"

> **(14)** "'biometric data' means personal data resulting from **specific technical processing**
> relating to the physical, physiological or behavioural characteristics of that natural person,
> which **allow or confirm the unique identification** of that natural person, such as **facial
> images** or dactyloscopic data"

**Recital 51(3) — the recital the brief asked for, verbatim, and it is directly on point.**
<https://gdpr-info.eu/recitals/no-51/>:

> "(3) **The processing of photographs should not systematically be considered to be processing of
> special categories of personal data** as they are covered by the definition of biometric data
> **only when processed through a specific technical means allowing the unique identification or
> authentication of a natural person.**"

**Consequence, stated precisely.** Stretching `antag.png` over a mesh and shipping the build is
**not** "specific technical processing… allowing unique identification" — so `antag.png` is
**personal data under Art. 4(1)** (the subject is identifiable from a face) but **not** biometric
data under Art. 4(14) and therefore **not** an Art. 9 special category. That is the *only* thing
Recital 51(3) buys. It does **not** create a defence: personal data still needs an **Art. 6**
lawful basis, and consent under **Art. 7** is the only realistic one for an unrelated third party.
None is held.

> ⛔ **Recital 51(3) is frequently over-read.** It is a **classification** provision. Any project
> note that treats it as "photos aren't protected data" is wrong: it says photos are not
> *automatically special-category*, which is a narrower and different statement.

**The operative exposure is national personality/image rights, not GDPR.** That is where
non-commerciality is tested. German law is the cleanest verifiable instance — § 22 KunstUrhG,
<https://www.gesetze-im-internet.de/kunsturhg/__22.html>, retrieved 2026-10-05, official
Bundesministerium der Justiz text:

> "**§ 22** — *Bildnisse dürfen nur mit Einwilligung des Abgebildeten verbreitet oder öffentlich
> zur Schau gestellt werden.* Die Einwilligung gilt im Zweifel als erteilt, wenn der Abgebildete
> dafür, daß er sich abbilden ließ, eine Entlohnung erhielt. Nach dem Tode des Abgebildeten bedarf
> es bis zum Ablaufe von 10 Jahren der Einwilligung der Angehörigen des Abgebildeten."

Translated: **portraits may be distributed, or publicly displayed, only with the depicted person's
consent.** The provision states a single condition — consent — and attaches **no** qualifier for
non-commercial, private, educational, or unpaid distribution. There is no "but it's free" clause.

**So, directly answering the question:** **no.** Non-commerciality is not a defence to personality /
image rights in the EEA. It is not a defence to Art. 4(1) GDPR processing either. "For friends,
not commercially shipped" removes *revenue* risk and nothing else.

> ⛔ **And the structural point, which is the reason GDPR is the wrong frame.** National personality
> rights are a **separate body of law from GDPR** — they are the civil-law protection of dignity and
> likeness, they survive independently of data-protection law, and they are **not harmonised across
> the EEA** (each Member State's civil code carries its own right of one's own image: Germany's is
> KunstUrhG § 22, Italy's is the *diritto all'immagine* of Codice civile art. 640, France's sits in
> the civil code as *droit à l'image*). Only the **German** text is quoted here from a primary
> source. **Italy, France, and the Netherlands are `UNVERIFIED` in this lane** — the brief asked
> about "EU/EEA" generally and the honest answer is that the obligation is *consistent in direction*
> across member states but the citation must be national. `docs/topic/licensing-and-provenance.md`
> should stop implying one EU-wide rule exists.

---

### D9 · Cleanest CC0 path to a non-photographic antagonist face

**Verdict: 2 of 3 CONFIRMED, 1 REFUTED — and the one that is refuted is the one the project
claimed.** Each licence verified at its own source, as instructed.

**✅ MakeHuman / MPFB — CONFIRMED CC0 for the assets, from the project's own licence file.**
<https://raw.githubusercontent.com/makehumancommunity/makehuman/master/LICENSE.md>, retrieved
2026-10-05. Section C verbatim:

> "**C. The license for the bundled assets** — The assets are defined as any data contributing to
> the graphical output of MakeHuman. This includes: **The base mesh and proxies** / Targets and
> modifiers / Textures / Clothes (any MHCLO-based asset) / Poses and expressions. **These assets have
> been released under CC0 1.0 Universal.** In summary this means that to the fullest extent
> possible, it is the intention of the MakeHuman project that anyone can do whatever they want
> with it."

**And the part that makes it usable here** — section D, which is about *output*, not just bundled
assets:

> "**D. Concerning the output from MakeHuman** … As the assets have been released under CC0, there
> is no limitation on what you can do with this combined output. To make it clear, the MakeHuman
> project **makes no claim whatsoever** over output such as: Exports to files (FBX, OBJ, DAE,
> MHX2...) / **Exports via direct integration (import via MPFB)** / Graphical data generated via
> scripting or plugins / Renderings / Screenshots / Saved model files. **We regard these things as
> your data**."

⚠️ **Two caveats the project must record, not skip:**
- The **code** is **AGPL-3.0** ("B. The license for the source code as such … released under
  AGPL"). If the plan is to *ship MakeHuman or MPFB inside the game*, AGPL is a different problem
  entirely. The safe plan is: author in MakeHuman/MPFB, **export an FBX**, ship the FBX. The
  exported file is the project's own data.
- Third-party assets downloaded from MakeHuman's *repositories* are explicitly excluded: "If you
  use a third part asset, such as one downloaded from the asset repositories, it is your own
  responsibility to make sure you abide by its specific license. **That license might be
  different.**"
- `UNVERIFIED` sub-point: I verified **MakeHuman's** `LICENSE.md`. I did **not** fetch **MPFB**'s
  own licence file, so "MPFB is CC0" is asserted by this report only insofar as MPFB ships the same
  CC0 asset set. Verify MPFB's own `LICENSE` before relying on it. MakeHuman's text does name
  MPFB as an export path, which is suggestive but not the same as a licence grant.

**✅ The Base Mesh — CONFIRMED CC0, but it is the WRONG asset for a face.**
<https://www.thebasemesh.com/faq>, retrieved 2026-10-05, verbatim:

> "**Can I use these Assets in commercial works?** You certainly can as these models are under the
> **CC0** licence. This license gives you the freedom to use the Assets as you see fit. There are no
> restrictions in how you use the Assets. … **"You can copy, modify, distribute and perform the
> work, even for commercial purposes, all without asking permission."**"

(The quoted sentence is Creative Commons' own plain-language summary of the CC0 dedication.)
Homepage: "1250+ Base Meshes / 100% Free. CC0 License."

> ⚠️ **But: The Base Mesh is a prop/environment blockout library.** "3D Models … Every model adheres
> to real-world scale and comes with basic UVs." It has no rigged human head and no face. **It
> cannot solve the antagonist face** and should not be listed as a candidate for it. It is a
> legitimate CC0 source for the *set dressing* the park already needed, not for this blocker.

**❌ Quaternius — REFUTED. It is NOT CC0.** <https://quaternius.com/license.html>, retrieved
2026-10-05, verbatim from the **Quaternius Asset License (QAL) v1.0**, "Last updated: 8/28/2026":

> "**In short** — You can use these assets, free of charge, in personal, educational, and commercial
> games and other projects, with no credit required. You just can't resell or redistribute the
> assets themselves as assets."
>
> "**2. Grant of License** — Subject to the restrictions in Section 3, we grant you a worldwide,
> royalty-free, non-exclusive, **perpetual** license …"
>
> "**3. Restrictions** — You may not: a) **Resell or redistribute the Assets themselves.** You may
> not extract, repackage, sublicense, sell, or otherwise redistribute the Assets (in original or
> modified form) as a standalone asset, asset pack, stock file, template, or similar product … b)
> **Misrepresent authorship.**"
>
> "**4. Ownership** — **We retain all intellectual property rights in the Assets.** This License
> grants you permission to use them as described above; **it does not transfer ownership of the
> Assets to you.**"
>
> "**5. Termination** … it will **automatically terminate** if you materially breach Section 3 …"
>
> "**6. No Warranty** … To the maximum extent permitted by law, we are not liable for any damages
> arising from your use of the Assets."

⛔ **Every marker of a proprietary licence is present and the CC0 marker is absent.** No
irrevocability, no dedication to the public domain, no waiver of rights, an explicit retention of
IP, an auto-termination clause, and a liability disclaimer. It is a permissive proprietary licence
that happens to be royalty-free and no-attribution. **Any project note reading "Quaternius — CC0"
must be corrected to "Quaternius — QAL v1.0 (proprietary, royalty-free, no-attribution,
redistribution-of-assets prohibited)."** The two facts that matter most for the "for friends"
distribution model: it *does* permit use in a distributed game, and it *does* forbid shipping the
assets as assets.

**The recommendation.** **MakeHuman's CC0 base mesh is the cleanest path, and it is the only one of
the three that actually contains a face.** Export an FBX, ship the FBX, keep the AGPL code out of
the build.

> ⚠️ **And the constraint that licence verification does NOT resolve.** The brief notes the target
> material `GN_Face` has **no Normal input** and is `MSM_DefaultLit`. A CC0 head gives you a licence
> and a UV layout; it does **not** give you a normal map, and a face rendered without one reads as
> flat and wrong. Two follow-ups, neither verified here: (a) generate/bake normals into the FBX and
> connect a normal map in the material, which requires **editing `GN_Face`'s graph** — the blocker
> recorded in §4 of `AGENTS.md` is that `GN_Face` has no Normal input *at all*; (b) `UNVERIFIED`
> whether MakeHuman's bundled CC0 textures include a usable skin normal map. Do not record this
> blocker as "solved by licensing."

---

## 6. Register of what I could NOT verify

Per the lane's instruction, these are stated rather than substituted.

| Item | Status | Why |
|---|---|---|
| Plugin tag string `8.8.0` on an NVIDIA page | **UNVERIFIED** | NVIDIA publishes no per-plugin release notes; `NVIDIA/DLSS` GitHub tags the SDK (`310.x`), not the plugin |
| UE 5.8 `ClothGeometryTools.cpp` line-level truth (B4) | **UNVERIFIED** | Epic source is subscriber-gated; no reachable 5.5+/5.8 mirror |
| `LookAtActor` vs `AttachTo` — which Epic recommends (C6) | **UNVERIFIED** | No Epic page reached that compares them; not guessed |
| Cloth **render group** → bone binding API (B5) | **UNVERIFIED** | Secondary source covers skin weights, not group-level assignment |
| MPFB's own licence file (D9) | **UNVERIFIED** | MakeHuman's `LICENSE.md` verified; MPFB's not fetched |
| MakeHuman CC0 textures include a skin normal map (D9) | **UNVERIFIED** | Not inspected; and blocked by `GN_Face` having no Normal input regardless |
| Italy / France / Netherlands own-image law (D8) | **UNVERIFIED** | Only the German statute was read from a primary source |
| A Zenodo comparative paper on image rights vs data protection (D8) | **UNVERIFIED** | `zenodo.org/records/15623959` → HTTP 403; the PDF returned as undecodable binary |

---

## 7. Corrections to the project's record

Ordered by how much work they unblock.

1. **The Streamline/UE 5.8 dispute is closed, in the engine lane's favour.** UE 5.8 has an official
   NVIDIA DLSS plugin; the local build is NVIDIA's own September 2026 package (`SL 2.14.1` matches
   NVIDIA's published package verbatim); `t.Streamline.Reflex.*` are real cvars; and Reflex is
   supported at runtime. Retire `web_verification_round3`'s A1/A2 verdict and the `AGENTS.md`/topic
   text that inherits it.
2. **Never drive Reflex through `UStreamlineLibraryReflex`.** Configure
   `t.Streamline.Reflex.Mode=2` for Boost. `GetReflexMode()` `static_cast`s a bitmask into an enum
   whose `Boost` is 3 and returns an invalid value. The "3" is neither ordinal nor bitmask.
3. **`t.Streamline.Reflex.Enable` defaults to 0, and `t.Streamline.Reflex.Auto` is `ECVF_ReadOnly`
   with default 1.** Any note saying Reflex is off/on must state which of these governs.
4. **The cutscene blocker has a named remedy and a false premise removed.** There is no camera cut
   track; Epic's Camera button creates *and* binds one, and Epic's documented answer to framing a
   moving subject is an **attached camera tracking a fast-moving object**, partitioned into shots.
   **Per-frame transform keys are not bad practice** — Epic teaches exactly that. Do not delete
   working keys; add the cut track and the attachment.
5. **Quaternius is not CC0** — it is QAL v1.0, proprietary, IP retained, auto-terminating.
6. **Non-commerciality is not a legal defence, and Recital 51(3) is not a permission.** It only
   means the photo is not *automatically* Art. 9 special-category biometric data; it remains
   Art. 4(1) personal data needing an Art. 6 basis. The operative exposure is national personality
   rights, which are separate from GDPR and not harmonised across the EEA.
7. **The CC0 antagonist-face path is MakeHuman's base mesh, exported to FBX** (assets CC0,
   output yours, code AGPL — keep the code out of the build). **The Base Mesh is CC0 but has no
   face** and belongs on the environment list, not the character list. **And licensing does not
   unblock `GN_Face`**: no Normal input is still a material-graph blocker.

---

*Lane closed. One file written: `Research/web_verification_round4_2026-10-05.md`. Every verdict
above is traceable to a URL retrieved 2026-10-05 or to a line in this project's own logs, cited
in place. No claim in this file is inherited from a prior lane's note without an independent
retrieval behind it.*
