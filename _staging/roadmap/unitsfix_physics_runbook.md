# Runbook — `rebuild_physics_v2.py` (PhysicsAsset rebuild for `GN_Grandpa_v43`)

> **Status:** authored 2026-12-07 by the design lane, **NOT RUN**. No editor was opened, no
> asset was touched, no suite was run. The first launch is the instrument test — the script is
> self-checking precisely because its engine-side calls (`create_physics_asset`,
> whole-`agg_geom` writes, `constraint_setup` reads) are proven individually in prior scripts
> but have never been combined on the 5.9 tree.
>
> **Design of record:** `E:\GNight\_staging\roadmap\design_physicsasset.md` (§2.2 table, §3
> procedure, §4 verification). This runbook is the operator's half of that document.
>
> **Files this lane owns (exactly two):**
> - `E:\GNight\_staging\build\rebuild_physics_v2.py` (the script)
> - `E:\GNight\_staging\roadmap\unitsfix_physics_runbook.md` (this file)
>
> Nothing in `Source/`, `Config/` or `Content/` was edited by this lane. The Config and C++
> follow-ups are listed under **LATER** and are not done here.

---

## 0. What a successful run produces

| run | log marker | meaning |
|---|---|---|
| 1 | `RESULT rc=0 WRITE-COMPLETE` | `GN_Grandpa_v43_PhysicsAsset` created, reshaped, verified in-process, saved; v43 mesh saved with the new asset linked |
| 2 | `RESULT rc=0 READBACK-PASS` | a **fresh process** re-read the saved asset from disk and matched it to the table |

Run 2 is the gate. Run 1's own return values are not evidence: the 2026-09-28 attempt wrote
every radius and read back 3.000 for all of them (`_staging/blender/out/physics_apply_report.json`,
verdict "NOT SAVING"). A write that survives the session but not the save is the exact failure
mode this runbook is shaped around.

---

## 1. Preconditions

1. **One editor lane.** No other agent in `Content/`, `Config/` or `Source/` while this runs.
   The Unreal editor is a single shared resource (AGENTS §2.1 rule 5).
2. **Editor closed before step 2.** The wrapper kills it; the manual `Get-Process` line is
   there so a live editor cannot be mistaken for the launch you are waiting on.
3. **Build not required.** This is a data-side operation through Python; it does not compile
   anything. If you have *also* changed C++ (the LATER items), kill → build → relaunch first
   (AGENTS §2.3).
4. **Backups in place.** The script refuses to write (`rc=2`) unless both files exist and are
   non-empty in the backup dir. That is deliberate: the mesh save is the one write this work
   can use to damage the E1 cloth repair.

---

## 2. Backup (mandatory, exact command)

```powershell
$bk = 'E:\GNight\_staging\roadmap\backup_physicsasset'
New-Item -ItemType Directory -Force -Path $bk | Out-Null
Copy-Item 'E:\GNight\Content\GN_Character\GN_Grandpa_v43.uasset'           "$bk\GN_Grandpa_v43.uasset"           -Force
Copy-Item 'E:\GNight\Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset'  "$bk\GN_Grandpa_PhysicsAsset.uasset"  -Force
Get-ChildItem $bk | Select-Object Name, Length, LastWriteTime
```

Both files must show `Length > 0`. Re-copy before **every** write run: the stable directory
name means the backup always matches the pre-run state, which is what a revert needs.

Restore (only if step 6 fails — the cloth gate):

```powershell
Copy-Item "$bk\GN_Grandpa_v43.uasset" 'E:\GNight\Content\GN_Character\GN_Grandpa_v43.uasset' -Force
```

---

## 3. The run wrapper (paste once per run)

The shape is the proven `_staging\w99_e1_clothfix_go.ps1`: kill → re-arm
`PackageRestoreData.json` → launch with `-unattended -nopause -NoLiveCoding -nullrhi` →
poll the log for the script's own `DONE` marker with a bounded deadline → kill → print the
receipt.

```powershell
$ErrorActionPreference = 'Continue'
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

# re-arm PackageRestoreData (load-bearing; w99_e1_clothfix_go.ps1:16-21)
$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\physicsasset_v2_run1.log'     # run 1; change to run2 for the gate
if (Test-Path $log) { Remove-Item $log -Force }

$exe = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { Write-Output "FATAL: no editor at $exe"; exit 2 }

Start-Process -FilePath $exe `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-unattended', '-nopause', '-NoLiveCoding', '-nullrhi', `
                  '-ExecCmds="py E:/GNight/_staging/build/rebuild_physics_v2.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$start = Get-Date
$deadline = $start.AddSeconds(600)
$done = $false
while ((Get-Date) -lt $deadline) {
    if (Test-Path $log) {
        $t = Get-Content $log -Raw -ErrorAction SilentlyContinue
        if ($t -and $t -match 'rebuild_physics_v2\] DONE') { $done = $true; break }
    }
    $up = [bool](Get-Process UnrealEditor -ErrorAction SilentlyContinue)
    "t=$([int]((Get-Date)-$start).TotalSeconds)s editor_up=$up"
    if (-not $up -and [int]((Get-Date)-$start).TotalSeconds -gt 30) {
        Write-Output 'editor exited before DONE'
        break
    }
    Start-Sleep -Seconds 5
}
Write-Output "=== done=$done ==="
Start-Sleep -Seconds 10
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output '=== receipt ==='
Select-String -Path $log -Pattern 'rebuild_physics_v2' | ForEach-Object { $_.Line }
```

Notes:

- **`-unattended` is load-bearing** — without it the editor can stop at a modal "Target
  Upgrade Required" dialog (the project's `GrandpaNightEditor.target` is V7/Shared while the
  5.9 engine wants V8) and `EngineExit()` runs before any ExecCmd.
- **`-nullrhi`** matches the data-side nature of the work and avoids the first-run shader
  compile that once ate a 600 s deadline in the E1 lane.
- **Do not add `-ExecutePythonScript=`** — the `py` ExecCmd is the proven path.
- The editor holds `-abslog` open until fully dead; the wrapper kills it before grepping, which
  is why the receipt block runs after the kill.

---

## 4. Run 1 — write (auto resolves to WRITE)

`mode` defaults to **auto**: the target asset is absent (or has ≤2 bodies), so the script
takes the write path. It prints its effective arguments and each one's source on line two —
if you passed `--mode=write` and `ARGS` says `mode='auto'(DEFAULT)`, the editor did not
forward argv; either ignore it (auto is correct here) or edit `DEFAULTS["mode"]` in the
script header. The script never silently honours a mode it did not receive.

### Expected markers, in order

```
[rebuild_physics_v2] BEGIN mode=auto ...
[rebuild_physics_v2] ARGS mode='auto'(DEFAULT) mesh='/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43'(DEFAULT) ...
[rebuild_physics_v2] MESH loaded=...GN_Grandpa_v43...
[rebuild_physics_v2] AUTO target asset absent: taking the WRITE path.
[rebuild_physics_v2] AUTO resolved mode=write
[rebuild_physics_v2] PHASE WRITE
[rebuild_physics_v2] MESH height=181.865... cm capsule=196.000 S=1.0777... table_S=1.077722 drift=0.0000... PASS
[rebuild_physics_v2] PRECHECK asset_exists=0
[rebuild_physics_v2] ENUMS CE_QAP=... CE_NC=... CTF=...
[rebuild_physics_v2] MESH before: physics_asset=... cloth=1
[rebuild_physics_v2] CREATE returned=/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset.GN_Grandpa_v43_PhysicsAsset
[rebuild_physics_v2] ROSTER bodies=19 constraints=18 qap=17 nc=2 neck=absent extra=none
[rebuild_physics_v2] WRITE bone=pelvis R=8.734 L=0.000 via=whole-struct
... 16 more WRITE lines (spine_01..03, head, clavicle/upperarm/forearm/hand/thigh/shin L+R) ...
[rebuild_physics_v2] EMPTY bone=foot_L shapes=0 collision=NoCollision ...
[rebuild_physics_v2] EMPTY bone=foot_R shapes=0 collision=NoCollision ...
[rebuild_physics_v2] VERIFY constraints=18 bodies=19 gate=18 PASS
[rebuild_physics_v2] VERIFY PASS bodies=19 constraints=18
[rebuild_physics_v2] SAVED asset=...GN_Grandpa_v43_PhysicsAsset... ok=True
[rebuild_physics_v2] MESH after: physics_asset=...GN_Grandpa_v43_PhysicsAsset... linked=True cloth=1
[rebuild_physics_v2] SAVED mesh=/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43 cloth=1
[rebuild_physics_v2] WRITE-COMPLETE bodies=19 constraints=18 qap=17 nc=2 neck=absent mesh_saved=1
[rebuild_physics_v2] NEXT: relaunch ... READBACK PASS ...
[rebuild_physics_v2] RESULT rc=0 WRITE-COMPLETE
[rebuild_physics_v2] DONE
```

### Acceptance values for run 1

- **`ROSTER bodies=19 constraints=18 qap=17 nc=2 neck=absent extra=none`** — 17 required QAP
  bodies + 2 generated feet (emptied), 18 joints from the generator's nearest-ancestor walk
  (one per non-root body). If the generator also produced `neck` on this mesh the line reads
  `bodies=20 constraints=19 qap=18 neck=present` — accepted, and the table reshapes it.
- Every `WRITE` line's `R`/`L` must equal the table exactly (in-process read is exact; the
  line prints four decimals).
- `VERIFY PASS`, `SAVED asset=... ok=True`, `SAVED mesh=...`, `RESULT rc=0`.

---

## 5. Run 2 — fresh-process read-back (auto resolves to READBACK)

Change the wrapper's `$log` to `physicsasset_v2_run2.log` and run the **same** command. The
asset now has 19 bodies, so auto refuses to generate and takes the read-back gate.

### Expected markers

```
[rebuild_physics_v2] BEGIN mode=auto ...
[rebuild_physics_v2] MESH loaded=...GN_Grandpa_v43...
[rebuild_physics_v2] AUTO target asset is populated (bodies=19>2): taking the READBACK gate, nothing will be written. ...
[rebuild_physics_v2] AUTO resolved mode=readback
[rebuild_physics_v2] PHASE READBACK (fresh process, no writes)
[rebuild_physics_v2] MESH height=181.865... capsule=196.000 S=1.0777... table_S=1.077722 drift=0.0000... PASS
[rebuild_physics_v2] READBACK bone=pelvis shapes=1 R=8.7340 L=0.0000 expR=8.7340 expL=0.0000 dR=0.0000 dL=0.0000 coll=...QUERY_AND_PHYSICS PASS
... 16 more READBACK PASS lines ...
[rebuild_physics_v2] READBACK bone=foot_L shapes=0 collision=...NO_COLLISION PASS
[rebuild_physics_v2] READBACK bone=foot_R shapes=0 collision=...NO_COLLISION PASS
[rebuild_physics_v2] READBACK constraints=18 bodies=19 gate=18 PASS
[rebuild_physics_v2] READBACK mesh_link=/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset.... PASS
[rebuild_physics_v2] READBACK mesh_clothing_assets=1
[rebuild_physics_v2] READBACK SUMMARY bodies=19 constraints=18 qap=17 nc=2 neck=absent fails=0
[rebuild_physics_v2] READBACK PASS bodies=19 constraints=18 qap=17 nc=2 neck=absent
[rebuild_physics_v2] RESULT rc=0 READBACK-PASS
[rebuild_physics_v2] DONE
```

### The grep that decides it

```powershell
Select-String -Path 'E:\GNight\_staging\physicsasset_v2_run2.log' `
  -Pattern 'READBACK PASS|READBACK FAIL|RESULT rc=|READBACK SUMMARY|mesh_link=|mesh_clothing_assets=' |
  ForEach-Object { $_.Line }
```

Run 2 is not green unless **all three** hold: `RESULT rc=0 READBACK-PASS`, a per-body `PASS`
on all 19 bodies, and `mesh_link ... PASS` + `mesh_clothing_assets=1`.

---

## 6. The table — exact values run 2 must confirm (design §2.2)

All values cm, asset space (S = 196 / 181.865133 = 1.077722, mesh height 181.865133 cm). The
tolerance is `--tol-cm` (default **0.10**), the same bound as design V1. `R_world196` is
`R177 × 196/177`, printed here only so a reader can re-derive; the script writes `R_asset`.

| bone | R177 | L177 | **R_asset** | **L_asset** | R_world196 | role |
|---|---|---|---|---|---|---|
| pelvis | 8.50 | 0.00 | **8.734** | **0.000** | 9.412 | QAP, root body |
| spine_01 | 7.00 | 5.12 | **7.192** | **5.261** | 7.751 | QAP |
| spine_02 | 7.00 | 5.12 | **7.192** | **5.261** | 7.751 | QAP |
| spine_03 | 7.00 | 3.04 | **7.192** | **3.124** | 7.751 | QAP |
| neck | 6.00 | 1.05 | **6.165** | **1.079** | 6.644 | QAP **optional** — welded by the generator if span < `MinBoneSize=20` |
| head | 8.00 | 9.09 | **8.220** | **9.340** | 8.859 | QAP |
| clavicle_L/R | 3.50 | 12.25 | **3.596** | **12.587** | 3.876 | QAP (cloth collar needs a shoulder) |
| upperarm_L/R | 3.20 | 26.68 | **3.288** | **27.413** | 3.544 | QAP |
| forearm_L/R | 2.80 | 25.51 | **2.877** | **26.211** | 3.101 | QAP |
| hand_L/R | 2.60 | 9.86 | **2.671** | **10.131** | 2.879 | QAP |
| thigh_L/R | 3.80 | 36.42 | **3.904** | **37.421** | 4.208 | QAP |
| shin_L/R | 3.20 | 38.61 | **3.288** | **39.671** | 3.544 | QAP |
| root, jaw, fingers_L/R | — | — | — | — | — | NC — never bodies (span < 20) |
| foot_L/R | — | — | — | — | — | NC — **generated, then emptied** (0 shapes, NoCollision) |

Why these bones are the design, in one line each (full reasoning in design §2.2):
`root` is a 95 cm scene offset; `jaw` is inside the head capsule and would fight the whisper
animation; `fingers` are 10 cm snag rods; `feet` sit where every floor seam lives and the R44
movement capsule already owns the floor.

**Space rule, and why the script gates it:** every `R_asset` is `R_world / S`, and `S` is
recomputed in-process as `capsule_height / (2 × GetBounds().BoxExtent.Z)`. A mesh reimport or
a capsule change moves `S` and silently rescales every body; the script aborts (`rc=4`) if the
measured `S` is more than 0.001 from `1.077722` rather than writing a stale table (design
risk 4).

---

## 7. Abort conditions and what each one means

The script always ends with `RESULT rc=<n> <STATUS>` + `DONE`, and raises `SystemExit(rc)`.
**The editor's own process exit code is not the gate — grep `RESULT rc=`.** A nonzero `rc` in
the write path means the script did not knowingly leave a wrong asset on disk; read the `SAVED`
line to know whether the PhysicsAsset itself was already written (order: PA save happens
before the mesh-link/cloth gate).

| rc | status text | cause | what to do |
|---|---|---|---|
| 1 | `USAGE-ERROR` | unknown `--mode` | use `auto|probe|write|readback` |
| 2 | `PRECONDITION-FAILED` | mesh asset missing; **backup missing/empty**; readback target absent | run §2; check the mesh path |
| 3 | `WRITE-FAILED` (with `REFUSE` line) | `--mode=write` and the target asset already has **>2 bodies** | nothing was written. Inspect with `--mode=readback`. Delete the asset only deliberately, outside the script; never regenerate over it |
| 4 | `WRITE-FAILED` / `READBACK-FAILED` / `PROBE-COMPLETE` | S drift; roster mismatch; **constraints ≠ bodies−1**; reshape failed; in-process verify failed; unreadable instrument; mesh not linked; cloth count changed | see the specific `ABORT`/`FAIL` line. **If the abort happened before `SAVED asset=`, nothing was saved — kill the editor without saving** (the mesh's in-memory pointer is the half-built asset, design risk 3) and re-run |
| 5 | `WRITE-FAILED` | `create_physics_asset` returned None/raised, or `save_loaded_asset` returned False | read the engine log immediately above; nothing or only the PA is on disk depending on where it stopped |
| 6 | `UNCAUGHT` | a Python exception not anticipated | the `TRACE` lines carry the stack; nothing is written unless `SAVED` appeared |

Special recovery: if the log contains `SAVED asset=...` but the run ended `rc=4` at the
mesh-link or cloth gate, the PhysicsAsset **is** on disk and the mesh is **not** linked. A
re-run of auto takes READBACK and fails `mesh_link ... FAIL`. Recovery is deliberate: either
(a) restore/keep the mesh and do the C++ runtime assignment (LATER item 3), or (b) delete
`GN_Grandpa_v43_PhysicsAsset` by hand and re-run the write path after understanding the gate
that fired. Do not re-run `create_physics_asset` over the populated asset — that is the
constraint-duplication path the `REFUSE` check exists for.

### Sabotage expectations (the checks that must fail, for the review lane)

| sabotage | expected failure |
|---|---|
| old mutate-in-place element write | `VERIFY`/`READBACK` radii ≈ 3.0 on all 17 QAP → 17 FAILs |
| author `R_world196` instead of `R_asset` | pelvis `dR≈0.678` > 0.10 → FAIL |
| drop one QAP body | `ROSTER`/`required body missing` abort |
| shape added to `foot_L` | `READBACK bone=foot_L shapes=1 ... FAIL` |
| delete the target asset's constraint array before save | `constraints=0, expected bodies-1` abort |
| change the capsule to 192 | `S ... differs ... STOP` abort (table stale) |

---

## 8. Mandatory post-write gates (V4 — the two things this asset can break)

### 8.1 Cloth binding (run before calling the write done)

Run 2 already prints `READBACK mesh_clothing_assets=1` — that is the first half. The second
half is the suite:

```powershell
E:\GNight\_staging\run_suite.ps1 -Tag physicsasset_v2_nullrhi
```

Green requires, from the run's own lines:

- `GrandpaNight.Cloth.SimConstraintsAreAuthored` **Success** with `untethered=0`, `bad_anchor=0`
  (the E1 state: `_staging/testrun_w99e1_nullrhi.log.copy:3864-3866`).
- The cloth span diagnostic stays inside the measured band **189.4–199.7 cm** with
  `pin seats ... mean_err=0.0cm` (`:3940-3946`).
- Suite arithmetic: the 2026-12-07 receipt is **287 found / 286 Success / 1 Fail** under
  `-nullrhi` (`_staging/testrun_w9_final2_nullrhi.log.copy`; the one red is the by-design
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`). This run
  should not move the count — it adds no tests. **Do not quote a count until the run prints
  it.**

**If any of these moves:** restore `GN_Grandpa_v43.uasset` from §2 immediately, keep the
PhysicsAsset, and use the C++ runtime assignment (LATER item 3). That fallback leaves the mesh
asset untouched by design (§3.5).

### 8.2 The night

One 360 s PIE night on `L_ParkNight` with the threat live. The threat's own read-back line
(`GNThreat.cpp:1353-1362`) must print the new body count (19, was 2 — the pre-change receipt is
`_staging/testrun_w99e1_nullrhi.log.copy:6067`/`:6069` `bodies=2`), and no new `LogPhysics`
warnings may appear from body creation. The profile line changes only when the LATER C++ item
lands — until then it still reads `profile=Custom` (`:4801`), which is correct for this stage.

---

## 9. LATER — deliberately not done by this lane

These are the design's §2.5/§4/§5 items that touch `Config/`, `Source/` and the suite. They are
listed so the next lane does not have to re-derive them.

1. **`Config/DefaultEngine.ini`** — append the profile block (the file has **no**
   `[/Script/Engine.CollisionProfile]` section today; re-verify with the design §1.5 `rg`
   immediately before editing). Exact block, design §2.5:
   ```ini
   [/Script/Engine.CollisionProfile]
   +Profiles=(Name="GN_Endoskeleton",CollisionEnabled=QueryAndPhysics,ObjectTypeName="PhysicsBody",CustomResponses=((Channel="Pawn",Response=ECR_Block),(Channel="WorldStatic",Response=ECR_Ignore),(Channel="WorldDynamic",Response=ECR_Ignore),(Channel="Visibility",Response=ECR_Ignore),(Channel="Camera",Response=ECR_Ignore),(Channel="PhysicsBody",Response=ECR_Ignore)),HelpMessage="Grandpa endoskeleton: limb bodies block the player Pawn only.")
   ```
   The six-channel table equals the code's current runtime narrowing (`GNThreat.cpp:1108-1113`);
   Vehicle/Destructible keep the default Block.
2. **`Source/GrandpaNight/GNThreat.cpp`** — replace `:1056` + `:1108-1113` in
   `ApplyEndoskeletonCollision` with the named-profile apply and a loud `GetProfileTemplate`
   fallback (design §2.5 snippet). This is what changes the log line from `profile=Custom` to
   `profile=GN_Endoskeleton`.
3. **Runtime-assignment fallback** (only if 8.1 fails): set the v43 mesh's `PhysicsAsset` in
   C++ the way the mesh swap already assigns the mesh (`GNThreat.cpp:1171-1200`), leaving
   `GN_Grandpa_v43.uasset` untouched.
4. **Tests** (`Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp`):
   - `ExpectNarrowedEndoskeletonTable` `:416-418`: name assertion `Custom` → `GN_Endoskeleton`;
     the channel-table assertions stay (resolved table must be identical).
   - `MeshBlocksPawnOnly` `:802-808`: replace the stale "11-body rebuild" guidance with this
     design, the 17-body Phase-1 acceptance and the receipt path.
   - New headless tests T1–T3 from design §5 (body set vs table; runtime `Scale3D`/placement;
     profile declared), and update T6/T7 (`:969`, `:1308`). Each needs its sabotage run.
5. **Build + suite** — kill → build → relaunch. The suite count moves by however many new tests
   land (design V5 wrote "+2" against the then-current 270 receipt, while design §5 lists three
   new headless tests T1–T3 — resolve that when the tests are actually written). **Do not quote
   a post-change count until the run prints it; the receipt of record has moved since V5 was
   written (now 287 / 286 / 1, `-nullrhi`).**
6. **PIE acceptance line** — `[GNLog] threat collision profile=GN_Endoskeleton enabled=3
   objectType=5 pawn=2 worldStatic=0 physicsBody=0`, with the existing chase outcomes unchanged.

---

## 10. Receipts to write after the two runs

1. `E:\GNight\_staging\roadmap\physicsasset_probe.json` — written by the script itself in every
   mode (mesh height, S, per-body read-back, table).
2. `E:\GNight\_staging\roadmap\impl_physicsasset_receipt.md` (design §8) — must contain the
   pre-flight probe, run 1's `ROSTER`/`VERIFY`/`SAVED` lines, run 2's `READBACK PASS` block
   verbatim, the cloth gate result, and the sabotage table with each failing run's line.
3. Suite log of the record run (do not hand-edit counts into prose; quote the `Test Completed`
   lines).

---

## 11. What is UNVERIFIED in this artifact

- **The script has never been executed.** `python -m py_compile` passes; its argument parser
  and its table-comparison logic were self-checked outside the editor against a synthetic
  19-body asset (perfect → 0 failures; radii 3.0 → exactly 17 failures). The engine-side calls
  are each proven in prior scripts but not in this combination.
- **Constraint reading** uses the attribute path (`pa.constraint_setup`) because
  `SkeletalBodySetups`/`ConstraintSetup` are both `UPROPERTY(instanced)` with no specifier
  (`PhysicsAsset.h:212-220`) and the design measured `get_editor_property` failing for the body
  array. If both channels fail on this build the script aborts (`rc=4`) rather than reporting a
  zero it cannot prove.
- **`set_editor_property("default_instance", <struct>)`** is used to guarantee the
  CollisionEnabled write persists (same struct-copy trap as `agg_geom`). If the engine refuses
  the whole-struct assignment the script falls back to the in-place write and the in-process
  `VERIFY` decides; a failure there aborts before any save.
- **argv forwarding into `py` ExecCmd** is not guaranteed on this engine. The script prints
  every effective value with its source in `ARGS`; defaults are safe (auto), and the mesh/asset
  parameters are therefore also overridable in the `DEFAULTS` block at the top of the script.
- **The `S = 1.077722` / mesh 181.865133 pair** comes from the E1 suite log and
  `_staging/roadmap/blender_grandpa_units.md:79`. The script re-measures it and aborts on drift;
  it does not inherit it on faith.
