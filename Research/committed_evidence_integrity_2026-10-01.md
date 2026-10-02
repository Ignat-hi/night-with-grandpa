# Committed evidence integrity — 2026-10-01

Scope: **every PNG tracked by git under `Research/evidence/`.** 18 files. Nothing outside
that set is assessed here. Read-only audit — no file was modified, no render was re-shot,
the editor was never launched.

The rule this audit exists to serve is in `AGENTS.md`: *"a render nobody committed is a
render that did not happen."* This file asks the follow-up question the rule never did:
**is a render everybody committed also a render that shows anything?**

---

## 0. Instrument proof (read this before trusting any number below)

**Positive control on the git query.** `git ls-files` returns **18** PNGs for
`Research/evidence/*.png`, and `git ls-files | Select-String '\.png$'` returns **18** for
the whole repository. Identical counts: the evidence set *is* the entire committed PNG
population. Nothing is hiding outside `Research/evidence/`.

**Positive control on the join.** All **18** tracked filenames were located in
`_staging\image_sweep.csv`. Join failures: **0**.

**Positive control on the known-bad fact.** The task supplied
`gate_parknight_02_close_texture.png` = 94.5 % near-black / 99.8 % flat. The sweep reads
`NearBlackPct 94.5`, `FlatPct 99.8`, `AvgRGB (1,0,0)`. Exact agreement. The sweep measures
what it claims to measure.

**Positive control on the byte counts.** Every one of the 18 sweep `Bytes` values was
re-measured on disk with `Get-Item`. **18 of 18 match exactly.** The table below is
reconciled against the filesystem, not against a spreadsheet.

---

## 1. The main table

`NB` = NearBlackPct, `FLAT` = FlatPct, `cols` = UniqueColors. The sweep writes decimals with
a comma; they are normalised to dots here. `avgRGB` is included because it is the single most
useful discriminator in the whole sweep (see §4).

| # | Committed file | Bytes | NB % | FLAT % | avgRGB | cols | Class | Claim it backs |
|---|---|---|---|---|---|---|---|---|
| 1 | `gate_parknight_02_close_texture.png` | 218 627 | **94.5** | **99.8** | (1,0,0) | **48** | **BROKEN — empty** | *none.* Cited only as proof that committed evidence can be broken |
| 2 | `gate_parknight_01_wide_interior.png` | 1 281 424 | 62.3 | 75.6 | (10,8,10) | 134 | QUESTIONABLE — overlay | **uncited.** Backing candidate: park geometry exists |
| 3 | `gate_parknight_03_void_check.png` | 518 648 | 69.2 | 83.2 | (11,5,2) | 237 | QUESTIONABLE — overlay | **uncited.** Backing candidate: park lamps/railing |
| 4 | `gate_parknight_04_exterior.png` | 1 336 263 | 13.6 | 49.2 | (29,33,41) | 147 | QUESTIONABLE — overlay | "Park ground plane ends in mid-air against black void" |
| 5 | `gate_factorynight_01_wide_interior.png` | 1 041 546 | 25.6 | 37.8 | (37,28,26) | **307** | QUESTIONABLE — overlay | **uncited.** Backing candidate: factory interior is built |
| 6 | `gate_factorynight_02_close_texture.png` | 1 246 465 | 0.5 | 55.4 | (58,3,1) | 147 | QUESTIONABLE — overlay | **uncited.** Backing candidate: diamond-plate wall material |
| 7 | `gate_factorynight_03_void_check.png` | 1 283 049 | 0.2 | 23.8 | (50,36,31) | 226 | QUESTIONABLE — overlay | **uncited.** Backing candidate: factory shelving/crates |
| 8 | `gate_factorynight_04_exterior.png` | 995 722 | 1.9 | 27.8 | (34,39,44) | 182 | QUESTIONABLE — overlay | **uncited.** Backing candidate: factory exterior massing |
| 9 | `gate_homedawn_01_wide_interior.png` | 1 913 880 | 0.0 | 9.6 | (208,125,35) | 111 | USABLE ✅ eyes | **"L_HomeDawn has no interior materials at all — every surface is the default checkerboard"** (6 citations) |
| 10 | `gate_homedawn_02_close_texture.png` | 1 764 205 | 0.0 | 13.9 | (240,188,82) | 180 | USABLE ⚠ eyes:NO | Home wall texture close-up (2 citations) |
| 11 | `gate_homedawn_03_void_check.png` | 1 750 679 | 0.0 | 11.6 | (213,131,41) | 198 | USABLE ⚠ eyes:NO | Home interior is an empty box (1 citation) |
| 12 | `gate_homedawn_04_exterior.png` | 1 531 022 | 0.0 | 8.8 | (193,140,79) | 171 | USABLE ⚠ eyes:NO | Home exterior (1 citation) |
| 13 | `gate_towernight_01_wide_interior.png` | 1 858 027 | 0.1 | 13.7 | (110,47,9) | 218 | USABLE ✅ eyes | Tower structure is built — steel, catwalks, stairs (6 citations) |
| 14 | `gate_towernight_02_close_texture.png` | 2 054 644 | 0.0 | 12.6 | (210,129,36) | 191 | USABLE ⚠ eyes:NO | **Tower walls are default checkerboard = no materials** (3 citations) |
| 15 | `gate_towernight_03_void_check.png` | 1 905 433 | 0.0 | 14.0 | (142,68,14) | 194 | USABLE ⚠ eyes:NO | Tower interior volume (1 citation) |
| 16 | `gate_towernight_04_catwalk_void.png` | 1 719 604 | 0.0 | 13.6 | (118,115,127) | 190 | USABLE ✅ eyes | Catwalk build + a figure at the vanishing point (2 citations) |
| 17 | `gn_menu_main.png` | **27 976** | 0.0 | 80.8 | (116,116,126) | 49 | USABLE ✅ eyes | "Main menu works: Play / Open Settings / Quit, legible" (17 citations) |
| 18 | `gn_calib_screen.png` | **56 091** | 51.8 | 54.7 | (88,88,90) | 56 | USABLE ✅ eyes | "Calibration screen renders, and shows its own two defects — text clipped at left edge, tick strip illegible" (22 citations) |

**Tally: 1 BROKEN · 7 QUESTIONABLE (overlay-contaminated) · 10 USABLE.**

⚠ `eyes:NO` = **not eyeballed.** Classified from family metrics plus three eyeballed
siblings that were clean. Per this project's convention these are `UNVERIFIED` by eye and
must not be quoted as "confirmed by inspection."

**Eyes were used, not just metrics, and they changed two verdicts.** Metrics alone would
have condemned the entire `homedawn` and `towernight` families — eight files averaging
rgb(110–240, 47–188, 9–82), i.e. glaring orange, `NB 0.0`. Opening them shows dense, correct,
legible interiors. That orange is the **default Unreal checkerboard**, i.e. it is *the level's
defect*, faithfully recorded. A metrics-only sweep would have deleted the project's best
material evidence as "blown out."

---

## 2. What the eyes actually found in the 13 inspected files

| File | `ORIGIN(0,0)` label | Debug lines / grid | Bounds box | Geometry underneath |
|---|---|---|---|---|
| `parknight_01` | **yes** | orange splines | – | foliage, lamp, path, railing |
| `parknight_02` | **yes** | ground grid | – | **none** |
| `parknight_03` | no | heavy spline web | – | lamps/railing, top third only |
| `parknight_04` | **yes** | orange splines | – | textured snow ground, boulder, trees |
| `factory_01` | **yes** | yellow navmesh | – | dense machinery, red gantry |
| `factory_02` | **yes** | – | – | diamond-plate wall, legible |
| `factory_03` | no | yellow navmesh | – | shelving, crate, hanging lamp |
| `factory_04` | **yes** | – | **yes** | whole building, skyline |
| `homedawn_01` | no | no | – | interior corner, checkerboard |
| `towernight_01` | no | no | – | steel, catwalks, stairs |
| `towernight_04` | no | one hairline | – | catwalk, railing, figure |
| `gn_menu_main` | no | n/a | n/a | full widget tree |
| `gn_calib_screen` | no | n/a | n/a | full widget tree |

All 18 frames carry the editor axis gizmo in the corners (X/Y/Z bottom-left, `X-> Y->`
bottom-right). That is chrome in every capture of this set, affects no claim, and is
deliberately **not** treated as disqualifying.

**`gate_parknight_02_close_texture.png` is the textbook case.** Its entire surviving content
is: a faint debug ground grid, the `●ORIGIN(0,0)` actor label, the two gizmos, and one
one-pixel-wide orange lamp streak. Every visible mark is **tool overlay**. There is no scene
in it at all. This is precisely the hazard named in the task — overlay draws regardless of
exposure, so a dead frame reads as non-empty.

**The audit's own contamination list is incomplete.** `level_visual_audit_2026-10-01.md:112`
records the `ORIGIN` label in only two files ("at least `gate_parknight_04_exterior.png` and
`gate_parknight_02_close_texture.png`"). Eyes find it in **six**: those two plus
`parknight_01`, `factory_01`, `factory_02`, `factory_04`. The finding was directionally
right and numerically low — it undercounted by 4 of 6. It should be widened, not deleted.

---

## 3. Does any doc lean on a broken image as proof?

**No doc leans on the one truly broken image.** `gate_parknight_02_close_texture.png` has
**4 citations**, all in `level_visual_audit_2026-10-01.md` — lines 44, 112, 349, 411 — and in
every one it is the **subject of the finding**, i.e. cited *as* broken evidence. It backs no
positive claim. That document is honest.

**But one doc does lean on a contaminated image as proof, and that is the finding with teeth.**

> `gate_parknight_04_exterior.png` — 4 citations, `level_visual_audit_2026-10-01.md`
> lines **108, 112, 114, 355**.
> Lines 113–115 and 355 use it to support a **structural product defect**:
> *"the ground plane ends in mid-air… This is a world-edge / void leak, and it is the most
> visible structural defect in the park."*

The image carries the `ORIGIN` actor label and orange spline debug lines. Under the rule this
project has already adopted — *"any image showing those labels is disqualified as scene
evidence"* — it cannot carry that claim. **A defect finding is currently resting on an
image the project has already ruled inadmissible.**

This is worse than the empty frame, in one specific way: the empty frame is *known* bad and
nobody is leaning on it, while the contaminated frame is **load-bearing for the single most
visible structural defect claimed in the project** and its inadmissibility has not been
connected to it.

Citation counts for the rest (context, not defects): `gn_calib_screen.png` **22**,
`gn_menu_main.png` **17** — both inspected, both clean, both load-bearing and correct.
`homedawn_01` 6, `towernight_01` 6, `towernight_02` 3. The four `factorynight` frames and
three of four `parknight` frames are **cited nowhere** — they are committed but inert, which
is why nobody noticed the overlay in them.

---

## 4. ⛔ The caveat that governs every number in this file: under-exposure is NOT emptiness

`Research/CAPTURE_EXPOSURE_ARTIFACT.md` (65 lines, read in full this session) is decisive
and must be applied before any "too dark → broken" verdict:

- `r.DefaultFeature.AutoExposure` is **ON**. `CaptureViewport` renders **one instantaneous
  frame**. The exposure system has not converged. *"The first frames after a camera move or a
  light change render the PREVIOUS adaptation state."*
- Measured proof in that file: the **same camera pose** produced **934 004 B** unadapted
  ("black void") and **2 336 564 B** settled ("readable night"). The park lighting **was
  never broken**.
- It explicitly voids *"Factory interior ~95 % black at eye level"* as an artifact.
- Its protocol: hold the camera, let the editor tick ≥10 s **or** take 3+ successive
  captures, use the **last** one.

**So a near-black frame in a night game is not automatically broken.** `parknight_01`
(NB 62.3 %) and `parknight_03` (NB 69.2 %) are *under-exposed captures of real geometry* —
I could see foliage, lamps, railings and a log in both. Judging them broken on `NB` alone
would repeat the exact error the exposure file was written to end.

### The discriminator, derived from the sweep's own population

The sweep's six lowest-`UniqueColors` rows are the captures everyone already agrees are empty,
and they are unmistakable:

| File | cols | FLAT | NB | avgRGB |
|---|---|---|---|---|
| `fac_shelf.png` | 18 | 100 | 99.9 | **(0,0,0)** |
| `clean2_L_ParkNight.png` | 21 | 100 | 100 | **(0,0,0)** |
| `clean_L_ParkNight.png` | 22 | 100 | 100 | **(0,0,0)** |
| `park_a_up.png` | 22 | 99.9 | 99.9 | **(0,0,0)** |
| `settle_f5.png` / `settle_f6.png` | 24 | 100 | 100 | **(0,0,0)** |

`gate_parknight_02_close_texture.png` — **cols 48, FLAT 99.8, avgRGB (1,0,0)** — sits in
that same cluster, marginally less extreme. That is quantitative confirmation, from the
instrument, that the known-bad frame is *empty* and not merely *dark*.

Contrast the under-exposed pair: `parknight_01` **cols 134**, `parknight_03` **cols 237**.

> ### Rule
> **`FlatPct` and `UniqueColors` separate emptiness from under-exposure. `NearBlackPct` does not.**
> Empty ⇔ `avgRGB ≈ (0,0,0)` **and** `FlatPct ≥ 99` **and** `cols` in the tens.
> Under-exposed ⇔ `cols` in the hundreds **and** `FlatPct < 90`, with readable structure.
> A night-game frame at `NB 60–70` with 130–240 colours is a **lighting/exposure verdict**,
> not a capture failure — and this project's own history says the lighting verdict is wrong.

**Residual, and it cannot be retired from disk:** the exposure file's settle check requires
3 successive captures at one pose. These are **single** captures, and nothing on disk records
whether the settle protocol was followed for any of the 16 `gate_*` frames. Whether they are
*deterministically* reproducible is **`UNVERIFIED`** for all 18.

---

## 5. Defects found in the sweep instrument itself

Four, and two of them would have produced a wrong answer from a naive join.

1. **`NEAR-BLACK` never fires below ~92 %.** Across all 289 rows the flag appears at
   92.4 / 94.5 / 97.3 / 97.4 / 98 / 98.8 / 99.9 / 100 %. So `parknight_01` (62.3 %) and
   `parknight_03` (69.2 %) sail through **unflagged**. The threshold is tuned for daylight
   captures and is far too loose for a night game.
2. **`FEWCOLORS` is a dead flag: 0 rows of 289.** Positive control: `FLAT`, `NEAR-BLACK` and
   `TINY` all parsed correctly from the same column (20 / 27 / 13 rows), so the column is
   readable and the zero is real — yet it is the flag that *would* have caught #1. Ironically
   the one instrument that discriminates emptiness from darkness **does not fire**.
3. **Every tracked image appears twice in the sweep**, once under `Research\evidence\` and
   once under `Saved\shots\`. For the 16 `gate_*` files the two rows are metric-identical
   (genuine copies). **For the two UI renders they are different files** — see below.
4. **⚠ `gn_menu_main.png` and `gn_calib_screen.png` exist in two places with DIFFERENT
   CONTENT.** Measured directly (`Get-FileHash` + pixel sampling, not from the CSV):

   | File | `Research\evidence\` (committed) | `Saved\shots\` (gitignored) |
   |---|---|---|
   | `gn_menu_main.png` | **27 976 B**, sha `4022752D…`, avg (115,115,125) | 28 672 B, sha `A80AC8AB…`, avg **(9,8,13)** |
   | `gn_calib_screen.png` | **56 091 B**, sha `CC8D1BC1…`, avg (90,90,92) | 52 796 B, sha `850254EA…`, avg (57,58,59) |

   The committed copies are the **good** renders. The near-black `Saved\shots\gn_menu_main.png`
   (avg 9,8,13) is a **worse** frame sitting in the scratch directory.
   **This audit's own first pass got this wrong** — joining on bare filename and taking the
   first row reported the committed menu as 28 672 B / avg (9,8,13). The corrected table in §1
   joins on **full path** and reconciles 18/18 against disk bytes. **Any future sweep that
   joins on filename will silently report the wrong file.**

---

## 6. Prioritised fix list

Nothing below deletes an image. This project's convention is **mark, don't delete** — a
retracted claim is preserved *as* a retraction (`docs/topic/known-false-claims.md`).

### P1 — do these first

| # | Action | Target | Why |
|---|---|---|---|
| 1 | **Annotate, do not re-shoot yet.** Add a retraction block beside the "ground plane ends in mid-air" finding at `level_visual_audit_2026-10-01.md:113-115` and `:355` recording that `gate_parknight_04_exterior.png` is overlay-contaminated and **cannot** carry that claim on its own. | `gate_parknight_04_exterior.png` | Only place a doc leans on a contaminated image as proof of a product defect. Cheap, honest, unblocks nothing falsely |
| 2 | **Re-capture the park exterior** with the overlay off — actor labels disabled, spline/navmesh debug off, no show-flag debug. Then re-verify the ground-plane finding against the clean frame and either **confirm** it or **retract** it. | `gate_parknight_04_exterior.png` | It is the project's single most-visible claimed structural defect, and its only evidence is inadmissible. Highest value per minute |
| 3 | **Re-capture the park close-texture shot** properly lit (settled exposure, per §4: hold pose, tick ≥10 s, take 3, use the last). | `gate_parknight_02_close_texture.png` | The one unambiguously empty committed render. Keep the file; add a caption that it is a failed capture and mark the old claim retracted |

### P2 — cheap, no editor needed

| # | Action | Target |
|---|---|---|
| 4 | Widen the existing contamination finding at `level_visual_audit_2026-10-01.md:105-112` from 2 files to the **6** confirmed by eye (`parknight_01`, `parknight_02`, `parknight_04`, `factory_01`, `factory_02`, `factory_04`). Preserve the original narrower wording as a retraction per convention | `level_visual_audit_2026-10-01.md` |
| 5 | Annotate the four uncited `factorynight_*` frames and the two uncited `parknight_01`/`03` as "committed, overlay-contaminated, uncited — inert." Nobody is leaning on them, so this is documentation only | 6 files |
| 6 | Fix the sweep: **lower `NEAR-BLACK` to ~70 %, revive or delete `FEWCOLORS`** (0/289, and it is the flag that matters), and **join on full path, not filename** | `_staging\image_sweep.csv` + its generator |
| 7 | Decide the `Saved\shots\` duplicate: either delete the stale copies or rename them `*.wip.png`. Two different files under one name across a gitignored boundary is a trap that already caught this audit | `Saved\shots\gn_menu_main.png`, `gn_calib_screen.png` |

### P3 — the capture protocol itself

| # | Action |
|---|---|
| 8 | Write the overlay-off + exposure-settled protocol into `docs/topic/rendering-and-dlss.md` or a sibling, and **apply it to all future captures**. Eight of 18 committed renders — the entire park and factory families — are contaminated, which is a systematic capture-method failure, not eight unlucky shots |
| 9 | Eyeball the 5 `eyes:NO` files (`homedawn_02/03/04`, `towernight_02/03`) and promote or demote their class. Metrics and sibling evidence say USABLE; that is inference, not inspection |
| 10 | Consider `r.DefaultFeature.AutoExposure=False` — already proposed at `CAPTURE_EXPOSURE_ARTIFACT.md:58-65` and still not done. It would make every future capture deterministic and retire this entire class of false positive |

---

## 7. One-line summary

Of **18** committed renders, **1** is a genuinely empty capture, **7** are overlay-contaminated
and therefore inadmissible as *player-view* evidence (though 6 of the 7 still honestly show the
geometry they were shot for), and **10** are clean and correctly cited. **No document leans on
the broken image as proof — but one leans on a contaminated image to prove the project's most
visible structural defect**, and that is the item to fix first.
