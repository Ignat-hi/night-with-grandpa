# SFX 7.1.4 — Halo regression: confirmation, fix, and what still needs a human

**Lane:** SFX 7.1.4 regression fix · **Date:** 2026-09-30
**Scope:** 20 A8 SFX `.rpp` files, via one snapshotting script. **No render was run. No
rendered audio was modified. REAPER was not launched.**
**Owns:** `_staging\build\fix_sfx_halo_regression.py`, this file.

---

## 0. Verdict in one paragraph

**The regression is real, and it is confirmed independently of the prior lane.** Halo Upmix is
present in **20/20** A6 SFX projects, **10/10** A8 MUSIC projects, and **0/20** A8 SFX projects.
The cause is a single contiguous **1,029-line deletion** from each SFX FX chain — and it took
**more than Halo with it**, which the prior analysis did not report. The fix is applied: the
deleted span is restored verbatim from the matching A6 project, all 20 files verified against
nine structural assertions plus a line-level diff against their donor. **The audio has not
changed yet** — the `.rpp` files are fixed, the WAV files on disk are still the broken A8
renders, and re-rendering is left to a human because the per-render cost is genuinely
unresolved.

---

## 1. Confirmation, measured by me

### 1.1 Halo presence, from the `.rpp` files

`fix_sfx_halo_regression.py verify`, section `[2]`:

| Set | Projects | With Halo | Chain length |
|---|---|---|---|
| A6 SFX | 20 | **20** | 5 |
| A6 MUSIC | 10 | **10** | 5 |
| A8 SFX | 20 | **0** | **4** |
| A8 MUSIC | 10 | **10** | 5 |

### 1.2 The deleted block is one verbatim copy, not two

After normalising line endings there is **exactly one** distinct Halo instance block across all
60 `.rpp` on disk — SHA-256 `2ff411ceb58e7e514d64966464e5cadbba1bfc809fcb959fa657ad766fb19eb9`,
1,024 lines, 139,275 characters — present in all **40** projects that have it.

> ⚠ **Correction to the prior lane's §3.4.** It reported two variants (`d60920f1…` and a
> second hash) and "SHA-identical across all four projects". Both hashes are **the same block**:
> the A6 SFX_B1 set is stored with CRLF line endings and everything else with bare LF, so a
> raw-bytes hash splits one block into two. EOL-normalised, there is one. I have not repeated
> the mistake: the script hashes the normalised text and records the fact in its own constant.

### 1.3 What was actually deleted — more than Halo

Diffing each A6 SFX project against its A8 counterpart line by line (EOL-normalised), **all 10
pairs** show the identical shape: **one contiguous deletion of exactly A6 lines 182–1210
(1,029 lines)** plus **three** render-config lines that the A8 pass legitimately changed
(`RENDER_FILE`, `RENDER_PATTERN`, `RENDER_RANGE`).

The 1,029 deleted lines are not just the Halo instance:

| Lines | Content |
|---|---|
| 182–185 | `MULTIFXLINK 0`, `FLOATPOS 0 0 0 0`, `FXID {AAD1275B-…}`, `WAK 0 0` — **INTENSITY 2's trailer** |
| 186 | `BYPASS 0 0 0` |
| 187–1209 | the **NUGEN Halo Upmix instance** (1,024 lines) |
| 1210 | `BYPASS 0 0 0` |

> ⛔ **"Only Halo is missing" is incomplete, and the collateral loss is real.** The deletion
> began four lines *before* Halo, so **INTENSITY 2 also lost its `FXID`, `MULTIFXLINK`,
> `FLOATPOS` and `WAK`**. Measured consequence: **the A8 SFX chains carry 3 FXIDs where A6 and
> A8 MUSIC carry 5.** `A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp` today:
>
> ```
> A6 SFX_B1 : D9C49883 (Gullfoss)  85D75D5C (Pro-L 2)  AAD1275B (INTENSITY 2)  6C474D49 (Halo)  54A88B68 (Pro-L 2)
> A8 SFX_B1 : D9C49883 (Gullfoss)  85D75D5C (Pro-L 2)                                     54A88B68 (Pro-L 2)
> ```
>
> This matters for the fix, not just for tidiness: it means a naive "insert the Halo block"
> edit would leave INTENSITY 2 permanently without an instance identity. The script restores
> the **full 1,029-line span**, which is the exact inverse of the deletion, so the chain returns
> to 5 FXIDs, all unique, matching A6 and A8 MUSIC exactly.

### 1.4 The rendered consequence, and one thing that is *not* Halo's fault

Whole-file per-channel scan (numpy, streaming, 16-bit; dBFSFS = 20·log10(peak/32768)):

| File | ch1 | ch2 | ch3–ch12 |
|---|---|---|---|
| `A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` | 13,600 = **−7.64 dBFSFS** | 13,600 = −7.64 | **peak 0, 0.000 % non-zero** |
| `A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b.wav` | 14,210 = **−7.26 dBFSFS** | 14,210 = −7.26 | **peak 0, 0.000 % non-zero** |
| `A8_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav` | −16.91 | −17.82 | −34.95 … −26.79 … −40.29, all populated |

ch1 and ch2 are equal to the sample in all four SFX files — the SFX masters are **dual-mono**.

The A6 SFX masters fill all 12, so the upmix demonstrably worked one pass earlier:

| A6 file | ch1 | ch3 | ch4 | ch5/6 | ch7/8 | ch9/10 | ch11/12 |
|---|---|---|---|---|---|---|---|
| `GN_SFX_B1_…12ch` | −9.01 | −22.44 | −21.60 | −25.79 | −34.63 | −42.67 | **−65.70** (17 LSB, 0.392 % nz) |
| `GN_SFX_B2_…12ch` | −8.63 | −22.06 | −23.07 | −19.17 | −27.37 | −42.32 | **−58.49** (39 LSB, 0.509 % nz) |

---

## 2. ⛔ Three corrections to the prior analysis, all measured

These matter because two of them would have changed what gets re-rendered.

### 2.1 The SFX 12ch ≠ 8ch divergence is a **head dropout**, not "a different mix"

The prior lane (§4.1) reported that the SFX 12ch render's channel 1 differs from its four
siblings — first divergence at frame 16, difference RMS −32.37 dBFSFS against a signal RMS of
−35.11 dBFSFS — and concluded "the difference energy is of the same order as the signal, so
this is **a different mix**, not rounding."

**That inference is wrong, and the measurement window caused it.** Whole-file accounting on
`A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` vs `A8_SFX_B1_8CH_48k_16b.wav`, channel 1:

- 6,175,202 frames compared; **37,644 differ (0.6096 %)**
- **37,623 of those are frames where the 12ch master is digitally silent and the 8ch is not**
- the remaining **21 frames differ by exactly 1 LSB** (dither), `max|d| = 1`
- outside that head window, over frames 100,000–400,000: **0 differing frames, Pearson
  r = 1.000000000**
- over the whole file excluding the head: 21 differing frames out of 6,113,749, all 1 LSB

The "difference energy is the same order as the signal" figure is simply the RMS of a
**1.2803-second digital-silence head** (61,453 frames) that exists **only in the 16-bit
12-channel master**. Its siblings start with 8 frames of silence; the head of that master is
solid zero while the 8ch render peaks at 7,059 LSB (−13.33 dBFSFS) in the same window.

This is a **second, independent defect** and it is *not* fixed by restoring Halo:

| File | Leading all-silent run (all channels) |
|---|---|
| `A8_16bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` | **61,453 frames — 1.2803 s** |
| `A8_16bit\A8_SFX_B1_8CH_48k_16b.wav` | 8 frames |
| `A8_24bit\A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav` | **61,430 frames — 1.2798 s** |
| `A8_24bit\A8_SFX_B1_8CH_48k_24b.wav` | **61,430 frames — 1.2798 s** |
| `A6_16bit\GN_SFX_B1_…12ch` (every A6 SFX render) | 11–12 frames — clean |
| `A6_24bit\GN_SFX_B1_…12ch` (every A6 SFX render) | 0 — clean |

So **three delivered files lost roughly their first 1.28 seconds**: the 16-bit 12ch master, and
both 24-bit 12ch and 8ch. Every A6 file is clean. **Mechanism UNVERIFIED** — I did not launch
REAPER and I am not guessing. It is consistent with a render that began before the master
chain had settled, but "consistent with" is not a diagnosis. Flag it for whoever re-renders:
**check the head of every new render.**

### 2.2 "The downmixes are not subsets, so the cheap plan is unsafe" — refuted

The prior lane treated "SFX downmixes are not bit-identical subsets of the 12ch master" as the
reason the extract-instead-of-render shortcut is unsafe for SFX. **That is refuted, and it was
the same head dropout wearing a different hat.** Checked **channel by channel, whole file**:

| Comparison | ch1 | ch2 | ch3–ch8 |
|---|---|---|---|
| `A8_SFX_B2` 16-bit 12ch vs 8ch | identical | identical | identical |
| `A8_SFX_B1` 24-bit 12ch vs 8ch | identical | identical | identical |
| `A8_SFX_B1` 16-bit 12ch vs 8ch | 37,644 frames differ | 37,644 frames differ | identical |

and for that last row, of the 37,644 differing frames: **37,623 are the head dropout and the
other 21 differ by exactly 1 LSB.**

More usefully, I measured the relationship **where Halo is present**, on the A6 set, which is
the state we have just restored. All channels, whole file:

| A6 comparison | ch1–ch3 | ch4 | ch5–ch8 |
|---|---|---|---|
| SFX_B1 12ch vs **8ch** | identical | **4,129 frames differ, max 1 LSB** | identical |
| SFX_B1 12ch vs **6ch** | identical | **3,959 frames differ, max 1 LSB** | — |
| SFX_B1 12ch vs stereo / mono | identical / identical | — | — |
| SFX_B2 12ch vs 8ch | identical | **9,469 frames differ, max 1 LSB** | identical |
| MUSIC 12ch vs **8ch / 6ch** | identical | **11,144 / 14,649 frames differ, max 1 LSB** | identical |

**With Halo in the chain, the 8ch and 6ch renders are channel subsets of the 12ch master to
within ±1 LSB of dither on channel 4.** That is measured on the exact chain we just restored,
not extrapolated.

Two exceptions that must not be generalised away:

- **mono is not a subset, and never was.** `A8_MUSIC_MONO` differs from `12ch.ch1` in
  **28,453,648 of 28,925,760 frames, max |d| = 3,958 LSB** — a real fold-down sum, and
  `A6_MUSIC_MONO` differs identically. **mono must be rendered, never extracted.**
- **the head dropout breaks subset-ness in one file**, which is why §2.1 matters operationally.

### 2.3 The "141,628 B shrank by the size of the Halo state block" arithmetic is not that

141,628 B is the CRLF-inclusive size of the deleted span, and the A6 files are CRLF while the
A8 files are LF. **The true inserted size is 139,402 B for every target** — the script asserts
exactly that delta on every file, and it is a real assertion, not a prediction.

---

## 3. The fix

### 3.1 What the script does

`_staging\build\fix_sfx_halo_regression.py`. Five modes; `verify` is read-only and writes
nothing.

```
python fix_sfx_halo_regression.py verify     read-only diagnosis
python fix_sfx_halo_regression.py snapshot   copy the 20 .rpp + manifest
python fix_sfx_halo_regression.py apply      splice (refuses without a valid snapshot)
python fix_sfx_halo_regression.py restore    copy the snapshot back
python fix_sfx_halo_regression.py status     one-line state of all 20
```

It is a **restoration, not a synthesis**: the 1,029-line span is copied verbatim from the
matching A6 project, which is the exact inverse of the deletion that caused the regression.
Halo lands at **chain position 4** — after INTENSITY 2, before the final Pro-L 2 — which is
where both the A6 projects and the A8 MUSIC projects have it.

### 3.2 Safety, and how each guarantee is enforced

| Guarantee | How it is enforced | Evidence |
|---|---|---|
| Snapshot first | `apply` aborts unless the snapshot dir and a 20-entry manifest exist **and** every live file still hashes to the manifest value | re-running `apply` aborts: *"changed since the snapshot … NOTHING HAS BEEN WRITTEN"* |
| Never damages a render | no code path opens anything under `Audio\Rendered` for writing; there is no `remove`, `rename`, `truncate` or write on a render | post-run mtimes on spot-checked renders unchanged (`29.09.2026 2:23:03`, `1:17:32`) |
| Never renders | no subprocess, no REAPER invocation, no import side effects | `grep`-able: the module imports only `argparse difflib hashlib os re shutil sys datetime` |
| Exactly 20 targets | strict regex, `assert len == 20`, and every path re-checked before any write | `ABORT: expected exactly 20 A8 SFX projects` |
| Idempotent | a target that already carries Halo is reported and skipped | verified in code path `[1]` |
| Reversible | restore is a file copy from the snapshot, not a reverse edit | round-trip tested below |

### 3.3 Snapshot location

```
E:\GNight\_staging\audio\snapshot_prehalo_2026-09-30\
    rpp\                                20 .rpp, byte-for-byte copies of the pre-fix state
    MANIFEST_sha256.txt                 sha256 + bytes + name, one line per .rpp
    MANIFEST_renders_sha256.txt         30 renders at risk, sizes (hashes SKIPPED this run)
```

> ⛔ **This snapshot is the only undo path.** `git ls-files Audio/REAPER/_a8` returns **0
> files** — `_a8/` is **untracked**. There is no git fallback. Do not delete it.
>
> **The render manifest currently records sizes only** (`--no-hash-renders`; hashing 5.29 GiB
> was skipped on this run). **Re-run `snapshot` with hashing before any re-render** — otherwise
> there is no way to prove afterwards that a render was not clobbered.

### 3.4 Exact undo command

```
python fix_sfx_halo_regression.py restore
```

which copies `_staging\audio\snapshot_prehalo_2026-09-30\rpp\*.rpp` back over
`Audio\REAPER\_a8\*.rpp`.

**Round-trip tested, not assumed:** `apply` → `restore` (status returned to `patched 0/20`,
all 20 files back to their original sizes and FXID counts) → `snapshot` → `apply` again
(back to `patched 20/20`). The final state on disk is the **patched** one.

### 3.5 Before / after, all 20 projects

Delta is **+139,402 B on every file** (asserted, not predicted).

| Project | before | after | delta |
|---|---:|---:|---:|
| `A8_SFX_B1_5_1_16b_6ch.rpp` | 34,112 | 173,514 | +139,402 |
| `A8_SFX_B1_5_1_24b_6ch.rpp` | 34,112 | 173,514 | +139,402 |
| `A8_SFX_B1_8CH_16b_8ch.rpp` | 34,112 | 173,514 | +139,402 |
| `A8_SFX_B1_8CH_24b_8ch.rpp` | 34,112 | 173,514 | +139,402 |
| `A8_SFX_B1_MASTER_ARCHIVE_12CH_16b_12ch.rpp` | 34,129 | 173,531 | +139,402 |
| `A8_SFX_B1_MASTER_ARCHIVE_12CH_24b_12ch.rpp` | 34,129 | 173,531 | +139,402 |
| `A8_SFX_B1_MONO_16b_1ch.rpp` | 34,113 | 173,515 | +139,402 |
| `A8_SFX_B1_MONO_24b_1ch.rpp` | 34,113 | 173,515 | +139,402 |
| `A8_SFX_B1_STEREO_16b_2ch.rpp` | 34,115 | 173,517 | +139,402 |
| `A8_SFX_B1_STEREO_24b_2ch.rpp` | 34,115 | 173,517 | +139,402 |
| `A8_SFX_B2_5_1_16b_6ch.rpp` | 18,824 | 158,226 | +139,402 |
| `A8_SFX_B2_5_1_24b_6ch.rpp` | 18,824 | 158,226 | +139,402 |
| `A8_SFX_B2_8CH_16b_8ch.rpp` | 18,824 | 158,226 | +139,402 |
| `A8_SFX_B2_8CH_24b_8ch.rpp` | 18,824 | 158,226 | +139,402 |
| `A8_SFX_B2_MASTER_ARCHIVE_12CH_16b_12ch.rpp` | 18,841 | 158,243 | +139,402 |
| `A8_SFX_B2_MASTER_ARCHIVE_12CH_24b_12ch.rpp` | 18,841 | 158,243 | +139,402 |
| `A8_SFX_B2_MONO_16b_1ch.rpp` | 18,825 | 158,227 | +139,402 |
| `A8_SFX_B2_MONO_24b_1ch.rpp` | 18,825 | 158,227 | +139,402 |
| `A8_SFX_B2_STEREO_16b_2ch.rpp` | 18,827 | 158,229 | +139,402 |
| `A8_SFX_B2_STEREO_24b_2ch.rpp` | 18,827 | 158,229 | +139,402 |
| **TOTAL** | **529,444** | **3,317,484** | **+2,788,040** |

Line counts: SFX_B1 1,277 → **2,307**; SFX_B2 618 → **1,648**.

### 3.6 Verification, per file, after re-reading from disk

Nine assertions, all 20 files `OK`:

`Halo present` · `chain == [Gullfoss, Pro-L 2, INTENSITY 2, Halo Upmix, Pro-L 2]` ·
`Halo at index 3` · `Halo block is 1,024 lines` · `Halo block sha256 == 2ff411ce…` ·
`size delta == 139,402 B` · `5 FXIDs` · `all FXIDs unique` · `NCHAN still 12`.

Plus the strongest check available, per file: **diffed against the A6 donor, each patched file
shows exactly 3 differing lines, all of them render-config, and nothing else.** The A8 SFX
projects are now line-for-line identical to the working A6 chain.

### 3.7 Independent structural check, run after the script finished

A separate check, not part of the script, parsing the 20 patched files from scratch:

| Check | Result |
|---|---|
| `<VST` opens vs `>` closes | **5 / 5** on every file |
| tag nesting depth at end of file | **0** on every file, and never negative mid-file |
| every Halo base64 payload decodes | **True** on every file |
| files failing structural integrity | **0 of 20** |

### 3.8 Blast radius, measured

Exactly **20** files under `Audio\REAPER\_a8` have a modified timestamp from this session, and
all 20 are `A8_SFX_*`. No MUSIC project, no A6 project, no render, no other file in the repo
was written. No `.halofix.tmp` leftovers. `RENDER_DIR` appears in the script only inside two
read-only helpers (`listdir` + `getsize`).

---

## 4. What must be re-rendered, and why

### 4.1 All 20 SFX projects — and the 8-channel one is on the consumption path

**20 files**, unchanged from the prior lane's count, for the same reason: **all 20 projects
carried the defect, so all 20 renders are wrong.** Measured: `A8_SFX_B1_8CH_48k_16b.wav` has
channels 3–8 at peak 0, `A8_SFX_B1_5_1_48k_16b.wav` has channels 3–6 at peak 0. Since the
engine's stated ceiling is 8 channels, **the 8ch file is the deliverable the game would
actually consume, and it is a stereo file in an 8-channel wrapper.** This is not archival
tidiness; it is the thing the game plays.

### 4.2 But the cheap plan is *mostly* safe now, and that is a change of advice

The prior lane rejected "render 4 masters, extract the rest" because the SFX subset relation was
not holding. §2.2 shows that was the head dropout. **With Halo in the chain — measured on A6 —
8ch and 6ch are channel subsets of the 12ch master to within ±1 LSB of dither.** So:

| Deliverable | Recommendation |
|---|---|
| 12ch masters (4 files) | **render** |
| 8ch (4 files) | extract is defensible, **but** verify against a rendered reference before trusting it |
| 6ch (4 files) | extract is defensible, same caveat |
| stereo (4 files) | extract is defensible, same caveat |
| **mono (4 files)** | **render — never extract.** Mono is a true fold-down sum, measured at 28.45 M differing frames and max 3,958 LSB against ch1. This is not a ±1 LSB dither question. |

I am **not** recommending the shortcut outright, for one reason I cannot settle read-only:
once Halo is in the chain, whether REAPER's 12→8 render-channel reduction is a pure channel
selection or an actual fold is a question about the render path with a 12-channel-aware
upmixer in it, and the A6 evidence says it behaves as a selection. That is strong, not proof,
and the A6 evidence is on the *old* chain. Render at least one 8ch file and diff it against
the extracted equivalent before trusting the rest.

**Either way, the head-dropout files must be re-rendered regardless** (§2.1), which makes three
of the twenty non-negotiable even under the cheapest plan.

### 4.3 Cost, honestly

**The per-render cost is UNVERIFIED and I will not pretend otherwise.** Two measurements in
this project disagree by four orders of magnitude:

| Source | Figure |
|---|---|
| `_staging\build\reaper_batch_render.log` (A8 pass, 29.09) | 12 renders at **"0.1 min"** each — but the same log's own start/end stamps are **02:48:24 → 05:11:07**, i.e. **2 h 23 min** for those 12. The log contradicts itself. |
| project notes / prior lane | one measured render took **7,970 s** (2 h 12 m 50 s) |
| `A6_16bit` render mtimes, 30 consecutive files, 28.09 — **measured by me from disk** | SFX_B2 set: 17:03:09 → 17:25:55 = **22.8 min over 9 gaps = 2.53 min/render**. SFX_B1 set: 17:29:03 → 17:57:42 = **28.7 min over 9 gaps = 3.18 min/render**. MUSIC set: 18:11:52 → 20:18:32 = **126.7 min over 9 gaps = 14.1 min/render**. |

The file-timestamp series is the most trustworthy thing here: 30 consecutive data points with
no instrumentation in the way, and it agrees with itself across three separate blocks.
**SFX renders took ≈ 2.5–3.2 minutes each.** That puts 20 SFX renders at **roughly 50–65
minutes of wall clock**, not 44 hours. The 7,970 s figure almost certainly describes a stall,
not a render, and the batch log's "0.1 min" describes REAPER's internal render timer rather
than the wall clock of a project load + plugin scan + render.

**Still: do one timed trial render first.** It costs minutes and it converts a four-orders-of-
magnitude disagreement into a number. Render `A8_SFX_B2_MONO_24b_24b.rpp`-class work — the
cheapest SFX project, 84.99 s of audio — and time it. Then check its head for the §2.1 dropout
while you are there.

### 4.4 Order of operations, which matters more than usual here

1. **Snapshot `Audio\Rendered\A8_resplit` before touching REAPER.** `RENDER_FILE` in each
   project points at that exact directory and `RENDER_PATTERN` at the existing basenames, so
   **a re-render overwrites in place and 5.29 GiB is at stake.** The script does not do this
   and never deletes a render; do it by hand, or re-run `snapshot` with hashing to at least
   get a manifest.
2. One timed trial render. Check the head for silence.
3. Render the 12ch masters; verify channels 3–12 are non-zero — that is the acceptance test
   this whole exercise exists for.
4. Render or extract the downmixes per §4.2, and **render mono**.
5. Loudness pass by ear. Restoring Halo puts energy into channels that were digitally empty;
   front peaks are currently −7.64 dBFSFS (SFX_B1) and −7.26 dBFSFS (SFX_B2), full-file
   measured, and the summed loudness and LFE routing will move.

---

## 5. Two questions that need a human ear — and I am not deciding them

### 5.1 Are the A6 surround levels good enough?

Restoring A6 gives a **technically valid** 7.1.4 file, not necessarily a good one. A6's SFX
surround was real but very sparse. Full-file, measured by me: `GN_SFX_B1_…12ch` ch5/ch6 at
**1.333 %** non-zero, ch7/ch8 at **0.800 %**, and **ch11/ch12 at 0.392 % non-zero with a peak
of 17 LSB (−65.70 dBFSFS)**. `GN_SFX_B2_…12ch` is barely better: ch11/ch12 peak 39 LSB
(−58.49 dBFSFS) at 0.509 % non-zero. The height layer is essentially a whisper.

So: accept A6 as the end state, or re-tune the restored Halo state and re-render again? The
block is hand-tuned (`PRESETNAME=""`, `IncludeRearSurrounds="0"`, `IncludeLFE="0"`,
`Ambience 34 Fill`, `ExtendedVerticalParamRange="1"`) — I read the latter three as literal
strings and **do not** claim to understand them; what they actually do inside Halo is
**UNVERIFIED**. This is a taste call with a measurable input sitting next to it, and it should
be made with the file played, not from a table.

### 5.2 Can 68 mono SFX sources yield a convincing 7.1.4 image at all?

All 68 SFX sources are single-channel; all 12 MUSIC sources are stereo. An upmixer can build
an image from a mono source; it cannot recover spatial information that was never recorded.
The honest options are: accept a front-weighted SFX bed that differs in character from the
MUSIC bed; re-pan or re-place individual SFX per event; or go back to the source and author
stereo/multichannel SFX. **This is a design question, not a bug, and it is much larger than
restoring a plugin.** My position is only that the regression fix is unambiguously right
either way — the project demonstrably intended the upmix, had it working in A6, and lost it.

---

## 6. Note for the confirm lane: the premise for 7.1.4-in-the-DAW may be weak

A web lane reports that `AudioDefines.h:10` gives `MAX_AUDIOCHANNELS 64` and `:22` gives
`SPEAKER_COUNT 6`, with `AudioMaxChannels` a settable ini value and a dynamic setter — which
would undercut the stated reason for doing 7.1.4 externally (`SPEAKER_Count = 8` being an
in-engine ceiling). **I did not act on it and did not verify it**; the engine source is not on
this machine.

I flag it because it collides with something I did measure. My A6 subset test depends on the
fact that **REAPER's 12→8 and 12→6 render-channel reductions are pure channel selections, not
folds** — that is why the downmixes are bit-identical subsets. If the engine can in fact
consume 12 channels, the entire deliverable matrix (5 render variants × 2 depths × 2 sets) may
be larger than it needs to be. That is worth settling **before** the re-render, because it
changes what gets rendered. Engine-side confirmation first; this lane stays out of it.

---

## 7. Open items this lane did not close

| # | Question | Status |
|---|---|---|
| 1 | Why did three A8 SFX renders lose their first ~1.28 s? | **UNVERIFIED.** Requires launching REAPER. Check the head of every new render. |
| 2 | Is REAPER's 12→8 reduction a pure selection *with Halo in the chain*? | A6 evidence says yes to ±1 LSB; not proven for the restored chain. Verify one 8ch file against an extraction. |
| 3 | Per-render cost | **UNVERIFIED.** 2 min (file timestamps) vs 7,970 s (one figure) vs "0.1 min" (batch log, contradicted by its own start/end stamps). One trial render settles it. |
| 4 | Can REAPER's WAV writer emit `WAVEFORMATEXTENSIBLE` with a `wChannelMask`? | **UNVERIFIED** — carried over from the prior lane, unchanged. Low priority, strictly below this fix. |
| 5 | What 7.1.4 `wChannelMask` matches Halo's actual height routing? | Halo's routing state not decoded. Deliberately not guessed. |
| 6 | Do the A6 levels satisfy, or does Halo need re-tuning? | Human ear. §5.1. |
| 7 | Is the engine's channel ceiling really 8? | Confirm lane. §6. If it is higher, the deliverable matrix may shrink. |

---

## 8. State handed back

- **Fixed:** 20 A8 SFX `.rpp`, verified, reversible, snapshot on disk.
- **Unchanged:** all 10 A8 MUSIC `.rpp`, all 30 A6 `.rpp`, every rendered WAV (mtimes spot-checked
  unchanged), REAPER itself (never launched), the Unreal editor (never touched).
- **Not done, deliberately:** no render. It is the most expensive thing in this project and
  its cost is unresolved.
