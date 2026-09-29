# EYES GATE — L_TowerNight / L_HomeDawn, 2026-09-29

**Lane:** sole editor lane. **Verdict: both levels FAIL the "no greybox" bar.**
One of them is additionally a hollow skeleton open to the sky.

Editor launched by this lane at `04:55:47` (PID 128124), MCP live on `127.0.0.1:8000`
(session `932fc6aa…`). Log: `Saved/shots/eyes_lane_editor.log`. **Editor left OPEN** — the
next lane must `kill → build → relaunch` before any UBT run. Nothing was saved; no
`Source/`, `Content/`, `Config/` or other `Research/*.md` file was touched.

## Method actually used

`unreal_*` tools were **not** bound to this session, so the editor was driven over the raw
MCP HTTP endpoint instead (`127.0.0.1:8000/mcp`, JSON-RPC, `-NoProxy`). Wrapper:
`Saved/shots/mcp.ps1`. Two measured contract corrections, both new:

- `CaptureViewport.classFilter` must be a **UClass refPath**, not an actor. An actor
  refPath returns `… is not valid Class for property 'ClassFilter'`. Working value:
  `{"refPath": "/Script/Engine.StaticMeshActor"}`.
- The payload is `returnValue.image.data` (a 1.4 MB base64 PNG string, `mimeType
  image/png`), **not** `returnValue.image` — `returnValue.image` is a dict and
  `len()` on it is 2, which looks exactly like an empty capture.

Captures were driven **inside** the `ProgrammaticToolset` sandbox so base64 never entered
an agent context: `SetCameraTransform` → 4× `CaptureViewport` at the same transform (the
4th used, per the auto-exposure rule) → `AssetTools.write_file` to `.txt` → base64-decoded
to `.png` on the PowerShell side.

Annotations were supplied with all six keys, values chosen to draw nothing:
`gridSpacing=100, gridExtent=0, gridHeight=0, maxLabelDistance=0, classFilter=<UClass>, maxLabels=0`.
Confirmed applied — `grid: {spacingCm:100, extentCm:0, height:0}`, `labeledActors: []`.

**Exposure trap did not bite:** these are warm-lit interiors, and the 4th frame is evenly
exposed in all 8 shots. No brightness claim in this report is a single-frame artifact.

**Editor gizmos leak into the capture even with `bShowUI=false`:** axis widget bottom-left,
`X-`/`Y-` nav buttons bottom-right, light-bulb sprites, an `ORIGIN (0,0,0)` widget, and
yellow light-bounds wireframes. Not content. Ignore them when judging.

## Level geometry as measured (bounds, cm; Z is up)

`L_TowerNight` — 55 actors, 21 static meshes. Nothing at the origin except `Brush_0`; the
build starts at the origin in Z. `StaticMeshActor_0` = 1160×1030×296 slab, top face at
z=276. `_1` = 1000×1000×1330 block, z 270→1600. `_2` = 1006×1006×1481, z 240→1721.
`_3`/`_4`/`_5`/`_6` = upper stages z 1712→2200. `_7` = catwalk 2207 cm long, x 437→2644,
z 1894→2163. `_11`–`_16` = six stacked 74×70 segments, z 0→1960. `_18`/`_19`/`_20` =
three balconies at +Y, z 400/800/1200. `_17` sits *below* the floor (z −295→−117).

`L_HomeDawn` — 50 actors, 17 static meshes. One long 15.6 m × 8.5 m single-storey shell.
`_0` = outer shell, z −7→250. `_17` = inner shell, z 6→248. `_1` = roof slab z 270→420.
`_2` = ceiling plane z 230→250. `_5`/`_6` = a 15.5 m long 1.7 m partition on −Y. `_16` =
a 3.2×4.6 m slab **0.01 cm thick** (a flat plane at z=0 — rug/decal-style mesh). `_15`
sits *outside* the shell at y +644→+755.

## The 8 captures

### L_TowerNight

**`E:\GNight\Saved\shots\tower_01_wide_interior.png`** — corner of the pump hall at
(−450,−450,420) looking up at yaw 45 / pitch 18.
Steel lattice with X-bracing and gantry decks; a lit interior glow; **sky visible on every
side**. A vertical column at frame-right carries a grey/white checkerboard. Light-bulb and
drone icons are editor gizmos.
→ *(a)* partially: warm-lit surfaces have micro-detail, but a checkerboard material is
present. *(b)* checker squares ~25 cm on structural steel — implausible. *(c)* sky through
the structure. *(d)* **still reads greybox** — a skeleton, not a room.

**`E:\GNight\Saved\shots\tower_02_close_texture.png`** — catwalk railing at readable
scale, 2–4 m out.
Railing rail and posts. The rail's inner face shows genuine fine speckle (rough metal), but
the posts and beam ends are **checkerboard**. Behind the railing: **no wall at all** — sky
above, and bottom-left the **WorldGridMaterial plane with its grid lines receding to the
horizon**.
→ *(a)* no, on the dominant surface. *(b)* **obviously wrong** — 25 cm checker on painted
steel. *(c)* **the WorldGrid grid to the horizon is still present.** *(d)* yes, greybox.

**`E:\GNight\Saved\shots\tower_03_void_check.png`** — dead centre of the pump hall
(0,0,340), yaw 45 / pitch 10. **This is the decisive shot.**
A large **checkerboard** central box, checkerboard ceiling planks, checkerboard beams.
**The lavender/purple sky fills the left third, the right third, and every gap between the
beams.** There is no wall on any side.
→ *(a)* **no.** *(b)* checker squares ~40 cm on the main box. *(c)* **the level is open to
the sky on all sides.** *(d)* **yes, greybox — and the earlier "open to the void" defect is
NOT fixed.** The `StaticMeshActor_1` 1000×1000×1330 block that the bounds suggest should be
the pump-hall shell is, in render, a lattice frame with daylight through it.

**`E:\GNight\Saved\shots\tower_04_catk_walk_void.png`** *(bonus — the one good shot)* —
inside the tower top at (400,0,2000) looking +X down the catwalk.
**This looks genuinely good.** A 20 m perspective corridor: corrugated-metal wall on the
right with visible vertical striations, dark blue-grey painted-steel railing on the left
with plausible posts, a **grating deck** whose bar pattern is at a believable scale, and
railing shadows striping the floor. A point light flares mid-frame. The catwalk recedes to
a **real** far structure at the vanishing point (the x 2610–2692 block) — so the catwalk
leads somewhere, it does **not** end in void.
→ *(a)* **yes**, real materials. *(b)* plausible. *(c)* nothing floating; sky above the
railing is correct for an open-air catwalk. *(d)* **no — this shot does not look greybox.**

**Contradiction worth flagging:** the tower *top* has real materials and real enclosure; the
tower *pump hall and mid-shaft* has checkerboard and no enclosure. The 39 material slots
were not applied uniformly, or were applied to the wrong actors.

### L_HomeDawn

**`E:\GNight\Saved\shots\home_01_wide_interior.png`** — room corner at (120,−580,165),
yaw 24 / pitch −1.
Fully enclosed corner — wall, ceiling edge, a beam, a dark door-like rectangle. But
**every surface is a ~40–50 cm checkerboard**, warm-lit.
→ *(a)* **no.** *(b)* **obviously wrong** — 40 cm checker on interior plaster. *(c)* nothing
black, nothing floating. *(d)* **yes, greybox.**

**`E:\GNight\Saved\shots\home_02_close_texture.png`** — furniture cluster at ~3.7 m.
Checkerboard on walls and partition, unambiguous at close range: big squares, per-square
brightness variation, noise inside each cell. A **real window frame** with four panes and a
lit strip; a real doorway; and the floor at bottom-right shows a **directional plank
texture** that may be a genuine material. Yellow light-bounds wireframe overlay.
→ *(a)* **no on walls; possibly yes on the floor.** *(b)* **obviously wrong** on walls.
*(c)* nothing missing. *(d)* **yes — walls are blockout.**

**`E:\GNight\Saved\shots\home_03_void_check.png`** — far corner (1450,−500,190) looking
back down the room's length, yaw 156 / pitch −2.
**The room IS properly enclosed** — ceiling, two walls meeting in a corner, a doorway into a
further room with a stair/bench, a left partition, floor at bottom-right. **No sky, no void,
no WorldGrid.** The ceiling reads as planks. Walls are checkerboard. A point light sits so
close to the ceiling that it blows out to white. Light-bulb sprite and `ORIGIN` widget are
gizmos.
→ *(a)* **no** on walls; ceiling looks plank-textured. *(b)* **wrong on walls.** *(c)* the
blown ceiling hotspot is a lighting bug, not missing geometry. *(d)* **enclosure is fine,
surfaces are blockout.**

**`E:\GNight\Saved\shots\home_04_exterior.png`** *(bonus — the second decisive shot)* —
outside at (780,−900,400) looking at the house, yaw 0 / pitch −22.
**The house floats.** Right of frame: roof slab, wall, and then **nothing underneath** — no
ground, no terrain, no base, no foundation. The entire left and centre of frame is the
**WorldGridMaterial grid plane running to the horizon** (tinted orange by the dawn
directional light and the height fog). The exterior wall and roof do carry a **plank/wood
grain** that looks like a real material.
→ *(a)* **yes on the exterior shell.** *(b)* plausible on the exterior. *(c)* **the ground
is missing entirely and the world grid runs to the horizon** — the `NavMeshBoundsVolume`
spans −1200…2000 × −1400…1400 over nothing. *(d)* **the exterior is a bare slab in a void.**

## Answers to the three questions, plainly

**Are the real materials showing?** Partially, and not where the claim said. `L_TowerNight`'s
catwalk/tower-top and `L_HomeDawn`'s exterior shell, window frame and floor do show real
textures. `L_TowerNight`'s pump hall and mid-shaft, and **all** of `L_HomeDawn`'s interior
walls, show a checkerboard placeholder. The "39 actor-slots now read a real material" claim
is **not** what these renders show.

**Is tiling plausible?** No, where the checkerboard is. Squares measure ~25 cm on structural
steel and ~40–50 cm on interior plaster. That is a placeholder pattern, not a tiling error in
a real texture.

**Anything black, missing, or floating?** Nothing black. Two things missing and one floating:
`L_TowerNight` has **no enclosing shell** in the pump hall (daylight through every side) and
still shows the **WorldGrid grid to the horizon** behind the railing; `L_HomeDawn` has **no
ground at all** and the house **floats** over the world grid.

**Does it still look like greybox?** `L_TowerNight`: yes, in the pump hall. `L_HomeDawn`:
yes, inside.

## What the material identity actually is — UNVERIFIED

I could not confirm which material each surface is using. `ObjectTools.get_properties`
returns **`null` for every `StaticMeshComponent` object-reference value** through this bridge
— `StaticMesh`, `overrideMaterials`, `overlayMaterial` and 7 others all came back `null` on
`StaticMeshActor_0/2/11/17`, while non-object values like `overlayMaterialMaxDrawDistance`
resolved normally. `list_properties` does enumerate (162 keys/component) but the read-back
is empty. **So the checkerboard's identity — engine default material, an unassigned slot, or
a deliberately-authored checker placeholder — is UNVERIFIED.** It does not change the gate
verdict; all three readings fail it. The next lane should check it through a path that
serialises object refs, not through this MCP object bridge.

## Files written by this lane

- `Saved/shots/mcp.ps1` — raw MCP HTTP wrapper
- `Saved/shots/capture_tower.py`, `capture_home.py`, `roster2.py`, `meshes.py`,
  `probe_capture.py`, `probe_shape.py`, `probe_mat.py`, `probe_mat2.py`, `roster.py`
- `Saved/shots/tower_0{1..4}_*.png/.txt`, `home_0{1..4}_*.png/.txt`
- `Saved/shots/eyes_lane_editor.log`
- `Saved/shots/tower_rows_flat.txt`, `tower_meshes.json`, `roster_tower.json`,
  `tower_capture_report.json`, `probe.txt`
- `Research/eyes_tower_home_2026-09-29.md` — this file
