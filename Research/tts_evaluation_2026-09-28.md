# TTS evaluation — Night with Grandpa

**Date:** 2026-09-28 · **Author:** TTS/Audio lane · **Scope:** `Audio/Voice/` voice pack only
**Authority for legality & fit:** `E:\GNight\music and tts.txt` (read first; deviations recorded in §3)
**Baseline for comparison:** `E:\GNight\Audio\Voice\TTS_REPORT.md` (read first)

## Verdict in one paragraph

**Switch to VoxCPM2 — but not as a straight swap, and the "тс-с-с" must be replaced procedurally.**
VoxCPM2 (`openbmb/VoxCPM2`, **Apache-2.0**) is the first model tested that is simultaneously (a) permissively
licensed, (b) natively 48 kHz, (c) RU+EN, and (d) **voice-compatible with the existing Grandpa** — measured
F0 ratio **1.003** against the shared Silero reference vs XTTS's 1.014, and MFCC cosine **0.9578** to the
shipped render. It fixes **8 real XTTS defects** and introduces **4 of its own**, and it halves the
DC-offset fault. It is not a landslide: on the full 44 lines mean WER goes 8.89% → 7.03%. Chatterbox (MIT)
was rendered on all 44 lines and is **worse than the baseline on every axis** (WER 23.96%, a 275%-WER
hallucination, +3.5 dB pitch drift on Grandpa) — do not adopt. IndexTTS-2.5, which the source doc's
leaderboard ranks first, **cannot speak Russian** and is excluded. The `grandpa_01` "Тс-с-с" fails on
every TTS tested and is best synthesised directly.

---

## 1. What was actually installed and run

All three packs were rendered from **the same 6 Silero reference clips** (`Audio\Voice\silero_backup\`)
that `gen_xtts.py:44-48` declares as `REF`, using the same `finish()` post-chain as the shipped pack
(15 ms fades, 1.05 s floor, peak 0.85) and the same text list. That is what makes the A/B honest.

| | VoxCPM2 | Chatterbox Multilingual | XTTS-v2 (baseline) |
|---|---|---|---|
| Repo | `openbmb/VoxCPM2` | `ResembleAI/chatterbox` | `coqui/XTTS-v2` |
| Package | `voxcpm` 2.0.3 | `chatterbox-tts` 0.1.7 | `coqui-tts` 0.27.5 (existing `.tts`) |
| Params | 2 B + 359 MB AudioVAE | 0.5 B + s3gen | 467 M |
| Licence | **Apache-2.0** — HF tag + real `LICENSE` at `github.com/OpenBMB/VoxCPM` | **MIT** — HF tag only; upstream GitHub `LICENSE` returns **404** | CPML 1.0.0 — non-commercial |
| Commercial | **Yes** (README: "free for commercial use") | Yes (per tag) | No |
| Weights on disk | 4.73 GB | ~3 GB | pre-existing |
| **Native output SR** | **48 000 Hz — native** | 24 000 Hz | 24 000 Hz |
| Resample needed | **none** | librosa 24k→48k | torchaudio 24k→48k |
| **VRAM peak** | **5.51 GiB** | **3.24 GiB** | ~5 GiB (reported) |
| RTF (measured) | **≈6.1** (631 s for 104.0 s audio) | **≈0.86** (117 s for 135.3 s audio) | n/a |
| Rendered | **44/44, 0 failed** | **44/44, 0 failed** | (shipped 44) |
| Model load | 24.3 s | 8.6 s (after 818 s first-time download) | — |
| Python / torch | 3.11.16, torch 2.6.0+cu124, transformers 5.17.0 | 3.11.16, torch 2.6.0+cu124, transformers 5.2.0 | 3.13, torch 2.6.0+cu124 |

**VoxCPM2's 48 kHz is a hard engineering win, verified two ways.** (1) Its own
`config.json` declares `audio_vae_config.sample_rate = 16000` (internal latent rate) and
`out_sample_rate = 48000` (AudioVAE V2 super-resolution). (2) The measured F0 of its Grandpa renders is
78–85 Hz against a 78 Hz reference; had the 48 kHz label been wrong and the data actually 24 kHz, F0
would have doubled to ~156 Hz. It did not. **The other two models both require a resample**, which is a
generation of lost content and a chance to alias sibilants — exactly where the "тс-с-с" lives.

**Machine note that shaped the test, stated precisely.** `UnrealEditor.exe` (PID 52648) was **running
throughout**, and `nvidia-smi` reported **3174 MiB of 8192 MiB used**. That figure is the *whole desktop*
— UE5 plus ve desktop, EdgeWebView, RustDesk, the Epic overlay and others — not UE5 alone; this is a WDDM
system and per-process VRAM reads back `[N/A]`, so it cannot be attributed. Free headroom was therefore
roughly **5.0 GiB**. VoxCPM2's measured torch peak was **5.51 GiB** and it completed **44/44 with zero
OOM**, but the fit was genuinely tight: torch's `max_memory_allocated` excludes the CUDA context and
allocator fragmentation, so real device use was plausibly ~6.2–6.5 GiB, and it succeeded only because
Windows can page the desktop's share. **Treat 5.5 GiB as the practical ceiling on this machine while the
editor is open.** Models needing materially more — IndexTTS-2.5 at 6.0–7.6 GB, Qwen3-TTS 1.7B at ~6 GB —
were not attempted and would likely need the editor closed. Closing the editor is not this lane's call
(`AGENTS.md` §2.1: the editor is a single shared resource owned by the main thread).

## 2. The A/B, measured

**Method.** All 44 lines × 3 packs = 132 renders measured with `.tools\tts\measure.py`:
duration, SR, channels, subtype, peak/RMS dBFS, DC offset, clipped-sample count, lead/trailing/interior
silence, longest silent run. ASR via `faster-whisper` **`small`, CPU, float32** (the same `whisper-small`
weights the shipped audit used, kept on CPU so the 2.9 GiB stayed available to the TTS model and so the
metric matches `Audio\Voice\_asr_audit.json`). Two metrics: `sim` = the shipped `difflib.SequenceMatcher`
ratio, for direct comparability with the old audit; `WER` = true Levenshtein word error rate, because
SequenceMatcher flatters short strings. Interjections are excluded from scoring.

### 2.1 Headline, all 44 lines

| pack | mean WER | median WER | WER = 0 | mean sim | sim < 0.9 | RMS spread | max abs DC | clip | 48k/mono/PCM16 |
|---|---|---|---|---|---|---|---|---|---|
| **XTTS-v2 (shipped)** | 8.89 % | 0.00 % | 32/43 | 0.9619 | 5 | 6.76 dB | **0.01170** | 0 % | all pass |
| **VoxCPM2** | **7.03 %** | 0.00 % | **35/43** | **0.9808** | **3** | 7.62 dB | **0.00303** | 0 % | all pass |
| **Chatterbox** | 23.96 % | 0.00 % | 25/43 | 0.9330 | 9 | 12.07 dB | 0.01648 | 0 % | all pass |

### 2.2 Per character (mean WER)

| character | XTTS-v2 | VoxCPM2 | Chatterbox |
|---|---|---|---|
| **grandpa** (the antagonist — 15 scored) | 16.22 % | **10.67 %** | 31.22 % |
| **grandma** (8) | 4.17 % | **0.00 %** | 43.25 % |
| **ignat** (20) | 5.28 % | 7.11 % | 10.79 % |

VoxCPM2's win is concentrated exactly where the brief said it mattered — **Grandpa** — and it is a
regression on Ignat. That split matters for the decision.

### 2.3 The four designated test lines

Same text, same reference clip, same post-chain.

| line / text | XTTS-v2 | VoxCPM2 | Chatterbox |
|---|---|---|---|
| `grandpa_01` "Тс-с-с…" *(threat whisper)* | 1.56 s · sim 0.174 · WER 100 % — ASR heard **"СПОКОЙНАЯ МЕЛОДИЯ"** *(calm melody)* | 1.15 s · sim **0.800** · WER 100 % — ASR heard **"ТССС!"** | 1.05 s · sim 0.727 — "Тсссс!" |
| `grandpa_03` "Иди сюда, милый. Не бойся." *(tender)* | 3.00/4.28 s · EN 1.000, **RU 20 %** ("милый **тар**" hallucination) | 1.70/1.53 s · **both 1.000** | both 1.000 |
| `grandpa_08` "Шесть утра? Не дождёшься." *(threat)* | 2.83/3.75 s · RU 1.000, **EN 20 %** — *"You won't **lose** to see it"* (real mispronunciation) | 2.70/2.46 s · RU 1.000, **EN 10 %** — "6 a.m.?" (numerals only, effectively correct) | EN 30 % |
| `grandma_01` "Игнаточка, солнышко…" *(calm narrator)* | 3.97/4.32 s · both **1.000** | 3.12/3.35 s · both **1.000** | EN 1.000, **RU 28.6 %** ("И гнаточка") |

### 2.4 Error inventory — what VoxCPM2 fixes and what it breaks

This is the part a leaderboard cannot tell you. Transcripts are in
`Audio\Voice_Upgrade\_ab_data\meas_*.json`.

**Real XTTS defects VoxCPM2 fixes (8):**

| line | XTTS-v2 said | VoxCPM2 says |
|---|---|---|
| `grandpa_08_en` | "You won't **lose** to see it" | "You won't **live** to see it" |
| `grandpa_07_en` | "**Stark** in the workshop" | "It's **dark** in the workshop" |
| `grandpa_06_ru` | "промок**ри**" (50 % WER) | "промокл**и**" |
| `grandpa_03_ru` | "милый **тар**" (hallucination) | exact |
| `grandpa_07_ru` | "**С** цеху, темно" | exact |
| `grandma_03_ru` | "…в шкафу **понто я**" (33 %, hallucination) | exact |
| `ignat_05_ru` | "…сапоги **понёли**… **тоняя**" (hallucination) | exact |
| `ignat_01_en` | "Grandpa, **then** is that you?" | exact |

**Real VoxCPM2 defects it introduces (4):**

| line | VoxCPM2 says | note |
|---|---|---|
| `grandpa_02_en` | "Little **Ignite**" | **name mispronunciation** — worst kind, it's the protagonist's name |
| `ignat_03_ru` | "Да, **6** утра. Всего **6** часов" | **numerals spoken instead of words** + spurious "Да," |
| `ignat_06_ru` | "**Корусей** крутится" | garbled "Карусель" |
| `ignat_09_en` | "pick up, **ha**, please pick up" | spurious syllable |

**Not TTS errors — ASR/reference artifacts (so not a model signal):**
- `ignat_10_ru` — 33.3 % on **both** XTTS-v2 and VoxCPM2, with byte-identical intent: Whisper writes
  "Полвека" as "**пол века**". Pure orthography. (Chatterbox is 50 % here, but for a *different* reason —
  it also garbles "**кожи**" into "**кажи**", which is a real error and is counted as one.)
- `ignat_04_en` 22.2 % on all three — "never **point** it" vs "never **pointed** at". Tense normalisation.

**Net: 8 real XTTS defects fixed, 4 VoxCPM2 defects introduced.** All eight of XTTS's are the dramatic kind
(a word rendered as a *different* word, in the antagonist's threat lines); three of VoxCPM2's are the
mild kind (a proper noun, numerals, one garble) and one (`grandpa_02_en` "Ignite") is the same severity
class as XTTS's "lose for live". **The exchange is favourable, not overwhelming.**

### 2.5 Voice identity — the constraint that decides this

All three packs clone the *same* Silero reference, so any divergence is the model's doing.
Measured with `.tools\tts\voice_identity.py` (librosa `yin` F0 + mean-MFCC cosine, c0 dropped).

Grandpa's design register, confirmed by measurement — the reference clip itself:
`grandpa_04_ru` **77.7 Hz**, `grandpa_04_en` **78.5 Hz** (matches `TTS_REPORT.md`'s stated `eugene` 88 Hz
at −3 st). Ignat RU 134.3 Hz, EN 250.4 Hz; Grandma RU 222.3 Hz, EN 226.7 Hz.

**Grandpa, n = 16 lines:**

| pack | F0 ratio vs ref (mean) | range | MFCC cos to ref | **MFCC cos to shipped XTTS** |
|---|---|---|---|---|
| XTTS-v2 | 1.014 | 0.907 – 1.294 | 0.9415 | — (is the reference point) |
| **VoxCPM2** | **1.003** | 0.814 – 1.274 | 0.9394 | **0.9578** |
| Chatterbox | **1.109** | 0.894 – **1.475** | 0.9340 | 0.9532 |

**Reading.** VoxCPM2 sits on Grandpa's pitch **as accurately as the model that defined it** (1.003 vs
1.014) and its timbre embedding is **0.958**-cosine to the shipped renders — the character asset has not
moved. Chatterbox, by contrast, **rises in register** across Grandpa's lines, up to **+47 %** (115.8 Hz vs
78 Hz on `grandpa_06_en`) — a 1.5× pitch excursion is a *different old man*. That alone disqualifies it
for a character whose identity must be constant between builds.

### 2.6 The "Тс-с-с" — measured, and why no TTS fixes it

A hush is not a linguistic utterance, so ASR cannot score it and `.tools\tts\tsss_analysis.py` measures
physics instead. `fric>4k` = share of energy above 4 kHz (a real sibilant sits high). Analysis is on
**content only** — `finish()` zero-pads short files to a 1.05 s floor and the pad silently corrupts every
ratio (this is why Chatterbox's `grandpa_01_ru` shows 0.35 s of digital silence).

| source | content | pad | fric>4k | voiced | peaks | ASR heard |
|---|---|---|---|---|---|---|
| XTTS-v2 (shipped) | 1.50 s | 0.12 | 0.250 | 0 % | 2 | "СПОКОЙНАЯ МЕЛОДИЯ" |
| VoxCPM2 | 1.09 s | 0.15 | **0.042** | 0 % | 4 | "ТССС!" |
| Chatterbox | 0.77 s | 0.35 | 0.795 | 0 % | 3 | "Тсссс!" |
| **procedural** (no TTS) | 0.87 s | 0.11 | **0.838** | 0 % | 4 | — |

**VoxCPM2's higher `sim` (0.174 → 0.800) is an ASR win, not proof of a good sibilant.** Its `fric>4k` is
0.042 — the *lowest* of the three, i.e. the energy is not in the sibilant band at all. Whisper is
pattern-matching the rhythm of three hisses. `TTS_REPORT.md` claims the shipped RU hush "was verified as a
single sustained fricative by envelope shape"; the fricative-band measurement here (0.250) and the
"calm melody" transcript both contradict that. **Treat that claim as retracted.**

`Voice_Upgrade\procedural\grandpa_01_ru.wav` is a deterministic stand-in: tongue-teeth click → two
sibilant releases, band-passed 3–11 kHz with falling tilt, 78 Hz growl underneath for the wet register,
wet room floor, 15 ms fades, peak 0.85, 48 kHz mono PCM_16. `fric>4k` = **0.838**, 4 events, no padding.
Script: `.tools\tts\procedural_tsss.py` (seed 1979 — bit-reproducible).

### 2.7 A pipeline defect shared by all three packs

`finish()` **peak-normalises to 0.85, it does not loudness-normalise.** Result: per-character mean RMS
runs −17.2 (Grandma) to −18.9 (Grandpa) dBFS in the shipped pack — Grandma sits ~1.7 dB above Grandpa in
**every** pack, and the all-lines spread is 6.76 dB (VoxCPM2 7.62 dB, Chatterbox 12.07 dB). Lines will jump
in volume in-engine. This is **not a model choice** and is fixable in post for whichever pack wins
(`pyloudnorm` is already installed as a Chatterbox dependency; −23 LUFS or per-character RMS match).

### 2.8 Neither candidate is deterministic — which constrains how the pack may be maintained

The 2-line pilot and the 44-line run used **identical parameters and identical reference clips**, so any
difference is sampling noise. It is not small (`.tools\tts\reproducibility.py`):

| line | VoxCPM2 pilot → full | Chatterbox pilot → full |
|---|---|---|
| `grandpa_08_ru` | 1.73 s → 2.46 s (**+42.3 %**) | 2.80 s → 1.82 s (−35.1 %) |
| `grandpa_01_en` | 1.05 s → 1.47 s (+39.6 %) | 1.82 s → 1.66 s (−8.8 %) |
| `grandpa_01_ru` | 1.05 s → 1.15 s (+9.9 %) | 1.28 s → 1.05 s (−17.8 %) |
| `grandpa_08_en` | 2.82 s → 2.70 s (−4.3 %) | 2.08 s → 2.74 s (+31.5 %) |

Waveform deltas are 1.4–4.9 dB RMS — different realisations, not bit-different copies of one realisation.
XTTS-v2 is the same class of model and `TTS_REPORT.md` documents its own temperature sweeps, so the
shipped pack is almost certainly non-deterministic too.

**Consequence for the voice-identity requirement.** "Held constant between builds" cannot be delivered by
the *generator* — only by the *artefact*. The committed 44 WAVs are the character asset of record; the
model is a means of producing them once. Re-running the script is **not** a safe way to "fix one line",
because it silently redraws the other 43. Any regeneration must be per-line, into a scratch directory,
and must be A/B'd before it replaces anything.

## 3. Licence ledger

| model | authority | verdict for *this* project | evidence |
|---|---|---|---|
| **VoxCPM2** | Apache-2.0 | **permissive, commercial OK, attribution** | HF tag `license:apache-2.0`; README "Apache-2.0 license, free for commercial use"; real `LICENSE` (HTTP 200, "Apache License") at `github.com/OpenBMB/VoxCPM`. **Caveat: no `LICENSE` file inside the HF repo itself** — provenance rests on metadata + upstream. |
| **Chatterbox** | MIT | permissive, **weaker provenance** | HF tag `license:mit` only. Upstream `github.com/resemble-ai/chatterbox/LICENSE` → **HTTP 404**. No licence text anywhere. Do not ship on this alone. |
| XTTS-v2 (shipped) | CPML 1.0.0 | non-commercial; acceptable for friends, **must be attributed** | HF tag `license:other`; `TTS_REPORT.md` §Notes. |
| **IndexTTS-2.5** | bilibili Model Use | **EXCLUDED — no Russian** | `language: [zh, en, ja, es, ar]` in both the card front-matter and the README. Also 22.05 kHz (a third resample) and ~6 GB VRAM. |
| Pocket TTS | **CC-BY-4.0, not MIT** | doc correction | HF tag `license:cc-by-4.0`. The source doc says "MIT". CC-BY-4.0 is commercial-with-attribution, so the practical verdict is unchanged — but the doc is wrong. |
| Kokoro 82M | Apache-2.0 | narrator-only; **cannot clone** | tag `apache-2.0`. Excluded from the voice-identity axis by construction. |
| Breeze TTS 2 | NC | not attempted | doc flags no Dockerfile for sm_86; ~7.7 GB eager exceeds free VRAM. |

**Two further corrections to `music and tts.txt`:**
1. The VoxCPM2 repo is **`openbmb/VoxCPM2`**. The obvious-looking `openai-mtl/VoxCPM2` returns **HTTP 401**.
2. IndexTTS-2.5's licence is **more permissive than the doc says.** The doc marks it "❌ prior written auth".
   The actual bilibili text permits commercial use below 100 M MAU **or** RMB 1 bn revenue, and only
   requires a separate licence above that; it separately bans using it to improve any AI model. Irrelevant
   here — it is excluded on Russian, not on licence.

## 4. Recommendation

### 4.1 Adopt VoxCPM2 as the generator. Do not delete the XTTS pack.

**Why, on evidence:** lower mean WER (7.03 % vs 8.89 %), more perfect lines (35/43 vs 32/43), highest mean
similarity (0.9808), **lowest DC offset by 4×**, 8 real defects fixed vs 4 introduced, and it holds
Grandpa's register as accurately as the model that established it (F0 ratio 1.003, MFCC 0.9578 to the
shipped render). Decisively, it is **Apache-2.0** — it removes the CPML non-commercial obligation from the
generator entirely, which matters the moment this is ever shown outside a friend group.

**The voice-identity constraint is satisfied, and that is the whole reason to switch rather than stay.**
Grandpa's voice is a character asset. A model that changes his timbre between builds is worse than a
worse-sounding model held constant. VoxCPM2 is the only candidate that is both better *and* measurably
the same voice. Chatterbox is the counter-example that makes the rule concrete: MIT, 0.5 B, 3× faster,
half the VRAM — and it moves Grandpa's pitch up to +47 %. **Reject it on identity, not on speed.**

**Why not just stay on XTTS-v2?** It is defensible — it is 2 points of WER worse and its failures are
auditable. The case for moving is licence, plus the fact that its worst failures are *in the antagonist's
threat lines* ("lose" for "live", "Stark" for "It's dark"). The case against moving is entirely
`grandpa_02_en` ("Ignite") and Ignat's small regression.

### 4.2 Do this, in order

1. **Listen to `Voice_Upgrade\voxcpm2\` before anything else.** 8 files, 44 lines available. Specifically
   `grandpa_02..08_en/ru` back to back against the shipped versions. If Grandpa's timbre reads as *not*
   the same old man, stop — the MFCC proxy is coarse and the ear wins.
2. **Re-render `grandpa_02_en`** with a spelling hint ("Little Ignat" → try `Игнаточка` prompt, or lower
   `cfg_value`, or `prompt_text` continuation mode) until "Ignite" is gone. **Non-negotiable** — the
   protagonist's name must not be mangled.
3. **Adopt `Voice_Upgrade\procedural\grandpa_01_ru.wav`** for the "Тс-с-с" and write an English twin
   (currently skipped by ASR as an interjection, so unmeasured — it needs the same treatment). Do not
   source this line from any TTS.
4. **Add a text-normalisation pre-pass** for numerals: `ignat_03_ru` came out as "6 утра" because the
   model spoke digits. Spell out numbers before synthesis.
5. **Add a loudness pass** (§2.7) — per-character RMS match or −23 LUFS. Independent of model choice.
6. **Re-cut `subtitles.json` / `.srt`.** The VoxCPM2 pack totals **104.02 s** against the shipped
   **138.46 s** — a **34 s / 25 %** shortening, and per-line deltas are large (`grandpa_04_ru` 5.93 → 2.36 s).
   The shipped subtitle timings are built on XTTS durations and will desync. `subtitles.json` carries
   `dur_ru`/`dur_en` per line, so this is a regeneration, not a hand edit.
7. **Freeze the renders.** Per §2.8 the generator is non-deterministic (up to **±42 %** in duration on one
   line), so treat the 44 WAVs as the asset of record and never re-run the script across the whole pack.
   Pin the model revision by SHA when committing.

### 4.3 What a full 44-line re-generation costs

**Measured, not estimated** — I rendered all 44 with VoxCPM2.

| step | time | note |
|---|---|---|
| Model download (once) | 7 min 55 s | 4.73 GB through the proxy at 127.0.0.1:4444 |
| venv + deps (once) | ~25 min | torch cu124 is most of it |
| Model load | 24.3 s | per run |
| **Generate 44 lines** | **631 s ≈ 10.5 min** | RTF ≈ 6.1; 0 failures, no retries needed |
| ASR audit (whisper-small) | ~4 min | CPU float32, 44 files |
| **Total, warm cache** | **≈15 min** | |
| Chatterbox, for comparison | 117 s gen (2 min) + 9 s load | 7× faster, but rejected on identity |
| **Engine import into `Content/`** | **NOT DONE — out of scope** | 0 audio `.uasset` in `Content/`; the C++ makes zero playback calls. See `docs/topic/audio-and-music.md`. |

**Gained:** Apache-2.0 instead of CPML; ~34 s less audio; 8 fewer real mispronunciations; 4× lower DC
offset; 48 kHz native with no resample generation. **Lost:** `grandpa_02_en` "Ignite" (fixable, step 2),
a small Ignat regression, and 34 s of deliberate pacing that the subtitle timing currently depends on.

## 5. MEASURED vs. needs a human ear

**MEASURED (reproducible, scripts in `.tools\tts\`, data in `Audio\Voice_Upgrade\_ab_data\`):**
- All format/level figures: duration, SR, channels, subtype, peak, RMS, DC offset, clipped samples,
  lead/trailing/interior silence, longest silent run — 132 renders, all pass 48 kHz/mono/PCM_16, 0 % clipping.
- WER and similarity for all 44 lines × 3 packs, with transcripts retained. ASR artifacts identified and
  separated from TTS errors (§2.4).
- Voice identity: F0 median/p10/p90, F0 ratio vs reference, MFCC cosine to reference and to the shipped
  render, spectral centroid.
- "Тс-с-с" physics: fricative-band energy ratio, voiced fraction, peak count, content-vs-pad duration.
- Render cost, RTF, VRAM peak, model load time, per-line failure count.
- Licences from primary sources (HF API tags, upstream `LICENSE` files, HF model-card front-matter).

**NEEDS A HUMAN LISTEN — do not treat the numbers above as a verdict on these:**
1. **Does Grandpa sound like the same old man?** The MFCC proxy (0.9578) and F0 ratio (1.003) say "not
   much has moved", but mean-MFCC cosine is a coarse timbre proxy, not speaker verification. It cannot
   hear hoarseness, wetness, age, or character. **This is the one thing that can overturn the whole
   recommendation, and only an ear can settle it.**
2. **Is VoxCPM2's "Тс-с-с" acceptable if the procedural one is rejected?** Its `fric>4k` of 0.042 says
   the sound is not really in the sibilant band. The ASR's "ТССС!" may be rhythmic coincidence.
3. **Tender vs menacing.** `grandpa_03` ("Come here, darling") and `grandpa_08` ("You won't live to see
   it") are the two poles of the character. ASR scores both at 1.000 for VoxCPM2 and cannot tell you
   whether one is tender and the other is a threat. Emotion is unmeasured here.
4. **Sibilant quality generally.** `grandpa_04`, `grandpa_05` ("Дождь... мой дождь"), `ignat_02`
   ("Только не шуми") are sibilant-heavy. Because VoxCPM2 is native 48 kHz there is no resample to blame,
   but hiss, breathiness and aliasing are ear-only.
5. **VoxCPM2's RU is noticeably faster than the shipped pack** (§4.3). Whether Grandpa should sound
   *slow* (the character is "hoarse, wet, slow, tender" per `TTS_REPORT.md`) is a direction call. If the
   slowness was intentional characterisation, the new pack needs a slower delivery, not a faster one.
6. **The 5 grandmas/ignats in `Voice_Upgrade\voxcpm2\`** are less critical but were rendered and measured;
   they have not been listened to.

**UNVERIFIED / explicitly out of scope:** engine import, `Content/` audio, in-game playback (the C++ makes
zero sound-playback calls today), and every claim in `TTS_REPORT.md` I could not reproduce — chiefly its
"single sustained fricative" verification, which the fricative-band measurement contradicts (§2.6).

## 6. Reproducing

```powershell
$env:HTTP_PROXY='http://127.0.0.1:4444'; $env:HTTPS_PROXY='http://127.0.0.1:4444'
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\render_voxcpm2.py   --label voxcpm2
E:\GNight\.tools\tts\venv_chatter\Scripts\python.exe E:\GNight\.tools\tts\render_chatterbox.py --label chatterbox
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\measure.py voxcpm2 E:\GNight\Audio\Voice_Upgrade\voxcpm2
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\compare.py
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\voice_identity.py
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\tsss_analysis.py
E:\GNight\.tools\tts\venv\Scripts\python.exe        E:\GNight\.tools\tts\procedural_tsss.py
```

Renders are written only to `Audio\Voice_Upgrade\`. **`Audio\Voice\` was not modified** — verified after
the run: 44 WAVs, newest mtime 25.09.2026 (the earlier subtitle regeneration), `silero_backup` 44/44.
Chatterbox needs `setuptools<81` in its venv (`perth` imports `pkg_resources` and otherwise **silently**
sets `PerthImplicitWatermarker = None`, giving `TypeError: 'NoneType' object is not callable`).
