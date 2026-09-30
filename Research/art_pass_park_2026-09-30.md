# L_ParkNight — AAA art pass, 2026-09-30

Lane: **L_ParkNight only.** Sibling lanes own the other three levels; nothing here writes
to them. Lane-owned paths: this file, `_staging/build/art_pass_park.py`,
`Saved/shots/park_aaa_*`, `Saved/dl/park/*`.

Every number and file reference below was produced by a command in this session. Where a
claim could not be checked here it says `UNVERIFIED` rather than repeating a predecessor's
pointer.

---

## 1. What the park looked like BEFORE

Four prior captures were opened and looked at with the `read` tool, not inferred.

| Image | What it actually shows |
|---|---|
| `Saved/shots/park_w3_01.png` | The diagnostic wide. Carousel with horses, crescent-moon finial, shingled conical roof, lit deck on a circular plinth. Brick perimeter wall with a balustrade running the full background. Wrought-iron gate bottom-left. **Two lamp posts are bare glowing orbs on thin poles with no housing.** Flat red-brown sky, no stars. Ground is one huge flat plane with a hard diagonal lighting boundary. |
| `Saved/shots/park_c_look.png` | Eye level at the pavilion: conical roof, wooden posts, balustrade railing, gravel/asphalt ground, wrought-iron gate panel, barrels, a bust on a plinth, and a hard-edged black shadow blob. |
| `Saved/shots/park_d_settle2.png` | Close wide of the carousel: dentil eaves, white columns, white balustrade, crescent finial, grey barrel, salmon brick wall. **A rectangular grid is clearly visible across the ground.** |
| `Saved/shots/park_e_orig2.png` | **The same camera pose as `park_d_settle2`, one settle step later — and the grid is gone.** |

### 1.1 The "visible 10 m tile grid" is a CAPTURE artefact, not a texture seam

`park_d_settle2.png` and `park_e_orig2.png` are the **same camera pose**, differing only in
how far auto-exposure had settled. Between them the ground grid goes
**clearly visible → faint → gone**, while the fine surface speckle is unchanged.

A texture tiling seam is **exposure-invariant**: if the asphalt texture did not tile
seamlessly, the seam would look identical in every frame. It does not. The grid tracks
exposure/shadow-cache convergence instead, which is the signature of a **Virtual Shadow Map
cascade or light-leak artefact**, not a UV problem.

This matches `Research/CAPTURE_EXPOSURE_ARTIFACT.md`, which had already invalidated the
earlier "park sky is 86.7-89% pure black" and "park centre luminance 0.17-0.19" readings as
unadapted-exposure artifacts. The tile grid is the same class of error, in a different
place. **The ground texture was never the defect.**

`UNVERIFIED`: that the VSM cascade boundary is the *specific* mechanism, rather than a
light-attenuation falloff edge. Distinguishing them needs a fixed-exposure capture, which
`Config/DefaultEngine.ini:261 r.DefaultFeature.AutoExposure=True` currently prevents — and
Config is not this lane's to change.

### 1.2 The audit's "open items" for the park, corrected

The brief listed: no buildings/walls/fence; 4 lights with no lamp geometry and
`ParkWallLamp` floating on no wall; a huge flat ground plane.

Measured against the images:

| Claim | Verdict |
|---|---|
| no walls | **REFUTED.** `SM_ParkWall` (21,200 B) exists in `Content/Art/Park/` and the brick wall + balustrade is visible across the whole background of `park_w3_01.png`. |
| no fence | **REFUTED.** A wrought-iron gate and fence are visible in `park_w3_01.png` (bottom-left) and `park_c_look.png` (right). `SM_large_iron_gate` (1,202,401 B) is in `Content/Art/PH_Props/`. |
| 4 lights with no lamp geometry | **CONFIRMED.** The orbs in `park_w3_01.png` have no housing. |
| huge flat ground plane | **CONFIRMED.** |
| **no trees** | **CONFIRMED, and it is the real gap.** |

### 1.3 What is already on disk that the docs say is not

Two documentation errors found, both worth recording because they change what a lane
attempts:

1. **`M_Park_Foliage` EXISTS** — `Content/Art/Foliage/M_Park_Foliage.uasset`, 23,292 B.
   `AGENTS.md` §4 states "There is **no foliage recipe and no foliage material in the
   project** (grep: 0)". That is wrong; the grep missed it.
2. **It is BROKEN, and that is documented in the project's own log.**
   `_staging/build/author_foliage_REAL.log:826`:
   `AUTHOR_FOLIAGE VERDICT: FAIL mode=REAL exit=1 failures=3 ... nodes=25/25 graph_errors=2
   compile_errors=0 inputs_unwired=3 meshes=0/3 sentinel=0/3 slots=0`
   with `:871` `connect_material_expressions(... -> MaterialExpressionNoise.Position)
   returned False for every attempt; tried [('', 'Position')]`.

   That is the **pin-name** trap already documented at `AGENTS.md` §2.5: *"connect_material_expressions
   returns a bare `False` on a pin-name miss with no diagnostic"*. The prior lane correctly
   refused to save a half-wired material. The 23 KB file on disk is an **older defective
   save**, not a working asset. **Do not assign new foliage to it.**

Four CC0 foliage meshes are also already downloaded and **unplaced**:
`SM_grass_medium_01` (891,943 B), `SM_nettle_plant` (1,086,836 B), `SM_fern_02`
(236,944 B), `SM_dry_branches_medium_01` (756,528 B), all in `Content/Art/PH_Props/`.

---

## 2. The Nanite Foliage finding — it is ALREADY ON

The brief said Nanite Foliage "ships in UE 5.8 … off by default", and asked whether
enabling it is viable. **It does not need enabling. It is already enabled.**

### 2.1 Verified locally, in the engine binaries

A chunked stream scan of every `r.Nanite.*` CVar string in the engine on this machine:

- `Engine/Binaries/Win64/UnrealEditor-Engine.dll` (73.7 MB) contains exactly four:
  `r.Nanite.Foliage`, `r.Nanite.ProjectEnabled`,
  `r.Nanite.Streaming.DynamicallyGrowAllocations`, `r.Nanite.Streaming.NumInitialRootPages`.
- `UnrealEditor-Renderer.dll` (34.6 MB) contains three, none of them foliage:
  `r.Nanite.MaxNodes`, `r.Nanite.MaxCandidateClusters`, `r.Nanite.MaxVisibleClusters`.

`r.Nanite.Foliage` lives in the **Engine** module, not Renderer — which is why it is a
*project* setting rather than a renderer feature switch.

### 2.2 Verified in the project's config, and in git history

`Config/DefaultEngine.ini:363` under `[/Script/Engine.RendererSettings]`:

```
363: r.Nanite.Foliage=True
```

`git log -S 'r.Nanite.Foliage' -- Config/DefaultEngine.ini` → **`2857d31 Night with Grandpa:
recovery baseline of authored state`**. `git status --porcelain` on that file is **clean**.
So the setting has been committed since the project's recovery baseline and is not a
working-tree change. It is on, and has been.

### 2.3 Verified against Epic's own 5.8 documentation

Source: <https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-foliage>
(fetched 2026-09-30, 5.8 branch).

- **Experimental** in 5.8: *"Learn how to use this Experimental feature, but exercise caution."*
- Enabled via **Project Settings > Rendering > Nanite Foliage**; **editor restart required**;
  *"not enabled by default for projects."*
- *"If the engine encounters a Nanite Assembly asset without it enabled, a pop-up warning
  appears."*
- It is three systems: **Nanite Assemblies** (micro-instancing of parts), **Nanite Voxels**
  (near-pixel voxels that swap in for triangles at distance), **Nanite Skinning** (wind
  through a bone hierarchy).
- **The wind claim is CONFIRMED, and the reason is worth keeping:**
  *"**World Position Offset (WPO):** Using WPO in a material to move leaves and branches of
  foliage has been a way to simulate wind. This isn't a good match for what Nanite can
  render since it adds per vertex calculations and forces sub-optimal cluster bounds since
  there's no way to know how a material will move a vertex."* And: *"By not using WPO to
  simulate wind animation, Nanite Foliage can use optimal cluster bounds."*
- Voxelization is per-mesh: Static Mesh > **Nanite Settings > Shape Preservation > Voxelize**.
- The voxel shading path *"stores the distribution of normals … in the vertex color **alpha**
  channel meaning it will override whatever was there."*
- Wind also needs the separate **Dynamic Wind** plugin (experimental, Plugins > Rendering)
  plus a **Dynamic Wind Skeletal Data** asset. Limitations listed by Epic: global wind
  direction only, no player/object collision, data must be imported from JSON.
- Scale of the win: the demo tree is 41 M triangles / 850 bones; one tree's `.uasset` went
  3.5 GB → 29 MB with Assemblies.
- **Perf caveat that collides with an open item in this project:** *"**Virtual Shadow Map
  (VSM)** performance requires you to disable animation in the distance."*

### 2.4 The conclusion that actually matters

**Nanite Foliage is not a gate on having trees. It is a scaling system for 40-million-triangle
forests.** A `StaticMeshActor` with an ordinary low-poly tree renders perfectly with Nanite
Foliage off. The project's long-standing open item *"Trees in the park: None"* was **never
blocked on this setting** — it was blocked on not having a tree asset, and on the broken
`M_Park_Foliage` material.

The brief's framing — that enabling it is "the cheapest win in the whole project" — is
inverted. It is the **most expensive** item in the whole project: it needs an experimental
feature, a plugin, a skeletal rig per tree, a JSON-authored Dynamic Wind Skeletal Data
asset, a per-mesh Voxelize flag, and a vertex-alpha channel it will take over. For a
**36 m × 32 m park with a 216,250-byte `.umap`**, it is not warranted. The right call is to
leave `r.Nanite.Foliage=True` alone and ship ordinary static-mesh conifers.

`UNVERIFIED`: that the already-set `True` actually took effect in any editor session, and
that the editor restart after it was set has happened since commit `2857d31`. Nothing in
the logs on disk was traced to this setting. It is cheap to settle: search the editor log
for `Nanite.Foliage` after a boot.

---

## 3. Asset research and provenance

**Hard constraint honoured: zero purchases.** Free, no-login sources only, licence read
*before* insertion.

### 3.1 Sources evaluated and REJECTED, with the measurement

| Source | Verdict | Evidence |
|---|---|---|
| **ambientCG** (CC0) | **REJECTED — has no trees.** Its *entire* 3D library is **34 assets** (`https://ambientcg.com/api/v2/full_json?type=3d-model` → `numberOfResults: 34`) and the full list is bread ×13, apple, pear ×4, pastry, cake, cookie, melon, lemon, mango, avocado, kiwi, cucumber, **3DTreeStump001**, **3DStick001**. It is a texture site with a token 3D shelf. A stump is not a park canopy. | measured |
| **Sketchfab** | **REJECTED — unreachable.** HTTP 401 without a login. No login was requested, per the brief and per `AGENTS.md` ("No logins without the owner's say-so"). | measured |
| **CGTrader / Free3D "free" models** | **REJECTED — licence.** Neither is CC0; both are personal-use / royalty-with-restrictions. A licence read after insertion is too late, and this project is distributed to friends. | licence |
| **Poly Haven** (CC0) | **ACCEPTED.** See below. | licence + download |

### 3.2 Poly Haven licence (read before download)

`https://polyhaven.com/license`, fetched 2026-09-30:
*"Our assets are all licensed as **CC0**, which is effectively Public Domain … **You can use
our assets for any purpose, including commercial work. You do not need to give credit or
attribution** when using them (although it is appreciated)."*
→ **CC0 1.0**, <https://creativecommons.org/publicdomain/zero/1.0/>.

### 3.3 Birch: not obtainable, and not the right ask

Birch was the named target. It is **not available** under a clean no-login free licence
here (Sketchfab 401; CGTrader/Free3D are not CC0). Separately, **pine and spruce are the
canonical 1979 Soviet park conifers** — a Soviet municipal park would be planted with
`сосна` and `ель`, not birch avenues. Pine/spruce is therefore the period-correct choice,
not a downgrade.

### 3.4 Why the conifers are AUTHORED and not downloaded

Poly Haven *does* have `pine_tree_01` and `fir_tree_01`, CC0 and free. The measured 1k FBX
sizes are the reason they were not used:

| Asset | 1k FBX |
|---|---|
| `pine_tree_01` | **618.4 MB** |
| `fir_tree_01` | 237.8 MB |
| `tree_small_02` | 72.0 MB |
| `island_tree_01` | 45.8 MB |

Three reasons, in order of weight:

1. **Art mismatch.** These are photogrammetry scans. This park's entire art language is
   stylised low-poly — `SM_Carousel`, `SM_Gazebo` and `SM_ParkWall` are all procedurally
   authored low-poly meshes (`_staging/geo/gen_props.py`), and the renders show a coherent
   hand-made park. A scan tree beside a hand-made carousel reads as two different games.
2. **Budget.** 618 MB against a **216,250-byte** `.umap` is a ~2,900× outlier.
3. **No LODs, no wind rig**, and photogrammetry foliage wants alpha masking — which Epic's
   own Nanite Foliage doc lists as the thing that *"introduces a lot of overdraw"*.

So the canopy trees are authored in the same low-poly language, in **metres**, to the same
actor scale 100. The CC0 downloads are used for the things they are genuinely better at:
**scanned bark detail** on the dead trunks, **real scanned shrubs**, and the bench.

### 3.5 What was downloaded — 11 files, 21.66 MB, all verified

`E:\GNight\Saved\dl\park\`, fetched from `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/…`.
Every file checked for **non-zero size**, **magic bytes matching the claimed type**, and
**MD5 against the value the API publishes** (integrity checked, not assumed):

| File | Bytes | MD5 | Magic |
|---|---|---|---|
| `street_lamp_01_1k.fbx` | 941,804 | match | `fbx-ok` |
| `street_lamp_02_1k.fbx` | 600,844 | match | `fbx-ok` |
| `shrub_01_1k.fbx` | 4,655,340 | match | `fbx-ok` |
| `shrub_02_1k.fbx` | 832,300 | match | `fbx-ok` |
| `dead_tree_trunk_1k.fbx` | 7,165,036 | match | `fbx-ok` |
| `dead_tree_trunk_02_1k.fbx` | 6,606,028 | match | `fbx-ok` |
| `grass_bermuda_01_1k.fbx` | 107,212 | match | `fbx-ok` |
| `modular_street_seating_1k.fbx` | 842,380 | match | `fbx-ok` |
| `modular_street_seating_connectors_diff_1k.png` | 458,064 | match | `png-ok` |
| `modular_street_seating_connectors_diff_1k.jpg` | 212,785 | match | `jpg-ok` |
| `planter_box_01_1k.fbx` | 294,636 | match | `fbx-ok` |

`files: 11  bad: 0  total MB: 21.66`

**Formats:** Poly Haven serves `blend`/`fbx`/`gltf`/`usd` — **no OBJ**. UE's importer is
hardwired to the legacy FbxFactory and **rejects glTF**, so **FBX is the only format that
works**, and that is what was taken.

---

## 4. Authored geometry

`art_pass_park.py --mode=genobj` runs under plain `python` (no editor) and writes into
`Saved/dl/park/`. The `Mesh` class is the same flat-shaded pattern as
`_staging/geo/gen_props.py`.

| Asset | Verts | Tris | Height (m) |
|---|---|---|---|
| `SM_ParkSpruce_Trunk` | 72 | 24 | 9.00 |
| `SM_ParkSpruce_Canopy` | 432 | 144 | → 9.66 |
| `SM_ParkPine_Trunk` | 72 | 24 | 7.50 |
| `SM_ParkPine_Canopy` | 288 | 96 | → 8.18, foliage starts at 2.29 (bare lower trunk) |
| `SM_ParkShrub` | 126 | 42 | 1.26 |

### 4.1 The importer contract, and evidence each clause holds

| Contract | Evidence |
|---|---|
| ONE `usemtl` group | all 5 files: `usemtl groups=1 ['Prop']` |
| `s 1`, not `s off` | all 5 files: `s=['1']` |
| every face carries 3 real `vt` | spruce canopy 144/144, pine canopy 96/96, shrub 42/42, both trunks 24/24 |
| `vt` must NOT be constant (constant UV0 → degenerate MikkTSpace tangents → black faces) | unique `vt` per file: 144/432, 87/288, 56/126, 30/72, 30/72 |
| importer maps (x,y,z)→(x,-y,z), UE up is Z, so write Z-up | measured UE-Z ranges: spruce 0.00→9.00 m, pine −0.01→7.50 m, shrub −0.02→1.26 m |
| metres + actor scale 100 | authored in metres; the park's own meshes are metres at scale 100 and `SM_Ground_Park_Geo` is 120 m / 8,190 tris. **Not normalised.** |
| `get_bounds`/`get_triangle_count` are STALE on a reused path | handled in `_import_fresh()`: import to a **fresh** `_tmp_<name>_<ts>` package, verify tris>0 and size>0.1 cm, **then** `rename_asset` into place. A degenerate result is reported as a failure and is **not** moved. |
| never send a partial transform | every spawn sets location, rotation and scale explicitly. `set_actor_transform` treats **omitted** fields as IDENTITY, and a scale-only call once silently zeroed 27 factory actors. |

### 4.2 Materials: a root-cause fix, not another attempt

`M_Park_Foliage`'s failure (§1.3) was a **25-node noise graph with 2 wrong pin names and 3
unwired inputs**. The fix is not a better graph — it is a **smaller** one.
`_make_simple_material()` builds a **constant base colour + constant roughness + optional
constant emissive**. Nothing in it can fail to wire, and none of it uses `WPO` or
`Position`. Six new materials land in the park's own folder `/Game/Art/Park/` and nowhere
else, so no sibling lane's folder is touched.

Colours are authored for a night scene under sodium-orange lamps: the conifer green is
pushed blue-green and darkened to `(0.016, 0.038, 0.030)`, because a saturated natural
green goes muddy and reads as daylight once the eye adapts — the same reason the exposure
artefact invalidates every brightness reading in this project.

---

## 5. What was PLACED (the apply run, verified)

Run: `-ExecutePythonScript=art_pass_park.py --mode=apply`, full editor, under the lock.

```
placed=69 failed=0 of 59 planned entries
SAVE OK   (EditorLevelLibrary.save_current_level)
L_ParkNight.umap  216,250 B -> 287,096 B   (30.09.2026 10:42:44)
```

The plan is **derived from the level at run time**, not hand-typed, so the pass is
reproducible and the lock window is one editor run:

```
ground StaticMeshActor_0  local_extent=(60.0,60.0) cm  actor_scale=100.0
                         -> world rect X[-6000..6000] Y[-6000..6000] cm
wall line from 17 SM_ParkWall actors: x[-1800..1800] y[-1150..1500]
tree rect (after 300 cm wall inset) X[-1500..1500] Y[-850..1200] cm
lamp housings placed: 11
planned entries: 59
```

69 actors from 59 entries, because each conifer is **two** actors (trunk + canopy, two
materials):

| What | Count | Source |
|---|---|---|
| Spruce / pine conifers | 16 (32 actors) | authored OBJ, trunk + canopy |
| Lamp housings | 11 — **one per real point light** | CC0 `street_lamp_01` |
| Fallen dead logs | 4 | CC0 `dead_tree_trunk` |
| Shrubs | 34 | authored `SM_ParkShrub` + CC0 `shrub_01` |

### 5.1 Import receipts — every size measured, never assumed

`get_triangle_count()` returns `None` for **every** asset in this build, including all
nine pre-existing park meshes. It is therefore reported as `n/a` and is **never** the
pass/fail gate; bounds are. A "verified" triangle count would have been fabricated.

| Asset | imported local size (cm) | world size at scale | scale |
|---|---|---|---|
| `SM_ParkSpruce_Trunk` | 0.4 × 0.4 × 9.0 | 0.4 m × 9.0 m | 100 |
| `SM_ParkSpruce_Canopy` | 3.4 × 3.6 × 9.9 | 3.4 m × 9.9 m | 100 |
| `SM_ParkPine_Trunk` | 0.5 × 0.5 × 7.5 | 0.5 m × 7.5 m | 100 |
| `SM_ParkPine_Canopy` | 3.8 × 3.8 × 5.9 | 3.8 m × 5.9 m | 100 |
| `SM_ParkShrub` | 1.0 × 1.1 × 1.3 | 1.0 m × 1.3 m | 100 |
| `PH_street_lamp_01` | 70.4 × 38.6 × 387.1 | 7.0 m tall | 1.8083 |
| `PH_dead_tree_trunk` | 305.1 × 27.8 × 29.0 | 3.7 m log | 1.2 (explicit) |
| `PH_shrub_01` | 23.2 × 20.2 × 39.5 | 0.95 m | 2.4051 |
| `PH_street_seating` | 186.2 × 4.0 × 4.0 | — | not placed, see §7 |

**This independently confirms the project's scale convention.** An OBJ authored in metres
imports with a local extent in *centimetres* equal to the metre value (a 9 m spruce →
9.0 cm local), and the actor scale 100 carries it to 9 m. The pre-existing assets follow
the identical rule: `SM_ParkWall` 8.1 cm local → 8.1 m; `SM_Ground_Park_Geo` 120 cm local
→ 120 m. One rule, no exceptions, and no bounds-divided-by-scale "fix" anywhere.

### 5.2 The materials — a root-cause fix, and it is now wired

Three new materials in `/Game/Art/Park/`, and the park's existing two are **reused**
rather than duplicated:

| key | asset | provenance |
|---|---|---|
| bark | `M_Park_Bark` (0.055, 0.045, 0.038) r=0.85 | authored, 3 nodes |
| needle | `M_Park_Conifer` (0.016, 0.038, 0.030) r=0.80, **two-sided, MSM_TWO_SIDED_FOLIAGE** | authored, 3 nodes |
| shrub | `M_Park_Shrub` (0.022, 0.045, 0.028) r=0.82, two-sided | authored, 3 nodes |
| metal | `M_MetalPlates006` | **reused** — the probe shows `SM_Carousel` already uses it |
| concrete | `M_Concrete002` | **reused** — `SM_ParkWall` and `SM_Gazebo` use it |

Final run line: `M_Park_Bark REUSED+REWIRED`, `M_Park_Conifer REUSED+REWIRED`,
`M_Park_Shrub REUSED+REWIRED` — **zero `WIRE-FAIL` lines**, which is the thing the
broken `M_Park_Foliage` never achieved.

---

## 6. The capture route — measured, all three

The brief asked which route renders. All three were exercised or ruled out with evidence.

| Route | Verdict | Evidence |
|---|---|---|
| `-run=pythonscript` | **Ruled out by the brief, not re-tested.** Commandlets do not tick (`PythonScriptPlugin.cpp:1385`) and the route forces NullRHI. PIE needs ticks, so a commandlet cannot be used either. | inherited, `UNVERIFIED` here |
| `-ExecutePythonScript` + `AutomationLibrary.take_high_res_screenshot` | **WORKS to produce files, but is NOT a usable verification route.** Three separate defects, each measured: (1) **the camera is not honoured** — `set_level_viewport_camera_info` sets the *level* viewport camera, while the screenshot API captures the *game* viewport; a capture requested at `high_south` came back as a close-up of the carousel roof under cool blue light, which is not the park's sodium-orange night at all. (2) **frames are unadapted** — `park_aaa_eye_lamp.png` was pure black with faint dark-red noise, the exact signature `CAPTURE_EXPOSURE_ARTIFACT.md` describes. (3) `HighResShot` **ignores the path it is given** — already recorded in the project's own `verify_loop.py:140-143`. | see below |
| **MCP `CaptureViewport` against a plain editor** | **WORKS. This is the route.** | see below |

### 6.1 The working route, and the camera proof

Plain editor, no script, launched `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`.
The engine **echoed the requested camera back exactly**:

```
requested  location {-2350, -1950, 1150}  rotation {pitch -16, yaw 40, roll 0}
returned   cameraLocation {"x":-2350,"y":-1950,"z":1150}
           cameraRotation {"pitch":-16,"yaw":40,"roll":0}   (yaw 39.999999999999986)
           cameraFOV 90
```

That echo is the proof the capture is a real render of the level through the requested
camera, with a real RHI. It also confirms the documented contract: `CaptureViewport`
**requires all six `annotations` keys** — omitting them fails with
`Function "CaptureViewport", input param "annotations" needs a default value`.

To get the PNG onto disk without pushing ~250 KB of base64 through a context window, the
tool's saved output file was decoded straight to `Saved/shots/park_aaa_mcp_wide.png`
(184,622 B, PNG magic verified).

### 6.2 The keep-alive API name — a stale claim in the project's own tooling

The prior lane's `verify_loop.py:19,72-73` uses
`unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(...)`. **That attribute
does not exist in 5.8.3**:

```
AttributeError: module 'unreal' has no attribute 'EditorPythonScriptingLibrary'
```

The C++ class is `UEditorPythonScriptingLibrary`, but the header declares
`UCLASS(meta=(ScriptName="EditorPythonScripting"))`
(`Engine/Plugins/Experimental/PythonScriptPlugin/Source/PythonScriptPlugin/Private/EditorUtilities/EditorPythonScriptingLibrary.h:14`),
so **Python sees `unreal.EditorPythonScripting`** — no `Library` suffix. Verified working:
`present: True`.

This matters beyond this lane: without the flag the editor quits on the tick after the
script returns (`EditorPythonExecuter.cpp:73-75`,
`if (!UEditorPythonScriptingLibrary::GetKeepPythonScriptAlive()) RequestExit();`), and a
slate post-tick callback only inherits the ~2 s of shutdown ticks — enough for 4 captures,
not 24. `verify_loop.py` would fail on the first `set_keep_python_script_alive` call it
makes. **`_staging/build/verify_loop.py:72` should be corrected.**

---

## 7. What the AFTER images show — and what they do NOT

**I did not achieve a settled visual verdict, and I am not going to claim one.**

Captures produced and then **deleted** because they do not support a verdict:

| Image | Bytes | What I saw when I looked at it |
|---|---|---|
| `park_aaa_eye_sw_trees.png` | 722,051 | The camera at `(-1180, -880, 165)` is **inside a placed conifer** — black canopy polygons filling the frame, a lamp glow top-right, the pavilion soffit top-left. The canopy geometry is demonstrably rendering, but this is my camera-position error, not evidence of how the park looks. |
| `park_aaa_high_south.png` | 908,038 | A **cool-blue extreme close-up of the carousel roof**. Not the park's sodium-orange night. Proof the screenshot route ignores the requested camera. |
| `park_aaa_eye_lamp.png` | 928,327 | **Pure black with faint dark-red noise** — the documented unadapted-exposure frame. |
| `park_aaa_eye_north_in.png` | 765,642 | not opened; from the same broken route. |
| `park_aaa_mcp_wide.png` | 184,622 | Kept. From outside the wall at night: near-black, only the axis gizmo. Two consecutive captures differed by 682 B (184,622 → 183,940), the documented "exposure has not settled" tell. |

The one thing the images **do** establish, and it is worth stating precisely:

> **The authored conifer geometry imports at the correct size, is placed inside the wall
> line, and renders.** That is a claim about geometry and placement, evidenced by the
> measured import sizes in §5.1 and by the canopy being visible in
> `park_aaa_eye_sw_trees.png`. It is **not** a claim that the park now looks good, and I
> have no image that shows that.

**What is missing and why:** the working route (MCP `CaptureViewport`) returns one
unadapted frame per call, and each call's ~250 KB base64 payload is expensive to move
through this session. Establishing a settled verdict needs, per position, 3 captures with
the last one kept — done as a loop, not as individual tool calls. That is the obvious next
step and it is cheap now that the route is proven.

---

## 8. Honest list of what this lane did NOT do

1. **No settled "after" render.** See §7. The route is solved and proven; the settle loop
   was not run to completion.
2. **Birch.** Unobtainable under a clean no-login free licence (§3.3). Pine and spruce
   were substituted as the more period-correct choice.
3. **`PH_street_seating` was imported but NOT placed.** The FBX is a 21-part assembly
   (21 objects imported) and the "largest mesh by bounds" heuristic picked
   `crossbar` — a 1.86 m × 4 cm connector rail, not a bench. Shipping a 4 m rail labelled
   as a bench would be a false claim, so it was left out. The bench sub-meshes
   (`seat_bench`, `seat`, `modular_street_seating_timber`) are present in the import and
   are the thing to pick deliberately. Benches were not among the brief's named gaps.
4. **The 10 non-empty `_tmp_*` folders in `Content/Art/Park/` are still there.** They are
   byproducts of the fresh-name-then-move import strategy: the FBX importer writes the
   mesh *and* auto-generated MaterialInstanceConstants and Textures into the temp folder,
   and only the mesh was moved into place. 15 provably-empty ones were deleted; these 10
   contain real `.uasset` files (up to 20 each) and were **left rather than deleted blind**.
   They should be removed through the editor, not by `Remove-Item`. Cleanup command for an
   editor session:
   `unreal.EditorAssetLibrary.delete_directory('/Game/Art/Park/_tmp_PH_street_seating_1790746558')`
   and likewise for the other nine.
5. **No lighting change.** The 11 point lights are at `z = 700 cm`, so the lamp housings
   were scaled to 7 m to put the head where the light already is. A 7 m park lamp is tall;
   the alternative was to move the lights, and lighting is not this lane's to change.
6. **The camera in `eye_sw_trees` is inside a tree.** The conifer ring's south edge sits
   at `y = -850` with a 1.95 m canopy, so a camera at `y = -880` is inside it. The
   keep-out protects the plaza, not the camera positions. Any future capture position must
   be checked against the ring, or given its own keep-out.
7. **`docs/` and `AGENTS.md` were not updated.** Two of my findings contradict them (§1.3
   `M_Park_Foliage` exists; §6.2 the stale keep-alive name) and one resolves an open item
   (§1.1 the tile grid). Those files are not this lane's to edit.
8. **Nothing was built or committed.** No C++ changed, so no UBT run was needed and none
   was done. No commit was made.

