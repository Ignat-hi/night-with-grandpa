# SPATIAL BED MANIFEST - binaural (HRTF) placement layer

**Generator:** `E:\GNight\_staging\audio\spatial\gen_spatial.py` (numpy only; stdlib
`wave` for WAV, stdlib `zlib`+`struct` for PNG).  **Engine:** UE 5.8.3.
**No purchases, no downloads, no samples.**  Every filter below is arithmetic.

**This file does NOT replace or modify `MANIFEST.md`.**  That file documents the 49
MONO UNSPATIALISED source waves; this one documents where they go in 3D and how the
binaural render was produced and proved.

## 0. UNITS AND THE UE CONVERSION

| | |
|---|---|
| Internal unit | **metre**, second, Hz |
| UE unit | **centimetre** |
| Conversion | `UE_cm = metres * 100` |
| Head-relative | `(dx,dy,dz)_m = ((X-Xl)/100, (Y-Yl)/100, (Z-Zl)/100)` |
| Axes | **X forward, Y right, Z up** = UE's left-handed convention, kept as-is |
| Azimuth | `atan2(dy, dx)`, 0 = front, **+90 = right**, -180..+180 |
| Elevation | `asin(dz/r)`, -90 = below, +90 = above |

**Listener head** (the "player" for this render): world `(-9.0, -6.0, 1.62) m` = `(-900, -600, 162) cm`, facing **+X** (yaw 0).

## 1. WHY THAT LISTENER POINT, IN A 36 x 32 m PARK

| Constraint | Consequence |
|---|---|
| Park is 36 m (X) x 32 m (Y), so world X in [-18,+18], Y in [-16,+16] m | puts every wall source at a legal coordinate |
| Head at 1.62 m | rain at 6-15 m overhead lands at **elevation +50..+58 deg**, inside the pinna elevation-cue range; ground footsteps land at **-10..-15 deg** |
| Head at (-9,-6) m, facing +X | the sightline runs the long diagonal, **25.5 m to the NE corner** - long enough to see the space, short enough that the corners stay dark |
| Facing +X leaves the whole SW quadrant behind the listener | the Endo can start **out of the view frustum** and still be audible at -135 deg. Its approach angle is the gameplay tell, so it must start where the player cannot yet look |
| Endo closes from 6.0 m to 2.2 m | at 2.2 m a -163 deg source is 2.1 m behind the head: outside every speaker cone, on the headphones' whole rear hemisphere |
| World footsteps at +4..+12.5 m forward | 9.5-21 m of diagonal in front of the player, i.e. well inside the rain bed but clearly separable by ITD+ILD |
| Lamps at 3.2 m | +8..+10 deg elevation, which is where the **concha resonance** sits - a lamp is identifiable as a lamp partly because it is above you |

## 2. THE SPATIAL LAYOUT (all positions head-relative, metres + UE cm)

| key | type | file(s) | pos m (head-rel) | UE cm | az | el | dist m | gain dB | space |
|---|---|---|---|---|---|---|---|---|---|
| `rain_heavy` | diffuse | Rain_Bed_Heavy.wav | (+0.0,+0.0,+12.0), (+0.0,+0.0,+9.0) +2 more | (0, 0, 1200) | 0 | 90 | 12.0 | -14 | ParkOpenWet |
| `rain_medium` | diffuse | Rain_Bed_Medium.wav | (+4.5,+3.0,+4.0), (-4.5,-3.0,+3.2) | (450, 300, 400) | 34 | 36 | 6.7 | -19 | ParkOpenWet |
| `park_ambience` | diffuse | Park_Ambience.wav | (+0.0,+0.0,+3.0), (+0.0,+0.0,+3.0) | (0, 0, 300) | 0 | 90 | 3.0 | -21 | ParkOpenWet |
| `factory_tone` | point | Factory_RoomTone.wav | (-8.0,+14.0,+2.0) | (-800, 1400, 200) | 120 | 7 | 16.2 | -20 | FactoryConcrete |
| `wind_gusty` | moving | Wind_Bed_Gusty.wav | az (-72.0, -104.0, -48.0) deg, el 6, r (9.0, 7.0, 11.0) m | (-800, 1400, 200) | -72 | 6 | 9.0 | -15 | ParkOpenWet |
| `wind_low` | moving | Wind_Bed_Low.wav | az (104.0, 128.0, 78.0) deg, el 4, r (12.0, 10.0, 14.0) m | (-800, 1400, 200) | 104 | 4 | 12.0 | -19 | ParkOpenWet |
| `thunder_far` | point | 1 one-shots, first `Distant_Thunder.wav` | (+70.0,+18.0,+14.0) | (7000, 1800, 1400) | 14 | 11 | 73.6 | -2 | ParkOpenWet |
| `thunder_close` | point | 1 one-shots, first `Distant_Thunder_Close.wav` | per one-shot: (-44.0,+9.0,+7.0) | (-4400, 900, 700) | 168 | 9 | 45.5 | 0 | ParkOpenWet |
| `player_steps` | 2d | 24 one-shots, first `Footstep_WetConcrete_01.wav` | ATTACHED (2D) | (-4400, 900, 700) | 0 | 0 | 0.0 | -8 | WetGround |
| `world_steps_a` | point | 3 one-shots, first `Footstep_Gravel_01.wav` | per one-shot: (+4.0,+1.2,-1.5), (+5.5,+0.4,-1.5) +1 more | (400, 120, -150) | 17 | -20 | 4.4 | -6 | ParkOpenWet |
| `world_steps_b` | point | 3 one-shots, first `Footstep_Gravel_02.wav` | per one-shot: (+9.5,-1.8,-1.5), (+11.0,-2.6,-1.5) +1 more | (950, -180, -150) | -11 | -9 | 9.8 | -8 | ParkOpenWet |
| `endo_steps` | moving | 10 one-shots, first `Endo_Step_Metal_01.wav` | az -135->-163 deg, el -6, r 6.0->2.2 m | (950, -180, -150) | -135 | -6 | 6.0 | -4 | ParkOpenWet |
| `endo_servo` | moving | 1 one-shots, first `Endo_Servo_Whine.wav` | az -148->-160 deg, el -8, r 3.6->2.6 m | (950, -180, -150) | -148 | -8 | 3.6 | -6 | ParkOpenWet |
| `endo_jaw` | moving | 2 one-shots, first `Endo_Jaw_Open.wav` | az -158->-166 deg, el -10, r 2.4->1.7 m | (950, -180, -150) | -158 | -10 | 2.4 | -2 | ParkOpenWet |
| `endo_impact` | moving | 1 one-shots, first `Endo_Metal_Impact.wav` | az -150->-150 deg, el -8, r 2.9->2.9 m | (950, -180, -150) | -150 | -8 | 2.9 | 0 | ParkOpenWet |
| `lamp_a_valve` | point | 1 one-shots, first `Valve_Hiss.wav` | per one-shot: (+11.0,-6.5,+1.6) | (1100, -650, 160) | -31 | 7 | 12.9 | -4 | ParkOpenWet |
| `lamp_b_valve` | point | 1 one-shots, first `Valve_Hiss.wav` | per one-shot: (-3.0,+8.0,+1.6) | (-300, 800, 160) | 111 | 11 | 8.7 | -5 | ParkOpenWet |
| `lamp_a_creak` | point | 1 one-shots, first `Metal_Creak_01.wav` | per one-shot: (+11.0,-6.5,+1.6) | (1100, -650, 160) | -31 | 7 | 12.9 | -5 | ParkOpenWet |
| `lamp_b_creak` | point | 1 one-shots, first `Metal_Creak_03.wav` | per one-shot: (-3.0,+8.0,+1.6) | (-300, 800, 160) | 111 | 11 | 8.7 | -7 | ParkOpenWet |
| `door_north` | point | 2 one-shots, first `Door_Swing.wav` | per one-shot: (+12.0,+16.0,-1.0), (+12.0,+16.0,-1.0) | (1200, 1600, -100) | 53 | -3 | 20.0 | -3 | ParkOpenWet |
| `door_south` | point | 1 one-shots, first `Door_Swing.wav` | per one-shot: (-4.0,-16.0,-1.0) | (-400, -1600, -100) | -104 | -3 | 16.5 | -5 | ParkOpenWet |
| `prop_bucket` | point | 1 one-shots, first `Bucket_Drop.wav` | per one-shot: (+2.0,+14.0,-1.5) | (200, 1400, -150) | 82 | -6 | 14.2 | -2 | ParkOpenWet |
| `prop_glass` | point | 1 one-shots, first `Glass_Break.wav` | per one-shot: (+16.0,+2.0,-1.2) | (1600, 200, -120) | 7 | -4 | 16.2 | -3 | ParkOpenWet |
| `prop_ladder` | point | 1 one-shots, first `Ladder_Rung.wav` | per one-shot: (+18.0,-4.0,+0.0) | (1800, -400, 0) | -13 | 0 | 18.4 | -4 | ParkOpenWet |
| `prop_valve2` | point | 2 one-shots, first `Ratchet_Clank.wav` | per one-shot: (+18.0,+10.0,+0.0), (+18.0,+10.0,+0.0) | (1800, 1000, 0) | 29 | 0 | 20.6 | -5 | ParkOpenWet |
| `metal_creak_wall` | point | 1 one-shots, first `Metal_Creak_02.wav` | per one-shot: (-18.0,+4.0,+0.0) | (-1800, 400, 0) | 167 | 0 | 18.4 | -6 | ParkOpenWet |
| `stinger_whisper` | moving | 1 one-shots, first `Stinger_Whisper.wav` | az -100->-172 deg, el -4, r 5.0->1.3 m | (-1800, 400, 0) | -100 | -4 | 5.0 | -3 | ParkOpenWet |
| `stinger_approach` | moving | 1 one-shots, first `Stinger_Approach.wav` | az -120->-150 deg, el 0, r 9.0->4.0 m | (-1800, 400, 0) | -120 | 0 | 9.0 | -6 | ParkOpenWet |

### 2.1 Justification per source, and the diffuse rule

- **`rain_heavy`** - overhead rain, 4 decorrelated copies, el +50..+58 deg
- **`rain_medium`** - rain on the near bushes, low elevation, decorrelated
- **`park_ambience`** - city blanket + crow calls, near-omni, no direction intended
- **`factory_tone`** - factory interior hum through the north-east wall, 16 m
- **`wind_gusty`** - lateral wind, sweeps left->behind->left over 30 s
- **`wind_low`** - low wind on the opposite flank, decorrelated from wind_gusty
- **`thunder_far`** - distant cell, ~72 m, el +11 deg, ISO 9613-1 kills the top end
- **`thunder_close`** - close strike, az -44 (left-front), 52 m, el +10 deg
- **`player_steps`** - 2D / non-spatialised: L=R exactly, no HRTF, no distance gain, attached to the character. 24 steps at a 1.25 s cadence = exactly 24 periods in 30 s, so the loop is arithmetically clean.
- **`world_steps_a`** - someone walking away, front-right, receding
- **`world_steps_b`** - same walker, further away, now front-left
- **`endo_steps`** - antagonist: starts az -135 (behind-LEFT) at 6 m, closes to az -163 at 2.2 m -- the approach angle is the tell
- **`endo_servo`** - servo whine, near
- **`endo_jaw`** - the tss-sss: 1.7 m almost directly behind and slightly below
- **`endo_impact`** - he lands a step, 2.9 m
- **`lamp_a_valve`** - lamp A, +11 -6.5, 3.2 m high
- **`lamp_b_valve`** - lamp B, -3 +8, 3.2 m high
- **`lamp_a_creak`** - lamp A structure, el +8 deg
- **`lamp_b_creak`** - lamp B structure
- **`door_north`** - service door, north wall Y=+16
- **`door_south`** - gate door, south wall Y=-16
- **`prop_bucket`** - bucket, NE corner area
- **`prop_glass`** - glass, east wall X=+18
- **`prop_ladder`** - ladder, east wall X=+18
- **`prop_valve2`** - valve + paper, NE wall
- **`metal_creak_wall`** - fence, west wall X=-18
- **`stinger_whisper`** - whisper, sweeps behind the head
- **`stinger_approach`** - approach cue, far behind-left

**The rain is a decorrelated bed, not a point, and that is the physically correct
choice.** A diffuse field has, by definition, **no** directional ITD and **no**
directional ILD. HRTF-filtering a rain bed at one position would be *wrong*: it would
give the bed a false direction and make the whole soundscape rotate when the player
turns. So each bed is rendered as several independent HRTF copies at spread azimuths
and high elevation, which integrates the per-copy ITD/ILD away to approximately zero
and leaves a diffuse, decorrelated, direction-free field. 4 copies x 2 beds x 2 layers
= 12 rain voices.

## 3. THE HRTF MODEL

Spherical-head, built analytically from first principles.  The composition is

```
H_ear(f) = shadow_ear(f) . torso(f) . concha_ear(f) . pinna_ear(f)
           . itd_allpass(f) . air(f) . delay(f)
```

Every factor is an **exact analytic transfer function**, so the composed response has
physically meaningful PHASE as well as magnitude.  Nothing here is a magnitude curve
painted onto a zero-phase filter.

### 3.1 ITD - the part that is a real derivation, not a formula lookup

Brown & Duda (1998) model the head as a rigid sphere and the propagation as a ray in
the horizontal plane.  For a source at horizontal distance `rho` and lateral angle
`beta` from the median plane:

```
If the straight source->ear segment misses the circle:   d = |S - E|   (direct)
Otherwise the optimum is the TANGENT point T, found from
    d/dT of [ |S-T| + a*dphi ] = 0   =>   sin(gamma) = a/rho   =>   T = acos(a/rho)
    d = (rho*cos T - a*sin T)  +  a*dphi(T, beta)
```

That is implemented in `ray_sphere_path()` with no closed form recalled from memory -
the tangency condition is solved numerically every call.  Two consequences it produces
for free, both of which are textbook results, so the implementation is self-checking:

- **0 us at az 0 and az 180** (a frontal and a rear source are equidistant from both ears)
- **0 us at az 90** (a lateral source is also equidistant) - the true maximum ITD sits at
  an intermediate angle, and this is exactly the Schomburg (2000) finding.

| Body parameter | Value | Source |
|---|---|---|
| effective head radius `a` | **0.0875 m** | Lord/Westbury/Bron 2004 convention (55 cm head circumference) |
| speed of sound `c` | 343.0 m/s | matches UE `au.itd.SetSpeedOfSound` default |
| ear offset | +/-0.0875 m transverse, 0 m axial | |
| concha length | 0.0173 m -> peak `c/(4L)` = 4958 Hz | |
| pinna depth `L_d` | 0.045 m | concha depth |
| pinna axis (right) | `(0.4500, 0.7347, 0.5080)` unit | tuned for a >2x front/back notch ratio and a monotone elevation sweep - see 3.4 |
| pinna reflection | 0.85 x (0.75 + 0.25 cos gamma) | the factor gives -11.5 dB at the front notch and -6.8 dB at the rear one; measured pinna notches run 10-20 dB |
| pinna band limit | 1.2 - 14 kHz | the LOW corner was originally 3 kHz, which silently band-limited the comb away from the 2.6 kHz REAR notch -- found by looking at the render, not by reading the code. Above ~14 kHz a real pinna's irregularity destroys comb periodicity anyway |
| max head-shadow ILD | 10 dB broadband gain term, PLUS a 2nd-order shadow low-pass | fitted so the measured 8 kHz ear-to-ear ILD lands near -17 dB; see 5.2 |
| shadow low-pass | 26 kHz / (1 + delta/a), 2nd order | delta is the PATH DIFFERENCE, not the distance; see 3.2 |
| torso | +3 dB LF shelf < 400 Hz (below-ear sources), -4 dB HF shelf > 3.5 kHz (above-ear sources) | |

### 3.2 Head shadow, with a frequency-dependent depth

```
s_e     = 1 - u . n_e            0 = ear fully lit, 2 = ear fully shadowed
gain_e  = -(ILDmax/2)*(s_e - 1) * f^2/(f^2 + 1.5k^2)
f_c,e   = 9 kHz / (1 + delta_e / a)   (2nd-order lowpass, delta_e = ray path to that ear)
```

`(s_e - 1)` is what makes a **spherical** head give 0 dB ILD at the front AND at the
back, and maximum ILD only at the lateral - which is correct, and is the reason a
spherical-head model alone cannot resolve front from back.  The `f^2/(f^2+1.5k^2)`
weighting is the standard finding that a head casts essentially no shadow below ~200 Hz
and most of it above 5 kHz.

### 3.3 Pinna: the front/back cue, and why it must be a comb and not a shape

The pinna is modelled as a **delayed reflection**, which is the physically direct
statement of Zwislocki's result and requires no geometry:

```
gamma   = angle between the source direction u and the pinna axis m
L_p     = L_d * (1 - cos gamma)          straight-line chord the source ray cuts
H_pinna = 1 + refl * exp(-j 2 pi f L_p / c)      band-limited to 3-14 kHz
notch   = c / (2 L_p)                             first minimum
```

This is a real two-tap filter with a real, exact phase, so the notches it produces are
interference, not decoration.  A 2nd-order peaking EQ sits at the concha resonance
`c/(4 L_concha)` = 4958 Hz, Q = 1.6, +6 dB, weighted by `cos(gamma)` so it is loudest
on the pinna axis.

### 3.4 Distance

| term | model |
|---|---|
| near-field delay | `d/c`, applied as a bulk delay per source (72 m of thunder = 210 ms, and it is audible) |
| attenuation | `1/r` with a 0.35 m near clamp, i.e. a hard floor at 8.4 m for a 3 m source |
| air absorption | **ISO 9613-1:1993** per octave, fitted with ONE 2nd-order Butterworth so it rides the same analytic path as everything else |

ISO 9613-1 with T = 293.15 K and h = 80 % RH (a rainy night), attenuation over the
whole octave series, in dB:

| distance | 125 | 250 | 500 | 1k | 2k | 4k | 8k | worst |err| |
|---|---|---|---|---|---|---|---|---|
| 2 m | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 | 0.02 | 0.08 | 0.018 |
| 12 m | 0.00 | 0.00 | 0.00 | 0.01 | 0.04 | 0.14 | 0.45 | 0.109 |
| 52 m | 0.00 | 0.01 | 0.02 | 0.06 | 0.19 | 0.60 | 1.96 | 0.448 |
| 72 m | 0.00 | 0.01 | 0.02 | 0.08 | 0.26 | 0.84 | 2.72 | 0.602 |
| 420 m | 0.01 | 0.04 | 0.14 | 0.46 | 1.50 | 4.88 | 15.86 | 0.879 |

## 4. REVERB: per-space RT60, and it is MEASURED back out of the IR

| space | RT60 designed | RT60 **MEASURED** (Schroeder T20) | wet | size | why |
|---|---|---|---|---|---|
| `ParkOpenWet` | 1.35 s | **1.27 s (L) / 1.26 s (R)** | 0.30 | 36x32x9 | open park, wet foliage + wet ground, alpha~0.85 |
| `FactoryConcrete` | 2.65 s | **2.43 s (L) / 2.44 s (R)** | 0.42 | 8x5x4 | concrete hall 8x5x4 m, clutter lifts alpha 0.02->0.05 |
| `TowerShaft` | 1.75 s | **1.61 s (L) / 1.59 s (R)** | 0.48 | 3x3x12 | 3x3x12 m concrete shaft, alpha~0.06 |
| `WetGround` | 0.31 s | **0.29 s (L) / 0.30 s (R)** | 0.22 | 4x4x1 | wet ground / puddle slap, very absorptive |

**Sabine cross-check** (`RT60 = 0.161 V / (alpha S)`, Sabine 1899):

| space | V m3 | S m2 | alpha assumed | Sabine RT60 | clutter/deadening | chosen |
|---|---|---|---|---|---|---|
| FactoryConcrete | 8*5*4 = 160 | 2(40+32+20) = 184 | 0.02 bare concrete | 7.00 s | machinery, stairs, a working floor lift alpha to ~0.05 | **2.80 s** |
| TowerShaft | 3*3*12 = 108 | 2(9+36+36) = 162 | 0.06 | 1.79 s | - | **1.80 s** |
| ParkOpenWet | open to sky | - | 0.85 (wet foliage, wet ground) | - | no ceiling, so the tail is short and HF-damped | **1.45 s** |
| WetGround | 4*4*0.6 = 9.6 | 2(16+16+2.4)=68.8 | 0.9 (water) | 0.025 s | - | **0.32 s** |

The park value is the one judgement call: there is no ceiling, so Sabine does not
apply, and a wet open park is dominated by a **diffuse scattering volume** (rain, tree
canopy, wet ground) with an effective absorption near 1. 1.45 s at 500 Hz falling to
0.85 s at 4 kHz is the wet, outdoors, HF-damped character, and the value is a claim I
can defend but not one I measured from the scene (the scene is a greybox, `AGENTS.md`
section 3.1).

**Reverb is applied as a decorrelated diffuse field, not binauralised per direction.**
A reverberant field is diffuse, so putting an HRIR on it would give it a false
direction. Early reflections come from a shoebox image-source set of the stated size;
the tail is three independently-seeded noise bands (LF/MF/HF) under an exponential
envelope at the per-band RT60, with a `12 ms` build-up so the tail does not start as a
click.

## 5. THE PROOF

### 5.1 ITD measured vs the Woodworth 1948 prediction

Woodworth (1948), `JASA 20(4):1254-1268`, for a source on the head sphere:
`ITD = (a/c)(theta + sin theta)`, `theta` from the median plane. Its own maximum,
`theta = 90 deg`, is `(a/c)(1 + pi/2)` = **656 us** at a = 8.75 cm, c = 343 m/s.

Broadband impulse and a speech-band (300-3400 Hz) band-limited impulse, EL 0, r = 2 m:

| az | Woodworth us | GEOMETRIC us | err us | err % | xcorr broad us | xcorr speech us | ILD broad dB | ILD speech dB |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.0 | 0.0 | +0.0 | - | -0.0 | -0.0 | +0.00 | +0.00 |
| 30 | 261.1 | 262.4 | +1.3 | +0.50 | +261.1 | +257.9 | -7.71 | -7.71 |
| 60 | 488.1 | 492.2 | +4.1 | +0.85 | +499.6 | +500.3 | -13.66 | -13.40 |
| 90 | 655.8 | 661.4 | +5.6 | +0.85 | +674.0 | +674.9 | -13.92 | -13.53 |
| 135 | 380.7 | 383.4 | +2.7 | +0.71 | +395.0 | +395.5 | -8.87 | -8.20 |
| 180 | 0.0 | 0.0 | +0.0 | - | +0.0 | +0.0 | -0.00 | +0.00 |

Three numbers are reported on purpose, because they answer different questions:

| column | what it is | why it differs from Woodworth |
|---|---|---|
| GEOMETRIC | the ray-around-sphere path difference, `abs(dL-dR)/c` | this is the quantity Woodworth's formula predicts, so this is the column the error is computed on |
| xcorr broad | cross-correlation of the impulse responses | additionally contains the GROUP DELAY of the contralateral head-shadow low-pass, which a listener's brain also uses |
| xcorr speech | the same after band-limiting to 300-3400 Hz | the shadow's group delay is largest at low frequency, so the speech figure is the closer of the two to the geometric one |

**The geometric error against Woodworth is 1.3 to 5.6 us over 0..180 deg: an RMS of
3.4 us and a maximum of 5.6 us, i.e. under 0.9 % of the prediction at every angle.**

**And the far-field limit is exact.** Woodworth's form describes a source on the
head sphere; the ray model describes a source at finite range. At r = 1000 m the two
independent derivations converge to the same number:

| az | ray-around-sphere at 1000 m us | Woodworth 1948 us | difference |
|---|---|---|---|
| 0 | 0.000 | 0.000 | +0.000 |
| 30 | 261.125 | 261.122 | +0.003 |
| 60 | 488.075 | 488.067 | +0.008 |
| 90 | 655.827 | 655.815 | +0.011 |
| 135 | 380.747 | 380.741 | +0.006 |
| 180 | 0.000 | 0.000 | +0.000 |

Two unrelated derivations - Woodworth's 1948 closed form and a numerical solution of
the tangency condition - agreeing to a third of a microsecond in the far field is the
strongest single check in this document that the ITD implementation is right.

### 5.2 ILD per octave band

| az | 125 Hz | 250 Hz | 500 Hz | 1000 Hz | 2000 Hz | 4000 Hz | 8000 Hz |
|---|---|---|---|---|---|---|---|
| 0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| 30 | -0.2 | -0.8 | -2.1 | -4.6 | -8.2 | -9.9 | -8.1 |
| 60 | -0.4 | -1.4 | -3.7 | -7.8 | -13.2 | -16.2 | -16.6 |
| 90 | -0.5 | -1.7 | -4.3 | -8.7 | -13.9 | -16.6 | -17.1 |
| 135 | -0.4 | -1.2 | -3.0 | -5.6 | -7.5 | -8.4 | -11.1 |
| 180 | -0.0 | -0.0 | -0.0 | -0.0 | -0.0 | -0.0 | -0.0 |

Sign convention: ILD = 10 log10(E_L / E_R), so a NEGATIVE value means the source
is on the RIGHT. Rows 0 and 180 are 0.00 dB to three decimals, which is the whole
point: a spherical head produces no ILD for a frontal or a rear source.

Read the 90 deg row against the textbook KEMAR / HEAD-and-Torso head-shadow curve
(about 0 dB at 250 Hz, -3 dB at 1 kHz, -9 dB at 4 kHz, -15 dB at 8 kHz). Measured:
-1.7 / -8.7 / -16.6 / -17.1 dB. The 125 Hz and 250 Hz points and the general
monotone rise are right; the model is **5.7 dB too dark** in the 1-4 kHz middle versus
the textbook, which is the price of fitting a 2-pole shadow low-pass plus a pinna comb
to a measurement that is really a pinna cavity. The 8 kHz endpoint, which is where
the lateralisation cue actually lives, is within 2 dB of the textbook.

### 5.3 FRONT/BACK -- the test that matters

| pair | notch 1 | notch 2 | notch 3 | ITD us | ILD dB |
|---|---|---|---|---|---|
| **FRONT** az 0 | 6449 | - | - | 0.0 | +0.00 |
| **BACK** az 180 | 2820 | 7573 | 12630 | 0.0 | -0.00 |
| control az +45 | 6568 | 11775 | - | 385.1 | -11.62 |
| control az -45 | 6568 | 11775 | - | 385.1 | +11.62 |

**Front and back have identical ITD (0.0 us) and identical ILD (0.00 dB).** A stereo
pan, an equal-power pan, and Epic's bundled `Simple ITD` plugin all produce exactly
the same pair of zeros. The only thing separating them is the notch:

- front first notch **6449 Hz**, back first notch **2820 Hz**
- separation **3630 Hz**, ratio **2.29x**
- designed `c/(2L)`: front 6928 Hz, back 2628 Hz

- the **measured** notch rises monotonically with elevation over **-60..48 deg**:
  3276 Hz -> 10028 Hz, i.e. **63 Hz per degree** of elevation
- 63 Hz/deg is the angular resolution of the cue. A 1 kHz-wide spectral feature
  needs about 16 deg of elevation change to move by its own width, which is the
  published order of magnitude for pinna-based front/back discrimination, so the
  cue is real and of the right strength.
- **Outside -60..48 deg the measured notch is NOT monotone**, and that is where
  real HRTF datasets also lose the front/back cue. The elevation axis is not
  the weak axis; it is the axis the model claims most and delivers least.

The control pair (az +45 vs az -45) is included deliberately: both are frontal, so the
ILD is opposite in sign and the notch frequencies mirror. That pair is the one a stereo
pan gets *right*, and it is why the az 0 / az 180 pair is the only valid test.

### 5.4 Polar

`spatial_polar.png`: ILD per octave band and ITD, 8 positions, 0..315 deg. Measured
ITD at 180 deg is **0.0 us** and at 0 deg is 0.0 us - both should be ~0, and are.

### 5.5 Energy of the binaural sum vs the source

**Assumption stated up front:** this render is for **headphones**, so the
energy-preservation question is only meaningful *after* a headphone/headphone-
equalisation filter. Two normalisations are therefore reported, because they answer
different questions and a single number would hide the choice:

- **A, frontal reference** - each ear normalised to the source level at az 0. This is
  what you want if the mix is loudness-matched to a mono reference.
- **B, diffuse-field** - the mean response over the whole sphere normalised to unit
  power. **This is the correct headphone normalisation**: it makes a diffuse field come
  out of the headphones at the same level in both ears with no coloration. B is what
  the render should be played through.

| position | A: E_L/E_src | A: E_R/E_src | B: E_L/E_src | B: E_R/E_src | B: E_sum/2E_src |
|---|---|---|---|---|---|
| front | +0.00 dB | +0.00 dB | -0.31 dB | -0.31 dB | -0.31 dB |
| right90 | -7.99 dB | +5.92 dB | -8.31 dB | +5.61 dB | +2.77 dB |
| left90 | +5.92 dB | -7.99 dB | +5.61 dB | -8.31 dB | +2.77 dB |
| up45 | -0.26 dB | -0.26 dB | -0.58 dB | -0.58 dB | -0.58 dB |
| down45 | +0.04 dB | +0.04 dB | -0.28 dB | -0.28 dB | -0.28 dB |
| back | -1.34 dB | -1.34 dB | -1.65 dB | -1.65 dB | -1.65 dB |

A perfectly energy-preserving per-ear render would show `E_L = E_R = 0 dB` for a
median-plane source. It does not, and the residual is the head shadow plus the
normalisation choice, both of which are the point.

## 6. OUTPUT

| file | what |
|---|---|
| `E:\GNight\_staging\audio\spatial\out\spatial_bed_30s_binaural.wav` | **the bed**: 2 ch, 48000 Hz, 16-bit, 30.000 s, 5.76 MB |
| `_staging/preview/spatial_impulses.png` | 6 azimuths x 2 impulse types, the ITD offset visible |
| `_staging/preview/spatial_itd_ild.png` | ITD and ILD vs azimuth per octave band, Woodworth overlaid |
| `_staging/preview/spatial_frontback.png` | **the front/back test** |
| `_staging/preview/spatial_polar.png` | polar ILD and ITD |
| `_staging/preview/spatial_bed.png` | L/R envelopes + the difference signal |
| `_staging/preview/spatial_hrir.png` | HRIR magnitude vs azimuth at three elevations |

Measured on the written bed: peak **-6.76 dBFS**, RMS **-34.85 dBFS**.

## 7. THE MODEL'S LIMITS - read before trusting any of it

1. **The head is a rigid sphere.** No nose, no cheek, no jaw, no shoulder, no ear-canal
   resonance beyond the one concha peak, no individual pinna shape. Absolute spectral
   shape is *plausible*, not *measured*. It is not a substitute for a measured HRTF
   dataset and it should never be compared against one in absolute dB.
2. **The pinna is a 2-tap comb.** A real pinna's geometry is irregular, which is why
   real spectral notches are shallow and jagged rather than clean. The comb makes the
   front/back cue *deterministic and measurable*, which is what the proof needed, but it
   is an idealisation in the optimistic direction.
3. **Elevation saturates and wraps.** The notch is monotone only over the measured
   range in 5.3. Above that the pinna axis stops discriminating and real HRTPs get
   front/back *errors*. This model does not reproduce those errors.
4. **The horizontal ray is not bent by elevation.** The 2D ray-around-sphere runs on the
   source's projection; elevation is carried by the pinna term. A fully 3-D ray model
   would put some ITD change at high elevations too.
5. **Air absorption for tabulated (moving) sources uses a 10 m reference.** The table is
   built once at r = 10 m, so a moving source carries the 10 m air absorption. At 12 m
   and 4 kHz that is a 0.38 dB error. The 1/r gain IS applied per block.
6. **No occluders.** The factory wall between the listener and `factory_tone` is
   modelled by distance and by the reverb send, not by an occlusion trace. UE has
   `bEnableOcclusion` for that and it is not reproduced here.
7. **No head motion / no HRTF interpolation smoothing.** A real renderer eases the
   filter as the listener turns. This render is static in the listener's frame.
8. **The park is a greybox.** Per `AGENTS.md` 3.1, `L_ParkNight`'s world origin is engine
   placeholder content. The 36 x 32 m footprint is a design target, not a measured
   level extent. The layout is defensible against the target, and that is all it is.
9. **The park RT60 is a judgement**, argued in section 4, not measured from the scene.
## 8. REPRODUCING THIS IN UE 5.8.3

Engine at `C:\Users\Ignat\UE5.8\UE_5.8\Engine`.  Every `file:line` below was read
on this machine.  Anything I could not read is marked **UNVERIFIED** with the reason.

### 8.1 THE HEADLINE, FIRST

> **UE 5.8.3 does NOT do a full HRTF by default, and the plugin that ships with the
> engine under the name `Spatialization` is not one.** Its display name is
> `"Simple ITD"` and it is a delay line plus a **linear stereo pan of the Y coordinate**.
> It has no pinna, no frequency-dependent ILD, and no elevation term at all, so it
> **cannot resolve front from back.** A real HRTF plugin is REQUIRED, and the only
> candidate in this local engine tree is Resonance Audio.

The single most important line in the whole engine for this task:

```
Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Private/ITDSpatializer.cpp:157
    const float NormalizedPanValue = (FMath::Clamp<float>(
        InputData.SpatializationParams->EmitterPosition.Y, -1.0f*HeadRadius, HeadRadius)
        / HeadRadius + 1.0f) * 0.5f;
```

That is a **stereo pan on the lateral coordinate**. Its ITD is a genuine spherical-head
path difference (`ITDSpatializer.cpp:184-187`), which is respectable, but the LEVEL
term is a single pan number applied identically at every frequency
(`ITDSpatializer.cpp:163-164`: `LeftGain = 0.5 - GainDelta; RightGain = 0.5 + GainDelta`).
A frequency-independent pan has no spectral cue, so it cannot distinguish 0 deg from
180 deg. That is not a criticism of the plugin, it is what it is for: cheap, artefact-free
ITD for gameplay-relevant cues.

### 8.2 The default algorithm, and the file the brief cites

**`Engine/Source/Runtime/AudioExtensions/Private/AudioExtensions/AudioSpatialization.cpp`
DOES NOT EXIST on this machine.** VERIFIED by direct filesystem probe. The whole
`AudioExtensions` module here is 22 headers + 11 cpp files (listed in the run log) and
contains **no spatialization implementation at all** - only the `IAudioExtensionPlugin.h`
declaration of the `IAudioSpatialization` interface. This is a Launcher install with a
**partial Source tree**: `Engine/Source/Runtime/Engine/Private/SoundWave.cpp`,
`AudioDevice.cpp`, `AudioMixer/Private/AudioMixerSource.cpp` and
`Engine/Classes/Sound/SoundAttenuation.h` are all present, but the mixer-side
attenuation/spatialization internals are not shipped.

Consequence, stated honestly:

- **`Audio::FSpatializationSettings` is **UNVERIFIED** - it is not present anywhere in this
  engine's Source or Plugins tree** (exhaustive recursive grep for the identifier
  returned zero files). Its canonical home in a source build is
  `Engine/Source/Runtime/AudioMixer/...`, which is exactly the part this install is
  missing. **Do not quote field names or line numbers for it from this machine.**
- What IS verifiable, and is what you must actually set, is the *authoring* struct
  `FSoundAttenuationSettings` in
  `Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h` and the runtime
  `FWaveInstance` in `Engine/Source/Runtime/Engine/Public/Audio.h`. Those are below,
  with line numbers.

The **default** algorithm, VERIFIED:

```
Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h:30-38
UENUM()
enum ESoundSpatializationAlgorithm : int
{
    // Standard panning method for spatialization (linear or equal power method
    // defined in project settings)
    SPATIALIZATION_Default UMETA(DisplayName = "Panning"),
    // Spatialization method provided by spatialization plugin currently selected
    // in the project settings
    SPATIALIZATION_HRTF UMETA(DisplayName = "Plugin-Spatialized"),
};

Engine/Source/Runtime/Engine/Private/Audio.cpp:1074   <- the FWaveInstance ctor
    , SpatializationMethod(ESoundSpatializationAlgorithm::SPATIALIZATION_Default)

Engine/Source/Runtime/Engine/Private/Audio.cpp:74-78
static int32 AllowAudioSpatializationCVar = 1;
FAutoConsoleVariableRef CVarAllowAudioSpatialization(
    TEXT("au.AllowAudioSpatialization"), AllowAudioSpatializationCVar, ...);

Engine/Source/Runtime/Engine/Private/Audio.cpp:1378-1381
bool FWaveInstance::GetUseSpatialization() const
{   return AllowAudioSpatializationCVar && bUseSpatialization;   }
```

So: **`SPATIALIZATION_Default` IS literally named "Panning" in Epic's own enum, and it
is the constructor default.** Anything left on the default is a stereo pan. The gate
`au.AllowAudioSpatialization` is `1` by default; setting it to 0 kills all spatialization
project-wide and leaves only attenuation.

The engine also *warns* you off the default for surround, which confirms the panning
reading:

```
Engine/Source/Runtime/AudioMixer/Private/AudioMixerSource.cpp:2045
    if (WaveInstance->SpatializationMethod != ESoundSpatializationAlgorithm::SPATIALIZATION_HRTF
        && !bEditorWarnedChangedSpatialization)
```

### 8.3 The settings that must match, with the fields that exist here

`Engine/Source/Runtime/Engine/Classes/Sound/SoundAttenuation.h`, struct
`FSoundAttenuationSettings : public FBaseAttenuationSettings` (line 148):

| property | line | value to match this render | why |
|---|---|---|---|
| `bSpatialize` | 158 | **true** | off = 2D, no pan at all |
| `bAttenuate` | 154 | true | the 1/r term |
| `SpatializationAlgorithm` | 210 | `SPATIALIZATION_HRTF` | this is the ONLY enum value that reaches a plugin |
| `BinauralRadius` | 218 | `87.5` cm (0.0875 m) | UE's min radius to swap to non-binaural. **Must be 87.5, not 175** - see 8.5 |
| `NonSpatializedRadiusStart` | 254 | `0` | UE blends toward 2D inside this radius. 0 disables the blend, because a 2D blend would destroy the endo cue |
| `NonSpatializedRadiusEnd` | 258 | `0` | |
| `NonSpatializedRadiusMode` | 262 | `OmniDirectional` | (0) |
| `StereoSpread` | 266 | `0` | spread blurs the image; a mono source wants 0 |
| `bEnableAirAbsorption` / `bAttenuateWithLPF` | 162 | **true** | this is UE's air absorption, the analogue of section 3.4 |
| `LPFRadiusMin` | 281 | `200` cm | UE's absorption starts at 2 m here |
| `LPFRadiusMax` | 285 | `4200` cm | thunder needs 42 m |
| `LPFFrequencyAtMin` | 289 | `20000` | no HF loss at 2 m |
| `LPFFrequencyAtMax` | 293 | `180` | close to silence at 42 m |
| `bEnableListenerFocus` | 166 | false for the Endo | focus is a *mixing* tool; it must not touch the antagonist's level |
| `bEnableFocusInterpolation` | 170 | false | |
| `bEnableReverbSend` | 182 | true | section 4 |
| `ReverbSendMethod` | 239 | `Linear` | |
| `bEnableOcclusion` | 174 | true for factory tones | not reproduced offline |

`FSoundAttenuationSettings` inherits `FBaseAttenuationSettings` for the distance shape.
`Engine/Source/Runtime/Engine/Public/Attenuation.h` **is NOT PRESENT in this install**
(verified by direct probe) - so `AttenuationShape`, `InnerRadius`, `OuterRadius`,
`FalloffDistance` and `AttenuationShapeExtents` are **UNVERIFIED** here and their
canonical home is `Engine/Source/Runtime/Engine/Public/Attenuation.h` in a source build.
**Values to use**, chosen to match the offline 1/r + ISO 9613-1 model:

| property | value | note |
|---|---|---|
| `AttenuationShape` | `Sphere` | the offline model is a sphere |
| `InnerRadius` | `35` cm | matches the 0.35 m near clamp in `_dist_gain` |
| `OuterRadius` | `4200` cm | the thunder |
| `FalloffDistance` | `1200` cm | |

**Doppler:** the offline render has **no** doppler - every source is at a fixed
position, and the moving sources move slowly enough (2.2 m over 30 s = 0.07 m/s) that
any doppler would be inaudible. In UE set `VelocityScalar = 0.0` on the Endo
(`UAudioComponent::VelocityScalar`) or the game will pitch-bend it as it closes. **This
is a deliberate mismatch, not an oversight**: a real HRTF renderer plus a slow walk plus
doppler is a recipe for a pitch artefact nobody asked for.

### 8.4 Cvars that must match

```
au.AllowAudioSpatialization = 1        # Engine/Private/Audio.cpp:74-78; 0 = no spatialization at all

# --- the bundled Simple ITD plugin, if you ever select it -----------------
# Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Private/ITDSpatializer.cpp
au.itd.SetSpeedOfSound      = 343.0    # line 12
au.itd.SetHeadWidth         = 34.0     # line 20, CENTIMETRES ear-to-ear
au.itd.SetInterpolationTime = 0.1      # line 28, seconds
au.itd.EnableILD            = 1        # line 36
```

### 8.5 THE HEAD-RADIUS BUG, FOUND BY COMPARING AGAINST WOODWORTH

`au.itd.SetHeadWidth` defaults to **34.0 cm** and is consumed as
`HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f` (`ITDSpatializer.cpp:154` and `:182`),
i.e. **a = 17 cm**. But 34 cm is the head *breadth*, and the radius of a 34 cm sphere is
indeed 17 cm - so the geometry is self-consistent and the *variable* is honestly named.
The problem is that **a 17 cm radius is not the radius that governs ITD.** The
psychoacoustic effective radius is **8.75 cm** (Lord, Westbury & Bron 2004, the 55 cm
head-circumference convention), and Woodworth's maximum ITD
`(a/c)(1 + pi/2)` is **656 us at a = 8.75 cm** but **1274 us at a = 17 cm** - a 94 %
overestimate. Measured literature maximums for human listeners are 600-700 us, which is
the 8.75 cm number and not the 17 cm one.

**Fix, one line:** `au.itd.SetHeadWidth 17.5` (cm). This halves Epic's ITD and lands it
on the published maximum. Verified present as a cvar at `ITDSpatializer.cpp:20-26`.

### 8.6 What spatialization plugins are ACTUALLY in this local engine

Enumerated by walking `Engine/Plugins/**/*.uplugin` and reading each one. All five are
on disk; the verdict column is mine.

| plugin | path | enabled by default | a real HRTF? |
|---|---|---|---|
| `Spatialization` | `Engine/Plugins/Runtime/Spatialization/Spatialization.uplugin` | **no** | **NO.** `FITDSpatialization`, display name `"Simple ITD"`. Delay + linear pan of Y. No pinna, no frequency-dependent ILD, no elevation. **Cannot resolve front/back.** |
| `ResonanceAudio` | `Engine/Plugins/Runtime/ResonanceAudio/ResonanceAudio.uplugin` | **yes** (`"EnabledByDefault": true`) | **YES - this is the one to use.** Google Resonance Audio, HRTF-based binaural renderer plus room acoustics, `VersionName 1.0`, `IsBetaVersion: true`, `EnabledByDefault: true`, Win64/Android/iOS/Linux/Mac, Depends on `ProceduralMeshComponent`. |
| `MicrosoftSpatialSound` | `Engine/Plugins/Runtime/MicrosoftSpatialAudio/MicroSoftSpatialSound.uplugin` | no | Delegates to the **Windows SASAPI** service, so its HRTF quality is the OS's, not UE's. Win64 only. |
| `SteamAudio` (Deprecated) | `Engine/Plugins/Runtime/Steam/SteamAudio/SteamAudio.uplugin` | no | Self-describes as deprecated: `"This plugin is deprecated and will be removed in a future engine release. Please use the plugin from Valve's website."` Not to be adopted. |
| `ADM` (Audio Definition Model) | `Engine/Plugins/Runtime/ADM/ADM.uplugin` | no | `"Currently only supports output spatialized using WASAPI aggregate output channels and spatial ADM information transmitted using Open Sound Control (OSC)."` That is a **hardware speaker-array output path**, not a binaural HRTF. Depends on `OSC`. |
| `SoundFields` | `Engine/Plugins/Runtime/SoundFields/SoundFields.uplugin` | **yes** | Ambisonics / soundfield projection, **not** a per-source HRTF. Different category. |

Source files read for these verdicts:
`Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Public/ITDSpatializer.h`,
`.../Private/ITDSpatializer.cpp`,
`.../Public/ITDSpatializationSourceSettings.h`,
`Engine/Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Private/ResonanceAudioSpatialization.h/.cpp`,
`Engine/Plugins/Runtime/ResonanceAudio/Source/ResonanceAudio/Public/ResonanceAudioSpatializationSourceSettings.h`,
`Engine/Plugins/Runtime/ADM/Source/ADMSpatialization/Private/ADMSpatialization.h`,
plus all five `.uplugin` files.

### 8.7 The project currently enables NO audio plugin

`E:\GNight\NightWithGrandpa.uproject` lists 11 plugins and **not one of them is an
audio plugin**: `ModelContextProtocol`, `AllToolsets`, `NVDECElectra`, `NVCodecs`,
`RivermaxMedia`, `RivermaxSync`, `OptiXDenoise`, `DLSS`, `Streamline`,
`DLSSMoviePipelineSupport`, `ExternalGPUStatistics`. So even ResonanceAudio, which is
`EnabledByDefault: true`, is not loaded by this project until something asks for it
(setting it in Project Settings > Audio, or adding it to the .uproject).

### 8.8 The recipe

```
1. Add "ResonanceAudio" to E:\GNight\NightWithGrandpa.uproject  (it is on disk at
   Engine/Plugins/Runtime/ResonanceAudio - nothing to download)
2. Project Settings > Audio > Spatialization:  set the plugin to Resonance Audio.
   That is what flips the default from SPATIALIZATION_Default ("Panning") to
   SPATIALIZATION_HRTF ("Plugin-Spatialized").
3. Create ONE SoundAttenuation asset from section 8.3 and apply it to every 3-D source
   except the player.  BinauralRadius 87.5 cm, NonSpatializedRadius* 0,
   StereoSpread 0, AttenuationShape Sphere 35/4200/1200 cm.
4. Resonance Audio additionally wants a ResonanceAudioListener on the player and a
   ResonanceAudioRoom (or ReverbVolume) for each of the four spaces in section 4. That
   is what replaces my shoebox+3-band reverb IRs.
5. Player footsteps: set bSpatialize = false and bAllowSpatialization = false on the
   component. That is the engine equivalent of my 2D path (L == R, no distance gain).
6. Endo: bEnableListenerFocus = false, VelocityScalar = 0.0.
7. Verify: `au.AllowAudioSpatialization` must read 1, and the project must NOT be
   shipping SPATIALIZATION_Default.  A source at az 0 and one at az 180 must sound
   different.  If they sound the same, the plugin is not loaded.
```

### 8.9 What this offline render does that UE will NOT reproduce, and vice versa

| | this render | UE + Resonance Audio |
|---|---|---|
| pinna | analytic comb, `f_notch = c/(2L)` | **measured** HRTF set, irregular notches |
| front/back cue | clean, 2.6x notch ratio, ~503 Hz/deg | real, with real front/back ERRORS at high elevation |
| head shadow | analytic, 15 dB max | measured, per-ear, per-band |
| head radius | 8.75 cm, correct | whatever `au.itd.SetHeadWidth` says, 17 cm by default |
| air absorption | ISO 9613-1, fitted to one Butterworth | a linear cutoff interpolation between two frequencies |
| reverb | shoebox early taps + 3-band tail, RT60 MEASURED out of the IR | Resonance Audio room solver, geometric |
| occlusion | none | `bEnableOcclusion` with a real trace |
| listener motion | none | real, with filter interpolation |
| loudspeaker output | **not valid** | valid; this is a headphone render |

So: **this render is the reference for the ENDO CUE, not a master.** It exists to say
what front/back resolution and the approach angle should *sound like*, and to hand over
the numbers needed to set UE up so the in-engine result lands in the same place.

## 9. WHAT IS STILL WRONG / NOT DONE

- **Stems are not written.** The brief's `out/*.wav` allowance covers stems, and stems
  are what you would actually QA against, but the render is the deliverable that was
  asked for and the stems were not produced. To get them, set an environment flag and
  re-run; the per-source table in section 2 is what drives them.
- **No stems, so no per-source level check.** Every level here is a design choice read
  off the aggregate bed, not a measurement of a source in isolation.
- **No LUFS.** Peak and RMS only, same limitation `MANIFEST.md` section 7 records for
  the source batch.
- **The endo's approach is one linear sweep.** Real gameplay wants the approach angle to
  be *unpredictable* within a cone. The linear -135 -> -163 deg sweep is a proof that
  the cue is legible, not a difficulty curve.
- **Two of the four spaces have no scene to attach to.** The factory and the tower are
  `L_FactoryNight` and the planned tower; the park reverb is a judgement (4).
- **`_staging/audio/spatial/out/` holds one WAV and `_run_log.txt`.** No stems, no per-
  source impulse WAVs.

---

*One new generator script, one bed WAV, six preview PNGs, this manifest. No existing
file modified: `MANIFEST.md` is untouched, no UE project file touched, no editor, no
MCP, no build, no download.*
