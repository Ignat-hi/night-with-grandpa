# Lane W19-4 — Rotator arg-order and dead-code scale fix

**Date:** 2026-10-08 · **Scope:** two Python ingest scripts, no editor, no build, no PIE.

---

## 0. File paths differ from the brief — read this first

The brief named `_staging\art_pass_park_v2.py` and `_staging\art_pass_park.py`.
**Neither exists at that path.** Exactly one of each exists, one directory deeper:

| Brief said | Actual (edited) |
|---|---|
| `_staging\art_pass_park_v2.py` | `_staging\build\art_pass_park_v2.py` |
| `_staging\art_pass_park.py` | `_staging\build\art_pass_park.py` |

`glob **/art_pass_park*.py` returns these two and nothing else repo-wide, so there is
**no contention risk** — no second lane can own a copy of these names. I proceeded
rather than stopping, because the alternative is abandoning two well-specified
defects over a directory level. Sizes: 2191 and 1603 lines after edits.

---

## 1. The Rotator contract, verified from source (not inherited)

Three links, all re-read this session. **The engine root is one level deeper than
the brief states:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\...`, not `C:\Users\Ignat\UE5.8\Engine\...`.

| # | Claim | File:line | Text |
|---|---|---|---|
| 1 | Native make is **(Roll, Pitch, Yaw)** | `KismetMathLibrary.h:2251-2256` | `/** Makes a rotator {Roll, Pitch, Yaw} … */` then `MakeRotator(UPARAM(DisplayName="X (Roll)") float Roll, "Y (Pitch)" float Pitch, "Z (Yaw)" float Yaw)` |
| 2 | FRotator **carries that native make**; reflected UPROPERTY order is the *other* one | `NoExportTypes.h:831`, `:835-844` | `:831` `meta=(HasNativeMake="/Script/Engine.KismetMathLibrary.MakeRotator", …)`; `:835` Pitch, `:839` Yaw, `:843` Roll |
| 3 | `MakeStruct` **short-circuits onto it** | `PyWrapperStruct.cpp:359-363` | `// If this struct has a custom make function, use that rather than the generic version` / `if (StructMetaData->MakeFunc.Func) { return CallMakeFunction_Impl(...); }` |

Link 3 is load-bearing and I checked the negative direction too: the reflection-order
path at `:371-390` (`ParseMethodParameters(InArgs, InKwds, StructMetaData->InitParams, …)`)
is only reached when `MakeFunc.Func` is **null**. FRotator's is not, so the reflection
order never applies to it. `CallMakeFunction_Impl` (`:462-468`) also parses positionals
against `InFuncDef.InputParams`, and `SetMakeFunction` (`PyWrapperTypeRegistry.cpp:115-119`)
builds those from the UFunction — i.e. `MakeRotator`'s declaration order, Roll/Pitch/Yaw.

**Therefore: positional `unreal.Rotator(a, b, c)` means a→Roll, b→Pitch, c→Yaw.**

⛔ **Keywords are accepted and are the safe form.** `ParseMethodParameters` matches
keywords by `ParamName`, which is order-independent — see the harness in §3.

⛔ **Do not "fix" by transposing to `(pitch, yaw, roll)`.** That is exactly the
reflection order the short-circuit bypasses. It trades one real bug for another.

---

## 2. Every site I touched, classified

Sweep method: `ast` walk over every `Call` whose callee chain ends in `Rotator`,
counting `len(node.args)` and `node.keywords`. **Instrument proven by a control** —
the AST count is cross-checked against a plain substring count of lines containing
`Rotator`; both were equal at every stage.

**Count in my two files: 3 construction sites. BUGGED 3 · SAFE 0 · UNKNOWN 0.**

| Site (post-edit line) | Before | After | Class |
|---|---|---|---|
| `art_pass_park_v2.py:1716` | `Rotator(entry["pitch"], entry["yaw"], entry["roll"])` — 3 positional | `Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])` — 0 positional, 3 kw | **BUGGED** |
| `art_pass_park.py:1007` | `Rotator(-60.0 - pitch, yaw, 0.0)` — 3 positional | `Rotator(pitch=-60.0 - pitch, yaw=yaw, roll=0.0)` | **BUGGED** |
| `art_pass_park.py:1514` | `Rotator(entry.get("pitch",0.0), entry.get("yaw",0.0), entry.get("roll",0.0))` | `Rotator(pitch=…, yaw=…, roll=…)` | **BUGGED** |

All three were BUGGED for the same reason: 3 positional args into a
`(Roll, Pitch, Yaw)` native make. The v2 site is the lamp/trunk placement, the v1
`:1007` is the capture camera, the v1 `:1514` is the v1 placement loop.

⛔ **The brief's project-wide figure (101 sites: 27 BUGGED / 68 SAFE / 1 UNKNOWN) is
`UNVERIFIED` — I did not re-measure it.** My own sweep covers **only** the two files
I own and reports **3 BUGGED / 0 SAFE / 0 UNKNOWN**. The other 24 BUGGED sites, if
that count is right, are in files no lane in this wave owns.

⚠ **Site `art_pass_park.py:1007` was carrying a semantic error, not just an
argument-order one.** Its own comment says *"-60 pitch looks UP in this API"* — the
author intended a **pitch**. Positionally, `-60.0 - pitch` was being applied as
**roll**, so the capture camera was banked, not tilted, for every frame v1 ever
captured. Every existing `art_pass_park_capture*.log` PNG in `_staging/build/` was
shot through that bug. **Any future v1 capture will differ from those, and that is a
correction, not a regression.** The old PNGs should not be treated as a baseline.

---

## 3. Proof harness (fake `unreal`; the engine was never imported)

`_staging/w19_rotator_fix` harness, run standalone. A fake `unreal.Rotator` records
args **positionally and by keyword** and resolves them under **both** candidate
orders, so the verdict does not depend on which order the engine really uses.

```
authored entry: {'roll': 0.0, 'pitch': 0.0, 'yaw': 37.0}
authored intent: yaw=37.0, pitch=0.0, roll=0.0

v2:1716  Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])
   positional args passed : 0
   keyword args passed    : 3  ['pitch', 'roll', 'yaw']
   under NATIVE  (roll,pitch,yaw) -> {'roll': 0.0, 'pitch': 0.0, 'yaw': 37.0}
   under REFLECT (pitch,yaw,roll) -> {'roll': 0.0, 'pitch': 0.0, 'yaw': 37.0}
   identical under both orders    : True
   yaw lands in yaw under both    : True

v1:1007  Rotator(pitch=-60.0 - pitch, yaw=yaw, roll=0.0)
   ... identical under both orders : True   yaw lands in yaw : True

v1:1514  Rotator(pitch=entry.get("pitch",0.0), yaw=entry.get("yaw",0.0), roll=…)
   ... identical under both orders : True   yaw lands in yaw : True

CONTROL — OLD v2 form: Rotator(entry["pitch"], entry["yaw"], entry["roll"])
   positional args passed : 3
   keyword args passed    : 0  (none)
   under NATIVE  (roll,pitch,yaw) -> {'roll': 0.0, 'pitch': 37.0, 'yaw': 0.0}
   under REFLECT (pitch,yaw,roll) -> {'pitch': 0.0, 'yaw': 37.0, 'roll': 0.0}
   identical under both orders    : False
   yaw lands in yaw under both    : False

VERDICT
  3 rewritten sites order-invariant : 3 of 3
  3 rewritten sites yaw-in-yaw      : 3 of 3
  CONTROL (old positional form)     : order_invariant=False
  RESULT: PASS
```

⛔ **The control is the part that matters.** A harness that only ever saw my own
rewrites would pass regardless of what the engine does. The control demonstrates the
instrument can *see* the disagreement: the same authored `yaw=37.0` becomes
`pitch=37.0` under the native order and `yaw=37.0` under the reflection order. The
three rewrites are immune to that disagreement. **That is the whole argument for
keywords over a transposition.**

---

## 4. Defect B1 — `PH_dead_tree_trunk`, dead-code scale

**Root cause: two sources of truth, and the wrong one won by truthiness.**

`apply()` resolves scale at `art_pass_park.py:1541-1543` (pre-edit numbering):

```python
s = float(entry.get("scale", rec.get("scale", 100.0)))
if not entry.get("scale"):
    s = float(rec.get("scale", 100.0))
```

The plan entry set `"scale": DEAD_TRUNK_SCALE` = **100.0**. `100.0` is truthy, so
line 1542's guard never fired and `rec["scale"]` was never read. `EXPLICIT_SCALE`
sets `rec["scale"] = 1.2` at `:1466-1467` — **and that line became dead code for
this asset.** The trunk shipped at 100× regardless.

**Arithmetic** (import X extent 305.1 cm, per `art_pass_park.py:1412-1413`):

| | scale | X span | |
|---|---|---|---|
| before | 100.0 | 30510.0 cm | **305.1 m** |
| after | 1.2 | 366.12 cm | **3.66 m** |
| measured post-fix | — | 366.1 cm | delta **−0.02 cm** |

Measured value from `_staging/w17_trunk_apply.json` (`post_size_cm: [366.1, 33.3, 34.9]`,
`pre_size_cm: [30510.2, 2775.3, 2904.3]`). Prediction matches the measurement to
0.02 cm, so the ~3.7 m log in the `:1415` comment is the value that ships.

**Fix — removed the duplicate rather than editing it**, so the explicit value governs:

1. `DEAD_TRUNK_SCALE = 100.0` deleted at (pre-edit) `:848`.
2. `"scale": DEAD_TRUNK_SCALE` removed from the trunk plan entry at (pre-edit) `:801`.

The trunk now falls through to `rec["scale"]` = `EXPLICIT_SCALE` = **1.2**, so both
branches of `:1541-1543` agree and no future edit to one can silently lose to the
other. A comment at `:848` records the defect and the measurement.

⚠ **`LAMP_SCALE` and the `100.0*jitter` conifers still beat `rec["scale"]`** and are
**NOT fixed** — out of scope for this brief, and flagged as an open item in the v2
comment block at `:100-107`.

---

## 5. Defect B2 — `dead_tree_trunk_02` axis

**Confirmed wrong, and the comment's own `UNVERIFIED` caveat is now discharged.**

The entry declared `axis="z"` with the rationale *"placed on the Z axis like a
standing trunk … Phase B must read the printed size_cm and, if it comes out long in
X, switch this entry to axis='x'."* The census answered it. From
`_staging/w13_park_census.json`, actor `AAA_Dead_02`, mesh `SM_Park_DeadTrunk2`:

```
aabb_min [669.6, 932.7, -161.9]   aabb_max [2669.5, 1454.0, 357.9]
bounds_extent [999.91, 260.64, 259.93]
=> aabb_span [1999.9, 521.3, 519.8] cm   — 20.0 m long in X, 5.2 m in Y and Z
```

Long in X, flat in Y and Z: a **fallen** trunk, not a standing one. `axis="z"`
was reading the 519.8 cm Z extent.

| | axis | scale | resulting X span | |
|---|---|---|---|---|
| before | `z` | 520.0 / 519.8 = **1.000** | 2000.7 cm | **20.0 m** |
| after | `x` | 520.0 / 1999.9 = **0.260** | 520.0 cm | **5.2 m** |

⛔ **This is the "~20 m bounding box" in the brief, and it is worse than a dead-code
issue — it is live in the shipped map.** The census shows at least two actors on
this mesh (`AAA_Dead_02`, `AAA_Dead_04_15`), while the correctly-axis'd sibling
`SM_Park_DeadLog` measures **365.9 cm**. So a 5.2 m log was sitting next to a 3.7 m
one at ~5.5× the intended length.

Changed `axis="z"` → `axis="x"` at `art_pass_park_v2.py:333-346` and rewrote `why`
to cite the measurement instead of an open question. ⛔ **Correcting this shrinks
two live actors in `L_ParkNight`; the ENGINE lane must re-run the v2 placement and
re-measure. I did not touch any `.uasset`/`.umap`.**

Also updated `:1110-1112`, whose text still told the reader `dead_tree_trunk_02` was
unmeasured, and `:94-107`, whose diagnosis cited the now-deleted `DEAD_TRUNK_SCALE`.

---

## 6. Verification performed

| Check | Result |
|---|---|
| `python -m py_compile` both files | **OK, exit 0** (re-run after every edit) |
| AST sweep, with substring control | 3 sites → 3 → 3; control equal at each stage |
| Fake-`unreal` harness incl. control | **PASS**, 3/3 order-invariant, control `False` |
| `DEAD_TRUNK_SCALE` orphan check | `loaded-but-unassigned: False` — no `NameError` risk |
| Scale arithmetic vs measurement | 366.12 predicted vs 366.1 measured, **−0.02 cm** |
| Engine source, 3 contract links | all three re-read, cited above |

No engine, no editor, no build, no PIE, no commit, no `git add`.

---

## 7. Unverified / open

1. ⛔ **The project-wide 101-site Rotator count (27 BUGGED) is `UNVERIFIED`.** Not
   re-measured. **24 other BUGGED sites are plausibly unfixed**, in files this lane
   does not own. This is the highest-value follow-up and it needs its own lane.
2. ⛔ **`PyGenUtil.py:1087-1096` (keyword acceptance) could not be read** — that file
   is not in this engine install (`Get-ChildItem -Recurse -Filter PyGenUtil.py` → 0
   hits). Keyword acceptance is instead established from `PyWrapperStruct.cpp:465`
   calling `ParseMethodParameters(InArgs, InKwds, …)`, which matches keywords by
   name. **Confidence high, but the cited file is absent and I did not confirm it.**
3. ⚠ **B2's corrected scale is not yet in the map.** Source-only; the ENGINE lane
   owns the `.umap` re-run and the re-measure.
4. ⚠ **`LAMP_SCALE` / conifer-jitter entries in v1 still override `rec["scale"]`** —
   the same mechanism as B1, different assets, untouched by design.
5. ⚠ **No runtime re-verification.** `py_compile` proves syntax only. Whether the
   corrected `dead_tree_trunk_02` looks right is a render-gate question (§4.1).