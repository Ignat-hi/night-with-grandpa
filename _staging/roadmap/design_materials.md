# Level materials — design for finishing the slot job, and for re-running the ingest on UE 5.9

Read-only design lane. HEAD `b0cb55e`. Engine **UE 5.9.0**, CL `60738873`
(`E:\fortnite\UE_5.9\Engine\Build\Build.version`); project `EngineAssociation: "5.9"`
(`NightWithGrandpa.uproject:3`). No editor, no UBT, no git write was performed for this file.
Everything marked **measured** was read from disk this session. Everything that needs the editor is
marked **UNVERIFIED** and has a named instrument below.

> **Premise check, before anything else.** The brief says the three reported "missing" meshes
> "actually EXIST … so the importer failed, not the assets". Half of that is wrong and the half
> that is right changes the diagnosis. The assets exist **now**, but at the time of the failed run
> they did **not**, and `ingest_level_materials.py` contains **no mesh importer at all** — importing
> a `.obj` into a `UStaticMesh` is a separate editor action, not a stage of this pipeline. The
> failure was a missing prerequisite, predicted by the script's own preflight and shipped anyway
> because the prediction was a `NOTE`, not a `FAIL`. Detail and receipts in §2.

---

## 1. What the pipeline does

Executable: `E:\GNight\_staging\build\ingest_level_materials.py` (3 479 lines). Companion design
document: `Research/level_materials_plan_2026-09-28.md`.

### 1.1 Entry points and mode selection

| Entry | What it runs | Evidence |
|---|---|---|
| `python.exe ingest_level_materials.py --dry-run` (standalone, `E:\GNight\.tools\mp-venv\Scripts\python.exe`) | Stage 0 only | `ingest_level_materials.py:31-37`, `:3389-3413` |
| `UnrealEditor*.exe NightWithGrandpa.uproject -ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py` | Stages 1-7 | `:31-37`, `:3415-3450` |

Mode precedence is **flags > `MODE` constant > env var**, in that order (`:3358-3385`).

- `MODE = "REAL"` at `:176`, with a comment "LIVE AS OF 2026-09-29 04:51".
- Consequence: a **bare** `-ExecutePythonScript=` invocation runs the real pass. The header at
  `:166-167` still claims a bare invocation "stays on DRY" — that text is **stale and contradicts
  `:176`**. Treat the code as authoritative: bare invocation = REAL.
- `GN_MATERIALS_MODE` is effectively dead while `MODE` is `REAL` or `DRY`, because `main` only
  consults it when `MODE` is neither (`:3358-3379`). `GN_MATERIALS_FABRIC` is **not** gated that
  way (`:3381-3385`) and is therefore the reliable way to pass the fabric flag under
  `-ExecutePythonScript=`.
- `--real`, `--dry-run`, `--allow-fabric`, `--skip-textures`, `--skip-materials`, `--skip-slots`
  exist (`:3329-3342`). `parse_known_args` is used because Unreal's own argv reaches Python
  (`:3343-3351`).

A dry run rewrites exactly two files — `_staging/build/level_materials_report.txt` and `.json` —
because `dump_reports()` is on every exit path (`:8-13`, `:3137-3147`, `:3316`). It writes no `.uasset`,
no `.umap`, no `Config`.

### 1.2 Stage 0 — preflight (no editor, no asset writes)

`preflight()` at `:1109-1595` prints, in order:

| Gate | What it proves | Line |
|---|---|---|
| `[0-gate]` | Every `(set, map)` stage 1 will import is the same name stage 3 will load, and it exists on disk. A miss **stops preflight**. | `:1126-1175` |
| `[0a]` | UV rule: both levels' OBJs are 1 texture tile per 100 cm, verified off `gen_tower.py:143-144` / `gen_home.py:241` | `:1177-1204` |
| `[0b]` | The 42 actor-slots, with each OBJ's authored `usemtl` read off disk | `:1206-1239` |
| `[0b-bis]` | Completeness in both directions: every `SM_*.obj` on disk has a table row, and every row has an `.obj` | `:1239-1266` |
| `[0b-ter]` | The one BORROW resolves on disk (see §1.5) | `:1268-1295` |
| `[0b-qua]` | Table rows whose mesh `.uasset` does not yet exist. **A NOTE, not a FAIL.** | `:1296-1317` |
| `[0c]-[0h]` | CC0 zip size/CRC, measured pixel sizes, recipes, slot table, emissive, VRAM, tiling self-test | `:1318-1594` |

Current dry receipt: `_staging/build/level_materials_report.txt` — verdict line at `:689` reads
`INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=DRY exit=0 failures=0 unfilled=0 engine_slots=0 -- dry
run: 0 warning(s), 0 failures; no slot verdict (stages 5/5b need the editor)`. `[0b-qua]` at
`:165-167` says **every row in the tables has its mesh asset**, and `[0e]` at `:525`/`:566` says
**42 of 42 actor-slots covered**. A DRY PASS is a claim about sources and recipe tables only; the
report says so in its own text at `:682`.

### 1.3 Stage 1 — textures

`stage1_textures()` at `:2053-2127`. Imports only the maps the recipes use, from 7 ambientCG CC0
sets: **27 textures at 1K** (Color / NormalDX / Roughness / Metalness / AO as each recipe declares).
Naming is one construction site, `texture_asset_name()` (`:205-224`): `T_<set>_<map>` into
`/Game/Art/LevelMats/T/<set>/` (`texture_dir()`, `:226-233`). The archive member match is
`_1K-JPG_` with an **underscore** (`:2086-2093`) — the hyphen form matches nothing.

`import_one_texture()` at `:2023-2050` sets `replace_existing=True` and
`replace_existing_settings=True` (`:2031-2032`): **a stage 1 re-run overwrites the 27 existing
texture assets** at their existing paths. Roughness / metalness / AO / normal are forced linear
after import (`enforce_linear()`, `:1944-1965`) and re-saved (`:1968-2020`), because the factory's
sRGB knob is unreachable through these bindings.

### 1.4 Stage 2 — material parameter collection

`stage2_mpc()` at `:2659-2734`. Reuses/creates `/Game/Art/LevelMats/MPC_TowerWet` with **only**
`Wetness` (scalar) and `WetTint` (vector). It deliberately does not put `RustStreak`, `Biofilm` or
`GrateBacklightBoost` in the MPC: an MPC scalar is one global value with no per-actor override, so
those live as scalar parameters on the individual materials (`:2695-2733`).

### 1.5 Stage 3 — materials

`stage3_materials()` at `:2737-2803`. Builds **18** material assets into
`/Game/Art/LevelMats/` (17 recipes + the labelled curtain placeholder; with `--allow-fabric` the
fabric replaces the placeholder and the count stays 18). One of the 18, `M_GN_Glow_Door`, is built
but deliberately unassigned (`:720`, note at `:1590`).

Builders (all through the `Mat` wrapper, `:2130-2389`):

| Builder | Line | Use |
|---|---|---|
| `new_material()` | `:2392-2509` | creates/wipes the `UMaterial`, sets blend/unlit/two-sided |
| `build_pbr()` | `:2511-2599` | the standard graph: albedo, normal, roughness, optional metalness/AO, four explicit wetness Lerps (no Substrate layer blend), optional `PaintTint` |
| `build_glass()` | `:2602-2626` | procedural grimy glass: Fresnel drives roughness, no texture |
| `build_glow()` | `:2629-2639` | unlit emissive card |
| `build_fabric_placeholder()` | `:2642-2657` | Plaster007 grain standing in for cloth, named `PLACEHOLDER` |

Every verb records a failure and keeps going; any material error makes stage 3 return
`ok=False`, and `main` then **skips stage 5** so no mesh is repointed at a half-wired material
(`:3430-3439`).

### 1.6 Stage 4 — material instances

`stage4_instances()` at `:2811-2864`. Builds **7** `MaterialInstanceConstant`s off two masters:
5 off `M_Home_Wood` and 2 off `M_Home_Metal` (`INSTANCES`, `:640-652` + `:707-713`). Reuses an
existing instance and rewrites its parent/tint/`RoughBias` rather than delete+recreate, because a
delete leaves the object resident and `create_asset` then returns `None` (`:2825-2852`).

### 1.7 Stage 5 — the slot assignment (the actual "repoint")

`stage5_slots()` at `:2867-3012`. The tables are the inventory:

- `TOWER_MESHES` `:331-351` — **15 meshes / 23 actor-slots** (6 ladder instances and 4 service-slot
  instances are extra placed actors, not extra meshes).
- `HOME_MESHES` `:353-374` — **19 meshes / 19 actor-slots**.
- `ASSIGN` `:665-718` — keyed by OBJ name; value `(material asset name, authored usemtl, actor
  count)`.
- `BORROW` `:759-761` — `SM_Tower_Ground -> /Game/Art/AC_Concrete002/M_Concrete002_Ground`,
  read-only, not rebuilt.
- `FABRIC_ASSIGN` `:718` — upgrades `SM_Home_Curtain` to `M_Home_Curtain_Fabric` only when that
  material was built this run.

What "repointed" means technically: `UStaticMesh.set_material(0, mat)` (`:2960-2963`) writes the
**mesh asset's** `FStaticMaterial[0].MaterialInterface`. The actor is not touched, the `.umap` is
not opened, and the level needs no `OverrideMaterials`. The authored `usemtl` name is read back
first and a mismatch is a `WARN` (`:2947-2958`); the write is read back and compared by path
(`:2969-2985`). Every failure branch routes through `unfilled()` (`:831-848`) so the closing check
can see it — this is the structural fix for the 2026-09-29 false green (§2.4).

Mesh resolution probes exactly two folders, `/Game/Art/Tower` and `/Game/Art/Home`
(`:2919-2935`), using `EditorAssetLibrary.does_asset_exist`.

### 1.8 Stage 5b — the /Engine/ sentinel

`check_no_engine_materials()` at `:3015-3122`. Re-reads all 34 mesh assets **from disk** and counts
every `FStaticMaterial` slot whose `material_interface` is `None` or starts with `/Engine/`.
It is deliberately independent of stage 5's bookkeeping. Its stated scope limit
(`:3025-3035`): it reads **mesh assets only**; per-actor `OverrideMaterials` on a placed
`StaticMeshActor` are out of scope because reading them means opening a `.umap`, which this
script's contract forbids.

### 1.9 Stages 6-7 — save and verdict

- Stage 6: `EditorLoadingAndSavingUtils.save_dirty_packages(True, True)` (`:3125-3134`).
- Stage 7: `closing_selfcheck()` (`:3177-3271`) derives the verdict from `RESULT`, not from any
  stage's own conclusion. A successful run must satisfy: stage 5 ran with
  `meshes_ok == 34 == meshes_expected`, zero stage-5 failures, zero `unfilled`; sentinel ran with
  `meshes_read == 34`, `engine_slots == 0`, `null_slots == 0`, `unreadable == 0`; and the global
  `FAILS` list empty.
- `finish()` (`:3274-3317`) writes the machine-greppable line
  `INGEST_LEVEL_MATERIALS VERDICT: PASS|FAIL mode=… exit=… failures=… unfilled=… engine_slots=… …`
  to `_staging/build/level_materials_report.txt` and the same fields to the `.json`, **before**
  returning. This exists because a host teardown fault can eat the process exit code (`:57-68`).

**Under `-ExecutePythonScript=` the process exit code is Unreal's, not this script's. Read the
verdict line, never the exit code** (`:58-68`, `:3312-3315`).

---

## 2. What failed, and why

### 2.1 The failed run, reconstructed

Artefact: `E:\GNight\_staging\build_round4_logpython.txt` (946 lines; file mtime 2026-09-29 07:53
local). The brief's path `_staging/build/round4_logpython.txt` does not exist — the file is one
level up.

Its command line, from `_staging/build_round4_materials_stdout.log:17`:

```
E:\GNight\NightWithGrandpa.uproject -ExecutePythonScript=E:\GNight\_staging\build\ingest_level_materials.py -unattended -nosplash -stdout
```

No `--real`; the run was real because `MODE = "REAL"`.

The run itself:

| Log line | Text |
|---|---|
| `:194-196` | `NOTE  SM_Tower_Ground has a .obj in E:\GNight\_staging\geo\out and a row above, but no .uasset in /Game/Art/Tower or /Game/Art/Home yet. Stage 5 hard-fails on a missing mesh, so this must be imported and saved before the --real run reaches stage 5.` — repeated for `SM_Tower_ShaftShell` and `SM_Home_Ground` |
| `:665`, `:755` | `STAGE 1  TEXTURES`, `stage 1: 27 imported, 0 failed` |
| `:757`, `:760` | `STAGE 2  MATERIAL PARAMETER COLLECTION`, MPC reuses and rewrites Wetness/WetTint |
| `:843` | `stage 3: 18 built, 0 failed` |
| `:861` | `stage 4: 7 created, 0 failed` |
| `:871` | `FAIL  SM_Tower_Ground: no .uasset found in /Game/Art/Tower or /Game/Art/Home` |
| `:874` | `FAIL  SM_Tower_ShaftShell: no .uasset found …` |
| `:886` | `FAIL  SM_Home_Ground: no .uasset found …` |
| `:905` | `stage 5: 31/34 meshes repointed` |
| `:906` | `FAIL  stage 5 had 3 failures` |
| `:941` | `REAL RUN COMPLETE  --  19.9 s, 0 warnings, 4 failures` |
| `:942` | `No slot was left on WorldGridMaterial.  Nothing was defaulted silently.` (same run) |
| `:946` | `SystemExit: 1` |

The four recorded failures are the three mesh `FAIL`s plus the stage-5 summary `FAIL`; there are
three **distinct meshes**.

### 2.2 Why it failed

**Cause: the three mesh assets did not exist yet. Not a path bug, not an import-order bug inside
the pipeline, not a broken importer.**

Evidence, all measured this session:

1. The preflight **said so before stage 1 ran** (`:194-196`). The script's own `[0b-qua]` gate
   (`:1296-1317`) checks exactly `Content/Art/Tower/<name>.uasset` and `Content/Art/Home/<name>.uasset`
   on disk. It found all three absent and emitted a `NOTE`.
2. First git commit containing the three files is `d02e9ee` (2026-09-29 **11:00:25 +0500**,
   "Wave 11: checkerboard GONE…"), i.e. **after** the 07:53 run. `git log --diff-filter=A` on each
   of `Content/Art/Tower/SM_Tower_Ground.uasset`, `.../SM_Tower_ShaftShell.uasset` and
   `Content/Art/Home/SM_Home_Ground.uasset` returns only that commit.
3. The next dry run, at 10:38 local (`level_materials_report.json` `finished_utc
   2026-09-29T05:38:09Z`), reports at `level_materials_report.txt:165-167`:
   `every row in the tables has its mesh asset in /Game/Art/Tower or /Game/Art/Home.` So the import
   happened between 07:53 and 10:38.
4. The probe paths are correct: the assets live at exactly `/Game/Art/Tower/<name>` and
   `/Game/Art/Home/<name>` today (measured: 29 `.uasset` in `Content/Art/Tower`, 19 in
   `Content/Art/Home`). A path bug would fail today too; it would not have healed.

What the script does **not** do: it never imports a mesh. Stage 1 imports textures only; stages 3-4
build material assets. The `.obj -> .uasset` import of the three new shells was an editor-lane
prerequisite that had not been performed when the run started.

### 2.3 The false green, and its status

The same run printed `No slot was left on WorldGridMaterial. Nothing was defaulted silently.`
(`:942`) while three slots were still on it. That was a **real structural defect in the old closing
check**: every stage-5 failure branch called `fail()` + `bad += 1` + `continue`, and none wrote to
`RESULT["unfilled"]`, which was the only list the old check read (`:781-805`,
`RESULT_UNFILLED_RULE`). It is fixed in the current script by `unfilled()` and by stages 5b and 7.

**Caveat that matters for this plan:** stage 5b and stage 7 have **never executed in a real
editor**. `d02e9ee` states they were proven by driving `main()` against a fake `unreal`. The first
real run in §4 is also their first real exercise.

### 2.4 What happened after the failure (why the meshes are not still checkerboard)

The project chose **direct asset-level repointing** rather than re-running the ingest:

- `d02e9ee` (09-29 11:00): `SM_Tower_Ground` and `SM_Tower_ShaftShell` fixed, `WorldGridMaterial`
  4 -> 0 each; `SM_Home_Ground` still carried 4.
- `1d0bfa2` (09-29 12:09): 30 of 33 slots across 18 meshes repointed; the 3 survivors were Park
  vegetation, not Tower/Home.
- `1149b99` (10-01 21:39): `_staging/repoint_meshmats2.py`, **49 explicit pairs** written to the
  mesh assets. Because `StaticMeshEditorSubsystem.set_material` does not exist, the working route
  is writing the mesh's `static_materials` array (`repoint_meshmats2.py:119-153`).
- The same commit reports that the **render did not change** and that the Home checkerboard survived
  the data fix; `Research/level_mesh_repoint_2026-10-01.md` leaves the render question
  UNRESOLVED (capture-mode artifact vs render-time override). That is a separate, still-open
  question and must not be conflated with the slot data question.

**Measured today, pre-editor:** all 48 `SM_*.uasset` files in `Content/Art/Tower` (29) and
`Content/Art/Home` (19) contain **zero** occurrences of `WorldGridMaterial`. Positive controls in
the same scan: `M_Tower_Metal` appears 4-10 times in the metal meshes, `M_Home_*` 21-28 times in
the Home meshes, and the three meshes that failed in round4 now carry `M_Tower_Concrete`,
`M_Tower_Concrete` and `M_Home_Courtyard_Gravel` respectively. **This is name-table evidence, not
a live-slot read** (`Research/level_material_refs_2026-10-01.md` §1: a package's name table keeps
names it no longer references). It is strong enough to say the 10-01 repoint persisted; it is not
enough to sign off the slot verdict. The editor dump in §4 step 2 is the definitive instrument.

---

## 3. The slot accounting: three different denominators

### 3.1 What the pipeline targets

| Level | Mesh assets in the tables | Actor-slots | Authored `usemtl` groups | Which stage writes |
|---|---:|---:|---|---|
| Tower | **15** (`TOWER_MESHES:331-351`) | **23** (13 single-actor meshes + 6 ladder + 4 service-slot) | 5 (`GN_Tower_Concrete`, `GN_Tower_Metal`, `GN_Tower_Glass`, `GN_Tower_WindowGlow`, `GN_Ground_Concrete002`) | stage 5, one `set_material(0, …)` per mesh |
| Home | **19** (`HOME_MESHES:353-374`) | **19** | 19, one per mesh (e.g. `M_SM_Home_Walls`, `M_SM_Home_Door`) | stage 5, one per mesh |
| **Total** | **34** | **42** | — | 34 writes |

"repointed" counts **mesh assets written**, not actor-slots. The actor count only multiplies how
many placed actors inherit the one mesh slot.

### 3.2 Where "39" comes from, and why it is not 34 or 31

`ingest_level_materials.py:307-327` documents the arithmetic move explicitly:

> `2026-09-29 THE ARITHMETIC MOVED, 31 -> 34 meshes and 39 -> 42 actor-slots.`
> `TOWER 13 -> 15 meshes, 21 -> 23 actor-slots` (`SM_Tower_Ground`, `SM_Tower_ShaftShell`)
> `HOME 18 -> 19 meshes, 18 -> 19 actor-slots` (`SM_Home_Ground`)
> `The set_material call count rises with the MESH count, not the slot count: 31 -> 34.`

So:

- **39** = the pre-2026-09-29 **actor-slot** total (21 Tower + 18 Home), before the three new shell
  meshes were added. It is a slot count.
- **42** = the current actor-slot total (23 + 19). The dry report confirms it at
  `level_materials_report.txt:566`: `actor-slots covered by the table: 42 of 42`.
- **34** = the current **mesh** count, i.e. the number of `set_material` calls.
- **31/34** = successful mesh writes in the failed run. The three failures are exactly the three
  newly added meshes.
- **31** was also the old mesh count, which is the coincidence that makes "31/34" and "31 meshes"
  look interchangeable. They are not the same number in the same sentence.

**Verdict: "39/39 slots" is a stale denominator and was never a receipt.** It is not the same as
31/34 and cannot be reconciled to it. The current correct claim is **42 actor-slots across 34
mesh assets**, and even that is unverified as a *slot* claim until an editor dump.

### 3.3 The other denominators in the project's history

| Claim | Source | Denominator | Note |
|---|---|---|---|
| `31/34 meshes repointed` | `build_round4_logpython.txt:905` | 34 mesh assets | failed run; 3 missing assets |
| `30/33 slots across 18 meshes` | commit `1d0bfa2` | 33 slots, 18 meshes | direct repoint, Home/Tower subset |
| `49 pairs` | `_staging/repoint_meshmats2.py:34-88`, commit `1149b99` | 49 mesh assets | 19 Home + 28 Tower + 2 Factory (counted from the file: `Counter({'Tower': 28, 'Home': 19, 'Factory': 2})`). The commit message says "Tower 27", so one of the 28 Tower assets is not counted as a placed level mesh; **which one is UNVERIFIED** — the refs audit that calls `SM_Tower_ShaftShell_V2` "the map's main shell" is name-table evidence only. |
| 48 Tower+Home mesh assets on disk | measured today | 48 | 29 Tower + 19 Home; the pipeline covers only 34 of them |

The 10-01 repoint covers **more meshes** than the ingest (it includes the 14 extra Tower props), but
it does not build materials and it produces no verdict. The ingest covers **fewer meshes** but is
the only path that builds the 18 materials / 7 instances / MPC and produces a machine-checkable
PASS.

---

## 4. The exact re-run plan

One editor lane. Do not run this concurrently with UBT or a second editor (`AGENTS.md` §2.1 rule 5:
UBT refuses to run while the editor is open; one editor lane per wave).

### 4.0 Preconditions and backups

1. No `UnrealEditor`/`UnrealEditor-Cmd` running; no UBT.
2. Record hashes so a side effect is visible, not inferred:
   - `Get-FileHash Content\Art\LevelMats\*.uasset` (all materials/instances/textures)
   - `Get-FileHash Content\Art\Tower\SM_*.uasset`, `Content\Art\Home\SM_*.uasset`
   - `Get-FileHash Content\GrandpaNight\Maps\*.umap`
3. Copy the current `_staging/build/level_materials_report.txt` and `.json` to a receipt path before
   any run: both are **overwritten by every run, including the dry run** (`:3137-3147`, `:3316`).

### 4.1 Step 1 — dry preflight (standalone, no editor)

```
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_level_materials.py --dry-run
```

`--dry-run` is passed explicitly so the result cannot depend on the `MODE` constant. Expected lines:

- `[0-gate]` table with `STAGE 1 IMPORTS == STAGE 3 LOADS` = `yes` on every row
- `every row in the tables has its mesh asset in /Game/Art/Tower or /Game/Art/Home.`
- `actor-slots covered by the table: 42 of 42`
- `PREFLIGHT COMPLETE -- 0 warnings, 0 failures`
- final line `INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=DRY … no slot verdict`

**What this proves:** the 7 CC0 zips are intact, the texture names reconcile across stages, and all
34 table meshes now exist. **What it does not prove:** anything about a material slot. Do not quote
a DRY PASS as a slot verdict.

### 4.2 Step 2 — read-only slot dump in the editor (the pre-state and the true verifier)

Run this **before** the real pass and again **after** it. It writes only a JSON report, never an
asset. Put it at `E:\GNight\_staging\dump_level_slots.py`:

```python
# READ-ONLY. Loads mesh assets and dumps their static_materials. No save, no modify.
import json
import unreal

FOLDERS = ["/Game/Art/Tower", "/Game/Art/Home"]
OUT = r"E:\GNight\_staging\level_slots.json"

lib = unreal.EditorAssetLibrary
rows, problems = [], []
for folder in FOLDERS:
    paths = [p for p in lib.list_assets(folder, recursive=False, include_folder=False)
             if p.rsplit("/", 1)[-1].startswith("SM_")]
    for path in sorted(paths):
        mesh = unreal.load_asset(path)
        if mesh is None:
            problems.append({"mesh": path, "why": "load_asset returned None"})
            continue
        try:
            slots = mesh.get_editor_property("static_materials") or []
        except Exception as exc:
            problems.append({"mesh": path, "why": "static_materials: %s" % exc})
            continue
        rec = {"mesh": path, "slot_count": len(slots), "slots": []}
        for i, sm in enumerate(slots):
            try:
                name = sm.get_editor_property("material_slot_name")
            except Exception:
                name = None
            try:
                mi = sm.get_editor_property("material_interface")
            except Exception:
                mi = None
            p = str(mi.get_path_name()) if mi is not None else None
            rec["slots"].append({
                "index": i,
                "slot_name": str(name) if name is not None else None,
                "material": p,
                "engine": bool(p and p.startswith("/Engine/")),
                "null": mi is None,
            })
        rows.append(rec)
        bad = [s for s in rec["slots"] if s["engine"] or s["null"]]
        print("[SLOTS] %-34s slots=%d engine_or_null=%d %s"
              % (path.rsplit("/", 1)[-1], len(slots), len(bad),
                 " ".join(s["material"] or "<null>" for s in rec["slots"])))

engine = sum(1 for r in rows for s in r["slots"] if s["engine"])
nulls = sum(1 for r in rows for s in r["slots"] if s["null"])
print("[SLOTS] meshes=%d slots=%d engine=%d null=%d unreadable=%d"
      % (len(rows), sum(r["slot_count"] for r in rows), engine, nulls, len(problems)))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"rows": rows, "problems": problems}, fh, indent=1)
print("[SLOTS] DONE -> %s" % OUT)
```

This dump answers the question the byte scan cannot: **which material is actually in each slot**,
and **how many slots each mesh has**. It also covers the 14 extra Tower props that the ingest does
not own, and the Factory floors if `/Game/Art/Factory` is added to `FOLDERS`.

Expected pre-state, from the §2.4 byte scan (candidate names, to be confirmed by the dump):
all 34 pipeline meshes plus the 14 extra Tower props read a `/Game/Art/LevelMats/…` material; no
`/Engine/` and no `None`.

### 4.3 Step 3 — decide the four deltas before writing

A bare real run rewrites **every** slot 0 in the 34 table meshes with the pipeline's `ASSIGN`.
Against the current on-disk candidate names, four meshes would change:

| Mesh | Pipeline assignment (`ASSIGN`) | Current candidate on disk (measured) | Effect of a bare re-run |
|---|---|---|---|
| `SM_Tower_Ground` | `M_Concrete002_Ground` **borrowed** (`:668`, `:759-761`) | `M_Tower_Concrete` | ground switches from tower concrete to the park's ground material |
| `SM_Tower_ShaftShell` | `M_Tower_Metal` (`:671`) | `M_Tower_Concrete` | shell switches from concrete to rust metal |
| `SM_TowerWindow` | `M_Tower_Metal` (`:677`) | `M_Tower_WindowGlow` | window frame switches from emissive to metal |
| `SM_Home_Ground` | `M_Home_Courtyard` (`:684`) | `M_Home_Courtyard_Gravel` | site ground switches from gravel to asphalt |

And one regression if `--allow-fabric` is **not** passed: `ASSIGN["SM_Home_Curtain"]` is the
**placeholder** (`:702`), so stage 5 would replace the current `M_Home_Curtain_Fabric` with
`M_Home_Curtain_PLACEHOLDER` (`:2882-2886`).

Decision required before the run:

- **Recommended:** accept the pipeline's table (it is the authored plan with its reasons, including
  the park-ground continuity note at `:730-750`) and pass `--allow-fabric` so the curtain keeps real
  fabric. Record the four changes in the receipt and let the eyes gate rule on them.
- Alternative: amend the four `ASSIGN` rows and/or add the fabric material to `BORROW` to match the
  live state. That is a source edit and needs its own review; do not do it silently.

### 4.4 Step 4 — the real run (one editor lane)

Modelled on the proven 5.9 runner `_staging/w99_e1_clothfix_go.ps1:36-70` and the suite's argument
list `_staging/run_suite.ps1:482-522`.

```powershell
$ErrorActionPreference = 'Continue'
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$log = 'E:\GNight\_staging\wNN_ingest_real.log'
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

# A target-upgrade modal would block every ExecCmd; -unattended is load-bearing (E1 receipt §5.1).
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$env:GN_MATERIALS_FABRIC = '1'      # reliable under -ExecutePythonScript=; --allow-fabric may not arrive

Start-Process -FilePath $exe -ArgumentList @(
    '"E:\GNight\NightWithGrandpa.uproject"',
    '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding',
    '-nullrhi',
    '-ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py',
    "-abslog=$log"
) -WindowStyle Normal

$start = Get-Date
$deadline = $start.AddSeconds(900)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'INGEST_LEVEL_MATERIALS VERDICT:') { $done = $true; break }
    }
    "t=$([int]((Get-Date) - $start).TotalSeconds)s done=$done"
    Start-Sleep -Seconds 5
}
"=== done=$done ==="
Start-Sleep -Seconds 10
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
```

Why these flags:

- `-unattended` — without it, the 5.9 target-upgrade modal (`Binaries/Win64/GrandpaNightEditor.target`
  is V7/Shared, 5.9 wants V8) blocks before any Python runs; the block is gated by
  `!FApp::IsUnattended()` at `LaunchEngineLoop.cpp:6743` (`e1_cloth_receipt.md:54-58`).
- `-nullrhi` — the E1 lane's attempt without it spent ~9 min compiling editor shaders before
  ExecCmds ran (`e1_cloth_receipt.md:59-61`). This is a data-side operation. If stage 3 reports
  RHI-shaped recompile errors, re-run **with** RHI and a 1800 s deadline.
- No `--real`: `MODE = "REAL"` (`:176`) already selects it, and a bare invocation is the form that
  actually ran on 2026-09-29. Verify the verdict line says `mode=REAL`; if it says `mode=DRY`, the
  run did nothing and the report was overwritten with a dry PASS.
- `GN_MATERIALS_FABRIC=1` instead of `--allow-fabric`: the env var path is not gated on `MODE`
  (`:3381-3385`), while the script's own comments warn that flag tokens after
  `-ExecutePythonScript=` have been lost before (`:170-176`).

Expected stage lines (from the 2026-09-29 run, with the three meshes now present):

```
NOTE  mode REAL, from the MODE constant in this file.
[0b-qua]  every row in the tables has its mesh asset in /Game/Art/Tower or /Game/Art/Home.
STAGE 1  TEXTURES  ->  /Game/Art/LevelMats/T
  stage 1: 27 imported, 0 failed            (30 with --allow-fabric: +3 Fabric031 at 2K)
STAGE 2  MATERIAL PARAMETER COLLECTION  ->  /Game/Art/LevelMats/MPC_TowerWet
STAGE 3  MATERIALS  ->  /Game/Art/LevelMats
  stage 3: 18 built, 0 failed
STAGE 4  MATERIAL INSTANCES  ->  /Game/Art/LevelMats
  stage 4: 7 created, 0 failed
STAGE 5  SLOT ASSIGNMENT  --  StaticMesh.set_material(0, M) on 34 meshes
  stage 5: 34/34 meshes repointed, 0 left unfilled
STAGE 5b  SENTINEL …
  read 34 of 34 mesh assets, N material slots in total
  slots on a /Engine/ material : 0 (none)
  slots reading None           : 0 (none)
  meshes that could not be read : 0 (none)
STAGE 6  SAVE
  save_dirty_packages -> True
STAGE 7  CLOSING SELF-CHECK  --  derived from RESULT, with the counts it checked
  A. stage 5 meshes repointed ............... 34 of 34 expected
  B. /Engine/ sentinel: mesh assets read ... 34 of 34
  C. RESULT['unfilled'] ..................... 0
INGEST_LEVEL_MATERIALS VERDICT: PASS  mode=REAL exit=0 failures=0 unfilled=0 engine_slots=0 -- …
```

### 4.5 Step 5 — verification (all four, or the run is not signed off)

**V5.1 — the run's own verdict, read from disk.** The engine holds `-abslog` open until it is fully
dead (`AGENTS.md` §3 trap 5b), so copy the log with a bounded retry, then read the copy:

```powershell
$src='E:\GNight\_staging\wNN_ingest_real.log'; $dst="$src.copy"
for ($i=0; $i -lt 10; $i++) { try { Copy-Item $src $dst -Force; break } catch { Start-Sleep 2 } }
Select-String -Path $dst -Pattern 'INGEST_LEVEL_MATERIALS VERDICT','stage 5:','stage 5b','read 34 of 34','slots on a /Engine/','slots reading None','meshes that could not be read'
```

PASS requires the verdict line to say `PASS mode=REAL … failures=0 unfilled=0 engine_slots=0`, the
report JSON to have `verdict.stage5_meshes_ok == 34`, `stage5_meshes_expected == 34`,
`sentinel_meshes_read == 34`, `engine_slots == 0`, `null_slots == 0`, `unfilled == []`
(`finish()`, `:3286-3311`), and the stage 7 section to print all three groups with no FAIL item.

**V5.2 — byte scan, with a control.** Zero `WorldGridMaterial` across the 48 Tower+Home mesh assets:

```python
# save as E:\GNight\_staging\scan_worldgrid.py and run: python -I E:\GNight\_staging\scan_worldgrid.py
import glob, os
paths = (glob.glob(r"E:/GNight/Content/Art/Tower/SM_*.uasset")
         + glob.glob(r"E:/GNight/Content/Art/Home/SM_*.uasset"))
bad = []
for p in paths:
    b = open(p, "rb").read()
    n = b.count(b"WorldGridMaterial")
    if n:
        bad.append((os.path.basename(p), n))
print("scanned", len(paths), "with WorldGridMaterial", len(bad), bad)
# controls: both must be > 0 or the instrument is not reading name tables
c1 = open(r"E:/GNight/Content/Art/Tower/SM_Tower_Tank.uasset", "rb").read().count(b"M_Tower_Metal")
c2 = open(r"E:/GNight/Content/Art/Home/SM_Home_Walls.uasset", "rb").read().count(b"M_Home_")
print("controls M_Tower_Metal", c1, "M_Home_", c2)
```

Positive control in the same instrument: `M_Tower_Metal` must still return > 0 in
`SM_Tower_Tank`, and `M_Home_` > 0 in `SM_Home_Walls`. **Instrument limit, stated:**
`Research/level_material_refs_2026-10-01.md` §1 proves a name table keeps names it no longer
references, so a **zero** is meaningful (the name was never written / was dropped on save) but a
**non-zero is not proof of a live slot**. V5.3 is the authoritative check.

**V5.3 — per-slot dump, after the run.** Re-run the §4.2 script and assert, from its JSON:
every one of the 34 pipeline meshes has at least one slot; every slot's `material` starts with
`/Game/Art/LevelMats/` except the one allowed borrow (`/Game/Art/AC_Concrete002/M_Concrete002_Ground`);
`engine == 0`, `null == 0`, `problems == []`; and the dump covers the 14 extra Tower props too.
This is the only instrument that reads the live `FStaticMaterial` rather than a name table.

**V5.4 — actor overrides (the sentinel's blind spot).** The sentinel cannot see
`OverrideMaterials` on placed actors (`:3025-3035`). The name-table audit measured one
`OverrideMaterials` occurrence in `L_TowerNight` (`level_material_refs_2026-10-01.md` §3). Run a
separate read-only census in the editor (or a second script in the same session): iterate
`StaticMeshActor`s, read `static_mesh_component.get_editor_property("override_materials")`, and
report any entry pointing at `/Engine/`. Mark this UNVERIFIED until done.

**V5.5 — the eyes gate.** The slot data says what is assigned; it does not say it looks right.
Capture each level after the run with the camera cvars neutralised and compare against the pre-run
frames. Two measured constraints from this project: single-frame captures with TSR/DLSS enabled are
not valid for judging a fine checker pattern (`d02e9ee`, closing paragraph), and the 10-01 repoint
left the render question open (`Research/level_mesh_repoint_2026-10-01.md:72-86`). Treat a capture
as valid for gross absence only.

### 4.6 Definition of done

The ingest run is done when V5.1 + V5.2 + V5.3 pass and the receipt is committed. The **level
materials job** is done when V5.4 and V5.5 also pass for Tower and Home, including the 14 extra
Tower props that the ingest does not own.

---

## 5. Risks and guards

| # | Risk | Why it bites | Guard |
|---|---|---|---|
| R1 | `MODE = "REAL"` (`:176`) means any bare invocation writes assets; the header at `:166-167` says the opposite | The stale text invites a "safe" bare run that is not safe | Pass `--dry-run` explicitly for dry, never run the script in the editor unless the real pass is intended; check `mode=` in the verdict line |
| R2 | Stage 1 `replace_existing=True` overwrites all 27 textures (30 with fabric) | A re-import can change compression/linear settings and mtimes | Hash `Content/Art/LevelMats/T/**` before; diff after; `--skip-textures` only if the textures are known good (but then no `--allow-fabric`) |
| R3 | Without `--allow-fabric`, stage 5 regresses `SM_Home_Curtain` to `M_Home_Curtain_PLACEHOLDER` | `ASSIGN` defaults to the placeholder (`:702`); the current on-disk candidate is `M_Home_Curtain_Fabric` (live slot UNVERIFIED) | `GN_MATERIALS_FABRIC=1`; or amend `ASSIGN`/`BORROW` before the run |
| R4 | Four `ASSIGN` entries disagree with the live repoint (§4.3) | A blind run silently rewrites authored choices | Run the §4.2 dump first; accept or amend explicitly; record the changes |
| R5 | Pin-name trap: `connect_material_expressions` returns bare `False` on a pin miss | 14 texture-backed materials once aborted with no diagnostic | `Mat.link` now reads the node's real input/output names and tries alternatives (`:2321-2364`); `Mat.sample` falls back to `probe_pins()` (`:2201-2214`); a persistent miss is a recorded stage-3 error and stage 5 is skipped |
| R6 | `TextureSampleParameter2D` input is `UVs` in 5.8, was `Coordinates` in 4.x/5.0; **5.9 is UNVERIFIED** | A rename fails every textured graph | The measured default is `UVs` (`:1873-1877`) with the node-pin fallback; the failure is loud and fail-safe. If it happens, read the `connect_material_expressions(…) returned False; tried …` line, which now prints the real pin list |
| R7 | `UStaticMesh.set_material(0, mat)` in 5.9 is UNVERIFIED | The 5.8 run used it successfully (31/34), but the 10-01 repoint's working route was the `static_materials` array | The stage-5 readback (`:2969-2985`) turns a no-op into `unfilled` + FAIL. If it fails, the fallback is `repoint_meshmats2.py:143-153` (write the struct array) |
| R8 | Stage 5 writes **slot 0 only**; the sentinel checks every slot | A mesh with a second engine slot would pass stage 5 and fail the sentinel, with no pipeline remedy | The §4.2 dump reports `slot_count`; if any mesh has >1 slot, extend the write or record it as open |
| R9 | Stage 5b cannot see actor `OverrideMaterials` | A level actor could override a correctly assigned mesh with an engine material | V5.4 census; the sentinel's limit is documented at `:3025-3035`, not hidden |
| R10 | `save_dirty_packages(True, True)` saves every dirty package in the editor | The editor boots `EditorStartupMap` = `L_ParkNight` (`Config/DefaultEngine.ini:3`), so an unrelated dirty map could be saved | Hash the four `.umap`s before/after; if one changed and was not intended, report before reverting |
| R11 | The exit code under `-ExecutePythonScript=` is Unreal's; a teardown fault can eat it | 2026-09-29 ended in a `SemanticSearch.dll` shutdown fault after the script returned (`:57-68`) | Read the `VERDICT` line and the report JSON; never the exit code |
| R12 | A byte scan is name-table evidence | It cannot distinguish a live slot from a retained name | Zero is accepted as a necessary condition only; V5.3 is the sign-off |
| R13 | The 5.9 target-upgrade modal blocks Python | Measured in `e1_cloth_receipt.md:54-58` | `-unattended`; confirm Python ran by the first `NOTE mode …` line |
| R14 | The engine holds `-abslog` open after the process dies | Reading immediately throws "being used by another process", and a swallowed throw becomes 0-from-null | Bounded Retry copy, then count from the copy (§4.5 V5.1) |
| R15 | Stage 5b/7 have never run against a real editor | Proven only against a fake `unreal` (`d02e9ee`) | Treat the first real run as their acceptance test; if the closing check disagrees with the stage lines, the closing check is what the verdict follows |
| R16 | `-nullrhi` may change `recompile_material` behaviour | E1 used nullrhi for cloth, not materials | Fail-safe: a stage-3 error skips stage 5. Fallback: full RHI, 1800 s deadline |
| R17 | A dry run overwrites the two report files | The receipt of the last real run is destroyed by the next preflight | Copy both reports to a receipt path before every run |

---

## 6. What NOT to do

1. **Do not "fix" the DRY report into a verdict.** `level_materials_report.txt:682` says in its own
   text it makes no slot claim. Editing that line would manufacture the exact false green the
   project spent a day removing.
2. **Do not re-import the three meshes.** They exist; the pipeline imports no meshes. If a mesh were
   genuinely missing, `.obj -> .uasset` is a separate editor action, and the imported asset must be
   saved before stage 5 can see it.
3. **Do not delete or rename `SM_Tower_ShaftShell_V2` or the `_W3` redirectors.** `d02e9ee` records
   two referencers for the old shell; deleting it dangles one. Repoint-or-delete `_W3` first, as a
   separate task.
4. **Do not run a bare `-ExecutePythonScript=` "just to see".** That is a real pass (`MODE:176`) that
   overwrites 27 textures, 18 materials, 7 instances and 34 mesh slots.
5. **Do not run stage 5 without deciding the four deltas and the curtain.** §4.3 is the decision
   point; a "just re-run it" answer silently changes authored materials.
6. **Do not quote "39/39" anywhere.** The denominator is 42 actor-slots / 34 meshes, and no editor
   slot verdict has ever been produced.
7. **Do not sign off on a byte scan alone.** `WorldGridMaterial` absence in the name table is
   necessary, not sufficient; the live slot read is V5.3.
8. **Do not judge the render from one TSR/DLSS frame.** The 10-01 repoint changed the data and the
   frame did not change; that contradiction is still open and could be a capture artifact
   (`Research/level_mesh_repoint_2026-10-01.md:72-86`, `d02e9ee`).
9. **Do not touch `Config/` or `Source/` for this job.** The ingest needs neither; a config change
   would confound the run.
10. **Do not treat the 14 extra Tower props or the Factory floors as covered by the ingest PASS.**
    They are not in its tables. V5.3's dump and V5.4's census are their only coverage.

---

## Appendix A — evidence ledger (what was measured this session)

| Fact | Instrument / citation |
|---|---|
| Engine 5.9.0, CL 60738873 | `E:\fortnite\UE_5.9\Engine\Build\Build.version` (read) |
| Project association 5.9 | `NightWithGrandpa.uproject:3` (read) |
| Failed run command line | `_staging/build_round4_materials_stdout.log:17` |
| Failed run stage lines and FAILs | `_staging/build_round4_logpython.txt:194-196`, `:843`, `:861`, `:871`, `:874`, `:886`, `:905`, `:906`, `:941`, `:942`, `:946` |
| The three meshes first committed after the failure | `git log --diff-filter=A` on the three `.uasset` paths -> `d02e9ee` 2026-09-29 11:00:25 +0500 |
| All 34 table rows now have an asset | `_staging/build/level_materials_report.txt:165-167` (dry run `finished_utc 2026-09-29T05:38:09Z`) |
| 42 actor-slots covered | `_staging/build/level_materials_report.txt:525`, `:566` |
| DRY makes no slot claim | `_staging/build/level_materials_report.txt:682`, `:689` |
| Pipeline stage map, tables, arithmetic move | `_staging/build/ingest_level_materials.py:8-29`, `:307-379`, `:2023-2050`, `:2053-2127`, `:2659-2734`, `:2737-2803`, `:2811-2864`, `:2867-3012`, `:3015-3122`, `:3177-3317`, `:3324-3450` |
| ASSIGN / BORROW / fabric recipe | `ingest_level_materials.py:665-718`, `:759-761`, `:628-638` |
| 49-pair repoint and its route | `_staging/repoint_meshmats2.py:34-88`, `:119-153`; commit `1149b99` |
| Wave 11 / Wave 12 history | commits `d02e9ee`, `1d0bfa2` |
| Render question still open | `Research/level_mesh_repoint_2026-10-01.md:72-86` |
| Name-table evidence limit | `Research/level_material_refs_2026-10-01.md:33-60` |
| Current mesh assets | measured: `Content/Art/Tower` 29 `.uasset`, `Content/Art/Home` 19; zero `WorldGridMaterial` in all 48; controls `M_Tower_Metal` 4-10 and `M_Home_*` 21-28 |
| Current LevelMats root materials | measured: 30 `.uasset`; zero `WorldGridMaterial`, zero doubled `T_T_` prefix; `Albedo` parameter present once per textured material |
| 5.9 launch flags and their reasons | `_staging/roadmap/e1_cloth_receipt.md:54-61`; `_staging/w99_e1_clothfix_go.ps1:27-44`; `_staging/run_suite.ps1:482-522` |
