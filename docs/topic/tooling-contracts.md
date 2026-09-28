# Tooling and MCP contracts

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`build-and-toolchain.md`](build-and-toolchain.md) · [`known-false-claims.md`](known-false-claims.md)

## 1. The five MCP tool contracts

The editor MCP is the project's primary instrument. **Each of these cost hours, and each is a
class, not a one-off.** Log citations: `BUILD_REPORT.md` §0.13.4.

| # | Contract | Why it costs hours |
|---|---|---|
| **1** | **`set_properties`: `values` is a JSON *string*, not an object — and the call is all-or-nothing** | A dict is accepted-shaped and silently ignored, or throws far from the call site. The failure reads as "the property did not change", which is **indistinguishable from a read-only property**. A partial batch does not partially apply — it is accepted whole or refused whole, so one bad entry silently takes down the other 26 |
| **2** | **Array arguments are mangled on direct tool calls; the programmatic toolset is required** | Proven by the shape of the log: **every single** MCP dispatch in `NightWithGrandpa.log` went through `editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script` — `log:3196`, `:3214`, `:3255`, `:3289`, `:3291`, `:3294`, `:3299`, `:3301`, `:3304`, `:3327`, `:3329`, `:3334`, `:3355`, `:3393`, `:3398`, `:3428`, `:3430`, `:3436`, `:3443`, `:3445`, `:3450`, `:3477`, `:3630`, `:3684`, `:3840`, `:3843`, `:3845`, `:4165`, `:4168`, `:4173`, `:4175`, `:4177`, `:4179`, `:4187`, `:4192`, `:4195`, `:4199`, `:4206`, `:4214` — plus two `get_execution_environment` probes at `log:3191` and `:3837`. **Zero direct `ActorTools.*` / `ObjectTools.*` dispatches.** Use the toolset; do not fight the marshalling |
| **3** | **`CaptureViewport` requires all six `annotations` keys** | A partial object fails the schema, and **the returned image is a *different frame* than the one you asked for.** `Research/GAMEPLAY_LOOP.md:895` — *"**requires** both `captureTransform` **and** `annotations`; zero the annotations for a clean frame; parse `content[0].text` as JSON → `returnValue.image.data`"* |
| **4** | **Light properties live on the COMPONENT, not the actor** | `DirectionalLight_0` has no `Intensity`; `DirectionalLightComponent_0` does. `log:3305`, `:3308`, `:3311` show the actor-level read failing on three `StaticMeshActor` components for exactly this class of property, and `log:4297` / `:4303` show the MCP honestly reporting `ForwardShadingPriority` as unreadable **on the actor** |
| **5** | **Both levels' `PostProcessVolume` are `bUnbound`, so brush size is irrelevant** | The instinct is to resize the brush; the flag makes the volume apply everywhere and the size is a red herring. `BUILD_REPORT.md` §0.4 recorded `bUnbound = true, bEnabled = true` live in PIE, and `CLAIMS_LEDGER.md:1267` re-read it from the same level. **Touching the brush changes nothing and looks like it did** |

> **`get_properties` is the same contract as `set_properties` in both directions:** it returns a
> **JSON string, not a dict**, and it is **all-or-nothing per call**. A caller that treats the
> return as a mapping either raises far from the call site or silently reads `None` for every
> field — which then looks like "the property is unset", a different and equally wrong
> conclusion. **Parse it; do not index it.**

## 2. The two that behave like contracts

### 2.1 ⛔ `set_actor_transform` treats OMITTED fields as IDENTITY

**This is the most destructive tool trap in the project.**

The tool does not merge: a field you leave out is **not** "leave it alone", it is **"set it to
identity"** — location (0,0,0), rotation 0, scale 1.

**A scale-only call therefore silently zeroed 27 factory actors' locations and rotations.** The
call returned success. Nothing in the log said otherwise. The damage is invisible until someone
looks at the level.

**Rule: always send the complete transform.** Read the current transform first, change only the
field you mean, and send all of it back. This is why the actor-scale counts in
[`levels-and-art.md`](levels-and-art.md) §1 are unconfirmed — the counters were the same class
of operation, and the current boot log has no `set_actor_transform` dispatch at all to audit,
because every MCP call went through `execute_tool_script`, whose arguments are not logged.

### 2.2 ⛔ Actor paths must use the world's real outer name, or you get `null` — not an error

Reading `/Game/GrandpaNight/Maps/L_ParkNight.PersistentLevel.StaticMeshActor_8` returns, **for
every actor in the level**, `Не удалось найти объект 'Object /Game/GrandpaNight/Maps/
L_ParkNight.PersistentLevel'` followed by `… is not valid Actor for property 'actor'` —
`log:3847` through `log:4147` and beyond, **~60 consecutive failures**, including
`RecastNavMesh-Default` (`:3921`), `NavMeshBoundsVolume_0` (`:3916`), `PlayerStart_0` (`:3868`)
and every `StaticMeshActor_0..39`. **The tool returns `null`, not an error.**

The form that works is the PIE one recorded in `BUILD_REPORT.md` §0.9:
`…UEDPIE_0_L_ParkNight…GNCharacter_0`.

> **A batch that "succeeds" with nulls is not a batch that worked.** If you are about to write 19
> or 27 actor scales through this path, check the return value of the **first** call before
> letting the batch run.

## 3. Capture correctness — the exposure trap

`CaptureViewport` renders **one instantaneous frame**. `r.DefaultFeature.AutoExposure` is ON and
both `PostProcessVolume_0`s override nothing tonal, so the eye has not converged and the frame
reflects the eye's history, not the scene.

**Any brightness or "is it too dark" judgement requires: hold the camera still → let the editor
tick (sleep ≥10 s, or take 3+ successive captures) → use the LAST capture → only then read.**
Cheap programmatic settle check: capture the same pose three times and compare byte sizes; if
they differ materially, exposure is still moving.

This is what invalidates the "park sky is 86.7-89% pure black" and "factory ~95% black" figures.
Full table and A/B: [`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](../../Research/CAPTURE_EXPOSURE_ARTIFACT.md).

**Second capture rule:** `CaptureViewport` returns the **editor** level viewport — an axis gizmo
is visible in its output — so it **can never show UMG**. Evidence about gameplay must come from
`CaptureEditorImage` with the Message Log window closed, because the log reopens on the material
warnings and covers the lower viewport. Two "no subtitle" readings were capture framing, not
code; the `[GNSubtitle] line bound: bound=1 chars=25` log line is what actually settled it.

## 4. Parameter-name traps found the same way

The same class of error, three times, and each produced fake evidence:

- **`set_actor_transform` no-ops because the param is `xform`, not `transform`.** The
  diagnostic light never moved, so its bulb sprite sat exactly between camera and face, and a
  blown-white blob was mis-read as "the face". The 753×544 captures are 753×544 regardless of
  subject. `Research/CLAIMS_LEDGER.md:1319`.
- **`AssetTools.get_dependencies` — the param is `asset_path`, not `assetPath`.**
- **Sketchfab API — the fields are `isDownloadable` / `isProtected` / `price` / `source` /
  `pbrType`**, not `downloadable` / `isFree`. A first probe with the wrong names returned
  nothing, which reads as "no such asset". See [`levels-and-art.md`](levels-and-art.md) §5.4.

**General rule: a tool call that returns an empty result has more often been called with the
wrong parameter name than asked a question the data cannot answer.** Check the name before
concluding anything from the silence.

## 5. Two wrong-camera readings that cost real time

From the same session, `Research/CLAIMS_LEDGER.md:1313-1318`:

- **Look-at yaw computed backwards.** `yaw = atan2(dx, dy)` is used; UE is
  `yaw = atan2(dy, dx)` (yaw 0 = +X). For about six captures the camera was aimed *away* from
  Grandpa and the frames were near-black (mean luminance 3.5–4.0). Twice the operator told
  themselves "he's too dark" when in fact **he was not in the shot at all.** Fixed with an
  explicit `SetCameraTransform` + `GetCameraTransform` read-back and a correct look-at helper.
- **Lesson, generalised: a dark frame is not evidence of a dark object.** Combined with §3, the
  rule is: *an odd capture is a camera bug until proven otherwise, and a brightness reading is
  meaningless until exposure has settled.*

## 6. Blender sandbox

`execute_blender_code` blocks `os`, `subprocess`, `open()`. Scripts are **bpy / bmesh /
mathutils / math / json only**. Generate meshes with primitives positioned by bone coordinates
(`pts(bone)` → head/tail_local) rather than by file IO.

> ⚠ **One Blender 5.2 gotcha worth keeping:** `key()` must apply the pose **before**
> `keyframe_insert` — otherwise every fcurve comes out zero (slotted actions). This cost a pass.

Server: `127.0.0.1:9876`, registered as `blend-ai`. See
[`build-and-toolchain.md`](build-and-toolchain.md) §5 and
[`ai-and-npc.md`](ai-and-npc.md) §3.

## 7. The VLM gate — retired as a gate, still available as a tool

**Since 2026-09-25 the orchestrator judges renders with native vision via `read`.**
`ask-eyes.ps1` / `llama-server` are no longer the mandatory image gate. The owner's rule *"use
eyes after every iteration"* is stronger than and above any stand — it is satisfied by native
vision, and a render must **not** be wrapped in a third-party VLM just to "pass the gate": the
gate is now the orchestrator.

**Before any render goes on trial: `view_selected` + MATERIAL shading.** This rule did **not**
expire with the gate — the first qwen3-vl look at `viewport_v5` returned garbage because it was
an unframed viewport, not because the scene was bad.

Setup, launch command, VRAM policy and the Ollama limitation are in
[`build-and-toolchain.md`](build-and-toolchain.md) §5.

## 8. Agent coordination — see `AGENTS.md` §2.1

The **8-agents-per-wave** rule, single-owner file paths, the single editor lane, the
build-green gate, and the no-abandoned-lane rule are all in `AGENTS.md` §2.1. They belong at the
top because they govern every wave, not because they are a tooling detail.

**The failure they exist to prevent, recorded so it is not repeated:** two agents concurrently
edited `GNCharacter.*` and `GrandpaNightGameMode.*`; and a PowerShell batch edit collapsed a
nested array and destroyed two test files. **Ownership is not ceremony — it is the whole rule.**
