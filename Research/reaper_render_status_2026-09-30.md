# REAPER production lane — render status 2026-09-30

**Lane:** objective #12 (production via REAPER + Halo Upmix + FabFilter).
**Owner of this file:** this lane only. Everything else was read-only.
**Date of measurement:** 2026-09-30. **Engine:** n/a (no UE, no build touched).
**All counts below were produced by commands run in this session.** Where a number
could not be established, it is marked `UNVERIFIED` with the reason.

---

## 0. Headline — the 23/30 premise is stale. Disk says 30/30.

| | Count |
|---|---|
| `.rpp` projects in `Audio\REAPER\_a8` | **30** |
| `.wav` files in `Audio\Rendered\A8_resplit` | **30** |
| Projects declaring a render target | **30** |
| Declared render targets **present** on disk | **30** |
| Declared render targets **missing** | **0** |
| `.wav` on disk that no project declares (orphans) | **0** |
| Zero-byte `.wav` anywhere under `Audio\Rendered` | **0** |
| `.reapeaks` under `Audio\Rendered` (peaks without audio) | **0** |
| Declared render targets with an **empty `data` chunk** | **0** |
| Declared render targets with **`data` size ≠ bytes on disk** | **0** |

The `23/30` figure traces to a single line:
`Research\outcome_audit_2026-09-29_final.md:395` — *"The REAPER 30-project render is
last counted at 23/30."* A stronger, now-false variant sits at
`Research\verify_wave2_claims_2026-09-29.md:185` — *"`Audio\Rendered\A8_resplit\` is
empty."* Both are **retired as of this report**: the directory holds 30 files whose
last write is **29.09.2026 05:11:06**, i.e. the batch finished *after* those documents
were written. Size on disk: **5 681 173 190 bytes (5.29 GB)**.

> **Recommendation:** correct those two lines. Per §2.4 of `AGENTS.md` a stale pointer is
> worse than no pointer — the next agent will re-derive `23/30` from them.

---

## 1. Ground truth — the 30 projects and their renders

All 30 projects sit in `E:\GNight\Audio\REAPER\_a8`, all named `A8_*`, all written
**29.09.2026 01:11:11**, and all declare `RENDER_FILE` into exactly two directories
(15 projects each):

* `E:\GNight\Audio\Rendered\A8_resplit\A8_16bit`
* `E:\GNight\Audio\Rendered\A8_resplit\A8_24bit`

Every project holds **one** track, and it is the same track in all 30:
`NAME CHAIN_7_1_4_12CH`, `NCHAN 12`, `FX 1`, `MAINSEND 1 0`
(`A8_MUSIC_MASTER_ARCHIVE_12CH_24b_12ch.rpp:100,119,120,124`).

Every project renders a custom range `RENDER_RANGE 0 0 601.620000 1 1000` (line 34).

### Measured inventory (RIFF-parsed; peak/RMS in dBFS)

Durations are internally consistent per source: **MUSIC 602.62 s**, **SFX_B1 128.65 s**,
**SFX_B2 84.99 s** — 10 files each, no drift.

| Project tag | 16-bit file | bytes | 24-bit file | bytes |
|---|---|---:|---|---:|
| MUSIC_STEREO_2ch | `A8_MUSIC_STEREO_48k_16b.wav` | 115 703 730 | `A8_MUSIC_STEREO_48k_24b.wav` | 173 555 250 |
| MUSIC_MONO_1ch | `A8_MUSIC_MONO_48k_16b.wav` | 57 852 210 | `A8_MUSIC_MONO_48k_24b.wav` | 86 777 970 |
| MUSIC_5_1_6ch | `A8_MUSIC_5_1_48k_16b.wav` | 347 109 810 | `A8_MUSIC_5_1_48k_24b.wav` | 520 664 370 |
| MUSIC_8CH_8ch | `A8_MUSIC_8CH_48k_16b.wav` | 462 812 850 | `A8_MUSIC_8CH_48k_24b.wav` | 694 218 930 |
| MUSIC_MASTER_ARCHIVE_12CH | `A8_MUSIC_MASTER_ARCHIVE_12CH_48k_16b.wav` | 694 218 930 | `A8_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav` | 1 041 328 050 |
| SFX_B1_STEREO_2ch | `A8_SFX_B1_STEREO_48k_16b.wav` | 24 701 498 | `A8_SFX_B1_STEREO_48k_24b.wav` | 37 051 902 |
| SFX_B1_MONO_1ch | `A8_SFX_B1_MONO_48k_16b.wav` | 12 351 094 | `A8_SFX_B1_MONO_48k_24b.wav` | 18 526 296 |
| SFX_B1_5_1_6ch | `A8_SFX_B1_5_1_48k_16b.wav` | 74 103 114 | `A8_SFX_B1_5_1_48k_24b.wav` | 111 154 326 |
| SFX_B1_8CH_8ch | `A8_SFX_B1_8CH_48k_16b.wav` | 98 803 222 | `A8_SFX_B1_8CH_48k_24b.wav` | 148 205 538 |
| SFX_B1_MASTER_ARCHIVE_12CH | `A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_16b.wav` | 148 205 538 | `A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav` | 222 307 962 |
| SFX_B2_STEREO_2ch | `A8_SFX_B2_STEREO_48k_16b.wav` | 16 318 290 | `A8_SFX_B2_STEREO_48k_24b.wav` | 24 477 090 |
| SFX_B2_MONO_1ch | `A8_SFX_B2_MONO_48k_16b.wav` | 8 159 490 | `A8_SFX_B2_MONO_48k_24b.wav` | 12 238 890 |
| SFX_B2_5_1_6ch | `A8_SFX_B2_5_1_48k_16b.wav` | 48 953 490 | `A8_SFX_B2_5_1_48k_24b.wav` | 73 429 890 |
| SFX_B2_8CH_8ch | `A8_SFX_B2_8CH_48k_16b.wav` | 65 271 090 | `A8_SFX_B2_8CH_48k_24b.wav` | 97 906 290 |
| SFX_B2_MASTER_ARCHIVE_12CH | `A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_16b.wav` | 97 906 290 | `A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b.wav` | 146 859 090 |

All 30 are **48 000 Hz PCM** (`WAVE_FORMAT_PCM`, audioFormat `0x0001`, fmtSize `16`),
channel counts 1/2/6/8/12 exactly as the project filename claims, and 6 projects per
channel configuration (`RENDER_FMT 0 <ch> 48000`).

A8_resplit window: **29.09.2026 01:13:57 → 05:11:06**.

### "Is it really a render?" — verified beyond file size

Size alone is not a render. I sampled **real PCM** from every file (5 windows at 10/30/50/70/90 %
through the `data` chunk, per-channel peak and RMS), then ran a **full-file scan** of the three
12-channel masters. Every file carries genuine signal. Example,
`A8_MUSIC_STEREO_48k_24b.wav` at 50 %: bytes `43 ff 1b | f9 ff cd` decode to +0.2184 / −0.3855
FS (**≈ −13.2 / −8.3 dBFS**), measured peak −11.5 / −11.4 dBFS, RMS −31.0 / −31.2 dBFS. The
16-bit sibling of the same material peaks −10.7 / −9.8 dBFS. Bit-depth parity confirmed; these
are audio, not zero-filled stubs.

> ### ⚠ Two instrument failures in this lane, recorded because both produced a confident false reading
>
> 1. **My first RIFF parser reported `data`-chunk size = 0 for all 30 files**, i.e. "30 dead
>    renders". Cause: I omitted the `blockAlign` field between `byteRate` and `bitsPerSample`,
>    so every chunk after `fmt ` was read 2 bytes out of phase. A hexdump of the raw bytes
>    refuted it immediately. Per `AGENTS.md` §2.4, a zero is not a finding until the instrument
>    is proven — this is that case.
> 2. **My first VST scan reported "0 VST3 directories installed"**, i.e. Halo Upmix and
>    FabFilter absent. Cause: `Get-ChildItem -Include *.vst3 -Directory -Depth` against a
>    literal root returned nothing. A second, differently-shaped scan found all 19 bundles.
>    "Installed" was never the finding; the scan was wrong.

---

## 2. Which renders are missing or corrupt — **by name: none**

- **Missing: 0.** Each of the 30 projects' `RENDER_PATTERN` + `RENDER_FILE` resolves to a real
  file, listed in §1. No partial name, no suffix drift, no off-by-one between `A8_*` and `GN_*`.
- **Corrupt: 0 by the structural tests.** 30/30 have a non-zero `data` chunk whose declared size
  equals the bytes actually present on disk.
- **Orphan peaks: 0.** No `.reapeaks` anywhere under `Audio\Rendered`.

The one render record that *looks* like a failure is stale, not current:

`_a8_render_log.txt:10` (and identically `_a8_bg_out.txt:9`, `_a8_render_results.json:24-28`)
report `SFX_B1_8CH_16b_8ch → NO_FILE(rc=4294967295) size=0`.
**The file exists now**: `A8_SFX_B1_8CH_48k_16b.wav`, 98 803 222 bytes, written
**29.09.2026 05:11:06** — the last artefact of the whole batch, and 33 minutes *after* the
log's own final line at `04:38:22`. Same for `SFX_B1_5_1_24b_6ch`, logged `DONE` at `04:38:22`
but written `05:08:26`.

Those two logs cover only the 10-project SFX_B1 batch (`=== run start: 10 projects, 2 concurrent`,
line 1) and were **superseded by a later run this log does not capture**. Which process wrote the
04:38–05:11 tail is `UNVERIFIED` — no log in `_a8` has a mtime after `04:38:22`.

One anomaly worth keeping: `SFX_B1_5_1_24b_6ch` took **7 970.8 s** against **~168 s** for every
sibling — a **47× outlier** (`_a8_render_log.txt:15`). Its output size matches the prediction
exactly, so it is not a truncated file, but that render consumed ~2 h 13 m and would dominate
any re-run's wall clock.

### Context (not part of the 30)

`Audio\Rendered` also holds the earlier generations, untouched: `A6_16bit` (15 files),
`A6_24bit` (15 files), **20 loose `GN_*.wav`** at the root, `gn_fold_*` fold-downs, and three
`EVIDENCE_inREAPER_*` renders. Total under `Audio\Rendered` = 95 `.wav`. None of these are
referenced by any `_a8` project.

---

## 3. REAPER live state — **not running**

| Probe | Result |
|---|---|
| `C:\Program Files\REAPER (x64)` exists | ✅ yes |
| `Get-Process -Name reaper` (twice, ~6 min apart) | ❌ **no process** |
| `reaper_get_project_summary` (MCP) | ❌ `MCP error -32001: Request timed out` |
| `reaper_get_track_count` (MCP) | ❌ `MCP error -32001: Request timed out` |

**Therefore: no open project, no project length, no track count, no live FX state can be
reported — REAPER is not running and the bridge has no host to talk to.** I did not launch it,
per the brief. `REAPER-wndpos.ini` and `REAPER.ini` were last written `29.09.2026 05:11:07`,
consistent with REAPER exiting immediately after the batch that produced the final render.

Everything in §4 below is therefore read from the **`.rpp` files on disk**, not from a live
session. That is a stronger source for "what the render chain contains" (it is exactly what the
renderer instantiated) but it cannot speak to plugin *runtime state*.

Install note: this is a **portable/secondary install** — there is **no `reaper.ini` inside
`C:\Program Files\REAPER (x64)`**. Real config lives at
`C:\Users\Ignat\AppData\Roaming\REAPER\`. Anyone diagnosing plugin load order must look there,
not in the install dir. There is also a `Reaper.bak` binary and **no `reaper-vst.ini`**; the
VST cache is `reaper-vstplugins64.ini` (9 839 B, 28.09.2026 07:47:49).

---

## 4. Is the 7.1.4 upmix actually configured? — Yes for MUSIC, **absent for SFX**

### 4.1 Installed on the machine (19 bundles, all real)

`C:\Program Files\Common Files\VST3\` → `FabFilter\` (14: Micro, One, Pro-C 3, Pro-DS, Pro-G,
**Pro-L 2**, Pro-MB, Pro-Q 4, Pro-R 2, Saturn 2, Simplon, Timeless 3, Twin 3, Volcano 3),
`NUGEN Audio\` (**NUGEN Halo Upmix 64bit.vst3**), `Soundtheory\` (Gullfoss, Gullfoss Live,
Gullfoss Master), `Zynaptiq\` (INTENSITY 2).

### 4.2 Registered with REAPER

`%APPDATA%\REAPER\reaper-vstplugins64.ini` — Halo and Pro-L 2 are **both registered and match
the GUIDs written in the projects**:

- `:25` `NUGEN_Halo_Upmix_64bit.vst3=…,1422640546{0CDBB66985D548A94E47415555505830,NUGEN Halo Upmix (NUGEN Audio)`
- `:31` `FabFilter_Pro_L_2.vst3=…,1938458649{AFD92F729A0447B7B5E8D1D568DEA985,Pro-L 2 (FabFilter)`
- `:42` `Gullfoss_Master.vst3=…`, `:40` `INTENSITY_2_VST3.vst3=…`

The GUID `{0CDBB669…}` is byte-identical to the one inside every A8 project, so the projects
resolve to these exact installed binaries. **No purchase is implied or needed.**

### 4.3 Actually in the render chain — the load-bearing distinction

Every project has a single `<TRACK>` whose FX chain contains, in order:

**MUSIC (10 projects — all 5 FX present):**
`Gullfoss Master` → `Pro-L 2` → `INTENSITY 2` → **`NUGEN Halo Upmix`** → `Pro-L 2`

**SFX_B1 + SFX_B2 (20 projects — 4 FX, Halo Upmix ABSENT):**
`Gullfoss Master` → `Pro-L 2` → `INTENSITY 2` → `Pro-L 2`

| | MUSIC | SFX_B1 | SFX_B2 |
|---|---:|---:|---:|
| Projects | 10 | 10 | 10 |
| **Halo Upmix present** | **10** | **0** | **0** |
| FabFilter Pro-L 2 instances | 2 each | 2 each | 2 each |
| `BYPASS 1` anywhere | none | none | none |

- Halo Upmix is **instantiated, not bypassed** — `BYPASS 0 0 0` at
  `A8_MUSIC_MASTER_ARCHIVE_12CH_24b_12ch.rpp:187`, immediately before the `<VST>` at `:188`.
- It carries a **full serialised NUGEN preset** (base64 state `:189-235`, decoding to a NUGEN
  preset document with `AmbisonicFormat="0"`, `ExcludeLfe="1"`, `IncludeRearRounds="0"`,
  `MonitoUpMix="1"`, monitor trim ≈ −0.78 dB). This is a used plugin, not an empty stub.
- **Zero** `BYPASS 1` flags across all 30 projects — nothing in any chain is switched off.

### 4.4 🔴 The finding that matters: the SFX masters are not a 7.1.4 upmix

Full-file per-channel scan of the three 12-channel masters (every frame of the `data` chunk,
24-bit, peak/RMS dBFS):

```
A8_MUSIC_MASTER_ARCHIVE_12CH_48k_24b.wav   (12ch, all 12 channels carry signal)
 ch1 -6.9/-27.1   ch2 -7.0/-27.7   ch3 -23.2/-44.3  ch4 -22.7/-42.8
 ch5 -15.1/-43.8  ch6 -15.4/-44.3 ch7 -25.0/-57.8  ch8 -24.9/-58.8
 ch9 -17.4/-39.9  ch10 -17.7/-40.1 ch11 -30.8/-58.1 ch12 -30.9/-58.2

A8_SFX_B1_MASTER_ARCHIVE_12CH_48k_24b.wav  (12ch, ONLY ch1+ch2)
 ch1 -7.6/-28.1   ch2 -7.6/-28.1   ch3..ch12  NO NON-ZERO SAMPLE

A8_SFX_B2_MASTER_ARCHIVE_12CH_48k_24b.wav  (12ch, ONLY ch1+ch2)
 ch1 -7.3/-25.8   ch2 -7.3/-25.8   ch3..ch12  NO NON-ZERO SAMPLE
```

`-240.0` is my clamp floor (`20·log10(1e-12)`) reached identically by **both** peak and RMS
across the entire file — i.e. every sample is exactly zero. This is not a quiet bed; it is
digitally empty.

So:

- **MUSIC** is genuinely spatialised across 12 channels (though the height layer, ch11/ch12, is
  ~24 dB below the front and may be inaudible in practice).
- **Both SFX beds are a stereo pair in L/R and nothing else.** 10 of 12 output channels are empty.
  Since Halo Upmix is *absent* from all 20 SFX projects, this is explained: no upmixer was ever
  asked to place the SFX into the 7.1.4 bed.

This propagates to every SFX downmix, which is why `A8_SFX_B1_5_1_48k_24b.wav` has signal in only
2 of 6 channels and `A8_SFX_B1_8CH_48k_24b.wav` in only 2 of 8.

### 4.5 Secondary defect: no speaker layout is stored in the deliverable WAVs

Every A8 file is `WAVE_FORMAT_PCM` with **fmtSize = 16** — verified by hexdump
(`52 49 46 46 … 66 6d 74 20 | 10 00 00 00 | 01 00 | 02 00 | 80 bb 00 00 …`). A 16-byte `fmt `
chunk has **no `wChannelMask` field and no channel-order GUID**; `WAVE_FORMAT_EXTENSIBLE`
(0xFFFE) is required to carry one, and it is not used. Chunk walk finds only `fmt `, `bext`,
`data`.

Consequence: a 12-channel 7.1.4 archive master ships with **no declared speaker layout**. Any
player, NLE, DAW or game importer must *guess* whether ch7/ch8 are Lrs/Rrs or LFE+… and whether
ch11/ch12 are the height layer. For an external 7.1.4 deliverable this is a real interoperability
hole, and it is separate from §4.4.

**Recommendation:** write the 12-channel masters as `WAVE_FORMAT_EXTENSIBLE` with
`wChannelMask = 0x63F` (FL|FR|FC|LFE|BL|BR|SL|SR|FLC|FRC|SLVC|SRVC = 7.1.4 Ambisonics order).
Do the same for the 8-channel files with `0x63F`-without-height → `0x33F`.

*(Cross-check, `UNVERIFIED` — engine side: `AGENTS.md` records UE `SPEAKER_Count = 8` as a hard
ceiling, so in-engine 7.1.4 remains impossible and this stays an external deliverable. I did not
re-derive that in this session; no engine file was read.)*

---

## 5. Highest-value next action

**There is nothing to get from 23/30 to 30/30 — it is already 30/30 on disk, all structurally
complete and all carrying real audio.** Any plan premised on "render the 7 missing projects"
would overwrite 7 good masters for no gain. The framing needs updating before work is scheduled.

The single highest-value remaining action in this lane is therefore:

> **Decide and implement the SFX bed's position in the 7.1.4 field, then re-render only the 20
> SFX projects.** Right now `A8_SFX_B1_MASTER_ARCHIVE_12CH_*.wav` and
> `A8_SFX_B2_MASTER_ARCHIVE_12CH_*.wav` have 10 of 12 channels digitally empty, and all 20 SFX
> projects lack Halo Upmix entirely. Fixing that is what actually makes the external 7.1.4
> deliverable real; nothing else in this lane moves the needle.

**Automatable or human?**

| Step | Via reaper MCP | Needs a human |
|---|---|---|
| Launch REAPER | ✗ no tool for it | **yes** — or detached `Start-Process` |
| Open project | ✅ `reaper_open_project` | — |
| Add Halo Upmix to the 20 SFX chains | ✅ `reaper_track_fx_add_by_name` | — |
| Confirm the upmix input layout / bed routing is what a 7.1.4 mix should be | ✗ | **yes — creative + aural** |
| Re-render the 20 SFX projects | ✅ `reaper_render_project` (needs `overwrite=True`; **will overwrite masters**) | must authorise |
| Write `WAVE_FORMAT_EXTENSIBLE` + `wChannelMask` (§4.5) | ✗ no render-format-config tool exists | **yes — REAPER render dialog** |
| Decide whether SFX *should* occupy channels 3–12 at all | ✗ | **yes** |

**Sequencing recommendation, cheapest first:**

1. **Answer one question before touching anything:** is "SFX in L/R only" a deliberate creative
   choice (SFX beds are mono-ish and diffuse, and spatialising them would hurt) or an oversight?
   The music master proves the pipeline *can* fill 12 channels, so nothing technical blocks it —
   this is a decision, not a capability gap. **This needs a human ear.** Note the project's own
   standing rule: no one has yet listened to these renders, so a log field or a level meter is not
   evidence here.
2. **If it is an oversight:** add Halo Upmix to the 20 SFX chains, set the bed, re-render, and
   re-run this lane's full-file channel scan. Budget for the `SFX_B1_5_1_24b` outlier — 7 970 s
   for that one file previously; a full 20-project re-render is hours, not minutes. Run it
   **detached**, never inline.
3. **Either way,** fix §4.5 (`WAVE_FORMAT_EXTENSIBLE` + `wChannelMask`) on the 12- and 8-channel
   deliverables — it is independent of the SFX decision and cheap.
4. **Retire the two stale doc lines** from §0 so the next lane does not re-derive `23/30`.

**Guardrails for whoever executes:** rendering would overwrite masters, so snapshot
`A8_resplit` first. `REAPER-wndpos.ini` shows REAPER last ran to `05:11:07`; nothing about the
current instance may be assumed. And per `AGENTS.md` §2.3-style discipline, this lane is the
**only** one allowed to touch REAPER in its wave — the editor lane and this lane must not run
concurrently.

---

## 6. What I could not establish, and why

| Item | Status | Reason |
|---|---|---|
| REAPER's open project / length / track count / live FX | **UNVERIFIED** | REAPER not running; both MCP probes timed out. Not launched, by instruction. |
| Halo Upmix's *internal* routing mode at render time (7.1.4 bed vs Ambisonic vs stereo path) | **UNVERIFIED** | Only the serialised preset blob is readable offline; it contains `AmbisonicFormat="0"` and `ExcludeLfe="1"` but the definitive mode is plugin runtime state. Needs REAPER open. |
| Which process wrote the 04:38→05:11 renders | **UNVERIFIED** | No log or script in `_a8` has an mtime after `04:38:22`. |
| Whether "SFX in L/R only" is intended | **UNVERIFIED — needs a human** | Creative decision; requires listening. |
| UE's `SPEAKER_Count = 8` ceiling | **UNVERIFIED this session** | Carried from `AGENTS.md`; no engine file read, no engine launched. |
| Whether the 6/8-channel renders are true folds or channel-drops | **PARTIAL** | The 12-channel inputs are `CHAIN_7_1_4_12CH` and the renders request `RENDER_FMT 0 <n> 48000`; the mapping REAPER applies on channel reduction is not recoverable offline. The sparse SFX results are consistent with **either**. |

---

## 7. Method note

Read-only throughout. Nothing was rendered, no `.rpp` modified, no project opened, no REAPER
process launched, no engine or build touched. The only file written is this report.
All WAV figures come from parsing RIFF chunks directly with
`System.IO.BinaryReader`, cross-checked against raw hexdumps; all project figures come from
`[System.IO.File]::ReadAllLines` with explicit line numbers. No `Select-String -AllMatches`
counts, no `Measure-Object -Line` line counts, and no `rg` — per `AGENTS.md` §2.4, all of which
under-report on this machine.
