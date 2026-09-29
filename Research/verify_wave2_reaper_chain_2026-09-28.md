# Wave 2 — Lane W4: audio-chain verification + Halo routing decision

**2026-09-28 · web-research lane · writes only this file.** Every verdict rests on a page fetched at
HTTP 200 and read in full; snippets were used only to locate pages. Vendor PDFs (`nugenaudio.com/files/manuals/*`,
`soundtheory.com/static/*`, `reaper.fm/userguide/*`, GANG IESD) returned **raw binary** through every
fetcher here — text from those is **[MIRROR-CORR]**, cited and corroborated against three independent
copies of the same vendor document. All else is **[PRIMARY]**.

---

## C17 — the applied chain and its parameter values

**PARTIALLY CONFIRMED.** Chain order right (index 2, pre-upmix, is correct). **Four INTENSITY 2
parameter names do not exist, and Gullfoss is attributed to the wrong company.**

**Gullfoss is SOUNDTHEORY, not Musical Fidelity — DISPROVED.** `musicalfidelity.com/product/gullfoss/` returns **404** (fetched); Musical Fidelity is hi-fi hardware with no such plug-in. **There is no "Gullfoss Master."** One plug-in, no such preset. Real controls: **RECOVER, TAME, BIAS, BRIGHTEN, BOOST**, plus global output **GAIN** and sidechain input. **BOOST = −50…+50 dB** (*"The range of this parameter is between -50dB and +50dB."* — dB, not normalised 0–1). Other ranges `UNVERIFIED`. **Blocker:** multichannel support is unknown; it is described as a stereo master-bus tool and the 12-leg MUSIC master needs multi. Check before applying.

**INTENSITY 2 — three named parameters do not exist** (`zynaptiq.com/intensity/intensity-in-depth/`,
`/intensity/intensity-overview/` [PRIMARY]):

| Claimed | Verdict | Correct name |
|---|---|---|
| `INTENSITY 0.25` | ✅ real | **INTENSITY** (trackball) |
| `BIAS 0.625` | ✅ real | **BIAS** (trackball) |
| `AGC 1.0` | ❌ **DOES NOT EXIST** | **LEVEL COMPENSATION** — an on/off switch, not an amount (*"Switch LEVEL COMPENSATION off."*) |
| `SATURATE 1.0` | ⚠️ real, misread | **SATURATE** bypasses a soft-knee output limiter; not a 0–1 amount, and **on is not the default** |
| `MIX 1.0` | ❌ **DOES NOT EXIST** | **M/S processing** — 3-way mode (stereo / Mid only / Side only) |
| `OUTPUT GAIN 0 dB` | ❌ **DOES NOT EXIST** | no output trim; level is the next Pro-L 2's job |

`SATURATE 1.0` + preset `Default` is a **mixed state, not factory values** — the vendor lists *"Activate the saturation"* among things you do *"in some cases"*. Preset `Default`: `UNVERIFIED` (vendor documents **22 BIAS CURVE presets** via a Visual Menu, not plugin presets). INTENSITY/BIAS ranges `UNVERIFIED`. Algorithms: **SMOOTH / CRYSTAL / BRONZE** (v1 renamed SMOOTH); which is set `UNVERIFIED`.

**Pro-L 2 ✅** — Gain, Style, Lookahead, Attack, Release, Transient/Release link, Oversampling (≤32×), True Peak Limiting, Output Level, Dither + 3 noise shapes, plus Filter DC Offset / Side Chain Triggering / Unity Gain / Audition Limiting. Vendor standard table: *"EBU R128 or ATSC A/85 require … -1.0 dBTP and -2.0 dBTP respectively, just like popular streaming services as Spotify and Youtube (-1.0 dBTP)."* → `fabfilter.com/help/pro-l/using/outputoptions` [PRIMARY]

**Halo Upmix ✅** — Mix type · Surround Scope · Input routing (LCR, Quad, 5.0, 5.1, 7.0, 7.1) · Routing · Output Options (Source/Upmix/Downmix) · Centre Divergence Arc · **Exact** mode · dialog extraction · LF dispersal · per-channel mute/solo. → `nugenaudio.com/haloupmix/` [PRIMARY]

## C18 — INTENSITY 2 = "HDR for sound"; Halo = upmix only

**CONFIRMED — both halves, verbatim.** INTENSITY 2 is a separate Zynaptiq product (own page, own manual, USD 149):

> *"Conceptually similar to what **HDR** does for photography, **INTENSITY 2** brings out a sound's
> inherent **detail**, increases **perceived loudness**, and adds clarity and bite - and is operated
> using essentially a single control."* — `zynaptiq.com/intensity/` [PRIMARY]

Halo's own tagline is *"**Stereo to 5.1, 7.1 and 3D upmixer**"*; its whole feature list is upmix/downmix/centre-management/spatial-analysis. **No detail, loudness, bite or transient enhancement section exists** (`nugenaudio.com/haloupmix/` [PRIMARY]). **Nuance:** Halo *does* have neural dialog extraction and LF energy dispersal — but both are **upmix-management** (they decide *where* energy lands), not enhancement. The two sit on different axes: INTENSITY 2 shapes *how it sounds*, Halo decides *which speaker it lands in*.

## C19 — Halo licence and the 7.1.4 question

**PARTIALLY CONFIRMED.** "Halo cannot produce true 7.1.4" ✅. "The licence is 5.1-only" ❌ — wrong mechanism.

**Correct:** base Halo Upmix tops out at 7.1 (*"LCR, 3.1, 4.0, 4.1, 5.0, 5.1, 6.0, 6.1, 7.0 & 7.1"*), and the height formats are explicitly gated: *"Upmix to Dolby Atmos compatible 7.1.2 and 7.1.4 (**3D Immersive Extension required**)."* (`nugenaudio.com/haloupmix/` [PRIMARY]) **Wrong mechanism:** NUGEN does not license by channel count — FAQ: *"We offer **fully functioning** 15-day time limited demos"*; *"two licensing methods: iLok and challenge response."* No channel restriction stated (`nugenaudio.com/frequently-asked-questions/?faqSection=licensing` [PRIMARY]). **Correct statement: base Halo Upmix ($499) = 7.1 max; 7.1.4 requires the separately-purchased 3D Immersive Audio Extension.** Whether *this* install has it is local → `UNVERIFIED`, **W8 owns it.** Halo Vision and Halo Downmix are different products; neither reaches 7.1.4.
**Zero-cost 7.1.4 path: NONE → must be excluded** (demo time-limited, 3D extension paid, purchases forbidden — `AGENTS.md` §2.6). Second independent blocker: `SPEAKER_Count = 8`, no height speakers; 7.1.4 needs 12 legs — matching `AGENTS.md` §4, *"7.1.4 is **impossible**, not 'unconfigured'."*

## C20 — is the render reproducible?

**CONCLUSION CORRECT, STATED CAUSE MISATTRIBUTED.** The measurement names the cause: two exact checks — 20·log₁₀(1/32768) = **−90.31 dBFS** (precisely 1 LSB at 16-bit) and 1,939,672 / 1.14×10⁹ = **0.170 %** (matches). A **1-LSB max error at 0.17 % of samples is the textbook signature of dither/truncation, not an unstable chain**; a genuinely adaptive stage does not confine its divergence to exactly one quantisation step.
**Not verified:** no vendor doc states REAPER renders are non-deterministic, and I found no such statement; the official guide is **binary** → that half is `UNVERIFIED`, not asserted. **Verified:** REAPER's render dialog exposes dither + noise shaping as render-config options — on Cockos's own forum: *"If you activate 'Noise shape master' in the REAPER render dialog, the dither noise will be noise shaped, very similar to the POW-r curves."* (`forums.cockos.com/showthread.php?t=274195` [PRIMARY]) Dither is PRNG-driven by definition, so two renders of identical material differ. **That fully explains the signature and is simpler than "adaptive stages." → Keep "regenerate by explicit conversion, never re-render", but re-justify it as dither.**
**Settings that would make renders reproducible — test, don't assume:** `File ▸ Render… ▸ [Resample/Dither]` → **Dither OFF**, **noise shape None/flat**, **sample rate = source rate, SRC off**, identical bit depth. Render the same selection twice, compare SHA-256. Match → the 16-bit tier is re-renderable and C20's rule relaxes. Still differ → divergence is inside the plugin chain and explicit conversion stands. **W8 runs this.** Field *names* are forum-sourced; labels `UNVERIFIED`.

## C21 — depth, true peak, and the delivery target

**MOSTLY CONFIRMED.** Measurement right. **The "16-bit undithered master" recommendation is WRONG — strike it.**
**Depth is a render-config property ✅** (in substance): FabFilter's dithering exists purely to truncate cleanly on bit reduction, which only makes sense if depth is chosen at export. REAPER's UI wording `UNVERIFIED` (guide binary). **True-peak method ✅ and correctly applied.** ITU-R BS.1770 requires ≥4× oversampling: *"True peak measurement calls for the audio signal to be oversampled by at least 4x so that it approximates the true peak level following D/A conversion"* — AES TD1004 [MIRROR-CORR]. So the numbers are a clean bill of health: **MUSIC −6.67 / SFX_B1 −9.00 / SFX_B2 −8.58 dBTP, 0 samples at full scale** — every group clears −1 dBTP by 5.7–8.0 dB, nothing clips. The "−4.50 dBTP source-asset ceiling" is a project number, `UNVERIFIED` externally.
**Why "16-bit undithered" is wrong:** (1) un-dithered 16-bit reduction is *truncation*, not rounding — a deterministic distortion floor, not the benign noise-shaped dither you go to 16-bit *for*; (2) at −6.67 dBTP it delivers **5.7 dB quieter than the format requires**; (3) 16-bit buys nothing to a game engine and costs 1.5× the storage of 24-bit. **Keep 24-bit masters; derive 16-bit only by explicit dithered conversion if ever actually needed.**

| Authority | Target | Source |
|---|---|---|
| **AES TD1004.1.15-10** | **≤ −16 LUFS**, not below −20 LUFS, max TP **−1.0 dBTP** | `aes.org/wp-content/uploads/2024/01/AESTD1004_1_15_10.pdf` [MIRROR-CORR] |
| **GANG IESD v.03.02** (Sony/Nintendo/Microsoft) | **−24 LUFS console**, **−16 LUFS portable**, ±2 LU | `audiogang.org/wp-content/uploads/2015/04/IESD-Mix-Ref-Levels-v03.02.pdf` [MIRROR-CORR] |
| **Netflix** (Music & Effects) | TP **must not exceed −1 dBTP**; loudness adherence n/a | `partnerhelp.netflixstudios.com/…/360050414014` [PRIMARY] |

Both primary PDFs were binary; figures confirmed via the fully-cited fetched guide
`vndev.wiki/Guide:Balancing_a_Game%27s_Loudness` §"What loudness levels should you aim for?", which
cites both by URL [PRIMARY]. **Applied here (PC/headphones): −16 LUFS integrated, ≤ −1.0 dBTP.**
−1 dBTP is a **ceiling, not a target**; the current masters are 5.7–8.0 dB conservative, which is
*right* for horror. Do not "fix" it.

---

# The owner's routing decision

> *"the non surround music\sfx\etc should go thru everything but halo (if its not upmixed by design)"*

## The rule, as a decision procedure

**A source passes through Halo Upmix if and only if that group's deliverable is a surround field the
source does not already occupy — i.e. only if Halo's actual job (promoting a mono/stereo source, or
adding a speaker layer it does not have) is being performed on it. Every other source takes the
identical chain with the Halo insert deleted.**

The owner's parenthetical already gets the crux right: the test is **design intent, not measured
channel count** — *"if it's not upmixed **by design**"*. A 12-leg file upmixed by design goes through
Halo; a 12-leg file that is 12-leg only because a mono core was duplicated across six pairs does not.

## Does Halo belong after already-multichannel material?

**No — when the source already occupies the layer being targeted, it is a double-upmix.** A judgement
call, not a technical prohibition: NUGEN's manual states *"Upmixes can also be produced from LCR,
Quad (4.0), 5.0, 5.1, 7.0 and 7.1 audio."* [MIRROR-CORR] But:
1. **Halo's value assumes a source with no locational cues to give** — *"Powerful real-time analysis
   of the original **stereo** material identifies and extracts locational cues to naturally extend the
   panorama."* [PRIMARY] On spatial material there is nothing left to extract.
2. **It overwrites placement decisions the author already made** — centre extraction pulls
   deliberately-surround energy toward C/L/R; LF dispersal re-spreads energy already correctly placed.
   Halo's own tip exposes the assumption: *"**Stereo mixes** typically have a lot of phantom centre
   (particularly modern music production)."* **A phantom centre does not exist in a natively-authored
   ambience stem.**
3. **It masks real defects** — decisive here. Halo's spatial analysis would make the SFX legs *look*
   plausible while the byte-identical L/R duplication went unfixed, turning a loud bug into a silent one.
**The one legitimate exception:** Halo genuinely does 5.1→7.1 and 7.1→7.1.2 — a documented, sold
feature. Refined test: **Halo is justified when it ADDS a speaker layer the source does not occupy**
(heights onto a 7.1 bed; surrounds onto a stereo bed). **It is unjustified when the source already
occupies the target layer** — that is re-deriving placement, not promoting it. And for the actual
deliverable — **a stereo game master** — **Halo has no job on any group.** It is a bus-level tool for
continuous beds and stems, never a per-shot renderer.

## Which side each group falls on

| Group | Measured evidence | Halo | Why |
|---|---|---|---|
| **MUSIC** | 12/12 distinct legs, L/R corr **0.905** | **NO** | Genuinely spatial — already occupies its layer. Double-upmix. |
| **SFX_B1** | L ≡ R **byte-identical**, corr **1.00000000**, 7/12 legs | **NO** | Not spatial. Mono core duplicated across pairs **upstream, not by Halo**. Halo would redistribute and **mask the real defect**. Fix upstream. |
| **SFX_B2** | identical signature | **NO** | As B1. |
| **rain bed** | loop | **NO** *(conditional)* | The only group where upmixing would be legitimate — but 7.1.4 is excluded and the deliverable is stereo. Halo is the right tool the day a 5.1/7.1 bed master becomes a stated goal. |
| **wind bed** | loop | **NO** *(conditional)* | As rain. |
| **voice** | 44 VoxCPM2 lines, **mono** | **NO** | Dialogue is centre-panned, not a bed. A centre send places it correctly at zero cost; Halo's "filling the surrounds" divergence would smear dialogue — actively wrong for horror. |
| **stingers / jumpscares** | mono one-shots | **NO** | Power is one hard, close, centred event. Fielding it destroys the effect; Halo is not a per-shot renderer. |
| **ambience** | n/a | **NO** | Natively authored multi → double-upmix. Stereo loop → Halo legitimate, same conditional as the beds. Decide by intent. |

**Net: with 7.1.4 excluded, Halo is currently in the chain of nothing.** It is a tool for a
deliverable this project does not have; keeping it on groups with no job costs processing and buys
nothing.

## The route table

**Chain A — the bed being upmixed BY DESIGN** (rain/wind/stereo ambience promoted to 5.1/7.1)
1. **Gullfoss** (stereo) — Recover/Tame/Bias/Brighten/Boost + Gain, tonal contour, before enhancement
2. **Pro-L 2 #1** (stereo) — Style/Lookahead/Attack/Release, dynamics, **not** the delivery ceiling
3. **INTENSITY 2** (stereo) — detail/perceived loudness/clarity; **M/S = stereo**, Level Comp **off**
4. **Halo Upmix** (stereo → surround) — **the only insert that creates channels**; must be *after* all
   stereo-domain processing
5. **Pro-L 2 #2** (**final legs**) — True Peak Limiting **ON**, Output Level **−1.0 dBTP**, 4×
   oversampling, dither **OFF**

**Chain B — everything else** (MUSIC, SFX_B1, SFX_B2, voice, stingers; rain/wind/ambience as delivered)
1. **Gullfoss** (2.0) — tonal contour 2. **Pro-L 2 #1** (2.0) — dynamics
3. **INTENSITY 2** (2.0) — detail / clarity / perceived loudness
4. **Pro-L 2 #2** (2.0) — True Peak Limiting **ON**, Output Level **−1.0 dBTP**, 4× oversampling, dither **OFF**

**Where the second Pro-L 2 sits: always last, before the render, and it is the true-peak /
output-ceiling stage.** It is never removed — on the final surround legs in A, on 2 legs in B. Its
dither is **off**; dither belongs to the render config (C20), not a mix-bus insert.
**INTENSITY 2 stays at index 2, pre-upmix, and does not move.** It supports 16 channels and could run
post-upmix, but is built around a stereo mid/side model (*"Optional Mid, Side or L/R processing for
**stereo instances**"*) — per-leg after an upmix would apply the detail curve independently to 12
legs, contradicting *"operated using essentially a single control"*. **One coherent enhancement, then
distribute.** The original claim's placement was right.
**Key structural fact for W8: removing Halo does not reshuffle anything — it DELETES one insert and
the second Pro-L 2 closes up as the last insert. Nothing else moves.** That is the whole of the
owner's decision as an engineering change.

## Open items (not W4's to close)

- **W8:** (1) is the 3D Immersive Extension in this Halo install? (2) render the same selection twice
  with dither off / noise shape none / no SRC, compare hashes — decides re-renderability. (3) eyeball
  the exact `[Resample/Dither]` labels; mine are forum-sourced.
- **Unblock then confirm:** does the installed **Gullfoss** support multichannel? Chain A/B step 1 is
  unusable on a 12-leg master until known.
- **Nobody:** strike "16-bit undithered master"; keep 24-bit.
- **Register (`Research/DOCS_TRUTH_AUDIT.md`):** record that **Gullfoss is Soundtheory, not Musical
  Fidelity**, and that `AGC`, `MIX`, `OUTPUT GAIN` and `Gullfoss Master` are not real parameters.
