# Visual verification — Night with Grandpa — 2026-09-30

**Lane:** sole engine lane. Engine **UE 5.8.3, CL 58210709** at
`C:\Users\Ignat\UE5.8\UE_5.8`. No build was run (module DLL already fresh, 30.09).
No `Source/` or `Config/` was modified. No other agent may launch the editor
while this holds — see "Editor left running" at the end.

## 0. How the captures were made (and one hard-won truth)

The command in the brief —
`UnrealEditor-Cmd.exe ... -run=pythonscript -RenderOffscreen` — **cannot produce
pixels on this box.** I proved it, not assumed it:

- In `-run=pythonscript` (commandlet) mode the RHI is **Null**
  (`Saved\shots\probe.log`: `rhiname="Null"`, `gpudriver=""`, `gpu=""`), so
  nothing can render.
- `unreal.EditorLevelLibrary.get_editor_world()` **hard-crashes** in that mode
  (`probe.log`): `EXCEPTION_ACCESS_VIOLATION ... UnrealEditor-FunctionalTesting.dll`.
  Exit code 3.

The working route, which is what this project already uses, is the **full editor
with a real RHI**, launched with MCP on :8000 (`Saved\shots\launch_editor_mcp.ps1`),
then captures via the `EditorAppToolset.CaptureViewport` MCP tool. Notes for the
next lane:

- The MCP plugin exposes only three meta-tools. There is **no dotted tool name**;
  you call `call_tool` with `toolset_name` + `tool_name` (`Saved\shots\mcp.ps1`).
- `CaptureViewport` requires **all six** `annotations` keys
  (`gridSpacing, gridExtent, gridHeight, maxLabelDistance, classFilter, maxLabels`).
- `load_level`'s parameter is **snake_case** (`level_path`), not `levelPath`.
- There is **no cvar setter and no console exec** on this toolset
  (`SearchCVars` is read-only), and the sandboxed `ProgrammaticToolset` cannot
  `import unreal`. So exposure cannot be forced; it has to be *waited out*.

### The exposure trap (this is the single biggest caveat in the report)

`CaptureViewport` renders essentially **one frame per call**, and UE's
auto-exposure is **temporal**. A camera jump + one frame reads a dark night
level as near-black, and the eye's state **carries over between shots**. I proved
both halves:

- Park grid position 025 (the **centre**, at the carousel) rendered pure black
  while the *corner* rendered fully lit — inverted, so brightness is not a
  property of the location.
- The **same** position (025) that was black in the grid, re-shot with 3–5
  settle frames at ~1 s gaps, is **fully readable** (`park\settle_eye_5.png`
  equivalent; see `Saved\shots\settle_eye_5.png`): wall, railing, ground, lamps.

**Consequence:** a single camera-move + single-frame capture is not a
trustworthy measure of *local* lighting. Where a grid frame came out black I
could not distinguish "unlit" from "eye not adapted", so I do not report those as
unlit-areas. All final grids use **3 settle frames per position, keep last**.

`park\025_eye-25.png` and a handful of others remain dark even with settle; those
are corners genuinely outside the lamp pools, but I mark that as *plausible*, not
proven.

### Debug overlays (do not read these as defects)

Every PIE capture carries **editor debug wireframes** — yellow boxes/lines (light
and volume bounds, navmesh/actor selection) and teardrop "bulb" gizmos (point
lights). They are absent in a shipping build. I ignored them as content.

## 1. What was captured and what I actually looked at

New current-grid images written (authoritative counts):

| Level | Grid | Images written | Of which I opened with `read` |
|---|---|---|---|
| L_ParkNight | 7×7 eye + 6×6 hi + 5×5 lo | **110** | 4 |
| L_FactoryNight | 7×7 inner + 6×6 outer + 5×5 high + 4×4 low | **126** | 3 |
| L_TowerNight | 9 vertical + 24 orbit + 5 special | **38** | 4 |
| L_HomeDawn | 3×12 orbit + 8×4 eye + 3 top | **71** | 3 |
| **Total** | | **345** | **14** |

Plus 5 Grandpa close-ups, 6 survey, and settle/probe/gate frames. On-disk PNG
counts in those folders are higher (park 170, fact 186, tower 124, home 133)
because the sweep does not clear its directory and the *first, mis-calibrated*
grid run left stale files. The **current-grid** files are the `eye-/hi-/lo-`,
`inner-/outer-/high-/low-`, `v*/o*/close*`, and `h*/e*/t*` names; the tower
`lo_/mid_/hi_` files are stale first-run and were **not** used for verdicts.

Grid coordinates were **not** guessed — I measured real static-mesh extents first
(`get_extents.ps1`): park X±1800 Y-1650..1559 Z0 (38 meshes); factory X,Y ±6000,
content inner ±1800, Z0..1500 (87 meshes); tower X=0 Y0..146, stacked Z
0/400/800/1200/1600/1720 (23 meshes); home X0..400 Y0 Z≈0 (19 meshes). My first
grids were wildly miscalibrated (factory ~10× too small, home ~10× too large)
and shot mostly void; that is why I re-derived them from data.

## 2. L_ParkNight — the strongest level

Looked at `park\001_eye-1`, `025_eye-25`, `030_eye-30`, `060_hi-11`.

**Geometry — good, correct scale.** A complete, intentional park: a **carousel
pavilion** (octagonal, conical dark roof, pale balustrade, columns, a lamp on the
apex) with **carousel horses under the roof**; a **brick perimeter wall** with a
white baluster railing; a metal **gate**; a tan paved plaza on darker asphalt; a
covered structure, benches, barrels, a cone prop, small figure. Scale is coherent
against the wall and the carousel — no wrong-scale or floating/intersecting
geometry seen.

**Lighting.** ~7 street-lamp gizmos; the carousel has its own fixture; a warm
light pool on the wall/ground reads well from the lit corner and elevated views.
At eye level in the dark corners the scene falls to near-black (see exposure
caveat). No blown-out region; the warm pools are the only bright areas and they
are controlled.

**Materials.** All present and distinct — brick, asphalt, tan paving, plaster
railing, wood, dark carousel roof. **No default grey/white material, no missing
texture, no obvious tiling grid.**

**One note:** a small humanoid figure stands on the wall in `060_hi-11` — likely
the Grandpa actor placed/visible, but it is too small to identify.

## 3. L_FactoryNight — the richest, best-lit level

Looked at `fact\025_inner-25`, `095_high-10`, `070_outer-21`.

**Geometry — the most built-out of the four.** Large industrial hall: red-painted
girders/beams, a **central lit machine** with a lamp fixture, ceiling gantry with
lit strips, shelving/racks, barrels, a wire cage, crates, a ramp, a plank, a back
wall with openings, a dark metal-grate floor. Reads as a real leather-factory
space; no wrong-scale or floating geometry seen.

**Lighting.** Strong red/orange industrial key with warm pools; the ceiling lights
and the central machine lamp are the bright sources. The **red channel is close to
saturated** on large red surfaces — a stylistic choice, not a bug, but worth an
artist's eye.

**Materials.** Distinct (painted red steel, dark grate, warm crates, glowing
emissive machinery). No default material; no missing texture.

## 4. L_TowerNight — real structure, placeholder skin

Looked at `tower\003_v550`, `036_topin`, `020_o800_90`, `037_close`.

**Geometry.** Not empty — a **scaffold/frame of dark wooden and pale light beams**,
a door/panel on a wall, a chrome machine (seen from above), and a compass/emblem
medallion. But it is a **tall narrow shaft (Z 0→1720, only 23 meshes)** and from
a normal viewing distance (`003_v550`, `v550`) it reads as **near-empty**: grey
plane + sky, no tower in frame.

**The defect — placeholder checkerboard.** The floor **and walls** are dominated
by a large-tile **tan/orange checkerboard** (`036_topin`, `037_close`,
`020_o800_90`). This is a placeholder material, not a real surface. It lines up
exactly with the known unfixed defect: the level-material repoint failed with
`SM_Tower_Ground` and `SM_Tower_ShaftShell` — **"no .uasset found"** — so the
real ground/shell were never imported. I did not find a default grey cube, but the
checkerboard is the visible symptom.

**Lighting.** Heavy orange wash (small enclosed space, eye over-opens). No blown
fixture; the orange is the exposure opening, not a broken lamp.

## 5. L_HomeDawn — the weakest level, by a wide margin

Looked at `home\069_t400`, `001_h250_0`, `041_e200_0_0`.

**Geometry — near-empty placeholder shell.** A **vast orange/tan checkerboard
plane** fills the frame from every angle (`069_t400` top-down is *entirely*
checkerboard; `001_h250_0` is an empty plane to a bare horizon). The only content
is a tiny house fragment (a wall with a **window**, a pale wall, a rough
tree-trunk-like column) and one small figure prop. Only **19 static meshes**, extent
X0..400. It matches the known missing `SM_Home_Ground` ("no .uasset found").

**Materials.** The checkerboard is the same placeholder as the tower. This is the
level's defining visual and it is the single worst thing in the project visually.

**Lighting.** Flat, uniform orange (over-opened eye on a small open level). No
distinct fixtures seen.

## 6. Relative quality

**Factory > Park >> Tower > Home.**

- **Factory** — richest geometry, best lighting, most props, real materials.
- **Park** — coherent and well-built; the carousel is a genuine asset; lighting is
  good but the eye-level corners get very dark.
- **Tower** — has a real beam/scaffold structure and a couple of set pieces, but a
  single placeholder checkerboard covers the visible surfaces and the shaft is
  mostly empty.
- **Home** — essentially an empty checkerboard plane with one wall fragment. It
  is a shell, not a level.

The common root cause for Tower and Home is the **same missing ground/shell
meshes** (`SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground` all "no
.uasset found"). Fixing that import is the highest-value single action.

## 7. Requested screens — what I could and could not verify

- **Grandpa close-up / emissive eyes — ATTEMPTED, NOT ACHIEVED.** I located the
  actor: `BP_Threat_C_0` (class `GNThreat`/`Pawn`) at **(-2500, 1500, 116)** in
  L_ParkNight. I shot 14 close-ups at that spot (50–400 cm, several heights,
  editor world and in PIE, with settle). **No character, no body, no emissive eyes
  ever rendered.** Two reasons: (a) the placed actor is the *editor-world* copy
  (`...PersistentLevel.BP_Threat_C_0`); in PIE the live instance lives in a
  separate world that `find_actors` does not address, so my camera framed empty
  space; (b) x=-2500 is **outside the park wall** (park wall ≈ x=-1800) in an
  unlit void. **The emissive-eyes feature is UNVERIFIED headlessly.** This is the
  highest-value thing for a future lane to fix (needs a way to address the PIE
  world / a lit close-up).
- **Main menu / pause / HDR calibration / any cutscene — NOT re-captured; I could
  not reach them live.** Reaching these needs game code (`GNMenuSystem::PresentScreen`
  or widget construction), and this lane has **no cvar setter, no console exec, and
  a python tool that cannot `import unreal`** — so I cannot present the widgets
  headlessly. PIE runs straight into gameplay, not a menu. I am **not** claiming
  they look fine; I did not render them.
  For the record, the **prior lane's** captures already on disk (not mine) show:
  - `gn_menu_main.png` — Main Menu renders three rows (Play / Open Settings / Quit).
  - `gn_settings.png` — **Settings is a one-row "Display Mode" stub with no Back
    button** — a soft-lock (enter Settings, cannot leave). This is a real,
    already-known defect, not something I introduced.
  - `gn_calib_screen.png` — on disk (not re-opened by me).
  These are the project's own prior evidence; I could not independently confirm or
  refresh them.

## 8. Honest bottom line

- Geometry and materials are **genuinely good in Factory and Park** (correct scale,
  real textures, no default-material bleed, no floating/intersecting geometry seen).
- **Tower and Home are placeholder shells** dominated by an untextured checkerboard
  — the single most visible visual defect in the project, traced to three
  ground/shell meshes that were never imported.
- The **biggest measurement caveat**: local lighting brightness from any
  single-frame capture is unreliable (temporal auto-exposure + camera jumps +
  no cvar control). I used settle frames to see geometry, but I make **no claim**
  about per-location lighting levels.
- The Grandpa emissive-eyes close-up and all UI screens remain **unverified** by
  this lane for the tooling reasons above.

## 9. Editor left running

The full editor (real RHI, MCP :8000) is still running as **PID 182516** so no
other agent can/should start one concurrently. Kill it before any UBT build
(`Get-Process UnrealEditor | Stop-Process -Force`), per the build-order rule.

### Flag (not mine, not touched): concurrent Source/ edit

`git status` shows `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp`
modified (+59 lines, mtime 09/30 02:14:04, with a matching build at 02:14:46).
**This engine lane made zero edits under `Source/` or `Config/`.** The change is
a *menu-render test* and appeared during my window, i.e. a different,
source-editing lane was working concurrently. I did not and will not revert or
commit it — flagging only, since it is outside my file ownership.

## 10. Files this lane wrote (all inside my owned paths)

- Scripts: `E:\GNight\Saved\shots\` — `mcp.ps1`, `launch_editor_mcp.ps1`,
  `sweep.ps1`, `make_survey.ps1`, `make_grids2.ps1`, `gen_grids.py`,
  `get_extents.ps1`, `find_threat.ps1`, `probe_capture.py`, `settle_test.ps1`,
  `probe_floor.ps1`, `pie_test.ps1`, `gate_one.ps1`, plus `cfg_*.json`.
- Images: `E:\GNight\Saved\shots\{park,fact,tower,home,surv_*}\` and
  `grandpa*_*.png`, `settle_*.png`, `probe_*`.
- This report: `E:\GNight\Research\visual_verification_2026-09-30.md`.
