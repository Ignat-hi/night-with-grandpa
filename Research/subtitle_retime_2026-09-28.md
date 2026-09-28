# Subtitle re-cut after the VoxCPM2 voice-pack replacement

`E:\GNight\Research\subtitle_retime_2026-09-28.md` · 2026-09-28 · lane: subtitle data only
Changed: `Audio/Voice/subtitles.json` — 44 numbers, nothing else.
Not touched: C++, editor, `Config/`, levels, `Content/`, any `.wav`, music.

---

## 0. Three findings that change the brief

### 0.1 The re-cut is real, but it is **not** a pacing fix — the manifest never drove timing

The brief, and the parallel agent's note, both say 34 s of "pacing that `subtitles.json`
timing depends on" must be re-cut. The timing does not depend on it. `GNVoiceSubsystem.cpp:590-591`:

```cpp
// THE SYNC DECISION. The subtitle window is the length of the samples that
// were actually queued, not the manifest's declared dur_ru/dur_en.
ActiveDuration = ActiveWave->Duration;   // measured from the WAV on disk
LineTimer = ActiveDuration;
```

`dur_ru` / `dur_en` are **never** used to time anything. They are used for exactly three
things, all in `LoadVoiceManifest()`:

| Use | Site | Effect of a stale value |
|---|---|---|
| Reject the row if `<= 0` | `GNVoiceSubsystem.cpp:402-407` | none — values are positive |
| Store into `FGNVoiceLine` | `:424-425` | none |
| Log `drift_ms` | `:596, :603` | **a wrong number in the log** |

So the correct framing: this re-cut **restores a telemetry invariant and a data contract**.
It is not a desync fix, because there was no desync to fix. Had the value been left stale,
the `[GNLog] voice play … drift_ms=` line would have printed e.g. `-1875.35` for `ignat_01_ru`
instead of `-0.50`, and the C++ comment at `:588` says that line exists precisely so "any
future re-render that moves them is visible immediately". Leaving it stale would have made
that alarm permanently useless.

The field is also defined by its own documentation as the truth, not a tuning knob —
`TTS_REPORT.md:121-122`: *"`subtitles.json` - per line: … `dur_ru`, `dur_en` (actual audio
durations)"*. So the values written are the true measured durations, deliberately **not**
inflated to a "readable" floor. Inflating them would satisfy §5's readability wish by
corrupting the field's stated meaning and re-introducing exactly the lie the C++ stopped
trusting.

### 0.2 The new pack is **three candidate packs**, not one directory

`Audio/Voice_Upgrade/` contains no flat 44-file set. It is an A/B/C tree:

```
Audio/Voice_Upgrade/voxcpm2/      44 WAV  <- re-cut against THIS
Audio/Voice_Upgrade/chatterbox/   44 WAV  <- a second full contender
Audio/Voice_Upgrade/procedural/    1 WAV  <- grandpa_01_ru only
Audio/Voice_Upgrade/voxcpm2_pilot/  4 WAV  <- pilot, not shippable
Audio/Voice_Upgrade/chatterbox_pilot/ 4 WAV
```

`_comparison.json` `summary` identifies the brief's numbers unambiguously, so the mapping is
not a guess:

| Pack | WER mean | DC offset | total | Δ vs old |
|---|---|---|---|---|
| `xtts_v2_baseline` (current) | 0.0889 | 0.0117 | 138.46 s | — |
| **`voxcpm2`** | **0.0703** | **0.00303** | **104.02 s** | **−34.44 s** |
| `chatterbox` | 0.2396 | 0.01648 | 135.29 s | −3.17 s |

The brief's "7.03% vs 8.89%, DC 0.003 vs 0.0117, 34 s shorter" is `voxcpm2`, uniquely.
**Re-cut against `voxcpm2/`.** `chatterbox` is 2.7× worse on WER and only 3 s shorter, so
it is not the intended replacement — but it is on disk and it is a decision, not an accident.

### 0.3 `TTS_REPORT.md:123-124` is wrong about the SRTs

> *"`subtitles.srt` (RU) / `subtitles_en.srt` (EN) - 22 sequential entries, 3 s each
> (00:00:00 -> 00:01:06)"*

They are **not** 3 s slots. They are a correctly **chained** timeline in which each cue
starts exactly where the previous ended, using that cue's real duration — verified:
cue 1 ends `00:00:03,723` = old `ignat_01_ru` 3.723; cue 2 ends `00:00:06,518` =
3.723 + 2.795. Measured totals are **76.253 s (RU)** and **62.203 s (EN)**, which are exactly
the old per-language manifest sums. The "3 s each / 00:01:06" description is a retraction
candidate; see §7.

---

## 1. Mapping: subtitle id → audio file

**Mapped by the engine's own key derivation, not by filename order or guesswork.** Three
independent code sites agree, so confidence is **very high**:

| Step | Source | Result |
|---|---|---|
| enum id → key | `GNVoiceSubsystem.cpp:190` `case EGNVoiceLineId::Grandpa01: return TEXT("grandpa_01");` (and `:180-201` for all 22) | `Grandpa01` → `grandpa_01` |
| wav name → key | `GNVoiceSubsystem.cpp:38-57` `KeyFromWavName()` — strip extension, then strip a trailing `_ru`/`_en` | `grandpa_01_ru.wav` → `grandpa_01` |
| join | `:393-401` — both halves must reduce to the same non-empty key or the row is rejected | RU and EN are verified to be the *same* cue, not assumed |

So `Grandpa01` ↔ key `grandpa_01` ↔ `voxcpm2/grandpa_01_ru.wav` + `voxcpm2/grandpa_01_en.wav`.
This is an exact 1:1 string identity in both directions across all 22 cues — no positional
heuristic, no ordering assumption, and it is order-independent (the C++ explicitly refuses to
rely on array order, `:295-299`).

The manifest row order is `ignat_01..10`, `grandpa_01..08`, `grandma_01..04`, which also
happens to be enum order — but nothing depends on that, and the validation below re-derives
every key from the filename rather than from position.

---

## 2. Measurement method

Python stdlib `wave`, `nframes / framerate` — the identical quantity the engine computes at
`GNVoiceSubsystem.cpp:565` (`Pcm.Num() / (2.0f * SampleRate)` for 16-bit mono). No installs.
Runner: `E:\GNight\.tools\mp-venv\Scripts\python.exe`.

**All 88 new WAVs verified 48 kHz / mono / PCM_16** — the exact condition `ParseWav`
validates (`:59-71`, "a re-render at 44.1 kHz or in stereo looked like a missing asset").
Zero non-conforming files, so no `AudioComp`-style resample is implied on load.

**Corroboration that I measured the right thing** — three independent numbers land:

| Quantity | My measurement | `_comparison.json` |
|---|---|---|
| old total | 138.4556 s | `138.46` |
| voxcpm2 total | 104.0204 s | `104.02` |
| drift | −34.4353 s | "34 s shorter" |
| manifest vs old, max | 0.00050 s | C++ `:584` "agree to within 0.5 ms on all 44 files today" |

---

## 3. Old vs new, every cue

Old = XTTS-v2 (current pack). New = VoxCPM2. All values seconds, 3 dp.

| Cue | RU old | RU new | dRU | EN old | EN new | dEN |
|---|---|---|---|---|---|---|
| Ignat01 | 3.723 | 1.838 | -1.885 | 3.456 | 1.779 | -1.677 |
| Ignat02 | 2.795 | 2.239 | -0.556 | 2.857 | 2.973 | +0.116 |
| Ignat03 | 3.518 | 2.796 | -0.722 | 3.105 | 3.065 | -0.040 |
| Ignat04 | 3.026 | 2.680 | -0.346 | 2.906 | 2.929 | +0.023 |
| Ignat05 | 4.372 | 3.882 | -0.490 | 4.131 | 2.828 | -1.303 |
| Ignat06 | 4.058 | 2.251 | -1.807 | 2.701 | 3.190 | +0.489 |
| Ignat07 | 1.758 | 1.688 | -0.071 | 1.652 | 1.788 | +0.136 |
| Ignat08 | 4.699 | 2.289 | -2.410 | 2.071 | 2.205 | +0.134 |
| Ignat09 | 2.402 | 3.518 | +1.116 | 2.596 | 2.355 | -0.241 |
| Ignat10 | 5.749 | 2.920 | -2.829 | 3.809 | 3.211 | -0.598 |
| Grandpa01 | 1.560 | 1.154 | -0.406 | 1.050 | 1.466 | +0.416 |
| Grandpa02 | 1.825 | 1.050 | -0.775 | 1.162 | 1.258 | +0.096 |
| Grandpa03 | 4.278 | 1.526 | -2.752 | 3.002 | 1.698 | -1.304 |
| Grandpa04 | 5.930 | 2.360 | -3.570 | 3.073 | 2.771 | -0.302 |
| Grandpa05 | 2.178 | 1.578 | -0.600 | 1.845 | 2.121 | +0.276 |
| Grandpa06 | 3.332 | 2.112 | -1.220 | 3.595 | 2.745 | -0.850 |
| Grandpa07 | 4.732 | 2.023 | -2.709 | 2.914 | 2.945 | +0.031 |
| Grandpa08 | 3.754 | 2.465 | -1.289 | 2.831 | 2.701 | -0.130 |
| Grandma01 | 4.323 | 3.351 | -0.972 | 3.973 | 3.119 | -0.854 |
| Grandma02 | 2.107 | 1.961 | -0.146 | 2.722 | 1.883 | -0.839 |
| Grandma03 | 3.594 | 2.039 | -1.555 | 4.127 | 3.706 | -0.421 |
| Grandma04 | 2.540 | 1.757 | -0.783 | 2.625 | 1.811 | -0.814 |
| **TOTAL** | **76.253** | **49.475** | **-26.778** | **62.203** | **54.545** | **-7.658** |

**Total drift: −34.436 s** (RU −26.778, EN −7.658). The 34 s is **almost entirely RU** —
RU carries 78% of it. Anyone who re-cut EN only, or who assumed a uniform 34 s/44 = 0.77 s
per-cue trim, gets RU wrong by up to −3.570 s on `grandpa_04`.

Shape of the change:
- RU got shorter in **21/22**; the exception is `Ignat09` (+1.116 s).
- EN got shorter in only **13/22**; EN gained length on `Grandpa01/02/05/07`, `Ignat02/04/06/07/08`.
- Worst single-cue loss: `Grandpa04` RU, **5.930 → 2.360 s (−60%)**. Grandpa's longest,
  most patient line lost 3.57 s of pacing, and §6 explains why that specific loss matters.
- RU/EN divergence largely collapses: `ignat_08` was 4.699/2.071 (2.63 s apart, cited in
  `LORE.md:579` as one of the two worst); it is now 2.289/2.205 (0.08 s apart). A side
  effect of the re-render, not a goal.

---

## 4. Validation numbers

Re-read from disk after writing, not from memory.

| # | Check | Result |
|---|---|---|
| 1 | File re-parses as JSON | **OK**, 22 cues |
| 2 | Schema identical — same 7 keys, same names, every cue | **OK** |
| 3 | `text_ru` / `text_en` / `speaker` / `file` / `file_en` byte-identical | **OK** |
| 4 | C++ load-time rejects (key-pair mismatch / non-positive / duplicate key) | **none** |
| 5 | **Max overshoot past real audio** | **+0.500 ms** (tolerance 1.0 ms) → **OK** |
| 6 | Min cue window written | 1.050 s |
| 7 | `git diff` | 44 insertions, 44 deletions — **all `dur_ru`/`dur_en` lines** |

The +0.500 ms is the 3-decimal quantisation of one value (`grandma_01_en`, true 3.1185) and
sits exactly on the C++'s own cited 0.5 ms agreement band (`:584`). Nothing exceeds it.

**Overlaps: zero, and zero is structural, not lucky.** This manifest has **no timeline** —
no start times, no in/out pairs, so cue-vs-cue overlap is not even representable in the
schema. Playback is strictly one line at a time: `PlayVoiceLine` calls `StopActive()`
unconditionally at `GNVoiceSubsystem.cpp:535`, and a single `ActiveAudio` component is the
only sink. A new line always kills the previous one. There is no mixer fight to prevent.

The place overlap *would* matter is `subtitles.srt` / `subtitles_en.srt`, which do form a
chain — and there it is also zero by construction (each cue starts at the previous end).
Both are stale by exactly the drift above and are **outside my ownership**; see §7 Q4.

**Minimum readable duration: 1.20 s, and I could not enforce it — here is why.** I set the
floor at 1.20 s and 20 chars/s (the standard adult subtitle ceiling, ~15-20 cps), then
checked all 44 windows. **3 cues fail**, and there is no field in this schema that can fix
them, because §0.1 means the on-screen window *is* the audio length:

| Cue | Window | Chars | cps | Failure |
|---|---|---|---|---|
| `Grandpa02` RU | 1.050 s | 12 | 11.4 | window < 1.20 s |
| `Grandpa01` RU | 1.154 s | 9 | 7.8 | window < 1.20 s |
| `Grandpa03` EN | 1.698 s | 36 | **21.2** | 21.2 cps > 20 |

Read honestly: the two RU windows are short but *comfortably* readable (7.8 and 11.4 cps are
well under the ceiling — 1.05 s for 12 characters is fine). The real failure is
**`Grandpa03` EN at 21.2 cps**: 36 characters including "Don't be afraid." crammed into
1.698 s, and the new RU/EN gap for that cue is 1.526/1.698. That is a genuine legibility
regression created by this re-render, and it is the one item here I would not sign off
without a decision. Remedies, none of them mine: re-render that one line slower, shorten
the EN text (owner's call, and §5-Q2 applies), or decouple the window from the audio in
`GNVoiceSubsystem.cpp:590` — which `:582-589` deliberately argues against, for good reason.

---

## 5. Text defects — reported, **not** edited

`text_ru`/`text_en` are byte-identical to before (§4 check 3). Per `_comparison.json`
`matrix`, WER per line, old → new. I did not take the prior agent's "8 fixed / 4 introduced"
on trust; recomputed from the matrix:

**Fixed by the re-render — 7, not 8:**

| Cue | old WER → new | What was wrong before |
|---|---|---|
| `grandma_03_ru` | 0.333 → 0 | inserted garbage "…в шкафу понто я." |
| `grandpa_03_ru` | 0.200 → 0 | inserted "милый тар," |
| `grandpa_06_ru` | 0.500 → 0 | "промокри" → "промокли" |
| `grandpa_07_ru` | 0.200 → 0 | "С цеху" → "В цеху" |
| `grandpa_07_en` | 0.333 → 0 | **"Stark in the workshop"** → "It's dark in the workshop" |
| `ignat_01_en` | 0.250 → 0 | "then is that you" → "Is that you" |
| `ignat_05_ru` | 0.250 → 0 | trailing hallucination "…ponёли… тоняя" |

**Introduced by the re-render — 4 (this part of the prior count is right):**

| Cue | old → new | What the new pack says | Subtitle text says |
|---|---|---|---|
| `grandpa_02_en` | 0.000 → **0.500** | **"Little Ignate."** | "Little Ignat..." |
| `ignat_03_ru` | 0.000 → **0.500** | **"Да, 6 утра. Всего 6 часов."** | "До шести утра... всего шесть часов." |
| `ignat_06_ru` | 0.000 → **0.200** | **"Корусей крутится"** | "Карусель крутится... сама по себе." |
| `ignat_09_en` | 0.000 → **0.167** | **"Grandma, pick up, ha, please pick up."** | "Grandma, pick up... please pick up..." |

`grandpa_02_en` is the worst and it is the **title character addressing the protagonist by
name** — "Little Ignate" is a different word, and it is the single most repeated line in the
lore (`LORE.md:262`, `LORE.md:297`). `ignat_06_ru` mangles "карусель", the game's central
object. Both are audible defects, not ASR noise: the transcripts are unambiguous.

**Not fixed, not new — 4 "bad in both", and 2 of those 4 are measurement artifacts:**

| Cue | WER both | Real defect? |
|---|---|---|
| `ignat_04_en` | 0.222 | **YES, real, and in both packs:** audio says *"never pointed at his face"*, subtitle says *"never point it at his face"*. A tense error. Present in the shipped pack, so **not** introduced by this re-render and not fixable by it. |
| `grandpa_08_en` | 0.200 → 0.100 | Improved but not clean: "6 a.m." vs text "Six a.m." WER is punctuation/numeral formatting, not a mispronunciation. |
| `ignat_10_ru` | 0.333 | **Artifact.** Transcript is *"Запах кожи, он работал здесь, пол века."* vs ref *"…Полвека."* — the WER is driven by compound-word tokenisation, not a wrong word. |
| `grandpa_01_ru` | 1.000 | See §6. Not scoreable by ASR at all. |

So the honest count is **7 fixed / 4 introduced / 1 real pre-existing defect (`ignat_04_en`)
/ 2 measurement artifacts**. The prior agent's "8" is reproducible only if `grandpa_08_en`
is counted as fixed despite WER still being 0.100.

---

## 6. The procedural "тс-с-с" clip — timing **does** need to account for it

**Yes, one cue is affected, and it is a live fork in the road.**

`TTS_REPORT.md:29-31` claims the RU hush "was verified as a single sustained fricative by
envelope shape instead". That claim is **retracted** by `_ab_data/tsss_analysis.json`: for
`grandpa_01_ru`, `voiced_frac = 0.0` and `dur_voiced = 0.0` for *all three* TTS packs —
no engine produced a voiced sustain. The ASR on the shipped XTTS file returns
**"СПОКОЙНАЯ МЕЛОДИЯ"** (a hallucinated song title, sim 0.174) and on VoxCPM2 **"ТССС!"** —
i.e. the TTS spelled the letters out instead of hissing. Hence
`procedural/grandpa_01_ru.wav`, synthesised rather than spoken.

**Four candidate durations now exist for `grandpa_01_ru`:**

| Asset | Duration | Note |
|---|---|---|
| `Voice/grandpa_01_ru.wav` (XTTS, current) | 1.560 s | what ships today |
| `voxcpm2/grandpa_01_ru.wav` | 1.154 s | **written to the manifest** |
| `chatterbox/grandpa_01_ru.wav` | 1.050 s | fric_ratio 0.795 — the most hiss-like of the three TTS packs |
| `procedural/grandpa_01_ru.wav` | **0.870 s** | no TTS; fric_ratio 0.838 |

I wrote **1.154** (VoxCPM2), consistent with the brief's "all 44 re-rendered with VoxCPM2".
**If the owner adopts the procedural clip, `dur_ru` for `Grandpa01` must become `0.870`** —
that is a 284 ms change and the only line in the manifest that depends on this decision.

Two cautions on the procedural clip, both from its own measurement
(`meas_procedural.json`):

- Its **`wer` of 1.3333 is meaningless** — whisper transcribed it as *"Субтитры субтитров
  А.Синецкая"*, pure hallucination. **WER must not be used to judge a non-speech asset**,
  and the parallel agent's own totals should not be read as scoring it.
- The ASR evidence is weak on *all four*: a line with no vowels cannot be ASR-scored, which
  is exactly what `TTS_REPORT.md:28-29` already conceded for the EN twin ("2 interjection
  lines … can't be ASR-scored"). That concession was correct and extends to the RU twin.

On retraction bookkeeping: `TTS_REPORT.md:29-31`'s "verified as a single sustained fricative"
is a **claim about the old pack that the new evidence does not support** — under
`tsss_analysis.json` the old pack was also `voiced_frac 0.0`. I have not edited the report
(not my file). Recommend adding it to `docs/topic/known-false-claims.md`.

---

## 7. Questions for the owner

**Q1 — the Grandpa line count. `GDD.md:66` says one line; the engine plays eight.**

> `GDD.md:66`: "Шёпот-приговор: «тс-с-с» перед рывком — **единственная реплика**."
> `GDD.md:67`: "**Сохранилось в §8:** … **единственная реплика «тс-с-с»**."

This is not stale text that §3's supersession banner covers. `:59` marks §3 as superseded
by §8, but `:67` explicitly lists "единственная реплика" among the things **carried forward
into §8** — so the "one line" rule is asserted in the *current* canon, not only the
superseded part. Eight exist and all eight are reachable:

- **Gameplay AI** — `GNThreat.cpp:369-392` speaks **four** on state change:
  `Grandpa02` (Stalk), `Grandpa03` (Charge), `Grandpa08` (Attack), `Grandpa06` (Retreat).
  `Wander` returns early (`:390-392`) and speaks nothing.
- **Cutscenes** — `GNShotDirector.cpp:59` `GNNumberedLine(Number, Grandpa01, 8)` addresses
  **all eight** by string.

The two a prior agent flagged as most tonally off-design are both live and both load-bearing:
`Grandpa03` "Come here, darling. Don't be afraid." is wired to **`Charge`** — the run-up to
the lunge (`GNThreat.cpp:374-377`) — and `Grandpa08` "You won't live to see it." is wired
to **`Attack`**, described in-code as "the only line that lands on the terminal beat, so it
is spent here and nowhere else" (`:380-382`). They are not idle library entries; they are
the two lines the player hears at the two most important moments.

`LORE.md:281` already logs this as unresolved; `CUTSCENE_SPECS.md:958` escalates it —
*"LO ruling required; it gates VO in 2 of 3 sequences."* **I have not deleted or touched
them.** The question is whether "единственная реплика" means (a) one line total → 7 must go,
or (b) one line *per the kill beat* → all 8 stand and the wording needs amending. **(b) is
what the wiring implies**: `Grandpa01` alone plays at the attack moment, and the other seven
are approach/ambience. Worth noting the lore has already quietly adopted (b) —
`LORE.md:285` reasons toward "у Деда есть **два разных голоса**".

**Q2 — text defects (§5).** Do you want `grandpa_02_en` ("Little Ignate") and
`ignat_06_ru` ("Корусей") re-rendered, and who owns the text decision? I changed no text.
Separately, `ignat_04_en`'s tense error ("pointed" vs "point it") is **pre-existing in the
shipped pack** and survives this upgrade — it needs its own decision.

**Q3 — which pack ships?** `chatterbox` is a full 44-file alternative on disk, 2.7× worse
WER, 3 s shorter. If it is ever preferred, every number in §3 must be re-cut again.

**Q4 — the two SRTs are stale and are not mine.** `subtitles.srt` (RU, ends 76.253 s) and
`subtitles_en.srt` (EN, ends 62.203 s) both chain the **old** durations. Re-cutting them is
a cumulative-sum recompute; they would end at 49.475 s and 54.545 s. They are review aids,
not engine input (the engine reads only `subtitles.json`, `GNVoiceSubsystem.cpp:327`), so
nothing breaks in-game — but they will mislead anyone reviewing subtitles by hand. Grant
ownership or confirm they are being regenerated elsewhere?

**Q5 — `Grandpa03` EN at 21.2 cps (§4).** Legibility regression, unfixable from this file.
Accept, re-render that line slower, or decouple the subtitle window in C++?

---

## 8. What I did not do, and why

- **No WAV modified.** Read-only via `wave`; both voice trees untouched.
- **No text edited.** §5 is a report, not a patch.
- **No `Grandpa0x` removed.** Q1 is the owner's call.
- **No C++ / editor / `Config/` / levels / `Content/` touched** — including the
  `+DirectoriesToAlwaysStageAsNonUFS` packaging setting flagged at
  `GNVoiceSubsystem.cpp:320-325, 480-482`, which is a real `UNVERIFIED` and belongs to the
  packaging lane.
- **No SRT edit** — not in my ownership (Q4).
- **No `_comparison.json` / `TTS_REPORT.md` edit** — not in my ownership (§6 retraction).

### One consequence the owner must action

The manifest now describes the **VoxCPM2** pack, but `ResolveVoiceFile`
(`GNVoiceSubsystem.cpp:483-484`) reads `<project>/Audio/Voice/<file>` — which still holds
the **old XTTS** WAVs. Until the new pack is copied over `Audio/Voice/`, the manifest and
the audio on disk describe different packs, and `drift_ms` will read ≈ −0.5 s for most lines
instead of ≈ 0. **That is expected and is the signal that the swap has not happened yet.**
It is not a regression I introduced, and it is not fixable from this lane — copying the WAVs
is explicitly outside my constraints. **I am shipping a manifest that is correct for the
intended pack and stale for the pack currently on disk.** Flagging rather than hiding it.
