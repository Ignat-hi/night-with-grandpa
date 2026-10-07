# CS_02_Factory — the framing defect is a MEASUREMENT definition, not a camera path

**Lane:** read-only analysis, 2026-10-06. **Owner of this file only.**
No `Source/**`, no `Content/**`, no `_staging/**`, no `Config/**`, no existing Research file
was touched. No build, no editor, no UBT. Every number below was produced by re-running the
authoring script's own arithmetic **outside** the editor, in
`%TEMP%\opencode\cs02_rederive.py` and `%TEMP%\opencode\cs02_remedy.py`, transcribing
`author_cutscenes.py` function for function.

> **The headline, stated once.** The 25 failing samples are an **over-test**. The certification
> asks *"is EVERY point of the antagonist's authored walk inside the cone at EVERY frame"* — a
> 301 × 5 cross product. The asset only ever claims *"is the antagonist, at the position he
> occupies on that frame, inside the cone on that frame."* Those are different claims, and only
> the second one is a claim about a shot.
>
> **The shot's real worst off-axis is 5.08°, not 20.60°.** Real margin **+12.62°**, not −2.90°.
> **301/301 frames, zero failures.** The lens was not touched and must not be.

---

## 0. Reproduction and control — read this before believing anything below

Re-deriving `build_camera` → `_eval_camera` → `compose_framing` for all three shots reproduces
the shipped run's aggregates **exactly**. Three-for-three control, so the transcription is
faithful and the disagreements that follow are about the *definition*, not about my arithmetic:

| Shot | x-product, shipped claim | log (`w11b_cut_run_copy.log`) | verdict |
|---|---|---|---|
| `CS_01_Gate` | 1084/1084, worst **3.44°** @f269, margin +14.26° | `:3847`, `:3850` — identical | ✅ MATCH |
| `CS_02_Factory` | 1480/1505, worst **20.60°** @f299, margin **−2.90°** | `:3874`, `:3877`, `:3901` — identical | ✅ MATCH |
| `CS_03_Dawn` | 4965/4965, worst **12.11°** @f0, margin +5.59° | `:3907`, `:3910` — identical | ✅ MATCH |

Secondary control, and this one is **independent of my code entirely**:
`_staging/w5_framing_verdict.txt` measured the `CS_02_Factory` camera against the *real* AI in a
real PIE night, 27 cine frames, and reports:

```
t= 24.22  off-axis   6.48 deg  dist  10.6 m  cam( -3840, 4149, 172)  threat( -4876, 4379, 103)
==> COMPOSED : 27/27 frames, worst off-axis 6.48 deg
```

I reproduced that **analytically from the shipped `f299` camera key to 0.01°** — horizontal
+6.39°, vertical −1.18°, 3-D off-axis **6.48°**. The off-axis angle does not depend on the lens, so
this number is directly comparable to 20.60°.

**Two independent instruments, neither built from my transcription, both say the same thing:
6.48° and 5.08°. Neither says 20.60°.**

---

## 1. Per-frame ground truth for the 25 failing samples

**⛔ No receipt on disk carries it.** The certification prints aggregates plus four key rows
(`w11b_cut_run_copy.log:3799-3832`, `:3874-3898`) — never a per-frame list. `_staging/w8_cs03_presence.json`
has a `per_frame` array but it is `CS_03_Dawn`'s render-presence instrument (blob pixels from
PNGs), not this. So **the indices had to be re-derived**, and are:

| | |
|---|---|
| **Failing frames** | **f276 … f300 inclusive — 25 frames, contiguous, no gaps** |
| **Sole culprit** | `subject_path[0]` = **`(-5600.0, 5600.0, 102.7)`** — the antagonist's **f0 ENTRY** position |
| Horizontal axis | 1480/1505, worst **20.60°** @f299 |
| Vertical axis | **1505/1505**, worst 0.80° — never the problem |
| Frames where the yaw error alone exceeds 17.7° | **0** |
| Minimum camera→subject distance, all 301 frames | **1564.95 cm** (15.65 m) @f258 |

Two consequences, and the second one kills the standing diagnosis:

1. **Every one of the 25 failures is the same position.** Not a band of frames where the camera
   loses him — one static waypoint, tested against the tail of the cut.
2. **⛔ The camera path does not come near him.** The WARN at `w11b_cut_run_copy.log:3901` says
   *"this means the camera PATH crosses him or passes through geometry."* Measured: the closest
   the lens ever gets is **15.65 m**, and it never closes. The first of that sentence's two
   alternatives is refuted by the same run that emitted it.

⛔ **Off-by-one, minor and separate.** `total = int(cs["end_frame"])` at `author_cutscenes.py:966`
is 300, and `range(total + 1)` at `:986` sweeps **301** frames for what the log calls
*"300 frames (10.0 s)"* (`:3940`). `f300` is one frame past the sequence and duplicates `f299`'s
pose through the clamp at `_eval_camera:916`. It is one of the 25. Not the defect; noted so the
next reader is not surprised by it.

### The frame the report blames is a position from a different moment

`w11b_cut_run_copy.log:3880` names the worst case as `(-5600,5600,102)` and `:3874` puts it at
**f299**. At f299 the antagonist's authored position is **`(-5319, 4656, 103)`** (`:3820`). The
certification is measuring the camera at the end of the shot against where he was standing in the
first frame. That single mismatch is the entire −2.90°.

---

## 2. H-A vs H-B — the measurement that separates them, and what it returns

The brief asks me to separate two hypotheses and **not** pick one. I can separate them cleanly,
and I have to report that **both are refuted**, because a third thing is present that neither
names. Stating the discriminator first, since it is the deliverable:

> **The discriminator is one line: compare the camera pose at frame *f* against
> `_path_at(subject_path, f/30)` — the position actually occupied at that frame — instead of
> against the whole point set.** One number per frame, not 301 × 5.
>
> - **H-A** (pan does not track the subject's authored position) predicts the discriminator is
>   **large everywhere**, including at the camera's own key frames.
> - **H-B** (two time bases / two easings) predicts it is **near zero at the key frames** and
>   grows only *between* them.
>
> So: measure the discriminator at a key frame, and again mid-segment. That is the whole test.

### What it returns

| measurement | value | reading |
|---|---|---|
| Discriminator at the camera's key frames (f0, f120, f210, f299) | **exactly 0.0000°** | **H-A dead.** The pan hits the subject's authored bearing to the printed precision at every key. |
| Discriminator mid-segment, worst (f258) | **5.0802°** | residual only |
| Worst frame-wise off-axis (subject at its own frame) | **5.0762°** @f258 | |
| Frame-wise pass count | **301 / 301**, **0 failures** | |
| Frame-wise margin | **+12.62°** | |

- **⛔ H-A is refuted.** The camera yaw is derived by `_look_at` from the subject's own path
  sample at that key (`author_cutscenes.py:884-885`), so at every key it points at him *exactly*.
  There is no path/position mismatch to find. H-A would also require the lens to pass through him,
  and it never comes within 15.65 m.
- **⛔ H-B is refuted as stated.** The two share one time base and one easing — see §3 — so there
  is no drift to explain. But a **small, real, and different** residual does exist and I am not
  going to let H-B's refutation bury it:

### The residual that IS real: pan overshoot past the stop

| f | camera yaw | bearing to subject-at-f | yaw error | subject |
|---|---|---|---|---|
| 210 | 150.069 | 150.069 | **0.000** | (−5310, 4995) |
| 252 | 155.273 | 159.623 | +4.350 | (−5318, 4656) |
| 258 | 156.017 | 161.097 | **+5.080** | (−5319, 4656) ← peak |
| 290 | 159.982 | 161.097 | +1.115 | (−5319, 4656) |
| 299 | 161.097 | 161.097 | **0.000** | (−5319, 4656) |

The camera's **yaw** is interpolated **linearly** between keys (`_eval_camera:924`) while the
subject's **position** follows a piecewise-linear path whose derivative is discontinuous. The
subject **stops dead at t = 8.60 s = f258** (`author_cutscenes.py:377`) and holds to t = 11.00 s
(`:378`); the camera keeps ramping 11° of yaw across f210→f299. So it **runs ~5° past him after
his stop and comes back** — the opposite of H-A's "loses him", and it peaks at *exactly* the frame
he stops.

**This costs 5.08° against a 17.7° cone.** It is real, it is worth fixing, and **it is not the
reported defect.** It does not produce the 25 failures and it does not produce the −2.90°.

---

## 3. The two authoring functions

⛔ **There is only one. That is the finding.**

| role | function | `file:line` |
|---|---|---|
| **Camera pan** — position, and yaw/pitch **derived** | `build_camera(cs)` | **`_staging/build/author_cutscenes.py:869`** — aim sampled at **`:884`**, `_look_at` at **`:885`**, 7-tuple emitted at **`:894`** |
| …which writes it to the asset | `key_camera_transform(seq, binding, cs, …)` | **`author_cutscenes.py:2656`**, keys written at **`:2790-2800`** |
| …interpolating it offline | `_eval_camera(cam7, frame)` | **`author_cutscenes.py:899`** — location `_lerp3` at **`:923`**, **euler lerp at `:924`** |
| **Antagonist's transform** | ⛔ **NONE EXISTS** | — |
| …his path is a **data table**, not a function | `CS_02_Factory["subject_path"]` | **`author_cutscenes.py:373-380`** |
| …sampled by | `_path_at(path, t)` | **`author_cutscenes.py:844`** |
| …consumed at | `build_camera:884` (aim) and `compose_framing:929` / `sweep:976` (the test subject) | |
| CS_02 camera key list | `CS_02_Factory["camera"]` | **`author_cutscenes.py:396-405`** (`end_frame=300` at `:365`) |

**Why there is no second function:** the sequence's only binding is a `CineCameraActor`.
`add_camera_binding` (`:2429`) is the sole binding-creating call, `_purge_camera_bindings` (`:2360`)
removes only camera bindings, and `add_camera` (`:2161`) attaches exactly one binding. **The
antagonist is never authored as a transform anywhere.** He exists only as a table the offline
checker reads. So there is nothing for his authored transform to drift *from* — H-B has no second
term to compare against.

### Time base and easing — shared, except for the one that matters

| | time base | easing |
|---|---|---|
| Camera **aim** | `frame / DISPLAY_RATE` → seconds (`:884`) | `_path_at` piecewise-**linear** |
| Subject **position** | `frame / DISPLAY_RATE` → seconds (`:986-987` via `_path_at`) | same piecewise-linear |
| Camera **location** | frame-space `_lerp3` over 4 keys (`:923`) | **linear — a different curve, and it never reads `subject_path`** |

So the **aim and the subject share one time base and one easing**; the **camera's own dolly does
not**. And the yaw-lag residual in §2 is born exactly there: the *aim* is keyed off the subject's
curve, but the *interpolated yaw* is a straight line between two aim samples, while the subject's
path is a polyline with a corner at f258.

### Two stale claims in the file, corrected — engine source is present

⛔ The brief warned me about `author_cutscenes.py:715`. It is worse than that — **the file
contradicts itself**, and the false half is still live in a docstring.

- **`:715-718` is FALSE.** *"The engine source tree is absent from this machine."* It is present:
  `C:\Users\Ignat\UE5.8\UE_5.8` — and the same file says so at **`:20`**, **`:744`** and **`:1905`**.
- **`:905-906` repeats the same falsehood** to excuse an `UNVERIFIED` hedge in `_eval_camera`.

**And that hedge is now closable, which matters because `_eval_camera` is the model this whole
report rests on.** I settled it from source:

```
MovieScene3DTransformSection.cpp:422        , bUseQuaternionInterpolation(false)   <- ctor default
MovieScene3DTransformSection.cpp:540-551    quaternion channels used ONLY if that flag is true
MovieSceneQuaternionInterpolationRotationSystem.cpp:128-132   the FQuat::Slerp path
author_cutscenes.py                         never calls SetUseQuaternionInterpolation
```

The section's ctor default is `false`, so the keys this script writes on `Rotation.X/Y/Z` go to
the **plain euler channels** and are evaluated linearly. **Linear-euler is what `_eval_camera`
models, so the model is exact and `:905-906`'s hedge is wrong to be uncertain.** No file is
changed by me — the claim is recorded here for the owner.

---

## 4. Fix spec

⛔ **Do not widen the lens.** `SHOT_FALF_FOV_H` at `author_cutscenes.py:737`, `SHOT_FOV_H_COMPONENT`
at `:790`, `_author_camera_lens` at `:2285` — untouched. Widening is the mask; it hides a metric
defect, and §5 shows it would hide it by making the *number* pass while the shot got worse.
⛔ `CS_01_Gate` and `CS_03_Dawn` assets, vantages, aims and keys are untouched.

### FIX 1 — the defect: the `path` claim is a cross product

**Change.** In `compose_framing` / `sweep` (`author_cutscenes.py:976-1022`, returned at `:1031`,
gated at `:1747-1758`), stop asking *"is every point of `subject_path` in cone at every frame"* for
the `path` claim. Ask *"is the antagonist, at `_path_at(subject_path, frame/DISPLAY_RATE)`, in cone
at this frame."*

**Recommended shape — additive, not a rewrite.** `sweep()` is shared by all three shots, so editing
its definition **moves `CS_01_Gate`'s printed figure too** (3.44° → 1.98°). To honour "do not touch
`CS_01_Gate` / `CS_03_Dawn`" literally, **add a third claim beside `path` and `envelope`**, leave
`path` printed exactly as it is, and make the FAIL/WARN gate at `:1747` read the new framewise
count. Nothing about any other shot's asset changes; their numbers stay byte-identical on screen.

**Why this is the fix and not a re-label.** The `envelope` claim keeps the cross product, because
there the question genuinely *is* "does this fixed frame contain every route he has ever taken" —
he is an AI, no key can promise it, and the file already treats a miss there as a NOTE
(`:938-944`). The `path` claim has no such excuse: the path *is* a time series, so comparing all
of its samples against all frames tests configurations that never occur.

**Acceptance criterion — all measured, all reproducible from the shipped script:**

1. `CS_02_Factory` framewise claim prints **`301 / 301`, worst ≤ 5.10°, margin ≥ +12.60°**.
2. The FAIL/WARN at `:1747` no longer fires for `CS_02_Factory`; the run's framing failure count
   drops by one and `author_cutscenes.py` exits **0** on the framing stage.
3. **No regression:** `CS_01_Gate` still reports `1084/1084` and `CS_03_Dawn` still `4965/4965`
   **on the unchanged `path` claim** (their framewise figures, for the record, would be
   `271/271` @1.98° and `331/331` @12.11° — CS_03's is *identical*, because its `aim_locked`
   holds yaw spread at 0.00°, which is the cleanest possible proof that the two claims can only
   diverge when the camera actually pans).
4. **Load-bearing, not decorative** — the project's own bar (AGENTS.md §4.1, "a passing assertion
   is a claim about a field"): revert the change and the run must go red again with **exactly**
   `CS_02_Factory` and **no other test moving**.
5. ⛔ **Then render.** §4.1 of the project rules: geometry is a claim about arithmetic, the PNG is
   the only claim about the screen. A fresh PIE capture of `L_FactoryNight` / `CS_02_Factory` at
   the authored lens, eyes on it, before this is called done. **Not performed by this lane.**

### FIX 2 — optional, separate, and only *after* Fix 1: kill the 5.08° pan overshoot

**Change.** Add one camera key at **f258**, the antagonist's measured stop, to
`CS_02_Factory["camera"]` (`author_cutscenes.py:396-405`) — same position as f210, and
`build_camera:884-885` re-derives the yaw from the held path sample, so the key pins the pan at
161.097° exactly while he is stopped.

**Measured effect:** framewise worst **0.25°** @f169 (from 5.08°), margin **+17.45°** (from +12.62°),
still 301/301.

⛔ **Two warnings, both measured, not predicted.**

- **This makes the *old* x-product metric worse: 1450/1505, i.e. 55 failures instead of 25.**
  That is not a regression, it is the proof that the x-product metric does not measure shot
  quality — a change that improves the real shot 20× makes the broken gate fail *more*. **Fix 1
  must land first or this will read as a regression.**
- **Re-running the script is mandatory.** Editing the `.py` without re-running leaves file and
  asset disagreeing, which is strictly worse than leaving both as they are — the refusal the W11
  lane recorded for the same reason.

⛔ **The CS_03 warning does not transfer.** `author_cutscenes.py:587-591` records that on
`CS_03_Dawn` *"each added key made the realised number worse, because the pan chases a path the AI
does not walk."* `CS_02`'s path is **measured** (29 real cine frames, `:369-372`) and f258 is a
**measured** stop, so adding a key there is sound where it was not on `CS_03`. Do not generalise
the caution; do not generalise the remedy either without re-measuring.

### ⛔ REFUSED — and this is the trap the fix must avoid

**Do not apply `aim_locked` to `CS_02_Factory`.** The `CS_03_Dawn` remedy (`:573`, handled at
`:879`) aimed at the arc bisector is the obvious "just do what worked on 03" move, and measured:

| remedy | x-product (old gate) | framewise (real shot) |
|---|---|---|
| shipped | 1480/1505 — **fails** | 301/301 @ **5.08°** |
| **FIX 2** (key at f258) | 1450/1505 — **fails harder** | 301/301 @ **0.25°** ✅ |
| ⛔ **`aim_locked` bisector** | **1505/1505 — PASSES** ✅ | 301/301 @ **10.25°** — **41× worse than FIX 2** |

**`aim_locked` makes the broken metric report a clean pass while making the actual shot worse.**
That is the single most dangerous cell in this report: if Fix 1 is not landed first, the project
can green the gate by degrading the shot. Record it, do not do it.

---

## 5. What this lane did NOT establish

| # | Item | Status |
|---|---|---|
| 1 | **Any render.** No PIE capture, no PNG, no eye count. Fixes 1 and 2 are certified **offline only**. Per §4.1 the render is the only claim about the screen. | **`UNVERIFIED`** |
| 2 | **Persistence in the asset.** I did not open `Content/GrandpaNight/Cutscenes/CS_02_Factory.uasset` (forbidden this lane). The camera key *values* are verified — the run prints them back at `:3811-3820` and my derivation matches to 4 dp — but that the `.uasset` on disk currently carries them is taken from the run log, not re-read. | **`UNVERIFIED`** |
| 3 | **`add_key`'s third argument.** `author_cutscenes.py:2796` calls `ch.add_key(fnum, val, 0.0, unit)`. `UMovieSceneScriptingDoubleChannel` has **zero hits** anywhere in the installed `Engine\Source`, so the meaning of that `0.0` cannot be derived here. Not load-bearing for any conclusion above. | **`UNVERIFIED`** |
| 4 | **The lens.** Treated as settled per the brief and **not re-litigated**. I only confirmed it does not change: `CameraComponent.h:37` "The horizontal field of view (in degrees)" and `:43` `ClampMax = "360.0"`, both read this session. The off-axis angles are lens-independent. | confirmed, not re-derived |
| 5 | **`w5_framing_verdict.txt` was taken at the 37.5 default lens** and against a real AI route, not the authored path. Its 27 frames are not a per-frame comparison with my 301 offline frames — they are an independent bound on the same quantity, and I used them only as such. | scope noted |
| 6 | **Exhaustiveness of the receipt search.** I searched `_staging/` and `Research/` for the certification aggregates and per-frame structures and found aggregate-level output only. I did not enumerate every file in `_staging/`, so "no per-frame CS_02 receipt exists" is a strong negative, not an exhaustive proof. | **strong negative** |
| 7 | **Whether `f276…f300` are the frames the gate has ever actually reported.** They are the frames **my faithful re-derivation** fails, and the re-derivation reproduces every printed aggregate exactly — but no artifact on disk lists them, because the shipped code does not print them. | **re-derived, aggregate-validated** |
| 8 | **The `CS_01_Gate` figure would move** from 3.44° to 1.98° under a non-additive Fix 1. That is why Fix 1 is specified additively. If the owner prefers the rewrite, `CS_01_Gate`'s number changes and its asset does not. | decision for the owner |

---

## 6. One-line summary

`CS_02_Factory` does not have a camera-path defect. It has a **certification that tests 301 × 5
frame/position pairs instead of 301 real ones**, and all 25 failures are the antagonist's **f0
entry waypoint** measured against the **f299** camera. The real worst off-axis is **5.08°** at
**f258** — a 5° pan overshoot past his measured stop, well inside the 17.7° cone, which is a
genuine but separate improvement. Fix the metric; do not touch the lens; do not apply
`aim_locked`.
