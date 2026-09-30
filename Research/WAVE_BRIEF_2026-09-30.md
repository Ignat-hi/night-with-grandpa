# WAVE BRIEF — 2026-09-30, AAA + research + gameplay

**Read this first. Everything here is MEASURED on this build unless marked otherwise.**
Do not re-derive it and do not carry it forward as assumption. If you find a
statement here to be false, say so with the evidence — that has happened repeatedly
and finding it is a win, not a conflict.

---

## 0. THE ONE RULE THAT GOVERNS THIS WAVE: THE ENGINE IS A SINGLE SHARED RESOURCE

There is one Unreal editor and one UBT lock. **UBT fails in under a second while the
editor is open** (`Unable to build while Live Coding is active`, zero compile errors —
nothing is wrong with the code). Last session, **3 of 4 level lanes were starved of the
editor and wrote nothing.**

Therefore, in this wave:

- **PHASE A (this wave, all 16 lanes, fully parallel): research, authoring, downloading,
  code writing, REAPER work. NO editor, NO UBT.** You will not run the editor in Phase A.
  Anything you cannot do without the engine, you *author* and hand off, clearly marked.
- **PHASE B (one serialized lane, after this wave):** one editor session applies all four
  level placements, then one build, then the full test run.

If you find yourself wanting the editor, you are at the Phase A/B boundary. Write the
script, state exactly what it must do, and say `NEEDS-PHASE-B`.

## 1. File ownership is absolute

Two agents must NEVER write the same file. Each brief names the exact paths you own.
If you need a file you do not own, **report it as a dependency and do not touch it.**

Before you write, run `git status --porcelain` and confirm your path is not already
modified by someone else.

## 2. Hard state that must survive — do not touch

- `Content/GN_Character/BP_Threat.uasset` — **verified byte-identical to HEAD**
  (`109DEDAC…C4D3D`). It was regressed once already this session (77,503 B → 43,184 B,
  every anim pin name gone) and restored. **Any write is a critical failure.**
- `BP_Threat anim graph + saved Walk pins + mesh yaw-180`
- `NavMeshBoundsVolume_0` / `RecastNavMesh-Default` / `BP_Threat_C_0` in `L_ParkNight`
- `GN_Face` emissive chain + `antag_eye_mask_4k`
- The disk texture is the ORIGINAL closed-mouth `antag_face_4k` (12,640,359 B, 09-15,
  identical to `antag_face_4k_v40_original.png`). The `v44eyes`/`v45eyes` variants are
  10 MB and are NOT the original — do not swap them in.
- 44 voice lines + subtitles; `GNCharacter`, `GNThreat`, `GNGameUserSettings`,
  `GNVoiceSubsystem`, the 4 levels, `DefaultGame.ini` fixes, ProjectID.

## 3. The engine API facts that have cost this project hours

- **`MaterialExpressionLibrary` is ABSENT in 5.8** (measured). Find the real route or record
  the blocker. Do not invent an API.
- **`unreal.StaticMesh` is IMMUTABLE** — cannot be runtime-patched. Needs a source fix.
- `get_editor_property("bounds")` does **not** exist on a 5.8 `StaticMesh`. A bare
  `except: return None` around it turned a crash into a silent "bounds unreadable" 80 lines
  later, then 0 imports, then a clean exit. **Never swallow an exception silently.**
- `get_bounds()` returns a single `BoxSphereBounds`, **not** a 2-tuple.
- **`TextureSampleParameter2D`'s coordinate input is `UVs` in 5.8, NOT `Coordinates`**
  (measured: `in='Coordinates'` → `False`, `in='UVs'` → `True`). **Probe pin names once,
  print them, then use them.**
- `connect_material_expressions` returns a **bare `False`** on a pin-name miss with no
  diagnostic. That silence once blocked 14 PBR materials and reads exactly like "the build
  did not apply".
- **`SetMaterial(0, m)` through the component WORKS. The struct-write version returns `True`
  and does nothing.** That silent no-op made the factory floor look "already fixed".
- `set_actor_transform` treats **OMITTED fields as IDENTITY**, not "no change". A scale-only
  call once silently zeroed 27 actors. **Always send the complete transform.**
- Actor paths must use the world's real outer name, or the tool returns `null` (not an error).
- `AssetTools.create_asset` wants a factory **INSTANCE**: `unreal.MaterialFactoryNew()` works,
  the bare class raises `Cannot nativize 'MaterialFactoryNew' as 'Factory'`.
- OBJ/FBX importer maps `(x,y,z)` → UE `(x,-y,z)`. Author Z-up. **`.fbx`/`.obj` only** — glTF
  and legacy other formats are rejected.
- `get_bounds`/`get_triangle_count` return **STALE** values on a reused asset path. Import
  under a FRESH name, verify, then move into place.
- **Import scale is 1.0, not 100.** Measured on a 200 L drum (88 cm real): at 1.0 → 88.00 cm
  full height; at 100 → 8,800 cm. The Interchange importer already converts m→cm; 100 is a
  *second* conversion. `FBX_UNIT_TO_CM=100` is for target arithmetic only.
- ambientCG zip members are `<Set>_1K-JPG_<Map>.jpg` — the separator before the resolution
  is an UNDERSCORE. `-1K-JPG_` matches **0 of 5**; `_1K-JPG_` matches all 5.

## 4. The render gate — and why it currently cannot gate

**MATERIAL view mode is UNREACHABLE** (measured: all 40 toolsets enumerated, 776 KB dump at
`_staging/build/render_gate_toolset_scan.txt`; `SearchCVars` is read-only; the Python sandbox
imports only `{math,re,copy,time,datetime,json}`; `viewmode material/8/lit/1` all landed inside
a ±5.5% frame-noise band, i.e. no-ops). **Do not re-prove this.**

The working route:
- **`ShowFlag.Lighting 0`** — BARE form — gives an unlit albedo read.
  ⛔ **`set ShowFlag.Lighting 0` is a silent no-op** (read-back stays `2`). A whole phase was
  lost to that once.
- **`PostProcessing` must stay ON.** Forcing it off blacked the image (proven by two
  byte-identical payloads).
- **Auto-exposure is TEMPORAL: settle 5 frames per capture and record the spread.** A
  single-frame capture of a dark scene is the artefact behind this project's bogus
  "86.7–89% pure black" and "95% black" verdicts. Those became documented facts. Do not
  repeat it.
- Gizmos: selection outlines, `ORIGIN(0,0)` and the annotation grid CAN be removed. **World-origin
  axis lines and the corner axis triads CANNOT** (`ShowFlag.OriginAxis`/`AxisWidget` are not
  exposed cvars in 5.8). Accept them; frame around them.
- **Keep an in-frame control** — a surface you know is textured, next to the one under test.
  Without it the numbers mean nothing. This is how "the floor is a flat fill" became a
  defensible finding rather than an opinion.

### Capture mechanism (the only one that works)
Route captures to `E:/GNight/Saved/shots/<name>.txt` via `AssetTools.write_file` — **only
`.csv`/`.html`/`.json`/`.md`/`.py`/`.txt` are allowed** — then base64-decode to `.png`, then
open it with the `read` tool and **LOOK**. **Never return base64 into your context; the full
output is not loadable.**

The measuring instrument already exists and is calibrated:
`_staging/build/render_gate_texture_probe.py` computes mean / sd / **HF (high-frequency
detail)** per region. **Extend it; do not fork it.** Reference HF values: a tiled concrete
surface scores **3–20**; the quantisation floor is **~0.11**.

### The rule
**A render of a dark scene is evidence about lighting, never about material.** To gate a
material you need a reachable MATERIAL view mode (impossible today), light on the subject
sufficient to read albedo, a recorded settle count, and gizmos off. **Where you cannot meet
those conditions, say the material is UNVERIFIED. Never promote an ambiguous image to a
verified material** — that exact failure produced one retracted claim this session.

## 5. Zero purchases, and provenance before insertion

Free / CC0 / repack sources only, with the licence recorded **before** the asset goes in.
Free is not automatically free: a marketplace EULA still governs a "free" giveaway, and the
licence is read *before* insertion, not after. If a source wants a login (Sketchfab returns
`HTTP 401` anonymously), **stop and report — that decision is the owner's, not an agent's.**

## 6. Two dead premises you must not repeat

- **"Park has no walls/fence"** — REFUTED, walls and a gate exist.
- **"Park ground has a 10 m tile grid"** — a **capture artefact**, not a texture seam. The park
  floor is `M_Asphalt002` and measures HF **7.74** = properly textured.
- "Home is a vast empty checkerboard plane" — STALE, predates the 29-09 rebuild.
- "Tower meshes are missing" — STALE, `SM_Tower_Ground` and `SM_Tower_ShaftShell*` exist.
- "Factory is greybox" — REFUTED, 0 `/Engine/BasicShapes` users.
- **Nanite Foliage is NOT unavailable** — it exists in 5.8, experimental and off by default, and
  `r.Nanite.Foliage=True` is already authored at `Config/DefaultEngine.ini:363`.
- **`M_Concrete002_Ground` is NOT shared with the park floor.** Park floor is `M_Asphalt002`.
  `M_Concrete002_Ground` sits on 2 road barriers and a statue slot.

## 7. The count that must be right

```powershell
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```
→ `Found 100 automation tests`, 100 completed, **100 Success, 0 Fail**, `EXIT CODE: 0`
(`_staging/testrun_full_100.log`).

⛔ **`RunTests` is a PREFIX filter.** `Automation RunTests NightWithGrandpa` alone **silently
skips the 16 `GrandpaNight.*` tests and still exits 0.** That is how `68/68` was carried for a
session. **The `+` is load-bearing.**

⛔ **A regex over source is a claim about source; the engine's own `Found N` is the count.**
A naive `IMPLEMENT_SIMPLE_AUTOMATION_TEST` count was recorded as "100 is a miscount, 85 is
real" — wrong: tests had been *added*.

## 8. Evidence rules

- A claim is `file:line` or a log line **you produced this session**, plus the exact text.
- Never inherit a line number from a brief, a predecessor's note, or another document. If you
  cannot re-verify it, write `UNVERIFIED`.
- **A successful call that changed nothing is a failure.** Verify state changed.
- `rg` is not installed. `Select-String -AllMatches` returns an empty `.Matches` on a string
  that IS present — count lines with `[System.IO.File]::ReadAllLines`, never `.Matches.Count`,
  never `Measure-Object -Line` (it skips blank lines).
- The live UE log **rotates on every launch** and the editor deletes backups mid-session. A
  permanent anchor in a rotating log is a fiction.
- Report what you did NOT manage to do, with the measured reason. Never report partial work
  as done.

## 9. Git

Do not commit. Do not `git checkout`/`reset`/`stash` anything you did not create. If you find
a protected file modified, **report it immediately with the SHA comparison** — do not fix it
silently.
