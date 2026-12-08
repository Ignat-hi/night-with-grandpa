# Factory Rotator probe — preparation receipt (roadmap P2)

Lane: editor-script preparation. Date: 2026-12-07. Author: preparation lane
(no editor launch, no build, no project edit, no commit).

Deliverable:
`E:\GNight\_staging\roadmap\editor\factory_rotator_probe.py` (new, 703 lines).

Status: **prepared and locally validated; NOT yet run in an editor.** The run
belongs to the next editor lane. Nothing in this receipt is an editor
measurement of the map.

---

## 1. The premise is stale in one direction and open in another

`docs/ROADMAP.md:257` (from `_staging/roadmap/oc_1_todos.md` #7) says:

> **Factory rotator map not re-run** after the tuple fix.

That is true of the **art script** and false of the **live map**. Measured
from files on disk:

| Fact | Evidence |
|---|---|
| The factory art tables were corrected to `(0.0, -62.0, 18.0)` and say "map NOT re-run" | `_staging/build/art_pass_factory.py:1499-1503`; `_staging/build/art_pass_factory_v2.py:1748-1752` |
| The live map **was** fixed separately, one day later | `_staging/build/w33_factory_spots.py` — bug signature `roll ~ -62 AND pitch ~ +18` (`:49-50`), write `Rotator(roll=0.0, pitch=-62.0, yaw=18.0)` (`:54`), read-back tolerance 0.5 deg (`:58`), save (`:73-78`) |
| The fix claims to have persisted | `_staging/w33_factory_spots.json`: `fixed=6` (`AAA_Task_00..05`), `left=0`, `errors=0`, `saved=true`; commit `1952324` ("factory task spots re-aimed (0,-62,18), persisted+verified") |
| The 6 lights were the entire SpotLight population at the time | `left=0` in the same receipt |

So the open question is **not "fix the factory"** — it is **"did the
2026-10-17 state survive the UE 5.9 migration (`ce1fa9e`) and later
re-saves?"** That is exactly what a safe, read-only probe should answer
before any edit lane is chartered. It is also the factory's equivalent of
the tower's w44 fresh-process verify, which the factory never had.

The factory's rotator surface is narrower than the tower's:

- **One rotation row class**: `AAA_Task_*` SpotLights (the task lights).
- **Every StaticMeshActor producer is yaw-only**: `art_pass_factory_v2.py:1476`
  writes `(0.0, 0.0, yaw)` and `:1810` writes `(0.0, 0.0, 0.0)`. Independently
  recorded in `Research/rotator_scale_bug_sweep_2026-10-07.md:204` ("every
  producer writes yaw into the third slot ... safe by convention").
- No factory wall-prop pitch table exists (unlike the tower's 13-actor wall
  turns).

---

## 2. Method reproduced — exactly, with the formula stated

### Gate A — rotation (tower w44 method)

`_staging/gnq/cmd_010.py:35-55`, receipt `_staging/w44_tower_fresh_verify.json`:

```
got  = [round(r.roll, 3), round(r.pitch, 3), round(r.yaw, 3)]
want = [round(exp[0], 3), round(exp[1], 3), round(exp[2], 3)]
got == want  -> ok, else bad
guard: roll ~ 0 and pitch != 0 for the row class (cmd_010.py:52-55)
```

Reproduced in the probe at `run_probe()` (task loop and the `AAA_` mesh loop).
The plan for the factory is a single embedded row, `TASK_TARGET_RPY =
(0.0, -62.0, 18.0)` — the value in the fixed table **and** the value w33 wrote
to the map (`w33_factory_spots.py:54`), so the target has two independent
sources.

The component order is `[roll, pitch, yaw]` everywhere and is stated in the
JSON (`"rot_order"`) and in every print (`rot_rpy=`). This is load-bearing:
`_staging/w13_park_census.py:70-71` wrote `[pitch, yaw, roll]`, and the
resulting misread produced a 630 cm "toppled" artefact on the park lamps
(`_staging/w18_RECEIPT.md:77-89`).

### Gate B — bounds self-consistency (park-lamps fit)

`_staging/build/w18_lamp_arith.py:76-82`, the gated fit that settled the park
lamps. For a box of local full span `e = (X, Y, Z)` scaled to
`(X*sx, Y*sy, Z*sz)` and rotated by a UE FRotator (roll about X, then pitch
about Y, then yaw about Z, `R = Rz @ Ry @ Rx`), the world AABB span is:

```
span_i = sum_j |R_ij| * e_j          (support function; exact for a box)
```

The probe computes the local box from `UStaticMesh::GetBounds().box_extent`
(half-extents, so `e = 2 * box_extent * actor_scale`) and compares against
`AActor::GetActorBounds(False)` (`2 * extent`).

**The control is in-script and gating.** `math_gate()` runs the same 150-case
roll/pitch/yaw grid as `w18_lamp_arith.py:89-92` against direct 8-corner
rotation and **raises** on any error `>= 1e-6 cm` before any verdict can
print (`w18_lamp_arith.py:98` did the same). Local result below.

Why Gate B exists here at all: a rotation triple and an AABB are two
measurements of one state. If they disagree, the instrument is lying and no
number it prints may be trusted — the park-lamps lesson. The probe gives the
fit a second chance with the component's own `relative_scale3d` before
recording `bounds_bad`, so a component-scale mismatch is not misreported as
a rotation defect.

---

## 3. What is judged vs what is only reported

| Actor class | Judged | Rule | Source |
|---|---|---|---|
| `AAA_Task_*` SpotLight | **ok/bad** | `rot_rpy == (0, -62, 18)` at 3 dp | `art_pass_factory_v2.py:1748-1752`; `w33_factory_spots.py:54` |
| Other `AAA_*` StaticMeshActor | **ok/bad** | `abs(roll) < 0.5` and `abs(pitch) < 0.5` (table is yaw-only) | `art_pass_factory_v2.py:1476`, `:1810`; `rotator_scale_bug_sweep_2026-10-07.md:204` |
| `AAA_*` StaticMeshActor, bounds | **bounds_bad** | Gate B residual `<= 0.5 cm` | `w18_lamp_arith.py:76-82` |
| Non-`AAA_` StaticMeshActor | **SUSPECT only** | `FACTORY_TASK_BUG (-62,18,0)` or `TOWER_WALL_BUG (90,0,0)` within 2 deg | `w33_factory_spots.py:49-50`; `tower_rotator_fix_2026-10-18.md:26-31` |
| Non-SpotLight lights, other classes | census only | — | — |

The verdict is `PASS` only when: no bad task rotation, no missing label from
the measured six-label roster, no bad `AAA_` mesh rotation, no bounds
disagreement, at least one task light exists, and **zero read errors** (a
count from an exception is not a result).

A `SUSPECT` line is deliberately not a defect: the probe owns no plan row for
manually placed actors, and calling one bad from a fingerprint alone would
repeat the park-lamps misread in the opposite direction.

---

## 4. API verification — every `unreal.*` call checked

Engine source is `E:\fortnite\UE_5.9` (the 5.9 tree named in AGENTS §1).
Project provenance is a script that already ran, preferred where available.

| Call in the probe | UE 5.9 source | Project provenance |
|---|---|---|
| `get_editor_subsystem(unreal.LevelEditorSubsystem)` | subsystem class in `LevelEditor/Public/LevelEditorSubsystem.h` | `_staging/gnq/cmd_010.py:8`; `_staging/home_actors.py:95` |
| `LevelEditorSubsystem.load_level(path)` -> bool | `LevelEditorSubsystem.h:209-210` (`UFUNCTION(BlueprintCallable)`, default `UnsavedChangesPolicy=Fail`) | `_staging/home_actors.py:95-96`; `_staging/level_census_2026-10-01.py:112` |
| `LevelEditorSubsystem.get_current_level()` | `LevelEditorSubsystem.h:239-240` | `_staging/home_actors.py:105-112`; `_staging/home_verify.py:55-56` |
| `UnrealEditorSubsystem.get_editor_world()` | `UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:49` | `_staging/gnq/cmd_010.py:13`; `_staging/home_actors.py:107` |
| `EditorActorSubsystem.get_all_level_actors()` | `UnrealEd/Public/Subsystems/EditorActorSubsystem.h:167-168` (`UFUNCTION(BlueprintCallable)`) | `_staging/gnq/cmd_010.py:7,23`; `_staging/w33_factory_spots.py:35-36` |
| `actor.get_actor_label()` | reflected actor API | `_staging/w33_factory_spots.py:45`; `cmd_010.py:27` |
| `actor.get_class().get_name()` | — | `_staging/w33_factory_spots.py:43` |
| `actor.get_actor_rotation()` -> `.roll/.pitch/.yaw` | `GameFramework/Actor.h:2508` (`GetActorRotation`) | `_staging/gnq/cmd_010.py:41-43` |
| `actor.get_actor_location()` / `get_actor_scale3d()` | `Actor.h:1709-1710` (`GetActorScale3D`, `UFUNCTION`) | `_staging/build/art_pass_factory_v2.py:2114`; `_staging/homecol_fix.py:157` |
| `actor.get_actor_bounds(False)` -> `(origin, extent)` | `Actor.h:1610-1611` (`UFUNCTION(BlueprintCallable) GetActorBounds`, extent is **half** size) | `_staging/homecol_final4.py:267`; `_staging/homecol_truth.py:212`; `_staging/w13_park_census.py:87` |
| `actor.static_mesh_component.static_mesh` | — | `_staging/homecol_truth.py:81`; `_staging/homecol_fix5.py:107`; `_staging/w13_park_census.py:106-109` (the note there: `a.static_mesh` is None; the component path is the working one) |
| `mesh.get_bounds().box_extent` | `Engine/StaticMesh.h:2241-2242` (`UFUNCTION(BlueprintPure) GetBounds`, returns one `FBoxSphereBounds`) | `_staging/build/art_pass_factory_v2.py:1077,1091`; `_staging/build/art_pass_park_v2.py:1496` |
| `EditorLoadingAndSavingUtils.load_map(path)` (fallback only) | — | `_staging/build/w33_factory_spots.py:28` (ran against `L_FactoryNight`) |
| `unreal.Rotator` keyword args | `NoExportTypes.h:851-864` + native-make short-circuit (per `AGENTS.md` / `_staging/roadmap/v_59.md:29-31`) | runtime proof `_staging/gnq/res_007.txt` |

**Rotator construction count in the probe: 0.** This is a read-only probe, so
no rotation is built; the keyword form is documented in the module docstring
as the only allowed form for any future edit lane.

`-nullrhi` map loading is proven on this path: `_staging/pyscript_cams2.log:1267-1268`
("Streamline not implemented for the Null RHI") and `:2669`
(`Cmd: MAP LOAD FILE="...L_FactoryNight.umap"`).

`find_actors` is **not used anywhere** — it filters on label and is a known
false-negative instrument (AGENTS §2.5). The probe enumerates with
`get_all_level_actors()`.

---

## 5. Local validation — evidence, run 2026-12-07

### 5.1 Syntax

```
"C:\Program Files\Python313\python.exe" -I -m py_compile
    E:\GNight\_staging\roadmap\editor\factory_rotator_probe.py
-> PY_COMPILE_OK   (exit 0)
```

### 5.2 Dry run (no editor)

```
python -I factory_rotator_probe.py --dry
-> GATE1 closed-form AABB fit: cases=150 worst_error=0.000000000 cm
-> GATE1 PASS (worst < 1e-6 cm)
-> DRY plan printed (map, method, target, roster, rules, tolerances, command)
-> DRY: unreal is not importable here (ModuleNotFoundError) -- expected
   outside the editor
-> exit 0
```

`--dry` is stronger than the brief asked: it prints the plan **and** runs the
gating math control, so the local validation is a measurement, not a claim.

### 5.3 AST audit

```
except handlers          = 15
bare `except:`           = 0
mutating calls           = []      (modify / set_actor_* / save_* / spawn / destroy)
write_through=True       = present
unreal.Rotator(          = 0 occurrences
```

### 5.4 Gate B discrimination test (pure math, no editor)

A box of full span `(200, 100, 50)` rotated by yaw 90 must measure
`(100, 200, 50)`:

```
resid, correct order (roll,pitch,yaw) = (0,0,90)   ->   0.000 cm
resid, w13's swapped order as (90,0,0)             -> 150.000 cm
GATE_B_DISCRIMINATES=YES
```

So Gate B does catch the exact `[pitch, yaw, roll]` misread that produced the
park-lamps incident.

### 5.5 End-to-end control-flow run against a FAKE `unreal` module

An inline harness injected a fake module (fake world, fake subsystems, seven
fake actors: one good task light, one bug-fingerprint task light, one whose
rotation read raises, one good mesh, one table-illegal mesh, one
bounds-mismatched mesh, one tower-fingerprint non-script mesh). Result:

```
TASK ok  AAA_Task_00 rot_rpy=[0.0, -62.0, 18.0]
TASK bad AAA_Task_01 rot_rpy=[-62.0, 18.0, 0.0] ... FINGERPRINT=(-62,18,0)
TASK bad AAA_Task_02 reason=rotation unread
TASK MISSING AAA_Task_03/04/05
SM ok / SM bad / BOUNDS bad (both kinds)
SUSPECT SM_Random fingerprint=TOWER_WALL_BUG
SUMMARY actors=7 ... errors=1 ...
VERDICT FAIL (task_bad=2, task_missing=3, sm_bad=1, bounds_bad=2, errors=1)
MAIN_RC=0
```

This proves the control flow, the verdict arithmetic, and every error branch.
It does **not** prove API compatibility with a real editor — that is the run's
job. The JSON this fake run wrote (`_staging/roadmap/factory_rotator_probe.json`)
was **deleted**; it was never a measurement of the map, and the path is left
free for the real run.

---

## 6. The exact editor command

Use the canonical runner; it carries the correct quoting, the headless flags,
the timeout, the log copy and the Python error extraction:

```
pwsh -File E:\GNight\_staging\run_pyscript.ps1 `
     -Script E:\GNight\_staging\roadmap\editor\factory_rotator_probe.py `
     -Tag factory_rotator_probe -TimeoutSeconds 900
```

What it launches (from `_staging/run_pyscript.ps1:21-43`):

```
E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe
  "E:\GNight\NightWithGrandpa.uproject"
  -unattended -nopause -nosplash -log -NoLiveCoding -nullrhi
  -ExecutePythonScript=E:\GNight\_staging\roadmap\editor\factory_rotator_probe.py
  -abslog="E:\GNight\_staging\pyscript_factory_rotator_probe.log"
```

- `-unattended` is load-bearing on 5.9: without it a modal "Target Upgrade
  Required" dialog blocks ExecCmds (proven and documented at
  `_staging/w99_e1_clothfix_go.ps1:27-35`).
- `-nullrhi` is the runner's default and is right here: the probe reads data,
  never a render buffer. Map load under Null RHI is proven (§4).
- If `load_level` ever fails under Null RHI, the probe says so and suggests
  re-running with `run_pyscript.ps1 -Rhi`; it does not silently change modes.

Read the result from:

1. `E:\GNight\_staging\roadmap\factory_rotator_probe.json` — verdict, asserts,
   full census, per-actor verdicts, residuals, errors/notes;
2. `E:\GNight\_staging\pyscript_factory_rotator_probe.log` — lines tagged
   `[FROTP]`, ending `FROTP DONE`.

---

## 7. What the run decides, and the possible outcomes

| Outcome | Meaning | Next lane |
|---|---|---|
| `VERDICT PASS`, `task_bad=0`, `task_missing=0` | The 2026-10-17 factory fix survived 5.9; all six task lights still carry `(0,-62,18)`; every `AAA_` mesh is yaw-only; rotation and bounds agree | Close the roadmap row with this receipt; no edit |
| `task_bad` with `FINGERPRINT=(-62,18,0)` | The live map regressed to the pre-w33 state (e.g. a re-run of the art pass against the old table, or a re-save from a stale package) | Re-apply the w33 write (`Rotator(roll=,pitch=,yaw=)` keywords), save, re-run this probe in a **fresh** process |
| `task_missing` | The measured six-label roster no longer describes the map (level rebuilt / relabelled) | Re-census the task lights and update `KNOWN_TASK_LABELS`; not itself a rotation defect |
| `sm_bad` | A script-owned `AAA_` prop carries roll/pitch, contradicting the factory table | Find the producer row first (the table is the authority); do not "correct" the actor blind |
| `bounds_bad` | The rotation read and the AABB read disagree for that actor | Treat the whole run's numbers as suspect until explained; check component `relative_rotation`/scale before editing anything |
| `errors > 0` | The census did not complete | Do not quote the run; fix the read and re-run |

---

## 8. Residuals and limitations (stated, not hidden)

1. **Not yet run in an editor.** Every map claim in this receipt is about
   files, not the live map. The probe exists to replace that gap.
2. **The six-label roster is a receipt, not a contract.** It comes from
   `w33_factory_spots.json` (2026-10-17). Extra `AAA_Task_*` lights are judged
   by the same target; absent ones are reported as `missing` and explained in
   §7. If the level was rebuilt, update the roster rather than reading
   `missing` as a rotator defect.
3. **Gate B uses the actor scale first, the component's relative scale as a
   second chance.** A component with a non-identity `relative_rotation` would
   still mismatch; the JSON records the residual so that case is visible
   rather than guessed.
4. **The probe cannot judge a non-script-owned actor's intent.** It prints
   fingerprints and stops there — the deliberate limit that keeps it from
   manufacturing work.
5. **`-ExecutePythonScript` forwards no argv**, so `--dry` is a local-only
   switch (documented at `_staging/run_pyscript.ps1:10-12`); in the editor the
   probe always runs live.
6. **The runner does not re-arm `PackageRestoreData.json`.** The launch is
   `-unattended`, which skips the restore path; if a future runner change
   reintroduces it, the map load could see a dirty startup world. The probe
   would report the failure (it never discards unsaved changes: the default
   `UnsavedChangesPolicy=Fail` is used).

---

## 9. Files

| Path | State |
|---|---|
| `E:\GNight\_staging\roadmap\editor\factory_rotator_probe.py` | new, 703 lines, syntax + dry + AST + fake-run validated |
| `E:\GNight\_staging\roadmap\factory_rotator_prep_receipt.md` | this receipt |
| `E:\GNight\_staging\roadmap\factory_rotator_probe.json` | **not present** — written only by the real editor run (a fake-run artifact was deleted) |
