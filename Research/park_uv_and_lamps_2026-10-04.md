# Park UV period + the 7 buried lamps + the never-imported family — 2026-10-04

**Lane:** read-only analysis + exactly one new script. No build, no editor, no test run, no
`.uasset`/`.umap` touched, no existing file modified.

**Files created (2, and only 2):**
- `E:\GNight\Research\park_uv_and_lamps_2026-10-04.md` (this file)
- `E:\GNight\_staging\build\park_uv_swap_probe.py` (new; DRY self-test run, receipt in §1.6)

**Instrument note.** Line and geometry counts come from `[System.IO.File]::ReadAllLines` /
`ReadAllText` and per-line loops. `Measure-Object -Line` and `.Matches.Count` are used nowhere.
`find_actors` is used nowhere. The two zeros in §3 are each proved against a **known-positive
control first** (§3.2). `rg` was never invoked; the editor's grep tool was used for *locating*
strings, and every count that carries a claim was re-measured with the line-reading instrument.

---

## 0. What I re-verified myself, and what I inherited

Everything below marked **[ME]** was measured in this lane from bytes on disk. Everything marked
**[CORROB]** I re-measured and got the same answer the prior report claims. Everything marked
**[UNVERIFIED]** could not be checked without the editor and is labelled as such rather than
guessed.

The prior report (`Research\park_geometry_gap_2026-10-04.md`) is **accurate**. I re-measured all
ten of its park-prop dimensions, all four wall-line constants, the 10 m UV period and the eleven
lamp positions, and every one reproduced. Its one *interpretive* claim that I do not carry forward
is §2.4's option (b), the "author a new bollard mesh" — §2 below shows it is moot.

---

# TASK 1 — The 10 m ground grid

## 1.1 The exact UV scale on `SM_Ground_Park_Geo`'s material

### The mesh carries the period, not the material

**[ME]** `_staging\geo\SM_Ground_Park_Geo.obj`, re-measured from its bytes this session:

```
verts=4225  vt=4225  faces=8192  objs=1
X=120.000  Y=120.000  Z=0.222
U min=-5.5  U max=6.5  U SPAN=12
V min=-5.5  V max=6.5  V SPAN=12
metres per UV tile (X) = 10.000000
mesh grid = 1.8750 m/quad in X (64 quads)
tile repeats across the 120 m apron = 12.0000
```

Header, verbatim:

```
# Park ground 120m, 64x64 quads, Z-up, analytic normals.
# BUGFIX: normals must undergo the SAME Y/Z swap as positions.
```

So **10.000000 m per UV tile**, exactly, and it comes from **12 UV units across 120 m of mesh**.

⛔ **`SM_Ground_Park_Geo.obj` is at `_staging\geo\`, NOT `_staging\geo\out\`.** Its two
near-identical siblings (`SM_Ground60.obj`, `SM_ParkGround.obj`, both 688 558 / 689 264 B) are in
the same directory and carry the same `o SM_Ground_Park_Geo` object name. Anyone measuring "the
park ground OBJ" from `out\` will not find it.

### ⛔ THE CORRECTION: there is no UV scale number on the material to change

`art_pass_park_probe.json:1404-1407` fixes the slot:

```json
 "mesh_slots": {
  "/Game/Art/Park/SM_Ground_Park_Geo": [
   "/Game/Art/AC_Asphalt002/M_Asphalt002.M_Asphalt002"
  ],
```

**[ME]** Name-table scan of `Content\Art\AC_Asphalt002\M_Asphalt002.uasset` (16 639 B,
2026-09-26 23:32:06). Present: `MaterialExpressionTextureCoordinate`,
`MaterialExpressionMultiply`, `MaterialExpressionConstant`, three `MaterialExpressionTextureSample`
bound to `T_Asphalt002_Color` / `_Normal` / `_Rough`.

**[ME]** Substring census over the same 16 639 B:

| string | count |
|---|---|
| `UTiling` | **0** |
| `u_tiling` | **0** |
| `VTiling` / `v_tiling` / `tiling` | **0** |
| `coordinate_index` | **0** |
| `Const` | 1 — and that one hit is the substring inside `MaterialExpressionConstant` |

UE serialises a non-default UPROPERTY under its own name in the package name table, and
`author_factory_materials.py:1212-1217` documents that `UTiling`/`VTiling` are float UPROPERTYs on
the `TextureCoordinate` node:

```python
# UTiling / VTiling are float UPROPERTYs on the node
# (MaterialExpressionTextureCoordinate.h:22-26).  They are NOT import settings and NOT
if not setp(n, "u_tiling", float(u), "TextureCoordinate"):
    setp(n, "utiling", float(u), "TextureCoordinate")
```

⚠️ **Strength of this inference, stated honestly.** Absence of the property name is consistent
with *tiling = 1.0, never written*, and 1.0 is exactly what the arithmetic requires
(12 mesh repeats × 1.0 = 12 repeats over 120 m = 10.000 m/tile). But it is an inference from
serialisation, not a live read. **The live value is `[UNVERIFIED]` and the probe reads it before
touching it** — precisely because "the value I inferred" and "the value on the node" are different
claims.

**Three independent sources agree the on-screen period is 10 m**, so the *period* is not in doubt
even though the *node float* is:

- `setup_rain.py:789-791` — *"M_Asphalt002 ALREADY has a roughness sample … **already tiled to
  the 10 m world size**. A second sample on raw TextureCoordinates tiles at 1 unit = 1 m, so the
  'dry' side of the lerp would have been a 10x over-tiled copy of the roughness that the rest of
  the material is using."*
- `RAIN_AND_WETNESS.md:399` — *"**Surface.** `M_Asphalt002` on a 10 m tile with `PuddleAmount =
  0.55`."*
- `factory_material_fix_2026-09-30.md:150` — park ground, `M_Asphalt002`, **HF 7.743**,
  verdict **TEXTURED**.

### ⛔ "HF 7.74 and is fine. DO NOT TOUCH THE GROUND OR ITS MATERIAL" is a category error

`art_pass_park_v2.py:123` reads in full:

> *"which is M_Asphalt002 at measured HF 7.74 and is fine. ⛔ DO NOT TOUCH THE GROUND OR ITS
> MATERIAL."*

`HF` is **not a UV value and not a correctness measure.** It is a pixel high-frequency statistic
computed on a rendered capture, and it was invented to answer the *opposite* question.
`factory_material_fix_2026-09-30.md:142-150`:

> *"**A floor, in the same probe rectangle, under the same unlit read, at HF 7.74.**"*

| surface | material | mean | sd | **HF** | verdict |
|---|---|---|---|---|---|
| factory floor | `M_Concrete002_Ground` | 197.32 | 5.68 | **0.104** | **FLAT FILL** |
| **park ground** | `M_Asphalt002` | 123.51 | 36.87 | **7.743** | **TEXTURED** |

That probe was diagnosing a floor that rendered as **no texture at all** (HF 0.104, a flat fill).
The park ground was the *positive control* that proved the instrument could see texture when
texture was present. `factory_material_fix_2026-09-30.md:267` states gate 1 as *"Floor HF rises
from 0.11 into a clearly textured range."*

⛔ **So HF 7.743 means "the texture is definitely rendering" — which is precisely the reason the
10 m lattice is visible, not evidence that the lattice is absent.** v2 read a *presence* metric as
a *quality* verdict, in a document whose subject was a *missing* texture, and used it to forbid the
one investigation this defect needs. The two diseases have opposite remedies: HF 0.104 needs more
texture, HF 7.743 needs a finer tile.

## 1.2 The arithmetic

**Tiles the player sees.** Park = 36 m × 26.5 m on the wall centrelines
(`art_pass_park.py:693`: *"so the walled park is x[-1800..+1800] y[-1150..+1500] = 36 m x 26.5
m"*).

- 36.0 / 10.0 = **3.60 tiles** across the width
- 26.5 / 10.0 = **2.65 tiles** across the depth

⚠️ The **masonry footprint** is slightly larger than the centreline box, because the wall segments
are 8.12 m long on a 7.20 m pitch (§2.6). Masonry spans x ∈ [−1846, +1846] = **36.92 m** and
y ∈ [−1190, +1540] = **27.30 m**, giving **3.69 × 2.73** tiles. Quoting "3.6 × 2.65" from the
36 × 26.5 figure understates the footprint by 3 %; both are given so neither is quoted alone.

**Screen terms at eye height.** Eye height **164 cm** (`factory_verify.py:77`
`REF_CAPSULE_CM = 164.0`). Assuming 1920×1080 and a 90° horizontal FOV → 21.33 px/deg
horizontal, and a 16:9 vertical FOV of 2·atan(0.5625) = **58.7°** → **18.4 px/deg** vertical.
⚠️ **The FOV is an assumption** — neither `factory_verify.py` nor `capture_ground_swap.py` states
the editor viewport FOV. The numbers below are given with the formula so a reader can substitute.

Ground at horizontal distance *d* from a 1.64 m eye sits `atan(1.64/d)` below the horizon:

| distance | below horizon | vertical px between repeats |
|---|---|---|
| 10 m | 9.31° | — |
| 20 m | 4.69° | **≈ 85 px** |
| 36 m (far wall) | 2.61° | — |

**Each lattice row is ~85 px tall in the near field.** That is the finding that reframes the whole
question: at that size it is not texture, it is architecture. No amount of texture quality changes
an 85-px feature.

**Texel density.** `Asphalt002_1K-JPG_Color` = 1024², so 1024 texels / 10.000 m = **102.4
texels/m = 0.977 cm per texel**.

| ground distance | cm per screen px | screen px per texel |
|---|---|---|
| 1.19 m | 0.98 | **1.00** ← the 1:1 point |
| 5 m | 4.09 | 4.2 |
| 12 m | 9.82 | 10.0 |
| 20 m | 16.36 | 16.7 |
| 36 m | 29.45 | 30.1 |

**What would break the period — and a mechanism the prior report did not name.** The texture is
minified at every distance the player actually looks at, and gets worse with distance. A *perfectly
seamless* texture minified 10–30× disappears into its own mip average, and mipmapping removes a
tile boundary precisely because the tile's mean converges to its neighbour's mean. So a lattice
that survives minification is **not** the texel grid and **not** an ordinary seam. It is a
repeat-boundary artifact that minification fails to erase, which leaves three mechanisms:

1. **Per-tile normal-map signature.** `M_Asphalt002` drives a normal map
   (`T_Asphalt002_Normal`), and a raking `Moonlight` specular response retains a per-tile
   direction bias even at high mip. The prior report named this (§3.4, its H2). It is the strongest
   candidate and it is *coupled to* the tile size — which is why the fix for it is still a UV
   change, but the predicted grid **spacing** differs.
2. **Grazing-angle anisotropic mip selection.** At 1.64 m eye height looking across the ground, the
   mip footprint is extremely anisotropic, so any per-tile variation in mip selection reads as a
   row.
3. **Shadow/VSM/Lumen**, which has no dependence on UV at all.

Mechanisms 1 and 2 scale with the tile; mechanism 3 does not. **That is exactly the discriminator
the probe in §1.5 is built around**, and it is stronger than "does the grid disappear".

## 1.3 ⛔ A correction to the carried rank-2 recommendation

`Research\park_geometry_gap_2026-10-04.md:478` ranks **#2** as *"Ground tile frequency — UV span
12 → **30** (4 m/tile) … Removes the single most visible artifact in the park. One number."*

**A 4 m tile makes the lattice 2.5× denser**, not absent: 9.0 repeats across the park instead of
3.6. It is the right move only if the cause is *texel coarseness* rather than *the repeat*. It is
the wrong move if the cause is the repeat, and it makes the artifact worse. This is not a
rejection — it is a reason to **measure before choosing**, which is all §1.5 buys.

## 1.4 The three candidate UV scales, and what each result MEANS

`k` multiplies the `TextureCoordinate` tiling. Effective tile = `10.000 / k` metres.

### Candidate A — `k = 0.25` → **40.0 m/tile** — THE CONTROL

- 36.0 / 40.0 = **0.90 repeats across the park**. The 36 m play space holds **strictly less than
  one tile**, so there are **zero tile boundaries in frame**.
- 1024 texels / 40 m = 25.6 texels/m = **3.906 cm per texel** — 4× coarser than now.
- **Predicted outcome, and it is the one that decides the case:**
  - **Lattice vanishes** → it **was** the UV period. **H3 confirmed**, and proven rather than
    suggested, because a structure that survives with sub-one-tile coverage cannot be the tile.
  - **Lattice survives at unchanged spacing** → it is **not H3**. Go to H2: `r.Shadow.Virtual.
    Enable 0`, then `r.Lumen.DynamicLighting.Enable 0`. This is the outcome that overturns the
    carried diagnosis, and it is why the control is in the set at all.

### Candidate B — `k = 0.50` → **20.0 m/tile**

- 1.80 repeats across the park. 1024 texels / 20 m = **1.953 cm per texel** — 2× coarser.
- **Predicted:** the lattice collapses toward a **single** faint transition. If it only *weakens*
  rather than vanishing, the period is real but the contrast was carrying it.

### Candidate C — `k = 2.50` → **4.0 m/tile**

- 9.00 repeats across the park — **2.5× denser**. 0.391 cm per texel — 2.5× sharper.
- **Predicted:** the spacing moves the **opposite** way to A and B. Combined with A this gives the
  ratio test both signs of evidence, which is why it earns its slot despite the §1.3 risk:
  - spacing tracks `1/k` → **H3**, and you now know the finer tile is available as a *quality*
    fix rather than a lattice fix.
  - spacing fixed → **not H3**.

### The three verdicts the probe prints

| reading | verdict |
|---|---|
| `period(0.25) ≈ 4 × period(1.00)`, `period(0.50) ≈ 2 ×`, `period(2.50) ≈ 0.4 ×` | **H3.** The lattice is the tile. |
| period flat across all `k` (≈ 1.0×) | **Not H3.** VSM/Lumen/shadow, or the TSR reconstruction. Use the cvars, not the UV. |
| `period(0.25)` flat but `period(2.50)` moved | The repeat is present but not dominant at 40 m. Both are live. |
| no peak at any `k` | **NOT APPLICABLE** — report "no lattice measurable", never "the grid is fixed". |

Every quantity is a **ratio**, so it is independent of exposure gain, FOV and camera pitch. A
global brightness change cannot move a period.

## 1.5 The probe

`_staging\build\park_uv_swap_probe.py`. Runs `-ExecutePythonScript=` inside the editor, or
standalone for the self-test.

**Non-destructive by construction:**
- The only mutation is a float on the `MaterialExpressionTextureCoordinate` node — an in-memory
  UPROPERTY, snapshotted before and **read back** after restore, with a loud `RESTORE FAILED` if the
  read-back does not match.
- **Never** `AssetTools.write_file` on a `.uasset`. **Never** saves the level. Captures go to
  `Saved/shots/park_uvswap_<k>.txt` via `AssetTools.write_file` (whose accepted extensions are
  `.csv/.html/.json/.md/.py/.txt` — which is *why* the payload is base64-in-a-`.txt`) and are
  decoded to `.png` on the host. **base64 never appears in any output.**
- If there is not **exactly one** identifiable `TextureCoordinate` node, it **aborts before any
  mutation**. A probe that cannot prove which node it edited cannot promise to restore it.
- Re-entrancy guard on the tick pump, with the flag cleared in `finally` on every exit — both
  failure modes measured at `factory_verify.py:585-619`.
- Every cvar it pins is restored, and the cvars are **read back** after setting, because a silent
  no-op there is the whole trap (`capture_ground_swap.py:29-30`).

**Transport** is transcribed from `factory_verify.py`, which is the measured-working route: the
editor calls its own MCP server over HTTP on a worker thread; a busy-wait **cannot** work because
the MCP server is serviced on the game thread (`:34-40`, measured 93 s vs 0.1 s). `notifications/
initialized` is deliberately not sent (`:168-169`). All six `annotations` keys go on every call
(`capture_ground_swap.py:179-181`).

**The instrument is self-tested, and the self-test caught a real bug.** `decode_png()` is a pure
stdlib PNG decoder; `dominant_period()` is a normalised autocorrelation of a bottom-centre ground
strip. Both are exercised against a **synthetic image with a known period** before any engine work.

## 1.6 Exposure — and the receipt

**`CaptureViewport` renders one instantaneous frame before the eye adapts.** I have seen this
project's own false verdict: the bogus "86.7 % pure black sky" (`AGENTS.md` §3 trap 4;
`capture_ground_swap.py:11-13`).

**Decision: the settle ramp is the primary mechanism, and exposure pinning is belt-and-braces.**

- **SETTLE = 6** captures per frame, spaced 0.7 s, **only the last kept**, and the **whole payload
  ramp printed** — `capture_ground_swap.py:268-269`.
- `settled = series[-1] == series[-2] == series[-3]`; if not settled the frame is **not** used.
- `NEAR_BLACK_MEAN = 8.0` gate (`capture_ground_swap.py:271`): a settled frame at or below it is
  reported `NEAR-BLACK-CHECK-FRAME`, which per `docs/topic/tooling-contracts.md` §5 is *"an odd
  capture is a camera bug until proven otherwise."*
- `r.DefaultFeature.AutoExposure 0` is **additionally** attempted and read back, because a pin that
  silently fails is worse than no pin — but the ramp is what the verdict rests on.

**The second confound matters more here than exposure does.** `capture_ground_swap.py:22-30`
records that one lane measured a regular lattice off a one-frame-into-TSR capture while a
competing lane proved the graphs clean, and that *"NEITHER VERDICT IS TRUSTWORTHY UNTIL THIS IS
NEUTRALISED."* The artifact under test **is a lattice**. So `r.AntiAliasingMethod 0`,
`r.TemporalAA.Upsampling 0`, `AutoExposure 0`, `MotionBlur 0`, `DepthOfField 0` are set for the
duration, **every value read back**, and if any refuses, the report prints `AA-UNCONTROLLED` and the
verdict must not be trusted alone.

### ✅ Self-test receipt — run this session, evidence

```
> E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\park_uv_swap_probe.py

  encode -> decode: OK
  decoded 320x480 nch=3
  ground strip 128x264  lum_mean=107.39  lum_var=274.59
  autocorrelation peaks (lag_px, score): ['37:0.761', '9:0.652', '74:0.464']
  TRUE period was 37 px.  RECOVERED 37.
  VERDICT: instrument RECOVERS a known period (or its 2nd harmonic).
  FLAT-FRAME CONTROL: peaks=[] var=0.000 (expect no peaks, var 0)
```

`py_compile` on the full file including the editor-only paths: **`COMPILE OK`**.

And the host-side route the verdict actually runs on, `analyse_txt()` — base64 `.txt` → PNG →
strip → autocorrelation — tested end to end on a second synthetic frame:

```
wrote txt payload: 1240 chars for a 200 x 300 png
analyse_txt -> {'png': 200, 'phg': 300, 'strip': [80, 165], 'lum_mean': 105.34,
                'lum_var': 415.88, 'peaks': [(41, 0.623), (32, 0.350), (73, -0.143)]}
TRUE period was 41 px  ->  RECOVERED 41
```

**Both controls pass: a known positive recovers its exact period, and a flat frame returns no
peaks at all.** That second control is what makes the instrument's zeros admissible.

⛔ **The self-test caught a live bug, which is the argument for having run it.** The first run
printed `lum_mean=357.63` on an 8-bit frame whose true mean was ~107: Rec.601 weights sum to 1000
and I was dividing by 300. Harmless to the autocorrelation (it normalises by variance) and
**silently fatal to the `NEAR_BLACK_MEAN` gate** — a genuinely near-black frame at 2.5 would have
read 8.3 and passed as "not near black", reproducing exactly the false-dark-verdict failure this
lane exists to prevent. Fixed to `/1000`; re-run reads `lum_mean=107.39`.

---

# TASK 2 — The 7 lamps inside walls

## 2.1 ⛔ The lamps are POSTS. There is no wall lamp, and no new geometry is needed.

The brief asks whether each is *"a wall lamp (needs the wall surface) or should become a
pole/bollard lamp (needs new geometry)"*. Measured answer: **they are already poles.** They are
Poly Haven `street_lamp_01` and nothing needs authoring.

Two instruments disagreed on the mesh, so both were checked:

- `_staging\park_census.json` — `StaticMeshActor_107` … `_117`, all with `"mesh": "SM_Park_Lamp"`.
- `_staging\phaseB_2026-10-01\dedup_L_ParkNight.json` `removed` bucket `:96-123` —
  `AAA_Lamp_09/10/11` as `StaticMeshActor_67/68` with
  `"mesh": "/Game/Art/Park/PH_street_lamp_01.PH_street_lamp_01"`; the `kept` bucket `:126-226`
  holds `AAA_Lamp_01..11` as `StaticMeshActor_107..117`.

Both are **correct**: the level carried duplicate lamp actors at identical positions, and the dedup
pass **removed** the `_67/_68` `PH_street_lamp_01` set and **kept** the `_107..117`
`SM_Park_Lamp` set. The census and the kept bucket agree.

And `SM_Park_Lamp` **is** `PH_street_lamp_01` renamed — sizes:

| asset | bytes |
|---|---|
| `Content\Art\Park\PH_street_lamp_01.uasset` | 1 125 063 |
| `Content\Art\Park\SM_Park_Lamp.uasset` | **1 124 492** |

A 571-byte delta on a 1.1 MB asset: the same mesh under a new package name.

**Measured dimensions** — `Research\art_pass_park_2026-09-30.md:341`:
`| `PH_street_lamp_01` | 70.4 × 38.6 × 387.1 | 7.0 m tall | 1.8083 |`
corroborated by `Research\asset_sources_wave_2026-09-30.md:185`
(`| Street lamp 01 | … | FBX | 704 × 386 × **3 871** | 30 610 |`), i.e. 70.4 × 38.6 × 387.1 cm at
import, actor scale **1.8083**, so as shipped:

| axis | at import | × 1.8083 | **half-extent** |
|---|---|---|---|
| X | 70.4 cm | **127.3 cm** | **63.7 cm** |
| Y | 38.6 cm | **69.8 cm** | **34.9 cm** |
| Z | 387.1 cm | **700.0 cm** | head at 700 cm |

⛔ **Do not confuse two different `700`s.** `art_pass_park_v2.py:151` — *"ALL ELEVEN PARK POINT
LIGHTS SIT AT z=700 WITH NO MESH ON THEM. PointLight_0..10, every one at z=700"* — that is
**height**. `RAIN_AND_WETNESS.md:390-391` — *"4 corner at intensity 700 / radius 2600, 7 perimeter
at 500 / 1500"* — that is **intensity and radius**. The lamp head at 700 cm tall matching lights at
z = 700 cm is a coincidence of the number, not a shared field.

## 2.2 Wall arithmetic

`art_pass_park_v2.py:238-239`:

```python
WALL_LOCAL_THICKNESS_CM = 0.8              # probe bounds size_cm[1] for SM_ParkWall
WALL_HALF_CM = WALL_LOCAL_THICKNESS_CM * FAMILY_A_ACTOR_SCALE / 2.0   # = 40 cm
```

with `FAMILY_A_ACTOR_SCALE = 100.0` (`:227`). So 0.8 m × 100 / 2 = **40 cm half-thickness**. And
`art_pass_park_v2.py:257-260` gives the inner faces directly:

```python
PARK_X0 = WALL_WEST_X + WALL_HALF_CM          # -1760
PARK_X1 = WALL_EAST_X - WALL_HALF_CM          # +1760
PARK_Y0 = WALL_SOUTH_Y + WALL_HALF_CM         # -1110
PARK_Y1 = WALL_NORTH_Y - WALL_HALF_CM         # +1460
```

| run | centreline | wall body | **inner face** |
|---|---|---|---|
| North | y = +1500 | y ∈ [1460, 1540] | **y = 1460** |
| South | y = −1150 | y ∈ [−1190, −1110] | **y = −1110** |
| West | x = −1800 | x ∈ [−1840, −1760] | **x = −1760** |
| East | x = +1800 | x ∈ [1760, 1840] | **x = +1760** |

## 2.3 How deep are they buried, and is any lamp on a pier?

**Burial depth.** The lamp's Y extent at `(x, 1500)` is [1465.1, 1534.9] — entirely inside the
wall body [1460, 1540]. The masonry base is 1.15 m tall (`gen_props.py:312` `wall_h = 1.15`;
`:314` `m.box((-h, 0.0, -th), (h, wall_h, th), "Stone")`). So **the lamp's bottom 1.15 m is inside
concrete and its upper 5.85 m towers above a 1.15 m parapet.** That is why the defect survived
unnoticed — the visible part looks correct.

**Pier check — and the answer decides "wall lamp vs pole".** `gen_props.py:318-320` places end
piers at `sx = ±(h − 0.30)` with `h = seg_len/2 = 4.0`, i.e. local x = ±3.70 m, half-width 0.30 m,
so each pier spans local x ∈ [3.40, 4.00]. Against the north run's segment centres
(−1440, −720, 0, 720, 1440):

| lamp | nearest pier centres | pier spans in world x | on a pier? |
|---|---|---|---|
| x = −1200 | −1810, −1070 (c=−1440); −1090 (c=−720) | [−1840,−1780] [−1100,−1040] [−1120,−1060] | **no** — bare masonry |
| x = 0 | ±370 (c=0); −350 (c=−720); +350 (c=720) | [−400,−340] [340,400] | **no** — bare masonry |
| x = +1200 | +1090 (c=720); +1070, +1810 (c=1440) | [1060,1120] [1040,1100] [1780,1840] | **no** — bare masonry |

⛔ **So: not one of the 7 sits on a pier.** Above the 1.15 m masonry there is only the iron railing
(`gen_props.py:322-328`, `rail_lo, rail_hi = wall_h + 0.10, wall_h + 1.05` → 1.25 → 2.20 m, a
0.10 m thick top rail plus balusters). **There is no solid wall face above 1.15 m at any of the 7
positions.**

### ⇒ THE VERDICT

**A wall-bracket lamp is impossible at all 7 positions** — not merely wrong-looking, but
geometrically unavailable. And it is unnecessary, because **the lamps are already free-standing
posts**:

- **Wall lamp (needs a wall surface): NO.** No face exists above the masonry, and none is needed.
- **New pole/bollard geometry required: NO.** `SM_Park_Lamp` **is** the pole, already imported, and
  the same asset as the 4 plaza lamps.
- ⛔ **The prior report's rank-10 item — author a new `SM_ParkBollardLamp`, "~2.8 m, 3.0 m to
  luminaire", cost C2 — is MOOT.** It was invented to solve a problem that an existing 7 m post
  already solves. That removes one authoring item from the park backlog.

## 2.4 The 7 corrected transforms

**Rule.** A perimeter lamp stands clear of the wall face by a service gap **S = 100 cm**, measured
from the wall's inner face to the **nearest point of the lamp's bounding box**, along the wall's
normal axis. So the lamp centre = inner face ∓ (S + half-extent on that axis).

Arithmetic, per axis:

- North/South walls — normal is Y, lamp half-Y = 34.9 cm → offset **134.9 cm**
- East/West walls — normal is X, lamp half-X = **63.7 cm** → offset **163.7 cm**

| # | actor | label | now (cm) | **target (cm)** | Δ | arithmetic |
|---|---|---|---|---|---|---|
| 1 | `StaticMeshActor_111` | `ParkLamp_N2` | (−1200, **1500**, 0) | **(−1200, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| 2 | `StaticMeshActor_112` | `ParkLamp_N0` | (0, **1500**, 0) | **(0, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| 3 | `StaticMeshActor_113` | `ParkLamp_N1` | (1200, **1500**, 0) | **(1200, 1325, 0)** | y −175 | 1460 − 100 − 34.9 = 1325.1 |
| 4 | `StaticMeshActor_114` | `ParkLamp_S0` | (−1200, **−1150**, 0) | **(−1200, −975, 0)** | y +175 | −1110 + 100 + 34.9 = −975.1 |
| 5 | `StaticMeshActor_115` | `ParkLamp_S1` | (1200, **−1150**, 0) | **(1200, −975, 0)** | y +175 | −1110 + 100 + 34.9 = −975.1 |
| 6 | `StaticMeshActor_116` | `ParkLamp_W0` | (**−1800**, 400, 0) | **(−1596, 400, 0)** | x +204 | −1760 + 100 + 63.7 = −1596.3 |
| 7 | `StaticMeshActor_117` | `ParkLamp_E0` | (**1800**, 400, 0) | **(1596, 400, 0)** | x −204 | 1760 − 100 − 63.7 = 1596.3 |

Positions from `dedup_L_ParkNight.json:126-226`; labels `ParkLamp_*` are the current names in the
`.umap` name table (the `AAA_Lamp_NN` labels are the older ones). **Rounded to integer cm, every
clearance is ≥ 100 cm.** Verified per lamp:

- #1–3: near edge 1325 + 34.9 = 1359.9 → gap to 1460 = **100.1 cm**
- #4–5: near edge −975 − 34.9 = −1009.9 → gap to −1110 = **100.1 cm**
- #6: near edge −1596 − 63.7 = −1659.7 → gap to −1760 = **100.3 cm**
- #7: near edge 1596 + 63.7 = 1659.7 → gap to 1760 = **100.3 cm**

**Z stays 0** — the base sits on the ground and the mesh's own 387.1 cm × 1.8083 puts the head at
700 cm, which is where the lights already are.

**These 4 are already correct and need no change:** `StaticMeshActor_107/108/109/110` at
(±990, ±990, 0) — free-standing in the open plaza, well clear of every face.

**No collision with the tree line.** `art_pass_park_v2.py:240` `WALL_FACE_INSET_CM = 300.0  # trees
stand this far off the inner face`, giving `TREE_Y1 = +1160`, `TREE_Y0 = −810`, `TREE_X = −1460`,
`TREE_XP = +1460` (`:261-264`). The lamps land **between the wall face and the trees**:
north 1325 is 165 cm outside the 1160 tree line; south −975 is 165 cm outside −810; east/west
±1596 is 136 cm outside ±1460.

⚠️ **Arm orientation is `[UNVERIFIED]`.** The source `.fbx`'s arm axis is not read in this lane, so
no yaw is proposed here. **Cheapest correct control: copy the yaw of the 4 plaza lamps**, which
already read as one family — that also puts the arms over the path rather than the masonry.

## 2.5 ⛔ The lights must move too, and their positions are not on disk

The 7 lamps are 175 cm (N/S) and 204 cm (E/W) from their lights after this move. A 7 m post with
its head 1.75–2.04 m from the point light that supposedly lights it is a **visible** defect, and
it would be introduced by the very fix meant to remove one.

⛔ **`PointLight_0..10`'s actual (x, y) are `[UNVERIFIED]`.** `dedup_L_ParkNight.json` records only
the lamp actors' positions; `art_pass_park_v2.py:151` establishes only that all 11 sit at
**z = 700**; `RAIN_AND_WETNESS.md:390-391` gives intensity and radius but no position. The prior
report's note that "the rename's own coordinate table is not on disk" stands and is not closed by
this lane.

**So the fix is a paired transform, and it must read the lights first:**

> For each of the 7, read `PointLight_*`'s live location, apply **the same Δ** as the table above to
> **both** the lamp actor and its light, then read both back. Do not author a Δ from this document
> without confirming the light's current (x, y) — if a light is already inboard, a −175 y Δ would
> overshoot it.

## 2.6 🆕 A second, unrecorded defect on the same wall line

**The wall segments overlap each other, and their end piers interpenetrate.**
`gen_props.py:303` `def park_wall(seg_len=8.0)` and `:320` `m.box((sx - 0.36, …), (sx + 0.36, …))`
give a segment extent of ±4.06 m = **8.12 m**. The north run places 5 segments at
`art_pass_park_v2.py:232` `WALL_NORTH_X = (-1440.0, -720.0, 0.0, 720.0, 1440.0)` — a **7.20 m
pitch**.

- Overlap per joint = 8.12 − 7.20 = **0.92 m**, and there are **4 joints** on the north run
  (in x ∈ [−1126, −1034], [−406, −314], [314, 406], [1034, 1126]).
- Union = 720 × 4 + 812 = **36.92 m**, against a nominal park width of 36.0 m. **The north run
  overhangs by 46 cm at each end**, so it interpenetrates the east and west runs at the corners.

Not a light problem and not a lamp problem — but it is on the same wall line these 7 lamps sit on,
it means the "closed rectangle" is closed **with overlapping masonry**, and it is invisible to a
name-table census because all 17 actors are `SM_ParkWall`. Recorded, not fixed: it is geometry, and
this lane authors nothing.

---

# TASK 3 — The never-imported family

## 3.1 All 10 meshes, measured from the `.obj` bytes

**[ME]** `_staging\geo\out\*.obj`, per-line loop, this session. `JOBS` at
`gen_park_props.py:995-1006`; units contract at `:8-10`.

| # | Mesh | `.obj` B | verts | **tris** | X | Y | Z | authoring unit |
|---|---|---|---|---|---|---|---|---|
| 1 | `SM_ParkLampPost` | 502 553 | 8856 | **2952** | 138.4 | 72.6 | **432.1 cm** | cm, scale 1 |
| 2 | `SM_ParkGlobeLamp` | 506 141 | 8916 | **2972** | 60.1 | 60.1 | 396.1 cm | cm, scale 1 |
| 3 | `SM_ParkFencePost` | 48 132 | 888 | **296** | 26.1 | 26.1 | 160.1 cm | cm, scale 1 |
| 4 | `SM_ParkFenceRun` | 311 610 | 5472 | **1824** | 426.1 | 26.2 | 160.2 cm | cm, scale 1 |
| 5 | `SM_ParkBench` | 163 155 | 2880 | **960** | 179.4 | 59.7 | 92.7 cm | cm, scale 1 |
| 6 | `SM_ParkBin` | 285 229 | 4974 | **1658** | 73.1 | 71.3 | 202.1 cm | cm, scale 1 |
| 7 | `SM_ParkBusStop` | 324 778 | 5586 | **1862** | 432.3 | 218.3 | 274.2 cm | cm, scale 1 |
| 8 | `SM_ParkMonumentBase` | 18 499 | 324 | **108** | 120.1 | 120.2 | 120.1 cm | cm, scale 1 |
| 9 | `SM_ParkGate` | 417 779 | 7308 | **2436** | 584.1 | 84.1 | 425.1 cm | cm, scale 1 |
| 10 | `SM_ParkKiosk` | 136 026 | 2340 | **780** | 312.2 | 355.1 | 308.1 cm | cm, scale 1 |

Every one reports **`objs=1` and `usemtl=1`** — satisfying the ONE-usemtl-group contract of
`gen_park_props.py:11` (*"ONE usemtl group per file. The legacy FbxFactory handles multi-group OBJs
badly."*). And every one satisfies `verts == 3 × tris` exactly, which is the no-vertex-sharing rule
at `gen_park_props.py:15` (*"No vertex sharing between faces (flat shading): every triangle owns 3
fresh verts"*), independently asserted by the generator at `:1020`.

⚠️ **`gen_park_props.py:1` carries the stale park size** — *"(L_ParkNight, 36 x 32 m, 1979 USSR)"*,
against `art_pass_park.py:693`'s 36 × 26.5 m. Cosmetic, but it is the header a future lane reads
first, and §2.6 shows the real footprint is 36.92 × 27.30 m.

⛔ **These are centimetres at scale 1, and `AGENTS.md` §2.2 does not list them.** It names only the
four FAMILY-A park meshes at scale 100. A 4.32 m lamp post at scale 100 is **43.2 m** — the exact
class of error that collapsed a ground plane to 1.2 m once.

## 3.2 ⛔ Why they were never imported — and it is not "nobody ran the script"

**The importer already exists and already names all ten.**
`_staging\build\ingest_gap_props.py:11`:

> *"1. Imports 9 SM_Gap* props **and 10 SM_Park* props** into /Game/Art/Park/Foliage/"*

and `:333-339` lists exactly `SM_ParkLampPost, SM_ParkGlobeLamp, SM_ParkGate, SM_ParkFencePost,
SM_ParkFenceRun, SM_ParkBench, SM_ParkBin, SM_ParkBusStop, SM_ParkKiosk, SM_ParkMonumentBase`.
`DEST = "/Game/Art/Park/Foliage"` at `:99`.

⛔ **And the script documents its own blocker, in advance, at `:83-85`:**

> *"3. NO MKDIR / SAVE PYTHON API.  There is no create-directory call in
> EditorAssetLibrary, so if /Game/Art/Park/Foliage/ does not exist the import
> fails and is reported as a MANUAL STEP rather than papered over."*

**[ME]** `Test-Path E:\GNight\Content\Art\Park\Foliage` → **`False`**. The destination folder does
not not exist. That is the whole reason: **the script ran, could not create its destination, and
reported a manual step.** Nothing is missing except one folder.

**Zero-import, proved against a known-positive control** (a zero is only admissible if the
instrument finds the positives):

| asset | `.uasset` under `Content\` |
|---|---|
| the **10 above** | **0** each |
| `SM_Gazebo` *(control)* | **1** ✅ |
| `SM_Carousel` *(control)* | **1** ✅ |
| `SM_ParkWall` *(control)* | **1** ✅ |

Instrument proven on 3 known positives, zero on all 10 targets.

## 3.3 Exactly what is needed to import them

**The contract, all cited:**

| Requirement | Source |
|---|---|
| Accepts `.fbx`/`.obj` **only** | `ingest_gap_props.py:65` `UFbxFactory accepts .obj/.fbx  FbxFactory.cpp:1179`; `:66` `Formats.Add("obj;...")  FbxFactory.cpp:53`; `:67` `bIsObjFormat branch  FbxFactory.cpp:320-324`. Also `art_pass_park.py:35` |
| OBJ `(x,y,z)` → UE `(x,−y,z)`, author **Z-up**, **no axis swap on write** | `gen_park_props.py:9-10` |
| Emit **exactly one `usemtl`** | `gen_park_props.py:11` — ✅ all 10 already comply (§3.1) |
| `vt` per face, planar at cm/100; no `vt` ⇒ constant UV0 ⇒ degenerate MikkTSpace ⇒ **black shading shards** | `gen_park_props.py:12-14` |
| `import_uniform_scale` **must stay 1.0**, actor scale 1.0 — cm-authored | `ingest_gap_props.py:78-82`, `:171-172` |
| ⛔ **Import under a FRESH name to verify** | `get_bounds()`/`get_num_triangles()` are keyed on the **asset path** and go stale across delete-and-reimport (`ingest_gap_props.py:72-77`, `art_pass_park.py:47`, `art_pass_tower.py:799-800`). Read from `task.imported_object_paths` / `task.result`, treat `get_bounds()` as corroboration only, and flag any pre-existing asset `UNTRUSTED` |
| **Scale cross-check** | compare imported bounds against the `.obj` bytes and shout on a ~100× mismatch — `ingest_gap_props.py:80-82`; that is *"the exact failure that made the park's landmarks 5 cm tall"* |

⛔ **One conflict to flag before running it — a NAME collision, not a re-import one.**
`ingest_gap_props.py:210-212` sets `replace_existing=True` and `replace_existing_settings=True` —
it **reuses the asset path**, which is the stale-read condition. Its defense is to read numbers from
`task.result` rather than `get_bounds()`, which is correct. For a **first** import the stale path
cannot bite, so: **create the folder, run once, keep the per-asset scale verdicts.** Do not re-run
over existing assets expecting fresh bounds.

⛔ **And two of the ten have a live near-collision already in `Content\`** (§4.1): `SM_ParkBench`
vs the placed `SM_Park_Bench`, `SM_ParkBin` vs the unplaced `SM_Park_Bin`. Resolve the owner of each
name before the run.

## 3.4 Can these 10 close the `SM_ParkToilet` gap? **No — and the reason is specific.**

**None of the 10 is a latrine.** They are a lamp post, a globe lamp, a fence post, a fence run, a
bench, a bin, a bus stop, a monument base, a gate and a kiosk.

`SM_ParkKiosk` is the closest, and the prior report calls it *"70 % of the way there"*. Measured,
`gen_park_props.py:753-758`:

```python
def park_kiosk():
    m = Mesh()
    W, D = 130.0, 110.0          # half extents
    WALL, RIDGE = 230.0, 300.0
    T = 9.0
    HZ0, HZ1 = 104.0, 192.0      # serving hatch opening
    HX0, HX1 = -62.0, 62.0
```

⇒ 260 × 220 cm plan, 230 cm eave, 300 cm ridge, with a real 124 × 88 cm opening at z 104–192 built
*around* the hole (`:768-771`) and lined with four reveal strips (`:776-779`).

**What a kiosk has that a toilet needs:** solid walls, a plinth, a ridge roof, and one real opening.

**What it lacks, and the three are not interchangeable:**
1. **A door leaf.** Its opening is a *serving hatch* at 104–192 cm — a counter aperture, waist to
   shoulder height. A latrine door is floor-to-lintel and **hinged**. The hatch is not a door and
   cannot be scaled into one.
2. **A pit and a vent.** The kiosk has neither, and the `Mesh` primitive set (`tube`, `disc`,
   `box`, `lathe`, `frustum`) has no swept arch and no boolean-subtract-with-void.
3. **Interior volume the navmesh can reason about.** Relevant because `AGENTS.md` §4 records that
   the hearing escalation — `GNThreat`'s Stalk/Charge promotion — has never once been observed with
   its *pipeline* proven, and an enclosed booth is the cheapest place to give it a wall to put
   between player and threat.

**Cost of each:** items 1 and the vent of item 2 are **boxes and tubes** — authorable in
`gen_park_props.py` with the primitives already in hand, roughly a 40-line diff to
`park_kiosk()`. Item 2's **watertight vaulted pit** is not, because a box recess modelled as
separate slabs is exactly the class of thing that has bitten this project before
(`project_point_to_navigation`'s `query_extent` default of `(0,0,0)` — `AGENTS.md` §3 trap 6 — and
`query_extent` matching nothing reads identically to "there is no floor").

**⇒ Answer: no. The 10 unblock `SM_ParkToilet` only by supplying a starting shell. They do not
close the gap, and importing them must not be reported as closing it.** `GDD.md:77` still has an
unbuildable hiding place.

---

# 4. Corrections to the carried state, for the register

| Carried claim | Verdict | Instrument |
|---|---|---|
| Park is 36 × 32 m | ❌ **36 × 26.5 m** centreline; **36.92 × 27.30 m** masonry | `art_pass_park.py:693`; §2.6, recomputed from `gen_props.py:303/320` |
| "the UV scale on the material" is a number to change | ⛔ **No tiling override is serialised.** The 10 m period is the **mesh UV** (span 12 / 120 m). Live node float `[UNVERIFIED]` | name-table census of `M_Asphalt002.uasset`; §1.1 |
| `M_Asphalt002` at HF 7.74 "is fine. DO NOT TOUCH THE GROUND OR ITS MATERIAL" | ⛔ **Category error.** HF measures texture *presence*, and 7.743 is the positive control proving the texture renders. `factory_material_fix_2026-09-30.md:142-150` | §1.1 |
| rank-2: "UV span 12 → 30 (4 m/tile). Removes the single most visible artifact" | ⚠️ **4 m makes the lattice 2.5× denser.** Right only if the cause is texel coarseness, not the repeat | §1.3 |
| ground `.obj` lives in `_staging\geo\out\` | ❌ `_staging\geo\` (plus two same-named siblings) | §1.1 |
| 7 wall lamps need new bollard geometry (prior rank 10, C2) | ❌ **MOOT.** They are already posts — `SM_Park_Lamp` = `PH_street_lamp_01` renamed | §2.1, §2.3 |
| 10 un-imported meshes are un-imported because nobody ran the importer | ❌ **The importer exists and names all 10. Its destination folder does not exist and there is no mkdir API** | `ingest_gap_props.py:11/83-85/333-339`; §3.2 |
| `art_pass_park_v2.py`'s `apply()` NEVER RAN | ❌ **REFUTED, and strongly.** Its result file is 100 % PREFLIGHT (agreed, still not a receipt), but **36 un-reaped `_tmpv2_*` asset directories** sit in `Content\Art\Park\` matching v2's fresh-name import pattern (`art_pass_park_v2.py:1430`, `:1992`), **and four of them were renamed into place and are referenced by the level** (§4.1) | §4.1 |

## 4.1 The 36 orphaned temp directories — and proof that v2's apply ran

**[ME]** `Content\Art\Park\_tmpv2*` — **36 entries, all 36 directories, 0 files.** These are the
temp imports of `art_pass_park_v2.py`'s *"Import at scale 1.0 to a FRESH name, VERIFY, move into
place, REAP"* (`:1430`), whose cleanup looks for `"_tmp" in p` (`:1992`).

⛔ **Four of them were renamed into place, and the level references them.** Measured against a
known-negative control:

| name | live `.uasset` | refs in `L_ParkNight.umap` |
|---|---|---|
| `SM_Park_Lamp` | 1 124 492 B | **2** |
| `SM_Park_Bench` | 79 164 B | **2** |
| `SM_Park_Bin` | 193 310 B | **0** — imported, not placed |
| `SM_Park_LampB` | 740 195 B | **0** — imported, not placed |
| `SM_Park_Kerb` / `_Hydrant` / `_Manhole` / `_TableSet` / `_PlanterA` | present | **2 each** |
| `GenuineControl_NotPresent` *(control)* | — | **0** ✅ |

**So v2's `apply()` ran far enough to import a whole batch, rename four of them into place, and
place at least seven — and never reached its REAP step.** That is a much stronger statement than
"the result file is preflight", and it is the correction: *the result file is not a receipt, but the
apply is not fiction either.* ⚠️ Per the project's own rule, a name-table hit proves **referenced**,
not *live actor*; the placed-actor **count** needs a census and is `[UNVERIFIED]` here.

⛔ **And this creates a naming decision that must be made BEFORE importing the ten.**
`SM_Park_Lamp.uasset` is **1 124 492 B** — byte-identical in size to the mesh §2.1 identifies as the
live park lamp. So the lamps currently in the level *are* v2's import of `street_lamp_01`, renamed.
The park therefore **already has a bench and a bin**, from v2's Poly Haven source. Meanwhile the
`gen_park_props.py` family produces:

| gen_park_props mesh | already in `Content\`? | the v2 asset one underscore away |
|---|---|---|
| `SM_ParkBench` | **0** | `SM_Park_Bench` — **live, placed** (79 164 B) |
| `SM_ParkBin` | **0** | `SM_Park_Bin` — **live, not placed** (193 310 B) |

⛔ **These are near-collisions, not literal ones** — they differ by a single underscore, which is
*more* dangerous than a literal clash because a glance conflates them. Two different sources, two
different geometries, one character apart. Whoever runs the import must decide **which mesh owns
each name**, and the 36 temps must be cleared first or the count of "park props in Content" will be
wrong in a way that reads as progress.

⚠️ This also narrows the prior report's rank-4 item (*"Plaza dressing — `SM_ParkBench` ×5,
`SM_ParkBin` ×4 (exist)"*): a bench **exists and is placed**, from the other source. That item is
now *"more benches"*, not *"the first bench"*.

## 4.2 Open, and honestly so

- **`[UNVERIFIED]` the live `UTiling`/`VTiling` on `M_Asphalt002`'s `TextureCoordinate` node.** The
  serialisation census says "not written, therefore 1.0"; the probe reads it before editing.
- **`[UNVERIFIED]` `PointLight_0..10`'s (x, y).** Only `z = 700` is documented (§2.5). **The §2.4
  deltas must not be applied before the live light positions are read.**
- **`[UNVERIFIED]` the lamp arm's axis**, hence no yaw is proposed (§2.4).
- **`[UNVERIFIED]` whether the 85-px lattice is a normal-map specular signature, an
  anisotropic-mip row artifact, or a shadow artifact.** §1.2 narrows it to three mechanisms; the
  probe's `k = 0.25` control separates "scales with the tile" from "does not" and nothing less will.
- **`[UNVERIFIED]` `Monument_Bust` / `Monument_Horse` scale**, so `SM_ParkMonumentBase`'s correct
  height is unconfirmed. Measure before placing.
- **`[UNVERIFIED]` the 90° viewport FOV** used in §1.2's screen arithmetic.

---

# 5. The single highest-impact next action

## Create `/Game/Art/Park/Foliage`, then run the existing `_staging\build\ingest_gap_props.py`.

Not "author the toilet", and that is a deliberate ranking, so here is the reasoning.

**Why this one, over the toilet:**

1. **It is the only item in the entire park backlog that needs zero new authoring and zero new
   code.** The generator is written (`gen_park_props.py`), the 10 `.obj` files are on disk and
   measured (§3.1), **and the importer already exists and already names all ten**
   (`ingest_gap_props.py:333-339`).
2. **Its blocker is a missing folder, and the script already told us so.** `:83-85` says there is
   no mkdir API and that a missing `/Game/Art/Park/Foliage/` is *reported as a MANUAL STEP*. The
   folder is absent (§3.2). **One Content-Browser action unblocks it.**
3. **It is 19 meshes, not 1** — the 10 park props plus the 9 `SM_Gap*` siblings, in a single pass.
4. **It directly serves two of this lane's other findings.** `SM_ParkLampPost` (432 cm) is a proper
   authored standard for the plaza dressing; `SM_ParkGate`, `SM_ParkFenceRun` and
   `SM_ParkFencePost` upgrade the gate and the 6 chain-link runs; `SM_ParkMonumentBase` (108 tris)
   gives the two floating statues a plinth; `SM_ParkBusStop` gives the `PlayerStart` at (2100, −2100)
   something to walk away from.
5. **It is verifiable.** The script prints a per-asset scale verdict comparing imported bounds
   against the `.obj` bytes and shouts on a ~100× mismatch — the exact check that would catch a
   park prop landing at scale 100.

**Do it in this order, and do not skip steps 1–2:**
1. **Decide the name collision first** (§4.1). `SM_Park_Bench` and `SM_Park_Bin` already exist and
   are live — one bench is **placed** — while `gen_park_props.py` produces `SM_ParkBench` /
   `SM_ParkBin`. Two sources, one character apart. Pick the winner per name **before** importing,
   because renaming assets under actors is how 27 factory actors got zeroed once
   (`art_pass_park_v2.py:170-173`).
2. **Delete the 36 `_tmpv2_*` directories** in `Content\Art\Park\` (§4.1).
3. Create the folder `/Game/Art/Park/Foliage` **in the editor's Content Browser** — there is no
   Python API for it, and that absence is the entire blocker (`ingest_gap_props.py:83-85`).
4. Run `-ExecutePythonScript=…/ingest_gap_props.py` once. **Keep its scale verdicts**; do not
   re-run over existing assets expecting fresh bounds (§3.3).

**And the honest counterweight:** the **highest-impact item by raw player-facing effect is still
`SM_ParkToilet`.** It is the only GDD-mandated shelter that does not exist (`GDD.md:77`), and §3.4
shows the ten meshes **cannot** deliver it. It needs its own authoring lane: a `park_toilet()` in
`gen_park_props.py` starting from `park_kiosk()`, adding a door leaf and a vent stub with the
existing primitives, and the vaulted pit either as a proper boolean added to `Mesh` or modelled in
Blender. **Do the folder first — it is nearly free and it unblocks ten meshes — but do not let it
be recorded as closing the toilet.**