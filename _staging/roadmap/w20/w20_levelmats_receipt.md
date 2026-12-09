# w20 levelmats fix lane — receipt

Lane: w20-levelmats fix (the only editor lane of the wave). Date: 2026-12-10 (log stamps
2026-12-09 22:41–23:33 UTC / local 03:41–04:33). Project: `E:\GNight`, UE 5.9, branch `main`,
HEAD `820b5bf` plus the wave's pre-existing working-tree changes. Engine: `E:\fortnite\UE_5.9`.

Scope actually written by this lane, and nothing else:

- `_staging/build/ingest_level_materials.py` (Part A, generator fix, +21 lines)
- the 14 `Content/Art/LevelMats/M_{Home_Ceiling,Home_Courtyard,Home_Curtain_Fabric,Home_Floor,
  Home_Floor_Wet,Home_Metal,Home_Metal_Brass,Home_Metal_Painted,Home_Roof,Home_Walls,Home_Well,
  Home_Wood,Tower_Concrete,Tower_Metal}.uasset` (Part B, via the editor)
- everything under `_staging/roadmap/w20/**` (scripts, logs, `before/`, JSON results, this file)

No `Source/`, no `Config/`, no build/UBT, no commit, no edit to `w19_run.ps1` or any w19 stage
script/receipt. Scoped `git status --porcelain -- Content/Art/LevelMats _staging/build/ingest_level_materials.py`
lists exactly those 15 paths, all ` M` (see §6).

---

## 0. The defect this closes

w19's level_frames runs logged, per map, `Failed to compile Material for platform PCD3D_SM6,
Default Material will be used in game.` with per-node sampler mismatches, e.g.
`_staging/roadmap/w19/logs/w19_lf_home_20261209-215004Z.log.copy:3266-3278`:

```
LogMaterial: Warning: [AssetLog] E:\GNight\Content\Art\LevelMats\M_Home_Metal.uasset: Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game.
    (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX.T_Rust004_NormalDX
    (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for /Game/Art/LevelMats/T/Rust004/T_Rust004_Metalness.T_Rust004_Metalness
    (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for /Game/Art/LevelMats/T/Rust004/T_Rust004_Roughness.T_Rust004_Roughness
```

Root cause, measured in the generator: `_staging/build/ingest_level_materials.py` `sample()`
set `texture`, `parameter_name`, `group` and `const_coordinate` and never `sampler_type`, so
every node kept the `Color` default. The mapping is by the texture asset's own name, lowercased.

Before counts, re-derived this session by
`grep -o "M_[A-Za-z0-9_]*\.uasset: Failed to compile Material" <copy> | sort | uniq -c`
(the count is log occurrence lines: 7 per material is the per-permutation repeat; the "1"s are
materials the map references but whose shader state was already partially cached):

| map | before-fix copy | occurrence lines | materials (×count) | first line |
|---|---|---|---|---|
| park | `w19_lf_park_20261209-214443Z.log.copy` | 15 | `M_Home_Wood`×7, `M_Home_Metal`×7, `M_Tower_Concrete`×1 | :3263 |
| factory | `w19_lf_factory_20261209-214600Z.log.copy` | 23 | `M_Home_Well`×7, `M_Home_Metal_Painted`×7, `M_Home_Metal`×7, `M_Tower_Concrete`×1, `M_Home_Wood`×1 | :3268 |
| tower | `w19_lf_tower_20261209-214825Z.log.copy` | 29 | `M_Tower_Metal`×7, `M_Tower_Concrete`×7, `M_Home_Wood`×7, `M_Home_Metal_Painted`×7, `M_Home_Metal`×1 | :3272 |
| home | `w19_lf_home_20261209-215004Z.log.copy` | 73 | ten Home mats ×7 (`Ceiling, Courtyard, Curtain_Fabric, Floor, Floor_Wet, Metal_Brass, Metal_Painted, Roof, Walls, Well`) + `M_Tower_Concrete`×1, `M_Home_Wood`×1, `M_Home_Metal`×1 | :3266 |

The defect affects all 14 generated materials; each map's roster is what that map references.

---

## 1. PART A — generator fix (`_staging/build/ingest_level_materials.py`)

Premise correction: the file has **no top-level `import unreal`** — the editor path uses a lazy
global (`U = None`) set by `require_editor()` (~:1683). The helper therefore resolves the enum
through `require_editor().MaterialSamplerType`.

Line numbers in the updated file: `def sampler_type_for(texture_name)` at **:253** (body to
~:269), and the new write `setp(n, "sampler_type", sampler_type_for(texture_object_name(tex)),
"TextureSampleParameter2D")` at **:2266**, immediately after the texture `setp` at :2264.

`git diff -- _staging/build/ingest_level_materials.py` = **1 file changed, 21 insertions(+)**, no
deletions. The two hunks, verbatim:

```diff
@@ -251,4 +251,23 @@ def texture_object_name(tex):
 
 
+def sampler_type_for(texture_name):
+    """The MaterialSamplerType a TextureSampleParameter2D must declare for this texture.
+
+    MEASURED DEFECT, w19 editor wave 2026-12-10: every generated node left sampler_type at its
+    Color default, so PCD3D_SM6 refused all 14 LevelMats ("Sampler type is Color, should be
+    Normal / Linear Color for <texture>") and the engine substituted Default Material in game.
+    The mapping is by the texture asset's own name, lowercased.  Keep this mapping identical to
+    _staging/roadmap/w20/fix_levelmat_samplers.py and verify_levelmat_samplers.py.
+    """
+    enum = require_editor().MaterialSamplerType
+    name = str(texture_name).lower()
+    if "_normal" in name:
+        return enum.SAMPLERTYPE_NORMAL
+    if any(token in name for token in ("_metalness", "_roughness", "_ambientocclusion",
+                                       "_displacement", "_height")):
+        return enum.SAMPLERTYPE_LINEAR_COLOR
+    return enum.SAMPLERTYPE_COLOR
+
+
 # ---------------------------------------------------------------------------
 # 1.  THE UV RULE  (the load-bearing constant of this whole script)

@@ -2245,4 +2264,6 @@ class Mat(object):
             return None
         setp(n, "texture", tex, "TextureSampleParameter2D")
+        setp(n, "sampler_type", sampler_type_for(texture_object_name(tex)),
+             "TextureSampleParameter2D")
         # The parameter name is a LABEL, not a second asset name.  ...
```

Proof of syntax (the only proof this part can carry without re-running the ingest): 

```
& "C:\Program Files\Python313\python.exe" -m py_compile E:\GNight\_staging\build\ingest_level_materials.py
```

→ exit 0, no output (`PYCOMPILE_CLEAN`; an earlier pass emitted only a docstring `\s`
SyntaxWarning in the w20 editor scripts, since made raw and re-checked clean).

Part A proves the generator can no longer emit Color-default nodes on its next real run. It does
**not** prove the ingest produces byte-identical assets (it was not re-run — that is an editor
lane of its own) and does not by itself fix the 14 existing assets; that is Part B.

---

## 2. PART B — live asset fix (editor, RHI, file route)

Script: `_staging/roadmap/w20/fix_levelmat_samplers.py`. Per material: load → walk
`get_material_expressions` → read each node's `texture` + `sampler_type` → compute desired by the
same mapping → set only when different → `recompile_material` → `save_asset(path,
only_if_is_dirty=False)` → re-read/record. (`only_if_is_dirty=False` is the repo-proven form —
`art_pass_home.py:482`/`:857`; the plain form can no-op on a package the editor does not consider
dirty.)

Command (as run):

```
pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage level_frames -ScriptPath E:\GNight\_staging\roadmap\w20\fix_levelmat_samplers.py -Tag w20_lmats -Marker 'W20 LMATS DONE' -PassPattern 'W20 LMATS VERDICT:\s*PASS' -Env @{ W20_LMATS = '1' }"
```

Observed exit: **0** (`_staging/roadmap/w20/logs/runner_w20_lmats.out.exit` = `EXIT=0`).
Runner line: `W19_RUN VERDICT: PASS stage=level_frames marker_found=True alive_after=0`.
(No exit-code anomaly reproduced this wave: all five w20 runs, B/C/D, observed exit 0.)

Note on the stage label: Parts B and C are run as **override rows of the runner's
`level_frames` stage** (`-Stage level_frames -ScriptPath <fix|verify> …`), so the runner's own
lines say `stage=level_frames` even though the executed script was the fix/verify script. The
stage's default `level_frames.py` was not executed on those two rows; the verdict text in the
log (`W20 LMATS …` / `W20 VERIFY …`) is the authority.

Verdict line — `_staging/roadmap/w19/logs/w20_lmats_20261209-224125Z.log.copy:3921`:

```
[2026.12.09-22.43.02:207][  2]LogPython: W20 LMATS VERDICT: PASS fixed_materials=14 nodes_changed=39 saved=14 compiled_failures=0
```

Marker at `:3922` (`W20 LMATS DONE`). This run predates my `-OutDir` addition, so its log copy
landed in the runner default `_staging/roadmap/w19/logs/` — a runner-written artifact, not an
edit to any w19 file.

Per-material outcome lines (same copy, :3568–:3919), all `compiled_ok=true saved=true errors=0`:

| material | nodes | changed |
|---|---|---|
| M_Home_Ceiling | 3 | 2 |
| M_Home_Courtyard | 4 | 3 |
| M_Home_Curtain_Fabric | 3 | 2 |
| M_Home_Floor | 4 | 3 |
| M_Home_Floor_Wet | 4 | 3 |
| M_Home_Metal | 4 | 3 |
| M_Home_Metal_Brass | 4 | 3 |
| M_Home_Metal_Painted | 4 | 3 |
| M_Home_Roof | 4 | 3 |
| M_Home_Walls | 3 | 2 |
| M_Home_Well | 4 | 3 |
| M_Home_Wood | 4 | 3 |
| M_Tower_Concrete | 4 | 3 |
| M_Tower_Metal | 4 | 3 |
| **total** | **53** | **39** |

Sample change lines: `W20 FIX name=M_Home_Ceiling node=T_PaintedPlaster017_NormalDX sampler 0 -> 3`
(:3568), `..._Roughness sampler 0 -> 6` (:3569) — i.e. `SAMPLERTYPE_Color(0)` →
`SAMPLERTYPE_Normal(3)` / `SAMPLERTYPE_LinearColor(6)`.

Artifacts: `_staging/roadmap/w20/fix_result.json`
(`fixed_materials=14, saved=14, nodes_changed=39, compiled_failures=[]`, 14 records); the 14
assets rewritten on disk at **2026-12-10 03:42** with these sizes (HEAD blob → now):

```
M_Home_Ceiling 20654→21518   M_Home_Courtyard 21276→22933   M_Home_Curtain_Fabric 20738→21905
M_Home_Floor 21240→24633     M_Home_Floor_Wet 21264→23439   M_Home_Metal 20408→22158
M_Home_Metal_Brass 21958→23044   M_Home_Metal_Painted 21970→23587   M_Home_Roof 24170→25992
M_Home_Walls 19626→21870     M_Home_Well 21234→23108       M_Home_Wood 22279→25731
M_Tower_Concrete 21548→23700 M_Tower_Metal 20414→21965
```

Honesty note on that same log: it carries **36** `Failed to compile Material` lines, all at
editor boot / on-demand shader-map load **before** that material's fix (first :3271, last :3902;
the first fix line is :3568 and the last is :3919) — e.g. `M_Tower_Metal` fails at :3892–:3902 and
is fixed at :22.43.02. There are **zero** such lines after the last fix line.

Part B proves: every one of the 14 materials loaded, 39 nodes had the wrong sampler and were set,
`RecompileMaterial` returned an empty error list for all 14, and the save call returned true.
It does **not** by itself prove persistence across processes (the save could lie; the editor's
in-memory object is what was re-read) and it is **not** compile proof for a game/level load —
those are Parts C and D.

---

## 3. PART C — fresh-process read-back (persistence proof)

Script: `_staging/roadmap/w20/verify_levelmat_samplers.py`. A brand-new editor process loads each
of the 14 assets from disk and re-reads every node's `texture` + `sampler_type`, judging by the
same mapping.

Command (as run):

```
pwsh -NoProfile -Command "& 'E:\GNight\_staging\roadmap\w19\w19_run.ps1' -Stage level_frames -ScriptPath E:\GNight\_staging\roadmap\w20\verify_levelmat_samplers.py -Tag w20_lmats_verify -Marker 'W20 VERIFY DONE' -PassPattern 'W20 VERIFY VERDICT:\s*PASS' -Env @{ W20_VERIFY = '1' } -OutDir E:\GNight\_staging\roadmap\w20"
```

Observed exit: **0**. Runner line: `W19_RUN VERDICT: PASS stage=level_frames marker_found=True
alive_after=0` (`_staging/roadmap/w20/logs/runner_w20_verify.out`).

Verdict line — `_staging/roadmap/w20/logs/w20_lmats_verify_20261209-225727Z.log.copy:3578`:

```
[2026.12.09-22.57.50:229][  2]LogPython: W20 VERIFY VERDICT: PASS nodes=53 bad=0 missing_texture=0 load_failures=0
```

Marker at `:3579` (`W20 VERIFY DONE`). Per-node sample at `:3524-3527`:

```
asset=M_Home_Ceiling expr=1 texture=T_PaintedPlaster017_Color sampler=0 desired=0 OK
asset=M_Home_Ceiling expr=2 texture=T_PaintedPlaster017_NormalDX sampler=3 desired=3 OK
asset=M_Home_Ceiling expr=3 texture=T_PaintedPlaster017_Roughness sampler=6 desired=6 OK
asset=M_Home_Courtyard expr=1 texture=T_Asphalt033_Color sampler=0 desired=0 OK
```

Artifact: `_staging/roadmap/w20/verify_result.json`
(`materials_loaded=14/14, nodes=53, bad=0, missing_texture=0, load_failures=[]`); **0**
`Failed to compile Material` lines in the whole copy.

Part C proves the sampler types persisted to disk and read back correctly in a process that never
ran the fix. It does **not** prove the default-material substitution is gone at render time — a
compile at level load is Part D's evidence, and the pixel-level judgement was made by the lead on
the AFTER frames (§4.1), not by this part.

---

## 4. PART D — after-fix frames, four maps

Four sequential bounded runner calls, one editor each, `W19_RUN_TAG=AFTER`, logs directed to
`_staging/roadmap/w20/logs/`. Each ran `_staging/roadmap/w19/level_frames.py` (the existing stage
script, unmodified) against the real level and wrote `<RUN_TAG>_<map>_playerstart.png`.

| map | command env | observed exit | runner verdict | stage verdict line (fresh copy) | frame |
|---|---|---|---|---|---|
| park | `W19_LEVEL='L_ParkNight'` | 0 | PASS | `w20_lf_park_20261209-232956Z.log.copy:3625` `W19 LEVEL_FRAMES VERDICT: PASS map=L_ParkNight frame_bytes=1218760 … rhi=rhi` | `AFTER_L_ParkNight_playerstart.png` 1 218 760 B |
| factory | `W19_LEVEL='L_FactoryNight'` | 0 | PASS | `w20_lf_factory_20261209-233049Z.log.copy:3613` `… PASS map=L_FactoryNight frame_bytes=529933 … pitch_nonzero=6 …` | `AFTER_L_FactoryNight_playerstart.png` 529 933 B |
| tower | `W19_LEVEL='L_TowerNight'` | 0 | PASS | `w20_lf_tower_20261209-233154Z.log.copy:3628` `… PASS map=L_TowerNight frame_bytes=1187185 …` | `AFTER_L_TowerNight_playerstart.png` 1 187 185 B |
| home | `W19_LEVEL='L_HomeDawn'` | 0 | PASS | `w20_lf_home_20261209-233249Z.log.copy:3634` `… PASS map=L_HomeDawn frame_bytes=711129 …` | `AFTER_L_HomeDawn_playerstart.png` 711 129 B |

All four runner lines read `W19_RUN VERDICT: PASS stage=level_frames marker_found=True
alive_after=0`; the four log copies are in `_staging/roadmap/w20/logs/`, and the frames/JSON/
provenance are beside the LF1 set in `_staging/roadmap/w19/level_frames/` as the lane brief
specified ("beside the LF1 set"). The AFTER JSONs record `"run_tag": "AFTER"` for all four maps;
the JSON and provenance filenames are map-keyed, so these four runs overwrote the w19 copies —
which is exactly why the originals were copied to `_staging/roadmap/w20/before/` first and remain
untouched there (mtimes still 03:38, sizes unchanged: 21 657 / 8 217 / 6 872 / 11 021 B JSON and
852 / 868 / 856 / 849 B provenance).

### Before → after `Failed to compile Material`, per map

| map | before (w19 copy) | after (w20 fresh copy) |
|---|---|---|
| park | 15 | **0** |
| factory | 23 | **0** |
| tower | 29 | **0** |
| home | 73 | **0** |

After measurement per copy: `grep -c "Failed to compile Material" <copy>` = 0, and the broader
`grep -c "Failed to compile"` = 0 and `grep -c "Default Material will be used in game"` = 0 on all
four copies.

**Other materials: none.** Answering the question directly: the four after logs contain **zero**
`Failed to compile Material` lines **globally** — not merely zero for the 14 — so no material
asset that these four level loads touched fails to compile, in or outside the 14. Scope caveat:
this is every material those four level-frame runs loaded; it is not a sweep of every asset in
`Content/` (an asset no level loads would not appear).

Frame byte deltas vs the LF1 set (park 1 220 866→1 218 760; factory 493 215→529 933; tower
1 202 402→1 187 185; home 687 865→711 129) confirm the frames were re-captured after the fix; the
delta itself is not interpreted as quality, and the `pitch_nonzero=6` factory field is the stage's
own instrument reading, recorded here as-is.

Part D proves: in four fresh processes, on the real levels, with RHI up, the engine logged no
compile failure and no Default-Material substitution for any material. It does **not** prove the
surfaces now *look* right — that is the eyes gate on the four AFTER frames (§4.1).

### 4.1 Lead eyes gate on the AFTER frames (recorded, not this lane's verdict)

The lane itself performed no eyes verdict; the team lead judged the four
`AFTER_L_*_playerstart.png` frames natively and reported:

- **Home** — the checkerboard/default-texture is gone; plank floor and plaster read as real
  materials.
- **Tower** — checkerboard gone; concrete and metal read as real materials.
- **Park** — unchanged (control).
- **Factory — floor still uniform grey.** Explained as **not** one of the 14: no factory material
  failed to compile in any run (factory before-count was 23 lines, all from `M_Home_*` /
  `M_Tower_*` materials referenced in that map), and this matches the known
  `affected_engine=6` WorldGridMaterial residual recorded in `_staging/roadmap/w17_materials_receipt.md`
  §5 (six non-inventory Poly Haven kit-prop slots left on `WorldGridMaterial`, a materials-
  completeness residual, not a compile defect). The factory grey itself is therefore
  **UNVERIFIED visually** — whether those six slots are what the camera sees is not measured here.

---

## 5. What each part proves, and does not

| part | proves | does not prove |
|---|---|---|
| A | generator source now writes a name-derived sampler type on every node it builds; syntax-clean | that a real ingest run emits correct assets (not run); nothing about the 14 existing assets |
| B | 39 mis-typed nodes across 14 materials were set, recompiled with empty error lists, and saved; assets rewritten on disk | persistence across processes; level-load compile; visual correctness |
| C | the saved assets read back with all 53 nodes correct in a fresh process; no compile failure at that load | render-time substitution is gone (property-level only) |
| D | four fresh level loads compiled with zero material failures and zero Default-Material substitutions | pixel/framing quality — judged by the lead, not this lane (§4.1); the factory floor grey stays UNVERIFIED |

---

## 6. Blast radius / ownership

- Scoped `git status --porcelain -- Content/Art/LevelMats _staging/build/ingest_level_materials.py`
  lists exactly the 14 `M_*.uasset` (` M`) and the ingest script (` M`). No other Content asset,
  no `Source/`, no `Config/` was touched by this lane.
- No build/UBT was run; no commit was made.
- `w19_run.ps1`, `level_frames.py` and every w19 stage script/receipt were read/executed only,
  never edited. The runner's Part B log copy landed in `w19/logs/` because that run used the
  runner default `OutDir`; Parts C/D passed `-OutDir E:\GNight\_staging\roadmap\w20`.
- Every run ended `EDITOR_CLOSED … alive=0`; no editor was left running.

## 7. UNVERIFIED

1. **Factory floor grey is visually UNVERIFIED.** The lead's eyes gate (recorded in §4.1) found
   Home and Tower fixed, park unchanged, and the factory floor still uniform grey; the explanation
   offered is "not one of the 14; matches the `affected_engine=6` WorldGridMaterial residual"
   (`_staging/roadmap/w17_materials_receipt.md` §5), but no measurement ties those six slots to
   what the factory camera sees.
2. The generator fix is syntax-proven only; it has not been exercised by a real ingest run, so
   "the next ingest produces correct assets" is expected, not measured.
3. Shader permutations beyond the one that produced the PCD3D_SM6 messages were not enumerated —
   the evidence is "no failure lines in four fresh RHI level loads", not a per-permutation audit.
4. Frame byte-size changes are recorded, not explained; they may mix material changes with normal
   capture variance (exposure/streaming). No pixel diff was made.
