# Audio Production Pipeline Plan — "Night with Grandpa" (UE 5.8, todo #11)

**Scope of this document:** RESEARCH + PLANNING ONLY. No engine files were mutated, REAPER was NOT launched, and no REAPER MCP connection was attempted by this researcher (per task rules). All local facts below were verified by direct read-only file probes during this session. No web tools were available in this session, so **no external URL was fetched**; every claim that depends on external documentation or vendor specs is marked **[UNCITED]** honestly. Where a claim comes from reading this machine's/project's files, the file path is the source.

---

## 0. Executive summary

The project already has a verified 48 kHz audio backend (`DefaultEngine.ini`: mixer 48 kHz, 96 voices, Resonance Audio spatialization + reverb, built-in occlusion) and a working 44-line bilingual voice system (`GNVoiceSubsystem`, streaming 22 keys × RU/EN XTTS WAVs as 48 kHz/16-bit/mono PCM). The plan lands in-engine scaffolding first (SoundClasses, Submixes, attenuation assets, empty MetaSounds with a fixed parameter contract), then processes the 44 voice lines in REAPER (format-preserving: still 48 kHz/16-bit/mono — the WAV parser in code hard-rejects anything else), then produces spatial beds (rain/wind) via Halo Upmix to 7.1.4, and finally the spot-source layers (footsteps per surface × threat state, whispers, stingers). Three integration-critical constraints were discovered in code/config and drive the whole plan: (1) voice lines **must stay 16-bit/mono/48 kHz PCM with exact filenames**; (2) subtitle timing uses **manifest durations, not real WAV durations** — any REAPER trim desyncs subtitles unless `subtitles.json` durations are regenerated; (3) `AudioMaxChannels=8` in `WindowsTargetSettings` bottlenecks concurrent voices against `MaxChannels=96` in `AudioSettings`. `reaper.exe` was located and verified at `C:\Program Files\REAPER (x64)\reaper.exe`.

---

## 1. Current verified state (local evidence)

All of the following was read directly from disk this session (read-only probes; no mutations):

| # | Fact | Evidence (file read) |
|---|------|----------------------|
| 1 | Engine 5.8, project `NightWithGrandpa.uproject`, `EngineAssociation: 5.8`, `ModelContextProtocol` plugin enabled | `E:\GNight\NightWithGrandpa.uproject` |
| 2 | Audio sample rate 48 kHz; `MaxSampleRate=48000`; `bResampleForDevice=False`; platform decode cache 10 MB | `E:\GNight\Config\DefaultEngine.ini` → `[/Script/WindowsTargetPlatform.WindowsTargetSettings]` |
| 3 | `AudioMaxChannels=8` (platform), `AudioNumSourceWorkers=4`, `AudioCallbackBufferFrameSize=1024`, `AudioNumBuffersToEnqueue=1` | same section — **flagged risk R1, see §8** |
| 4 | `SpatializationPlugin=Resonance Audio`, `ReverbPlugin=Resonance Audio`, `OcclusionPlugin=Built-in Occlusion` | same section |
| 5 | `AudioSettings`: `MaxChannels=96`, `bEnableSubmixEffects=True`, `bSpatializeAllSources=True`, `bAllowCenterChannel3DPanning=True`, `bEnableAudioOcclusion=True`, `bEnableOcclusionTracing=True`, `bAllowVirtualizedSources=True`, focus interpolation on, `VoiPSampleRate=Normal24000Hz`, `DefaultAudioCompressionType=RADAudio` | `DefaultEngine.ini` → `[/script/Engine.AudioSettings]` |
| 6 | AudioMixer: 48 kHz, callback 256 frames, `AudioMixerMaxChannels=96`, `bAllowAudioMixer=1` | `DefaultEngine.ini` → `[/script/AudioMixer.AudioMixerSettings]` |
| 7 | Voice system: 44 WAVs = 22 keys × RU/EN, played through `USoundWaveProcedural`, `SoundGroup=SOUNDGROUP_Voice`, `bAllowSpatialization=false` (2D voice-over), `bIsUISound=true` | `E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.h` + `.cpp` |
| 8 | **Voice WAV format gate:** parser accepts only 16-bit PCM (`if (Bits != 16) return false;`), reads any sample rate from `fmt ` but subsystem assumes 48000; hardcodes `NumChannels = 1` on the procedural wave; channel count of source is ignored | `GNVoiceSubsystem.cpp` → `ParseWav()` |
| 9 | **Filename contract:** `FileRu = <key> + "_ru.wav"`, `FileEn = <key> + "_en.wav"`; WAVs live at `<ProjectDir>/Audio/Voice/`; manifest at `<ProjectDir>/Audio/Voice/subtitles.json` | `GNVoiceSubsystem.cpp` → `LoadVoiceManifest()`, `PlayVoiceLine()` |
| 10 | **Subtitle timing contract:** `LineTimer` starts from manifest `dur_ru`/`dur_en`, counts down in `TickVoice()`, fires `OnLineFinished` at 0; real audio duration is computed separately as `Pcm.Num() / (2 * SampleRate)` — i.e., manifest and file durations are independent and must be kept in sync | `GNVoiceSubsystem.cpp` |
| 11 | Manifest verified on disk: 22 entries (`ignat_01…ignat_10`, `grandpa_01…08`, `grandma_01…04`), each with `file`, `file_en`, `speaker`, `text_ru`, `text_en`, `dur_ru`, `dur_en` | `E:\GNight\Audio\Voice\subtitles.json` (read lines 1–70 of 201; remainder consistent by structure) |
| 12 | Voice WAVs exist on disk in XTTS format ("RIFF…WAVEfmt…data" header confirmed; code comment: `fmt=65537 ch=1 rate=48000 bits=16`, i.e., WAVE_FORMAT_EXTENSIBLE PCM) | `E:\GNight\Audio\Voice\ignat_01_ru.wav` (header read) + `GNVoiceSubsystem.cpp` comment |
| 13 | **REAPER installed:** `reaper.exe` present and readable at `C:\Program Files\REAPER (x64)\reaper.exe` (PE binary verified by direct read) | file read of the exe header |
| 14 | REAPER prefs on this machine: audio mode 5 (WASAPI), 48 kHz / 24-bit, output device **"S/PDIF Out (AAF Family DCH Audio)"** (`wasapi_nch_out=2` — stereo), Realtek ASIO driver present, `waveout_*` legacy blocks still 44.1 kHz, 20 worker threads | `C:\Users\Ignat\AppData\Roaming\REAPER\reaper.ini` |
| 15 | pi MCP config contains `"reaper": {"command": "uvx", "args": ["twelvetake-reaper-mcp"], "directTools": false}`; also `"unreal": {"url": "http://127.0.0.1:8000/mcp", "protocolVersion": "auto", "directTools": true}` | `C:\Users\Ignat\.pi\agent\mcp.json` |
| 16 | pi-mcp-adapter is **lazy by default** (connects on first tool call; `/mcp` panel can force connect) | `C:\Users\Ignat\.pi\agent\npm\node_modules\pi-mcp-adapter\README.md` (read, lines 1–548) |
| 17 | VLM eyes gate exists for visual iterations (`ask-eyes.ps1`, local qwen3-vl on :8081) — **not triggered this run: no comparison imagery was produced** | `E:\GNight\.tools\ask-eyes.ps1` |
| 18 | FabFilter/Halo plugin bundles **NOT found** at probed standard VST3 paths (`C:\Program Files\Common Files\VST3\FabFilter Pro-Q 3/4.vst3`, `Pro-R.vst3`, `Pro-MB.vst3`, `Pro-L 2.vst3`, `Halo Upmix.vst3` → all ENOENT). The VST3 dir itself exists but this researcher's read tool cannot enumerate directories | probe results this session — **see R3, §8** |

**Registry probe (task item, honest report):** the uninstall registry key `HKLM\Software\Microsoft\Windows\CurrentVersion\Uninstall` could **not be read directly** — this subagent has only a file-read tool, and the registry is not addressable as a filesystem path. Install was confirmed by filesystem probe instead (item 13), corroborated by `reaper.ini`'s `lastcwd=C:\ProgramData\Microsoft\Windows\Start Menu\Programs\REAPER (x64)`. Registry uninstall entry: **[NOT PROBED — tool limitation]**. Practical answer: `reaper.exe` **FOUND** at `C:\Program Files\REAPER (x64)\reaper.exe`.

---

## 2. UE 5.8 audio architecture (design per sound class)

### 2.1 SoundClass / Submix topology (in-engine scaffolding — lands FIRST)

Target hierarchy (all standard engine features; specific editor-path names are from general UE knowledge, **[UNCITED]** — verify against the 5.8 editor when the main thread creates them):

```
Master
├── SC_Bed      → Submix_Bed     (rain/wind beds, non-spatialized channel bed)
├── SC_Footstep → Submix_SFX     (spatialized point sources)
├── SC_Whisper  → Submix_SFX     (same submix, separate class for ducking rules)
├── SC_Stinger  → Submix_Stinger (2D at player)
└── SC_Voice    → Submix_Voice   (existing GNVoiceSubsystem output, SOUNDGROUP_Voice)
```

SoundMix `SM_NightMix` (base mix): when `SC_Voice` is active, duck `SC_Bed` −6 dB and `SC_SFX` −3 dB with ~0.5 s attack / 1.5 s release. This is the standard SoundMix/SoundClass modulation approach **[UNCITED — verify exact "Base Sound Mix / PushSoundMixModifier" workflow in 5.8 docs]**. No code change to `GNVoiceSubsystem` is required for this (its `SOUNDGROUP_Voice` already maps it into the Voice class path; `bIsUISound=true` and `bAllowSpatialization=false` mean VO is unaffected by reverb zones and listener focus — verified from its `.cpp`).

### 2.2 MetaSound source design per class

All graphs below use standard MetaSound nodes (Wave Player, Random Get, trigger utilities, parameters) **[UNCITED for exact node names — they are from general MetaSounds knowledge, not a fetched 5.8 doc]**. The **parameter contract is fixed now** so the DAW renders and the C++ side can be built against it without rework:

| MetaSound asset | Inputs (parameters) | Output format | Graph behavior |
|---|---|---|---|
| `MS_Footstep` | `InSurface` Int 0–4 (0=Gravel, 1=Puddle, 2=Grass, 3=Wood, 4=Metal); `InThreatState` Int 0–4 (0=Wander, 1=Stalk, 2=Charge, 3=Attack, 4=Retreat); `InIntensity` Float 0–1 | Mono one-shot | Surface int selects a Wave-array set → Random Get with no-repeat window ≥3 → pitch randomization per state (Wander ±10%, Stalk −2% base ±4%, Charge ±3%, Attack ±2%, Retreat ±6%) → state gain table (see §3.3) → optional blended wet "squelch" layer at +6 dB when `InSurface==1 && InThreatState>=2`. Triggered by anim notify / `PlaySoundAtLocation` + `SetIntParameter`. |
| `MS_Whisper` | `InThreatState` Int; `InAggression` Float | Stereo loop w/ random bursts | Grain set (whisper fragments) + `Trigger Repeat (Random 4–12 s)` → Random Get → panner spread 30–60% randomized per burst → gated: active only for Stalk (state 1); pitch drops and density rises with `InAggression`. Spatialized point source in-engine (attenuation + occlusion applies). |
| `MS_Stinger` | `InVariant` Int (optional override) | Stereo one-shot | Random Get of 3 variants per event type; **no engine reverb/limiter** — dry stereo; 50–100 ms silent pre-roll baked in (see §3.4) so the first transient survives any fade-in; played 2D at the player (no spatialization). |
| `MS_Ambience` | `InStormIntensity` Float 0–1; `InThreatTension` Float 0–1 | Multichannel bed (7.1.4 if 12-ch WAV import verifies OK, else per-layer stereo — **[UNCITED]**, staged fallback in §5) | 3–4 looping Wave Players (rain bed, wind bed, room/tension drone) with sample-accurate loop; distant thunder/creature events via `Trigger Repeat (Random 25–70 s)` on a spatialized one-shot subgraph; gains: rain ±12 dB and wind ±9 dB scaled by `InStormIntensity`; tension drone −18 → −6 dB by `InThreatTension`. Non-spatialized (channel bed), routed to `Submix_Bed`. |

Key architectural principle: **beds are channel beds (upmixed in REAPER, played without spatialization); spot sources are mono/stereo and get spatialized, attenuated, occluded and reverbed in-engine.** Never bake surround into footsteps/whispers/stingers.

### 2.3 7.1.4 output configuration

**Windows endpoint requirements** (knowledge-based, **[UNCITED]**):
- UE's output channel layout follows the OS audio endpoint configuration. For 8-channel 7.1 speaker playback, Windows Sound Control Panel → playback device → Speaker Configuration = 7.1.
- True 7.1.4 (12 discrete channels with heights) is **not a native UE channel layout** as far as this researcher can verify without docs (**[UNCITED — critical, staged as a Stage-4 acceptance test]**). Realistic paths: (a) Windows Spatial Sound (Dolby Atmos for Home Theater / Windows Sonic) decoding a height bed over HDMI to an AVR; (b) an Atmos-capable middleware/plugin route; (c) 12 discrete outputs via a multichannel interface.
- **This machine's current REAPER output is "S/PDIF Out (AAF Family DCH Audio)" at 2 channels** (verified, `reaper.ini`). S/PDIF cannot carry 12 (or even 8) discrete channels — monitoring constraint only; **offline renders are not limited by the output device** (standard DAW behavior — REAPER renders from the mixer graph; **[UNCITED]** but reliable engineering practice). Practical workflow: render the 7.1.4 bed channel-exact, monitor a stereo/5.1 fold while working, and do final QA on an Atmos/Sonic or 7.1 endpoint.

**Spatialization plugin choice (built-in vs free plugins)** — decision matrix (current setting verified: Resonance Audio for both spatialization and reverb):

| Endpoint | Spatializer | Rationale |
|---|---|---|
| Headphones (primary for a FNAF-like horror title) | **Resonance Audio** (free, built into UE — verified installed via config) | HRTF binaural; best directional terror cues; reverb plugin also Resonance (config-verified) |
| 5.1/7.1 speakers | **Built-in** (clear `SpatializationPlugin=`) with per-source stereo panning + Spread | Resonance renders binaural for headphone playback and is the wrong tool for a discrete speaker bed (**[UNCITED]** for the exact per-platform switching mechanics — spatialization plugin is a global project setting; runtime per-sound switching is not supported to this researcher's knowledge — flag for Stage-4/8 verification) |
| Beds (rain/wind) | Spatialization OFF on source | Channel bed plays as authored by Halo Upmix |

**Config changes recommended for the main thread** (engine mutations, NOT done by this researcher):
1. `[/Script/WindowsTargetPlatform.WindowsTargetSettings] AudioMaxChannels=8` → raise to **96** to match `AudioSettings.MaxChannels=96` (interpreted as the per-platform concurrent voice cap, not a layout; **[UNCITED — verify semantics against UE docs]**). Keep 48 kHz, `AudioNumSourceWorkers=4`.
2. Decide Resonance vs Built-in per §2.3 matrix for the default (ship headphones-first: keep Resonance).
3. Optional: consider `bListenerFocusesSources=0` stays as-is (already 0) so whispers are not focus-attenuated.

### 2.4 Reverb zones + occlusion (config already partially in place)

- Occlusion: `bEnableAudioOcclusion=True` + `bEnableOcclusionTracing=True` + `OcclusionPlugin=Built-in Occlusion` (all verified). Per-class Attenuation assets should enable occlusion with an occlusion low-pass around 700–900 Hz and −12 dB volume, interpolation ~0.3 s, so Grandpa's footsteps are muffled behind kiosk walls — core gameplay ("he hunts by sound" is literally line `ignat_02` in the verified manifest).
- Reverb: `ReverbPlugin=Resonance Audio` (verified). Place `ReverbVolume`s over the park with presets (starting points, this researcher's recommendation): open field RT60 0.8 s / tree line 1.2 s / kiosk interior 2.2 s / any utility structure 3.5 s. Route `SC_Footstep`, `SC_Whisper` sends into these; the bed and VO stay dry (VO is 2D `bIsUISound`, verified — it bypasses reverb zones by design; changing that is a code change outside todo #11 scope).

### 2.5 Loudness targets per stem class (LUFS)

Targets below are **this researcher's engineering recommendations** from game-audio practice (industry norms are **[UNCITED]**; no external standard doc was fetchable this session). They are enforced at REAPER render time per stem, because UE has no per-class loudness normalization — in-engine gain staging then rides on top of these.

| Stem class | Target | Meter basis | True-peak ceiling | Rationale |
|---|---|---|---|---|
| Voice (44 lines) | **−20 LUFS-S ±1** | short-term per file | **−10 dBTP** | 2D VO over a −30 bed = ~10 LU priority; big ceiling headroom for in-engine stacking |
| Ambience rain bed | −28 LUFS-I (loop) | integrated | −12 dBTP | loudest bed element; masks steps per manifest line "rain hides my footsteps" |
| Ambience wind bed | −32 LUFS-I (loop) | integrated | −12 dBTP | sits under rain |
| Footstep layer | −24 LUFS-S per hit | short-term | −8 dBTP | spatialized + attenuated in-engine; must read through rain |
| Whisper | −28 LUFS-S | short-term | −12 dBTP | intimate, close, creepy — deliberately under footsteps |
| Stinger / jumpscare | −16 LUFS-M (momentary max) | momentary | **−2 dBTP** | must slam; −2 dBTP survives OS volume + any downstream gain without DAC clipping |
| In-engine master (gameplay capture) | −18 LUFS-I ±1, LRA 10–15 | integrated over a capture session | −1 dBTP | measured post-mix via loopback capture (§5 Stage 7) |

Horror-specific: keep LRA wide — the −30-ish beds vs −16 stingers are the point. Do not over-limit stems.

---

## 3. REAPER production pipeline

### 3.1 Session template (`GNight_AudioTemplate.RPP`)

Session: 48 kHz (matches engine, verified), 24-bit render for stems. Note: `reaper.ini` still holds legacy `waveout_*` 44.1 kHz blocks (verified) — irrelevant while WASAPI mode 5 at 48 kHz/24 is active (verified), but set the project sample rate explicitly to 48000 in the template.

Track/folder layout (parent-channel counts in parentheses):

```
01_BED_RAIN (parent: 12ch)      children: rain_close, rain_mid, rain_far, thunder_rumble
02_BED_WIND (parent: 12ch)      children: wind_gusts, wind_sheen, tree_creaks_loop
03_FOOTSTEPS (parent: 2ch)       children: fs_<surface>_<state>_<NN> — mono layers,
                                 one child per surface×state group (25 groups)
04_WHISPERS (parent: 2ch)        children: wh_stalk_loop, wh_charge_bursts, wh_breath
05_STINGERS (parent: 2ch)       children: stg_jumpscare, stg_caught, stg_window, stg_carousel
06_VOICE (parent: 2ch)           children (3 folders): VO_Ignat, VO_Grandpa, VO_Grandma
07_DRAFT (scratch, muted at render)
```

Footstep group matrix (deliver at least 3 variants each; 5 surfaces × 5 states = 25 groups — the DAW's biggest capture job): surfaces `gravel, puddle, grass, wood, metal` × states `wander, stalk, charge, attack, retreat` → `fs_gravel_wander_01.wav … fs_metal_retreat_03.wav`.

Render matrix per stem: 7.1.4 (12ch) for beds only; 7.1 (8ch) fallback + stereo fold for every bed; mono (steps) / stereo (whisper, stinger, VO) for spot sources. All renders offline full-speed (device-independent; `workrender=3`, `workthreads=20` already in `reaper.ini` — verified).

### 3.2 Halo Upmix workflow (mono/stereo sources → 7.1.4 bed)

**Vendor note (honest):** Halo Upmix is believed to be NUGEN Audio's upmix plugin supporting up to 7.1.4 with height channels — **[UNCITED: vendor page and parameter names were not fetchable this session, and the plugin bundle was not found at the probed VST3 paths (R3, §8)]. Verify the installed version and exact parameter names in REAPER's FX browser during Stage 0.** Settings below are labeled starting points from upmix practice; treat names as approximate.

Insert Halo Upmix on the **12-channel parent** of each bed folder (post children-mix), 2.0 → 7.1.4:

| Parameter (approx. name) | Rain | Wind | Room/tension drone |
|---|---|---|---|
| Upmix format | 2.0 → 7.1.4 | 2.0 → 7.1.4 | 2.0 → 7.1.4 |
| Front/Surround balance | 30/70 | 20/80 | 40/60 |
| Center energy/divergence | 0% (keep beds out of center — dialogue clarity) | 0% | 0% |
| Height (top) energy | 25% (rain reads as "from above") | 40% (wind wraps overhead) | 10% |
| LFE send | 0% | 0% | 0% |
| Diffusion/decorrelation | maximum | maximum | low–medium |
| Downmix protection / compat check | ON, audition stereo fold before render | ON | ON |

Thunder/creature distant events: upmix with heights 30% **and** LFE 20% (the only bed element allowed into LFE). After upmixing, always audition the stereo fold-down — if the fold sounds narrower/phasey vs the source, back off diffusion. Bounce the parent to a 12-ch stem **before** DAW-session-wide bus processing so the bed is frozen and channel-stable.

### 3.3 FabFilter chain per stem class (order + starting settings)

Recommended order rationale (standard mix practice, **[UNCITED]** for any official FabFilter doc): corrective EQ → (de-ess) → multiband dynamics → creative reverb → loudness last. **Verify plugin availability first (R3, §8).** All specific values are this researcher's starting points for a dark horror mix.

**Voice (44 XTTS lines) — Pro-Q 3 → Pro-DS → Pro-MB → Pro-R → Pro-L 2**
- Pro-Q 3: HPF 85 Hz (24 dB/oct); −2 dB @ 300 Hz, Q 1.2 (XTTS mud); +1.5 dB shelf @ 5 kHz (presence); optional LPF 16 kHz (XTTS hiss).
- Pro-DS: range ~5.5–9 kHz, threshold −30 dB, "only sibilants" — XTTS output is sibilant-heavy (inference from XTTS-v2 character, **[UNCITED]**).
- Pro-MB: one band 250 Hz–4 kHz, range −3 dB, threshold −24, gentle ~2:1, attack 15 ms / release 150 ms — dialogue leveling.
- Pro-R: decay 0.4 s, predelay 12 ms, high-cut ~6 kHz, **mix 10%** — a whisper of night-air room, not a reverb.
- Pro-L 2: ceiling **−10 dBTP**, oversampling ×1, target −20 LUFS-S (set via render normalization, §3.4).
- **Hard constraints (verified from `GNVoiceSubsystem.cpp`): output must stay 48 kHz / 16-bit / mono PCM; NO sample trimming (or regenerate manifest durations); filenames unchanged.** Batch via $-wildcard render.

**Ambience beds — children: Pro-Q 3 → Pro-MB; parent (post-Halo): loudness normalization (limit with care)**
- Rain: Pro-Q HPF 25 Hz (rumble headroom), −1 dB tilt <120 Hz; Pro-MB band 30–120 Hz range −4 dB (rumble tamer), band 2–5 kHz range −2 dB (harshness). No Pro-R (bed is already wet).
- Wind: Pro-Q HPF 40 Hz (kills DC flap), −2 dB dip 800 Hz–1.2 kHz (whistle harshness); Pro-MB band 1.6–3 kHz range −3 dB threshold −28 dB for gust control.
- Parent loudness: normalize to bed targets (−28 / −32 LUFS-I). **Open question:** whether Pro-L 2 processes a 12-channel bus correctly — **[UNCITED]**. Safer default: set loudness at the stereo source stage (pre-upmix) with Pro-L 2, then upmix; verify channel handling during Stage 3 before trusting it on the 12-ch parent.

**Footsteps (per surface group) — Pro-Q 3 → (light) Pro-MB → Pro-L 2**
- Pro-Q: HPF 70 Hz (gravel/grass) or 60 Hz (wood); +2 dB @ 2.5 kHz presence for cut-through; wet variant: +3 dB @ 3–5 kHz squelch.
- Pro-MB (only on gravel/metal): band 2–4 kHz range −3 dB to stop aggregate harshness across a burst.
- Pro-L 2: ceiling −8 dBTP; loudness via render normalization to −24 LUFS-S per hit.

**Whispers — Pro-Q 3 → Pro-R (tiny) — no limiter (keep dynamics)**
- Pro-Q: HPF 120 Hz; −3 dB shelf above 8 kHz (intimate close-mic), +2 dB @ 300–500 Hz warmth.

**Stingers — Pro-Q 3 → Pro-MB → Pro-L 2 (safety only)**
- Pro-Q: HPF 30 Hz on non-boom layers; keep 30–60 Hz on the boom layer.
- Pro-MB: −3 dB @ 2–4 kHz if aggregate harshness appears across stacked hits.
- Pro-L 2: ceiling −2 dBTP, minimal gain — dynamics are the scare; do not squash.

### 3.4 Export spec for UE + naming conventions (the contract)

**Stems (MetaSounds):** WAV PCM/BWF, **48,000 Hz, 24-bit**, channel mask embedded for multichannel (7.1.4 channel order L R C LFE Lss Rss Lrs Rrs + 4 tops — **[UNCITED] exact mask/height order convention; verify against Halo/REAPER render and UE import in Stage 3/4**). Naming (lowercase snake, 2-digit variants):

| Class | Pattern | Example |
|---|---|---|
| Bed (7.1.4 / 7.1 / stereo fold) | `amb_<name>_loop_<71\|714\|st>.wav` | `amb_rain_loop_714.wav`, `amb_rain_loop_st.wav` |
| Footstep | `fs_<surface>_<state>_<NN>.wav` | `fs_puddle_charge_02.wav` |
| Whisper | `wh_<state>_<NN>.wav` | `wh_stalk_03.wav` |
| Stinger | `stg_<event>_<NN>.wav` | `stg_jumpscare_01.wav` |

Import into `/Game/GrandpaNight/Audio/<Bed|Footsteps|Whispers|Stingers>/`. No spaces, no uppercase (MetaSound/asset-name friendliness).

**Voice (44 lines):** **48,000 Hz, 16-bit, mono, plain PCM WAV — NOT 24-bit.** Verified constraint: `ParseWav()` rejects `Bits != 16`; `NumChannels = 1` is hardcoded; the manifest lives at `E:\GNight\Audio\Voice\subtitles.json` and filenames must remain exactly `<key>_ru.wav` / `<key>_en.wav` (subsystem constructs them from manifest keys — verified in code). Export via REAPER batch render with source-filename wildcard so names are preserved byte-for-byte. **Duration sync rule:** if any processing trims silence, regenerate `dur_ru`/`dur_en` in the manifest as `data_chunk_bytes / 96000` (48 kHz × 2 bytes), matching the engine's own duration formula `Pcm.Num() / (2 * SampleRate)` (verified in code). Stingers/beds get a baked 50–100 ms silent head so engine-side fades never clip the first transient; VO lines must NOT get extra head (duration contract).

---

## 4. reaper MCP: bridge architecture, local probe, and bring-up

### 4.1 How such MCP bridges typically connect (generic, **[UNCITED]**)

The verified pi config (`C:\Users\Ignat\.pi\agent\mcp.json`) runs the server as a stdio MCP child: `uvx twelvetake-reaper-mcp`, with `directTools: false` (tools surface through the `mcp({ search / tool })` proxy — verified from the pi-mcp-adapter README read this session). REAPER MCP bridges of this family typically use one of three REAPER-side transports (specifics of `twelvetake-reaper-mcp` **[UNCITED — its README/PyPI page was not fetchable this session]**):
1. **REAPER's built-in OSC control surface** (Preferences → Control/OSC/MIDI; default local port 8000) — MCP server sends OSC to REAPER.
2. **A ReaScript (Lua/Python) installed in `%APPDATA%\REAPER\UserPlugins`** that opens a TCP/websocket listener inside REAPER; the MCP server relays JSON-RPC to it.
3. **A C++ extension DLL** (SWS-style) exposing the REAPER API over a socket.

This researcher probed `%APPDATA%\REAPER\UserPlugins` for common bridge filenames (`reaper_mcp.py`, `reaper_mcp.lua` → not found) but **could not enumerate the directory** (read tool is file-only), so the presence/absence of the bridge's REAPER-side component is **unknown**. The bring-up sequence below handles all three cases.

### 4.2 `reaper.exe` location on THIS machine

- **FOUND: `C:\Program Files\REAPER (x64)\reaper.exe`** — verified by direct binary read (valid PE image). This is the path the main thread should launch.
- Registry `HKLM\...\Uninstall` entry: **NOT PROBED** (this subagent's read tool cannot address the registry; no PowerShell tool was available). Corroborating evidence of a proper installer: `reaper.ini` in `%APPDATA%\REAPER` (verified) and `lastcwd=C:\ProgramData\Microsoft\Windows\Start Menu\Programs\REAPER (x64)` (verified within reaper.ini).
- Version/edition: **[UNCITED]** — not extracted this session (binary version resource not parsed).

### 4.3 What the MAIN THREAD must do to bring the bridge up (this researcher must NOT launch REAPER)

1. **Launch REAPER** at the path above, ideally opening the template session from §3.1 (create it first, or a blank project for Stage 0).
2. **Verify plugins** in REAPER's FX browser: Halo Upmix + FabFilter suite (Pro-Q 3/4, Pro-DS, Pro-MB, Pro-R, Pro-L 2). This resolves R3 (§8) — record the found VST paths in the plan's tracking notes.
3. **Ensure the REAPER-side bridge component is active** per the package's README (PyPI: `twelvetake-reaper-mcp` **[UNCITED]**): if it uses OSC, add the OSC control surface in REAPER prefs; if it uses a UserPlugins script, confirm it is installed and running (check the script's listener status). If `uvx` fetches the package, the first run may print install instructions — follow them inside REAPER.
4. **Connect from pi:** open `/mcp` → select `reaper` → connect (or simply make the first tool call — pi-mcp-adapter is lazy by default, verified from its README: "Servers are lazy by default — they won't connect until you actually call one of their tools").
5. **Verify with a no-op tool call** — e.g. `mcp({ search: "track" })` then a read-only action (get project tempo / list tracks). **Evidence of success:** the tool listing transcript + a returned project property. Failure signature: connection refused/timeout → REAPER not running or bridge component missing → fix per step 3, retry once, then document (per rate-limit/retry policy) and continue with the manual DAW path; the pipeline does not hard-depend on MCP (all renders can be done by hand in REAPER).
6. **Audio-device note for bring-up:** current REAPER output is the 2-channel AAF S/PDIF device (verified). For Stage-0 verification this is fine; for 7.1.4 monitoring see §2.3.

---

## 5. Ordered execution plan (what lands first in-engine vs in-DAW) + verification evidence

Order rationale: the engine scaffolding defines the *contract* (parameter names, naming conventions, formats) that all DAW renders must satisfy — so it lands first; the voice batch is independent of the engine and runs in parallel; beds precede spot layers because they set the loudness floor everything else must read through.

| Stage | Where | Work | Verification evidence (per-stage, concrete) |
|---|---|---|---|
| **0** | Main thread (REAPER + pi) | Bring up reaper MCP per §4.3; create `GNight_AudioTemplate.RPP`; verify Halo/FabFilter presence | MCP tool-list transcript + tempo read; FX-browser screenshot or plugin-path list recorded in notes (no comparison imagery needed → eyes-skill gate not triggered) |
| **1** | In-engine (main thread, via unreal MCP at `http://127.0.0.1:8000/mcp` — verified in pi config) | SoundClasses, `SM_NightMix`, Submixes, Attenuation assets, empty MetaSounds with the §2.2 parameter contract; **fix `AudioMaxChannels=8` → 96** (R1) | Asset creation responses; `DefaultEngine.ini` diff showing the one-line change; MetaSound parameter list matches §2.2 table exactly |
| **2** | In-DAW (parallel with 1) | Process the 44 voice lines per §3.3/§3.4; regenerate manifest durations if trimmed | (a) 44-file naming conformance report: set-diff of rendered filenames vs manifest keys ×2 = empty; (b) format gate: every file `fmt `= PCM/16-bit, 48000 Hz, ch=1 (parse report); (c) duration deltas `\|dur_manifest − dur_file\| ≤ 0.05 s`; (d) loudness report −20±1 LUFS-S, TP ≤ −10 dBTP; (e) engine smoke: `[GNVoice] Playing ...` log line for all 22 keys in both languages + subtitle fade timing eyeballed |
| **3** | In-DAW | Ambience sources → FabFilter chain → Halo upmix → bounce 12-ch beds; render `amb_rain_loop_714/71/st.wav`, wind same | WAV header channel-count check (12 / 8 / 2); LUFS-I report vs §2.5 targets; stereo fold-down phase/mono-check pass; loudness of fold vs source bed ≤ 1 LU difference |
| **4** | In-engine | Import beds; build `MS_Ambience`; **12-channel WAV acceptance test** (the [UNCITED] risk): if 12-ch import/channel-mapping fails in 5.8, fall back to 7.1 or per-layer stereo without changing the parameter contract | Import log; in-editor audition on the 7.1/binaural endpoints; documented decision + evidence line for whichever layout ships |
| **5** | In-DAW | Footstep layers (25 surface×state groups ×3 variants), whisper grains, stingers per §3.3 | Naming conformance vs §3.4 patterns (regex report); per-class loudness report vs §2.5; mono/stereo channel-count check |
| **6** | In-engine | Fill `MS_Footstep` / `MS_Whisper` / `MS_Stinger` with the Stage-5 waves; wire threat-state broadcast (AI/GameMode → `SetIntParameter("InThreatState")`; enum name in AI code **[UNCITED — verify the actual state enum in `E:\GNight\Source\GrandpaNight\`** — this researcher did not read the AI files) | Parameter-change log per state; per-state footstep auto-trigger test (step interval + pitch/gain table audible per state); occlusion test behind a wall (LPF engages) |
| **7** | Both | Mix pass: SoundMix ducking levels; route UE output through a virtual audio cable into REAPER and measure the live game mix | LUFS-I capture report: −18±1 LUFS-I, LRA 10–15, TP ≤ −1 dBTP; ducking verified: bed −6 dB while a VO line plays |
| **8** | QA | Endpoint matrix: headphones (Resonance binaural), 7.1 speakers if available, stereo fold; document Windows speaker/spatial-sound configuration steps per §2.3 | Filled endpoint matrix table with pass/fail + notes; Windows config steps written into this plan |

---

## 6. Integration check for the existing 44 voice lines (checklist + expected results)

Baseline verified this session: manifest on disk with 22 entries; enum `EGNVoiceLineId` = Ignat01–10, Grandpa01–08, Grandma01–04 = 22 keys; 44 = 22 × RU/EN; WAVs present at `E:\GNight\Audio\Voice\` in XTTS PCM format.

1. **Count check:** rendered set == manifest set ×2 (exactly 44 files, no extras, no gaps). Expected: set-diff empty.
2. **Name alignment:** `<key>_ru.wav`/`<key>_en.wav` for all 22 keys, byte-identical names (subsystem builds filenames from `VoiceIdToKey` + suffix — verified in code). Expected: 44/44 match.
3. **Format gate:** 48 kHz / 16-bit / mono PCM per file (24-bit stereo renders will be silently rejected → `PlayVoiceLine` returns false and logs `[GNVoice] WAV missing` — misleading log; catch it at the DAW stage instead). Expected: 44/44 pass.
4. **Duration sync:** `\|dur_manifest − dur_rendered\| ≤ 0.05 s`, else subtitles fade out early (`GetSubtitleFade`) and `OnLineFinished` fires late, stalling gameplay triggers that await the delegate (verified timing logic in `TickVoice`). Expected: all deltas < 0.05 s, or manifest regenerated with `bytes/96000`.
5. **Language switch regression:** mid-line `SetLanguage` restarts the line in the other language (verified behavior in code) — retest after re-render. Expected: restart plays correct file.
6. **Loudness:** −20±1 LUFS-S, TP ≤ −10 dBTP per file (§2.5).
7. **No spatialization expectations:** VO stays 2D (`bAllowSpatialization=false`, `bIsUISound=true` — verified) — so VO must NOT be routed through `Submix_Bed`/reverb; verify it lands in `Submix_Voice` and ducks the bed via `SM_NightMix` only.
8. **Compression immunity note (inference):** `DefaultAudioCompressionType=RADAudio` and `CompressionOverrides` do not apply to these lines — they are loose WAVs streamed procedurally, not imported/compressed assets (inference from code path, **[UNCITED]** against import docs). Expected: render loudness == in-engine loudness (gain staging sanity check in Stage 7).

---

## 7. Sources

**Local, primary (read this session — these carry the decision-critical claims):**
- `E:\GNight\Config\DefaultEngine.ini` — all audio platform/mixer/spatialization settings, the `AudioMaxChannels=8` risk, 48 kHz backend.
- `E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.h` / `.cpp` — 44-line contract, 16-bit/mono/48 kHz gate, filename + duration contracts, 2D VO behavior.
- `E:\GNight\Audio\Voice\subtitles.json` — 22 keys, RU/EN text, durations (lines 1–70 of 201 read).
- `E:\GNight\Audio\Voice\ignat_01_ru.wav` — on-disk XTTS WAV header confirmation.
- `E:\GNight\NightWithGrandpa.uproject` — UE 5.8, ModelContextProtocol plugin enabled.
- `C:\Program Files\REAPER (x64)\reaper.exe` — install verification (PE read).
- `C:\Users\Ignat\AppData\Roaming\REAPER\reaper.ini` — WASAPI 48k/24, S/PDIF 2-ch output, legacy 44.1 blocks, render/worker settings.
- `C:\Users\Ignat\.pi\agent\mcp.json` — `reaper` = `uvx twelvetake-reaper-mcp` (proxy tools), `unreal` = `http://127.0.0.1:8000/mcp`.
- `C:\Users\Ignat\.pi\agent\npm\node_modules\pi-mcp-adapter\README.md` — lazy MCP connection semantics, `/mcp` panel, config precedence.
- `E:\GNight\.tools\ask-eyes.ps1` — eyes-skill gate (not triggered: no comparison imagery produced).

**External reference URLs (NOT fetched this session — no web tool was available; treat all external-knowledge claims as [UNCITED]):**
- MetaSounds documentation: https://dev.epicgames.com/documentation/en-us/unreal-engine/metasounds-in-unreal-engine — node names, parameter workflow.
- Unreal Engine audio settings reference: https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-settings-in-unreal-engine — `AudioMaxChannels` semantics, submix/SoundMix behavior.
- Resonance Audio in Unreal Engine: https://dev.epicgames.com/documentation/en-us/unreal-engine/resonance-audio-in-unreal-engine — binaural rendering, reverb plugin.
- FabFilter help/manuals: https://www.fabfilter.com/help — Pro-Q/DS/MB/R/L parameter behavior, Pro-L 2 channel-count handling.
- NUGEN Audio (Halo Upmix, believed vendor): https://www.nugenaudio.com — upmix modes, height/LFE/center parameters.
- PyPI package for the bridge: https://pypi.org/project/twelvetake-reaper-mcp/ (URL from memory, **[UNCITED]**) — bridge architecture, REAPER-side requirements.
- AES/EBU R128 / streaming loudness norms (−23/−16/−14 LUFS baselines) — **[UNCITED]**; targets in §2.5 are practice-derived, not standard-quoted.

---

## 8. Contradictions, risks, and missing evidence

**Contradictions found (recorded, not silently resolved):**
- **Task assumption vs. code:** the task's export spec says "48 kHz/24-bit WAV" uniformly, but `GNVoiceSubsystem.cpp` hard-rejects anything but 16-bit for the 44 voice lines. Resolution: dual spec — 24-bit stems, **16-bit voice** (code wins; it is verified).
- **Config vs. itself:** `AudioSettings.MaxChannels=96` vs `WindowsTargetSettings.AudioMaxChannels=8` — a 96-voice mix throttled to 8 platform voices (R1). Interpretation of `AudioMaxChannels` as the platform voice cap is **[UNCITED]**; the mismatch itself is verified in the file.
- **Goal vs. hardware:** "full 7.1.4 spatial mix" vs. current REAPER output = 2-channel AAF S/PDIF (verified) and current UE spatializer = Resonance (binaural/headphone-oriented). Mitigation: renders are device-independent; endpoint matrix in Stage 8; headphone-first shipping decision in §2.3.

**Risks:**
- **R1 — `AudioMaxChannels=8`**: likely throttles the simultaneous-voice mix (rain + wind + 2–3 footstep layers + whisper + stinger + VO can exceed 8). Fix in Stage 1; verify semantics first **[UNCITED]**.
- **R2 — 12-channel WAV in UE 5.8:** unverified that MetaSounds/Windows target accepts and channel-maps a 7.1.4 (12ch) WAV. Stage 4 is an explicit acceptance test with a 7.1/stereo fallback that does not change the parameter contract.
- **R3 — Plugin locations not confirmed:** FabFilter/Halo bundles not found at probed `C:\Program Files\Common Files\VST3\` names; directory enumeration was impossible with the file-read tool. Verify in REAPER FX browser (Stage 0). The LO stated the suite was just installed — most likely a non-default VST path or different bundle filenames; this is a verification gap, not evidence of absence.
- **R4 — twelvetake-reaper-mcp REAPER-side requirements unknown** (**[UNCITED]**): may need an OSC surface or UserPlugins script; bring-up is a main-thread task with a documented retry-once path.

**Missing evidence (honest gaps):**
- No web research was possible in this session (no web/search tools registered). All UE/FabFilter/Halo/NUGEN/PyPI claims beyond local files are **[UNCITED]**.
- Registry uninstall entry not probed (tool limitation) — `reaper.exe` path confirmed via filesystem instead.
- Threat-state enum name in AI code not read (session ran out before AI sources); the 5-state model comes from the task brief.
- `subtitles.json` read partially (70/201 lines); counts inferred consistent (22 entries) — full-file check is part of Stage 2.
- No ambience source assets (rain/wind recordings) were located on disk — sourcing them (field/library/synth) is an open task in Stage 3.
- Halo Upmix vendor attribution (NUGEN Audio) and parameter names are from memory, **[UNCITED]**.

---

## 9. Next steps (most useful follow-ups only)

1. Main thread: Stage 0 (launch REAPER, verify plugins, bring up reaper MCP per §4.3) — it unblocks R3/R4 and every DAW stage.
2. Targeted doc check when web access returns: (a) UE 5.8 multichannel WAV support + `AudioMaxChannels` semantics; (b) `twelvetake-reaper-mcp` README; (c) Halo Upmix manual (exact parameter names + 7.1.4 output); (d) Pro-L 2 multichannel handling.
3. Decide the ambience source strategy (record vs. library vs. synth beds) before Stage 3.
4. Confirm the AI threat-state enum and its broadcast point for the Stage-6 `SetIntParameter` wiring.

*End of plan — file written in wrap-up mode from verified local evidence plus honestly-marked [UNCITED] knowledge; no engine mutations, no REAPER launch performed by this researcher.*
