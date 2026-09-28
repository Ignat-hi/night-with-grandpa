# Audio routing resplit — 2026-09-29

Owner instruction, verbatim:

> "the non surround music\sfx\etc should go thru everything but halo
> (if its not upmixed by design)"

## The rule, made precise

Halo Upmix is a **stereo-to-surround upmixer**. Its job is to promote a
non-surround source into a surround field. So the question for every source is
not "is it surround" but **"is Halo the thing that made it surround"**. If the
surround legs were produced by duplicating a mono core, Halo did not do it, and
putting Halo in the chain is a double-upmix that can only make the result worse.

The chain itself is unchanged for every source. Only Halo's presence is
conditional:

```
with upmix by design : Gullfoss → Pro-L 2 → INTENSITY 2 → Halo → Pro-L 2
without              : Gullfoss → Pro-L 2 → INTENSITY 2 →        Pro-L 2
```

INTENSITY 2 stays in position 2, before any upmix, which is where the owner's
"HDR before the surround conversion" intent puts it.

## Which side each group falls on

Measured on the masters, not guessed:

| group | legs distinct | L/R correlation | verdict | Halo |
|---|---|---|---|---|
| MUSIC | 12 / 12 | 0.905 | genuinely spatial | **yes** |
| SFX_B1 | 7 / 12 | 1.00000000 | mono core duplicated upstream | **no** |
| SFX_B2 | 7 / 12 | 1.00000000 | mono core duplicated upstream | **no** |

A correlation of exactly 1.0 means left and right are **byte-identical**. That is
not a stereo image, it is one channel written twice — and it came from the
upstream SFX projects, not from Halo. Feeding that to an upmixer is asking Halo
to upmix a mono source that has already been faked into 12 channels.

Voice (44 VoxCPM2 lines) is mono and not upmixed by design, so it bypasses Halo
too. It is not in these render projects — it is routed by `GNVoiceSubsystem` in
the engine, not through REAPER — but the rule is the same and is recorded here so
it is not relitigated later.

## Applied

All 30 render projects in `E:\GNight\Audio\REAPER\_a8\`:

| projects | Halo | chain |
|---|---|---|
| `A8_MUSIC_*` (10) | present | Gullfoss → Pro-L 2 → INTENSITY 2 → Halo → Pro-L 2 |
| `A8_SFX_B1_*` (10) | **absent** | Gullfoss → Pro-L 2 → INTENSITY 2 → Pro-L 2 |
| `A8_SFX_B2_*` (10) | **absent** | Gullfoss → Pro-L 2 → INTENSITY 2 → Pro-L 2 |

Verified by scanning every `.rpp` for plugin occurrences: 10 projects contain
Halo, 20 do not, and all 30 retain the four-plugin chain.

## The blocker, and what it actually was

REAPER's MCP bridge was reporting `deployed 1.7.5, need 1.7.6`. I deployed 1.7.6
from the uv cache over the installed copy. That was **not** the real blocker.

The real blocker was a render queue stuck behind a modal
`Replace missing file…` dialog, raised once per project load, faster than it
could be dismissed. 13 files referenced by all 30 projects were missing from
disk:

- `Audio\Generated\Bucket_Drop.wav` — 1 file
- `Audio\Music\PCM16\*.wav` — 12 files

All 13 were tracked in git and had been deleted from the working tree
(`git status` showed ` D` for each). Restored with `git checkout --`, after
which the missing-reference count went to **0 of 80** and the queue ran
unattended.

**Bucket_Drop.wav is a real 1.56 s / 48 kHz / 16-bit / mono file**, and the 24-bit
music masters came back intact at 48 kHz / 24-bit / stereo (129 s to 258 s per
cue), so the "24-bit" claim on the music lane is true on disk, not just in a
manifest.

## Render verification

Read back from the WAV headers, not from REAPER's own report:

| file | ch | rate | bits | duration |
|---|---|---|---|---|
| SFX_B2 mono | 1 | 48000 | 16 / 24 | 84.99 s both |
| SFX_B2 stereo | 2 | 48000 | 16 / 24 | 84.99 s both |
| SFX_B2 5.1 | 6 | 48000 | 16 / 24 | 84.99 s both |
| SFX_B2 8ch | 8 | 48000 | 16 / 24 | 84.99 s both |
| SFX_B2 12ch archive | 12 | 48000 | 16 / 24 | 84.99 s both |
| SFX_B1 8ch / 12ch | 8 / 12 | 48000 | 16 / 24 | 128.65 s both |

Every 16-bit file and its 24-bit twin carry the **same duration**, and every
byte count matches `frames × channels × bytes` exactly. The render bound in the
projects is 84.4875 s and the beds are 84.99 s, so the render range and the
content agree.

One measurement note, because it nearly became a false alarm: reading the
durations without accounting for bytes-per-sample makes a 24-bit file look
`24/16 = 1.5×` longer than its twin. It is not. The audio is identical in
length; only the byte count differs, by exactly 3/2 as 24-bit should.
