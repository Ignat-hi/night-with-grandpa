# PhysicsAsset apply plan — 2026-09-28

**Owner:** physics-application lane. **Files I own:** `_staging\blender\*physics*.py`,
`_staging\blender\out\physics_*.json`, and this file.
**Not touched:** `GNThreat.*` or any production C++, any `.uasset`, any level,
`Config\`, `NightWithGrandpa.uproject`, `PhysicsAssetUtils.*`.
**Editor:** never driven. **UBT:** never run. **No `.uasset` created or modified.**
**Build-green precondition:** none of this needs a build.

> The prior lane (`Research\cloth_physics_plan_2026-09-28.md`) authored the
> 24-row table and a generated applier. Both are sound in outline. This pass
> turns the table into something that can actually be applied, and in doing so
> found **two defects in the inherited work** and **one dead flag in the engine's
> own generator settings**. All three are evidenced below with file:line.

---

## 0. TL;DR

1. **The "5 skipped bones == 5 NoCollision bones" claim is REFUTED as derived.**
   The conclusion may still hold on the real mesh; the derivation cannot, and it
   is the kind of derivation that hides a wrong answer behind a right one.
   UE tests a **per-bone mesh AABB diagonal**, not a bone length, and it
   **welds** small bones into the parent rather than skipping them.
   `physics_apply_ue_v2.py` settles it in one editor run, from the body list UE
   actually produced. §2.
2. **The authored "41.998 kg" is 8.6 % wrong.** The mass column is normalised
   over all 24 rows, but 6 of them are `NoCollision` and get their geometry
   emptied, so they can never carry mass. The 18 `QueryAndPhysics` rows carry
   **38.385 kg**. Worse, the column is *documentation only* — nothing writes it
   into the asset, and Chaos derives mass from shape volume × density
   independently. §3.
3. **No single bone dominates, nothing tips, nothing floats.** Heaviest is
   `head` at 15.43 %; COM at **0.621 H = 110.0 cm**, fully enclosed by the
   R44/**H96** movement capsule. §3.
4. **The final asset must carry no channel table of its own.** `GNThreat.cpp:110-167`
   owns channels on the component; the asset owns only *which bodies and shapes
   exist*. The two agree because they are different layers. §5.
5. **A C++ commandlet is not the right tool and is not needed.** It is also not
   *possible* this wave (no C++, no UBT). The right tool is one Python script in
   the editor; the exact `UnrealEditor-Cmd.exe` line is in §4.4, **not run**.
6. **A re-run over an existing asset silently wipes self-collision suppression.**
   `CreateFromSkeletalMeshInternal` empties `CollisionDisableTable` on entry and
   refills it only for newly created bodies. The applier defaults to
   delete-then-create for this reason. §4.2, defect D3.

**Evidence for every claim in this file:**

```
python _staging\blender\physics_table_verify.py          # 10 checks, 8 PASS, 2 FAIL
python _staging\blender\physics_apply_ue_v2_control.py  # 10 checks, 10 PASS, 0 FAIL
```

Both were run. Neither touches the project.

---

## 1. What I produced

| file | role | run? |
|---|---|---|
| `physics_table_verify.py` | independent audit of the inherited table; re-derives every number from first principles; emits the application table | **run**, 10 checks |
| `out\physics_apply_params.json` | **the machine-readable parameter table the applier consumes** | generated |
| `out\physics_audit.json` | every check with its numbers, pass/fail | generated |
| `physics_apply_ue_v2.py` | the applier. idempotent, self-verifying, editor-only | **logic-verified offline**, 10/10 |
| `physics_apply_ue_v2_control.py` | the control: a fake `unreal` module that drives the applier end to end | **run**, 10/10 |

`physics_apply_ue_v2.py` is deliberately **not** named `apply_physics_table_ue.py`:
that path is regenerated and overwritten by `physics_table_gen.py:33`, and
re-running the old generator would silently clobber the new applier. The old file
is left in place, untouched, for the record.

### The control, and why it exists

`physics_apply_ue_v2.py` can only run inside the editor, and this wave does not
own the editor — so without a control it would ship as untested code, which is
precisely how `Research\cloth_physics_plan_2026-09-28.md` §1.4 records a broken
measurement passing as a strong one. `physics_apply_ue_v2_control.py` installs a
fake `unreal` module and transcribes the two engine behaviours the applier's
correctness depends on, then runs the applier for real against it.

**It caught three bugs in my own code**, all of which are now fixed:

* the fake pre-seeded `MergedSizes` with each bone's own box *and* added it again
  in the loop, double-counting every borderline bone;
* the fake allocated a new asset in `create_physics_asset`, so it could not model
  the reuse path — the exact path defect D3 lives on;
* a chained-comparison bug (`a == b == c`) that silently compared a bool to a dict.

The control's negative case (H4) breaks a property write and asserts the applier
**refuses to save**. That is the property the inherited applier lacked entirely.

---

## 2. The generator-skip claim — REFUTED as derived

**The claim** (`cloth_physics_plan_2026-09-28.md:50-52`, `:435-437`):
> "the bones UE's generator skips (`jaw`, `fingers_L/R`, `foot_L/R`) are *exactly*
> the five this table marks `NoCollision`, so there is nothing to add"

**The derivation behind it** (`physics_table_gen.py:223-242`) sums *rest bone
lengths* down each subtree and calls a bone "skipped" when that sum is under
`MinBoneSize`.

**What the engine actually does**, verified in `C:\Users\Ignat\UE5.8\UE_5.8`:

| # | fact | citation |
|---|---|---|
| 1 | `MinBoneSize = 20.0f` — this half of the claim is right | `PhysicsAssetUtils.h:46` |
| 2 | The tested quantity is `CalcBoneInfoLength(Infos[i])` | `PhysicsAssetUtils.cpp:160-177` |
| 3 | …which is **the AABB diagonal of the mesh vertices dominant-weighted to that bone** — `FBox` over `Info.Positions`, returning `BoxExtent.Size()`. Mesh extent, in cm, not bone length. | `PhysicsAssetUtils.cpp:160-177` |
| 4 | Those vertex sets come from `CalcBoneVertInfos(SkelMesh, Infos, EVW_DominantWeight, LodIndex)` | `PhysicsAssetUtils.cpp:307` |
| 5 | Small bones are **welded into the parent**, not skipped: leaves-up loop, and on a sub-`MinBoneSize` bone it does `MergedSizes[ParentIndex] += MyMergedSize` and merges the child's vertices into the parent's `FBoneVertInfo` | `PhysicsAssetUtils.cpp:325-353` |
| 6 | A body is made only when `MergedSizes[i] > MinBoneSize` (strictly) | `PhysicsAssetUtils.cpp:379-398` |
| 7 | `MinWeldSize = KINDA_SMALL_NUMBER`, so in practice: weld everything small | `PhysicsAssetUtils.h:47` |
| 8 | **`bWalkPastSmall` is dead.** Declared at `PhysicsAssetUtils.h:54` and `:105`, documented at `:103-104` as *"Whether to skip small bones entirely (rather than merge them with adjacent bones)"* — and read **nowhere**. All 41,752 `.cpp`/`.h` under `Engine\Source` scanned: 2 hits, both in that one header. | verified by exhaustive grep |

`physics_table_gen.py:317-320` lists `bWalkPastSmall true` among "the effective,
unchangeable settings". It has no effect.

**Why the two quantities are not interchangeable.** On a thin frame they diverge
sharply. `fingers_L` is a 10.07 cm bone about 4 cm wide → diagonal ≈ 11.5 cm.
`head` is a 22.09 cm bone 16 cm wide → diagonal ≈ 31.7 cm. Summing bone lengths
down a subtree predicts ordering that the mesh can invert, and the control
demonstrates it: with a plausible synthetic vertex-extent set, the real rule
absent `{fingers_L, fingers_R, jaw, neck, root}` while the table predicted
`{fingers_L, fingers_R, foot_L, foot_R, jaw}` — **wrong about 4 of 5 bones.**

**Consequence for the table.** `jaw`, `fingers_L/R`, `foot_L/R` are, by the
welding rule, exactly the bones *most* likely to be absorbed — so the intended
outcome probably does occur, for a reason the prior derivation never
established. But two bones the table **wants** as real bodies are in the same
danger band:

| bone | table R | span | est. AABB diagonal | risk |
|---|---|---|---|---|
| `hand_L/R` | 2.6 | 12.06 | ≈ 14 cm | **below 20** — welds into `forearm` |
| `neck` | 6.0 | 10.05 | ≈ 19.7 cm | **borderline** |
| `foot_L/R` | 3.0 | 18.38 | ≈ 20.2 cm | borderline (and `NC` anyway) |

A missing `hand` is invisible as a defect — the `forearm` capsule already blocks
the player. A missing `neck` is not: the column between `spine_03` and `head`
thins out, and `spine_03`'s capsule stops at 17.04 cm total.

**Verdict: REFUTED as stated. Settle it at runtime, not offline.**
`physics_apply_ue_v2.py --mode probe` prints the verdict from the real asset
without writing anything. Control check H3 exercises the failure branch and
confirms it names the missing bone and prints the fallback.

---

## 3. Mass distribution — numbers

Source: `out\physics_audit.json`, checks C3–C7. 10 checks total, 8 PASS, 2 FAIL
(C4 and C10 are the two real defects).

### 3.1 Volumes and the two mass numbers

| | volume | mass as authored |
|---|---|---|
| all 24 rows | 28 171.8 cm³ | 41.998 kg |
| **18 QueryAndPhysics rows** | **25 746.9 cm³ (91.4 %)** | **38.385 kg** |
| 6 NoCollision rows | 2 424.9 cm³ (8.6 %) | 3.616 kg — *unreachable* |

The 3.616 kg is `jaw` 1.176 + `foot_L` 0.944 + `foot_R` 0.944 +
`fingers_L` 0.276 + `fingers_R` 0.276, and `root` 0.000. All six are
`NoCollision`, and `apply_physics_table_ue.py:73-78` calls `empty_elements()` on
them, so they hold no geometry and no mass. **Defect C4: the advertised total is
8.6 % high.** `physics_apply_params.json` renormalises over the 18 QAP rows.

### 3.2 The number that actually matters, and it is not 42 kg

`grep -rn 'PhysicsAsset|SimulatePhysics' Source/GrandpaNight/` → **zero hits.**
Nothing in this project ever simulates the asset. `GNThreat.cpp:121-126` says so
in as many words ("they are kinematic shapes whose transforms the animation
rewrites every frame"), and `PhysicsAssetUtils.cpp:115` sets
`PhysicsType = PhysType_Default`, documented at `BodySetupCore.h:30-31` as
"default will inherit from OwnerComponent's behavior".

So:

* the mass column has **no runtime effect today** — it is a record;
* if simulation is ever enabled, Chaos computes mass from **shape volume ×
  density**, and UE's default density is 1.0 g/cm³. The 18 QAP shapes then weigh
  **25.75 kg**, not 42;
* reaching 42.0 kg would need density **1.631 g/cm³ (1 631 kg/m³)**, or fatter
  capsules. Neither is set anywhere.

**42 kg for a 177 cm endoskeleton is plausible as a design target** — a thin
steel frame plus a hood plus a heavy wool cloak lands there easily. It is
recorded as a target, not a measurement, and the asset does not currently
realise it. Stated plainly so the number is not cited later as verified.

### 3.3 Distribution — nothing dominates

Applied mass over the 18 QAP rows, renormalised to 42.000 kg:

| body | kg | % | cum | | body | kg | % | cum |
|---|---|---|---|---|---|---|---|---|
| `head` | 6.480 | 15.43 | 15.43 | | `neck` | 1.670 | 3.98 | 79.42 |
| `pelvis` | 4.196 | 9.99 | 25.42 | | `upperarm_L` | 1.624 | 3.87 | 83.28 |
| `spine_01` | 3.631 | 8.64 | 34.06 | | `upperarm_R` | 1.624 | 3.87 | 87.15 |
| `spine_02` | 3.631 | 8.64 | 42.71 | | `forearm_L` | 1.175 | 2.80 | 89.95 |
| `spine_03` | 3.106 | 7.40 | 50.10 | | `forearm_R` | 1.175 | 2.80 | 92.74 |
| `thigh_L` | 3.070 | 7.31 | 57.41 | | `clavicle_L` | 1.062 | 2.53 | 95.27 |
| `thigh_R` | 3.070 | 7.31 | 64.72 | | `clavicle_R` | 1.062 | 2.53 | 97.80 |
| `shin_L` | 2.250 | 5.36 | 70.08 | | `hand_L` | 0.462 | 1.10 | 98.90 |
| `shin_R` | 2.250 | 5.36 | 75.44 | | `hand_R` | 0.462 | 1.10 | 100.00 |

* Heaviest single body `head` at **15.43 %**, under the 20 % limit. A human head
  is ~8 %; a cast-iron skull with a stretched face mask is allowed to be heavier.
  It is the one number most worth a second opinion, and it is the Stitchwraith
  read by design. **Flagged, not blocked.**
* Top 10 of 18 carry 79 %. Trunk-and-legs dominance is correct for a biped.
* `head` + `pelvis` = 25.4 %: the top-heavy read is deliberate, not accidental.

### 3.4 Centre of mass — no tip, no float

Capsule centres at `bone_head + (Length/2)·(head→tail)`, the table's own rule.

* **COM = (0.00, −2.48, 109.99) cm** → **0.621 H** for H = 177 cm.
  Anthropometric biped COM is 0.53–0.55 H. A metal frame with a large skull runs
  high; 0.62 H is defensible, not marginal.
* Lateral offset **0.00 cm** — the rig is symmetric, as it must be.
* `GNThreat.cpp:44` `InitCapsuleSize(44, 96)`: the second argument is a
  **half-height**, so the capsule is 192 cm tall, taller than the 177 cm skeleton,
  spanning z 0–192 sole-referenced. The COM sits 110 cm above the sole and 82 cm
  below the top. **Fully enclosed.** (An earlier reading of this in my own draft
  treated 96 as the total height and produced a false alarm; corrected, and the
  corrected figure is what is in the audit.)
* Nothing here can tip or float, and nothing could even in principle, because no
  simulation path exists. If one is ever enabled, re-check the blend-back.

### 3.5 Radii against the 177 cm skeleton

* upper arm: table ⌀ 6.40 cm = **1.02×** anthropometric (0.111 H girth → ⌀ 6.25)
* chest: table ⌀ 14.00 cm = **1.01×** anthropometric (0.245 H girth → ⌀ 13.80)
* head/chest diameter ratio **1.14×** — the deliberate "wider than its own
  ribcage" read.

Note these are checked against **177 cm, not 189 cm**, per §2.5 of the prior
plan. Anything derived from 189 is ~6 % off.

### 3.6 Two smaller corrections to the inherited table

* **True joint overlap is 3.00 cm, not 6.00 cm.** `physics_table_gen.py:276`
  reports `max(0, total − span) + 2·OVERLAP`, which double-counts: `Length`
  already contains `+2·OVERLAP`, so `total − span` *is* the overlap. Geometric
  overlap is **+3.00 cm at all 12 chain joints and +10.00 cm at the pelvis ball**
  (the pelvis is the one clamped row, `L = 0`). **Zero gaps** — the coverage
  argument holds, it is just a smaller number than quoted. This matters because
  `GNThreat.cpp:141-143` cites these figures in a comment, and
  `cloth_physics_plan_2026-09-28.md` §5.2 proposes fixing that comment to say
  "+6.0 cm" — which would be wrong. The correct figure is +3.0 / +10.0.
* **`pelvis` centre is on the bone origin, not its midpoint.** With
  `L = max(0, span − 2R + 2·ov)`, any clamped row gets `Center = (0,0,0)`, i.e.
  the bone *head* at z 0.95 rather than the midpoint at z 0.985 — a 3.5 cm
  offset on a 17 cm ball. It is a formula artefact, not a design decision. The
  applier honours the table as written; `length_zero_rows` in
  `physics_apply_params.json` records it for the owner to accept or override.

---

## 4. The application procedure

### 4.1 What can run now — no editor, no build, no `.uasset`

Nothing else is needed before an editor window opens:

1. `python _staging\blender\physics_table_verify.py` — re-derives and re-audits.
   Already run. Re-run after any table edit.
2. `python _staging\blender\physics_apply_ue_v2_control.py` — the control.
   Already run, 10/10.
3. Read `_staging\blender\out\physics_apply_params.json`. This is the parameter
   table the applier consumes: 24 rows, `write_shape` true on 18, per-body
   `radius_cm` / `length_cm` / `center` / `contribute_to_mass` /
   `collision_enabled`, plus the corrected `mass_kg_applied`.

**No build is required for any of this.** Nothing in this lane touches C++.

### 4.2 What needs the editor — one pass, in order

> Build-green is not a gate for this work: it needs no UBT run, so it does not
> collide with the editor lane. But it does need the editor **not** to be
> mid-save, and it needs `PythonScriptPlugin` mounted (it is — read off the boot
> log, `cloth_physics_plan_2026-09-28.md` §3.1).

**Choosing a mode.** `DEFAULT_MODE` at the top of the script is the fallback.
Three channels, in precedence order: the `GN_PHYSICS_MODE` environment variable,
then `-- --mode <name>` after a literal `--` in argv, then `DEFAULT_MODE`. The
`--` separator matters: in a commandlet `sys.argv` holds UE's whole command line,
so an unseparated token could be misread. In the GUI, editing `DEFAULT_MODE` is
the most predictable option.

**Step 0 — probe first, write nothing. Do this even if you skip nothing else.**

```
Tools > Execute Python Script...  >  _staging\blender\physics_apply_ue_v2.py
                                   --  --mode probe
```

Prints the body list UE actually generated, then the §2 verdict: which of the 18
`QueryAndPhysics` bones have no body, and which of the 6 `NoCollision` bones
were generated anyway. Writes **no** `.uasset` and deletes nothing. Report lands
in `out\physics_apply_report.json`.

**Step 1 — if the probe reports missing `QueryAndPhysics` bones, use the manual
fallback before applying.** The applier cannot add a body for a welded bone
(§4.3), and the Python path cannot lower `MinBoneSize` (§4.3). Only the editor's
own Physics Asset window can:

1. **Edit ▸ Project Settings ▸ Physics Asset Generation**
2. **Minimum Bone Size: `20` → `5`**
3. Close the settings. Select `GN_Grandpa_PhysicsAsset`, open the Physics Asset
   window, **Generate / Refresh Bodies**.
4. Read the new body list.
5. Re-run the probe (Step 0) and confirm the missing bones are now present.
6. **Put Minimum Bone Size back to `20`.** It is
   `UCLASS(config=EditorPerProjectUserSettings)` (`PhysicsAssetGenerationSettings.h:9`),
   so it is **per-user and does not travel with the repo** — and a 5 cm minimum
   leaves unstyled extra bodies defaulting to `QueryAndPhysics`.

**Step 2 — apply, in `fresh` mode (the default).**

```
Tools > Execute Python Script...  >  _staging\blender\physics_apply_ue_v2.py
                                   --  --mode fresh
```

`fresh` deletes `GN_Grandpa_PhysicsAsset` and regenerates it, which is what keeps
`CollisionDisableTable` intact — see §4.2 defect D3 below. `create_physics_asset`
is called with `bSetToMesh=True`, so the mesh is re-linked automatically.

**Step 3 — read the result, do not assume it.**

`STEP 4` of the applier re-reads every body it wrote and compares against the
table. Any mismatch is a `[FAIL]` and **the script refuses to save**. A clean run
logs `verified N of N bodies against the table`. Full transcript in
`out\physics_apply_report.json`.

**Step 4 — restart the editor before judging anything.**

The asset serialises `CollisionDisableTable` keyed by **body index**
(`PhysicsAsset.cpp:147`), and `UPhysicsAsset::PostLoad` only calls
`UpdateBodySetupIndexMap` when that map is empty. A restart makes the on-disk
asset authoritative.

**Step 5 — then, and only then, PIE.** Grep the log for the line
`GNThreat.cpp:224-226` designates as the proof the C++ channel table landed:

```
[GNLog] threat collision profile=<name> enabled=3 objectType=5 pawn=2 worldStatic=0 physicsBody=0
```

**Read the five numbers, not the name.** `GNThreat.cpp:224-226` predicts
`profile=PhysicsActor`, but the only PIE session on disk reports
`profile=Custom` — see §6 D9. The **numbers** are the evidence: `enabled=3`
(QueryAndPhysics), `objectType=5` (PhysicsBody), `pawn=2` (Block — the one that
matters), `worldStatic=0`, `physicsBody=0`. If those five match, the table landed
regardless of what the profile is called. Treat a mismatch in *any* of the five
as a real failure and a mismatch in the *name* as a question to ask, not a
failure.

**This project has run PIE**, contrary to what `AGENTS.md` §4 currently claims.
See §6 D9 and §7. Nothing in this file is PIE-verified, but PIE is available and
a physics-asset change can be judged in it.

**Idempotency.** `--mode fresh` is safe to re-run any number of times. The
control proves it: three consecutive fresh runs produce byte-identical state,
body count does not accumulate, all exit 0 (H2a/b/c). Re-running after a failure
is the *correct* response, not a risk.

### 4.3 The engine boundary — what Python cannot do, verified

| want | possible? | evidence |
|---|---|---|
| create / regenerate the asset | **yes** | `SkeletalMeshEditorSubsystem.h`, `CreatePhysicsAsset` is `BlueprintCallable` and non-modal |
| set `FKSphylElem` Radius / Length / Center / Rotation / Name | **yes** | `SphylElem.h:27-40`, all `UPROPERTY(EditAnywhere)` |
| set per-shape `bContributeToMass` | **yes** | `ShapeElem.h` — `UPROPERTY(Category=Shape, EditAnywhere)` |
| set per-shape `CollisionEnabled` | **yes** | `ShapeElem.h` — `UPROPERTY(Category=Shape, EditAnywhere)` |
| set body `CollisionEnabled` | **yes** | `BodyInstance.h` — `UPROPERTY(EditAnywhere)` |
| set `CollisionTraceFlag` | **yes** | `BodySetupCore.h:36-37` — `UPROPERTY(EditAnywhere)`. (It is on `FBodySetupCore`, not `UBodySetup`; the inherited applier's call site is correct.) |
| empty an `AggGeom` | **yes** | `AggregateGeom.h` — `EmptyElements()` |
| **set `BoneName`** | **NO** | `BodySetupCore.h:26-27` — `UPROPERTY(VisibleAnywhere)` → `CPF_EditConst`, refused by `PropertyAccessUtil` on both write paths |
| **add a body for a welded bone** | **NO** | needs `BoneName`; no Python route, and no C++ route without a commandlet |
| **change `MinBoneSize`** | **NO** | `SkeletalMeshEditorSubsystem.cpp:1124` builds a **default-constructed** `FPhysAssetCreateParams`; `UPhysicsAssetGenerationSettings` is *not* consulted. Only the editor UI reads it (`PhysicsAssetEditor.cpp:2416,2717,3742,4216`; `PhysicsAssetFactory.cpp:132`) |
| **read or write `CollisionDisableTable`** | **NO** | not a `UPROPERTY`; custom `Serialize` at `PhysicsAsset.cpp:147` |

So the honest answer to the brief's question: **a `PhysicsAsset` generation
commandlet is not the right tool here**, and would not help even if it were
allowed — it would have to be a *custom* commandlet (`UGNPhysicsFixCommandlet`,
proposed in `PHYSICS_REBUILD.md:232-236`) to gain `MinBoneSize` control, which
means a C++ change and a UBT build, both of which are out of scope this wave and
contradict `AGENTS.md` §2.3 while the editor is open. The editor-UI fallback in
§4.2 step 1 achieves the same thing with no code.

### 4.4 The exact command line — **NOT RUN**

For a headless pass, `UPythonScriptCommandlet` exists and is the right vehicle:

```
"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" ^
  "E:\GNight\NightWithGrandpa.uproject" ^
  -run=pythonscript ^
  -Script="E:\GNight\_staging\blender\physics_apply_ue_v2.py" ^
  -unattended -nopause -nosplash -stdout -FullStdOutLogOutput
```

* `-Script=` is the **only** argument the commandlet parses, by hand, with quote
  support (`PythonScriptCommandlet.cpp:20-39`). Returns `0` on success, `-1` on
  error.
* It forces Python on at runtime (`PythonScriptCommandlet.cpp:43`) and sets
  `EPythonCommandFlags::Unattended` (`:63`).
* **It cannot pass `--mode`.** The applier's `parse_args` will not see it, so the
  mode falls back to the default — which is `fresh`, the mode you want. To get
  `probe` output, use the GUI route in §4.2 step 0.
* **Do not run this while the editor is open.** Two editor processes on one
  project will fight over `Saved\`, `Intermediate\` and the asset locks, and this
  wave's editor lane owns the running instance regardless.

**This line was not executed.** It is transcribed from
`PythonScriptCommandlet.cpp:15-73` and the presence of
`Engine\Binaries\Win64\UnrealEditor-Cmd.exe` (512 952 B). Whether it completes
cleanly on this machine is **UNVERIFIED** — in particular whether
`PythonScriptPlugin` is compiled into this editor build
(`PythonScriptCommandlet.cpp:74-77` returns `-1` under `!WITH_PYTHON`).

---

## 5. Collision-profile interaction — which profile, and why they agree

**The final `GN_Grandpa_PhysicsAsset` must carry no channel table of its own,
and must not set `DefaultInstance.CollisionProfileName`.**

The three layers, which do not overlap:

| layer | owner | decides |
|---|---|---|
| component | `GNThreat.cpp:110-167` | **which channels** the shapes answer to |
| body | this applier | `CollisionEnabled` QueryAndPhysics / NoCollision |
| shape | this applier | `bContributeToMass`, per-shape `CollisionEnabled` |

`GNThreat.cpp:110` sets `PhysicsActor` (`QueryAndPhysics`,
`ObjectTypeName = "PhysicsBody"`, blocks everything, `BaseEngine.ini:3113`),
`:162` adds `Pawn = ECR_Block` — the entire point, since it is what makes a limb
rod stop the player's capsule during a Charge — and `:163-167` sets
`WorldStatic` / `WorldDynamic` / `Visibility` / `Camera` / `PhysicsBody` to
`Ignore`. `:206` re-applies the whole table in `BeginPlay` because the
constructor write is clobbered by `ApplyDeferredCollisionProfileName`
(`GNThreat.cpp:170-206`).

**Why the table and the profile agree:** they answer different questions. The
asset decides *which bodies and shapes exist*; the profile decides *which
channels those shapes answer to*. Setting per-body `CollisionEnabled` is a lower
layer that `GNThreat.cpp` does not touch, so writing it conflicts with nothing.

**The one thing that would break it:** a per-body `CollisionProfileName`. A body
with its own profile name resolves against *that* profile and silently pre-empts
the component's table. The applier never writes it. This is also why
`PHYSICS_REBUILD.md` §6.3's proposed `GN_Endoskeleton` config profile is
**unnecessary** — confirmed independently: `GNThreat.cpp:110` already overrides
the profile to `PhysicsActor` and `:162` blocks Pawn, re-applied at `:206`. The
comment at `GNThreat.cpp:93-97` ("This project has NO
`[/Script/Engine.CollisionProfile]` section at all") also holds — verified
against the `.uproject` and the C++ source. `Config\DefaultEngine.ini` is not
touched by this lane and does not need to be.

**Interaction with self-collision:** the table's capsules overlap by design
(+3.00 cm at 12 joints, +10.00 cm at the pelvis, §3.6). That is safe because
`GNThreat.cpp:167` sets `PhysicsBody = ECR_Ignore`, so the animated skeleton
never collides with itself. The generator additionally fills
`CollisionDisableTable` for adjacent pairs (§4.2 D3). Two independent guards.

---

## 6. Defects found in the inherited work

| id | where | defect | status |
|---|---|---|---|
| **D1** | `physics_table_gen.py:208-212` | mass normalised over all 24 rows, so the 6 `NoCollision` rows contribute 3.616 kg of mass they can never carry. Advertised total 8.6 % high. | **corrected** in `physics_apply_params.json`; the generator itself untouched (it will re-introduce the bug if re-run) |
| **D2** | `physics_table_gen.py:223-242`, consumed at `apply_physics_table_ue.py:420-421` | `generator_makes_body` computed from rest bone lengths; the engine tests a mesh AABB diagonal and welds rather than skips. The applier *trusts* the wrong column. | **superseded** — `physics_apply_ue_v2.py` reads the real list and reports the gap |
| **D3** | regeneration over an existing asset | `CollisionDisableTable` emptied on entry (`PhysicsAssetUtils.cpp:310`), refilled only for newly created bodies (`:124-130`), and serialised (`PhysicsAsset.cpp:147`). A second `reuse` run **silently wipes** adjacent-body self-collision suppression. Nothing in `PostLoad` restores it. | **handled** — `fresh` is the default; control check M2 proves the asymmetry (0 pairs vs 171) |
| **D4** | `apply_physics_table_ue.py` header | says the C++ profile makes the player collide but never says which profile the asset must carry or why the two agree | **addressed** — §5 and the applier header |
| **D5** | `apply_physics_table_ue.py` | no post-condition check; logs intent and saves | **addressed** — STEP 4 read-back; control H4 proves a silent write failure blocks the save |
| **D6** | `cloth_physics_plan_2026-09-28.md` §5.2 | proposes correcting `GNThreat.cpp:141-143` to cite "+6.0 cm" | **would be wrong** — the true figure is +3.0 cm / +10.0 cm (§3.6). Not corrected; the C++ is not mine |
| **D7** | `physics_table_gen.py:317-320` | lists `bWalkPastSmall true` among the effective settings | **dead flag**, §2 fact 8. Not corrected in that file; noted here |
| **D8** | `bone_rest_measurements.json:5-6` | `stature_m 1.7`, and `physics_table_gen.py:170,346` patch it with a hardcoded `+ 7.0` to print 177 | The patch works by coincidence, not derivation: the measure script uses `foot.head_local.z` (0.10) while the 177 cm figure uses `foot.tail` (0.03). A magic number in a file whose stated rule is "no coordinate in this document is a magic number". Left as-is — the correct 177 cm is the one used throughout this pass |
| **D9** | `AGENTS.md` §4, and `cloth_physics_plan_2026-09-28.md` §6 item 5 | Both assert PIE has never run — "0 PIE markers across all 12 logs". **False.** `Saved\Logs\NightWithGrandpa.log` contains a real 5-minute PIE session on **2026-09-28, 07:29–07:34**, in `L_ParkNight` | Report only, those files are not mine. But it changes this plan: PIE *is* available, so §4.2 step 5 is a real gate, not a theoretical one |
| **D10** | `GNThreat.cpp:224-226` | Predicts the PIE line reads `profile=PhysicsActor`. The only PIE evidence on disk reads **`profile=Custom`**. The five numbers all match exactly (`enabled=3 objectType=5 pawn=2 worldStatic=0 physicsBody=0`), so the channel table *did* land — but under a different profile name than the current source sets | `git status` clean and `git show HEAD:…GNThreat.cpp` identical to the working tree, both using `UCollisionProfile::PhysicsActor_ProfileName` at `:110`. `UnrealEditor-GrandpaNight.dll` mtime is **28.09 12:05**, *after* the 07:29 session, so that session ran a build predating the current source. **The current `GNThreat.cpp` therefore has no PIE evidence at all**, and `PhysicsActor_ProfileName` resolving to `Custom` is unexplained by anything on disk. `BaseEngine.ini:3113` does define `PhysicsActor` (and `:3112` `CharacterMesh`, matching the two citations in `GNThreat.cpp:93-109`), and `Config\DefaultEngine.ini` has **zero** `[/Script/Engine.CollisionProfile]` sections — so the project is not overriding it. Report only; `GNThreat.*` is not mine |
| **D11** | my own first draft of this file | Claimed the R44/**H96** movement capsule spans z 0–96 and that the COM at 110 cm was *outside* it — a false alarm from reading 96 as a total height rather than a half-height. Corrected to z 0–192, fully enclosing | Fixed before publication. Recorded because a wrong "the character will float" claim is exactly the kind that gets quoted later |

---

## 7. What I could NOT verify

Stated plainly, because none of it may be cited as done.

| # | item | why | how to settle it |
|---|---|---|---|
| 1 | **Whether the conclusion of the 5-bones claim holds on the real mesh.** The *derivation* is refuted; the *outcome* is a prediction. | needs `CalcBoneVertInfos` over the real 271 k-vertex mesh | `--mode probe`, one run, §4.2 step 0 |
| 2 | **Which bones the generator actually produces.** | same | same |
| 3 | **Every UE Python API spelling** — `KSphylElem`, `sphyl_elems`, `set_editor_property` on a struct, `agg_geom.empty_elements()`, `EditorAssetLibrary.delete_asset`. No `unreal.py` stub exists in this install, so none are verified from disk. The control uses a fake `unreal` and **cannot** prove Epic's spelling. | needs the editor | the applier resolves the two *enums* at runtime and stops loudly on a miss; the rest will raise a normal `AttributeError` on the first run |
| 4 | **Whether `--mode fresh` works while the asset is open in a Physics Asset window.** `delete_asset` returns `False` if the package is loaded. | needs the editor | the applier reports it as a failure; close the window and re-run |
| 5 | **Whether the headless `-run=pythonscript` line completes.** Never executed. Whether `PythonScriptPlugin` is compiled into this editor build is unknown (`PythonScriptCommandlet.cpp:74-77`). | needs the editor closed, or a decision to use the GUI route | run it, or skip it — the GUI route is equivalent |
| 6 | **The kept capsule rotation.** v2 keeps the generator's rotation rather than assuming a bone-local axis. Whether that rotation actually points the capsule along the bone in UE's bone space is **UNVERIFIED** — I found no engine comment or code path that states the convention outright, only the indirect evidence in the fitter's own branch (`PhysicsAssetUtils.cpp:952-958` rotates a bone-space **Y**-major box into Z, which only makes sense if limbs are long in Y). | needs a render, or a bone-space probe | `STEP 3` logs the kept rotation per body. In PIE, walk into an arm: if the block feels like a flat plate instead of a rod, the rotation is wrong and the table needs an explicit `EBoneAxis` correction |
| 7 | **That the arms actually stop the player.** No physics-asset PIE evidence exists — the one PIE session on disk (28.09 07:29) predates the current C++ *and* predates any 18-body asset, and it ran with the old 2-body asset. | needs PIE | `PHYSICS_REBUILD.md` §7 V2 steps 3-6 |
| 8 | **Whether the 42 kg target should be re-derived** as a density, as fatter capsules, or dropped. | a design decision | owner call; §3.2 |
| 9 | **The `pelvis` centre offset** (§3.6, 3.5 cm). | a design decision | owner call; recorded in `length_zero_rows` |
| 10 | **Whether Chaos Cloth consults the component's channel table.** Unchanged and still open from `GNThreat.cpp:148-156`. | needs the cloth asset + a bake + PIE | out of this lane |
| 11 | **The 271 k-vertex count and mesh bounds.** Taken from the prior plan, not re-measured. | not needed for anything here | — |
| 12 | **Why `PhysicsActor_ProfileName` reads back as `Custom`.** D10. The current C++ is unexplained by anything on disk. | needs a fresh build + a PIE run of the *current* source | rebuild, then PIE, then re-read the line |
| 13 | **Whether `delete_asset` refuses while the asset is open** in a Physics Asset window. I asserted it in §4.2 step 1; I did not read `UEditorAssetLibrary::DeleteAsset` to confirm. | needs the editor | if it fails, the applier reports it and you close the window |

**What PIE evidence does exist**, for whoever picks this up: one session,
28.09.2026 07:29–07:34, `L_ParkNight`, ~5 minutes of night clock. It contains a
real chase (`chase start … contact=2970cm` at 07:32, `chase end … outcome=Timeout`
at 07:32:31), a live audio mixer (`MIXER state=Wander xfade=0
beds=[rain…@-6.0dB][wind…@-9.0dB]`), voice subtitles, and the collision line of
D10. It also contains repeated `BEAT … skipped reason=no-UGNAudioDirector`
warnings, so the audio director is absent at runtime. None of that is this lane's
business, but it means the world is further along than the status table says, and
it means the PIE pipeline works — so a physics-asset verdict in PIE is reachable
in one session once the editor is free.

**Boundary of this pass:** everything up to the point that needs the editor is
done and run. The boundary is §4.2 step 0. No `.uasset` was created or modified;
`Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` (5 248 B, 2 bodies:
`pelvis`, `spine_03`, 1 constraint) is untouched. No C++ was modified. No build
was run. No command line was executed.
