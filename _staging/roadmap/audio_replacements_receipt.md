# Audio replacement research — licence-clean sources for the three REPLACE rows

**Date:** 2026-12-07 · **Lane:** audio-replacements (research only)
**Outputs:** `E:\GNight\_staging\audio_replacements\` (9 candidate files, 872 789 891 bytes ≈ 873 MB) · this receipt.
**Not done, by instruction:** no edits under `Source/`, `Config/`, `Content/` or `Audio/`, no build, no editor, no commit, no account created anywhere.

---

## 0. Premise correction — the Sangam rows are **NO**, not **REPLACE**

The lane brief named "the Sangam library and a rain FLAC" as the REPLACE items. Measured against `AUDIO_SOURCES.md`, that is not what the file says.

- The four Sangam tracks are **NO — must not ship** (`AUDIO_SOURCES.md:208-211`, summary at `:115` reads `4 | **NO** — must not ship (the 4 commercial-album tracks)`). They are already moved to `Audio\QUARANTINE_NONSHIPPABLE\` (`:394-410`). A **NO** asset is not a licence-repair candidate; replacing a commercial album with a free track is a *music-direction* decision, not a provenance repair.
- The three **REPLACE** rows are all rain/water ambience beds in `Audio\Raw\` (`AUDIO_SOURCES.md:205-207`, summary `:116` reads `3 | **REPLACE** — provenance destroyed, must not ship until re-recorded`). These are the rows this lane researched.

**Verbatim, the three REPLACE verdicts and their stated reasons:**

| Row | File | Shippable? (verbatim) | Stated licence reason (verbatim) | Replacement cell (verbatim) |
|---|---|---|---|---|
| `AUDIO_SOURCES.md:205` | `PuddleSplash_60s.flac` | **REPLACE** | "UNKNOWN AND UNRECOVERABLE. FLAC VORBIS_COMMENT carries only the encoder vendor string ('reference libFLAC 1.3.1 20141125') and ZERO user comments. No title, no author, no licence, no source URL. That bare string is the signature of a BATCH RE-ENCODE…" | "Self-record (see SFX_SOURCING_PLAN.md 'Puddles') or re-acquire the same freesound CC0 file and record its sound-page URL + licence in this table. Format is already correct (48k/24) so it can be re-licensed in place without a re-record." |
| `AUDIO_SOURCES.md:206` | `RainOnBlinds_16min.flac` | **REPLACE** | "UNKNOWN. Same situation: encoder vendor string only, no user comments. Untagged. Oversampled to 96 kHz, not the 48 kHz the GDD claims." | "Best candidate for a free re-acquisition: a freesound CC0 rain recording resampled to 48 kHz. Self-recording rain on a real window with a real microphone is the zero-licence-risk answer…" |
| `AUDIO_SOURCES.md:207` | `RainStorm_Night_Poland.flac` | **REPLACE** | "UNKNOWN. Encoder vendor string only, no user comments, no licence. Contradicts GDD.md:83 ('all source tracks FLAC 48/24') on both rate and depth." | "Re-acquire as freesound CC0, or self-record. 44.1k/16 is the weakest asset of the three ambience beds (16-bit + 44.1 kHz + no provenance)." |

Target spec for all three is already written: `.tools\audio\SFX_SHOOT_LIST.md:125-161` — "48 kHz / 24-bit stereo" for self-recordings; if falling back to a download, "**record the source page URL and the exact licence string in `AUDIO_SOURCES.md` at download time**" (`:158-161`).

---

## 1. The three assets, what they sound like, and where they are used

| # | File | Real format (local probe) | Content | Where used |
|---|---|---|---|---|
| 1 | `Audio\Raw\RainOnBlinds_16min.flac` | 96 000 Hz / 24-bit / 2 ch / FLAC / 16:23 | Heavy rain on window blinds | REAPER `gn_mix_7_1_4.rpp` track `AMB_RAIN__SC_Bed` (`:1342`), item `FILE` at `:1391`, item length 983.11 s, `LOOP 1` |
| 2 | `Audio\Raw\PuddleSplash_60s.flac` | 48 000 Hz / 24-bit / 2 ch / FLAC / 1:00 | Rain-puddle / dripping-water one-shot bed | track `AMB_PUDDLE__SC_Bed` (`:1396`), item `FILE` at `:1440` |
| 3 | `Audio\Raw\RainStorm_Night_Poland.flac` | 44 100 Hz / 16-bit / 2 ch / FLAC / 4:40 | Night rain/storm ambience | track `AMB_STORM__SC_Bed` (`:1445`), item `FILE` at `:1489` |

The mix renders `E:\GNight\Audio\REAPER\_renders\gn_bed_7_1_4.wav` at **12 ch / 48 000 Hz** (`gn_mix_7_1_4.rpp:30`, `:31` `RENDER_FMT 0 12 0`, `:44` `SAMPLERATE 48000 1 0`). These three are **source material for the bed mix**, not runtime assets: the game's ambience beds are `MUS_Ambient_Park` / `MUS_Ambient_Factory` (`Source/GrandpaNight/GNAudioDirector.cpp:360-361`). Replacing the Raw files therefore changes the bed render, not the shipped `Content/` audio, until the bed is re-rendered and re-imported by whoever owns that step.

---

## 2. Licence strategy and one hard constraint

`AUDIO_SOURCES.md:176` records the constraint verbatim: freesound.org is "CC0 / CC-BY / CC-BY-NC, **login required to download**" — "'To download a sound, first make sure you are logged into your registered account.'"

Project rule (`AGENTS.md` §2.6): **"No logins without the owner's say-so."** No Freesound account was created and no Freesound original was downloaded. This is not a blocker for CC0: CC0 Freesound recordings that were mirrored to Wikimedia Commons with the licence intact were eligible and one is a finalist (`Light Rain Distant Thunder`, Freesound `kvgarlic` sound 349454).

Sources actually used:

1. **Wikimedia Commons** — per-file structured data `P275` (copyright licence) = `Q6938433` (CC0 1.0), confirmed against each file page's licensing section.
2. **Internet Archive / APOREE field-recording map** (`radio-aporee-maps`) and community audio — per-item machine-readable `licenseurl` field in `https://archive.org/metadata/<id>`, all finalists `http://creativecommons.org/publicdomain/mark/1.0/`.

**Licence deeds fetched verbatim (deep fetch, 2026-12-07):**

- **CC0 1.0** — `https://creativecommons.org/publicdomain/zero/1.0/`:
  > "The person who associated a work with this deed has **dedicated** the work to the public domain by waiving all of his or her rights to the work worldwide under copyright law, including all related and neighboring rights, to the extent allowed by law."
  > "You can copy, modify, distribute and perform the work, even for commercial purposes, all without asking permission."
- **Public Domain Mark 1.0** — `https://creativecommons.org/publicdomain/mark/1.0/`:
  > "This work has been **identified** as being free of known restrictions under copyright law, including all related and neighboring rights."
  > "You can copy, modify, distribute and perform the work, even for commercial purposes, all without asking permission."
  Residual stated in the deed itself: "The work may not be free of known copyright restrictions in all jurisdictions." For this project (friends-only distribution, `AGENTS.md` §1) this is acceptable; it is recorded rather than hidden.

**Attribution: not required for any finalist** (CC0 and PDM both say "without asking permission"; CC0's deed adds no credit condition). Credit lines are still proposed in §5 for the provenance ledger.

Sonniss GDC packs were **not** used: `AUDIO_SOURCES.md:177` itself marks their licence "**UNVERIFIED this pass**", and the bundles are multi-GB. Pixabay was **not** used: its Content License is not CC0 and no licence page was read this pass; with CC0/PDM candidates available it was unnecessary.

---

## 3. Finalists — downloaded, licence read, format verified locally

All nine files are under `E:\GNight\_staging\audio_replacements\`. Every byte count below is the file on disk and **matches the source metadata exactly**. Format/duration were read with a local probe (`audit_audio.probe_flac` / `probe_wav` for FLAC/WAV; an Ogg Vorbis identification-header + last-page granule probe for OGG), not trusted from a filename.

### Item 1 — replacement for `RainOnBlinds_16min.flac` (foreground rain, needs ~16-20 min)

| Candidate | Source page | Licence (verbatim line) | Author | Duration | Format (local probe) | Bytes | SHA-256 (first 16) |
|---|---|---|---|---|---|---|---|
| **Storm in Quebec on August 10, 2023** | https://commons.wikimedia.org/wiki/File:Storm_in_Quebec_on_August_10,_2023.flac | Commons file page: "This file is made available under the Creative Commons **CC0 1.0 Universal Public Domain Dedication**." — `extmetadata` `LicenseShortName=CC0` | Wilfredo Rodríguez (Wilfredor) | 1563.842 s (26:04) | FLAC 48 000 Hz / 16-bit / 2 ch | 155 729 858 | `56999c9903161ba4` |
| Rain on a tin roof | https://archive.org/details/aporee_32732_37616 | archive metadata `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` | `brodan@global...` (archive.org truncates) | 131.631 s (2:11) | Ogg Vorbis 44 100 Hz / 2 ch | 1 615 978 | `4846595cff4aa99e` |
| Rain Drops Corrugated Iron Sheet | https://archive.org/details/aporee_34496_39657 | archive metadata `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` | `rubicana@gma...` (truncated) | 164.280 s (2:44) | Ogg Vorbis 48 000 Hz / 2 ch | 1 508 202 | `c0175026f171cb5d` |

Acoustic profile (10 s blocks; definitions in §6): Quebec storm RMS median **−24.5 dBFS**, RMS std **2.9 dB**, crest 5.6, centroid **2 428 Hz**, **0 %** blocks above median+10 dB (steady, no thunder spikes), 9 % rumble-dominant blocks. Tin roof: −12.8 dBFS, crest 4.3, centroid 3 097 Hz — dense, bright, steady. Corrugated iron: −43.1 dBFS, crest 23.3, centroid 1 871 Hz — quiet, sparse droplet transients (contact mic), better suited as a detail layer than a bed.

### Item 2 — replacement for `PuddleSplash_60s.flac` (splash / dripping detail, 60 s)

| Candidate | Source page | Licence (verbatim line) | Author | Duration | Format (local probe) | Bytes | SHA-256 (first 16) |
|---|---|---|---|---|---|---|---|
| **Rain Droplets On Surface** | https://archive.org/details/rain-droplets-on-surface | archive metadata `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` | Varun Venugopal | 91.308 s (1:31) | FLAC 96 000 Hz / 24-bit / 2 ch | 38 000 620 | `ad446b9c20708b62` |
| Urban Street on a Rainy Afternoon | https://commons.wikimedia.org/wiki/File:Urban_Street_on_a_Rainy_Afternoon.flac | Commons file page: "This file is made available under the Creative Commons **CC0 1.0 Universal Public Domain Dedication**." — `LicenseShortName=CC0` | Extemporalist | 1800.0 s (30:00) | FLAC 48 000 Hz / 16-bit / 2 ch | 91 187 572 | `ef0511593b1bb0ba` |
| Kelmė, Lithuania, rain pipe | https://archive.org/details/aporee_44910_51029 | archive metadata `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` | alas23/sala | 175.649 s (2:55) | FLAC 44 100 Hz / 16-bit / 2 ch | 13 707 471 | `b14ee1d1eba9b96a` |

Acoustic profile: droplets RMS median **−23.1 dBFS**, crest **10.6**, centroid **5 543 Hz** — bright, discrete droplet transients, exactly the "dripping-water one-shot bed" character. Urban Street: −53.9 dBFS median (very quiet), crest 8.3, centroid 4 008 Hz, 4 % burst blocks; the uploader's description is "**Percussive sounds of raindrops on hard surfaces in foreground. Crows in the background.**" — a 30-minute source of hard-surface droplet transients, contaminated by traffic and crows. Rain pipe: −20.9 dBFS, centroid **848 Hz**, **64 %** of energy below 200 Hz — a resonant drainpipe drone, not a splash.

### Item 3 — replacement for `RainStorm_Night_Poland.flac` (distant storm under-layer, ~10 min)

| Candidate | Source page | Licence (verbatim line) | Author | Duration | Format (local probe) | Bytes | SHA-256 (first 16) |
|---|---|---|---|---|---|---|---|
| **Tempete Quebec ville 12 Aug 2023** | https://commons.wikimedia.org/wiki/File:Tempete_Quebec_ville_12_Aug_2023.flac | Commons file page: "This file is made available under the Creative Commons **CC0 1.0 Universal Public Domain Dedication**." — `LicenseShortName=CC0` | Wilfredo Rodríguez (Wilfredor) | 4190.417 s (1:09:50) | FLAC 44 100 Hz / 24-bit / 2 ch | 520 295 050 | `599a0e18028a50b6` |
| Thunder and rain (Den Haag) | https://archive.org/details/aporee_45370_51523 | archive metadata `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` | Thijs Geritz | 705.959 s (11:46) | Ogg Vorbis 44 100 Hz / 2 ch | 8 449 900 | `2ae7c00ae27270f9` |
| Light Rain Distant Thunder (5 Jul 2016) | https://commons.wikimedia.org/wiki/File:Light_Rain_Distant_Thunder_July_5th_2016.wav | Commons file page: `LicenseShortName=CC0`, "Creative Commons Zero, Public Domain Dedication"; credit = https://freesound.org/people/kvgarlic/sounds/349454/ | kvgarlic (Freesound) | 110.137 s (1:50) | WAV IEEE float 48 000 Hz / 32-bit / 2 ch | 42 295 240 | `aa85a4aa26b261b8` |

Acoustic profile: Tempete RMS median **−33.4 dBFS**, RMS std **7.7 dB**, crest 7.9, centroid **712 Hz**, **78 %** of energy below 200 Hz (median block), **74 %** rumble-dominant blocks, **8 %** thunder bursts — a low, wide storm bed with dynamics. Thunder and rain: −32.4 dBFS, crest 8.4, centroid 2 497 Hz, 29 % low — a more balanced rain/thunder mix. Light Rain: −36.4 dBFS, crest **26.1** (very transient), centroid 3 747 Hz, 3 % low — delicate light rain with distant thunder.

---

## 4. Recommendation

| Item | Recommend | One-line reason |
|---|---|---|
| `RainOnBlinds_16min` | **`Storm_in_Quebec_2023-08-10.flac`** (CC0, 26:04, 48 kHz/16-bit FLAC) | Longest licence-clean continuous rain take found: 26 minutes, lossless 48 kHz, steady profile (RMS std 2.9 dB, zero +10 dB bursts); only shortfall is 16-bit. |
| `PuddleSplash_60s` | **`Rain_droplets_on_surface.flac`** (PDM 1.0, 1:31, 96 kHz/24-bit FLAC) | Bright discrete droplets (centroid 5.5 kHz, crest 10.6) and 91 s covers the 60 s bed with trim room; cleanest splash-detail source. |
| `RainStorm_Night_Poland` | **`Tempete_Quebec_ville_2023-08-12.flac`** (CC0, 1:09:50, 44.1 kHz/24-bit FLAC) | Low-frequency storm bed (78 % energy <200 Hz, 74 % rumble-dominant blocks, 8 % thunder bursts) and 70 minutes of it — exactly the "wide and low, distant thunder" under-layer; resample 44.1→48 kHz. |

Runner-ups: item 1 `Rainonatinroof.ogg` (best literal character — rain on a tin roof — but 2:11 and lossy, so it works as a texture layer, not the 16-minute bed); item 2 `Urban_Street_on_a_Rainy_Afternoon.flac` (30 min of hard-surface droplet transients, CC0, but traffic/crows and a very low level); item 3 `ThunderGentleRain.ogg` (11:46 matches the ~10 min spec and is less rumble-heavy).

**Honest gap:** no free, licence-clean recording of *20 minutes of rain on a window pane* was found. The shoot list's own first answer remains the best one — `SFX_SHOOT_LIST.md:145-148` — a QuadCast S recording is licence-proof by construction. The recommendation above is the best downloadable substitute, not a replacement for that recording.

### Also verified, not downloaded (licence read from metadata/page, no file fetched)

| Candidate | URL | Licence | Author | Duration | Format |
|---|---|---|---|---|---|
| almost distant storm soundscape with rain | https://archive.org/details/aporee_56169_64227 | PDM 1.0 (`licenseurl`) | pedrolotti | 224.31 s | FLAC / WAV |
| Thunder (twice), Kraków (48 kHz) | https://archive.org/details/aporee_50432_57522 | PDM 1.0 (`licenseurl`) | Piotrek Zyla | 332.35 s | FLAC / WAV |
| Tangara, Brazil — rain and thunder during the night | https://archive.org/details/aporee_42979_49032 | PDM 1.0 (`licenseurl`) | Felix Blume | 1800.05 s (30:00) | OGG / MP3 (lossy only) |
| Rain against the window | https://commons.wikimedia.org/wiki/File:Rain_against_the_window.ogg | "Public domain" (pdsounds.org; author released worldwide) | cori | 81.66 s | OGG (mono 44.1 kHz source) |
| Thunder Storm (passing storm, 10:31) | https://archive.org/details/ThunderStorm_943 | Usage: "Public Domain" (CC Public Domain mark) | chillachella | 631.12 s | OGG / MP3 |
| Signature Sounds "Rain Hitting Window SFX" 81 MB pack | https://signaturesounds.org/store/p/rain-hitting-window-sound-effects-free-download-cc0-wav-sample-pack | "100% royalty-free (CC0) — no credit required" | Signature Sounds | pack (short files) | WAV |

The Signature Sounds pack is CC0 and on-topic, but its storefront is a £0.00 checkout flow rather than a direct file link, and it contains short files — not fetched. Marked here so the next lane does not re-derive it.

---

## 5. Follow-up (requires owner approval — nothing was changed)

### 5.1 `AUDIO_SOURCES.md` rows that change

| Location | Current | Required after replacement |
|---|---|---|
| `AUDIO_SOURCES.md:205-207` | Three `REPLACE` rows with "UNKNOWN / UNRECOVERABLE" provenance | Keep the old rows as history, verdict changed to `NO — replaced` (files moved to quarantine), and add three new `YES` rows carrying source URL, exact licence string, author, duration, format, and SHA-256 from §3 |
| `AUDIO_SOURCES.md:113-118` (Summary) | `51` inventoried · `4` NO · `3` REPLACE · `44` YES* | `54` inventoried · `7` NO (4 Sangam + 3 replaced) · `0` REPLACE · `44` YES* — counts move, nothing is silently dropped |
| `AUDIO_SOURCES.md:291-292` | "Rain ambience | PARTIAL | 3 files, all licence-undocumented → REPLACE" and "Puddle / water | PARTIAL | 1 file, licence-undocumented → REPLACE" | Update to the three named replacements with their licences; the wind bed / footsteps / whispers / stingers remain ABSENT |
| `Audio\audio_audit.json` | machine-read inventory of `Audio\` | Regenerate with `python E:\GNight\.tools\audio\audit_audio.py` (measure-only, safe) |

Do **not** run `build_audio_sources.py --force` — it is lossy (`AUDIO_SOURCES.md:95-107`).

### 5.2 Files replaced in `Audio/` (after approval only)

| Path | Action |
|---|---|
| `Audio\Raw\RainOnBlinds_16min.flac` | Move to `Audio\QUARANTINE_NONSHIPPABLE\` (project rule: move, never delete), then place the recommended source at the same path or a new `Audio\Raw\Rain\` path |
| `Audio\Raw\PuddleSplash_60s.flac` | Same |
| `Audio\Raw\RainStorm_Night_Poland.flac` | Same |
| `Audio\REAPER\gn_mix_7_1_4.rpp` | Repoint the three item `FILE` lines (`:1391`, `:1440`, `:1489`) to the new files; the tracks are `AMB_RAIN__SC_Bed` (`:1342`), `AMB_PUDDLE__SC_Bed` (`:1396`), `AMB_STORM__SC_Bed` (`:1445`) |
| `Audio\REAPER\_renders\gn_bed_7_1_4.wav` | Re-render at 48 kHz; 12 ch per the current `RENDER_FMT 0 12 0` (`:31`), with a stereo render for the shipping path |

Conversions required before the mix: every source needs **48 kHz** (project rate); the Tempete is 44.1 kHz/24-bit, the Quebec storm is 48 kHz/16-bit, the droplets are 96 kHz/24-bit. Use an offline resampler; do not upsample bit depth and call it 24-bit. Loop points/crossfades are a mix decision — the replacements are not seamless, and the current items are `LOOP 1`.

### 5.3 Attribution text

**None is legally required** (CC0 / PDM). Suggested credit lines for the ledger, not the game:

- "Storm in Quebec on August 10, 2023" — Wilfredo Rodríguez (Wilfredor), CC0 1.0, via Wikimedia Commons.
- "Rain Droplets On Surface" — Varun Venugopal, CC Public Domain Mark 1.0, via Internet Archive.
- "Tempete Quebec ville 12 Aug 2023" — Wilfredo Rodríguez (Wilfredor), CC0 1.0, via Wikimedia Commons.
- Runner-ups: "Rain on a tin roof" — brodan, PDM 1.0; "Rain Drops Corrugated Iron Sheet" — rubicana, PDM 1.0; "Urban Street on a Rainy Afternoon" — Extemporalist, CC0 1.0; "Kelmė, Lithuania, rain pipe" — alas23/sala, PDM 1.0; "Thunder and rain" — Thijs Geritz, PDM 1.0; "Light Rain Distant Thunder" — kvgarlic, CC0 1.0 (Freesound sound 349454, mirrored on Commons).

---

## 6. Verification evidence

**Download integrity:** each file's on-disk byte count equals the source's declared size — Quebec storm 155 729 858; tin roof 1 615 978; corrugated iron 1 508 202; urban street 91 187 572; rain pipe 13 707 471; droplets 38 000 620; Tempete 520 295 050; thunder gentle rain 8 449 900; light rain 42 295 240.

**Format/duration probe output (local, 2026-12-07):**

```
item1_rain_on_window/corrugated_iron/corrugated_iron.ogg      Vorbis/ogg 48000 Hz 2ch 164.280 s
item1_rain_on_window/quebec_storm/Storm_in_Quebec_2023-08-10.flac  FLAC 48000 Hz 16-bit 2ch 1563.842 s
item1_rain_on_window/tin_roof/Rainonatinroof.ogg              Vorbis/ogg 44100 Hz 2ch 131.631 s
item2_splash_detail/droplets/Rain_droplets_on_surface.flac    FLAC 96000 Hz 24-bit 2ch 91.308 s
item2_splash_detail/rain_pipe/1748kelmechurchtube.flac        FLAC 44100 Hz 16-bit 2ch 175.649 s
item2_splash_detail/urban_street/Urban_Street_on_a_Rainy_Afternoon.flac  FLAC 48000 Hz 16-bit 2ch 1800.0 s
item3_storm_bed/light_rain_distant_thunder/Light_Rain_Distant_Thunder.wav  WAV float32 48000 Hz 2ch 110.137 s
item3_storm_bed/tempete_quebec/Tempete_Quebec_ville_2023-08-12.flac  FLAC 44100 Hz 24-bit 2ch 4190.417 s
item3_storm_bed/thunder_gentle_rain/ThunderGentleRain.ogg     Vorbis/ogg 44100 Hz 2ch 705.959 s
```

**Acoustic metric definitions** (computed with `soundfile` 0.14.0 / libsndfile 1.2.2 + numpy 2.5.3, 10-second blocks, mono downmix): RMS in dBFS per block; crest = block peak / block RMS; spectral centroid on a 1 s Hann-windowed FFT per block; low ratio = fraction of spectral magnitude below 200 Hz; "rumble-dominant" = low ratio > 0.6; burst = block RMS > median + 10 dB. These are objective descriptors, **not** a substitute for listening.

**Acoustic table:**

| File | RMS med (dBFS) | RMS std | Crest med | Centroid | Low<200 Hz med | Rumble blocks | +10 dB bursts |
|---|---|---|---|---|---|---|---|
| Quebec storm | −24.5 | 2.9 | 5.6 | 2 428 Hz | 0.37 | 9 % | 0 % |
| Tin roof | −12.8 | 1.9 | 4.3 | 3 097 Hz | 0.23 | 0 % | 0 % |
| Corrugated iron | −43.1 | 2.9 | 23.3 | 1 871 Hz | 0.22 | 0 % | 0 % |
| Droplets | −23.1 | 3.2 | 10.6 | 5 543 Hz | 0.18 | 0 % | 0 % |
| Urban Street | −53.9 | 5.8 | 8.3 | 4 008 Hz | 0.09 | 0 % | 4 % |
| Rain pipe | −20.9 | 2.7 | 4.8 | 848 Hz | 0.64 | 78 % | 0 % |
| Tempete | −33.4 | 7.7 | 7.9 | 712 Hz | 0.78 | 74 % | 8 % |
| Thunder gentle rain | −32.4 | 3.5 | 8.4 | 2 497 Hz | 0.29 | 0 % | 0 % |
| Light rain distant thunder | −36.4 | 1.4 | 26.1 | 3 747 Hz | 0.03 | 0 % | 0 % |

**Commands / method:** archive.org search + `https://archive.org/metadata/<id>` for licence and file lists; Wikimedia Commons API `action=query&prop=imageinfo&iiprop=url|size|mime|extmetadata|metadata` and structured search `haswbstatement:P275=Q6938433`; downloads via `curl` through the local proxy `127.0.0.1:4444`; probe via `E:\GNight\.tools\audio\audit_audio.py` functions; acoustic analysis via an inline Python script (no helper scripts written). **Tooling note:** `soundfile` 0.14.0 (libsndfile 1.2.2) was installed with `pip install --user` to decode FLAC for the acoustic analysis; no project file was touched by that install.

---

## 7. UNVERIFIED / residuals

1. **No human has listened to any candidate.** Character is inferred from the uploader's description, Commons categories, and the acoustic profile in §6. The Tempete's "distance thunder, no close rain" reading is supported by its low-frequency dominance and burst fraction, not by an audition.
2. **PDM 1.0 is a mark, not a licence**, and its deed says the work "may not be free of known copyright restrictions in all jurisdictions". The uploaders asserted public-domain status; that assertion is what is recorded.
3. **Exact 20-minute rain-on-window recording not found** among free, licence-clean, no-login sources. Self-recording remains the ideal (`SFX_SHOOT_LIST.md:143-156`).
4. **Freesound originals were not fetched** because download requires a logged-in account, and the project forbids logins without the owner's say-so. If the owner authorises one free account, Freesound's CC0 filter becomes available and would widen the pool; today's finalists do not need it.
5. **The 70-minute Tempete file is 496 MB** in `_staging`; delete or archive it after the decision if disk matters. Nothing was placed under `Audio/`.
