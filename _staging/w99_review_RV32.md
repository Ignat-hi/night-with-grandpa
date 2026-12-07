# w99 — RV32 review: tooling, audio generators, config, build targets

**Lane:** RV32 (read-only). **Date:** 2026-12-06. **Repo:** `E:\GNight`.
**Scope:** `.buildfix/*.ps1` · `.tools/audio/*.py` · `Art/WIP/*.py` · root `*.py` ·
`Config/*.ini` · `Source/*.Target.cs` · `Source/GrandpaNight/GrandpaNight.Build.cs` ·
`NightWithGrandpa.uproject`.
**Method:** every assigned file read in full. Every engine claim re-read from the live
UE 5.9 tree at `E:\fortnite\UE_5.9` (`Engine/Build/Build.version` = 5.9.0, CL 60738873),
not from memory or from 5.8-era notes. No builds, no editor, no test runs, no script
executions; every command bounded. No web tool was needed — for this review the 5.9
source on disk is the primary source.

**Read-only confirmed:** the only file written by this lane is this report.

**Ground truth honoured:** the `[/Script/NavigationSystem.NavigationSystemV1]`
`SupportedAgents` authoring (44 / 196) and `bForceRebuildOnLoad=True` are intentional
and are **not** reported as defects. Clang LSP diagnostics were not used.

---

## 0. The dead-engine-path check (the brief's explicit question)

**Answer, assigned surfaces:** no script and no config *value* still calls the old engine.
Every build script invokes `E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat`
(`.buildfix\build-msvc.ps1:5`, `.buildfix\build-msvc-shipping.ps1:16`,
`.buildfix\build-clang.ps1:5`). The `.uproject` reads `"EngineAssociation": "5.9"`.
`.tools/audio/*.py` and `Art/WIP/*.py` contain no engine path at all.

**Two Config header comments still carry the dead path** — `DefaultDeviceProfiles.ini:5`
and `DefaultScalability.ini:5` (`C:\Users\Ignat\UE5.8\UE_5.8`). Reported as **M-8**.

**Outside the assigned surface, five staging generators still point at the dead root**
in *executable constants*, not comments — listed as **R-1 … R-5** at the end. These are
the files the retarget missed if `_staging/` was in scope for the 22-file migration. The
grep that found them was head-limited, so the list is not claimed exhaustive.

---

## 1. High

### H-1 — Three shipped layers are digital silence: `peak_gain=0.0` zeroes the whole filter

`E:\GNight\.tools\audio\sfx2_gen.py:480`, `:494`, `:888`

**Defect.** `eq_shape()` fills the entire transfer function with `peak_gain`
(`:138` — `H = np.full(len(f), float(peak_gain))`), and `cshape()` multiplies the
spectrum by it (`:155-158`). Passing `peak_gain=0.0` therefore returns an all-zero
signal, not an attenuated one. Three call sites pass exactly that:

- `:480` — `plosh()`: `nz = cshape(r.standard_normal(n), peak_gain=0.0)`. The water-entry
  "bloop" layer is silent, so `plosh()` returns zeros.
- `:494` — `squelch()`: `nz = G.tv_bp(cshape(r.standard_normal(n), peak_gain=0.0), ...)`.
  The docstring at `:487-490` calls this "the single most identifiable thing about
  walking through a puddle". It is silent.
- `:888` — `carousel_horse_creak()`: `nz = G.tv_bp(cshape(..., peak_gain=0.0), fc, fc*15.0)`.
  The comment above the stages describes this as the box/body resonance that carries the
  pitch. It is silent.

**Evidence that this is a bug, not an intent.** `eq_shape` is the only filter in the
chain; with no `bands`/`lps`/`hps` it is flat at `peak_gain`, so `peak_gain=0.0` is not
"dark" or "narrow", it is zero everywhere. A layer meant to be quiet would be scaled
afterwards; zeroing the filter input cannot be recovered downstream (`tv_bp` of zeros is
zeros).

**Fix.** Drop the argument at all three sites so the default `peak_gain=1.0` applies
(`:136`), then set the intended level on the layer after filtering. If a pre-attenuation
was wanted, pass a linear value (`10 ** (db / 20)`), never `0.0`. Re-run `sfx2_gen.py`
and confirm the three files are no longer byte-identical to the current silent output
(`Wave_Plosh`, the puddle footstep layer, `Carousel_HorseCreak`).

### H-2 — `carousel_stop` multiplies its dB targets as linear gains; the gear train is ~15 dB louder than the brake it is documented to sit under

`E:\GNight\.tools\audio\sfx2_gen.py:801-807`

**Defect.** The gear-train loop passes the dB constant into `at_rms()` *and* multiplies
the result by the same constant:

```python
for mul, g in ((7.0, -30.0), (2.995, -34.0), (13.0, -40.0)):
    ...
    y += g * at_rms(tone * (1.0 - np.exp(-t / 0.02)), g)
```

`at_rms(x, -30.0)` returns a signal at −30 dBFS RMS = 0.0316, and then `g = -30.0`
multiplies it: RMS = 0.948. The three layers land at **0.948 / 0.680 / 0.400 RMS**,
while the brake grab — the line the comment at `:791-793` calls "deliberately the
loudest event in the file" — is authored at `-14.0` (`:794-797`), i.e. RMS 0.200.

**Evidence.** The arithmetic is exact: 10^(−30/20) × 30 = 0.948; 10^(−34/20) × 34 =
0.680; 10^(−40/20) × 40 = 0.400. So the gear train is +13.5…+15.5 dB above the brake,
inverting the stated mix, and the pre-normalisation sum grossly overshoots full scale
before `save()` rescales it — which further squashes the brake relative to the gears.

**Fix.** Remove the leading factor: `y += at_rms(tone * (1.0 - np.exp(-t / 0.02)), g)`.
(For the record, the sign flip from a negative gain is inaudible on a mono file, but the
magnitude is the defect.) Regenerate and check the RMS relationship brake > gears.

---

## 2. Medium

### M-1 — `carousel_spinup` crossfades onto the running loop's *head*, so the join rewinds 0.35 s

`E:\GNight\.tools\audio\sfx2_gen.py:769-773` (note repeated at `:1493`)

**Defect.** `ref = carousel_running(...)[:xf]` takes the **first** 0.35 s of the running
loop, and the blend weight reaches 1.0 at the last sample, so the one-shot's final sample
equals `running[0.35 s]`. `Carousel_Running` is a loop (`:1494`), so playback then
restarts at `running[0]`: the join jumps **backwards 0.35 s**.

**Evidence.** The loop is authored seamless, so the only join that is continuous is from
its *last* sample into its first. The current code does the opposite. Nothing implements
an entry offset for the loop (the engine starts a sound at its beginning). The comment
"the last 0.35 s is pulled onto the running loop's head" describes the intent, not a
working join.

**Fix.** `ref = carousel_running(dur=RUN_LOOP, seed="Carousel_Running", rev_hz=rev_hz)[-xf:]`.
Then the one-shot's last sample is the loop's last sample and the loop's own seam carries
the transition. If an entry offset is genuinely intended, it must be applied where the loop
is played, and that must be written down.

### M-2 — `breath_loop` cuts each segment at ~25–28 % of peak into a −47 dBFS floor: a ~17 dB single-sample step twice per cycle

`E:\GNight\.tools\audio\sfx2_gen.py:1050-1081`

**Defect.** The inhale envelope at its last sample is
`(1−e^{−0.995/0.30})·e^{−((0.995−0.62)/0.34)²}` = 0.286 of peak (`:1060`), and the
exhale at its last sample is `(1−e^{−0.995/0.24})·e^{−0.995/0.72}` = 0.247 (`:1065`).
Neither segment is tapered to the floor. The next sample belongs to a pause that carries
only the floor layer, authored at `flow_floor_db` = −47 dBFS (`:1047-1048`, added across
the whole cycle at `:1081`). The step is therefore ≈0.031 RMS → ≈0.0045 RMS, about
**17 dB in one sample**, twice per cycle — 2 Hz in `Player_Breath_Idle` (`:1511`,
2 cycles of 1.0 s). The comment at `:1072-1081` records that this exact class ("a hole
every 2 seconds, forever") was the defect being fixed; the floor fixes the silence but
not the discontinuity at the segment edges.

**Fix.** Taper the last ~5–10 ms of `inh` and `exh` to zero with a raised cosine before
adding them (`:1067-1071`), so the floor is the only signal at each boundary. Assert it
the way the loop tests already measure seams: max |x[n]−x[n−1]| inside the file should
not exceed the floor's own sample-to-sample variation.

### M-3 — `paint_eyes_v44.py` mask uses a different lid curve than the polygon it claims to copy

`E:\GNight\Art\WIP\paint_eyes_v44.py:339-342` (claim at `:321`)

**Defect.** The polygon is built from a quadratic Bezier (`:57-58`):
`x = a(2t−1)`, `y_up = −4·b_up·t(1−t)`, which with `u = x/a` is exactly
`y_up = −b_up(1−u²)`. The mask instead computes

```python
tu = np.sqrt(np.clip((u + 1.0) * 0.5, 0.0, 1.0))     # = sqrt(t), not t
y_up = -2.0 * (e["b_up"] / e["a"]) * tu * (1.0 - tu)
```

With `s = sqrt(t)`, mask/true = `2s(1−s) / 4t(1−t) = 1 / (2s(1+s))` — **0.414 at the
apex** (`u=0`) and **0.25 at the canthi** (`u→1`). The mask aperture is therefore 2.4×
*shorter* than the painted lid at the centre. The comment at `:321` — "Built from the
SAME almond polygon -> silhouette and aperture can never drift" — is false; they differ
by construction.

**Fix (eyes-gated, because it changes the painted aperture).** Use the Bezier exactly:

```python
tu = np.clip((u + 1.0) * 0.5, 0.0, 1.0)
tl = np.clip((1.0 - u) * 0.5, 0.0, 1.0)
y_up = -4.0 * (e["b_up"] / e["a"]) * tu * (1.0 - tu)
y_dn =  4.0 * (e["b_dn"] / e["a"]) * tl * (1.0 - tl)
```

If the inset was deliberate (a mask smaller than the paint), say so at `:321` and by how
much; as written the comment forbids exactly what the code does. Either way the render
must go back through the eyes gate.

### M-4 — `paint_mouth.py` overwrites its own clean backup on a re-run

`E:\GNight\Art\WIP\paint_mouth.py:6-8`, `:17`

**Defect.** The script copies `SRC` to `BAK` unconditionally at startup, then paints
`SRC` in place. On the first run the backup is the clean face; on any re-run the backup
becomes the *already painted* face. `paint_mouth_v2.py` / `v3.py` read `BAK` as their
source, so after one v1 re-run they paint on top of a painted mouth — the exact
double-paint the backup exists to prevent. v1 is also superseded by v3.

**Fix.** Make the backup create-only: `if not BAK.exists(): shutil.copyfile(SRC, BAK)`,
and refuse to run if `SRC`'s hash differs from `BAK`'s (i.e. `SRC` is already painted).
Cleaner: retire `paint_mouth.py` and keep v3, which the pipeline actually uses.

### M-5 — `audit_audio.py` format check is inverted

`E:\GNight\.tools\audio\audit_audio.py:239-243` (constants at `:48-49`)

**Defect.** The note fires when the file **is** `WAVE_FORMAT_EXTENSIBLE` and then asserts
"real header audioFormat=1 plain PCM" — the opposite of what it just measured. Because
`evaluate()` returns `not any(n.startswith("CONTRADICTS"))` (`:254`), a genuinely
EXTENSIBLE voice file is marked FAIL, and a plain-PCM file (the condition plan §1.12 is
supposed to be checked against) is never flagged.

**Fix.** Flip the condition to `rec.get("audio_format_raw") == WAVE_FORMAT_PCM`, keeping
the message. Add one line to the selftest fixtures: an EXTENSIBLE header must PASS the
format item and a PCM header must fail it, so the direction is pinned.

### M-6 — `DefaultEngine.ini:6-8` is a packaging section that is never read, and it disagrees with the real one

`E:\GNight\Config\DefaultEngine.ini:6-8`

**Defect.** `UProjectPackagingSettings` is declared `config=Game`
(`E:\fortnite\UE_5.9\Engine\Source\Developer\DeveloperToolSettings\Classes\Settings\ProjectPackagingSettings.h:178`
— `UCLASS(MinimalAPI, config=Game, defaultconfig)`), so its keys are read from
`DefaultGame.ini`. The real section is `DefaultGame.ini:8-10` (`bGenerateChunks`,
`FullRebuild`). The block in `DefaultEngine.ini` sets `BuildConfiguration=PPBC_Development`
and `UsePakFile=True` and is inert. The project already documents this at
`DefaultGame.ini:21-25` ("its two keys there are inert"), which makes the live block a
contradiction of its own repository.

**Fix.** Delete `DefaultEngine.ini:6-8`. If `PPBC_Development` / `UsePakFile` are meant
to apply, move them into the `DefaultGame.ini:8` section; do not leave two sections that
read as one setting.

### M-7 — The navmesh note contains one false claim and two dead 5.8 pointers

`E:\GNight\Config\DefaultEngine.ini:814-815`, `:818`, `:820-823`

**Defect 1 (false).** `:814-815` says "`PreferredNavData` is likewise not a field of
FNavDataConfig; the class field is `NavDataClass`." **`PreferredNavData` is a field**:
`FSoftClassPath PreferredNavData;` at
`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\AI\Navigation\NavigationTypes.h:468`
(`UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=MovementProperties, meta=(MetaClass="/Script/NavigationSystem.NavigationData"))`).
The file's own agent entry sets it at `:930` alongside `NavDataClass`, which is legal
because the class has both.

**Defect 2 (dead pointers).** `:818` cites `RecastNavMesh.cpp:1420-1421`; in 5.9 the
assignments are at `:1921-1922` inside `void ARecastNavMesh::SetConfig(const FNavDataConfig& Src)`
at `:1906`. `:820-823` cites `RecastNavMesh.cpp:4246`; the quoted warning is at
`:4782` of the same 5.9 file.

**Why this matters.** The argument the block makes is *correct* — the fix does belong in
`NavigationSystemV1`, and `SetConfig` does overwrite instances. But an implementer who
opens `:1420-1421` or `:4246` finds nothing, concludes the note is stale, and may revert
the working authoring. A wrong pointer is worse than no pointer.

**Fix.** Replace the parenthetical with: "`PreferredNavData` IS a field of `FNavDataConfig`
(`NavigationTypes.h:468`); the class also has `NavDataClass`." Update the two pointers to
`RecastNavMesh.cpp:1906` / `:1921-1922` and `:4782`.

### M-8 — Two Config headers still name the deleted engine tree

`E:\GNight\Config\DefaultDeviceProfiles.ini:5`, `E:\GNight\Config\DefaultScalability.ini:5`

**Defect.** Both headers read `;  Engine:  UE 5.8  (C:\Users\Ignat\UE5.8\UE_5.8)`. That
tree no longer exists; the project is mid-migration on 5.9 at `E:\fortnite\UE_5.9`.
This is the only hit for the brief's dead-path check inside the assigned surfaces.

**Fix.** `;  Engine:  UE 5.9  (E:\fortnite\UE_5.9)` in both files. (The companion prose
mentions of "UE 5.8" inside the body are historical verification notes and are not
defects by themselves — except where they claim a live fact, see L-18.)

---

## 3. Low

### L-1 — True-peak notes and ceiling value are wrong, though the ceiling itself *is* enforced

`E:\GNight\.tools\audio\sfx2_gen.py:1481-1485`, `:1503-1505`, `:1511-1513`, `:380`

**Defect (documentation only).** `save()` applies `tp_ceiling_trim()` unconditionally
(`:367`), which measures `V.true_peak_dbtp` and trims to `TP_CEILING = -5.0` (`:218-226`,
`:85`) — so the −5 dBTP ceiling is real. But:

- `:1483` says "trimmed to TP_CEILING = **-1.5** dBTP"; the constant is −5.0.
- `:1503-1505` and `:1511-1513` say "normalised on TRUE peak", but those `save()` calls
  do not pass `tp_mode="truepeak"`, so `:364` takes the sample-peak branch. All 19
  records in `.tools\audio\sfx2_results.json` say `"tp_mode": "peak"` (19 occurrences).

**Fix.** Correct `:1483` to −5.0, and either pass `tp_mode="truepeak"` on the two
broadband files (which is what the notes claim) or change the notes to "normalised on
sample peak, true-peak ceiling −5.0 dBTP".

### L-2 — The generator/verifier "cross-check" compares the verifier to itself

`E:\GNight\.tools\audio\sfx2_gen.py:1550-1570`

**Defect.** `save()` records `r[k]` from `V.analyse()` on the file it just wrote
(`:376-382`), and `cross_check_generators()` re-measures the same file with the same `V`
functions (`:1557-1561`) and compares. Both sides are `V`. The docstring's claim — "the
generator and the verifier are different code … two independent implementations" — is
false; the check can catch a stale file, never a meter bug. Note `_staging\audio\gen_audio.py`
does define its own `true_peak_dbtp` at `:67`, so an actually independent check is
available.

**Fix.** Measure the recorded side with `G`'s functions (or inline numpy) and the disk
side with `V`, or delete the "independent implementations" wording and keep it as a
read-back check.

### L-3 — Ratchet hits decelerate although the note says "accelerating"

`E:\GNight\.tools\audio\sfx2_gen.py:722-723` (note at `:1491-1492`)

`at = t_click * (k ** 1.25) * 0.55` grows with `k`, so successive hit intervals get
longer (≈0.019 s → 0.040 s) and all 11 hits land inside ~0.34 s. The note says
"ratchet x11 accelerating". Fix: use `k ** 0.8` (or subtract a term) if acceleration is
intended, or change the note. This is a design-intent mismatch, not a crash.

### L-4 — The "beats against the motor" detune is rounded away

`E:\GNight\.tools\audio\sfx2_gen.py:1357`

`f_buzz = loop_hz(f_mot * 12.5 + 0.5 / dur, dur)` adds half a cycle to a value that
`loop_hz` snaps to integer cycles; 15000.5 cycles rounds back to 15000 (banker's
rounding), so the intended beat does not exist. Fix: express the beat as a separate AM
term at the beat rate, which is what a beat physically is, rather than as a non-integer
cycle count that the loop guard erases.

### L-5 — `droplet()`'s first parameter is never used

`E:\GNight\.tools\audio\sfx2_gen.py:505`

`def droplet(n_or_dur, f, r, dur=0.05, level=1.0, q=9.0)` — the body sizes itself from
`dur` (`:508`), and every call site passes `n`. Fix: remove `n_or_dur` (or rename to `_`
if the signature must stay call-compatible) and update the call sites.

### L-6 — Stale engine tag in the generator docstring

`E:\GNight\.tools\audio\sfx2_gen.py:4` — `(UE 5.8.3)`. Fix: `(UE 5.9)`. This is prose,
not a path, but it is the kind of tag that gets quoted as current.

### L-7 — `true_peak_dbtp` doubles the Nyquist bin when zero-padding

`E:\GNight\.tools\audio\sfx2_verify.py:154-175`

`Yh[: X.size] = X` copies the source's Nyquist bin into what is an ordinary interior bin
of the longer transform. An rfft Nyquist bin is self-conjugate in the short transform; in
the long one it gains a conjugate partner, so its contribution doubles (worst case
+6.02 dB on a pure Fs/2 tone). On this project's band-limited material the error is small,
but the meter is what enforces the ceiling. Fix: after the copy,
`Yh[X.size - 1] *= 0.5`. Pin it with a selftest: a full-scale Fs/2 cosine must measure
0.0 dBTP, not +6.

### L-8 — `analyse()` cannot report a stereo file; it raises

`E:\GNight\.tools\audio\sfx2_verify.py:745-755`

`m = x[:, 0] if x.shape[1] == 1 else x` deliberately passes the 2-D array for `ch > 1`,
but `true_peak_dbtp()` builds a 1-D `Yh` and `transient_ms()` reshapes to 1-D, so a
stereo file raises instead of reporting `ch=2`. The batch is mono today; the verifier is
advertised as a meter. Fix: either fold to mono explicitly and record `ch`, or implement
per-channel measurement and take the max.

### L-9 — `build_audio_sources.py`: false "44 procedural" claim, duplicated list numbering, unused parameter

`E:\GNight\.tools\audio\build_audio_sources.py:357-361`, `:555` (and `:306`, `:343`)

- `:357` says "True only of the 44 procedural voice lines", while `:306`/`:343` say
  "43 VoxCPM2 + 1 procedural". The file contradicts itself; the 43/1 figure matches the
  provenance registry. Fix the sentence.
- `:346-361` numbers the required-edits list `4.` twice and never reaches `5.`. Renumber.
- `gate_write(..., gen_text_label)` at `:555` never uses `gen_text_label`. Remove the
  parameter (and the argument at every call) or use it in the printed diagnostics.

### L-10 — `measure_wav.py`: LUFS gate and "LRA" deviate from the standards the tool names

`E:\GNight\.tools\audio\measure_wav.py:274-283`, `:83-88`

- `:274-276` computes the relative gate as the arithmetic mean of dB values
  (`m2 = sum(abs_gate)/len(abs_gate); thr = m2 - 10.0`), while the final loudness at
  `:278-279` correctly uses the energy mean (`10**(L/10)`). BS.1770-4 gates on energy;
  mixing the two biases the result. Fix: `thr = 10*log10(mean(10**(L/10))) - 10`.
- `:280-283` reports `p95 − p10` of 400 ms blocks as `LRA`. EBU Tech 3342 LRA is a
  −20 LU relative gate over 3 s short-term loudness. Either implement 3342 or rename the
  field (`loudness_spread_p95_p10`), because "LRA" is quoted as if standard.
- `:83-88` hard-codes 48 kHz K-weighting coefficients, while block/step sizes scale with
  the actual sample rate (`:210-211`) and there is no rate guard. Any 44.1 kHz / 96 kHz
  file in the audit set gets wrong LUFS. Fix: refuse non-48 kHz input or resample.

### L-11 — Dead code and dead checks in the audio tools

- `measure_wav.py:101` — `names` is built and never used; `:269` — `m` is computed and
  never used. Delete both.
- `flac_probe.py:29-32` — `SAMPLE_RATES` never used. `:53` — `blob = path.read_bytes()[:4_000_000]`
  reads the **entire** file before slicing (the 16-min 96 kHz FLAC is hundreds of MB).
  Fix: `with path.open('rb') as f: blob = f.read(4_000_000)`.
- `audit_audio.py:268` — `p.name == DEFAULT_JSON.name` can never be true (only
  `.wav`/`.flac` are admitted at `:261-264`). `:311` — prints the global `AUDIO_ROOT`
  even when `--root` was passed. Fix: use `args.root`, delete the dead branch.
- `verify_srt.py:122-123` — `if cue["idx"] != entry and cue["idx"] != cue["idx"]: pass`.
  `x != x` is always false and `entry` is a dict (`:120`), so the intended index check
  never ran. Fix: compare `cue["idx"]` with the incoming position (`i + 1`) and act on it.
- `regen_subtitles.py:400` — prints "all 44 pass" as a literal while `gate_failures` is
  computed from the real file list (`:377-381`). Use the computed count. `:347` — the
  `EXCLUDED_SUBDIRS` check over a top-level `glob("*.wav")` result can never match
  (`silero_backup` is a directory, not part of a top-level path). Delete or make the
  glob recursive.

### L-12 — `paint_eyes_v44.py`: dropped trailing run, dead per-eye value, unused import

`E:\GNight\Art\WIP\paint_eyes_v44.py:99-107`, `:346`, `:393`

- `runs()` only appends a run when it sees a zero after it; a run that reaches the last
  column is never flushed. Fix: append the open run after the loop.
- `:346` computes `dmin` per eye inside the loop; `:352` then recomputes a global `dmin`
  from the R eye only, and the per-eye value is never read. Delete `:346` (or use it).
- `:393` imports numpy as `_np` and never uses it. Delete.

### L-13 — `cloth_measure_v44.py`: dead helpers and a world/local comment mismatch

`E:\GNight\Art\WIP\cloth_measure_v44.py:12`, `:26-27`, `:102-105`

- `:12` `dg` unused; `:26-27` `wgroup()` unused. Delete.
- `travel()` divides by a sample count with no zero guard; a still pose returns NaN.
- The protocol comment says "rotate 'pelvis' 20 deg about world Y", while `:105` sets
  local `rotation_euler`. Fix the comment or the rotation; the numbers are only
  comparable if the axis is stated correctly.

### L-14 — Comment-vs-code mismatches in two render helpers

- `E:\GNight\Art\WIP\eyes_inframe_v44.py:36-38` — the note says both v-flip
  interpretations are reported; the code reports one. Fix the note or report both.
- `E:\GNight\Art\WIP\render_cycles.py:32` — sets `scn.render.engine = 'BLENDER_EEVEE'`
  after rendering. In Blender 4.2+ the identifier is `BLENDER_EEVEE_NEXT`. Blender
  version on this machine is **UNVERIFIED** here, so this is flagged, not asserted.
  Either way, setting the engine after the render is dead work unless it is meant for an
  interactive session.

### L-15 — Root-level Python inventory: two 0-byte files; one dead include path

- `E:\GNight\verify_loop.py` and `E:\GNight\emissive_headroom_gate_v43.py` — both
  **0 bytes**, dated Oct 17. They cannot run and cannot gate anything. Delete them.
- `E:\GNight\Source\GrandpaNight\GrandpaNight.Build.cs:93` —
  `PublicIncludePaths.Add("GrandpaNight")` points at `Source/GrandpaNight/GrandpaNight`,
  which does not exist. No consumer needs it. Delete the line, or use
  `PublicIncludePaths.Add(ModuleDirectory)` if a module-relative include is genuinely
  wanted.

### L-16 — `.buildfix` trivia: duplicated preference line, unreferenced junction script

- `E:\GNight\.buildfix\build-msvc-shipping.ps1:1` and `:15` both set
  `$ErrorActionPreference = 'Continue'`. Delete `:15`.
- `E:\GNight\.buildfix\make-junction.ps1` creates `C:\Program Files\LLVM` ->
  `E:\!projects\clang`; no script references it, and `build-clang.ps1:2` records that the
  junction "was denied" and the env var is the route actually used. Delete the file or
  mark it as a fallback that is not part of the build path.

### L-17 — `+ConsoleKeys=ё` is a dead entry

`E:\GNight\Config\DefaultInput.ini:89-91`

`ё` is not a registered `FKey` name: `FKey::ImportTextItem` stores the string without
validation (`E:\fortnite\UE_5.9\Engine\Source\Runtime\InputCore\Private\InputCoreTypes.cpp:1493-1507`),
and the console matches real key-event `FKey`s (`...\Engine\Private\UserInterface\Console.cpp:899`,
`ConsoleKeys.Contains(Key)`), so the ghost name never matches. The engine already adds
the Russian-layout console key for this exact case: `InputSettings.cpp:154-205` maps
`LANG_RUSSIAN` to `GetKeyFromCodes(VK_OEM_3, 0)` when `ConsoleKeys[0] == Tilde`, which
`:90` guarantees. Fix: delete `:91` (the clear/add pair at `:89-90` is redundant with the
default but harmless).

### L-18 — Stale provenance comments that now state live facts wrongly

- `DefaultEngine.ini:375-377` — "Installed … from the official UE 5.8 plugin package …
  Plugin descriptors declare EngineVersion 5.8.0 = exact match." The installed DLSS /
  Streamline descriptors measured now read `"EngineVersion": "5.9.0"`. The historical
  zip name may be kept, but "exact match" is no longer true. Reword to record the
  retarget.
- `DefaultEngine.ini:907` — "the guard is editor-session-only on 5.8.3", citing
  `NavigationSystem.cpp:1059-1070`; in 5.9 the reader block is `:1062-1073` (verified by
  reading the file). Update both the version and the range.
- `DefaultEngine.ini:928` — "so index 0 is the 44/192 entry below", but the entry at
  `:930` is `AgentHeight=196.000000`. The value is intentional (recent change); the
  comment is stale. Fix to 44/196.
- `DefaultDeviceProfiles.ini:197-198` — "project DefaultEngine.ini:90 sets 0" for
  `r.Lumen.HardwareRayTracing.LightingMode`. False twice: `DefaultEngine.ini:90` is
  `r.ClearCoatNormal=False`, and the project removed the LightingMode line (recorded at
  `DefaultEngine.ini:134`). The cvar itself still exists in 5.9
  (`RendererSettings.h:631`, registered at `LumenHardwareRayTracingCommon.cpp:36`), it is
  simply no longer set by the project. Reword to record the removal, not a live value.

### L-19 — Dead VSM cvar, and a note that points at the wrong line

`E:\GNight\Config\DefaultEngine.ini:408`, `E:\GNight\Config\DefaultDeviceProfiles.ini:108-111`

`r.Shadow.Virtual.ResolutionLevel=2` has no registration anywhere under
`E:\fortnite\UE_5.9\Engine\Source` (0 hits). `DefaultDeviceProfiles.ini:108-111` itself
documents it as "no such cvar" and then says it is "ALREADY in DefaultEngine.ini **line
244**" — it is at `:408`, so the note's own pointer is wrong. Fix: delete
`DefaultEngine.ini:408`; update the note to say the line was removed (or drop the note).
This is a dead setting, not a runtime fault.

---

## 4. Routed — outside this lane's surface (reported, not owned)

These were found by the brief's dead-path grep and are **not** in the assigned file list.
They are executable constants, so they will fail if re-run. Route to the migration owner.

| ID | File:line | Dead reference |
|---|---|---|
| R-1 | `_staging\audio\spatial\gen_spatial.py:2440` | `ENGINE = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"` |
| R-2 | `_staging\audio\fold\gen_folddown.py:63` | `SADIE_ROOT = (r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\ResonanceAudio"` |
| R-3 | `_staging\blender\make_cloth_plugin_diff.py:35` | `ENGINE = r"C:\Users\Ignat\UE5.8\UE_5.8\Engine"` |
| R-4 | `_staging\build\build_metasound_chooser.py:170` | `ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8"` |
| R-5 | `_staging\build\build_physical_materials.py:103-104` | engine header paths under `C:/Users/Ignat/UE5.8/UE_5.8/Engine/Source` |

Fix for all five: retarget to `E:\fortnite\UE_5.9` and re-verify each constant still
resolves (in particular the ResonanceAudio plugin path under R-2, which may have moved
between 5.8 and 5.9). Also note `.buildfix\gen_gn_textures.py` (16,433 B) exists and is
outside the assigned `.buildfix/*.ps1` glob; it was not reviewed and contains no dead
engine path (the grep found none).

---

## 5. Verified correct — so the implementer does not re-check these

- **`.uproject`** — `"EngineAssociation": "5.9"`. Every listed plugin resolves: engine
  plugins under `E:\fortnite\UE_5.9\Engine\Plugins`; the NVIDIA set (DLSS, Streamline,
  DLSSMoviePipelineSupport, StreamlineDLSSG, ExternalGPUStatistics) project-installed
  under `E:\GNight\Plugins`, and every project plugin descriptor reads
  `"EngineVersion": "5.9.0"`. No missing plugin, no stale 5.8 descriptor.
- **`Source/GrandpaNight.Target.cs` / `GrandpaNightEditor.Target.cs`** — V7 build
  settings, `IncludeOrderVersion.Latest`, `bAllowLTCG = true`,
  `bOverrideBuildEnvironment = true`; the FormatStringSan / LNK2001 history in the
  comments matches the project record. No defect found.
- **`.buildfix\build-msvc.ps1`, `build-msvc-shipping.ps1`, `build-clang.ps1`** — all
  three invoke the 5.9 `Build.bat` with `-WaitMutex -2022`; the shipping one differs
  only in target. The only defects are the duplicate line and the junction script (L-16).
- **Navmesh authoring** — `!SupportedAgents=ClearArray` + `+SupportedAgents=(…44/196…)`
  under `NavigationSystemV1` is intentional and correct per the operator; not reported.
  `bForceRebuildOnLoad=True` likewise.
- **`GrandpaNight.Build.cs`** — every dependency module name is a real 5.9 module and
  the module boundary comments match the record; only the include path at `:93` is dead
  (L-15).
- **`Config/DefaultGame.ini`** — the packaging section (`:8-10`) and the voice-staging
  `DirectoriesToAlwaysStageAsNonUFS` rationale are correct and already document the
  inert `DefaultEngine.ini` block (M-6).
- **`Config/DefaultScalability.ini` body** — the 631 same-level keys and the 7 documented
  cross-level keys were previously machine-compared against 5.9 `BaseScalability.ini`;
  no defect re-found here. Only the header is stale (M-8).

---

**Counts:** 29 issue(s) in the assigned surfaces (2 high, 8 medium, 19 low) plus 5
routed findings from outside the assigned surface (R-1…R-5) = 34 total.

Found 34 issue(s). Ready for implementer.
