# Home and Tower read washed out: the census, and what it actually says

Follows `Research/checkerboard_gone_all_levels_2026-10-02.md`, which measured the symptom and
named a target. This is the measurement of the cause. Read-only census — nothing was changed.

`_staging/census_lights.py` → `_staging/light_census.json`, run across all four levels.

## The census

| level | lights | interior intensities | light colour |
|---|---|---|---|
| **Home** | 10 | 8 point lights: **300, 200, 180, 150, 140, 120, 90, 70** | **every one `255/133/46`** |
| **Tower** | 12 | 8 point **400…120**, 2 spot **1200, 900** | **every one `255/133/46`** |
| **Factory** | 20 | 7 point @ **7000**, 4 point @ 900, 2 spot @ 900 | red `255/20/13` **and** orange `255/158/64` |
| **Park** | 13 | — | — |

Read against the gate's per-frame mean luminance: Home **139–150**, Tower **136–141**,
Factory **20–39**, Park **9–30**.

## The finding, and it is the opposite of "Home is over-lit"

**Factory's lights are 20–100× stronger in absolute intensity than Home's — 7000 against 70–300
— and Factory renders four times darker.** So this is not an intensity problem in the sense
that "turn the lights down" describes. Something else is doing the work, and the census says
what:

**1. Hue variety is the difference.** Factory carries two distinct fixture colours — a saturated
red `255/20/13` and an amber `255/158/64` — and its result is a scene with colour contrast.
**Every interior fixture in Home and in Tower is `255/133/46`.** Not "mostly", not
"approximately": the same saturated amber, on all eight point lights in Home and on all eight
points plus both spots in Tower. A room lit only by one hue at that saturation has no colour
left anywhere — every surface lands in the same amber band, which is exactly what the renders
show.

**2. `255/133/46` is not a light colour, it is a colour choice.** That is a strong orange,
roughly 2500 K pushed much further. A warm incandescent interior should sit nearer
`255/200/150`. The current value is why the image reads as a single wash rather than as a lit
room with warm bulbs in it.

**3. There is no post-processing anywhere.** All four levels have exactly one
`PostProcessVolume_0`, `unbound=True`, **with zero overrides enabled**. So the level is doing
nothing about exposure, contrast, saturation, vignette, or white balance — the exact levers
that turn "bright" into "night". An unbound volume with no overrides is the same as no volume,
and it is the cheapest possible place to make this game look like a night game.

That last point is the real finding. **The intensity numbers were the first thing I reached for
and they are the wrong lever.** Scaling Home's 300 down to 150 would halve the amber wash and
leave the scene with the same single hue, the same filled shadows and the same absence of
contrast. The colour and the post-process are what carry this.

## What the fix should be, and why in that order

1. **Desaturate the interior fixture colour.** `255/133/46` → roughly `255/200/150`. This
   restores hue separation between lit and unlit surfaces without dimming anything, and it is
   the single change that most directly attacks "everything is orange".
2. **Enable real post-process overrides** on the existing unbound `PostProcessVolume_0` in both
   levels — exposure compensation down, vignette up, and a deliberate contrast/saturation
   setting. This is where "night" comes from, and it is currently unwired in all four levels.
3. **Only then** trim interior point/spot intensity, if the re-capture still needs it.

## What is NOT claimed, and the measurement that closes it

`frac_clipped` is 0.17 %–1.40 % on the Home and Tower frames, so these are **not** clipped. The
scene is genuinely bright and low-contrast, and `exposure_settled: True` proves auto-exposure
has already converged — so **lowering auto-exposure is not the fix**, and reaching for it would
flatten the scene without darkening it.

The change is `UNVERIFIED` until a re-capture moves the number. The gate that decides it is the
same per-frame mean luminance, with **Home and Tower judgeable frames landing at ~20–40** rather
than ~140. A change that only makes the images "look moodier" without moving that figure has
not worked, and the sidecar is the instrument that says so.

## Two instrumentation notes

- **The first census pass returned structure with no measurements** — light counts came back
  (Home 10, Tower 12, Factory 20, Park 13) and every intensity read `I=n/a`, every colour
  `rgb=?`. The cause is `AGENTS.md` §2.5 contract #4: light properties live on the
  **component**, not the actor. My `try/except` swallowed it into a plausible-looking table. A
  census with no measurements in it is worse than no census, because it reads as a result.
- `get_actor_location()` returns a `Vector` that is **not iterable** in 5.8 Python and killed
  the script before it printed anything; `.x`/`.y`/`.z` is required.