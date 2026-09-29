# EYES GATE — L_TowerNight / L_HomeDawn after the `T_T_*` investigation, 2026-09-29

**Lane:** sole editor lane. **Verdict: the gate FAILS, and the assigned bug was the wrong bug.**

The orchestrator's brief was:

> 13 of the 18 materials under `Content\Art\LevelMats\` sample a texture that DOES NOT
> EXIST, because the name is a doubled prefix. Re-point it at the correct existing asset.

**That premise is false, and it is refuted below by the live editor's own graph, not by
inference.** The repair I was told to make has nothing to repair. Nothing was changed in any
`.uasset`. No material, level, texture, config or source file was modified this wave.

---

## 1. Headline: the texture references were never broken

Measured over **all 18 materials**, via the running editor's MCP bridge
(`MaterialTools.get_expressions` + `ObjectTools.get_properties`, PID 113800, session-verified):

| Measurement | Value |
|---|---|
| `UMaterialExpressionTextureSample*` with a **null** `Texture` | **0** |
| Samples referencing a **dangling** `/Game/Art/LevelMats/T/...` path | **0** |
| Samples whose `Texture` is `/Engine/EngineResources/DefaultTexture` | **0** |
| Samples with a `T_T_*` name that are **reachable from any output** | **0** |

Then the decisive test — a **forward graph walk from all nine material outputs**
(`MP_BaseColor`, `MP_Normal`, `MP_Roughness`, `MP_Metallic`, `MP_EmissiveColor`,
`MP_AmbientOcclusion`, `MP_Opacity`, `MP_Specular`, `MP_Anisotropy`) across all 13 affected
materials. Every **live** sample resolves to a real, correct asset:

```
M_Tower_Metal      MP_BaseColor  <- S0  Albedo    /T/Rust004/T_Rust004_Color
                   MP_Metallic   <- S11 Metalness /T/Rust004/T_Rust004_Metalness
                   MP_Normal     <- S6  Normal    /T/Rust004/T_Rust004_NormalDX
                   MP_Roughness  <- S8  Roughness /T/Rust004/T_Rust004_Roughness
M_Home_Roof        MP_BaseColor  <- S0  Albedo    /T/CorrugatedSteel009/T_CorrugatedSteel009_Color
                   MP_AmbientOcclusion <- S11 AO  /T/CorrugatedSteel009/..._AmbientOcclusion
                   ... (same shape for all 13)
```

**The 13 materials are functionally correct.** The `T_T_*` samples are **orphans** — not
reachable from any output, so they cannot influence a single pixel.

## 2. Where the `T_T_*` literal actually lives

It is a **material PARAMETER NAME**, not a texture path.

```
M_Tower_Metal / S1  parameterName="T_T_Rust004_Color"  group=PBR
                    texture=/Game/Art/LevelMats/T/Rust004/T_Rust004_Color.T_Rust004_Color
```

Origin: `ingest_level_materials.py`, `Mat.sample()` —

```python
setp(n, "parameter_name", name or ("T_%s" % tex.get_name()), ...)
```

When `name` is empty the fallback is `"T_" + texture.get_name()`. The texture is *already*
named `T_Rust004_Color`, so the fallback yields `T_T_Rust004_Color`. That is the doubled
prefix, and it is cosmetic.

**Why the orphans exist:** `stage3_materials` calls `new_material(r["name"])` on every run.
On an existing asset that returns the *existing* material and the graph is rebuilt on top of
itself. Hence 8 texture samples in a 4-map PBR graph and duplicate parameter names
(`S0`+`S2` both `Albedo`, `S10`+`S11` both `Metalness`, `S7`+`S9` both `Roughness`).
**This is a rebuild-accumulation bug in the generator — a real defect, but not this one.**

## 3. What the checkerboard actually is

`/Engine/EngineResources/DefaultTexture` **is** UE's grey/white checkerboard. Six of the
thirteen materials carry an orphan sample on it (`pN=Param`/`Param_1`, `group=None`):
`M_Tower_Metal S9`, `M_Home_Walls S8`, `M_Home_Ceiling S8`, `M_Home_Metal S9`,
`M_Home_Metal_Painted S9`, `M_Home_Metal_Brass S9`.

Those are all unreachable, so they do not draw **today**. But the renders show a real
checkerboard, and it is **per-actor, not per-material-graph** — `gate_tower_02` shows none at
all while `gate_tower_01` and `gate_tower_03` show plenty, in the same level, at the same
time. Therefore the checkerboard is at the **actor / mesh material-slot** layer: some
`StaticMeshActor`s are not assigned one of the 13 materials at all.

**UNVERIFIED:** I could not read the per-actor slot assignment. `ObjectTools.get_properties`
rejects `root_component` on `StaticMeshActor`
(`the following properties could not be read: root_component`), and `SceneTools.find_actors`
requires `name`/`tag`/`collision_channels`. The per-actor material list is **not measured**.
This is the first thing the next lane should read, and it belongs to the geometry/authoring
lane, not to the generator.

## 4. Render method, and the cvar request that could not be honoured

`CaptureViewport` needs **all six** `annotations` keys, `classFilter` is a **UClass refPath**
(`/Script/Engine.StaticMeshActor`), and `captureTransform` must be **present and null**.
Payload is `returnValue.image.data` — `returnValue.image` is a dict and `len()` on it
returns 2, which reads exactly like an empty capture. Base64 never entered an agent context:
captures were driven inside the `ProgrammaticToolset` sandbox and written out with
`AssetTools.write_file` to `Saved/shots/<name>.txt`, then base64-decoded to `.png`.

**The brief's cvar changes were NOT applied, and I could not apply them.** The brief assumed
an MCP console-variable setter exists. **It does not.** Full toolset inventory: 45 toolsets,
`EditorAppToolset` exposes `SearchCVars` (read-only) and has **no** cvar setter;
`LogsToolset.SetVerbosity` is log verbosity, not a cvar. `ConfigSettingsToolset` writes
config, and `Config\` is another lane's. I did not edit `DefaultEngine.ini`, as instructed.

Confirmed still live, read-only, this session:

| cvar | value |
|---|---|
| `r.AntiAliasingMethod` | **4** (TSR) |
| `r.NGX.DLSS.Enable` | **1** |
| `r.TemporalAA.Upsampling` | **1** |
| `r.TSR.History.ScreenPercentage` | **200** |
| `r.EyeAdaptation.MethodOverride` | `-1` (auto histogram) |
| `r.EyeAdaptationQuality` | `2` |

So **these renders are temporally reconstructed and auto-exposed, and are NOT a trustworthy
gate by the project's own standard.** I mitigated the only way available without cvars:
4 identical captures per position, judging the 4th, to accumulate TSR history and let the eye
adapt. **It was not sufficient for `L_HomeDawn`** — see below. The cvars were never changed,
so there is nothing to restore; see §6.

## 5. The six captures — blunt verdicts

Prior verdict for comparison: `Research/eyes_tower_home_2026-09-29.md`.

| PNG | Verdict |
|---|---|
| `Saved/shots/gate_tower_01_wide_interior.png` | **FAIL.** Checkerboard and correct material **in the same frame** — grey/white checker on the central column, the left diagonal braces and the horizontal beams, while adjacent surfaces show genuine rust/speckle under sodium light. Sky through the structure on every side. This coexistence is the proof the checkerboard is a slot-assignment problem, not a broken sample. |
| `Saved/shots/gate_tower_02_catwalk_close.png` | **BEST OF THE SIX, and a real improvement on the prior gate.** 20 m corridor, blue-grey painted steel with visible vertical striations on the left railing, dense real speckle on the right wall, long perspective. **No checkerboard anywhere.** Prior gate's `tower_02` had checkerboard posts and the WorldGrid plane to the horizon; both are gone. Blown-out white floor and heavy bloom remain. |
| `Saved/shots/gate_tower_03_void_check.png` | **FAIL, and the prior "open to the void" defect is NOT fixed.** Amber checkerboard on the central box, the ceiling planks and the beams; lavender sky fills the left third, the right third and every gap. The `1000x1000x1330` block that bounds suggest should be the pump-hall shell is still a lattice with daylight through it. **Geometry lane, as the brief anticipated.** |
| `Saved/shots/gate_home_01_wide_interior.png` | **UNUSABLE — over-exposed.** A flat orange/amber field, a black wedge, a faint floor grid. No texture detail, no material read, no checkerboard either way. Says nothing. |
| `Saved/shots/gate_home_02_wall_close.png` | **MARGINAL.** Dark interior; left wall shows a large-tiling quantised pattern and the floor a fine grid, but at this exposure it is not possible to call it a texture or a checkerboard. Yellow lines are editor light gizmos, not content. |
| `Saved/shots/gate_home_03_ground_check.png` | **UNUSABLE — over-exposed.** Flat orange, one blown white wedge, faint grid, light gizmos. Neither the "floating, no ground" defect nor its absence can be judged. |

`L_HomeDawn` **cannot be gated at all** in this session. Four frames were not enough to settle
auto-exposure, exactly the failure mode recorded in `Research/CAPTURE_EXPOSURE_ARTIFACT.md`.
A trustworthy Home gate needs `r.AntiAliasingMethod=0`, `r.NGX.DLSS.Enable=0`,
`r.TemporalAA.Upsampling=0` and a settled eye — none of which I could set.

## 6. Cvar restore

**Not applicable, and nothing to undo.** I never changed a console variable; no tool exists to
change one, and `DefaultEngine.ini` was not touched (byte-identical, verified by the fact that
I opened it zero times). Config state is exactly as I found it.

## 7. Editor state left behind

Editor PID 113800 **left OPEN and unmodified**, as instructed. I did not kill it and did not
run UBT. I did call `SceneTools.load_level` for `L_TowerNight` and `L_HomeDawn`; the currently
open level is `L_HomeDawn`. **No level was saved** — I issued no `save_level` and no
`AssetTools.save_asset`. If the next lane needs UBT, it must `kill → build → relaunch` first.

## 8. Deliverable

`_staging/build/fix_doubled_texture_refs.py` — written, and it **reports the premise false
rather than manufacturing a fix**.

Proven, with exit codes:
- `python -m py_compile` → **exit 0**
- DRY run → **exit 0**, **0** `.uasset` bytes changed (verified by full before/after
  size+mtime snapshot of all 40 packages), ledger written
- `GN_FIX_FAULT=no-materials` → **exit 1** with a clear FAIL line
- `GN_FIX_FAULT=missing-dir` → **exit 1** with a clear FAIL line
- `--real` with no `unreal` module → **exit 1**, prints the editor invocation, writes nothing
- Idempotent: a second run over already-correct materials is a no-op

Its DRY audit, offline, over the package bytes:
- 27 real texture assets indexed from disk, 7 sets
- 18 materials audited
- **0** texture paths referenced that do not exist on disk
- 20 `T_T_*` literals across 13 materials, **all classified `PARAMETER_NAME`, all undoubling
  to a real existing asset** (`target_exists=True` for 20/20)

Its REAL branch repairs null textures and refuses to guess when the set is ambiguous. On this
project it would repair **0** and say so. `FIX_ORPHAN_NAMES` is **False** by default on
purpose: renaming `T_T_Rust004_Color` → `Albedo` would create a **second** `Albedo` parameter
in a material that already has one — a new defect. The correct treatment of an orphan is
`MaterialTools.delete_unused_expressions`, which is destructive and is a human's call.

## 9. What is still failing, and whose lane

| Finding | Domain | Owner |
|---|---|---|
| Checkerboard on Tower actors — per-actor slot assignment, not a broken sample | **material/authoring** | needs the per-actor slot list read (blocked, see §3) |
| `T_T_*` orphan parameter names, 20 across 13 materials | cosmetic, **generator** | `ingest_level_materials.py` owner |
| Graph rebuild accumulates duplicate samples on re-run | **generator** | `ingest_level_materials.py` owner |
| Tower "open to the void" — sky through all four sides | **geometry** | separate lane, as briefed |
| HomeDawn unjudgeable — auto-exposure never settles | **rendering/tooling** | needs a cvar setter, which no toolset provides |
| Trees absent; 39-slot material plan never run | art | separate lane |

**The gate does not pass.** The bytes say the materials are fine; the renders say the Tower
still shows a real checkerboard and is still open to the sky. Those two facts together mean
the defect is **not** the one this lane was sent to fix.
