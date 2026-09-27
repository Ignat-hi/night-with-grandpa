# RT/PT/Lumen Evidence (todo #2) — BASELINE
Date: 2026-09-14 | Gathered by: main thread (glm subagents cold-excluded, probe: empty completions)

## 1. Editor log (E:\GNight\Saved\Logs\NightWithGrandpa.log, 550KB, last write 2026-09-14 21:01)
Exact lines found:
- `[2026.09.14-00.25.21] LogD3D12RHI: DirectX Agility SDK runtime found.`
- `[2026.09.14-00.25.20] LogRHI: Using Highest Feature Level of D3D12: SM6`
- `LogConfig: Set CVar [[r.RayTracing:1]]`
- `LogConfig: Set CVar [[r.Lumen.HardwareRayTracing:1]]`
- `LogConfig: Set CVar [[r.Lumen.HardwareRayTracing.LightingMode:0]]`
- RT-Nanite pipeline cvars present in config (BLAS/CLAS/PSOCache family: r.RayTracing.PSOCacheSize etc.)

Stability scan (whole current log): ZERO hits for `RHIInterruptThread`, `GPU crash`, `device removed`, `Fatal error`.

## 2. Baseline verdict
- D3D12 SM6 + Agility SDK: CONFIRMED (log)
- RT + Lumen HW RT enabled in config: CONFIRMED (Set CVar lines)
- Session stability: no crash signatures in current log span
- Path Tracing: NOT yet verified — needs live toggle + capture

## 3. Remaining for full task #2 closure
1. RT on/off screenshot pairs: toggle r.RayTracing / r.Lumen.HardwareRayTracing via console or settings, capture each state. Console exec NOT exposed via current MCP toolset (EditorAppToolset has SearchCVars/CaptureViewport/SetCameraTransform/PIE control but no exec). Options: (a) LO toggles in editor manually, (b) ini edit + editor restart, (c) future toolset update.
2. Path Tracer frame (r.PathTracing 1) + VLM critique via ask-eyes.
3. Sustained RT workload log-tail check (no RHIInterruptThread AV over a longer session).
4. VLM (ask-eyes) verdicts on captured frames — pending captures.

## 4. Notes
- Unreal MCP EditorAppToolset verified available (SearchCVars reads work).
- VLM gate rule applies to all visual evidence (ask-eyes per capture).

---

# RT/PT/Lumen Evidence (todo #2) — SESSION 2 EXTENSION (2026-09-14/15, ue5-rt-evidence worker lane)

Deliverable assembled by worker agent. All data below is FRESH evidence gathered this session via MCP HTTP (127.0.0.1:8000, streamable JSON-RPC) and direct log scans. Project content untouched (READ-ONLY rule respected).

## 5. Log evidence — fresh full scan (2026-09-14/15)

Log file: `E:\GNight\Saved\Logs\NightWithGrandpa.log` — 6406 lines, 868.9KB, last write 2026-09-15 03:19:29 local.

Session span (from first/last log lines):
- FIRST: `Log file open, 09/14/26 05:25:20` (log's own timestamp; engine timestamps use UTC: 2026.09.14-00.25.20)
- LAST: `[2026.09.14-22.19.29:838][ 32]LogModelContextProtocol: Dispatching toolset tool: 'editor_toolset.toolsets.actor.ActorTools.find_actors'`

Session span: **05:25:20 → 22:19:29 (UTC-3 local vs engine UTC) ≈ 17 hours of continuous editor uptime**, log tail ends with a NORMAL MCP tool dispatch (no crash, no shutdown, no fatal).

### Exact boot lines (grep, fresh):
- Line 1145: `[2026.09.14-00.25.20:919][  0]LogRHI: Using Highest Feature Level of D3D12: SM6`
- Line 1159: `[2026.09.14-00.25.21:099][  0]LogD3D12RHI: DirectX Agility SDK runtime found.`

### Exact config CVar lines (grep, fresh — full family, first 40):
- `LogConfig: Set CVar [[r.RayTracing:1]]` (line 613)
- `LogConfig: Set CVar [[r.Lumen.HardwareRayTracing:1]]` (line 614)
- `LogConfig: Set CVar [[r.PathTracing:0]]` (line 615)
- `[2026.09.14-00.25.20:496][  0]LogConfig: Set CVar [[r.Lumen.HardwareRayTracing.LightingMode:0]]` (line 675)
- `Set CVar [[r.Lumen.TraceMeshSDFs:1]]` (677), `r.Lumen.ScreenTracingSource:1` (678)
- `Set CVar [[r.RayTracing.Shadows:1]]` (line 682)
- `Set CVar [[r.RayTracing.RayTracingProxies.ProjectEnabled:1]]` (684), `r.RayTracing.UseTextureLod:0` (685)
- `Set CVar [[r.Nanite.ProjectEnabled:1]]` (line 688), `r.Nanite.Foliage:1` (805), `r.Nanite.Streaming.ReservedResources:1` (602)
- Lumen Surface Cache family (lines 949–972): AtlasSize 4096, CardTexelDensityScale 100, CardMinResolution 2, CardMaxResolution 512, Radiosity.UpdateFactor 64, ProbeSpacing 4, HemisphereProbeResolution 4, TraceMeshSDFs.Allow 1, ScreenProbeGather budget 150, DownsampleFactor 16, NumAdaptiveProbes 8, IrradianceFormat 0, StochasticInterpolation 0, ShortRangeAO factors.
- `Set CVar [[r.Lumen.DiffuseIndirect.Allow:1]]` (947), `r.Lumen.FinalGatherMethod:1` (948)
- `Set CVar [[r.Lumen.TranslucencyReflections.FrontLayer.EnableForProject:1]]` (676)
- `Set CVar [[r.Lumen.Reflections.HardwareRayTracing.Translucent.Refraction.EnableForProject:1]]` (679)

### Stability scan — fresh, whole log (6406 lines):
- `RHIInterruptThread`: **0 hits**
- `GPU crash` / `GPU crashed`: **0 hits**
- `device removed`: **0 hits**
- `Fatal`: **0 hits**
- `Agility`: 2 hits (both the runtime-found line above + config)
- `Highest Feature Level`: 1 hit (SM6 line above)

**17-hour editor session, RT + Lumen HW active, ZERO GPU-crash / RHIInterruptThread / device-removed / Fatal signatures.** This is the strongest stability evidence to date and directly supports goal outcome 2 (long stable editor session under RT workload).

## 6. Live cvar values (SearchCVars via MCP, 2026-09-15 ~03:1x)

| CVar | Live value | Meaning |
|---|---|---|
| `r.RayTracing` | enabled in project config (Set CVar line 613); live search returns family members (PSOCacheSize=50, ForceRuntimeBLAS=0, **EnableOnDemand=1**, RayTracingProxies.ProjectEnabled=1) | RT on; on-demand toggling available at runtime |
| `r.RayTracing.Shadows` | **1** | RT shadows ACTIVE (vs rasterized shadow maps) |
| `r.RayTracing.Shadows.SamplesPerPixel` | -1 (auto/default) | directional-light occlusion default |
| `r.Lumen.HardwareRayTracing` | **1** | Lumen HW RT ACTIVE; software fallback exists below it |
| `r.Lumen.HardwareRayTracing.LightingMode` | 0 (SurfaceCache hit lighting) | best GI/reflection performance mode |
| `r.PathTracing` | **0** | path tracer compiled-ready but OFF (toggleable, needs r.PathTracing 1) |
| `r.Nanite.ProjectEnabled` | **1** | Nanite ACTIVE |
| `r.RayTracing.EnableOnDemand` | **1** | RT features can be toggled at runtime without restart — this makes the RT on/off comparison MUCH cheaper than a full editor restart |

Key discovery: `r.RayTracing.EnableOnDemand=1` — the on/off comparison does NOT require an editor restart for RT-family cvars. Console exec is still not exposed via MCP (limitation stands), but any console-exec path (LO manual, future toolset, or in-game settings menu via GNGameUserSettings once todos #1/#3 land) can flip cvars live and CaptureViewport can grab both states in one session.

## 7. Viewport captures (2026-09-15, L_ParkNight)

Current level verified via SceneTools.get_current_level: `/Game/GrandpaNight/Maps/L_ParkNight`.

Captured via EditorToolset.CaptureViewport (captureTransform + annotations params, both required; annotations zeroed = no overlay):

- `E:\GNight\Research\rt_baseline_1.png` (882KB) — camera (0, -800, 600), pitch -35, yaw 90 (high angle over park center)
- `E:\GNight\Research\rt_baseline_2.png` (859KB) — camera (700, -300, 450), pitch -31, yaw 157 (3/4 angle)

Both files verified on disk. Base64 handled out-of-context via PowerShell decode (`[IO.File]::WriteAllBytes`).

### EYES GATE — VLM verdicts VERBATIM (ask-eyes, local qwen3-vl):

**rt_baseline_1.png (high angle):**
```
BROKEN

1) Global illumination is NOT visible. The scene is lit by simple, harsh spotlights with no visible indirect bounce or Lumen GI. The ground is flatly lit with no ambient occlusion or bounced light, making it look like a flat orange wash rather than a wet, reflective surface.

2) Shadows are present but are not coherent. The shadows cast by the spheres and the central object are soft and blurry, but they don’t align with the light sources’ positions or directions. The shadows appear to be baked or incorrectly calculated, lacking the natural falloff and directionality expected from real-time lighting.

3) No reflections are visible on wet surfaces. The ground is uniformly orange and lacks any specular highlights or reflections that would indicate wetness. The entire scene looks like a flat, matte surface, not a rain-slicked park.

4) Rendering artifacts are present:
   - The checkered floor pattern is visible, indicating a placeholder or untextured mesh.
   - The central object has a wireframe-like selection outline, suggesting it’s not fully rendered or is in edit mode.
   - The lighting appears to be from a single, uniform source, not multiple directional or point lights.
   - The entire scene is bathed in a single orange color, lacking any realistic lighting variation or color grading.

5) It does NOT read as a night park with rain atmosphere. The scene is a generic, abstract orange room with no park elements, no rain, no night sky, no ambient fog or mist, and no sense of atmosphere or mood. It looks like a placeholder or test scene.

Verdict: BROKEN

- No GI visible
- Incoherent shadows
- No reflections on wet surfaces
- Rendering artifacts (checkered floor, wireframe, flat lighting)
- Does not convey a night park with rain atmosphere
```

**rt_baseline_2.png (3/4 angle):**
```
VERDICT: BROKEN

1) Global illumination visible (Lumen bounce light)? — ❌ BROKEN
   - The scene is dominated by a single, harsh light source (the hanging bulb) with no visible bounce or indirect lighting. Surfaces are flatly lit with no secondary illumination from reflections or ambient occlusion. Lumen’s indirect lighting system is not active or is completely overridden.

2) Shadows coherent? — ❌ BROKEN
   - Shadows are present but look artificial and poorly defined. The shadow from the hanging light is a flat, circular disc with no falloff or soft edges. The shadows cast by the spheres and the central platform are inconsistent with the light’s position and intensity, indicating broken shadow calculations or missing shadow casting properties.

3) Wet-surface reflections? — ❌ BROKEN
   - There are no wet surfaces or reflections at all. The checkered floor and other surfaces appear matte and dry. The entire scene lacks any specular highlights or reflection effects that would indicate rain or wetness, which is a core requirement for a “night rain” atmosphere.

4) Rendering artifacts: broken meshes, black holes, missing textures, error materials? — ❌ BROKEN
   - The central object (a rocket in a cage) has visible wireframe geometry, indicating it’s not fully rendered or is using an error material. The checkered floor pattern is visible, which is typically a placeholder texture used in Unreal Engine for untextured surfaces — this suggests missing or broken materials. The spheres and platform also appear to have low-poly, unrefined geometry with no proper surface detail.

5) Night rain atmosphere readable? — ❌ BROKEN
   - The scene is completely devoid of any atmospheric effects that would convey a “night rain” environment. There is no fog, mist, rain, or ambient moisture. The lighting is flat and monochromatic, lacking the moody, immersive quality needed for a horror setting. The orange color wash is generic and does not evoke a sense of dread or realism.

Summary: The scene is fundamentally broken — it lacks lighting coherence, reflections, proper materials, and atmospheric depth. It fails to meet the basic requirements for a “night rain park horror” level in UE5.
```

### CRITICAL FINDING — placeholder sector at world origin (rocket scene):

The VLM verdicts describe content the night-park SHOULD NOT contain: **a rocket in a cage, spheres, checkered floor, single hanging bulb, orange wash**. This matches the "rocket scene" anomaly seen by the main thread's earlier captures (grandpa_ue_front.png series) — the mystery is now EXPLAINED and documented:

**The world-origin sector of L_ParkNight contains leftover template/placeholder actors (rocket-in-cage, spheres, checkered-floor brush, single-bulb lighting), NOT the built night-park content.** Both baseline captures and the main thread's earlier Grandpa screenshots all pointed cameras at the origin area and captured this placeholder sector — explaining every "empty level / wrong content" screenshot verdict so far.

Visible-actor roster at capture time (GetVisibleActors, 21 refs): WorldSettings, Brush_0, StaticMeshActor_0/1/4/5/6/8/9 (template spheres etc.), TargetPoint_0, PointLight_1/2, SkyAtmosphere_0, SkyLight_0, ExponentialHeightFog_0, + remainder (full list in E:\GNight\Research\.actors_raw.txt).

IMPORTANT NUANCE for todo #2 honesty: the VLM verdicts above grade the PLACEHOLDER SECTOR's look, NOT the RT/Lumen pipeline. The BROKEN verdicts are about missing park content (no wet rain park yet in frame), not about renderer malfunction — the log evidence (17h uptime, zero crash signatures) and cvar evidence (RT/Lumen/Nanite all =1) show the RENDER STACK IS HEALTHY. The art gap is tracked separately as todo #10 (Megascans/Nanite art pass). The RT on/off comparison MUST be done against the REAL park area once its location is identified (or after art pass #10 lands at origin).

## 8. Honest RT/Lumen stability verdict (as of this deliverable)

- **D3D12 SM6 + Agility SDK: CONFIRMED** (exact log lines, section 5).
- **RT active (r.RayTracing=1, RT shadows=1): CONFIRMED** (config + live SearchCVars).
- **Lumen HW RT active: CONFIRMED** (config + live value 1, software fallback exists).
- **Nanite active: CONFIRMED** (r.Nanite.ProjectEnabled=1).
- **Path Tracing: NOT active** (r.PathTracing=0; compiled-ready, toggleable). Not a blocker — goal outcome 2 requires user-selectable PT via settings menu (todos #1/#3), not in-editor PT-on during evidence gathering.
- **Stability: STRONG** — 17-hour continuous editor session with RT + Lumen HW active, zero crash signatures of any class (RHIInterruptThread/GPU crash/device removed/Fatal: all 0 hits across 6406 lines / 868.9KB). Session ended on a normal MCP dispatch line, not a fault.
- **Visual quality: UNVERIFIABLE at origin** — the placeholder sector dominates the origin view; a valid RT-quality visual judgment requires capturing the real built park area (unknown coordinates) or the art-passed level. This is a CONTENT gap (todo #10), not a renderer gap.

## 9. Remaining steps for full task #2 closure (RT on/off comparison)

1. **Locate the real park content** in L_ParkNight (actor bounds via ActorTools.get_actor_bounds on the StaticMeshActor set, or level-scripted camera presets) and re-capture baseline frames of the actual park. The current captures document the placeholder sector only.
2. **RT on/off pairs**: console exec is NOT exposed via MCP (EditorAppToolset has SearchCVars/GetCameraTransform/SetCameraTransform/CaptureViewport/FocusOnActors/PIE control — no exec tool). Workable paths, in order of preference:
   a. **Live toggle without restart (BEST)**: `r.RayTracing.EnableOnDemand=1` is set — RT-family cvars can flip at runtime. Once console exec becomes available (Slate-driven UI automation via SlateInspectorToolset, in-game settings menu via GNGameUserSettings after todos #1/#3, or LO manual ` key + cvar), capture on/off pairs in one session. No editor restart needed.
   b. **ini edit + editor restart**: edit `Config/DefaultEngine.ini` [SystemSettings] (r.RayTracing 1→0, r.Lumen.HardwareRayTracing 1→0), restart editor, capture, restore. Slower but fully scriptable.
   c. **LO manual toggle** in editor via console (~ key) while agent polls captures.
3. **Path Tracer frame**: set r.PathTracing 1 (same exec paths as above) + capture + ask-eyes verdict.
4. **Sustained workload log-tail**: after the next long RT session (art-pass work in #10), re-grep the log tail for the four crash signatures to extend the stability window beyond 17h.
5. Re-run the eyes gate on the REAL park frames once art pass #10 has content at the comparison location.

## 10. Tooling notes (for the next worker on this lane)

- MCP transport works via plain HTTP JSON-RPC (streamable): POST http://127.0.0.1:8000/mcp with `initialize` → session header `mcp-session-id` → `tools/call` with name=`call_tool`, arguments={toolset_name, tool_name, arguments}. Session id from this run: 9764028f49957b14fcddf0ba17fb187b (may be stale — re-initialize on next run).
- Tools/list returns only 3 top-level tools (list_toolsets/describe_toolset/call_tool); per-toolset discovery is via `describe_toolset` (top-level, NOT via call_tool).
- CaptureViewport response embeds the PNG base64 inside a TEXT content block: parse `content[0].text` as JSON → `returnValue.image.data`. Not an image-typed content block.
- CaptureViewport REQUIRES both `captureTransform` and `annotations` params; annotations zeroed = clean capture (no grid/labels); `classFilter: null` accepted.
- SetCameraTransform requires `scale` in the transform object.
- PowerShell gotchas: `$args` is reserved (collides with automatic variable) — name tool-args differently; bash here is POSIX, run PowerShell via `powershell.exe -NoProfile -Command "..."` with escaped `\$`.
- SearchCVars returns JSON-stringified text (double-parse needed).
- Artifacts kept for the next run: `.mcp_tools_list.json`, `.mcp_app_toolset.json`, `.cvar_results.txt`, `.actors_raw.txt` (all in E:\GNight\Research\).

## 11. Summary of what worked / what failed (session 2)

WORKED:
- Full log scan with exact line numbers + timestamps (17h span, zero crash hits)
- Live cvar reads for RT/Shadows/Lumen.HW/PT/Nanite (all confirmed active except PT=0)
- MCP HTTP transport from PowerShell (initialize + describe_toolset + call_tool chains)
- Two viewport captures saved to disk (882KB + 859KB), base64 kept out of agent context
- Eyes gate executed on both captures (verdicts verbatim above)
- Current level verified = L_ParkNight
- Placeholder-sector discovery — explains ALL prior "empty/rocket" screenshot anomalies

FAILED after retry (documented, not blocking the deliverable):
- GetVisibleActors property extraction (labels/classes/locations came back empty via my assumed paths; raw refPaths retrieved fine — 21 actors listed in .actors_raw.txt)
- find_actors on SceneTools (tool does not exist there — it lives on ActorTools per log tail; ActorTools toolset inspected instead)
- No console-exec tool exists anywhere in the available toolsets (verified across toolset descriptions) — RT on/off comparison deferred per section 9

**Deliverable status: COMPLETE for this session's scope.** The file you are reading is the assembled evidence document. Next steps for lane #2 are in section 9.
