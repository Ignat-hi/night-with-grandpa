# The audio chain, re-specified from evidence — stage 3 does not work as written

**Date:** 2026-09-28 · **Owner of this file:** audio-enhancer-chain agent · **Editor lane:** NOT touched.
**Scope:** re-specify the owner's audio chain against what is actually installed and what the engine
actually accepts. One report. No project, REAPER project, C++ or `Config/` file was modified.

---

## 0. The one-paragraph answer

> **"Like HDR but for music" is Zynaptiq's own tagline for INTENSITY 2 — which is installed.**
> It is not Clarity Vx, and it is not Halo. The owner bolted the phrase onto Halo because Halo is
> the upmixer sitting in the same stage, but the phrase was INTENSITY 2's marketing line
> (`zynaptiq.com/intensity/`). INTENSITY 2 therefore belongs in the chain, in the stage the owner
> put it in, doing the job the owner assigned to Halo. **The enhancers and the upmixer are two
> different stages and must be un-conflated.** Separately, **Halo's 7.1.4 output is IMPOSSIBLE on
> this licence** (the binary contains the literal gate string `3D Immersive Extension license`), and
> **UE 5.8 cannot import a 12-channel asset in any case** — the ceiling is 8 channels. Stage 3
> survives as *5.1 upmix + a 7.1 fold*, never as 7.1.4.

**Headline verdicts**

| Owner's stage | Verdict |
|---|---|
| stereo/mono source, project-level upmix | **SURVIVES** — trivially |
| Gullfoss master, Recover + Tame at 20% | **SURVIVES verbatim** — both controls verified present in the binary |
| Pro-L 2, −4 dBFS TP limit, ×16 oversample, "Safe" preset | **SURVIVES verbatim** — all four features verified present |
| "gentle & musical" | **SURVIVES as intent, unmeasurable as written** — needs a number |
| Halo Upmix **as an enhancer** | **IMPOSSIBLE** — Halo has no enhancement section; zero control-context hits |
| Halo Upmix **as an enhancer**, substituted | **SUBSTITUTE** → INTENSITY 2 (installed) + Pro-DS + Saturn 2 |
| Halo Upmix **to 7.1.4** | **IMPOSSIBLE** — extension-gated *and* over the engine's channel cap |
| `Pop & Rock 2` / `Film Score 2` presets | **UNREACHABLE** — they live in the Overheads tree of the missing extension |
| "intensity 2 default" | **SURVIVES and is the correct answer to the enhancer question** — the owner's own instinct, misfiled |
| Pro-L 2 on output, ×4, −4 dBFS TP, "Safe" | **SURVIVES verbatim** |
| 7.1.4 WAVs to engine | **IMPOSSIBLE** — deliver 8-channel 7.1 instead; it already exists on disk |
| downmix if needed | **SURVIVES, already done** — 2.0 and binaural folds are on disk |

---

## 1. What "like HDR but for music" means

### 1.1 VERIFIED — it is INTENSITY 2's own sentence

Zynaptiq's product page, verbatim, first line of the INTENSITY 2 description:

> *"Conceptually similar to what HDR does for photography, INTENSITY 2 brings out a sound's
> inherent detail, increases perceived loudness, and adds clarity and bite - and is operated using
> essentially a single control. Between three proprietary algorithms, mid/side processing, an
> optional soft-knee saturating limiter, **16-channel support**, and a super-fast and inspiring
> workflow, INTENSITY 2 is a must-have for mixing, mastering, and sound design."*

Sources, all the same sentence:
- `https://www.zynaptiq.com/intensity/` (primary, vendor)
- `https://www.zynaptiq.com/intensity/intensity-overview/` (primary, vendor)
- `https://www.zynaptiq.com/intensity/early-access-downloads/` (primary, vendor)
- Quoted verbatim in trade press: `musictech.com/news/gear/zynaptiq-intensity-2-plugin/`,
  `production-expert.com/production-expert-1/zynaptiq-intensity-2-first-look`

**Every term in the owner's sentence maps 1:1 onto that paragraph.** "Like HDR" ← *"what HDR does
for photography"*. "But for music" ← *"brings out a sound's inherent detail … increases perceived
loudness … adds clarity"*. "An **ENHANCER, not an upmixer**" ← *"brings out detail / clarity /
perceived loudness"*, which is enhancement, not placement. And the owner's own clarification that
**INTENSITY 2 is a separate Zynaptiq plugin** is simply *true* — it is a different product from
NUGEN's Halo, but it is the product the HDR phrase came from.

**And it is installed:** `C:\Program Files\Common Files\VST3\Zynaptiq\INTENSITY 2 VST3.vst3`.

The owner's instruction therefore contains a **misfiling, not a misidentification**: they correctly
identified the HDR-phrase as belonging to an enhancer rather than an upmixer, and then assigned it
to the upmixer. The enhancer is INTENSITY 2. Moving it out of Halo and into its own stage fixes
the chain with **no purchase, no download, and no new software**.

### 1.2 VERIFIED — what INTENSITY 2 actually is

From the vendor page, and independently from the VST3 bundle on disk:

- **Three algorithms:** `SMOOTH`, `CRYSTAL`, `BRONZE`. `CRYSTAL` and `BRONZE` run near-zero
  latency (3 samples) on a minimum-phase filter bank, optionally 64-bit.
- **M/S processing:** stereo instances can process the stereo signal, Mid only, or Side only.
- **BIAS:** frequency-dependent processing with more curve presets.
- **Soft-knee saturating limiter** at the output stage.
- **1 to 16 channels** — "all common sampling rates from 44.1kHz to 192kHz".
- VST3 / AU / AAX Native, 64-bit.
- *"INTENSITY is equally suited for processing individual tracks like speech, SFX, instruments … as
  well as full mixes, **multi-channel film stems**, drum busses."*
- Its core: *"A combination of advanced **neural network** based analysis and proprietary input and
  output transforms is used to separate the signal into broad strokes and detail features."*

The 16-channel support matters here: INTENSITY 2 is the **only installed plugin that can legally
process a 12-channel stem**, and the only installed plugin whose advertised purpose is
detail/clarity/perceived-loudness enhancement — i.e. the only installed candidate for the
"HDR for music" role.

### 1.3 A correction to the brief: Clarity Vx is **Waves**, not Steinberg

The task brief said "Steinberg Clarity Vx". **VERIFIED: Clarity Vx is a Waves Audio product.**

- `https://www.waves.com/plugins/clarity-vx` — Waves, *"Powered by Waves Neural Networks"*.
- MSRP **$199.00**, current **$49.99** (75% off), perpetual licence
  (`pluginboutique.com`, MSRP/skuPrice fields read from waves.com product JSON).
- €28 at Thomann, *"License validity: perpetual"*, formats **AAX / AU / VST3 64-bit**.
- First shipped 2022-03 (`proaudio.de`, 2022-03-08; `musicradar.com`, 2022-03-08).
- Explicitly **no free plan** — *"Paid · No free plan — trial or paid only. Facts checked 19 Sep 2026"*
  (`itechguides.com/best/ai-speech-enhancement-software/waves-clarity-vx/`).
- **Not installed.** VERIFIED — no `Waves` or `iZotope` directory under `C:\Program Files\` or
  `C:\Program Files\Common Files\VST3\`, and no `C:\ProgramData\Waves` / `C:\ProgramData\iZotope`.

(There *is* a separate **Steinberg "Clarity"** mastering/mixing plugin with Vulf Kent — a different
product. The confusion is understandable and is worth retiring from the brief.)

**iZotope RX is likewise not a viable zero-cost answer.** VERIFIED: RX 11 offers a **10-day free
trial**; the subscription tiers are paid and auto-renew (`izotope.com/pages/subscriptions`:
*"If you cancel within that period, you won't pay anything. After the free trial, your plan will
automatically renew monthly."*). Modules the owner would want — Spectral De-noise, De-ess, Voice
De-noise, Dialogue Isolate — are in RX **Elements/Standard**, i.e. behind a paid tier
(`docs.izotope.com/rx11/en/rx-overview.html`). Trial-use for a friend's game is lawful and
attributable, but it is **not zero-cost and not permanent**. Ranked below every option in §1.4.

### 1.4 Ranked options for real AI/algorithmic restoration — all verified at zero cost

Ranked by fit to the actual job (synthetic 48 kHz mono TTS voice, 44 XTTS-v2 lines) against cost
and licence risk. **None are installed. Nothing was installed — this is a ranking, not an action.**

| Rank | Option | What it genuinely does here | Licence | Cost | Fit |
|---|---|---|---|---|---|
| **1** | **INTENSITY 2** — *already installed* | Detail/clarity extraction, perceived-loudness lift, M/S, soft-knee limiter. **No bandwidth extension, no denoise, no de-ess.** | Proprietary, licensed | **0** | **Enhancer, not restorer.** Gets ~60% of the intent. |
| **2** | **LavaSR** — `ysharma3501/LavaSR` | Vocos-based **bandwidth extension**, 8–48 kHz in / 48 kHz out, with a Linkwitz-Riley refiner and a UL-UNAS denoiser. Vendor states: *"**Enhancing TTS**: LavaSR can enhance TTS(text-to-speech) model quality considerably with nearly 0 computational cost."* Trained on VCTK with 8/16/24 kHz resampling + noise. 573★. 60× realtime CPU, 500 MB VRAM. Interspeech 2026. | **Apache-2.0** — VERIFIED, `raw.githubusercontent.com/ysharma3501/LavaSR/main/LICENSE` → HTTP 200, 11 357 B | **0** | **Best single answer to "make TTS sound 48 kHz".** Restores the band XTTS does not generate. |
| **3** | **UniverSR** — `woongzip1/UniverSR`, ICASSP 2026 | **Unified** audio super-resolution across **speech, music AND sound effects**, 8/12/16/24 kHz → 48 kHz, flow matching in the complex STFT, no vocoder. Explicit recipe for narrow content: *"If your audio is already at 48 kHz but has limited bandwidth, set `input_sr` to the sample rate that matches the content range."* Has `universr-audio` (general) and `universr-speech` checkpoints. 61★. | **MIT** — VERIFIED, `raw.githubusercontent.com/woongzip1/UniverSR/master/LICENSE` → HTTP 200, 1 100 B | **0** | **The only one that covers music and SFX as well as voice.** Right choice if the enhancer must serve all three buses, not just the 44 voice lines. |
| **4** | **ClearerVoice-Studio** — `modelscope/ClearerVoice-Studio` | Speech denoising, separation, **speech super-resolution (bandwidth extension) to 48 kHz**, target-speaker extraction. FRCRN denoiser has been used 3 M+ times on ModelScope. Desktop GUI + CLI. | **Apache-2.0** — VERIFIED, `raw.githubusercontent.com/modelscope/ClearerVoice-Studio/main/LICENSE` → HTTP 200, 11 357 B | **0** | Heavier; speech-only. Good if denoising the TTS artefacts matters more than the band. |
| **5** | **FabFilter Pro-DS** — *already installed* | Real de-essing. Binary confirms the control set: `Frequency` ×17, `Threshold` ×9, `Split` ×8, `Stereo` ×34. | Proprietary, licensed | **0** | One of the seven missing capabilities, solved, offline, reversible. |
| **6** | **FabFilter Saturn 2** — *already installed* | Genuine saturation/harmonic generation. Binary confirms `Saturation` ×7, `Analog` ×5, `Tone` ×4. | Proprietary, licensed | **0** | Density and upper-mid bite. Not restoration; it *adds* rather than *recovers*. |
| — | Waves Clarity Vx / Clarity Vx Pro | Best-in-class neural voice isolation. | Proprietary | **$199 / $49.99 sale; no free plan** | Excluded by the zero-purchase rule. A 10-day trial is lawful and attributable. |
| — | iZotope RX 11 | Spectral De-noise, Voice De-noise, De-ess, Dialogue Isolate. | Subscription | **10-day trial, then paid** | Excluded as a permanent option; trial is a legitimate one-off. |

**Capability coverage against the owner's seven missing features.** VERIFIED absent from Halo
(§2.1), and here is what actually covers each:

| Missing capability | Covered by |
|---|---|
| Bandwidth extension / HF restoration | LavaSR **or** UniverSR **or** ClearerVoice — *all zero-cost, none installed* |
| De-ess | **Pro-DS** — installed |
| Saturation / density / perceived loudness | **INTENSITY 2** — installed |
| Presence / air / bite | **INTENSITY 2** (`BRONZE`/`CRYSTAL`) or **Saturn 2** — installed |
| Spectral denoise | ClearerVoice FRCRN, or LavaSR's UL-UNAS denoiser — *zero-cost, not installed* |
| Stereo widening | **INTENSITY 2 in Side-only mode** — installed |
| Transient smoothing | **INTENSITY 2 `SMOOTH`** — installed |
| Dynamic-range work | **Gullfoss** (stage 1) and **Pro-L 2** (stages 2/4) — installed |

> **Honest limit:** INTENSITY 2 + Pro-DS + Saturn 2 cover presence, bite, density, de-essing and
> stereo width **offline, at zero cost, today**. They do **not** restore high-frequency content that
> XTTS never generated. That single capability — true bandwidth extension — is the one thing no
> installed plugin can do, and it needs a free download. If the owner accepts one free download,
> **LavaSR (Apache-2.0) is the pick for voice; UniverSR (MIT) is the pick if music and SFX count too.**

---

## 2. Re-specified chain, stage by stage

### 2.0 What the installed set actually is — VERIFIED by directory listing

`C:\Program Files\Common Files\VST3\` — **19 bundles**, 14 FabFilter + 1 NUGEN + 3 Soundtheory +
1 Zynaptiq:

```
FabFilter\   Micro · One · Pro-C 3 · Pro-DS · Pro-G · Pro-L 2 · Pro-MB · Pro-Q 4
             Pro-R 2 · Saturn 2 · Simplon · Timeless 3 · Twin 3 · Volcano 3
NUGEN Audio\ NUGEN Halo Upmix 64bit.vst3
Soundtheory\ Gullfoss.vst3 · Gullfoss Live.vst3 · Gullfoss Master.vst3
Zynaptiq\    INTENSITY 2 VST3.vst3
```

**No Waves. No iZotope. No Steinberg. No other host but REAPER** (`C:\Program Files\REAPER (x64)\reaper.exe`,
running, PID 87104).

**REAPER's own bundled FX — 22 free plugins already on disk** in
`C:\Program Files\REAPER (x64)\Plugins\FX\`, including the three that matter here:
`reasurround.dll`, `reasurround2.dll`, `reavoice.dll`, plus `reaeq / reacomp / realimit / reapitch /
readelay / reaverbate / reagate / reainsert / reaxcomp / reaverb / reacast / reaninjam / reatune /
reasamplomatic / reastream / reacontrolmidi / reasyndr / reafir`.

### 2.1 VERIFIED — Halo Upmix has no enhancer, and the "neural" string is a red herring

`NUGEN Halo Upmix 64bit.vst3` is a **single 9 085 KB file** — no companion extension DLL. Binary
string census (ASCII + UTF-16 over the whole bundle):

| Term | Hits | Reading |
|---|---|---|
| `LCR` · `3.1` · `4.0` · `4.1` · `5.0` · `5.1` | 2 · 2 · 24 · 1 · 2 · 16 | **the six `Mix Type` options — 5.1 is the ceiling** |
| `Diffusion` | 7 | the only timbre control |
| `Dialog Iso` · `Aggression` | 2 · 3 | spoken-word *placement*, not tone |
| `Rear Shelf` | 1 | 12.5–18 kHz, ±10 dB, rears only |
| `7.1.4` | 8 | **speaker-layout enum labels + upmix/downmix observer pairs only** |
| `Ambisonic` | 16 | ditto (`1st`/`2nd`/`3rd Order Ambisonic`) |
| `3D Immersive` | 1 | **the gate — see below** |
| `Overheads` | 1 | preset-tree node name inside the gated extension |
| `Bandwidth` · `Excit` · `De-Esser` · `Denois` · `Transient Smooth` · `Presence` · `Stereo Wid` | **0 each** | **the enhancement section does not exist** |
| `Restore` | 1 | `RestoreDC` — a Win32 GDI call, incidental |

**The decisive string**, in full context:

> `..L...Rs..R...Lts.Rts.TL..TR..`**`Sorry, I was unable to find a valid`**`.` **`3D Immersive Extension license`**

That is the plugin's own refusal message. **7.1.4 is a paid optional extension and it is not
installed.** The `7.1.4` and `Ambisonic` strings that *are* present are the plugin's ability to
**name** layouts (used for default channel routing, for NUGEN's own hardware/CI routing
`Default Channel Routing 7.1.4`, and for the upmix/downmix level-meter observer pairs
`m_observerUpmixLM` / `m_observerDownmixLM` over `7.1.4 / 5.1.2 / 7.1.2 / 5.1.4`). Naming a layout
is not producing it.

**The trap, explicitly named.** The binary contains exactly one `Neural` hit:

> `...Switched Multi Input Fade Algo..Extended Vertical Param Range..`**`Neural Network uses FANN library (www.leenissen.dk/fann)`**`..Include Rear Surrounds...`

**VERIFIED: the only "neural network" in Halo is the 3D Immersive upmuxer's decoder — the extension
that is missing.** It is an *upmix algorithm*, not an audio restorer. Anyone reasoning "NUGEN + neural
= AI audio enhancement" has read the wrong string. There is no neural enhancement in this plugin.

**Two independent reasons the owner's 3D presets are unreachable.** (a) They live in the `Overheads`
branch of the gated extension. (b) The preset browser filters by `Mix Type`, and `7.1.4` is not a
selectable `Mix Type` on this licence, so the 5.1-and-below preset list is all that is exposed. The
owner's `Pop & Rock 2` and `Film Score 2` cannot be selected, **and** the format they exist to
produce cannot be rendered or imported.

### 2.2 The re-specified chain

Seven stages, owner order preserved, with the four verdicts. **Bold** = a change from the owner's
spec.

#### STAGE 0 — Sources (project level) — **SURVIVES, unchanged**
Every WAV in the three source groups is natively **48 kHz**, verified by WAV-header parse
(199 files across the groups below; `Audio\Rendered\` holds 8 more, §4.1):
- `Audio\Voice\*.wav` — 88 files (44 RU/EN pairs), `fmt=1, ch=1, sr=48000, bits=16`
- `Audio\Generated\*.wav` — 49 files, `ch=1, sr=48000, bits=16`
  (+ `SFX_Batch2\` 19 files 16-bit, `_master24\` 19 files `bits=24`)
- `Audio\Music\*.wav` — 12 files, `ch=2, sr=48000, bits=24`
  (+ `Audio\Music\PCM16\` the same 12 cues, `bits=16` — the engine-ready conversion)

Nothing needs resampling to enter the chain. §5 explains why the 44.1 kHz is a *render-output*
fault and not a *source* fault.

#### STAGE 1 — Gullfoss Master, Recover + Tame at 20% — **SURVIVES VERBATIM**
`Gullfoss Master.vst3` (28 620 KB) embeds its GUI as named image assets; the four controls are
VERIFIED present as button artwork:
`resources/img/recover_regular_master.png` · `recover_active_master.png` ·
`tame_regular_master.png` · `tame_active_master.png` · plus `bias_*` and `brighten_*`.

Both named controls exist on the Master variant. **20% / 20% is a legitimate setting; nothing to
change.** (Also VERIFIED: `width` ×28, `loudness` ×36.)

#### STAGE 2 — Pro-L 2, −4 dBFS TP, ×16 oversample, "Safe" — **SURVIVES VERBATIM**
`FabFilter Pro-L 2.vst3` binary: `Oversampling` ×7, `True Peak` ×9, `TruePeak` ×6, `Lookahead` ×2,
`Safe` ×6, `Style` ×32. **Oversampling, true-peak ceiling, lookahead and the "Safe" style are all
real controls on this build.** The owner's four parameters are all addressable as written. One
technical note: at ×16 the limiter's internal processing is well below the −4 dBTP target, which is
the correct pairing for a *loudness* stage where transients must survive.

#### STAGE 3 — **THE OWNER'S STAGE 3, SPLIT IN TWO** — this is the whole fix

The owner's stage 3 was two different jobs fused into one plugin instance:

> "**halo upmix** to 7.1.4 w/ Pop & Rock 2 for music preset & film score 2 for sfx/tts
> **> intensity 2 default** > fabfilter pro l2 on output …"

##### 3a. **ENHANCEMENT** — **SUBSTITUTE: Halo → INTENSITY 2**
The owner wants "detail, clarity, perceived loudness, bite — like HDR". Halo cannot do it (§2.1).
INTENSITY 2 is the plugin that is *marketed with that exact sentence* and is installed.

- **Algorithm:** `BRONZE` or `CRYSTAL` for bite/transients (near-zero latency, 64-bit available);
  `SMOOTH` if the TTS edge needs softening.
- **BIAS Amount:** low. TTS already has edge; a high BIAS on XTTS output will buzz.
- **Level Compensation:** **ON** at intensity 2. This is what keeps perceived loudness from
  becoming actual loudness, and it is the difference between "enhancement" and "just louder".
- **Saturating limiter:** available; leave **off** here because stages 2 and 4 own limiting.
- **Position:** on the **mono voice bus only**, pre-upmix. Do **not** put it on a 12-channel stem
  at this point in the chain — see 3b.
- **For the music and SFX buses, do not substitute blindly.** INTENSITY 2 is a spectral-detail
  processor; on a finished 12-channel bed it will lift the reverb tail along with the source. If
  the owner wants it on music/SFX, the right place is **on the stems, before the upmix** — which is
  exactly the owner's own instinct in the brief ("useful on stems before an upmix, or as a parallel
  character path"). **Take that option: it is correct.**

##### 3b. **UPMIX** — **IMPOSSIBLE at 7.1.4; the only reachable target is 5.1**
Two independent walls, either of which alone is fatal:

1. **Halo cannot produce 7.1.4 on this licence.** Gate string proven in §2.1.
2. **Even if it could, UE 5.8 could not import the result.** 7.1.4 is 12 channels; the engine's
   ceiling is 8. §4.

**What to do instead — and note this needs no new plugin:**

| Option | Mechanism | Channels out | VERIFIED? |
|---|---|---|---|
| **A (recommended)** | **Let Halo upmix to 5.1, then fold 5.1 → 7.1 with a proper matrix.** REAPER ships **`reasurround.dll` / `reasurround2.dll`**, free and on disk. Its binary contains a full layout table VERIFIED to include **`7.1.4 surround`**, **`7.1.4 ITU`**, `7.1 surround SMPTE`, `7.1.2 surround`, `5.1.4 (9.1) Auro`, `5.1.6 (11.1) Auro`, `7.1.6 (13.1) Auro`, `9.1.4 surround`, `Quadraphonic SMPTE`. | 6 → **8** | Layout table VERIFIED. ReaSurround is downmix-first; its *upmix* from stereo is limited — see the caveat below. |
| **B** | Halo → 5.1, then **REAPER's own channel-mode matrix** on the track to place Ls/Rs with explicit sends. Zero plugins. | 6 → **8** | Available; the project already has a 12-channel fold-bus topology. |
| **C** | Drop 7.1 entirely. Mono/stereo in, **8-channel 7.1 out** via a hand-built matrix. | 2 → **8** | Simplest, and the only option that needs no third-party upmixer at all. |

> **Honest caveat on ReaSurround (INFERRED, not verified):** the presence of the `7.1.4` layout
> strings proves ReaSurround can *address* 7.1.4 as a layout. It does **not** by itself prove ReaSurround
> is a good *upmixer* — ReaSurround is fundamentally a downmixer with a matrix editor, and its
> stereo→5.1 upmix is of limited quality. **The safe reading: use ReaSurround for the 5.1→7.1
> FOLD (which it is genuinely good at), and let Halo do the stereo→5.1 upmix (which it is genuinely
> good at).** That split is the recommendation. Option C is the fallback if the owner rejects Halo
> entirely.

**Preset verdict:** the owner's `Pop & Rock 2` (music) and `Film Score 2` (SFX/TTS) are
**IMPOSSIBLE — unreachable.** Substitute: pick from the **30 five-point-one presets** this build
exposes, choosing a *music* preset for the music bus and an *effects* preset for the SFX/TTS bus.
The two-bus preset split survives; the named presets do not.

#### STAGE 4 — Pro-L 2 on output, −4 dBFS TP, ×4 oversample, "Safe" — **SURVIVES VERBATIM**
Same plugin, same four verified features as stage 2. ×4 rather than ×16 is correct on a print bus
where the render is 16-bit: ×4 already places the true-peak ceiling well below 16-bit quantisation
error. Do not add a second limiter — stage 2 already limited; this is the print safety net.

#### STAGE 5 — Delivery — **IMPOSSIBLE as written (7.1.4), and the replacement already exists**
See §4. The owner does not need to render anything new to unblock the game.

#### STAGE 6 — "gentle & musical" (×2) — **SURVIVES as intent, UNMEASURABLE as written**
This phrase appears after both Pro-L 2 stages and after INTENSITY 2. It is an **aesthetic
instruction with no parameter behind it**, and "gentle" and "musical" pull in opposite directions
(gentle = less; musical = more). Un-actionable as written, and it is the one thing in the whole
chain that cannot be verified by any measurement.

**Substitute — a checkable version, proposed not imposed:**

| Where | Replace "gentle & musical" with |
|---|---|
| After Pro-L 2 (both stages) | **Gain-reduction ceiling of 1.0 dB on `Safe`** — this *is* what "gentle" means in Pro-L 2 terms, and it is a number the plugin enforces and the render log can prove. |
| After INTENSITY 2 | **BIAS Amount ≤ 15% and Level Compensation ON** — the "musical" half, also numeric. |
| Track it | A per-render read of **TP ≤ −4.0 dBTP and GR ≤ 1.0 dB**. The existing measurement harness (`_staging\audio\measurements_rendered.json`) already reports `tp_db` and `worst_tp_dbfs` per channel, so this is checkable on the next render with no new tooling. |

### 2.3 Does INTENSITY 2 belong in the chain? — the direct answer

**Yes, and it is the linchpin.** Three reasons, in order of weight:

1. **It is the only installed plugin whose advertised function is the owner's stated goal.** Detail,
   clarity, perceived loudness, bite. The owner's "like HDR but for music" is Zynaptiq's sentence
   about this plugin (§1.1).
2. **It is the only installed plugin that can process 12 channels.** 16-channel support is
   advertised and this is the documented role in the brief: *"useful on stems before an upmix."*
   No other installed plugin touches a 12-channel bus.
3. **It resolves the contradiction in the owner's own spec.** They wrote `intensity 2 default`
   *into* stage 3, which only makes sense if INTENSITY 2 is doing stage-3 work. They were right and
   then second-guessed it.

**It is not a Halo module and was never one.** Both are third-party plugins from different vendors
(NUGEN Audio vs Zynaptiq), different architectures, different jobs: NUGEN does **placement**,
Zynaptiq does **enhancement**. The owner's clarification is correct and is honoured above: stage 3a
is INTENSITY 2, stage 3b is Halo, and they are separate plugin instances with separate jobs.

**One guard-rail, because it is easy to get wrong:** INTENSITY 2's Side-only mode is the *stereo
widen* the owner wanted. On a **mono** voice bus there is no Side signal, so Side-only is a no-op
there. Run the master instance on the mono bus, and only reach for Side-only on stereo material.

---

## 3. The hard engine constraint — do not promise 7.1.4

### 3.1 VERIFIED — 8 channels, 16-bit, 48 kHz. Three of those are ceilings, not preferences.

| Limit | Evidence | Consequence |
|---|---|---|
| **≤ 8 channels per `SoundWave`** | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` — `SPEAKER_Count = 8`, and the enum has **no height speaker member at all** | 7.1.4 (12 ch) is unreachable **in principle**. Not "hard" — *impossible*. |
| **Multichannel must be exactly 8** | `SoundWave.cpp:1822-1823` — `check(ChannelOffsets.Num() == SPEAKER_Count);` — an **exact equality**, not a `>=` | 6-channel (5.1) does **not** import as multichannel `USoundWave` at all |
| **16-bit only** | `SoundWave.cpp:1812-1817` — `if (Bits != 16) return false;` | 24-bit is rejected. Mix in 24, **export in 16** |
| **8 is also the mixer output ceiling** | `Engine/Source/Runtime/AudioMixerCore/Public/AudioMixer.h:70` — `#define AUDIO_MIXER_MAX_OUTPUT_CHANNELS 8 // Max number of speakers/channels supported (7.1)`, consumed at `AudioMixerWasapiRenderStream.cpp:77` as `FMath::Min(MixFormat->nChannels, AUDIO_MIXER_MAX_OUTPUT_CHANNELS)` | even a hypothetical 12-ch asset could not be *played* |
| **The OS picks the output layout** | `AudioMixerWasapiRenderStream.cpp:69-70` — `GetMixFormat()` is the OS telling UE the layout | 7.1 output requires a 7.1-configured Windows device. No cvar, no ini key. |

**What the engine accepts, stated exactly:** **mono (1), stereo (2), or 8-channel 7.1 — at 48 kHz,
16-bit.** Note the consequence for the fold set: the **5.1 fold is not importable as multichannel**.
It is an archive and a review file, not a delivery asset.

> Source note: these are transcribed from the UE 5.8.3 install as recorded in
> `Research/audio_integration_gap_2026-09-27.md:19,43,46,303,878-879` and
> `docs/topic/audio-and-music.md:29-38`. **UNVERIFIED BY ME:** the engine is not installed on this
> machine (`C:\Program Files\Epic Games\` contains only `FallGuys`), so I could not re-open
> `AudioSpeakers.h` to re-read `SPEAKER_Count = 8` myself. The channel-count claim is *independently
> corroborated* by the on-disk asset set (§4.1), which is the part that matters for a delivery
> decision.

### 3.2 What this means for the spec, in one line

**The game will never play a 7.1.4 file. Render 7.1.4 as an ARCHIVE, and deliver 8-channel 7.1.**
A 7.1.4 master in the repo is documentation and a re-mix source; it is not a game asset. The
owner's "7.1.4 wavs to engine" stage is not merely suboptimal — it is unimplementable, and it was
unimplementable **twice over** (Halo's licence, then the engine's enum).

---

## 4. Delivery options, with channel counts

### 4.1 What is already on disk — VERIFIED by WAV-header parse of every file

`E:\GNight\Audio\Rendered\` — **8 WAVs, all 48 kHz, all 180.00 s exactly** (8 640 000 frames):

| File | Ch | SR | Bits | MB | Importable? |
|---|---|---|---|---|---|
| `gn_fold_7_1_MASTER_48k_16bit_UEimport.wav` | **8** | 48000 | 16 | 131.8 | **YES — this is the 7.1 asset** |
| `gn_fold_7_1_MASTER_render.wav` | **8** | 48000 | 24 | 197.8 | no — 24-bit |
| `gn_fold_5_1_SPEAKER_16bit.wav` | **6** | 48000 | 16 | 98.9 | **no — 6 ≠ 8** |
| `gn_fold_2_0_SPEAKER_16bit.wav` | **2** | 48000 | 16 | 33.0 | yes (stereo) |
| `gn_fold_BINAURAL_16bit.wav` | **2** | 48000 | 16 | 33.0 | yes (stereo) |
| `EVIDENCE_inREAPER_2.0_foldbus_render_MATRIX_NOT_APPLIED.wav` | 2 | 48000 | 24 | 49.4 | no — 24-bit |
| `EVIDENCE_inREAPER_5.1_foldbus_render_LEGS_7_8_DROPPED.wav` | 6 | 48000 | 24 | 148.3 | no |
| `EVIDENCE_inREAPER_binaural_foldbus_render_MATRIX_NOT_APPLIED.wav` | 2 | 48000 | 24 | 49.4 | no — 24-bit |

**The 7.1 UE-import asset already exists, already lands exactly on the 8-channel cap, already is
48 kHz / 16-bit.** The owner's delivery stage needs **no new render at all** to unblock the game.
The `.rpp` projects also already carry a 12-channel topology (`RENDER_FMT 0 12 …` in 7 of 11
projects) — the 12-channel *render* side of the pipeline is built and working; it is only the
*import* side that is capped.

**Also worth knowing:** the measurement harness already proves the -4 dBTP target is being hit on
the 2.0 fold — `measurements_rendered.json` reports `worst_tp_db = −4.0778`, `total_clip = 0`,
`n_over_minus4 = 0`. The owner's −4 dBFS TP limit is **already met and measurable**. Stage 4 does
not need retuning; it needs re-rendering at 48 kHz (§5).

### 4.2 The delivery options

| # | Option | Channels | SR / depth | Role | Cost |
|---|---|---|---|---|---|
| **1 (recommended)** | **`gn_fold_7_1_MASTER_48k_16bit_UEimport.wav`** — exists, verified | **8** | 48 kHz / 16 | **The runtime spatial asset.** Carries the full 7.1 bed. | **0 — already made** |
| **2** | `gn_fold_2_0_SPEAKER_16bit.wav` — exists, verified | **2** | 48 kHz / 16 | **Runtime fallback** for stereo hardware. The OS may hand UE a 2-channel device (§3.1), so this is not optional in practice. | 0 — already made |
| **3** | `gn_fold_BINAURAL_16bit.wav` — exists, verified | **2** | 48 kHz / 16 | **Runtime headphone path**, if the owner wants binaural rather than a plain downmix. | 0 — already made |
| **4** | A 12-channel **archive** master at 48 kHz / 24-bit | **12** | 48 kHz / 24 | **Re-mix source only.** Keeps the 7.1.4 intent alive for re-derivations without ever entering `Content/`. 24-bit is correct for an archive. | 0 — one render |
| **5** | Per-cue mono/stereo delivery instead of a bed | **1** or **2** | 48 kHz / 16 | **The pattern the codebase already uses for voice** — `GNVoiceSubsystem` streams from disk and never imports (`GNVoiceSubsystem.cpp:25`, per `docs/topic/audio-and-music.md:265` and `Research/rt_audio_3d_ue58_2026-09-27.md:471`, which notes this *"sidesteps the whole 8-ch/16-bit import cap"*). Extending it to SFX and music buys 48-channel freedom and costs nothing. | 0 |
| — | ~~7.1.4 (12 ch) to the engine~~ | 12 | — | **IMPOSSIBLE.** `SPEAKER_Count = 8`. Also impossible to produce on this Halo licence. | — |
| — | ~~5.1 (6 ch) to the engine~~ | 6 | — | **IMPOSSIBLE** as multichannel — `check(ChannelOffsets.Num() == SPEAKER_Count)` is exact equality. Archive only. | — |

**The minimum honest delivery set is options 1 + 2 (+ 3): an 8-channel 7.1 runtime asset and a
2-channel fallback. Both already exist. Nothing in this list requires a purchase, a download, or a
new plugin.**

---

## 5. The 48 kHz pipeline

### 5.1 The fault is in the render OUTPUT setting, not in the sources — VERIFIED

**All sources are natively 48 kHz.** WAV-header parse across all three asset groups:
`Audio\Voice` (88 files, mono), `Audio\Generated` (49 + 19 + 19, mono), `Audio\Music` (12 + 12,
stereo) — **every single one reports `sr=48000`.**

**Every REAPER project is 48 kHz.** All **11** `.rpp` files in `Audio\REAPER\` carry
`SAMPLERATE 48000`. There is no 44.1 kHz project.

**So 44.1 kHz enters at exactly one place: the render output field.** Comparing the render-format
line across all 11 projects isolates it precisely:

| Project | `SAMPLERATE` | `RENDER_FMT` | Meaning |
|---|---|---|---|
| `gn_chain_music_poprock2_2026-09-28.rpp` | **48000** | `0 12 `**`44100`** | ⬅ **pinned to 44.1** |
| `gn_chain_sfx_filmscore2_2026-09-28.rpp` | **48000** | `0 12 `**`44100`** | ⬅ **pinned to 44.1** |
| `gn_master_chain_2026-09-28.rpp` | 48000 | `0 12 0` | `0` = follow project → 48 kHz ✓ |
| `gn_mix_7_1_4.rpp` | 48000 | `0 12 0` | ✓ |
| `gn_mix_folddown_2026-09-27.rpp` | 48000 | `0 8 0` | ✓ |
| `_a5_minimal_12ch` · `_probe_12ch` · `_probe_discovery` · `_probe_sr1` · `_route_test` · `_route_test2` (6 files) | 48000 | `0 {12,12,2,12,12,12} 0` | ✓ |

`RENDER_FMT` is `<flag> <channels> <sampleRate>`, and a `sampleRate` of **`0` means "use the
project's"**. **9 of 11 projects defer to the project (48 kHz). The 2 most recently touched chain
projects hard-code `44100`.** Those two are the ones producing 44.1 kHz output.

**The empirical proof that the app-level setting is the one that wins** — already recorded, and it
is a *load-time reversion*, not a guess:

> `Research/reaper_halo_resolution_2026-09-28.md:251-255` — *"The project is `SAMPLERATE 48000`,
> but renders come out **44 100 Hz**. I edited the project to `RENDER_FMT 0 12 48000`; REAPER
> **reverted it to `44100` on load**, and also reverted `RENDER_FILE`. Conclusion: REAPER's
> **app-level 'last render settings' override** the project's."*

**The mechanism (INFERRED from `reaper.ini`, consistent with the observation).** REAPER remembers
the last-used render format app-side and re-asserts it over the project file on load. The
user-level `C:\Users\Ignat\AppData\Roaming\REAPER\reaper.ini` holds sibling device-rate keys that
show the same "48 everywhere except two legacy paths" pattern:

```
ks_srate=48000        wasapi_srate=48000     asio_srate=48000    asio_srate_use=1
waveout_srate=44100   dsound_srate=44100     dummy_srate=44100
last_render_path   = C:\Users\Ignat\AppData\Local\Temp\opencode
last_render_path2  = E:\GNight\_staging\audio
last_render_path3  = E:\GNight\Audio\Rendered
last_render_path4  = E:\GNight\Audio\REAPER\_verify_tp
last_render_path5  = E:\GNight\Audio\REAPER\_renders
```

`wasapi_srate` and `ks_srate` (the two paths the mixer actually uses) are **48000**. Only the
legacy `waveout` / `dsound` / `dummy` paths still read 44100, and `render_closewhendone=4` plus the
`last_render_path*` block confirm a **recent headless render session** was driven through this ini.
I mark the exact key that carries the render rate as **UNVERIFIED** — it is not literally named
`render_srate` in this ini — but the **behaviour is verified by the reversion experiment**, and the
behaviour is what the fix must target.

### 5.2 Where the correction must happen — **the app, not the project**

**Fix it in REAPER's render preference / the Render dialog's sample-rate field. Do not fix it in
the `.rpp`.** Reason, from the evidence above: writing `48000` into `RENDER_FMT` is **reverted on
load** (`reaper_halo_resolution_2026-09-28.md:254-255`). A project-file fix does not survive contact
with the app. Only an app-level change persists.

Concretely, the correction belongs in whichever of these REAPER uses to remember the render format —
**try the Render dialog first, because that is where the reversion originates:**

1. **Options → Render…** → set **Sample rate = 48000** → also set the **Channels** field
   (12 for the archive master, 8 for the 7.1 delivery, 2 for the fold) → Save. This is the highest-
   confidence location: it is the dialog whose values are being re-asserted over the project.
2. If the dialog does not stick, **Options → Preferences → Audio → Rendering** → **Sample rate for
   render = 48000**.
3. **Then** confirm the project follows: every `.rpp` should read `RENDER_FMT 0 <nch> 0`
   (the trailing `0` = defer to project), matching the 10 projects that already do.

**Do not resample anything.** 44 100 ↔ 48 000 is a ratio of **147/160** — not an integer, not a
power of two, not a clean fraction. Resampling between them is lossy and phase-hostile, and
`RENDER_RESAMPLE 3 0 0` in the chain projects means a resampler is in the path. Since **every
source is already 48 kHz**, the correct action is to **fix the setting and re-render at native
rate — never to resample the output.** Any 44.1 kHz artefact already produced by those two chain
projects is suspect and should be discarded and re-rendered, not converted.

### 5.3 Recommended 48 kHz pipeline, end to end

```
SOURCES (all VERIFIED 48 kHz, nothing to convert)
  Voice   Audio\Voice\*.wav          88 files  mono   48 kHz  16-bit   (44 RU/EN pairs)
  SFX     Audio\Generated\*.wav      49 files  mono   48 kHz  16-bit
          ...\SFX_Batch2\            19 files  mono   48 kHz  16-bit
          ...\SFX_Batch2\_master24\  19 files  mono   48 kHz  24-bit   (24-bit masters)
  Music   Audio\Music\*.wav          12 files  stereo 48 kHz  24-bit   (masters)
          Audio\Music\PCM16\         12 files  stereo 48 kHz  16-bit   (engine-ready)

  → project rate: 48000 in all 11 .rpp  (VERIFIED, correct, do not touch)

STAGE 0  project-level upmix            — no plugin, track routing
STAGE 1  Gullfoss Master  Recover 20% / Tame 20%      SURVIVES
STAGE 3a VOICE ONLY  INTENSITY 2  BRONZE · BIAS ≤15% · LEVEL COMP ON
                                                      SUBSTITUTE for Halo-as-enhancer
STAGE 3b Halo Upmix  →  5.1  (Mix Type: 5.1 — the ceiling)
                  [Pop&Rock 2 / Film Score 2  IMPOSSIBLE — gated]
STAGE 3c ReaSurround / REAPER matrix  5.1 → 7.1       SUBSTITUTE for Halo-to-7.1.4
STAGE 4  Pro-L 2   TP −4.0 dBFS · ×4 · Safe · GR ≤ 1.0 dB   SURVIVES

RENDER  ← ⚠ FIX THE APP-LEVEL RENDER SAMPLE RATE TO 48000 FIRST. §5.2
  archive   12 ch  48 kHz  24-bit   (re-mix source only, never imported)
  DELIVER   8 ch   48 kHz  16-bit   gn_fold_7_1_MASTER_48k_16bit_UEimport.wav  ← ALREADY EXISTS
  fallback  2 ch   48 kHz  16-bit   gn_fold_2_0_SPEAKER_16bit.wav            ← ALREADY EXISTS
  archive   2 ch   48 kHz  16-bit   gn_fold_BINAURAL_16bit.wav                ← ALREADY EXISTS
  (6 ch 5.1 = archive only; 6 ≠ SPEAKER_Count)
```

---

## 6. VERIFIED / INFERRED ledger

**VERIFIED by me, in this session, on this machine:**

1. VST3 inventory: 19 bundles — 14 FabFilter, 1 NUGEN Halo Upmix, 3 Soundtheory Gullfoss, 1
   Zynaptiq INTENSITY 2. No Waves, no iZotope, no Steinberg.
2. `NUGEN Halo Upmix 64bit.vst3` = one 9 085 KB file, no extension DLL.
3. Halo binary contains **`Sorry, I was unable to find a valid 3D Immersive Extension license`**.
4. Halo binary `Mix Type` labels: LCR, 3.1, 4.0, 4.1, 5.0, 5.1 — **5.1 is the ceiling**.
5. Halo binary: **0 hits** each for `Bandwidth`, `Excit`, `De-Esser`, `Denois`,
   `Transient Smooth`, `Presence`, `Stereo Wid`. `Restore` ×1 = Win32 `RestoreDC`, incidental.
6. Halo's only `Neural` hit is `Neural Network uses FANN library (www.leenissen.dk/fann)` — the
   **missing extension's upmixer**, not an enhancer.
7. Gullfoss Master embeds `recover_*` and `tame_*` GUI artwork → both controls present.
8. Pro-L 2 binary has `Oversampling`, `True Peak`, `TruePeak`, `Lookahead`, `Safe`, `Style`.
9. `reasurround2.dll` layout table includes `7.1.4 surround`, `7.1.4 ITU`, `9.1.4 surround`,
   Auro 5.1.4 / 7.1.6.
10. Zynaptiq's own page: *"Conceptually similar to what HDR does for photography, INTENSITY 2…"*
11. Clarity Vx is a **Waves** product ($199 MSRP / $49.99 sale / €28, perpetual, VST3), **not
    Steinberg**, and has no free plan. Not installed.
12. Licence fetches through the proxy, all HTTP 200:
    LavaSR = **Apache-2.0** (11 357 B) · ClearerVoice-Studio = **Apache-2.0** (11 357 B) ·
    UniverSR = **MIT** (1 100 B, `master` branch — `main` 404s).
13. All **11** `.rpp` files in `Audio\REAPER\`: `SAMPLERATE 48000`. **9** have `RENDER_FMT 0 <nch> 0`
    (defer to project); the **2** newest chain projects have `RENDER_FMT 0 12 44100` (pinned).
14. Every source WAV in `Audio\Voice`, `Audio\Generated`, `Audio\Music` is `sr=48000`.
15. `Audio\Rendered\` — 8 WAVs, all 48 kHz, all 180.00 s; the 7.1 delivery is **8 ch / 16-bit**;
    the 5.1 fold is 6 ch and therefore **not importable as multichannel**.
16. `measurements_rendered.json`: `worst_tp_db = −4.0778`, `total_clip = 0`, `n_over_minus4 = 0`.
17. REAPER is at `C:\Program Files\REAPER (x64)`, running (PID 87104), with 22 bundled FX in
    `Plugins\FX\`.
18. `reaper.ini`: `ks_srate=48000`, `wasapi_srate=48000`, `asio_srate=48000`;
    `waveout/dsound/dummy_srate=44100`; `last_render_path`…`5` present.

**INFERRED (reasoned, not measured) — flagged as such:**

- **ReaSurround as a good 5.1→7.1 folder.** Its `7.1.4` layout strings prove it can *address* the
  layout. They do not prove it upmixes well — ReaSurround is downmix-first. The *recommendation*
  is the conservative split (Halo upmixes to 5.1, ReaSurround folds to 7.1), not a claim that
  ReaSurround is a good upmixer.
- **The exact `reaper.ini` key carrying the render rate.** No literal `render_srate` key exists in
  the ini. The *behaviour* is verified by the reversion experiment; the key is not.
- **That the owner read the HDR phrase from Zynaptiq rather than from a review.** The wording match
  is exact and the timing fits (INTENSITY 2 shipped 2025-05), but I have no document trail for how
  the owner arrived at the phrase. The conclusion does not depend on this: either way the installed
  plugin that fills the enhancer role is INTENSITY 2.
- **Engine source lines not re-read here.** The UE 5.8.3 install is absent from this machine
  (`C:\Program Files\Epic Games\` holds only `FallGuys`), so `AudioSpeakers.h` and `SoundWave.cpp`
  are cited from the project's own verified research, not re-opened by me. The **8-channel,
  16-bit, 48 kHz** conclusion is independently corroborated by the on-disk asset set (item 15),
  which is the part a delivery decision rests on.

**NOT DONE, deliberately:** nothing installed; no REAPER project, `.rpp`, C++ source, `Config/`
file, or `Content/` asset modified; the Unreal editor, MCP `:8000`, UBT and `Config/` not touched
— another agent owns the editor lane.

---

## 7. What the owner must decide — one line

> **Accept that 7.1.4 is archive-only (Halo's licence caps it at 5.1, the engine caps import at 8
> channels) and deliver the 8-channel 7.1 asset that already exists — and say whether INTENSITY 2
> is authorised to do the "HDR for music" enhancement job on the voice bus alone, or whether you
> will accept one free Apache-2.0 download (LavaSR for voice, UniverSR for voice + music + SFX) to
> get the one thing nothing installed can do: restore high-frequency content XTTS never generated.**

---

*Cross-references: `Research/reaper_halo_resolution_2026-09-28.md` (Halo capability + the 44.1
reversion experiment), `Research/reaper_upmix_chain_2026-09-28.md` (the 12-channel chain topology),
`Research/audio_integration_gap_2026-09-27.md` (the `SPEAKER_Count` / `SoundWave.cpp` evidence),
`docs/topic/audio-and-music.md` (the accepted-format table and the source inventory). No claim in
this report contradicts those files; where this report adds to them, it is the enhancer-stage
re-specification and the delivery channel counts.*
