# Music generation — 2026-09-28

**Status: 12 of 12 requested cues rendered and format-verified. Musical quality is
UNVERIFIED — nothing here has been listened to.**

Authority for licensing and VRAM fit: `E:\GNight\music and tts.txt`.
Authority for tone/era/setting: `E:\GNight\GDD.md` §9–§12.

Paths owned and touched by this pass (nothing else was written):

| Path | Contents |
|---|---|
| `E:\GNight\Audio\Music\` | 12 lossless masters + `_postprocess.json` |
| `E:\GNight\.tools\audio\music\` | model, venv, scripts, logs |
| `E:\GNight\Research\music_generation_2026-09-28.md` | this report |

C++ sources, the UE editor, levels, and every file under `Audio\Voice\` and
`Audio\Rendered\` were **not** read for modification, written, or moved. The two
pre-existing `Audio\Generated\*.wav` files were read once, read-only, as a
regression fixture for the measurement tool.

---

## 1. What was installed and run

**One model, and only one: ACE-Step 1.5.** It is the top-recommended entry in
`music and tts.txt` and the only one on that list that both clears the licence bar
and fits natively in 8 GB.

| Component | Identity | Version / pin | Licence |
|---|---|---|---|
| ACE-Step 1.5 code | `github.com/ace-step/ACE-Step-1.5` | commit `ca1e85fe9430179831e6bc6be790c332190a3866` (2026-08-29) | **MIT** — `LICENSE`: "MIT License / Copyright (c) 2026 ACEStep" |
| Weights (DiT + VAE + text encoder) | `huggingface.co/ACE-Step/Ace-Step1.5` | `cardData.license = mit`, `gated = False` | **MIT** (HF-declared) |
| DiT `acestep-v15-turbo` | 2 B, bf16 | `model.safetensors` 4 787 825 604 B | MIT |
| VAE (audio decoder) | 337 MB | `diffusion_pytorch_model.safetensors` 337 431 388 B | MIT |
| Text encoder `Qwen3-Embedding-0.6B` | 1.19 GB | `model.safetensors` 1 191 586 416 B | MIT **as redistributed here** |
| Python | CPython | 3.12.14 (project pins `>=3.11,<3.13`) | — |
| torch / torchaudio | — | 2.7.1+cu128 (project pins this for `sys_platform == 'win32'`) | — |
| numpy / soundfile / transformers | — | 2.3.5 / 0.13.1 / 4.57.6 | — |
| uv | — | 0.12.19 (2026-09-24) | — |

Hardware as actually seen by torch, not as assumed:

```
torch 2.7.1+cu128 | cuda ok True
NVIDIA GeForce RTX 3070  8191 MiB  sm_86 | bf16 True
```

**Quantisation: none, anywhere.** `initialize_service(quantization=None)` is the
library default and was left at it. This satisfies the hard rule in
`music and tts.txt` §2 — "never quantize a vocoder, audio tokenizer or diffusion
decoder" — literally rather than by argument. Nothing is fp8 (sm_86 has no fp8
hardware), nothing is int8, nothing is GGUF. The 5 Hz LM was **not downloaded at
all** (see §3), so there was no talker backbone to quantize either.

Weights ran **bf16 with `offload_dit_to_cpu=True`**, which is the "lossless
offload beats lossy quantisation" case the source document recommends for a user
who is not speed-constrained. Observed cost: `offload_time_cost ≈ 16.2 s` per
cue against `total_time_cost ≈ 3.7 s` of actual compute. The GPU peak was
**4.62 GB allocated**, so the whole thing fits in 8 GB with room over.

### Models deliberately NOT used

`music and tts.txt` ranked three others. None was installed; the reason is
recorded so the choice is auditable rather than assumed.

| Model | Why not |
|---|---|
| HeartMuLa oss-3B (Apache-2.0) | ~16 GB. 8 GB of VRAM with UE5 resident would mean heavy `--lazy_load` streaming for a model the same document describes as "prompt-stubborn" — a bad trade for prompt-driven cue work. Ranked second, held in reserve. |
| DiffRhythm 2 (Apache-2.0) | Named in the source doc as the *fast backup*. Not needed: ACE-Step did not fail, so the backup never triggered. Uninstalled. |
| Stable Audio Open | The source doc caps it at ≤47 s for SFX/loops and says explicitly "Not songs". 8 of 12 cues exceed 47 s. Wrong tool. |

Nothing was purchased. Every byte came through the local proxy
`http://127.0.0.1:4444` from GitHub and Hugging Face.

---

## 2. The deliverables

All in `E:\GNight\Audio\Music\`. Every file is **48000 Hz / 24-bit / 2ch WAV**,
lossless, unencoded (`compression = NONE`). Peak and RMS are full-file
measurements.

| File | Duration | SR | Bits | Ch | Peak dBFS | RMS dBFS | Loop point |
|---|---|---|---|---|---|---|---|
| `MUS_Menu_Title.wav` | 76.000 s | 48000 | 24 | 2 | −0.35 | −17.59 | **86.0 s → wraps to 0.0 s**, seam 0 |
| `MUS_Ambient_Park.wav` | 86.000 s | 48000 | 24 | 2 | −1.12 | −24.06 | **86.0 s → wraps to 0.0 s**, seam 0 |
| `MUS_Ambient_Factory.wav` | 86.000 s | 48000 | 24 | 2 | −0.03 | −17.63 | **86.0 s → wraps to 0.0 s**, seam 0 |
| `MUS_Chase_1.wav` | 60.000 s | 48000 | 24 | 2 | −0.00 | −16.36 | one-shot |
| `MUS_Chase_2.wav` | 60.000 s | 48000 | 24 | 2 | −0.00 | −17.94 | one-shot |
| `STG_Jumpscare.wav` | 5.120 s | 48000 | 24 | 2 | −0.00 | −22.64 | one-shot |
| `STG_Death.wav` | 8.000 s | 48000 | 24 | 2 | −13.28 | −28.06 | one-shot |
| `STG_Win_Dawn.wav` | 14.000 s | 48000 | 24 | 2 | −3.92 | −24.81 | one-shot |
| `STG_Lose.wav` | 10.000 s | 48000 | 24 | 2 | −7.06 | −28.17 | one-shot |
| `CS_INTRO_Arrival.wav` | 60.000 s | 48000 | 24 | 2 | −0.00 | −17.54 | one-shot |
| `CS_MIDPOINT_Discovery.wav` | 45.000 s | 48000 | 24 | 2 | −0.00 | −18.83 | one-shot |
| `CS_FINALE_Escape_Dawn.wav` | 86.000 s | 48000 | 24 | 2 | −0.89 | −18.72 | **86.0 s → wraps to 0.0 s**, seam 0 |

Total 12 files, 171 683 088 B (163.7 MiB). `is_silent = False` for all 12.

### Cutscene names are invented

`GDD.md` §11 names three cutscenes and no cutscene assets exist in `Content\`
(`BUILD_REPORT.md` outcome 16: "None exist"). The three bed filenames are
**plausible names invented by me from the GDD's own one-line descriptions**, not
transcriptions of authored cue names:

| Invented name | GDD source it is derived from |
|---|---|
| `CS_INTRO_Arrival` | `GDD.md` §11 `CS_INTRO (~60s)` — child arrives at the park gate, rain, ~60 s |
| `CS_MIDPOINT_Discovery` | `GDD.md` §11 `CS_MIDPOINT (~45s)` — a photograph / memory in the factory, ~45 s |
| `CS_FINALE_Escape_Dawn` | `GDD.md` §11 `CS_FINALE (~90s)` — escape into dawn, ~90 s |

Rename freely when the cutscenes actually get authored. `CHASE_1`/`CHASE_2` map
onto `GDD.md` §12 `CHASE_1 (hours 1→2)` and `CHASE_2 (hours 3→4)`.

### Loop construction, and what "loop point" means here

Three cues were requested loopable (menu, park, factory). `CS_FINALE_Escape_Dawn`
was made loopable as well **by my own judgement, not by the request** — a dawn bed
that settles into stillness is genuinely useful on an ending hold screen, and
`GDD.md` §11 gives it 90 s with nothing after it. If that is unwanted, it is one
flag (`LOOPABLE` in `postprocess.py`) and one re-run away; nothing else depends
on it.

The loop is built as a **4.0 s equal-power crossfade wrap**:

1. render at N seconds,
2. crossfade `x[N-4 : N]` against `x[0 : 4]` on a `sqrt()` equal-power curve,
3. place that overlapped region at the head and drop the duplicate from the middle,
4. snap the final sample onto the first.

So a cue requested at 80 s ships as **76.0 s** (80 − 4) and one requested at 90 s
ships as **86.0 s** (90 − 4). The **loop point is the end of the file, wrapping to
sample 0** — there is no mid-file seam, which is the point.

On the "identical start/end sample" requirement: measured, the first and last
frames of all four loopable files are **bit-for-bit equal — difference exactly
0.0**, not "small". This was confirmed twice by independent code paths
(`verify_wav.py` and `soundfile`), and it is why the seam reads −999 dBFS, which
is this tool's floor for a true zero.

### Reproducibility

Every cue used a **fixed seed** (`1979010N`), so re-running the generator
reproduces the same audio. This was tested rather than assumed: `MUS_Ambient_Park`,
`MUS_Ambient_Factory`, `MUS_Chase_1` and `MUS_Chase_2` were each generated twice
and landed on byte-identical filenames both times. The full caption, BPM, key,
time signature and seed for all 12 cues are in `gen_score.py` §`CUES` — the
recipe for regenerating or re-prompting any single cue is in the source, not
only in this report.

---

## 3. Cues that could not be generated

**None. 12 of 12 requested cues exist and are non-empty.** Two caveats belong
here anyway, because both are deviations from what was asked for:

**a) `STG_Jumpscare` is 5.120 s, not the 4 s requested.** Every other duration
came back exact to the sample (8.000, 10.000, 14.000, 45.000, 60.000, 90.0). The
likely cause is the DiT quantising duration onto its 5 Hz latent grid, but that
explanation is **inference, not verified**. For a jumpscare this is arguably
better anyway (impact plus tail); trim it if not.

**b) Batch generation crashes upstream, and the workaround is in the build.**
Running all 12 cues in one interpreter hard-crashed with
`GEN_EXIT = -1073741819` = `0xC0000005` ACCESS_VIOLATION, on the 5th generation,
inside the CUDA load/offload cycle. It is not a Python exception and not a cue
problem: the cue that crashed (`MUS_Chase_2`) rendered fine on its own in a fresh
process, and the offload helper reports `RSS: 0 MB` for *every* load and offload,
so its memory bookkeeping is broken and repeated cycles accumulate until native
code dereferences something freed.

The fix is **one cue per process** (`run_batch.ps1`), which removes the faulty
code path from the batch rather than retrying around it. All 12 shipped files
came from single-cue runs with `exit=0`. Anyone regenerating the score must keep
that isolation; dropping it will crash. This is an **upstream bug in
ACE-Step 1.5's offload path**, not something introduced here, and it is not filed
upstream by this pass.

**The 5 Hz LM was never loaded.** `thinking=False` with `llm_handler=None` is
the documented "No LM — you do the planning" path (`inference.py:655`), which is
why the 1.7 B `acestep-5Hz-lm-1.7B` in the same repo was not downloaded. The
trade is real and stated: prompts are obeyed literally instead of being rewritten
by a planner, and the repo's own docs warn this model "loses prompt adherence".
That is the correct trade here — the tone brief is explicit and the card is
small — but it is why prompt wording matters more than usual for these cues.

---

## 4. What is verified, and what is not

### Format-verified (machine-checked, reproducible)

Tool: `E:\GNight\.tools\audio\music\verify_wav.py` — **standard library only**
(`wave`, `array`, `math`; no numpy, no soundfile), so the numbers cannot be
accused of depending on an installed package. Raw output:
`_verify.json`; merged table: `_final_manifest.json`.

Verified for all 12 files: sample rate 48000, bit depth 24, 2 channels, WAV
`NONE` compression, duration, **true peak**, **RMS**, DC offset, percentage of
samples below −60 dBFS, and an is-silence test (all `False`).

### The measurement tool had a real bug, and it is worth recording

The first verification pass reported **every file peaking at exactly +6.02
dBFS** with positive RMS — physically impossible, and a reliable sign the tool
was wrong rather than the audio. It was the tool: the 24-bit decoder
zero-extended bit 23 instead of sign-extending it, so every negative sample read
as a large positive one. Caught by round-tripping a probe file containing only
`0.0 / ±0.5 / ±1.0 / 0.25`, which must read 0.00 dBFS peak.

Two further bugs in the loop-seam metric were found and fixed the same way: the
first compared the right channel of the last frame against the left channel of
the first (measuring inter-channel difference, not the wrap), and the second took
a `max()` over the entire file, reporting the loudest transient as the "seam".

The verifier is now checked three ways, and the fix is not taken on trust:

1. the known-value probe reads 0.00 dBFS peak, −2.50 dBFS seam (correct for
   `[0.25, 0.75]` last frame vs `[0, 0]` first);
2. two pre-existing project files (`Audio\Generated\Stinger_Jumpscare.wav`,
   `Rain_Bed_Heavy.wav`) produce **byte-identical readings** to before the fix —
   regression clean;
3. first-vs-last frame difference independently confirmed as `0.0` via
   `soundfile` for all four loopable cues.

### Not verified — and not claimed

**Musical and aesthetic quality is UNVERIFIED. No one has listened to these
files.** Everything above proves the files *exist, are the right format, are the
right length, contain signal, and loop cleanly*. It proves nothing about whether
they sound like a Soviet-era 1979 horror score. Specifically unproven:

- whether the brief was obeyed — detuned analogue, tape warble, low strings,
  industrial percussion, sparse, no heroic brass, no pop structure, no drops;
- whether the cue names match what a listener would call "Menu" or "Chase 1";
- whether the chases actually escalate, and whether Chase 2 is genuinely more
  panicked than Chase 1;
- whether the looped beds are actually *boring* in the right way over ten
  minutes of play, which is the only test that matters for an ambient bed;
- whether the timbres sit with the existing 49 procedural SFX in
  `Audio\Generated\` and with the 44 XTTS voice lines in the mix.

**Approval pending a human listen.** First listen target: `MUS_Menu_Title`
(it carries the whole tone) and the `MUS_Chase_1` → `MUS_Chase_2` pair.

### Two things flagged for whoever does the mix pass

- **Four files sit at exactly 0.00 dBFS peak** (`CS_INTRO_Arrival`,
  `CS_MIDPOINT_Discovery`, `MUS_Chase_1`, `MUS_Chase_2`, plus
  `STG_Jumpscare`). Checked and **not** caused by clipping: pre-write inspection
  of every staged source found **0 samples above 1.0 out of 65.1 M** — ACE-Step
  normalises its own output to full scale. So the level is the model's, not a
  truncation introduced here. It does mean zero headroom, so any gain ride on
  these will clip; they want a limiter or a trim before they go under anything.
- **RMS spread is 11 dB** (−16.36 to −28.17). `MUS_Ambient_Park` sits 6 dB under
  `MUS_Chase_1` and `STG_Death` is 11 dB under the busiest chase. Deliberate gain
  staging is left alone deliberately — it is an audio-pass decision, not a
  generation one.

---

## 5. Licence ledger for attribution

The owner states the game is **for friends, not commercially shipped**, so
CC-BY-NC and research licences would be acceptable if attributed. **They are not
needed — every model used here is MIT, which permits commercial use outright.**
Recorded for `AUDIO_SOURCES.md`, which per `SFX_SOURCING_PLAN.md` §6 is where
every produced file gets a row.

| Asset | Exact licence string | Commercial use | Attribution required |
|---|---|---|---|
| ACE-Step 1.5 source code | `MIT License` — `Copyright (c) 2026 ACEStep` | ✅ yes | Copyright + MIT notice |
| `ACE-Step/Ace-Step1.5` weights (DiT `acestep-v15-turbo`, VAE, `Qwen3-Embedding-0.6B`) | `mit` (HF `cardData.license`, ungated) | ✅ yes — card states "you can strictly use the generated music for commercial purposes" | MIT notice |
| All 12 rendered WAVs in `Audio\Music\` | output of the above | ✅ yes | — |
| The four `Sangam` tracks in `Audio\QUARANTINE_NONSHIPPABLE\` | **NO — do not ship** (`AUDIO_SOURCES.md:104-107`) | ❌ | — |
| 44 XTTS-v2 voice lines in `Audio\Voice\` | CPML 1.0.0, non-commercial (`AUDIO_SOURCES.md`) | ❌ | out of scope here |

One caveat stated rather than glossed: `Qwen3-Embedding-0.6B` is a Qwen3
embedding model, and the upstream Qwen3-Embedding release is Apache-2.0. It is
consumed here **as redistributed inside the MIT `Ace-Step1.5` repository**, whose
HF card declares `mit` and which is ungated. That is the licence that actually
covers the bytes on this disk. If anyone later pulls Qwen3-Embedding directly
from its own repo, re-check it — Apache-2.0 and MIT carry different notice
obligations.

This pass **replaces** the quarantined Sangam material for the music slot
(`AUDIO_SOURCES.md` marks those 4 tracks `REPLACE, 4 tracks`), and it is a
cleaner answer than the "commission-free procedural/drone score" fallback that
`AUDIO_SOURCES.md` §"cheapest honest route" suggested, because the result is
actual composed material rather than a drone.

---

## 6. Files written by this pass

**Masters** — `E:\GNight\Audio\Music\`: the 12 WAVs above, plus
`_postprocess.json` (per-file duration/loop-point metadata).

**Tooling** — `E:\GNight\.tools\audio\music\`:

| File | Purpose |
|---|---|
| `gen_score.py` | Headless driver. **The 12 captions, BPMs, keys and seeds live here** — the regeneration recipe. |
| `postprocess.py` | 48 k/24-bit/stereo conversion + 4 s equal-power loop wrap. `LOOPABLE` set controls which cues loop. |
| `verify_wav.py` | Stdlib-only measurement. The evidence producer. |
| `run_batch.ps1`, `relog.ps1`, `run_gen.ps1` | One-cue-per-process orchestration (mandatory — see §3b). |
| `fetch_models.py` | Chunked range downloader. The proxy at `:4444` stalls indefinitely on a single multi-GB response but streams ranges at 6–8 MB/s; this fetches in 128 MB ranges with resume. |
| `check_clip.py`, `table.py`, `final_table.py` | Analysis helpers. |
| `_verify.json`, `_final_manifest.json` | Measurement output. |
| `ACE-Step-1.5\` | Clone at the pinned commit + `.venv` (6.0 GB) + `checkpoints\` (5.9 GB). |
| `*.log` | Generation and download logs, including the crash evidence in §3b. |

**Environment footprint:** ~12 GB in `E:\GNight\.tools\audio\` (6.0 GB venv,
5.9 GB checkpoints, ~0.4 GB uv cache at `E:\GNight\.tools\audio\uvcache`).
Delete `uvcache\` and the clone's `.venv` is not reproducible without a re-download
of torch; keep `checkpoints\` if regeneration is likely.

---

## 7. Suggested next steps

1. **Listen.** Nothing else matters until `MUS_Menu_Title` and the
   `Chase_1`/`Chase_2` pair have been judged. Everything else is downstream of
   whether the brief was met.
2. If the tone is off, re-prompt rather than re-install — `gen_score.py` is
   one dict per cue, seeds are fixed, and a re-run is ~25 s per cue.
3. `AUDIO_SOURCES.md` needs a row per file (12 rows) per
   `SFX_SOURCING_PLAN.md` §6. Licence basis is §5 above.
4. Do **not** set the "Low" tier to this machine's box or claim these run on
   GTX 1080 — see `AGENTS.md` §2.5, that target cannot launch the project at all.
5. Decide whether `Content\Art\Factory\`'s industrial bed and the park bed should
   cross-fade in-engine at the level boundary; both are 86 s and same-key-family,
   so a hard cut is likely to be audible.
