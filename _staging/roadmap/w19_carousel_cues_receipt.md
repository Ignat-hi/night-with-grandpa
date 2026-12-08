# w19 — carousel cue candidates (rev 2, 2026-12-09)

Lane: w-carousel-audio. Scope: deliver measured candidate cues for the owner's taste decision,
and close the file-level part of the carousel gap. No `Content/` write, no `Source/` write, no
editor launch, no purchase, no download. Everything below was measured by a command run in this
lane; `file:line` citations were re-read this session.

**Rev 2 supersedes rev 1 after the orchestrator's premise correction.** The carousel cues are
**not missing**: five finished WAVs have existed since batch 2 and went through the whole
mastering chain. What is missing is **registration + import + wiring**. Rev 1's "gap" section is
kept here corrected; its claims that `Mastered_714` was "not opened" and that the extras were
"not promoted" are superseded by the census (§3) and the deliverables (§7).

## 1. The demand

| Where | Quote (verbatim) |
|---|---|
| `GDD.md:69` | «Пока в парке напротив не начинает скрипеть мокрая детская карусель — в такт шагам, которых не видно.» |
| `GDD.md:170` | «… „тс-с-с", карусель-скрип (точечный 3D).» |
| `GDD.md:225` | CS_INTRO: «… карусель крутится сама …» |
| `GDD.md:227` | CS_FINALE: «… карусель останавливается …» |

Gap record: `_staging/roadmap/oc_3_signals.md:70` — *"Carousel SFX absent — OPEN — asset gap …
3 new files: spin-up, running, stop … No carousel sound exists in any lane"*. That statement is
true of the **asset lane** (`Content/Audio/SFX/` holds 49 `.uasset`, none named Carousel) and of
the **runtime registry** (`GNAudioDirector.cpp`'s `GClipTable` parses to 61 rows, 49 Generated +
12 Music, **0 Carousel**, measured this session with the importer's own regex). It is false of
**disk**: five WAVs exist in every mastered tree (§3). The gap is registration/import, not
missing material.

## 2. Delivery-of-record — which tree the imported SFX came from

**The imported 49 SFX (and 12 music cues) came from `E:\GNight\Audio\Mastered_dcfix`.** Measured,
not assumed:

- `_staging/audio/w6_import_result.json` — `"tree": "E:\\GNight\\Audio\\Mastered_dcfix"`; the
  `plan` is **61 rows, all 61 under `Mastered_dcfix`, 0 rows mentioning `SFX_Batch2`**: 49 rows
  into `/Game/Audio/SFX` and 12 into `/Game/Audio/Music` (e.g. first row
  `['Bucket_Drop', '/Game/Audio/SFX', 'E:\GNight\Audio\Mastered_dcfix\Generated\Bucket_Drop.wav']`,
  last row `STG_Win_Dawn` under `Mastered_dcfix\Music\PCM16\`).
- `_staging/audio/w6_import.py:21` — `TREE = r"E:\GNight\Audio\Mastered_dcfix"`; its plan is
  rebuilt from **existing** `.uasset`s (`list_assets` + `find_wav(base)`), so it re-imports the
  61 ids and cannot add a new one.
- `_staging/W6_RECEIPT.md:70-71` — in a fresh process, **61/61**
  `AssetImportData.get_first_filename()` record a source inside `Audio\Mastered_dcfix`
  (`E:/GNight/Audio/Mastered_dcfix/Generated/Bucket_Drop.wav` as the example).
- Why **not** `Mastered_714` — `_staging/W6_RECEIPT.md:24-30`: 714 is **8.3 dB quieter** (mean TP
  −19.38 vs −11.12 dBTP) and **155/155 mono**, which mono-folds all 12 natively stereo music
  cues. Measured independently in the census (§3): 714's carousel files are **24-bit with a
  different container** (e.g. HorseCreak 216 690 B vs 216 044 B in `Generated/_master24`), and no
  two hashes match the 16-bit delivery.

**Chosen tree for the carousel: `Audio/Mastered_dcfix`, subdirectory
`Generated/SFX_Batch2/`** — the five cues exist **only** there and in the other batch2 folders;
there are **0 flat copies** of any of the five in `Audio/Generated/`, `Audio/Mastered/`,
`Audio/Mastered_714/` or `Audio/Mastered_dcfix/` (measured: flat glob `Carousel_*.wav` = 0 in all
four trees). `Mastered_714` is an archive and is not a source.

## 3. Five-cue census across every tree (every row opened and hashed)

Method: `_staging/audio/carousel/census.py` — bytes from `stat`, SHA256 over the bytes, format
from the RIFF header via `wave.open`. 6 locations × 5 cues = **30/30 present, 0 missing**.
`Generated` = `Audio/Generated/SFX_Batch2/`; `_master24` = its `_master24/` subdir; likewise for
`Mastered_714`. `Mastered` and `Mastered_dcfix` have **no** `_master24/` subdir (listed).

| Cue | Tree (under `Audio/`) | Bytes | Format | SHA256 |
|---|---|---|---|---|
| HorseCreak | `Generated/SFX_Batch2` | 144 044 | 16-bit / 48k / mono / 1.500 s | `c57b9b5cf0c9683fc5bc4085a6e894cd87e9b9c9239476242a6b2d081229b6b8` |
| HorseCreak | `Generated/SFX_Batch2/_master24` | 216 044 | 24-bit / 48k / mono / 1.500 s | `9fbfbf8c08a0fcfa3378ca90f585685dacde0e4627f0cb3a4a26279fc74b6cb4` |
| HorseCreak | `Mastered/Generated/SFX_Batch2` | 144 044 | 16-bit / 48k / mono / 1.500 s | `c57b9b5cf0c9683fc5bc4085a6e894cd87e9b9c9239476242a6b2d081229b6b8` |
| HorseCreak | `Mastered_714/Generated/SFX_Batch2` | 216 690 | 24-bit / 48k / mono / 1.500 s | `45dabc647a2baffc02cb7419b8684625794f232adf298b0013057c901d1f7cfe` |
| HorseCreak | `Mastered_714/Generated/SFX_Batch2/_master24` | 216 690 | 24-bit / 48k / mono / 1.500 s | `1d55cb5485f9868f7ddeb5d005f9c1aa710832a1bc710490b5226153da2450cf` |
| HorseCreak | `Mastered_dcfix/Generated/SFX_Batch2` | 144 044 | 16-bit / 48k / mono / 1.500 s | `c57b9b5cf0c9683fc5bc4085a6e894cd87e9b9c9239476242a6b2d081229b6b8` |
| OrganStrain | `Generated/SFX_Batch2` | 576 044 | 16-bit / 48k / mono / 6.000 s | `bf557db2151bec25488d00ede22b3c6e777e8edafcaeec89732ed8d9c1c5fb24` |
| OrganStrain | `Generated/SFX_Batch2/_master24` | 864 044 | 24-bit / 48k / mono / 6.000 s | `db69e3efeba2ad2b415b6fbb482cdb205b3261ad6735dc43b794d4d189fd9844` |
| OrganStrain | `Mastered/Generated/SFX_Batch2` | 576 044 | 16-bit / 48k / mono / 6.000 s | `bf557db2151bec25488d00ede22b3c6e777e8edafcaeec89732ed8d9c1c5fb24` |
| OrganStrain | `Mastered_714/Generated/SFX_Batch2` | 864 690 | 24-bit / 48k / mono / 6.000 s | `8053adbab8f6aecbd7be29232838b744ce83556a46e5ceadb27aefad11d1f5bc` |
| OrganStrain | `Mastered_714/Generated/SFX_Batch2/_master24` | 864 690 | 24-bit / 48k / mono / 6.000 s | `7d4e8c029b5365d12d0681328769d2c9faf7c4bf72b40b9f6a31c84daa34d404` |
| OrganStrain | `Mastered_dcfix/Generated/SFX_Batch2` | 576 044 | 16-bit / 48k / mono / 6.000 s | `bf557db2151bec25488d00ede22b3c6e777e8edafcaeec89732ed8d9c1c5fb24` |
| Running | `Generated/SFX_Batch2` | 768 044 | 16-bit / 48k / mono / 8.000 s | `c501829233ab0fdbf99c38036b5e7969f4443a7ec756b65e2190558052a74d10` |
| Running | `Generated/SFX_Batch2/_master24` | 1 152 044 | 24-bit / 48k / mono / 8.000 s | `f515d72673c6a3ac2870af1b114777e388d7920a2a95ebdb0cce3e9fc83867ad` |
| Running | `Mastered/Generated/SFX_Batch2` | 768 044 | 16-bit / 48k / mono / 8.000 s | `532deaf251b211014e6f83154e6abfaae66b650f87ecb4af58aac764c611d05c` |
| Running | `Mastered_714/Generated/SFX_Batch2` | 1 152 690 | 24-bit / 48k / mono / 8.000 s | `1f1c22e48d67a6dd0f887b76e7d21c2153fc8e21ece8eee7ab8100f378856019` |
| Running | `Mastered_714/Generated/SFX_Batch2/_master24` | 1 152 690 | 24-bit / 48k / mono / 8.000 s | `39ec758656c84e84737ee73183e0965700afb996484a11800f92932336b1d218` |
| Running | `Mastered_dcfix/Generated/SFX_Batch2` | 768 044 | 16-bit / 48k / mono / 8.000 s | `532deaf251b211014e6f83154e6abfaae66b650f87ecb4af58aac764c611d05c` |
| SpinUp | `Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `11a1055dfe2a1e40f88323fee77958c381945e637229ed56a5c1e89fbc4ad0d1` |
| SpinUp | `Generated/SFX_Batch2/_master24` | 432 044 | 24-bit / 48k / mono / 3.000 s | `dc7699b71bbfa5dc346b56cdd36c260f8ab444e63b609c661e3ce5f0532df383` |
| SpinUp | `Mastered/Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `ef07cd2ec7dc2ed8321132f10bae143a97d14a52ea1c3277a48b20c411b78a05` |
| SpinUp | `Mastered_714/Generated/SFX_Batch2` | 432 690 | 24-bit / 48k / mono / 3.000 s | `4f6b4563faeb1bde68eab70542b7d20837468101c3452916f392ef9b02201732` |
| SpinUp | `Mastered_714/Generated/SFX_Batch2/_master24` | 432 690 | 24-bit / 48k / mono / 3.000 s | `a3c634eb2cef4b23424492bfb77a89f97e384fc03f627adc5775e1044991b101` |
| SpinUp | `Mastered_dcfix/Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `8705e0a87a14f6a554c472497bc6e215e4dd2254d1992070b5d8915cfc480b02` |
| Stop | `Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `797c37695257d7bb820cd37b9bc9a8a99910fbab135b303116aac1556984e2fd` |
| Stop | `Generated/SFX_Batch2/_master24` | 432 044 | 24-bit / 48k / mono / 3.000 s | `94316d9df29edca1b4bab2c88b1eca2fd903f4a1955d1e6387d3f5a24fbdcdce` |
| Stop | `Mastered/Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `7ceef93f7f99832a7cb19ba851e089b99cd493028262e7cf43026a3a5c4e44d0` |
| Stop | `Mastered_714/Generated/SFX_Batch2` | 432 690 | 24-bit / 48k / mono / 3.000 s | `0308b7dddc643f401f6dc0f5e3aaddee456af46d3187bab5b2bc178924285144` |
| Stop | `Mastered_714/Generated/SFX_Batch2/_master24` | 432 690 | 24-bit / 48k / mono / 3.000 s | `6ded8beaf3da9c4488d99c908a10f6135f2cbea949eddf01ce3aeabbec180854` |
| Stop | `Mastered_dcfix/Generated/SFX_Batch2` | 288 044 | 16-bit / 48k / mono / 3.000 s | `7a16bcb8636433ff373e6f1cf594dcadfb7acf43748a5f3af79be44c3b5976b3` |

**Equality groups (same cue, same SHA256):**

- **HorseCreak** — `Generated == Mastered == Mastered_dcfix` (`c57b9b5c…`). The 24-bit master
  `9fbfbf8c…`, the 714 copy `45dabc64…` and the 714 `_master24` copy `1d55cb54…` are each
  distinct.
- **OrganStrain** — `Generated == Mastered == Mastered_dcfix` (`bf557db2…`). Masters and both
  714 copies distinct.
- **Running** — `Mastered == Mastered_dcfix` (`532deaf2…`, the gain-staged delivery). `Generated`
  `c5018292…` is the pre-gain original; `Generated/_master24` `f515d726…` is the lossless master;
  both 714 copies are distinct.
- **SpinUp** — **all six distinct.** `Generated` `11a1055d…` → `Mastered` `ef07cd2e…`
  (gain −6.78 dB) → `Mastered_dcfix` `8705e0a8…` (DC removed).
- **Stop** — **all six distinct.** `Generated` `797c3769…` → `Mastered` `7ceef93f…`
  (gain −3.80 dB) → `Mastered_dcfix` `7a16bcb8…` (DC removed).

**Format facts.** All 30 are 48 000 Hz, mono. 16-bit in `Generated` (top level), `Mastered` and
`Mastered_dcfix`; **24-bit** in every `_master24` folder **and in `Mastered_714`'s top level** —
714 is a 24-bit archive tree, not a 16-bit delivery tree. 714's container is also **+646 B**
larger than the corresponding 24-bit master (e.g. HorseCreak 216 690 vs 216 044), so its hashes
cannot match any delivery file even at the same bit depth.

## 4. Generator identification (measured, not assumed)

The five are **arithmetic synthesis** by `.tools/audio/sfx2_gen.py` (header `:16-24`: synthesis
because Stable Audio Open was `gated: auto`; no sample libraries, no model weights — hence
licence-proof by construction).

| Cue | Function | Duration | Parameters read from source |
|---|---|---|---|
| `Carousel_Running` | `carousel_running` `:678` | 8.000 s | `dur=RUN_LOOP`, `seed="Carousel_Running"`, `rev_hz=0.5`; `RUN_LOOP=8.0`, `REV_PERIOD=2.0` (`:567-568`); six periodic layers; one squeak per revolution at `k*REV_PERIOD + 0.35 s`, gain 0.055, `creak_noise(0.16, 1750+210k, 2350+180k, q=16, stick_rate=90, stick_jit=0.3)` (`:713-717`) |
| `Carousel_SpinUp` | `carousel_spinup` `:728` | 3.000 s | accelerating ratchet |
| `Carousel_Stop` | `carousel_stop` `:803` | 3.000 s | brake grab + settling thunk |
| `Carousel_HorseCreak` | `carousel_horse_creak` `:893` | 1.500 s | one wooden-horse squeak |
| `Carousel_OrganStrain` | `carousel_organ_strain` `:938` | 6.000 s | failing municipal organ |

Seeds are deterministic: `seed_of(name) = crc32(name#salt)` (`:94-98`), so every render is
reproducible across machines. DSP primitives come from `_staging/audio/gen_audio.py` (`place`
`:179`, the wrapping circular-buffer writer; `creak_noise` `:311`, swept resonant band-pass gated
by a jittering chop — the stick-slip mechanism).

**Mastering chain (per-file gains from `_staging/audio/file_manifest.txt:43-47`):**

| Cue | Gain applied | DC fix (`_staging/audio/dcfix_report.json`) |
|---|---|---|
| HorseCreak | 0.000 dB | none needed (dc 2.3e-05) |
| OrganStrain | 0.000 dB | none needed (dc −7e-06) |
| Running | −1.370 dB | none needed (dc 2.47e-04) |
| SpinUp | −6.780 dB | **−0.012386 → 0.0** (4.81 % of peak) |
| Stop | −3.800 dB | **−0.005918 → 0.0** (1.67 % of peak) |

Gain policy: `gain_stage.py` — SFX group target RMS **−22.0 dBFS**, attenuate-only
(`GROUP_TARGET_RMS["sfx"]` `:52-55`; `ATTENUATE_ONLY=True` / `MAX_BOOST_DB=0.0` `:85-86`;
`gain_db = min(target − rms, 0)` `:406-410`). Dither: TPDF, 1 LSB, deterministic from the asset
name, applied before 16-bit quantisation (`sfx2_gen.py:247`, applied `:390`). The batch's own
`sfx2_results.json` holds **19 entries** — the whole `SFX_Batch2` population, all five carousel
among them.

## 5. Why the 61-file import skipped all five (four measured layers)

1. **The roster is the C++ clip table, and the table never had them.** `ingest_audio.py`'s
   `read_clip_table()` (`:543-577`) parses `GClipTable` out of `GNAudioDirector.cpp` and uses it as
   the import manifest. Parsed this session with the script's own regex: **61 rows = 49 Generated +
   12 Music, 0 Carousel.** An id absent from the table cannot enter the plan at all.
2. **The source picker is flat, and the five live only in a subfolder.** `AUDIO_GENERATED =
   Audio/Generated` (`:239`); `pick_source` tests only `Audio/Generated/<id>.wav` (`:580-604`).
   The five exist only under `Audio/Generated/SFX_Batch2/` — 0 flat copies in every tree (§3).
   The plan produced 2026-09-29T06:46:48 (`_staging/audio/audio_ingest_plan.json`) accepted **61,
   refused 0**, with **0 rows from `SFX_Batch2`**.
3. **The later re-import could only refresh existing assets.** `w6_import.py:21` points at
   `Mastered_dcfix` and builds its plan from `EditorAssetLibrary.list_assets(...)` +
   `find_wav(base)` — i.e. from the 61 existing `.uasset`s. Its 61-row plan contains **0 rows
   mentioning `SFX_Batch2`** (`_staging/audio/w6_import_result.json`). It cannot create a new id.
4. **Not a "NO" verdict, and not "added after".**
   - `git show HEAD:AUDIO_SOURCES.md | grep -c -i carousel` = **0**: the five were never assessed
     or refused — they were simply absent from the registry.
   - They were on disk **before the plan**: git `0e650c1` (2026-09-28 13:58:11 +0500) added all
     five WAVs **and** their `_master24` masters; the ingest plan is dated **2026-09-29T06:46:48**,
     roughly 17 h later. ("Added after" is refuted.)
   - They went through the chain: `sfx2_results.json` (19 batch-2 entries), `file_manifest.txt:43-47`
     (gain rows), `gainstage_report.json:2751-2890`, `dcfix_report.json` (fix + PASS checks), and
     `content_verification.json` — **PASS** for all five in both the 714 and dcfix trees.

## 6. Delivery contract (derived from what was actually imported)

| Parameter | Value | Evidence |
|---|---|---|
| Sample rate / channels / bit depth | 48 000 Hz / **mono** / 16-bit | RIFF header scan of all 49 imported SFX sources this session: **49/49 `ch=1 sr=48000 bits=16`** |
| Group level | RMS **−22.0 dBFS**, attenuate-only | `gain_stage.py:52-55`, `:85-86`, `:406-410` |
| True-peak ceiling | **−5.0 dBTP** (the stricter documented value) | `sfx2_gen.py:71-85` ("−5.0 dBTP … honours the brief's −4 dBFS figure with 1 dB to spare") vs `gain_stage.py:37` `TP_CEILING_DBTP=-4.0` and `Audio/Music/_build/_delivery.json` `ceiling_dbtp=-4.0` |
| Dither | TPDF, 1 LSB, seeded from the asset name, before 16-bit quantisation | `sfx2_gen.py:247`, applied `:390` |
| Mono, not stereo | a point-source 3D cue | `GDD.md:170` «карусель-скрип (точечный 3D)»; 49/49 imported SFX are mono |

All six delivered files are already **48 kHz / mono / 16-bit**, so **no container conversion was
needed**; they are delivery-conformant as mastered. (The 24-bit Running master is kept alongside
for provenance only.)

## 7. Candidates delivered — source path + SHA256 per file

Directory: `E:\GNight\Audio\Candidates\Carousel\` (outside `Content/`; nothing ships until the
owner approves). The four delivery cues and the A/B reference were **re-copied from
`Audio/Mastered_dcfix/Generated/SFX_Batch2/` this session**; each copy was hashed equal to its
source, and the full six-file measurement was re-run after the copy (numbers unchanged).

| Candidate file | Bytes | Source (delivery tree unless noted) | Source SHA256 | File SHA256 |
|---|---|---|---|---|
| `Carousel_SpinUp.wav` | 288 044 | `Audio/Mastered_dcfix/Generated/SFX_Batch2/Carousel_SpinUp.wav` | `8705e0a8…` | `8705e0a87a14f6a554c472497bc6e215e4dd2254d1992070b5d8915cfc480b02` |
| `Carousel_Running.wav` | 768 044 | **rebuilt** from `Audio/Generated/SFX_Batch2/_master24/Carousel_Running.wav` (`f515d726…`) by `_staging/audio/carousel/gen_running_steps.py` | `f515d726…` | `4d26537d6e09f5068b9440166268a570ad5f36758e6ce1aa14c6fb97d241af62` |
| `Carousel_Running.delivery-mix.wav` | 768 044 | `Audio/Mastered_dcfix/Generated/SFX_Batch2/Carousel_Running.wav` (byte-identical A/B reference) | `532deaf2…` | `532deaf251b211014e6f83154e6abfaae66b650f87ecb4af58aac764c611d05c` |
| `Carousel_Stop.wav` | 288 044 | `Audio/Mastered_dcfix/Generated/SFX_Batch2/Carousel_Stop.wav` | `7a16bcb8…` | `7a16bcb8636433ff373e6f1cf594dcadfb7acf43748a5f3af79be44c3b5976b3` |
| `Carousel_HorseCreak.wav` | 144 044 | `Audio/Mastered_dcfix/Generated/SFX_Batch2/Carousel_HorseCreak.wav` | `c57b9b5c…` | `c57b9b5cf0c9683fc5bc4085a6e894cd87e9b9c9239476242a6b2d081229b6b8` |
| `Carousel_OrganStrain.wav` | 576 044 | `Audio/Mastered_dcfix/Generated/SFX_Batch2/Carousel_OrganStrain.wav` | `bf557db2…` | `bf557db2151bec25488d00ede22b3c6e777e8edafcaeec89732ed8d9c1c5fb24` |
| `_master24/Carousel_Running.wav` | 1 152 044 | 24-bit master of the rebuild | — | `35565fc5aa428108402153ad6ae253806f078132ea8d1da060e7a0168aa14339` |

Four of the five are **byte-identical copies of the delivery-of-record tree** (sha comparison
above). `Carousel_Running.wav` is deliberately **not** a copy: it is the measured replacement for
a delivered mix whose own creaks are buried (§8), and the untouched delivery mix is kept beside
it as `Carousel_Running.delivery-mix.wav` so the owner can A/B.

## 8. Measurement table (files read back after write)

Method: true peak = ideal-sinc FFT oversampling at 16× (`sfx2_verify.py:154-175`, the batch's own
construction); LUFS = ITU-R BS.1770-4 with K-weighting and the −70/−10 LU gates
(`sfx2_verify.py:199-241`). Independent cross-check: `_staging/audio/measure_wav.py --json`
on SpinUp gives the same **−29.5 LUFS**.

| File | Dur s | sr/ch/bits | RMS dBFS | Peak dBFS | True peak dBTP | LUFS | DC | DC/peak | Clipped | Loop seam |
|---|---|---|---|---|---|---|---|---|---|---|
| `Carousel_SpinUp.wav` | 3.000 | 48k/1/16 | −22.10 | −12.21 | −12.21 | −29.50 | +0.000004 | 0.00002 | 0 | — |
| `Carousel_Running.wav` | 8.000 | 48k/1/16 | −22.00 | −9.99 | −9.86 | −28.37 | +0.000414 | 0.00131 | 0 | 0.01486 (73.8 pct) |
| `Carousel_Running.delivery-mix.wav` | 8.000 | 48k/1/16 | −22.00 | −9.87 | −9.74 | −28.87 | +0.000247 | 0.00077 | 0 | 0.01511 (74.4 pct) |
| `Carousel_Stop.wav` | 3.000 | 48k/1/16 | −22.02 | −8.85 | −8.66 | −37.24 | +0.000002 | 0.00001 | 0 | — |
| `Carousel_HorseCreak.wav` | 1.500 | 48k/1/16 | −27.36 | −6.50 | −6.16 | −24.52 | +0.000023 | 0.00005 | 0 | — |
| `Carousel_OrganStrain.wav` | 6.000 | 48k/1/16 | −23.91 | −6.43 | −6.39 | −24.08 | −0.000007 | 0.00002 | 0 | — |

- **Ceiling:** every file is under the stricter **−5.0 dBTP**; worst of all five is HorseCreak
  **−6.16 dBTP** (1.16 dB margin). Of the three the GDD asks for, worst is Stop **−8.66 dBTP**.
  Zero clipped samples in all six; every DC offset is far under the project's 0.5 %-of-peak limit
  (`fix_dc_offset.py:38` `DC_LIMIT=0.005`; worst measured 0.131 %).
- **Loop:** 8.000 s = 4 revolutions at 0.5 rev/s (`sfx2_gen.py:567-568`). No crossfade — the bed
  is a circular buffer, the creak layer is placed with the wrapping `place()` (`gen_audio.py:179`),
  and the dither is applied to the whole circular buffer. Seam `|x[0] − x[N−1]| = 0.0149` sits at
  the **73.8th percentile** of the file's own adjacent-sample deltas (median 0.0088, p99.9 0.0489,
  max 0.0916) — an ordinary sample step, not a click.
- **Creak events (candidate):** detector = 1.4–2.25 kHz analytic envelope, 20 ms smoothing, −12 dB
  floor, 0.6 s min gap. **8 events at 0.495, 1.505, 2.484, 3.519, 4.488, 5.505, 6.480, 7.505 s**;
  intervals 0.969–1.035 s, i.e. the designed 1.0 s step cadence. Band contrast at the event times:
  **+13.8 dB** over the immediate control in 1.4–2.25 kHz (broad 1.2–4.5 kHz: +8.6 dB), where the
  delivered original measured **−0.9 dB** (buried — no local band maximum at the designed
  rotation-locked squeak times). The delivery mix's own detector fires 12 times, but at the organ's
  band peaks, not at the squeaks; that is why the metric used is event-vs-control at the designed
  times, not a raw count.
- ⛔ **Instrument defect found while cross-checking, reported not hidden:**
  `_staging/audio/content_verification.json` / `dcfix_report.json` carry a `tp_dbtp` field that is
  **below the file's own sample peak** for 4 of these 5 files — e.g. HorseCreak `peak −6.50`,
  `tp_dbtp −9.6`; SpinUp `−12.21` vs `−14.94`. A true peak cannot be below the sample peak, so
  that column is not a true-peak measurement (`verify_content.py:67` `true_peak`). The batch's own
  `sfx2_results.json` and this lane's 16× measurement agree with each other (HorseCreak −6.16;
  Running −9.74 after gain), and those are the values used here. The PASS verdicts and gains in
  those reports are unaffected; only their `tp_dbtp` column is unusable.

## 9. Which three the GDD needs, and what the extras are for

| Cue | GDD role | Import? |
|---|---|---|
| `Carousel_SpinUp` | CS_INTRO / ParkOpening — «карусель крутится сама» (`GDD.md:225`) | **Yes** |
| `Carousel_Running` | the night-long «скрип … в такт шагам» (`GDD.md:69`); loop | **Yes** |
| `Carousel_Stop` | CS_FINALE — «карусель останавливается» (`GDD.md:227`) | **Yes** |
| `Carousel_HorseCreak` | extra — 1.5 s wooden-horse one-shot: a proximity accent, or an alternative rotation-locked creak source | Candidate only |
| `Carousel_OrganStrain` | extra — 6.0 s failing organ: a CS_FINALE layer, or a replacement/duck target for Running's waltz organ if the owner wants it purely mechanical | Candidate only |

All five are measured and delivered, so the owner's decision can be made by ear without another
render pass.

## 10. Import plan for the editor wave

Importing is **not sufficient on its own** — two C++ gates currently make the cues invisible, and
one of them must be opened before the project's own importer can even see them.

1. **Register the ids (Source edit, before import).** Add three rows to `GClipTable`
   (`GNAudioDirector.cpp:292-330`):
   `{ TEXT("Carousel_SpinUp"), false, EGNClipLane::Generated }`,
   `{ TEXT("Carousel_Running"), true, EGNClipLane::Generated }` (looped, like the six circular
   beds at `:295-300`), `{ TEXT("Carousel_Stop"), false, EGNClipLane::Generated }`.
   This one table is both the importer's roster (`ingest_audio.py:543-577`) and the runtime
   registry (`KnownClips`, populated at `GNAudioDirector.cpp:407`; `PlayOneShot` refuses ids not
   in it at `:1541-1548`). Without these rows the importer plans 61 ids and never the carousel.
2. **Make the source file reachable.** `pick_source` only looks at `Audio/Generated/<id>.wav`
   (`ingest_audio.py:239`, `:580-604`). Either (a) extend `pick_source` with the three ids mapped
   to `Audio/Candidates/Carousel/<id>.wav` (the measured copies, sha per §7), or (b) stage those
   three files into `Audio/Generated/` flat under their final names. (a) keeps the approved
   candidates as the engine-recorded source and is the smaller conceptual change; (b) touches no
   script. Prefer (a) unless the wave wants zero importer edits.
3. **Run the project's importer with `MODE = "REAL"`** (`ingest_audio.py:257`; DRY is the default
   by design). It imports each id into **both** roots — `/Game/Audio/SFX/<id>` and
   `/Game/Audio_Lossy/SFX/<id>` (`:264-271`) — sets SoundGroup **EFFECTS** (`SOUNDGROUP_BY_LANE`),
   applies `bLooping` **from the C++ table** (Running true, the others false), and gates on
   48 kHz, 16/24-bit, dead channels, clipping, true peak and the loop-seam p99.9 rule.
4. **Destination names are the bare ids**, matching the 49 already imported:
   `Carousel_SpinUp`, `Carousel_Running`, `Carousel_Stop` (asset name = file name without
   `.wav`; no prefix — cf. `Footstep_Gravel_01`).
5. **Runtime wiring (separate Source change, not this lane).** The consumer hook already exists:
   `GNAudioPlayMap.cpp:106-112` has the `CarouselTurnsByItself` row with `SfxClip = NAME_None`,
   and `:562` logs `none-no-carousel-sfx-asset(GDD.md:69 CRITICAL)`. Wiring means setting that
   `SfxClip` (e.g. `FName(TEXT("Carousel_Running"))`) and removing the absence case. ⚠ **The
   play-map path calls `PlayOneShot` (`:541-543`), which is dry-2D (`GNAudioDirector.cpp:1564`)
   and non-looped; the looped-bed path `SetChannelClip` is also 2D (`:814`), and the only
   positional path today is `PlayEndoOneShot` (`:1611`).** The GDD's «точечный 3D» requirement
   therefore needs a positional-emitter decision in the wiring lane — an imported asset alone
   cannot satisfy it.
6. **Post-import check:** `AssetImportData.get_first_filename()` on the three new assets must
   record a source inside the approved candidate/delivery path, and the content verifier must
   PASS them. Re-run whatever suite the wave uses; this lane ran no build and no editor.

## 11. Taste decisions owed (owner)

1. **Creak prominence.** The candidate's creaks are deliberately prominent: **+13.8 dB** above
   the bed in their own band, where the original mix measured **−0.9 dB**. Subtler is a parameter
   (`amp` in `gen_running_steps.py`, now 0.70), not a rebuild.
2. **Cadence.** 60 steps/min (1.0 s) was chosen as "a slow unseen walk". A rotation-locked creak
   is 1 per 2 s (the original design, `GDD.md:69`'s other possible reading). Which is wanted is a
   taste call.
3. **Which Running to ship:** the rebuild (`Carousel_Running.wav`) or the untouched delivery mix
   (`Carousel_Running.delivery-mix.wav`). Both are in the folder, same length and level.
4. **SpinUp / Stop were not re-cut.** They are the original mixes — SpinUp has an accelerating
   11-hit ratchet, Stop a brake grab and a settling thunk — but they do not share Running's new
   step-creak voice. Re-cutting them is one script run if a matched set is wanted.
5. **The waltz organ.** Running contains a full 3/4 municipal-organ tune. If the carousel should
   read as purely mechanical/creepy, the organ can be ducked or removed — another parameter.
6. **The two extras:** adopt `Carousel_HorseCreak` / `Carousel_OrganStrain` (and where), or ignore.
7. **Mono point source vs stereo.** Mono was chosen from `GDD.md:170` and the imported-SFX
   contract; a stereo version would have to be a 2D bed.

## 12. Not verified

- **No human listening test.** Every number above is measured; whether it sounds like the park is
  the owner's ears.
- **The 1.0 s "unseen step" cadence is a design interpretation** of `GDD.md:69`, not a reference.
- **In-engine 3D attenuation/occlusion is untested** — nothing is imported, so nothing has been
  heard through UE's spatializer at distance.
- **Exact authoring date of the batch-2 WAVs is UNVERIFIED**; all mtimes on disk are the repo-copy
  time (2026-10-17T15:14). The first *tracked* evidence is git `0e650c1`, 2026-09-28 13:58:11
  +0500, which is before the ingest plan — enough to refute "added after", not enough to date the
  synthesis.
- The original Running's buried squeaks may still be perceived as a faint texture even though they
  are not a measured band peak; "buried" is a measurement, not a perceptual verdict.

Machine data: `_staging/audio/carousel/measurements.json`, `_staging/audio/carousel/census.json`.
Scripts: `_staging/audio/carousel/gen_running_steps.py` (rebuild + mastering),
`measure_candidates.py` (six-file measurement), `census.py` (30-row census).
