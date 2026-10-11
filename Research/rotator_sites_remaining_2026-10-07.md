# Rotator sites — remaining inventory after the W19 fix

**Lane:** read-only sweep. **Date:** 2026-10-08. **Author:** rotator-sites lane.
**Scope:** all Python under `E:\GNight` for `unreal.Rotator(`, `Rotator(`, `MakeRotator`,
`set_actor_rotation`, plus the Trunk-B1 truthiness class.
**One file written:** this one. No builds, no editor, no edits to any existing file, no commit.

Every `file:line` and every count below was produced by a command run **in this session**.
Counts were taken with `[System.IO.File]::ReadAllLines` and `-contains` list membership —
never `Measure-Object -Line`, never `.Matches.Count`.

---

## 0. The convention, re-derived from engine source (not inherited)

The prior note in `AGENTS.md` cited engine paths that **do not exist at the paths it gives**.
The engine is at `C:\Users\Ignat\UE5.8\UE_5.8\...`, one level deeper than documented. Corrected
here, measured:

| Fact | Location | Text |
|---|---|---|
| `FRotator` carries a native-make | `Engine\Source\Runtime\CoreUObject\Public\UObject\NoExportTypes.h:831` | `meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator", HasNativeBreak=...)` |
| reflected UPROPERTY order | `NoExportTypes.h:834-844` | `Pitch` (836), `Yaw` (840), `Roll` (844) |
| the native make's **actual** parameter order | `Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h:2251-2256` | `/** Makes a rotator {Roll, Pitch, Yaw} */` … `MakeRotator(float Roll, float Pitch, float Yaw)`, with `meta=(..., NativeMakeFunc)` at `:2252` |
| that function is installed as the struct's make | `...\PythonScriptPlugin\Private\PyWrapperTypeRegistry.cpp:2333` | `UE::Python::SetMakeFunction(*StructMetaData, MakeFunc);` |
| its parameters become the type's init params | `PyWrapperTypeRegistry.cpp:2343-2344` | `# Build a complete list of init params for this struct (parent struct params + our params)` |

**Consequence:** `unreal.Rotator(a, b, c)` binds positionally to **`(roll, pitch, yaw)`**, which is
*not* the reflected `(pitch, yaw, roll)`. That is the entire bug class.

⛔ **Corrections to two inherited pointers.** `PyWrapperStruct.cpp` contains **zero**
occurrences of `NativeMake` (measured across its 1 806 lines) — the short-circuit is *not* there;
the make function is installed from `PyWrapperTypeRegistry.cpp`, as above. `PyGenUtil.cpp:2522`
does read `FindMakeBreakFunction(HasNativeMakeMetaDataKey)`, but only for **default-value
generation**, not for constructor dispatch. Keywords remain safe either way, which is the only
claim this lane relies on.

### The fix rule

Corrected form is always **keyword**:

```python
unreal.Rotator(roll=<r>, pitch=<p>, yaw=<y>)
```

⛔ **Never "fix" a site by transposing to `(pitch, yaw, roll)`.** That silently swaps a
`roll`/`pitch` mix-up for a `pitch`/`yaw` one. `w19_rotator_fix.md:128-130` makes the same
argument. Positional is only defensible when the author has *matched* the native order
deliberately — which the repo does exactly once, correctly, at `build_tower_umap.py:163-165`
(§4).

---

## 1. Instrument control — run BEFORE any count was believed

The prior sweep (`Research/rotator_scale_bug_sweep_2026-10-07.md:170-172`) records three sites as
BUGGED and positional:
`art_pass_park_v2.py:1695`, `art_pass_park.py:1506-1507`, `art_pass_park.py:999`.

Reading those three lines in this session:

```
art_pass_park_v2.py:1716   rot = unreal.Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])
art_pass_park.py:1514-1515 rot = unreal.Rotator(pitch=entry.get("pitch", 0.0), yaw=entry.get("yaw", 0.0),
                                                        roll=entry.get("roll", 0.0))
art_pass_park.py:1007      unreal.Rotator(pitch=-60.0 - pitch, yaw=yaw, roll=0.0))
```

All three are now **keyword form**. The sweep reads them as SAFE. That is the control: the same
line-number discipline that found the original bug now reports the fix, so the instrument can see
**both** a positional swap and its repair. Without this the count would be unfalsifiable.

**The prior sweep's line numbers for these three are also stale** (1695→1716, 1506→1514, 999→1007);
the files gained lines. Re-read, do not inherit.

---

## 2. Re-measured totals

Sweep script: `_staging`-wide plus every other top directory, excluding
`Intermediate Binaries DerivedDataCache .git Saved __pycache__ node_modules .venv venv site-packages`.

```
PY FILES SCANNED          = 21369
  .tools      20816      (third-party: ACE-Step, llamacpp, ollama — ZERO rotator hits)
  _staging      493
  Audio          35      (ZERO hits)
  Art            15      (ZERO hits)
  .tts            7      (ZERO hits)
  .buildfix       1
TOTAL RAW HITS         = 109
  pure-# comment        =   8
CODE HITS              = 101
```

**Every one of the 101 is in `_staging/`.** `Art/`, `Audio/`, `.tools/` and `.tts/` contain zero —
so the defect is confined to the build/capture tooling, and no `.tools` audio code is at risk.

Classification of the 101 code hits, computed by explicit list membership with the arithmetic
asserted (`verdicts2.ps1`, cross-checked both directions — a known-BUG key and a known-SAFE key
probed first, and every declared BUG key verified to exist in the sweep: 0 unmatched):

| Verdict | Count |
|---|---|
| **BUGGED — order-sensitive, wrong result** | **22** |
| BUGGED — call-site sink, inherits a BUGGED rotator | 2 |
| NOT a construction site at all | 7 |
| **SAFE** | **70** |
| **Total** | **101 ✓** |

### 2.1 The "27" was 22 constructions + false positives

I measure **22** BUGGED construction call-sites, not 27. The prior sweep's own arithmetic
(`rotator_scale_bug_sweep_2026-10-07.md:60-62`) was
`44 + 16 + 8 + 30 + 3 = 101` over "96 executable sites" after removing **5** non-constructions,
then `27 BUGGED · 68 SAFE · 1 UNKNOWN`.

Three concrete reasons my 22 and its 27 differ:

1. **Different universe — it swept `Saved/`.** Its A21–A24 (`:190-193`) cite
   `Saved/shots/cap_probe2.py:79,89,94`, `probe_capture.py:93,123`,
   `eyes_gate_retry2.py:105`, `eyes_gate_retry3.py:114` — **8 sites I excluded** as scratch.
   I re-checked all 8 this session: **all still present, all still BUGGED** (§6.4). They are real;
   they are simply outside the brief's directory list.
2. **It found 7 non-constructions, not 5** (§3.2) — its `class Rotator` + 4 prose lines missed the
   three `.rotator()` **getters** (`cams_and_ladder_verify.py:56`, `fix_tower_ladder.py:72,161`),
   which are reads and cannot be mis-ordered.
3. **Its SAFE/UNKNOWN buckets disagree with mine on 5 sites** — see §3.3.

⛔ I could **not** reconstruct its per-site list from an artefact, so I mark the **delta of 5 as
`UNVERIFIED`**. The three mechanisms above are measured; the exact bookkeeping is not.

### 2.2 ⛔ How many of the 22 are *genuinely* order-sensitive

**All 22.** None is a false positive. The false positives are all in the **SAFE 70**, not the
BUGGED 22. This is the opposite of the brief's worry: **the 70, not the 22, is where the noise
is**, and it is noise of a specific, harmless kind:

| SAFE sub-class | Approx. sites | Why order cannot matter |
|---|---|---|
| `unreal.Rotator(0.0, 0.0, 0.0)` / `(0, 0, 0)` — all-literal-zero | ~40 | every permutation of `(0,0,0)` is `(0,0,0)` |
| `Rotator()` / `H.U.Rotator()` no-arg | ~20 | defaults to zero |
| keyword form | 5 | `:1716`, `:1514`, `:1007` (the fixes), `w16_cs03_sweep.py:583`, `cleanup_orphan_audio_volumes.py:1291` |
| `set_actor_rotation(<variable>, False)` — caller, rotator built elsewhere | ~5 | not a construction |

Every one of the 22 BUGGED sites passes **at least one nonzero value into a slot other than the
one it means**, and in each case I can name what the author meant (§3).

### 2.3 A positive control in the codebase

`build_tower_umap.py:163-165` is positional and **correct**:

```python
def R(roll, pitch, yaw):
    """Spec-space UE rotator (roll,pitch,yaw) -> UE placement space (yaw negated)."""
    return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))
```

The `def`'s parameter order matches the native order exactly; the yaw negation is a documented
mirror. `build_home_umap.py:252-253` is the same. **Positional is not the defect — an unmatched
positional is.** These two are the model for a correct positional, and the prior sweep reached the
same verdict (`:154`).

---

## 3. The 22 BUGGED sites, ranked by risk

Rank = damage if re-run today against shipped content. "Exercised" is only claimed where a
surviving artefact ties the script to output.

### 🔴 Tier 1 — writes into shipped `.umap` geometry (5 sites, 2 files)

Re-running either damages committed level content.

| # | `file:line` | Call | Actually becomes | Damage |
|---|---|---|---|---|
| 1 | `_staging/build/art_pass_tower_v2.py:1353` | `unreal.Rotator(*r["rot"])` | splat of a table **declared `(pitch, yaw, roll)`** at `:526-528` | `L_TowerNight`. **Provable, not inferred** — see §4. |
| 2 | `_staging/build/art_pass_factory.py:1152` | `unreal.Rotator(*rot)` | sink for every factory row | `L_FactoryNight`. Correct for the ~50 `(0.0, 0.0, yaw)` rows, **wrong for `:1499`**. |
| 3 | `_staging/build/art_pass_factory.py:1156` | `set_actor_rotation(unreal.Rotator(*rot), False)` | same sink, re-applied after spawn | same |
| 4 | `_staging/build/art_pass_factory_v2.py:1397` | `unreal.Rotator(*rot)` | sink; wrong for `:1747` | `L_FactoryNight` v2 |
| 5 | `_staging/build/art_pass_factory_v2.py:1402` | `set_actor_rotation(unreal.Rotator(*rot), False)` | same sink | same |

**Why 2–5 are BUGGED even though slot 1 is ambiguous.** The tuples
`art_pass_factory.py:1499` and `art_pass_factory_v2.py:1747` both pass
`(-62.0, 18.0, 0.0)` to a **SpotLight**. Whatever slot 1 means, slot 2 = `18.0` is the only
azimuthal value in the triple and the author put it there; native puts slot 2 on **pitch**. The
author's yaw provably lands on pitch. That is BUGGED independent of slot 1's reading.

⛔ **This corrects the prior sweep, which was internally inconsistent**: it called these four sinks
**"SAFE by convention"** (`:204, :214, :215`) on the grounds that "every producer writes yaw into
the third slot", while calling the tuple that feeds them **BUGGED** at `:175-176` (A6/A7). It found
the bug at the producer and declared the consumer clean. The safe/wrong split is by row, not by
file.

### 🟠 Tier 2 — a camera or key light, so every image from it is mis-framed/mis-lit (9 sites)

| # | `file:line` | Call | Actually becomes | Notes |
|---|---|---|---|---|
| 6 | `_staging/build/art_pass_tower.py:990` | `unreal.Rotator(*r["rot"])` | rows `:438` `(90,0,0)`, `:440` `(-90,0,0)`, `:442` `(90,0,180)` land the ±90 on **roll** | `L_TowerNight` v1. **5 rows total** incl. PH_KIT `:481`,`:483` — see §4. |
| 7 | `_staging/build/art_pass_tower.py:1023` | `unreal.Rotator(*r["rot"])` | PH_KIT `:481` `(-90,0,0)`, `:483` `(90,0,0)` → roll | same level |
| 8 | `_staging/homecol_shot.py:47` | `unreal.Rotator(pitch, 0.0, 0.0)` | **roll** = pitch | `set_level_viewport_camera_info` — camera **rolled**, never pitched |
| 9 | `_staging/homecol_shot2.py:66` | `unreal.Rotator(pitch, 0.0, 0.0)` | **roll** = pitch | same shape, `Saved/shots/` output |
| 10 | `_staging/build/probe_actor_slots.py:847` | `unreal.Rotator(pitch, yaw, 0.0)` | roll=pitch, **pitch=yaw** | `CameraActor`, destroyed after use (`:840-842`) — never saved |
| 11 | `_staging/build/w9_cloth_shot.py:50` | `unreal.Rotator(pitch, yaw, 0.0)` | roll=pitch, pitch=yaw | `set_level_viewport_camera_info` — **10 committed-tree PNGs exist, see §5** |
| 12 | `_staging/w11_cam_vantage.py:92` | `unreal.Rotator(pi, y, 0.0)` | roll=pi, pitch=y (**double swap**) | output dir does not exist — **latent** |
| 13 | `_staging/build/w9_cloth_shot.py:81` | `unreal.Rotator(-35, 200, 0)` | roll −35, **pitch 200**, yaw 0 | key light; 200° pitch is not an aim, so the intent is unambiguous |
| 14 | `_staging/build/render_gate_capture.py:652` | `unreal.Rotator(-55.0, 35.0, 0.0)` | roll −55, pitch 35 | `DirectionalLight` — **not a camera**; damages lighting, not framing |
| 15 | `_staging/build/render_gate_capture.py:657` | `unreal.Rotator(-55.0, 35.0, 0.0)` | same | retry path, `:655-657` |
| 16 | `_staging/build/render_gate_diag.py:384` | `unreal.Rotator(-55.0, 45.0, 0.0)` | roll −55, pitch 45 | key light |
| 17 | `_staging/build/render_gate_final.py:475` | `unreal.Rotator(-58.0, 40.0, 0.0)` | roll −58, pitch 40 | key light; this is the **"final"** gate |

⛔ **Do not merge 8–12 with 13–17.** The first group is *framing* (camera pose); the second is
*illumination* (a directional light's sun vector). A render-gate reading is a claim about
brightness; a banked-camera reading is a claim about geometry. Different failure, different
recovery.

### 🟡 Tier 3 — measurement and tooling, no shipped content (6 sites)

| # | `file:line` | Call | Actually becomes | Why it matters |
|---|---|---|---|---|
| 18 | `_staging/build/verify_loop.py:1023` | `unreal.Rotator(0.0, yaw, 0.0)` | **pitch** = yaw | ⛔ **worst semantic break.** `_face_towards()` (`:1017-1031`) computes `yaw = atan2(delta.y, delta.x)` then points the pawn and the **player controller** at it by *pitch*. A horizontal bearing becomes a vertical look. Any chase/geometry number taken from `verify_loop` is suspect. |
| 19 | `_staging/build/verify_loop.py:1914` | `camera_rotation=unreal.Rotator(-10.0, 20.0*beat_index, 0.0)` | roll −10, pitch `20*beat` | Sequencer camera beats — framing, not content |
| 20 | `_staging/w6_home_fix.py:108` | `unreal.Rotator(rot0.pitch, rot0.yaw, rot0.roll)` | a **permutation of a read rotator** | ⛔ Every write scrambles. Round-trips a live actor's rotation through the wrong slots — corrupts whatever it touches. Line sits between `set_actor_location` (`:107`) and `set_actor_scale3d` (`:109`), so a re-run rewrites a live actor's full transform. |
| 21 | `_staging/build/ingest_gap_props.py:1245` | `say("    rot = unreal.Rotator(0.0, r['yaw'], 0.0)")` | emits code where **pitch** = yaw | ⛔ **A code generator that emits the bug.** The generated placement script is wrong on every line. Latent — see §7. |
| 22 | `_staging/build/w8_cloth_spawn.py:72` | `unreal.Rotator(*rot)` | sink for `:95` `(-28.0, 38.0, 0.0)` | **I overrode the prior sweep's `UNKNOWN`** (its `:216`, `:524`) — see §3.3 |

Sinks (inherit a BUGGED rotator, no construction of their own):
`_staging/build/ingest_gap_props.py:1256` (emitted `set_actor_rotation(rot, False)`) and
`_staging/build/verify_loop.py:1030` (`pawn.set_actor_rotation(ctx_rot, False)`).

### 3.1 Corrected call for every BUGGED site

| Site | As-is | Correct |
|---|---|---|
| `art_pass_tower_v2.py:1353` | `unreal.Rotator(*r["rot"])` | `unreal.Rotator(roll=r["rot"][2], pitch=r["rot"][0], yaw=r["rot"][1])` — table is `(pitch,yaw,roll)` |
| `art_pass_tower.py:990`, `:1023` | `unreal.Rotator(*r["rot"])` | same, after fixing the table's slot-3 rows (§4) |
| `art_pass_factory.py:1152`, `:1156` | `unreal.Rotator(*rot)` | `unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1])` for the `:1499` row; `(0,0,yaw)` rows already correct |
| `art_pass_factory_v2.py:1397`, `:1402` | `unreal.Rotator(*rot)` | same |
| `homecol_shot.py:47` | `unreal.Rotator(pitch, 0.0, 0.0)` | `unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0)` |
| `homecol_shot2.py:66` | `unreal.Rotator(pitch, 0.0, 0.0)` | `unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0)` |
| `probe_actor_slots.py:847` | `unreal.Rotator(pitch, yaw, 0.0)` | `unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |
| `w9_cloth_shot.py:50` | `unreal.Rotator(pitch, yaw, 0.0)` | `unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)` |
| `w9_cloth_shot.py:81` | `unreal.Rotator(-35, 200, 0)` | `unreal.Rotator(roll=0.0, pitch=-35.0, yaw=200.0)` |
| `w11_cam_vantage.py:92` | `unreal.Rotator(pi, y, 0.0)` | `unreal.Rotator(roll=0.0, pitch=pi, yaw=y)` |
| `render_gate_capture.py:652`, `:657` | `unreal.Rotator(-55.0, 35.0, 0.0)` | `unreal.Rotator(roll=0.0, pitch=-55.0, yaw=35.0)` |
| `render_gate_diag.py:384` | `unreal.Rotator(-55.0, 45.0, 0.0)` | `unreal.Rotator(roll=0.0, pitch=-55.0, yaw=45.0)` |
| `render_gate_final.py:475` | `unreal.Rotator(-58.0, 40.0, 0.0)` | `unreal.Rotator(roll=0.0, pitch=-58.0, yaw=40.0)` |
| `verify_loop.py:1023` | `unreal.Rotator(0.0, yaw, 0.0)` | `unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)` |
| `verify_loop.py:1914` | `unreal.Rotator(-10.0, 20.0*beat_index, 0.0)` | `unreal.Rotator(roll=0.0, pitch=-10.0, yaw=20.0*beat_index)` |
| `w6_home_fix.py:108` | `unreal.Rotator(rot0.pitch, rot0.yaw, rot0.roll)` | `unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw)` |
| `ingest_gap_props.py:1245` | emits `(0.0, r['yaw'], 0.0)` | emit `unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])` |
| `w8_cloth_spawn.py:72` | `unreal.Rotator(*rot)` | `unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1])` |

⛔ For the splat sites the keyword form requires **unnesting the tuple**; leaving `*rot` in place
keeps the positional binding and the fix does nothing.

### 3.2 The 7 that are not construction sites

| `file:line` | Why it cannot be mis-ordered |
|---|---|
| `_staging/blender/physics_apply_ue_v2_control.py:247` | `class Rotator(object):` — a local Python dataclass, nothing to do with `unreal` |
| `_staging/build/cams_and_ladder_verify.py:56` | `t.rotation.rotator()` — a **getter**, transform → rotator |
| `_staging/build/fix_tower_ladder.py:72` | `r = r.rotator()` — getter |
| `_staging/build/fix_tower_ladder.py:161` | `rotation=t.rotation.rotator()` — getter |
| `_staging/build/w17_job1_apply.py:5` | module **docstring** prose describing the very bug |
| `_staging/build/w18_umap_bytes.py:4` | module **docstring** prose describing the very bug |
| `_staging/build/eyes_face_truth_g2.py:739` | a prose **string literal** about a `set_actor_rotation` TypeError |

⛔ The last three are the expensive class: **text that documents the bug matches a grep for the
bug.** A `#`-comment filter does not catch them — they are docstrings and string literals. This is
the same shape as `AGENTS.md` §2.4's "a permanent anchor in a rotating log is a fiction": the
evidence for a finding becomes a hit for the finding.

### 3.3 Where I disagree with the prior sweep

| Site | Prior | Mine | Why |
|---|---|---|---|
| `art_pass_factory.py:1152`,`:1156`; `art_pass_factory_v2.py:1397`,`:1402` | SAFE by convention | **BUGGED** | it declared the *producer* buggy (`:175-176`) and the *sink* safe; the split is by row |
| `w8_cloth_spawn.py:72` | UNKNOWN (`:216`, `:524`) — "nothing names the slots" | **BUGGED** | `:93-95` feeds `(-28.0, 38.0, 0.0)` to a `DirectionalLight`; the azimuth sits in slot 2, native puts slot 2 on pitch. Same argument as §3 Tier 1. |
| `w8_cloth_spawn.py:49`,`:56` | (not itemised) | SAFE | all-literal-zero |
| the 3 `.rotator()` getters | counted SAFE | **not a site** | reads |

---

## 4. The tower tables — where a declaration settles it, and where it doesn't

⛔ **`art_pass_tower_v2.py:1353` is the only site in this lane that needs no inference.** The file
declares its own convention at `:526-528`:

```
# PLACEMENT TABLE.  World cm, Z-up, yaw in degrees.  rot is a UE Rotator
# (pitch, yaw, roll).  A prop authored with its face along local +Z is
# turned to a wall by pitch 90 (X-facing) or -90 (Y-facing), the same
# convention v1 used in the field.
```

A declared `(pitch, yaw, roll)` fed to `unreal.Rotator(*r["rot"])`, which binds `(roll, pitch, yaw)`.
Intent and behaviour contradict **in the author's own words**. Rows like `:586` `rot=(90,0,0)` —
"pitch 90 to lay it flat" — land on **roll**.

`art_pass_tower.py` (v1) has **no such declaration**, so it needed two steps:

1. **Internal evidence.** `:276-277` (valve wheel): *"Local origin sits on the bonnet mounting face,
   so an actor placed flat against a pipe reads correctly with only a yaw."* `:400` (services
   bracket): *"so one yaw aims it at any wall."* Rows `:438`/`:440` put **±90 in slot 1** for
   exactly those meshes — a lay-flat angle, i.e. **pitch**.
2. **The sibling's declaration.** `art_pass_tower_v2.py:529` states the convention is
   *"the same convention v1 used in the field."*

So v1 is BUGGED at `:990` and `:1023`. **Affected rows — 5, all with a nonzero slot 1:**

| Row | Tuple | Lands as | Intended |
|---|---|---|---|
| `art_pass_tower.py:438` `Tower_Valve_Z3_a` | `(90, 0, 0)` | roll 90 | pitch 90 |
| `:440` `Tower_Valve_Z3_b` | `(-90, 0, 0)` | roll −90 | pitch −90 |
| `:442` `Tower_Valve_Z3_c` | `(90, 0, 180)` | roll 90, yaw 180 | pitch 90, yaw 180 — **see UNKNOWN below** |
| `:481` `Tower_Sconce_Z2` | `(-90, 0, 0)` | roll −90 | pitch −90 |
| `:483` `Tower_Sconce_Z3` | `(90, 0, 0)` | roll 90 | pitch 90 |

**The 9 remaining v1 rows are CORRECT and must not be "fixed".** `rot=(0, 0, 25)` (`:435`),
`rot=(0, 0, 90)` (`:446`), `rot=(0, 0, _yaw)` (`:451-456`) put the yaw in **slot 3**, which is
**exactly right** under native order. **v1's table is mixed-convention:** slot 3 is right, slot 1 is
wrong. A blanket "transpose the table" edit would break the 9 correct rows — this is the
`AGENTS.md` §3-trap-8 failure (read the comment above the assertion before changing code to satisfy
it) applied to data.

⛔ **Flagged UNKNOWN — `art_pass_tower.py:442`.** It is the only row with **two** nonzero slots and
no independent confirmation of slot 3's role. A valve wheel is roughly rotationally symmetric, so a
90° orientation error is partly self-masking, and I cannot prove from the file whether the `180` was
meant as yaw (correct today) or as roll (broken today). **The sink `:990` is BUGGED regardless**,
because `:438` and `:440` are unambiguous — but do not assume what `:442` should become.

---

## 5. Historical PNGs — which are unusable as a visual baseline

Every path below was checked on disk in this session.

### 5.1 ✅ **UNUSABLE — 10 PNGs, produced through a BUGGED camera**

`Research/evidence/cloth_w9/` — written by `_staging/build/w9_cloth_shot.py:22`
(`OUT = r"E:/GNight/Research/evidence/cloth_w9/"`), and the camera at **`:50`** is BUGGED
(`place_cam(loc, pitch, yaw)` → `unreal.Rotator(pitch, yaw, 0.0)`; every pitch became **roll** and
every yaw became **pitch**).

```
ab_T1_front_UNBOUND.png   ab_T1_front_BOUND.png
ab_T2_3q_UNBOUND.png      ab_T2_3q_BOUND.png
ab_T3_side_UNBOUND.png    ab_T3_side_BOUND.png
ab_T4_back_UNBOUND.png    ab_T4_back_BOUND.png
ab_T6_torso_UNBOUND.png   ab_T6_torso_BOUND.png
```

10 files, `2026-10-06 05:53`–`06:02`, **0 tracked by git** (verified: `git ls-files` returns only
`cloth_w9/w9_render_gate_index.json`). They were renamed after the fact (the script's own labels at
`:28-34` are `01_front_3q`, `02_side`, …), so provenance is by directory + timestamp, not by
filename. ⛔ **They remain usable as a UNBOUND-vs-BOUND cloth comparison** — that comparison is
between two frames shot through the *same* wrong camera, so the relative claim survives. They are
**not** usable for any absolute claim about framing, silhouette orientation, or the A/B camera
placement, and must not be compared against a correctly-framed capture.

### 5.2 ✅ **UNAFFECTED — 21 committed PNGs, despite the alarming name**

`Research/evidence/cutscene_w10_vantage/*.png` — 21 files, **all 21 tracked in git** (verified).

⛔ **These did NOT come from the BUGGED `w11_cam_vantage.py`.** That script's output directory is
`Research/evidence/cutscene_w11_vantage` (`_staging/w11_cam_vantage.py:10`) — **which does not
exist**. The real producer is `_staging/w10_scout.ps1:26`, and at `:59` it builds the rotation as a
**named hashtable**:

```powershell
rotation = @{ pitch = $Pitch; yaw = $Yaw; roll = 0.0 }
```

Named keys, not positional — so the PowerShell path was written safely and **these 21 PNGs are
valid**. The name similarity (`w10` dir, `w11` script) is exactly the kind of inherited pointer
that this project has been bitten by repeatedly; it was caught here by reading `:10` rather than
trusting the directory name.

### 5.3 ✅ **LATENT — the bug was live but produced no surviving PNG**

| Script (BUGGED camera) | Would emit | On disk? |
|---|---|---|
| `art_pass_park.py:1007` | `park_aaa_{wide_corner, eye_gate_in, eye_north_in, eye_sw_trees, high_south, eye_lamp}.png` (`:911-918`, `:1054`) | **0 of 6.** Also **0 in git history** (`git log --all --diff-filter=ADMR -- 'Saved/shots/park_aaa_*'` → empty). The only `park_aaa_*` on disk is `park_aaa_mcp_wide.png`, not one of these labels. |
| `homecol_shot.py:47` | `home_house_from_courtyard`, `home_overhead`, `home_ground_level` (`:27-29`) | **absent** |
| `homecol_shot2.py:66` | `homecol_house_courtyard`, `homecol_overhead`, `homecol_ground_level` (`:38-40`) | **absent** |
| `probe_actor_slots.py:847` | `r3_tower_*`, `r3_home_*` (`:770-785`, `:833`) | **absent** |
| `w11_cam_vantage.py:92` | `cutscene_w11_vantage/*` | **directory absent** |
| `Saved/shots/*.py` (8 sites, §6.4) | `cap_probe_shot`, `probe_a_2arg`, `probe_b_5arg`, `rb_default`, `rb_material`, `_settle_*`, `gnretry_*` | **all absent** (searched all of `Saved\`) |

⛔ **Correction to the brief's premise.** The brief states "every capture PNG ever shot through
that camera is banked". The camera at `art_pass_park.py:1007` **was** banked — pitch landed on roll
and yaw on pitch, so a yaw of 90/200/270 produced a camera pitched 90–270° — but **none of that
run's six PNGs survives, on disk or in git**. The bug was real; the artefacts are gone.

### 5.4 ⚠️ `UNVERIFIED` — render-gate PNGs may carry a misaimed key light

`render_gate_capture.py:652,:657`, `render_gate_diag.py:384`, `render_gate_final.py:475` are
BUGGED `DirectionalLight` spawns (Tier 2, #14–17) — the sun vector is rolled, not pitched. The
render-gate PNG window on disk is `2026-09-30 16:33`–`19:04`
(`rg*`, `fb1`, `fa1`, `fx1`–`fx4`, `fl1`–`fl4`, `fp1`, `fp2` — 24 files).

⛔ **I cannot link them.** All four scripts carry mtime `2026-10-07 18:26` — a **bulk touch**; so do
`art_pass_tower.py`, `art_pass_factory*.py`, `verify_loop.py`, `w9_cloth_shot.py` and every other
file in the set. mtime is therefore useless for dating these edits, and the 09-30 PNGs may or may
not predate the current (still-positional) text. **Marked `UNVERIFIED`, not claimed as damage.**
Closing this needs either a git-blame date on those four lines or a re-run.

---

## 6. Trunk-B1: the truthiness class

### 6.1 The mechanism, as recorded

`_staging/w19_rotator_fix.md:134-170` documents it. The pre-fix shape was
(`art_pass_park.py`, pre-edit numbering `:1541-1543`):

```python
s = float(entry.get("scale", rec.get("scale", 100.0)))
if not entry.get("scale"):
    s = float(rec.get("scale", 100.0))
```

`DEAD_TRUNK_SCALE = 100.0` sat on the plan entry, `100.0` is truthy, the guard never fired, and the
explicitly-set `rec["scale"] = EXPLICIT_SCALE["PH_dead_tree_trunk"] = 1.2` **became dead code**.
The trunk shipped at 305.1 m instead of 3.66 m.

**The generalisable shape — three hazards, and only the first is the one it was named for:**

1. **Two sources of truth for one field, resolved by truthiness rather than by intent.** A truthy
   value in the *fallback* slot permanently starves the *derived* slot.
2. **A legitimate `0` is indistinguishable from "absent."** `if not entry.get("rot")` cannot tell
   "no override" from "override to 0°" — and for **rotation**, a hard 0 is a meaningful authored
   value, not a missing one.
3. **The two families are indistinguishable at the sink.** A metres-family asset needs 100 and a
   centimetres-family asset needs ~1; both arrive through the same `scale` key.

### 6.2 The live instances — same shape, still unfixed

`art_pass_park_v2.py:108-109` names them and states they are **NOT** fixed:

> `# The LAMP_SCALE / conifer-jitter entries above are NOT fixed and still beat`
> `# rec["scale"] -- that is a separate open item.`

The guard that starves them is still live at **`art_pass_park.py:1549-1551`**:

```python
s = float(entry.get("scale", rec.get("scale", 100.0)))
if not entry.get("scale"):
    s = float(rec.get("scale", 100.0))
```

`rec["scale"]` is computed three ways at **`art_pass_park.py:1473-1483`** — `EXPLICIT_SCALE`
(`:1474-1475`), `_auto_scale` (`:1479-1481`), else `100.0` for metres-family (`:1483`).

| # | `file:line` | Expression | Always truthy? | Defeats `rec["scale"]`? |
|---|---|---|---|---|
| 1 | `art_pass_park.py:789` | `"scale": LAMP_SCALE` (= **100.0**, defined `:847`) | yes | ⛔ **YES — named in the open item** |
| 2 | `art_pass_park.py:766` | `"scale": 100.0 * (0.90 + 0.22*((n*37)%7)/6.0)` → **90.0–112.0** | yes | ⛔ **YES — the "conifer jitter"** |
| 3 | `art_pass_park.py:814` | `"scale": 100.0 * (0.75 + 0.5*((k*29)%5)/4.0)` → **75.0–125.0** | yes | ⚠️ **YES — UNDOCUMENTED THIRD INSTANCE** |

⛔ **`art_pass_park.py:814` is not in the open item.** `w19_rotator_fix.md:172-174` and
`art_pass_park_v2.py:108-109` both name only `LAMP_SCALE` and the conifer jitter. The **shrub**
entries at `:811-814` have the identical shape (a hard-coded `100.0 *` factor, always ≥ 75, always
truthy) and are equally starved. Whoever picks this up will miss it if they work from the note.

⛔ **I am not claiming damage for #2 and #3.** Park vegetation is authored in **metres** and must
sit at actor scale 100 (`AGENTS.md` §2.2 rule 2), so a 100 here may be *correct in value and wrong
in mechanism* — the value lands right for the wrong reason, and the sink cannot tell the two asset
families apart (hazard 3). Resolving this needs the metres/centimetres family of each mesh, which
I did not measure. **#1 (the 11 street lamps at 100) is separately evidenced**: the prior sweep's
own receipt (`rotator_scale_bug_sweep_2026-10-07.md:523`) records them at scale 100 on a
387.05 cm asset — 387 m — already remediated by `dedup_L_ParkNight.json` (`killed = 11`).

### 6.3 Sweep result, and the instrument proof

Pattern swept across all 21 369 project Python files: a truthiness guard on a **numeric
geometry/override** field.

```
TOTAL numeric-field truthiness guards: 14
  → all 14 inside .tools/audio/uvcache/archive-v0/...  (torch, transformers, scipy, fsspec)
  → project-authored hits: 0
```

⛔ **A zero with no proof is not a result** (`AGENTS.md` §2.4). The instrument was proven on two
controls this session:
- **Positive:** `art_pass_park_v2.py:92` and `:94-95` reproduce the exact shape in the defect's own
  prose (`if not entry.get("scale"):` … `plan_placement() used to ALWAYS set entry["scale"]`), so
  the regex does match this class when it is present.
- **Negative:** a non-existent search path returns 0 hits *silently*, so I confirmed the uvcache
  hits prove the pattern is live in the corpus and that the only reason project code reads 0 is
  genuine absence.

**So: this class is NOT a broad pattern. It is three expressions in one file**, all in
`art_pass_park.py`, all downstream of one guard at `:1549-1551`. Fixing the guard — or, as W19
correctly did for the trunk, **deleting the duplicate so both branches agree** — retires all three.
`w19_rotator_fix.md:163-170` records that deleting the duplicate beat editing it; the same applies
here.

⛔ **Do not "fix" the guard with `is not None` alone.** That cures hazard 2 but leaves hazards 1
and 3 — and it would have *missed* this trunk entirely, because `100.0` is not `None`.

### 6.4 The 8 sites outside the brief's directory list

The prior sweep swept `Saved/`; the brief did not list it. Re-checked this session — **all 8 still
present, all 8 still BUGGED**:

| `file:line` | Call |
|---|---|
| `Saved/shots/cap_probe2.py:79`, `:89`, `:94` | `unreal.Rotator(-4.0, 20.0, 0.0)` ×3 |
| `Saved/shots/probe_capture.py:93`, `:123` | `unreal.Rotator(-20.0, 45.0, 0.0)` ×2 |
| `Saved/shots/eyes_gate_retry2.py:105` | `unreal.Rotator(pitch, yaw, 0.0)` |
| `Saved/shots/eyes_gate_retry3.py:114` | `unreal.Rotator(pitch, yaw, 0.0)` |

(`eyes_gate_retry2.py:364` and `eyes_gate_retry3.py:365` are `unreal.Rotator(0, 0, 0)` — SAFE.)

These are scratch (`Saved/` is gitignored, `AGENTS.md` §4.1: *"a render nobody committed is a
render that did not happen"*). Their PNGs are all absent (§5.3), so damage is **latent** — but a
`Saved/` sweep is worth keeping, because this is exactly where a diagnostic capture gets written,
run, and believed.

---

## 7. Latent vs. exercised — the honest split

**Exercised, artefact on disk (1 case):**
- `w9_cloth_shot.py:50` → `Research/evidence/cloth_w9/` (10 PNGs, §5.1). Untracked by git.

**Latent — not yet exercised (21 of 22):** the remaining BUGGED sites have **no surviving
artefact tying them to output**. Notably:
- `ingest_gap_props.py:1245` — a generator that emits broken code. **Whether its output was ever
  run is `UNVERIFIED`**; I did not trace the emitted script.
- Tier 1 (5 sites) — I did **not** measure whether `L_TowerNight` / `L_FactoryNight` currently hold
  mis-rotated actors. The prior sweep calls the tower sites *"not exercised by this lane — no tower
  census with rotation on disk"*. I did not run a census either (read-only lane, no editor). ⛔
  **Whether shipped geometry is already damaged is therefore `UNVERIFIED` in both lanes** — it is
  the single highest-value open question in this report, and it needs one editor census, not a
  code change.

---

## 8. Everything marked `UNVERIFIED`

1. **The 27-vs-22 delta of 5.** Three measured mechanisms (§2.1); the prior sweep's per-site list is
   not an artefact I could read, so the exact bookkeeping is not reproducible.
2. **Render-gate PNG attribution** (§5.4) — bulk mtimes make dating impossible from the filesystem.
3. **Whether Tier-1 scripts already damaged shipped `.umap` content** (§7).
4. **`ingest_gap_props.py:1245`'s emitted script** — never traced to an execution.
5. **Slot 1 of `(-62.0, 18.0, 0.0)` and `(-28.0, 38.0, 0.0)`** — I proved slot 2 is mis-bound
   (that alone makes the site BUGGED); I did not establish whether slot 1 was meant as pitch or roll.
6. **`art_pass_tower.py:442`'s slot-3 `180`** — flagged UNKNOWN in §4.
7. **The engine-source pointers in `AGENTS.md`** — the two cited files exist at a **different**
   prefix than documented; any other pointer into `C:\Users\Ignat\UE5.8\` needs re-finding
   independently (§0).
8. **Whether `probe_actor_slots.py:840-842`'s "the level is NEVER saved" claim still holds** — I read
   the comment, I did not verify the save path.
9. **`.tools` and `.tts` exclusion** — I verified **zero** rotator hits in them, but I did not audit
   them for the *truthiness* class beyond the sweep above, nor for other `unreal.` misuse.

---

## 9. Recommended order of work

1. **§6.2 + `art_pass_park.py:1549-1551`** — retire the truthiness guard. Highest severity already
   measured (387 m lamps), smallest change, and the fix pattern is proven by `w19_rotator_fix.md`.
   ⛔ Include the **shrubs at `:814`**.
2. **Tier 1 (§3)** — 5 sites that write shipped geometry. Fix the **rows**, never the sinks'
   binding: the 9 correct `rot=(0,0,yaw)` tower rows and the ~50 correct `(0.0,0.0,yaw)` factory
   rows must keep working.
3. **§5.1** — decide the 10 `cloth_w9` PNGs: re-shoot, or annotate them as framing-invalid. Leaving
   them in `Research/evidence/` without a note is the hazard — they read as evidence.
4. **§7 item 3** — one editor census with rotation read back, to answer whether `L_TowerNight` and
   `L_FactoryNight` are already damaged. This is a measurement, not an edit.
5. **Tier 2/3** — cameras and `verify_loop`. `verify_loop.py:1023` is the one to fix first here:
   it silently inverts the meaning of `_face_towards`, so every geometry number that harness has
   produced is suspect until it is corrected and re-run.

**Standing rule for the fix:** keyword form, always. `build_tower_umap.py:163-165` is the only
positional site in the repo that is correct, and it is correct by matching the native order
deliberately — not by transposing a presumed reflection order.